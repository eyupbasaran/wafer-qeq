"""Prospective single pairwise-checkpoint host case; freezing requires later review."""
import copy
import hashlib
import json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_host_control_v1'
PARENT_SHA='4e009d3a5d6fbd3b02db618e6da73e628f63f69a336455e0cd08625cf6a43f84'
CORE_SHA='b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f'
COMPARISON=HERE.parent/'full_p2_arithmetic_ablation_v1'
COMPARISON_PLAN_SHA='482d41b6df00525e0ba12714aa7bfe0d794c9dde42d7a476cb2a28a9638cc4a5'
COMPARISON_AUDIT_SHA='de0909246a96555a9f70dc86c3864563ab2604506cde6cae8a2668cd7d649d2b'
TREE=dict(product_order='increasing_column',leaf_padding='positive_zero_to_next_power_of_two_per_row',
    empty_row_padded_leaves=1,combination='adjacent_pairs_each_level',arithmetic='separately_rounded_FP32_products_and_sums',owner_merge=False)
CASES=(dict(case_id='fullrow-P2-naive-Hp-pairwise-Hq',arm='naive_hp_pairwise_hq',mode='all_products',
    krylov_arm='naive',checkpoint_arm='pairwise',accumulation_order='purpose_specific',owner_merge=False),)
FILES=('model.py','adapter.py','derive.py','prepare.py','run_case.py','audit_saved.py','test_control.py','PROTOCOL.md','tests-v1/result.json')
need=derive.need


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved source/evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def comparison_bindings():
    paths={'plan':COMPARISON/'plan.json','audit':COMPARISON/'audit-result-v1.json',
           'audit_capture':COMPARISON/'audit-capture-v1/result.json'}
    need(identity(paths['plan'])['sha256']==COMPARISON_PLAN_SHA and identity(paths['audit'])['sha256']==COMPARISON_AUDIT_SHA,'Exact previous arithmetic comparison')
    report=json.loads(paths['audit'].read_bytes());need(report['status']=='PASS_BOTH_P2_ARITHMETIC_OUTCOMES_AUDITED'
        and report['audited_outcome_count']==2,'Both accepted/capped comparison outcomes audited')
    audit_capture=json.loads(paths['audit_capture'].read_bytes())
    need(audit_capture['passed'] is True and audit_capture['known_terminated'] is True
        and audit_capture['returncode']==0 and audit_capture['failure'] is None,'Saved comparison audit completed')
    reports={item['case_id']:item for item in report['cases']}
    need(set(reports)=={'fullrow-P2-naive-all','fullrow-P2-naive-Hp-neumaier-Hq'},'Both pinned comparison cases present')
    for case in ('fullrow-P2-naive-all','fullrow-P2-naive-Hp-neumaier-Hq'):
        for name in ('result.json','vectors.npz'):
            path=COMPARISON/'cases'/case/name
            need(identity(path)==reports[case]['source_case_files'][name],'Comparison artifact bound by pinned audit '+case+'/'+name)
            paths[case+'/'+name]=path
        path=COMPARISON/('capture-'+case+'-v1')/'result.json'
        need(identity(path)==reports[case]['watchdog_files']['result.json']
            and json.loads(path.read_bytes())==reports[case]['watchdog'],'Comparison capture bound by pinned audit '+case)
        paths[case+'/capture']=path
    return {name:dict(path=str(path),**identity(path)) for name,path in paths.items()}


def bindings():
    need(identity(PARENT/'plan.json')['sha256']==PARENT_SHA,'Pinned original P2 plan')
    plan=json.loads((PARENT/'plan.json').read_bytes())
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Preserved '+group+' '+name)
    need(plan['core_modules']['core.py']['sha256']==CORE_SHA,'Unmodified original P2 recurrence')
    comparison_bindings();return plan


def prospective():
    plan=copy.deepcopy(bindings());need((HERE/'run_case.py').read_bytes()==derive.source(),'Exact derived one-case runner')
    old=plan['dependencies']['fullrow_model'];plan['dependencies']['forward_fullrow_model']=old
    plan['dependencies']['fullrow_model']=dict(path=str(HERE/'model.py'),**identity(HERE/'model.py'))
    plan.update(schema='frame997-fullrow-P2-pairwise-checkpoint-v1',cases=list(CASES),scientific_attempts_total=1,
        parent_plan_sha256=PARENT_SHA,parent_runner_sha256=derive.PARENT_SHA,comparison_bindings=comparison_bindings(),
        local_files={name:identity(HERE/name) for name in FILES},pairwise_checkpoint_tree=TREE,
        recurrence_policy='Original P2 core unchanged. Forward naive full-row Hp and fixed pairwise full-row Hq only.',
        model_scope='Host arithmetic falsification baseline. Adjacent balanced FP32 pair trees with per-row power-of-two zero padding. No native mapping, timing or reduction-order prediction.',
        comparison='Reuse the existing naive-all and naive-Hp/Neumaier-Hq outcomes without rerunning either.',
        native_source_correspondence=dict(projection_policy_only=True,candidate_arithmetic_is_counterfactual=True,native_reduction_order_reproduced=False),
        baseline_rerun=False,source_cases_run_during_preparation=0)
    return plan


def prepare():
    need(not(HERE/'plan.json').exists() and not(HERE/'cases').exists(),'Fresh one-case plan only')
    test=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Bounded toy tests passed')
    plan=prospective()
    with (HERE/'plan.json').open('x',encoding='utf8') as stream:json.dump(plan,stream,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(dict(status='PASS_SINGLE_PAIRWISE_CHECKPOINT_PLAN_FROZEN_ONLY',plan=identity(HERE/'plan.json'),scientific_cases_run=0),indent=2))


if __name__=='__main__':prepare()
