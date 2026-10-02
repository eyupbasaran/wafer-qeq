"""Read-only current release/default-branch check; no external mutation."""
import base64
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import time
R=Path(__file__).resolve().parent;W=R.parent;GH='C:/Program Files/GitHub CLI/gh.exe'
SOURCE='platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def get(name,endpoint):
    command=[GH,'api','-X','GET',endpoint]
    with (R/(name+'.command.json')).open('x',encoding='utf-8') as f:json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'command':command,'timeout':60,'read_only':True},f,indent=2)
    with (R/(name+'.stdout')).open('xb') as out,(R/(name+'.stderr')).open('xb') as err:
        p=subprocess.run(command,stdout=out,stderr=err,timeout=60)
    assert p.returncode==0,name
    return json.loads((R/(name+'.stdout')).read_text(encoding='utf-8'))
def body(text):
    start=text.index('void ReferenceConstantPotentialCGSolver::solve(')
    end=text.index('ReferenceConstantPotential::ReferenceConstantPotential(',start)
    return text[start:end]
def main():
    begin=time.monotonic();assert dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')
    repository=get('current-repository','repos/openmm/openmm')
    release=get('current-release','repos/openmm/openmm/releases/latest')
    head=get('current-head','repos/openmm/openmm/commits/'+repository['default_branch'])
    content=get('current-reference-source','repos/openmm/openmm/contents/'+SOURCE+'?ref='+head['sha'])
    assert content['encoding']=='base64'
    raw=base64.b64decode(content['content'])
    with (R/'CURRENT_ReferenceConstantPotential.cpp').open('xb') as f:f.write(raw)
    current=raw.decode('utf-8').replace('\r\n','\n')
    pinned=(W/'openmm_reference_repair_20261002_v1/source-pristine'/SOURCE).read_text()
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'latest_release':{k:release.get(k) for k in ['tag_name','published_at','html_url','target_commitish']},
        'default_branch':repository['default_branch'],'head_sha':head['sha'],'head_commit_date':head['commit']['committer']['date'],
        'source_url':content['html_url'],'whole_source_sha256':hashlib.sha256(raw).hexdigest(),
        'pinned_solver_body_sha256':hashlib.sha256(body(pinned).encode()).hexdigest(),
        'current_solver_body_sha256':hashlib.sha256(body(current).encode()).hexdigest(),
        'solver_body_identical_to_tested_pin':body(current)==body(pinned),'runtime_current_head_executed':False,
        'receipt_sha256':{name:sha(R/(name+'.stdout')) for name in ['current-repository','current-release','current-head','current-reference-source']},
        'seconds':time.monotonic()-begin,'limits':'Source freshness comparison, not a runtime test of current head or an exhaustive novelty search. No upstream message, issue, PR or other write.'}
    with (R/'CURRENT_SOURCE_CHECK.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)
if __name__=='__main__':main()
