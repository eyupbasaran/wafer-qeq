"""Create one new branch and a byte-bound readable subset; preserve all old evidence."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
W = ROOT.parent
REPO = W / 'github_publication_20260929_v1/repository'
BRANCH = 'research/openmm-gauge-boundary-20261002-v1'
DEST = REPO / 'research/2026-10-02-openmm-gauge-boundary'
EXPECTED = '181e388f612f471434832625e2d429f75666d94a'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO, text=True,
                                   timeout=90).rstrip('\r\n')


def selected(rel, size):
    p = Path(rel)
    if any(part.startswith(('source-pristine', 'source-repaired', 'build-',
                            'compiler-cache', 'CMakeFiles')) for part in p.parts):
        return False
    if p.suffix.lower() in ['.exe', '.a', '.o', '.dll', '.zip', '.obj', '.lib', '.pyc', '.bin']:
        return False
    if p.name in ['RESULTS.json', 'ORIGINAL_QUALIFICATION.json', 'PREPARATION.json',
                  'REPAIR_SOURCE_MANIFEST.json']:
        return size < 8 * 1024**2
    return size < 256 * 1024 and p.suffix.lower() in [
        '.py', '.md', '.json', '.txt', '.stdout', '.stderr', '.patch', '.cpp', '.h',
        '.csv', '.log', '.cmd', '.ps1']


def main():
    assert git('rev-parse', 'HEAD') == EXPECTED
    assert git('status', '--porcelain', '--untracked-files=all') == ''
    assert not DEST.exists()
    assert shutil.disk_usage(W).free > 10 * 1024**3
    baseline = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
                'head': git('rev-parse', 'HEAD'),
                'branch': git('branch', '--show-current'),
                'local_refs': git('show-ref'),
                'remote_refs': git('ls-remote', '--heads', '--tags', 'origin'),
                'new_branch': BRANCH}
    assert BRANCH not in baseline['local_refs'] and BRANCH not in baseline['remote_refs']
    manifest = json.loads((ROOT / 'MANIFEST.json').read_text(encoding='utf-8'))
    selected_rows = [r for r in manifest['files'] if selected(r['path'], r['bytes'])]
    assert sum(r['bytes'] for r in selected_rows) < 80 * 1024**2
    for row in selected_rows:
        assert sha(W / row['path']) == row['sha256']
    with (ROOT / 'GIT_BASELINE.json').open('x', encoding='utf-8') as f:
        json.dump(baseline, f, indent=2)
    git('switch', '-c', BRANCH)
    DEST.mkdir(parents=True, exist_ok=False)
    rows = []
    for row in selected_rows:
        target = DEST / 'evidence' / row['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(W / row['path'], target)
        assert sha(target) == row['sha256']
        rows.append({'source': row['path'], 'repository_path': target.relative_to(REPO).as_posix(),
                     'bytes': row['bytes'], 'sha256': row['sha256']})
    controls = [
        'MANIFEST.json', 'ARCHIVE_RECEIPT.json', 'MINIMAL_MANIFEST.json', 'MINIMAL_RECEIPT.json',
        'RESTORATION_ADMISSION.json', 'RESTORATION_AUDIT.json', 'EXACT_GRADIENT_WORD_AUDIT.json',
        'restore.py', 'package.py', 'restore_and_audit.py', 'exact_restored_gradient_audit.py',
        'GIT_BASELINE.json', 'CLAIM_DECISION.md', 'RELEASE_NOTES.md',
        'restore-complete.json', 'restore-complete.stdout', 'restore-complete.stderr',
        'exact-restored-gradient-audit.json', 'exact-restored-gradient-audit.stdout',
        'exact-restored-gradient-audit.stderr', 'restored-unit-tests.json',
        'restored-unit-tests.stdout', 'restored-unit-tests.stderr', 'restored-reproducer.json',
        'restored-reproducer.stdout', 'restored-reproducer.stderr', 'restored-reproducer-result.json',
        'stage.py', 'publish.py', 'validate_staged.py']
    control_rows = []
    for name in controls:
        source = ROOT / name
        target = DEST / name
        assert source.is_file() and not target.exists(), name
        shutil.copyfile(source, target)
        assert sha(target) == sha(source)
        control_rows.append({'source': name, 'bytes': source.stat().st_size, 'sha256': sha(source)})
    shutil.copyfile(ROOT / 'REPORT_README.md', DEST / 'README.md')
    old_receipt = REPO / 'research/2026-10-02-openmm-contract/PUBLICATION_RECEIPT.json'
    assert not old_receipt.exists()
    shutil.copyfile(ROOT / 'PREVIOUS_PUBLICATION_RECEIPT.json', old_receipt)
    result = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'branch': BRANCH,
              'readable_files': len(rows), 'readable_bytes': sum(r['bytes'] for r in rows),
              'selection': 'Selected small readable study files only; every omitted study file remains in the complete twelve-study Release archive.',
              'post_archive_control_files': control_rows, 'files': rows}
    with (DEST / 'READABLE_MANIFEST.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    with (ROOT / 'STAGE_RECEIPT.json').open('x', encoding='utf-8') as f:
        json.dump({k: v for k, v in result.items() if k not in ['files', 'post_archive_control_files']}, f, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k not in ['files', 'post_archive_control_files']}), flush=True)


if __name__ == '__main__':
    main()
