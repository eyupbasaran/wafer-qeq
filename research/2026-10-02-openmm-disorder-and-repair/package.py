"""Complete additive custody of six finished follow-up directories, no exclusions."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import time
import zipfile

R = Path(__file__).resolve().parent
W = R.parent
STUDIES = ['openmm_guarded_gauge_diagnostic_20261002_v1', 'openmm_disordered_pair_20261002_v1',
           'openmm_disordered_zero_20261002_v1', 'openmm_disordered_zero_20261002_v2',
           'openmm_disordered_zero_artifact_20261002_v1', 'openmm_manuscript_20261002_v1']


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        while block := f.read(1024*1024):
            h.update(block)
    return h.hexdigest()


def save(name, data):
    with (R / name).open('x', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def main():
    start = time.monotonic()
    now = dt.datetime.now(dt.timezone.utc)
    assert (dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00') - now).total_seconds() > 3000
    assert shutil.disk_usage(R).free > 12*1024**3
    for study, marker in [(STUDIES[0], 'AUDIT.json'), (STUDIES[1], 'AUDIT.json'),
                          (STUDIES[3], 'AUDIT.json'), (STUDIES[4], 'QUALIFICATION.json'),
                          (STUDIES[5], 'EVIDENCE_MAP.json')]:
        assert (W / study / marker).is_file()
    previous = W / 'openmm_followup_publication_20261002_v1'
    for name, source in [('restore.py', previous / 'restore.py'),
                         ('PREVIOUS_PUBLICATION_RECEIPT.json', previous / 'PUBLICATION_RECEIPT.json')]:
        assert not (R / name).exists()
        shutil.copyfile(source, R / name)
        assert sha(source) == sha(R / name)
    rows, blobs, stats = [], {}, {}
    for study in STUDIES:
        files = sorted(p for p in (W / study).rglob('*') if p.is_file())
        assert files
        for p in files:
            assert not p.is_symlink()
            s = p.stat()
            digest = sha(p)
            rows.append({'path': p.relative_to(W).as_posix(), 'bytes': s.st_size, 'sha256': digest})
            blobs.setdefault(digest, p)
            stats[p] = (s.st_size, s.st_mtime_ns)
        print(json.dumps({'study': study, 'files': len(files)}), flush=True)
    manifest = {'schema': 1, 'utc': now.isoformat(), 'studies': STUDIES,
                'logical_files': len(rows), 'logical_bytes': sum(r['bytes'] for r in rows),
                'unique_blobs': len(blobs), 'files': rows,
                'scope': 'Every regular file in the six named completed follow-up directories, without exclusions. Includes all native diagnostic inputs/gradients, the failed warm prediction, full displaced positions/charges, the first failed unit-comparison attempt, the corrected exact-zero cohort, standalone artifact qualification, manuscript sources and PDF/compiler/validation limitations. Not the whole workspace, an OS image, a fresh dependency installation or a self-contained replacement for earlier archives.',
                'dependencies': [
                    {'release': 'https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-gauge-boundary-20261002-v1',
                     'sha256': 'd6deec458dad1f83959ec00405f030c1eb495156192f1dd0f2145b0c8647ffc2',
                     'role': 'Prior full official/native response evidence, compiled native derivative reader, source-order replay, guards, witnesses and earlier evidence summary.'},
                    {'release': 'https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-stopping-contract-20261002-v1',
                     'sha256': '0185bee5584bd6ac5d85a2b7b47cc9774a5f6b96fa9bee2a878cf40e3d7bbb20',
                     'role': 'Original/repaired source, static responses and causal patch evidence.'},
                    {'release': 'https://github.com/eyupbasaran/wafer-qeq/releases/tag/conp-native-static-20261002-v1',
                     'sha256': 'cd847a4698e0de901a7d1c51c097bafe0dea8fa22d3b688a9f739426df5601be',
                     'role': 'Existing official OpenMM wheel/site and toolchain dependencies.'}]}
    save('MANIFEST.json', manifest)
    archive = R / 'openmm-disorder-and-repair-complete-v1.zip'
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
        for p in [R / 'MANIFEST.json', R / 'restore.py', Path(__file__), R / 'PREVIOUS_PUBLICATION_RECEIPT.json']:
            z.write(p, p.name)
        for digest, p in sorted(blobs.items()):
            s = p.stat()
            assert (s.st_size, s.st_mtime_ns) == stats[p]
            z.write(p, 'blobs/' + digest)
            assert time.monotonic()-start < 300 and archive.stat().st_size < 256*1024**2
    for p, before in stats.items():
        s = p.stat()
        assert (s.st_size, s.st_mtime_ns) == before
    with zipfile.ZipFile(archive) as z:
        assert len(z.infolist()) == len(blobs) + 4
        for digest, p in blobs.items():
            assert hashlib.sha256(z.read('blobs/' + digest)).hexdigest() == digest
            assert time.monotonic()-start < 600
    save('ARCHIVE_RECEIPT.json', {'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
          'status': 'ALL_UNIQUE_PAYLOADS_VERIFIED', 'archive': archive.name, 'archive_bytes': archive.stat().st_size,
          'archive_sha256': sha(archive), 'manifest_sha256': sha(R / 'MANIFEST.json'),
          'logical_files': len(rows), 'logical_bytes': manifest['logical_bytes'], 'unique_blobs': len(blobs),
          'seconds': time.monotonic()-start, 'scope': manifest['scope']})
    small = W / STUDIES[4]
    names = ['reproduce.py', 'test_witness.py', 'requirements.txt', 'README.md', 'QUALIFICATION.json']
    minimal = {'schema': 1, 'scope': 'Five compact review/reproducer files, no raw experimental arrays. Requires existing Python and OpenMM.',
               'files': [{'path': name, 'bytes': (small/name).stat().st_size, 'sha256': sha(small/name)} for name in names]}
    save('MINIMAL_MANIFEST.json', minimal)
    mini = R / 'openmm-disordered-zero-minimal-v1.zip'
    with zipfile.ZipFile(mini, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(R / 'MINIMAL_MANIFEST.json', 'MINIMAL_MANIFEST.json')
        for name in names:
            z.write(small/name, name)
    with zipfile.ZipFile(mini) as z:
        assert len(z.infolist()) == 6
        for row in minimal['files']:
            assert hashlib.sha256(z.read(row['path'])).hexdigest() == row['sha256']
    save('MINIMAL_RECEIPT.json', {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'archive': mini.name,
          'archive_bytes': mini.stat().st_size, 'archive_sha256': sha(mini), 'all_five_files_verified': True})
    print(json.dumps({'logical_files': len(rows), 'logical_bytes': manifest['logical_bytes'],
                      'complete_zip_bytes': archive.stat().st_size, 'minimal_zip_bytes': mini.stat().st_size}), flush=True)


if __name__ == '__main__':
    main()
