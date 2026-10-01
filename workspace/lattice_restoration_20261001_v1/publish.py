"""Publish complete additive restoration evidence without duplicating the base tree."""
from pathlib import Path
import hashlib,json,subprocess,time
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;REPO=ROOT/'github_publication_20260929_v1/repository'
PARENT='d5111dc28d9260bb78c67e5d9920622b00c8c135';BRANCH='research/lattice-restoration-v1';END=time.monotonic()+180
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def git(label,*args):
    assert END-time.monotonic()>10
    r=subprocess.run(['git',*args],cwd=REPO,capture_output=True,timeout=min(60,END-time.monotonic()-5))
    for suffix,data in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('publication-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(data)
    assert r.returncode==0,(label,r.returncode)
    return r.stdout.decode().strip()
def refs(label):return {r.split()[1]:r.split()[0] for r in git(label,'ls-remote','--heads','--tags','origin').splitlines()}
def main():
    assert time.time()+780<1790845200
    assert not (HERE/'PUBLICATION_INTENT.json').exists()
    assert git('head','rev-parse','HEAD')==PARENT
    docs={'README.md','PUBLICATION_STATUS.md','BRANCHES.md'}
    assert set(git('dirty','diff','--name-only').splitlines())==docs
    assert not git('staged','diff','--cached','--name-only') and not git('untracked','ls-files','--others','--exclude-standard')
    before=refs('before');assert 'refs/heads/'+BRANCH not in before and before['refs/heads/research/stopping-contract-scope-v1']==PARENT
    r=json.loads((HERE/'RESULT_V3.json').read_bytes());assert r['status']=='PASS_RESTORATION_WITH_EXPLICIT_QUALIFICATION_SUPPLEMENT' and r['all_numerical_and_nontiming_results_identical'] and r['all_original_snapshot_files_unchanged']
    assert json.loads((HERE/'SUPPLEMENT_TESTS.json').read_bytes())['status']=='PASS_THREE_SUPPLEMENT_TESTS'
    paths=[p for p in HERE.rglob('*') if p.is_file() and not p.is_relative_to(HERE/'restored') and not p.name.startswith('publication-')]
    paths += [ROOT/'stopping_contract_review_20261001_v1/SYNC_RECEIPT.json']
    assert len(paths)<120 and all(not p.is_symlink() and p.stat().st_size<4*1024*1024 and p.suffix in ('.py','.md','.json','.txt') for p in paths)
    pins={p.relative_to(ROOT).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in paths}
    save(HERE/'PUBLICATION_INTENT.json',dict(parent=PARENT,branch=BRANCH,attempts=1,limit_seconds=180,files=pins,prior_refs=before,excluded_materialized_tree='Exact base bytes remain in verified combined Release; one addition is included in this branch',new_science=False))
    paths.append(HERE/'PUBLICATION_INTENT.json');git('branch','switch','-c',BRANCH);copied={}
    for p in paths:
        name='workspace/'+p.relative_to(ROOT).as_posix();dst=REPO/name;assert not dst.exists()
        dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open('xb') as f:f.write(p.read_bytes())
        assert sha(dst)==sha(p);copied[name]=sha(p)
    git('stage','add','--',*sorted(docs|set(copied)))
    assert set(git('scope','diff','--cached','--name-only').splitlines())==docs|set(copied)
    git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*sorted(docs),*[n for n in copied if n.endswith(('.py','.md'))])
    git('commit','commit','--quiet','-m','Verify full lattice archive restoration and preserve explicit fixture supplement')
    commit=git('id','rev-parse','HEAD');save(HERE/'PUSH_INTENT.json',dict(commit=commit,branch=BRANCH,attempts=1))
    git('push','push','--porcelain','--set-upstream','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items())
    assert not git('clean','status','--porcelain')
    result=dict(status='VERIFIED_RESTORATION_EVIDENCE_BRANCH',branch=BRANCH,commit=commit,parent=PARENT,files=copied,prior_refs_preserved=len(before),utc=datetime.now(timezone.utc).isoformat(),new_science=False)
    save(HERE/'PUBLICATION_RECEIPT.json',result);print(json.dumps({k:v for k,v in result.items() if k!='files'}))
if __name__=='__main__':main()
