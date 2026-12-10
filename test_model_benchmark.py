"""Check experiment isolation and outcome reporting without calling a model."""
import json
import os
from pathlib import Path
import tempfile
import subprocess
import sys
import shutil
import tomllib
import unittest

from model_benchmark import frozen_rules, inspect_events, load_resume, private_config, should_stop_run, write_summary


class ModelBenchmarkTests(unittest.TestCase):
    def test_task_budget_exhaustion_does_not_block_independent_later_tasks(self):
        timed=dict(error="Wall-clock limit (900 seconds)",actions=70,evidence_verified=False,valid_protocol=False)
        self.assertFalse(should_stop_run(timed))
        self.assertTrue(should_stop_run(dict(timed,actions=0)))
        self.assertTrue(should_stop_run(dict(timed,error="Transport closed")))

    def test_resume_preserves_finalized_results_and_rejects_unknown_partial_state(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);snapshot=root/"runner-snapshot";snapshot.mkdir()
            (snapshot/"engine.py").write_text("# fixture\n","utf8")
            import hashlib
            digest=hashlib.sha256((snapshot/"engine.py").read_bytes()).hexdigest()
            plan=[dict(trial="done",lesson="B01"),dict(trial="unseen",lesson="B02")]
            metadata=dict(model="fixture",effort="high",provider="test",hashes={"engine.py":digest},plan=plan)
            (root/"metadata.json").write_text(json.dumps(metadata),"utf8")
            folder=root/"trials/done";folder.mkdir(parents=True)
            result=dict(trial="done",actions=3,completion="passed")
            original=json.dumps(result).encode();(folder/"result.json").write_bytes(original)
            _,rows=load_resume(root,"fixture","high","test")
            self.assertEqual(rows,[result]);self.assertEqual((folder/"result.json").read_bytes(),original)
            (root/"trials/unseen").mkdir()
            with self.assertRaisesRegex(ValueError,"Unfinalized trial"):
                load_resume(root,"fixture","high","test")

    def test_private_configuration_exposes_only_factory(self):
        config = {"model_provider":"test", "model_providers":{"test":{"base_url":"http://localhost/v1","requires_openai_auth":True}}}
        parsed = tomllib.loads(private_config(config,"test-model","high","python",Path("trial"),"shift-change"))
        self.assertEqual(set(parsed["mcp_servers"]),{"factory"})
        self.assertEqual(parsed["mcp_servers"]["factory"]["enabled_tools"],["factory"])
        self.assertTrue(all(value is False for value in parsed["features"].values()))
        self.assertEqual(parsed["sandbox_mode"],"read-only")
        self.assertEqual(parsed["project_doc_max_bytes"],0)
        self.assertNotIn("reference",str(parsed["mcp_servers"]["factory"]["args"]))

    def test_failed_tool_call_is_preserved_without_fabricating_an_observation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"events.jsonl"
            item = {"type":"mcp_tool_call","server":"factory","tool":"factory","status":"failed",
                    "result":None,"error":{"message":"user cancelled MCP tool call"}}
            path.write_text(json.dumps({"type":"item.completed","item":item})+"\n","utf8")
            data = inspect_events(path)
            self.assertEqual(data["image_returns"],0)
            self.assertEqual(data["failed_tool_calls"],[item["error"]])

    def test_summary_keeps_diagnosis_pending_and_excludes_environment_failures(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            metadata = dict(model="test",effort="high",protocol="baseline",codex_version="fixture",plan=[1,2])
            row = dict(trial="one",task_id="SF-010",submitted=True,score={"passed":True},
                       valid_protocol=True,evidence_verified=True,error=None,completion="diagnosis_pending_review",
                       actions=3,wall_seconds=1)
            failed = dict(row,trial="two",valid_protocol=False,evidence_verified=False,error="transport",completion="environment_excluded",score=None)
            write_summary(root,metadata,[row,failed])
            data = json.loads((root/"summary.json").read_text("utf8"))
            self.assertEqual(data["attempted"],2)
            self.assertEqual(data["evidence_valid_trials"],1)
            self.assertEqual(data["automatically_passed"],1)
            self.assertEqual(data["diagnosis_pending_review"],1)

    def test_review_packet_links_real_tests_and_leaves_scores_blank(self):
        from task_catalog import ROOT
        code = '''
import json,sys
from pathlib import Path
from run_store import RunStore
p=Path(sys.argv[1])
with RunStore(p,'shift-change') as run:
    run.act({'op':'observe'})
    run.act({'op':'test'})
    run.act({'op':'edit','edits':[[5,8,'belt','W'],[0,11,'yellow_fast','E'],[6,1,'cyan_fast','S']]})
    run.act({'op':'test'})
    run.act({'op':'submit','diagnosis':'Fixture, not a model result.'})
    result=dict(lesson='shift-change',submitted=True,score=run.session.game.score(),actions=len(run.records))
(p/'result.json').write_text(json.dumps(result),'utf8')
'''
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)/"trial"
            env = dict(os.environ,FACTORY_LESSON="shift-change",PYTHONDONTWRITEBYTECODE="1",PYTHONIOENCODING="utf-8")
            created = subprocess.run([sys.executable,"-B","-c",code,str(folder)],cwd=ROOT,env=env,capture_output=True,text=True)
            self.assertEqual(created.returncode,0,created.stderr)
            built = subprocess.run([sys.executable,"-B","review_packet.py",str(folder)],cwd=ROOT,env=env,capture_output=True,text=True)
            self.assertEqual(built.returncode,0,built.stderr)
            packet = folder/"diagnosis-review"
            rubric = json.loads((packet/"rubric.json").read_text("utf8"))
            evidence = json.loads((packet/"evidence.json").read_text("utf8"))
            self.assertEqual(rubric["status"],"pending_human_review")
            self.assertTrue(all(item["score"] is None for item in rubric["criteria"]))
            self.assertEqual([stage["score"]["correct"] for stage in evidence["stages"]],[[10,10,10],[60,60,60],[60,60,60]])
            self.assertEqual(len(evidence["stages"][1]["changes_since_previous_test"]),3)
            self.assertTrue((packet/"REVIEW.md").exists())

    def test_intervention_metric_requires_a_real_before_test_and_single_change(self):
        from compare_protocols import intervention_metrics
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            save = folder/"snapshot/repairs/shift-change/save.json"
            save.parent.mkdir(parents=True)
            save.write_text(json.dumps([[1,1,"turn","E"],[2,1,"red","E"]]),"utf8")
            (folder/"manifest.json").write_text(json.dumps({"lesson":"shift-change"}),"utf8")
            (folder/"blueprint.json").write_text(json.dumps([[1,1,"belt","E"],[2,1,"red_fast","E"]]),"utf8")
            a = dict(cell=[1,1],before=["turn","E"],after=["belt","E"])
            b = dict(cell=[2,1],before=["red","E"],after=["red_fast","E"])
            def stage(changes):
                return dict(operation="test",frame="fixture.png",changes_since_previous_test=changes)
            self.assertEqual(intervention_metrics(folder,{"stages":[stage([a]) ]})["independently_tested_cells"],0)
            self.assertEqual(intervention_metrics(folder,{"stages":[stage([]),stage([a,b]) ]})["independently_tested_cells"],0)
            metric = intervention_metrics(folder,{"stages":[stage([]),stage([a]),stage([b])]})
            self.assertEqual(metric["independently_tested_cells"],2)
            self.assertEqual(metric["isolated_intervention_coverage"],1)

    def test_frozen_mcp_source_is_used_instead_of_the_working_directory(self):
        from task_catalog import ROOT
        from run_store import source_files
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); frozen = root/"frozen"; work = root/"work"; trial=root/"trial"
            frozen.mkdir();work.mkdir()
            for relative in source_files()+["run_store.py","mcode_factory_mcp.py"]:
                destination=frozen/relative;destination.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(ROOT/relative,destination)
            marker = "# frozen-source-regression-marker"
            engine=frozen/"engine.py";engine.write_text(engine.read_text("utf8")+"\n"+marker+"\n","utf8")
            public_rules=frozen/"repairs/shift-change/task.md"
            public_rules.write_text(public_rules.read_text("utf8")+"\nFROZEN_PUBLIC_RULES_MARKER\n","utf8")
            self.assertIn("FROZEN_PUBLIC_RULES_MARKER",frozen_rules(frozen,"shift-change"))
            (work/"engine.py").write_text("raise RuntimeError('Live workspace must not be loaded')\n","utf8")
            config=tomllib.loads(private_config({},"test","high",sys.executable,trial,"shift-change",frozen))
            tool=config["mcp_servers"]["factory"]
            request={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"factory","arguments":{"op":"observe"}}}
            process=subprocess.run([tool["command"],*tool["args"]],cwd=work,input=json.dumps(request)+"\n",capture_output=True,text=True)
            self.assertEqual(process.returncode,0,process.stderr)
            self.assertEqual(json.loads(process.stdout)["result"]["content"][0]["text"],"OK")
            self.assertIn(marker,(trial/"snapshot/engine.py").read_text("utf8"))

    def test_audit_summary_separates_protocols_and_evaluator_versions(self):
        from benchmark import write_report
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            row=dict(ok=True,lesson="shift-change",task_id="SF-010",model="fixture",agent="test",thinking="high",
                     protocol="baseline",evaluation_fingerprint="a"*64,provider="test",automatic_passed=True,
                     completion="diagnosis_pending_review",verified_frames=1,snapshot_verified=True)
            rows=[row,dict(row,protocol="evidence"),dict(row,evaluation_fingerprint="b"*64)]
            self.assertTrue(write_report(root,"audit",rows))
            groups=json.loads((root/"audit.json").read_text("utf8"))["groups"]
            self.assertEqual(len(groups),3)
            self.assertTrue(all(group["valid_trials"]==1 for group in groups))


if __name__ == "__main__":
    unittest.main()
