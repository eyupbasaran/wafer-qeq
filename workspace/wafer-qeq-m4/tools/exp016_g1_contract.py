"""Strict static loader for the self-hashed Experiment016 G1 v6 contract.

This module validates only the canonical contract bytes and their internal
cross-bindings.  It intentionally does not inspect the repository, referenced
files, Git state, host platform, or execution artifacts.
"""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from typing import NoReturn


SCHEMA = "waferqeq.exp016.g1-linux-source-gate.v6"
RECORD_SCHEMA = "waferqeq.exp016.g1-linux-source-gate-record.v6"
VERSION = 6
GATE_ID = "EXP016-G1-SOURCE"
FROZEN_STATE = "frozen-source-only"

CONTRACT_PATH = "provenance/g1/exp016-g1-linux-source-gate-v6.json"
SOURCE_MANIFEST_PATH = "provenance/g1/exp016-g1-source-manifest-v4.jsonl"
SOURCE_MANIFEST_SCHEMA = "waferqeq.exp016.g1-source-manifest.v2"
SOURCE_MODE_SCOPE = (
    "regular-file-mode-normalized-to-100755-if-any-execute-bit-else-100644-v1"
)
SOURCE_INVENTORY_SCOPE = (
    "all-regular-workspace-files-except-dot-git-and-two-control-files-v1"
)
COLLECTION_LEDGER_PATH = "provenance/g1/exp016-g1-linux-testcase-ledger-v4.jsonl"
COLLECTION_RECEIPT_PATH = (
    "provenance/g1/exp016-g1-linux-testcase-collection-receipt-v4.json"
)
RUNNER_RECEIPT_PATH_SEMANTICS = (
    "absolute-execution-origin-provenance-with-role-relative-replay-v1"
)
SOURCE_RECORDS_DIGEST_SCOPE = (
    "sha256-of-sorted-canonical-ascii-json-file-records-with-lf-v1"
)
TESTCASE_DIGEST_SCOPE = (
    "sha256-of-sorted-canonical-ascii-json-testcase-tuples-with-lf-v1"
)
NODEID_DIGEST_SCOPE = "sha256-of-sorted-canonical-ascii-json-nodeids-with-lf-v1"

MAX_CONTRACT_BYTES = 1024 * 1024
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_JUNIT_BYTES = 16 * 1024 * 1024
MAX_STDOUT_BYTES = 16 * 1024 * 1024
MAX_STDERR_BYTES = 16 * 1024 * 1024
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
MAX_XML_ELEMENTS = 10_000
MAX_XML_DEPTH = 8
PYTEST_TIMEOUT_SECONDS = 900
TERMINATION_GRACE_SECONDS = 10

EXPECTED_OWNER = {
    "name": "Eyüp Başaran",
    "github": "eyupbasaran",
    "email": "ebasaran21@ku.edu.tr",
}

EXPECTED_TEST_FILES = (
    "tests/test_experiment016_device_program.py",
    "tests/test_experiment016_csl_source.py",
    "tests/test_experiment016_descriptor_2d_v2.py",
    "tests/test_experiment016_descriptor_2d_csl_candidate_v1.py",
    "tests/test_experiment016_compile_development.py",
    "tests/test_experiment016_compile_audit.py",
    "tests/test_experiment016_compiler_facts_v2.py",
    "tests/test_experiment016_runtime_untimed.py",
    "tests/test_experiment016_runtime_production.py",
    "tests/test_experiment016_observation_supervisor.py",
    "tests/test_experiment016_observe_compile_v2.py",
    "tests/test_experiment016_isolation_handoff_v2.py",
    "tests/test_experiment016_isolation_launcher_linux.py",
    "tests/test_experiment016_g1_protocol.py",
    "tests/test_experiment016_g1_junit_contract.py",
    "tests/test_experiment016_g1_source_gate_runner.py",
    "tests/test_experiment016_g1_collection_ledger.py",
    "tests/test_experiment016_g1_contract_v2.py",
    "tests/test_experiment016_g1_source_receipt_verifier.py",
    "tests/test_experiment016_g1l_contract.py",
    "tests/test_experiment016_g1l_version_probe.py",
    "tests/test_experiment016_g1l_receipt_verifier.py",
)

EXPECTED_DESELECTED_NODES = (
    "tests/test_experiment016_observation_supervisor.py::"
    "test_supervisor_is_explicitly_unrunnable_on_non_posix",
    "tests/test_experiment016_runtime_production.py::"
    "test_supervisor_is_explicitly_posix_only",
)

FIXED_ENVIRONMENT = {
    "LANG": "C.UTF-8",
    "LC_ALL": "C.UTF-8",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONHASHSEED": "0",
    "PYTHONIOENCODING": "utf-8",
    "PYTHONNOUSERSITE": "1",
    "PYTHONUTF8": "1",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    "TZ": "UTC",
    "VECLIB_MAXIMUM_THREADS": "1",
}

DYNAMIC_ENVIRONMENT = {
    "HOME": "{temporary_root}/home",
    "PATH": (
        "{python_directory}:/usr/local/sbin:/usr/local/bin:"
        "/usr/sbin:/usr/bin:/sbin:/bin"
    ),
    "PYTHONPATH": "{workspace}/src",
    "TMPDIR": "{temporary_root}/tmp",
    "XDG_CACHE_HOME": "{temporary_root}/xdg-cache",
}

AUTHORIZATION = {
    "compiler_observation": False,
    "compile_promotion": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "wse_launch": False,
    "performance_claim": False,
}

