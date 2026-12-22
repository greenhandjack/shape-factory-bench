"""Host-only, text-trace adapter. Only the official receipt and in-memory PNG reach the agent."""
import base64
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import time

import PIL
from task_catalog import ROOT, TASK_NAMES, rules_for, load_level
from mcode_factory_mcp import schema_for

SUITE = '1a5c7b436f7b384f9a537a69badf2bb4ed4e494a'
XSQ_SUITE = '3612ba6f415461e0dc8eceee46fce8ccad97e3e7'
ORIGINAL_SUITE = '54687d5353e998b84ddb9136e60d34681f1df4a7'
# Archived source pins for both pre-rotation releases. Still check every actual
# tool schema, rule, level, frame, receipt, simulator state and final score.
XSQ_HOST = {
    'text_session.py': '2f1152b1288779d2dd4839e6997235bd7e8d8a770906ed00eb5d9622e816302e',
    'engine.py': '015379c686e6d41c5197f8b0d576f34eadefb6d494aafe203bf9b03e000902e3',
    'render.py': 'a321bda9fc4068fd6447d9d26747778a53e0735b0c9e7871eedaf50b5ae890f8',
    'evaluation/scorecard.py': '58ad2f231cdf6abcca288071eb2f86b64a5b438607e013730b4b002d53820662',
}
ORIGINAL_HOST = {
    **XSQ_HOST,
    'text_session.py': '4ecf97a0718ae944821807c41dbbedb0120ff20a8af2c193bdb065577d465345',
    'mcode_factory_mcp.py': 'e92249904e0b5af203680083416486f19c37014aafbdc05d06e7f10183feb948',
}
VERSION = 'factory-text-1.0'
TIMEOUT = 1800


def now():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(data):
    return sha(json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',',':')).encode())


def save(path, data):
    tmp = path.with_suffix(path.suffix+'.new')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', 'utf8')
    tmp.replace(path)


def append(path, data):
    with path.open('a', encoding='utf8') as f:
        print(json.dumps(data, ensure_ascii=False, separators=(',',':')), file=f)


def rows(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text('utf8').splitlines() if line]


def game_for(task):
    if task not in TASK_NAMES:
        from text_dispatch import ShiftGame
        return ShiftGame(task)
    return LineGame(task)


class LineGame:
    def __init__(self, task):
        os.environ['FACTORY_LESSON'] = self.lesson = TASK_NAMES[task]
        from session import Session, LEVEL
        from engine import LESSON
        if (LESSON or 'split-crown-01') != self.lesson:
            raise RuntimeError('Use one process per task')
        self.session = Session()
        self.level = LEVEL
        self.rules = rules_for(task)
        self.native = self.session.action_limit
        self.cap = self.native or 100
        self.tool = dict(name='factory', description='Operate the factory. Read the returned PNG. Start with observe and finish with submit.',
                         inputSchema=schema_for(task))

    @property
    def closed(self):
        return self.session.closed

    def act(self, request):
        s = self.session
        before = s.game
        old = before.layout.copy()
        op = request.get('op') if isinstance(request, dict) else None
        first = before.score() if op == 'commission' else None
        reply = s.act(request)
        f = s.game
        row = dict(s.actions[-1])
        delta = [list(p)+list(f.layout.get(p,('remove',))) for p in sorted(old.keys()|f.layout.keys())
                 if old.get(p) != f.layout.get(p)]
        good = sum(p == f.target_for_tick(t) for t,p in f.deliveries)
        state = dict(tick=f.tick,order=2 if f.commissioned is not None else 1,
                     cost=f.cost,live_good=good,live_wrong=len(f.deliveries)-good,delta=delta)
        if f.commissioned is not None:
            state['retool_cells'] = sum(f.layout.get(p)!=f.commissioned.get(p) for p in f.layout.keys()|f.commissioned.keys())
        if 'max_changed_cells' in self.level:
            state['changed_cells'] = f.changed_cells()
        if first is not None:
            state['commission_check'] = first
        if op == 'test' and reply['message']=='OK' or self.closed:
            check,run = f.cold_run()
            state['cold'] = s.final_score() if self.closed else check
            state['last_scored_sample'] = next((p for t,p in reversed(run.deliveries) if t>self.level['warmup']),None)
        remain = self.cap-len(s.actions)
        receipt = reply.get('feedback',f"{reply['message']} | 剩余操作 {remain}/{self.cap}")
        row.update(host=state, closed=self.closed, feedback=receipt, remaining=remain)
        return row,base64.b64decode(reply['image'])

    def finish(self):
        return self.session.final_score(),{'blueprint.json':self.session.game.blueprint()}


def public_input(game):
    return (f"仅通过 factory 操作。先 observe，从图像读图，按题面完成后用 submit 提交。"
            f"本次限时 {TIMEOUT} 秒，最多 {game.cap} 次调用，含观察、无效请求、重置和提交。\n\n"+game.rules)


