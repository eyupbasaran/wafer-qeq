"""Hash, screen and copy the small E3a design into the existing private catalog."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DESIGN = ROOT/'fsai_native_transport_design_20260929_v1'
REPO = ROOT/'github_publication_20260929_v1/repository'

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def save(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2); f.write('\n')

def main():
    bindings = json.loads((DESIGN/'SOURCE_BINDINGS.json').read_bytes())
    for rel, pin in bindings['files'].items():
        assert sha(ROOT/rel) == pin['sha256'] and (ROOT/rel).stat().st_size == pin['bytes'], rel
    for name in ('schedule', 'test_design'):
        result = json.loads((DESIGN/(name+'-capture-v1/result.json')).read_bytes())
        assert result['returncode'] == 0 and not result['timed_out'] and result['known_terminated']
    tests = json.loads((DESIGN/'PROTOCOL_MODEL_TESTS.json').read_bytes())
    assert tests['tests'] == 10 and not tests['failures'] and not tests['errors']
    memory = json.loads((DESIGN/'MEMORY_LEDGER_V2.json').read_bytes())
    assert memory['E2_freeze_entries_checked'] == 115 and memory['E2_freeze_unchanged']
    assert memory['variants']['endpoint']['maximum_proposed_packed_data_bytes'] == 1914
    assert memory['script_sha256'] == sha(DESIGN/'memory_ledger_v2.py')
    assert memory['correction_note_sha256'] == sha(DESIGN/'MEMORY_CORRECTION_V2.md')
    files = sorted(p for p in DESIGN.rglob('*') if p.is_file())
    assert not any('__pycache__' in p.parts for p in files)
    assert not (DESIGN/'SHA256_MANIFEST.json').exists()
    assert sum(p.stat().st_size for p in files) < 2*1024*1024
    for path in files:
        assert path.suffix in ('.md', '.json', '.py', '.txt'), path
    selected = {p.relative_to(ROOT).as_posix(): p for p in files}
    selected.update({rel: ROOT/rel for rel in bindings['files']})
    patterns = [re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
        re.compile(rb'\b(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}'),
        re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b')]
    for rel, path in selected.items():
        data = path.read_bytes()
        assert not any(pattern.search(data) for pattern in patterns), 'Secret-pattern stop: '+rel
    manifest = dict(schema='e3a-design-exact-byte-manifest-v1',
        created_utc=datetime.now(timezone.utc).isoformat(),
        files={p.relative_to(DESIGN).as_posix(): dict(bytes=p.stat().st_size, sha256=sha(p)) for p in files},
        excluded=['SHA256_MANIFEST.json itself', 'separate local publication-operation namespace'],
        no_native_science_executed=True)
    save(DESIGN/'SHA256_MANIFEST.json', manifest)
    selected[(DESIGN/'SHA256_MANIFEST.json').relative_to(ROOT).as_posix()] = DESIGN/'SHA256_MANIFEST.json'
    copies = {}
    for rel, path in sorted(selected.items()):
        target = REPO/'workspace'/rel
        assert target.resolve().is_relative_to((REPO/'workspace').resolve())
        if target.exists():
            assert sha(target) == sha(path), 'Existing catalog path must match: '+rel
            action = 'existing-identical'
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            action = 'added-exact-copy'
        assert sha(target) == sha(path)
        copies[rel] = dict(action=action, bytes=path.stat().st_size, sha256=sha(path))
    save(HERE/'CATALOG_COPY_RECEIPT.json', dict(files=copies,
        design_manifest_sha256=sha(DESIGN/'SHA256_MANIFEST.json'),
        screening='Bounded regex screen of selected text/source only; not a general secret guarantee',
        added_files=sum(r['action']=='added-exact-copy' for r in copies.values()),
        total_selected_bytes=sum(r['bytes'] for r in copies.values())))
    print(json.dumps(dict(status='VERIFIED_SMALL_E3A_CATALOG_COPY', files=len(copies),
        design_files=len(manifest['files'])+1, selected_bytes=sum(r['bytes'] for r in copies.values()))))

if __name__ == '__main__':
    main()
