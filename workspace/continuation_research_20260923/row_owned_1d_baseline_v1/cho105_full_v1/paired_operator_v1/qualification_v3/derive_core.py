"""Input-only rebind to the identifier-corrected source; no product evaluation."""
import difflib,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'qualification_v2'
FIXTURE=HERE.parent/'qualification/fixture-v1'
CANDIDATE=HERE.parent/'candidate-v2'
PARENT_SHA='879ee70bb50ea1bda2a1ea254595ab749f9b4ceb3c0a1956e89751afe35559d6'
OLD_CANDIDATE_SHA='cb0517298b9806fd74fda8a41fd2e1a902fee86f496f02f786981d299f98386c'
CANDIDATE_SHA='9b0fb1812b3e11478edfd2344c4ffd295f9d6947c60f24584c75fdaad2c9ba02'
KERNEL_SHA='d3abc16a7b0c6450e9edd5f34c0bf0cfc97f6f252e0fb9286dc5773294bd539e'
FIXTURE_SHA='e469dd3f9c816c7fbe80e3175a82b755113b7d8670b534024f895f28aac1ecbe'
FILES=('contract.py','driver.py','audit.py','check_session.py','fixture.py','test_component.py','PLAN.md')
def need(ok,label):
    if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def pin(path,sha):
    raw=Path(path).read_bytes();need(identity(raw)['sha256']==sha,'Pinned '+str(path));return raw
def outputs():
    old=json.loads(pin(PARENT/'CORE_SOURCE_FREEZE.json',PARENT_SHA))
    cm=json.loads(pin(CANDIDATE/'manifest.json',CANDIDATE_SHA));kernel=pin(CANDIDATE/'source/kernel.csl',KERNEL_SHA)
    before=pin(HERE.parent/'candidate-v1/source/kernel.csl',old['native_kernel']['sha256'])
    need(len(re.findall(rb'\bpacked\b',before))==2,'Two reserved argument tokens')
    need(re.sub(rb'\bpacked\b',b'packed_index',before)==kernel,'Only identifier correction')
    need(b'const IDLE: u32 = 5;' in kernel and b'status[1] = 1; phase = IDLE; status[3] = phase; active = false;' in kernel,'Native terminal IDLE still five')
    prior=json.loads(pin(HERE.parent/'candidate-v1/manifest.json',OLD_CANDIDATE_SHA))
    for key in ('geometry','params','carried_parent_files','abi'):
        need(cm[key]==prior[key],'Unchanged native evidence '+key)
    made={}
    for n in FILES:
        raw=(PARENT/n).read_bytes();need(identity(raw)==old['files'][n],'Frozen parent '+n);made[n]=raw
    need(made['contract.py'].count(OLD_CANDIDATE_SHA.encode())==1,'Unique candidate pin')
    made['contract.py']=made['contract.py'].replace(OLD_CANDIDATE_SHA.encode(),CANDIDATE_SHA.encode())
    a=b"CANDIDATE=HERE.parent/'candidate-v1'";need(made['fixture.py'].count(a)==1,'Unique fixture candidate path')
    made['fixture.py']=made['fixture.py'].replace(a,a.replace(b'candidate-v1',b'candidate-v2'))
    fm=json.loads(pin(FIXTURE/'manifest.json',FIXTURE_SHA));archive=(FIXTURE/'driver-inputs.npz').read_bytes()
    need(identity(archive)==fm['archive'] and fm['candidate_manifest_sha256']==OLD_CANDIDATE_SHA,'Preserved input archive')
    fm['candidate_manifest_sha256']=CANDIDATE_SHA
    fm['parent_manifest_sha256']=FIXTURE_SHA;fm['input_arrays_recomputed']=False
    for n,data in made.items():
        if n.endswith('.py'):compile(data,n,'exec')
    return made,fm,archive
def generate():
    made,fm,archive=outputs()
    names=(*FILES,'CORE_SOURCE_FREEZE.json','core-changes.diff','fixture-v1')
    need(not any((HERE/n).exists() for n in names),'Exclusive additive outputs')
    diff=[]
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
        diff.extend(difflib.unified_diff((PARENT/n).read_text().splitlines(True),raw.decode().splitlines(True),fromfile='qualification_v2/'+n,tofile='qualification_v3/'+n))
    with (HERE/'core-changes.diff').open('x',encoding='utf-8') as f:f.write(''.join(diff))
    out=HERE/'fixture-v1';out.mkdir()
    with (out/'driver-inputs.npz').open('xb') as f:f.write(archive)
    raw=(json.dumps(fm,indent=2,sort_keys=True)+'\n').encode()
    with (out/'manifest.json').open('xb') as f:f.write(raw)
    result=dict(status='PASS_INPUT_ONLY_IDENTIFIER_REBIND',candidate_manifest_sha256=CANDIDATE_SHA,
      native_kernel=dict(path=str(CANDIDATE/'source/kernel.csl'),sha256=KERNEL_SHA),native_idle=5,
      parent_freeze_sha256=PARENT_SHA,files={n:identity(v) for n,v in made.items()},
      changed_files=['contract.py','fixture.py'],fixture=dict(path=str(out),manifest=identity(raw),archive=identity(archive)),
      fixture_array_bytes_unchanged=True,actual_H_products_evaluated=0,remote_operations=0,native_execution_proven=False)
    with (HERE/'CORE_SOURCE_FREEZE.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2));return result
if __name__=='__main__':generate()
