"""Deferred compile-only generator; actual accepted runtime and frozen source are mandatory."""
import argparse
import ast
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'full_compile_v2'
PRIOR=HERE.parent/'exact_gather_runtime_control_v1'
FINAL=HERE.parent/'exact-gather-final-audit-v1/result.json'
CANDIDATE=HERE.parent/'selective_exact_full_source_v1'
SOURCE_PARENT=HERE.parent/'full_source_v1/candidate-v1'
PARENT_CANDIDATE_SHA='e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca'
REVIEW_SHA='728275a84fdc6585f521642d980a3b2b46147580b04f6a70c193b489618e471a'
KERNEL=dict(bytes=46248,sha256='110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626')
PREPARER_SHA='ac8c18f39eae9292d94b404aa9b0ce07ac859dbabdedc2e208e69cd6b34297b3'
SOURCE_SCHEMA='row-owned1d-resident-P2-selective-exact-full-source-v1'
PRIOR_JOB='qeq-row-owned1d-exact-gather-checkpoint55-runtime-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-row-owned1d-exact-gather-checkpoint55-20260923-runtime-v1'
JOB='qeq-row-owned1d-selective-exact-full-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-compile-v1'
STATUS='PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER'
PINS={'control.py':'f7da983e47a361c504816df5a8f6fe5e81c0234eb9e5e5e33c86d3db1fadac00',
    'remote.py':'ab096c86516bf133557611ed510728e717bb7474f4e4058663e4214660d1e0f7',
    'elf_initializers.py':'aee81af3d53619d992ac3a626acbb3e697900afb3100e5055e6ef4f4652a3ebd',
    'test_initializers.py':'51e4546c9960b2de73eca9b9255010e8545ce9910a8fddab8aaa7b3dfec6ada6'}
TRANSPORT=HERE.parents[2]/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=16*1024**2,'Bounded regular local artifact '+str(path));return path.read_bytes()


def pin(value):need(isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) is not None,'Explicit actual SHA-256 required')


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


def once(text,old,new):need(text.count(old)==1,'Exact adapter anchor '+old[:90]);return text.replace(old,new,1)


def original(name):
    raw=read(BASE/name);need(item(raw)['sha256']==PINS[name],'Pinned full-compile parent '+name);return raw


FINAL_GATE='''    need(rc==0 and op['status']=='PASS_ROW_OWNED1D_EXACT_GATHER_READBACK_ONLY'
         and op['runtime_sessions_requested']==1,'Successful exact-gather native readback predecessor required')
    final_raw=t.regular_bytes(FINAL_AUDIT_PATH)
    need(t.sha(final_raw)==EXPECTED_FINAL_AUDIT_SHA,'Explicit actual accepted final-audit identity')
    final=json.loads(final_raw)
    need(final['status']=='PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN'
         and final['native_execution_proven'] is True and final['all_results_acknowledged'] is True
         and final['hardware_execution'] is False and final['full_solver_qualified'] is False
         and final['runtime_receipt_sha256']==receipt,'Accepted and acknowledged exact-gather q55 screen')
    bitwise=final['bitwise'];numerical=final['numerical']
    expected='8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60'
    need(bitwise['status']=='PASS_ALL3000_OUTPUT_WORDS_IDENTICAL'
         and bitwise['all_3000_output_words_bitwise_equal'] is True and bitwise['output_words']==3000
         and bitwise['expected_output_bits_sha256']==bitwise['observed_output_bits_sha256']==expected
         and bitwise['criterion_frozen_before_exact_gather_native_run'] is True
         and numerical['status']=='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED'
         and numerical['all_cases_pass_screen'] is True and numerical['numerical_thresholds_changed'] is False
         and numerical['output_bits_sha256']==expected,'Unchanged numerical screen and prospective full-output equality')
    need(final['raw_session']['capture']==record['files']['output/capture.npz']
         and final['compile_receipt_sha256']==record['files']['provenance/compile-receipt.json']['sha256'],
         'Accepted audit bound to this actual capture and compile')
    raw['accepted-final-audit']=final_raw
'''