CONTROL_BINDING_PATHS = {
    "contract_loader": "tools/exp016_g1_contract.py",
    "contract_minter": "tools/mint_exp016_g1_contract.py",
    "junit_verifier": "tools/verify_exp016_g1_junit.py",
    "source_manifest_builder": "tools/build_exp016_g1_source_manifest.py",
    "ledger_collector": "tools/collect_exp016_g1_testcase_ledger.py",
    "outer_receipt_verifier": "tools/verify_exp016_g1_source_receipt.py",
    "runner": "tools/run_exp016_g1_source_gate.py",
    "pretag_workflow": ".github/workflows/exp016-g1-source-v4-pretag.yml",
    "workflow": ".github/workflows/exp016-g1-source-v4.yml",
}

TRUST_DOCUMENT_PATHS = (
    (
        "trust_decision",
        "provenance/g1/exp016-simulator-trust-boundary-v1.json",
    ),
    (
        "trust_amendment",
        "experiments/016_generic_csl_backend/"
        "G1_SIMULATOR_TRUST_BOUNDARY_AMENDMENT_2026-07-28.md",
    ),
    (
        "readiness_runbook",
        "experiments/016_generic_csl_backend/"
        "B0_EXECUTABLE_READINESS_AND_RUNBOOK_2026-07-26.md",
    ),
    (
        "isolation_launcher_design",
        "docs/compiler/EXP016_EXTERNAL_ISOLATION_LAUNCHER_DESIGN_2026-07-26.md",
    ),
    (
        "audit_runtime_protocol",
        "experiments/016_generic_csl_backend/G1_AUDIT_RUNTIME_PROTOCOL.md",
    ),
    (
        "failed_v1_campaign_record",
        "provenance/g1/exp016-g1-source-v1-failure-record-v1.json",
    ),
    (
        "failed_v2_pretag_smoke_record",
        "provenance/g1/exp016-g1-source-v2-pretag-smoke-failure-record-v1.json",
    ),
    (
        "failed_v2_pretag_source_gate_record",
        "provenance/g1/exp016-g1-source-v2-pretag-source-gate-failure-record-v1.json",
    ),
    (
        "v2_prospective_correction",
        "experiments/016_generic_csl_backend/"
        "G1_SOURCE_V2_PROSPECTIVE_CORRECTION_2026-07-28.md",
    ),
    (
        "failed_v2_ci_campaign_record",
        "provenance/g1/exp016-g1-source-v2-ci-failure-record-v1.json",
    ),
    (
        "v3_prospective_correction",
        "experiments/016_generic_csl_backend/"
        "G1_SOURCE_V3_PROSPECTIVE_CORRECTION_2026-07-29.md",
    ),
    (
        "v3_external_portability_stress",
        "provenance/g1/exp016-g1-v3-external-portability-stress-v1.json",
    ),
    (
        "failed_v3_hosted_pretag_campaign_record",
        "provenance/g1/exp016-g1-source-v3-hosted-pretag-failure-record-v1.json",
    ),
)

EXPECTED_DISTRIBUTIONS = (
    ("iniconfig", "2.3.0"),
    ("numpy", "2.4.6"),
    ("packaging", "26.2"),
    ("pluggy", "1.6.0"),
    ("pygments", "2.20.0"),
    ("pytest", "9.1.1"),
    ("ruff", "0.16.0"),
    ("scipy", "1.17.1"),
)

EXPECTED_NORMALIZED_ARGV = (
    "{python_executable}",
    "-B",
    "-m",
    "pytest",
    "-c",
    "/dev/null",
    "--rootdir={workspace}",
    "--confcutdir={workspace}",
    "-q",
    "--noconftest",
    "--strict-config",
    "--strict-markers",
    "-p",
    "no:cacheprovider",
    "-m",
    "not artifact_required",
    "-W",
    "error",
    "--color=no",
    "-o",
    "junit_family=xunit2",
    "-o",
    "markers=artifact_required: requires an external artifact",
    "-o",
    "junit_suite_name=exp016-g1-source-v4",
    "-o",
    "junit_logging=no",
    "--basetemp={temporary_root}/pytest-basetemp",
    *(f"--deselect={node}" for node in EXPECTED_DESELECTED_NODES),
    "--junitxml={temporary_root}/pytest.junit.xml",
    *EXPECTED_TEST_FILES,
)

SHA256_RE = re.compile(r"[0-9a-f]{64}")
GIT_OID_RE = re.compile(r"[0-9a-f]{40}")
UTC_SECONDS_RE = re.compile(
    r"[0-9]{4}-(?:0[1-9]|1[0-2])-"
    r"(?:0[1-9]|[12][0-9]|3[01])T"
    r"(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z"
)


class ContractError(ValueError):
    """The v6 contract is not the exact frozen static record."""


def canonical_json_bytes(value: object) -> bytes:
    """Return the one accepted canonical ASCII JSON representation."""

    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _sha256(value: object) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def _reject_nonfinite(token: str) -> NoReturn:
    raise ContractError(f"non-finite JSON number is forbidden: {token}")


def _keys(
    value: object,
    expected: set[str],
    *,
    label: str,
) -> dict[str, object]:
    if type(value) is not dict:
        raise ContractError(f"{label} must be an object")
    record = value
    actual = set(record)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ContractError(
            f"{label} key set differs; missing={missing}, extra={extra}"
        )
    return record


def _string(
    value: object,
    *,
    label: str,
    maximum: int = 512,
) -> str:
    if (
        type(value) is not str
        or not value
        or len(value) > maximum
        or value != value.strip()
        or any(
            ord(character) < 32
            or ord(character) == 127
            or 0xD800 <= ord(character) <= 0xDFFF
            for character in value
        )
    ):
        raise ContractError(f"{label} must be a bounded safe string")
    return value


