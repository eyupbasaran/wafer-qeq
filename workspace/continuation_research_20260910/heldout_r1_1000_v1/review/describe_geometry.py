"""Describe two already audited endpoints; no source process or solver."""
import hashlib
import json
import math
from pathlib import Path
import time
from source_state import parse_states, need

HERE = Path(__file__).resolve().parents[1]
DUMP_SHA = '7c32bd4f090331bb281486832eedf075a0755d9acb214ffe08f17e7db2897699'
AUDIT_SHA = 'afd22c70b8a6eb2763cb8eb1ebec9b5f53fbc67be4016cc8a401b38df2c9f508'


def minimum_image(delta, length):
    return delta - length * math.floor(delta / length + 0.5)


def main():
    start = time.perf_counter()
    # Analytical edge checks: wrap in both directions and half-cell convention.
    need(minimum_image(29.0, 30.0) == -1.0, 'positive wrap')
    need(minimum_image(-29.0, 30.0) == 1.0, 'negative wrap')
    need(minimum_image(15.0, 30.0) == -15.0, 'half-cell convention')
    dump_path = HERE / 'retrieved/run/state.dump'
    audit_path = HERE / 'review/actual-source-v1/result.json'
    dump, audit = dump_path.read_bytes(), audit_path.read_bytes()
    sha = lambda b: hashlib.sha256(b).hexdigest()
    need(sha(dump) == DUMP_SHA and sha(audit) == AUDIT_SHA, 'audited input identity')
    need(json.loads(audit)['status'] == 'PASS_STOCK_MD_R1_1000_BASIC_VIABILITY', 'accepted source')
    first, last = parse_states(dump.decode('utf8'))
    lengths = [hi-lo for lo, hi in first.bounds]
    rows = []
    for tag, a in first.atoms.items():
        b = last.atoms[tag]
        squared = math.fsum(minimum_image(b[k+1]-a[k+1], lengths[k])**2 for k in range(3))
        rows.append((a[0], squared, abs(b[4]-a[4])))
    summaries = {}
    for label, typ in (('all', None), ('oxygen', 1), ('hydrogen', 2)):
        selected = [r for r in rows if typ is None or r[0] == typ]
        summaries[label] = dict(atom_count=len(selected),
            endpoint_minimum_image_rms_displacement_angstrom=math.sqrt(math.fsum(r[1] for r in selected)/len(selected)),
            maximum_endpoint_minimum_image_displacement_angstrom=math.sqrt(max(r[1] for r in selected)),
            maximum_native_MD_charge_change_e=max(r[2] for r in selected))
    result = dict(scope='saved endpoint geometry description only', timesteps=[0, 1000], time_fs=500,
        dump_sha256=DUMP_SHA, audit_sha256=AUDIT_SHA, summaries=summaries,
        caveats=['Atom-weighted minimum-image endpoint displacement, not an unwrapped diffusion statistic.',
                 'Charge differences belong to the stock warm-history MD trajectory, not candidate errors.',
                 'Endpoint differences do not establish statistical independence or equilibrium.'],
        source_runs=0, solver_runs=0, cpu_seconds=time.process_time(),
        active_wall_seconds=time.perf_counter()-start)
    need(sha(dump_path.read_bytes()) == DUMP_SHA and sha(audit_path.read_bytes()) == AUDIT_SHA,
         'input stability')
    out = HERE / 'review/geometry-description-v1'
    out.mkdir()
    with (out/'result.json').open('x', encoding='utf8', newline='\n') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
