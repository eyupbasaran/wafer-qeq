#!/usr/bin/env python3
"""Fail-closed audit for the Gate E-A six-layout compile-only qualification."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


GEOMETRIES: dict[str, tuple[int, int, int, int]] = {
    "r1": (3, 35, 10, 37),
    "r2": (35, 3, 42, 5),
    "r3": (5, 21, 12, 23),
    "r4": (21, 5, 28, 7),
    "r5": (7, 15, 14, 17),
    "r6": (15, 7, 22, 9),
}
EXPECTED_PARAMS = {
    "N": 105,
    "MAX_DEGREE": 66,
    "REDUCE_COLOR_ID": 8,
    "REPLACE_INTERVAL": 8,
    "MAX_GATHER_RECORDS": 128,
}
EXPECTED_SDK_SHA256 = (
    "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
)
EXPECTED_SDK_PATH_LABEL = (
    "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
EXPECTED_SOURCE_HASHES = {
    "M3_GEOMETRY_BATCHING_ABI.md": (
        "cadd91275be55e97081eb487bb6c7e1d951218591ecaae8e37acad3a125e09cc"
    ),
    "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_1.md": (
        "a19571cc1e5970b58c6ad8c76d3593bf46dc87b6a3017fba93ade0e744947ea4"
    ),
    "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_2.md": (
        "407d0e1acf35da5e16c1920c9aab77c4f9b775c91d28d9b11173322d8a552ef6"
    ),
    "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_3.md": (
        "a3f9aae42f9165704773eaee0f4436e8188f65ee8d0f425a0750426b72761f2b"
    ),
    "M3_GEOMETRY_BATCHING_HOST_QUALIFICATION.json": (
        "7b8abe3ec7538a1f2c9e02a76f06e93155d6cb87370f534dc2bb937685148207"
    ),
    "layout_m3_geometry_batching.csl": (
        "fe80227221b48834de01b39826a441c0ed5c00ae506f5d03f070d006e0a8af8c"
    ),
    "m3_geometry_batching_model.py": (
        "22b100f20f973b72f5d5001b040becc65c7926fd49ec0c25b56109be8a7a0611"
    ),
    "m3_geometry_batching_schedule.json": (
        "fbf2eccd519fbe9ce7b780db5607dcd11bf23dda76f6aa54c3af7c8f06433369"
    ),
    "pe_m3_dual_rhs_batching.csl": (
        "9b4340bcfec1b0a8721bdc814ca5153dc9528533d914c2e54e4579eef205a8d8"
    ),
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _regular_file_hashes(root: Path) -> dict[str, str]:
    resolved = root.resolve()
    if not resolved.is_dir() or resolved.is_symlink():
        raise NotADirectoryError(resolved)
    symlinks = sorted(
        path.relative_to(resolved).as_posix()
        for path in resolved.rglob("*")
        if path.is_symlink()
    )
    if symlinks:
        raise AssertionError(f"compiled tree contains symlinks: {symlinks}")
    files = sorted(
        (path for path in resolved.rglob("*") if path.is_file()),
        key=lambda path: path.relative_to(resolved).as_posix(),
    )
    if not files:
        raise AssertionError(f"compiled tree is empty: {resolved}")
    return {
        path.relative_to(resolved).as_posix(): _sha256(path) for path in files
    }


def _manifest_sha256(hashes: dict[str, str]) -> str:
    payload = "".join(
        f"{digest}  ./{relative}\n" for relative, digest in sorted(hashes.items())
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _load_unique_json(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    decoder = json.JSONDecoder()
    text = raw.decode("utf-8")
    value, end = decoder.raw_decode(text)
    if text[end:].strip():
        raise AssertionError(f"{path} has trailing non-whitespace content")
    if not isinstance(value, dict):
        raise AssertionError(f"{path} is not a JSON object")
    return value


def audit(
    *,
    repo_root: Path,
    qualification_root: Path,
    sdk_artifact_path_label: str,
    sdk_artifact_sha256: str,
) -> dict[str, object]:
    repo = repo_root.resolve()
    root = qualification_root.resolve()
    if not root.is_dir() or root.is_symlink():
        raise NotADirectoryError(root)
    # cs_python executes this audit inside the SDK container, where the host
    # SIF is deliberately not mounted.  The shell wrapper validates the SIF as
    # a unique regular non-symlink and hashes it before crossing that boundary;
    # accept only those exact preregistered provenance values here.
    if sdk_artifact_path_label != EXPECTED_SDK_PATH_LABEL:
        raise AssertionError(
            f"SDK path label differs: {sdk_artifact_path_label!r}"
        )
    if sdk_artifact_sha256 != EXPECTED_SDK_SHA256:
        raise AssertionError(
            f"SDK digest differs: {sdk_artifact_sha256}"
        )
    sdk = Path(sdk_artifact_path_label)
    sdk_hash = sdk_artifact_sha256

    experiment = repo / "experiments" / "006_cho105_sparse_wse"
    source_hashes: dict[str, str] = {}
    for name, expected in EXPECTED_SOURCE_HASHES.items():
        path = experiment / name
        observed = _sha256(path)
        if observed != expected:
            raise AssertionError(
                f"frozen source {name} differs: {observed} != {expected}"
            )
        source_hashes[name] = observed
    for name in (
        "m3_geometry_compile_audit.py",
        "commands_m3_geometry_compile_qualification.sh",
    ):
        path = experiment / name
        if not path.is_file() or path.is_symlink():
            raise FileNotFoundError(path)
        source_hashes[name] = _sha256(path)

    compiled_records: dict[str, object] = {}
    for geometry_id, (width, height, fabric_width, fabric_height) in (
        GEOMETRIES.items()
    ):
        compiled = root / "compiled" / geometry_id
        log = root / "logs" / f"compile-{geometry_id}.log"
        if not log.is_file() or log.is_symlink() or log.stat().st_size == 0:
            raise AssertionError(f"compile log is missing or empty: {log}")
        out_json = compiled / "out.json"
        out = _load_unique_json(out_json)
        params = out.get("params")
        if not isinstance(params, dict):
            raise AssertionError(f"{out_json} has no params object")
        expected_params = {
            **EXPECTED_PARAMS,
            "width": width,
            "height": height,
        }
        observed_params = {
            key: int(params[key]) for key in expected_params
        }
        if observed_params != expected_params:
            raise AssertionError(
                f"{geometry_id} compile params differ: "
                f"{observed_params} != {expected_params}"
            )
        receipt = compiled / "compile-command.argv0"
        if not receipt.is_file() or receipt.is_symlink():
            raise AssertionError(f"compile command receipt is missing: {receipt}")
        receipt_bytes = receipt.read_bytes()
        if not receipt_bytes.endswith(b"\0"):
            raise AssertionError(f"compile command receipt is malformed: {receipt}")
        compile_argv = [
            part.decode("utf-8") for part in receipt_bytes[:-1].split(b"\0")
        ]
        expected_argv = [
            str(sdk.parent / "cslc"),
            "./experiments/006_cho105_sparse_wse/layout_m3_geometry_batching.csl",
            "--arch=wse3",
            f"--fabric-dims={fabric_width},{fabric_height}",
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
            str(compiled),
            "--out-routes",
        ]
        if compile_argv != expected_argv:
            raise AssertionError(
                f"{geometry_id} compile argv differs: "
                f"{compile_argv} != {expected_argv}"
            )
        generated = compiled / "generated"
        generated_files = (
            []
            if not generated.exists()
            else sorted(
                path.relative_to(compiled).as_posix()
                for path in generated.rglob("*")
                if path.is_file()
            )
        )
        if generated_files:
            raise AssertionError(
                f"{geometry_id} compile-only tree already has runtime-generated "
                f"files: {generated_files}"
            )
        tree_hashes = _regular_file_hashes(compiled)
        compiled_records[geometry_id] = {
            "rectangle": [width, height],
            "fabric_dimensions": [fabric_width, fabric_height],
            "fabric_offsets": [4, 1],
            "compile_params": observed_params,
            "compile_command_argv": compile_argv,
            "compile_command_argv0_sha256": hashlib.sha256(
                receipt_bytes
            ).hexdigest(),
            "compile_log_sha256": _sha256(log),
            "out_json_sha256": _sha256(out_json),
            "compiled_file_count": len(tree_hashes),
            "compiled_tree_manifest_sha256": _manifest_sha256(tree_hashes),
            "runtime_generated_regular_files": generated_files,
            "compile_only_no_sdk_runtime_constructed": True,
            "status": "passed",
        }

    return {
        "schema": "waferqeq-m3-geometry-batching-compile-qualification-v1",
        "experiment": "006_cho105_sparse_wse_m3_geometry_batching",
        "target": "wse3-compile-only-no-runtime-launch",
        "sdk_artifact_path": str(sdk),
        "sdk_artifact_sha256": sdk_hash,
        "sources": source_hashes,
        "geometries": compiled_records,
        "compiled_geometry_count": len(compiled_records),
        "sdk_runtime_constructed": False,
        "device_entry_point_launched": False,
        "device_timing_read": False,
        "status": "passed",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--qualification-root", type=Path, required=True)
    parser.add_argument("--sdk-artifact-path-label", required=True)
    parser.add_argument("--sdk-artifact-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    record = audit(
        repo_root=args.repo_root,
        qualification_root=args.qualification_root,
        sdk_artifact_path_label=args.sdk_artifact_path_label,
        sdk_artifact_sha256=args.sdk_artifact_sha256,
    )
    rendered = json.dumps(record, indent=2, sort_keys=True) + "\n"
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(rendered)
    print("RESULT_JSON=" + json.dumps(record, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
