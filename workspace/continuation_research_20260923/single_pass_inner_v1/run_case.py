"""One prospective frame997 CPU case. No references, SDK, network, or retries."""
import os
for _k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[_k]='1'
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular bounded input')
    need(path.stat().st_size<=128*1024**2,'Bounded file size')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def check_pins(plan):
    for name,pin in plan['candidate_modules'].items():need(identity(HERE/'candidate-v1/code'/name)==pin,'Candidate module '+name)
    for name,pin in plan['inputs'].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Frozen input '+name)
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Frozen local source '+name)

def main(plan_sha):
    started=time.monotonic();need(identity(HERE/'plan.json')['sha256']==plan_sha,'Reviewed prospective plan')
    plan=json.loads((HERE/'plan.json').read_text());check_pins(plan)
    need(plan['schema']=='frame997-single-pass-inner-ablation-v1' and plan['frame']==997
        and plan['n']==3000 and plan['nnz']==1259670 and plan['maxiter']==200
        and plan['period']==16 and plan['scientific_attempts']==1 and plan['arm']=='kahan_hq'
        and plan['outer_seconds']==120 and plan['cooperative_seconds']==115,'Fixed one-case limits')
    output=HERE/'case-v1';output.mkdir(exist_ok=False);state={};core=None
    result=dict(status='FAIL_SINGLE_PASS_INNER_CASE',scientific_attempts=0,cpu_only=True,
        native_execution=False,native_iteration_prediction=False,reference_read_by_candidate=False,
        compiler_invocations=0,inner_search_passes=1,inner_residual_passes=1)
    def guard():
        if time.monotonic()-started>=115:raise TimeoutError('Cooperative115s within required outer120s')
    try:
        import numpy as np
        import scipy
        from scipy import sparse
        sys.path.insert(0,str(HERE/'candidate-v1/code'))
        import core
        need(core.PERIOD==16 and core.MAXITER==200 and core.ONLINE_TOL==np.float32(5e-7)
            and core.U32==np.float32(2**-24),'Unchanged online gates')
        h=sparse.load_npz(plan['inputs']['h32_csr.npz']['path'])
        need(h.format=='csr' and h.shape==(3000,3000) and h.dtype==np.float32 and h.nnz==1259670
            and h.has_sorted_indices and h.has_canonical_format,'Frozen represented frame997 H32')
        with np.load(plan['inputs']['solver-inputs.npz']['path'],allow_pickle=False) as z:v={k:z[k].copy() for k in z.files}
        with np.load(plan['inputs']['permutation.npz']['path'],allow_pickle=False) as z:
            need(set(z.files)=={'new_to_old','old_to_new'},'Closed permutation ABI')
            p=z['new_to_old'].copy();inverse=z['old_to_new'].copy()
        need(p.shape==inverse.shape==(3000,) and p.dtype==inverse.dtype==np.int64
            and np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),'Exact permutation')
        need(set(v)=={'chi','B','w'} and all(a.shape==(3000,) and a.dtype==np.float32 for a in v.values()),'Closed solver input ABI')
        matrix=h[p,:][:,p].tocsr();matrix.sort_indices();v={k:a[p].copy() for k,a in v.items()}
        guard();result['scientific_attempts']=1;tick=time.monotonic()
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            _,stop,state=core.iterate(matrix,v['chi'],v['B'],v['w'],'kahan_hq',maxiter=200,state=state,guard=guard)
        result.update(status=stop['status'],stop=stop,solver_host_wall_seconds_operational=time.monotonic()-tick)
        result['checkpoint_model']=state['op'].kahan.stats
        check_pins(plan);guard()
        result['environment']=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,threads=1)
    except BaseException as exc:
        result.update(status='FAIL_SINGLE_PASS_INNER_CASE',error=repr(exc),traceback=traceback.format_exc())
    finally:
        if core is not None:
            import numpy as np
            arrays=core.arrays(state)
            with (output/'vectors.npz').open('xb') as f:np.savez_compressed(f,**arrays)
            result.update(arrays={k:dict(shape=list(a.shape),dtype=str(a.dtype)) for k,a in arrays.items()},
                vectors=identity(output/'vectors.npz'))
        result.update(counts=dict(state.get('counts',{})),checkpoints=state.get('checkpoints',[]),
            steps=state.get('steps',[]),preconditioners=state.get('preconditioners',[]),
            endpoint_online=state.get('endpoint_online'),plan=identity(HERE/'plan.json'),runner=identity(Path(__file__)),
            whole_process_host_wall_seconds_operational=time.monotonic()-started,
            all_intermediates_native_regular_proven=False,independent_audit_required=True)
        with (output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:result.get(k) for k in ('status','scientific_attempts','counts','endpoint_online')},indent=2))
    return 0 if result['status']=='ONLINE_CANDIDATE_RETURNED' else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);a=p.parse_args();raise SystemExit(main(a.plan_sha256))
