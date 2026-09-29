"""Source-only ABI6 runtime derivative; actual compile/ACK still gates preparation."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PARENT=BASE/'strict_full_progress_runtime_v1'
CANDIDATE_SHA='539cd442847af7a81a439e4cc7dd1bb19d7597b45deee3c2a81310fe1a7df351'
OLD_CANDIDATE='2ede9d492115489fcdb305f2d231a308eccaf02d67f3a30dae22aa93824a7681'
AUDIT=BASE/'constraint_residual_update_native_v1/audit.py'
AUDIT_SHA='c4c375466f045e36ab7c5276cbbf3943d7742197abbe0f179a0e56f4847f116a'
# Parent preparation is already frozen into the active native operation.
PREPARATION=BASE/'strict_full_progress_runtime_control_v1/preparation.json'
PREPARATION_SHA='ce44a237d1abe4f6a92f6bff8e4a49335cdc0776de43bfacb33f2de64bf96469'
FILES=('contract.py','driver.py','check_session.py','finalize.py','prepare_fixture.py','prepare_outer.py',
    'finalize_outer.py','detached.py','lifecycle.py','collector.py','test_runtime.py','test_outer.py')
def need(ok,label):
    if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def parent_sources():
    raw=PREPARATION.read_bytes();need(identity(raw)['sha256']==PREPARATION_SHA,'Frozen qualified runtime preparation')
    meta=json.loads(raw);source={}
    for name in FILES:
        entry=meta['local_qualification'][name];need(Path(entry['path']).resolve()==(PARENT/name).resolve(),'Exact qualified source path')
        data=(PARENT/name).read_bytes();need(identity(data)==entry['identity'],'Qualified source '+name);source[name]=data
    return source
def common(text):
    return (text.replace('STRICT_FULL_PROGRESS_P2','CONSTRAINT_RESIDUAL_UPDATE_ABI6')
        .replace('strict-full-progress','constraint-residual-update').replace('strict_full_progress','constraint_residual_update')
        .replace('ABI5','ABI6').replace('pilot_abi=5','pilot_abi=6').replace("['abi_version']==5","['abi_version']==6")
        .replace("get('pilot_abi') == 5","get('pilot_abi') == 6").replace('row-owned1d-strict-full-progress-source-v1','row-owned1d-constraint-residual-update-ABI6-source-v1'))
def function(s,n):return ast.get_source_segment(s,next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name==n))
def outputs():
    originals=parent_sources();out={name:common(raw.decode()) for name,raw in originals.items()}
    # Collector and detach helper are reusable transport code, not ABI5 parsers.
    for name in ('collector.py','detached.py'):out[name]=originals[name].decode()
    audit=AUDIT.read_bytes();need(identity(audit)['sha256']==AUDIT_SHA,'Reviewed ABI6 terminal auditor')
    out['audit.py']=audit.decode()
    out['contract.py']=out['contract.py'].replace(OLD_CANDIDATE,CANDIDATE_SHA).replace('d993055dfdc26471da98c51d1a58f177917a02a5dd6ff87515f47a430aa38527',AUDIT_SHA)
    # Generic textual path mapping alone would name a nonexistent source schema.
    out['driver.py']=out['driver.py'].replace('row-owned1d-constraint-residual-update-source-v1','row-owned1d-constraint-residual-update-ABI6-source-v1')
    out['test_runtime.py']=out['test_runtime.py'].replace('constraint_residual_update_source_v1/candidate-v1','constraint_residual_update_native_v1/candidate-v1')
    test=(BASE/'constraint_residual_update_native_v1/test_audit.py').read_text()
    test=test.replace("a.HERE/'review-v1/source'","a.HERE.parent/'constraint_residual_update_native_v1/candidate-v1/source'")
    out['test_audit.py']=test
    # This fresh source derivative has one combined qualification capture.
    out['prepare_outer.py']=out['prepare_outer.py'].replace('tests-v2/result.json','tests-v1/result.json')
    # Actual numeric/coordinate primitives remain identical to reviewed ABI6 auditor.
    for name in ('load_problem','audit_terminal','status_audit'):
        need(function(out['audit.py'],name)==function(audit.decode(),name),'Unchanged ABI6 audit '+name)
    oldrun=function(originals['driver.py'].decode(),'run_session')
    newrun=function(out['driver.py'],'run_session')
    need(newrun==common(oldrun),'SDK schedule differs only ABI result metadata')
    for name,text in out.items():compile(text,name,'exec')
    return {n:v.encode() for n,v in out.items()}
def generate():
    made=outputs();need(all(not(HERE/n).exists() for n in made),'Exclusive ABI6 runtime source generation')
    candidate=BASE/'constraint_residual_update_native_v1/candidate-v1/manifest.json'
    need(identity(candidate.read_bytes())['sha256']==CANDIDATE_SHA,'Actual frozen complete ABI6 candidate')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(raw.decode().splitlines(True),made[n].decode().splitlines(True),fromfile='strict-runtime/'+n,tofile='ABI6-runtime/'+n)) for n,raw in parent_sources().items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_ABI6_RUNTIME_SOURCE_ONLY',outputs={n:identity(v) for n,v in made.items()},candidate_manifest_sha256=CANDIDATE_SHA,network_connections=0,runtime_sessions=0,operational_controls_generated=False),f,indent=2)
if __name__=='__main__':generate()
