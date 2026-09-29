"""Independent native192 fixture audit; no upstream helper, SDK or remote import."""
import copy
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from scipy import sparse

OUT = Path(__file__).resolve().parent
CASE = OUT.parents[1]
WS = CASE.parents[1]
SOURCE = WS / 'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
CUSTOM = WS / 'overnight_research_20260910/generic_spmv_v1/host/evidence-v1/fixture.json'
BASE = WS / 'overnight_research_20260910/sdk_baseline_v1'
MATRIX_SHA = '7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
CUSTOM_SHA = 'f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766'
GAMMA = Fraction(34, 2**24 - 34)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check(ok, label):
    if not bool(ok):
        raise AssertionError(label)


def value(v):
    return Fraction.from_float(float(v))


def power(e):
    return Fraction(2**e) if e >= 0 else Fraction(1, 2**(-e))


def quantum(f):
    n = abs(f.numerator)
    return (n & -n).bit_length() - 1 - (f.denominator.bit_length() - 1)


def outward(f):
    x = float(f)
    if value(x) < f:
        x = float(np.nextafter(np.float64(x), np.float64(np.inf)))
    return x


def source_coordinates(matrix):
    return {(r, int(matrix.indices[k])): int(matrix.data.view(np.uint32)[k])
            for r in range(192) for k in range(matrix.indptr[r], matrix.indptr[r+1])}


def decode(a):
    got = {}
    local_counts = []
    for y in range(8):
        for x in range(8):
            z, c, r = [int(a['input_'+n][y, x, 0]) for n in
                       ('local_nnz', 'local_nnz_cols', 'local_nnz_rows')]
            check(0 <= z <= 200 and 0 <= c <= 24 and 0 <= r <= 24, 'count bounds')
            local_counts.append((z, c, r))
            rows = [int(v) for v in a['input_y_rows_init_buf'][y, x, :r]]
            cols = [int(v) for v in a['input_mat_col_idx_buf'][y, x, :c]]
            check(rows == sorted(set(rows)) and all(0 <= v < 24 for v in rows), 'row dictionary')
            check(cols == sorted(set(cols)) and all(0 <= v < 24 for v in cols), 'column dictionary')
            used = 0
            for col_no, col in enumerate(cols):
                start = int(a['input_mat_col_loc_buf'][y, x, col_no])
                count = int(a['input_mat_col_len_buf'][y, x, col_no])
                check(start == used and 0 < count <= r and start+count <= z, 'column range')
                ids = [int(v) for v in a['input_mat_rows_buf'][y, x, start:start+count]]
                check(ids == sorted(set(ids)) and all(0 <= v < r for v in ids), 'column row slots')
                for j, row_slot in enumerate(ids):
                    coordinate = (24*y + rows[row_slot], 24*x + col)
                    check(coordinate not in got, 'duplicate coordinate')
                    got[coordinate] = int(a['input_mat_vals_buf'][y, x, start+j].view(np.uint32))
                used += count
            check(used == z, 'uncovered coefficient')
            for name, active in [('mat_vals_buf', z), ('mat_rows_buf', z),
                                 ('mat_col_loc_buf', c), ('mat_col_len_buf', c),
                                 ('mat_col_idx_buf', c), ('y_rows_init_buf', r)]:
                check(not np.any(a['input_'+name][y, x, active:].view(np.uint8)), 'padding:'+name)
    check(tuple(max(q[i] for q in local_counts) for i in range(3)) == (200, 24, 24), 'exact maxima')
    return got, local_counts


