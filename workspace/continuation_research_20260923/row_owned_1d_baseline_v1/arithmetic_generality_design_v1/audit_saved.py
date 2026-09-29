"""Fixed twelve-case saved audit; no solver import, H-model execution or new solve."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time
import numpy as np
from scipy import sparse
import prepare

HERE=Path(__file__).resolve().parent
CASES=prepare.CASES
PASS='PASS_TEMPORAL_P2_ARITHMETIC_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'
STOP=HERE.parent/'full_p2_stop_policy_v1/audit_saved.py'
STOP_SHA='05ff138d51dd97473248b213ecbaa98196e589421f0ab4b08f8f66673b307421'
PAIR=HERE.parent/'pairwise_checkpoint_host_v1/audit_saved.py'
PAIR_SHA='fc75af574a264247db4669df02f9b7c44a5431512d2c24ccb7738034ed5d65cf'
COHORT=HERE.parents[1]/'single_pass_cohort_v1/audit_saved.py'
COHORT_SHA='0ce37b0c784cc345cb6f4bbaf425d83ce4269a08d47eda84fd70670bd1cfee5f'
OWNER_SHA='c4f23866ccdf3a02f1a1ca87f23082693d7e9b06ff73c13a76bde97d4cfa0137'
need=prepare.need
identity=prepare.identity
read=prepare.read


def load(path,sha,name):
    need(identity(path)['sha256']==sha,'Pinned independent saved auditor '+name)
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def ledger_functions():
    stop=load(STOP,STOP_SHA,'cohort_stop_ledger');ordinary=stop.load_parent().ledger_function()
    ordinary.__globals__['CASES']=CASES
    pair=load(PAIR,PAIR_SHA,'cohort_pairwise_ledger')
    # Its single-case equality guard remains intact, with the exact case bound per call.
    def verify(result,case,nnz,census,complete=False):
        need(case in CASES,'One of twelve exact cases')
        if case['checkpoint_label']=='pairwise':
            pair.CASES=(case,);return pair.verify_model_ledger(result,case,nnz,census,complete)
        return ordinary(result,case,nnz,census,complete)
    return verify,pair.row_census


verify_model_ledger,row_census=ledger_functions()


def helpers(expected):
    need(isinstance(expected,str) and re.fullmatch('[0-9a-f]{64}',expected),'Explicit frozen plan SHA')
    stop=load(STOP,STOP_SHA,'cohort_threshold_replay')
    stop.HERE=HERE;stop.CASES=CASES;stop.PASS=PASS
    stop.verify_model_ledger=verify_model_ledger
    m=stop.helpers(expected);p=m.parent(expected);g=p.helpers();a=p.recurrence_helpers(g)
    need(a.ONLINE==a.replay.__globals__['ONLINE']==np.float32(1e-6)
         and a.XI==np.float32(2**-24),'Both copied replay threshold scopes and neutrality')
    # Preserve the accepted/capped audit body, adapting only frame/input and P2 identity.
    path=Path(p.__file__);need(identity(path)['sha256']==OWNER_SHA,'Exact terminal-aware case auditor')
    raw=path.read_text(encoding='utf8');nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='audit_case']
    need(len(nodes)==1,'One independent case-audit body');code=ast.get_source_segment(raw,nodes[0])
    edits=[("result['frame']==997","result['frame']==case['frame']"),
           ("result['inner_search_passes']==result['inner_residual_passes']==1","result['inner_search_passes']==result['inner_residual_passes']==2"),
           ("report['source_case_files']={", "need(result['inputs']==plan['inputs'] and result['zero_start'] is True,'Exact per-frame cold input binding')\n"
            "        if result['scientific_attempts']==1:\n"
            "            need(result['online_eta']==float(np.float32(1e-6)) and result['stop_policy_sensitivity'] is True\n"
            "                and result['original_online_policy_qualified'] is False,'New online policy explicitly recorded')\n"
            "        report['source_case_files']={")]
    for old,new in edits:
        need(code.count(old)==1,'Unique temporal audit adaptation '+old);code=code.replace(old,new,1)
    exec(compile(code,str(Path(__file__))+':case','exec'),p.__dict__)
    p.audit_adaptation_sha256=hashlib.sha256(code.encode()).hexdigest()
    return p,g,a


def verify_plan(expected):
    need(identity(HERE/'plan.json')['sha256']==expected,'Explicit prospective cohort plan')
    plan=read(HERE/'plan.json');need(plan==prepare.prospective(),'All frozen source, frame and policy identities')
    need(plan['cases']==list(CASES) and plan['case_order']==[c['case_id'] for c in CASES]
         and len(CASES)==12 and plan['scientific_attempts_total']==12,'Closed ordered twelve-case denominator')
    need(plan['online_eta']==1e-6 and plan['offline_eta']==plan['offline_charge_max']==1e-6
         and plan['neutrality']==2**-24 and plan['cold_start'] is True,'Frozen common numerical gates')
    need(all(plan[n]==2 for n in ('initial_passes','inner_search_passes','inner_residual_passes','checkpoint_charge_passes','checkpoint_gradient_passes')),'All protected original P2 sites')
    need(plan['period']==16 and plan['maxiter']==200 and plan['cooperative_seconds']==110
         and plan['outer_seconds']==120 and plan['batch_seconds']==1440
         and plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'Finite single-attempt limits')
    _,expected_audit=prepare.input_bindings();audit=read(HERE/'audit-inputs.json')
    need(audit==expected_audit and audit['solver_may_read'] is False,'Exact separate frame-specific reference contract')
    return plan,audit


def frame_problem(case,frame,audit,a):
    need(case['frame']==frame['frame'] and frame['n']==3000,'Frame identity')
    cohort=load(COHORT,COHORT_SHA,'cohort_frame_reference_join')
    data=cohort.frame_data(dict(frame=case['frame'],nnz=frame['nnz'],inputs=frame['inputs']),audit,a)
    problem=dict(h64=data['h64'],chi=data['chi64'],reference=data['reference'],inverse=data['inverse'],
        vectors={n:v[data['p']].copy() for n,v in data['inputs'].items()},original=data['original'],
        kkt_relative_residual=data['kkt_relative_residual'],reference_identity=data['reference_identity'],
        reference_audit_identity=data['preparation_identity'])
    h=sparse.load_npz(frame['inputs']['h32_csr.npz']['path']);p=data['p'];matrix=h[p,:][:,p].tocsr();matrix.sort_indices()
    return problem,row_census(matrix)


def audited(report):
    replay=report.get('replay') or {};ledger=report.get('model_ledger') or {};counts=report.get('actual_reported_counts') or {}
    endpoint=report.get('endpoint')
    if not (report.get('completed_scientific_outcome') is True and report.get('full_replay_performed') is True
        and report.get('scientific_attempts')==1 and isinstance(endpoint,dict) and type(endpoint.get('offline_joint_pass')) is bool
        and replay.get('vector_scalar_recurrence_replayed') is True and replay.get('checkpoint_projection_and_online_gate_bits_verified') is True
        and ledger.get('recorded_counts_verified') is True and ledger.get('complete_successful_path') is True
        and ledger.get('record_order_and_grouping_verified') is True
        and report.get('status') in (PASS,'PASS_AUDITED_ITERATION_CAP_OUTCOME','FAIL_INDEPENDENT_ENDPOINT_GATES')):return False
    fields=('completed_updates','H32_krylov','H32_checkpoint','global_scalar_reductions_fp32')
    if not all(type(counts.get(k)) is int and counts[k]>0 for k in fields):return False
    return (replay.get('updates')==counts['completed_updates']==counts['H32_krylov']
        and replay.get('checkpoints')==counts['H32_checkpoint']
        and replay.get('total_H')==counts['H32_krylov']+counts['H32_checkpoint']==ledger.get('requested_calls')==ledger.get('completed_calls')
        and replay.get('logical_scalar_reductions')==counts['global_scalar_reductions_fp32']
        and ledger.get('by_purpose')==dict(krylov=counts['H32_krylov'],checkpoint=counts['H32_checkpoint']))


def summarize(reports,g):
    need(len(reports)==12 and [r['case_id'] for r in reports]==[c['case_id'] for c in CASES],'All twelve outcomes in fixed order, no selection')
    for case,r in zip(CASES,reports):need(r['case']==case,'Exact case/frame/policy correspondence')
    audit_ids=[r['case_id'] for r in reports if audited(r)]
    valid={r['case_id']:bool(audited(r) and g.qualified(r)) for r in reports}
    totals={}
    for label in prepare.LABELS:
        group=[r for r in reports if r['case']['checkpoint_label']==label]
        counts={k:sum(r.get('actual_reported_counts',{}).get(k,0) for r in group
                      if type(r.get('actual_reported_counts',{}).get(k,0)) is int and r.get('actual_reported_counts',{}).get(k,0)>=0)
                for k in ('completed_updates','H32_krylov','H32_checkpoint','global_scalar_reductions_fp32')}
        totals[label]=dict(planned=4,qualified=sum(valid[r['case_id']] for r in group),audited=sum(audited(r) for r in group),
            observed_reported_counts=counts,all_counts_independently_audited=all(audited(r) for r in group),
            accepted_solve_comparison_qualified=all(valid[r['case_id']] for r in group))
    byid={r['case_id']:r for r in reports};comparisons=[]
    for frame in prepare.FRAMES:
        for left,right in (('ordinary','pairwise'),('ordinary','neumaier'),('pairwise','neumaier')):
            x=byid[f'frame-{frame}-{left}'];y=byid[f'frame-{frame}-{right}'];ok=valid[x['case_id']] and valid[y['case_id']]
            comparisons.append(dict(frame=frame,baseline=left,candidate=right,both_accepted=ok,
                candidate_minus_baseline_counts=({k:y['actual_reported_counts'][k]-x['actual_reported_counts'][k]
                    for k in ('completed_updates','H32_krylov','H32_checkpoint','global_scalar_reductions_fp32')} if ok else None)))
    return dict(status='PASS_ALL_TWELVE_ARITHMETIC_OUTCOMES_AUDITED' if len(audit_ids)==12 else 'INCOMPLETE_OR_FAILED_TWELVE_CASE_AUDIT',
        cases=reports,planned_case_count=12,audited_outcome_count=len(audit_ids),audited_case_ids=audit_ids,
        qualified_case_count=sum(valid.values()),qualified_case_ids=[k for k,v in valid.items() if v],no_case_omitted=True,
        totals=totals,paired_comparisons=comparisons,cpu_only=True,native_execution=False,native_prediction=False,
        performance_claimed=False,H_products_independently_replayed=False,all_floating_operations_independently_replayed=False,
        source_solver_or_H_model_rerun=False,count_to_native_SUM_phases_claimed=False,compensation_necessity_assumed=False,
        original_online_policy_qualified=False,cap_outcomes_are_scientific_results_not_infrastructure_failures=True,
        scope='Four previously used correlated frames, cold P2 only; not held-out, warm-start, native or general chemistry validation.')


def batch_attempts(plan):
    folder=HERE/'batch-v1';intent=read(folder/'intent.json');batch=read(folder/'result.json');pin=identity(HERE/'plan.json')
    need(intent==dict(plan=pin,case_order=plan['case_order'],limit_seconds=1440),'Exact fixed batch intent')
    need(batch['plan']==pin and batch['max_scientific_attempts']==12 and batch['source_case_retries']==0
         and batch['native_execution'] is False and batch['limit_seconds']==1440,'Bounded batch custody')
    ids=[r['case_id'] for r in batch['cases']]
    need(ids==plan['case_order'][:len(ids)] and len(ids)==len(set(ids)),'Only ordered unique attempted cases')
    for item in batch['cases']:
        capture=HERE/('capture-'+item['case_id']+'-v1')/'result.json'
        need(item['capture']==identity(capture),'Every attempted capture bound')
        cap=read(capture);need(item['known_terminated']==cap['known_terminated'] and item['passed']==cap['passed'],'Batch and child agree')
    return ids,batch


def audit_all(expected):
    start=time.monotonic();plan,refs=verify_plan(expected);p,g,a=helpers(expected)
    try:attempted,batch=batch_attempts(plan);batch_error=None
    except Exception as exc:attempted=[];batch={};batch_error=repr(exc)
    data={};reports=[]
    for case in CASES:
        try:
            need(case['case_id'] in attempted,'Case not part of the closed recorded batch')
            frame=plan['frames'][str(case['frame'])]
            if case['frame'] not in data:data[case['frame']]=frame_problem(case,frame,refs,a)
            problem,census=data[case['frame']];perframe=dict(plan,frame=case['frame'],nnz=frame['nnz'],inputs=frame['inputs'])
            report=p.audit_case(case,perframe,g,a,problem,census)
            report.update(reference=problem['reference_identity'],reference_preparation=problem['reference_audit_identity'],
                kkt_relative_residual=problem['kkt_relative_residual'],row_census=census)
        except Exception as exc:
            report=dict(case_id=case['case_id'],case=case,status='FAIL_SAVED_CASE_AUDIT',qualified=False,error=repr(exc))
        report.pop('fixed_own_chunk_assumption',None);report.pop('native_schedule_reproduced',None)
        reports.append(report)
    result=summarize(reports,g)
    result.update(plan=identity(HERE/'plan.json'),audit_inputs=identity(HERE/'audit-inputs.json'),auditor=identity(Path(__file__)),
        attempted_cases=len(attempted),batch_error=batch_error,batch_status=batch.get('status'),
        case_audit_adaptation_sha256=p.audit_adaptation_sha256,terminal_adaptation_sha256=a.terminal_adaptation_sha256,
        preserved_helpers={str(path):identity(path) for path in (STOP,PAIR,COHORT)},elapsed_seconds_operational=time.monotonic()-start)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive local audit output')
    result=audit_all(args.plan_sha256)
    with args.output.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False));raise SystemExit(0 if result['status']=='PASS_ALL_TWELVE_ARITHMETIC_OUTCOMES_AUDITED' else 2)
