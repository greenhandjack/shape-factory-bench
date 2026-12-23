"""Regression checks for suite membership, migration and offline scoring."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from evaluation.scorecard import measure, report
from evaluation.suite import BY_ID, NAMES, ROOT, read, select, validate_catalog
from evaluation.update_docs import generated
from play import menu_choice
from task_catalog import CURATED_METADATA


class CatalogTests(unittest.TestCase):
    def test_active_suite(self):
        validate_catalog()
        rows = select()
        self.assertEqual(Counter(r["role"] for r in rows), {"calibration": 3, "main": 47})
        self.assertEqual(Counter(r["difficulty"] for r in rows), {"L1": 3, "L2": 9, "L3": 31, "L4": 7})
        self.assertEqual(Counter(r["family"] for r in rows),
                         {"basic": 3, "construction": 22, "repair": 10, "retrofit": 11, "dispatch": 4})
        self.assertEqual({r["id"] for r in select("diagnostic")}, {"SF-002", "SF-004", "SF-005"})
        self.assertEqual(select("candidate"), [])
        self.assertIn('shift-dispatch-v4-rebook', {r['id'] for r in rows})
        self.assertNotIn('shift-dispatch-v3', {r['id'] for r in rows})

    def test_all_authored_tasks_are_main(self):
        rows = select("main", source_pr=1)
        self.assertEqual([r["id"] for r in rows], [f"SF-{n:03}" for n in range(14, 24)])
        self.assertEqual({NAMES[r["id"]] for r in rows}, set(CURATED_METADATA))
        for row in rows:
            self.assertEqual(row["name"], CURATED_METADATA[NAMES[row["id"]]]["title"])
            self.assertTrue((ROOT / row["prompt"]).read_text("utf8").startswith(f"# {row['id']} {row['name']}"))

    def test_pr2_membership_and_task_titles(self):
        rows = select("main", source_pr=2)
        self.assertEqual([row["id"] for row in rows], [f"SF-{i:03}" for i in range(24, 29)])
        for row in rows:
            self.assertEqual(row["batch"], "extension")
            self.assertEqual((ROOT / row["prompt"]).read_text("utf8").splitlines()[0],
                             f"# {row['id']} {row['name']}")

    def test_pr3_pr4_numbering_and_previews(self):
        for pr, start in ((3, 29), (4, 35)):
            rows = select("main", source_pr=pr)
            self.assertEqual([r["id"] for r in rows], [f"SF-{n:03}" for n in range(start, start+6)])
            for i, row in enumerate(rows):
                self.assertEqual(row.get("source_id", row["id"]), f"SF-{29+i:03}")
                self.assertEqual(row["batch"], "extension")
                prompt = ROOT / row["prompt"]
                self.assertEqual(prompt.read_text("utf8").splitlines()[0], f"# {row['id']} {row['name']}")
                with Image.open(ROOT / row["preview"]) as preview:
                    self.assertGreaterEqual(preview.width, 780)
                if row["family"] == "repair":
                    self.assertEqual(len(read(prompt.with_name("validation.json"))["diagnosis_rubric"]["items"]), 4)

    def test_pr5_membership_and_previews(self):
        rows = select("main", source_pr=5)
        self.assertEqual([row["id"] for row in rows], [f"SF-{n:03}" for n in range(47, 53)])
        for row in rows:
            self.assertEqual(row["batch"], "extension")
            self.assertNotIn("source_id", row)
            prompt = ROOT / row["prompt"]
            self.assertEqual(prompt.read_text("utf8").splitlines()[0], f"# {row['id']} {row['name']}")
            with Image.open(ROOT / row["preview"]) as preview:
                self.assertGreaterEqual(preview.width, 780)
            if row["family"] == "repair":
                self.assertEqual(len(read(prompt.with_name("validation.json"))["diagnosis_rubric"]["items"]), 4)

    def test_menu_keys_and_aliases(self):
        for task, name in NAMES.items():
            for key in (task.lower(), str(int(task[3:])), BY_ID[task]["key"].lower(), name, BY_ID[task]["name"]):
                self.assertEqual(menu_choice(key), name)
        for invalid in ("", "SF-999", "0", "shift-dispatch-v3"):
            with self.assertRaises(ValueError):
                menu_choice(invalid)

    def test_xsq_suite_and_tools(self):
        from mcode_factory_mcp import schema_for
        rows = [r for r in select('main') if r.get('source_branch') == 'XSQ']
        self.assertEqual([r['id'] for r in rows], [f'SF-{n:03d}' for n in range(41, 47)])
        for row in rows:
            task = row['id']
            self.assertEqual(menu_choice(row['key']), NAMES[task])
            self.assertEqual((ROOT / row['prompt']).read_text('utf8').splitlines()[0],
                             f"# {task} {row['name']}")
            fields = schema_for(task)['properties']
            if row['family'] == 'retrofit':
                self.assertIn('plan', fields)
                self.assertEqual([fields['forecast'][key] for key in ('minItems','maxItems')], [6,6])
            elif row['family'] == 'repair':
                self.assertIn('diagnosis', fields)
            else:
                self.assertIn('commission', fields['op']['enum'])
        self.assertEqual(menu_choice("V4"), 'shift-dispatch-v4-rebook')

    def test_docs_and_images(self):
        for path, text in generated().items():
            self.assertEqual(path.read_text("utf8"), text, str(path))
        for task in NAMES:
            with Image.open(ROOT / BY_ID[task]["preview"]) as image:
                self.assertEqual(image.format, "PNG")
                image.verify()

    def test_cli_filters_and_legacy_columns(self):
        cmd = [sys.executable, "-B", str(ROOT / "evaluation/scorecard.py"), "list"]
        rows = json.loads(subprocess.check_output([*cmd, "--format", "json", "--source-pr", "1", "--family", "repair"],
                                                  env=dict(os.environ, PYTHONUTF8="1")))
        self.assertEqual([r["id"] for r in rows], ["SF-018", "SF-019", "SF-020"])
        lines = subprocess.check_output([*cmd, "--format", "tsv"]).splitlines()
        self.assertEqual(len(lines), 50)
        self.assertTrue(all(len(line.split(b"\t")) == 4 for line in lines))

    def test_default_batch_has_exactly_the_active_suite(self):
        from text_batch import group_tasks
        active = group_tasks('active')
        self.assertEqual(len(active), 50)
        self.assertEqual(set(active), {r['id'] for r in select()})
        self.assertEqual(active.count('shift-dispatch-v4-rebook'), 1)
        self.assertNotIn('shift-dispatch-v3', active)
        self.assertEqual(len(group_tasks('all')), len(set(group_tasks('all'))))

    def test_promoted_task_is_missing_until_measured(self):
        with TemporaryDirectory() as directory:
            manifest = Path(directory) / 'attempts.json'
            manifest.write_text('[]', 'utf8')
            result = report(manifest)
        self.assertEqual(len(result['tasks']), 50)
        self.assertEqual(result['summary']['main']['total'], 47)
        task = next(r for r in result['tasks'] if r['task'] == 'shift-dispatch-v4-rebook')
        self.assertEqual(task['status'], 'missing')
        self.assertIsNone(result['summary']['main']['strict_rate'])


class ScoringTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def write(self, name, obj):
        path = self.folder / name
        path.write_text(json.dumps(obj), encoding="utf8")
        return path

    def log(self, *requests):
        rows = [json.dumps(dict(request=r, result="OK")) for r in requests]
        (self.folder/"actions.jsonl").write_text("\n".join(rows)+"\n", encoding="utf8")

    def test_historical_numbers_require_matching_lesson(self):
        for old, current in zip(("SF-011", "SF-012", "SF-013"), ("SF-021", "SF-022", "SF-023")):
            self.write("result.json", dict(task_id=old, lesson=NAMES[current], submitted=False))
            self.assertFalse(measure(current, self.folder)["strict_pass"])
            with self.assertRaises(ValueError):
                measure(old, self.folder)
            self.write("result.json", dict(task_id=old, submitted=False))
            with self.assertRaises(ValueError):
                measure(current, self.folder)

    def test_reject_changed_window_even_when_total_is_identical(self):
        self.write("blueprint.json", read(ROOT / "references/standard.json"))
        self.log(dict(op="edit", edits=read(self.folder/"blueprint.json")), dict(op="submit"))
        score = read(ROOT / "reference_results.json")["standard"]
        self.write("result.json", dict(task_id="SF-007", submitted=True, actions=2, score=score))
        self.assertEqual(measure("SF-007", self.folder)["window_success"], 1)
        score["correct"] = [0, 20, 10]
        self.write("result.json", dict(task_id="SF-007", submitted=True, actions=2, score=score))
        with self.assertRaisesRegex(ValueError, "correct differs"):
            measure("SF-007", self.folder)

    def test_repair_uses_automatic_contract_regardless_of_legacy_rating(self):
        refs = read(ROOT / "tasks/handover-after-trimming/validation.json")["references"]
        path = self.write("blueprint.json", next(iter(refs.values()))["blueprint"])
        cmd = [sys.executable, "-B", str(ROOT / "judge.py"), "--level", "SF-018", str(path)]
        score = json.loads(subprocess.check_output(cmd))
        self.write("result.json", dict(task_id="SF-018", submitted=True, actions=2, score=score))
        layout = read(path)
        from task_catalog import load_level
        removed = [[x,y,"remove"] for x,y,*_ in load_level("SF-018")["saved_layout"]
                   if [x,y] not in [r[:2] for r in layout]]
        self.log(dict(op="edit", edits=removed+layout), dict(op="submit", diagnosis="Reviewed"))
        for rating in (None,0,3,4):
            row = measure("SF-018", self.folder, rating)
            self.assertTrue(row["plant_pass"])
            self.assertTrue(row['strict_pass'])
            self.assertTrue(row['automatic_pass'])
            self.assertFalse(row['diagnosis_review_required'])
            self.assertFalse(row['diagnosis_scored'])
        with self.assertRaises(ValueError):
            measure("SF-018", self.folder, 5)

    def test_report_does_not_hide_missing_or_unsubmitted_tasks(self):
        self.write("result.json", dict(task_id="SF-014", submitted=False))
        item = dict(task="SF-014", folder=".")
        result = report(self.write("round.json", [item]))
        self.assertEqual(len(result["tasks"]), 50)
        self.assertEqual(result["summary"]["main"]["counts"], {"missing": 46, "unsubmitted": 1})
        self.assertIsNone(result["summary"]["main"]["strict_rate"])
        for invalid in ([item, item], [dict(task="SF-002", folder=".")]):
            with self.assertRaises(ValueError):
                report(self.write("round.json", invalid))

    def test_untrusted_submission_and_mismatched_blueprint(self):
        score = read(ROOT / "reference_results.json")["standard"]
        layout = read(ROOT / "references/standard.json")
        self.write("blueprint.json", layout)
        result = dict(task_id="SF-007", submitted=True, actions=1, score=score)
        self.write("result.json", result)
        self.log(dict(op="observe"))
        with self.assertRaisesRegex(ValueError, "submission differs"):
            measure("SF-007", self.folder)
        self.log(dict(op="submit"))
        with self.assertRaisesRegex(ValueError, "blueprint differs"):
            measure("SF-007", self.folder)
        self.log(dict(op="edit", edits=layout), dict(op="submit"))
        with self.assertRaisesRegex(ValueError, "action count"):
            measure("SF-007", self.folder)

    def test_receipt_limit_and_lock(self):
        from session import Session
        valid = dict(request=dict(op="submit"), result="OK")
        for records in ([dict(valid, action_limit=999)], [dict(valid, result="Rejected")], [valid, valid]):
            with self.assertRaises(ValueError):
                Session.audit(records)

    def test_config_fingerprint_separates_controls_not_task_limits(self):
        from task_catalog import load_level
        from evaluation.scorecard import configuration
        base = dict(model="M", agent="X", submitted=False)
        self.write("result.json", dict(base, task_id="SF-026"))
        self.write("config.json", dict(action_limit=40))
        other = self.folder / "other"
        other.mkdir()
        task = "SF-028"
        self.write("other/result.json", dict(base, task_id=task))
        config = dict(action_limit=load_level(task)["max_actions"])
        self.write("other/config.json", config)
        manifest = self.write("round.json", [dict(task="SF-026", folder="."), dict(task=task, folder="other")])
        report(manifest)
        fingerprint = configuration(task, other, base)["config_sha256"]
        for field in ("timeout_seconds", "permissions", "requested_effort", "cli_version"):
            self.write("other/config.json", {**config, field: "different"})
            self.assertNotEqual(fingerprint, configuration(task, other, base)["config_sha256"])
        with self.assertRaisesRegex(ValueError, "different configurations"):
            report(manifest)
        self.write("other/config.json", dict(config, rules_sha256="fake"))
        with self.assertRaisesRegex(ValueError, "rules differ"):
            configuration(task, other, base)

    def mcp(self, task, requests):
        calls = [dict(jsonrpc="2.0", id=i, method="tools/call", params=dict(name="factory", arguments=req))
                 for i, req in enumerate(requests)]
        output = subprocess.check_output([sys.executable, "-B", str(ROOT/"mcode_factory_mcp.py"),
                                          str(self.folder), task, "--model", "offline-fixture"],
                                         input="".join(json.dumps(c)+"\n" for c in calls).encode())
        return [json.loads(line)["result"] for line in output.splitlines()]

    def test_mcp_retrofit_requires_correct_forecast(self):
        fixture = read(ROOT/"tasks/coupled-upgrade/validation.json")["cases"][-1]
        responses = self.mcp("SF-026", [*fixture["requests"], dict(op="observe")])
        self.assertTrue(responses[-1]["isError"])
        self.assertTrue((self.folder/"blueprint.json").is_file())
        row = measure("SF-026", self.folder)
        self.assertEqual(row["model"], "offline-fixture")
        self.assertTrue(row["optimal_install"])
        self.assertFalse(row["strict_pass"])
        self.assertEqual(row["failure_types"], ["forecast_mismatch"])
        self.assertEqual(row["actions"], 1)

    def test_mcp_order_change_and_reset(self):
        from mcode_factory_mcp import schema_for
        self.assertIn("commission", schema_for("SF-028")["properties"]["op"]["enum"])
        self.assertNotIn("commission", schema_for("SF-027")["properties"]["op"]["enum"])
        reqs = read(ROOT/"tasks/change-order/validation.json")["cases"][0]["requests"]
        calls = [dict(op="commission"), *reqs[:2], dict(op="reset"), dict(op="submit"), *reqs]
        self.mcp("SF-028", calls)
        log = [json.loads(s) for s in (self.folder/"actions.jsonl").read_text("utf8").splitlines()]
        self.assertNotEqual(log[0]["result"], "OK")
        self.assertNotEqual(log[4]["result"], "OK")
        row = measure("SF-028", self.folder)
        self.assertTrue(row["strict_pass"])
        self.assertEqual((row["order"], row["changed_cells"], row["structure"]), (2,2,1))

    def test_narrow_repair_map_and_automatic_review(self):
        fixture = read(ROOT/"tasks/single-paint-boost/validation.json")["cases"][0]
        self.mcp("SF-034", fixture["requests"])
        with Image.open(self.folder/"frame-000.png") as frame:
            self.assertGreaterEqual(frame.width, 780)
        result = measure("SF-034", self.folder)
        self.assertTrue(result["plant_pass"])
        self.assertTrue(result["strict_pass"])
        self.assertTrue(measure("SF-034", self.folder, 3)["strict_pass"])
        self.assertTrue(measure("SF-034", self.folder, 4)["strict_pass"])

    def test_mcp_dispatch_checks_each_window(self):
        cases = read(ROOT/"tasks/burst-retool/validation.json")["cases"]
        fixture = next(c for c in cases if c["name"] == "aggregate-only")
        self.mcp("SF-040", fixture["requests"])
        row = measure("SF-040", self.folder)
        self.assertFalse(row["strict_pass"])
        self.assertEqual((row["order"], row["changed_cells"], row["structure"]), (2, 4, 1))

    def test_replay_archived_retrofit(self):
        result = report(ROOT / "evaluation/example.json")
        trial = next(r for r in result["tasks"] if r["task"] == "SF-013")
        self.assertEqual(trial["forecast_items"], 6)
        self.assertEqual(trial["status"], "failed")
        self.assertEqual(trial["evidence"]["missed_items"], [1,2,5,6])
        self.assertEqual(result["summary"]["main"]["failure_types"]["forecast_mismatch"], 1)

    def test_independent_dispatch_replay_rejects_forged_score_and_receipt(self):
        import shutil
        task = 'shift-dispatch-v4-rebook'
        shutil.copytree(ROOT / BY_ID[task]['reference'], self.folder, dirs_exist_ok=True)
        row = measure(task, self.folder)
        self.assertTrue(row['strict_pass'])
        self.assertEqual(row['evidence']['quotes']['FULL']['least_changes'], 9)
        result = read(self.folder / 'result.json')
        result['score']['quotes']['FULL']['least_changes'] = 8
        self.write('result.json', result)
        with self.assertRaisesRegex(ValueError, 'score differs'):
            measure(task, self.folder)
        result['score']['quotes']['FULL']['least_changes'] = 9
        self.write('result.json', result)
        log = self.folder / 'actions.jsonl'
        records = [json.loads(s) for s in log.read_text('utf8').splitlines()]
        records[0]['result'] = 'forged receipt'
        log.write_text(''.join(json.dumps(r) + '\n' for r in records), 'utf8')
        with self.assertRaisesRegex(ValueError, 'action 1 differs: result'):
            measure(task, self.folder)
