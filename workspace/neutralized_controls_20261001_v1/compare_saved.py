"""No new solves: parent byte identity and exact one-pass cycle witness."""
import time
from fractions import Fraction
import numpy as np
from common import *
START=time.monotonic();out=HERE/'saved-comparison-v1';out.mkdir();n=0
for case in ('water','cho'):
    for rep in range(5):
        t=read(HERE/f'evidence-v1/{case}-r{rep}/terminal.json')
        for entry in t['frames']:
            path=HERE/'evidence-v1'/entry['result_path'];r=read(path);prior=read(INPUT_ROOT/'evidence-v1'/entry['result_path'])
            need(sha(path)==entry['result_sha256'],'Current record identity')
            need(r['neutrality_corrections']==0 and r['trace_sha256']==prior['trace_sha256'],'No correction and exact parent trace bytes')
            need(sha(HERE/'evidence-v1'/r['trace_path'])==r['trace_sha256']==sha(INPUT_ROOT/'evidence-v1'/prior['trace_path']),'Actual old/new raw trace hashes')
            for k in ('status','stop','counts','inverse_calls','inverse_initializations','total_H','history_steps','checkpoints','input_sha256','factor_sha256'):
                need(r[k]==prior[k],'Same parent numerical record '+k)
            n+=1
need(n==900,'All completed parent traces')
rp=HERE/'evidence-v1/AuO-r0/projected-jacobi/frame-13/result.json';r=read(rp);tp=HERE/'evidence-v1'/r['trace_path']
need(sha(tp)==r['trace_sha256'],'Rejected fixed-point source')
with np.load(tp,allow_pickle=False) as t:
    q=t['final_q'].copy();need(all(x.tobytes()==q.tobytes() for x in t['checkpoint_q'][1:]),'Three identical failed return states')
    need(all(x.tobytes()==t['checkpoint_Hq'][1].tobytes() for x in t['checkpoint_Hq'][1:]),'Identical saved full H products')
states=[q.copy()];rows=[]
for k in range(5):
    q=states[-1];s=np.sum(q,dtype=np.float32);mean=np.divide(s,np.float32(len(q)),dtype=np.float32)
    exact=sum((Fraction(float(x)) for x in q),Fraction())
    rows.append(dict(pass_count=k,sum32=float(s),exact_sum_numerator=exact.numerator,exact_sum_denominator=exact.denominator,
        equal_initial=q.tobytes()==states[0].tobytes()))
    if k<4:states.append(np.subtract(q,mean,dtype=np.float32))
need(states[2].tobytes()==states[0].tobytes() and states[4].tobytes()==states[0].tobytes(),'P2 fixed-point witness')
with (out/'cycle.npz').open('xb') as f:np.savez_compressed(f,states=np.stack(states))
save(out/'RESULT.json',dict(status='PASS_ALL_900_PARENT_TRACES_AND_FIXED_POINT',same_parent_trace_count=n,
    numerical_record_fields_equal=True,completed_case_corrections=0,cycle_rows=rows,
    one_pass_period=1 if states[1].tobytes()==states[0].tobytes() else 2,
    P2_fixed_point=True,further_identical_P2_cannot_change_output=True,source_trace_sha256=r['trace_sha256'],cycle_sha256=sha(out/'cycle.npz'),
    limitation='Deterministic current FP32 operator only; no timing equivalence, alternative correction impossibility or native reduction claim',wall_seconds=time.monotonic()-START))
print('PASS',n,'P1_PERIOD',1 if states[1].tobytes()==states[0].tobytes() else 2,rows)
