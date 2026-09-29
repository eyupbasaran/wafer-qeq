"""LOCAL ONLY: derive an exact CHO105 full-cold SDK source regression.

No compiler, simulator, subprocess, socket, or reference-charge input is used.
Every output directory is exclusive. Existing source and evidence stay intact.
"""
import argparse
import difflib
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'continuation_research_20260928/sdk_resident_candidate_v1/candidate-v1'
BASE_SHA = '6bc46cbec27541c57c5d9f1e0293b33065a55c26caa2a7ac5b0901db30c9bc74'
DATA = ROOT / 'wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1'
PINS = {
    'manifest.json': '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b',
    'arrays.npz': '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83',
    'source-evidence.npz': '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74',
}
RAW = ROOT / 'waferqeq-lammps-export/exports/waferqeq_qeq_0.wqeq'
RAW_SHA = '7a509f950878c3b703b19c4f951d8c6ba78ba8f881d6c32f2aa577041572f2a2'
N, WIDTH, HEIGHT, OWNERS = 105, 5, 7, 35
PARAMS = dict(nrows=105, ncols=105, pcols=5, prows=7,
              max_local_nnz=294, max_local_nnz_cols=21,
              max_local_nnz_rows=15, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=15)
MATRIX_SPEC = {'mat_vals_buf': ('<f4', 294), 'mat_rows_buf': ('<u2', 294),
               'mat_col_idx_buf': ('<u2', 21), 'mat_col_loc_buf': ('<u2', 21),
               'mat_col_len_buf': ('<u2', 21), 'y_rows_init_buf': ('<u2', 15),
               'local_nnz': ('<u2', 1), 'local_nnz_cols': ('<u2', 1),
               'local_nnz_rows': ('<u2', 1)}


def need(condition, label):
    if not condition:
        raise ValueError(label)


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def pinned(path, sha):
    raw = path.read_bytes()
    need(identity(raw)['sha256'] == sha, 'PIN: ' + str(path))
    return raw


def replace(code, old, new, count=1):
    need(code.count(old) == count, 'ANCHOR: ' + old)
    return code.replace(old, new)


def json_bytes(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + '\n').encode()


