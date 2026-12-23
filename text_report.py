"""Create an auditable text/csv summary without generating images or calling a model."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import statistics
import subprocess
import sys
import json

from evaluation.scorecard import SCORING_POLICY,configuration,measure,report
from evaluation.suite import BY_ID,INDEPENDENT,NAMES
from text_session import ROOT,sha,save,rows
from text_batch import eligible,read,CANDIDATES

TITLES={'shift-dispatch-v3':'双票连续供货班 V3','shift-dispatch-v4-rebook':'双票连续供货班 · 联检改期'}
GROUPS={'main':'主测','calibration':'校准','diagnostic':'专项诊断','candidate':'调度候选','development':'历史版本'}
LABEL={'pass':'通过','failed':'失败','missing':'缺测','unsubmitted':'未交卷'}


def fmt(v):
    if v is None:
        return '—'
    if isinstance(v,list):
        return '/'.join(str(i) for i in v)
    if isinstance(v,float):
        return f'{v:.1f}'
    return str(v)


def j(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':'))


def shape(code):
    if not code:
        return '无'
    colors={'u':'灰','w':'白','c':'青','y':'黄','r':'红','b':'蓝'}
    types={'C':'圆','S':'星','R':'方'}
    layers=[]
    for i,layer in enumerate(code.split(':'),1):
        sectors=['空' if layer[k]=='-' else colors.get(layer[k+1],layer[k+1])+types.get(layer[k],layer[k])
                 for k in (0,2,4,6)]
        layers.append(f"L{i} ["+' '.join(sectors)+']')
    return ' '.join(layers)


def details(task,f,why):
    a=rows(f/'actions.jsonl')
    events=rows(f/'events.jsonl')
    x=read(f/'result.json')
    cfg=read(f/'config.json')
    name=BY_ID[task]['name'] if task in NAMES else TITLES[task]
    text=[task+'  '+name,'',f"{cfg['agent']}  /  {cfg['model']}  /  {cfg['reasoning']}",
          f"开始 {cfg['created_utc']}    上限 {cfg['operation_cap']} 次，{cfg['timeout_seconds']} 秒",
          '原始输入见 rules.md。以下按事件发生顺序排列。复盘数据由宿主端生成，模型当时收到的是画面和回执。','']
    if task in NAMES:
        text+=['复盘图形按 L1 起由下至上排列。方括号依次为左上、右上、右下、左下。','']
    ordered=[]
    for ev in events:
        t=fmt(ev.get('seconds'))+'s'
        if ev['kind']=='message':
            text.extend([f"  [{t}] "+('最终回复' if ev.get('phase')=='final_answer' else '公开发言'),
                         ev['text'].strip(),''])
        elif ev['kind']=='service_error':
            text.append(f"  [{t}] 服务提示 {ev['message']}")
        elif ev['kind']=='after_lock':
            text.append(f"  [{t}] 锁定后请求未执行  "+j(ev['request']))
        elif ev['kind']=='tool':
            r=a[ev['seq']-1]
            assert r['call_id']==ev['call_id'] and r['seq']==ev['seq'] and ev['op']==r['request'].get('op')
            ordered.append(r['seq'])
            h=r['host']
            text.extend([f"[{r['seq']:02d} · {r['seconds']:.2f}s]  factory  "+j(r['request']),
                         '回执  '+r['feedback']])
            if task in NAMES:
                line=f"复盘  第 {h['order']} 单，第 {h['tick']} 拍，造价 {h['cost']}，现场合格 {h['live_good']}，错品 {h['live_wrong']}"
                if h['delta']:
                    line+=f"，本步实际变动 {len(h['delta'])} 格"
                if 'changed_cells' in h:
                    line+=f"，较交接改 {h['changed_cells']} 格"
                if 'retool_cells' in h:
                    line+=f"，较首单改 {h['retool_cells']} 格"
                text.append(line)
                for note in why.get(str(r['seq']),[]):
                    text.append('复盘核对  '+note)
                for k,title in [('commission_check','首单验收'),('cold','冷启动验收')]:
                    if k not in h: continue
                    c=h[k]
                    line=title+'  合格 '+fmt(c['correct'])+'，错品 '+fmt(c['wrong'])+'，'+('达标' if c['passed'] else '未达标')
                    if 'expected' in c:
                        line+='，预测 '+fmt(c['forecast'])+'，复算 '+fmt(c['expected'])
                    text.append(line)
                if 'last_scored_sample' in h:
                    text.append('计分期末件  '+shape(h['last_scored_sample']))
            else:
                text.append('复盘  '+j(h))
            text.append('')
    if ordered!=list(range(1,len(a)+1)):
        raise ValueError('Missing events: '+task)
    text.extend([f"结束  {x['status']}，正式提交 {'是' if x['submitted'] else '否'}，用时 {x['wall_seconds']} 秒，{len(a)} 次操作",
                 f"核验  {x['verified_frames']} 次操作的回执和图像摘要均已匹配",
                 "用量  "+j(x['usage']),"机器评分  "+j(x['score'])])
    (f/'trace.txt').write_text('\n'.join(text)+'\n','utf8')


def explain(task,folder):
    from evaluation.archive_replay import HISTORICAL_SUITES,run_archived
    suite=read(folder/'config.json').get('suite_version')
    if suite in HISTORICAL_SUITES:
        print(run_archived(suite,'text_report.py',['--explain',task,folder.resolve()]))
        return
    import os,copy
    os.environ['FACTORY_LESSON']=task
    from session import Session
    log=Session()
    found={}
    for r in rows(folder/'actions.jsonl'):
        req=r['request']
        notes=[]
        if req.get('op')=='edit' and r['result'].startswith('Action rejected'):
            try:
                copy.deepcopy(log.game).edit(req['edits'])
            except (ValueError,KeyError,TypeError) as e:
                notes.append('编辑拒绝原因（离线重算）  '+str(e))
        before=log.game.target
        reply=log.act(req,render_image=False)
        g=log.game
        assert reply['message']==r['result']
        if r['seq']==1 or g.target!=before:
            notes.append('当前目标  '+shape(g.target))
        if req.get('op') in ('observe','inspect','step') and g.deliveries:
            notes.append('现场末件 第 '+str(g.deliveries[-1][0])+' 拍  '+shape(g.deliveries[-1][1]))
        if req.get('op')=='inspect' and r['result']=='OK':
            cell=(req['x'],req['y'])
            if cell in g.sources:
                direction,material=g.sources[cell]
                notes.append(f'供料口 {direction}  '+shape(material))
            elif cell==g.hub:
                notes.append('交付口')
            elif cell in g.layout:
                dev,direction=g.layout[cell]
                notes.append(f'{dev} {direction}  后方或主输入 '+shape(g.inbox.get((cell,0)))+
                    '  侧输入 '+shape(g.inbox.get((cell,1)))+'  输出 '+shape(g.out.get(cell,(None,None))[1]))
            else:
                notes.append('障碍格' if cell in g.fixed else '空格')
        if notes:
            found[str(r['seq'])]=notes
    print(j(found))


def collect(root,task,audit=False,role=None):
    ref=eligible(root,task)
    meta=BY_ID[task]
    item=dict(task=task,name=meta['name'],role=role or meta['role'],family=meta['family'],level=meta['difficulty'])
    if not ref:
        return dict(**item,decision='missing')
    cfg=read(ref/'config.json')
    x=read(ref/'result.json')
    a=rows(ref/'actions.jsonl')
    events=rows(ref/'events.jsonl')
    usage=x['usage']
    score=x['score'] or {}
    if audit:
        subprocess.check_output([sys.executable,'-B','-X','utf8','text_session.py',task,str(ref)])
    if cfg['model']!=x['model'] or cfg['agent']!=x['agent'] or cfg['reasoning']!=x['thinking']:
        raise ValueError('Model or agent mismatch: '+task)
    if x['submitted'] and not a[-1]['closed']:
        raise ValueError(task)
    if x['actions']!=len(a) or x['verified_frames']!=len(a) or len(a)>cfg['operation_cap']:
        raise ValueError('Action or observation mismatch: '+task)
    if task in NAMES or task in INDEPENDENT:
        m=measure(task,ref)
        save(ref/'metrics.json',m)
    else:
        passed=bool(x['submitted'] and score.get('passed'))
        m=dict(strict_pass=passed,automatic_pass=passed,scoring_policy=SCORING_POLICY)
        save(ref/'metrics.json',m)
    if not x['submitted']: decision='unsubmitted'
    else: decision='pass' if m['strict_pass'] else 'failed'
    why={}
    if task in NAMES:
        why=json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8',__file__,'--explain',task,str(ref)]))
    details(task,ref,why)
    tested=[r for r in a if r['request']['op']=='test' and 'cold' in r['host']]
    com=[r['host']['commission_check'] for r in a if r['result']=='OK' and 'commission_check' in r['host']]
    first=next((r['seq'] for r in a if r['host'].get('cold',{}).get('passed')),None)
    op=x['ops']
    opening=[]
    for rec in a:
        if rec['request'].get('op')!='observe':
            break
        opening.append(rec['image_sha256'])
    duplicate=len(opening)-len(set(opening))
    inspection=sum(e.get('kind')=='service_error' and bool(e.get('retry')) and e['seconds']<x['first_action_seconds']
                   for e in events if x['first_action_seconds'] is not None)
    return dict(**item,decision=decision,scoring_policy=SCORING_POLICY,automatic_pass=m['automatic_pass'],
        diagnosis_review_required=False,path=ref.relative_to(root).as_posix(),machine_pass=x['submitted'] and score.get('passed',False),
        status=x['status'],submitted=x['submitted'],actions=len(a),cap=cfg['operation_cap'],invalid=x['invalid'],
        observe=op.get('observe',0),initial_observes=len(opening),repeated_initial=duplicate,early_reconnects=inspection,
        inspect=op.get('inspect',0),edits=op.get('edit',0),
        edit_rows=sum(len(r['request'].get('edits',[]) or []) for r in a if isinstance(r['request'].get('edits'),list)),
        tests=op.get('test',0),reset=op.get('reset',0),commission=op.get('commission',0),
        first_test=bool(tested[0]['host']['cold']['passed']) if tested else None,first_pass_step=first,
        first_order=com[-1]['correct'] if com else None,good=score.get('correct'),wrong=score.get('wrong'),
        cost=score.get('cost'),changed=score.get('changed_cells'),efficiency=score.get('good_per_100_ticks_per_cost'),
        structure=m.get('structure'),window_success=m.get('window_success'),quality=m.get('quality'),
        first_placement=m.get('first_complete'),upgrade=m.get('optimal_install'),forecast_hits=m.get('forecast_hits'),
        forecast_n=m.get('forecast_items'),failures=m.get('failure_types'),elapsed=x['wall_seconds'],
        to_first=x.get('first_action_seconds'),to_submit=x.get('submit_seconds'),tool_ms=round(sum(r['tool_ms'] for r in a),2),
        reconnects=sum(e['kind']=='service_error' and bool(e.get('retry')) for e in events),
        input=usage.get('inputTokens'),cache=usage.get('cachedInputTokens'),output=usage.get('outputTokens'),
        reasoning=usage.get('reasoningOutputTokens'),total=usage.get('totalTokens'),verified=x['verified_frames'],
        model=x['model'],agent=x['agent'],config_sha256=m.get('config_sha256'))


def scoped_report(root,plan):
    """Use the official scorer but only count tasks in this frozen batch."""
    full=report(root/'active.json')
    tasks=[dict(r,role=plan['tasks'][r['task']]) for r in full['tasks']
           if plan['tasks'].get(r['task']) in ('main','calibration')]
    counts={}
    for role in ('main','calibration'):
        group=[r for r in tasks if r['role']==role]
        statuses=Counter(r['status'] for r in group)
        scored=statuses['passed']+statuses['failed']+statuses['unsubmitted']
        failures=Counter(tag for row in group for tag in row.get('failure_types',[]))
        counts[role]=dict(failure_types=dict(failures),total=len(group),scored=scored,counts=dict(statuses),
                          strict_rate=statuses['passed']/scored if scored and scored==len(group) else None)
    return dict(scoring_policy=SCORING_POLICY,summary=counts,tasks=tasks)


def write_report(root,audit=False):
    plan=read(root/'plan.json')
    order=[t for t in [*NAMES,*CANDIDATES] if t in plan['tasks']]
    if set(order)!=set(plan['tasks']):
        raise ValueError('Unknown task in plan')
    # Validate every task before collect() writes metrics or regenerates traces.
    # Independent dispatch is a full member of the same experiment.
    fingerprints=set()
    for task in order:
        ref=eligible(root,task)
        if not ref:
            continue
        cfg,x=read(ref/'config.json'),read(ref/'result.json')
        if (cfg['model']!=plan['model'] or x['model']!=plan['model']
                or plan.get('cli') and (cfg['agent']!=plan['cli'] or x['agent']!=plan['cli'])):
            raise ValueError('Mixed configurations: '+task)
        if (cfg['reasoning']!=x['thinking']
                or plan.get('effort') is not None and cfg['reasoning']!=plan['effort']):
            raise ValueError('Reasoning configuration differs: '+task)
        fingerprints.add(configuration(task,ref,x)['config_sha256'])
    if len(fingerprints)>1:
        raise ValueError('Mixed configurations: use separate reports')
    data=[collect(root,t,audit,role=plan['tasks'][t]) for t in order]
    done=[d for d in data if d['decision']!='missing']
    if not done:
        return
    save(root/'summary.json',data)
    fields=list(dict.fromkeys(k for d in data for k in d))
    with (root/'results.csv').open('w',encoding='utf-8-sig',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=fields)
        w.writeheader()
        for d in data:
            w.writerow({k:j(v) if isinstance(v,list) else v for k,v in d.items()})
    active=[dict(task=d['task'],folder=d['path']) for d in done if d['role'] in ('main','calibration')]
    save(root/'active.json',active)
    if audit:
        save(root/'official.json',scoped_report(root,plan))
    header=[f"# FactoryReason · {plan['model']} · {len(data)} 个独立会话",
            '',f"{done[0]['agent']} · {plan['effort']} · {plan['protocol']} · 每题首次有效运行",
            '',f'统一自动评分：`{SCORING_POLICY}`。正式提交并经模拟器复算满足全部客观合同才通过；诊断说明仅作分析，不需要人工评分。',
            '','[运行与核验](../../evaluation/protocol-use.md) · [逐题数据](results.csv) · [配置清单](plan.json) · [批次记录](batch.jsonl)'+(' · [维修核对表](REPAIRS.md)' if (root/'REPAIRS.md').is_file() else ''),
            '', '## 结果分组','',
            '| 题组 | 已复判 / 计划 | 自动通过 | 已交未达标 | 未交卷 | 动作中位数 | 耗时中位数（秒） |',
            '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for role,title in GROUPS.items():
        items=[d for d in done if d['role']==role]
        n=len(items)
        total=sum(d['role']==role for d in data)
        if not total: continue
        ok=sum(d['machine_pass'] for d in items)
        failed=sum(d['decision']=='failed' for d in items)
        unsubmitted=sum(d['decision']=='unsubmitted' for d in items)
        med=lambda k:fmt(statistics.median(d[k] for d in items)) if n else '—'
        m=f"{ok}/{n} ({ok/n:.1%})" if n else '—'
        header.append(f"| {title} | {n}/{total} | {m} | {failed} | {unsubmitted} | {med('actions')} | {med('elapsed')} |")
    header.extend(['','所有题使用同一自动判分原则。各题原有的产量、错品、成本、改动、预测和调度约束不变。未交卷不通过，缺测单列；不会生成待人工评阅状态。'])
    main=[d for d in done if d['role']=='main']
    if main:
        header.extend(['','## 主测分层','',
            '| 分组 | 自动通过 | 首次试车达标 / 做过试车 | 无效调用 / 调用 | 耗时中位数（秒） |',
            '| --- | ---: | ---: | ---: | ---: |'])
        for key,name,label in [('family','construction','构建'),('family','retrofit','技改'),
                              ('family','repair','维修'),('family','dispatch','供料调度'),
                              *[('level',k,k) for k in ['L2','L3','L4']]]:
            sub=[d for d in main if d[key]==name]
            if not sub: continue
            tr=[d['first_test'] for d in sub if d['first_test'] is not None and d['family'] in ('construction','dispatch')]
            ratio=f'{sum(tr)}/{len(tr)}' if tr else '—'
            header.append(f"| {label} | {sum(d['machine_pass'] for d in sub)}/{len(sub)} | {ratio} | "
                          f"{sum(d['invalid'] for d in sub)}/{sum(d['actions'] for d in sub)} | {statistics.median(d['elapsed'] for d in sub):.1f} |")
        header+=['','题型和等级分别对同一批主测题分组，不能相加。首次试车仅统计做过冷测的构建与供料调度题，换单只看第一次冷测当时的订单。']
        for label,k in [('技改预测','forecast_n'),('首摆','first_placement')]:
            selected=[d for d in (main if k=='forecast_n' else done) if d[k] is not None and d['role']!='diagnostic']
            if not selected: continue
            if k=='forecast_n':
                header+=['',f"技改选点达标 {sum(d['upgrade'] for d in selected)}/{len(selected)} 题。预测命中 "
                            f"{sum(d['forecast_hits'] for d in selected)}/{sum(d['forecast_n'] for d in selected)} 项。"]
            else:
                header+=['',f"基础校准首次建成的布局同时满足位置、设备和出口要求的有 {sum(d[k] for d in selected)}/{len(selected)} 题。"]
    header.extend(['',
        '## 逐题记录','',
        '题号链接到文本轨迹。分窗件数在换单题中取最终订单。缓存属于输入的一部分，推理属于输出的一部分。','',
        '| 题号 | 题目 | 分级 | 判定 | 合格 | 错品 | 调用 | 无效 | 秒 | 输入 | 缓存 | 输出 | 总 token |',
        '| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |'])
    for d in data:
        ident=d['task']
        if 'path' in d:
            ident=f"[{ident}]({d['path']}/trace.txt)"
        values=[ident,d['name'],d['level'],LABEL[d['decision']],*[fmt(d.get(k)) for k in
                ('good','wrong','actions','invalid','elapsed','input','cache','output','total')]]
        header.append('| '+' | '.join(values)+' |')
    header+=['','## 用量与检查','']
    for k,title in [('actions','工具调用'),('verified','重放匹配'),('input','输入 token'),('cache','缓存输入 token'),
                    ('output','输出 token'),('reasoning','推理 token'),('total','总 token')]:
        vals=[d[k] for d in done if d[k] is not None]
        header.append(f"- {title}合计 {sum(vals):,}，覆盖 {len(vals)} / {len(done)} 次有效运行。")
    header+=['',f"{sum(d['early_reconnects']>0 for d in done)} 次会话在首次工具调用前出现服务重连提示。"
             f"开场连续观察中有 {sum(d['repeated_initial'] for d in done)} 次返回已见过的同一画面。"
             "所有实际调用均保留并计入操作次数。重连和重复观察的原因无法仅凭这些记录确定。"]
    if (root/'REVIEW-NOTES.md').exists():
        header+=['','[维修题证据初核](REVIEW-NOTES.md) · [单格回退结果](repair-controls.json)']
    for d in done:
        if d['task'] in NAMES:
            continue
        s=read(root/d['path']/'result.json')['score']
        header+=['',f"## {d['name']}",'']
        if (root/d['path']/'independent-audit.json').exists():
            header+=[f"[独立验收数据]({d['path']}/independent-audit.json)",'']
        if 'good_at_destination' in s:
            header+=[f"正确交付 {s['good_at_destination']} 件，最优 {s['optimal']} 件，错品 {s['wrong']} 件，错投 {s['misrouted']} 件。"]
        else:
            header+=[f"初始两案保供 {fmt(s.get('guaranteed'))} 件，最优 {fmt(s.get('optimal'))} 件。"]
            for quote,b in s.get('quotes',{}).items():
                header+=[f"- {quote} 可行性 {'通过' if b['valid'] else '未通过'}，保供 {fmt(b['guaranteed'])} 件，"
                         f"最优 {fmt(b['optimal'])} 件。改签 {fmt(b['changes'])} 行，最少 {fmt(b['least_changes'])} 行。"]
    header.append('')
    (root/'REPORT.md').write_text('\n'.join(header),'utf8')
    print('\n'.join(header[8:14]))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--audit',action='store_true')
    parser.add_argument('--explain')
    opt=parser.parse_args()
    if opt.explain:
        explain(opt.explain,opt.folder)
    else:
        write_report(opt.folder.resolve(),opt.audit)
