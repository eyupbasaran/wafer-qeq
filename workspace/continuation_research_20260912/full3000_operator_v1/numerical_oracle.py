"""Local-only, predeclared full3000 mixed-operator numerical qualification.

References never enter the simulator package. This module checks numbers only;
process custody, compiled-source identity, protocol and complete capture checks
are separate mandatory gates. No SDK import, network, solve or device timing.
"""
from fractions import Fraction
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / 'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only'
HELPER = ROOT / 'overnight_research_20260910/sdk_baseline_v1/host/native_bundle.py'
HELPER_SHA = 'a73f9eb244d96bcbf041e691bcadec644aa4c63b8c41df3a08185d3534971ea0'
PINS = {
    'manifest.json': (380, '8a329fb656488e60bde7434143c3ab0021e81db9f12610b58467d303e21dee65'),
    'h32_csr.npz': (5605107, '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
    'solver-inputs.npz': (744, '6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'),
}
INPUT_SHA = '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
INPUT_MANIFEST_SHA = '27f9475f5edbaa7bc12285fad0f89567fa5d74c922cba1dbf6f335e85fb12243'
DEPTH, DENOMINATOR = 117, 2**24 - 117
MAX_FINITE = (2**24 - 1) * 2**104
SEQUENCE = ((0, 'chi'), (1, 'probe'), (1, 'chi'), (0, 'probe'))
MATRIX = {'mat_vals_buf': (2165, 'f4'), 'mat_rows_buf': (2165, 'u2'),
          'mat_col_idx_buf': (75, 'u2'), 'mat_col_loc_buf': (75, 'u2'),
          'mat_col_len_buf': (75, 'u2'), 'y_rows_init_buf': (120, 'u2'),
          'local_nnz': (1, 'u2'), 'local_nnz_cols': (1, 'u2'), 'local_nnz_rows': (1, 'u2')}


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def identity(path):
    raw = Path(path).read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def load_helper():
    need(identity(HELPER) == dict(bytes=19841, sha256=HELPER_SHA), 'Pinned dyadic helper identity')
    spec = importlib.util.spec_from_file_location('full3000_pinned_dyadic', HELPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    need(module.DEPTH == DEPTH and module.GAMMA == Fraction(DEPTH, DENOMINATOR), 'Prospective gamma117')
    return module


def validate_regular(words, label):
    words = np.asarray(words)
    need(words.dtype == np.dtype('u4'), label + ': binary32 words required')
    exponent = words & np.uint32(0x7f800000)
    fraction = words & np.uint32(0x007fffff)
    need(np.all(exponent != np.uint32(0x7f800000)), label + ': nonfinite')
    need(np.all((exponent != 0) | (fraction == 0)), label + ': nonzero subnormal')


def unpack_integer(word):
    """Independent non-normalized signed mantissa and exponent; finite normals/zero."""
    word = int(word)
    need(0 <= word < 2**32, 'FP32 word range')
    exponent = (word >> 23) & 255
    fraction = word & 0x7fffff
    need(exponent != 255 and (exponent != 0 or fraction == 0), 'Regular FP32 word')
    if exponent == 0:
        return 0, 0
    mantissa = fraction + 2**23
    return (-mantissa if word & 2**31 else mantissa), exponent - 150


def exact_fp32(word):
    mantissa, exponent = unpack_integer(word)
    return Fraction(mantissa << exponent) if exponent >= 0 else Fraction(mantissa, 1 << -exponent)


def minimum_input_quantum(words):
    smallest = 0
    for word in np.asarray(words).ravel():
        mantissa, exponent = unpack_integer(word)
        if mantissa:
            trailing = (abs(mantissa) & -abs(mantissa)).bit_length() - 1
            smallest = min(smallest, exponent + trailing)
    need(smallest >= -126, 'Input common quantum permits subnormal cancellation')
    return smallest


def decode_matrix(arrays, matrix):
    """Check every live native coefficient against sorted CSR without preprocessing."""
    keys, words = [], []
    counted = 0
    for y in range(25):
        for x in range(40):
            block = {name: arrays['input_' + name][y, x] for name in MATRIX}
            nz, nc, nr = (int(block[name][0]) for name in ('local_nnz', 'local_nnz_cols', 'local_nnz_rows'))
            need(0 <= nz <= 2165 and 0 <= nc <= 75 and 0 <= nr <= 120, 'Native block capacity')
            yr = block['y_rows_init_buf'][:nr].astype('i8')
            xc = block['mat_col_idx_buf'][:nc].astype('i8')
            need(np.all(yr < 120) and np.all(np.diff(yr) > 0), 'Native unique block row map')
            need(np.all(xc < 75) and np.all(np.diff(xc) > 0), 'Native unique block column map')
            cursor = 0
            for pos, column in enumerate(xc):
                start, length = int(block['mat_col_loc_buf'][pos]), int(block['mat_col_len_buf'][pos])
                need(start == cursor and length > 0 and start + length <= nz, 'Native live column span')
                row_slot = block['mat_rows_buf'][start:start+length].astype('i8')
                need(np.all(row_slot < nr) and np.all(np.diff(row_slot) > 0), 'Native unique live row slot')
                keys.append((120*y + yr[row_slot])*3000 + 75*x + int(column))
                words.append(block['mat_vals_buf'][start:start+length].copy().view('u4'))
                cursor += length
            need(cursor == nz, 'Every live coefficient consumed once')
            counted += cursor
            used = {'mat_vals_buf': nz, 'mat_rows_buf': nz, 'mat_col_idx_buf': nc,
                    'mat_col_loc_buf': nc, 'mat_col_len_buf': nc, 'y_rows_init_buf': nr}
            for name, size in used.items():
                need(not np.any(block[name][size:].view('u1')), 'Only zero padding: ' + name)
    need(counted == matrix.nnz == 1259670, 'All frozen coefficients counted')
    keys, words = np.concatenate(keys), np.concatenate(words)
    order = np.argsort(keys)
    keys, words = keys[order], words[order]
    expected = np.repeat(np.arange(3000, dtype='i8'), np.diff(matrix.indptr))*3000 + matrix.indices
    need(np.all(np.diff(keys) > 0) and np.array_equal(keys, expected), 'Native coordinates equal frozen CSR')
    need(np.array_equal(words, matrix.data.view('u4')), 'Native coefficients equal frozen CSR bits')
    return dict(coefficients=counted, unique_coordinates=True, exact_coefficient_bits=True, zero_padding=True)


def load_fixture():
    inputs = {name: identity(FROZEN/name) for name in PINS}
    for name, (size, digest) in PINS.items():
        need(inputs[name] == dict(bytes=size, sha256=digest), 'Frozen source identity: ' + name)
    meta = json.loads((FROZEN/'manifest.json').read_text())
    need((meta['n'], meta['nnz'], meta['case_id']) == (3000, 1259670, 'R1_997'), 'Frozen frame997')
    fixture = HERE/'input-v1'
    need(identity(fixture/'manifest.json')['sha256'] == INPUT_MANIFEST_SHA, 'Input manifest identity')
    need(identity(fixture/'arrays.npz') == dict(bytes=5405060, sha256=INPUT_SHA), 'Input archive identity')
    with np.load(fixture/'arrays.npz', allow_pickle=False) as z:
        need(set(z.files) == {'input_'+name for name in MATRIX} | {'global_rhs_bits'}, 'Closed input inventory')
        arrays = {name: z[name].copy() for name in z.files}
    for name, (extent, kind) in MATRIX.items():
        a = arrays['input_'+name]
        need(a.shape == (25, 40, extent) and a.dtype == np.dtype(kind), 'Native matrix ABI: '+name)
    matrix = sparse.load_npz(FROZEN/'h32_csr.npz')
    need(sparse.isspmatrix_csr(matrix) and matrix.shape == (3000, 3000) and matrix.dtype == np.dtype('f4'), 'Frozen CSR ABI')
    need(matrix.has_canonical_format and matrix.has_sorted_indices, 'Sorted unique frozen CSR')
    validate_regular(matrix.data.view('u4'), 'Frozen coefficients')
    need(not np.any((matrix.data.view('u4') & np.uint32(0x7fffffff)) == 0), 'No explicit zero coefficients')
    with np.load(FROZEN/'solver-inputs.npz', allow_pickle=False) as z:
        need(set(z.files) == {'chi', 'B', 'w'}, 'Frozen chemical input inventory')
        chi = z['chi'].copy()
    need(chi.shape == (3000,) and chi.dtype == np.dtype('f4'), 'Chemical chi ABI')
    # Independent scalar construction, exact because odd numerator <=5999 and 4096 is a power of two.
    probe = np.array([(-1 if i % 2 else 1) * (2*i+1) / 4096 for i in range(3000)], dtype='f4')
    vectors = np.column_stack((chi, probe))
    validate_regular(vectors.view('u4'), 'Source vectors')
    need(arrays['global_rhs_bits'].dtype == np.dtype('u4') and arrays['global_rhs_bits'].shape == (3000, 2), 'Input vector ABI')
    need(arrays['global_rhs_bits'].tobytes() == vectors.view('u4').tobytes(), 'Independent chi/probe reconstruction')
    decoded = decode_matrix(arrays, matrix)
    return matrix, vectors, inputs, decoded


def canonical_kahan(matrix, vectors):
    """FP32 temporaries in each row's ascending CSR order; rows may run in parallel."""
    need(sparse.isspmatrix_csr(matrix) and matrix.dtype == np.dtype('f4') and matrix.has_canonical_format,
         'Canonical FP32 CSR required')
    need(matrix.has_sorted_indices and vectors.dtype == np.dtype('f4') and vectors.shape == (matrix.shape[0], 2),
         'Kahan sorted CSR/vector ABI')
    validate_regular(matrix.data.view('u4'), 'Kahan coefficients')
    validate_regular(vectors.view('u4'), 'Kahan vectors')
    n = matrix.shape[0]
    total, correction = np.zeros((n, 2), dtype='f4'), np.zeros((n, 2), dtype='f4')
    length = np.diff(matrix.indptr)
    sign_flip = lambda a: (a.view('u4') ^ np.uint32(0x80000000)).view('f4')
    consumed = 0
    with np.errstate(over='raise', invalid='raise', under='raise'):
        for offset in range(int(length.max(initial=0))):
            rows = np.flatnonzero(length > offset)
            positions = matrix.indptr[rows] + offset
            old = total[rows].copy()
            product = np.multiply(matrix.data[positions, None], vectors[matrix.indices[positions]], dtype=np.float32)
            adjusted = np.add(product, sign_flip(correction[rows]), dtype=np.float32)
            updated = np.add(old, adjusted, dtype=np.float32)
            difference = np.add(updated, sign_flip(old), dtype=np.float32)
            new_correction = np.add(difference, sign_flip(adjusted), dtype=np.float32)
            for label, value in (('product', product), ('adjusted', adjusted), ('updated', updated),
                                 ('difference', difference), ('correction', new_correction)):
                validate_regular(value.view('u4'), 'Kahan intermediate '+label)
            total[rows], correction[rows] = updated, new_correction
            consumed += len(rows)
    need(consumed == matrix.nnz, 'Canonical Kahan consumed exact CSR count')
    return total.view('u4').copy()


def independent_exact_check(matrix, vectors, oracle):
    """Integer superaccumulator at fixed 2^-298; no helper dyadic decoder is reused."""
    av = [unpack_integer(word) for word in matrix.data.view('u4')]
    xv = [[unpack_integer(word) for word in vectors[:, rhs].copy().view('u4')] for rhs in range(2)]
    checked = 0
    for row in range(matrix.shape[0]):
        for rhs in range(2):
            total = scale = 0
            for pos in range(int(matrix.indptr[row]), int(matrix.indptr[row+1])):
                am, ae = av[pos]
                xm, xe = xv[rhs][int(matrix.indices[pos])]
                term = (am*xm) << (ae+xe+298)
                total += term
                scale += abs(term)
            grid = int(oracle['product_grid_exponents'][row, rhs])
            need(grid >= -126, 'Product grid permits subnormal cancellation')
            need(total == int(oracle['exact_sum_numerators'][row, rhs]) << (grid+298), 'Independent exact dot disagreement')
            need(scale == int(oracle['abs_sum_numerators'][row, rhs]) << (grid+298), 'Independent exact absolute sum disagreement')
            # Strictly below max finite, using integer cross-products only.
            need(scale * (DENOMINATOR+DEPTH) < (MAX_FINITE << 298)*DENOMINATOR, 'Strict enlarged overflow bound')
            checked += 1
    return checked


def audit_output_bits(bits, mode, label, oracle):
    """Numerical-only audit for ONE output vector, already decoded in row-owner order."""
    need(type(mode) is int and mode in (0, 1) and label in ('chi', 'probe'), 'Fixed mode/vector labels')
    rhs = ('chi', 'probe').index(label)
    n = oracle['kahan_bits'].shape[0]
    need(isinstance(bits, np.ndarray) and bits.dtype == np.dtype('u4') and bits.shape == (n,), 'Flat row-owner output bits')
    validate_regular(bits, 'Captured output')
    if mode:
        mismatches = np.flatnonzero(bits != oracle['kahan_bits'][:, rhs])
        return dict(accepted=len(mismatches) == 0, rule='Exact canonical CSR-order FP32 Kahan bits',
                    mode=mode, input=label, entries=n, failed_entries=mismatches.tolist(),
                    first_mismatches=[dict(row=int(i), actual=f'{int(bits[i]):08x}',
                                          expected=f'{int(oracle["kahan_bits"][i,rhs]):08x}') for i in mismatches[:16]])
    failed, largest_error, largest_ratio = [], 0.0, 0.0
    for row in range(n):
        grid = int(oracle['product_grid_exponents'][row, rhs])
        numerator = int(oracle['exact_sum_numerators'][row, rhs])
        scale_numerator = int(oracle['abs_sum_numerators'][row, rhs])
        need(grid >= -126 and scale_numerator >= abs(numerator), 'Exact reference encoding')
        factor = Fraction(1 << grid) if grid >= 0 else Fraction(1, 1 << -grid)
        error = abs(exact_fp32(bits[row]) - numerator*factor)
        bound = Fraction(DEPTH, DENOMINATOR)*scale_numerator*factor
        if error > bound:
            failed.append(row)
        largest_error = max(largest_error, float(error))
        if bound:
            largest_ratio = max(largest_ratio, float(error/bound))
    return dict(accepted=not failed, rule='Exact dyadic error <= 117/(2^24-117) * exact absolute product sum',
                mode=mode, input=label, entries=n, failed_entries=failed,
                max_absolute_error=largest_error, max_error_over_bound=largest_ratio)


def load_oracle(directory):
    directory = Path(directory)
    meta = json.loads((directory/'manifest.json').read_text())
    need(meta['status'] == 'PASS_PRELAUNCH_NUMERICAL_ORACLE_ONLY', 'Passing prelaunch numerical oracle')
    need(meta['input_archive'] == dict(bytes=5405060, sha256=INPUT_SHA), 'Oracle fixed input identity')
    need(meta['producer'] == identity(Path(__file__)), 'Oracle producer source unchanged')
    need(meta['oracle_archive'] == identity(directory/'arrays.npz'), 'Oracle archive identity')
    with np.load(directory/'arrays.npz', allow_pickle=False) as z:
        expected = {'reference64', 'bound64', 'scale64', 'reference_rounding64', 'exact_sum_numerators',
                    'abs_sum_numerators', 'product_grid_exponents', 'kahan_bits', 'source_vector_bits'}
        need(set(z.files) == expected, 'Closed oracle inventory')
        arrays = {name: z[name].copy() for name in z.files}
    for name, a in arrays.items():
        need(a.shape == (3000, 2), 'Oracle array shape: '+name)
    for name in ('kahan_bits', 'source_vector_bits'):
        need(arrays[name].dtype == np.dtype('u4'), 'Oracle bits dtype: '+name)
        validate_regular(arrays[name], name)
    need(arrays['product_grid_exponents'].dtype == np.dtype('i4'), 'Oracle grid dtype')
    return arrays, meta


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(exist_ok=False)
    start = time.perf_counter()
    result = dict(status='FAIL_PRELAUNCH_NUMERICAL_ORACLE', scope='local references only',
                  simulator_executed=False, full_solver_executed=False, performance_result=None)
    try:
        helper = load_helper()
        matrix, vectors, inputs, decoded = load_fixture()
        print('Frozen input and all 1259670 native coefficients authenticated.', flush=True)
        minimum_quantum = min(minimum_input_quantum(matrix.data.view('u4')), minimum_input_quantum(vectors.view('u4')))
        oracle = helper.numerical_oracle(matrix, vectors)
        checked = independent_exact_check(matrix, vectors, oracle)
        print('Exact dot/absolute sums independently cross-checked for all 6000 row/input pairs.', flush=True)
        oracle['kahan_bits'] = canonical_kahan(matrix, vectors)
        oracle['source_vector_bits'] = vectors.view('u4').copy()
        self_checks = []
        for label in ('chi', 'probe'):
            rhs = ('chi', 'probe').index(label)
            # A rounded exact sum is a check of oracle mechanics, never a native result.
            self_checks.append(audit_output_bits(oracle['reference64'][:, rhs].astype('f4').view('u4'), 0, label, oracle))
            self_checks.append(audit_output_bits(oracle['kahan_bits'][:, rhs].copy(), 1, label, oracle))
        need(all(item['accepted'] for item in self_checks), 'Local reference audit self-check')
        need(inputs == {name: identity(FROZEN/name) for name in PINS}, 'Frozen sources changed during oracle construction')
        need(identity(HELPER)['sha256'] == HELPER_SHA, 'Dyadic helper changed during construction')
        need(identity(HERE/'input-v1/arrays.npz') == dict(bytes=5405060, sha256=INPUT_SHA), 'Input changed during construction')
        with (args.output/'arrays.npz').open('xb') as f:
            np.savez_compressed(f, **oracle)
        result.update(status='PASS_PRELAUNCH_NUMERICAL_ORACLE_ONLY', producer=identity(Path(__file__)),
                      helper=identity(HELPER), source_inputs=inputs, input_archive=identity(HERE/'input-v1/arrays.npz'),
                      oracle_archive=identity(args.output/'arrays.npz'), native_coordinate_check=decoded,
                      minimum_input_quantum_exponent=minimum_quantum,
                      minimum_product_quantum_exponent=int(oracle['product_grid_exponents'].min()),
                      strict_enlarged_absolute_sum_below_max_finite=True,
                      independent_exact_superaccumulator_checks=checked,
                      canonical_kahan_coefficients_per_vector=int(matrix.nnz),
                      sequence=[dict(epoch=i+1, mode=m, input=v) for i, (m, v) in enumerate(SEQUENCE)],
                      ordinary_rule=dict(depth=DEPTH, numerator=DEPTH, denominator=DENOMINATOR),
                      kahan_rule='CSR ascending global column, separately rounded FP32 temporaries, sign-bit negation, return sum only',
                      self_checks=self_checks,
                      claims_boundary='Offline numerical references. Complete native capture, process custody, protocol, compiled identity and numerical outputs remain unqualified.')
    except BaseException as exc:
        result['error'] = repr(exc)
    result['wall_seconds'] = time.perf_counter()-start
    with (args.output/'manifest.json').open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps({k: result.get(k) for k in ('status', 'wall_seconds', 'error', 'oracle_archive')}, indent=2), flush=True)
    return 0 if result['status'] == 'PASS_PRELAUNCH_NUMERICAL_ORACLE_ONLY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
