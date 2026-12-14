"""Offline fixture, counterfactual and public session checks for the repair order."""
import base64
from itertools import combinations
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
os.environ["FACTORY_LESSON"] = "shift-change"
from engine import Factory, LEVEL
from judge import replay
from session import Session

ALIGN = [5, 8, "belt", "W"]
PAINT = [0, 11, "yellow_fast", "E"]
SPEED = [6, 1, "cyan_fast", "S"]
TARGET = "SyCcSyCc:CcRyCcRy:SyRcSyRc"
MISALIGNED = "CcSyCcSy:RyCcRyCc"
ALIGNED = "SyCcSyCc:CcRyCcRy"
WRONG_TOP = "SwRcSwRc"
GOOD_TOP = "SyRcSyRc"


def main():
    cases = {}
    assert LEVEL["target"] == TARGET
    # Reinstall the archived blueprint through normal build validation.
    empty = Factory({})
    empty.edit(LEVEL["saved_layout"])
    assert len(empty.layout) == len(LEVEL["saved_layout"]) == 72
    assert empty.blueprint() == Factory().blueprint()

    def check(name, edits, good, wrong, passed):
        game = Factory()
        game.edit(edits)
        score, sample = game.cold_test()
        assert (score["correct"], score["wrong"], score["passed"]) == ([good]*3, [wrong]*3, passed), name
        cases[name] = dict(score=score, sample=sample)
        return game

    fixes = {"alignment": ALIGN, "paint": PAINT, "speed": SPEED}
    for n in range(4):
        for subset in combinations(fixes, n):
            quality_ok = "alignment" in subset and "paint" in subset
            good = (30 if "speed" in subset else 10) + (30 if quality_ok else 0)
            game = check("+".join(subset) or "as_saved", [fixes[k] for k in subset],
                         good, 0 if quality_ok else 30, good == 60)
            # Compare every delivered shape, even when the last sample comes from the good line.
            game.advance(220)
            bad_product = (ALIGNED if "alignment" in subset else MISALIGNED) + ":" + (
                GOOD_TOP if "paint" in subset else WRONG_TOP)
            assert {part for tick,part in game.deliveries if tick > 40} == {TARGET, bad_product}

    check("west_inlet_disconnected", [[10, 7, "remove"]], 10, 0, False)
    check("north_inlet_disconnected", [[11, 6, "remove"]], 0, 30, False)
    check("alternative_alignment", [[4, 8, "turn", "W"], PAINT, SPEED], 60, 0, True)
    check("four_changed_cells", [ALIGN, PAINT, SPEED, [0, 0, "belt", "E"]], 60, 0, True)
    over = check("five_changed_cells", [ALIGN, PAINT, SPEED, [0, 0, "belt", "E"],
                                        [1, 0, "belt", "E"]], 60, 0, False)
    assert over.cost == LEVEL["budget"] and over.changed_cells() == 5

    session = Session()
    def act(request, image=None):
        reply = session.act(request)
        assert reply["message"] == "OK" and {"message", "mime", "image"} <= reply.keys()
        png = base64.b64decode(reply["image"])
        if image:
            (HERE/image).write_bytes(png)
        return png

    assert session.game.tick == 221 and session.game.deliveries[-1] == (221, TARGET)
    assert cases["as_saved"]["sample"] == (219, MISALIGNED + ":" + WRONG_TOP)
    initial = act({"op":"observe"}, "initial.png")
    act({"op":"test"}, "trial.png")
    assert act({"op":"observe"}) == initial
    act({"op":"edit", "edits":[ALIGN]})
    assert act({"op":"reset"}) == initial
    assert session.act({"op":"submit"})["message"] != "OK" and not session.closed
    act({"op":"edit", "edits":[ALIGN, PAINT, SPEED]})
    before = act({"op":"test"}, "restored.png")
    act({"op":"step", "ticks":71})
    act({"op":"submit", "diagnosis":"离线参考验收。诊断依据见 validation.md。"})
    assert session.closed and session.game.score() == cases["alignment+paint+speed"]["score"]
    replayed = replay(session.actions)
    assert replayed.blueprint() == session.game.blueprint() and replayed.deliveries == session.game.deliveries
    assert before != initial

    # Test the real action boundary and a reconnect with one call left.
    limited = Session()
    assert limited.action_limit == 100 and '100' in (HERE/"task.md").read_text("utf8")
    limited.act({"op":"inspect","x":-1,"y":0})
    limited.act({"op":"reset"})
    for _ in range(limited.action_limit - 4):
        limited.act({"op":"observe"})
    limited.act({"op":"edit","edits":[ALIGN, PAINT, SPEED]})
    assert len(limited.actions) == 99 and limited.game.score()["passed"]
    restored = Session.restore(limited.actions)
    restored.act({"op":"submit","diagnosis":"离线边界验证"})
    assert restored.closed and restored.exhausted and len(restored.actions) == 100
    limited.act({"op":"test"})
    assert limited.exhausted and not limited.closed
    snapshot = limited.game.blueprint()
    for late in ({"op":"reset"},{"op":"edit","edits":[[0,0,"belt","E"]]},
                 {"op":"submit","diagnosis":"超限提交"}):
        assert limited.act(late)["message"] != "OK"
    assert not limited.closed and limited.game.blueprint() == snapshot and len(limited.actions) == 100
    assert Session.restore(limited.actions).exhausted
    (HERE/"checks.json").write_text(json.dumps(cases, indent=2)+"\n", "utf8")
    print(f"{len(cases)} scenarios checked; initial save, reset, submission and replay verified")


if __name__ == "__main__":
    main()
