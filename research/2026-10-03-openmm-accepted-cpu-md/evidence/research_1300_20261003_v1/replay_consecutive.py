"""Consecutive shared-frame replay, with frozen methods and native acceptance."""
import ctypes as ct
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path('/run/qeq-openmm-20261003-v2')
variant = sys.argv[1]
spec = json.loads(Path('consecutive_protocol_v1.json').read_text())
assert variant in spec['frozen_methods']
builds = {
    'official-pcg':('site/OpenMM.libs/lib/plugins', '8681807a6f29d1ac272c1baf4a354dcad778c02c71f12331c052495550dd5df0'),
    'official-cg':('site/OpenMM.libs/lib/plugins', '8681807a6f29d1ac272c1baf4a354dcad778c02c71f12331c052495550dd5df0'),
    'rescaled-projected':('cpu-rescaled-build-v1/rescaled-projected', '3aec7a7a7f7e0509817f0e4990ddaf755ad2b60efe3473e2bee6dedf99bd3bc2'),
    'projected-homogeneous':('cpu-projected-build-v1/projected-homogeneous', '21847426ef315bd38f8b1d1b086f93263cb0a302c6c6cd256fee63aa0a84e63e'),
}
folder, sha = builds[variant]
plugin = ROOT/folder/'libOpenMMCPU.so'
assert hashlib.sha256(plugin.read_bytes()).hexdigest() == sha
os.environ['OPENMM_PLUGIN_DIR'] = str(plugin.parent)
os.environ['OPENMM_CPU_THREADS'] = '1'
os.environ['QEQ_CPU_THREADS'] = '1'

import numpy as np
from water_support import Water

source = json.loads(Path('frame-source.json').read_text())
framefile = Path('consecutive-frames.npz')
assert hashlib.sha256(framefile.read_bytes()).hexdigest() == source['frames_file_sha256']
with np.load(framefile) as raw:
    frames = raw['positions']
    oracles = raw['q']
assert frames.shape == (25,966,3) and oracles.shape == (25,966)
if variant.startswith('official-'):
    ct.CDLL(str(plugin), mode=ct.RTLD_GLOBAL)
    observer_file = ROOT/'official-observer-build-v2/official-observer.so'
    assert hashlib.sha256(observer_file.read_bytes()).hexdigest() == '8c2704b18975251b8068d1a01e2ce9d7d2bdcf9d4d0e888d814ef355e4c942e8'
    observer = ct.CDLL(str(observer_file))
    dp, ip = ct.POINTER(ct.c_double), ct.POINTER(ct.c_int)
    observer.official_cpu_gradient.argtypes = [ct.c_void_p,ct.c_int,ct.c_int,dp,dp,ip,ct.c_char_p,ct.c_char_p]
    observer.official_cpu_gradient.restype = ct.c_int
w = Water(8)
start = time.monotonic()
system, force, integrator, context = w.context('CPU', 'cg' if variant == 'official-cg' else 'pcg')
construction = time.monotonic()-start
rows = []
for frame, base in enumerate(frames):
    w.positions = np.ascontiguousarray(np.concatenate([base+np.array([0,2*j,2*h]) for j in range(8) for h in range(8)]))
    start = time.monotonic()
    context.setPositions(w.positions)
    try:
        q = w.charges(force, context)
    except Exception as error:
        rows.append({'frame':frame, 'returned':False, 'solve_seconds':time.monotonic()-start, 'error':str(error)})
        break
    elapsed = time.monotonic()-start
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
    mean = math.fsum(native)/w.ne
    nr = math.sqrt(math.fsum((x-mean)**2 for x in native)/w.ne)
    total = math.fsum(q[w.elec])
    norm = math.fsum(abs(x) for x in q[w.elec])
    oracle = np.tile(oracles[frame], w.copies)
    row = {'frame':frame, 'returned':True, 'native_rms':nr, 'native_rms_over_tau':nr/1e-4,
        'native_pass':nr <= float(np.float32(1e-4)), 'solve_seconds':elapsed,
        'max_charge_error_e':float(np.max(np.abs(q-oracle))), 'charge_sum_e':total,
        'scaled_neutrality':abs(total)/max(1.,norm), 'q_sha256':hashlib.sha256(q.tobytes()).hexdigest()}
    np.savez_compressed(f'endpoint-{frame:02d}.npz', q=q, native_gradient=native)
    if frame in spec['physical_readback_frames']:
        gradient, f, energy, rr = w.readback(q, 0)
        _, rf, re, orr = w.readback(oracle, 0)
        assert orr < 1e-7
        row.update(reference_rms=rr, matrix_oracle_rms=orr,
                   max_force_error_kj_mol_nm=float(np.max(np.abs(f-rf))),
                   force_error_rms=float(np.sqrt(np.mean((f-rf)**2))))
        np.savez_compressed(f'physical-{frame:02d}.npz', reference_gradient=gradient,
                            reference_electrostatic_forces=f, oracle_electrostatic_forces=rf)
    rows.append(row)
    with Path('rows.jsonl').open('a') as f:
        f.write(json.dumps(row)+'\n')
    print(json.dumps(row), flush=True)
with Path('summary.json').open('x') as f:
    json.dump({'variant':variant, 'plugin_sha256':sha, 'source_frames_sha256':source['frames_file_sha256'],
        'context_construction_seconds':construction, 'rows':rows,
        'complete_25_frame_sequence':len(rows) == 25 and all(r.get('returned', False) for r in rows),
        'native_accepted_count':sum(r.get('native_pass', False) for r in rows),
        'timing_boundary':'setPositions through getCharges; official independent observer excluded; candidate native gate and endpoint trace included'}, f, indent=2)
