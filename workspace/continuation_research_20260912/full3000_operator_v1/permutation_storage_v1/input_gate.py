"""Independent local coefficient/permutation/source gate; no SDK or H product."""
import hashlib
import json
from pathlib import Path
import numpy as np
from . import elf_initializers as inspector

BASE = Path(__file__).resolve().parents[1]
OLD_INPUT_SHA = '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
OLD_INITIALIZER_SHA = 'a0a8cc364ea48b18397e6448c9fb2d767ad6db6da08512b7e9fc66b28f75f457'
ORIGINAL_COMPILE = '158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf'
CAPACITY_BEFORE = b'@comptime_assert(max_local_nnz == 2165 and max_local_nnz_cols == 75 and max_local_nnz_rows == 120);'
CAPACITY_AFTER = CAPACITY_BEFORE.replace(b'2165', b'1380')


def need(value, message):
    if not value:
        raise ValueError(message)


def raw(path):
    need(path.is_file() and not path.is_symlink(), 'Regular candidate file: ' + str(path))
    return path.read_bytes()


def identity(value):
    return dict(bytes=len(value), sha256=hashlib.sha256(value).hexdigest())


def read_arrays(path, matrix, expected_sha):
    need(identity(raw(path))['sha256'] == expected_sha, 'Exact native archive')
    with np.load(path, allow_pickle=False) as archive:
        need(set(archive.files) == {'input_' + n for n in matrix} | {'global_rhs_bits'}, 'Closed native array inventory')
        arrays = {n: archive['input_' + n].copy() for n in matrix}
        vectors = archive['global_rhs_bits'].copy()
    for name, (extent, kind) in matrix.items():
        need(arrays[name].shape == (25, 40, extent) and arrays[name].dtype == np.dtype(kind), 'Native array ABI ' + name)
    need(vectors.shape == (3000, 2) and vectors.dtype == np.dtype('u4'), 'Two exact source vectors')
    return arrays, vectors


def decode(arrays, new_to_old):
    """Vectorize each CSC tile into original labels, independent of the packer."""
    keys, bits = [], []
    total_padding = 0
    for y in range(25):
        for x in range(40):
            nz, nc, nr = [int(arrays[n][y, x, 0]) for n in ('local_nnz', 'local_nnz_cols', 'local_nnz_rows')]
            need(0 < nz <= arrays['mat_vals_buf'].shape[2] and 0 < nc <= 75 and 0 < nr <= 120, 'Tile count bounds')
            rows = arrays['y_rows_init_buf'][y, x, :nr].astype('i8')
            columns = arrays['mat_col_idx_buf'][y, x, :nc].astype('i8')
            lengths = arrays['mat_col_len_buf'][y, x, :nc].astype('i8')
            locations = arrays['mat_col_loc_buf'][y, x, :nc].astype('i8')
            need(np.all(rows < 120) and np.all(np.diff(rows) > 0)
                 and np.all(columns < 75) and np.all(np.diff(columns) > 0), 'Unique increasing local coordinates')
            need(np.all(lengths > 0) and int(lengths.sum()) == nz
                 and np.array_equal(locations, np.r_[0, np.cumsum(lengths)[:-1]]), 'Exact contiguous CSC segments')
            row_slots = arrays['mat_rows_buf'][y, x, :nz].astype('i8')
            need(np.all(row_slots < nr), 'Compressed row map bounds')
            offsets = np.cumsum(lengths)
            for indices in np.split(row_slots, offsets[:-1]):
                need(np.all(np.diff(indices) > 0), 'No duplicate row within column')
            global_rows = new_to_old[y * 120 + rows[row_slots]]
            global_cols = new_to_old[x * 75 + np.repeat(columns, lengths)]
            keys.append(global_rows * 3000 + global_cols)
            bits.append(arrays['mat_vals_buf'][y, x, :nz].view('u4').copy())
            used = dict(mat_vals_buf=nz, mat_rows_buf=nz, mat_col_idx_buf=nc,
                        mat_col_loc_buf=nc, mat_col_len_buf=nc, y_rows_init_buf=nr,
                        local_nnz=1, local_nnz_cols=1, local_nnz_rows=1)
            for name, extent in used.items():
                padding = arrays[name][y, x, extent:]
                need(not np.any(padding.view('u1')), 'All inactive padding bits zero: ' + name)
                total_padding += padding.size
    keys, bits = np.concatenate(keys), np.concatenate(bits)
    order = np.argsort(keys, kind='stable')
    keys, bits = keys[order], bits[order]
    need(keys.size == 1259670 and np.all(np.diff(keys) > 0), 'Every represented coefficient coordinate unique')
    return keys, bits, total_padding


