#!/usr/bin/env python3
"""Offline verifier for the exact Q4 attempt-003 replay failure closure."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any, NoReturn

ROOT = Path(__file__).resolve().parents[1]
CLOSURE_RELATIVE = (
    "provenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
)
EXPECTED_NAME = "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
EXPECTED_BYTES = 17802
EXPECTED_SHA256 = "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1"
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ONE_STATUS_SHA256 = "4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865"
EXPECTED_G5 = "98b8805bd69ecd588287b9cb98d563383a1f245a"
EXPECTED_TREE = "7b096ef2904522d476e3915596ff01a39fa736ba"
EXPECTED_STAGE = "q4-attempt002-failure-replay"
EXPECTED_FAILURE_CLASS = "container-python-environment-custody-mismatch"
EXPECTED_STATUS = "consumed-terminal-compiler-free-attempt002-replay-isolation-failure"
EXPECTED_SCHEMA = "waferqeq.m4-run002-q4-attempt003-failure-closure.v1"

EXPECTED_BANNER = (
    "\x1b[34m[INFO]\x1b[0m === Calling container-hosted python ===\n"
    "\x1b[34m[INFO]\x1b[0m Using SIF: "
    "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n"
)
EXPECTED_PROGRAM_STDERR = (
    "Traceback (most recent call last):\n"
    '  File "/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003/'
    'tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py", '
    "line 1000, in <module>\n"
    "    raise SystemExit(main())\n"
    "                     ^^^^^^\n"
    '  File "/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003/'
    'tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py", '
    "line 984, in main\n"
    "    _require_isolated_cli()\n"
    '  File "/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003/'
    'tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py", '
    "line 980, in _require_isolated_cli\n"
    '    _fail(f"Python injection environment variable is forbidden: {name}")\n'
    '  File "/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003/'
    'tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py", '
    "line 147, in _fail\n"
    "    raise ClosureVerificationError(message)\n"
    "ClosureVerificationError: Python injection environment variable is "
    "forbidden: PYTHONPATH\n"
)

EXPECTED_TOP_LEVEL_KEYS = {
    "artifact_id",
    "attempt",
    "authority",
    "claim_boundary",
    "failure",
    "frozen_inputs",
    "invocation",
    "observation",
    "retained_state",
    "schema",
    "stage_accounting",
    "status",
    "version",
}
EXPECTED_AUTHORITY = {
    "compile_authorized": False,
    "fabric_simulator_execution_authorized": False,
    "materialization_authorized": False,
    "outcome_access_authorized": False,
    "physical_wse3_execution_authorized": False,
    "retained_timing_authorized": False,
    "run002_claim_creation_authorized": False,
    "run002_wrapper_execution_authorized": False,
}
EXPECTED_PACKAGE_IDENTITIES = [
    (
        "m4-run002-q4-qualify-98b8805b-attempt-003.sh",
        57876,
        "863b3a4efb5c0cfa151f2f7276e19d94be02b61bd4097d7f907afcae84c9163b",
    ),
    (
        "m4-run002-q4-build-98b8805b-v4.py",
        70408,
        "512f3fefd5d52947f62f60282c5fc7abf37aa516c73d18acf830cdace762aefd",
    ),
    (
        "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
        26816,
        "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
    ),
    (
        "verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py",
        33541,
        "a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e",
    ),
]
EXPECTED_ABSENT_PATHS = [
    (
        "/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003/"
        "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v2.json"
    ),
    "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
    ("/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003/results/m4-v2-run-002"),
]


class ClosureVerificationError(ValueError):
    """Raised when the frozen closure differs from its exact contract."""


def _fail(message: str) -> NoReturn:
    raise ClosureVerificationError(message)


def _require_exact(actual: Any, expected: Any, label: str) -> None:
    if type(actual) is not type(expected) or actual != expected:
        _fail(f"{label} differs")


def _reject_constant(value: str) -> NoReturn:
    _fail(f"non-finite JSON number is forbidden: {value}")


def _reject_float(value: str) -> NoReturn:
    _fail(f"JSON floating-point number is forbidden: {value}")


def _object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            _fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _canonical_bytes(value: Any) -> bytes:
    try:
        text = json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
        return text.encode("ascii")
    except (TypeError, UnicodeEncodeError, ValueError) as error:
        _fail(f"value is not canonical ASCII JSON: {error}")


def strict_json_bytes(raw: bytes, label: str) -> dict[str, Any]:
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as error:
        _fail(f"{label} is not ASCII: {error}")
    try:
        value = json.loads(
            text,
            object_pairs_hook=_object_without_duplicates,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except json.JSONDecodeError as error:
        _fail(f"{label} is not strict JSON: {error}")
    if type(value) is not dict:
        _fail(f"{label} top level is not an object")
    if _canonical_bytes(value) != raw:
        _fail(f"{label} bytes are not canonical")
    return value


def _stable_read(path: Path) -> bytes:
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        _fail("closure is not a regular file")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            _fail("opened closure is not a regular file")
        if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
            _fail("closure identity changed before read")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        os.close(descriptor)
    after = path.lstat()
    before_identity = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_size,
        before.st_mtime_ns,
    )
    after_identity = (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_size,
        after.st_mtime_ns,
    )
    if before_identity != after_identity:
        _fail("closure changed while being read")
    raw = b"".join(chunks)
    if len(raw) != opened.st_size:
        _fail("closure read length differs from opened size")
    return raw


def _verify_terminal_logs(record: dict[str, Any]) -> None:
    logs = record["failure"]["terminal_logs"]
    banner = logs["launcher_banner"]["content_utf8"].encode("utf-8")
    program = logs["program_stderr"]["content_utf8"].encode("utf-8")
    stdout = logs["program_stdout"]["content_utf8"].encode("utf-8")
    status = logs["status"]["content_utf8"].encode("utf-8")

    _require_exact(banner, EXPECTED_BANNER.encode("utf-8"), "launcher banner text")
    _require_exact(program, EXPECTED_PROGRAM_STDERR.encode("utf-8"), "stderr text")
    for value, expected_bytes, expected_sha, label in (
        (
            banner,
            175,
            "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e",
            "launcher banner",
        ),
        (
            program,
            945,
            "539addd8a8842694b95347fafbcf31068d4b2a55f2df4718022adc32f7910522",
            "program stderr",
        ),
        (stdout, 0, EMPTY_SHA256, "program stdout"),
        (status, 2, ONE_STATUS_SHA256, "status"),
        (
            banner + program,
            1120,
            "fb969b1e3215a12534709b746e65c241cd108690af8d6b93a91411cfe25ab745",
            "launcher stderr",
        ),
    ):
        _require_exact(len(value), expected_bytes, f"{label} byte size")
        _require_exact(
            hashlib.sha256(value).hexdigest(), expected_sha, f"{label} SHA-256"
        )
    _require_exact(logs["status"]["value"], 1, "stage status")
    _require_exact(
        logs["launcher_stderr"]["content_equals_launcher_banner_plus_program_stderr"],
        True,
        "launcher stderr construction",
    )


def _verify_custody_and_scope(record: dict[str, Any]) -> None:
    attempt = record["attempt"]
    _require_exact(attempt["governance_commit"], EXPECTED_G5, "governance commit")
    _require_exact(attempt["source_tree"], EXPECTED_TREE, "source tree")
    _require_exact(record["authority"], EXPECTED_AUTHORITY, "authority")

    failure = record["failure"]
    _require_exact(failure["failure_class"], EXPECTED_FAILURE_CLASS, "failure class")
    _require_exact(failure["stage"], EXPECTED_STAGE, "failure stage")
    environment = failure["environment_contract"]
    _require_exact(
        environment["launcher_injected_variable_name"], "PYTHONPATH", "variable"
    )
    _require_exact(
        environment["launcher_injected_variable_value_retained"],
        False,
        "unretained environment value boundary",
    )
    _require_exact(environment["verifier_reached_closure_load"], False, "closure load")

    inputs = record["frozen_inputs"]
    bundle = inputs["bundle"]
    _require_exact(bundle["bytes"], 3525712, "bundle bytes")
    _require_exact(
        bundle["sha256"],
        "8c14200953f5cedd37515735eeaadc45506c4295fa48b2207aabf6090f554810",
        "bundle SHA-256",
    )
    _require_exact(bundle["sole_ref_commit"], EXPECTED_G5, "bundle sole ref")
    package = inputs["package"]
    _require_exact(package["member_count"], 4, "package member count")
    _require_exact(package["inventory_complete"], True, "package inventory scope")
    observed_package = [
        (member["name"], member["bytes"], member["sha256"])
        for member in package["inventory"]
    ]
    _require_exact(observed_package, EXPECTED_PACKAGE_IDENTITIES, "package identities")

    retained = record["retained_state"]
    absences = retained["direct_absence_observations"]
    _require_exact(
        [item["path"] for item in absences], EXPECTED_ABSENT_PATHS, "absences"
    )
    _require_exact(
        all(
            item["exists"] is False
            and item["symlink"] is False
            and item["observed_before_and_after_audit_body"] is True
            for item in absences
        ),
        True,
        "absence observation boundary",
    )
    _require_exact(retained["scratch"]["inventory_complete"], True, "scratch ledger")
    _require_exact(
        retained["scratch"]["entry_count_including_root"], 8, "scratch count"
    )
    _require_exact(retained["evidence"]["inventory_complete"], True, "evidence ledger")
    _require_exact(
        retained["evidence"]["entry_count_including_root"], 9, "evidence count"
    )
    _require_exact(
        retained["root"]["complete_inventory_entry_count_including_root"],
        641,
        "root count",
    )
    _require_exact(
        retained["root"]["complete_member_ledger_retained"],
        False,
        "root ledger retention boundary",
    )
    _require_exact(
        retained["unbound_control"]["directly_audited"],
        False,
        "unbound-control audit boundary",
    )

    stages = record["stage_accounting"]
    _require_exact(stages["failure_stage"], EXPECTED_STAGE, "stage accounting failure")
    _require_exact(stages["qualification_stages_completed"], False, "Q4 completion")
    execution = stages["execution_classes"]
    _require_exact(execution["apptainer_container_hosted_python"], True, "container")
    _require_exact(execution["attempt002_closure_verifier_started"], True, "verifier")
    _require_exact(execution["attempt002_closure_json_loaded"], False, "closure JSON")
    for name in (
        "cerebras_runtime",
        "compiler",
        "fabric_simulator",
        "focused_pytest",
        "host_only_oracle",
        "inactive_activation_gate",
        "junit_verification",
        "mount_probe",
        "physical_wse3",
        "q4_record_builder",
        "retained_timing",
        "run001_failure_replay",
        "run002_claim_creation",
        "run002_wrapper",
    ):
        _require_exact(execution[name], False, f"execution class {name}")


def validate_closure_record(record: dict[str, Any]) -> None:
    _require_exact(set(record), EXPECTED_TOP_LEVEL_KEYS, "closure top-level keys")
    _require_exact(
        record["artifact_id"],
        "m4-run002-q4-attempt003-attempt002-replay-failure-closure-v1-98b8805b",
        "artifact id",
    )
    _require_exact(record["schema"], EXPECTED_SCHEMA, "schema")
    _require_exact(record["status"], EXPECTED_STATUS, "status")
    _require_exact(record["version"], 1, "version")
    try:
        _verify_terminal_logs(record)
        _verify_custody_and_scope(record)
    except (IndexError, KeyError, TypeError) as error:
        _fail(f"closure structure differs: {error}")
    canonical = _canonical_bytes(record)
    _require_exact(len(canonical), EXPECTED_BYTES, "canonical byte size")
    _require_exact(
        hashlib.sha256(canonical).hexdigest(), EXPECTED_SHA256, "canonical SHA-256"
    )


def load_closure(path: Path = ROOT / CLOSURE_RELATIVE) -> dict[str, Any]:
    if path.name != EXPECTED_NAME:
        _fail("closure basename differs")
    raw = _stable_read(path)
    _require_exact(len(raw), EXPECTED_BYTES, "closure byte size")
    _require_exact(hashlib.sha256(raw).hexdigest(), EXPECTED_SHA256, "closure SHA-256")
    record = strict_json_bytes(raw, "closure")
    validate_closure_record(record)
    return record


def verify(path: Path = ROOT / CLOSURE_RELATIVE) -> dict[str, Any]:
    record = load_closure(path)
    return {
        "attempt002_closure_loaded": False,
        "bytes": EXPECTED_BYTES,
        "failure_class": record["failure"]["failure_class"],
        "failure_stage": record["failure"]["stage"],
        "governance_commit": record["attempt"]["governance_commit"],
        "physical_wse3_executed": False,
        "run002_claim_created": False,
        "schema": "waferqeq.m4-run002-q4-attempt003-failure-closure-verification.v1",
        "sha256": EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": "verified-consumed-terminal-compiler-free-attempt002-replay-isolation-failure",
        "version": 1,
    }


def _require_isolated_cli() -> None:
    if (
        sys.flags.isolated != 1
        or sys.flags.ignore_environment != 1
        or sys.flags.no_user_site != 1
        or sys.flags.dont_write_bytecode != 1
    ):
        _fail(
            "CLI requires exact isolated no-bytecode flags: "
            "isolated=1, ignore_environment=1, no_user_site=1, "
            "dont_write_bytecode=true"
        )
    for name in (
        "PYTHONHOME",
        "PYTHONSTARTUP",
        "PYTHONINSPECT",
        "PYTHONUSERBASE",
    ):
        if name in os.environ:
            _fail(f"Python injection environment variable is forbidden: {name}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify the exact Q4 attempt-003 attempt-002 replay failure closure."
    )
    parser.add_argument("--closure", type=Path, default=ROOT / CLOSURE_RELATIVE)
    arguments = parser.parse_args()
    try:
        _require_isolated_cli()
        result = verify(arguments.closure)
    except (OSError, ClosureVerificationError) as error:
        print(f"VERIFICATION_ERROR: {error}", file=sys.stderr)
        return 1
    print("RESULT_JSON=" + json.dumps(result, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
