"""Archive verified review receipt, fresh read-only census and catalog links."""
from pathlib import Path
import hashlib,json,subprocess,time
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
REPO=ROOT/'github_publication_20260929_v1/repository'
PARENT='56987067224e60f1de26419705c2945ea780c277'
BRANCH='research/stopping-contract-scope-v1';END=time.monotonic()+180
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def git(label,*args):
    assert END-time.monotonic()>10
    r=subprocess.run(['git',*args],cwd=REPO,capture_output=True,timeout=min(60,END-time.monotonic()-5))
    for suffix,data in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('sync-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(data)
    assert r.returncode==0,(label,r.returncode)
    return r.stdout.decode().strip()
def refs(label):return {r.split()[1]:r.split()[0] for r in git(label,'ls-remote','--heads','--tags','origin').splitlines()}
def main():
    assert time.time()+780<1790845200
    assert git('head','rev-parse','HEAD')==PARENT and git('branch','branch','--show-current')==BRANCH
    docs={'README.md','BRANCHES.md','PUBLICATION_STATUS.md'}
    assert set(git('unstaged','diff','--name-only').splitlines())==docs
    assert not git('staged','diff','--cached','--name-only')
    assert not git('untracked','ls-files','--others','--exclude-standard')
    before=refs('before');assert before['refs/heads/'+BRANCH]==PARENT
    obs=ROOT/'research_noon_20261001_v1'
    summary=json.loads((obs/'vm-census-prospective-v11/summary.json').read_bytes())
    assert summary['status']=='PASS_IDLE_EXCEPT_OWN_READONLY_OBSERVER' and summary['received_jobs']==135 and summary['shutdown_armed'] is False
    paths=[HERE/'PUBLICATION_RECEIPT.json',HERE/'PUSH_INTENT.json',HERE/'sync_scope.py']
    paths+=list(HERE.glob('publication-*.txt'))
    paths+=[obs/'observe_prospective_v11.py']+[p for p in (obs/'vm-census-prospective-v11').rglob('*') if p.is_file()]
    copied={}
    for p in paths:
        assert not p.is_symlink() and p.stat().st_size<1024*1024
        name='workspace/'+p.relative_to(ROOT).as_posix();dst=REPO/name;assert not dst.exists()
        dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open('xb') as f:f.write(p.read_bytes())
        assert sha(dst)==sha(p);copied[name]=sha(p)
    git('stage','add','--',*sorted(docs|set(copied)))
    assert set(git('scope','diff','--cached','--name-only').splitlines())==docs|set(copied)
    git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*sorted(docs),*[n for n in copied if n.endswith('.py')])
    git('commit','commit','--quiet','-m','Index contribution boundary and preserve verified review and idle census')
    commit=git('id','rev-parse','HEAD');save(HERE/'SYNC_PUSH_INTENT.json',dict(commit=commit,attempts=1,branch=BRANCH))
    git('push','push','--porcelain','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items() if k!='refs/heads/'+BRANCH)
    assert not git('clean','status','--porcelain')
    result=dict(status='VERIFIED_REVIEW_CATALOG_AND_IDLE_CENSUS',commit=commit,parent=PARENT,branch=BRANCH,files=copied,other_refs_preserved=len(before)-1,utc=datetime.now(timezone.utc).isoformat(),new_science=False)
    save(HERE/'SYNC_RECEIPT.json',result);print(json.dumps({k:v for k,v in result.items() if k!='files'}))
if __name__=='__main__':main()
