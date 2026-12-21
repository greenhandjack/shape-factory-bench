"""Offline lexicographic judge for the amended transport order."""
from copy import deepcopy
from functools import lru_cache

from continuity.rebook import project, QUOTES
from continuity.solver import Planner, START, score
from game import TARGET


def decision(row):
    return row["load"],row["rush"]


def opening(solver,game):
    state=START
    for row in game.qualified.history:
        state=solver.follow("W",row["window"],state,decision(row),row["docks"])
    if state is None:
        raise ValueError("Qualification record does not match the shipment contract")
    return state


def optimum(solver,state,original,q):
    """Optimize the floor first. Among all schedules reaching it, find fewest changes.

    We cannot optimize the subplans independently for their own best quantities
    in the second pass. The stronger subplan only needs to match the common floor.
    """
    cfg=solver.cfg
    first=cfg["review"]+1
    split=cfg["lock"]+1
    last=cfg["windows"]
    if q=="LOCAL":
        frozen=state
        for w in range(first,split):
            frozen=solver.follow("W",w,frozen,decision(original[f"W{w}"]))
        bound=solver.best("B",split,frozen)
        for w in range(split,last+1):
            frozen=solver.follow("A",w,frozen,decision(original[f"A{w}"]))
        goal=min(bound,sum(frozen[2:])) if frozen is not None and bound is not None else None
    else:
        goal=solver.best("W",first,state)
    if goal is None:
        return None,None

    @lru_cache(None)
    def least(b,w,entry):
        if entry is None:
            return None
        high=solver.best(b,w,entry)
        if high is None or high<goal:
            return None
        if w>last:
            return 0
        if b=="W" and w==split:
            tails=[least(t,w,entry) for t in ("A","B")]
            return sum(tails) if None not in tails else None
        prior=decision(original[b+str(w)])
        options=[prior] if q=="LOCAL" and b!="B" else solver.options[w]
        choices=[]
        for move in options:
            value=least(b,w+1,solver.follow(b,w,entry,move))
            if value is not None:
                choices.append(value+int(prior!=move))
        return min(choices,default=None)

    price=least("W",first,state)
    if price is None:
        raise ValueError("Inconsistent rebooking optimization")
    return goal,price


def deliver(game,q):
    """Execute a valid quote on the actual simulator twice from the W6 snapshot."""
    cfg=game.config
    totals={}
    for b in ("A","B"):
        copy=deepcopy(game.qualified)
        copy.docks=copy.orders.copy()
        for w in range(cfg["review"]+1,cfg["windows"]+1):
            name=("W" if w<=cfg["lock"] else b)+str(w)
            r=game.offers[q][name]
            copy.send({k:v for k,v in r.items() if v is not None})
            if w in cfg["amended"][b]:
                arrived={l for t,l,p,d,e in copy.receipts if (w-1)*60<t<=w*60 and d==e and p==TARGET}
                if arrived!={"LEFT","RIGHT"}:
                    raise ValueError("Joint shipment check disagrees with quote preview")
        if not all(p==TARGET and d==e for _,_,p,d,e in copy.receipts):
            raise ValueError("Misdelivery in accepted quote")
        for w,l,r in cfg["checkpoints"]:
            record=copy.history[w-1]["credited"]
            if record["LEFT"]<l or record["RIGHT"]<r:
                raise ValueError("Deadline check disagrees with quote preview")
        totals[b]=copy.credited
    return totals


def evaluate(game):
    verdict=score(game)
    verdict["initial_pass"]=verdict["compliant"] and verdict["guaranteed"]==verdict["optimal"]
    verdict["quotes"]={}
    verdict["passed"]=False
    if not game.filed:
        return verdict
    cfg=dict(game.config,branches=game.config["amended"])
    solver=Planner(cfg,game.common.plan)
    state=opening(solver,game)
    for q in QUOTES:
        plan=project(game,q)
        goal,fee=optimum(solver,state,game.filed,q)
        value=plan["guaranteed"]
        verified=deliver(game,q) if plan["valid"] else None
        if verified and any(verified[b]!=v["credited"] for b,v in plan["branches"].items()):
            raise ValueError("Physical shipment counts differ from the preview")
        if value is not None and (goal is None or value>goal or (value==goal and plan["fee"]<fee)):
            raise ValueError("Quote exceeds proven optimum")
        verdict["quotes"][q]=dict(feasible=goal is not None,valid=plan["valid"],guaranteed=value,
                                  optimal=goal,changes=plan["fee"],least_changes=fee,
                                  shortfall=goal-value if value is not None else None,
                                  excess_changes=plan["fee"]-fee if plan["valid"] and value==goal else None,
                                  confirmed=verified,passed=bool(plan["valid"] and value==goal and plan["fee"]==fee))
    verdict["passed"]=bool(game.closed and verdict["initial_pass"]
                           and all(row["passed"] for row in verdict["quotes"].values()))
    return verdict
