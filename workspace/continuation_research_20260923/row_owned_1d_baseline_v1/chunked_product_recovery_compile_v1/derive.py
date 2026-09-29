"""Deferred compile-only adapter for an exactly recovered and acknowledged predecessor."""
import argparse
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'chunked_product_compile_v1/derive.py'
PARENT_SHA='ef3f19e2a1a9449f447ace573b607c312a669f8cc038211a5f83f088abe1ff5c'
RECOVERY=HERE.parent/'selective_exact_full_recovery_v1'
RECOVERY_PINS={'recover.py':'9418a372ba6b85dc83d1cafacc727270bd5d6f5b11133fd81b454a58c615067a',
    'recovered_evidence.py':'969595363013ed170222fbdc85199796ce632a5006b7aa2c6b7584aae49ebcab'}
JOB='qeq-row-owned1d-chunked-product-recovery-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-row-owned1d-chunked-product-recovery-20260923-compile-v1'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=16*1024**2,'Bounded local source '+str(path))
    return path.read_bytes()


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def parent():
    need(item(read(PARENT))['sha256']==PARENT_SHA,'Pinned unchanged original chunked compile deriver')
    return load(PARENT,'unchanged_chunked_compile_deriver')


def once(text,old,new):
    need(text.count(old)==1,'Exact unique recovery adapter anchor '+old[:90]);return text.replace(old,new,1)


RECOVERY_LOADER='''def recovery_helpers():
    for name,pin in RECOVERY_PINS.items():
        need(t.sha(t.regular_bytes(RECOVERY/name))==pin,'Pinned reviewed recovery helper '+name)
    if 'recover' in sys.modules:
        need(Path(sys.modules['recover'].__file__).resolve()==(RECOVERY/'recover.py').resolve(),
             'No unrelated recovery module import')
    load(RECOVERY/'recover.py','recover')
    return load(RECOVERY/'recovered_evidence.py','chunked_successor_recovered_evidence')

'''


def prior_function():
    old=parent().prior_function()
    text=once(old,'def prior(receipt):',
        "def prior(receipt):\n    need(receipt==PRIOR_EXPECTED_RECEIPT,'Exact explicitly selected recovered receipt')\n"
        "    recovered_helpers=recovery_helpers()\n    recovered=recovered_helpers.admit(receipt)\n"
        "    recovered_ack=recovered_helpers.require_ack(receipt,recovered)")
    for a,b in [("PRIOR/'runtime-v1/result.json'","RECOVERY/'recovery-v1/result.json'"),
                ("PRIOR/'acknowledgement-v1/result.json'","RECOVERY/'acknowledgement-v1/result.json'"),
                ("PRIOR/'runtime-v1/retrieved/retrieval-manifest.json'","RECOVERY/'recovery-v1/retrieved/retrieval-manifest.json'"),
                ("PRIOR/'runtime-v1/retrieved'","RECOVERY/'recovery-v1/retrieved'"),
                ("PRIOR/'runtime-v1/retrieved/logs/runtime.status.json'","RECOVERY/'recovery-v1/retrieved/logs/runtime.status.json'"),
                ("result['status']=='PASS_COMPLETE_RETRIEVAL'","result['status']=='PASS_RECOVERED_COMPLETE_RETRIEVAL'")]:
        text=once(text,a,b)
    text=once(text,"files={n:t.item(v) for n,v in raw.items()})",
        "files={n:t.item(v) for n,v in raw.items()},\n"
        "        original_transport_status='FAIL_TRANSPORT',original_failed_capture_preserved=True,\n"
        "        recovery_provenance=recovered['recovery_provenance'],recovery_acknowledgement=recovered_ack)")
    compile(text,'recovery-aware-successor-prior','exec');return text


