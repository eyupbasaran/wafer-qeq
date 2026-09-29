"""Validate and summarize six retrieved M3 profiling captures without SDK access."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

N, WIDTH, HEIGHT, CAPACITY = 105, 15, 7, 1024
MASK, HALF = (1 << 48) - 1, 1 << 47
RUNS = ("0-original", "1-off", "2-on", "3-on", "4-off", "5-original")
STATS = [43, 41, 43, 0, 0, 0, 6, 7]
SCALAR_COUNTS = {2: 1, 4: 1, 6: 43, 7: 43, 9: 7, 10: 42, 11: 42, 13: 1, 14: 1}
PARITY_FIELDS = (
    "x", "residual", "z", "p", "ap", "fresh_residual", "q", "diagnostics",
    "metrics", "stats", "status_words", "p_trace", "ap_trace", "active_trace",
)
FLOAT_SHAPES = {**{k: (N, 2) for k in ("x", "residual", "z", "p", "ap", "fresh_residual")},
                "q": (N,), "diagnostics": (N, 12), "metrics": (N, 16),
                "p_trace": (N, 128, 2), "ap_trace": (N, 128, 2)}
INT_SHAPES = {"stats": (N, 8), "status_words": (N, 4), "path_audit": (N, 5), "active_trace": (N, 128)}


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bit_equal(a, b):
    return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()


def shaped(a, dtype, shape, label):
    require(a.dtype == np.dtype(dtype) and a.shape == shape,
            f"{label}: expected {np.dtype(dtype)}{shape}, got {a.dtype}{a.shape}")


def decode48(words):
    require(words.dtype == np.uint16 and words.shape[-1] == 3, "Invalid u48 timestamp words")
    return (words[..., 0].astype(np.uint64) | (words[..., 1].astype(np.uint64) << np.uint64(16))
            | (words[..., 2].astype(np.uint64) << np.uint64(32)))


def relative48(raw, reference):
    value = (raw.astype(np.uint64) - reference.astype(np.uint64)) & np.uint64(MASK)
    require(np.all(value < HALF), "Timestamp precedes reference or exceeds half-wrap window")
    return value.astype(np.int64)


def corrected_reference(words):
    shaped(words, np.uint16, (N, 3), "time_ref")
    rank = np.arange(N, dtype=np.int64)
    correction = WIDTH + HEIGHT - 2 - (rank % WIDTH + rank // WIDTH)
    return (decode48(words) - correction.astype(np.uint64)) & np.uint64(MASK)


def whole_timing(arrays):
    shaped(arrays["time_words"], np.uint16, (N, 6), "time_words")
    reference = corrected_reference(arrays["time_ref"])
    start = relative48(decode48(arrays["time_words"][:, :3]), reference)
    end = relative48(decode48(arrays["time_words"][:, 3:]), reference)
    require(np.all(end > start), "Whole-solve end must follow start on every PE")
    return {"reference": reference, "start": start, "end": end,
            "duration": end - start, "envelope": int(end.max() - start.min())}


def frozen_sequence():
    """Exact marker sequence of the unchanged 43-update successful control path."""
    events = [(1, 0), (7, 2), (0, 2), (4, 2), (5, 3), (0, 3),
              (6, 3), (8, 3), (7, 4), (0, 4)]
    previous_phase = 4
    for iteration in range(1, 44):
        events += [(2, previous_phase), (3, 5), (0, 5), (6, 5), (0, 5),
                   (7, 6), (0, 6), (9, 6), (7, 7), (0, 7)]
        previous_phase = 7
        if iteration in (8, 16, 24, 32, 40, 41, 43):
            events += [(4, 7), (5, 8), (0, 8), (6, 8), (12, 8), (7, 9), (0, 9)]
            previous_phase = 9
        if iteration < 43:
            events += [(10, previous_phase), (7, 10), (0, 10), (11, 10), (7, 11), (0, 11)]
            previous_phase = 11
    events += [(4, previous_phase), (5, 12), (0, 12), (6, 12), (13, 12),
               (7, 13), (0, 13), (14, 13), (7, 14), (0, 14), (14, 14), (15, 14)]
    require(len(events) == 753, "Internal frozen sequence length changed")
    return np.asarray(events, dtype=np.uint16)


def check_schema(schema):
    require(schema.get("schema") == "waferqeq-m3-phase-profile-v1" and schema.get("version") == 1,
            "Unsupported profiling schema")
    require(schema.get("capacity_default") == CAPACITY and schema.get("record_words") == 5,
            "Unexpected profile capacity/record layout")
    require(schema.get("record_fields") == ["category", "solver_phase", "tsc_low16", "tsc_mid16", "tsc_high16"],
            "Unexpected profile record fields")
    require(set(schema["categories"]) == {str(i) for i in range(16)}, "Unexpected category IDs")
    require(set(schema["solver_phases"]) == {str(i) for i in range(16)}, "Unexpected solver phase IDs")
    expected = schema["expected_successful_frozen_path"]
    for key, value in {"stats": STATS, "profile_records": 753, "gather_p_calls": 43,
                       "gather_x_calls": 9, "fused_spmv_calls": 52, "scalar_collective_calls": 181}.items():
        require(expected.get(key) == value, f"Schema frozen expectation differs: {key}")
    require(expected["scalar_collective_phase_counts"] == {str(k): v for k, v in SCALAR_COUNTS.items()},
            "Schema scalar phase counts differ")


def validate_profile(arrays, enabled):
    timing = whole_timing(arrays)
    meta, events = arrays["profile_meta"], arrays["profile_events"]
    shaped(meta, np.uint32, (N, 4), "profile_meta")
    shaped(events, np.uint16, (N, CAPACITY, 5), "profile_events")
    expected_meta = [1, int(enabled), 753 if enabled else 0, 0]
    require(np.all(meta == np.asarray(expected_meta, np.uint32)), "Profile metadata/count/overflow mismatch")
    if not enabled:
        require(np.all(events == 0), "Disabled profiling buffer is nonzero")
        return {**timing, "enabled": False}
    count = int(meta[0, 2])
    require(np.all(events[:, count:] == 0), "Unused profile records are nonzero")
    sequence = frozen_sequence()
    require(np.all(events[:, :count, :2] == sequence[None, :, :]),
            "Profile category/phase sequence differs from frozen state machine")
    timestamps = relative48(decode48(events[:, :count, 2:]), timing["reference"][:, None])
    require(np.array_equal(timestamps[:, 0], timing["start"]), "First profile timestamp differs from whole start")
    require(np.array_equal(timestamps[:, -1], timing["end"]), "Final profile timestamp differs from whole end")
    # Both exports copy the same gather_tsc_start/end buffers in the CSL source.
    # Compare the raw words so every P-gather profile boundary is independently
    # tied to the pre-existing gather trace, including a possible u48 wrap.
    gather = arrays["gather_trace_words"]
    shaped(gather, np.uint16, (N, 128, 6), "gather_trace_words")
    p_markers = np.flatnonzero(sequence[:, 0] == 3)
    require(len(p_markers) == 43, "P-gather marker count differs")
    require(np.array_equal(events[:, p_markers, 2:], gather[:, :43, :3]),
            "P-gather profile start differs from existing gather trace")
    require(np.array_equal(events[:, p_markers + 1, 2:], gather[:, :43, 3:]),
            "P-gather profile end differs from existing gather trace")
    intervals = np.diff(timestamps, axis=1)
    require(np.all(intervals > 0), "Profile timestamps are unordered or contain a zero interval")
    require(np.all(timestamps >= timing["start"][:, None]) and np.all(timestamps <= timing["end"][:, None]),
            "Profile timestamp is outside whole-solve interval")
    category = sequence[:-1, 0]
    phases = sequence[:-1, 1]
    totals = np.stack([intervals[:, category == c].sum(axis=1) for c in range(15)], axis=1)
    require(np.array_equal(totals.sum(axis=1), timing["duration"]), "Per-PE category sum does not equal whole duration")
    counts = {c: int(np.sum(category == c)) for c in range(15)}
    require(counts[3] == 43 and counts[5] == 9 and counts[6] == 52 and counts[7] == 181,
            "Static call counts mismatch")
    scalar_counts = {p: int(np.sum((category == 7) & (phases == p))) for p in SCALAR_COUNTS}
    require(scalar_counts == SCALAR_COUNTS, "Scalar collective phase counts mismatch")
    scalar = np.stack([intervals[:, (category == 7) & (phases == p)].sum(axis=1) for p in SCALAR_COUNTS], axis=1)
    require(np.array_equal(scalar.sum(axis=1), totals[:, 7]), "Scalar subdivision is not additive")
    return {**timing, "enabled": True, "timestamps": timestamps, "intervals": intervals,
            "categories": totals, "scalar": scalar, "category_counts": counts,
            "scalar_counts": scalar_counts, "p_gather_markers_match_existing_trace": True}


def validate_arrays(arrays):
    for field, shape in FLOAT_SHAPES.items():
        shaped(arrays[field], np.float32, shape, field)
        require(np.all(np.isfinite(arrays[field])), f"Nonfinite scientific array: {field}")
    for field, shape in INT_SHAPES.items():
        shaped(arrays[field], np.uint32, shape, field)
    status = arrays["status_words"]
    require(np.all(status[:, 0] == 2) and np.array_equal(status[:, 1], np.arange(N))
            and np.all(status[:, 2] <= 66) and np.all(status[:, 3] == 15), "Invalid completion/rank/row length/final phase")
    require(np.all(arrays["stats"] == np.asarray(STATS, np.uint32)), "Frozen solver stats differ")
    require(np.all(arrays["path_audit"] == np.asarray([0, 43, 43, 0, 0], np.uint32)), "Control path audit differs")
    for field in ("diagnostics", "metrics", "stats"):
        require(np.all(arrays[field].view(np.uint32) == arrays[field][:1].view(np.uint32)), f"{field} not replicated")
    active = np.zeros((N, 128), np.uint32)
    active[:, :41], active[:, 41:43] = 3, 2
    require(np.array_equal(arrays["active_trace"], active), "Active trace mismatch")
    for field in ("p_trace", "ap_trace"):
        require(np.all(arrays[field][:, 43:].view(np.uint32) == 0), f"{field}: unused trace is nonzero")
    require(np.all(arrays["p_trace"][:, 41:43, 0].view(np.uint32) == 0), "Inactive RHS owner word is not +0.0")
    timing = whole_timing(arrays)
    gather = arrays["gather_trace_words"]
    shaped(gather, np.uint16, (N, 128, 6), "gather_trace_words")
    require(np.all(gather[:, 43:] == 0), "Unused gather timestamps nonzero")
    start = relative48(decode48(gather[:, :43, :3]), timing["reference"][:, None])
    end = relative48(decode48(gather[:, :43, 3:]), timing["reference"][:, None])
    require(np.all(start >= timing["start"][:, None]) and np.all(end <= timing["end"][:, None])
            and np.all(end > start) and np.all(end[:, :-1] <= start[:, 1:]), "Gather timestamps invalid")
    return {**timing, "gather_start": start, "gather_end": end}


def stats(values):
    return {"min_cycles": int(np.min(values)), "median_cycles": float(np.median(values)),
            "mean_cycles": float(np.mean(values)), "max_cycles": int(np.max(values)),
            "sum_pe_cycles": int(np.sum(values))}


def aggregate(root):
    root = Path(root).resolve(strict=True)
    schema_path = root / "generated/profile_schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    check_schema(schema)
    arrays, records, timings, profiles = {}, {}, {}, {}
    provenance = {}
    for run in RUNS:
        folder = root / "captures" / run
        record = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        mode = run.split("-", 1)[1]
        require(record.get("schema") == "qeq-diagnostic-profile-capture-v1" and record.get("status") == "validated"
                and record.get("mode") == mode, f"{run}: invalid capture status/schema/mode")
        require(record.get("raw_sha256") == digest(folder / "raw.npz"), f"{run}: raw hash mismatch")
        require(isinstance(record.get("validation"), dict), f"{run}: missing independent validation record")
        with np.load(folder / "raw.npz", allow_pickle=False) as archive:
            data = {key: archive[key].copy() for key in archive.files}
        expected_keys = set(FLOAT_SHAPES) | set(INT_SHAPES) | {"time_words", "time_ref", "gather_trace_words"}
        if mode != "original":
            expected_keys |= {"profile_meta", "profile_events"}
        require(set(data) == expected_keys, f"{run}: raw key set differs")
        timings[run] = validate_arrays(data)
        require(record["validation"].get("full_solve_cycles") == timings[run]["envelope"], f"{run}: reported cycles mismatch")
        if mode != "original":
            profiles[run] = validate_profile(data, mode == "on")
            require(int(record["compiled_params"]["ENABLE_PROFILE"]) == int(mode == "on")
                    and int(record["compiled_params"]["MAX_PROFILE_EVENTS"]) == CAPACITY, f"{run}: compile profile parameters differ")
        arrays[run], records[run] = data, record
        provenance[run] = {"raw_sha256": digest(folder / "raw.npz"), "result_sha256": digest(folder / "result.json"),
                           "compiled_tree_sha256": record["compiled_tree_sha256"]}
    baseline = arrays[RUNS[0]]
    for run in RUNS[1:]:
        for field in PARITY_FIELDS + ("path_audit",):
            require(bit_equal(baseline[field], arrays[run][field]), f"{run}: bitwise parity failed for {field}")
        for field in ("input_hashes", "package_manifest_sha256"):
            require(records[run].get(field) == records[RUNS[0]].get(field), f"{run}: common provenance differs: {field}")
    manifest_path = root / "package_manifest.json"
    require(records[RUNS[0]]["package_manifest_sha256"] == digest(manifest_path), "Retrieved package manifest hash mismatch")
    repetitions = {}
    for mode, pair in {"original": (RUNS[0], RUNS[5]), "off": (RUNS[1], RUNS[4]), "on": (RUNS[2], RUNS[3])}.items():
        a, b = pair
        require(records[a]["compiled_tree_sha256"] == records[b]["compiled_tree_sha256"], f"{mode}: build changed between repeats")
        # The reference clock is sampled before untimed host launch/setup work.
        # Remove one common origin per run, preserving all PE-to-PE skew.
        origins = {run: int(timings[run]["start"].min()) for run in pair}
        for field in ("start", "end", "gather_start", "gather_end"):
            require(np.array_equal(timings[a][field]-origins[a], timings[b][field]-origins[b]),
                    f"{mode}: nondeterministic whole-start-aligned {field}")
        require(np.array_equal(timings[a]["duration"], timings[b]["duration"]),
                f"{mode}: nondeterministic per-PE duration")
        if mode == "on":
            require(np.array_equal(profiles[a]["timestamps"]-origins[a], profiles[b]["timestamps"]-origins[b]),
                    "on: nondeterministic whole-start-aligned profile timestamps")
            for field in ("intervals", "categories", "scalar"):
                require(np.array_equal(profiles[a][field], profiles[b][field]), f"on: nondeterministic profile {field}")
        repetitions[mode] = {"runs": list(pair), "whole_start_aligned_timestamps_and_durations_exactly_equal": True,
                             "reference_to_whole_start_cycles": origins,
                             "cycles": [timings[a]["envelope"], timings[b]["envelope"]]}
    totals = {mode: float(np.mean(info["cycles"])) for mode, info in repetitions.items()}
    overhead = {}
    for base, candidate in (("original", "off"), ("off", "on"), ("original", "on")):
        overhead[f"{candidate}_versus_{base}"] = {"baseline_cycles": totals[base], "candidate_cycles": totals[candidate],
                                                    "delta_cycles": totals[candidate] - totals[base],
                                                    "percent": 100.0 * (totals[candidate] / totals[base] - 1.0)}
    profile = profiles["2-on"]
    critical = int(np.argmax(profile["end"]))
    durations, categories = profile["duration"], profile["categories"]
    start_skew = profile["start"] - profile["start"].min()
    completion_lag = profile["end"].max() - profile["end"]
    require(int(durations[critical] + start_skew[critical]) == profile["envelope"], "Critical PE envelope reconciliation failed")
    category_rows, per_pe_rows, scalar_rows = [], [], []
    for category in range(15):
        values = categories[:, category]
        name = schema["categories"][str(category)]
        row = {"category": category, "name": name, "calls_per_pe": profile["category_counts"][category],
               **stats(values), "percent_of_summed_pe_duration": 100.0 * float(values.sum()) / float(durations.sum()),
               "mean_local_percent": float(np.mean(100.0 * values / durations)),
               "critical_pe_cycles": int(values[critical]), "critical_pe_local_percent": 100.0 * float(values[critical]) / float(durations[critical])}
        category_rows.append(row)
        for rank in range(N):
            per_pe_rows.append({"rank": rank, "x": rank % WIDTH, "y": rank // WIDTH,
                                "category": category, "name": name, "cycles": int(values[rank]),
                                "local_percent": 100.0 * float(values[rank]) / float(durations[rank]),
                                "whole_local_cycles": int(durations[rank]), "start_skew_cycles": int(start_skew[rank]),
                                "completion_lag_cycles": int(completion_lag[rank]), "is_latest_finishing_pe": rank == critical})
    for index, phase in enumerate(SCALAR_COUNTS):
        values = profile["scalar"][:, index]
        scalar_rows.append({"solver_phase": phase, "name": schema["solver_phases"][str(phase)],
                            "calls_per_pe": SCALAR_COUNTS[phase], **stats(values),
                            "percent_of_summed_scalar_pe_cycles": 100.0 * float(values.sum()) / float(categories[:, 7].sum()),
                            "percent_of_summed_pe_duration": 100.0 * float(values.sum()) / float(durations.sum()),
                            "critical_pe_cycles": int(values[critical])})
    critical_record = {"rank": critical, "x": critical % WIDTH, "y": critical // WIDTH,
                       "ties_for_latest_completion": np.flatnonzero(profile["end"] == profile["end"].max()).tolist(),
                       "instrumented_whole_envelope_cycles": profile["envelope"],
                       "local_duration_cycles": int(durations[critical]), "start_skew_cycles": int(start_skew[critical]),
                       "reconciles_envelope": True,
                       "categories": [{"category": row["category"], "name": row["name"], "cycles": row["critical_pe_cycles"],
                                       "local_percent": row["critical_pe_local_percent"]} for row in category_rows]}
    summary = {"schema": "waferqeq-m3-profile-analysis-v1", "status": "validated", "source_root": str(root),
               "six_capture_scientific_bitwise_parity": True, "original_validator_results_bound_by_raw_hashes": True,
               "independent_chemistry_oracles_rerun_locally": False, "profile_schema_sha256": digest(schema_path),
               "provenance": provenance, "replications": repetitions, "overhead": overhead,
               "profile_counts": {"records": 753, "gather_p": 43, "gather_x": 9, "spmv": 52, "scalar_collectives": 181},
               "instrumented_profile": {"source_capture": "2-on", "whole_envelope_cycles": profile["envelope"],
                                        "p_gather_markers_match_existing_trace": profile["p_gather_markers_match_existing_trace"],
                                        "per_pe_local_duration": stats(durations), "categories": category_rows,
                                        "scalar_phases": scalar_rows, "critical_pe": critical_record},
               "interpretation": ["Phase percentages describe the instrumented image and include timestamp/recording costs.",
                                  "Collective intervals include launch, task scheduling, rank waiting and completion; they are not network-only latency.",
                                  "Per-PE category intervals are exclusive and additive. Cross-PE category maxima must not be added.",
                                  "The latest-finishing PE breakdown is a timeline decomposition, not a causal critical-path proof.",
                                  "A large ON/OFF overhead limits attribution of measured fractions to the original image."]}
    return summary, per_pe_rows, category_rows, scalar_rows, critical_record


def write_outputs(output, result):
    summary, per_pe, categories, scalar, critical = result
    output = Path(output).absolute()
    output.mkdir(parents=False, exist_ok=False)
    for filename, data in (("analysis.json", summary), ("critical_pe.json", critical)):
        with (output / filename).open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write("\n")
    for filename, rows in (("per_pe.csv", per_pe), ("categories.csv", categories), ("scalar_phases.csv", scalar)):
        with (output / filename).open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def self_test():
    def words(raw):
        raw = np.asarray(raw, np.uint64)
        return np.stack([(raw >> np.uint64(shift)) & np.uint64(65535) for shift in (0, 16, 32)], axis=-1).astype(np.uint16)
    sequence = frozen_sequence()
    count = len(sequence)
    rank = np.arange(N)
    correction = WIDTH + HEIGHT - 2 - (rank % WIDTH + rank // WIDTH)
    reference = np.full(N, MASK - 500, np.uint64)
    relative = 100 + rank[:, None] * 3 + np.arange(count)[None, :] * 10
    raw = (reference[:, None] + relative.astype(np.uint64)) & np.uint64(MASK)
    events = np.zeros((N, CAPACITY, 5), np.uint16)
    events[:, :count, :2] = sequence
    events[:, :count, 2:] = words(raw)
    p_markers = np.flatnonzero(sequence[:, 0] == 3)
    gather = np.zeros((N, 128, 6), np.uint16)
    gather[:, :43, :3] = words(raw[:, p_markers])
    gather[:, :43, 3:] = words(raw[:, p_markers + 1])
    fixture = {"profile_meta": np.tile(np.asarray([1, 1, count, 0], np.uint32), (N, 1)), "profile_events": events,
               "time_words": np.concatenate([words(raw[:, 0]), words(raw[:, -1])], axis=1),
               "time_ref": words((reference + correction.astype(np.uint64)) & np.uint64(MASK)),
               "gather_trace_words": gather}
    validated = validate_profile(fixture, True)
    require(np.all(validated["duration"] == (count - 1) * 10), "Synthetic wrap duration mismatch")
    require(np.array_equal(validated["categories"].sum(axis=1), validated["duration"]), "Synthetic partition failed")
    require(validated["envelope"] == (count - 1) * 10 + 3 * (N - 1), "Synthetic skew envelope mismatch")
    cases = 1
    aligned = validated["timestamps"] - validated["start"].min()
    for label, shift in (("common_offset", np.full((N, 1), 123456, np.uint64)),
                         ("changed_pe_skew", (rank == 0).astype(np.uint64)[:, None])):
        changed_raw = (raw + shift) & np.uint64(MASK)
        changed = {key: value.copy() for key, value in fixture.items()}
        changed["time_words"] = np.concatenate([words(changed_raw[:, 0]), words(changed_raw[:, -1])], axis=1)
        changed["profile_events"][:, :count, 2:] = words(changed_raw)
        changed["gather_trace_words"][:, :43, :3] = words(changed_raw[:, p_markers])
        changed["gather_trace_words"][:, :43, 3:] = words(changed_raw[:, p_markers + 1])
        shifted = validate_profile(changed, True)
        require(np.array_equal(shifted["duration"], validated["duration"]), f"{label}: local durations changed")
        same_aligned = np.array_equal(shifted["timestamps"] - shifted["start"].min(), aligned)
        require(same_aligned == (label == "common_offset"), f"{label}: common-origin normalization failed")
        cases += 1
    for mutation in ("backwards", "wrong_phase", "nonzero_unused", "overflow", "wrong_first", "zero_interval",
                     "gather_start_mismatch", "gather_end_mismatch"):
        bad = {key: value.copy() for key, value in fixture.items()}
        if mutation == "backwards":
            bad["profile_events"][0, 30, 2:] = words(raw[0, 28])
        elif mutation == "wrong_phase":
            bad["profile_events"][0, 30, 1] = 15
        elif mutation == "nonzero_unused":
            bad["profile_events"][0, count, 0] = 1
        elif mutation == "overflow":
            bad["profile_meta"][0, 3] = 1
        elif mutation == "wrong_first":
            bad["profile_events"][0, 0, 2:] = words((raw[0, 0] + np.uint64(1)) & np.uint64(MASK))
        elif mutation == "gather_start_mismatch":
            bad["gather_trace_words"][0, 0, :3] = words((raw[0, p_markers[0]] + np.uint64(1)) & np.uint64(MASK))
        elif mutation == "gather_end_mismatch":
            bad["gather_trace_words"][0, 0, 3:] = words((raw[0, p_markers[0] + 1] + np.uint64(1)) & np.uint64(MASK))
        else:
            bad["profile_events"][0, 30, 2:] = bad["profile_events"][0, 29, 2:]
        try:
            validate_profile(bad, True)
        except ValueError:
            cases += 1
        else:
            raise AssertionError(f"Invalid synthetic profile accepted: {mutation}")
    off = {key: value.copy() for key, value in fixture.items()}
    off["profile_meta"][:] = [1, 0, 0, 0]
    off["profile_events"][:] = 0
    validate_profile(off, False)
    return {"status": "passed", "cases": cases + 1, "coverage": "48-bit wrap, common-offset normalization, changed PE skew detection, exact phase sequence, additive intervals, exact P-gather trace boundaries, eight invalid profiles, disabled mode"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        print(json.dumps(self_test(), indent=2))
    else:
        if args.root is None or args.output is None:
            parser.error("--root and --output are required")
        result = aggregate(args.root)
        write_outputs(args.output, result)
        print(json.dumps({"status": result[0]["status"], "output": str(args.output), "overhead": result[0]["overhead"]}, indent=2))


if __name__ == "__main__":
    main()
