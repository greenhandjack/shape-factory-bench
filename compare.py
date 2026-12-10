"""Compare submitted layouts using fresh, identical cold-start windows."""
import argparse,json
from pathlib import Path
from engine import Factory

def entry(path):
    if path.is_dir():
        result=json.loads((path/'result.json').read_text('utf8'))
        name=result['model']+' / '+path.name
        if not result['submitted']:return name,None
        path=path/'blueprint.json'
    else:name=path.stem
    game=Factory({});game.edit(json.loads(path.read_text('utf-8-sig')))
    return name,game.score()

def dominates(a,b):
    return a['cost']<=b['cost'] and sum(a['correct'])>=sum(b['correct']) and (
        a['cost']<b['cost'] or sum(a['correct'])>sum(b['correct']))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('entries',nargs='+',type=Path,help='Run directory or blueprint JSON')
    rows=[entry(path) for path in parser.parse_args().entries]
    print('| Layout | Pass | Good / window | Wrong / window | Good / 100 ticks | Cost | Nondominated in comparison |')
    print('|---|---|---|---|---:|---:|---|')
    for name,r in rows:
        if r is None:print(f'| {name} | unsubmitted | | | | | |');continue
        frontier=r['passed'] and not any(other and other['passed'] and dominates(other,r) for _,other in rows)
        print(f"| {name} | {r['passed']} | {r['correct']} | {r['wrong']} | {r['good_per_100_ticks']} | {r['cost']} | {frontier} |")
