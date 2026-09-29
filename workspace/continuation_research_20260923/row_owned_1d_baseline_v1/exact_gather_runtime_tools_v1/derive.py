"""Local source-only same-q55 exact-gather runtime adapter; no operational controls."""
import argparse
import ast
import difflib
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE/'runtime_tools'
CANDIDATE=BASE/'exact_gather_operator_v1/candidate-v1'
CANDIDATE_SHA='efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580'
OLD_CANDIDATE='3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'
COMPILE_JOB='qeq-row-owned1d-exact-gather-compile-v1-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-row-owned1d-exact-gather-20260923-compile-v1'
COMPILE_STATUS='PASS_COMPILED_ROW_OWNED1D_EXACT_GATHER_OPERATOR'
JOB='qeq-row-owned1d-exact-gather-checkpoint55-runtime-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-row-owned1d-exact-gather-checkpoint55-20260923-runtime-v1'
RUNTIME_STATUS='PASS_ROW_OWNED1D_EXACT_GATHER_READBACK_ONLY'
EXPECTED_OUTPUT='8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60'
PINS={'driver.py':'d1fbc377cfc76ea8b28223ce2b6be5ccc51eb3cfdf4fa21fdb2f28d0fc39987f',
    'contract.py':'a9f42ba9be5c2a15dbcbe5b68f87253a5b91476adad355443c1d9010935fdcf4',
    'check_session.py':'29ccc500046ee7c4c4b1667013f54adacffca7d1a32b99300dcf8ebd73e7d83e',
    'audit.py':'e4f2509e74fac51955a05945b1a0783fc56c1bf127e687dbcf227d884867f574',
    'compile_admission.py':'87a564f7095c05f89a7228d06228aa1917f40c49522d54b2ab66395035882ef9',
    'prepare_runtime.py':'62cb8b95c1f874d15c4c92106d157892f53ed33413a5402fcfdea07147a3d0f3',
    'finalize.py':'844ff8d93c6918ef61f04b7f1542efe36bdd11f6cf30cb67d5c3edd383af968b',
    'test_driver.py':'a6751d189217efcf266ccf5f68133433f02ab0a03126fe530efa0b5b458c5ec9'}


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def original(name):
    raw=(OLD/name).read_bytes();need(ident(raw)['sha256']==PINS[name],'Pinned original runtime source '+name);return raw


def replace(text,old,new,count=1):need(text.count(old)==count,'Exact source adapter '+old[:90]);return text.replace(old,new)


QUALIFICATIONS="""    qp={n:HERE/n for n in ('derive.py','test_derivation.py','test_adapter.py','test_driver.py','driver.py','contract.py',
        'check_session.py','audit.py','compile_admission.py','prepare_runtime.py','finalize.py','PROTOCOL.md')}
    qp.update({'derivation-tests':HERE/'derivation-tests-v2/result.json','adapter-tests':HERE/'adapter-tests-v1/result.json',
        'driver-tests':HERE/'driver-tests-v1/result.json','compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json',
        'compile-result':COMPILE_BASE/'attempt-v1/result.json','candidate-source':BASE/'exact_gather_operator_v1/candidate-v1/manifest.json',
        'parent':PARENT,'parent-prepare':BASE.parent/'compensated_checkpoint_screen_v1/prepare_runtime.py',
        'parent-derive':BASE.parent/'compensated_checkpoint_screen_v1/derive.py',
        'original-numerics':BASE.parent/'parallel_checkpoint_screen_v1/numerics/screen_numerics.py',
        'original-prefix-manifest':PREFIX_BASE/'manifest.json','baseline-final-audit':BASE/'final-audit-v1/result.json'})
"""


