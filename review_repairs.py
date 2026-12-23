"""Reviewer packet. Test actual repairs by reverting each changed cell in isolation."""
import json
import os
from pathlib import Path
import sys
import subprocess
from evaluation.suite import select
from text_session import rows,save
from text_batch import eligible,read


def simulate(task,folder):
    from evaluation.archive_replay import HISTORICAL_SUITES,run_archived
    config=read(folder/'config.json') if (folder/'config.json').exists() else {}
    if config.get('suite_version') in HISTORICAL_SUITES:
        return json.loads(run_archived(config['suite_version'],'review_repairs.py',[folder.resolve(),task]))
    os.environ['FACTORY_LESSON']=task
    from session import Session
    from engine import Factory,SAVED_LAYOUT
    final=Session.audit(rows(folder/'actions.jsonl'))
    if not final.closed:
        return None
    layout=final.game.layout
    control=Factory().score()
    effects=[]
    for cell in sorted(layout.keys()|SAVED_LAYOUT.keys()):
        if layout.get(cell)==SAVED_LAYOUT.get(cell):
            continue
        old=SAVED_LAYOUT.get(cell)
        game=Factory(layout)
        change=[*cell,*(old or ('remove',))]
        row=dict(cell=cell,original=old,submitted=layout.get(cell))
        try:
            game.edit([change])
            row['score']=game.score()
        except ValueError as e:
            row['unavailable']=str(e)
        effects.append(row)
    assert final.final_score()==read(folder/'result.json')['score']
    assert len(effects)==final.final_score()['changed_cells']
    return dict(baseline=control,final=final.final_score(),single_reversions=effects)


def perwindow(c):
    def compact(xs):
        return str(xs[0]) if len(set(xs))==1 else '/'.join(map(str,xs))
    return compact(c['correct'])+' 合格，'+compact(c['wrong'])+' 错品'


def packet(root):
    data={}
    text=['# 维修自动验收与回退分析','','每题列出 Agent 在 submit 中提交的可选说明、实际试车和独立的单格回退结果。'
        '每次回退均从最终布局开始，仅把指定格子恢复到交接状态，其余格子不动，然后重新冷启动。'
        '回退试验由评测端事后执行，不能视作 Agent 现场做过的实验。三窗数据相同时只列单窗件数。','',
        '核对时参考 [SF-010 细则](../../repairs/shift-change/validation.md)与'
        '[其余维修题依据](../../tasks/REPAIR_ANSWER_KEYS.md)。允许效果相同的替代布局。'
        '通过与否完全由模拟器客观合同决定。说明与单格回退仅作分析材料，不设置人工分数或待评门槛。','']
    for meta in select('active',family='repair'):
        task=meta['id']
        f=eligible(root,task)
        if not f or not read(f/'result.json')['submitted']:
            continue
        d=json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8',__file__,str(f),task]))
        data[task]=d
        a=rows(f/'actions.jsonl')
        text.extend([f"## [{task} {meta['name']}]({f.relative_to(root).as_posix()}/trace.txt)",'',
            f"交接冷测每窗 {perwindow(d['baseline'])}。最终每窗 {perwindow(d['final'])}，"
            f"改动 {len(d['single_reversions'])} 格，成本 {d['final']['cost']}。",'',
            '### 可选分析说明','',*['> '+line for line in str(a[-1]['request'].get('diagnosis') or '未附说明；不影响自动判分。').splitlines()],'',
            '### 当次操作证据',''])
        for r in a:
            op=r['request']['op']
            if op=='inspect':
                text.append(f"- 第 {r['seq']} 步检查 ({r['request'].get('x')},{r['request'].get('y')})，回执 {r['result']}。")
            if op=='test' and 'cold' in r['host']:
                text.append(f"- 第 {r['seq']} 步冷测每窗 {perwindow(r['host']['cold'])}。")
            if op=='edit':
                text.append(f"- 第 {r['seq']} 步编辑，实际改变 {len(r['host']['delta'])} 格，回执 {r['result']}。")
        text.extend(['','### 评分端单格回退','','| 坐标 | 原设备 | 提交设备 | 仅恢复此格的每窗结果 |',
                     '| --- | --- | --- | --- |'])
        for x in d['single_reversions']:
            machine=lambda v:' '.join(v) if v else '空'
            result=perwindow(x['score']) if 'score' in x else x['unavailable']
            text.append(f"| {tuple(x['cell'])} | {machine(x['original'])} | {machine(x['submitted'])} | {result} |")
        text.append('')
    save(root/'repair-controls.json',data)
    (root/'REPAIRS.md').write_text('\n'.join(text).rstrip()+'\n','utf8',newline='\n')
    print(len(data),'repairs,',sum(len(d['single_reversions']) for d in data.values()),'single-cell controls')


if __name__=='__main__':
    if len(sys.argv)==3:
        print(json.dumps(simulate(sys.argv[2],Path(sys.argv[1]))))
    else:
        packet(Path(sys.argv[1]).resolve())
