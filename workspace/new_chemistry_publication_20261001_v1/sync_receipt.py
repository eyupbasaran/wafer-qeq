"""Append verified Release receipts and preserve the known pre-commit formatting stop."""
import hashlib,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;REPO=ROOT/'github_publication_20260929_v1/repository'
BRANCH='research/new-chemistry-sources-v1'
def call(label,*args):
    r=subprocess.run(['git',*args],cwd=REPO,capture_output=True,timeout=90)
    for suffix,raw in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('sync-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(raw)
    assert r.returncode==0,label
    return r.stdout.decode().strip()
def refs(label):return {s.split()[1]:s.split()[0] for s in call(label,'ls-remote','--heads','--tags','origin').splitlines()}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    r=json.loads((HERE/'GITHUB_RECEIPT.json').read_bytes());parent=r['commit']
    assert r['status']=='VERIFIED_PRIVATE_BRANCH_RELEASE' and call('head','rev-parse','HEAD')==parent
    assert call('branch','branch','--show-current')==BRANCH and not call('clean','status','--porcelain')
    before=refs('before');assert before['refs/heads/'+BRANCH]==parent
    names=['GITHUB_RECEIPT.json','BRANCH_RECEIPT.json','WHITESPACE_PRESERVATION.json','push_v2.py','sync_receipt.py','push-check-stdout.txt','push-check-stderr.txt']
    copied={}
    for name in names:
        src=HERE/name;dst=REPO/'workspace'/HERE.name/name
        with dst.open('xb') as f:f.write(src.read_bytes())
        assert sha(src)==sha(dst);copied[dst.relative_to(REPO).as_posix()]=sha(src)
    call('stage','add','--',*sorted(copied));assert set(call('scope','diff','--cached','--name-only').splitlines())==set(copied)
    checked=[n for n in copied if not n.endswith('push-check-stdout.txt')]
    call('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*checked)
    call('commit','commit','--quiet','-m','Record verified new-chemistry release and exact whitespace preservation')
    commit=call('id','rev-parse','HEAD')
    with (HERE/'SYNC_PUSH_INTENT.json').open('x') as f:json.dump(dict(commit=commit,branch=BRANCH,attempts=1),f)
    call('push','push','--porcelain','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items() if k!='refs/heads/'+BRANCH)
    assert not call('final-clean','status','--porcelain')
    with (HERE/'SYNC_RECEIPT.json').open('x') as f:json.dump(dict(status='VERIFIED_RECEIPT_SYNC',commit=commit,parent=parent,unchanged_other_refs=len(before)-1,files=copied,utc=datetime.now(timezone.utc).isoformat()),f,indent=2)
    print('VERIFIED_RECEIPT_SYNC',commit)
if __name__=='__main__':main()
