"""Freeze three unchanged centering-policy cases before any trajectory."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;CHO=HERE.parent
OLD=CHO/'additional_frames_v1';CENTER=CHO/'centering_screen_v1';AUX=CHO/'auxiliary_baseline_v1'
FRAMES=(1,7,15)
CASES=tuple(dict(case_id=f'frame-{f}-centered',frame=f,policy='centered_reliable_auxiliary') for f in FRAMES)
FILES=('prepare.py','run_case.py','audit_saved.py','test_control.py','PROTOCOL.md')
PINS={'centering_screen':(CENTER/'screen.py','3e1fa54a836c06edbcf9b1a7f8ecbdfb3e7967d052943bae08e6459aedbfde4a'),
 'centering_saved_auditor':(CENTER/'auditv2/audit_saved.py','8b143d795c02dcfe446359f6e9ec03d67fe87a34f5d02436f6a9c87431a31a38'),
 'additional_saved_auditor':(OLD/'audit_saved.py','0a90f752f59673c8d9f91827f8fc2117148366a596b23e58e0548c1f35ac04bb')}
OLD_PLAN_SHA='9f1d80ad58cace9a1cbfe4d104ca58938178d716c56b8bf7763f55c8f3ae81a0'
OLD_AUDIT_SHA='cfa944cc4f09d9bbc3db0ff830af91334ffff2b19f6f70e3cef64a646f7137ac'
OLD_AUDIT_INPUTS_SHA='3e2a8abee0fdb53369540f604fdc93b720feeb704f17aa38607b02607afd7402'
def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(path):
    p=Path(path);need(p.is_file() and not p.is_symlink(),'Regular file '+str(p));b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def pin(path,sha=None):
    v=identity(path);need(sha is None or v['sha256']==sha,'Pinned '+str(path));return dict(path=str(Path(path).resolve()),**v)
def checked(row):
    p=Path(row['path']);need(identity(p)=={k:row[k] for k in ('bytes','sha256')},'Bound '+str(p));return p
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def jsonbytes(v):return json.dumps(v,indent=2,allow_nan=False).encode()
def centered_kernel():
    path,sha=PINS['centering_screen'];pin(path,sha);m=load(path,'fixed_centering_kernel_derivation');return m.kernel()
def prospective():
    pin(OLD/'plan.json',OLD_PLAN_SHA);op=json.loads((OLD/'plan.json').read_bytes())
    for n,w in op['local_files'].items():need(identity(OLD/n)==w,'Frozen original source '+n)
    for row in op['dependencies'].values():checked(row)
    deps={n:pin(p,s) for n,(p,s) in PINS.items()}
    deps.update({n:op['dependencies'][n] for n in ('auxiliary_adapter','auxiliary_deriver','auxiliary_kernel','auxiliary_auditor')})
    # Bind the baseline's arithmetic dependencies without opening reference data.
    base=json.loads((AUX/'plan.json').read_bytes())
    for n,row in base['dependencies'].items():checked(row);deps['arithmetic-'+n]=row
    for f in FRAMES:
        for row in op['frames'][str(f)]['inputs'].values():checked(row)
    refs=dict(schema='centered-development-cohort-audit-v1',solver_may_read=False,
        original_plan=pin(OLD/'plan.json',OLD_PLAN_SHA),original_audit_inputs=pin(OLD/'audit-inputs.json',OLD_AUDIT_INPUTS_SHA),
        original_audit=pin(OLD/'audit-result-v1.json',OLD_AUDIT_SHA),
        centering_frame0_audit=pin(CENTER/'auditv2/result-v1.json','a3d533dbadfce32c48925eaed8d088f9cc642301e26273825ea425fc294d9e7a'))
    kernel=centered_kernel()
    plan=dict(schema='centered-development-three-cold-cases-v1',cases=list(CASES),frames={str(f):op['frames'][str(f)] for f in FRAMES},
        local_files={n:identity(HERE/n) for n in FILES},dependencies=deps,
        centered_kernel=dict(bytes=len(kernel),sha256=hashlib.sha256(kernel).hexdigest()),
        policy=dict(cold_start=True,online_tolerance=5e-7,offline_residual_tolerance=1e-6,offline_charge_tolerance=1e-6,
            neutrality_tolerance=2**-24,max_updates_per_rhs=400,max_refinement_rounds=8,source_tolerance=1e-6,rho_fraction=.01,
            centering='one FP32 source-order SUM(chi)/105; b_s=-(chi-center); original chi for charge checks',
            ordinary_H='forward naive separately rounded products',fresh_H='forward Neumaier',SUM='7x5 source-order with local left-fold3'),
        scientific_attempts_per_case=1,scientific_attempts_total=3,outer_seconds=120,cooperative_seconds=110,automatic_retry=False,
        references_read_by_solver=False,native_execution=False,held_out=False,performance_claimed=False,
        audit_inputs_identity=dict(bytes=len(jsonbytes(refs)),sha256=hashlib.sha256(jsonbytes(refs)).hexdigest()))
    return plan,refs
def verify(sha):
    need(identity(HERE/'plan.json')['sha256']==sha,'Explicit prospective plan')
    p=json.loads((HERE/'plan.json').read_bytes());need(p['cases']==list(CASES),'All three fixed cases')
    for n,w in p['local_files'].items():need(identity(HERE/n)==w,'Frozen local source '+n)
    for row in p['dependencies'].values():checked(row)
    for f in p['frames'].values():
        for row in f['inputs'].values():checked(row)
    raw=centered_kernel();need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==p['centered_kernel'],'Exact unchanged centered kernel')
    need(p['outer_seconds']==120 and p['cooperative_seconds']==110 and p['automatic_retry'] is False,'Fixed one-case bounds')
    return p
def freeze():
    need(not any((HERE/n).exists() for n in ('plan.json','audit-inputs.json','cases')),'Exclusive prospective cohort')
    p,a=prospective();t=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'Bounded tests passed')
    p['source_tests']=pin(HERE/'tests-v1/result.json')
    for n,v in [('audit-inputs.json',a),('plan.json',p)]:
        with (HERE/n).open('xb') as f:f.write(jsonbytes(v))
    print(json.dumps(dict(status='PASS_THREE_CASE_PLAN_FROZEN',plan=identity(HERE/'plan.json'),audit=identity(HERE/'audit-inputs.json'),scientific_cases_run=0)))
if __name__=='__main__':freeze()
