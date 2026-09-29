"""Correct one local qualification path in an additive fresh compile adapter."""
import argparse
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_compile_v1'
PRIOR_RECEIPT='e97664e914cf54fa16d130ad0e3401a274578cac61be70a9103272b1f112dacc'
CANDIDATE=HERE.parent/'full_source_v1'
CANDIDATE_SHA='e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca'
PINS={'control.py':'2bcaa9dcfbac27707ce9f876e8b580d7704891e888c6f0d301390f920c4f584d',
    'remote.py':'6bf5b22bec637f7d39c262765d4af3288cb7b433ce9172d2ef14a4e2ea81f846',
    'elf_initializers.py':'aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd',
    'test_initializers.py':'51e4546c9960b2de73eca9b9255010e8545ce9910a8fddab8aaa7b3dfec6ada6'}
PARENT_DERIVE_SHA='0f725b577e85629f92e30a9ca9c5ee078ce0dae5d038f763c0996ff9a2b1ea79'
JOB='qeq-row-owned1d-full-p2-compile-v2-20260923'
NAMESPACE='/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v2'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved file');return path.read_bytes()

def parent_module():
    raw=read(PARENT/'derive.py');need(item(raw)['sha256']==PARENT_DERIVE_SHA,'Pinned previous admission producer')
    spec=importlib.util.spec_from_file_location('full_compile_v2_preserved_admission',PARENT/'derive.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def transform(name,raw):
    need(item(raw)['sha256']==PINS[name],'Pinned full_compile_v1 '+name)
    if name not in ('control.py','remote.py'):return raw
    text=raw.decode();edits=[]
    old='row-owned1d-full-p2-compile-v1';new='row-owned1d-full-p2-compile-v2'
    need(text.count(old)>0,'Existing old operation identity');edits.append((old,new));text=text.replace(old,new)
    old='/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v1'
    if name=='remote.py':
        need(text.count(old)==1,'One old remote namespace');new=NAMESPACE;edits.append((old,new));text=text.replace(old,new)
    else:
        old="('tests-v1/result.json','candidate-source-tests','candidate-derivation-capture')"
        new="('tests-v2/result.json','candidate-source-tests','candidate-derivation-capture')"
        need(text.count(old)==1,'One qualification lookup correction');edits.append((old,new));text=text.replace(old,new)
    reverse=text
    for old,new in reversed(edits):reverse=reverse.replace(new,old)
    need(reverse.encode()==raw,'Byte-reversible minimal changes only')
    compile(text,name,'exec');return text.encode()

def outputs():return {name:transform(name,read(PARENT/name)) for name in PINS}

def generate(receipt):
    need(receipt==PRIOR_RECEIPT,'Exact actual q55 predecessor receipt required')
    predecessor=parent_module().admit_actual(receipt)
    need(not any((HERE/n).exists() for n in (*PINS,'changes.diff','derivation.json','preparation.json','attempt-v1')),'Exclusive controls only; no preparation or launch')
    test=json.loads(read(HERE/'tests-v2/result.json'))
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Passed bounded local tests')
    generated=outputs()
    diff=''.join(''.join(difflib.unified_diff(read(PARENT/n).decode().splitlines(True),raw.decode().splitlines(True),
        fromfile='full_compile_v1/'+n,tofile='full_compile_v2/'+n)) for n,raw in generated.items()).encode()
    for n,raw in {**generated,'changes.diff':diff}.items():
        with (HERE/n).open('xb') as stream:stream.write(raw)
    record=dict(status='PASS_ADDITIVE_LOCAL_QUALIFICATION_PATH_CORRECTION_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        predecessor=predecessor,parent_sources=PINS,parent_admission_producer_sha256=PARENT_DERIVE_SHA,
        generator=item(read(Path(__file__))),test_result=item(read(HERE/'tests-v2/result.json')),
        outputs={n:item(raw) for n,raw in generated.items()},diff=item(diff),
        job=JOB,remote_namespace=NAMESPACE,network_connections=0,compile_invocations=0,runtime_sessions=0,
        prepared=False,launched=False,automatic_retry=False)
    with (HERE/'derivation.json').open('x',encoding='utf-8') as stream:json.dump(record,stream,indent=2)
    need(all(item(read(PARENT/n))['sha256']==pin for n,pin in PINS.items()),'Every v1 parent preserved')
    print(json.dumps(record,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-receipt',required=True);generate(p.parse_args().prior_receipt)
