"""Publish deadline custody/status only; no science and no release mutation."""
import base64,hashlib,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;REPO=ROOT/'github_publication_20260929_v1/repository'
PARENT='194c527b57badb744c51bfa64bf83d3f0bfca5b1';BRANCH='research/overnight-evidence-synthesis-v2'
GH='C:/Program Files/GitHub CLI/gh.exe'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
def call(label,args):
    r=subprocess.run(args,cwd=REPO,stdin=subprocess.DEVNULL,capture_output=True,timeout=60)
    for suffix,data in [('stdout',r.stdout),('stderr',r.stderr)]:
        with (HERE/('publication-'+label+'-'+suffix+'.txt')).open('xb') as f:f.write(data)
    assert r.returncode==0,label
    return r.stdout
def git(label,*args):return call(label,['git',*args]).decode().strip()
def refs(label):return {r.split()[1]:r.split()[0] for r in git(label,'ls-remote','--heads','--tags','origin').splitlines()}
def main():
    assert datetime.now(timezone.utc)>=datetime(2026,9,30,5,0,tzinfo=timezone.utc)
    summary=json.loads((HERE/'closure-v1/summary.json').read_bytes())
    assert summary['status']=='PASS_PINNED_IDLE_UNARMED_VM'
    assert datetime.fromisoformat(summary['checked_utc'])>=datetime(2026,9,30,5,0,tzinfo=timezone.utc)
    assert (HERE/'FINAL_STATUS.md').is_file()
    ext=Path('D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2')
    expected={ext/'QEq_DENSE_GATHER_HOST_COMPLETE_20260930.zip':'77af33278c1c8b0ba3c1928f32925c6979d98696ba6b19fbad4b9f76aea20aae',
        ext/'standard_minres_control_v1/QEq_STANDARD_MINRES_CONTROL_COMPLETE_20260930.zip':'c539a95e9b7eaa2b993c5e4a4f4ca36cd42f08759301650f4e27386747f73971'}
    for path,pin in expected.items():assert sha(path)==pin
    freeze=json.loads((ROOT/'standard_minres_control_20260930_v1/FREEZE.json').read_bytes())
    for path,pin in freeze['files'].items():assert sha(Path(path))==pin
    save('PRESERVATION_CHECK.json',dict(status='PASS_TWO_ARCHIVES_AND_FROZEN_SOURCES',archives={str(p):h for p,h in expected.items()},
        frozen_source_files=len(freeze['files']),new_science=False,utc=datetime.now(timezone.utc).isoformat()))
    assert git('head','rev-parse','HEAD')==PARENT and git('branch','branch','--show-current')==BRANCH
    before=refs('before');assert before['refs/heads/'+BRANCH]==PARENT;save('PRIOR_REFS.json',before)
    copied={}
    for src in sorted(HERE.rglob('*')):
        if not src.is_file() or src.name.startswith('publication-') or src.name=='PRIOR_REFS.json':continue
        dest=REPO/'workspace'/HERE.name/src.relative_to(HERE);dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(src.read_bytes())
        assert sha(src)==sha(dest);copied[dest.relative_to(REPO).as_posix()]=sha(src)
    git('stage','add','--','README.md','PUBLICATION_STATUS.md','workspace/'+HERE.name)
    scope=git('scope','diff','--cached','--name-only').splitlines()
    assert set(scope)==set(copied)|{'README.md','PUBLICATION_STATUS.md'}
    assert not git('deletions','diff','--cached','--name-only','--diff-filter=D')
    git('check','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--',*[x for x in scope if Path(x).suffix in ('.md','.py','.json')])
    git('commit','commit','--quiet','-m','Close 08:00 research window with preserved evidence and pinned idle VM census')
    commit=git('id','rev-parse','HEAD');assert git('parent','rev-parse','HEAD^')==PARENT
    save('PUSH_INTENT.json',dict(branch=BRANCH,commit=commit,attempts=1,force=False))
    git('push','push','--porcelain','origin','HEAD:refs/heads/'+BRANCH)
    after=refs('after');assert after['refs/heads/'+BRANCH]==commit and all(after.get(k)==v for k,v in before.items() if k!='refs/heads/'+BRANCH)
    remote=json.loads(call('readback',[GH,'api','repos/eyupbasaran/wafer-qeq/contents/workspace/'+HERE.name+'/FINAL_STATUS.md?ref='+commit]))
    assert base64.b64decode(remote['content'])==(HERE/'FINAL_STATUS.md').read_bytes()
    assert not git('clean','status','--porcelain')
    result=dict(status='VERIFIED_DEADLINE_CLOSURE_PUBLICATION',branch=BRANCH,commit=commit,parent=PARENT,
        other_refs_unchanged=len(before)-1,files=copied,remote_science_started=False,shutdown_performed=False,
        publication_ready=False,utc=datetime.now(timezone.utc).isoformat())
    save('GITHUB_RECEIPT.json',result);print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2))
if __name__=='__main__':main()
