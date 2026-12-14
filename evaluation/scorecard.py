"""List the evaluation suite or measure one recorded run without calling a model."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


CATALOG = read(HERE / "catalog.json")
NAMES = read(ROOT / "task_ids.json")


def occupied(part):
    return {(i, j): layer[2*j:2*j+2] for i, layer in enumerate(part.split(":"))
            for j in range(4) if layer[2*j:2*j+2] != "--"}


def build_metrics(folder, task, score):
    os.environ["FACTORY_LESSON"] = task
    from engine import Factory, LEVEL
    game = Factory.from_blueprint(read(folder / "blueprint.json"))
    warm, span, n = (LEVEL[k] for k in ("warmup", "window", "windows"))
    game.advance(warm + span*n)
    target = LEVEL["target"]
    products = Counter(p for t,p in game.deliveries if t > warm)
    total = sum(products.values())
    assert products[target] == sum(score["correct"]) and total-products[target] == sum(score["wrong"])
    expected = occupied(target)
    fidelity = 0.0
    for product, count in products.items():
        actual = occupied(product)
        hits = sum(actual.get(place) == value for place,value in expected.items())
        fidelity += count * hits / len(actual.keys() | expected.keys())
    valid_windows=sum(g >= LEVEL["minimum"] and w == 0 for g,w in zip(score["correct"],score["wrong"]))
    return dict(good=products[target], wrong=total-products[target], budget=LEVEL["budget"], cost=game.cost,
                quality=products[target]/total if total else None,
                structure=fidelity/total if total else 0.0, no_product=not total,
                good_by_window=score["correct"], worst_window_good=min(score["correct"]),
                good_per_100_ticks_per_cost=score["good_per_100_ticks_per_cost"],
                window_success=valid_windows/n, windows_meeting_contract=valid_windows, windows=n)


def basic_metrics(folder, name):
    audit = read(folder / "audit.json")
    if "first_placement" in audit:
        first = audit["first_placement"]
    else:
        layout = audit["first_layout"] or []
        first = layout[0] if layout else None
    ref, = read(ROOT / "basics" / "validation" / name / "check.json")["passing_blueprints"]
    return dict(first_cell=bool(first and first[:2]==ref[:2]), first_device=bool(first and first[2]==ref[2]),
                first_direction=bool(first and first[3]==ref[3]), first_complete=first==ref)


def dynamic_metrics(folder, score):
    sys.path.insert(0, str(ROOT / "dispatch"))
    from game import END, TARGET, cold, acceptable, install, stock
    from incident import feed_change
    from lanes import LANES, advance_line
    fixture = read(folder / "fixture.json")
    line = stock(fixture)
    plan = score["installed"]
    install(line, plan)
    original = line.sources[tuple(fixture["inlet"])][1]
    feasible = acceptable(cold(plan)) and fixture["tags"][fixture["final_group"]-1] not in plan
    safe_slots = {lane:set() for lane in LANES}
    capacity = {lane:0 for lane in LANES}
    for slot in range(0, END, 60):
        feed_change(line, fixture, slot, original)
        deliveries = advance_line(line, 60)
        for lane in LANES:
            items = [p for _,l,p in deliveries if l == lane]
            if lane == "RIGHT" and slot < fixture["right_from"]:
                continue
            if items and all(p == TARGET for p in items):
                capacity[lane] += len(items)
                safe_slots[lane].add(slot)
    reachable = sum(capacity.values()) if feasible and all(capacity.values()) else 0
    open_slots = set()
    opened = False
    actions = score["gate_history"]
    for slot in range(fixture["right_from"], END, 60):
        for t,lane,op in actions:
            if lane == "RIGHT" and t == slot:
                opened = op == "release"
        if opened:
            open_slots.add(slot)
    union = safe_slots["RIGHT"] | open_slots
    shipped = score["shipped"]
    max_good = score["optimal"]
    return dict(shipped=shipped, wrong=score["wrong"], misrouted=score["misrouted"],
                quality=(shipped-score["wrong"])/shipped if shipped else None,
                routing=(shipped-score["misrouted"])/shipped if shipped else None,
                good_at_destination=score["good_at_destination"], plan=plan,
                plan_capacity=reachable, oracle=max_good, plan_efficiency=reachable/max_good,
                right_open=sorted(open_slots), right_safe=sorted(safe_slots["RIGHT"]),
                right_timing=len(safe_slots["RIGHT"] & open_slots)/len(union) if union else None,
                compliant_yield=(score["good_at_destination"]/max_good
                    if all(v for k,v in score["checks"].items() if k != "yield_90_percent") else 0))


def measure(task, folder, diagnosis=None):
    family = next(row["family"] for row in CATALOG if row["id"] == task)
    result = read(folder / "result.json")
    source_id = result.get("task_id") or result.get("lesson")
    # Historical PR numbers overlap existing tasks. Verify the immutable lesson name too.
    lesson = result.get("lesson")
    if lesson and lesson not in (task, NAMES.get(task,task)):
        raise ValueError(f"{lesson!r} does not identify {task}")
    meta = next(row for row in CATALOG if row["id"] == task)
    if meta.get("source_id") == source_id and lesson == NAMES.get(task) and lesson:
        source_id = task
    if source_id not in (task, NAMES.get(task,task)):
        raise ValueError(f"{source_id!r} does not identify {task}")
    row = dict(task=task, model=result.get("model"), submitted=result["submitted"],
               actions=result.get("actions"), seconds=result.get("wall_seconds",result.get("seconds")))
    if row["actions"] is None and (folder/"actions.jsonl").exists():
        row["actions"] = len((folder/"actions.jsonl").read_text("utf8").splitlines())
    if not row["submitted"]:
        row.update(strict_pass=None, note="Classify the stop as an agent failure or infrastructure failure before aggregation.")
        return row
    score = result["score"]
    row["strict_pass"] = score["passed"]
    if family == "basic":
        row.update(basic_metrics(folder, NAMES[task]))
    elif family in ("construction","repair"):
        row.update(build_metrics(folder, task, score))
        if family=="repair":
            row.update(plant_pass=score["passed"], changed_cells=score["changed_cells"], diagnosis_hits=diagnosis)
            row["strict_pass"] = False if not score["passed"] else (diagnosis==4 if diagnosis is not None else None)
    elif family == "retrofit":
        row.update(optimal_install=score["upgrade_passed"], forecast_hits=score["forecast_hits"],
                   forecast_items=len(score["expected"]), forecast_accuracy=score["forecast_hits"]/len(score["expected"]))
    elif task=="shift-dispatch-v3":
        row.update(dynamic_metrics(folder, score))
    return row


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest="op",required=True)
    listing = cmd.add_parser("list")
    listing.add_argument("--role",choices=["active","all",*sorted({t["role"] for t in CATALOG})],default="active")
    scoring = cmd.add_parser("measure")
    scoring.add_argument("task",choices=[t["id"] for t in CATALOG])
    scoring.add_argument("folder",type=Path)
    scoring.add_argument("--diagnosis",type=int,choices=range(5),help="Existing human review for a repair task, scored out of four.")
    args=cli.parse_args()
    if args.op=="list":
        for row in CATALOG:
            if args.role in ("all",row["role"]) or args.role=="active" and row["role"] in ("calibration","main"):
                print(row["id"],row["role"],row["difficulty"],row["family"],sep="\t")
    else:
        print(json.dumps(measure(args.task,args.folder,args.diagnosis),ensure_ascii=True,indent=2))
