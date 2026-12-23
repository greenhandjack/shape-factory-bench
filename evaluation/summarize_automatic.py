"""Publish the same automatic scoring policy for both historical agents."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluation.scorecard import SCORING_POLICY
from evaluation.suite import read


def main():
    results=ROOT/'results'
    batches={name:read(results/name/'summary.json') for name in
             ['astra-v1-auto','astra-xsq-auto','deepseek-1214-auto']}
    for name,cards in batches.items():
        delta=read(results/name/'policy-delta.json')
        assert delta['original_files_unchanged'] and delta['new_model_calls']==0
        assert all(r['scoring_policy']==SCORING_POLICY and r['decision']!='pending' for r in cards)
    ds={r['task']:r for r in batches['deepseek-1214-auto']}
    plan=read(results/'deepseek-1214-auto/plan.json')['tasks']
    astra={r['task']:r for name in ['astra-v1-auto','astra-xsq-auto'] for r in batches[name]
           if r['task'] in plan}
    assert len(ds)==50 and len(astra)==44
    comparison=[]
    for task,role in plan.items():
        current=ds[task];old=astra.get(task)
        comparison.append(dict(task=task,name=current['name'],role=role,
            deepseek_auto_pass=current['automatic_pass'],deepseek_decision=current['decision'],
            astra_present=old is not None,astra_auto_pass=old['automatic_pass'] if old else None,
            astra_decision=old['decision'] if old else 'not_measured'))
    with (results/'automatic-comparison.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(comparison[0]));writer.writeheader();writer.writerows(comparison)
    combined=[]
    for name,cards in batches.items():
        for card in cards:combined.append(dict(batch=name,**card))
    original_combined=results/'combined.csv'
    backup=results/'combined.astra-original.csv'
    if original_combined.exists() and not backup.exists():backup.write_bytes(original_combined.read_bytes())
    fields=list(dict.fromkeys(k for row in combined for k in row))
    with original_combined.open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=fields);writer.writeheader()
        writer.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()} for row in combined)
    count=lambda items,key:sum(bool(r[key]) for r in items)
    common=[r for r in comparison if r['astra_present']]
    repair_ds=[r for r in ds.values() if r['family']=='repair']
    repair_astra=[r for r in astra.values() if r['family']=='repair']
    main_ds=[r for r in ds.values() if r['role']=='main']
    calibration=[r for r in ds.values() if r['role']=='calibration']
    summary=dict(scoring_policy=SCORING_POLICY,new_model_calls=0,
        deepseek=dict(total=50,passed=count(comparison,'deepseek_auto_pass'),
                      decisions=dict(Counter(r['deepseek_decision'] for r in comparison))),
        astra_current_coverage=dict(total=44,passed=count(common,'astra_auto_pass')),
        common=dict(total=44,deepseek_passed=count(common,'deepseek_auto_pass'),astra_passed=count(common,'astra_auto_pass')),
        batches={name:read(results/name/'policy-delta.json') for name in batches})
    (results/'automatic-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n','utf8')
    text=['# FactoryReason · 统一自动评分结果','',
          f'当前策略 **{SCORING_POLICY}**：全部题目正式提交并满足模拟器客观合同即通过。诊断文字可选，不计分、不需要人工阅卷。',
          '本页为既有轨迹的离线重新评分，未发起新的模型调用；各题原有产量、质量、成本、改动、预测与调度约束不变。','',
          '| 当前题单范围 | DeepSeek 1214 | Astra |','| --- | ---: | ---: |',
          f"| 全部{len(ds)}题 | {summary['deepseek']['passed']}/{len(ds)}（{summary['deepseek']['passed']/len(ds):.0%}） | 有实测{len(astra)}题，通过{summary['astra_current_coverage']['passed']}题；另{len(ds)-len(astra)}题未测 |",
          f"| 共同44题 | {summary['common']['deepseek_passed']}/44 | {summary['common']['astra_passed']}/44 |",'',
          f"DeepSeek的{len(ds)}题中，{summary['deepseek']['passed']}题通过，{summary['deepseek']['decisions'].get('failed',0)}题交卷后未达标，{summary['deepseek']['decisions'].get('unsubmitted',0)}题未交卷（结束原因见原始事件及length证据）。维修题通过{count(repair_ds,'automatic_pass')}/{len(repair_ds)}，已包含在总通过数中，不重复加分。主测{count(main_ds,'automatic_pass')}/{len(main_ds)}，校准{count(calibration,'automatic_pass')}/{len(calibration)}。",
          f"Astra原有维修题通过{count(repair_astra,'automatic_pass')}/{len(repair_astra)}；SF-049为新增题，Astra尚未测。当前{len(common)}道共同题包含转正V4，旧V3不重复计入。",'',
          '## 报告与复现','',
          '- [DeepSeek完整50题自动报告](deepseek-1214-auto/REPORT.md) · [逐题数据](deepseek-1214-auto/results.csv)',
          '- [Astra首批自动报告](astra-v1-auto/REPORT.md) · [Astra增补自动报告](astra-xsq-auto/REPORT.md)',
          '- [共同题逐题对照](automatic-comparison.csv) · [全部实验记录CSV](combined.csv) · [结构化汇总](automatic-summary.json)',
          '- [评分策略与迁移说明](../evaluation/automatic-scoring.md) · [作业提交缺口](../SUBMISSION_CHECKLIST.md)',
          '- [length的65,536-token证据](deepseek-1214-auto/LENGTH-LIMITS.md)',
          '- [代表案例分析素材（原实验口径）](deepseek-1214-original/FINDINGS.md)：其中人工待评属于旧口径，当前结果以本页自动报告为准。','',
          'API客户端、提示封装、渲染与上下文管理不同，因此Astra与DeepSeek是描述性Agent配置对照，不是只改变模型的受控消融。37/50是模型通过率，不是课程分数。','',
          '## 原始实验归档','',
          '- [Astra原始结果说明](README.astra-original.md) · [原首批报告](astra-v1/REPORT.md) · [原增补报告](astra-xsq/REPORT.md)',
          '- [DeepSeek原始50题报告](deepseek-1214-original/REPORT.md)；初轮API/1.0中断记录按用户要求仅本地保留，不纳入本交付包。',
          '原始记录不改写。旧报告中的诊断待评和严格通过是当时的评分规则；新版把说明移到分析层，未假填人工4分。每批policy-delta.json列出仅由评分策略引起的pending→pass变化；其他已判失败和未交卷保持不变。','']
    readme=results/'README.md';legacy=results/'README.astra-original.md'
    if not legacy.exists():legacy.write_bytes(readme.read_bytes())
    readme.write_text('\n'.join(text),'utf8')
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':main()
