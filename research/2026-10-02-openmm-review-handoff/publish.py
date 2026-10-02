"""One-attempt private archival upload; preserve all pre-existing non-main refs."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import time

R = Path(__file__).resolve().parent
REPO = R.parent/'github_publication_20260929_v1/repository'
GH = 'C:/Program Files/GitHub CLI/gh.exe'
REMOTE = 'eyupbasaran/wafer-qeq'
TAG = 'openmm-review-handoff-20261002-v1'
BRANCH = 'research/'+TAG
REPORT = 'research/2026-10-02-openmm-review-handoff'
OLD = 'research/2026-10-02-openmm-disorder-and-repair/PUBLICATION_RECEIPT.json'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def invoke(name,args,timeout=30):
    assert not (R/(name+'.command.json')).exists(), 'Reconcile uncertain outcome before recovery'
    with (R/(name+'.command.json')).open('x',encoding='utf-8') as f:
        json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'args':list(map(str,args)),
                   'timeout':timeout},f,indent=2)
    start = time.monotonic()
    with (R/(name+'.stdout')).open('xb') as out, (R/(name+'.stderr')).open('xb') as err:
        p = subprocess.run(list(map(str,args)),cwd=REPO,stdout=out,stderr=err,timeout=timeout)
    receipt = {'returncode':p.returncode,'seconds':time.monotonic()-start,
               'stdout_sha256':sha(R/(name+'.stdout')),'stderr_sha256':sha(R/(name+'.stderr'))}
    with (R/(name+'.receipt.json')).open('x',encoding='utf-8') as f:
        json.dump(receipt,f,indent=2)
    print(json.dumps({'operation':name,**receipt}),flush=True)
    assert p.returncode == 0, name+' failed; do not blindly retry'
    return (R/(name+'.stdout')).read_text(encoding='utf-8').rstrip('\r\n')


def refs(raw):
    return {line.split('\t')[1]:line.split('\t')[0] for line in raw.splitlines()}


def main():
    assert (dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')-dt.datetime.now(dt.timezone.utc)).total_seconds()>1500
    assert json.loads((R/'STAGED_VALIDATION.json').read_text())['status']=='STAGED_PACKET_AND_COUNTS_VERIFIED'
    manifest = json.loads((R/'MANIFEST.json').read_text())
    for row in manifest['files']:
        assert sha(REPO/REPORT/'evidence'/row['path'])==row['sha256']
    stage = json.loads((R/'STAGE_RECEIPT.json').read_text())
    for row in stage['controls']:
        assert sha(REPO/REPORT/row['path'])==row['sha256']
    assert sha(REPO/REPORT/'README.md')==stage['report_readme_sha256']
    baseline = json.loads((R/'GIT_BASELINE.json').read_text())
    assert invoke('pre-head',['git','rev-parse','HEAD'])==baseline['head']
    assert invoke('pre-branch',['git','branch','--show-current'])==BRANCH
    for line in invoke('pre-status',['git','status','--porcelain','--untracked-files=all']).splitlines():
        p = line[3:]
        assert p in ['README.md','BRANCHES.md','PUBLICATION_STATUS.md',OLD] or p.startswith(REPORT+'/'),p
    remote = json.loads(invoke('private-destination',[GH,'api','repos/'+REMOTE],60))
    assert remote['private'] and remote['default_branch']=='main'
    before = refs(invoke('remote-before',['git','ls-remote','--heads','--tags','origin'],60))
    assert before==refs(baseline['remote_refs']) and 'refs/tags/'+TAG not in before
    invoke('stage',['git','add','--','README.md','BRANCHES.md','PUBLICATION_STATUS.md',OLD,REPORT])
    invoke('commit',['git','commit','-m','Add exact stopping model and critical research review handoff'],120)
    commit = invoke('new-head',['git','rev-parse','HEAD'])
    assert invoke('clean-after-commit',['git','status','--porcelain'])==''
    invoke('push',['git','push','--atomic','origin','HEAD:refs/heads/'+BRANCH,'HEAD:refs/heads/main'],180)
    archive = json.loads((R/'ARCHIVE_RECEIPT.json').read_text())
    assets = [R/archive['archive'],R/'MANIFEST.json',R/'ARCHIVE_RECEIPT.json',R/'PACKAGE_README.md',R/'RESTORED_TEST_RECEIPT.json']
    assert sha(assets[0])==archive['archive_sha256']
    invoke('release-create',[GH,'release','create',TAG,*assets,'--repo',REMOTE,'--target',commit,
                            '--title','OpenMM critical review packet and exact stopping model',
                            '--notes-file',R/'RELEASE_NOTES.md','--latest=false'],180)
    release = json.loads(invoke('release-verify',[GH,'api','repos/'+REMOTE+'/releases/tags/'+TAG],60))
    verified = []
    for p in assets:
        found = [a for a in release['assets'] if a['name']==p.name]
        assert len(found)==1
        a = found[0]
        assert a['size']==p.stat().st_size and a.get('digest')=='sha256:'+sha(p)
        verified.append({'name':p.name,'bytes':a['size'],'sha256':sha(p),'asset_id':a['id'],'github_digest':a['digest']})
    after = refs(invoke('remote-after',['git','ls-remote','--heads','--tags','origin'],60))
    assert after['refs/heads/main']==after['refs/heads/'+BRANCH]==commit
    assert all(after[k]==v for k,v in before.items() if k!='refs/heads/main')
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'PRIVATE_UPLOAD_AND_SERVER_DIGESTS_VERIFIED',
              'commit':commit,'branch':BRANCH,'release_id':release['id'],'release_url':release['html_url'],
              'repository_private':True,'assets':verified,'old_non_main_refs_unchanged':True,
              'scope':'Small complete review increment and explicit dependencies; not external scientific replication, PDF compilation, public issue or peer-reviewed publication.'}
    with (R/'PUBLICATION_RECEIPT.json').open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2),flush=True)


if __name__ == '__main__':
    main()
