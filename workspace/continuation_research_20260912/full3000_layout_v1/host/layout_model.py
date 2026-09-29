"""Pure structural models. No SDK imports, floating products or solves."""
from collections import Counter
import numpy as np


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def encode_tag(epoch, kind, owner):
    require(type(epoch) is int and 0 <= epoch < 2**16, 'epoch range')
    require(type(kind) is int and 0 <= kind < 2**6, 'kind range')
    require(type(owner) is int and 0 <= owner < 2**10, 'owner range')
    return (epoch << 16) | (kind << 10) | owner


def ownership(width, height, words=3):
    require(width > 0 and height > 0 and width * height <= 1024, 'geometry')
    size = width * height
    dest = [width * (k % height) + k // height for k in range(size)]
    require(sorted(dest) == list(range(size)), 'destination bijection')
    cycles, seen = [], set()
    for start in range(size):
        if start in seen:
            continue
        cycle, node = [], start
        while node not in seen:
            cycle.append(node)
            seen.add(node)
            node = dest[node]
        require(node == start, 'cycle closure')
        cycles.append(cycle)
    phases = [[], [], []]
    fixed = []
    for cycle in cycles:
        if len(cycle) == 1:
            fixed.extend(cycle)
            continue
        for i, source in enumerate(cycle):
            phase = 2 if len(cycle) % 2 and i == len(cycle) - 1 else i % 2
            phases[phase].append([source, dest[source]])
    for phase in phases:
        endpoints = [value for edge in phase for value in edge]
        require(len(endpoints) == len(set(endpoints)), 'matching endpoint conflict')
    remote = sum(map(len, phases))
    return dict(width=width, height=height, words_per_owner=words,
                destination=dest, cycles=cycles, phases=phases,
                fixed_points=fixed,
                tag=dict(epoch_bits=16, kind_bits=6, owner_bits=10),
                schedule_metrics=dict(
                    cycle_length_histogram={str(k): v for k, v in sorted(Counter(map(len, cycles)).items())},
                    phase_packets=list(map(len, phases)), remote_packets=remote,
                    application_words_per_packet=words + 1,
                    application_words=remote * (words + 1), fixed_point_count=len(fixed)))


def validate_csr(data, indices, indptr, n):
    require(data.ndim == indices.ndim == indptr.ndim == 1, 'CSR dimensions')
    require(data.dtype == np.dtype('float32'), 'CSR FP32')
    require(indices.dtype.kind in 'iu' and indptr.dtype.kind in 'iu', 'CSR integer coordinates')
    require(len(indptr) == n + 1 and len(data) == len(indices), 'CSR lengths')
    require(indptr[0] == 0 and indptr[-1] == len(data), 'CSR terminal pointers')
    require(np.all(indptr[1:] >= indptr[:-1]), 'CSR monotone pointers')
    require(np.all(indices >= 0) and np.all(indices < n), 'CSR column bounds')
    require(np.all(np.isfinite(data)) and np.all(data != 0), 'CSR finite nonzero values')
    for r in range(n):
        lo, hi = int(indptr[r]), int(indptr[r + 1])
        row = indices[lo:hi]
        require(np.all(row[1:] > row[:-1]), 'CSR sorted unique columns')
        at = np.searchsorted(row, r)
        require(at < len(row) and row[at] == r and data[lo + at] > 0, 'positive diagonal')


def count_blocks(indices, indptr, n, width, height):
    require(n % width == 0 and n % height == 0, 'unpadded geometry')
    rows_per, cols_per = n // height, n // width
    rows = np.repeat(np.arange(n, dtype=np.int64), np.diff(indptr))
    cols = indices.astype(np.int64)
    block = (rows // rows_per) * width + cols // cols_per
    z = np.bincount(block, minlength=width * height).reshape(height, width)
    rh = np.bincount(block * rows_per + rows % rows_per,
                     minlength=width * height * rows_per).reshape(height, width, rows_per)
    ch = np.bincount(block * cols_per + cols % cols_per,
                     minlength=width * height * cols_per).reshape(height, width, cols_per)
    require(np.array_equal(rh.sum(axis=2), z) and np.array_equal(ch.sum(axis=2), z), 'count conservation')
    require(int(z.sum()) == len(indices), 'source entries counted once')
    return dict(block_nnz=z.astype(np.int64), row_nnz=rh.astype(np.int64), col_nnz=ch.astype(np.int64))


def aligned(value):
    return (int(value) + 3) // 4 * 4


def stock_bytes(z, c, r, lin=3, lout=3):
    # Each array is aligned independently, not merely the final total.
    sizes = [4*z, 2*z] + [2*c]*3 + [4*lin]*5 + [2*r] + [4*r, 2*r]*4 + [4*lout]
    return sum(aligned(x) for x in sizes)


def summarize(counts, n, width, height):
    z = counts['block_nnz']
    rh, ch = counts['row_nnz'], counts['col_nnz']
    r, c = (rh > 0).sum(axis=2), (ch > 0).sum(axis=2)
    zm, cm, rm = int(z.max()), int(c.max()), int(r.max())
    capacities = dict(nnz=zm, nonempty_rows=rm, nonempty_cols=cm, max_nnz_per_col=int(ch.max()))
    require(zm < 2**16 and cm < 2**16 and rm < 2**16 and int(ch.max()) < 2**16, 'u16 capacity bound')
    stock = stock_bytes(zm, cm, rm)
    extras = 3 * aligned(2) + 2 * aligned(2*rm)
    slots = zm * width * height
    specialized = max(stock_bytes(int(z[y,x]), int(c[y,x]), int(r[y,x]))
                      for y in range(height) for x in range(width))
    memory = dict(stock_logical_uniform_bytes=6*zm+6*cm+26*rm+20*3+4*3,
                  stock_aligned_uniform_bytes=stock,
                  stock_aligned_plus_counts_and_row_scratch_bytes=stock+extras,
                  uncompiled_remaining_after_stock_counts_scratch_bytes=49152-stock-extras,
                  per_pe_specialized_stock_max_bytes=specialized,
                  uniform_matrix_entry_slots=slots, stored_matrix_entries=int(z.sum()),
                  padded_matrix_entry_slots=slots-int(z.sum()), matrix_entry_utilization=int(z.sum())/slots)
    return capacities, memory
