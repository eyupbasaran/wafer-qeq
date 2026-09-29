"""Authenticated native SDK sparse inputs and exact offline numerical contract.

No SDK imports, device calls, compiler, remote transport or dense matrices.
The CLI writes one exclusive evidence directory and preserves failure evidence.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path
import time

import numpy as np
from scipy import sparse

DEPTH = 117
GAMMA = Fraction(DEPTH, 2**24 - DEPTH)
MAX_FINITE = Fraction((2**24 - 1) * 2**104)
HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
BASELINE = WORKSPACE / 'profiling_20260905/sdk_spmv_baseline_v1'
MATRIX_SHA = '7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
INVENTORY_SHA = 'ce348a09fa92d64e6c46ebac96f3127a5e59e1c2b3552b02a497c1771349ab1d'
MATRIX_NAMES = ('mat_vals_buf', 'mat_rows_buf', 'mat_col_loc_buf', 'mat_col_len_buf',
                'mat_col_idx_buf', 'y_rows_init_buf', 'local_nnz', 'local_nnz_cols', 'local_nnz_rows')
HELPERS = {'upstream.py': '054f3c23709ade02c6904dbf5f3f47e3383c3ad05dc01bf4e31186a1d283fe64',
           'adapter.py': '43fa2e0eb759bc7f834738ea00852b47b8f3ca3448d1fbfbda378525d7d250e4'}


def require(ok, message):
    if not bool(ok):
        raise ValueError(message)


def sha(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1048576), b''):
            result.update(block)
    return result.hexdigest()


def load_helpers():
    loaded = {}
    for name, expected in HELPERS.items():
        path = BASELINE / name
        require(sha(path) == expected, 'Helper source identity: ' + name)
        spec = importlib.util.spec_from_file_location('native_' + name[:-3], path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        loaded[name] = module
    return loaded['upstream.py'].load_upstream(BASELINE / 'vendor-v1'), loaded['adapter.py']


def validate_csr(matrix):
    require(sparse.isspmatrix_csr(matrix) and matrix.dtype == np.float32
            and matrix.shape[0] == matrix.shape[1] and matrix.shape[0] > 0,
            'Expected square FP32 CSR')
    require(matrix.has_canonical_format and matrix.has_sorted_indices,
            'CSR coordinates must be sorted, unique and canonical')
    require(np.isfinite(matrix.data).all(), 'Nonfinite matrix')


def pack_matrix(matrix, width, height, upstream, adapter):
    validate_csr(matrix)
    require(type(width) is int and type(height) is int and width > 0 and height > 0,
            'Positive integer geometry required')
    n = matrix.shape[0]
    csc = matrix.tocsc(copy=True)
    csc.sort_indices()
    back = csc.tocsr()
    require(np.array_equal(back.indptr, matrix.indptr) and np.array_equal(back.indices, matrix.indices)
            and np.array_equal(back.data.view(np.uint32), matrix.data.view(np.uint32)), 'CSR/CSC exact round trip')
    coordinates = {'rows': np.repeat(np.arange(n, dtype=np.int64), np.diff(matrix.indptr)),
                   'columns': matrix.indices.astype(np.int64), 'values': matrix.data.copy()}
    expected = {'csr': matrix, 'coordinates': coordinates}
    args = [a.copy() for a in (matrix.indptr, matrix.indices, csc.indptr, csc.indices, csc.data)]
    before = [hashlib.sha256(a.tobytes()).hexdigest() for a in args]
    info = upstream['preprocess'](n, n, matrix.nnz, width, height, *args)
    require(before == [hashlib.sha256(a.tobytes()).hexdigest() for a in args], 'Preprocess mutated sparse inputs')
    payload = {'width': width, 'height': height, 'matrix_info': info}
    # Independently decodes every coordinate via the hypersparse row and column maps.
    report = adapter.validate_matrix_payload(payload, expected)
    for name in MATRIX_NAMES:
        wire = adapter.wire_encode(info[name], upstream)
        restored = adapter.wire_decode(wire, height, width, info[name].shape[2], info[name].dtype, upstream)
        require(restored.tobytes() == info[name].tobytes(), 'Matrix wire round trip: ' + name)
    return info, expected, report


def native_ids(n, width, height, kind):
    require(type(n) is int and type(width) is int and type(height) is int
            and n > 0 and width > 0 and height > 0 and n % (width * height) == 0,
            'Native fixture requires exact rectangular cover')
    require(kind in ('x', 'y'), 'Unknown vector layout')
    length = n // (width * height)
    ids = np.empty((height, width, length), dtype=np.int32)
    for y in range(height):
        for x in range(width):
            for lane in range(length):
                ids[y, x, lane] = (x * height * length + y * length + lane) if kind == 'x' else (y * width * length + x * length + lane)
    require(np.array_equal(np.sort(ids.ravel()), np.arange(n)), 'Ownership exact cover')
    return ids


def pack_vectors(vectors, width, height, upstream, adapter):
    require(isinstance(vectors, np.ndarray) and vectors.dtype == np.float32
            and vectors.ndim == 2 and vectors.shape[1] == 2 and np.isfinite(vectors).all(),
            'Expected finite FP32 vector pair')
    ids_x = native_ids(len(vectors), width, height, 'x')
    ids_y = native_ids(len(vectors), width, height, 'y')
    official_x = adapter.pack_x(vectors, width, height, upstream)
    require(np.array_equal(official_x.view(np.uint32), vectors[ids_x].view(np.uint32)), 'Independent input ownership mismatch')
    require(np.array_equal(adapter.unpack_x(official_x, len(vectors), width, height, upstream).view(np.uint32), vectors.view(np.uint32)), 'Input round trip')
    official_y = adapter.pack_y(vectors, width, height, upstream)
    require(np.array_equal(official_y.view(np.uint32), vectors[ids_y].view(np.uint32)), 'Independent output ownership mismatch')
    require(np.array_equal(adapter.unpack_y(official_y, len(vectors), width, height, upstream).view(np.uint32), vectors.view(np.uint32)), 'Output round trip')
    for rhs in range(2):
        wire = adapter.wire_encode(official_x[..., rhs].copy(), upstream)
        restored = adapter.wire_decode(wire, height, width, ids_x.shape[2], np.float32, upstream)
        require(np.array_equal(restored.view(np.uint32), vectors[ids_x, rhs].view(np.uint32)), 'Input wire ownership')
    return official_x, ids_x, ids_y


def dyadic_word(word):
    word = int(word)
    require(0 <= word <= 0xffffffff, 'FP32 word range')
    exponent = (word >> 23) & 255
    fraction = word & 0x7fffff
    require(exponent != 255, 'Nonfinite FP32 input')
    require(exponent != 0 or fraction == 0, 'Subnormal FP32 input')
    if exponent == 0:
        return 0, 0
    mantissa = fraction | 0x800000
    zeros = (mantissa & -mantissa).bit_length() - 1
    mantissa >>= zeros
    return (-mantissa if word >> 31 else mantissa), int(exponent) - 150 + zeros


def exact_value(numerator, exponent):
    return Fraction(numerator << exponent) if exponent >= 0 else Fraction(numerator, 1 << (-exponent))


def upper_float(value):
    result = float(value)
    require(np.isfinite(result), 'Nonfinite reference/bound conversion')
    if Fraction.from_float(result) < value:
        result = float(np.nextafter(np.float64(result), np.float64(np.inf)))
    return result


def numerical_oracle(matrix, vectors):
    validate_csr(matrix)
    require(vectors.dtype == np.float32 and vectors.shape == (matrix.shape[0], 2), 'Oracle vector shape/dtype')
    av = [dyadic_word(v) for v in matrix.data.view(np.uint32)]
    xv = [[dyadic_word(v) for v in vectors[:, rhs].copy().view(np.uint32)] for rhs in range(2)]
    n = matrix.shape[0]
    result = {name: np.empty((n, 2), dtype=np.float64) for name in
              ('reference64', 'bound64', 'scale64', 'reference_rounding64')}
    grids = np.zeros((n, 2), dtype=np.int32)
    sums, scales = [], []
    for row in range(n):
        row_sum, row_scale = [], []
        for rhs in range(2):
            terms = []
            for index in range(int(matrix.indptr[row]), int(matrix.indptr[row+1])):
                am, ae = av[index]
                xm, xe = xv[rhs][int(matrix.indices[index])]
                if am and xm:
                    terms.append((am*xm, ae+xe))
            grid = min((e for _, e in terms), default=0)
            # Every exact product and every exact partial sum lies on this grid.
            # RNE can only coarsen a dyadic grid, so cancellation cannot create
            # a nonzero subnormal when this common quantum is at least minnormal.
            require(grid >= -126, f'Common product grid permits underflow at {row}/{rhs}')
            numerator = sum(m << (e-grid) for m, e in terms)
            abs_numerator = sum(abs(m) << (e-grid) for m, e in terms)
            value, scale = exact_value(numerator, grid), exact_value(abs_numerator, grid)
            require(scale * (1+GAMMA) <= MAX_FINITE, f'Overflow certificate fails at {row}/{rhs}')
            ref = float(value)
            ref_error = abs(Fraction.from_float(ref)-value)
            result['reference64'][row, rhs] = ref
            result['bound64'][row, rhs] = upper_float(GAMMA*scale + ref_error)
            result['scale64'][row, rhs] = upper_float(scale)
            result['reference_rounding64'][row, rhs] = upper_float(ref_error)
            grids[row, rhs] = grid
            row_sum.append(str(numerator)); row_scale.append(str(abs_numerator))
        sums.append(row_sum); scales.append(row_scale)
    result['exact_sum_numerators'] = np.asarray(sums)
    result['abs_sum_numerators'] = np.asarray(scales)
    result['product_grid_exponents'] = grids
    return result


def validate_captured(output, oracle):
    require(isinstance(output, np.ndarray) and output.dtype == np.float32
            and output.shape == oracle['reference64'].shape and np.isfinite(output).all(),
            'Captured output must be finite FP32 with exact shape')
    errors, ratios, failures = [], [], []
    for row, rhs in np.ndindex(output.shape):
        m, e = dyadic_word(output[row:row+1, rhs].copy().view(np.uint32)[0])
        captured = exact_value(m, e)
        grid = int(oracle['product_grid_exponents'][row, rhs])
        reference = exact_value(int(oracle['exact_sum_numerators'][row, rhs]), grid)
        scale = exact_value(int(oracle['abs_sum_numerators'][row, rhs]), grid)
        error, bound = abs(captured-reference), GAMMA*scale
        if error > bound:
            failures.append([row, rhs])
        errors.append(float(error))
        ratios.append(float(error/bound) if bound else (0.0 if not error else None))
    return {'accepted': not failures, 'failed_entries': failures,
            'max_absolute_error': max(errors, default=0.0),
            'max_error_over_bound': max((r for r in ratios if r is not None), default=0.0),
            'rule': 'Exact dyadic error <= gamma117 * exact absolute product sum',
            'depth': DEPTH, 'performance_result': None}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    manifest = {'schema': 'sdk-native-water3000-offline-bundle-v1', 'status': 'FAIL',
                'generator_sha256': sha(Path(__file__)), 'performance_result': None}
    try:
        upstream, adapter = load_helpers()
        inv_path = HERE / 'inventory-v1/inventory.json'
        require(sha(inv_path) == INVENTORY_SHA, 'Sealed inventory identity')
        inventory = json.loads(inv_path.read_bytes())
        source_paths = {}
        for relative, record in inventory['source_files'].items():
            path = Path(inventory['candidate_root']) / relative
            require(sha(path) == record['candidate_sha256'], 'Selected derivative changed: ' + relative)
            source_paths[str(path)] = record['candidate_sha256']
        source_path = WORKSPACE / 'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
        require(sha(source_path) == MATRIX_SHA, 'Source matrix identity')
        source_paths[str(source_path)] = MATRIX_SHA
        source = sparse.load_npz(source_path)
        matrix = source.astype(np.float32)
        require(matrix.shape == (3000, 3000) and matrix.nnz == 1259866, 'Full source dimensions/count')
        require(np.array_equal(source.indptr, matrix.indptr) and np.array_equal(source.indices, matrix.indices), 'Source pattern changed')
        custom = WORKSPACE / 'overnight_research_20260910/water_spmv_v1/host/evidence-v1/arrays.npz'
        require(sha(custom) == inventory['custom_arrays_sha256'], 'Shared input bundle identity')
        source_paths[str(custom)] = inventory['custom_arrays_sha256']
        g = np.arange(3000)
        vectors = np.column_stack((np.float32(1+g/256), np.float32(np.where(g % 2 == 0, 1, -1)*(2+((37*g)%257)/128))))
        with np.load(custom, allow_pickle=False) as previous:
            for rhs, label in enumerate(('s', 't')):
                require(np.array_equal(previous['global_rhs_'+label+'_bits'], vectors[:, rhs].copy().view(np.uint32)), 'Exact RHS mismatch')
        print('Source and RHS authenticated; running unchanged official sparse preprocess.', flush=True)
        begin = time.perf_counter()
        info, _, decoded = pack_matrix(matrix, 40, 25, upstream, adapter)
        packing_seconds = time.perf_counter()-begin
        require(tuple(int(info[k]) for k in ('max_local_nnz', 'max_local_nnz_cols', 'max_local_nnz_rows')) == (2213,75,120), 'Frozen native capacities')
        print(f'Full matrix decoded bit-exactly in {packing_seconds:.2f} host seconds; certifying dyadic oracle.', flush=True)
        x, ids_x, ids_y = pack_vectors(vectors, 40, 25, upstream, adapter)
        begin = time.perf_counter()
        oracle = numerical_oracle(matrix, vectors)
        oracle_seconds = time.perf_counter()-begin
        rounded_reference = oracle['reference64'].astype(np.float32)
        require(validate_captured(rounded_reference, oracle)['accepted'], 'Reference-rounded oracle self-check')
        # Independent conventional FP64 sparse product cross-check, with a
        # separately justified gamma for its own product/accumulation rounding.
        host64 = matrix.astype(np.float64) @ vectors.astype(np.float64)
        host64_checks = []
        for row in range(3000):
            depth64 = 2*int(matrix.indptr[row+1]-matrix.indptr[row])
            gamma64 = Fraction(depth64, 2**53-depth64)
            for rhs in range(2):
                grid = int(oracle['product_grid_exponents'][row,rhs])
                exact = exact_value(int(oracle['exact_sum_numerators'][row,rhs]), grid)
                scale = exact_value(int(oracle['abs_sum_numerators'][row,rhs]), grid)
                host64_checks.append(abs(Fraction.from_float(float(host64[row,rhs]))-exact) <= gamma64*scale)
        require(all(host64_checks), 'Independent sparse FP64 reference disagreement')
        arrays = {'input_'+name: info[name].copy() for name in MATRIX_NAMES}
        arrays.update(input_x_s=x[...,0].copy(), input_x_t=x[...,1].copy(),
                      global_rhs_bits=vectors.copy().view(np.uint32), native_x_global_ids=ids_x,
                      native_y_global_ids=ids_y)
        arrays.update(oracle)
        require(time.perf_counter()-started < 600, 'Offline ten-minute construction cap exceeded')
        for path, expected in source_paths.items():
            require(sha(path) == expected, 'Preserved input changed during construction')
        require(sha(inv_path) == INVENTORY_SHA, 'Inventory changed during construction')
        for name, expected in HELPERS.items():
            require(sha(BASELINE/name) == expected, 'Helper changed during construction')
        bundle = args.output_dir / 'arrays.npz'
        with bundle.open('xb') as handle:
            np.savez_compressed(handle, **arrays)
        schema = {k: {'shape':list(v.shape), 'dtype':v.dtype.str, 'raw_bytes':v.nbytes} for k,v in arrays.items()}
        manifest.update(status='PASS_OFFLINE_NATIVE_INPUT_QUALIFICATION',
            geometry={'nrows':3000,'ncols':3000,'width':40,'height':25,'local_vec_sz':3,'local_out_vec_sz':3,'y_pad_start_row_idx':120},
            capacities={k:int(info[k]) for k in ('max_local_nnz','max_local_nnz_cols','max_local_nnz_rows')},
            source_files=inventory['source_files'], source_root=inventory['candidate_root'],
            inventory_sha256=INVENTORY_SHA, source_matrix_sha256=MATRIX_SHA,
            shared_custom_bundle_sha256=inventory['custom_arrays_sha256'], rhs_bits_sha256=inventory['rhs_bits_sha256'],
            helper_sha256=HELPERS, decoded_matrix=decoded,
            source_nnz=int(matrix.nnz), coefficient_rounding_max_abs=float(np.max(np.abs(source.data-matrix.data.astype(np.float64)))),
            wire_contract={'tensor_order':'[height,width,extent]','wire_order':"ravel(order='F')",
                'float32_transfer':'MEMCPY_32BIT; preserve all bits',
                'uint16_transfer':'MEMCPY_16BIT; each scalar in low16 of host uint32; never pack two scalars',
                'input_owner':'75*x+3*y+lane','output_owner':'120*y+3*x+lane'},
            proposed_runtime_sequence=['s','t','s','t'],
            numerical_contract={'depth':DEPTH,'unit_roundoff':'1/16777216','gamma_numerator':117,'gamma_denominator':16777099,
                'exact_encoding':'sum_numerator * 2**product_grid_exponent; absolute_sum uses same exponent',
                'reference64':'correctly rounded exact dyadic sum',
                'bound64':'outward FP64(gamma117 * exact absolute sum + exact FP64 reference rounding error)',
                'capture_gate':'exact dyadic abs(captured FP32 - exact sum) <= gamma117 * exact absolute sum',
                'grid_certificate':'Every exact nonzero product and every partial sum lies on common dyadic grid >=2^-126; RNE can only coarsen this grid.',
                'minimum_product_grid_exponent':int(oracle['product_grid_exponents'].min()),
                'overflow_certificate':'exact absolute sum/(1-117*2^-24) <= maximum finite FP32',
                'rounding_model':'normal FP32 RNE, separate multiply/add or no-larger-error FMA; source single consumption required',
                'signed_zero':'active +0/-0 numerically equal; finite/subnormal checks still apply'},
            independent_sparse_fp64_reference_checks=len(host64_checks),
            arrays_file='arrays.npz',arrays_sha256=sha(bundle),arrays_bytes=bundle.stat().st_size,arrays=schema,
            source_inputs_unchanged=True,packing_and_decode_host_seconds=packing_seconds,
            exact_oracle_host_seconds=oracle_seconds,construction_host_seconds=time.perf_counter()-started,
            claims_boundary=['Offline native sparse input qualification only; no SDK, compile, runtime or remote action.',
                'Selected code is a disclosed SDK-derived port, not stock equivalence.',
                'Native input layout is different from complete-row solver ownership.',
                'No solver, physical chemistry, performance or timing claim.',
                'Source scheduling and full executable resource gates remain before numerical execution.'])
    except BaseException as error:
        manifest['error'] = type(error).__name__ + ': ' + str(error)
        manifest['construction_host_seconds'] = time.perf_counter()-started
    with (args.output_dir/'manifest.json').open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(manifest,handle,indent=2,allow_nan=False)
        handle.write('\n')
    print(json.dumps({k:manifest.get(k) for k in ('status','arrays_sha256','arrays_bytes','construction_host_seconds','error')}),flush=True)
    return 0 if manifest['status'].startswith('PASS') else 1


if __name__ == '__main__':
    raise SystemExit(main())
