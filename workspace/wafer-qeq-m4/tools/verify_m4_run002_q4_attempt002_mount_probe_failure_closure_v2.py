#!/usr/bin/env python3
"""Isolated replay verifier for the exact Q4 attempt-002 failure closure.

This version preserves and executes the exact G5 verifier bytes.  Its only
policy correction is at the CLI boundary: Python isolated mode ignores
``PYTHONPATH`` for interpreter configuration but intentionally leaves the
variable visible in ``os.environ``.  Therefore an ambient ``PYTHONPATH`` is
admissible only while the full ``python -I -B`` flag contract is active.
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
V1_RELATIVE = Path(
    "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"
)
CLOSURE_RELATIVE = Path(
    "provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
)
EXPECTED_V1_BYTES = 33541
EXPECTED_V1_SHA256 = "a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e"
EXPECTED_CLOSURE_BYTES = 26816
EXPECTED_CLOSURE_SHA256 = (
    "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48"
)
EXPECTED_RESULT = {
    "bytes": EXPECTED_CLOSURE_BYTES,
    "failure_class": "controlled-errno-contract-mismatch",
    "governance_commit": "3d3a78f4c6442e4e9c3479360d0d942b81941041",
    "mount_probe_exit_status": 1,
    "physical_wse3_executed": False,
    "run002_claim_created": False,
    "schema": "waferqeq.m4-run002-q4-attempt002-failure-closure-verification-v1",
    "sha256": EXPECTED_CLOSURE_SHA256,
    "simulator_or_runtime_executed": False,
    "status": "verified-consumed-terminal-compiler-free-mount-probe-failure",
    "version": 1,
}


class ReplayVerificationError(ValueError):
    """Raised when the replay boundary differs from the frozen contract."""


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
        _fail("CLI requires the exact isolated no-bytecode interpreter: python -I -B")
    # -I implies -E, so PYTHONPATH cannot affect import resolution.  It is
    # deliberately not removed: the verifier observes the real SIF environment
    # while relying on interpreter isolation rather than an untracked scrub.
    for name in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONUSERBASE"):
        if name in os.environ:
            _fail(f"Python injection environment variable is forbidden: {name}")


def _load_exact_v1() -> types.ModuleType:
    path = ROOT / V1_RELATIVE
    raw = _stable_read(path, "G5 verifier")
    if len(raw) != EXPECTED_V1_BYTES:
        _fail("G5 verifier byte size differs")
    if hashlib.sha256(raw).hexdigest() != EXPECTED_V1_SHA256:
        _fail("G5 verifier SHA-256 differs")
    name = "_waferqeq_m4_q4_attempt002_failure_verifier_v1_exact"
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(raw, str(path), "exec", dont_inherit=True)
        exec(  # noqa: S102 - size/SHA-256-pinned exact G5 verifier bytes
            code, module.__dict__, module.__dict__
        )
    except Exception as error:
        raise ReplayVerificationError("could not load exact G5 verifier") from error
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


def verify(path: Path = ROOT / CLOSURE_RELATIVE) -> dict[str, Any]:
    verifier = _load_exact_v1()
    result = verifier.verify(path)
    if not _typed_equal(result, EXPECTED_RESULT):
        _fail("G5 verifier result differs")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Replay the exact Q4 attempt-002 closure under corrected isolation."
    )
    parser.add_argument("--closure", type=Path, default=ROOT / CLOSURE_RELATIVE)
    arguments = parser.parse_args()
    try:
        _require_isolated_cli()
        result = verify(arguments.closure)
    except (OSError, ReplayVerificationError, ValueError) as error:
        print(f"VERIFICATION_ERROR: {error}", file=sys.stderr)
        return 1
    print("RESULT_JSON=" + json.dumps(result, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
