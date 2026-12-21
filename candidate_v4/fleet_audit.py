"""Second judge: tap belts by geometry, enumerate lane calendars and test cart overlaps."""
from collections import Counter
from itertools import combinations
import json

from game import Factory, LEVEL, SITES, TARGET
from engine import DIR

SIDES = ("LEFT", "RIGHT")


def tap(cfg, plan):
    """Run manufacturing once. Dispatch choices cannot feed back into production."""
    factory = Factory.start_session()
    assert cfg["loaded"]
    for asset in plan:
        pos = SITES[asset]
        kind, d = factory.layout[pos]
        factory.layout[pos] = (kind+"_fast", d)
    cold = Factory(factory.layout)
    warm = LEVEL["warmup"]
    cold.advance(warm + 180)
    windows = [[p for t,p in cold.deliveries if warm+i*60 < t <= warm+(i+1)*60]
               for i in range(3)]
    stable = all(items and all(p == TARGET for p in items) for items in windows)
    feeders = {}
    for (x,y),(_,d) in factory.layout.items():
        dx,dy = DIR[d]
        if (x+dx,y+dy) == factory.hub:
            feeders[(x,y)] = SIDES[int(x > factory.hub[0])]
    assert sorted(feeders.values()) == list(SIDES)
    slot = tuple(cfg["inlet"])
    base = factory.sources[slot]
    products = []
    for tick in range(1,cfg["windows"]*60+1):
        swap = cfg["swap_at"] < tick <= cfg["restore_at"]
        factory.sources[slot] = (base[0],cfg["alternate"]) if swap else base
        arriving = [(tick,lane,factory.out[cell][1]) for cell,lane in sorted(feeders.items())
                    if cell in factory.out and factory.out[cell][0] <= factory.tick+1]
        prev = len(factory.deliveries)
        factory.advance(1)
        assert [r[2] for r in arriving] == [p for _,p in factory.deliveries[prev:]]
        products.extend(arriving)
    return stable,products


def destination(cfg,lane,k,disputed=False):
    mark = cfg["stamps"][lane]
    if (k-1)*60 < cfg["dispatch_at"] or mark == cfg["watermark"]:
        return "NORTH"
    if disputed:
        return "SOUTH"
    return "WEST" if mark=="RING" else "EAST"


def calendars(cfg,products,lane):
    n = cfg["windows"]
    index = SIDES.index(lane)+1
    slots = []
    for w in range(1,n+1):
        batch = [p for t,l,p in products if l==lane and (w-1)*60 < t <= w*60]
        if lane=="RIGHT" and (w-1)*60<cfg["right_from"]:
            continue
        if batch and all(p==TARGET for p in batch):
            slots.append((w,len(batch)))
    fixed = set(cfg["joint"])
    options = []
    for mask in range(1<<len(slots)):
        dispatch = {w:q for i,(w,q) in enumerate(slots) if mask & (1<<i)}
        if not fixed.issubset(dispatch):
            continue
        if any(sum(v for w,v in dispatch.items() if w<=due[0])<due[index] for due in cfg["checkpoints"]):
            continue
        occupancy = [0]*(n+1)
        trips = []
        for w in dispatch:
            end = min(n+1, w+cfg["return_after"][destination(cfg,lane,w)])
            trips.append((w,end,lane))
            for i in range(w,end):
                occupancy[i] += 1
        if max(occupancy)<=cfg["fleet"]+1:
            options.append((sum(dispatch.values()),occupancy,trips))
    return options


def enumerate_valid(cfg,products):
    """A single express trip removes exactly one cart over one contiguous interval."""
    left,right = [calendars(cfg,products,l) for l in SIDES]
    n = cfg["windows"]
    for lv,lo,lt in left:
        for rv,ro,rt in right:
            load = [a+b for a,b in zip(lo,ro)]
            peak = max(load)
            if peak>cfg["fleet"]+1:
                continue
            excess = [i for i,v in enumerate(load) if v>cfg["fleet"]]
            trips = lt+rt
            if not excess:
                yield lv+rv,trips,None
            for w,end,lane in trips:
                if not excess or (w+cfg["rush_after"]<=excess[0] and excess[-1]<end):
                    yield lv+rv,trips,(w,lane)


