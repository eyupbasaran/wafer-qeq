#!/usr/bin/env python3
"""Offline verifier for the exact Q4 attempt-004 mount-semantics failure closure."""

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
    "provenance/m4/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
)
EXPECTED_NAME = "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
EXPECTED_BYTES = 18933
EXPECTED_SHA256 = "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b"
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ZERO_STATUS_SHA256 = "9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa"
ONE_STATUS_SHA256 = "4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865"
EXPECTED_G6 = "72a56bd5a3769204818ae01c756d0da516e59c04"
EXPECTED_TREE = "e7ac3eb1d16a63fbc6500f384fa2e69435459da1"
EXPECTED_STAGE = "mount-probe"
EXPECTED_FAILURE_CLASS = "container-home-containment-semantics-mismatch"
EXPECTED_STATUS = (
    "consumed-terminal-compiler-free-contained-home-mount-semantics-failure"
)
EXPECTED_SCHEMA = (
    "waferqeq.m4-run002-q4-attempt004-contained-home-mount-failure-closure.v1"
)

EXPECTED_BANNER = (
    "\x1b[34m[INFO]\x1b[0m === Calling container-hosted python ===\n"
    "\x1b[34m[INFO]\x1b[0m Using SIF: "
    "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n"
)
EXPECTED_PROGRAM_STDERR = "ERROR: broad /home/ubuntu mount is present\n"
EXPECTED_QUALIFIER_MESSAGE = "QUALIFICATION_ERROR: mount-probe exited 1; expected 0"

EXPECTED_TOP_LEVEL_KEYS = {
    "artifact_id",
    "attempt",
    "authority",
    "claim_boundary",
    "failure",
    "frozen_inputs",
    "invocation",
    "observation",
    "replays",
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
        "m4-run002-q4-qualify-72a56bd5-attempt-004.sh",
        67511,
        "fea5dcd67f0c54372a0a7a0f6d9a53795d6e28389680f7b1f2161f961a16fe78",
    ),
    (
        "m4-run002-q4-build-72a56bd5-v5.py",
        77740,
        "41d2f830c8e7653959c7465430f0391e61d65711e324677782d7cef925e74f97",
    ),
    (
        "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
        26816,
        "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
    ),
    (
        "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
        6400,
        "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e",
    ),
    (
        "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
        17802,
        "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
    ),
    (
        "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
        16408,
        "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0",
    ),
]
EXPECTED_RECORD_MEMBERS = ["process-census-pre.json"]
EXPECTED_PROBE_RECORD_ABSENCES = [
    "records/mount-probe.json",
    "records/qualified-output-probe.json",
]
EXPECTED_DOWNSTREAM_CALLSITES = [
    "mount-probe-record-persistence",
    "qualified-output-probe-record-persistence",
    "pytest-389-focused-tests",
    "JUnit-verification",
    "run001-failure-replay",
    "host-only-oracle",
    "inactive-activation-gate-check",
    "host-parity-record",
    "post-process-census-record",
    "Q4-record-builder",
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
            43,
            "9f839209ccfdd47cb52e94240e897dc0b65d84a52750b1292199dcbe34716ffe",
            "program stderr",
        ),
        (stdout, 0, EMPTY_SHA256, "program stdout"),
        (status, 2, ONE_STATUS_SHA256, "status"),
        (
            banner + program,
            218,
            "c4fa033737a8ba29be21d118c1a7ca019e7cae5db0484dfdf07f4d5af7be47cf",
            "launcher stderr",
        ),
    ):
        _require_exact(len(value), expected_bytes, f"{label} byte size")
        _require_exact(
            hashlib.sha256(value).hexdigest(), expected_sha, f"{label} SHA-256"
        )
    _require_exact(logs["status"]["value"], 1, "mount-probe status")
    _require_exact(
        logs["launcher_stderr"]["content_equals_launcher_banner_plus_program_stderr"],
        True,
        "launcher stderr construction",
    )
    _require_exact(
        logs["qualifier_terminal_message"],
        EXPECTED_QUALIFIER_MESSAGE,
        "qualifier terminal message",
    )


