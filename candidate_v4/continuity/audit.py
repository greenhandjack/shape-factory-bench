"""Independent schedule certificate and event audit.

Use the physical hub geometry for the two streams. Build complete LEFT and
RIGHT calendars separately and superimpose their vehicle occupancy intervals.
No transition, value function or answer from the production judge is used.
"""
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, product
import hashlib
import json

from fleet_audit import tap, destination, SIDES
from game import TARGET, SITES

# L,R and B are single-side and both-side dispatches. Lowercase means
# express return: l/r for a single trip, x/y for the left/right cart in BOTH.
CODE={(False,False):"-",(True,False):"L",(False,True):"R",(True,True):"B"}
EXPRESS={("L",0):"l",("R",1):"r",("B",0):"x",("B",1):"y"}


def require(condition,description):
    if not condition:
        raise ValueError(description)


@lru_cache(maxsize=6)
def eligible(inventory):
    cfg=json.loads(inventory)
    approved={}
    for pair in combinations(SITES,2):
        if cfg["tags"][cfg["final_group"]-1] in pair:
            continue
        plan="".join(pair)
        stable,products=tap(cfg,plan)
        right=[p for t,l,p in products if 120<t<=180 and l=="RIGHT"]
        if stable and len(right)>=30 and all(p==TARGET for p in right):
            approved[plan]=tuple(products)
    return approved


def physical(cfg):
    return eligible(json.dumps(cfg,sort_keys=True))


def lane_plans(cfg,products,side,lo,hi,must,initial):
    lane=SIDES[side]
    batches=defaultdict(list)
    for t,l,p in products:
        w=(t-1)//60+1
        if l==lane and lo<=w<=hi:
            batches[w].append(p)
    allowed={w for w,parts in batches.items() if all(p==TARGET for p in parts)
             and (side==0 or (w-1)*60>=cfg["right_from"])}
    if not must<=allowed:
        return
    free=sorted(allowed-must)
    tests=[(row[0],row[side+1]) for row in cfg["checkpoints"] if lo<=row[0]<=hi]
    for flags in product((0,1),repeat=len(free)):
        used=must|{w for w,v in zip(free,flags) if v}
        if any(initial+sum(len(batches[w]) for w in used if w<=bound)<qty for bound,qty in tests):
            continue
        trips=tuple((w,side,w+cfg["return_after"][destination(cfg,lane,w)]) for w in sorted(used))
        overlap=tuple(sum(w<=now<end for w,_,end in trips) for now in range(lo,hi+1))
        yield used,trips,overlap,initial+sum(len(batches[w]) for w in used)


def combine(cfg,products,lo,hi,must,initial=(0,0),outstanding=()):
    """A voucher removes one cart only between its expedited and normal return."""
    dates=range(lo,hi+1)
    opening=tuple(sum(due>now for due in outstanding) for now in dates)
    fleet=cfg["fleet"]
    early=cfg["rush_after"]
    right=list(lane_plans(cfg,products,1,lo,hi,must,initial[1]))
    for ls,lt,lv,left in lane_plans(cfg,products,0,lo,hi,must,initial[0]):
        left_busy=tuple(a+b for a,b in zip(opening,lv))
        for rs,rt,rv,rqty in right:
            # Find all shortages if no voucher is used.
            over=[]
            for w,a,b in zip(dates,left_busy,rv):
                if a+b>fleet+1:
                    break
                if a+b>fleet:
                    over.append(w)
            else:
                trips=lt+rt
                coupons=[] if over else [None]
                coupons.extend((w,side) for w,side,end in trips
                               if w>cfg["review"] and (not over or (w+early<=over[0] and end>over[-1])))
                if not coupons:
                    continue
                code="".join(CODE[w in ls,w in rs] for w in dates)
                for coupon in coupons:
                    word=code
                    if coupon:
                        w,side=coupon
                        i=w-lo
                        word=code[:i]+EXPRESS[code[i],side]+code[i+1:]
                    pending=tuple(sorted((w+early if coupon==(w,side) else due)
                                         for w,side,due in trips if (w+early if coupon==(w,side) else due)>hi+1))
                    yield word,(left,rqty),pending


def catalog(cfg,products):
    """Retain every feasible branch suffix under the full common decisions."""
    review,lock,end=cfg["review"],cfg["lock"],cfg["windows"]
    openings=list(combine(cfg,products,1,review,set()))
    starts={(amounts,busy) for _,amounts,busy in openings}
    require(len(starts)==1,"Qualification paths must leave equivalent planning states")
    initial,outstanding=starts.pop()
    begin=review+1
    prefixes={word for word,_,_ in combine(cfg,products,begin,lock,set(),initial,outstanding)}
    branch={}
    for b,joint in cfg["branches"].items():
        table=defaultdict(dict)
        for word,quantities,_ in combine(cfg,products,begin,end,set(joint),initial,outstanding):
            prefix=word[:lock-review]
            require(prefix in prefixes,"Branch violated a shared constraint")
            table[prefix][word[lock-review:]]=sum(quantities)
        branch[b]=dict(table)
    return dict(openings=sorted(row[0] for row in openings),initial=list(initial),busy=list(outstanding),
                prefixes=sorted(prefixes),branch=branch)


