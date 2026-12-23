"""Replay known historical suites with pinned source, never altered receipts/hashes."""
import hashlib
import json
from contextlib import contextmanager
from functools import lru_cache
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


SNAPSHOTS = {
    'astra-20261220-21.zip': 'db3de2aa73102b69d25296a21657bd18423e856171aa2575c2acc81338db51b8',
    'formal-50-v1.zip': 'bb8d9d5129cb6c2164ab2792be71323a16e3dc2ef0b8c970ffb5ee07d5ef9695',
    'formal-50-v1.1.zip': 'b9393d27f6954cb425dccc7849a18459ddd4ba98f0d8492d28053e098534c3ee',
}
HISTORICAL_SUITES = {
    '54687d5353e998b84ddb9136e60d34681f1df4a7': 'astra-20261220-21.zip',
    '3612ba6f415461e0dc8eceee46fce8ccad97e3e7': 'astra-20261220-21.zip',
    'factoryreason-50-v1': 'formal-50-v1.zip',
    'factoryreason-50-v1.1': 'formal-50-v1.1.zip',
}

# The Astra frames used Pillow's embedded Aileron fallback, before DejaVu Sans
# was installed on this machine. Reproduce that font lookup in this child only.
PILLOW_DEFAULT_BOOTSTRAP = """
import runpy, sys
from PIL import ImageFont
original = ImageFont.truetype
def frozen_font(font, *args, **kwargs):
    if font == 'DejaVuSans.ttf':
        raise OSError('Frozen Astra font profile: Pillow embedded default')
    return original(font, *args, **kwargs)
ImageFont.truetype = frozen_font
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
"""


@contextmanager
def frozen_source(suite):
    name = HISTORICAL_SUITES[suite]
    path = Path(__file__).resolve().parent / 'replay-snapshots' / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != SNAPSHOTS[name]:
        raise ValueError('Historical source snapshot checksum differs')
    with TemporaryDirectory(prefix='factory-frozen-replay-') as temporary:
        root = Path(temporary).resolve()
        with ZipFile(path) as archive:
            for member in archive.infolist():
                if not (root / member.filename).resolve().is_relative_to(root):
                    raise ValueError('Historical source snapshot contains an unsafe path')
            archive.extractall(root)
        yield root, name


def run_archived(suite, script, arguments, *, source=None):
    """Run a host-only query against the exact archived implementation."""
    with frozen_source(suite) as (root, name):
        target=(root/script).resolve()
        if not target.is_relative_to(root):
            raise ValueError('Historical query must stay inside its snapshot')
        if source is not None:
            if target.exists():
                raise ValueError('A historical query cannot overwrite archived source')
            target.write_text(source,'utf8')
        command = [sys.executable, '-B', '-X', 'utf8']
        if name == 'astra-20261220-21.zip':
            command += ['-c', PILLOW_DEFAULT_BOOTSTRAP]
        child = subprocess.run([*command, str(target), *map(str,arguments)],
                               cwd=root, capture_output=True, encoding='utf8',
                               env=dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1'))
        if child.returncode:
            raise ValueError('Historical replay failed: '+child.stderr.strip())
        return child.stdout.strip()


@lru_cache(maxsize=512)
def archived_metadata(task,suite):
    query='''import json,sys
import text_session as s
task,suite=sys.argv[1:]
expected=s.metadata(s.game_for(task))
if suite==getattr(s,'ORIGINAL_SUITE',None) and (task not in s.TASK_NAMES or int(task[3:])<=40):
    expected['suite_version']=suite
    expected['host_sha256'].update(s.ORIGINAL_HOST)
print(json.dumps(expected))
'''
    return json.loads(run_archived(suite,'_host_metadata_query.py',[task,suite],source=query))


def verify_archived(task, folder, suite):
    output=run_archived(suite,'text_session.py',[task,Path(folder).resolve()])
    try:
        return int(output)
    except ValueError as error:
        raise ValueError('Historical replay returned an invalid action count') from error
