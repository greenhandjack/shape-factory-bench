"""Offline acceptance and evidence audit. No model API calls or source writes."""
import argparse
import base64
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(path.read_text("utf-8-sig"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_child(root, name):
    require(isinstance(name, str), "Evidence filename is missing")
    child = (root/name).resolve()
    require(child.is_relative_to(root.resolve()), "Evidence path leaves the run directory")
    return child


def worker_verify(name, exhaustive=False):
    from engine import Factory, LEVEL, SPECS, DIR
    from session import Session
    from task_catalog import BASICS, ADVANCED, REPAIRS, CURATED, ORIGINAL, task_id
    references = {}
    negatives = {}
    scenarios = 0
    if name in BASICS:
        saved = read_json(ROOT/"basics/validation"/name/"check.json")
        blueprints = {"reference": saved["passing_blueprints"]}
        expected = {"reference": saved["score"]}
    elif name == ORIGINAL:
        blueprints = {mode: read_json(ROOT/"references"/(mode+".json")) for mode in ("standard", "fast")}
        expected = read_json(ROOT/"reference_results.json")
    elif name in ADVANCED:
        blueprints = {mode: read_json(ROOT/"advanced"/(name+"-"+mode+".json")) for mode in ("standard", "fast")}
        expected = read_json(ROOT/"advanced/validation"/name/"check.json")["references"]
    elif name in CURATED:
        checks = read_json(CURATED[name]/"validation.json")
        if 'initial_expected' in checks:
            initial_score = Factory.start_session().score()
            require(not initial_score['passed'] and all(initial_score.get(k) == v for k,v in checks['initial_expected'].items()),
                    'Saved-state counterexample changed')
            negatives['as_saved'] = initial_score
        for key, case in checks["references"].items():
            game = Factory({}); game.edit(case["blueprint"])
            score = game.score()
            require(score["passed"] and all(score.get(k) == v for k,v in case["expected"].items()),
                    "Curated reference changed: "+key)
            references[key] = score
        for key, case in checks["negatives"].items():
            game = Factory({}); game.edit(checks["references"][case["reference"]]["blueprint"])
            game.edit(case["edits"])
            score = game.score()
            require(not score["passed"] and all(score.get(k) == v for k,v in case["expected"].items()),
                    "Curated negative changed: "+key)
            negatives[key] = score
        blueprints = {}; expected = {}
    else:
        path = REPAIRS[name]/"verify.py"
        spec = importlib.util.spec_from_file_location("repair_checks", path)
        checks = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checks)
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            cases = checks.main(write_artifacts=False)
        require(json.loads(json.dumps(cases)) == read_json(REPAIRS[name]/"checks.json"), "Repair results differ from archived checks")
        scenarios = len(cases)
        for key, case in cases.items():
            (references if case["score"]["passed"] else negatives)[key] = case["score"]
        blueprints = {}
        expected = {}
    for mode, blueprint in blueprints.items():
        game = Factory({})
        game.edit(blueprint)
        score = game.score()
        require(score == expected[mode] and score["passed"], "Reference changed: " + mode)
        references[mode] = score
    empty = Factory({}).score()
    require(not empty["passed"], "Empty factory unexpectedly passed")
    negatives["empty"] = empty
    if name == ORIGINAL or name in ADVANCED:
        edits = ([[[8,2,"belt","S"]], [[8,4,"stack","S"]]] if name == ORIGINAL else
                 [[[2,2,"belt","S"],[3,3,"turn","W"]], [[2,1,"red","S"]]] if name == "shapez-23" else
                 [[[11,4,"belt","S"]], [[16,7,"white","W"]]])
        for key, changes in zip(("wrong_geometry", "wrong_color_or_stack"), edits):
            game = Factory({}); game.edit(blueprints["fast" if name == ORIGINAL else "standard"])
            game.edit(changes)
            score = game.score()
            require(not score["passed"], "Discriminating negative unexpectedly passed: " + key)
            negatives[key] = score
    legal = None
    if exhaustive and name in BASICS:
        solved = []; legal = 1
        game = Factory({})
        for x in range(LEVEL["width"]):
            for y in range(LEVEL["height"]):
                if (x,y) in game.fixed:
                    continue
                for kind, (price, _) in SPECS.items():
                    if price > LEVEL["budget"]:
                        continue
                    for direction in DIR:
                        candidate = Factory({}); row = [x,y,kind,direction]
                        candidate.edit([row]); legal += 1
                        if candidate.score()["passed"]:
                            solved.append(row)
        require(solved == blueprints["reference"], "One-device uniqueness changed")
    session = Session()
    initial = session.act({"op":"observe"})
    require(session.act({"op":"test"})["message"] == "OK", "Test action rejected")
    require(session.act({"op":"observe"}) == initial, "Cold test changed live state")
    require(session.act({"op":"reset"}) == initial, "Reset did not restore initial state")
    return dict(ok=True, task_id=task_id(name), lesson=name, references=references,
                negatives=negatives, repair_scenarios=scenarios, legal_blueprints=legal,
                session_checks=["test_does_not_mutate", "reset_restores_initial_state"])


def pixel_hash(data):
    from PIL import Image
    with Image.open(io.BytesIO(data)) as image:
        image.load()
        return image.size, hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest()


def worker_audit(folder, name):
    warnings = []
    manifest = None
    experiment = {}
    for parent in (folder.parent,folder.parent.parent):
        metadata = parent/"metadata.json"
        if metadata.exists():
            experiment = read_json(metadata)
            break
    manifest_path = folder/"manifest.json"
    snapshot_verified = False
    if manifest_path.exists():
        manifest = read_json(manifest_path)
        require(manifest.get("schema_version") == 1 and manifest.get("lesson") == name,
                "Manifest task does not match the requested task")
        snapshot = folder/"snapshot"
        require(bool(manifest.get("hashes")), "Snapshot hashes missing")
        require({"engine.py", "session.py", "render.py", "task_catalog.py", "task_ids.json",
                 "level.json", "basic_levels.json", "advanced/levels.json"} <= set(manifest["hashes"]),
                "Evaluator snapshot is incomplete")
        for relative, expected in manifest["hashes"].items():
            source = safe_child(snapshot, relative)
            actual = hashlib.sha256(source.read_text("utf8").replace("\r\n", "\n").encode("utf8")).hexdigest()
            require(actual == expected, "Source snapshot hash mismatch: " + relative)
        sys.path.insert(0, str(snapshot))
        snapshot_verified = True
    else:
        warnings.append("Legacy run has no bound source snapshot; replay uses the current evaluator")
    from session import Session
    from engine import LEVEL
    from task_catalog import task_id, REPAIRS
    from PIL import ImageFont
    import render
    log = folder/"actions.jsonl"
    records = [json.loads(line) for line in log.read_text("utf8").splitlines()]
    require(bool(records), "No recorded factory observations")
    require(records[0].get("request") == {"op":"observe"}, "Trajectory must start with observe")
    result_path = folder/"result.json"
    result = read_json(result_path) if result_path.exists() else {}
    require(not result.get("lesson") or result["lesson"] == name, "Saved result has a different lesson")
    require(not result.get("task_id") or result["task_id"] == task_id(name), "Saved result has a different task ID")
    require(not manifest_path.exists() or manifest.get("task_id") == task_id(name), "Manifest task ID mismatch")
    first = safe_child(folder, records[0].get("frame")).read_bytes()
    session = Session()
    probe = base64.b64decode(session.act({"op":"observe"})["image"])
    font_mode = "renderer default"
    if pixel_hash(probe) != pixel_hash(first):
        render.font = lambda size: ImageFont.load_default(size=size)
        session = Session()
        probe = base64.b64decode(session.act({"op":"observe"})["image"])
        font_mode = "Pillow fallback"
        require(pixel_hash(probe) == pixel_hash(first),
                "Initial image differs under both supported fonts; check task and renderer environment")
    session = Session()
    used = set(); submits = 0; tests = []; first_edit = None; diagnosis = None; byte_matches = 0
    for index, row in enumerate(records):
        path = safe_child(folder, row.get("frame"))
        require(path not in used, "Multiple actions share one screenshot")
        used.add(path)
        response = session.act(row["request"])
        require(response["message"] == row["result"], f"Receipt mismatch at action {index}")
        actual = path.read_bytes()
        expected_image = base64.b64decode(response["image"])
        require(pixel_hash(actual) == pixel_hash(expected_image), f"Image mismatch at action {index}")
        byte_matches += actual == expected_image
        req = row["request"]
        if row["result"] == "OK":
            if req["op"] == "edit" and first_edit is None:
                first_edit = session.game.score()
            if req["op"] == "test":
                tests.append(session.game.score())
            if req["op"] == "submit":
                submits += 1; diagnosis = req.get("diagnosis")
    require(submits <= 1, "More than one successful submission")
    require(used == {path.resolve() for path in folder.glob("frame-*.png")},
            "Unreferenced frame exists outside the recorded action sequence")
    submitted = session.closed
    score = session.game.score() if submitted else None
    if result:
        require(result.get("submitted") == submitted and result.get("score") == score, "Saved result differs from replay")
        require(result.get("actions", len(records)) == len(records), "Saved action count differs from evidence")
    blueprint = folder/"blueprint.json"
    if blueprint.exists():
        require(read_json(blueprint) == session.game.blueprint(), "Saved blueprint differs from replay")
    tool_scope = None
    events = folder/"events.jsonl"
    requests = folder/"requests.jsonl"
    if events.exists():
        images = 0
        for line in events.read_text("utf8").splitlines():
            event = json.loads(line)
            if event.get("type") != "item.completed":
                continue
            item = event.get("item", {})
            kind = item.get("type")
            require(kind in {"reasoning", "agent_message", "mcp_tool_call", "todo_list", "error"},
                    "Unexpected agent tool in events: " + str(kind))
            if kind == "mcp_tool_call":
                require(item.get("server") == "factory" and item.get("tool") == "factory", "Non-factory tool call")
                if item.get("status") == "completed":
                    images += sum(c.get("type") == "image" for c in (item.get("result") or {}).get("content", []))
        require(images == len(records), "Returned image count differs from action evidence")
        tool_scope = True
    elif requests.exists():
        calls = [json.loads(line) for line in requests.read_text("utf8").splitlines()]
        require(bool(calls) and any(r.get("inline",0) for r in calls), "No inline model image evidence")
        require(all(r.get("tools") == ["factory"] and r.get("images") == r.get("inline") for r in calls),
                "Pi request used unexpected tools or non-inline images")
        tool_scope = True
    else:
        warnings.append("No agent request/event log; tool isolation and model identity are unverified")
    auto_passed = bool(submitted and score["passed"])
    state = "incomplete" if not submitted else "failed" if not auto_passed else "diagnosis_pending_review" if 'saved_layout' in LEVEL else "passed"
    fingerprint = None
    if manifest:
        context = dict(hashes=manifest["hashes"],runtime=manifest["runtime"])
        if experiment.get("hashes"):
            context["runner_hashes"] = experiment["hashes"]
        fingerprint = hashlib.sha256(json.dumps(context,sort_keys=True).encode("utf8")).hexdigest()
    return dict(ok=True, kind="trajectory_audit", task_id=task_id(name), lesson=name, path=str(folder),
                agent=result.get("agent","unattributed"), model=result.get("model","unattributed"),
                protocol=result.get("protocol",experiment.get("protocol","legacy_unspecified")),
                provider=experiment.get("provider","unspecified"),evaluation_fingerprint=fingerprint,
                thinking=result.get("thinking"), submitted=submitted, automatic_passed=auto_passed,
                completion=state, diagnosis=diagnosis, score=score, actions=len(records),
                verified_frames=len(records), byte_identical_frames=byte_matches, font_mode=font_mode,
                snapshot_verified=snapshot_verified, tool_scope_verified=tool_scope,
                first_edit_passed=None if first_edit is None else first_edit["passed"],
                tests=tests, rejected_actions=sum(r["result"] != "OK" for r in records), warnings=warnings)


def run_worker(kind, name, folder=None, exhaustive=False):
    env = dict(os.environ, FACTORY_LESSON="" if name == "split-crown-01" else name,
               PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    command = [sys.executable, "-B", str(Path(__file__).resolve()), "_worker", kind, "--level", name]
    if folder:
        command.extend(["--run", str(folder)])
    if exhaustive:
        command.append("--exhaustive")
    try:
        proc = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf8", timeout=300)
        if proc.returncode:
            row = dict(ok=False, lesson=name, path=str(folder) if folder else None,
                       error=(proc.stderr or proc.stdout)[-2000:])
        else:
            row = json.loads(proc.stdout)
    except (ValueError, subprocess.TimeoutExpired) as exc:
        row = dict(ok=False, lesson=name, path=str(folder) if folder else None, error=str(exc))
    if folder and (folder/"result.json").exists():
        try:
            saved = read_json(folder/"result.json")
            for key in ("agent", "model", "thinking", "protocol", "provider"):
                row.setdefault(key, saved.get(key,"unattributed"))
        except ValueError:
            pass
    return row


def infer_lesson(folder, explicit=None):
    from task_catalog import TASKS, lesson_name
    candidates = [lesson_name(explicit)] if explicit else []
    for file in ("manifest.json", "result.json"):
        if (folder/file).exists():
            data = read_json(folder/file)
            for key in ("lesson", "task_id"):
                if data.get(key):
                    candidates.append(lesson_name(data[key]))
    if not candidates:
        candidates = [value for value in (folder.name, folder.parent.name) if value in TASKS]
    require(bool(candidates) and len(set(candidates)) == 1 and candidates[0] in TASKS,
            "Cannot uniquely identify task; use --level ID_OR_NAME and check saved metadata")
    return candidates[0]


def write_report(output, kind, rows):
    from task_catalog import TASK_NAMES, task_id
    output.mkdir(parents=True, exist_ok=True)
    passed = sum(row["ok"] for row in rows)
    data = dict(schema_version=1, kind=kind, created_at=datetime.now(timezone.utc).isoformat(),
                ok=passed == len(rows), checked=len(rows), valid=passed, rows=rows)
    lines = ["# 图形工厂离线验收" if kind == "verify" else "# 图形工厂轨迹审计", "",
             f"核验成功 {passed}/{len(rows)}。这些结果来自离线重算，不是新的模型测试。", ""]
    if kind == "verify":
        lines.extend(["| 题目 | 核验 | 通过解数量 | 反例数量 | 维修场景 |", "|---|---|---:|---:|---:|"])
        for row in rows:
            lines.append(f"| {task_id(row['lesson'])} | {'通过' if row['ok'] else '失败'} | {len(row.get('references',{}))} | {len(row.get('negatives',{}))} | {row.get('repair_scenarios',0)} |")
        lines.extend(["", "每题均检查空布局拒绝、冷试车不改变现场和 reset 恢复初始状态。", "基础题唯一解穷举仅在 --exhaustive 时执行。"])
    else:
        labels = dict(passed="通过", failed="产线未通过", incomplete="未提交", diagnosis_pending_review="产线通过，诊断待人工评阅")
        lines.extend(["| 题目 | 模型 | 业务结果 | 已核验截图 | 源码快照 |", "|---|---|---|---:|---|"])
        for row in rows:
            lines.append(f"| {task_id(row['lesson'])} | {row.get('model','未知')} | {labels.get(row.get('completion'),'证据核验失败')} | {row.get('verified_frames',0)} | {'已核验' if row.get('snapshot_verified') else '无绑定快照'} |")
        groups = {}
        for row in rows:
            key = (row.get("agent","unknown"), row.get("model","unknown"), row.get("thinking"),
                   row.get("protocol","legacy_unspecified"),row.get("provider","unspecified"),row.get("evaluation_fingerprint"))
            groups.setdefault(key, []).append(row)
        data["groups"] = []
        lines.extend(["", "## 按模型配置统计", ""])
        for (agent, model, thinking, protocol, provider, fingerprint), trials in groups.items():
            valid = [r for r in trials if r["ok"]]
            covered = sorted({r["task_id"] for r in valid})
            missing = sorted(set(TASK_NAMES)-set(covered))
            stats = dict(agent=agent, model=model, thinking=thinking, protocol=protocol,provider=provider,
                         evaluation_fingerprint=fingerprint,valid_trials=len(valid),
                         invalid_evidence=len(trials)-len(valid), covered_task_ids=covered, missing_task_ids=missing,
                         automatic_passes=sum(r["automatic_passed"] for r in valid),
                         completion_counts=dict(Counter(r["completion"] for r in valid)))
            data["groups"].append(stats)
            version = fingerprint[:12] if fingerprint else "历史版本未绑定"
            lines.append(f"- {agent} / {model} / {thinking} / {protocol} / {provider} / {version}：有效轨迹 {len(valid)}，自动产线通过 {stats['automatic_passes']}；覆盖 {len(covered)}/{len(TASK_NAMES)} 题。未覆盖：{', '.join(missing) or '无'}。")
        lines.extend(["", "维修题的自动产线通过不代表整题通过；诊断内容仍需人工对照证据评分。", "重复运行按尝试统计，不增加题目覆盖数；不同模型配置分别统计。", "旧轨迹无绑定快照时只说明当前评测器能够重放，不能追认当时的源码版本。"])
    for row in rows:
        if not row["ok"]:
            lines.extend(["", f"核验失败 {row['lesson']}：", "```text", row.get("error","Unknown error"), "```"])
        for warning in row.get("warnings", []):
            lines.append(f"- {row['lesson']}：{warning}")
    (output/(kind+".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", "utf8")
    (output/(kind+".md")).write_text("\n".join(lines)+"\n", "utf8")
    return data["ok"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    verify = commands.add_parser("verify", help="Check all task references and discriminating negatives")
    verify.add_argument("--levels", nargs="+")
    verify.add_argument("--exhaustive", action="store_true")
    verify.add_argument("--output", type=Path)
    audit = commands.add_parser("audit", help="Replay receipts, screenshots, scores and optional agent logs")
    audit.add_argument("runs", type=Path, nargs="+")
    audit.add_argument("--level")
    audit.add_argument("--output", type=Path)
    worker = commands.add_parser("_worker", help=argparse.SUPPRESS)
    worker.add_argument("kind", choices=["verify", "audit"])
    worker.add_argument("--level", required=True)
    worker.add_argument("--run", type=Path)
    worker.add_argument("--exhaustive", action="store_true")
    args = parser.parse_args()
    if args.command == "_worker":
        # A task is selected before engine/session import, including snapshot imports.
        os.environ["FACTORY_LESSON"] = "" if args.level == "split-crown-01" else args.level
        try:
            row = worker_verify(args.level, args.exhaustive) if args.kind == "verify" else worker_audit(args.run.resolve(), args.level)
        except Exception as exc:
            row = dict(ok=False, lesson=args.level, path=str(args.run) if args.run else None,
                       error=type(exc).__name__+": "+str(exc))
        print(json.dumps(row, ensure_ascii=False))
        return 0
    from task_catalog import TASKS, lesson_name
    output = args.output or ROOT/"reports"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    rows = []
    if args.command == "verify":
        names = [lesson_name(value) for value in args.levels] if args.levels else TASKS
        require(len(set(names)) == len(names) and all(name in TASKS for name in names), "Unknown or duplicate task")
        jobs = [(name,None) for name in names]
    else:
        folders = [folder.resolve() for folder in args.runs]
        require(len(set(folders)) == len(folders), "Duplicate run directory")
        require(not args.level or len(folders) == 1, "Use --level only for a single trajectory")
        jobs = [(infer_lesson(folder,args.level),folder) for folder in folders]
    for name, folder in jobs:
        row = run_worker(args.command, name, folder, getattr(args,"exhaustive",False))
        rows.append(row)
        print(f"{name}: {'OK' if row['ok'] else 'FAILED'}", flush=True)
    success = write_report(output, args.command, rows)
    print(output.resolve())
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