def npz_bytes(arrays):
    result = io.BytesIO()
    with zipfile.ZipFile(result, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, arr in sorted(arrays.items()):
            part = io.BytesIO()
            np.lib.format.write_array(part, np.asarray(arr), allow_pickle=False)
            info = zipfile.ZipInfo(name + '.npy', (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, part.getvalue())
    return result.getvalue()


def exact_data():
    records = {name: identity(pinned(DATA / name, sha)) for name, sha in PINS.items()}
    raw = pinned(RAW, RAW_SHA)
    manifest = json.loads((DATA / 'manifest.json').read_text())
    need(manifest['atom_count'] == N and manifest['frame_count'] == 16, 'dataset dimensions')
    need(manifest['source']['input']['frames'][0]['sha256'] == RAW_SHA, 'raw export lineage')
    with np.load(DATA / 'arrays.npz', allow_pickle=False) as z:
        # Deliberately do not open source_charges or other solution arrays.
        h64 = z['hessian'][0].astype('<f8')
        chi64 = z['electronegativity'][0].astype('<f8')
        atom_ids = z['atom_ids'].astype('<i8')
        need(float(z['total_charge'][0]) == 0.0, 'neutral system')
        cell, pbc = z['cell'][0].copy(), z['pbc'][0].copy()
    need(h64.shape == (N, N) and chi64.shape == (N,), 'exact dimensions')
    need(np.array_equal(atom_ids, np.arange(1, N + 1)), 'original ordered tags')
    # Independently reconstruct only H and chi from the exact exporter. Do not
    # parse upstream fictitious solutions or final-charge fields as numbers.
    lines = raw.decode().splitlines()
    start = next(i for i, s in enumerate(lines) if s.startswith('atoms tag ')) + 1
    atoms = [s.split() for s in lines[start:start + N]]
    tags = [int(a[0]) for a in atoms]
    need(tags == atom_ids.tolist(), 'raw original tags')
    recovered_chi = np.array([float(a[2]) for a in atoms], dtype='<f8')
    recovered_h = np.diag(np.array([float(a[3]) for a in atoms], dtype='<f8'))
    edge_start = next(i for i, s in enumerate(lines) if s.startswith('offdiag tag_i ')) + 1
    edge_count = int(next(s.split()[1] for s in lines if s.startswith('n_offdiag_entries ')))
    for line in lines[edge_start:edge_start + edge_count]:
        words = line.split()
        i, j, v = int(words[0]) - 1, int(words[1]) - 1, float(words[5])
        recovered_h[i, j] += v
        recovered_h[j, i] += v
    need(np.array_equal(recovered_h, h64), 'raw exported H64 bit-for-bit reconstruction')
    need(np.array_equal(recovered_chi, chi64), 'raw exported chi64 reconstruction')
    h32, chi32 = h64.astype('<f4'), chi64.astype('<f4')
    need(np.array_equal(h32, h32.T), 'symmetric H32')
    need(np.count_nonzero(h32) == 4239, 'frame0 nonzeros')
    np.linalg.cholesky(h32.astype('<f8'))
    b = np.divide(np.float32(1), np.diag(h32), dtype=np.float32).astype('<f4')
    need(np.all(b > 0) and np.all(np.isfinite(b)), 'positive inverse diagonal')
    host = dict(H64=h64, H32=h32, chi64=chi64, chi32=chi32, B=b,
                atom_ids=atom_ids, cell=cell, pbc=pbc)
    records['raw_export'] = {'path': RAW.relative_to(ROOT).as_posix(), **identity(raw)}
    records['frame'] = 0
    records['operator'] = 'eta plus symmetric accumulation of every exported edge, then binary32 rounding'
    records['host_arrays'] = {k: {'shape': list(v.shape), 'dtype': str(v.dtype),
                                    **identity(v.tobytes())} for k, v in host.items()}
    return host, records


def pack_matrix(h):
    tiles = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            block = h[15*y:15*(y+1), 21*x:21*(x+1)]
            active_rows = np.flatnonzero(np.any(block != 0, axis=1))
            active_cols = np.flatnonzero(np.any(block != 0, axis=0))
            arr = {name: np.zeros(size, dtype=dtype) for name, (dtype, size) in MATRIX_SPEC.items()}
            nnz = int(np.count_nonzero(block))
            need(0 < nnz <= 294, 'nonempty bounded native tile')
            arr['local_nnz'][0], arr['local_nnz_cols'][0], arr['local_nnz_rows'][0] = nnz, len(active_cols), len(active_rows)
            arr['y_rows_init_buf'][:len(active_rows)] = active_rows
            cursor = 0
            for ci, col in enumerate(active_cols):
                rows = np.flatnonzero(block[:, col])
                count = len(rows)
                arr['mat_col_idx_buf'][ci], arr['mat_col_loc_buf'][ci], arr['mat_col_len_buf'][ci] = col, cursor, count
                arr['mat_rows_buf'][cursor:cursor+count] = np.searchsorted(active_rows, rows)
                arr['mat_vals_buf'][cursor:cursor+count] = block[rows, col]
                cursor += count
            need(cursor == nnz, 'packed cursor')
            tiles.append(arr)
    return tiles


def decode_tiles(tiles):
    h = np.zeros((N, N), dtype='<f4')
    seen = np.zeros((N, N), dtype=np.uint8)
    for owner, arr in enumerate(tiles):
        y, x = divmod(owner, WIDTH)
        nnz, nc, nr = [int(arr[k][0]) for k in ('local_nnz', 'local_nnz_cols', 'local_nnz_rows')]
        need(0 < nnz <= 294 and 0 < nc <= 21 and 0 < nr <= 15, 'tile capacities')
        cursor = 0
        for c in range(nc):
            col, loc, length = [int(arr[k][c]) for k in ('mat_col_idx_buf', 'mat_col_loc_buf', 'mat_col_len_buf')]
            need(loc == cursor and length > 0 and col < 21, 'CSC column bounds')
            for k in range(loc, loc + length):
                ri = int(arr['mat_rows_buf'][k]); need(ri < nr, 'compressed row bounds')
                row = int(arr['y_rows_init_buf'][ri]); need(row < 15, 'row map bounds')
                i, j = 15*y+row, 21*x+col
                need(seen[i, j] == 0, 'duplicate entry')
                seen[i, j] = 1; h[i, j] = arr['mat_vals_buf'][k]
            cursor += length
        need(cursor == nnz, 'decoded cursor')
        for name, used in (('mat_vals_buf', nnz), ('mat_rows_buf', nnz), ('mat_col_idx_buf', nc),
                           ('mat_col_loc_buf', nc), ('mat_col_len_buf', nc), ('y_rows_init_buf', nr)):
            need(np.all(arr[name][used:] == 0), 'zero capacity padding: ' + name)
    return h


def matrix_source(arrays, owner):
    lines = [f'// Exact CHO105 frame0, logical PE ({owner % WIDTH},{owner // WIDTH}).']
    for name, values in arrays.items():
        kind = 'f32' if values.dtype.kind == 'f' else 'u16'
        words = [f'@bitcast(f32, @as(u32, 0x{int(v):08x}))' for v in values.view('<u4')] if kind == 'f32' else [str(int(v)) for v in values]
        lines.append(f'const {name} = [{len(values)}]{kind}' + '{')
        lines += ['    ' + ', '.join(words[i:i+12]) + ',' for i in range(0, len(words), 12)]
        lines.append('};')
    return '\n'.join(lines) + '\n'


def parse_matrix(code):
    out = {}
    for name, (dtype, extent) in MATRIX_SPEC.items():
        kind = 'f32' if dtype == '<f4' else 'u16'
        matches = re.findall(r'const ' + name + r' = \[' + str(extent) + r'\]' + kind + r'\{(.*?)\};', code, re.S)
        need(len(matches) == 1, 'source matrix declaration: ' + name)
        body = matches[0]
        if kind == 'f32':
            vals = re.findall(r'@bitcast\(f32, @as\(u32, 0x([0-9a-f]{8})\)\)', body)
            result = np.array([int(v, 16) for v in vals], dtype='<u4').view('<f4')
            remainder = re.sub(r'@bitcast\(f32, @as\(u32, 0x[0-9a-f]{8}\)\)', '', body)
        else:
            vals = re.findall(r'\d+', body)
            result = np.array([int(v) for v in vals], dtype='<u2')
            remainder = re.sub(r'\d+', '', body)
        need(len(result) == extent and re.fullmatch(r'[\s,]*', remainder), 'literal initializer count')
        out[name] = result
    return out


def ownership():
    target = lambda r: WIDTH * (r % HEIGHT) + r // HEIGHT
    phases, cycles, seen = [None] * OWNERS, [], set()
    for owner in range(OWNERS):
        if owner in seen:
            continue
        cycle, k = [], owner
        while k not in seen:
            seen.add(k); cycle.append(k); k = target(k)
        need(k == owner, 'closed ownership cycle')
        cycles.append(cycle)
        for i, k in enumerate(cycle):
            phases[k] = 3 if len(cycle) == 1 else (2 if len(cycle) % 2 and i == len(cycle)-1 else i % 2)
    records = []
    for owner in range(OWNERS):
        y, x = divmod(owner, WIDTH); source = HEIGHT*x+y; dest = target(owner)
        records.append(dict(owner=owner, x=x, y=y, source_owner=source, destination_owner=dest,
                            send_phase=phases[owner], receive_phase=phases[source], local_copy=source == owner))
    return records, cycles, phases


def owner_source(base, phases):
    start, end = base.index('fn outgoing_phase('), base.index('\nfn get_params(')
    def tree(lo, hi, indent):
        if hi-lo == 1:
            return indent + f'return {phases[lo]};\n'
        mid = (lo + hi)//2
        return (indent + f'if (owner < {mid}) {{\n' + tree(lo, mid, indent+'    ') +
                indent + '} else {\n' + tree(mid, hi, indent+'    ') + indent + '}\n')
    code = base[:start] + 'fn outgoing_phase(owner: u16) u16 {\n    @comptime_assert(owner < 35);\n' + tree(0, OWNERS, '    ') + '}\n' + base[end:]
    code = code.replace('No 1000-owner runtime table exists.', 'No 35-owner runtime table exists.')
    code = re.sub(r'// Source identity: [a-f0-9]+', '// Generated CHO105 5x7 ownership; audited independently of runtime.', code)
    code = replace(code, 'const WIDTH: u16 = 40;', 'const WIDTH: u16 = 5;')
    return replace(code, 'const HEIGHT: u16 = 25;', 'const HEIGHT: u16 = 7;')


def transform_sources(base, phases):
    output = {}
    code = base['kernel.csl']
    substitutions = [
        ('ABI28 candidate', 'ABI29 CHO105 regression candidate'), ('[75]u32', '[21]u32'),
        ('const P: u32 = 1000;', 'const P: u32 = 35;'), ('px == 39 and py == 24', 'px == 4 and py == 6'),
        ('px >= 40 or py >= 25', 'px >= 5 or py >= 7'), ('@range(u16, 75)', '@range(u16, 21)'),
        ('if (transpose_phase < 2) @as(f32, 496) else @as(f32, 4)', 'if (transpose_phase < 2) @as(f32, 16) else @as(f32, 0)'),
        ('pilot_div(total, 3000.0)', 'pilot_div(total, 105.0)'),
        ('collective[1] != 1000.0', 'collective[1] != 35.0'),
        ('pilot_status[23] = 28;', 'pilot_status[23] = 29;'), ('qfp_root(1, 28);', 'qfp_root(1, 29);'),
        ('bridge_status[14] = 28;', 'bridge_status[14] = 29;'),
        ('nrows == 3000 and ncols == 3000 and px < 40 and py < 25', 'nrows == 105 and ncols == 105 and px < 5 and py < 7'),
        ('max_local_nnz == 1380 and max_local_nnz_cols == 75 and max_local_nnz_rows == 120', 'max_local_nnz == 294 and max_local_nnz_cols == 21 and max_local_nnz_rows == 15'),
        ('y_pad_start_row_idx == 120', 'y_pad_start_row_idx == 15')]
    for old, new in substitutions:
        code = replace(code, old, new)
    output['kernel.csl'] = code
    code = base['hypersparse_spmv/pe.csl']
    for old, new, count in [('[75]u32', '[21]u32', 1), ('0x01ffffff', '0x0000007f', 2),
        ('24 - prow_id', '6 - prow_id', 1), ('241', '31', 5), ('121', '16', 6),
        ('sum[120], correction[120]', 'sum[15], correction[15]', 1),
        ('40 * @as(u32, prow_id)', '5 * @as(u32, prow_id)', 1),
        ('@range(u16, 75)', '@range(u16, 21)', 1), ('low > 72', 'low > 18', 1),
        ('@range(u16, 240)', '@range(u16, 30)', 1), ('x=0..39', 'x=0..4', 1),
        ('pcol_id == 39', 'pcol_id == 4', 1), ('pcol_id < 39', 'pcol_id < 4', 2)]:
        code = replace(code, old, new, count)
    output['hypersparse_spmv/pe.csl'] = code
    code = base['protocol.csl']
    for old, new, count in [('1000', '35', 5), ('ROWS_PER_BLOCK: u16 = 120', 'ROWS_PER_BLOCK: u16 = 15', 1),
        ('COLUMN_VALUES: u16 = 75', 'COLUMN_VALUES: u16 = 21', 1),
        ('GATHER_CHUNKS: u16 = 25', 'GATHER_CHUNKS: u16 = 7', 1),
        ('0x01ffffff', '0x0000007f', 1), ('EAST_WORDS: u16 = 241', 'EAST_WORDS: u16 = 31', 1),
        ('WEST_WORDS: u16 = 121', 'WEST_WORDS: u16 = 16', 1), ('_x < 40', '_x < 5', 2), ('_y < 25', '_y < 7', 2)]:
        code = replace(code, old, new, count)
    output['protocol.csl'] = code
    output['ownership_layout.csl'] = owner_source(base['ownership_layout.csl'], phases)
    code = base['layout.csl']
    begin = code.index('    {\n        const pcol_id: u16 = 0;')
    first_end = code.index('\n    }', begin) + len('\n    }')
    template = code[begin:first_end]
    tail = code.index('\n    @export_name(', first_end)
    blocks = []
    for owner in range(OWNERS):
        block = template.replace('pcol_id: u16 = 0;', f'pcol_id: u16 = {owner % WIDTH};').replace('prow_id: u16 = 0;', f'prow_id: u16 = {owner // WIDTH};')
        blocks.append(block.replace('matrix/pe_0000.csl', f'matrix/pe_{owner:04d}.csl'))
    code = code[:begin] + '\n'.join(blocks) + '\n' + code[tail:]
    output['layout.csl'] = replace(code, 'prows == 25 and pcols == 40', 'prows == 7 and pcols == 5')
    return output


def derive(out):
    need(not out.exists(), 'output exists')
    parent_raw = pinned(BASE / 'manifest.json', BASE_SHA)
    parent = json.loads(parent_raw)
    names = [n for n in parent['sources'] if not n.startswith('matrix/') and n != 'source-manifest.json']
    raw_base = {name: pinned(BASE / 'source' / name, parent['sources'][name]['sha256']) for name in names}
    base = {n: raw.decode().replace('\r\n', '\n') for n, raw in raw_base.items()}
    host, lineage = exact_data()
    tiles = pack_matrix(host['H32'])
    need(np.array_equal(decode_tiles(tiles).view('<u4'), host['H32'].view('<u4')), 'whole-matrix roundtrip')
    owners, cycles, phases = ownership()
    transformed = transform_sources(base, phases)
    sources = {n: transformed[n].encode() if n in transformed else raw for n, raw in raw_base.items()}
    tile_records = []
    for owner, tile in enumerate(tiles):
        name = f'matrix/pe_{owner:04d}.csl'; code = matrix_source(tile, owner)
        decoded = parse_matrix(code)
        need(all(decoded[n].tobytes() == tile[n].tobytes() for n in MATRIX_SPEC), 'all initialized words match')
        sources[name] = code.encode()
        tile_records.append({'owner': owner, 'source': name,
                             'arrays': {n: identity(v.tobytes()) for n, v in tile.items()},
                             'nnz': int(tile['local_nnz'][0])})
    sources['source-manifest.json'] = json_bytes({'schema': 'cho105-resident-source-lineage-v1',
        'parent_manifest': identity(parent_raw), 'source_input_identities': {n: identity(v) for n, v in raw_base.items()},
        'abi': 29, 'matrix_replaced_by_exact_CHO105_frame0': True,
        'runtime_qualification_inherited': False, 'publication_claim': False})
    packed = np.concatenate((host['chi32'].reshape(OWNERS, 3), host['B'].reshape(OWNERS, 3)), axis=1)
    input_bits = packed.view('<u4').reshape(HEIGHT, WIDTH, 6)
    outputs = {'host-matrix.npz': npz_bytes(host), 'inputs.npz': npz_bytes({'pilot_input_bits': input_bits}),
        'ownership.json': json_bytes({'owners': owners, 'cycles': cycles, 'send_counts': [phases.count(i) for i in range(3)],
                                     'local_copies': phases.count(3)}),
        'matrix-arrays.npz': npz_bytes({n: np.stack([t[n] for t in tiles]).reshape(HEIGHT, WIDTH, extent)
                                    for n, (_, extent) in MATRIX_SPEC.items()})}
    manifest = {'schema': 'cho105-sdk-resident-cold-qeq-source-v1', 'abi': 29,
        'compiler_params': PARAMS, 'parent_manifest': identity(parent_raw), 'provenance': lineage,
        'dimension_only_native_adaptation': True, 'initial_q': 'zero',
        'host_inputs': ['chi32', 'B=round32(1/diag(H32)); w=B'], 'reference_q_input': False,
        'max_updates': 200, 'max_h': 400, 'checkpoint_period': 16, 'online_tolerance': 5e-7,
        'neutrality_tolerance': 2.0**-24, 'operator': 'SDK parallel-Neumaier physical mode0 for all Hp/Hq',
        'inactive_atom_padding': 0, 'compiled_fit': False, 'runtime_qualified': False,
        'publication_claim': False, 'all_3000_success_claim': False,
        'sources': {n: identity(raw) for n, raw in sorted(sources.items())},
        'artifacts': {n: identity(raw) for n, raw in outputs.items()}, 'tiles': tile_records,
        'source_only_checks': {'whole_H32_roundtrip': True, 'all_35_tile_literals': True,
            'raw_export_H64_chi64_roundtrip': True, 'H32_cholesky': True},
        'requires': ['independent source/ownership review', 'fresh all35 ELF fit and initializer audit',
                     'new scalar arithmetic qualification', 'native full cold run and independent endpoint acceptance']}
    out.mkdir()
    (out / 'source').mkdir()
    for name, raw in sources.items():
        path = out / 'source' / name; path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
    for name, raw in outputs.items():
        with (out / name).open('xb') as f:
            f.write(raw)
    with (out / 'manifest.json').open('xb') as f:
        f.write(json_bytes(manifest))
    diffs = []
    for name, code in transformed.items():
        diffs.extend(difflib.unified_diff(base[name].splitlines(True), code.splitlines(True),
                                        fromfile='ABI28/' + name, tofile='ABI29/' + name))
    with (out / 'source.diff').open('x', encoding='utf8', newline='\n') as f:
        f.write(''.join(diffs))
    print(json.dumps({'output': str(out), 'manifest': identity((out / 'manifest.json').read_bytes()),
                      'source_files': len(sources), 'compiler_params': PARAMS, 'status': 'UNCOMPILED_SOURCE_ONLY'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=HERE / 'candidate-v1')
    args = parser.parse_args()
    derive(args.out)
