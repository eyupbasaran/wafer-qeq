"""Generate a separate fixed-seed permutation compile-only candidate."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time

import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
ROOT = HERE.parents[2]
FROZEN = ROOT / 'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only'
PINS = {
    'h32_csr.npz': '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421',
    'manifest.json': '8a329fb656488e60bde7434143c3ab0021e81db9f12610b58467d303e21dee65',
    'solver-inputs.npz': '6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331',
}
BALANCE_ARCHIVE = PARENT / 'partition_balance_v1/evidence-v1/permutations-and-block-counts.npz'
BALANCE_SHA = '19885e450259ea498080d19338e76e463412b0c6854b164c6b3ecd433d57936f'
PRELOADED_SHA = 'a0a8cc364ea48b18397e6448c9fb2d767ad6db6da08512b7e9fc66b28f75f457'
OLD_INPUT_SHA = '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
CAPACITY_BEFORE = b'@comptime_assert(max_local_nnz == 2165 and max_local_nnz_cols == 75 and max_local_nnz_rows == 120);'
CAPACITY_AFTER = CAPACITY_BEFORE.replace(b'2165', b'1380')
MATRIX = {
    'mat_vals_buf': (1380, 'f4', 'max_local_nnz', 'f32'),
    'mat_rows_buf': (1380, 'u2', 'max_local_nnz', 'u16'),
    'mat_col_idx_buf': (75, 'u2', 'max_local_nnz_cols', 'u16'),
    'mat_col_loc_buf': (75, 'u2', 'max_local_nnz_cols', 'u16'),
    'mat_col_len_buf': (75, 'u2', 'max_local_nnz_cols', 'u16'),
    'y_rows_init_buf': (120, 'u2', 'max_local_nnz_rows', 'u16'),
    'local_nnz': (1, 'u2', '1', 'u16'),
    'local_nnz_cols': (1, 'u2', '1', 'u16'),
    'local_nnz_rows': (1, 'u2', '1', 'u16'),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def sha(path):
    return identity(Path(path).read_bytes())['sha256']


def load(path, digest, name):
    need(sha(path) == digest, 'Pinned helper: ' + name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def json_write(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')


def patch_capacity(raw):
    need(raw.count(CAPACITY_BEFORE) == 1 and CAPACITY_AFTER not in raw, 'One exact original capacity assertion')
    new = raw.replace(CAPACITY_BEFORE, CAPACITY_AFTER, 1)
    need(new.replace(CAPACITY_AFTER, CAPACITY_BEFORE, 1) == raw, 'Only capacity assertion changed')
    return new


def original_coordinate_check(arrays, permutation, original, width=40, height=25):
    """Decode all packed active slots directly into original coordinate space."""
    n = original.shape[0]
    need(n % width == 0 and n % height == 0, 'Exact block coverage')
    need(np.array_equal(np.sort(permutation), np.arange(n)), 'Permutation bijection')
    rb, cb = n // height, n // width
    recovered_keys, recovered_bits = [], []
    padding_words = {name: 0 for name in MATRIX}
    for y in range(height):
        for x in range(width):
            nz, nc, nr = (int(arrays[key][y, x, 0]) for key in ('local_nnz', 'local_nnz_cols', 'local_nnz_rows'))
            need(0 <= nz <= arrays['mat_vals_buf'].shape[2] and
                 0 <= nc <= arrays['mat_col_idx_buf'].shape[2] and
                 0 <= nr <= arrays['y_rows_init_buf'].shape[2], 'Count bounds')
            row_map = arrays['y_rows_init_buf'][y, x, :nr].astype(np.int64)
            col_map = arrays['mat_col_idx_buf'][y, x, :nc].astype(np.int64)
            need(np.all(row_map < rb) and np.all(np.diff(row_map) > 0), 'Distinct sorted local rows')
            need(np.all(col_map < cb) and np.all(np.diff(col_map) > 0), 'Distinct sorted local columns')
            offset = 0
            for column in range(nc):
                begin = int(arrays['mat_col_loc_buf'][y, x, column])
                length = int(arrays['mat_col_len_buf'][y, x, column])
                need(begin == offset and length > 0 and begin + length <= nz, 'Exact consecutive column ownership')
                indices = arrays['mat_rows_buf'][y, x, begin:begin+length].astype(np.int64)
                need(np.all(indices < nr) and np.all(np.diff(indices) > 0), 'Valid unique rows in column')
                old_rows = permutation[y * rb + row_map[indices]]
                old_col = permutation[x * cb + col_map[column]]
                recovered_keys.append(old_rows * n + old_col)
                recovered_bits.append(arrays['mat_vals_buf'][y, x, begin:begin+length].view(np.uint32).copy())
                offset += length
            need(offset == nz, 'All active slots consumed exactly once')
            used = dict(mat_vals_buf=nz, mat_rows_buf=nz, mat_col_idx_buf=nc,
                        mat_col_loc_buf=nc, mat_col_len_buf=nc, y_rows_init_buf=nr,
                        local_nnz=1, local_nnz_cols=1, local_nnz_rows=1)
            for name, length in used.items():
                tail = arrays[name][y, x, length:]
                need(not np.any(tail.view(np.uint8)), 'Zero padding: ' + name)
                padding_words[name] += tail.size
    keys, bits = np.concatenate(recovered_keys), np.concatenate(recovered_bits)
    order = np.argsort(keys, kind='stable')
    wanted_rows = np.repeat(np.arange(n, dtype=np.int64), np.diff(original.indptr))
    wanted_keys = wanted_rows * n + original.indices
    need(len(keys) == original.nnz and np.array_equal(keys[order], wanted_keys), 'Every original coordinate recovered once')
    need(np.array_equal(bits[order], original.data.view(np.uint32)), 'Every original FP32 coefficient bit recovered')
    return dict(independent_native_decode_to_original_coordinates=True,
                recovered_entries=int(len(keys)), coefficient_bits_exact=True,
                all_inactive_padding_bits_zero=True, padding_words_by_array=padding_words)


def main():
    started = time.perf_counter()
    baseline_inputs = {name: identity((FROZEN/name).read_bytes()) for name in PINS}
    need(all(baseline_inputs[name]['sha256'] == digest for name, digest in PINS.items()), 'Frozen input identities')
    need(sha(BALANCE_ARCHIVE) == BALANCE_SHA, 'Exact previously reported permutation archive')
    need(sha(PARENT/'preloaded_v1/initializer-manifest.json') == PRELOADED_SHA, 'Preloaded baseline source manifest')
    need(sha(PARENT/'input-v1/arrays.npz') == OLD_INPUT_SHA, 'Original operator input archive')
    bundle = load(ROOT/'overnight_research_20260910/sdk_baseline_v1/host/native_bundle.py',
                  'a73f9eb244d96bcbf041e691bcadec644aa4c63b8c41df3a08185d3534971ea0', 'permutation_native_bundle')
    prepare = load(PARENT/'prepare_fixture.py',
                   '32523bb3fd98ddcf751664e6568be412b6e8be005f0cd12fe0182c726b7dc3e0', 'permutation_input_helper')
    emitter = load(PARENT/'preloaded_v1/generate.py',
                   '1fcab0e4262d655ff3d2a15d3ee5ecc106d0c6ccf685e34f32c1b2cb71fc1350', 'permutation_initializer_emitter')
    with np.load(BALANCE_ARCHIVE, allow_pickle=False) as archive:
        p = archive['seed_0_permutation_new_to_old'].copy()
    need(p.dtype == np.int64 and np.array_equal(p, np.random.default_rng(0).permutation(3000)), 'Exact predeclared stored seed0 permutation')
    inverse = np.empty(3000, dtype=np.int64)
    inverse[p] = np.arange(3000)
    with (HERE/'permutation.npz').open('xb') as f:
        np.savez_compressed(f, new_to_old=p, old_to_new=inverse)
    original = sparse.load_npz(FROZEN/'h32_csr.npz')
    bundle.validate_csr(original)
    need(original.shape == (3000, 3000) and original.nnz == 1259670, 'Exact matrix size')
    matrix = original[p, :][:, p].tocsr()
    matrix.sort_indices()
    restored = matrix[inverse, :][:, inverse].tocsr()
    restored.sort_indices()
    need(np.array_equal(restored.indptr, original.indptr) and np.array_equal(restored.indices, original.indices)
         and np.array_equal(restored.data.view(np.uint32), original.data.view(np.uint32)), 'Bit-exact CSR inverse')
    with np.load(FROZEN/'solver-inputs.npz', allow_pickle=False) as values:
        need(set(values.files) == {'chi', 'B', 'w'}, 'Source vector inventory')
        original_rhs = prepare.vectors(values['chi'].copy())
    with np.load(PARENT/'input-v1/arrays.npz', allow_pickle=False) as previous:
        need(np.array_equal(original_rhs.view(np.uint32), previous['global_rhs_bits']), 'Same original chi/probe inputs')
    rhs = original_rhs[p].copy()
    need(np.array_equal(rhs[inverse].view(np.uint32), original_rhs.view(np.uint32)), 'Both vector inputs inverse bit check')
    print('Frozen H32 and stored seed0 authenticated; exact packing begins.', flush=True)
    upstream, adapter = bundle.load_helpers()
    info, _, report = bundle.pack_matrix(matrix, 40, 25, upstream, adapter)
    caps = {name:int(info[name]) for name in ('max_local_nnz', 'max_local_nnz_cols', 'max_local_nnz_rows')}
    need(tuple(caps.values()) == (1380, 75, 120), 'Exact reported seed0 capacities')
    arrays = {name: info[name].copy() for name in MATRIX}
    original_check = original_coordinate_check(arrays, p, original)
    for name, (extent, kind, _, _) in MATRIX.items():
        need(arrays[name].shape == (25, 40, extent) and arrays[name].dtype == np.dtype(kind), 'Closed candidate ABI')
    input_dir = HERE/'input-v1'
    input_dir.mkdir(exist_ok=False)
    packed = {'input_'+name: value for name,value in arrays.items()}
    packed['global_rhs_bits'] = rhs.view(np.uint32).copy()
    with (input_dir/'arrays.npz').open('xb') as f:
        np.savez_compressed(f, **packed)
    archive_identity = identity((input_dir/'arrays.npz').read_bytes())
    input_manifest = dict(status='PASS_PERMUTED_INPUT_ONLY_ORIGINAL_COORDINATE_AND_WIRE_ROUNDTRIP',
        schema='full3000-permuted-operator-input-v1', source_inputs=baseline_inputs,
        n=3000, nnz=1259670, width=40, height=25, capacities=caps,
        seed=0, permutation=identity((HERE/'permutation.npz').read_bytes()),
        permutation_convention='p[new]=old; H_new=H_old[p,:][:,p]; input_new=input_old[p]',
        input_labels=['chi','probe'], probe_definition='Original-label signed odd dyadic probe, permuted with the same p; not regenerated from new row indices.',
        array_archive=archive_identity,
        arrays={name:dict(shape=list(a.shape), dtype=a.dtype.str, raw_bytes=a.nbytes,
                         raw_sha256=identity(a.tobytes())['sha256']) for name,a in packed.items()},
        roundtrip_report=report, independent_original_coordinate_check=original_check,
        vector_inverse_bit_checks=6000, H_products=0, solves=0, numerical_outputs_generated=False,
        producer=identity(Path(__file__).read_bytes()), packing_helper=identity(Path(bundle.__file__).read_bytes()))
    json_write(input_dir/'manifest.json', input_manifest)
    original_sources = emitter.original_sources()
    baseline_manifest = json.loads((PARENT/'preloaded_v1/initializer-manifest.json').read_text())
    files = {}
    for name in original_sources:
        raw = (PARENT/'preloaded_v1/source'/name).read_bytes()
        need(identity(raw) == baseline_manifest['sources'][name], 'Exact preloaded ancestor source: '+name)
        files[name] = raw
    # Prove existing arithmetic ancestry with the original reversible initializer mechanics.
    kernel, replacements = emitter.patch_kernel(original_sources['kernel.csl'])
    layout, layout_proof = emitter.patch_layout(original_sources['layout.csl'])
    need(kernel == files['kernel.csl'] and layout == files['layout.csl'], 'Regenerated baseline source agrees')
    baseline_source_ids = {name:identity(raw) for name,raw in files.items()}
    files['kernel.csl'] = patch_capacity(files['kernel.csl'])
    target = HERE/'source'
    target.mkdir(exist_ok=False)
    for name,raw in files.items():
        path = target/name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
    # Only this imported in-memory emitter instance uses the new data extents.
    # No frozen emitter source or manifest is modified.
    emitter.MATRIX = dict(MATRIX)
    tiles, seen = [], set()
    matrix_dir = target/'matrix'
    matrix_dir.mkdir()
    for owner in range(1000):
        raw,specs,payload = emitter.module_bytes(arrays, owner)
        emitter.verify_emitted_module(raw, arrays, owner)
        need(payload not in seen, 'Unique full tile payload')
        seen.add(payload)
        name = 'matrix/pe_%04d.csl' % owner
        with (target/name).open('xb') as f:
            f.write(raw)
        files[name] = raw
        y,x = divmod(owner,40)
        tiles.append(dict(owner=owner, x=x, y=y, module=name, payload_sha256=payload, arrays=specs))
    totals = dict(logical_elements_checked=sum(t['arrays'][name]['extent'] for t in tiles for name in MATRIX),
                  matrix_bytes_checked=sum(t['arrays'][name]['bytes'] for t in tiles for name in MATRIX))
    need(totals == dict(logical_elements_checked=3108000,matrix_bytes_checked=8976000), 'Complete candidate initializer sizes')
    need(baseline_inputs == {name:identity((FROZEN/name).read_bytes()) for name in PINS}, 'Frozen inputs unchanged')
    need(sha(PARENT/'preloaded_v1/initializer-manifest.json') == PRELOADED_SHA, 'Preserved ancestor manifest')
    manifest = dict(schema='full3000-public-csl-permuted-matrix-v1',
        status='PASS_GENERATED_EXACT_PERMUTED_STATIC_MATRIX_SOURCES_ONLY',
        seed=0, selection='First of three predeclared reported seeds; also lowest observed max block NNZ; exploratory structural choice.',
        input_archive=archive_identity, input_manifest=identity((input_dir/'manifest.json').read_bytes()),
        permutation=identity((HERE/'permutation.npz').read_bytes()),
        source_matrix_sha256=PINS['h32_csr.npz'], original_coordinate_check=original_check,
        width=40,height=25,n=3000,nnz=1259670,capacities=caps,
        matrix_symbol_order=list(MATRIX), **totals, tile_count=1000, unique_tile_payloads=1000, tiles=tiles,
        compile_source_receipt_sha256=emitter.COMPILE_RECEIPT,
        preloaded_ancestor_manifest_sha256=PRELOADED_SHA,
        original_sources={name:identity(raw) for name,raw in original_sources.items()},
        preloaded_ancestor_sources=baseline_source_ids,
        sources={name:identity(raw) for name,raw in files.items()},
        source_patch=dict(kernel_import=emitter.IMPORT,kernel_replacements=replacements,layout=layout_proof,
            capacity_assertion=dict(before=CAPACITY_BEFORE.decode(),after=CAPACITY_AFTER.decode()),
            numerical_arithmetic_unchanged=True,communication_source_unchanged=True,
            kernel_identical_to_preloaded_after_capacity_assertion_reversal=True,
            layout_identical_to_preloaded=True),
        producer=identity(Path(__file__).read_bytes()), reused_emitter=identity(Path(emitter.__file__).read_bytes()),
        compiler_invoked=False,simulator_executed=False,runtime_placement_verified=False,numerical_outputs_generated=False,
        wall_seconds=time.perf_counter()-started)
    json_write(HERE/'initializer-manifest.json',manifest)
    print(json.dumps(dict(status=manifest['status'],input_archive=archive_identity,source_files=len(files),
        source_bytes=sum(len(raw) for raw in files.values()),**totals,wall_seconds=manifest['wall_seconds']),indent=2),flush=True)


if __name__ == '__main__':
    main()
