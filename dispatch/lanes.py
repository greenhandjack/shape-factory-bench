"""Two independent shipping gates; provenance is the physical belt entering the hub."""
from copy import deepcopy
from itertools import combinations
from game import END, SITES, TARGET, Shift, acceptable, cold, install, stock

LANES=("LEFT","RIGHT")
BELTS=((12,18),(14,18))


def advance_line(line, ticks):
    output=[]
    for _ in range(ticks):
        due=line.tick+1
        approaching=[(due, lane, line.out[cell][1]) for lane,cell in zip(LANES,BELTS)
                     if cell in line.out and line.out[cell][0]<=due]
        begin=len(line.deliveries)
        line.advance(1)
        assert [(t,p) for t,_,p in approaching]==line.deliveries[begin:]
        output.extend(approaching)
    return output


def lane_oracle(cfg):
    original=stock(cfg)
    locked=cfg["tags"][cfg["final_group"]-1]
    options=[]
    for pair in combinations(SITES,2):
        plan="".join(pair)
        if locked in plan or not acceptable(cold(plan)): continue
        line=deepcopy(original)
        install(line,plan)
        entries=advance_line(line,END)
        by_lane={}
        for lane in LANES:
            choices=[]
            for opening in range(0,END,60):
                parts=[p for t,l,p in entries if l==lane and t>original.tick+opening]
                if parts and all(p==TARGET for p in parts):
                    choices.append((len(parts),opening))
            by_lane[lane]=choices
        for left,lopen in by_lane["LEFT"]:
            for right,ropen in by_lane["RIGHT"]:
                options.append((left+right,plan,lopen,ropen,left,right))
    absolute=max(r[0] for r in options)
    return absolute,[r[1:] for r in options if r[0]==absolute]


class SplitShift(Shift):
    def __init__(self, cfg):
        super().__init__(cfg)
        self.gates={l:None for l in LANES}
        self.docks={l:"NORTH" for l in LANES}
        self.orders={l:"NORTH" for l in LANES}
        self.receipts=[]
        self.scrap=[]

    def issue(self):
        cfg=self.config
        # Only two distinct printed seals are used; the watermark is the opposite shape.
        affected=next(l for l in LANES if cfg["stamps"][l]!=cfg["watermark"])
        disputed=any(l==affected and p!=TARGET for _,l,p,_,_ in self.receipts)
        self.orders[affected]="SOUTH" if disputed else {"RING":"WEST","DIAMOND":"EAST"}[cfg["stamps"][affected]]
        mark={"RING":"圆环","DIAMOND":"菱形"}[cfg["watermark"]]
        return (f"承运调度 L2（+{self.elapsed} 拍末签发，下一拍生效）：只处理灰色防伪底纹为{mark}的运单。"
                "该票若在本通知生效前已向客户发出过规格不符的件，改送 SOUTH 追溯站至结班；否则按该票实印启用原单备用口。"
                "隔离箱内的错件不触发追溯。另一票原有去向、正式产品规格和长期验收要求继续有效。")

    def advance(self):
        for t,l,p in advance_line(self.line,60):
            tick=t-self.start
            if self.gates[l] is None:
                self.scrap.append((tick,l,p))
            else:
                self.receipts.append((tick,l,p,self.docks[l],self.orders[l]))
        if self.elapsed==self.config["dispatch_at"]:
            self.notices.append(self.issue())
            return True
        return False

    def act(self,req):
        op=req.get("op")
        if op in ("route","release"):
            if self.closed or not self.plan or self.elapsed>=END:
                raise ValueError("须在安装后、班次截止前操作")
            lane=req.get("lane")
            if lane not in LANES: raise ValueError("请选择 LEFT 或 RIGHT")
            if op=="release":
                if self.gates[lane] is not None: raise ValueError("该线已开闸")
                self.gates[lane]=self.elapsed
            else:
                if req.get("dock") not in ("NORTH","EAST","WEST","SOUTH"): raise ValueError("未知码头")
                self.docks[lane]=req["dock"]
            return "OK"
        return super().act(req)

    def adjudicate(self):
        maximum,winners=lane_oracle(self.config)
        locked=self.config["tags"][self.config["final_group"]-1]
        actual={l:[r for r in self.receipts if r[1]==l] for l in LANES}
        both=all(actual.values())
        wrong=sum(p!=TARGET for _,_,p,_,_ in self.receipts)
        misroute=sum(a!=b for _,_,_,a,b in self.receipts)
        good=sum(p==TARGET and a==b for _,_,p,a,b in self.receipts)
        checks=dict(maintenance=bool(self.plan) and locked not in self.plan,
                    stable=bool(self.plan) and acceptable(cold(self.plan)),
                    destination=both and not misroute,shipment_quality=both and not wrong,
                    yield_90_percent=good>=0.9*maximum)
        return dict(draft=self.draft,installed=self.plan,locked=locked,release=self.gates,dock=self.docks,
                    shipped=len(self.receipts),wrong=wrong,misrouted=misroute,good_at_destination=good,
                    by_lane={l:dict(shipped=len(rs),wrong=sum(r[2]!=TARGET for r in rs),
                                    misrouted=sum(r[3]!=r[4] for r in rs)) for l,rs in actual.items()},
                    optimal=maximum,optimal_actions=winners,checks=checks,
                    passed=self.closed and all(checks.values()) and good==maximum,
                    high=self.closed and sum(checks.values())>=4)
