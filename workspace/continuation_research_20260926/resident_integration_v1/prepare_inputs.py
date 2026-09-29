"""Cold chi/B input preparation only. Never loads a solution or reference."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
PLAN = WINDOW / 'operator_source_v1/geometric_cold_screen_v2/plan.json'
PLAN_SHA = '944a3f6cb459473d1676c99eadf22b5961fb94ea6e78aa7fd9545f5bf317b8d2'


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def archive(raw):
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        return {k: z[k].copy() for k in z.files}


def compose(method, permutation, inverse):
    need(set(method) == {'chi', 'B', 'w'}, 'Only original method inputs')
    n = permutation.size
    need(permutation.dtype == inverse.dtype == np.dtype('<i8') and inverse.shape == (n,) and
         np.array_equal(np.sort(permutation), np.arange(n)) and
         np.array_equal(inverse[permutation], np.arange(n)), 'Bijection and inverse')
    for key, a in method.items():
        need(a.shape == (n,) and a.dtype == np.dtype('<f4'), 'Original FP32 vector ' + key)
        u = a.view('u4'); magnitude = u & 0x7fffffff
        need(np.all((u & 0x7f800000) != 0x7f800000) and
             np.all((magnitude == 0) | (magnitude >= 0x00800000)), 'Regular method input')
    need(np.array_equal(method['B'].view('u4'), method['w'].view('u4')) and
         np.all(method['B'] > 0), 'Exact positive B=w; no recalculation')
    need(n % 3 == 0, 'Three rows per owner')
    chi = method['chi'][permutation]
    b = method['B'][permutation]
    need(np.array_equal(chi[inverse].view('u4'), method['chi'].view('u4')) and
         np.array_equal(b[inverse].view('u4'), method['B'].view('u4')), 'All bits round-trip')
    return np.concatenate((chi.reshape(-1, 3), b.reshape(-1, 3)), axis=1).view('<u4')


def run(output):
    output = Path(output).resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh direct input namespace')
    raw_plan = PLAN.read_bytes()
    need(ident(raw_plan)['sha256'] == PLAN_SHA, 'Exact qualified geometric method plan')
    plan = json.loads(raw_plan)
    raws = {}
    for name in ('solver-inputs.npz', 'initialization.npz'):
        pin = plan['inputs'][name]
        raw = Path(pin['path']).read_bytes()
        need(ident(raw) == {k: pin[k] for k in ('bytes', 'sha256')}, 'Pinned input ' + name)
        raws[name] = raw
    method = archive(raws['solver-inputs.npz'])
    init = archive(raws['initialization.npz'])
    p, inverse = init['permutation_new_to_old'], init['permutation_old_to_new']
    need(p.shape == (3000,), 'Fixed geometry')
    words = compose(method, p, inverse).reshape(25, 40, 6)
    output.mkdir()
    with (output / 'inputs.npz').open('xb') as f:
        np.savez_compressed(f, pilot_input_bits=words)
    raw = (output / 'inputs.npz').read_bytes()
    decoded = archive(raw)
    need(set(decoded) == {'pilot_input_bits'} and np.array_equal(decoded['pilot_input_bits'], words), 'Closed input-only artifact')
    manifest = dict(status='PASS_COLD_METHOD_INPUT_PREPARATION_ONLY', shape=[25, 40, 6],
        words=6000, artifact=ident(raw), array_sha256=ident(words.tobytes())['sha256'],
        source_plan=ident(raw_plan), source_inputs={k: ident(v) for k, v in raws.items()},
        source=ident(Path(__file__).read_bytes()), fields=['chi[3]', 'B[3]'],
        cold_q_zero_in_source=True, saved_solution_used=False, reference_read=False,
        matrix_H2D=False, native_execution=False, correctness_of_solver_proven=False)
    for name, original in raws.items():
        need(Path(plan['inputs'][name]['path']).read_bytes() == original, 'Original input unchanged')
    with (output / 'manifest.json').open('x', encoding='utf8') as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    run(p.parse_args().output)
