"""Generate exact per-PE static matrix initializers; no numerical kernel edits."""
import hashlib
import json
from pathlib import Path
import re
import time
import numpy as np

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
INPUT_SHA = '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
COMPILE_RECEIPT = '158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf'
MATRIX = {
    'mat_vals_buf': (2165, 'f4', 'max_local_nnz', 'f32'),
    'mat_rows_buf': (2165, 'u2', 'max_local_nnz', 'u16'),
    'mat_col_idx_buf': (75, 'u2', 'max_local_nnz_cols', 'u16'),
    'mat_col_loc_buf': (75, 'u2', 'max_local_nnz_cols', 'u16'),
    'mat_col_len_buf': (75, 'u2', 'max_local_nnz_cols', 'u16'),
    'y_rows_init_buf': (120, 'u2', 'max_local_nnz_rows', 'u16'),
    'local_nnz': (1, 'u2', '1', 'u16'),
    'local_nnz_cols': (1, 'u2', '1', 'u16'),
    'local_nnz_rows': (1, 'u2', '1', 'u16'),
}
IMPORT = '\nparam initialization_module;\nconst frozen_matrix = @import_module(initialization_module);'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def original_sources():
    proof = (PARENT / 'compile-v3/retrieved/retrieval-manifest.json').read_bytes()
    need(identity(proof)['sha256'] == COMPILE_RECEIPT, 'Pinned original compile receipt')
    records = json.loads(proof)['files']
    files = {}
    root = PARENT / 'source-v1'
    for p in root.rglob('*'):
        need(not p.is_symlink(), 'No original source links')
        if p.is_file():
            name = p.relative_to(root).as_posix()
            raw = p.read_bytes()
            need(identity(raw) == records['source/' + name], 'Original compiled source: ' + name)
            files[name] = raw
    expected = {n[7:] for n in records if n.startswith('source/')}
    need(set(files) == expected, 'Complete original source tree')
    return files


def patch_kernel(raw):
    text = raw.decode()
    need(text.count('param ownership;') == 1, 'One kernel parameter insertion point')
    result = text.replace('param ownership;', 'param ownership;' + IMPORT)
    replacements = []
    for name, (_, _, extent, kind) in MATRIX.items():
        pattern = r'var ' + name + r' = @zeros\(\[' + re.escape(extent) + r'\]' + kind + r'\);'
        matches = list(re.finditer(pattern, result))
        need(len(matches) == 1, 'One original initializer: ' + name)
        before = matches[0].group()
        after = f'var {name}: [{extent}]{kind} = frozen_matrix.{name};'
        result = result.replace(before, after, 1)
        replacements.append(dict(symbol=name, before=before, after=after))
    restored = result.replace(IMPORT, '', 1)
    for entry in replacements:
        restored = restored.replace(entry['after'], entry['before'], 1)
    need(restored == text, 'Exact reversible kernel-only initializer edit')
    return result.encode(), replacements


def patch_layout(raw):
    text = raw.decode()
    start_marker = '    var pcol_id: u16 = 0;'
    end_marker = '    } // while pcol_id'
    begin = text.index(start_marker)
    end = text.index(end_marker, begin) + len(end_marker)
    old = text[begin:end]
    body_start = old.index('            const memcpyParams')
    body_end_marker = '            @set_tile_code(pcol_id, prow_id, "kernel.csl", params);'
    body_end = old.index(body_end_marker, body_start) + len(body_end_marker)
    body = old[body_start:body_end]
    need(body.count('.py = prow_id,') == 1, 'One tile parameter insertion point')
    blocks = []
    for owner in range(1000):
        y, x = divmod(owner, 40)
        tile = body.replace('            ', '        ')
        tile = tile.replace('.py = prow_id,', '.py = prow_id,\n            .initialization_module = "matrix/pe_%04d.csl",' % owner)
        blocks.append('    {\n        const pcol_id: u16 = %d;\n        const prow_id: u16 = %d;\n' % (x, y)
                      + tile + '\n    }')
    replacement = '\n'.join(blocks)
    result = text[:begin] + replacement + text[end:]
    need(result.replace(replacement, old, 1) == text, 'Layout edit is only equivalent explicit tile binding')
    return result.encode(), dict(original_tile_loop_sha256=identity(old.encode())['sha256'],
                                generated_tile_block_sha256=identity(replacement.encode())['sha256'],
                                tile_instantiations=1000)


def module_bytes(arrays, owner):
    y, x = divmod(owner, 40)
    lines = ['// Generated exact native matrix payload for logical PE (%d,%d).\n' % (x, y)]
    specs = {}
    aggregate = hashlib.sha256()
    for name, (extent, kind, _, csl_type) in MATRIX.items():
        value = arrays[name][y, x]
        raw = value.astype('<' + kind, copy=False).tobytes(order='C')
        aggregate.update(raw)
        specs[name] = dict(extent=extent, dtype=kind, **identity(raw), all_zero=not any(raw))
        if kind == 'f4':
            words = value.view('u4')
            literals = ['@bitcast(f32, @as(u32, 0x%08x))' % int(word) for word in words]
        else:
            literals = [str(int(word)) for word in value]
        lines.append('const %s = [%d]%s{\n' % (name, extent, csl_type))
        for offset in range(0, extent, 16):
            lines.append('    ' + ', '.join(literals[offset:offset+16]) + ',\n')
        lines.append('};\n')
    return ''.join(lines).encode(), specs, aggregate.hexdigest()


