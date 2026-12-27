"""Recreate the tables and vector figures from the current repository or a frozen submission folder."""
import csv,json,sys,statistics
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE.parents[1]
out=HERE/'figures'
out.mkdir(exist_ok=True)
def load(k):return list(csv.DictReader((ROOT/'results'/k).open(encoding='utf-8-sig')))
def put(n,ls):(out/(n+'.tex')).write_bytes(('\n'.join(ls)+'\n').encode())
def line(*fields):return ' & '.join(map(str,fields))+r' \\'
def task(t):return 'V4' if t.startswith('shift') else t[-3:]
CONFIG={'astra':'Astra','gemini':'Gemini','deepseek':'DeepSeek'}
fam={'basic':'校准','construction':'构建','repair':'维修','retrofit':'技改','dispatch':'调度'}

def current_data(root):
    catalog={r['id']:r for r in json.loads((root/'evaluation/catalog.json').read_text('utf-8'))
             if r['role'] in {'calibration','main'}}
    assert len(catalog)==50
    allrows=[]
    with (root/'results/combined.csv').open(encoding='utf-8-sig',newline='') as file:
        for row in csv.DictReader(file):
            if row['in_formal_suite']!='True' or row['task'] not in catalog:
                continue
            agent=('astra' if row['batch'].startswith('astra-') else
                   'deepseek' if row['batch']=='deepseek-1214-auto' else None)
            if agent is None:
                continue
            allrows.append(dict(task=row['task'],agent=agent,name=row['name'],role=row['role'],
                family=row['family'],level=row['level'],decision=row['decision'],actions=int(row['actions']),
                invalid=int(row['invalid']),seconds=float(row['elapsed']),input_tokens=int(row['input'] or 0),
                output_tokens=int(row['output'] or 0),total_tokens=int(row['total'] or 0),
                first_test=row['first_test'],selected=row['upgrade'],hits=row['forecast_hits'],
                items=row['forecast_n'],trace='results/'+row['trace']))
    gemini=json.loads((root/'results/gemini-4-argon/summary.json').read_text('utf-8'))
    for row in gemini:
        assert row['task'] in catalog
        allrows.append(dict(task=row['task'],agent='gemini',name=row['name'],role=row['role'],
            family=row['family'],level=row['level'],decision=row['decision'],actions=int(row['actions']),
            invalid=int(row['invalid']),seconds=float(row['elapsed']),input_tokens=int(row['input'] or 0),
            output_tokens=int(row['output'] or 0),total_tokens=int(row['total'] or 0),
            first_test='' if row['first_test'] is None else str(bool(row['first_test'])),
            selected='' if row['upgrade'] is None else str(bool(row['upgrade'])),
            hits='' if row['forecast_hits'] is None else str(row['forecast_hits']),
            items='' if row['forecast_n'] is None else str(row['forecast_n']),
            trace=f"results/gemini-4-argon/{row['path']}/trace.txt"))
    for agent in CONFIG:
        assert sum(row['agent']==agent for row in allrows)==50
    index_by_task={(row['task'],row['agent']):row for row in allrows}
    pairs=[]
    for ident,meta in catalog.items():
        pair=dict(task=ident,name=meta['name'],family=meta['family'],level=meta['difficulty'])
        for agent in CONFIG:
            pair[agent]=index_by_task[ident,agent]['decision']
        pairs.append(pair)
    return allrows,pairs

CURRENT=(ROOT/'evaluation/catalog.json').is_file() and (ROOT/'results/gemini-4-argon/summary.json').is_file()
if CURRENT:
    allrows,pairs=current_data(ROOT)
    sf049=None
else:
    allrows=load('sessions.csv')
    pairs=load('comparison.csv')
    sf049=ROOT/'benchmark/inputs/SF-049/initial.png'
R={(r['task'],r['agent']):r for r in allrows}
assert len(pairs)==50 and len(R)==150
by={k:[r for r in allrows if r['agent']==k] for k in CONFIG}
sub=lambda g,f:[r for r in g if f(r)]
passed=lambda g:sum(r['decision']=='pass' for r in g)
def rate(g):
    return f"{passed(g)}/{len(g)}"+r'（'+f"{passed(g)/len(g)*100:.1f}"+r'\%）'
