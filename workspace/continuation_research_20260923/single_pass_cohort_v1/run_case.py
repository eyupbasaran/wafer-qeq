"""One fixed temporal CPU case; no reference input, SDK, network, or retry."""
import os
for _k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[_k]='1'
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
CASE_ORDER=tuple(f'frame-{f}-{a}' for f in (998,1004,1010,1016) for a in ('baseline','candidate'))

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular bounded file')
    need(path.stat().st_size<=128*1024**2,'Bounded file size')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def load_plan(plan_sha):
    need(identity(HERE/'plan.json')['sha256']==plan_sha,'Reviewed fixed plan')
    plan=json.loads((HERE/'plan.json').read_text())
    need(plan['schema']=='single-pass-inner-cohort-v1' and tuple(plan['case_order'])==CASE_ORDER
        and tuple(c['case_id'] for c in plan['cases'])==CASE_ORDER and plan['scientific_attempts_max']==8
        and plan['arm']=='kahan_hq' and plan['maxiter']==200 and plan['period']==16
        and plan['outer_seconds']==120 and plan['cooperative_seconds']==110 and plan['batch_seconds']==960
        and plan['zero_start_each_case'] is True and plan['frame997_rerun'] is False,'Fixed cohort contract')
    return plan

def get_case(plan,case_id):
    need(case_id in CASE_ORDER,'Fixed case ID')
    case=next(c for c in plan['cases'] if c['case_id']==case_id)
    need(case['case_id']==f"frame-{case['frame']}-{case['variant']}" and case['n']==3000
        and case['inner_passes']==(2 if case['variant']=='baseline' else 1)
        and case['output']=='cases-v1/'+case_id and case['capture']=='captures-v1/'+case_id,'Case contract')
    return case

def check_pins(plan,case):
    for name,pin in plan['modules'][case['variant']].items():need(identity(HERE/'code-v1'/case['variant']/name)==pin,'Frozen module '+name)
    need(set(case['inputs'])=={'h32_csr.npz','solver-inputs.npz','permutation.npz'},'Closed solver inputs')
    for name,pin in case['inputs'].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Frozen input '+name)
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Frozen local source '+name)

def main(plan_sha,case_id):
    started=time.monotonic();plan=load_plan(plan_sha);case=get_case(plan,case_id);check_pins(plan,case)
    output=HERE/case['output'];output.parent.mkdir(exist_ok=True);output.mkdir(exist_ok=False);state={};core=None
    result=dict(status='FAIL_COHORT_CASE',case_id=case_id,frame=case['frame'],variant=case['variant'],
        scientific_attempts=0,cpu_only=True,native_execution=False,native_iteration_prediction=False,
        reference_read_by_candidate=False,compiler_invocations=0,zero_start=True,
        inner_search_passes=case['inner_passes'],inner_residual_passes=case['inner_passes'])
    def guard():
        if time.monotonic()-started>=110:raise TimeoutError('Cooperative110s within outer120s; no retry')
    try:
        import numpy as np
        import scipy
        from scipy import sparse
        sys.path.insert(0,str(HERE/'code-v1'/case['variant']))
        import core
        need(core.PERIOD==16 and core.MAXITER==200 and core.ONLINE_TOL==np.float32(5e-7)
            and core.U32==np.float32(2**-24),'Unchanged online gates')
        h=sparse.load_npz(case['inputs']['h32_csr.npz']['path'])
        need(h.format=='csr' and h.shape==(3000,3000) and h.dtype==np.float32 and h.nnz==case['nnz']
            and h.has_sorted_indices and h.has_canonical_format and np.all(np.isfinite(h.data)),'Frozen represented frame H32')
        with np.load(case['inputs']['solver-inputs.npz']['path'],allow_pickle=False) as z:v={k:z[k].copy() for k in z.files}
        with np.load(case['inputs']['permutation.npz']['path'],allow_pickle=False) as z:
            need(set(z.files)=={'new_to_old','old_to_new'},'Closed permutation ABI')
            p=z['new_to_old'].copy();inverse=z['old_to_new'].copy()
        need(p.shape==inverse.shape==(3000,) and p.dtype==inverse.dtype==np.int64
            and np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),'Exact permutation')
        need(set(v)=={'chi','B','w'} and all(a.shape==(3000,) and a.dtype==np.float32
            and np.all(np.isfinite(a)) for a in v.values()),'Closed solver input ABI')
        matrix=h[p,:][:,p].tocsr();matrix.sort_indices();v={k:a[p].copy() for k,a in v.items()}
        guard();result['scientific_attempts']=1;tick=time.monotonic()
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            _,stop,state=core.iterate(matrix,v['chi'],v['B'],v['w'],'kahan_hq',maxiter=200,state=state,guard=guard)
        result.update(status=stop['status'],stop=stop,solver_host_wall_seconds_operational=time.monotonic()-tick)
        result['checkpoint_model']=state['op'].kahan.stats
        check_pins(plan,case);guard()
        result['environment']=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,threads=1)
    except BaseException as exc:
        result.update(status='FAIL_COHORT_CASE',error=repr(exc),traceback=traceback.format_exc())
    finally:
        if core is not None:
            import numpy as np
            arrays=core.arrays(state)
            with (output/'vectors.npz').open('xb') as f:np.savez_compressed(f,**arrays)
            result.update(arrays={k:dict(shape=list(a.shape),dtype=str(a.dtype)) for k,a in arrays.items()},vectors=identity(output/'vectors.npz'))
        result.update(counts=dict(state.get('counts',{})),checkpoints=state.get('checkpoints',[]),steps=state.get('steps',[]),
            preconditioners=state.get('preconditioners',[]),endpoint_online=state.get('endpoint_online'),
            plan=identity(HERE/'plan.json'),runner=identity(Path(__file__)),inputs=case['inputs'],
            whole_process_host_wall_seconds_operational=time.monotonic()-started,
            all_intermediates_native_regular_proven=False,independent_audit_required=True)
        with (output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:result.get(k) for k in ('case_id','status','scientific_attempts','counts','endpoint_online')},indent=2))
    return 0 if result['status']=='ONLINE_CANDIDATE_RETURNED' else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--case',required=True,choices=CASE_ORDER)
    a=p.parse_args();raise SystemExit(main(a.plan_sha256,a.case))
