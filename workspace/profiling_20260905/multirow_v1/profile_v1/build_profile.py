"""Generate an exclusive, low-memory cumulative profile of qualified multirow CSL.

No compilation, network access, SDK import, scientific run or source overwrite.
The 15 timed categories preserve the original M3 profiling boundaries exactly.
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
CATEGORIES = {
    0: "local_control_and_audit", 1: "initial_setup_and_input_validation",
    2: "gather_p_buffer_and_audit_preparation", 3: "gather_p_launch_to_completion",
    4: "gather_x_buffer_preparation", 5: "gather_x_launch_to_callback",
    6: "fused_two_rhs_spmv", 7: "scalar_allreduce_launch_to_callback",
    8: "initial_residual_preconditioner_and_scalar_preparation",
    9: "alpha_x_r_update_and_residual_scalar_preparation",
    10: "jacobi_and_rho_scalar_preparation", 11: "beta_direction_update_and_flag_preparation",
    12: "fresh_residual_and_refresh_scalar_preparation",
    13: "final_residual_and_sum_scalar_preparation", 14: "charge_reconstruction_and_validation",
    15: "done",
}
PHASES = {0: "idle", 1: "sync", 2: "validate", 3: "initial_x", 4: "initial_scalars",
          5: "p_vector", 6: "php_scalars", 7: "residual_scalars", 8: "refresh_x",
          9: "refresh_scalars", 10: "rho_scalars", 11: "direction_flags", 12: "final_x",
          13: "final_scalars", 14: "charge_scalars", 15: "done"}
PROFILE_LIMIT = (1 << 31) - 1
MAX_MARKERS = 4096
EXPORTS = {
    "profile_cycles": ("u32", 16), "profile_counts": ("u32", 16),
    "profile_scalar_phase_cycles": ("u32", 16), "profile_scalar_phase_counts": ("u32", 16),
    "profile_meta": ("u32", 8), "profile_bounds": ("u16", 6),
}
META_FIELDS = ["schema_version", "enabled", "marker_count", "error_bits", "lifecycle",
               "total_cycles", "sequence_hash_a16", "sequence_hash_b16"]
ERROR_BITS = {1: "invalid_category_or_phase", 2: "unexpected_high16_advance",
              4: "interval_at_least_2pow31", 8: "whole_total_exceeds_2pow31_minus1",
              16: "marker_count_limit"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def expected_sequence():
    """Declared common-setting successful path; both geometries have this census."""
    events = [(1, 0), (7, 2), (0, 2), (4, 2), (5, 3), (0, 3),
              (6, 3), (8, 3), (7, 4), (0, 4)]
    previous_phase = 4
    for iteration in range(1, 47):
        events += [(2, previous_phase), (3, 5), (0, 5), (6, 5), (0, 5),
                   (7, 6), (0, 6), (9, 6), (7, 7), (0, 7)]
        previous_phase = 7
        if iteration in (8, 16, 24, 32, 40, 45, 46):
            events += [(4, 7), (5, 8), (0, 8), (6, 8), (12, 8), (7, 9), (0, 9)]
            previous_phase = 9
        if iteration < 46:
            events += [(10, previous_phase), (7, 10), (0, 10), (11, 10), (7, 11), (0, 11)]
            previous_phase = 11
    events += [(4, previous_phase), (5, 12), (0, 12), (6, 12), (13, 12),
               (7, 13), (0, 13), (14, 13), (7, 14), (0, 14), (14, 14), (15, 14)]
    if len(events) != 801:
        raise AssertionError("Declared 46-update marker census changed")
    return events


def sequence_hashes(events):
    a = b = 0
    for category, phase in events:
        value = 16 * category + phase + 1
        a, b = (251 * a + value) & 65535, (257 * b + value) & 65535
    return [a, b]


PROFILE_CODE = """
// Cumulative profile ABI v1: no fabric communication and no scientific decisions.
// Each timestamp closes the previous exclusive category and starts the next.
// 300 exported bytes per PE; no event buffer or profile-triggered collective.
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
const PROFILE_LIMIT: u32 = 0x7fffffff;
const PROFILE_MAX_MARKERS: u32 = 4096;
var profile_cycles = @zeros([16]u32);
var profile_counts = @zeros([16]u32);
var profile_scalar_phase_cycles = @zeros([16]u32);
var profile_scalar_phase_counts = @zeros([16]u32);
// version,enabled,markers,errors,lifecycle,total,sequence hash A,sequence hash B
var profile_meta = @zeros([8]u32);
var profile_bounds = @zeros([6]u16);
var profile_tsc = @zeros([timestamp.tsc_size_words]u16);
var profile_active: bool = false;
var profile_category: i16 = PROFILE_SETUP;
var profile_phase: i16 = PHASE_IDLE;
var profile_last_low: u32 = 0;
var profile_last_high: u32 = 0;
var profile_cycles_ptr: [*]u32 = &profile_cycles;
var profile_counts_ptr: [*]u32 = &profile_counts;
var profile_scalar_phase_cycles_ptr: [*]u32 = &profile_scalar_phase_cycles;
var profile_scalar_phase_counts_ptr: [*]u32 = &profile_scalar_phase_counts;
var profile_meta_ptr: [*]u32 = &profile_meta;
var profile_bounds_ptr: [*]u16 = &profile_bounds;