def outputs(receipt):
    p=parent();p.pin(receipt);old=p.outputs(receipt);answer={}
    for name,raw in old.items():
        if name not in ('control.py','remote.py'):answer[name]=raw;continue
        text=raw.decode().replace('row-owned1d-chunked-product-compile-v1','row-owned1d-chunked-product-recovery-compile-v1')
        text=text.replace(p.NAMESPACE,NAMESPACE)
        if name=='control.py':
            start=text.index('def prior(');end=text.index('def bootstrap(',start)
            header="RECOVERY=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/selective_exact_full_recovery_v1'\n"
            header+='RECOVERY_PINS='+repr(RECOVERY_PINS)+'\n\n'
            text=text[:start]+header+RECOVERY_LOADER+prior_function()+text[end:]
            text=once(text,"        'candidate-manifest':CANDIDATE/'candidate-v1/manifest.json'}",
                "        'candidate-manifest':CANDIDATE/'candidate-v1/manifest.json',\n"
                "        'unchanged-chunked-deriver':HERE.parent/'chunked_product_compile_v1/derive.py',\n"
                "        'recovery-source':RECOVERY/'recover.py',\n"
                "        'recovery-evidence-helper':RECOVERY/'recovered_evidence.py'}")
            text=once(text,"('derive.py','test_derive.py','test_initializers.py','tests-v1/result.json')",
                "('derive.py','test_derive.py','test_initializers.py','tests-v2/result.json')")
            text=once(text,"('tests-v1/result.json','candidate-source-tests'",
                "('tests-v2/result.json','candidate-source-tests'")
        compile(text,name,'exec');answer[name]=text.encode()
    return answer


def admit_actual(receipt):
    p=parent();p.pin(receipt)
    need(item(read(p.TRANSPORT))['sha256']==p.TRANSPORT_SHA,'Pinned original runtime receipt verifier')
    transport=load(p.TRANSPORT,'recovered_chunked_predecessor_transport')
    scope=dict(need=need,t=transport,json=json,sys=sys,Path=Path,PRIOR=p.PRIOR,PRIOR_PINS=p.PRIOR_PINS,
        PRIOR_JOB=p.PRIOR_JOB,PRIOR_NAMESPACE=p.PRIOR_NAMESPACE,PRIOR_EXPECTED_RECEIPT=receipt,
        PRIOR_PREPARATION_SHA=p.PRIOR_PREPARATION_SHA,TRANSPORT=p.TRANSPORT,load=load,
        RECOVERY=RECOVERY,RECOVERY_PINS=RECOVERY_PINS)
    exec(compile(RECOVERY_LOADER+prior_function(),'actual-recovered-predecessor-admission','exec'),scope)
    return scope['prior'](receipt)


def generate(receipt):
    p=parent();p.pin(receipt)
    need(not any((HERE/name).exists() for name in (*p.PINS,'changes.diff','derivation.json','preparation.json','attempt-v1')),
        'Fresh recovery-aware compile controls only; no overwrite')
    predecessor=admit_actual(receipt)  # Actual receipt and complete exact ACK before any control output.
    candidate=p.admit_candidate()
    test_raw=read(HERE/'tests-v2/result.json');test=json.loads(test_raw)
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0
         and test['failure'] is None,'Bounded recovery-compile adapter tests passed')
    generated=outputs(receipt);previous=p.outputs(receipt)
    diff=''.join(''.join(difflib.unified_diff(previous[name].decode().splitlines(True),value.decode().splitlines(True),
        fromfile='unchanged-chunked-compile/'+name,tofile='recovered-predecessor-chunked-compile/'+name))
        for name,value in generated.items()).encode()
    for name,raw in {**generated,'changes.diff':diff}.items():
        with (HERE/name).open('xb') as stream:stream.write(raw)
    result=dict(status='PASS_LOCAL_RECOVERY_AWARE_CHUNKED_COMPILE_DERIVATION_ONLY',
        predecessor=predecessor,candidate=candidate,original_chunked_deriver=item(read(PARENT)),
        recovery_helpers=RECOVERY_PINS,generator=item(read(Path(__file__))),tests=item(test_raw),
        outputs={name:item(raw) for name,raw in generated.items()},diff=item(diff),job=JOB,namespace=NAMESPACE,
        compile_success_status=p.STATUS,network_connections=0,compiler_invocations=0,runtime_sessions=0,
        prepared=False,launched=False,automatic_retry=False,scientific_success_required=False)
    with (HERE/'derivation.json').open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--prior-receipt',required=True)
    generate(parser.parse_args().prior_receipt)
