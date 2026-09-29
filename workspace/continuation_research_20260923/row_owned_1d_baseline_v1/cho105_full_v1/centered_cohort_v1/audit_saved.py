"""Saved-only complete centered recurrence/H replay and same-frame comparisons."""
import os
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[n]='1'
import argparse,ast,json,time,types
from pathlib import Path
import numpy as np
from scipy import sparse
import prepare as p
need=p.need;identity=p.identity
def read(path):return json.loads(Path(path).read_bytes())
def function(path,name):
    text=Path(path).read_text();return ast.get_source_segment(text,next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name))
def centered_helper():
    path,sha=p.PINS['centering_saved_auditor'];p.pin(path,sha);return p.load(path,'center_cohort_independent_replay')
def old_problem_helpers():
    oldplan=read(p.checked(p.pin(p.OLD/'plan.json',p.OLD_PLAN_SHA)))
    for n,w in oldplan['local_files'].items():need(identity(p.OLD/n)==w,'Original cohort source '+n)
    data=p.load(p.OLD/'data.py','data');prep=p.load(p.OLD/'prepare.py','center_old_prepare')
    path,sha=p.PINS['additional_saved_auditor'];p.pin(path,sha)
    text=path.read_text();need(text.count('import prepare,data')==1,'Only original namespace import')
    module=types.ModuleType('center_old_reference_auditor');module.__file__=str(path)
    module.__dict__.update(prepare=prep,data=data);exec(compile(text.replace('import prepare,data',''),str(path),'exec'),module.__dict__)
    return module
def load_events(center,result,out):
    text=function(Path(center.__file__),'load_events');need(text.count("folder=SCREEN/'case-v1'")==1,'One event folder anchor')
    scope=dict(center.__dict__,OUT=Path(out));exec(text.replace("folder=SCREEN/'case-v1'",'folder=OUT'),scope)
    return scope['load_events'](result)
def schedule(center,events,calls,nnz,centered):
    text=function(Path(center.__file__),'schedule');need(text.count("h['coefficient_terms']==4239")==1,'Only frame-specific NNZ anchor')
    scope=dict(center.__dict__,NNZ=int(nnz));exec(text.replace("h['coefficient_terms']==4239","h['coefficient_terms']==NNZ"),scope)
    value=scope['schedule'](events,calls)
    if not centered:
        first=value['scalar_phases'].pop(0);need(first['stage']=='center_chi','Only extra centering phase removed')
        for i,row in enumerate(value['scalar_phases']):row['index']=i
        count=value['counts'];count['useful_scalar_SUM_lanes']-=1;count['paired_mathematical_SUM_phases']-=1;count['scalar_phase_width_counts'][1]-=1
        for name in ('centering_SUM_phases','centering_divisions','centering_FP32_subtractions'):count.pop(name)
    return value
def old_comparison(frame,center,old_audit):
    rows={r['policy']:r for r in old_audit['cases'] if r.get('frame')==frame}
    # Each retained source result and capture must still match its canonical audit.
    for arm in ('residual_update','reliable_auxiliary'):
        row=rows[arm];need(row['qualified'] is True,'Previously qualified same-frame baseline')
        out=p.OLD/'cases'/row['case_id']
        for n,w in row['source_case_files'].items():need(identity(out/n)==w,'Retained baseline file '+n)
        need(identity(p.OLD/f"capture-{row['case_id']}-v1/result.json")==row['watchdog'],'Retained baseline watchdog')
    aux=rows['reliable_auxiliary'];out=p.OLD/'cases'/aux['case_id'];result=read(out/'result.json')
    a,m,calls,_=center.helpers();custody=m.Custody();events=m.load_events(custody,out,result['event_receipts'])
    sched=schedule(center,events,result['fullrow_model_calls'],result['matrix_nnz'],False)
    need(sched['counts']['useful_H_products']==aux['ledger']['H'] and sched['counts']['useful_scalar_SUM_lanes']==aux['ledger']['logical_SUM_lanes'],'Retained auxiliary paired ledger preserves all audited work')
    return dict(auxiliary=dict(case_id=aux['case_id'],ledger=aux['ledger'],schedule=sched,endpoint=aux['endpoint']),
        residual_update=dict(case_id=rows['residual_update']['case_id'],ledger=rows['residual_update']['ledger'],endpoint=rows['residual_update']['endpoint']))
