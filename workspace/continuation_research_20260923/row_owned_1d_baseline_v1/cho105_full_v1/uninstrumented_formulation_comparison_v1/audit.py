"""Prospective three-arm saved native comparison. Never starts SDK or a solver."""
import argparse,hashlib,io,json,re,types
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;BASE=HERE.parent
PLAN_SHA='a33b7df99bcbf8040cb6ea505bf2267e7aab382e5d4964b296f26d04515159ea'
MATRIX_SHA='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'
ARMS={
 'uncentered':dict(directory='paired_auxiliary_source_v1',candidate='candidate-v2',runtime='runtime_v3',control='runtime_control_v3',final='native-final-audit-v3',abi=8,
    candidate_sha='193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946',
    contract_sha='f85b793503a0a10d88dc77d48daa98627708be4fb35df49950d012b6475398c9',session_sha='b0eecc9bf2f7f6c578c0513517d7c30b43d0faeae93d3ac3c6cd13de404cdf7c',
    job='qeq-cho105-paired-auxiliary-runtime-v3-20260923',namespace='/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-runtime-v3',
    runtime_status='PASS_CHO105_PAIRED_AUXILIARY_TERMINAL_READBACK_ONLY',compile_job='qeq-cho105-paired-auxiliary-compile-v1-20260923',
    compile_status='PASS_COMPILED_CHO105_PAIRED_AUXILIARY',accepted='PASS_NATIVE_CHO105_ABI8_PAIRED_AUXILIARY_SOLVE'),
 'centered':dict(directory='centered_auxiliary_source_v1',candidate='candidate-v1',runtime='runtime_v1',control='runtime_control_v1',final='native-final-audit-v1',abi=8,
    candidate_sha='8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb',
    contract_sha='2a0c51d36a0ab7e03b9d234571c3adede258874092036a8a6c1a96e8679938a7',session_sha='b0eecc9bf2f7f6c578c0513517d7c30b43d0faeae93d3ac3c6cd13de404cdf7c',
    job='qeq-cho105-centered-auxiliary-runtime-v1-20260923',namespace='/home/ubuntu/qeq-cho105-centered-auxiliary-20260923-runtime-v1',
    runtime_status='PASS_CHO105_CENTERED_AUXILIARY_TERMINAL_READBACK_ONLY',compile_job='qeq-cho105-centered-auxiliary-compile-v1-20260923',
    compile_status='PASS_COMPILED_CHO105_CENTERED_AUXILIARY',accepted='PASS_NATIVE_CHO105_ABI8_CENTERED_AUXILIARY_SOLVE'),
 'projected':dict(directory='abi6_uninstrumented_source_v1',candidate='candidate-v1',runtime='runtime_v1',control='runtime_control_v1',final='native-final-audit-v1',abi=6,
    candidate_sha='ba325c014398fae2f67e1a1b45cb9c0a8274136730d66dbfdff1059b7b3037b8',
    contract_sha='b19f71dc0edd9cfe33aa41bd365530e3101775594e302ea080c919466ed709e0',session_sha='bd74cf9272997ef7411dc231f85c99545fc19144bb002ac4e115e0e534d3f717',
    job='qeq-cho105-abi6-uninstrumented-runtime-v1-20260923',namespace='/home/ubuntu/qeq-cho105-abi6-uninstrumented-20260923-runtime-v1',
    runtime_status='PASS_CHO105_ABI6_UNINSTRUMENTED_TERMINAL_READBACK_ONLY',compile_job='qeq-cho105-abi6-uninstrumented-compile-v1-20260923',
    compile_status='PASS_COMPILED_CHO105_ABI6_UNINSTRUMENTED_SOLVER',accepted='PASS_NATIVE_CHO105_ABI6_UNINSTRUMENTED_SOLVE')}

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def closed(raw):
    def pairs(rows):
        out={}
        for k,v in rows:need(k not in out,'Duplicate JSON key');out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs)
def fields(got,want,label):
    for n,v in want.items():need(type(got.get(n)) is type(v) and got[n]==v,label+' '+n)

