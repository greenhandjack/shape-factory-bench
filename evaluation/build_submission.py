"""Build the compact, single-file course submission ZIP without changing source data."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile
import subprocess
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "2_作业三.zip"
PREFIX = "2_作业三"
LIMIT = 20 * 1024 * 1024

sys.path.insert(0, str(ROOT))
from evaluation.archive_replay import SNAPSHOTS
from evaluation.suite import NAMES, read, select
from evaluation.verify_formal import AGENTS, collect, outputs, session_dir, need

RUNTIME = set(
    """engine.py session.py render.py task_catalog.py text_session.py text_dispatch.py mcode_factory_mcp.py
qoder_pilot.py replay_view.py judge.py level.json agent_rules.md
advanced/levels.json advanced/rules.md advanced/feedback.md basics/rules.md tasks/catalog.json
upgrades/maps.py upgrades/overflow.py upgrades/floorplan.py upgrades/task.md upgrades/overflow-task.md
repairs/shift-change/task.md repairs/shift-change/level.json repairs/shift-change/save.json
evaluation/suite.py evaluation/scorecard.py evaluation/independent_dispatch.py
evaluation/protocol-v1.md evaluation/archive_replay.py evaluation/v4-rebook-tool.json
candidate_v4/v4-rebook-order.md candidate_v4/v4-rebook.json""".split()
)
RUNTIME.update(
    "candidate_v4/" + n + ".py"
    for n in (
        "display",
        "fleet",
        "fleet_display",
        "fleet_score",
        "game",
        "incident",
        "lanes",
        "pilot",
        "continuity/__init__",
        "continuity/rebook",
        "continuity/rebook_panel",
        "continuity/rebook_score",
        "continuity/solver",
        "continuity/panel",
        "continuity/shift",
    )
)
CHECKS = set(
    """candidate_v4/fleet_audit.py candidate_v4/continuity/audit.py candidate_v4/continuity/rebook_audit.py reference_results.json references/fast.json references/standard.json