def one(expected,case,problem,quality,center,comparison,guard):
    out=p.HERE/'cases'/case['case_id'];r=read(out/'result.json');capture=p.HERE/f"capture-{case['case_id']}-v1/result.json";cap=read(capture)
    need(r['plan']==identity(p.HERE/'plan.json') and r['runner']==identity(p.HERE/'run_case.py'),'Result source/plan')
    need(r['case_id']==case['case_id'] and r['frame']==case['frame'],'Exact prospective frame')
    need(read(out/'intent.json')==dict(plan=identity(p.HERE/'plan.json'),case_id=case['case_id'],attempts=1,runner=identity(p.HERE/'run_case.py')),'One prospective case intent')
    cmd=cap['command'];need(len(cmd)==7 and cmd[1]=='-B' and Path(cmd[2]).resolve()==(p.HERE/'run_case.py').resolve() and cmd[3:]==['--plan-sha256',expected,'--case-id',case['case_id']],'Exact bounded command')
    need(cap['known_terminated'] is True and cap['processes']==1 and cap['limit_seconds']==120,'Closed single bounded case')
    base=dict(**case,qualified=False,candidate_status=r['status'],reported_counts=r.get('counts'),comparison=comparison,
        result=identity(out/'result.json'),capture=identity(capture),endpoint=identity(out/'endpoint.npz'))
    if r.get('error') or r.get('traceback') or cap['failure'] is not None or r['status'] not in ('FIRST_ACCEPTED','BOTH_UPDATE_CAP','ROUND_CAP','STAGNATION'):
        return base|dict(status='AUDITED_FAILED_OR_INCOMPLETE_OUTCOME',all_saved_H_and_event_arithmetic_replayed=False,error=r.get('error'))
    need(cap['returncode']==(0 if r['status']=='FIRST_ACCEPTED' else 2),'Preserved outcome exit')
    need(r['scientific_attempts']==1 and r['reference_read_by_solver'] is False and r['native_execution'] is False,'Reference-free sole host case')
    h,v,src,refs,rm=problem;need(r['matrix_nnz']==h.nnz,'Frame-specific NNZ')
    plan=read(p.HERE/'plan.json');need(r['inputs']==plan['frames'][str(case['frame'])]['inputs'],'Exact frame inputs')
    a,m,calls,replay_source=center.helpers();events,pins=load_events(center,r,out)
    replay=m.audit_frame_events(h,v,np.zeros((4,105),dtype='f4'),np.zeros((4,105),dtype='f4'),events,dict(r,kernel_events=[meta for _,meta in events]),None,guard)
    m.exact(r['counts'],replay['kernel_counts'],'Complete centered work ledger');need(calls==r['fullrow_model_calls'],'All ordered H inputs/outputs replayed')
    need(identity(out/'endpoint.npz')==r['endpoint'],'Endpoint archive identity')
    with np.load(out/'endpoint.npz',allow_pickle=False) as z:end={n:z[n].copy() for n in z.files}
    need(set(end)=={'s','t','q'},'Closed terminal state');
    for n in end:a.same(end[n],replay['endpoint'][n],'Exact replayed endpoint '+n)
    endpoint=quality.quality(h.astype('f8'),v['chi'].astype('f8'),end['q'].astype('f8'),refs['represented']['q_kkt'])
    diagnostic=quality.quality(sparse.csr_matrix(src['h64']),src['chi64'],end['q'].astype('f8'),refs['source']['q_kkt'])
    aux,ch,ex=(r['counts'][n] for n in ('auxiliary','charge','extra'))
    ordinary=aux['source_returned_matvecs'];accurate=aux.get('fresh_residual_H_products',0)+ch['H32_checkpoint']
    lanes=aux['logical_sum_reductions']+ch['global_scalar_reductions_fp32']+ex['reconstruction_reductions']+ex['centering_logical_SUM']
    need(ex['centering_logical_SUM']==ex['centering_divisions']==1 and ex['centering_subtractions']==105,'Exact once-only centering cost')
    need(lanes==2*(aux['completed_updates']+aux['pcg_invocations'])+aux.get('fresh_residual_H_products',0)+4+9*ch['H32_checkpoint'],'Independent scalar count grammar')
    sched=schedule(center,events,calls,h.nnz,True)
    need(len(calls)==ordinary+accurate==sched['counts']['useful_H_products'] and lanes==sched['counts']['useful_scalar_SUM_lanes'],'All H and SUM values accounted')
    for path,w in pins.items():need(identity(path)==w,'Events unchanged after replay')
    return base|dict(status='PASS_COMPLETE_CENTERED_DEVELOPMENT_REPLAY',qualified=bool(r['status']=='FIRST_ACCEPTED' and endpoint['offline_joint_pass']),
        represented_quality=endpoint,source_H64_diagnostic=diagnostic,all_saved_H_and_event_arithmetic_replayed=True,
        counts=dict(updates=aux['completed_updates'],per_rhs_updates=r['updates'],ordinary_H=ordinary,accurate_H=accurate,total_H=len(calls),
            logical_SUM_lanes=lanes,checks=ch['H32_checkpoint'],pcg_invocations=aux['pcg_invocations'],refinement_rounds=r['refinement_rounds'],
            centering_SUM=1,centering_divisions=1,centering_subtractions=105),schedule=sched,
        audit_product_replays=len(calls),charge_checks=replay['charge_checks'],solve_traces=replay['solve_traces'])
