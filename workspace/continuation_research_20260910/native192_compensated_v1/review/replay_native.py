"""Independent native stage replay, with no file I/O or scientific execution.

Caller authenticates fixture/source/raw custody. Arrays use [y,x,local_word],
never wire order. Arithmetic uses the independent integer binary32 oracle.
The owner arrival sequence is observed; only its complete expected multiset is
derived. Empty coaches contribute no row value and are not inferred from logs.
"""
from collections import Counter
from fractions import Fraction

import numpy as np

import neumaier_oracle as o

POISON = 0xDEADBEEF


def require(condition, message):
    if not condition:
        raise ValueError(message)


def array(mapping, name, shape, dtype):
    a = mapping[name]
    require(isinstance(a, np.ndarray) and a.shape == tuple(shape) and a.dtype == np.dtype(dtype),
            "array ABI: " + name)
    return a


def decode_matrix_inputs(inputs, geometry, capacities, expected_coordinate_bits=None):
    """Reconstruct every coordinate from native CSC-with-compressed-row slots."""
    w, h = int(geometry["width"]), int(geometry["height"])
    n, m = int(geometry["nrows"]), int(geometry["ncols"])
    r, v = int(geometry["local_out_vec_sz"]), int(geometry["local_vec_sz"])
    k, c, rows_cap = (int(capacities[x]) for x in ("max_local_nnz", "max_local_nnz_cols", "max_local_nnz_rows"))
    require(w > 0 and h > 0 and n == h*w*r and m == w*h*v, "exact native geometry")
    shape = (h, w)
    names = {"input_mat_vals_buf": (k, "f4"), "input_mat_rows_buf": (k, "u2"),
             "input_mat_col_loc_buf": (c, "u2"), "input_mat_col_len_buf": (c, "u2"),
             "input_mat_col_idx_buf": (c, "u2"), "input_y_rows_init_buf": (rows_cap, "u2"),
             "input_local_nnz": (1, "u2"), "input_local_nnz_cols": (1, "u2"),
             "input_local_nnz_rows": (1, "u2")}
    a = {key: array(inputs, key, (*shape, extent), dtype) for key, (extent, dtype) in names.items()}
    coordinates = {}
    blocks = {}
    for y in range(h):
        for x in range(w):
            nnz, nc, nr = (int(a[key][y, x, 0]) for key in ("input_local_nnz", "input_local_nnz_cols", "input_local_nnz_rows"))
            require(0 <= nnz <= k and 0 <= nc <= c and 0 <= nr <= rows_cap, "active native capacities")
            yrows = list(map(int, a["input_y_rows_init_buf"][y, x, :nr]))
            cols = list(map(int, a["input_mat_col_idx_buf"][y, x, :nc]))
            require(yrows == sorted(set(yrows)) and all(0 <= z < w*r for z in yrows), "active local row IDs")
            require(cols == sorted(set(cols)) and all(0 <= z < h*v for z in cols), "active local column IDs")
            entries = []
            covered = set()
            used_rows = set()
            for ci, col in enumerate(cols):
                off, length = (int(a[key][y, x, ci]) for key in ("input_mat_col_loc_buf", "input_mat_col_len_buf"))
                require(length > 0 and 0 <= off < nnz and off + length <= nnz, "column range")
                row_order = []
                for position in range(off, off+length):
                    require(position not in covered, "overlapping native columns")
                    covered.add(position)
                    slot = int(a["input_mat_rows_buf"][y, x, position])
                    require(0 <= slot < nr, "compressed row slot")
                    row_order.append(slot)
                    used_rows.add(slot)
                    value = int(a["input_mat_vals_buf"][y, x, position:position+1].view("u4")[0])
                    o.checked_bits(value)
                    row, global_col = y*w*r+yrows[slot], x*h*v+col
                    require((row, global_col) not in coordinates, "duplicate matrix coordinate")
                    coordinates[row, global_col] = value
                    entries.append((slot, col, global_col, value))
                require(row_order == sorted(set(row_order)), "rows within each column")
            require(covered == set(range(nnz)) and used_rows == set(range(nr)), "complete active storage/rows")
            blocks[y, x] = {"rows": yrows, "entries": entries, "nnz": nnz}
    if expected_coordinate_bits is not None:
        require(coordinates == expected_coordinate_bits, "independent canonical coordinate/value identity")
    return blocks, coordinates


