"""Expose the factory as one stdio MCP tool, with image-only map observations."""
import json
import os
from pathlib import Path
import sys
from task_catalog import REPAIR_TASKS, TASKS, lesson_name

SCHEMA = {"type":"object","properties":{
    "op":{"type":"string","enum":["observe","inspect","test","edit","reset","step","submit"]},
    "edits":{"type":"array","description":"Rows [integer x, integer y, kind, N/E/S/W] or [integer x, integer y, remove].",
             "items":{"type":"array","items":{"anyOf":[{"type":"integer"},{"type":"string"}]}}},
    "ticks":{"type":"integer"},"x":{"type":"integer"},"y":{"type":"integer"}},
    "required":["op"],"additionalProperties":False}


def schema_for(lesson):
    if lesson_name(lesson) not in REPAIR_TASKS:
        return SCHEMA
    fields = dict(SCHEMA["properties"], diagnosis={"type":"string","description":"Written fault diagnosis and verification evidence for submit."})
    return dict(SCHEMA, properties=fields)


def serve(run, lesson, incoming, outgoing):
    def send(value):
        print(json.dumps(value), file=outgoing, flush=True)

    for line in incoming:
        try:
            msg = json.loads(line)
        except ValueError:
            send({"jsonrpc":"2.0", "id":None, "error":{"code":-32700,"message":"Parse error"}})
            continue
        if (not isinstance(msg,dict) or msg.get("jsonrpc") != "2.0"
                or not isinstance(msg.get("method"),str)):
            send({"jsonrpc":"2.0", "id":None, "error":{"code":-32600,"message":"Invalid request"}})
            continue
        if "id" not in msg:
            continue
        response = {"jsonrpc":"2.0", "id":msg["id"]}
        method = msg["method"]
        params = msg.get("params", {})
        try:
            if not isinstance(params,dict):
                raise ValueError()
            if method == "initialize":
                if not isinstance(params.get("protocolVersion"),str):
                    raise ValueError()
                result = {"protocolVersion":params["protocolVersion"], "capabilities":{"tools":{}},
                          "serverInfo":{"name":"shape-factory","version":"1.1"}}
            elif method == "tools/list":
                result = {"tools":[{"name":"factory","description":"Operate the local factory simulation. Read the returned PNG. Start with observe and finish with submit.",
                                    "inputSchema":schema_for(lesson),
                                    "annotations":{"readOnlyHint":False,"destructiveHint":False,
                                                   "idempotentHint":False,"openWorldHint":False}}]}
            elif method == "tools/call":
                if params.get("name") != "factory" or not isinstance(params.get("arguments"),dict):
                    raise ValueError()
                reply = run.act(params["arguments"])
                result = {"content":[{"type":"text","text":reply["message"]},
                                      {"type":"image","mimeType":"image/png","data":reply["image"]}]}
            elif method == "ping":
                result = {}
            else:
                response["error"] = {"code":-32601,"message":"Method not found"}
        except ValueError:
            response["error"] = {"code":-32602,"message":"Invalid params"}
        if "error" not in response:
            response["result"] = result
        send(response)


def main(folder, lesson):
    # MCP stdio is UTF-8 even when Windows or the caller defaults to CP936.
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream,"reconfigure"):
            stream.reconfigure(encoding="utf-8",errors="strict")
    lesson = lesson_name(lesson)
    if lesson not in TASKS:
        raise ValueError("Unknown task: " + str(lesson))
    os.environ["FACTORY_LESSON"] = "" if lesson == "split-crown-01" else lesson
    from run_store import RunStore
    with RunStore(folder, lesson) as run:
        serve(run, lesson, sys.stdin, sys.stdout)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
