"""Frozen six-frame accepted-solution timing for matched zero-work variants."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path('/run/qeq-openmm-20261003-v2')
BUILD = ROOT/'cpu-zero-work-build-v1'
variant = sys.argv[1]
assert variant in ['baseline', 'direct-zero', 'all-zero']
metadata = json.loads((BUILD/'build.json').read_text())
method = metadata['methods'][variant]
plugins = Path(method['plugin_directory'])
assert plugins.resolve() == (BUILD/'plugins'/variant).resolve()
for name, key in [('libOpenMMCPU.so','cpu_sha256'),('libOpenMMPME.so','pme_sha256')]:
    assert hashlib.sha256((plugins/name).read_bytes()).hexdigest() == method[key]
os.environ['OPENMM_PLUGIN_DIR'] = str(plugins)
os.environ['OPENMM_CPU_THREADS'] = '1'
os.environ['QEQ_CPU_THREADS'] = '1'

import numpy as np
from water_support import Water

w = Water(8)
start = time.monotonic()
system, force, integrator, context = w.context('CPU', 'pcg')
construction = time.monotonic()-start
rows = []
for frame, step in enumerate([0, 100, 250, 500, 750, 1000]):
    file = Path(f'frame-{step:04d}.npz')
    with np.load(file) as raw:
        base = raw['positions']
    positions = np.ascontiguousarray(np.concatenate([
        base+np.array([0,2*j,2*h]) for j in range(8) for h in range(8)]))
    start = time.monotonic()
    context.setPositions(positions)
    try:
        q = w.charges(force, context)
    except Exception as error:
        rows.append({'frame':frame,'step':step,'returned':False,'error':str(error),
                     'solve_seconds':time.monotonic()-start})
        break
    elapsed = time.monotonic()-start
    native = np.fromfile(f'native-gradient-{frame:03d}.f32', dtype='<f4').astype(np.float64)
    assert len(native) == w.ne
    mean = math.fsum(native)/w.ne
    rms = math.sqrt(math.fsum((x-mean)**2 for x in native)/w.ne)
    total = math.fsum(q[w.elec])
    norm = math.fsum(abs(x) for x in q[w.elec])
    np.savez_compressed(f'endpoint-{step:04d}.npz', q=q, native_gradient=native)
    row = {'frame':frame,'step':step,'returned':True,'native_rms':rms,
        'native_pass':rms <= float(np.float32(1e-4)), 'solve_seconds':elapsed,
        'charge_sum_e':total, 'scaled_neutrality':abs(total)/max(1.,norm),
        'input_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
        'q_sha256':hashlib.sha256(q.tobytes()).hexdigest(),
        'gradient_sha256':hashlib.sha256(native.tobytes()).hexdigest()}
    rows.append(row)
    print(json.dumps(row), flush=True)
    with Path('rows.jsonl').open('a') as f:
        f.write(json.dumps(row)+'\n')
summary = {'variant':variant,'methods_build':method,'rows':rows,
    'context_construction_seconds':construction,
    'solve_sequence_seconds':math.fsum(r['solve_seconds'] for r in rows),
    'complete_and_accepted':len(rows)==6 and all(r.get('native_pass',False) for r in rows),
    'thread_settings':{'cpu':1,'pme':1},
    'boundary':'setPositions through getCharges return, including identical diagnostic endpoint readback and own true gates; excludes context construction and endpoint compression',
    'scope':'Same six correlated application frames. Engineering zero-contribution optimization, not a new solver, physical model, or production qualification.'}
with Path('summary.json').open('x') as f:
    json.dump(summary, f, indent=2)
print(json.dumps(summary), flush=True)
