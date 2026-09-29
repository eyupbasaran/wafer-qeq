"""Independent saved source-derived dual history audit. No candidate imports/solves.

Reference equations: four FP64 H applications/frame. Endpoint diagnostics: five
additional FP64 H applications/frame, prospectively approved separately from
candidate work. CSR trace replay uses saved directions, never a new trajectory.
"""
import os
for _key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[_key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import time
START=time.perf_counter()
import argparse
from collections import Counter
import hashlib
import math
from pathlib import Path
import sys
import traceback
import numpy as np
import scipy
from scipy import sparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SHARED=ROOT.parent/'warm_start_v1/review'
HELPERS={
 'audit_common.py':'8b0751b39a652e901756b281177ef2adc9e0dbbf7661ab46f528c47670488b48',
 'check_equations.py':'f4d10316a8cdc27664f81f5662f540beb1281f853a89633e631f2902e696fba7',
 'independent_association.py':'1741e8cdf9612a9ceffc3f92046c3fea5d2fdd0d1a1ce354fe2ffe03d3e7ae2f'}
for _name,_pin in HELPERS.items():
    with (SHARED/_name).open('rb') as _f:
        if hashlib.file_digest(_f,'sha256').hexdigest()!=_pin:raise ValueError('Pinned independent helper '+_name)
sys.path.insert(0,str(SHARED))
from audit_common import Custody,Guard,archive,identity,need,outer_receipt,save
from check_equations import canonical,saved_equations,REF_KEYS
from independent_association import bits,kahan_rows,projector,online,sum32

F=np.float32
INPUTS=ROOT.parent/'warm_start_v1/inputs/evidence-v1'
PREP_SHA='2d4bb46381517a74dc7d1187e910792a5b29084532615feedbebffabc90584cb'
SEQ_SHA='98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b'
STOCK=ROOT.parents[1]/'research_question_20260909/workload_pilot/water3000_reconstruction_v1/fix_qeq_reaxff.cpp'
STOCK_SHA='4b73d235c90459b562a5844f6a03313c4a63619a0e496a6e3dda7d1b822edf03'
SHARED_PINS={
 'driver.py':'764aceb0b86b838734bbf8128999ef8398da57e8e7d94f451a7eeea427d31a22',
 'core.py':'0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a',
 'kahan_model.py':'79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958',
 'blocked_model.py':'6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452',
 'predictor.py':'aca7d1f7e8e35a961eca4c6987511f4d6fd09f489adc4a75662c77b533d3e199'}
STEPS=list(range(997,1017))
TRACE_KEYS={'x','r','z','d','Hd','rho','eta','alpha','beta','dHd','Hx0','bnorm'}
END_KEYS={'qraw','q','u','sum_s','sum_t','den','Hq','gradient','fresh','eta','charge_sum','charge_l1','xi'}
REF_COUNTS=dict(factorizations_started=2,factorizations_completed=2,solve_calls_started=2,
 solve_calls_completed=2,scalar_rhs_solutions_completed=3,validation_scalar_H_applications=4)
THRESHOLDS=dict(aux_relative_l2=1e-11,projected_eta=1e-11,neutrality_abs=1e-10,
 cross_q_scaled=1e-10,saved_kkt_full_relative_l2=1e-11)

class UnsupportedPartialAudit(ValueError):pass

def same(a,b,label):bits(np.asarray(a),np.asarray(b),label)
def mul(a,b):return np.multiply(a,b,dtype=F)
def add(a,b):return np.add(a,b,dtype=F)
def sub(a,b):return np.subtract(a,b,dtype=F)
def div(a,b):return np.divide(a,b,dtype=F)
def dot(a,b):return sum32(mul(a,b))
def norm(a):return np.sqrt(dot(a,a),dtype=F)

def counters(observed,expected,label):
    need(isinstance(observed,dict) and all(type(v) is int and v>=0 for v in observed.values()),label+' integer counters')
    need(observed==expected,label+' exact ledger')

def expected_aux_counts(k,n,nnz):
    return dict(initial_H_products=1,krylov_H_products=k,completed_updates=k,
        logical_sum_reductions=2+2*k,inverse_actions=1+k,inverse_scalar_multiplies=n*(1+k),
        vector_multiplies=3*n*k,vector_add_sub=n*(1+3*k),dot_scalar_multiplies=n*(2+2*k),
        scalar_divisions=1+3*k,scalar_square_roots=2+k,H_coefficient_multiplies=nnz*(1+k),
        source_returned_matvecs=1+k)

def stopping_contract(eta,status,imax=400):
    k=len(eta)-1
    need(0<=k<=imax-1 and np.all(eta[:-1]>F(1e-6)),'First source stopping crossing')
    expected='ITERATION_CAP' if k==imax-1 else 'SOURCE_TARGET'
    need(status==expected,'Source for-else cap precedence')
    if expected=='SOURCE_TARGET':need(eta[-1]<=F(1e-6),'Source terminal target')

def audit_auxiliary(H,b,B,x0,a,record,guard=lambda:None,imax=400):
    n=len(b);k=record['updates']
    need(type(k) is int and 0<=k<imax and set(a)==TRACE_KEYS,'Auxiliary closed trace/update count')
    for name,v in a.items():
        shape=((k+1,n) if name in ('x','r','z','d') else (k,n) if name=='Hd' else
               (n,) if name=='Hx0' else () if name=='bnorm' else (k+1,) if name in ('rho','eta') else (k,))
        need(v.dtype==F and v.shape==shape and np.isfinite(v).all(),'Auxiliary dtype/shape/finite '+name)
    guard();hx=H@x0;same(a['Hx0'],hx,'Paid initial Hx0')
    r=sub(b,hx);z=mul(B,r);d=z.copy();rho=dot(r,z);bnorm=norm(b)
    need(bnorm>0 and rho>=0,'Initial norm/weighted residual')
    same(a['bnorm'],bnorm,'RHS norm')
    for name,v in [('x',x0),('r',r),('z',z),('d',d),('rho',rho),('eta',div(np.sqrt(rho,dtype=F),bnorm))]:
        same(a[name][0],v,'Initial '+name)
    for i in range(k):
        guard();hd=H@a['d'][i];same(a['Hd'][i],hd,'Saved direction product')
        curv=dot(a['d'][i],hd);oldrho=a['rho'][i]
        need(curv>0 and oldrho>0,'Active positive curvature/rho')
        alpha=div(oldrho,curv);x=add(a['x'][i],mul(alpha,a['d'][i]))
        r=sub(a['r'][i],mul(alpha,hd));z=mul(r,B);rho=dot(r,z)
        need(rho>=0,'Nonnegative updated rho')
        beta=div(rho,oldrho);d=add(z,mul(beta,a['d'][i]));eta=div(np.sqrt(rho,dtype=F),bnorm)
        for name,v in [('dHd',curv),('alpha',alpha),('beta',beta)]:same(a[name][i],v,'Update scalar '+name)
        for name,v in [('x',x),('r',r),('z',z),('d',d),('rho',rho),('eta',eta)]:same(a[name][i+1],v,'Update endpoint '+name)
    stopping_contract(a['eta'],record['status'],imax)
    counters(record['counts'],expected_aux_counts(k,n,H.nnz),'Auxiliary')
    return dict(updates=k,initial_eta=float(a['eta'][0]),terminal_recursive_weighted_eta=float(a['eta'][-1]),
        source_status=record['status'],audit_trace_H_products=k+1,first_stop_verified=True)

def predict(sh,th):
    return (sub(mul(F(4),add(sh[0],sh[2])),add(mul(F(6),sh[1]),sh[3])),
            add(th[2],mul(F(3),sub(th[0],th[1]))))

def expected_check_counts(nnz,l1):
    c={}
    for purpose in ('rhs','charge','replacement'):
        for prefix in ('projection32_','sum32_projection_','division32_projection_','vector32_subtract_projection_'):
            c[prefix+purpose]=2
    for purpose in ('rhs','online_norm'):
        for prefix in ('dot32_','sum32_','sqrt32_'):c[prefix+purpose]=1
    c.update(vector32_multiply_dot_products=2,global_scalar_reductions_fp32=10,H32_checkpoint=1,
        coefficient_multiplications_checkpoint=nnz,kahan_products_checkpoint=1,kahan_add_sub_operations_checkpoint=4*nnz,
        vector32_add_checkpoint_gradient=1,vector32_negate_replacement=1,division32_online_ratio=1,
        vector32_abs_online_charge=1,sum32_online_charge=1,sum32_online_abs_charge=1,scalar32_abs_online_charge=1)
    if l1!=0:c['division32_online_neutrality']=1
    return c

def expected_extra(n,step):
    return dict(predictor_multiplies=3*n,predictor_add_sub=5*n,reconstruction_reductions=2,
        reconstruction_divisions=1,reconstruction_multiplies=n,reconstruction_subtracts=n,
        history_copy_elements=8*n,history_copy_bytes=32*n,history_persistent_bytes=32*n,
        history_zero_initialization_elements=8*n if step==997 else 0,rhs_s_negations=n,rhs_t_fill_elements=n,
        initial_x_copy_elements=2*n,initial_d_copy_elements=2*n,endpoint_copy_elements=2*n)

def model_setup(observed,H):
    lengths=np.diff(H.indptr)
    expected=dict(coefficient_products_per_call=int(H.nnz),add_sub_operations_per_call=4*int(H.nnz),
        accumulation_order='canonical CSR row order; zero initial sum and correction',
        persistent_numpy_bytes=int(H.nnz)*(np.dtype(np.intp).itemsize+H.indices.dtype.itemsize+H.data.dtype.itemsize),
        accumulator_bytes_per_call=8*H.shape[0],maximum_active_rows=int(np.count_nonzero(lengths)),
        maximum_row_entries=int(lengths.max(initial=0)),
        memory_note='CPU model only; array bytes exclude Python objects and transient gather/ufunc arrays; not a per-PE footprint')
    need(observed==expected,'Kahan setup component ledger')

def audit_endpoint(H,chi,s,t,e,rec,guard=lambda:None):
    need(set(e)==END_KEYS,'Endpoint closed inventory')
    for name,v in e.items():
        shape=(len(chi),) if name in ('qraw','q','Hq','gradient','fresh') else ()
        need(v.dtype==F and v.shape==shape and np.isfinite(v).all(),'Endpoint dtype/shape/finite '+name)
    ss,ts=sum32(s),sum32(t);need(ts!=0,'Nonzero t sum');u=div(ss,ts)
    qraw=sub(s,mul(u,t));q=projector(qraw);den=norm(projector(chi));need(den>0,'Projected RHS normalization')
    for name,v in [('sum_s',ss),('sum_t',ts),('u',u),('qraw',qraw),('q',q),('den',den)]:same(e[name],v,'Reconstruction '+name)
    guard();h=kahan_rows(H,q);out,passed=online(h,chi,q,den)
    mapping={'Hq':'Hq32','gradient':'g32','fresh':'r_fresh32','eta':'eta32',
             'charge_sum':'charge_sum32','charge_l1':'charge_l1_32','xi':'xi32'}
    for name,key in mapping.items():same(e[name],out[key],'Common check '+name)
    need(type(rec['online_pass']) is bool and rec['online_pass']==passed and
         rec['online']==dict(eta=float(e['eta']),xi=float(e['xi'])),'Recorded online predicate')
    counters(rec['check_counts'],expected_check_counts(H.nnz,e['charge_l1']),'Common check')
    model_setup(rec['kahan_setup'],H)
    return passed

def p64(v):return v-math.fsum(map(float,v))/len(v)
def norms(v):return dict(l2=float(np.linalg.norm(v)),max_abs=float(np.max(np.abs(v),initial=0.)))

def quality(q,Hq,chi,qref):
    den=float(np.linalg.norm(p64(chi)));g=p64(Hq+chi)
    total=math.fsum(map(float,q));l1=math.fsum(map(float,np.abs(q)))
    eta=float(np.linalg.norm(g)/den);error=float(np.max(np.abs(q-qref),initial=0.));xi=abs(total)/l1 if l1 else 0.
    gates=dict(projected_eta=eta<=1e-6,charge_max_error=error<=1e-6,scaled_neutrality=xi<=2**-24)
    return dict(projected_eta=eta,charge_max_abs_error=error,charge_sum=total,absolute_neutrality=abs(total),
        charge_l1=l1,scaled_neutrality=xi,gates=gates,joint_pass=all(gates.values()),
        old_absolute_neutrality_pass=abs(total)<=1e-10)

def endpoint_metrics(H,chi,B,s,t,rs_rec,rt_rec,e,qref,guard=lambda:None):
    """Five explicitly counted audit-only products; closure is diagnostic, no certificate."""
    A=H.astype(np.float64);c=chi.astype(np.float64);s=s.astype(np.float64);t=t.astype(np.float64)
    raw=e['qraw'].astype(np.float64);q=e['q'].astype(np.float64);u=float(e['u'])
    qstar=s-u*t;delta=q-qstar;products={}
    for name,v in [('s',s),('t',t),('qraw',raw),('q',q),('delta',delta)]:guard();products[name]=A@v
    rs=-c-products['s'];rt=-np.ones(len(c))-products['t'];den=float(np.linalg.norm(p64(c)))
    auxiliaries={}
    for label,r,recursive,b in [('s',rs,rs_rec,-c),('t',rt,rt_rec,-np.ones(len(c)))]:
        bnorm=float(np.linalg.norm(b));gap=recursive.astype(np.float64)-r
        auxiliaries[label]=dict(true_relative_l2=float(np.linalg.norm(r)/bnorm),
            true_weighted_eta=math.sqrt(math.fsum(map(float,B.astype(np.float64)*r*r)))/bnorm,
            recursive_gap=norms(gap),true_residual=norms(r))
    direct=p64(products['q']+c)
    aux_term=p64(-rs+u*rt);rounding_term=p64(products['delta'])
    formula=p64(u*np.ones(len(c))-rs+u*rt+products['delta']);closure=direct-formula
    need(np.isfinite(closure).all(),'Finite FP64 decomposition')
    return dict(raw=quality(raw,products['qraw'],c,qref),checked=quality(q,products['q'],c,qref),auxiliaries=auxiliaries,
        residual_decomposition=dict(equation='P(Hq+chi)=P(u*1-rs+u*rt+H*(q-(s-u*t)))',
            auxiliary_component_eta=float(np.linalg.norm(aux_term)/den),rounding_component_eta=float(np.linalg.norm(rounding_term)/den),
            direct_projected_eta=float(np.linalg.norm(direct)/den),fp64_closure=norms(closure),
            fp64_closure_relative_to_rhs=float(np.linalg.norm(closure)/den),
            qstar_to_checked=norms(delta),raw_to_checked=norms(q-raw),
            interpretation='FP64 equation-consistency diagnostic, not an FP32 rounding certificate or additional acceptance gate'),
        audit_metric_H_products=5)

def load_frame(custody,item):
    step=item['step'];folder=INPUTS/f'frame-{step}'
    ref=custody.read(folder/'result.json',item['result_sha256'])
    need(ref['schema']=='temporal-represented-h32-reference-v1' and ref['status']=='PASS_REPRESENTED_H32_REFERENCE' and
         ref['case_id']==f'R1_{step}' and ref['timestep']==step and ref['failed_gates']==[] and
         ref['thresholds']==THRESHOLDS and ref['counts']==REF_COUNTS and all(v is True for v in ref['gates'].values()),'Pinned reference metadata')
    wanted={'solver-only/h32_csr.npz','solver-only/solver-inputs.npz','solver-only/manifest.json','reference/reference-vectors.npz'}
    need(set(ref['outputs'])==wanted,'Reference output map')
    for name,spec in ref['outputs'].items():custody.bind(folder/name,spec=spec)
    bundle=folder/'solver-only';m=custody.read(bundle/'manifest.json',item['manifest_sha256'])
    need(set(m)=={'schema','case_id','files','n','nnz','vector_names','vector_dtype'} and
         m['schema']=='temporal-fp32-solver-only-v1' and m['case_id']==f'R1_{step}' and type(m['n']) is int and m['n']==3000 and
         type(m['nnz']) is int and m['nnz']>0 and m['vector_names']==['chi','B','w'] and m['vector_dtype']=='float32' and
         set(m['files'])=={'h32_csr.npz','solver-inputs.npz'},'Closed isolated solver manifest')
    need({p.name for p in bundle.iterdir()}=={'manifest.json','h32_csr.npz','solver-inputs.npz'},'Closed solver directory')
    for name,pin in m['files'].items():custody.bind(bundle/name,pin)
    raw=archive(bundle/'h32_csr.npz',{'data','indices','indptr','format','shape'})
    need(raw['format'].item()==b'csr' and np.array_equal(raw['shape'],[m['n'],m['n']]),'CSR storage header')
    H=sparse.csr_matrix((raw['data'],raw['indices'],raw['indptr']),shape=(m['n'],m['n']));canonical(H,F)
    need(H.nnz==m['nnz'],'Matrix size');z=archive(bundle/'solver-inputs.npz',{'chi','B','w'})
    for name,v in z.items():need(v.dtype==F and v.shape==(m['n'],) and np.isfinite(v).all(),'Solver vector '+name)
    same(z['B'],(1./H.diagonal().astype(np.float64)).astype(F),'Jacobi construction');same(z['w'],z['B'],'Jacobi w')
    need(np.all(z['B']>0),'Positive Jacobi')
    refs=archive(folder/'reference/reference-vectors.npz',REF_KEYS)
    return H,z,m,refs

def aggregate(frames):
    groups={}
    for name,selected in [('all',frames),('bootstrap',[f for f in frames if f['step']<=1000]),('evaluation',[f for f in frames if f['step']>=1001])]:
        aux=Counter();check=Counter();extra=Counter()
        for frame in selected:
            for a in frame['auxiliary'].values():aux.update(a['counts'])
            check.update(frame['check_counts']);extra.update({k:v for k,v in frame['extra_counts'].items() if k!='history_persistent_bytes'})
        groups[name]=dict(auxiliary=dict(aux),check=dict(check),extra=dict(extra),frames=len(selected))
    return groups

def perform(args,guard):
    custody=Custody();own={}
    for name,pin in HELPERS.items():custody.bind(SHARED/name,pin)
    own['audit.py']=custody.bind(Path(__file__),args.audit_sha256)['sha256']
    own['AUDIT_PLAN.md']=custody.bind(HERE/'AUDIT_PLAN.md',args.audit_plan_sha256)['sha256']
    for name in ('plan','kernel','driver'):custody.bind(ROOT/('PLAN.md' if name=='plan' else name+'.py'),getattr(args,name+'_sha256'))
    custody.bind(STOCK,STOCK_SHA)
    for name,pin in SHARED_PINS.items():custody.bind(ROOT.parent/'linear_q_v1/candidate'/name,pin)
    candidate=custody.read(args.candidate,args.candidate_sha256);outer=custody.read(args.candidate_outer,args.candidate_outer_sha256)
    need(candidate['runtime']['numpy']==np.__version__ and candidate['runtime']['scipy']==scipy.__version__,
         'Same NumPy/SciPy versions required for bitwise host CSR/sum replay')
    run=args.candidate.parent
    outer_receipt(outer,180,ROOT/'driver.py',{'--output':run,'--plan-sha256':args.plan_sha256,
        '--kernel-sha256':args.kernel_sha256,'--driver-sha256':args.driver_sha256})
    need(candidate['reference_reads']==candidate['child_processes']==0 and candidate['performance_result'] is None and
         candidate['accepted_quality_claim'] is False and candidate['source_sha256']==STOCK_SHA and candidate['sequence_sha256']==SEQ_SHA and
         candidate['shared_pins']==SHARED_PINS,'Candidate scope/source identity')
    for name in ('plan','kernel','driver'):need(candidate[name+'_sha256']==getattr(args,name+'_sha256'),'Candidate code pin')
    for key in ('wall_seconds','cpu_seconds'):need(0<=candidate[key]<=outer[key]+1e-6 and candidate[key]<=170,'Candidate resource '+key)
    for key in ('sampled_rss_bytes','sampled_output_bytes'):need(type(candidate[key]) is int and 0<=candidate[key]<=2*1024**3,'Candidate bounded '+key)
    intent=custody.read(run/'intent.json')
    need(intent['status']=='STARTED' and intent['frames']==[] and intent['first_online_failure_step'] is None,'Zero-call intent')
    for key in ('reference_reads','child_processes','performance_result','plan_sha256','kernel_sha256','driver_sha256',
                'source_sha256','sequence_sha256','shared_pins','accepted_quality_claim'):need(intent[key]==candidate[key],'Intent identity '+key)
    if candidate['status']!='COMPLETE_SOURCE_SCREEN':raise UnsupportedPartialAudit('Partial/cap/breakdown preserved; complete proof unsupported')
    need([f['step'] for f in candidate['frames']]==STEPS and all(f['status']=='SOURCE_PAIR_COMPLETE' for f in candidate['frames']),'All twenty completed source pairs')
    need({p.name for p in run.iterdir()}=={'intent.json','result.json',*[f'frame-{s}' for s in STEPS]},'Closed candidate output')
    prep=custody.read(INPUTS/'result.json',PREP_SHA)
    need(prep['status']=='PASS_TWENTY_REPRESENTED_REFERENCES' and [f['step'] for f in prep['frames']]==STEPS and
         prep['solver_sequence_sha256']==SEQ_SHA and prep['counts']=={k:20*v for k,v in REF_COUNTS.items()},'Qualified fixed preparation')
    seq=custody.read(INPUTS/'solver-sequence.json',SEQ_SHA)
    need(seq==dict(schema='temporal-previous-charge-inputs-v1',frames=[dict(step=f['step'],manifest_sha256=f['manifest_sha256']) for f in prep['frames']]),'Fixed reference-free sequence')
    save(args.output/'intent.json',dict(candidate=args.candidate_sha256,candidate_outer=args.candidate_outer_sha256,
        preparation=PREP_SHA,sequence=SEQ_SHA,auditor=own,helpers=HELPERS,production_invocations=0,
        prospective_audit_per_frame=dict(reference_H=4,metric_H=5,kahan_H=1,auxiliary_H='2+saved_updates')))
    sh=np.zeros((4,3000),F);th=np.zeros_like(sh);frames=[];sourceframes=[];first_online=None;first_invalid=None
    total_H=Counter()
    for item,brief in zip(prep['frames'],candidate['frames']):
        guard();step=item['step'];folder=run/f'frame-{step}'
        need({p.name for p in folder.iterdir()}=={'result.json','incoming.npz','s.npz','t.npz','endpoint.npz','history-after.npz'},'Closed completed frame')
        rec=custody.read(folder/'result.json',brief['result_sha256'])
        need(rec['step']==step and rec['status']=='SOURCE_PAIR_COMPLETE' and rec['active_rhs']=='t' and
             rec['own_history_steps']==list(range(max(997,step-4),step))[::-1] and set(rec['auxiliary'])=={'s','t'},'Source frame identity/own history')
        for key in ('status','auxiliary','online_pass','check_counts','extra_counts'):need(brief[key]==rec[key],'Frame summary '+key)
        H,z,m,refs=load_frame(custody,item);n=H.shape[0]
        need(rec['bundle_sha256']==item['manifest_sha256'] and rec['bundle_manifest']==m,'Candidate isolated input identity')
        reference_report=saved_equations(H,z['chi'],refs,guard);total_H['reference_equation_H64']+=4
        custody.bind(folder/'incoming.npz',rec['incoming_sha256']);incoming=archive(folder/'incoming.npz',{'sh','th','s0','t0'})
        for name,v in [('sh',sh),('th',th)]:same(incoming[name],v,'Owned history '+name)
        s0,t0=predict(sh,th);same(incoming['s0'],s0,'Source s predictor');same(incoming['t0'],t0,'Source t predictor')
        endpoints={};residuals={};reports={}
        for label,b,x0 in [('s',np.negative(z['chi'],dtype=F),s0),('t',np.full(n,-1,F),t0)]:
            ar=rec['auxiliary'][label];need(ar['status']=='SOURCE_TARGET','Complete auxiliary source target')
            custody.bind(folder/(label+'.npz'),ar['vectors_sha256']);a=archive(folder/(label+'.npz'),TRACE_KEYS)
            reports[label]=audit_auxiliary(H,b,z['B'],x0,a,ar,guard)
            endpoints[label]=a['x'][-1].copy();residuals[label]=a['r'][-1].copy()
            total_H['trace_CSR_H32']+=reports[label]['audit_trace_H_products']
        custody.bind(folder/'endpoint.npz',rec['endpoint_sha256']);e=archive(folder/'endpoint.npz',END_KEYS)
        passed=audit_endpoint(H,z['chi'],endpoints['s'],endpoints['t'],e,rec,guard);total_H['endpoint_Kahan_H32']+=1
        if not passed and first_online is None:first_online=step
        need(rec['quality_chain_eligible']==(first_online is None),'Recorded online dependent eligibility')
        counters(rec['extra_counts'],expected_extra(n,step),'Predictor/reconstruction/history')
        for j in range(3,0,-1):sh[j]=sh[j-1];th[j]=th[j-1]
        sh[0]=endpoints['s'];th[0]=endpoints['t']
        custody.bind(folder/'history-after.npz',rec['history_after_sha256']);after=archive(folder/'history-after.npz',{'sh','th'})
        same(after['sh'],sh,'Committed source s history');same(after['th'],th,'Committed source t history')
        metrics=endpoint_metrics(H,z['chi'],z['B'],endpoints['s'],endpoints['t'],residuals['s'],residuals['t'],e,refs['q_kkt'],guard)
        total_H['endpoint_metric_H64']+=5
        good=passed and metrics['checked']['joint_pass']
        if not good and first_invalid is None:first_invalid=step
        frame=dict(step=step,trace=reports,reference_equations=reference_report,online_pass=passed,
            common_online=dict(eta=float(e['eta']),xi=float(e['xi'])),metrics=metrics,
            pointwise_joint_pass=good,dependent_sequence_valid=first_invalid is None,
            false_online_acceptance=bool(passed and not metrics['checked']['joint_pass']))
        frames.append(frame);sourceframes.append(rec)
        save(args.output/f'frame-{step}.json',frame)
    need(candidate['first_online_failure_step']==first_online,'First online failure latch')
    costs=aggregate(sourceframes);need(candidate['aggregate']==costs,'Exact bootstrap/evaluation/all cost aggregation')
    groups={}
    for name,selected in [('all',frames),('bootstrap',frames[:4]),('evaluation',frames[4:])]:
        c=costs[name]
        groups[name]=dict(candidate_counts=c,total_candidate_H=c['auxiliary']['source_returned_matvecs']+c['check']['H32_checkpoint'],
            total_logical_reductions=c['auxiliary']['logical_sum_reductions']+c['check']['global_scalar_reductions_fp32']+c['extra']['reconstruction_reductions'],
            online_passes=sum(f['online_pass'] for f in selected),offline_checked_passes=sum(f['metrics']['checked']['joint_pass'] for f in selected),
            pointwise_joint_passes=sum(f['pointwise_joint_pass'] for f in selected),dependent_valid_frames=sum(f['dependent_sequence_valid'] for f in selected),
            raw_offline_passes=sum(f['metrics']['raw']['joint_pass'] for f in selected),
            false_online_acceptances=sum(f['false_online_acceptance'] for f in selected))
    guard();custody.postcheck(guard)
    return dict(status='PASS_INDEPENDENT_SOURCE_DUAL_HISTORY_AUDIT',audit_correctness_pass=True,
        scientific_sequence_quality_pass=first_invalid is None,first_online_failure_step=first_online,first_invalid_quality_step=first_invalid,
        frames=frames,groups=groups,audit_H_products=dict(total_H),audit_H_total=sum(total_H.values()),
        candidate_or_reference_solves=0,candidate_imports=0,inputs=custody.files,auditor=own,
        limitations=['Source-formula FP32 host screen, not stock double/MPI bitwise emulation.',
        'Five endpoint metric and four reference H products/frame are audit-only, not candidate cost.',
        'An invalid dependent sequence is not a same-quality speedup denominator.',
        'Numerical gates are not chemical acceptance, physical trajectory validity, native latency or an SPD certificate.'])

def main():
    p=argparse.ArgumentParser()
    for name in ('candidate','candidate-outer','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('candidate','candidate-outer','plan','kernel','driver','audit','audit-plan'):p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--allowance',type=float,default=170)
    args=p.parse_args();args.output.mkdir(exist_ok=False);guard=Guard(args.output,START,args.allowance)
    try:
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):result=perform(args,guard)
        rc=0
    except BaseException as exc:
        result=dict(status='UNSUPPORTED_PARTIAL_EVIDENCE' if isinstance(exc,UnsupportedPartialAudit) else 'FAIL_INDEPENDENT_AUDIT',
            audit_correctness_pass=False,scientific_sequence_quality_pass=False,error=repr(exc),traceback=traceback.format_exc());rc=2
    result['resources']=guard.report();result['runtime']=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__)
    save(args.output/'result.json',result)
    try:guard.last=-math.inf;guard()
    except BaseException as exc:save(args.output/'final_resource_failure.json',dict(error=repr(exc)));return 2
    return rc

if __name__=='__main__':raise SystemExit(main())
