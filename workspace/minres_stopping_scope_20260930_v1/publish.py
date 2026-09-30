import base64,hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;REPO=ROOT/'github_publication_20260929_v1/repository'
BRANCH='research/overnight-evidence-synthesis-v2';PARENT='deb0deb37cd60f0537df93b640719e7531e6f9a4';GH='C:/Program Files/GitHub CLI/gh.exe'
def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def call(label,args):
    r=subprocess.run(args,cwd=REPO,capture_output=True,stdin=subprocess.DEVNULL,timeout=90)
    for suffix,value in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('publication-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(value)
    assert r.returncode==0,label
    return r.stdout
def git(label,*args):return call(label,['git',*args]).decode().strip()
def refs(label):return {r.split()[1]:r.split()[0] for r in git(label,'ls-remote','--heads','--tags','origin').splitlines()}
assert git('head','rev-parse','HEAD')==PARENT and git('branch','branch','--show-current')==BRANCH
before=refs('before');assert before['refs/heads/'+BRANCH]==PARENT;save('PRIOR_REFS.json',before)
for name in ('publish.py',):
    with (REPO/'workspace'/HERE.name/name).open('xb') as f:f.write((HERE/name).read_bytes())
for p in (ROOT/'minres_stopping_scope_20260930_v1').rglob('*'):
    if p.is_file() and (REPO/'workspace'/HERE.name/p.relative_to(HERE)).exists():assert sha(p)==sha(REPO/'workspace'/HERE.name/p.relative_to(HERE))
git('stage','add','--','README.md','RESEARCH_FOCUS.md','PUBLICATION_STATUS.md','BRANCHES.md','workspace/'+HERE.name)
scope=git('scope','diff','--cached','--name-only').splitlines()
assert all(x in {'README.md','RESEARCH_FOCUS.md','PUBLICATION_STATUS.md','BRANCHES.md'} or x.startswith('workspace/'+HERE.name+'/') for x in scope)
git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check')
assert not git('deletes','diff','--cached','--name-only','--diff-filter=D')
git('commit','commit','--quiet','-m','Qualify MINRES host comparison with measured stopping-policy asymmetry')
commit=git('id','rev-parse','HEAD');assert git('parent','rev-parse','HEAD^')==PARENT
save('PUSH_INTENT.json',dict(branch=BRANCH,commit=commit,force=False,attempts=1))
git('push','push','--porcelain','origin','HEAD:refs/heads/'+BRANCH)
after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items() if k!='refs/heads/'+BRANCH)
remote=json.loads(call('content',[GH,'api','repos/eyupbasaran/wafer-qeq/contents/workspace/'+HERE.name+'/INTERPRETATION.md?ref='+commit]))
assert base64.b64decode(remote['content'])==(HERE/'INTERPRETATION.md').read_bytes()
assert not git('clean','status','--porcelain')
result=dict(status='VERIFIED_STOPPING_SCOPE_ADDENDUM',commit=commit,parent=PARENT,branch=BRANCH,other_refs_unchanged=len(before)-1,
    report_sha256=sha(HERE/'INTERPRETATION.md'),no_solver_rerun=True,utc=datetime.now(timezone.utc).isoformat())
save('GITHUB_RECEIPT.json',result);print(json.dumps(result,indent=2))