def certificate(book):
    tables=book["branch"]
    by_branch={b:{p:max(rows.values()) for p,rows in t.items()} for b,t in tables.items()}
    shared=sorted(set.intersection(*(set(t) for t in tables.values())))
    worst={p:min(t[p] for t in by_branch.values()) for p in shared}
    ceiling=max(worst.values())
    winners=[p for p,v in worst.items() if v==ceiling]
    winning={p:{b:sorted(suf for suf,value in table[p].items() if value>=ceiling)
                 for b,table in tables.items()} for p in winners}
    return dict(qualification=book["openings"],initial=book["initial"],returns=book["busy"],
                qualified_prefixes=len(book["prefixes"]),jointly_feasible=len(shared),
                individual_optima={b:max(v.values()) for b,v in by_branch.items()},
                optimum=ceiling,winning=winning,
                first_decision={letter:max((v for p,v in worst.items() if p[0]==letter),default=None)
                                for letter in sorted({p[0] for p in book["prefixes"]})},
                prefix_values={p:{b:t.get(p) for b,t in by_branch.items()} for p in book["prefixes"]})


def trace_requests(rows):
    """Recover the three accepted command streams, keeping failed trials separate."""
    attempts=[]
    segments={"W":[]}
    branch="W"
    installed=""
    dock=dict.fromkeys(SIDES,"NORTH")
    for row in rows:
        if row["result"].splitlines()[0]!="OK":
            continue
        r=row["request"]
        if r["op"]=="install":
            installed="".join(sorted(r["plan"].strip().upper()))
        if r["op"]=="restart":
            attempts.append(segments["W"])
            segments["W"]=[]
            dock=dict.fromkeys(SIDES,"NORTH")
        if r["op"]=="route":
            dock[r["lane"]]=r["dock"]
        if r["op"]=="send":
            slot=r["slot"]
            require(slot[0]==branch,"Wrong scenario in accepted send")
            segments[branch].append((r,dock.copy()))
            if slot=="W9":
                shared_dock=dock.copy()
                segments.update(A=[],B=[])
                branch="A"
            if slot=="A17":
                branch="B"
                dock=shared_dock.copy()
    return installed,attempts,segments


