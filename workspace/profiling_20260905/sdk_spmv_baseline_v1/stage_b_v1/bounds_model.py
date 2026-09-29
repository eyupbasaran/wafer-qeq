"""Host index-path model, not a CSL interpreter, scheduler or numerical solver.

Runtime underflow behavior is not established by this model. Three explicitly
named hypotheses demonstrate what the source would do under each assumption.
The candidate uses a nonnegative one-past count and needs no negative sentinel.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import numpy as np

STAGE_A = Path(__file__).resolve().parent.parent
PAYLOAD_SHA256 = "e1cd89771b354921f5c135369d6e8b833cddb7f879d707323f73ec8a051cb787"
QUALIFICATION_SHA256 = "ba7e046000b83a5794f32d99542d599fde8cb7b78db45a5cd478fa0e07ea20b0"
SOURCE_SHA256 = "f9a78343009e8056303fd05fde65002b7400b69408b17d1959c87fde0d9f7491"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_inputs(columns, count, segments):
    columns = tuple(int(x) for x in columns)
    count = int(count)
    require(0 <= count <= len(columns) < 65535, "Invalid count or capacity")
    require(all(0 <= x <= 65535 for x in columns), "Column outside u16")
    require(all(a < b for a, b in zip(columns[:count], columns[1:count])), "Unsorted columns")
    segments = tuple((int(low), int(high)) for low, high in segments)
    require(all(0 <= low < high <= 65535 for low, high in segments), "Invalid segment")
    return columns, count, segments


def original_reverse(columns, count, segments, semantics="unsigned_wrap"):
    """Follow precisely the source's reverse index and left-to-right guard.

    unsigned_wrap: arithmetic wraps16 and comparisons remain unsigned.
    checked_underflow: model reports an arithmetic failure at zero minus one.
    signed_guard_hypothesis: arithmetic wraps16 but guard interprets i as i16;
      this is a counterfactual rescue, NOT documented CSL behavior.
    """
    require(semantics in {"unsigned_wrap", "checked_underflow", "signed_guard_hypothesis"}, "Unknown semantics")
    columns, count, segments = check_inputs(columns, count, segments)
    visited, per_segment, accesses = [], [], []
    if count == 0 and semantics == "checked_underflow":
        return {"status": "arithmetic-underflow", "location": "initial-count-minus-one",
                "visited": visited, "per_segment": per_segment, "accesses": accesses}
    index = (count - 1) & 65535
    for segment_number, (low, high) in enumerate(segments):
        current = []
        while True:
            guard_nonnegative = index < 32768 if semantics == "signed_guard_hypothesis" else index >= 0
            if not guard_nonnegative:
                break
            accesses.append(index)
            if not 0 <= index < len(columns):
                return {"status": "out-of-bounds-read", "index": index,
                        "capacity": len(columns), "segment": segment_number,
                        "interval": [low, high], "visited": visited,
                        "per_segment": per_segment + [current], "accesses": accesses}
            if not (columns[index] >= low and columns[index] < high):
                break
            require(index < count, "Read of padded column as active column")
            visited.append(index)
            current.append(index)
            if index == 0 and semantics == "checked_underflow":
                return {"status": "arithmetic-underflow", "location": "loop-decrement",
                        "segment": segment_number, "visited": visited,
                        "per_segment": per_segment + [current], "accesses": accesses}
            index = (index - 1) & 65535
        per_segment.append(current)
    return {"status": "completed", "next_index": index, "visited": visited,
            "per_segment": per_segment, "accesses": accesses}


def count_reverse(columns, count, segments):
    """Proposed derivative: remaining count, check count before index count-1."""
    columns, remaining, segments = check_inputs(columns, count, segments)
    visited, per_segment, accesses = [], [], []
    for low, high in segments:
        current = []
        while remaining > 0:
            index = remaining - 1
            require(0 <= index < len(columns), "Candidate bounds invariant failed")
            accesses.append(index)
            if columns[index] < low or columns[index] >= high:
                break
            remaining -= 1
            require(index == remaining, "Candidate decrement invariant failed")
            visited.append(index)
            current.append(index)
        per_segment.append(current)
    return {"status": "completed", "remaining": remaining, "visited": visited,
            "per_segment": per_segment, "accesses": accesses}


def ideal_segments(columns, count, segments, descending):
    """Independent range-selection oracle with no mutable train cursor."""
    columns, count, segments = check_inputs(columns, count, segments)
    result = []
    for low, high in segments:
        positions = [i for i in range(count) if low <= columns[i] < high]
        result.append(list(reversed(positions)) if descending else positions)
    return result


def block_check(columns, count, py, height, local_vec_sz, local_owner):
    require(local_owner in {"north", "south"}, "Invalid local-owner branch")
    require(0 <= py < height and local_vec_sz > 0, "Invalid physical position")
    north_rows = list(range(height - 1, py, -1))
    south_rows = list(range(py))
    (north_rows if local_owner == "north" else south_rows).append(py)
    north_segments = [(row*local_vec_sz, (row+1)*local_vec_sz) for row in north_rows]
    south_segments = [(row*local_vec_sz, (row+1)*local_vec_sz) for row in south_rows]
    expected_north = ideal_segments(columns, count, north_segments, True)
    expected_south = ideal_segments(columns, count, south_segments, False)
    candidate = count_reverse(columns, count, north_segments)
    require(candidate["per_segment"] == expected_north, "Candidate reverse-order mismatch")
    visited = candidate["visited"] + [i for segment in expected_south for i in segment]
    require(sorted(visited) == list(range(count)), "Missing/duplicate local-column consumption")
    original = {semantics: original_reverse(columns, count, north_segments, semantics)
                for semantics in ("unsigned_wrap", "checked_underflow", "signed_guard_hypothesis")}
    signed = original["signed_guard_hypothesis"]
    require(signed["status"] == "completed" and signed["per_segment"] == expected_north,
            "Signed-guard rescue differs for this tested domain")
    return {"candidate": candidate, "original": original, "local_owner": local_owner,
            "north_segments": north_segments, "south_segments": south_segments,
            "all_active_columns_once": True}


def load_actual_payload(stage_a=STAGE_A):
    stage_a = Path(stage_a)
    qualification = stage_a / "qualification-v1/qualification.json"
    payload = stage_a / "qualification-v1/sdk_input_payload.npz"
    source = stage_a / "vendor-v1/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl"
    for path, expected in ((qualification, QUALIFICATION_SHA256), (payload, PAYLOAD_SHA256),
                           (source, SOURCE_SHA256)):
        require(hashlib.sha256(path.read_bytes()).hexdigest() == expected, "Frozen source/input digest mismatch")
    text = source.read_text(encoding="utf-8")
    fragments = (
        "var north_train_start_idx: u16 = 0;",
        "var i: u16 = north_train_start_idx;",
        "while (i >= 0 and (mat_col_idx_buf.*)[i] >= x_low_idx and (mat_col_idx_buf.*)[i] < x_high_idx) : (i -= 1)",
        "north_train_start_idx = (local_nnz_cols.*)[0] - 1;",
        "rx_south_count = prows - prow_id - 1;",
        "compute_north_count = rx_south_count;",
    )
    require(all(text.count(part) == 1 for part in fragments), "Modeled source structure differs")
    with np.load(payload, allow_pickle=False) as arrays:
        columns = arrays["mat_col_idx_buf"].copy()
        counts = arrays["local_nnz_cols"].copy()
    require(columns.shape == (7, 15, 7) and columns.dtype == np.uint16, "Bad column ABI")
    require(counts.shape == (7, 15, 1) and counts.dtype == np.uint16, "Bad count ABI")
    return columns, counts


def audit_actual():
    columns, counts = load_actual_payload()
    empty, witnesses, statuses = [], [], {}
    for local_owner in ("north", "south"):
        statuses[local_owner] = {mode: {} for mode in ("unsigned_wrap", "checked_underflow", "signed_guard_hypothesis")}
        for py in range(7):
            for px in range(15):
                count = int(counts[py, px, 0])
                if local_owner == "north" and count == 0:
                    empty.append([py, px])
                checked = block_check(columns[py, px], count, py, 7, 1, local_owner)
                for mode, result in checked["original"].items():
                    tally = statuses[local_owner][mode]
                    tally[result["status"]] = tally.get(result["status"], 0) + 1
                if local_owner == "south" and checked["original"]["unsigned_wrap"]["status"] != "completed":
                    witnesses.append({"py": py, "px": px, "count": count,
                                      "columns": columns[py, px, :count].tolist(),
                                      "trace": checked["original"]["unsigned_wrap"]})
    return {"schema": "qeq-sdk-source-bounds-model-v1",
            "status": "source-bounds-obligation-fails-under-unsigned-model",
            "interpretation": "Conditional host index model; compiled behavior unobserved.",
            "source_sha256": SOURCE_SHA256, "payload_sha256": PAYLOAD_SHA256,
            "qualification_sha256": QUALIFICATION_SHA256,
            "physical_blocks": 105, "candidate_block_branch_checks": 210,
            "candidate_bounds_and_column_order_pass": True,
            "empty_blocks_yx": empty, "original_model_statuses": statuses,
            "remote_north_witnesses_independent_of_local_owner": witnesses,
            "scheduler_modeled": False, "fpu_modeled": False, "device_executed": False}


if __name__ == "__main__":
    print(json.dumps(audit_actual(), indent=2, sort_keys=True))