def _exact_string(value: object, expected: str, *, label: str) -> str:
    actual = _string(value, label=label, maximum=max(128, len(expected)))
    if actual != expected:
        raise ContractError(f"{label} differs from the frozen value")
    return actual


def _exact_bool(value: object, expected: bool, *, label: str) -> bool:
    if type(value) is not bool or value is not expected:
        raise ContractError(f"{label} must be exactly {expected}")
    return value


def _integer(
    value: object,
    *,
    label: str,
    minimum: int,
    maximum: int = 2**63 - 1,
) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ContractError(f"{label} must be an integer in [{minimum}, {maximum}]")
    return value


def _exact_integer(value: object, expected: int, *, label: str) -> int:
    actual = _integer(value, label=label, minimum=0)
    if actual != expected:
        raise ContractError(f"{label} differs from the frozen value")
    return actual


def _sha(value: object, *, label: str) -> str:
    if type(value) is not str or SHA256_RE.fullmatch(value) is None:
        raise ContractError(f"{label} must be lowercase SHA-256")
    return value


def _git_oid(value: object, *, label: str) -> str:
    if type(value) is not str or GIT_OID_RE.fullmatch(value) is None:
        raise ContractError(f"{label} must be a lowercase 40-hex Git object ID")
    return value


def _relative_posix_path(value: object, *, label: str) -> str:
    path = _string(value, label=label, maximum=512)
    parts = path.split("/")
    if (
        path.startswith("/")
        or path.endswith("/")
        or "\\" in path
        or ":" in path
        or any(part in {"", ".", ".."} for part in parts)
    ):
        raise ContractError(f"{label} must be a safe relative POSIX path")
    return path


def _string_array(
    value: object,
    *,
    label: str,
    paths: bool = False,
    unique: bool = True,
) -> list[str]:
    if type(value) is not list:
        raise ContractError(f"{label} must be an array")
    result = [
        (
            _relative_posix_path(item, label=f"{label}[{index}]")
            if paths
            else _string(item, label=f"{label}[{index}]")
        )
        for index, item in enumerate(value)
    ]
    if unique and len(result) != len(set(result)):
        raise ContractError(f"{label} must contain unique values")
    return result


def _timestamp(value: object, *, label: str) -> str:
    timestamp = _string(value, label=label, maximum=20)
    if UTC_SECONDS_RE.fullmatch(timestamp) is None:
        raise ContractError(f"{label} must use UTC whole-second RFC 3339 form")
    try:
        datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise ContractError(f"{label} is not a real UTC timestamp") from error
    return timestamp


def _validate_claim_boundary(value: object) -> None:
    record = _keys(
        value,
        {
            "boundary",
            "gate_scope",
            "source_only",
            "external_sdk_or_simulator_invocation_allowed",
            "malicious_same_uid_tamper_resistance_claimed",
            "malicious_root_tamper_resistance_claimed",
            "performance_evidence_allowed",
        },
        label="record.claim_boundary",
    )
    _exact_string(
        record["boundary"],
        "non-hostile dedicated-VM scientific reproducibility",
        label="record.claim_boundary.boundary",
    )
    _exact_string(
        record["gate_scope"],
        "source-and-protocol-freeze",
        label="record.claim_boundary.gate_scope",
    )
    _exact_bool(
        record["source_only"],
        True,
        label="record.claim_boundary.source_only",
    )
    for key in (
        "external_sdk_or_simulator_invocation_allowed",
        "malicious_same_uid_tamper_resistance_claimed",
        "malicious_root_tamper_resistance_claimed",
        "performance_evidence_allowed",
    ):
        _exact_bool(record[key], False, label=f"record.claim_boundary.{key}")


def _validate_owner(value: object) -> None:
    record = _keys(value, set(EXPECTED_OWNER), label="record.owner")
    for key, expected in EXPECTED_OWNER.items():
        _exact_string(record[key], expected, label=f"record.owner.{key}")


def _validate_file_binding(
    value: object,
    *,
    label: str,
    expected_path: str,
) -> None:
    record = _keys(value, {"path", "sha256"}, label=label)
    path = _relative_posix_path(record["path"], label=f"{label}.path")
    if path != expected_path:
        raise ContractError(f"{label}.path differs from the frozen path")
    _sha(record["sha256"], label=f"{label}.sha256")


