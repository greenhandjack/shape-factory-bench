import hashlib
import os,sys,shutil,tempfile,json,subprocess,time
from datetime import datetime,timezone
from pathlib import Path
from engine import ROOT,LESSON
from task_catalog import ADVANCED, CURATED, EXTENSION, UPGRADES, REPAIRS, rules_for, task_id
from session import Session
from mcode_factory_mcp import schema_for
from replay_view import write_view

def main():
    key=os.environ.get('DEEPSEEK_API_KEY','').strip()
    if not key:
        sys.exit('Set DEEPSEEK_API_KEY in your environment before starting the agent.')
    node=shutil.which('node')
    pi=ROOT/'node_modules/@earendil-works/pi-coding-agent'
    if not node or not (pi/'dist/bundle/cli.js').is_file():
        sys.exit('Install Node.js >=22.19.0 and run npm ci in the repository root.')
    run_root=ROOT/('advanced' if LESSON in ADVANCED else 'basics')/'runs'/LESSON if LESSON else ROOT/'runs'
    if LESSON in CURATED or LESSON in EXTENSION or LESSON in UPGRADES:
        run_root=ROOT/'runs'/LESSON
    if LESSON in REPAIRS:
        run_root=REPAIRS[LESSON]/'runs'
    out=run_root/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    rules = rules_for(LESSON)
    config = dict(task_id=task_id(LESSON), timeout_seconds=1800, fresh_workspace=True,
                  allowed_game_tool='factory', rules_sha256=hashlib.sha256(rules.encode()).hexdigest())
    (out/'config.json').write_text(json.dumps(config, indent=2), encoding='utf8')
    with tempfile.TemporaryDirectory() as temp:
        env=dict(os.environ,DEEPSEEK_API_KEY=key,PI_OFFLINE='1',PI_CODING_AGENT_DIR=temp,FACTORY_PY=sys.executable,FACTORY_RUN=str(out),FACTORY_LESSON=LESSON,FACTORY_SCHEMA=json.dumps(schema_for(LESSON)),PYTHONUTF8="1")
        cmd=[node,str(pi/'dist/bundle/cli.js'),'--mode','json','--no-session','--no-context-files',
             '--no-mcp','--no-extensions','--no-skills','--no-prompt-templates','--no-themes','-e',str(ROOT/'pi-extension.mjs'),
             '--provider','deepseek','--model','deepseek-flash','--thinking','high','--tools','factory',
             rules]
        then=time.monotonic()
        try:
            proc=subprocess.run(cmd,cwd=temp,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=1800)
        except subprocess.TimeoutExpired as exc:
            proc=subprocess.CompletedProcess(cmd,124,exc.stdout or b'',exc.stderr or b'')
    messages=[]
    for line in proc.stdout.decode('utf8',errors='replace').splitlines():
        try:event=json.loads(line)
        except ValueError:continue
        if event.get('type')=='message_end' and event['message'].get('role')=='assistant':
            msg=event['message']
            messages.append({'stop':msg.get('stopReason'),'error':msg.get('errorMessage'),
                             'text':[v['text'] for v in msg.get('content',[]) if v.get('type')=='text']})
    log=out/'actions.jsonl';records=[json.loads(s) for s in log.read_text('utf8').splitlines()] if log.exists() else []
    session=Session.audit(records)
    game=session.game
    reqs=[json.loads(s) for s in (out/'requests.jsonl').read_text('utf8').splitlines()] if (out/'requests.jsonl').exists() else []
    submitted=session.closed
    res={'model':'deepseek-flash','agent':'Pi '+json.loads((pi/'package.json').read_text())['version'],'thinking':'high',
         'submitted':submitted,'score':session.final_score(),'wall_seconds':round(time.monotonic()-then,1),
         'actions':len(records),'requests_with_inline_images':sum(r['inline']>0 for r in reqs),'stop':messages[-1]['stop'] if messages else None,
         'exit':proc.returncode,'error':('Wall-clock limit' if proc.returncode==124 else
                    messages[-1]['error'] if messages else proc.stderr.decode('utf8',errors='replace')[-500:])}
    res['task_id']=task_id(LESSON)
    if LESSON:res['lesson']=LESSON
    for name,v in [('result',res),('blueprint',game.blueprint()),('messages',messages)]:
        (out/(name+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2).replace(key,'[redacted]'),'utf8')
    write_view(out)
    print(out);print(json.dumps(res,ensure_ascii=True))
if __name__=='__main__':main()
