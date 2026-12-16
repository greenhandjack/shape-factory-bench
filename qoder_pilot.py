"""Run the visual factory via Qoder CN CLI in a fresh workspace per order."""

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

from task_catalog import ROOT, TASK_NAMES, load_level, rules_for
from replay_view import write_view

DEFAULT_MODEL = "Qwen4-Max"
TOOL = "mcp__game__factory"


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf8")


def probe_server(folder):
    from PIL import Image, ImageDraw, ImageFont
    from mcode_factory_mcp import SCHEMA

    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        method = msg["method"]
        if method == "initialize":
            result = dict(
                protocolVersion=msg["params"]["protocolVersion"],
                capabilities={"tools": {}},
                serverInfo=dict(name="game", version="1"),
            )
        elif method == "tools/list":
            result = {
                "tools": [
                    dict(
                        name="factory", description="Observe the calibration image.", inputSchema=SCHEMA
                    )
                ]
            }
        elif method == "tools/call":
            code = str(secrets.randbelow(90000000) + 10000000)
            img = Image.new("RGB", (520, 155), "white")
            font = ImageFont.truetype("arial.ttf", 68)
            ImageDraw.Draw(img).text((50, 30), code, fill="black", font=font)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            (folder / "probe.png").write_bytes(buf.getvalue())
            (folder / "expected.txt").write_text(code)
            result = {
                "content": [
                    dict(type="text", text="OK"),
                    dict(
                        type="image",
                        mimeType="image/png",
                        data=base64.b64encode(buf.getvalue()).decode(),
                    ),
                ]
            }
        else:
            result = {}
        print(json.dumps(dict(jsonrpc="2.0", id=msg["id"], result=result)), flush=True)


def score_game(folder, lesson):
    os.environ["FACTORY_LESSON"] = lesson
    from session import Session

    log = folder / "actions.jsonl"
    actions = [json.loads(line) for line in log.read_text("utf8").splitlines()] if log.exists() else []
    session = Session()
    tests = []
    for index, record in enumerate(actions, 1):
        if session.closed or session.exhausted:
            raise ValueError(f"Action {index} after session lock")
        reply = session.act(record["request"])
        frame = (folder / record["frame"]).read_bytes()
        if reply["message"] != record["result"] or base64.b64decode(reply["image"]) != frame:
            raise ValueError(f"Replay differs at action {index}")
        if record["request"]["op"] == "test":
            tests.append({"action": index, "score": session.game.score()})
    save(folder / "blueprint.json", session.game.blueprint())
    write_view(folder)
    return dict(
        actions=len(actions),
        tests=tests,
        verified_frames=len(actions),
        submitted=session.closed,
        score=session.final_score(),
    )


def run_cli(cmd, work, output, errors, log_path, action_limit, timeout):
    deadline = time.monotonic() + timeout
    with subprocess.Popen(cmd, cwd=work, stdout=output, stderr=errors) as proc:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                proc.kill()
                return 124, "timeout"
            try:
                return proc.wait(timeout=min(1, remaining) if action_limit else remaining), "exited"
            except subprocess.TimeoutExpired:
                if not action_limit or not log_path.exists():
                    continue
            with log_path.open("rb") as log:
                lines = log.readlines()
            if len(lines) >= action_limit and lines[action_limit - 1].endswith(b"\n"):
                rows = (json.loads(line) for line in lines[:action_limit])
                if not any(row["result"] == "OK" and row["request"].get("op") == "submit" for row in rows):
                    proc.kill()
                    return 125, "action_limit"
                # A valid final submission may still have a closing chat response.
                action_limit = None


