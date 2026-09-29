"""One reference-free105-row cold host control; never imports an audit module."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[key]='1'
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
import types
import prepare

HERE=Path(__file__).resolve().parent
need=prepare.need;identity=prepare.identity
sys.dont_write_bytecode=True


def check(plan):
    for group in ('inputs','core_modules','dependencies'):
        for rec in plan[group].values():need(identity(rec['path'])=={k:rec[k] for k in ('bytes','sha256')},'Exact '+group)
    for name,value in plan['local_files'].items():need(identity(HERE/name)==value,'Exact runner source')


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m


def load(plan,case,guard):
    need(case in prepare.CASES,'Exact arm')
    for name in ('blocked_model','kahan_model'):module(plan['core_modules'][name+'.py']['path'],name)
    if case=='strict_p2':raw=Path(plan['core_modules']['core.py']['path']).read_bytes()
    else:raw=module(plan['dependencies']['derive']['path'],'cho_known_derivation').source()
    need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==plan['core_identity'][case],'Exact recurrence source')
    core=types.ModuleType('cho105_'+case);exec(compile(raw,case+'_core.py','exec'),core.__dict__)
    model=module(plan['dependencies']['fullrow_model']['path'],'cho105_fullrow_model')
    adapter=module(plan['dependencies']['adapter']['path'],'cho105_arithmetic_and_phase_adapter')
    sums=module(plan['dependencies']['native_sum']['path'],'cho105_source_sum')
    # The P2 arm never calls precondition_recenter; the wrapper only records its
    # inherited scalar phases and uses the same Hproduct implementation.
    core.Ops=adapter.make_ops(sums.make_ops(core.Ops),model.modeled_spmv,'naive_hp_neumaier_hq',guard)
    return core


def main(expected,case):
    start=time.monotonic();need(identity(HERE/'plan.json')['sha256']==expected,'Explicit fixed plan')
    p=json.loads((HERE/'plan.json').read_bytes());check(p)
    need(p['cases']==list(prepare.CASES) and case in p['cases'] and p['n']==105 and p['nnz']==4239
         and p['online_tolerance']==5e-7 and p['period']==16 and p['maxiter']==200
         and p['scientific_attempts_total']==2 and p['scientific_attempts_per_case']==1
         and p['outer_seconds']==120 and p['cooperative_seconds']==110 and p['automatic_retry'] is False,'Fixed two-arm operation')
    out=HERE/'cases'/case;out.parent.mkdir(exist_ok=True);out.mkdir(exist_ok=False)
    with (out/'intent.json').open('x') as f:json.dump(dict(plan=identity(HERE/'plan.json'),case_id=case,runner=identity(Path(__file__)),attempts=1),f,indent=2)
    state={};core=None
    result=dict(status='FAIL_CHO105_HOST_CONTROL',case_id=case,scientific_attempts=0,reference_read_by_solver=False,
        native_execution=False,native_prediction=False,performance_claimed=False)
    def guard():need(time.monotonic()-start<110,'110s cooperative control bound')
    try:
        import numpy as np
        from scipy import sparse
        core=load(p,case,guard)
        need(core.ONLINE_TOL==np.float32(5e-7) and core.PERIOD==16 and core.MAXITER==200 and core.U32==np.float32(2**-24),'Unchanged solver gates')
        h=sparse.load_npz(p['inputs']['h32_csr.npz']['path'])
        need(h.shape==(105,105) and h.nnz==4239 and h.dtype==np.float32 and h.has_canonical_format and h.has_sorted_indices,'Complete frozen105 CSR')
        with np.load(p['inputs']['solver-inputs.npz']['path'],allow_pickle=False) as z:v={k:z[k].copy() for k in z.files}
        with np.load(p['inputs']['permutation.npz']['path'],allow_pickle=False) as z:
            need(set(z.files)=={'new_to_old','old_to_new'} and all(np.array_equal(z[k],np.arange(105)) for k in z.files),'Identity atom order')
        need(set(v)=={'chi','B','w'} and all(a.dtype==np.float32 and a.shape==(105,) for a in v.values()),'Only solver vectors')
        guard();result['scientific_attempts']=1
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            _,stop,state=core.iterate(h,v['chi'],v['B'],v['w'],'csr',maxiter=200,state=state,guard=guard)
        result.update(status=stop['status'],stop=stop);check(p);guard()
    except BaseException as exc:result.update(error=repr(exc),traceback=traceback.format_exc())
    finally:
        import numpy as np
        arrays=core.arrays(state) if core is not None else {}
        with (out/'vectors.npz').open('xb') as f:np.savez_compressed(f,**arrays)
        result.update(vectors=identity(out/'vectors.npz'),counts=dict(state.get('counts',{})),
            arrays={k:dict(shape=list(a.shape),dtype=str(a.dtype)) for k,a in arrays.items()},
            steps=state.get('steps',[]),checkpoints=state.get('checkpoints',[]),preconditioners=state.get('preconditioners',[]),
            endpoint_online=state.get('endpoint_online'),fullrow_model_calls=getattr(state.get('op'),'fullrow_model_calls',[]),
            prospective_reduction_phases=getattr(state.get('op'),'reduction_phases',[]),
            plan=identity(HERE/'plan.json'),runner=identity(Path(__file__)),wall_seconds_operational=time.monotonic()-start,
            model_scope=p['model_scope'],independent_saved_audit_required=True)
        with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','case_id','counts','endpoint_online')},indent=2))
    return 0 if result['status']=='ONLINE_CANDIDATE_RETURNED' else 2


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--case-id',choices=prepare.CASES,required=True)
    a=p.parse_args();raise SystemExit(main(a.plan_sha256,a.case_id))