fn profile_low32(words: [*]u16) u32 {
  return @as(u32, words[0]) | (@as(u32, words[1]) << 16);
}

fn profile_note_marker(category: i16) void {
  const value: u32 = @as(u32, 16 * category + phase + 1);
  profile_meta[2] += 1;
  // Every intermediate is below 2^25; no integer-overflow semantics are used.
  profile_meta[6] = (251 * profile_meta[6] + value) & @as(u32, 65535);
  profile_meta[7] = (257 * profile_meta[7] + value) & @as(u32, 65535);
}

fn reset_profile() void {
  profile_active = false;
  profile_category = PROFILE_SETUP;
  profile_phase = PHASE_IDLE;
  profile_last_low = 0;
  profile_last_high = 0;
  for (@range(i16, 16)) |i| {
    profile_cycles[i] = 0;
    profile_counts[i] = 0;
    profile_scalar_phase_cycles[i] = 0;
    profile_scalar_phase_counts[i] = 0;
  }
  for (@range(i16, 8)) |i| { profile_meta[i] = 0; }
  for (@range(i16, 6)) |i| { profile_bounds[i] = 0; }
  profile_meta[0] = 1;
  profile_meta[1] = @as(u32, ENABLE_PROFILE);
}

fn profile_begin(words: [*]u16, diagnostic: bool) void {
  if ((ENABLE_PROFILE == 1) and (!diagnostic)) {
    profile_bounds[0] = words[0];
    profile_bounds[1] = words[1];
    profile_bounds[2] = words[2];
    profile_last_low = profile_low32(words);
    profile_last_high = @as(u32, words[2]);
    profile_category = PROFILE_SETUP;
    profile_phase = phase;
    profile_active = true;
    profile_meta[4] = 1;
    profile_note_marker(PROFILE_SETUP);
  }
}

fn profile_record(category: i16, words: [*]u16) void {
  if ((ENABLE_PROFILE == 1) and profile_active) {
    if ((category < 0) or (category > PROFILE_DONE) or
        (phase < PHASE_IDLE) or (phase > PHASE_DONE)) {
      profile_meta[3] = profile_meta[3] | @as(u32, 1);
      return;
    }
    if (profile_meta[2] >= PROFILE_MAX_MARKERS) {
      profile_meta[3] = profile_meta[3] | @as(u32, 16);
      return;
    }
    const now_low: u32 = profile_low32(words);
    const now_high: u32 = @as(u32, words[2]);
    var delta: u32 = 0;
    var carry: u32 = 0;
    if (now_low < profile_last_low) {
      // now_low < previous makes both additions representable in u32.
      delta = (@as(u32, 0xffffffff) - profile_last_low) + now_low + @as(u32, 1);
      carry = 1;
    } else {
      delta = now_low - profile_last_low;
    }
    if (now_high != ((profile_last_high + carry) & @as(u32, 65535))) {
      profile_meta[3] = profile_meta[3] | @as(u32, 2);
      return;
    }
    if (delta > PROFILE_LIMIT) {
      profile_meta[3] = profile_meta[3] | @as(u32, 4);
      return;
    }
    if (delta > PROFILE_LIMIT - profile_meta[5]) {
      profile_meta[3] = profile_meta[3] | @as(u32, 8);
      return;
    }
    // Each category/scalar subtotal is <= the already bounded whole total.
    profile_meta[5] += delta;
    profile_cycles[profile_category] += delta;
    profile_counts[profile_category] += 1;
    if (profile_category == PROFILE_SCALAR_COMM) {
      profile_scalar_phase_cycles[profile_phase] += delta;
      profile_scalar_phase_counts[profile_phase] += 1;
    }
    profile_last_low = now_low;
    profile_last_high = now_high;
    profile_category = category;
    profile_phase = phase;
    profile_note_marker(category);
  }
}