class Reader:
    def __init__(self):self.files={}
    def read(self,path,want=None):
        path=Path(path);need(not path.is_symlink(),'No evidence symlink');path=path.resolve()
        need(path.is_file() and path.stat().st_size<=16*1024**2,'Bounded regular evidence '+str(path))
        raw=path.read_bytes();actual=identity(raw)
        if isinstance(want,str):need(actual['sha256']==want,'Exact SHA '+str(path))
        elif want is not None:need(actual==want,'Exact identity '+str(path))
        key=str(path);need(key not in self.files or self.files[key]==actual,'Stable repeated read');self.files[key]=actual
        need(len(self.files)<=4096 and sum(v['bytes'] for v in self.files.values())<=512*1024**2,'Bounded total evidence');return raw
    def json(self,path,want=None):return closed(self.read(path,want))
    def finish(self):
        for path,want in list(self.files.items()):self.read(path,want)

def clock(a):
    need(a.dtype==np.dtype('u2') and a.shape==(5,7,6),'All35 MEMCPY16 timestamps')
    x=a.reshape(35,6);need(np.all(x[:-1]==0),'Only root(6,4) clocks nonzero')
    start=sum(int(x[-1,j])<<(16*j) for j in range(3));end=sum(int(x[-1,j+3])<<(16*j) for j in range(3))
    need(0<=start<end<2**48,'Positive nonwrapped root interval');return dict(start=start,end=end,cycles=end-start,performance_claimed=False)

def source_join(rd):
    rd.read(HERE/'PLAN.md',PLAN_SHA);kernels={};manifests={}
    for name,spec in ARMS.items():
        folder=BASE/spec['directory']/spec['candidate'];m=rd.json(folder/'manifest.json',spec['candidate_sha']);manifests[name]=m
        need(m['abi_version']==spec['abi'] and len(m['sources'])==39,'Exact candidate ABI/source inventory')
        for file,pin in m['sources'].items():rd.read(folder/'source'/file,pin)
        text=rd.read(folder/'source/kernel.csl',m['sources']['kernel.csl']).decode();kernels[name]=text
        need('<simprint>' not in text and re.search(r'\bqfp_root\s*\(',text) is None,'All comparison arms uninstrumented')
        need(text.count('timestamp.enable_tsc();')==1,'One cold TSC enable, no per-H reset')
        if spec['abi']==8:
            need('timestamp.enable_tsc(); aux_clock_at(0);\n    aux_reduce(100, 0.0, 0.0);' in text,'Paid startup boundary ABI8')
            need('aux_clock_at(3); sys_mod.unblock_cmd_stream();' in text,'Terminal consensus before unblock ABI8')
            need('aux_status[21] += 1;' in function(text,'aux_terminal_done'),'Terminal consensus completion before endclock')
        else:
            need('pilot_clock_at(0);\n    pilot_reduce(100, 0.0);' in text,'Paid startup boundary ABI6')
            need('pilot_clock_at(3);\n        sys_mod.unblock_cmd_stream();' in text,'Terminal consensus before unblock ABI6')
        need(identity(rd.read(folder/'matrix-arrays.npz'))['sha256']==MATRIX_SHA,'Same original represented matrix words')
    left=kernels['uncentered'];right=kernels['centered']
    need(left.split('// Cold paired auxiliary')[0]==right.split('// Cold paired auxiliary')[0],'Paired operator/gather/clock source identical')
    for fn in ('aux_clock_at','aux_finish','aux_terminal_done','start'):
        need(function(left,fn)==function(right,fn),'Identical paired timing/lifecycle '+fn)
    need('aux_centered_chi[j] = aux_g[j];' in right and 'aux_neg(aux_centered_chi[j])' in right,'Centered cache paid after phase0 inside resident interval')
    for file in manifests['uncentered']['sources']:
        if file!='kernel.csl':need(manifests['uncentered']['sources'][file]==manifests['centered']['sources'][file],'Paired unchanged source '+file)
        if file.startswith(('matrix/','third_party/')):
            need(manifests['uncentered']['sources'][file]==manifests['projected']['sources'][file],'Same matrix/collective source '+file)
    return dict(candidate_manifests={n:s['candidate_sha'] for n,s in ARMS.items()},
        all_QFP_prints_absent=True,paired_H_implementation_identical=True,paired_clock_boundaries_identical=True,
        primary_interval='Root(6,4) startup-collective-inclusive resident TSC through terminal consensus before unblock',
        local_cold_initialization_included=False,SDK_and_host_transfers_included=False,unblock_tail_included=False,
        projected_operator_lane_width=1,paired_operator_lane_width_max=2)

