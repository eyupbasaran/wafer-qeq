"""Synthetic common-policy boundaries and exposed checkpoint-only qualification."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import time,types
from collections import Counter
import numpy as np
from scipy import sparse,linalg
from common import *
import engines,campaign,io_contract as realio
from repair_audit import replay
START=time.monotonic();tests=[]
def guard():need(time.monotonic()-START<100,'Qualification bound')
for path in HERE.glob('*.py'):compile(path.read_bytes(),str(path),'exec')
s=(HERE/'qualify.py').read_text().replace("HERE/'qualification.json'","HERE/'engine-qualification-v1.json'")
exec(compile(s,'lattice-engine-tests','exec'),{'__name__':'qualification','__file__':str(HERE/'qualify.py')})
class Fake:
    def __init__(self,states):
        self.states=list(states);self.checkpoints=[];self.arrays=[];self.q=np.zeros(3,dtype=np.float32)
        self.guard=guard;self.den=np.float32(1);self.updates=0;self.op=types.SimpleNamespace(count=Counter(),online=self.online)
    def budget(self):guard()
    def online(self,v,den):
        eta,xi=self.states.pop(0);self.op.count['H32_checkpoint']+=1
        return v.copy(),v.copy(),v.copy(),np.float32(eta),np.float32(xi),np.float32(1),np.float32(xi)
    def checkpoint(self,x,label):
        self.q=np.asarray(x,dtype=np.float32).copy();hp,raw,r,e,s,L,z=self.online(self.q,self.den)
        ok=bool(e<=np.float32(5e-7) and z<=np.float32(2**-24))
        self.arrays.append((self.q.copy(),hp,raw,r));self.checkpoints.append(dict(label=label,eta=float(e),xi=float(z),accepted=ok));return ok
class Policy(engines.LatticeEndpoint,Fake):pass
original=engines.propose
try:
    for label,states,exists,attempts,searches,accepted in [
        ('initial',[(0.,1e-5)],True,0,0,False),('library_return',[(0.,0.)],True,0,0,True),
        ('library_return',[(1e-5,1e-5)],True,0,0,False),('direct_return',[(0.,1e-5)],False,0,1,False),
        ('library_return',[(0.,1e-5),(0.,0.)],True,1,1,True),
        ('direct_return',[(0.,1e-5),(1e-5,0.)],True,1,1,False),
        ('direct_return',[(0.,1e-5),(0.,1e-5)],True,1,1,False)]:
        engines.propose=lambda q,g:(q.copy() if exists else None,dict(counts=dict(coordinate_visits=1)))
        o=Policy(states);need(o.checkpoint(np.zeros(3,dtype=np.float32),label)==accepted,'Expected policy decision')
        need(o.correction_attempts==attempts and len(o.repair_records)==searches and o.op.count['H32_checkpoint']==1+attempts,'Exact search and H ledger')
        tests.append(dict(label=label,attempts=attempts,searches=searches,accepted=accepted))
finally:engines.propose=original
# Exact rational reconstruction on synthetic vectors exercises zero and no-candidate outcomes.
rng=np.random.default_rng(64121);synthetic_vectors=[np.zeros(7,dtype=np.float32),np.array([1.,-1.],dtype=np.float32)]
synthetic_vectors += [rng.normal(size=n).astype(np.float32) for n in (1,3,7,16,31)]
for q in synthetic_vectors:
    proposal,record=original(q,guard);independent=replay(q,record,guard)
    need((proposal is None)==(independent is None),'Rational proposal existence')
    if proposal is not None:need(proposal.tobytes()==independent.tobytes(),'Rational selected vector')
for bad in (np.array([np.nan],dtype=np.float32),np.ones(3,dtype=np.float64),np.ones((2,2),dtype=np.float32)):
    try:original(bad,guard)
    except ValueError:pass
    else:raise AssertionError('Invalid input accepted')
# Reuse all four already independently H-replayed exposed probes; run checkpoint only.
probe=ROOT/'neutrality_lattice_prefix_20261001_v1';evidence=read(probe/'evidence-v1/RESULT.json')
need(evidence['repaired_joint_pass']==evidence['baseline_rejected']==4,'All four exposed repaired gates')
need(sha(probe/'evidence-v1/arrays.npz')==evidence['arrays_sha256'],'Pinned probe arrays')
need((HERE/'candidate.py').read_bytes()==(probe/'candidate.py').read_bytes(),'Exact qualified prefix implementation')
active=base.old_candidate('cho');idx=realio.index('AuO');frames={f['step']:f for f in idx['frames']};exposed=[];arrays={}
for row in evidence['rows']:
    if row['checks'][0]['accepted']:continue
    step=row['step'];r=read(ROOT/f'neutralized_controls_20261001_v1/evidence-v1/AuO-r0/projected-jacobi/frame-{step}/result.json')
    tp=ROOT/'neutralized_controls_20261001_v1/evidence-v1'/r['trace_path'];need(sha(tp)==r['trace_sha256'],'Exposed source trace')
    with np.load(tp,allow_pickle=False) as z:x=z['library_x'].copy()
    H,chi=realio.load_frame(frames[step],idx['n']);B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    op=active.TimedJacobi(H,chi,B,B.copy(),'kahan_hq');control=engines.ProjectedCG(op,H,chi,guard)
    control.den=op.norm(-op.project(chi,'initial_denominator',2),'recursive_denominator')
    need(control.checkpoint(x,'library_return') and control.correction_attempts==1,'Full common checkpoint qualification')
    with np.load(probe/'evidence-v1/arrays.npz',allow_pickle=False) as z:need(control.q.tobytes()==z[f'q_{step}'][-1].tobytes(),'Exact saved qualified proposal')
    exact=replay(control.arrays[0][0],control.repair_records[0],guard);need(exact.tobytes()==control.q.tobytes(),'Independent exact prefix')
    need(op.count['H32_checkpoint']==2 and op.count['projection32_charge_checkpoint']==2,'No hidden extra P2; all H charged')
    for k,v in control.repair_records[0]['counts'].items():need(op.count['lattice_'+k]==v,'Paid prefix operations')
    exposed.append(dict(step=step,checkpoints=control.checkpoints,record=control.repair_records[0]))
    arrays[f'q_{step}']=np.stack([a[0] for a in control.arrays]);arrays[f'Hq_{step}']=np.stack([a[1] for a in control.arrays])
with (HERE/'exposed-return-qualification.npz').open('xb') as f:np.savez_compressed(f,**arrays)
# Record-producing synthetic path, all five arms, own-history and independent quality.
fixture=HERE/'synthetic-fixture-v1';inp=fixture/'inputs-v1/cho';inp.mkdir(parents=True);n=17
rng=np.random.default_rng(77331);X=rng.normal(size=(n,n));H0=(X@X.T+6*np.eye(n)).astype(np.float32);chi0=rng.normal(size=n).astype(np.float32)
with (inp/'geometry.npz').open('xb') as f:np.savez_compressed(f,permutation=np.arange(n,dtype=np.int64),inverse=np.arange(n,dtype=np.int64))
frames2=[];gold={};matrices={}
for step in range(3):
    H=H0+np.eye(n,dtype=np.float32)*np.float32(.01*step);chi=chi0+np.arange(n,dtype=np.float32)*np.float32(.001*step);csr=sparse.csr_matrix(H)
    path=inp/f'frame-{step}.npz'
    with path.open('xb') as f:np.savez_compressed(f,data=csr.data,indices=csr.indices,indptr=csr.indptr,shape=np.asarray(csr.shape,dtype=np.int64),chi=chi)
    frames2.append(dict(step=step,path=str(path),sha256=sha(path),nnz=csr.nnz))
    st=linalg.solve(H.astype(np.float64),np.column_stack((-chi.astype(np.float64),np.ones(n))),assume_a='pos')
    gold[step]=st[:,0]-st[:,1]*sum(st[:,0])/sum(st[:,1]);matrices[step]=(csr,chi)
info=dict(n=n,frames=frames2,geometry_sha256=sha(inp/'geometry.npz'))
campaign.HERE=fixture;campaign.INPUT_ROOT=fixture;campaign.OUT=fixture/'evidence-v1'
campaign.io=types.SimpleNamespace(verify=lambda:dict(identity='synthetic-only'),index=lambda c:info,load_frame=lambda frame,n:tuple(x.copy() for x in matrices[frame['step']]))
need(campaign.run('cho',0)==0,'Full synthetic record path');term=read(campaign.OUT/'cho-r0/terminal.json')
need(term['record_count']==15,'All fifteen synthetic endpoints')
a=load('lattice_synthetic_audit',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');a.guard=guard
for entry in term['frames']:
    r=read(campaign.OUT/entry['result_path']);need(sha(campaign.OUT/entry['result_path'])==entry['result_sha256'],'Synthetic custody')
    with np.load(campaign.OUT/r['trace_path'],allow_pickle=False) as t:
        H,chi=matrices[r['step']];need(a.quality(H,chi.astype(np.float64),t['final_q'].astype(np.float64),gold[r['step']])['joint_pass'],'Independent synthetic acceptance')
        need(len(t['checkpoint_q'])==r['counts']['H32_checkpoint'],'Synthetic checkpoint accounting')
    need(set(r['components_seconds'])==set(COMPONENTS),'All disjoint cost components')
for case in CASES:
    index=realio.index(case)
    for frame in index['frames']:realio.load_frame(frame,index['n'])
save(HERE/'PIPELINE_QUALIFICATION.json',dict(status='PASS_COMMON_ENDPOINT_POLICY_AND_SYNTHETIC_PIPELINE',policy_tests=tests,
    rational_synthetic_cases=len(synthetic_vectors),invalid_inputs_rejected=3,synthetic_endpoints=15,engine_tests=15,
    exposed_return_qualification=exposed,real_candidate_solves=0,real_input_frames=84,files={p.name:sha(p) for p in HERE.glob('*.py')},wall_seconds=time.monotonic()-START))
print('PASS_COMMON_ENDPOINT_POLICY_AND_SYNTHETIC_PIPELINE')
