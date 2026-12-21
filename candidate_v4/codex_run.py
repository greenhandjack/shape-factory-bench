"""Run Codex against the same dispatch MCP tool and fixture used by Qoder."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from game import HERE
from candidate_v4.pilot import Scenario, records
from codex_pilot import play, save


class DispatchHost:
    def __init__(self, revision):
        self.scenario=Scenario(revision)
        self.action_limit=self.scenario.limit
        self.actions=[]
        self.closed=False
        self.proc=None
        self.seq=0

    @property
    def exhausted(self):
        return len(self.actions)>=self.action_limit

    def request(self, method, params):
        self.seq+=1
        payload=dict(jsonrpc="2.0",id=self.seq,method=method,params=params)
        self.proc.stdin.write(json.dumps(payload)+"\n")
        self.proc.stdin.flush()
        reply=json.loads(self.proc.stdout.readline())
        if reply.get("id")!=self.seq or "error" in reply:
            raise RuntimeError(f"Factory server failed on {method}")
        return reply["result"]

    def start(self, folder):
        self.folder=folder
        self.scenario.freeze(folder)
        self.proc=subprocess.Popen([sys.executable,*self.scenario.server_args(folder)],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf8")
        self.request("initialize",dict(protocolVersion="2024-11-05",capabilities={},clientInfo={"name":"factory-bridge","version":"1"}))
        self.tool,=self.request("tools/list",{})["tools"]
        save(folder/"factory-tool.json",self.tool)
        print(folder,flush=True)
        return self

    def act(self, args):
        res=self.request("tools/call",dict(name="factory",arguments=args))
        parts={c["type"]:c for c in res["content"]}
        if res.get("isError") or "image" not in parts:
            raise RuntimeError("Factory did not return an observation")
        self.actions=records(self.folder)
        last=self.actions[-1]
        self.closed=last["closed"]
        img=parts["image"]["data"]
        if base64.b64decode(img)!=(self.folder/last["frame"]).read_bytes():
            raise RuntimeError("Factory screenshot differs from the artifact")
        return dict(message=last["result"],feedback=parts["text"]["text"],image=img)

    def close(self):
        if self.proc is not None:
            self.proc.stdin.close()
            try: self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
            self.proc.stdout.close()


def check_parity(revision, reference):
    host=DispatchHost(revision)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            folder=Path(tmp)
            host.start(folder)
            assert host.scenario.data==json.loads((reference/"fixture.json").read_text("utf8"))
            assert host.scenario.rules==(reference/"rules.md").read_text("utf8")
            assert hashlib.sha256(host.scenario.rules.encode()).hexdigest()==json.loads((reference/"config.json").read_text("utf8"))["rules_sha256"]
            expected=records(reference)
            for row in expected:
                response=host.act(row["request"])
                assert row==host.actions[-1]
                assert base64.b64decode(response["image"])==(reference/row["frame"]).read_bytes()
            print(f"Matched reference task, fixture and {len(expected)} frames.")
        finally:
            host.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision",choices=["v1","v2","v3","v4","v4-final","v4-rebook"])
    parser.add_argument("--model",default="gpt-6-astra")
    parser.add_argument("--check-reference",type=Path)
    args=parser.parse_args()
    if args.check_reference:
        check_parity(args.revision,args.check_reference)
    else:
        host=DispatchHost(args.revision)
        try:
            ok=play("shift-dispatch-"+args.revision,args.model,False,host)
        finally:
            host.close()
        raise SystemExit(0 if ok else 1)
