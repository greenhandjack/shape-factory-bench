"""stdio MCP adapter for FactoryReason text protocol v1. One process per task."""
import argparse
import json
from pathlib import Path
import sys
import time

from text_session import Recorder, TIMEOUT, public_input, sha


def serve(log,config,lines,write):
    log.start(config)
    status='client_disconnected'
    try:
        for line in lines:
            m=json.loads(line)
            if 'id' not in m:
                continue
            method=m['method']
            p=m.get('params',{})
            answer={'jsonrpc':'2.0','id':m['id']}
            if method=='initialize':
                result=dict(protocolVersion=p['protocolVersion'],capabilities={'tools':{}},
                            serverInfo={'name':'factory-text','version':'1.0'})
            elif method=='tools/list':
                result={'tools':[log.game.tool]}
            elif method=='tools/call' and p.get('name')=='factory':
                if time.monotonic()-log.started>=TIMEOUT and not log.game.closed:
                    status='timeout'
                if log.game.closed or log.n>=log.game.cap or status=='timeout':
                    result={'isError':True,'content':[dict(type='text',text='本次会话已锁定。')]}
                else:
                    body,image=log.call(p.get('arguments',{}),str(m['id']))
                    result={'content':[dict(type='text',text=body),dict(type='image',mimeType='image/png',data=image)]}
                    if log.game.closed:
                        status='completed'
                    elif log.n>=log.game.cap:
                        status='action_limit'
            elif method=='ping':
                result={}
            else:
                answer['error']={'code':-32601,'message':'Method not found'}
            if 'error' not in answer:
                answer['result']=result
            write(answer)
    finally:
        log.finish(agent=config['agent'],model=config['model'],thinking=config['reasoning'],
                   status=status,isolation_verified=config.get('isolation_verified',False),
                   reason='MCP lifecycle only. Merge the outer client timing, usage and final reply before comparing.')


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('mode',choices=['prompt','serve'])
    args.add_argument('task')
    args.add_argument('--folder',type=Path)
    args.add_argument('--config',type=Path)
    a=args.parse_args()
    sys.stdin.reconfigure(encoding='utf8')
    sys.stdout.reconfigure(encoding='utf8')
    log=Recorder(a.task,a.folder)
    if a.mode=='prompt':
        sys.stdout.write(public_input(log.game))
        return
    if not (a.folder and a.config):
        args.error('serve requires a new --folder and --config')
    config=json.loads(a.config.read_text('utf-8-sig'))
    for field in ('agent','model','reasoning'):
        if not config.get(field):
            args.error('Missing '+field)
    config['adapter_sha256']=sha(Path(__file__).read_bytes())
    serve(log,config,sys.stdin,lambda item:print(json.dumps(item),flush=True))


if __name__=='__main__':
    main()
