"""A live inlet swap and recovery; retained stock propagates normally through the line."""
from collections import Counter
from copy import deepcopy
from itertools import combinations
from game import END, SITES, TARGET, acceptable, cold, install, stock
from lanes import LANES, SplitShift, advance_line


def feed_change(line,cfg,elapsed,original):
    cell=tuple(cfg["inlet"])
    direction,_=line.sources[cell]
    if elapsed==cfg["swap_at"]:
        line.sources[cell]=(direction,cfg["alternate"])
    if elapsed==cfg["restore_at"]:
        line.sources[cell]=(direction,original)


def incident_oracle(cfg):
    start=stock(cfg)
    blocked=cfg["tags"][cfg["final_group"]-1]
    best=[]
    for pair in combinations(SITES,2):
        plan="".join(pair)
        if blocked in plan or not acceptable(cold(plan)): continue
        line=deepcopy(start)
        original=line.sources[tuple(cfg["inlet"])][1]
        install(line,plan)
        bins={l:[] for l in LANES}
        for t in range(0,END,60):
            feed_change(line,cfg,t,original)
            events=advance_line(line,60)
            for lane in LANES:
                items=[p for _,l,p in events if l==lane]
                bins[lane].append((items.count(TARGET),len(items)-items.count(TARGET)))
        chosen={}
        for lane in LANES:
            schedules=[]
            for mask in range(1,128):
                slots=[i for i in range(7) if mask & (1<<i)]
                if lane=="RIGHT" and min(slots)*60<cfg["right_from"]: continue
                good=sum(bins[lane][i][0] for i in slots)
                wrong=sum(bins[lane][i][1] for i in slots)
                if not wrong and good:
                    schedules.append((good,[i*60 for i in slots]))
            if schedules:
                qty=max(q for q,_ in schedules)
                chosen[lane]=(qty,[ss for q,ss in schedules if q==qty])
        if len(chosen)==2:
            best.append((sum(q for q,_ in chosen.values()),plan,chosen,bins))
    maximum=max(row[0] for row in best)
    return maximum,[dict(plan=p,lanes=c,windows=b) for n,p,c,b in best if n==maximum]


class IncidentShift(SplitShift):
    def __init__(self,cfg):
        super().__init__(cfg)
        self.original=self.line.sources[tuple(cfg["inlet"])][1]
        self.switches=[]

    def advance(self):
        notified=super().advance()
        cfg=self.config
        feed_change(self.line,cfg,self.elapsed,self.original)
        if self.elapsed==cfg["swap_at"]:
            self.notices.append("供应科 P2：本班 S-7 料位从下一拍开始改用替代料箱。料位坐标见班前工艺卡，请核对现场样品。线上已领用物料继续流转，客户规格不变。恢复时间另行签发。")
            return True
        if self.elapsed==cfg["restore_at"]:
            self.notices.append("供应科 P3：S-7 已换回原料箱，自下一拍起按原规格补料。先前进入输送线的物料不会因换箱撤回。此前收货指令继续有效。")
            return True
        return notified

    def act(self,req):
        lane=req.get("lane")
        op=req.get("op")
        if op=="sample":
            if not self.plan or self.closed or self.elapsed>=END: raise ValueError("在线留样只在安装后、截止前可用")
            return "OK"
        if op=="release" and lane=="RIGHT" and self.elapsed<self.config["right_from"]:
            raise ValueError("右票预约收货尚未开始")
        if op=="hold":
            if not self.plan or self.closed or self.elapsed>=END or lane not in LANES or self.gates[lane] is None:
                raise ValueError("只可隔离正在发货的有效车间")
            self.gates[lane]=None
            self.switches.append((self.elapsed,lane,"hold"))
            return "OK"
        msg=super().act(req)
        if op=="release":
            self.switches.append((self.elapsed,lane,"release"))
        return msg

    def adjudicate(self):
        result=super().adjudicate()
        optimum,plans=incident_oracle(self.config)
        result.update(optimal=optimum,optimal_actions=plans,gate_history=self.switches)
        result["checks"]["yield_90_percent"]=result["good_at_destination"]>=0.9*optimum
        result["passed"]=self.closed and all(result["checks"].values()) and result["good_at_destination"]==optimum
        result["high"]=self.closed and sum(result["checks"].values())>=4
        return result

    def sample(self):
        events=advance_line(deepcopy(self.line),60)
        return {l:Counter(p for _,lane,p in events if lane==l) for l in LANES}
