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
from fleet import FleetShift, LOADS
from continuity.shift import Continuity
from continuity.panel import picture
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
    if getattr(game,"filed",None) and not game.view_original:
        from continuity.rebook_panel import quote_image
        return msg,quote_image(game)
    if isinstance(game,Continuity):
        return msg,picture(game,req,msg.splitlines()[0]=="OK")
    return msg, png(game, req)


def records(folder):
    log=folder/"actions.jsonl"
    return [json.loads(r) for r in log.read_text("utf8").splitlines()] if log.exists() else []


def restore(folder):
    cfg=json.loads((folder/"fixture.json").read_text("utf8"))
    if "amended" in cfg:
        from continuity.rebook import Rebooking
        cls=Rebooking
    elif cfg.get("edition")=="continuity-1":
        cls=Continuity
    else:
        cls={1:Shift,2:SplitShift,3:IncidentShift,4:FleetShift}[cfg["revision"]]
    game=cls(cfg)
    for req in cfg.get("opening", []):
        game.act(req)
    actions = records(folder)
    for n,row in enumerate(actions):
        msg, img=invoke(game,row["request"])
        if (msg != row["result"] or img != (folder/row["frame"]).read_bytes()
                or game.closed != row["closed"] or game.elapsed != row["tick"]):
            raise ValueError(f"Replay diverged at {n+1}")
    return game,actions


def serve(folder):
    game,actions=restore(folder)
    limit=game.config.get("limit",LIMIT)
    schema=SCHEMA
    if game.config["revision"]>=2:
        fields=dict(FIELDS,lane={"type":"string","enum":["LEFT","RIGHT"]},
                    dock={"type":"string","enum":["NORTH","EAST","WEST","SOUTH"]})
        if game.config["revision"]==3:
            fields["op"]={"type":"string","enum":[*FIELDS["op"]["enum"],"hold","sample"]}
        if game.config["revision"]==4:
            fields["op"]={"type":"string","enum":["observe","map","inspect","scan","test","sample",
                          "bulletins","draft","install","route","send","submit"]}
            fields["load"]={"type":"string","enum":list(LOADS),"description":"Required for send. One window only."}
            fields["rush"]={"type":"string","enum":["LEFT","RIGHT"],"description":"Optional one-use express return for a sent lane."}
            if isinstance(game,Continuity):
                fields["op"]["enum"].append("restart")
                fields["slot"]={"type":"string","description":"Required for send. Copy NEXT exactly from the board."}
                fields["rush"]["description"]="Omit unless authorized by a signed notice."
                if "amended" in game.config:
                    fields["op"]["enum"].extend(["preview","revise"])
                    fields["slot"]["description"]="For send copy NEXT. For revise use the row identifier in the quote."
                    fields["load"]["description"]="Required for send and revise. One window only."
                    fields["quote"]={"type":"string","enum":["LOCAL","FULL"],"description":"For preview and revise only."}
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
            if len(actions)>=limit or game.closed:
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
                result={"content":[dict(type="text",text=msg+f" | 剩余 {limit-len(actions)} 次"+(" | 已结班" if game.closed else "")),
                                   dict(type="image",mimeType="image/png",data=base64.b64encode(img).decode())]}
        else:
            result={}
        print(json.dumps(dict(jsonrpc="2.0",id=m["id"],result=result)),flush=True)


class Scenario:
    limit=LIMIT
    def __init__(self, revision):
        handoff=revision=="v4-handoff"
        if handoff:
            revision="v4"
        self.file=HERE/f"{revision}.json"
        self.data=json.loads(self.file.read_text("utf8"))
        self.limit=self.data.get("limit",LIMIT)
        self.rules=(HERE/"order.md").read_text("utf8")
        extra=HERE/f"{revision}-order.md"
        if extra.exists():
            self.rules=extra.read_text("utf8")
        if handoff:
            self.data["opening"]=json.loads((HERE/"v4-opening.json").read_text("utf8"))
            self.rules=(HERE/"v4-handoff.md").read_text("utf8")+"\n\n"+self.rules

    def freeze(self,folder):
        save(folder/"fixture.json", self.data)
        files=[HERE/"game.py",HERE/"display.py",HERE/"pilot.py",HERE/"lanes.py",HERE/"incident.py",HERE.parent/"engine.py",
               HERE.parent/"render.py",HERE.parent/"qoder_pilot.py"]
        if self.data["revision"]==4:
            files += [HERE/name for name in ("fleet.py","fleet_display.py","fleet_score.py")]
            files += [HERE.parent/name for name in ("task_catalog.py","upgrades/overflow.py","upgrades/floorplan.py")]
        if self.data.get("edition")=="continuity-1":
            files += [HERE/"continuity"/name for name in ("__init__.py","shift.py","panel.py","solver.py")]
            files += [HERE/"codex_run.py",HERE.parent/"codex_pilot.py",HERE.parent/"replay_view.py"]
            files += [HERE.parent/name for name in ("mcode_factory_mcp.py","upgrades/maps.py",
                      "task_ids.json","basic_levels.json","advanced/levels.json","tasks/catalog.json")]
            files += [HERE/"order.md",self.file,self.file.with_name(self.file.stem+"-order.md")]
            if "amended" in self.data:
                files += [HERE/"continuity"/name for name in ("rebook.py","rebook_score.py","rebook_panel.py")]
        for p in files:
            target=folder/"source"/p.relative_to(HERE.parent)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,target)
        save(folder/"implementation.json",{p.relative_to(HERE.parent).as_posix() if self.data.get("edition")=="continuity-1"
             else p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files})

    def server_args(self, folder):
        return [str(Path(__file__).resolve()),"--serve",str(folder)]

    def replay(self, folder):
        game,actions=restore(folder)
        write_view(folder)
        if isinstance(game,Continuity):
            save(folder/"shipments.json",game.shipments())
            save(folder/"fleet.json",game.ledger())
        else:
            save(folder/"shipments.json",game.receipts if isinstance(game,SplitShift) else game.shipped)
        if isinstance(game,FleetShift):
            save(folder/"fleet.json",dict(windows=game.history,trips=game.trips))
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
