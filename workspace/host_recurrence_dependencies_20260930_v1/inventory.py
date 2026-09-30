"""Inspect saved replay dependencies and existing archive coverage; no science."""
import collections
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT / 'github_publication_20260929_v1/repository'
PIN = '3b0cbc94166d593d38297dce05ad46e741e998080ca6e4cf3973cfa7f392942d'

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def main():
    result_path = ROOT / 'host_recurrence_replay_20260930_v1/replay-v1/result.json'
    assert digest(result_path) == PIN
    sources = json.loads(result_path.read_bytes())['sources']
    archives = {}
    for label, name in [('e1', 'fsai_reuse'), ('e2', 'fsai_cho')]:
        p = ROOT / (name + '_publication_20260929_v1/ARCHIVE_MANIFEST.json')
        archives[label] = {r['path']: r for r in json.loads(p.read_bytes())['files']}
    git_map = {}
    for p in sorted((REPO / 'evidence/2026-09-29/inventory/git_path_map').glob('part-*.jsonl')):
        for line in p.read_text(encoding='utf-8').splitlines():
            r = json.loads(line)
            if r['original_path'] in sources:
                git_map[r['original_path']] = r
    rows = []
    for name, pin in sources.items():
        p = ROOT / name
        assert digest(p) == pin, name
        q = REPO / 'workspace' / name
        present = q.is_file() and digest(q) == pin
        aliases = git_map.get(name)
        alias_path = None
        if aliases:
            qalias = REPO / aliases['git_path']
            if qalias.is_file() and digest(qalias) == pin:
                alias_path = aliases['git_path']
        covered = [label for label, index in archives.items()
                   if name in index and index[name]['sha256'] == pin]
        rows.append(dict(path=name, sha256=pin, bytes=p.stat().st_size,
                         repo_exact=present, git_alias=alias_path, archives=covered))
    missing = [r for r in rows if not r['repo_exact']]
    uncovered = [r for r in rows if not r['repo_exact'] and not r['git_alias'] and not r['archives']]
    summary = dict(source_result_sha256=PIN, files=len(rows),
                   bytes=sum(r['bytes'] for r in rows),
                   unique_bytes=sum({r['sha256']:r['bytes'] for r in rows}.values()),
                   missing_files=len(missing), missing_bytes=sum(r['bytes'] for r in missing),
                   missing_unique_bytes=sum({r['sha256']:r['bytes'] for r in missing}.values()),
                   archive_coverage=dict(collections.Counter(','.join(r['archives']) or 'none' for r in missing)),
                   uncovered=uncovered,
                   repo_only_reconciliation=False, new_science=False)
    out = dict(summary=summary, files=rows)
    with (HERE/'INVENTORY.json').open('x', encoding='utf-8') as f:
        json.dump(out, f, indent=2, sort_keys=True)
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
