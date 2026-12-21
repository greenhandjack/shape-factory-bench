"""State transitions for commissioning and a two-calendar supply commitment."""
from copy import deepcopy
from hashlib import sha256
import json

from fleet import FleetShift
from game import TARGET, acceptable, cold, install, validate_plan
from lanes import LANES, advance_line

M2 = "计量回签 M2：最终预留{group}组，以此替换 M1。若拟案不合格，可重新 draft。"
J1 = """客户联检 J1（W6 末）：客户有两套待定的联检日历 A、B，具体日期见看板两行金框。请提交两案都能兑现的保供方案。
① W7–W9 只能排一次，两案共享截至 W9 的全部发货、用券、车辆、路由和产线状态。W9 后才分案。W10–W17 先运行 A10 至 A17，随后系统从 W9 末的同一存档自动切至 B10，再运行至 B17。两案的后续操作相互独立。slot 须照抄 NEXT。
② 每案仅在本案金框标出的各窗强制双发，左右各须有合格实物准确送达。每案都须满足原累计合同、质量与投递要求。两案都要执行到底，不能用一案抵扣另一案。
③ 现在发放一张加急返空券。send 可加 rush 字段，指定当窗发出的 LEFT 或 RIGHT 中一辆改在两窗后可用。不可事后补券。若在 W7–W9 使用，两案均无券。若未用，两案各自从有一张券的同一状态出发。平时省略 rush。
④ W7 起原料与承运不再变更，之后每窗产量和质量均与 W7 留样一致。每案全班总量都包含相同的前九窗。考核两案总量中较小的一个，要求它达到所有可行安排中的最大值。两案完成后只 submit 一次。"""

def elapsed_summary(game):
    return dict(windows=game.history, trips=game.trips, credited=game.credited,
                shipped=len(game.receipts), wrong=sum(p!=TARGET for _,_,p,_,_ in game.receipts),
                misrouted=sum(d!=e for _,_,_,d,e in game.receipts))


def checkpoint(cfg, game, w):
    threshold = next(row[1:] for row in cfg["checkpoints"] if row[0]==w)
    if len(game.history)<w:
        return None
    return all(game.history[w-1]["credited"][lane]>=minimum for lane,minimum in zip(LANES,threshold))


def state_digest(game):
    """Includes physical queues as well as the externally visible transport ledger."""
    line = game.line
    state = [sorted(mapping.items()) for mapping in (line.layout,line.sources,line.inbox,line.out)]
    state.extend([line.tick, line.deliveries, game.receipts, game.scrap, game.docks, game.orders,
                  game.express_used, game.plan, game.history, game.trips, game.credited])
    return sha256(json.dumps(state,sort_keys=True).encode()).hexdigest()


def rehearsal(game, plan):
    cfg=game.config
    cold_test=cold(plan)
    line=deepcopy(game.line)
    install(line,plan)
    batches=[]
    for _ in range(3):
        events=advance_line(line,60)
        row={}
        for lane in LANES:
            pieces=[p for _,l,p in events if l==lane]
            good=pieces.count(TARGET)
            row[lane]=[good,len(pieces)-good]
        batches.append(row)
    qty,off=batches[-1]["RIGHT"]
    checks=dict(meter=cfg["tags"][cfg["final_group"]-1] not in plan,
                cold=acceptable(cold_test),live=qty>=30 and off==0)
    return dict(plan=plan,checks=checks,cold=[list(pair) for pair in zip(cold_test["correct"],cold_test["wrong"])],
                live=batches,eligible=all(checks.values()))


