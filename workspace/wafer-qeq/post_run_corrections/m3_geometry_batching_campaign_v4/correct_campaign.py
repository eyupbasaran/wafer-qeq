#!/usr/bin/env python3
"""Provenance-preserving correction for the completed Gate E-A campaign."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
from types import ModuleType


GEOMETRIES: dict[str, tuple[int, int, int]] = {
    "r1": (3, 35, 51),
    "r2": (35, 3, 51),
    "r3": (5, 21, 51),
    "r4": (21, 5, 51),
    "r5": (7, 15, 51),
    "r6": (15, 7, 50),
}
ORIGINAL_COMBINER_SHA256 = (
    "07163c4a043881aa1f4b95d318de445742488cc826c779591fedfafb9ca2f743"
)
CORRECTION_RECORD_SHA256 = (
    "f6aa1f1fab53f0e78a9ca1427e583bdfe92b2e74442e9acebdf8045a4a7d67a8"
)
FROZEN_CSLC_PATH = "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc"
FROZEN_LAYOUT_ARG = (
    "./experiments/006_cho105_sparse_wse/layout_m3_geometry_batching.csl"
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _require_regular_file(path: Path, label: str) -> Path:
    resolved = path.resolve()
    if path.is_symlink() or not resolved.is_file():
        raise AssertionError(f"{label} must be a regular non-symlink file: {path}")
    return resolved


def _sha256_file(path: Path) -> str:
    resolved = _require_regular_file(path, "hashed input")
    digest = hashlib.sha256()
    with resolved.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _read_json_snapshot(path: Path) -> tuple[dict[str, object], bytes, str]:
    resolved = _require_regular_file(path, "JSON input")
    snapshot = resolved.read_bytes()
    text = snapshot.decode("utf-8")
    decoder = json.JSONDecoder()
    value, end = decoder.raw_decode(text)
    if text[end:].strip() or not isinstance(value, dict):
        raise AssertionError(f"{resolved} is not one unique JSON object")
    return value, snapshot, _sha256_bytes(snapshot)


def _require_sha256(label: str, value: object) -> str:
    if not isinstance(value, str) or SHA256_RE.fullmatch(value) is None:
        raise AssertionError(f"{label} is not one lowercase SHA-256")
    return value


def _validate_correction_record(
    correction_record_path: Path,
) -> tuple[dict[str, object], str]:
    record, _, digest = _read_json_snapshot(correction_record_path)
    if digest != CORRECTION_RECORD_SHA256:
        raise AssertionError("post-run correction record SHA-256 differs")
    if (
        record.get("schema") != "waferqeq-post-run-validator-correction-v1"
        or record.get("correction_id")
        != "gate-e-a-campaign-v4-combiner-compile-provenance-20260725"
        or record.get("experiment")
        != "006_cho105_sparse_wse_m3_geometry_batching_campaign"
        or record.get("target") != "wse3-fabric-simulator"
        or record.get("retained_arm_invocation_count") != 54
    ):
        raise AssertionError("post-run correction record identity differs")
    frozen = record.get("frozen_original")
    if not isinstance(frozen, dict):
        raise AssertionError("post-run correction frozen-original record is missing")
    if (
        frozen.get("campaign_combiner_sha256") != ORIGINAL_COMBINER_SHA256
        or frozen.get("failure_exception")
        != "AssertionError: r1 compile parameters differ"
    ):
        raise AssertionError("post-run correction frozen-original identity differs")
    readme = correction_record_path.resolve().with_name("README.md")
    if _sha256_file(readme) != frozen.get("readme_sha256"):
        raise AssertionError("post-run correction README SHA-256 differs")
    corrections = record.get("corrected_expectations")
    if not isinstance(corrections, list) or [
        item.get("id") for item in corrections if isinstance(item, dict)
    ] != [
        "compile-parameter-json-scalar-types",
        "compile-layout-argv-repository-relative-path",
    ]:
        raise AssertionError("post-run corrected-expectation identities differ")
    return record, digest


def _load_original_combiner(path: Path) -> ModuleType:
    resolved = _require_regular_file(path, "original campaign combiner")
    if _sha256_file(resolved) != ORIGINAL_COMBINER_SHA256:
        raise AssertionError("original campaign combiner SHA-256 differs")
    name = "_waferqeq_frozen_m3_geometry_campaign_07163c4a"
    spec = importlib.util.spec_from_file_location(name, resolved)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load original campaign combiner: {resolved}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    if module.GEOMETRIES != GEOMETRIES:
        raise AssertionError("original campaign geometry table differs")
    return module


def _validate_pre_run_manifest(
    record: dict[str, object],
    repository_root: Path,
    manifest_path: Path,
    anchor_path: Path,
) -> dict[str, object]:
    root = repository_root.resolve()
    if repository_root.is_symlink() or not root.is_dir():
        raise AssertionError("repository root must be a regular directory")
    frozen = record["frozen_original"]
    manifest_digest = _sha256_file(manifest_path)
    anchor_digest = _sha256_file(anchor_path)
    if manifest_digest != frozen.get("pre_run_manifest_sha256"):
        raise AssertionError("pre-run manifest SHA-256 differs")
    if anchor_digest != frozen.get("pre_run_anchor_sha256"):
        raise AssertionError("pre-run anchor SHA-256 differs")
    expected_anchor = f"{manifest_digest}  PRE_RUN_ARTIFACTS.sha256\n"
    anchor_text = anchor_path.resolve().read_text(encoding="utf-8")
    if anchor_text != expected_anchor:
        raise AssertionError("pre-run anchor contents differ")

    lines = manifest_path.resolve().read_text(encoding="utf-8").splitlines()
    if not lines:
        raise AssertionError("pre-run manifest is empty")
    seen: set[str] = set()
    for line in lines:
        if len(line) < 67 or line[64:66] != "  ":
            raise AssertionError("pre-run manifest line format differs")
        expected_digest = _require_sha256("pre-run entry", line[:64])
        label = line[66:]
        if not label or label in seen:
            raise AssertionError("pre-run manifest path is empty or duplicated")
        seen.add(label)
        candidate = Path(label)
        target = candidate if candidate.is_absolute() else root / candidate
        observed_digest = _sha256_file(target)
        if observed_digest != expected_digest:
            raise AssertionError(f"pre-run manifest entry changed: {label}")
    return {
        "anchor_sha256": anchor_digest,
        "all_entries_rehashed": True,
        "entry_count": len(lines),
        "manifest_sha256": manifest_digest,
    }


def _campaign_tree_manifest_stream(
    campaign_root: Path,
) -> tuple[str, int]:
    root = campaign_root.resolve()
    if campaign_root.is_symlink() or not root.is_dir():
        raise AssertionError("campaign root must be a regular directory")
    files: list[tuple[str, Path]] = []
    for path in root.rglob("*"):
        if path.is_symlink():
            raise AssertionError(f"campaign contains a symlink: {path}")
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if relative in {"result.json", "ARTIFACTS.sha256"} or relative.startswith(
            "postrun-validator-correction/"
        ):
            continue
        files.append((relative, path))
    files.sort(key=lambda item: item[0].encode("utf-8"))
    digest = hashlib.sha256()
    for relative, path in files:
        line = f"{_sha256_file(path)}  ./{relative}\n".encode("utf-8")
        digest.update(line)
    return digest.hexdigest(), len(files)


def _validate_campaign_tree(
    record: dict[str, object], campaign_root: Path
) -> dict[str, object]:
    expected = record.get("pre_correction_campaign_tree")
    if not isinstance(expected, dict):
        raise AssertionError("pre-correction campaign-tree record is missing")
    digest, count = _campaign_tree_manifest_stream(campaign_root)
    if digest != expected.get("manifest_stream_sha256") or count != expected.get(
        "file_count"
    ):
        raise AssertionError(
            f"pre-correction campaign tree differs: digest={digest}, files={count}"
        )
    return {
        "all_files_rehashed": True,
        "file_count": count,
        "manifest_stream_sha256": digest,
        "method": expected.get("method"),
    }


def _validate_geometry_input_hashes(
    record: dict[str, object],
    result_paths: dict[str, Path],
    verification_paths: dict[str, Path],
) -> dict[str, dict[str, str]]:
    expected = record.get("geometry_input_sha256")
    if not isinstance(expected, dict):
        raise AssertionError("geometry-input SHA-256 record is missing")
    if set(result_paths) != set(GEOMETRIES) or set(verification_paths) != set(
        GEOMETRIES
    ):
        raise AssertionError("geometry-input path set differs")
    observed = {
        "results": {
            geometry_id: _sha256_file(result_paths[geometry_id])
            for geometry_id in GEOMETRIES
        },
        "verifications": {
            geometry_id: _sha256_file(verification_paths[geometry_id])
            for geometry_id in GEOMETRIES
        },
    }
    if observed != expected:
        raise AssertionError("geometry result/verification SHA-256 values differ")
    return observed


def _validate_compile_provenance(
    geometry_id: str, provenance: dict[str, object]
) -> None:
    if geometry_id not in GEOMETRIES or not isinstance(provenance, dict):
        raise AssertionError(f"{geometry_id} compile provenance is invalid")
    width, height, _ = GEOMETRIES[geometry_id]
    expected_params = {
        "width": str(width),
        "height": str(height),
        "N": "105",
        "MAX_DEGREE": "66",
        "REDUCE_COLOR_ID": "8",
        "REPLACE_INTERVAL": "8",
        "MAX_GATHER_RECORDS": "128",
    }
    if provenance.get("compile_parameters") != expected_params:
        raise AssertionError(f"{geometry_id} compile parameters differ")
    command = provenance.get("compile_command")
    if not isinstance(command, dict):
        raise AssertionError(f"{geometry_id} compile command differs")
    argv = command.get("argv")
    if (
        not isinstance(argv, list)
        or len(argv) != 13
        or any(not isinstance(item, str) for item in argv)
    ):
        raise AssertionError(f"{geometry_id} compile argv differs")
    expected_except_output = [
        FROZEN_CSLC_PATH,
        FROZEN_LAYOUT_ARG,
        "--arch=wse3",
        f"--fabric-dims={width + 7},{height + 2}",
        "--fabric-offsets=4,1",
        (
            f"--params=width:{width},height:{height},N:105,MAX_DEGREE:66,"
            "REDUCE_COLOR_ID:8,REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128"
        ),
        "--memcpy",
        "--channels=1",
        "--width-west-buf=0",
        "--width-east-buf=0",
        "-o",
    ]
    if argv[:11] != expected_except_output or argv[12] != "--out-routes":
        raise AssertionError(f"{geometry_id} compile flags/fabric differ")
    output = Path(argv[11])
    if output.name != geometry_id or output.parent.name != "compiled":
        raise AssertionError(f"{geometry_id} compiled output identity differs")
    argv_payload = b"\0".join(item.encode("utf-8") for item in argv) + b"\0"
    if command.get("argv0_sha256") != _sha256_bytes(argv_payload):
        raise AssertionError(f"{geometry_id} compile argv receipt hash differs")
    if (
        command.get("architecture") != "wse3"
        or command.get("fabric_dimensions") != [width + 7, height + 2]
        or command.get("fabric_offsets") != [4, 1]
        or command.get("memcpy_enabled") is not True
        or command.get("channels") != 1
        or command.get("west_buffer_width") != 0
        or command.get("east_buffer_width") != 0
        or command.get("routes_emitted") is not True
    ):
        raise AssertionError(f"{geometry_id} compile receipt fields differ")


def _correction_metadata(
    record: dict[str, object],
    correction_record_sha256: str,
    manifest_evidence: dict[str, object],
    tree_evidence: dict[str, object],
    geometry_hashes: dict[str, dict[str, str]],
    failed_log_sha256: str,
) -> dict[str, object]:
    return {
        "schema": "waferqeq-post-run-validator-correction-application-v1",
        "correction_id": record["correction_id"],
        "correction_record_sha256": correction_record_sha256,
        "corrective_combiner_sha256": _sha256_file(Path(__file__)),
        "original_combiner_sha256": ORIGINAL_COMBINER_SHA256,
        "original_failed_combine_log_sha256": failed_log_sha256,
        "corrected_expectation_ids": [
            item["id"] for item in record["corrected_expectations"]
        ],
        "additional_provenance_audits": record["additional_provenance_audits"],
        "pre_run_manifest_validation": manifest_evidence,
        "pre_correction_campaign_tree_validation": tree_evidence,
        "geometry_input_sha256": geometry_hashes,
        "recovery_policy": record["recovery_policy"],
    }


def _combine_with_correction(
    original: ModuleType,
    result_paths: dict[str, Path],
    verification_paths: dict[str, Path],
    correction_metadata: dict[str, object],
) -> dict[str, object]:
    previous = original._validate_compile_provenance
    original._validate_compile_provenance = _validate_compile_provenance
    try:
        result = original.combine(result_paths, verification_paths)
    finally:
        original._validate_compile_provenance = previous
    if "post_run_validator_correction" in result:
        raise AssertionError("base campaign result already has correction metadata")
    result["post_run_validator_correction"] = correction_metadata
    return result


def _pretty_bytes(record: dict[str, object]) -> bytes:
    return (json.dumps(record, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _write_exclusive(path: Path, payload: bytes) -> Path:
    output = path.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    return output


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--original-combiner", type=Path, required=True)
    parser.add_argument("--correction-record", type=Path, required=True)
    parser.add_argument("--repository-root", type=Path, required=True)
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--pre-run-manifest", type=Path, required=True)
    parser.add_argument("--pre-run-anchor", type=Path, required=True)
    parser.add_argument("--failed-combine-log", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify-result", type=Path)
    parser.add_argument("--verification-output", type=Path)
    for geometry_id in GEOMETRIES:
        parser.add_argument(f"--{geometry_id}-result", type=Path, required=True)
        parser.add_argument(f"--{geometry_id}-verification", type=Path, required=True)
    args = parser.parse_args()
    if (args.output is None) == (args.verify_result is None):
        parser.error("choose exactly one of --output and --verify-result")
    if args.verify_result is not None and args.verification_output is None:
        parser.error("--verify-result requires --verification-output")
    if args.output is not None and args.verification_output is not None:
        parser.error("--verification-output is only valid with --verify-result")
    return args


def main() -> None:
    args = parse_args()
    _require_regular_file(Path(__file__), "corrective campaign combiner")
    record, record_digest = _validate_correction_record(args.correction_record)
    original = _load_original_combiner(args.original_combiner)
    result_paths = {
        geometry_id: getattr(args, f"{geometry_id}_result")
        for geometry_id in GEOMETRIES
    }
    verification_paths = {
        geometry_id: getattr(args, f"{geometry_id}_verification")
        for geometry_id in GEOMETRIES
    }
    manifest_evidence = _validate_pre_run_manifest(
        record,
        args.repository_root,
        args.pre_run_manifest,
        args.pre_run_anchor,
    )
    tree_evidence = _validate_campaign_tree(record, args.campaign_root)
    geometry_hashes = _validate_geometry_input_hashes(
        record, result_paths, verification_paths
    )
    failed_log_sha256 = _sha256_file(args.failed_combine_log)
    if failed_log_sha256 != record["frozen_original"]["failed_combine_log_sha256"]:
        raise AssertionError("original failed combine log SHA-256 differs")
    metadata = _correction_metadata(
        record,
        record_digest,
        manifest_evidence,
        tree_evidence,
        geometry_hashes,
        failed_log_sha256,
    )
    result = _combine_with_correction(
        original, result_paths, verification_paths, metadata
    )
    rendered = _pretty_bytes(result)
    result_digest = _sha256_bytes(rendered)
    if args.verify_result is not None:
        existing, snapshot, digest = _read_json_snapshot(args.verify_result)
        if existing != result or snapshot != rendered:
            raise AssertionError(
                "corrected campaign result is not byte-exactly regenerated"
            )
        if digest != result_digest:
            raise AssertionError("corrected campaign result SHA-256 differs")
        verification = {
            "schema": (
                "waferqeq-m3-geometry-batching-campaign-corrected-verification-v1"
            ),
            "experiment": (
                "006_cho105_sparse_wse_m3_geometry_batching_campaign_"
                "corrected_verification"
            ),
            "target": "wse3-fabric-simulator",
            "verified_result_sha256": digest,
            "comparison": (
                "byte-exact fresh-process regeneration with the frozen "
                "post-run validator correction"
            ),
            "correction_record_sha256": record_digest,
            "corrective_combiner_sha256": _sha256_file(Path(__file__)),
            "original_combiner_sha256": ORIGINAL_COMBINER_SHA256,
            "all_preregistered_manifest_entries_rehashed": True,
            "all_geometry_inputs_rehashed": True,
            "pre_correction_campaign_tree_rehashed": True,
            "status": "verification-passed",
        }
        verification_payload = _pretty_bytes(verification)
        _write_exclusive(args.verification_output, verification_payload)
        print(
            "RESULT_JSON="
            + json.dumps(verification, sort_keys=True, separators=(",", ":"))
        )
        return
    output = _write_exclusive(args.output, rendered)
    summary = {
        "corrected_campaign_result_sha256": result_digest,
        "output": str(output),
        "primary": result["primary"],
        "status": result["status"],
    }
    print("RESULT_JSON=" + json.dumps(summary, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
