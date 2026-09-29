"""Explicit prospective plan freezer; parent review required before invocation."""
import copy
import hashlib
import json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
PARENT=derive.PARENT
PARENT_SHA='482d41b6df00525e0ba12714aa7bfe0d794c9dde42d7a476cb2a28a9638cc4a5'
AUDIT_SHA='de0909246a96555a9f70dc86c3864563ab2604506cde6cae8a2668cd7d649d2b'
CORE_SHA='b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f'
CASES=(dict(case_id='fullrow-P2-naive-all-online1e-6',arm='naive_all',mode='all_products',
    krylov_arm='naive',checkpoint_arm='naive',accumulation_order='increasing_column',owner_merge=False),)
FILES=('adapter.py','derive.py','prepare.py','run_case.py','audit_saved.py','test_control.py','PROTOCOL.md','tests-v1/result.json')
need=derive.need

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved source/evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):return json.loads(Path(path).read_bytes())

def baseline_bindings():
    paths={'plan':PARENT/'plan.json','audit':PARENT/'audit-result-v1.json','audit_capture':PARENT/'audit-capture-v1/result.json'}
    need(identity(paths['plan'])['sha256']==PARENT_SHA and identity(paths['audit'])['sha256']==AUDIT_SHA,'Exact both prior outcomes')
    audit=read(paths['audit'])
    need(audit['status']=='PASS_BOTH_P2_ARITHMETIC_OUTCOMES_AUDITED' and audit['audited_outcome_count']==2
        and audit['qualified_case_count']==1,'Both complete old outcomes, including cap')
    need([r['case_id'] for r in audit['cases']]==['fullrow-P2-naive-all','fullrow-P2-naive-Hp-neumaier-Hq'],'Exact prior pair')
    for case,status in [('fullrow-P2-naive-all','ITERATION_CAP'),('fullrow-P2-naive-Hp-neumaier-Hq','ONLINE_CANDIDATE_RETURNED')]:
        folder=PARENT/'cases'/case;capture=PARENT/('capture-'+case+'-v1')
        for key,path in [('result',folder/'result.json'),('vectors',folder/'vectors.npz'),('intent',folder/'intent.json'),('capture',capture/'result.json')]:
            paths[case+'/'+key]=path
        r=read(folder/'result.json');outer=read(capture/'result.json')
        need(r['status']==status and r['scientific_attempts']==1 and r['vectors']==identity(folder/'vectors.npz'),'Retained case/vector '+case)
        need(outer['known_terminated'] is True and outer['failure'] is None and type(outer['returncode']) is int
            and outer['returncode']==(2 if status=='ITERATION_CAP' else 0),'Complete retained process '+case)
        saved=next(x for x in audit['cases'] if x['case_id']==case)
        need(saved['source_case_files']['result.json']==identity(folder/'result.json')
            and saved['source_case_files']['vectors.npz']==identity(folder/'vectors.npz')
            and saved['watchdog']==outer,'Audit joins exact saved outputs '+case)
    outer=read(paths['audit_capture']);need(outer['passed'] is True and outer['known_terminated'] is True
        and outer['returncode']==0 and outer['failure'] is None,'Completed original independent audit')
    return {n:dict(path=str(p),**identity(p)) for n,p in paths.items()}

def bindings():
    need(identity(PARENT/'plan.json')['sha256']==PARENT_SHA,'Exact preserved arithmetic plan')
    plan=read(PARENT/'plan.json')
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Exact parent '+group+' '+name)
    for name,pin in plan['local_files'].items():need(identity(PARENT/name)==pin,'Exact preserved producer '+name)
    need(plan['core_modules']['core.py']['sha256']==CORE_SHA and plan['online_eta']==5e-7,'Original strict P2 core')
    baseline_bindings();return plan

def prepare():
    need(not(HERE/'plan.json').exists() and not(HERE/'cases').exists(),'One fresh prospective plan')
    plan=copy.deepcopy(bindings())
    for name,raw in derive.outputs().items():need((HERE/name).read_bytes()==raw,'Exact local derivative '+name)
    test=read(HERE/'tests-v1/result.json')
    need(type(test['returncode']) is int and test['returncode']==0 and test['known_terminated'] is True
        and test['passed'] is True and test['failure'] is None,'Passed bounded tests')
    plan.update(schema='frame997-fullrow-P2-stop-policy-v1',cases=list(CASES),scientific_attempts_total=1,
        online_eta=1e-6,parent_online_eta=5e-7,parent_plan_sha256=PARENT_SHA,parent_runner_sha256=derive.RUNNER_SHA,
        baseline_bindings=baseline_bindings(),baseline_rerun=False,local_files={n:identity(HERE/n) for n in FILES},
        recurrence_policy='Original P2 recurrence; only ONLINE_TOL changes, affecting checkpoint trigger and acceptance.',
        model_scope='Host full-row naive Hp/Hq stopping-policy sensitivity; native arithmetic and reductions are not reproduced.',
        comparison='One new naive-all online1e-6 case against preserved strict naive-all and mixed outcomes; no rerun.',
        native_source_correspondence=dict(projection_policy_only=True,candidate_arithmetic_is_counterfactual=True,native_reduction_order_reproduced=False),
        stop_policy_sensitivity=True,original_online_policy_qualified=False,old_traces_reused_as_counterfactual=False,
        source_cases_run_during_preparation=0)
    with (HERE/'plan.json').open('x',encoding='utf8') as f:json.dump(plan,f,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(dict(status='PASS_ONE_P2_STOP_POLICY_CASE_FROZEN_ONLY',plan=identity(HERE/'plan.json'),source_cases_run=0),indent=2))

if __name__=='__main__':prepare()