class Continuity:
    """Different branches own independent copies. Only accepted commands mutate the shift."""
    def __init__(self,cfg):
        self.config=cfg
        self.common=FleetShift(cfg)
        self.phase="W"
        self.copies={}
        self.snapshot={}
        self.cards=[]
        self.rejected=[]
        self.closed=False
        self.commissioned=False

    @property
    def current(self):
        return self.common if self.phase=="W" else self.copies[self.phase]

    @property
    def elapsed(self):
        return self.current.elapsed

    @property
    def notices(self):
        return self.current.notices

    @property
    def slot(self):
        if self.closed:
            return "CLOSED"
        if self.retry:
            return "RESTART"
        if self.current.window>self.config["windows"]:
            return "SUBMIT"
        return self.phase+str(self.current.window)

    @property
    def retry(self):
        return self.phase=="W" and len(self.common.history)==self.config["review"] and not self.commissioned

    def arm(self,plan):
        self.common.plan=plan
        self.common.draft=plan
        install(self.common.line,plan)

    def draft(self,value):
        if self.common.plan:
            raise ValueError("设备已安装")
        plan=validate_plan(value)
        card=rehearsal(self.common,plan)
        if not self.cards:
            self.notices.append(M2.format(group=("Ⅰ","Ⅱ")[self.config["final_group"]-1]))
        self.cards.append(card)
        self.common.draft=plan

    def order(self,req):
        if self.retry:
            raise ValueError("W6 验收未过，请用 restart 重排投产演练")
        if self.current.window>self.config["windows"]:
            raise ValueError("已排完两案，请 submit")
        if req.get("slot")!=self.slot:
            raise ValueError("发运窗号与看板 NEXT 不一致，未执行")
        if not self.commissioned and "rush" in req:
            raise ValueError("当前没有加急券")
        current=self.current
        current.send(req)
        w=len(current.history)
        if w==self.config["review"]:
            self.commissioned=(checkpoint(self.config,current,w)
                               and all(p==TARGET and d==e for _,_,p,d,e in current.receipts))
            if self.commissioned:
                self.notices.append(J1)
            else:
                self.notices.append("投产演练未通过。核对看板中的履约、错品与误投记录。用 restart 重新排 W1–W6，设备保留。")
        elif w==self.config["lock"]:
            self.copies={b:deepcopy(self.common) for b in self.config["branches"]}
            self.snapshot={b:state_digest(g) for b,g in self.copies.items()}
            self.phase="A"
            self.notices.append("W9 共同记录已锁定，现排 A 案。按 A 行金框联检。")
        elif w==self.config["windows"] and self.phase=="A":
            self.phase="B"
            self.notices.append("A 案已封存。现在从同一 W9 存档排 B 案，按 B 行金框联检。A 案后八窗的发运及用券不带入。")

    def act(self,req):
        if self.closed:
            raise ValueError("本班已结")
        if not isinstance(req,dict):
            raise ValueError("需要一个操作对象")
        op=req.get("op")
        game=self.current
        old=len(self.notices)
        if op=="draft":
            self.draft(req.get("plan"))
        elif op=="install":
            plan=validate_plan(req.get("plan"))
            if game.plan or not self.cards or plan!=game.draft or not self.cards[-1]["eligible"]:
                raise ValueError("只能安装最近一次合格拟案，限一次。请核对试车卡和回签")
            self.arm(plan)
        elif op=="restart":
            if not self.retry:
                raise ValueError("仅投产演练在 W6 未通过时可重新排班")
            self.rejected.append(elapsed_summary(game))
            self.common=FleetShift(self.config)
            self.arm(game.plan)
            self.common.notices.append(game.notices[0])
            return "OK\n已恢复到安装后的 W1 窗前。保留 M2，其余通知按新进度签发。"
        elif op=="submit":
            if self.slot!="SUBMIT":
                raise ValueError("请先完成全部窗口")
            self.closed=True
        elif op=="bulletins":
            return "\n".join(["OK",*self.notices])
        elif op in ("test","map","scan","inspect","observe"):
            return game.act(req)
        elif not game.plan:
            raise ValueError("请先完成拟案和设备安装")
        elif op=="send":
            self.order(req)
        elif op in ("route","sample"):
            if self.retry:
                raise ValueError("请先用 restart 重排投产演练")
            return game.act(req)
        else:
            raise ValueError("未知操作")
        # The switch to B replaces the A-stage bulletin with a B-stage bulletin.
        if self.current is not game:
            return "OK\n"+self.notices[-1]
        return "\n".join(["OK",*self.notices[old:]])

    def ledger(self):
        return dict(cards=self.cards,restarted=self.rejected,shared=elapsed_summary(self.common),
                    snapshots=self.snapshot,branches={k:elapsed_summary(g) for k,g in self.copies.items()})

    def shipments(self):
        lock=60*self.config["lock"]
        return {"W":self.common.receipts,**{k:[r for r in g.receipts if r[0]>lock]
                                            for k,g in self.copies.items()}}

    def adjudicate(self):
        from continuity.solver import score
        return score(self)
