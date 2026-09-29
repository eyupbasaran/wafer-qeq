"""Exclusive offline source/capacity inventory; no SDK import or execution.

This deliberately does not call upstream preprocessing or construct a baseline
input bundle. Large fixture generation is a separate gate.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from scipy import sparse


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not bool(ok):
        raise ValueError(message)


def inspect(root):
    root = Path(root).resolve()
    baseline = root / 'profiling_20260905/sdk_spmv_baseline_v1'
    spec = importlib.util.spec_from_file_location('pinned_sdk_host_source', baseline / 'upstream.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    upstream = module.authenticate(baseline / 'vendor-v1')
    candidate = baseline / 'stage_c_v2/package-v1/source'
    diagnostic = baseline / 'stage_c_v2/compiler_diagnostic_v1/evidence/source'
    ledger_path = baseline / 'stage_c_v2/package-v1/port-manifest.json'
    ledger = json.loads(ledger_path.read_bytes())
    records = {}
    for relative, official_bytes in upstream.items():
        path = candidate / relative
        raw = path.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        require(h == ledger['files'][relative]['sha256'], 'Candidate ledger mismatch: ' + relative)
        require(len(raw) == ledger['files'][relative]['bytes'], 'Candidate size mismatch: ' + relative)
        require(raw == (diagnostic / relative).read_bytes(), 'Compiler-diagnostic source differs: ' + relative)
        records[relative] = {'bytes': len(raw), 'candidate_sha256': h,
                             'official_sha256': hashlib.sha256(official_bytes).hexdigest(),
                             'changed_from_official': raw != official_bytes,
                             'matches_compiler_diagnostic': True}
    source = root / 'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
    source_hash = digest(source)
    require(source_hash == '7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236', 'Source CSR identity')
    h64 = sparse.load_npz(source)
    require(sparse.isspmatrix_csr(h64) and h64.shape == (3000, 3000), 'Source CSR shape/type')
    require(h64.has_canonical_format and np.isfinite(h64.data).all(), 'Source CSR canonical/finite')
    h32 = h64.astype(np.float32)
    require(h32.nnz == h64.nnz and np.array_equal(h32.indices, h64.indices)
            and np.array_equal(h32.indptr, h64.indptr), 'Quantization changed pattern')
    rows = np.repeat(np.arange(3000, dtype=np.int64), np.diff(h32.indptr))
    cols = h32.indices.astype(np.int64)
    block = (rows // 120) * 40 + cols // 75
    nnz = np.bincount(block, minlength=1000)
    nzrows = np.bincount(np.unique(block * 120 + rows % 120) // 120, minlength=1000)
    nzcols = np.bincount(np.unique(block * 75 + cols % 75) // 75, minlength=1000)
    max_terms = int(np.bincount(rows * 40 + cols // 75, minlength=120000).max())
    K, C, R = (int(a.max()) for a in (nnz, nzcols, nzrows))
    require((K, C, R) == (2213, 75, 120), 'Prospective capacities disagree')
    require(np.all(nnz > 0), 'Unexpected empty blocks')
    wire_extents = {'mat_vals_buf': K, 'mat_rows_buf': K, 'mat_col_loc_buf': C,
                    'mat_col_len_buf': C, 'mat_col_idx_buf': C, 'y_rows_init_buf': R,
                    'local_nnz': 1, 'local_nnz_cols': 1, 'local_nnz_rows': 1,
                    'x_tx_buf': 3, 'y_local_buf': 3}
    manifest_path = root / 'overnight_research_20260910/water_spmv_v1/host/evidence-v1/manifest.json'
    arrays_path = manifest_path.with_name('arrays.npz')
    require(digest(manifest_path) == '21e83d5dc6ca68521aa9a426ab374d3a2a24cdca48aba37a109c16a1e0132a2c', 'Custom fixture manifest identity')
    require(digest(arrays_path) == '33b104fa435d8c75d1be2eefd0adda7bb722a86aab8e8a5d5139fa990c5c39a9', 'Custom fixture array identity')
    g = np.arange(3000)
    expected = [np.float32(1 + g / 256),
                np.float32(np.where(g % 2 == 0, 1, -1) * (2 + ((37 * g) % 257) / 128))]
    rhs_hashes = {}
    with np.load(arrays_path, allow_pickle=False) as bundle:
        for name, vector in zip(('s', 't'), expected):
            bits = bundle['global_rhs_' + name + '_bits']
            require(np.array_equal(bits, vector.view(np.uint32)), 'Frozen RHS formula mismatch')
            rhs_hashes[name] = hashlib.sha256(bits.tobytes()).hexdigest()
    locations_x, locations_y = [], []
    for index in g:
        px, remainder = divmod(int(index), 75)
        py, lane = divmod(remainder, 3)
        locations_x.append((py * 40 + px, lane))
        py, remainder = divmod(int(index), 120)
        px, lane = divmod(remainder, 3)
        locations_y.append((py * 40 + px, lane))
    moved = sum(x[0] != y[0] for x, y in zip(locations_x, locations_y))
    prior_files = ['adapter.py', 'upstream.py', 'stage_b_v1/native_harness.py',
                   'stage_b_v1/numerics.py', 'stage_c_v2/package-v1/sdk_adapter.py',
                   'stage_c_v2/compiler_diagnostic_v1/evidence/completed.json',
                   'stage_c_v2/compiler_diagnostic_v1/MEMORY_REVIEW.json']
    require(digest(source) == source_hash, 'Source changed during inventory')
    return {
        'schema': 'sdk-water-native-offline-source-inventory-v1',
        'status': 'SOURCE_AND_STRUCTURAL_INVENTORY_ONLY',
        'upstream_commit': module.COMMIT,
        'upstream_manifest_sha256': module.MANIFEST_SHA256,
        'candidate_root': str(candidate), 'compiler_diagnostic_source_root': str(diagnostic),
        'port_manifest_sha256': digest(ledger_path), 'source_files': records,
        'reviewed_host_files': {p: digest(baseline / p) for p in prior_files},
        'source_csr_sha256': source_hash, 'source_nnz': int(h32.nnz),
        'quantization_max_abs': float(np.max(np.abs(h64.data - h32.data.astype(np.float64)))),
        'geometry': {'n': 3000, 'width': 40, 'height': 25, 'block_rows': 120,
                     'block_columns': 75, 'local_input_length': 3, 'local_output_length': 3},
        'capacities': {'max_local_nnz': K, 'max_local_nnz_cols': C, 'max_local_nnz_rows': R},
        'empty_blocks': int(np.count_nonzero(nnz == 0)), 'max_terms_per_row_per_block': max_terms,
        'per_pe': [{'owner': i, 'nnz': int(nnz[i]), 'nnz_columns': int(nzcols[i]),
                    'nnz_rows': int(nzrows[i])} for i in range(1000)],
        'native_export_extents': wire_extents,
        'matrix_host_wire_bytes': 4 * 1000 * sum(v for k, v in wire_extents.items() if k not in ('x_tx_buf', 'y_local_buf')),
        'listed_native_arrays_bytes_per_pe': 6*K + 6*C + 20*3 + 26*R + 4*3,
        'uniform_matrix_and_counts_data_bytes_per_pe': 6*K + 6*C + 2*R + 6,
        'logical_input_words_changing_owner_per_rhs': moved,
        'logical_input_words_changing_owner_for_pair': 2*moved,
        'rhs_bits_sha256': rhs_hashes, 'custom_manifest_sha256': digest(manifest_path),
        'custom_arrays_sha256': digest(arrays_path),
        'prospective_numerical_depth': {'product': 1, 'local_accumulations': 75,
                                        'north_south_merge': 1, 'output_accumulations': 40, 'total': 117},
        'limits': ['No upstream preprocessing executed.', 'No baseline fixture generated.',
                   'No compile, SDK import, simulator, SSH or device action.',
                   'Listed-array byte count is not an executable fit proof.',
                   'No performance, solver, charge-accuracy or stock-equivalence claim.']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workspace', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    require(not args.output_dir.exists(), 'Output must be fresh')
    result = inspect(args.workspace)
    args.output_dir.mkdir(parents=True, exist_ok=False)
    with (args.output_dir / 'inventory.json').open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
        handle.write('\n')
    print(json.dumps({k: result[k] for k in ('status', 'source_nnz', 'capacities',
                     'max_terms_per_row_per_block', 'matrix_host_wire_bytes',
                     'listed_native_arrays_bytes_per_pe', 'logical_input_words_changing_owner_per_rhs')}))


if __name__ == '__main__':
    main()
