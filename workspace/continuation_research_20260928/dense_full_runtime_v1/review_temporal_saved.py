"""Independent saved-data replay; never calls a solver or executes candidate code."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCREEN = ROOT / 'continuation_research_20260928/research_redteam_v1'
DATA = ROOT / 'continuation_research_20260911/warm_start_v1/inputs/evidence-v1'
LINEAR = ROOT / 'continuation_research_20260911/linear_q_v1'
OUT = HERE / 'temporal-review-v1.json'
START = time.monotonic()
SEEN = {}


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)
    if time.monotonic() - START > 110:
        raise TimeoutError('110-second local evidence-only audit bound')


def raw(path, expected=None):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular evidence file')
    data = path.read_bytes()
    pin = hashlib.sha256(data).hexdigest()
    if expected is not None:
        need(pin == expected, 'Exact evidence identity: ' + path.name)
    SEEN[str(path.relative_to(ROOT))] = pin
    return data


def read(path, expected=None):
    return json.loads(raw(path, expected))


def arrays(path, expected=None):
    raw(path, expected)
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k].copy() for k in z.files}


def bit_equal(a, b):
    return a.shape == b.shape and a.dtype == b.dtype and np.array_equal(a.view('u4'), b.view('u4'))


def quality(h, chi, q, ref):
    g = h @ q.astype('f8') + chi.astype('f8')
    g -= np.mean(g, dtype='f8')
    rhs = chi.astype('f8') - np.mean(chi, dtype='f8')
    eta = float(np.linalg.norm(g) / np.linalg.norm(rhs))
    q64 = q.astype('f8')
    l1 = np.sum(np.abs(q64), dtype='f8')
    xi = float(abs(np.sum(q64, dtype='f8')) / l1) if l1 else 0.0
    err = float(np.max(np.abs(q64-ref)))
    return dict(eta=eta, scaled_neutrality=xi, max_charge_error=err,
                joint_pass=bool(eta <= 1e-6 and xi <= 2**-24 and err <= 1e-6))


def main():
    need(not OUT.exists(), 'Fresh review output only')
    result = read(SCREEN / 'screen-result-v1/result.json',
                  '2cb96b918c4cb8a8d24421de0567ae5740e64d0e6215e1ee13d0ce23cd250825')
    raw(SCREEN / 'screen.py', 'c4db35b680a91a6b0ae8e5a5103fa170dbd7e4c85d7a83b3c7a00d82428b1d3e')
    raw(SCREEN / 'SCREEN_PLAN.md', '99a97b126f2ad4fbdf2d84255df89d593ebfca70f00184873f7025785295e8a9')
    candidate = read(SCREEN / 'screen-result-v1/candidate-result.json')
    need(candidate['status'] == 'CANDIDATES_TERMINAL_NO_REFERENCE_READS', 'Separate terminal candidate record')
    sequence = read(DATA / 'solver-sequence.json',
                    '98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b')
    prepared = read(DATA / 'result.json', '2d4bb46381517a74dc7d1187e910792a5b29084532615feedbebffabc90584cb')
    linear = read(LINEAR / 'candidate/evidence-v1/result.json',
                  '423ad70aebe08d381b5f0437d0b5309a74c0f6e181a327f773f4fa5244dc6be1')
    linear_audit = read(LINEAR / 'review/evidence-v1/result.json',
                        '66703a41eca92d5ff1c284a3b8dbe8b525f61089e9d87f6ebca11ff8305864c0')
    need(linear_audit['scientific_gate_pass'] is True and linear_audit['first_invalid_step'] is None,
         'Independently accepted chronological linear control')
    need(linear_audit['candidate_result_sha256'] == SEEN[str((LINEAR/'candidate/evidence-v1/result.json').relative_to(ROOT))],
         'Linear audit joins actual baseline')
    for name, pin in result['source_pins'].items():
        if name not in ('screen', 'plan'):
            raw(LINEAR / 'candidate' / name, pin)
    linear_h = dict(bootstrap=0, evaluation=0)
    for f in linear['frames']:
        step = f['step']
        saved = read(LINEAR / 'candidate/evidence-v1' / f'frame-{step}/result.json', f['result_sha256'])
        need(saved['counts'] == f['counts'], 'Actual baseline per-frame counts')
        h = sum(v for k, v in f['counts'].items() if k.startswith('H32_'))
        linear_h['bootstrap' if step <= 1000 else 'evaluation'] += h
    need(linear_h == dict(bootstrap=203, evaluation=745), 'Paid matching baseline denominators')
    inputs = {}
    for entry, proven in zip(sequence['frames'], prepared['frames']):
        step = entry['step']; folder = DATA / f'frame-{step}'
        meta = read(folder/'solver-only/manifest.json', entry['manifest_sha256'])
        need(proven['step'] == step and proven['manifest_sha256'] == entry['manifest_sha256'], 'Original prepared sequence join')
        frame = read(folder/'result.json', proven['result_sha256'])
        for n, pin in meta['files'].items():
            raw(folder/'solver-only'/n, pin)
        h = sparse.load_npz(folder/'solver-only/h32_csr.npz').astype('f8')
        z = arrays(folder/'solver-only/solver-inputs.npz')
        ref = arrays(folder/'reference/reference-vectors.npz',
                     frame['outputs']['reference/reference-vectors.npz']['sha256'])['q_kkt']
        qref = quality(h, z['chi'], ref, ref)
        need(qref['eta'] <= 1e-11 and qref['scaled_neutrality'] <= 1e-11, 'Independent represented KKT endpoint')
        inputs[step] = h, z['chi'], ref
    reviewed = []
    for arm, terminal in zip(result['arms'], candidate['arms']):
        order = arm['order']; need(order == terminal['order'], 'Same candidate arm')
        history = []; qpins = []; metrics = []; counts = []
        need([f['step'] for f in arm['frames']] == list(range(997, 1017)), 'Complete chronological 20 frames')
        for r, original in zip(arm['frames'], terminal['frames']):
            step = r['step']; folder = SCREEN / 'screen-result-v1' / f'order-{order}'
            saved = read(folder / f'frame-{step}.json')
            need(original == saved, 'Pre-reference candidate metadata unchanged')
            need({k:v for k,v in r.items() if k not in ('quality','accepted_history_prefix')} == saved,
                 'Posthoc adds only acceptance information')
            a = arrays(folder/f'frame-{step}.npz', r['trace_sha256'])
            q = a['screen_final']; incoming = a['screen_initial']
            need(q.dtype == incoming.dtype == np.dtype('f4') and q.shape == incoming.shape == (3000,), 'Exact float32 vector ABI')
            need(np.isfinite(q).all() and np.isfinite(incoming).all(), 'Finite saved charges')
            k = min(order+1, len(history))
            coeff = {0:[],1:[1],2:[2,-1],3:[3,-3,1],4:[4,-6,4,-1]}[k]
            expected = np.zeros(3000, 'f4') if not history else np.multiply(history[-1], np.float32(coeff[0]), dtype='f4')
            for j, c in enumerate(coeff[1:], 1):
                expected = np.add(expected, np.multiply(history[-1-j], np.float32(c), dtype='f4'), dtype='f4')
            need(bit_equal(incoming, expected) and coeff == r['coefficients_newest_first'], 'Independent own-history predictor bit replay')
            need(r['predecessors'] == qpins[-k:] if k else r['predecessors'] == [], 'Only own prior accepted chronological hashes')
            need(hashlib.sha256(incoming.tobytes()).hexdigest() == r['initial_sha256'], 'Incoming vector hash')
            need(hashlib.sha256(q.tobytes()).hexdigest() == r['q_sha256'], 'Returned vector hash')
            need(bit_equal(q, a['last_q']) and bit_equal(q, a['checkpoint_q_after'][-1]) and bit_equal(incoming, a['initial_q_input'][0]), 'Predictor, trace, returned endpoint joins')
            c = r['counts']; updates = c['completed_updates']; checks = c['H32_checkpoint']
            need(c['H32_krylov'] == updates == len(a['step_Hp']) == len(a['step_q_after']), 'All Krylov H counts represented')
            need(checks == len(a['checkpoint_Hq32']) == len(r['checkpoints']) and c['initial_paid_checkpoints'] == 1, 'Every checkpoint H including startup charged')
            need(r['checkpoints'][0]['step'] == 0 and r['checkpoints'][0]['reasons'] == ['INITIAL_PAID_CHECKPOINT'], 'Paid initial checkpoint')
            need(r['H'] == updates + checks, 'Closed total H denominator')
            passing = [(x['eta_online'] <= float(np.float32(5e-7)) and x['xi_online'] <= 2**-24) for x in r['checkpoints']]
            need(not any(passing[:-1]) and passing[-1] and r['stop']['status'] == 'ONLINE_CANDIDATE_RETURNED', 'First passing saved online checkpoint')
            metric = quality(*inputs[step][:2], q, inputs[step][2])
            need(metric['joint_pass'] and r['accepted_history_prefix'] is True, 'All-prefix independent acceptance')
            for key in ('eta','scaled_neutrality','max_charge_error'):
                need(np.isclose(metric[key], r['quality'][key], rtol=1e-8, atol=1e-13), 'Independent endpoint recomputation agrees')
            history.append(q.copy()); qpins.append(dict(step=step, sha256=r['q_sha256']))
            metrics.append(dict(step=step, **metric)); counts.append((step, r['H']))
        boot = sum(h for step,h in counts if step <= 1000); ev = sum(h for step,h in counts if step >= 1001)
        first = dict(counts)[1001]
        need(boot == arm['summary']['bootstrap_H'] and ev == arm['summary']['evaluation_H'], 'Exact group totals')
        need(arm['summary']['native_feasibility_screen_pass'] == (first <= 12), 'Prospective first-frame native cutoff unchanged')
        reviewed.append(dict(order=order, bootstrap_H=boot, evaluation_H=ev, total_H=boot+ev,
                             evaluation_counts=[h for step,h in counts if step>=1001], first_evaluation_H=first,
                             native_feasibility_pass=first<=12, all_endpoints_pass=True, endpoints=metrics))
    for name, pin in list(SEEN.items()):
        need(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == pin, 'Preserved source/evidence unchanged')
    cubic = next(a for a in reviewed if a['order'] == 3)
    out = dict(status='PASS_INDEPENDENT_SAVED_TEMPORAL_HISTORY_ENDPOINT_AND_COUNTS',
               baseline=linear_h, arms=reviewed,
               cubic_evaluation_H_reduction_percent=100*(745-cubic['evaluation_H'])/745,
               cubic_all20_H_reduction_percent=100*(948-cubic['total_H'])/948,
               independent_full_recurrence_replay=False, no_solver_invoked=True,
               reference_access_order_basis='Source inspection of frozen screen; both candidate sequences saved before posthoc reference loop.',
               runtime_access_tracing_performed=False, native_execution=False, performance_claim=False,
               novelty_claim=False, evidence_files=SEEN, wall_seconds=time.monotonic()-START)
    with OUT.open('x', encoding='utf8') as f:
        json.dump(out, f, indent=2, allow_nan=False); f.write('\n')
    print(json.dumps({k:out[k] for k in ('status','cubic_evaluation_H_reduction_percent','cubic_all20_H_reduction_percent','wall_seconds')}))


if __name__ == '__main__':
    main()
