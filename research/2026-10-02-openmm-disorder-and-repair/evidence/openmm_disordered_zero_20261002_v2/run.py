"""Nine bounded, fresh-Context, official Reference cold-start calls."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import time

R = Path(__file__).resolve().parent
W = R.parent
spec = importlib.util.spec_from_file_location('guard', W / 'local_log_integrity_20261002_v1/guard_v2.py')
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)
G.ROOT = R
G.END = dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(name, data):
    with (R / name).open('x', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def main():
    start = time.monotonic()
    pro = json.loads((R / 'protocol.json').read_text(encoding='utf-8'))
    assert (dt.datetime.fromisoformat(pro['overall_deadline_utc']) - G.now()).total_seconds() > 3900
    assert (G.END - G.now()).total_seconds() > 2100
    assert shutil.disk_usage(R).free > 12*1024**3 and G.guard_free() > 5*1024**3
    failed = W / pro['predecessor_failed_attempt']
    failed_receipt = json.loads((failed / 'zero-driver.json').read_text())
    assert failed_receipt['returncode'] == 1 and failed_receipt['finished_utc']
    assert not (failed / 'RESULTS.json').exists()
    previous = W / pro['geometry_source']
    assert json.loads((previous / 'disordered-driver.json').read_text())['returncode'] == 0
    assert json.loads((previous / 'AUDIT.json').read_text())['controls_failed'] == 5
    paths = [R / f for f in ['protocol.json', 'run.py', 'worker.py', 'analyze.py']]
    paths += [previous / ('geometry-' + str(s) + '.json') for s in pro['seeds']]
    paths += [previous / f for f in ['RESULTS.json', 'AUDIT.json']]
    paths += [failed / f for f in ['worker.py', 'zero-driver.json', 's20261002-pcg-small.json', 's20261002-pcg-small.stderr']]
    paths += [W / 'openmm_official_response_challenge_20261002_v1/worker.py',
              W / 'openmm_warm_pair_artifact_20261002_v1/contracts.py', W / 'local_log_integrity_20261002_v1/guard_v2.py']
    hashes = {p.relative_to(W).as_posix(): sha(p) for p in paths}
    save('ADMISSION.json', {'utc': G.now().isoformat(), 'hashes': hashes, 'whole_bound_seconds': 3900,
                            'previous_negative_result_preserved': True, 'python': sys.version})
    jobs = []
    for seed in pro['seeds']:
        for group in pro['groups']:
            for path, digest in hashes.items():
                assert sha(W / path) == digest
            assert time.monotonic() - start < 1680
            name = 's' + str(seed) + '-' + group['name']
            G.run(name, [sys.executable, '-B', R / 'worker.py', str(seed), group['name']], 180, cwd=R)
            jobs.append(name)
            assert sum(p.stat().st_size for p in R.rglob('*') if p.is_file()) < 64*1024**2
    save('COHORT_COMPLETE.json', {'utc': G.now().isoformat(), 'jobs': jobs, 'endpoints': 9, 'contexts': 9, 'source_hashes': hashes})
    G.run('analysis', [sys.executable, '-B', R / 'analyze.py'], 120, cwd=R)


if __name__ == '__main__':
    main()
