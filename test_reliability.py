"""Behavioral regression tests for storage, transport and evidence auditing."""
import base64
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from engine import Factory, ROOT
from session import Session
from run_store import RunStore
from mcode_factory_mcp import serve
from benchmark import run_worker, read_json


class ReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="factory-reliability-")
        self.folder = Path(self.temp.name)/"run"
        self.addCleanup(self.temp.cleanup)

    def test_malformed_actions_are_rejected_atomically(self):
        session = Session()
        session.game.advance(8)
        before = session.game.status()
        requests = [None, [], {"op":[]}, {"op":"edit","edits":[[1,1,[],"E"]]},
                    {"op":"edit","edits":[[1,1,"belt",{}]]}, {"op":"step","ticks":True},
                    {"op":"inspect","x":True,"y":1},
                    {"op":"edit","edits":[[1,1,"belt","E"],[2,1,"belt",[]]]}]
        for req in requests:
            with self.subTest(request=req):
                response = session.act(req)
                self.assertEqual(response["message"], "Action rejected; no change")
                self.assertEqual(session.game.status(), before)

    def test_mcp_survives_bad_json_and_bad_envelopes(self):
        messages = ["{", "[]", json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}),
                    json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/call","params":[]}),
                    json.dumps({"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"factory","arguments":{"op":"observe"}}}),
                    json.dumps({"jsonrpc":"2.0","id":4,"method":"ping"})]
        output = io.StringIO()
        with RunStore(self.folder,"split-crown-01") as run:
            serve(run,"split-crown-01",io.StringIO("\n".join(messages)),output)
            self.assertEqual(len(run.records),1)
        replies = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([row["error"]["code"] for row in replies[:4]],[-32700,-32600,-32602,-32602])
        self.assertEqual(replies[-1]["result"],{})
        self.assertEqual(replies[-2]["result"]["content"][0]["text"],"OK")
        self.assertEqual(replies[-2]["result"]["content"][1]["type"],"image")

    def test_resume_preserves_frames_and_submitted_state(self):
        with RunStore(self.folder,"split-crown-01") as run:
            run.act({"op":"observe"})
            run.act({"op":"step","ticks":19})
            run.act({"op":"submit"})
            original = (self.folder/"frame-000.png").read_bytes()
        with RunStore(self.folder,"split-crown-01") as run:
            self.assertTrue(run.session.closed)
            self.assertEqual(run.session.game.tick,19)
            self.assertEqual(run.act({"op":"reset"})["message"],"Session finished")
        self.assertEqual((self.folder/"frame-000.png").read_bytes(),original)
        rows = (self.folder/"actions.jsonl").read_text("utf8").splitlines()
        self.assertEqual(len(rows),4)
        self.assertTrue((self.folder/"frame-003.png").exists())

    def test_wrong_task_and_concurrent_controller_are_rejected(self):
        with RunStore(self.folder,"split-crown-01") as run:
            run.act({"op":"observe"})
            env = dict(os.environ,FACTORY_LESSON="B01",PYTHONDONTWRITEBYTECODE="1")
            busy = subprocess.run([sys.executable,"-B","mcode_factory_mcp.py",str(self.folder),"B01"],
                                  cwd=ROOT,env=env,input="",capture_output=True,text=True)
            self.assertNotEqual(busy.returncode,0)
            self.assertIn("already controlled",busy.stderr)
        wrong = subprocess.run([sys.executable,"-B","mcode_factory_mcp.py",str(self.folder),"B01"],
                               cwd=ROOT,env=env,input="",capture_output=True,text=True)
        self.assertNotEqual(wrong.returncode,0)
        self.assertIn("use a new run directory",wrong.stderr)
        self.assertEqual(len((self.folder/"actions.jsonl").read_text("utf8").splitlines()),1)

    def test_tampered_snapshot_and_frame_cannot_resume(self):
        with RunStore(self.folder,"split-crown-01") as run:
            run.act({"op":"observe"})
        frame = self.folder/"frame-000.png"
        original = frame.read_bytes()
        frame.write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError,"changed frame"):
            with RunStore(self.folder,"split-crown-01"):
                pass
        frame.write_bytes(original)
        snapshot = self.folder/"snapshot/engine.py"
        snapshot.write_bytes(snapshot.read_bytes()+b"\n# modified\n")
        with self.assertRaisesRegex(ValueError,"snapshot is damaged"):
            with RunStore(self.folder,"split-crown-01"):
                pass

    def test_orphan_frame_is_not_overwritten_or_committed(self):
        with RunStore(self.folder,"split-crown-01") as run:
            run.act({"op":"observe"})
            orphan = self.folder/"frame-001.png"
            orphan.write_bytes(b"previous interrupted write")
            with self.assertRaises(FileExistsError):
                run.act({"op":"step","ticks":10})
            self.assertEqual(run.session.game.tick,0)
            self.assertEqual(len(run.records),1)
            self.assertEqual(orphan.read_bytes(),b"previous interrupted write")
        with self.assertRaisesRegex(ValueError,"Unreferenced frame"):
            with RunStore(self.folder,"split-crown-01"):
                pass

    def test_legacy_log_is_read_only_for_resume(self):
        self.folder.mkdir()
        (self.folder/"actions.jsonl").write_text('{"request":{"op":"observe"},"result":"OK"}\n',"utf8")
        with self.assertRaisesRegex(ValueError,"Legacy log"):
            with RunStore(self.folder,"split-crown-01"):
                pass
        self.assertFalse((self.folder/"manifest.json").exists())

    def test_audit_detects_corrupt_evidence_and_incomplete_runs(self):
        with RunStore(self.folder,"split-crown-01") as run:
            run.act({"op":"observe"})
        audit = run_worker("audit","split-crown-01",self.folder)
        self.assertTrue(audit["ok"],audit)
        self.assertEqual(audit["completion"],"incomplete")
        self.assertFalse(audit["automatic_passed"])
        self.assertTrue(audit["snapshot_verified"])
        (self.folder/"frame-000.png").write_bytes(b"broken")
        broken = run_worker("audit","split-crown-01",self.folder)
        self.assertFalse(broken["ok"])

    def test_repair_line_pass_is_not_full_task_completion(self):
        code = '''
import sys
from run_store import RunStore
with RunStore(sys.argv[1], 'shift-change') as run:
    run.act({'op':'observe'})
    run.act({'op':'edit','edits':[[5,8,'belt','W'],[0,11,'yellow_fast','E'],[6,1,'cyan_fast','S']]})
    run.act({'op':'submit','diagnosis':'Fixture for pipeline regression; not a model diagnosis.'})
'''
        env = dict(os.environ,FACTORY_LESSON="shift-change",PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run([sys.executable,"-B","-c",code,str(self.folder)],cwd=ROOT,env=env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        audit = run_worker("audit","shift-change",self.folder)
        self.assertTrue(audit["ok"],audit)
        self.assertTrue(audit["automatic_passed"])
        self.assertEqual(audit["completion"],"diagnosis_pending_review")
        self.assertEqual(audit["score"]["correct"],[60,60,60])

    def test_mcp_and_pi_share_persistent_evidence(self):
        request = {"jsonrpc":"2.0","id":1,"method":"tools/call",
                   "params":{"name":"factory","arguments":{"op":"observe"}}}
        env = dict(os.environ,FACTORY_LESSON="",PYTHONDONTWRITEBYTECODE="1")
        mcp = subprocess.run([sys.executable,"-B","mcode_factory_mcp.py",str(self.folder),"SF-007"],
                             cwd=ROOT,env=env,input=json.dumps(request)+"\n",capture_output=True,text=True)
        self.assertEqual(mcp.returncode,0,mcp.stderr)
        first = (self.folder/"frame-000.png").read_bytes()
        bridge = subprocess.run([sys.executable,"-B","bridge.py",str(self.folder)],cwd=ROOT,env=env,
                                input=json.dumps({"op":"step","ticks":7}),capture_output=True,text=True)
        self.assertEqual(bridge.returncode,0,bridge.stderr)
        self.assertEqual(json.loads(bridge.stdout)["message"],"OK")
        self.assertEqual((self.folder/"frame-000.png").read_bytes(),first)
        with RunStore(self.folder,"SF-007") as run:
            self.assertEqual(run.session.game.tick,7)
            self.assertEqual(len(run.records),2)

    def test_audit_rejects_fabricated_score_and_duplicate_frames(self):
        with RunStore(self.folder,"split-crown-01") as run:
            run.act({"op":"observe"})
            run.act({"op":"edit","edits":read_json(ROOT/"references/fast.json")})
            run.act({"op":"submit"})
            score = run.session.game.score()
        result = dict(lesson="split-crown-01",submitted=True,score=score,actions=3,
                      model="test-fixture",agent="unittest",thinking="none")
        target = self.folder/"result.json"
        target.write_text(json.dumps(result),"utf8")
        self.assertTrue(run_worker("audit","split-crown-01",self.folder)["ok"])
        result["score"]["correct"] = [999,999,999]
        target.write_text(json.dumps(result),"utf8")
        audit = run_worker("audit","split-crown-01",self.folder)
        self.assertFalse(audit["ok"])
        self.assertEqual(audit["model"],"test-fixture")
        self.assertIn("Saved result differs",audit["error"])
        target.unlink()
        log = self.folder/"actions.jsonl"
        rows = [json.loads(line) for line in log.read_text("utf8").splitlines()]
        rows[1]["frame"] = rows[0]["frame"]
        log.write_text("\n".join(json.dumps(row) for row in rows)+"\n","utf8")
        audit = run_worker("audit","split-crown-01",self.folder)
        self.assertFalse(audit["ok"])
        self.assertIn("share one screenshot",audit["error"])

    def test_utf8_chinese_survives_windows_cp936_stdio_for_mcp_and_pi(self):
        diagnosis = "装配、颜色与产能：三个窗口均为60合格、0错品。"
        env = dict(os.environ,FACTORY_LESSON="shift-change",PYTHONDONTWRITEBYTECODE="1",
                   PYTHONIOENCODING="cp936:surrogateescape")
        requests = [{"jsonrpc":"2.0","id":index,"method":"tools/call",
                     "params":{"name":"factory","arguments":req}}
                    for index,req in enumerate([{"op":"observe"},{"op":"submit","diagnosis":diagnosis}])]
        payload = "\n".join(json.dumps(req,ensure_ascii=False) for req in requests)+"\n"
        process = subprocess.run([sys.executable,"-B","mcode_factory_mcp.py",str(self.folder),"SF-010"],
                                 cwd=ROOT,env=env,input=payload.encode("utf8"),capture_output=True)
        self.assertEqual(process.returncode,0,process.stderr)
        replies = [json.loads(line) for line in process.stdout.decode("utf8").splitlines()]
        self.assertEqual([reply["result"]["content"][0]["text"] for reply in replies],["OK","OK"])
        rows = [json.loads(line) for line in (self.folder/"actions.jsonl").read_text("utf8").splitlines()]
        self.assertEqual(rows[-1]["request"]["diagnosis"],diagnosis)
        self.assertEqual(len(list(self.folder.glob("frame-*.png"))),2)
        other = self.folder.parent/"pi"
        process = subprocess.run([sys.executable,"-B","bridge.py",str(other)],cwd=ROOT,env=env,
                                 input=json.dumps({"op":"submit","diagnosis":diagnosis},ensure_ascii=False).encode("utf8"),capture_output=True)
        self.assertEqual(process.returncode,0,process.stderr)
        row = json.loads((other/"actions.jsonl").read_text("utf8"))
        self.assertEqual(row["request"]["diagnosis"],diagnosis)

    def test_serialization_failure_writes_neither_frame_nor_log(self):
        with RunStore(self.folder,"split-crown-01") as run:
            run.act({"op":"observe"})
            before = (self.folder/"actions.jsonl").read_bytes()
            with self.assertRaises(TypeError):
                run.act({"op":"observe","non_json_value":object()})
            self.assertEqual((self.folder/"actions.jsonl").read_bytes(),before)
            self.assertFalse((self.folder/"frame-001.png").exists())
            self.assertEqual(len(run.records),1)


if __name__ == "__main__":
    unittest.main()
