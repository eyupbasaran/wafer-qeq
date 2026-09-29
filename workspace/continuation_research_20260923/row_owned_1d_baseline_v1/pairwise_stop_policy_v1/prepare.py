"""Prospective one-case online-threshold control; review before plan freeze or run."""
import copy
import hashlib
import json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
PARENT=derive.PARENT
PARENT_SHA='3ffc69333db3dee51bf9b2d47ced51ab03e284ee196364b4560eb7473d4c6619'
AUDIT_SHA='45fce5b0da6e8d388e46a78924bba15e7ea78867ee4ae9ab7e8efc5bae4c3ea6'
CORE_SHA='b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f'
OLD_CASE='fullrow-P2-naive-Hp-pairwise-Hq'
CASES=(dict(case_id='fullrow-P2-naive-Hp-pairwise-Hq-online1e-6',arm='naive_hp_pairwise_hq',mode='all_products',
    krylov_arm='naive',checkpoint_arm='pairwise',accumulation_order='purpose_specific',owner_merge=False),)
FILES=('adapter.py','derive.py','prepare.py','run_case.py','audit_saved.py','test_control.py','PROTOCOL.md','tests-v1/result.json')
need=derive.need


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved source/evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):return json.loads(Path(path).read_bytes())


def baseline_bindings():
    paths={'plan':PARENT/'plan.json','audit':PARENT/'audit-result-v1.json','audit_capture':PARENT/'audit-capture-v1/result.json'}
    need(identity(paths['plan'])['sha256']==PARENT_SHA and identity(paths['audit'])['sha256']==AUDIT_SHA,'Exact audited strict pairwise outcome')
    audit=read(paths['audit']);need(audit['status']=='PASS_SINGLE_PAIRWISE_CHECKPOINT_OUTCOME_AUDITED'
        and audit['audited_outcome_count']==1 and audit['qualified_case_count']==0,'Strict capped outcome remains unqualified')
    need(len(audit['cases'])==1 and audit['cases'][0]['case_id']==OLD_CASE,'One preserved strict case')
    saved=audit['cases'][0];folder=PARENT/'cases'/OLD_CASE;capture=PARENT/('capture-'+OLD_CASE+'-v1')
    for name in ('result.json','vectors.npz','intent.json'):
        path=folder/name;need(identity(path)==saved['source_case_files'][name],'Audit binds exact strict artifact '+name)
        paths[name]=path
    outer=read(capture/'result.json')
    need(identity(capture/'result.json')==saved['watchdog_files']['result.json'] and outer==saved['watchdog'],'Audit binds original watchdog')
    need(outer['known_terminated'] is True and outer['failure'] is None and outer['returncode']==2,'Completed cap, not infrastructure failure')
    paths['case_capture']=capture/'result.json'
    result=read(folder/'result.json');need(result['status']=='ITERATION_CAP' and result['scientific_attempts']==1
        and result['vectors']==identity(folder/'vectors.npz') and result['counts']['completed_updates']==200,'Original cap is retained')
    need(saved['endpoint']['offline_joint_pass'] is True and saved['qualified'] is False,'Accurate terminal vector does not relabel cap')
    outer=read(paths['audit_capture']);need(outer['passed'] is True and outer['known_terminated'] is True
        and outer['returncode']==0 and outer['failure'] is None,'Original independent audit completed')
    return {name:dict(path=str(path),**identity(path)) for name,path in paths.items()}


def bindings():
    need(identity(PARENT/'plan.json')['sha256']==PARENT_SHA,'Exact frozen strict pairwise plan')
    plan=read(PARENT/'plan.json')
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Preserved '+group+' '+name)
    for name,pin in plan['local_files'].items():need(identity(PARENT/name)==pin,'Preserved strict producer '+name)
    need(plan['core_modules']['core.py']['sha256']==CORE_SHA and plan['online_eta']==5e-7,'Original P2 core and strict threshold')
    baseline_bindings();return plan


def prospective():
    plan=copy.deepcopy(bindings())
    for name,raw in derive.outputs().items():need((HERE/name).read_bytes()==raw,'Exact narrow derivative '+name)
    plan.update(schema='frame997-fullrow-P2-pairwise-stop-policy-v1',cases=list(CASES),scientific_attempts_total=1,
        online_eta=1e-6,parent_online_eta=5e-7,parent_plan_sha256=PARENT_SHA,parent_runner_sha256=derive.RUNNER_SHA,
        baseline_bindings=baseline_bindings(),baseline_rerun=False,local_files={name:identity(HERE/name) for name in FILES},
        recurrence_policy='Original P2 and fixed arithmetic; only ONLINE_TOL changes for checkpoint triggers and acceptance.',
        model_scope='Fresh host pairwise-checkpoint stopping-policy sensitivity; native execution and reduction order are not reproduced.',
        comparison='One new pairwise online1e-6 case versus its preserved strict capped outcome; no old-trace reinterpretation.',
        stop_policy_sensitivity=True,original_online_policy_qualified=False,old_traces_reused_as_counterfactual=False,
        source_cases_run_during_preparation=0)
    return plan


def prepare():
    need(not(HERE/'plan.json').exists() and not(HERE/'cases').exists(),'Fresh one-case plan')
    test=read(HERE/'tests-v1/result.json');need(test['passed'] is True and test['known_terminated'] is True
        and test['returncode']==0 and test['failure'] is None,'Bounded local tests pass')
    plan=prospective()
    with (HERE/'plan.json').open('x',encoding='utf8') as stream:json.dump(plan,stream,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(dict(status='PASS_ONE_PAIRWISE_STOP_POLICY_PLAN_FROZEN_ONLY',plan=identity(HERE/'plan.json'),scientific_cases_run=0),indent=2))


if __name__=='__main__':prepare()
