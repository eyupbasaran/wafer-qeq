"""Generate an additive M3 profiling variant without changing frozen sources.

All output paths are fresh and exclusive. This script performs no compilation,
simulator invocation, network access, scientific run, or evidence cleanup.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "wafer-qeq" / "experiments" / "006_cho105_sparse_wse"
CAPACITY = 1024
CATEGORIES = {
    0: "local_control_and_audit",
    1: "initial_setup_and_input_validation",
    2: "gather_p_buffer_and_audit_preparation",
    3: "gather_p_launch_to_completion",
    4: "gather_x_buffer_preparation",
    5: "gather_x_launch_to_callback",
    6: "fused_two_rhs_spmv",
    7: "scalar_allreduce_launch_to_callback",
    8: "initial_residual_preconditioner_and_scalar_preparation",
    9: "alpha_x_r_update_and_residual_scalar_preparation",
    10: "jacobi_and_rho_scalar_preparation",
    11: "beta_direction_update_and_flag_preparation",
    12: "fresh_residual_and_refresh_scalar_preparation",
    13: "final_residual_and_sum_scalar_preparation",
    14: "charge_reconstruction_and_validation",
    15: "done",
}
PHASES = {
    0: "idle", 1: "sync", 2: "validate", 3: "initial_x",
    4: "initial_scalars", 5: "p_vector", 6: "php_scalars",
    7: "residual_scalars", 8: "refresh_x", 9: "refresh_scalars",
    10: "rho_scalars", 11: "direction_flags", 12: "final_x",
    13: "final_scalars", 14: "charge_scalars", 15: "done",
}


def replace_once(text: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ValueError(f"Expected one source anchor, found {count}: {old!r}")
    return text.replace(old, new, 1)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


PROFILE_CODE = """
// Additive profiling ABI. No profile operation performs fabric communication.
// A record starts a category; the next record closes it on this PE.
// The first and final records reuse the existing whole-solve timestamps.
// Capacity exhaustion invalidates the profile, never the scientific state.
const PROFILE_LOCAL: i16 = 0;
const PROFILE_SETUP: i16 = 1;
const PROFILE_P_PREP: i16 = 2;
const PROFILE_P_COMM: i16 = 3;
const PROFILE_X_PREP: i16 = 4;
const PROFILE_X_COMM: i16 = 5;
const PROFILE_SPMV: i16 = 6;
const PROFILE_SCALAR_COMM: i16 = 7;
const PROFILE_INITIAL_LOCAL: i16 = 8;
const PROFILE_UPDATE_LOCAL: i16 = 9;
const PROFILE_JACOBI_LOCAL: i16 = 10;
const PROFILE_DIRECTION_LOCAL: i16 = 11;
const PROFILE_REFRESH_LOCAL: i16 = 12;
const PROFILE_FINAL_LOCAL: i16 = 13;
const PROFILE_CHARGE_LOCAL: i16 = 14;
const PROFILE_DONE: i16 = 15;
var profile_events = @zeros([5 * MAX_PROFILE_EVENTS]u16);
var profile_meta = @zeros([4]u32);
var profile_count: i16 = 0;
var profile_tsc = @zeros([timestamp.tsc_size_words]u16);
var profile_events_ptr: [*]u16 = &profile_events;
var profile_meta_ptr: [*]u32 = &profile_meta;

fn profile_record(category: i16, words: [*]u16) void {
  if (ENABLE_PROFILE == 1) {
    if (profile_count >= MAX_PROFILE_EVENTS) {
      profile_meta[3] = 1;
      return;
    }
    const base: i16 = 5 * profile_count;
    profile_events[base] = @as(u16, category);
    profile_events[base + 1] = @as(u16, phase);
    profile_events[base + 2] = words[0];
    profile_events[base + 3] = words[1];
    profile_events[base + 4] = words[2];
    profile_count += 1;
    profile_meta[2] = @as(u32, profile_count);
  }
}

fn profile_mark(category: i16) void {
  if (ENABLE_PROFILE == 1) {
    timestamp.get_timestamp(&profile_tsc);
    profile_record(category, &profile_tsc);
  }
}

