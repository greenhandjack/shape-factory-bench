"""Read-only reference checks for the active suite, one simulator process per task."""
import argparse
import json
import os
import runpy
import subprocess
import sys

from scorecard import ROOT, NAMES, read, select
from verify_pr1 import check, verify
from evaluation.suite import BY_ID, INDEPENDENT, validate_catalog
from task_catalog import CURATED, EXTENSION, ORIGINAL, REPAIRS


def retrofit(task, factory, level):
    if "upgrade_count" not in level:
        ref = read(ROOT / "upgrades/validation.json")[task]
        predictions = ref["predicted_by_simulation"]
        for site in level["upgrade_sites"]:
            game = factory()
            game.authorized_upgrade(*site)
            score = game.upgrade_assessment(predictions)
            check(score["expected"] == predictions and score["cost"] == ref["cost_after"]
                  and score["passed"] == (list(site) == ref["optimal"]), (task, site))
        return len(predictions)
    results = read(ROOT / "upgrades/overflow-validation.json")
    plans = [p for p in results if len(p) == 2]
    check(len(plans) == 15 and sum(results[p]["layout_passed"] for p in plans) == 1, task)
    for plan in plans:
        game = factory()
        game.apply_submission_upgrade({"plan": plan})
        forecast = [sum(results[key][field]) for key in (*plan, plan) for field in ("good", "wrong")]
        score = game.upgrade_assessment(forecast)
        ref = results[plan]
        check(score["expected"] == forecast and score["passed"] == ref["layout_passed"]
              and score["correct"] == ref["good"] and score["wrong"] == ref["wrong"]
              and score["cost"] == ref["cost"], (task, plan))
    return len(plans)


def verify_extension(task, folder):
    from session import Session
    cases = read(folder / 'validation.json')['cases']
    positives = 0
    for case in cases:
        session = Session()
        for request in case['requests']:
            reply = session.act(request, render_image=False)
            check(reply['message'] == 'OK', (task, case['name'], request, reply))
        score = session.final_score()
        check(session.closed and score == Session.audit(session.actions).final_score(), case['name'])
        expected = case['expected']
        for field, value in expected.items():
            check(score[field] == value, (task, case['name'], field, value, score[field]))
        positives += int(score['passed'])
    check(0 < positives < len(cases), task)
    return dict(id=task, references=positives, negatives=len(cases)-positives)


def verify_task(row):
    task = row["id"]
    if task in INDEPENDENT:
        from evaluation.independent_dispatch import verify_reference
        return verify_reference(task)
    name = NAMES[task]
    os.environ["FACTORY_LESSON"] = task
    if name in EXTENSION:
        return verify_extension(task, EXTENSION[name])
    if name in CURATED:
        return verify(row, None)
    from engine import Factory, LEVEL
    if row["family"] == "retrofit":
        return dict(id=task, plans=retrofit(task, Factory, LEVEL))
    if name in REPAIRS:
        folder = REPAIRS[name]
        fixes = runpy.run_path(str(folder / "verify.py"))
        expected = read(folder / "checks.json")
        game = Factory()
        initial = game.score()
        check(initial == expected["as_saved"]["score"] and not initial["passed"], task)
        game.edit([fixes[k] for k in ("ALIGN", "PAINT", "SPEED")])
        fixed = game.score()
        check(fixed == expected["alignment+paint+speed"]["score"] and fixed["passed"], task)
        return dict(id=task, references=1, negatives=1)
    if row["family"] == "basic":
        ref = read(ROOT / "basics/validation" / name / "check.json")
        cases = [(ref["passing_blueprints"], ref["score"])]
    elif name == ORIGINAL:
        cases = [(read(ROOT / f"references/{mode}.json"), score)
                 for mode, score in read(ROOT / "reference_results.json").items()]
    else:
        refs = read(ROOT / "advanced/validation" / name / "check.json")["references"]
        cases = [(read(ROOT / f"advanced/{name}-{mode}.json"), score) for mode, score in refs.items()]
    check(cases and not Factory().score()["passed"], task)
    for blueprint, expected in cases:
        score = Factory.from_blueprint(blueprint).score()
        check(score["passed"] and score == expected, (task, score))
    return dict(id=task, references=len(cases), negatives=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=[r["id"] for r in select()])
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable report")
    args = parser.parse_args()
    if args.task:
        print(json.dumps(verify_task(BY_ID[args.task])))
        return
    validate_catalog()
    rows = select()
    check(rows and {NAMES[r["id"]] for r in select("main", source_pr=1)} == set(CURATED),
          "The active suite does not cover the authored tasks")
    results = []
    for row in rows:
        task = row["id"]
        child = subprocess.run([sys.executable, "-B", __file__, "--task", task],
                               capture_output=True, encoding="utf8", env=dict(os.environ, PYTHONUTF8="1"))
        if child.returncode:
            item = dict(id=task, ok=False, error=child.stderr.strip())
        else:
            item = dict(json.loads(child.stdout), ok=True)
        results.append(item)
        if not args.json:
            print("OK" if item["ok"] else "FAIL", task, row["name"], item.get("error", ""), flush=True)
    passed = sum(item["ok"] for item in results)
    if args.json:
        print(json.dumps(dict(verified=passed, total=len(results), tasks=results), indent=2))
    else:
        print(f"Offline checks: {passed}/{len(results)} (not agent scores)")
    if passed != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
