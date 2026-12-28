"""Regression checks for the published report and the offline submission."""

import csv
import io
import json
from pathlib import Path, PurePosixPath
import unittest
from zipfile import ZipFile

from evaluation.build_submission import OUTPUT, PREFIX, validate_zip
from evaluation.suite import select

ROOT = Path(__file__).resolve().parent


class Submission(unittest.TestCase):
    def setUp(self):
        self.archive = ZipFile(OUTPUT)
        self.addCleanup(self.archive.close)
        self.files = {p.removeprefix(PREFIX + "/") for p in self.archive.namelist()}
        self.ids = {item["id"] for item in select()}

    def payload(self, name):
        return self.archive.read(PREFIX + "/" + name)

    def rows(self, name):
        return list(csv.DictReader(io.StringIO(self.payload(name).decode("utf-8-sig"))))

    def test_offline_delivery_matches_checkout(self):
        validate_zip(OUTPUT)
        self.assertEqual(self.payload("2_作业三.pdf"), (ROOT / "report/FactoryReason.pdf").read_bytes())
        self.assertEqual(len([s for s in self.files if s.endswith(".pdf")]), 1)
        for name in (
            "report/latex/main.tex",
            "report/TEAM_CONTRIBUTIONS.txt",
            "results/comparison.csv",
            "results/sessions.csv",
            "results/summary.json",
            "evaluation/verify_formal.py",
            "evaluation/cases.py",
        ):
            self.assertEqual(self.payload(name), (ROOT / name).read_bytes(), name)
        for name in self.files:
            self.assertNotIn("history", PurePosixPath(name).parts)
            self.assertNotIn("runs", PurePosixPath(name).parts)
            self.assertFalse(name.endswith((".aux", ".log", ".out", ".toc", ".synctex.gz", ".pyc")))
            if name.endswith(".zip"):
                with ZipFile(io.BytesIO(self.payload(name))) as src:
                    self.assertFalse(
                        any(
                            set(PurePosixPath(f).parts) & {"results", "history", "runs"}
                            or f.endswith(".jsonl")
                            for f in src.namelist()
                        ),
                        name,
                    )

    def test_50_tasks_and_references(self):
        tasks = self.rows("tasks.csv")
        self.assertEqual(len(tasks), 50)
        self.assertEqual({t["id"] for t in tasks}, self.ids)
        for task in tasks:
            for field in ("public_input", "tool", "preview", "reference"):
                self.assertIn(task[field], self.files)
        catalog = json.loads(self.payload("evaluation/catalog.json"))
        self.assertEqual(len(catalog), 50)
        self.assertEqual({r["id"] for r in catalog}, self.ids)
        v4 = next(t for t in catalog if t["id"] == "shift-dispatch-v4-rebook")
        self.assertIn("astra-v1-auto/", v4["reference"])
        self.assertIn(v4["reference"] + "/actions.jsonl", self.files)

    def test_exactly_one_trace_per_formal_session(self):
        rows = self.rows("results/sessions.csv")
        self.assertEqual(len(rows), 150)
        self.assertEqual(
            {(r["agent"], r["task"]) for r in rows},
            {(a, t) for a in ("astra", "gemini", "deepseek") for t in self.ids},
        )
        expected = set()
        for row in rows:
            folder = PurePosixPath(row["trace"]).parent
            expected.add(str(folder / "actions.jsonl"))
            for file in (
                "actions.jsonl",
                "events.jsonl",
                "metrics.json",
                "trace.txt",
                "result.json",
                "config.json",
                "rules.md",
                "tool.json",
            ):
                name = str(folder / file)
                self.assertEqual(self.payload(name), (ROOT / name).read_bytes(), name)
        self.assertEqual(len(expected), 150)
        self.assertEqual({p for p in self.files if p.endswith("/actions.jsonl")}, expected)
        self.assertEqual(sum(int(r["actions"]) for r in rows), 2208)