def _validate_repository(value: object) -> None:
    record = _keys(
        value,
        {
            "origin",
            "visibility",
            "g0_parent",
            "qualified_g1_predecessor",
            "g1_tag_policy",
            "worktree_policy",
            "control_bindings",
            "dependency_locks",
            "trust_documents",
        },
        label="record.repository",
    )
    _exact_string(
        record["origin"],
        "https://github.com/eyupbasaran/wafer-qeq.git",
        label="record.repository.origin",
    )
    _exact_string(
        record["visibility"],
        "private",
        label="record.repository.visibility",
    )

    g0 = _keys(
        record["g0_parent"],
        {"tag", "tag_object", "commit", "tree", "path_count"},
        label="record.repository.g0_parent",
    )
    _exact_string(
        g0["tag"],
        "private-g0-source-v2",
        label="record.repository.g0_parent.tag",
    )
    for key, expected in {
        "tag_object": "c12837f173799602ae19e7232279c9ec08cb610a",
        "commit": "a29d94637e2e4cab3c217ad6f28db26f588dde14",
        "tree": "f7993213ffc9836cbed716ecb44096e252abb395",
    }.items():
        actual = _git_oid(g0[key], label=f"record.repository.g0_parent.{key}")
        if actual != expected:
            raise ContractError(f"record.repository.g0_parent.{key} differs from G0")
    _exact_integer(
        g0["path_count"],
        106,
        label="record.repository.g0_parent.path_count",
    )
    predecessor = _keys(
        record["qualified_g1_predecessor"],
        {
            "tag",
            "tag_object",
            "commit",
            "tree",
            "path_count",
            "contract_sha256",
            "contract_record_sha256",
            "source_manifest_sha256",
            "source_manifest_records_sha256",
            "collection_receipt_sha256",
            "collection_ledger_sha256",
            "workflow_sha256",
            "pretag_workflow_sha256",
            "github_run_id",
            "github_run_attempt",
            "github_job_id",
            "github_artifact_id",
            "github_artifact_name",
            "github_artifact_sha256",
            "github_artifact_size_bytes",
            "canonical_source_gate_receipt_replica",
            "canonical_source_gate_receipt_sha256",
            "canonical_source_gate_receipt_size_bytes",
            "canonical_source_gate_outer_result_sha256",
            "source_gate_status",
            "source_gate_outcome",
            "process_launched",
            "pytest_executed",
            "passed",
            "failed",
            "errors",
            "skipped",
            "deselected",
            "source_only",
            "authorization",
            "immutable_and_qualified",
        },
        label="record.repository.qualified_g1_predecessor",
    )
    for key, expected in {
        "tag": "private-g1-exp016-source-v3",
        "tag_object": "7fa1b0842d6886ada38cbb14c09da9c647e70dff",
        "commit": "75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33",
        "tree": "c5956848fb52d45e2d47e3d8a086fe6c04dec8d6",
        "contract_sha256": (
            "7e97ae070607a8cb215d37223c3a8adeebc0ef6a2a35caaa95e6cee77a4c2121"
        ),
        "contract_record_sha256": (
            "69d797785f58260c8f2c747517cc0d16e3d58ff3328438d5236a934c8502ad87"
        ),
        "source_manifest_sha256": (
            "4c5964b039b916248c92f84d88b5bf971b19d7eccb09903c15ccf5964d84b300"
        ),
        "source_manifest_records_sha256": (
            "08cd9d284c0edc230ec38f9c2c9286f12bc5e158902b786e23643a0ab3097787"
        ),
        "collection_receipt_sha256": (
            "36633d03f8c6f8b5f081b196d072b31d771a3e36148d1241afe4f17047ccbdba"
        ),
        "collection_ledger_sha256": (
            "1802d4aa9ff0e924906c8d4bf16a8d07401dbd7a367aba3c45f7292722fa4088"
        ),
        "workflow_sha256": (
            "f0d5749cc1b5bf1287019a55599798b1ae6abe25cb7600c37f709c32b068273f"
        ),
        "pretag_workflow_sha256": (
            "41e93f3e3eb8ad129c20d115f640c9034af1b65251d7a2d8a29d3862804a493f"
        ),
        "github_artifact_sha256": (
            "1c7beb33b143b9454e9074ab64c9755b389b72540b520e0822458d1e6de32a7f"
        ),
        "github_artifact_name": (
            "exp016-g1-source-v3-75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33-30439974088-1"
        ),
        "canonical_source_gate_receipt_sha256": (
            "c1e04a0b04b8e19dae8335f49a49744b66299a8d84d9f1e48b5c98236da2e98b"
        ),
        "canonical_source_gate_outer_result_sha256": (
            "301b6da185e99ba990f8c3a889b8d35c32ae98fb16282547e6d1beabbdabdf9c"
        ),
        "source_gate_status": "pass",
        "source_gate_outcome": "source-gate-passed",
    }.items():
        _exact_string(
            predecessor[key],
            expected,
            label=f"record.repository.qualified_g1_predecessor.{key}",
        )
    for key, expected in {
        "path_count": 206,
        "github_run_id": 30439974088,
        "github_run_attempt": 1,
        "github_job_id": 90536676339,
        "github_artifact_id": 8719024467,
        "github_artifact_size_bytes": 99864,
        "canonical_source_gate_receipt_replica": 1,
        "canonical_source_gate_receipt_size_bytes": 7767,
        "passed": 466,
        "failed": 0,
        "errors": 0,
        "skipped": 0,
        "deselected": 2,
    }.items():
        _exact_integer(
            predecessor[key],
            expected,
            label=f"record.repository.qualified_g1_predecessor.{key}",
        )
    for key in (
        "process_launched",
        "pytest_executed",
        "source_only",
        "immutable_and_qualified",
    ):
        _exact_bool(
            predecessor[key],
            True,
            label=f"record.repository.qualified_g1_predecessor.{key}",
        )
    predecessor_authorization = _keys(
        predecessor["authorization"],
        set(AUTHORIZATION),
        label="record.repository.qualified_g1_predecessor.authorization",
    )
    for key in AUTHORIZATION:
        _exact_bool(
            predecessor_authorization[key],
            False,
            label=(f"record.repository.qualified_g1_predecessor.authorization.{key}"),
        )

    tag = _keys(
        record["g1_tag_policy"],
        {
            "required_tag",
            "annotated_required",
            "signature_required",
            "g0_ancestry_required",
            "failed_g1_predecessor_ancestry_required",
            "qualified_g1_predecessor_ancestry_required",
            "contract_sha256_in_message_required",
            "manifest_sha256_in_message_required",
            "workflow_sha256_in_message_required",
            "pretag_workflow_sha256_in_message_required",
            "collection_ledger_sha256_in_message_required",
            "collection_receipt_sha256_in_message_required",
            "prior_failed_tag_object_in_message_required",
            "prior_failed_record_sha256_in_message_required",
            "hosted_pretag_evidence_in_message_required",
            "failed_v3_pretag_record_sha256_in_message_required",
            "prior_qualified_tag_object_in_message_required",
            "source_gate_status_in_message_required",
            "canonical_source_gate_receipt_replica_in_message_required",
            "canonical_source_gate_receipt_sha256_in_message_required",
            "canonical_source_gate_outer_result_sha256_in_message_required",
        },
        label="record.repository.g1_tag_policy",
    )
    _exact_string(
        tag["required_tag"],
        "private-g1-exp016-source-v4",
        label="record.repository.g1_tag_policy.required_tag",
    )
    _exact_bool(
        tag["signature_required"],
        False,
        label="record.repository.g1_tag_policy.signature_required",
    )
    for key in set(tag) - {"required_tag", "signature_required"}:
        _exact_bool(
            tag[key],
            True,
            label=f"record.repository.g1_tag_policy.{key}",
        )

    worktree = _keys(
        record["worktree_policy"],
        {
            "clean_required",
            "detached_head_required",
            "sparse_checkout_forbidden",
            "submodules_forbidden",
            "untracked_paths_forbidden",
        },
        label="record.repository.worktree_policy",
    )
    for key, item in worktree.items():
        _exact_bool(
            item,
            True,
            label=f"record.repository.worktree_policy.{key}",
        )

    bindings = _keys(
        record["control_bindings"],
        set(CONTROL_BINDING_PATHS),
        label="record.repository.control_bindings",
    )
    for role, expected_path in CONTROL_BINDING_PATHS.items():
        _validate_file_binding(
            bindings[role],
            label=f"record.repository.control_bindings.{role}",
            expected_path=expected_path,
        )

    locks = _keys(
        record["dependency_locks"],
        {
            "development",
            "runtime_constraints",
            "install_arguments",
            "expected_distributions",
        },
        label="record.repository.dependency_locks",
    )
    _validate_file_binding(
        locks["development"],
        label="record.repository.dependency_locks.development",
        expected_path="requirements/linux-py312-dev-formal.txt",
    )
    _validate_file_binding(
        locks["runtime_constraints"],
        label="record.repository.dependency_locks.runtime_constraints",
        expected_path="requirements/linux-py312-runtime-constraints.txt",
    )
    install_arguments = _string_array(
        locks["install_arguments"],
        label="record.repository.dependency_locks.install_arguments",
    )
    if install_arguments != [
        "--require-hashes",
        "--only-binary=:all:",
        "--no-deps",
    ]:
        raise ContractError("dependency-lock install arguments differ")

    distributions = locks["expected_distributions"]
    if type(distributions) is not list:
        raise ContractError("expected_distributions must be an array")
    actual_distributions: list[tuple[str, str]] = []
    for index, item in enumerate(distributions):
        binding = _keys(
            item,
            {"name", "version"},
            label=f"expected_distributions[{index}]",
        )
        actual_distributions.append(
            (
                _string(
                    binding["name"],
                    label=f"expected_distributions[{index}].name",
                    maximum=64,
                ),
                _string(
                    binding["version"],
                    label=f"expected_distributions[{index}].version",
                    maximum=64,
                ),
            )
        )
    if len(actual_distributions) != len(set(actual_distributions)):
        raise ContractError("expected_distributions must be unique")
    if tuple(actual_distributions) != EXPECTED_DISTRIBUTIONS:
        raise ContractError("expected_distributions differ from the frozen lock")

    documents = record["trust_documents"]
    if type(documents) is not list:
        raise ContractError("record.repository.trust_documents must be an array")
    actual_documents: list[tuple[str, str]] = []
    for index, item in enumerate(documents):
        binding = _keys(
            item,
            {"role", "path", "sha256"},
            label=f"record.repository.trust_documents[{index}]",
        )
        role = _string(
            binding["role"],
            label=f"record.repository.trust_documents[{index}].role",
            maximum=64,
        )
        path = _relative_posix_path(
            binding["path"],
            label=f"record.repository.trust_documents[{index}].path",
        )
        _sha(
            binding["sha256"],
            label=f"record.repository.trust_documents[{index}].sha256",
        )
        actual_documents.append((role, path))
    if len(actual_documents) != len(set(actual_documents)):
        raise ContractError("trust document bindings must be unique")
    if tuple(actual_documents) != TRUST_DOCUMENT_PATHS:
        raise ContractError("trust document bindings differ from the frozen set")


