"""List registered benchmark tasks and launch the human console."""
import argparse
import subprocess
import sys
from task_catalog import ROOT, TASK_NAMES, CURATED_METADATA

if hasattr(sys.stdout,'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--list',action='store_true')
    args=parser.parse_args();items=list(TASK_NAMES.items())
    for index,(identifier,name) in enumerate(items,1):
        print(f"[{index:02}] {identifier}  {CURATED_METADATA.get(name,{}).get('title',name)}")
    if args.list:return 0
    while True:
        value=input(f'Choose 1-{len(items)} (R=10, Q=quit): ').strip()
        if value.lower()=='q':return 0
        if value.lower()=='r':value='10'
        if not value.isdecimal() or not 1<=int(value)<=len(items):
            print('Choose a listed number.');continue
        identifier=items[int(value)-1][0]
        return subprocess.call([sys.executable,str(ROOT/'play.py'),'--level',identifier],cwd=ROOT)


if __name__=='__main__':sys.exit(main())
