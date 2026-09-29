"""Freeze four prospective CPU cases; no solver, H model, reference or network."""
import copy
import hashlib
import json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'owner_first_solver_screen_v1'
PARENT_SHA='d789697484158514435aeaefc76e00159c717ce299c7ebca16d209f0b1a4bc66'
CASES=tuple(dict(case_id=arm+'-'+order,arm=arm,mode='checkpoint_only',own='north',owner_interleave=order)
    for arm in ('naive','neumaier') for order in ('east_then_west','west_then_east'))
need=derive.need

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular source input')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def parent_plan():
    need(identity(PARENT/'plan.json')['sha256']==PARENT_SHA,'Pinned original policy plan')
    plan=json.loads((PARENT/'plan.json').read_bytes())
    need(plan['cases']==list(CASES) and plan['online_eta']==5e-7,'Exact original four cases and policy')
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned '+group+' '+name)
    for arm,record in plan['source_proof'].items():
        for name,pin in record.items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned arithmetic source '+arm+' '+name)
    return plan

def prepare():
    need(not(HERE/'plan.json').exists() and not(HERE/'cases').exists(),'Fresh prospective sensitivity plan')
    parent=parent_plan()
    for name,raw in derive.outputs().items():need((HERE/name).read_bytes()==raw,'Exact mechanical source '+name)
    tests=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode']==0 and tests['failure'] is None,'Passed bounded synthetic tests')
    plan=copy.deepcopy(parent)
    plan.update(schema='frame997-stop-policy-sensitivity-v1',parent_plan_sha256=PARENT_SHA,
        parent_runner_sha256=derive.RUNNER_SHA,online_eta=1e-6,parent_online_eta=5e-7,
        stop_policy_sensitivity=True,original_online_policy_qualified=False,
        policy_change='Only ONLINE_TOL changes from FP32(5e-7) to FP32(1e-6), affecting recursive checkpoint triggers and checkpoint acceptance.',
        offline_gates_changed=False,recurrence_policy='Preserved P1/P2 arithmetic and restart recurrence; separately frozen online tolerance sensitivity.',
        comparison='Report all four new outcomes; ordinary arithmetic may meet the unchanged offline gates earlier. No old trace is a counterfactual rerun.',
        local_files={name:identity(HERE/name) for name in ('derive.py','prepare.py','run_case.py','adapter.py','audit_saved.py','test_source.py','PROTOCOL.md','tests-v1/result.json')})
    with (HERE/'plan.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(plan,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
    print(json.dumps(dict(status='PASS_FOUR_STOP_POLICY_SENSITIVITY_CASES_FROZEN_ONLY',
        plan=identity(HERE/'plan.json'),source_cases_run=0,network_connections=0),indent=2))

if __name__=='__main__':prepare()
