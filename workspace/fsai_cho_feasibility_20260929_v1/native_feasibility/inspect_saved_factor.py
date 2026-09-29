"""Bounded read-only CHO105 saved-factor topology inspection; no solves/builds.

Only root may select an actual saved factor after timed host work is inactive.
This program writes no files, imports no candidate/solver/builder, and makes no
network calls. Stdout is the complete bounded JSON result for root capture.
GT is an index/value-bit transpose of SAVED G, not a rebuilt numerical factor.
"""
import os
for _key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
             "NUMEXPR_NUM_THREADS"):
    os.environ[_key] = "1"

import argparse
import hashlib
import json
from pathlib import Path
import re
import time
import zipfile

import numpy as np

N = 105
P = 35
WIDTH = 5
HEIGHT = 7
MAX_NNZ = 32 * N
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_EXPANDED_BYTES = 4 * 1024 * 1024
MAX_OUTPUT_BYTES = 512 * 1024
MAX_INTERNAL_SECONDS = 20.0
STARTED = time.monotonic()


def need(condition, message):
    if not bool(condition):
        raise ValueError(message)


def guard():
    need(time.monotonic() - STARTED < MAX_INTERNAL_SECONDS,
         "Read-only inspection exceeded 20s internal budget")


def check_csr(data, indices, indptr, *, lower):
    need(data.ndim == indices.ndim == indptr.ndim == 1, "CSR dimensions")
    need(data.dtype == np.dtype("float32"), "Stored FP32 coefficients required")
    need(indices.dtype.kind in "iu" and indptr.dtype.kind in "iu", "Integer CSR indices")
    need(len(indptr) == N + 1 and len(indices) == len(data) <= MAX_NNZ, "Exact CHO105 CSR bounds")
    need(indptr[0] == 0 and int(indptr[-1]) == len(data), "Closed CSR offsets")
    offsets = indptr.astype(np.int64, copy=False)
    need(np.all(np.diff(offsets) >= 0) and np.all(np.diff(offsets) <= 32), "Monotonic degree<=32 offsets")
    need(np.isfinite(data).all(), "Finite stored coefficients")
    need(np.all(indices < N), "Global column range")
    if indices.dtype.kind == "i":
        need(np.all(indices >= 0), "Nonnegative columns")
    rows = []
    for row in range(N):
        guard()
        lo, hi = int(offsets[row]), int(offsets[row + 1])
        cols = [int(x) for x in indices[lo:hi]]
        need(all(a < b for a, b in zip(cols, cols[1:])), "Canonical strictly sorted rows")
        need(row in cols, "Each row contains diagonal")
        need(float(data[lo + cols.index(row)]) > 0, "Positive stored diagonal")
        if lower:
            need(all(col <= row for col in cols), "G is lower triangular")
        else:
            need(all(col >= row for col in cols), "GT is upper triangular")
        rows.append(cols)
    return rows


def transpose_saved(data, indices, indptr):
    # Copy only existing coefficient bits; no arithmetic on coefficient values.
    buckets = [[] for _ in range(N)]
    bits = data.view(np.uint32)
    for row in range(N):
        for pos in range(int(indptr[row]), int(indptr[row + 1])):
            buckets[int(indices[pos])].append((row, int(bits[pos])))
    t_indices, t_bits, t_indptr = [], [], [0]
    for bucket in buckets:
        # Source rows were traversed ascending; this is already sorted.
        t_indices.extend(row for row, _ in bucket)
        t_bits.extend(value for _, value in bucket)
        t_indptr.append(len(t_indices))
    return (np.asarray(t_bits, dtype=np.uint32).view(np.float32),
            np.asarray(t_indices, dtype=np.int32),
            np.asarray(t_indptr, dtype=np.int32))


