import base64,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
import publish as p
def call(label,args):
    r=subprocess.run(args,cwd=p.REPO,capture_output=True,stdin=subprocess.DEVNULL,timeout=90)
    for suffix,raw in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (p.HERE/('resume-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(raw)
    assert r.returncode==0,label
    return r.stdout
def git(label,*args):return call(label,['git',*args]).decode().strip()
assert git('head','rev-parse','HEAD')==p.PARENT and git('branch','branch','--show-current')==p.BRANCH
assert not (p.HERE/'PUSH_INTENT.json').exists(),'No prior uncertain push'
before=json.loads((p.HERE/'PRIOR_REFS.json').read_bytes())
for name in ('resume_publication.py','PUBLICATION_NOTE.md','publish-check-stdout.txt','publish-check-stderr.txt'):
    src=p.HERE/name;dest=p.REPO/'workspace'/p.HERE.name/name
    with dest.open('xb') as f:f.write(src.read_bytes())
    assert p.sha(src)==p.sha(dest)
git('stage','add','--','workspace/'+p.HERE.name)
scope=set(git('scope','diff','--cached','--name-only').splitlines())
assert all(x in {'README.md','RESEARCH_FOCUS.md','PUBLICATION_STATUS.md','BRANCHES.md'} or x.startswith('workspace/'+p.HERE.name+'/') or x.startswith('workspace/standard_minres_publication_20260930_v1/') for x in scope)
authored=[x for x in scope if Path(x).suffix in ('.md','.py','.json')]
git('authored-check','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*sorted(authored))
assert not git('deletes','diff','--cached','--name-only','--diff-filter=D')
git('commit','commit','--quiet','-m','Synthesize accepted QEq host gains and retained native publication gaps')
commit=git('id','rev-parse','HEAD');assert git('parent','rev-parse','HEAD^')==p.PARENT
p.save(p.HERE/'PUSH_INTENT.json',dict(branch=p.BRANCH,commit=commit,force=False,attempts=1))
git('push','push','--porcelain','--set-upstream','origin','HEAD:refs/heads/'+p.BRANCH)
after={r.split()[1]:r.split()[0] for r in git('refs','ls-remote','--heads','--tags','origin').splitlines()}
assert all(after.get(k)==v for k,v in before.items()) and after['refs/heads/'+p.BRANCH]==commit
remote=json.loads(call('report',[p.GH,'api','repos/eyupbasaran/wafer-qeq/contents/workspace/'+p.HERE.name+'/REPORT_DRAFT.md?ref='+commit]))
assert base64.b64decode(remote['content'])==(p.HERE/'REPORT_DRAFT.md').read_bytes()
assert not git('clean','status','--porcelain')
result=dict(status='VERIFIED_SYNTHESIS_BRANCH',branch=p.BRANCH,commit=commit,parent=p.PARENT,prior_refs_preserved=len(before),files=len(scope),
    report_sha256=p.sha(p.HERE/'REPORT_DRAFT.md'),science_launched=False,publication_ready=False,utc=datetime.now(timezone.utc).isoformat())
p.save(p.HERE/'GITHUB_RECEIPT.json',result);print(json.dumps(result,indent=2))
