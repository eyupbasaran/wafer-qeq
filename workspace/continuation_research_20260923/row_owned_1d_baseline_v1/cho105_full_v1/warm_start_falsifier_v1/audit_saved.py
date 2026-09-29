"""Saved warm-state evidence; no trajectory, factorization or native execution."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,ast,json,time,types
from pathlib import Path
import numpy as np
import adapter,prepare
HERE=prepare.HERE;need=prepare.need;identity=prepare.identity;read=prepare.read;archive=prepare.archive

def prior():
 old=prepare.helpers();a=adapter.load(*prepare.PINNED['additional_auditor'],'warm_additional_saved_auditor');a.prepare=old;a.HERE=prepare.OLD
 return old,a

def projected_helper():
 old,a=prior();q=a.projected_helper();q.HOST=HERE
 path=old.PINS['projected_auditor'][0];raw=path.read_text();node=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='ledger');s=ast.get_source_segment(raw,node)
 s=s.replace('4239',"int(result['matrix_nnz'])")
 s=adapter.once(s,'1<=k<=200','0<=k<=200')
 s=adapter.once(s,'cpmap={x[\'step\']:x for x in checks};need(len(cpmap)==c and set(cpmap).issubset(range(1,k+1))',"cpmap={x['step']:x for x in checks};need(len(cpmap)==c and 0 in cpmap and set(cpmap).issubset(range(0,k+1))")
 s=adapter.once(s,'expected+=prec;purposes=[];precs=[(\'INITIAL\',0)]',"""initial=cpmap[0]
    need(initial['reasons']==['INITIAL_PAID_CHECKPOINT'] and initial['recursive_eta'] is None and initial['restart'] is False,'Paid initialization checkpoint')
    need(counts['initial_paid_checkpoints']==1 and counts['warm_seed_copy_elements']==105,'Owned warm initialization counters')
    need((not initial['online_candidate']) if k else initial['online_candidate'],'No updates after initial acceptance')
    expected += [[v] for v in ['projection_charge_checkpoint','projection_charge_checkpoint','projection_replacement','projection_replacement','online_norm','online_charge','online_abs_charge']]
    if k:expected+=prec
    purposes=['checkpoint'];precs=[('INITIAL',0)] if k else []""")
 s=adapter.once(s,'lanes==4*k+3*restarts+7*c+7 and len(expected)==3*k+2*restarts+7*c+6','lanes==(4*k+3*restarts+7*c+7 if k else 11) and len(expected)==(3*k+2*restarts+7*c+6 if k else 11)')
 scope=dict(q.__dict__);exec(s,scope);base=scope['ledger']
 def ledger(r,case):
  need(case==prepare.CASES[0]['case_id'],'Only own projected warm arm');return base(r,'residual_update')
 q.ledger=ledger;return q

def auxiliary_helpers():
 old,_=prior();m0=adapter.load(*old.PINS['auxiliary_auditor'],'warm_auxiliary_saved_primitives');m,calls=m0.helpers();source=m0.PARENT.read_text();f=m0.function;once=adapter.once
 s=f(source,'audit_solve')
 s=once(s,"guard();hx=H@x0;same(a['Hx0'],hx,'Paid initial CSR Hx')","guard();paid=not np.all(x0.view(np.uint32)==0);hx=rows(H,x0,'naive','initial_H_products') if paid else np.zeros(n,dtype=F);same(a['Hx0'],hx,'Nonzero initial Hx paid; positive-zero elision only')")
 s=once(s,"hd=H@a['d'][i]","hd=rows(H,a['d'][i],'naive','krylov_H_products')")
 s=once(s,"beta=div(rho,oldrho);direction=add(z,mul(beta,a['d'][i]))\n        eta=div(np.sqrt(rho,dtype=F),bnorm)","eta=div(np.sqrt(rho,dtype=F),bnorm)\n        terminal=(bool(eta<=F(1e-6)) if mode=='source' else bool(rho<=F(fresh_target))) or i+1>=remaining\n        beta=F(0) if terminal else div(rho,oldrho)\n        direction=a['d'][i].copy() if terminal else add(z,mul(beta,a['d'][i]))")
 s=s.replace('audit_CSR_H32=k+1','audit_CSR_H32=k+int(paid)').replace('terminal_beta_direction_verified=True','terminal_unused_beta_direction_elision_verified=True');exec(s,m.__dict__)
 s=f(source,'audit_frame_events');s=once(s,"s,t=old.predict(sh,th)","s,t=sh[0].copy(),th[0].copy()")
 s=once(s,"ledger.solve(k,role,v['bnorm'])","ledger.solve(k,role,v['bnorm'],x0)")
 s=s.replace("audit_H['saved_CSR_H32']+=k+1","audit_H['saved_CSR_H32']+=k+int(not np.all(x0.view(np.uint32)==0))").replace('charge_Kahan_H32','charge_Neumaier_H32').replace('fresh_auxiliary_Kahan_H32','fresh_auxiliary_Neumaier_H32');exec(s,m.__dict__)
 cold=m.Ledger;original=cold.__mro__[1]
 class Ledger(cold):
  def prediction(self):
   super().prediction();e=self.c['extra'];e.pop('predictor_multiplies');e.pop('predictor_add_sub');e['previous_state_seed_copy_elements']+=2*self.n
  def solve(self,k,role,bnorm,x0):
   original.solve(self,k,role,bnorm);a=self.c['auxiliary'];a.pop('source_initial_H_products' if role=='initial' else 'correction_initial_H_products');a['source_initializations' if role=='initial' else 'correction_initializations']+=1
   if np.all(x0.view(np.uint32)==0):
    a['elided_positive_zero_initial_H_products']+=1
    for key,value in [('initial_H_products',1),('source_returned_matvecs',1),('H_coefficient_multiplies',self.nnz)]:
     a[key]-=value
     if a[key]==0:del a[key]
   if k:
    a['elided_terminal_direction_updates']+=1;a['scalar_divisions']-=1;a['vector_multiplies']-=self.n;a['vector_add_sub']-=self.n
 m.Ledger=Ledger;return m0,m,calls

def seed_binding(p):
 seeds,sources=prepare.seed_inputs();need(p['seed_sources']==sources,'Exact method-owned qualified history provenance')
 stored=archive(prepare.checked(p['seeds']));need(set(stored)=={'q','s','t'},'Only three owned seed vectors')
 for n in stored:adapter.regular(stored[n]);need(np.array_equal(stored[n].view('u4'),seeds[n].view('u4')),'No cross-method seed substitution '+n)
 return stored

def warm_initial_check(q,arrays,r,h,v,seed):
 for name in ('initial_q_input','initial_projected_rhs','initial_r'):need(arrays[name].shape==(1,105),'Exactly one saved initialization vector')
 q.same(arrays['initial_q_input'][0],seed,'Exact own frame0 charge');q.same(arrays['initial_projected_rhs'][0],np.negative(q.p2(v['chi']),dtype='f4'),'Initial denominator-only projected RHS')
 q.same(arrays['checkpoint_q_before'][0],seed,'First check starts from owned seed');q.same(arrays['initial_r'][0],arrays['checkpoint_r_fresh32'][0],'Start recurrence from paid fresh residual')
 old,_=prior();m0=adapter.load(*old.PINS['auxiliary_auditor'],'warm_initial_product_checker')
 q.same(arrays['checkpoint_Hq32'][0],m0.product(h,arrays['checkpoint_q_after'][0],'neumaier'),'Independent paid warm initial Hq')

def auxiliary_case(p,c,problem,q,seeds,guard):
 _,a=prior();source=prepare.PINNED['additional_auditor'][0].read_text();node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='auxiliary_case');s=ast.get_source_segment(source,node)
 s=adapter.once(s,"m0=data.load(*prepare.PINS['auxiliary_auditor'],'additional_auxiliary_saved_checker');m,calls=m0.helpers();custody=m.Custody()","m0,m,calls=auxiliary_helpers();custody=m.Custody()")
 s=adapter.once(s,"replay=m.audit_frame_events(h,v,np.zeros((4,105),dtype='f4'),np.zeros((4,105),dtype='f4'),events,r,None,guard)","sh=np.zeros((4,105),dtype='f4');th=sh.copy();sh[0]=seeds['s'];th[0]=seeds['t'];replay=m.audit_frame_events(h,v,sh,th,events,r,None,guard)")
 s=adapter.once(s,"ordinary==aux['completed_updates']","ordinary==aux['completed_updates']+aux.get('initial_H_products',0)")
 scope=dict(a.__dict__,HERE=HERE,prepare=prepare,auxiliary_helpers=auxiliary_helpers,seeds=seeds);exec(s,scope);return scope['auxiliary_case'](p,c,problem,q,guard)

def audit_all(expected,audit_sha):
 start=time.monotonic()
 def guard():need(time.monotonic()-start<110,'110s independent saved audit limit')
 p=prepare.verify(expected);need(identity(HERE/'audit-inputs.json')['sha256']==audit_sha and p['audit_inputs_identity']==identity(HERE/'audit-inputs.json'),'Prospective separate audit contract');a=read(HERE/'audit-inputs.json')
 for name in ('old_plan','old_audit_inputs','old_audit','reference_result','reference_capture'):prepare.checked(a[name])
 for rec in a['references'].values():prepare.checked(rec)
 old,prior_a=prior();systems,_=prior_a.problem_all(read(prepare.checked(a['old_plan'])),read(prepare.checked(a['old_audit_inputs'])),a['old_plan']['sha256']);q=projected_helper();seeds=seed_binding(p);rows=[]
 for c in prepare.CASES:
  guard()
  try:
   out=HERE/'cases'/c['case_id'];r=read(out/'result.json');need(r['frame']==1 and r['policy']==c['policy'] and r['inputs']==p['frames']['1']['inputs'] and r['matrix_nnz']==p['frames']['1']['nnz'],'Exact target problem')
   if c['policy']=='reliable_auxiliary':row=auxiliary_case(p,c,systems[1],q,seeds,guard)
   else:
    row=q.audit_case(p,c['case_id'],systems[1])
    if row['complete_path_qualified']:
     h,v,*_=systems[1];warm_initial_check(q,archive(out/'vectors.npz'),r,h,v,seeds['q']);row['warm_initial_Hq_independently_replayed']=True
   rows.append(row|dict(frame=1,policy=c['policy']))
  except Exception as exc:rows.append(dict(**c,status='FAIL_SAVED_EVIDENCE_AUDIT',qualified=False,error=repr(exc)))
 prepare.verify(expected);guard()
 return dict(status='PASS_TWO_OWNED_WARM_OUTCOMES_AUDITED' if all(r['status'].startswith(('PASS_','AUDITED_')) for r in rows) else 'FAIL_WARM_OUTCOMES_AUDIT',cases=rows,case_denominator=2,qualified_cases=sum(r['qualified'] for r in rows),
  plan_sha256=expected,audit_inputs_sha256=audit_sha,retained_cold_audit=a['old_audit'],seed_sources=p['seed_sources'],scientific_factorizations_executed=0,solver_trajectories_executed=0,native_execution=False,performance_claimed=False,held_out=False,
  scope='Own frame0 history to complete frame1; projected checkpoint/ledger replay plus initial Hq, remaining projected H/recurrence conditional; auxiliary full H/event replay. Cold work retained separately, no native speed claim.')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--plan-sha256',required=True);a.add_argument('--audit-inputs-sha256',required=True);a.add_argument('--output',type=Path,required=True);x=a.parse_args();need(not x.output.exists(),'Exclusive warm audit');r=audit_all(x.plan_sha256,x.audit_inputs_sha256)
 with x.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
 print(json.dumps(r,indent=2));raise SystemExit(0 if r['status']=='PASS_TWO_OWNED_WARM_OUTCOMES_AUDITED' else 2)
