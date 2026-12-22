"""Check the published Astra batches and their joint index without contacting a model."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.suite import BY_ID, NAMES, read

BASE = ROOT / "results"
BATCHES = ("astra-v1", "astra-xsq", "astra-bzz")


def check_batch(name, replay):
    root = BASE / name
    files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    for line in (root / "checksums.txt").read_text("utf8").splitlines():
        digest, path = line.split("  ", 1)
        files.remove(path)
        assert hashlib.sha256((root / path).read_bytes()).hexdigest() == digest, path
    assert files == {"checksums.txt"}, files
    plan = read(root / "plan.json")
    cards = read(root / "summary.json")
    assert len(cards) == len(plan["tasks"])
    assert {c["task"]: c["role"] for c in cards} == plan["tasks"]
    for c in cards:
        task = c["task"]
        folder = root / c["path"]
        cfg = read(folder / "config.json")
        result = read(folder / "result.json")
        assert cfg["task_id"] == result["task_id"] == task
        assert cfg["suite_version"] == plan["suite"] and cfg["agent"] == plan["cli"]
        assert cfg["model"] == plan["model"] and cfg["reasoning"] == plan["effort"]
        assert cfg["isolation_verified"] and result["replay_ok"] and result["submitted"]
        assert c["machine_pass"] == result["score"]["passed"]
        assert c["total"] == result["usage"]["totalTokens"]
        assert c["actions"] == c["verified"] == result["verified_frames"]
        assert (folder / "trace.txt").is_file()
        if task.startswith("SF-"):
            assert all(c[k] == BY_ID[task][k] for k in ("role", "family", "name"))
            assert c["level"] == BY_ID[task]["difficulty"]
            verdict = read(folder / "metrics.json")["strict_pass"]
            assert c["decision"] == {True:"pass", False:"failed", None:"pending"}[verdict]
        if replay:
            count = subprocess.check_output([sys.executable, "-B", "-X", "utf8",
                                             "text_session.py", task, str(folder)], cwd=ROOT)
            assert int(count) == c["actions"]
        yield dict(batch=name, suite=plan["suite"], **c, trace=f"{name}/{c['path']}/trace.txt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--write-index", action="store_true")
    args = parser.parse_args()
    rows = sorted((row for batch in BATCHES for row in check_batch(batch, args.replay)),
                  key=lambda row: row["task"])
    expected = set(NAMES) | {"shift-dispatch-v3","shift-dispatch-v4-rebook"}
    assert {r["task"] for r in rows} == expected and len(rows) == len(expected)
    assert len({read(BASE / r["batch"] / r["path"] / "config.json")["thread_id"] for r in rows}) == len(rows)
    buf = io.StringIO(newline="")
    cols = ["task","name","role","family","level","decision","machine_pass","trace","batch","suite"]
    cols += [k for k in dict.fromkeys(k for r in rows for k in r) if k not in cols]
    writer = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k:json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v for k,v in row.items()})
    index = BASE / "combined.csv"
    data = buf.getvalue().encode("utf-8-sig")
    if args.write_index:
        index.write_bytes(data)
    assert index.read_bytes() == data, "Stale combined.csv"
    print("Sessions:", len(rows), "steps:", sum(r["verified"] for r in rows))
    for role in ("main","calibration","diagnostic","candidate"):
        group = [r for r in rows if r["role"] == role]
        print(role, sum(r["machine_pass"] for r in group), "/", len(group),
              dict(Counter(r["decision"] for r in group)))


if __name__ == "__main__":
    main()
