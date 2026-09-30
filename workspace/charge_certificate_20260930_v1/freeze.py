"""Freeze the terminal, multiply audited represented-operator certificate."""
import datetime as dt
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def ident(p):
    raw=p.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def main():
    assert not (HERE/'SHA256_MANIFEST.json').exists()
    for name in ('build-capture-v2','audit-capture-v1','states-capture-v1','decision-audit-capture-v1'):
        x=json.loads((HERE/name/'result.json').read_text())
        assert x['known_terminated'] and x['passed'] and x['returncode']==0
    result=json.loads((HERE/'states-v1/result.json').read_text());audit=json.loads((HERE/'decision-audit-v1/result.json').read_text())
    assert result['states_checked']==150 and result['stress_certified_accepts']==0
    assert result['primary_original_checkpoint_acceptance']=={'pcg':True,'stationary':True}
    assert audit['status']=='PASS_DIRECT_FRACTION_DECISION_AUDIT'
    assert audit['raw_decision_states_checked']==30 and audit['bound_algebra_states_checked']==150
    with (HERE/'LOCAL_CLOSURE.json').open('x') as f:
        json.dump(dict(status='CLOSED_REPRESENTED_QEQ_ERROR_ENCLOSURES',
            utc=dt.datetime.now(dt.timezone.utc).isoformat(),native_runs=0,
            exact_state_enclosures=150,independent_direct_fraction_decisions=30,
            certified_under_explicit_arithmetic_assumptions=True,
            physical_model_certified=False,formal_software_verification=False,
            speedup_established=False,publication_ready=False),f,indent=2,sort_keys=True)
    paths=sorted(p for p in HERE.rglob('*') if p.is_file());assert not any(p.is_symlink() for p in paths)
    files={p.relative_to(HERE).as_posix():ident(p) for p in paths}
    with (HERE/'SHA256_MANIFEST.json').open('x') as f:
        json.dump(dict(schema='represented-qeq-error-certificate-v1',files=files),f,indent=2,sort_keys=True)
    print(json.dumps(dict(files=len(files)+1,manifest=ident(HERE/'SHA256_MANIFEST.json'),
        bytes_before_manifest=sum(i['bytes'] for i in files.values())),indent=2))
if __name__=='__main__':main()