SOURCE_EXTENSION='''    need(candidate['source_parent_manifest_sha256']=='e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca'
         and candidate['source_review_manifest_sha256']=='728275a84fdc6585f521642d980a3b2b46147580b04f6a70c193b489618e471a'
         and candidate['changed_source_files']==['kernel.csl'] and candidate['unchanged_source_file_count']==1003,
         'Reviewed full-P2 parent and exact selective kernel change')
    need(candidate['sources']['kernel.csl']==dict(bytes=46248,sha256='110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626')
         and set(candidate['source_parent_sources'])==set(candidate['sources'])
         and all(candidate['sources'][n]==candidate['source_parent_sources'][n] for n in candidate['sources'] if n!='kernel.csl'),
         'Fixed reviewed kernel; all layout, SDK and 1000 matrix modules unchanged')
    for name,value in [('logical_Hp_mode',0),('logical_Hq_mode',1),('physical_transport_mode',0),('declared_selective_mode_snapshot_bytes',4)]:
        need(type(candidate[name]) is int and candidate[name]==value,'Fixed selective arithmetic contract '+name)
    need(candidate['exact_gather_engine_byte_identical_to_review'] is True
         and candidate['source_math_byte_identical_except_one_truthful_comment'] is True,'Preserved gather and resident math')
    for name in ('compiled_transport_qualified','complete_replica_native_proof','sdk_resource_reservations_qualified'):
        need(candidate[name] is False,'No unearned transport/source claim '+name)
'''


QUALIFICATION='''def qualification_paths():
    return {name:HERE/name for name in ('derive.py','test_derive.py','test_initializers.py','tests-v1/result.json')} | {
        'candidate-source-tests':CANDIDATE/'prepare-tests-v1/result.json',
        'candidate-inner-tests':CANDIDATE/'tests-v2/result.json',
        'candidate-preparer':CANDIDATE/'prepare.py','candidate-prepare-tests':CANDIDATE/'test_prepare.py',
        'candidate-source-deriver':CANDIDATE/'derive.py','candidate-source-test-file':CANDIDATE/'test_source.py',
        'candidate-source-review':CANDIDATE/'review-v1/manifest.json',
        'candidate-manifest':CANDIDATE/'candidate-v1/manifest.json',
        'accepted-prior-final-audit':FINAL_AUDIT_PATH}

'''


def prior_function(prior_pins):
    text=original('control.py').decode();a=text.index('def prior(');b=text.index('def bootstrap(',a);text=text[a:b]
    a=text.index('    for name,pin in {');b=text.index('}.items():',a)+len('}.items():')
    text=text[:a]+'    for name,pin in PRIOR_PINS.items():'+text[b:]
    text=text.replace('PASS_ROW_OWNED1D_READBACK_ONLY','PASS_ROW_OWNED1D_EXACT_GATHER_READBACK_ONLY')
    text=once(text,"'row-owned1d-checkpoint55-runtime-v1'","'row-owned1d-exact-gather-checkpoint55-runtime-v1'")
    a=text.index('    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,')
    return text[:a]+FINAL_GATE+text[a:]


