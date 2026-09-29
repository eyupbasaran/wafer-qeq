"""Matched selective stopping-policy audit from pinned arithmetic and threshold helpers."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_arithmetic_ablation_v1/audit_saved.py'
PARENT_SHA='6e1c17776e1cdbee4b7746b77076d8e2ac5852310117c0ff79255c6d940c3cb1'
STOP=HERE.parent/'full_p2_stop_policy_v1/audit_saved.py'
STOP_SHA='05ff138d51dd97473248b213ecbaa98196e589421f0ab4b08f8f66673b307421'
PASS='PASS_SELECTIVE_STOP_POLICY_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'
CASES=(dict(case_id='fullrow-P2-naive-Hp-neumaier-Hq-online1e-6',arm='naive_hp_neumaier_hq',mode='all_products',
    krylov_arm='naive',checkpoint_arm='neumaier',accumulation_order='increasing_column',owner_merge=False),)


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def load(path,sha,name):
    need(identity(path)['sha256']==sha,'Exact saved helper '+name)
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def load_parent():return load(PARENT,PARENT_SHA,'selective_stop_strict_parent')
def load_stop():return load(STOP,STOP_SHA,'selective_stop_threshold_helper')


def ledger():
    parent=load_parent();function=parent.ledger_function();function.__globals__['CASES']=CASES;return function


verify_model_ledger=ledger()
terminal_interpretation=load_stop().terminal_interpretation


def verify_plan(expected):
    import prepare
    need(identity(HERE/'plan.json')['sha256']==expected,'Explicit prospective matched-policy plan')
    plan=json.loads((HERE/'plan.json').read_bytes())
    need(plan==prepare.prospective() and plan['cases']==list(CASES),'Exact new plan and unchanged evidence bindings')
    need(plan['cold_start'] is True and plan['online_eta']==1e-6 and plan['parent_online_eta']==5e-7
        and plan['offline_eta']==plan['offline_charge_max']==1e-6 and plan['neutrality']==2**-24,'Matched stopping and unchanged endpoint gates')
    need(plan['inner_search_passes']==plan['inner_residual_passes']==plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'Original protected P2 passes')
    need(plan['maxiter']==200 and plan['period']==16 and plan['outer_seconds']==120 and plan['cooperative_seconds']==110
        and plan['scientific_attempts_total']==plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'Exactly one bounded new attempt')
    need(plan['stop_policy_sensitivity'] is True and plan['original_online_policy_qualified'] is False
        and plan['old_traces_reused_as_counterfactual'] is False,'Separate policy, no relabelled old trajectory')
    return plan


def summarize(reports,g):
    helper=load_stop();helper.CASES=CASES;helper.PASS=PASS
    result=helper.summarize(reports,g);result['status']=result['status'].replace('P2_STOP_POLICY','SELECTIVE_STOP_POLICY')
    result['novel_algorithm_claimed']=False;return result


def helpers(expected):
    helper=load_stop();helper.HERE=HERE;helper.CASES=CASES;helper.PASS=PASS
    helper.load_parent=load_parent;helper.verify_plan=verify_plan
    helper.verify_model_ledger=verify_model_ledger;helper.summarize=summarize
    return helper.helpers(expected)


def audit_all(expected):
    result=helpers(expected).audit_all(expected);plan=verify_plan(expected)
    result.update(auditor=identity(Path(__file__)),preserved_arithmetic_auditor=identity(PARENT),
        preserved_threshold_auditor=identity(STOP),strict_outcomes_reused_without_rerun=plan['baseline_bindings'],
        matched_online1e6_outcomes_reused_without_rerun=plan['matched_online1e6_outcomes'],
        source_solver_or_H_model_rerun=False,native_reduction_order_reproduced=False,
        policy='Fresh original-P2 naive-Hp/Neumaier-Hq control at online1e-6; independent gates unchanged.')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive saved audit')
    result=audit_all(args.plan_sha256)
    with args.output.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False));raise SystemExit(0 if result['status']=='PASS_ONE_SELECTIVE_STOP_POLICY_OUTCOME_AUDITED' else 2)
