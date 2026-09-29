"""Saved ordinary-PCG traces and represented QEq reconstruction audit; no solve."""
import collections
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
from scipy.sparse import load_npz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SHARED = ROOT.parent / 'fp32_projected_stability_v1'


def main():
    import hashlib
    def sha(path):
        h = hashlib.sha256()
        with Path(path).open('rb') as f:
            for block in iter(lambda: f.read(1048576), b''):
                h.update(block)
        return h.hexdigest()
    def require(ok, message):
        if not ok:
            raise ValueError(message)
    helperpath = SHARED / 'review-v1/audit_saved.py'
    require(sha(helperpath) == '7e59a49eeed0f046c8f96f3e84a898ac0cd7d99421c27b7d0ac99fd4feb072a5', 'Prior independent helpers')
    spec = importlib.util.spec_from_file_location('independent_rounded_trace_helpers', helperpath)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    bits, apply_B, center = helper.bit_equal, helper.base_action, helper.center64
    require(sha(SHARED / 'review-v1/result.json') == '32cac97dab bbe0024cfe352268fdceb9c5e027f6cc bfbf82c0126ac496ad9d70'.replace(' ', ''), 'Prior source/preconditioner/reference audit')
    prior = json.loads((SHARED / 'review-v1/result.json').read_text())
    require(prior['status'] == 'PASS_INDEPENDENT_FP32_EVIDENCE_AUDIT', 'Prior source audit success')
    for path, pin in prior['pins'].items():
        require(sha(path) == pin, 'Shared source unchanged')
    require(sha(ROOT / 'dual_control.py') == '8009f59fdd82bcdef9aa39ac121fc1a069a6d35b1072ef4f3948061e94121354', 'Frozen dual source')
    require(sha(ROOT / 'PLAN.md') == '3d5c0096c1e025be9f6c51af0ec0b6fee79b131880ed82a10255dd8e945c9605', 'Frozen dual plan')
    H = load_npz(SHARED / 'preparation-v1/h32_csr.npz').tocsr()
    A = H.astype(float)
    with np.load(SHARED / 'preparation-v1/arrays.npz', allow_pickle=False) as z:
        preparation = dict(z)
    chi = preparation['chi32']
    batch = json.loads((ROOT / 'evidence-v1/batch.json').read_text())
    analysis = json.loads((ROOT / 'analysis-v1/result.json').read_text())
    require(batch['status'] == 'FIXED_24_CASE_BATCH_COMPLETE' and len(batch['cases']) == 24, 'Complete fixed24 case inventory')
    require(analysis['batch_sha256'] == sha(ROOT / 'evidence-v1/batch.json') and analysis['pairs_sha256'] == sha(ROOT / 'analysis-v1/pairs.npz'), 'Analysis ancestry')
    endpoints, cases, saved = {}, [], {}
    for case in batch['cases']:
        folder = ROOT / 'evidence-v1' / case['name']
        require(sha(folder / 'result.json') == case['result_sha256'], 'Scalar record identity')
        record = json.loads((folder / 'result.json').read_text())
        require(sha(folder / 'vectors.npz') == record['vectors_sha256'], 'Scalar trace identity')
        with np.load(folder / 'vectors.npz', allow_pickle=False) as z:
            v = dict(z)
        kind, arm, rhs = record['preconditioner'], record['scalar_arm'], record['rhs']
        R = np.float32 if arm == 'fp32' else np.float64
        def total(x):
            return np.sum(np.ascontiguousarray(x, dtype=R), dtype=R)
        def dot(a, b):
            return total(np.multiply(np.asarray(a, dtype=R), np.asarray(b, dtype=R), dtype=R))
        def div(a, b):
            return np.divide(R(a), R(b), dtype=R)
        B = preparation['B_' + kind]
        perm = preparation['identity' if kind == 'jacobi' else 'strength6_permutation']
        bits(v['B32'], B, 'Shared rounded preconditioner')
        require(np.array_equal(v['permutation'], perm), 'Shared grouping')
        b = np.negative(chi, dtype=np.float32) if rhs == 's' else np.full(3000, -1., dtype=np.float32)
        bits(v['rhs32'], b, 'Exact real auxiliary RHS signs')
        k = record['iterations']
        require(v['x'].shape == v['r'].shape == (k + 1, 3000), 'Complete iterate trace extent')
        require(all(v[name].shape == (k, 3000) and v[name].dtype == np.dtype('f4') for name in ['p', 'Hp', 'z']), 'Vector operation trace extent')
        require(all(v[name].dtype == np.dtype(R) for name in ['rho', 'alpha', 'beta', 'pHp', 'recursive_eta']), 'Scalar arm dtype')
        bits(v['x'][0], np.zeros(3000, dtype=np.float32), 'Zero initial solution')
        bits(v['r'][0], b, 'Initial residual')
        denominator = np.sqrt(dot(b, b), dtype=R)
        bits(v['denominator'], np.asarray(denominator), 'Recursive denominator')
        for i in range(k):
            bits(v['Hp'][i], H @ v['p'][i], 'Source product of saved direction')
            bits(v['z'][i], apply_B(B, perm, v['r'][i]), 'Fixed inverse action')
            rho = dot(v['r'][i], v['z'][i])
            php = dot(v['p'][i], v['Hp'][i])
            bits(v['rho'][i], np.asarray(rho), 'rho')
            bits(v['pHp'][i], np.asarray(php), 'Curvature')
            require(rho > 0 and php > 0, 'All attempted positive curvatures')
            bits(v['alpha'][i], np.asarray(div(rho, php)), 'Alpha')
            bits(v['x'][i + 1], np.add(v['x'][i], np.multiply(np.float32(v['alpha'][i]), v['p'][i], dtype=np.float32), dtype=np.float32), 'Solution update')
            bits(v['r'][i + 1], np.subtract(v['r'][i], np.multiply(np.float32(v['alpha'][i]), v['Hp'][i], dtype=np.float32), dtype=np.float32), 'Residual update')
        bits(v['p'][0], v['z'][0], 'Initial direction')
        require(len(v['beta']) == k - 1, 'Beta extent')
        for i in range(k - 1):
            bits(v['beta'][i], np.asarray(div(v['rho'][i + 1], v['rho'][i])), 'Beta')
            bits(v['p'][i + 1], np.add(v['z'][i + 1], np.multiply(np.float32(v['beta'][i]), v['p'][i], dtype=np.float32), dtype=np.float32), 'Direction update')
        eta = np.array([div(np.sqrt(dot(r, r), dtype=R), denominator) for r in v['r']], dtype=R)
        bits(v['recursive_eta'], eta, 'Recursive relative RHS residual')
        require(np.all(eta[:-1] > record['relative_rhs_target']) and eta[-1] <= record['relative_rhs_target'], 'First recursive target crossing')
        bits(v['solution'], v['x'][-1], 'Last saved solution')
        x = v['solution']
        true_r = b.astype(float) - A @ x.astype(float)
        bits(v['true_residual'], true_r, 'Canonical true RHS residual')
        rel = float(np.linalg.norm(true_r) / np.linalg.norm(b.astype(float)))
        require(rel == record['true_relative_residual'], 'Reported true RHS ratio')
        require(record['status'] == ('VERIFIED_TRUE_RHS_TARGET' if rel <= record['relative_rhs_target'] else 'RECURSIVE_TARGET_TRUE_RHS_FAIL'), 'Honest scalar classification')
        require(record['counts'] == {'completed_updates': k, 'initial_H_applications': 0, 'krylov_H_applications': k,
                                    'inverse_actions': k, 'true_residual_H_applications': 1, 'recurrence_projections': 0,
                                    'residual_replacements': 0, 'restarts': 0}, 'Exact scalar operation count')
        endpoints[case['name']] = x
        saved[case['name']] = record
        cases.append({'name': case['name'], 'iterations': k, 'status': record['status'], 'true_relative_rhs_residual': rel})
    pairs = []
    with np.load(ROOT / 'analysis-v1/pairs.npz', allow_pickle=False) as pair_arrays:
        expected_keys = set()
        for pair in analysis['pairs']:
            names = pair['scalar_terminal_case_names']
            s, t = [endpoints[name] for name in names]
            R = np.float32 if pair['scalar_arm'] == 'fp32' else np.float64
            ss = np.sum(np.ascontiguousarray(s, dtype=R), dtype=R)
            tt = np.sum(np.ascontiguousarray(t, dtype=R), dtype=R)
            u = np.divide(ss, tt, dtype=R)
            u32 = np.float32(u)
            q = np.subtract(s, np.multiply(u32, t, dtype=np.float32), dtype=np.float32)
            prefix = names[0][:-1] + 'pair'  # Replace the terminal s label only.
            for suffix, value in [('_q', q), ('_u_R', np.asarray(u)), ('_u32', np.asarray(u32))]:
                expected_keys.add(prefix + suffix)
                bits(pair_arrays[prefix + suffix], value, 'Exact represented reconstruction ' + suffix)
            raw = A @ q.astype(float) + chi.astype(float)
            gradient = center(raw)
            for suffix, value in [('_true_stationarity', gradient), ('_raw_gradient', raw)]:
                expected_keys.add(prefix + suffix)
                bits(pair_arrays[prefix + suffix], value, 'Canonical pair vector ' + suffix)
            eta = float(np.linalg.norm(gradient) / np.linalg.norm(center(chi)))
            drift = abs(math.fsum(q.astype(float)))
            error = float(np.max(np.abs(q.astype(float) - preparation['q_reference_h32'])))
            require(pair['true_eta'] == eta and pair['charge_sum_abs'] == drift and pair['charge_error_max_abs'] == error, 'Canonical pair metrics')
            require(pair['u_R'] == float(u) and pair['u32'] == float(u32) and pair['represented_sum_s'] == float(ss) and pair['represented_sum_t'] == float(tt), 'Represented ratio and sums')
            ratio = abs(float(tt)) / math.fsum(np.abs(t.astype(float)))
            require(ratio == pair['denominator_to_absolute_sum_ratio'] and pair['denominator_cancellation_flag'] == (ratio <= 1e-6), 'Cancellation diagnostic')
            require(pair['pair_status'] == 'BOTH_RECURSIVE_ENDPOINTS' and pair['scalar_statuses'] == [saved[name]['status'] for name in names], 'Pair retains auxiliary statuses')
            require(pair['iterations_s_t'] == [saved[name]['iterations'] for name in names] and pair['scalar_krylov_H_products'] == sum(saved[name]['iterations'] for name in names), 'Pair work counts')
            require(pair['q_eta_target_diagnostic'] == (eta <= pair['numeric_target_label']), 'Pair target diagnostic, not stopping rule')
            pairs.append({'preconditioner': pair['preconditioner'], 'scalar_arm': pair['scalar_arm'], 'target_label': pair['numeric_target_label'],
                          'true_eta': eta, 'charge_sum_abs': drift, 'charge_error_h32_max_abs': error,
                          'denominator_cancellation_ratio': ratio, 'iterations_s_t': pair['iterations_s_t']})
        require(set(pair_arrays.files) == expected_keys and len(pairs) == 12, 'All60 pair arrays')
    histogram = dict(collections.Counter(case['status'] for case in cases))
    require(histogram == {'VERIFIED_TRUE_RHS_TARGET': 12, 'RECURSIVE_TARGET_TRUE_RHS_FAIL': 12}, 'Actual scalar status counts')
    result = {'status': 'PASS_INDEPENDENT_DUAL_FP32_TRACE_AND_PAIR_AUDIT', 'scalar_status_counts': histogram, 'cases': cases, 'pairs': pairs,
              'cases_with_breakdown_or_cap': 0, 'source_products_recomputed_from_saved_directions_only': sum(x['iterations'] for x in cases),
              'analysis_source_sha256': sha(ROOT / 'dual_control.py'), 'batch_sha256': sha(ROOT / 'evidence-v1/batch.json'),
              'pair_bundle_sha256': sha(ROOT / 'analysis-v1/pairs.npz'), 'review_script_sha256': sha(Path(__file__)),
              'scope': 'Read-only trace and endpoint validation with independent primitives; no solver rerun.',
              'caveats': ['The dual control avoids the projected baseline breakdown/cap here, but retains true-residual gaps at tight labels.',
                          'Scalar auxiliary targets, pair stationarity and charge accuracy differ; no physical acceptance or matched-accuracy runtime claim.',
                          'FP64 scalar path is a host diagnostic, not a claim of cheap/native device support.',
                          'Single initial matrix; no generality or compiler/runtime performance result.']}
    with (HERE / 'result.json').open('x') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({'status': result['status'], 'scalar_statuses': histogram, 'pairs': len(pairs)}))


if __name__ == '__main__':
    main()
