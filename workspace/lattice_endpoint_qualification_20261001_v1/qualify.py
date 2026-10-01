"""Small synthetic qualification only; no exposed or new chemistry performance."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import time
import numpy as np
from scipy import sparse,linalg
from common import *
from engines import Inverse,ConstrainedCG,ProjectedCG
START=time.monotonic();tests=[];active=base.old_candidate('cho')
def guard():need(time.monotonic()-START<30,'Synthetic bound')
need(ConstrainedCG.solve is ProjectedCG.solve and ConstrainedCG.matvec is ProjectedCG.matvec and
     ConstrainedCG.callback is ProjectedCG.callback and ConstrainedCG.checkpoint is ProjectedCG.checkpoint,
     'Identical inherited recurrence, H, callback and gate implementation')
tests.append('same-inherited-CG-and-checkpoint-functions')
for n in (5,11,17):
    rng=np.random.default_rng(90210+n);X=rng.normal(size=(n,n));H=(X@X.T+np.eye(n)*4).astype(np.float32)
    H=sparse.csr_matrix(H);chi=rng.normal(size=n).astype(np.float32)
    D=1/H.diagonal().astype(np.float64);L=linalg.cholesky(H.toarray().astype(np.float64),lower=True)
    G32=sparse.csr_matrix(linalg.solve_triangular(L,np.eye(n),lower=True).astype(np.float32))
    for kind in ('jacobi','fsai'):
        guard();inverse=Inverse(diagonal=D) if kind=='jacobi' else Inverse(G=G32)
        inverse.initialize_constraint();denseB=np.diag(D) if kind=='jacobi' else G32.toarray().astype(np.float64).T@G32.toarray().astype(np.float64)
        ones=np.ones(n);w=denseB@ones;denseC=denseB-np.outer(w,w)/(ones@w);J=np.ones((n,n))/n
        actual=np.column_stack([inverse.C(v) for v in np.eye(n)])+J
        need(np.allclose(actual,denseC+J,rtol=2e-14,atol=2e-14),'Dense constrained inverse equivalence')
        need(np.max(np.abs(actual-actual.T))<1e-13 and np.min(linalg.eigvalsh(actual))>0,'Symmetric positive full-space M')
        need(np.max(np.abs(denseC@ones))<1e-13,'Constant nullspace')
        tests.append(f'{kind}-n{n}-dense-SPD-nullspace')
        inverse=Inverse(diagonal=D) if kind=='jacobi' else Inverse(G=G32);inverse.initialize_constraint()
        B32=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
        op=active.TimedJacobi(H,chi,B32,B32.copy(),'kahan_hq')
        solver=ConstrainedCG(op,H,chi,inverse,guard);q,status=solver.solve(np.zeros(n,dtype=np.float32))
        rhs=np.column_stack((-chi.astype(np.float64),-ones));st=linalg.cho_solve((L,True),rhs)
        gold=st[:,0]-st[:,1]*(np.sum(st[:,0])/np.sum(st[:,1]))
        need(status['status']=='ONLINE_CANDIDATE_RETURNED' and status['library_info']==0,'Accepted standard library return')
        need(np.max(np.abs(q.astype(np.float64)-gold))<=1e-6,'Independent dense constrained reference')
        need(inverse.B_calls==1+solver.m and inverse.C_calls==solver.m,'Pay every B call including initialization')
        need(inverse.G_calls==inverse.GT_calls==(inverse.B_calls if kind=='fsai' else 0),'Pay every factor call')
        need(solver.trace()['callback_q64'].shape==(solver.updates,n),'Every callback retained')
        tests.append(f'{kind}-n{n}-CG-gate-reference-and-call-ledger')
try:Inverse(diagonal=np.asarray([1.,-1.]))
except ValueError:tests.append('negative-diagonal-refused')
else:raise AssertionError('Negative inverse accepted')
try:Inverse(diagonal=np.ones(2)).C(np.ones(2))
except ValueError:tests.append('uninitialized-constraint-refused')
else:raise AssertionError('Uninitialized constraint used')
save(HERE/'qualification.json',dict(status='PASS_SYNTHETIC_ENGINE_ONLY',tests=tests,wall_seconds=time.monotonic()-START,
    candidate_chemistry_runs=0,files={p.name:sha(p) for p in HERE.glob('*.py')},
    limitations=['Not a frozen or qualified complete campaign','No new chemistry performance','No full library recurrence replay']))
print('PASS_SYNTHETIC_ENGINE_ONLY',len(tests))
