"""Build the compact, single-file course submission ZIP without changing source data."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "2_作业三.zip"
PREFIX = "2_作业三"
LIMIT = 20 * 1024 * 1024
IGNORED_PARTS = {"__pycache__"}
IGNORED_SUFFIXES = {".pyc", ".pyo", ".aux", ".log", ".out", ".toc", ".fls", ".fdb_latexmk", ".xdv"}

FORMAL_BATCHES = (
    "astra-v1-auto",
    "astra-xsq-auto",
    "astra-bzz-auto",
    "deepseek-1214-auto",
    "gemini-4-argon",
)
ASSET_DIRS = (
    "tasks",
    "basics",
    "advanced",
    "repairs",
    "upgrades",
    "dispatch",
    "candidate_v4",
    "references",
    "report",
)
ROOT_EXCLUDE = {
    ".gitattributes",
    ".gitignore",
    "DELIVERY.md",
    "GEMINI_DELIVERY.md",
    "HISTORY.md",
    "README.md",
    "RELEASE-MANIFEST.sha256",
    "SUBMISSION_CHECKLIST.md",
    "test_evaluation.py",
    "test_auto_scoring.py",
    "test_published_results.py",
    "test_regressions.py",
}
ROOT_SUFFIXES = {".py", ".json", ".md", ".txt", ".cmd", ".mjs", ".html", ".png"}


def allowed(path: Path) -> bool:
    return (not (IGNORED_PARTS & set(path.parts)) and path.suffix not in IGNORED_SUFFIXES
            and not path.name.endswith(".synctex.gz"))


def add_tree(entries: dict[str, Path], relative: str, *, exclude: tuple[str, ...] = ()) -> None:
    base = ROOT / relative
    if not base.is_dir():
        raise FileNotFoundError(base)
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(base)
        if not allowed(rel) or any(rel.parts[:len(part.split("/"))] == tuple(part.split("/")) for part in exclude):
            continue
        entries[f"{relative}/{rel.as_posix()}"] = path


def formal_sessions(catalog: list[dict]) -> dict[str, dict[str, Path]]:
    sessions = {name: {} for name in FORMAL_BATCHES}
    for batch in FORMAL_BATCHES:
        summary = json.loads((ROOT / "results" / batch / "summary.json").read_text("utf-8"))
        for row in summary:
            if row["task"] in {item["id"] for item in catalog}:
                sessions[batch][row["task"]] = ROOT / "results" / batch / row["path"]
    return sessions


def formal_index(formal_ids: set[str]) -> bytes:
    """Keep only formal sessions whose raw evidence is present in the compact ZIP."""
    source = ROOT / "results/combined.csv"
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        rows = [row for row in reader
                if row["in_formal_suite"] == "True" and row["task"] in formal_ids
                and row["batch"] in FORMAL_BATCHES[:-1]]
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=reader.fieldnames, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def collect_entries() -> tuple[dict[str, Path | bytes], dict[str, dict[str, Path]]]:
    catalog = json.loads((ROOT / "evaluation/catalog.json").read_text("utf-8"))
    formal = [row for row in catalog if row["role"] in {"calibration", "main"}]
    formal_ids = {row["id"] for row in formal}
    if len(formal) != len(formal_ids) or len(formal_ids) != 50:
        raise ValueError("The active catalog must contain exactly 50 unique formal tasks")

    sessions = formal_sessions(formal)
    astra = {task: path for batch in FORMAL_BATCHES[:3] for task, path in sessions[batch].items()}
    deepseek = sessions["deepseek-1214-auto"]
    gemini = sessions["gemini-4-argon"]
    if set(astra) != formal_ids or set(deepseek) != formal_ids or set(gemini) != formal_ids:
        raise ValueError("Each configuration must have exactly one session for every formal task")
    required = {"config.json", "result.json", "metrics.json", "trace.txt", "actions.jsonl", "events.jsonl"}
    for label, mapping in (("Astra", astra), ("DeepSeek", deepseek), ("Gemini", gemini)):
        missing = sorted(task for task, folder in mapping.items()
                         if not required.issubset({path.name for path in folder.iterdir() if path.is_file()}))
        if missing:
            raise ValueError(f"{label} sessions missing required evidence: {missing}")

    entries: dict[str, Path | bytes] = {}
    for path in sorted(ROOT.iterdir()):
        if (path.is_file() and path.name not in ROOT_EXCLUDE and path.suffix in ROOT_SUFFIXES
                and allowed(Path(path.name))):
            entries[path.name] = path

    for relative in ASSET_DIRS:
        exclude = {"basics": ("runs",), "report": ("final",)}.get(relative, ())
        add_tree(entries, relative, exclude=exclude)

    add_tree(entries, "evaluation", exclude=("submission", "replay-snapshots"))
    entries["results/combined.csv"] = formal_index(formal_ids)
    for name in ("automatic-comparison.csv", "automatic-summary.json"):
        entries[f"results/{name}"] = ROOT / "results" / name
    for batch in FORMAL_BATCHES:
        add_tree(entries, f"results/{batch}")
    for row in formal:
        if row.get("reference"):
            add_tree(entries, row["reference"].rstrip("/"))

    entries["README.md"] = ROOT / "evaluation/submission/README.md"
    entries["DEVELOPMENT_LOG.md"] = ROOT / "README.md"
    entries["results/README.md"] = ROOT / "evaluation/submission/RESULTS_README.md"
    entries["evaluation/replay-snapshots/README.md"] = ROOT / "evaluation/submission/REPLAY_README.md"
    entries["2_作业三.pdf"] = ROOT / "report/FactoryReason.pdf"
    entries["evaluation/submission/README.md"] = ROOT / "evaluation/submission/README.md"
    entries["evaluation/submission/RESULTS_README.md"] = ROOT / "evaluation/submission/RESULTS_README.md"
    entries["evaluation/submission/REPLAY_README.md"] = ROOT / "evaluation/submission/REPLAY_README.md"
    return entries, sessions


def digest(path: Path | bytes) -> str:
    if isinstance(path, bytes):
        return hashlib.sha256(path).hexdigest()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_zip(entries: dict[str, Path | bytes], output: Path) -> None:
    manifest = "".join(f"{digest(path)}  {name}\n" for name, path in sorted(entries.items())).encode("utf-8")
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
        actual_names = {name[len(PREFIX) + 1:] for name in names if name != manifest_name}
        if set(recorded) != actual_names:
            raise ValueError("Manifest file list differs from ZIP contents")
        for name, expected in recorded.items():
            if hashlib.sha256(archive.read(f"{PREFIX}/{name}")).hexdigest() != expected:
                raise ValueError(f"Manifest hash mismatch: {name}")
        return len(names), sum(info.file_size for info in archive.infolist())


def main() -> int:
    entries, _ = collect_entries()
    write_zip(entries, OUTPUT)
    members, uncompressed = validate_zip(OUTPUT)
    print(f"Built {OUTPUT.name}: {OUTPUT.stat().st_size:,} bytes, {members} files, "
          f"{uncompressed:,} uncompressed bytes")
    print("Formal sessions: 150 (Astra 50, DeepSeek 50, Gemini 50)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
