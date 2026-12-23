"""Check PR #1 main-suite levels in fresh engine processes. Optional argument: PR checkout."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from scorecard import CATALOG, NAMES, measure, read
from task_catalog import CURATED, REPAIR_TASKS, rules_for


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify(row, archive):
    key = row["id"]
    os.environ["FACTORY_LESSON"] = key
    from engine import Factory, LEVEL
    from session import Session
    from mcode_factory_mcp import schema_for
    name = NAMES[key]
    rules = rules_for(key)
    repair = row["family"] == "repair"
    check(rules.startswith("# " + key) and f"每窗至少 {LEVEL['minimum']} 件" in rules, key)
    check(repair == (name in REPAIR_TASKS) == ("saved_layout" in LEVEL)
          == ("diagnosis" in schema_for(key)["properties"]), name)
    data = read(CURATED[name] / "validation.json")
    refs = data["references"]
    negatives = data["negatives"]

    def compare(game, expected, passed):
        actual = game.score()
        check(actual["passed"] is passed and expected.items() <= actual.items(),
              (key, actual, expected))

    check(refs and negatives, name)
    if repair:
        compare(Factory(), data["initial_expected"], False)
        blank = Session()
        blank.act({"op":"submit"})
        check(blank.closed and not blank.final_score()['passed'], "blank note must not bypass the broken plant contract")
    for item in refs.values():
        game = Factory.from_blueprint(item["blueprint"])
        compare(game, item["expected"], True)
        session = Session()
        remove = [[x,y,"remove"] for x,y in session.game.layout.keys() - game.layout.keys()]
        session.act({"op":"edit", "edits":remove + item["blueprint"]})
        session.act({"op":"submit", "diagnosis":"protocol check"} if repair else {"op":"submit"})
        check(session.closed and session.game.layout == game.layout, key)
    for case in negatives.values():
        game = Factory.from_blueprint(refs[case["reference"]]["blueprint"])
        game.edit(case["edits"])
        compare(game, case["expected"], False)
    out = dict(id=key, references=len(refs), negatives=len(negatives))
    if archive:
        old = row["source_id"]
        batch = "expansion-batch1" if old < "SF-014" else "challenge-batch2"
        parent = archive / "model_runs" / ("20261210-DS41-" + batch) / "trials"
        folder, = parent.glob(f"*-{old}-r01")
        result = read(folder / "result.json")
        check(result["lesson"] == name and result["task_id"] == old, name)
        session = Session()
        tests = []
        for line in (folder / "actions.jsonl").read_text("utf8").splitlines():
            record = json.loads(line)
            response = session.act(record["request"])
            check(record["result"] == response["message"], (name, len(session.actions)))
            if repair and record["request"].get("op") == "test":
                score = session.game.score()
                tests.append([len(session.actions), score["correct"][0], score["wrong"][0]])
        check(len(session.actions) == result["actions"] and session.closed == result["submitted"], name)
        if session.closed:
            check(session.game.score() == result["score"], name)
            check(session.game.layout == Factory.from_blueprint(read(folder / "blueprint.json")).layout, name)
        metrics = measure(key, folder)
        out.update(actions=len(session.actions), submitted=session.closed, tests=tests,
                   seconds=metrics["seconds"], final_cost=session.game.cost,
                   final_good=session.game.score()["correct"], final_wrong=session.game.score()["wrong"])
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="?")
    parser.add_argument("--task")
    args = parser.parse_args()
    rows = [row for row in CATALOG if row.get("source_pr") == 1]
    check(len(rows) == 10 and all(r["role"] == "main" for r in rows)
          and {NAMES[r["id"]] for r in rows} == set(CURATED), "catalog mismatch")
    if args.task:
        print(json.dumps(verify(next(row for row in rows if row["id"] == args.task), args.archive)))
    else:
        for row in rows:
            subprocess.run([sys.executable, "-B", __file__, *sys.argv[1:], "--task", row["id"]], check=True)
