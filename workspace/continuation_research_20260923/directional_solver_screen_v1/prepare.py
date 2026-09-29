"""Freeze four local directional solver cases without running any source case."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'single_pass_inner_v1'
PARENT_PLAN_SHA='5ceda552b77c96167a8f37d5b05f037df4ae8fba90bf9b3ee8de4b1696539039'
MODEL=HERE.parent/'compensated_spmv_candidate_v1/directional_model/model.py'
MODEL_SHA='2e42b1ced630062aa4639359d530d4d4f02bc5b4625c180aaabf451925fae61a'
PRIMITIVES=HERE.parent/'parallel_checkpoint_screen_v1/compensation_local_v1/model.py'
PRIMITIVES_SHA='a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'
WATCHDOG=HERE.parents[1]/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'
WATCHDOG_SHA='ba3bacba7da9ca563376d4fa24f4d67fb0782a1f9932c20e55198ba32f2734a4'
CASES=tuple(dict(case_id=mode+'-'+own+'-'+owner,mode=mode,own=own,owner=owner)
    for mode in ('checkpoint_only','all_products')
    for own,owner in (('north','ascending'),('south','descending')))

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded input')
    return path.read_bytes()

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def source_bindings():
    raw=read(PARENT/'plan.json');need(identity(raw)['sha256']==PARENT_PLAN_SHA,'Frozen P1 parent plan')
    parent=json.loads(raw)
    need(parent['frame']==997 and parent['n']==3000 and parent['nnz']==1259670
         and parent['inner_search_passes']==parent['inner_residual_passes']==1
         and parent['initial_passes']==parent['checkpoint_charge_passes']==parent['checkpoint_gradient_passes']==2,
         'Unchanged scalar/vector projection policy')
    modules={}
    for name,pin in parent['candidate_modules'].items():
        path=PARENT/'candidate-v1/code'/name;need(identity(read(path))==pin,'Preserved parent module '+name)
        modules[name]=dict(path=str(path),**pin)
    for name,pin in parent['inputs'].items():
        need(identity(read(pin['path']))=={k:pin[k] for k in ('bytes','sha256')},'Exact parent input '+name)
    dependencies={}
    for name,path,digest in [('directional_model',MODEL,MODEL_SHA),('fp32_primitives',PRIMITIVES,PRIMITIVES_SHA),
                            ('outer_watchdog',WATCHDOG,WATCHDOG_SHA)]:
        pin=identity(read(path));need(pin['sha256']==digest,'Exact dependency '+name)
        dependencies[name]=dict(path=str(path),**pin)
    return modules,parent['inputs'],dependencies

def prepare():
    need(not (HERE/'plan.json').exists() and not (HERE/'cases').exists(),'Fresh prospective plan only')
    modules,inputs,dependencies=source_bindings()
    test=json.loads(read(HERE/'tests-v1/result.json'))
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0
         and test['failure'] is None,'Synthetic tests completed before source plan freeze')
    plan=dict(schema='frame997-directional-solver-screen-v1',frame=997,n=3000,nnz=1259670,
        cases=list(CASES),scientific_attempts_total=4,scientific_attempts_per_case=1,automatic_retry=False,
        maxiter=200,period=16,online_eta=5e-7,offline_eta=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        inner_search_passes=1,inner_residual_passes=1,initial_passes=2,
        checkpoint_charge_passes=2,checkpoint_gradient_passes=2,
        outer_seconds=120,cooperative_seconds=110,cold_start=True,coordinate_order='seed0 H[p,:][:,p] sorted CSR; chi/B/w[p]',
        geometry=dict(width=40,height=25,column_band=75,row_band=120,chunk=3),
        parent_plan_sha256=PARENT_PLAN_SHA,core_modules=modules,inputs=inputs,dependencies=dependencies,
        local_files={name:identity(read(HERE/name)) for name in ('adapter.py','prepare.py','run_case.py','test_source.py','PROTOCOL.md','tests-v1/result.json')},
        reference_read_by_candidate=False,native_execution=False,native_prediction=False,
        recurrence_policy='Exactly preserved P1-inner core; only Ops.Hproduct overridden',
        model_scope='Two fixed source-informed groupings; not task-interleaving, mixed per-PE own assignment, optimizer fusion, or native reduction emulation',
        arithmetic_assumption='Directional model requires every modeled FP32 arithmetic intermediate finite normal or zero; no fallback on violation',
        output_root='cases',independent_saved_output_audit_required=True)
    with (HERE/'plan.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(plan,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
    print(json.dumps(dict(status='PASS_LOCAL_FOUR_CASE_PLAN_ONLY',plan=identity(read(HERE/'plan.json')),
        actual_source_cases_run=0,network_connections=0),indent=2))

if __name__=='__main__':prepare()
