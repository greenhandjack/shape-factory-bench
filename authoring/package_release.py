"""Create and independently unpack-check a complete, credential-free project ZIP."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
BLOCK_DIRS={'.git','.venv','node_modules','__pycache__','.pytest_cache'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text('utf8'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--check-dir',type=Path,required=True)
    p.add_argument('--compat-pillow',type=Path,help='Isolated Pillow 12.2 directory for declared-play-runtime checks')
    args=p.parse_args();output=args.output.resolve();check=args.check_dir.resolve()
    if output.is_relative_to(ROOT) or check.is_relative_to(ROOT):
        p.error('Archive and extraction directory must be outside the source project')
    if output.exists() or check.exists():p.error('Refuse to overwrite an existing delivery')
    summary=read(ROOT/'reports/20261210-challenge-batch2/results.json')
    execution=read(ROOT/'model_runs/20261210-DS41-challenge-batch2/execution.json')
    if not summary['complete'] or summary['baseline_finalized']!=7 or execution['active'] is not None:
        raise ValueError('Seven trial outcomes must be finalized before packaging')
    audit=read(ROOT/'reports/20261210-challenge-batch2/audit/audit.json')
    if not audit['ok'] or audit['checked']!=7:raise ValueError('All seven trajectories must pass evidence audit')
    from task_catalog import TASKS
    from run_store import source_files
    if len(TASKS)!=20:raise ValueError('Expected twenty registered tasks')
    files=[]
    for path in sorted(ROOT.rglob('*')):
        relative=path.relative_to(ROOT)
        if any(part in BLOCK_DIRS for part in relative.parts):continue
        if not path.is_file():continue
        if relative.as_posix()=='PACKAGE_MANIFEST.json':continue
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):raise ValueError('External link in project')
        name=path.name.lower()
        if name.startswith('.env') or name in {'auth.json','credentials.json','.controller.lock'} or name.endswith(('.pem','.pyc','.pyo','-api.txt')):
            continue
        files.append((path,relative.as_posix()))
    included={name for path,name in files}
    required=set(source_files())|{'README.md','ROADMAP.md','DELIVERY.md','requirements.txt','test_challenge_tasks.py'}
    if not required<=included:raise ValueError('Required release resource missing: '+str(required-included))
    manifest=dict(schema_version=1,created_at=datetime.now(timezone.utc).isoformat(),registered_tasks=20,
                  environment=dict(python=sys.version,pillow=__import__('PIL').__version__),
                  description='Full development snapshot; original results, model traces and seven challenge tasks retained.',
                  exclusions=sorted(BLOCK_DIRS)+['local credentials, environment files, runtime locks'],
                  files=[dict(path=name,bytes=path.stat().st_size,sha256=sha(path)) for path,name in files])
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for item,(path,name) in zip(manifest['files'],files):
            if sha(path)!=item['sha256']:raise ValueError('Source changed during packaging: '+name)
            z.write(path,'shape-factory-bench/'+name)
        z.writestr('shape-factory-bench/PACKAGE_MANIFEST.json',json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    check.mkdir(parents=True)
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None:raise ValueError('ZIP CRC failed')
        for member in z.namelist():
            if not (check/member).resolve().is_relative_to(check):raise ValueError('Archive entry leaves check directory')
        z.extractall(check)
    extracted=check/'shape-factory-bench'
    for item in manifest['files']:
        if sha(extracted/item['path'])!=item['sha256']:raise ValueError('Extracted checksum mismatch: '+item['path'])
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8',FACTORY_LESSON='')
    checks=[('acceptance',[sys.executable,'-B','benchmark.py','verify','--output',str(check/'acceptance')]),
            ('regression',[sys.executable,'-B','-m','unittest','discover','-v']),
            ('console-and-links',[sys.executable,'-B','authoring/release_checks.py','--output',str(check/'console-and-links.json')])]
    statuses=[]
    for name,command in checks:
        result=subprocess.run(command,cwd=extracted,env=env,capture_output=True,encoding='utf8',timeout=300)
        (check/(name+'.log')).write_text(result.stdout+result.stderr,'utf8')
        statuses.append(dict(check=name,exit=result.returncode))
        if result.returncode:raise ValueError('Extracted project failed '+name)
    checked=read(check/'acceptance/verify.json')
    if not checked['ok'] or checked['checked']!=20:raise ValueError('Extracted project task coverage differs')
    if args.compat_pillow:
        compat=dict(env,PYTHONPATH=str(args.compat_pillow.resolve()))
        probe=subprocess.check_output([sys.executable,'-c','import PIL;print(PIL.__version__)'],env=compat,encoding='utf8').strip()
        if probe!='12.2.0':raise ValueError('Compatibility environment is not Pillow 12.2.0')
        for name,command in [('compat-acceptance',[sys.executable,'-B','benchmark.py','verify','--output',str(check/'compat-acceptance')]),
                             ('compat-regression',[sys.executable,'-B','-m','unittest','discover','-v'])]:
            result=subprocess.run(command,cwd=extracted,env=compat,capture_output=True,encoding='utf8',timeout=300)
            (check/(name+'.log')).write_text(result.stdout+result.stderr,'utf8')
            statuses.append(dict(check=name,pillow=probe,exit=result.returncode))
            if result.returncode:raise ValueError('Extracted project failed '+name)
    receipt=dict(passed=True,archive=str(output),archive_sha256=sha(output),bytes=output.stat().st_size,
                 packaged_files=len(files),checks=statuses,extracted_tasks=20,
                 extracted_project=str(extracted),python=sys.version,pillow=__import__('PIL').__version__)
    report=output.with_suffix('.checks.json');report.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps(receipt,ensure_ascii=True))


if __name__=='__main__':main()
