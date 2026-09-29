"""Produce a fresh resident-PCG kernel draft from the pinned ordinary-H kernel.

This module does not compile, execute, copy matrix data, or contact a VM. The
caller must supply the independently reviewed math fragment. Structural tests
are not CSL syntax or numerical qualification.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

BASELINE_SHA256 = "7fd006de0a7ab0593714f1b61cb991eb5a9abc5be44d50cae379d02ed08427bb"
UNCHANGED_MODULES = {
    "protocol.csl": "4b058b8b384e6523a01085ada6b6f07e6d4e203b3455b5b903a9961464759fc9",
    "hypersparse_spmv/pe.csl": "cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b",
    "third_party/cerebras_allreduce/pe.csl": "9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3",
}
HOOKS = {
    "pilot_start": "void",
    "pilot_h_done": "void",
    "pilot_before_root_broadcast": "bool",
    "pilot_barrier_done": "bool",
}
FUNCTION_PATTERN = re.compile(r"\bfn\s+([A-Za-z_][A-Za-z_0-9]*)\s*\(")
FRAGMENT_MARKER = "// RESIDENT-PCG-MATH-FRAGMENT-BEGIN"
EXPORT_ANCHOR = '\ncomptime {\n    @comptime_assert(@is_arch("wse3"));'
DOMAIN_OLD = """    if (run_config[0] == 0 or run_config[0] > 4 or
        run_config[0] != last_completed_epoch + 1) { bad += 1; }
    const expected_mode: u32 = if (run_config[0] == 2 or run_config[0] == 3) @as(u32, 1) else @as(u32, 0);
    if (run_config[1] != expected_mode) { bad += 1; }"""
DOMAIN_NEW = """    if (run_config[0] == 0 or run_config[0] > 2 or
        run_config[0] != last_completed_epoch + 1) { bad += 1; }
    // Resident pilot: two internally issued ordinary-H calls only.
    if (run_config[1] != 0) { bad += 1; }"""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ValueError(f"{label}: expected one exact anchor, found {count}")
    return text.replace(old, new, 1)


def validate_fragment(fragment: str, baseline: str) -> None:
    if not fragment.strip() or "\x00" in fragment:
        raise ValueError("A nonempty UTF-8 math fragment is required")
    if FRAGMENT_MARKER in fragment or EXPORT_ANCHOR in fragment:
        raise ValueError("Fragment contains a reserved transformer anchor")
    names = FUNCTION_PATTERN.findall(fragment)
    if len(set(names)) != len(names):
        raise ValueError("Duplicate function definition in fragment")
    reserved = set(FUNCTION_PATTERN.findall(baseline)) | {"start_operator"}
    collisions = sorted(reserved.intersection(names))
    if collisions:
        raise ValueError(f"Fragment redefines baseline/control functions: {collisions}")
    for name, result_type in HOOKS.items():
        signature = rf"\bfn\s+{name}\s*\(\s*\)\s+{result_type}\s*\{{"
        if len(re.findall(signature, fragment)) != 1:
            raise ValueError(f"Missing exact hook signature {name}() {result_type}")
    # The fragment owns the one terminal return to the host; the H completion
    # path no longer contains a return. This is structural, not flow analysis.
    if fragment.count("sys_mod.unblock_cmd_stream();") != 1:
        raise ValueError("Fragment must contain exactly one terminal host-unblock call")


def transform(baseline_bytes: bytes, fragment_bytes: bytes) -> tuple[bytes, dict]:
    if sha256(baseline_bytes) != BASELINE_SHA256:
        raise ValueError("Qualified baseline kernel SHA-256 mismatch")
    baseline = baseline_bytes.decode("utf-8")
    fragment = fragment_bytes.decode("utf-8")
    validate_fragment(fragment, baseline)
    text = replace_once(
        baseline,
        "var run_config = @zeros([2]u32); // epoch1..4, fixed modes 0,1,1,0",
        "var run_config = @zeros([2]u32); // resident H epochs 1,2; ordinary mode 0",
        "epoch comment",
    )
    text = replace_once(text, DOMAIN_OLD, DOMAIN_NEW, "ordinary-only domain")
    text = replace_once(
        text, "fn before_root_broadcast() void {\n",
        "fn before_root_broadcast() void {\n"
        "    // Math may run while the single-H wrapper is inactive.\n"
        "    if (pilot_before_root_broadcast()) { return; }\n",
        "root broadcast dispatch",
    )
    text = replace_once(
        text, "fn barrier_done() void {\n",
        "fn barrier_done() void {\n"
        "    // Math may run while the single-H wrapper is inactive.\n"
        "    if (pilot_barrier_done()) { return; }\n",
        "collective callback dispatch",
    )
    text = replace_once(text, "fn start() void {\n", "fn start_operator() void {\n", "internal H entry")
    text = replace_once(
        text, "        sys_mod.unblock_cmd_stream();\n",
        "        // Preserve this epoch before the next start_operator reset.\n"
        "        pilot_h_done();\n",
        "resident H continuation",
    )
    inserted = (
        "\n" + FRAGMENT_MARKER + "\n" + fragment.rstrip() + "\n"
        "// RESIDENT-PCG-MATH-FRAGMENT-END\n\n"
        "// One external entry; only the fragment's terminal path returns.\n"
        "fn start() void {\n    pilot_start();\n}\n"
    )
    text = replace_once(text, EXPORT_ANCHOR, inserted + EXPORT_ANCHOR, "math fragment insertion")
    output = text.encode("utf-8")
    manifest = {
        "status": "GENERATED_RESIDENT_KERNEL_DRAFT_NOT_COMPILED",
        "baseline_kernel_sha256": BASELINE_SHA256,
        "math_fragment_sha256": sha256(fragment_bytes),
        "generated_kernel_sha256": sha256(output),
        "generated_kernel_bytes": len(output),
        "unchanged_module_sha256": UNCHANGED_MODULES,
        "edits": [
            "epoch comment",
            "ordinary-only epoch domain",
            "early root broadcast dispatch",
            "early collective callback dispatch",
            "rename internal H entry",
            "replace H host-unblock with resident continuation",
            "insert supplied math fragment and external start entry",
        ],
        "launches": 0,
        "compiler_invocations": 0,
        "qualification": "structural generation only; math, CSL compilation, ELF fit and runtime remain separate",
    }
    return output, manifest


def generate(source: Path, fragment_path: Path, output: Path) -> dict:
    if output.exists():
        raise FileExistsError("Fresh output directory required; existing evidence is never overwritten")
    for name, expected in UNCHANGED_MODULES.items():
        if sha256((source / name).read_bytes()) != expected:
            raise ValueError(f"Qualified supporting module mismatch: {name}")
    kernel, manifest = transform((source / "kernel.csl").read_bytes(), fragment_path.read_bytes())
    output.mkdir(parents=True, exist_ok=False)
    (output / "kernel.csl").write_bytes(kernel)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--fragment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(generate(args.source, args.fragment, args.output), indent=2))


if __name__ == "__main__":
    main()
