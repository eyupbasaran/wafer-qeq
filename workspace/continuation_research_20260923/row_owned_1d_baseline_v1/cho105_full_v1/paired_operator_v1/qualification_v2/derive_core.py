"""Additive host-oracle correction; exact native candidate and fixture are retained."""
import difflib,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'qualification'
KERNEL=HERE.parent/'candidate-v1/source/kernel.csl'
FREEZE_SHA='d6f33da4ff6b9785ec07920125882c0702a169b75aa01a9487204de5d33f5617'
KERNEL_SHA='9322cec72039ba58908b7525a53fb1011bf754785dfcb44dde3e7fbd44d49a6c'
FIXTURE_SHA='e469dd3f9c816c7fbe80e3175a82b755113b7d8670b534024f895f28aac1ecbe'
FILES=('contract.py','driver.py','audit.py','check_session.py','fixture.py','test_component.py','PLAN.md')
def need(ok,label):
    if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def pinned(path,sha):
    raw=Path(path).read_bytes();need(identity(raw)['sha256']==sha,'Exact retained source '+str(path));return raw
def idle_from_source(text):
    matches=re.findall(r'^const IDLE: u32 = ([0-9]+);$',text,re.M);need(len(matches)==1,'Unique literal native IDLE')
    need(text.count('status[1] = 1; phase = IDLE; status[3] = phase; active = false;')==1,'Native DONE writes IDLE before unblock')
    return int(matches[0])
def outputs():
    old=json.loads(pinned(PARENT/'CORE_SOURCE_FREEZE.json',FREEZE_SHA));kernel=pinned(KERNEL,KERNEL_SHA).decode();idle=idle_from_source(kernel);need(idle==5,'Reviewed native terminal phase')
    made={}
    for name in FILES:
        data=(PARENT/name).read_bytes();need(identity(data)==old['files'][name],'Preserved core '+name);made[name]=data
    s=made['contract.py'].decode();a='POISON=np.uint32(0xdeadbeef)';need(s.count(a)==1,'Exact constant insertion')
    s=s.replace(a,a+'\n# Pinned native IDLE literal; DONE publishes this phase before command unblock.\nH_TERMINAL_PHASE=5',1)
    a='expected[:]=[1,1,0,0,i+1,mode,1,1,1,3*width,0,1,0,0,3*width,7,mask,width]';need(s.count(a)==1,'Exact bad H phase oracle')
    s=s.replace(a,a.replace('[1,1,0,0,','[1,1,0,H_TERMINAL_PHASE,'),1);made['contract.py']=s.encode()
    s=made['test_component.py'].decode();a="cap[h+'_status'][:]=[1,1,0,0,i+1,i//4,1,1,1,3*width,0,1,0,0,3*width,7,mask,width]";need(s.count(a)==1,'Exact old synthetic phase')
    s=s.replace(a,a.replace('[1,1,0,0,','[1,1,0,c.H_TERMINAL_PHASE,'),1);made['test_component.py']=s.encode()
    for name,data in made.items():
        if name.endswith('.py'):compile(data,name,'exec')
    return made,old,idle
def generate():
    made,old,idle=outputs();names=(*made,'CORE_SOURCE_FREEZE.json','core-changes.diff')
    need(not any((HERE/n).exists() for n in names),'Exclusive additive core outputs')
    fixture=pinned(PARENT/'fixture-v1/manifest.json',FIXTURE_SHA);fm=json.loads(fixture)
    need(identity((PARENT/'fixture-v1/driver-inputs.npz').read_bytes())==fm['archive'],'Preserved input-only archive')
    diff=[]
    for name,data in made.items():
        with (HERE/name).open('xb') as f:f.write(data)
        diff.extend(difflib.unified_diff((PARENT/name).read_text().splitlines(True),data.decode().splitlines(True),fromfile='qualification/'+name,tofile='qualification_v2/'+name))
    with (HERE/'core-changes.diff').open('x',encoding='utf-8') as f:f.write(''.join(diff))
    record=dict(status='PASS_SOURCE_ONLY_NATIVE_IDLE_CORRECTION',candidate_manifest_sha256=old['candidate_manifest_sha256'],
      native_kernel=dict(path=str(KERNEL),sha256=KERNEL_SHA),native_idle=idle,parent_freeze_sha256=FREEZE_SHA,
      files={n:identity(v) for n,v in made.items()},changed_files=['contract.py','test_component.py'],
      reused_fixture=dict(path=str(PARENT/'fixture-v1'),manifest_sha256=FIXTURE_SHA,archive=fm['archive']),
      fixture_recomputed=False,native_sources_changed=False,actual_H_products_evaluated=0,remote_operations=0,native_execution_proven=False)
    with (HERE/'CORE_SOURCE_FREEZE.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2));return record
if __name__=='__main__':generate()
