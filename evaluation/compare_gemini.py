"""Compare a new Gemini batch with frozen DS and Astra records without changing them."""
import argparse,csv,json
from collections import Counter
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluation.suite import select,read
from evaluation.scorecard import SCORING_POLICY


def index(folders,tasks):
    result={}
    for folder in folders:
        for row in read(folder/'summary.json'):
            if row['task'] not in tasks:continue
            if row['task'] in result:raise ValueError('Duplicate formal task '+row['task'])
            result[row['task']]=(row,read(folder/row['path']/'config.json'))
    assert set(result)==set(tasks)
    return result


def main(root):
    tasks={r['id']:r for r in select()}
    gemini=index([root],tasks)
    ds=index([ROOT/'results/deepseek-1214-auto'],tasks)
    astra=index([ROOT/'results'/name for name in ['astra-v1-auto','astra-xsq-auto','astra-bzz-auto']],tasks)
    rows=[]
    for task,meta in tasks.items():
        g,gc=gemini[task];d,dc=ds[task];a,ac=astra[task]
        assert g['scoring_policy']==d['scoring_policy']==a['scoring_policy']==SCORING_POLICY
        identical=lambda left,right:all(left[k]==right[k] for k in
            ['level_sha256','tool_sha256','operation_cap','action_limit','input_sha256','rules_sha256'])
        rows.append(dict(task=task,name=meta['name'],role=meta['role'],family=meta['family'],
            gemini_pass=g['automatic_pass'],gemini_decision=g['decision'],
            deepseek_pass=d['automatic_pass'],deepseek_decision=d['decision'],
            astra_pass=a['automatic_pass'],astra_decision=a['decision'],
            same_gemini_ds_input=identical(gc,dc),same_gemini_astra_input=identical(gc,ac)))
    with (root/'three-model-comparison.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    totals={name:dict(total=50,passed=sum(r[name+'_pass'] for r in rows),
        decisions=dict(Counter(r[name+'_decision'] for r in rows))) for name in ['gemini','deepseek','astra']}
    totals['same_public_conditions']=dict(gemini_ds=sum(r['same_gemini_ds_input'] for r in rows),
        gemini_astra=sum(r['same_gemini_astra_input'] for r in rows))
    (root/'three-model-summary.json').write_text(json.dumps(totals,ensure_ascii=False,indent=2)+'\n','utf8')
    lines=['# Gemini、DeepSeek与Astra · 50题对照','',
        'Gemini使用用户2026-12-25提供的新代码，DS与Astra使用各自冻结的历史记录。评分策略均为automatic-contract-v1；没有重跑DS或Astra。','',
        '| 模型配置 | 正式题 | 自动通过 | 已交未达标 | 未交卷 |',
        '| --- | ---: | ---: | ---: | ---: |']
    for name,label in [('gemini','Gemini 4 Argon'),('deepseek','DeepSeek V4.1 Flash 1214'),('astra','GPT-6 Astra')]:
        t=totals[name];dec=t['decisions']
        lines.append(f"| {label} | 50 | {t['passed']}/50（{t['passed']/50:.0%}） | {dec.get('failed',0)} | {dec.get('unsubmitted',0)} |")
    same=totals['same_public_conditions']
    lines+=['',f"Gemini与DS的题面、工具、关卡及动作额度摘要全部相同：{same['gemini_ds']}/50题；与Astra全部相同：{same['gemini_astra']}/50题。不同题面与版本不伪装成完全一致的输入。",'',
        '这是整套Agent配置的描述性比较。客户端、提示封装、图像上下文、供应商默认参数和历史题面可能不同，不能把差异全部归因于模型本身。high只表示各接口的请求档位，不代表相同计算量。','',
        '[Gemini完整报告](REPORT.md) · [逐题三模型对照](three-model-comparison.csv) · [结构化汇总](three-model-summary.json)','',
        '| 题号 | 题目 | Gemini | DeepSeek | Astra | G/DS输入同源 | G/Astra输入同源 |',
        '| --- | --- | --- | --- | --- | --- | --- |']
    labels=dict(pass_='通过',failed='未达标',unsubmitted='未交卷')
    label=lambda value:'通过' if value=='pass' else labels.get(value,value)
    for r in rows:
        lines.append(f"| {r['task']} | {r['name']} | {label(r['gemini_decision'])} | {label(r['deepseek_decision'])} | {label(r['astra_decision'])} | {r['same_gemini_ds_input']} | {r['same_gemini_astra_input']} |")
    (root/'THREE-MODEL-COMPARISON.md').write_text('\n'.join(lines)+'\n','utf8')
    print(json.dumps(totals,ensure_ascii=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path)
    main(p.parse_args().root.resolve())
