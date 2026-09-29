"""Independent saved-endpoint check. No factorization or CG trajectory is run."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[key] = '1'
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
INPUT = Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
PINS = {
    'inputs/h32_csr.npz': '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421',
    'inputs/solver-inputs.npz': '6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331',
    'inputs/permutation.npz': '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182',
    'audit_inputs/reference.npz': 'c4982c3643fa4061200017bdbf6db91b1015471e859d7a692711acef0fcba8e9',
}
SOURCE = '326daa62b8876cb271c4b6b66a083c1c9f14e9deeab3f232f7febe38bab0c5a4'
PLAN = 'e7020b2715b10b1287c8a57cfd837893df60014452575ad86a71224123067de7'
RESULT = '941dd469921869cec209c19b1bd75a8785d2b870dc11e9f92df7a5667a22beca'
WATCHDOG = '7a9d033dc86bd2c1c82cc50b1276669e83d960fcf748c6b0a6cea8fc96a9c945'
CASES = [('jacobi', 1, 'identity')] + [(f'block{b}-{order}', b, order)
         for b in (3, 12, 48) for order in ('identity', 'seed0')]

def need(ok, message):
    if not bool(ok):
        raise ValueError(message)

def identity(path):
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

def project(v):
    return v - math.fsum(map(float, v)) / len(v)

def norm(v):
    return math.sqrt(math.fsum(float(x) * float(x) for x in v))

def quality(h, chi, q, reference):
    eta = norm(project(h @ q + chi)) / norm(project(chi))
    total = math.fsum(map(float, q))
    l1 = math.fsum(float(abs(x)) for x in q)
    xi = abs(total) / l1 if l1 else 0.0
    error = float(np.max(np.abs(q - reference)))
    return dict(projected_relative_residual=eta, charge_max_abs_error=error,
                charge_sum=total, scaled_neutrality=xi,
                old_absolute_neutrality_pass=abs(total) <= 1e-10,
                offline_joint_pass=bool(eta <= 1e-6 and error <= 1e-6 and xi <= 2**-24))

def audit():
    paths = [INPUT / name for name in PINS] + [HERE / 'screen.py', HERE / 'PLAN.md',
             HERE / 'capture-v1/result.json', HERE / 'result-v1/result.json',
             HERE / 'result-v1/intent.json', Path(__file__)]
    paths += [HERE / f'result-v1/{name}.{ext}' for name, _, _ in CASES for ext in ('json', 'npz')]
    before = {str(p): identity(p) for p in paths}
    for name, sha in PINS.items():
        need(before[str(INPUT/name)]['sha256'] == sha, 'Pinned input ' + name)
    for name, sha in [('screen.py', SOURCE), ('PLAN.md', PLAN),
                      ('result-v1/result.json', RESULT), ('capture-v1/result.json', WATCHDOG)]:
        need(before[str(HERE/name)]['sha256'] == sha, 'Pinned evidence ' + name)
    read = lambda name: json.loads((HERE/name).read_text(encoding='utf8'))
    result, intent, capture = (read(p) for p in ('result-v1/result.json', 'result-v1/intent.json', 'capture-v1/result.json'))
    need(capture['passed'] is True and capture['returncode'] == 0 and capture['known_terminated'] is True
         and capture['processes'] == 1 and capture['limit_seconds'] == 120, 'Completed bounded child')
    need(result['status'] == 'PASS_FIXED_HOST_FP64_SCREEN' and result['case_count'] == 7, 'Complete result')
    need(intent['cases'] == [list(c) for c in CASES] and intent['pins'] == PINS, 'Prospective cases/inputs')
    need(intent['source'] == result['source'] == before[str(HERE/'screen.py')]
         and intent['plan'] == result['plan'] == before[str(HERE/'PLAN.md')], 'Frozen source and plan')
    h = sparse.load_npz(INPUT/'inputs/h32_csr.npz').astype(np.float64)
    need(h.shape == (3000, 3000) and h.nnz == 1259670 and (h-h.T).nnz == 0, 'Whole symmetric H32')
    with np.load(INPUT/'inputs/solver-inputs.npz', allow_pickle=False) as z:
        chi = z['chi'].astype(np.float64)
    with np.load(INPUT/'audit_inputs/reference.npz', allow_pickle=False) as z:
        reference, kkt = z['q_reference'].copy(), z['kkt_reference'].copy()
    reference_eta = norm(np.r_[h@reference+chi+kkt[-1], math.fsum(map(float, reference))]) / norm(chi)
    need(reference_eta < 1e-11, 'Reference KKT equation')
    checked = []
    for index, (name, size, order) in enumerate(CASES):
        record = read(f'result-v1/{name}.json')
        need((record['name'], record['block_size'], record['order']) == (name, size, order), 'Case identity')
        need(record['vector'] == before[str(HERE/f'result-v1/{name}.npz')], 'Saved vector identity')
        with np.load(HERE/f'result-v1/{name}.npz', allow_pickle=False) as z:
            need(z.files == ['q'], 'Only final q')
            q = z['q'].copy()
        need(q.dtype == np.float64 and q.shape == (3000,) and np.isfinite(q).all(), 'Finite FP64 endpoint')
        actual = quality(h, chi, q, reference)
        need(actual == record['endpoint'], 'Independent endpoint agreement')
        steps = record['trace']; k = record['updates']
        need(len(steps) == k == record['algorithm_Hp'] == record['diagnostic_Hq'] <= 200, 'Reported counts')
        need([x['step'] for x in steps] == list(range(1, k+1)), 'Complete scalar trace')
        need(all(x['rho'] > 0 and x['curvature'] > 0 for x in steps), 'Visited positive curvature')
        need(all(x['eta_true'] > 5e-7 for x in steps[:-1]) and steps[-1]['eta_true'] <= 5e-7,
             'First reported true-residual return')
        need(steps[-1]['eta_true'] == actual['projected_relative_residual'], 'Terminal true residual')
        coefficient_count = sum(min(size, 3000-i)**2 for i in range(0, 3000, size))
        need(record['setup']['stored_dense_coefficients'] == coefficient_count, 'Dense block census')
        summary = dict(name=name, updates=k, update_reduction_fraction=1-k/45,
                       accepted=actual['offline_joint_pass'], eta=actual['projected_relative_residual'],
                       charge=actual['charge_max_abs_error'], coefficients=coefficient_count)
        need(summary == result['summary'][index], 'Published summary binding')
        checked.append(dict(**summary, scaled_neutrality=actual['scaled_neutrality']))
    need({str(p): identity(p) for p in paths} == before, 'All inputs/evidence unchanged')
    return dict(status='PASS_SEVEN_SAVED_ENDPOINTS_AND_REPORTED_LEDGER_AUDITED', cases=checked,
                independently_recomputed_endpoints=7, reference_kkt_relative_residual=reference_eta,
                scientific_solves_executed=0, factorizations_executed=0, recurrence_replayed=False,
                recurrence_limitation='Only scalar traces and final q were preserved; no independent full recurrence replay.',
                native_claim=False, input_files=before)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); need(not args.output.exists(), 'Exclusive audit output')
    result = audit()
    with args.output.open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False); f.write('\n')
    print(json.dumps({k: result[k] for k in ('status', 'independently_recomputed_endpoints', 'scientific_solves_executed')}))
