"""Fail-closed activation gate for the M4 compile-and-run wrapper.

This module validates governance bytes only. It never imports the SDK,
compiles CSL, constructs a runtime, reads timing, or opens result artifacts.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

SCHEMA = "waferqeq.m4-sparse-multicast-amendment-2-freeze"
ACTIVE_STATUS = "active-owner-authorized"
REQUIRED_AUTHORITY = (
    "owner_review_completed",
    "procedural_repair_bytes_frozen",
    "compile_authorized",
    "materialization_authorized",
    "fabric_simulator_execution_authorized",
    "retained_timing_authorized",
    "outcome_access_authorized",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _regular_file(path: Path) -> Path:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"not a regular non-symlink file: {path}")
    return path.resolve()


def _binding(record: dict[str, Any], key: str, path: Path) -> None:
    binding = record.get("bindings", {}).get(key)
    if not isinstance(binding, dict):
        raise ValueError(f"missing binding: {key}")
    expected = binding.get("sha256")
    if not isinstance(expected, str) or len(expected) != 64:
        raise ValueError(f"invalid binding digest: {key}")
    if _sha256(path) != expected:
        raise ValueError(f"binding digest differs: {key}")


def validate_activation(
    receipt_path: Path,
    amendment_path: Path,
    amendment_1_freeze_path: Path,
) -> dict[str, Any]:
    receipt_path = _regular_file(receipt_path)
    amendment_path = _regular_file(amendment_path)
    amendment_1_freeze_path = _regular_file(amendment_1_freeze_path)
    try:
        record = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("activation receipt is not strict UTF-8 JSON") from exc
    if not isinstance(record, dict):
        raise ValueError("activation receipt root must be an object")
    if record.get("schema") != SCHEMA or record.get("version") != 1:
        raise ValueError("activation receipt schema/version differs")
    if record.get("status") != ACTIVE_STATUS:
        raise ValueError("activation receipt is inactive")
    authority = record.get("authority")
    if not isinstance(authority, dict):
        raise ValueError("activation authority is missing")
    disabled = [key for key in REQUIRED_AUTHORITY if authority.get(key) is not True]
    if disabled:
        raise ValueError(f"activation authority is incomplete: {','.join(disabled)}")
    if authority.get("physical_wse3_execution_authorized") is not False:
        raise ValueError("this receipt must not authorize physical WSE-3 execution")
    _binding(record, "amendment_2", amendment_path)
    _binding(record, "amendment_1_freeze", amendment_1_freeze_path)
    return {
        "schema": "waferqeq.m4-sparse-multicast-activation-gate-result",
        "version": 1,
        "status": "activation-gate-passed",
        "receipt_sha256": _sha256(receipt_path),
        "amendment_2_sha256": _sha256(amendment_path),
        "amendment_1_freeze_sha256": _sha256(amendment_1_freeze_path),
        "authority": {key: authority[key] for key in REQUIRED_AUTHORITY},
        "claim_boundary": (
            "Governance activation only; no compiler, simulator, runtime, "
            "timing, chemistry, performance, or physical-WSE observation."
        ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--amendment", type=Path, required=True)
    parser.add_argument("--amendment-1-freeze", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = validate_activation(
        args.receipt, args.amendment, args.amendment_1_freeze
    )
    rendered = json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n"
    if args.output is not None:
        if args.output.exists() or args.output.is_symlink():
            raise FileExistsError(args.output)
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"RESULT_JSON={rendered}", end="")


if __name__ == "__main__":
    main()