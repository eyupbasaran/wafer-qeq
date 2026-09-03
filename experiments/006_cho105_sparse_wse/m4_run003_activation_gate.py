#!/usr/bin/env python3
"""Fail-closed activation gate for the prospective M4 Run003 campaign.

This module is governance-only.  It reads authenticated files and Git objects;
it never imports the Cerebras SDK, invokes a compiler/runtime, opens a timing
endpoint, or executes the historical Attempt004 verifier.
"""

from __future__ import annotations

import argparse
import copy
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tarfile
from typing import Any, Protocol, Sequence


class M4Run003ActivationError(ValueError):
    """Raised when any activation-gate predicate fails."""


SCHEMA = "waferqeq.m4-sparse-multicast-amendment-4-freeze"
INACTIVE_STATUS = "owner-review-pending-inactive"
ACTIVE_STATUS = "active-owner-authorized"
Q_SCHEMA = "waferqeq.m4-sparse-multicast-run003-preactivation"
Q_STATUS = "compiler-free-run003-preactivation-passed"
RESULT_SCHEMA = "waferqeq.m4-sparse-multicast-run003-activation-gate-result"
ACTIVATION_DATE_UTC = "2026-09-03"

CAMPAIGN_ID = "m4-v2-run-003"
BRANCH = "agent/m4-sparse-multicast-v2"
SOURCE_COMMIT = "0090e7e9ee160f5043a8736be4e5d71e0b3ed7cc"
SOURCE_TREE = "14effb7865dc80c1912ac680e54fe5f66e9c461b"
SOURCE_PARENT = "0cd4f62da6f207b18277af65913c65fb2d396487"

INACTIVE_RECEIPT_BYTES = 7557
INACTIVE_RECEIPT_SHA256 = (
    "54b1a973e3f073ef6bec85065d37fb263362549c9a029d66d3445c9eb687ed5e"
)
INACTIVE_RECEIPT_GIT_BLOB = "31ee6e7cb9861117c7461859cab0612fa08233ec"

EXPECTED_HOSTNAME = "ip-172-31-47-234"
EXPECTED_MACHINE_ID_SHA256 = (
    "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"
)
SDK_ARTIFACT_PATH = (
    "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
SDK_ARTIFACT_SHA256 = (
    "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
)
CS_PYTHON_SHA256 = "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
CSLC_SHA256 = "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
SDK_DEBUG_SHELL_SHA256 = (
    "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
)

RECEIPT_RELATIVE = (
    "provenance/protocol_freezes/m4_sparse_multicast_amendment_4_freeze_v1.json"
)
INACTIVE_FIXTURE_RELATIVE = (
    "tests/fixtures/m4_sparse_multicast_amendment_4_freeze_inactive_v1.json"
)
AMENDMENT_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_4.md"
)
AUDITOR_RELATIVE = "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py"
SYMBOL_FIXTURE_RELATIVE = (
    "tests/fixtures/m4_compiled_task_symbols_gate_e_r2_rank0_v1.json"
)
PRIOR_RECEIPT_RELATIVE = (
    "provenance/protocol_freezes/m4_sparse_multicast_run002_activation_repair_v1.json"
)
GATE_RELATIVE = "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py"
WRAPPER_RELATIVE = (
    "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run003.sh"
)
QUALIFICATION_RELATIVE = (
    "provenance/qualifications/m4_sparse_multicast_run003_preactivation_v1.json"
)
PREACTIVATION_RELATIVE = QUALIFICATION_RELATIVE
GATE_E_RELATIVE = (
    "evidence/gate-e/campaign-v4/"
    "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
)

ATTEMPT004_CLOSURE_NAME = (
    "m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json"
)
ATTEMPT004_VERIFIER_NAME = (
    "verify_m4_run002_g16_science_attempt004_failure_closure_v1.py"
)
ATTEMPT004_ARCHIVE_NAME = "m4-run002-g16-science-attempt004-evidence-v2.tar.gz"

SOURCE_CHANGED_PATHS = frozenset(
    {
        AMENDMENT_RELATIVE,
        AUDITOR_RELATIVE,
        SYMBOL_FIXTURE_RELATIVE,
        "tests/test_experiment006_m4_compile_audit.py",
        "tests/test_experiment006_m4_preregistration_amendment_4.py",
    }
)
G_STAGE_PATHS = frozenset(
    {
        RECEIPT_RELATIVE,
        INACTIVE_FIXTURE_RELATIVE,
        GATE_RELATIVE,
        WRAPPER_RELATIVE,
        "tests/test_experiment006_m4_amendment_4_inactive_receipt.py",
        "tests/test_experiment006_m4_run003_activation_gate.py",
        "tests/test_experiment006_m4_run003_wrapper.py",
        "tests/test_experiment006_m4_run003_post_activation_focused_suite.py",
    }
)
EXPECTED_FOCUSED_MODULES = (
    "tests/test_experiment016_compiler_facts_v2.py",
    "tests/test_experiment006_m4_sparse_multicast.py",
    "tests/test_experiment006_m4_device_contract.py",
    "tests/test_experiment006_m4_csl_source.py",
    "tests/test_experiment006_m4_runner.py",
    "tests/test_experiment006_m4_wrapper.py",
    "tests/test_experiment006_m4_compile_audit.py",
    "tests/test_experiment006_m4_preregistration_amendment_1.py",
    "tests/test_experiment006_m4_preregistration_amendment_2.py",
    "tests/test_experiment006_m4_activation_gate.py",
    "tests/test_experiment006_m4_run001_failure_closure.py",
    "tests/test_experiment006_m4_preregistration_amendment_3.py",
    "tests/test_experiment006_m4_run002_activation_gate.py",
    "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
    "tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py",
    "tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py",
    "tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py",
    "tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py",
    "tests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py",
    "tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py",
    "tests/test_experiment006_m4_run002_wrapper.py",
    "tests/test_experiment006_m4_preregistration_amendment_4.py",
    "tests/test_experiment006_m4_amendment_4_inactive_receipt.py",
    "tests/test_experiment006_m4_run003_activation_gate.py",
    "tests/test_experiment006_m4_run003_wrapper.py",
)
FOCUSED_TEST_MODULES = EXPECTED_FOCUSED_MODULES
EXPECTED_FOCUSED_TEST_COUNT = 667

EXPECTED_PROCESS_PATTERN_CLASSES = (
    "run003-wrapper",
    "run002-wrapper",
    "legacy-m4-wrapper",
    "run003-activation-gate",
    "run002-activation-gate",
    "m4-runner",
    "cslc",
    "cs-python",
    "sdk-debug-shell",
    "cerebras-sdk-sif",
    "cerebras-simulator",
    "apptainer",
)
EXPECTED_PROCESS_PATTERNS = (
    {"class": "run003-wrapper", "pattern": "commands_m4_sparse_multicast_run003.sh"},
    {"class": "run002-wrapper", "pattern": "commands_m4_sparse_multicast_run002.sh"},
    {"class": "legacy-m4-wrapper", "pattern": "commands_m4_sparse_multicast.sh"},
    {"class": "run003-activation-gate", "pattern": "m4_run003_activation_gate.py"},
    {"class": "run002-activation-gate", "pattern": "m4_run002_activation_gate.py"},
    {"class": "m4-runner", "pattern": "run_m4_sparse_multicast.py"},
    {"class": "cslc", "pattern": "(^|[[:space:]/])cslc([[:space:]]|$)"},
    {"class": "cs-python", "pattern": "(^|[[:space:]/])cs_python([[:space:]]|$)"},
    {
        "class": "sdk-debug-shell",
        "pattern": "(^|[[:space:]/])sdk_debug_shell([[:space:]]|$)",
    },
    {"class": "cerebras-sdk-sif", "pattern": "sdk-cbcore-[^[:space:]]*[.]sif"},
    {
        "class": "cerebras-simulator",
        "pattern": "(^|[[:space:]/])(cs_sim|simfab|fabric_simulator)([[:space:]]|$)",
    },
    {"class": "apptainer", "pattern": "(^|[[:space:]/])apptainer([[:space:]]|$)"},
)

