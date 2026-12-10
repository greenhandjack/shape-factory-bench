"""Use one existing CC Switch provider for a benchmark without changing globals.

Only a private temporary CODEX_HOME contains credentials. The model subject
receives the same restricted factory interface as other benchmark trials.
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import tomllib
from task_catalog import TASKS, task_id

ROOT = Path(__file__).resolve().parent


def cli_catalog(catalog, model, expanded=None):
    """CC Switch profiles may store compact UI entries, not CLI model metadata."""
    models=catalog.get("models",[]) if isinstance(catalog,dict) else []
    selected=[row for row in models if row.get("slug")==model]
    if not selected and isinstance(expanded,dict):
        selected=[row for row in expanded.get("models",[]) if row.get("slug")==model]
    if len(selected)!=1:
        raise ValueError("No unique CLI-compatible catalog entry for the requested model")
    return {"models":selected}


def load_profile(name, database=None):
    database = database or Path.home()/".cc-switch/cc-switch.db"
    with closing(sqlite3.connect(database.resolve().as_uri()+"?mode=ro",uri=True)) as connection:
        rows = connection.execute("SELECT id,name,settings_config FROM providers WHERE app_type='codex' AND (id=? OR name=?)",(name,name)).fetchall()
    if len(rows) != 1:
        raise ValueError("Provider profile must match exactly one existing Codex profile")
    identifier,display_name,raw = rows[0]
    data = json.loads(raw)
    config = tomllib.loads(data["config"])
    if not config.get("model") or not config.get("model_provider") or not isinstance(data.get("auth"),dict):
        raise ValueError("Provider profile needs a model, provider and authentication configuration")
    return identifier,display_name,data,config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",required=True)
    parser.add_argument("--levels",nargs="+",default=[task_id(name) for name in TASKS])
    parser.add_argument("--repeat",type=int,default=1)
    parser.add_argument("--protocol",choices=["baseline","evidence","layered"],default="baseline")
    parser.add_argument("--effort",default="high")
    parser.add_argument("--timeout",type=int,default=900)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--route-report",type=Path)
    parser.add_argument("--resume",action="store_true",help="Continue the existing --out experiment without rerunning finalized trials")
    args = parser.parse_args()
    identifier,name,data,config = load_profile(args.profile)
    global_config=Path.home()/".codex/config.toml"
    global_digest=hashlib.sha256(global_config.read_bytes()).hexdigest()
    route = dict(profile_id=identifier,profile_name=name,provider=config["model_provider"],requested_model=config["model"],
                 isolation="Temporary provider configuration; user/global settings are not changed")
    print(json.dumps(route,ensure_ascii=True),flush=True)
    with tempfile.TemporaryDirectory(prefix="shape-provider-profile-") as temp:
        private=Path(temp)
        (private/"config.toml").write_text(data["config"],"utf8")
        (private/"auth.json").write_text(json.dumps(data["auth"]),"utf8")
        if config.get("model_catalog_json"):
            path=Path(config["model_catalog_json"])
            if path.is_absolute() or len(path.parts) != 1:
                raise ValueError("Profile catalog must be a simple relative filename")
            expanded_path=Path.home()/".codex"/path
            expanded=json.loads(expanded_path.read_text("utf8")) if expanded_path.exists() else None
            catalog=cli_catalog(data.get("modelCatalog"),config["model"],expanded)
            (private/path).write_text(json.dumps(catalog,ensure_ascii=False),"utf8")
        env=dict(os.environ,CODEX_HOME=str(private),PYTHONDONTWRITEBYTECODE="1",PYTHONIOENCODING="utf-8")
        command=[sys.executable,"-B",str(ROOT/"model_benchmark.py"),"--model",config["model"],"--effort",args.effort,
                 "--levels",*args.levels,"--repeat",str(args.repeat),"--protocol",args.protocol,
                 "--timeout",str(args.timeout),"--resume" if args.resume else "--out",str(args.out.resolve())]
        code=subprocess.call(command,cwd=ROOT,env=env)
    route.update(exit=code,global_config_unchanged=global_digest==hashlib.sha256(global_config.read_bytes()).hexdigest())
    if args.route_report:
        args.route_report.parent.mkdir(parents=True,exist_ok=True)
        args.route_report.write_text(json.dumps(route,ensure_ascii=False,indent=2)+"\n","utf8")
    print(json.dumps(route,ensure_ascii=True),flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