def function(text,name):
    start=text.index('fn '+name+'(');end=text.index('\n}',start)+2;return text[start:end]

def complete_receipt(rd,folder,sha,job):
    need(not any(p.is_symlink() for p in folder.rglob('*')),'No returned evidence symlinks')
    r=rd.json(folder/'retrieval-manifest.json',sha);need(r['job']==job and r['returncode']==0,'Exact successful terminal receipt')
    need(len(r['files'])<=1024,'Bounded closed receipt inventory')
    for name,pin in r['files'].items():
        path=(folder/name).resolve();need(not Path(name).is_absolute() and path.is_relative_to(folder.resolve()),'Contained receipt path')
        rd.read(path,pin)
    return r

def ack_join(ack,sha,job,status,sessions):
    fields(ack,dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=sha,job=job,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,acknowledged_operation_status=status,
        acknowledged_operation_returncode=0,acknowledged_runtime_sessions=sessions,all_jobs_received=True,
        exact_received_transition_only=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None),'ACK')

def clean_command(r):
    fields(r,dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None),'Clean bounded command')
    for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):
        need(not r[k],'No runtime closure error '+k)

def compile_join(rd,spec,final):
    folder=BASE/spec['directory']/'compile_control_v1/attempt-v1/retrieved';sha=final['compile_receipt_sha256']
    r=complete_receipt(rd,folder,sha,spec['compile_job']);op=rd.json(folder/'operation.json',r['files']['operation.json'])
    fields(op,dict(status=spec['compile_status'],compile_invocations=1,runtime_sessions_requested=0,
        candidate_manifest_sha256=spec['candidate_sha'],stored_compute_images=35,resident_static_fit_proven=True,
        input_arrays_sha256=MATRIX_SHA,matrix_initializer_status='PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS'),'Compile evidence')
    need(op['static_memory_end']<=48128 and op['static_reserve_bytes']==1024,'Full resident static memory reserve')
    ack_join(rd.json(folder.parents[1]/'acknowledgement-v1/result.json'),sha,spec['compile_job'],spec['compile_status'],0)
    memory=rd.json(folder/'memory.json');initialized=rd.json(folder/'initialized-memory.json')
    fields(memory,dict(status='PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO',stored_compute_images=35,max_low_memory_end=op['static_memory_end']),'Memory proof')
    need(memory['expected_params']==dict(nrows='105',ncols='105',pcols='7',prows='5',max_row_group_nnz='196'),'Complete exact geometry echoes')
    fields(initialized,dict(status='PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS',compute_images=35,
        logical_elements_checked=13860,matrix_bytes_checked=41720),'Complete CSR initializer proof')
    need(sorted(v['owner'] for v in initialized['images'])==list(range(35)),'Every compiled CSR owner proven')
    for image in initialized['images']:rd.read(folder/'build'/image['file'],{k:image[k] for k in ('bytes','sha256')})
    admission=final['compile_admission'];need(admission['candidate_manifest_sha256']==spec['candidate_sha'] and admission['receipt_sha256']==sha,'Canonical compile admission join')
    return dict(receipt_sha256=sha,static_memory_end=op['static_memory_end'],all35_CSR_initializer_images_bound=True,files=r['files'])

def module(rd,path,sha,name,injections=None):
    raw=rd.read(path,sha);text=raw.decode();m=types.ModuleType(name);m.__file__=str(path)
    if injections:
        for statement,key,value in injections:
            need(text.count(statement)==1,'One safe helper injection');text=text.replace(statement,'# pinned read-only dependency injected');m.__dict__[key]=value
    exec(compile(text,str(path),'exec'),m.__dict__);return m

