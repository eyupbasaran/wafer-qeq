"""Prepare a fresh resident-PCG source tree and chi/B-only input payload.

No H product, solver, compiler, SDK import, simulator, SSH or AWS operation.
All qualified matrix initializers and supporting CSL modules are copied exactly.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath

import numpy as np

import make_kernel

WORKSPACE = Path(__file__).resolve().parents[3]
BASE = WORKSPACE / "continuation_research_20260912/full3000_operator_v1/partition_candidate_v1"
FROZEN = WORKSPACE / "continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only"
INITIALIZERS_SHA = "fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d"
SOLVER_INPUT_SHA = "6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331"
PERMUTATION_SHA = "0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182"
LAYOUT_SHA = "9c01756fe5f2d0901c67c45611e1471f088a9348f39868c300f1f2ea0320a2af"
ABI = {
    "pilot_input_bits": {"type": "u32", "words_per_pe": 6, "fields": "chi[3], B[3]"},
    "pilot_status": {"type": "u32", "words_per_pe": 16},
    "pilot_vectors": {"type": "u32", "words_per_pe": 12, "fields": "q1[3], r1[3], q2[3], r2[3]"},
    "pilot_sums": {"type": "u32", "words_per_pe": 24, "fields": "local numerical SUM contributions"},
    "pilot_scalars": {"type": "u32", "words_per_pe": 46, "fields": "global SUM[24], division[19], sqrt[3]"},
    "pilot_h_trace": {"type": "u32", "words_per_pe": 210, "fields": "H1[105], H2[105]; memory_review/ABI.md order"},
    "pilot_time": {"type": "u16", "words_per_pe": 171, "fields": "math clock pairs[144], coarse clocks[27]"},
}


def need(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def ident(raw: bytes) -> dict:
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def json_bytes(value: dict) -> bytes:
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")


def validated_baseline(source: Path, initializer_path: Path) -> tuple[dict[str, bytes], bytes]:
    initializer_raw = initializer_path.read_bytes()
    need(ident(initializer_raw)["sha256"] == INITIALIZERS_SHA, "Pinned initializer manifest")
    initializer = json.loads(initializer_raw)
    inventory = initializer["sources"]
    need(len(inventory) == 1009, "Closed 1009-file qualified source inventory")
    expected_matrix = {f"matrix/pe_{i:04d}.csl" for i in range(1000)}
    need({n for n in inventory if n.startswith("matrix/")} == expected_matrix, "Exact 1000 matrix modules")
    actual = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
    need(actual == set(inventory), "Source file inventory mismatch")
    files = {}
    for name, expected in inventory.items():
        path = PurePosixPath(name)
        need(not path.is_absolute() and ".." not in path.parts and "\\" not in name,
             "Unsafe manifest source path")
        src = source / name
        need(not src.is_symlink(), "Symlink source is not accepted")
        raw = src.read_bytes()
        need(ident(raw) == expected, "Pinned source file: " + name)
        files[name] = raw
    return files, initializer_raw


def regular_bits(bits: np.ndarray) -> bool:
    magnitude = bits & np.uint32(0x7fffffff)
    return bool(np.all((bits & np.uint32(0x7f800000)) != np.uint32(0x7f800000)) and
                np.all((magnitude == 0) | (magnitude >= np.uint32(0x00800000))))


def pack_vectors(values: dict, permutation: dict) -> np.ndarray:
    need(set(values) == {"chi", "B", "w"}, "Closed chi/B/w source inventory")
    for name in values:
        v = values[name]
        need(v.shape == (3000,) and v.dtype == np.dtype("<f4"), "FP32 source shape/type: " + name)
        need(regular_bits(v.view(np.uint32)), "Finite normal-or-zero source: " + name)
    need(bool(np.all(values["B"] > np.float32(0))), "Positive inverse diagonal B")
    need(np.array_equal(values["w"].view(np.uint32), values["B"].view(np.uint32)), "w equals B bitwise")
    need(set(permutation) == {"new_to_old", "old_to_new"}, "Closed permutation inventory")
    p, inverse = permutation["new_to_old"], permutation["old_to_new"]
    for name, v in [("new_to_old", p), ("old_to_new", inverse)]:
        need(v.shape == (3000,) and v.dtype == np.dtype("<i8"), "Permutation shape/type: " + name)
        need(np.array_equal(np.sort(v), np.arange(3000, dtype=np.int64)), "Permutation bijection: " + name)
    need(np.array_equal(inverse[p], np.arange(3000)), "Permutation inverse consistency")
    packed = np.empty((25, 40, 6), dtype="<u4")
    for name, low in [("chi", 0), ("B", 3)]:
        original = values[name].view(np.uint32)
        relabeled = original[p]
        need(np.array_equal(relabeled[inverse], original), "Bitwise inverse label roundtrip: " + name)
        packed[:, :, low:low + 3] = relabeled.reshape(25, 40, 3)
        # Ownership is row major: owner=40*y+x owns indices3*owner..3*owner+2.
        need(np.array_equal(packed[:, :, low:low + 3].reshape(3000), relabeled),
             "Row-owned wire packing: " + name)
    return packed


def load_packed(solver_input: Path, permutation_path: Path) -> tuple[np.ndarray, dict]:
    solver_raw, permutation_raw = solver_input.read_bytes(), permutation_path.read_bytes()
    need(ident(solver_raw) == {"bytes": 744, "sha256": SOLVER_INPUT_SHA}, "Pinned solver-only input archive")
    need(ident(permutation_raw) == {"bytes": 14538, "sha256": PERMUTATION_SHA}, "Pinned seed0 permutation")
    with np.load(io.BytesIO(solver_raw), allow_pickle=False) as archive:
        values = {name: archive[name].copy() for name in archive.files}
    with np.load(io.BytesIO(permutation_raw), allow_pickle=False) as archive:
        permutation = {name: archive[name].copy() for name in archive.files}
    return pack_vectors(values, permutation), {
        "solver_input": ident(solver_raw), "permutation": ident(permutation_raw),
        "permutation_convention": "new_to_old[new]=old; new_vector=old_vector[new_to_old]",
        "source_checks": ["finite normal-or-zero FP32 chi/B/w", "positive B", "w=B bitwise", "permutation bijection/inverse"],
    }


def transform_layout(raw: bytes) -> bytes:
    need(ident(raw)["sha256"] == LAYOUT_SHA, "Pinned qualified layout")
    text = raw.decode("utf-8")
    anchor = '    @export_name("start", fn()void);'
    need(text.count(anchor) == 1, "Unique layout start export anchor")
    for name in ABI:
        need(f'"{name}"' not in text, "Pilot export already exists: " + name)
    extra = "\n    // Resident pilot fixed evidence ABI; see separate candidate manifest.\n"
    extra += "\n".join(f'    @export_name("{name}", [*]{spec["type"]}, true);' for name, spec in ABI.items())
    return text.replace(anchor, anchor + extra, 1).encode("utf-8")


def validate_fragment_abi(raw: bytes) -> None:
    """Check literal backing/pointer/export agreement, not compiled placement."""
    text = raw.decode("utf-8")
    for name, spec in ABI.items():
        kind, count = spec["type"], spec["words_per_pe"]
        backing = (rf"\bvar\s+{name}\s*=\s*@zeros\(\s*\[\s*{count}\s*\]"
                   rf"\s*{kind}\s*\)\s*;")
        need(len(re.findall(backing, text)) == 1, "Exact literal ABI backing: " + name)
        symbol = re.findall(rf'@export_symbol\(\s*(\w+)\s*,\s*"{name}"\s*\)\s*;', text)
        need(len(symbol) == 1, "Unique ABI exported pointer: " + name)
        pointer = rf"\bvar\s+{symbol[0]}\s*:\s*\[\*\]\s*{kind}\s*=\s*&{name}\s*;"
        need(len(re.findall(pointer, text)) == 1, "ABI pointer targets exact backing: " + name)


def prepare(fragment_path: Path, output: Path, source: Path = BASE / "source",
            initializers: Path = BASE / "initializer-manifest.json",
            solver_input: Path = FROZEN / "solver-inputs.npz",
            permutation_path: Path = BASE / "permutation.npz") -> dict:
    need(not output.exists(), "Fresh output root required; no overwrite")
    # Validate/read everything before creating the fresh namespace.
    source_files, initializer_raw = validated_baseline(source, initializers)
    fragment_raw = fragment_path.read_bytes()
    validate_fragment_abi(fragment_raw)
    kernel, kernel_manifest = make_kernel.transform(source_files["kernel.csl"], fragment_raw)
    layout = transform_layout(source_files["layout.csl"])
    packed, input_proof = load_packed(solver_input, permutation_path)
    buffer = io.BytesIO()
    np.savez_compressed(buffer, pilot_input_bits=packed)
    input_raw = buffer.getvalue()
    with np.load(io.BytesIO(input_raw), allow_pickle=False) as archive:
        need(archive.files == ["pilot_input_bits"] and np.array_equal(archive["pilot_input_bits"], packed),
             "Closed chi/B-only input archive roundtrip")
    generated = {name: raw for name, raw in source_files.items() if name != "source-manifest.json"}
    generated["kernel.csl"], generated["layout.csl"] = kernel, layout
    new_source_manifest = {
        "schema": "resident-two-update-source-v1", "status": "GENERATED_UNCOMPILED",
        "qualified_initializer_manifest": ident(initializer_raw),
        "kernel_transformation": kernel_manifest,
        "outputs": {name: ident(raw) for name, raw in sorted(generated.items())},
        "matrix_initializer_files_preserved": 1000,
        "supporting_source_files_preserved": 6,
        "modified_csl_files": ["kernel.csl", "layout.csl"],
        "abi": ABI,
    }
    generated["source-manifest.json"] = json_bytes(new_source_manifest)
    writes = {"source/" + name: raw for name, raw in generated.items()}
    writes.update({
        "input/arrays.npz": input_raw,
        "provenance/baseline-source-manifest.json": source_files["source-manifest.json"],
        "provenance/initializer-manifest.json": initializer_raw,
        "provenance/pilot-math.csl": fragment_raw,
        "provenance/make_kernel.py": Path(make_kernel.__file__).read_bytes(),
        "provenance/prepare_source.py": Path(__file__).read_bytes(),
    })
    manifest = {
        "schema": "resident-two-update-source-input-v1",
        "status": "PASS_HOST_SOURCE_AND_INPUT_PREPARATION_NOT_COMPILED",
        "n": 3000, "nnz": 1259670, "width": 40, "height": 25,
        "capacities": {"max_local_nnz": 1380, "max_local_nnz_cols": 75, "max_local_nnz_rows": 120},
        "source_baseline_initializer_manifest": ident(initializer_raw),
        "source_checks": {"files_authenticated": 1009, "matrix_initializers_preserved": 1000,
                          "nonmatrix_csl_preserved": 6, "modified_csl": ["kernel.csl", "layout.csl"]},
        "abi": ABI, "input_proof": input_proof,
        "input_archive": ident(input_raw),
        "input_payload": {"keys": ["pilot_input_bits"], "shape": [25, 40, 6], "dtype": "<u4",
                          "fields": "chi[3] then B[3] for owner40*y+x", "raw_bytes": 24000,
                          "reference_outputs": False},
        "files": {name: ident(raw) for name, raw in sorted(writes.items())},
        "compiler_invocations": 0, "H_products": 0, "solver_runs": 0, "network_connections": 0,
        "limits": "Source/input preparation only; math validation, CSL syntax, linked-memory fit and simulator execution remain unqualified.",
    }
    writes["manifest.json"] = json_bytes(manifest)
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in writes.items():
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(raw)
    for name, raw in writes.items():
        need(ident((output / name).read_bytes()) == ident(raw), "Written output identity: " + name)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fragment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = prepare(args.fragment, args.output)
    print(json.dumps({k: v for k, v in manifest.items() if k != "files"}, indent=2))


if __name__ == "__main__":
    main()