BITWISE_CODE="""def bitwise_gate(output_bits):
    words=audit.bits(output_bits,'Exact-gather output',output=True)
    actual=audit.digest(words.tobytes())
    return dict(status='PASS_ALL3000_OUTPUT_WORDS_IDENTICAL' if actual==EXPECTED_OUTPUT_SHA else 'FAIL_ALL3000_OUTPUT_WORDS_DIFFER',
        all_3000_output_words_bitwise_equal=actual==EXPECTED_OUTPUT_SHA,output_words=3000,
        expected_output_bits_sha256=EXPECTED_OUTPUT_SHA,observed_output_bits_sha256=actual,
        baseline_runtime_receipt_sha256='e97664e914cf54fa16d130ad0e3401a274578cac61be70a9103272b1f112dacc',
        criterion_frozen_before_exact_gather_native_run=True)


def classify(numeric,bitwise):
    p.need(numeric['status']=='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED'
        and type(numeric['all_cases_pass_screen']) is bool,'Explicit completed numerical screen result')
    equal=bitwise['all_3000_output_words_bitwise_equal']
    p.need(type(equal) is bool and bitwise['expected_output_bits_sha256']==EXPECTED_OUTPUT_SHA
        and bitwise['output_words']==3000,'Prospective all-word equivalence gate')
    if not equal:return 'NATIVE_EXACT_GATHER_Q55_OUTPUT_BITS_DIFFER'
    return 'PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN' if numeric['all_cases_pass_screen'] else 'NATIVE_EXACT_GATHER_Q55_NUMERICALLY_NOT_ACCEPTED'


"""


def transform(name,raw):
    text=raw.decode()
    if name=='contract.py':text=replace(text,OLD_CANDIDATE,CANDIDATE_SHA)
    elif name=='driver.py':
        text=replace(text,'c.read(candidate_path,200000)','c.read(candidate_path,512*1024)')
        text=replace(text,'row-owned1d-replicated-vector-source-v1','row-owned1d-exact-gather-operator-source-v1')
        text=replace(text,'PASS_COMPILED_ROW_OWNED1D_OPERATOR',COMPILE_STATUS)
    elif name=='compile_admission.py':
        text=replace(text,'import types','import types\nimport re')
        text=replace(text,"BASE = HERE.parent / 'compile_control_v2'","BASE = HERE.parent / 'exact_gather_compile_v1'")
        text=replace(text,OLD_CANDIDATE,CANDIDATE_SHA)
        text=replace(text,"ACTUAL_RECEIPT_SHA = '9299a5ad7230ff95c1f87522754f053126683a254948fc255a9509eaf5c66d55'\n",'')
        text=replace(text,'if expected != ACTUAL_RECEIPT_SHA:',"if not isinstance(expected,str) or re.fullmatch('[0-9a-f]{64}',expected) is None:")
        text=replace(text,'Explicit actual completed 1D receipt required','Explicit actual completed exact-gather receipt required')
        text=replace(text,'qeq-row-owned1d-spmv-compile-v2-20260923',COMPILE_JOB)
        text=replace(text,'/home/ubuntu/qeq-row-owned1d-spmv-20260923-compile-v2',COMPILE_NAMESPACE)
        text=replace(text,'PASS_COMPILED_ROW_OWNED1D_OPERATOR',COMPILE_STATUS)
    elif name=='prepare_runtime.py':
        text=replace(text,'import json','import json\nimport re')
        text=replace(text,"OUT=BASE/'runtime_control_v1'","OUT=BASE/'exact_gather_runtime_control_v1'")
        text=replace(text,"COMPILE_BASE=BASE/'compile_control_v2'","COMPILE_BASE=BASE/'exact_gather_compile_v1'")
        text=replace(text,"COMPILE_RECEIPT='9299a5ad7230ff95c1f87522754f053126683a254948fc255a9509eaf5c66d55'\n",'')
        text=replace(text,"need(receipt==COMPILE_RECEIPT and memory_end==35952,'Exact successful 1D compile')",
            "need(isinstance(receipt,str) and re.fullmatch('[0-9a-f]{64}',receipt) is not None\n        and type(memory_end) is int and 0<memory_end<=48128,'Explicit admitted exact-gather compile')")
        for old,new in [('qeq-row-owned1d-spmv-compile-v2-20260923',COMPILE_JOB),
            ('/home/ubuntu/qeq-row-owned1d-spmv-20260923-compile-v2',COMPILE_NAMESPACE),
            ('PASS_COMPILED_ROW_OWNED1D_OPERATOR',COMPILE_STATUS),
            ('qeq-row-owned1d-checkpoint55-runtime-v1-20260923',JOB),
            ('/home/ubuntu/qeq-row-owned1d-checkpoint55-20260923-runtime-v1',NAMESPACE),
            ('PASS_ROW_OWNED1D_READBACK_ONLY',RUNTIME_STATUS)]:text=replace(text,old,new)
        text=replace(text,"PREFIX_SHA='", "PREFIX_BASE=BASE/'runtime_tools/fixture-v1'\nPREFIX_SHA='")
        text=text.replace("HERE/'fixture-v1/matrix-prefixes.npz'","PREFIX_BASE/'matrix-prefixes.npz'")
        text=text.replace("HERE/'fixture-v1/manifest.json'","PREFIX_BASE/'manifest.json'")
        text=replace(text,'continuation_research_20260923/row_owned_1d_baseline_v1/compile_control_v2',
            'continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_compile_v1')
        text=text.replace('row-owned1d-checkpoint55-runtime-v1','row-owned1d-exact-gather-checkpoint55-runtime-v1')
        text=replace(text,'one_q55_complete_row_accuracy_screen','one_q55_exact_gather_matched_screen')
        text=replace(text,'One complete-row 1D q55 accuracy-only product; no solver or compiler.',
            'One exact-gather complete-row q55 matched product; no solver or compiler.')
        start=text.index('    qp={n:HERE/n ');end=text.index('    qualified={}',start)
        text=text[:start]+QUALIFICATIONS+text[end:]
    elif name=='finalize.py':
        text=replace(text,'import audit','import audit\nEXPECTED_OUTPUT_SHA='+repr(EXPECTED_OUTPUT))
        start=text.index('def classify(');end=text.index('def finalize():',start)
        text=text[:start]+BITWISE_CODE+text[end:]
        text=replace(text,"out=p.BASE/'final-audit-v1'","out=p.BASE/'exact-gather-final-audit-v1'")
        text=replace(text,"p.HERE/'fixture-v1/matrix-prefixes.npz'","p.PREFIX_BASE/'matrix-prefixes.npz'")
        text=replace(text,"p.write(out/'numerical.json',numeric);result.update(status=classify(numeric),numerical=numeric)",
            "bitwise=bitwise_gate(capture['final_output_bits'])\n        p.write(out/'numerical.json',numeric);p.write(out/'bitwise.json',bitwise)\n        result.update(status=classify(numeric,bitwise),numerical=numeric,bitwise=bitwise)")
        text=replace(text,"finalize()['status']=='PASS_NATIVE_ROW_OWNED_Q55_SCREEN'","finalize()['status']=='PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN'")
    compile(text,name,'exec');return text.encode()