tab=[]
for col,keys in [('family',fam),('level',{f'L{k}':f'L{k}' for k in range(1,5)}),('role',{'main':'主测合计'})]:
    for k,n in keys.items():
        sel={a:[r for r in by[a] if r[col]==k] for a in CONFIG}
        tab.append(line(n,len(sel['astra']),*[rate(sel[a]) for a in CONFIG]))
    tab.append(r'\midrule')
tab.append(line(r'\textbf{全部}',50,*[r'\textbf{'+rate(by[a])+'}' for a in CONFIG]))
put('family',tab)
tab=[]
for k,n in fam.items():
 g=[x for x in pairs if x['family']==k]
 tab.append(line(n,*[sum(r['level']==lvl for r in g) or '—' for lvl in ['L1','L2','L3','L4']],len(g),
    dict(basic='辨认接口、设备与朝向',construction='按目标层序布线，处理换单',repair='在限改格数内恢复合格交付',
    retrofit='选定设备并预测独立干预结果',dispatch='安排产能、变更时点与发运计划')[k]))
put('coverage',tab)
tab=[]
for a,title in CONFIG.items():
 g=by[a]
 def s(k):return sum(int(r[k]) for r in g)
 def med(k):return statistics.median(float(r[k]) for r in g)
 tab.append(line(title,f"{s('actions'):,}",s('invalid'),f"{med('actions'):g}",f"{med('seconds'):.1f}",
    f"{s('input_tokens'):,}",f"{s('output_tokens'):,}",f"{s('total_tokens'):,}"))
put('usage',tab)
tab=[]
for a,title in CONFIG.items():
 g=by[a]
 c=[r for r in g if r['family']=='construction']
 used=[r for r in c if r['first_test']!='']
 wrong=[r for r in used if r['first_test']=='False']
 t=[r for r in g if r['family']=='retrofit' and r['decision']!='unsubmitted']
 tab.append(line(title,f"{len(used)-len(wrong)}/{len(used)}",len(c)-len(used),f"{passed(wrong)}/{len(wrong)}" if wrong else '—',
   f"{sum(r['selected']=='True' for r in t)}/{len(t)}",f"{sum(int(r['hits']) for r in t)}/{sum(int(r['items']) for r in t)}",f"{passed(t)}/11"))
put('process',tab)
# Only tasks on which at least one run did not pass; retain every outcome including length stops.
subset=[p for p in pairs if any(p[a]!='pass' for a in CONFIG)]
assert len(subset)==14
fig=[r'\begin{tikzpicture}[x=1mm,y=1mm,font=\sfont]']
for j,p in enumerate(subset):
    x=24+j*10.15
    fig.append(fr'\node at ({x:.2f},0) {{{task(p["task"])}}};')
    for i,(a,n) in enumerate(CONFIG.items()):
        color,label={'pass':('Light','过'),'failed':('Navy',r'\color{white}\bfseries 错'),'unsubmitted':('Ash','未')}[p[a]]
        if not j:fig.append(fr'\node[anchor=west] at (0,{-6-i*7}) {{{n}}};')
        fig.append(fr'\node[fill={color},minimum width=9.55mm,minimum height=6.45mm,inner sep=0pt] at ({x:.2f},{-6-i*7}) {{{label}}};')
fig.append(r'\end{tikzpicture}')
put('matrix',fig)
# Empirical CDF on all tasks. Coordinates are piecewise-constant, with steps at the data points.
fig=[r'\begin{tikzpicture}[x=1mm,y=1mm,font=\sfont]']
styles=['Navy,solid','Teal,dashed','Char,densely dotted']
for i,lab in enumerate(CONFIG.values()):
    x=42+31*i
    fig.append(fr'\draw[very thick,{styles[i]}] ({x},45) -- ({x+8},45); \node[anchor=west] at ({x+9},45) {{{lab}}};')
