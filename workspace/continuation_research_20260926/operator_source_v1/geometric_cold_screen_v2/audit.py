"""Independent represented-H32/KKT endpoint audit; never runs the candidate."""
import argparse
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import numpy as np
from scipy import sparse
import screen as s
HERE=Path(__file__).resolve().parent
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
REF_SHA='c4982c3643fa4061200017bdbf6db91b1015471e859d7a692711acef0fcba8e9'
REF_AUDIT_SHA='8b5fa6e2f5edfaf978629ac9f2a427ce9aec45a7f8b7d73a9af29c6203178ad6'

def project(v):
    v=np.asarray(v,dtype='f8');return v-math.fsum(map(float,v))/v.size

def norm(v):return math.sqrt(math.fsum(float(x)*float(x) for x in v))

def endpoint(H,chi,q,reference):
    denominator=norm(project(chi));s.need(denominator>0,'This fixed nonzero projected RHS')
    gradient=project(H@q+chi);eta=norm(gradient)/denominator
    total=math.fsum(map(float,q));l1=math.fsum(abs(float(x)) for x in q)
    xi=abs(total)/l1 if l1 else 0.0
    error=float(np.max(np.abs(q-reference)))
    return dict(projected_relative_residual=eta,charge_max_abs_error=error,
        scaled_neutrality=xi,charge_sum=total,charge_l1=l1,
        endpoint_joint_pass=bool(eta<=1e-6 and error<=1e-6 and xi<=2**-24))

