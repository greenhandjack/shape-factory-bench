"""Build both indexes and the public scoreboard from one catalog and four frozen batches."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.scorecard import SCORING_POLICY
from evaluation.suite import BY_ID, read, select, validate_catalog

BASE = ROOT / "results"
ASTRA = ("astra-v1-auto", "astra-xsq-auto", "astra-bzz-auto")
DEEPSEEK = "deepseek-1214-auto"
SOURCES = {name: name.removesuffix("-auto") for name in ASTRA}
SOURCES[DEEPSEEK] = "deepseek-1214-original"


def csv_bytes(rows):
    buf = io.StringIO(newline="")
    fields = list(dict.fromkeys(k for row in rows for k in row))
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                         for k, v in row.items()})
    return buf.getvalue().encode("utf-8-sig")


def index(rows, expected, label):
    result = {}
    for row in rows:
        key = row["task"]
        if key in result:
            raise ValueError(f"{label}: duplicate {key}")
        result[key] = row
    if set(result) != set(expected):
        raise ValueError(f"{label}: missing or unexpected tasks {sorted(set(expected) ^ set(result))}")
    return result


def load_batch(name, active):
    root = BASE / name
    plan = read(root / "plan.json")
    delta = read(root / "policy-delta.json")
    rows = read(root / "summary.json")
    index(rows, plan["tasks"], name)
    if (not delta["original_files_unchanged"] or delta["new_model_calls"] != 0
            or delta["scoring_policy"] != SCORING_POLICY or delta["tasks"] != len(rows)
            or delta["automatic_pass"] != sum(c["automatic_pass"] for c in rows)):
        raise ValueError(f"{name}: inconsistent policy delta")
    for card in rows:
        task = card["task"]
        meta = BY_ID[task]
        passed = card["submitted"] and card["machine_pass"]
        decision = ("pass" if passed else "failed") if card["submitted"] else "unsubmitted"
        if (card["scoring_policy"] != SCORING_POLICY or card["automatic_pass"] is not passed
                or card["decision"] != decision or card["role"] != plan["tasks"][task]
                or card["family"] != meta["family"] or card["name"] != meta["name"]
                or card["level"] != meta["difficulty"]):
            raise ValueError(f"{name}/{task}: invalid verdict or metadata")
        # Preserve the historical assignment separately when the catalog promotes a task.
        card.update(batch_role=card["role"], role=meta["role"], in_formal_suite=task in active,
                    trace=f"{name}/{card['path']}/trace.txt", suite=plan["suite"])
    return [dict(batch=name, **row) for row in rows], delta


def compare(task, ds, astra):
    def config(row):
        return read(BASE / row["batch"] / row["path"] / "config.json")

    a, d = config(astra), config(ds)
    for key in ("level_sha256", "tool_sha256", "operation_cap", "action_limit"):
        if a[key] != d[key]:
            raise ValueError(f"{task}: mismatched {key}")
    same = all(a[k] == d[k] for k in ("input_sha256", "rules_sha256"))
    return dict(task=task, name=ds["name"], role=ds["role"],
                deepseek_auto_pass=ds["automatic_pass"], deepseek_decision=ds["decision"],
                astra_present=True, astra_auto_pass=astra["automatic_pass"],
                astra_decision=astra["decision"], astra_batch=astra["batch"],
                same_public_input=same, family=ds["family"], level=ds["level"],
                deepseek_trace=ds["trace"], astra_trace=astra["trace"])


def totals(rows):
    return dict(total=len(rows), deepseek_passed=sum(r["deepseek_auto_pass"] for r in rows),
                astra_passed=sum(r["astra_auto_pass"] for r in rows))


def summarize(rows, deltas):
    def model(key):
        counts = Counter(r[key + "_decision"] for r in rows)
        return dict(total=len(rows), passed=counts["pass"], decisions=dict(counts))

    pairs = Counter((r["deepseek_auto_pass"], r["astra_auto_pass"]) for r in rows)
    return dict(scoring_policy=SCORING_POLICY, new_model_calls=0, deepseek=model("deepseek"),
                astra_current_coverage=model("astra"), common=totals(rows),
                by_role={k: totals([r for r in rows if r["role"] == k]) for k in ("main", "calibration")},
                by_family={k: totals([r for r in rows if r["family"] == k])
                           for k in sorted({r["family"] for r in rows})},
                same_public_input=totals([r for r in rows if r["same_public_input"]]),
                different_public_input=[r["task"] for r in rows if not r["same_public_input"]],
                paired=dict(both_pass=pairs[True, True], astra_only=pairs[False, True],
                            deepseek_only=pairs[True, False], neither=pairs[False, False]),
                batches=deltas)


def report(s, sessions, actions):
    def line(title, group):
        n = group["total"]
        def rate(k):
            v = group[k + "_passed"]
            return f"{v}/{n}（{v/n:.1%}）"
        return f"| {title} | {rate('deepseek')} | {rate('astra')} |"

    p = s["paired"]
    d = s["deepseek"]["decisions"]
    if s["different_public_input"] != ["SF-047"]:
        raise ValueError("Public input differences changed. Review the comparison notes.")
    return f"""# FactoryReason · 统一自动评分结果