def replay_native(inputs, global_vector_bits, raw, geometry, capacities, mode, expected_coordinate_bits=None):
    require(type(mode) is int and mode in (0, 1), "mode")
    w, h = int(geometry["width"]), int(geometry["height"])
    n, m = int(geometry["nrows"]), int(geometry["ncols"])
    r, v = int(geometry["local_out_vec_sz"]), int(geometry["local_vec_sz"])
    rc = int(capacities["max_local_nnz_rows"])
    require(isinstance(global_vector_bits, np.ndarray) and global_vector_bits.shape == (m,) and
            global_vector_bits.dtype == np.dtype("u4"), "global input vector bits")
    blocks, coordinates = decode_matrix_inputs(inputs, geometry, capacities, expected_coordinate_bits)
    directions = array(raw, "directional_history", (h, w, 5*rc), "u4")
    arrivals = array(raw, "owner_arrivals", (h, w, 2*w*r), "u4")
    final_state = array(raw, "owner_final_state", (h, w, 2*r), "u4")
    status = array(raw, "arithmetic_status", (h, w, 12), "u4")
    actual_y = array(raw, "y_local_buf", (h, w, r), "f4").view("u4")
    expected_contributions = {(y, x): Counter() for y in range(h) for x in range(w)}
    expected_directions = np.full((h, w, 5*rc), POISON, dtype="u4")
    with o.arithmetic_contract(require_normal_or_zero=True) as ledger:
        for bits in global_vector_bits:
            o.checked_bits(int(bits))
        for (y, x), block in blocks.items():
            st = list(map(int, status[y, x]))
            # Field7 counts ONE finalize_owners invocation, not finalized rows.
            require(st[0] == mode and st[1:3] == [1, 1] and st[7] == 1 and
                    st[8] in (1, 2) and st[9:] == [0, 1, 0], "arithmetic status fields")
            split = (y + (st[8] == 2))*v
            north_count = sum(col >= split for _, col, _, _ in block["entries"])
            require(st[3] == north_count and st[4] == block["nnz"]-north_count and
                    st[5] == len(block["rows"]), "directional product/merge counts")
            for slot, local_row in enumerate(block["rows"]):
                row_entries = [e for e in block["entries"] if e[0] == slot]
                north = sorted((e for e in row_entries if e[1] >= split), key=lambda e: -e[1])
                south = sorted((e for e in row_entries if e[1] < split), key=lambda e: e[1])
                operands = lambda seq: [(int(global_vector_bits[gcol]), value) for _, _, gcol, value in seq]
                expected = o.evaluate_directional(operands(north), operands(south), mode)
                words = [expected["north"]["sum_bits"], expected["north"]["correction_bits"],
                         expected["south"]["sum_bits"], expected["south"]["correction_bits"], expected["partial_bits"]]
                for field, bits in enumerate(words):
                    expected_directions[y, x, field*rc+slot] = bits
                owner_x, owner_row = divmod(local_row, r)
                kind = 0 if x == owner_x else (1 if x > owner_x else 2)
                expected_contributions[y, owner_x][owner_row, kind, expected["partial_bits"]] += 1
        require(np.array_equal(directions, expected_directions), "all directional sums/corrections/partials and poison")
        owner_count = 0
        for y in range(h):
            for x in range(w):
                count = int(status[y, x, 6])
                require(count <= w*r and count == sum(expected_contributions[y, x].values()), "complete owner contribution count")
                require(np.all(arrivals[y, x, 2*count:] == POISON), "unused owner log poison")
                observed = Counter()
                row_streams = [[] for _ in range(r)]
                for index in range(count):
                    tag, value = map(int, arrivals[y, x, 2*index:2*index+2])
                    kind, row = tag >> 16, tag & 0xFFFF
                    require(kind in (0, 1, 2) and row < r, "owner log tag")
                    observed[row, kind, value] += 1
                    row_streams[row].append(value)
                require(observed == expected_contributions[y, x], "complete expected partial-value multiset by direction/row")
                owner_count += count
                for row, stream in enumerate(row_streams):
                    expected = o.replay_owner(stream, mode)
                    require(int(final_state[y, x, row]) == expected["sum_bits"] and
                            int(final_state[y, x, r+row]) == expected["correction_bits"], "owner prefinal sum/correction")
                    require(int(actual_y[y, x, row]) == expected["value_bits"], "owner final FP32 output")
    # Independent exact-input-product arithmetic; this is descriptive error,
    # not an inherited gamma bound or an acceptance target.
    exact = [Fraction(0) for _ in range(n)]
    scale = [Fraction(0) for _ in range(n)]
    for (row, col), bits in coordinates.items():
        product = Fraction.from_float(o.to_float(bits))*Fraction.from_float(o.to_float(int(global_vector_bits[col])))
        exact[row] += product
        scale[row] += abs(product)
    errors = [abs(Fraction.from_float(o.to_float(int(value)))-exact[row]) for row, value in enumerate(actual_y.ravel())]
    return {"status": "PASS_INDEPENDENT_NATIVE_ARITHMETIC_STAGE_REPLAY",
            "mode": mode, "matrix_entries": len(coordinates), "owners": w*h,
            "directional_rows": sum(len(b["rows"]) for b in blocks.values()),
            "owner_contributions": owner_count, "output_scalars": n,
            "normal_or_zero_contract": ledger,
            "exact_absolute_error": [{"numerator": str(e.numerator), "denominator": str(e.denominator)} for e in errors],
            "max_absolute_error": max(map(float, errors), default=0.),
            "max_error_over_abs_product_sum": max((float(e/s) if s else 0. for e, s in zip(errors, scale)), default=0.),
            "claim": "Exact stage arithmetic and expected partial-value multiplicities; identical same-direction values do not identify source PEs. Error descriptive, no guaranteed improvement or QEq acceptance."}