def transform(name,raw,receipt,candidate_sha,final_sha,prior_pins):
    for value in (receipt,candidate_sha,final_sha):pin(value)
    need(set(prior_pins)=={'launch_once.py','remote_once.py','acknowledge_once.py'},'Exact predecessor verifier pins')
    for value in prior_pins.values():pin(value)
    need(item(raw)['sha256']==PINS[name],'Pinned full compile source '+name)
    if name not in ('control.py','remote.py'):return raw
    text=raw.decode().replace('row-owned1d-full-p2-compile-v2','row-owned1d-selective-exact-full-compile-v1')
    text=text.replace('/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v2',NAMESPACE)
    text=text.replace(PARENT_CANDIDATE_SHA,candidate_sha)
    text=text.replace('row-owned1d-resident-P2-full-source-v1',SOURCE_SCHEMA)
    text=text.replace('PASS_COMPILED_ROW_OWNED1D_FULL_P2_SOLVER',STATUS)
    a=text.index('def verify_sources_contract(');b=text.index('\ndef ',a+1)
    text=text[:b]+SOURCE_EXTENSION+'\n'+text[b:]
    if name=='control.py':
        text=once(text,"PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/runtime_control_v1'",
            "PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_runtime_control_v1'")
        text=once(text,"CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/full_source_v1'",
            "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/selective_exact_full_source_v1'")
        text=text.replace('qeq-row-owned1d-checkpoint55-runtime-v1-20260923',PRIOR_JOB)
        text=text.replace('/home/ubuntu/qeq-row-owned1d-checkpoint55-20260923-runtime-v1',PRIOR_NAMESPACE)
        a=text.index('PRIOR_EXPECTED_RECEIPT=');b=text.index('def bootstrap(',a)
        header='PRIOR_EXPECTED_RECEIPT='+repr(receipt)+'\nEXPECTED_FINAL_AUDIT_SHA='+repr(final_sha)+'\nPRIOR_PINS='+repr(prior_pins)+"\nFINAL_AUDIT_PATH=HERE.parent/'exact-gather-final-audit-v1/result.json'\n\n"
        text=text[:a]+header+prior_function(prior_pins)+text[b:]
        a=text.index('def qualification_paths(');b=text.index('def prepare(',a)
        text=text[:a]+QUALIFICATION+text[b:]
        text=once(text,"('tests-v2/result.json','candidate-source-tests','candidate-derivation-capture')",
            "('tests-v1/result.json','candidate-source-tests','candidate-inner-tests')")
    compile(text,name,'exec');return text.encode()


def outputs(receipt,candidate_sha,final_sha,prior_pins):
    return {n:transform(n,original(n),receipt,candidate_sha,final_sha,prior_pins) for n in PINS}


def current_prior_pins():
    prepared=json.loads(read(PRIOR/'preparation.json'))
    result={}
    for name in ('launch_once.py','remote_once.py','acknowledge_once.py'):
        raw=read(PRIOR/name);need(item(raw)==prepared['outputs'][name],'Frozen actual predecessor control '+name);result[name]=item(raw)['sha256']
    for name,record in prepared['local_qualification'].items():
        need(item(read(record['path']))==record['identity'],'Preserved predecessor qualification '+name)
    return result


def admit_actual(receipt,final_sha,prior_pins):
    pin(receipt);pin(final_sha)
    need(item(read(TRANSPORT))['sha256']==TRANSPORT_SHA,'Pinned original runtime receipt verifier')
    t=load(TRANSPORT,'selective_actual_runtime_receipt_verifier')
    scope=dict(need=need,t=t,json=json,PRIOR=PRIOR,PRIOR_PINS=prior_pins,PRIOR_JOB=PRIOR_JOB,
        PRIOR_NAMESPACE=PRIOR_NAMESPACE,PRIOR_EXPECTED_RECEIPT=receipt,EXPECTED_FINAL_AUDIT_SHA=final_sha,
        FINAL_AUDIT_PATH=FINAL,TRANSPORT=TRANSPORT,load=load)
    exec(compile(prior_function(prior_pins),'actual-selective-predecessor-admission','exec'),scope)
    return scope['prior'](receipt)


