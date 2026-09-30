"""Freeze only a terminal, separately audited local diagnostic."""
import datetime as dt
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent

def identity(p):
    raw=p.read_bytes()
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def main():
    assert not (HERE/'SHA256_MANIFEST.json').exists()
    for stage in ('prepare-capture-v1','checker-capture-v1','audit-capture-v1'):
        r=json.loads((HERE/stage/'result.json').read_text())
        assert r['passed'] and r['known_terminated'] and r['returncode']==0
    r=json.loads((HERE/'audit-v1/result.json').read_text())
    assert r['status']=='PASS_SAVED_CORRECTION_AUDIT'
    assert r['states_checked']==150 and r['false_provisional_accepts']==0
    assert r['primary_fsai_feasibility_gate'] is True and r['certified_bound'] is False
    rows=[x for p in r['problems'].values() for x in p['fsai']['rows']]
    actual=[x for x in rows if x['kind']=='actual_native_endpoint']
    stress=[x for x in rows if x['kind']=='constructed_not_solver_iterate']
    assert len(actual)==7 and len(stress)==8
    assert all(x['first_provisional_pass'] is not None for x in actual)
    assert all(x['first_provisional_pass'] is None for x in stress)
    closure=dict(status='CLOSED_PROVISIONAL_CORRECTION_DIAGNOSTIC',
        utc=dt.datetime.now(dt.timezone.utc).isoformat(),native_runs=0,
        states_checked=150,actual_provisional_pass=7,stress_provisional_pass=0,
        certified_bound=False,strongest_correction_control_tested=False,
        native_speedup=False,publication_ready=False)
    with (HERE/'LOCAL_CLOSURE.json').open('x') as f:json.dump(closure,f,indent=2,sort_keys=True)
    paths=sorted(p for p in HERE.rglob('*') if p.is_file())
    assert not any(p.is_symlink() for p in paths)
    files={p.relative_to(HERE).as_posix():identity(p) for p in paths}
    with (HERE/'SHA256_MANIFEST.json').open('x') as f:
        json.dump(dict(schema='provisional-charge-correction-v1',files=files),f,indent=2,sort_keys=True)
    print(json.dumps(dict(files=len(files)+1,manifest=identity(HERE/'SHA256_MANIFEST.json'),
        total_bytes=sum(x['bytes'] for x in files.values())),indent=2))

if __name__=='__main__':main()
