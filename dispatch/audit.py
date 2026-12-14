"""Verify shipment accounting from physical delivery events and timestamped controls."""
import json
from pathlib import Path
import sys

from game import END, Factory, LEVEL, SITES, TARGET, stock
from engine import DIR


def split_check(folder, cfg, result, rows):
    line=stock(cfg)
    start=line.tick
    feeders=[]
    for p,(kind,direction) in sorted(line.layout.items()):
        dx,dy=DIR[direction]
        if (p[0]+dx,p[1]+dy)==line.hub:
            feeders.append((p,"LEFT" if p[0]<line.hub[0] else "RIGHT"))
    assert len(feeders)==2
    docks=dict(LEFT="NORTH",RIGHT="NORTH")
    gate=dict(LEFT=False,RIGHT=False)
    events=[]
    cutoff=cfg["dispatch_at"]
    ink={"RING":"WEST","DIAMOND":"EAST"}
    inlet=tuple(cfg["inlet"]) if "inlet" in cfg else None
    original=line.sources[inlet] if inlet else None
    for row in rows:
        req=row["request"]
        if row["result"].splitlines()[0]!="OK": continue
        if req["op"]=="install":
            for asset in req["plan"].strip().upper():
                p=SITES[asset]
                old,direction=line.layout[p]
                line.layout[p]=(old+"_fast",direction)
        if req["op"]=="route": docks[req["lane"]]=req["dock"]
        if req["op"]=="release": gate[req["lane"]]=True
        if req["op"]=="hold": gate[req["lane"]]=False
        while line.tick<start+row["tick"]:
            tick=line.tick-start+1
            if inlet:
                line.sources[inlet]=(original[0],cfg["alternate"]) if cfg["swap_at"]<tick<=cfg["restore_at"] else original
            pending=[(lane,line.out[p][1]) for p,lane in feeders if p in line.out and line.out[p][0]<=start+tick]
            before=len(line.deliveries)
            line.advance(1)
            assert [v for _,v in pending]==[v for _,v in line.deliveries[before:]]
            for lane,part in pending:
                if not gate[lane]: continue
                expected="NORTH"
                if tick>cutoff and cfg["stamps"][lane]!=cfg["watermark"]:
                    disputed=any(t<=cutoff and l==lane and p!=TARGET for t,l,p,_,_ in events)
                    expected="SOUTH" if disputed else ink[cfg["stamps"][lane]]
                events.append([tick,lane,part,docks[lane],expected])
    assert events==json.loads((folder/"shipments.json").read_text("utf8"))
    score=result["score"]
    assert score["wrong"]==sum(p!=TARGET for _,_,p,_,_ in events)
    assert score["misrouted"]==sum(a!=b for _,_,_,a,b in events)
    assert score["good_at_destination"]==sum(p==TARGET and a==b for _,_,p,a,b in events)
    if result["submitted"]: assert line.tick==start+END
    return dict(replayed_actions=len(rows),matched_shipments=len(events),lane_counts={
        lane:sum(r[1]==lane for r in events) for lane in ("LEFT","RIGHT")})


def check(folder):
    read=lambda name: json.loads((folder/name).read_text("utf8"))
    cfg=read("fixture.json")
    result=read("result.json")
    rows=[json.loads(s) for s in (folder/"actions.jsonl").read_text("utf8").splitlines()]
    if cfg["revision"]>=2:
        return split_check(folder,cfg,result,rows)
    line=stock(cfg)
    start=line.tick
    first=len(line.deliveries)
    dock="NORTH"
    opened=False
    events=[]
    installed=""
    for row in rows:
        req=row["request"]
        if row["result"].splitlines()[0]!="OK":
            continue
        if req["op"]=="install":
            installed=req["plan"].strip().upper()
            for letter in installed:
                p=SITES[letter]
                kind,direction=line.layout[p]
                line.layout[p]=(kind+"_fast",direction)
        if req["op"]=="route":
            dock=req["dock"]
        if req["op"]=="release":
            opened=True
        stop=start+row["tick"]
        while line.tick<stop:
            line.advance(1)
            for tick,part in line.deliveries[first:]:
                effective=("NORTH" if tick-start<=cfg["dispatch_at"] else
                           ("WEST" if cfg["stamp"]=="RING" else "EAST"))
                if opened: events.append([tick-start,part,dock,effective])
            first=len(line.deliveries)
    assert events==read("shipments.json")
    score=result["score"]
    assert score["installed"]=="".join(sorted(installed))
    assert score["wrong"]==sum(p!=TARGET for _,p,_,_ in events)
    assert score["misrouted"]==sum(a!=b for _,_,a,b in events)
    assert score["good_at_destination"]==sum(p==TARGET and a==b for _,p,a,b in events)
    if result["submitted"]: assert line.tick-start==END
    cold=Factory(line.layout)
    cold.advance(LEVEL["warmup"]+3*60)
    windows=[]
    for i in range(3):
        lo=LEVEL["warmup"]+i*60
        items=[p for t,p in cold.deliveries if lo<t<=lo+60]
        windows.append([items.count(TARGET),len(items)-items.count(TARGET)])
    assert score["checks"]["stable"]==bool(installed and all(g>0 and b==0 for g,b in windows))
    return dict(replayed_actions=len(rows),matched_shipments=len(events),window_good_wrong=windows)


if __name__=="__main__":
    folder=Path(sys.argv[1])
    out=check(folder)
    (folder/"independent-audit.json").write_text(json.dumps(out,indent=2),"utf8")
    print(out)