def raw_join(rd,spec,ret,receipt,final):
    runtime=BASE/spec['directory']/spec['runtime'];c=module(rd,runtime/'contract.py',spec['contract_sha'],'comparison_contract')
    checker=module(rd,runtime/'check_session.py',spec['session_sha'],'comparison_session',[('import contract as c','c',c)])
    driver=rd.json(ret/'output/result.json');provenance=driver['provenance']
    need(provenance['candidate_manifest_sha256']==spec['candidate_sha'] and provenance['compile_receipt_sha256']==final['compile_receipt_sha256'],'Driver candidate/build provenance')
    fixture,meta=c.load_fixture(runtime/'fixture-v1',provenance['fixture_manifest_sha256'])
    rd.read(runtime/'fixture-v1/manifest.json',provenance['fixture_manifest_sha256']);rd.read(runtime/'fixture-v1/driver-inputs.npz',meta['archive'])
    need(provenance['fixture_archive']==meta['archive'],'Fixture archive/provenance join')
    expected={k:driver['capture'][k] for k in ('bytes','sha256')}
    raw=rd.read(ret/'output/capture.npz',expected);need(expected==receipt['files']['output/capture.npz'],'Canonical receipt/capture equality')
    proof,terminal=checker.check_session(ret/'output',expected,fixture,provenance)
    need(proof['complete_runtime_matrix_persistence_verified'] is True and proof['matrix_h2d_operations']==0,'Full immutable matrix readback proof')
    cap=c.arrays(raw,c.SPEC);canonical=final['local_terminal_audit']['session']
    need(canonical['capture']==expected and canonical['raw_wire_records']==len(c.PLAN) and canonical['complete_runtime_matrix_persistence_verified'] is True,'Canonical raw-session join')
    return cap,fixture,driver,proof

def paired_work(cap,ledger):
    allstatus=cap['final_aux_status'].reshape(35,32);s=list(map(int,allstatus[-1]));need(np.all(allstatus==allstatus[-1]),'All-owner auxiliary counter consensus')
    H,S,U,C,R,W,A,G,FR,I=s[3],s[8],s[5]+s[6],s[9],s[10],s[12],s[13],s[16],s[17],s[18]
    need(s[0]==1 and s[1]==0 and s[2]==101 and s[11]==1 and s[7]==0 and s[21]==s[22]==1 and s[31]==8,'Accepted raw auxiliary terminal')
    need(C==R+1 and FR==R and H==W+A and A==FR+C and W<=U<=2*W and s[14]==U,'Actual auxiliary H/refinement grammar')
    need(S==4+2*G+2*W+FR+8*C,'Actual native scalar phase grammar')
    need(np.all(cap['final_operator_lifecycle']==np.array([H,H,H,0],dtype='u4')),'All actual H retirements')
    phase=cap['final_aux_phase_counts'].reshape(35,48);expected=np.zeros(48,dtype='u4')
    expected[[0,1,2]]=1;expected[[10,11]]=G;expected[[20,21]]=W;expected[30:38]=C;expected[40]=FR
    need(np.all(phase==expected) and int(expected.sum())+1==S,'All owner native phase multiplicities')
    want=dict(H_traversals=H,solver_guarded_SUM_calls=S,ordinary_useful_products=U,ordinary_traversals=W,
        accurate_traversals=A,accurate_useful_products=s[15],useful_H_products=U+s[15],PCG_invocations=I,
        H_guard_ADD_calls=2*H,H_guard_MAX_calls=H,terminal_MAX_calls=1,all_collective_invocations=S+3*H+1)
    for n,v in want.items():need(ledger[n]==v,'Raw/canonical auxiliary count '+n)
    # Each active RHS contributes two initial dots, two dots per update and one
    # fresh-rho dot per accurate residual H. Reconstruction has two SUM values;
    # each charge check then seven scalar SUMs. Startup has no mathematical value.
    useful_sum=3+2*I+2*U+(s[15]-C)+9*C
    return dict(useful_H_products=U+s[15],physical_H_traversals=H,ordinary_useful_H=U,accurate_useful_H=s[15],
        updates_by_RHS={'s':s[5],'t':s[6]},checks=C,refinement_rounds=R,
        executed_mathematical_SUM_values=useful_sum,mathematical_SUM_phases=S-1,solver_guarded_ADD_calls=S,
        solver_validation_only_ADD_calls=1,unused_initial_restart_residual_norm_SUMs=0,
        startup_ADD_calls=1,H_guard_ADD_calls=2*H,H_guard_MAX_calls=H,terminal_MAX_calls=1,
        all_collective_calls=S+3*H+1,solver_ADD_payload_lanes_per_call=4,solver_ADD_total_transmitted_lanes=4*S,
        centering_extra_collective_calls=0,counts_are_actual_terminal_census=True)

