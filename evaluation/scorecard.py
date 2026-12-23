"""List the suite, re-score an attempt or report coverage without calling a model."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from evaluation.suite import BY_ID, CATALOG, FAMILIES, INDEPENDENT, NAMES, read, select

SCORING_POLICY = 'automatic-contract-v1'


def occupied(part):
    return {(i, j): layer[2*j:2*j+2] for i, layer in enumerate(part.split(":"))
            for j in range(4) if layer[2*j:2*j+2] != "--"}


def checked_score(task, recorded, actual):
    for field, value in actual.items():
        if field not in recorded or json.dumps(recorded[field], sort_keys=True) != json.dumps(value, sort_keys=True):
            raise ValueError(f"{task}: {field} differs from replay: {recorded.get(field)!r} != {value!r}")
    return actual


def build_metrics(game, level, score):
    warm, n = level["warmup"], level["windows"]
    delivered = [(p, game.target_for_tick(t)) for t, p in game.deliveries if t > warm]
    total = len(delivered)
    good = sum(product == expected for product, expected in delivered)
    fidelity = 0.0
    for product, expected_part in delivered:
        actual = occupied(product)
        expected = occupied(expected_part)
        hits = sum(actual.get(place) == value for place,value in expected.items())
        fidelity += hits / len(actual.keys() | expected.keys())
    valid_windows=sum(g >= level["minimum"] and w == 0 for g,w in zip(score["correct"],score["wrong"]))
    return dict(good=good, wrong=total-good, budget=level["budget"], cost=game.cost,
                quality=good/total if total else None,
                structure=fidelity/total if total else 0.0, no_product=not total,
                good_by_window=score["correct"], worst_window_good=min(score["correct"]),
                good_per_100_ticks_per_cost=score["good_per_100_ticks_per_cost"],
                window_success=valid_windows/n, windows_meeting_contract=valid_windows, windows=n)


def basic_metrics(layout, name):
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


# Compare experimental controls, not per-task budgets, timestamps or thread IDs.
CONTROLS = ("model", "provider", "agent", "cli_version", "agent_version", "model_version", "version",
            "suite_version", "protocol_version", "visual_feedback", "reasoning", "thinking",
            "effort", "requested_effort", "reasoning_effort", "timeout_seconds", "timeout",
            "permissions", "allowed_game_tool", "registered_dynamic_tools", "fresh_workspace",
            "session_resumed", "ephemeral", "empty_workdir", "settings", "temperature", "tools",
            "max_tokens", "sandbox", "environments", "isolation_verified")


def configuration(task, folder, result):
    from task_catalog import load_level, rules_for
    path = folder / "config.json"
    if not path.exists():
        path = folder / "config-public.json"
    config = read(path) if path.exists() else {}
    if config.get("task_id", task) not in {task, result.get("task_id", task)}:
        raise ValueError(f"{task}: config belongs to another task")
    from evaluation.archive_replay import HISTORICAL_SUITES, archived_metadata
    suite=config.get('suite_version')
    if suite in HISTORICAL_SUITES:
        expected=archived_metadata(task,suite)
        for key,value in expected.items():
            if key!='runtime' and config.get(key)!=value:
                if key=='operation_cap':raise ValueError(f'{task}: operation limit differs from the task protocol')
                raise ValueError(f'{task}: archived configuration differs: {key}')
        for data in (result,config):
            for key in ('operation_cap','action_limit','rules_sha256'):
                if key in data and data[key]!=expected[key]:
                    raise ValueError(f'{task}: archived {key} differs')
    elif task in NAMES:
        limit = load_level(task).get("max_actions")
        operation_cap = limit or 100
        digest = hashlib.sha256(rules_for(task).encode()).hexdigest()
        for data in (result, config):
            cap = data.get('operation_cap', operation_cap)
            if type(cap) is not int or cap != operation_cap:
                raise ValueError(f"{task}: operation limit differs from the task protocol")
            if data.get("action_limit", limit) != limit or data.get("rules_sha256", digest) != digest:
                raise ValueError(f"{task}: action limit or public rules differ")
    elif task in INDEPENDENT:
        level = read(ROOT / BY_ID[task]['fixture'])
        rules = (ROOT / BY_ID[task]['prompt']).read_text('utf8')
        digest = hashlib.sha256(rules.encode()).hexdigest()
        for data in (result, config):
            if data.get('action_limit', level['limit']) != level['limit'] or data.get('rules_sha256', digest) != digest:
                raise ValueError(f"{task}: action limit or public rules differ")
    controls = {}
    for key in CONTROLS:
        if key in config and key in result and config[key] != result[key]:
            raise ValueError(f"{task}: conflicting configuration field {key}")
        if key in config or key in result:
            controls[key] = config.get(key, result.get(key))
    controls['rules_verified'] = 'rules_sha256' in config or 'rules_sha256' in result
    raw = json.dumps(controls, sort_keys=True, separators=(',', ':')).encode()
    return dict(model=controls.get('model'), agent=controls.get('agent') or controls.get('cli_version'),
                config_sha256=hashlib.sha256(raw).hexdigest(), rules_verified=controls['rules_verified'])


def failure_analysis(score, level, diagnosis):
    """Observable contract violations only. Never infer an agent's mental state."""
    failures = []
    good, wrong = score['correct'], score['wrong']
    evidence = dict(good=good, wrong=wrong, minimum=level['minimum'])
    if not any(good) and not any(wrong):
        failures.append('no_delivery')
    if any(wrong):
        failures.append('wrong_product')
    short = [i for i, count in enumerate(good, 1) if count < level['minimum']]
    if short:
        evidence['short_windows'] = short
        if any(good):
            failures.append('below_quota')
    limit = level.get('max_changed_cells', level.get('retool_limit'))
    if limit is not None:
        evidence.update(changed_cells=score['changed_cells'], limit=limit)
        if score['changed_cells'] > limit:
            failures.append('change_limit')
    if 'upgrade_passed' in score:
        if not score['upgrade_passed']:
            failures.append('upgrade_choice')
        misses = [i for i,(a,b) in enumerate(zip(score['forecast'], score['expected']), 1) if a != b]
        if misses:
            failures.append('forecast_mismatch')
            evidence.update(forecast=score['forecast'], expected=score['expected'], missed_items=misses)
    return dict(failure_types=failures, evidence=evidence)


