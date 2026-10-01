"""Synthetic qualification only: exact hoist equivalence and library formulation."""
import numpy as np
from scipy import sparse
from common import *
from engines import PreparedPCG,Minres,ProjectedCG,Direct,prior
ops=load('qualified_library_ops',ROOT/'continuation_research_20260928/research_redteam_v1/fsai_fp32_v1/ops.py')
tests=[];prepared=PreparedPCG(ops)
def exact(a,b,label):need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),label)
for name,A,chi in [('spd8',np.diag(np.arange(2.,10.))+np.full((8,8),.1),np.arange(8.)-3.),
    ('spd48',np.diag(np.geomspace(1.,200.,48))+.03,np.sin(np.arange(48))),
    ('zero8',np.diag(np.arange(2.,10.)),np.zeros(8))]:
    H=sparse.csr_matrix(A.astype(np.float32));chi=chi.astype(np.float32);n=len(chi)
    B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    K=np.block([[H.toarray().astype(np.float64),np.ones((n,1))],[np.ones((1,n)),np.zeros((1,1))]])
    ref=np.linalg.solve(K,np.r_[-chi.astype(np.float64),0.])[:-1]
    for arm in ARMS:
        def operator():return ops.FSAIOps(H,chi,B,B.copy(),sparse.eye(n,format='csr',dtype=np.float32)) if arm=='fsai-pcg' else ops.QualifiedOps(H,chi,B,B.copy(),'kahan_hq')
        q0=np.zeros(n,dtype=np.float32);op=operator()
        if arm.endswith('pcg'):
            q,stop,state=prepared.solve(op,q0)
            qo,so,oldstate=prior.pcg(operator(),q0,ops)
            exact(q,qo,'Hoisted final q exact');need(stop==so and state['counts']==oldstate['counts'],'Hoisted stop/counters')
            a,b=ops.core.arrays(state),ops.core.arrays(oldstate);need(set(a)==set(b),'Same trace fields')
            for key in a:exact(a[key],b[key],'Hoisted every trace '+key)
            tests.append(dict(test='exact_hoist',case=name,arm=arm,arrays=len(a)))
        else:
            c=({'minres-kkt':Minres,'projected-cg':ProjectedCG,'direct-cholesky':Direct}[arm])(op,H,chi)
            if arm=='projected-cg':
                P=np.eye(n)-np.ones((n,n))/n;J=np.ones((n,n))/n
                actual=np.column_stack([c.A@np.eye(n)[:,i] for i in range(n)])
                M=np.column_stack([c.M@np.eye(n)[:,i] for i in range(n)])
                need(np.allclose(actual,P@H.toarray().astype('f8')@P+J,rtol=1e-13,atol=1e-13),'Projected A formulation')
                need(np.allclose(M,P@np.diag(1/H.diagonal().astype('f8'))@P+J,rtol=1e-13,atol=1e-13),'Projected M formulation')
                np.linalg.cholesky(actual);np.linalg.cholesky(M)
                c.h64=0;c.m=0
            q,stop=c.solve(q0)
            need(len(c.checkpoints)==(1 if name=='zero8' else 2),'Initial/return only')
            if arm!='direct-cholesky':need(len(c.callbacks)==c.updates and stop['library_info'] in (None,0),'Library successful/callback count')
            tests.append(dict(test='library_reference',case=name,arm=arm,updates=c.updates,checks=len(c.checkpoints)))
        need(stop['status']=='ONLINE_CANDIDATE_RETURNED' and np.max(np.abs(q-ref))<1e-6,'Exact independent synthetic KKT')
# Exercise retained prepared object through exception/finally, then subsequent use.
class ProbeStop(Exception):pass
class Reject(ops.QualifiedOps):
    def online(self,q,den):
        hp,raw,r,eta,s,l1,xi=super().online(q,den);return hp,raw,r,np.float32(1),s,l1,xi
n=48;H=sparse.diags(np.geomspace(1.,500.,n).astype('f4'),format='csr');chi=np.sin(np.arange(n)).astype('f4');B=np.ones(n,dtype='f4');states=[]
for hoisted in (False,True):
    op=Reject(H,chi,B,B.copy(),'kahan_hq');state={}
    def guard():
        if op.count['completed_updates']>=24:raise ProbeStop()
    try:
        if hoisted:prepared.solve(op,np.zeros(n,dtype='f4'),guard=guard,state=state)
        else:prior.pcg(op,np.zeros(n,dtype='f4'),ops,guard=guard,state=state)
    except ProbeStop:pass
    else:raise AssertionError('Probe must stop')
    states.append(state)
need(prepared.operator is None,'Prepared state cleaned after exception')
a,b=map(ops.core.arrays,states)
for key in a:exact(a[key],b[key],'Exception-boundary trace '+key)
need(states[0]['counts']==states[1]['counts'],'Exact probe counters')
tests.append(dict(test='forced_rejection_24_hoist',arrays=len(a),exact=True))
save(HERE/'qualification.json',dict(status='PASS_SYNTHETIC_ONLY',tests=tests,real_frame_solves=0,
    generated_pcg_sha256=hashlib.sha256(prepared.source.encode()).hexdigest()))
print('PASS_SYNTHETIC_ONLY',len(tests))
