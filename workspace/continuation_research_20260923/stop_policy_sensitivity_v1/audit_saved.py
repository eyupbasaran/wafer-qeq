"""Saved sensitivity audit: conditional FP32 replay, independent unchanged endpoints."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import types
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'owner_first_solver_screen_v1/audit_saved.py'
PARENT_SHA='c4f23866ccdf3a02f1a1ca87f23082693d7e9b06ff73c13a76bde97d4cfa0137'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def source():
    raw=PARENT.read_bytes();need(hashlib.sha256(raw).hexdigest()==PARENT_SHA,'Pinned independent owner-first auditor')
    text=raw.decode()
    changes=[
        ("plan['schema']=='frame997-owner-first-solver-screen-v1'","plan['schema']=='frame997-stop-policy-sensitivity-v1'",1),
        ("plan['online_eta']==5e-7","plan['online_eta']==1e-6 and plan['parent_online_eta']==5e-7",1),
        ("endpoint['projected_relative_residual']<=5e-7","endpoint['projected_relative_residual']<=1e-6",1),
        ("HERE.parent/'directional_solver_screen_v1/plan.json'","HERE.parent/'owner_first_solver_screen_v1/plan.json'",1),
        ('scope=dict(a.__dict__)',"scope=dict(a.__dict__);scope['ONLINE']=np.float32(1e-6);a.ONLINE=np.float32(1e-6)",1),
        ('PASS_OWNER_FIRST_HOST_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY','PASS_SENSITIVITY_HOST_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY',1),
        ('ALL_FOUR_OWNER_FIRST_OUTCOMES_AUDITED','ALL_FOUR_SENSITIVITY_OUTCOMES_AUDITED',3),
        ('CAPPED_OFFLINE_ACCEPTABLE_BUT_STRICTER_REFERENCE_ONLINE_BUDGET_NOT_MET','CAPPED_OFFLINE_ACCEPTABLE_BUT_REFERENCE_ONLINE_BUDGET_NOT_MET',1),
    ]
    for old,new,count in changes:
        need(text.count(old)==count,'Exact independent audit adaptation '+old[:70]);text=text.replace(old,new)
    compile(text,str(PARENT)+':sensitivity','exec');return text

def load(expected):
    need(isinstance(expected,str) and re.fullmatch('[0-9a-f]{64}',expected) is not None,'Explicit prospective plan SHA')
    value=types.ModuleType('stop_policy_sensitivity_saved_auditor');value.__file__=str(HERE/'audit_saved.py')
    exec(compile(source(),str(PARENT)+':sensitivity','exec'),value.__dict__)
    value.PLAN_SHA=expected
    return value

def audit_all(expected):
    value=load(expected);result=value.audit_all()
    result.update(stop_policy_sensitivity=True,online_eta=1e-6,parent_online_eta=5e-7,
        offline_eta=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        original_online_policy_qualified=False,old_traces_reused_as_counterfactual=False,
        sensitivity_auditor=dict(bytes=Path(__file__).stat().st_size,sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
        preserved_owner_first_auditor_sha256=PARENT_SHA,
        adaptation_sha256=hashlib.sha256(source().encode()).hexdigest())
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive local audit output')
    result=audit_all(args.plan_sha256)
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result['status']=='PASS_ALL_FOUR_SENSITIVITY_OUTCOMES_AUDITED' else 2)
