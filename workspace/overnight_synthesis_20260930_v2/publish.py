"""One additive documentation commit/push; no science or Release mutation."""
import base64,hashlib,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;REPO=ROOT/'github_publication_20260929_v1/repository'
BRANCH='research/overnight-evidence-synthesis-v2';PARENT='4286d86a32707f80cbea4164468d57cb226d9712'
GH='C:/Program Files/GitHub CLI/gh.exe'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
def call(label,args):
    r=subprocess.run(args,cwd=REPO,capture_output=True,stdin=subprocess.DEVNULL,timeout=90)
    for suffix,raw in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('publish-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(raw)
    assert r.returncode==0,label
    return r.stdout
def git(label,*args):return call(label,['git',*args]).decode().strip()
def refs(label):return {r.split()[1]:r.split()[0] for r in git(label,'ls-remote','--heads','--tags','origin').splitlines()}
def main():
    assert git('head','rev-parse','HEAD')==PARENT and git('branch','branch','--show-current')==BRANCH
    assert git('origin','remote','get-url','origin')=='https://github.com/eyupbasaran/wafer-qeq.git'
    own=json.loads(call('private',[GH,'repo','view','eyupbasaran/wafer-qeq','--json','isPrivate,viewerPermission']))
    assert own['isPrivate'] and own['viewerPermission']=='ADMIN'
    before=refs('refs-before');assert 'refs/heads/'+BRANCH not in before;save(HERE/'PRIOR_REFS.json',before)
    for p in HERE.glob('*'):
        if p.name not in ('REPORT_DRAFT.md','CHECK.json','verify_synthesis.py','publish.py'):continue
        dest=REPO/'workspace'/HERE.name/p.name
        if not dest.exists():
            with dest.open('xb') as f:f.write(p.read_bytes())
        assert sha(p)==sha(dest)
    for link in __import__('re').findall(r'\]\(([^)]+)\)',(HERE/'REPORT_DRAFT.md').read_text()):
        if not link.startswith('http'):assert (REPO/'workspace'/HERE.name/link).is_file(),link
    git('stage','add','--','README.md','RESEARCH_FOCUS.md','PUBLICATION_STATUS.md','BRANCHES.md',
        'workspace/'+HERE.name,'workspace/standard_minres_publication_20260930_v1')
    scope=set(git('scope','diff','--cached','--name-only').splitlines());assert scope
    assert all(p in {'README.md','RESEARCH_FOCUS.md','PUBLICATION_STATUS.md','BRANCHES.md'} or p.startswith('workspace/'+HERE.name+'/') or p.startswith('workspace/standard_minres_publication_20260930_v1/') for p in scope)
    assert not git('deletes','diff','--cached','--name-only','--diff-filter=D')
    git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check')
    git('commit','commit','--quiet','-m','Synthesize accepted QEq host gains and retained native publication gaps')
    commit=git('id','rev-parse','HEAD');assert git('parent','rev-parse','HEAD^')==PARENT
    save(HERE/'PUSH_INTENT.json',dict(branch=BRANCH,commit=commit,force=False))
    git('push','push','--porcelain','--set-upstream','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('refs-after');assert all(after.get(k)==v for k,v in before.items()) and after['refs/heads/'+BRANCH]==commit
    remote=json.loads(call('report',[GH,'api','repos/eyupbasaran/wafer-qeq/contents/workspace/'+HERE.name+'/REPORT_DRAFT.md?ref='+commit]))
    assert base64.b64decode(remote['content'])==(HERE/'REPORT_DRAFT.md').read_bytes()
    assert not git('clean','status','--porcelain')
    result=dict(status='VERIFIED_SYNTHESIS_BRANCH',branch=BRANCH,commit=commit,parent=PARENT,prior_refs_preserved=len(before),
        files=len(scope),report_sha256=sha(HERE/'REPORT_DRAFT.md'),science_launched=False,publication_ready=False,utc=datetime.now(timezone.utc).isoformat())
    save(HERE/'GITHUB_RECEIPT.json',result);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
