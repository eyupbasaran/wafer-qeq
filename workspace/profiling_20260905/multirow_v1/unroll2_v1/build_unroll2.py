"""Generate a reversible two-slot SpMV ablation from the frozen multirow CSL.

UNROLL2=0 retains the original loop; UNROLL2=1 visits two sequential slots
per loop iteration with the same FP32 accumulators and an odd-slot tail.
This is source generation only: no compiler, SDK, runtime or network access.
"""
from __future__ import annotations

import argparse
import difflib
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

OLD_LOOP = """    while (slot < local_length) : (slot += 1) {
      const column: i16 = @as(i16, columns[ell_base + slot]);
      const value: f32 = values[ell_base + slot];
      product_s += value * vector[column];
      product_t += value * vector[N + column];
    }
"""

PAIRED_LOOP = """    if (UNROLL2 == 1) {
      while (slot + 1 < local_length) : (slot += 2) {
        const column0: i16 = @as(i16, columns[ell_base + slot]);
        const value0: f32 = values[ell_base + slot];
        product_s += value0 * vector[column0];
        product_t += value0 * vector[N + column0];
        const column1: i16 = @as(i16, columns[ell_base + slot + 1]);
        const value1: f32 = values[ell_base + slot + 1];
        product_s += value1 * vector[column1];
        product_t += value1 * vector[N + column1];
      }
      if (slot < local_length) {
        const column: i16 = @as(i16, columns[ell_base + slot]);
        const value: f32 = values[ell_base + slot];
        product_s += value * vector[column];
        product_t += value * vector[N + column];
        slot += 1;
      }
    } else {
""" + OLD_LOOP + "    }\n"


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Rewriter:
    def __init__(self, original):
        self.original, self.text, self.operations = original, original, []

    def replace(self, old, new, label):
        count = self.text.count(old)
        if count != 1:
            raise ValueError(f"{label}: expected one exact anchor, found {count}")
        self.text = self.text.replace(old, new, 1)
        self.operations.append({"label": label, "old": old, "new": new})

    def finish(self):
        reverse = self.text
        for operation in reversed(self.operations):
            if reverse.count(operation["new"]) != 1:
                raise ValueError("Ambiguous reverse anchor: " + operation["label"])
            reverse = reverse.replace(operation["new"], operation["old"], 1)
        if reverse != self.original:
            raise ValueError("Reversibility check failed")
        return self.text, self.operations


def transform_pe(original):
    rw = Rewriter(original)
    rw.replace("param MAX_GATHER_RECORDS: i16;",
               "param MAX_GATHER_RECORDS: i16;\nparam UNROLL2: i16;",
               "required compile-time ablation parameter")
    rw.replace("comptime {\n", "comptime {\n  @comptime_assert((UNROLL2 == 0) or (UNROLL2 == 1));\n",
               "PE parameter bounds")
    rw.replace(OLD_LOOP, PAIRED_LOOP, "two sequential ELL slots and odd tail; original else loop")
    generated, operations = rw.finish()
    # The sole computational replacement is the exact loop inside fused_spmv.
    without_loop = generated.replace(PAIRED_LOOP, OLD_LOOP, 1)
    for operation in reversed(operations[:-1]):
        without_loop = without_loop.replace(operation["new"], operation["old"], 1)
    if without_loop != original:
        raise ValueError("Change outside declared loop/compile parameter")
    for pattern, label in (
        (r"reduce_mod\.allreduce\([^\n]+\);", "collectives"),
        (r"fused_spmv\(&global_vector\)", "SpMV call sites"),
        (r"timestamp\.get_timestamp\([^\n]+\);", "timestamp sites"),
        (r"@export_symbol\([^\n]+\);", "all exports"),
        (r"^var [^\n]+", "module state"),
    ):
        if re.findall(pattern, original, re.M) != re.findall(pattern, generated, re.M):
            raise ValueError("Original " + label + " changed")
    if original.count("fused_spmv(&global_vector)") != 5:
        raise ValueError("Frozen SpMV call census changed")
    return generated, operations


