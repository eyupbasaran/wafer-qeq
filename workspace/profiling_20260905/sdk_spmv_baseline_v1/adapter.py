"""Pure host adapters for the authenticated SDK hypersparse SpMV functions.

No file, network, compiler or SDK-runtime operations. Explicit ELL zero slots
remain stored entries. Sorting changes representation, not coefficient bits;
this adapter does not assert bitwise equality of differently ordered SpMVs.
Vectors use canonical [N,2] and physical [height,width,local_length,2] shapes.
"""
from __future__ import annotations

import numpy as np
from scipy import sparse

MATRIX_ARRAYS = ('mat_vals_buf', 'mat_rows_buf', 'mat_col_loc_buf',
                 'mat_col_len_buf', 'mat_col_idx_buf', 'y_rows_init_buf',
                 'local_nnz', 'local_nnz_cols', 'local_nnz_rows')


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def bits_equal(a, b, label):
    require(isinstance(a, np.ndarray) and isinstance(b, np.ndarray)
            and a.dtype == b.dtype and a.shape == b.shape
            and a.tobytes(order='C') == b.tobytes(order='C'), 'Bit mismatch: ' + label)


def array(value, dtype, shape, label):
    require(isinstance(value, np.ndarray) and value.dtype == np.dtype(dtype)
            and value.shape == shape, 'Wrong shape/dtype: ' + label)


def geometry(n, width, height):
    require(all(type(x) is int and x > 0 for x in (n, width, height)), 'Positive integer dimensions required')
    bx, by = (n + width - 1) // width, (n + height - 1) // height
    return bx, by


def _sorted_coordinates(rows, columns, values):
    order = np.lexsort((columns, rows))
    return {'rows': np.asarray(rows, dtype=np.int64)[order],
            'columns': np.asarray(columns, dtype=np.int64)[order],
            'values': np.asarray(values, dtype=np.float32)[order]}


def ell_to_sparse(diag, row_length, columns, values):
    """Return sorted CSR/CSC plus exact row-major coordinates and statistics.

    Active off-diagonal ELL entries and all diagonal entries are retained,
    including +0/-0. Duplicate coordinates (also duplicated diagonals) fail.
    Inactive ELL padding is deliberately ignored, never read as matrix data.
    """
    require(isinstance(diag, np.ndarray) and diag.ndim == 1 and diag.size > 0, 'Invalid diagonal')
    n = len(diag)
    array(diag, 'float32', (n,), 'diag')
    array(row_length, 'uint32', (n,), 'row_length')
    require(isinstance(columns, np.ndarray) and columns.ndim == 2 and columns.shape[0] == n, 'Invalid columns')
    array(columns, 'uint32', columns.shape, 'columns')
    array(values, 'float32', columns.shape, 'values')
    require(np.all(np.isfinite(diag)), 'Nonfinite diagonal')
    require(np.all(row_length <= columns.shape[1]), 'Row length exceeds ELL capacity')
    rr, cc, vv = [], [], []
    for row in range(n):
        length = int(row_length[row])
        cols, vals = columns[row, :length], values[row, :length]
        require(np.all(cols < n), 'Active column outside matrix')
        require(np.all(np.isfinite(vals)), 'Nonfinite active matrix value')
        require(len(set(map(int, cols))) == length and row not in cols, 'Duplicate coordinate')
        rr.extend([row] * (length + 1))
        cc.extend([row, *map(int, cols)])
        vv.extend([diag[row], *vals])
    coords = _sorted_coordinates(rr, cc, vv)
    indptr = np.zeros(n + 1, np.int64)
    indptr[1:] = np.cumsum(np.bincount(coords['rows'], minlength=n))
    csr = sparse.csr_matrix((coords['values'].copy(), coords['columns'].copy(), indptr), shape=(n, n))
    csc = csr.tocsc(copy=True)
    csc.sort_indices()
    require(csr.nnz == csc.nnz == n + sum(map(int, row_length)), 'Stored zero slots disappeared')
    back = csc.tocsr(copy=True)
    bits_equal(back.data, csr.data, 'CSR/CSC coefficient round trip')
    require(np.array_equal(back.indices, csr.indices) and np.array_equal(back.indptr, csr.indptr), 'CSR/CSC coordinates differ')
    return {'csr': csr, 'csc': csc, 'coordinates': coords,
            'stats': {'nrows': n, 'ncols': n, 'stored_entries': int(csr.nnz),
                      'active_offdiagonal_slots': int(sum(map(int, row_length))),
                      'numerical_nonzeros': int(np.count_nonzero(coords['values'])),
                      'explicit_zero_slots': int(np.count_nonzero(coords['values'] == 0)),
                      'negative_zero_slots': int(np.count_nonzero(coords['values'].view(np.uint32) == 0x80000000))}}