def run(args, scenario=None):
    probe = args.task == "vision-check"
    lesson = None if probe or scenario else TASK_NAMES[args.task]
    action_limit = scenario.limit if scenario else (load_level(lesson).get("max_actions") if lesson else None)
    folder = ROOT / "qoder_runs" / args.task / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True)
    rules = (
        "Call factory with observe. Read the eight digits on the returned image and respond with only the digits."
        if probe
        else scenario.rules if scenario else rules_for(lesson)
    )
    (folder / "rules.md").write_text(rules, "utf8")
    config = dict(
        task_id=args.task,
        model=args.model,
        requested_effort="high",
        cli_version=args.version,
        fresh_workspace=True,
        session_resumed=False,
        allowed_game_tool=TOOL,
        timeout_seconds=1800,
        action_limit=action_limit,
        rules_sha256=hashlib.sha256(rules.encode()).hexdigest(),
    )
    save(folder / "config.json", config)
    if scenario:
        scenario.freeze(folder)
    print(str(folder), flush=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        work = root / "workspace"
        work.mkdir()
        server_args = (
            [str(Path(__file__).resolve()), "--probe-server", str(folder)]
            if probe
            else scenario.server_args(folder) if scenario else [str(ROOT / "mcode_factory_mcp.py"), str(folder), lesson, "--model", args.model]
        )
        config_file = root / "mcp.json"
        save(config_file, {"mcpServers": {"game": {"command": sys.executable, "args": server_args}}})
        cmd = [
            shutil.which("node"),
            str(args.cli.resolve()),
            "--model",
            args.model,
            "--reasoning-effort",
            "high",
            "--cwd",
            str(work),
            "--no-session-persistence",
            "--mcp-config",
            str(config_file),
            "--strict-mcp-config",
            "--tools",
            "",
            "--allowed-mcp-server-names",
            "game",
            "--allowed-tools",
            TOOL,
            "--permission-mode",
            "dont_ask",
            "--setting-sources",
            "project",
            "--system-prompt",
            "Use only the factory tool to complete the user's task. Read the returned images.",
            "--output-format",
            "stream-json",
            "-p",
            rules,
        ]
        then = time.monotonic()
        output = root / "events"
        error = root / "errors"
        with output.open("wb") as stream, error.open("wb") as err:
            code, status = run_cli(cmd, work, stream, err, folder / "actions.jsonl", action_limit, 1800)
        elapsed = round(time.monotonic() - then, 1)
        events = []
        summary = {}
        models = set()
        tools = set()
        for line in output.read_text("utf8", errors="replace").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            kind = event.get("type")
            if kind == "system" and event.get("subtype") == "init":
                events.append(
                    {
                        k: event[k]
                        for k in ("type", "subtype", "model", "tools", "mcp_servers", "session_id")
                        if k in event
                    }
                )
            elif kind == "assistant":
                message = event.get("message", {})
                if message.get("model"):
                    models.add(message["model"])
                for block in message.get("content", []):
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        tools.add(block["name"])
            elif kind == "result":
                summary = {
                    k: event[k]
                    for k in (
                        "result",
                        "subtype",
                        "is_error",
                        "num_turns",
                        "usage",
                        "modelUsage",
                        "duration_ms",
                    )
                    if k in event
                }
        save(
            folder / "runtime.json",
            dict(
                init=events, assistant_models=sorted(models), invoked_tools=sorted(tools), final=summary
            ),
        )
        if not summary or code:
            (folder / "cli_error.txt").write_text(
                error.read_text("utf8", errors="replace")[-1500:], "utf8"
            )
    observed_models = (
        set(models) | {e["model"] for e in events if e.get("model")} | set(summary.get("modelUsage", {}))
    )
    verified_model = any(m.casefold() == args.model.casefold() for m in observed_models)
    result = dict(
        task_id=args.task, model=args.model, exit=code, status=status, seconds=elapsed, model_confirmed_by_cli=verified_model
    )
    if probe:
        expected = folder / "expected.txt"
        result["vision_verified"] = (
            expected.exists() and summary.get("result", "").strip() == expected.read_text()
        )
    else:
        result.update(scenario.replay(folder) if scenario else score_game(folder, lesson))
    save(folder / "result.json", result)
    print(json.dumps({k: v for k, v in result.items() if k != "tests"}))
    return code


if __name__ == "__main__":
    if sys.argv[1:2] == ["--probe-server"]:
        probe_server(Path(sys.argv[2]))
    else:
        p = argparse.ArgumentParser()
        p.add_argument("task", choices=["vision-check", *TASK_NAMES])
        p.add_argument("--cli", type=Path, required=True)
        p.add_argument("--model", default=DEFAULT_MODEL, help="Model identifier from Qoder --list-models")
        p.add_argument("--version", default="1.1.110")
        raise SystemExit(run(p.parse_args()))
