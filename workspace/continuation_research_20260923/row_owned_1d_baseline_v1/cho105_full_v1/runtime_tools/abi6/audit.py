"""Source-level ABI6 terminal audit; no SDK, solver, q55 fixture, or custody claim."""
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import sys
import numpy as np
from scipy import sparse
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
N=105
OWNERS=35
F=np.float32
POISON=np.uint32(0xdeadbeef)
NUMERICS=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/numerics/screen_numerics.py'
NUMERICS_SHA='6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6'
PRIMITIVES=ROOT/'continuation_research_20260922/checkpoint_probe_v1/audit.py'
PRIMITIVES_SHA='79c8605663f85d1de16ddd2c07dc57d3f8413010394c600bee4f8810fbfb33da'
REDUCTION=HERE/'native_reduce_model.py'
REDUCTION_SHA='407014efec672a3a0667484cc6915633c8c00cf8b63bdfea63758cf2cbaf607c'
MATRIX=HERE.parents[1]/'source_tools/candidate-abi6-v1/matrix-arrays.npz'
MATRIX_SHA='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'
SOURCE_PINS={'kernel.csl': '7ce9288dea9049998df6c8dba1a87ad338c811a92eaeff749d557692bfbbf12d', 'layout.csl': 'e289fef3ce8f2d382f60ab5c75eeaf414ca67f4792e8c22716511a630f0f4fd7', 'third_party/cerebras_allreduce/pe.csl': '9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3', 'third_party/cerebras_allreduce/layout.csl': 'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}
SPEC={n:(e,'u4') for n,e in dict(pilot_input_bits=6,pilot_status=24,pilot_vectors=12,pilot_scalars=12,
    pilot_snapshots=9,operator_lifecycle=4,input_bits=3,output_bits=3,run_config=2,status=16,
    precheck_result=3,ready_result=3,done_result=3,csr_values=16,csr_rowptr=4).items()}
SPEC.update(pilot_time=(6,'u2'),time_words=(6,'u2'),csr_columns=(16,'u2'))

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def load(path,name,pin):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular pinned source')
    raw=path.read_bytes();need(identity(raw)['sha256']==pin,'Pinned auditor source '+name)
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;exec(compile(raw,str(path),'exec'),m.__dict__);return m

def helpers():
    return (load(NUMERICS,'full_p2_endpoint_helper',NUMERICS_SHA),
        load(PRIMITIVES,'full_p2_float_primitives',PRIMITIVES_SHA),load(REDUCTION,'full_p2_reduction',REDUCTION_SHA))

def authenticate_sources(source_root):
    """Exact reviewed math/collective bytes only; no complete candidate/build claim."""
    root=Path(source_root);ids={}
    for n,pin in SOURCE_PINS.items():
        p=root/n;need(p.is_file() and not p.is_symlink(),'Regular reviewed source '+n)
        ids[n]=identity(p.read_bytes());need(ids[n]['sha256']==pin,'Exact reviewed full P2 source '+n)
    return dict(status='PASS_REVIEWED_ABI6_MATH_AND_COLLECTIVE_SOURCES_ONLY',files=ids,
        complete_candidate_manifest_verified=False,compiled_bytes_verified=False,native_execution_proven=False)

def load_problem():
    """Exact represented CHO105 system and independent reference; identity order."""
    m,_,_=helpers()
    root=HERE.parents[1]/'fixture_tools/fixture-v1'
    raw_result=m.read(root/'result.json')
    need(m.digest(raw_result)=='2fb1f5ae1f3a5c3dc8a5207fd68a9241c018129c0842cabadfc0ec8e34b11f1d','Exact completed CHO preparation')
    record=m.json_load(raw_result)
    need(record['status']=='PASS_COMPLETE_CHO105_SOURCE_AND_REPRESENTED_REFERENCES','Qualified complete105 input/reference preparation')
    paths=dict(h32='solver-only/h32_csr.npz',chi='solver-only/solver-inputs.npz',permutation='solver-only/permutation.npz',reference='reference/represented-reference.npz')
    raw={}
    for name,path in paths.items():
        raw[name]=m.read(root/path);need(m.ident(raw[name])==record['outputs'][path],'Frozen complete CHO audit input '+name)
    h=sparse.load_npz(io.BytesIO(raw['h32']))
    need(h.shape==(105,105) and h.dtype==np.dtype('f4') and h.nnz==4239 and h.has_canonical_format and h.has_sorted_indices,'Complete canonical CHO H32')
    v=m.archive(raw['chi']);need(set(v)=={'chi','B','w'},'Input-only chi/B/w')
    for name in v:m.vector(v[name],(105,),'<f4',name)
    need(np.array_equal(v['B'].view('u4'),v['w'].view('u4')) and np.all(v['B']>0),'Positive exact B=w')
    perm=m.archive(raw['permutation']);need(set(perm)=={'new_to_old','old_to_new'},'Closed identity permutation')
    p,inverse=(m.vector(perm[name],(105,),'<i8',name) for name in ('new_to_old','old_to_new'))
    need(np.array_equal(p,np.arange(105)) and np.array_equal(inverse,p),'Only predetermined identity ordering')
    reference=m.archive(raw['reference']);qref=m.vector(reference['q_kkt'],(105,),'<f8','reference')
    multiplier=m.vector(reference['lambda_kkt'],(),'<f8','KKT multiplier')
    auxiliary=m.vector(reference['q_aux'],(105,),'<f8','Independent auxiliary charge')
    need(np.max(np.abs(qref-auxiliary))<=1e-10*max(1.0,float(np.max(np.abs(qref)))),'Independent KKT and auxiliary references agree')
    h64=h.astype('f8');chi=v['chi'].astype('f8')
    error=m.norm(np.append(h64@qref+chi+float(multiplier),math.fsum(map(float,qref))))/m.norm(chi)
    need(error<=1e-11 and abs(math.fsum(map(float,qref)))<=1e-10,'Independent represented KKT replay')
    raw['reference_audit']=raw_result
    matrix_raw=m.read(MATRIX);need(m.digest(matrix_raw)==MATRIX_SHA,'Frozen CHO CSR initializer archive')
    a=m.archive(matrix_raw);need(set(a)=={'csr_values','csr_columns','csr_rowptr'},'Three matrix arrays')
    need(a['csr_values'].shape==(35,196) and a['csr_values'].dtype==np.dtype('f4')
        and a['csr_columns'].shape==(35,196) and a['csr_columns'].dtype==np.dtype('u2')
        and a['csr_rowptr'].shape==(35,4) and a['csr_rowptr'].dtype==np.dtype('u4'),'Exact CHO row-owned ABI')
    data=[];indices=[];ptr=[0]
    for owner in range(35):
        rp=a['csr_rowptr'][owner];end=int(rp[-1]);need(rp[0]==0 and np.all(rp[1:]>=rp[:-1]) and end<=196,'Bounded complete row pointers')
        need(np.all(a['csr_values'][owner,end:].view('u4')==0) and np.all(a['csr_columns'][owner,end:]==0),'Zero inactive padding')
        for row in range(3):
            lo,hi=map(int,rp[row:row+2]);cols=a['csr_columns'][owner,lo:hi]
            need(np.all(cols<105) and np.all(cols[1:]>cols[:-1]),'Canonical complete row columns')
            data.extend(a['csr_values'][owner,lo:hi]);indices.extend(cols);ptr.append(len(data))
    need(np.array_equal(np.asarray(data,dtype='f4').view('u4'),h.data.view('u4'))
        and np.array_equal(indices,h.indices) and np.array_equal(ptr,h.indptr),'All4239 coefficient bits and identity coordinates')
    prefix=dict(csr_values=a['csr_values'][:,:16].copy().view('u4'),csr_columns=a['csr_columns'][:,:16].copy(),csr_rowptr=a['csr_rowptr'].copy())
    return dict(h64=h64,chi=chi,reference=qref,p=p,inverse=inverse,chi32_permuted=v['chi'].copy(),B32_permuted=v['B'].copy(),
        prefix=prefix,source_identities={k:m.ident(x) for k,x in raw.items()},matrix_archive=m.ident(matrix_raw),reference_kkt_relative_residual=error,
        cpu_trace_loaded=False,complete_chemistry_system=True,source_H64_reference_used_for_solver_acceptance=False)

def normalize(capture):
    need(set(capture)==set(SPEC),'Closed ABI6 terminal subset')
    out={}
    for n,(e,k) in SPEC.items():
        a=capture[n];need(isinstance(a,np.ndarray) and a.dtype==np.dtype(k) and a.shape in ((OWNERS,e),(5,7,e)),'Terminal shape/type '+n)
        out[n]=a.reshape(OWNERS,e).copy()
    return out

def clock(words,label):
    need(np.all(words[:-1]==0),label+' root-only timestamp')
    r=words[-1];begin=sum(int(r[j])<<(16*j) for j in range(3));end=sum(int(r[j+3])<<(16*j) for j in range(3))
    need(end>begin,label+' positive interval without observed wrap')
    return dict(start=begin,end=end,cycles=end-begin,performance_claimed=False)

def status_audit(capture,problem):
    c=normalize(capture);s=c['pilot_status'];root=s[-1]
    inputs=np.concatenate((problem['chi32_permuted'].reshape(OWNERS,3),problem['B32_permuted'].reshape(OWNERS,3)),axis=1).view('u4')
    need(np.array_equal(c['pilot_input_bits'],inputs),'Immutable full cold-solve chi/B echo')
    for n,w in {0:1,1:0,2:101,13:1,23:6}.items():need(np.all(s[:,n]==w),'Terminal common status '+str(n))
    need(np.all(s[:,6]==root[6]) and int(root[6]) in (1,2,3,4),'Consensus terminal reason')
    reason=int(root[6]);time=clock(c['pilot_time'],'Whole-solve')
    for n,bound in ((3,400),(4,400),(5,200),(8,8192),(9,200),(18,8192)):
        need(np.all(s[:,n]<=bound),'Bounded partial status '+str(n))
    need(np.all(s[:,4]<=s[:,3]) and np.all(s[:,18]<=s[:,8]),'Completed counts cannot exceed starts')
    if reason==3:
        return c,dict(reason=3,status='AUDITED_REPORTED_ERROR_OUTCOME',clean_checkpoint=False,
            source_error_is_not_sdk_failure=True,endpoint_acceptance_evaluated=False,
            partial_status_min=s.min(axis=0).tolist(),partial_status_max=s.max(axis=0).tolist(),whole_solve_clock=time)
    need(np.all(s==root),'Clean terminal status consensus')
    K,C,H,S,D,Q=map(int,root[[5,9,3,8,19,20]])
    zero=int(root[15]);need(zero in (0,1),'Zero-RHS flag')
    fixed={4:H,7:0,14:1,17:K,18:S,21:0,22:1}
    for i,w in fixed.items():need(int(root[i])==w,'Clean terminal counter '+str(i))
    if zero:
        need((K,C,H,S,D,Q,int(root[10]),int(root[11]),int(root[12]),int(root[16]))==(0,1,1,15,6,2,0,0,1,8),'Zero-RHS completed path ledger')
        need(reason in (1,4),'Only acceptance or zero-RHS failure')
    else:
        need(reason in (1,2) and 1<=K<=200 and (K+15)//16<=C<=K,'Nonzero completed solve bounds')
        need(H==K+C and int(root[11])==K and int(root[12])==C and int(root[10])==C-1,'Products/checkpoints/restarts')
        need(S==5*K+12*C+5 and Q==1+K+C and 4*K+5*C+2<=D<=4*K+6*C+2,'Known residual-update scalar ledger, skipped xi division allowed')
        trigger=int(root[16]);need(0<trigger<8 and bool(trigger&1)==(K%16==0) and bool(trigger&4)==(K==200),'Checkpoint trigger periodic/cap bits')
        need(bool(trigger&3),'Checkpoint has periodic or recursive trigger, unless cap') if K!=200 else None
        if reason==2:need(K==200,'Cap reason only at200 completed updates')
    lifecycle=np.asarray([H,H,H,0],dtype='u4');need(np.all(c['operator_lifecycle']==lifecycle),'Every operator completed, no cumulative errors')
    need(np.all(c['run_config']==np.asarray([H,0],dtype='u4')),'Final physical epoch/mode')
    expected=np.tile(np.asarray([1,1,0,5,H,0,1,1,1,3,0,1,0,0,3,1],dtype='u4'),(OWNERS,1))
    expected[:,10]=problem['prefix']['csr_rowptr'][:,3];expected[-1,12:14]=1
    need(np.array_equal(c['status'],expected),'Final all-owner operator protocol')
    for n,v in [('precheck_result',[H,0,0]),('ready_result',[35,35*H,0]),('done_result',[35,35*H,0])]:
        need(np.all(c[n]==np.asarray(v,dtype='f4').view('u4')),'Final collective '+n)
    for n in ('csr_values','csr_columns','csr_rowptr'):need(np.array_equal(c[n],problem['prefix'][n]),'Resident initializer prefix '+n)
    operator_time=clock(c['time_words'],'Final-H')
    return c,dict(reason=reason,status='PASS_COMPLETED_TERMINAL_LEDGER',clean_checkpoint=True,zero_rhs=bool(zero),
        updates=K,checkpoints=C,H_products=H,pilot_SUMs=S,divisions=D,square_roots=Q,division_count_is_bounded_not_exact=not bool(zero),
        whole_solve_clock=time,final_H_clock=operator_time,complete_runtime_matrix_persistence_verified=False)

def audit_terminal(capture,problem):
    m,f,red=helpers();c,ledger=status_audit(capture,problem)
    base=dict(terminal=ledger,native_execution_proven=False,hardware_execution=False,performance_claimed=False,
        complete_runtime_matrix_persistence_verified=False,whole_trajectory_replayed=False,
        initial_update_replayed=False,charge_projection_bitwise_replayed=False,
        source_build_raw_session_receipt_and_ack_required=True,full_solver_qualified=False)
    if ledger['reason']==3:return dict(base,status='AUDITED_REPORTED_ERROR_OUTCOME',endpoint_acceptance_evaluated=False)
    s=f.regular(c['pilot_scalars'][-1].copy().view('f4'))
    need(np.all(c['pilot_scalars']==c['pilot_scalars'][-1]),'Terminal scalar consensus')
    vectors=c['pilot_vectors'].copy().view('f4');q,r,p,v=[f.regular(vectors[:,o:o+3].reshape(N).copy()) for o in (0,3,6,9)]
    snaps=c['pilot_snapshots'];start=3 if ledger['zero_rhs'] else 0
    need(not np.any(snaps[:,start:]==POISON),'Required snapshots overwritten')
    if ledger['zero_rhs']:need(np.all(snaps[:,:3]==POISON) and np.all(q==0),'No Hp snapshot on cold zero-RHS path')
    raw_hq=f.regular(snaps[:,6:9].copy().view('f4').reshape(N))
    f.regular(snaps[:,3:6].copy().view('f4'))
    if not ledger['zero_rhs']:f.regular(snaps[:,:3].copy().view('f4'))
    need(np.array_equal(c['input_bits'].reshape(N),q.view('u4')) and np.array_equal(c['output_bits'].reshape(N),raw_hq.view('u4')),'Final Hq input/output snapshot aliases')
    need(s[0]>=0 and s[1]>0 and s[4]>=0 and s[6]>=0 and s[7]>=0,'Terminal scalar domains')
    need((s[0]==0)==ledger['zero_rhs'],'Denominator and zero-RHS flag agree')
    if not ledger['zero_rhs']:need(s[2]>0,'Last positive constrained rho')
    online=bool(s[4]<=F(5e-7) and s[7]<=F(2**-24))
    need(online==(ledger['reason']==1),'Reason agrees with reported unchanged online gate')
    def total(a):
        a=f.regular(a).reshape(OWNERS,3)
        return red.native_reduce(f.add(f.add(a[:,0],a[:,1]),a[:,2]))
    quotients=[]
    def quotient(value,numerator,denominator,label):
        error=abs(float(value)*float(denominator)-float(numerator))
        quotients.append(dict(operation=label,observed_quotient=float(value),numerator=float(numerator),denominator=float(denominator),equation_absolute_error=error))
        return value
    gradient=f.add(raw_hq,problem['chi32_permuted'])
    for field in (3,8):gradient=f.sub(gradient,quotient(s[field],total(gradient),F(N),'Final gradient projection'))
    f.same(v,gradient,'Terminal projected gradient from actual Hq/captured means')
    f.same(r,f.neg(gradient),'Terminal fresh residual')
    f.same(np.asarray(s[1]),np.asarray(total(problem['B32_permuted'])),'Constrained-Jacobi denominator')
    f.same(np.asarray(s[5]),np.asarray(total(q)),'Native-association charge sum')
    f.same(np.asarray(s[6]),np.asarray(total(np.abs(q))),'Native-association charge L1')
    if s[6]:quotient(s[7],abs(s[5]),s[6],'Scaled neutrality')
    else:need(s[5]==s[7]==0 and np.all(q==0),'Exact zero-charge branch')
    r2=total(f.mul(r,r));scale=1.0 if ledger['zero_rhs'] else float(s[0])
    conditional=dict(status='PASS_CONDITIONAL_FINAL_GRADIENT_REPLAY',gradient_and_residual_bits_replayed=True,
        conditioned_on_actual_Hq_and_captured_division_words=True,division_equation_diagnostics=quotients,
        norm_squared=float(r2),eta_squared_equation_absolute_error=abs(float(s[4])**2*scale**2-float(r2)),
        division_accuracy_certified=False,sqrt_accuracy_certified=False,final_p_is_not_asserted_restarted=True)
    q_original=q[problem['inverse']].copy();den=m.norm(m.project(problem['chi']))
    if den>0:quality,hq=m.quality(problem,q_original)
    else:
        hq=problem['h64']@q_original.astype('f8');g=m.project(hq+problem['chi']);qsum=math.fsum(map(float,q_original))
        l1=math.fsum(map(float,np.abs(q_original)));xi=abs(qsum)/l1 if l1 else 0.0
        error=float(np.max(np.abs(q_original.astype('f8')-problem['reference'])))
        quality=dict(true_projected_relative_residual=None,projected_gradient_norm=m.norm(g),charge_max_abs_error=error,
            scaled_neutrality=xi,charge_sum=qsum,normalization_Pchi_norm=0.0,
            endpoint_joint_pass=bool(np.all(g==0) and error<=1e-6 and xi<=2**-24),
            zero_normalizer_policy='Exact zero projected gradient; no invented relative residual')
    observed=raw_hq[problem['inverse']].astype('f8');error=observed-hq
    product=dict(raw_max_abs_error=float(np.max(np.abs(error))),raw_error_norm=m.norm(error),
        projected_error_relative_to_Pchi=m.norm(m.project(error))/den if den else None,descriptive_only=True)
    reason=ledger['reason']
    if reason==1:status='PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT' if quality['endpoint_joint_pass'] else 'FAIL_INDEPENDENT_ENDPOINT_GATES'
    elif reason==2:status='AUDITED_ITERATION_CAP_OUTCOME'
    else:status='AUDITED_ZERO_RHS_CHECKPOINT_FAILURE'
    return dict(base,status=status,endpoint_acceptance_evaluated=True,online_candidate_reported=online,
        online_and_independent_endpoint_pass=bool(reason==1 and quality['endpoint_joint_pass']),
        completed_scientific_nonacceptance=reason in (2,4),cap_is_not_sdk_failure=reason==2,
        endpoint=quality,conditional_replay=conditional,final_Hq_error=product,
        thresholds=dict(online_residual=5e-7,offline_residual=1e-6,charge_max_abs=1e-6,scaled_neutrality=2**-24),
        source_identities=problem.get('source_identities'),cpu_trace_or_q55_fixture_used=False)
