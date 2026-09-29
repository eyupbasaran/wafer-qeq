"""Read-only isolation of frame999 raw zero/nonzero disagreements; no H products."""
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'validation'))
import qualify_window as q
from source_history import OBSERVATIONS
from source_state import parse_states


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    start = time.perf_counter()
    output = Path(__file__).resolve().parent/'evidence-v1'
    output.mkdir()
    root = BASE/'retrieved'
    wanted = {
        root/'exporter/waferqeq_1_999.wqeq': 'a755eca7b32df974a335de40013ae6350e16518982bd6f59685b694f899e495f',
        BASE/'validation/evidence-v1/frame-999/validation.json': 'e997734958d23f106f05672d8fa75a3d6d8c0cd6a9b000db3df29815e374ce41',
    }
    inventory = json.loads((root/'manifest.json').read_bytes())
    for name in ('stock/state.dump', 'inputs/qeq_ff.water'):
        wanted[root/name] = inventory[name]['sha256']
    for path, expected in wanted.items():
        q.need(digest(path) == expected, 'input identity '+str(path))
    q.source_pins()
    states = {s.timestep: s for s in parse_states((root/'stock/state.dump').read_text(), 3000, OBSERVATIONS)}
    parameters = q.kernel.forcefield_parameters((root/'inputs/qeq_ff.water').read_text())
    guard = q.Guard(output, 50, origin=start)
    frame = q.sv.parse_export(root/'exporter/waferqeq_1_999.wqeq')
    matrix, cv, pairs, metrics = q.reconstruct_state(states[999], parameters, guard.check)
    q.need(np.array_equal(frame.edge_rows, pairs['edge_rows']), 'exact raw pair rows')
    mismatch = np.flatnonzero((frame.edge_values == 0) != (pairs['values'] == 0))
    records = []
    for k in mismatch:
        records.append(dict(raw_index=int(k), atom_ids=frame.ids[frame.edge_rows[k]].tolist(),
            source_displacement=frame.edge_displacements[k].tolist(),
            independent_displacement=pairs['displacements'][k].tolist(),
            distance=float(pairs['distances'][k]),
            source_coefficient=float(frame.edge_values[k]),
            independent_coefficient=float(pairs['values'][k]),
            absolute_difference=float(abs(frame.edge_values[k]-pairs['values'][k]))))
    guard.check(force=True)
    for path, expected in wanted.items():
        q.need(digest(path) == expected, 'input postcheck '+str(path))
    result = dict(status='DIAGNOSTIC_COMPLETED', input_sha256={str(k):v for k,v in wanted.items()},
        mismatching_pairs=records, raw_pairs=len(frame.edge_values),
        source_exact_zero_pairs=int(np.count_nonzero(frame.edge_values == 0)),
        independent_exact_zero_pairs=int(np.count_nonzero(pairs['values'] == 0)),
        raw_coefficient_max_difference=float(np.max(abs(frame.edge_values-pairs['values']))),
        existing_coefficient_tolerance=q.sv.MATRIX_ATOL, H_applications=0,
        interpretation='Diagnostic only; does not replace the preserved failed qualification.',
        resource_seconds=dict(wall=time.perf_counter()-start, cpu=time.process_time()))
    q.save(output/'result.json', result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
