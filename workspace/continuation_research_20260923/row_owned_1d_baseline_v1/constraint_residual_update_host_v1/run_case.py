"""One bounded host control; reference-free execution and complete saved traces."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
import argparse,hashlib,importlib.util,json,sys,time,traceback,types
from pathlib import Path
import prepare,derive,adapter
HERE=Path(__file__).resolve().parent
need=prepare.need;identity=prepare.identity
sys.dont_write_bytecode=True

def check(plan):
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():
            need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Frozen '+group+' '+name)
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Frozen local '+name)
    raw=derive.source();need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==plan['derived_core'],'Exact derived core')

def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m

def load(plan,guard):
    for name in ('blocked_model','kahan_model'):module(plan['core_modules'][name+'.py']['path'],name)
    core=types.ModuleType('known_constraint_residual_update_core')
    exec(compile(derive.source(),'known_constraint_residual_update_core.py','exec'),core.__dict__)
    model=module(plan['dependencies']['fullrow_model']['path'],'preserved_fullrow_model')
    core.Ops=adapter.make_ops(core.Ops,model.modeled_spmv,'naive_hp_neumaier_hq',guard)
    return core

def main(expected):
    start=time.monotonic();planpath=HERE/'plan.json'
    need(identity(planpath)['sha256']==expected,'Explicit frozen plan')
    plan=json.loads(planpath.read_bytes());check(plan)
    need(plan['schema']=='frame997-constraint-residual-update-v1' and plan['case_id']==prepare.CASE
        and plan['scientific_attempts_total']==1 and plan['automatic_retry'] is False
        and plan['period']==16 and plan['maxiter']==200 and plan['online_tolerance']==5e-7
        and plan['outer_seconds']==120 and plan['cooperative_seconds']==110,'Exact fixed operation')
    out=HERE/'cases'/prepare.CASE;out.parent.mkdir(exist_ok=True);out.mkdir(exist_ok=False)
    with (out/'intent.json').open('x') as f:json.dump(dict(plan=identity(planpath),runner=identity(Path(__file__)),case_id=prepare.CASE,attempts=1),f,indent=2)
    state={};core=None
    result=dict(status='FAIL_RESIDUAL_UPDATE_CONTROL',case_id=prepare.CASE,scientific_attempts=0,
        cpu_only=True,native_execution=False,native_prediction=False,reference_read_by_solver=False,performance_claimed=False)
    def guard():need(time.monotonic()-start<110,'Cooperative110s within120s watchdog')
    try:
        import numpy as np
        from scipy import sparse
        core=load(plan,guard)
        need(core.ONLINE_TOL==np.float32(5e-7) and core.U32==np.float32(2**-24) and core.PERIOD==16 and core.MAXITER==200,'Unchanged gates')
        h=sparse.load_npz(plan['inputs']['h32_csr.npz']['path'])
        need(h.shape==(3000,3000) and h.nnz==1259670 and h.dtype==np.float32 and h.has_canonical_format and h.has_sorted_indices,'Complete canonical H32')
        with np.load(plan['inputs']['solver-inputs.npz']['path'],allow_pickle=False) as z:v={k:z[k].copy() for k in z.files}
        with np.load(plan['inputs']['permutation.npz']['path'],allow_pickle=False) as z:p=z['new_to_old'].copy();inv=z['old_to_new'].copy()
        need(set(v)=={'chi','B','w'} and all(a.dtype==np.float32 and a.shape==(3000,) for a in v.values()),'Closed solver vectors')
        need(np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inv[p],np.arange(3000)),'Frozen bijection')
        h=h[p,:][:,p].tocsr();h.sort_indices();v={k:a[p].copy() for k,a in v.items()}
        guard();result['scientific_attempts']=1
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            _,stop,state=core.iterate(h,v['chi'],v['B'],v['w'],'csr',maxiter=200,state=state,guard=guard)
        result.update(status=stop['status'],stop=stop);check(plan);guard()
    except BaseException as exc:result.update(status='FAIL_RESIDUAL_UPDATE_CONTROL',error=repr(exc),traceback=traceback.format_exc())
    finally:
        import numpy as np
        arrays=core.arrays(state) if core is not None else {}
        with (out/'vectors.npz').open('xb') as f:np.savez_compressed(f,**arrays)
        result.update(vectors=identity(out/'vectors.npz'),counts=dict(state.get('counts',{})),
            arrays={k:dict(shape=list(v.shape),dtype=str(v.dtype)) for k,v in arrays.items()},
            steps=state.get('steps',[]),checkpoints=state.get('checkpoints',[]),preconditioners=state.get('preconditioners',[]),
            endpoint_online=state.get('endpoint_online'),fullrow_model_calls=getattr(state.get('op'),'fullrow_model_calls',[]),
            prospective_reduction_phases=getattr(state.get('op'),'reduction_phases',[]),
            plan=identity(planpath),runner=identity(Path(__file__)),wall_seconds_operational=time.monotonic()-start,
            independent_audit_required=True,model_scope=plan['model_scope'])
        with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','scientific_attempts','counts','endpoint_online')},indent=2))
    return 0 if result['status']=='ONLINE_CANDIDATE_RETURNED' else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True)
    raise SystemExit(main(p.parse_args().plan_sha256))