def _verify_replays(record: dict[str, Any]) -> None:
    replays = record["replays"]
    _require_exact(replays["launcher_banner_shared"], True, "shared replay banner")
    expected = {
        "attempt002": {
            "closure_bytes": 26816,
            "closure_sha256": (
                "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48"
            ),
            "stdout_bytes": 506,
            "stdout_sha256": (
                "567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3"
            ),
            "status": "verified-consumed-terminal-compiler-free-mount-probe-failure",
        },
        "attempt003": {
            "closure_bytes": 17802,
            "closure_sha256": (
                "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1"
            ),
            "stdout_bytes": 586,
            "stdout_sha256": (
                "39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1"
            ),
            "status": (
                "verified-consumed-terminal-compiler-free-"
                "attempt002-replay-isolation-failure"
            ),
        },
    }
    for name, expected_replay in expected.items():
        replay = replays[name]
        _require_exact(
            replay["closure_bytes"], expected_replay["closure_bytes"], f"{name} bytes"
        )
        _require_exact(
            replay["closure_sha256"],
            expected_replay["closure_sha256"],
            f"{name} SHA-256",
        )
        _require_exact(
            replay["program_stdout"]["bytes"],
            expected_replay["stdout_bytes"],
            f"{name} stdout bytes",
        )
        _require_exact(
            replay["program_stdout"]["sha256"],
            expected_replay["stdout_sha256"],
            f"{name} stdout SHA-256",
        )
        _require_exact(
            replay["verification_status"], expected_replay["status"], f"{name} result"
        )
        _require_exact(
            replay["launcher_stderr"],
            {
                "bytes": 175,
                "sha256": (
                    "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e"
                ),
            },
            f"{name} launcher stderr",
        )
        _require_exact(
            replay["program_stderr"],
            {"bytes": 0, "sha256": EMPTY_SHA256},
            f"{name} program stderr",
        )
        _require_exact(
            replay["exit_status"],
            {
                "bytes": 2,
                "content_utf8": "0\n",
                "sha256": ZERO_STATUS_SHA256,
                "value": 0,
            },
            f"{name} exit status",
        )


def _verify_failure_boundary(record: dict[str, Any]) -> None:
    failure = record["failure"]
    _require_exact(failure["failure_class"], EXPECTED_FAILURE_CLASS, "failure class")
    _require_exact(failure["stage"], EXPECTED_STAGE, "failure stage")
    inference = failure["control_flow_inference"]
    _require_exact(
        inference["exact_home_target_mount_present"], True, "home target mount"
    )
    _require_exact(
        inference["probe_records_written"], False, "probe record persistence"
    )
    _require_exact(
        inference["unbound_control_visible_inside_container"],
        False,
        "unbound-control inference",
    )
    for name in (
        "mount_filesystem_observed",
        "mount_options_observed",
        "mount_raw_line_observed",
        "mount_source_observed",
    ):
        _require_exact(inference[name], False, name)
    interpretation = failure["interpretation_boundary"]
    _require_exact(
        interpretation["host_home_exposure_established"],
        False,
        "host-home exposure boundary",
    )
    _require_exact(
        "does not prove the contained-home hypothesis" in record["claim_boundary"],
        True,
        "contained-home nonclaim",
    )
    _require_exact(
        "does not establish that host home content was exposed"
        in record["claim_boundary"],
        True,
        "host-home exposure nonclaim",
    )