def verify_emitted_module(raw, arrays, owner):
    """Independent textual readback of every emitted literal, including padding."""
    y, x = divmod(owner, 40)
    text = raw.decode()
    for name, (extent, kind, _, csl_type) in MATRIX.items():
        pattern = r'const ' + name + r' = \[' + str(extent) + r'\]' + csl_type + r'\{(.*?)\};'
        matches = re.findall(pattern, text, flags=re.S)
        need(len(matches) == 1, 'One generated array declaration')
        if kind == 'f4':
            values = np.array([int(v, 16) for v in re.findall(r'0x([0-9a-f]{8})', matches[0])], dtype='u4')
            wanted = arrays[name][y, x].view('u4')
        else:
            values = np.array([int(v) for v in re.findall(r'\d+', matches[0])], dtype='u2')
            wanted = arrays[name][y, x]
        need(values.size == extent and values.tobytes() == wanted.tobytes(),
             'Every emitted matrix word exact: PE%d %s' % (owner, name))


def main():
    started = time.monotonic()
    original = original_sources()
    archive = (PARENT / 'input-v1/arrays.npz').read_bytes()
    need(identity(archive) == dict(bytes=5405060, sha256=INPUT_SHA), 'Exact input-only matrix archive')
    with np.load(PARENT / 'input-v1/arrays.npz', allow_pickle=False) as z:
        arrays = {name:z['input_' + name].copy() for name in MATRIX}
    for name, (extent, kind, _, _) in MATRIX.items():
        need(arrays[name].shape == (25,40,extent) and arrays[name].dtype == np.dtype(kind), 'Exact matrix ABI')
    files = dict(original)
    files['kernel.csl'], replacements = patch_kernel(original['kernel.csl'])
    files['layout.csl'], layout_proof = patch_layout(original['layout.csl'])
    target = HERE / 'source'; target.mkdir(exist_ok=False)
    for name, raw in files.items():
        p = target / name; p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('xb') as f:
            f.write(raw)
    tiles = []
    seen = set()
    for owner in range(1000):
        raw, specs, payload_sha = module_bytes(arrays, owner)
        verify_emitted_module(raw, arrays, owner)
        need(payload_sha not in seen, 'Unique payload mapping required for independent ELF attribution')
        seen.add(payload_sha)
        name = 'matrix/pe_%04d.csl' % owner
        p = target / name; p.parent.mkdir(exist_ok=True)
        with p.open('xb') as f:
            f.write(raw)
        files[name] = raw
        y, x = divmod(owner, 40)
        tiles.append(dict(owner=owner, x=x, y=y, module=name, payload_sha256=payload_sha, arrays=specs))
    manifest = dict(schema='full3000-public-csl-preloaded-matrix-v1',
         status='PASS_GENERATED_EXACT_STATIC_MATRIX_SOURCES_ONLY',
         input_archive=identity(archive), compile_source_receipt_sha256=COMPILE_RECEIPT,
         width=40, height=25, n=3000, nnz=1259670,
         matrix_symbol_order=list(MATRIX), logical_elements_checked=4678000, matrix_bytes_checked=13686000,
         tile_count=1000, unique_tile_payloads=len(seen), tiles=tiles,
         original_sources={n:identity(raw) for n,raw in original.items()},
         sources={n:identity(raw) for n,raw in files.items()},
         source_patch=dict(kernel_import=IMPORT, kernel_replacements=replacements,
                           layout=layout_proof, numerical_arithmetic_unchanged=True),
         compiler_invoked=False, simulator_executed=False, runtime_placement_verified=False,
         producer=identity(Path(__file__).read_bytes()), wall_seconds=time.monotonic()-started)
    need(sum(t['arrays'][n]['extent'] for t in tiles for n in MATRIX)==manifest['logical_elements_checked'], 'Element total')
    need(sum(t['arrays'][n]['bytes'] for t in tiles for n in MATRIX)==manifest['matrix_bytes_checked'], 'Byte total')
    with (HERE / 'initializer-manifest.json').open('x') as f:
        json.dump(manifest, f, indent=2)
    print(json.dumps(dict(status=manifest['status'], source_files=len(files),
         source_bytes=sum(len(v) for v in files.values()), logical_elements_checked=4678000,
         matrix_bytes_checked=13686000, unique_tile_payloads=len(seen),
         all_zero_arrays=sum(e['all_zero'] for t in tiles for e in t['arrays'].values()),
         wall_seconds=manifest['wall_seconds']), indent=2))


if __name__ == '__main__':
    main()
