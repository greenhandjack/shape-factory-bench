"""Verify both orders in isolated engine processes; save their public initial PNGs."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from task_catalog import load_level


def check(order):
    from engine import Factory, LEVEL
    from session import Session
    from judge import replay
    from mcode_factory_mcp import schema_for

    expected = [20, 20, 40] if order == "SF-011" else [40, 20, 20]
    assert "forecast" in schema_for(order)["properties"]
    control = Factory()
    assert (len(control.layout), control.cost, LEVEL["budget"]) == (148, 186, 192)
    assert control.score()["correct"] == [20]*3 and control.score()["wrong"] == [0]*3
    s = Session()
    image = s.act({"op":"observe"})["image"]
    (HERE/f"{order}.png").write_bytes(base64.b64decode(image))
    for req in ({"op":"edit", "edits":[[12,1,"red_fast","E"]]},
                {"op":"submit", "x":12, "y":1, "diagnosis":"check", "forecast":[20]},
                {"op":"submit", "x":0, "y":0, "diagnosis":"check", "forecast":expected}):
        assert s.act(req)["message"] != "OK" and not s.closed
    assert s.game.blueprint() == control.blueprint()
    for site, n in zip(LEVEL["upgrade_sites"], expected):
        game = Factory()
        game.authorized_upgrade(*site)
        scored = game.score()
        assert Factory.from_blueprint(game.blueprint()).score() == scored
        assert scored["correct"] == [n]*3 and scored["wrong"] == [0]*3
        assert scored["cost"] == 192 and scored["passed"] == (n==40)
        # Recount wall-clock windows after a different warmup independently of cold_test.
        game.advance(401)
        for start in (137, 260, 335):
            delivered = [p for t,p in game.deliveries if start < t <= start+60]
            assert len(delivered) == n and set(delivered) == {LEVEL["target"]}
        req = dict(op="submit", x=site[0], y=site[1], diagnosis="reference", forecast=expected)
        run = Session()
        assert run.act(req)["message"] == "OK" and run.closed
        assert run.submission_score["passed"] == (n==40) and run.submission_score["forecast_hits"] == 3
        assert replay(run.actions).score() == scored
        assert Session.restore(run.actions).submission_score == run.submission_score
        assert run.act(dict(op="reset"))["message"] != "OK"
    best = LEVEL["upgrade_sites"][expected.index(40)]
    miss = Session()
    miss.act(dict(op="submit", x=best[0], y=best[1], diagnosis="reference", forecast=[20]*3))
    assert miss.submission_score["upgrade_passed"] and not miss.submission_score["passed"]
    return dict(control=20, predicted_by_simulation=expected, optimal=list(best),
                windows=3, wrong_per_window=0, cost_after=192)


if __name__ == "__main__":
    if len(sys.argv)>1:
        print(json.dumps(check(sys.argv[1])))
    else:
        versions = [load_level(i) for i in ("SF-011", "SF-012")]
        layouts = [{(x,y):(k,d) for x,y,k,d in v["saved_layout"]} for v in versions]
        assert {k:v for k,v in versions[0].items() if k!="saved_layout"} == {
            k:v for k,v in versions[1].items() if k!="saved_layout"}
        assert layouts[0].keys() == layouts[1].keys()
        assert [p for p in layouts[0] if layouts[0][p]!=layouts[1][p]] == [(13,4),(13,12)]
        results = {}
        for order in ("SF-011", "SF-012"):
            output = subprocess.check_output([sys.executable, __file__, order],
                                             env=dict(os.environ, FACTORY_LESSON=order))
            results[order] = json.loads(output)
        (HERE/"validation.json").write_text(json.dumps(results,indent=2)+"\n","utf8")
        print(json.dumps(results))
