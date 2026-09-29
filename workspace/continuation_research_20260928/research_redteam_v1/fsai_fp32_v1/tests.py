"""Bounded synthetic-only regression. No water/factor/reference fixture reads."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS',
             'NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[name]='1'
import time
START=time.perf_counter()
import json
from pathlib import Path
import numpy as np
from scipy import sparse
import ops

def guard():
    if time.perf_counter()-START>45:raise TimeoutError('45-second synthetic budget')

def serial_reference(A,x):
    out=np.zeros(A.shape[0],dtype=np.float32)
    for i in range(A.shape[0]):
        for p in range(A.indptr[i],A.indptr[i+1]):
            product=np.multiply(A.data[p],x[A.indices[p]],dtype=np.float32)
            out[i]=np.add(out[i],product,dtype=np.float32)
    return out

def equal(a,b):np.testing.assert_array_equal(np.asarray(a).view('u4'),np.asarray(b).view('u4'))

def main():
    passed=[]
    A=sparse.csr_matrix(np.array([[1e20,1.,-1e20],[.33333334,-.7,1.3],[0.,0.,2.]],dtype=np.float32))
    x=np.array([1.,1.,1.],dtype=np.float32)
    equal(ops.SerialRows(A)(x),serial_reference(A,x));passed.append('fixed_serial_rounding')
    H=sparse.csr_matrix(np.array([[2.,.25],[.25,3.]],dtype=np.float32))
    chi=np.array([1.,-1.],dtype=np.float32);B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    G=sparse.csr_matrix(np.array([[1.,0.],[-2.,1.]],dtype=np.float32))
    pre=ops.FSAIOps(H,chi,B,B.copy(),G)
    equal(pre.w,np.array([3.,-1.],dtype=np.float32));passed.append('actual_w_negative_component_allowed')
    equal(pre.GT.toarray(),G.toarray().T);passed.append('exact_transpose_coefficients')
    d=pre.sum32(pre.w,'test_d');r=np.array([1.,-1.],dtype=np.float32)
    y,z,rho=pre.precondition(r,d)
    expected=serial_reference(G.T.tocsr(),serial_reference(G,r));equal(y,expected)
    ops.need(np.sum(z,dtype=np.float32)==0 and rho>0,'Synthetic constrained action')
    ops.factor_trace(pre);passed.append('constrained_action_and_2Pplus2')
    n=48
    H=sparse.diags([-np.ones(n-1),2*np.ones(n),-np.ones(n-1)],[-1,0,1],format='csr',dtype=np.float32)
    chi=np.random.default_rng(1701).normal(size=n).astype(np.float32);B=np.full(n,.5,dtype=np.float32)
    q0=np.zeros(n,dtype=np.float32)
    direct={};q1,s1,direct=ops.core.iterate(H,chi,B,B.copy(),'kahan_hq',q0,maxiter=17,state=direct,guard=guard)
    hooked={};base=ops.QualifiedOps(H,chi,B,B.copy(),'kahan_hq')
    q2,s2,hooked=ops.run_with_operator(base,q0,maxiter=17,state=hooked,guard=guard)
    ops.need(s1==s2 and dict(direct['counts'])==dict(hooked['counts']),'Unchanged Jacobi control')
    a1,a2=ops.core.arrays(direct),ops.core.arrays(hooked)
    ops.need(a1.keys()==a2.keys(),'Same original trace schema')
    for name in a1:np.testing.assert_array_equal(a1[name],a2[name])
    equal(q1,q2);passed.append('unmodified_recurrence_bitwise_control')
    ops.need(any(c['step']==16 and c['restart'] and 'PERIOD16' in c['reasons'] for c in hooked['checkpoints']),
             'Failed period16 checkpoint restarts')
    ops.need(s2['status']=='ITERATION_CAP' and hooked['checkpoints'][-1]['step']==17,
             'Cap checkpoint preserved');passed.append('period16_restart_and_cap')
    G=sparse.eye(n,format='csr',dtype=np.float32)*np.float32(np.sqrt(.5))
    fs=ops.FSAIOps(H,chi,B,B.copy(),G);state={}
    _,stop,state=ops.run_with_operator(fs,q0,maxiter=17,state=state,guard=guard)
    ops.need(stop['status']=='ITERATION_CAP' and state['counts']['restarts']>=1,'FSAI restart path')
    ops.need(fs.count['factor_products']==2*len(state['preconditioners'])+2,'Restart actions charged')
    ops.factor_trace(fs);passed.append('fsai_restart_charges')
    H=sparse.csr_matrix(np.array([[4.,1.,.5],[1.,3.,.25],[.5,.25,2.]],dtype=np.float32))
    chi=np.array([1.,-2.,3.],dtype=np.float32);B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    G=sparse.csr_matrix(np.array([[.5,0.,0.],[-.15,.6,0.],[-.1,-.1,.7]],dtype=np.float32))
    op=ops.FSAIOps(H,chi,B,B.copy(),G);state={}
    q,stop,state=ops.run_with_operator(op,np.zeros(3,dtype=np.float32),state=state,guard=guard)
    A=H.toarray().astype(np.float64);K=np.block([[A,np.ones((3,1))],[np.ones((1,3)),np.zeros((1,1))]])
    ref=np.linalg.solve(K,np.r_[-chi.astype(np.float64),0.])[:3]
    ops.need(stop['status']=='ONLINE_CANDIDATE_RETURNED' and np.max(np.abs(q-ref))<=1e-6,'Synthetic full solve')
    ops.need(state['endpoint_online']['eta_online']<=5e-7 and state['endpoint_online']['xi_online']<=2**-24,
             'Unchanged online endpoint gates');ops.factor_trace(op);passed.append('accepted_synthetic_solve')
    ops.need(ops.core.reasons(16,np.float32(1),200)==['PERIOD16'],'Period reason')
    ops.need(ops.core.reasons(1,np.float32(5e-7),200)==['RECURSIVE_CANDIDATE'],'Candidate boundary')
    passed.append('checkpoint_reason_boundaries');guard()
    out=Path(__file__).resolve().parent/'synthetic-result-v1.json'
    with out.open('x',encoding='utf-8') as f:json.dump(dict(status='PASS_SYNTHETIC_ONLY',groups=passed,
        source_sha256={p.name:ops.sha(p) for p in (Path(__file__),Path(ops.__file__))},
        qualified_sources=ops.PINS,water_inputs_read=False,wall_seconds=time.perf_counter()-START),f,indent=2)
    print(json.dumps(dict(status='PASS_SYNTHETIC_ONLY',groups=passed)),flush=True)

if __name__=='__main__':
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):main()