def demand(rows):
    owners = []
    pairs = []
    for dest in range(P):
        guard()
        owned_rows = rows[3 * dest:3 * dest + 3]
        columns = sorted({col for row in owned_rows for col in row})
        remote = [col for col in columns if col // 3 != dest]
        sources = sorted({col // 3 for col in remote})
        entry = dict(owner=dest, x=dest % WIDTH, y=dest // WIDTH,
                     rows=list(range(3 * dest, 3 * dest + 3)),
                     stored_coefficients=sum(len(row) for row in owned_rows),
                     local_columns=[col for col in columns if col // 3 == dest],
                     remote_columns=remote, remote_source_owners=sources)
        owners.append(entry)
        for source in sources:
            ids = [col for col in remote if col // 3 == source]
            pairs.append(dict(source=source, destination=dest,
                              required_columns=ids,
                              source_x=source % WIDTH, source_y=source // WIDTH,
                              destination_x=dest % WIDTH, destination_y=dest // WIDTH))
    pairs.sort(key=lambda value: (value["source"], value["destination"]))
    for phase, pair in enumerate(pairs):
        pair["serial_proposal_phase"] = phase
        pair["full_owner_chunk_payload_words"] = 3
        pair["tag_words"] = 1
    remote_count = sum(len(owner["remote_columns"]) for owner in owners)
    return dict(owners=owners, directed_pair_serial_proposal=pairs,
                distinct_remote_input_words=remote_count,
                remote_source_owner_pairs=len(pairs),
                serial_proposal_phases=len(pairs),
                minimal_data_payload_bytes=4 * remote_count,
                full_owner_chunk_payload_bytes=12 * len(pairs),
                full_owner_chunk_plus_one_tag_bytes=16 * len(pairs),
                max_receive_cache_words=max(len(owner["remote_columns"]) for owner in owners),
                max_source_fan_in=max(len(owner["remote_source_owners"]) for owner in owners),
                runtime_schedule_implemented=False,
                route_deadlock_proof=False,
                cycle_estimate=None)


def inspect(path, expected_sha):
    need(re.fullmatch(r"[0-9a-f]{64}", expected_sha) is not None, "Explicit lowercase SHA256 required")
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), "Regular saved factor file required")
    need(path.stat().st_size <= MAX_FILE_BYTES, "Saved factor size cap2MiB")
    with path.open("rb") as stream:
        actual_sha = hashlib.file_digest(stream, "sha256").hexdigest()
    need(actual_sha == expected_sha, "Root-supplied saved-factor identity")
    guard()
    with zipfile.ZipFile(path, "r") as archive:
        entries = archive.infolist()
        need(len(entries) <= 16 and len({x.filename for x in entries}) == len(entries), "Closed bounded NPZ member count")
        need(sum(x.file_size for x in entries) <= MAX_EXPANDED_BYTES, "Expanded NPZ cap4MiB")
        need(all(x.file_size <= MAX_EXPANDED_BYTES and not x.is_dir() for x in entries), "Bounded NPZ members")
    with np.load(path, allow_pickle=False) as saved:
        required = {"G_data", "G_indices", "G_indptr", "permutation", "inverse"}
        need(required <= set(saved.files), "Saved E2 factor fields")
        data = saved["G_data"].copy()
        indices = saved["G_indices"].copy()
        indptr = saved["G_indptr"].copy()
        p, inverse = saved["permutation"], saved["inverse"]
        need(np.array_equal(p, np.arange(N)) and np.array_equal(inverse, np.arange(N)),
             "CHO identity ordering exact")
    rows = check_csr(data, indices, indptr, lower=True)
    td, ti, tp = transpose_saved(data, indices, indptr)
    trows = check_csr(td, ti, tp, lower=False)
    g, gt = demand(rows), demand(trows)
    gpairs = {(v["source"], v["destination"]) for v in g["directed_pair_serial_proposal"]}
    tpairs = {(v["source"], v["destination"]) for v in gt["directed_pair_serial_proposal"]}
    need(tpairs == {(dest, source) for source, dest in gpairs}, "G/GT owner pair reversal")
    layout = []
    for a, b in zip(g["owners"], gt["owners"]):
        cache = max(len(a["remote_columns"]), len(b["remote_columns"]))
        packed_csr = 6 * (a["stored_coefficients"] + b["stored_coefficients"]) + 16
        layout.append(dict(owner=a["owner"], combined_csr_payload_bytes=packed_csr,
                           shared_receive_values_bytes=4 * cache,
                           shared_receive_global_ids_bytes=2 * cache,
                           middle_and_w_bytes=24,
                           hypothetical_data_only_sum_bytes=packed_csr + 6 * cache + 24))
    return dict(schema="e2-saved-factor-topology-v1", status="PASS_SAVED_STRUCTURE_TOPOLOGY_ONLY",
                input_path=str(path.resolve()), input_sha256=actual_sha,
                n=N, width=WIDTH, height=HEIGHT, rows_per_owner=3,
                G_nnz=len(data), GT_nnz=len(td),
                G_stored_zero_coefficients=int(np.count_nonzero(data == 0)),
                zero_storage_policy="Stored zeros remain included in topology and storage; no pruning",
                G=g, GT=gt,
                coefficient_transpose="bit copies of saved FP32 G; no value recomputation",
                hypothetical_layout_by_owner=layout,
                maximum_hypothetical_data_only_sum_bytes=max(v["hypothetical_data_only_sum_bytes"] for v in layout),
                layout_exclusions=["code", "alignment", "stack", "task table", "route/library state",
                                   "packet staging", "phase metadata", "cache lookup", "audit exports"],
                numerical_factor_constructed=False, numerical_solver_executed=False,
                coefficient_products_executed=False, native_fit_proven=False,
                native_speedup_claimed=False,
                elapsed_seconds=time.monotonic() - STARTED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--factor", required=True)
    parser.add_argument("--factor-sha256", required=True)
    args = parser.parse_args()
    value = inspect(args.factor, args.factor_sha256)
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    need(len(encoded.encode("utf-8")) <= MAX_OUTPUT_BYTES, "JSON output cap512KiB")
    guard()
    print(encoded, flush=True)


if __name__ == "__main__":
    main()
