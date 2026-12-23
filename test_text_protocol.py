"""Offline checks. Keep all images in memory."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class TraceTests(unittest.TestCase):
    def exercise(self,task,requests):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        folder=root/'trial'
        cfg=root/'agent.json'
        cfg.write_text(json.dumps(dict(agent='offline',model='fixture',reasoning='none')),'utf8')
        cmd=[sys.executable,'-B','-X','utf8','text_mcp.py']
        calls=[dict(id=0,method='tools/list')]+[
            dict(id=i,method='tools/call',params=dict(name='factory',arguments=req))
            for i,req in enumerate(requests,1)]
        output=subprocess.check_output([*cmd,'serve',task,'--folder',str(folder),'--config',str(cfg)],
            input=''.join(json.dumps(c)+'\n' for c in calls).encode())
        items=[json.loads(line)['result'] for line in output.splitlines()]
        self.assertEqual(len(items[0]['tools']),1)
        self.assertEqual(items[1]['content'][1]['mimeType'],'image/png')
        self.assertTrue(items[-1]['isError'])
        prompt=subprocess.check_output([*cmd,'prompt',task]).decode('utf8').replace('\r\n','\n')
        self.assertEqual(prompt,(folder/'rules.md').read_text('utf8'))
        for f in folder.iterdir():
            self.assertIn(f.suffix,('.md','.json','.jsonl'))
            self.assertNotIn('iVBORw0KGgo', f.read_text('utf8'))
        result=json.loads((folder/'result.json').read_text('utf8'))
        self.assertTrue(result['submitted'] and result['replay_ok'])
        self.assertEqual(result['verified_frames'],len(requests)-1)
        return folder,result

    def test_rejected_receipt_and_digest_mismatch(self):
        p,x=self.exercise('SF-001',[dict(op='observe'),dict(op='edit',edits=[[-1,0,'belt','W']]),
                dict(op='edit',edits=[[3,3,'belt','E']]),dict(op='test'),dict(op='submit'),dict(op='observe')])
        self.assertTrue(x['score']['passed'])
        self.assertEqual(x['invalid'],1)
        f=p/'actions.jsonl'
        rows=[json.loads(s) for s in f.read_text('utf8').splitlines()]
        self.assertEqual(rows[1]['remaining'],98)
        rows[1]['image_sha256']='0'*64
        f.write_text(''.join(json.dumps(x)+'\n' for x in rows),'utf8')
        c=subprocess.run([sys.executable,'-B','text_session.py','SF-001',str(p)],capture_output=True)
        self.assertNotEqual(c.returncode,0)
        self.assertIn(b'image_sha256',c.stderr)

    def test_commission_and_negative_control(self):
        data=json.loads(Path('tasks/burst-retool/validation.json').read_text('utf8'))
        chosen=next(c for c in data['cases'] if c['name']=='aggregate-only')
        p,x=self.exercise('SF-040',chosen['requests']+[dict(op='reset')])
        self.assertFalse(x['score']['passed'])
        self.assertEqual(x['score']['correct'],[38,41,38])
        a=[json.loads(s) for s in (p/'actions.jsonl').read_text('utf8').splitlines()]
        self.assertTrue(next(r['host']['commission_check']['passed'] for r in a if r['request']['op']=='commission'))


if __name__=='__main__':
    unittest.main()
