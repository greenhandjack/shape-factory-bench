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

import sys
from text_session import Recorder, public_input, TIMEOUT, sha, save, now


def run(task, folder, model, parallel):
    log=Recorder(task,folder)
    game=log.game
    rules=public_input(game)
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
    tool=dict(type="function", deferLoading=False, **game.tool)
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
                                stderr=subprocess.DEVNULL)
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
            config = dict(agent=version,model=model,provider=start['modelProvider'],reasoning="high",
                          ephemeral=True,empty_workdir=True,prior_turns=0,local_instruction_sources=[],
                          environments=[],settings=settings,registered_dynamic_tools=["factory"],
                          isolation_verified=isolated,thread_id=thread["id"],temperature="provider_default",
                          adapter_sha256=sha(Path(__file__).read_bytes()),parallel_limit=parallel)
            log.start(config)
            then=log.started
            rpc(3,"turn/start",{"threadId":thread["id"],"input":[{"type":"text","text":rules}],
                                "effort":"high","environments":[]})
            while True:
                msg=event(then+TIMEOUT)
                method=msg.get("method");p=msg.get("params",{})
                if method=="item/tool/call":
                    if p["tool"]!="factory" or p["threadId"]!=thread["id"]:
                        raise RuntimeError("Unexpected tool or thread")
                    if game.closed:
                        log.event('after_lock',request=p["arguments"])
                        send({"id":msg["id"],"result":{"success":False,"contentItems":[
                              {"type":"inputText","text":"班次已锁定。"}]}})
                        continue
                    if log.n>=game.cap:
                        status="action_limit";reason="Game action budget exhausted"
                        break
                    receipt,image=log.call(p["arguments"],p["callId"])
                    send({"id":msg["id"],"result":{"success":True,"contentItems":[
                        {"type":"inputText","text":receipt},
                        {"type":"inputImage","imageUrl":"data:image/png;base64,"+image}]}})
                elif "id" in msg and method:
                    raise RuntimeError("Unexpected server request: "+method)
                elif method=="item/started":
                    item=p["item"];kind=item["type"];counts[kind]+=1
                    if kind not in {"userMessage","agentMessage","reasoning","dynamicToolCall","functionCallOutput","contextCompaction"}:
                        raise RuntimeError("Unexpected execution item: "+kind)
                    if kind=="dynamicToolCall" and item.get("tool")!="factory":
                        raise RuntimeError("Unexpected dynamic tool")
                elif method=="thread/tokenUsage/updated":
                    log.usage=p.get("tokenUsage",{}).get("total",{})
                    log.event('usage',total=log.usage)
                elif method=="item/completed" and p["item"]["type"]=="agentMessage":
                    log.event("message",phase=p["item"].get("phase"),text=p["item"].get("text",""))
                elif method=="turn/completed":
                    status=p["turn"]["status"]
                    reason=(p["turn"].get("error") or {}).get("message","")[:500]
                    break
                elif method=="error":
                    err=p.get("error",{}).get("message","")[:500]
                    log.event('service_error',retry=p.get('willRetry'),message=err)
                    if not p.get("willRetry"):
                        reason=err
                elif method=="model/rerouted":
                    raise RuntimeError("Model rerouted")
        except TimeoutError:
            status="timeout";reason="Turn deadline" if then else "Setup deadline"
        except (RuntimeError,OSError,ValueError) as err:
            status="runtime_error";reason=str(err)[:600]
        finally:
            try: proc.stdin.close()
            except OSError: pass
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=12)
    if not log.started:
        folder.mkdir(parents=True,exist_ok=True)
        save(folder/'setup_error.json',dict(task=task,reason=reason,utc=now()))
        print(reason,flush=True)
        return 2
    if not game.closed and log.n>=game.cap:
        status="action_limit"
    result=log.finish(agent=version,model=model,thinking='high',status=status,reason=reason,
                      isolation_verified=isolated,event_counts=counts)
    print(task,status,log.n,game.closed,reason[:250],flush=True)
    return 0 if (game.closed or status in ('completed','action_limit','timeout')) and isolated else 2


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('task')
    parser.add_argument('folder',type=Path)
    parser.add_argument('--parallel',type=int,default=4)
    parser.add_argument('--model',default='gpt-6-astra')
    args=parser.parse_args()
    raise SystemExit(run(args.task,args.folder,args.model,args.parallel))
