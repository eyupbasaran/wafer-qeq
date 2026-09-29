"""Fixed-geometry structural census; no compiler, simulator, H product or solver.

The only numerical values inspected are frozen matrix coefficient bits for
exact inverse-permutation identity. Budget models are raw-object projections,
never linked-fit decisions. Run only after explicit review of this new script.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time

import numpy as np
from scipy import sparse

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GEOMETRIES = ((40, 25), (50, 30), (60, 25), (50, 40), (60, 50), (100, 30))
MATRIX = ROOT / 'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only/h32_csr.npz'
MANIFEST = MATRIX.with_name('manifest.json')
PERMUTATION = ROOT / 'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/permutation.npz'
HELPER = ROOT / 'continuation_research_20260912/full3000_operator_v1/partition_balance_v1/analyze.py'
BASELINE = ROOT / 'continuation_research_20260915/ordinary_specialization_v1/analysis-v2/result.json'
NATIVE = ROOT / 'continuation_research_20260915/ordinary_specialization_v1/fullgrid-source-v1/source/hypersparse_spmv/pe.csl'
PINS = {
    MATRIX: '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421',
    MANIFEST: '8a329fb656488e60bde7434143c3ab0021e81db9f12610b58467d303e21dee65',
    PERMUTATION: '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182',
    HELPER: '95c7fd2a76263c456310b28233919bb21543a0d93259046c994861d09f018265',
    BASELINE: '5c9788b555ba8ecc594367ef92d00106b85a45db1a08e88c102479be2fa6edfb',
    NATIVE: '7a2eff335842d9017520eddd8d07a03af89300cbb5754f5435fe700b3b042e58',
}
BASE_CAPS = (1380, 75, 120)
SELECTED_RAW = {0: 49094, 41: 50826, 519: 51094, 999: 50398}
LINKED_GATE = 48128


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_pins():
    for path, expected in PINS.items():
        require(path.is_file() and not path.is_symlink(), 'Regular pinned input: ' + str(path))
        require(sha(path) == expected, 'Exact input identity: ' + str(path))


def load_helper():
    require(sha(HELPER) == PINS[HELPER], 'Pinned counting helper')
    spec = importlib.util.spec_from_file_location('grid_fit_pinned_counts', HELPER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # Import definitions only; never call old main.
    return module


def matrix_bytes(z, c, r):
    require(all(type(v) is int and v >= 0 for v in (z, c, r)), 'Nonnegative integer capacities')
    return 6 * z + 6 * c + 2 * r + 6


def geometry_contract(n, width, height):
    require(all(type(v) is int and v > 0 for v in (n, width, height)), 'Positive integer dimensions')
    require(n % width == 0 and n % height == 0, 'Exact row and column bands')
    owners = width * height
    exact = n % owners == 0
    return dict(width=width, height=height, owners=owners,
                row_band=n // height, column_band=n // width,
                integral_native_owner_lanes=exact,
                lanes_per_owner=n // owners if exact else None,
                current_10bit_owner_tag_sufficient=owners <= 1024,
                retained_private_hq_gather_mask_fits_u32=height <= 32,
                padding_and_inactive_lane_masking_required=not exact)


def check_baseline(value):
    require(value['status'] == 'PASS_RECEIPT_AND_RAW_OBJECT_ACCOUNTING_ONLY', 'Raw accounting baseline')
    require(value['receipt_sha256'] == '994093e645a79982b3e07d2fb36e9e6e8ec95d6b99cfb5fe7e012cfd846b2dd6', 'Baseline receipt')
    objects = value['object_sets']['current']
    require(len(objects) == 4 and {v['owner'] for v in objects} == set(SELECTED_RAW), 'Four exact selected owners')
    for obj in objects:
        require(obj['raw_allocated_section_bytes'] == SELECTED_RAW[obj['owner']], 'Stored current raw total')
        for direction in ('north', 'south', 'east', 'west'):
            for kind, size in (('vals', 480), ('rows', 240)):
                name = f'spmv_mod.y_{kind}_{direction}_buf'
                matches = [s for s in obj['object_symbols'] if s['canonical_name'] == name]
                require(len(matches) == 1 and matches[0]['allocated'] and matches[0]['bytes'] == size,
                        'Exact surviving train buffer: ' + name)
    return max(SELECTED_RAW.values())


def memory_models(caps, selected_raw_max):
    z, c, r = caps
    base_bytes = matrix_bytes(*BASE_CAPS)
    current_bytes = matrix_bytes(z, c, r)
    matrix_saving = base_bytes - current_bytes
    # Four surviving native train buffers, each [R]f32 + [R]u16.
    train_saving = 4 * (4 + 2) * (BASE_CAPS[2] - r)
    matrix_only = selected_raw_max - matrix_saving
    matrix_and_trains = matrix_only - train_saving
    return dict(uniform_matrix_bytes_per_PE=current_bytes,
                matrix_bytes_saved_per_PE=matrix_saving,
                four_native_train_pairs_bytes_saved_per_PE=train_saving,
                matrix_only_selected_raw_projection_bytes=matrix_only,
                matrix_and_train_selected_raw_projection_bytes=matrix_and_trains,
                prospective_linked_endpoint_gate_bytes=LINKED_GATE,
                raw_model_minus_linked_gate_bytes=matrix_and_trains - LINKED_GATE,
                is_linked_endpoint=False, fit_proven=False,
                assumption='Only named array dimensions change; all other raw object bytes held constant.')


def summarize_case(helper, matrix, width, height, selected_raw_max):
    contract = geometry_contract(matrix.shape[0], width, height)
    counts = helper.block_counts(matrix, width, height)
    caps = tuple(int(counts[key].max()) for key in ('nnz', 'occupied_columns', 'occupied_rows'))
    result = dict(**contract, uniform_capacity=dict(Z=caps[0], C=caps[1], R=caps[2]),
                  statistics={key: helper.summary(arr) for key, arr in counts.items()},
                  independently_checked_blocks=width * height,
                  storage_model=memory_models(caps, selected_raw_max))
    return result, counts


def write_json(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    require(output.parent == HERE and not args.output.is_symlink(), 'Fresh direct child of owned directory')
    require(not output.exists(), 'No clobber or within-operation retry')
    verify_pins()
    output.mkdir(exist_ok=False)
    started = time.perf_counter()
    write_json(output / 'analysis-plan.json', dict(
        schema='grid-fit-fixed-seed0-structural-plan-v1', geometries=GEOMETRIES,
        producer_sha256=sha(__file__), plan_sha256=sha(HERE / 'PLAN.md'),
        source_pins={str(path.relative_to(ROOT)).replace('\\', '/'): digest for path, digest in PINS.items()},
        permutation_convention='new_to_old[new]=old; H_new=H_old[p,:][:,p]',
        no_random_search=True, no_compiler_or_runtime=True))
    helper = load_helper()
    selected_raw_max = check_baseline(json.loads(BASELINE.read_text(encoding='utf8')))
    meta = json.loads(MANIFEST.read_text(encoding='utf8'))
    require((meta['n'], meta['nnz'], meta['case_id']) == (3000, 1259670, 'R1_997'), 'Frozen matrix case')
    original = sparse.load_npz(MATRIX)
    helper.validate_csr(original)
    require(original.shape == (3000, 3000) and original.nnz == 1259670, 'Actual exact shape and NNZ')
    with np.load(PERMUTATION, allow_pickle=False) as data:
        require(set(data.files) == {'new_to_old', 'old_to_new'}, 'Permutation archive keys')
        p = data['new_to_old'].copy()
        inverse = data['old_to_new'].copy()
    require(p.shape == inverse.shape == (3000,) and p.dtype.kind in 'iu' and inverse.dtype.kind in 'iu',
            'Integer permutation arrays')
    require(np.array_equal(np.sort(p), np.arange(3000)), 'Permutation bijection')
    require(np.array_equal(inverse[p], np.arange(3000)), 'Stored inverse identity')
    matrix = original[p, :][:, p].tocsr()
    matrix.sort_indices()
    helper.validate_csr(matrix)
    inverse_proof = helper.inverse_checks(original, matrix, p)
    results, arrays = [], {}
    for width, height in GEOMETRIES:
        result, counts = summarize_case(helper, matrix, width, height, selected_raw_max)
        if (width, height) == (40, 25):
            require(tuple(result['uniform_capacity'].values()) == BASE_CAPS, 'Frozen baseline capacities')
        results.append(result)
        arrays.update({f'w{width}_h{height}_{key}': arr for key, arr in counts.items()})
        print(json.dumps(result, sort_keys=True, allow_nan=False), flush=True)
    with (output / 'block-counts.npz').open('xb') as handle:
        np.savez_compressed(handle, **arrays)
    verify_pins()
    write_json(output / 'result.json', dict(
        schema='grid-fit-fixed-seed0-structural-result-v1', status='PASS_STRUCTURAL_CENSUS_ONLY_UNCOMPILED',
        cases=results, inverse_proof=inverse_proof,
        selected_raw_reference_bytes=selected_raw_max, selected_raw_reference_is_full_grid_maximum=False,
        matrix_formula_bytes='6*Z+6*C+2*R+6', four_native_train_pairs_formula_bytes='24*R',
        compiler_invocations=0, simulator_invocations=0, H_products=0, solver_runs=0,
        linked_fit_proven=False, numerical_correctness_proven=False, performance_gain_proven=False,
        limitations=[
            'No generated source, actual SDK repacking, compiled layout or runtime qualification here.',
            'Raw object sums are not linked endpoints; changing geometry can also change code and alignment.',
            'Four old selected owners do not bound a new full-grid maximum.',
            'Every enlarged grid needs owner-tag repacking; geometry-specific ownership schedules need regeneration.',
            'Local lane count, diagnostic ABI and floating-point association require separate review.',
            'Increasing PE count changes resource budget and does not establish a same-resource speedup.',
            'The height>32 flag concerns retained private HQ masks; ordinary-only reachability requires separate review.'
        ], artifacts={'block-counts.npz': sha(output / 'block-counts.npz')},
        elapsed_seconds=time.perf_counter() - started))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
