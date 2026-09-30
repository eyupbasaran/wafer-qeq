"""Additive private branch and complete evidence Release; never retry mutations."""
import argparse,base64,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
from package import HERE,ROOT,STUDY,EXT,ident,save
REPO=ROOT/'github_publication_20260929_v1/repository';GH='C:/Program Files/GitHub CLI/gh.exe'
BRANCH='research/standard-minres-host-control-v1';TAG='research-standard-minres-host-2026-09-30'
PARENT='53f3c10a2bab6e2a3af163ecea0c2e58524b4b80';DOCS={'README.md','RESEARCH_FOCUS.md','PUBLICATION_STATUS.md','BRANCHES.md'}
def run(mode):
    def call(label,args,timeout=60):
        r=subprocess.run(args,cwd=REPO,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout)
        for suffix,raw in [('stdout',r.stdout),('stderr',r.stderr)]:
            with (HERE/(mode+'-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(raw)
        if r.returncode:raise RuntimeError('Known command failure '+label)
        return r.stdout
    def git(label,*args,timeout=60):return call(label,['git',*args],timeout).decode().strip()
    def refs(label):return {line.split()[1]:line.split()[0] for line in git(label,'ls-remote','--heads','--tags','origin').splitlines()}
    def copy(src,dest):
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(src.read_bytes())
        assert ident(src)==ident(dest)
    receipt=json.loads((HERE/'PACKAGE_RECEIPT.json').read_bytes());archive=Path(receipt['archive']);assert ident(archive)==receipt['identity']
    assert json.loads((HERE/'ARCHIVE_VERIFICATION.json').read_bytes())['status']=='PASS_ALL_MEMBERS_AND_216_COST_RECORDS'
    if mode=='prepare':
        assert git('head','rev-parse','HEAD')==PARENT and not git('clean','status','--porcelain')
        assert git('origin','remote','get-url','origin')=='https://github.com/eyupbasaran/wafer-qeq.git'
        owner=json.loads(call('ownership',[GH,'repo','view','eyupbasaran/wafer-qeq','--json','isPrivate,owner,viewerPermission']))
        login=call('login',[GH,'api','user','--jq','.login']).decode().strip()
        assert owner['isPrivate'] and owner['viewerPermission']=='ADMIN' and owner['owner']['login']==login=='eyupbasaran'
        before=refs('refs');assert 'refs/heads/'+BRANCH not in before and 'refs/tags/'+TAG not in before
        save(HERE/'PRIOR_REFS.json',before);save(HERE/'OWNERSHIP.json',owner)
        git('switch','switch','-c',BRANCH);copied={};binary=0
        manifest=json.loads((HERE/'MANIFEST.json').read_bytes())
        for key,pin in manifest['files'].items():
            src=ROOT/key[10:] if key.startswith('workspace/') else EXT/key[9:]
            assert ident(src)==pin
            if src.suffix=='.npz':binary+=1;continue
            dest=REPO/key if key.startswith('workspace/') else REPO/'workspace'/STUDY.name/'external-evidence'/key[9:]
            copy(src,dest);copied[dest.relative_to(REPO).as_posix()]=pin
        for name in ('MANIFEST.json','PACKAGE_RECEIPT.json','ARCHIVE_VERIFICATION.json'):
            dest=REPO/'workspace'/HERE.name/name;copy(HERE/name,dest);copied[dest.relative_to(REPO).as_posix()]=ident(dest)
        save(HERE/'PREPARE.json',dict(copied=copied,binary_members_in_release=binary));print('PREPARED',len(copied),binary);return
    prep=json.loads((HERE/'PREPARE.json').read_bytes())
    for rel,pin in prep['copied'].items():assert ident(REPO/rel)==pin
    if mode=='push':
        assert git('head','rev-parse','HEAD')==PARENT and git('branch','branch','--show-current')==BRANCH
        assert set(git('staged','diff','--cached','--name-only').splitlines())==set(prep['copied'])|DOCS
        assert not git('deletions','diff','--cached','--name-only','--diff-filter=D')
        git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check')
        git('commit','commit','--quiet','-m','Compare exact FSAI host pipeline against fixed standard MINRES KKT control')
        commit=git('id','rev-parse','HEAD');assert git('parent','rev-parse','HEAD^')==PARENT
        save(HERE/'PUSH_INTENT.json',dict(branch=BRANCH,commit=commit,attempts=1))
        git('push','push','--porcelain','--set-upstream','origin','HEAD:refs/heads/'+BRANCH,timeout=120)
        now=refs('refs');before=json.loads((HERE/'PRIOR_REFS.json').read_bytes())
        assert all(now.get(k)==v for k,v in before.items()) and now['refs/heads/'+BRANCH]==commit
        assert not git('clean','status','--porcelain')
        save(HERE/'BRANCH_RECEIPT.json',dict(branch=BRANCH,commit=commit,parent=PARENT,prior_refs_preserved=len(before)));print('VERIFIED_BRANCH',commit);return
    branch=json.loads((HERE/'BRANCH_RECEIPT.json').read_bytes());commit=branch['commit']
    if mode=='release':
        call('create',[GH,'release','create',TAG,str(archive),'--repo','eyupbasaran/wafer-qeq','--target',commit,
            '--title','Fixed standard MINRES host control: accepted, case-specific', '--notes-file',str(STUDY/'RESULT.md')],timeout=240)
    remote=json.loads(call('state',[GH,'api','repos/eyupbasaran/wafer-qeq/releases/tags/'+TAG]));assets=[a for a in remote['assets'] if a['name']==archive.name]
    assert len(assets)==1;a=assets[0];assert a['state']=='uploaded' and a['size']==receipt['identity']['bytes'] and a['digest']=='sha256:'+receipt['identity']['sha256']
    now=refs('refs');before=json.loads((HERE/'PRIOR_REFS.json').read_bytes())
    assert all(now.get(k)==v for k,v in before.items()) and now['refs/tags/'+TAG]==now['refs/heads/'+BRANCH]==commit
    content=json.loads(call('manifest',[GH,'api','repos/eyupbasaran/wafer-qeq/contents/workspace/'+HERE.name+'/MANIFEST.json?ref='+commit]))
    assert base64.b64decode(content['content'])==(HERE/'MANIFEST.json').read_bytes()
    assert json.loads(call('private',[GH,'repo','view','eyupbasaran/wafer-qeq','--json','isPrivate']))['isPrivate']
    save(HERE/'GITHUB_RECEIPT.json',dict(status='VERIFIED_PRIVATE_BRANCH_RELEASE',**branch,tag=TAG,asset_id=a['id'],
        bytes=a['size'],digest=a['digest'],release_url=remote['html_url'],utc=datetime.now(timezone.utc).isoformat()))
    print(json.dumps(json.loads((HERE/'GITHUB_RECEIPT.json').read_bytes()),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['prepare','push','release','verify']);run(p.parse_args().mode)
