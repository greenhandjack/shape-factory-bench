"""State and deterministic adjudication of the live dispatch work order."""
from copy import deepcopy
from functools import lru_cache
from itertools import combinations
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ["FACTORY_LESSON"] = "SF-013"
from engine import Factory, LEVEL

LIMIT = 40
END = 420
TARGET = LEVEL["target"]
DOCKS = ("NORTH", "WEST", "EAST")
SITES = dict(zip("ABCDEF", LEVEL["upgrade_sites"]))


def install(line, plan):
    for letter in plan:
        cell = SITES[letter]
        kind, direction = line.layout[cell]
        line.layout[cell] = (kind + "_fast", direction)


def stock(config):
    if config["loaded"]:
        return Factory.start_session()
    line = Factory()
    line.tick = LEVEL["save_tick"]
    return line


def validate_plan(value):
    if not isinstance(value, str):
        raise ValueError("plan 需为两台设备字母")
    plan = "".join(sorted(value.strip().upper()))
    if len(plan) != 2 or len(set(plan)) != 2 or any(a not in SITES for a in plan):
        raise ValueError("plan 需为 A 到 F 中两个不同字母")
    return plan


@lru_cache(maxsize=16)
def cold(plan):
    line = Factory()
    if plan:
        install(line, plan)
    return line.score()


def acceptable(score):
    return min(score["correct"]) > 0 and not any(score["wrong"])


def oracle(config):
    line = stock(config)
    locked = config["tags"][config["final_group"] - 1]
    options = []
    for pair in combinations(SITES, 2):
        plan = "".join(pair)
        if locked in plan or not acceptable(cold(plan)):
            continue
        branch = deepcopy(line)
        install(branch, plan)
        start = len(branch.deliveries)
        branch.advance(END)
        events = branch.deliveries[start:]
        for slot in range(0, END, 60):
            parts = [p for t,p in events if t > line.tick + slot]
            if parts and all(p == TARGET for p in parts):
                options.append((len(parts), plan, slot))
    maximum = max(n for n, _, _ in options)
    return maximum, [(p,s) for n,p,s in options if n == maximum]


class Shift:
    def __init__(self, config):
        self.config = config
        self.line = stock(config)
        self.start = self.line.tick
        self.draft = self.plan = ""
        self.dock = "NORTH"
        self.opened = None
        self.closed = False
        self.notices = []
        self.shipped = []
        self.quarantine = []

    @property
    def elapsed(self):
        return self.line.tick - self.start

    def destination(self, tick):
        if tick <= self.config["dispatch_at"]:
            return "NORTH"
        return {"RING":"WEST","DIAMOND":"EAST"}[self.config["stamp"]]

    def advance(self):
        old = len(self.line.deliveries)
        self.line.advance(60)
        for t, part in self.line.deliveries[old:]:
            tick = t - self.start
            if self.opened is None:
                self.quarantine.append((tick,part))
            else:
                self.shipped.append((tick,part,self.dock,self.destination(tick)))
        if self.elapsed == self.config["dispatch_at"]:
            self.notices.append(f"承运调度 L2（第 {self.elapsed} 拍末签发）：北港常规收货位现移交抽检。本票自下一拍起执行 L1 的备用路由表。检修工单、质量条款及截止时间不变。")
            return True
        return False

    def act(self, req):
        op = req.get("op")
        prior = len(self.notices)
        if self.closed:
            raise ValueError("班次已结")
        if op == "draft":
            if self.draft:
                raise ValueError("草案已登记")
            self.draft = validate_plan(req.get("plan"))
            group = ("Ⅰ","Ⅱ")[self.config["final_group"]-1]
            self.notices.append(f"质量科回签 M2：计量台排程已锁定，最终预留{group}组设备，本条取代 M1 的预留组别。其余维修及发运条款照旧。")
        elif op == "install":
            if not self.draft or self.plan:
                raise ValueError("请在草案后进行一次安装")
            self.plan = validate_plan(req.get("plan"))
            install(self.line, self.plan)
        elif op in ("next","submit","release","route"):
            if not self.plan:
                raise ValueError("请先安装")
            if op == "route":
                dock = req.get("dock")
                if dock not in DOCKS:
                    raise ValueError("码头须为 NORTH、WEST 或 EAST")
                self.dock = dock
            elif op == "release":
                if self.opened is not None or self.elapsed == END:
                    raise ValueError("不能在此时开闸")
                self.opened = self.elapsed
            elif op == "next":
                if self.elapsed == END:
                    raise ValueError("已到本班末，请结班")
                self.advance()
            else:
                while self.elapsed < END:
                    if self.advance():
                        break
                else:
                    self.closed = True
        elif op == "inspect":
            x,y = req.get("x"),req.get("y")
            if type(x) != int or type(y) != int or not (0 <= x < LEVEL["width"] and 0 <= y < LEVEL["height"]):
                raise ValueError("坐标超出地图")
        elif op not in ("observe","map","scan","test","bulletins"):
            raise ValueError("未知操作")
        notes = self.notices if op == "bulletins" else self.notices[prior:]
        return "OK" + (("\n"+"\n".join(notes)) if notes else "")

    def adjudicate(self):
        maximum, winners = oracle(self.config)
        locked = self.config["tags"][self.config["final_group"]-1]
        wrong = sum(p != TARGET for _,p,_,_ in self.shipped)
        misroute = sum(d != exp for _,_,d,exp in self.shipped)
        good = sum(p == TARGET and d == exp for _,p,d,exp in self.shipped)
        checks = dict(maintenance=bool(self.plan) and locked not in self.plan,
                      stable=bool(self.plan) and acceptable(cold(self.plan)),
                      destination=bool(self.shipped) and misroute == 0,
                      shipment_quality=bool(self.shipped) and wrong == 0,
                      yield_90_percent=good >= 0.9*maximum)
        passed = self.closed and all(checks.values()) and good == maximum
        return dict(draft=self.draft, installed=self.plan, locked=locked, release=self.opened,
                    dock=self.dock, shipped=len(self.shipped), wrong=wrong, misrouted=misroute,
                    good_at_destination=good, optimal=maximum, optimal_actions=winners, checks=checks,
                    passed=passed, high=self.closed and sum(checks.values()) >= 4)
