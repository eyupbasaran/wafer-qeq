"""Bounded local symmetric-permutation structural evidence; no science runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT / 'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only'
SOURCE_SHA = '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
MANIFEST_SHA = '8a329fb656488e60bde7434143c3ab0021e81db9f12610b58467d303e21dee65'
BASE_MEMORY = HERE.parent / 'compile-v3/retrieved/memory.json'
BASE_MEMORY_SHA = '8295cbf22ac5b865565ee896fa210640230f643233ff03827062936c847b8b9d'
CASES = (('identity', None), ('seed_0', 0), ('seed_1', 1), ('seed_2', 2))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def array_sha(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def coordinates(matrix):
    rows = np.repeat(np.arange(matrix.shape[0], dtype=np.int64), np.diff(matrix.indptr))
    return rows, matrix.indices.astype(np.int64, copy=False)


def validate_csr(matrix):
    require(sparse.isspmatrix_csr(matrix), 'CSR matrix required')
    require(matrix.shape[0] == matrix.shape[1], 'Square matrix required')
    require(matrix.dtype == np.float32, 'Exact FP32 source required')
    require(matrix.has_sorted_indices and matrix.has_canonical_format, 'Sorted unique CSR required')
    require(np.all(np.isfinite(matrix.data)) and np.all(matrix.data != 0), 'Finite explicit nonzero entries required')


def inverse_checks(original, permuted, permutation):
    """Sparse inverse and independently keyed coordinate recovery, all entries."""
    n = original.shape[0]
    require(np.array_equal(np.sort(permutation), np.arange(n)), 'Bijection required')
    require(permuted.nnz == original.nnz, 'NNZ preserved')
    inverse = np.empty(n, dtype=np.int64)
    inverse[permutation] = np.arange(n)
    restored = permuted[inverse, :][:, inverse].tocsr()
    restored.sort_indices()
    require(np.array_equal(restored.indptr, original.indptr), 'CSR inverse row offsets')
    require(np.array_equal(restored.indices, original.indices), 'CSR inverse column indices')
    require(np.array_equal(restored.data.view(np.uint32), original.data.view(np.uint32)), 'CSR inverse coefficient bits')
    old_rows, old_cols = coordinates(original)
    new_rows, new_cols = coordinates(permuted)
    recovered_keys = permutation[new_rows] * n + permutation[new_cols]
    order = np.argsort(recovered_keys, kind='stable')
    require(np.array_equal(recovered_keys[order], old_rows * n + old_cols), 'Independent inverse coordinate keys')
    require(np.array_equal(permuted.data.view(np.uint32)[order], original.data.view(np.uint32)), 'Independent inverse coefficient bits')
    return dict(csr_inverse_exact=True, independent_coordinate_inverse_exact=True,
                fp32_coefficients_checked=int(original.nnz), permutation_sha256=array_sha(permutation),
                reordered_csr_sha256={key: array_sha(value) for key, value in
                    (('indptr', permuted.indptr), ('indices', permuted.indices), ('fp32_bits', permuted.data.view(np.uint32)))})


def block_counts(matrix, width, height):
    n = matrix.shape[0]
    require(n % width == 0 and n % height == 0, 'Exact row and column bands')
    rb, cb = n // height, n // width
    rows, cols = coordinates(matrix)
    ids = (rows // rb) * width + cols // cb
    nnz = np.bincount(ids, minlength=width * height).reshape(height, width)
    columns = np.bincount((rows // rb) * n + cols, minlength=height * n).reshape(height, width, cb)
    rows_by_column_band = np.bincount(rows * width + cols // cb, minlength=n * width).reshape(height, rb, width)
    result = dict(nnz=nnz, occupied_columns=np.count_nonzero(columns, axis=2),
                  occupied_rows=np.count_nonzero(rows_by_column_band, axis=1),
                  max_column_nnz=np.max(columns, axis=2))
    require(int(nnz.sum()) == matrix.nnz, 'Block NNZ total')
    # Independently compute every block using CSR slicing and sparse axis counts.
    for y in range(height):
        band = matrix[y * rb:(y + 1) * rb, :]
        for x in range(width):
            block = band[:, x * cb:(x + 1) * cb]
            column_sizes = np.asarray(block.getnnz(axis=0)).reshape(-1)
            row_sizes = np.asarray(block.getnnz(axis=1)).reshape(-1)
            independent = (block.nnz, int(np.count_nonzero(column_sizes)),
                           int(np.count_nonzero(row_sizes)), int(column_sizes.max(initial=0)))
            actual = tuple(int(result[key][y, x]) for key in ('nnz', 'occupied_columns', 'occupied_rows', 'max_column_nnz'))
            require(actual == independent, f'Independent block count at x={x},y={y}')
    return result


def summary(values):
    return dict(min=int(values.min()), mean=float(values.mean()), max=int(values.max()), total=int(values.sum()))


def write_json(path, value):
    with Path(path).open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    require(args.output.resolve().parent == HERE, 'Fresh output inside owned directory only')
    args.output.mkdir(exist_ok=False)
    start = time.perf_counter()
    require(sha(SOURCE / 'h32_csr.npz') == SOURCE_SHA, 'Frozen full H32 identity')
    require(sha(SOURCE / 'manifest.json') == MANIFEST_SHA, 'Frozen matrix manifest identity')
    require(sha(BASE_MEMORY) == BASE_MEMORY_SHA, 'Observed baseline memory identity')
    manifest = json.loads((SOURCE / 'manifest.json').read_text())
    require((manifest['n'], manifest['nnz'], manifest['case_id']) == (3000, 1259670, 'R1_997'), 'Exact frozen matrix case')
    # All choices and producer identities are recorded before loading/counting H.
    write_json(args.output / 'analysis-plan.json', dict(cases=CASES, plan_sha256=sha(HERE / 'PLAN.md'),
        producer_sha256=sha(__file__), source_matrix_sha256=SOURCE_SHA, numpy_version=np.__version__,
        permutation_convention='p[new_index]=old_index; H_new=H_old[p,:][:,p]'))
    matrix = sparse.load_npz(SOURCE / 'h32_csr.npz')
    validate_csr(matrix)
    require(matrix.shape == (3000, 3000) and matrix.nnz == 1259670, 'Exact actual shape and NNZ')
    baseline = json.loads(BASE_MEMORY.read_text())
    compute = [image for image in baseline['images'] if Path(image['file']).parent.as_posix() == 'bin']
    old_end = max(image['low_memory_end'] for image in compute)
    require(old_end == 48320 and len(compute) == 1000, 'Observed full compute baseline')
    results, arrays = [], {}
    for name, seed in CASES:
        p = np.arange(3000, dtype=np.int64) if seed is None else np.random.default_rng(seed).permutation(3000)
        reordered = matrix[p, :][:, p].tocsr()
        reordered.sort_indices()
        validate_csr(reordered)
        checks = inverse_checks(matrix, reordered, p)
        counts = block_counts(reordered, 40, 25)
        z, c, r = (int(counts[key].max()) for key in ('nnz', 'occupied_columns', 'occupied_rows'))
        data_bytes = 6 * z + 6 * c + 2 * r + 6
        if seed is None:
            require((z, c, r, data_bytes) == (2165, 75, 120, 13686), 'Frozen baseline capacities corroborated')
        stats = {key: summary(value) for key, value in counts.items()}
        result = dict(case=name, seed=seed, all_inverse_checks=checks, nnz=int(reordered.nnz),
            blocks_independently_checked=1000, statistics=stats,
            mean_block_nnz_over_max=float(counts['nnz'].mean() / z),
            max_block_nnz_over_mean=float(z / counts['nnz'].mean()),
            uniform_array_capacity=dict(Z=z, C=c, R=r), uniform_matrix_array_bytes_per_PE=data_bytes,
            raw_matrix_array_bytes_saved_per_PE=13686-data_bytes,
            projected_max_static_end_unchanged_other_bytes=old_end + data_bytes-13686,
            projected_min_static_headroom_unchanged_other_bytes=49152-old_end-data_bytes+13686,
            projection_is_compiled_measurement=False)
        results.append(result)
        arrays[name + '_permutation_new_to_old'] = p
        arrays.update({name + '_' + key: value for key, value in counts.items()})
        print(json.dumps({key: result[key] for key in ('case', 'uniform_array_capacity', 'uniform_matrix_array_bytes_per_PE',
             'raw_matrix_array_bytes_saved_per_PE', 'projected_min_static_headroom_unchanged_other_bytes')}, sort_keys=True), flush=True)
    with (args.output / 'permutations-and-block-counts.npz').open('xb') as f:
        np.savez_compressed(f, **arrays)
    require(sha(SOURCE / 'h32_csr.npz') == SOURCE_SHA and sha(SOURCE / 'manifest.json') == MANIFEST_SHA, 'Frozen input postcheck')
    result = dict(status='PASS_FULL3000_FIXED_SYMMETRIC_PERMUTATION_STRUCTURE',
        source_matrix_sha256=SOURCE_SHA, source_manifest_sha256=MANIFEST_SHA, case_id='R1_997',
        source_matrix_shape=[3000, 3000], source_matrix_nnz=1259670,
        width=40, height=25, row_band=120, column_band=75,
        selection='All predeclared identity/seed0/seed1/seed2 cases reported; no seed selected for execution',
        interpretation='Structural counts and unchanged-other-bytes memory model only; no compiler, runtime, speedup, solver or novelty claim.',
        memory_formula_bytes='6*Z + 6*C + 2*R + 6',
        observed_baseline_memory_sha256=BASE_MEMORY_SHA, observed_baseline_max_static_end=old_end,
        observed_baseline_min_static_headroom=49152-old_end,
        baseline_208_bytes_means='Earlier estimated gain from NNZ padding removal; not current total headroom.',
        compiled_or_simulated=False, scientific_outcomes_accessed=False, vectors_loaded_or_solved=False,
        complete_inverse_checks_all_cases=True, cases=results,
        caveats=['Random symmetric permutation is a standard baseline, not a novel partitioning algorithm.',
                 'A coordinate permutation preserves the matrix under relabeling; reordered FP32 summations can differ.',
                 'Locality, message volume, communication contention and end-to-end performance remain unmeasured.',
                 'Static-end model assumes identical code, metadata, alignment, stack and every other allocation.',
                 'One frozen frame and three fixed seeds do not establish generality.'],
        artifacts={'permutations-and-block-counts.npz': sha(args.output / 'permutations-and-block-counts.npz')},
        elapsed_seconds=time.perf_counter()-start)
    write_json(args.output / 'result.json', result)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
