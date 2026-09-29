"""Fresh compile of explicit RX UT4; exact closed runtime failure predecessor."""
import difflib,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=HERE.parents[2]
PARENT=BASE/'concurrent_halo_compile_v1'
def need(v,label):
    if not v:raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def load(path,name,digest=None):
    if digest:need(ident(Path(path).read_bytes())['sha256']==digest,'Pinned '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m
PARENT_SHA='90473189f6f5e1bb322a02f290d60f01f6e627133991ff6c7204b39871aaf2c0'
OLD=load(PARENT/'derive.py','halo_compile_v3_original_deriver',PARENT_SHA);bind=OLD.bind
CANDIDATE=BASE/'concurrent_halo_native_v3/review-v1'
CANDIDATE_SHA='d71429ed453bc56e17c8433504459ffae966402f4e747ba4eb4de86b7213f852'
INITIALIZER_SHA=OLD.INITIALIZER_SHA;ARRAY_SHA=OLD.ARRAY_SHA;STATUS=OLD.STATUS
JOB='qeq-concurrent-halo12-compile-v3-20260923'
NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v3'
SCHEMA='concurrent-halo12-compile-v3'
PRIOR=BASE/'concurrent_halo_runtime_control_v3'
PRIOR_JOB='qeq-concurrent-halo12-runtime-v3-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v3'
PRIOR_RECEIPT='f5e281efb4082e65db858f901f8f1856f88c1b70a425a1e6af20779479970995'
PRIOR_STATUS='FAIL_RUNTIME'
ACK_SHA='570ce98480e9fc23e7ab00880c9e4432de7a491dc2630ed105f0ec85cf59c9da'
CHECKER=BASE/'concurrent_halo_initializer_replay_v1/elf_metadata.py'
CHECKER_SHA='6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d'
def configured():
    m=load(PARENT/'derive.py','halo_v3_configured_parent',PARENT_SHA)
    for name in ('HERE','CANDIDATE','CANDIDATE_SHA','JOB','NAMESPACE','SCHEMA','PRIOR','PRIOR_JOB','PRIOR_NAMESPACE','PRIOR_RECEIPT','PRIOR_STATUS'):
        setattr(m,name,globals()[name])
    return m
def bootstrap_source():return configured().bootstrap_source()
def outputs():
    need(ident((HERE/'elf_metadata.py').read_bytes())['sha256']==CHECKER_SHA,'Corrected reviewed initializer inspector')
    m=configured();made=m.outputs()
    old="CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_native_v1/review-v1'"
    new="CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_native_v3/review-v1'"
    made['control.py']=m.once(made['control.py'].decode(),old,new).encode()
    for n,raw in made.items():compile(raw,n,'exec')
    return made
def predecessor(receipt):
    need(receipt==PRIOR_RECEIPT,'Explicit actual failed runtime receipt')
    ackmod=load(PRIOR/'acknowledge_once.py','halo_v3_failed_runtime_ack',ACK_SHA)
    proof=ackmod.verify_local(receipt)
    need(proof['receipt_sha256']==receipt and proof['operation_returncode']==2 and proof['operation']['status']=='FAIL_RUNTIME','Preserve native transport failure')
    need(proof['operation']['compile_invocations']==0 and proof['operation']['runtime_sessions_requested']==1,'One failed runtime, no compiler')
    ack=read(PRIOR/'acknowledgement-v1/result.json')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=PRIOR_JOB,receipt_sha256=receipt,returncode=0,ssh_known_terminated=True,
        remote_completion_confirmed=True,all_jobs_received=True,other_jobs_unchanged=True,exact_received_transition_only=True,
        acknowledged_operation_status=PRIOR_STATUS,acknowledged_operation_returncode=2,acknowledged_runtime_sessions=1,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
    for k,v in expected.items():need(type(ack.get(k)) is type(v) and ack[k]==v,'Exact failed runtime ACK '+k)
    runtime=read(PRIOR/'runtime-v1/retrieved/logs/runtime.status.json')
    need(runtime['known_terminated'] is True and runtime['status']=='FAIL_COMMAND' and type(runtime['returncode']) is int,'Closed native process')
    names=('preparation.json','runtime-v1/intent.json','runtime-v1/result.json','runtime-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,operation_status=PRIOR_STATUS,operation_returncode=2,
        known_terminated=True,exact_ACK_verified=True,scientific_success_required=False,files={n:ident((PRIOR/n).read_bytes()) for n in names})
def qualification_paths():
    paths=configured().qualification_paths();source=BASE/'concurrent_halo_native_v3'
    paths['candidate-source-tests']=source/'tests-v1/result.json'
    paths['candidate-preparation']=source/'preparation-v1/result.json'
    paths.update({'rx-correction-source':source/'prepare.py','rx-correction-test-source':source/'test_source.py',
        'rx-correction-review':source/'CORRECTION.md','original-compiler-deriver':PARENT/'derive.py',
        'reviewed-initializer-replay':CHECKER.parent/'result-v1.json','reviewed-initializer-tests':CHECKER.parent/'tests-v1/result.json',
        'reviewed-initializer-source':CHECKER,'reviewed-initializer-test-source':CHECKER.parent/'test_gate.py'})
    return paths
def generate():
    need(not any((HERE/n).exists() for n in ('control.py','remote.py','lifecycle.py','collector.py','elf_metadata.py','derivation.json','preparation.json')),'Fresh compiler source directory')
    raw=CHECKER.read_bytes();need(ident(raw)['sha256']==CHECKER_SHA,'Exact reviewed checker copy')
    with (HERE/'elf_metadata.py').open('xb') as f:f.write(raw)
    made=outputs();need(ident((CANDIDATE/'manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Exact RX4 candidate')
    for name,raw in made.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    previous=BASE/'concurrent_halo_compile_v2'
    diff=''.join(''.join(difflib.unified_diff((previous/n).read_text().splitlines(True),raw.decode().splitlines(True),fromfile='preserved-v2/'+n,tofile='v3/'+n)) for n,raw in made.items())
    diff+=''.join(difflib.unified_diff((previous/'elf_metadata.py').read_text().splitlines(True),(HERE/'elf_metadata.py').read_text().splitlines(True),fromfile='preserved-v2/elf_metadata.py',tofile='v3/elf_metadata.py'))
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    value=dict(status='PASS_COMPILER_SOURCE_GENERATION_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        prior_failed_runtime_receipt=PRIOR_RECEIPT,initializer_inspector_sha256=CHECKER_SHA,
        old_FAIL_INITIALIZERS_preserved=True,outputs={n:ident(raw) for n,raw in made.items()},compiler_calls=0,network_connections=0)
    with (HERE/'derivation.json').open('x') as f:json.dump(value,f,indent=2)
    print(json.dumps(value,indent=2))
if __name__=='__main__':generate()
