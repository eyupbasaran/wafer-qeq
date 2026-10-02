"""Freeze seeded geometry before all solves, then execute nine bounded groups."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import shutil
import struct
import sys
import time

R = Path(__file__).resolve().parent
W = R.parent
spec = importlib.util.spec_from_file_location('guard_v2', W / 'local_log_integrity_20261002_v1/guard_v2.py')
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)
G.ROOT = R
G.END = dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    with (R / name).open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2)


def main():
    start = time.monotonic()
    pro = json.loads((R / 'protocol.json').read_text(encoding='utf-8'))
    deadline = dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')
    assert (deadline - G.now()).total_seconds() > 5100
    assert (G.END - G.now()).total_seconds() > 3300
    assert shutil.disk_usage(R).free > 12*1024**3 and G.guard_free() > 5*1024**3
    paths = [R / name for name in ['protocol.json', 'run.py', 'worker.py', 'analyze.py']]
    paths += [W / 'openmm_official_response_challenge_20261002_v1/worker.py',
              W / 'openmm_warm_pair_artifact_20261002_v1/contracts.py', W / 'local_log_integrity_20261002_v1/guard_v2.py']
    hashes = {p.relative_to(W).as_posix(): sha(p) for p in paths}
    write('ADMISSION.json', {'utc': G.now().isoformat(), 'whole_bound_seconds': 5100,
                            'hashes': hashes, 'no_new_native_compilation': True, 'python': sys.version})
    geometry_hashes = {}
    for seed in pro['seeds']:
        generator = random.Random(seed)
        positions = []
        displacements = []
        for plane in range(2):
            for i in range(pro['n']):
                for j in range(pro['n']):
                    base = [(i+.5)*.288, (j+.5)*.288, 2+(plane-.5)*.288]
                    shifts = [generator.uniform(-.03*.288, .03*.288) for _ in range(3)]
                    positions.append([x+d for x, d in zip(base, shifts)])
                    displacements.extend(abs(x-y) for x, y in zip(positions[-1], base))
        flat = [x for position in positions for x in position]
        name = 'geometry-' + str(seed) + '.json'
        write(name, {'seed': seed, 'positions_nm': positions, 'maximum_coordinate_displacement_nm': max(displacements),
                     'position_words_sha256': hashlib.sha256(struct.pack('<60000d', *flat)).hexdigest()})
        geometry_hashes[name] = sha(R / name)
    write('GEOMETRIES_FROZEN.json', {'utc': G.now().isoformat(), 'before_any_solver': True, 'hashes': geometry_hashes})
    jobs = []
    for seed in pro['seeds']:
        for group in pro['groups']:
            for path, digest in hashes.items():
                assert sha(W / path) == digest
            for name, digest in geometry_hashes.items():
                assert sha(R / name) == digest
            assert time.monotonic() - start < 2820
            name = 's' + str(seed) + '-' + group
            G.run(name, [sys.executable, '-B', R / 'worker.py', str(seed), group], 300, cwd=R)
            jobs.append(name)
            assert sum(p.stat().st_size for p in R.rglob('*') if p.is_file()) < 256 * 1024**2
    write('COHORT_COMPLETE.json', {'utc': G.now().isoformat(), 'jobs': jobs, 'charge_solver_calls': 15, 'contexts': 9,
                                 'geometry_hashes': geometry_hashes, 'source_hashes': hashes})
    G.run('analysis', [sys.executable, '-B', R / 'analyze.py'], 180, cwd=R)


if __name__ == '__main__':
    main()
