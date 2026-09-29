"""One fully paid own-auxiliary-seeded projected sequence; no reference inputs."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import time
START=time.perf_counter();CPU=time.process_time()
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import stat
import sys
import traceback
import numpy as np
import scipy

HERE=Path(__file__).resolve().parent
SHARED=HERE.parent/'linear_q_v1/candidate'
KERNEL=HERE.parent/'source_dual_history_v1/kernel.py'
KERNEL_SHA='43baf050c591daf14b062f3fdb605f833f0c50039decdcfe018ed7ca828e54f8'
INPUTS=HERE.parent/'warm_start_v1/inputs/evidence-v1'
SEQ_SHA='98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b'
PINS={'driver.py':'764aceb0b86b838734bbf8128999ef8398da57e8e7d94f451a7eeea427d31a22',
 'core.py':'0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a',
 'kahan_model.py':'79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958',
 'blocked_model.py':'6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452',
 'predictor.py':'aca7d1f7e8e35a961eca4c6987511f4d6fd09f489adc4a75662c77b533d3e199'}
STOCK=HERE.parents[1]/'research_question_20260909/workload_pilot/water3000_reconstruction_v1/fix_qeq_reaxff.cpp'
STOCK_SHA='4b73d235c90459b562a5844f6a03313c4a63619a0e496a6e3dda7d1b822edf03'
STEPS=list(range(997,1017))
CORRECTION_STATES={'ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','ZERO_RHS_ONLINE_CHECK_FAIL','NUMERICAL_BREAKDOWN'}


def need(ok,message):
    if not bool(ok):raise ValueError(message)


def sha(path):
    need(not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode),'Regular pinned file')
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def save(path,value):
    with path.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def arrays(path,values):
    with path.open('xb') as stream:np.savez_compressed(stream,**values)
    return sha(path)


def dependency_pins():
    need(sha(KERNEL)==KERNEL_SHA,'Frozen auxiliary kernel')
    for name,pin in PINS.items():need(sha(SHARED/name)==pin,'Pinned arithmetic/input helper '+name)


def dependencies():
    dependency_pins()
    spec=importlib.util.spec_from_file_location('aux_seeded_source_kernel',KERNEL)
    auxiliary=importlib.util.module_from_spec(spec);spec.loader.exec_module(auxiliary)
    sys.path.insert(0,str(SHARED))
    spec=importlib.util.spec_from_file_location('aux_seeded_input_io',SHARED/'driver.py')
    io=importlib.util.module_from_spec(spec);spec.loader.exec_module(io)
    need(Path(io.core.__file__).resolve()==(SHARED/'core.py').resolve(),'Resolved frozen projected core')
    for name in ('blocked_model','kahan_model','predictor'):
        module=sys.modules[name]
        need(Path(module.__file__).resolve()==(SHARED/(name+'.py')).resolve(),'Resolved pinned dependency '+name)
    need(io.core.MAXITER==200 and io.core.PERIOD==16 and io.core.ONLINE_TOL==np.float32(5e-7) and
         io.core.U32==np.float32(2**-24),'Unchanged projected policy')
    return auxiliary,io


def frame_summary(frame,path):
    return dict(step=frame['step'],status=frame['status'],result_sha256=sha(path/'result.json'),
        auxiliary=frame['auxiliary'],correction=frame.get('correction'),extra_counts=frame.get('extra_counts',{}),
        partial_costs_not_certified=frame.get('partial_costs_not_certified',False))


def run(args):
    args.output.mkdir(exist_ok=False)
    result=dict(status='STARTED',frames=[],reference_reads=0,child_processes=0,performance_result=None,
        plan_sha256=args.plan_sha256,kernel_sha256=args.kernel_sha256,driver_sha256=args.driver_sha256,
        source_sha256=STOCK_SHA,sequence_sha256=SEQ_SHA,shared_pins=PINS,
        expected_steps=STEPS,bootstrap_steps=STEPS[:4],evaluation_steps=STEPS[4:],
        auxiliary_invocations_started=0,correction_invocations_started=0,accepted_quality_claim=False,
        candidate_charges_drive_source_MD=False,standalone_charge_check_invocations=0,
        seed_copy_scope='One internal q_initial.copy in the unchanged projected core; no extra driver copy or preprojection.',
        history_scope='Four raw solved s and four raw solved t FP32 slots; corrected charge is not a history input.')
    auxiliary=io=None;peak=outsize=0;last=-1.;current=framepath=None;partial={};correction_state={};correction_record=None;correction_path=None
    def guard(force=False):
        nonlocal peak,outsize,last
        elapsed=time.perf_counter()-START
        if elapsed>=230 or time.process_time()-CPU>=230:raise TimeoutError('230s inclusive CPU/wall allowance')
        if io is not None and (force or elapsed-last>=1):
            peak=max(peak,io.rss());outsize=max(outsize,sum(p.stat().st_size for p in args.output.rglob('*') if p.is_file()))
            last=elapsed
            if peak>2*1024**3 or outsize>2*1024**3:raise TimeoutError('Sampled2GiB RSS/output allowance')
    def codecheck():
        need(args.kernel_sha256==KERNEL_SHA,'Fixed auxiliary kernel argument')
        need(sha(HERE/'PLAN.md')==args.plan_sha256 and sha(HERE/'driver.py')==args.driver_sha256,'Frozen experiment plan/driver')
        need(sha(STOCK)==STOCK_SHA,'Controlling stock source');dependency_pins()
    try:
        codecheck();auxiliary,io=dependencies();sequence=io.load_sequence(INPUTS/'solver-sequence.json',SEQ_SHA)
        save(args.output/'intent.json',result)
        sh=th=None
        for item in sequence['frames']:
            guard();step=item['step'];framepath=args.output/f'frame-{step}';framepath.mkdir()
            partial={};correction_state={};correction_record=None;correction_path=None
            current=dict(step=step,case_id=f'R1_{step}',phase='bootstrap' if step<=1000 else 'evaluation',status='STARTED',
                bundle_sha256=item['manifest_sha256'],auxiliary={},own_history_steps=list(range(max(997,step-4),step))[::-1],
                history_committed=False,failure_stage='load_input')
            bundle=INPUTS/f'frame-{step}/solver-only';H,z,manifest=io.load_bundle(bundle,item['manifest_sha256'],step)
            n=H.shape[0];current['bundle_manifest']=manifest
            if sh is None:sh=np.zeros((4,n),dtype=np.float32);th=np.zeros_like(sh)
            with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
                current['failure_stage']='predict_auxiliary'
                s0,t0=auxiliary.predict(sh,th)
                current['extra_counts']=dict(predictor_multiplies=3*n,predictor_add_sub=5*n,
                    reconstruction_reductions=0,reconstruction_divisions=0,reconstruction_multiplies=0,reconstruction_subtracts=0,
                    history_copy_elements=0,history_copy_bytes=0,history_persistent_bytes=32*n,
                    history_zero_initialization_elements=8*n if step==997 else 0,
                    rhs_s_negations=n,rhs_t_fill_elements=n,initial_x_copy_elements=0,initial_d_copy_elements=0,
                    endpoint_copy_elements=0,seed_to_core_copy_elements=0,seed_to_core_copy_bytes=0)
                current['incoming_sha256']=arrays(framepath/'incoming.npz',dict(sh=sh,th=th,s0=s0,t0=t0))
                endpoints={}
                for label,b,x0 in (('s',np.negative(z['chi'],dtype=np.float32),s0),('t',np.full(n,-1,dtype=np.float32),t0)):
                    current['failure_stage']='auxiliary_'+label;current['active_rhs']=label;partial={}
                    current['extra_counts']['initial_x_copy_elements']+=n;current['extra_counts']['initial_d_copy_elements']+=n
                    result['auxiliary_invocations_started']+=1
                    solved=auxiliary.solve(H,b,z['B'],x0,imax=400,tol=np.float32(1e-6),guard=guard,state=partial)
                    a=solved['arrays'];k=len(a['alpha'])
                    current['auxiliary'][label]=dict(status=solved['status'],updates=k,
                        vectors_sha256=arrays(framepath/(label+'.npz'),a),counts=auxiliary.counts(k,n,H.nnz))
                    endpoints[label]=a['x'][-1].copy();partial={};current['extra_counts']['endpoint_copy_elements']+=n
                    if solved['status']!='SOURCE_TARGET':break
                if len(endpoints)!=2 or any(v['status']!='SOURCE_TARGET' for v in current['auxiliary'].values()):
                    current['status']='STOPPED_AUXILIARY_CAP';result['status']='STOPPED_AUXILIARY_CAP'
                else:
                    current['failure_stage']='reconstruct_seed'
                    qraw,u,ss,ts=auxiliary.reconstruct(endpoints['s'],endpoints['t'])
                    current['extra_counts'].update(reconstruction_reductions=2,reconstruction_divisions=1,
                        reconstruction_multiplies=n,reconstruction_subtracts=n)
                    current['seed_sha256']=arrays(framepath/'seed.npz',dict(qraw=qraw,u=np.asarray(u),sum_s=np.asarray(ss),sum_t=np.asarray(ts)))
                    current['raw_seed_bits_sha256']=hashlib.sha256(qraw.tobytes()).hexdigest()
                    correction_path=framepath/'correction';correction_path.mkdir()
                    correction_record=dict(status='STARTED',step=step,case_id=f'R1_{step}',arm='kahan_hq',
                        seed_sha256=current['seed_sha256'],initial_charge_sha256=current['raw_seed_bits_sha256'])
                    current['failure_stage']='projected_correction';result['correction_invocations_started']+=1
                    current['extra_counts'].update(seed_to_core_copy_elements=n,seed_to_core_copy_bytes=4*n)
                    try:
                        corrected,stop,correction_state=io.core.iterate(H,z['chi'],z['B'],z['w'],'kahan_hq',qraw,
                            maxiter=200,state=correction_state,guard=guard)
                        correction_record.update(status=stop['status'],stop=stop)
                    except (io.core.NumericalBreakdown,FloatingPointError) as exc:
                        correction_record.update(status='NUMERICAL_BREAKDOWN',error=repr(exc),traceback=traceback.format_exc(),
                            partial_costs_not_certified=True)
                        current['partial_costs_not_certified']=True
                    need(correction_record['status'] in CORRECTION_STATES,'Recognized correction disposition')
                    io.capture(correction_path,correction_state,correction_record)
                    save(correction_path/'result.json',correction_record)
                    current['correction']=dict(status=correction_record['status'],result_sha256=sha(correction_path/'result.json'),
                        counts=correction_record['counts'])
                    current['status']=correction_record['status']
                    if current['status']=='ONLINE_CANDIDATE_RETURNED':
                        for j in range(3,0,-1):sh[j]=sh[j-1];th[j]=th[j-1]
                        sh[0]=endpoints['s'];th[0]=endpoints['t']
                        current['history_after_sha256']=arrays(framepath/'history-after.npz',dict(sh=sh,th=th))
                        current['history_committed']=True
                        current['extra_counts'].update(history_copy_elements=8*n,history_copy_bytes=32*n)
                    else:result['status']='STOPPED_CORRECTION_CAP_OR_BREAKDOWN'
            io.verify_bundle(bundle,item['manifest_sha256'],step);guard();current['failure_stage']=None
            save(framepath/'result.json',current);result['frames'].append(frame_summary(current,framepath))
            print(json.dumps(dict(step=step,status=current['status'],auxiliary_updates={k:v['updates'] for k,v in current['auxiliary'].items()},
                correction_updates=current.get('correction',{}).get('counts',{}).get('completed_updates',0))),flush=True)
            if current['status']!='ONLINE_CANDIDATE_RETURNED':break
            current=framepath=None;partial={};correction_state={};correction_record=correction_path=None
        else:result['status']='COMPLETE_AUXILIARY_SEEDED_SEQUENCE'
        codecheck();need(io.load_sequence(INPUTS/'solver-sequence.json',SEQ_SHA)==sequence,'Immutable sequence')
        for item in sequence['frames']:io.verify_bundle(INPUTS/f"frame-{item['step']}/solver-only",item['manifest_sha256'],item['step'])
        guard()
    except BaseException as exc:
        result.update(status='FAILED_SCREEN',error=repr(exc),traceback=traceback.format_exc())
        if current is not None and framepath is not None:
            current.update(status='FAILED_FRAME',error=repr(exc),partial_costs_not_certified=True)
            try:
                if partial:
                    data={k:np.asarray(v,dtype=np.float32) for k,v in partial.get('trace',{}).items()}
                    data.update({k:v for k,v in partial.items() if k!='trace'})
                    current['partial_auxiliary_sha256']=arrays(framepath/'partial-auxiliary.npz',data)
                if correction_path is not None and correction_state and not (correction_path/'vectors.npz').exists():
                    correction_record.update(status='FAILED_CORRECTION',error=repr(exc),partial_costs_not_certified=True)
                    io.capture(correction_path,correction_state,correction_record)
                if correction_path is not None and correction_record is not None and not (correction_path/'result.json').exists():
                    save(correction_path/'result.json',correction_record)
                if not (framepath/'result.json').exists():save(framepath/'result.json',current)
                if not result['frames'] or result['frames'][-1]['step']!=current['step']:
                    result['frames'].append(frame_summary(current,framepath))
            except BaseException as capture_error:result['partial_capture_error']=repr(capture_error)
    result['aggregate']={}
    for name,selected in [('all',result['frames']),('bootstrap',[f for f in result['frames'] if f['step']<=1000]),
                           ('evaluation',[f for f in result['frames'] if f['step']>=1001])]:
        aux=Counter();correction=Counter();extra=Counter()
        for frame in selected:
            for item in frame['auxiliary'].values():aux.update(item['counts'])
            correction.update((frame.get('correction') or {}).get('counts',{}))
            extra.update({k:v for k,v in frame['extra_counts'].items() if k!='history_persistent_bytes'})
        result['aggregate'][name]=dict(auxiliary=dict(aux),correction=dict(correction),extra=dict(extra),frames=len(selected),
            complete_cost_ledger=all(not f['partial_costs_not_certified'] for f in selected))
    result['uncompleted_steps']=[s for s in STEPS if s not in
        {f['step'] for f in result['frames'] if f['status']=='ONLINE_CANDIDATE_RETURNED'}]
    result.update(wall_seconds=time.perf_counter()-START,cpu_seconds=time.process_time()-CPU,
        sampled_rss_bytes=peak,sampled_output_bytes=outsize,runtime=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__))
    save(args.output/'result.json',result)
    try:guard(force=True)
    except BaseException as exc:save(args.output/'final_resource_failure.json',dict(error=repr(exc)));return 2
    return 0 if result['status'] in ('COMPLETE_AUXILIARY_SEEDED_SEQUENCE','STOPPED_AUXILIARY_CAP','STOPPED_CORRECTION_CAP_OR_BREAKDOWN') else 2


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    for key in ('plan-sha256','kernel-sha256','driver-sha256'):p.add_argument('--'+key,required=True)
    raise SystemExit(run(p.parse_args()))
