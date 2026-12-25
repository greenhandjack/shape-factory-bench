"""Run the frozen active suite with native images; notify the authorized POPO robot."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile
import threading
import time

from evaluation.suite import ROOT,read,select
from text_session import SUITE,VERSION,TIMEOUT,sha,save,append,now
from text_gemini import TARGET,REQUEST_MODEL,AGENT
from text_batch import eligible,usable


def nested_success(obj):
    if isinstance(obj,dict):
        if obj.get('success') is True and obj.get('msgId'):
            return obj['msgId']
        for value in obj.values():
            found=nested_success(value)
            if found:return found
    return None


def notify(root,message):
    filename=None
    try:
        with NamedTemporaryFile(mode='w',encoding='utf8',suffix='.txt',prefix='popo_factory_',delete=False) as file:
            filename=file.name;file.write(message)
        command=[shutil.which('popo-cli') or 'popo-cli','popo','use_robot_send_msg',
                 'robotName=打狗叫','receiver=zhousicheng@corp.netease.com',
                 'message=@text:'+filename,'msgType=text']
        child=subprocess.run(command,capture_output=True,encoding='utf8',timeout=60,
                             creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        data=json.loads(child.stdout);msgid=nested_success(data)
        if child.returncode or not msgid:raise RuntimeError('No positive message receipt')
        append(root/'notifications.jsonl',dict(utc=now(),success=True,msg_id=msgid,message=message))
        return True
    except Exception as error:
        append(root/'notifications.jsonl',dict(utc=now(),success=False,error=type(error).__name__,message=message))
        return False
    finally:
        if filename:Path(filename).unlink(missing_ok=True)


def stats(root,tasks):
    records=[]
    for task in tasks:
        folder=eligible(root,task)
        if folder:records.append(read(folder/'result.json'))
    return dict(valid=len(records),passed=sum(bool((r.get('score') or {}).get('passed')) and r['submitted'] for r in records),
                operations=sum(r['actions'] for r in records),
                tokens=sum(r.get('usage',{}).get('totalTokens',0) for r in records))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path);parser.add_argument('--jobs',type=int,default=4,choices=range(1,5))
    args=parser.parse_args();root=args.out.resolve();root.mkdir(parents=True,exist_ok=True)
    preflight=read(root.parent/'gemini-preflight.json')
    if not preflight.get('passed') or preflight.get('model')!=TARGET:
        raise ValueError('The native-image/tool-continuation preflight did not pass')
    if not (root.parent/'offline-validation.json').is_file() or not read(root.parent/'offline-validation.json').get('passed'):
        raise ValueError('Offline adapter and suite checks did not pass')
    tasks={r['id']:r['role'] for r in select()}
    plan=dict(protocol=VERSION,suite=SUITE,model=TARGET,request_model=REQUEST_MODEL,effort='high',
              jobs=args.jobs,cli=AGENT,tasks=tasks,runner_sha256=sha((ROOT/'text_gemini.py').read_bytes()))
    if (root/'plan.json').exists():
        if read(root/'plan.json')!=plan:raise ValueError('A different frozen plan already exists')
    else:
        save(root/'plan.json',plan)
        save(root/'source-sha256.json',{p.relative_to(ROOT).as_posix():sha(p.read_bytes())
             for p in ROOT.rglob('*') if p.is_file() and p.suffix in ('.py','.json','.md','.html','.mjs')
             and not {'results','runs','qoder_runs','codex_runs','node_modules','__pycache__'}.intersection(p.relative_to(ROOT).parts)})
    lock=threading.Lock();stop=threading.Event()
    heartbeat_done=threading.Event()
    def heartbeat():
        while not heartbeat_done.wait(300):
            state=stats(root,tasks)
            notify(root,f'Gemini 4 Argon 跑测心跳：有效完成 {state["valid"]}/50，通过 {state["passed"]}；当前累计 {state["operations"]} 次操作，队列仍在运行。')
    threading.Thread(target=heartbeat,daemon=True).start()
    def record(task,stage,**extra):
        with lock:append(root/'batch.jsonl',dict(utc=now(),task=task,stage=stage,**extra))
    def worker(task):
        if stop.is_set():return
        if eligible(root,task):return
        for retry in range(2):
            if stop.is_set():return
            n=max([int(p.name) for p in (root/task).glob('[0-9][0-9]')]+[0])+1
            folder=root/task/f'{n:02}'
            record(task,'start',attempt=n)
            try:
                child=subprocess.run([sys.executable,'-B',str(ROOT/'text_gemini.py'),task,str(folder),
                     '--parallel',str(args.jobs)],cwd=ROOT,capture_output=True,encoding='utf8',
                     env=dict(os.environ,PYTHONUTF8='1'),timeout=TIMEOUT+240,
                     creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                note=(child.stdout+'\n'+child.stderr)[-1800:]
            except subprocess.TimeoutExpired:
                note='Runner exceeded the turn and verification deadline'
            if usable(folder):
                result=read(folder/'result.json');record(task,'ok',attempt=n,
                     submitted=result['submitted'],passed=(result.get('score') or {}).get('passed'),
                     actions=result['actions'],seconds=result['wall_seconds'])
                return
            result=read(folder/'result.json') if (folder/'result.json').exists() else {}
            record(task,'technical',attempt=n,note=note)
            reason=result.get('reason','')
            if result.get('http_status') in (401,403) or any(s in reason.lower() for s in
                  ['no available channel','model mismatch','insufficient','balance','quota','unauthorized']):
                stop.set();return
            if not retry:time.sleep(12)
    pending=[t for t in tasks if not eligible(root,t)]
    completed=0;stop_notified=False
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures={pool.submit(worker,t):t for t in pending}
        notify(root,f'FactoryReason 正式启动：{TARGET}，共 50 题（47 主测 + 3 校准），基于12月25日用户指定最新版，并发 {args.jobs}。原生图片和工具调用已核验；每题独立上下文，按原额度执行。')
        for future in as_completed(futures):
            task=futures[future]
            try:future.result()
            except Exception as error:record(task,'controller_error',error=type(error).__name__+': '+str(error)[:500])
            completed+=1
            state=stats(root,tasks);save(root/'progress.json',dict(utc=now(),**state,total=len(tasks),queue_completed=completed))
            print(json.dumps(dict(task=task,**state),ensure_ascii=False),flush=True)
            if (completed%5==0 and not stop.is_set()) or (stop.is_set() and not stop_notified):
                notify(root,f'FactoryReason 进度：有效完成 {state["valid"]}/50，机器验收通过 {state["passed"]}，未通过 {state["valid"]-state["passed"]}；已记录 {state["operations"]} 次操作。'+('网关出现全局阻塞，已停止启动后续题。' if stop.is_set() else '仍在继续。'))
                stop_notified=stop.is_set()
    heartbeat_done.set()
    state=stats(root,tasks);missing=[t for t in tasks if not eligible(root,t)]
    save(root/'completion.json',dict(utc=now(),**state,total=len(tasks),missing=missing,complete=not missing))
    notify(root,f'FactoryReason 队列结束：有效完成 {state["valid"]}/50，机器验收通过 {state["passed"]}，未通过 {state["valid"]-state["passed"]}。'+('正在逐题复判、整理案例与完整压缩包。' if not missing else '存在技术阻塞，汇总中会列出未完成题目。'))
    return int(bool(missing))


if __name__=='__main__':
    raise SystemExit(main())
