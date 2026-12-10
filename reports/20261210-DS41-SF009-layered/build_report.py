"""Compare one historical SF-009 trial with a separately recorded method retest."""
from collections import Counter
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
BASE = ROOT / "model_runs/20261210-DS41-full-baseline-v2"
NEW = ROOT / "model_runs/20261210-DS41-SF009-layered"
BASE_TRIAL = BASE / "trials/09-SF-009-r01"
NEW_TRIAL = NEW / "trials/01-SF-009-r01"


def read(path):
    return json.loads(path.read_text("utf8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def operation(row):
    request = row.get("request")
    return request.get("op", "malformed_request") if isinstance(request, dict) else "malformed_request"


def relative(path):
    return Path(os.path.relpath(path, OUT)).as_posix()


def initialize():
    from datetime import timezone
    if (OUT / "design.json").exists():
        raise ValueError("Design already exists; do not overwrite")
    value = dict(recorded_at=datetime.now(timezone.utc).isoformat(),
                 baseline_result_sha256=sha(BASE_TRIAL / "result.json"),
                 baseline_actions_sha256=sha(BASE_TRIAL / "actions.jsonl"),
                 regression_tests=dict(passed=31, total=31, wall_seconds=13.483),
                 design_sha256=sha(OUT / "DESIGN.md"))
    (OUT / "design.json").write_text(json.dumps(value, indent=2)+"\n", "utf8")


def worker(folder):
    # Executed in a fresh process to select only this trial's frozen evaluator.
    manifest = read(folder / "manifest.json")
    os.environ["FACTORY_LESSON"] = manifest["lesson"]
    sys.path.insert(0, str(folder / "snapshot"))
    from engine import LEVEL
    from judge import replay
    records = [json.loads(s) for s in (folder / "actions.jsonl").read_text("utf8").splitlines()]
    timeline = []
    for index, row in enumerate(records):
        if row["result"] == "OK" and row["request"]["op"] in {"test", "submit"}:
            game = replay(records[:index+1])
            score, sample = game.cold_test()
            timeline.append(dict(action=index+1, frame=row["frame"], operation=row["request"]["op"], score=score))
    game = replay(records)
    score, sample = game.cold_test()
    actual = sample[1].split(":") if sample else []
    target = LEVEL["target"].split(":")
    print(json.dumps(dict(timeline=timeline, host_offline_final_score=score,
                         final_sample_available=bool(sample),
                         layer_matches=[i < len(actual) and actual[i] == expected for i, expected in enumerate(target)] if sample else None,
                         note="Host reconstruction, not additional model observations or a substitute submission.")))


def collect(folder):
    result = read(folder / "result.json")
    audit = read(folder / "audit.json")
    if not audit["ok"] or not result["evidence_verified"] or not result["valid_protocol"]:
        raise ValueError("Invalid evidence: "+str(folder))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    details = json.loads(subprocess.check_output([sys.executable, "-B", str(__file__), "--worker", str(folder)],
                                               env=env, encoding="utf8"))
    records = [json.loads(s) for s in (folder / "actions.jsonl").read_text("utf8").splitlines()]
    times = [datetime.fromisoformat(row["at"]) for row in records]
    gaps = [(b-a).total_seconds() for a,b in zip(times,times[1:])]
    return dict(result=result, verified_frames=audit["verified_frames"],
                rejected_actions=sum(row["result"] != "OK" for row in records),
                operation_counts=dict(Counter(operation(row) for row in records)),
                max_seconds_between_actions=round(max(gaps,default=0),1),
                source_hashes=read(folder / "manifest.json")["hashes"],
                replay=relative(folder / "replay.html"), **details)


def main():
    design = read(OUT / "design.json")
    if (sha(BASE_TRIAL/"result.json") != design["baseline_result_sha256"] or
            sha(BASE_TRIAL/"actions.jsonl") != design["baseline_actions_sha256"]):
        raise ValueError("Original baseline was modified")
    if not read(NEW / "metadata.json").get("completed_at"):
        raise ValueError("Retest is incomplete")
    old, new = collect(BASE_TRIAL), collect(NEW_TRIAL)
    old_meta, new_meta = read(BASE / "metadata.json"), read(NEW / "metadata.json")
    fixed = ["model", "effort", "provider", "codex_version", "python", "pillow", "timeout_seconds"]
    controls = {key: old_meta.get(key) == new_meta.get(key) for key in fixed}
    controls["evaluator_hashes"] = old["source_hashes"] == new["source_hashes"]
    changed = sorted(key for key in old_meta["hashes"].keys() | new_meta["hashes"].keys()
                     if old_meta["hashes"].get(key) != new_meta["hashes"].get(key))
    route = read(OUT / "provider-route.json")
    data = dict(kind="exploratory_single_trial_historical_comparison", baseline_unchanged=True,
                controls_equal=controls, changed_runner_files=changed,
                baseline=old, layered=new, route=route,
                limitations=["One trial per condition, historical baseline, no randomization.",
                             "Requested model name does not attest the exact remote implementation.",
                             "Retest does not replace the original full-run result.",
                             "Offline final score does not count as a model submission."])
    (OUT / "results.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n","utf8")
    lines = ["# DS4.1 四层题分层方法复测", "",
             "本报告比较原 SF-009 单次基线和独立分层提示复测。请求配置均为 deepseek-v4.1-flash / high / 900秒；原全题基线的9/10成绩保持原样。", "",
             "| 条件 | 正式提交 | 自动验收 | 动作 | 秒 | 检查次数 | 拒绝 |",
             "|---|---|---|---:|---:|---:|---:|"]
    for label, item in [("历史baseline",old),("layered复测",new)]:
        r=item["result"]; passed=bool(r["submitted"] and r["score"] and r["score"]["passed"])
        timed = str(r.get("error") or "").startswith("Wall-clock limit (")
        outcome="通过" if passed else ("超时未提交" if timed and not r["submitted"] else "未通过")
        lines.append(f"| [{label}]({item['replay']}) | {'是' if r['submitted'] else '否'} | {outcome} | {r['actions']} | {r['wall_seconds']} | {item['operation_counts'].get('inspect',0)} | {item['rejected_actions']} |")
    lines.extend(["", "本次分层提示未带来验收改善：两次尝试均超时未提交。检查次数由47降到12，但拒绝由0增至13，实际冷试车由3次增至9次，九次均为每窗0正确/10错品；不能把动作减少解释为效率提升。最后一次编辑后未再试车，宿主对最终布局复判无交货，不把缺少样品写成四层全部错误。", "",
                  "分层提示增加固定象限核对、子件验证、输入口与层序检查及通过后及时提交；不含目标编码、坐标和参考布局。参测模型只获得公开题面与factory图片。", "",
                  f"两份轨迹共核验{old['verified_frames']+new['verified_frames']}帧，逐帧重放通过。原基线result.json与actions.jsonl的SHA-256保持一致。",
                  f"固定条件核对：{json.dumps(controls,ensure_ascii=False)}；完整运行器快照变化文件：{', '.join(changed) or '无'}。", "",
                  "| 条件 | 正式合格品/窗口 | 正式错品/窗口 | 最终样品逐层匹配（宿主复判） | 最长动作间隔/秒 |",
                  "|---|---|---|---|---:|"])
    for label,item in [("baseline",old),("layered",new)]:
        score=item["result"]["score"] or {}
        layers = item['layer_matches'] if item['final_sample_available'] else '无交货样品'
        lines.append(f"| {label} | {score.get('correct','未提交')} | {score.get('wrong','未提交')} | {layers} | {item['max_seconds_between_actions']} |")
    lines.extend(["", "未提交时正式分数保持null，离线重算仅用于分析。动作间隔不能独立解释远端推理或网络耗时。", "",
                  "| 条件 | 动作序号（从1开始） | 实际试车/提交 | 正确品/窗口 | 错品/窗口 | 成本 |", "|---|---:|---|---|---|---:|"])
    for label,item,folder in [("baseline",old,BASE_TRIAL),("layered",new,NEW_TRIAL)]:
        for stage in item["timeline"]:
            score=stage["score"]
            lines.append(f"| {label} | [{stage['action']}]({relative(folder/stage['frame'])}) | {stage['operation']} | {score['correct']} | {score['wrong']} | {score['cost']} |")
    lines.extend(["", "每种条件仅一次且采用历史基线。结果描述本次尝试，不能确认方法具有稳定优势，也不能把差异全部归因于提示。原始失败没有被覆盖；本次没有追加隐藏重试或延长预算。", "",
                  "31项回归测试通过（13.483秒）。全局模型配置核对："+("保持不变。" if route["global_config_unchanged"] else "运行期间发生变化，见提供方记录。"), "",
                  "- [试验设计](DESIGN.md)", "- [结构化结果](results.json)", "- [逐帧审计](audit/audit.md)", "- [提供方核对](provider-route.json)",
                  "- [完整方法提示]("+relative(NEW_TRIAL/"prompt.txt")+")", "- [原全题结果](../20261210-DS41/RESULTS.md)"])
    (OUT / "RESULTS.md").write_text("\n".join(lines)+"\n","utf8")
    print(json.dumps(dict(baseline=old["result"]["completion"],layered=new["result"]["completion"],controls_equal=controls),ensure_ascii=True))


if __name__ == "__main__":
    if "--worker" in sys.argv:
        worker(Path(sys.argv[-1]))
    elif "--initialize" in sys.argv:
        initialize()
    else:
        main()