fn reset_profile() void {
  profile_count = 0;
  profile_meta[0] = 1;
  profile_meta[1] = @as(u32, ENABLE_PROFILE);
  profile_meta[2] = 0;
  profile_meta[3] = 0;
  // This initialization precedes the frozen whole-solve start timestamp.
  for (@range(i16, 5 * MAX_PROFILE_EVENTS)) |i| {
    profile_events[i] = 0;
  }
}
"""


def instrument_pe(text: str) -> str:
    text = replace_once(
        text, "param MAX_GATHER_RECORDS: i16;",
        "param MAX_GATHER_RECORDS: i16;\nparam ENABLE_PROFILE: i16;\n"
        "param MAX_PROFILE_EVENTS: i16;",
    )
    text = replace_once(text, "fn abs_f32(value: f32) f32 {", PROFILE_CODE + "\nfn abs_f32(value: f32) f32 {")
    text = replace_once(
        text, "  timestamp.get_timestamp(&tsc_start);",
        "  reset_profile();\n  timestamp.get_timestamp(&tsc_start);\n"
        "  profile_record(PROFILE_SETUP, &tsc_start);",
    )
    text = replace_once(
        text, "  timestamp.get_timestamp(&tsc_end);",
        "  timestamp.get_timestamp(&tsc_end);\n"
        "  profile_record(PROFILE_DONE, &tsc_end);",
    )
    text = replace_once(
        text, "fn gather_p() void {",
        "fn gather_p() void {\n  profile_mark(PROFILE_P_PREP);",
    )
    text = replace_once(
        text, "  timestamp.get_timestamp(&gather_tsc_start);",
        "  timestamp.get_timestamp(&gather_tsc_start);\n"
        "  profile_record(PROFILE_P_COMM, &gather_tsc_start);",
    )
    text = replace_once(
        text, "  timestamp.get_timestamp(&gather_tsc_end);",
        "  timestamp.get_timestamp(&gather_tsc_end);\n"
        "  profile_record(PROFILE_LOCAL, &gather_tsc_end);",
    )
    text = replace_once(
        text, "fn gather_x(next_phase: i16) void {",
        "fn gather_x(next_phase: i16) void {\n  profile_mark(PROFILE_X_PREP);",
    )
    text = replace_once(
        text, "  phase = next_phase;\n  reduce_mod.allreduce",
        "  phase = next_phase;\n  profile_mark(PROFILE_X_COMM);\n  reduce_mod.allreduce",
    )
    text = replace_once(
        text, "fn fused_spmv(vector: [*]f32) void {",
        "fn fused_spmv(vector: [*]f32) void {\n  profile_mark(PROFILE_SPMV);",
    )
    for name, category in (
        ("prepare_initial_scalars", "PROFILE_INITIAL_LOCAL"),
        ("prepare_php_scalars", "PROFILE_LOCAL"),
        ("prepare_refresh_scalars", "PROFILE_REFRESH_LOCAL"),
        ("prepare_final_scalars", "PROFILE_FINAL_LOCAL"),
    ):
        anchor = f"fn {name}() void {{\n  fused_spmv(&global_vector);"
        text = replace_once(text, anchor, anchor + f"\n  profile_mark({category});")
    for signature, category in (
        ("start_rho_reduction(restart: bool)", "PROFILE_JACOBI_LOCAL"),
        ("process_php_scalars()", "PROFILE_UPDATE_LOCAL"),
        ("process_rho_scalars()", "PROFILE_DIRECTION_LOCAL"),
        ("process_final_scalars()", "PROFILE_CHARGE_LOCAL"),
        ("process_charge_scalars()", "PROFILE_CHARGE_LOCAL"),
    ):
        anchor = f"fn {signature} void {{"
        text = replace_once(text, anchor, anchor + f"\n  profile_mark({category});")
    # Exactly nine scalar call sites; vector gathers and initial sync stay distinct.
    pattern = r"(?m)^  (reduce_mod\.allreduce\((?:2|4|7|8), &collective, reduce_mod\.TYPE_BINARY_OP\.ADD\);)$"
    text, count = re.subn(pattern, "  profile_mark(PROFILE_SCALAR_COMM);\n  \\1", text)
    if count != 9:
        raise ValueError(f"Expected nine scalar collective sites, found {count}")
    text = replace_once(
        text, "fn advance_collective() void {",
        "fn advance_collective() void {\n"
        "  // p gathering closes at its existing completion timestamp.\n"
        "  // Sync is outside the whole-solve measurement.\n"
        "  if ((phase != PHASE_SYNC) and (phase != PHASE_P_VECTOR)) {\n"
        "    profile_mark(PROFILE_LOCAL);\n"
        "  }",
    )
    text = replace_once(
        text, '  @export_symbol(diag_ptr, "diag");',
        '  @export_symbol(profile_events_ptr, "profile_events");\n'
        '  @export_symbol(profile_meta_ptr, "profile_meta");\n'
        '  @export_symbol(diag_ptr, "diag");',
    )
    return text


def instrument_layout(text: str) -> str:
    text = replace_once(
        text, "param MAX_GATHER_RECORDS: i16;",
        "param MAX_GATHER_RECORDS: i16;\nparam ENABLE_PROFILE: i16 = 0;\n"
        f"param MAX_PROFILE_EVENTS: i16 = {CAPACITY};",
    )
    text = replace_once(
        text, "layout {",
        "layout {\n  @comptime_assert((ENABLE_PROFILE == 0) or (ENABLE_PROFILE == 1));\n"
        "  @comptime_assert(MAX_PROFILE_EVENTS > 1 and MAX_PROFILE_EVENTS <= 2048);",
    )
    text = replace_once(text, '"pe_m3_pcg_full_solve.csl"', '"pe_m3_pcg_full_solve_profile.csl"')
    text = replace_once(
        text, "        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,",
        "        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,\n"
        "        .ENABLE_PROFILE = ENABLE_PROFILE,\n"
        "        .MAX_PROFILE_EVENTS = MAX_PROFILE_EVENTS,",
    )
    text = replace_once(
        text, '  @export_name("diag", [*]f32, true);',
        '  @export_name("profile_events", [*]u16, true);\n'
        '  @export_name("profile_meta", [*]u32, true);\n'
        '  @export_name("diag", [*]f32, true);',
    )
    return text


def generate(output_root: Path, source_root: Path = SOURCE) -> dict[str, object]:
    source_root = source_root.resolve(strict=True)
    source_paths = {
        "pe": source_root / "pe_m3_pcg_full_solve.csl",
        "layout": source_root / "layout_m3_pcg_full_solve.csl",
    }
    originals = {key: path.read_bytes() for key, path in source_paths.items()}
    generated = {
        "pe_m3_pcg_full_solve_profile.csl": instrument_pe(originals["pe"].decode("utf-8").replace("\r\n", "\n")),
        "layout_m3_pcg_full_solve_profile.csl": instrument_layout(originals["layout"].decode("utf-8").replace("\r\n", "\n")),
    }
    schema = {
        "schema": "waferqeq-m3-phase-profile-v1",
        "version": 1,
        "capacity_default": CAPACITY,
        "record_words": 5,
        "record_fields": ["category", "solver_phase", "tsc_low16", "tsc_mid16", "tsc_high16"],
        "profile_events": {"dtype": "uint16", "per_pe_shape": [CAPACITY, 5]},
        "profile_meta": {"dtype": "uint32", "per_pe_shape": [4], "fields": ["schema_version", "enabled", "record_count", "overflow"]},
        "categories": {str(key): value for key, value in CATEGORIES.items()},
        "solver_phases": {str(key): value for key, value in PHASES.items()},
        "interval_convention": "Record k begins [timestamp[k],timestamp[k+1]) in category[k]. Final record category is done; it has no duration.",
        "expected_successful_frozen_path": {
            "stats": [43, 41, 43, 0, 0, 0, 6, 7],
            "profile_records": 753,
            "gather_p_calls": 43, "gather_x_calls": 9, "fused_spmv_calls": 52,
            "scalar_collective_calls": 181,
            "scalar_collective_phase_counts": {"2": 1, "4": 1, "6": 43, "7": 43, "9": 7, "10": 42, "11": 42, "13": 1, "14": 1},
        },
        "scope": "Frozen CHO105 frame-zero M3 solve_control. No new barriers or communication. Categories include marker bookkeeping overhead; they are instrumented local intervals, not pure kernel or network latency.",
        "aggregation": "Decode raw 48-bit timestamps. Add durations by category on each PE. Report each PE and min/median/mean/max over PEs; do not sum per-category maxima or cross-PE envelopes as an additive whole-solver breakdown.",
    }
    manifest = {
        "schema": "waferqeq-profile-source-manifest-v1",
        "generator_sha256": sha256(Path(__file__).read_bytes()),
        "input_sources": {str(source_paths[key]): {"bytes": len(data), "sha256": sha256(data)} for key, data in originals.items()},
        "generated_sources": {name: {"bytes": len(text.encode("utf-8")), "sha256": sha256(text.encode("utf-8"))} for name, text in generated.items()},
    }
    output_root = output_root.absolute()
    output_root.mkdir(parents=False, exist_ok=False)
    for name, text in generated.items():
        with (output_root / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    for name, data in (("profile_schema.json", schema), ("SOURCE_SHA256.json", manifest)):
        with (output_root / name).open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write("\n")
    return {"output_root": str(output_root), "files": [*generated, "profile_schema.json", "SOURCE_SHA256.json"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--source-root", type=Path, default=SOURCE)
    args = parser.parse_args()
    print(json.dumps(generate(args.output_root, args.source_root), indent=2))


if __name__ == "__main__":
    main()
