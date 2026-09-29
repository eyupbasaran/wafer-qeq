"""Preserve every unprepared ABI6 source before its predecessor-only correction."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    src=HERE/'abi6';out=HERE/'abi6-before-runtime-v2-rebind'
    for name in ('preparation.json','attempt-v1','acknowledgement-v1'):
        if(src/name).exists():raise ValueError('ABI6 must remain unprepared')
    files={p.relative_to(src).as_posix():p.read_bytes() for p in src.rglob('*') if p.is_file()}
    if any(p.is_symlink() for p in src.rglob('*')):raise ValueError('Regular source snapshot only')
    out.mkdir()
    for name,raw in files.items():
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
    with(out/'snapshot-manifest.json').open('x') as f:json.dump(dict(status='PRESERVED_UNPREPARED_SOURCE_ONLY',files={n:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for n,v in files.items()}),f,indent=2)
    print(json.dumps(dict(status='PASS_EXCLUSIVE_SOURCE_SNAPSHOT',files=len(files),operations=0)))
if __name__=='__main__':main()
