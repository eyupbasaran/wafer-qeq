"""Additive readable subset; complete raw bytes live in the verified archive."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parent;W=ROOT.parent
REPO=W/'github_publication_20260929_v1/repository'
BRANCH='research/conp-native-stopping-20261002-v1'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=REPO,text=True,timeout=60).strip()

def selected(rel,size):
    p=Path(rel);parts=p.parts[1:]
    if size>2*1024**2:return False
    if any(x in parts for x in ['toolchain','site','downloads','cmake-tool','ninja-tool','__pycache__']):return False
    if any(x.startswith(('build-','lammps-pristine','conp-pristine','CMakeFiles')) for x in parts):return False
    if 'integrated' in parts:
        return p.name in ['fix_conp_ME.cpp','fix_conp_ME.h','pppm_conp_GA.cpp','func_macro.h','atom.cpp','mpi.cpp','mpi.h']
    if 'preserved-builds' in parts and p.suffix.lower() not in ['.json','.patch']:return False
    return p.suffix.lower() in ['.py','.json','.md','.patch','.txt','.cpp','.h','.cmd','.ps1','.csv','.in','.lmp','.data','.stdout','.stderr','.log','.sh'] or p.name in ['CMakeLists.txt','LICENSE','README','COPYING']

def main():
    assert git('status','--porcelain')==''
    old=git('rev-parse','HEAD');assert old=='944edf38372647f10cc5432b0d61a354db65ea66'
    baseline={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'head':old,'branch':git('branch','--show-current'),'local_refs':git('show-ref'),'remote_refs':git('ls-remote','--heads','--tags','origin'),'new_branch':BRANCH}
    with (ROOT/'GIT_BASELINE.json').open('x',encoding='utf-8') as f:json.dump(baseline,f,indent=2)
    assert BRANCH not in baseline['remote_refs'] and BRANCH not in baseline['local_refs']
    git('switch','-c',BRANCH)
    destination=REPO/'research/2026-10-02-native-conp';destination.mkdir(parents=True,exist_ok=False)
    manifest=json.loads((ROOT/'MANIFEST.json').read_text());rows=[]
    for r in manifest['files']:
        if selected(r['path'],r['bytes']):
            source=W/r['path'];assert sha(source)==r['sha256']
            target=destination/'evidence'/r['path'];target.parent.mkdir(parents=True,exist_ok=True)
            assert not target.exists();shutil.copyfile(source,target);assert sha(target)==r['sha256']
            rows.append({'source':r['path'],'repository_path':target.relative_to(REPO).as_posix(),'bytes':r['bytes'],'sha256':r['sha256'],'snapshot':'complete-v1'})
    # The subsequent small exit probe is preserved in full directly in Git.
    extra=W/'openmm_cg_exit_probe_20261002_v1'
    for source in sorted(extra.rglob('*')):
        if source.is_file():
            assert not source.is_symlink() and source.stat().st_size<2*1024**2
            rel=source.relative_to(W);target=destination/'evidence'/rel
            target.parent.mkdir(parents=True,exist_ok=True);assert not target.exists();shutil.copyfile(source,target)
            rows.append({'source':rel.as_posix(),'repository_path':target.relative_to(REPO).as_posix(),'bytes':source.stat().st_size,'sha256':sha(source),'snapshot':'exit-probe-additive-complete'})
    for name in ['ARCHIVE_RECEIPT.json','restore.py','package.py','GIT_BASELINE.json']:
        shutil.copyfile(ROOT/name,destination/name)
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'branch':BRANCH,'parent':old,'readable_files':len(rows),'readable_bytes':sum(r['bytes'] for r in rows),'complete_raw_archive':'conp-native-static-complete-v1.zip','complete_raw_archive_sha256':json.loads((ROOT/'ARCHIVE_RECEIPT.json').read_text())['archive_sha256'],'selection':'Readable file types up to2MiB, excluding build/pristine/cache/toolchain trees; see script. Every omitted original byte is in complete-v1 archive. The later96-context exit probe is copied in full directly into Git. The currently running native OpenMM source-build stage is not part of this checkpoint.','files':rows}
    assert result['readable_bytes']<80*1024**2
    with (destination/'READABLE_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    with (ROOT/'STAGING_RECEIPT.json').open('x',encoding='utf-8') as f:json.dump({k:v for k,v in result.items() if k!='files'},f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='files'}),flush=True)

if __name__=='__main__':main()
