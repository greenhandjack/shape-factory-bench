"""Build the DS 4.1 result report from completed, audited evidence only."""
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
RUN=ROOT/"model_runs/20261210-DS41-full-baseline-v2"
SOL=Path.home()/"Documents/我的POPO/shape-factory-bench-main/shape-factory-bench-main/codex_runs/20261209T083925025749Z"


def read(path):
    return json.loads(path.read_text("utf8"))


def link(path):
    return Path(os.path.relpath(path,OUT)).as_posix()


def main():
    metadata=read(RUN/"metadata.json")
    execution=read(RUN/"execution.json")
    if not metadata.get("completed_at") or execution.get("status")!="completed":
        raise ValueError("Run is incomplete; do not publish a full-run result")
    preflight=read(OUT/"integration-preflight.json")
    route=read(OUT/"provider-route.json")
    rows=[]
    for job in metadata["plan"]:
        folder=RUN/"trials"/job["trial"]
        result=read(folder/"result.json");audit=read(folder/"audit.json")
        budget_exhausted=str(result.get("error") or "").startswith("Wall-clock limit (") and result.get("actions",0)>0
        if (not audit["ok"] or not result["evidence_verified"] or not result["valid_protocol"] or result["error"]) and not budget_exhausted:
            raise ValueError("Invalid execution/evidence in "+job["trial"])
        prior=SOL/job["lesson"]/"result.json"
        comparison=read(prior) if prior.exists() else None
        if job["lesson"]=="shift-change":
            reference=ROOT/"model_runs/20261210-SF010-baseline-v3"
            comparison={"repeated_trials":[read(p) for p in sorted((reference/"trials").glob("*/result.json"))]}
        rows.append(dict(trial=job["trial"],result=result,audit=audit,folder=str(folder),sol_reference=comparison,budget_exhausted=budget_exhausted))
    ids=[r["result"]["task_id"] for r in rows]
    if len(ids)!=10 or len(set(ids))!=10 or set(ids)!={f"SF-{i:03}" for i in range(1,11)}:
        raise ValueError("Expected exactly one actual result for every enabled task")
    passed=sum(bool(r["result"]["submitted"] and r["result"]["score"]["passed"]) for r in rows)
    actions=sum(r["result"]["actions"] for r in rows)
    seconds=round(sum(r["result"]["wall_seconds"] for r in rows),1)
    basic=[r for r in rows if r["result"]["task_id"]<="SF-006"]
    first=sum(bool(r["audit"]["first_edit_passed"]) for r in basic)
    rejected=sum(r["audit"].get("rejected_actions",0) for r in rows)
    data=dict(model=metadata["model"],preflight_returned_model=preflight["returned_model"],thinking=metadata["effort"],
              completed_tasks=10,automatic_passed=passed,actions=actions,wall_seconds=seconds,
              basic_first_legal_placement_passed=first,basic_task_count=6,rejected_actions=rejected,
              global_config_unchanged=route["global_config_unchanged"],rows=rows)
    (OUT/"results.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n","utf8")
    labels={"passed":"通过","failed":"未通过","incomplete":"未提交","diagnosis_pending_review":"产线通过，诊断待评","budget_exhausted":"预算耗尽","execution_error":"执行未完成"}
    lines=["# DeepSeek 4.1 全题跑测结果","",
           f"请求模型为{metadata['model']}，high思考配置，单题上限{metadata['timeout_seconds']}秒；图片预检实际返回{preflight['returned_model']}，正确识别图片。使用独立提供方配置，全局配置{'保持不变' if route['global_config_unchanged'] else '在运行期间发生变化'}。",
           f"全部10题均有实际执行记录，自动验收通过{passed}/10；共{actions}次动作，模型执行累计{seconds}秒。超时或未提交不记通过，逐项证据核验状态保留。维修诊断评分另列待人工评阅。","",
           "| 题目 | DS 4.1结果 | 正确品/窗口 | 错品/窗口 | 成本 | 动作 | 秒 | 已有Sol参考 |",
           "|---|---|---|---|---:|---:|---:|---|"]
    for row in rows:
        result=row["result"];score=result["score"] or {};reference=row["sol_reference"]
        if reference and "repeated_trials" in reference:
            trials=reference["repeated_trials"];n=sum(bool(r['score'] and r['score']['passed']) for r in trials)
            prior=f"产线{n}/{len(trials)}，诊断待评"
        elif reference:
            prior=("通过" if reference['score']['passed'] else "未通过")+f"，{reference['actions']}动作"
        else:prior="无可比记录"
        label="超时未提交" if row["budget_exhausted"] and not result["submitted"] else labels.get(result['completion'],result['completion'])
        lines.append(f"| [{result['task_id']}]({link(Path(row['folder'])/'replay.html')}) | {label} | {score.get('correct','—')} | {score.get('wrong','—')} | {score.get('cost','—')} | {result['actions']} | {result['wall_seconds']} | {prior} |")
    for row in rows:
        if row["budget_exhausted"]:
            lines.extend(["",f"{row['result']['task_id']}实际已执行{row['result']['actions']}次动作，达到原定时限后未完成；保留原始错误：{row['result']['error']}。没有补写提交或通过。证据核验状态：{row['audit']['ok']}。"])
    lines.extend(["","## 过程指标","",
                  f"六道单设备基础题首次合法放置后布局通过{first}/6；全部题目动作被拒绝共{rejected}次。首次合法放置不包含格式错误等被拒绝的请求，也不用于衡量复杂题的分步建线；可能包含主动探测，不能直接等同于首次完整方案正确率。","",
                  "切割题SF-002的原始轨迹包含字符串坐标、尝试超出单设备限制及错误设备，最终通过反馈修正。完整拒绝回执和试车结果都保留，不因最终通过抹掉过程错误。","",
                  "## 比较范围","",
                  "已有Sol九题是昨日单次实验（单题时限1800秒），维修题为本日原提示三次实验（单题时限900秒）；提供方路由、模型元数据与部分运行器版本不同，因此这里只做逐题结果参考，不能把时长差直接归因于模型，也不构成稳定排名。DS本轮每题仅一次。","",
                  "只使用公开题面、factory工具与模型实际收到的PNG。原题目、预算和验收规则保持不变。人工诊断分数不由自动产线通过推断。","",
                  "## 文件与复现","",
                  f"- [运行器原始汇总]({link(RUN/'REPORT.md')})",
                  "- [图片与模型身份预检](integration-preflight.json)",
                  "- [提供方与全局配置核对](provider-route.json)",
                  "- [全部动作与截图审计](audit/audit.md)",
                  "- [自动回归测试](test-results.txt)",
                  "- [结构化结果](results.json)","",
                  "- [错误与恢复过程案例](ERROR_STUDY.md)","",
                  "- [四层题超时布局离线复判（非正式提交）](SF009-offline-recheck.json)","",
                  "首个未执行任何模型动作的目录因CLI模型目录格式不匹配被排除，修正后从新目录启动，未计为模型题目失败。","",
                  "```sh","python -B provider_benchmark.py --profile deepseek-v4.1-flash --out model_runs/new-ds41-run","```"])
    (OUT/"RESULTS.md").write_text("\n".join(lines)+"\n","utf8")
    print(json.dumps({k:data[k] for k in ['model','completed_tasks','automatic_passed','actions','wall_seconds','basic_first_legal_placement_passed','rejected_actions']},ensure_ascii=True))


if __name__=="__main__":
    main()
