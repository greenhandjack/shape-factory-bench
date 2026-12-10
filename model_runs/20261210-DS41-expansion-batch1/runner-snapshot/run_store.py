"""Private, task-bound evidence storage shared by the MCP and Pi adapters."""
import base64
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform

from task_catalog import ROOT, TASKS, ORIGINAL, REPAIRS, CURATED, lesson_name, task_id


def digest(path):
    # Git checkouts and ZIP extractions can use different line endings.
    return hashlib.sha256(path.read_text("utf8").replace("\r\n", "\n").encode("utf8")).hexdigest()


def source_files():
    files = ["engine.py", "session.py", "render.py", "judge.py", "task_catalog.py",
             "task_ids.json", "level.json", "basic_levels.json", "agent_rules.md",
             "basics/rules.md", "advanced/levels.json", "advanced/rules.md", "advanced/feedback.md"]
    for folder in REPAIRS.values():
        files.extend((folder/name).relative_to(ROOT).as_posix()
                     for name in ("level.json", "save.json", "task.md"))
    files.append("tasks/catalog.json")
    for folder in CURATED.values():
        files.extend((folder/name).relative_to(ROOT).as_posix()
                     for name in ("level.json", "task.md", "validation.json"))
    return sorted(files)


class RunStore:
    """Hold one OS lock; never overwrite a frame or silently change run context.

    Existing unbound logs remain readable by benchmark.py audit, but cannot be
    resumed here. Their original task and runtime cannot safely be inferred.
    """
    def __init__(self, folder, lesson):
        self.folder = Path(folder).resolve()
        self.lesson = lesson_name(lesson) or ORIGINAL
        if self.lesson not in TASKS:
            raise ValueError("Unknown task: " + str(lesson))
        self.lock = None

    def __enter__(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        self.lock = (self.folder/".controller.lock").open("a+b")
        try:
            if os.name == "nt":
                import msvcrt
                if self.lock.seek(0, 2) == 0:
                    self.lock.write(b"\0"); self.lock.flush()
                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.lock.close(); self.lock = None
            raise ValueError("Run directory is already controlled by another process") from exc
        try:
            self._load()
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, *exc):
        if self.lock:
            if os.name == "nt":
                import msvcrt
                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_UNLCK, 1)
            self.lock.close(); self.lock = None

    def _load(self):
        from engine import LESSON
        from session import Session
        from PIL import __version__ as pillow_version
        from render import font
        if (LESSON or ORIGINAL) != self.lesson:
            raise ValueError("Start a separate process for each task")
        expected = dict(task_id=task_id(self.lesson), lesson=self.lesson,
                        hashes={name: digest(ROOT/name) for name in source_files()},
                        runtime=dict(python=platform.python_version(), pillow=pillow_version,
                                     font=list(font(12).getname())))
        manifest_path = self.folder/"manifest.json"
        log = self.folder/"actions.jsonl"
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text("utf8"))
            if manifest.get("schema_version") != 1 or any(manifest.get(k) != v for k,v in expected.items()):
                raise ValueError("Task, evaluation source or renderer changed; use a new run directory")
            for name, value in manifest["hashes"].items():
                if digest(self.folder/"snapshot"/name) != value:
                    raise ValueError("Run source snapshot is damaged: " + name)
        else:
            if log.exists() and log.stat().st_size:
                raise ValueError("Legacy log has no task binding; audit it or use a new run directory")
            for name in source_files():
                destination = self.folder/"snapshot"/name
                destination.parent.mkdir(parents=True, exist_ok=True)
                with destination.open("xb") as stream:
                    stream.write((ROOT/name).read_bytes())
            manifest = dict(schema_version=1, created_at=datetime.now(timezone.utc).isoformat(), **expected)
            with manifest_path.open("x", encoding="utf8") as stream:
                json.dump(manifest, stream, ensure_ascii=False, indent=2)
        self.records = [json.loads(line) for line in log.read_text("utf8").splitlines()] if log.exists() else []
        self.session = Session()
        for index, row in enumerate(self.records):
            response = self.session.act(row["request"])
            if response["message"] != row["result"] or row.get("frame") != f"frame-{index:03}.png":
                raise ValueError("Cannot resume inconsistent action evidence at " + str(index))
            saved = self.folder/row["frame"]
            if not saved.is_file() or saved.read_bytes() != base64.b64decode(response["image"]):
                raise ValueError("Cannot resume missing or changed frame at " + str(index))
        expected_frames = {self.folder/f"frame-{index:03}.png" for index in range(len(self.records))}
        if set(self.folder.glob("frame-*.png")) != expected_frames:
            raise ValueError("Unreferenced frame exists; investigate the interrupted write before resuming")

    def act(self, request):
        if not self.lock:
            raise RuntimeError("RunStore must be used as a context manager")
        # Commit in-memory state only after both pieces of evidence are durable.
        candidate = deepcopy(self.session)
        response = candidate.act(request)
        name = f"frame-{len(self.records):03}.png"
        row = dict(**candidate.actions[-1], frame=name, at=datetime.now(timezone.utc).isoformat())
        # Serialize before writing either file. Escaping preserves all Unicode
        # without a late encoding error after the PNG has already been written.
        serialized = json.dumps(row, ensure_ascii=True)+"\n"
        with (self.folder/name).open("xb") as stream:
            stream.write(base64.b64decode(response["image"])); stream.flush(); os.fsync(stream.fileno())
        with (self.folder/"actions.jsonl").open("a", encoding="utf8") as stream:
            stream.write(serialized); stream.flush(); os.fsync(stream.fileno())
        self.session = candidate
        self.records.append(row)
        return response
