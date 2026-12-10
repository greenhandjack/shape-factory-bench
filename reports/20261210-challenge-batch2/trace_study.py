"""Index real cold tests using each trial's frozen evaluator; no substitute submissions."""
import json,os,subprocess,sys
from datetime import datetime
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
RUN=ROOT/'model_runs/20261210-DS41-challenge-batch2'


def main():
    metadata=json.loads((RUN/'metadata.json').read_text('utf8'));summary=[]
    lines=['# 挑战批次的实际试车证据','',
           '此文件从已收尾轨迹及冻结评测器重放生成。逐层比较为宿主分析，参测模型当时接收的是原PNG；不替代未提交的正式分数。',
           '空布局探测、格式拒绝、真实错品和生成限制分别看待，不能把它们合并成纯推理难度证据。','']
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8')
    for job in metadata['plan']:
        folder=RUN/'trials'/job['trial']
        if not (folder/'result.json').exists():continue
        result=json.loads((folder/'result.json').read_text('utf8'))
        evidence=json.loads(subprocess.check_output([sys.executable,'-B',str(ROOT/'review_packet.py'),str(folder),'--worker'],
                                                   cwd=ROOT,env=env,encoding='utf8'))
        target=json.loads((folder/'snapshot/tasks'/job['lesson']/'level.json').read_text('utf8'))['target'].split(':')
        for stage in evidence['stages']:
            actual=stage['sample'][1].split(':') if stage['sample'] else []
            stage['layer_comparison']=[dict(layer=i+1,actual=actual[i] if i<len(actual) else None,
                target=target[i] if i<len(target) else None,
                matches=i<len(actual) and i<len(target) and actual[i]==target[i])
                for i in range(max(len(actual),len(target)))] if actual else []
        path=OUT/(result['task_id']+'-trace-evidence.json')
        path.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n','utf8')
        nonempty=[s for s in evidence['stages'] if s['operation']=='test' and s['score']['devices']>0]
        records=[json.loads(line) for line in (folder/'actions.jsonl').read_text('utf8').splitlines()]
        first_pass=next((s for s in nonempty if s['score']['passed']),None)
        first_pass_action=first_pass['action']+1 if first_pass else None
        first_pass_seconds=round((datetime.fromisoformat(records[first_pass['action']]['at'])-
                                  datetime.fromisoformat(records[0]['at'])).total_seconds(),1) if first_pass else None
        summary.append(dict(task_id=result['task_id'],nonempty_cold_tests=len(nonempty),
                            passing_cold_tests=sum(s['score']['passed'] for s in nonempty),
                            first_pass_action=first_pass_action,first_pass_seconds_from_observe=first_pass_seconds,
                            submitted=result['submitted'],formal_score=result['score']))
        lines.extend([f"## {result['task_id']}",'',
                      f"正式提交：{result['submitted']}；真实非空冷试车{len(nonempty)}次，其中{sum(s['score']['passed'] for s in nonempty)}次通过。",'',
                      '| 动作号（从1开始） | 实际操作 | 合格/窗口 | 错品/窗口 | 成本 | 样品逐层匹配 |',
                      '|---:|---|---|---|---:|---|'])
        for stage in evidence['stages']:
            score=stage['score'];matches=[x['matches'] for x in stage['layer_comparison']]
            sample=matches if stage['sample'] else '无计分期样品'
            link=Path(os.path.relpath(folder/stage['frame'],OUT)).as_posix()
            lines.append(f"| [{stage['action']+1}]({link}) | {stage['operation']} | {score['correct']} | {score['wrong']} | {score['cost']} | {sample} |")
        if not nonempty:lines.extend(['','本条没有真实非空冷试车，不能据此判断完整方案的正确率。'])
        if first_pass:
            lines.extend(['',f'首次实际试车通过出现在第{first_pass_action}次动作，自首次observe起{first_pass_seconds}秒。'
                          f'最终共{result["actions"]}次动作、进程墙钟{result["wall_seconds"]}秒，后续包含优化、验证与提交，不能全部算作达到首次通过所必需。'])
        lines.extend(['',f"[完整重放证据]({path.name})。未出现或缺少的层应结合样品编码与目标层数复核，不能用缺少样品推断所有层错误。",''])
    (OUT/'trace-study.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n','utf8')
    (OUT/'CASES.md').write_text('\n'.join(lines)+'\n','utf8')
    print(json.dumps(summary,ensure_ascii=True))


if __name__=='__main__':main()