def _block_stats(converted, width, height):
    n = converted['csr'].shape[0]
    bx, by = geometry(n, width, height)
    coords = converted['coordinates']
    counts = np.zeros((height, width), np.int64)
    rows, cols = {}, {}
    for row, col in zip(coords['rows'], coords['columns']):
        py, px = int(row) // by, int(col) // bx
        counts[py, px] += 1
        rows.setdefault((py, px), set()).add(int(row) % by)
        cols.setdefault((py, px), set()).add(int(col) % bx)
    nr = np.zeros_like(counts)
    nc = np.zeros_like(counts)
    for pos, values in rows.items():
        nr[pos] = len(values)
        require(max(values) <= 65535, 'Local row index overflows u16')
    for pos, values in cols.items():
        nc[pos] = len(values)
        require(max(values) <= 65535, 'Local column index overflows u16')
    # Match upstream's strict (<65535) capacity assertions before it casts.
    require(all(int(x.max()) < 65535 for x in (counts, nr, nc)), 'Local count overflows upstream u16 guard')
    return {'block_columns': bx, 'block_rows': by, 'local_nnz': counts,
            'local_nnz_rows': nr, 'local_nnz_cols': nc,
            'max_local_nnz': int(counts.max()), 'max_local_nnz_rows': int(nr.max()),
            'max_local_nnz_cols': int(nc.max())}


def wire_encode(hwl, upstream):
    """Official COL_MAJOR wire order; one u16 scalar per u32 low word."""
    require(isinstance(hwl, np.ndarray) and hwl.ndim == 3 and hwl.dtype in (np.float32, np.uint16), 'Unsupported wire tensor')
    height, width, length = hwl.shape
    dtype = np.float32 if hwl.dtype == np.float32 else np.uint32
    expected = hwl.ravel(order='F').astype(dtype, copy=True)
    source = hwl.copy()
    actual = upstream['hwl_to_oned_colmajor'](height, width, length, source, dtype)
    bits_equal(source, hwl, 'Wire encoder mutated input')
    bits_equal(actual, expected, 'Official wire encoder')
    return actual.copy()


def wire_decode(wire, height, width, length, dtype, upstream):
    """Decode one RHS/array; SDK u16 D2H semantics discard upper 16 bits."""
    require(all(type(x) is int and x >= 0 for x in (height, width, length)) and height * width > 0, 'Invalid wire dimensions')
    dtype = np.dtype(dtype)
    require(dtype in (np.dtype('float32'), np.dtype('uint16')), 'Unsupported decoded dtype')
    source_dtype = np.float32 if dtype == np.float32 else np.uint32
    array(wire, source_dtype, (height * width * length,), 'wire')
    expected = (wire if dtype == np.float32 else (wire & 65535).astype(np.uint16)).reshape((height, width, length), order='F').copy()
    source = wire.copy()
    actual = upstream['oned_to_hwl_colmajor'](height, width, length, source, dtype.type)
    bits_equal(source, wire, 'Wire decoder mutated input')
    bits_equal(actual, expected, 'Official wire decoder')
    return actual.copy()


