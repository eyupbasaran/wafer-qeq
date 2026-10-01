import numpy as np
from scipy import sparse
from common import HERE,ROOT,load,need,save,sha
from engines import Minres,Direct,pcg,pcg_source
ops=load('qualified_equal_stop_ops',ROOT/'continuation_research_20260928/research_redteam_v1/fsai_fp32_v1/ops.py')
tests=[]
for name,A,chi in [
 ('spd',np.diag(np.arange(2.,10.))+np.full((8,8),.1),np.arange(8.)-3.),
 ('zero',np.diag(np.arange(2.,10.)),np.zeros(8)),
 ('indefinite',np.array([[1.,2.],[2.,1.]]),np.array([1.,-1.]))]:
    H=sparse.csr_matrix(A.astype(np.float32));chi=chi.astype(np.float32);n=len(chi)
    B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    K=np.block([[H.toarray().astype(np.float64),np.ones((n,1))],[np.ones((1,n)),np.zeros((1,1))]])
    ref=np.linalg.solve(K,np.r_[-chi.astype(np.float64),0.])[:-1]
    for arm in ('jacobi-pcg','fsai-pcg','minres-kkt','direct-cholesky'):
        if name=='indefinite' and arm!='minres-kkt':continue
        if arm=='fsai-pcg':op=ops.FSAIOps(H,chi,B,B.copy(),sparse.eye(n,format='csr',dtype=np.float32))
        else:op=ops.QualifiedOps(H,chi,B,B.copy(),'kahan_hq')
        q0=np.zeros(n,dtype=np.float32)
        if arm.endswith('pcg'):
            q,status,s=pcg(op,q0,ops)
            need([x['step'] for x in s['checkpoints']]==list(range(op.count['completed_updates']+1)),'Exactly every PCG update checked')
        else:
            c=(Minres if arm=='minres-kkt' else Direct)(op,H,chi)
            q,status=c.solve(q0)
            if arm=='minres-kkt':
                need([x['updates'] for x in c.checkpoints]==list(range(c.updates+1)),'Every MINRES update checked')
                need(c.lambda_initial==-float(np.mean(c.arrays[0][2].astype(np.float64))),'Paid multiplier')
        need(status['status']=='ONLINE_CANDIDATE_RETURNED' and np.max(np.abs(q-ref))<1e-6,'Synthetic exact KKT accepted')
        tests.append(dict(case=name,arm=arm,error=float(np.max(np.abs(q-ref)))))

class StopProbe(Exception):pass
class Reject(ops.QualifiedOps):
    def online(self,q,den):
        hp,raw,r,eta,s,l1,xi=super().online(q,den)
        return hp,raw,r,np.float32(1),s,l1,xi
n=48;H=sparse.diags(np.geomspace(1.,500.,n).astype(np.float32),format='csr')
chi=np.sin(np.arange(n)).astype(np.float32);B=np.ones(n,dtype=np.float32);states=[]
for new in (False,True):
    op=Reject(H,chi,B,B.copy(),'kahan_hq');state={}
    def guard():
        if op.count['completed_updates']>=24:raise StopProbe()
    try:
        if new:pcg(op,np.zeros(n,dtype=np.float32),ops,guard=guard,state=state)
        else:ops.run_with_operator(op,np.zeros(n,dtype=np.float32),guard=guard,state=state)
    except StopProbe:pass
    else:raise AssertionError('Forced rejection probe did not reach controlled stop')
    states.append(state)
for name in ('step_q_before','step_r_before','step_p','step_Hp','step_q_after','step_r_after','step_recursive_eta','ordinary_beta'):
    a=np.asarray(states[0]['trace'][name]);b=np.asarray(states[1]['trace'][name])
    need(a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes(),'Extra failed probe non-mutating '+name)
need(states[0]['counts']['restarts']==states[1]['counts']['restarts'],'Same restart policy')
tests.append(dict(case='forced_rejection_24_updates',checked_arrays=8,exact=True,
    old_checks=len(states[0]['checkpoints']),new_checks=len(states[1]['checkpoints'])))
src=pcg_source(ops.core)
with (HERE/'generated_pcg.py').open('x',encoding='utf-8',newline='\n') as f:f.write(src)
save(HERE/'qualification.json',dict(status='PASS_SYNTHETIC_ONLY',tests=tests,real_frame_solves=0,generated_sha256=sha(HERE/'generated_pcg.py')))
print('PASS_SYNTHETIC_ONLY',len(tests))
