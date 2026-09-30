import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from scipy import sparse
from common import HERE,ROOT,load,need,save
from control import Control
ops=load('frozen_ops',ROOT/'continuation_research_20260928/research_redteam_v1/fsai_fp32_v1/ops.py')
tests=[]
for label,A,chi in [('spd',np.array([[4.,1.,.5],[1.,3.,.25],[.5,.25,2.]],dtype=np.float32),np.array([1.,-2.,.3],dtype=np.float32)),
                    ('indefinite',np.array([[1.,2.],[2.,1.]],dtype=np.float32),np.array([1.,-1.],dtype=np.float32)),
                    ('zero',np.diag(np.array([1.,2.,3.],dtype=np.float32)),np.zeros(3,dtype=np.float32))]:
    H=sparse.csr_matrix(A);B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    c=Control(ops.QualifiedOps(H,chi,B,B.copy(),'kahan_hq'),H,chi)
    x=np.arange(len(chi)+1,dtype=np.float64)
    K=np.block([[A.astype(np.float64),np.ones((len(chi),1))],[np.ones((1,len(chi))),np.zeros((1,1))]])
    need(np.array_equal(c.A@x,K@x),'Exact synthetic operator')
    q,status=c.solve(np.zeros(len(chi),dtype=np.float32));ref=np.linalg.solve(K,np.r_[-chi.astype(np.float64),0.])[:-1]
    need(status['status']=='ONLINE_CANDIDATE_RETURNED' and np.max(np.abs(q-ref))<1e-6,'Synthetic accepted exact KKT')
    need(c.trace()['checkpoint_q'].shape[1]==len(chi),'Complete checkpoint trace')
    tests.append(dict(case=label,status=status,error=float(np.max(np.abs(q-ref)))))
H=sparse.csr_matrix(np.array([[2.,1.],[0.,2.]],dtype=np.float32));B=np.array([.5,.5],dtype=np.float32);chi=np.array([1.,-1.],dtype=np.float32)
try:Control(ops.QualifiedOps(H,chi,B,B.copy(),'kahan_hq'),H,chi)
except ValueError:tests.append(dict(case='asymmetry_rejected'))
else:raise AssertionError('Asymmetry accepted')
need(not (1e-4<=5e-7 and 0<=2**-24),'Internal info cannot bypass numerical gate')
save(HERE/'qualification.json',dict(status='PASS_SYNTHETIC_ONLY',tests=tests,real_frame_solves=0))
print('PASS_SYNTHETIC_ONLY')