def bounds(cfg,products,history=()):
    n=len(history)
    caps=[None]*(n+1)
    optimum=None
    count=legal=0
    no_express=None
    for qty,trips,rush in enumerate_valid(cfg,products):
        legal+=1
        if optimum is None or qty>optimum:
            optimum=qty
            count=0
        if qty==optimum:
            count+=1
        if not rush:
            no_express=max(no_express or 0,qty)
        caps[0]=optimum
        if history:
            for k,h in enumerate(history,1):
                selected={l for w,_,l in trips if w==k}
                actual={l for l in SIDES if h["load"] in (l,"BOTH")}
                if selected!=actual or h["rush"]!=(rush[1] if rush and rush[0]==k else None):
                    break
                if any(h["docks"][l]!=destination(cfg,l,k) for l in selected):
                    break
                caps[k]=max(caps[k] or 0,qty)
    return dict(optimal=optimum, optimal_schedules=count, legal_schedules=legal, without_rush=no_express, ceilings=caps)


def crosscheck(cfg,plan="",history=()):
    rows={}
    for letters in combinations(SITES,2):
        p="".join(letters)
        if cfg["tags"][cfg["final_group"]-1] in letters:
            continue
        stable,products=tap(cfg,p)
        if stable:
            rows[p]=bounds(cfg,products,history if p==plan else ())
    return rows


def audit(folder,cfg,result,rows):
    read=lambda name: json.loads((folder/name).read_text("utf8"))
    from dispatch.pilot import restore
    session,actions=restore(folder)
    assert actions==rows and len(rows)<=cfg["limit"]
    assert result["submitted"]==session.closed
    assert session.adjudicate()==result["score"]
    plan=session.plan
    stable,products=tap(cfg,plan)
    receipts=[]
    trips=[]
    rushes=0
    docks=dict.fromkeys(SIDES,"NORTH")
    tick=0
    ledger=read("fleet.json")
    history=ledger["windows"]
    credited=Counter()
    opening=[]
    start=0
    for req in cfg.get("opening",[]):
        if req["op"]=="send":
            start+=60
        opening.append(dict(request=req,result="OK",tick=start))
    for r in opening+rows:
        req=r["request"]
        if r["result"].splitlines()[0]=="OK":
            if req["op"]=="route":
                docks[req["lane"]]=req["dock"]
            if req["op"]=="send":
                k=tick//60+1
                booked=[l for l in SIDES if req["load"] in (l,"BOTH")]
                rush=req.get("rush")
                assert not rush or rush in booked
                rushes+=bool(rush)
                assert rushes<=1 and ("RIGHT" not in booked or tick>=cfg["right_from"])
                for lane in booked:
                    d=docks[lane]
                    delay=cfg["rush_after"] if rush==lane else cfg["return_after"][d]
                    trips.append(dict(window=k,lane=lane,dock=d,due=k+delay,rush=lane==rush))
                assert sum(t["due"]>k for t in trips)<=cfg["fleet"]
                batch=[e for e in products if tick<e[0]<=tick+60]
                for t,l,p in batch:
                    if l not in booked:
                        continue
                    disputed=any(a<=cfg["dispatch_at"] and b==l and c!=TARGET for a,b,c,_,_ in receipts)
                    expected=destination(cfg,l,k,disputed)
                    receipts.append([t,l,p,docks[l],expected])
                    credited[l]+=int(p==TARGET and docks[l]==expected)
                tick+=60
                assert history[k-1]==dict(window=k,load=req["load"],rush=rush,docks=docks,
                    production={l:sum(x==l for _,x,_ in batch) for l in SIDES},
                    defects={l:sum(x==l and p!=TARGET for _,x,p in batch) for l in SIDES},
                    credited={l:credited[l] for l in SIDES})
        assert r["tick"]==tick
    assert trips==ledger["trips"] and receipts==read("shipments.json")
    scores=result["score"]
    assert scores["good_at_destination"]==sum(credited.values())
    assert scores["wrong"]==sum(p!=TARGET for _,_,p,_,_ in receipts)
    assert scores["misrouted"]==sum(a!=b for _,_,_,a,b in receipts)
    assert scores["checks"]["stable"]==(stable and bool(plan))
    plans=crosscheck(cfg,plan,history)
    maximum=max(r["optimal"] or 0 for r in plans.values())
    caps=plans.get(plan,{}).get("ceilings",[None]*(len(history)+1))
    assert scores["optimal"]==maximum and scores["prefix_ceiling"]==caps
    assert scores["passed"]==(session.closed and tick==cfg["windows"]*60 and caps[-1]==maximum)
    return dict(replayed_actions=len(rows),matched_shipments=len(receipts),matched_trips=len(trips),
                lane_credit=dict(credited),plans=plans)