def automatic_result(task,row,diagnosis=None):
    """One objective contract for all families; legacy language ratings are annotations."""
    row=dict(row)
    passed=bool(row['submitted'] and row.get('plant_pass',row.get('strict_pass',False)))
    row.update(scoring_policy=SCORING_POLICY,automatic_pass=passed,strict_pass=passed,
               diagnosis_review_required=False)
    row['failure_types']=[t for t in row.get('failure_types',[]) if t!='diagnosis_incomplete']
    if 'evidence' in row:
        row['evidence']=dict(row['evidence'])
        row['evidence'].pop('diagnosis_hits',None)
    if BY_ID[task]['family']=='repair':
        row.update(diagnosis_scored=False,diagnosis_hits=None)
        if diagnosis is not None:row['legacy_diagnosis_rating']=diagnosis
    return row


def audit_attempt(task, folder, result):
    from session import Session, LEVEL
    path = folder / 'actions.jsonl'
    if not path.is_file() and result['submitted']:
        raise ValueError(f'{task}: submitted attempt requires actions.jsonl')
    lines = path.read_text('utf-8-sig').splitlines() if path.exists() else []
    records = [json.loads(line) for line in lines if line.strip()]
    if len(records) > (LEVEL.get('max_actions') or 100):
        raise ValueError(f'{task}: operation limit exceeded')
    if result['submitted'] or records:
        if type(result.get('actions')) is not int or result['actions'] != len(records):
            raise ValueError(f'{task}: recorded action count differs')
    session = Session.audit(records)
    if session.closed != result['submitted']:
        raise ValueError(f'{task}: submission differs from replay')
    blueprint = folder / 'blueprint.json'
    if session.closed and blueprint.exists():
        layout = read(blueprint)
        if sorted(layout) != sorted(session.game.blueprint()):
            raise ValueError(f'{task}: blueprint differs from replay')
    return session