def numerical(a, matrix, vectors):
    checked = 0
    smallest = 1000
    max_local_terms = 0
    max_partial_blocks = 0
    for row in range(192):
        columns = [int(v) for v in matrix.indices[matrix.indptr[row]:matrix.indptr[row+1]]]
        counts = [sum(c//24 == block for c in columns) for block in range(8)]
        max_local_terms = max(max_local_terms, max(counts))
        max_partial_blocks = max(max_partial_blocks, sum(n > 0 for n in counts))
        for rhs in range(2):
            terms = [value(matrix.data[k])*value(vectors[int(matrix.indices[k]), rhs])
                     for k in range(matrix.indptr[row], matrix.indptr[row+1])]
            total = sum(terms, Fraction(0))
            absolute = sum(map(abs, terms), Fraction(0))
            grid = min((quantum(t) for t in terms if t), default=0)
            smallest = min(smallest, grid)
            check(grid >= -126, 'normal common quantum')
            check(grid == int(a['product_grid_exponents'][row, rhs]), 'product grid')
            encoded = int(a['exact_sum_numerators'][row, rhs])*power(grid)
            encoded_absolute = int(a['abs_sum_numerators'][row, rhs])*power(grid)
            check(encoded == total, 'exact reference sum')
            check(encoded_absolute == absolute, 'exact reference absolute sum')
            check(value(a['reference64'][row, rhs]) == value(float(total)), 'rounded FP64 reference')
            ref_error = abs(value(float(total))-total)
            for key, expected in [('scale64', outward(absolute)),
                                  ('reference_rounding64', outward(ref_error)),
                                  ('bound64', outward(GAMMA*absolute+ref_error))]:
                check(value(a[key][row, rhs]) == value(expected), 'bound metadata:'+key)
            check(absolute*(1+GAMMA) <= Fraction((2**24-1)*2**104), 'overflow bound')
            check(abs(value(np.float32(float(total)))-total) <= GAMMA*absolute, 'rounded output acceptance')
            checked += 1
    check(max_local_terms <= 24 and max_partial_blocks <= 8, 'source depth maxima')
    return dict(exact_references=checked,minimum_product_grid_exponent=smallest,
                max_actual_terms_per_block_row=max_local_terms,
                max_contributing_blocks_per_row=max_partial_blocks,
                conservative_rounding_depth=1+24+1+8,
                depth_scope='Product + <=24 local accumulator additions + N/S merge + <=8 owner additions; forwarding is copying.')


def main():
    start = time.perf_counter()
    result = dict(status='FAIL',scope='Offline independent source/fixture qualification only; no simulation, timing or chemistry-system claim.')
    try:
        check(sha(SOURCE) == MATRIX_SHA, 'source SHA')
        check(sha(CUSTOM) == CUSTOM_SHA, 'custom fixture SHA')
        manifest_path = CASE/'host/evidence-v1/manifest.json'
        bundle_path = CASE/'host/evidence-v1/arrays.npz'
        m = json.loads(manifest_path.read_text())
        check(sha(bundle_path) == m['arrays_sha256'] and bundle_path.stat().st_size == m['arrays_bytes'], 'bundle identity')
        check(m['source_matrix_sha256'] == MATRIX_SHA and m['shared_custom_fixture_sha256'] == CUSTOM_SHA, 'provenance')
        check(m['source_selected_rows'] == list(range(192)) and m['source_nnz'] == 7180, 'selection')
        check(m['geometry'] == dict(nrows=192,ncols=192,width=8,height=8,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=24), 'geometry')
        check(m['capacities'] == dict(max_local_nnz=200,max_local_nnz_cols=24,max_local_nnz_rows=24), 'capacity metadata')
        check(m['numerical_contract']['depth'] == 34 and m['numerical_contract']['gamma_denominator'] == 16777182, 'gamma metadata')
        check(m['proposed_runtime_sequence'] == ['s','t','s','t'], 'sequence')
        with np.load(bundle_path, allow_pickle=False) as z:
            a = {k:z[k].copy() for k in z.files}
        check(set(a) == set(m['arrays']), 'array inventory')
        for key, v in a.items():
            rec = m['arrays'][key]
            check(v.shape == tuple(rec['shape']) and v.dtype.str == rec['dtype'] and v.nbytes == rec['raw_bytes'], 'schema:'+key)
        matrix = sparse.load_npz(SOURCE)[:192,:192].astype(np.float32).tocsr()
        check(matrix.has_canonical_format and matrix.nnz == 7180, 'source principal CSR')
        expected = source_coordinates(matrix)
        actual, counts = decode(a)
        check(actual == expected and len(actual) == 7180, 'native source coordinates/bits')
        custom = json.loads(CUSTOM.read_text())
        got_custom = {}
        for owner in custom['owners']:
            columns = owner['owned_columns'] + owner['halo_columns']
            for lane in range(3):
                row = owner['owned_columns'][lane]
                for k in range(owner['csr_rowptr'][lane], owner['csr_rowptr'][lane+1]):
                    key = (row, columns[owner['csr_combined_slots'][k]])
                    check(key not in got_custom, 'custom duplicate')
                    got_custom[key] = owner['csr_values_fp32_bits'][k]
        check(got_custom == expected, 'same custom principal matrix')
        g = np.arange(192)
        vectors = np.column_stack((np.float32(1+g/256),np.float32((-1.0)**g*(2+((37*g)%257)/128))))
        check(np.array_equal(a['global_rhs_bits'], vectors.view(np.uint32)), 'global vector formula')
        for rhs, label in enumerate(('s','t')):
            check(np.array_equal(vectors[:,rhs].copy().view(np.uint32), custom['global_rhs_'+label+'_bits']), 'shared vector:'+label)
        for y in range(8):
            for x in range(8):
                for lane in range(3):
                    ix, iy = 24*x+3*y+lane, 24*y+3*x+lane
                    check(a['native_x_global_ids'][y,x,lane] == ix and a['native_y_global_ids'][y,x,lane] == iy, 'vector owner maps')
                    for rhs, label in enumerate(('s','t')):
                        check(a['input_x_'+label][y,x,lane].view(np.uint32) == vectors[ix,rhs].view(np.uint32), 'input owner bits')
        numbers = numerical(a, matrix, vectors)
        source_hashes = {}
        for p in sorted((BASE/'source').rglob('*')):
            if p.is_file():
                rel = p.relative_to(BASE/'source')
                check(sha(CASE/'source'/rel) == sha(p), 'copied source:'+str(rel))
                source_hashes[str(rel)] = sha(p)
        check(len(source_hashes) == 11, 'source file count')
        mutations = []
        bad = {**a, 'input_mat_vals_buf':a['input_mat_vals_buf'].copy()}
        bad['input_mat_vals_buf'][0,0,0] = np.nextafter(bad['input_mat_vals_buf'][0,0,0], np.float32(np.inf))
        check(decode(bad)[0] != expected, 'coefficient mutation caught')
        mutations.append('one-ULP coefficient change rejected by exact source comparison')
        bad = {**a, 'exact_sum_numerators':a['exact_sum_numerators'].copy()}
        bad['exact_sum_numerators'][0,0] = str(int(bad['exact_sum_numerators'][0,0])+1)
        try:
            numerical(bad, matrix, vectors)
        except AssertionError as exc:
            check(str(exc) == 'exact reference sum', 'wrong mutation gate')
            mutations.append('one-quantum exact reference change rejected by independent rational sum')
        else:
            raise AssertionError('reference mutation escaped')
        result.update(status='PASS_INDEPENDENT_NATIVE192_BUNDLE',matrix_coordinates_checked=7180,
                      native_owners_checked=64,vector_owner_bit_checks=384,**numbers,
                      source_files=source_hashes,source_file_count=11,negative_controls=mutations,
                      manifest_sha256=sha(manifest_path),arrays_sha256=sha(bundle_path),
                      source_matrix_sha256=MATRIX_SHA,shared_custom_fixture_sha256=CUSTOM_SHA,
                      numerical_assumptions='Source single consumption, finite normal FP32 RNE; bound covers any legal owner addition ordering. Actual device result still required.',
                      reviewed_helper_metadata_caveat='Reused helper validate_captured rule text says gamma117 even after DEPTH/GAMMA override; authoritative saved manifest/oracle uses gamma34 and is independently verified.')
    except BaseException as exc:
        result['error'] = repr(exc)
    result['host_wall_seconds'] = time.perf_counter()-start
    result['audit_sha256'] = sha(__file__)
    with (OUT/'result.json').open('x') as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
    return 0 if result['status'].startswith('PASS') else 2


if __name__ == '__main__':
    raise SystemExit(main())