def projected_work(cap,ledger):
    a=cap['final_pilot_status'].reshape(35,24);s=list(map(int,a[-1]));need(np.all(a==a[-1]),'All-owner projected counter consensus')
    fields(dict(reason=s[6],error=s[7],abi=s[23],active=s[1],starts=s[0],phase=s[2]),dict(reason=1,error=0,abi=6,active=0,starts=1,phase=101),'Accepted raw projected terminal')
    K,C,H,S=s[5],s[9],s[3],s[8]
    need(1<=K<=200 and 1<=C<=K and H==K+C and s[4]==H and s[10]==C-1 and s[11]==K and s[12]==C and s[18]==S,'Actual projected work grammar')
    need(S==5*K+12*C+5 and np.all(cap['final_operator_lifecycle']==np.array([H,H,H,0],dtype='u4')),'Native projected scalar/H grammar')
    for n,v in dict(updates=K,checkpoints=C,H_products=H,pilot_SUMs=S).items():need(ledger[n]==v,'Raw/canonical projected count '+n)
    # Phase100 startup, phase30 before each Hp, and phases31/28 at each
    # checkpoint carry only a zero mathematical lane plus validation lanes.
    validation=1+K+2*C;mathematical=S-validation
    return dict(useful_H_products=H,physical_H_traversals=H,ordinary_useful_H=K,accurate_useful_H=C,
        updates=K,checks=C,restarts=C-1,executed_mathematical_SUM_values=mathematical,mathematical_SUM_phases=mathematical,
        solver_validation_only_ADD_calls=validation,unused_initial_restart_residual_norm_SUMs=C,
        solver_guarded_ADD_calls=S,startup_ADD_calls=1,H_guard_ADD_calls=2*H,H_guard_MAX_calls=H,terminal_MAX_calls=1,
        all_collective_calls=S+3*H+1,solver_ADD_payload_lanes_per_call=3,solver_ADD_total_transmitted_lanes=3*S,
        counts_are_actual_terminal_census=True)