def module_bytes(arrays, owner):
    """Independently regenerate the simple public CSL initializer literals."""
    y, x = divmod(owner, 40)
    lines = [f'// Generated exact native matrix payload for logical PE ({x},{y}).\n']
    payload = bytearray()
    entries = {}
    for name, (extent, kind) in inspector.MATRIX.items():
        array = arrays[name][y, x]
        value = array.astype('<' + kind, copy=False).tobytes()
        payload.extend(value)
        entries[name] = dict(extent=extent, dtype=kind, **identity(value), all_zero=not any(value))
        if kind == 'f4':
            literals = [f'@bitcast(f32, @as(u32, 0x{int(word):08x}))' for word in array.view('u4')]
            csl = 'f32'
        else:
            literals = [str(int(word)) for word in array]
            csl = 'u16'
        lines.append(f'const {name} = [{extent}]{csl}' + '{\n')
        lines.extend('    ' + ', '.join(literals[i:i+16]) + ',\n' for i in range(0, extent, 16))
        lines.append('};\n')
    return ''.join(lines).encode(), entries, identity(payload)['sha256']


def qualify_candidate(project):
    project = Path(project)
    manifest_raw = raw(project / 'initializer-manifest.json')
    manifest = json.loads(manifest_raw)
    inspector.verify_manifest(manifest)
    old_manifest_raw = raw(BASE / 'preloaded_v1/initializer-manifest.json')
    need(identity(old_manifest_raw)['sha256'] == OLD_INITIALIZER_SHA, 'Pinned preloaded source baseline')
    old_manifest = json.loads(old_manifest_raw)
    need(manifest['compile_source_receipt_sha256'] == ORIGINAL_COMPILE
         and manifest['preloaded_ancestor_manifest_sha256'] == OLD_INITIALIZER_SHA
         and manifest['seed'] == 0 and manifest['capacities'] == dict(max_local_nnz=1380, max_local_nnz_cols=75, max_local_nnz_rows=120),
         'Exact seed0/capacity/source ancestry')
    input_raw = raw(project / 'input-v1/manifest.json')
    input_manifest = json.loads(input_raw)
    need(identity(input_raw) == manifest['input_manifest']
         and input_manifest['schema'] == 'full3000-permuted-operator-input-v1'
         and input_manifest['status'] == 'PASS_PERMUTED_INPUT_ONLY_ORIGINAL_COORDINATE_AND_WIRE_ROUNDTRIP'
         and input_manifest['array_archive'] == manifest['input_archive']
         and input_manifest['seed'] == 0 and input_manifest['numerical_outputs_generated'] is False,
         'Exact candidate input-only manifest')
    need(identity(raw(project / 'generate.py')) == manifest['producer'] == input_manifest['producer'], 'Frozen producer bytes')
    permutation_raw = raw(project / 'permutation.npz')
    need(identity(permutation_raw) == manifest['permutation'] == input_manifest['permutation'], 'Exact permutation archive')
    with np.load(project / 'permutation.npz', allow_pickle=False) as archive:
        need(set(archive.files) == {'new_to_old', 'old_to_new'}, 'Closed permutation archive')
        permutation, inverse = archive['new_to_old'].copy(), archive['old_to_new'].copy()
    need(permutation.shape == inverse.shape == (3000,) and permutation.dtype == inverse.dtype == np.dtype('i8'), 'Permutation ABI')
    need(np.array_equal(np.sort(permutation), np.arange(3000))
         and np.array_equal(inverse[permutation], np.arange(3000))
         and np.array_equal(permutation, np.random.default_rng(0).permutation(3000)), 'Fixed seed0 bijection and exact inverse')
    arrays, vectors = read_arrays(project / 'input-v1/arrays.npz', inspector.MATRIX, inspector.INPUT_SHA)
    need(identity(raw(project / 'input-v1/arrays.npz')) == manifest['input_archive'], 'Complete candidate archive identity')
    old_matrix = dict(inspector.MATRIX, mat_vals_buf=(2165, 'f4'), mat_rows_buf=(2165, 'u2'))
    old_arrays, old_vectors = read_arrays(BASE / 'input-v1/arrays.npz', old_matrix, OLD_INPUT_SHA)
    need(np.array_equal(vectors, old_vectors[permutation]), 'Both original-label vectors permuted bit-exactly')
    old_keys, old_bits, _ = decode(old_arrays, np.arange(3000, dtype='i8'))
    new_keys, new_bits, padding = decode(arrays, permutation)
    need(np.array_equal(old_keys, new_keys) and np.array_equal(old_bits, new_bits), 'Every original matrix coordinate and FP32 coefficient bit preserved')
    sources = {}
    for path in (project / 'source').rglob('*'):
        need(not path.is_symlink(), 'No source links')
        if path.is_file():
            sources[path.relative_to(project / 'source').as_posix()] = raw(path)
    baseline_names = set(old_manifest['original_sources'])
    need(len(baseline_names) == 9 and set(sources) == baseline_names | {f'matrix/pe_{i:04d}.csl' for i in range(1000)}, 'Closed1009-file source inventory')
    for name in baseline_names:
        baseline = raw(BASE / 'preloaded_v1/source' / name)
        need(identity(baseline) == old_manifest['sources'][name] == manifest['preloaded_ancestor_sources'][name], 'Exact preloaded source ancestor ' + name)
        expected = baseline
        if name == 'kernel.csl':
            need(baseline.count(CAPACITY_BEFORE) == 1, 'One original capacity assertion')
            expected = baseline.replace(CAPACITY_BEFORE, CAPACITY_AFTER, 1)
            need(expected.replace(CAPACITY_AFTER, CAPACITY_BEFORE, 1) == baseline, 'Exact reversible capacity-only edit')
        need(sources[name] == expected, 'Unchanged computation/layout with capacity-only assertion: ' + name)
    seen = set()
    for owner, tile in enumerate(manifest['tiles']):
        expected, entries, payload = module_bytes(arrays, owner)
        need(sources[tile['module']] == expected and tile['arrays'] == entries
             and tile['payload_sha256'] == payload and payload not in seen,
             'Exact full per-PE initializer source and payload ' + str(owner))
        seen.add(payload)
    source_files = {name: identity(value) for name, value in sources.items()}
    need(source_files == manifest['sources'], 'Full source identities')
    return dict(status='PASS_INDEPENDENT_PERMUTATION_COMPILE_INPUT_GATE', seed=0,
                original_input_arrays_sha256=OLD_INPUT_SHA, input_archive=manifest['input_archive'],
                initializer_manifest=identity(manifest_raw), permutation_archive=identity(permutation_raw),
                input_manifest=identity(input_raw), producer=identity(raw(project / 'generate.py')),
                inspector=identity(raw(Path(inspector.__file__))), gate=identity(raw(Path(__file__))),
                source_files=source_files, coefficient_bits_checked=1259670, vector_bits_checked=6000,
                inactive_padding_words_checked=padding, unique_tile_payloads=len(seen),
                logical_elements_checked=3108000, matrix_bytes_checked=8976000,
                arithmetic_and_communication_sources_unchanged=True,
                source_change='One capacity assertion2165-to-1380 and exact per-PE initializer data only',
                compiler_invocations=0, runtime_sessions=0, H_products=0, numerical_outputs_generated=False)
