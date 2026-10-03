"""One-attempt private branch/main/Release update with inspectable receipts."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

HERE=Path(__file__).resolve().parent
REPO=HERE.parent/'github_publication_20260929_v1/repository'
GH='C:/Program Files/GitHub CLI/gh.exe'
REMOTE='eyupbasaran/wafer-qeq'
TAG='openmm-accepted-cpu-md-20261003-v1'
BRANCH='research/'+TAG
REPORT='research/2026-10-03-openmm-accepted-cpu-md'

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()

def invoke(name,args,timeout=60):
    path=HERE/(name+'.command.json')
    assert not path.exists(),'Operation already attempted; reconcile state rather than blind retry: '+name
    with path.open('x') as f:
        json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'args':list(map(str,args)),'timeout':timeout},f,indent=2)
    start=time.monotonic()
    with (HERE/(name+'.stdout')).open('xb') as out,(HERE/(name+'.stderr')).open('xb') as err:
        r=subprocess.run(list(map(str,args)),cwd=REPO,stdout=out,stderr=err,timeout=timeout)
    record={'returncode':r.returncode,'seconds':time.monotonic()-start,'stdout_sha256':sha(HERE/(name+'.stdout')),'stderr_sha256':sha(HERE/(name+'.stderr'))}
    with (HERE/(name+'.receipt.json')).open('x') as f:
        json.dump(record,f,indent=2)
    print(json.dumps({'operation':name,**record}),flush=True)
    assert r.returncode==0,'Failed operation; do not retry blindly: '+name
    return (HERE/(name+'.stdout')).read_text().rstrip('\r\n')

def refs(s):
    return {line.split('\t')[1]:line.split('\t')[0] for line in s.splitlines()}

def main():
    # Cover every command's declared timeout plus local hashing and retrieval,
    # not just the expected upload duration. No scientific deadline extension.
    assert (dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)-dt.datetime.now(dt.timezone.utc)).total_seconds()>3000
    baseline=json.loads((HERE/'GIT_BASELINE.json').read_text())
    stage=json.loads((HERE/'STAGE_RECEIPT.json').read_text())
    for row in stage['files']:
        assert sha(REPO/REPORT/'evidence'/row['path'])==row['sha256']
    assert invoke('pre-head',['git','rev-parse','HEAD'])==baseline['head']
    assert invoke('pre-branch',['git','branch','--show-current'])==BRANCH
    for line in invoke('pre-status',['git','status','--porcelain','--untracked-files=all']).splitlines():
        p=line[3:]
        assert p in {'README.md','BRANCHES.md','PUBLICATION_STATUS.md','RESEARCH_FOCUS.md'} or p.startswith(REPORT+'/'),p
    destination=json.loads(invoke('private-destination',[GH,'api','repos/'+REMOTE]))
    assert destination['private'] and destination['default_branch']=='main'
    before=refs(invoke('remote-before',['git','ls-remote','--heads','--tags','origin']))
    assert before==refs(baseline['remote_refs']) and 'refs/tags/'+TAG not in before
    invoke('stage',['git','add','--','README.md','BRANCHES.md','PUBLICATION_STATUS.md','RESEARCH_FOCUS.md',REPORT])
    invoke('commit',['git','commit','-m','Add accepted CPU charge-solve acceleration and actual mobile-electrode MD evidence'],120)
    commit=invoke('new-head',['git','rev-parse','HEAD'])
    assert invoke('clean-after-commit',['git','status','--porcelain'])==''
    invoke('push',['git','push','--atomic','origin','HEAD:refs/heads/'+BRANCH,'HEAD:refs/heads/main'],180)
    archive=json.loads((HERE/'ARCHIVE_RECEIPT.json').read_text())
    assets=[HERE/archive['archive'],HERE/'MANIFEST.json',HERE/'ARCHIVE_RECEIPT.json',HERE/'PACKAGE_README.md']
    assert sha(assets[0])==archive['archive_sha256']
    invoke('release-create',[GH,'release','create',TAG,*assets,'--repo',REMOTE,'--target',commit,
           '--title','Accepted CPU charge solves and mobile-electrode MD','--notes-file',HERE/'RELEASE_NOTES.md','--latest=false'],480)
    release=json.loads(invoke('release-verify',[GH,'api','repos/'+REMOTE+'/releases/tags/'+TAG]))
    verified=[]
    for p in assets:
        found=[a for a in release['assets'] if a['name']==p.name]
        assert len(found)==1
        a=found[0]
        assert a['size']==p.stat().st_size and a.get('digest')=='sha256:'+sha(p)
        verified.append({'name':p.name,'bytes':a['size'],'sha256':sha(p),'github_digest':a['digest'],'asset_id':a['id']})
    after=refs(invoke('remote-after',['git','ls-remote','--heads','--tags','origin']))
    assert after['refs/heads/main']==after['refs/heads/'+BRANCH]==commit
    assert all(after[k]==v for k,v in before.items() if k!='refs/heads/main')
    receipt={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'PRIVATE_UPLOAD_AND_SERVER_DIGESTS_VERIFIED',
             'commit':commit,'branch':BRANCH,'release_url':release['html_url'],'release_id':release['id'],
             'repository_private':True,'assets':verified,'old_non_main_refs_unchanged':True,
             'scope':'Private evidence preservation, not peer-reviewed publication, external replication or clean-build qualification.'}
    with (HERE/'PUBLICATION_RECEIPT.json').open('x') as f:
        json.dump(receipt,f,indent=2)
    target=REPO/REPORT/'PUBLICATION_RECEIPT.json'
    assert not target.exists()
    shutil.copyfile(HERE/'PUBLICATION_RECEIPT.json',target)
    invoke('receipt-stage',['git','add','--',REPORT+'/PUBLICATION_RECEIPT.json'])
    invoke('receipt-commit',['git','commit','-m','Record verified private research Release receipt'],120)
    final=invoke('receipt-head',['git','rev-parse','HEAD'])
    invoke('receipt-push',['git','push','--atomic','origin','HEAD:refs/heads/'+BRANCH,'HEAD:refs/heads/main'],180)
    heads=refs(invoke('receipt-remote-after',['git','ls-remote','--heads','--tags','origin']))
    assert heads['refs/heads/main']==heads['refs/heads/'+BRANCH]==final
    assert all(heads[k]==v for k,v in before.items() if k!='refs/heads/main')
    with (HERE/'FINAL_GIT_RECEIPT.json').open('x') as f:
        json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'head':final,'release_target_commit':commit,
                   'branch':BRANCH,'release_url':release['html_url'],'old_non_main_refs_unchanged':True},f,indent=2)
    print(json.dumps(receipt,indent=2),flush=True)

if __name__=='__main__':
    main()