def arm(rd,name,final_sha):
    spec=ARMS[name];base=BASE/spec['directory'];final=rd.json(base/spec['final']/'result.json',final_sha)
    need(not final.get('error') and not final.get('failure_stage'),'Canonical outcome has complete evidence closure')
    fields(final,dict(native_execution_proven=True,all_results_acknowledged=True,hardware_execution=False,
        original_packaged_files_preserved=True,complete_runtime_matrix_persistence_verified=True,
        progress_instrumented=False,timing_benchmark_qualified=False,final_shutdown_requested=False),'Canonical scope/custody')
    local=final['local_terminal_audit'];numeric=local['numerical'];accepted=final.get('native_endpoint_accepted') is True
    need(final['full_solver_qualified'] is accepted,'Canonical endpoint flags agree')
    if accepted:
        need(final['status']==spec['accepted'] and numeric['online_and_independent_endpoint_pass'] is True
            and numeric['endpoint']['endpoint_joint_pass'] is True,'Accepted original-problem endpoint')
        threshold_names=('online_eta','offline_eta','charge_error','neutrality') if spec['abi']==8 else ('online_residual','offline_residual','charge_max_abs','scaled_neutrality')
        need(numeric['thresholds']==dict(zip(threshold_names,(5e-7,1e-6,1e-6,2**-24))),'Unchanged independent numerical gates')
        endpoint=numeric['endpoint']
        need(0<=endpoint['true_projected_relative_residual']<=1e-6 and 0<=endpoint['charge_max_abs_error']<=1e-6
            and 0<=endpoint['scaled_neutrality']<=2**-24,'Actual independent endpoint metrics pass')
    else:need(local['terminal_outcome']!='PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT','Retained scientific nonacceptance')
    compileproof=compile_join(rd,spec,final)
    control=base/spec['control'];attempt=control/'runtime-v1';ret=attempt/'retrieved';sha=final['runtime_receipt_sha256']
    receipt=complete_receipt(rd,ret,sha,spec['job']);retrieval=rd.json(attempt/'result.json')
    fields(retrieval,dict(status='PASS_COMPLETE_RETRIEVAL',returncode=0,ssh_known_terminated=True,receipt_sha256=sha,
        detached_launch_receipt_join_verified=True),'Closed runtime retrieval')
    ack_join(rd.json(control/'acknowledgement-v1/result.json'),sha,spec['job'],spec['runtime_status'],1)
    prepared=rd.json(control/'preparation.json');need(prepared['compile_receipt_sha256']==final['compile_receipt_sha256'],'Prepared actual compiler')
    for n,w in prepared['outputs'].items():rd.read(control/n,w)
    for row in prepared['local_qualification'].values():rd.read(row['path'],row['identity'])
    localintent=rd.json(attempt/'intent.json');intended=localintent['manifest']
    retained=rd.json(ret/'.transport/launch-intent.json')
    need(intended['remote_namespace']==spec['namespace'] and retained['namespace']==spec['namespace']
        and retained['job']==spec['job'] and retained['package_sha256']==localintent['package_sha256']
        and retained['contract']==intended['transport_contract'],'Actual detached job/namespace/package intent')
    for n,w in intended['files'].items():need(receipt['files'][n]==w,'Preserved original packaged '+n)
    op=rd.json(ret/'operation.json');fields(op,dict(status=spec['runtime_status'],compile_invocations=0,runtime_sessions_requested=1,
        known_terminated=True,runtime_returncode=0,pilot_abi=spec['abi'],cold_start=True,automatic_retry=False),'One clean cold runtime')
    clean_command(rd.json(ret/'logs/runtime.status.json'))
    cap,fixture,driver,session=raw_join(rd,spec,ret,receipt,final)
    for n,w in compileproof['files'].items():
        if n.startswith('build/'):
            need(receipt['files'].get(n)==w,'Exact compiled images used at runtime '+n)
    clockkey='final_aux_time' if spec['abi']==8 else 'final_pilot_time';whole=clock(cap[clockkey]);last=clock(cap['final_time_words'])
    ledger=numeric['terminal'];canonicalwhole=ledger['clocks']['resident'] if spec['abi']==8 else ledger['whole_solve_clock']
    canonicallast=ledger['clocks']['last_H'] if spec['abi']==8 else ledger['final_H_clock']
    need(whole==canonicalwhole and last==canonicallast,'Actual MEMCPY16/canonical clock join')
    need(whole['start']<=last['start']<last['end']<=whole['end'],'Last H lies within resident interval')
    work=(paired_work(cap,ledger) if spec['abi']==8 else projected_work(cap,ledger)) if accepted else None
    scalars=cap['final_aux_scalars' if spec['abi']==8 else 'final_pilot_scalars'].reshape(35,-1)
    need(np.all(scalars==scalars[-1]),'Reported scalar consensus');f=scalars[-1].copy().view('f4')
    eta,xi=map(float,(f[1],f[4]) if spec['abi']==8 else (f[4],f[7]))
    if accepted:need(np.isfinite(eta) and np.isfinite(xi) and eta<=np.float32(5e-7) and xi<=np.float32(2**-24),'Actual reported strict online gate')
    inputs=fixture['aux_input_bits' if spec['abi']==8 else 'pilot_input_bits']
    return dict(arm=name,accepted=accepted,canonical_status=final['status'],canonical_final_sha256=final_sha,
        candidate_manifest_sha256=spec['candidate_sha'],compile_receipt_sha256=final['compile_receipt_sha256'],runtime_receipt_sha256=sha,
        input_bits_sha256=identity(inputs.tobytes())['sha256'],matrix_bits_sha256={n:identity(fixture[n].tobytes())['sha256'] for n in ('csr_values','csr_columns','csr_rowptr')},
        static_memory_end=compileproof['static_memory_end'],raw_clock=whole,resident_cycles=whole['cycles'],last_H_clock=last,
        last_H_is_matched_vector_operator_benchmark=False,work=work,reported_online_eta=eta,reported_online_xi=xi,
        independent_endpoint=numeric.get('endpoint'),canonical_thresholds=numeric.get('thresholds'),
        full_CSR_initial_and_final_proven=True,conditional_terminal_replay_only=True,whole_native_trajectory_replayed=False,
        native_reads=len(cap),host_transfer_included_in_clock=False,scientific_outcome_retained=True)

