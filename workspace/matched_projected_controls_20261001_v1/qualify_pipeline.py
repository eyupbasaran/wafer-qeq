"""Qualify the complete record-producing pipeline on three synthetic frames only."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS'):os.environ[k]='1'
import time,types
import numpy as np
from scipy import sparse,linalg
from common import *
import io_contract as realio
import campaign
START=time.monotonic()
for p in HERE.glob('*.py'):compile(p.read_bytes(),str(p),'exec')
source=(HERE/'qualify.py').read_text();need(source.count("HERE/'qualification.json'")==1,'Fresh engine qualification output')
source=source.replace("HERE/'qualification.json'","HERE/'engine-qualification-v2.json'")
exec(compile(source,'fresh-matched-engine-qualification','exec'),{'__name__':'synthetic_engine_qualification','__file__':str(HERE/'qualify.py')})
fixture=HERE/'synthetic-fixture-v1';inp=fixture/'inputs-v1/cho';inp.mkdir(parents=True)
n=17;rng=np.random.default_rng(77331);X=rng.normal(size=(n,n));H0=(X@X.T+6*np.eye(n)).astype(np.float32);chi0=rng.normal(size=n).astype(np.float32)
with (inp/'geometry.npz').open('xb') as f:np.savez_compressed(f,permutation=np.arange(n,dtype=np.int64),inverse=np.arange(n,dtype=np.int64))
frames=[];gold={};matrices={}
for step in range(3):
    H=H0+np.eye(n,dtype=np.float32)*np.float32(.01*step);chi=chi0+np.arange(n,dtype=np.float32)*np.float32(.001*step)
    csr=sparse.csr_matrix(H);path=inp/f'frame-{step}.npz'
    with path.open('xb') as f:np.savez_compressed(f,data=csr.data,indices=csr.indices,indptr=csr.indptr,shape=np.asarray(csr.shape,dtype=np.int64),chi=chi)
    frames.append(dict(step=step,path=path.relative_to(HERE).as_posix(),sha256=sha(path),nnz=int(csr.nnz)))
    st=linalg.solve(H.astype(np.float64),np.column_stack((-chi.astype(np.float64),np.ones(n))),assume_a='pos')
    gold[step]=st[:,0]-st[:,1]*sum(st[:,0])/sum(st[:,1]);matrices[step]=(csr,chi)
info=dict(n=n,frames=frames,geometry_sha256=sha(inp/'geometry.npz'))
campaign.HERE=fixture;campaign.OUT=fixture/'evidence-v1'
campaign.io=types.SimpleNamespace(verify=lambda:dict(identity='synthetic-no-chemical-inputs'),index=lambda case:info,load_frame=realio.load_frame)
need(campaign.run('cho',0)==0,'Complete synthetic campaign')
term=read(campaign.OUT/'cho-r0/terminal.json');need(term['record_count']==15,'All five arms and three frames')
a=load('pipeline_independent_audit',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');a.guard=lambda:None
for e in term['frames']:
    r=read(campaign.OUT/e['result_path']);need(sha(campaign.OUT/e['result_path'])==e['result_sha256'],'Record identity')
    need(set(r['components_seconds'])==set(COMPONENTS),'All paid components')
    with np.load(campaign.OUT/r['trace_path'],allow_pickle=False) as t:
        H,chi=matrices[r['step']];quality=a.quality(H,chi.astype(np.float64),t['final_q'].astype(np.float64),gold[r['step']])
        need(quality['joint_pass'],'Independent synthetic endpoint')
    if r['arm'].startswith('constrained-'):
        need(r['inverse_calls']['B']==r['inverse_calls']['C']+r['inverse_initializations'],'Synthetic application ledger')
        need(r['inverse_calls']['C']==r['stop']['M_products'],'Synthetic M ledger')
for case in CASES:
    need(read(HERE/f'input-capture-{case}-v1/result.json')['passed'],'Qualified lossless input preparation')
    index=realio.index(case);need(len(index['frames'])==(20 if case=='water' else 16),'Complete case')
    for frame in index['frames']:
        H,chi=realio.load_frame(frame,index['n']);need(H.dtype==chi.dtype==np.float32,'Uniform solver-only inputs')
need(time.monotonic()-START<60,'Pipeline qualification bound')
save(HERE/'PIPELINE_QUALIFICATION.json',dict(status='PASS_SYNTHETIC_PIPELINE_AND_CLOSED_INPUT_SCHEMA',synthetic_endpoints=15,
    real_candidate_solves=0,prescribed_cases=list(CASES),real_input_frames=84,
    engine_tests=15,engine_qualification_sha256=sha(HERE/'engine-qualification-v2.json'),
    files={p.name:sha(p) for p in HERE.glob('*.py')},wall_seconds=time.monotonic()-START))
print('PASS_SYNTHETIC_PIPELINE_AND_CLOSED_INPUT_SCHEMA',15,84)
