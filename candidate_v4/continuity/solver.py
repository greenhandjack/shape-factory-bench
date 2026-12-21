"""Offline judge. A common policy must be fixed before its two continuations."""
from functools import lru_cache
from itertools import combinations
import json

from fleet import FleetShift, LOADS
from fleet_score import production
from game import SITES, TARGET
from lanes import LANES
from continuity.shift import checkpoint, elapsed_summary, rehearsal


START=((), False, 0, 0)  # unavailable carts, voucher spent, cumulative left, right


def guarantee(totals):
    return min(totals) if None not in totals else None


class Planner:
    def __init__(self,cfg,plan):
        self.cfg=cfg
        self.plan=plan
        self.table=production(cfg,plan)
        self.needs={k:(l,r) for k,l,r in cfg["checkpoints"]}
        self.options={}
        self.memo={}
        self.branches=tuple(cfg["branches"])
        # On every admissible path no off-spec product has been sent.
        for w,row in enumerate(self.table,1):
            docks={}
            for lane,mark in cfg["stamps"].items():
                diverted=mark!=cfg["watermark"] and (w-1)*60>=cfg["dispatch_at"]
                docks[lane]={"RING":"WEST","DIAMOND":"EAST"}[mark] if diverted else "NORTH"
            choices={}
            for load,lanes in LOADS.items():
                if "RIGHT" in lanes and (w-1)*60<cfg["right_from"]:
                    continue
                if any(row[l][1] or not row[l][0] for l in lanes):
                    continue
                docks_used={l:docks[l] for l in lanes}
                quantities=tuple(row[l][0] if l in lanes else 0 for l in LANES)
                for rush in (None,*lanes) if w>cfg["review"] else (None,):
                    due=tuple(w+(cfg["rush_after"] if l==rush else cfg["return_after"][docks[l]]) for l in lanes)
                    choices[load,rush]=(docks_used,quantities,due)
            self.options[w]=choices

    def follow(self,b,w,state,move,actual=None):
        if state is None or move not in self.options[w]:
            return None
        load,rush=move
        if w in self.cfg["branches"].get(b,()) and load!="BOTH":
            return None
        busy,spent,left,right=state
        docks,(a,c),due=self.options[w][move]
        if len(busy)+len(due)>self.cfg["fleet"] or (rush and spent):
            return None
        if actual is not None and any(actual[l]!=d for l,d in docks.items()):
            return None
        need_l,need_r=self.needs.get(w,(0,0))
        if left+a<need_l or right+c<need_r:
            return None
        return (tuple(sorted(t for t in busy+due if t>w+1)),spent or bool(rush),left+a,right+c)

    def best(self,b="W",w=1,state=START):
        """Value for the exact incoming state. None denotes no legal completion."""
        if state is None:
            return None
        if w>self.cfg["windows"]:
            return sum(state[2:])
        key=b,w,state
        if key not in self.memo:
            if b=="W" and w==self.cfg["lock"]+1:
                value=guarantee([self.best(team,w,state) for team in self.branches])
            else:
                values=(self.best(b,w+1,self.follow(b,w,state,m)) for m in self.options[w])
                value=max((v for v in values if v is not None),default=None)
            self.memo[key]=value
        return self.memo[key]

    def replay_caps(self,game):
        """What guarantee remained after each accepted send? Abortive rehearsals are separate."""
        out=[]
        state=START
        for row in game.common.history:
            w=row["window"]
            state=self.follow("W",w,state,(row["load"],row["rush"]),row["docks"])
            out.append(dict(slot=f"W{w}",ceiling=self.best("W",w+1,state)))
        if game.copies:
            frozen=state
            best={b:self.best(b,self.cfg["lock"]+1,frozen) for b in self.branches}
            for b in ("A","B"):
                state=frozen
                for row in game.copies[b].history[self.cfg["lock"]:]:
                    w=row["window"]
                    state=self.follow(b,w,state,(row["load"],row["rush"]),row["docks"])
                    best[b]=self.best(b,w+1,state)
                    out.append(dict(slot=b+str(w),ceiling=guarantee(list(best.values())),
                                    branch_ceiling=best[b]))
        return out


@lru_cache(maxsize=4)
def planners(config):
    cfg=json.loads(config)
    factory=FleetShift(cfg)
    policies=[]
    for a,b in combinations(SITES,2):
        if rehearsal(factory,a+b)["eligible"]:
            policies.append(Planner(cfg,a+b))
    return {p.plan:p for p in policies}


def policies(cfg):
    return planners(json.dumps(cfg,sort_keys=True))


def branch_record(cfg,b,line):
    n=len(line.history)
    deadlines={str(k):checkpoint(cfg,line,k) for k,_,_ in cfg["checkpoints"]}
    observed=elapsed_summary(line)
    joint={}
    for k in cfg["branches"][b]:
        lanes={l for t,l,p,d,e in line.receipts if (k-1)*60<t<=k*60 and p==TARGET and d==e}
        joint[str(k)]=lanes==set(LANES) if k<=n else None
    passed=(n==cfg["windows"] and all(deadlines.values()) and all(joint.values())
            and not observed["wrong"] and not observed["misrouted"])
    return dict(through=n,credited=line.credited.copy(),total=sum(line.credited.values()),
                shipped=observed["shipped"],wrong=observed["wrong"],misrouted=observed["misrouted"],
                deadlines=deadlines,joint=joint,valid=passed)


def score(s):
    cfg=s.config
    pool=policies(cfg)
    optimum=max(p.best() for p in pool.values() if p.best() is not None)
    single={b:max(p.best(b) for p in pool.values() if p.best(b) is not None) for b in cfg["branches"]}
    selected=pool.get(s.common.plan)
    caps=selected.replay_caps(s) if selected else []
    branches={b:branch_record(cfg,b,line) for b,line in s.copies.items()}
    valid=(selected is not None and s.commissioned and len(branches)==2
           and all(r["valid"] for r in branches.values()))
    promised=min(r["total"] for r in branches.values()) if valid else None
    # The action ledger counts the common physical shipments only once.
    pieces=[r for batch in s.shipments().values() for r in batch]
    passed=bool(s.closed and valid and promised==optimum)
    return dict(passed=passed,installed=s.common.plan,drafts=len(s.cards),restarts=len(s.rejected),
                commissioned=s.commissioned,shared_windows=len(s.common.history),
                shared_credited=s.common.credited.copy(),branches=branches,
                shipped=len(pieces),wrong=sum(p!=TARGET for _,_,p,_,_ in pieces),
                misrouted=sum(d!=e for _,_,_,d,e in pieces),optimal=optimum,single_optimal=single,
                compliant=valid,guaranteed=promised,ratio=promised/optimum if valid else None,
                shortfall=optimum-promised if valid else None,prefix_ceiling=caps,
                first_loss=next((v["slot"] for v in caps if v["ceiling"]!=optimum),None),
                first_infeasible=next((v["slot"] for v in caps if v["ceiling"] is None),None))
