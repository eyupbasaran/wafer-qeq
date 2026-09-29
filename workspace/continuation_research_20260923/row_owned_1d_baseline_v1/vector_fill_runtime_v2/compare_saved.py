"""Matched saved-word comparison after both independent native final audits.

No SDK, new products, source changes, transport, or qualification promotion.
"""
import argparse,hashlib,json,re,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROW=HERE.parent
import contract as c
import check_session
import timestamps
BASE_AUDIT=ROW/'naive-hp-subphase-final-audit-v3/result.json'
BASE_AUDIT_SHA='9afe1fad7e78c5c223439ed41ee606981631ff994187f1a91c8419281ab1c3d1'
BASE_CANDIDATE='f8b1676b7cdabbecae0936ae4f26786a7f35a429f7df3cc4c7518197182caa76'
NEW_CANDIDATE='c5111de19694d375f8fe5c079a6e7875f0bdbac0e29ed627f7fb82a9066e81fd'
HELPERS={'contract.py':'dfbc4b21e9086882625201fcffac6c591816fb765f710c3fde929c9fdfc1a851',
 'check_session.py':'2125c6fe3120bc4a9664bb421e054b553b7b95755f9bb430847f67b0b30d832c',
 'timestamps.py':'2d1de83d6a1a795fe71435a7a71c1dd28ab8b75e77ff6f7c2f20a914c829ff38'}
PREFIX_SHA='4e15f3c4fb23a16799ed37b740aaf94943a51773231217935340cf48e6d11a2e'
def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return c.closed_json(c.read(path,8*1024**2))
def pin(path,sha):
    need(isinstance(sha,str) and re.fullmatch('[0-9a-f]{64}',sha),'Explicit actual artifact SHA')
    raw=c.read(path,8*1024**2);need(identity(raw)['sha256']==sha,'Actual artifact '+str(path));return raw
def compare_arrays(before,after):
    need(np.array_equal(before['final_input_bits'],after['final_input_bits']),'Identical complete q55 words')
    need(np.array_equal(before['final_output_bits'],after['final_output_bits']),'All3000 outputs bitwise equal between native runs')
    a=timestamps.intervals(before['final_profile_words']);b=timestamps.intervals(after['final_profile_words'])
    x=a['local_total'];y=b['local_total'];need(np.all(x>0) and np.all(y>0),'Positive whole local intervals')
    change=1-y.astype('f8')/x.astype('f8');root=(24,39)
    # The comparison location is chosen by the preserved baseline, never by the candidate gain.
    slow=tuple(int(v) for v in np.unravel_index(int(np.argmax(x)),x.shape))
    def metric(old,new):
        old=int(old);new=int(new);need(old>0 and new>0,'Positive matched interval')
        return dict(baseline_cycles=old,candidate_cycles=new,reduction_fraction=1-new/old,speedup=old/new,
                    meets_prespecified_20_percent_reduction=(old-new)*5>=old)
    def root_ticks(cap):
        w=cap['final_time_words'];need(w.shape==(25,40,6) and w.dtype==np.dtype('u2'),'Root timing ABI')
        r=w[root];other=w.copy();other[root]=0;need(np.all(other==0),'Only root READY-DONE clocks')
        t0=sum(int(r[j])<<(16*j) for j in range(3));t1=sum(int(r[j+3])<<(16*j) for j in range(3))
        need(t1>t0,'No reversed/wrapped root interval');return t1-t0
    phases={name:dict(baseline_root_cycles=int(a['local_durations'][root+(i,)]),
        candidate_root_cycles=int(b['local_durations'][root+(i,)]),
        baseline_median_cycles=float(np.median(a['local_durations'][:,:,i])),
        candidate_median_cycles=float(np.median(b['local_durations'][:,:,i]))) for i,name in enumerate(timestamps.NAMES)}
    return dict(all_3000_input_words_equal=True,all_3000_output_words_bitwise_equal=True,
        full_same_PE_interval='profile[0] immediately before input/matrix validation through profile[7] at completed DONE callback entry',
        root_full_local=metric(x[root],y[root]),
        baseline_slowest_local_PE=dict(row=slow[0],column=slow[1],**metric(x[slow],y[slow])),
        maximum_local_duration_comparison=metric(x.max(),y.max()),
        all_1000_matched_full_local_reduction_fraction=dict(min=float(change.min()),median=float(np.median(change)),max=float(change.max())),
        root_READY_to_DONE=metric(root_ticks(before),root_ticks(after)),
        root_READY_to_DONE_scope='Before READY broadcast through before DONE broadcast; excludes initial validation/PRECHECK',
        phase_descriptions=phases,whole_operation_decision_threshold=.20,
        cross_PE_absolute_alignment_assumed=False,phase_maxima_summed=False,
        maximum_local_duration_is_global_makespan=False,phase_only_speedup_is_whole_operation=False)
