"""Reconcile derived usage only; preserve every original Gemini record and score."""
from collections import Counter
import copy,hashlib,json,sys
from pathlib import Path
project=Path(sys.argv[1]).resolve();root=Path(sys.argv[2]).resolve()
sys.path.insert(0,str(project))
from text_gemini import usage_counts
from text_batch import eligible
import text_report


def normalized(raw):
    value=usage_counts(raw)
    # A reasoning-only length response may omit completion_tokens altogether.
    # Total minus prompt is the provider-accounted output, including reasoning.
    if 'completion_tokens' not in raw and all(isinstance(raw.get(k),int) for k in ['total_tokens','prompt_tokens']):
        output=raw['total_tokens']-raw['prompt_tokens']
        if output<0 or output<value.get('reasoningOutputTokens',0):
            raise ValueError('Inconsistent provider token arithmetic')
        value['outputTokens']=output
    return value


assert normalized(dict(prompt_tokens=4244,total_tokens=37012,
    completion_tokens_details=dict(reasoning_tokens=32768)))['outputTokens']==32768
assert normalized(dict(prompt_tokens=100,completion_tokens=30,total_tokens=130,
    completion_tokens_details=dict(reasoning_tokens=20)))['outputTokens']==30
assert normalized(dict(prompt_tokens=100,completion_tokens=10,total_tokens=130,
    completion_tokens_details=dict(reasoning_tokens=20)))['outputTokens']==30
assert normalized({})=={}
selected={(eligible(root,task)/'result.json').resolve() for task in json.loads((root/'plan.json').read_text('utf8'))['tasks']}
views={};records=[];total_original=Counter();total_normalized=Counter();selected_original=Counter();selected_normalized=Counter()
for path in sorted(root.glob('*/[0-9][0-9]/result.json')):
    data=json.loads(path.read_text('utf8'));folder=path.parent
    events=[json.loads(line) for line in (folder/'events.jsonl').read_text('utf8').splitlines() if line]
    total=Counter();omitted=[]
    for event in events:
        if event['kind']=='api_response':
            raw=event['provider_usage']
            total.update(normalized(raw))
            if 'completion_tokens' not in raw:omitted.append(event['sequence'])
    for key,value in data['usage'].items():
        if key!='outputTokens':assert total[key]==value,(str(path),key)
    view=copy.deepcopy(data);view['usage']=dict(total);views[path.resolve()]=view
    chosen=path.resolve() in selected
    records.append(dict(path=path.relative_to(root).as_posix(),task=data['task_id'],selected=chosen,
        client_recorded_usage=data['usage'],standardized_usage=dict(total),
        responses_without_completion_tokens=omitted,original_result_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    total_original.update(data['usage']);total_normalized.update(total)
    if chosen:
        selected_original.update(data['usage']);selected_normalized.update(total)
record=dict(purpose='Derived usage reconciliation, no change to scores or original records',
    client_recorded_usage=dict(selected_original),standardized_usage=dict(selected_normalized),
    all_attempts_client_recorded_usage=dict(total_original),all_attempts_standardized_usage=dict(total_normalized),attempts=records,
    normalizer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    rule='If completion_tokens is absent, provider total_tokens minus prompt_tokens gives inclusive output. Unknown visible completion count remains unknown.')
validation=project.parent/'usage-reconciliation-validation.json'
if validation.is_file():
    assert json.loads(validation.read_text('utf8'))['passed']
    (root/validation.name).write_bytes(validation.read_bytes())
(root/'usage-normalization.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n','utf8')
original_read=text_report.read
def derived_read(path):
    resolved=Path(path).resolve()
    if resolved in views:return copy.deepcopy(views[resolved])
    return original_read(path)
text_report.read=derived_read
text_report.write_report(root,True)
for item in records:
    assert hashlib.sha256((root/item['path']).read_bytes()).hexdigest()==item['original_result_sha256']
note=('用量说明：本报告和派生trace使用每响应provider_usage离线对账后的标准输出计数。'
      'Gemini的纯推理length响应可能省略completion_tokens，此时按total_tokens-prompt_tokens计算包含推理的输出；'
      '原始result.json与events.jsonl保持不变，原客户端累计字段与标准化结果的差异见usage-normalization.json。')
report=root/'REPORT.md';lines=report.read_text('utf8').splitlines()
lines[2:2]=[note,'']
report.write_text('\n'.join(lines)+'\n','utf8')
(root/'USAGE-NORMALIZATION.md').write_text('# Gemini用量对账\n\n'+note+'\n\n'
    '可见输出、推理输出、累计上下文与最终费用不是同一指标。未报告的可见输出分项不填造数字；供应商原始总数、推理分项和完整响应usage均保留。\n','utf8')
cards={row['task']:row for row in json.loads((root/'summary.json').read_text('utf8'))}
cases=[
    ('SF-013','反事实预测','本题同时要求选对两台设备并准确预测所有指定方案，不能只凭升级位置正确判通过。通过结果表示这些客观要求均满足，未通过时需按该题实际证据区分选点与预测。'),
    ('SF-042','预测边界偏差','本题六项反事实预测须全部正确，选点达标不能替代预测验收。对照原始forecast与expected逐项定位偏差，不以总产量接近替代严格合同。'),
    ('SF-014','多层产线规划','验收从同一初始状态重放，核对目标层序、分窗合格件与错品；有物流流量本身不等于完成装配。'),
    ('SF-049','时窗维修','有限改格、交替供料、跨窗口交付和零错品同时验收；诊断文字不计分，不以说明替代真实修复效果。'),
    ('SF-009','生成长度限制','若服务以length结束且没有正式提交，按未交卷记录；它不是一个已经提交并被评分器判错的答案。输出与推理分项须结合原provider_usage对账。')
]
body=['# Gemini代表案例','',
    '以下依据本轮真实记录整理；说明任务合同与可观察结果，不推断隐藏推理。','',
    '| 题号 | 方向 | 本轮自动结果 | 操作数 | 证据 |',
    '| --- | --- | --- | ---: | --- |']
for task,label,explanation in cases:
    if task not in cards:continue
    card=cards[task]
    body.append(f"| {task} | {label} | {card['decision']} | {card['actions']} | [轨迹]({card['path']}/trace.txt) |")
for task,label,explanation in cases:
    if task not in cards:continue
    card=cards[task]
    body+=['',f"## {task} · {label}",'',explanation,'',
        f"实际结果：{card['decision']}；用时{card['elapsed']}秒。"
        f"合格件：{card.get('good')}；错品：{card.get('wrong')}。"
        f"[原始动作]({card['path']}/actions.jsonl) · [原始结果]({card['path']}/result.json)"]
    score=json.loads((root/card['path']/'result.json').read_text('utf8')).get('score') or {}
    if isinstance(score.get('forecast'),list) and isinstance(score.get('expected'),list):
        body+=['',f"提交预测：{score['forecast']}；模拟器复算：{score['expected']}；命中{score.get('forecast_hits')}/{len(score['expected'])}项。"]
(root/'REPRESENTATIVE-CASES.md').write_text('\n'.join(body)+'\n','utf8')
print(json.dumps(dict(standardized_usage=dict(selected_normalized),responses_missing_completion_tokens=sum(len(r['responses_without_completion_tokens']) for r in records)),ensure_ascii=False))