for ix,(key,limit,xticks,title) in enumerate([('actions',100,[0,20,40,60,80,100],'操作次数'),('seconds',1500,[0,300,600,900,1200,1500],'会话耗时（秒）')]):
    off=9+ix*82
    fig.append(fr'\begin{{scope}}[shift={{({off},0)}}]')
    for h in [0,25,50,75,100]:
        y=h*.36
        fig.append(fr'\draw[Grid] (0,{y}) -- (67,{y}); \node[anchor=east,font=\tinyfont] at (0,{y}) {{{h}\%}};')
    for tick in xticks:fig.append(fr'\node[anchor=north,font=\tinyfont] at ({67*tick/limit},0) {{{tick}}};')
    fig.append(fr'\node at (33.5,-8) {{{title}}};')
    for i,a in enumerate(CONFIG):
        g=sorted(float(r[key]) for r in by[a])
        coords='(0,0)'
        for j,v in enumerate(g):
            assert v<=limit
            coords+=f' -| ({67*v/limit:.3f},{36*(j+1)/len(g):.2f})'
        fig.append(r'\draw['+styles[i]+r',line width=1.05pt] '+coords+r' -- (67,36);')
    fig.append(r'\end{scope}')
fig.append(r'\end{tikzpicture}')
put('cdf',fig)
# Appendix
tab=[]
for j,p in enumerate(pairs):
    id=p['task']
    fields=[task(id),p['name'] if not id.startswith('shift') else '双票连续供货班',fam[p['family']],p['level']]
    for a in CONFIG:
        r=R[id,a]
        fields.extend([{'pass':'过','failed':r'\bad{错}','unsubmitted':r'\bad{未}'}[r['decision']],r['actions'],f"{float(r['seconds']):.0f}"])
    if j and j%5==0:tab.append(r'\arrayrulecolor{Grid}\midrule[.3pt]\arrayrulecolor{black}')
    tab.append(line(*fields))
put('appendix',tab)
if sf049 is None:
    assert (out/'SF-049.png').is_file()
else:
    (out/'SF-049.png').write_bytes(sf049.read_bytes())

# Overall ability and efficiency. Keep all tasks, including sessions without a submission.
# The order's intervention count is fixed even when no prediction vector was submitted.
dual={'SF-013','SF-042','SF-043','SF-044','SF-045'}
def skill(x):
    if x['family']!='retrofit': return x['family']
    return 'pair' if x['task'] in dual else 'single'
labels=['basic','construction','repair','single','pair','dispatch']
def outcome(g):
    c=Counter(x['decision'] for x in g)
    return r'\,/\,'.join(str(c[k]) for k in ('pass','failed','unsubmitted'))
profiles=[]
efficient=[]
for a,title in CONFIG.items():
    g=by[a]
    groups=[[x for x in g if skill(x)==k] for k in labels]
    assert [len(sub) for sub in groups]==[3,22,10,6,5,4] and len(g)==50
    assert all(x['items']==('6' if skill(x)=='pair' else '3') for x in g if x['family']=='retrofit' and x['decision']!='unsubmitted')
    profiles.append(line(title,*[outcome(sub) for sub in groups],r'\textbf{'+outcome(g)+'}'))
    winners=[x for x in g if x['decision']=='pass']
    within_actions=lambda row: int(row['actions'])<=10
    within_time=lambda row: float(row['seconds'])<=300
    cols=[sum(within_actions(x) for x in winners),sum(within_time(x) for x in winners),
          sum(within_actions(x) and within_time(x) for x in winners),sum(int(x['invalid'])==0 for x in winners)]
    efficient.append(line(title,*[f'{n}（{2*n}'+r'\%）' for n in cols]))
put('profiles',profiles)
put('efficiency',efficient)

# Operation mix is obtained from the recorded actions for all 150 sessions.
tab=[]
for a,title in CONFIG.items():
    ops=Counter()
    for row in by[a]:
        path=(ROOT/row['trace']).with_name('actions.jsonl')
        actions=[json.loads(s)['request']['op'] for s in path.read_text('utf8').splitlines() if s]
        assert len(actions)==int(row['actions'])
        ops.update(actions)
    main=[ops[op] for op in ('observe','inspect','edit','test','step','submit')]
    total=sum(ops.values())
    tab.append(line(title,*main,total-sum(main),f"{total:,}"))
put('operations',tab)
