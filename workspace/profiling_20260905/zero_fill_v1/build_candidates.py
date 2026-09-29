"""Build two reversible zero-fill candidates from frozen package-v1 sources.

This generator only writes a fresh local output directory. It never invokes a
compiler, simulator, scientific runtime, network client, or cleanup operation.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import difflib
import hashlib
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent / "package-v1"
SOURCE_REL = Path("repo/experiments/006_cho105_sparse_wse")
EXPECTED = {
    "pe_m3_pcg_full_solve.csl": {
        "bytes": 53184,
        "sha256": "d96bc008ad785034f5c9f78572afd0778fb7b016173e844b1ab7e476b0ab5411",
    },
    "layout_m3_pcg_full_solve.csl": {
        "bytes": 5521,
        "sha256": "a0c01b2e7f121e9d50006b68a97a493bb69bb28b38185b060144b3a471ad41a9",
    },
}
VARIANTS = ("vector210", "allbuffers")
ARRAY_ANCHOR = "var collective = @zeros([16]f32);\n"
VECTOR_LOOP = "  for (@range(i16, 2 * N)) |i| {\n    global_vector[i] = 0.0;\n  }"
VECTOR_MOVE = "  @fmovs(global_vector_zero_dsd, @as(f32, 0.0));"
COLLECTIVE_LOOP = "  for (@range(i16, 16)) |i| {\n    collective[i] = 0.0;\n  }"
COLLECTIVE_MOVE = "  @fmovs(collective_zero_dsd, @as(f32, 0.0));"
VECTOR_DSD = """
// Synchronous local +0.0 fill; owner insertion follows at the original sites.
const global_vector_zero_dsd = @get_dsd(mem1d_dsd, .{
  .tensor_access = |i|{2 * N} -> global_vector[i],
});
"""
COLLECTIVE_DSD = """
const collective_zero_dsd = @get_dsd(mem1d_dsd, .{
  .tensor_access = |i|{16} -> collective[i],
});
"""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class Replacement:
    label: str
    old: str
    new: str
    count: int

    def apply(self, text: str) -> str:
        require(text.count(self.old) == self.count, f"{self.label}: source anchor count differs")
        require(self.new not in text, f"{self.label}: replacement already present")
        changed = text.replace(self.old, self.new)
        require(changed.count(self.new) == self.count, f"{self.label}: resulting replacement count differs")
        return changed

    def undo(self, text: str) -> str:
        require(text.count(self.new) == self.count, f"{self.label}: reverse anchor count differs")
        return text.replace(self.new, self.old)

    def record(self) -> dict[str, object]:
        return {"label": self.label, "exact_occurrences": self.count,
                "old_sha256": digest(self.old.encode()), "new_sha256": digest(self.new.encode()),
                "old_text": self.old, "new_text": self.new}


def validate_frozen_bytes(sources: dict[str, bytes]) -> None:
    require(set(sources) == set(EXPECTED), "Frozen source filename set differs")
    for name, expected in EXPECTED.items():
        require(len(sources[name]) == expected["bytes"] and digest(sources[name]) == expected["sha256"],
                f"Frozen package-v1 source identity differs: {name}")


def read_frozen_sources(package: Path = PACKAGE) -> tuple[dict[str, bytes], str]:
    package = package.resolve(strict=True)
    manifest_bytes = (package / "package_manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    listed = {item["path"]: item for item in manifest["files"]}
    sources = {name: (package / SOURCE_REL / name).read_bytes() for name in EXPECTED}
    validate_frozen_bytes(sources)
    for name, expected in EXPECTED.items():
        path = (SOURCE_REL / name).as_posix()
        require(path in listed and listed[path]["bytes"] == expected["bytes"]
                and listed[path]["sha256"] == expected["sha256"], f"Frozen package manifest differs for {name}")
    return sources, digest(manifest_bytes)


def candidate_operations(variant: str) -> tuple[list[Replacement], list[Replacement]]:
    require(variant in VARIANTS, f"Unknown candidate: {variant}")
    declarations = VECTOR_DSD + (COLLECTIVE_DSD if variant == "allbuffers" else "")
    pe = [Replacement("declare_local_memory_descriptors", ARRAY_ANCHOR, ARRAY_ANCHOR + declarations, 1),
          Replacement("replace_two_vector_clear_loops", VECTOR_LOOP, VECTOR_MOVE, 2)]
    if variant == "allbuffers":
        pe.append(Replacement("replace_scalar_collective_clear_loop", COLLECTIVE_LOOP, COLLECTIVE_MOVE, 1))
    layout = [Replacement("select_distinct_candidate_pe", '"pe_m3_pcg_full_solve.csl"',
                          f'"pe_m3_pcg_full_solve_{variant}.csl"', 1)]
    return pe, layout


def reverse_and_check(changed: str, original: str, operations: list[Replacement]) -> None:
    restored = changed
    for operation in reversed(operations):
        restored = operation.undo(restored)
    require(restored == original, "Candidate reversibility check failed: unrelated source change")


def semantic_signatures(text: str) -> dict[str, list[str]]:
    return {
        "collective_calls": re.findall(r"reduce_mod\.allreduce\([^;]+;", text),
        "export_symbols": re.findall(r"@export_symbol\([^;]+;", text),
        "entrypoint_signatures": re.findall(r"(?m)^fn (?:solve|one_update)[^{]+\{", text),
        "owner_assignments": re.findall(r"(?m)^\s*global_vector\[(?:rank|N \+ rank)\] = [^;]+;", text),
    }


def build_artifacts(sources: dict[str, bytes]) -> tuple[dict[str, bytes], dict[str, object]]:
    validate_frozen_bytes(sources)
    original_pe = sources["pe_m3_pcg_full_solve.csl"].decode("utf-8")
    original_layout = sources["layout_m3_pcg_full_solve.csl"].decode("utf-8")
    files: dict[str, bytes] = {}
    ledger: dict[str, object] = {}
    for variant in VARIANTS:
        pe_ops, layout_ops = candidate_operations(variant)
        pe, layout = original_pe, original_layout
        for operation in pe_ops:
            pe = operation.apply(pe)
        for operation in layout_ops:
            layout = operation.apply(layout)
        reverse_and_check(pe, original_pe, pe_ops)
        reverse_and_check(layout, original_layout, layout_ops)
        require(semantic_signatures(pe) == semantic_signatures(original_pe), "Scientific interface or collective signature changed")
        require("ENABLE_PROFILE" not in pe and "profile_events" not in pe, "Candidate unexpectedly instrumented")
        require(pe.index("var global_vector =") < pe.index("const global_vector_zero_dsd =")
                and pe.index("var collective =") < pe.index("const global_vector_zero_dsd ="), "DSD declared before underlying arrays")
        pe_name, layout_name = f"pe_m3_pcg_full_solve_{variant}.csl", f"layout_m3_pcg_full_solve_{variant}.csl"
        files[pe_name], files[layout_name] = pe.encode("utf-8"), layout.encode("utf-8")
        patch = "".join(difflib.unified_diff(original_pe.splitlines(keepends=True), pe.splitlines(keepends=True),
                                             fromfile="a/pe_m3_pcg_full_solve.csl", tofile="b/" + pe_name))
        patch += "".join(difflib.unified_diff(original_layout.splitlines(keepends=True), layout.splitlines(keepends=True),
                                              fromfile="a/layout_m3_pcg_full_solve.csl", tofile="b/" + layout_name))
        files[f"{variant}.patch"] = patch.encode("utf-8")
        ledger[variant] = {"pe_file": pe_name, "layout_file": layout_name, "patch_file": f"{variant}.patch",
                           "pe_operations": [operation.record() for operation in pe_ops],
                           "layout_operations": [operation.record() for operation in layout_ops],
                           "exact_reversibility": True, "unchanged_semantic_signatures": semantic_signatures(pe),
                           "vector_clear_calls_on_frozen_path": 52,
                           "scalar_clear_calls_changed_on_frozen_path": 181 if variant == "allbuffers" else 0}
    return files, ledger


def generate(output_root: Path, package: Path = PACKAGE) -> dict[str, object]:
    sources, package_manifest_sha256 = read_frozen_sources(package)
    files, ledger = build_artifacts(sources)
    manifest = {"schema": "waferqeq-zero-fill-candidates-v1", "frozen_package": "package-v1",
                "frozen_package_manifest_sha256": package_manifest_sha256,
                "frozen_inputs": EXPECTED, "generator_sha256": digest(Path(__file__).read_bytes()),
                "variants": ledger,
                "generated_files": {name: {"bytes": len(data), "sha256": digest(data)} for name, data in sorted(files.items())},
                "scope": "Uninstrumented M3 SDK-AllReduce control; only synchronous local +0.0 buffer fills change. No measured performance claim.",
                "required_validation": ["Compile on the same frozen SDK and inspect SRAM/resources.",
                                        "Compare solve_control on identical input bytes and fresh simulator processes.",
                                        "Require all original scientific and trace gates, bitwise parity, and frozen stats.",
                                        "Measure whole-solver cycles; use vector210 versus allbuffers to isolate the 16-lane fill effect."]}
    output_root = Path(output_root).absolute()
    output_root.mkdir(parents=False, exist_ok=False)
    for name, data in files.items():
        with (output_root / name).open("xb") as stream:
            stream.write(data)
    with (output_root / "manifest.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return {"output_root": str(output_root), "files": [*files, "manifest.json"], "status": "generated-and-reversibility-checked"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(generate(args.output_root), indent=2))


if __name__ == "__main__":
    main()
