"""Replay a blueprint or saved JSONL command trail, then score from a cold start."""
import argparse,json,os
from pathlib import Path
from task_catalog import TASKS, ORIGINAL, lesson_name, task_id

def replay(records):
    from session import Session
    return Session.audit(records).game

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('file',type=Path)
    p.add_argument('--level',type=lesson_name,choices=TASKS,metavar='ID_OR_NAME',default=os.environ.get('FACTORY_LESSON') or ORIGINAL)
    a=p.parse_args()
    os.environ['FACTORY_LESSON']='' if a.level==ORIGINAL else a.level
    from engine import Factory, LEVEL
    content=a.file.read_text('utf-8-sig')
    if a.file.suffix=='.jsonl':
        records=[json.loads(s) for s in content.splitlines() if s]
        from session import Session
        session=Session.audit(records)
        score=session.final_score() or session.game.score()
        score.update(layout_passed=score.get('upgrade_passed',score['passed']),
                     passed=score['passed'] and session.closed, submitted=session.closed,
                     action_limit=session.action_limit, actions=len(records))
    else:
        game=Factory.from_blueprint(json.loads(content))
        score=game.score()
        if 'next_target' in LEVEL or 'upgrade_sites' in LEVEL:
            score.update(layout_passed=score['passed'], passed=False, requires_action_trail=True)
    print(json.dumps(dict(task_id=task_id(a.level), **score),indent=2))
