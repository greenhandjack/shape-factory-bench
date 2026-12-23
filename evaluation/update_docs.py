"""Refresh the marked README tables and the authored-task gallery from the live catalog."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation.suite import FAMILIES, INDEPENDENT, select, validate_catalog
from task_catalog import load_level

BEGIN = "<!-- suite:start -->"
END = "<!-- suite:end -->"


def table(rows):
    lines = ["| 编号 | 题名与规则 | 难度 · 题型 | 任务 | 初始画面 | 快捷键 |",
             "| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        lines.append(f"| {r['id']} | [{r['name']}]({r['prompt']}) | {r['difficulty']} · {FAMILIES[r['family']]} "
                     f"| {r['focus']} | [查看]({r['preview']}) | `{r['key']}` |")
    return "\n".join(lines)


def directory():
    groups = [("基础校准", select("calibration")), ("主测", select("main")),
              ("专项诊断（不计入默认测评）", select("diagnostic"))]
    return "\n\n".join(f"### {label} · {len(rows)} 题\n\n{table(rows)}" for label, rows in groups)


def gallery():
    parts = ["# 新增主测题 · 图览",
             "[返回完整题单](../README.md) · 点击题名打开题面，点击图片查看原图。所有窗口均要求零错品。"
             "维修题从交接存档开始，说明可选、不计分；正式提交并满足客观合同即自动通过。"]
    for row in select("main"):
        if row['id'] in INDEPENDENT:
            parts.extend([f"## [{row['id']} {row['name']}](../{row['prompt']}) · {row['difficulty']} 调度",
                          row['focus'] + '。17 个发运窗口、4 辆车、最多 100 次操作；初始排班、LOCAL 和 FULL 报价均须达标。',
                          f"`python play.py --level {row['id']}`，菜单快捷键 `{row['key']}`。",
                          f"[![独立调度初始画面](../{row['preview']})](../{row['preview']})"])
            continue
        if not row['prompt'].startswith('tasks/'):
            continue
        task = row["id"]
        level = load_level(task)
        prompt = row["prompt"].removeprefix("tasks/")
        image = row["preview"].removeprefix("tasks/")
        limit = f"，最多改 {level['max_changed_cells']} 格" if "max_changed_cells" in level else ""
        if 'retool_limit' in level:
            limit = f"，两单分别验收，换单最多改 {level['retool_limit']} 格"
        if 'upgrade_sites' in level:
            limit = ("，升级两台且六项预测须全对" if level.get("upgrade_count") == 2
                     else "，仅升级一台且三项预测须全对")
        parts.extend([f"## [{task} {row['name']}]({prompt}) · {row['difficulty']} {FAMILIES[row['family']]}",
                      row["focus"] + "。",
                      f"预算 {level['budget']}{limit}。预热 {level['warmup']} 拍，连续 {level['windows']} 个窗口，"
                      f"每窗 {level['window']} 拍、至少 {level['minimum']} 件合格品。`python play.py --level {task}`",
                      f"[![{task} 初始画面]({image})]({image})"])
    return "\n\n".join(parts) + "\n"


def generated():
    validate_catalog()
    readme = ROOT / "README.md"
    text = readme.read_text("utf8")
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.index(BEGIN) >= text.index(END):
        raise ValueError("Missing or ambiguous suite markers in README.md")
    prefix = text.split(BEGIN)[0]
    suffix = text.split(END)[1]
    return {readme: prefix + BEGIN + "\n\n" + directory() + "\n\n" + END + suffix,
            ROOT / "tasks/README.md": gallery()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on stale documentation without writing")
    args = parser.parse_args()
    for path, content in generated().items():
        if path.exists() and path.read_text("utf8") == content:
            continue
        if args.check:
            raise SystemExit(f"Stale: {path.name}. Run python evaluation/update_docs.py")
        path.write_text(content, encoding="utf8", newline="\n")
        print("Updated", path.relative_to(ROOT))
