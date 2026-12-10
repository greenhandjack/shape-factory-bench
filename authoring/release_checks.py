"""Check release catalog, maintained links, launcher and local console endpoints."""
import argparse,json,os,re,subprocess,sys
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from task_catalog import TASK_NAMES,TASKS,load_level,rules_for


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    assert set(TASK_NAMES)=={f'SF-{i:03}' for i in range(1,21)} and len(set(TASKS))==20
    planned=re.findall(r'^\| (SF-\d{3}) \|',(ROOT/'ROADMAP.md').read_text('utf8'),re.M)
    assert len(planned)==len(set(planned))==50
    assert len({load_level(f'SF-{i:03}')['target'] for i in range(14,21)})==7
    documents=['README.md','ROADMAP.md','EVALUATION.md','DELIVERY.md','tasks/README.md','tasks/CHALLENGE_BATCH2.md',
               'reports/20261210-challenge-batch2/RESULTS.md']
    links=0
    for relative in documents:
        doc=ROOT/relative
        for link in re.findall(r'\]\(([^)]+)\)',doc.read_text('utf8')):
            if link.startswith(('http:','https:','#')):continue
            assert (doc.parent/link.split('#',1)[0]).is_file(),(str(doc),link)
            links+=1
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8');console=[]
    for identifier,repair in [('SF-014',False),('SF-019',True)]:
        proc=subprocess.Popen([sys.executable,'-B','play.py','--level',identifier,'--no-browser'],cwd=ROOT,
            env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf8')
        try:
            url=proc.stdout.readline().strip()
            assert re.fullmatch(r'http://127\.0\.0\.1:\d+',url),'Console startup failed'
            with urlopen(url,timeout=10) as response:html=response.read().decode('utf8')
            with urlopen(url+'/rules',timeout=10) as response:rules=response.read().decode('utf8')
            assert rules==rules_for(identifier),'Human console rules differ'
            assert ('"repair": '+str(repair).lower()) in html,'Diagnosis control setting incorrect'
            console.append(dict(task_id=identifier,repair_enabled=repair,passed=True))
        finally:
            proc.terminate();proc.wait(timeout=10)
    listing=subprocess.check_output([sys.executable,'-B','launcher.py','--list'],cwd=ROOT,env=env,encoding='utf8')
    assert len(listing.splitlines())==20 and 'SF-020' in listing
    boundary=[]
    probe='''
import json,sys
from pathlib import Path
from engine import Factory,LEVEL,DIR
name=sys.argv[1]
rows=json.loads((Path('tasks')/name/'validation.json').read_text('utf8'))['references']['standard']['blueprint']
g=Factory({});g.edit(rows);before=g.score();assert before['passed']
dest=set()
for x,y,k,d in rows:
 dx,dy=DIR[d];dest.add((x+dx,y+dy))
for x,y,d,part in LEVEL['sources']:
 dx,dy=DIR[d];dest.add((x+dx,y+dy))
cell=next((x,y) for x in range(LEVEL['width']) for y in range(LEVEL['height'])
          if (x,y) not in g.fixed and (x,y) not in g.layout and (x,y) not in dest)
g.edit([[*cell,'belt','E']]);after=g.score()
assert not after['passed'] and after['correct']==before['correct'] and after['wrong']==before['wrong']
assert after['changed_cells']==LEVEL['max_changed_cells']+1
print(json.dumps({'task':name,'passed':True,'limit':LEVEL['max_changed_cells'],'tested_changes':after['changed_cells']}))
'''
    for name in ('handover-after-trimming','masked-assembly-jam','four-storey-rate-audit'):
        result=subprocess.check_output([sys.executable,'-B','-c',probe,name],cwd=ROOT,
            env=dict(env,FACTORY_LESSON=name),encoding='utf8')
        boundary.append(json.loads(result))
    result=dict(passed=True,registered=20,roadmap_slots=50,distinct_new_orders=7,checked_links=links,
                console=console,launcher_entries=20,repair_change_boundaries=boundary)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps(result,ensure_ascii=True))


if __name__=='__main__':main()
