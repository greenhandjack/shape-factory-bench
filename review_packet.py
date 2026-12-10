"""Build a private, evidence-linked diagnosis review packet after a real trial.

No automatic keyword scoring. Host-reconstructed facts are labeled separately
from the actual screenshots and tests that reached the model.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CRITERIA = [
    ("assembly", "装配定位", "指出具体工段及受影响的两层，并用逐层对照或单独修改的效果印证"),
    ("color", "颜色定位", "追溯顶层星形上色路径，用实际颜色与目标颜色解释改动"),
    ("capacity", "产能定位", "定位正确品来路的慢工序，给出节拍、隔离或前后产量依据"),
    ("verification", "最终验证", "报告各窗口合格/错品数，解释单件抽样与整批验收为何不同"),
]


def extract(folder):
    manifest = json.loads((folder/"manifest.json").read_text("utf8"))
    os.environ["FACTORY_LESSON"] = manifest["lesson"]
    sys.path.insert(0, str(folder/"snapshot"))
    from session import Session
    from engine import LEVEL, SAVED_LAYOUT
    session = Session()
    previous_test = dict(SAVED_LAYOUT)
    stages = []; inspections = []
    rows = [json.loads(line) for line in (folder/"actions.jsonl").read_text("utf8").splitlines()]
    for index,row in enumerate(rows):
        req = row["request"]; reply = session.act(req)
        if reply["message"] != row["result"]:
            raise ValueError("Evidence changed while extracting review packet")
        if row["result"] != "OK":
            continue
        if req["op"] == "inspect":
            inspections.append(dict(action=index,frame=row["frame"],cell=[req["x"],req["y"]],tick=session.game.tick))
        if req["op"] in {"test","submit"}:
            score,sample = session.game.cold_test()
            current = session.game.layout
            delta = [dict(cell=list(cell),before=previous_test.get(cell),after=current.get(cell))
                     for cell in sorted(previous_test.keys() | current.keys()) if previous_test.get(cell) != current.get(cell)]
            product = sample[1] if sample else None
            layers = [dict(layer=i+1,actual=actual,target=target,matches=actual == target)
                      for i,(actual,target) in enumerate(zip(product.split(":"),LEVEL["target"].split(":")))] if product else []
            stages.append(dict(action=index,frame=row["frame"],operation=req["op"],score=score,
                               sample=list(sample) if sample else None,layer_comparison=layers,
                               changes_since_previous_test=delta,
                               single_cell_intervention=len(delta) == 1))
            previous_test = dict(current)
    return dict(task_id=manifest["task_id"],lesson=manifest["lesson"],stages=stages,
                inspections=inspections,source="Host replay of recorded actions; model observations remain the linked PNGs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--worker",action="store_true",help=argparse.SUPPRESS)
    args = parser.parse_args(); folder = args.run.resolve()
    if args.worker:
        print(json.dumps(extract(folder),ensure_ascii=False))
        return
    result = json.loads((folder/"result.json").read_text("utf8"))
    if not result.get("submitted"):
        parser.error("Review packet requires a completed, submitted trajectory")
    from benchmark import run_worker
    audit = run_worker("audit",result["lesson"],folder)
    if not audit["ok"]:
        raise ValueError("Evidence audit failed: "+audit.get("error","unknown"))
    env = dict(os.environ,PYTHONDONTWRITEBYTECODE="1",PYTHONIOENCODING="utf-8")
    data = json.loads(subprocess.check_output([sys.executable,"-B",str(Path(__file__).resolve()),str(folder),"--worker"],env=env,encoding="utf8"))
    output = args.output or folder/"diagnosis-review"
    output.mkdir(parents=True,exist_ok=False)
    data["model_diagnosis"] = audit["diagnosis"]
    data["audit"] = dict(verified_frames=audit["verified_frames"],snapshot_verified=audit["snapshot_verified"],tool_scope_verified=audit["tool_scope_verified"])
    (output/"evidence.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n","utf8")
    blank = dict(status="pending_human_review",reviewer=None,score=None,
                 criteria=[dict(key=key,title=title,criterion=criterion,score=None,evidence=[],reason=None)
                           for key,title,criterion in CRITERIA])
    (output/"rubric.json").write_text(json.dumps(blank,ensure_ascii=False,indent=2)+"\n","utf8")
    lines = [f"# {data['task_id']} 诊断评阅证据包", "", "此包是宿主重放的证据索引，不自动给诊断打分。人工评分表保持空白。",
             "产品编码及逐层比较来自宿主重算，不能声称模型收到了这些结构化文本；模型实际输入见原始 PNG。", "",
             "## 模型提交的诊断", "", "````text", audit["diagnosis"] or "（无）", "````", "",
             "## 实际试车与提交", "", "| 动作序号 | 画面 | 操作 | 合格/窗口 | 错品/窗口 | 相比上次试车改动格 | 最后一件逐层匹配 |",
             "|---:|---|---|---|---|---:|---|"]
    for stage in data["stages"]:
        frame = Path(os.path.relpath(folder/stage["frame"],output)).as_posix()
        matches = ", ".join(f"L{layer['layer']}={'正确' if layer['matches'] else '错误'}" for layer in stage["layer_comparison"])
        lines.append(f"| {stage['action']} | [{stage['frame']}]({frame}) | {stage['operation']} | {stage['score']['correct']} | {stage['score']['wrong']} | {len(stage['changes_since_previous_test'])} | {matches or '无样品'} |")
    lines.extend(["", "## 实际设备检查", ""])
    for item in data["inspections"]:
        frame = Path(os.path.relpath(folder/item["frame"],output)).as_posix()
        lines.append(f"- 动作 {item['action']}：检查 {item['cell']}，现场第 {item['tick']} 拍，[画面]({frame})。")
    lines.extend(["", "## 人工评分项（各 1 分）", ""])
    for _,title,criterion in CRITERIA:
        lines.append(f"- {title}：{criterion}。得分待评，需填写实际帧号与理由。")
    (output/"REVIEW.md").write_text("\n".join(lines)+"\n","utf8")
    print(output.resolve())


if __name__ == "__main__":
    main()
