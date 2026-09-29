"""Narrow source-only derivation of the qualified matched-policy one-case runner."""
import hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'selective_stop_policy_v1/run_case.py'
PARENT_SHA='9b2bdbe1dcce9cc9765721cea66e419368ece3b31ac83d2f58ca512904d62454'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def replace(s,old,new,count=1):
    need(s.count(old)==count,'Exact cohort runner anchor '+old[:80]);return s.replace(old,new)


def source():
    raw=PARENT.read_bytes();need(hashlib.sha256(raw).hexdigest()==PARENT_SHA,'Pinned matched-policy runner')
    s=raw.decode()
    changes=[
        ('One frozen full-row P2 selective stopping-policy CPU case','One frozen cold full-row P2 arithmetic-cohort CPU case',1),
        ("for group in ('core_modules','inputs','dependencies'):","for group in ('core_modules','dependencies'):",1),
        ("def check_pins(plan):","def check_pins(plan,case):",1),
        ("    for name,pin in plan['local_files'].items():", "    for name,pin in plan['frames'][str(case['frame'])]['inputs'].items():\n        need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned frame input '+name)\n    for name,pin in plan['local_files'].items():",1),
        ('def load_numerics(plan):','def load_numerics(plan,case):',1),
        ("model=module(Path(plan['dependencies']['fullrow_model']['path']),'directional_preserved_model')", "key='pairwise_model' if case['checkpoint_arm']=='pairwise' else 'fullrow_model'\n    model=module(Path(plan['dependencies'][key]['path']),'directional_preserved_model')",1),
        ('Exactly one prospective stopping-policy case','All twelve prospective arithmetic cases',1),
        ("plan=json.loads(plan_path.read_bytes());check_pins(plan);case=select_case(plan,case_id)",
         "plan=json.loads(plan_path.read_bytes());case=select_case(plan,case_id);check_pins(plan,case)\n    frame=plan['frames'][str(case['frame'])];inputs=frame['inputs']\n    need(frame['frame']==case['frame'] and frame['n']==3000,'Exact frame record')",1),
        ("plan['schema']=='frame997-fullrow-P2-selective-stop-policy-v1' and plan['frame']==997", "plan['schema']=='temporal-fullrow-P2-arithmetic-online1e6-v1' and plan['frames_order']==[998,1004,1010,1016]",1),
        ("plan['n']==3000 and plan['nnz']==1259670", "plan['n']==3000 and frame['nnz']>0",1),
        ("plan['scientific_attempts_total']==1", "plan['scientific_attempts_total']==12",1),
        ("FAIL_P2_SELECTIVE_STOP_POLICY_CASE", "FAIL_P2_ARITHMETIC_COHORT_CASE",2),
        ("case=case,frame=997,", "case=case,frame=case['frame'],inputs=inputs,zero_start=True,",1),
        ('load_numerics(plan)','load_numerics(plan,case)',1),
        ("plan['inputs']",'inputs',3),
        ('h.nnz==1259670',"h.nnz==frame['nnz']",1),
        ('Exact represented frame997 CSR','Exact represented frame-specific CSR',1),
        ('check_pins(plan);guard()','check_pins(plan,case);guard()',1),
    ]
    for old,new,count in changes:s=replace(s,old,new,count)
    compile(s,str(HERE/'run_case.py'),'exec');return s.encode()


if __name__=='__main__':
    target=HERE/'run_case.py';need(not target.exists(),'Exclusive source derivation')
    with target.open('xb') as f:f.write(source())
    print('PASS_SOURCE_ONLY_RUNNER_DERIVED; scientific cases=0')
