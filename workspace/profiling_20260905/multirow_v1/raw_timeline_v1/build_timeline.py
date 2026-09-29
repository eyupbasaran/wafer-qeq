"""Generate a fresh raw macro-stage timeline from the qualified control source.

Compiler-free source transformation only. No SDK, network, simulation, or writes
to original sources. Duration arithmetic and sequence validation stay on host.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "device_v1/package-v1/repo/experiments/006_cho105_sparse_wse"
PINS = {
    "pe_multirow_control.csl": "f0d11f33759857b43f7ff41e41541f3a245d365a74f7c58ec5e186c08ae325ea",
    "layout_multirow_control.csl": "6d95092fec3e7de1ebfe7854138cc4e6c13fb815ed80dd950d4285c176800cab",
}
CAPACITY = 102
REFRESH_UPDATES = (8, 16, 24, 32, 40, 45, 46)
EXPORTS = {"phase_trace_words": ("u16", 3 * CAPACITY), "timeline_meta": ("u32", 4)}
META_FIELDS = ["schema_version", "enabled", "completed_points", "overflow"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def expected_points():
    """The source-derived successful common-tolerance path for either geometry."""
    points = [
        {"marker": "whole_start", "iteration": 0, "interval_category": "setup"},
        {"marker": "initial_x", "iteration": 0, "interval_category": "initial_x"},
    ]
    for iteration in range(1, 47):
        points.append({"marker": "p_update", "iteration": iteration, "interval_category": "p_update"})
        if iteration in REFRESH_UPDATES:
            points.append({"marker": "refresh_x", "iteration": iteration, "interval_category": "refresh_x"})
        if iteration < 46:
            points.append({"marker": "rho_direction", "iteration": iteration, "interval_category": "direction"})
    points.extend([
        {"marker": "final_x", "iteration": 46, "interval_category": "final_x"},
        {"marker": "whole_end", "iteration": 46, "interval_category": None},
    ])
    if len(points) != CAPACITY:
        raise ValueError("Declared 46-update timeline census changed")
    return [{"point_index": index, **point} for index, point in enumerate(points)]


DECLARATIONS = """
// Raw macro-stage timeline: all timestamp decoding and sums are host-only.
// 102 points * 3 u16 + 4 u32 metadata = 628 exported bytes per PE.
const TIMELINE_CAPACITY: i16 = 102;
var phase_trace_words = @zeros([3 * TIMELINE_CAPACITY]u16);
// version, enabled, completed_points, overflow
var timeline_meta = @zeros([4]u32);
var timeline_scratch = @zeros([timestamp.tsc_size_words]u16);
var timeline_active: bool = false;
var phase_trace_words_ptr: [*]u16 = &phase_trace_words;
var timeline_meta_ptr: [*]u32 = &timeline_meta;

fn reset_timeline() void {
  timeline_active = false;
  for (@range(i16, 3 * TIMELINE_CAPACITY)) |i| {
    phase_trace_words[i] = 0;
  }
  timeline_meta[0] = 1;
  timeline_meta[1] = @as(u32, ENABLE_PROFILE);
  timeline_meta[2] = 0;
  timeline_meta[3] = 0;
}

// Called only within an enabled, active full solve. No scientific return path.
fn timeline_append(words: [*]u16) void {
  if (timeline_meta[2] >= @as(u32, TIMELINE_CAPACITY)) {
    timeline_meta[3] = 1;
  } else {
    const base: i16 = 3 * @as(i16, timeline_meta[2]);
    phase_trace_words[base] = words[0];
    phase_trace_words[base + 1] = words[1];
    phase_trace_words[base + 2] = words[2];
    timeline_meta[2] += 1;
  }
}

