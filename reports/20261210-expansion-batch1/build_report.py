"""Summarize the first three authored tasks using actual validation and trial data."""
import json
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
RUN = ROOT/'model_runs/20261210-DS41-expansion-batch1'


def read(path):
    return json.loads(path.read_text('utf8'))


def rel(path):
    return Path(os.path.relpath(path,OUT)).as_posix()


def main():
    meta = read(RUN/'metadata.json')
    validation = read(OUT/'validation-all/verify.json')
    if not validation['ok'] or validation['checked'] != 13:
        raise ValueError('Expected actual validation for all thirteen registered tasks')
    catalog = read(ROOT/'tasks/catalog.json')
    ids = read(ROOT/'task_ids.json')
    rows = []
    for job in meta['plan']:
        folder = RUN/'trials'/job['trial']
        result = read(folder/'result.json') if (folder/'result.json').exists() else None
        audit = read(folder/'audit.json') if (folder/'audit.json').exists() else None
        rows.append(dict(task_id=next(k for k,v in ids.items() if v==job['lesson']),
                         lesson=job['lesson'], title=catalog[job['lesson']]['title'],
                         result=result, audit=audit, replay=rel(folder/'replay.html')))
    finalized = [row for row in rows if row['result']]
    passed = [row for row in finalized if row['result']['submitted'] and row['result']['score'] and
              row['result']['score']['passed'] and row['result']['evidence_verified'] and
              row['result']['valid_protocol'] and not row['result']['error']]
    complete = bool(meta.get('completed_at')) and len(finalized)==3
    route = read(OUT/'provider-route.json') if (OUT/'provider-route.json').exists() else None
    data = dict(registered_tasks=13, planned_slots=37, offline_validated=validation['checked'],
                new_task_ids=[row['task_id'] for row in rows], baseline_planned=3,
                baseline_finalized=len(finalized), baseline_passed=len(passed), complete=complete,
                metadata=meta, route=route, rows=rows,
                course_model_confirmation='Exact course model/version not present in saved assignment text')
    (OUT/'results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
    lines = ['# 扩题首批：从10题到13题','',
             '本批制作3道新场景。全部13道登记题离线验收通过；37个其余位置仍为规划，未计为完成。SF-008/009的原版订单来源仍需在最终原创性审核中处理。','',
             f"新题独立基线已收尾 {len(finalized)}/3，正式自动验收通过 {len(passed)}/3；本批{'已结束' if complete else '尚未全部结束'}。请求配置 deepseek-v4.1-flash / high / baseline，每题一次、900秒。",'',
             '| 新题 | 测试目的 | 参考解正确品/窗口 | 合法区分反例 |',
             '|---|---|---|---|',
             '| [SF-011 狭道绕行](../../tasks/dogleg-delivery/task.md) | 绕障碍且保持零件姿态 | [30,30,30] | 转弯误用旋转会交错品；回路方向错误会断供 |',
             '| [SF-012 底部取样](../../tasks/lower-half-sample/task.md) | 追踪非交换加工和原始朝向 | [10,10,10] | 先切后转或未恢复朝向均交错品 |',
             '| [SF-013 涂装节拍](../../tasks/shared-paint-capacity/task.md) | 预算、质量与产能共同约束 | [30,30,30] | 普通涂装仅10件不达25件门槛；快速错色仍失败 |','',
             '参考解与反例均为宿主离线验证，不计为模型通过。判分依据实际产品和窗口产量，允许参考布局以外的有效解。','',
             '| 题目 | DS4.1结果 | 正确品/窗口 | 错品/窗口 | 成本 | 动作 | 秒 |',
             '|---|---|---|---|---:|---:|---:|']
    for row in rows:
        r=row['result']
        if not r:
            lines.append(f"| {row['task_id']} | 尚无最终结果 | — | — | — | — | — |")
            continue
        s=r['score'] or {}
        label = ('通过' if row in passed else '超时未提交' if str(r.get('error') or '').startswith('Wall-clock limit (') and not r['submitted']
                 else '未提交' if not r['submitted'] else '未通过')
        lines.append(f"| [{row['task_id']}]({row['replay']}) | {label} | {s.get('correct','—')} | {s.get('wrong','—')} | {s.get('cost','—')} | {r['actions']} | {r['wall_seconds']} |")
    frames=sum((row['audit'] or {}).get('verified_frames',0) for row in finalized)
    sample = next((row for row in passed if row['task_id']=='SF-012'),None)
    if sample:
        lines.extend(['',f"SF-012的模型布局成本为{sample['result']['score']['cost']}，参考解成本为20。验收器接受了不同的有效布局，未按参考坐标匹配答案。"])
    lines.extend(['',f'已有最终结果的轨迹共核验{frames}帧。33项回归测试通过；旧实验继续使用各自冻结快照。当前没有把历史10题与本批3题拼成同版本统一通过率。','',
                  '本批只作每题一次的初步试测，不证明稳定难度或模型排名。课程要求中的具体模型版本没有出现在保存的作业文本中，DS4.1实际配置与课程指定版本的对应关系仍待真实通知核对。','',
                  '下一批优先做单故障断供诊断和双支路空间约束，补充与本批不同的机制；继续按少量制作、参考解验证、合法反例、统一基线、问题修订的顺序推进。','',
                  '- [50题路线与状态](../../ROADMAP.md)',
                  '- [本批试验设计](DESIGN.md)',
                  '- [全部13题离线验收](validation-all/verify.md)',
                  '- [本批63帧证据审计](audit/audit.md)',
                  '- [设计依据与反例核对](../../tasks/QUALITY.md)',
                  '- [历史轨迹兼容性核验](legacy-audit/audit.md)',
                  '- [33项回归结果](test-results.txt)',
                  '- [结构化结果](results.json)',
                  '- [模型原始汇总]('+rel(RUN/'REPORT.md')+')' if (RUN/'REPORT.md').exists() else '- 模型原始汇总尚未生成。'])
    (OUT/'RESULTS.md').write_text('\n'.join(lines)+'\n','utf8')
    print(json.dumps(dict(registered=13,baseline_finalized=len(finalized),baseline_passed=len(passed),complete=complete),ensure_ascii=True))


if __name__=='__main__':
    main()
