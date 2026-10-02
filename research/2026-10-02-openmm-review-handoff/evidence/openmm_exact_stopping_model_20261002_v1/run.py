"""Bounded one-attempt explanatory check with all stdout/stderr preserved."""
import datetime as dt
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from exact_model import diag, fixture, serial, solve

ROOT = Path(__file__).resolve().parent


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    start = dt.datetime.now(dt.timezone.utc)
    assert start < dt.datetime.fromisoformat('2026-10-02T08:55:00+00:00')
    assert not (ROOT/'ADMISSION.json').exists(), 'Do not repeat an uncertain run'
    protocol = json.loads((ROOT/'PROTOCOL.json').read_text())
    assert sha(ROOT.parent/protocol['source_file']) == protocol['source_sha256']
    hashes = {name: sha(ROOT/name) for name in ['PROTOCOL.json','exact_model.py','test_model.py','run.py']}
    with (ROOT/'ADMISSION.json').open('x', encoding='utf-8') as f:
        json.dump({'actual_start_utc': start.isoformat(), 'preexecution_hashes': hashes,
                   'bounds_seconds': 60, 'scope': 'Tiny exact arithmetic, no OpenMM/MD/native/VM'}, f, indent=2)
    clock = time.monotonic()
    with (ROOT/'unit-tests.stdout').open('xb') as out, (ROOT/'unit-tests.stderr').open('xb') as err:
        p = subprocess.run([sys.executable, '-B', str(ROOT/'test_model.py')], cwd=ROOT,
                           stdout=out, stderr=err, timeout=45)
    with (ROOT/'TEST_RECEIPT.json').open('x', encoding='utf-8') as f:
        json.dump({'returncode': p.returncode, 'seconds': time.monotonic()-clock,
                   'stdout_sha256': sha(ROOT/'unit-tests.stdout'), 'stderr_sha256': sha(ROOT/'unit-tests.stderr')}, f, indent=2)
    assert p.returncode == 0, 'Preserve the failed test; no silent repair'
    cases = []
    for name, values, v, w in [
        ('uniform_normalized', [1]*4, ['-.03','-.03','.03','.03'], [F(1,4)]*4),
        ('nonuniform_normalized', [1,2,3,4], ['-.02','-.01','.01','.02'], [F(12,25),F(6,25),F(4,25),F(3,25)]),
        ('unpreconditioned_small_curvature', [F(1,10)]*4, ['-.03','-.03','.03','.03'], [F(1)]*4)]:
        a, target = diag(values), list(map(F, v))
        cases.append({'name': name, 'A': a, 'target': target, 'weights': w, 'tau': F(1,100),
                      'unsafe': solve(a, target, w, F(1,100), True),
                      'guarded': solve(a, target, w, F(1,100), False)})
    invariance = []
    for seed in range(8):
        a, v, w = fixture(seed)
        rows = [{'scale': s, 'result': solve(a, v, [s*x for x in w], F(0), False)}
                for s in [F(1,64),F(1),F(64)]]
        invariance.append({'seed': seed, 'A': a, 'target': v, 'weights': w, 'scales': rows})
    result = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'unit_tests': 9,
              'constructed_counterexamples': cases, 'invariance_fixtures': invariance,
              'openmm_calls': 0, 'md_steps': 0,
              'scope': 'Exact model explanations; not new library endpoints, chemistry samples, formal code verification, or a production repair.'}
    with (ROOT/'RESULTS.json').open('x', encoding='utf-8') as f:
        json.dump(serial(result), f, indent=2)
    print(json.dumps({'utc': result['utc'], 'unit_tests':9, 'counterexamples':3,
                      'invariance_fixtures':8, 'results_sha256':sha(ROOT/'RESULTS.json'),
                      'runtime_seconds':time.monotonic()-clock, 'new_OpenMM_endpoints':0}))


if __name__ == '__main__':
    main()
