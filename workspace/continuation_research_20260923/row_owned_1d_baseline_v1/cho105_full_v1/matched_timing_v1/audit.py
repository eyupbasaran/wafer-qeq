"""Accepted-pair saved timing join only; no SDK, solver, or remote actions."""
import argparse,hashlib,importlib.util,json,re,sys,types
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PARSER=BASE.parent/'strict_full_progress_source_v1/progress_log.py'
PARSER_SHA='e1ad0d70a8e11b2572f38a242f65084121a839f1ccfff6ef6bb7497833477d26'
MANIFESTS={5:'1f46c4313f36c60d36b6511b1263dc9adac4cb674f39b2c5bf644aefc61878bb',
 6:'efebf952523537f6e283cb9e55fdac2b38bbb628e3aea7cbc274c1e9cfbbd173'}
CONTRACTS={5:'5cefc4b02f7c5c9f8f69f486ccdf43e22d44c94671a36b38cc2c8e45ba76f962',
 6:'dd015fa630d07138e6ad9164b2fd590104e1d58bbf55feb83a8985d5fd50a6ea'}

def need(v,label):
    if not bool(v):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def closed(raw):
    def pairs(rows):
        out={}
        for k,v in rows:need(k not in out,'Duplicate JSON key');out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs)

class Reader:
    def __init__(self):self.files={}
    def read(self,path,expected=None,limit=16*1024**2):
        path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular input '+str(path))
        raw=path.read_bytes();got=identity(raw)
        if isinstance(expected,str):need(got['sha256']==expected,'Pinned SHA '+str(path))
        elif expected is not None:need(got==expected,'Pinned identity '+str(path))
        key=str(path.resolve());need(key not in self.files or self.files[key]==got,'Unchanged repeated read');self.files[key]=got
        return raw
    def finish(self):
        for name,pin in self.files.items():need(identity(Path(name).read_bytes())==pin,'All audited inputs remain unchanged')

def clock(words):
    need(words.dtype==np.dtype('u2') and words.shape==(5,7,6),'All35 timestamp arrays')
    flat=words.reshape(35,6);need(np.all(flat[:-1]==0),'Root-only clocks')
    start=sum(int(flat[-1,j])<<(16*j) for j in range(3));end=sum(int(flat[-1,j+3])<<(16*j) for j in range(3))
    need(0<=start<end<2**48,'Positive raw local interval without observed wrap')
    return dict(start=start,end=end,cycles=end-start,performance_claimed=False)

def accepted(result,abi):
    need(result['status']==f'PASS_NATIVE_CHO105_ABI{abi}_SOLVE','Independently accepted native endpoint required')
    for n,v in dict(native_execution_proven=True,all_results_acknowledged=True,full_solver_qualified=True,
        native_endpoint_accepted=True,original_packaged_files_preserved=True,hardware_execution=False,
        timing_benchmark_qualified=False).items():need(type(result.get(n)) is type(v) and result[n]==v,'Canonical qualification '+n)
    local=result['local_terminal_audit'];numeric=local['numerical']
    need(local['terminal_outcome']=='PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT'
        and numeric['online_and_independent_endpoint_pass'] is True
        and numeric['endpoint']['endpoint_joint_pass'] is True,'Online and independent endpoint gates')
    return numeric['terminal']

def status_join(cap,abi,ledger):
    s=cap['final_pilot_status'].reshape(35,24);r=s[-1]
    need(np.all(s==r),'All35 PE terminal counter consensus')
    for i,v in {0:1,1:0,2:101,6:1,7:0,13:1,14:1,21:0,22:1,23:abi}.items():need(int(r[i])==v,'Accepted raw terminal field '+str(i))
    K,C,H,S=map(int,r[[5,9,3,8]])
    need(H==K+C and int(r[4])==H and int(r[11])==K and int(r[12])==C and int(r[10])==C-1 and int(r[18])==S,'Raw full work ledger')
    need(int(r[15])==0 and 1<=K<=200 and 1<=C<=K,'Fixed nonzero CHO outcome')
    need(S==(11*K+9*C+5 if abi==5 else 5*K+12*C+5),'ABI-specific actual pilot SUM count')
    for n,v in dict(updates=K,checkpoints=C,H_products=H,pilot_SUMs=S,divisions=int(r[19]),square_roots=int(r[20])).items():need(ledger[n]==v,'Canonical numerical ledger '+n)
    need(np.all(cap['final_operator_lifecycle']==np.array([H,H,H,0],dtype='u4')),'Every H retired on every PE')
    need(np.all(cap['final_run_config']==np.array([H,0],dtype='u4')),'Terminal physical epoch/mode')
    target=np.tile(np.array([1,1,0,5,H,0,1,1,1,3,0,1,0,0,3,1],dtype='u4'),(35,1))
    target[:,10]=cap['final_csr_rowptr'].reshape(35,4)[:,3];target[-1,12:14]=1
    need(np.array_equal(cap['final_status'].reshape(35,16),target),'All35 final H status/census')
    return dict(updates=K,checkpoints=C,H_products=H,pilot_SUMs=S)

