import json
from game import HERE, TARGET
from lanes import SplitShift, lane_oracle
from check import act


def operate(cfg,plan,gates,redirect=None,wrong_lane=False):
    s=SplitShift(cfg)
    act(s,"observe"); act(s,"draft",plan="CE"); act(s,"install",plan=plan)
    for t in range(0,420,60):
        for lane,slot in zip(("LEFT","RIGHT"),gates):
            if t==slot: act(s,"release",lane=lane)
        if t==cfg["dispatch_at"]:
            lane="RIGHT" if cfg["watermark"]=="RING" else "LEFT"
            if wrong_lane: lane="LEFT" if lane=="RIGHT" else "RIGHT"
            act(s,"route",lane=lane,dock=redirect or s.orders[lane])
        act(s,"next")
    act(s,"submit")
    return s


if __name__=="__main__":
    cfg=json.loads((HERE/"v2.json").read_text())
    for group,plan,slots,expected in [(2,"BE",(0,120),220),(1,"CE",(0,300),179)]:
        for mark in ("RING","DIAMOND"):
            variant=dict(cfg,final_group=group,watermark=mark)
            state=operate(variant,plan,slots)
            score=state.adjudicate()
            assert score["passed"] and score["good_at_destination"]==expected
            boundary=variant["dispatch_at"]
            assert all(a=="NORTH" for t,l,p,a,e in state.receipts if t<=boundary)
    dirty=operate(cfg,"BE",(0,0))
    assert dirty.orders["RIGHT"]=="SOUTH" and dirty.adjudicate()["wrong"]==30
    assert not dirty.adjudicate()["misrouted"]
    incorrect=operate(cfg,"BE",(0,0),redirect="EAST")
    assert incorrect.adjudicate()["misrouted"]>0
    other=operate(cfg,"BE",(0,120),redirect="EAST",wrong_lane=True)
    assert all(v["misrouted"]>0 for v in other.adjudicate()["by_lane"].values())
    print("Four compliant workflows including swapped scope. Dirty, clean and wrong-lane controls verified.")
