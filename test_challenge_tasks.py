"""Regression checks for repair entry points and independent task constraints."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from task_catalog import ROOT, CURATED, REPAIR_TASKS, rules_for
from mcode_factory_mcp import schema_for


class ChallengeTests(unittest.TestCase):
    def test_repair_diagnosis_available_in_mcp_and_public_rules(self):
        for name in ('handover-after-trimming','masked-assembly-jam','four-storey-rate-audit'):
            self.assertIn(name,REPAIR_TASKS)
            self.assertIn('diagnosis',schema_for(name)['properties'])
            self.assertIn('submit(diagnosis)',rules_for(name))
            self.assertNotIn('从空地图建造',rules_for(name))
            self.assertNotIn('reset 清空布局',rules_for(name))
        self.assertNotIn('diagnosis',schema_for('crossed-four-storey')['properties'])

    def test_saved_repair_requires_diagnosis_and_accepts_actual_reference(self):
        code = '''
import json
from pathlib import Path
from session import Session
from engine import LEVEL
s=Session();assert s.game.tick==221
initial=s.act({'op':'observe'})
assert not s.game.score()['passed']
assert s.act({'op':'submit'})['message']=='Submission requires a written diagnosis'
assert not s.closed
checks=json.loads(Path('tasks/masked-assembly-jam/validation.json').read_text('utf8'))
assert s.act({'op':'edit','edits':checks['references']['standard']['blueprint']})['message']=='OK'
assert s.game.score()['passed'] and s.game.changed_cells()==4
assert s.act({'op':'reset'})==initial
assert s.act({'op':'edit','edits':checks['references']['standard']['blueprint']})['message']=='OK'
assert s.act({'op':'submit','diagnosis':'Offline regression evidence, not a model result.'})['message']=='OK'
assert s.closed and s.game.score()['passed']
'''
        env=dict(os.environ,FACTORY_LESSON='masked-assembly-jam',PYTHONDONTWRITEBYTECODE='1')
        p=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,env=env,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_masked_faults_have_quality_and_capacity_counterfactuals(self):
        checks=json.loads((CURATED['handover-after-trimming']/'validation.json').read_text('utf8'))
        quality=checks['negatives']['fix_subset_06']['expected']
        speed=checks['negatives']['fix_subset_01']['expected']
        self.assertEqual(quality['correct'],[40]*3)
        self.assertEqual(quality['wrong'],[0]*3)
        self.assertFalse(quality['passed'])
        self.assertEqual(speed['correct'],[30]*3)
        self.assertEqual(speed['wrong'],[30]*3)


if __name__=='__main__':unittest.main()
