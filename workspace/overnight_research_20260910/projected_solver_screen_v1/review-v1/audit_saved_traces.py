"""Independent read-only audit of saved projected-PCG trajectories, no solver rerun."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.sparse import load_npz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKSPACE = ROOT.parent.parent
SOURCE = WORKSPACE / 'water3000_source_qualification_20260909/v1'
OLD = ROOT.parent / 'exact_source_solver_screen_v1'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for part in iter(lambda: stream.read(1048576), b''):
            h.update(part)
    return h.hexdigest()


def require(value, message):
    if not value:
        raise AssertionError(message)


def centered(a):
    a = np.asarray(a)
    if a.ndim == 1:
        return a - math.fsum(a) / len(a)
    return a - np.array([math.fsum(row) / len(row) for row in a])[:, None]


def close(actual, expected, name, absolute=2e-13, relative=2e-13):
    a, b = np.asarray(actual), np.asarray(expected)
    require(a.shape == b.shape and np.isfinite(a).all() and np.isfinite(b).all(), name + ' shape/finite')
    require(np.allclose(a, b, atol=absolute, rtol=relative), name + ' differs; max=' + str(np.max(np.abs(a - b))))
    return float(np.max(np.abs(a - b))) if a.size else 0.


def main():
    expected_source = {
        SOURCE / 'validation-v1/source_hessian_csr.npz': '7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236',
        SOURCE / 'validation-v1/source_vectors.npz': '48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49',
        SOURCE / 'reference-audit-v1/reference_vectors.npz': '2752b5f70a18ee55aeed15096abf47f8050326cdc5d1a8b8e561f7207c8093ed',
        ROOT / 'projected_screen.py': '702936234159b0dc7738f3f280528ee2afa04045df115730f73361768ff7c913',
        ROOT / 'evidence-v1/batch.json': '79e6b2bb0f08db0ef7cbbfebed4a67d7763cd2e41fc7843a38bafd4a75399ed8',
        ROOT / 'analysis-v1/result.json': 'cc64b56ee8ee829b9a90359315ba308988a03bd760711a6dd7096e3bf382f5eb',
        OLD / 'preflight-v1/permutations.npz': 'b49ccdd6745ff641146f200263993689e3f591d4a7c2133fadc3928305501d23',
    }
    for path, expected in expected_source.items():
        require(sha(path) == expected, 'Source identity: ' + str(path))
    h = load_npz(SOURCE / 'validation-v1/source_hessian_csr.npz').tocsr()
    with np.load(SOURCE / 'validation-v1/source_vectors.npz', allow_pickle=False) as z:
        chi = z['raw_atom_values'][:, 0]
    with np.load(SOURCE / 'reference-audit-v1/reference_vectors.npz', allow_pickle=False) as z:
        reference = z['q_kkt']
    with np.load(OLD / 'preflight-v1/permutations.npz', allow_pickle=False) as z:
        permutations = dict(z)
    batch = json.loads((ROOT / 'evidence-v1/batch.json').read_text())
    analysis = json.loads((ROOT / 'analysis-v1/result.json').read_text())
    require(batch['status'] == 'PASS_ALL_8' and len(batch['cases']) == 8, 'Eight complete cases')
    require(h.shape == (3000, 3000) and h.nnz == 1259866, 'Exact full-source shape')
    require((h - h.T).nnz == 0, 'Exact source symmetry')
    denominator = np.linalg.norm(centered(chi))
    records = []
    for case in batch['cases']:
        folder = ROOT / 'evidence-v1' / case['name']
        require(sha(folder / 'result.json') == case['result_sha256'], 'Case JSON hash')
        result = json.loads((folder / 'result.json').read_text())
        require(result['status'] == 'PASS' and result['performance_result'] is None, 'Case pass scope')
        require(sha(folder / 'vectors.npz') == result['vectors_sha256'], 'Saved trace hash')
        with np.load(folder / 'vectors.npz', allow_pickle=False) as z:
            v = dict(z)
        k = result['iterations']
        perm = v['permutation']
        require(np.array_equal(perm, permutations[result['ordering']]), 'Frozen permutation')
        require(np.array_equal(np.sort(perm), np.arange(3000)), 'Complete bijection')
        hp = h[perm][:, perm].tocsr()
        for name in ['q', 'r']:
            require(v[name].shape == (k + 1, 3000), name + ' trace extent')
        for name in ['p', 'Hp', 'PHp', 'z']:
            require(v[name].shape == (k, 3000), name + ' trace extent')
        require(v['alpha'].shape == (k,) and v['beta'].shape == (k - 1,), 'Scalar trace extent')
        require(np.array_equal(v['q'][0], np.zeros(3000)), 'Neutral zero start')
        close(v['r'][0], -centered(chi[perm]), 'Initial projected residual')
        # Independent direct dense inverses are only 1x1 or 6x6 local blocks.
        # No iterative or global direct solve is called.
        block = result['block_size']
        if block == 1:
            def apply(a):
                return a / hp.diagonal()
            local_minimum = float(hp.diagonal().min())
        else:
            blocks = np.array([hp[i:i + block, i:i + block].toarray() for i in range(0, 3000, block)])
            local_minimum = float(np.linalg.eigvalsh(blocks).min())
            inv = np.linalg.inv(blocks)
            def apply(a):
                a = np.asarray(a)
                return np.einsum('bij,...bj->...bi', inv, a.reshape(a.shape[:-1] + (-1, block))).reshape(a.shape)
        require(local_minimum > 0, 'Small-block positive eigenvalues')
        w = apply(np.ones(3000))
        d = math.fsum(w)
        close(v['constraint_w'], w, 'Independent constraint w')
        close(v['constraint_d'], np.asarray(d), 'Independent constraint d')
        br = apply(v['r'][:-1])
        z_expected = br - np.array([math.fsum(row) / d for row in br])[:, None] * w
        z_gap = close(v['z'], z_expected, 'Independent constrained block action')
        # Source products of all saved search vectors; no new search direction is advanced.
        hp_expected = (hp @ v['p'].T).T
        hp_gap = close(v['Hp'], hp_expected, 'Source H times saved p')
        close(v['PHp'], centered(v['Hp']), 'Explicit operator projection')
        rho = np.array([float(np.dot(rr, zz)) for rr, zz in zip(v['r'][:-1], v['z'])])
        curvature = np.array([float(np.dot(pp, vv)) for pp, vv in zip(v['p'], v['PHp'])])
        require(np.all(rho > 0) and np.all(curvature > 0), 'Observed positive constrained curvature')
        close(v['rho'], rho, 'rho', absolute=1e-24)
        close(v['pPHp'], curvature, 'pPHp', absolute=1e-24)
        close(v['pHp'], np.array([float(np.dot(p, a)) for p, a in zip(v['p'], v['Hp'])]), 'pHp', absolute=1e-24)
        close(v['p_norm2'], np.sum(v['p'] ** 2, axis=1), 'p norm', absolute=1e-24)
        close(v['alpha'], rho / curvature, 'alpha')
        close(v['beta'], rho[1:] / rho[:-1], 'beta')
        close(v['p'][0], v['z'][0], 'Initial p')
        close(v['p'][1:], v['z'][1:] + v['beta'][:, None] * v['p'][:-1], 'Search recurrence')
        close(v['q'][1:], v['q'][:-1] + v['alpha'][:, None] * v['p'], 'Charge recurrence')
        close(v['r'][1:], v['r'][:-1] - v['alpha'][:, None] * v['PHp'], 'Residual recurrence')
        eta = np.linalg.norm(v['r'], axis=1) / denominator
        close(v['recursive_eta'], eta, 'Recursive eta', absolute=1e-24)
        require(np.all(eta[:-1] > result['eta_target']) and eta[-1] <= result['eta_target'], 'First recursive stopping event')
        # Every saved charge iterate is checked against the canonical projected residual.
        true_residual_trace = -centered((hp @ v['q'].T).T + chi[perm])
        gaps = np.linalg.norm(true_residual_trace - v['r'], axis=1) / denominator
        require(float(gaps.max()) < 1e-12, 'True residual gap across full trace')
        sums = {name: np.array([math.fsum(row) for row in v[name]]) for name in ['q', 'r', 'p', 'z']}
        for name, values in sums.items():
            close(v[name + '_sum'], values, name + ' sum', absolute=1e-24)
            require(np.max(np.abs(values)) < 1e-10, name + ' numerical feasibility')
        q = np.empty(3000)
        q[perm] = v['q'][-1]
        close(v['solution_original_order'], q, 'Output unpermutation', absolute=0, relative=0)
        close(v['last_q_permuted'], v['q'][-1], 'Final saved charge', absolute=0, relative=0)
        raw = h @ q + chi
        true = centered(raw)
        close(v['raw_gradient_original_order'], raw, 'Canonical raw gradient', absolute=0, relative=0)
        close(v['true_stationarity_original_order'], true, 'Canonical stationarity', absolute=0, relative=0)
        close(v['reference_charge_error_original_order'], q - reference, 'Canonical reference error', absolute=0, relative=0)
        true_eta = float(np.linalg.norm(true) / denominator)
        q_error = float(np.max(np.abs(q - reference)))
        close(np.asarray(result['true_eta']), np.asarray(true_eta), 'Reported true eta', absolute=1e-24)
        close(np.asarray(result['q_error_reference_max_abs']), np.asarray(q_error), 'Reported q error', absolute=1e-24)
        require(true_eta <= result['eta_target'] and abs(math.fsum(q)) <= 1e-10, 'Canonical endpoint gate')
        counts = result['counts']
        expected_counts = {'initial_H_applications': 0, 'krylov_H_applications': k, 'true_check_H_applications': 1,
                           'initial_orthogonal_projections': 1, 'operator_output_projections': k,
                           'q_reprojections': 0, 'r_reprojections': 0, 'p_reprojections': 0, 'residual_replacements': 0,
                           'preconditioner_base_setup_actions': 1, 'constrained_preconditioner_actions': k,
                           'constraint_sums_setup': 1, 'constraint_sums_recurrence': k, 'completed_updates': k,
                           'true_stationarity_projections': 1, 'true_denominator_projections': 1, 'total_H_applications': k + 1}
        require(counts == expected_counts, 'Exact operation accounting')
        row = next(x for x in analysis['rows'] if x['ordering'] == result['ordering'] and x['block_size'] == block and x['numeric_tolerance_label'] == result['eta_target'])
        require(row['projected_iterations'] == k and row['projected_true_eta'] == true_eta and row['projected_q_error_max_abs'] == q_error, 'Comparison row direct values')
        require(row['projected_error_no_larger_on_both_endpoint_metrics'] and true_eta < row['dual_true_eta'] and q_error < row['dual_q_error_max_abs'], 'Comparison endpoint dominance as reported')
        records.append({'name': case['name'], 'updates': k, 'true_eta': true_eta, 'q_error_max_abs': q_error,
                        'maximum_full_trace_residual_gap_relative': float(gaps.max()),
                        'maximum_constraint_action_absolute_gap': z_gap, 'maximum_saved_Hp_absolute_gap': hp_gap,
                        'maximum_charge_sum_abs': float(np.max(np.abs(sums['q']))),
                        'maximum_search_sum_abs': float(np.max(np.abs(sums['p']))),
                        'source_products_for_audit_only': 2 * k + 2,
                        'result_sha256': sha(folder / 'result.json'), 'vectors_sha256': sha(folder / 'vectors.npz')})
    output = {'status': 'PASS_INDEPENDENT_SAVED_TRACE_AUDIT', 'cases': records,
              'source_hashes': {str(p): value for p, value in expected_source.items()},
              'scope': 'Saved vectors and recurrences only; no solver rerun. Independent source SpMVs and <=6x6 inverse checks are validation overhead, not measured solver work.',
              'caveats': ['One source initial configuration; FP64 CPU only.', 'Positive encountered curvatures and local block tests are not a global SPD certificate.',
                          'Direct and auxiliary endpoints use different stopping metrics; no matched-policy or device latency claim.',
                          'Block-6 preconditioning is not implemented by the present r3 device kernel.'],
              'audit_script_sha256': sha(Path(__file__))}
    with (HERE / 'result.json').open('x') as f:
        json.dump(output, f, indent=2, allow_nan=False)
    print(json.dumps({'status': output['status'], 'cases': len(records), 'updates': [x['updates'] for x in records]}))


if __name__ == '__main__':
    main()