def source_join(rd):
    kernels={};manifests={}
    for abi in (5,6):
        d=BASE/f'source_tools/candidate-abi{abi}-v1';m=closed(rd.read(d/'manifest.json',MANIFESTS[abi]));manifests[abi]=m
        kernels[abi]=rd.read(d/'source/kernel.csl',m['sources']['kernel.csl']).decode()
    a,b=kernels[5],kernels[6]
    # The first pinned line names ABI5 versus ABI6; executable operator text is identical.
    need(a.partition('\n')[2].split('// RESIDENT-PCG-MATH-FRAGMENT-BEGIN')[0]==b.partition('\n')[2].split('// RESIDENT-PCG-MATH-FRAGMENT-BEGIN')[0],'Same H/gather/operator clocks')
    def fn(s,name):
        start=s.index('fn '+name+'(');end=s.index('\n}',start)+2;return s[start:end]
    for name in ('qfp_root','pilot_clock_at','pilot_finish','pilot_launch_h','pilot_h_done'):
        need(fn(a,name)==fn(b,name),'Same timing/instrumentation function '+name)
    for abi,s in kernels.items():
        need('pilot_clock_at(0);\n    qfp_root(1, '+str(abi)+');\n    pilot_reduce(100, 0.0);' in s,'Start boundary before startup collective')
        need('pilot_clock_at(3);\n        qfp_root(9, @as(u16, pilot_status[6]));\n        sys_mod.unblock_cmd_stream();' in s,'End boundary before final print/unblock')
    for name in set(manifests[5]['sources'])-{'kernel.csl'}:
        need(manifests[5]['sources'][name]==manifests[6]['sources'][name],'Unchanged matrix/layout/collective '+name)
    return dict(candidate_manifests=MANIFESTS,H_implementation_and_timer_boundaries_matched=True,instrumentation_overhead_measured=False)

def progress(rd,raw,abi,counts):
    text=rd.read(PARSER,PARSER_SHA).decode()
    if abi==6:
        need(text.count('value == 5')==1,'One startup ABI parser anchor');text=text.replace('value == 5','value == 6',1)
    ns={'__name__':'saved_timing_progress','__file__':str(PARSER)};exec(compile(text,str(PARSER),'exec'),ns)
    result=ns['parse_bytes'](raw)
    need(result['classification']=='TERMINAL_PRE_UNBLOCK_OBSERVED' and result['terminal_pre_unblock']['value']==1,'Complete accepted QFP trace')
    obs=result['observed_counts']
    need(obs==dict(H_launches=counts['H_products'],H_callbacks=counts['H_products'],Hp_callbacks=counts['updates'],
        Hq_callbacks=counts['checkpoints'],updates=counts['updates'],checkpoints=counts['checkpoints']),'QFP/raw ledger exact join')
    span=result['terminal_pre_unblock']['cycle']-result['startup']['cycle']
    h=sum(x['instrumented_cycle_span'] for x in result['H_stages']);need(0<=h<=span,'Disjoint H spans inside QFP span')
    return dict(status='PASS_COMPLETE_QFP_CONTROL_FLOW_JOIN',root_QFP_span_cycles=span,H_launch_to_callback_sum_cycles=h,
        remaining_QFP_span_cycles=span-h,Hp_spans=[x['instrumented_cycle_span'] for x in result['H_stages'] if x['logical_mode']==0],
        Hq_spans=[x['instrumented_cycle_span'] for x in result['H_stages'] if x['logical_mode']==1],
        same_clock_accounting_only=True,raw_TSC_interval_not_replaced=True)

