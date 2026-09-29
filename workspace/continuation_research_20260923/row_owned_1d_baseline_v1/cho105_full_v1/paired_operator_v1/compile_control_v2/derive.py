"""Additive ABI7 compiler correction: exact complete CHO package inputs."""
import argparse, importlib.util, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent
PARENT=SOURCE/'compile_control_v1/derive.py'
PARENT_SHA='bfb5dcf87787d4f58c49d6232c827b33770fcabee3d0b56a30d1f99b966c8305'
JOB='qeq-cho105-paired-operator-compile-v2-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-compile-v2'
SCHEMA='cho105-paired-operator-compile-v2'
PERMUTATION_SHA='ee05dea138625e0b8dca2a6e0fe61e964e3b175e7bf029da0d0266f1cb694a98'

def parent():
    import hashlib
    raw=PARENT.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned unchanged v1 derivation')
    spec=importlib.util.spec_from_file_location('paired_compile_v1_parent',PARENT)
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    m.HERE=HERE;m.JOB=JOB;m.NAMESPACE=NAMESPACE;m.SCHEMA=SCHEMA
    return m

_base=parent()
need=_base.need;ident=_base.ident;load=_base.load
CANDIDATE_SHA=_base.CANDIDATE_SHA
INITIALIZER_SHA=_base.INITIALIZER_SHA
INITIALIZER_HELPER_SHA=_base.INITIALIZER_HELPER_SHA
PRIOR=_base.PRIOR;PRIOR_JOB=_base.PRIOR_JOB;PRIOR_NAMESPACE=_base.PRIOR_NAMESPACE
source_contract=_base.source_contract
def predecessor(receipt):return parent().predecessor(receipt)
def bootstrap_source():return parent().bootstrap_source()

def outputs():
    b=parent();u=b.parent().utility();made=b.outputs()
    s=made['control.py'].decode()
    s=u.once(s,"'permutation.npz':ORIGINAL/'permutation.npz'","'permutation.npz':directory/'permutation.npz'")
    s=u.once(s,'0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182',PERMUTATION_SHA)
    anchor="    im=json.loads(raw);verify_sources_contract(cm,im)"
    s=u.once(s,anchor,anchor+'''
    # Read every carried CHO input, even the local-only matrix audit archives.
    need(set(cm['carried_parent_files'])=={'h32_csr.npz','matrix-arrays.npz','initializer-manifest.json','permutation.npz'},'Closed carried CHO inputs')
    for name,pin in cm['carried_parent_files'].items():
        need(t.item(t.regular_bytes(directory/name))==pin,'Exact carried CHO input '+name)
'''.rstrip())
    # The obsolete original 3000-row candidate must no longer be reachable.
    s=u.once(s,"ORIGINAL=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1'\n",'')
    need('ORIGINAL' not in s,'No original 3000-row input dependency')
    made['control.py']=s.encode()
    for n,raw in made.items():compile(raw,n,'exec')
    return made

def qualification_paths():
    paths=parent().qualification_paths()
    paths['tests-v1/result.json']=HERE/'tests-v3/result.json'
    paths.update({'preserved-v1-deriver':PARENT,'compile-v2-tests':HERE/'tests-v3/result.json',
        'corrected-component-contract':SOURCE/'qualification_v2/contract.py',
        'corrected-component-tests':SOURCE/'qualification_v2/core-tests-v1/result.json'})
    return paths

def generate(receipt):
    proof=predecessor(receipt)
    need(ident((SOURCE/'candidate-v1/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Actual frozen ABI7 candidate')
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'preparation.json','derivation.json')),'Fresh v2 compiler sources')
    tests=json.loads((HERE/'tests-v3/result.json').read_bytes())
    need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode']==0,'Bounded v2 tests passed')
    for name,raw in made.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_DEFERRED_SOURCE_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        predecessor=proof,outputs={n:ident(v) for n,v in made.items()},preserved_v1_deriver_sha256=PARENT_SHA,
        compiler_calls=0,runtime_sessions=0,network_connections=0),f,indent=2)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-receipt',required=True);generate(p.parse_args().prior_receipt)
