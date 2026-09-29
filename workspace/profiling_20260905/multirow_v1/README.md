# Host-only multirow packing foundation

This module groups the same 105 canonical rows into either 105 PEs with one row each (15-by-7), or 35 PEs with three rows each (7-by-5). It does not implement a device kernel, SpMV, PCG, a halo, runtime transfers, or a performance experiment.

`packing.py` requires NumPy and the Python standard library. It performs no I/O. Input shapes, numeric dtypes and ownership are checked without changing precision or sorting ELL columns. Returned arrays are copies, so changing a packed buffer cannot modify the source evidence.

## Logical ownership

For `R` rows per PE and mesh width `W`, canonical row `i` belongs to PE `i // R`, local slot `i % R`. PE `p` is at `(x=p%W, y=p//W)`.

```python
from packing import THREE_ROWS, pack_ell_inputs, unpack_ell_inputs

# Canonical arrays:
# diag, row_length: [105]
# columns, values: [105,66]
# rhs, initial_x: [105,2]
packed = pack_ell_inputs(canonical_inputs, THREE_ROWS)
restored = unpack_ell_inputs(packed, THREE_ROWS)
```

Logical packed row arrays have shape `[H,W,R,...]`. Diagonals become `[5,7,3]`, ELL values/columns become `[5,7,3,66]`, and two-RHS state becomes `[5,7,3,2]`. `Layout` checks divisibility and `H*W*R=N`. Explicit row IDs must be identity ownership with every row present exactly once; this version rejects permutations and duplicates.

The ELL field API requires FP32 diagonal/values/RHS/predictor arrays and uint32 row lengths/columns. It checks active column bounds and row lengths. It preserves every supplied slot, including zero-valued union slots and padding. These are structural checks; the module makes no SPD, convergence, or chemistry-validity claim.

## Local buffer and SDK wire ordering

There are three distinct representations:

1. Canonical atom rows: `[N,...]`.
2. Logical PE-local tensors: `[H,W,R,...]`, or `[H,W,K,R,2]` for traces.
3. SDK transfer buffer: collapse the local axes in C order to `[H,W,L]`, then flatten that tensor in Fortran order for the frozen `MemcpyOrder.COL_MAJOR` convention.

```python
from packing import local_buffer, flatten_sdk_col_major, unflatten_sdk_col_major

local = local_buffer(packed["rhs"], THREE_ROWS)  # [5,7,6]
wire = flatten_sdk_col_major(local, THREE_ROWS)
local_again = unflatten_sdk_col_major(wire, THREE_ROWS, local_length=6)
```

Wire order varies PE y first, PE x second, and the local lane last. This follows `package-v1/repo/experiments/006_cho105_sparse_wse/preprocess.py:242` (`flatten_colmajor`) and `:250` (`unflatten_colmajor`); the frozen M3 runner selects `MemcpyOrder.COL_MAJOR`. The tested helper keeps the same ordering without a dtype cast. No H2D/D2H runtime or CSL ABI compatibility has been tested. The old runner's fixed 15-by-7 transfer helpers remain unsuitable for the new dimensions.

## Traces and time records

`pack_trace` maps canonical `[105,128,2]` traces to `[H,W,128,R,2]`. Within a flattened local buffer, offset `(event*R + local_row)*2 + rhs` identifies the original row's trace value. `unpack_trace` restores original atom order.

`pack_pe_times` maps uint16 `[PE,128,6]` to `[H,W,128,6]`. For three rows per PE there are 35 physical PE records, not 105. The conversion neither duplicates nor interprets timestamp words; it does not calculate durations or clock corrections.

## Offline verification

Run from the workspace using an installed Python with NumPy:

```powershell
python -B profiling_20260905/multirow_v1/test_packing.py
```

The tests hash-check the frozen package manifest, dataset manifest, both NPZ payloads, preprocessing source, and initial/RHS reference source against pinned SHA-256 values. They reconcile payload sizes/hashes with the package inventory. The fixture reproduces only the input assembly and FP32 conversion from that source; it never imports or invokes its chemistry loader, SpMV oracle, KKT solve or SDK runner.

Tests cover:

- Bitwise reconstruction of all six ELL/RHS/predictor fields at both ownership granularities, including the source predictor's negative zeros.
- Equality of all six fixture input hashes with the actual qualified zero-fill campaign's recorded input hashes; that analysis file is SHA-256 pinned. This guards against a self-consistent round trip of the wrong input fixture.
- Retention of all 4,148 union ELL slots and the 14 zero-valued frame-zero slots; assembled matrix entries equal the frozen Hessian rounded to FP32.
- Explicit row/PE identity, distinct event/local-row/RHS trace indexing, and 35-PE timestamp shape.
- COL_MAJOR wire order against an independently enumerated y/x/lane sequence and full tensor round trips.
- Generic numeric bit preservation, including noncontiguous inputs, signed zeros and NaN payloads (structural tests only).
- Rejection of invalid dimensions, nondivisible row counts, duplicate/nonidentity ownership, field shapes/dtypes, active column bounds, trace shapes and wire lengths.

Passing these tests establishes host tensor conversion only. Multirow scalar reductions will change FP32 summation grouping; exact solver iteration traces and bitwise parity with 105 PEs are still unverified. Device memory, routing, numerical convergence, runtime ABI, timing and scientific accuracy remain future qualification work.

Root review reran the suite successfully after adding the captured-input identity check: 11 tests passed. No device transfer or scientific solver was executed by these tests.
