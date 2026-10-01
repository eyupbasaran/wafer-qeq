"""One bounded additive small-file publication; preserves all prior refs."""
from pathlib import Path
import hashlib,json,subprocess,time
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
REPO=ROOT/'github_publication_20260929_v1/repository'
PARENT='46d084bc8087aa0f486716741ab9c35a1323497c'
BRANCH='research/stopping-contract-scope-v1'
START=time.monotonic();END=START+180
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def git(label,*args):
    assert END-time.monotonic()>10,'Inspect on timeout; no blind retry'
    r=subprocess.run(['git',*args],cwd=REPO,capture_output=True,timeout=min(60,END-time.monotonic()-5))
    for suffix,data in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('publication-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(data)
    assert r.returncode==0,(label,r.returncode)
    return r.stdout.decode().strip()
def refs(label):return {r.split()[1]:r.split()[0] for r in git(label,'ls-remote','--heads','--tags','origin').splitlines()}
def main():
    assert time.time()+180+600<1790845200
    assert not (HERE/'PUBLICATION_INTENT.json').exists()
    assert git('head','rev-parse','HEAD')==PARENT and not git('clean','status','--porcelain')
    before=refs('before');assert 'refs/heads/'+BRANCH not in before
    assert before['refs/heads/research/lattice-certified-integration-v1']==PARENT
    source=json.loads((HERE/'SOURCE_CHECK.json').read_bytes())
    assert source['status']=='PASS_SCOPED_SOURCE_AND_COST_CONSISTENCY' and len(source['checks'])==14 and all(source['checks'].values())
    assert json.loads((HERE/'capture-v1/result.json').read_bytes())['passed']
    for name,item in source['upstream'].items():assert sha(HERE/'upstream'/name)==item['sha256']
    for name,item in source['local'].items():assert sha(ROOT/name)==item['sha256']
    chosen=[p for p in HERE.rglob('*') if p.is_file() and not p.name.startswith('publication-')]
    chosen += [ROOT/'lattice_solver_publication_20261001_v1/SYNC_RECEIPT.json']
    assert 10<=len(chosen)<30 and all(p.stat().st_size<1024*1024 and not p.is_symlink() for p in chosen)
    save(HERE/'PUBLICATION_INTENT.json',dict(parent=PARENT,branch=BRANCH,attempts=1,seconds=180,science_launched=False,paths=[p.relative_to(ROOT).as_posix() for p in chosen],prior_refs=before))
    chosen.append(HERE/'PUBLICATION_INTENT.json')
    git('branch','switch','-c',BRANCH)
    copied={}
    for p in chosen:
        name='workspace/'+p.relative_to(ROOT).as_posix();dst=REPO/name
        assert not dst.exists(),name
        dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open('xb') as f:f.write(p.read_bytes())
        assert sha(dst)==sha(p);copied[name]=sha(p)
    git('stage','add','--',*sorted(copied))
    assert set(git('scope','diff','--cached','--name-only').splitlines())==set(copied)
    git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*[n for n in copied if n.endswith(('.py','.md'))])
    git('commit','commit','--quiet','-m','Separate project neutrality contract from upstream QEq and freeze contribution gaps')
    commit=git('commit-id','rev-parse','HEAD')
    save(HERE/'PUSH_INTENT.json',dict(commit=commit,branch=BRANCH,attempts=1))
    git('push','push','--porcelain','--set-upstream','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items())
    assert not git('final-clean','status','--porcelain')
    result=dict(status='VERIFIED_CONTRACT_REVIEW_BRANCH',commit=commit,parent=PARENT,branch=BRANCH,files=copied,prior_refs_preserved=len(before),utc=datetime.now(timezone.utc).isoformat(),new_science=False)
    save(HERE/'PUBLICATION_RECEIPT.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='files'}))
if __name__=='__main__':main()
