"""Freeze one prospective P2/all-Neumaier host control without running it."""
import copy
import hashlib
import json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'fullrow_solver_screen_v1'
PARENT_SHA='4f60442319817ee1d649f3602768c994964c89fcec7ff9bb55017381a459f627'
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
CORE_SHA='b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f'
NATIVE=HERE.parent/'full_source_v1/candidate-v1'
NATIVE_SHA='e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca'
CASES=(dict(case_id='fullrow-P2-neumaier-all',arm='neumaier',mode='all_products',
    accumulation_order='increasing_column',owner_merge=False),)
FILES=('adapter.py','derive.py','prepare.py','run_case.py','audit_saved.py','test_control.py','PROTOCOL.md','tests-v2/result.json')
need=derive.need

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular source input')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def bindings():
    need(identity(PARENT/'plan.json')['sha256']==PARENT_SHA,'Pinned full-row predecessor plan')
    plan=json.loads((PARENT/'plan.json').read_bytes())
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned '+name)
    need(identity(CPU/'code/core.py')['sha256']==CORE_SHA,'Original unchanged P2 recurrence')
    need(identity(NATIVE/'manifest.json')['sha256']==NATIVE_SHA,'Frozen prospective native P2 ABI5 source')
    manifest=json.loads((NATIVE/'manifest.json').read_bytes())
    need(identity(NATIVE/'source/kernel.csl')==manifest['sources']['kernel.csl'],'Manifest-bound source policy')
    return plan

def prepare():
    need(not(HERE/'plan.json').exists() and not(HERE/'cases').exists(),'Fresh one-case preparation')
    plan=copy.deepcopy(bindings())
    need((HERE/'run_case.py').read_bytes()==derive.source(),'Exact runner derivation')
    test=json.loads((HERE/'tests-v2/result.json').read_bytes())
    need(test['passed'] is True and test['returncode']==0 and test['known_terminated'] is True and test['failure'] is None,'Passed bounded tests')
    plan['core_modules']['core.py']=dict(path=str(CPU/'code/core.py'),**identity(CPU/'code/core.py'))
    # Other original modules are byte-identical; load_numerics resolves this core's directory.
    for name in ('blocked_model.py','kahan_model.py'):
        need(identity(CPU/'code'/name)=={k:plan['core_modules'][name][k] for k in ('bytes','sha256')},'Original paired module '+name)
        plan['core_modules'][name]['path']=str(CPU/'code'/name)
    plan.update(schema='frame997-fullrow-P2-allproducts-control-v1',cases=list(CASES),scientific_attempts_total=1,
        inner_search_passes=2,inner_residual_passes=2,parent_plan_sha256=PARENT_SHA,parent_runner_sha256=derive.PARENT_SHA,
        local_files={name:identity(HERE/name) for name in FILES},
        recurrence_policy='Original P2 inner search/residual; both Hp and Hq use full-row separately-rounded Neumaier arithmetic.',
        model_scope='Host policy control only. Complete CSR rows in increasing permuted-column order, Neumaier for every H product. Host reductions/divisions are not the SDK reduction tree or device arithmetic.',
        comparison='One feasibility control for the upcoming native ABI5 policy, not a speed comparison or device convergence prediction.',
        native_source_correspondence=dict(manifest_sha256=NATIVE_SHA,policies_only=True,native_reduction_order_reproduced=False),
        source_proof={name:dict(path=str(path),**identity(path)) for name,path in {
            'manifest':NATIVE/'manifest.json','kernel':NATIVE/'source/kernel.csl'}.items()},
        all_product_grouping=dict(width=1,column_band=3000,local_reverse=False,owner_merge=False),
        baseline_rerun=False)
    plan.pop('checkpoint_grouping',None)
    with (HERE/'plan.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(plan,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
    print(json.dumps(dict(status='PASS_ONE_P2_ALLPRODUCT_HOST_CONTROL_FROZEN_ONLY',plan=identity(HERE/'plan.json'),source_cases_run=0),indent=2))

if __name__=='__main__':prepare()
