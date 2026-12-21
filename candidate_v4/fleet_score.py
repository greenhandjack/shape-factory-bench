"""Offline only. Enumerate installations, then solve each feasible transport schedule."""
from functools import lru_cache
from itertools import combinations

from fleet import LOADS
from game import SITES, TARGET, acceptable, cold, install, stock
from incident import feed_change
from lanes import LANES, advance_line


def production(cfg, plan):
    line = stock(cfg)
    install(line, plan)
    original = line.sources[tuple(cfg["inlet"])][1]
    rows = []
    for i in range(cfg["windows"]):
        feed_change(line, cfg, 60*i, original)
        events = advance_line(line, 60)
        rows.append({lane: (sum(l == lane and p == TARGET for _,l,p in events),
                            sum(l == lane and p != TARGET for _,l,p in events))
                     for lane in LANES})
    return rows


def best_schedule(cfg, plan, history=(), express=True):
    # A compliant trace can never enter the disputed-cargo rerouting branch.
    other = next(l for l in LANES if cfg["stamps"][l] != cfg["watermark"])
    alternate = {"RING":"WEST", "DIAMOND":"EAST"}[cfg["stamps"][other]]
    table = production(cfg, plan)
    due = {k:(a,b) for k,a,b in cfg["checkpoints"]}
    n = len(table)
    moves = {}
    for k,row in enumerate(table,1):
        options = []
        for load,lanes in LOADS.items():
            if k in cfg["joint"] and load != "BOTH":
                continue
            if "RIGHT" in lanes and (k-1)*60 < cfg["right_from"]:
                continue
            if any(row[l][1] or not row[l][0] for l in lanes):
                continue
            docks = {l:alternate if l==other and (k-1)*60 >= cfg["dispatch_at"] else "NORTH"
                     for l in lanes}
            for rush in (None,*lanes):
                times = tuple(k + (cfg["rush_after"] if rush==l else cfg["return_after"][dock])
                              for l,dock in docks.items())
                qty = tuple(row[l][0] if l in lanes else 0 for l in LANES)
                options.append((load, rush, docks, times, qty))
        moves[k] = options

    def follow(state, move):
        k, busy, coupon, left, right = state
        _, rush, _, new, (a,b) = move
        if len(new)+len(busy)>cfg["fleet"] or (rush and not coupon):
            return None
        need_l,need_r=due.get(k,(0,0))
        if left+a<need_l or right+b<need_r:
            return None
        return (k+1,tuple(sorted(w for w in busy+new if w>k+1)),coupon and not rush,left+a,right+b)

    @lru_cache(None)
    def solve(state):
        k, _, _, left, right = state
        if k>n:
            return left+right, 1, ()
        value, count, path = None, 0, ()
        for m in moves[k]:
            nxt = follow(state,m)
            if nxt is None:
                continue
            v,c,tail=solve(nxt)
            if v is None:
                continue
            if value is None or v>value:
                value, count, path = v, 0, (m[:2],)+tail
            if v==value:
                count += c
        return value,count,path

    state=(1,(),express,0,0)
    optimum, total, example=solve(state)
    ceiling=[optimum]
    for row in history:
        nxt=None
        if state is not None:
            for m in moves[state[0]]:
                if (m[:2]==(row["load"],row["rush"])
                      and all(row["docks"][l]==dock for l,dock in m[2].items())):
                    nxt=follow(state,m)
                    break
        state=nxt
        ceiling.append(None if state is None else solve(state)[0])
    return dict(optimal=optimum, count=total, example=example, ceiling=ceiling, production=table)


def oracle(cfg, plan="", history=()):
    locked=cfg["tags"][cfg["final_group"]-1]
    candidates={}
    for a,b in combinations(SITES,2):
        p=a+b
        if locked not in p and acceptable(cold(p)):
            candidates[p]=best_schedule(cfg,p,history if p==plan else ())
    optimum=max(row["optimal"] for row in candidates.values() if row["optimal"] is not None)
    return optimum,candidates


def evaluate(s):
    cfg=s.config
    optimum, candidates=oracle(cfg,s.plan,s.history)
    wrong=sum(p!=TARGET for _,_,p,_,_ in s.receipts)
    misroute=sum(a!=b for _,_,_,a,b in s.receipts)
    good=sum(s.credited.values())
    locked=cfg["tags"][cfg["final_group"]-1]
    milestones={}
    for k,l,r in cfg["checkpoints"]:
        credit=s.history[k-1]["credited"] if k<=len(s.history) else None
        milestones[f"W{k}"]=None if credit is None else credit["LEFT"]>=l and credit["RIGHT"]>=r
    joint={}
    for k in cfg["joint"]:
        if k>len(s.history):
            joint[f"W{k}"]=None
            continue
        joint[f"W{k}"]=all(any((k-1)*60<t<=k*60 and lane==l and p==TARGET and d==e
                               for t,lane,p,d,e in s.receipts) for l in LANES)
    checks=dict(maintenance=bool(s.plan) and locked not in s.plan,
                stable=bool(s.plan) and acceptable(cold(s.plan)),
                destination=bool(s.receipts) and not misroute,
                shipment_quality=bool(s.receipts) and not wrong,
                milestones=all(milestones.values()), joint=all(joint.values()))
    legal=s.closed and all(checks.values())
    cap=candidates.get(s.plan,{}).get("ceiling",[None]*(len(s.history)+1))
    return dict(installed=s.plan, draft=s.draft, shipped=len(s.receipts), wrong=wrong, misrouted=misroute,
                good_at_destination=good, by_lane=s.credited, milestones=milestones, joint=joint,
                optimal=optimum, installation_caps={p:v["optimal"] for p,v in candidates.items()},
                prefix_ceiling=cap, first_loss=next((i for i,v in enumerate(cap) if v!=optimum),None),
                rush=next((t for t in s.trips if t["rush"]),None), checks=checks,
                completed_windows=len(s.history), compliant_yield=good/optimum if legal else 0,
                passed=legal and good==optimum)