fn timeline_mark() void {
  if ((ENABLE_PROFILE == 1) and timeline_active) {
    timestamp.get_timestamp(&timeline_scratch);
    timeline_append(&timeline_scratch);
  }
}
"""

BEGIN = """  reset_timeline();
  timestamp.get_timestamp(&tsc_start);
  timeline_active = (ENABLE_PROFILE == 1) and (!diagnostic);
  if ((ENABLE_PROFILE == 1) and timeline_active) {
    timeline_append(&tsc_start);
  }"""

END = """  timestamp.get_timestamp(&tsc_end);
  if ((ENABLE_PROFILE == 1) and timeline_active) {
    timeline_append(&tsc_end);
  }
  timeline_active = false;"""

HOOKS = (
    ("fn gather_p() void {", "p-update entry"),
    ("fn gather_x(next_phase: i16) void {", "initial/refresh/final x entry"),
    ("fn start_rho_reduction(restart: bool) void {", "direction entry"),
)


class Rewriter:
    """Exact anchored substitutions with a reversible operation ledger."""
    def __init__(self, original):
        self.original, self.text, self.operations = original, original, []

    def replace(self, old, new, label):
        count = self.text.count(old)
        if count != 1:
            raise ValueError(f"{label}: expected one exact source anchor, found {count}")
        self.text = self.text.replace(old, new, 1)
        self.operations.append({"label": label, "old": old, "new": new})

    def finish(self):
        reverse = self.text
        for operation in reversed(self.operations):
            if reverse.count(operation["new"]) != 1:
                raise ValueError("Ambiguous reverse anchor: " + operation["label"])
            reverse = reverse.replace(operation["new"], operation["old"], 1)
        if reverse != self.original:
            raise ValueError("Source reversibility check failed")
        return self.text, self.operations


def instrument_pe(original):
    rw = Rewriter(original)
    rw.replace("param MAX_GATHER_RECORDS: i16;", "param MAX_GATHER_RECORDS: i16;\nparam ENABLE_PROFILE: i16;", "profile compile parameter")
    rw.replace("fn abs_f32(value: f32) f32 {", DECLARATIONS + "\nfn abs_f32(value: f32) f32 {", "raw timeline state and helpers")
    rw.replace("  timestamp.get_timestamp(&tsc_start);", BEGIN, "reset before original whole start; copy original start")
    rw.replace("  timestamp.get_timestamp(&tsc_end);", END, "copy original whole end and deactivate")
    for signature, label in HOOKS:
        rw.replace(signature, signature + "\n  timeline_mark();", label)
    exports = "".join(f'  @export_symbol({name}_ptr, "{name}");\n' for name in EXPORTS)
    rw.replace('  @export_symbol(diag_ptr, "diag");', exports + '  @export_symbol(diag_ptr, "diag");', "timeline exports")
    output, ledger = rw.finish()
    # All old calls retain their argument expressions and their source order.
    for pattern, label in (
        (r"reduce_mod\.allreduce\([^\n]+\);", "collectives"),
        (r"fused_spmv\(&global_vector\)", "SpMV calls"),
        (r"timestamp\.get_timestamp\(&(?!(?:timeline_scratch)\b)[^\n]+\);", "original timestamps"),
    ):
        if re.findall(pattern, original) != re.findall(pattern, output):
            raise ValueError("Original " + label + " changed")
    if original.count("fused_spmv(&global_vector)") != 5:
        raise ValueError("Expected four full-solve and one excluded probe SpMV site")
    return output, ledger


def instrument_layout(original):
    rw = Rewriter(original)
    rw.replace("param MAX_GATHER_RECORDS: i16;", "param MAX_GATHER_RECORDS: i16;\nparam ENABLE_PROFILE: i16 = 0;", "profile compile parameter")
    rw.replace("layout {", "layout {\n  @comptime_assert((ENABLE_PROFILE == 0) or (ENABLE_PROFILE == 1));", "profile parameter bounds")
    rw.replace('"pe_multirow_control.csl"', '"pe_timeline.csl"', "separate PE filename")
    rw.replace("        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,", "        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,\n        .ENABLE_PROFILE = ENABLE_PROFILE,", "forward compile parameter")
    exports = "".join(f'  @export_name("{name}", [*]{dtype}, true);\n' for name, (dtype, _) in EXPORTS.items())
    rw.replace('  @export_name("diag", [*]f32, true);', exports + '  @export_name("diag", [*]f32, true);', "timeline ABI exports")
    return rw.finish()


def timeline_schema():
    points = expected_points()
    counts = Counter(point["interval_category"] for point in points[:-1])
    nested = [{"gather_index": point["iteration"] - 1, "iteration": point["iteration"],
               "start_point_index": point["point_index"], "end_point_index": point["point_index"] + 1}
              for point in points if point["marker"] == "p_update"]
    return {
        "schema": "waferqeq-multirow-raw-timeline-v1", "version": 1,
        "capacity": CAPACITY, "exported_bytes_per_pe": 628,
        "arrays": {
            "phase_trace_words": {"dtype": "uint16", "per_pe_shape": [102, 3], "transfer_words_per_pe": 306},
            "timeline_meta": {"dtype": "uint32", "per_pe_shape": [4], "transfer_words_per_pe": 4},
        },
        "point_word_fields": ["low16", "mid16", "high16"], "meta_fields": META_FIELDS,
        "enabled_success_meta": [1, 1, 102, 0], "disabled_meta": [1, 0, 0, 0],
        "disabled_trace_zero": True,
        "expected_successful_path": {
            "point_count": 102, "interval_count": 101, "new_timestamp_calls": 100,
            "points": points, "category_counts": dict(counts), "nested_p_gathers": nested,
            "completed_updates": 46, "refresh_updates": list(REFRESH_UPDATES),
            "gather_p_calls": 46, "gather_x_calls": 9, "direction_calls": 45,
            "fused_spmv_calls": 55, "scalar_collective_calls": 193,
            "macro_work": {
                "setup": {"calls": 1, "scalar_collectives": 1, "spmvs": 0, "vector_gathers": 0},
                "initial_x": {"calls": 1, "scalar_collectives": 1, "spmvs": 1, "vector_gathers": 1},
                "p_update": {"calls": 46, "scalar_collectives": 92, "spmvs": 46, "vector_gathers": 46},
                "refresh_x": {"calls": 7, "scalar_collectives": 7, "spmvs": 7, "vector_gathers": 7},
                "direction": {"calls": 45, "scalar_collectives": 90, "spmvs": 0, "vector_gathers": 0},
                "final_x": {"calls": 1, "scalar_collectives": 2, "spmvs": 1, "vector_gathers": 1},
            },
        },
        "source_hooks": [
            {"function": "start_solve", "line": 1297, "boundary": "copy original tsc_start after reset before that timestamp"},
            {"function": "gather_p", "line": 324, "boundary": "entry, before original overflow guard and preparation"},
            {"function": "gather_x", "line": 288, "boundary": "entry, before prepare_gather; initial/refresh/final label from frozen sequence"},
            {"function": "start_rho_reduction", "line": 802, "boundary": "entry, before restart flag and local arithmetic"},
            {"function": "finish_run", "line": 299, "boundary": "copy original tsc_end, then deactivate"},
        ],
        "activation": "Reset before original whole start. Active only for ENABLE_PROFILE=1 full solve; one-update, sync and probe do not activate recording. End point copies original whole end and then deactivates. Early scientific failure retains a partial timeline.",
        "overflow": "At capacity, set overflow=1, preserve all recorded words and saturate the count. Continue original science without retries or a new branch in its decisions.",
        "timer_contract": "Little-endian raw 48-bit timestamps. Points0/101 must bitwise equal original time_words start/end. Host unwraps relative to each original start, checks positive ordered intervals and exact sum=local whole. All duration arithmetic and chronology checks are host-only.",
        "sequence_contract": "Raw points have no device labels. The exact source-derived expected sequence and independently validated46-update science assign labels. Counts alone do not prove labels; source pins, full science/traces and nested p-gather containment are required together.",
        "nested_p_contract": "For each existing gather index, corresponding p_update point <= gather_start < gather_end <= next point. P-update minus its same-capture p-gather includes preparation, audits, SpMV, local updates, two scalar collectives and waiting; it is not pure computation.",
        "interpretation": "Consecutive points partition each instrumented PE's whole interval into101 nonoverlapping macro-stages. Categories contain arithmetic, checks, audits and collective waiting. No cross-PE maxima sum, causal critical-path claim, pure-network attribution or constant overhead subtraction is permitted.",
        "overhead": "100 new timestamp calls, not100 timestamp pairs. Each point's three stores/count update follow that point, so internal bookkeeping belongs to the following macro-interval. Reset precedes original start; final point storage follows original end. Code generation and scheduling effects require measurement.",
        "interpretation_gates": {"max_abs_off_vs_original_fraction": 0.01, "max_abs_on_vs_off_fraction": 0.05,
                                 "max_abs_r3_vs_r1_slowdown_shift_percentage_points": 2.0,
                                 "exact_normalized_repeats_required": True},
        "scope": "Matched R1/R3 qualified control source; same inputs, FP32 order, traces, tolerances, collectives and exports. No added fabric operation, barrier, solver entrypoint or scientific computation.",
    }


def generate(output_root, source_root=SOURCE):
    source_root = Path(source_root).resolve(strict=True)
    originals = {name: (source_root / name).read_bytes() for name in PINS}
    for name, digest in PINS.items():
        if sha(originals[name]) != digest:
            raise ValueError("Frozen source hash differs: " + name)
    generated, operations = {}, {}
    for input_name, output_name, transform in (
        ("pe_multirow_control.csl", "pe_timeline.csl", instrument_pe),
        ("layout_multirow_control.csl", "layout_timeline.csl", instrument_layout),
    ):
        original = originals[input_name].decode("utf-8").replace("\r\n", "\n")
        generated[output_name], operations[output_name] = transform(original)
    manifest = {
        "schema": "waferqeq-multirow-raw-timeline-source-v1",
        "generator_sha256": sha(Path(__file__).read_bytes()),
        "input_sources": {name: {"bytes": len(value), "sha256": sha(value)} for name, value in originals.items()},
        "generated_sources": {name: {"bytes": len(value.encode("utf-8")), "sha256": sha(value.encode("utf-8"))} for name, value in generated.items()},
        "source_normalization": "CRLF to LF only before exact anchored edits",
        "reversibility": "Reverse ordered substitutions reproduce normalized frozen sources byte-for-byte",
        "operations": operations,
    }
    output_root = Path(output_root).absolute()
    output_root.mkdir(parents=False, exist_ok=False)
    for name, value in generated.items():
        with (output_root / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(value)
    for name, value in (("timeline_schema.json", timeline_schema()), ("SOURCE_SHA256.json", manifest)):
        with (output_root / name).open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, sort_keys=True, indent=2)
            stream.write("\n")
    return {"output_root": str(output_root), "files": [*generated, "timeline_schema.json", "SOURCE_SHA256.json"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, default=SOURCE)
    args = parser.parse_args()
    print(json.dumps(generate(args.output_root, args.source_root), indent=2))


if __name__ == "__main__":
    main()
