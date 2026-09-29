"""Exclusive raw-timestamp SpMV profiler generated from frozen control CSL.

No compiler, SDK, network or scientific execution. Original files remain intact.
V3 moves the same raw recorder to the four full-solve SpMV call sites.
The frozen fused_spmv function and raw ABI remain unchanged; source generation
never authorizes compilation or execution.
"""
from __future__ import annotations

import argparse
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
CAPACITY = 55
EXPORTS = {"spmv_trace_words": ("u16", 330), "spmv_profile_meta": ("u32", 4)}
META_FIELDS = ["schema_version", "enabled", "completed_records", "overflow"]
CALL_SITES = ("prepare_initial_scalars", "prepare_php_scalars",
              "prepare_refresh_scalars", "prepare_final_scalars")
V2_LAYOUT_SHA256 = "34b77b75db8d89542422f832878f1d62e2f21d538a42ca0dd0b4db79df87e736"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def expected_calls():
    calls = [{"kind": "initial_x", "iteration": 0}]
    for iteration in range(1, 47):
        calls.append({"kind": "direction_p", "iteration": iteration})
        if iteration in (8, 16, 24, 32, 40, 45, 46):
            calls.append({"kind": "refresh_x", "iteration": iteration})
    calls.append({"kind": "final_x", "iteration": 46})
    if len(calls) != CAPACITY:
        raise ValueError("Declared 46-update SpMV census changed")
    return calls


DECLARATIONS = """
// Raw SpMV profile v1: timestamps only; all duration arithmetic stays on host.
// 55 records * 6 u16 + 4 u32 metadata = 676 exported bytes per PE.
const SPMV_PROFILE_CAPACITY: i16 = 55;
var spmv_trace_words = @zeros([6 * SPMV_PROFILE_CAPACITY]u16);
// schema_version, enabled, completed_records, overflow
var spmv_profile_meta = @zeros([4]u32);
var spmv_profile_start = @zeros([timestamp.tsc_size_words]u16);
var spmv_profile_end = @zeros([timestamp.tsc_size_words]u16);
var spmv_profile_active: bool = false;
var spmv_trace_words_ptr: [*]u16 = &spmv_trace_words;
var spmv_profile_meta_ptr: [*]u32 = &spmv_profile_meta;

fn reset_spmv_profile() void {
  spmv_profile_active = false;
  for (@range(i16, 6 * SPMV_PROFILE_CAPACITY)) |i| {
    spmv_trace_words[i] = 0;
  }
  spmv_profile_meta[0] = 1;
  spmv_profile_meta[1] = @as(u32, ENABLE_PROFILE);
  spmv_profile_meta[2] = 0;
  spmv_profile_meta[3] = 0;
}
"""

ENTRY = """  if ((ENABLE_PROFILE == 1) and spmv_profile_active) {
    timestamp.get_timestamp(&spmv_profile_start);
  }
"""

EXIT = """  if ((ENABLE_PROFILE == 1) and spmv_profile_active) {
    timestamp.get_timestamp(&spmv_profile_end);
    if (spmv_profile_meta[2] >= @as(u32, SPMV_PROFILE_CAPACITY)) {
      // Preserve all existing records and continue the scientific computation.
      spmv_profile_meta[3] = 1;
    } else {
      const base: i16 = 6 * @as(i16, spmv_profile_meta[2]);
      spmv_trace_words[base] = spmv_profile_start[0];
      spmv_trace_words[base + 1] = spmv_profile_start[1];
      spmv_trace_words[base + 2] = spmv_profile_start[2];
      spmv_trace_words[base + 3] = spmv_profile_end[0];
      spmv_trace_words[base + 4] = spmv_profile_end[1];
      spmv_trace_words[base + 5] = spmv_profile_end[2];
      spmv_profile_meta[2] += 1;
    }
  }
"""


HELPERS = ("\nfn spmv_profile_begin() void {\n" + ENTRY + "}\n\n"
           + "fn spmv_profile_finish() void {\n" + EXIT + "}\n")


def function_text(source, name):
    """Extract one balanced CSL function without relying on its next neighbor."""
    signature = "fn " + name + "("
    if source.count(signature) != 1:
        raise ValueError("Expected exactly one function: " + name)
    start = source.index(signature)
    opening = source.index("{", start)
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise ValueError("Unbalanced function: " + name)


