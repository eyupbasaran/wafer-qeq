"""Freeze only two missing P2 arithmetic cases; reuse the preserved all-compensated outcome."""
import copy
import hashlib
import json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_host_control_v1'
PARENT_SHA='4e009d3a5d6fbd3b02db618e6da73e628f63f69a336455e0cd08625cf6a43f84'
AUDIT_SHA='b217e7a30626050b7473b2155803f3ff63113610f124c3fd1f29ecd59d1774de'
CORE_SHA='b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f'
CASES=(dict(case_id='fullrow-P2-naive-all',arm='naive_all',mode='all_products',krylov_arm='naive',checkpoint_arm='naive',accumulation_order='increasing_column',owner_merge=False),
       dict(case_id='fullrow-P2-naive-Hp-neumaier-Hq',arm='naive_hp_neumaier_hq',mode='all_products',krylov_arm='naive',checkpoint_arm='neumaier',accumulation_order='increasing_column',owner_merge=False))
FILES=('adapter.py','derive.py','prepare.py','run_case.py','audit_saved.py','test_control.py','PROTOCOL.md','tests-v1/result.json')
need=derive.need


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved source/evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def baseline_bindings():
    paths={'plan':PARENT/'plan.json','audit':PARENT/'audit-result-v1.json','audit_capture':PARENT/'audit-capture-v1/result.json',
        'case_result':PARENT/'cases/fullrow-P2-neumaier-all/result.json','case_vectors':PARENT/'cases/fullrow-P2-neumaier-all/vectors.npz',
        'case_capture':PARENT/'capture-fullrow-P2-neumaier-all-v1/result.json'}
    need(identity(paths['plan'])['sha256']==PARENT_SHA and identity(paths['audit'])['sha256']==AUDIT_SHA,'Exact previously accepted all-Neumaier baseline')
    audit=json.loads(paths['audit'].read_bytes())
    need(audit['status']=='PASS_SINGLE_P2_ALLPRODUCT_OUTCOME_AUDITED' and audit['qualified_case_count']==audit['audited_outcome_count']==1,'Existing qualified baseline, no rerun')
    for key in ('audit_capture','case_capture'):
        r=json.loads(paths[key].read_bytes());need(r['known_terminated'] is True and r['passed'] is True and r['returncode']==0 and r['failure'] is None,'Saved completed baseline process '+key)
    result=json.loads(paths['case_result'].read_bytes())
    need(result['status']=='ONLINE_CANDIDATE_RETURNED' and result['vectors']==identity(paths['case_vectors'])
        and result['counts']['completed_updates']==52 and result['counts']['H32_krylov']==52
        and result['counts']['H32_checkpoint']==5 and result['counts']['global_scalar_reductions_fp32']==559,'Saved52/57/559 baseline and exact vectors')
    return {n:dict(path=str(v),**identity(v)) for n,v in paths.items()}


def bindings():
    need(identity(PARENT/'plan.json')['sha256']==PARENT_SHA,'Pinned P2 all-compensated plan')
    plan=json.loads((PARENT/'plan.json').read_bytes())
    for group in ('core_modules','inputs','dependencies'):
        for n,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Preserved '+group+' '+n)
    need(plan['core_modules']['core.py']['sha256']==CORE_SHA,'Unchanged P2 core')
    baseline_bindings();return plan


def prepare():
    need(not(HERE/'plan.json').exists() and not(HERE/'cases').exists(),'Fresh prospective cases only')
    plan=copy.deepcopy(bindings());need((HERE/'run_case.py').read_bytes()==derive.source(),'Exact thin runner derivation')
    t=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(t['passed'] is True and t['returncode']==0 and t['known_terminated'] is True and t['failure'] is None,'Bounded local tests passed')
    plan.update(schema='frame997-fullrow-P2-arithmetic-ablation-v1',cases=list(CASES),scientific_attempts_total=2,
        parent_plan_sha256=PARENT_SHA,parent_runner_sha256=derive.PARENT_SHA,baseline_bindings=baseline_bindings(),
        local_files={n:identity(HERE/n) for n in FILES},
        recurrence_policy='Unchanged original P2 recurrence; only full-row product accumulation policy differs by purpose.',
        model_scope='Host arithmetic ablation only. Separately-rounded forward full-row products for both Hp/Hq. Native reduction/division/order are not reproduced.',
        comparison='Two missing arithmetic arms against the preserved52-update/57-H all-Neumaier P2 outcome; no baseline rerun.',
        native_source_correspondence=dict(projection_policy_only=True,candidate_arithmetic_is_counterfactual=True,native_reduction_order_reproduced=False),
        baseline_rerun=False,source_cases_run_during_preparation=0)
    with (HERE/'plan.json').open('x',encoding='utf8') as f:json.dump(plan,f,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(dict(status='PASS_TWO_P2_ARITHMETIC_CASES_FROZEN_ONLY',plan=identity(HERE/'plan.json'),source_cases_run=0),indent=2))


if __name__=='__main__':prepare()
