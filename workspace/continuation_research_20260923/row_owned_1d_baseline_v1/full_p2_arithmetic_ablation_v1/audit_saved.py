"""Conditional saved-vector and independent endpoint audit; no solver/H-model rerun."""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_host_control_v1/audit_saved.py'
PARENT_SHA='967c1cca46b1cab9cf912859486cf4e6ae3d8a5b5d0afd1a477072b3085fbf9f'
PASS='PASS_P2_ARITHMETIC_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'
CASES=(dict(case_id='fullrow-P2-naive-all',arm='naive_all',mode='all_products',krylov_arm='naive',checkpoint_arm='naive',accumulation_order='increasing_column',owner_merge=False),
       dict(case_id='fullrow-P2-naive-Hp-neumaier-Hq',arm='naive_hp_neumaier_hq',mode='all_products',krylov_arm='naive',checkpoint_arm='neumaier',accumulation_order='increasing_column',owner_merge=False))


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def load_parent():
    need(identity(PARENT)['sha256']==PARENT_SHA,'Pinned qualified P2 saved auditor')
    spec=importlib.util.spec_from_file_location('arithmetic_P2_saved_parent',PARENT)
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);return p


def ledger_function():
    p=load_parent();raw=PARENT.read_text(encoding='utf8')
    tree=ast.parse(raw);nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='verify_model_ledger']
    need(len(nodes)==1,'One preserved all-product ledger')
    text=ast.get_source_segment(raw,nodes[0])
    for old,new in [
        ("need(case==CASES[0],'Exactly one prospective case')","need(case in CASES,'One of two prospective arithmetic cases')\n    policy={purpose:case[purpose+'_arm'] for purpose in ('krylov','checkpoint')}"),
        ("arm='neumaier'","arm=policy[purpose]"),
        ("'fullrow_neumaier_products_'+purpose","'fullrow_'+policy[purpose]+'_products_'+purpose"),
        ("'fullrow_neumaier_terms_'+purpose","'fullrow_'+policy[purpose]+'_terms_'+purpose"),
    ]:
        need(text.count(old)==1,'Exact arithmetic-ledger adapter '+old);text=text.replace(old,new,1)
    scope=dict(p.__dict__,CASES=CASES)
    exec(compile(text,str(Path(__file__))+':ledger','exec'),scope)
    return scope['verify_model_ledger']


verify_model_ledger=ledger_function()


def verify_plan(expected):
    import prepare
    need(identity(HERE/'plan.json')['sha256']==expected,'Explicit prospective two-case plan')
    plan=json.loads((HERE/'plan.json').read_bytes())
    need(plan['schema']=='frame997-fullrow-P2-arithmetic-ablation-v1' and plan['cases']==list(CASES)==list(prepare.CASES),'Both fixed arithmetic cases')
    need(plan['frame']==997 and plan['n']==3000 and plan['nnz']==1259670,'Exact represented source problem')
    need(plan['inner_search_passes']==plan['inner_residual_passes']==plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'All protected P2 projection policies')
    need(plan['cold_start'] is True and plan['online_eta']==5e-7 and plan['offline_eta']==plan['offline_charge_max']==1e-6 and plan['neutrality']==2**-24,'Unchanged cold input and gates')
    need(plan['maxiter']==200 and plan['period']==16 and plan['outer_seconds']==120 and plan['cooperative_seconds']==110,'Fixed per-case bounds')
    need(plan['scientific_attempts_total']==2 and plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'Two cases once each, no retry')
    need(plan['all_product_grouping']==dict(width=1,column_band=3000,local_reverse=False,owner_merge=False),'Forward full-row grouping for both purposes')
    need(plan['parent_plan_sha256']==prepare.PARENT_SHA and identity(prepare.PARENT/'plan.json')['sha256']==prepare.PARENT_SHA,'Preserved all-Neumaier P2 predecessor')
    for group in ('core_modules','inputs','dependencies'):
        for n,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned '+group+' '+n)
    need(plan['core_modules']['core.py']['sha256']==prepare.CORE_SHA,'Original unmodified P2 recurrence')
    for n,pin in plan['local_files'].items():need(identity(HERE/n)==pin,'Frozen local producer '+n)
    for n,pin in plan['source_proof'].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Preserved source policy proof '+n)
    need(plan['baseline_bindings']==prepare.baseline_bindings() and plan['baseline_rerun'] is False,'Exact existing all-Neumaier outcome, never rerun')
    return plan


def summarize(reports,g):
    need(len(reports)==2 and [r['case_id'] for r in reports]==[c['case_id'] for c in CASES],'Both outcomes retained in prospective order')
    accepted=[r['case_id'] for r in reports if g.qualified(r) and r.get('model_ledger',{}).get('complete_successful_path') is True]
    audited=[r['case_id'] for r in reports if r.get('completed_scientific_outcome') is True
        and r.get('full_replay_performed') is True and r.get('replay',{}).get('vector_scalar_recurrence_replayed') is True
        and r.get('model_ledger',{}).get('recorded_counts_verified') is True
        and r.get('model_ledger',{}).get('complete_successful_path') is True and 'endpoint' in r
        and r.get('status') in (PASS,'PASS_AUDITED_ITERATION_CAP_OUTCOME','FAIL_INDEPENDENT_ENDPOINT_GATES')]
    return dict(status='PASS_BOTH_P2_ARITHMETIC_OUTCOMES_AUDITED' if len(audited)==2 else 'NOT_BOTH_P2_ARITHMETIC_OUTCOMES_AUDITED',
        cases=reports,planned_case_count=2,qualified_case_count=len(accepted),qualified_case_ids=accepted,
        audited_outcome_count=len(audited),audited_case_ids=audited,no_case_omitted=True,cpu_only=True,
        native_execution=False,native_prediction=False,performance_claimed=False,H_products_independently_replayed=False,
        all_floating_operations_independently_replayed=False,count_to_native_SUM_phases_claimed=False,
        native_reduction_order_reproduced=False,compensation_necessity_assumed=False,
        cap_outcomes_are_scientific_results_not_infrastructure_failures=True)


def helpers(expected):
    need(isinstance(expected,str) and re.fullmatch('[0-9a-f]{64}',expected) is not None,'Explicit plan SHA')
    p=load_parent();p.HERE=HERE;p.CASES=CASES;p.PASS=PASS
    p.verify_plan=verify_plan;p.verify_model_ledger=verify_model_ledger;p.summarize=summarize
    return p.helpers(expected)


def audit_all(expected):
    m=helpers(expected);result=m.audit_all(expected)
    plan=verify_plan(expected);binding=plan['baseline_bindings'];old=json.loads(Path(binding['audit']['path']).read_bytes())
    result.update(auditor=identity(Path(__file__)),preserved_P2_auditor=identity(PARENT),
        baseline_reused_without_rerun=dict(bindings=binding,status=old['status'],case=old['cases'][0],
            source_case_or_H_model_rerun=False),
        policy='Unchanged P2 recurrence; full-row naive Hp in both new arms, naive or Neumaier Hq.',
        native_reduction_order_reproduced=False,source_solver_or_H_model_rerun=False)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive local audit output')
    result=audit_all(args.plan_sha256)
    with args.output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False));raise SystemExit(0 if result['status']=='PASS_BOTH_P2_ARITHMETIC_OUTCOMES_AUDITED' else 2)
