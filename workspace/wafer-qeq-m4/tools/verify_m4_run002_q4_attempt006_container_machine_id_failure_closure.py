#!/usr/bin/env python3
"""Verify the exact compiler-free Q4 attempt-006 terminal failure closure."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CLOSURE_RELATIVE = Path(
    "provenance/m4/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
)
EXPECTED_BYTES = 14582
EXPECTED_SHA256 = "38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8"
EXPECTED_G8 = "77131ff68d2aa59c7b2532a6c7e20fc645f5867e"
EXPECTED_G8_TREE = "903743767c5c89b113dac04d3abdcad411bacbc3"
EXPECTED_G7 = "75a03b23d26fa5cbd401eac94be3d6c846bbe579"
EXPECTED_HOST_MACHINE_ID_SHA256 = (
    "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"
)
EXPECTED_SCHEMA = (
    "waferqeq.m4-run002-q4-attempt006-container-machine-id-failure-closure.v1"
)
EXPECTED_STATUS = (
    "consumed-terminal-compiler-free-q4-builder-container-machine-id-failure"
)
RESULT_SCHEMA = (
    "waferqeq.m4-run002-q4-attempt006-container-machine-id-"
    "failure-closure-verification.v1"
)
RESULT_STATUS = (
    "verified-consumed-terminal-compiler-free-q4-builder-container-machine-id-failure"
)
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()
ZERO_STATUS_SHA256 = hashlib.sha256(b"0\n").hexdigest()
ONE_STATUS_SHA256 = hashlib.sha256(b"1\n").hexdigest()
EXPECTED_PROGRAM_STDERR = "ERROR: input must not be empty: /etc/machine-id\n"
EXPECTED_LAUNCHER_BANNER = (
    "\x1b[34m[INFO]\x1b[0m === Calling container-hosted python ===\n"
    "\x1b[34m[INFO]\x1b[0m Using SIF: /home/ubuntu/software/cerebras/sdk/"
    "cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n"
)
EXPECTED_CLAIM_BOUNDARY = (
    "Compiler-free closure of the single consumed Q4 attempt-006 invocation. "
    "It records five successful prior failure-closure replays, successful mount "
    "and home-containment checks, 516 focused tests with JUnit verification, a "
    "successful corrected run-001 replay, successful host-only and inactive-gate "
    "checks, and a terminal Q4-builder rejection because the contained builder "
    "read /etc/machine-id as an empty regular file while the authenticated host "
    "file was 33 bytes. The exact container mount or namespace mechanism that "
    "produced the empty view is not established. This is not a Q4 pass, a run-001 "
    "evidence invalidation, a chemistry or performance result, a compilation "
    "result, a Cerebras simulator or runtime result, a timing result, a run-002 "
    "claim, a wrapper result, or a physical WSE-3 observation."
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
    "schema",
    "stage_accounting",
    "status",
    "successful_prefix",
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
EXPECTED_CONTROL_FLOW = {
    "evidence_collection_reached": False,
    "environment_validation_reached": True,
    "gate_loaded": True,
    "git_identity_loaded": True,
    "machine_id_snapshot_returned": False,
    "q4_candidate_constructed": False,
    "q4_output_write_reached": False,
    "source_input_validation_reached": False,
    "timestamp_obtained": True,
}
EXPECTED_MACHINE_ID_OBSERVATION = {
    "bytes_observed": 0,
    "consistent_read_preconditions_passed": True,
    "empty_input_guard_reached": True,
    "host_identity_equivalence_established": False,
    "path": "/etc/machine-id",
    "regular_non_symlink_precondition_passed": True,
    "sha256": EMPTY_SHA256,
    "snapshot_returned": False,
}
EXPECTED_EXECUTION_CLASSES = {
    "cerebras_runtime": False,
    "compiler": False,
    "fabric_simulator": False,
    "focused_pytest": True,
    "host_only_oracle": True,
    "inactive_activation_gate": True,
    "mount_probe": True,
    "physical_wse3": False,
    "q4_record_builder_started": True,
    "q4_record_created": False,
    "retained_timing": False,
    "run001_failure_replay": True,
    "run002_claim_creation": False,
    "run002_wrapper": False,
    "sdk_container_hosted_python": True,
}
EXPECTED_NOT_REACHED = [
    "q4-output-authentication",
    "builder-result-json-authentication",
    "post-builder-one-shot-state-creation",
    "preserved-prior-state-final-authentication",
    "qualifier-completion-marker",
]
EXPECTED_STAGE_STATUSES = [
    {"expected": 0, "name": "q4-attempt002-failure-replay", "observed": 0},
    {"expected": 0, "name": "q4-attempt003-failure-replay", "observed": 0},
    {"expected": 0, "name": "q4-attempt004-failure-replay", "observed": 0},
    {"expected": 0, "name": "q4-attempt005-failure-replay", "observed": 0},
    {"expected": 0, "name": "bash-syntax", "observed": 0},
    {"expected": 0, "name": "mount-probe", "observed": 0},
    {"expected": 0, "name": "pytest", "observed": 0},
    {"expected": 0, "name": "junit-verify", "observed": 0},
    {"expected": 0, "name": "failure-replay", "observed": 0},
    {"expected": 0, "name": "host-only", "observed": 0},
    {"expected": 1, "name": "inactive-gate", "observed": 1},
]
EXPECTED_REPLAYS = {
    "attempt002": {
        "program_stdout_bytes": 506,
        "program_stdout_sha256": (
            "567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3"
        ),
        "status": 0,
    },
    "attempt003": {
        "program_stdout_bytes": 586,
        "program_stdout_sha256": (
            "39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1"
        ),
        "status": 0,
    },
    "attempt004": {
        "program_stdout_bytes": 679,
        "program_stdout_sha256": (
            "5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966"
        ),
        "status": 0,
    },
    "attempt005": {
        "program_stdout_bytes": 600,
        "program_stdout_sha256": (
            "0959124d8afbd6adfbe7225dd853e12278ae4e20ecc6b57af3bf5c25c85d0515"
        ),
        "status": 0,
    },
    "run001": {
        "program_stdout_bytes": 613,
        "program_stdout_sha256": (
            "60e1b613dfee17842c7de4acabd76fe36a7950de4098d5c968016c1a6bef6692"
        ),
        "status": 0,
    },
}
EXPECTED_PACKAGE_INVENTORY = [
    {
        "bytes": 98146,
        "mode": "0400",
        "name": "m4-run002-q4-build-77131ff6-v7.py",
        "sha256": ("94ed7903d661c8d7f0d9b5f8af2ebf6386bedb4d2154923a9199fe52d6940dd2"),
    },
    {
        "bytes": 111469,
        "mode": "0400",
        "name": "m4-run002-q4-qualify-77131ff6-attempt-006.sh",
        "sha256": ("d8b8899617add2c8d2e46338c64c4a615000165cdd65e02af05d07e9caf9bcaf"),
    },
    {
        "bytes": 26816,
        "mode": "0400",
        "name": "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
        "sha256": ("133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48"),
    },
    {
        "bytes": 17802,
        "mode": "0400",
        "name": "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
        "sha256": ("68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1"),
    },
    {
        "bytes": 18933,
        "mode": "0400",
        "name": "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
        "sha256": ("53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b"),
    },
    {
        "bytes": 29339,
        "mode": "0400",
        "name": "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json",
        "sha256": ("e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a"),
    },
    {
        "bytes": 6400,
        "mode": "0400",
        "name": "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
        "sha256": ("086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e"),
    },
    {
        "bytes": 16408,
        "mode": "0400",
        "name": "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
        "sha256": ("095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0"),
    },
    {
        "bytes": 21189,
        "mode": "0400",
        "name": "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py",
        "sha256": ("8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9"),
    },
    {
        "bytes": 32906,
        "mode": "0400",
        "name": "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py",
        "sha256": ("04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3"),
    },
]


class ClosureVerificationError(ValueError):
    """The closure or verifier invocation violates the frozen contract."""


def _fail(message: str) -> None:
    raise ClosureVerificationError(message)


def _require_exact(actual: object, expected: object, label: str) -> None:
    if type(actual) is not type(expected) or actual != expected:
        _fail(f"{label} differs")


def _reject_float(value: str) -> None:
    _fail(f"floating-point JSON number is forbidden: {value}")


def _reject_constant(value: str) -> None:
    _fail(f"non-finite JSON constant is forbidden: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            _fail(f"duplicate JSON key is forbidden: {key}")
        result[key] = value
    return result


def _metadata_key(value: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        value.st_mode,
        value.st_dev,
        value.st_ino,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _stable_read(path: Path) -> bytes:
    before_lstat = os.lstat(path)
    if stat.S_ISLNK(before_lstat.st_mode) or not stat.S_ISREG(before_lstat.st_mode):
        _fail(f"closure is not a regular non-symlink file: {path}")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        before = os.fstat(descriptor)
        if _metadata_key(before_lstat) != _metadata_key(before):
            _fail("closure changed while opening")
        chunks: list[bytes] = []
        while True:
            block = os.read(descriptor, 65536)
            if not block:
                break
            chunks.append(block)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_lstat = os.lstat(path)
    if _metadata_key(before) != _metadata_key(after):
        _fail("closure changed while reading")
    if _metadata_key(after) != _metadata_key(after_lstat):
        _fail("closure path changed after reading")
    raw = b"".join(chunks)
    if len(raw) != after.st_size:
        _fail("closure read length differs from fstat")
    return raw


def strict_json_bytes(raw: bytes, label: str) -> dict[str, Any]:
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        _fail(f"{label} must have exactly one final LF")
    if b"\r" in raw or b"\0" in raw:
        _fail(f"{label} must be LF-only and NUL-free")
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as error:
        raise ClosureVerificationError(f"{label} is not ASCII") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, TypeError) as error:
        raise ClosureVerificationError(f"{label} is not strict JSON") from error
    if type(value) is not dict:
        _fail(f"{label} top level is not an object")
    canonical = (
        json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("ascii")
    if raw != canonical:
        _fail(f"{label} bytes are not canonical")
    return value


def _validate_terminal_logs(logs: object) -> None:
    if type(logs) is not dict:
        _fail("terminal logs is not an object")
    _require_exact(
        set(logs),
        {
            "launcher_banner",
            "launcher_stderr",
            "program_stderr",
            "program_stdout",
            "qualifier_terminal_message",
            "status",
        },
        "terminal log keys",
    )
    banner = EXPECTED_LAUNCHER_BANNER.encode("utf-8")
    stderr = EXPECTED_PROGRAM_STDERR.encode("utf-8")
    expected_banner = {
        "bytes": len(banner),
        "content_utf8": EXPECTED_LAUNCHER_BANNER,
        "sha256": hashlib.sha256(banner).hexdigest(),
    }
    expected_stderr = {
        "bytes": len(stderr),
        "content_utf8": EXPECTED_PROGRAM_STDERR,
        "mode": "0600",
        "path": "logs/q4-builder.stderr",
        "sha256": hashlib.sha256(stderr).hexdigest(),
    }
    expected_launcher_stderr = {
        "bytes": len(banner + stderr),
        "content_equals_launcher_banner_plus_program_stderr": True,
        "mode": "0600",
        "path": "logs/q4-builder.launcher-stderr",
        "sha256": hashlib.sha256(banner + stderr).hexdigest(),
    }
    _require_exact(logs["launcher_banner"], expected_banner, "launcher banner")
    _require_exact(logs["program_stderr"], expected_stderr, "Q4 builder program stderr")
    _require_exact(
        logs["launcher_stderr"],
        expected_launcher_stderr,
        "Q4 builder launcher stderr",
    )
    _require_exact(
        logs["program_stdout"],
        {
            "bytes": 0,
            "content_utf8": "",
            "mode": "0600",
            "path": "logs/q4-builder.stdout",
            "sha256": EMPTY_SHA256,
        },
        "Q4 builder program stdout",
    )
    _require_exact(
        logs["status"],
        {
            "bytes": 2,
            "content_utf8": "1\n",
            "mode": "0600",
            "path": "logs/q4-builder.exit-status",
            "sha256": ONE_STATUS_SHA256,
            "value": 1,
        },
        "Q4 builder status",
    )
    _require_exact(
        logs["qualifier_terminal_message"],
        {
            "captured_verbatim": False,
            "deterministic_from_frozen_source": (
                "QUALIFICATION_ERROR: q4-builder exited 1; expected 0"
            ),
        },
        "qualifier terminal message",
    )


def validate_closure_record(record: dict[str, Any]) -> None:
    _require_exact(set(record), EXPECTED_TOP_LEVEL_KEYS, "closure top-level keys")
    _require_exact(
        record["artifact_id"],
        "m4-run002-q4-attempt006-container-machine-id-failure-closure-v1-77131ff6",
        "artifact id",
    )
    _require_exact(record["schema"], EXPECTED_SCHEMA, "schema")
    _require_exact(record["status"], EXPECTED_STATUS, "status")
    _require_exact(record["version"], 1, "version")
    _require_exact(record["claim_boundary"], EXPECTED_CLAIM_BOUNDARY, "claim boundary")
    _require_exact(record["authority"], EXPECTED_AUTHORITY, "authority")
    _require_exact(
        record["attempt"],
        {
            "governance_commit": EXPECTED_G8,
            "identifier": "attempt-006",
            "qualification": "Q4",
            "source_branch": "agent/m4-sparse-multicast-v2",
            "source_tree": EXPECTED_G8_TREE,
        },
        "attempt",
    )

    failure = record["failure"]
    if type(failure) is not dict:
        _fail("failure is not an object")
    _require_exact(
        set(failure),
        {
            "builder_control_flow",
            "container_machine_id_observation",
            "exit_status",
            "failure_class",
            "interpretation_boundary",
            "stage",
            "terminal_logs",
        },
        "failure keys",
    )
    _require_exact(
        failure["builder_control_flow"], EXPECTED_CONTROL_FLOW, "builder control flow"
    )
    _require_exact(
        failure["container_machine_id_observation"],
        EXPECTED_MACHINE_ID_OBSERVATION,
        "container machine-id observation",
    )
    _require_exact(
        failure["exit_status"],
        {
            "outer_ssh_process_status": 1,
            "qualifier_expected_stage_value": 0,
            "retained_stage_file": "logs/q4-builder.exit-status",
            "retained_stage_value": 1,
        },
        "failure exit status",
    )
    _require_exact(
        failure["failure_class"],
        "contained-machine-id-empty-input",
        "failure class",
    )
    _require_exact(failure["stage"], "q4-builder", "failure stage")
    interpretation = failure["interpretation_boundary"]
    if type(interpretation) is not dict:
        _fail("interpretation boundary is not an object")
    _require_exact(
        set(interpretation),
        {
            "cause",
            "exact_container_mount_or_namespace_mechanism_established",
            "host_machine_id_invalid_established",
            "qualification_evidence_invalidity_established",
            "simulator_lock_caused_builder_failure",
        },
        "interpretation boundary keys",
    )
    for name in (
        "exact_container_mount_or_namespace_mechanism_established",
        "host_machine_id_invalid_established",
        "qualification_evidence_invalidity_established",
        "simulator_lock_caused_builder_failure",
    ):
        _require_exact(interpretation[name], False, f"interpretation boundary {name}")
    _require_exact(
        interpretation["cause"],
        "The frozen G8 Q4 builder passed repository, output-path, gate-load, "
        "timestamp, and Git-identity checks, then its first environment snapshot "
        "read /etc/machine-id as zero bytes and rejected it before evidence "
        "collection or Q4 construction.",
        "interpretation cause",
    )
    _validate_terminal_logs(failure["terminal_logs"])

    frozen = record["frozen_inputs"]
    if type(frozen) is not dict:
        _fail("frozen inputs is not an object")
    _require_exact(
        set(frozen),
        {"bundle", "host_machine_id", "package", "repository"},
        "frozen input keys",
    )
    _require_exact(
        frozen["bundle"],
        {
            "bytes": 3603010,
            "path": "/home/ubuntu/wafer-qeq-m4-g8-77131ff68d2a.bundle",
            "sha256": (
                "29150ebee53270ab627a2bb2d679b3d235ecc26ad32c45dcc3a6ab56987a1b6a"
            ),
            "sole_ref_commit": EXPECTED_G8,
            "sole_ref_name": "refs/heads/agent/m4-sparse-multicast-v2",
        },
        "bundle",
    )
    _require_exact(
        frozen["host_machine_id"],
        {
            "bytes": 33,
            "path": "/etc/machine-id",
            "sha256": EXPECTED_HOST_MACHINE_ID_SHA256,
        },
        "host machine-id",
    )
    package = frozen["package"]
    if type(package) is not dict:
        _fail("package is not an object")
    _require_exact(
        set(package),
        {"directory", "inventory", "inventory_complete", "member_count"},
        "package keys",
    )
    _require_exact(
        package["directory"],
        {
            "mode": "0700",
            "owner": "ubuntu",
            "path": "/home/ubuntu/wafer-qeq-m4-q4-package-77131ff6-attempt-006",
            "symlink": False,
            "type": "directory",
        },
        "package directory",
    )
    _require_exact(
        package["inventory"], EXPECTED_PACKAGE_INVENTORY, "package inventory"
    )
    _require_exact(
        package["inventory_complete"], True, "package inventory completeness"
    )
    _require_exact(package["member_count"], 10, "package member count")
    _require_exact(
        frozen["repository"],
        {
            "branch": "agent/m4-sparse-multicast-v2",
            "clean_porcelain_v1_after_failure": True,
            "head": EXPECTED_G8,
            "origin": "https://github.com/eyupbasaran/wafer-qeq.git",
            "parent": EXPECTED_G7,
            "staged_builder_equal_to_package_copy": True,
            "tree": EXPECTED_G8_TREE,
        },
        "repository",
    )

    invocation = record["invocation"]
    if type(invocation) is not dict:
        _fail("invocation is not an object")
    _require_exact(
        set(invocation),
        {
            "argv",
            "automatic_retry_performed",
            "builder_argv",
            "invocation_count",
            "outer_ssh_process_status",
            "transport_host",
        },
        "invocation keys",
    )
    _require_exact(invocation["automatic_retry_performed"], False, "automatic retry")
    _require_exact(invocation["invocation_count"], 1, "invocation count")
    _require_exact(invocation["outer_ssh_process_status"], 1, "outer SSH status")
    _require_exact(invocation["transport_host"], "16.171.34.189", "transport host")
    if type(invocation["argv"]) is not list or len(invocation["argv"]) != 13:
        _fail("qualifier argv differs")
    if (
        type(invocation["builder_argv"]) is not list
        or len(invocation["builder_argv"]) != 13
    ):
        _fail("builder argv differs")
    _require_exact(
        invocation["builder_argv"][-2:],
        ["--governance-commit", EXPECTED_G8],
        "builder governance argv",
    )

    observation = record["observation"]
    if type(observation) is not dict:
        _fail("observation is not an object")
    _require_exact(
        set(observation),
        {
            "audit",
            "post_failure_process_census",
            "retained_state",
            "transport_hostname",
            "transport_user",
        },
        "observation keys",
    )
    audit = observation["audit"]
    if type(audit) is not dict:
        _fail("audit is not an object")
    _require_exact(audit["read_only"], True, "audit read-only")
    _require_exact(
        audit["body_completion_marker_observed"], False, "audit completion marker"
    )
    _require_exact(
        audit["builder_evidence_emitted_before_terminal_check"],
        True,
        "audit evidence ordering",
    )
    _require_exact(audit["exit_status"], 97, "audit exit status")
    _require_exact(
        audit["terminal_audit_failure_class"],
        "strict-simulator-lock-custody-mismatch",
        "audit failure class",
    )
    _require_exact(
        observation["post_failure_process_census"]["relevant_process_count"],
        0,
        "post-failure process count",
    )
    retained = observation["retained_state"]
    _require_exact(
        retained,
        {
            "post_builder_one_shot_state_identity_recorded": False,
            "q4_v5_absent": True,
            "root_clean_porcelain_v1": True,
            "run002_claim_absent": True,
            "run002_results_absent": True,
            "simulator_lock_custody_authenticated": False,
            "simulator_lock_exact_lstat_recorded": False,
        },
        "retained state boundary",
    )
    _require_exact(
        observation["transport_hostname"], "ip-172-31-47-234", "transport hostname"
    )
    _require_exact(observation["transport_user"], "ubuntu", "transport user")

    stages = record["stage_accounting"]
    _require_exact(
        stages,
        {
            "execution_classes": EXPECTED_EXECUTION_CLASSES,
            "failure_stage": "q4-builder",
            "not_reached_after_failure": EXPECTED_NOT_REACHED,
            "qualification_stages_completed": False,
        },
        "stage accounting",
    )
    prefix = record["successful_prefix"]
    _require_exact(
        set(prefix),
        {"focused_tests", "replays", "stage_statuses"},
        "successful prefix keys",
    )
    _require_exact(
        prefix["focused_tests"],
        {"junit_verify_exit_status": 0, "pytest_exit_status": 0, "tests": 516},
        "focused tests",
    )
    _require_exact(prefix["replays"], EXPECTED_REPLAYS, "successful replays")
    _require_exact(prefix["stage_statuses"], EXPECTED_STAGE_STATUSES, "stage statuses")


def load_closure(path: Path = ROOT / CLOSURE_RELATIVE) -> dict[str, Any]:
    raw = _stable_read(path)
    if len(raw) != EXPECTED_BYTES:
        _fail("closure byte length differs")
    if hashlib.sha256(raw).hexdigest() != EXPECTED_SHA256:
        _fail("closure SHA-256 differs")
    record = strict_json_bytes(raw, "closure")
    validate_closure_record(record)
    return record


def verify(path: Path = ROOT / CLOSURE_RELATIVE) -> dict[str, Any]:
    record = load_closure(path)
    return {
        "bytes": EXPECTED_BYTES,
        "contained_machine_id_empty_input": True,
        "failure_class": record["failure"]["failure_class"],
        "failure_stage": record["failure"]["stage"],
        "governance_commit": record["attempt"]["governance_commit"],
        "host_machine_id_sha256": EXPECTED_HOST_MACHINE_ID_SHA256,
        "physical_wse3_executed": False,
        "q4_record_created": False,
        "run002_claim_created": False,
        "schema": RESULT_SCHEMA,
        "sha256": EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": RESULT_STATUS,
        "tests_completed": record["successful_prefix"]["focused_tests"]["tests"],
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
            "CLI requires exact isolated no-bytecode flags: isolated=1, "
            "ignore_environment=1, no_user_site=1, dont_write_bytecode=1"
        )
    for name in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONUSERBASE"):
        if name in os.environ:
            _fail(f"Python injection environment variable is forbidden: {name}")


def main() -> int:
    try:
        _require_isolated_cli()
        parser = argparse.ArgumentParser(
            description="Verify the exact Q4 attempt-006 container machine-id failure closure."
        )
        parser.add_argument("--closure", type=Path, default=ROOT / CLOSURE_RELATIVE)
        arguments = parser.parse_args()
        result = verify(arguments.closure)
    except (OSError, ClosureVerificationError) as error:
        print(f"VERIFICATION_ERROR: {error}", file=sys.stderr)
        return 1
    print("RESULT_JSON=" + json.dumps(result, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
