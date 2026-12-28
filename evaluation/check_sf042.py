"""Replay the single-A counterfactual and identify the uncounted main-line arrival."""
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["FACTORY_LESSON"] = "SF-042"
from engine import Factory, LEVEL, DIR


def check():
    log = ROOT / "results/astra-xsq-auto/SF-042/01/actions.jsonl"
    submit = json.loads(log.read_text("utf8").splitlines()[-1])["request"]
    assert submit["op"] == "submit" and submit["plan"] == "AB"
    layout = Factory()
    layout.authorized_upgrade(*LEVEL["upgrade_sites"][0])
    score = layout.score()
    line = Factory(layout.layout)
    outlet = (12, 4)
    dx, dy = DIR[line.layout[outlet][1]]
    assert (outlet[0]+dx, outlet[1]+dy) == line.hub
    arrivals = []
    for t in range(1, LEVEL["warmup"] + LEVEL["windows"] * LEVEL["window"] + 1):
        # At each tick the HUB accepts every ready output from its neighbours.
        ready = line.out.get(outlet)
        line.advance(1)
        if ready and ready[0] <= t and ready[1] == line.target and t > LEVEL["warmup"]:
            assert (t, line.target) in line.deliveries
            arrivals.append(t)
    # The two intervals stated in the recorded submission, after warmup.
    predicted = [t for t in [*range(19,110,6), *range(128,219,6)] if t > LEVEL["warmup"]]
    assert set(arrivals) - set(predicted) == {115} and set(predicted) <= set(arrivals)
    assert len(arrivals) == 29 and score["correct"] == [40,39,40]
    assert sum(score["correct"]) - submit["forecast"][0] == 1
    print("SF-042 A only:", score["correct"], "main-line ticks:", arrivals,
          "missed:", sorted(set(arrivals) - set(predicted)))


if __name__ == "__main__":
    check()
