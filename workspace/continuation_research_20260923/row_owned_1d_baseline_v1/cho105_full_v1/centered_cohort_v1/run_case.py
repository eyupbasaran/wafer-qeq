"""Exactly one cold centered case. References are never imported or loaded."""
import os
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[n]='1'
import argparse,json,re,sys,time,traceback
from pathlib import Path
import numpy as np
from scipy import sparse
import prepare as p
def plain(v):
    if isinstance(v,np.generic):return v.item()
    if isinstance(v,dict):return {k:plain(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [plain(x) for x in v]
    return v
def save(path,v):
    with path.open('x') as f:json.dump(plain(v),f,indent=2,allow_nan=False)
def archive(path,v):
    with path.open('xb') as f:np.savez_compressed(f,**v)
    return p.identity(path)
def run(expected,case_id):
    start=time.monotonic();plan=p.verify(expected);case=next(c for c in p.CASES if c['case_id']==case_id)
    out=p.HERE/'cases'/case_id;out.parent.mkdir(exist_ok=True);out.mkdir();(out/'events').mkdir()
    save(out/'intent.json',dict(plan=p.identity(p.HERE/'plan.json'),case_id=case_id,attempts=1,runner=p.identity(__file__)))
    events=[];state={};solved={};r=dict(status='FAIL_CENTERED_DEVELOPMENT_CASE',case_id=case_id,frame=case['frame'],scientific_attempts=0,
        reference_read_by_solver=False,native_execution=False,native_prediction=False,performance_claimed=False,held_out=False)
    def guard():p.need(time.monotonic()-start<110,'110-second cooperative bound')
    def emit(kind,label,arrays,meta):
        p.need(re.fullmatch('[A-Za-z0-9_-]+',label) is not None,'Safe event label')
        name=f'{len(events):03d}-{label}.npz';w=archive(out/'events'/name,arrays)
        events.append(dict(index=len(events),kind=kind,label=label,path='events/'+name,identity=w,metadata=plain(meta)));guard()
    try:
        row=plan['frames'][str(case['frame'])];h=sparse.load_npz(p.checked(row['inputs']['h32_csr.npz']))
        p.need(h.shape==(105,105) and h.nnz==row['nnz'] and h.dtype==np.dtype('f4') and h.has_canonical_format,'Entire represented frame')
        with np.load(p.checked(row['inputs']['solver-inputs.npz']),allow_pickle=False) as z:v={n:z[n].copy() for n in z.files}
        with np.load(p.checked(row['inputs']['permutation.npz']),allow_pickle=False) as z:p.need(all(np.array_equal(z[n],np.arange(105)) for n in z.files),'Identity coordinates')
        p.load(p.checked(plan['dependencies']['auxiliary_deriver']),'derive')
        adapter=p.load(p.checked(plan['dependencies']['auxiliary_adapter']),'center_cohort_adapter')
        r['scientific_attempts']=1;solved=adapter.run(h,v,p.centered_kernel(),guard,emit,state)
        r.update({n:plain(w) for n,w in solved.items() if n not in ('s','t','q','events')})
        p.verify(expected);guard()
    except BaseException as exc:r.update(status='FAIL_CENTERED_DEVELOPMENT_CASE',error=repr(exc),traceback=traceback.format_exc())
    finally:
        endpoint={n:np.asarray(solved.get(n,state.get(n))).copy() for n in ('s','t','q') if isinstance(solved.get(n,state.get(n)),np.ndarray)}
        r.update(endpoint=archive(out/'endpoint.npz',endpoint),counts=r.get('counts',state.get('counts',{})),events=events,
            plan=p.identity(p.HERE/'plan.json'),runner=p.identity(__file__),inputs=plan['frames'][str(case['frame'])]['inputs'],
            matrix_nnz=plan['frames'][str(case['frame'])]['nnz'],wall_seconds_operational=time.monotonic()-start)
        save(out/'result.json',r)
    print(json.dumps({k:r.get(k) for k in ('case_id','status','updates','refinement_rounds','error')},indent=2))
    return 0 if r['status']=='FIRST_ACCEPTED' and not r.get('error') else 2
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--plan-sha256',required=True);a.add_argument('--case-id',required=True,choices=[c['case_id'] for c in p.CASES]);x=a.parse_args();raise SystemExit(run(x.plan_sha256,x.case_id))
