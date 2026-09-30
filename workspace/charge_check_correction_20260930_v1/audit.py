"""Separate saved-trajectory audit, using scalar fsum rather than sparse BLAS."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import time
import numpy as np
import scipy.sparse as sp

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
PIN='d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def arrays(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}


def total(x):return math.fsum(map(float,x))


def product(H,x):
    return np.array([math.fsum(float(H.data[k])*float(x[H.indices[k]]) for k in range(int(H.indptr[i]),int(H.indptr[i+1]))) for i in range(H.shape[0])])


def norm(x):return math.sqrt(math.fsum(float(v)*float(v) for v in x))


def counts(k,n,hnnz,gnnz,arm):
    result=dict(H_products=k+1,H_coefficient_products=(k+1)*hnnz,SUM_reductions=4*k+3,
                scalar_divisions=2*k+1,square_roots=k+1,MAX_reductions=k+1)
    if k:
        if arm=='jacobi':result.update(Jacobi_diagonal_products=k,Jacobi_scalar_multiplications=k*n)
        else:result.update(G_products=k,GT_products=k,factor_coefficient_products=2*k*gnnz,permutation_gathers=2*k)
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();a.output.mkdir();started=time.perf_counter()
    inputs=HERE/'inputs-v1';capture=HERE/'check-v1'
    assert sha(inputs/'manifest.json')==PIN
    m=json.loads((inputs/'manifest.json').read_text())
    result=json.loads((capture/'result.json').read_text())
    assert result['input_manifest_sha256']==PIN
    assert result['checker_sha256']==sha(HERE/'checker.py')
    assert m['protocol_sha256']==sha(HERE/'PROTOCOL.md')
    prior=ROOT/'residual_charge_diagnostic_20260930_v1'
    assert sha(prior/'SHA256_MANIFEST.json')==m['prior_manifest_sha256']
    pmanifest=json.loads((prior/'SHA256_MANIFEST.json').read_text())
    for rel,pin in pmanifest['files'].items():assert sha(prior/rel)==pin['sha256']
    previous=json.loads((prior/'diagnostic-v1/result.json').read_text())
    output=dict(status='PASS_SAVED_CORRECTION_AUDIT',certified_bound=False,new_native_science=False,
                result_sha256=sha(capture/'result.json'),audit_sha256=sha(Path(__file__)),problems={})
    all_fsai=True;false_accepts=0;states=0
    for name,p in m['problems'].items():
        assert sha(inputs/p['file'])==p['sha256'];v=arrays(inputs/p['file']);n=p['n']
        assert sorted(v)==p['arrays'] and not any('reference' in k for k in v)
        assert p['C']==previous['problems'][name]['C_2_to_inf'] and p['zmax']==previous['problems'][name]['z_max_abs']
        source=arrays(prior/'diagnostic-v1'/(name+'-vectors.npz'));ref=source['q_reference']
        assert np.array_equal(v['q'],np.stack([source[k] for k in p['ids']]))
        H=sp.csr_matrix((v['H_data'].astype('f8'),v['H_indices'],v['H_indptr']),shape=(n,n))
        G=sp.csr_matrix((v['G_data'].astype('f8'),v['G_indices'],v['G_indptr']),shape=(n,n));GT=G.T.tocsr()
        assert H.nnz==result['problems'][name]['H_nnz'] and G.nnz==result['problems'][name]['G_nnz']
        perm=v['permutation'];inv=v['inverse'];assert np.array_equal(inv[perm],np.arange(n))
        chi=v['chi'].astype('f8');B=v['B'].astype('f8');outarms={}
        for arm,details in result['problems'][name]['arms'].items():
            assert arm in ('jacobi','fsai')
            trace=capture/details['trace_file'];assert sha(trace)==details['trace_sha256'];tdata=arrays(trace)
            def M(x):
                return B*x if arm=='jacobi' else product(GT,product(G,x[perm]))[inv]
            u=M(np.ones(n));d=total(u)
            assert np.allclose(u,tdata['u'],rtol=1e-12,atol=1e-15)
            assert math.isclose(d,float(tdata['d']),rel_tol=1e-12)
            setup={'SUM_reductions':1}
            if arm=='jacobi':setup.update(Jacobi_diagonal_products=1,Jacobi_scalar_multiplications=n)
            else:setup.update(G_products=1,GT_products=1,factor_coefficient_products=2*G.nnz,permutation_gathers=2)
            assert details['setup_counts']==setup
            totals=Counter();rows=[]
            assert [r['id'] for r in details['rows']]==p['ids']
            for i,row in enumerate(details['rows']):
                q=v['q'][i];actual=max(abs(q-ref));prev=None;rowbounds=[]
                kind=next(r['kind'] for r in previous['problems'][name]['rows'] if r['id']==row['id'])
                assert len(row['records'])==5
                for k,record in enumerate(row['records']):
                    assert record['step']==k
                    t=tdata[f'q{i}_k{k}_t'];r=tdata[f'q{i}_k{k}_r']
                    assert t.shape==r.shape==(n,) and np.isfinite(t).all() and np.isfinite(r).all()
                    if k==0:assert not np.any(t)
                    else:
                        oldt,oldr,olds=prev
                        mr=M(oldr);expected=oldt+mr+u*((olds-total(mr))/d)
                        assert np.max(np.abs(t-expected))<1e-13
                    left=q-t;g=product(H,left)+chi;expected_r=g-total(g)/n
                    assert np.max(np.abs(r-expected_r))<2e-12
                    s=total(left);rn=norm(expected_r);ma=max(abs(t));bound=ma+p['C']*rn+p['zmax']*abs(s)
                    assert math.isclose(s,record['remainder_charge_sum'],rel_tol=1e-6,abs_tol=2e-13)
                    assert math.isclose(bound,record['bound'],rel_tol=2e-6,abs_tol=2e-12)
                    # A small floating-point allowance is only an audit agreement tolerance,
                    # never substituted into the candidate's 1e-6 threshold.
                    assert record['provisional_charge_pass']==(record['bound']<=1e-6)
                    assert (bound<=1e-6)==record['provisional_charge_pass']
                    assert actual<=bound+2e-12
                    assert record['counts']==counts(k,n,H.nnz,G.nnz,arm)
                    false_accepts+=int(record['provisional_charge_pass'] and actual>1e-6)
                    rowbounds.append(bound);prev=(t,r,s);states+=1
                assert row['counts']==counts(4,n,H.nnz,G.nnz,arm);totals.update(row['counts'])
                first=next((k for k,b in enumerate(rowbounds) if b<=1e-6),None)
                if arm=='fsai' and kind=='actual_native_endpoint':all_fsai&=first is not None
                rows.append(dict(id=row['id'],kind=kind,actual_saved_reference_error=float(actual),
                                 independently_recomputed_bounds=rowbounds,first_provisional_pass=first))
            assert dict(totals)==details['total_vector_counts']
            outarms[arm]=dict(rows=rows,setup_counts=setup,total_vector_counts=dict(totals))
        output['problems'][name]=outarms
    assert states==150
    output.update(states_checked=states,false_provisional_accepts=false_accepts,
                  primary_fsai_feasibility_gate=bool(all_fsai and false_accepts==0),
                  wall_seconds_not_performance=time.perf_counter()-started)
    with (a.output/'result.json').open('x') as stream:json.dump(output,stream,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps({k:v for k,v in output.items() if k!='problems'},indent=2))


if __name__=='__main__':main()
