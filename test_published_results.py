"""Regression checks for the published four-batch release, independent of model access."""
import csv
import hashlib
import unittest

from evaluation.check_results import matches
from evaluation.summarize_automatic import BASE, generate, index
from evaluation.suite import select
from text_batch import group_tasks


class PublishedResults(unittest.TestCase):
    def test_all_batches(self):
        result = generate(check=True)
        self.assertEqual(result["common"], dict(total=50, astra_passed=49, deepseek_passed=37))
        self.assertEqual(result["different_public_input"], ["SF-047"])
        self.assertEqual(result["same_public_input"], dict(total=49, astra_passed=48, deepseek_passed=36))
        self.assertEqual(result["by_family"]["repair"], dict(total=10, astra_passed=10, deepseek_passed=10))
        self.assertEqual(result["batches"]["astra-bzz-auto"]["changed"],
                         [dict(task="SF-049", before="pending", after="pass")])

    def test_groups_and_roles(self):
        with (BASE / "combined.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 104)
        self.assertTrue(all((BASE / r["trace"]).is_file() for r in rows))
        active = [r for r in rows if r["in_formal_suite"] == "True"]
        self.assertEqual(len(active), 100)
        self.assertEqual({r["task"] for r in active}, {r["id"] for r in select()})
        self.assertEqual({r["task"] for r in rows if r["in_formal_suite"] == "False"},
                         {"SF-002", "SF-004", "SF-005", "shift-dispatch-v3"})
        v4 = [r for r in active if r["task"] == "shift-dispatch-v4-rebook"]
        self.assertEqual([r["role"] for r in v4], ["main", "main"])
        self.assertEqual({r["batch_role"] for r in v4}, {"candidate", "main"})
        bzz = [r["task"] for r in active if r["batch"] == "astra-bzz-auto"]
        self.assertCountEqual(bzz, group_tasks("bzz"))
        self.assertEqual(group_tasks("bzz"), [f"SF-{i:03d}" for i in range(47, 53)])

    def test_missing_and_duplicate_rejected(self):
        row = {"task": "SF-047"}
        with self.assertRaisesRegex(ValueError, "missing"):
            index([], ["SF-047"], "fixture")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            index([row, row], ["SF-047"], "fixture")

    def test_windows_provenance(self):
        digest = hashlib.sha256(b"row\r\n").hexdigest()
        self.assertTrue(matches(b"row\r\n", digest))
        self.assertTrue(matches(b"row\n", digest, legacy=True))
        self.assertFalse(matches(b"row\n", digest))
        self.assertFalse(matches(b"edit\n", digest, legacy=True))
