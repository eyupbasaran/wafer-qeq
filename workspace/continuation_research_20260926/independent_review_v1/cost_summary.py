"""Independent clock arithmetic only; never claims correctness or native custody.

ABI: uint16[25,40,30], ten chronological 48-bit timestamps per PE. The current
draft has t0 before local setup; start skew is unknown. Do not subtract clocks
belonging to different PEs. This module consumes arrays already joined to the
native evidence by the caller. It does not import any candidate/oracle/driver.
"""
import numpy as np

MOD = 1 << 48
LIMIT = 1 << 40
ROOT = 999
INTERVALS = {
    "local_setup": (0, 1),
    "setup_through_admission": (0, 2),
    "setup_through_first_H_entry": (0, 3),
    "H1_entry_through_H2_entry": (3, 6),
    "H2_entry_through_final_consensus": (6, 9),
    "two_H_entries_through_final_consensus": (3, 9),
    "paid_local_start_through_final_consensus": (0, 9),
    "H1_distribution": (3, 4),
    "H1_rows": (4, 5),
    "H2_distribution": (6, 7),
    "H2_rows": (7, 8),
}


def need(value, message):
    if not bool(value):
        raise ValueError(message)


def decode(wire):
    need(isinstance(wire, np.ndarray), "Clock input must be an array")
    need(wire.dtype == np.dtype("uint16") and wire.shape == (25, 40, 30),
         "Exact uint16[25,40,30] native clock ABI")
    words = wire.reshape(1000, 10, 3).astype(np.uint64)
    ticks = words[:, :, 0] + (words[:, :, 1] << 16) + (words[:, :, 2] << 32)
    # Explicit modulo permits one 48-bit counter wrap without cross-PE arithmetic.
    adjacent = (ticks[:, 1:] + MOD - ticks[:, :-1]) % MOD
    spans = (ticks[:, -1] + MOD - ticks[:, 0]) % MOD
    need(np.all(adjacent < LIMIT) and np.all(spans < LIMIT),
         "No reversed or ambiguous huge interval")
    need(np.all(adjacent.sum(axis=1) == spans), "Exact timestamp span decomposition")
    need(np.all(spans > 0), "Every PE has a positive observed span")
    return ticks


def duration(ticks, begin, end):
    return (ticks[:, end] + MOD - ticks[:, begin]) % MOD


def stats(values):
    return {
        "minimum": int(values.min()),
        "median": float(np.median(values)),
        "maximum": int(values.max()),
        "owners_at_maximum": np.flatnonzero(values == values.max()).tolist(),
        "root_owner_999": int(values[ROOT]),
    }


def summarize(wire):
    ticks = decode(wire)
    costs = {name: duration(ticks, *bounds) for name, bounds in INTERVALS.items()}
    setup = costs["setup_through_first_H_entry"]
    h1 = costs["H1_entry_through_H2_entry"]
    h2 = costs["H2_entry_through_final_consensus"]
    paid = costs["paid_local_start_through_final_consensus"]
    need(np.array_equal(setup + h1 + h2, paid), "Paid interval telescopes on every PE")
    maxsum = int(setup.max() + h1.max() + h2.max())
    return {
        "status": "CLOCK_ARITHMETIC_ONLY",
        "owners": 1000,
        "timestamps_per_owner": 10,
        "intervals": {name: stats(values) for name, values in costs.items()},
        "sum_of_separate_phase_maxima": maxsum,
        "max_of_complete_local_spans": int(paid.max()),
        "phase_maximum_sum_excess_over_complete_maximum": maxsum - int(paid.max()),
        "cross_PE_absolute_timestamps_subtracted": False,
        "local_entry_start_skew_measured": False,
        "global_common_start_makespan_proven": False,
        "native_correctness_or_custody_proven_by_this_helper": False,
    }


def relation(dense, halo):
    return {
        "dense": dense,
        "halo": halo,
        "halo_fewer": halo < dense,
        "dense_over_halo": dense / halo if halo else None,
        "halo_reduction_fraction": (dense - halo) / dense if dense else None,
    }


def common_root_span(wire):
    """Root BOOT-before-broadcast to DONE2-before-broadcast, not delivery tail."""
    need(isinstance(wire, np.ndarray) and wire.dtype == np.dtype("uint16")
         and wire.shape == (25, 40, 6), "Exact uint16[25,40,6] root clock ABI")
    flat = wire.reshape(1000, 6)
    need(np.all(flat[:ROOT] == 0), "Non-root common bracket words remain zero")
    words = flat[ROOT].reshape(2, 3)
    ticks = [int(row[0]) + 65536 * int(row[1]) + 4294967296 * int(row[2])
             for row in words]
    span = (ticks[1] - ticks[0]) % MOD
    need(0 < span < LIMIT, "Positive unambiguous root common bracket")
    return {
        "cycles": span,
        "begin": "INITIAL_BOOT_ROOT_BEFORE_BROADCAST_BEFORE_ANY_SETUP",
        "end": "TERMINAL_DONE_EPOCH2_ROOT_BEFORE_BROADCAST_AFTER_ALL_ROWS",
        "includes": "initial broadcast, setup, both complete H work, intermediate agreements, final reduction",
        "excludes": "initial BOOT reduction, terminal broadcast delivery tail, host and compile costs",
        "complete_host_entry_latency": False,
    }


def compare(dense_wire, halo_wire, dense_root=None, halo_root=None):
    dense, halo = summarize(dense_wire), summarize(halo_wire)
    comparisons = {}
    for name in INTERVALS:
        a, b = dense["intervals"][name], halo["intervals"][name]
        comparisons[name] = {
            "maximum_local_span": relation(a["maximum"], b["maximum"]),
            "root_local_span": relation(a["root_owner_999"], b["root_owner_999"]),
        }
    paid = comparisons["paid_local_start_through_final_consensus"]
    h1 = comparisons["H1_entry_through_H2_entry"]
    h2 = comparisons["H2_entry_through_final_consensus"]
    paid_wins = all(item["halo_fewer"] for item in paid.values())
    h_wins = all(item["halo_fewer"] for row in (h1, h2) for item in row.values())
    need((dense_root is None) == (halo_root is None), "Both common-root captures or neither")
    common = None
    if dense_root is not None:
        a, b = common_root_span(dense_root), common_root_span(halo_root)
        common = dict(dense=a, halo=b, comparison=relation(a["cycles"], b["cycles"]))
    return {
        "status": "PAIRED_CLOCK_ARITHMETIC_ONLY",
        "dense": dense,
        "halo": halo,
        "comparisons": comparisons,
        "two_use_paid_local_bracket_win_root_and_max": paid_wins,
        "both_H_local_bracket_wins_root_and_max": h_wins,
        "root_common_paid_bracket": common,
        "two_use_paid_common_bracket_win": None if common is None else common["comparison"]["halo_fewer"],
        "component_speed_admission": "EXTERNAL_CORRECTNESS_MEMORY_CUSTODY_AND_START_SCOPE_REQUIRED",
        "publication_claim": False,
        "reuse_break_even": "NOT_INFERRED_FROM_TWO_DIFFERENT_VECTOR_OBSERVATIONS",
    }
