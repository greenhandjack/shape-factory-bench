"""Reproductions for scoring, report controls, rendering and archived replay."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from evaluation.scorecard import configuration, measure, report
from evaluation.suite import ROOT, read


class RegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def attempt(self, task):
        target = self.root / task / '01'
        shutil.copytree(ROOT / 'results/astra-v1' / task / '01', target)
        return target

    def write(self, path, value):
        path.write_text(json.dumps(value), 'utf8')

    def test_default_operation_cap_and_exact_boundary(self):
        folder = self.attempt('SF-001')
        original = [json.loads(s) for s in (folder/'actions.jsonl').read_text('utf8').splitlines()]
        result = read(folder/'result.json')
        for total in (100, 101):
            records = [dict(request=dict(op='observe'), result='OK')] * (total-len(original)) + original
            (folder/'actions.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in records), 'utf8')
            self.write(folder/'result.json', dict(result, actions=total))
            if total == 100:
                self.assertTrue(measure('SF-001', folder)['strict_pass'])
            else:
                with self.assertRaisesRegex(ValueError, 'operation.*limit'):
                    measure('SF-001', folder)

    def test_config_cannot_raise_the_operation_cap(self):
        folder = self.attempt('SF-001')
        config = read(folder/'config.json')
        config['operation_cap'] = 1000
        self.write(folder/'config.json', config)
        with self.assertRaisesRegex(ValueError, 'operation.*limit'):
            measure('SF-001', folder)

    def test_provider_is_part_of_experimental_controls(self):
        entries = []
        for task, provider in [('SF-001', 'openai'), ('SF-003', 'other-provider')]:
            folder = self.attempt(task)
            cfg = read(folder/'config.json')
            cfg['provider'] = provider
            self.write(folder/'config.json', cfg)
            entries.append(dict(task=task, folder=f'{task}/01'))
        manifest = self.root/'round.json'
        self.write(manifest, entries)
        with self.assertRaisesRegex(ValueError, 'different configurations'):
            report(manifest)
        cfg['provider'] = 'openai'
        self.write(folder/'config.json', cfg)
        self.assertEqual(report(manifest)['summary']['calibration']['counts']['passed'], 2)

    def test_v4_report_rejects_mixed_reasoning_before_writing(self):
        from text_report import write_report
        self.attempt('SF-001')
        folder = self.attempt('shift-dispatch-v4-rebook')
        cfg, result = read(folder/'config.json'), read(folder/'result.json')
        cfg['reasoning'] = result['thinking'] = 'low'
        self.write(folder/'config.json', cfg)
        self.write(folder/'result.json', result)
        self.write(self.root/'plan.json', dict(model=cfg['model'], cli=cfg['agent'], effort='high',
                   protocol='factory-text-1.0', tasks={'SF-001':'calibration', 'shift-dispatch-v4-rebook':'main'}))
        trace = (folder/'trace.txt').read_bytes()
        with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, '[Cc]onfiguration|[Rr]easoning'):
            write_report(self.root)
        self.assertFalse((self.root/'summary.json').exists())
        self.assertEqual((folder/'trace.txt').read_bytes(), trace)

    def test_v4_report_accepts_a_consistent_configuration(self):
        from text_report import write_report
        self.attempt('SF-001')
        folder = self.attempt('shift-dispatch-v4-rebook')
        cfg = read(folder/'config.json')
        self.write(self.root/'plan.json', dict(model=cfg['model'], cli=cfg['agent'], effort='high',
                   protocol='factory-text-1.0', tasks={'SF-001':'calibration', 'shift-dispatch-v4-rebook':'main'}))
        with redirect_stdout(io.StringIO()):
            write_report(self.root)
        rows=read(self.root/'summary.json')
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r['decision']=='pass' for r in rows))
        self.assertEqual(rows[-1]['role'], 'main')

    def test_historical_v3_has_automatic_schema_without_entering_formal_suite(self):
        from text_report import write_report
        task='shift-dispatch-v3'
        folder=self.attempt(task)
        cfg=read(folder/'config.json')
        self.write(self.root/'plan.json',dict(model=cfg['model'],cli=cfg['agent'],effort='high',
            protocol='factory-text-1.0',tasks={task:'development'}))
        with redirect_stdout(io.StringIO()):write_report(self.root)
        row=read(self.root/'summary.json')[0]
        self.assertTrue(row['automatic_pass'])
        self.assertEqual(row['decision'],'pass')
        self.assertEqual(row['role'],'development')

    def test_historical_snapshot_integrity_is_required(self):
        from evaluation.archive_replay import SNAPSHOTS, verify_archived
        with patch.dict(SNAPSHOTS, {'astra-20261220-21.zip':'0'*64}):
            with self.assertRaisesRegex(ValueError, 'snapshot checksum'):
                verify_archived('SF-001', self.root, '54687d5353e998b84ddb9136e60d34681f1df4a7')

    def test_previous_formal_version_still_replays(self):
        source=self.root/'source'
        with ZipFile(ROOT/'evaluation/replay-snapshots/formal-50-v1.zip') as archive:
            archive.extractall(source)
        folder=self.root/'previous-attempt'
        script="""
