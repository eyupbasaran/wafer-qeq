"""Additive source-only progress/runtime binding; never prepares or launches a run."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PARENT=BASE/'selective_exact_full_runtime_v1'
CANDIDATE_SHA='2ede9d492115489fcdb305f2d231a308eccaf02d67f3a30dae22aa93824a7681'
KERNEL_SHA='e9cf7f2e6b7104b3036c8a712f63cd06435ab08c698c9cc9f41b4d97756ae63f'
OLD_CANDIDATE='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
PINS={
 'audit.py':'c4d2fd7f102180f9a74b60f97835cec0647f8fdc3b302e395e548ac58add1ac2',
 'check_session.py':'d482e523dc9e014c76890083bb075ad0fbee51eeef3e90448552e2689373cb8e',
 'contract.py':'78c267e838fce2e59b1078f4caadd6c8c70100576eb9a374428484c0a6f3704a',
 'driver.py':'ff3b3dd3c65ec4f9efbe79060120faa39ea73c4df5fc4c1139ac624cc5635afd',
 'finalize_outer.py':'e314776c227bf088f543753e0c329469b2c73dfb0b735b85b44bf552dd5a7a28',
 'finalize.py':'37c1b49b81a5d46fb138ea9a0d93f859a9d4eb51b42f9ab124cef940efb87b6e',
 'prepare_fixture.py':'61724e192fac30945e7655a3a08c20f7a2ad0a3242102ed376b9425ca92923f5',
 'prepare_outer.py':'8644bfb144218cd88804e328770799a4ceddb530e69039cf3033fb59f625efec',
 'test_audit.py':'0c31c205c43243350d86b1a209685cd24b732271a54aed4a732258364b65c192',
 'test_runtime.py':'2be009b7d532a1f694867bfc7f1d34a2cc497d8bd9a6e629c870ab9a959d5022'}
def need(v,label):
    if not v:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def pinned(n):
    raw=(PARENT/n).read_bytes();need(identity(raw)['sha256']==PINS[n],'Pinned parent '+n);return raw.decode()
def replace(s,a,b,count=1):need(s.count(a)==count,'Exact source anchor '+a[:80]);return s.replace(a,b)
def function(s,name):return ast.get_source_segment(s,next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name))
def outputs():
    out={n:pinned(n) for n in PINS}
    out['audit.py']=replace(out['audit.py'],'110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626',KERNEL_SHA)
    out['contract.py']=replace(replace(out['contract.py'],OLD_CANDIDATE,CANDIDATE_SHA),PINS['audit.py'],identity(out['audit.py'].encode())['sha256'])
    out['driver.py']=replace(out['driver.py'],'PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER','PASS_COMPILED_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_SOLVER')
    out['driver.py']=replace(out['driver.py'],'row-owned1d-resident-P2-selective-exact-full-source-v1','row-owned1d-strict-full-progress-source-v1')
    for name in ('test_audit.py','test_runtime.py'):
        out[name]=out[name].replace('selective_exact_full_source_v1/candidate-v1','strict_full_progress_source_v1/candidate-v1')
    s=out['prepare_outer.py']
    for a,b in [('selective_exact_full_runtime_control_v1','strict_full_progress_runtime_control_v1'),
        ('selective_exact_full_compile_v1','strict_full_progress_compile_v1'),
        ('qeq-row-owned1d-selective-exact-full','qeq-row-owned1d-strict-full-progress'),
        ('PASS_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_TERMINAL_READBACK_ONLY','PASS_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_TERMINAL_READBACK_ONLY'),
        ('row-owned1d-selective-exact-full-P2-runtime-v1','row-owned1d-strict-full-progress-P2-runtime-v1'),
        ('PASS_LOCAL_SELECTIVE_EXACT_FULL_P2_RUNTIME_PREPARATION_ONLY','PASS_LOCAL_STRICT_FULL_PROGRESS_P2_RUNTIME_PREPARATION_ONLY')]:
        need(a in s,'Outer binding '+a);s=s.replace(a,b)
    s=replace(s,'import driver','import driver\nimport detached')
    s=replace(s,"need(type(seconds) is int and 60<=seconds<=86400,'Explicit integer runtime wall bound, 60..86400 seconds')", "need(type(seconds) is int and seconds==6600,'Frozen SDK runtime bound: 6600 seconds')")
    s=replace(s,"return {n:text.encode() for n,text in out.items()}","return detached.adapt_sources({n:text.encode() for n,text in out.items()})")
    s=replace(s,"'derive.py','test_derivation.py','READINESS.md')","'derive.py','test_derivation.py','READINESS.md','detached.py','lifecycle.py','collector.py')")
    s=replace(s,"qp.update({'derivation-tests':HERE/'derivation-tests-v1/result.json','runtime-tests':HERE/'tests-v1/result.json','outer-tests':HERE/'outer-tests-v1/result.json',", "qp.update({'derivation-tests':HERE/'tests-v2/result.json','runtime-tests':HERE/'tests-v2/result.json','outer-tests':HERE/'tests-v2/result.json',")
    s=replace(s,"'terminal-tests':HERE/'audit-tests-v1/result.json'","'terminal-tests':HERE/'tests-v2/result.json'")
    s=replace(s,'qualified={}',"qp.update(detached.qualification_paths())\n    qualified={}")
    s=replace(s,"(TEMPLATES/n).read_text().splitlines(True)","((TEMPLATES/n).read_text() if (TEMPLATES/n).is_file() else '').splitlines(True)")
    out['prepare_outer.py']=s
    s=out['finalize_outer.py']
    for a,b in [('selective-exact-full-solve-final-audit-v1','strict-full-progress-final-audit-v1'),
        ('SELECTIVE_EXACT_FULL_P2','STRICT_FULL_PROGRESS_P2')]:s=s.replace(a,b)
    s=replace(s,"performance_claimed=False,all_results_acknowledged=False,", "performance_claimed=False,all_results_acknowledged=False,progress_instrumented=True,timing_benchmark_qualified=False,")
    s=replace(s,"receipt=retrieval['receipt_sha256']", "receipt=retrieval['receipt_sha256']\n        p.need(retrieval['detached_launch_receipt_join_verified'] is True,'Authenticated detached launch-to-receipt join')")
    out['finalize_outer.py']=s
    for name in ('status_audit','audit_terminal','load_problem'):
        need(function(out['audit.py'],name)==function(pinned('audit.py'),name),'Unchanged terminal science '+name)
    need(function(out['driver.py'],'run_session')==function(pinned('driver.py'),'run_session'),'Unchanged SDK schedule')
    for n,s in out.items():compile(s,n,'exec')
    return {n:s.encode() for n,s in out.items()}
def generate():
    items=outputs();need(all(not(HERE/n).exists() for n in items),'Exclusive additive source generation')
    need(identity((BASE/'strict_full_progress_source_v1/candidate-v1/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Frozen candidate')
    for n,raw in items.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(pinned(n).splitlines(True),raw.decode().splitlines(True),fromfile='selective-runtime/'+n,tofile='strict-progress-runtime/'+n)) for n,raw in items.items())
    with (HERE/'changes.diff').open('x',encoding='utf8') as f:f.write(diff)
    value=dict(status='PASS_STRICT_PROGRESS_RUNTIME_SOURCE_ONLY',outputs={n:identity(raw) for n,raw in items.items()},candidate_manifest_sha256=CANDIDATE_SHA,operational_controls_generated=False,runtime_sessions=0,network_connections=0)
    with (HERE/'derivation.json').open('x') as f:json.dump(value,f,indent=2)
    print(json.dumps(value,indent=2))
if __name__=='__main__':generate()