def validate_matrix_payload(payload, expected_sparse):
    """Independently unpack SDK buffers; reject missing, duplicated or altered slots."""
    width, height = payload['width'], payload['height']
    n = expected_sparse['csr'].shape[0]
    expected_blocks = _block_stats(expected_sparse, width, height)
    bx, by = expected_blocks['block_columns'], expected_blocks['block_rows']
    info = payload['matrix_info']
    require(set(info) == set(MATRIX_ARRAYS) | {'nrows', 'ncols', 'nnz', 'max_local_nnz', 'max_local_nnz_cols', 'max_local_nnz_rows'}, 'Unexpected matrix_info fields')
    require(info['nrows'] == info['ncols'] == n and info['nnz'] == expected_sparse['csr'].nnz, 'Matrix metadata differs')
    for name in ('max_local_nnz', 'max_local_nnz_cols', 'max_local_nnz_rows'):
        require(int(info[name]) == expected_blocks[name], 'Wrong maximum capacity: ' + name)
    capacity = {'mat_vals_buf': int(info['max_local_nnz']), 'mat_rows_buf': int(info['max_local_nnz']),
                'mat_col_loc_buf': int(info['max_local_nnz_cols']), 'mat_col_len_buf': int(info['max_local_nnz_cols']),
                'mat_col_idx_buf': int(info['max_local_nnz_cols']), 'y_rows_init_buf': int(info['max_local_nnz_rows']),
                'local_nnz': 1, 'local_nnz_cols': 1, 'local_nnz_rows': 1}
    for name in MATRIX_ARRAYS:
        array(info[name], np.float32 if name == 'mat_vals_buf' else np.uint16, (height, width, capacity[name]), name)
    for name in ('local_nnz', 'local_nnz_cols', 'local_nnz_rows'):
        require(np.array_equal(info[name][..., 0], expected_blocks[name]), 'Local count differs: ' + name)
    rr, cc, vv = [], [], []
    for py in range(height):
        for px in range(width):
            nnz, nc, nr = (int(info[name][py, px, 0]) for name in ('local_nnz', 'local_nnz_cols', 'local_nnz_rows'))
            yr = info['y_rows_init_buf'][py, px, :nr].astype(np.int64)
            xc = info['mat_col_idx_buf'][py, px, :nc].astype(np.int64)
            require(np.all(np.diff(yr) > 0) and np.all(py * by + yr < n), 'Invalid/duplicate local rows')
            require(np.all(np.diff(xc) > 0) and np.all(px * bx + xc < n), 'Invalid/duplicate local columns')
            require(np.all(yr < by) and np.all(xc < bx), 'Local indices outside block')
            prefix = 0
            for colpos, column in enumerate(xc):
                start, length = (int(info[name][py, px, colpos]) for name in ('mat_col_loc_buf', 'mat_col_len_buf'))
                require(start == prefix and length > 0 and start + length <= nnz, 'Bad column offsets/lengths')
                rowpos = info['mat_rows_buf'][py, px, start:start + length].astype(np.int64)
                require(np.all(rowpos < nr) and np.all(np.diff(rowpos) > 0), 'Invalid/duplicate per-column rows')
                vals = info['mat_vals_buf'][py, px, start:start + length]
                require(np.all(np.isfinite(vals)), 'Nonfinite packed values')
                rr.extend(py * by + yr[rowpos])
                cc.extend([px * bx + int(column)] * length)
                vv.extend(vals)
                prefix += length
            require(prefix == nnz, 'Uncovered packed values')
            used = {'mat_vals_buf': nnz, 'mat_rows_buf': nnz, 'mat_col_loc_buf': nc,
                    'mat_col_len_buf': nc, 'mat_col_idx_buf': nc, 'y_rows_init_buf': nr}
            for name, length in used.items():
                padding = info[name][py, px, length:]
                require(not np.any(padding.view(np.uint8)), 'Nonzero unused matrix padding: ' + name)
    actual = _sorted_coordinates(rr, cc, vv)
    for name in actual:
        bits_equal(actual[name], expected_sparse['coordinates'][name], 'Unpacked matrix ' + name)
    if 'wire' in payload:
        require(set(payload['wire']) == set(MATRIX_ARRAYS), 'Matrix wire field mismatch')
        for name in MATRIX_ARRAYS:
            dtype = np.float32 if name == 'mat_vals_buf' else np.uint32
            bits_equal(payload['wire'][name], info[name].ravel(order='F').astype(dtype), 'Packed wire ' + name)
    return {'status': 'validated', 'coordinates_and_fp32_values_bitwise_equal': True,
            'stored_entries': len(rr), 'empty_blocks': int(np.count_nonzero(expected_blocks['local_nnz'] == 0))}


def build_matrix_payload(diag, row_length, columns, values, *, width, height, upstream):
    converted = ell_to_sparse(diag, row_length, columns, values)
    blocks = _block_stats(converted, width, height)
    csr, csc = converted['csr'], converted['csc']
    args = [x.copy() for x in (csr.indptr, csr.indices, csc.indptr, csc.indices, csc.data)]
    before = [x.copy() for x in args]
    info = upstream['preprocess'](csr.shape[0], csr.shape[1], csr.nnz, width, height, *args)
    for a, b in zip(args, before): bits_equal(a, b, 'Upstream preprocess input mutation')
    payload = {'width': width, 'height': height, 'matrix_info': info,
               'stats': dict(converted['stats'], block_columns=blocks['block_columns'], block_rows=blocks['block_rows']),
               'csr': csr, 'csc': csc}
    validate_matrix_payload(payload, converted)
    payload['wire'] = {name: wire_encode(info[name], upstream) for name in MATRIX_ARRAYS}
    for name in MATRIX_ARRAYS:
        bits_equal(wire_decode(payload['wire'][name], height, width, info[name].shape[2], info[name].dtype, upstream), info[name], 'Wire round trip ' + name)
    payload['validation'] = validate_matrix_payload(payload, converted)
    return payload


