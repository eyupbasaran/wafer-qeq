"""Read saved scalar solves; verify residual/count custody and four QEq pairs.

No Krylov solve, direct factorization, parameter search or remote operation.
"""
from pathlib import Path
import hashlib
import json
import math
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;WORKSPACE=ROOT.parents[1]

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda:f.read(1048576),b''):h.update(data)
    return h.hexdigest()

def require(ok,message):
    if not ok:raise ValueError(message)

def main():
    out=HERE/'accuracy-v1';out.mkdir(exist_ok=False)
    result=dict(status='FAIL_SAVED_ACCURACY_AUDIT')
    try:
        source=WORKSPACE/'water3000_source_qualification_20260909/v1'
        hp=source/'validation-v1/source_hessian_csr.npz';vp=source/'validation-v1/source_vectors.npz'
        rp=source/'reference-audit-v1/reference_vectors.npz'
        require(sha(hp)=='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236','Source CSR')
        require(sha(vp)=='48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49','Source vectors')
        require(sha(rp)=='2752b5f70a18ee55aeed15096abf47f8050326cdc5d1a8b8e561f7207c8093ed','Reference vectors')
        h=sparse.load_npz(hp)
        with np.load(vp,allow_pickle=False) as z:a=z['raw_atom_values'].copy()
        with np.load(rp,allow_pickle=False) as z:ref={k:z[k].copy() for k in z.files}
        require(np.array_equal(a[:,6],-a[:,0]) and np.array_equal(a[:,7],-np.ones(3000)),'Raw RHS signs')
        batch=json.loads((ROOT/'evidence-v1/batch.json').read_text())
        analysis=json.loads((ROOT/'analysis-v1/result.json').read_text())
        require(batch['status']=='PASS_ALL_36' and len(batch['cases'])==36,'Fixed case completion')
        cases={};vectors={};max_residual_difference=0.
        for item in batch['cases']:
            folder=ROOT/'evidence-v1'/item['name'];path=folder/'result.json'
            require(sha(path)==item['result_sha256'],'Case JSON custody')
            case=json.loads(path.read_text());require(case['status']=='PASS','Case failed')
            require(sha(folder/'vectors.npz')==case['vectors_sha256'],'Saved iterate custody')
            with np.load(folder/'vectors.npz',allow_pickle=False) as z:v={k:z[k].copy() for k in z.files}
            count=case['iterations']
            require(count==case['krylov_operator_calls']==case['preconditioner_calls']==len(v['p_H_p'])==len(v['r_M_inv_r']),
                    'Per-case operator/preconditioner/update count mismatch')
            require(np.all(v['p_H_p']>0) and np.all(v['r_M_inv_r']>0),'Encountered curvature positivity')
            rhs=0 if case['rhs']=='s' else 1
            residual=a[:,6+rhs]-h@v['solution_original_order']
            difference=float(np.max(np.abs(residual-v['true_residual_original_order'])))
            max_residual_difference=max(max_residual_difference,difference)
            require(difference<=1e-12,'Saved true residual differs')
            relative=float(np.linalg.norm(residual)/np.linalg.norm(a[:,6+rhs]))
            require(relative<=case['rtol'] and abs(relative-case['true_relative_residual'])<=1e-14,'True residual gate')
            cases[item['name']]=case;vectors[item['name']]=v
        pairs=[]
        for order,block in (('identity',1),('strength6_seed',6)):
            for tolerance in (1e-6,1e-8):
                names=[f'{order}_b{block}_tol{tolerance:.0e}_{rhs}'.replace('-','m') for rhs in ('s','t_raw')]
                s,t=[vectors[name]['solution_original_order'] for name in names]
                lam=-math.fsum(s)/math.fsum(t)
                q=s+lam*t
                rs=a[:,6]-h@s;rt=a[:,7]-h@t
                stat=h@q+a[:,0]+lam
                # Hs=-chi-rs, Ht=-1-rt, so stationarity=-rs-lambda*rt.
                relation=float(np.max(np.abs(stat+rs+lam*rt)))
                error=float(np.max(np.abs(q-ref['q_kkt'])))
                reported=next(x for x in analysis['pairs'] if x['ordering']==order and x['block_size']==block and x['rtol']==tolerance)
                require(relation<=1e-10 and abs(error-reported['q_error_reference_max_abs'])<=1e-13,'Charge/error algebra')
                require(abs(math.fsum(q))<=1e-10,'Charge neutrality')
                pairs.append(dict(ordering=order,block_size=block,auxiliary_rtol=tolerance,
                    iterations_s_t=[cases[name]['iterations'] for name in names],
                    q_error_max_abs=error,stationarity_linf=float(np.max(np.abs(stat))),
                    neutrality_abs=abs(math.fsum(q)),residual_relation_max_abs=relation))
        reference_stationarity=h@ref['q_kkt']+a[:,0]+float(ref['lambda_kkt'])
        result.update(status='PASS_SAVED_ACCURACY_AUDIT',cases_verified=36,pairs_spot_checked=pairs,
            maximum_saved_residual_recompute_difference=max_residual_difference,
            reference_stationarity_linf=float(np.max(np.abs(reference_stationarity))),
            reference_method='Preserved independent SuperLU auxiliary and augmented-KKT numerical cross-check; no new factorization.',
            batch_sha256=sha(ROOT/'evidence-v1/batch.json'),analysis_sha256=sha(ROOT/'analysis-v1/result.json'),
            scope='Read saved results and recompute validation products only; no new solve, search or device operation.')
    except Exception as exc:result['error']=repr(exc)
    result['review_script_sha256']=sha(Path(__file__))
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return 0 if result['status'].startswith('PASS') else 1

if __name__=='__main__':raise SystemExit(main())
