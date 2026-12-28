"""Offline validation and per-task statistics. Run with Python 3.14, Pillow 12.2.0."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "results"
sys.path.insert(0, str(ROOT))
from evaluation.suite import read, select, validate_catalog
from evaluation.archive_replay import HISTORICAL_SUITES, verify_archived
from evaluation.scorecard import SCORING_POLICY

FONTS = ROOT / "evaluation/replay-snapshots"
AGENTS = {"astra": "gpt-6-astra", "gemini": "gemini-4-argon", "deepseek": "deepseek-v4.1-flash-1214"}
IDENTITIES = {"gemini": "google/gemini-4-argon", "deepseek": AGENTS["deepseek"]}


def need(ok, message):
    if not ok:
        raise ValueError(str(message))


BATCHES = {
    "astra": ("astra-v1-auto", "astra-xsq-auto", "astra-bzz-auto"),
    "gemini": ("gemini-4-argon",),
    "deepseek": ("deepseek-1214-auto",),
}
MANIFEST = ROOT / "SUBMISSION-MANIFEST.sha256"


def session_dir(agent, task):
    """Resolve from the formal batches, never fall back to earlier runs."""
    candidates = [E / b / task / "01" for b in BATCHES[agent] if (E / b / task / "01").is_dir()]
    need(len(candidates) == 1, f"{agent}/{task}: expected one formal run, got {len(candidates)}")
    return candidates[0]


def checksum():
    if not MANIFEST.is_file():
        need((ROOT / "evaluation/build_submission.py").is_file(), "Missing submission manifest")
        return
    seen = set()
    for line in MANIFEST.read_text("utf8").splitlines():
        key, name = line.split("  ", 1)
        path = ROOT / name
        need(path.resolve().is_relative_to(ROOT) and name not in seen, name)
        need(sha256(path.read_bytes()).hexdigest() == key, name)
        seen.add(name)
    need(bool(seen), "empty manifest")
    expected = {
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "results").rglob("*")
        if p.is_file() and not p.name.startswith(".") and p.suffix != ".pyc"
    }
    need(expected == {p for p in seen if p.startswith("results/")}, "unregistered results")
    print("SHA-256 OK:", len(seen), "files", flush=True)


def csv_bytes(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def account(meta, agent, folder):
    cfg, res, m = [read(folder / (n + ".json")) for n in ["config", "result", "metrics"]]
    acts, events = [
        [json.loads(line) for line in (folder / (n + ".jsonl")).read_text("utf8").splitlines() if line]
        for n in ["actions", "events"]
    ]
    task = meta["id"]
    need(cfg["task_id"] == res["task_id"] == m["task"] == task, folder)
    need((folder / "trace.txt").stat().st_size > 0, folder)
    tool = json.dumps(
        read(folder / "tool.json"), sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode()
    need(sha256(tool).hexdigest() == cfg["tool_sha256"], folder)
    need(cfg["model"] == res["model"] == AGENTS[agent] and cfg["reasoning"] == "high", folder)
    adapter = "text_" + ("codex" if agent == "astra" else agent) + ".py"
    need(sha256((ROOT / adapter).read_bytes()).hexdigest() == cfg["adapter_sha256"], adapter)
    need(
        cfg["isolation_verified"]
        and cfg["prior_turns"] == 0
        and cfg["registered_dynamic_tools"] == ["factory"],
        folder,
    )
    need(cfg["timeout_seconds"] == 1800 and cfg["parallel_limit"] == 4, folder)
    need(events[0]["kind"] == "start" and events[-1]["kind"] == "end" and res["replay_ok"], folder)
    need(
        len(acts) == res["actions"] == res["verified_frames"] == m["actions"] <= cfg["operation_cap"],
        folder,
    )
    need(
        [a["seq"] for a in acts] == list(range(1, len(acts) + 1))
        and all(a["remaining"] == cfg["operation_cap"] - a["seq"] for a in acts),
        folder,
    )
    need(Counter(a["request"].get("op") for a in acts) == res["ops"], folder)
    need(
        sum(a["closed"] for a in acts) == int(res["submitted"]) and m["submitted"] == res["submitted"],
        folder,
    )
    need(
        sha256((folder / "rules.md").read_text("utf8").encode()).hexdigest() == cfg["input_sha256"], folder
    )
    score = res["score"] or {}
    passed = bool(res["submitted"] and score.get("passed"))
    need(
        m["scoring_policy"] == SCORING_POLICY and passed == m["automatic_pass"] == m["strict_pass"], folder
    )
    decision = "pass" if passed else ("failed" if res["submitted"] else "unsubmitted")
    replies = [e for e in events if e["kind"] == "api_response"]
    if agent in IDENTITIES:
        need(replies and all(e["model"] == IDENTITIES[agent] for e in replies), folder)
    reason = ""
    if not res["submitted"]:
        reason = replies[-1]["finish_reason"]
        need(reason == "length", folder)
    usage = res["usage"]
    total = usage["totalTokens"]
    inp = usage["inputTokens"]
    out = total - inp
    if agent == "gemini":
        # Provider completion_tokens can omit reasoning; never add it to total_tokens.
        raw = [e["provider_usage"] for e in replies]
        need(
            sum(x["total_tokens"] for x in raw) == total and sum(x["prompt_tokens"] for x in raw) == inp,
            folder,
        )
    else:
        need(out == usage["outputTokens"], folder)
    tests = [
        a["host"]["cold"]["passed"]
        for a in acts
        if a["request"].get("op") == "test" and "cold" in a.get("host", {})
    ]
    row = dict(
        task=task,
        name=meta["name"],
        role=meta["role"],
        family=meta["family"],
        level=meta["difficulty"],
        agent=agent,
        model=cfg["model"],
        client=cfg["agent"],
        decision=decision,
        stop=reason,
        actions=len(acts),
        cap=cfg["operation_cap"],
        invalid=res["invalid"],
        seconds=res["wall_seconds"],
        input_tokens=inp,
        cached_tokens=usage.get("cachedInputTokens", 0),
        output_tokens=out,
        reasoning_tokens=usage.get("reasoningOutputTokens", 0),
        total_tokens=total,
        first_placement=m.get("first_complete"),
        first_test=tests[0] if tests else None,
        tests=len(tests),
        selected=m.get("optimal_install"),
        hits=m.get("forecast_hits"),
        items=m.get("forecast_items"),
        good=score.get("correct"),
        wrong=score.get("wrong"),
        cost=score.get("cost"),
        changes=score.get("changed_cells"),
        trace=folder.relative_to(ROOT).as_posix() + "/trace.txt",
    )
    return row, cfg


def collect():
    validate_catalog()
    tasks = select()
    ids = [r["id"] for r in tasks]
    need(len(set(ids)) == len(tasks) == 50, "task list")
    need(Counter(t["role"] for t in tasks) == {"calibration": 3, "main": 47}, "task roles")
    if MANIFEST.exists():
        expected = {session_dir(a, t) / "actions.jsonl" for a in AGENTS for t in ids}
        need(set(E.rglob("actions.jsonl")) == expected, "Unexpected session in package")
        need(len(read(ROOT / "evaluation/catalog.json")) == len(tasks), "Unexpected task in package")
    rows = []
    comparison = []
    threads = set()
    for meta in tasks:
        task = meta["id"]
        pair = dict(task=task, name=meta["name"], family=meta["family"], level=meta["difficulty"])
        inputs = []
        public = ROOT / "inputs" / task
        first = json.loads(
            (session_dir("gemini", task) / "actions.jsonl").read_text("utf8").splitlines()[0]
        )
        if MANIFEST.exists():
            need(first["request"]["op"] == "observe", task)
            need(sha256((public / "initial.png").read_bytes()).hexdigest() == first["image_sha256"], task)
            for src, dest in [("rules.md", "task.md"), ("tool.json", "tool.json")]:
                need(
                    (session_dir("gemini", task) / src).read_text("utf8")
                    == (public / dest).read_text("utf8"),
                    task,
                )
        for agent in AGENTS:
            row, cfg = account(meta, agent, session_dir(agent, task))
            need(cfg["thread_id"] not in threads, task)
            threads.add(cfg["thread_id"])
            rows.append(row)
            inputs.append(cfg)
            pair[agent] = row["decision"]
        for k in ["level_sha256", "operation_cap", "action_limit"]:
            need(len({cfg[k] for cfg in inputs}) == 1, (task, k))
        for k in ["input_sha256", "rules_sha256", "tool_sha256"]:
            pair["same_" + k.split("_")[0]] = len({cfg[k] for cfg in inputs}) == 1
        pair["identical_public"] = all(pair["same_" + k] for k in ("input", "rules", "tool"))
        comparison.append(pair)
    return rows, comparison


def stats(group):
    counts = Counter(x["decision"] for x in group)
    return dict(
        total=len(group),
        passed=counts["pass"],
        failed=counts["failed"],
        unsubmitted=counts["unsubmitted"],
        actions=sum(x["actions"] for x in group),
        invalid=sum(x["invalid"] for x in group),
        median_actions=statistics.median(x["actions"] for x in group),
        median_seconds=round(statistics.median(x["seconds"] for x in group), 3),
        tokens=sum(x["total_tokens"] for x in group),
    )


def outputs(rows, comparison):
    same = {r["task"] for r in comparison if r["identical_public"]}
    summary = {}
    for a in AGENTS:
        subset = [r for r in rows if r["agent"] == a]
        summary[a] = {"all": stats(subset), "same_public": stats([r for r in subset if r["task"] in same])}
        for k in ["role", "family", "level"]:
            summary[a][k] = {
                v: stats([x for x in subset if x[k] == v]) for v in sorted({r[k] for r in subset})
            }
        print(a, summary[a]["all"], flush=True)
    return {
        "sessions.csv": csv_bytes(rows),
        "comparison.csv": csv_bytes(comparison),
        "summary.json": (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode(),
    }


def replay(row):
    folder = session_dir(row["agent"], row["task"])
    cfg = read(folder / "config.json")
    suite = cfg["suite_version"]
    if suite in HISTORICAL_SUITES:
        count = verify_archived(row["task"], folder, suite)
    else:
        need(suite == "factoryreason-50-v1.2", suite)
        # The renderer resolves the original font by basename relative to the working directory.
        count = int(
            subprocess.check_output(
                [
                    sys.executable,
                    "-B",
                    "-X",
                    "utf8",
                    str(ROOT / "text_session.py"),
                    row["task"],
                    str(folder),
                ],
                cwd=FONTS,
            )
        )
    need(count == row["actions"], folder)
    return count


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--replay", action="store_true", help="Replay action receipts, image hashes and scores")
    p.add_argument("--task", choices=[m["id"] for m in select()])
    p.add_argument("--agent", choices=AGENTS)
    p.add_argument("--suite", action="store_true", help="Run task references and negative controls")
    p.add_argument(
        "--write-index",
        dest="export",
        action="store_true",
        help="Regenerate three formal indexes in a source checkout",
    )
    a = p.parse_args()
    if sys.flags.optimize:
        raise SystemExit("Please run without -O")
    if a.export and MANIFEST.exists():
        p.error("Keep the submitted records read-only")
    if not a.export:
        checksum()
    rows, comparison = collect()
    for name, data in outputs(rows, comparison).items():
        if a.export:
            (E / name).write_bytes(data)
        else:
            need((E / name).read_bytes() == data, name)
    if a.suite:
        res = json.loads(
            subprocess.check_output(
                [sys.executable, "-B", "-X", "utf8", "evaluation/verify_suite.py", "--json"], cwd=ROOT
            )
        )
        need(
            res == read(ROOT / "evaluation/automatic-offline-results.json") and res["verified"] == 50,
            "suite",
        )
        print("References and controls OK: 50/50", flush=True)
    if a.replay or a.task or a.agent:
        chosen = [
            r
            for r in rows
            if (not a.task or a.task == r["task"]) and (not a.agent or a.agent == r["agent"])
        ]
        with ThreadPoolExecutor(max_workers=4) as pool:
            steps = sum(pool.map(replay, chosen))
        print("Replay OK:", len(chosen), "sessions,", steps, "actions")


if __name__ == "__main__":
    main()
