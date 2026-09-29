"""One cold reference-free auxiliary case, complete ordered raw events retained."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,json,re,time,traceback
from pathlib import Path
import numpy as np
from scipy import sparse
import prepare,adapter
HERE=Path(__file__).resolve().parent
need=prepare.need
def plain(v):
    if isinstance(v,np.generic):return v.item()
    if isinstance(v,dict):return {k:plain(x) for k,x in v.items()}
    if isinstance(v,(tuple,list)):return [plain(x) for x in v]
    return v
def save(path,v):
    with path.open('x') as f:json.dump(plain(v),f,indent=2,allow_nan=False)
def arrays(path,v):
    need(all(isinstance(a,np.ndarray) and not a.dtype.hasobject for a in v.values()),'Typed arrays')
    with path.open('xb') as f:np.savez_compressed(f,**v)
    return dict(arrays_file=path.name,arrays_sha256=prepare.identity(path)['sha256'],array_inventory={k:dict(shape=list(a.shape),dtype=str(a.dtype)) for k,a in v.items()})
def check(p):
    need(p['schema']=='cho105-reliable-auxiliary-one-cold-case-v1' and p['cases']==[prepare.CASE]
        and p['maximum_updates_per_rhs']==400 and p['maximum_refinement_rounds']==8 and p['online_tolerance']==5e-7
        and p['initial_inner_tolerance']==1e-6 and p['rho_correction_fraction']==.01
        and p['cooperative_seconds']==110 and p['outer_seconds']==120 and p['scientific_attempts_total']==1
        and p['cold_start'] is True and p['automatic_retry'] is False,'Fixed one-case policy')
    for group in ('inputs','dependencies'):
        for row in p[group].values():prepare.checked(row)
    for n,w in p['local_files'].items():need(prepare.identity(HERE/n)==w,'Frozen source '+n)
    prepare.checked(p['candidate']);prepare.checked(p['kernel'])
def main(expected):
    start=time.monotonic();need(prepare.identity(HERE/'plan.json')['sha256']==expected,'Exact plan')
    p=json.loads((HERE/'plan.json').read_bytes());check(p)
    out=HERE/'cases'/prepare.CASE;out.parent.mkdir(exist_ok=True);out.mkdir();(out/'events').mkdir()
    save(out/'intent.json',dict(plan=prepare.identity(HERE/'plan.json'),runner=prepare.identity(__file__),case_id=prepare.CASE,attempts=1))
    result=dict(status='FAIL_CHO_AUXILIARY_CASE',case_id=prepare.CASE,scientific_attempts=0,event_receipts=[],reference_read_by_solver=False,native_execution=False,native_prediction=False,performance_claimed=False)
    state={};solved={}
    def guard():need(time.monotonic()-start<110,'110s cooperative limit')
    def emit(kind,label,values,meta):
        need(re.fullmatch('[A-Za-z0-9_-]+',label) is not None and kind in ('prediction','solve','residual','commit','check'),'Safe event')
        i=len(result['event_receipts']);stem=f'{i:03d}-{label}';f=out/'events'/(stem+'.npz')
        spec=arrays(f,values);record=dict(index=i,kind=kind,label=label,**spec,metadata=plain(meta));m=out/'events'/(stem+'.json');save(m,record)
        result['event_receipts'].append(dict(index=i,kind=kind,label=label,arrays_file='events/'+f.name,arrays_sha256=spec['arrays_sha256'],metadata_file='events/'+m.name,metadata_sha256=prepare.identity(m)['sha256']));guard()
    try:
        h=sparse.load_npz(p['inputs']['h32_csr.npz']['path'])
        need(h.shape==(105,105) and h.nnz==4239 and h.has_canonical_format and h.has_sorted_indices,'Complete105 CSR')
        with np.load(p['inputs']['solver-inputs.npz']['path'],allow_pickle=False) as z:v={k:z[k].copy() for k in z.files}
        with np.load(p['inputs']['permutation.npz']['path'],allow_pickle=False) as z:
            need(set(z.files)=={'new_to_old','old_to_new'} and all(np.array_equal(z[n],np.arange(105)) for n in z.files),'Identity coordinates')
        result['scientific_attempts']=1;guard()
        solved=adapter.run(h,v,Path(p['kernel']['path']).read_bytes(),guard,emit,state)
        for name,value in solved.items():
            if name not in ('s','t','q','events'):result[name]=plain(value)
        result['kernel_events']=plain(solved['events']);check(p);guard()
    except BaseException as exc:
        result.update(status='FAIL_CHO_AUXILIARY_CASE',error=repr(exc),traceback=traceback.format_exc())
    finally:
        end={k:np.asarray(state[k]).copy() for k in ('s','t','q') if isinstance(state.get(k),np.ndarray)}
        result['endpoint_arrays']=arrays(out/'endpoint.npz',end)
        partial={}
        def split(x):
            if isinstance(x,np.ndarray):
                key='a'+str(len(partial));partial[key]=x;return dict(saved_array=key)
            if isinstance(x,dict):return {k:split(v) for k,v in x.items()}
            if isinstance(x,(list,tuple)):return [split(v) for v in x]
            return plain(x)
        state_meta=split(state);spec=arrays(out/'partial-state.npz',partial);save(out/'partial-state.json',dict(state=state_meta,**spec))
        result.update(plan=prepare.identity(HERE/'plan.json'),runner=prepare.identity(__file__),wall_seconds_operational=time.monotonic()-start,
            partial_state=prepare.pin(out/'partial-state.json'),counts=result.get('counts',state.get('counts',{})),independent_saved_audit_required=True)
        save(out/'result.json',result)
    print(json.dumps(dict(status=result['status'],updates=result.get('updates'),counts=result.get('counts')),indent=2))
    return 0 if result['status']=='FIRST_ACCEPTED' and not result.get('error') else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);a=p.parse_args();raise SystemExit(main(a.plan_sha256))