def evidence(audit_path,audit_sha,control,candidate,status,job):
    audit=json.loads(pin(audit_path,audit_sha));need(audit['status']==status,'Successful independent arithmetic/profile audit')
    for k,v in dict(native_execution_proven=True,all_results_acknowledged=True,hardware_execution=False,
        accepted_solver_endpoint=False,complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,
        instrumentation_overhead_measured=False).items():need(type(audit.get(k)) is type(v) and audit[k]==v,'Audit scope '+k)
    need(audit['arithmetic']['all_3000_words_bitwise_equal'] is True,'Independent native arithmetic equality')
    need(audit['compile_admission']['driver_proof']['candidate_manifest_sha256']==candidate,'Exact compiled source arm')
    attempt=control/'runtime-v1';retrieved=attempt/'retrieved';receipt_sha=audit['runtime_receipt_sha256']
    receipt=json.loads(pin(retrieved/'retrieval-manifest.json',receipt_sha))
    delivered=read(attempt/'result.json');ack=read(control/'acknowledgement-v1/result.json')
    need(receipt['job']==job and receipt['returncode']==0 and delivered['status']=='PASS_COMPLETE_RETRIEVAL'
        and delivered['receipt_sha256']==receipt_sha and delivered['detached_launch_receipt_join_verified'] is True,'Closed successful detached delivery')
    for k,v in dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=job,receipt_sha256=receipt_sha,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,
        acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1).items():
        need(type(ack.get(k)) is type(v) and ack[k]==v,'Closed ACK '+k)
    need(ack['live_compiler_linker_container_simulator']==[],'No unresolved compute')
    for n,w in receipt['files'].items():
        if n.startswith('output/'):
            need(identity(c.read(retrieved/n,2*1024**2))==w,'All raw output files authenticated '+n)
    result=read(retrieved/'output/result.json')
    need(result['provenance']['candidate_manifest_sha256']==candidate and result['provenance']['compile_receipt_sha256']==audit['compile_receipt_sha256'],'Driver source/compile receipt join')
    q=c.load_q(ROW.parent/'parallel_checkpoint_screen_v1/numerics/fixture-v1/native-inputs.npz')
    prefix=c.load_prefixes(ROW/'runtime_tools/fixture-v1/matrix-prefixes.npz',PREFIX_SHA)
    protocol,cap=check_session.check_session(retrieved/'output',{k:result['capture'][k] for k in ('bytes','sha256')},q,prefix)
    need(protocol==audit['raw_session'],'Independent raw-session replay equals qualified evidence')
    local=timestamps.intervals(cap['final_profile_words'])
    need(local['phases']==audit['profile']['phases'],'Raw-clock replay equals qualified profile')
    return cap,dict(audit=dict(path=str(audit_path),sha256=audit_sha),runtime_receipt_sha256=receipt_sha,
        candidate_manifest_sha256=candidate,capture=result['capture'],numerical_screen_pass=audit['numerical_screen_pass'],
        accepted_solver_endpoint=False)
def compare(candidate_audit_sha,output):
    output=Path(output);need(not output.exists(),'Exclusive matched result output')
    for n,sha in HELPERS.items():pin(HERE/n,sha)
    old,oldproof=evidence(BASE_AUDIT,BASE_AUDIT_SHA,ROW/'naive_hp_subphase_runtime_control_v3',BASE_CANDIDATE,
        'PASS_NATIVE_NAIVE_HP_PROFILE_DIAGNOSTIC','qeq-naive-hp-subphase-runtime-v3-20260923')
    new,newproof=evidence(ROW/'vector-fill-profile-final-audit-v2/result.json',candidate_audit_sha,ROW/'vector_fill_runtime_control_v2',NEW_CANDIDATE,
        'PASS_NATIVE_VECTOR_FILL_PROFILE_DIAGNOSTIC','qeq-vector-fill-profile-runtime-v2-20260923')
    result=dict(status='PASS_MATCHED_NATIVE_VECTOR_FILL_PROFILE_COMPARISON',baseline=oldproof,candidate=newproof,
        **compare_arrays(old,new),performance_scope='One instrumented SDK-simulator one-H pair; no variance estimate',
        accepted_solver_endpoint=False,full_solver_speedup_proven=False,hardware_execution=False,
        general_performance_claim=False,new_scientific_products=0,new_runtime_sessions=0)
    with output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return result
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--candidate-audit-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();compare(args.candidate_audit_sha256,args.output)
