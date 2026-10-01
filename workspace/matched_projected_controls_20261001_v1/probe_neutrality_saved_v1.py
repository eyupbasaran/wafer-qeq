"""Post-hoc saved-vector diagnostic: exact dyadic sums and bounded P2 evolution.

This does not return a candidate, change a gate or resume the failed campaign.
All nine prescribed P2 states are retained; none is selected as a repaired solve.
"""
import math,time
from fractions import Fraction
import numpy as np
from common import *
import io_contract as io
START=time.monotonic();out=HERE/'saved-neutrality-probe-v1';out.mkdir();step=6
record=read(HERE/'evidence-v1/AuO-r0/projected-jacobi/frame-6/result.json')
tp=HERE/'evidence-v1'/record['trace_path'];need(sha(tp)==record['trace_sha256'],'Saved rejected trace')
with np.load(tp,allow_pickle=False) as t:q=t['final_q'].copy();cast=t['library_x'].astype(np.float32)
index=io.index('AuO');frame=next(x for x in index['frames'] if x['step']==step);H,chi=io.load_frame(frame,index['n'])
rf=next(x for x in read(HERE/'references-v1/AuO/INDEX.json')['frames'] if x['step']==step)
need(sha(HERE/rf['path'])==rf['sha256'],'Independent represented reference')
with np.load(HERE/rf['path'],allow_pickle=False) as z:reference=z['q_reference']
a=load('saved_neutrality_independent_audit',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');a.guard=lambda:need(time.monotonic()-START<60,'Probe bound')
def metrics(v):
    exact=[Fraction(float(x)) for x in v];total=sum(exact,Fraction());l1=sum(map(abs,exact),Fraction())
    s32=np.sum(v,dtype=np.float32);l132=np.sum(np.abs(v),dtype=np.float32);xi32=np.divide(abs(s32),l132,dtype=np.float32)
    return dict(exact_sum_numerator=total.numerator,exact_sum_denominator=total.denominator,exact_l1_numerator=l1.numerator,exact_l1_denominator=l1.denominator,
        exact_scaled_neutrality=float(abs(total)/l1),exact_neutrality_pass=bool(abs(total)*2**24<=l1),
        reported_sum32=float(s32),reported_scaled_neutrality32=float(xi32),reported_neutrality_pass=bool(xi32<=np.float32(2**-24)),
        rounding_error_sum32=float(Fraction(float(s32))-total),independent_quality=a.quality(H,chi.astype(np.float64),v.astype(np.float64),reference))
states=[];arrays={};seen={}
for k in range(9):
    a.guard();name=f'additional_p2_{k}';arrays[name]=q.copy();raw=q.tobytes();duplicate=seen.get(raw)
    states.append(dict(additional_P2_applications=k,first_equal_state=duplicate,**metrics(q)))
    seen.setdefault(raw,k);q=a.p2(q)
arrays['original_library_cast']=cast;cast_metrics=metrics(cast)
# Sum-only counterfactuals permute a fixed charge vector without changing any
# physical charge. These are not full original-order H gate evaluations.
v=arrays['additional_p2_0'];positive=np.flatnonzero(v>=0);negative=np.flatnonzero(v<0)
interleaved=[]
for i in range(max(len(positive),len(negative))):
    if i<len(positive):interleaved.append(int(positive[i]))
    if i<len(negative):interleaved.append(int(negative[i]))
orders={'original':np.arange(len(v)),'reverse':np.arange(len(v)-1,-1,-1),'ascending_absolute':np.argsort(abs(v),kind='stable'),'sign_interleaved':np.asarray(interleaved)}
permutations=[]
for name,p in orders.items():
    x=v[p];s=float(np.sum(x,dtype=np.float32));l1=float(np.sum(abs(x),dtype=np.float32));xi=float(np.float32(abs(s)/l1))
    permutations.append(dict(order=name,sum32=s,scaled_neutrality32=xi,reported_neutrality_pass=xi<=2**-24,
        exact_sum_unchanged=sum((Fraction(float(y)) for y in x),Fraction())==Fraction(states[0]['exact_sum_numerator'],states[0]['exact_sum_denominator'])))
    arrays['permutation_'+name]=p
with (out/'states.npz').open('xb') as f:np.savez_compressed(f,**arrays)
save(out/'RESULT.json',dict(status='PASS_POSTHOC_SAVED_VECTOR_DIAGNOSIS',source_trace_sha256=record['trace_sha256'],
    states=states,raw_cast=cast_metrics,sum_only_order_diagnostic=permutations,states_sha256=sha(out/'states.npz'),
    full_online_H_gate_recomputed=False,original_rejection_unchanged=True,candidate_runs=0,
    limitation='Exact sums of saved FP32 numbers; post-hoc diagnostic only, not a native result or accepted correction',wall_seconds=time.monotonic()-START))
print('RAW_CAST',cast_metrics)
for s in states:print('STATE',s['additional_P2_applications'],'repeat',s['first_equal_state'],'exact_xi',s['exact_scaled_neutrality'],'reported_xi',s['reported_scaled_neutrality32'],'joint',s['independent_quality']['joint_pass'])
print('ORDERS',permutations)