def admit_candidate(candidate_sha):
    pin(candidate_sha);directory=CANDIDATE/'candidate-v1';raw=read(directory/'manifest.json')
    need(item(raw)['sha256']==candidate_sha,'Explicit actual frozen selective manifest')
    cm=json.loads(raw);parent_raw=read(SOURCE_PARENT/'manifest.json')
    need(item(parent_raw)['sha256']==PARENT_CANDIDATE_SHA,'Frozen full parent manifest')
    parent=json.loads(parent_raw)
    need(cm['source_parent_sources']==parent['sources'],'Exact full source ancestry')
    need(item(read(CANDIDATE/'prepare.py'))['sha256']==PREPARER_SHA
         and cm['generator']==item(read(CANDIDATE/'prepare.py')),'Reviewed source freeze tool')
    need(cm['pre_generation_tests']==item(read(CANDIDATE/'prepare-tests-v1/result.json'))
         and cm['freeze_test_source']==item(read(CANDIDATE/'test_prepare.py')),'Actual source freeze qualifications')
    need(cm['sources']['kernel.csl']==KERNEL,'Reviewed kernel bytes')
    paths=list((directory/'source').rglob('*'));need(not (directory/'source').is_symlink() and not any(p.is_symlink() for p in paths),'No source links')
    need({p.relative_to(directory/'source').as_posix() for p in paths if p.is_file()}==set(cm['sources']),'Closed frozen source inventory')
    for n,v in cm['sources'].items():need(item(read(directory/'source'/n))==v,'Frozen source '+n)
    im_raw=read(directory/'initializer-manifest.json');need(item(im_raw)==parent['initializer_manifest']==cm['initializer_manifest'],'Preserved initializer manifest')
    # Execute only the pure source-contract function; no receipt placeholder,
    # operational control generation, or remote main is needed for this check.
    remote=original('remote.py').decode()
    fn=next(n for n in ast.parse(remote).body if isinstance(n,ast.FunctionDef) and n.name=='verify_sources_contract')
    text=ast.get_source_segment(remote,fn).replace('row-owned1d-resident-P2-full-source-v1',SOURCE_SCHEMA)+'\n'+SOURCE_EXTENSION
    scope=dict(need=need,INITIALIZER_SHA=parent['initializer_manifest']['sha256'])
    exec(compile(text,'pure-selective-source-contract','exec'),scope)
    scope['verify_sources_contract'](cm,json.loads(im_raw))
    return dict(candidate_manifest_sha256=candidate_sha,source_files=len(cm['sources']),kernel=KERNEL,
        source_parent_manifest_sha256=PARENT_CANDIDATE_SHA,source_review_manifest_sha256=REVIEW_SHA)


def generate(receipt,candidate_sha,final_sha):
    for value in (receipt,candidate_sha,final_sha):pin(value)
    need(not any((HERE/n).exists() for n in (*PINS,'changes.diff','derivation.json','preparation.json','attempt-v1')),'Exclusive controls; preserve every prior attempt')
    prior_pins=current_prior_pins();predecessor=admit_actual(receipt,final_sha,prior_pins);candidate=admit_candidate(candidate_sha)
    test_raw=read(HERE/'tests-v1/result.json');test=json.loads(test_raw)
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Bounded source-generator tests passed')
    generated=outputs(receipt,candidate_sha,final_sha,prior_pins)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),v.decode().splitlines(True),
        fromfile='full_compile_v2/'+n,tofile='selective_exact_full_compile_v1/'+n)) for n,v in generated.items()).encode()
    for name,raw in {**generated,'changes.diff':diff}.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    result=dict(status='PASS_LOCAL_SELECTIVE_EXACT_FULL_COMPILE_DERIVATION_ONLY',predecessor=predecessor,candidate=candidate,
        expected_accepted_final_audit_sha256=final_sha,parent_sources=PINS,prior_controls=prior_pins,
        generator=item(read(Path(__file__))),tests=item(test_raw),outputs={n:item(v) for n,v in generated.items()},diff=item(diff),
        job=JOB,namespace=NAMESPACE,compile_success_status=STATUS,network_connections=0,compiler_invocations=0,runtime_sessions=0,
        prepared=False,launched=False,automatic_retry=False)
    with (HERE/'derivation.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('prior-receipt','candidate-sha256','exact-final-audit-sha256'):p.add_argument('--'+name,required=True)
    a=p.parse_args();generate(a.prior_receipt,a.candidate_sha256,a.exact_final_audit_sha256)
