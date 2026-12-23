"""Offline release checks for a Codex batch. Write a digest over the text evidence."""
from collections import Counter
import argparse
from pathlib import Path
from datetime import datetime
import json
import re
import sys
from text_batch import eligible,read
from text_session import ROOT,rows,sha,save,VERSION
from evaluation.scorecard import SCORING_POLICY


def audit(root,adapter='text_codex.py'):
    digest={}
    for p in sorted(root.rglob('*')):
        if not p.is_file() or p.name in ('checksums.txt','audit.json'):
            continue
        data=p.read_bytes()
        if p.suffix not in ('.txt','.md','.json','.csv','.jsonl') or re.search(rb'data:image/|iVBORw0KGgo|/9j/4AAQSkZJRg',data):
            raise ValueError('Non-text record or encoded image: '+str(p))
        data.decode('utf-8-sig')
        digest[p.relative_to(root).as_posix()]=sha(data)
    threads=set()
    cards=read(root/'summary.json')
    attempts={}
    total=Counter()
    active=[]
    for rec in cards:
        task=rec['task']
        folder=eligible(root,task)
        if not folder:
            raise ValueError('No eligible run for '+task)
        assert rec['path']==folder.relative_to(root).as_posix()
        if rec.get('scoring_policy')==SCORING_POLICY:
            expected=bool(rec['submitted'] and rec['machine_pass'])
            assert rec['automatic_pass']==expected and not rec['diagnosis_review_required']
            assert rec['decision']==('unsubmitted' if not rec['submitted'] else ('pass' if expected else 'failed'))
        cfg=read(folder/'config.json')
        res=read(folder/'result.json')
        ev=rows(folder/'events.jsonl')
        ac=rows(folder/'actions.jsonl')
        assert cfg['protocol_version']==VERSION and cfg['adapter_sha256']==sha((ROOT/adapter).read_bytes())
        if adapter=='text_deepseek.py':
            from text_deepseek import TARGET
            assert cfg['model']==res['model']==TARGET and res['returned_models']==[TARGET]
            assert not cfg['settings']['filesystem_tools'] and not cfg['settings']['web_tools']
        assert cfg['registered_dynamic_tools']==['factory'] and cfg['prior_turns']==0
        assert cfg['empty_workdir'] and cfg['ephemeral'] and cfg['isolation_verified'] and res['isolation_verified']
        assert not cfg['local_instruction_sources'] and not cfg['environments']
        assert cfg['thread_id'] not in threads
        threads.add(cfg['thread_id'])
        assert len(ac)==res['actions']==res['verified_frames'] and res['replay_ok']
        assert ev[0]['kind']=='start' and ev[-1]['kind']=='end'
        assert all(a['seconds']<=b['seconds'] for a,b in zip(ev,ev[1:]))
        assert len({r['call_id'] for r in ac})==len(ac)
        assert Counter(str(r['request'].get('op')) for r in ac)==res['ops']
        assert all(row['remaining']==cfg['operation_cap']-row['seq'] and 0<=row['seconds']<=cfg['timeout_seconds']
                   for row in ac)
        reject=sum(r.get('rejected',r['result']!='OK') for r in ac)
        assert reject==res['invalid']
        assert len([r for r in ac if r['closed']])==int(res['submitted'])
        uses=[e['total'] for e in ev if e['kind']=='usage']
        assert (uses[-1] if uses else {})==res['usage']
        total.update(res['usage'])
        messages=[e for e in ev if e['kind']=='message']
        attempts[task]=dict(actions=len(ac),rejected=reject,submitted=res['submitted'],
                            public_messages=len(messages),final_reply=any(e.get('phase')=='final_answer' for e in messages),
                            usage_reported=bool(uses))
        active.extend([(datetime.fromisoformat(ev[0]['utc']),1),(datetime.fromisoformat(res['ended_utc']),-1)])
    concurrent=peak=0
    for t,change in sorted(active):
        concurrent+=change
        peak=max(peak,concurrent)
    assert peak<=read(root/'plan.json')['jobs']
    planned=read(root/'plan.json')['tasks']
    assert len(cards)==len(planned) and {i['task']:i['role'] for i in cards}==planned
    if (root/'official.json').exists():
        official=read(root/'official.json')
        byid={i['task']:i for i in cards}
        labels={'pending_review':'pending','passed':'pass'}
        for r in official['tasks']:
            if r['task'] in attempts:
                assert byid[r['task']]['decision']==labels.get(r['status'],r['status'])
    result=dict(scoring_policy=cards[0].get('scoring_policy','legacy-frozen'),tasks_verified=len(threads),total_actions=sum(a['actions'] for a in attempts.values()),
                invalid=sum(a['rejected'] for a in attempts.values()),max_parallel=peak,
                distinct_threads=len(threads),usage=total,attempts=attempts)
    (root/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')
    digest['audit.json']=sha((root/'audit.json').read_bytes())
    (root/'checksums.txt').write_text(''.join(f'{h}  {name}\n' for name,h in digest.items()),'utf8',newline='\n')
    print({k:v for k,v in result.items() if k!='attempts'})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--adapter',choices=['text_codex.py','text_deepseek.py'],default='text_codex.py')
    args=parser.parse_args()
    audit(args.folder.resolve(),args.adapter)
