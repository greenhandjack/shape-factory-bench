"""Replay a blueprint or saved JSONL command trail, then score from a cold start."""
import argparse,json,os
from pathlib import Path
from task_catalog import TASKS, ORIGINAL, lesson_name, task_id

def replay(records):
    from engine import Factory
    game=Factory.start_session()
    for rec in records:
        req=rec['request']
        if rec['result']!='OK':continue
        if req['op']=='edit':game.edit(req['edits'])
        elif req['op']=='step':game.advance(req['ticks'])
        elif req['op']=='reset':game=Factory.start_session()
        elif req['op']=='submit':break
    return game

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('file',type=Path)
    p.add_argument('--level',type=lesson_name,choices=TASKS,metavar='ID_OR_NAME',default=os.environ.get('FACTORY_LESSON') or ORIGINAL)
    a=p.parse_args()
    os.environ['FACTORY_LESSON']='' if a.level==ORIGINAL else a.level
    from engine import Factory
    content=a.file.read_text('utf-8-sig')
    if a.file.suffix=='.jsonl':game=replay([json.loads(s) for s in content.splitlines() if s])
    else:game=Factory({});game.edit(json.loads(content))
    print(json.dumps(dict(task_id=task_id(a.level), **game.score()),indent=2))
