"""Add only deadline-closure records to the existing private research catalog."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import time

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
REPO = WORK / 'github_publication_20260929_v1/repository'
REPORT = 'research/2026-10-03-window-closure'
BRANCH = 'research/openmm-accepted-cpu-md-20261003-v1'
EXPECTED_HEAD = 'b53e0b1f9872b6ae5b92ba03f712206e20f1b643'
GH = 'C:/Program Files/GitHub CLI/gh.exe'
REMOTE = 'eyupbasaran/wafer-qeq'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, ensure_ascii=False)


def invoke(name, args, timeout=60):
    log = HERE / 'git-publication-v1'
    save(log / (name + '.intent.json'), {
        'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'args': list(map(str, args)), 'timeout_seconds': timeout,
        'automatic_retry': False,
    })
    started = time.monotonic()
    with (log / (name + '.stdout')).open('xb') as out, (log / (name + '.stderr')).open('xb') as err:
        try:
            done = subprocess.run(list(map(str, args)), cwd=REPO, stdout=out, stderr=err, timeout=timeout)
            result = {'returncode': done.returncode, 'uncertain': done.returncode != 0}
        except subprocess.TimeoutExpired:
            result = {'returncode': None, 'uncertain': True, 'timeout': True}
    result['seconds'] = time.monotonic() - started
    save(log / (name + '.result.json'), result)
    print(json.dumps({'operation': name, **result}), flush=True)
    assert not result['uncertain'], 'Inspect outcome before recovery; never blindly repeat: ' + name
    return (log / (name + '.stdout')).read_text(encoding='utf-8').rstrip('\r\n')


def refs(text):
    return {line.split('\t')[1]: line.split('\t')[0] for line in text.splitlines()}


def check_refs(before, after, head):
    mutable = {'refs/heads/main', 'refs/heads/' + BRANCH}
    assert set(before) == set(after)
    assert all(after[k] == v for k, v in before.items() if k not in mutable)
    assert all(after[k] == head for k in mutable)


def main():
    assert dt.datetime.now(dt.timezone.utc) >= dt.datetime(2026, 10, 3, 10, tzinfo=dt.timezone.utc)
    closure = json.loads((HERE / 'CLOSURE.json').read_text())
    assert closure['phase'] == 'FINAL' and closure['window_ended']
    assert closure['old_jobs_unchanged'] and closure['idle_except_this_observer']
    assert not closure['shutdown_requested'] and not closure['new_science_started']
    assert not closure['machine_stopped'] and not closure['evidence_deleted']
    assert sha(HERE / 'PRESERVATION_RECEIPT.json') == closure['receipt_sha256']
    assert json.loads((HERE / 'AUTOMATION_RECEIPT.json').read_text())['status'] == 'PAUSED'
    live = json.loads((WORK / 'research_1300_20261003_v1/CURRENT_STATE.json').read_text())
    assert live['closure']['status'] == 'COMPLETE' and live['active_local_runner'] is None
    assert not (HERE / 'git-publication-v1').exists(), 'Already attempted: inspect, do not rerun'
    assert not (REPO / REPORT).exists(), 'Do not overwrite an existing addendum'
    (HERE / 'git-publication-v1').mkdir()
    assert invoke('head-before', ['git', 'rev-parse', 'HEAD']) == EXPECTED_HEAD
    assert invoke('branch-before', ['git', 'branch', '--show-current']) == BRANCH
    assert invoke('status-before', ['git', 'status', '--porcelain', '--untracked-files=all']) == ' M PUBLICATION_STATUS.md'
    destination = json.loads(invoke('private-destination', [GH, 'api', 'repos/' + REMOTE]))
    assert destination['private'] and destination['default_branch'] == 'main'
    before = refs(invoke('refs-before', ['git', 'ls-remote', '--heads', '--tags', 'origin']))
    assert before['refs/heads/main'] == before['refs/heads/' + BRANCH] == EXPECTED_HEAD

    names = ['PLAN.json', 'finalize.py', 'remote_finalize.py', 'CLOSURE.json',
             'PRESERVATION_RECEIPT.json', 'AUTOMATION_RECEIPT.json', 'OUTCOME_TR.md',
             'publish_closure.py', 'finalization-v1/intent.json', 'finalization-v1/result.json',
             'finalization-v1/source.py', 'finalization-v1/stdout.txt', 'finalization-v1/stderr.txt']
    sources = [(name, HERE / name) for name in names]
    sources.append(('CURRENT_STATE.json', WORK / 'research_1300_20261003_v1/CURRENT_STATE.json'))
    assert sum(p.stat().st_size for _, p in sources) < 2 * 1024**2
    rows = []
    for name, source in sources:
        raw = source.read_bytes()
        assert not re.search(rb'-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}', raw), name
        target = REPO / REPORT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        assert not target.exists()
        shutil.copyfile(source, target)
        assert sha(target) == sha(source)
        rows.append({'path': name, 'bytes': len(raw), 'sha256': sha(source)})
    manifest = {
        'schema': 'administrative-closure-addendum-v1',
        'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'files': rows, 'payload_bytes': sum(r['bytes'] for r in rows),
        'scope': 'Only the 3 October deadline closure and its live state. No scientific rerun, raw research repackaging, new Release, or change to a preserved research archive.',
        'exclusions': 'This manifest does not include itself, the later Git upload receipt, local Git command journals, or PUBLICATION_STATUS.md, which is a catalog navigation update.'
    }
    save(HERE / 'MANIFEST.json', manifest)
    shutil.copyfile(HERE / 'MANIFEST.json', REPO / REPORT / 'MANIFEST.json')
    for line in invoke('status-staged-scope', ['git', 'status', '--porcelain', '--untracked-files=all']).splitlines():
        assert line[3:] == 'PUBLICATION_STATUS.md' or line[3:].startswith(REPORT + '/'), line
    invoke('stage', ['git', 'add', '--', 'PUBLICATION_STATUS.md', REPORT])
    invoke('commit', ['git', 'commit', '-m', 'Close 3 October research window and record idle unarmed VM'], 120)
    head = invoke('head', ['git', 'rev-parse', 'HEAD'])
    assert invoke('clean', ['git', 'status', '--porcelain']) == ''
    invoke('push', ['git', 'push', '--atomic', 'origin', 'HEAD:refs/heads/' + BRANCH, 'HEAD:refs/heads/main'], 180)
    after = refs(invoke('refs-after', ['git', 'ls-remote', '--heads', '--tags', 'origin']))
    check_refs(before, after, head)
    receipt = {
        'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'status': 'PRIVATE_CLOSURE_ADDENDUM_PUSH_VERIFIED', 'commit': head,
        'previous_head': EXPECTED_HEAD, 'branch': BRANCH,
        'repository_private': True, 'report': REPORT,
        'manifest_sha256': sha(HERE / 'MANIFEST.json'), 'payload_files': len(rows),
        'payload_bytes': manifest['payload_bytes'],
        'other_branches_and_all_tags_unchanged': True,
        'release_api_mutations': 0, 'scientific_runs': 0,
        'note': 'Private administrative publication only. No peer-review acceptance or later research window is established.'
    }
    save(HERE / 'PUBLICATION_RECEIPT.json', receipt)
    shutil.copyfile(HERE / 'PUBLICATION_RECEIPT.json', REPO / REPORT / 'PUBLICATION_RECEIPT.json')
    invoke('receipt-stage', ['git', 'add', '--', REPORT + '/PUBLICATION_RECEIPT.json'])
    invoke('receipt-commit', ['git', 'commit', '-m', 'Record private deadline closure upload receipt'], 120)
    final = invoke('receipt-head', ['git', 'rev-parse', 'HEAD'])
    invoke('receipt-push', ['git', 'push', '--atomic', 'origin', 'HEAD:refs/heads/' + BRANCH, 'HEAD:refs/heads/main'], 180)
    last = refs(invoke('final-refs', ['git', 'ls-remote', '--heads', '--tags', 'origin']))
    check_refs(before, last, final)
    assert invoke('final-clean', ['git', 'status', '--porcelain']) == ''
    save(HERE / 'FINAL_GIT_RECEIPT.json', {
        'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'head': final,
        'payload_commit': head, 'branch': BRANCH,
        'other_branches_and_all_tags_unchanged': True,
        'url': 'https://github.com/' + REMOTE + '/tree/main/' + REPORT,
    })
    print(json.dumps({'head': final, 'files': len(rows), 'bytes': manifest['payload_bytes'], 'status': receipt['status']}), flush=True)


if __name__ == '__main__':
    main()
