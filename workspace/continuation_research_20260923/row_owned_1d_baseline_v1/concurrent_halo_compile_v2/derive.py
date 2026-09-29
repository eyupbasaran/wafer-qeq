"""Fresh compile identity after the preserved, acknowledged v1 syntax failure."""
import hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=HERE.parents[2]
PARENT=BASE/'concurrent_halo_compile_v1'
def need(ok,label):
    if not ok:raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(p):return json.loads(Path(p).read_bytes())
def load(p,name,digest=None):
    if digest:need(ident(Path(p).read_bytes())['sha256']==digest,'Pinned '+str(p))
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
OLD=load(PARENT/'derive.py','halo_compile_v1_deriver','90473189f6f5e1bb322a02f290d60f01f6e627133991ff6c7204b39871aaf2c0')
bind=OLD.bind
CANDIDATE=BASE/'concurrent_halo_native_v2/review-v1'
CANDIDATE_SHA='76f50f2891c211ad6e4d8403966518ffb7b535310d048cfb0a9ef2da457fffd0'
INITIALIZER_SHA=OLD.INITIALIZER_SHA
ARRAY_SHA=OLD.ARRAY_SHA
JOB='qeq-concurrent-halo12-compile-v2-20260923'
NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v2'
SCHEMA='concurrent-halo12-compile-v2'
STATUS=OLD.STATUS
PRIOR=PARENT
PRIOR_JOB='qeq-concurrent-halo12-compile-v1-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v1'
PRIOR_RECEIPT='0c0e649335adacd39669455ebdc80f0d74ac36334f40bc76c5912292a793dfa9'
PRIOR_STATUS='FAIL_COMPILE'
def configured():
    m=load(PARENT/'derive.py','halo_v2_configured_parent','90473189f6f5e1bb322a02f290d60f01f6e627133991ff6c7204b39871aaf2c0')
    for n in ('HERE','CANDIDATE','CANDIDATE_SHA','JOB','NAMESPACE','SCHEMA','PRIOR','PRIOR_JOB','PRIOR_NAMESPACE','PRIOR_RECEIPT','PRIOR_STATUS'):setattr(m,n,globals()[n])
    return m
def bootstrap_source():return configured().bootstrap_source()
def outputs():
    m=configured();made=m.outputs()
    old="CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_native_v1/review-v1'"
    new="CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_native_v2/review-v1'"
    made['control.py']=m.once(made['control.py'].decode(),old,new).encode()
    for n,raw in made.items():compile(raw,n,'exec')
    return made
def predecessor(receipt):
    need(receipt==PRIOR_RECEIPT,'Explicit actual failed compiler receipt')
    pd=OLD;pc=load(PARENT/'control.py','halo_failed_compile_control','9409d1b146d5b3e3b9c55629148e6f978d6ec3dc1a7ab44d2364632ce76cc45a')
    with bind('derive',pd):files,_=pc.payload()
    intent=read(PARENT/'attempt-v1/intent.json')['manifest'];need(intent['files']=={n:ident(v) for n,v in files.items()},'Exact original failed package')
    result=read(PARENT/'attempt-v1/result.json');need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt,'Closed failed delivery')
    proof=pc.t.verify_return(PARENT/'attempt-v1/retrieved',intent,PRIOR_JOB,dict(job=PRIOR_JOB,returncode=2,guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==receipt and proof['operation_returncode']==2 and proof['operation']['status']=='FAIL_COMPILE','Preserved compiler failure, not a success')
    ack=read(PARENT/'acknowledgement-v1/result.json')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=PRIOR_JOB,receipt_sha256=receipt,returncode=0,ssh_known_terminated=True,
        remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,acknowledged_operation_status='FAIL_COMPILE',
        acknowledged_operation_returncode=2,acknowledged_runtime_sessions=0,shutdown_timer_cancelled=True,final_shutdown_requested=False,
        final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
    for n,v in expected.items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Exact failed operation ACK '+n)
    names=('preparation.json','attempt-v1/intent.json','attempt-v1/result.json','attempt-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,operation_status='FAIL_COMPILE',operation_returncode=2,
        known_terminated=True,exact_ACK_verified=True,scientific_success_required=False,files={n:ident((PARENT/n).read_bytes()) for n in names})
def qualification_paths():
    paths=configured().qualification_paths()
    corrected=BASE/'concurrent_halo_native_v2'
    paths['candidate-source-tests']=corrected/'tests-v1/result.json'
    paths['candidate-preparation']=corrected/'preparation-v1/result.json'
    paths.update({'syntax-correction-source':corrected/'prepare.py','syntax-correction-test-source':corrected/'test_source.py',
        'syntax-correction-review':corrected/'REVIEW.md','previous-compiler-deriver':PARENT/'derive.py'})
    return paths
def generate():
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'derivation.json','preparation.json')),'Fresh source controls')
    need(ident((CANDIDATE/'manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Exact syntax-only corrected preview')
    import difflib
    for n,b in made.items():
        with (HERE/n).open('xb') as f:f.write(b)
    diff=''.join(''.join(difflib.unified_diff((PARENT/n).read_text().splitlines(True),b.decode().splitlines(True),fromfile='failed-v1/'+n,tofile='v2/'+n)) for n,b in made.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_COMPILER_SOURCE_GENERATION_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        prior_failed_receipt=PRIOR_RECEIPT,outputs={n:ident(b) for n,b in made.items()},compiler_calls=0,network_connections=0),f,indent=2)
if __name__=='__main__':generate()
