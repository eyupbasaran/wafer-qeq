"""Freeze a terminal separately audited projected-CG diagnostic."""
import datetime as dt
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def identity(p):
    raw=p.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def main():
    assert not (HERE/'SHA256_MANIFEST.json').exists()
    for stage in ('checker-capture-v1','audit-capture-v1'):
        r=json.loads((HERE/stage/'result.json').read_text())
        assert r['passed'] and r['known_terminated'] and r['returncode']==0
    r=json.loads((HERE/'audit-v1/result.json').read_text())
    assert r['status']=='PASS_SAVED_PCG_CORRECTION_AUDIT' and r['states_checked']==150
    assert r['false_provisional_accepts']==0
    assert r['primary_equal_five_H_gate']=={'fsai':True,'jacobi':False}
    with (HERE/'LOCAL_CLOSURE.json').open('x') as f:
        json.dump(dict(status='CLOSED_PROVISIONAL_PCG_CORRECTION',
            utc=dt.datetime.now(dt.timezone.utc).isoformat(),states_checked=150,
            primary_equal_five_H_gate=r['primary_equal_five_H_gate'],native_runs=0,
            certified_bound=False,publication_ready=False),f,indent=2,sort_keys=True)
    paths=sorted(p for p in HERE.rglob('*') if p.is_file());assert not any(p.is_symlink() for p in paths)
    files={p.relative_to(HERE).as_posix():identity(p) for p in paths}
    with (HERE/'SHA256_MANIFEST.json').open('x') as f:
        json.dump(dict(schema='provisional-pcg-charge-correction-v1',files=files),f,indent=2,sort_keys=True)
    print(json.dumps(dict(files=len(files)+1,manifest=identity(HERE/'SHA256_MANIFEST.json'),
        total_bytes=sum(x['bytes'] for x in files.values())),indent=2))
if __name__=='__main__':main()
