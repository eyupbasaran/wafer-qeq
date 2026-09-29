"""Preserve unprepared ABI6 source before the ABI5-runtime-v3 identity rebind."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    src=HERE/'abi6';out=HERE/'abi6-before-runtime-v3-rebind'
    for n in ('preparation.json','attempt-v1','acknowledgement-v1'):
        if(src/n).exists():raise ValueError('ABI6 must remain unprepared')
    if any(p.is_symlink() for p in src.rglob('*')):raise ValueError('Regular sources only')
    files={p.relative_to(src).as_posix():p.read_bytes() for p in src.rglob('*') if p.is_file()};out.mkdir()
    for n,b in files.items():
        p=out/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)
    with(out/'snapshot-manifest.json').open('x') as f:json.dump(dict(status='PRESERVED_UNPREPARED_SOURCE_ONLY',files={n:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) for n,b in files.items()}),f,indent=2)
    print(json.dumps(dict(status='PASS_EXCLUSIVE_SOURCE_SNAPSHOT',files=len(files),operations=0)))
if __name__=='__main__':main()
