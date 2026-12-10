"""Generate challenge-batch reporting from frozen model trials and acceptance evidence."""
import json
import os
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
RUN=ROOT/'model_runs/20261210-DS41-challenge-batch2'


def read(p):return json.loads(p.read_text('utf8'))
def rel(p):return Path(os.path.relpath(p,OUT)).as_posix()


def main():
    meta=read(RUN/'metadata.json'); ids=read(ROOT/'task_ids.json'); catalog=read(ROOT/'tasks/catalog.json')
    offline=read(OUT/'validation-all/verify.json')
    if not offline['ok'] or offline['checked']!=20:raise ValueError('Twenty-task offline acceptance required')
    rows=[]
    for job in meta['plan']:
        name=job['lesson']; folder=RUN/'trials'/job['trial']; task=next(k for k,v in ids.items() if v==name)
        level=read(ROOT/'tasks'/name/'level.json'); checks=read(ROOT/'tasks'/name/'validation.json')
        result=read(folder/'result.json') if (folder/'result.json').exists() else None
        audit=read(folder/'audit.json') if (folder/'audit.json').exists() else None
        tests=(audit or {}).get('tests',[])
        stderr=(folder/'stderr.log').read_text('utf8',errors='replace') if (folder/'stderr.log').exists() else ''
        runtime_notes=[]
        if 'max_output_tokens' in stderr:
            runtime_notes.append('生成达到max_output_tokens上限后CLI重新采样；该日志不是网络故障的证明')
        elif 'stream disconnected' in stderr:
            runtime_notes.append('记录到流中断重试，单凭轨迹不能确定原因')
        rows.append(dict(task_id=task,lesson=name,title=catalog[name]['title'],mode=catalog[name]['mode'],
                         feeds=len(level['sources']),layers=len(level['target'].split(':')),budget=level['budget'],
                         minimum=level['minimum'],reference=checks['references']['standard']['expected'],
                         reference_devices=len(checks['references']['standard']['blueprint']),
                         explicit_negatives=len(checks['negatives']),changed_limit=level.get('max_changed_cells'),
                         first_cold_test_passed=tests[0]['passed'] if tests else None,
                         result=result,audit=audit,runtime_notes=runtime_notes,replay=rel(folder/'replay.html')))
    finished=[r for r in rows if r['result']]
    passed=[r for r in finished if r['result']['submitted'] and r['result']['score'] and r['result']['score']['passed']
            and r['result']['evidence_verified'] and r['result']['valid_protocol'] and not r['result']['error']]
    pending=[r['task_id'] for r in passed if r['mode']=='repair']
    complete=bool(meta.get('completed_at')) and len(finished)==7
    data=dict(registered_tasks=20,remaining_planned=30,baseline_planned=7,baseline_finalized=len(finished),
              automatic_line_passed=len(passed),diagnosis_pending_review=pending,complete=complete,
              metadata=meta,rows=rows,route=read(OUT/'provider-route.json') if (OUT/'provider-route.json').exists() else None)
    (OUT/'results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
    lines=['# 挑战批次：SF-014—020','',
           '新增7道题，当前登记20题，另30个位置仍为规划。本批4道空地图建造、3道存档维修；公开题面只给目标、规则与验收约束，不提供参考线路和故障位置。','',
           '| 题目 | 类型 | 来料口 | 层数 | 参考设备数 | 参考成本/预算 | 显式反例 |',
           '|---|---|---:|---:|---:|---|---:|']
    for r in rows:
        lines.append(f"| [{r['task_id']} {r['title']}]({rel(ROOT/'tasks'/r['lesson']/'task.md')}) | {'受限维修' if r['mode']=='repair' else '空图建造'} | {r['feeds']} | {r['layers']} | {r['reference_devices']} | {r['reference']['cost']}/{r['budget']} | {r['explicit_negatives']} |")
    lines.extend(['','全部20题离线验收、36项回归通过。新题具有7份可通过参考解和65个显式合法反例；另检查3份故障存档及7个空布局。维修题按全部不完整修复组合核对精确窗口产出，避免仅凭最后样品判断通过。','',
                  '设备数量和设计意图不代表已经实测为难题。以下独立基线使用 deepseek-v4.1-flash / high / baseline，各一次、每题900秒，保留全部有效失败。',
                  f'目前已收尾{len(finished)}/7，正式自动产线验收通过{len(passed)}/7；本批'+('已结束。' if complete else '仍在执行，未开始项不计失败。'),'',
                  '| 题目 | 正式结果 | 首次实际冷试车 | 正确品/窗口 | 错品/窗口 | 动作 | 秒 |',
                  '|---|---|---|---|---|---:|---:|'])
    for r in rows:
        t=r['result']
        if not t:
            lines.append(f"| {r['task_id']} | 尚无最终结果 | — | — | — | — | — |")
            continue
        score=t['score'] or {}
        label=('产线通过、诊断待评' if r in passed and r['mode']=='repair' else '通过' if r in passed else
               '超时未提交' if str(t.get('error') or '').startswith('Wall-clock limit (') and not t['submitted'] else
               '未提交' if not t['submitted'] else '未通过')
        first=r['first_cold_test_passed']; first='通过' if first is True else '未通过' if first is False else '无试车'
        lines.append(f"| [{r['task_id']}]({r['replay']}) | {label} | {first} | {score.get('correct','—')} | {score.get('wrong','—')} | {t['actions']} | {t['wall_seconds']} |")
    frames=sum((r['audit'] or {}).get('verified_frames',0) for r in finished)
    for r in finished:
        if r['runtime_notes']:
            lines.extend(['',f"{r['task_id']}运行限制说明："+'；'.join(r['runtime_notes'])+'。这些限制单独记录，不直接等同于纯推理难度，也不改写原始超时结果。'])
    lines.extend(['',f'已收尾轨迹共核验{frames}帧。未提交的正式分数保持null，宿主离线参考或重放分数不替代模型提交。维修说明语义评分仍须人工复核；自动接口只要求非空。','',
                  '首次实际试车可能是空布局探测，不能直接视为首个完整方案的结果；参数拒绝和动作间隔也不能单独证明题目难度。分析应结合合法非空布局的试车和实际提交。','',
                  'SF-019与SF-016共享部分子装配但增加第三层及受限维修；SF-020与SF-014形成建造/故障诊断配对，增加整体变换与五处缺陷。此相关性应在汇总分析中说明，各次基线没有共享模型上下文。','',
                  '单次试测只说明本次表现，不能据此声称稳定难度或模型排名。SF-008/009复用原版订单的来源审核仍未结束，登记20题不等于已完成50道新题课程交付。','',
                  '- [公开题目与机制概览](../../tasks/CHALLENGE_BATCH2.md)',
                  '- [预先固定的评测设计](DESIGN.md)',
                  '- [全部20题离线验收](validation-all/verify.md)',
                  '- [36项回归测试](test-results.txt)',
                  '- [结构化结果](results.json)',
                  '- [50题路线](../../ROADMAP.md)'])
    if (OUT/'audit/audit.md').exists():lines.append('- [本批逐帧审计](audit/audit.md)')
    if (OUT/'CASES.md').exists():lines.append('- [真实试车与逐层对照](CASES.md)')
    if (OUT/'runtime-catalog.json').exists():lines.append('- [隔离运行中的非凭据模型目录](runtime-catalog.json)')
    if (RUN/'REPORT.md').exists():lines.append('- [模型原始汇总]('+rel(RUN/'REPORT.md')+')')
    (OUT/'RESULTS.md').write_text('\n'.join(lines)+'\n','utf8')
    print(json.dumps({k:data[k] for k in ('registered_tasks','baseline_finalized','automatic_line_passed','complete')}))


if __name__=='__main__':main()
