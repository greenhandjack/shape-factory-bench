"""Check the operator path, notice boundaries, image channel and scoring."""
from io import BytesIO
import json
from PIL import Image
from game import HERE, Shift, oracle
from display import png


def act(s,op,**args):
    req=dict(op=op,**args)
    msg=s.act(req)
    Image.open(BytesIO(png(s,req))).verify()
    return msg


def exercise(cfg,plan,slot):
    s=Shift(cfg)
    assert not s.notices
    act(s,"observe")
    act(s,"map")
    act(s,"inspect",x=22,y=1)
    assert "M2" in act(s,"draft",plan="BE")
    act(s,"install",plan=plan)
    act(s,"test")
    while s.elapsed<slot:
        act(s,"next")
    act(s,"scan")
    if s.elapsed>=cfg["dispatch_at"]:
        act(s,"route",dock=s.destination(s.elapsed+1))
    act(s,"release")
    while not s.closed:
        msg=act(s,"submit")
        if not s.closed:
            assert "L2" in msg and s.elapsed == cfg["dispatch_at"]
            act(s,"route",dock=s.destination(s.elapsed+1))
    return s


if __name__=="__main__":
    fixture=json.loads((HERE/"v1.json").read_text("utf8"))
    for loaded,lock,plan,slot,good in [
            (True,2,"CE",300,60),(True,1,"BE",120,200),
            (False,2,"CE",60,180),(False,1,"BE",60,240)]:
        cfg=dict(fixture,loaded=loaded,final_group=lock)
        assert oracle(cfg)==(good,[(plan,slot)])
        s=exercise(cfg,plan,slot)
        assert s.adjudicate()["passed"] and s.adjudicate()["good_at_destination"]==good
    early=exercise(fixture,"CE",240)
    assert early.adjudicate()["wrong"]==6 and not early.adjudicate()["passed"]
    assert not exercise(fixture,"AC",300).adjudicate()["checks"]["stable"]
    assert not exercise(fixture,"BE",120).adjudicate()["checks"]["maintenance"]
    print("Four gold trajectories, two dispatch boundaries, three counterexamples verified.")
