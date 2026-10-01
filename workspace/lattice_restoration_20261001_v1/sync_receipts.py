"""One bounded append of verified restoration publication receipts."""
from pathlib import Path
import hashlib,json,subprocess,time
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;REPO=ROOT/'github_publication_20260929_v1/repository';END=time.monotonic()+180
BRANCH='research/lattice-restoration-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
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
    receipt=json.loads((HERE/'PUBLICATION_RECEIPT.json').read_bytes());parent=receipt['commit']
    assert receipt['status']=='VERIFIED_RESTORATION_EVIDENCE_BRANCH'
    assert git('head','rev-parse','HEAD')==parent and git('branch','branch','--show-current')==BRANCH and not git('clean','status','--porcelain')
    before=refs('before');assert before['refs/heads/'+BRANCH]==parent
    files=[HERE/n for n in ('PUBLICATION_RECEIPT.json','PUSH_INTENT.json','make_sources.py','sync_receipts.py','answer-sources.json','answer-sources.html')]+list(HERE.glob('publication-*.txt'))
    copied={}
    for p in files:
        assert p.is_file() and p.stat().st_size<1024*1024 and not p.is_symlink()
        name='workspace/'+p.relative_to(ROOT).as_posix();dst=REPO/name;assert not dst.exists()
        with dst.open('xb') as f:f.write(p.read_bytes())
        assert sha(p)==sha(dst);copied[name]=sha(p)
    git('stage','add','--',*sorted(copied));assert set(git('scope','diff','--cached','--name-only').splitlines())==set(copied)
    git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*[n for n in copied if n.endswith('.py')])
    git('commit','commit','--quiet','-m','Record verified restoration branch publication and source receipt')
    commit=git('id','rev-parse','HEAD')
    with (HERE/'SYNC_PUSH_INTENT.json').open('x') as f:json.dump(dict(commit=commit,attempts=1),f)
    git('push','push','--porcelain','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items() if k!='refs/heads/'+BRANCH)
    assert not git('final-clean','status','--porcelain')
    result=dict(status='VERIFIED_RESTORATION_RECEIPTS',commit=commit,parent=parent,branch=BRANCH,other_refs_preserved=len(before)-1,files=copied,utc=datetime.now(timezone.utc).isoformat())
    with (HERE/'SYNC_RECEIPT.json').open('x') as f:json.dump(result,f,indent=2)
    print('VERIFIED_RESTORATION_RECEIPTS',commit)
if __name__=='__main__':main()
