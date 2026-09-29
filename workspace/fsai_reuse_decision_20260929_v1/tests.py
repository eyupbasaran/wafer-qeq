"""Synthetic-only tests; no water/reference fixtures, no science launch."""
import argparse
import os
import time
from pathlib import Path
import numpy as np
from scipy import sparse
import candidate as c
from common import save,sha,need

def equal(a,b):
    a,b=np.asarray(a),np.asarray(b)
    need(a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes(),'Bitwise equal')

def main(output):
    began=time.perf_counter();passed=[]
    def guard():need(time.perf_counter()-began<50,'Synthetic cap50sec')
    c.builder.guard=guard
    for k in range(5):
        history=[np.array([float(i)**3,(-1.)**i*.125],dtype=np.float32) for i in range(k)]
        if k==0:expected=np.zeros(2,dtype=np.float32)
        else:
            coeff=((1,),(2,-1),(3,-3,1),(4,-6,4,-1))[k-1]
            expected=np.zeros(2,dtype=np.float32)
            for j in range(2):
                expected[j]=np.float32(np.float32(coeff[0])*history[-1][j])
                for i in range(1,k):expected[j]=np.float32(expected[j]+np.float32(np.float32(coeff[i])*history[-1-i][j]))
        equal(c.predict(history,2),expected)
    passed.append('zero_and_all_history_lengths_scalar_FP32_predictor')
    history=[np.array([i**3],dtype=np.float32) for i in range(4)]
    equal(c.predict(history,1),np.array([64],dtype=np.float32));passed.append('cubic_polynomial_exact')
    n=48;H=sparse.diags([-np.ones(n-1),2*np.ones(n),-np.ones(n-1)],[-1,0,1],format='csr',dtype=np.float32)
    chi=np.random.default_rng(1701).normal(size=n).astype(np.float32);B=np.full(n,.5,dtype=np.float32);q0=np.zeros(n,dtype=np.float32)
    G=sparse.eye(n,format='csr',dtype=np.float32)*np.float32(np.sqrt(.5))
    for kind in ('jacobi','fsai'):
        args=(H,chi,B,B.copy(),'kahan_hq') if kind=='jacobi' else (H,chi,B,B.copy(),G)
        base=c.ops.QualifiedOps(*args) if kind=='jacobi' else c.ops.FSAIOps(*args)
        timed=c.TimedJacobi(*args) if kind=='jacobi' else c.TimedFSAI(*args)
        q1,s1,a1=c.ops.run_with_operator(base,q0,maxiter=17,state={},guard=guard)
        q2,s2,a2=c.ops.run_with_operator(timed,q0,maxiter=17,state={},guard=guard)
        need(s1==s2 and dict(base.count)==dict(timed.count),'Unchanged primitive count/status')
        t1=c.ops.core.arrays(a1);t1.update(c.ops.factor_trace(base))
        t2=c.ops.core.arrays(a2);t2.update(c.ops.factor_trace(timed));need(t1.keys()==t2.keys(),'Trace keys identical')
        for key in t1:equal(t1[key],t2[key])
        equal(q1,q2);need(s2['status']=='ITERATION_CAP','Synthetic cap')
        need(any(x['step']==16 and x['restart'] for x in a2['checkpoints']),'Period16 failed check restarts')
        if kind=='fsai':need(timed.count['factor_products']==2*len(a2['preconditioners'])+2,'2P+2')
        passed.append(kind+'_timing_wrapper_bitwise_and_restart_cap')
    A=np.array([[4.,1.,.5],[1.,3.,.25],[.5,.25,2.]])
    graph=sparse.csr_matrix(np.ones((3,3),dtype=np.int8)-np.eye(3,dtype=np.int8))
    g,gt,g32,errs,norms=c.builder.build_factor(sparse.csr_matrix(A),graph)
    np.testing.assert_allclose((g@sparse.csr_matrix(A)@gt).toarray(),np.eye(3),rtol=0,atol=2e-14)
    passed.append('frozen_local_factor_construction')
    H=sparse.csr_matrix(A.astype(np.float32));chi=np.array([1,-2,3],dtype=np.float32);B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    op=c.TimedFSAI(H,chi,B,B.copy(),g32);q,status,state=c.ops.run_with_operator(op,np.zeros(3,dtype=np.float32),state={},guard=guard)
    K=np.block([[A,np.ones((3,1))],[np.ones((1,3)),np.zeros((1,1))]])
    ref=np.linalg.solve(K,np.r_[-chi.astype(np.float64),0])[:3]
    need(status['status']=='ONLINE_CANDIDATE_RETURNED' and np.max(np.abs(q-ref))<=1e-6,'Synthetic KKT acceptance')
    passed.append('synthetic_complete_endpoint')
    need(c.ops.core.reasons(16,np.float32(1),200)==['PERIOD16'] and c.ops.core.reasons(1,np.float32(5e-7),200)==['RECURSIVE_CANDIDATE'],'Boundaries')
    passed.append('online_and_checkpoint_boundaries')
    guard();result=dict(status='PASS_SYNTHETIC_ONLY',tests=passed,water_inputs_read=False,wall_seconds=time.perf_counter()-began,
        sources={name:sha(Path(__file__).parent/name) for name in ('candidate.py','common.py','tests.py')})
    save(output,result);print(result,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--timeout-fixture',action='store_true');p.add_argument('--output',type=Path,default=Path(__file__).parent/'synthetic-results-v2.json');args=p.parse_args()
    if args.timeout_fixture:time.sleep(30)
    else:
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):main(args.output)
