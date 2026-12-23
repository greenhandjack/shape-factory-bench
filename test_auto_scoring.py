"""Objective scoring boundaries for every repair family and archived evidence."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from evaluation.suite import ROOT,read,select
from evaluation.scorecard import measure,SCORING_POLICY


REPAIR_CHECK='''
import json,os,runpy,sys
from pathlib import Path
from tempfile import TemporaryDirectory
task=sys.argv[1]
os.environ['FACTORY_LESSON']=task
from task_catalog import ROOT,TASK_NAMES as NAMES,CURATED,EXTENSION
from text_session import Recorder
from evaluation.scorecard import measure,SCORING_POLICY
name=NAMES[task]
if task=='SF-010':
    constants=runpy.run_path(str(ROOT/'repairs/shift-change/verify.py'))
    requests=[dict(op='edit',edits=[constants[k] for k in ['ALIGN','PAINT','SPEED']]),dict(op='submit')]
elif name in CURATED:
    data=json.loads((CURATED[name]/'validation.json').read_text('utf8'))
    blueprint=next(iter(data['references'].values()))['blueprint']
    from engine import Factory
    game=Factory()
    removed=[[*p,'remove'] for p in game.layout.keys()-{tuple(r[:2]) for r in blueprint}]
    requests=[dict(op='edit',edits=removed+blueprint),dict(op='submit')]
else:
    data=json.loads((EXTENSION[name]/'validation.json').read_text('utf8'))
    requests=next(c['requests'] for c in data['cases'] if c['expected']['passed'])
    requests=[{k:v for k,v in req.items() if k!='diagnosis'} for req in requests]
with TemporaryDirectory() as temporary:
    for valid,reqs in [(True,requests),(False,[dict(op='submit',diagnosis='Claimed perfect repair')])]:
        folder=Path(temporary)/str(valid)
        log=Recorder(task,folder)
        log.start(dict(agent='offline-fixture',model='fixture',reasoning='none'))
        for index,req in enumerate(reqs):log.call(req,str(index))
        result=log.finish(agent='offline-fixture',model='fixture',thinking='none',status='completed')
        assert result['submitted'] and result['score']['passed']==valid
        for annotation in (None,0,4):
            score=measure(task,folder,annotation)
            assert score['scoring_policy']==SCORING_POLICY
            assert score['automatic_pass']==score['strict_pass']==valid
            assert score['diagnosis_review_required'] is False
            assert score['diagnosis_scored'] is False
            assert 'diagnosis_incomplete' not in score['failure_types']
print(task)
'''


class AutomaticScoringTests(unittest.TestCase):
    def test_all_ten_repairs_accept_omitted_note_and_reject_broken_plant(self):
        tasks=select('active',family='repair')
        self.assertEqual(len(tasks),10)
        for task in tasks:
            with self.subTest(task=task['id']):
                child=subprocess.run([sys.executable,'-B','-c',REPAIR_CHECK,task['id']],
                    cwd=ROOT,env=dict(os.environ,PYTHONUTF8='1'),encoding='utf8',capture_output=True)
                self.assertEqual(child.returncode,0,child.stderr)
                self.assertEqual(child.stdout.strip(),task['id'])

    def test_archived_pending_becomes_auto_pass_without_writing_originals(self):
        folder=ROOT/'results/astra-v1/SF-010/01'
        before={p.name:p.read_bytes() for p in folder.iterdir() if p.is_file()}
        original=read(folder/'metrics.json')
        self.assertIsNone(original['strict_pass'])
        score=measure('SF-010',folder)
        self.assertEqual(score['scoring_policy'],SCORING_POLICY)
        self.assertTrue(score['strict_pass'])
        self.assertFalse(score['diagnosis_review_required'])
        self.assertEqual(before,{p.name:p.read_bytes() for p in folder.iterdir() if p.is_file()})

    def test_previous_v11_record_replays_with_original_submit_rule(self):
        with TemporaryDirectory() as temporary:
            source=Path(temporary)/'source';source.mkdir()
            with ZipFile(ROOT/'evaluation/replay-snapshots/formal-50-v1.1.zip') as archive:
                archive.extractall(source)
            folder=Path(temporary)/'attempt'
            script='''
from pathlib import Path
import sys
from text_session import Recorder
r=Recorder('SF-001',Path(sys.argv[1]))
r.start(dict(agent='offline',model='fixture',reasoning='none'))
for i,req in enumerate([dict(op='edit',edits=[[3,3,'belt','E']]),dict(op='submit')]):r.call(req,str(i))
r.finish(agent='offline',model='fixture',thinking='none',status='completed')
'''
            subprocess.check_call([sys.executable,'-B','-c',script,str(folder)],cwd=source)
            self.assertEqual(read(folder/'config.json')['suite_version'],'factoryreason-50-v1.1')
            count=subprocess.check_output([sys.executable,'-B','text_session.py','SF-001',str(folder)],cwd=ROOT)
            self.assertEqual(int(count),2)
            self.assertTrue(measure('SF-001',folder)['strict_pass'])


if __name__=='__main__':unittest.main()
