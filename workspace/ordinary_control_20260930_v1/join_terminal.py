"""Local read-only join of saved ABI32 endpoint, raw archive and owned-process custody."""
import hashlib,importlib.util,json,sys
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent;O=H/'runtime-v1';T=O/'retrieval-v1/retrieved'
def need(v,s):
    if not v:raise ValueError(s)
def raw(p):
    p=Path(p);need(p.is_file() and not p.is_symlink(),'Regular evidence '+str(p));return p.read_bytes()
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read(p):return json.loads(raw(p))
def load(p,n,pin=None):
    if pin:need(ident(raw(p))['sha256']==pin,'Pinned helper '+n)
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def main():
    out=H/'terminal-join-v1';need(not out.exists(),'Fresh join namespace')
    review=read(H/'binding-v1/review.json')
    for name,pin in review['files'].items():need(ident(raw(H/name))==pin,'Frozen pre-outcome file '+name)
    d=load(H/'runtime-tools-v1/adapter.py','ordinary_terminal_adapter');prepared=d.prepared(O);m=prepared['manifest']
    receipt_raw=raw(T/'retrieval-manifest.json');receipt=json.loads(receipt_raw);retrieval=read(O/'retrieval-v1/result.json')
    need(retrieval['receipt_sha256']==ident(receipt_raw)['sha256'] and retrieval['job']==receipt['job']==m['job'],'Actual complete receipt join')
    paths=list(T.rglob('*'));need(not any(p.is_symlink() for p in paths),'No returned links')
    need({p.relative_to(T).as_posix() for p in paths if p.is_file()}==set(receipt['files'])|{'retrieval-manifest.json'},'Closed returned tree')
    for name,pin in receipt['files'].items():need(ident(raw(T/name))==pin,'Returned exact file '+name)
    for name,pin in m['files'].items():need(ident(raw(T/name))==pin,'Unchanged original package '+name)
    need(read(T/'package-manifest.json')==m,'Returned prepared manifest')
    need(retrieval['status']=='PASS_COMPLETE_RUNTIME_RETRIEVAL' and retrieval['file_count']==len(receipt['files']) and
        retrieval['operation_returncode']==receipt['returncode'],'Complete outer result')
    operation=read(T/'operation.json');need(operation==retrieval['operation'],'Identical operation outcome')
    need(operation['compile_invocations']==0 and operation['runtime_sessions_requested'] in (0,1) and operation['automatic_retry'] is False,'One-only no-compile custody')
    launch=read(O/'launch-v1/result.json');bootstrap=read(T/'.transport/bootstrap-owner.json');supervisor=read(T/'.transport/supervisor-owner.json')
    need(launch==json.loads(raw(O/'launch-v1/stdout.txt').decode().strip()[9:]) and launch['pid']==bootstrap['pid'],'Captured detached response joins bootstrap')
    for owner in (bootstrap,supervisor):need(owner['pid']==owner['pgid']==owner['sid'] and owner['start_ticks']>0,'Owned separate session')
    need(bootstrap['pid']!=supervisor['pid'] and bootstrap['start_ticks']<=supervisor['start_ticks'],'Ordered distinct launch owners')
    for name,code,limit in [('launch-v1',raw(O/'bootstrap.py'),180),('retrieval-v1',d.collector_source(m,False).encode(),240),
            ('acknowledgement-v1',d.acknowledgement_source(m,ident(receipt_raw)['sha256']).encode(),120)]:
        folder=O/name;intent=read(folder/'intent.json');transport=read(folder/'transport-result.json')
        need(raw(folder/'remote-source.py')==code and intent==dict(command=prepared['command'],source=ident(code),timeout_seconds=limit,
            automatic_retry=False,ssh_processes_requested=1),'Exact bounded transport intent '+name)
        need(transport['returncode']==0 and transport['ssh_known_terminated'] is True and transport['ssh_processes_requested']==1 and transport['automatic_retry'] is False,'Completed one-shot transport '+name)
    ack=read(O/'acknowledgement-v1/result.json')
    need(ack==read(O/'acknowledgement-v1/stdout.txt') and ack==dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=m['job'],receipt_sha256=ident(receipt_raw)['sha256'],
        shutdown_requested=False,deadline_uptime=None,all_jobs_received=True,remote_evidence_modified=False),'Exact received ACK, no shutdown')
    closure=read(H/'runtime-observation-v1/closure-v1/summary.json')
    need(closure['status']=='PASS_PINNED_IDLE_UNARMED_VM' and closure['received_jobs']==130 and closure['scientific_processes']==[] and
        closure['shutdown_requested'] is False and closure['boot_id']==m['boot_id'],'Post-ACK pinned idle census')
    support=load(T/'process_support.py','ordinary_fatal_recheck','b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7')
    fatal=support.explicit_simulator_fatal(T/'sim.log');trace=support.trace_inventory(T)
    proc=read(T/'logs/runtime.status.json') if operation['runtime_sessions_requested'] else None
    numerical=None;accepted=False;clean=False;memory=None
    if proc:
        owner=read(T/'logs/runtime.owner.json')
        need(owner['pid']==owner['pgid'] and owner['pid'] not in (bootstrap['pid'],supervisor['pid']) and owner['start_ticks']>=supervisor['start_ticks'],'Runtime group joins distinct owner')
        remote=m['namespace'];sdk='/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python'
        command=[sdk,'-B',remote+'/driver.py','--build',remote+'/build','--fixture',remote+'/fixture','--output',remote+'/output',
            '--admission',remote+'/admission.json','--admission-sha256',m['files']['admission.json']['sha256'],'--arm','sdk','--accumulation-policy','2']
        need(proc['args']==command and proc['known_terminated'] is True,'Exact one cold driver command; known terminal')
        clean=proc['status']=='PASS_COMMAND' and proc['returncode']==0 and proc['descendants_after_leader_exit']==[] and all(not proc[k] for k in
            ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','termination','spawn_error','simulator_fatal'))
    if receipt['returncode']==0:
        need(clean and fatal is None and trace==dict(files=[],total_bytes=0),'Clean bounded simulator session')
        need(operation['status']=='PASS_CHO105_ORDINARY_READBACK_ONLY' and operation['runtime_sessions_requested']==1 and operation['accumulation_policy']==2,'Ordinary runtime transport success')
        elf=load(T/'elf_gate.py','ordinary_stored_elf_recheck','49df3b3eaf1e47b793bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21')
        memory=elf.recheck(T/'build',read(T/'preruntime-memory.json'),m['params'])
        need(memory==read(T/'postruntime-memory.json'),'Exact terminal all-image ELF recheck')
        numerical=read(H/'terminal-audit-v1/result.json');audit_proc=read(H/'terminal-audit-v1/capture/result.json')
        need(audit_proc['known_terminated'] is True and audit_proc['returncode'] in (0,2) and audit_proc['processes']==1 and audit_proc['failure'] is None and
            audit_proc['limit_seconds']==180 and audit_proc['wall_seconds']<=180 and audit_proc['cpu_seconds']<=180,'One bounded local numerical audit')
        need(raw(H/'terminal-audit-v1/capture/stderr.txt')==b'' and numerical==read(H/'terminal-audit-v1/capture/stdout.txt'),'Audit output and stdout agree')
        cmd=[sys.executable,'-B',str((H/'audit-v1/audit_terminal.py').resolve()),'--capture',str((T/'output').resolve()),'--fixture',str((T/'fixture').resolve()),
            '--admission',str((T/'admission.json').resolve()),'--admission-sha256',m['files']['admission.json']['sha256'],'--binding',str((H/'binding-v1/binding.json').resolve()),
            '--binding-sha256',m['binding_sha256'],'--accumulation-policy','2','--output',str((H/'terminal-audit-v1/result.json').resolve())]
        need(audit_proc['command']==cmd,'Exact frozen audit invocation')
        need(ident(raw(R/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'))['sha256']=='ba3bacba7da9ca563376d4fa24f4d67fb0782a1f9932c20e55198ba32f2734a4','Pinned bounded audit runner')
        accepted=numerical['status']=='PASS_LOCAL_CHO105_ORDINARY_COLD_ENDPOINT_PENDING_OUTER_CUSTODY' and numerical['online_and_independent_endpoint_pass'] is True
        if numerical['status'].startswith(('PASS_','AUDITED_')) or numerical['status']=='FAIL_INDEPENDENT_NUMERICAL_GATES':
            need(numerical['session_result']==ident(raw(T/'output/result.json')) and numerical['session_metadata']==ident(raw(T/'output/capture.json')) and
                numerical['raw_files_verified']==85 and numerical['every_raw_wire_joined'] is True and numerical['full_runtime_matrix_persistence_verified'] is True,'Audit bound to complete raw session')
    else:need(receipt['returncode']==2 and operation['status'].startswith('FAIL_'),'Explicit failed operation retained')
    result=dict(status='PASS_ACCEPTED_ORDINARY_COLD_SOLVE_WITH_CUSTODY' if accepted else 'PRESERVED_NONACCEPTED_ORDINARY_OUTCOME_WITH_CUSTODY',
        audited_utc=datetime.now(timezone.utc).isoformat(),job=m['job'],rows=105,abi=32,accumulation_policy=2,simulator_only=True,physical_WSE=False,
        compile_invocations=0,runtime_sessions=operation['runtime_sessions_requested'],clean_runtime_transport=clean,numerically_accepted=accepted,
        receipt=ident(receipt_raw),receipt_files=len(receipt['files']),ack=ident(raw(O/'acknowledgement-v1/result.json')),all_package_inputs_preserved=True,
        numerical=numerical,operation=operation,orchestration_wall_seconds=proc['wall_seconds'] if proc else None,orchestration_is_not_performance=True,
        original_ELF_recheck=memory,fatal_record=fatal,retained_trace_inventory=trace,final_VM_observation=closure,
        source_review_same_author=True,independent_mathematical_reference_check=True,new_external_independent_reviewer=False,
        complete_recurrence_replay=False,dynamic_ELF_address_replay=False,compiled_division_sqrt_accuracy_certified=False,
        replication_count=1,development_input_previously_exposed=True,publication_claim=False,no_generalized_speedup_claim=True,
        producer=ident(raw(__file__)))
    out.mkdir();save(out/'result.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('numerical','original_ELF_recheck')},indent=2))
if __name__=='__main__':main()
