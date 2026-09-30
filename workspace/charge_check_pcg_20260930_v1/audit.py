"""Independent scalar-fsum audit of saved PCG transitions and cost counts."""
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
PRIOR=ROOT/'charge_check_correction_20260930_v1'
PIN='e890b72ac3f2a324c9556e50ed5fd3ad8e2d9d8cdeefeae905eefeaaae1f8092'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def arrays(p):
    with np.load(p,allow_pickle=False) as f:return {k:f[k] for k in f.files}
def add(x):return math.fsum(map(float,x))
def dot(x,y):return math.fsum(float(a)*float(b) for a,b in zip(x,y))
def mat(A,x):
    return np.array([math.fsum(float(A.data[k])*float(x[A.indices[k]]) for k in range(int(A.indptr[i]),int(A.indptr[i+1]))) for i in range(A.shape[0])])
def project(x):return x-add(x)/len(x)
def equal(x,y,atol=2e-12,rtol=2e-10):
    assert np.isfinite(x).all() and np.isfinite(y).all()
    assert np.allclose(x,y,atol=atol,rtol=rtol),(np.max(abs(x-y)),np.max(abs(x)))
def counts(k,n,hnnz,gnnz,arm):
    out=dict(H_products=2*k+1,H_coefficient_products=(2*k+1)*hnnz,
        SUM_reductions=7*k+4,scalar_divisions=4*k+2+max(k-1,0),
        square_roots=k+1,MAX_reductions=k+1)
    if k:
        if arm=='jacobi':out.update(Jacobi_diagonal_products=k,Jacobi_scalar_multiplications=k*n)
        else:out.update(G_products=k,GT_products=k,factor_coefficient_products=2*k*gnnz,permutation_gathers=2*k)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.mkdir();start=time.perf_counter();assert sha(PRIOR/'SHA256_MANIFEST.json')==PIN
    for rel,ident in json.loads((PRIOR/'SHA256_MANIFEST.json').read_text())['files'].items():
        assert sha(PRIOR/rel)==ident['sha256'] and (PRIOR/rel).stat().st_size==ident['bytes']
    result=json.loads((HERE/'check-v1/result.json').read_text())
    assert result['checker_sha256']==sha(HERE/'checker.py')
    assert result['protocol_sha256']==sha(HERE/'PROTOCOL.md')
    assert result['reference_loads']==0 and result['certified_bound'] is False
    inp=json.loads((PRIOR/'inputs-v1/manifest.json').read_text())
    assert sha(PRIOR/'inputs-v1/manifest.json')==result['input_manifest_sha256']
    old=json.loads((PRIOR/'audit-v1/result.json').read_text())
    diag=ROOT/'residual_charge_diagnostic_20260930_v1'
    assert sha(diag/'SHA256_MANIFEST.json')==inp['prior_manifest_sha256']
    for rel,ident in json.loads((diag/'SHA256_MANIFEST.json').read_text())['files'].items():assert sha(diag/rel)==ident['sha256']
    out=dict(status='PASS_SAVED_PCG_CORRECTION_AUDIT',certified_bound=False,native_runs=0,
        result_sha256=sha(HERE/'check-v1/result.json'),audit_sha256=sha(Path(__file__)),problems={})
    checked=0;false_accepts=0;armgate={arm:True for arm in ('jacobi','fsai')}
    for name,m in inp['problems'].items():
        f=PRIOR/'inputs-v1'/m['file'];assert sha(f)==m['sha256'];v=arrays(f);n=m['n']
        refs=arrays(diag/'diagnostic-v1'/(name+'-vectors.npz'));ref=refs['q_reference']
        assert np.array_equal(v['q'],np.stack([refs[k] for k in m['ids']]))
        H=sp.csr_matrix((v['H_data'].astype('f8'),v['H_indices'],v['H_indptr']),shape=(n,n))
        G=sp.csr_matrix((v['G_data'].astype('f8'),v['G_indices'],v['G_indptr']),shape=(n,n));GT=G.T.tocsr()
        assert H.nnz==result['problems'][name]['H_nnz'] and G.nnz==result['problems'][name]['G_nnz']
        arms={}
        for arm,data in result['problems'][name]['arms'].items():
            file=HERE/'check-v1'/data['trace_file'];assert sha(file)==data['trace_sha256'];tr=arrays(file)
            def M(x):
                return v['B'].astype('f8')*x if arm=='jacobi' else mat(GT,mat(G,x[v['permutation']]))[v['inverse']]
            rows=[];totalcounts=Counter();assert [r['id'] for r in data['rows']]==m['ids']
            for i,row in enumerate(data['rows']):
                q=v['q'][i];qerror=float(max(abs(q-ref)));prev=None;bounds=[]
                kind=next(x['kind'] for x in old['problems'][name]['fsai']['rows'] if x['id']==row['id'])
                assert len(row['records'])==5
                for k,record in enumerate(row['records']):
                    prefix=f'q{i}_k{k}_';t=tr[prefix+'t'];r=tr[prefix+'recursive_r'];rr=tr[prefix+'true_r']
                    assert record['step']==k
                    if k==0:
                        equal(t,np.full(n,add(q)/n),atol=1e-14)
                        equal(r,rr,atol=0,rtol=0)
                    else:
                        pt,pr,pp,php,pa,prho=prev
                        equal(t,pt+pa*pp,atol=1e-14)
                        equal(r,pr-pa*php,atol=1e-14)
                    expected_r=project(mat(H,q-t)+v['chi'].astype('f8'));equal(rr,expected_r)
                    norm=math.sqrt(dot(expected_r,expected_r));s=add(q-t)
                    bound=float(max(abs(t)))+m['C']*norm+m['zmax']*abs(s)
                    assert math.isclose(bound,record['bound'],rel_tol=2e-6,abs_tol=2e-12)
                    assert (bound<=1e-6)==record['provisional_charge_pass']==(record['bound']<=1e-6)
                    assert qerror<=bound+2e-12
                    assert record['counts']==counts(k,n,H.nnz,G.nnz,arm)
                    false_accepts+=int(record['provisional_charge_pass'] and qerror>1e-6)
                    bounds.append(bound);checked+=1
                    if k<4:
                        z=tr[prefix+'z'];pvec=tr[prefix+'p'];hp=tr[prefix+'Ap'];rho,beta,curv,alpha=tr[prefix+'scalars']
                        equal(z,project(M(r)),atol=1e-14)
                        assert math.isclose(rho,dot(r,z),rel_tol=2e-12) and rho>0
                        if k==0:assert beta==0;equal(pvec,z,atol=0,rtol=0)
                        else:
                            assert math.isclose(beta,rho/prho,rel_tol=2e-12)
                            equal(pvec,z+beta*pp,atol=1e-14)
                        equal(hp,project(mat(H,pvec)),atol=1e-14)
                        assert math.isclose(curv,dot(pvec,hp),rel_tol=2e-12) and curv>0
                        assert math.isclose(alpha,rho/curv,rel_tol=2e-12)
                        prev=(t,r,pvec,hp,alpha,rho)
                assert row['counts']==counts(4,n,H.nnz,G.nnz,arm);totalcounts.update(row['counts'])
                first=next((k for k,b in enumerate(bounds) if b<=1e-6),None)
                real=kind=='actual_native_endpoint'
                armgate[arm]&=bool(bounds[2]<=1e-6) if real else all(b>1e-6 for b in bounds)
                rows.append(dict(id=row['id'],kind=kind,actual_saved_reference_error=qerror,
                    independently_recomputed_bounds=bounds,first_provisional_pass=first,
                    first_pass_H_products=None if first is None else 2*first+1))
            assert dict(totalcounts)==data['total_vector_counts']
            arms[arm]=dict(rows=rows,total_vector_counts=dict(totalcounts))
        out['problems'][name]=arms
    assert checked==150
    out.update(states_checked=checked,false_provisional_accepts=false_accepts,
        primary_equal_five_H_gate=armgate,wall_seconds_not_performance=time.perf_counter()-start)
    with (a.output/'result.json').open('x') as f:json.dump(out,f,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps({k:v for k,v in out.items() if k!='problems'},indent=2))

if __name__=='__main__':main()
