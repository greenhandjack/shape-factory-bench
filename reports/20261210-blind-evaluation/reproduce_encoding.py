"""Local before/after reproduction; no model/API calls."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
DIAGNOSIS = "装配、颜色与产能：这是中文诊断提交回归。"


def probe(source):
    with tempfile.TemporaryDirectory(prefix="factory-encoding-comparison-") as temp:
        folder = Path(temp)/"run"
        requests = [{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":"factory","arguments":request}}
                    for i,request in enumerate([{"op":"observe"},{"op":"submit","diagnosis":DIAGNOSIS}])]
        payload = ("\n".join(json.dumps(row,ensure_ascii=False) for row in requests)+"\n").encode("utf8")
        env = dict(os.environ,PYTHONIOENCODING="cp936:surrogateescape",PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run([sys.executable,"-B",str(source/"mcode_factory_mcp.py"),str(folder),"SF-010"],
                              cwd=source,env=env,input=payload,capture_output=True,timeout=30)
        replies = [json.loads(line) for line in proc.stdout.decode("utf8").splitlines()]
        records = [json.loads(line) for line in (folder/"actions.jsonl").read_text("utf8").splitlines()]
        return dict(source=str(source),exit=proc.returncode,
                    errors=[row.get("error") for row in replies if row.get("error")],
                    receipts=[row.get("result",{}).get("content",[{}])[0].get("text") for row in replies],
                    recorded_actions=len(records),png_files=len(list(folder.glob("frame-*.png"))),
                    exact_chinese=bool(len(records)>1 and records[1]["request"].get("diagnosis") == DIAGNOSIS))


if __name__ == "__main__":
    result = dict(before=probe(ROOT/"model_runs/20261210-SF010-baseline-v2/runner-snapshot"),after=probe(ROOT))
    (Path(__file__).parent/"encoding-regression.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n","utf8")
    print(json.dumps(result,ensure_ascii=True))