def outputs():return {n:transform(n,original(n)) for n in PINS}


def generate():
    raw=(CANDIDATE/'manifest.json').read_bytes();need(ident(raw)['sha256']==CANDIDATE_SHA,'Exact frozen standalone exact-gather source')
    meta=json.loads(raw);need(meta['schema']=='row-owned1d-exact-gather-operator-source-v1','Standalone exact-gather source schema')
    need(not any((HERE/n).exists() for n in (*PINS,'derivation.json','changes.diff')),'Fresh local source adapter; no overwrite')
    tests=json.loads((HERE/'derivation-tests-v2/result.json').read_bytes())
    need(tests['passed'] is True and tests['known_terminated'] is True and tests['failure'] is None and tests['returncode']==0,'Bounded derivation tests complete')
    values=outputs()
    for name,raw in values.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),v.decode().splitlines(True),fromfile='standalone/'+n,tofile='exact-gather/'+n)) for n,v in values.items())
    with (HERE/'changes.diff').open('x',encoding='utf8') as f:f.write(diff)
    result=dict(status='PASS_LOCAL_EXACT_GATHER_RUNTIME_SOURCE_ADAPTER_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        original_pins=PINS,outputs={n:ident(v) for n,v in values.items()},diff=ident(diff.encode()),
        expected_output_bits_sha256=EXPECTED_OUTPUT,operational_controls_generated=False,actual_compile_receipt_required=True,
        actual_compile_ACK_required=True,network_connections=0,runtime_sessions=0,compiler_invocations=0)
    with (HERE/'derivation.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--generate-local-sources',action='store_true',required=True)
    parser.parse_args();generate()
