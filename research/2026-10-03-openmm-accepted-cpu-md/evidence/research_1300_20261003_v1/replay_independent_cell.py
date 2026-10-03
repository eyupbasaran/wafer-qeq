"""Frozen solver replay of the larger, independently thermalized base cell."""
import ctypes as ct
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path('/run/qeq-openmm-20261003-v2')
spec = json.loads(Path('independent_cell_protocol_v1.json').read_text())
source = json.loads(Path('frame-source.json').read_text())
variant = sys.argv[1]
assert variant in spec['replay']['frozen_methods']
builds = {
    'official-pcg': ('site/OpenMM.libs/lib/plugins', '8681807a6f29d1ac272c1baf4a354dcad778c02c71f12331c052495550dd5df0'),
    'official-cg': ('site/OpenMM.libs/lib/plugins', '8681807a6f29d1ac272c1baf4a354dcad778c02c71f12331c052495550dd5df0'),
    'rescaled-projected': ('cpu-rescaled-build-v1/rescaled-projected', '3aec7a7a7f7e0509817f0e4990ddaf755ad2b60efe3473e2bee6dedf99bd3bc2'),
    'projected-homogeneous': ('cpu-projected-build-v1/projected-homogeneous', '21847426ef315bd38f8b1d1b086f93263cb0a302c6c6cd256fee63aa0a84e63e'),
}
folder, sha = builds[variant]
plugin = ROOT / folder / 'libOpenMMCPU.so'
assert hashlib.sha256(plugin.read_bytes()).hexdigest() == sha
os.environ['OPENMM_PLUGIN_DIR'] = str(plugin.parent)
os.environ['OPENMM_CPU_THREADS'] = '1'
os.environ['QEQ_CPU_THREADS'] = '1'

import numpy as np
from water_support import Water

if variant.startswith('official-'):
    ct.CDLL(str(plugin), mode=ct.RTLD_GLOBAL)
    observer_file = ROOT / 'official-observer-build-v2/official-observer.so'
    assert hashlib.sha256(observer_file.read_bytes()).hexdigest() == '8c2704b18975251b8068d1a01e2ce9d7d2bdcf9d4d0e888d814ef355e4c942e8'
    observer = ct.CDLL(str(observer_file))
    dp, ip = ct.POINTER(ct.c_double), ct.POINTER(ct.c_int)
    observer.official_cpu_gradient.argtypes = [ct.c_void_p, ct.c_int, ct.c_int, dp, dp, ip, ct.c_char_p, ct.c_char_p]
    observer.official_cpu_gradient.restype = ct.c_int

w = Water(8)
start = time.monotonic()
system, force, integrator, context = w.context('CPU', 'cg' if variant == 'official-cg' else 'pcg')
construction = time.monotonic() - start
rows = []
assert [r['step'] for r in source['rows']] == spec['dynamics']['saved_steps']
for frame, record in enumerate(source['rows']):
    file = Path(record['file'])
    assert file.name == f"independent-frame-{record['step']:04d}.npz"
    assert hashlib.sha256(file.read_bytes()).hexdigest() == record['sha256']
    with np.load(file) as raw:
        base = raw['positions']
        base_q = raw['q']
    assert base.shape == (3864, 3) and base_q.shape == (3864,)
    w.positions = np.ascontiguousarray(np.concatenate([
        base + np.array([0, 4*j, 4*h]) for j in range(4) for h in range(4)
    ]))
    oracle = np.tile(base_q, 16)
    start = time.monotonic()
    context.setPositions(w.positions)
    try:
        q = w.charges(force, context)
    except Exception as error:
        row = {'frame': frame, 'step': record['step'], 'returned': False,
               'solve_seconds': time.monotonic()-start, 'error': str(error)}
        rows.append(row)
        with Path('rows.jsonl').open('a') as f:
            f.write(json.dumps(row)+'\n')
        print(json.dumps(row), flush=True)
        break
    elapsed = time.monotonic() - start
    if variant.startswith('official-'):
        native = np.empty(w.ne, dtype=np.float64)
        indices = np.empty(w.ne, dtype=np.int32)
        error, owner = ct.create_string_buffer(1024), ct.create_string_buffer(1024)
        rc = observer.official_cpu_gradient(ct.c_void_p(int(context.this)), w.n, w.ne,
            q.ctypes.data_as(dp), native.ctypes.data_as(dp), indices.ctypes.data_as(ip), error, owner)
        assert rc == 0, error.value
        assert Path(owner.value.decode()).resolve() == plugin.resolve()
        assert q.tobytes() == w.charges(force, context).tobytes()
    else:
        native = np.fromfile(f'native-gradient-{frame:03d}.f32', dtype='<f4').astype(np.float64)
    assert len(native) == w.ne
    mean = math.fsum(native) / w.ne
    nr = math.sqrt(math.fsum((x-mean)**2 for x in native) / w.ne)
    gradient, forces, energy, reference_rms = w.readback(q, 0)
    oracle_gradient, oracle_forces, oracle_energy, oracle_rms = w.readback(oracle, 0)
    assert oracle_rms < 1e-7, ('replicated oracle failed; do not report physical error', oracle_rms)
    total = math.fsum(q[w.elec])
    norm = math.fsum(abs(x) for x in q[w.elec])
    row = {
        'frame': frame, 'step': record['step'], 'returned': True,
        'input_frame_sha256': record['sha256'],
        'native_rms': nr, 'native_rms_over_tau': nr/1e-4,
        'native_pass': nr <= float(np.float32(1e-4)),
        'solve_seconds': elapsed, 'reference_rms': reference_rms,
        'matrix_oracle_rms': oracle_rms,
        'max_charge_error_e': float(np.max(np.abs(q-oracle))),
        'max_force_error_kj_mol_nm': float(np.max(np.abs(forces-oracle_forces))),
        'force_error_rms': float(np.sqrt(np.mean((forces-oracle_forces)**2))),
        'electrostatic_energy_error_kj_mol': energy-oracle_energy,
        'charge_sum_e': total, 'scaled_neutrality': abs(total)/max(1., norm),
        'left_charge_error_per_1200_electrode_cell': (math.fsum(q[w.groups[0]])-math.fsum(oracle[w.groups[0]]))/16,
        'q_sha256': hashlib.sha256(q.tobytes()).hexdigest(),
    }
    np.savez_compressed(f"endpoint-{record['step']:04d}.npz", q=q,
        native_gradient=native, reference_gradient=gradient,
        reference_electrostatic_forces=forces)
    rows.append(row)
    with Path('rows.jsonl').open('a') as f:
        f.write(json.dumps(row)+'\n')
    print(json.dumps(row), flush=True)

with Path('summary.json').open('x') as f:
    json.dump({'variant': variant, 'plugin_sha256': sha, 'cpu_threads': 1, 'pme_threads': 1,
        'electrodes': w.ne, 'particles': w.n, 'base_electrodes': 1200,
        'context_construction_seconds': construction, 'rows': rows,
        'complete_sequence': len(rows) == 6 and all(r.get('returned', False) for r in rows),
        'native_accepted_count': sum(r.get('native_pass', False) for r in rows),
        'oracle_retention': 'Base Matrix q, full geometry and model retained in source frames; full-supercell oracle readback performed for every frame. Oracle force arrays recomputable, not duplicated in each endpoint archive.',
        'timing_boundary': 'setPositions through getCharges; official independent observer excluded; candidate native gate and endpoint trace included',
        'scope': spec['limits']}, f, indent=2)
