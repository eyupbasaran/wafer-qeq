"""Exactly two matched CHO105 cold host controls, after qualified fixture."""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
FIXTURE=HERE.parent/'fixture_tools/fixture-v1'
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1/code')
CASES=('strict_p2','residual_update')
CORE_PINS={'core.py':'b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f',
    'blocked_model.py':'743b7ceb692ad9705dd3108a663a3f3125a1bf845e6707bade36eb6b9ce25144',
    'kahan_model.py':'a6d7c36e15cd46718dd8100aee9f692f97d032c291bc9bfe7e9859fdac90b0bc'}
DEPENDENCIES={
    'derive':(BASE/'constraint_residual_update_host_v1/derive.py','a556ce010de5b479c795ebd5d0c7c90873c1aaa45dd1978718dfddf0c302f22c'),
    'adapter':(BASE/'constraint_residual_update_host_v1/adapter.py','e0a440159affbb2d552ba1dbed1e1ea598ebb078cd40aa288afb745628ec1093'),
    'H_adapter':(BASE/'full_p2_arithmetic_ablation_v1/adapter.py','0d28e0ebe67d3e040930c597d5fd678571a5d94ea40996753d6eb08cf243dce3'),
    'fullrow_model':(BASE/'fullrow_solver_screen_v1/model.py','9d7afb5a1767edc926b191d091df96dffde499dc7475bb201db6313e55ef179b'),
    'fp32_primitives':(BASE.parent/'parallel_checkpoint_screen_v1/compensation_local_v1/model.py','a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'),
    'native_sum':(HERE.parent/'source_tools/native_sum.py','c045bd0d482ff8957d796502733ae3265bac0fdcf4bf77d616d8858d453eeae0'),
}
FILES=('prepare.py','run_case.py','test_control.py','PROTOCOL.md')


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pin(path,sha=None):
    value=identity(path);need(sha is None or value['sha256']==sha,'Exact source '+str(path))
    return dict(path=str(path),**value)


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m);return m


def source_contract():
    deps={name:pin(path,sha) for name,(path,sha) in DEPENDENCIES.items()}
    core={name:pin(CPU/name,sha) for name,sha in CORE_PINS.items()}
    derived=module(deps['derive']['path'],'cho105_known_derive').source()
    return dict(core_modules=core,dependencies=deps,
        core_identity={'strict_p2':{k:core['core.py'][k] for k in ('bytes','sha256')},
                       'residual_update':dict(bytes=len(derived),sha256=hashlib.sha256(derived).hexdigest())})


def prospective():
    result=json.loads((FIXTURE/'result.json').read_bytes())
    need(result['status']=='PASS_COMPLETE_CHO105_SOURCE_AND_REPRESENTED_REFERENCES','Qualified complete105 fixture')
    need(result['provenance']['complete_system'] is True and result['provenance']['nnz']==4239
         and result['provenance']['capacity']==196,'Full original fixture geometry')
    for rel,value in result['outputs'].items():need(identity(FIXTURE/rel)==value,'Exact prepared fixture '+rel)
    p=dict(schema='complete-cho105-two-cold-native-sum-host-controls-v1',cases=list(CASES),case_order=list(CASES),
        n=105,nnz=4239,width=7,height=5,rows_per_owner=3,identity_order=True,cold_start=True,
        online_tolerance=5e-7,offline_residual_tolerance=1e-6,offline_charge_tolerance=1e-6,neutrality_tolerance=2**-24,
        period=16,maxiter=200,outer_seconds=120,cooperative_seconds=110,scientific_attempts_total=2,
        scientific_attempts_per_case=1,automatic_retry=False,Hp='forward naive separate-product FP32',Hq='full-row Neumaier separate-product FP32',
        reduction='local (a0+a1)+a2; row own x6 then x0..5; column own y4 then y0..3',
        inputs={name:pin(FIXTURE/'solver-only'/name) for name in ('h32_csr.npz','solver-inputs.npz','permutation.npz')},
        local_files={n:identity(HERE/n) for n in FILES},
        reference_read_by_solver=False,native_execution=False,native_prediction=False,performance_claimed=False,
        model_scope='Full genuine CHO105 frame0, established constrained-CG method versus retained P2, same host FP32 products/source SUM association; no native division/sqrt/task prediction.')
    p.update(source_contract())
    audit=dict(schema='complete-cho105-audit-only-references-v1',solver_may_read=False,
        fixture_result=pin(FIXTURE/'result.json'),fixture_plan=pin(FIXTURE.parent/'plan.json'),
        reference_module=json.loads((FIXTURE.parent/'plan.json').read_bytes())['reference_module'],
        references={name:pin(FIXTURE/'reference'/(name+'-reference.npz')) for name in ('represented','source')},
        source_system=pin(FIXTURE/'source/system.npz'))
    audit_raw=json.dumps(audit,indent=2,allow_nan=False).encode()
    p['audit_inputs_identity']=dict(bytes=len(audit_raw),sha256=hashlib.sha256(audit_raw).hexdigest())
    return p,audit


def freeze():
    for name in ('plan.json','audit-inputs.json','cases'):need(not(HERE/name).exists(),'Exclusive two-case plan')
    tests=json.loads((HERE/'tests-v2/result.json').read_bytes())
    need(tests['passed'] is True and tests['returncode']==0 and tests['known_terminated'] is True,'Tiny control tests pass')
    p,a=prospective();p['tests']=pin(HERE/'tests-v2/result.json')
    for name,value in [('audit-inputs.json',a),('plan.json',p)]:
        with (HERE/name).open('xb') as f:f.write(json.dumps(value,indent=2,allow_nan=False).encode())
    print(json.dumps(dict(status='PASS_CHO105_TWO_CONTROLS_FROZEN_ONLY',plan=identity(HERE/'plan.json'),solves=0)))


if __name__=='__main__':freeze()
