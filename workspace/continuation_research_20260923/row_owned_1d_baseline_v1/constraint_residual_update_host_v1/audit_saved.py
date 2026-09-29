"""Independent FP64 endpoint and source/trace census audit; never imports solver code."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
CASE='frame997-constraint-residual-update'
REFERENCE=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1/audit_inputs/reference.npz')
REFERENCE_SHA='c4982c3643fa4061200017bdbf6db91b1015471e859d7a692711acef0fcba8e9'

def need(ok,message):
    if not bool(ok):raise ValueError(message)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular evidence file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def norm(v):return math.sqrt(math.fsum(float(x)*float(x) for x in v))
def project(v):return v-math.fsum(map(float,v))/len(v)

def quality(h,chi,q,ref):
    eta=norm(project(h@q+chi))/norm(project(chi));error=float(np.max(np.abs(q-ref)))
    total=math.fsum(map(float,q));l1=math.fsum(abs(float(x)) for x in q);xi=abs(total)/l1 if l1 else 0.
    return dict(projected_relative_residual=eta,charge_max_abs_error=error,scaled_neutrality=xi,charge_sum=total,
        residual_pass=eta<=1e-6,charge_pass=error<=1e-6,neutrality_pass=xi<=2**-24,
        offline_joint_pass=bool(eta<=1e-6 and error<=1e-6 and xi<=2**-24))

def ledger(result):
    counts=result['counts'];steps=result['steps'];checks=result['checkpoints'];k=len(steps);c=len(checks)
    need([s['step'] for s in steps]==list(range(1,k+1)) and all(s['completed'] for s in steps),'Complete update sequence')
    cps={x['step']:x for x in checks};need(len(cps)==c and set(cps).issubset(range(1,k+1)),'Unique paid checkpoints')
    r=sum(x['restart'] for x in checks)
    need(counts['completed_updates']==k and counts['restarts']==r and counts['residual_replacements']==r,'Update/restart census')
    expect=[['projection_initial'],['projection_initial'],['recursive_denominator'],['constraint_setup']]
    prec=[['constraint'],['rho','recentered_norm']];expect+=prec
    hpurposes=[]
    for step in steps:
        expect+=[['pHp']]+prec;hpurposes+=['krylov']
        cp=cps.get(step['step'])
        if cp is not None:
            expect+=[['projection_charge_checkpoint'],['projection_charge_checkpoint'],['projection_replacement'],
                     ['projection_replacement'],['online_norm'],['online_charge'],['online_abs_charge']]
            hpurposes+=['checkpoint']
            if cp['restart']:expect+=prec
    phases=result['prospective_reduction_phases']
    need([x['index'] for x in phases]==list(range(1,len(expect)+1)),'Complete ordered phase records')
    need([x['purposes'] for x in phases]==expect and all(x['width']==len(x['purposes'])==len(x['values']) for x in phases),
         'Source-legal exact phase order and widths')
    need(all(np.isfinite(x['values']).all() for x in phases),'Finite phase scalars')
    need(counts['global_scalar_reductions_fp32']==4*k+3*r+7*c+7==sum(len(x) for x in expect),'Logical scalar census')
    need(counts['prospective_SUM_phases']==3*k+2*r+7*c+6==len(expect),'Prospective phase census')
    need(counts['prospective_SUM_phases_width_2']==k+r+1,'Packed rho/rr census')
    need(sum(v for n,v in counts.items() if n.startswith('sum32_'))==counts['global_scalar_reductions_fp32'],'Purpose scalar sum')
    need(all(counts.get(n,0)==0 for n in ('projection32_search','projection32_residual','projection32_operator','dot32_pPHp')),'No hidden inner P2 reductions')
    calls=result['fullrow_model_calls'];need(len(calls)==k+c and [v['purpose'] for v in calls]==hpurposes,'Exact H purpose order')
    need(counts['fullrow_model_calls_requested']==counts['fullrow_model_calls_completed']==k+c,'All requested H completed')
    for i,call in enumerate(calls,1):
        arm='naive' if call['purpose']=='krylov' else 'neumaier'
        need(call['index']==i and call['arm']==arm and call['completed'] is True and call['coefficient_terms']==1259670
             and call['rows_completed']==3000 and call['owner_merge'] is False and call['accumulation_order']=='increasing_column','Complete fixed product census')
    for purpose,n in [('krylov',k),('checkpoint',c)]:
        need(counts['H32_'+purpose]==n and counts['coefficient_multiplications_'+purpose]==1259670*n,'H term count')
    return dict(updates=k,checkpoints=c,restarts=r,H=k+c,logical_SUM_lanes=4*k+3*r+7*c+7,
                prospective_SUM_phases=3*k+2*r+7*c+6,prospective_native_guard_phases_included=False)

def audit(plan_sha,result_sha):
    planpath=HERE/'plan.json';case=HERE/'cases'/CASE;resultpath=case/'result.json'
    need(identity(planpath)['sha256']==plan_sha and identity(resultpath)['sha256']==result_sha,'Explicit exact plan/result')
    plan=json.loads(planpath.read_bytes());result=json.loads(resultpath.read_bytes())
    paths=[planpath,resultpath,case/'intent.json',case/'vectors.npz',HERE/'capture-v1/result.json',REFERENCE,Path(__file__)]
    for group in ('inputs','core_modules','dependencies'):
        for pin in plan[group].values():paths.append(Path(pin['path']))
    paths += [HERE/name for name in plan['local_files']]
    before={str(p):identity(p) for p in paths}
    for group in ('inputs','core_modules','dependencies'):
        for pin in plan[group].values():need(before[str(Path(pin['path']))]=={k:pin[k] for k in ('bytes','sha256')},'Frozen plan input')
    for name,pin in plan['local_files'].items():need(before[str(HERE/name)]==pin,'Unchanged frozen source')
    need(before[str(REFERENCE)]['sha256']==REFERENCE_SHA,'Independent reference')
    need(result['plan']==before[str(planpath)] and result['vectors']==before[str(case/'vectors.npz')],'Result joins')
    need(result['scientific_attempts']==1 and result['case_id']==CASE and result['status'] in ('ONLINE_CANDIDATE_RETURNED','ITERATION_CAP'),'One completed outcome')
    capture=json.loads((HERE/'capture-v1/result.json').read_bytes())
    need(capture['known_terminated'] is True and capture['processes']==1 and capture['failure'] is None and capture['limit_seconds']==120,'Bounded original child')
    need(capture['returncode']==(0 if result['status']=='ONLINE_CANDIDATE_RETURNED' else 2),'Outcome/exit match')
    counts=ledger(result)
    h=sparse.load_npz(plan['inputs']['h32_csr.npz']['path']).astype(np.float64)
    with np.load(plan['inputs']['solver-inputs.npz']['path'],allow_pickle=False) as z:chi=z['chi'].astype(np.float64)
    with np.load(plan['inputs']['permutation.npz']['path'],allow_pickle=False) as z:p=z['new_to_old'];inv=z['old_to_new']
    need(np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inv[p],np.arange(3000)),'Complete inverse')
    with np.load(case/'vectors.npz',allow_pickle=False) as z:
        q_new=z['last_q'].copy();need(q_new.shape==(3000,) and q_new.dtype==np.float32 and np.isfinite(q_new).all(),'Full final FP32 q')
        need(np.array_equal(q_new.view('u4'),z['checkpoint_q_after'][-1].view('u4')),'Final q is last paid checkpoint')
    q=q_new[inv].astype(np.float64)
    with np.load(REFERENCE,allow_pickle=False) as z:ref=z['q_reference'];kkt=z['kkt_reference']
    ref_eta=norm(np.r_[h@ref+chi+kkt[-1],math.fsum(map(float,ref))])/norm(chi)
    need(ref_eta<1e-11,'Independent reference KKT equation')
    endpoint=quality(h,chi,q,ref)
    last=result['checkpoints'][-1];online=result['endpoint_online']
    need(last['step']==counts['updates'] and last['eta_online']==online['eta_online'] and last['xi_online']==online['xi_online'],'Terminal online record')
    declared=bool(online['eta_online']<=np.float32(5e-7) and online['xi_online']<=2**-24)
    need(declared==last['online_candidate']==(result['status']=='ONLINE_CANDIDATE_RETURNED'),'Unchanged online gates')
    need({str(p):identity(p) for p in paths}==before,'All evidence/input hashes unchanged')
    return dict(status='PASS_SAVED_ENDPOINT_AND_SOURCE_TRACE_CENSUS_AUDITED',qualified=bool(declared and endpoint['offline_joint_pass']),
        candidate_status=result['status'],endpoint=endpoint,counts=counts,reference_kkt_relative_residual=ref_eta,
        recurrence_independently_replayed=False,H_products_independently_replayed=False,
        limitation='Endpoint recomputed independently; counts and purpose order verified from frozen source and saved records, not complete numerical recurrence replay.',
        native_prediction=False,scientific_solves_executed=0,input_files=before)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--result-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();need(not a.output.exists(),'Exclusive saved audit output');report=audit(a.plan_sha256,a.result_sha256)
    with a.output.open('x') as f:json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps({k:report[k] for k in ('status','qualified','endpoint','counts')},indent=2))
