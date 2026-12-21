"""Expose the factory as one stdio MCP tool, with image-only map observations."""
import argparse
import hashlib
import base64
import json
import os
from pathlib import Path
import sys
from task_catalog import OVERFLOW, REPAIR_TASKS, UPGRADES, lesson_name, task_id, load_level, rules_for

SCHEMA = {"type":"object","properties":{
    "op":{"type":"string","enum":["observe","inspect","test","edit","reset","step","submit"]},
    "edits":{"type":"array","description":"Rows [integer x, integer y, kind, N/E/S/W] or [integer x, integer y, remove].",
             "items":{"type":"array","items":{"anyOf":[{"type":"integer"},{"type":"string"}]}}},
    "ticks":{"type":"integer"},"x":{"type":"integer"},"y":{"type":"integer"}},
    "required":["op"],"additionalProperties":False}


def schema_for(lesson):
    if lesson_name(lesson) in UPGRADES:
        fields = dict(SCHEMA["properties"], diagnosis={"type":"string","description":"Routing evidence for the chosen upgrade."},
                      forecast={"type":"array","items":{"type":"integer","minimum":0},"minItems":3,"maxItems":3,
                                "description":"Predicted good deliveries per window for A, B, C independently."})
        if 'upgrade_count' in load_level(lesson):
            fields['plan'] = {"type":"string","description":"Two distinct asset letters A to F."}
            fields['forecast'] = {"type":"array","items":{"type":"integer","minimum":0},"minItems":6,"maxItems":6,
                                  "description":"Totals over 180 scored ticks: good and wrong for first letter alone, second alone, then both. Sort letters alphabetically."}
        return dict(SCHEMA, properties=fields)
    level = load_level(lesson)
    if 'next_target' in level:
        op = SCHEMA['properties']['op']
        fields = dict(SCHEMA['properties'], op=dict(op, enum=[*op['enum'], 'commission']))
        if 'saved_layout' in level:
            fields['diagnosis'] = {"type":"string","description":"Written fault diagnosis and verification evidence for submit."}
        return dict(SCHEMA, properties=fields)
    if lesson_name(lesson) not in REPAIR_TASKS:
        return SCHEMA
    fields = dict(SCHEMA["properties"], diagnosis={"type":"string","description":"Written fault diagnosis and verification evidence for submit."})
    return dict(SCHEMA, properties=fields)


def save_outcome(folder, lesson, model, session):
    result = dict(task_id=task_id(lesson), lesson=lesson, agent='factory-mcp/2', model=model,
                  submitted=session.closed, actions=len(session.actions), score=session.final_score(),
                  action_limit=session.action_limit, rules_sha256=hashlib.sha256(rules_for(lesson).encode()).hexdigest())
    for name, data in [('blueprint', session.game.blueprint()), ('result', result)]:
        path = folder / f'{name}.json'
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
        tmp.replace(path)


def main(folder, lesson, model):
    lesson = lesson_name(lesson)
    folder.mkdir(parents=True, exist_ok=True)
    os.environ["FACTORY_LESSON"] = "" if lesson == "split-crown-01" else lesson
    from session import Session
    game = Session()
    if (folder/'result.json').exists():
        raise ValueError('Completed run: use a new directory')
    log = folder/"actions.jsonl"
    if log.exists():
        records = [json.loads(s) for s in log.read_text("utf8").splitlines()]
        game = Session.audit(records)
        if game.closed or game.exhausted:
            save_outcome(folder, lesson, model, game)
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        method = msg.get("method")
        response = {"jsonrpc":"2.0","id":msg["id"]}
        if method == "initialize":
            result = {"protocolVersion":msg["params"]["protocolVersion"], "capabilities":{"tools":{}},
                      "serverInfo":{"name":"shape-factory","version":"1.0"}}
        elif method == "tools/list":
            result = {"tools":[{"name":"factory","description":"Operate the factory. Read the returned PNG. Start with observe and finish with submit.","inputSchema":schema_for(lesson)}]}
        elif method == "tools/call" and msg["params"].get("name") == "factory":
            if game.closed or game.exhausted:
                result = {"isError":True,"content":[{"type":"text","text":"本次会话已锁定。"}]}
                print(json.dumps({**response, "result":result}), flush=True)
                continue
            args = msg["params"].get("arguments", {})
            reply = game.act(args)
            frame = f"frame-{len(game.actions)-1:03}.png"
            (folder/frame).write_bytes(base64.b64decode(reply["image"]))
            with log.open("a", encoding="utf8") as stream:
                print(json.dumps(dict(**game.actions[-1],frame=frame)),file=stream)
            if game.closed or game.exhausted:
                save_outcome(folder, lesson, model, game)
            result = {"content":[{"type":"text","text":reply.get("feedback", reply["message"])},
                                  {"type":"image","mimeType":"image/png","data":reply["image"]}]}
        elif method == "ping":
            result = {}
        else:
            response["error"] = {"code":-32601,"message":"Method not found"}
        if "error" not in response:
            response["result"] = result
        print(json.dumps(response),flush=True)


if __name__ == "__main__":
    # MCP stdio messages use UTF-8 on all platforms, including Windows.
    sys.stdin.reconfigure(encoding="utf-8", errors="strict")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('lesson')
    parser.add_argument('--model', default=None)
    args = parser.parse_args()
    main(args.folder, args.lesson, args.model)