ACTIVE_TRUE_AUTHORITY_KEYS = frozenset(
    {
        "owner_review_completed",
        "procedural_repair_bytes_frozen",
        "network_authorized",
        "compile_authorized",
        "execution_authorized",
        "materialization_authorized",
        "fabric_simulator_execution_authorized",
        "retained_timing_authorized",
        "outcome_access_authorized",
    }
)
ACTIVE_OWNER_APPROVAL = {
    "source": "explicit repository-owner instruction in the active Codex task",
    "approved_scope": (
        "one fresh run-003 connection and wrapper invocation; one fresh V2 "
        "compile and exact corrected audit; timer-free P,S; conditional retained "
        "P,S,S,P; no retry, cleanup, overwrite, scope expansion, or physical WSE-3"
    ),
    "manual_connection_processes_maximum": 1,
    "wrapper_invocations_maximum": 1,
    "automatic_retry_authorized": False,
    "within_attempt_retry_authorized": False,
    "cleanup_authorized": False,
    "overwrite_authorized": False,
    "scope_expansion_authorized": False,
    "physical_wse3_execution_authorized": False,
}
EXPECTED_OWNER_APPROVAL = ACTIVE_OWNER_APPROVAL
EXPECTED_AUTHORIZED_HOST = {
    "ssh_target": "ubuntu@13.60.31.131",
    "hostname": EXPECTED_HOSTNAME,
    "machine_id_sha256": EXPECTED_MACHINE_ID_SHA256,
}
ACTIVE_CLAIM_BOUNDARY = (
    "Authorizes only the exact one-shot Fabric Simulator run-003 sequence on the "
    "qualified host; no retry, cleanup, overwrite, scope expansion, or physical "
    "WSE-3 execution is authorized."
)
Q_CLAIM_BOUNDARY = (
    "Compiler-free qualification of prospective run-003 governance only; no "
    "compile, materialization, simulator/runtime execution, timing, scientific "
    "outcome, or physical WSE-3 observation."
)
ACTIVE_NONCLAIMS = {
    "attempt004_exact_elf_passes_corrected_audit": False,
    "compiler_executed_under_this_receipt": False,
    "network_authorized": True,
    "physical_wse3_executed_under_this_receipt": False,
    "run003_authorized": True,
    "run003_ready": True,
    "scientific_outcome_observed_under_this_receipt": False,
    "timing_observed_under_this_receipt": False,
}
Q_OBSERVATIONS = {
    "compiler_executed": False,
    "compiled_tree_audit_executed": False,
    "materialization_executed": False,
    "fabric_simulator_executed": False,
    "timer_free_qualification_executed": False,
    "retained_timing_executed": False,
    "chemistry_outcome_observed": False,
    "performance_outcome_observed": False,
    "physical_wse3_executed": False,
}
EXPECTED_GATE_E_REGRESSION = {
    "authenticated_program_elfs_checked": 630,
    "corrected_seven_task_assertions_checked": 4410,
    "corrected_assertions_failed": 0,
    "historical_r2_selector_failures": "105/105",
    "attempt004_exact_elf_directly_rechecked": False,
}
EXPECTED_HOST_ORACLE = {
    "status": "oracle-ready",
    "schedule_fingerprint_sha256": (
        "8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3"
    ),
    "expected_ap_sha256": (
        "f37839228fe44dc2a8f11c92a84ee8c837b37e2f0d27c58e82d9b1a223e84b35"
    ),
    "payload_word_hops": {"P": 21840, "S": 12576},
    "physical_send_operations": {"P": 2100, "S": 2017},
}
EXPECTED_ATTEMPT004_TERMINAL_QUALIFICATION = {
    "status": (
        "closed-postclaim-postcompile-compiled-tree-audit-symbol-selector-"
        "failure-no-scientific-result"
    ),
    "closure_rehashed": True,
    "verifier_rehashed_not_executed": True,
    "archive_rehashed_and_internally_verified": True,
    "claim_reuse_allowed": False,
    "compiled_tree_reuse_allowed": False,
    "artifact_promotion_allowed": False,
    "exact_attempt004_elf_directly_rechecked": False,
}
EXPECTED_SDK_INVENTORY = {
    "sdk_directory": "/home/ubuntu/software/cerebras/sdk/cs_sdk",
    "sdk_directory_regular_non_symlink": True,
    "inventory_exactly_one_sif": True,
    "unexpected_inventory_entries": [],
    "artifact": {
        "path": SDK_ARTIFACT_PATH,
        "sha256": SDK_ARTIFACT_SHA256,
        "regular_non_symlink": True,
    },
    "launchers": {
        "cs_python": CS_PYTHON_SHA256,
        "cslc": CSLC_SHA256,
        "sdk_debug_shell": SDK_DEBUG_SHELL_SHA256,
    },
}
EXPECTED_CONTAINER_ISOLATION = {
    "schema": "waferqeq.m4-run003-container-isolation-qualification-v1",
    "launcher": "/usr/bin/env -i",
    "repository_root_pwd_bind": {"mode": "rw", "mountinfo_exact_target": True},
    "contained_home": {
        "classification": "containall-private-home",
        "path": "/home/ubuntu",
        "filesystem_type": "tmpfs",
        "mountinfo_exact_target": True,
        "host_home_exposed": False,
        "unbound_host_home_control_visible": False,
    },
    "readonly_binds": [
        "external-run001-archive",
        "run001-claim",
        "run002-claim",
        "attempt004-failure-closure",
        "attempt004-failure-verifier",
        "attempt004-terminal-archive",
        "frozen-sdk-directory",
    ],
    "explicit_bind_allowlist_exact": True,
    "host_home_root_bind_present": False,
    "write_open_denied_for_all_readonly_binds": True,
}
EXPECTED_READONLY_BIND_WRITE_DENIALS = tuple(
    {
        "path_role": role,
        "mode": "ro",
        "mountinfo_exact_target": True,
        "write_open_rejected": True,
        "write_open_errno": {"name": errno_name, "number": errno_number},
    }
    for role, errno_name, errno_number in (
        ("external-run001-archive", "EACCES", 13),
        ("run001-claim", "EACCES", 13),
        ("run002-claim", "EACCES", 13),
        ("attempt004-failure-closure", "EACCES", 13),
        ("attempt004-failure-verifier", "EACCES", 13),
        ("attempt004-terminal-archive", "EACCES", 13),
        ("frozen-sdk-directory", "EROFS", 30),
    )
)
POINT_IN_TIME_SCOPE = (
    "Read-only point-in-time observation on the authorized host; not a global "
    "or future-state proof."
)


@dataclass(frozen=True)
class Snapshot:
    path: Path
    data: bytes
    sha256: str
    size: int
    mode: int
    nlink: int


def _metadata_key(value: os.stat_result) -> tuple[int, ...]:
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


def _snapshot(path: Path, *, label: str) -> Snapshot:
    """Read a regular single-link file once without following the final symlink."""

    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise M4Run003ActivationError(f"cannot open {label}: {path}") from exc
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise M4Run003ActivationError(
                f"{label} is not a single-link regular non-symlink file"
            )
        chunks: list[bytes] = []
        while True:
            block = os.read(descriptor, 1024 * 1024)
            if not block:
                break
            chunks.append(block)
        after = os.fstat(descriptor)
        data = b"".join(chunks)
        if _metadata_key(before) != _metadata_key(after) or len(data) != before.st_size:
            raise M4Run003ActivationError(f"{label} changed while read")
    finally:
        os.close(descriptor)
    return Snapshot(
        path=path.absolute(),
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
        mode=before.st_mode,
        nlink=before.st_nlink,
    )


def _reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise M4Run003ActivationError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise M4Run003ActivationError(f"non-finite JSON constant: {value}")


