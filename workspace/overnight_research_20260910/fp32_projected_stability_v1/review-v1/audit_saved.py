"""Independent frozen FP32-case evidence and recurrence audit; no iterative solve."""
import collections
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.sparse import load_npz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCE = ROOT.parent.parent / 'water3000_source_qualification_20260909/v1'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def bit_equal(a, b, message):
    a, b = np.asarray(a), np.asarray(b)
    require(a.shape == b.shape and a.dtype == b.dtype and np.array_equal(a.view('u' + str(a.itemsize)), b.view('u' + str(b.itemsize))), message)


def center64(a):
    return np.asarray(a, dtype=np.float64) - math.fsum(a) / len(a)


def base_action(B, perm, r):
    if B.ndim == 1:
        return np.multiply(B, r, dtype=np.float32)
    x = r[perm].reshape(-1, 6)
    y = np.zeros_like(x)
    for col in range(6):
        y = np.add(y, np.multiply(B[:, :, col], x[:, col, None], dtype=np.float32), dtype=np.float32)
    output = np.empty_like(r)
    output[perm] = y.ravel()
    return output


def main():
    pins = {ROOT / 'fp32_screen.py': '5a114af6b3ab8922e0e63828dd06308b507e2db0a267a3f75a57c69fbdeb3f2c',
            ROOT / 'PLAN.md': 'f044fc9059dde56f4c28bd87b82bdb72806e544301a0aa388fbc3163622fc831',
            ROOT / 'preparation-v1/result.json': '97ef3d3e3b2031d24da677e7a76dd144f0f84a9c6c7a67b23726b108f901c9c1',
            ROOT / 'preparation-v1/h32_csr.npz': '824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7',
            ROOT / 'preparation-v1/arrays.npz': 'fedcad89360869545834ecddb446490e1d069d6984b32f96868bbaa918b56c36',
            SOURCE / 'validation-v1/source_hessian_csr.npz': '7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236',
            SOURCE / 'validation-v1/source_vectors.npz': '48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49',
            ROOT.parent / 'water_spmv_v1/host/evidence-v1/arrays.npz': '33b104fa435d8c75d1be2eefd0adda7bb722a86aab8e8a5d5139fa990c5c39a9'}
    for path, pin in pins.items():
        require(sha(path) == pin, 'Pinned source: ' + str(path))
    H = load_npz(ROOT / 'preparation-v1/h32_csr.npz').tocsr()
    source = load_npz(SOURCE / 'validation-v1/source_hessian_csr.npz').tocsr()
    A = H.astype(np.float64)
    require(H.dtype == np.dtype('f4') and H.shape == (3000, 3000) and H.nnz == 1259866, 'Source dimension and dtype')
    require(np.array_equal(H.indices, source.indices) and np.array_equal(H.indptr, source.indptr), 'Exact source CSR order')
    bit_equal(H.data, source.data.astype(np.float32), 'All once-cast source coefficient bits')
    with np.load(ROOT / 'preparation-v1/arrays.npz', allow_pickle=False) as z:
        prep = dict(z)
    with np.load(SOURCE / 'validation-v1/source_vectors.npz', allow_pickle=False) as z:
        chi64 = z['raw_atom_values'][:, 0]
    chi = prep['chi32']
    bit_equal(chi, chi64.astype(np.float32), 'Source chi32 bits')
    with np.load(ROOT.parent / 'water_spmv_v1/host/evidence-v1/arrays.npz', allow_pickle=False) as z:
        count = 0
        for owner in range(1000):
            lo, hi = H.indptr[3 * owner], H.indptr[3 * owner + 3]
            bit_equal(z['input_csr_value_bits'][owner, :hi - lo], H.data[lo:hi].view(np.uint32), 'Device coefficient bits')
            require(np.array_equal(z['input_csr_rowptr'][owner], H.indptr[3 * owner:3 * owner + 4] - lo), 'Device row pointers')
            col = H.indices[lo:hi]
            owned = np.arange(3 * owner, 3 * owner + 3)
            halo = np.unique(col[(col < owned[0]) | (col > owned[-1])])
            both = np.r_[owned, halo]
            packed = z['input_csr_slot_packed'][owner]
            slots = np.column_stack((packed & 65535, packed >> 16)).ravel()[:hi - lo]
            require(np.all(slots < len(both)) and np.array_equal(both[slots], col), 'Device canonical source columns')
            count += len(col)
    qref = prep['q_reference_h32']
    aux = prep['aux_reference_h32']
    raw_ref = A @ qref + chi.astype(np.float64)
    den_true = float(np.linalg.norm(center64(chi)))
    eta_ref = float(np.linalg.norm(center64(raw_ref)) / den_true)
    require(eta_ref <= 1e-11 and abs(math.fsum(qref)) <= 1e-10, 'H32 KKT reference stationarity and feasibility')
    kkt_residual = raw_ref + float(prep['lambda_reference_h32'])
    require(np.max(np.abs(kkt_residual)) < 1e-10, 'H32 KKT unprojected residual')
    rhs = np.column_stack((-chi.astype(float), -np.ones(3000)))
    require(np.all(np.linalg.norm(rhs - A @ aux, axis=0) / np.linalg.norm(rhs, axis=0) < 1e-11), 'Independent auxiliary residual recheck')
    reconstructed = aux[:, 0] - math.fsum(aux[:, 0]) / math.fsum(aux[:, 1]) * aux[:, 1]
    require(np.max(np.abs(reconstructed - qref)) < 1e-10 and np.array_equal(reconstructed, prep['q_aux_reference_h32']), 'Auxiliary/KKT charge agreement')
    inverse_checks = {}
    for kind in ['jacobi', 'strength6']:
        B = prep['B_' + kind]
        perm = prep['identity' if kind == 'jacobi' else 'strength6_permutation']
        require(np.array_equal(np.sort(perm), np.arange(3000)), 'Preconditioner permutation cover')
        if kind == 'jacobi':
            bit_equal(B, (1 / H.diagonal().astype(float)).astype(np.float32), 'Frozen Jacobi bits')
            inverse_gap = 0.
        else:
            require(np.array_equal(B, B.swapaxes(1, 2)) and np.linalg.eigvalsh(B.astype(float)).min() > 0, 'Stored inverse symmetry and local numerical positivity')
            blocks = np.array([A[perm[i:i + 6]][:, perm[i:i + 6]].toarray() for i in range(0, 3000, 6)])
            require(np.linalg.eigvalsh(blocks).min() > 0, 'Source local block positivity')
            independently_inverted = np.linalg.inv(blocks)
            inverse_gap = float(np.max(np.abs(B.astype(float) - independently_inverted)))
            require(np.allclose(B.astype(float), independently_inverted, rtol=1e-6, atol=2e-8), 'Independent tiny-block inverse check')
        bit_equal(prep['w_' + kind], base_action(B, perm, np.ones(3000, dtype=np.float32)), 'Frozen w32 exact action')
        inverse_checks[kind] = {'independent_inverse_max_abs_difference': inverse_gap}
    batch = json.loads((ROOT / 'evidence-v1/batch.json').read_text())
    require(batch['preparation_sha256'] == pins[ROOT / 'preparation-v1/result.json'] and len(batch['cases']) == 12, 'Twelve frozen cases')
    records = []
    for case in batch['cases']:
        folder = ROOT / 'evidence-v1' / case['name']
        require(sha(folder / 'result.json') == case['result_sha256'], 'Case record pin')
        result = json.loads((folder / 'result.json').read_text())
        require(sha(folder / 'vectors.npz') == result['vectors_sha256'], 'Case trace pin')
        with np.load(folder / 'vectors.npz', allow_pickle=False) as z:
            v = dict(z)
        k = result['iterations']
        kind, arm = result['preconditioner'], result['scalar_arm']
        R = np.float32 if arm == 'fp32' else np.float64
        B, w, perm = v['B32'], v['w32'], v['permutation']
        bit_equal(B, prep['B_' + kind], 'Shared stored B32 bits')
        bit_equal(w, prep['w_' + kind], 'Shared stored w32 bits')
        require(np.array_equal(perm, prep['identity' if kind == 'jacobi' else 'strength6_permutation']), 'Shared permutation')
        def total(x):
            return np.sum(np.ascontiguousarray(x, dtype=R), dtype=R)
        def dot(x, y):
            return total(np.multiply(np.asarray(x, dtype=R), np.asarray(y, dtype=R), dtype=R))
        def divide(x, y):
            return np.divide(R(x), R(y), dtype=R)
        def project(x):
            return np.subtract(x, np.float32(divide(total(x), 3000)), dtype=np.float32)
        d = total(w)
        bit_equal(v['d'], np.asarray(d), 'Stored scalar-path constraint denominator')
        r0 = np.negative(project(chi), dtype=np.float32)
        denominator = np.sqrt(dot(r0, r0), dtype=R)
        bit_equal(v['denominator'], np.asarray(denominator), 'Recursive norm denominator')
        require(v['q'].shape == v['r'].shape == (k + 1, 3000), 'Completed iterate count')
        bit_equal(v['q'][0], np.zeros(3000, dtype=np.float32), 'Zero initial charge')
        bit_equal(v['r'][0], r0, 'Initial rounded projected residual')
        for name in ['q', 'r', 'p', 'Hp', 'PHp', 'z']:
            require(v[name].dtype == np.dtype('f4') and np.isfinite(v[name]).all(), 'FP32 finite stored vector ' + name)
        for name in ['rho', 'alpha', 'beta', 'pHp', 'pPHp', 'recursive_eta']:
            require(v[name].dtype == np.dtype(R), 'Scalar dtype ' + name)
        for j, p in enumerate(v['p']):
            bit_equal(v['Hp'][j], H @ p, 'Canonical CSR source product of saved p')
            bit_equal(v['pHp'][j], np.asarray(dot(p, v['Hp'][j])), 'Represented pHp')
            if j < len(v['PHp']):
                bit_equal(v['PHp'][j], project(v['Hp'][j]), 'Rounded operator projection')
                bit_equal(v['pPHp'][j], np.asarray(dot(p, v['PHp'][j])), 'Represented pPHp')
        for j, z in enumerate(v['z']):
            y = base_action(B, perm, v['r'][j])
            expected_z = np.subtract(y, np.multiply(w, np.float32(divide(total(y), d)), dtype=np.float32), dtype=np.float32)
            bit_equal(z, expected_z, 'Fixed rounded constrained inverse action')
            bit_equal(v['rho'][j], np.asarray(dot(v['r'][j], z)), 'Represented rho')
        bit_equal(v['p'][0], v['z'][0], 'Initial search')
        for j in range(k):
            bit_equal(v['alpha'][j], np.asarray(divide(v['rho'][j], v['pPHp'][j])), 'Alpha calculation')
            bit_equal(v['q'][j + 1], np.add(v['q'][j], np.multiply(np.float32(v['alpha'][j]), v['p'][j], dtype=np.float32), dtype=np.float32), 'FP32 charge update')
            bit_equal(v['r'][j + 1], np.subtract(v['r'][j], np.multiply(np.float32(v['alpha'][j]), v['PHp'][j], dtype=np.float32), dtype=np.float32), 'FP32 residual update')
        for j, beta in enumerate(v['beta']):
            bit_equal(beta, np.asarray(divide(v['rho'][j + 1], v['rho'][j])), 'Beta calculation')
            bit_equal(v['p'][j + 1], np.add(v['z'][j + 1], np.multiply(np.float32(beta), v['p'][j], dtype=np.float32), dtype=np.float32), 'FP32 search update')
        recursive = np.array([divide(np.sqrt(dot(r, r), dtype=R), denominator) for r in v['r']], dtype=R)
        bit_equal(v['recursive_eta'], recursive, 'Represented recursive eta trace')
        bit_equal(v['solution'], v['q'][-1], 'Last completed solution')
        q = v['solution'].astype(float)
        raw = A @ q + chi.astype(float)
        true = center64(raw)
        bit_equal(v['canonical_raw_gradient'], raw, 'Canonical terminal gradient')
        bit_equal(v['canonical_true_stationarity'], true, 'Canonical terminal stationarity')
        bit_equal(v['reference_charge_error'], q - qref, 'Reference error vector')
        eta = float(np.linalg.norm(true) / den_true)
        charge = abs(math.fsum(q))
        require(eta == result['true_eta'] and charge == result['charge_sum_abs'], 'Terminal result metrics')
        require(float(np.max(np.abs(q - qref))) == result['charge_error_max_abs'], 'Charge error metric')
        target = result['eta_target']
        if result['status'] in ['VERIFIED_TRUE_STATIONARITY_TARGET', 'RECURSIVE_TARGET_TRUE_ETA_FAIL']:
            require(np.all(recursive[:-1] > target) and recursive[-1] <= target, 'First recursive crossing')
            require((eta <= target) == (result['status'] == 'VERIFIED_TRUE_STATIONARITY_TARGET'), 'Independent true-stationarity classification')
        elif result['status'] == 'ITERATION_CAP':
            require(k == 500 and np.all(recursive > target), 'Fixed cap classification')
        else:
            require(result['status'] == 'NUMERICAL_BREAKDOWN' and len(v['alpha']) == k, 'Last completed update preserved')
            if 'p^T P H p' in result['exception']:
                require(len(v['p']) == k + 1 and np.all(v['pPHp'][:-1] > 0) and v['pPHp'][-1] <= 0,
                        'Failed attempted curvature step preserved')
            elif 'r^T C r' in result['exception']:
                require(len(v['p']) == k and len(v['z']) == k + 1 and np.all(v['rho'][:-1] > 0) and v['rho'][-1] <= 0,
                        'Failed post-update constrained action preserved')
            else:
                raise ValueError('Unreviewed numerical breakdown reason')
        counts = result['counts']
        require(counts['krylov_H_applications'] == len(v['Hp']) and counts['operator_output_projections'] == len(v['PHp']) and counts['constrained_preconditioner_actions'] == len(v['z']) and counts['constraint_recurrence_sums'] == len(v['z']) and counts['completed_updates'] == k and counts['true_check_H_applications'] == 1, 'Count ledger including failed step')
        require(all(counts[x] == 0 for x in ['initial_H_applications', 'q_reprojections', 'r_reprojections', 'p_reprojections', 'residual_replacements']), 'No hidden repair recorded')
        max_q_sum = max(abs(math.fsum(row.astype(float))) for row in v['q'])
        max_p_sum = max(abs(math.fsum(row.astype(float))) for row in v['p'])
        gap = float(np.linalg.norm(v['r'][-1].astype(float) + true) / den_true)
        require(gap == result['recursive_true_residual_gap_relative'], 'Final residual gap')
        records.append({'name': case['name'], 'status': result['status'], 'updates': k, 'attempted_H_products': len(v['Hp']),
                        'true_eta': eta, 'recursive_eta': float(recursive[-1]), 'charge_sum_abs': charge,
                        'max_trace_charge_sum_abs': max_q_sum, 'max_trace_search_sum_abs': max_p_sum,
                        'charge_error_h32_max_abs': result['charge_error_max_abs'], 'final_residual_gap': gap})
    histogram = dict(collections.Counter(x['status'] for x in records))
    require(histogram == {'VERIFIED_TRUE_STATIONARITY_TARGET': 4, 'RECURSIVE_TARGET_TRUE_ETA_FAIL': 4, 'NUMERICAL_BREAKDOWN': 3, 'ITERATION_CAP': 1}, 'Expected honest classification counts')
    result = {'status': 'PASS_INDEPENDENT_FP32_EVIDENCE_AUDIT', 'numerical_case_statuses': histogram,
              'source_device_coefficients_and_columns_checked': count, 'source_h32_reference_eta': eta_ref,
              'q_h32_vs_h64_reference_max_abs': float(np.max(np.abs(qref - prep['q_reference_h64']))),
              'preconditioner_independent_checks': inverse_checks, 'cases': records,
              'scope': 'No solver rerun or additional cases; recomputed individual saved operations and final canonical residuals only.',
              'caveats': ['Host SciPy CSR and NumPy reduction association are not a CSL device/allreduce emulator.',
                          'The FP64-scalar arm changes dot-product products, sums and scalar calculations; it is not an isolated reduction-precision experiment.',
                          'Verified true-stationarity target does not mean physically accepted QEq: neutrality is reported independently.',
                          'Unrepaired projected recurrences are an intentionally fragile baseline at tight targets; failures do not prove projected solvers generally unusable.',
                          'No FP32 device runtime, chemistry trajectory or hardware speed claim is supported.'],
              'pins': {str(path): pin for path, pin in pins.items()}, 'audit_script_sha256': sha(Path(__file__))}
    with (HERE / 'result.json').open('x') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({'status': result['status'], 'case_statuses': histogram}))


if __name__ == '__main__':
    main()
