"""Finite return fleet. The simulation receives one irrevocable manifest per window."""
from collections import Counter
from copy import deepcopy

from game import Shift, TARGET
from incident import feed_change
from lanes import LANES, SplitShift, advance_line

LOADS = {"NONE": (), "LEFT": ("LEFT",), "RIGHT": ("RIGHT",), "BOTH": LANES}


class FleetShift(SplitShift):
    def __init__(self, cfg):
        super().__init__(cfg)
        self.original = self.line.sources[tuple(cfg["inlet"])][1]
        self.trips = []
        self.history = []
        self.express_used = False
        self.credited = {lane: 0 for lane in LANES}

    @property
    def window(self):
        return 1 + self.elapsed // 60

    @property
    def away(self):
        return [trip for trip in self.trips if trip["due"] > self.window]

    @property
    def remaining(self):
        return self.config["fleet"] - len(self.away)

    def sample(self):
        events = advance_line(deepcopy(self.line), 60)
        return {lane: Counter(p for _, source, p in events if lane == source) for lane in LANES}

    def send(self, req):
        cfg = self.config
        k = self.window
        load = req.get("load")
        if not isinstance(load, str) or load not in LOADS:
            raise ValueError("请指定 load 为 LEFT、RIGHT、BOTH 或 NONE")
        selected = LOADS[load]
        rush = req.get("rush")
        if "rush" in req and (rush not in selected or self.express_used):
            raise ValueError("加急返空券限一次，须选本窗实际发车的一票")
        if "RIGHT" in selected and self.elapsed < cfg["right_from"]:
            raise ValueError("右票预约收货尚未开始")
        if len(selected) > self.remaining:
            raise ValueError("余车不足，整窗未执行")
        for lane in selected:
            dock = self.docks[lane]
            delay = cfg["rush_after"] if lane == rush else cfg["return_after"][dock]
            self.trips.append(dict(window=k, lane=lane, dock=dock, due=k+delay, rush=lane == rush))
        self.express_used |= bool(rush)
        counts = {l: 0 for l in LANES}
        faults = {l: 0 for l in LANES}
        for t, lane, part in advance_line(self.line, 60):
            tick = t - self.start
            counts[lane] += 1
            faults[lane] += int(part != TARGET)
            if lane in selected:
                self.receipts.append((tick, lane, part, self.docks[lane], self.orders[lane]))
                self.credited[lane] += int(part == TARGET and self.docks[lane] == self.orders[lane])
            else:
                self.scrap.append((tick, lane, part))
        self.history.append(dict(window=k, load=load, rush=rush, docks=self.docks.copy(),
                                 production=counts, defects=faults, credited=self.credited.copy()))
        if self.elapsed == cfg["dispatch_at"]:
            self.notices.append(self.issue())
        feed_change(self.line, cfg, self.elapsed, self.original)
        if self.elapsed == cfg["swap_at"]:
            self.notices.append("供应科 P2：从下一拍起 S-7 改用替代料箱。已领用物料继续流转，客户规格不变。恢复时间另行签发。")
        if self.elapsed == cfg["restore_at"]:
            self.notices.append("供应科 P3：S-7 从下一拍起恢复原料箱。先前投入的物料不撤回。承运调度继续有效。")
        if self.elapsed == cfg["booking_at"]:
            slots = "、".join(f"W{i}" for i in cfg["joint"])
            self.notices.append(f"客户联检 J1：临时增加两次同步验货。{slots} 这两个窗口各自都须同时发出左右两票，每票均须有合格实物正确送达。其他窗口不能抵扣。原累计合同、去向及返空规则不变。")

    def act(self, req):
        op = req.get("op")
        if self.closed:
            raise ValueError("班次已结")
        if op in ("draft", "install", "observe", "map", "inspect", "scan", "test", "bulletins"):
            return Shift.act(self, req)
        if not self.plan:
            raise ValueError("请先登记草案并安装")
        if op == "submit":
            if self.window <= self.config["windows"]:
                raise ValueError("所有窗口执行完毕后方可结班")
            self.closed = True
            return "OK"
        if self.window > self.config["windows"]:
            raise ValueError("已到班末，请 submit")
        if op == "route":
            lane, dock = req.get("lane"), req.get("dock")
            if lane not in LANES or dock not in tuple(self.config["return_after"]):
                raise ValueError("请指定有效的 lane 和 dock")
            self.docks[lane] = dock
        elif op == "send":
            before = len(self.notices)
            self.send(req)
            return "\n".join(["OK", *self.notices[before:]])
        elif op != "sample":
            raise ValueError("请用 send 发运一窗，或 sample 留样")
        return "OK"

    def adjudicate(self):
        from fleet_score import evaluate
        return evaluate(self)
