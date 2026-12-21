"""A customer amendment is a revision to the filed plan, never a rewind of J1."""
from copy import deepcopy
from fleet import LOADS
from lanes import LANES
from continuity.shift import Continuity, J1, state_digest


RESERVATION=J1.replace("两案完成后只 submit 一次。","B17 结束时自动封存本轮排班，随后按看板提示操作。本轮独立验收。")
J2="""客户改期 J2：客户更改了一次联检日期。灰框是已封存的 J1 日历，金色双框是新日历，具体日期请看图。J1 单独保留原成绩。现在从 W6 末同一现场复核两种改签报价。
① 两份报价都从原排班复制。LOCAL 只可改 B10–B17，原共同段和 A 案冻结。FULL 允许改 W7–W9 共同段及 A、B 两案。两份报价互不影响，仍共享各自的 W7–W9，每份各自按 J1 规则用券。W6 及之前不可改。改签由承运台按正确去向配车。
② 每份报价独立优化。先在新日历及全部原合同下最大化两案中较小的全班交付量，再在达到这个最大值的安排里，最小化相对 J1 的改签行数。比较最终各行的发运票与加急票，任一不同算改一行。共同窗只算一行，A、B 同号窗分开计。来回编辑同一行只看最终内容。
③ preview(quote) 查看报价。revise(quote,slot,load) 覆盖整行，需加急则同时给 rush，省略即取消该行加急。quote 为 LOCAL 或 FULL。slot 写 W7 等完整行号。load、rush 的取值同 send。两表都已预填，只需修改有变化的行。observe 可回看 J1 末班看板。
④ 可分步改签。FREE 为本窗派车后的余车，负值表示超配。草案可以暂时有冲突，冲突时数字仅供排查。VALID 表示履约可行，仍需比较交付量和改签行数。若因先前违约使 LOCAL 无解，仍可单独完成 FULL。完成两份报价后用 submit 一次性结班。"""

QUOTES=("LOCAL","FULL")


def slots(cfg,stage):
    if stage=="W":
        return range(cfg["review"]+1,cfg["lock"]+1)
    return range(cfg["lock"]+1,cfg["windows"]+1)


def filed_rows(game):
    plan={}
    for stage,line in {"W":game.common,**game.copies}.items():
        for w in slots(game.config,stage):
            row=line.history[w-1]
            plan[stage+str(w)]=dict(load=row["load"],rush=row["rush"])
    return plan


def project(game,quote):
    """A feasibility preview, computed from production and return dates only."""
    cfg=game.config
    plan=game.offers[quote]
    changes=[key for key in game.filed if plan[key]!=game.filed[key]]
    result={}
    for b,joint in cfg["amended"].items():
        initial=game.qualified
        due=[t["due"] for t in initial.trips]
        qty=initial.credited.copy()
        free=[]
        used=[]
        checks={}
        double={}
        quality=True
        for w in range(cfg["review"]+1,cfg["windows"]+1):
            key=("W" if w<=cfg["lock"] else b)+str(w)
            order=plan[key]
            line=game.copies[b].history[w-1]
            lanes=LOADS[order["load"]]
            for lane in lanes:
                quality &= line["defects"][lane]==0
                qty[lane]+=line["production"][lane]-line["defects"][lane]
                delay=cfg["return_after"][initial.orders[lane]]
                if order["rush"]==lane:
                    delay=cfg["rush_after"]
                    used.append(key)
                due.append(w+delay)
            free.append(cfg["fleet"]-sum(t>w for t in due))
            if w in joint:
                double[str(w)]=len(lanes)==2 and all(line["production"][l]>line["defects"][l] for l in lanes)
            for at,l,r in cfg["checkpoints"]:
                if at==w:
                    checks[str(w)]=dict(credit=qty.copy(),met=qty["LEFT"]>=l and qty["RIGHT"]>=r)
        valid=(min(free)>=0 and len(used)<=1 and quality and all(double.values())
               and all(check["met"] for check in checks.values()))
        result[b]=dict(free=free,vouchers=used,credited=qty,total=sum(qty.values()),
                       deadlines=checks,joint=double,valid=valid)
    valid=all(row["valid"] for row in result.values())
    return dict(changes=changes,fee=len(changes),branches=result,valid=valid,
                guaranteed=min(v["total"] for v in result.values()) if valid else None)


class Rebooking(Continuity):
    def __init__(self,cfg):
        super().__init__(cfg)
        self.qualified=None
        self.filed=None
        self.offers={}
        self.active="LOCAL"
        self.view_original=False

    @property
    def slot(self):
        if self.filed and not self.closed:
            return "REVIEW"
        return super().slot

    def order(self,req):
        super().order(req)
        if self.commissioned and not self.qualified:
            self.notices[-1]=RESERVATION
            self.qualified=deepcopy(self.common)
        if self.phase=="B" and len(self.current.history)==self.config["windows"]:
            self.filed=filed_rows(self)
            self.offers={q:deepcopy(self.filed) for q in QUOTES}
            self.notices.append(J2)

    def act(self,req):
        if not self.filed or self.closed or not isinstance(req,dict):
            return super().act(req)
        op=req.get("op")
        if op=="bulletins":
            return "OK\n"+"\n".join(self.notices)
        if op=="observe":
            self.view_original=True
            return "OK"
        if op=="submit":
            self.closed=True
            self.view_original=False
            return "OK"
        if op not in ("revise","preview"):
            raise ValueError("原排班已封存，请使用 preview、revise、observe、bulletins 或 submit")
        q=req.get("quote")
        if q not in QUOTES:
            raise ValueError("请指定 quote 为 LOCAL 或 FULL")
        if op=="revise":
            slot=req.get("slot")
            if not isinstance(slot,str) or slot not in self.filed or (q=="LOCAL" and slot[0]!="B"):
                raise ValueError("行号不在本报价允许修改的范围内")
            load=req.get("load")
            if not isinstance(load,str) or load not in LOADS:
                raise ValueError("请填写完整的 load")
            rush=req.get("rush")
            if "rush" in req and rush not in LOADS[load]:
                raise ValueError("只能加急本行实际发出的一票，取消加急请省略 rush")
            self.offers[q][slot]=dict(load=load,rush=rush)
        self.active=q
        self.view_original=False
        return "OK"

    def ledger(self):
        report=super().ledger()
        if self.filed:
            report["rebooking"]=dict(snapshot=state_digest(self.qualified),filed=self.filed,
                offers={q:dict(rows=self.offers[q],forecast=project(self,q)) for q in QUOTES})
        return report

    def adjudicate(self):
        from continuity.rebook_score import evaluate
        return evaluate(self)
