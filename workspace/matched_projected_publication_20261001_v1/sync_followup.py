"""Append exact publication receipts and separately identified saved-vector follow-up."""
import json,hashlib,subprocess
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;REPO=ROOT/'github_publication_20260929_v1/repository'
BRANCH='research/matched-projected-controls-v1'
def call(label,*args):
    r=subprocess.run(['git',*args],cwd=REPO,capture_output=True,timeout=90)
    for suffix,raw in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('sync-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(raw)
    assert r.returncode==0,label
    return r.stdout.decode().strip()
def refs(label):return {x.split()[1]:x.split()[0] for x in call(label,'ls-remote','--heads','--tags','origin').splitlines()}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    r=json.loads((HERE/'GITHUB_RECEIPT.json').read_bytes());parent=r['commit']
    assert r['status']=='VERIFIED_PRIVATE_BRANCH_RELEASE' and call('head','rev-parse','HEAD')==parent
    assert call('branch','branch','--show-current')==BRANCH and not call('clean','status','--porcelain')
    before=refs('before');assert before['refs/heads/'+BRANCH]==parent
    files=[HERE/n for n in ('GITHUB_RECEIPT.json','BRANCH_RECEIPT.json','PRESPAWN_FAILURE.json','push_v2.py','sync_followup.py')]
    files+=list((HERE/'package-capture-v1').glob('*'))
    files+=list((ROOT/'endpoint_neutralization_20261001_v1').rglob('*'))
    files+=[ROOT/'research_noon_20261001_v1/observe_matched_v3.py']
    files+=list((ROOT/'research_noon_20261001_v1/vm-census-matched-v3').glob('*'))
    copied={}
    for src in files:
        if not src.is_file():continue
        assert not src.is_symlink() and src.suffix not in ('.pem','.pyc','.dpapi')
        name='workspace/'+src.relative_to(ROOT).as_posix();dst=REPO/name;dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open('xb') as f:f.write(src.read_bytes())
        assert sha(src)==sha(dst);copied[name]=sha(src)
    call('stage','add','--',*sorted({'/'.join(n.split('/')[:2]) for n in copied}))
    assert set(call('scope','diff','--cached','--name-only').splitlines())==set(copied)
    check=[n for n in copied if n.endswith(('.py','.md')) and '/vm-census-' not in n]
    call('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*check)
    call('commit','commit','--quiet','-m','Record matched-control Release and separately verified saved AuO gate replay')
    commit=call('id','rev-parse','HEAD')
    with (HERE/'SYNC_PUSH_INTENT.json').open('x') as f:json.dump(dict(commit=commit,branch=BRANCH,attempts=1),f)
    call('push','push','--porcelain','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items() if k!='refs/heads/'+BRANCH)
    assert not call('final-clean','status','--porcelain')
    with (HERE/'SYNC_RECEIPT.json').open('x') as f:json.dump(dict(status='VERIFIED_RECEIPT_AND_POSTARCHIVE_FOLLOWUP',commit=commit,parent=parent,unchanged_other_refs=len(before)-1,files=copied,utc=datetime.now(timezone.utc).isoformat()),f,indent=2)
    print('VERIFIED_RECEIPT_AND_POSTARCHIVE_FOLLOWUP',commit)
if __name__=='__main__':main()
