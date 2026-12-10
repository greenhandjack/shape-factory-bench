"""Render authored-task examples locally; these are host checks, not model trials."""
import argparse
import base64
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from task_catalog import CURATED, lesson_name, task_id


def render(name, output):
    os.environ['FACTORY_LESSON'] = name
    from session import Session
    checks = json.loads((CURATED[name]/'validation.json').read_text('utf8'))
    output.mkdir(parents=True, exist_ok=False)

    def save(session, action, filename):
        reply = session.act(action)
        if reply['message'] != 'OK':
            raise ValueError('Example action rejected: '+str(action))
        (output/filename).write_bytes(base64.b64decode(reply['image']))

    save(Session(), {'op':'observe'}, 'initial.png')
    if 'initial_expected' in checks:
        save(Session(), {'op':'test'}, 'as-saved-test.png')
    for key, case in checks['references'].items():
        session = Session()
        save(session, {'op':'edit','edits':case['blueprint']}, key+'-layout.png')
        save(session, {'op':'test'}, key+'-test.png')
    for key, case in checks['negatives'].items():
        session = Session()
        session.game.edit(checks['references'][case['reference']]['blueprint'])
        session.game.edit(case['edits'])
        save(session, {'op':'test'}, key+'.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--levels', nargs='+', type=lesson_name, choices=list(CURATED), default=list(CURATED))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        render(args.levels[0], args.output)
        return
    for name in args.levels:
        target = args.output.resolve()/task_id(name)
        subprocess.run([sys.executable,'-B',str(__file__),'--worker','--levels',name,'--output',str(target)],
                       cwd=ROOT, check=True)
        print(target, flush=True)


if __name__ == '__main__':
    main()
