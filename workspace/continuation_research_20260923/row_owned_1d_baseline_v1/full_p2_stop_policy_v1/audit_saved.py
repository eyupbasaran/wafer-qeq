"""Independent saved P2 stopping-policy audit; no solver or H-model execution."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import numpy as np
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_arithmetic_ablation_v1/audit_saved.py'
PARENT_SHA='6e1c17776e1cdbee4b7746b77076d8e2ac5852310117c0ff79255c6d940c3cb1'
PASS='PASS_P2_STOP_POLICY_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'
CASES=(dict(case_id='fullrow-P2-naive-all-online1e-6',arm='naive_all',mode='all_products',
    krylov_arm='naive',checkpoint_arm='naive',accumulation_order='increasing_column',owner_merge=False),)

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def load_parent():
    need(identity(PARENT)['sha256']==PARENT_SHA,'Pinned independent strict P2 arithmetic auditor')
    spec=importlib.util.spec_from_file_location('stop_policy_preserved_P2_arithmetic_auditor',PARENT)
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);return p

def ledger():
    p=load_parent();fn=p.ledger_function();fn.__globals__['CASES']=CASES;return fn

verify_model_ledger=ledger()

def verify_plan(expected):
    import prepare
    need(identity(HERE/'plan.json')['sha256']==expected,'Explicit frozen one-case plan')
    plan=json.loads((HERE/'plan.json').read_bytes())
    need(plan['schema']=='frame997-fullrow-P2-stop-policy-v1' and plan['cases']==list(CASES)==list(prepare.CASES),'Sole prospective naive-all case')
    need(plan['frame']==997 and plan['n']==3000 and plan['nnz']==1259670,'Exact source problem')
    need(plan['inner_search_passes']==plan['inner_residual_passes']==plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'Unchanged protected P2 projections')
    need(plan['cold_start'] is True and plan['online_eta']==1e-6 and plan['parent_online_eta']==5e-7
        and plan['offline_eta']==plan['offline_charge_max']==1e-6 and plan['neutrality']==2**-24,'Only online threshold changed')
    need(plan['maxiter']==200 and plan['period']==16 and plan['outer_seconds']==120 and plan['cooperative_seconds']==110,'Exact finite bounds')
    need(plan['scientific_attempts_total']==plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'One source attempt only')
    need(plan['all_product_grouping']==dict(width=1,column_band=3000,local_reverse=False,owner_merge=False),'Same full-row arithmetic')
    need(plan['parent_plan_sha256']==prepare.PARENT_SHA and identity(prepare.PARENT/'plan.json')['sha256']==prepare.PARENT_SHA,'Exact strict prior plan')
    need(plan['stop_policy_sensitivity'] is True and plan['original_online_policy_qualified'] is False
        and plan['old_traces_reused_as_counterfactual'] is False and plan['baseline_rerun'] is False,'Separate policy qualification')
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned '+group+' '+name)
    need(plan['core_modules']['core.py']['sha256']==prepare.CORE_SHA,'Original core file unchanged')
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Frozen local producer '+name)
    for name,pin in plan['source_proof'].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Preserved source policy proof '+name)
    need(plan['baseline_bindings']==prepare.baseline_bindings(),'Exact preserved strict and mixed outcomes')
    return plan

def summarize(reports,g):
    need(len(reports)==1 and reports[0]['case_id']==CASES[0]['case_id'],'Only planned outcome retained')
    r=reports[0]
    accepted=g.qualified(r) and r.get('model_ledger',{}).get('complete_successful_path') is True
    audited=(r.get('completed_scientific_outcome') is True and r.get('full_replay_performed') is True
        and r.get('replay',{}).get('vector_scalar_recurrence_replayed') is True and 'endpoint' in r
        and r.get('model_ledger',{}).get('recorded_counts_verified') is True
        and r.get('model_ledger',{}).get('complete_successful_path') is True
        and r.get('status') in (PASS,'PASS_AUDITED_ITERATION_CAP_OUTCOME','FAIL_INDEPENDENT_ENDPOINT_GATES'))
    return dict(status='PASS_ONE_P2_STOP_POLICY_OUTCOME_AUDITED' if audited else 'NOT_ONE_P2_STOP_POLICY_OUTCOME_AUDITED',
        cases=reports,planned_case_count=1,qualified_case_count=int(accepted),audited_outcome_count=int(audited),no_case_omitted=True,
        cpu_only=True,native_execution=False,native_prediction=False,performance_claimed=False,
        H_products_independently_replayed=False,all_floating_operations_independently_replayed=False,
        stop_policy_sensitivity=True,original_online_policy_qualified=False,old_traces_reused_as_counterfactual=False,
        online_eta=1e-6,parent_online_eta=5e-7,offline_eta=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        cap_outcomes_are_scientific_results_not_infrastructure_failures=True,compensation_necessity_assumed=False)

def terminal_interpretation(status,endpoint):
    budget=bool(endpoint['projected_relative_residual']<=1e-6 and endpoint['scaled_neutrality']<=2**-24)
    if status!='ITERATION_CAP':label='ONLINE_CANDIDATE_WITH_INDEPENDENT_ENDPOINT_AUDIT'
    elif not endpoint['offline_joint_pass']:label='CAPPED_TERMINAL_INDEPENDENT_ENDPOINT_FAILURE'
    elif budget:label='CAPPED_FP32_ONLINE_REJECTION_DESPITE_REFERENCE_ONLINE_BUDGET_PASS'
    else:label='CAPPED_OFFLINE_ACCEPTABLE_BUT_REFERENCE_ONLINE_BUDGET_NOT_MET'
    return dict(classification=label,reference_fp64_online_budget_pass=budget,
        independent_endpoint_gates_pass=endpoint['offline_joint_pass'],actual_device_gate_evaluated=False,
        scope='FP64 reference diagnostic uses the new1e-6 online threshold; no native decision is inferred.')

def helpers(expected):
    need(isinstance(expected,str) and re.fullmatch('[0-9a-f]{64}',expected),'Explicit plan SHA')
    p=load_parent();p.HERE=HERE;p.CASES=CASES;p.PASS=PASS
    p.verify_plan=verify_plan;p.verify_model_ledger=verify_model_ledger;p.summarize=summarize
    m=p.helpers(expected);original_parent=m.parent
    def parent(sha):
        v=original_parent(sha);original_recurrence=v.recurrence_helpers;original_case=v.audit_case
        def recurrence(g):
            a=original_recurrence(g)
            need(a.ONLINE==np.float32(5e-7) and a.replay.__globals__['ONLINE']==np.float32(5e-7),'Original independent strict threshold')
            # The replay's copied globals control both trigger reasons and acceptance.
            a.ONLINE=np.float32(1e-6);a.replay.__globals__['ONLINE']=np.float32(1e-6)
            need(a.XI==np.float32(2**-24),'Neutrality unchanged')
            return a
        def audit_case(case,plan,g,a,problem,census):
            report=original_case(case,plan,g,a,problem,census)
            if report.get('candidate_status') is not None:
                try:
                    result=json.loads((HERE/'cases'/case['case_id']/'result.json').read_bytes())
                    need(result['online_eta']==float(np.float32(1e-6)) and result['stop_policy_sensitivity'] is True
                        and result['original_online_policy_qualified'] is False,'Saved candidate explicitly uses new threshold')
                except Exception as exc:report.update(status='FAIL_SAVED_CASE_AUDIT',qualified=False,error=repr(exc))
            return report
        v.recurrence_helpers=recurrence;v.terminal_interpretation=terminal_interpretation;v.audit_case=audit_case
        return v
    m.parent=parent;return m

def audit_all(expected):
    result=helpers(expected).audit_all(expected);plan=verify_plan(expected)
    baseline=json.loads(Path(plan['baseline_bindings']['audit']['path']).read_bytes())
    result.update(auditor=identity(Path(__file__)),preserved_P2_arithmetic_auditor=identity(PARENT),
        prior_outcomes_reused_without_rerun=dict(bindings=plan['baseline_bindings'],cases=baseline['cases'],source_case_or_H_model_rerun=False),
        source_solver_or_H_model_rerun=False,native_reduction_order_reproduced=False,
        policy='Original full-row naive P2; online1e-6 affects triggers and acceptance. Offline gates unchanged.')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive audit output')
    result=audit_all(args.plan_sha256)
    with args.output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False));raise SystemExit(0 if result['status']=='PASS_ONE_P2_STOP_POLICY_OUTCOME_AUDITED' else 2)
