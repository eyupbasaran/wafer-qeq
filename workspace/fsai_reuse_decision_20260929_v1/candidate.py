"""One preregistered six-arm host campaign; no reference loader or process launch."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS',
             'NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[name]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import argparse
from collections import Counter,defaultdict
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
import sys
import time
import traceback
import numpy as np
import scipy
from scipy import sparse
from common import HERE,ROOT,INPUTS,INIT,OLD,QUALIFIED,ARMS,COMPONENTS,need,sha,save,load_module,check_freeze

ops=load_module('e1_frozen_ops',OLD/'fsai_fp32_v1/ops.py')
builder=load_module('e1_frozen_builder',OLD/'fsai_screen_v1/screen.py')
sys.path.insert(0,str(QUALIFIED))
try: loader=load_module('e1_frozen_loader',QUALIFIED/'driver.py')
finally: sys.path.pop(0)

def predict(history,n):
    k=min(4,len(history))
    if not k: return np.zeros(n,dtype=np.float32)
    coeffs=((1,),(2,-1),(3,-3,1),(4,-6,4,-1))[k-1]
    terms=[np.multiply(np.float32(c),q,dtype=np.float32) for c,q in zip(coeffs,history[::-1])]
    out=terms[0].copy()
    for term in terms[1:]:out=np.add(out,term,dtype=np.float32)
    return out

class Timing:
    """Timing only: synthetic tests check bitwise equivalence with original ops."""
    def __init__(self,*args,**kwargs):
        self.nested=defaultdict(float)
        super().__init__(*args,**kwargs)
    def Hproduct(self,v,purpose):
        t=time.perf_counter()
        try:return super().Hproduct(v,purpose)
        finally:self.nested['H_'+purpose]+=time.perf_counter()-t
    def sum32(self,v,purpose):
        t=time.perf_counter()
        try:return super().sum32(v,purpose)
        finally:self.nested['sum32_all']+=time.perf_counter()-t
    def precondition(self,r,d):
        t=time.perf_counter()
        try:return super().precondition(r,d)
        finally:self.nested['constrained_precondition']+=time.perf_counter()-t
    def online(self,q,den):
        t=time.perf_counter()
        try:return super().online(q,den)
        finally:self.nested['online_checkpoint']+=time.perf_counter()-t
    def inverse(self,x,purpose):
        t=time.perf_counter()
        try:return super().inverse(x,purpose)
        finally:self.nested['factor_'+purpose]+=time.perf_counter()-t

class TimedJacobi(Timing,ops.QualifiedOps):pass
class TimedFSAI(Timing,ops.FSAIOps):pass

def packed(path,**arrays):
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)

def run(args):
    began=time.perf_counter();cpu=time.process_time()
    freeze=check_freeze(args.freeze)
    need(sha(args.freeze)==args.freeze_sha256,'Caller-pinned freeze')
    need(datetime.now(timezone.utc)<datetime(2026,9,29,22,4,7,tzinfo=timezone.utc),'Full campaign fits phase')
    out=args.output.resolve();out.mkdir()
    frames=[];online_failures=[];peak=0;written=0;last_resource=0;op=None;fatal=None;path=None;state={}
    def guard():
        nonlocal peak,last_resource
        elapsed=time.perf_counter()-began
        if elapsed>1140:raise TimeoutError('1140s internal campaign boundary')
        if elapsed-last_resource>1:
            peak=max(peak,loader.rss());last_resource=elapsed
            need(peak<2*1024**3,'Sampled RSS cap2GiB')
            need(written<4*1024**3,'Evidence cap4GiB')
            need(shutil.disk_usage(out).free>=4*1024**3,'Free-space floor4GiB')
        if op is not None:need(op.count['H32_krylov']+op.count['H32_checkpoint']<400,'H cap400')
    builder.guard=guard
    sequence=loader.load_sequence(INPUTS/'solver-sequence.json',freeze['sequence_sha256'])
    loader.pins()
    with np.load(INIT,allow_pickle=False) as z:
        p=z['permutation_new_to_old'].copy();inv=z['permutation_old_to_new'].copy()
    need(np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inv[p],np.arange(3000)),'Permutation bijection')
    with np.load(OLD/'fsai_screen_v1/evidence-v1/factors.npz',allow_pickle=False) as z:
        oldg={key:z[key].copy() for key in ('G32_data','G_indices','G_indptr')}
    save(out/'intent.json',dict(freeze_sha256=sha(args.freeze),reference_reads=0,planned=360,
         orders=[list(ARMS[i:]+ARMS[:i]) for i in (0,2,4)],
         began_utc=datetime.now(timezone.utc).isoformat(),pid=os.getpid(),
         python=sys.version,numpy=np.__version__,scipy=scipy.__version__,thread_limits={k:os.environ[k] for k in
         ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')},bounds=dict(internal_seconds=1140,outer_seconds=1200,rss_bytes=2*1024**3,output_bytes=4*1024**3)))
    try:
        for repeat,offset in enumerate((0,2,4)):
            for arm in ARMS[offset:]+ARMS[:offset]:
                kind,start=arm.split('-');history=[];history_steps=[];G=None;factor_path=None;factor_sha=None;stats=None
                for frame in sequence['frames']:
                    op=None;state={};guard();step=frame['step'];path=out/f'r{repeat}'/arm/f'frame-{step}';path.mkdir(parents=True)
                    c={k:0. for k in COMPONENTS};evidence_seconds=0.
                    t=time.perf_counter();H,z,meta=loader.load_bundle(INPUTS/f'frame-{step}'/'solver-only',frame['manifest_sha256'],step);c['input_load']=time.perf_counter()-t
                    t=time.perf_counter();H=H[p,:][:,p].tocsr();H.sort_indices();chi=z['chi'][p].copy();b_saved=z['B'][p];w_saved=z['w'][p];c['permutation']=time.perf_counter()-t
                    t=time.perf_counter();B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32);w=B.copy()
                    need(np.array_equal(B.view('u4'),b_saved.view('u4')) and np.array_equal(w.view('u4'),w_saved.view('u4')),'Recomputed exact Jacobi reciprocal')
                    c['jacobi_inverse_setup']=time.perf_counter()-t
                    if kind!='jacobi' and (G is None or kind=='fresh'):
                        t=time.perf_counter();H64=H.astype(np.float64);c['factor_conversion']=time.perf_counter()-t
                        t=time.perf_counter();graph=builder.mutual_pattern(H64,p,31);c['pattern']=time.perf_counter()-t
                        t=time.perf_counter();G64,GT64,G,errs,norms=builder.build_factor(H64,graph);c['factor_build']=time.perf_counter()-t
                        if step==997:
                            need(np.array_equal(G.data.view('u4'),oldg['G32_data'].view('u4')) and np.array_equal(G.indices,oldg['G_indices']) and np.array_equal(G.indptr,oldg['G_indptr']),'First-frame factor exactly matches prior frozen factor')
                        factor_path=(path/'factor.npz').relative_to(out).as_posix()
                        t=time.perf_counter();packed(out/factor_path,G_data=G.data,G_indices=G.indices,G_indptr=G.indptr,G64_data=G64.data,
                            graph_indices=graph.indices,graph_indptr=graph.indptr,permutation=p,inverse=inv,local_solve_error=errs,local_normalization=norms)
                        factor_sha=sha(out/factor_path);written+=(out/factor_path).stat().st_size;evidence_seconds+=time.perf_counter()-t
                        stats=dict(G_nnz=int(G.nnz),GT_nnz=int(GT64.nnz),G_max_row_nnz=int(np.diff(G.indptr).max()),
                            GT_max_row_nnz=int(np.diff(GT64.indptr).max()),graph_edges=int(graph.nnz//2),
                            max_local_error=float(errs.max()),max_normalization_error=float(np.abs(norms-1).max()),
                            factor_source_step=step,factor_reload_seconds=0.,actual_in_process_coefficient_reuse=(kind=='fixed'))
                        del H64,G64,GT64,graph,errs,norms
                    t=time.perf_counter()
                    op=TimedJacobi(H,chi,B,w,'kahan_hq') if kind=='jacobi' else TimedFSAI(H,chi,B,w,G)
                    c['operator_setup']=time.perf_counter()-t
                    t=time.perf_counter();incoming=np.stack(history) if history else np.empty((0,3000),dtype=np.float32)
                    q0=predict(history,3000) if start=='cubic' else np.zeros(3000,dtype=np.float32);used_steps=history_steps.copy();c['history_predict']=time.perf_counter()-t
                    state={};error=None;t=time.perf_counter()
                    try:q,status,state=ops.run_with_operator(op,q0,state=state,guard=guard)
                    except (ops.core.NumericalBreakdown,FloatingPointError) as exc:
                        q=state.get('last_q',q0).copy();status=dict(status='NUMERICAL_BREAKDOWN');error=repr(exc)
                    c['solve']=time.perf_counter()-t
                    t=time.perf_counter()
                    if start=='cubic' and status['status']=='ONLINE_CANDIDATE_RETURNED':
                        history.append(q.copy());history_steps.append(step);history=history[-4:];history_steps=history_steps[-4:]
                    c['history_commit']=time.perf_counter()-t
                    t=time.perf_counter();arrays=ops.core.arrays(state);arrays.update(ops.factor_trace(op));arrays.update(final_q=q,q_initial=q0,history_incoming=incoming)
                    packed(path/'trace.npz',**arrays);trace_sha=sha(path/'trace.npz');written+=(path/'trace.npz').stat().st_size;evidence_seconds+=time.perf_counter()-t
                    rec=dict(repeat=repeat,arm=arm,step=step,status=status['status'],reason=status.get('reason'),error=error,
                        total_H=op.count['H32_krylov']+op.count['H32_checkpoint'],updates=op.count['completed_updates'],stop=status,
                        history_committed=(start=='cubic' and status['status']=='ONLINE_CANDIDATE_RETURNED'),
                        counts=dict(op.count),checkpoints=state.get('checkpoints',[]),steps=state.get('steps',[]),preconditioners=state.get('preconditioners',[]),
                        endpoint_online=state.get('endpoint_online'),trace_path=(path/'trace.npz').relative_to(out).as_posix(),trace_sha256=trace_sha,
                        factor_path=factor_path,factor_sha256=factor_sha,factor_stats=stats,history_steps=used_steps,
                        components_seconds=c,method_seconds=sum(c.values()),evidence_seconds=evidence_seconds,nested_seconds=dict(op.nested),
                        input_manifest_sha256=frame['manifest_sha256'],reference_reads=0,
                        timing_scope='instrumented host model; nested times overlap; evidence serialization excluded from method')
                    save(path/'result.json',rec);written+=(path/'result.json').stat().st_size
                    frames.append(dict(repeat=repeat,arm=arm,step=step,result_path=(path/'result.json').relative_to(out).as_posix(),result_sha256=sha(path/'result.json')))
                    print(json.dumps(dict(repeat=repeat,arm=arm,step=step,status=rec['status'],H=op.count['H32_krylov']+op.count['H32_checkpoint'],factors=op.count['factor_products'],method_seconds=rec['method_seconds'])),flush=True)
                    if rec['status']!='ONLINE_CANDIDATE_RETURNED':
                        online_failures.append(dict(repeat=repeat,arm=arm,step=step,status=rec['status']));break
                    del arrays,state,q,op,H,z,incoming;op=None
        check_freeze(args.freeze);guard()
    except BaseException as exc:
        fatal=dict(error=repr(exc),traceback=traceback.format_exc())
        if path is not None and state and not (path/'trace.npz').exists():
            try:
                partial=ops.core.arrays(state)
                if op is not None:partial.update(ops.factor_trace(op))
                packed(path/'partial-trace.npz',**partial)
                fatal['partial_trace_path']=(path/'partial-trace.npz').relative_to(out).as_posix()
                fatal['partial_trace_sha256']=sha(path/'partial-trace.npz')
            except BaseException as inner:fatal['partial_capture_error']=repr(inner)
    completed={(f['repeat'],f['arm'],f['step']) for f in frames}
    missing=[dict(repeat=r,arm=a,step=s) for r in range(3) for a in ARMS for s in range(997,1017) if (r,a,s) not in completed]
    terminal=dict(status='COMPLETE_ONLINE_CAMPAIGN' if not missing and not online_failures and fatal is None else 'PARTIAL_OR_FAILED',
        frames=frames,planned=360,record_count=len(frames),uncompleted=missing,online_failures=online_failures,fatal=fatal,reference_reads=0,
        freeze_sha256=sha(args.freeze),wall_seconds=time.perf_counter()-began,process_cpu_seconds=time.process_time()-cpu,
        peak_sampled_rss_bytes=peak,evidence_bytes=written,finished_utc=datetime.now(timezone.utc).isoformat(),native_result=False)
    save(out/'candidates-terminal.json',terminal)
    print(json.dumps({k:terminal[k] for k in ('status','record_count','wall_seconds','fatal')}),flush=True)
    return 0 if terminal['status']=='COMPLETE_ONLINE_CAMPAIGN' else 2

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--freeze',type=Path,required=True);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):raise SystemExit(run(parser.parse_args()))