def _validate_source_manifest(value: object) -> None:
    record = _keys(
        value,
        {
            "path",
            "schema",
            "inventory_scope",
            "mode_scope",
            "hash_algorithm",
            "raw_sha256",
            "size_bytes",
            "entry_count",
            "records_digest_scope",
            "records_sha256",
            "control_paths_excluded_from_records",
        },
        label="record.source_manifest",
    )
    path = _relative_posix_path(
        record["path"],
        label="record.source_manifest.path",
    )
    if path != SOURCE_MANIFEST_PATH:
        raise ContractError("record.source_manifest.path differs")
    _exact_string(
        record["schema"],
        SOURCE_MANIFEST_SCHEMA,
        label="record.source_manifest.schema",
    )
    _exact_string(
        record["inventory_scope"],
        SOURCE_INVENTORY_SCOPE,
        label="record.source_manifest.inventory_scope",
    )
    _exact_string(
        record["mode_scope"],
        SOURCE_MODE_SCOPE,
        label="record.source_manifest.mode_scope",
    )
    _exact_string(
        record["hash_algorithm"],
        "sha256",
        label="record.source_manifest.hash_algorithm",
    )
    _sha(record["raw_sha256"], label="record.source_manifest.raw_sha256")
    _integer(
        record["size_bytes"],
        label="record.source_manifest.size_bytes",
        minimum=1,
        maximum=MAX_MANIFEST_BYTES,
    )
    _integer(
        record["entry_count"],
        label="record.source_manifest.entry_count",
        minimum=1,
        maximum=100_000,
    )
    _exact_string(
        record["records_digest_scope"],
        SOURCE_RECORDS_DIGEST_SCOPE,
        label="record.source_manifest.records_digest_scope",
    )
    _sha(
        record["records_sha256"],
        label="record.source_manifest.records_sha256",
    )
    exclusions = _string_array(
        record["control_paths_excluded_from_records"],
        label="record.source_manifest.control_paths_excluded_from_records",
        paths=True,
    )
    if exclusions != [CONTRACT_PATH, SOURCE_MANIFEST_PATH]:
        raise ContractError("source-manifest control exclusions differ")


