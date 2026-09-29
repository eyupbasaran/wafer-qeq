"""Freeze one association-only derivative; no solve during preparation."""
import copy,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'constraint_residual_update_host_v1'
PARENT_PLAN_SHA='61bd4d54fa59798a0cf6510de56635e05d86192716053eaf9ce6e85fd9250c3b'
CASE='frame997-constraint-residual-update-native-sum'
BENCH=HERE.parent/'scalar_sum_40x25_v1/candidate-v1'
ORACLE_SHA='79fbc41a05d262822b69cc5fb6309cd86fd8954b265474c2b2504f6993b38bde'
LIBRARY_PINS={'pe.csl':'9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
              'layout.csl':'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}
FILES=('prepare.py','run_case.py','native_sum.py','test_control.py','PROTOCOL.md')

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def pin(path):return dict(path=str(path),**identity(path))

def original_plan():
    need(identity(PARENT/'plan.json')['sha256']==PARENT_PLAN_SHA,'Exact accepted NumPy-association control plan')
    p=json.loads((PARENT/'plan.json').read_bytes())
    for name,expected in p['local_files'].items():need(identity(PARENT/name)==expected,'Unchanged parent '+name)
    return p

def parent_module(name):
    original_plan();path=PARENT/(name+'.py')
    spec=importlib.util.spec_from_file_location('parent_'+name,path);m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m);return m

parent_derive=parent_module('derive')
parent_adapter=parent_module('adapter')

def runner_source():
    raw=(PARENT/'run_case.py').read_bytes();original_plan()
    text=raw.decode()
    replacements=[('import prepare,derive,adapter','import prepare\nfrom prepare import parent_derive as derive, parent_adapter as adapter\nimport native_sum'),
        ('core.Ops=adapter.make_ops(core.Ops,model.modeled_spmv',
         'core.Ops=adapter.make_ops(native_sum.make_ops(core.Ops),model.modeled_spmv'),
        ("'frame997-constraint-residual-update-v1'","'frame997-constraint-residual-update-native-sum-v1'"),
        ("raw=derive.source();need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==plan['derived_core'],'Exact derived core')",
         "raw=derive.source();need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==plan['derived_core'],'Exact derived core')\n    need(hashlib.sha256(prepare.runner_source()).hexdigest()==plan['derived_runner_sha256'],'Exact association-only runner')"),
    ]
    for old,new in replacements:
        need(text.count(old)==1,'Exact runner replacement '+old);text=text.replace(old,new)
    compile(text,'constraint_native_sum_runner.py','exec');return text.encode()

def prospective():
    p=copy.deepcopy(original_plan())
    for name,expected in p['local_files'].items():p['dependencies']['parent_'+name]=dict(path=str(PARENT/name),**expected)
    p['dependencies']['parent_plan']=pin(PARENT/'plan.json')
    for name,sha in LIBRARY_PINS.items():
        path=BENCH/'source/third_party/cerebras_allreduce'/name
        need(identity(path)['sha256']==sha,'Pinned SDK '+name);p['dependencies']['SDK_'+name]=pin(path)
    need(identity(BENCH/'native_reduce_model.py')['sha256']==ORACLE_SHA,'Pinned independent integer oracle')
    p['dependencies']['integer_add_oracle']=pin(BENCH/'native_reduce_model.py')
    p['dependencies']['SUM_fixture']=pin(BENCH/'inputs.npz')
    p.update(schema='frame997-constraint-residual-update-native-sum-v1',case_id=CASE,
        local_files={name:identity(HERE/name) for name in FILES},
        derived_runner_sha256=hashlib.sha256(runner_source()).hexdigest(),
        reduction_association='local (a0+a1)+a2; row own x39 then x0..38; column own y24 then y0..23; all FP32',
        model_scope='Host association-only control. Source-informed FP32 SUM; native division, square root, task behavior and timing remain unmodeled.',
        native_execution=False,association_parent_plan_sha256=PARENT_PLAN_SHA)
    p.pop('tests',None)
    return p

def prepare():
    need(not(HERE/'plan.json').exists() and not(HERE/'cases').exists(),'One fresh fixed case')
    p=prospective();t=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(t['passed'] is True and t['returncode']==0 and t['known_terminated'] is True,'Tiny/oracle tests passed')
    p['tests']=pin(HERE/'tests-v1/result.json')
    with (HERE/'plan.json').open('x') as f:json.dump(p,f,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(dict(status='PASS_ONE_NATIVE_ASSOCIATION_HOST_CONTROL_FROZEN',plan=identity(HERE/'plan.json'),solves=0)))

if __name__=='__main__':prepare()