def recount(cfg,products,stream):
    dates=defaultdict(list)
    for t,lane,part in products:
        dates[(t-1)//60+1].append((t,lane,part))
    trips=[]
    receipts=[]
    credited=dict.fromkeys(SIDES,0)
    windows=[]
    code=""
    good_schedule=True
    valid_prefix=[]
    for k,(req,docks) in enumerate(stream,1):
        require(int(req["slot"][1:])==k,"Out-of-order delivery window")
        lanes=[lane for lane in SIDES if req["load"] in ("BOTH",lane)]
        rush=req.get("rush")
        require(not rush or (k>cfg["review"] and rush in lanes and not any(t["rush"] for t in trips)),
                "Invalid express voucher")
        require("RIGHT" not in lanes or (k-1)*60>=cfg["right_from"],"Premature right dispatch")
        letter=CODE["LEFT" in lanes,"RIGHT" in lanes]
        code+=EXPRESS[letter,SIDES.index(rush)] if rush else letter
        for lane in lanes:
            delay=cfg["rush_after"] if rush==lane else cfg["return_after"][docks[lane]]
            trips.append(dict(window=k,lane=lane,dock=docks[lane],due=k+delay,rush=rush==lane))
        require(sum(t["due"]>k for t in trips)<=cfg["fleet"],"Too many carts in use")
        counts=dict.fromkeys(SIDES,0)
        defects=dict.fromkeys(SIDES,0)
        for t,lane,part in dates[k]:
            counts[lane]+=1
            defects[lane]+=int(part!=TARGET)
            if lane in lanes:
                expected=destination(cfg,lane,k)
                good=(docks[lane]==expected and part==TARGET)
                receipts.append([t,lane,part,docks[lane],expected])
                credited[lane]+=int(good)
                good_schedule &= good
        valid_prefix.append(good_schedule)
        windows.append(dict(window=k,load=req["load"],rush=rush,docks=docks,
                            production=counts,defects=defects,credited=credited.copy()))
    ledger=dict(windows=windows,trips=trips,credited=credited,shipped=len(receipts),
                wrong=sum(p!=TARGET for _,_,p,_,_ in receipts),misrouted=sum(a!=e for _,_,_,a,e in receipts))
    return ledger,receipts,code,valid_prefix


def possible_caps(cfg,book,paths):
    """Exhaustively filter the completed schedules by the trace observed so far."""
    n=cfg["review"]
    k=cfg["lock"]
    cert=certificate(book)
    common=paths["W"][2]
    result=[]
    ceiling=None
    for i,ok in enumerate(paths["W"][3],1):
        keep=ok and any(start.startswith(common[:min(i,n)]) for start in book["openings"])
        values=[min(v.values()) for p,v in cert["prefix_values"].items()
                if p.startswith(common[n:i]) and None not in v.values()]
        ceiling=max(values,default=None) if keep else None
        result.append(dict(slot=f"W{i}",ceiling=ceiling))
    if len(paths)==1:
        return result
    pools={b:entries.get(common[n:],{}) for b,entries in book["branch"].items()}
    remaining={b:max(t.values(),default=None) for b,t in pools.items()}
    for b in ("A","B"):
        _,_,code,valid=paths[b]
        for i,ok in enumerate(valid[k:],1):
            options=[v for p,v in pools[b].items() if p.startswith(code[k:k+i])]
            remaining[b]=max(options,default=None) if ok and common[:n] in book["openings"] else None
            ceiling=min(remaining.values()) if ceiling is not None and None not in remaining.values() else None
            result.append(dict(slot=b+str(k+i),ceiling=ceiling,branch_ceiling=remaining[b]))
    return result


def audit(folder,cfg,result,rows):
    # Replay and verify hashes in memory instead of relying on archived PNG files.
    from text_session import verify
    from text_dispatch import ShiftGame
    read=lambda name: json.loads((folder/name).read_text("utf8"))
    task="shift-dispatch-v4-rebook"
    require(len(rows)==verify(task,folder)==result["actions"]==result["verified_frames"]<=cfg["limit"],"Action count mismatch")
    wrapper=ShiftGame(task)
    require(wrapper.level==cfg, "Scenario mismatch")
    for row in rows:
        wrapper.act(row["request"])
    game=wrapper.g
    require(result["submitted"]==game.closed,"Record does not replay")
    require(read("notices.json")==game.notices,"Notice log mismatch")
    require(game.ledger()==read("fleet.json"),"Replayed ledger mismatch")
    require(game.adjudicate()==result["score"],"Replayed verdict mismatch")
    score=result["score"]
    installed,attempts,segments=trace_requests(rows)
    eligible_plans=physical(cfg)
    require(len(eligible_plans)==1,"This edition requires a unique commissioning decision")
    require(not installed or installed in eligible_plans,"Failed commissioning")
    products=next(iter(eligible_plans.values()))
    book=catalog(cfg,products)
    cert=certificate(book)
    require(cert["optimum"]==score["optimal"] and cert["individual_optima"]==score["single_optimal"],
            "The two optimizers disagree")
    ledger=read("fleet.json")
    require(len(attempts)==len(ledger["restarted"])==score["restarts"],"Restart count mismatch")
    for stream,saved in zip(attempts,ledger["restarted"]):
        attempt,_,code,flags=recount(cfg,products,stream)
        require(attempt==saved and len(code)==cfg["review"] and not (all(flags) and code in book["openings"]),
                "Invalid rehearsal restart")
    paths={}
    actual={}
    common=segments["W"]
    for b,stream in segments.items():
        paths[b]=recount(cfg,products,stream if b=="W" else common+stream)
        entry,pieces,_,_=paths[b]
        require(entry==(ledger["shared"] if b=="W" else ledger["branches"][b]),"Wrong vehicle or product count")
        actual[b]=[r for r in pieces if b=="W" or r[0]>cfg["lock"]*60]
    require(actual==read("shipments.json"),"Wrong shipment stream")
    require(possible_caps(cfg,book,paths)==score["prefix_ceiling"],"Window-by-window optimality mismatch")
    if len(paths)>1:
        require(ledger["snapshots"]["A"]==ledger["snapshots"]["B"],"The two starting states differ")
    valid={}
    for b,table in book["branch"].items():
        if b not in paths:
            continue
        data,_,word,quality=paths[b]
        value=table.get(word[cfg["review"]:cfg["lock"]],{}).get(word[cfg["lock"]:])
        legal=word[:cfg["review"]] in book["openings"] and all(quality) and value is not None
        require(score["branches"][b]["valid"]==legal,"Branch compliance mismatch")
        if legal:
            require(sum(data["credited"].values())==value,"Wrong shipment value")
            valid[b]=value
    floor=min(valid.values()) if len(valid)==2 else None
    passed=result["submitted"] and floor==cert["optimum"]
    quotes={}
    if "amended" in cfg:
        from continuity.rebook_audit import check_quotes
        quotes=check_quotes(cfg,products,score,ledger,rows,paths)
        require(score["initial_pass"]==(floor==cert["optimum"]),"Wrong original order verdict")
        passed=passed and len(quotes)==2 and all(v["passed"] for v in quotes.values())
    require(score["guaranteed"]==floor and score["passed"]==passed,"Wrong robust verdict")
    return dict(replayed_actions=len(rows),matched_shipments=sum(map(len,actual.values())),
                matched_bounds=len(score["prefix_ceiling"]),rehearsals=len(attempts),
                qualified_plans=sorted(eligible_plans),shared_feasible=cert["jointly_feasible"],
                maximum=cert["optimum"],guaranteed=floor,passed=passed,quotes=quotes)
