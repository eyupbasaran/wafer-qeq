"""Add a private review branch with every packet payload and verified lineage."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

R = Path(__file__).resolve().parent
W = R.parent
REPO = W/'github_publication_20260929_v1/repository'
BRANCH = 'research/openmm-review-handoff-20261002-v1'
DEST = REPO/'research/2026-10-02-openmm-review-handoff'
EXPECTED = '5c97e6594bb739b33937151e39336c558230c3a8'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git',*args],cwd=REPO,text=True,timeout=60).rstrip('\r\n')


def main():
    assert dt.datetime.now(dt.timezone.utc) < dt.datetime.fromisoformat('2026-10-02T08:35:00+00:00')
    assert git('rev-parse','HEAD') == EXPECTED and git('status','--porcelain','--untracked-files=all') == ''
    assert not DEST.exists() and shutil.disk_usage(W).free > 12*1024**3
    baseline = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'head':EXPECTED,
                'branch':git('branch','--show-current'),'local_refs':git('show-ref'),
                'remote_refs':git('ls-remote','--heads','--tags','origin'),'new_branch':BRANCH}
    assert BRANCH not in baseline['local_refs'] and BRANCH not in baseline['remote_refs']
    manifest = json.loads((R/'MANIFEST.json').read_text())
    for row in manifest['files']:
        assert sha(W/row['source']) == row['sha256']
    with (R/'GIT_BASELINE.json').open('x',encoding='utf-8') as f:
        json.dump(baseline,f,indent=2)
    git('switch','-c',BRANCH)
    DEST.mkdir()
    for row in manifest['files']:
        path = DEST/'evidence'/row['path']
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(W/row['source'],path)
        assert sha(path) == row['sha256']
    controls = ['MANIFEST.json','ARCHIVE_RECEIPT.json','RESTORED_TEST_RECEIPT.json',
                'restored-tests.stdout','restored-tests.stderr','PACKAGE_README.md',
                'GIT_BASELINE.json','package.py','stage.py','publish.py','validate_staged.py','RELEASE_NOTES.md']
    rows = []
    for name in controls:
        shutil.copyfile(R/name,DEST/name)
        assert sha(R/name) == sha(DEST/name)
        rows.append({'path':name,'bytes':(DEST/name).stat().st_size,'sha256':sha(DEST/name)})
    shutil.copyfile(R/'REPORT_README.md',DEST/'README.md')
    previous = REPO/'research/2026-10-02-openmm-disorder-and-repair/PUBLICATION_RECEIPT.json'
    assert not previous.exists()
    shutil.copyfile(W/'openmm_disorder_publication_20261002_v1/PUBLICATION_RECEIPT.json',previous)
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'branch':BRANCH,
              'packet_payloads_verified':len(manifest['files']),'controls':rows,
              'report_readme_sha256':sha(DEST/'README.md'),
              'previous_receipt_sha256':sha(previous),'scope':'Every review-packet payload copied byte-identically into Git-readable paths; prior frozen studies unchanged.'}
    for path in [R/'STAGE_RECEIPT.json',DEST/'STAGE_RECEIPT.json']:
        with path.open('x',encoding='utf-8') as f:
            json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='controls'}),flush=True)


if __name__ == '__main__':
    main()
