"""Append verified publication custody and read-only next-phase inventory."""
import hashlib,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;REPO=ROOT/'github_publication_20260929_v1/repository'
BRANCH='research/equal-stop-host-controls-v1';PARENT='68da305d50236b235ea79f60d8bf9f1457cfcbce'
def call(label,*args):
    r=subprocess.run(['git',*args],cwd=REPO,capture_output=True,timeout=90)
    for suffix,raw in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('sync-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(raw)
    assert r.returncode==0,label
    return r.stdout.decode().strip()
def refs(label):return {x.split()[1]:x.split()[0] for x in call(label,'ls-remote','--heads','--tags','origin').splitlines()}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    r=json.loads((HERE/'GITHUB_RECEIPT.json').read_bytes())
    assert r['status']=='VERIFIED_PRIVATE_BRANCH_RELEASE' and r['commit']==PARENT
    assert call('head','rev-parse','HEAD')==PARENT and call('branch','branch','--show-current')==BRANCH
    assert not call('clean','status','--porcelain')
    before=refs('before');assert before['refs/heads/'+BRANCH]==PARENT
    paths=[HERE/'GITHUB_RECEIPT.json',HERE/'BRANCH_RECEIPT.json',HERE/'sync_receipt.py']
    paths+=sorted(p for p in (ROOT/'noon_source_inventory_20261001_v1').rglob('*') if p.is_file())
    copied={}
    for src in paths:
        dest=REPO/'workspace'/src.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(src.read_bytes())
        assert sha(src)==sha(dest);copied[dest.relative_to(REPO).as_posix()]=sha(src)
    call('stage','add','--',*sorted(copied))
    assert set(call('scope','diff','--cached','--name-only').splitlines())==set(copied)
    call('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check')
    call('commit','commit','--quiet','-m','Record verified equal-stop release and read-only next-cohort source inventory')
    commit=call('id','rev-parse','HEAD')
    with (HERE/'SYNC_PUSH_INTENT.json').open('x') as f:json.dump(dict(commit=commit,branch=BRANCH,attempts=1),f)
    call('push','push','--porcelain','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items() if k!='refs/heads/'+BRANCH)
    assert not call('final-clean','status','--porcelain')
    with (HERE/'SYNC_RECEIPT.json').open('x') as f:json.dump(dict(status='VERIFIED_RECEIPT_SYNC',commit=commit,parent=PARENT,unchanged_other_refs=len(before)-1,files=copied,utc=datetime.now(timezone.utc).isoformat()),f,indent=2)
    print('VERIFIED_RECEIPT_SYNC',commit)
if __name__=='__main__':main()
