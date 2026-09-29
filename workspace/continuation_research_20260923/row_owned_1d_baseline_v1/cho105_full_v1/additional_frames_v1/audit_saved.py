"""Saved nine-case audit. References are checked, never recomputed here.

Projected arms: checkpoint arithmetic and complete work ledger, conditional on
saved H products. Auxiliary arm: all saved H products and event arithmetic.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,ast,json,time
from pathlib import Path
import numpy as np
from scipy import sparse
import prepare,data
HERE=prepare.HERE;need=prepare.need;identity=prepare.identity

def read(p):return json.loads(Path(p).read_bytes())
def archive(p):
    with np.load(p,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}
def bound_capture(path,script,args,allowed=(0,)):
    c=read(path);need(c['known_terminated'] is True and c['processes']==1 and c['limit_seconds']==120,'One closed bounded child')
    cmd=c['command'];need(len(cmd)==3+len(args) and cmd[1]=='-B' and Path(cmd[2]).resolve()==(HERE/script).resolve() and cmd[3:]==args,'Exact captured command')
    need(c['returncode'] in allowed and c['failure'] is None,'Child completed normally');return c

def projected_helper():
    path,sha=prepare.PINS['projected_auditor'];q=data.load(path,sha,'additional_projected_saved_checker');q.HOST=HERE
    raw=path.read_text();node=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='ledger');s=ast.get_source_segment(raw,node)
    need(s.count('4239')==2,'Only frame-specific NNZ anchors');s=s.replace('4239',"int(result['matrix_nnz'])")
    scope=dict(q.__dict__);exec(s,scope);base=scope['ledger']
    policy={c['case_id']:c['policy'] for c in prepare.CASES}
    q.ledger=lambda result,case:base(result,policy[case])
    return q

def problem_all(plan,audit,expected):
    need(audit['schema']=='cho105-additional-frames-audit-contract-v1' and audit['solver_may_read'] is False and list(audit['frames'])==list(map(str,prepare.FRAMES)),'Separate fixed reference contract')
    out=HERE/'reference-v1';r=read(out/'result.json')
    need(r['status']=='PASS_SIX_COMPLETE_CHO_REFERENCES' and not r.get('error') and not r.get('traceback') and r['scientific_attempts']==1 and r['solver_trajectories']==0,'Complete reference operation')
    need(r['plan']==identity(HERE/'plan.json') and r['audit_inputs']==identity(HERE/'audit-inputs.json') and r['runner']==identity(HERE/'reference_prepare.py'),'Reference source joins')
    bound_capture(HERE/'reference-capture-v1/result.json','reference_prepare.py',['--plan-sha256',expected])
    outputs={f'frame-{f}/{name}-reference.npz' for f in prepare.FRAMES for name in ('represented','source')}
    need(set(r['outputs'])==outputs and set(r['frames'])==set(map(str,prepare.FRAMES)),'Exactly six reference outputs')
    for n,w in r['outputs'].items():need(identity(out/n)==w,'Closed reference bytes')
    ref=data.load(prepare.checked(audit['reference_module']),prepare.REF_SHA,'additional_saved_reference_metrics');q=projected_helper();systems={}
    for f in prepare.FRAMES:
        rec=plan['frames'][str(f)];h=sparse.load_npz(prepare.checked(rec['inputs']['h32_csr.npz']));v=archive(prepare.checked(rec['inputs']['solver-inputs.npz']));perm=archive(prepare.checked(rec['inputs']['permutation.npz']))
        src=archive(prepare.checked(audit['frames'][str(f)]['source_system']))
        need(h.shape==(105,105) and h.nnz==rec['nnz'] and h.dtype==np.dtype('f4') and h.has_sorted_indices and h.has_canonical_format and (h-h.T).nnz==0,'Entire symmetric represented frame')
        need(set(v)=={'chi','B','w'} and all(a.dtype==np.dtype('f4') and a.shape==(105,) for a in v.values()),'Only solver inputs')
        need(set(perm)=={'new_to_old','old_to_new'} and all(np.array_equal(a,np.arange(105)) for a in perm.values()),'Original atom identity')
        need(set(src)=={'h64','chi64'} and src['h64'].shape==(105,105) and src['chi64'].shape==(105,) and src['h64'].dtype==src['chi64'].dtype==np.dtype('f8'),'Original full source')
        q.same(h.toarray(),src['h64'].astype('f4'),'Every H32 cast');q.same(v['chi'],src['chi64'].astype('f4'),'Every chi32 cast')
        q.same(v['B'],(1/h.diagonal().astype('f8')).astype('f4'),'Jacobi inverse');q.same(v['w'],v['B'],'Constraint weights')
        refs={};metrics={}
        for name,matrix,chi in [('represented',h.astype('f8'),v['chi'].astype('f8')),('source',sparse.csr_matrix(src['h64']),src['chi64'])]:
            refs[name]=archive(out/f'frame-{f}'/(name+'-reference.npz'));m,g=ref.reference_metrics(matrix,chi,refs[name]);saved=r['frames'][str(f)][name]
            need(all(g.values()) and m==saved['metrics'] and g==saved['gates'],'Exact saved reference validation')
            need(m['lambda_plus_u_abs']<=1e-10*max(1.,abs(float(refs[name]['lambda_kkt']))),'KKT multiplier sign')
            need(saved['counts']==dict(factorizations_started=2,factorizations_completed=2,solve_calls_started=2,solve_calls_completed=2,scalar_rhs_solutions_completed=3,validation_scalar_H_applications=4),'Exact reference ledger')
            need(saved['SPD']['cholesky_pass'] is True and saved['SPD']['minimum_cholesky_diagonal']>0,'Recorded SPD source check');metrics[name]=m
        systems[f]=(h,v,src,refs,metrics)
    return systems,q

def auxiliary_case(plan,case,problem,q,guard):
    case_id=case['case_id'];out=HERE/'cases'/case_id;r=read(out/'result.json');capture=read(HERE/f'capture-{case_id}-v1/result.json')
    need(r['plan']==identity(HERE/'plan.json') and r['runner']==identity(HERE/'run_case.py'),'Exact result/source joins')
    need(read(out/'intent.json')==dict(plan=identity(HERE/'plan.json'),runner=identity(HERE/'run_case.py'),case_id=case_id,attempts=1),'Single case intent')
    need(r['scientific_attempts']==1 and r['reference_read_by_solver'] is False and r['native_execution'] is False,'One reference-free host case')
    cmd=capture['command'];need(capture['known_terminated'] is True and capture['processes']==1 and capture['limit_seconds']==120 and len(cmd)==7 and cmd[1]=='-B' and Path(cmd[2]).resolve()==(HERE/'run_case.py').resolve() and cmd[3:]==['--plan-sha256',identity(HERE/'plan.json')['sha256'],'--case-id',case_id],'Exact bounded case command')
    base=dict(case_id=case_id,frame=case['frame'],policy=case['policy'],qualified=False,candidate_status=r['status'],reported_counts=r.get('counts'),
        source_case_files={n:identity(out/n) for n in ('intent.json','result.json','endpoint.npz')},watchdog=identity(HERE/f'capture-{case_id}-v1/result.json'),native_execution=False,native_prediction=False)
    if r.get('error') or r.get('traceback') or capture['failure'] is not None or r['status'] not in ('FIRST_ACCEPTED','BOTH_UPDATE_CAP','ROUND_CAP','STAGNATION'):
        return base|dict(status='AUDITED_INCOMPLETE_OR_FAILED_OUTCOME_RETAINED',complete_path_qualified=False)
    need(capture['returncode']==(0 if r['status']=='FIRST_ACCEPTED' else 2),'Outcome exit status')
    h,v,src,refs,rm=problem;m0=data.load(*prepare.PINS['auxiliary_auditor'],'additional_auxiliary_saved_checker');m,calls=m0.helpers();custody=m.Custody()
    events=m.load_events(custody,out,r['event_receipts']);replay=m.audit_frame_events(h,v,np.zeros((4,105),dtype='f4'),np.zeros((4,105),dtype='f4'),events,r,None,guard)
    m.exact(r['counts'],replay['kernel_counts'],'Entire independently recounted work');need(calls==r['fullrow_model_calls'],'Every ordered H input/output and purpose')
    endpoints=m.captured_arrays(custody,out,r['endpoint_arrays'],'endpoint.npz',{'s','t','q'})
    for n in endpoints:m0.same(endpoints[n],replay['endpoint'][n],'Saved endpoint '+n)
    endpoint=q.quality(h.astype('f8'),v['chi'].astype('f8'),endpoints['q'].astype('f8'),refs['represented']['q_kkt'])
    source=q.quality(sparse.csr_matrix(src['h64']),src['chi64'],endpoints['q'].astype('f8'),refs['source']['q_kkt'])
    aux,charge,extra=[r['counts'][k] for k in ('auxiliary','charge','extra')];ordinary=aux.get('source_returned_matvecs',0);accurate=aux.get('fresh_residual_H_products',0)+charge.get('H32_checkpoint',0)
    lanes=aux.get('logical_sum_reductions',0)+charge.get('global_scalar_reductions_fp32',0)+extra.get('reconstruction_reductions',0)
    need(len(calls)==ordinary+accurate and ordinary==aux['completed_updates'],'No hidden product work')
    need(lanes==2*(aux['completed_updates']+aux['pcg_invocations'])+aux.get('fresh_residual_H_products',0)+3+9*charge['H32_checkpoint'],'Independent SUM formula')
    return base|dict(status='PASS_COMPLETE_CHO_AUXILIARY_SAVED_REPLAY',qualified=bool(r['status']=='FIRST_ACCEPTED' and endpoint['offline_joint_pass']),endpoint=endpoint,source_H64_endpoint_diagnostic=source,
        ledger=dict(updates=aux['completed_updates'],per_rhs_updates=r['updates'],ordinary_H=ordinary,accurate_H=accurate,H=ordinary+accurate,logical_SUM_lanes=lanes,pcg_invocations=aux['pcg_invocations'],checks=charge['H32_checkpoint'],refinement_rounds=r['refinement_rounds']),
        all_saved_H_and_event_arithmetic_replayed=True,complete_path_qualified=True,original_acceptance_system='represented_H32_chi32')

def audit_all(expected,audit_sha):
    start=time.monotonic()
    def guard():need(time.monotonic()-start<110,'110s independent saved audit bound')
    p=prepare.verify(expected);need(identity(HERE/'audit-inputs.json')['sha256']==audit_sha and identity(HERE/'audit-inputs.json')==p['audit_inputs_identity'],'Frozen separate audit contract')
    a=read(HERE/'audit-inputs.json');systems,q=problem_all(p,a,expected);rows=[]
    for c in prepare.CASES:
        guard()
        try:
            r=read(HERE/'cases'/c['case_id']/'result.json');need(r['frame']==c['frame'] and r['policy']==c['policy'] and r['matrix_nnz']==p['frames'][str(c['frame'])]['nnz'] and r['inputs']==p['frames'][str(c['frame'])]['inputs'],'Exact case/frame/input binding')
            if c['policy']=='reliable_auxiliary':v=auxiliary_case(p,c,systems[c['frame']],q,guard)
            else:v=q.audit_case(p,c['case_id'],systems[c['frame']])|dict(frame=c['frame'],policy=c['policy'])
            rows.append(v)
        except Exception as exc:rows.append(dict(**c,status='FAIL_SAVED_EVIDENCE_AUDIT',qualified=False,error=repr(exc)))
    prepare.verify(expected);guard()
    return dict(status='PASS_ALL_NINE_CHO_OUTCOMES_AUDITED' if all(r['status'].startswith(('PASS_','AUDITED_')) for r in rows) else 'FAIL_ADDITIONAL_CHO_COHORT_AUDIT',
        cases=rows,case_denominator=9,qualified_cases=sum(r['qualified'] for r in rows),plan_sha256=expected,audit_inputs_sha256=audit_sha,
        references=identity(HERE/'reference-v1/result.json'),reference_capture=identity(HERE/'reference-capture-v1/result.json'),
        scientific_factorizations_executed=0,solver_trajectories_executed=0,native_execution=False,performance_claimed=False,held_out=False,
        scope='Three complete frames from the already used development trajectory. Projected checkpoint/ledger replay is conditional on saved H; auxiliary products and event arithmetic are fully replayed. Source-H64 quality is diagnostic only.')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--plan-sha256',required=True);a.add_argument('--audit-inputs-sha256',required=True);a.add_argument('--output',type=Path,required=True);x=a.parse_args()
    need(not x.output.exists(),'Fresh audit output');r=audit_all(x.plan_sha256,x.audit_inputs_sha256)
    with x.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
    print(json.dumps(r,indent=2));raise SystemExit(0 if r['status']=='PASS_ALL_NINE_CHO_OUTCOMES_AUDITED' else 2)
