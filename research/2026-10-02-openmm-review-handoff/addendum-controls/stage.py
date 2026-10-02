"""Stage byte-identical post-packet review evidence without changing frozen payloads."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

R = Path(__file__).resolve().parent
W = R.parent
REPO = W/'github_publication_20260929_v1/repository'
D = REPO/'research/2026-10-02-openmm-review-handoff'
EXPECTED = 'e273564e4780f11b9037ff3b321d28b843f623de'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git',*args],cwd=REPO,text=True,timeout=60).rstrip('\r\n')


def main():
    assert dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat('2026-10-02T08:45:00+00:00')
    assert git('rev-parse','HEAD')==EXPECTED and git('status','--porcelain','--untracked-files=all')==''
    assert not (D/'addendum').exists()
    preservation = json.loads((W/'openmm_preservation_check_20261002_v1/RESULT.json').read_text())
    assert preservation['status']=='LOCAL_CUSTODY_CHECK_PASSED'
    assert preservation['manifest_rows']==84679 and preservation['unique_file_versions_hashed']==84666
    comparison = json.loads((W/'contract_case_comparison_20261002_v1/EVIDENCE.json').read_text())
    assert comparison['native_runs_reconciled']==7 and comparison['new_solver_calls']==0
    baseline = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'head':EXPECTED,
                'branch':git('branch','--show-current'),'remote_refs':git('ls-remote','--heads','--tags','origin')}
    with (R/'GIT_BASELINE.json').open('x',encoding='utf-8') as f:
        json.dump(baseline,f,indent=2)
    copied = []
    def copy(source,target):
        assert source.is_file() and not source.is_symlink() and not target.exists()
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
        assert sha(source)==sha(target)
        copied.append({'source':source.relative_to(W).as_posix(),'repository_path':target.relative_to(REPO).as_posix(),
                       'bytes':source.stat().st_size,'sha256':sha(source)})
    for directory in ['openmm_preservation_check_20261002_v1','contract_case_comparison_20261002_v1']:
        for p in sorted((W/directory).rglob('*')):
            if p.is_file():
                copy(p,D/'addendum'/p.relative_to(W))
    copy(W/'openmm_review_publication_20261002_v1/PUBLICATION_RECEIPT.json',D/'PUBLICATION_RECEIPT.json')
    copy(R/'ADDENDUM_README.md',D/'ADDENDUM_README.md')
    for name in ['stage.py','publish.py','GIT_BASELINE.json']:
        copy(R/name,D/'addendum-controls'/name)
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'files':copied,
              'all_named_addendum_directory_files_included':True,
              'scope':'Every file in the two new synthesis/custody directories, upload receipt and explicit controls. No changed prior payloads or new science.'}
    for p in [R/'STAGE_RECEIPT.json',D/'ADDENDUM_MANIFEST.json']:
        with p.open('x',encoding='utf-8') as f:
            json.dump(result,f,indent=2)
    print(json.dumps({'files':len(copied),'bytes':sum(x['bytes'] for x in copied)}))


if __name__ == '__main__':
    main()
