"""One own-history linear-charge sequence; unchanged core and isolated inputs."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import time
START=time.perf_counter();CPU_START=time.process_time()
import argparse
from collections import Counter
import ctypes
import hashlib
import json
import math
from pathlib import Path
import re
import stat
import sys
import traceback
import numpy as np
import scipy
from scipy import sparse
import core
import predictor

HERE=Path(__file__).resolve().parent
STEPS=tuple(range(997,1017));DATA={'h32_csr.npz','solver-inputs.npz'}
MANIFEST_KEYS={'schema','case_id','files','n','nnz','vector_names','vector_dtype'}
CAP=2*1024**3
CORE_SHA='0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a'
KAHAN_SHA='79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958'
BLOCKED_SHA='6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452'
PREDICTOR_SHA='aca7d1f7e8e35a961eca4c6987511f4d6fd09f489adc4a75662c77b533d3e199'
SEQUENCE_SHA='98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b'
SCIENTIFIC={'ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','ZERO_RHS_ONLINE_CHECK_FAIL','NUMERICAL_BREAKDOWN'}


def need(ok,message):
    if not bool(ok):raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def regular(path):
    need(not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode),'Regular input file');return path


def save(path,record):
    with path.open('x',encoding='utf-8') as stream:json.dump(record,stream,indent=2,allow_nan=False);stream.write('\n')


def pins():
    result={name:sha(regular(HERE/name)) for name in ('core.py','kahan_model.py','blocked_model.py','predictor.py','driver.py')}
    need(result['core.py']==CORE_SHA and result['kahan_model.py']==KAHAN_SHA and result['blocked_model.py']==BLOCKED_SHA,'Frozen arithmetic sources')
    need(result['predictor.py']==PREDICTOR_SHA,'Frozen one-policy predictor')
    need(core.MAXITER==200 and core.PERIOD==16 and core.ONLINE_TOL==np.float32(5e-7) and core.U32==np.float32(2**-24),'Fixed constants')
    return result


def load_sequence(path,pin):
    need(re.fullmatch('[0-9a-f]{64}',pin) is not None and sha(regular(path))==pin,'Caller-pinned solver sequence')
    record=json.loads(path.read_bytes())
    need(set(record)=={'schema','frames'} and record['schema']=='temporal-previous-charge-inputs-v1','Closed solver sequence schema')
    need(len(record['frames'])==20,'Exactly20 input frames')
    for step,frame in zip(STEPS,record['frames']):
        need(set(frame)=={'step','manifest_sha256'} and type(frame['step']) is int and frame['step']==step and
             re.fullmatch('[0-9a-f]{64}',frame['manifest_sha256']) is not None,'Fixed ordered frame identity')
    return record


def verify_bundle(path,pin,step):
    need(path.is_dir() and not path.is_symlink() and {p.name for p in path.iterdir()}=={'manifest.json',*DATA},'Closed solver-only directory')
    need(sha(regular(path/'manifest.json'))==pin,'Frame manifest identity')
    meta=json.loads((path/'manifest.json').read_bytes())
    need(set(meta)==MANIFEST_KEYS and meta['schema']=='temporal-fp32-solver-only-v1' and meta['case_id']==f'R1_{step}','Exact frame manifest')
    need(type(meta['n']) is int and meta['n']==3000 and type(meta['nnz']) is int and 3000<=meta['nnz']<=3000**2,'Fixed frame geometry')
    need(meta['vector_names']==['chi','B','w'] and meta['vector_dtype']=='float32' and set(meta['files'])==DATA,'Solver-only vectors')
    for name,pin in meta['files'].items():
        need(isinstance(pin,str) and re.fullmatch('[0-9a-f]{64}',pin) is not None and sha(regular(path/name))==pin,'Frame input identity')
    return meta


def load_bundle(path,pin,step):
    meta=verify_bundle(path,pin,step)
    H=sparse.load_npz(path/'h32_csr.npz')
    with np.load(path/'solver-inputs.npz',allow_pickle=False) as handle:
        need(set(handle.files)=={'chi','B','w'},'Only solver vectors');z={key:handle[key].copy() for key in handle.files}
    need(H.format=='csr' and H.shape==(3000,3000) and H.dtype==np.float32 and H.has_canonical_format and H.has_sorted_indices and H.nnz==meta['nnz'] and np.isfinite(H.data).all(),'Canonical finite source H32')
    for value in z.values():need(value.dtype==np.float32 and value.shape==(3000,) and np.isfinite(value).all(),'Finite FP32 vectors')
    need(np.all(z['B']>0) and np.array_equal(z['B'].view('u4'),z['w'].view('u4')),'Positive Jacobi w=B')
    return H,z,meta


def rss():
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in
          ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=wintypes.HANDLE
    api=ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
    api.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD];api.restype=wintypes.BOOL
    value=PMC();value.cb=ctypes.sizeof(value)
    if not api(kernel.GetCurrentProcess(),ctypes.byref(value),value.cb):raise ctypes.WinError(ctypes.get_last_error())
    return int(value.WorkingSetSize)


def capture(path,state,record):
    arrays=core.arrays(state)
    with (path/'vectors.npz').open('xb') as stream:np.savez_compressed(stream,**arrays)
    record.update(vectors_sha256=sha(path/'vectors.npz'),array_inventory={name:dict(shape=list(v.shape),dtype=str(v.dtype)) for name,v in arrays.items()},
      counts=dict(state.get('counts',{})),initialization_counts=state.get('initialization_counts',{}),
      initialization_counts_scope='Initial checkpoint primitive delta only; excludes earlier denominator/d setup and the initial_paid_checkpoints marker, all of which remain included in counts.',
      steps=state.get('steps',[]),checkpoints=state.get('checkpoints',[]),preconditioner_events=state.get('preconditioners',[]),
      endpoint_online=state.get('endpoint_online'),checkpoint_model_setup=state['op'].kahan.stats if state.get('op') else None)


def run(args):
    args.output.mkdir();peak=0;output_bytes=0;current=None;state={};path=None;sequence=None
    result=dict(status='STARTED',frames=[],sequence_sha256=args.sequence_sha256,plan_sha256=args.plan_sha256,
      candidate_invocations_started=0,child_processes_launched=0,reference_reads=0,
      accepted_quality_claim=False,performance_result=None,expected_steps=list(STEPS),bootstrap_steps=list(range(997,1001)),evaluation_steps=list(range(1001,1017)))
    result['predictor_policy']='own_returned_linear_q_separate_fp32_multiply_subtract'
    result['history_storage_scope']='At most two owned FP32 history data vectors; excludes incoming temporary, core working arrays, saved traces, NumPy validation temporaries and Python metadata.'
    def guard():
        nonlocal peak,output_bytes
        if time.perf_counter()-START>=args.allowance or time.process_time()-CPU_START>=args.allowance:raise TimeoutError('One sequence inclusive CPU/wall budget')
        peak=max(peak,rss());output_bytes=sum(p.stat().st_size for p in args.output.rglob('*') if p.is_file())
        if peak>CAP or output_bytes>CAP:raise TimeoutError('Sampled2GiB RSS/output budget')
    try:
        need(math.isfinite(args.allowance) and 0<args.allowance<=110,'Bounded local allowance with outer120 margin')
        need(args.sequence_sha256==SEQUENCE_SHA,'Fixed preselected represented-input sequence')
        need(sha(regular(args.plan))==args.plan_sha256,'Prospective plan identity')
        result['scripts']=pins();sequence=load_sequence(args.sequence,args.sequence_sha256)
        save(args.output/'intent.json',dict(result,sequence_path=args.sequence.resolve().as_posix(),plan_path=args.plan.resolve().as_posix(),allowance_seconds=args.allowance,
          environment={key:os.environ.get(key) for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')}))
        history=None
        for item in sequence['frames']:
            guard();step=item['step'];path=args.output/f'frame-{step}';path.mkdir();state={}
            bundle=args.sequence.parent/f'frame-{step}'/'solver-only'
            current=dict(status='STARTED',step=step,case_id=f'R1_{step}',arm='kahan_hq',
                phase='bootstrap' if step<=1000 else 'evaluation',bundle_sha256=item['manifest_sha256'],
                previous_candidate_step=None if step==997 else step-1,no_reference_inputs=True)
            H,z,meta=load_bundle(bundle,item['manifest_sha256'],step);guard();current['bundle_manifest']=meta
            if history is None:history=predictor.ChargeHistory(H.shape[0])
            current['failure_stage']='predictor_preparation'
            incoming,current['predictor']=history.prepare(step)
            current['initial_charge_sha256']=hashlib.sha256(incoming.tobytes()).hexdigest()
            current['history_commit']=history.no_commit()
            current['failure_stage']='core_iteration'
            result['candidate_invocations_started']+=1
            try:
                with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
                    q,stop,state=core.iterate(H,z['chi'],z['B'],z['w'],'kahan_hq',incoming,maxiter=200,state=state,guard=guard)
                current.update(status=stop['status'],stop=stop)
            except (core.NumericalBreakdown,FloatingPointError) as exc:
                current.update(status='NUMERICAL_BREAKDOWN',error=repr(exc),traceback=traceback.format_exc())
            need(current['status'] in SCIENTIFIC,'Recognized scientific disposition')
            capture(path,state,current);verify_bundle(bundle,item['manifest_sha256'],step);guard()
            if current['status']=='ONLINE_CANDIDATE_RETURNED':
                current['history_commit']=history.commit(step,q)
            current['failure_stage']=None
            current['predictor_counts']={key:current['predictor'][key] for key in
                ('fp32_multiplies','fp32_subtracts','input_copy_elements','input_copy_bytes','zero_initialization_elements')}
            current['predictor_counts'].update({key:current['history_commit'][key] for key in
                ('history_copy_elements','history_copy_bytes')})
            save(path/'result.json',current)
            result['frames'].append(dict(step=step,status=current['status'],result_sha256=sha(path/'result.json'),
                counts=current['counts'],predictor_counts=current['predictor_counts']))
            print(json.dumps(dict(step=step,status=current['status'],updates=current['counts'].get('completed_updates',0),checks=len(current['checkpoints']))),flush=True)
            if current['status']!='ONLINE_CANDIDATE_RETURNED':
                result['status']='STOPPED_NUMERICAL_CAP_OR_BREAKDOWN';break
            del incoming,q
            current=None;state={};path=None
        else:result['status']='COMPLETE_ONLINE_CANDIDATE_SEQUENCE'
        need(load_sequence(args.sequence,args.sequence_sha256)==sequence and pins()==result['scripts'] and sha(args.plan)==args.plan_sha256,'Sequence/code/plan postcheck')
        guard()
    except BaseException as exc:
        result.update(status='FAIL_INFRASTRUCTURE_OR_EVIDENCE',error=repr(exc),traceback=traceback.format_exc())
        if current is not None and path is not None:
            current.update(status='FAIL_INFRASTRUCTURE_OR_EVIDENCE',error=repr(exc))
            if state and not (path/'vectors.npz').exists():
                try:capture(path,state,current)
                except BaseException as inner:current['partial_capture_error']=repr(inner)
            if not (path/'result.json').exists():save(path/'result.json',current)
    completed={item['step'] for item in result['frames']}
    result['uncompleted_steps']=[step for step in STEPS if step not in completed]
    result['aggregate_counts']={}
    result['aggregate_predictor_counts']={}
    for name,selected in [('all',result['frames']),('bootstrap',[f for f in result['frames'] if f['step']<=1000]),('evaluation',[f for f in result['frames'] if f['step']>=1001])]:
        count=Counter()
        for frame in selected:count.update(frame['counts'])
        result['aggregate_counts'][name]=dict(count)
        prediction=Counter()
        for frame in selected:prediction.update(frame['predictor_counts'])
        result['aggregate_predictor_counts'][name]=dict(prediction)
    result.update(wall_seconds=time.perf_counter()-START,process_cpu_seconds=time.process_time()-CPU_START,
      peak_sampled_rss_bytes=peak,peak_sampled_output_bytes=output_bytes,
      runtime_versions=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__),
      preconditioner_setup_note='B/w construction is paid in isolated input preparation; this sequence counts its own d=sum(w), inverse applications and all matrix model setup.',
      physical_hardware_result=False)
    save(args.output/'result.json',result)
    try:guard()
    except BaseException as exc:
        save(args.output/'final_resource_failure.json',dict(error=repr(exc),
            wall_seconds=time.perf_counter()-START,process_cpu_seconds=time.process_time()-CPU_START,
            peak_sampled_rss_bytes=peak,peak_sampled_output_bytes=output_bytes))
        return 2
    return 0 if result['status'] in ('COMPLETE_ONLINE_CANDIDATE_SEQUENCE','STOPPED_NUMERICAL_CAP_OR_BREAKDOWN') else 2


def main():
    p=argparse.ArgumentParser()
    for name in ('sequence','plan','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('sequence-sha256','plan-sha256'):p.add_argument('--'+name,required=True)
    p.add_argument('--allowance',type=float,default=110)
    return run(p.parse_args())


if __name__=='__main__':raise SystemExit(main())