def transform_layout(original):
    rw = Rewriter(original)
    rw.replace("param MAX_GATHER_RECORDS: i16;",
               "param MAX_GATHER_RECORDS: i16;\nparam UNROLL2: i16 = 0;",
               "default baseline compile-time parameter")
    rw.replace("layout {", "layout {\n  @comptime_assert((UNROLL2 == 0) or (UNROLL2 == 1));",
               "layout parameter bounds")
    rw.replace('"pe_multirow_control.csl"', '"pe_unroll2.csl"', "separate generated PE filename")
    rw.replace("        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,",
               "        .MAX_GATHER_RECORDS = MAX_GATHER_RECORDS,\n        .UNROLL2 = UNROLL2,",
               "forward ablation parameter")
    generated, operations = rw.finish()
    if re.findall(r"@export_name\([^\n]+\);", original) != re.findall(r"@export_name\([^\n]+\);", generated):
        raise ValueError("Layout ABI changed")
    return generated, operations


def generate(output_root, source_root=SOURCE):
    source_root = Path(source_root).resolve(strict=True)
    originals = {name: (source_root / name).read_bytes() for name in PINS}
    for name, expected in PINS.items():
        if sha(originals[name]) != expected:
            raise ValueError("Frozen source hash differs: " + name)
    generated, operations, patches = {}, {}, {}
    for input_name, output_name, transform in (
        ("pe_multirow_control.csl", "pe_unroll2.csl", transform_pe),
        ("layout_multirow_control.csl", "layout_unroll2.csl", transform_layout),
    ):
        original = originals[input_name].decode("utf-8").replace("\r\n", "\n")
        generated[output_name], operations[output_name] = transform(original)
        patches[output_name] = "".join(difflib.unified_diff(
            original.splitlines(keepends=True), generated[output_name].splitlines(keepends=True),
            fromfile=input_name, tofile=output_name))
    manifest = {
        "schema": "waferqeq-multirow-unroll2-source-v1",
        "generator_sha256": sha(Path(__file__).read_bytes()),
        "compile_parameter": {"name": "UNROLL2", "type": "i16", "default": 0, "allowed": [0, 1]},
        "pilot_geometry": {"nrows": 105, "rows_per_pe": 3, "width": 7, "height": 5, "physical_pes": 35},
        "input_sources": {name: {"bytes": len(value), "sha256": sha(value)} for name, value in originals.items()},
        "generated_sources": {name: {"bytes": len(value.encode("utf-8")), "sha256": sha(value.encode("utf-8"))}
                              for name, value in generated.items()},
        "source_normalization": "CRLF to LF only before exact anchored edits",
        "reversibility": "Reverse ordered substitutions reconstruct normalized frozen source byte-for-byte",
        "scope": "R3-only comparison. Source retains frozen R1/R3 geometry assertions. No new state, exports, timestamps, collectives or entrypoints. The UNROLL2=0 else loop retains its original bytes, including indentation.",
        "arithmetic_contract": "Diagonal seed unchanged; visit slots0..length-1 in ascending order. Each slot applies product_s+=value*vector[column], then product_t+=value*vector[N+column]. Same two accumulators, no reassociation or separate partial sums; odd tail visits exactly one remaining slot.",
        "qualification_limit": "Host sequence/FP32 tests do not prove compiler lowering or performance. Compiled fit, original-baseline equivalence and bitwise device scientific parity remain required.",
        "operations": operations,
        "patches": patches,
    }
    output_root = Path(output_root).absolute()
    output_root.mkdir(parents=False, exist_ok=False)
    for name, value in generated.items():
        with (output_root / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(value)
    with (output_root / "SOURCE_SHA256.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, sort_keys=True, indent=2)
        stream.write("\n")
    return {"output_root": str(output_root), "files": [*generated, "SOURCE_SHA256.json"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--source-root", default=SOURCE, type=Path)
    args = parser.parse_args()
    print(json.dumps(generate(args.output_root, args.source_root), indent=2))


if __name__ == "__main__":
    main()