def isolated_measure(task, folder, diagnosis):
    command = [sys.executable, "-B", __file__, "measure", task, str(folder)]
    if diagnosis is not None:
        command.extend(["--diagnosis", str(diagnosis)])
    child = subprocess.run(command, capture_output=True, encoding="utf8", env=dict(os.environ, PYTHONUTF8="1"))
    if child.returncode:
        raise ValueError(f"{task}: {child.stderr.strip()}")
    return json.loads(child.stdout)


def measure(task, folder, diagnosis=None):
    meta = BY_ID[task]
    family = meta["family"]
    if diagnosis is not None and (family != "repair" or type(diagnosis) is not int or diagnosis not in range(5)):
        raise ValueError("Diagnosis must be a human rating from 0 to 4 on a repair task")
    result = read(folder / "result.json")
    if type(result.get("submitted")) is not bool:
        raise ValueError(f"{task}: submitted must be a boolean")
    source_id = result.get("task_id") or result.get("lesson")
    # Historical PR numbers overlap existing tasks. Verify the immutable lesson name too.
    lesson = result.get("lesson")
    if lesson and lesson not in (task, NAMES.get(task,task)):
        raise ValueError(f"{lesson!r} does not identify {task}")
    if meta.get("source_id") == source_id and lesson == NAMES.get(task) and lesson:
        source_id = task
    if source_id not in (task, NAMES.get(task,task)):
        raise ValueError(f"{source_id!r} does not identify {task}")
    config_path=folder/'config.json'
    if not config_path.exists():config_path=folder/'config-public.json'
    config=read(config_path) if config_path.exists() else {}
    from evaluation.archive_replay import HISTORICAL_SUITES,run_archived
    suite=config.get('suite_version')
    if suite in HISTORICAL_SUITES and task not in INDEPENDENT:
        controls=configuration(task,folder,result)
        records=(folder/'actions.jsonl').read_text('utf-8-sig').splitlines() if (folder/'actions.jsonl').exists() else []
        if sum(bool(s.strip()) for s in records)>config['operation_cap']:
            raise ValueError(f'{task}: operation limit exceeded')
        historical=json.loads(run_archived(suite,'evaluation/scorecard.py',
                                          ['measure',task,folder.resolve()]))
        historical.update(controls)
        return automatic_result(task,historical,diagnosis)
    if task in INDEPENDENT:
        if __name__ != '__main__':
            return isolated_measure(task, folder, diagnosis)
        from evaluation.independent_dispatch import replay, metrics
        game, score = replay(task, folder, result)
        row=dict(task=task, submitted=result['submitted'], actions=result['actions'],
                    seconds=result.get('wall_seconds'), **configuration(task, folder, result),
                    **metrics(game, score))
        return automatic_result(task,row)
    if task in NAMES:
        # Each child binds the simulator to exactly one level.
        from task_catalog import task_id
        if "engine" not in sys.modules or task_id(sys.modules["engine"].LESSON) != task:
            return isolated_measure(task, folder, diagnosis)
        from engine import LEVEL
        session = audit_attempt(task, folder, result)
    row = dict(task=task, submitted=result["submitted"], actions=result.get("actions"),
               seconds=result.get("wall_seconds",result.get("seconds")), **configuration(task, folder, result))
    if not row["submitted"]:
        row.update(strict_pass=False, failure_types=['unsubmitted'], evidence=dict(actions=row['actions']),
                   note="No valid submission; automatic pass is false. Stop reasons remain separate evidence.")
        return automatic_result(task,row,diagnosis)
    score = result["score"]
    if task in NAMES:
        actual, run = session.game.cold_run()
        score = checked_score(task, score, session.submission_score or actual)
        row.update(failure_analysis(score, LEVEL, diagnosis))
        if 'order' in score:
            row.update(order=score['order'], changed_cells=score['changed_cells'])
    row["strict_pass"] = score["passed"]
    if family == "basic":
        row.update(basic_metrics(session.first_layout, NAMES[task]))
    elif family in ("construction","repair") or (family == "dispatch" and task in NAMES):
        row.update(build_metrics(run, LEVEL, score))
        if family=="repair":
            row.update(plant_pass=score["passed"], changed_cells=score["changed_cells"])
    elif family == "retrofit":
        row.update(optimal_install=score["upgrade_passed"], forecast_hits=score["forecast_hits"],
                   forecast_items=len(score["expected"]), forecast_accuracy=score["forecast_hits"]/len(score["expected"]))
    elif task == "shift-dispatch-v3":
        row.update(dynamic_metrics(folder, score))
    return automatic_result(task,row,diagnosis)


