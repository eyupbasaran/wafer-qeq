"""Bounded same-host qualification against already saved full charge words."""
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
G.END = dt.datetime.fromisoformat('2026-10-02T08:15:00+00:00')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    assert (G.END - G.now()).total_seconds() > 900 and G.guard_free() > 5*1024**3
    assert (dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00') - G.now()).total_seconds() > 2880
    evidence = json.loads((W / 'openmm_disordered_zero_20261002_v2/RESULTS.json').read_text())
    paths = [R / n for n in ['reproduce.py', 'test_witness.py', 'requirements.txt', 'README.md', 'qualify.py']]
    hashes = {p.name: sha(p) for p in paths}
    with (R / 'ADMISSION.json').open('x', encoding='utf-8') as f:
        json.dump({'utc': G.now().isoformat(), 'hashes': hashes,
                   'scope': 'Same-host artifact qualification only; nine calls in nine Contexts at exposed geometries, not new independent evidence.',
                   'bounds_seconds': {'tests_and_three_processes_and_comparison': 600, 'preservation': 180, 'publication': 1800, 'closure': 300}}, f, indent=2)
    G.run('unit-tests', [sys.executable, '-B', R / 'test_witness.py'], 30, cwd=R)
    checked = []
    for seed in [20261002, 91357, 271828]:
        assert all(sha(R / name) == digest for name, digest in hashes.items())
        output = R / ('seed-' + str(seed) + '.json')
        G.run('reproduce-' + str(seed), [sys.executable, '-B', R / 'reproduce.py', '--seed', str(seed),
              '--site', W / 'openmm_static_control_20261002_v1/site', '--output', output], 180, cwd=R)
        value = json.loads(output.read_text())
        assert value['version'] == '8.6.1' and value['contexts'] == value['charge_solver_calls'] == 3 and value['integration_steps'] == 0
        for group in value['groups']:
            old = next(c for c in evidence['cases'] if c['seed'] == seed and c['group'] == group['group'])
            assert group['charge_words_sha256'] == old['charge_words_sha256']
            assert group['finding']['verdict'] == old['witness']['verdict']
        checked.append({'seed': seed, 'full_vector_hashes_match': True, 'output_sha256': sha(output)})
    result = {'utc': G.now().isoformat(), 'same_host_qualification_passed': True, 'processes': 3,
              'contexts': 9, 'charge_calls': 9, 'unit_tests': 7, 'all_nine_full_vector_hashes_match': True,
              'records': checked, 'external_reproduction': False, 'local_compiler_required_by_reproducer': False,
              'scope': 'Existing official wheel on the same Windows host. Not an installation test or independent-host reproduction.'}
    with (R / 'QUALIFICATION.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