class Rewriter:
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
    rw.replace("fn abs_f32(value: f32) f32 {", DECLARATIONS + HELPERS + "\nfn abs_f32(value: f32) f32 {", "unchanged recorder moved into call-site helpers")
    rw.replace("  timestamp.get_timestamp(&tsc_start);",
               "  reset_spmv_profile();\n  timestamp.get_timestamp(&tsc_start);\n  spmv_profile_active = (ENABLE_PROFILE == 1) and (!diagnostic);",
               "reset before original whole start and activate only full solve")
    rw.replace("  timestamp.get_timestamp(&tsc_end);",
               "  timestamp.get_timestamp(&tsc_end);\n  spmv_profile_active = false;",
               "deactivate after original whole end")
    for name in CALL_SITES:
        old = "fn " + name + "() void {\n  fused_spmv(&global_vector);"
        new = ("fn " + name + "() void {\n  spmv_profile_begin();\n"
               "  fused_spmv(&global_vector);\n  spmv_profile_finish();")
        rw.replace(old, new, "raw timestamp pair around " + name + " call")
    exports = "".join(f'  @export_symbol({name}_ptr, "{name}");\n' for name in EXPORTS)
    rw.replace('  @export_symbol(diag_ptr, "diag");', exports + '  @export_symbol(diag_ptr, "diag");', "profiler exports")
    generated, operations = rw.finish()
    if function_text(generated, "fused_spmv") != function_text(original, "fused_spmv"):
        raise ValueError("Frozen fused_spmv function changed")
    for name in ("probe_spmv", "prepare_probe_dot", "finish_probe"):
        if function_text(generated, name) != function_text(original, name):
            raise ValueError("Probe function changed: " + name)
    if generated.count("  spmv_profile_begin();") != 4 or generated.count("  spmv_profile_finish();") != 4:
        raise ValueError("Expected exactly four call-site marker pairs")
    for pattern, label in ((r"reduce_mod\.allreduce\([^\n]+\);", "collectives"),
                           (r"fused_spmv\(&global_vector\)", "SpMV call sites"),
                           (r"@export_symbol\([^\n]+\);", "existing exports")):
        before, after = re.findall(pattern, original), re.findall(pattern, generated)
        if label == "existing exports":
            after = [call for call in after if not any('"' + name + '"' in call for name in EXPORTS)]
        if before != after:
            raise ValueError("Original " + label + " changed")
    if original.count("fused_spmv(&global_vector)") != 5:
        raise ValueError("Expected four full-solve and one inactive probe SpMV call sites")
    return generated, operations


def instrument_layout(original):
    rw = Rewriter(original)
    rw.replace("param MAX_GATHER_RECORDS: i16;", "param MAX_GATHER_RECORDS: i16;\nparam ENABLE_PROFILE: i16 = 0;", "profile compile parameter")
    rw.replace("layout {", "layout {\n  @comptime_assert((ENABLE_PROFILE == 0) or (ENABLE_PROFILE == 1));", "profile parameter bounds")
    rw.replace('"pe_multirow_control.csl"', '"pe_spmv_profile.csl"', "separate PE filename")
    rw.replace("        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,", "        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,\n        .ENABLE_PROFILE = ENABLE_PROFILE,", "forward profile parameter")
    exports = "".join(f'  @export_name("{name}", [*]{dtype}, true);\n' for name, (dtype, _) in EXPORTS.items())
    rw.replace('  @export_name("diag", [*]f32, true);', exports + '  @export_name("diag", [*]f32, true);', "profiler ABI exports")
    return rw.finish()