def audit(expected,audit_sha):
    start=time.monotonic()
    def guard():need(time.monotonic()-start<110,'110-second saved-only audit bound')
    plan=p.verify(expected);p.pin(p.HERE/'audit-inputs.json',audit_sha)
    need(identity(p.HERE/'audit-inputs.json')==plan['audit_inputs_identity'],'Separate frozen reference contract')
    refs=read(p.HERE/'audit-inputs.json')
    for n in ('original_plan','original_audit_inputs','original_audit','centering_frame0_audit'):p.checked(refs[n])
    old=old_problem_helpers();op=read(p.OLD/'plan.json');oa=read(p.OLD/'audit-inputs.json');systems,q=old.problem_all(op,oa,p.OLD_PLAN_SHA)
    original=read(p.OLD/'audit-result-v1.json');need(original['qualified_cases']==9 and original['case_denominator']==9,'Retained complete nine-case denominator')
    center=centered_helper();rows=[]
    for case in p.CASES:
        guard()
        try:rows.append(one(expected,case,systems[case['frame']],q,center,old_comparison(case['frame'],center,original),guard))
        except Exception as exc:rows.append(dict(**case,status='FAIL_SAVED_EVIDENCE_AUDIT',qualified=False,error=repr(exc)))
    p.verify(expected);guard()
    return dict(status='PASS_ALL_THREE_CENTERED_OUTCOMES_AUDITED' if all(r['status'].startswith(('PASS_','AUDITED_')) for r in rows) else 'FAIL_CENTERED_COHORT_AUDIT',
        cases=rows,case_denominator=3,qualified_cases=sum(r['qualified'] for r in rows),plan_sha256=expected,audit_inputs_sha256=audit_sha,
        solver_trajectories_executed=0,reference_factorizations_executed=0,native_execution=False,native_prediction=False,performance_claimed=False,held_out=False,
        scope='Existing development frames; saved H/recurrence replay and prospective paired schedules, no batched execution or native speed prediction')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--plan-sha256',required=True);ap.add_argument('--audit-inputs-sha256',required=True);ap.add_argument('--output',type=Path,required=True);x=ap.parse_args()
    need(not x.output.exists(),'Exclusive saved audit');r=audit(x.plan_sha256,x.audit_inputs_sha256)
    with x.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=r['status'],qualified_cases=r['qualified_cases'],cases=[{k:v.get(k) for k in ('case_id','status','qualified','counts','error')} for v in r['cases']]),indent=2))
    raise SystemExit(0 if r['status']=='PASS_ALL_THREE_CENTERED_OUTCOMES_AUDITED' else 2)
