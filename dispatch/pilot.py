"""Blind Qoder runner, restricted game server and action-by-action replay."""
import argparse
import base64
import hashlib
import json
import shutil
from pathlib import Path
import sys
from game import HERE, LIMIT, Shift
from lanes import SplitShift
from incident import IncidentShift
from display import png
from qoder_pilot import run, save
from replay_view import write_view

FIELDS = {"op":{"type":"string","enum":["observe","map","inspect","scan","test","bulletins","draft","install","next","route","release","submit"]},
          "plan":{"type":"string"}, "x":{"type":"integer"}, "y":{"type":"integer"},
          "dock":{"type":"string","enum":["NORTH","WEST","EAST"]},"reason":{"type":"string"}}
SCHEMA = {"type":"object","properties":FIELDS,"required":["op"],"additionalProperties":False}


def invoke(game, req):
    try:
        msg = game.act(req)
    except ValueError as e:
        msg = str(e)
    return msg, png(game, req)


def records(folder):
    log=folder/"actions.jsonl"
    return [json.loads(r) for r in log.read_text("utf8").splitlines()] if log.exists() else []


def restore(folder):
    cfg=json.loads((folder/"fixture.json").read_text("utf8"))
    game = {1:Shift,2:SplitShift,3:IncidentShift}[cfg["revision"]](cfg)
    actions = records(folder)
    for n,row in enumerate(actions):
        msg, img=invoke(game,row["request"])
        if (msg != row["result"] or img != (folder/row["frame"]).read_bytes()
                or game.closed != row["closed"] or game.elapsed != row["tick"]):
            raise ValueError(f"Replay diverged at {n+1}")
    return game,actions


def serve(folder):
    game,actions=restore(folder)
    schema=SCHEMA
    if game.config["revision"]>=2:
        fields=dict(FIELDS,lane={"type":"string","enum":["LEFT","RIGHT"]},
                    dock={"type":"string","enum":["NORTH","EAST","WEST","SOUTH"]})
        if game.config["revision"]==3:
            fields["op"]={"type":"string","enum":[*FIELDS["op"]["enum"],"hold","sample"]}
        schema=dict(SCHEMA,properties=fields)
    for line in sys.stdin:
        m=json.loads(line)
        if "id" not in m: continue
        method=m["method"]
        if method=="initialize":
            result=dict(protocolVersion=m["params"]["protocolVersion"],capabilities={"tools":{}},serverInfo={"name":"game","version":"1"})
        elif method=="tools/list":
            result={"tools":[dict(name="factory",description="Operate the dispatch shift. Start with observe. State and samples appear in the PNG. Read dispatched notices.",inputSchema=schema)]}
        elif method=="tools/call" and m["params"].get("name")=="factory":
            if len(actions)>=LIMIT or game.closed:
                result={"isError":True,"content":[{"type":"text","text":"班次已锁定。"}]}
            else:
                req=m["params"].get("arguments",{})
                msg,img=invoke(game,req)
                name=f"frame-{len(actions):03}.png"
                (folder/name).write_bytes(img)
                row=dict(request=req,result=msg,frame=name,closed=game.closed,tick=game.elapsed)
                with (folder/"actions.jsonl").open("a",encoding="utf8") as log:
                    print(json.dumps(row),file=log)
                actions.append(row)
                result={"content":[dict(type="text",text=msg+f" | 剩余 {LIMIT-len(actions)} 次"+(" | 已结班" if game.closed else "")),
                                   dict(type="image",mimeType="image/png",data=base64.b64encode(img).decode())]}
        else:
            result={}
        print(json.dumps(dict(jsonrpc="2.0",id=m["id"],result=result)),flush=True)


class Scenario:
    limit=LIMIT
    def __init__(self, revision):
        self.file=HERE/f"{revision}.json"
        self.data=json.loads(self.file.read_text("utf8"))
        self.rules=(HERE/"order.md").read_text("utf8")
        extra=HERE/f"{revision}-order.md"
        if extra.exists():
            self.rules=extra.read_text("utf8")

    def freeze(self,folder):
        save(folder/"fixture.json", self.data)
        files=[HERE/"game.py",HERE/"display.py",HERE/"pilot.py",HERE/"lanes.py",HERE/"incident.py",HERE.parent/"engine.py",
               HERE.parent/"render.py",HERE.parent/"qoder_pilot.py"]
        for p in files:
            target=folder/"source"/p.relative_to(HERE.parent)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,target)
        save(folder/"implementation.json",{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files})

    def server_args(self, folder):
        return [str(Path(__file__).resolve()),"--serve",str(folder)]

    def replay(self, folder):
        game,actions=restore(folder)
        write_view(folder)
        save(folder/"shipments.json",game.receipts if isinstance(game,SplitShift) else game.shipped)
        return dict(actions=len(actions),verified_frames=len(actions),submitted=game.closed,
                    notices=game.notices,score=game.adjudicate())


if __name__=="__main__":
    if sys.argv[1:2]==["--serve"]:
        sys.stdin.reconfigure(encoding="utf8")
        serve(Path(sys.argv[2]))
    else:
        parser=argparse.ArgumentParser()
        parser.add_argument("revision")
        parser.add_argument("--cli",type=Path,required=True)
        args=parser.parse_args()
        args.task="shift-dispatch-"+args.revision
        args.model="Qwen4-Max"
        args.version=json.loads((args.cli.parent.parent/"package.json").read_text("utf8"))["version"]
        raise SystemExit(run(args,Scenario(args.revision)))