def _validate_platform(value: object) -> None:
    record = _keys(
        value,
        {
            "os_release_id",
            "os_release_version_id",
            "architecture",
            "python_implementation",
            "python_version",
            "python_abi",
            "pytest_version",
            "locale",
        },
        label="record.platform",
    )
    expected = {
        "os_release_id": "ubuntu",
        "os_release_version_id": "24.04",
        "architecture": "x86_64",
        "python_implementation": "CPython",
        "python_version": "3.12.3",
        "python_abi": "cp312",
        "pytest_version": "9.1.1",
        "locale": "C.UTF-8",
    }
    for key, expected_value in expected.items():
        _exact_string(
            record[key],
            expected_value,
            label=f"record.platform.{key}",
        )


def _validate_selection(value: object) -> None:
    record = _keys(
        value,
        {
            "test_files",
            "deselected_nodes",
            "marker_expression",
            "pytest_config",
            "rootdir",
            "confcutdir",
            "noconftest",
            "plugin_autoload_disabled",
            "cacheprovider_disabled",
            "strict_config",
            "strict_markers",
            "warnings",
            "junit_family",
            "junit_suite_name",
        },
        label="record.selection",
    )
    test_files = _string_array(
        record["test_files"],
        label="record.selection.test_files",
        paths=True,
    )
    if tuple(test_files) != EXPECTED_TEST_FILES:
        raise ContractError("record.selection.test_files differ")
    deselected = _string_array(
        record["deselected_nodes"],
        label="record.selection.deselected_nodes",
    )
    if tuple(deselected) != EXPECTED_DESELECTED_NODES:
        raise ContractError("record.selection.deselected_nodes differ")
    for node in deselected:
        path, separator, name = node.partition("::")
        if (
            separator != "::"
            or not name
            or _relative_posix_path(path, label="deselected node path")
            not in test_files
        ):
            raise ContractError("a deselected node is outside the test selection")
    for key, expected in {
        "marker_expression": "not artifact_required",
        "pytest_config": "/dev/null",
        "rootdir": "{workspace}",
        "confcutdir": "{workspace}",
        "warnings": "error",
        "junit_family": "xunit2",
        "junit_suite_name": "exp016-g1-source-v4",
    }.items():
        _exact_string(
            record[key],
            expected,
            label=f"record.selection.{key}",
        )
    for key in (
        "noconftest",
        "plugin_autoload_disabled",
        "cacheprovider_disabled",
        "strict_config",
        "strict_markers",
    ):
        _exact_bool(record[key], True, label=f"record.selection.{key}")


def _validate_command(value: object) -> None:
    record = _keys(
        value,
        {"normalized_argv", "normalized_argv_sha256", "cwd", "shell"},
        label="record.command",
    )
    argv = _string_array(
        record["normalized_argv"],
        label="record.command.normalized_argv",
        unique=False,
    )
    if tuple(argv) != EXPECTED_NORMALIZED_ARGV:
        raise ContractError("record.command.normalized_argv differs")
    digest = _sha(
        record["normalized_argv_sha256"],
        label="record.command.normalized_argv_sha256",
    )
    if digest != _sha256(argv):
        raise ContractError("record.command normalized argv digest differs")
    _exact_string(record["cwd"], "{workspace}", label="record.command.cwd")
    _exact_bool(record["shell"], False, label="record.command.shell")


def _validate_environment(value: object) -> None:
    record = _keys(
        value,
        {
            "constructed_without_inheritance",
            "static_values",
            "dynamic_values",
            "expected_key_count",
            "canonical_template_sha256",
        },
        label="record.environment",
    )
    _exact_bool(
        record["constructed_without_inheritance"],
        True,
        label="record.environment.constructed_without_inheritance",
    )
    static_values = _keys(
        record["static_values"],
        set(FIXED_ENVIRONMENT),
        label="record.environment.static_values",
    )
    dynamic_values = _keys(
        record["dynamic_values"],
        set(DYNAMIC_ENVIRONMENT),
        label="record.environment.dynamic_values",
    )
    for key, expected in FIXED_ENVIRONMENT.items():
        _exact_string(
            static_values[key],
            expected,
            label=f"record.environment.static_values.{key}",
        )
    for key, expected in DYNAMIC_ENVIRONMENT.items():
        _exact_string(
            dynamic_values[key],
            expected,
            label=f"record.environment.dynamic_values.{key}",
        )
    if set(static_values) & set(dynamic_values):
        raise ContractError("static and dynamic environment keys overlap")
    expected_count = len(static_values) + len(dynamic_values)
    _exact_integer(
        record["expected_key_count"],
        expected_count,
        label="record.environment.expected_key_count",
    )
    digest = _sha(
        record["canonical_template_sha256"],
        label="record.environment.canonical_template_sha256",
    )
    template = dict(static_values)
    template.update(dynamic_values)
    if digest != _sha256(template):
        raise ContractError("record.environment template digest differs")


