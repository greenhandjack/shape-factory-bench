"""Stateless native-image API agent; only factory receipts and PNGs enter context."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from queue import Queue,Empty
import sqlite3
import sys
import threading
import time
import tomllib
import urllib.error
import urllib.request
from uuid import uuid4

from text_session import Recorder, TIMEOUT, public_input, sha, save

TARGET = 'gemini-4-argon'
REQUEST_MODEL = TARGET
EXPECTED_MODEL = 'google/gemini-4-argon'
AGENT = 'FactoryReason Gemini API/1.0'
SYSTEM = 'Use only the factory tool to complete the task. Read the original tool images. Submit when finished.'


def credentials():
    """Use the Gemini profile without changing any user's active configuration."""
    key = os.environ.get('GEMINI_API_KEY')
    base = os.environ.get('GEMINI_API_BASE') or os.environ.get('GOOGLE_GEMINI_BASE_URL')
    if not (key and base):
        path = Path.home()/'.cc-switch/cc-switch.db'
        with sqlite3.connect(path.as_uri()+'?mode=ro', uri=True) as db:
            row = db.execute("select settings_config from providers where name=? and app_type='gemini'",
                             (TARGET,)).fetchone()
        if not row:
            raise RuntimeError('Gemini provider is not configured')
        env = json.loads(row[0])['env']
        key, base = env['GEMINI_API_KEY'], env['GOOGLE_GEMINI_BASE_URL']
    from urllib.parse import urlsplit
    parsed = urlsplit(base)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.query:
        raise RuntimeError('Unexpected Gemini API address')
    base = base.rstrip('/')
    if not parsed.path.strip('/'):
        base += '/v1'
    return base, key


def usage_counts(raw):
    result = {}
    for source, target in [('prompt_tokens','inputTokens'),('completion_tokens','outputTokens'),
                           ('total_tokens','totalTokens')]:
        if source in raw:
            result[target] = raw[source]
    for source, field, target in [('prompt_tokens_details','cached_tokens','cachedInputTokens'),
                                   ('completion_tokens_details','reasoning_tokens','reasoningOutputTokens')]:
        if field in (raw.get(source) or {}):
            result[target] = raw[source][field]
    # This gateway reports Gemini visible completion separately from reasoning.
    # Normalize output to include reasoning only when the provider's arithmetic proves it.
    if 'completion_tokens' in raw:
        result['providerCompletionTokens'] = raw['completion_tokens']
    if all(k in result for k in ('inputTokens','outputTokens','totalTokens','reasoningOutputTokens')):
        prompt,visible,total,reasoning=(result[k] for k in ('inputTokens','outputTokens','totalTokens','reasoningOutputTokens'))
        if reasoning>0 and total==prompt+visible+reasoning:
            result['outputTokens'] = visible+reasoning
    return result


class GatewayError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class TurnDeadline(TimeoutError):
    pass


def bounded_call(operation,seconds):
    """Enforce an absolute deadline even if a server keeps the socket alive."""
    if seconds<=0:
        raise TurnDeadline('Turn deadline')
    result=Queue(maxsize=1)
    def execute():
        try:result.put((True,operation()))
        except Exception as error:result.put((False,error))
    threading.Thread(target=execute,daemon=True).start()
    try:success,value=result.get(timeout=seconds)
    except Empty:raise TurnDeadline('Turn deadline during inference') from None
    if not success:raise value
    return value


class Client:
    def __init__(self):
        self.base, self.key = credentials()

    def complete(self, messages, tool, seconds):
        payload = dict(model=REQUEST_MODEL, messages=messages, reasoning_effort='high', stream=False)
        if tool is not None:
            payload.update(tools=[dict(type='function',function=dict(name=tool['name'],
                description=tool['description'],parameters=tool['inputSchema']))], tool_choice='auto')
        request = urllib.request.Request(self.base+'/chat/completions',
            data=json.dumps(payload,ensure_ascii=False).encode('utf8'), headers={
                'Authorization':'Bearer '+self.key,'Content-Type':'application/json',
                'X-Client-Request-Id':str(uuid4())})
        def request_response():
            try:
                with urllib.request.urlopen(request,timeout=max(1,seconds)) as response:
                    return json.load(response)
            except urllib.error.HTTPError as error:
                try:
                    body=json.loads(error.read()); detail=body.get('error',{})
                    message=detail.get('message',detail) if isinstance(detail,dict) else detail
                except Exception:
                    message='HTTP request failed'
                raise GatewayError(str(message).replace(self.key,'[redacted]')[:600],error.code) from None
            except (OSError,ValueError) as error:
                raise GatewayError(type(error).__name__+': '+str(error).replace(self.key,'[redacted]')[:400]) from None
        result=bounded_call(request_response,seconds)
        if result.get('model') != EXPECTED_MODEL:
            raise GatewayError('Model mismatch: '+str(result.get('model')))
        return result


