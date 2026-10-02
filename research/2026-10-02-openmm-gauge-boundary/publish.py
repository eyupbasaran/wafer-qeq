"""One-attempt private publication with explicit evidence and no ref replacement."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent
W = ROOT.parent
REPO = W / 'github_publication_20260929_v1/repository'
GH = 'C:/Program Files/GitHub CLI/gh.exe'
REMOTE = 'eyupbasaran/wafer-qeq'
TAG = 'openmm-gauge-boundary-20261002-v1'
BRANCH = 'research/openmm-gauge-boundary-20261002-v1'
REPORT_PATH = 'research/2026-10-02-openmm-gauge-boundary'
REPORT = REPO / REPORT_PATH
OLD_RECEIPT = 'research/2026-10-02-openmm-contract/PUBLICATION_RECEIPT.json'


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        while block := f.read(1024 * 1024):
            h.update(block)
    return h.hexdigest()


def invoke(name, args, timeout=90):
    start = time.monotonic()
    assert not (ROOT / (name + '.command.json')).exists(), 'Inspect uncertain operation before recovery'
    with (ROOT / (name + '.command.json')).open('x', encoding='utf-8') as f:
        json.dump({'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'command': list(map(str, args)), 'timeout': timeout}, f, indent=2)
    with (ROOT / (name + '.stdout')).open('xb') as out, (ROOT / (name + '.stderr')).open('xb') as err:
        completed = subprocess.run(list(map(str, args)), cwd=REPO, stdout=out, stderr=err, timeout=timeout)
    result = {'returncode': completed.returncode, 'seconds': time.monotonic() - start,
              'stdout_sha256': sha(ROOT / (name + '.stdout')), 'stderr_sha256': sha(ROOT / (name + '.stderr'))}
    with (ROOT / (name + '.receipt.json')).open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({'operation': name, **result}), flush=True)
    assert completed.returncode == 0, name + ' failed; inspect evidence, never blindly retry'
    return (ROOT / (name + '.stdout')).read_text(encoding='utf-8').rstrip('\r\n')


def refs(value):
    return {line.split('\t')[1]: line.split('\t')[0] for line in value.splitlines()}


def main():
    deadline = dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')
    assert (deadline - dt.datetime.now(dt.timezone.utc)).total_seconds() > 3000
    validation = json.loads((ROOT / 'STAGED_VALIDATION.json').read_text(encoding='utf-8'))
    assert validation['status'] == 'STAGED_BYTES_COUNTS_AND_SUMMARY_LINKS_PASSED'
    manifest = json.loads((REPORT / 'READABLE_MANIFEST.json').read_text(encoding='utf-8'))
    for row in manifest['files']:
        assert sha(REPO / row['repository_path']) == row['sha256']
    for row in manifest['post_archive_control_files']:
        assert sha(REPORT / row['source']) == row['sha256']
    archive = json.loads((ROOT / 'ARCHIVE_RECEIPT.json').read_text(encoding='utf-8'))
    minimal = json.loads((ROOT / 'MINIMAL_RECEIPT.json').read_text(encoding='utf-8'))
    assert sha(ROOT / archive['archive']) == archive['archive_sha256']
    assert sha(ROOT / minimal['archive']) == minimal['archive_sha256']
    baseline = json.loads((ROOT / 'GIT_BASELINE.json').read_text(encoding='utf-8'))
    assert invoke('pre-head', ['git', 'rev-parse', 'HEAD']) == baseline['head']
    assert invoke('pre-branch', ['git', 'branch', '--show-current']) == BRANCH
    status = invoke('pre-status', ['git', 'status', '--porcelain', '--untracked-files=all'])
    for line in status.splitlines():
        path = line[3:]
        assert path in ['README.md', 'BRANCHES.md', 'PUBLICATION_STATUS.md', OLD_RECEIPT] or path.startswith(REPORT_PATH + '/'), path
    remote = json.loads(invoke('private-destination', [GH, 'api', 'repos/' + REMOTE]))
    assert remote['private'] and remote['default_branch'] == 'main'
    before = refs(invoke('remote-before', ['git', 'ls-remote', '--heads', '--tags', 'origin']))
    assert before == refs(baseline['remote_refs']) and 'refs/tags/' + TAG not in before
    invoke('stage', ['git', 'add', '--', 'README.md', 'PUBLICATION_STATUS.md', 'BRANCHES.md', OLD_RECEIPT, REPORT_PATH])
    invoke('commit', ['git', 'commit', '-m', 'Preserve OpenMM gauge diagnosis, prospective boundary and exact restored audits'], 180)
    commit = invoke('new-head', ['git', 'rev-parse', 'HEAD'])
    assert invoke('clean-after-commit', ['git', 'status', '--porcelain']) == ''
    invoke('push', ['git', 'push', '--atomic', 'origin', 'HEAD:refs/heads/' + BRANCH, 'HEAD:refs/heads/main'], 600)
    assets = [ROOT / archive['archive'], ROOT / minimal['archive'], ROOT / 'MANIFEST.json',
              ROOT / 'ARCHIVE_RECEIPT.json', ROOT / 'MINIMAL_RECEIPT.json', ROOT / 'restore.py',
              ROOT / 'RESTORATION_AUDIT.json', ROOT / 'EXACT_GRADIENT_WORD_AUDIT.json']
    invoke('release-create', [GH, 'release', 'create', TAG, *assets, '--repo', REMOTE, '--target', commit,
                            '--title', 'OpenMM gauge sensitivity and prospective boundary complete evidence v1',
                            '--notes-file', ROOT / 'RELEASE_NOTES.md', '--latest=false'], 1200)
    release = json.loads(invoke('release-verify', [GH, 'api', 'repos/' + REMOTE + '/releases/tags/' + TAG]))
    verified = []
    for path in assets:
        matches = [a for a in release['assets'] if a['name'] == path.name]
        assert len(matches) == 1
        asset = matches[0]
        digest = sha(path)
        assert asset['size'] == path.stat().st_size and asset.get('digest') == 'sha256:' + digest
        verified.append({'name': path.name, 'bytes': asset['size'], 'sha256': digest,
                         'github_asset_id': asset['id'], 'github_digest': asset['digest'], 'url': asset['browser_download_url']})
    after = refs(invoke('remote-after', ['git', 'ls-remote', '--heads', '--tags', 'origin']))
    assert after['refs/heads/main'] == commit and after['refs/heads/' + BRANCH] == commit
    for ref, value in before.items():
        if ref != 'refs/heads/main':
            assert after[ref] == value, ref
    result = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'status': 'PRIVATE_PUSH_RELEASE_AND_SERVER_DIGESTS_VERIFIED',
              'commit': commit, 'branch': BRANCH, 'repository_url': remote['html_url'], 'repository_private': True,
              'release_url': release['html_url'], 'release_id': release['id'], 'assets': verified,
              'all_old_non_main_refs_unchanged': True, 'main_update': 'non-force fast-forward via atomic push',
              'verification_scope': 'Complete named-study archive restored and file hashes checked locally, exact saved-gradient reconciliation and same-host restored-code reproduction passed. GitHub asset digests/sizes match. No second full download, new environment or external reproduction.'}
    with (ROOT / 'PUBLICATION_RECEIPT.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
