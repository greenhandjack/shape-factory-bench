"""Fixed suite, one fresh CLI and simulator per attempt. Resume without selecting by score."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
import threading
import time
from text_session import SUITE, VERSION, ROOT, now, save, append
from evaluation.suite import BY_ID, NAMES, select

PLAN=[f"SF-{i:03d}" for i in (39, 8, 10, 3, 40, 9, 13, 35, 38, 14, 18, 37, 15, 19, 16, 20,
                             17, 30, 27, 28, 24, 25, 26, 29, 36, 32, 33, 34, 31, 7, 11, 12,
                             21, 22, 23, 6, 2, 4, 5, 1)]
XSQ = [f"SF-{i:03d}" for i in range(41,47)]
BZZ = [task for task in NAMES if BY_ID[task].get('source_pr') == 5]
PLAN += XSQ + sorted(set(NAMES) - set(PLAN) - set(XSQ))
assert len(PLAN)==len(NAMES) and set(PLAN)==set(NAMES)
CANDIDATES=['shift-dispatch-v4-rebook','shift-dispatch-v3']


def group_tasks(group):
    groups = {'active': [r['id'] for r in select()], 'numbered': PLAN,
              'candidates': CANDIDATES, 'historical': CANDIDATES,
              'xsq': XSQ, 'bzz': BZZ, 'all': list(dict.fromkeys(CANDIDATES + PLAN))}
    return list(groups[group])


def read(p):
    return json.loads(p.read_text('utf8'))


def usable(attempt):
    if not (attempt/'result.json').exists():
        return False
    result=read(attempt/'result.json')
    return result.get('replay_ok') and result['isolation_verified'] and (
        result['submitted'] or result['status'] in ('completed','action_limit','timeout'))


def eligible(root,task):
    return next((a for a in sorted((root/task).glob('[0-9][0-9]')) if usable(a)),None)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('--jobs',type=int,default=4,choices=range(1,5))
    parser.add_argument('--model',default='gpt-6-astra')
    parser.add_argument('--group',choices=['active','numbered','candidates','historical','xsq','bzz','all'],default='active')
    parser.add_argument('--drain',action='store_true',help='Wait for active trials in a paused queue while filling free slots.')
    args=parser.parse_args()
    root=args.out.resolve()
    root.mkdir(parents=True,exist_ok=True)
    tasks=group_tasks(args.group)
    cli=subprocess.check_output(['codex','--version'],encoding='utf8',stderr=subprocess.DEVNULL).strip()
    manifest=dict(protocol=VERSION,suite=SUITE,model=args.model,effort='high',jobs=args.jobs,
                  cli=cli, tasks={t:BY_ID[t]['role'] for t in tasks})
    if (root/'plan.json').exists():
        assert read(root/'plan.json')==manifest
    else:
        save(root/'plan.json',manifest)
    stop=threading.Event()
    mutex=threading.Lock()
    pause=root/'pause'
    live=[]
    if args.drain:
        if not pause.is_file():
            raise ValueError('Drain requires a paused queue')
        events=[json.loads(s) for s in (root/'batch.jsonl').read_text('utf8').splitlines()]
        state={row['task']:row['stage'] for row in events}
        live=[t for t,s in state.items() if s=='start']
        if len(live)>args.jobs:
            raise ValueError('More active trials than requested slots')
    def blocked():
        return stop.is_set() or (pause.exists() and not args.drain) or (root/'stop').exists()
    def record(task,stage,**fields):
        with mutex:
            append(root/'batch.jsonl',dict(utc=now(),task=task,stage=stage,**fields))
            print(task,stage,fields.get('code',''),flush=True)
    def worker(task):
        if task in live:
            until=time.monotonic()+1900
            while time.monotonic()<until and not blocked():
                if eligible(root,task):
                    return
                if any(r['task']==task and r['stage']=='technical' for r in
                       [json.loads(s) for s in (root/'batch.jsonl').read_text('utf8').splitlines()]):
                    break
                time.sleep(3)
            stop.set()
            return
        if blocked() or eligible(root,task):
            return
        for retry in range(2):
            if blocked():
                return
            folder=root/task
            n=max([int(a.name) for a in folder.glob('[0-9][0-9]')]+[0])+1
            dest=folder/f'{n:02}'
            record(task,'start',attempt=n)
            child=subprocess.run([sys.executable,'-B','-X','utf8',str(ROOT/'text_codex.py'),task,str(dest),
                                  '--parallel',str(args.jobs),'--model',args.model],cwd=ROOT,
                                 capture_output=True,env=dict(os.environ,PYTHONUTF8='1'))
            msg=child.stdout.decode('utf8','replace')[-500:]
            if child.returncode:
                msg+=child.stderr.decode('utf8','replace')[-600:]
            success=usable(dest)
            record(task,'ok' if success else 'technical',attempt=n,code=child.returncode,note=msg)
            if success:
                return
            if child.returncode!=2 or any(s in msg.lower() for s in (
                'limit reached','usage limit','quota','not supported','unauthorized','isolation preflight','invalid model','expired','rate limit')):
                stop.set()
                return
            if not retry:
                time.sleep(12)
            else:
                stop.set()
    tasks=live+[t for t in tasks if t not in live]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(worker,tasks))
    missing=[t for t in tasks if not eligible(root,t)]
    print('Pending',missing,flush=True)
    return int(bool(missing))


if __name__=='__main__':
    raise SystemExit(main())