fn profile_mark(category: i16) void {
  if ((ENABLE_PROFILE == 1) and profile_active) {
    timestamp.get_timestamp(&profile_tsc);
    profile_record(category, &profile_tsc);
  }
}

fn profile_end(words: [*]u16) void {
  if ((ENABLE_PROFILE == 1) and profile_active) {
    profile_record(PROFILE_DONE, words);
    profile_bounds[3] = words[0];
    profile_bounds[4] = words[1];
    profile_bounds[5] = words[2];
    profile_meta[4] = 2;
    profile_active = false;
  }
}
"""


class Rewriter:
    def __init__(self, original):
        self.original = original
        self.text = original
        self.operations = []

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
            raise ValueError("Instrumentation cannot reconstruct the original source")
        return self.text, self.operations


def instrument_pe(original):
    rw = Rewriter(original)
    rw.replace("param MAX_GATHER_RECORDS: i16;", "param MAX_GATHER_RECORDS: i16;\nparam ENABLE_PROFILE: i16;", "profile compile parameter")
    rw.replace("fn abs_f32(value: f32) f32 {", PROFILE_CODE + "\nfn abs_f32(value: f32) f32 {", "profile declarations and local helpers")
    rw.replace("  timestamp.get_timestamp(&tsc_start);", "  reset_profile();\n  timestamp.get_timestamp(&tsc_start);\n  profile_begin(&tsc_start, diagnostic);", "reuse original whole start")
    rw.replace("  timestamp.get_timestamp(&tsc_end);", "  timestamp.get_timestamp(&tsc_end);\n  profile_end(&tsc_end);", "reuse original whole end")
    rw.replace("fn gather_p() void {", "fn gather_p() void {\n  profile_mark(PROFILE_P_PREP);", "p preparation entry")
    rw.replace("  timestamp.get_timestamp(&gather_tsc_start);", "  timestamp.get_timestamp(&gather_tsc_start);\n  profile_record(PROFILE_P_COMM, &gather_tsc_start);", "reuse original p launch timestamp")
    rw.replace("  timestamp.get_timestamp(&gather_tsc_end);", "  timestamp.get_timestamp(&gather_tsc_end);\n  profile_record(PROFILE_LOCAL, &gather_tsc_end);", "reuse original p completion timestamp")
    rw.replace("fn gather_x(next_phase: i16) void {", "fn gather_x(next_phase: i16) void {\n  profile_mark(PROFILE_X_PREP);", "x preparation entry")
    rw.replace("  phase = next_phase;\n  reduce_mod.allreduce", "  phase = next_phase;\n  profile_mark(PROFILE_X_COMM);\n  reduce_mod.allreduce", "x launch boundary")
    rw.replace("fn fused_spmv(vector: [*]f32) void {", "fn fused_spmv(vector: [*]f32) void {\n  profile_mark(PROFILE_SPMV);", "SpMV entry")
    for function, category in (("prepare_initial_scalars", "PROFILE_INITIAL_LOCAL"),
        ("prepare_php_scalars", "PROFILE_LOCAL"), ("prepare_refresh_scalars", "PROFILE_REFRESH_LOCAL"),
        ("prepare_final_scalars", "PROFILE_FINAL_LOCAL")):
        old = f"fn {function}() void {{\n  fused_spmv(&global_vector);"
        rw.replace(old, old + f"\n  profile_mark({category});", function + " after SpMV")
    for signature, category in (("start_rho_reduction(restart: bool)", "PROFILE_JACOBI_LOCAL"),
        ("process_php_scalars()", "PROFILE_UPDATE_LOCAL"), ("process_rho_scalars()", "PROFILE_DIRECTION_LOCAL"),
        ("process_final_scalars()", "PROFILE_CHARGE_LOCAL"), ("process_charge_scalars()", "PROFILE_CHARGE_LOCAL")):
        old = f"fn {signature} void {{"
        rw.replace(old, old + f"\n  profile_mark({category});", signature + " entry")
    # The original multirow source has nine full-solve sites and one probe site.
    # Anchor by its distinct preceding phase assignment, preserving the probe.
    scalar_sites = [("PHASE_INITIAL_SCALARS", 8), ("PHASE_PHP_SCALARS", 4),
        ("PHASE_RESIDUAL_SCALARS", 4), ("PHASE_REFRESH_SCALARS", 4), ("PHASE_RHO_SCALARS", 4),
        ("PHASE_DIRECTION_FLAGS", 2), ("PHASE_FINAL_SCALARS", 7), ("PHASE_CHARGE_SCALARS", 2),
        ("PHASE_VALIDATE", 2)]
    scalar_pattern = r"reduce_mod\.allreduce\((?:2|4|7|8), &collective, reduce_mod\.TYPE_BINARY_OP\.ADD\);"
    if len(re.findall(scalar_pattern, original)) != 10:
        raise ValueError("Expected nine full scalar sites plus one excluded probe site")
    for phase_name, lanes in scalar_sites:
        call = f"reduce_mod.allreduce({lanes}, &collective, reduce_mod.TYPE_BINARY_OP.ADD);"
        old = f"  phase = {phase_name};\n  {call}"
        rw.replace(old, f"  phase = {phase_name};\n  profile_mark(PROFILE_SCALAR_COMM);\n  {call}", "scalar launch " + phase_name)
    rw.replace("fn advance_collective() void {", "fn advance_collective() void {\n  // p completion reuses its existing timestamp; sync/probe are inactive.\n  if ((phase != PHASE_SYNC) and (phase != PHASE_P_VECTOR)) {\n    profile_mark(PROFILE_LOCAL);\n  }", "async completion boundary")
    exports = "".join(f'  @export_symbol({name}_ptr, "{name}");\n' for name in EXPORTS)
    rw.replace('  @export_symbol(diag_ptr, "diag");', exports + '  @export_symbol(diag_ptr, "diag");', "profile exports")
    output, ledger = rw.finish()
    # No scientific/fabric call is added or removed by this source transformer.
    calls = r"reduce_mod\.allreduce\([^\n]+\);"
    if re.findall(calls, original) != re.findall(calls, output):
        raise ValueError("Collective sequence changed")
    probe = "  phase = PHASE_PROBE_DOT;\n  reduce_mod.allreduce(2, &collective, reduce_mod.TYPE_BINARY_OP.ADD);"
    if output.count(probe) != 1:
        raise ValueError("Excluded probe scalar call changed")
    return output, ledger


def instrument_layout(original):
    rw = Rewriter(original)
    rw.replace("param MAX_GATHER_RECORDS: i16;", "param MAX_GATHER_RECORDS: i16;\nparam ENABLE_PROFILE: i16 = 0;", "profile compile parameter")
    rw.replace("layout {", "layout {\n  @comptime_assert((ENABLE_PROFILE == 0) or (ENABLE_PROFILE == 1));", "profile parameter bounds")
    rw.replace('"pe_multirow_control.csl"', '"pe_multirow_profile.csl"', "new PE filename")
    rw.replace("        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,", "        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,\n        .ENABLE_PROFILE = ENABLE_PROFILE,", "forward compile parameter")
    exports = "".join(f'  @export_name("{name}", [*]{dtype}, true);\n' for name, (dtype, _) in EXPORTS.items())
    rw.replace('  @export_name("diag", [*]f32, true);', exports + '  @export_name("diag", [*]f32, true);', "profile ABI exports")
    return rw.finish()


def profile_schema():
    events = expected_sequence()
    counts, scalar = Counter(category for category, _ in events[:-1]), Counter(phase for category, phase in events[:-1] if category == 7)
    return {
        "schema": "waferqeq-multirow-cumulative-profile-v1", "version": 1,
        "categories": {str(key): value for key, value in CATEGORIES.items()},
        "solver_phases": {str(key): value for key, value in PHASES.items()},
        "arrays": {name: {"dtype": "uint32" if dtype == "u32" else "uint16", "per_pe_shape": [length]}
                   for name, (dtype, length) in EXPORTS.items()},
        "exported_bytes_per_pe": 300, "large_event_buffer": False,
        "profile_meta_fields": META_FIELDS,
        "profile_bounds_fields": ["start_low16", "start_mid16", "start_high16", "end_low16", "end_mid16", "end_high16"],
        "error_bits": {str(key): value for key, value in ERROR_BITS.items()},
        "lifecycle": {"0": "reset_or_off", "1": "active", "2": "finalized"},
        "maximum_total_cycles": PROFILE_LIMIT, "maximum_markers": MAX_MARKERS,
        "timer_contract": "Explicit low32 wrap subtraction; high16 must advance by exactly low32 carry modulo65536. Every interval and cumulative total must be <2^31. Host independently decodes full48 whole bounds and requires exact additive equality.",
        "interval_convention": "A marker closes the previous exclusive category and starts the new category. Counts describe closed intervals; done15 has zero count and cycles. Scalar phase is captured at launch.",
        "sequence_fingerprint": {"seeds": [0, 0], "multipliers": [251, 257], "mask": 65535,
            "value": "16*category + solver_phase + 1", "update": "hash=(multiplier*hash+value)&65535",
            "scope": "noncryptographic sequence sanity checks alongside exact counts and frozen source hashes"},
        "expected_successful_path": {"stats": [46, 45, 46, 0, 0, 0, 6, 7],
            "marker_count": len(events), "interval_count": len(events) - 1,
            "category_counts": [counts[i] for i in range(16)],
            "scalar_phase_counts": [scalar[i] for i in range(16)],
            "sequence_hashes": sequence_hashes(events), "marker_sequence": [list(event) for event in events],
            "gather_p_calls": 46, "gather_x_calls": 9, "fused_spmv_calls": 55, "scalar_collective_calls": 193,
            "refresh_updates": [8, 16, 24, 32, 40, 45, 46]},
        "off_contract": {"meta": [1, 0, 0, 0, 0, 0, 0, 0], "all_other_profile_arrays_zero": True},
        "scope": "Only solve_control is profiled. Original timestamps and all scientific code remain intact. No additional fabric communication/barrier. One-update, sync and probe do not activate profiling.",
        "overhead": "Marker arithmetic is charged to the following interval. Last close bookkeeping follows the original end timestamp. Measure OFF versus ON and original versus OFF; no overhead subtraction or pure-network interpretation.",
        "aggregation": "Per-PE categories sum exactly to local whole duration. Add no cross-PE category maxima; report critical-completion PE breakdown and start skew separately. Collective intervals include launch, scheduling and rank waiting.",
    }


def generate(output_root, source_root=SOURCE):
    source_root = Path(source_root).resolve(strict=True)
    originals = {name: (source_root / name).read_bytes() for name in PINS}
    for name, expected in PINS.items():
        if sha(originals[name]) != expected:
            raise ValueError("Frozen source hash differs: " + name)
    generated, operations = {}, {}
    for source_name, output_name, transform in (
        ("pe_multirow_control.csl", "pe_multirow_profile.csl", instrument_pe),
        ("layout_multirow_control.csl", "layout_multirow_profile.csl", instrument_layout)):
        normalized = originals[source_name].decode("utf-8").replace("\r\n", "\n")
        generated[output_name], operations[output_name] = transform(normalized)
    manifest = {"schema": "waferqeq-multirow-cumulative-profile-source-v1",
        "generator_sha256": sha(Path(__file__).read_bytes()),
        "input_sources": {name: {"bytes": len(data), "sha256": sha(data)} for name, data in originals.items()},
        "generated_sources": {name: {"bytes": len(value.encode("utf-8")), "sha256": sha(value.encode("utf-8"))}
                              for name, value in generated.items()},
        "source_normalization": "CRLF to LF only, before exact anchored edits",
        "reversibility": "Reverse ordered exact substitutions reproduce normalized frozen source byte-for-byte",
        "operations": operations}
    output_root = Path(output_root).absolute()
    output_root.mkdir(parents=False, exist_ok=False)
    for name, value in generated.items():
        with (output_root / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(value)
    for name, value in (("profile_schema.json", profile_schema()), ("SOURCE_SHA256.json", manifest)):
        with (output_root / name).open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, sort_keys=True, indent=2)
            stream.write("\n")
    return {"output_root": str(output_root), "files": [*generated, "profile_schema.json", "SOURCE_SHA256.json"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--source-root", type=Path, default=SOURCE)
    args = parser.parse_args()
    print(json.dumps(generate(args.output_root, args.source_root), indent=2))


if __name__ == "__main__":
    main()
