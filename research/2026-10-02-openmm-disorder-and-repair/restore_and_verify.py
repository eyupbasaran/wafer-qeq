"""Fresh-directory byte restoration plus bounded restored-code qualification."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

R = Path(__file__).resolve().parent
W = R.parent
spec = importlib.util.spec_from_file_location('guard', W / 'local_log_integrity_20261002_v1/guard_v2.py')
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)
G.ROOT = R
G.END = dt.datetime.fromisoformat('2026-10-02T08:30:00+00:00')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert (dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00') - G.now()).total_seconds() > 2400
    assert G.guard_free() > 5*1024**3
    receipt = json.loads((R / 'ARCHIVE_RECEIPT.json').read_text())
    manifest = json.loads((R / 'MANIFEST.json').read_text())
    archive = R / receipt['archive']
    assert sha(archive) == receipt['archive_sha256']
    dest = R / 'restored-complete-v1'
    assert not dest.exists()
    with (R / 'RESTORATION_ADMISSION.json').open('x', encoding='utf-8') as f:
        json.dump({'utc': G.now().isoformat(), 'archive_sha256': sha(archive),
                   'bound_seconds': {'restore': 300, 'tests': 30, 'restored_reproducer': 180, 'verification': 90,
                                     'publication': 1500, 'closure': 300},
                   'scope': 'All archived bytes restored; same-host one-seed standalone code rerun adds three qualification calls, not independent science. Existing wheel dependency remains outside this incremental archive.'}, f, indent=2)
    G.run('restore-complete', [sys.executable, '-B', R / 'restore.py', archive, '--destination', dest], 300, cwd=R)
    for row in manifest['files']:
        p = dest / row['path']
        assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256']
    small = dest / 'openmm_disordered_zero_artifact_20261002_v1'
    G.run('restored-unit-tests', [sys.executable, '-B', small / 'test_witness.py'], 30, cwd=small)
    output = R / 'restored-reproducer-result.json'
    G.run('restored-reproducer', [sys.executable, '-B', small / 'reproduce.py', '--seed', '20261002',
          '--site', W / 'openmm_static_control_20261002_v1/site', '--output', output], 180, cwd=small)
    assert sha(output) == sha(small / 'seed-20261002.json')
    result = {'utc': G.now().isoformat(), 'status': 'ALL_STUDY_FILES_RESTORED_AND_RESTORED_CODE_MATCHED',
              'logical_files_verified': len(manifest['files']), 'logical_bytes_verified': manifest['logical_bytes'],
              'all_study_file_hashes_match': True, 'restored_witness_unit_tests': 7,
              'restored_public_api_calls': 3, 'restored_contexts': 3, 'integration_steps': 0,
              'restored_complete_output_matches_preserved_seed': 20261002,
              'restored_reproducer_output_sha256': sha(output), 'archive_sha256': sha(archive),
              'claim_limit': 'Fresh-directory restoration on the same host using the existing official wheel. No fresh OS/dependency installation, external replication, native reader execution or expanded independent cohort.'}
    with (R / 'RESTORATION_AUDIT.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
