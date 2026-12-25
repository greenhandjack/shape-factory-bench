"""Publish reconciled usage alongside the shared audit's original accumulator."""
import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve()
audit=root/'audit.json'
original=json.loads(audit.read_text('utf8'))
normal=json.loads((root/'usage-normalization.json').read_text('utf8'))
assert original['usage']==normal['client_recorded_usage']
(root/'audit.client-recorded.json').write_bytes(audit.read_bytes())
original['client_recorded_usage']=original['usage']
original['usage']=normal['standardized_usage']
original['usage_reconciliation']='Standardized from immutable per-response provider_usage; see usage-normalization.json. Original shared audit retained in audit.client-recorded.json.'
audit.write_text(json.dumps(original,ensure_ascii=False,indent=2)+'\n','utf8')
files={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
       for p in sorted(root.rglob('*')) if p.is_file() and p.name!='checksums.txt'}
(root/'checksums.txt').write_text(''.join(f'{digest}  {name}\n' for name,digest in files.items()),'utf8',newline='\n')
print('Reconciled usage published; raw records and original audit preserved.')
