"""Add a new private research branch and compact readable layer, preserving history."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
WORK=HERE.parent
REPO=WORK/'github_publication_20260929_v1/repository'
BRANCH='research/openmm-accepted-cpu-md-20261003-v1'
REPORT='research/2026-10-03-openmm-accepted-cpu-md'
DEST=REPO/REPORT
EXPECTED='bb345b60490d3d36951428e45d31739e7664b380'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def git(*args):
    return subprocess.check_output(['git',*args],cwd=REPO,text=True,timeout=90).rstrip('\r\n')

def select(row):
    p=Path(row['path'])
    if row['role']=='upstream_license_notice':
        return True
    if row['role']!='complete_october3_local_increment':
        return False
    if len(p.parts)==2:
        return p.suffix in {'.py','.json','.tex','.md','.sh'} and not p.name.endswith('-launch.py') and row['bytes']<=2*1024**2
    if p.parts[1] in {'research-patches-v1','research-no-trace-patch-v1'}:
        return True
    if p.name in {'summary.json','build.json','retrieval.json','parameter-change.json','substitution.json'}:
        return row['bytes']<=2*1024**2
    return False

def main():
    assert git('rev-parse','HEAD')==EXPECTED and git('status','--porcelain','--untracked-files=all')==''
    assert not DEST.exists() and not (HERE/'GIT_BASELINE.json').exists()
    manifest=json.loads((HERE/'MANIFEST.json').read_text())
    before={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'head':EXPECTED,'branch':git('branch','--show-current'),
            'local_refs':git('show-ref'),'remote_refs':git('ls-remote','--heads','--tags','origin'),'new_branch':BRANCH}
    assert BRANCH not in before['local_refs'] and BRANCH not in before['remote_refs']
    with (HERE/'GIT_BASELINE.json').open('x') as f:
        json.dump(before,f,indent=2)
    rows=[r for r in manifest['files'] if select(r)]
    for row in rows:
        assert sha(WORK/row['source'])==row['sha256'],'Changed since freeze: '+row['source']
    git('switch','-c',BRANCH)
    DEST.mkdir(parents=True)
    for row in rows:
        target=DEST/'evidence'/row['path']
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(WORK/row['source'],target)
        assert sha(target)==row['sha256']
    controls=['MANIFEST.json','ARCHIVE_RECEIPT.json','GIT_BASELINE.json','PACKAGE_README.md','RELEASE_NOTES.md','package.py','stage.py','publish.py']
    for name in controls:
        shutil.copyfile(HERE/name,DEST/name)
    shutil.copyfile(HERE/'REPORT_README.md',DEST/'README.md')
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'branch':BRANCH,'report':REPORT,
            'readable_files':len(rows),'readable_bytes':sum(r['bytes'] for r in rows),'files':rows,
            'scope':'Byte-identical compact Git-readable subset. Full local increment remains in manifest-indexed private Release archive, not in ordinary Git blobs.'}
    for path in [HERE/'STAGE_RECEIPT.json',DEST/'STAGE_RECEIPT.json']:
        with path.open('x') as f:
            json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='files'}),flush=True)

if __name__=='__main__':
    main()