def metadata(game):
    files=['text_session.py','engine.py','session.py','render.py','task_catalog.py','mcode_factory_mcp.py',
           'evaluation/scorecard.py','evaluation/protocol-v1.md']
    files.extend(getattr(game,'extra_files',[]))
    return dict(protocol_version=VERSION,suite_version=SUITE,timeout_seconds=TIMEOUT,
                operation_cap=game.cap,action_limit=game.native,rules_sha256=sha(game.rules.encode()),
                input_sha256=sha(public_input(game).encode()),tool_sha256=digest(game.tool),level_sha256=digest(game.level),
                host_sha256={f:sha((ROOT/f).read_bytes()) for f in files},
                runtime=dict(python=platform.python_version(),pillow=PIL.__version__,platform=platform.platform()))


class Recorder:
    def __init__(self,task,folder):
        self.task,self.folder=task,folder
        self.game=game_for(task)
        self.started=None
        self.n=0
        self.locked_at=None
        self.first_at=None
        self.counts=Counter()
        self.rejected=0
        self.usage={}

    def elapsed(self):
        return round(time.monotonic()-self.started,3) if self.started else None

    def event(self,kind,**kw):
        append(self.folder/'events.jsonl',dict(utc=now(),seconds=self.elapsed(),kind=kind,**kw))

    def start(self,config):
        self.folder.mkdir(parents=True,exist_ok=False)
        config.update(metadata(self.game),task_id=self.task,created_utc=now())
        save(self.folder/'config.json',config)
        save(self.folder/'tool.json',self.game.tool)
        (self.folder/'rules.md').write_text(public_input(self.game),'utf8',newline='\n')
        (self.folder/'actions.jsonl').touch()
        self.started=time.monotonic()
        self.event('start')

    def call(self,request,call_id):
        if self.n>=self.game.cap or self.game.closed:
            raise ValueError('Session locked')
        mark=time.monotonic()
        t=self.elapsed()
        if not self.n:
            self.first_at=t
        row,img=self.game.act(request)
        if not img.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError('Invalid observation')
        self.n+=1
        op=request.get('op') if isinstance(request,dict) else None
        self.counts[str(op)]+=1
        self.rejected+=int(row.get('rejected',row['result']!='OK'))
        row.update(seq=self.n,seconds=t,utc=now(),call_id=call_id,image_sha256=sha(img),
                   tool_ms=round((time.monotonic()-mark)*1000,2))
        append(self.folder/'actions.jsonl',row)
        self.event('tool',seq=self.n,op=op,call_id=call_id)
        if self.game.closed:
            self.locked_at=self.elapsed()
        return row['feedback'],base64.b64encode(img).decode('ascii')

    def finish(self,**result):
        duration=self.elapsed()
        score,files=self.game.finish()
        for name,data in files.items():
            save(self.folder/name,data)
        result.update(task_id=self.task,lesson=self.game.lesson,actions=self.n,ops=self.counts,
                      submitted=self.game.closed,score=score,usage=self.usage,invalid=self.rejected,
                      first_action_seconds=self.first_at,submit_seconds=self.locked_at,
                      wall_seconds=duration,ended_utc=now(),verified_frames=0)
        save(self.folder/'result.json',result)
        verify(self.task,self.folder)
        result.update(verified_frames=self.n,replay_ok=True)
        save(self.folder/'result.json',result)
        self.event('end',status=result['status'],submitted=self.game.closed)
        return result


def verify(task,folder):
    def read(name):
        return json.loads((folder/name).read_text('utf8'))
    config=read('config.json')
    res=read('result.json')
    game=game_for(task)
    expected = metadata(game)
    if config['suite_version'] == ORIGINAL_SUITE and (
            task not in TASK_NAMES or int(task[3:]) <= 40):
        expected['suite_version'] = ORIGINAL_SUITE
        expected['host_sha256'].update(ORIGINAL_HOST)
    elif config['suite_version'] == XSQ_SUITE and task in TASK_NAMES and 41 <= int(task[3:]) <= 46:
        expected['suite_version'] = XSQ_SUITE
        expected['host_sha256'].update(XSQ_HOST)
    for k,v in expected.items():
        if k!='runtime' and config[k]!=v:
            raise ValueError('Configuration differs: '+k)
    if config['task_id']!=task or res['task_id']!=task or read('tool.json')!=game.tool or (folder/'rules.md').read_text('utf8')!=public_input(game):
        raise ValueError('Task or tool differs')
    actions=rows(folder/'actions.jsonl')
    if res['actions']!=len(actions) or len(actions)>game.cap:
        raise ValueError('Action count differs')
    for i,record in enumerate(actions,1):
        if game.closed:
            raise ValueError('Action after submission')
        row,img=game.act(record['request'])
        for k,v in dict(row,seq=i,image_sha256=sha(img)).items():
            if record[k]!=v:
                raise ValueError(f'{task} action {i} differs: {k}')
    score,files=game.finish()
    if res['submitted']!=game.closed or digest(res['score'])!=digest(score) or any(digest(read(f))!=digest(v) for f,v in files.items()):
        raise ValueError('Score or final state differs')
    return len(actions)


if __name__=='__main__':
    print(verify(sys.argv[1],Path(sys.argv[2])))
