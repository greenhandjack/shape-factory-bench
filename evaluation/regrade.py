"""Re-score an existing frozen batch offline, preserving every original input/result."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluation.scorecard import SCORING_POLICY
from text_session import save

DERIVED={'REPORT.md','summary.json','results.csv','official.json','active.json','audit.json','checksums.txt',
         'REPAIRS.md','repair-controls.json','REVIEW-NOTES.md','FINDINGS.md','COMPARISON.md','comparison.csv',
         'postprocess.json','regression.json','REGRESSION.txt','attempt-accounting.json'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text('utf-8-sig'))


def manifest(root):
    return {p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()}


def regrade(source,target,adapter,resume=False):
    source,target=source.resolve(),target.resolve()
    if source==target or target.is_relative_to(source) or source.is_relative_to(target):
        raise ValueError('Use a separate sibling output directory')
    plan=read(source/'plan.json')
    before=manifest(source)
    exists=target.exists()
    if exists and not resume:raise ValueError('Refusing to overwrite an existing regrade directory')
    if exists:
        origin=read(target/'regrade-origin.json')
        if origin['original_file_sha256']!=before or origin['scoring_policy']!=SCORING_POLICY:
            raise ValueError('Resume source or scoring policy differs')
    else:
        target.mkdir(parents=True)
        for path in source.iterdir():
            if path.is_dir():shutil.copytree(path,target/path.name)
            elif path.name=='EXPERIMENT.md':
                history=target/'original-experiment';history.mkdir(exist_ok=True)
                shutil.copy2(path,history/path.name)
            elif path.name not in DERIVED and not path.name.startswith('offline-'):
                shutil.copy2(path,target/path.name)
    original_cards={r['task']:r for r in read(source/'summary.json')}
    raw={}
    for cfg in source.glob('*/[0-9][0-9]/config.json'):
        for path in cfg.parent.iterdir():
            if path.is_file() and path.name not in {'metrics.json','trace.txt','independent-audit.json'}:
                raw[path.relative_to(source).as_posix()]=sha(path)
    for relative,digest in raw.items():
        if sha(target/relative)!=digest:raise ValueError('Raw evidence differs before regrade: '+relative)
    if sha(target/'plan.json')!=before['plan.json']:raise ValueError('Frozen plan differs')
    if not exists:
        save(target/'regrade-origin.json',dict(scoring_policy=SCORING_POLICY,
            utc=datetime.now(timezone.utc).isoformat(),source_name=source.name,
            original_file_sha256=before,raw_evidence_sha256=raw,
            statement='Offline policy re-evaluation of old attempts; no new model calls or invented human ratings.'))
    (target/'SCORING.md').write_text(f'''# 统一自动评分：{SCORING_POLICY}

本目录是 `{source.name}` 既有轨迹的离线复判副本，不是新的模型跑测。正式提交并满足模拟器全部客观约束即通过。文字诊断不计分，也不要求人工评阅。

原始配置、当时题面/工具、动作、事件、最终布局和原始评分保持逐字节不变；历史输入中的人工评分文字仅代表当时版本。新口径只改变派生指标与汇总，旧版完整报告另行保留。历史录屏帧摘要仍按冻结源码逐动作核对。

未交卷自动不通过，length等结束原因单列，不将其等同答案算错。旧诊断人工分数不补填为4，也不影响主成绩。`strict_pass` 为 `automatic_pass` 的兼容字段，不再产生pending_review。
''','utf8')
    commands=[['review_repairs.py',str(target)],['text_report.py',str(target),'--audit']]
    if 'shift-dispatch-v4-rebook' in plan['tasks']:
        commands.append(['audit_shifts.py',str(target),'shift-dispatch-v4-rebook'])
    for command in commands:
        print(source.name+': '+command[0],flush=True)
        child=subprocess.run([sys.executable,'-B','-X','utf8',*command],cwd=ROOT,capture_output=True,encoding='utf8')
        output = (child.stdout + child.stderr).rstrip('\r\n')
        (target/('regrade-'+Path(command[0]).stem+'.txt')).write_text(
            output + '\n' if output else '', 'utf8', newline='\n')
        if child.returncode:raise RuntimeError(child.stderr[-3000:])
    cards=read(target/'summary.json')
    delta=[]
    for card in cards:
        original=original_cards[card['task']]
        if card['machine_pass']!=original['machine_pass']:
            raise ValueError('The objective contract changed: '+card['task'])
        expected='unsubmitted' if not card['submitted'] else ('pass' if card['machine_pass'] else 'failed')
        if card['decision']!=expected or card['scoring_policy']!=SCORING_POLICY:
            raise ValueError('Unexpected automatic decision: '+card['task'])
        if card['decision']!=original['decision']:
            if original['decision']!='pending' or card['decision']!='pass':
                raise ValueError('Unexpected policy delta: '+card['task'])
            delta.append(dict(task=card['task'],before=original['decision'],after=card['decision']))
    for relative,digest in raw.items():
        if sha(target/relative)!=digest:raise ValueError('Raw evidence was changed: '+relative)
    if manifest(source)!=before:raise ValueError('The original batch was modified')
    save(target/'policy-delta.json',dict(scoring_policy=SCORING_POLICY,tasks=len(cards),
        automatic_pass=sum(c['automatic_pass'] for c in cards),changed=delta,
        original_files_unchanged=True,raw_files_verified=len(raw),new_model_calls=0))
    # Match the repository LF convention before hashing derived text on Windows.
    # Preserve every source file copied as evidence, including the original plan.
    for path in target.rglob('*'):
        key=path.relative_to(target).as_posix()
        if not path.is_file() or (key in before and key not in DERIVED
                and path.name not in {'metrics.json','trace.txt','independent-audit.json'}):
            continue
        if 'original-experiment' in path.parts:
            continue
        data=path.read_bytes()
        if b'\r\n' in data:
            path.write_bytes(data.replace(b'\r\n',b'\n'))
    child=subprocess.run([sys.executable,'-B','-X','utf8','text_audit.py',str(target),'--adapter',adapter],
        cwd=ROOT,capture_output=True,encoding='utf8')
    if child.returncode:raise RuntimeError(child.stderr[-3000:])
    print(child.stdout.strip(),flush=True)
    print(json.dumps(read(target/'policy-delta.json'),ensure_ascii=False),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('target',type=Path)
    parser.add_argument('--adapter',choices=['text_codex.py','text_deepseek.py'],required=True)
    parser.add_argument('--resume',action='store_true',help='Resume derived outputs only after checking original and copied evidence hashes.')
    a=parser.parse_args();regrade(a.source,a.target,a.adapter,a.resume)