def _strict_json(
    snapshot: Snapshot,
    *,
    label: str,
    canonical: bool,
) -> dict[str, Any]:
    try:
        text = snapshot.data.decode("ascii" if canonical else "utf-8", errors="strict")
        value = json.loads(
            text,
            object_pairs_hook=_reject_duplicates,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise M4Run003ActivationError(f"{label} is not strict JSON") from exc
    if type(value) is not dict:
        raise M4Run003ActivationError(f"{label} root is not an object")
    if canonical:
        encoded = (
            json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
            + "\n"
        ).encode("ascii")
        if snapshot.data != encoded:
            raise M4Run003ActivationError(f"{label} is not canonical JSON")
    return value


def _typed_equal(left: object, right: object) -> bool:
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        left_dict = left
        right_dict = right
        return left_dict.keys() == right_dict.keys() and all(
            _typed_equal(left_dict[key], right_dict[key]) for key in right_dict
        )
    if type(left) is list:
        left_list = left
        right_list = right
        return len(left_list) == len(right_list) and all(
            _typed_equal(a, b)
            for a, b in zip(left_list, right_list, strict=True)
        )
    return left == right


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise M4Run003ActivationError(message)


def _is_digest(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _is_commit(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def _file_binding(snapshot: Snapshot, relative: str) -> dict[str, object]:
    return {"path": relative, "bytes": snapshot.size, "sha256": snapshot.sha256}


def _verify_binding(
    snapshot: Snapshot,
    expected: object,
    *,
    relative: str,
    label: str,
) -> None:
    _require(
        _typed_equal(_file_binding(snapshot, relative), expected),
        f"{label} identity differs",
    )


def _load_inactive_fixture(snapshot: Snapshot) -> dict[str, Any]:
    _require(snapshot.size == INACTIVE_RECEIPT_BYTES, "inactive fixture size differs")
    _require(
        snapshot.sha256 == INACTIVE_RECEIPT_SHA256,
        "inactive fixture SHA-256 differs",
    )
    record = _strict_json(snapshot, label="inactive Amendment-4 fixture", canonical=True)
    _require(record.get("schema") == SCHEMA, "inactive fixture schema differs")
    _require(
        type(record.get("version")) is int and record["version"] == 1,
        "inactive fixture version differs",
    )
    _require(record.get("status") == INACTIVE_STATUS, "inactive fixture status differs")
    _require(record.get("freeze_date_utc") is None, "inactive freeze date is not null")
    _require(record.get("owner_approval") is None, "inactive owner approval is not null")
    authority = record.get("authority")
    _require(type(authority) is dict, "inactive authority is not an object")
    _require(
        authority and all(type(value) is bool and value is False for value in authority.values()),
        "inactive authority is not exactly false",
    )
    bindings = record.get("bindings")
    _require(type(bindings) is dict, "inactive bindings are not an object")
    _require(bindings.get("amendment_source_commit") == SOURCE_COMMIT, "source commit differs")
    _require(bindings.get("amendment_source_tree") == SOURCE_TREE, "source tree differs")
    for key in (
        "run003_governance_commit",
        "qualification_custody_commit",
        "activation_parent_commit",
    ):
        _require(bindings.get(key) is None, f"inactive commit is not null: {key}")
    for key, path in (
        ("run003_activation_gate", GATE_RELATIVE),
        ("run003_wrapper", WRAPPER_RELATIVE),
        ("run003_preactivation_qualification", QUALIFICATION_RELATIVE),
    ):
        _require(
            _typed_equal(
                bindings.get(key),
                {"path": path, "bytes": None, "sha256": None},
            ),
            f"inactive future binding differs: {key}",
        )
    scope = record.get("execution_scope")
    _require(type(scope) is dict, "inactive execution scope is not an object")
    _require(scope.get("status") == "proposal-only-not-authority", "inactive scope leaks authority")
    _require(scope.get("authorized_host") is None, "inactive host is not null")
    _require(scope.get("attempt004_artifacts_promotable") is False, "Attempt004 promotion is allowed")
    _require(
        scope.get("attempt004_claim_or_compiled_tree_salvage_allowed") is False,
        "Attempt004 salvage is allowed",
    )
    _require(scope.get("retained", {}).get("conditionally_authorized") is False, "inactive retained work is authorized")
    _require(
        record.get("terminal_predecessor", {}).get("claim_or_compiled_tree_reuse_allowed")
        is False,
        "terminal predecessor permits reuse",
    )
    nonclaims = record.get("nonclaims")
    _require(
        type(nonclaims) is dict
        and nonclaims
        and all(type(value) is bool and value is False for value in nonclaims.values()),
        "inactive nonclaims differ",
    )
    return record


def _active_authority(inactive: dict[str, Any]) -> dict[str, bool]:
    authority = {key: False for key in inactive["authority"]}
    for key in ACTIVE_TRUE_AUTHORITY_KEYS:
        _require(key in authority, f"inactive authority lacks active key: {key}")
        authority[key] = True
    return authority


def _validate_host(value: object) -> dict[str, str]:
    _require(type(value) is dict, "authorized host is not an object")
    expected_keys = {"ssh_target", "hostname", "machine_id_sha256"}
    _require(set(value) == expected_keys, "authorized host keys differ")
    _require(_typed_equal(value, EXPECTED_AUTHORIZED_HOST), "authorized host differs")
    return value


def _active_scope(inactive: dict[str, Any], host: dict[str, str]) -> dict[str, Any]:
    scope = copy.deepcopy(inactive["execution_scope"])
    scope["status"] = "active-owner-authorized"
    scope["authorized_host"] = host
    scope["retained"]["conditionally_authorized"] = True
    return scope


def _active_nonclaims(inactive: dict[str, Any]) -> dict[str, bool]:
    result = copy.deepcopy(inactive["nonclaims"])
    result["network_authorized"] = True
    result["run003_authorized"] = True
    result["run003_ready"] = True
    _require(_typed_equal(result, ACTIVE_NONCLAIMS), "active nonclaim template differs")
    return result


def _validate_active_file_binding(value: object, *, path: str, label: str) -> None:
    _require(type(value) is dict and set(value) == {"path", "bytes", "sha256"}, f"{label} keys differ")
    _require(value.get("path") == path, f"{label} path differs")
    _require(type(value.get("bytes")) is int and value["bytes"] > 0, f"{label} byte length differs")
    _require(_is_digest(value.get("sha256")), f"{label} digest differs")


def _validate_receipt_shape(
    record: dict[str, Any],
    inactive: dict[str, Any],
) -> tuple[str, dict[str, Any] | None]:
    base_keys = set(inactive)
    _require(record.get("schema") == SCHEMA, "activation receipt schema differs")
    _require(type(record.get("version")) is int and record["version"] == 1, "activation receipt version differs")
    status_value = record.get("status")
    _require(status_value in {INACTIVE_STATUS, ACTIVE_STATUS}, "activation receipt status differs")

    if status_value == INACTIVE_STATUS:
        _require(set(record) == base_keys, "inactive receipt keys differ")
        _require(_typed_equal(record, inactive), "live inactive receipt differs from immutable fixture")
        return INACTIVE_STATUS, None

    _require(
        set(record) == base_keys | {"historical_inactive_amendment4"},
        "active receipt keys differ",
    )
    _require(
        _typed_equal(record.get("activation_requirements"), inactive["activation_requirements"]),
        "activation requirements differ",
    )
    _require(
        _typed_equal(record.get("terminal_predecessor"), inactive["terminal_predecessor"]),
        "terminal predecessor differs",
    )
    _require(
        _typed_equal(record.get("authority"), _active_authority(inactive)),
        "active authority differs",
    )
    _require(
        _typed_equal(record.get("owner_approval"), ACTIVE_OWNER_APPROVAL),
        "active owner approval differs",
    )
    _require(record.get("claim_boundary") == ACTIVE_CLAIM_BOUNDARY, "active claim boundary differs")
    freeze_date = record.get("freeze_date_utc")
    _require(
        freeze_date == ACTIVATION_DATE_UTC,
        "active freeze date differs",
    )
    host = _validate_host(record.get("execution_scope", {}).get("authorized_host"))
    _require(
        _typed_equal(record.get("execution_scope"), _active_scope(inactive, host)),
        "active execution scope differs",
    )
    _require(
        _typed_equal(record.get("nonclaims"), _active_nonclaims(inactive)),
        "active nonclaims differ",
    )

    bindings = record.get("bindings")
    inactive_bindings = inactive["bindings"]
    _require(type(bindings) is dict and set(bindings) == set(inactive_bindings), "active binding keys differ")
    dynamic = {
        "run003_activation_gate",
        "run003_wrapper",
        "run003_preactivation_qualification",
        "run003_governance_commit",
        "qualification_custody_commit",
        "activation_parent_commit",
    }
    for key in set(inactive_bindings) - dynamic:
        _require(_typed_equal(bindings.get(key), inactive_bindings[key]), f"stable receipt binding differs: {key}")
    _validate_active_file_binding(bindings.get("run003_activation_gate"), path=GATE_RELATIVE, label="run003 gate binding")
    _validate_active_file_binding(bindings.get("run003_wrapper"), path=WRAPPER_RELATIVE, label="run003 wrapper binding")
    _validate_active_file_binding(
        bindings.get("run003_preactivation_qualification"),
        path=QUALIFICATION_RELATIVE,
        label="run003 qualification binding",
    )
    for key in (
        "run003_governance_commit",
        "qualification_custody_commit",
        "activation_parent_commit",
    ):
        _require(_is_commit(bindings.get(key)), f"active commit binding differs: {key}")
    _require(
        bindings["qualification_custody_commit"] == bindings["activation_parent_commit"],
        "activation parent is not the qualification custody commit",
    )

    historical = record.get("historical_inactive_amendment4")
    expected_historical = {
        "path": INACTIVE_FIXTURE_RELATIVE,
        "bytes": INACTIVE_RECEIPT_BYTES,
        "sha256": INACTIVE_RECEIPT_SHA256,
        "git_blob_oid": INACTIVE_RECEIPT_GIT_BLOB,
        "source_commit": bindings["run003_governance_commit"],
        "record": inactive,
    }
    _require(_typed_equal(historical, expected_historical), "historical inactive receipt differs")
    return ACTIVE_STATUS, host


def _validate_attempt004_closure(record: dict[str, Any]) -> None:
    _require(
        record.get("status")
        == "closed-postclaim-postcompile-compiled-tree-audit-symbol-selector-failure-no-scientific-result",
        "Attempt004 closure status differs",
    )
    attempt = record.get("attempt", {})
    _require(attempt.get("number") == 4, "Attempt004 number differs")
    _require(attempt.get("connection_processes_started") == 1, "Attempt004 connection ledger differs")
    _require(attempt.get("wrapper_invocations") == 1, "Attempt004 wrapper ledger differs")
    _require(attempt.get("automatic_retry_performed") is False, "Attempt004 automatic retry differs")
    _require(attempt.get("retry_performed_within_attempt") is False, "Attempt004 within-attempt retry differs")
    passed = record.get("passed_boundaries", {})
    _require(passed.get("campaign_id") == "m4-v2-run-002", "Attempt004 campaign differs")
    _require(passed.get("claim_created") is True, "Attempt004 claim ledger differs")
    _require(passed.get("cslc_invocations") == 1, "Attempt004 compiler ledger differs")
    _require(passed.get("cslc_arch") == "wse3", "Attempt004 compiler architecture differs")
    _require(passed.get("compilation_reported_success") is True, "Attempt004 compilation ledger differs")
    authority = record.get("authority", {})
    for key in (
        "attempt004_transport_authority_consumed",
        "one_shot_science_campaign_consumed",
        "machine_global_run002_claim_consumed",
    ):
        _require(authority.get(key) is True, f"Attempt004 consumed authority differs: {key}")
    for key in (
        "automatic_retry_authorized",
        "retry_within_attempt_authorized",
        "subsequent_manual_retry_authorized",
        "cleanup_authorized",
    ):
        _require(authority.get(key) is False, f"Attempt004 closure leaks authority: {key}")
    boundary = record.get("execution_boundary", {})
    _require(boundary.get("compiler_executed") is True, "Attempt004 compile boundary differs")
    _require(boundary.get("compiled_tree_audit_passed") is False, "Attempt004 audit boundary differs")
    for key in (
        "materialization_executed",
        "fabric_simulator_executed",
        "qualification_executed",
        "retained_timing_executed",
        "scientific_entrypoints_executed",
        "performance_outcome_observed",
        "chemistry_outcome_observed",
        "physical_wse3_executed",
        "scientific_result_exists",
    ):
        _require(boundary.get(key) is False, f"Attempt004 downstream boundary differs: {key}")
    rank0 = record.get("failure", {}).get("rank0_elf_inventory_identity", {})
    _require(rank0.get("bytes_present_in_local_curated_archive") is False, "Attempt004 ELF is falsely claimed local")
    _require(
        record.get("offline_diagnosis", {}).get("attempt004_exact_elf_directly_rechecked")
        is False,
        "Attempt004 exact ELF is falsely claimed rechecked",
    )


def _safe_tar_member(name: str) -> bool:
    path = PurePosixPath(name)
    return (
        bool(name)
        and not path.is_absolute()
        and ".." not in path.parts
        and path.as_posix() == name
    )


def _validate_attempt004_archive_bytes(payload: bytes) -> dict[str, bytes]:
    try:
        archive = tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz")
    except tarfile.TarError as exc:
        raise M4Run003ActivationError("Attempt004 evidence is not a valid gzip tar") from exc
    with archive:
        members = archive.getmembers()
        _require(len(members) == 42, "Attempt004 archive member count differs")
        names = [member.name for member in members]
        _require(len(names) == len(set(names)), "Attempt004 archive has duplicate paths")
        contents: dict[str, bytes] = {}
        modes: dict[str, int] = {}
        for member in members:
            _require(_safe_tar_member(member.name), "Attempt004 archive path is unsafe")
            _require(member.isfile() and not member.issym() and not member.islnk(), "Attempt004 archive member type is unsafe")
            _require(member.uid == 0 and member.gid == 0 and not member.pax_headers, "Attempt004 archive metadata differs")
            extracted = archive.extractfile(member)
            _require(extracted is not None, "Attempt004 archive member is unreadable")
            contents[member.name] = extracted.read()
            modes[member.name] = member.mode
    _require("transport/evidence-members.json" in contents, "Attempt004 archive manifest is missing")
    manifest_snapshot = Snapshot(
        path=Path("transport/evidence-members.json"),
        data=contents["transport/evidence-members.json"],
        sha256=hashlib.sha256(contents["transport/evidence-members.json"]).hexdigest(),
        size=len(contents["transport/evidence-members.json"]),
        mode=stat.S_IFREG,
        nlink=1,
    )
    manifest = _strict_json(manifest_snapshot, label="Attempt004 evidence manifest", canonical=False)
    records = manifest.get("members")
    _require(type(records) is list and len(records) == 41, "Attempt004 evidence manifest count differs")
    expected_names = sorted(set(contents) - {"transport/evidence-members.json"})
    _require([item.get("path") for item in records if type(item) is dict] == expected_names, "Attempt004 evidence manifest paths differ")
    for item in records:
        _require(type(item) is dict and set(item) == {"path", "bytes", "sha256", "mode"}, "Attempt004 evidence manifest record differs")
        name = item["path"]
        member_payload = contents[name]
        _require(item["bytes"] == len(member_payload), "Attempt004 evidence member length differs")
        _require(item["sha256"] == hashlib.sha256(member_payload).hexdigest(), "Attempt004 evidence member digest differs")
        _require(int(item["mode"], 8) == modes[name], "Attempt004 evidence member mode differs")
    required = {
        "transport/status.json",
        "transport/wrapper-status.txt",
        "campaign/logs/compile.log",
        "campaign/logs/compile-audit.log",
        "transport/campaign-inventory.jsonl",
    }
    _require(required <= set(contents), "Attempt004 terminal evidence members are missing")
    return contents


def _validate_attempt004_archive_semantics(contents: dict[str, bytes]) -> None:
    status_snapshot = Snapshot(
        path=Path("transport/status.json"),
        data=contents["transport/status.json"],
        sha256=hashlib.sha256(contents["transport/status.json"]).hexdigest(),
        size=len(contents["transport/status.json"]),
        mode=stat.S_IFREG,
        nlink=1,
    )
    status_record = _strict_json(status_snapshot, label="Attempt004 transport status", canonical=False)
    _require(status_record.get("connections_this_attempt") == 1, "Attempt004 archive connection ledger differs")
    _require(status_record.get("wrapper_exit_status") == 2, "Attempt004 archive wrapper status differs")
    _require(status_record.get("transport_postvalidation_status") == 0, "Attempt004 archive transport status differs")
    _require(status_record.get("campaign_namespace_preserved_remote") is True, "Attempt004 preservation ledger differs")
    for key in ("retry_performed", "automatic_retry_performed", "retry_performed_within_attempt"):
        _require(status_record.get(key) is False, f"Attempt004 archive retry ledger differs: {key}")
    wrapper_status = contents["transport/wrapper-status.txt"].decode("utf-8", errors="strict")
    _require("wrapper_exit_status=2\n" in wrapper_status, "Attempt004 wrapper exit record differs")
    _require("wrapper_invocations=1\n" in wrapper_status, "Attempt004 wrapper count differs")
    compile_log = contents["campaign/logs/compile.log"].decode("utf-8", errors="strict")
    _require(compile_log.count("Compilation successful") == 1, "Attempt004 compile-success ledger differs")
    audit_log = contents["campaign/logs/compile-audit.log"].decode("utf-8", errors="strict")
    failure_line = (
        "M4CompileAuditError: M4 PE rank 0 task 'reduce_mod.f_send_ctrl' "
        "is not at exact slot 17"
    )
    _require(audit_log.count(failure_line) == 1, "Attempt004 audit failure differs")
    inventory_lines = contents["transport/campaign-inventory.jsonl"].decode("utf-8", errors="strict").splitlines()
    _require(len(inventory_lines) == 160, "Attempt004 campaign inventory count differs")
    inventory = [json.loads(line, object_pairs_hook=_reject_duplicates, parse_constant=_reject_constant) for line in inventory_lines]
    for entry in inventory:
        path = entry.get("path", "")
        _require(not path.endswith(("result.json", "verification.json")), "Attempt004 inventory contains a scientific result")
        _require(
            not (
                entry.get("type") == "file"
                and path.startswith(("materialization-", "qualification/", "retained/"))
            ),
            "Attempt004 inventory contains downstream execution files",
        )


def _validate_symbol_fixture(record: dict[str, Any], gate_e_binding: dict[str, Any]) -> None:
    _require(record.get("schema") == "wafer-qeq.m4-compiled-task-symbol-fixture.v1", "symbol fixture schema differs")
    _require(
        record.get("claim_boundary")
        == {
            "gate_e_compiler_schema_evidence": True,
            "m4_run002_evidence": False,
            "execution_authorized": False,
            "scientific_outcome_evidence": False,
        },
        "symbol fixture claim boundary differs",
    )
    source = record.get("source", {})
    _require(
        _typed_equal(
            source,
            {
                "archive_path": GATE_E_RELATIVE,
                "archive_sha256": gate_e_binding["sha256"],
                "elf_member": (
                    "m3-geometry-batching-campaign-v4/compiled/r2/bin/out_0_0.elf"
                ),
                "elf_sha256": (
                    "20d770de3e3871843cb90592a8b34d68af77e9d220f18304117dd1fbe32653ef"
                ),
                "elf_size_bytes": 86080,
                "sdk_sha256": gate_e_binding["sdk_sha256"],
            },
        ),
        "symbol fixture source binding differs",
    )
    expected_tasks = [
        ("trampoline.exchange_send_task", 14),
        ("trampoline.exchange_recv_task", 15),
        ("trampoline.exchange_stage_task", 16),
        ("trampoline.reduce_mod.f_send_ctrl", 17),
        ("trampoline.reduce_mod.f_send_data", 18),
        ("trampoline.reduce_mod.f_state_entry", 19),
        ("trampoline.reduce_mod.f_lock", 20),
    ]
    table = record.get("task_table")
    _require(
        table == {"address": 27856, "flags": 6, "index": 19, "section_type": 1, "size_bytes": 1024},
        "symbol fixture task table differs",
    )
    symbols = record.get("symbols")
    _require(type(symbols) is list and len(symbols) == 11, "symbol fixture symbol count differs")
    by_name = {item.get("name"): item for item in symbols if type(item) is dict}
    _require(len(by_name) == 11, "symbol fixture names are not unique")
    for name, task_id in expected_tasks:
        symbol = by_name.get(name)
        _require(
            symbol
            == {
                "name": name,
                "binding": 0,
                "symbol_type": 2,
                "section_index": 19,
                "value": 27856 + task_id * 16,
                "size_bytes": 16,
            },
            f"symbol fixture task differs: {name}",
        )
    for name in (
        "reduce_mod.f_send_ctrl",
        "reduce_mod.f_send_data",
        "reduce_mod.f_state_entry",
        "reduce_mod.f_lock",
    ):
        symbol = by_name.get(name)
        _require(type(symbol) is dict and symbol.get("section_index") == 16, f"symbol fixture decoy differs: {name}")


def _extract_amendment_contract(payload: bytes) -> dict[str, Any]:
    try:
        text = payload.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise M4Run003ActivationError("Amendment 4 is not strict UTF-8") from exc
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        flags=re.DOTALL,
    )
    _require(match is not None, "Amendment 4 contract is missing")
    pseudo = Snapshot(
        path=Path(AMENDMENT_RELATIVE),
        data=match.group(1).encode("utf-8"),
        sha256="",
        size=len(match.group(1)),
        mode=stat.S_IFREG,
        nlink=1,
    )
    return _strict_json(pseudo, label="Amendment 4 embedded contract", canonical=False)


def _q_authority(inactive: dict[str, Any]) -> dict[str, bool]:
    return {key: False for key in inactive["authority"]}


def _validate_q_binding(value: object, expected: object, label: str) -> None:
    _require(_typed_equal(value, expected), f"preactivation input differs: {label}")


def _validate_observed_zero_census(value: object, *, label: str) -> str:
    expected_keys = {
        "command",
        "observation_scope",
        "observed_utc",
        "relevant_process_count",
        "relevant_processes",
    }
    _require(type(value) is dict and set(value) == expected_keys, f"{label} keys differ")
    _require(value.get("command") == "ps -ww -eo pid=,ppid=,args=", f"{label} command differs")
    _require(value.get("observation_scope") == POINT_IN_TIME_SCOPE, f"{label} scope differs")
    observed = value.get("observed_utc")
    _require(
        type(observed) is str
        and re.fullmatch(
            rf"{re.escape(ACTIVATION_DATE_UTC)}T(?:[01][0-9]|2[0-3]):"
            r"[0-5][0-9]:[0-5][0-9]Z",
            observed,
        )
        is not None,
        f"{label} timestamp differs",
    )
    _require(
        type(value.get("relevant_process_count")) is int
        and value["relevant_process_count"] == 0,
        f"{label} count differs",
    )
    _require(value.get("relevant_processes") == [], f"{label} processes differ")
    return observed


def _validate_persisted_probe(value: object, *, label: str) -> dict[str, object]:
    expected_keys = {
        "inside_bytes",
        "inside_sha256",
        "host_bytes",
        "host_sha256",
        "persisted",
        "host_rehashed",
    }
    _require(type(value) is dict and set(value) == expected_keys, f"{label} keys differ")
    _require(type(value.get("inside_bytes")) is int and value["inside_bytes"] > 0, f"{label} length differs")
    _require(value.get("host_bytes") == value["inside_bytes"], f"{label} host length differs")
    _require(_is_digest(value.get("inside_sha256")), f"{label} digest differs")
    _require(value.get("host_sha256") == value["inside_sha256"], f"{label} host digest differs")
    _require(value.get("persisted") is True, f"{label} was not persisted")
    _require(value.get("host_rehashed") is True, f"{label} was not host-rehashed")
    return value


def _validate_contained_home_mount(value: object) -> None:
    expected_keys = {
        "raw_line",
        "raw_line_sha256",
        "mount_id",
        "parent_id",
        "major_minor",
        "root",
        "mount_point",
        "mount_options",
        "optional_fields",
        "filesystem_type",
        "mount_source",
        "super_options",
        "host_home_control",
    }
    _require(type(value) is dict and set(value) == expected_keys, "contained-home mount evidence keys differ")
    raw_line = value.get("raw_line")
    _require(type(raw_line) is str and raw_line and "\\" not in raw_line, "contained-home raw mountinfo differs")
    _require(
        value.get("raw_line_sha256")
        == hashlib.sha256(raw_line.encode("utf-8")).hexdigest(),
        "contained-home raw mountinfo identity differs",
    )
    left, separator, right = raw_line.partition(" - ")
    left_fields = left.split(" ")
    right_fields = right.split(" ")
    _require(separator == " - " and len(left_fields) >= 7 and len(right_fields) == 3, "contained-home raw mountinfo structure differs")
    _require(all(left_fields[index].isdigit() for index in (0, 1)), "contained-home mount IDs differ")
    decoded = {
        "mount_id": int(left_fields[0]),
        "parent_id": int(left_fields[1]),
        "major_minor": left_fields[2],
        "root": left_fields[3],
        "mount_point": left_fields[4],
        "mount_options": left_fields[5].split(","),
        "optional_fields": left_fields[6:],
        "filesystem_type": right_fields[0],
        "mount_source": right_fields[1],
        "super_options": right_fields[2].split(","),
    }
    _require(
        all(_typed_equal(value.get(key), decoded[key]) for key in decoded),
        "contained-home decoded mountinfo fields differ",
    )
    _require(
        type(value.get("mount_id")) is int
        and value["mount_id"] > 0
        and type(value.get("parent_id")) is int
        and value["parent_id"] > 0
        and type(value.get("major_minor")) is str
        and re.fullmatch(r"[0-9]+:[0-9]+", value["major_minor"]) is not None,
        "contained-home mount identifiers differ",
    )
    _require(
        value.get("root") == "/home/ubuntu"
        and value.get("mount_point") == "/home/ubuntu"
        and value.get("filesystem_type") == "tmpfs"
        and value.get("mount_source") == "tmpfs",
        "contained-home mount target differs",
    )
    _require(
        value.get("mount_options") == ["rw", "nosuid", "nodev", "relatime"]
        and value.get("super_options")
        == ["rw", "size=65536k", "uid=1000", "gid=1000", "inode64"],
        "contained-home mount options differ",
    )
    optional_fields = value.get("optional_fields")
    _require(
        type(optional_fields) is list
        and len(optional_fields) == 1
        and type(optional_fields[0]) is str
        and re.fullmatch(r"master:[1-9][0-9]*", optional_fields[0]) is not None,
        "contained-home optional mount fields differ",
    )

    control = value.get("host_home_control")
    _require(
        type(control) is dict
        and set(control)
        == {
            "path",
            "inside_visible",
            "host_unchanged_after_probe",
            "before",
            "after",
        },
        "contained-home host control keys differ",
    )
    _require(
        type(control.get("path")) is str
        and re.fullmatch(
            r"/home/ubuntu/waferqeq-run003-unbound-control-[0-9a-f]{12}[.]txt",
            control["path"],
        )
        is not None,
        "contained-home host control path differs",
    )
    _require(control.get("inside_visible") is False, "contained-home exposes the host control")
    _require(control.get("host_unchanged_after_probe") is True, "contained-home host control changed")
    before = control.get("before")
    after = control.get("after")
    expected_snapshot_keys = {
        "bytes",
        "sha256",
        "device_inode",
        "mode",
        "present",
        "symlink",
        "type",
    }
    _require(
        type(before) is dict
        and set(before) == expected_snapshot_keys
        and _typed_equal(before, after),
        "contained-home host control snapshots differ",
    )
    _require(
        type(before.get("bytes")) is int
        and before["bytes"] > 0
        and _is_digest(before.get("sha256"))
        and type(before.get("device_inode")) is str
        and re.fullmatch(r"[0-9]+:[0-9]+", before["device_inode"]) is not None
        and before.get("mode") == "0400"
        and before.get("present") is True
        and before.get("symlink") is False
        and before.get("type") == "regular",
        "contained-home host control snapshot differs",
    )


def _validate_qualification(
    record: dict[str, Any],
    *,
    receipt: dict[str, Any],
    inactive: dict[str, Any],
    expected_inputs: dict[str, Any],
) -> None:
    expected_keys = {
        "schema",
        "version",
        "status",
        "recorded_utc",
        "claim_boundary",
        "authority",
        "source",
        "host",
        "inputs",
        "qualification",
        "observations",
    }
    _require(set(record) == expected_keys, "preactivation top-level keys differ")
    _require(
        record.get("schema") == Q_SCHEMA
        and type(record.get("version")) is int
        and record["version"] == 1,
        "preactivation schema/version differs",
    )
    _require(record.get("status") == Q_STATUS, "preactivation status differs")
    timestamp = record.get("recorded_utc")
    _require(
        type(timestamp) is str
        and re.fullmatch(
            rf"{re.escape(ACTIVATION_DATE_UTC)}T(?:[01][0-9]|2[0-3]):"
            r"[0-5][0-9]:[0-5][0-9]Z",
            timestamp,
        )
        is not None,
        "preactivation timestamp differs",
    )
    _require(receipt.get("freeze_date_utc") == timestamp[:10], "activation date does not match qualification date")
    _require(record.get("claim_boundary") == Q_CLAIM_BOUNDARY, "preactivation claim boundary differs")
    _require(_typed_equal(record.get("authority"), _q_authority(inactive)), "preactivation authority differs")
    source = record.get("source")
    _require(
        _typed_equal(
            source,
            {
                "branch": BRANCH,
                "amendment_source_commit": SOURCE_COMMIT,
                "governance_commit": receipt["bindings"]["run003_governance_commit"],
            },
        ),
        "preactivation source custody differs",
    )
    host = receipt["execution_scope"]["authorized_host"]
    expected_host = {
        **host,
        "sdk_artifact_path": SDK_ARTIFACT_PATH,
        "sdk_artifact_sha256": SDK_ARTIFACT_SHA256,
        "cs_python_sha256": CS_PYTHON_SHA256,
        "cslc_sha256": CSLC_SHA256,
        "sdk_debug_shell_sha256": SDK_DEBUG_SHELL_SHA256,
        "container_home_isolated": True,
        "host_home_exposed": False,
    }
    _require(_typed_equal(record.get("host"), expected_host), "preactivation host/SDK identity differs")
    inputs = record.get("inputs")
    _require(type(inputs) is dict and set(inputs) == set(expected_inputs), "preactivation input keys differ")
    for key, expected in expected_inputs.items():
        _validate_q_binding(inputs.get(key), expected, key)
    qualification = record.get("qualification")
    expected_qualification_keys = {
        "bash_syntax_passed",
        "source_bindings_verified",
        "git_custody_verified",
        "host_identity_verified",
        "attempt004_terminal",
        "gate_e_offline_regression",
        "dataset_rehash",
        "host_oracle",
        "sdk_inventory",
        "container_isolation",
        "contained_home_mount_evidence",
        "readonly_bind_write_denials",
        "persistence",
        "run003_absence",
        "live_process_census",
        "focused_tests",
    }
    _require(
        type(qualification) is dict
        and set(qualification) == expected_qualification_keys,
        "preactivation qualification keys differ",
    )
    for key in (
        "bash_syntax_passed",
        "source_bindings_verified",
        "git_custody_verified",
        "host_identity_verified",
    ):
        _require(qualification.get(key) is True, f"preactivation qualification failed: {key}")
    _require(
        _typed_equal(
            qualification.get("attempt004_terminal"),
            EXPECTED_ATTEMPT004_TERMINAL_QUALIFICATION,
        ),
        "Attempt004 terminal qualification differs",
    )
    _require(
        _typed_equal(
            qualification.get("gate_e_offline_regression"),
            EXPECTED_GATE_E_REGRESSION,
        ),
        "Gate-E offline regression differs",
    )
    expected_dataset_rehash = {
        "binding": expected_inputs["dataset"],
        "manifest_rehashed": True,
        "arrays_rehashed": True,
        "source_evidence_rehashed": True,
    }
    _require(
        _typed_equal(qualification.get("dataset_rehash"), expected_dataset_rehash),
        "dataset rehash evidence differs",
    )
    _require(
        _typed_equal(qualification.get("host_oracle"), EXPECTED_HOST_ORACLE),
        "host oracle differs",
    )
    _require(
        _typed_equal(qualification.get("sdk_inventory"), EXPECTED_SDK_INVENTORY),
        "SDK inventory differs",
    )
    _require(
        _typed_equal(
            qualification.get("container_isolation"),
            EXPECTED_CONTAINER_ISOLATION,
        ),
        "container-isolation evidence differs",
    )
    _validate_contained_home_mount(
        qualification.get("contained_home_mount_evidence")
    )
    _require(
        _typed_equal(
            qualification.get("readonly_bind_write_denials"),
            list(EXPECTED_READONLY_BIND_WRITE_DENIALS),
        ),
        "read-only bind/write-denial evidence differs",
    )

    absence = qualification.get("run003_absence")
    _require(
        type(absence) is dict
        and set(absence)
        == {
            "observation_scope",
            "observed_utc",
            "machine_global_claim",
            "results_root",
            "fresh_namespace_created",
        },
        "run003 preactivation absence keys differ",
    )
    _require(absence.get("observation_scope") == POINT_IN_TIME_SCOPE, "run003 absence scope differs")
    absence_time = absence.get("observed_utc")
    _require(
        type(absence_time) is str
        and re.fullmatch(
            rf"{re.escape(ACTIVATION_DATE_UTC)}T(?:[01][0-9]|2[0-3]):"
            r"[0-5][0-9]:[0-5][0-9]Z",
            absence_time,
        )
        is not None,
        "run003 absence timestamp differs",
    )
    _require(
        _typed_equal(
            absence.get("machine_global_claim"),
            {
                "path": "/home/ubuntu/.waferqeq-m4-v2-run-003.claim",
                "exists": False,
                "symlink": False,
            },
        ),
        "run003 claim absence differs",
    )
    _require(
        _typed_equal(
            absence.get("results_root"),
            {"path": "results/m4-v2-run-003", "exists": False, "symlink": False},
        ),
        "run003 results-root absence differs",
    )
    _require(absence.get("fresh_namespace_created") is False, "run003 namespace already exists")

    census = qualification.get("live_process_census")
    _require(
        type(census) is dict
        and set(census)
        == {"pattern_classes", "pre", "post", "both_zero_relevant_processes"},
        "preactivation process-census keys differ",
    )
    _require(
        _typed_equal(census.get("pattern_classes"), list(EXPECTED_PROCESS_PATTERNS)),
        "preactivation process-pattern ledger differs",
    )
    pre_time = _validate_observed_zero_census(census.get("pre"), label="pre-census")
    post_time = _validate_observed_zero_census(census.get("post"), label="post-census")
    _require(census.get("both_zero_relevant_processes") is True, "process censuses are not both zero")
    _require(pre_time <= post_time <= timestamp, "preactivation observation order differs")
    _require(absence_time <= timestamp, "run003 absence observation is after qualification")

    focused = qualification.get("focused_tests")
    _require(
        type(focused) is dict
        and set(focused) == {"modules", "tests", "junit"},
        "focused-test result keys differ",
    )
    _require(
        focused.get("modules") == list(EXPECTED_FOCUSED_MODULES),
        "focused-test modules differ",
    )
    _require(EXPECTED_FOCUSED_TEST_COUNT > 0, "focused-test count is not activated")
    _require(
        _typed_equal(
            focused.get("tests"),
            {
                "count": EXPECTED_FOCUSED_TEST_COUNT,
                "failures": 0,
                "errors": 0,
                "skipped": 0,
            },
        ),
        "focused-test count/result differs",
    )
    junit = focused.get("junit")
    _require(
        type(junit) is dict
        and set(junit) == {"bytes", "sha256"}
        and type(junit.get("bytes")) is int
        and junit["bytes"] > 0
        and _is_digest(junit.get("sha256")),
        "focused-test JUnit identity differs",
    )

    persistence = qualification.get("persistence")
    _require(
        type(persistence) is dict
        and set(persistence)
        == {"both_persisted_and_host_rehashed", "focused_tests_junit", "qualified_output_probe"},
        "persistence evidence keys differ",
    )
    _require(
        persistence.get("both_persisted_and_host_rehashed") is True,
        "container outputs were not both persisted and host-rehashed",
    )
    persisted_junit = _validate_persisted_probe(
        persistence.get("focused_tests_junit"),
        label="persisted focused-test JUnit",
    )
    _validate_persisted_probe(
        persistence.get("qualified_output_probe"),
        label="persisted qualified-output probe",
    )
    _require(
        _typed_equal(
            junit,
            {
                "bytes": persisted_junit["host_bytes"],
                "sha256": persisted_junit["host_sha256"],
            },
        ),
        "focused-test JUnit persistence identity differs",
    )
    _require(_typed_equal(record.get("observations"), Q_OBSERVATIONS), "preactivation observations differ")


class GitReader(Protocol):
    def text(self, *arguments: str) -> str: ...

    def data(self, *arguments: str) -> bytes: ...


class RealGit:
    def __init__(self, root: Path) -> None:
        self.root = root

    def data(self, *arguments: str) -> bytes:
        try:
            return subprocess.check_output(
                ["git", *arguments],
                cwd=self.root,
                stderr=subprocess.DEVNULL,
            )
        except (OSError, subprocess.CalledProcessError) as exc:
            raise M4Run003ActivationError(
                f"Git custody query failed: {' '.join(arguments)}"
            ) from exc

    def text(self, *arguments: str) -> str:
        return self.data(*arguments).decode("utf-8", errors="strict").strip()


def _changed_paths(git: GitReader, commit: str) -> frozenset[str]:
    text = git.text(
        "diff-tree",
        "--no-commit-id",
        "--name-only",
        "--no-renames",
        "-r",
        commit,
    )
    return frozenset(line for line in text.splitlines() if line)


def _validate_git_custody(
    git: GitReader,
    *,
    repository_root: Path,
    receipt: dict[str, Any],
    inactive_payload: bytes,
) -> tuple[str, str, str, str]:
    bindings = receipt["bindings"]
    governance = bindings["run003_governance_commit"]
    qualification = bindings["qualification_custody_commit"]
    head = git.text("rev-parse", "HEAD^{commit}")
    _require(_is_commit(head), "activation commit identity differs")
    git_root = Path(git.text("rev-parse", "--show-toplevel")).resolve(strict=True)
    _require(git_root == repository_root, "Git repository root differs")
    _require(git.text("branch", "--show-current") == BRANCH, "Git branch differs")
    _require(git.text("status", "--porcelain=v1", "--untracked-files=all") == "", "Git worktree is not clean")
    _require(git.text("rev-parse", f"{SOURCE_COMMIT}^{{tree}}") == SOURCE_TREE, "source tree identity differs")
    _require(git.text("rev-parse", f"{SOURCE_COMMIT}^") == SOURCE_PARENT, "source parent differs")
    parent_pairs = (
        (SOURCE_COMMIT, SOURCE_PARENT, "S"),
        (governance, SOURCE_COMMIT, "G"),
        (qualification, governance, "Q"),
        (head, qualification, "A"),
    )
    for commit, parent, label in parent_pairs:
        _require(
            git.text("rev-list", "--parents", "-n", "1", commit).split()
            == [commit, parent],
            f"{label} is not a single-parent custody commit",
        )
    _require(_changed_paths(git, SOURCE_COMMIT) == SOURCE_CHANGED_PATHS, "S changed-file allowlist differs")
    _require(_changed_paths(git, governance) == G_STAGE_PATHS, "G changed-file allowlist differs")
    _require(_changed_paths(git, qualification) == {QUALIFICATION_RELATIVE}, "Q changed-file allowlist differs")
    _require(_changed_paths(git, head) == {RECEIPT_RELATIVE}, "A changed-file allowlist differs")
    for path in (INACTIVE_FIXTURE_RELATIVE, RECEIPT_RELATIVE):
        _require(
            git.text("rev-parse", f"{governance}:{path}") == INACTIVE_RECEIPT_GIT_BLOB,
            f"G inactive receipt blob differs: {path}",
        )
        _require(git.data("show", f"{governance}:{path}") == inactive_payload, f"G inactive receipt payload differs: {path}")
    return SOURCE_COMMIT, governance, qualification, head


def _expected_q_inputs(
    *,
    inactive: dict[str, Any],
    snapshots: dict[str, Snapshot],
    git: GitReader,
    governance_commit: str,
) -> dict[str, Any]:
    bindings = inactive["bindings"]
    g_stage_files: list[dict[str, object]] = []
    for relative in sorted(G_STAGE_PATHS):
        payload = git.data("show", f"{governance_commit}:{relative}")
        g_stage_files.append(
            {
                "path": relative,
                "bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
        )
    return {
        "amendment_4": bindings["amendment_4"],
        "corrected_compile_auditor": bindings["corrected_compile_auditor"],
        "literal_symbol_fixture": bindings["literal_symbol_fixture"],
        "prior_run002_activation_repair_receipt": bindings[
            "prior_run002_activation_repair_receipt"
        ],
        "attempt004_failure_closure": bindings["attempt004_failure_closure"],
        "attempt004_failure_verifier": bindings["attempt004_failure_verifier"],
        "attempt004_curated_terminal_archive": bindings[
            "attempt004_curated_terminal_archive"
        ],
        "gate_e_archive": bindings["gate_e_archive"],
        "dataset": inactive["execution_scope"]["dataset"],
        "g_stage_files": g_stage_files,
        "activation_gate": _file_binding(snapshots["gate"], GATE_RELATIVE),
        "wrapper": _file_binding(snapshots["wrapper"], WRAPPER_RELATIVE),
        "inactive_receipt_fixture": _file_binding(
            snapshots["inactive_fixture"], INACTIVE_FIXTURE_RELATIVE
        ),
    }


def _repository_path(root: Path, relative: str) -> Path:
    candidate = root.joinpath(*PurePosixPath(relative).parts)
    _require(candidate.absolute().is_relative_to(root.absolute()), "repository path escaped root")
    return candidate


def validate_activation(
    repository_root: Path,
    *,
    receipt_path: Path | None = None,
    preactivation_qualification_path: Path | None = None,
    git: GitReader | None = None,
) -> dict[str, Any]:
    root = repository_root.resolve(strict=True)
    expected_receipt_path = _repository_path(root, RECEIPT_RELATIVE)
    expected_qualification_path = _repository_path(root, QUALIFICATION_RELATIVE)
    supplied_receipt_path = receipt_path if receipt_path is not None else expected_receipt_path
    supplied_qualification_path = (
        preactivation_qualification_path
        if preactivation_qualification_path is not None
        else expected_qualification_path
    )
    _require(
        Path(os.path.abspath(supplied_receipt_path))
        == Path(os.path.abspath(expected_receipt_path)),
        "live receipt path differs from its fixed repository location",
    )
    receipt_snapshot = _snapshot(
        supplied_receipt_path,
        label="live Amendment-4 receipt",
    )
    receipt = _strict_json(receipt_snapshot, label="live Amendment-4 receipt", canonical=True)
    if receipt.get("status") == INACTIVE_STATUS:
        _require(
            receipt_snapshot.size == INACTIVE_RECEIPT_BYTES
            and receipt_snapshot.sha256 == INACTIVE_RECEIPT_SHA256,
            "live inactive receipt identity differs",
        )
        raise M4Run003ActivationError("Amendment 4 receipt is inactive")

    _require(
        Path(os.path.abspath(supplied_qualification_path))
        == Path(os.path.abspath(expected_qualification_path)),
        "preactivation path differs from its fixed repository location",
    )
    fixture_snapshot = _snapshot(
        _repository_path(root, INACTIVE_FIXTURE_RELATIVE),
        label="inactive Amendment-4 fixture",
    )
    inactive = _load_inactive_fixture(fixture_snapshot)
    phase, _host = _validate_receipt_shape(receipt, inactive)
    _require(phase == ACTIVE_STATUS, "Amendment 4 receipt is not active")

    paths = {
        "amendment": _repository_path(root, AMENDMENT_RELATIVE),
        "auditor": _repository_path(root, AUDITOR_RELATIVE),
        "symbol_fixture": _repository_path(root, SYMBOL_FIXTURE_RELATIVE),
        "prior_receipt": _repository_path(root, PRIOR_RECEIPT_RELATIVE),
        "gate": _repository_path(root, GATE_RELATIVE),
        "wrapper": _repository_path(root, WRAPPER_RELATIVE),
        "qualification": supplied_qualification_path,
        "gate_e": _repository_path(root, GATE_E_RELATIVE),
        "attempt004_closure": root.parent / ATTEMPT004_CLOSURE_NAME,
        "attempt004_verifier": root.parent / ATTEMPT004_VERIFIER_NAME,
        "attempt004_archive": root.parent / ATTEMPT004_ARCHIVE_NAME,
    }
    snapshots = {
        key: _snapshot(path, label=key.replace("_", " ")) for key, path in paths.items()
    }
    snapshots["inactive_fixture"] = fixture_snapshot
    bindings = inactive["bindings"]
    for key, relative, binding_key in (
        ("amendment", AMENDMENT_RELATIVE, "amendment_4"),
        ("auditor", AUDITOR_RELATIVE, "corrected_compile_auditor"),
        ("symbol_fixture", SYMBOL_FIXTURE_RELATIVE, "literal_symbol_fixture"),
        ("prior_receipt", PRIOR_RECEIPT_RELATIVE, "prior_run002_activation_repair_receipt"),
    ):
        expected = bindings[binding_key]
        expected_file = {name: expected[name] for name in ("path", "bytes", "sha256")}
        _verify_binding(snapshots[key], expected_file, relative=relative, label=key)
    for key, binding_key in (
        ("attempt004_closure", "attempt004_failure_closure"),
        ("attempt004_verifier", "attempt004_failure_verifier"),
        ("attempt004_archive", "attempt004_curated_terminal_archive"),
    ):
        expected = bindings[binding_key]
        _require(expected.get("location_policy") == "sibling-of-repository-root", f"{key} location policy differs")
        _require(expected.get("sibling_filename") == paths[key].name, f"{key} sibling name differs")
        _require(snapshots[key].size == expected.get("bytes") and snapshots[key].sha256 == expected.get("sha256"), f"{key} identity differs")
    gate_e = bindings["gate_e_archive"]
    _require(
        snapshots["gate_e"].size == gate_e["bytes"]
        and snapshots["gate_e"].sha256 == gate_e["sha256"],
        "Gate-E archive identity differs",
    )

    closure = _strict_json(snapshots["attempt004_closure"], label="Attempt004 closure", canonical=False)
    _validate_attempt004_closure(closure)
    archive_contents = _validate_attempt004_archive_bytes(snapshots["attempt004_archive"].data)
    _validate_attempt004_archive_semantics(archive_contents)
    symbol_record = _strict_json(snapshots["symbol_fixture"], label="task-symbol fixture", canonical=False)
    _validate_symbol_fixture(symbol_record, gate_e)
    prior_record = _strict_json(snapshots["prior_receipt"], label="prior Run002 receipt", canonical=True)
    _require(prior_record.get("status") == ACTIVE_STATUS, "prior Run002 receipt status differs")
    _require(prior_record.get("execution_scope", {}).get("campaign_id") == "m4-v2-run-002", "prior Run002 campaign differs")
    _require(prior_record.get("authority", {}).get("physical_wse3_execution_authorized") is False, "prior receipt claims physical WSE-3 authority")

    amendment_contract = _extract_amendment_contract(snapshots["amendment"].data)
    _require(amendment_contract.get("schema") == "waferqeq-m4-preregistration-amendment-4-document-v1", "Amendment 4 embedded schema differs")
    _require(amendment_contract.get("future_campaign", {}).get("campaign_id") == CAMPAIGN_ID, "Amendment 4 future campaign differs")
    _require(amendment_contract.get("future_campaign", {}).get("attempt004_claim_or_compiled_tree_salvage_allowed") is False, "Amendment 4 permits salvage")
    amendment_binding = bindings["amendment_4"]
    canonical_contract = json.dumps(
        amendment_contract,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
    _require(
        amendment_binding.get("embedded_contract_hash_scope")
        == "sha256-of-sorted-compact-ascii-json"
        and amendment_binding.get("embedded_contract_schema")
        == amendment_contract["schema"]
        and amendment_binding.get("embedded_contract_canonical_bytes")
        == len(canonical_contract)
        and amendment_binding.get("embedded_contract_canonical_sha256")
        == hashlib.sha256(canonical_contract).hexdigest(),
        "Amendment 4 embedded contract identity differs",
    )

    git_reader = git if git is not None else RealGit(root)
    _source, governance, qualification, head = _validate_git_custody(
        git_reader,
        repository_root=root,
        receipt=receipt,
        inactive_payload=fixture_snapshot.data,
    )
    _verify_binding(
        snapshots["gate"],
        receipt["bindings"]["run003_activation_gate"],
        relative=GATE_RELATIVE,
        label="run003 gate",
    )
    _verify_binding(
        snapshots["wrapper"],
        receipt["bindings"]["run003_wrapper"],
        relative=WRAPPER_RELATIVE,
        label="run003 wrapper",
    )
    _verify_binding(
        snapshots["qualification"],
        receipt["bindings"]["run003_preactivation_qualification"],
        relative=QUALIFICATION_RELATIVE,
        label="run003 preactivation qualification",
    )
    q_record = _strict_json(snapshots["qualification"], label="run003 preactivation qualification", canonical=True)
    expected_inputs = _expected_q_inputs(
        inactive=inactive,
        snapshots=snapshots,
        git=git_reader,
        governance_commit=governance,
    )
    _validate_qualification(
        q_record,
        receipt=receipt,
        inactive=inactive,
        expected_inputs=expected_inputs,
    )

    return {
        "schema": RESULT_SCHEMA,
        "version": 1,
        "status": "activation-gate-passed",
        "campaign_id": CAMPAIGN_ID,
        "receipt_sha256": receipt_snapshot.sha256,
        "preactivation_qualification_sha256": snapshots["qualification"].sha256,
        "amendment_4_sha256": snapshots["amendment"].sha256,
        "inactive_receipt_fixture_sha256": fixture_snapshot.sha256,
        "attempt004_failure_closure_sha256": snapshots["attempt004_closure"].sha256,
        "attempt004_curated_terminal_archive_sha256": snapshots["attempt004_archive"].sha256,
        "gate_e_archive_sha256": snapshots["gate_e"].sha256,
        "authority": receipt["authority"],
        "execution_scope": receipt["execution_scope"],
        "custody": {
            "amendment_source_commit": SOURCE_COMMIT,
            "run003_governance_commit": governance,
            "qualification_custody_commit": qualification,
            "activation_commit": head,
        },
        "observations": Q_OBSERVATIONS,
        "claim_boundary": (
            "Governance activation snapshot only; this gate executed no compiler, "
            "materialization, simulator/runtime, timing, scientific endpoint, or "
            "physical WSE-3 operation."
        ),
    }


def _canonical_result(value: dict[str, Any]) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def _write_new(path: Path, payload: bytes) -> None:
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    try:
        descriptor = os.open(path, flags, 0o400)
    except OSError as exc:
        raise M4Run003ActivationError(f"refusing to overwrite gate output: {path}") from exc
    try:
        total = 0
        while total < len(payload):
            written = os.write(descriptor, payload[total:])
            if written <= 0:
                raise M4Run003ActivationError("short write while creating gate output")
            total += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        script_root = Path(__file__).resolve(strict=True).parents[2]
        _require(
            args.repository_root.resolve(strict=True) == script_root,
            "repository root differs from the executing gate location",
        )
        result = validate_activation(
            args.repository_root,
        )
        payload = _canonical_result(result)
        if args.output is not None:
            _write_new(args.output, payload)
        sys.stdout.buffer.write(b"RESULT_JSON=" + payload)
        return 0
    except M4Run003ActivationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
