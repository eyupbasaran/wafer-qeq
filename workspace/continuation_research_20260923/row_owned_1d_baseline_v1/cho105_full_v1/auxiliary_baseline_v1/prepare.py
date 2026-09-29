"""Prospective one-case reliable-auxiliary plan; freezing never solves."""
import hashlib,json
from pathlib import Path
import adapter,derive
HERE=Path(__file__).resolve().parent
FIXTURE=HERE.parent/'fixture_tools/fixture-v1'
CASE='reliable_auxiliary_cold'
FILES=('prepare.py','run_case.py','adapter.py','derive.py','test_derivation.py','test_control.py','audit_saved.py','test_audit_saved.py','PLAN.md','AUDIT_PLAN.md')
need=derive.need
def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular file '+str(path));return derive.identity(path.read_bytes())
def pin(path,sha=None):
    v=identity(path);need(sha is None or v['sha256']==sha,'Pinned source '+str(path));return dict(path=str(path),**v)
def checked(row):
    path=Path(row['path']);need(identity(path)=={k:row[k] for k in ('bytes','sha256')},'Exact file '+str(path));return path
def sources():
    deps={n:pin(adapter.CORE/n,sha) for n,sha in adapter.PINS.items()}
    deps.update(fullrow_model=pin(adapter.MODEL,adapter.MODEL_SHA),source_sum=pin(adapter.SUM,adapter.SUM_SHA),
        primitive=pin(HERE.parents[2]/'parallel_checkpoint_screen_v1/compensation_local_v1/model.py','a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'),
        kernel_parent=pin(derive.PARENT,derive.PARENT_SHA))
    return deps
def prospective():
    fr=json.loads((FIXTURE/'result.json').read_bytes())
    need(fr['status']=='PASS_COMPLETE_CHO105_SOURCE_AND_REPRESENTED_REFERENCES' and not fr.get('error') and not fr.get('traceback'),'Qualified complete reference fixture')
    for name,w in fr['outputs'].items():need(identity(FIXTURE/name)==w,'Complete fixture '+name)
    manifest=json.loads((HERE/'candidate-v1/manifest.json').read_bytes())
    need(manifest['source']==identity(HERE/'candidate-v1/kernel.py') and manifest['faithful_control']==identity(HERE/'candidate-v1/faithful-control.py')
        and manifest['generator']==identity(HERE/'derive.py'),'Exact source-only candidate')
    need((HERE/'candidate-v1/kernel.py').read_bytes()==derive.source(True),'Reproducible reviewed derivative')
    a=dict(schema='complete-cho105-audit-only-references-v1',solver_may_read=False,
        fixture_result=pin(FIXTURE/'result.json'),fixture_plan=pin(FIXTURE.parent/'plan.json'),
        reference_module=json.loads((FIXTURE.parent/'plan.json').read_bytes())['reference_module'],
        references={n:pin(FIXTURE/'reference'/(n+'-reference.npz')) for n in ('represented','source')},
        source_system=pin(FIXTURE/'source/system.npz'))
    raw=json.dumps(a,indent=2,allow_nan=False).encode()
    p=dict(schema='cho105-reliable-auxiliary-one-cold-case-v1',cases=[CASE],n=105,nnz=4239,geometry=[7,5,3],
        cold_start=True,identity_order=True,maximum_updates_per_rhs=400,maximum_refinement_rounds=8,
        initial_inner_tolerance=1e-6,rho_correction_fraction=.01,online_tolerance=5e-7,
        offline_residual_tolerance=1e-6,offline_charge_tolerance=1e-6,neutrality_tolerance=2**-24,
        scientific_attempts_total=1,automatic_retry=False,cooperative_seconds=110,outer_seconds=120,
        Hp='forward naive separate-product FP32',accurate_H='full-row forward Neumaier separate-product FP32',
        SUM='local left-fold3; x6 then x0..5; y4 then y0..3',
        candidate=pin(HERE/'candidate-v1/manifest.json'),kernel=pin(HERE/'candidate-v1/kernel.py'),
        dependencies=sources(),inputs={n:pin(FIXTURE/'solver-only'/n) for n in ('h32_csr.npz','solver-inputs.npz','permutation.npz')},
        local_files={n:identity(HERE/n) for n in FILES},audit_inputs_identity=derive.identity(raw),
        reference_read_by_solver=False,native_execution=False,native_prediction=False,performance_claimed=False)
    return p,a
def freeze():
    for name in ('plan.json','audit-inputs.json','cases'):need(not(HERE/name).exists(),'Exclusive one-case plan')
    p,a=prospective()
    p['tests']={}
    for name in ('tests-v2','control-tests-v1','audit-tests-v1'):
        path=HERE/name/'result.json';r=json.loads(path.read_bytes())
        need(r['passed'] and r['known_terminated'] and r['returncode']==0 and r['failure'] is None,'Qualified tiny tests '+name);p['tests'][name]=pin(path)
    for name,v in [('audit-inputs.json',a),('plan.json',p)]:
        with(HERE/name).open('xb') as f:f.write(json.dumps(v,indent=2,allow_nan=False).encode())
    print(json.dumps(dict(status='PASS_ONE_CHO_AUXILIARY_CASE_FROZEN_ONLY',plan=identity(HERE/'plan.json'),solver_calls=0)))
if __name__=='__main__':freeze()
