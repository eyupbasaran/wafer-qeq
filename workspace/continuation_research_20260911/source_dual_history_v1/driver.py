"""One bounded source-derived screen; isolated inputs only, no reference reads."""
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
import sys
import traceback
import numpy as np
import scipy
import kernel

HERE=Path(__file__).resolve().parent
SHARED=HERE.parent/'linear_q_v1'/'candidate'
INPUTS=HERE.parent/'warm_start_v1'/'inputs'/'evidence-v1'
SEQ_SHA='98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b'
PINS={'driver.py':'764aceb0b86b838734bbf8128999ef8398da57e8e7d94f451a7eeea427d31a22',
 'core.py':'0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a',
 'kahan_model.py':'79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958',
 'blocked_model.py':'6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452',
 'predictor.py':'aca7d1f7e8e35a961eca4c6987511f4d6fd09f489adc4a75662c77b533d3e199'}
STOCK=HERE.parents[1]/'research_question_20260909'/'workload_pilot'/'water3000_reconstruction_v1'/'fix_qeq_reaxff.cpp'
STOCK_SHA='4b73d235c90459b562a5844f6a03313c4a63619a0e496a6e3dda7d1b822edf03'

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def save(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')

def arrays(path,values):
    with path.open('xb') as f:np.savez_compressed(f,**values)
    return sha(path)

def shared():
    for name,pin in PINS.items():kernel.need(sha(SHARED/name)==pin,'Pinned arithmetic/input helper '+name)
    sys.path.insert(0,str(SHARED))
    spec=importlib.util.spec_from_file_location('frozen_input_io',SHARED/'driver.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def run(args):
    args.output.mkdir(exist_ok=False)
    result=dict(status='STARTED',frames=[],reference_reads=0,child_processes=0,performance_result=None,
        plan_sha256=args.plan_sha256,kernel_sha256=args.kernel_sha256,driver_sha256=args.driver_sha256,
        source_sha256=STOCK_SHA,sequence_sha256=SEQ_SHA,shared_pins=PINS,
        accepted_quality_claim=False,first_online_failure_step=None)
    io=None;peak=0;outsize=0;last=-1.;current=None;framepath=None;partial={}
    def guard(force=False):
        nonlocal peak,outsize,last
        elapsed=time.perf_counter()-START
        if elapsed>=170 or time.process_time()-CPU>=170:raise TimeoutError('170s inclusive CPU/wall allowance')
        if io is not None and (force or elapsed-last>=1):
            peak=max(peak,io.rss());outsize=max(outsize,sum(p.stat().st_size for p in args.output.rglob('*') if p.is_file()))
            last=elapsed
            if peak>2*1024**3 or outsize>2*1024**3:raise TimeoutError('Sampled2GiB RSS/output allowance')
    def codecheck():
        for name,pin in (('PLAN.md',args.plan_sha256),('kernel.py',args.kernel_sha256),('driver.py',args.driver_sha256)):
            kernel.need(sha(HERE/name)==pin,'Frozen experiment '+name)
        kernel.need(sha(STOCK)==STOCK_SHA,'Controlling stock source')
    try:
        codecheck();io=shared();sequence=io.load_sequence(INPUTS/'solver-sequence.json',SEQ_SHA)
        save(args.output/'intent.json',result)
        sh=th=None
        for item in sequence['frames']:
            guard();step=item['step'];framepath=args.output/f'frame-{step}';framepath.mkdir()
            current=dict(step=step,status='STARTED',bundle_sha256=item['manifest_sha256'],auxiliary={},
                own_history_steps=list(range(max(997,step-4),step))[::-1])
            bundle=INPUTS/f'frame-{step}'/'solver-only';H,z,manifest=io.load_bundle(bundle,item['manifest_sha256'],step)
            n=H.shape[0];current['bundle_manifest']=manifest
            if sh is None:sh=np.zeros((4,n),dtype=np.float32);th=np.zeros_like(sh)
            with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
                s0,t0=kernel.predict(sh,th)
                current['extra_counts']=dict(predictor_multiplies=3*n,predictor_add_sub=5*n,
                    reconstruction_reductions=0,reconstruction_divisions=0,reconstruction_multiplies=0,reconstruction_subtracts=0,
                    history_copy_elements=0,history_copy_bytes=0,history_persistent_bytes=32*n,
                    history_zero_initialization_elements=8*n if step==997 else 0,
                    rhs_s_negations=n,rhs_t_fill_elements=n,initial_x_copy_elements=0,initial_d_copy_elements=0,
                    endpoint_copy_elements=0)
                current['incoming_sha256']=arrays(framepath/'incoming.npz',dict(sh=sh,th=th,s0=s0,t0=t0))
                endpoints={}
                for label,b,x0 in (('s',np.negative(z['chi'],dtype=np.float32),s0),('t',np.full(n,-1,dtype=np.float32),t0)):
                    current['active_rhs']=label;partial={}
                    current['extra_counts']['initial_x_copy_elements']+=n
                    current['extra_counts']['initial_d_copy_elements']+=n
                    solved=kernel.solve(H,b,z['B'],x0,guard=guard,state=partial)
                    a=solved['arrays'];k=len(a['alpha'])
                    current['auxiliary'][label]=dict(status=solved['status'],updates=k,
                        vectors_sha256=arrays(framepath/(label+'.npz'),a),counts=kernel.counts(k,n,H.nnz))
                    endpoints[label]=a['x'][-1].copy();partial={}
                    current['extra_counts']['endpoint_copy_elements']+=n
                    if solved['status']!='SOURCE_TARGET':break
                if len(endpoints)!=2 or any(v['status']!='SOURCE_TARGET' for v in current['auxiliary'].values()):
                    current['status']='STOPPED_AUXILIARY_CAP';result['status']='STOPPED_AUXILIARY_CAP'
                else:
                    qraw,u,ss,ts=kernel.reconstruct(endpoints['s'],endpoints['t'])
                    op=io.core.Ops(H,z['chi'],z['B'],z['w'],'kahan_hq')
                    den=op.norm(op.project(z['chi'],'rhs',2),'rhs');kernel.need(den>0,'Nonconstant chi')
                    q=op.project(qraw,'charge',2)
                    hp,gradient,fresh,eta,total,l1,xi=op.online(q,den)
                    passed=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))
                    if not passed and result['first_online_failure_step'] is None:result['first_online_failure_step']=step
                    current.update(status='SOURCE_PAIR_COMPLETE',online_pass=passed,
                        online=dict(eta=float(eta),xi=float(xi)),check_counts=dict(op.count),kahan_setup=op.kahan.stats,
                        quality_chain_eligible=result['first_online_failure_step'] is None)
                    current['endpoint_sha256']=arrays(framepath/'endpoint.npz',dict(qraw=qraw,q=q,u=np.asarray(u),
                        sum_s=np.asarray(ss),sum_t=np.asarray(ts),den=np.asarray(den),Hq=hp,gradient=gradient,fresh=fresh,
                        eta=np.asarray(eta),charge_sum=np.asarray(total),charge_l1=np.asarray(l1),xi=np.asarray(xi)))
                    for j in range(3,0,-1):sh[j]=sh[j-1];th[j]=th[j-1]
                    sh[0]=endpoints['s'];th[0]=endpoints['t']
                    current['history_after_sha256']=arrays(framepath/'history-after.npz',dict(sh=sh,th=th))
                    current['extra_counts'].update(
                        reconstruction_reductions=2,reconstruction_divisions=1,reconstruction_multiplies=n,reconstruction_subtracts=n,
                        history_copy_elements=8*n,history_copy_bytes=32*n)
            io.verify_bundle(bundle,item['manifest_sha256'],step);guard()
            save(framepath/'result.json',current)
            result['frames'].append(dict(step=step,status=current['status'],result_sha256=sha(framepath/'result.json'),
                auxiliary=current['auxiliary'],online_pass=current.get('online_pass'),check_counts=current.get('check_counts',{}),
                extra_counts=current.get('extra_counts',{})))
            print(json.dumps(dict(step=step,status=current['status'],updates={k:v['updates'] for k,v in current['auxiliary'].items()},online=current.get('online'))),flush=True)
            if current['status']!='SOURCE_PAIR_COMPLETE':break
            current=None;framepath=None
        else:result['status']='COMPLETE_SOURCE_SCREEN'
        codecheck();shared();kernel.need(io.load_sequence(INPUTS/'solver-sequence.json',SEQ_SHA)==sequence,'Immutable sequence')
        for item in sequence['frames']:io.verify_bundle(INPUTS/f"frame-{item['step']}"/'solver-only',item['manifest_sha256'],item['step'])
        guard()
    except BaseException as exc:
        result.update(status='FAILED_SCREEN',error=repr(exc),traceback=traceback.format_exc())
        if current is not None and framepath is not None:
            current.update(status='FAILED_FRAME',error=repr(exc),partial_costs_not_certified=True)
            if partial:
                data={k:np.asarray(v,dtype=np.float32) for k,v in partial.get('trace',{}).items()}
                data.update({k:v for k,v in partial.items() if k!='trace'})
                current['partial_sha256']=arrays(framepath/'partial.npz',data)
            if not (framepath/'result.json').exists():save(framepath/'result.json',current)
    result['aggregate']={}
    for name,selected in [('all',result['frames']),('bootstrap',[f for f in result['frames'] if f['step']<=1000]),('evaluation',[f for f in result['frames'] if f['step']>=1001])]:
        c=Counter();check=Counter();extra=Counter()
        for frame in selected:
            for auxiliary in frame['auxiliary'].values():c.update(auxiliary['counts'])
            check.update(frame['check_counts']);extra.update({k:v for k,v in frame['extra_counts'].items() if k!='history_persistent_bytes'})
        result['aggregate'][name]=dict(auxiliary=dict(c),check=dict(check),extra=dict(extra),frames=len(selected))
    result.update(wall_seconds=time.perf_counter()-START,cpu_seconds=time.process_time()-CPU,
        sampled_rss_bytes=peak,sampled_output_bytes=outsize,runtime=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__))
    save(args.output/'result.json',result)
    try:guard(force=True)
    except BaseException as exc:save(args.output/'final_resource_failure.json',dict(error=repr(exc)));return 2
    return 0 if result['status'] in ('COMPLETE_SOURCE_SCREEN','STOPPED_AUXILIARY_CAP') else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    for key in ('plan-sha256','kernel-sha256','driver-sha256'):p.add_argument('--'+key,required=True)
    raise SystemExit(run(p.parse_args()))