两套 Agent 均覆盖当前 {s['common']['total']} 题。按 **{SCORING_POLICY}** 离线复判，正式交卷且满足全部客观约束才通过。诊断文字可选，不计分。未新增模型调用。

| 题组 | DeepSeek V4.1 Flash 1214 | GPT-6 Astra |
| --- | ---: | ---: |
{line('全部正式题', s['common'])}
{line('主测', s['by_role']['main'])}
{line('校准', s['by_role']['calibration'])}
{line('其中 · 维修', s['by_family']['repair'])}
{line('其中 · 公开题面与规则摘要相同', s['same_public_input'])}

两者均通过 {p['both_pass']} 题，仅 Astra 通过 {p['astra_only']} 题，仅 DeepSeek 通过 {p['deepseek_only']} 题，均未通过 {p['neither']} 题。维修题和同题面子集已包含在总数中。

- [SF-042 的 Astra 轨迹](astra-xsq-auto/SF-042/01/trace.txt)中，产线达标，单独升级 A 的产量预测为 118，实测为 119，六项预测命中五项。该题是 Astra 唯一未通过的题目。
- DeepSeek 有 {d.get('failed', 0)} 题已提交但未达标，另有 {d.get('unsubmitted', 0)} 题达到[单次生成上限](deepseek-1214-auto/LENGTH-LIMITS.md)未交卷，后者包括 [SF-042](deepseek-1214-auto/SF-042/01/trace.txt)。
- 所有关卡的地图配置、工具定义及操作上限一致。SF-047 的[早期题面](deepseek-1214-auto/SF-047/01/rules.md)和[修订题面](astra-bzz-auto/SF-047/01/rules.md)在窗口目标标注和 inspect 说明上不同，两次均通过。客户端、渲染和上下文管理也有差异，结果反映两套 Agent 配置的表现。

## 逐题数据与复核

- [正式题逐题对照](automatic-comparison.csv) · [结构化汇总](automatic-summary.json) · [全部会话及轨迹路径](combined.csv)
- [Astra 首批](astra-v1-auto/REPORT.md) · [SF-041 至 SF-046](astra-xsq-auto/REPORT.md) · [SF-047 至 SF-052](astra-bzz-auto/REPORT.md)
- [DeepSeek 完整报告](deepseek-1214-auto/REPORT.md) · [逐题数据](deepseek-1214-auto/results.csv)
- [评分策略](../evaluation/automatic-scoring.md) · [复核命令](../evaluation/protocol-use.md) · [典型案例](../report/REPRESENTATIVE_CASES.md)

全量索引保留 {sessions} 个会话、{actions:,} 次操作。按 in_formal_suite 筛选正式记录，role 为当前题单角色，batch_role 为实测时角色。调度 V4 计入主测，V3 和 SF-002、004、005 只保留在历史记录中。轨迹路径相对于本目录。

## 原始实验归档

[Astra 首批](astra-v1/REPORT.md) · [第二批](astra-xsq/REPORT.md) · [第三批](astra-bzz/REPORT.md) · [DeepSeek](deepseek-1214-original/REPORT.md)

Astra 历史汇总按当时题单保存。前两批见[报告](README.astra-original.md)及[48 个会话](combined.astra-original.csv)，三批见[报告](README.pre-v1.2.md)及[54 个会话](combined.pre-v1.2.csv)。

历史报告保留原有诊断待评状态。各自动报告目录的 policy-delta.json 列出判定变化，regrade-origin.json 记录原始证据摘要。[DeepSeek 早期分析](deepseek-1214-original/FINDINGS.md)中的人工诊断规则仅适用于原实验。
"""


def generate(check=True):
    validate_catalog()
    active = [r["id"] for r in select()]
    combined, deltas = [], {}
    for batch in SOURCES:
        cards, deltas[batch] = load_batch(batch, active)
        combined.extend(cards)
    ds = index([r for r in combined if r["batch"] == DEEPSEEK], active, "DeepSeek")
    astra = index([r for r in combined if r["batch"] in ASTRA and r["in_formal_suite"]],
                  active, "Astra")
    rows = [compare(k, ds[k], astra[k]) for k in active]
    summary = summarize(rows, deltas)
    outputs = {"automatic-comparison.csv": csv_bytes(rows), "combined.csv": csv_bytes(combined),
               "automatic-summary.json": (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode(),
               "README.md": report(summary, len(combined), sum(r["actions"] for r in combined)).encode()}
    for name, data in outputs.items():
        path = BASE / name
        if check:
            if path.read_bytes() != data:
                raise ValueError(f"Stale {path}. Run python evaluation/summarize_automatic.py")
        else:
            path.write_bytes(data)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Only check committed outputs")
    print(generate(parser.parse_args().check)["common"])