def ledger(result):
    s.need(result.get('error') is None,'No candidate exception, including after numerical termination')
    s.need(result['policy'] in s.CASES.values(),'Known arithmetic policy')
    steps=result['steps'];checkpoints=result['checkpoints'];counts=result['counts'];calls=result['H_calls']
    k=len(steps);c=len(checkpoints)
    s.need(result['status'] in ('ONLINE_CANDIDATE_RETURNED','ITERATION_CAP'),'Complete scientific outcome')
    s.need(1<=k<=200 and (k+15)//16<=c<=k and int(counts['completed_updates'])==k,'Bounded completed path')
    s.need([v['step'] for v in steps]==list(range(1,k+1)) and all(v['completed'] for v in steps),'Every update complete')
    s.need(checkpoints[-1]['step']==k and checkpoints[-1]['online_candidate']==(result['status']=='ONLINE_CANDIDATE_RETURNED'),'Final checkpoint and outcome')
    s.need(all(not v['online_candidate'] and v['restart'] for v in checkpoints[:-1]),'Earlier checkpoints restart')
    expected=[];cpsteps={v['step'] for v in checkpoints};s.need(len(cpsteps)==c,'Unique checkpoints')
    for step in range(1,k+1):
        expected.append(('krylov','neumaier' if result['policy']=='all-neumaier' else 'naive'))
        if step in cpsteps:expected.append(('checkpoint','neumaier'))
    s.need(len(calls)==k+c and [(v['purpose'],v['arm']) for v in calls]==expected,'Complete purpose sequence')
    s.need(all(v==dict(index=i+1,purpose=expected[i][0],arm=expected[i][1],completed=True,rows=3000,terms=1259670)
               for i,v in enumerate(calls)),'Exact H row/term ledger')
    s.need(counts['H32_krylov']==k and counts['H32_checkpoint']==c
           and counts['global_scalar_reductions_fp32']==10*k+7*c+4,'Host numerical SUM ledger')
    s.need(result['status']!='ITERATION_CAP' or k==200,'Cap only at update 200')
    return dict(updates=k,checkpoints=c,H_products=k+c,numerical_SUMs=10*k+7*c+4,
        corresponding_strict_controller_SUMs_with_safety=11*k+9*c+5,complete_H_call_ledger=True)

def audit(pin,case_id):
    s.need(case_id in s.CASES,'Explicit frozen audit case')
    plan=s.verify(pin);out=HERE/case_id;result=json.loads((out/'result.json').read_bytes())
    capture=json.loads((HERE/(case_id+'-capture-v1')/'result.json').read_bytes())
    s.need(capture['passed'] and capture['known_terminated'] and capture['returncode']==0,'Successful bounded outer capture')
    s.need(result['scientific_attempts']==1 and result['reference_read_by_candidate'] is False
           and result['native_execution'] is False and result['plan']==s.identity(HERE/'plan.json'),'One method-only attempt bound to plan')
    s.need(result['vectors']==s.identity(out/'vectors.npz'),'Saved vectors bound to result')
    s.need(result['case_id']==case_id and result['policy']==s.CASES[case_id],'Exact case arithmetic label')
    command=capture['command']
    s.need(capture['processes']==1 and capture['limit_seconds']==120 and capture['failure'] is None
           and len(command)==7 and command[1]=='-B' and Path(command[2]).resolve()==(HERE/'screen.py').resolve()
           and command[3:]==['--plan-sha256',pin,'--case-id',case_id],'Exact single bounded candidate command')
    info=ledger(result)
    h=sparse.load_npz(plan['inputs']['h32_csr.npz']['path']).astype('f8')
    with np.load(plan['inputs']['solver-inputs.npz']['path'],allow_pickle=False) as z:chi=z['chi'].astype('f8')
    with np.load(plan['inputs']['initialization.npz']['path'],allow_pickle=False) as z:
        p=z['permutation_new_to_old'];inverse=z['permutation_old_to_new']
    s.need(np.array_equal(inverse[p],np.arange(3000)),'Audit geometric coordinate inverse')
    with np.load(out/'vectors.npz',allow_pickle=False) as z:
        q=z['last_q'];s.need(q.shape==(3000,) and q.dtype==np.dtype('f4'),'FP32 endpoint')
        s.regular(q);s.need(np.array_equal(q.view('u4'),z['checkpoint_q_after'][-1].view('u4')),'Final checkpoint endpoint')
        q=q[inverse].astype('f8')
    reference=CPU/'audit_inputs/reference.npz';reference_audit=CPU/'audit_inputs/reference-audit.json'
    s.need(s.identity(reference)['sha256']==REF_SHA and s.identity(reference_audit)['sha256']==REF_AUDIT_SHA,'Independent frozen reference')
    with np.load(reference,allow_pickle=False) as z:qref=z['q_reference'];kkt=z['kkt_reference']
    s.need(qref.shape==(3000,) and qref.dtype==np.dtype('f8') and kkt.shape==(3001,)
           and np.array_equal(qref,kkt[:3000]),'KKT reference identity')
    reference_error=norm(np.append(h@qref+chi+kkt[-1],math.fsum(map(float,qref))))/norm(chi)
    s.need(reference_error<=1e-11 and abs(math.fsum(map(float,qref)))<=1e-9
           and json.loads(reference_audit.read_bytes())['status']=='PASS_FRAME997_NUMERICAL_SETUP','Independent KKT equation verification')
    quality=endpoint(h,chi,q,qref)
    online=result['endpoint_online'];s.need(online['eta_online']<=5e-7 and online['xi_online']<=2**-24
        if result['status']=='ONLINE_CANDIDATE_RETURNED' else True,'Original online candidate gates')
    passed=quality['endpoint_joint_pass'] and result['status']=='ONLINE_CANDIDATE_RETURNED'
    answer=dict(status='PASS_GEOMETRIC_COLD_HOST_ENDPOINT' if passed else 'FAIL_GEOMETRIC_COLD_HOST_ENDPOINT',
        case_id=case_id,policy=result['policy'],plan=s.identity(HERE/'plan.json'),candidate_result=s.identity(out/'result.json'),outer_capture=s.identity(HERE/(case_id+'-capture-v1')/'result.json'),
        ledger=info,endpoint=quality,online=online,reference_KKT_relative_residual=reference_error,
        candidate_read_reference=False,SDK_reduction_association_modeled=True,
        all_vector_scalar_recurrence_independently_replayed=False,all_H_products_independently_recomputed=False,
        native_execution=False,native_prediction=False,performance_claimed=False,
        scope='One geometric cold host model; separately rounded row policy and modeled SDK ADD association; host division/sqrt.')
    s.verify(pin);s.write(HERE/(case_id+'-audit-v1.json'),answer);return answer

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--plan-sha256',required=True);ap.add_argument('--case-id',choices=tuple(s.CASES),required=True);args=ap.parse_args()
    value=audit(args.plan_sha256,args.case_id);print(json.dumps(value,indent=2));raise SystemExit(0 if value['status'].startswith('PASS_') else 2)
