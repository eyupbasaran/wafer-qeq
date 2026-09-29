"""Additive one-compile adapter for the identifier-only corrected component."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent
PARENT=SOURCE/'compile_control_v2/derive.py'
PARENT_SHA='c8aff7081c17033c4ec50aca48c9b2074402cf32fdc77138cac40790d920435d'
CANDIDATE_SHA='9b0fb1812b3e11478edfd2344c4ffd295f9d6947c60f24584c75fdaad2c9ba02'
OLD_CANDIDATE_SHA='cb0517298b9806fd74fda8a41fd2e1a902fee86f496f02f786981d299f98386c'
KERNEL_SHA='d3abc16a7b0c6450e9edd5f34c0bf0cfc97f6f252e0fb9286dc5773294bd539e'
PRIOR=SOURCE/'compile_control_v2'
PRIOR_JOB='qeq-cho105-paired-operator-compile-v2-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-compile-v2'
PRIOR_RECEIPT='e2fdaff5fa4d9dfb1f3bd8263bdc6947ec8f9a1669a413affd74c57dfb15d8a9'
PRIOR_CONTROL_SHA='f04a92ff889c92c7f3eaadc652f5a14437535b6a2641d444c08eea15cc645cf3'
PRIOR_PREP_SHA='cde29ebcac615fd90ee546bebabcad73583c3e9589bff75c077ea2952195fa6b'
PRIOR_ACK_SHA='9ec6e5d74da823693b87b30c0451fc732155f819e9c91b79febedfda16795151'
JOB='qeq-cho105-paired-operator-compile-v3-20260923'
NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-compile-v3'
SCHEMA='cho105-paired-operator-compile-v3'
def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def load(path,name,pin=None):
    raw=Path(path).read_bytes()
    if pin:need(ident(raw)['sha256']==pin,'Pinned source '+str(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def parent():
    m=load(PARENT,'paired_compile_v2_parent',PARENT_SHA)
    m.HERE=HERE;m.JOB=JOB;m.NAMESPACE=NAMESPACE;m.SCHEMA=SCHEMA
    return m
def pinned_json(path,sha):
    raw=Path(path).read_bytes();need(ident(raw)['sha256']==sha,'Exact preserved evidence '+str(path));return json.loads(raw)
def verify_failure_ack(ack,receipt):
    wanted=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=PRIOR_JOB,receipt_sha256=receipt,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,acknowledged_operation_status='FAIL_COMPILE',
        acknowledged_operation_returncode=2,acknowledged_runtime_sessions=0,all_jobs_received=True,
        exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None)
    for n,v in wanted.items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Preserved failed-compile ACK '+n)
    need(ack['live_compiler_linker_container_simulator']==[],'No live work in failed-compile ACK')
def predecessor(receipt):
    need(receipt==PRIOR_RECEIPT,'Explicit actual acknowledged failed-compile receipt')
    old=load(PRIOR/'control.py','paired_failed_compile_control',PRIOR_CONTROL_SHA)
    prep=pinned_json(PRIOR/'preparation.json',PRIOR_PREP_SHA)
    need(prep['control']==ident((PRIOR/'control.py').read_bytes()),'Frozen predecessor control')
    oldderive=load(PARENT,'paired_failed_compile_deriver',PARENT_SHA)
    for name,path in oldderive.qualification_paths().items():need(ident(path.read_bytes())==prep['local_qualification'][name],'Predecessor qualification preserved '+name)
    files={n:p.read_bytes() for n,p in old.package_paths().items()}
    need({n:ident(v) for n,v in files.items()}==prep['files'],'Predecessor original package unchanged')
    attempt=PRIOR/'attempt-v1';intent=json.loads((attempt/'intent.json').read_bytes())['manifest']
    need(intent['files']=={n:ident(v) for n,v in files.items()} and intent['remote_namespace']==PRIOR_NAMESPACE,'Original failed-compile intent')
    result=json.loads((attempt/'result.json').read_bytes())
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt and result['ssh_known_terminated'] is True,'Complete preserved retrieval')
    proof=old.t.verify_return(attempt/'retrieved',intent,PRIOR_JOB,dict(job=PRIOR_JOB,returncode=2,guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==receipt and proof['operation']['status']=='FAIL_COMPILE' and proof['operation_returncode']==2,'Authenticated parser failure, not scientific success')
    status=json.loads((attempt/'retrieved/logs/compile.status.json').read_bytes())
    need(status['known_terminated'] is True and status['returncode']==1 and status['status']=='FAIL_COMMAND','Original compiler terminated with parser failure')
    for n in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):need(not status[n],'No unresolved compiler custody '+n)
    need(status['termination'] is None,'No hidden compiler termination')
    ack=pinned_json(PRIOR/'acknowledgement-v1/result.json',PRIOR_ACK_SHA);verify_failure_ack(ack,receipt)
    names=('preparation.json','control.py','attempt-v1/intent.json','attempt-v1/result.json','attempt-v1/retrieved/retrieval-manifest.json','attempt-v1/retrieved/operation.json','attempt-v1/retrieved/logs/compile.status.json','acknowledgement-v1/result.json')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,remote_namespace=PRIOR_NAMESPACE,operation_status='FAIL_COMPILE',
        operation_returncode=2,compile_invocations=1,runtime_sessions=0,known_terminated=True,exact_ACK_verified=True,
        failure_preserved=True,scientific_success_required=False,final_shutdown_requested=False,
        local_evidence={n:ident((PRIOR/n).read_bytes()) for n in names})
def bootstrap_source():return parent().bootstrap_source()
def outputs():
    b=parent();out=b.outputs();u=b.parent().parent().utility()
    for n in ('control.py','remote.py'):
        s=out[n].decode();need(OLD_CANDIDATE_SHA in s,'Inherited candidate pin')
        s=s.replace(OLD_CANDIDATE_SHA,CANDIDATE_SHA)
        s=u.once(s,"dict(bytes=31925,sha256='9322cec72039ba58908b7525a53fb1011bf754785dfcb44dde3e7fbd44d49a6c')",f"dict(bytes=31937,sha256='{KERNEL_SHA}')")
        anchor="    need(candidate['original_initializer_source_hashes_not_reinterpreted'] is True,'Original initializer evidence retains its meaning')"
        s=u.once(s,anchor,anchor+"\n    need(candidate['identifier_correction']==dict(parent_manifest_sha256='"+OLD_CANDIDATE_SHA+"',old='packed',new='packed_index',occurrences=2,changed_source_files=['kernel.csl'],unchanged_source_file_count=38,arithmetic_changed=False,layout_changed=False,abi_changed=False),'Exact identifier-only correction')")
        if n=='control.py':
            s=u.once(s,"directory=CANDIDATE/'candidate-v1'","directory=CANDIDATE/'candidate-v2'")
            s=u.assignment(s,'PRIOR_JOB',PRIOR_JOB);s=u.assignment(s,'PRIOR_NAMESPACE',PRIOR_NAMESPACE)
        out[n]=s.encode()
    for n,raw in out.items():compile(raw,n,'exec')
    return out
def qualification_paths():
    paths=parent().qualification_paths()
    paths.update({'preserved-v2-deriver':PARENT,'tests-v1/result.json':HERE/'tests-v1/result.json','compile-v2-tests':PRIOR/'tests-v3/result.json',
        'candidate-manifest':SOURCE/'candidate-v2/manifest.json','candidate-freezer':SOURCE/'source_correction_v2/prepare.py',
        'candidate-deriver':SOURCE/'source_correction_v2/prepare.py','candidate-source-tests':SOURCE/'source_correction_v2/tests-v1/result.json',
        'candidate-freezer-tests':SOURCE/'source_correction_v2/tests-v1/result.json','candidate-freeze-capture':SOURCE/'source_correction_v2/freeze-v1/result.json'})
    return paths
def generate(receipt):
    proof=predecessor(receipt);need(ident((SOURCE/'candidate-v2/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Corrected frozen candidate')
    out=outputs();need(not any((HERE/n).exists() for n in (*out,'derivation.json','preparation.json')),'Fresh v3 source controls')
    t=json.loads((HERE/'tests-v1/result.json').read_bytes());need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0,'Bounded v3 tests')
    for n,raw in out.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_DEFERRED_SOURCE_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        predecessor=proof,outputs={n:ident(v) for n,v in out.items()},compiler_calls=0,runtime_sessions=0,network_connections=0),f,indent=2)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-receipt',required=True);generate(p.parse_args().prior_receipt)
