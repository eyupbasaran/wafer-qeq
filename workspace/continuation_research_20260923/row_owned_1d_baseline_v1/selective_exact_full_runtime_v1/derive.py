"""Source-only selective/exact ABI5 runtime adapter; no fixture, controls, or SDK."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PARENT=BASE/'full_runtime_v1'
CANDIDATE_SHA='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
KERNEL_SHA='110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626'
PINS={
 'contract.py':'25eeabacfcf29378d91540979aed0b275eb8813539124eecd4f2be25eab639f7',
 'driver.py':'18c0c95a080eb3313109f4aa647b3c2d0ad7bf42d5d1e5967ab7c1fe880d08e9',
 'check_session.py':'d482e523dc9e014c76890083bb075ad0fbee51eeef3e90448552e2689373cb8e',
 'finalize.py':'37c1b49b81a5d46fb138ea9a0d93f859a9d4eb51b42f9ab124cef940efb87b6e',
 'prepare_fixture.py':'2b9e45c67e7504e66b7b06e3e7b8fb529a97404b2ddc636998e58663f7ce920b',
 'prepare_outer.py':'34d51cbe59a29f5870fa45a95175377586927634ea36b45e387802a2463160c2',
 'finalize_outer.py':'05514a3043e73372306dcb7b48f9682472ff370e2546fab805a17401f2b2a4c4',
 'test_runtime.py':'7e497b02a856c049aa03fb3acbdab0ed2462b5b75f4721d0b1b2f787200b699a',
 'test_outer.py':'1269477dc4100d9d629bbe067b916969e930372056b0ed4bf90fe6cf009c129a',
 'PROTOCOL.md':'2c2262596df5d2980a627eb447f1e863fd5b4722703067c505e0d755aaf18073'}
AUDIT_SHA='1368c2708c3c7174c7c3cf934f04870451758a83198fd1fe94af0a942e5ef29b'
AUDIT_TEST_SHA='4daa026b180015da78b65b3c7a7add8d6770ab440732a1648f94d4810382a576'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pinned(path,pin):
    raw=Path(path).read_bytes();need(identity(raw)['sha256']==pin,'Pinned parent '+str(path));return raw.decode()


def replace(s,old,new,count=1):
    need(s.count(old)==count,'Exact source anchor '+old[:90]);return s.replace(old,new)


def function(s,name):
    return ast.get_source_segment(s,next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name))


def outputs():
    out={n:pinned(PARENT/n,pin) for n,pin in PINS.items()}
    audit=pinned(BASE/'full_audit_v1/audit.py',AUDIT_SHA)
    out['audit.py']=replace(audit,'27a2293de455b5f502927634ae516ecf531663f13f7d119caa3d2c1b717d4734',KERNEL_SHA)
    out['test_audit.py']=replace(pinned(BASE/'full_audit_v1/test_audit.py',AUDIT_TEST_SHA),
        "full_source_v1/candidate-v1/source","selective_exact_full_source_v1/candidate-v1/source")
    new_audit_sha=identity(out['audit.py'].encode())['sha256']
    out['contract.py']=replace(replace(out['contract.py'],
        'e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca',CANDIDATE_SHA),AUDIT_SHA,new_audit_sha)
    s=out['driver.py']
    s=replace(s,'PASS_COMPILED_ROW_OWNED1D_FULL_P2_SOLVER','PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER')
    s=replace(s,"row-owned1d-resident-P2-full-source-v1","row-owned1d-resident-P2-selective-exact-full-source-v1")
    s=replace(s,'c.read(candidate_path,300000)','c.read(candidate_path,512*1024)')
    out['driver.py']=s
    out['prepare_fixture.py']=replace(out['prepare_fixture.py'],"AUDITOR=HERE.parent/'full_audit_v1/audit.py'","AUDITOR=HERE/'audit.py'")
    s=out['prepare_outer.py']
    for old,new in [
        ('full_runtime_control_v1','selective_exact_full_runtime_control_v1'),
        ('full_compile_v1','selective_exact_full_compile_v1'),
        ('qeq-row-owned1d-full-p2-compile-v1-20260923','qeq-row-owned1d-selective-exact-full-compile-v1-20260923'),
        ('/home/ubuntu/qeq-row-owned1d-full-p2-20260923-compile-v1','/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-compile-v1'),
        ('qeq-row-owned1d-full-p2-runtime-v1-20260923','qeq-row-owned1d-selective-exact-full-runtime-v1-20260923'),
        ('/home/ubuntu/qeq-row-owned1d-full-p2-20260923-runtime-v1','/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1'),
        ('PASS_ROW_OWNED1D_FULL_P2_TERMINAL_READBACK_ONLY','PASS_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_TERMINAL_READBACK_ONLY'),
        ('row-owned1d-full-P2-runtime-v1','row-owned1d-selective-exact-full-P2-runtime-v1'),
        ('One cold ABI5 full P2 solve; no compiler.','One cold ABI5 selective/exact full P2 solve; no compiler.'),
        ("BASE/'full_audit_v1/tests-v2/result.json'","HERE/'audit-tests-v1/result.json'"),
        ("BASE/'full_audit_v1/audit.py'","HERE/'audit.py'"),
        ("BASE/'full_audit_v1/test_audit.py'","HERE/'test_audit.py'"),
        ('PASS_LOCAL_FULL_P2_RUNTIME_PREPARATION_ONLY','PASS_LOCAL_SELECTIVE_EXACT_FULL_P2_RUNTIME_PREPARATION_ONLY')]:
        need(old in s,'Expected outer binding '+old);s=s.replace(old,new)
    s=replace(s,"'test_runtime.py','PROTOCOL.md')","'test_runtime.py','PROTOCOL.md','derive.py','test_derivation.py','READINESS.md')")
    s=replace(s,"qp.update({'runtime-tests':HERE/'tests-v1/result.json'", "qp.update({'derivation-tests':HERE/'derivation-tests-v1/result.json','runtime-tests':HERE/'tests-v1/result.json'")
    out['prepare_outer.py']=s
    s=out['finalize_outer.py']
    for old,new in [('full-solve-final-audit-v1','selective-exact-full-solve-final-audit-v1'),
        ('PASS_NATIVE_ROW_OWNED_FULL_P2_SOLVE','PASS_NATIVE_ROW_OWNED_SELECTIVE_EXACT_FULL_P2_SOLVE'),
        ('NATIVE_FULL_P2_','NATIVE_SELECTIVE_EXACT_FULL_P2_'),('FAIL_FULL_P2_EVIDENCE_JOIN','FAIL_SELECTIVE_EXACT_FULL_P2_EVIDENCE_JOIN'),
        ('One frozen frame997 cold P2/all-compensated solve at fixed gates',
         'One frozen frame997 cold P2 solve: forward naive Hp, Neumaier Hq, exact gather, unchanged strict gates')]:
        need(old in s,'Expected finalizer binding '+old);s=s.replace(old,new)
    out['finalize_outer.py']=s
    s=out['test_runtime.py']
    s=replace(s,"sys.path.append(str(HERE.parent/'full_audit_v1'))","sys.path.append(str(HERE))")
    s=replace(s,"HERE.parent/'full_audit_v1/test_audit.py'","HERE/'test_audit.py'")
    s=replace(s,"full_source_v1/candidate-v1/manifest.json","selective_exact_full_source_v1/candidate-v1/manifest.json")
    # Fixture preparation is exercised with toy input only; no actual input fixture is created by tests.
    s=replace(s,"path=Path(t)/'fixture';meta=prepare_fixture.prepare(path)",
        "path=Path(t)/'fixture'\n            toy=dict(self.problem,source_identities={n:{} for n in ('h32','chi','permutation')},matrix_archive={})\n"
        "            with mock.patch.object(prepare_fixture,'load_auditor') as load:\n"
        "                load.return_value.load_problem.return_value=toy\n"
        "                meta=prepare_fixture.prepare(path)")
    out['test_runtime.py']=s
    out['test_outer.py']=out['test_outer.py'].replace('full_compile_v1','selective_exact_full_compile_v1').replace(
        'PASS_NATIVE_ROW_OWNED_FULL_P2_SOLVE','PASS_NATIVE_ROW_OWNED_SELECTIVE_EXACT_FULL_P2_SOLVE')
    s=out['PROTOCOL.md'].replace('e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca',CANDIDATE_SHA).replace(AUDIT_SHA,new_audit_sha)
    s+='\nThis additive version binds selective exact-gather source: forward naive Hp and Neumaier Hq. P2 projections, period16,200-update/400-H bounds, strict5e-7 online and independent1e-6 residual/charge plus2^-24 neutrality are unchanged. It is separate from the host pairwise/online1e-6 sensitivity. The one-kernel source pin changes; every terminal numerical and counter function is byte-identical to the preserved auditor.\n'
    out['PROTOCOL.md']=s
    for name in ('status_audit','audit_terminal','load_problem'):
        need(function(out['audit.py'],name)==function(audit,name),'Unchanged terminal science '+name)
    need(function(out['driver.py'],'run_session')==function(pinned(PARENT/'driver.py',PINS['driver.py']),'run_session'),'Unchanged SDK call schedule')
    for n,s in out.items():
        if n.endswith('.py'):compile(s,str(HERE/n),'exec')
    return {n:s.encode() for n,s in out.items()}


def generate():
    items=outputs();need(all(not(HERE/n).exists() for n in items),'Exclusive additive source derivative')
    candidate=BASE/'selective_exact_full_source_v1/candidate-v1/manifest.json'
    need(identity(candidate.read_bytes())['sha256']==CANDIDATE_SHA,'Actual frozen selected candidate')
    for n,raw in items.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff((PARENT/n).read_text().splitlines(True),raw.decode().splitlines(True),
        fromfile='full_runtime_v1/'+n,tofile='selective_exact_full_runtime_v1/'+n)) for n,raw in items.items() if n in PINS)
    with (HERE/'changes.diff').open('x',encoding='utf8') as f:f.write(diff)
    result=dict(status='PASS_SELECTIVE_EXACT_FULL_RUNTIME_SOURCES_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        outputs={n:identity(raw) for n,raw in items.items()},parent_sources=PINS,
        native_sessions=0,network_connections=0,operational_controls_generated=False,input_fixture_generated=False)
    with (HERE/'derivation.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':generate()
