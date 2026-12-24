"""Check original evidence, automatic grades and both public indexes without model calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.archive_replay import verify_archived
from evaluation.summarize_automatic import BASE, SOURCES, SCORING_POLICY, generate, index, read


def require(ok, item):
    if not ok:
        raise ValueError(f"Inconsistent evidence: {item}")


def matches(data, digest, legacy=False):
    if hashlib.sha256(data).hexdigest() == digest:
        return True
    # Some old Windows manifests were created before Git normalized text to LF.
    return (legacy and b"\r" not in data and b"\n" in data
            and hashlib.sha256(data.replace(b"\n", b"\r\n")).hexdigest() == digest)


def verify_files(root):
    remaining = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    files = {}
    legacy = root.name == "deepseek-1214-original"
    for line in (root / "checksums.txt").read_text("utf-8-sig").splitlines():
        digest, path = line.split("  ", 1)
        require(path in remaining, root / path)
        remaining.remove(path)
        require(matches((root / path).read_bytes(), digest, legacy), root / path)
        files[path] = digest
    require(remaining == {"checksums.txt"}, (root, remaining))
    return set(files) | remaining


def check_batch(name, threads):
    target = BASE / name
    source = BASE / SOURCES[name]
    files = verify_files(source)
    verify_files(target)
    origin = read(target / "regrade-origin.json")
    require(origin["source_name"] == source.name and origin["scoring_policy"] == SCORING_POLICY, name)
    recorded = origin["original_file_sha256"]
    raw = origin["raw_evidence_sha256"]
    require(files == set(recorded), source)
    expected_raw = {p for p in files if len(Path(p).parts) == 3 and Path(p).parent.name.isdigit()
                    and Path(p).name not in {"metrics.json", "trace.txt", "independent-audit.json"}}
    require(set(raw) == expected_raw, (name, set(raw) ^ expected_raw))
    for path, digest in recorded.items():
        data = (source / path).read_bytes()
        require(matches(data, digest, source.name == "deepseek-1214-original"), source / path)
        if path in raw or path in {"plan.json", "ATTEMPTS.md"}:
            require(raw.get(path, digest) == digest and data == (target / path).read_bytes(), target / path)

    plan = read(source / "plan.json")
    old = index(read(source / "summary.json"), plan["tasks"], source.name)
    cards = index(read(target / "summary.json"), plan["tasks"], name)
    delta = read(target / "policy-delta.json")
    audit = read(target / "audit.json")
    require(audit["tasks_verified"] == audit["distinct_threads"] == len(cards)
            and audit["scoring_policy"] == SCORING_POLICY
            and audit["total_actions"] == sum(c["actions"] for c in cards.values()), name)
    changes = []
    jobs = []
    for task, c in cards.items():
        require(old[task]["path"] == c["path"], task)
        folder = source / c["path"]
        cfg = read(folder / "config.json")
        result = read(folder / "result.json")
        metrics = read(target / c["path"] / "metrics.json")
        require(cfg["task_id"] == result["task_id"] == task and cfg["suite_version"] == plan["suite"]
                and cfg["agent"] == plan["cli"] and cfg["model"] == plan["model"]
                and cfg["reasoning"] == plan["effort"] and cfg["isolation_verified"], folder)
        require(cfg["thread_id"] and cfg["thread_id"] not in threads, folder)
        threads.add(cfg["thread_id"])
        require(result["replay_ok"] and result["submitted"] == c["submitted"]
                and (result["score"] or {}).get("passed", False) == c["machine_pass"]
                and c["automatic_pass"] == metrics["automatic_pass"] == metrics["strict_pass"]
                and c["config_sha256"] == metrics.get("config_sha256")
                and c["total"] == result["usage"]["totalTokens"]
                and c["actions"] == c["verified"] == result["verified_frames"]
                and (target / c["path"] / "trace.txt").is_file(), folder)
        if old[task]["decision"] != c["decision"]:
            changes.append(dict(task=task, before=old[task]["decision"], after=c["decision"]))
        jobs.append((task, folder, plan["suite"], c["actions"]))
    require(changes == delta["changed"] and len(raw) == delta["raw_files_verified"], name)
    return jobs


def replay(job):
    task, folder, suite, count = job
    require(verify_archived(task, folder, suite) == count, folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="Replay every original action and frame")
    parser.add_argument("--write-index", action="store_true", help="Regenerate all four shared outputs")
    args = parser.parse_args()
    threads = set()
    jobs = [job for name in SOURCES for job in check_batch(name, threads)]
    if args.replay:
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(replay, jobs))
    summary = generate(check=not args.write_index)
    print(f"Verified {len(jobs)} sessions, {sum(j[-1] for j in jobs)} actions, replay={args.replay}")
    print(summary["common"])


if __name__ == "__main__":
    main()
