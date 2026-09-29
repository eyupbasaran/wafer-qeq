"""Reuse the reviewed 240s compile-only transport in a fresh probe namespace.

Exactly one compile launch in compile-v1, no simulator, no automatic retry.
Production/SCA sources and completed attempts are read-only inputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
SCA=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1')
CANDIDATE_SHA='42965d0d323569af32da109017bf329764e2ca299cf26b0c976cef11f3e69db1'
PINS={'aws_compile.py':'9b635f662be8f67022d1b9f80bb30b69936458a3d32847a29a014b3f45883b4d',
      'remote_compile.py':'faf50c55d8904a466170ae90942e908052e04fe33f3029865536a4669c8ffde8'}
AUDIT_SHA='79c8605663f85d1de16ddd2c07dc57d3f8413010394c600bee4f8810fbfb33da'
TEST_SHA='dc58431b7d808a71caaaa7878da34b29d3092e8003ee62801748a8677e430081'

def need(ok,label):
    if not ok:raise ValueError(label)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def exact(path,digest):
    need(path.is_file() and not path.is_symlink(),'Regular source')
    raw=path.read_bytes();need(sha(raw)==digest,'Pinned source '+str(path));return raw
def change(raw,old,new):
    need(raw.count(old)==1,'Unique reviewed transport substitution '+old[:70])
    return raw.replace(old,new,1)

def artifacts():
    local=exact(SCA/'aws_compile.py',PINS['aws_compile.py']).decode()
    remote=exact(SCA/'remote_compile.py',PINS['remote_compile.py']).decode()
    local=change(local,'ubuntu@16.171.5.14','ubuntu@13.60.34.91')
    local=change(local,"namespace='/home/ubuntu/sca2027-resident-selected-20260916-compile-'",
                       "namespace='/home/ubuntu/qeq-checkpoint-probe-selected-20260922-compile-'")
    local=change(local,"job='sca2027-resident-selected-compile-'+version+'-20260916'",
                       "job='qeq-checkpoint-probe-selected-compile-'+version+'-20260922'")
    local=change(local,"root.name.startswith('sca2027-resident-selected-')",
                       "root.name.startswith('qeq-checkpoint-probe-selected-')")
    remote=change(remote,'ROOT.name.startswith("sca2027-resident-selected-")',
                         'ROOT.name.startswith("qeq-checkpoint-probe-selected-")')
    return {'transport.generated.py':local.encode(),'remote_compile.py':remote.encode()}

def preflight():
    exact(HERE/'candidate-selected-v1/manifest.json',CANDIDATE_SHA)
    exact(HERE/'audit.py',AUDIT_SHA);exact(HERE/'test_probe.py',TEST_SHA)
    test=json.loads((HERE/'tests-v3/result.json').read_text())
    need(test['passed'] and test['known_terminated'] and test['returncode']==0,'Local adversarial tests passed')
    for name in ('generation-full-v1','generation-selected-v1'):
        need(json.loads((HERE/name/'result.json').read_text())['passed'],'Source generation passed')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','launch','retrieve','acknowledge'])
    args=p.parse_args();preflight();files=artifacts()
    if args.action=='prepare':
        need(all(not (HERE/name).exists() for name in files),'Fresh generated transport files')
        for name,raw in files.items():
            compile(raw,str(HERE/name),'exec')
        for name,raw in files.items():
            with (HERE/name).open('xb') as f:f.write(raw)
        plan=dict(status='COMPILE_ONLY_PREPARED_NOT_LAUNCHED',parent_transport_pins=PINS,
                  changed_transport_fields=['current IP','new namespace','new guard job'],
                  candidate_sha256=CANDIDATE_SHA,audit_sha256=AUDIT_SHA,tests_sha256=TEST_SHA,
                  compiler_seconds=240,runtime_sessions=0,automatic_retry=False,
                  generated_files={n:dict(bytes=len(r),sha256=sha(r)) for n,r in files.items()})
        with (HERE/'compile-plan.json').open('x') as f:json.dump(plan,f,indent=2)
    for name,raw in files.items():need((HERE/name).read_bytes()==raw,'Exact generated transport')
    scope={'__name__':'probe_transport','__file__':str(HERE/'transport.generated.py')}
    exec(compile(files['transport.generated.py'],scope['__file__'],'exec'),scope)
    scope[args.action]('v1')

if __name__=='__main__':main()
