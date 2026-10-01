"""Add a private evidence branch/release once; preserve every old remote ref."""
import argparse,base64,json,subprocess
from datetime import datetime,timezone
from package import HERE,ROOT,STUDY,ARCHIVE,ident,save
REPO=ROOT/'github_publication_20260929_v1/repository'
GH='C:/Program Files/GitHub CLI/gh.exe'
BRANCH='research/lattice-qualified-controls-v1'
TAG='research-lattice-qualified-controls-2026-10-01'
PARENT='98f9608e7cf2e331744b1d43a68b0db35b1c4889'
DOCS={'README.md','PUBLICATION_STATUS.md','BRANCHES.md'}

def run(mode):
    def call(label,args,timeout=60):
        r=subprocess.run(args,cwd=REPO,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout)
        for suffix,raw in [('stdout',r.stdout),('stderr',r.stderr)]:
            with (HERE/(mode+'-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(raw)
        if r.returncode:raise RuntimeError('Command failed; no automatic retry: '+label)
        return r.stdout
    def git(label,*args,timeout=60):return call(label,['git',*args],timeout).decode().strip()
    def refs(label):return {x.split()[1]:x.split()[0] for x in git(label,'ls-remote','--heads','--tags','origin').splitlines()}
    def copy(src,dst):
        dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open('xb') as f:f.write(src.read_bytes())
        assert ident(src)==ident(dst)
    receipt=json.loads((HERE/'PACKAGE_RECEIPT.json').read_bytes())
    assert ident(ARCHIVE)==receipt['identity']
    assert json.loads((HERE/'ARCHIVE_VERIFICATION.json').read_bytes())['status']=='PASS_ALL_MEMBERS_AND_2520_ACCEPTED_RECORDS'
    if mode=='prepare':
        assert git('head','rev-parse','HEAD')==PARENT and not git('clean','status','--porcelain')
        assert git('origin','remote','get-url','origin')=='https://github.com/eyupbasaran/wafer-qeq.git'
        owner=json.loads(call('owner',[GH,'repo','view','eyupbasaran/wafer-qeq','--json','isPrivate,owner,viewerPermission']))
        assert owner['isPrivate'] and owner['viewerPermission']=='ADMIN' and owner['owner']['login']=='eyupbasaran'
        assert call('login',[GH,'api','user','--jq','.login']).decode().strip()=='eyupbasaran'
        before=refs('refs');assert 'refs/heads/'+BRANCH not in before and 'refs/tags/'+TAG not in before
        save(HERE/'PRIOR_REFS.json',before);save(HERE/'OWNERSHIP.json',owner)
        git('switch','switch','-c',BRANCH);copied={};binary=0
        for name,pin in json.loads((HERE/'MANIFEST.json').read_bytes())['files'].items():
            if not name.startswith('workspace/'):
                assert name.startswith('runtime-sources/');binary+=1;continue
            src=ROOT/name[10:];assert ident(src)==pin
            if src.suffix in ('.npz','.wqeq') or src.stat().st_size>524288 or name.endswith('/retrieval-v1/stdout.txt'):binary+=1;continue
            dst=REPO/name
            if dst.exists():
                assert ident(dst)==pin;continue
            copy(src,dst);copied[name]=pin
        for name in ('MANIFEST.json','PACKAGE_RECEIPT.json','ARCHIVE_VERIFICATION.json'):
            dst=REPO/'workspace'/HERE.name/name;copy(HERE/name,dst);copied[dst.relative_to(REPO).as_posix()]=ident(dst)
        save(HERE/'PREPARE.json',dict(copied=copied,binary_members_in_release=binary))
        print('PREPARED',len(copied),binary);return
    prep=json.loads((HERE/'PREPARE.json').read_bytes())
    for name,pin in prep['copied'].items():assert ident(REPO/name)==pin
    if mode=='push':
        assert git('head','rev-parse','HEAD')==PARENT and git('branch','branch','--show-current')==BRANCH
        git('stage','add','--',*sorted(DOCS),*sorted({'/'.join(n.split('/')[:2]) for n in prep['copied']}))
        assert set(git('scope','diff','--cached','--name-only').splitlines())==set(prep['copied'])|DOCS
        assert not git('deletions','diff','--cached','--name-only','--diff-filter=D')
        git('check-authored','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*sorted(DOCS), 'workspace/'+STUDY.name+'/RESULT.md', 'workspace/'+STUDY.name+'/README.md', 'workspace/'+HERE.name+'/*.py')
        git('commit','commit','--quiet','-m','Preserve complete five-case qualified control comparison and all paid correction costs')
        commit=git('id','rev-parse','HEAD');assert git('parent','rev-parse','HEAD^')==PARENT
        save(HERE/'PUSH_INTENT.json',dict(commit=commit,branch=BRANCH,attempts=1,force=False))
        git('push','push','--porcelain','--set-upstream','origin','HEAD:refs/heads/'+BRANCH,timeout=120)
        before=json.loads((HERE/'PRIOR_REFS.json').read_bytes());after=refs('refs')
        assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items())
        assert not git('clean','status','--porcelain')
        save(HERE/'BRANCH_RECEIPT.json',dict(commit=commit,branch=BRANCH,parent=PARENT,prior_refs_preserved=len(before)))
        print('VERIFIED_BRANCH',commit);return
    branch=json.loads((HERE/'BRANCH_RECEIPT.json').read_bytes());commit=branch['commit']
    if mode=='release':
        save(HERE/'RELEASE_INTENT.json',dict(tag=TAG,commit=commit,archive_identity=receipt['identity'],attempts=1))
        call('create',[GH,'release','create',TAG,str(ARCHIVE),'--repo','eyupbasaran/wafer-qeq','--target',commit,
            '--title','Complete qualified five-case QEq controls with paid endpoint correction','--notes-file',str(STUDY/'RESULT.md')],timeout=300)
    release=json.loads(call('state',[GH,'api','repos/eyupbasaran/wafer-qeq/releases/tags/'+TAG]))
    assets=[x for x in release['assets'] if x['name']==ARCHIVE.name];assert len(assets)==1;a=assets[0]
    assert a['state']=='uploaded' and a['size']==receipt['identity']['bytes'] and a['digest']=='sha256:'+receipt['identity']['sha256']
    after=refs('refs');before=json.loads((HERE/'PRIOR_REFS.json').read_bytes())
    assert all(after.get(k)==v for k,v in before.items()) and after['refs/heads/'+BRANCH]==after['refs/tags/'+TAG]==commit
    blob=git('manifest-blob','rev-parse',commit+':workspace/'+HERE.name+'/MANIFEST.json')
    remote=json.loads(call('manifest',[GH,'api','repos/eyupbasaran/wafer-qeq/git/blobs/'+blob]))
    assert base64.b64decode(remote['content'])==(HERE/'MANIFEST.json').read_bytes()
    assert json.loads(call('private',[GH,'repo','view','eyupbasaran/wafer-qeq','--json','isPrivate']))['isPrivate']
    result=dict(status='VERIFIED_PRIVATE_BRANCH_RELEASE',**branch,tag=TAG,asset_id=a['id'],bytes=a['size'],digest=a['digest'],
        release_url=release['html_url'],utc=datetime.now(timezone.utc).isoformat())
    save(HERE/'GITHUB_RECEIPT.json',result);print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['prepare','push','release','verify']);run(p.parse_args().mode)