def run(task, folder, parallel=4):
    log=Recorder(task,folder)
    client=Client()
    config=dict(agent=AGENT,agent_version='1.0',model=TARGET,model_version=EXPECTED_MODEL,
        request_model=REQUEST_MODEL,provider='leihuo/openai-chat-completions',reasoning='high',
        temperature='provider_default',max_tokens='provider_default',parallel_limit=parallel,
        ephemeral=True,empty_workdir=True,prior_turns=0,local_instruction_sources=[],environments=[],
        registered_dynamic_tools=['factory'],isolation_verified=True,thread_id='api-'+uuid4().hex,
        adapter_sha256=sha(Path(__file__).read_bytes()),visual_feedback='native_png_after_tool_receipt',
        settings=dict(system_prompt=SYSTEM,reasoning_effort='high',
            continuation_fields='complete_assistant_message_in_RAM',
            model_visible_workdir=None,filesystem_tools=False,web_tools=False,other_agents=False,
            http_timeout='remaining_turn_budget',absolute_turn_deadline=True,
            image_persistence=False,hidden_reasoning_persistence=False,history='one-task-only'))
    log.start(config)
    messages=[dict(role='system',content=SYSTEM),dict(role='user',content=public_input(log.game))]
    totals=Counter();counts=Counter();returned=set();seen_calls=set()
    status='runtime_error';reason='';http_status=None;api_calls=0;deadline=log.started+TIMEOUT
    try:
        while time.monotonic()<deadline:
            final=log.game.closed
            if log.n>=log.game.cap and not final:
                status='action_limit';reason='Game operation budget exhausted';break
            response=client.complete(messages,None if final else log.game.tool,deadline-time.monotonic())
            if time.monotonic()>=deadline:
                raise TurnDeadline('Model response arrived after the turn deadline')
            api_calls+=1;returned.add(response['model'])
            turn=response['choices'][0];message=turn['message'];calls=message.get('tool_calls') or []
            counts['agentMessage']+=1
            counts['reasoning']+=bool(message.get('reasoning_content'))
            totals.update(usage_counts(response.get('usage') or {}));log.usage=dict(totals)
            log.event('api_response',sequence=api_calls,model=response['model'],response_id=response.get('id'),
                      finish_reason=turn.get('finish_reason'),provider_usage=response.get('usage') or {})
            log.event('usage',total=log.usage)
            if message.get('content'):
                log.event('message',phase='commentary' if calls else 'final_answer',text=message['content'])
            # Preserve provider thought signatures and hidden reasoning in RAM only; never persist them.
            assistant=dict(message)
            assistant.setdefault('role','assistant')
            messages.append(assistant)
            if not calls:
                status='completed';reason='' if log.game.closed else 'Model ended without a valid submission';break
            images=[]
            for call in calls:
                if time.monotonic()>=deadline:
                    raise TurnDeadline('Turn deadline before tool dispatch')
                function=call.get('function',{});call_id=call['id']
                if function.get('name')!='factory' or call_id in seen_calls:
                    raise GatewayError('Unexpected or repeated tool call')
                seen_calls.add(call_id)
                if log.game.closed or log.n>=log.game.cap:
                    log.event('after_lock',request=dict(tool=function.get('name')))
                    messages.append(dict(role='tool',tool_call_id=call_id,content='Session locked; no action executed.'))
                    continue
                try:
                    request=json.loads(function.get('arguments','{}'))
                except (ValueError,TypeError):
                    request=dict(op='invalid_json',raw_arguments=function.get('arguments'))
                if not isinstance(request,dict):
                    request=dict(op='invalid_arguments',raw_arguments=request)
                receipt,image=log.call(request,call_id);counts['dynamicToolCall']+=1
                messages.append(dict(role='tool',tool_call_id=call_id,content=receipt))
                images.extend([dict(type='text',text='factory '+call_id),
                               dict(type='image_url',image_url=dict(url='data:image/png;base64,'+image))])
            if images:
                messages.append(dict(role='user',content=images))
        else:
            status='timeout';reason='Turn deadline'
    except TurnDeadline as error:
        reason=str(error)
        status='completed' if log.game.closed else ('timeout' if returned else 'api_error')
        log.event('deadline',message=reason)
    except GatewayError as error:
        http_status=error.status;reason=str(error)
        log.event('service_error',retry=False,message=reason,http_status=http_status)
        status='completed' if log.game.closed else 'api_error'
        if log.game.closed:
            reason='Submitted; final reply unavailable: '+reason
    except Exception as error:
        reason=type(error).__name__+': '+str(error)[:500]
        status='completed' if log.game.closed else 'runtime_error'
        log.event('service_error',retry=False,message=reason)
    if not log.game.closed and log.n>=log.game.cap:
        status='action_limit'
    if not log.game.closed and time.monotonic()>=deadline:
        status='timeout' if returned else 'api_error'
    result=log.finish(agent=AGENT,model=TARGET,thinking='high',status=status,reason=reason,
        isolation_verified=True,event_counts=dict(counts),api_calls=api_calls,
        returned_models=sorted(returned),request_model=REQUEST_MODEL,http_status=http_status)
    print(json.dumps(dict(task=task,status=status,submitted=result['submitted'],actions=log.n,
        passed=(result['score'] or {}).get('passed'),reason=reason),ensure_ascii=False),flush=True)
    return 0 if log.game.closed or status in ('completed','action_limit','timeout') else 2


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task');parser.add_argument('folder',type=Path)
    parser.add_argument('--parallel',type=int,default=4)
    args=parser.parse_args()
    raise SystemExit(run(args.task,args.folder,args.parallel))