def _verify_custody_and_retained_state(record: dict[str, Any]) -> None:
    attempt = record["attempt"]
    _require_exact(attempt["governance_commit"], EXPECTED_G6, "governance commit")
    _require_exact(attempt["source_tree"], EXPECTED_TREE, "source tree")
    _require_exact(record["authority"], EXPECTED_AUTHORITY, "authority")

    inputs = record["frozen_inputs"]
    bundle = inputs["bundle"]
    _require_exact(bundle["bytes"], 3561224, "bundle bytes")
    _require_exact(
        bundle["sha256"],
        "601bd36371510355920214681945cc3816bcf4743a91ba1219d3773469212cac",
        "bundle SHA-256",
    )
    _require_exact(bundle["sole_ref_commit"], EXPECTED_G6, "bundle sole ref")
    package = inputs["package"]
    _require_exact(package["member_count"], 6, "package member count")
    _require_exact(package["inventory_complete"], True, "package inventory scope")
    observed_package = [
        (member["name"], member["bytes"], member["sha256"])
        for member in package["inventory"]
    ]
    _require_exact(observed_package, EXPECTED_PACKAGE_IDENTITIES, "package identities")
    repository = inputs["repository"]
    _require_exact(repository["head"], EXPECTED_G6, "repository head")
    _require_exact(repository["tree"], EXPECTED_TREE, "repository tree")
    _require_exact(
        repository["post_failure_audit_clean_porcelain_v1"], True, "Git cleanliness"
    )

    retained = record["retained_state"]
    evidence = retained["evidence"]
    _require_exact(evidence["inventory_complete"], True, "evidence inventory scope")
    _require_exact(evidence["entry_count_including_root"], 32, "evidence count")
    _require_exact(
        evidence["record_members"], EXPECTED_RECORD_MEMBERS, "record members"
    )
    _require_exact(
        retained["probe_record_absences"],
        EXPECTED_PROBE_RECORD_ABSENCES,
        "probe record absences",
    )
    _require_exact(retained["root"]["git_clean"], True, "retained ROOT cleanliness")
    _require_exact(retained["root"]["head"], EXPECTED_G6, "retained ROOT head")
    _require_exact(retained["root"]["tree"], EXPECTED_TREE, "retained ROOT tree")
    _require_exact(retained["scratch"]["inventory_complete"], True, "scratch ledger")
    _require_exact(
        retained["scratch"]["entry_count_including_root"], 8, "scratch count"
    )
    _require_exact(len(retained["direct_absence_observations"]), 16, "absence count")
    _require_exact(
        len(set(retained["direct_absence_observations"])), 16, "unique absences"
    )
    _require_exact(
        retained["unbound_control"]["control_flow_inference_visible_inside_container"],
        False,
        "retained unbound-control inference",
    )
    _require_exact(
        retained["unbound_control"]["direct_visibility_record_persisted"],
        False,
        "unbound-control record boundary",
    )
    _require_exact(
        record["observation"]["post_failure_process_census"]["relevant_process_count"],
        0,
        "post-failure process count",
    )


def _verify_stage_scope(record: dict[str, Any]) -> None:
    stages = record["stage_accounting"]
    _require_exact(stages["failure_stage"], EXPECTED_STAGE, "stage failure")
    _require_exact(stages["qualification_stages_completed"], False, "Q4 completion")
    _require_exact(
        stages["never_reached_callsites"],
        EXPECTED_DOWNSTREAM_CALLSITES,
        "downstream callsites",
    )
    execution = stages["execution_classes"]
    for name in (
        "attempt002_failure_closure_replay",
        "attempt003_failure_closure_replay",
        "bash_syntax_check",
        "mount_probe_started",
        "sdk_container_hosted_python",
    ):
        _require_exact(execution[name], True, f"execution class {name}")
    for name in (
        "cerebras_runtime",
        "compiler",
        "fabric_simulator",
        "focused_pytest",
        "host_only_oracle",
        "inactive_activation_gate",
        "junit_verification",
        "mount_probe_records_persisted",
        "physical_wse3",
        "q4_record_builder",
        "retained_timing",
        "run001_failure_replay",
        "run002_claim_creation",
        "run002_wrapper",
    ):
        _require_exact(execution[name], False, f"execution class {name}")
    _require_exact(record["invocation"]["invocation_count"], 1, "invocation count")
    _require_exact(
        record["invocation"]["automatic_retry_performed"], False, "automatic retry"
    )


def validate_closure_record(record: dict[str, Any]) -> None:
    _require_exact(set(record), EXPECTED_TOP_LEVEL_KEYS, "closure top-level keys")
    _require_exact(
        record["artifact_id"],
        "m4-run002-q4-attempt004-contained-home-mount-failure-closure-v1-72a56bd5",
        "artifact id",
    )
    _require_exact(record["schema"], EXPECTED_SCHEMA, "schema")
    _require_exact(record["status"], EXPECTED_STATUS, "status")
    _require_exact(record["version"], 1, "version")
    try:
        _verify_terminal_logs(record)
        _verify_replays(record)
        _verify_failure_boundary(record)
        _verify_custody_and_retained_state(record)
        _verify_stage_scope(record)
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
        "bytes": EXPECTED_BYTES,
        "failure_class": record["failure"]["failure_class"],
        "failure_stage": record["failure"]["stage"],
        "governance_commit": record["attempt"]["governance_commit"],
        "host_home_exposure_established": False,
        "mount_probe_exit_status": 1,
        "physical_wse3_executed": False,
        "run002_claim_created": False,
        "schema": (
            "waferqeq.m4-run002-q4-attempt004-contained-home-mount-"
            "failure-closure-verification.v1"
        ),
        "sha256": EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": (
            "verified-consumed-terminal-compiler-free-contained-home-"
            "mount-semantics-failure"
        ),
        "unbound_control_visibility_directly_recorded": False,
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
        description="Verify the exact Q4 attempt-004 mount-semantics failure closure."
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