from pathlib import Path
import sys
from text_session import Recorder
r=Recorder('SF-001',Path(sys.argv[1]))
r.start(dict(agent='offline',model='fixture',reasoning='none'))
for i,req in enumerate([dict(op='edit',edits=[[3,3,'belt','E']]),dict(op='submit')]):r.call(req,str(i))
r.finish(agent='offline',model='fixture',thinking='none',status='completed',isolation_verified=False)
"""
        subprocess.check_call([sys.executable,'-B','-c',script,str(folder)],cwd=source)
        self.assertEqual(read(folder/'config.json')['suite_version'], 'factoryreason-50-v1')
        output=subprocess.check_output([sys.executable,'-B',str(ROOT/'text_session.py'),'SF-001',str(folder)],cwd=ROOT)
        self.assertEqual(int(output), 2)

    def child(self, task, source):
        return subprocess.check_output([sys.executable, '-B', '-c', source], cwd=ROOT,
                                       env=dict(os.environ, FACTORY_LESSON=task, PYTHONUTF8='1')).decode('utf8')

    def test_fixed_and_rotating_orders_have_distinct_display_modes(self):
        script = """
import json
from unittest.mock import patch
from engine import Factory
import render
with patch('render.label', wraps=render.label) as label:
    render.frame(Factory())
print(json.dumps([c.args[2] for c in label.call_args_list]))
"""
        fixed = json.loads(self.child('SF-014', script))
        rotating = json.loads(self.child('SF-047', script))
        self.assertIn('4 layers', fixed)
        self.assertFalse(any('windows' in text for text in fixed))
        self.assertIn('3 windows', rotating)

    def test_windowed_live_counts_match_the_actual_order(self):
        script = """
import json
from pathlib import Path
from text_session import LineGame
from engine import LEVEL
game=LineGame('SF-047')
case=next(c for c in json.loads(Path('tasks/window-rotation/validation.json').read_text('utf8'))['cases'] if c['expected']['passed'])
for req in case['requests']:
    if req['op'] not in ('test','submit'): game.act(req)
row,_=game.act(dict(op='step',ticks=LEVEL['warmup']+LEVEL['window']*LEVEL['windows']))
f=game.session.game
good=sum(p==f.target_for_tick(t) for t,p in f.deliveries)
print(json.dumps([row['host']['live_good'],row['host']['live_wrong'],good,len(f.deliveries)-good]))
"""
        good, wrong, expected_good, expected_wrong = json.loads(self.child('SF-047', script))
        self.assertEqual((good, wrong), (expected_good, expected_wrong))
        self.assertEqual(expected_wrong, 0)

    def test_archived_frames_replay_without_rewriting_the_record(self):
        folder = self.attempt('SF-001')
        original = {p.name:p.read_bytes() for p in folder.iterdir()}
        command = [sys.executable, '-B', 'text_session.py', 'SF-001', str(folder)]
        self.assertEqual(int(subprocess.check_output(command, cwd=ROOT)), 7)
        self.assertEqual(original, {p.name:p.read_bytes() for p in folder.iterdir()})
        log=folder/'actions.jsonl'
        records=[json.loads(s) for s in log.read_text('utf8').splitlines()]
        records[0]['image_sha256']='0'*64
        log.write_text(''.join(json.dumps(r)+'\n' for r in records), 'utf8')
        failed=subprocess.run(command, cwd=ROOT, capture_output=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn(b'image_sha256', failed.stderr)
