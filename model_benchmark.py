"""Run independent image-only model trials, then audit their actual evidence.

Requires Python 3.11+, Pillow, and an authenticated Codex CLI. Credentials are
kept in a temporary private configuration and never copied into run artifacts.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib

from benchmark import run_worker
from run_store import source_files
from task_catalog import ROOT, TASKS, ORIGINAL, lesson_name, rules_for, task_id


ISOLATION = (
    "You are the subject of an independent image-only benchmark. "
    "Use only mcp__factory__factory. Do not access files, shell, network, other agents, "
    "reference solutions or previous runs. Start with observe, use the returned images "
    "for decisions, and finish with submit. Supply a diagnosis when the public task requires it."
)
EVIDENCE_PROTOCOL = (
    "\n\n执行方法提示（不包含题目答案）：先记录当前现象与验收差距，区分观察到的事实和假设。"
    "对每个故障假设选择可区分原因的最小试验，保存试验前后证据；必要时检查中间品或隔离支路。"
    "质量与产能分别验证，最后重新完整试车并核对最终改动数量。"
    "维修说明应引用实际观察和试验，避免把同时修改后的改善全部归因于某一个原因。"
)
LAYERED_PROTOCOL = (
    "\n\n执行方法提示（不含题目答案，适用于多层建造）："
    "先从本轮图片读出目标与来料，以屏幕左上、右上、右下、左下的固定顺序，"
    "逐层记下形状、颜色与空象限；不要混用观察方向和物流方向。"
    "把加工拆成可验证的子件，明确每次切割和旋转后的象限，再规划拼合与叠层。"
    "双输入设备逐项核对出口方向、后方输入和左侧输入，以及上下层顺序。"
    "先用少量设备和必要的推进、inspect验证关键子件，再保留已验证工段逐步接入。"
    "每次inspect应回答一个具体疑问；相同状态下重复检查没有新证据时，"
    "改做能够区分假设的小试验，避免长时间无工具推演。"
    "edit坐标和ticks使用整数，批次提交前检查占地、方向、范围及预算。"
    "完整试车后按同一象限顺序逐层对照ORDER和SAMPLE，优先定位首个差异的上游工段。"
    "在有限时间内先取得质量和最低产量通过，保留完整冷试车与submit的时间；"
    "若验收已通过，及时提交。所有结论以实际返回的图片为依据。"
)
PROTOCOL_HINTS = {"baseline": "", "evidence": EVIDENCE_PROTOCOL, "layered": LAYERED_PROTOCOL}


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", "utf8")


def frozen_rules(source_root, name):
    code = "import sys;from task_catalog import rules_for;sys.stdout.write(rules_for(sys.argv[1]))"
    env = dict(os.environ,PYTHONDONTWRITEBYTECODE="1",PYTHONIOENCODING="utf-8")
    return subprocess.check_output([sys.executable,"-B","-c",code,name],cwd=source_root,env=env).decode("utf8")


def should_stop_run(result):
    # Exhausting a task's declared budget after observations is a task outcome,
    # not evidence that independent later tasks are unavailable.
    if str(result.get("error","")).startswith("Wall-clock limit (") and result.get("actions",0)>0:
        return False
    return not result.get("actions") or not result.get("evidence_verified") or not result.get("valid_protocol") or bool(result.get("error"))


def load_resume(out, model, effort, provider):
    metadata=json.loads((out/"metadata.json").read_text("utf8"))
    if (metadata["model"],metadata["effort"],metadata["provider"])!=(model,effort,provider):
        raise ValueError("Resume requires the original model, effort and provider")
    snapshot=out/"runner-snapshot"
    for name,digest in metadata["hashes"].items():
        path=(snapshot/name).resolve()
        if not path.is_relative_to(snapshot.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Frozen experiment source is missing or changed: "+name)
    rows=[]
    for job in metadata["plan"]:
        folder=out/"trials"/job["trial"]
        if (folder/"result.json").exists():
            result=json.loads((folder/"result.json").read_text("utf8"))
            if result.get("trial")!=job["trial"] or not result.get("actions"):
                raise ValueError("Cannot automatically resume an unobserved or mismatched attempt")
            rows.append(result)
        elif folder.exists():
            raise ValueError("Unfinalized trial exists; inspect it instead of restarting an unknown operation")
    return metadata,rows


def inspect_events(path):
    events = []
    for line in path.read_text("utf8").splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            raise ValueError("Incomplete or malformed model event log")
    forbidden = []; errors = []; failed_calls = []; images = 0
    for event in events:
        if event.get("type") in {"error", "turn.failed"}:
            errors.append(event)
        item = event.get("item", {})
        kind = item.get("type")
        if kind in {"command_execution", "file_change", "web_search", "collab_tool_call"}:
            forbidden.append(kind)
        if kind == "mcp_tool_call":
            if item.get("server") != "factory" or item.get("tool") != "factory":
                forbidden.append(str(item.get("server"))+"/"+str(item.get("tool")))
            if event.get("type") == "item.completed" and item.get("status") == "completed":
                images += sum(part.get("type") == "image" for part in (item.get("result") or {}).get("content", []))
            if event.get("type") == "item.completed" and item.get("status") == "failed":
                failed_calls.append(item.get("error"))
    return dict(non_factory_tools=forbidden, event_errors=errors, failed_tool_calls=failed_calls, image_returns=images,
                usage=[event.get("usage") for event in events if event.get("type") == "turn.completed"])


def private_config(config, model, effort, python, folder, name, source_root=None):
    provider = config.get("model_provider", "openai")
    source_root = ROOT if source_root is None else Path(source_root)
    lines = [f"model = {json.dumps(model)}", f"model_provider = {json.dumps(provider)}",
             f"model_reasoning_effort = {json.dumps(effort)}", 'approval_policy = "never"',
             'sandbox_mode = "read-only"', 'web_search = "disabled"', "project_doc_max_bytes = 0",
             'skills.include_instructions = false', 'skills.bundled.enabled = false',
             'developer_instructions = ' + json.dumps(ISOLATION)]
    if config.get("model_catalog_json"):
        lines.append("model_catalog_json = "+json.dumps(config["model_catalog_json"]))
    lines.append("[features]")
    for feature in ("shell_tool", "unified_exec", "code_mode_host", "apps", "plugins", "browser_use",
                    "computer_use", "multi_agent", "image_generation", "workspace_dependencies", "memories", "skill_search", "hooks"):
        lines.append(feature+" = false")
    if provider in config.get("model_providers", {}):
        lines.append("[model_providers."+provider+"]")
        for key,value in config["model_providers"][provider].items():
            if isinstance(value,(str,int,float,bool)):
                lines.append(key+" = "+json.dumps(value))
    lines.extend(["[mcp_servers.factory]", "command = "+json.dumps(python),
                  "args = "+json.dumps(["-B",str(source_root/"mcode_factory_mcp.py"),str(folder),name]),
                  "startup_timeout_sec = 30", "tool_timeout_sec = 60", 'enabled_tools = ["factory"]',
                  'default_tools_approval_mode = "auto"',
                  '[mcp_servers.factory.tools.factory]', 'approval_mode = "auto"'])
    for skill_path in (Path.home()/".agents/skills").glob("**/SKILL.md"):
        lines.extend(['[[skills.config]]', 'path = '+json.dumps(str(skill_path)), 'enabled = false'])
    return "\n".join(lines)+"\n"


def finalize_trial(folder, name, metadata, elapsed, exit_code, runtime_error=None):
    scoring = (
        "import json,sys;from pathlib import Path;from judge import replay;"
        "p=Path(sys.argv[1]);f=p/'actions.jsonl';"
        "rows=[json.loads(s) for s in f.read_text('utf8').splitlines()] if f.exists() else [];"
        "g=replay(rows);submitted=any(isinstance(r['request'],dict) and r['request'].get('op')=='submit' "
        "and r['result']=='OK' for r in rows);"
        "print(json.dumps({'score':g.score() if submitted else None,'blueprint':g.blueprint(),"
        "'submitted':submitted,'actions':len(rows)}))"
    )
    env = dict(os.environ, FACTORY_LESSON="" if name == ORIGINAL else name, PYTHONDONTWRITEBYTECODE="1")
    evaluator = folder/"snapshot"
    if not evaluator.exists():
        evaluator = folder.parent.parent/"runner-snapshot"
    scored = json.loads(subprocess.check_output([sys.executable,"-B","-c",scoring,str(folder)],cwd=evaluator,env=env,text=True))
    event_data = inspect_events(folder/"events.jsonl")
    valid_protocol = not event_data["non_factory_tools"] and event_data["image_returns"] == scored["actions"] and scored["actions"] > 0
    error = runtime_error or (json.dumps(event_data["event_errors"][-1],ensure_ascii=False) if event_data["event_errors"] else
                              json.dumps(event_data["failed_tool_calls"][-1],ensure_ascii=False) if event_data["failed_tool_calls"] else
                              f"Model process exited with {exit_code}" if exit_code else None)
    result = dict(task_id=task_id(name), lesson=name, agent=metadata["codex_version"], model=metadata["model"],
                  thinking=metadata["effort"], protocol=metadata["protocol"],
                  submitted=scored["submitted"], score=scored["score"], actions=scored["actions"],
                  wall_seconds=elapsed, exit=exit_code, valid_protocol=valid_protocol, error=error,
                  evidence_status="observed" if scored["actions"] else "environment_excluded", **event_data)
    dump(folder/"blueprint.json",scored["blueprint"])
    dump(folder/"result.json",result)
    if scored["actions"]:
        audit = run_worker("audit",name,folder)
        dump(folder/"audit.json",audit)
        result["evidence_verified"] = audit["ok"]
        result["completion"] = audit.get("completion","evidence_failed")
        result["diagnosis"] = audit.get("diagnosis")
        if not audit["ok"]:
            result["error"] = result["error"] or audit.get("error")
    else:
        result.update(evidence_verified=False,completion="environment_excluded",diagnosis=None)
    # A transport/protocol failure cannot be reported as a completed model success.
    if error or not valid_protocol:
        result["completion"] = "environment_excluded" if not scored["actions"] else "execution_error"
    if str(error or "").startswith("Wall-clock limit (") and scored["actions"]:
        result["completion"] = "budget_exhausted"
    dump(folder/"result.json",result)
    from replay_view import write_view
    write_view(folder)
    return result


def write_summary(out, metadata, rows):
    valid = [r for r in rows if r["evidence_verified"] and r["valid_protocol"] and not r["error"]]
    data = dict(metadata=metadata, attempted=len(rows), planned=len(metadata["plan"]),
                evidence_valid_trials=len(valid), automatically_passed=sum(bool(r["score"] and r["score"]["passed"]) for r in valid),
                diagnosis_pending_review=sum(r["completion"] == "diagnosis_pending_review" for r in valid), results=rows)
    dump(out/"summary.json",data)
    lines = ["# 独立模型盲测", "", f"配置：{metadata['model']} / {metadata['effort']} / {metadata['protocol']}；{metadata['codex_version']}。",
             f"已尝试 {len(rows)}/{len(metadata['plan'])}；证据和执行有效 {len(valid)}；自动产线通过 {data['automatically_passed']}。", "",
             "每次独立上下文、空工作目录、仅 factory 图片接口；未提供参考解、历史轨迹或内部状态文本。", "",
             "| 尝试 | 题目 | 状态 | 合格/窗口 | 错品/窗口 | 改动格 | 操作数 | 秒 |", "|---|---|---|---|---|---:|---:|---:|"]
    for row in rows:
        score = row["score"] or {}
        lines.append(f"| [{row['trial']}](trials/{row['trial']}/replay.html) | {row['task_id']} | {row['completion']} | {score.get('correct','—')} | {score.get('wrong','—')} | {score.get('changed_cells','—')} | {row['actions']} | {row['wall_seconds']} |")
    lines.extend(["", "自动产线通过不代表维修诊断四项全部得分；diagnosis_pending_review 保留待人工评阅状态。", "本次样本数量有限，不用于宣称稳定排名；不同提示协议单独报告。"])
    (out/"REPORT.md").write_text("\n".join(lines)+"\n","utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--levels", nargs="+", type=lesson_name, choices=TASKS, default=["shift-change"])
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--model")
    parser.add_argument("--effort")
    parser.add_argument("--protocol", choices=list(PROTOCOL_HINTS), default="baseline")
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--resume",type=Path,help="Continue unseen planned tasks; never rerun a finalized trial")
    args = parser.parse_args()
    if args.repeat < 1 or args.timeout < 1 or len(set(args.levels)) != len(args.levels):
        parser.error("repeat/timeout must be positive and levels unique")
    user_home = Path(os.environ.get("CODEX_HOME",str(Path.home()/".codex")))
    config = tomllib.loads((user_home/"config.toml").read_text("utf8"))
    codex = Path.home()/"AppData/Roaming/npm/node_modules/@openai/codex/node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin/codex.exe"
    if not codex.is_file():
        parser.error("Codex executable not found")
    model = args.model or config.get("model")
    if not model:
        parser.error("Configure a model or supply --model")
    effort = args.effort or config.get("model_reasoning_effort","high")
    if args.resume:
        if args.out:
            parser.error("Use either --out or --resume")
        out=args.resume.resolve()
        metadata,rows=load_resume(out,model,effort,config.get("model_provider","openai"))
        if metadata.get("completed_at"):
            print("ALREADY_COMPLETE "+str(out)); return 0
        plan=metadata["plan"];snapshot=out/"runner-snapshot"
        args.timeout=metadata["timeout_seconds"];args.protocol=metadata["protocol"]
        metadata.setdefault("resumptions",[]).append(dict(at=datetime.now(timezone.utc).isoformat(),
            driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            reason="Continue unstarted tasks under the original frozen evaluator; finalized results preserved"))
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        out = (args.out or ROOT/"model_runs"/stamp).resolve()
        out.mkdir(parents=True,exist_ok=False)
        plan = [dict(trial=f"{number:02}-{task_id(name)}-r{repeat:02}",lesson=name,repeat=repeat)
                for number,(name,repeat) in enumerate(((n,r) for r in range(1,args.repeat+1) for n in args.levels),1)]
        files = sorted(set(source_files()+["run_store.py","mcode_factory_mcp.py","model_benchmark.py","benchmark.py"]))
        snapshot = out/"runner-snapshot"
        for relative in files:
            dest = snapshot/relative; dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/relative,dest)
        metadata = dict(schema_version=1, model=model, effort=effort, protocol=args.protocol,
                        protocol_hint=PROTOCOL_HINTS[args.protocol], provider=config.get("model_provider","openai"),
                        codex_version=subprocess.check_output([str(codex),"--version"],text=True).strip(),
                        python=sys.version, pillow=__import__("PIL").__version__, timeout_seconds=args.timeout,
                        started_at=datetime.now(timezone.utc).isoformat(), plan=plan,
                        hashes={relative:hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() for relative in files})
        rows=[]
    dump(out/"metadata.json",metadata)
    print("RUN_DIRECTORY "+str(out),flush=True)
    for job in plan:
        if any(row["trial"]==job["trial"] for row in rows):
            continue
        name = job["lesson"]; folder = out/"trials"/job["trial"]; folder.mkdir(parents=True)
        prompt = frozen_rules(snapshot,name)+metadata.get("protocol_hint",PROTOCOL_HINTS[args.protocol])
        (folder/"prompt.txt").write_text(prompt,"utf8")
        dump(out/"execution.json",dict(active=job,completed=[r["trial"] for r in rows],status="running"))
        with tempfile.TemporaryDirectory(prefix="shape-blind-trial-") as temp:
            private = Path(temp); isolated = private/"codex-home"; work = private/"workspace"
            isolated.mkdir(); work.mkdir()
            if (user_home/"auth.json").is_file():
                shutil.copy2(user_home/"auth.json",isolated/"auth.json")
            trial_config = dict(config)
            if config.get("model_catalog_json"):
                catalog = Path(config["model_catalog_json"])
                if not catalog.is_absolute():
                    catalog = user_home/catalog
                shutil.copy2(catalog,isolated/"model-catalog.json")
                trial_config["model_catalog_json"] = "model-catalog.json"
            (isolated/"config.toml").write_text(private_config(trial_config,model,effort,sys.executable,folder,name,snapshot),"utf8")
            env = dict(os.environ,CODEX_HOME=str(isolated),PYTHONDONTWRITEBYTECODE="1",PYTHONIOENCODING="utf-8")
            for key in ("FACTORY_LESSON","FACTORY_RUN","CODEX_THREAD_ID","CODEX_INTERNAL_ORIGINATOR_OVERRIDE"):
                env.pop(key,None)
            cmd = [str(codex),"exec","--json","--ephemeral","--skip-git-repo-check","--ignore-rules",
                   "--color","never","-C",str(work),"-o",str(folder/"final.txt"),"-"]
            print("START "+job["trial"],flush=True)
            started = time.monotonic(); error = None
            with (folder/"events.jsonl").open("wb") as stdout,(folder/"stderr.log").open("wb") as stderr:
                proc = subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=stdout,stderr=stderr,env=env)
                try:
                    proc.communicate(prompt.encode("utf8"),timeout=args.timeout)
                except subprocess.TimeoutExpired:
                    subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],capture_output=True)
                    proc.wait(timeout=20); error = f"Wall-clock limit ({args.timeout} seconds)"
            elapsed = round(time.monotonic()-started,1)
        result = finalize_trial(folder,name,metadata,elapsed,proc.returncode,error)
        result["trial"] = job["trial"]; result["repeat"] = job["repeat"]
        dump(folder/"result.json",result)
        rows.append(result); write_summary(out,metadata,rows)
        print("FINISH "+json.dumps({k:result[k] for k in ("trial","completion","score","actions","wall_seconds","error")},ensure_ascii=False),flush=True)
        if should_stop_run(result):
            dump(out/"execution.json",dict(active=None,completed=[r["trial"] for r in rows],status="environment_blocked"))
            print("STOP environment/evidence issue; remaining trials have not been started",flush=True)
            return 1
    metadata["completed_at"] = datetime.now(timezone.utc).isoformat()
    dump(out/"metadata.json",metadata); write_summary(out,metadata,rows)
    dump(out/"execution.json",dict(active=None,completed=[r["trial"] for r in rows],status="completed"))
    print("COMPLETE "+str(out),flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
