"""Four fixed projected PCG correction updates; candidate has no reference input."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time
import numpy as np
import scipy.sparse as sp

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/'charge_check_correction_20260930_v1'
PIN='e890b72ac3f2a324c9556e50ed5fd3ad8e2d9d8cdeefeae905eefeaaae1f8092'
INPUT_PIN='d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589'
KEYS={'H_data','H_indices','H_indptr','chi','B','G_data','G_indices','G_indptr','permutation','inverse','q'}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path)
    a=ap.parse_args();a.output.mkdir();start=time.perf_counter()
    # Only pin predecessor manifest here, never open its reference-reading audit.
    assert sha(PRIOR/'SHA256_MANIFEST.json')==PIN
    assert sha(PRIOR/'inputs-v1/manifest.json')==INPUT_PIN
    manifest=json.loads((PRIOR/'inputs-v1/manifest.json').read_text())
    out=dict(status='COMPLETE_PROVISIONAL_PCG_CORRECTION',certified_bound=False,
        reference_loads=0,native_runs=0,checker_sha256=sha(Path(__file__)),
        protocol_sha256=sha(HERE/'PROTOCOL.md'),input_manifest_sha256=INPUT_PIN,problems={})
    for name,meta in manifest['problems'].items():
        begin=time.perf_counter();file=PRIOR/'inputs-v1'/meta['file'];assert sha(file)==meta['sha256']
        with np.load(file,allow_pickle=False) as z:
            assert set(z.files)==KEYS;v={k:z[k].copy() for k in z.files}
        n=meta['n'];H=sp.csr_matrix((v['H_data'].astype('f8'),v['H_indices'],v['H_indptr']),shape=(n,n))
        G=sp.csr_matrix((v['G_data'].astype('f8'),v['G_indices'],v['G_indptr']),shape=(n,n));GT=G.T.tocsr()
        B=v['B'].astype('f8');chi=v['chi'].astype('f8');arms={}
        for arm in ('jacobi','fsai'):
            arrays={};rows=[];totals=Counter()
            for i,q in enumerate(v['q']):
                c=Counter();records=[];qstart=time.perf_counter()
                def total(x):c['SUM_reductions']+=1;return float(np.sum(x))
                def dot(x,y):c['SUM_reductions']+=1;return float(np.dot(x,y))
                def divide(x,y):c['scalar_divisions']+=1;return x/y
                def project(x):return x-divide(total(x),n)
                def h(x):
                    c['H_products']+=1;c['H_coefficient_products']+=H.nnz;return H@x
                def m(x):
                    if arm=='jacobi':
                        c['Jacobi_diagonal_products']+=1;c['Jacobi_scalar_multiplications']+=n;return B*x
                    c['G_products']+=1;c['GT_products']+=1;c['factor_coefficient_products']+=2*G.nnz
                    c['permutation_gathers']+=2
                    return (GT@(G@x[v['permutation']]))[v['inverse']]
                t=np.full(n,divide(total(q),n));r=None;p=None;oldrho=None
                for k in range(5):
                    true_r=project(h(q-t)+chi);s=total(q-t)
                    rn=float(np.sqrt(dot(true_r,true_r)));c['square_roots']+=1
                    tmax=float(np.max(np.abs(t)));c['MAX_reductions']+=1
                    bound=tmax+meta['C']*rn+meta['zmax']*abs(s)
                    assert np.isfinite(bound)
                    if k==0:r=true_r.copy()
                    records.append(dict(step=k,bound=bound,provisional_charge_pass=bound<=1e-6,
                        correction_max_abs=tmax,remainder_norm=rn,remainder_charge_sum=s,counts=dict(c)))
                    prefix=f'q{i}_k{k}_';arrays[prefix+'t']=t.copy();arrays[prefix+'true_r']=true_r.copy()
                    arrays[prefix+'recursive_r']=r.copy()
                    if k<4:
                        z=project(m(r));rho=dot(r,z);assert np.isfinite(rho) and rho>0
                        beta=0.0 if k==0 else divide(rho,oldrho)
                        p=z.copy() if k==0 else z+beta*p
                        hp=project(h(p));curv=dot(p,hp);assert np.isfinite(curv) and curv>0
                        alpha=divide(rho,curv)
                        for key,x in dict(z=z,p=p,Ap=hp).items():arrays[prefix+key]=x.copy()
                        arrays[prefix+'scalars']=np.array([rho,beta,curv,alpha])
                        t=t+alpha*p;r=r-alpha*hp;oldrho=rho
                totals.update(c)
                rows.append(dict(id=meta['ids'][i],records=records,counts=dict(c),
                    wall_seconds_not_benchmark=time.perf_counter()-qstart))
            file=a.output/(name+'-'+arm+'-trace.npz')
            with file.open('xb') as f:np.savez_compressed(f,**arrays)
            arms[arm]=dict(rows=rows,total_vector_counts=dict(totals),trace_file=file.name,trace_sha256=sha(file))
        out['problems'][name]=dict(n=n,H_nnz=H.nnz,G_nnz=G.nnz,arms=arms,
            wall_seconds_with_input_and_serialization=time.perf_counter()-begin)
        print(name,{arm:[sum(r['records'][k]['provisional_charge_pass'] for r in a['rows']) for k in range(5)] for arm,a in arms.items()},flush=True)
    out['wall_seconds_not_benchmark']=time.perf_counter()-start
    with (a.output/'result.json').open('x') as f:json.dump(out,f,indent=2,sort_keys=True,allow_nan=False)

if __name__=='__main__':main()
