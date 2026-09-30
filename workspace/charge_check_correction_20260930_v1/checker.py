"""Fixed four-step error-correction diagnostic; no reference solution access."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time
import numpy as np
import scipy.sparse as sp

KEYS={'H_data','H_indices','H_indptr','chi','B','G_data','G_indices','G_indptr','permutation','inverse','q'}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--inputs',type=Path,required=True)
    ap.add_argument('--manifest-sha256',required=True);ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();a.output.mkdir();started=time.perf_counter()
    assert sha(a.inputs/'manifest.json')==a.manifest_sha256
    m=json.loads((a.inputs/'manifest.json').read_text())
    assert m['schema']=='reference-free-correction-inputs-v1' and m['reference_arrays_in_inputs'] is False
    report=dict(status='COMPLETE_PROVISIONAL_CORRECTION_CHECK',reference_loads=0,
        checker_sha256=sha(Path(__file__)),input_manifest_sha256=a.manifest_sha256,
        certified_bound=False,native_execution=False,problems={})
    for name,p in m['problems'].items():
        loadstart=time.perf_counter();assert sha(a.inputs/p['file'])==p['sha256']
        with np.load(a.inputs/p['file'],allow_pickle=False) as z:
            assert set(z.files)==KEYS;data={k:z[k].copy() for k in z.files}
        n=p['n'];qs=data.pop('q');perm=data['permutation'];inv=data['inverse']
        H=sp.csr_matrix((data['H_data'].astype('f8'),data['H_indices'],data['H_indptr']),shape=(n,n))
        G=sp.csr_matrix((data['G_data'].astype('f8'),data['G_indices'],data['G_indptr']),shape=(n,n));GT=G.T.tocsr()
        B=data['B'].astype('f8');chi=data['chi'].astype('f8')
        load_seconds=time.perf_counter()-loadstart
        prob=dict(n=n,H_nnz=H.nnz,G_nnz=G.nnz,input_load_conversion_seconds=load_seconds,
            historical_setup_costs_not_current_benchmark={k:p[k] for k in ('historical_factor_setup_seconds','historical_dense_inverse_setup_seconds')},arms={})
        for arm in ('jacobi','fsai'):
            counts=Counter();setup_counts=Counter();arrays={}; rows=[];setupstart=time.perf_counter()
            def M(x,c):
                if arm=='jacobi':
                    c['Jacobi_diagonal_products']+=1;c['Jacobi_scalar_multiplications']+=n
                    return B*x
                c['G_products']+=1;c['GT_products']+=1
                c['factor_coefficient_products']+=2*G.nnz;c['permutation_gathers']+=2
                return (GT@(G@x[perm]))[inv]
            u=M(np.ones(n),setup_counts);d=float(np.sum(u));setup_counts['SUM_reductions']+=1
            assert np.isfinite(d) and d>0
            setup_seconds=time.perf_counter()-setupstart
            for i,identity in enumerate(p['ids']):
                t=np.zeros(n);q=qs[i];local=Counter();records=[];qstart=time.perf_counter()
                for k in range(5):
                    remaining=q-t;gradient=H@remaining+chi;local['H_products']+=1
                    local['H_coefficient_products']+=H.nnz
                    mean=float(np.sum(gradient))/n;local['SUM_reductions']+=1;local['scalar_divisions']+=1
                    r=gradient-mean;s=float(np.sum(remaining));local['SUM_reductions']+=1
                    rnorm=float(np.linalg.norm(r));local['SUM_reductions']+=1;local['square_roots']+=1
                    tmax=float(np.max(np.abs(t)));local['MAX_reductions']+=1
                    bound=tmax+p['C']*rnorm+p['zmax']*abs(s)
                    assert np.isfinite(bound)
                    records.append(dict(step=k,bound=bound,provisional_charge_pass=bound<=1e-6,
                        correction_max_abs=tmax,remainder_norm=rnorm,remainder_charge_sum=s,
                        counts=dict(local)))
                    arrays[f'q{i}_k{k}_t']=t.copy();arrays[f'q{i}_k{k}_r']=r.copy()
                    if k<4:
                        mr=M(r,local);smr=float(np.sum(mr));local['SUM_reductions']+=1
                        acoef=(s-smr)/d;local['scalar_divisions']+=1
                        t=t+mr+u*acoef
                counts.update(local)
                rows.append(dict(id=identity,records=records,counts=dict(local),
                                 checker_seconds_not_native=time.perf_counter()-qstart))
            arrfile=a.output/(name+'-'+arm+'-trace.npz')
            arrays['u']=u;arrays['d']=np.array(d)
            writestart=time.perf_counter()
            with arrfile.open('xb') as stream:np.savez_compressed(stream,**arrays)
            serialization_seconds=time.perf_counter()-writestart
            prob['arms'][arm]=dict(setup_seconds=setup_seconds,setup_counts=dict(setup_counts),
                total_vector_counts=dict(counts),rows=rows,trace_sha256=sha(arrfile),
                serialization_seconds=serialization_seconds,trace_file=arrfile.name)
        report['problems'][name]=prob
        print(name,{arm:[sum(r['records'][k]['provisional_charge_pass'] for r in v['rows']) for k in range(5)] for arm,v in prob['arms'].items()},flush=True)
    report['wall_seconds_not_performance']=time.perf_counter()-started
    with (a.output/'result.json').open('x') as stream:json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)


if __name__=='__main__':main()
