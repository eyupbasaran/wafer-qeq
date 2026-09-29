"""One separately bounded preparation of six references; no solver trajectory."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,json,time,traceback
from pathlib import Path
import numpy as np
from scipy import sparse
import prepare,data
HERE=prepare.HERE;need=prepare.need

def archive(path):
    with np.load(path,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}

def system(plan,audit,frame):
    p=plan['frames'][str(frame)];h=sparse.load_npz(prepare.checked(p['inputs']['h32_csr.npz']))
    v=archive(prepare.checked(p['inputs']['solver-inputs.npz']));src=archive(prepare.checked(audit['frames'][str(frame)]['source_system']))
    need(h.shape==(105,105) and h.nnz==p['nnz'] and h.dtype==np.dtype('f4') and h.has_canonical_format and h.has_sorted_indices,'Complete frame CSR')
    need(set(src)=={'h64','chi64'} and src['h64'].dtype==src['chi64'].dtype==np.dtype('f8') and src['h64'].shape==(105,105) and src['chi64'].shape==(105,),'Original source system')
    need(np.array_equal(h.toarray().view('u4'),src['h64'].astype('f4').view('u4')) and np.array_equal(v['chi'].view('u4'),src['chi64'].astype('f4').view('u4')),'Source cast is every stored word')
    return h,v,src

def main(expected):
    start=time.monotonic();p=prepare.verify(expected);a=json.loads((HERE/'audit-inputs.json').read_bytes())
    need(prepare.identity(HERE/'audit-inputs.json')==p['audit_inputs_identity'],'Separate frozen reference contract')
    need(a['reference_calls']==6 and a['factorization_count']==12 and a['solve_call_count']==12 and a['scalar_rhs_count']==18,'Fixed reference workload')
    out=HERE/'reference-v1';out.mkdir(exist_ok=False)
    result=dict(status='FAIL_ADDITIONAL_CHO_REFERENCES',plan=prepare.identity(HERE/'plan.json'),audit_inputs=prepare.identity(HERE/'audit-inputs.json'),
        runner=prepare.identity(__file__),frames={},scientific_attempts=1,solver_trajectories=0,native_execution=False)
    def guard():need(time.monotonic()-start<110,'110s cooperative reference bound')
    try:
        ref=data.load(prepare.checked(a['reference_module']),prepare.REF_SHA,'additional_cho_reference')
        for frame in prepare.FRAMES:
            h,v,src=system(p,a,frame);d=out/f'frame-{frame}';d.mkdir();row={};result['frames'][str(frame)]=row
            for name,matrix,chi in [('represented',h.astype('f8'),v['chi'].astype('f8')),('source',sparse.csr_matrix(src['h64']),src['chi64'])]:
                guard();chol=np.linalg.cholesky(matrix.toarray());counts={};state={};row[name]=dict(counts=counts,SPD=dict(cholesky_pass=True,minimum_cholesky_diagonal=float(np.diag(chol).min())))
                try:
                    arrays,metrics,gates=ref.compute_reference(matrix,chi,state=state,counts=counts,guard=guard)
                    need(all(gates.values()) and metrics['lambda_plus_u_abs']<=1e-10*max(1.,abs(float(arrays['lambda_kkt']))),'Every qualified reference gate')
                    row[name].update(metrics=metrics,gates=gates)
                finally:
                    with(d/(name+'-reference.npz')).open('xb') as f:np.savez_compressed(f,**state)
        prepare.verify(expected);guard();result['status']='PASS_SIX_COMPLETE_CHO_REFERENCES'
    except BaseException as exc:result.update(status='FAIL_ADDITIONAL_CHO_REFERENCES',error=repr(exc),traceback=traceback.format_exc())
    finally:
        result['outputs']={x.relative_to(out).as_posix():prepare.identity(x) for x in out.rglob('*') if x.is_file()}
        result['wall_seconds_operational']=time.monotonic()-start
        with(out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return 0 if result['status']=='PASS_SIX_COMPLETE_CHO_REFERENCES' else 2
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--plan-sha256',required=True);x=a.parse_args();raise SystemExit(main(x.plan_sha256))
