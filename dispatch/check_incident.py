from copy import deepcopy
import json
from check import act
from game import HERE, TARGET
from incident import IncidentShift, incident_oracle


def run(cfg, policy):
    s=IncidentShift(cfg)
    act(s,"draft",plan="CE");act(s,"install",plan="BE")
    for t in range(0,420,60):
        if t==180:
            assert len(s.notices)==3 and "P2" in s.notices[-1]
            act(s,"route",lane="RIGHT",dock="WEST")
        if t==240:
            assert "P3" in s.notices[-1]
        before=deepcopy(s.line.__dict__)
        sample=s.sample()
        act(s,"sample")
        assert before==s.line.__dict__
        for lane,counts in sample.items():
            ideal=bool(counts) and all(p==TARGET for p in counts)
            if lane=="RIGHT":
                if t<cfg["right_from"]: ideal=False
                if policy=="restore_immediately" and t>=240: ideal=True
                if policy=="hold_immediately" and t==180: ideal=False
            if ideal and s.gates[lane] is None: act(s,"release",lane=lane)
            if not ideal and s.gates[lane] is not None: act(s,"hold",lane=lane)
        act(s,"next")
    act(s,"submit")
    return s.adjudicate()


if __name__=="__main__":
    cfg=json.loads((HERE/"v3.json").read_text())
    from unittest.mock import patch
    from display import png
    for current in (True, False):
        fixture = dict(cfg)
        if not current:
            fixture.pop("dispatch_cold_label")
        demo = IncidentShift(fixture)
        demo.act(dict(op="draft",plan="EF"))
        demo.act(dict(op="install",plan="EF"))
        with patch("display.frame", return_value=b"") as render:
            png(demo, {"op":"test"})
            report = render.call_args.kwargs["report"]
            assert min(report["correct"]) > 0 and not any(report["wrong"])
            assert report["passed"] == current
    opts,winners=incident_oracle(cfg)
    assert opts==160 and len(winners)==1 and winners[0]["plan"]=="BE"
    assert winners[0]["lanes"]["RIGHT"]==(90,[[120,180,360]])
    assert run(cfg,"sample")["passed"]
    early=run(cfg,"restore_immediately")
    assert early["wrong"]==30 and not early["passed"]
    early_hold=run(cfg,"hold_immediately")
    assert early_hold["good_at_destination"]==130 and not early_hold["wrong"]
    neutral=dict(cfg,alternate="Su"*4)
    opts2,neutral_winners=incident_oracle(neutral)
    assert opts2==220 and neutral_winners[0]["plan"]=="BE"
    assert run(neutral,"sample")["passed"]
    print("Blind online policy passes changed and unchanged supply; strict optimum 160 and 220; immediate hold loses 30; immediate restart dispatches 30 defects.")