def arm(rd,abi,sha):
    finalpath=BASE/f'abi{abi}-native-final-audit-v3/result.json';final=closed(rd.read(finalpath,sha));ledger=accepted(final,abi)
    control=BASE/f'runtime_control_abi{abi}_v3';attempt=control/'runtime-v1';retrieved=attempt/'retrieved'
    receiptsha=final['runtime_receipt_sha256'];rec=closed(rd.read(retrieved/'retrieval-manifest.json',receiptsha))
    result=closed(rd.read(attempt/'result.json'));ack=closed(rd.read(control/'acknowledgement-v1/result.json'))
    job=f'qeq-cho105-abi{abi}-full-runtime-v3-20260923'
    need(rec['job']==job and rec['returncode']==0 and result['receipt_sha256']==receiptsha
        and result['status']=='PASS_COMPLETE_RETRIEVAL' and result['returncode']==0
        and result['ssh_known_terminated'] is True
        and result['detached_launch_receipt_join_verified'] is True,'Closed matched runtime receipt')
    for n,v in dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=job,receipt_sha256=receiptsha,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,
        acknowledged_operation_status=f'PASS_CHO105_ABI{abi}_FULL_TERMINAL_READBACK_ONLY',
        acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,shutdown_timer_cancelled=True,
        final_shutdown_requested=False,exact_received_transition_only=True,final_deadline_uptime=None).items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Exact successful ACK '+n)
    def returned(name):return rd.read(retrieved/name,rec['files'][name])
    op=closed(returned('operation.json'));need(op['runtime_sessions_requested']==1 and op['compile_invocations']==0
        and op['status']==ack['acknowledged_operation_status'] and op['known_terminated'] is True and op['runtime_returncode']==0,'Single successful native runtime')
    runtime=closed(returned('logs/runtime.status.json'))
    need(runtime['status']=='PASS_COMMAND' and runtime['known_terminated'] is True and runtime['returncode']==0
        and runtime['termination'] is None,'Clean bounded runtime')
    for n in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):
        need(not runtime[n],'No runtime custody failure '+n)
    rawc=rd.read(BASE/f'runtime_tools/abi{abi}/contract.py',CONTRACTS[abi]);c=types.ModuleType('clock_contract');exec(rawc,c.__dict__)
    drv=closed(returned('output/result.json'));meta=closed(returned('output/capture.json'))
    need(drv['provenance']['candidate_manifest_sha256']==MANIFESTS[abi]
        and drv['provenance']['compile_receipt_sha256']==final['compile_receipt_sha256'],'Exact frozen candidate and admitted compiler')
    capraw=returned('output/capture.npz');need(identity(capraw)=={k:drv['capture'][k] for k in ('bytes','sha256')},'Capture identity')
    cap=c.arrays(capraw,c.SPEC);need(meta['result']==drv and meta['read_plan']==c.PLAN,'Raw metadata/result/read plan')
    need(len(meta['records'])==len(c.PLAN)==27,'Closed27 records')
    for row,record in zip(c.PLAN,meta['records']):
        need(all(record[k]==v for k,v in row.items()) and record['complete'] is True,'Exact completed read metadata')
        name='raw/'+row['key']+'.npz';need(record['path']==name,'Canonical raw filename')
        raw=returned('output/'+name);need(identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Raw metadata SHA')
        a=c.arrays(raw,('wire_u32','values'));dec=c.decode(a['wire_u32'],row)
        need(np.array_equal(dec,a['values']) and np.array_equal(dec,cap[row['key']]) and dec.dtype==a['values'].dtype==cap[row['key']].dtype,'Raw low16/value/capture closure')
    counts=status_join(cap,abi,ledger);whole=clock(cap['final_pilot_time']);last=clock(cap['final_time_words'])
    need(whole==ledger['whole_solve_clock'] and last==ledger['final_H_clock'],'Independent raw clocks equal endpoint audit')
    need(whole['start']<=last['start']<last['end']<=whole['end'],'Last H contained in resident interval')
    optional=dict(status='UNAVAILABLE',reason='No retained sim.log')
    if 'sim.log' in rec['files']:
        raw=returned('sim.log')
        try:optional=progress(rd,raw,abi,counts)
        except ValueError as exc:optional=dict(status='UNQUALIFIED_LOG_DECOMPOSITION',reason=str(exc))
    return dict(abi=abi,canonical_audit=identity(rd.read(finalpath,sha)),runtime_receipt_sha256=receiptsha,
        compile_receipt_sha256=final['compile_receipt_sha256'],input_bits_sha256=drv['input_bits_sha256'],
        candidate_manifest_sha256=drv['provenance']['candidate_manifest_sha256'],
        accepted_endpoint=final['local_terminal_audit']['numerical']['endpoint'],counts=counts,
        startup_collective_inclusive_root_cycles=whole['cycles'],final_Hq_ready_to_done_root_cycles=last['cycles'],
        QFP=optional)

def compare(a,b):
    need(a['abi']==5 and b['abi']==6 and a['input_bits_sha256']==b['input_bits_sha256'],'Matched cold input and arm identities')
    x,y=a['startup_collective_inclusive_root_cycles'],b['startup_collective_inclusive_root_cycles']
    need(type(x) is int and type(y) is int and x>0 and y>0,'Positive descriptive cycles')
    return dict(ABI5_over_ABI6_cycle_ratio=x/y,ABI6_cycle_reduction_fraction=(x-y)/x,
        paired_runs=1,statistical_speedup_established=False,hardware_performance_claimed=False,
        end_to_end_startup_included=False,instrumentation_included=True,instrumentation_overhead_measured=False,
        timing_benchmark_qualified=False,interpretation='One accepted-pair descriptive simulator resident cycle comparison only')

def main():
    p=argparse.ArgumentParser();p.add_argument('--abi5-final-sha256',required=True);p.add_argument('--abi6-final-sha256',required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    need(not args.output.exists(),'Fresh output');need(all(re.fullmatch('[0-9a-f]{64}',x) for x in (args.abi5_final_sha256,args.abi6_final_sha256)),'Explicit canonical final audit hashes')
    rd=Reader();source=source_join(rd);a=arm(rd,5,args.abi5_final_sha256);b=arm(rd,6,args.abi6_final_sha256)
    out=dict(status='PASS_SAVED_ACCEPTED_PAIR_DESCRIPTIVE_TIMING',source=source,arms=[a,b],comparison=compare(a,b),
        input_files=rd.files,new_scientific_runs=0,network_connections=0,frozen_finalizers_modified=False)
    rd.finish()
    with args.output.open('x') as f:json.dump(out,f,indent=2,allow_nan=False)
    print(json.dumps(out['comparison'],indent=2))
if __name__=='__main__':main()
