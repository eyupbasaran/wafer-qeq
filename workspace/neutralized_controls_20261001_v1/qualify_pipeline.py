"""Synthetic end-to-end and policy tests plus one exposed saved-return test."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import time,types
import numpy as np
from scipy import sparse,linalg
from common import *
import io_contract as realio
import campaign
from engines import NeutralityEndpoint,ProjectedCG
START=time.monotonic();tests=[]
def guard():need(time.monotonic()-START<90,'Qualification bound')
for p in HERE.glob('*.py'):compile(p.read_bytes(),str(p),'exec')
source=(HERE/'qualify.py').read_text();need(source.count("HERE/'qualification.json'")==1,'Distinct engine qualification')
source=source.replace("HERE/'qualification.json'","HERE/'engine-qualification-v1.json'")
exec(compile(source,'neutralized-engine-qualification','exec'),{'__name__':'qualification','__file__':str(HERE/'qualify.py')})
class Fake:
    def __init__(self,states):self.states=list(states);self.checkpoints=[];self.q=np.zeros(3,dtype=np.float32);self.guard=guard
    def checkpoint(self,x,label):
        eta,xi=self.states.pop(0);ok=eta<=float(np.float32(5e-7)) and xi<=2**-24
        self.q=np.asarray(x,dtype=np.float32).copy();self.checkpoints.append(dict(label=label,eta=eta,xi=xi,accepted=ok));return ok
class Policy(NeutralityEndpoint,Fake):pass
for label,states,count,accepted in [
    ('initial',[(0.,1e-6),(0.,0.)],0,False),
    ('library_return',[(0.,0.)],0,True),
    ('library_return',[(1e-5,1e-5)],0,False),
    ('library_return',[(0.,1e-5),(0.,0.)],1,True),
    ('direct_return',[(0.,1e-5),(0.,1e-5),(0.,0.)],2,True),
    ('direct_return',[(0.,1e-5)]*4,2,False),
    ('library_return',[(0.,1e-5),(1e-5,1e-5),(0.,0.)],1,False)]:
    o=Policy(states);need(o.checkpoint(np.zeros(3,dtype=np.float32),label)==accepted and o.correction_attempts==count,'Bounded common endpoint policy');tests.append(dict(label=label,attempts=count,accepted=accepted))
# Exposed saved return qualification is explicit: no real recurrence is run.
old_result=read(INPUT_ROOT/'evidence-v1/AuO-r0/projected-jacobi/frame-6/result.json')
tp=INPUT_ROOT/'evidence-v1'/old_result['trace_path'];need(sha(tp)==old_result['trace_sha256'],'Saved rejected trace')
with np.load(tp,allow_pickle=False) as z:x=z['library_x'].copy()
idx=realio.index('AuO');frame=next(f for f in idx['frames'] if f['step']==6);H,chi=realio.load_frame(frame,idx['n'])
active=base.old_candidate('cho');B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
op=active.TimedJacobi(H,chi,B,B.copy(),'kahan_hq');solver=ProjectedCG(op,H,chi,guard)
solver.den=op.norm(-op.project(chi,'initial_denominator',2),'recursive_denominator')
need(solver.checkpoint(x,'library_return') and solver.correction_attempts==1,'Exposed return corrected by one common P2')
with np.load(INPUT_ROOT/'saved-neutrality-probe-v1/states.npz',allow_pickle=False) as z:need(solver.q.tobytes()==z['additional_p2_1'].tobytes(),'Same exposed corrected charge')
need(op.count['H32_checkpoint']==2 and op.count['projection32_charge_checkpoint']==4,'Every extra gate and projection charged')
with (HERE/'exposed-return-qualification.npz').open('xb') as f:np.savez_compressed(f,q=np.stack([r[0] for r in solver.arrays]),Hq=np.stack([r[1] for r in solver.arrays]))
exposed=dict(trace_sha256=old_result['trace_sha256'],candidate_recurrences=0,corrections=1,H_checkpoints=2,checkpoints=solver.checkpoints)
# Complete record-producing path on three deterministic synthetic frames.
fixture=HERE/'synthetic-fixture-v1';inp=fixture/'inputs-v1/cho';inp.mkdir(parents=True)
n=17;rng=np.random.default_rng(77331);X=rng.normal(size=(n,n));H0=(X@X.T+6*np.eye(n)).astype(np.float32);chi0=rng.normal(size=n).astype(np.float32)
with (inp/'geometry.npz').open('xb') as f:np.savez_compressed(f,permutation=np.arange(n,dtype=np.int64),inverse=np.arange(n,dtype=np.int64))
frames=[];gold={};matrices={}
for step in range(3):
    H=H0+np.eye(n,dtype=np.float32)*np.float32(.01*step);chi=chi0+np.arange(n,dtype=np.float32)*np.float32(.001*step);csr=sparse.csr_matrix(H)
    path=inp/f'frame-{step}.npz'
    with path.open('xb') as f:np.savez_compressed(f,data=csr.data,indices=csr.indices,indptr=csr.indptr,shape=np.asarray(csr.shape,dtype=np.int64),chi=chi)
    frames.append(dict(step=step,path=str(path),sha256=sha(path),nnz=csr.nnz))
    st=linalg.solve(H.astype(np.float64),np.column_stack((-chi.astype(np.float64),np.ones(n))),assume_a='pos')
    gold[step]=st[:,0]-st[:,1]*sum(st[:,0])/sum(st[:,1]);matrices[step]=(csr,chi)
info=dict(n=n,frames=frames,geometry_sha256=sha(inp/'geometry.npz'))
campaign.HERE=fixture;campaign.INPUT_ROOT=fixture;campaign.OUT=fixture/'evidence-v1'
def synthetic_load(frame,n):return tuple(x.copy() for x in matrices[frame['step']])
campaign.io=types.SimpleNamespace(verify=lambda:dict(identity='synthetic-only'),index=lambda case:info,load_frame=synthetic_load)
need(campaign.run('cho',0)==0,'Complete synthetic campaign')
term=read(campaign.OUT/'cho-r0/terminal.json');need(term['record_count']==15,'All synthetic records')
a=load('neutralized_qualification_audit',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');a.guard=guard
for entry in term['frames']:
    r=read(campaign.OUT/entry['result_path']);need(sha(campaign.OUT/entry['result_path'])==entry['result_sha256'],'Synthetic identity')
    with np.load(campaign.OUT/r['trace_path'],allow_pickle=False) as t:
        H,chi=matrices[r['step']];quality=a.quality(H,chi.astype(np.float64),t['final_q'].astype(np.float64),gold[r['step']]);need(quality['joint_pass'],'Independent synthetic quality')
        need(len(t['checkpoint_q'])==r['counts']['H32_checkpoint'],'Complete synthetic checkpoint accounting')
    need(set(r['components_seconds'])==set(COMPONENTS) and r['neutrality_corrections']==max(0,len(r['checkpoints'])-2),'Costs and extra-check ledger')
for case in CASES:
    index=realio.index(case);need(len(index['frames'])==(20 if case=='water' else 16),'All84 original inputs')
    for frame in index['frames']:realio.load_frame(frame,index['n'])
guard()
save(HERE/'PIPELINE_QUALIFICATION.json',dict(status='PASS_COMMON_ENDPOINT_POLICY_AND_SYNTHETIC_PIPELINE',policy_tests=tests,synthetic_endpoints=15,engine_tests=15,
    exposed_return_qualification=exposed,exposed_return_arrays_sha256=sha(HERE/'exposed-return-qualification.npz'),real_candidate_solves=0,real_input_frames=84,
    files={p.name:sha(p) for p in HERE.glob('*.py')},wall_seconds=time.monotonic()-START))
print('PASS_COMMON_ENDPOINT_POLICY_AND_SYNTHETIC_PIPELINE')
