"""One frozen cold full-row P2 reordered-same-problem CPU case; no reference or native call."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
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
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded source/input')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def check_pins(plan,case):
    for group in ('core_modules','dependencies'):
        for name,pin in plan[group].items():
            need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned '+group+' '+name)
    for name,pin in plan['orderings'][case['ordering_label']]['inputs'].items():
        need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned frame input '+name)
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Pinned local source '+name)

def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value;spec.loader.exec_module(value);return value

def load_numerics(plan,case):
    code=Path(plan['core_modules']['core.py']['path']).parent
    # Explicitly authenticated dependency modules prevent accidental sys.path shadowing.
    for name in ('blocked_model','kahan_model'):module(code/(name+'.py'),name)
    core=module(code/'core.py','directional_preserved_core')
    key='pairwise_model' if case['checkpoint_arm']=='pairwise' else 'fullrow_model'
    model=module(Path(plan['dependencies'][key]['path']),'directional_preserved_model')
    adapter=module(HERE/'adapter.py','directional_solver_adapter')
    return core,model,adapter

def select_case(plan,case_id):
    from prepare import CASES
    need(plan['cases']==list(CASES),'All six prospective ordering cases')
    selected=[case for case in plan['cases'] if case['case_id']==case_id]
    need(len(selected)==1,'One explicit frozen case');return selected[0]

def main(plan_sha,case_id):
    started=time.monotonic();plan_path=HERE/'plan.json'
    need(identity(plan_path)['sha256']==plan_sha,'Explicit frozen plan SHA-256')
    plan=json.loads(plan_path.read_bytes());case=select_case(plan,case_id);check_pins(plan,case)
    frame=plan['orderings'][case['ordering_label']];inputs=frame['inputs']
    need(frame['frame']==case['frame'] and frame['n']==3000,'Exact frame record')
    need(plan['schema']=='frame998-ordering-sensitivity-P2-v1' and plan['ordering_order']==['identity','seed1'] and plan['frame']==998
         and plan['n']==3000 and frame['nnz']>0 and plan['maxiter']==200 and plan['period']==16
         and plan['scientific_attempts_total']==6 and plan['scientific_attempts_per_case']==1
         and plan['outer_seconds']==120 and plan['cooperative_seconds']==110 and plan['automatic_retry'] is False,
         'Fixed single-case per-attempt execution limits')
    output=HERE/'cases'/case_id;output.parent.mkdir(exist_ok=True);output.mkdir(exist_ok=False)
    with (output/'intent.json').open('x') as stream:
        json.dump(dict(case=case,plan=identity(plan_path),runner=identity(Path(__file__)),
            scientific_attempts_max=1,automatic_retry=False,outer_seconds=120,cooperative_seconds=110),stream,indent=2)
    state={};core=None
    result=dict(status='FAIL_ORDERING_SENSITIVITY_CASE',case_id=case_id,case=case,frame=case['frame'],ordering_label=case['ordering_label'],inputs=inputs,zero_start=True,
        scientific_attempts=0,cpu_only=True,native_execution=False,native_prediction=False,
        reference_read_by_candidate=False,compiler_invocations=0,inner_search_passes=2,inner_residual_passes=2,
        independent_audit_required=True,all_intermediates_native_regular_proven=False)
    def guard():
        if time.monotonic()-started>=110:raise TimeoutError('110-second cooperative bound inside 120-second watchdog')
    try:
        import numpy as np
        import scipy
        from scipy import sparse
        core,model,adapter=load_numerics(plan,case)
        need(core.PERIOD==16 and core.MAXITER==200 and core.ONLINE_TOL==np.float32(5e-7)
             and core.U32==np.float32(2**-24),'Unchanged recurrence gates')
        need(plan['online_eta']==1e-6 and plan['parent_online_eta']==5e-7
             and plan['offline_eta']==plan['offline_charge_max']==1e-6
             and plan['neutrality']==2**-24,'Frozen stopping-policy sensitivity only')
        core.ONLINE_TOL=np.float32(1e-6)
        result.update(online_eta=float(core.ONLINE_TOL),stop_policy_sensitivity=True,
            original_online_policy_qualified=False)
        core.Ops=adapter.make_ops(core.Ops,model.modeled_spmv,case['arm'],guard)
        h=sparse.load_npz(inputs['h32_csr.npz']['path'])
        need(h.format=='csr' and h.shape==(3000,3000) and h.dtype==np.float32 and h.nnz==frame['nnz']
             and h.has_sorted_indices and h.has_canonical_format,'Exact represented frame-specific CSR')
        with np.load(inputs['solver-inputs.npz']['path'],allow_pickle=False) as archive:
            vectors={name:archive[name].copy() for name in archive.files}
        with np.load(inputs['permutation.npz']['path'],allow_pickle=False) as archive:
            need(set(archive.files)=={'new_to_old','old_to_new'},'Closed permutation ABI')
            p=archive['new_to_old'].copy();inverse=archive['old_to_new'].copy()
        need(p.shape==inverse.shape==(3000,) and p.dtype==inverse.dtype==np.int64
             and np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),
             'Exact permutation inverse')
        need(set(vectors)=={'chi','B','w'} and all(a.shape==(3000,) and a.dtype==np.float32 for a in vectors.values()),
             'Closed reference-free solver ABI')
        matrix=h[p,:][:,p].tocsr();matrix.sort_indices();vectors={name:value[p].copy() for name,value in vectors.items()}
        guard();result['scientific_attempts']=1;tick=time.monotonic()
        # arm=csr avoids constructing an unused Kahan checkpoint model. Both purposes use the frozen full-row arithmetic policy override.
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            _,stop,state=core.iterate(matrix,vectors['chi'],vectors['B'],vectors['w'],'csr',maxiter=200,state=state,guard=guard)
        result.update(status=stop['status'],stop=stop,solver_host_wall_seconds_operational=time.monotonic()-tick)
        check_pins(plan,case);guard()
        result['environment']=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,threads=1)
    except BaseException as exc:
        result.update(status='FAIL_ORDERING_SENSITIVITY_CASE',error=repr(exc),traceback=traceback.format_exc())
    finally:
        import numpy as np
        arrays=core.arrays(state) if core is not None else {}
        with (output/'vectors.npz').open('xb') as stream:np.savez_compressed(stream,**arrays)
        result.update(arrays={name:dict(shape=list(value.shape),dtype=str(value.dtype)) for name,value in arrays.items()},
            vectors=identity(output/'vectors.npz'),counts=dict(state.get('counts',{})),
            steps=state.get('steps',[]),checkpoints=state.get('checkpoints',[]),preconditioners=state.get('preconditioners',[]),
            endpoint_online=state.get('endpoint_online'),fullrow_model_calls=getattr(state.get('op'),'fullrow_model_calls',[]),
            plan=identity(plan_path),runner=identity(Path(__file__)),
            whole_process_host_wall_seconds_operational=time.monotonic()-started,
            model_scope=plan['model_scope'],performance_claimed=False)
        with (output/'result.json').open('x',encoding='utf-8') as stream:
            json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({name:result.get(name) for name in ('status','case_id','scientific_attempts','counts','endpoint_online')},indent=2))
    return 0 if result['status']=='ONLINE_CANDIDATE_RETURNED' else 2

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);parser.add_argument('--case-id',required=True)
    args=parser.parse_args();raise SystemExit(main(args.plan_sha256,args.case_id))
