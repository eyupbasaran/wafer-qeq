"""Prepare one matched online1e-6 Neumaier-checkpoint control; no implicit run."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
PARENT=derive.PARENT
PARENT_SHA='482d41b6df00525e0ba12714aa7bfe0d794c9dde42d7a476cb2a28a9638cc4a5'
AUDIT_SHA='de0909246a96555a9f70dc86c3864563ab2604506cde6cae8a2668cd7d649d2b'
CORE_SHA='b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f'
COMMON=HERE.parent/'full_p2_stop_policy_v1/prepare.py'
COMMON_SHA='b298a763c066c4a2f1a9e6abe451fe6f04fe3323c5f6692d0b34090b10342233'
CASES=(dict(case_id='fullrow-P2-naive-Hp-neumaier-Hq-online1e-6',arm='naive_hp_neumaier_hq',mode='all_products',
    krylov_arm='naive',checkpoint_arm='neumaier',accumulation_order='increasing_column',owner_merge=False),)
FILES=('adapter.py','derive.py','prepare.py','run_case.py','audit_saved.py','test_control.py','PROTOCOL.md','tests-v1/result.json')
MATCHED=(('full_p2_stop_policy_v1','d855294622e1d7191de3934495cb311231ac8d7629399ef45273eed575563145',
          'd92f61d2052bfdb3c1dd6d3e854b259fe92e56e2e3bee2903b7a1f8bb68e44dd'),
         ('pairwise_stop_policy_v1','ce9fe30bfe55367453cd8c428a5fd632079a5ddaf44c44688eaefca5f7e8e9f2',
          '5d6dda3e1998d4aadb2cbb6f55b4175f2cf529e01164b8b0f3caf11943dcd7c3'))
need=derive.need


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):return json.loads(Path(path).read_bytes())


def common():
    need(identity(COMMON)['sha256']==COMMON_SHA,'Pinned qualified strict-output binding helper')
    spec=importlib.util.spec_from_file_location('selective_stop_bindings',COMMON)
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    need(parent.PARENT==PARENT and parent.PARENT_SHA==PARENT_SHA and parent.AUDIT_SHA==AUDIT_SHA,'Same exact strict source parent')
    return parent


def baseline_bindings():return common().baseline_bindings()


def matched_bindings():
    out={}
    for name,plan_sha,audit_sha in MATCHED:
        root=HERE.parent/name;paths={'plan':root/'plan.json','audit':root/'audit-result-v1.json','audit_capture':root/'audit-capture-v1/result.json'}
        need(identity(paths['plan'])['sha256']==plan_sha and identity(paths['audit'])['sha256']==audit_sha,'Exact matched-policy outcome '+name)
        plan=read(paths['plan']);audit=read(paths['audit'])
        need(plan['online_eta']==1e-6 and plan['offline_eta']==plan['offline_charge_max']==1e-6
            and plan['neutrality']==2**-24 and plan['cold_start'] is True,'Matched cold stopping and endpoint gates')
        need(len(audit['cases'])==1 and audit['audited_outcome_count']==1,'One audited matched-policy case')
        saved=audit['cases'][0];case=saved['case_id'];folder=root/'cases'/case
        for filename in ('result.json','vectors.npz','intent.json'):
            path=folder/filename;need(identity(path)==saved['source_case_files'][filename],'Exact matched case file '+name+'/'+filename)
            paths[filename]=path
        path=root/('capture-'+case+'-v1')/'result.json'
        need(identity(path)==saved['watchdog_files']['result.json'] and read(path)==saved['watchdog'],'Exact matched watchdog '+name)
        paths['case_capture']=path
        outer=read(paths['audit_capture']);need(outer['passed'] is True and outer['known_terminated'] is True
            and outer['returncode']==0 and outer['failure'] is None,'Completed matched independent audit')
        out[name]={key:dict(path=str(value),**identity(value)) for key,value in paths.items()}
    return out


def bindings():
    plan=common().bindings();matched_bindings();return plan


def prospective():
    plan=copy.deepcopy(bindings())
    for name,raw in derive.outputs().items():need((HERE/name).read_bytes()==raw,'Exact narrow derivative '+name)
    plan.update(schema='frame997-fullrow-P2-selective-stop-policy-v1',cases=list(CASES),scientific_attempts_total=1,
        online_eta=1e-6,parent_online_eta=5e-7,parent_plan_sha256=PARENT_SHA,parent_runner_sha256=derive.RUNNER_SHA,
        baseline_bindings=baseline_bindings(),matched_online1e6_outcomes=matched_bindings(),baseline_rerun=False,
        local_files={name:identity(HERE/name) for name in FILES},
        recurrence_policy='Original P2; same forward naive Hp and Neumaier Hq. Only ONLINE_TOL changes from the strict selective case.',
        model_scope='Host matched-policy selective-compensation control; no native arithmetic, memory, cycle or scheduling prediction.',
        comparison='One fresh Neumaier-checkpoint online1e-6 case against preserved naive and pairwise online1e-6 outcomes.',
        stop_policy_sensitivity=True,original_online_policy_qualified=False,old_traces_reused_as_counterfactual=False,
        source_cases_run_during_preparation=0)
    return plan


def prepare():
    need(not(HERE/'plan.json').exists() and not(HERE/'cases').exists(),'One fresh prospective plan')
    test=read(HERE/'tests-v1/result.json');need(test['passed'] is True and test['known_terminated'] is True
        and test['returncode']==0 and test['failure'] is None,'Bounded tiny tests passed')
    plan=prospective()
    with (HERE/'plan.json').open('x',encoding='utf8') as stream:json.dump(plan,stream,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(dict(status='PASS_ONE_SELECTIVE_STOP_POLICY_PLAN_FROZEN_ONLY',plan=identity(HERE/'plan.json'),scientific_cases_run=0),indent=2))


if __name__=='__main__':prepare()
