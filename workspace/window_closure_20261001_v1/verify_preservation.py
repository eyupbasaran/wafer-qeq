"""Read-only custody of already published scientific evidence; no numerical replay."""
from pathlib import Path
import hashlib, json, time
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT / 'github_publication_20260929_v1/repository'
REST = ROOT / 'lattice_restoration_20261001_v1'
DEST = REST / 'restored'
START = time.monotonic()

def sha(p):
    assert time.monotonic() - START < 165
    assert p.is_file() and not p.is_symlink()
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def read(p):
    return json.loads(p.read_bytes())

def main():
    assert not (HERE / 'PRESERVATION.json').exists()
    archive = ROOT / 'lattice_solver_publication_20261001_v1/QEq_LATTICE_EXACT_FILTER_AND_SOLVER_20261001_CAS.zip'
    assert archive.stat().st_size == 634684801
    archive_sha = sha(archive)
    assert archive_sha == '5e45caf309e1e15302beeaca8af7c8679cb9dd74368c809b638b8de7e76a3b4e'
    assert sha(DEST / 'MANIFEST.json') == 'a942a48779db5eaa022a93304eb102945e05b3efbdbcaacc48a0fdc107eac181'
    manifest = read(DEST / 'MANIFEST.json')
    supplement = read(REST / 'SUPPLEMENT.json')
    actual = {p.relative_to(DEST).as_posix() for p in DEST.rglob('*') if p.is_file()}
    assert actual == set(manifest['files']) | {'MANIFEST.json', supplement['name']}
    for name, pin in manifest['files'].items():
        p = (DEST / name).resolve()
        assert p.is_relative_to(DEST.resolve())
        assert p.stat().st_size == pin['bytes'] and sha(p) == pin['sha256'], name
    assert sha(DEST / supplement['name']) == supplement['sha256']
    assert (DEST / supplement['name']).stat().st_size == supplement['bytes'] == 26819
    receipt_counts = {}
    for name in ('PUBLICATION_RECEIPT.json', 'SYNC_RECEIPT.json'):
        receipt = read(REST / name)
        for relative, digest in receipt['files'].items():
            p = (REPO / relative).resolve()
            assert p.is_relative_to(REPO.resolve()) and sha(p) == digest, relative
        receipt_counts[name] = len(receipt['files'])
    outcome = read(REST / 'RESULT_V3.json')
    assert outcome['status'] == 'PASS_RESTORATION_WITH_EXPLICIT_QUALIFICATION_SUPPLEMENT'
    assert outcome['all_original_snapshot_files_unchanged']
    result = dict(status='PASS_FINAL_BYTE_CUSTODY', utc=datetime.now(timezone.utc).isoformat(),
                  archive_bytes=archive.stat().st_size, archive_sha256=archive_sha,
                  manifest_files=len(manifest['files']),
                  manifest_bytes=sum(v['bytes'] for v in manifest['files'].values()),
                  supplement_files=1, supplement_bytes=supplement['bytes'],
                  checked_publication_receipt_files=receipt_counts,
                  new_solves=0, new_H=0, new_numerical_audits=0,
                  second_runtime_audit_started=False,
                  scientific_claims_unchanged=True, wall_seconds=time.monotonic()-START)
    with (HERE / 'PRESERVATION.json').open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result))

if __name__ == '__main__':
    main()
