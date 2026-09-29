"""Reference block actions use Cholesky solves, not the pilot's cached inverse."""
from pathlib import Path
import hashlib
import json
import time
import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor,cho_solve
from scipy.sparse.linalg import cg,LinearOperator

p=Path(__file__).resolve().parent
s=p.parent/'workload_pilot'/'water3000_reconstruction_v1'
t0=time.perf_counter()
A=sparse.load_npz(s/'candidate_hessian_csr.npz')
z=np.load(s/'candidate_vectors.npz',allow_pickle=False)
prior=json.loads((p/'results_v1.json').read_text())
coords=np.floor(np.mod(z['positions']/np.diag(z['cell']),1)*1024).astype(np.int64)
# Independently scalar-interleave the coordinate bits.
keys=[sum(((int(row[axis])>>bit)&1)<<(3*bit+axis) for bit in range(10) for axis in range(3)) for row in coords]
permutations={'identity':np.arange(A.shape[0]),'atom_coordinate_morton':np.argsort(keys,kind='stable')}
records=[]
for name,bs in [('identity',1),('identity',3),('identity',6),('atom_coordinate_morton',3),('atom_coordinate_morton',6),('atom_coordinate_morton',12)]:
    order=permutations[name]
    B=A[order][:,order].tocsr()
    factors=[cho_factor(B[i:i+bs,i:i+bs].toarray(),lower=True) for i in range(0,A.shape[0],bs)]
    def action(v):
        return np.concatenate([cho_solve(f,v[k*bs:(k+1)*bs],check_finite=False) for k,f in enumerate(factors)])
    M=LinearOperator(B.shape,matvec=action,dtype=np.float64)
    for tol in [5e-6,1e-8]:
        for rhsname in ['b_s','b_t']:
            rhs=z[rhsname][order]
            it=[0]
            def callback(x):it[0]+=1
            x,info=cg(B,rhs,M=M,rtol=tol,atol=0,maxiter=500,callback=callback)
            residual=float(np.linalg.norm(rhs-B@x)/np.linalg.norm(rhs))
            assert info==0 and residual<=tol
            matched=None
            if tol==5e-6:
                row=next(r for r in prior['records'] if r['ordering']==name and r['preconditioner']['block_size']==bs)
                old=next(t for t in row['solves'] if t['rhs']==rhsname)
                matched=bool(it[0]==old['iterations'])
                assert matched
            records.append({'ordering':name,'block_size':bs,'rtol':tol,'rhs':rhsname,'iterations':it[0],'true_relative_residual':residual,'matches_cached_inverse_pilot_iterations':matched})
            print(name,bs,tol,rhsname,it[0],flush=True)
result={'schema':'block-pilot-independent-action-check-v1','status':'PASS','action':'Per-block scipy Cholesky solves rather than explicit cached inverse','matrix_sha256':hashlib.sha256((s/'candidate_hessian_csr.npz').read_bytes()).hexdigest(),'prior_results_sha256':hashlib.sha256((p/'results_v1.json').read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'records':records,'elapsed_host_seconds':time.perf_counter()-t0,'caveat':'Independent action and Morton implementation; same SciPy CG family, same candidate matrix and same host FP64 setting. Not a chemistry/device/full-matrix SPD certificate.'}
with (p/'independent_check_v1.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
print('TOTAL_SECONDS',result['elapsed_host_seconds'],flush=True)