repairs/shift-change/checks.json repairs/shift-change/verify.py upgrades/validation.json upgrades/overflow-validation.json
evaluation/verify_suite.py evaluation/verify_formal.py evaluation/cases.py evaluation/verify_pr1.py evaluation/check_sf042.py evaluation/check_sf048.py
evaluation/automatic-offline-results.json evaluation/replay-snapshots/DejaVuSans.ttf evaluation/replay-snapshots/LICENSE_DEJAVU
text_codex.py text_deepseek.py text_gemini.py text_mcp.py""".split()
)

EVIDENCE = (
    "actions.jsonl",
    "events.jsonl",
    "metrics.json",
    "result.json",
    "tool.json",
    "rules.md",
    "config.json",
    "trace.txt",
)
DISPATCH = ("fleet.json", "shipments.json", "notices.json", "independent-audit.json", "fixture.json")
REPORT = (
    "main.tex",
    "README.md",
    "generate.py",
    "figures/SF-049.png",
    "figures/appendix.tex",
    "figures/cdf.tex",
    "figures/coverage.tex",
    "figures/efficiency.tex",
    "figures/family.tex",
    "figures/matrix.tex",
    "figures/operations.tex",
    "figures/process.tex",
    "figures/profiles.tex",
    "figures/usage.tex",
)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def render_first_frame(task):
    # One clean interpreter per task. Match the renderer, rules, tool and observation
    # used by the recorded v1.2 client before exposing the image as an input.
    from text_session import game_for, public_input

    game = game_for(task)
    session = session_dir("gemini", task)
    with (session / "actions.jsonl").open(encoding="utf8") as f:
        first = json.loads(f.readline())
    need(first["request"]["op"] == "observe", task)
    _, image = game.act(first["request"])
    need(digest(image) == first["image_sha256"], task)
    need(
        game.tool == read(session / "tool.json")
        and public_input(game) == (session / "rules.md").read_text("utf8"),
        task,
    )
    sys.stdout.buffer.write(image)


def initial_image(task):
    return subprocess.check_output(
        [sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--render", task],
        cwd=ROOT / "evaluation/replay-snapshots",
    )


def source_only(entries, checks):
    """Retain the exact files needed for replay. The original archives also contained pilot runs."""
    pins = {}
    required = (
        RUNTIME
        | {"evaluation/catalog.json", "basic_levels.json", "task_ids.json"}
        | {f for f in checks if f.endswith(("/check.json", "/level.json", "/task.md"))}
    )
    for name in ("astra-20261220-21.zip", "astra-20261222.zip", "formal-50-v1.1.zip"):
        src = ROOT / "evaluation/replay-snapshots" / name
        need(digest(src) == SNAPSHOTS[name], name)
        buf = io.BytesIO()
        with zipfile.ZipFile(src) as z, zipfile.ZipFile(buf, "w") as out:
            for rel in sorted(set(z.namelist()) & required):
                out.writestr(
                    zipfile.ZipInfo(rel, (2026, 12, 25, 0, 0, 0)),
                    z.read(rel),
                    compress_type=zipfile.ZIP_DEFLATED,
                )
        entries["evaluation/replay-snapshots/" + name] = buf.getvalue()
        pins[name] = digest(buf.getvalue())
    # The frozen renderer verifies the hash of archive_replay.py itself. Keep it
    # byte-identical and register hashes of the reduced archives in the package.
    entries["evaluation/__init__.py"] = (
        '"""SHA-256 pins for the source-only replay archives in this distribution."""\n'
        "from .archive_replay import SNAPSHOTS\nSNAPSHOTS.update(" + json.dumps(pins, indent=4) + ")\n"
    ).encode()


def reference_file(task):
    key = NAMES.get(task)
    if key is None:
        return (session_dir("astra", task) / "actions.jsonl").relative_to(ROOT).as_posix()
    if task in ("SF-001", "SF-003", "SF-006"):
        return "basics/validation/" + key + "/check.json"
    if task == "SF-007":
        return "reference_results.json"
    if task in ("SF-008", "SF-009"):
        return "advanced/validation/" + key + "/check.json"
    if task == "SF-010":
        return "repairs/shift-change/checks.json"
    if task in ("SF-011", "SF-012"):
        return "upgrades/validation.json"
    if task == "SF-013":
        return "upgrades/overflow-validation.json"
    return "tasks/" + key + "/validation.json"


def collect_entries():
    """Build by explicit filename. A new history folder, run or TeX output cannot enter implicitly."""
    rows, comparison = collect()
    tasks = [dict(t) for t in select()]
    ids = [t["id"] for t in tasks]
    entries = {}
    checks = set(CHECKS)
    for name, payload in outputs(rows, comparison).items():
        index = ROOT / "results" / name
        need(index.read_bytes() == payload, "Stale formal index " + name)
        entries["results/" + name] = index
    for item in tasks:
        t = item["id"]
        for agent in AGENTS:
            folder = session_dir(agent, t)
            for filename in EVIDENCE + (("blueprint.json",) if t in NAMES else DISPATCH):
                path = folder / filename
                entries[path.relative_to(ROOT).as_posix()] = path
        if item.get("reference"):
            item["reference"] = session_dir("astra", t).relative_to(ROOT).as_posix()
        item["preview"] = f"inputs/{t}/initial.png"
        entries[f"inputs/{t}/task.md"] = session_dir("gemini", t) / "rules.md"
        entries[f"inputs/{t}/tool.json"] = session_dir("gemini", t) / "tool.json"
        if t in ("SF-008", "SF-009"):
            checks.update(f"advanced/{NAMES[t]}-{mode}.json" for mode in ("fast", "standard"))
        if item["prompt"].startswith("tasks/"):
            checks.update(f"tasks/{NAMES[t]}/{f}" for f in ("level.json", "task.md"))
        checks.add(reference_file(t))
    for file in sorted(RUNTIME | checks):
        entries[file] = ROOT / file
    entries["evaluation/catalog.json"] = encoded(tasks)
    entries["task_ids.json"] = encoded({k: v for k, v in NAMES.items() if k in ids})
    entries["basic_levels.json"] = encoded(
        {k: v for k, v in read(ROOT / "basic_levels.json").items() if k in ("B01", "B03", "B06")}
    )
    with ThreadPoolExecutor(max_workers=4) as pool:
        for task, image in zip(ids, pool.map(initial_image, ids)):
            entries[f"inputs/{task}/initial.png"] = image
    index = io.StringIO(newline="")
    writer = csv.writer(index, lineterminator="\n")
    writer.writerow(
        ["id", "name", "role", "family", "level", "focus", "public_input", "tool", "preview", "reference"]
    )
    for item in tasks:
        t = item["id"]
        row = [item[k] for k in ("id", "name", "role", "family", "difficulty", "focus")]
        paths = [f"inputs/{t}/task.md", f"inputs/{t}/tool.json", item["preview"], reference_file(t)]
        need(all(n in entries for n in paths + [item["prompt"]]), t)
        writer.writerow(row + paths)
    entries["tasks.csv"] = index.getvalue().encode("utf-8-sig")
    source_only(entries, checks)
    for filename in REPORT:
        name = "report/latex/" + filename
        entries[name] = ROOT / name
    for name in ("report/TEAM_CONTRIBUTIONS.txt", "requirements.txt"):
        entries[name] = ROOT / name
    entries["2_作业三.pdf"] = ROOT / "report/FactoryReason.pdf"
    entries["README.md"] = ROOT / "evaluation/submission/README.md"
    entries["results/README.md"] = ROOT / "evaluation/submission/RESULTS_README.md"
    entries["evaluation/replay-snapshots/README.md"] = ROOT / "evaluation/submission/REPLAY_README.md"
    for rel, path in entries.items():
        need(not Path(rel).is_absolute() and ".." not in Path(rel).parts and "\\" not in rel, rel)
        if isinstance(path, Path):
            need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT), path)
    need(sum(k.endswith("/actions.jsonl") for k in entries) == 150, "session count")
    return entries


def digest(path: Path | bytes) -> str:
    if isinstance(path, bytes):
        return hashlib.sha256(path).hexdigest()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_zip(entries: dict[str, Path | bytes], output: Path) -> None:
    manifest = "".join(f"{digest(path)}  {name}\n" for name, path in sorted(entries.items())).encode(
        "utf-8"
    )
    entries = dict(entries)
    entries["SUBMISSION-MANIFEST.sha256"] = manifest
    temporary = output.with_name(output.name + ".tmp")
    if temporary.exists():
        temporary.unlink()
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, path in sorted(entries.items()):
                info = zipfile.ZipInfo(f"{PREFIX}/{name}", date_time=(2026, 12, 27, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                data = path if isinstance(path, bytes) else path.read_bytes()
                archive.writestr(info, data)
        if temporary.stat().st_size > LIMIT:
            raise ValueError(f"ZIP is too large: {temporary.stat().st_size} > {LIMIT} bytes")
        temporary.replace(output)
    finally:
        if temporary.exists():
            temporary.unlink()


def validate_zip(output: Path) -> tuple[int, int]:
    with zipfile.ZipFile(output) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Corrupt ZIP member: {bad}")
        names = archive.namelist()
        if len(names) != len(set(names)) or any(not name.startswith(PREFIX + "/") for name in names):
            raise ValueError("ZIP contains duplicate or unsafe member names")
        manifest_name = f"{PREFIX}/SUBMISSION-MANIFEST.sha256"
        lines = archive.read(manifest_name).decode("utf-8").splitlines()
        recorded = {line[66:]: line[:64] for line in lines}
        actual_names = {name[len(PREFIX) + 1 :] for name in names if name != manifest_name}
        if set(recorded) != actual_names:
            raise ValueError("Manifest file list differs from ZIP contents")
        for name, expected in recorded.items():
            if hashlib.sha256(archive.read(f"{PREFIX}/{name}")).hexdigest() != expected:
                raise ValueError(f"Manifest hash mismatch: {name}")
        return len(names), sum(info.file_size for info in archive.infolist())


def main() -> int:
    if sys.flags.optimize:
        raise SystemExit("Run without -O")
    if len(sys.argv) == 3 and sys.argv[1] == "--render":
        render_first_frame(sys.argv[2])
        return 0
    if len(sys.argv) != 1:
        raise SystemExit("Usage: python evaluation/build_submission.py")
    entries = collect_entries()
    with TemporaryDirectory(dir=ROOT) as tmp:
        candidate = Path(tmp) / OUTPUT.name
        write_zip(entries, candidate)
        members, uncompressed = validate_zip(candidate)
        candidate.replace(OUTPUT)
    print(
        f"Built {OUTPUT.name}: {OUTPUT.stat().st_size:,} bytes, {members} files, "
        f"{uncompressed:,} uncompressed bytes"
    )
    print("Formal sessions: 150 (Astra 50, DeepSeek 50, Gemini 50)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
