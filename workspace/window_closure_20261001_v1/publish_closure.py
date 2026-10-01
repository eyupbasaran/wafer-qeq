"""Additive private-repository archival closure, never a scientific launch."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, subprocess, time

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
REPO=ROOT/'github_publication_20260929_v1/repository'
PARENT='f28f87bfe41815fabe21c5ec16d8d1d577e1b947'
BRANCH='research/noon-window-closure-v1';END=time.monotonic()+170
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    with p.open('x',encoding='utf8') as f: json.dump(v,f,indent=2)
def command(label,args):
    assert END-time.monotonic()>10
    r=subprocess.run(args,cwd=REPO,capture_output=True,timeout=min(35,END-time.monotonic()-5))
    for suffix,data in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('publication-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(data)
    assert r.returncode==0,(label,r.returncode)
    return r.stdout.decode().strip()
def git(label,*args): return command(label,['git',*args])
def refs(label): return {r.split()[1]:r.split()[0] for r in git(label,'ls-remote','--heads','--tags','origin').splitlines()}
def copy(p):
    assert p.is_file() and not p.is_symlink() and p.stat().st_size<4*1024**2
    name='workspace/'+p.relative_to(ROOT).as_posix();dst=REPO/name
    assert not dst.exists(),name
    dst.parent.mkdir(parents=True,exist_ok=True)
    with dst.open('xb') as f:f.write(p.read_bytes())
    assert sha(dst)==sha(p)
    return name,sha(p)
def main():
    assert time.time()>=1790845200
    closure=json.loads((HERE/'CLOSURE.json').read_bytes())
    assert closure['status']=='WINDOW_CLOSED_NO_NEW_SCIENCE' and not closure['new_window_authorized']
    assert git('head','rev-parse','HEAD')==PARENT
    docs={'README.md','PUBLICATION_STATUS.md','BRANCHES.md'}
    assert set(git('dirty','diff','--name-only').splitlines())==docs
    assert not git('staged','diff','--cached','--name-only')
    assert not git('untracked','ls-files','--others','--exclude-standard')
    repo=json.loads(command('identity',['C:/Program Files/GitHub CLI/gh.exe','api','repos/eyupbasaran/wafer-qeq']))
    assert repo['private'] and repo['full_name']=='eyupbasaran/wafer-qeq'
    before=refs('before');assert 'refs/heads/'+BRANCH not in before
    assert before['refs/heads/research/lattice-restoration-v1']==PARENT
    files=[p for p in HERE.rglob('*') if p.is_file()
           and not p.name.startswith('publication-')
           and not p.is_relative_to(HERE/'publication-capture-v1')]
    files += [ROOT/'research_noon_20261001_v1/observe_closure_v12.py',ROOT/'lattice_restoration_20261001_v1/SYNC_RECEIPT.json',ROOT/'lattice_restoration_20261001_v1/SYNC_PUSH_INTENT.json']
    files += [p for p in (ROOT/'research_noon_20261001_v1/vm-census-closure-v12').rglob('*') if p.is_file()]
    assert len(files)<80
    save(HERE/'PUBLICATION_INTENT.json',dict(parent=PARENT,branch=BRANCH,prior_refs=before,
        first_push_attempts=1,receipt_push_attempts=1,total_limit_seconds=170,new_science=False,
        files={p.relative_to(ROOT).as_posix():sha(p) for p in files}))
    files.append(HERE/'PUBLICATION_INTENT.json')
    git('branch','switch','-c',BRANCH)
    copied=dict(copy(p) for p in files)
    names=docs|set(copied);git('stage','add','--',*sorted(names))
    assert set(git('scope','diff','--cached','--name-only').splitlines())==names
    git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*[n for n in names if n.endswith(('.py','.md'))])
    git('commit','commit','--quiet','-m','Close noon research window with pinned idle census and preserved evidence')
    commit=git('id','rev-parse','HEAD');save(HERE/'PUSH_INTENT.json',dict(commit=commit,branch=BRANCH,attempts=1))
    git('push','push','--porcelain','--set-upstream','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items())
    receipt=dict(status='VERIFIED_PRIVATE_CLOSURE_BRANCH',commit=commit,branch=BRANCH,parent=PARENT,
        old_refs_preserved=len(before),files=copied,utc=datetime.now(timezone.utc).isoformat(),new_science=False)
    save(HERE/'PUBLICATION_RECEIPT.json',receipt)
    receipt_files=[HERE/'PUBLICATION_RECEIPT.json',HERE/'PUSH_INTENT.json']+list(HERE.glob('publication-*.txt'))
    receipt_copied=dict(copy(p) for p in receipt_files)
    git('receipt-stage','add','--',*sorted(receipt_copied))
    assert set(git('receipt-scope','diff','--cached','--name-only').splitlines())==set(receipt_copied)
    git('receipt-commit','commit','--quiet','-m','Record verified closure publication receipt and immutable push evidence')
    final=git('receipt-id','rev-parse','HEAD');save(HERE/'RECEIPT_PUSH_INTENT.json',dict(commit=final,attempts=1))
    git('receipt-push','push','--porcelain','origin','HEAD:refs/heads/'+BRANCH)
    final_refs=refs('final');assert final_refs['refs/heads/'+BRANCH]==final and all(final_refs.get(k)==v for k,v in before.items())
    assert not git('final-clean','status','--porcelain')
    final_receipt=dict(status='VERIFIED_CLOSURE_AND_RECEIPT',branch=BRANCH,commit=final,closure_commit=commit,
        old_refs_preserved=len(before),receipt_files=receipt_copied,utc=datetime.now(timezone.utc).isoformat(),new_science=False)
    save(HERE/'FINAL_PUBLICATION_RECEIPT.json',final_receipt)
    print(json.dumps({k:v for k,v in final_receipt.items() if k!='receipt_files'}))

if __name__=='__main__':main()