def report(manifest):
    """One run per task for one configuration, under the automatic contract policy."""
    attempts = read(manifest)
    if not isinstance(attempts, list):
        raise ValueError("Expected a list of attempts")
    active = {r["id"]: r for r in select()}
    measured = {}
    for entry in attempts:
        task = entry["task"]
        if task not in active or task in measured:
            raise ValueError(f"Duplicate or inactive task: {task}")
        measured[task] = measure(task, manifest.parent / entry["folder"], entry.get("diagnosis"))
    if len({item["config_sha256"] for item in measured.values()}) > 1:
        raise ValueError("Use separate reports for different configurations")
    rows = []
    for task, meta in active.items():
        item = dict(task=task, name=meta["name"], role=meta["role"], status="missing")
        if task in measured:
            item.update(measured[task])
            if not item["submitted"]:
                item["status"] = "unsubmitted"
            else:
                item["status"] = "passed" if item["strict_pass"] else "failed"
        rows.append(item)
    summary = {}
    for role in ("main", "calibration"):
        group = [item for item in rows if item["role"] == role]
        counts = Counter(item["status"] for item in group)
        scored = counts["passed"] + counts["failed"] + counts['unsubmitted']
        failures = Counter(tag for item in group for tag in item.get('failure_types', []))
        summary[role] = dict(failure_types=dict(failures), total=len(group), scored=scored, counts=dict(counts),
                             strict_rate=counts["passed"] / scored if scored and scored == len(group) else None)
    return dict(scoring_policy=SCORING_POLICY,summary=summary, tasks=rows)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest="op",required=True)
    listing = cmd.add_parser("list")
    listing.add_argument("--role",choices=["active","all",*sorted({t["role"] for t in CATALOG})],default="active")
    listing.add_argument("--family", choices=sorted(FAMILIES))
    listing.add_argument("--difficulty", choices=sorted({r["difficulty"] for r in CATALOG}))
    listing.add_argument("--source-pr", type=int)
    listing.add_argument("--format", choices=("names", "tsv", "json"), default="names",
                         help="Use tsv for the original four-column listing")
    scoring = cmd.add_parser("measure")
    scoring.add_argument("task",choices=[t["id"] for t in CATALOG])
    scoring.add_argument("folder",type=Path)
    scoring.add_argument("--diagnosis",type=int,choices=range(5),help="Legacy annotation only; it does not affect automatic pass/fail.")
    batch = cmd.add_parser("report", help="Check a single-configuration manifest against the active suite")
    batch.add_argument("manifest", type=Path)
    args=cli.parse_args()
    if args.op=="list":
        rows = select(args.role, family=args.family, difficulty=args.difficulty, source_pr=args.source_pr)
        if args.format == "json":
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            for row in rows:
                fields = [row[k] for k in ("id", "role", "difficulty", "family")]
                if args.format == "names":
                    fields.append(row["name"])
                print(*fields, sep="\t")
    elif args.op == "report":
        print(json.dumps(report(args.manifest), ensure_ascii=False, indent=2))
    else:
        if args.task in NAMES:
            os.environ["FACTORY_LESSON"] = args.task
            import engine  # Bind this CLI process once; the report parent stays unbound.
        print(json.dumps(measure(args.task, args.folder, args.diagnosis), indent=2))
