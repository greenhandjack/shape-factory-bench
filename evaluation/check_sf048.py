"""Remove feeder belts from the submitted SF-048 layout; never edit the logged run."""
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["FACTORY_LESSON"] = "SF-048"
from engine import Factory


def check():
    path = ROOT / "results/astra-bzz-auto/SF-048/01/blueprint.json"
    blueprint = json.loads(path.read_text("utf8"))
    upper, lower = [(2, 2), (2, 3)], [(2, 5), (2, 6)]
    for cut, cost, count in [([], 20, 30), (upper, 18, 30),
                             (lower, 18, 30), (upper + lower, 16, 20)]:
        factory = Factory.from_blueprint(blueprint)
        if cut:
            assert all(factory.layout[cell][0] == 'belt' for cell in cut)
            factory.edit([[x, y, "remove"] for x, y in cut])
        score = factory.score()
        assert score["cost"] == cost and score["passed"] == (count >= 25)
        assert score["correct"] == [count] * 3 and score["wrong"] == [0] * 3
        print("SF-048", "removed", cut, "cost", cost, "deliveries", score["correct"])


if __name__ == "__main__":
    check()