def _vector_ids(n, width, height, kind):
    bx, by = geometry(n, width, height)
    span = bx if kind == 'x' else by
    secondary = height if kind == 'x' else width
    length = (span + secondary - 1) // secondary
    ids = np.full((height, width, length), -1, np.int64)
    for g in range(n):
        primary, remainder = divmod(g, span)
        secondary_id, local = divmod(remainder, length)
        py, px = (secondary_id, primary) if kind == 'x' else (primary, secondary_id)
        ids[py, px, local] = g
    return ids


def _vectors(vectors):
    require(isinstance(vectors, np.ndarray) and vectors.ndim == 2 and vectors.shape[1] == 2 and vectors.shape[0] > 0, 'Vectors must be [N,2]')
    array(vectors, 'float32', vectors.shape, 'vectors')
    require(np.all(np.isfinite(vectors)), 'Nonfinite active vector')


def pack_x(vectors, width, height, upstream):
    _vectors(vectors)
    n = len(vectors)
    ids = _vector_ids(n, width, height, 'x')
    expected = np.ones((*ids.shape, 2), np.float32)
    expected[ids >= 0] = vectors[ids[ids >= 0]]
    actual = np.empty_like(expected)
    for rhs in range(2):
        source = vectors[:, rhs].copy()
        distributed = upstream['dist_x_to_hwl'](n, source, ids.shape[2], width, height)
        array(distributed, 'float32', ids.shape, 'Official distributed x')
        actual[..., rhs] = distributed
        bits_equal(source, vectors[:, rhs], 'Input distribution mutated vector')
    bits_equal(actual, expected, 'Official x ownership/padding')
    return actual


def unpack_x(packed, n, width, height, upstream):
    ids = _vector_ids(n, width, height, 'x')
    array(packed, 'float32', (*ids.shape, 2), 'packed x')
    result = np.empty((n, 2), np.float32)
    result[ids[ids >= 0]] = packed[ids >= 0]
    bits_equal(pack_x(result, width, height, upstream), packed, 'X round trip including one padding')
    return result


def pack_y(vectors, width, height, upstream):
    _vectors(vectors)
    ids = _vector_ids(len(vectors), width, height, 'y')
    packed = np.zeros((*ids.shape, 2), np.float32)
    packed[ids >= 0] = vectors[ids[ids >= 0]]
    bits_equal(unpack_y(packed, len(vectors), width, height, upstream), vectors, 'Y round trip')
    return packed


def unpack_y(packed, n, width, height, upstream):
    ids = _vector_ids(n, width, height, 'y')
    array(packed, 'float32', (*ids.shape, 2), 'packed y')
    expected = np.empty((n, 2), np.float32)
    expected[ids[ids >= 0]] = packed[ids >= 0]
    require(np.all(np.isfinite(expected)), 'Nonfinite active output')
    actual = np.empty_like(expected)
    for rhs in range(2):
        source = packed[..., rhs].copy()
        result = upstream['unpad_3d_to_1d'](n, source)
        bits_equal(source, packed[..., rhs], 'Output unpack mutated input')
        array(result, 'float32', (((n + height - 1) // height) * height,), 'Upstream unpadded output')
        actual[:, rhs] = result[:n]
    bits_equal(actual, expected, 'Official y ownership')
    return actual


def ownership_plan(n, width, height, rows_per_pe=1):
    """Exact row-owner to SDK-x and SDK-y locations, without runtime claims."""
    geometry(n, width, height)
    require(type(rows_per_pe) is int and rows_per_pe > 0 and n == width * height * rows_per_pe, 'PCG ownership requires N=P*R')
    maps = {}
    for kind in ('x', 'y'):
        ids = _vector_ids(n, width, height, kind)
        locations = [None] * n
        for py, px, local in np.ndindex(ids.shape):
            g = int(ids[py, px, local])
            if g >= 0: locations[g] = {'rank': py * width + px, 'local_index': local}
        maps[kind] = locations
    return {'nrows': n, 'width': width, 'height': height, 'rows_per_pe': rows_per_pe,
            'local_state_rhs_index': '2*local_row+rhs', 'wire_order': 'COL_MAJOR, height fastest; RHS transferred separately',
            'rows': [{'row': g, 'pcg': {'rank': g // rows_per_pe, 'local_index': g % rows_per_pe},
                      'sdk_x': maps['x'][g], 'sdk_y': maps['y'][g]} for g in range(n)],
            'scope': 'Host mapping only; redistribution traffic, costs, routes and runtime implementation are unmeasured.'}