def _validate_limits(value: object) -> None:
    expected = {
        "max_contract_bytes": MAX_CONTRACT_BYTES,
        "max_manifest_bytes": MAX_MANIFEST_BYTES,
        "max_junit_bytes": MAX_JUNIT_BYTES,
        "max_stdout_bytes": MAX_STDOUT_BYTES,
        "max_stderr_bytes": MAX_STDERR_BYTES,
        "max_receipt_bytes": MAX_RECEIPT_BYTES,
        "max_xml_elements": MAX_XML_ELEMENTS,
        "max_xml_depth": MAX_XML_DEPTH,
        "pytest_timeout_seconds": PYTEST_TIMEOUT_SECONDS,
        "termination_grace_seconds": TERMINATION_GRACE_SECONDS,
    }
    record = _keys(value, set(expected), label="record.limits")
    for key, expected_value in expected.items():
        _exact_integer(
            record[key],
            expected_value,
            label=f"record.limits.{key}",
        )


def _validate_junit_ledger(value: object) -> None:
    record = _keys(
        value,
        {
            "collection_mode",
            "collection_ledger_path",
            "collection_ledger_raw_sha256",
            "collection_ledger_size_bytes",
            "collection_receipt_path",
            "collection_receipt_raw_sha256",
            "collection_receipt_size_bytes",
            "digest_scope",
            "nodeid_digest_scope",
            "nodeid_sha256",
            "expected_root",
            "expected_suite_count",
            "expected_suite_name",
            "expected_passed",
            "passed_testcase_tuples_sha256",
            "expected_failures",
            "expected_errors",
            "expected_skipped",
            "expected_disabled",
        },
        label="record.junit_ledger",
    )
    for key, expected in {
        "collection_mode": "pytest-collect-only-no-test-call-v1",
        "digest_scope": TESTCASE_DIGEST_SCOPE,
        "nodeid_digest_scope": NODEID_DIGEST_SCOPE,
        "expected_root": "testsuites",
        "expected_suite_name": "exp016-g1-source-v4",
    }.items():
        _exact_string(
            record[key],
            expected,
            label=f"record.junit_ledger.{key}",
        )
    ledger_path = _relative_posix_path(
        record["collection_ledger_path"],
        label="record.junit_ledger.collection_ledger_path",
    )
    if ledger_path != COLLECTION_LEDGER_PATH:
        raise ContractError("record.junit_ledger.collection_ledger_path differs")
    receipt_path = _relative_posix_path(
        record["collection_receipt_path"],
        label="record.junit_ledger.collection_receipt_path",
    )
    if receipt_path != COLLECTION_RECEIPT_PATH:
        raise ContractError("record.junit_ledger.collection_receipt_path differs")
    if ledger_path == receipt_path:
        raise ContractError("collection ledger and receipt paths must differ")

    for key in (
        "collection_ledger_raw_sha256",
        "collection_receipt_raw_sha256",
        "nodeid_sha256",
        "passed_testcase_tuples_sha256",
    ):
        _sha(record[key], label=f"record.junit_ledger.{key}")
    _integer(
        record["collection_ledger_size_bytes"],
        label="record.junit_ledger.collection_ledger_size_bytes",
        minimum=1,
        maximum=MAX_MANIFEST_BYTES,
    )
    _exact_integer(
        record["expected_suite_count"],
        1,
        label="record.junit_ledger.expected_suite_count",
    )
    _integer(
        record["collection_receipt_size_bytes"],
        label="record.junit_ledger.collection_receipt_size_bytes",
        minimum=1,
        maximum=MAX_RECEIPT_BYTES,
    )
    _integer(
        record["expected_passed"],
        label="record.junit_ledger.expected_passed",
        minimum=1,
        maximum=MAX_XML_ELEMENTS,
    )
    for key in (
        "expected_failures",
        "expected_errors",
        "expected_skipped",
        "expected_disabled",
    ):
        _exact_integer(record[key], 0, label=f"record.junit_ledger.{key}")


def _validate_receipt_policy(value: object) -> None:
    expected = {
        "fresh_receipt_path_required",
        "overwrite_forbidden",
        "terminal_failure_receipt_required",
        "pre_source_inventory_required",
        "post_source_inventory_required",
        "source_inventory_equality_required",
        "independent_outer_verification_required",
        "receipt_self_hash_forbidden",
        "external_receipt_sha256_required",
        "retain_all_attempts",
        "raw_junit_sha256_recorded",
        "runner_receipt_path_semantics",
    }
    record = _keys(value, expected, label="record.receipt_policy")
    _exact_string(
        record["runner_receipt_path_semantics"],
        RUNNER_RECEIPT_PATH_SEMANTICS,
        label="record.receipt_policy.runner_receipt_path_semantics",
    )
    for key, item in record.items():
        if key != "runner_receipt_path_semantics":
            _exact_bool(item, True, label=f"record.receipt_policy.{key}")


def _validate_authorization(value: object) -> None:
    record = _keys(value, set(AUTHORIZATION), label="record.authorization")
    for key in AUTHORIZATION:
        _exact_bool(record[key], False, label=f"record.authorization.{key}")