def compare(rows):
    need([a['arm'] for a in rows]==list(ARMS),'Fixed three-arm denominator')
    need(len({a['input_bits_sha256'] for a in rows})==1 and all(a['matrix_bits_sha256']==rows[0]['matrix_bits_sha256'] for a in rows),'Matched original inputs and full matrix bits')
    accepted=[a for a in rows if a['accepted']];result=dict(arm_denominator=3,accepted_arms=len(accepted),
        ratios=[],fastest_accepted_arm=None,single_run_per_arm=True,statistical_speedup_established=False,
        hardware_speedup_claimed=False,general_algorithm_ranking=False,end_to_end_time=False,canonical_flags_modified=False)
    if len(accepted)!=3:
        result['status']='NO_COMPLETE_ACCEPTED_THREE_ARM_COMPARISON';return result
    for a in rows:need(type(a['resident_cycles']) is int and a['resident_cycles']>0,'Positive accepted native interval')
    result['status']='PASS_SINGLE_RUN_DESCRIPTIVE_THREE_ARM_COMPARISON';result['fastest_accepted_arm']=min(rows,key=lambda a:a['resident_cycles'])['arm']
    for i,a in enumerate(rows):
        for b in rows[i+1:]:result['ratios'].append(dict(numerator=a['arm'],denominator=b['arm'],cycle_ratio=a['resident_cycles']/b['resident_cycles'],denominator_cycle_reduction_fraction=1-b['resident_cycles']/a['resident_cycles']))
    return result

def main():
    p=argparse.ArgumentParser()
    for name in ARMS:p.add_argument('--'+name+'-final-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();need(not args.output.exists(),'Exclusive new comparison artifact')
    rd=Reader();source=source_join(rd);rows=[]
    for name in ARMS:
        sha=getattr(args,name+'_final_sha256');need(re.fullmatch('[0-9a-f]{64}',sha) is not None,'Explicit actual canonical final SHA')
        try:rows.append(arm(rd,name,sha))
        except Exception as exc:rows.append(dict(arm=name,accepted=False,evidence_join_failed=True,error=repr(exc),canonical_final_sha256=sha))
    complete=not any(r.get('evidence_join_failed') for r in rows)
    comparison=compare(rows) if complete else dict(status='NO_COMPARISON_UNRESOLVED_EVIDENCE',arm_denominator=3,ratios=[],fastest_accepted_arm=None)
    result=dict(status='PASS_THREE_SAVED_NATIVE_OUTCOMES_JOINED' if complete else 'FAIL_THREE_ARM_EVIDENCE_JOIN',source=source,arms=rows,comparison=comparison,
        input_files=rd.files,new_scientific_runs=0,new_native_sessions=0,network_connections=0,
        whole_native_trajectory_replayed=False,timing_benchmark_qualified=False,hardware_execution=False,
        analysis_source=identity(Path(__file__).read_bytes()),prospective_plan_sha256=PLAN_SHA)
    rd.finish()
    with args.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result['comparison'],indent=2))
    return 0 if complete else 2
if __name__=='__main__':raise SystemExit(main())
