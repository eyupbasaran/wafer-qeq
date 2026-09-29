"""Mint the canonical Experiment016 G1 v6 source-only contract.

The minter reads and verifies already-produced source evidence. It never runs
pytest, an SDK, a compiler, a simulator, or an experiment. The freeze timestamp
is an explicit input so identical source evidence and timestamps produce
identical contract bytes.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from copy import deepcopy
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import sys
import tempfile
from types import ModuleType


MAX_BOUND_FILE_BYTES = 64 * 1024 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")
DEPENDENCY_LOCK_PATHS = {
    "development": "requirements/linux-py312-dev-formal.txt",
    "runtime_constraints": "requirements/linux-py312-runtime-constraints.txt",
}


class MintError(ValueError):
    """The exact source-only contract cannot be assembled or published."""


def _load_sibling(filename: str, module_name: str) -> ModuleType:
    path = Path(__file__).resolve().with_name(filename)
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise MintError(f"required source verifier cannot be imported: {filename}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise MintError(
            f"required source verifier cannot be imported: {filename}"
        ) from error
    return module


_CONTRACT = _load_sibling(
    "exp016_g1_contract.py",
    "_waferqeq_exp016_g1_contract_for_minter",
)
_MANIFEST = _load_sibling(
    "build_exp016_g1_source_manifest.py",
    "_waferqeq_exp016_g1_manifest_for_minter",
)
_OUTER = _load_sibling(
    "verify_exp016_g1_source_receipt.py",
    "_waferqeq_exp016_g1_outer_for_minter",
)
_JUNIT = _load_sibling(
    "verify_exp016_g1_junit.py",
    "_waferqeq_exp016_g1_junit_for_minter",
)

_EXECUTING_TOOL_PATHS = {
    "minter": "tools/mint_exp016_g1_contract.py",
    "contract": "tools/exp016_g1_contract.py",
    "manifest": "tools/build_exp016_g1_source_manifest.py",
    "outer_verifier": "tools/verify_exp016_g1_source_receipt.py",
    "junit_verifier": "tools/verify_exp016_g1_junit.py",
}
_EXECUTING_TOOL_MODULES = {
    "contract": _CONTRACT,
    "manifest": _MANIFEST,
    "outer_verifier": _OUTER,
    "junit_verifier": _JUNIT,
}


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _snapshot(info: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        stat.S_IFMT(info.st_mode),
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _read_regular_bytes(
    path: Path,
    *,
    label: str,
    maximum: int,
) -> bytes:
    try:
        before = path.lstat()
    except OSError as error:
        raise MintError(f"{label} cannot be stated") from error
    if not stat.S_ISREG(before.st_mode):
        raise MintError(f"{label} must be a regular file, not a link")
    if before.st_size <= 0 or before.st_size > maximum:
        raise MintError(f"{label} size is outside the accepted envelope")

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
            raise MintError(f"{label} identity changed before opening")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > maximum:
                raise MintError(f"{label} exceeds the byte limit")
        after_read = os.fstat(descriptor)
    except MintError:
        raise
    except OSError as error:
        raise MintError(f"{label} cannot be opened or read") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)

    try:
        after_path = path.lstat()
    except OSError as error:
        raise MintError(f"{label} disappeared after reading") from error
    if _snapshot(opened) != _snapshot(after_read) or _snapshot(opened) != _snapshot(
        after_path
    ):
        raise MintError(f"{label} changed while reading")
    payload = b"".join(chunks)
    if len(payload) != opened.st_size:
        raise MintError(f"{label} size changed while reading")
    return payload


_EXECUTING_TOOL_IMPORT_STATE = {
    "minter": (
        Path(__file__).resolve(),
        _sha256(Path(__file__).resolve().read_bytes()),
    ),
    **{
        role: (
            Path(module.__file__).resolve(),
            _sha256(Path(module.__file__).resolve().read_bytes()),
        )
        for role, module in _EXECUTING_TOOL_MODULES.items()
    },
}


def _real_workspace(path: Path) -> Path:
    try:
        info = path.lstat()
    except OSError as error:
        raise MintError("workspace cannot be stated") from error
    if not stat.S_ISDIR(info.st_mode):
        raise MintError("workspace must be a real directory, not a link")
    root = path.resolve(strict=True)
    if root != path.absolute():
        raise MintError("workspace path must be direct and canonical")
    return root


def _workspace_file(
    workspace: Path,
    relative: str,
    *,
    label: str,
    maximum: int = MAX_BOUND_FILE_BYTES,
) -> tuple[Path, bytes]:
    path = workspace.joinpath(*PurePosixPath(relative).parts)
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError) as error:
        raise MintError(f"{label} escapes the workspace") from error
    if resolved != path:
        raise MintError(f"{label} path is indirect")
    return path, _read_regular_bytes(path, label=label, maximum=maximum)


def _require_executing_tool_residency(workspace: Path) -> None:
    if set(_EXECUTING_TOOL_IMPORT_STATE) != set(_EXECUTING_TOOL_PATHS):
        raise MintError("executing tool residency map differs")
    for role, relative in _EXECUTING_TOOL_PATHS.items():
        expected = workspace.joinpath(*PurePosixPath(relative).parts)
        actual, imported_sha256 = _EXECUTING_TOOL_IMPORT_STATE[role]
        try:
            resolved = expected.resolve(strict=True)
            resolved.relative_to(workspace)
        except (OSError, ValueError) as error:
            raise MintError(f"executing {role} tool escapes the workspace") from error
        if resolved != expected or actual != expected:
            raise MintError(f"executing {role} tool is not workspace-resident")
        payload = _read_regular_bytes(
            expected,
            label=f"executing {role} tool",
            maximum=MAX_BOUND_FILE_BYTES,
        )
        if _sha256(payload) != imported_sha256:
            raise MintError(f"executing {role} tool changed after import")


def _contract_output_path(workspace: Path) -> Path:
    parts = PurePosixPath(_CONTRACT.CONTRACT_PATH).parts
    parent = workspace.joinpath(*parts[:-1])
    try:
        parent_info = parent.lstat()
        resolved_parent = parent.resolve(strict=True)
        resolved_parent.relative_to(workspace)
    except (OSError, ValueError) as error:
        raise MintError(
            "contract parent directory is absent or escapes workspace"
        ) from error
    if not stat.S_ISDIR(parent_info.st_mode) or resolved_parent != parent:
        raise MintError("contract parent must be a direct real directory")
    return parent / parts[-1]


def _validated_hash_map(
    value: Mapping[str, str],
    *,
    expected: set[str],
    label: str,
) -> dict[str, str]:
    if not isinstance(value, Mapping) or set(value) != expected:
        raise MintError(f"{label} key set differs")
    result: dict[str, str] = {}
    for key in sorted(expected):
        digest = value[key]
        if type(digest) is not str or SHA256.fullmatch(digest) is None:
            raise MintError(f"{label}.{key} must be lowercase SHA-256")
        result[key] = digest
    return result


def assemble_contract(
    *,
    frozen_at_utc: str,
    source_manifest_binding: Mapping[str, object],
    junit_ledger_binding: Mapping[str, object],
    control_sha256: Mapping[str, str],
    dependency_lock_sha256: Mapping[str, str],
    trust_document_sha256: Mapping[str, str],
) -> dict[str, object]:
    """Purely assemble and strict-validate one canonical v6 envelope."""

    control_hashes = _validated_hash_map(
        control_sha256,
        expected=set(_CONTRACT.CONTROL_BINDING_PATHS),
        label="control_sha256",
    )
    lock_hashes = _validated_hash_map(
        dependency_lock_sha256,
        expected=set(DEPENDENCY_LOCK_PATHS),
        label="dependency_lock_sha256",
    )
    trust_roles = {role for role, _path in _CONTRACT.TRUST_DOCUMENT_PATHS}
    trust_hashes = _validated_hash_map(
        trust_document_sha256,
        expected=trust_roles,
        label="trust_document_sha256",
    )
    if not isinstance(source_manifest_binding, Mapping):
        raise MintError("source_manifest_binding must be a mapping")
    if not isinstance(junit_ledger_binding, Mapping):
        raise MintError("junit_ledger_binding must be a mapping")

    environment_template = dict(_CONTRACT.FIXED_ENVIRONMENT)
    environment_template.update(_CONTRACT.DYNAMIC_ENVIRONMENT)
    normalized_argv = list(_CONTRACT.EXPECTED_NORMALIZED_ARGV)
    record: dict[str, object] = {
        "schema": _CONTRACT.RECORD_SCHEMA,
        "version": _CONTRACT.VERSION,
        "gate_id": _CONTRACT.GATE_ID,
        "frozen_at_utc": frozen_at_utc,
        "state": _CONTRACT.FROZEN_STATE,
        "claim_boundary": {
            "boundary": "non-hostile dedicated-VM scientific reproducibility",
            "gate_scope": "source-and-protocol-freeze",
            "source_only": True,
            "external_sdk_or_simulator_invocation_allowed": False,
            "malicious_same_uid_tamper_resistance_claimed": False,
            "malicious_root_tamper_resistance_claimed": False,
            "performance_evidence_allowed": False,
        },
        "owner": dict(_CONTRACT.EXPECTED_OWNER),
        "repository": {
            "origin": "https://github.com/eyupbasaran/wafer-qeq.git",
            "visibility": "private",
            "g0_parent": {
                "tag": "private-g0-source-v2",
                "tag_object": "c12837f173799602ae19e7232279c9ec08cb610a",
                "commit": "a29d94637e2e4cab3c217ad6f28db26f588dde14",
                "tree": "f7993213ffc9836cbed716ecb44096e252abb395",
                "path_count": 106,
            },
            "qualified_g1_predecessor": {
                "tag": "private-g1-exp016-source-v3",
                "tag_object": "7fa1b0842d6886ada38cbb14c09da9c647e70dff",
                "commit": "75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33",
                "tree": "c5956848fb52d45e2d47e3d8a086fe6c04dec8d6",
                "path_count": 206,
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
                "github_run_id": 30439974088,
                "github_run_attempt": 1,
                "github_job_id": 90536676339,
                "github_artifact_id": 8719024467,
                "github_artifact_name": (
                    "exp016-g1-source-v3-"
                    "75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33-30439974088-1"
                ),
                "github_artifact_sha256": (
                    "1c7beb33b143b9454e9074ab64c9755b389b72540b520e0822458d1e6de32a7f"
                ),
                "github_artifact_size_bytes": 99864,
                "canonical_source_gate_receipt_replica": 1,
                "canonical_source_gate_receipt_sha256": (
                    "c1e04a0b04b8e19dae8335f49a49744b66299a8d84d9f1e48b5c98236da2e98b"
                ),
                "canonical_source_gate_receipt_size_bytes": 7767,
                "canonical_source_gate_outer_result_sha256": (
                    "301b6da185e99ba990f8c3a889b8d35c32ae98fb16282547e6d1beabbdabdf9c"
                ),
                "source_gate_status": "pass",
                "source_gate_outcome": "source-gate-passed",
                "process_launched": True,
                "pytest_executed": True,
                "passed": 466,
                "failed": 0,
                "errors": 0,
                "skipped": 0,
                "deselected": 2,
                "source_only": True,
                "authorization": dict(_CONTRACT.AUTHORIZATION),
                "immutable_and_qualified": True,
            },
            "g1_tag_policy": {
                "required_tag": "private-g1-exp016-source-v4",
                "annotated_required": True,
                "signature_required": False,
                "g0_ancestry_required": True,
                "failed_g1_predecessor_ancestry_required": True,
                "qualified_g1_predecessor_ancestry_required": True,
                "contract_sha256_in_message_required": True,
                "manifest_sha256_in_message_required": True,
                "workflow_sha256_in_message_required": True,
                "pretag_workflow_sha256_in_message_required": True,
                "collection_ledger_sha256_in_message_required": True,
                "collection_receipt_sha256_in_message_required": True,
                "prior_failed_tag_object_in_message_required": True,
                "prior_failed_record_sha256_in_message_required": True,
                "hosted_pretag_evidence_in_message_required": True,
                "failed_v3_pretag_record_sha256_in_message_required": True,
                "prior_qualified_tag_object_in_message_required": True,
                "source_gate_status_in_message_required": True,
                "canonical_source_gate_receipt_replica_in_message_required": True,
                "canonical_source_gate_receipt_sha256_in_message_required": True,
                "canonical_source_gate_outer_result_sha256_in_message_required": True,
            },
            "worktree_policy": {
                "clean_required": True,
                "detached_head_required": True,
                "sparse_checkout_forbidden": True,
                "submodules_forbidden": True,
                "untracked_paths_forbidden": True,
            },
            "control_bindings": {
                role: {
                    "path": path,
                    "sha256": control_hashes[role],
                }
                for role, path in _CONTRACT.CONTROL_BINDING_PATHS.items()
            },
            "dependency_locks": {
                "development": {
                    "path": DEPENDENCY_LOCK_PATHS["development"],
                    "sha256": lock_hashes["development"],
                },
                "runtime_constraints": {
                    "path": DEPENDENCY_LOCK_PATHS["runtime_constraints"],
                    "sha256": lock_hashes["runtime_constraints"],
                },
                "install_arguments": [
                    "--require-hashes",
                    "--only-binary=:all:",
                    "--no-deps",
                ],
                "expected_distributions": [
                    {"name": name, "version": version}
                    for name, version in _CONTRACT.EXPECTED_DISTRIBUTIONS
                ],
            },
            "trust_documents": [
                {
                    "role": role,
                    "path": path,
                    "sha256": trust_hashes[role],
                }
                for role, path in _CONTRACT.TRUST_DOCUMENT_PATHS
            ],
        },
        "source_manifest": deepcopy(dict(source_manifest_binding)),
        "platform": {
            "os_release_id": "ubuntu",
            "os_release_version_id": "24.04",
            "architecture": "x86_64",
            "python_implementation": "CPython",
            "python_version": "3.12.3",
            "python_abi": "cp312",
            "pytest_version": "9.1.1",
            "locale": "C.UTF-8",
        },
        "selection": {
            "test_files": list(_CONTRACT.EXPECTED_TEST_FILES),
            "deselected_nodes": list(_CONTRACT.EXPECTED_DESELECTED_NODES),
            "marker_expression": "not artifact_required",
            "pytest_config": "/dev/null",
            "rootdir": "{workspace}",
            "confcutdir": "{workspace}",
            "noconftest": True,
            "plugin_autoload_disabled": True,
            "cacheprovider_disabled": True,
            "strict_config": True,
            "strict_markers": True,
            "warnings": "error",
            "junit_family": "xunit2",
            "junit_suite_name": "exp016-g1-source-v4",
        },
        "command": {
            "normalized_argv": normalized_argv,
            "normalized_argv_sha256": _sha256(
                _CONTRACT.canonical_json_bytes(normalized_argv)
            ),
            "cwd": "{workspace}",
            "shell": False,
        },
        "environment": {
            "constructed_without_inheritance": True,
            "static_values": dict(_CONTRACT.FIXED_ENVIRONMENT),
            "dynamic_values": dict(_CONTRACT.DYNAMIC_ENVIRONMENT),
            "expected_key_count": len(environment_template),
            "canonical_template_sha256": _sha256(
                _CONTRACT.canonical_json_bytes(environment_template)
            ),
        },
        "limits": {
            "max_contract_bytes": _CONTRACT.MAX_CONTRACT_BYTES,
            "max_manifest_bytes": _CONTRACT.MAX_MANIFEST_BYTES,
            "max_junit_bytes": _CONTRACT.MAX_JUNIT_BYTES,
            "max_stdout_bytes": _CONTRACT.MAX_STDOUT_BYTES,
            "max_stderr_bytes": _CONTRACT.MAX_STDERR_BYTES,
            "max_receipt_bytes": _CONTRACT.MAX_RECEIPT_BYTES,
            "max_xml_elements": _CONTRACT.MAX_XML_ELEMENTS,
            "max_xml_depth": _CONTRACT.MAX_XML_DEPTH,
            "pytest_timeout_seconds": _CONTRACT.PYTEST_TIMEOUT_SECONDS,
            "termination_grace_seconds": _CONTRACT.TERMINATION_GRACE_SECONDS,
        },
        "junit_ledger": deepcopy(dict(junit_ledger_binding)),
        "receipt_policy": {
            "fresh_receipt_path_required": True,
            "overwrite_forbidden": True,
            "terminal_failure_receipt_required": True,
            "pre_source_inventory_required": True,
            "post_source_inventory_required": True,
            "source_inventory_equality_required": True,
            "independent_outer_verification_required": True,
            "receipt_self_hash_forbidden": True,
            "external_receipt_sha256_required": True,
            "retain_all_attempts": True,
            "raw_junit_sha256_recorded": True,
            "runner_receipt_path_semantics": (_CONTRACT.RUNNER_RECEIPT_PATH_SEMANTICS),
        },
        "authorization": dict(_CONTRACT.AUTHORIZATION),
    }
    envelope: dict[str, object] = {
        "schema": _CONTRACT.SCHEMA,
        "version": _CONTRACT.VERSION,
        "record": record,
        "record_sha256": _sha256(_CONTRACT.canonical_json_bytes(record)),
    }
    try:
        _CONTRACT.contract_record(envelope)
    except _CONTRACT.ContractError as error:
        raise MintError(f"assembled contract is invalid: {error}") from error
    return envelope


def _manifest_binding(
    workspace: Path,
) -> tuple[
    dict[str, object],
    bytes,
    dict[str, dict[str, object]],
]:
    _path, payload = _workspace_file(
        workspace,
        _CONTRACT.SOURCE_MANIFEST_PATH,
        label="source manifest",
        maximum=_CONTRACT.MAX_MANIFEST_BYTES,
    )
    try:
        header, records = _MANIFEST.parse_manifest_bytes(payload)
        verification = _MANIFEST.verify_workspace(workspace, payload)
    except _MANIFEST.ManifestError as error:
        raise MintError(f"source manifest rejected: {error}") from error
    expected_exclusions = [
        _CONTRACT.CONTRACT_PATH,
        _CONTRACT.SOURCE_MANIFEST_PATH,
    ]
    if header.get("control_paths_excluded_from_records") != expected_exclusions:
        raise MintError("source manifest control exclusions differ")
    expected_verification = {
        "entry_count": header["entry_count"],
        "records_sha256": header["records_sha256"],
        "raw_sha256": _sha256(payload),
        "size_bytes": len(payload),
    }
    if verification != expected_verification:
        raise MintError("source manifest verification summary differs")
    records_by_path = {record["path"]: record for record in records}
    if len(records_by_path) != len(records):
        raise MintError("source manifest contains duplicate file records")
    return (
        {
            "path": _CONTRACT.SOURCE_MANIFEST_PATH,
            "schema": header["schema"],
            "inventory_scope": header["inventory_scope"],
            "mode_scope": header["mode_scope"],
            "hash_algorithm": header["hash_algorithm"],
            "raw_sha256": expected_verification["raw_sha256"],
            "size_bytes": expected_verification["size_bytes"],
            "entry_count": expected_verification["entry_count"],
            "records_digest_scope": header["records_digest_scope"],
            "records_sha256": expected_verification["records_sha256"],
            "control_paths_excluded_from_records": expected_exclusions,
        },
        payload,
        records_by_path,
    )


def _require_manifest_file_binding(
    records: Mapping[str, Mapping[str, object]],
    *,
    relative: str,
    payload: bytes,
    label: str,
) -> None:
    record = records.get(relative)
    if (
        not isinstance(record, Mapping)
        or record.get("size_bytes") != len(payload)
        or record.get("sha256") != _sha256(payload)
    ):
        raise MintError(f"{label} differs from its source-manifest record")


def _junit_ledger_binding(
    workspace: Path,
    manifest_records: Mapping[str, Mapping[str, object]],
) -> tuple[dict[str, object], bytes, bytes]:
    _ledger_path, ledger_raw = _workspace_file(
        workspace,
        _CONTRACT.COLLECTION_LEDGER_PATH,
        label="collection ledger",
        maximum=_CONTRACT.MAX_MANIFEST_BYTES,
    )
    _receipt_path, receipt_raw = _workspace_file(
        workspace,
        _CONTRACT.COLLECTION_RECEIPT_PATH,
        label="collection receipt",
        maximum=_CONTRACT.MAX_RECEIPT_BYTES,
    )
    _require_manifest_file_binding(
        manifest_records,
        relative=_CONTRACT.COLLECTION_LEDGER_PATH,
        payload=ledger_raw,
        label="collection ledger",
    )
    _require_manifest_file_binding(
        manifest_records,
        relative=_CONTRACT.COLLECTION_RECEIPT_PATH,
        payload=receipt_raw,
        label="collection receipt",
    )
    try:
        header, records = _OUTER._parse_collection_ledger(ledger_raw)
    except _OUTER.ReceiptError as error:
        raise MintError(f"collection ledger rejected: {error}") from error
    return (
        {
            "collection_mode": header["collection_mode"],
            "collection_ledger_path": _CONTRACT.COLLECTION_LEDGER_PATH,
            "collection_ledger_raw_sha256": _sha256(ledger_raw),
            "collection_ledger_size_bytes": len(ledger_raw),
            "collection_receipt_path": _CONTRACT.COLLECTION_RECEIPT_PATH,
            "collection_receipt_raw_sha256": _sha256(receipt_raw),
            "collection_receipt_size_bytes": len(receipt_raw),
            "digest_scope": header["tuple_digest_scope"],
            "nodeid_digest_scope": header["nodeid_digest_scope"],
            "nodeid_sha256": header["nodeid_sha256"],
            "expected_root": "testsuites",
            "expected_suite_count": 1,
            "expected_suite_name": header["suite_name"],
            "expected_passed": len(records),
            "passed_testcase_tuples_sha256": header["tuple_sha256"],
            "expected_failures": 0,
            "expected_errors": 0,
            "expected_skipped": 0,
            "expected_disabled": 0,
        },
        ledger_raw,
        receipt_raw,
    )


def _hash_bound_files(
    workspace: Path,
    manifest_records: Mapping[str, Mapping[str, object]],
) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    control_hashes: dict[str, str] = {}
    for role, relative in _CONTRACT.CONTROL_BINDING_PATHS.items():
        _path, payload = _workspace_file(
            workspace,
            relative,
            label=f"control source {role}",
        )
        _require_manifest_file_binding(
            manifest_records,
            relative=relative,
            payload=payload,
            label=f"control source {role}",
        )
        control_hashes[role] = _sha256(payload)

    lock_hashes: dict[str, str] = {}
    for role, relative in DEPENDENCY_LOCK_PATHS.items():
        _path, payload = _workspace_file(
            workspace,
            relative,
            label=f"dependency lock {role}",
        )
        _require_manifest_file_binding(
            manifest_records,
            relative=relative,
            payload=payload,
            label=f"dependency lock {role}",
        )
        lock_hashes[role] = _sha256(payload)

    trust_hashes: dict[str, str] = {}
    for role, relative in _CONTRACT.TRUST_DOCUMENT_PATHS:
        _path, payload = _workspace_file(
            workspace,
            relative,
            label=f"trust document {role}",
        )
        _require_manifest_file_binding(
            manifest_records,
            relative=relative,
            payload=payload,
            label=f"trust document {role}",
        )
        trust_hashes[role] = _sha256(payload)
    return control_hashes, lock_hashes, trust_hashes


def build_contract_bytes(
    workspace: str | Path,
    *,
    frozen_at_utc: str,
) -> tuple[bytes, dict[str, object]]:
    """Verify one workspace and return deterministic contract bytes/envelope."""

    root = _real_workspace(Path(workspace))
    output = _contract_output_path(root)
    if output.exists() or output.is_symlink():
        raise MintError("contract output already exists")
    manifest_binding, _manifest_raw, manifest_records = _manifest_binding(root)
    ledger_binding, _ledger_raw, _receipt_raw = _junit_ledger_binding(
        root,
        manifest_records,
    )
    control_hashes, lock_hashes, trust_hashes = _hash_bound_files(
        root,
        manifest_records,
    )
    envelope = assemble_contract(
        frozen_at_utc=frozen_at_utc,
        source_manifest_binding=manifest_binding,
        junit_ledger_binding=ledger_binding,
        control_sha256=control_hashes,
        dependency_lock_sha256=lock_hashes,
        trust_document_sha256=trust_hashes,
    )
    record = _CONTRACT.contract_record(envelope)
    try:
        verified_records = _JUNIT._validate_collection_artifacts(root, record)
    except _JUNIT.GateError as error:
        raise MintError(f"collection evidence rejected: {error}") from error
    if len(verified_records) != ledger_binding["expected_passed"]:
        raise MintError("collection evidence count changed during verification")
    payload = _CONTRACT.canonical_json_bytes(envelope)
    if (
        not payload
        or len(payload) > _CONTRACT.MAX_CONTRACT_BYTES
        or not payload.isascii()
        or payload.endswith(b"\n")
    ):
        raise MintError("assembled contract bytes differ from the canonical envelope")
    return payload, envelope


def _atomic_create_contract(
    output: Path,
    payload: bytes,
    envelope: Mapping[str, object],
) -> None:
    if output.exists() or output.is_symlink():
        raise MintError("contract output already exists")
    descriptor, temporary_name = tempfile.mkstemp(
        dir=output.parent,
        prefix=f".{output.name}.",
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            temporary_loaded = _CONTRACT.load_contract(temporary)
        except _CONTRACT.ContractError as error:
            raise MintError(f"temporary contract rejected: {error}") from error
        if temporary_loaded != envelope:
            raise MintError("temporary strict-load result differs")
        if output.exists() or output.is_symlink():
            raise MintError("contract output already exists")
        try:
            os.link(temporary, output)
        except FileExistsError as error:
            raise MintError("contract output already exists") from error
        except OSError as error:
            raise MintError(
                "contract cannot be atomically linked into place"
            ) from error
        try:
            loaded = _CONTRACT.load_contract(output)
        except _CONTRACT.ContractError as error:
            raise MintError(f"published contract rejected: {error}") from error
        final_payload = _read_regular_bytes(
            output,
            label="published contract",
            maximum=_CONTRACT.MAX_CONTRACT_BYTES,
        )
        if loaded != envelope or final_payload != payload:
            raise MintError("published contract bytes or strict-load result differ")
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


def mint_contract(
    workspace: str | Path,
    *,
    frozen_at_utc: str,
) -> dict[str, object]:
    """Verify, atomically create, and strict-load the exact contract path."""

    root = _real_workspace(Path(workspace))
    output = _contract_output_path(root)
    if output.exists() or output.is_symlink():
        raise MintError("contract output already exists")
    _require_executing_tool_residency(root)
    payload, envelope = build_contract_bytes(
        root,
        frozen_at_utc=frozen_at_utc,
    )
    _atomic_create_contract(output, payload, envelope)
    return {
        "status": "minted",
        "contract_path": _CONTRACT.CONTRACT_PATH,
        "contract_size_bytes": len(payload),
        "contract_sha256": _sha256(payload),
        "record_sha256": envelope["record_sha256"],
    }


def _validate_cli_host(
    *,
    os_name: str,
    sys_platform: str,
    architecture: str,
    python_implementation: str,
    python_version: tuple[int, int, int],
    pytest_version: str,
    os_release: Mapping[str, str],
) -> None:
    if os_name != "posix" or not sys_platform.startswith("linux"):
        raise MintError("CLI minting requires Linux/POSIX")
    if architecture != "x86_64":
        raise MintError("CLI minting requires x86_64")
    if python_implementation != "cpython" or python_version != (3, 12, 3):
        raise MintError("CLI minting requires exact CPython 3.12.3")
    if pytest_version != "9.1.1":
        raise MintError("CLI minting requires pytest 9.1.1")
    if os_release.get("ID") != "ubuntu" or os_release.get("VERSION_ID") != "24.04":
        raise MintError("CLI minting requires Ubuntu 24.04")


def _require_cli_host() -> None:
    if os.name != "posix" or not sys.platform.startswith("linux"):
        raise MintError("CLI minting requires Linux/POSIX")
    try:
        pytest_version = importlib.metadata.version("pytest")
    except importlib.metadata.PackageNotFoundError as error:
        raise MintError("CLI minting requires pytest 9.1.1") from error
    release: dict[str, str] = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                release[key] = value.strip('"')
    except OSError as error:
        raise MintError("CLI cannot read /etc/os-release") from error
    _validate_cli_host(
        os_name=os.name,
        sys_platform=sys.platform,
        architecture=platform.machine(),
        python_implementation=sys.implementation.name,
        python_version=sys.version_info[:3],
        pytest_version=pytest_version,
        os_release=release,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--frozen-at-utc", required=True)
    args = parser.parse_args(argv)
    try:
        _require_cli_host()
        result = mint_contract(
            args.workspace,
            frozen_at_utc=args.frozen_at_utc,
        )
    except (MintError, OSError, ValueError) as error:
        message = " ".join(str(error).split())[:512]
        print(f"G1 contract mint rejected: {message}", file=sys.stderr)
        return 2
    print(json.dumps(result, allow_nan=False, sort_keys=True))
    return 0


__all__ = [
    "DEPENDENCY_LOCK_PATHS",
    "MintError",
    "assemble_contract",
    "build_contract_bytes",
    "mint_contract",
]


if __name__ == "__main__":
    raise SystemExit(main())
