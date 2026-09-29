"""Independent saved charge-controlled auxiliary-refinement audit.

No candidate imports, factorization, solve, trajectory, or reference generation.
Saved products are replayed explicitly and charged as audit work, not production.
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
import importlib.util
import math
from pathlib import Path
import sys
import traceback
import numpy as np
import scipy

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PRIOR=ROOT.parent/'source_dual_history_v1/review/audit.py'
PRIOR_SHA='06d0b563392f4f896f3f903dd9eaa65ca26342913e92fddd77243abe0c03f37a'
with PRIOR.open('rb') as _stream:
    if hashlib.file_digest(_stream,'sha256').hexdigest()!=PRIOR_SHA:
        raise ValueError('Pinned independent source-audit helper')
_spec=importlib.util.spec_from_file_location('independent_prior_auxiliary_audit',PRIOR)
old=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(old)
F=np.float32
need=old.need
same=old.same
mul,add,sub,div,dot,norm=old.mul,old.add,old.sub,old.div,old.dot,old.norm
Custody,Guard,archive,save=old.Custody,old.Guard,old.archive,old.save
SOLVE_KEYS=old.TRACE_KEYS|{'b','x0','rho_target'}
CHECK_KEYS={'qraw','u','sum_s','sum_t','q','Hq','g','r_fresh','eta','charge_sum','l1','xi','den'}
RESIDUAL_KEYS={'x','Hx','r','z','rho0','rho_target'}
COMMIT_KEYS={'s_before','t_before','delta_s','delta_t','s','t'}


class UnsupportedPartialAudit(ValueError):
    """Preserve adverse partials without asserting a complete arithmetic proof."""


def arrays_contract(arrays,shapes,label):
    need(isinstance(arrays,dict) and set(arrays)==set(shapes),label+' exact array keys')
    for name,shape in shapes.items():
        v=arrays[name]
        need(isinstance(v,np.ndarray) and v.dtype==F and v.shape==shape and np.isfinite(v).all(),
             label+' shape/dtype/finite '+name)


def target_contract(rho,eta,mode,status,remaining,fresh_target=None):
    """First predicate crossing precedes the cap, including the last update."""
    k=len(rho)-1
    need(type(remaining) is int and 0<=remaining<=400 and 0<=k<=remaining,'Solve update budget')
    need(mode in ('source','correction'),'Fixed auxiliary solve mode')
    target=F(fresh_target) if mode=='correction' and fresh_target is not None else mul(F(.01),rho[0]) if mode=='correction' else F(0)
    hits=(rho<=target) if mode=='correction' else (eta<=F(1e-6))
    need(not bool(np.any(hits[:-1])),'First inner crossing: no continuation past target')
    expected='INNER_CANDIDATE' if bool(hits[-1]) else 'INNER_UPDATE_CAP'
    need(status==expected and (bool(hits[-1]) or k==remaining),'Target-before-cap status')
    return target


def audit_solve(H,b,B,x0,a,*,mode,status,remaining,updates,fresh_target=None,guard=lambda:None):
    """Replay each saved PCG update; never choose or generate a new iterate."""
    n=len(b);k=updates
    need(type(k) is int and 0<=k<=remaining<=400,'Completed auxiliary updates')
    shapes={name:((k+1,n) if name in ('x','r','z','d') else (k,n) if name=='Hd' else
                  (n,) if name in ('b','x0','Hx0') else () if name in ('bnorm','rho_target') else
                  (k+1,) if name in ('rho','eta') else (k,)) for name in SOLVE_KEYS}
    arrays_contract(a,shapes,'Auxiliary solve')
    same(a['b'],b,'Solve RHS custody');same(a['x0'],x0,'Solve start custody')
    guard();hx=H@x0;same(a['Hx0'],hx,'Paid initial CSR Hx')
    r=sub(b,hx);z=mul(B,r);rho=dot(r,z);bnorm=norm(b)
    need(bnorm>=0 and (bnorm>0 or not np.any(r!=F(0))) and rho>=0 and (rho>0 or not np.any(r!=F(0))),
         'Positive norm and no false zero preconditioned residual')
    same(a['bnorm'],bnorm,'Solve RHS norm')
    values={'x':x0,'r':r,'z':z,'d':z,'rho':rho,'eta':div(np.sqrt(rho,dtype=F),bnorm) if bnorm!=0 else F(0)}
    for name,value in values.items():same(a[name][0],value,'Initial '+name)
    for i in range(k):
        guard();hd=H@a['d'][i];same(a['Hd'][i],hd,'Saved CSR direction product')
        curv=dot(a['d'][i],hd);oldrho=a['rho'][i]
        need(curv>0 and oldrho>0,'Active positive curvature and rho')
        alpha=div(oldrho,curv)
        x=add(a['x'][i],mul(alpha,a['d'][i]))
        r=sub(a['r'][i],mul(alpha,hd));z=mul(B,r);rho=dot(r,z)
        need(rho>=0 and (rho>0 or not np.any(r!=F(0))),'Updated rho is not falsely zero')
        beta=div(rho,oldrho);direction=add(z,mul(beta,a['d'][i]))
        eta=div(np.sqrt(rho,dtype=F),bnorm)
        for name,value in {'alpha':alpha,'beta':beta,'dHd':curv}.items():same(a[name][i],value,'Saved scalar '+name)
        for name,value in {'x':x,'r':r,'z':z,'d':direction,'rho':rho,'eta':eta}.items():
            same(a[name][i+1],value,'Saved update '+name)
    target=target_contract(a['rho'],a['eta'],mode,status,remaining,fresh_target)
    same(a['rho_target'],target,'Fixed relative rho target')
    return dict(updates=k,status=status,mode=mode,initial_eta=float(a['eta'][0]),terminal_eta=float(a['eta'][-1]),
                initial_rho=float(a['rho'][0]),terminal_rho=float(a['rho'][-1]),target=float(target),
                audit_CSR_H32=k+1,first_inner_crossing_verified=True,terminal_beta_direction_verified=True)


def audit_residual(H,b,B,x,a,guard=lambda:None):
    n=len(b);arrays_contract(a,{k:() if k in ('rho0','rho_target') else (n,) for k in RESIDUAL_KEYS},'Fresh residual')
    same(a['x'],x,'Fresh residual exact auxiliary endpoint')
    guard();h=old.kahan_rows(H,x);r=sub(b,h);z=mul(B,r);rho=dot(r,z)
    for name,value in [('Hx',h),('r',r),('z',z),('rho0',rho)]:same(a[name],value,'Fresh residual '+name)
    same(a['rho_target'],mul(F(.01),rho),'Fresh residual target')
    need(rho>=0 and (rho>0 or not np.any(r!=F(0))),'Nonzero fresh residual cannot have zero rho')
    return bool(not np.any(r!=F(0)))


def audit_commit(s,t,ds,dt,a,active=None):
    n=len(s);arrays_contract(a,{k:(n,) for k in COMMIT_KEYS},'Auxiliary commit')
    active={'s':True,'t':True} if active is None else active
    for name,value in [('s_before',s),('t_before',t),('delta_s',ds),('delta_t',dt),
                       ('s',add(s,ds) if active['s'] else s),('t',add(t,dt) if active['t'] else t)]:same(a[name],value,'Commit '+name)
    changed=not(np.array_equal(a['s'].view(np.uint32),s.view(np.uint32)) and
                np.array_equal(a['t'].view(np.uint32),t.view(np.uint32)))
    return changed


def audit_check(H,chi,s,t,a,guard=lambda:None):
    n=len(chi);arrays_contract(a,{k:(n,) if k in ('qraw','q','Hq','g','r_fresh') else () for k in CHECK_KEYS},'Charge checkpoint')
    ss,ts=old.sum32(s),old.sum32(t);need(ts!=0,'Nonzero charge reconstruction denominator')
    u=div(ss,ts);raw=sub(s,mul(u,t));q=old.projector(raw);den=norm(np.negative(old.projector(chi),dtype=F))
    for name,value in [('sum_s',ss),('sum_t',ts),('u',u),('qraw',raw),('q',q),('den',den)]:same(a[name],value,'Charge reconstruction '+name)
    guard();h=old.kahan_rows(H,q)
    if den!=0:out,passed=old.online(h,chi,q,den)
    else:
        g=add(h,chi);fresh=np.negative(old.projector(g),dtype=F);eta=norm(fresh)
        ss=old.sum32(q);l1=old.sum32(np.abs(q));xi=div(abs(ss),l1) if l1 else F(0)
        out=dict(Hq32=h,g32=g,r_fresh32=fresh,eta32=eta,charge_sum32=ss,charge_l1_32=l1,xi32=xi)
        passed=bool(eta<=F(5e-7) and xi<=F(2**-24))
    mapping={'Hq':'Hq32','g':'g32','r_fresh':'r_fresh32','eta':'eta32','charge_sum':'charge_sum32','l1':'charge_l1_32','xi':'xi32'}
    for name,key in mapping.items():same(a[name],out[key],'Charge checkpoint '+name)
    return passed


class Ledger:
    """Source-derived event grammar, not imported candidate counters."""
    def __init__(self,n,nnz):
        self.n=n;self.nnz=nnz
        self.c={g:Counter() for g in ('auxiliary','charge','extra')}
    def inc(self,group,**values):self.c[group].update(values)
    def result(self):return {g:dict(v) for g,v in self.c.items()}
    def projection(self,purpose):
        self.c['charge'].update({prefix+purpose:2 for prefix in
            ('projection32_','sum32_projection_','division32_projection_','vector32_subtract_projection_')})
        self.inc('charge',global_scalar_reductions_fp32=2)
    def norm(self,purpose):
        self.c['charge'].update({prefix+purpose:1 for prefix in ('dot32_','sum32_','sqrt32_')})
        self.inc('charge',vector32_multiply_dot_products=1,global_scalar_reductions_fp32=1)
    def prediction(self):
        n=self.n;self.inc('extra',predictor_multiplies=3*n,predictor_add_sub=5*n,rhs_s_negations=n,rhs_t_fill_elements=n)
        self.projection('initial');self.inc('charge',vector32_negate_initial=1);self.norm('recursive_denominator')
    def solve(self,k,role,bnorm):
        n=self.n;self.inc('auxiliary',pcg_invocations=1,initial_x_copy_elements=n,initial_H_products=1,
            source_returned_matvecs=1,H_coefficient_multiplies=self.nnz,vector_add_sub=n,
            inverse_actions=1,inverse_scalar_multiplies=n,initial_d_copy_elements=n,
            dot_scalar_multiplies=2*n,logical_sum_reductions=2,scalar_square_roots=1)
        self.c['auxiliary']['source_initial_H_products' if role=='initial' else 'correction_initial_H_products']+=1
        if bnorm!=0:self.inc('auxiliary',scalar_square_roots=1,scalar_divisions=1)
        if k:self.inc('auxiliary',attempted_updates=k,krylov_H_products=k,source_returned_matvecs=k,
            H_coefficient_multiplies=k*self.nnz,dot_scalar_multiplies=2*n*k,logical_sum_reductions=2*k,
            scalar_divisions=3*k,scalar_square_roots=k,vector_multiplies=3*n*k,vector_add_sub=3*n*k,
            inverse_actions=k,inverse_scalar_multiplies=n*k,completed_updates=k)
        self.inc('extra',trace_copy_elements=7*n+2+k*(5*n+5))
    def residual(self):
        n=self.n;self.inc('auxiliary',fresh_residual_H_products=1,H_coefficient_multiplies=self.nnz,
            kahan_residual_add_sub_operations=4*self.nnz,vector_add_sub=n,inverse_actions=1,
            inverse_scalar_multiplies=n,dot_scalar_multiplies=n,logical_sum_reductions=1,scalar_multiplies=1)
    def check(self,den,l1):
        n=self.n;self.inc('extra',reconstruction_reductions=2,reconstruction_divisions=1,
            reconstruction_multiplies=n,reconstruction_subtracts=n)
        self.projection('charge_checkpoint')
        self.inc('charge',H32_checkpoint=1,coefficient_multiplications_checkpoint=self.nnz,
            kahan_products_checkpoint=1,kahan_add_sub_operations_checkpoint=4*self.nnz,
            vector32_add_checkpoint_gradient=1,vector32_negate_replacement=1)
        self.projection('replacement');self.norm('online_norm')
        if den!=0:self.inc('charge',division32_online_ratio=1)
        self.inc('charge',vector32_abs_online_charge=1,sum32_online_charge=1,sum32_online_abs_charge=1,
            global_scalar_reductions_fp32=2,scalar32_abs_online_charge=1)
        if l1!=0:self.inc('charge',division32_online_neutrality=1)


def exact(actual,expected,label):
    need(type(actual) is type(expected),label+' type')
    if isinstance(expected,dict):
        need(set(actual)==set(expected),label+' keys')
        for k,v in expected.items():exact(actual[k],v,label+'.'+k)
    elif isinstance(expected,list):
        need(len(actual)==len(expected),label+' length')
        for i,v in enumerate(expected):exact(actual[i],v,label+str(i))
    else:need(actual==expected,label+' value')


class Events:
    def __init__(self,events,ledger):self.events=events;self.i=0;self.ledger=ledger
    def take(self,kind,label,updates,before=None):
        need(self.i<len(self.events),'Missing event '+label)
        a,m=self.events[self.i];self.i+=1
        need(m['kind']==kind and m['label']==label,'Exact event order '+label)
        exact(m['counts_before'],self.ledger.result() if before is None else before,'Event starting cost '+label)
        return a,m
    def end(self,m,details,updates):
        exact(m,dict(details,kind=m['kind'],label=m['label'],counts_before=m['counts_before'],
            counts_after=self.ledger.result(),cumulative_updates=dict(updates)),'Complete event metadata')


def audit_frame_events(H,z,sh,th,events,record,qref=None,guard=lambda:None):
    """Consume a closed saved event stream, including completed adverse frames."""
    n=len(z['chi']);ledger=Ledger(n,H.nnz);stream=Events(events,ledger);updates=dict(s=0,t=0)
    audit_H=Counter();solve_reports=[];checks=[]
    a,m=stream.take('prediction','predictor',updates)
    shapes={k:(4,n) if k in ('sh','th') else () if k=='den' else (n,) for k in
        ('sh','th','s0','t0','b_s','b_t','projected_rhs','den')}
    arrays_contract(a,shapes,'Prediction')
    s,t=old.predict(sh,th);bs=np.negative(z['chi'],dtype=F);bt=np.full(n,-1,F)
    pr=np.negative(old.projector(z['chi']),dtype=F);den=norm(pr)
    for name,value in [('sh',sh),('th',th),('s0',s),('t0',t),('b_s',bs),('b_t',bt),('projected_rhs',pr),('den',den)]:
        same(a[name],value,'Prediction '+name)
    ledger.prediction();stream.end(m,{},updates)
    ends=dict(s=s,t=t);rhs=dict(s=bs,t=bt)
    def solve(label,role,round_index,b,x0,target=None):
        tag=label+('-initial' if role=='initial' else f'-refine-{round_index:02d}')
        v,meta=stream.take('solve',tag,updates)
        if meta.get('status')=='NUMERICAL_BREAKDOWN':raise UnsupportedPartialAudit('Saved incomplete PCG '+tag)
        budget=400-updates[label];need(budget>0,'No solve after RHS exhausted')
        k=meta['updates'];mode='source' if role=='initial' else 'correction'
        report=audit_solve(H,b,z['B'],x0,v,mode=mode,status=meta['status'],remaining=budget,
                           updates=k,fresh_target=target,guard=guard)
        updates[label]+=k;ledger.solve(k,role,v['bnorm'])
        stream.end(meta,dict(rhs=label,role=role,round=round_index,
            target_mode='SOURCE_ETA_1E6' if role=='initial' else 'RHO_FRACTION_001',
            status=meta['status'],budget=budget,updates=k),updates)
        audit_H['saved_CSR_H32']+=k+1;solve_reports.append(dict(label=tag,**report))
        return v['x'][-1]
    ends['s']=solve('s','initial',0,bs,s);ends['t']=solve('t','initial',0,bt,t)
    unchanged=False
    for round_index in range(9):
        v,meta=stream.take('check',f'check-{round_index:02d}',updates)
        accepted=audit_check(H,z['chi'],ends['s'],ends['t'],v,guard)
        ledger.check(v['den'],v['l1'])
        stream.end(meta,dict(round=round_index,accepted=accepted,eta=float(v['eta']),xi=float(v['xi']),
                            auxiliaries_unchanged=unchanged),updates)
        audit_H['charge_Kahan_H32']+=1
        check=dict(round=round_index,online_pass=accepted,eta_online=float(v['eta']),xi_online=float(v['xi']))
        if qref is not None:
            guard();hq64=H.astype(np.float64)@v['q'].astype(np.float64)
            check['quality']=old.quality(v['q'].astype(np.float64),hq64,z['chi'].astype(np.float64),qref)
            audit_H['charge_quality_H64']+=1
        checks.append(check)
        if accepted:status,reason='FIRST_ACCEPTED','UNCHANGED_FINAL_CHARGE_GATE'
        elif all(k==400 for k in updates.values()):status,reason='BOTH_UPDATE_CAP','CUMULATIVE_400_PER_RHS'
        elif round_index==8:status,reason='ROUND_CAP','EIGHT_REFINEMENT_ROUNDS'
        elif unchanged:status,reason='STAGNATION','BOTH_AUXILIARY_BITS_UNCHANGED'
        else:status=None
        if status is not None:break
        next_round=round_index+1;previous=dict(ends);deltas={};dispositions={};round_before=ledger.result()
        for label in ('s','t'):
            r,rm=stream.take('residual',f'{label}-residual-{next_round:02d}',updates)
            if rm.get('disposition')=='NUMERICAL_BREAKDOWN':raise UnsupportedPartialAudit('Saved incomplete residual')
            if updates[label]==400:
                arrays_contract(r,{'x':(n,)},'Budget-exhausted residual witness');same(r['x'],ends[label],'Frozen auxiliary')
                disposition='BUDGET_EXHAUSTED'
            else:
                zero=audit_residual(H,rhs[label],z['B'],ends[label],r,guard)
                ledger.residual();audit_H['fresh_auxiliary_Kahan_H32']+=1
                disposition='EXACT_ZERO' if zero else 'ACTIVE'
            stream.end(rm,dict(rhs=label,round=next_round,disposition=disposition),updates)
            dispositions[label]=disposition
            if disposition=='ACTIVE':
                ledger.inc('auxiliary',correction_zero_start_fill_elements=n)
                delta=solve(label,'refinement',next_round,r['r'],np.zeros(n,F),r['rho_target'])
                ends[label]=add(ends[label],delta);ledger.inc('extra',correction_commit_adds=n)
            else:
                delta=np.zeros(n,F);ledger.inc('extra',skipped_delta_fill_elements=n)
            deltas[label]=delta
        c,cm=stream.take('commit',f'round-{next_round:02d}',updates,before=round_before)
        unchanged=not audit_commit(previous['s'],previous['t'],deltas['s'],deltas['t'],c,
                                   {label:dispositions[label]=='ACTIVE' for label in ('s','t')})
        stream.end(cm,dict(round=next_round,dispositions=dispositions,unchanged=unchanged,
            counts_scope='entire_round_including_nested_residual_and_solve_events'),updates)
    need(stream.i==len(events),'No extra events after first terminal charge check')
    for key,value in [('status',status),('reason',reason),('updates',updates),('refinement_rounds',round_index)]:
        exact(record[key],value,'Frame final '+key)
    metadata=[m for _,m in events]
    exact(record['kernel_events'],metadata,'Returned event ledger')
    exact(record['solves'],[m for m in metadata if m['kind']=='solve'],'Returned solve ledger')
    exact(record['checks'],[m for m in metadata if m['kind']=='check'],'Returned check ledger')
    return dict(status=status,reason=reason,updates=updates,refinement_rounds=round_index,
        charge_checks=checks,solve_traces=solve_reports,audit_H_products=dict(audit_H),
        kernel_counts=ledger.result(),endpoint=dict(ends,q=v['q']),first_online_return_verified=True,
        all_events_consumed=True,full_completed_cost_grammar_verified=True)


def captured_arrays(custody,folder,spec,filename,keys):
    need(set(spec)=={'arrays_file','arrays_sha256','array_inventory'} and spec['arrays_file']==filename,
         'Closed array receipt '+filename)
    custody.bind(folder/filename,spec['arrays_sha256']);arrays=archive(folder/filename,keys)
    exact(spec['array_inventory'],{k:dict(shape=list(v.shape),dtype=str(v.dtype)) for k,v in arrays.items()},
          'Captured inventory '+filename)
    return arrays


def load_events(custody,folder,receipts):
    events=[];names=set()
    for i,receipt in enumerate(receipts):
        need(set(receipt)=={'index','kind','label','arrays_file','arrays_sha256','metadata_file','metadata_sha256'},'Closed event receipt')
        label=receipt['label'];kind=receipt['kind']
        need(type(label) is str and label and all(c.isalnum() or c in '-_' for c in label) and
             kind in ('prediction','solve','residual','commit','check'),'Safe recognized event')
        stem=f'{i:03d}-{label}'
        exact(receipt['index'],i,'Contiguous event index')
        need(receipt['arrays_file']=='events/'+stem+'.npz' and receipt['metadata_file']=='events/'+stem+'.json','Exact event paths')
        meta=custody.read(folder/receipt['metadata_file'],receipt['metadata_sha256'])
        need(set(meta)=={'index','kind','label','arrays_file','arrays_sha256','array_inventory','metadata'},'Closed event metadata receipt')
        for key in ('index','kind','label','arrays_sha256'):exact(meta[key],receipt[key],'Event repeated '+key)
        need(meta['arrays_file']==stem+'.npz','Adjacent event archive basename')
        need(isinstance(meta['array_inventory'],dict),'Event declared inventory')
        a=captured_arrays(custody,folder/'events',{k:meta[k] for k in ('arrays_file','arrays_sha256','array_inventory')},
                          stem+'.npz',set(meta['array_inventory']))
        names.update((stem+'.npz',stem+'.json'));events.append((a,meta['metadata']))
    need({p.name for p in (folder/'events').iterdir()}==names,'Closed ordered event directory')
    return events


def outer_contract(outer,candidate,args):
    stopped=candidate['status']=='STOPPED_RELIABLE_AUXILIARY_SEQUENCE'
    need(candidate['status'] in ('COMPLETE_RELIABLE_AUXILIARY_SEQUENCE','STOPPED_RELIABLE_AUXILIARY_SEQUENCE'),
         'Complete or recognized stopped scientific capture')
    exact(outer['returncode'],3 if stopped else 0,'Candidate process scientific disposition')
    exact(outer['passed'],not stopped,'Outer rc-zero pass semantics')
    # A clean rc3 is an expected adverse scientific stop, never an outer PASS.
    # Validate that distinction first; reuse only the unchanged lifecycle/CLI gate.
    checked=dict(outer,passed=True,returncode=0)
    old.outer_receipt(checked,180,ROOT/'driver.py',{'--output':args.candidate.parent,
        '--plan-sha256':args.plan_sha256,'--kernel-sha256':args.kernel_sha256,'--driver-sha256':args.driver_sha256})


def aggregate(records):
    groups={}
    for name,chosen in [('all',records),('bootstrap',[r for r in records if r['step']<=1000]),
                        ('evaluation',[r for r in records if r['step']>=1001])]:
        counts={k:Counter() for k in ('auxiliary','charge','extra')}
        for record in chosen:
            for k in counts:counts[k].update(record['counts'][k])
        groups[name]=dict(counts={k:dict(v) for k,v in counts.items()},frames=len(chosen),complete_cost_ledger=True)
    return groups


def perform(args,guard):
    custody=Custody();custody.bind(PRIOR,PRIOR_SHA)
    for name,pin in old.HELPERS.items():custody.bind(old.SHARED/name,pin)
    own={name:custody.bind(HERE/name,pin)['sha256'] for name,pin in
         [('audit.py',args.audit_sha256),('AUDIT_PLAN.md',args.audit_plan_sha256)]}
    for name in ('plan','kernel','driver'):
        custody.bind(ROOT/('PLAN.md' if name=='plan' else name+'.py'),getattr(args,name+'_sha256'))
    custody.bind(old.STOCK,old.STOCK_SHA)
    for name,pin in old.SHARED_PINS.items():custody.bind(ROOT.parent/'linear_q_v1/candidate'/name,pin)
    candidate=custody.read(args.candidate,args.candidate_sha256)
    outer=custody.read(args.candidate_outer,args.candidate_outer_sha256)
    outer_contract(outer,candidate,args);run=args.candidate.parent
    need(candidate['runtime']['numpy']==np.__version__ and candidate['runtime']['scipy']==scipy.__version__,
         'Same numerical runtime required for host bitwise replay')
    exact(candidate['expected_steps'],old.STEPS,'Fixed twenty cases')
    exact(candidate['bootstrap_steps'],old.STEPS[:4],'Bootstrap cases');exact(candidate['evaluation_steps'],old.STEPS[4:],'Evaluation cases')
    exact(candidate['shared_pins'],old.SHARED_PINS,'Pinned closed solver loader')
    need(candidate['source_sha256']==old.STOCK_SHA and candidate['sequence_sha256']==old.SEQ_SHA,'Fixed source/sequence')
    exact(candidate['reference_reads'],0,'No candidate reference reads');exact(candidate['child_processes'],0,'No hidden child')
    need(candidate['performance_result'] is None and candidate['accepted_quality_claim'] is False and
         candidate['candidate_charges_drive_source_MD'] is False,'No unqualified performance/MD claim')
    for name in ('plan','kernel','driver'):need(candidate[name+'_sha256']==getattr(args,name+'_sha256'),'Candidate code pin')
    for key in ('wall_seconds','cpu_seconds'):
        need(type(candidate[key]) in (int,float) and math.isfinite(candidate[key]) and
             0<=candidate[key]<=min(170,outer[key]+1e-6),'Whole candidate measured bound '+key)
    for key in ('sampled_rss_bytes','sampled_output_bytes'):
        need(type(candidate[key]) is int and 0<=candidate[key]<=2*1024**3,'Sampled candidate bound '+key)
    intent=custody.read(run/'intent.json')
    need(intent['status']=='STARTED' and intent['passed'] is False and intent['frames']==[] and
         intent['frame_invocations_started']==0,'Pre-execution intent')
    for key in ('expected_steps','bootstrap_steps','evaluation_steps','plan_sha256','kernel_sha256','driver_sha256',
                'sequence_sha256','shared_pins','source_sha256','reference_reads','child_processes','performance_result',
                'accepted_quality_claim','candidate_charges_drive_source_MD'):
        exact(intent[key],candidate[key],'Intent identity '+key)
    briefs=candidate['frames'];need(isinstance(briefs,list) and 1<=len(briefs)<=20,'Bounded nonempty frame capture')
    exact([b['step'] for b in briefs],old.STEPS[:len(briefs)],'No skipped/reordered/retried frame')
    exact(candidate['frame_invocations_started'],len(briefs),'One invocation per captured frame')
    need({p.name for p in run.iterdir()}=={'intent.json','result.json',*[f"frame-{b['step']}" for b in briefs]},
         'Closed candidate output; reject final-resource failure or unexpected artifacts')
    prep=custody.read(old.INPUTS/'result.json',old.PREP_SHA)
    need(prep['status']=='PASS_TWENTY_REPRESENTED_REFERENCES' and prep['solver_sequence_sha256']==old.SEQ_SHA and
         prep['counts']=={k:20*v for k,v in old.REF_COUNTS.items()} and [f['step'] for f in prep['frames']]==old.STEPS,
         'Pinned qualified reference preparation')
    seq=custody.read(old.INPUTS/'solver-sequence.json',old.SEQ_SHA)
    exact(seq,dict(schema='temporal-previous-charge-inputs-v1',frames=[dict(step=f['step'],manifest_sha256=f['manifest_sha256'])
                                                                  for f in prep['frames']]),'Reference-free sequence closure')
    save(args.output/'intent.json',dict(candidate=args.candidate_sha256,candidate_outer=args.candidate_outer_sha256,
        preparation=old.PREP_SHA,sequence=old.SEQ_SHA,auditor=own,independent_helper=PRIOR_SHA,
        production_invocations=0,audit_only_H_recipe=dict(reference_equation_H64='4 per visited frame',
            saved_CSR_H32='one per saved initial/direction product',fresh_auxiliary_Kahan_H32='one per active/exact-zero residual',
            charge_Kahan_H32='one per checkpoint',charge_quality_H64='one per checkpoint')))
    sh=np.zeros((4,3000),F);th=np.zeros_like(sh);frames=[];records=[];totalH=Counter();first_invalid=None
    for item,brief in zip(prep['frames'],briefs):
        guard();step=item['step'];folder=run/f'frame-{step}';rec=custody.read(folder/'result.json',brief['result_sha256'])
        if rec['status']=='NUMERICAL_BREAKDOWN':raise UnsupportedPartialAudit('Numerical breakdown captured; complete arithmetic proof unsupported')
        accepted=rec['status']=='FIRST_ACCEPTED'
        need(accepted or step==briefs[-1]['step'],'No continuation after scientific stop')
        need(rec['step']==step and rec['case_id']==f'R1_{step}' and rec['phase']==('bootstrap' if step<=1000 else 'evaluation') and
             rec['failure_stage'] is None and rec.get('partial_costs_not_certified',False) is False,'Completed frame identity')
        exact(rec['own_history_steps'],list(range(max(997,step-4),step))[::-1],'Owned history IDs')
        exact(brief,dict(step=step,status=rec['status'],reason=rec['reason'],result_sha256=brief['result_sha256'],counts=rec['counts'],
            history_committed=accepted,partial_costs_not_certified=False),'Exact frame summary')
        names={'intent.json','result.json','incoming.npz','endpoint.npz','events'}|({'history-after.npz'} if accepted else set())
        need({p.name for p in folder.iterdir()}==names,'Closed completed frame')
        fi=custody.read(folder/'intent.json')
        need(fi['status']=='STARTED' and fi['event_receipts']==[] and fi['history_committed'] is False and
             fi['failure_stage']=='load_input' and fi['counts']==dict(auxiliary={},charge={},extra={}), 'Before-load frame intent')
        for key in ('step','case_id','phase','bundle_sha256','own_history_steps'):exact(fi[key],rec[key],'Frame intent '+key)
        H,z,m,refs=old.load_frame(custody,item)
        need(rec['bundle_sha256']==item['manifest_sha256'] and rec['bundle_manifest']==m,'Candidate exact represented input')
        reference=old.saved_equations(H,z['chi'],refs,guard);totalH['reference_equation_H64']+=4
        incoming=captured_arrays(custody,folder,rec['incoming'],'incoming.npz',{'s_history','t_history'})
        arrays_contract(incoming,{'s_history':(4,3000),'t_history':(4,3000)},'Owned incoming history')
        same(incoming['s_history'],sh,'Independent s history chain');same(incoming['t_history'],th,'Independent t history chain')
        events=load_events(custody,folder,rec['event_receipts'])
        report=audit_frame_events(H,z,sh,th,events,rec,refs['q_kkt'],guard)
        endpoints=report.pop('endpoint')
        e=captured_arrays(custody,folder,rec['endpoint'],'endpoint.npz',{'s','t','q'})
        arrays_contract(e,{k:(3000,) for k in e},'Complete endpoint')
        for key,value in endpoints.items():same(e[key],value,'Final exact endpoint '+key)
        counts=report.pop('kernel_counts');history=dict(history_zero_initialization_elements=24000 if step==997 else 0,
            history_copy_elements=24000 if accepted else 0,history_copy_bytes=96000 if accepted else 0)
        need(not set(history)&set(counts['extra']),'History/kernel counter domains disjoint');counts['extra'].update(history)
        exact(rec['counts'],counts,'Complete frame candidate cost');exact(rec['history_persistent_bytes'],96000,'Private eight-vector history bytes')
        exact(rec['history_committed'],accepted,'Only acceptance commits histories')
        if accepted:
            sh=np.concatenate((e['s'][None,:],sh[:3]),axis=0);th=np.concatenate((e['t'][None,:],th[:3]),axis=0)
            after=captured_arrays(custody,folder,rec['history_after'],'history-after.npz',{'s_history','t_history'})
            arrays_contract(after,{'s_history':(4,3000),'t_history':(4,3000)},'Committed history')
            same(after['s_history'],sh,'Committed raw refined s');same(after['t_history'],th,'Committed raw refined t')
        else:need('history_after' not in rec,'Rejected frame cannot commit history')
        endpoint_quality=report['charge_checks'][-1]['quality'];good=accepted and endpoint_quality['joint_pass']
        if not good and first_invalid is None:first_invalid=step
        report.update(step=step,reference_equations=reference,pointwise_joint_pass=good,
            false_online_acceptance=bool(accepted and not endpoint_quality['joint_pass']),
            dependent_sequence_valid=first_invalid is None,endpoint_quality=endpoint_quality,candidate_counts=counts)
        totalH.update(report['audit_H_products']);frames.append(report);records.append(rec)
        save(args.output/f'frame-{step}.json',report)
    complete=len(frames)==20 and all(r['status']=='FIRST_ACCEPTED' for r in records)
    need(candidate['status']==('COMPLETE_RELIABLE_AUXILIARY_SEQUENCE' if complete else 'STOPPED_RELIABLE_AUXILIARY_SEQUENCE') and
         candidate['passed'] is complete,'Top operation classification')
    exact(candidate['uncompleted_steps'],[s for s in old.STEPS if s not in {r['step'] for r in records if r['status']=='FIRST_ACCEPTED'}],
          'All incomplete and unvisited frames retained')
    if not complete:
        for key,value in [('first_terminal_step',records[-1]['step']),('first_terminal_status',records[-1]['status']),
                          ('first_terminal_reason',records[-1]['reason'])]:exact(candidate[key],value,'First terminal latch')
    costs=aggregate(records);exact(candidate['aggregate'],costs,'Bootstrap/evaluation/full paid counts')
    groups={}
    for name,selected in [('all',frames),('bootstrap',[f for f in frames if f['step']<=1000]),
                          ('evaluation',[f for f in frames if f['step']>=1001])]:
        c=costs[name]['counts'];au,ch,ex=c['auxiliary'],c['charge'],c['extra']
        ordinary=au.get('initial_H_products',0)+au.get('krylov_H_products',0)
        fresh=au.get('fresh_residual_H_products',0);checkpoint=ch.get('H32_checkpoint',0)
        need(ordinary==au.get('completed_updates',0)+au.get('pcg_invocations',0)==au.get('source_returned_matvecs',0),
             'Ordinary product decomposition')
        groups[name]=dict(candidate_counts=c,frames=len(selected),ordinary_CSR_H=ordinary,fresh_auxiliary_Kahan_H=fresh,
            charge_checkpoint_Kahan_H=checkpoint,total_candidate_H=ordinary+fresh+checkpoint,
            total_logical_reductions=au.get('logical_sum_reductions',0)+ch.get('global_scalar_reductions_fp32',0)+ex.get('reconstruction_reductions',0),
            online_passes=sum(f['status']=='FIRST_ACCEPTED' for f in selected),pointwise_joint_passes=sum(f['pointwise_joint_pass'] for f in selected),
            dependent_valid_frames=sum(f['dependent_sequence_valid'] for f in selected),
            false_online_acceptances=sum(f['false_online_acceptance'] for f in selected),
            trace_copy_elements_observation_only=ex.get('trace_copy_elements',0))
    guard();custody.postcheck(guard)
    return dict(status='PASS_INDEPENDENT_RELIABLE_AUXILIARY_AUDIT',audit_correctness_pass=True,
        scientific_sequence_quality_pass=bool(complete and first_invalid is None),candidate_completed_twenty=complete,
        first_invalid_quality_step=first_invalid,frames=frames,groups=groups,audit_H_products=dict(totalH),audit_H_total=sum(totalH.values()),
        candidate_or_reference_solves=0,candidate_imports=0,inputs=custody.files,auditor=own,
        limitations=['A clean saved-evidence audit is separate from common-charge sequence qualification.',
            'All audit products are separate from candidate cost; no refactorization or new trajectory was performed.',
            'Inner recursive target is not a true-residual or maximum-charge certificate.',
            'Prescribed MD matrices and repeatedly inspected development frames; candidate charges do not drive MD.',
            'No chemistry/force/energy, SPD, native full-solve runtime, or speedup claim.'])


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
