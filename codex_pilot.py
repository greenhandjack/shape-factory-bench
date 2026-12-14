"""Run a fresh, image-only Codex App Server thread against the factory."""
import argparse
import base64
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import tempfile
import threading
import time

from mcode_factory_mcp import schema_for
from replay_view import write_view
from task_catalog import LAYER_TASKS, ROOT, rules_for, lesson_name, task_id


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf8")


def append(path, data):
    with path.open("a", encoding="utf8") as f:
        print(json.dumps(data, ensure_ascii=False), file=f)


def play(lesson, model, preflight, dispatch=None):
    folder = ROOT/"codex_runs"/lesson/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    if not preflight:
        folder.mkdir(parents=True)
    if dispatch:
        game = dispatch.start(folder)
        rules = dispatch.scenario.rules
        identifier = lesson
    else:
        os.environ["FACTORY_LESSON"] = lesson
        from session import Session
        from judge import replay
        game = Session()
        rules = rules_for(lesson)
        identifier = task_id(lesson)
    exe = shutil.which("codex")
    if not exe:
        raise RuntimeError("Codex CLI is unavailable")
    version = subprocess.check_output([exe,"--version"],encoding="utf8",stderr=subprocess.DEVNULL).strip()
    settings = {
        "project_doc_max_bytes":0, "web_search":"disabled", "model_reasoning_effort":"high",
        "skills.include_instructions":False, "skills.bundled.enabled":False,
        "memories.use_memories":False, "memories.generate_memories":False,
        "tools.update_plan.enabled":False, "history.persistence":"none", "notify":[],
    }
    for feature in ["shell_tool","unified_exec","view_image","image_generation","apps","plugins",
                    "multi_agent","multi_agent_v2","memories","browser_use","computer_use","code_mode"]:
        settings["features."+feature] = False
    cmd = [exe,"app-server","--stdio"]
    for name, value in settings.items():
        cmd.extend(["-c",name+"="+json.dumps(value)])
    env = {k:v for k,v in os.environ.items() if not k.startswith(("CODEX_THREAD","CODEX_SESSION",
            "CODEX_TOOL_CALL","CODEX_INTERNAL","MINIMAX","DEEPSEEK"))}
    tool = dict(type="function",name="factory",deferLoading=False)
    if dispatch:
        tool.update(dispatch.tool)
    else:
        tool.update(description="Operate the factory. Read the returned PNG. Start with observe and finish with submit.",
                    inputSchema=schema_for(lesson))
    counts = Counter()
    usage = {}
    status = "setup_error"
    reason = ""
    isolated = False
    then = None
    account_home = Path(os.environ.get("CODEX_HOME",Path.home()/".codex"))
    with (tempfile.TemporaryDirectory(prefix="game-",ignore_cleanup_errors=True) as work,
          tempfile.TemporaryDirectory(prefix="factory-profile-",dir=account_home/"tmp") as private):
        # A private profile holds no config, instructions, past threads, MCP servers or memory.
        # A same-volume link lets the official CLI use its existing login without reading tokens here.
        os.link(account_home/"auth.json",Path(private)/"auth.json")
        env["CODEX_HOME"]=private
        proc = subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                stderr=None if preflight else subprocess.DEVNULL)
        events = queue.Queue()
        def pump():
            for line in proc.stdout:
                try: events.put(json.loads(line))
                except ValueError: continue
            events.put(None)
        threading.Thread(target=pump,daemon=True).start()
        def send(obj):
            proc.stdin.write(json.dumps(obj).encode()+b"\n");proc.stdin.flush()
        def event(deadline):
            try: msg=events.get(timeout=max(0.01,deadline-time.monotonic()))
            except queue.Empty: raise TimeoutError
            if msg is None: raise RuntimeError("Codex App Server exited")
            return msg
        def rpc(number,method,params):
            send({"id":number,"method":method,"params":params})
            deadline=time.monotonic()+65
            while True:
                msg=event(deadline)
                if msg.get("id")==number and "method" not in msg:
                    if "error" in msg: raise RuntimeError(str(msg["error"].get("message","RPC error"))[:500])
                    return msg["result"]
        try:
            rpc(1,"initialize",{"clientInfo":{"name":"factory_eval","version":"1.0"},
                                "capabilities":{"experimentalApi":True}})
            send({"method":"initialized","params":{}})
            start = rpc(2,"thread/start",{"model":model,"modelProvider":"openai","cwd":work,
                      "ephemeral":True,"approvalPolicy":"never","sandbox":"read-only","environments":[],
                      "selectedCapabilityRoots":[],"dynamicTools":[tool],"allowProviderModelFallback":False,
                      "developerInstructions":"Use only the factory tool for this game."})
            thread = start["thread"]
            isolated = (thread["ephemeral"] and not thread.get("forkedFromId") and not thread.get("parentThreadId")
                        and not thread.get("turns") and not start.get("instructionSources")
                        and start["model"]==model and start["modelProvider"]=="openai")
            if not isolated:
                raise RuntimeError("Isolation preflight failed: "+str({k:start.get(k) for k in
                    ["instructionSources","model","modelProvider"]})+"; ephemeral="+str(thread.get("ephemeral")))
            config = dict(task_id=identifier,agent=version,model=model,reasoning="high",ephemeral=True,empty_workdir=True,
                          forked_from=thread.get("forkedFromId"),parent_thread=thread.get("parentThreadId"),
                          prior_turns=len(thread.get("turns",[])),local_instruction_sources=start.get("instructionSources",[]),
                          environments=[],settings=settings,registered_dynamic_tools=["factory"],
                          thread_id=thread["id"],rules_sha256=hashlib.sha256(rules.encode()).hexdigest(),
                          timeout_seconds=1800,action_limit=game.action_limit)
            if preflight:
                print("Clean thread verified:",model,version);return True
            save(folder/"config.json",config)
            (folder/"rules.md").write_text(rules,encoding="utf8")
            then=time.monotonic()
            rpc(3,"turn/start",{"threadId":thread["id"],"input":[{"type":"text","text":rules}],
                                "effort":"high","environments":[]})
            while True:
                msg=event(then+1800)
                method=msg.get("method");p=msg.get("params",{})
                if method=="item/tool/call":
                    if dispatch and game.closed:
                        send({"id":msg["id"],"result":{"success":False,"contentItems":[
                              {"type":"inputText","text":"班次已锁定。"}]}})
                        continue
                    if game.exhausted:
                        status="action_limit";reason="Game action budget exhausted"
                        break
                    if p["tool"]!="factory" or p["threadId"]!=thread["id"] or len(game.actions)>=500:
                        raise RuntimeError("Unexpected tool, thread or action limit")
                    reply=game.act(p["arguments"])
                    png=base64.b64decode(reply["image"])
                    filename=f"frame-{len(game.actions)-1:03}.png"
                    if not dispatch:
                        (folder/filename).write_bytes(png)
                        append(folder/"actions.jsonl",dict(**game.actions[-1],frame=filename))
                    send({"id":msg["id"],"result":{"success":True,"contentItems":[
                        {"type":"inputText","text":reply.get("feedback",reply["message"])},
                        {"type":"inputImage","imageUrl":"data:image/png;base64,"+reply["image"]}]}})
                    append(folder/"screens.jsonl",dict(call_id=p["callId"],frame=filename,
                           sha256=hashlib.sha256(png).hexdigest()))
                elif "id" in msg and method:
                    raise RuntimeError("Unexpected server request: "+method)
                elif method=="item/started":
                    item=p["item"];kind=item["type"];counts[kind]+=1
                    if kind not in {"userMessage","agentMessage","reasoning","dynamicToolCall","functionCallOutput","contextCompaction"}:
                        raise RuntimeError("Unexpected execution item: "+kind)
                    if kind=="dynamicToolCall" and item.get("tool")!="factory":
                        raise RuntimeError("Unexpected dynamic tool")
                elif method=="thread/tokenUsage/updated":
                    usage=p.get("tokenUsage",{}).get("total",{})
                elif dispatch and method=="item/completed" and p["item"]["type"]=="agentMessage":
                    append(folder/"messages.jsonl",{"text":p["item"].get("text","")})
                elif method=="turn/completed":
                    status=p["turn"]["status"]
                    reason=(p["turn"].get("error") or {}).get("message","")[:500]
                    break
                elif method=="error" and not p.get("willRetry"):
                    reason=p.get("error",{}).get("message","")[:500]
        except TimeoutError:
            status="timeout";reason="Turn deadline" if then else "Setup deadline"
        except (RuntimeError,OSError,ValueError) as err:
            status="runtime_error";reason=str(err)[:600]
        finally:
            proc.stdin.close()
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=12)
    if preflight:
        print(reason);return False
    if dispatch:
        elapsed=round(time.monotonic()-then,1) if then else None
        res=dispatch.scenario.replay(folder)
        res.update(task_id=identifier,lesson=lesson,model=model,agent=version,thinking="high",
                   status=status,reason=reason,isolation_verified=isolated,wall_seconds=elapsed,
                   event_counts=counts,usage=usage)
        save(folder/"result.json",res)
        print(folder,flush=True)
        print(json.dumps(res,ensure_ascii=True))
        return isolated and res["submitted"] and status=="completed"
    records=[json.loads(s) for s in (folder/"actions.jsonl").read_text("utf8").splitlines()] if game.actions else []
    check=replay(records)
    assert check.blueprint()==game.game.blueprint() and check.score()==game.game.score()
    verified=Session.for_replay(records)
    for index,record in enumerate(records,1):
        reply=verified.act(record["request"])
        if reply["message"]!=record["result"] or base64.b64decode(reply["image"])!=(folder/record["frame"]).read_bytes():
            raise RuntimeError(f"Replay differs at action {index}")
    assert verified.closed==game.closed and verified.submission_score==game.submission_score
    res=dict(task_id=task_id(lesson),lesson=lesson,model=model,agent=version,thinking="high",visual_feedback="layer-view-v1",
             status=status,reason=reason,isolation_verified=isolated,submitted=game.closed,
             score=(verified.submission_score or check.score()) if game.closed else None,actions=len(records),
             verified_frames=len(records),
             wall_seconds=round(time.monotonic()-then,1) if then else None,
             event_counts=counts,usage=usage)
    save(folder/"result.json",res);save(folder/"blueprint.json",check.blueprint());write_view(folder)
    print(folder);print(json.dumps(res,ensure_ascii=True))
    return isolated and game.closed and status=="completed"


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson",type=lesson_name,choices=LAYER_TASKS);parser.add_argument("--model",default="gpt-6-astra")
    parser.add_argument("--preflight",action="store_true");args=parser.parse_args()
    raise SystemExit(0 if play(args.lesson,args.model,args.preflight) else 1)
