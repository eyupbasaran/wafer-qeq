"""Matched reliable-method timing; endpoint evidence retained outside brackets."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

variant = sys.argv[1]
ROOT = Path('/run/qeq-openmm-20261003-v2')
protocol = json.loads(Path('accepted_timing_protocol_v1.json').read_text())
assert variant in protocol['methods']
build = 'cpu-rescaled-build-v1' if variant == 'rescaled-projected' else 'cpu-projected-build-v1'
plugin = ROOT/build/variant/'libOpenMMCPU.so'
assert hashlib.sha256(plugin.read_bytes()).hexdigest() == protocol['methods'][variant]['plugin_sha256']
os.environ['OPENMM_PLUGIN_DIR'] = str(plugin.parent)
os.environ['OPENMM_CPU_THREADS'] = '1'
os.environ['QEQ_CPU_THREADS'] = '1'

import numpy as np
from water_support import Water

w = Water(8)
t0 = time.monotonic()
system, force, integrator, context = w.context('CPU', 'pcg')
construction = time.monotonic()-t0
rows = []
for frame, step in enumerate([0, 100, 250, 500, 750, 1000]):
    file = Path(f'frame-{step:04d}.npz')
    with np.load(file) as raw:
        base = raw['positions']
    positions = np.ascontiguousarray(np.concatenate([base+np.array([0, 2*j, 2*h]) for j in range(8) for h in range(8)]))
    start = time.monotonic()
    context.setPositions(positions)
    try:
        q = w.charges(force, context)
    except Exception as error:
        rows.append({'frame':frame, 'step':step, 'returned':False, 'error':str(error), 'solve_seconds':time.monotonic()-start})
        break
    elapsed = time.monotonic()-start
    native = np.fromfile(f'native-gradient-{frame:03d}.f32', dtype='<f4').astype(np.float64)
    assert len(native) == w.ne
    mean = math.fsum(native)/w.ne
    rms = math.sqrt(math.fsum((g-mean)**2 for g in native)/w.ne)
    total = math.fsum(q[w.elec])
    norm = math.fsum(abs(x) for x in q[w.elec])
    np.savez_compressed(f'endpoint-{step:04d}.npz', q=q, native_gradient=native)
    row = {'frame':frame, 'step':step, 'returned':True, 'solve_seconds':elapsed,
        'native_rms':rms, 'native_pass':rms <= float(np.float32(1e-4)),
        'scaled_neutrality':abs(total)/max(1., norm),
        'charge_sum_e':total, 'input_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
        'q_sha256':hashlib.sha256(q.tobytes()).hexdigest(),
        'gradient_sha256':hashlib.sha256(native.tobytes()).hexdigest()}
    rows.append(row)
    print(json.dumps(row), flush=True)
summary = {'variant':variant, 'context_construction_seconds':construction, 'rows':rows,
    'complete_and_accepted':len(rows) == 6 and all(r.get('native_pass', False) for r in rows),
    'solve_sequence_seconds':math.fsum(r['solve_seconds'] for r in rows),
    'plugin_sha256':hashlib.sha256(plugin.read_bytes()).hexdigest(),
    'thread_settings':{'cpu':1, 'pme':1}}
with Path('summary.json').open('x') as f:
    json.dump(summary, f, indent=2)
print(json.dumps(summary), flush=True)
