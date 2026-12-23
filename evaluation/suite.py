"""Public evaluation catalog. Loading the menu must not bind the simulator to a level."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


CATALOG = read(ROOT / "evaluation/catalog.json")
NAMES = read(ROOT / "task_ids.json")
BY_ID = {row["id"]: row for row in CATALOG}
FAMILIES = {"basic": "基础", "construction": "构建", "repair": "维修", "retrofit": "技改", "dispatch": "调度"}
ACTIVE = ("calibration", "main")
INDEPENDENT = {r["id"] for r in CATALOG if r.get("backend") == "dispatch"}


def select(role="active", *, family=None, difficulty=None, source_pr=None):
    roles = ACTIVE if role == "active" else (role,)
    return [r for r in CATALOG if (role == "all" or r["role"] in roles)
            and (family is None or r["family"] == family)
            and (difficulty is None or r["difficulty"] == difficulty)
            and (source_pr is None or r.get("source_pr") == source_pr)]


def validate_catalog():
    if len(BY_ID) != len(CATALOG) or len(set(NAMES.values())) != len(NAMES):
        raise ValueError("Duplicate task ID or lesson")
    if {k for k in BY_ID if k.startswith("SF-")} != set(NAMES):
        raise ValueError("SF catalog and task_ids.json disagree")
    keys = set()
    for task in set(NAMES) | INDEPENDENT:
        row = BY_ID[task]
        key = row["key"]
        if not re.fullmatch(r"[1-9]|[A-Z][0-9]*", key) or key in keys:
            raise ValueError(f"Invalid or duplicate menu key: {key}")
        keys.add(key)
        for field in ("prompt", "preview"):
            if not (ROOT / row[field]).is_file():
                raise ValueError(f"{task}: missing {row[field]}")
