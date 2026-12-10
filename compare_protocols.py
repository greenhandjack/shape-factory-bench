"""Compare completed, matched model experiments using recorded interventions."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text("utf8"))


def cells(rows):
    return {(x,y):(kind,direction) for x,y,kind,direction in rows}


def intervention_metrics(folder, evidence):
    manifest = read(folder/"manifest.json")
    original = cells(read(folder/"snapshot/repairs"/manifest["lesson"]/"save.json"))
    final = cells(read(folder/"blueprint.json"))
    changed = {cell for cell in original.keys() | final.keys() if original.get(cell) != final.get(cell)}
    supported = set(); support_frames = {}; previous_cold_test = False
    for stage in evidence["stages"]:
        changes = stage["changes_since_previous_test"]
        if stage["operation"] != "test":
            continue
        if not previous_cold_test:
            previous_cold_test = True
            continue
        if len(changes) != 1:
            continue
        change = changes[0]; cell = tuple(change["cell"])
        before = tuple(change["before"]) if change["before"] else None
        after = tuple(change["after"]) if change["after"] else None
        if cell in changed and before == original.get(cell) and after == final.get(cell):
            supported.add(cell); support_frames[str(cell)] = stage["frame"]
    return dict(final_changed_cells=len(changed), independently_tested_cells=len(supported),
                isolated_intervention_coverage=len(supported)/len(changed) if changed else None,
                supporting_frames=support_frames,
                cold_tests=sum(stage["operation"] == "test" for stage in evidence["stages"]))


def collect(root):
    metadata = read(root/"metadata.json")
    if not metadata.get("completed_at"):
        raise ValueError("Experiment is incomplete: "+str(root))
    rows = []
    for job in metadata["plan"]:
        folder = root/"trials"/job["trial"]
        result = read(folder/"result.json")
        valid = result.get("evidence_verified") and result.get("valid_protocol") and not result.get("error")
        metrics = {}
        if result.get("submitted") and valid:
            packet = folder/"diagnosis-review/evidence.json"
            if not packet.exists():
                subprocess.run([sys.executable,"-B",str(ROOT/"review_packet.py"),str(folder)],check=True)
            metrics = intervention_metrics(folder,read(packet))
        rows.append(dict(trial=job["trial"],task_id=result["task_id"],valid=bool(valid),
                         submitted=result["submitted"],line_passed=bool(valid and result["submitted"] and result["score"]["passed"]),
                         completion=result["completion"],actions=result["actions"],wall_seconds=result["wall_seconds"],
                         usage=result.get("usage"),path=str(folder),**metrics))
    return metadata, rows


def summarize(rows):
    valid = [row for row in rows if row["valid"]]
    coverages = [row["isolated_intervention_coverage"] for row in valid if row.get("isolated_intervention_coverage") is not None]
    return dict(attempts=len(rows),valid_trials=len(valid),line_passed=sum(row["line_passed"] for row in valid),
                mean_actions=statistics.mean(row["actions"] for row in valid) if valid else None,
                mean_wall_seconds=statistics.mean(row["wall_seconds"] for row in valid) if valid else None,
                mean_isolated_intervention_coverage=statistics.mean(coverages) if coverages else None,
                total_actions=sum(row["actions"] for row in valid),total_wall_seconds=round(sum(row["wall_seconds"] for row in valid),1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline",type=Path)
    parser.add_argument("evidence",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    base,base_rows = collect(args.baseline.resolve())
    improved,improved_rows = collect(args.evidence.resolve())
    if base["protocol"] != "baseline" or improved["protocol"] != "evidence":
        raise ValueError("Expected baseline followed by evidence protocol")
    fixed = ["model","effort","provider","codex_version","python","pillow","timeout_seconds","hashes"]
    differences = [key for key in fixed if base.get(key) != improved.get(key)]
    if differences:
        raise ValueError("Experiments have unmatched controls: "+", ".join(differences))
    if [(j["lesson"],j["repeat"]) for j in base["plan"]] != [(j["lesson"],j["repeat"]) for j in improved["plan"]]:
        raise ValueError("Task/repetition plans do not match")
    data = dict(kind="exploratory_protocol_comparison",matched_controls=fixed,model=base["model"],effort=base["effort"],
                baseline=dict(protocol=base["protocol"],summary=summarize(base_rows),trials=base_rows),
                evidence=dict(protocol=improved["protocol"],summary=summarize(improved_rows),trials=improved_rows),
                diagnosis_scoring="AI-assisted drafts, if present, remain separate from pending human reviews",
                limitations=["Only three repetitions per condition in this experiment.",
                             "The secondary metric was selected after observing part of the baseline and before the evidence condition; exploratory, not confirmatory.",
                             "Intervention coverage measures recorded validation steps, not all semantic diagnostic correctness.",
                             "No claim that a fixed provider model name proves the exact remote model implementation."])
    lines = ["# 分步证据方法对照（探索性）", "", f"模型请求配置：{base['model']} / {base['effort']}。除方法提示外，模型配置、题目、工具和评测源码哈希一致。", "",
             "| 协议 | 有效尝试 | 自动产线通过 | 平均独立验证覆盖率 | 平均动作数 | 平均耗时/秒 |", "|---|---:|---:|---:|---:|---:|"]
    for key in ("baseline","evidence"):
        group=data[key]; stats=group["summary"]
        value=stats["mean_isolated_intervention_coverage"]
        coverage = f"{value:.1%}" if value is not None else "未完成可评分尝试"
        actions = f"{stats['mean_actions']:.1f}" if stats['mean_actions'] is not None else "—"
        wall = f"{stats['mean_wall_seconds']:.1f}" if stats['mean_wall_seconds'] is not None else "—"
        lines.append(f"| {group['protocol']} | {stats['valid_trials']}/{stats['attempts']} | {stats['line_passed']} | {coverage} | {actions} | {wall} |")
    lines.extend(["", "独立验证覆盖率：最终改动的格子中，有多少曾在相邻两次冷试车之间作为唯一改动，由原值改到最终值。它衡量记录到的干预证据，不自动给诊断打分。", "",
                  "| 协议 | 尝试 | 自动产线通过 | 独立验证格/最终改动格 | 冷试车数 | 动作数 |", "|---|---|---|---|---:|---:|"])
    for key in ("baseline","evidence"):
        for row in data[key]["trials"]:
            lines.append(f"| {key} | {row['trial']} | {row['line_passed']} | {row.get('independently_tested_cells','—')}/{row.get('final_changed_cells','—')} | {row.get('cold_tests','—')} | {row['actions']} |")
    lines.extend(["", "样本很少，且次要指标是在观察部分基线后固定的，不能当作预注册的确认性实验。模型请求名也不能证明远端实现身份。", "维修题的人工诊断评分仍待评阅；不能把自动产线通过率称作整题完成率。"])
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/"protocol-comparison.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n","utf8")
    (args.output/"protocol-comparison.md").write_text("\n".join(lines)+"\n","utf8")
    print(json.dumps({key:data[key]["summary"] for key in ("baseline","evidence")},ensure_ascii=False))


if __name__ == "__main__":
    main()