def profile_schema():
    return {
        "schema": "waferqeq-multirow-spmv-profile-v3", "version": 3,
        "host_validation_schema": "qeq-multirow-spmv-raw-profile-validation-v2",
        "raw_abi_version": 1,
        "capacity": CAPACITY, "exported_bytes_per_pe": 676,
        "arrays": {
            "spmv_trace_words": {"dtype": "uint16", "per_pe_shape": [55, 6], "transfer_words_per_pe": 330},
            "spmv_profile_meta": {"dtype": "uint32", "per_pe_shape": [4], "transfer_words_per_pe": 4}},
        "record_fields": ["start_low16", "start_mid16", "start_high16", "end_low16", "end_mid16", "end_high16"],
        "meta_fields": META_FIELDS,
        "enabled_success_meta": [1, 1, 55, 0], "disabled_meta": [1, 0, 0, 0],
        "disabled_trace_zero": True,
        "expected_successful_path": {"stats": [46, 45, 46, 0, 0, 0, 6, 7],
            "spmv_calls": expected_calls(), "spmv_call_count": 55, "direction_calls": 46,
            "initial_calls": 1, "refresh_calls": 7, "final_calls": 1},
        "supported_geometries": [
            {"nrows": 105, "rows_per_pe": 1, "width": 15, "height": 7, "physical_pes": 105},
            {"nrows": 105, "rows_per_pe": 3, "width": 7, "height": 5, "physical_pes": 35}],
        "source_geometries_retained": "Matched R1/R3 full-solve profiling; each geometry uses its own qualified scientific anchor and OFF/ON controls. Source generation does not authorize execution.",
        "instrumentation_change": "Only marker location changes from v2: the same scratch timestamp API and bounded six-word copy recorder are moved out of fused_spmv into helpers around its four full-solve call sites.",
        "full_solve_call_sites": list(CALL_SITES),
        "fused_spmv_preserved": "Complete function is byte-identical to normalized frozen source.",
        "probe_preserved": "Complete probe_spmv, prepare_probe_dot and finish_probe functions are byte-identical to normalized frozen source.",
        "layout_unchanged_from_v2_sha256": V2_LAYOUT_SHA256,
        "activation": "Reset before original whole start; active only for full solve with ENABLE_PROFILE=1; inactive immediately after original whole end. Sync, probe and one-update diagnostic do not activate profiling.",
        "overflow": "After 55 completed records, set overflow=1 without writing another record or changing scientific computation. Any overflow invalidates the profile.",
        "timer_contract": "Raw little-endian48-bit timestamps; no device subtraction, summation or sequence hashing. Host independently validates count, chronology, whole-bound containment, existing p-gather ordering and additive local region sums.",
        "interval_scope": "From the begin-helper timestamp before the synchronous fused_spmv call to the finish-helper timestamp after its return. Includes local SpMV work, any call/return and timed helper boundary overhead. Six record stores and count update follow the interval end and remain inside whole-solve time.",
        "scope": "Preserved original mathematics, ordering, guards, collectives and scientific traces. No extra barrier or fabric traffic. No timing claim before compiled fit, full science parity and measured OFF/ON overhead gates pass.",
        "interpretation": "SpMV-local intervals are not an exhaustive whole-solver partition. Whole minus SpMV includes other arithmetic, validation, audit, control and collectives; it is not pure communication or waiting.",
    }


def generate(output_root, source_root=SOURCE):
    source_root = Path(source_root).resolve(strict=True)
    originals = {name: (source_root / name).read_bytes() for name in PINS}
    for name, expected in PINS.items():
        if sha(originals[name]) != expected:
            raise ValueError("Frozen source hash differs: " + name)
    generated, operations = {}, {}
    for input_name, output_name, transform in (
        ("pe_multirow_control.csl", "pe_spmv_profile.csl", instrument_pe),
        ("layout_multirow_control.csl", "layout_spmv_profile.csl", instrument_layout)):
        original = originals[input_name].decode("utf-8").replace("\r\n", "\n")
        generated[output_name], operations[output_name] = transform(original)
    if sha(generated["layout_spmv_profile.csl"].encode("utf-8")) != V2_LAYOUT_SHA256:
        raise ValueError("Generated layout differs from accepted v2")
    manifest = {"schema": "waferqeq-multirow-spmv-profile-source-v3",
        "generator_sha256": sha(Path(__file__).read_bytes()),
        "input_sources": {name: {"bytes": len(value), "sha256": sha(value)} for name, value in originals.items()},
        "generated_sources": {name: {"bytes": len(value.encode("utf-8")), "sha256": sha(value.encode("utf-8"))}
                              for name, value in generated.items()},
        "source_normalization": "CRLF to LF only before exact anchored edits",
        "fused_spmv_sha256": sha(function_text(generated["pe_spmv_profile.csl"], "fused_spmv").encode("utf-8")),
        "v2_layout_sha256": V2_LAYOUT_SHA256,
        "reversibility": "Reverse ordered substitutions reconstruct normalized frozen source byte-for-byte",
        "operations": operations}
    output_root = Path(output_root).absolute()
    output_root.mkdir(parents=False, exist_ok=False)
    for name, value in generated.items():
        with (output_root / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(value)
    for name, value in (("spmv_profile_schema.json", profile_schema()), ("SOURCE_SHA256.json", manifest)):
        with (output_root / name).open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, sort_keys=True, indent=2)
            stream.write("\n")
    return {"output_root": str(output_root), "files": [*generated, "spmv_profile_schema.json", "SOURCE_SHA256.json"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--source-root", type=Path, default=SOURCE)
    args = parser.parse_args()
    print(json.dumps(generate(args.output_root, args.source_root), indent=2))


if __name__ == "__main__":
    main()
