"""Prospective one-case freeze only; never invokes a solver."""
import hashlib,json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_arithmetic_ablation_v1'
PLAN_SHA='482d41b6df00525e0ba12714aa7bfe0d794c9dde42d7a476cb2a28a9638cc4a5'
AUDIT_SHA='de0909246a96555a9f70dc86c3864563ab2604506cde6cae8a2668cd7d649d2b'
CASE='frame997-constraint-residual-update'
FILES=('prepare.py','derive.py','adapter.py','run_case.py','test_control.py','PROTOCOL.md')

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<128*1024**2,'Regular bounded file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def pin(path):return dict(path=str(path),**identity(path))

def prospective():
    need(identity(PARENT/'plan.json')['sha256']==PLAN_SHA,'Pinned arithmetic baseline plan')
    need(identity(PARENT/'audit-result-v1.json')['sha256']==AUDIT_SHA,'Pinned independent baseline audit')
    parent=json.loads((PARENT/'plan.json').read_bytes())
    audit=json.loads((PARENT/'audit-result-v1.json').read_bytes())
    baseline=[r for r in audit['cases'] if r['case_id']=='fullrow-P2-naive-Hp-neumaier-Hq']
    need(len(baseline)==1 and baseline[0]['qualified'] is True,'Matched accepted P2 baseline')
    for name,expected in baseline[0]['source_case_files'].items():
        need(identity(PARENT/'cases/fullrow-P2-naive-Hp-neumaier-Hq'/name)==expected,'Baseline case joins audit')
    capture=PARENT/'capture-fullrow-P2-naive-Hp-neumaier-Hq-v1/result.json'
    need(json.loads(capture.read_bytes())==baseline[0]['watchdog'],'Baseline watchdog joins audit')
    for group in ('inputs','core_modules','dependencies'):
        for name,record in parent[group].items():
            need(identity(record['path'])=={k:record[k] for k in ('bytes','sha256')},'Pinned '+group+' '+name)
    deps=dict(parent['dependencies']);deps['H_adapter']=pin(PARENT/'adapter.py')
    need(deps['H_adapter']['sha256']=='0d28e0ebe67d3e040930c597d5fd678571a5d94ea40996753d6eb08cf243dce3','Unchanged H adapter')
    return dict(schema='frame997-constraint-residual-update-v1',case_id=CASE,
        frame=997,n=3000,nnz=1259670,period=16,maxiter=200,cold_start=True,coordinate_order='frozen_seed0',
        online_tolerance=5e-7,offline_residual_tolerance=1e-6,offline_charge_tolerance=1e-6,neutrality_tolerance=2**-24,
        scientific_attempts_total=1,automatic_retry=False,outer_seconds=120,cooperative_seconds=110,
        inputs=parent['inputs'],core_modules=parent['core_modules'],dependencies=deps,
        local_files={name:identity(HERE/name) for name in FILES},
        derived_core=dict(bytes=len(derive.source()),sha256=hashlib.sha256(derive.source()).hexdigest()),
        baseline=dict(audit=pin(PARENT/'audit-result-v1.json'),plan=pin(PARENT/'plan.json'),
            case_id=baseline[0]['case_id'],counts=baseline[0]['actual_reported_counts'],rerun=False),
        model_scope='Host known-method recurrence control; full-row FP32 Hp naive/Hq Neumaier; no native reduction or timing emulation.',
        reference_read_by_solver=False,independent_saved_audit_required=True)

def prepare():
    need(not(HERE/'plan.json').exists() and not(HERE/'cases').exists(),'Fresh one-case plan')
    plan=prospective();tests=json.loads((HERE/'tests-v2/result.json').read_bytes())
    need(tests['passed'] is True and tests['returncode']==0 and tests['known_terminated'] is True,'Bounded tiny tests passed')
    plan['tests']=pin(HERE/'tests-v2/result.json')
    with (HERE/'plan.json').open('x',encoding='utf8') as f:json.dump(plan,f,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(dict(status='PASS_ONE_RESIDUAL_UPDATE_CONTROL_FROZEN',plan=identity(HERE/'plan.json'),scientific_solves=0)))

if __name__=='__main__':prepare()
