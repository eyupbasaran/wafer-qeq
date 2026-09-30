"""One additive private branch/release, exact copies, no overwrite or force push."""
import argparse
import base64
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
REPO=ROOT/'github_publication_20260929_v1/repository'
EXT=Path('D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2')
BRANCH='research/fsai-dense-gather-host-v1';TAG='research-fsai-dense-gather-host-2026-09-30'
PARENT='88c8e4f3aff03f5c362e4b6067b77bf8dd7d45c1';GH='C:/Program Files/GitHub CLI/gh.exe'
DOCS={'README.md','RESEARCH_FOCUS.md','PUBLICATION_STATUS.md','BRANCHES.md'}

def need(ok,label):
    if not ok:raise ValueError(label)
def read(p):return json.loads(p.read_bytes())
def write(p,value):
    with p.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,sort_keys=True)
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def new_copy(src,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:f.write(src.read_bytes())
    need(ident(src)==ident(dest),'Exact copy '+str(dest))

def main(mode):
    def call(label,args,timeout=60):
        r=subprocess.run(args,cwd=REPO,stdin=subprocess.DEVNULL,capture_output=True,timeout=timeout)
        for suffix,data in [('stdout',r.stdout),('stderr',r.stderr)]:
            with (HERE/(mode+'-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(data)
        need(r.returncode==0,'Known command failure, inspect '+label);return r.stdout
    def git(label,*args,timeout=60):return call(label,['git',*args],timeout).decode().strip()
    package=read(HERE/'PACKAGE_RECEIPT.json');archive=Path(package['archive']);need(ident(archive)==package['archive_identity'],'Archive unchanged')
    manifest=read(HERE/'FULL_CONTENT_MANIFEST.json')
    need(ident(HERE/'FULL_CONTENT_MANIFEST.json')==package['manifest_identity'],'Manifest unchanged')
    need(read(HERE/'ARCHIVE_VERIFICATION.json')['status']=='PASS_COMPLETE_ARCHIVE_AND_324_RECORD_COST_GATES','Archive check')
    if mode=='prepare':
        need(git('head','rev-parse','HEAD')==PARENT and not git('clean','status','--porcelain'),'Expected clean parent')
        owner=json.loads(call('owner',[GH,'repo','view','eyupbasaran/wafer-qeq','--json','owner,isPrivate,viewerPermission,nameWithOwner']))
        login=call('login',[GH,'api','user','--jq','.login']).decode().strip()
        need(owner['isPrivate'] and owner['viewerPermission']=='ADMIN' and owner['owner']['login']==login=='eyupbasaran','Owned private destination')
        need(git('origin','remote','get-url','origin')=='https://github.com/eyupbasaran/wafer-qeq.git','Pinned repository')
        refs={line.split()[1]:line.split()[0] for line in git('refs','ls-remote','--heads','--tags','origin').splitlines()}
        need('refs/heads/'+BRANCH not in refs and 'refs/tags/'+TAG not in refs,'Fresh branch/tag')
        write(HERE/'REMOTE_REFS_BEFORE.json',refs);write(HERE/'DESTINATION_OWNERSHIP.json',owner)
        git('branch','switch','-c',BRANCH)
        copied={};omitted={}
        for key,pin in manifest['files'].items():
            if key.startswith('workspace/'):
                src=ROOT/key[len('workspace/'):];dest=REPO/key
            else:
                rel=key[len('external/'+EXT.name+'/'):];src=EXT/rel
                dest=REPO/'workspace/fsai_dense_gather_storage_20260930_v2/external-evidence'/rel
            need(ident(src)==pin,'Frozen member '+key)
            if src.suffix=='.npz':omitted[key]=pin;continue
            new_copy(src,dest);copied[dest.relative_to(REPO).as_posix()]=pin
        for name in ('FULL_CONTENT_MANIFEST.json','PACKAGE_RECEIPT.json','ARCHIVE_VERIFICATION.json','release.py'):
            src=HERE/name;dest=REPO/'workspace'/HERE.name/name;new_copy(src,dest);copied[dest.relative_to(REPO).as_posix()]=ident(src)
        write(HERE/'PREPARE_RESULT.json',dict(copied=copied,npz_members_in_release=omitted,branch=BRANCH,parent=PARENT,
            prior_refs=len(refs),archive=package['archive_identity'],raw_npz_exclusion_disclosed=True))
        print('PREPARED',len(copied),'small files;',len(omitted),'NPZ in Release');return
    prep=read(HERE/'PREPARE_RESULT.json')
    for rel,pin in prep['copied'].items():need(ident(REPO/rel)==pin,'Catalog unchanged '+rel)
    if mode=='commit-push':
        need(git('head','rev-parse','HEAD')==PARENT and git('branch','branch','--show-current')==BRANCH,'Expected branch parent')
        need(read(HERE/'repo-check-capture-v1/result.json')['passed'],'Repository checker ran')
        need(read(HERE/'REPO_ARCHIVE_VERIFICATION.json')['archive_sha256']==package['archive_identity']['sha256'],'Repository checker same archive')
        changed=set(git('staged','diff','--cached','--name-only').splitlines())
        need(changed==set(prep['copied'])|DOCS,'Exact staged scope')
        need(not git('deletions','diff','--cached','--name-only','--diff-filter=D'),'No deletion')
        git('whitespace','-c','core.whitespace=cr-at-eol','diff','--cached','--check')
        git('commit','commit','--quiet','-m','Measure exact dense-gather FSAI host construction with complete paired evidence')
        commit=git('commit-id','rev-parse','HEAD');need(git('parent','rev-parse','HEAD^')==PARENT,'Parent preserved')
        write(HERE/'PUSH_INTENT.json',dict(branch=BRANCH,commit=commit,force=False))
        git('push','push','--porcelain','--set-upstream','origin','HEAD:refs/heads/'+BRANCH,timeout=120)
        refs={line.split()[1]:line.split()[0] for line in git('refs','ls-remote','--heads','--tags','origin').splitlines()}
        before=read(HERE/'REMOTE_REFS_BEFORE.json')
        need(all(refs.get(k)==v for k,v in before.items()) and refs['refs/heads/'+BRANCH]==commit,'Preserved prior refs')
        remote=json.loads(call('manifest',[GH,'api','repos/eyupbasaran/wafer-qeq/contents/workspace/'+HERE.name+'/FULL_CONTENT_MANIFEST.json?ref='+commit]))
        need(base64.b64decode(remote['content'])==(HERE/'FULL_CONTENT_MANIFEST.json').read_bytes(),'Remote exact manifest')
        need(not git('clean','status','--porcelain'),'Clean tree')
        write(HERE/'BRANCH_RECEIPT.json',dict(branch=BRANCH,commit=commit,parent=PARENT,prior_refs=len(before),all_prior_refs_unchanged=True,push_attempts=1))
        print('VERIFIED_BRANCH',commit);return
    receipt=read(HERE/'BRANCH_RECEIPT.json');commit=receipt['commit']
    need(git('head','rev-parse','HEAD')==commit,'Known published commit')
    if mode=='create-release':
        # One creation command including the asset. Unknown outcomes require inspection.
        call('release',[GH,'release','create',TAG,str(archive),'--repo','eyupbasaran/wafer-qeq','--target',commit,
            '--title','Exact FSAI dense-gather host comparison: accepted, case-specific',
            '--notes-file',str(HERE/'RELEASE_NOTES.md')],timeout=480)
    remote=json.loads(call('release-state',[GH,'api','repos/eyupbasaran/wafer-qeq/releases/tags/'+TAG]))
    assets=[x for x in remote['assets'] if x['name']==archive.name];need(len(assets)==1,'Exactly named asset')
    asset=assets[0];need(asset['state']=='uploaded' and asset['size']==package['archive_identity']['bytes'] and asset.get('digest')=='sha256:'+package['archive_identity']['sha256'],'Server digest/size/state')
    before=read(HERE/'REMOTE_REFS_BEFORE.json')
    after={line.split()[1]:line.split()[0] for line in git('refs','ls-remote','--heads','--tags','origin').splitlines()}
    need(all(after.get(k)==v for k,v in before.items()),'All historical refs unchanged')
    need(after['refs/heads/'+BRANCH]==commit and after.get('refs/tags/'+TAG)==commit,'Release tag and branch point to exact commit')
    need(json.loads(call('private',[GH,'repo','view','eyupbasaran/wafer-qeq','--json','isPrivate']))['isPrivate'],'Still private')
    write(HERE/'GITHUB_PUBLICATION_RECEIPT.json',dict(status='VERIFIED_PRIVATE_DENSE_GATHER_HOST_BRANCH_AND_RELEASE',
        **receipt,tag=TAG,release_url=remote['html_url'],asset_url=asset['browser_download_url'],asset_id=asset['id'],
        asset_digest=asset['digest'],asset_bytes=asset['size'],manifest_identity=package['manifest_identity'],
        scientific_campaigns=1,endpoints=324,publication_ready=False,utc=datetime.now(timezone.utc).isoformat()))
    print(json.dumps(read(HERE/'GITHUB_PUBLICATION_RECEIPT.json'),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['prepare','commit-push','create-release','verify-release']);main(p.parse_args().mode)
