"""Conditional saved-state replay for the L3 resident three-H diagnostic.

Raw native Hq and captured division words are inputs to the replay. No Kahan
substitution, gamma112 bound, solver, compiler, SDK, or initial-update claim.
Outer transport/receipt/ACK and raw wire custody must be proved separately.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ORIGINAL=ROOT/'continuation_research_20260922/checkpoint_probe_v1/audit.py'
ORIGINAL_SHA='79c8605663f85d1de16ddd2c07dc57d3f8413010394c600bee4f8810fbfb33da'
N=3000
OWNERS=1000
F=np.float32

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def load(path,name,pin=None):
    path=Path(path);raw=path.read_bytes()
    if pin:need(hashlib.sha256(raw).hexdigest()==pin,'Pinned auditor dependency '+name)
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;exec(compile(raw,str(path),'exec'),m.__dict__);return m

original=load(ORIGINAL,'resident_probe_original_audit',ORIGINAL_SHA)
regular,add,sub,mul,neg,same=(getattr(original,n) for n in ('regular','add','sub','mul','neg','same'))
load_problem=original.load_problem

def helper(name):
    meta=json.loads((HERE/'helpers.json').read_bytes());pin=meta['files'][name]
    path=HERE/name;raw=path.read_bytes()
    need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==pin,'Frozen helper '+name)
    return load(path,'resident_audit_'+name[:-3],pin['sha256'])

def total(v):
    v=regular(v);need(v.shape==(N,),'All3000 ordered entries')
    lanes=v.reshape(OWNERS,3)
    local=add(add(lanes[:,0],lanes[:,1]),lanes[:,2])
    return helper('native_reduce_model.py').native_reduce(local)

def check_status(capture,chi,B):
    extents=dict(pilot_input_bits=6,pilot_status=24,pilot_vectors=12,pilot_scalars=12,pilot_snapshots=9,pilot_time=6)
    for name,extent in extents.items():
        need(name in capture and capture[name].shape==(OWNERS,extent)
            and capture[name].dtype==np.dtype('u2' if name=='pilot_time' else 'u4'),'Exact ABI4 pilot shape '+name)
    expected=np.concatenate((chi.reshape(OWNERS,3),B.reshape(OWNERS,3)),axis=1).view('u4')
    need(np.array_equal(capture['pilot_input_bits'],expected),'Exact immutable chi/B input echo')
    need(not np.any(capture['pilot_snapshots']==np.uint32(0xdeadbeef)),'All nine snapshot words overwritten from poison')
    status=capture['pilot_status'];need(np.all(status==status[-1]),'All-owner terminal consensus')
    fixed={0:1,1:0,2:101,3:3,4:3,5:1,6:5,7:0,8:30,9:1,10:1,11:2,12:1,
        13:1,14:1,15:0,17:1,18:30,19:19,20:3,21:0,22:0,23:4}
    for index,value in fixed.items():need(np.all(status[:,index]==value),'Exact completed restart status '+str(index))
    need(int(status[-1,16]) in (16,18),'Forced update1 checkpoint trigger')
    need(np.all(capture['pilot_scalars']==capture['pilot_scalars'][-1]),'Global scalar consensus')
    s=regular(capture['pilot_scalars'][-1].copy().view('f4'))
    need(s[0]>0 and s[1]>0 and s[2]>0 and s[4]>=0 and s[6]>=0 and s[7]>=0,'Scalar domains')
    need(s[4]>F(5e-7) or s[7]>F(2**-24),'Unchanged online gate genuinely rejected checkpoint')
    need(np.all(capture['pilot_time'][:-1]==0),'Only root records pilot timestamps')
    return s

def h64_metrics(h,input_vector,observed,chi,label):
    """Descriptive exact represented-input product errors; no new acceptance gate."""
    h64=h.astype(np.float64);truth=np.asarray(h64@input_vector.astype(np.float64))
    value=observed.astype(np.float64);error=value-truth
    projected=error-np.mean(error);c=chi.astype(np.float64);c-=np.mean(c)
    denominator=float(np.linalg.norm(c));need(denominator>0,'Nonzero independent Pchi denominator')
    residual=value+chi.astype(np.float64);residual-=np.mean(residual)
    truth_norm=float(np.linalg.norm(truth))
    return dict(product=label,product_max_absolute_error=float(np.max(np.abs(error))),
        product_error_norm=float(np.linalg.norm(error)),
        relative_product_error=float(np.linalg.norm(error))/truth_norm if truth_norm else None,
        projected_product_error_relative_to_Pchi=float(np.linalg.norm(projected))/denominator,
        host_fp64_projected_gradient_proxy=float(np.linalg.norm(residual))/denominator if label=='checkpoint_Hq' else None,
        exact_represented_H_and_input_promoted_to_fp64=True,descriptive_only=True,
        arithmetic_association_replayed=False,numerical_acceptance_certified=False)

def audit(capture,h,chi,B):
    need(h.format=='csr' and h.shape==(N,N) and h.dtype==np.dtype('f4') and h.has_canonical_format
        and h.has_sorted_indices,'Represented canonical FP32 matrix')
    regular(h.data);regular(chi);regular(B)
    need(chi.shape==B.shape==(N,) and np.all(B>0),'Correct vector sizes and positive Jacobi B')
    native=helper('protocol_adapter.py').check_protocol(capture)
    s=check_status(capture,chi,B)
    vectors=capture['pilot_vectors'].copy().view('f4')
    q,r,p,hp=[regular(vectors[:,offset:offset+3].reshape(N).copy()) for offset in (0,3,6,9)]
    snapshots=capture['pilot_snapshots'].copy().view('f4')
    first_hp,q_pre,raw_hq=[regular(snapshots[:,offset:offset+3].reshape(N).copy()) for offset in (0,3,6)]
    quotients=[]
    def quotient(value,numerator,denominator,label):
        need(float(denominator)!=0 and np.isfinite(numerator),'Division diagnostic domain')
        error=abs(float(value)*float(denominator)-float(numerator))
        quotients.append(dict(operation=label,quotient=float(value),numerator=float(numerator),
            denominator=float(denominator),equation_absolute_error=error,
            equation_relative_error=error/abs(float(numerator)) if numerator!=0 else None))
        return value
    residual=add(raw_hq,chi)
    for field in (3,8):residual=sub(residual,quotient(s[field],total(residual),F(N),'fresh gradient projection'))
    same(r,neg(residual),'Fresh r from actual rawHq and two captured projection means')
    same(np.asarray(s[1]),np.asarray(total(B)),'Jacobi denominator')
    y=mul(B,r);c=quotient(s[9],total(y),s[1],'Constrained Jacobi correction')
    z=sub(y,mul(B,c))
    same(np.asarray(s[2]),np.asarray(total(mul(r,z))),'Restart rho')
    restarted=z
    for field in (10,11):restarted=sub(restarted,quotient(s[field],total(restarted),F(N),'restart p projection'))
    same(p,restarted,'Restart p uses z without stale beta')
    same(np.asarray(s[5]),np.asarray(total(q)),'Checkpoint q sum')
    same(np.asarray(s[6]),np.asarray(total(np.abs(q))),'Checkpoint q L1')
    if s[6]!=0:quotient(s[7],abs(s[5]),s[6],'Scaled neutrality')
    else:need(s[5]==0 and s[7]==0 and np.all(q==0),'Exact zero-charge branch')
    r2=total(mul(r,r))
    eta_squared_error=abs(float(s[4])**2*float(s[0])**2-float(r2))
    products=[h64_metrics(h,q,raw_hq,chi,'checkpoint_Hq'),h64_metrics(h,p,hp,chi,'restart_Hp')]
    return dict(status='PASS_CONDITIONAL_RESIDENT_RESTART_REPLAY_ONLY',entries=N,owners=OWNERS,lanes_per_owner=3,
        checkpoint_rejected=True,checkpoint_gradient_and_restart_bitwise=True,
        replay_conditioned_on_captured_Hq_and_division_words=True,division_equation_diagnostics=quotients,
        residual_squared_from_native_association=float(r2),eta_squared_equation_absolute_error=eta_squared_error,
        native_division_accuracy_certified=False,native_sqrt_accuracy_certified=False,
        source_protocol=native,products=products,
        initial_update_independently_replayed=False,charge_projection_bitwise_replayed=False,
        initial_Hp_independently_audited=False,initial_Hp_captured=True,
        precheckpoint_q_captured=True,precheckpoint_q_sum_fp64=float(np.sum(q_pre.astype(np.float64))),
        postcheckpoint_q_sum_fp64=float(np.sum(q.astype(np.float64))),
        all_floating_operations_independently_replayed=False,H_products_arithmetic_replayed=False,
        full_solver_qualified=False,native_execution_proven=False,performance_claimed=False,
        transport_raw_wire_and_acknowledged_custody_required=True)
