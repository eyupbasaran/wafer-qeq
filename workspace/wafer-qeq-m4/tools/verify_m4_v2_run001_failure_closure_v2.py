#!/usr/bin/env python3
"""Replay the exact run-001 failure closure under corrected isolation.

The historical v1 verifier remains byte-immutable.  This wrapper authenticates
and executes its verification API while correcting only the CLI isolation
boundary for the frozen ``cs_python`` launcher: under exact ``python -I -B``
flags, a launcher-visible ``PYTHONPATH`` is ignored by the interpreter and is
therefore admissible without being removed or concealed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import types
from pathlib import Path
from typing import Any, NoReturn

ROOT = Path(__file__).resolve().parents[1]
V1_RELATIVE = Path("tools/verify_m4_v2_run001_failure_closure.py")
CLOSURE_RELATIVE = Path("provenance/m4/m4_v2_run001_failure_closure_v1.json")
MANIFEST_RELATIVE = Path(
    "provenance/m4/run001-evidence/m4_v2_run001_failure_archive_manifest_v1.json"
)
ARCHIVE_NAME = "wafer-qeq-m4-run-001-compile-failure-478a8079.tar"

EXPECTED_V1_BYTES = 37580
EXPECTED_V1_SHA256 = "974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2"
EXPECTED_ARCHIVE_SHA256 = (
    "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3"
)
EXPECTED_RESULT = {
    "archive_sha256": EXPECTED_ARCHIVE_SHA256,
    "campaign_id": "m4-v2-run-001",
    "compiled_tree_audit_executed": False,
    "controlled_campaign_cslc_invocations": 1,
    "fabric_simulator_executed": False,
    "invocation_count_scope": "retained controlled-campaign logs plus frozen wrapper",
    "os_wait_status_observed": False,
    "physical_wse3_executed": False,
    "repository_head": "478a8079a58af174afd9df70656c5badb7a4f3de",
    "retained_timing_executed": False,
    "schema": "waferqeq.m4-v2-run001-failure-closure-verification",
    "status": "verified-consumed-terminal-compile-syntax-failure",
    "version": 1,
}


class ReplayVerificationError(ValueError):
    """Raised when the corrected replay boundary differs."""


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise ReplayVerificationError("invalid CLI arguments: " + message)


def _fail(message: str) -> NoReturn:
    raise ReplayVerificationError(message)


def _metadata(value: os.stat_result) -> tuple[int, ...]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_nlink,
        value.st_uid,
        value.st_gid,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _stable_read(path: Path, label: str) -> bytes:
    before_path = path.lstat()
    if stat.S_ISLNK(before_path.st_mode) or not stat.S_ISREG(before_path.st_mode):
        _fail(f"{label} must be a regular non-symlink file")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        before = os.fstat(descriptor)
        if _metadata(before_path) != _metadata(before):
            _fail(f"{label} changed while opening")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_path = path.lstat()
    if _metadata(before) != _metadata(after) or _metadata(after) != _metadata(
        after_path
    ):
        _fail(f"{label} changed while reading")
    data = b"".join(chunks)
    if len(data) != after.st_size:
        _fail(f"{label} read was inconsistent")
    return data


def _require_isolated_cli() -> None:
    if (
        sys.flags.isolated != 1
        or sys.flags.ignore_environment != 1
        or sys.flags.no_user_site != 1
        or sys.flags.dont_write_bytecode != 1
    ):
        _fail(
            "CLI requires exact isolated no-bytecode flags: isolated=1, "
            "ignore_environment=1, no_user_site=1, dont_write_bytecode=1"
        )
    # -I implies -E, so PYTHONPATH cannot affect interpreter path resolution.
    # Preserve its real launcher-visible presence rather than silently scrubbing it.
    for name in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONUSERBASE"):
        if name in os.environ:
            _fail(f"Python injection environment variable is forbidden: {name}")


def _load_exact_v1() -> types.ModuleType:
    path = ROOT / V1_RELATIVE
    raw = _stable_read(path, "historical run-001 verifier v1")
    if len(raw) != EXPECTED_V1_BYTES:
        _fail("historical run-001 verifier v1 byte size differs")
    if hashlib.sha256(raw).hexdigest() != EXPECTED_V1_SHA256:
        _fail("historical run-001 verifier v1 SHA-256 differs")
    name = "_waferqeq_m4_run001_failure_verifier_v1_exact"
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(raw, str(path), "exec", dont_inherit=True)
        exec(  # noqa: S102 - size/SHA-256-pinned exact historical source
            code, module.__dict__, module.__dict__
        )
    except Exception as error:
        raise ReplayVerificationError(
            "could not load exact historical run-001 verifier v1"
        ) from error
    finally:
        sys.modules.pop(name, None)
    return module


def _typed_equal(actual: Any, expected: Any) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return set(actual) == set(expected) and all(
            _typed_equal(actual[key], value) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _typed_equal(left, right)
            for left, right in zip(actual, expected, strict=True)
        )
    return bool(actual == expected)


def verify_archive(
    archive_path: Path,
    closure_path: Path = ROOT / CLOSURE_RELATIVE,
    manifest_path: Path = ROOT / MANIFEST_RELATIVE,
) -> dict[str, Any]:
    verifier = _load_exact_v1()
    try:
        result = verifier.verify_archive(archive_path, closure_path, manifest_path)
    except Exception as error:
        detail = " ".join(str(error).splitlines())
        raise ReplayVerificationError(
            "historical run-001 verification failed: " + detail
        ) from error
    if not _typed_equal(result, EXPECTED_RESULT):
        _fail("historical run-001 verifier result differs")
    return result


def main() -> int:
    try:
        _require_isolated_cli()
        parser = _ArgumentParser(
            description=(
                "Replay the exact run-001 closure under corrected Python isolation."
            )
        )
        parser.add_argument("--closure", type=Path, default=ROOT / CLOSURE_RELATIVE)
        parser.add_argument("--manifest", type=Path, default=ROOT / MANIFEST_RELATIVE)
        parser.add_argument("--archive", type=Path, default=ROOT.parent / ARCHIVE_NAME)
        arguments = parser.parse_args()
        result = verify_archive(
            arguments.archive, arguments.closure, arguments.manifest
        )
    except (OSError, ReplayVerificationError) as error:
        print(f"VERIFICATION_ERROR: {error}", file=sys.stderr)
        return 1
    print("RESULT_JSON=" + json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