def _validate_record(value: object) -> dict[str, object]:
    record = _keys(
        value,
        {
            "schema",
            "version",
            "gate_id",
            "frozen_at_utc",
            "state",
            "claim_boundary",
            "owner",
            "repository",
            "source_manifest",
            "platform",
            "selection",
            "command",
            "environment",
            "limits",
            "junit_ledger",
            "receipt_policy",
            "authorization",
        },
        label="record",
    )
    _exact_string(record["schema"], RECORD_SCHEMA, label="record.schema")
    _exact_integer(record["version"], VERSION, label="record.version")
    _exact_string(record["gate_id"], GATE_ID, label="record.gate_id")
    _timestamp(record["frozen_at_utc"], label="record.frozen_at_utc")
    _exact_string(record["state"], FROZEN_STATE, label="record.state")
    _validate_claim_boundary(record["claim_boundary"])
    _validate_owner(record["owner"])
    _validate_repository(record["repository"])
    _validate_source_manifest(record["source_manifest"])
    _validate_platform(record["platform"])
    _validate_selection(record["selection"])
    _validate_command(record["command"])
    _validate_environment(record["environment"])
    _validate_limits(record["limits"])
    _validate_junit_ledger(record["junit_ledger"])
    _validate_receipt_policy(record["receipt_policy"])
    _validate_authorization(record["authorization"])
    return record


def _validate_envelope(value: object) -> dict[str, object]:
    envelope = _keys(
        value,
        {"schema", "version", "record", "record_sha256"},
        label="contract envelope",
    )
    _exact_string(envelope["schema"], SCHEMA, label="contract envelope.schema")
    _exact_integer(
        envelope["version"],
        VERSION,
        label="contract envelope.version",
    )
    record = _validate_record(envelope["record"])
    expected_digest = _sha256(record)
    supplied_digest = _sha(
        envelope["record_sha256"],
        label="contract envelope.record_sha256",
    )
    if supplied_digest != expected_digest:
        raise ContractError("contract envelope record SHA-256 differs")
    return envelope


def _snapshot(info: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        stat.S_IFMT(info.st_mode),
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _read_contract_bytes(path: Path) -> bytes:
    try:
        before = path.lstat()
    except OSError as error:
        raise ContractError("contract cannot be stated") from error
    if not stat.S_ISREG(before.st_mode):
        raise ContractError("contract must be a regular file, not a link")
    if before.st_size <= 0 or before.st_size > MAX_CONTRACT_BYTES:
        raise ContractError("contract size is outside the accepted envelope")

    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptor: int | None = None
    try:
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode) or _snapshot(opened) != _snapshot(before):
            raise ContractError("contract identity changed before opening")
        payload = bytearray()
        while len(payload) <= MAX_CONTRACT_BYTES:
            chunk = os.read(
                descriptor,
                min(1024 * 1024, MAX_CONTRACT_BYTES + 1 - len(payload)),
            )
            if not chunk:
                break
            payload.extend(chunk)
        after_read = os.fstat(descriptor)
    except ContractError:
        raise
    except OSError as error:
        raise ContractError("contract cannot be opened or read") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)

    try:
        after_path = path.lstat()
    except OSError as error:
        raise ContractError("contract disappeared after reading") from error
    if _snapshot(opened) != _snapshot(after_read) or _snapshot(opened) != _snapshot(
        after_path
    ):
        raise ContractError("contract identity or metadata changed while reading")
    if len(payload) != opened.st_size or len(payload) > MAX_CONTRACT_BYTES:
        raise ContractError("contract size changed or exceeds the limit")
    return bytes(payload)


def load_contract(path: str | Path) -> dict[str, object]:
    """Load one canonical v6 envelope and validate all static bindings."""

    payload = _read_contract_bytes(Path(path))
    if payload.startswith(b"\xef\xbb\xbf"):
        raise ContractError("contract UTF-8 BOM is forbidden")
    try:
        text = payload.decode("utf-8", errors="strict")
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_nonfinite,
        )
    except ContractError:
        raise
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ContractError("contract is not strict UTF-8 JSON") from error
    try:
        canonical = canonical_json_bytes(value)
    except (TypeError, ValueError) as error:
        raise ContractError(
            "contract cannot be represented as canonical JSON"
        ) from error
    if payload != canonical:
        raise ContractError(
            "contract bytes are noncanonical or contain a trailing newline"
        )
    return _validate_envelope(value)


def contract_record(contract: object) -> dict[str, object]:
    """Return the validated inner record from an already decoded envelope."""

    return _validate_envelope(contract)["record"]  # type: ignore[return-value]


__all__ = [
    "AUTHORIZATION",
    "CONTRACT_PATH",
    "COLLECTION_LEDGER_PATH",
    "COLLECTION_RECEIPT_PATH",
    "CONTROL_BINDING_PATHS",
    "ContractError",
    "DYNAMIC_ENVIRONMENT",
    "EXPECTED_DESELECTED_NODES",
    "EXPECTED_DISTRIBUTIONS",
    "EXPECTED_NORMALIZED_ARGV",
    "EXPECTED_OWNER",
    "EXPECTED_TEST_FILES",
    "FIXED_ENVIRONMENT",
    "FROZEN_STATE",
    "GATE_ID",
    "MAX_CONTRACT_BYTES",
    "MAX_JUNIT_BYTES",
    "MAX_MANIFEST_BYTES",
    "SOURCE_INVENTORY_SCOPE",
    "MAX_RECEIPT_BYTES",
    "MAX_STDERR_BYTES",
    "MAX_STDOUT_BYTES",
    "MAX_XML_DEPTH",
    "MAX_XML_ELEMENTS",
    "NODEID_DIGEST_SCOPE",
    "PYTEST_TIMEOUT_SECONDS",
    "RECORD_SCHEMA",
    "SCHEMA",
    "SOURCE_MANIFEST_PATH",
    "SOURCE_MANIFEST_SCHEMA",
    "SOURCE_MODE_SCOPE",
    "SOURCE_RECORDS_DIGEST_SCOPE",
    "TERMINATION_GRACE_SECONDS",
    "TESTCASE_DIGEST_SCOPE",
    "TRUST_DOCUMENT_PATHS",
    "VERSION",
    "canonical_json_bytes",
    "contract_record",
    "load_contract",
]
