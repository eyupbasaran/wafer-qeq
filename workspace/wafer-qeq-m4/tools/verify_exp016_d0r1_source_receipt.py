"""Independently verify an Experiment016 D0R1 source-gate receipt.

Offline verification checks the retained receipt and three sibling artifacts
but is intentionally nonqualifying.  Live verification additionally
reconstructs the contract, all bound files, source manifest, workspace
inventory, and read-only Git custody.  This module does not import the source
gate or any compiler-observation producer.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path, PurePosixPath
from types import ModuleType

RECEIPT_SCHEMA = "waferqeq.experiment016.d0r1-source-gate-receipt.v1"
RESULT_SCHEMA = "waferqeq.experiment016.d0r1-source-gate-verification.v1"
CONTRACT_SCHEMA = "waferqeq.exp016.d0r1-compiler-observation-contract.v1"
MANIFEST_SCHEMA = "waferqeq.exp016.g1-source-manifest.v2"
RECEIPT_VERSION = 1
RESULT_VERSION = 1
CONTRACT_VERSION = 1
MANIFEST_VERSION = 2

CONTRACT_PATH = "provenance/d0r1/exp016-d0r1-compiler-observation-contract-v1.json"
CONTRACT_BUILDER_PATH = "tools/build_exp016_d0r1_contract.py"
MANIFEST_PATH = "provenance/d0r1/exp016-d0r1-source-manifest-v1.jsonl"
SOURCE_GATE_PATH = "tools/run_exp016_d0r1_source_gate.py"
OUTER_VERIFIER_PATH = "tools/verify_exp016_d0r1_source_receipt.py"
MANIFEST_TOOL_PATH = "tools/build_exp016_g1_source_manifest.py"
PROTOCOL_PATH = (
    "experiments/016_generic_csl_backend/"
    "D0R1_COMPILER_OBSERVATION_PROTOCOL_2026-07-30.md"
)
GENERIC_EVIDENCE_PATHS = {
    "closure_record": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-record-v1.json"),
    "receipt": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.json"),
    "receipt_sidecar": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.sha256"),
    "same_host_verification": (
        "provenance/d0r1/exp016-d0r1-compat-v1-run-001-live-verification.json"
    ),
}

EXPECTED_ORIGIN = "https://github.com/eyupbasaran/wafer-qeq.git"
EXPECTED_BRANCH = "agent/private-d0r1-exp016-source-v1"
EXPECTED_SOURCE_TAG = "private-d0r1-exp016-source-v1"
EXPECTED_QUALIFICATION_TAG = "private-d0r1-exp016-qualified-v1"
EXPECTED_COMPATIBILITY_TAG = "private-d0r1-exp016-compat-source-v1"
TAGGER_IDENTITY = "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>"
SOURCE_TAG_NARRATIVE = "WaferQEq Experiment016 D0R1 source v1."
SOURCE_TAG_FIELD_ORDER = (
    "d0r1-source-pretag-status",
    "source-tag-commit",
    "source-tag-tree",
    "compatibility-tag-object",
    "compatibility-tag-commit",
    "compatibility-tag-tree",
    "contract-sha256",
    "source-manifest-sha256",
    "protocol-sha256",
    "generic-compat-receipt-sha256",
    "generic-compat-sidecar-sha256",
    "generic-compat-live-verification-sha256",
    "generic-compat-closure-record-sha256",
    "pretag-run-id",
    "pretag-run-attempt",
    "designated-replica",
    "pretag-designated-receipt-sha256",
    "pretag-designated-outer-result-sha256",
    *(
        f"pretag-artifact-replica-{replica}-{field}"
        for replica in (1, 2, 3)
        for field in ("id", "name", "digest", "size-bytes")
    ),
)
SOURCE_ARTIFACT_NAME_TEMPLATE = (
    "exp016-d0r1-source-v1-pretag-replica-<replica>-<commit-b>-<pretag-run-id>-1"
)
REQUIRED_HISTORICAL_TAGS = {
    "private-d0-exp016-source-v3",
    "private-d0-exp016-qualified-v3",
}
EXACT_A_TO_B_ADD_ONLY_ALLOWLIST = tuple(
    sorted({CONTRACT_PATH, MANIFEST_PATH, *GENERIC_EVIDENCE_PATHS.values()})
)

D0R1_AUTHORITY = {
    "chemistry_claim": False,
    "compile_promotion": False,
    "compiler_observation": True,
    "cycle_claim": False,
    "execution": False,
    "independent_scientific_result": False,
    "materialization": False,
    "performance_claim": False,
    "production_claim": False,
    "runtime_launch": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "trusted_compile": False,
    "wse_launch": False,
}
SOURCE_ONLY_AUTHORITY = {name: False for name in D0R1_AUTHORITY}
COMMIT_B_POLICY = {
    "clean_head": True,
    "direct_child_of_commit_a": True,
    "identity_source": "realized-by-pretag-receipts-and-annotated-source-tag",
    "literal_self_reference_forbidden": True,
}
REQUIRED_CONTROL_PATHS = {
    "compat_closure_record_builder": (
        "tools/build_exp016_d0r1_compat_closure_record.py"
    ),
    "contract_builder": CONTRACT_BUILDER_PATH,
    "compiler_fact_parser": (
        "experiments/016_generic_csl_backend/compiler_facts_v2.py"
    ),
    "g1l_collector": "tools/run_exp016_g1l_host_qualification.py",
    "g1l_contract": "experiments/016_generic_csl_backend/g1l_contract.py",
    "g1l_frozen_contract": ("provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"),
    "g1l_verifier": "tools/verify_exp016_g1l_host_qualification_receipt.py",
    "generic_compatibility_plan": (
        "provenance/d0r1/exp016-d0r1-generic-compat-probe-plan-v1.json"
    ),
    "generic_compatibility_runner": ("tools/run_exp016_d0r1_generic_compat_probe.py"),
    "generic_compatibility_verifier": (
        "tools/verify_exp016_d0r1_generic_compat_receipt.py"
    ),
    "outcome_aware_importer": (
        "experiments/016_generic_csl_backend/observe_compile_v3.py"
    ),
    "pretag_workflow": ".github/workflows/exp016-d0r1-source-v1-pretag.yml",
    "source_gate": SOURCE_GATE_PATH,
    "source_manifest_builder": MANIFEST_TOOL_PATH,
    "source_receipt_verifier": OUTER_VERIFIER_PATH,
    "tagged_workflow": ".github/workflows/exp016-d0r1-source-v1.yml",
    "target_contract_module": ("experiments/016_generic_csl_backend/d0r1_contract.py"),
    "target_runner": "tools/run_exp016_d0r1_compiler_observation.py",
    "target_verifier": ("tools/verify_exp016_d0r1_compiler_observation_receipt.py"),
    "version_probe": "tools/exp016_cslc_version_probe_v1",
    "worker": "experiments/016_generic_csl_backend/compile_development.py",
}

D0R1_SOURCE_FILES = (
    "experiments/016_generic_csl_backend/audit_compile.py",
    "experiments/016_generic_csl_backend/compiler_facts_v2.py",
    "experiments/016_generic_csl_backend/compile_development.py",
    "experiments/016_generic_csl_backend/d0_contract.py",
    "experiments/016_generic_csl_backend/d0r1_contract.py",
    "experiments/016_generic_csl_backend/descriptor_2d_v2/csl_candidate_v1/candidate.py",
    "experiments/016_generic_csl_backend/g1l_contract.py",
    "experiments/016_generic_csl_backend/observe_compile_v3.py",
    "tools/build_exp016_d0r1_compat_closure_record.py",
    "tools/build_exp016_d0r1_contract.py",
    MANIFEST_TOOL_PATH,
    "tools/run_exp016_d0_compiler_observation.py",
    "tools/run_exp016_d0r1_compiler_observation.py",
    "tools/run_exp016_d0r1_generic_compat_probe.py",
    "tools/run_exp016_g1l_host_qualification.py",
    "tools/verify_exp016_d0_compiler_observation_receipt.py",
    "tools/verify_exp016_d0r1_compiler_observation_receipt.py",
    "tools/verify_exp016_d0r1_generic_compat_receipt.py",
    "tools/verify_exp016_g1l_host_qualification_receipt.py",
    SOURCE_GATE_PATH,
    OUTER_VERIFIER_PATH,
)
D0R1_TEST_FILES = (
    "tests/test_experiment016_compile_audit.py",
    "tests/test_experiment016_compile_development.py",
    "tests/test_experiment016_compiler_facts_v2.py",
    "tests/test_experiment016_csl_source.py",
    "tests/test_experiment016_d0_contract.py",
    "tests/test_experiment016_d0_receipt_verifier.py",
    "tests/test_experiment016_d0_runner.py",
    "tests/test_experiment016_d0_v3_consumed_failure_record.py",
    "tests/test_experiment016_d0r1_compat_closure_record_builder.py",
    "tests/test_experiment016_d0r1_contract.py",
    "tests/test_experiment016_d0r1_contract_builder.py",
    "tests/test_experiment016_d0r1_generic_compat_probe.py",
    "tests/test_experiment016_d0r1_generic_compat_verifier.py",
    "tests/test_experiment016_d0r1_receipt_verifier.py",
    "tests/test_experiment016_d0r1_repair_certificate.py",
    "tests/test_experiment016_d0r1_runner.py",
    "tests/test_experiment016_d0r1_source_controls.py",
    "tests/test_experiment016_d0r1_source_gate.py",
    "tests/test_experiment016_descriptor_2d_csl_candidate_v1.py",
    "tests/test_experiment016_g1l_contract.py",
    "tests/test_experiment016_g1l_receipt_verifier.py",
    "tests/test_experiment016_g1l_version_probe.py",
    "tests/test_experiment016_observe_compile_v3.py",
)
RUFF_FILES = D0R1_SOURCE_FILES + D0R1_TEST_FILES
RUFF_EXTEND_PER_FILE_IGNORES = (
    (
        "experiments/016_generic_csl_backend/compiler_facts_v2.py",
        ("I001", "RUF007", "PIE810", "B023", "RUF022"),
    ),
    (
        "experiments/016_generic_csl_backend/descriptor_2d_v2/csl_candidate_v1/candidate.py",
        ("I001",),
    ),
    (
        "experiments/016_generic_csl_backend/g1l_contract.py",
        ("I001", "SIM102"),
    ),
    (
        "tools/build_exp016_g1_source_manifest.py",
        ("I001",),
    ),
    (
        "tools/run_exp016_g1l_host_qualification.py",
        ("I001", "UP035", "PYI034", "B009", "UP022", "BLE001"),
    ),
    (
        "tools/verify_exp016_g1l_host_qualification_receipt.py",
        ("I001", "DTZ007", "UP022", "EXE001"),
    ),
)
COMMAND_NAMES = ("ruff-check", "ruff-format-check", "pytest-collect", "pytest")
PYTEST_MARKER_REGISTRATION = (
    "artifact_required: requires an external content-addressed artifact"
)
PYTEST_MARK_EXPRESSION = "not artifact_required"
PYTEST_NODEID_SCOPE = "sha256-of-sorted-utf8-nodeids-with-lf-v1"
ARTIFACT_REQUIRED_NODEID = (
    "tests/test_experiment016_compiler_facts_v2.py::"
    "test_retained_gate_e_archive_direct_formats_hashes_and_queue_decoder"
)
EXPECTED_PYTEST_DESELECTED_COUNT = 1
EXPECTED_PYTEST_SKIPPED_NODEIDS = (
    (
        "tests/test_experiment016_observe_compile_v3.py::"
        "test_optional_exact_extracted_historical_failure_replay"
    ),
)
# Frozen from an isolated compiler-free collection on Ubuntu 24.04 with
# Python 3.12 after artifact-required deselection and Python ordinal sorting.
EXPECTED_PYTEST_NODEID_COUNT = 844
EXPECTED_PYTEST_NODEIDS_SHA256 = (
    "5e8559fd28b27593050e9404e19b05d3aa09b6d6b16bf13fee0c17c5d222166a"
)

FIXED_ENVIRONMENT = {
    "LANG": "C.UTF-8",
    "LC_ALL": "C.UTF-8",
    "PYTHONHASHSEED": "0",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONIOENCODING": "utf-8",
    "PYTHONNOUSERSITE": "1",
    "PYTHONUTF8": "1",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    "TZ": "UTC",
}
SOURCE_MODE_SCOPE = (
    "regular-file-mode-normalized-to-100755-if-any-execute-bit-else-100644-v1"
)
SOURCE_RECORDS_SCOPE = "sha256-of-sorted-canonical-ascii-json-file-records-with-lf-v1"
SOURCE_INVENTORY_SCOPE = (
    "all-regular-workspace-files-except-dot-git-and-two-control-files-v1"
)

SOURCE_QUALIFICATION_KEYS = {
    "state",
    "repository",
    "source_manifest",
    "protocol",
    "generic_compatibility_evidence",
    "control_bindings",
}
REPOSITORY_POLICY_KEYS = {
    "visibility",
    "origin",
    "branch",
    "source_tag",
    "qualification_tag",
    "compatibility_tag",
    "compatibility_tag_object",
    "commit_a",
    "tree_a",
    "commit_b_policy",
    "a_to_b_add_only_allowlist",
    "historical_tags",
}
FILE_BINDING_KEYS = {"mode_octal", "path", "sha256", "size_bytes"}
MANIFEST_BINDING_KEYS = {
    "path",
    "sha256",
    "records_sha256",
    "size_bytes",
    "entry_count",
}
HISTORICAL_TAG_KEYS = {"tag", "tag_object", "commit", "tree"}
RECEIPT_KEYS = {
    "authority",
    "bound_files",
    "commands",
    "contract",
    "errors",
    "finished_utc",
    "junit",
    "mode",
    "outcome",
    "receipt_path",
    "repository",
    "schema",
    "source_inventory",
    "source_only",
    "started_utc",
    "status",
    "stderr",
    "stdout",
    "version",
    "workspace",
}
COMMAND_KEYS = {
    "argv",
    "cleanup_error",
    "cwd",
    "ended_utc",
    "environment_sha256",
    "execution_error",
    "launched",
    "name",
    "returncode",
    "shell",
    "signal",
    "started_utc",
    "stderr",
    "stdout",
    "timed_out",
    "timeout_seconds",
}
GIT_KEYS = {
    "a_to_b_add_only_allowlist",
    "branch",
    "clean",
    "commit_a",
    "commit_b",
    "compatibility_tag",
    "diff_matches",
    "exact_tags_at_b",
    "historical_tags",
    "mode",
    "origin",
    "qualification_tag",
    "qualification_tag_absent",
    "source_tag",
    "source_tag_fields",
    "source_tag_object",
    "tree_a",
    "tree_b",
}

HEX40 = re.compile(r"[0-9a-f]{40}")
HEX64 = re.compile(r"[0-9a-f]{64}")
PYTEST_COLLECTION_SUMMARY = re.compile(
    r"(?P<selected>[1-9][0-9]*)/(?P<total>[1-9][0-9]*) tests? collected "
    r"\((?P<deselected>[1-9][0-9]*) deselected\) in "
    r"[0-9]+(?:\.[0-9]+)?s"
)
UTC_MICROSECONDS = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z")
RUFF_TIMEOUT_SECONDS = 300
PYTEST_TIMEOUT_SECONDS = 900
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
MAX_CONTRACT_BYTES = 4 * 1024 * 1024
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_TAG_BYTES = 32 * 1024
MAX_EVIDENCE_BYTES = 32 * 1024 * 1024
MAX_SOURCE_FILE_BYTES = 128 * 1024 * 1024
MAX_SOURCE_FILES = 100_000
MAX_SOURCE_TOTAL_BYTES = 8 * 1024 * 1024 * 1024
MAX_XML_ELEMENTS = 100_000
MAX_XML_DEPTH = 16
MAX_GIT_BYTES = 4 * 1024 * 1024
GIT_TIMEOUT_SECONDS = 30


class VerificationError(ValueError):
    """A D0R1 source receipt or one of its bindings is not exact."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _reject(code: str, message: str) -> None:
    raise VerificationError(code, message)


def _canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError) as error:
        raise VerificationError("E109", "value is not canonical JSON") from error


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            _reject("E121", "JSON contains a duplicate object field")
        result[key] = value
    return result


def _reject_constant(_value: str) -> None:
    _reject("E122", "JSON contains a non-finite number")


def _reject_float(_value: str) -> None:
    _reject("E123", "JSON floating-point values are forbidden")


def _parse_canonical_json(payload: bytes, *, label: str) -> dict[str, object]:
    try:
        text = payload.decode("ascii")
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except VerificationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        _reject("E120", f"{label} is not strict ASCII JSON")
    if not isinstance(value, dict):
        _reject("E120", f"{label} root is not an object")
    if payload != _canonical_json_bytes(value) + b"\n":
        _reject("E129", f"{label} is not canonical ASCII JSON plus one LF")
    return value


def _snapshot(info: os.stat_result) -> tuple[int, ...]:
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_mode),
        int(info.st_nlink),
        int(info.st_size),
        int(getattr(info, "st_mtime_ns", 0)),
        int(getattr(info, "st_ctime_ns", 0)),
    )


def _read_regular(
    path: Path,
    *,
    label: str,
    maximum: int,
    allow_empty: bool = False,
) -> tuple[bytes, os.stat_result]:
    try:
        before = path.lstat()
    except OSError:
        _reject("E110", f"{label} cannot be stated")
    if (
        stat.S_ISLNK(before.st_mode)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or before.st_size < 0
        or before.st_size > maximum
        or (not allow_empty and before.st_size == 0)
    ):
        _reject("E111", f"{label} is unsafe or outside its byte bound")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor: int | None = None
    try:
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        if _snapshot(opened) != _snapshot(before):
            _reject("E112", f"{label} identity changed before opening")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > maximum:
                _reject("E111", f"{label} exceeds its byte bound")
        after = os.fstat(descriptor)
    except VerificationError:
        raise
    except OSError:
        _reject("E113", f"{label} cannot be opened or read")
    finally:
        if descriptor is not None:
            os.close(descriptor)
    try:
        after_path = path.lstat()
    except OSError:
        _reject("E114", f"{label} disappeared while reading")
    if (
        _snapshot(opened) != _snapshot(after)
        or _snapshot(opened) != _snapshot(after_path)
        or total != opened.st_size
    ):
        _reject("E115", f"{label} changed while reading")
    return b"".join(chunks), opened


def _load_contract_builder(
    workspace: Path,
) -> tuple[ModuleType, bytes, dict[str, object]]:
    builder_path = workspace / Path(*PurePosixPath(CONTRACT_BUILDER_PATH).parts)
    try:
        resolved = builder_path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError):
        _reject("E356", "contract builder is outside the live workspace")
    if resolved != builder_path:
        _reject("E356", "contract builder is not the exact workspace file")
    payload, info = _read_regular(
        builder_path,
        label="live D0R1 contract builder",
        maximum=MAX_SOURCE_FILE_BYTES,
    )
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_d0r1_contract_builder_for_outer_verifier",
        builder_path,
    )
    if spec is None or spec.loader is None:
        _reject("E356", "live D0R1 contract builder cannot be imported")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception:  # noqa: BLE001 - any import failure rejects
        _reject("E356", "live D0R1 contract builder cannot be imported")
    finally:
        sys.dont_write_bytecode = previous
    if not callable(getattr(module, "parse_contract_bytes", None)):
        _reject("E356", "live D0R1 contract-builder parser is absent")
    mode = f"{stat.S_IMODE(info.st_mode):04o}"
    if os.name != "posix":
        mode = "0644"
    identity: dict[str, object] = {
        "mode_octal": mode,
        "path": CONTRACT_BUILDER_PATH,
        "sha256": _sha256(payload),
        "size_bytes": len(payload),
    }
    return module, payload, identity


def _validate_source_tag_policy(contract: dict[str, object]) -> None:
    custody = contract.get("custody")
    if not isinstance(custody, dict):
        _reject("E356", "D0R1 custody is absent")
    expected_source_policy = {
        "annotated": True,
        "artifact_name_template": SOURCE_ARTIFACT_NAME_TEMPLATE,
        "binds_realized_b": True,
        "designated_replica": 1,
        "field_order": list(SOURCE_TAG_FIELD_ORDER),
        "narrative": SOURCE_TAG_NARRATIVE,
        "replicas": 3,
        "tagger_identity": TAGGER_IDENTITY,
    }
    qualification_policy = custody.get("qualification_tag_policy")
    if (
        custody.get("tagger_identity") != TAGGER_IDENTITY
        or custody.get("source_tag_policy") != expected_source_policy
        or not isinstance(qualification_policy, dict)
        or qualification_policy.get("tagger_identity") != TAGGER_IDENTITY
    ):
        _reject("E356", "D0R1 annotated-tag custody policy differs")


def _exact_keys(
    value: object,
    expected: set[str],
    *,
    code: str,
    label: str,
) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != expected:
        _reject(code, f"{label} field shape differs")
    return value


def _safe_relative(value: object, *, code: str, label: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 8192
        or "\\" in value
        or value.startswith("/")
        or value.endswith("/")
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        _reject(code, f"{label} is not a canonical relative POSIX path")
    path = PurePosixPath(value)
    if (
        path.as_posix() != value
        or not path.parts
        or any(part in {"", ".", ".."} for part in path.parts)
        or path.parts[0] == ".git"
    ):
        _reject(code, f"{label} is not a canonical relative POSIX path")
    return value


def _oid(value: object, *, code: str, label: str) -> str:
    if not isinstance(value, str) or HEX40.fullmatch(value) is None:
        _reject(code, f"{label} is not a lowercase Git object ID")
    return value


def _digest(value: object, *, code: str, label: str) -> str:
    if not isinstance(value, str) or HEX64.fullmatch(value) is None:
        _reject(code, f"{label} is not lowercase SHA-256")
    return value


def _timestamp(value: object, *, code: str, label: str) -> datetime:
    if not isinstance(value, str) or UTC_MICROSECONDS.fullmatch(value) is None:
        _reject(code, f"{label} is not canonical UTC microseconds")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%f%z")
    except ValueError:
        _reject(code, f"{label} is not a real UTC timestamp")


def _recorded_sibling(receipt_path: str, role: str) -> str:
    receipt = (
        PurePosixPath(receipt_path)
        if receipt_path.startswith("/")
        else Path(receipt_path)
    )
    suffixes = {
        "junit": ".junit.xml",
        "stdout": ".stdout.txt",
        "stderr": ".stderr.txt",
    }
    suffix = ".receipt.json"
    stem = (
        receipt.name[: -len(suffix)] if receipt.name.endswith(suffix) else receipt.stem
    )
    return str(receipt.with_name(stem + suffixes[role]))


def _actual_sibling(receipt_path: Path, role: str) -> Path:
    suffixes = {
        "junit": ".junit.xml",
        "stdout": ".stdout.txt",
        "stderr": ".stderr.txt",
    }
    suffix = ".receipt.json"
    stem = (
        receipt_path.name[: -len(suffix)]
        if receipt_path.name.endswith(suffix)
        else receipt_path.stem
    )
    return receipt_path.with_name(stem + suffixes[role])


def _validate_binding(
    value: object,
    *,
    expected_path: str | None,
    code: str,
    label: str,
) -> dict[str, object]:
    binding = _exact_keys(value, FILE_BINDING_KEYS, code=code, label=label)
    relative = _safe_relative(binding["path"], code=code, label=f"{label} path")
    if expected_path is not None and relative != expected_path:
        _reject(code, f"{label} path differs")
    if binding["mode_octal"] not in {"0644", "0755"}:
        _reject(code, f"{label} mode differs")
    _digest(binding["sha256"], code=code, label=f"{label} digest")
    if type(binding["size_bytes"]) is not int or binding["size_bytes"] < 0:
        _reject(code, f"{label} size differs")
    return binding


def _validate_contract(value: dict[str, object]) -> dict[str, object]:
    if (
        value.get("schema") != CONTRACT_SCHEMA
        or value.get("version") != CONTRACT_VERSION
        or value.get("authority") != D0R1_AUTHORITY
    ):
        _reject("E320", "D0R1 contract schema/version/authority differs")
    qualification = _exact_keys(
        value.get("source_qualification"),
        SOURCE_QUALIFICATION_KEYS,
        code="E320",
        label="source-qualification policy",
    )
    if not isinstance(qualification["state"], str) or not qualification["state"]:
        _reject("E320", "source-qualification state differs")
    repository = _exact_keys(
        qualification["repository"],
        REPOSITORY_POLICY_KEYS,
        code="E321",
        label="repository policy",
    )
    fixed = {
        "visibility": "private",
        "origin": EXPECTED_ORIGIN,
        "branch": EXPECTED_BRANCH,
        "source_tag": EXPECTED_SOURCE_TAG,
        "qualification_tag": EXPECTED_QUALIFICATION_TAG,
        "compatibility_tag": EXPECTED_COMPATIBILITY_TAG,
        "commit_b_policy": COMMIT_B_POLICY,
    }
    if any(repository.get(name) != expected for name, expected in fixed.items()):
        _reject("E321", "repository policy identity differs")
    for name in ("compatibility_tag_object", "commit_a", "tree_a"):
        _oid(repository[name], code="E321", label=name)
    allowlist = repository["a_to_b_add_only_allowlist"]
    if not isinstance(allowlist, list):
        _reject("E321", "A..B allowlist differs")
    normalized = [
        _safe_relative(item, code="E321", label="A..B allowlist path")
        for item in allowlist
    ]
    if tuple(normalized) != EXACT_A_TO_B_ADD_ONLY_ALLOWLIST:
        _reject("E321", "A..B allowlist is not the exact six-path closure")
    historical = repository["historical_tags"]
    if not isinstance(historical, list) or not historical:
        _reject("E321", "historical-tag policy differs")
    names: list[str] = []
    for item in historical:
        record = _exact_keys(
            item,
            HISTORICAL_TAG_KEYS,
            code="E321",
            label="historical tag",
        )
        tag = record["tag"]
        if not isinstance(tag, str) or not tag:
            _reject("E321", "historical tag name differs")
        names.append(tag)
        for name in ("tag_object", "commit", "tree"):
            _oid(record[name], code="E321", label=f"historical {name}")
    if names != sorted(set(names)) or not REQUIRED_HISTORICAL_TAGS.issubset(names):
        _reject("E321", "historical tags are not closed and ordered")

    manifest = _exact_keys(
        qualification["source_manifest"],
        MANIFEST_BINDING_KEYS,
        code="E322",
        label="source-manifest binding",
    )
    if manifest["path"] != MANIFEST_PATH:
        _reject("E322", "source-manifest path differs")
    for name in ("sha256", "records_sha256"):
        _digest(manifest[name], code="E322", label=f"manifest {name}")
    for name in ("size_bytes", "entry_count"):
        if type(manifest[name]) is not int or manifest[name] <= 0:
            _reject("E322", f"manifest {name} differs")
    _validate_binding(
        qualification["protocol"],
        expected_path=PROTOCOL_PATH,
        code="E323",
        label="protocol binding",
    )
    generic = _exact_keys(
        qualification["generic_compatibility_evidence"],
        set(GENERIC_EVIDENCE_PATHS),
        code="E323",
        label="generic evidence",
    )
    for role, path in sorted(GENERIC_EVIDENCE_PATHS.items()):
        _validate_binding(
            generic[role],
            expected_path=path,
            code="E323",
            label=f"generic evidence {role}",
        )
    controls = qualification["control_bindings"]
    if not isinstance(controls, dict) or not set(REQUIRED_CONTROL_PATHS).issubset(
        controls
    ):
        _reject("E324", "required control bindings are absent")
    control_paths: list[str] = []
    for role, binding in controls.items():
        if not isinstance(role, str) or re.fullmatch(r"[a-z][a-z0-9_]*", role) is None:
            _reject("E324", "control role differs")
        validated = _validate_binding(
            binding,
            expected_path=REQUIRED_CONTROL_PATHS.get(role),
            code="E324",
            label=f"control {role}",
        )
        control_paths.append(str(validated["path"]))
    all_bound_paths = [
        str(qualification["protocol"]["path"]),
        *(str(item["path"]) for item in generic.values()),
        *control_paths,
    ]
    if len(all_bound_paths) != len(set(all_bound_paths)) or {
        CONTRACT_PATH,
        MANIFEST_PATH,
    }.intersection(all_bound_paths):
        _reject("E324", "bound-file paths are not distinct and acyclic")
    return qualification


def _file_identity(
    value: object,
    *,
    expected_path: str,
    payload: bytes | None,
    code: str,
    label: str,
    exists: bool = False,
) -> dict[str, object]:
    keys = {"path", "sha256", "size_bytes"} | ({"exists"} if exists else set())
    record = _exact_keys(value, keys, code=code, label=label)
    if exists and record["exists"] is not True:
        _reject(code, f"{label} does not attest an existing file")
    if record["path"] != expected_path:
        _reject(code, f"{label} path differs")
    _digest(record["sha256"], code=code, label=f"{label} digest")
    if type(record["size_bytes"]) is not int or record["size_bytes"] < 0:
        _reject(code, f"{label} size differs")
    if payload is not None and (
        record["size_bytes"] != len(payload) or record["sha256"] != _sha256(payload)
    ):
        _reject(code, f"{label} byte identity differs")
    return record


def _nodeids_sha256(nodeids: tuple[str, ...]) -> str:
    return _sha256("".join(f"{nodeid}\n" for nodeid in nodeids).encode("utf-8"))


def _validate_nodeids(nodeids: list[str], *, code: str, label: str) -> tuple[str, ...]:
    selected_files = set(D0R1_TEST_FILES)
    for nodeid in nodeids:
        path, separator, test_name = nodeid.partition("::")
        if (
            not separator
            or not test_name
            or path not in selected_files
            or nodeid != nodeid.strip()
            or any(ord(character) < 32 or ord(character) == 127 for character in nodeid)
        ):
            _reject(code, f"{label} contains an invalid nodeid")
    ordered = tuple(sorted(nodeids))
    if len(ordered) != len(set(ordered)):
        _reject(code, f"{label} contains duplicate nodeids")
    if ARTIFACT_REQUIRED_NODEID in ordered:
        _reject(code, f"{label} includes the artifact-required test")
    if (
        len(ordered) != EXPECTED_PYTEST_NODEID_COUNT
        or _nodeids_sha256(ordered) != EXPECTED_PYTEST_NODEIDS_SHA256
    ):
        _reject(code, f"{label} differs from the frozen nodeid selection")
    return ordered


def _validate_pytest_collection(stdout: bytes, stderr: bytes) -> tuple[str, ...]:
    if stderr:
        _reject("E226", "pytest collection wrote to stderr")
    if not stdout or b"\r" in stdout or b"\0" in stdout:
        _reject("E226", "pytest collection stdout encoding differs")
    try:
        lines = stdout.decode("utf-8", errors="strict").splitlines()
    except UnicodeDecodeError:
        _reject("E226", "pytest collection stdout is not UTF-8")
    summaries = [
        (index, PYTEST_COLLECTION_SUMMARY.fullmatch(line))
        for index, line in enumerate(lines)
        if PYTEST_COLLECTION_SUMMARY.fullmatch(line) is not None
    ]
    if len(summaries) != 1 or summaries[0][0] != len(lines) - 1:
        _reject("E226", "pytest collection summary differs")
    summary = summaries[0][1]
    assert summary is not None
    nodeids = [line for line in lines[:-1] if line]
    ordered = _validate_nodeids(
        nodeids,
        code="E226",
        label="pytest collection",
    )
    selected = int(summary.group("selected"))
    total = int(summary.group("total"))
    deselected = int(summary.group("deselected"))
    if (
        selected != len(ordered)
        or deselected != EXPECTED_PYTEST_DESELECTED_COUNT
        or total != selected + deselected
    ):
        _reject("E226", "pytest collection counters differ")
    return ordered


def _junit_nodeid(testcase: ET.Element) -> str:
    classname = testcase.attrib.get("classname")
    name = testcase.attrib.get("name")
    if (
        not classname
        or not name
        or any(
            character in value
            for value in (classname, name)
            for character in ("\r", "\n", "\0")
        )
    ):
        _reject("E214", "retained JUnit testcase identity is malformed")
    prefixes = sorted(
        (
            (path.removesuffix(".py").replace("/", "."), path)
            for path in D0R1_TEST_FILES
        ),
        key=lambda item: len(item[0]),
        reverse=True,
    )
    for module, path in prefixes:
        if classname == module:
            scopes: list[str] = []
        elif classname.startswith(f"{module}."):
            scopes = classname[len(module) + 1 :].split(".")
            if any(not scope or "::" in scope for scope in scopes):
                _reject("E214", "retained JUnit testcase scope is malformed")
        else:
            continue
        return "::".join((path, *scopes, name))
    _reject("E214", "retained JUnit testcase module is outside the selection")


def _validate_junit(
    payload: bytes,
    value: object,
    expected_path: str,
    *,
    collection_nodeids: tuple[str, ...],
) -> None:
    record = _exact_keys(
        value,
        {
            "collection_nodeids_equal",
            "exists",
            "path",
            "sha256",
            "size_bytes",
            "tests",
            "failures",
            "errors",
            "skipped",
            "nodeid_count",
            "nodeid_scope",
            "nodeids",
            "nodeids_sha256",
            "skipped_nodeids",
        },
        code="E210",
        label="receipt JUnit",
    )
    if (
        record["exists"] is not True
        or record["path"] != expected_path
        or record["size_bytes"] != len(payload)
        or record["sha256"] != _sha256(payload)
        or b"<!DOCTYPE" in payload.upper()
        or b"<!ENTITY" in payload.upper()
    ):
        _reject("E210", "receipt JUnit identity differs")
    try:
        root = ET.fromstring(payload)
    except ET.ParseError:
        _reject("E211", "retained JUnit is not well-formed XML")
    if root.tag == "testsuite":
        suites = [root]
    elif root.tag == "testsuites":
        suites = list(root.findall("testsuite"))
        if len(suites) != len(list(root)):
            _reject("E212", "retained JUnit has an unexpected root child")
    else:
        _reject("E212", "retained JUnit root differs")
    if len(suites) != 1 or suites[0].attrib.get("name") != "exp016-d0r1-source-v1":
        _reject("E212", "retained JUnit suite identity differs")
    element_count = 0

    def visit(element: ET.Element, depth: int) -> None:
        nonlocal element_count
        if depth > MAX_XML_DEPTH:
            _reject("E213", "retained JUnit nesting exceeds its bound")
        element_count += 1
        if element_count > MAX_XML_ELEMENTS:
            _reject("E213", "retained JUnit element count exceeds its bound")
        for child in element:
            visit(child, depth + 1)

    visit(root, 0)
    totals: dict[str, int] = {}
    try:
        for field in ("tests", "failures", "errors", "skipped"):
            totals[field] = sum(int(suite.attrib.get(field, "0")) for suite in suites)
    except (TypeError, ValueError):
        _reject("E214", "retained JUnit counters are malformed")
    if (
        totals["tests"] <= 0
        or totals["failures"] != 0
        or totals["errors"] != 0
        or any(record[name] != totals[name] for name in totals)
    ):
        _reject("E214", "retained JUnit pass counters differ")
    testcases = suites[0].findall("testcase")
    observed_skips = 0
    junit_nodeids: list[str] = []
    skipped_nodeids: list[str] = []
    for testcase in testcases:
        children = list(testcase)
        if any(child.tag in {"failure", "error"} for child in children):
            _reject("E214", "retained JUnit contains a nonpassing testcase")
        nodeid = _junit_nodeid(testcase)
        junit_nodeids.append(nodeid)
        skip_count = sum(child.tag == "skipped" for child in children)
        if skip_count > 1:
            _reject("E214", "retained JUnit testcase has duplicate skip records")
        observed_skips += skip_count
        if skip_count:
            skipped_nodeids.append(nodeid)
    if len(testcases) != totals["tests"] or observed_skips != totals["skipped"]:
        _reject("E214", "retained JUnit testcase or skip count differs")
    ordered = _validate_nodeids(
        junit_nodeids,
        code="E214",
        label="retained JUnit",
    )
    ordered_skips = tuple(sorted(skipped_nodeids))
    if (
        ordered != collection_nodeids
        or ordered_skips != EXPECTED_PYTEST_SKIPPED_NODEIDS
        or totals["tests"] - totals["skipped"] <= 0
        or record["collection_nodeids_equal"] is not True
        or record["nodeid_count"] != len(ordered)
        or record["nodeid_scope"] != PYTEST_NODEID_SCOPE
        or record["nodeids"] != list(ordered)
        or record["nodeids_sha256"] != _nodeids_sha256(ordered)
        or record["skipped_nodeids"] != list(ordered_skips)
    ):
        _reject("E214", "retained JUnit does not close the collected selection")


def _parent_text(value: str) -> str:
    return (
        str(PurePosixPath(value).parent)
        if value.startswith("/")
        else str(Path(value).parent)
    )


def _join_text(value: str, child: str) -> str:
    return (
        str(PurePosixPath(value) / child)
        if value.startswith("/")
        else str(Path(value) / child)
    )


def _validate_commands(
    value: object,
    *,
    workspace_text: str,
    stdout_raw: bytes,
    stderr_raw: bytes,
    gate_start: datetime,
    gate_finish: datetime,
) -> tuple[str, ...]:
    if not isinstance(value, list) or len(value) != len(COMMAND_NAMES):
        _reject("E220", "receipt command count differs")
    commands = [
        _exact_keys(item, COMMAND_KEYS, code="E220", label="receipt command")
        for item in value
    ]
    if [item["name"] for item in commands] != list(COMMAND_NAMES):
        _reject("E220", "receipt command order differs")
    python = commands[0]["argv"][0] if isinstance(commands[0]["argv"], list) else None
    if not isinstance(python, str) or not python:
        _reject("E221", "receipt Python path differs")
    expected_ruff_ignores = [
        argument
        for path, codes in RUFF_EXTEND_PER_FILE_IGNORES
        for argument in (
            "--extend-per-file-ignores",
            ",".join(f"{path}:{code}" for code in codes),
        )
    ]
    expected_ruff = (
        [
            python,
            "-B",
            "-m",
            "ruff",
            "check",
            "--no-cache",
            *expected_ruff_ignores,
            *RUFF_FILES,
        ],
        [
            python,
            "-B",
            "-m",
            "ruff",
            "format",
            "--check",
            "--no-cache",
            *RUFF_FILES,
        ],
    )
    if (
        commands[0]["argv"] != expected_ruff[0]
        or commands[1]["argv"] != expected_ruff[1]
    ):
        _reject("E221", "receipt Ruff argv differs")
    pytest_argv = commands[3]["argv"]
    if not isinstance(pytest_argv, list):
        _reject("E221", "receipt pytest argv differs")
    common = [
        python,
        "-B",
        "-m",
        "pytest",
        "-c",
        "/dev/null",
        f"--rootdir={workspace_text}",
        f"--confcutdir={workspace_text}",
        "-q",
        "--noconftest",
        "--strict-config",
        "--strict-markers",
        "-o",
        f"markers={PYTEST_MARKER_REGISTRATION}",
        "-m",
        PYTEST_MARK_EXPRESSION,
        "-p",
        "no:cacheprovider",
        "-W",
        "error",
        "--color=no",
    ]
    junit_arguments = [
        item
        for item in pytest_argv
        if isinstance(item, str) and item.startswith("--junitxml=")
    ]
    if len(junit_arguments) != 1:
        _reject("E221", "receipt pytest evidence arguments differ")
    temporary_root = _parent_text(junit_arguments[0].split("=", 1)[1])
    expected_collect = [
        *common,
        "--collect-only",
        f"--basetemp={_join_text(temporary_root, 'pytest-collect-basetemp')}",
        *D0R1_TEST_FILES,
    ]
    expected_pytest = [
        *common,
        "-o",
        "junit_family=xunit2",
        "-o",
        "junit_suite_name=exp016-d0r1-source-v1",
        "-o",
        "junit_logging=no",
        f"--basetemp={_join_text(temporary_root, 'pytest-basetemp')}",
        f"--junitxml={_join_text(temporary_root, 'pytest.junit.xml')}",
        *D0R1_TEST_FILES,
    ]
    if commands[2]["argv"] != expected_collect or pytest_argv != expected_pytest:
        _reject("E221", "receipt pytest fixed selection differs")
    environment = dict(FIXED_ENVIRONMENT)
    environment.update(
        {
            "HOME": _join_text(temporary_root, "home"),
            "PATH": f"{_parent_text(python)}:/usr/bin:/bin",
            "PYTHONPATH": _join_text(workspace_text, "src"),
            "TMPDIR": _join_text(temporary_root, "tmp"),
            "XDG_CACHE_HOME": _join_text(temporary_root, "cache"),
        }
    )
    environment_sha = _sha256(_canonical_json_bytes(environment))

    stdout_offset = 0
    stderr_offset = 0
    previous_end = gate_start
    for command in commands:
        started = _timestamp(
            command["started_utc"],
            code="E222",
            label="command start",
        )
        ended = _timestamp(command["ended_utc"], code="E222", label="command end")
        if not previous_end <= started <= ended <= gate_finish:
            _reject("E222", "command timestamp ordering differs")
        previous_end = ended
        expected_timeout = (
            PYTEST_TIMEOUT_SECONDS
            if command["name"] in {"pytest-collect", "pytest"}
            else RUFF_TIMEOUT_SECONDS
        )
        if (
            command["cwd"] != workspace_text
            or command["environment_sha256"] != environment_sha
            or command["launched"] is not True
            or command["returncode"] != 0
            or command["shell"] is not False
            or command["signal"] is not None
            or command["timed_out"] is not False
            or command["execution_error"] is not None
            or command["cleanup_error"] is not None
            or command["timeout_seconds"] != expected_timeout
        ):
            _reject("E223", "receipt command success boundary differs")
        for role, raw, expected_offset in (
            ("stdout", stdout_raw, stdout_offset),
            ("stderr", stderr_raw, stderr_offset),
        ):
            stream = _exact_keys(
                command[role],
                {"offset_bytes", "sha256", "size_bytes"},
                code="E224",
                label=f"command {role}",
            )
            offset = stream["offset_bytes"]
            size = stream["size_bytes"]
            if (
                type(offset) is not int
                or type(size) is not int
                or offset != expected_offset
            ):
                _reject("E224", f"command {role} extent differs")
            segment = raw[offset : offset + size]
            if len(segment) != size or stream["sha256"] != _sha256(segment):
                _reject("E225", f"command {role} segment differs")
            if role == "stdout":
                stdout_offset += size
            else:
                stderr_offset += size
    if stdout_offset != len(stdout_raw) or stderr_offset != len(stderr_raw):
        _reject("E225", "command stream partition does not close")
    collect_stdout = commands[2]["stdout"]
    collect_stderr = commands[2]["stderr"]
    assert isinstance(collect_stdout, dict)
    assert isinstance(collect_stderr, dict)
    stdout_start = int(collect_stdout["offset_bytes"])
    stdout_size = int(collect_stdout["size_bytes"])
    stderr_start = int(collect_stderr["offset_bytes"])
    stderr_size = int(collect_stderr["size_bytes"])
    return _validate_pytest_collection(
        stdout_raw[stdout_start : stdout_start + stdout_size],
        stderr_raw[stderr_start : stderr_start + stderr_size],
    )


def _validate_git_record(value: object, *, mode: str) -> dict[str, object]:
    record = _exact_keys(value, GIT_KEYS, code="E230", label="Git receipt")
    if (
        record["a_to_b_add_only_allowlist"] != list(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST)
        or record["branch"] != EXPECTED_BRANCH
        or record["clean"] is not True
        or record["diff_matches"] is not True
        or record["mode"] != mode
        or record["origin"] != EXPECTED_ORIGIN
        or record["qualification_tag"] != EXPECTED_QUALIFICATION_TAG
        or record["qualification_tag_absent"] is not True
        or record["source_tag"] != EXPECTED_SOURCE_TAG
    ):
        _reject("E230", "Git receipt policy differs")
    for name in ("commit_a", "commit_b", "tree_a", "tree_b"):
        _oid(record[name], code="E230", label=f"Git {name}")
    compatibility = _exact_keys(
        record["compatibility_tag"],
        HISTORICAL_TAG_KEYS,
        code="E230",
        label="compatibility tag",
    )
    if (
        compatibility["tag"] != EXPECTED_COMPATIBILITY_TAG
        or compatibility["commit"] != record["commit_a"]
        or compatibility["tree"] != record["tree_a"]
    ):
        _reject("E230", "compatibility tag is not pinned to A")
    _oid(compatibility["tag_object"], code="E230", label="compatibility tag object")
    historical = record["historical_tags"]
    if not isinstance(historical, list):
        _reject("E230", "historical Git receipt differs")
    names: list[str] = []
    for item in historical:
        tag = _exact_keys(
            item,
            HISTORICAL_TAG_KEYS,
            code="E230",
            label="historical Git receipt",
        )
        if not isinstance(tag["tag"], str):
            _reject("E230", "historical Git tag name differs")
        names.append(tag["tag"])
        for name in ("tag_object", "commit", "tree"):
            _oid(tag[name], code="E230", label=f"historical Git {name}")
    if names != sorted(set(names)) or not REQUIRED_HISTORICAL_TAGS.issubset(names):
        _reject("E230", "historical Git receipt is not closed")
    if mode == "pretag":
        if (
            record["exact_tags_at_b"] != []
            or record["source_tag_object"] is not None
            or record["source_tag_fields"] is not None
        ):
            _reject("E230", "pretag B tag state differs")
    elif mode == "tag":
        if record["exact_tags_at_b"] != [EXPECTED_SOURCE_TAG]:
            _reject("E230", "tagged B exact tag set differs")
        _oid(record["source_tag_object"], code="E230", label="source tag object")
        fields = record["source_tag_fields"]
        if not isinstance(fields, dict) or tuple(fields) != SOURCE_TAG_FIELD_ORDER:
            _reject("E230", "parsed source-tag fields differ")
        compatibility = record["compatibility_tag"]
        assert isinstance(compatibility, dict)
        if (
            fields["source-tag-commit"] != record["commit_b"]
            or fields["source-tag-tree"] != record["tree_b"]
            or fields["compatibility-tag-object"] != compatibility["tag_object"]
            or fields["compatibility-tag-commit"] != record["commit_a"]
            or fields["compatibility-tag-tree"] != record["tree_a"]
        ):
            _reject("E230", "parsed source-tag Git bindings differ")
    else:
        _reject("E230", "source-gate mode differs")
    return record


def _validate_claimed_bound_files(value: object) -> dict[str, object]:
    wrapper = _exact_keys(value, {"pre", "post"}, code="E240", label="bound files")
    if wrapper["pre"] != wrapper["post"]:
        _reject("E240", "bound files changed across the gate")
    claims = _exact_keys(
        wrapper["pre"],
        {"control_bindings", "generic_compatibility_evidence", "protocol"},
        code="E240",
        label="bound-file snapshot",
    )
    _validate_binding(
        claims["protocol"],
        expected_path=PROTOCOL_PATH,
        code="E240",
        label="claimed protocol",
    )
    generic = _exact_keys(
        claims["generic_compatibility_evidence"],
        set(GENERIC_EVIDENCE_PATHS),
        code="E240",
        label="claimed generic evidence",
    )
    for role, path in sorted(GENERIC_EVIDENCE_PATHS.items()):
        _validate_binding(
            generic[role],
            expected_path=path,
            code="E240",
            label=f"claimed generic {role}",
        )
    controls = claims["control_bindings"]
    if not isinstance(controls, dict) or not set(REQUIRED_CONTROL_PATHS).issubset(
        controls
    ):
        _reject("E240", "claimed required controls are absent")
    for role, binding in controls.items():
        _validate_binding(
            binding,
            expected_path=REQUIRED_CONTROL_PATHS.get(role),
            code="E240",
            label=f"claimed control {role}",
        )
    return claims


def _parse_json_line(line: bytes, *, label: str) -> dict[str, object]:
    try:
        value = json.loads(
            line.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except VerificationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        _reject("E300", f"{label} is not strict JSON")
    if not isinstance(value, dict) or line != _canonical_json_bytes(value):
        _reject("E300", f"{label} is not canonical ASCII JSON")
    return value


def _parse_manifest(
    payload: bytes,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    if not payload or len(payload) > MAX_MANIFEST_BYTES or not payload.endswith(b"\n"):
        _reject("E300", "source manifest framing differs")
    if b"\r" in payload or b"\0" in payload:
        _reject("E300", "source manifest contains a forbidden byte")
    lines = payload[:-1].split(b"\n")
    if len(lines) < 2 or any(not line for line in lines):
        _reject("E300", "source manifest row count differs")
    header = _parse_json_line(lines[0], label="source-manifest header")
    expected_header_keys = {
        "control_paths_excluded_from_records",
        "entry_count",
        "hash_algorithm",
        "inventory_scope",
        "mode_scope",
        "records_digest_scope",
        "records_sha256",
        "schema",
        "version",
    }
    if set(header) != expected_header_keys:
        _reject("E301", "source-manifest header fields differ")
    if (
        header["schema"] != MANIFEST_SCHEMA
        or header["version"] != MANIFEST_VERSION
        or header["hash_algorithm"] != "sha256"
        or header["inventory_scope"] != SOURCE_INVENTORY_SCOPE
        or header["mode_scope"] != SOURCE_MODE_SCOPE
        or header["records_digest_scope"] != SOURCE_RECORDS_SCOPE
        or header["control_paths_excluded_from_records"]
        != [CONTRACT_PATH, MANIFEST_PATH]
    ):
        _reject("E301", "source-manifest header policy differs")
    records = [
        _parse_json_line(line, label=f"source-manifest record {index}")
        for index, line in enumerate(lines[1:])
    ]
    paths: list[str] = []
    folded: set[str] = set()
    for record in records:
        if set(record) != {"mode", "path", "sha256", "size_bytes"}:
            _reject("E302", "source-manifest record fields differ")
        path = _safe_relative(record["path"], code="E302", label="manifest path")
        if path.casefold() in folded:
            _reject("E302", "source-manifest has a case-fold collision")
        folded.add(path.casefold())
        paths.append(path)
        if record["mode"] not in {"100644", "100755"}:
            _reject("E302", "source-manifest mode differs")
        _digest(record["sha256"], code="E302", label="manifest file digest")
        if type(record["size_bytes"]) is not int or record["size_bytes"] < 0:
            _reject("E302", "source-manifest file size differs")
    rows = b"".join(_canonical_json_bytes(item) + b"\n" for item in records)
    if (
        paths != sorted(paths)
        or len(paths) != len(set(paths))
        or header["entry_count"] != len(records)
        or header["records_sha256"] != _sha256(rows)
    ):
        _reject("E304", "source-manifest ordering, count, or digest differs")
    return header, records


def _inventory_workspace(workspace: Path) -> list[dict[str, object]]:
    paths: list[str] = []
    folded: set[str] = set()

    def visit(directory: Path, relative_directory: PurePosixPath | None = None) -> None:
        try:
            entries = sorted(os.scandir(directory), key=lambda item: item.name)
        except OSError:
            _reject("E310", "workspace directory cannot be scanned")
        for entry in entries:
            relative_path = (
                PurePosixPath(entry.name)
                if relative_directory is None
                else relative_directory / entry.name
            )
            if relative_path.parts[0] == ".git":
                continue
            relative = _safe_relative(
                relative_path.as_posix(),
                code="E310",
                label="workspace source path",
            )
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError:
                _reject("E310", "workspace entry cannot be stated")
            if stat.S_ISLNK(info.st_mode):
                _reject("E310", "workspace symlinks are forbidden")
            if stat.S_ISDIR(info.st_mode):
                visit(Path(entry.path), relative_path)
            elif stat.S_ISREG(info.st_mode):
                if relative in {CONTRACT_PATH, MANIFEST_PATH}:
                    continue
                if relative.casefold() in folded:
                    _reject("E310", "workspace has a case-fold path collision")
                folded.add(relative.casefold())
                paths.append(relative)
            else:
                _reject("E310", "workspace special files are forbidden")

    visit(workspace)
    paths.sort()
    if len(paths) > MAX_SOURCE_FILES:
        _reject("E310", "workspace source-file count exceeds its bound")
    records: list[dict[str, object]] = []
    total = 0
    for relative in paths:
        path = workspace / Path(*PurePosixPath(relative).parts)
        payload, info = _read_regular(
            path,
            label=f"workspace source {relative}",
            maximum=MAX_SOURCE_FILE_BYTES,
            allow_empty=True,
        )
        total += len(payload)
        if total > MAX_SOURCE_TOTAL_BYTES:
            _reject("E310", "workspace source bytes exceed their bound")
        records.append(
            {
                "mode": "100755" if stat.S_IMODE(info.st_mode) & 0o111 else "100644",
                "path": relative,
                "sha256": _sha256(payload),
                "size_bytes": len(payload),
            }
        )
    return records


def _verify_live_binding(
    workspace: Path,
    binding: dict[str, object],
    *,
    code: str,
    label: str,
) -> dict[str, object]:
    relative = str(binding["path"])
    path = workspace / Path(*PurePosixPath(relative).parts)
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError):
        _reject(code, f"{label} escapes or is absent")
    if resolved != path:
        _reject(code, f"{label} traverses a link")
    payload, info = _read_regular(
        path,
        label=label,
        maximum=MAX_SOURCE_FILE_BYTES,
        allow_empty=True,
    )
    live_mode = f"{stat.S_IMODE(info.st_mode):04o}"
    if (
        binding["size_bytes"] != len(payload)
        or binding["sha256"] != _sha256(payload)
        or (os.name == "posix" and binding["mode_octal"] != live_mode)
    ):
        _reject(code, f"{label} bytes or mode differ")
    return {
        "mode_octal": live_mode,
        "path": relative,
        "sha256": binding["sha256"],
        "size_bytes": binding["size_bytes"],
    }


def _verify_live_bound_files(
    workspace: Path,
    qualification: dict[str, object],
) -> dict[str, object]:
    protocol = _verify_live_binding(
        workspace,
        qualification["protocol"],
        code="E330",
        label="live protocol",
    )
    generic_claims = qualification["generic_compatibility_evidence"]
    assert isinstance(generic_claims, dict)
    generic = {
        role: _verify_live_binding(
            workspace,
            generic_claims[role],
            code="E330",
            label=f"live generic evidence {role}",
        )
        for role in sorted(generic_claims)
    }
    control_claims = qualification["control_bindings"]
    assert isinstance(control_claims, dict)
    controls = {
        role: _verify_live_binding(
            workspace,
            control_claims[role],
            code="E330",
            label=f"live control {role}",
        )
        for role in sorted(control_claims)
    }
    return {
        "control_bindings": controls,
        "generic_compatibility_evidence": generic,
        "protocol": protocol,
    }


def _git_arguments_allowed(arguments: tuple[str, ...]) -> bool:
    if arguments in {
        ("rev-parse", "--verify", "HEAD"),
        ("rev-parse", "HEAD^{tree}"),
        ("rev-list", "--parents", "-n", "1", "HEAD"),
        ("status", "--porcelain=v1", "--untracked-files=all"),
        ("remote", "get-url", "origin"),
        ("tag", "--points-at", "HEAD"),
    }:
        return True
    if len(arguments) == 4 and arguments[:2] == ("show-ref", "--verify"):
        return arguments[2] == "--quiet" and arguments[3].startswith("refs/tags/")
    if len(arguments) == 3 and arguments[:2] == ("cat-file", "-t"):
        return arguments[2].startswith("refs/tags/")
    if len(arguments) == 3 and arguments[:2] == ("cat-file", "tag"):
        return HEX40.fullmatch(arguments[2]) is not None
    if len(arguments) == 2 and arguments[0] == "rev-parse":
        value = arguments[1]
        return value.startswith("refs/tags/") or value.endswith(
            ("^{commit}", "^{tree}")
        )
    return (
        len(arguments) == 5
        and arguments[:3] == ("diff", "--name-status", "--no-renames")
        and arguments[-1] == "HEAD"
        and HEX40.fullmatch(arguments[-2]) is not None
    )


def _git_query(
    workspace: Path,
    arguments: tuple[str, ...],
    *,
    accepted: frozenset[int] = frozenset({0}),
) -> tuple[int, str]:
    if not _git_arguments_allowed(arguments):
        _reject("E340", "Git query is outside the read-only allowlist")
    try:
        completed = subprocess.run(  # noqa: UP022
            ("/usr/bin/git", *arguments),
            cwd=workspace,
            env={
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        _reject("E340", "bounded read-only Git query failed")
    if (
        completed.returncode not in accepted
        or completed.stderr
        or len(completed.stdout) > MAX_GIT_BYTES
    ):
        _reject("E340", "bounded read-only Git query was rejected")
    try:
        return completed.returncode, completed.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        _reject("E340", "Git output is not strict UTF-8")


def _git_text(workspace: Path, *arguments: str) -> str:
    return _git_query(workspace, tuple(arguments))[1]


def _live_tag_identity(
    workspace: Path,
    *,
    tag: str,
    expected: dict[str, object],
) -> dict[str, object]:
    tag_ref = f"refs/tags/{tag}"
    observed: dict[str, object] = {
        "tag": tag,
        "tag_object": _git_text(workspace, "rev-parse", tag_ref).strip(),
        "commit": _git_text(workspace, "rev-parse", f"{tag}^{{commit}}").strip(),
        "tree": _git_text(workspace, "rev-parse", f"{tag}^{{tree}}").strip(),
    }
    if (
        _git_text(workspace, "cat-file", "-t", tag_ref).strip() != "tag"
        or observed != expected
    ):
        _reject("E341", f"annotated tag identity differs: {tag}")
    return observed


def _parse_source_tag_payload(
    payload: bytes,
    *,
    commit_b: str,
    tree_b: str,
    contract_sha256: str,
    contract: dict[str, object],
) -> dict[str, str]:
    if (
        type(payload) is not bytes
        or not payload
        or len(payload) > MAX_TAG_BYTES
        or b"\r" in payload
        or b"\0" in payload
    ):
        _reject("E357", "D0R1 source-tag payload is unsafe")
    header, separator, body = payload.partition(b"\n\n")
    if separator != b"\n\n" or not body.endswith(b"\n"):
        _reject("E357", "D0R1 source-tag framing differs")
    headers = header.split(b"\n")
    if len(headers) != 4:
        _reject("E357", "D0R1 source-tag header count differs")
    expected_headers = (
        f"object {commit_b}".encode("ascii"),
        b"type commit",
        f"tag {EXPECTED_SOURCE_TAG}".encode("ascii"),
    )
    if tuple(headers[:3]) != expected_headers:
        _reject("E357", "D0R1 source-tag target header differs")
    try:
        tagger = headers[3].decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        _reject("E357", "D0R1 source-tag tagger is not UTF-8")
    tagger_prefix = f"tagger {TAGGER_IDENTITY} "
    tagger_suffix = tagger.removeprefix(tagger_prefix)
    offset = r"[+-](?:(?:0[0-9]|1[0-3])[0-5][0-9]|1400)"
    if (
        tagger == tagger_suffix
        or re.fullmatch(rf"(?:0|[1-9][0-9]{{0,18}}) {offset}", tagger_suffix) is None
    ):
        _reject("E357", "D0R1 source-tag tagger identity/date differs")
    try:
        rows = body[:-1].decode("ascii", errors="strict").split("\n")
    except UnicodeDecodeError:
        _reject("E357", "D0R1 source-tag body is not ASCII")
    if not rows or rows[0] != SOURCE_TAG_NARRATIVE:
        _reject("E357", "D0R1 source-tag narrative differs")
    fields: dict[str, str] = {}
    for row in rows[1:]:
        match = re.fullmatch(r"([a-z0-9][a-z0-9-]*): ([^\r\n]+)", row)
        if match is None:
            _reject("E357", "D0R1 source-tag field syntax differs")
        key, value = match.groups()
        if key in fields or value != value.strip():
            _reject("E357", "D0R1 source-tag field is duplicated or padded")
        fields[key] = value
    if tuple(fields) != SOURCE_TAG_FIELD_ORDER:
        _reject("E357", "D0R1 source-tag field order differs")

    qualification = contract["source_qualification"]
    assert isinstance(qualification, dict)
    repository = qualification["repository"]
    manifest = qualification["source_manifest"]
    protocol = qualification["protocol"]
    generic = qualification["generic_compatibility_evidence"]
    assert isinstance(repository, dict)
    assert isinstance(manifest, dict)
    assert isinstance(protocol, dict)
    assert isinstance(generic, dict)
    expected = {
        "d0r1-source-pretag-status": "qualified",
        "source-tag-commit": commit_b,
        "source-tag-tree": tree_b,
        "compatibility-tag-object": str(repository["compatibility_tag_object"]),
        "compatibility-tag-commit": str(repository["commit_a"]),
        "compatibility-tag-tree": str(repository["tree_a"]),
        "contract-sha256": contract_sha256,
        "source-manifest-sha256": str(manifest["sha256"]),
        "protocol-sha256": str(protocol["sha256"]),
        "generic-compat-receipt-sha256": str(generic["receipt"]["sha256"]),
        "generic-compat-sidecar-sha256": str(generic["receipt_sidecar"]["sha256"]),
        "generic-compat-live-verification-sha256": str(
            generic["same_host_verification"]["sha256"]
        ),
        "generic-compat-closure-record-sha256": str(
            generic["closure_record"]["sha256"]
        ),
        "pretag-run-attempt": "1",
        "designated-replica": "1",
    }
    if any(fields[name] != value for name, value in expected.items()):
        _reject("E357", "D0R1 source-tag live binding differs")
    for name in (
        "pretag-designated-receipt-sha256",
        "pretag-designated-outer-result-sha256",
    ):
        if HEX64.fullmatch(fields[name]) is None:
            _reject("E357", "D0R1 source-tag designated digest differs")
    run_id = fields["pretag-run-id"]
    if re.fullmatch(r"[1-9][0-9]{0,19}", run_id) is None:
        _reject("E357", "D0R1 source-tag pretag run ID differs")
    artifact_ids: set[str] = set()
    for replica in (1, 2, 3):
        prefix = f"pretag-artifact-replica-{replica}-"
        artifact_id = fields[prefix + "id"]
        expected_name = (
            SOURCE_ARTIFACT_NAME_TEMPLATE.replace("<replica>", str(replica))
            .replace("<commit-b>", commit_b)
            .replace("<pretag-run-id>", run_id)
        )
        if (
            re.fullmatch(r"[1-9][0-9]{0,19}", artifact_id) is None
            or artifact_id in artifact_ids
            or fields[prefix + "name"] != expected_name
            or re.fullmatch(r"sha256:[0-9a-f]{64}", fields[prefix + "digest"]) is None
            or re.fullmatch(r"[1-9][0-9]{0,19}", fields[prefix + "size-bytes"]) is None
        ):
            _reject("E357", "D0R1 source-tag artifact binding differs")
        artifact_ids.add(artifact_id)
    return fields


def _live_ref_exists(workspace: Path, ref: str) -> bool:
    code, output = _git_query(
        workspace,
        ("show-ref", "--verify", "--quiet", ref),
        accepted=frozenset({0, 1}),
    )
    if output:
        _reject("E341", "quiet ref query produced output")
    return code == 0


def _validate_one_parent_line(value: str, *, head: str, commit_a: str) -> None:
    if value.split() != [head, commit_a]:
        _reject("E341", "realized B does not have exactly one parent A")


def _verify_git_live(
    workspace: Path,
    *,
    mode: str,
    repository: dict[str, object],
    contract: dict[str, object],
    contract_sha256: str,
) -> dict[str, object]:
    commit_a = str(repository["commit_a"])
    tree_a = str(repository["tree_a"])
    head = _git_text(workspace, "rev-parse", "--verify", "HEAD").strip()
    tree = _git_text(workspace, "rev-parse", "HEAD^{tree}").strip()
    parent_line = _git_text(
        workspace,
        "rev-list",
        "--parents",
        "-n",
        "1",
        "HEAD",
    )
    for name, oid in (("B commit", head), ("B tree", tree)):
        _oid(oid, code="E341", label=name)
    _validate_one_parent_line(parent_line, head=head, commit_a=commit_a)
    if _git_text(workspace, "rev-parse", f"{commit_a}^{{tree}}").strip() != tree_a:
        _reject("E341", "A tree differs")
    if _git_text(workspace, "status", "--porcelain=v1", "--untracked-files=all"):
        _reject("E341", "live D0R1 checkout is not clean")
    if _git_text(workspace, "remote", "get-url", "origin").strip() != EXPECTED_ORIGIN:
        _reject("E341", "live Git origin differs")
    compatibility_expected = {
        "tag": EXPECTED_COMPATIBILITY_TAG,
        "tag_object": repository["compatibility_tag_object"],
        "commit": commit_a,
        "tree": tree_a,
    }
    compatibility = _live_tag_identity(
        workspace,
        tag=EXPECTED_COMPATIBILITY_TAG,
        expected=compatibility_expected,
    )
    historical_claims = repository["historical_tags"]
    assert isinstance(historical_claims, list)
    historical = [
        _live_tag_identity(
            workspace,
            tag=str(item["tag"]),
            expected=item,
        )
        for item in historical_claims
    ]
    rows: list[tuple[str, str]] = []
    for line in _git_text(
        workspace,
        "diff",
        "--name-status",
        "--no-renames",
        commit_a,
        "HEAD",
    ).splitlines():
        parts = line.split("\t")
        if len(parts) != 2:
            _reject("E342", "live A..B diff row is malformed")
        rows.append((parts[0], parts[1]))
    allowlist = repository["a_to_b_add_only_allowlist"]
    if (
        any(status != "A" for status, _path in rows)
        or sorted(path for _status, path in rows) != allowlist
    ):
        _reject("E342", "live A..B diff is not the exact add-only closure")
    tags_at_b = sorted(
        item
        for item in _git_text(workspace, "tag", "--points-at", "HEAD").splitlines()
        if item
    )
    source_ref = f"refs/tags/{EXPECTED_SOURCE_TAG}"
    source_tag_object: str | None = None
    source_tag_fields: dict[str, str] | None = None
    if mode == "pretag":
        if tags_at_b or _live_ref_exists(workspace, source_ref):
            _reject("E343", "live pretag source-tag state differs")
    elif mode == "tag":
        if tags_at_b != [EXPECTED_SOURCE_TAG]:
            _reject("E343", "live exact B tag set differs")
        source_tag_object = _git_text(workspace, "rev-parse", source_ref).strip()
        _oid(source_tag_object, code="E343", label="source tag object")
        if (
            _git_text(workspace, "cat-file", "-t", source_ref).strip() != "tag"
            or _git_text(
                workspace,
                "rev-parse",
                f"{EXPECTED_SOURCE_TAG}^{{commit}}",
            ).strip()
            != head
            or _git_text(
                workspace,
                "rev-parse",
                f"{EXPECTED_SOURCE_TAG}^{{tree}}",
            ).strip()
            != tree
        ):
            _reject("E343", "live source tag does not bind B")
        raw_tag = _git_text(
            workspace,
            "cat-file",
            "tag",
            source_tag_object,
        ).encode("utf-8")
        source_tag_fields = _parse_source_tag_payload(
            raw_tag,
            commit_b=head,
            tree_b=tree,
            contract_sha256=contract_sha256,
            contract=contract,
        )
    else:
        _reject("E343", "live source-gate mode differs")
    if _live_ref_exists(workspace, f"refs/tags/{EXPECTED_QUALIFICATION_TAG}"):
        _reject("E343", "live qualification tag must remain absent")
    return {
        "a_to_b_add_only_allowlist": list(allowlist),
        "branch": EXPECTED_BRANCH,
        "clean": True,
        "commit_a": commit_a,
        "commit_b": head,
        "compatibility_tag": compatibility,
        "diff_matches": True,
        "exact_tags_at_b": tags_at_b,
        "historical_tags": historical,
        "mode": mode,
        "origin": EXPECTED_ORIGIN,
        "qualification_tag": EXPECTED_QUALIFICATION_TAG,
        "qualification_tag_absent": True,
        "source_tag": EXPECTED_SOURCE_TAG,
        "source_tag_fields": source_tag_fields,
        "source_tag_object": source_tag_object,
        "tree_a": tree_a,
        "tree_b": tree,
    }


def _validate_inventory_claim(value: object) -> dict[str, object]:
    wrapper = _exact_keys(
        value,
        {"pre", "post", "pre_post_equal"},
        code="E250",
        label="source inventory",
    )
    if wrapper["pre_post_equal"] is not True or wrapper["pre"] != wrapper["post"]:
        _reject("E250", "source inventory changed across the gate")
    claim = _exact_keys(
        wrapper["pre"],
        {
            "entry_count",
            "path",
            "records_sha256",
            "sha256",
            "size_bytes",
            "workspace_inventory_equal",
        },
        code="E250",
        label="source inventory claim",
    )
    if (
        claim["path"] != MANIFEST_PATH
        or claim["workspace_inventory_equal"] is not True
        or type(claim["entry_count"]) is not int
        or claim["entry_count"] <= 0
        or type(claim["size_bytes"]) is not int
        or claim["size_bytes"] <= 0
    ):
        _reject("E250", "source inventory claim differs")
    _digest(claim["sha256"], code="E250", label="manifest digest")
    _digest(
        claim["records_sha256"],
        code="E250",
        label="manifest records digest",
    )
    return claim


def _absolute_text(value: object, *, code: str, label: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 16384
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
        or not (Path(value).is_absolute() or PurePosixPath(value).is_absolute())
    ):
        _reject(code, f"{label} is not an absolute path")
    return value


def _validate_receipt_structure(
    value: dict[str, object],
    *,
    receipt_raw: bytes,
    junit_raw: bytes,
    stdout_raw: bytes,
    stderr_raw: bytes,
) -> dict[str, object]:
    if set(value) != RECEIPT_KEYS:
        _reject("E200", "receipt top-level fields differ")
    if (
        value["schema"] != RECEIPT_SCHEMA
        or value["version"] != RECEIPT_VERSION
        or value["authority"] != SOURCE_ONLY_AUTHORITY
        or value["source_only"] is not True
        or value["status"] != "pass"
        or value["outcome"] != "d0r1-source-qualified"
        or value["errors"] != []
    ):
        _reject("E200", "receipt identity, authority, or success boundary differs")
    mode = value["mode"]
    if mode not in {"pretag", "tag"}:
        _reject("E200", "receipt mode differs")
    workspace_text = _absolute_text(value["workspace"], code="E201", label="workspace")
    receipt_text = _absolute_text(
        value["receipt_path"],
        code="E201",
        label="receipt path",
    )
    gate_start = _timestamp(value["started_utc"], code="E202", label="gate start")
    gate_finish = _timestamp(value["finished_utc"], code="E202", label="gate finish")
    if gate_finish < gate_start:
        _reject("E202", "gate timestamp ordering differs")

    expected_paths = {
        role: _recorded_sibling(receipt_text, role)
        for role in ("junit", "stdout", "stderr")
    }
    _file_identity(
        value["stdout"],
        expected_path=expected_paths["stdout"],
        payload=stdout_raw,
        code="E204",
        label="receipt stdout",
        exists=True,
    )
    _file_identity(
        value["stderr"],
        expected_path=expected_paths["stderr"],
        payload=stderr_raw,
        code="E204",
        label="receipt stderr",
        exists=True,
    )
    collection_nodeids = _validate_commands(
        value["commands"],
        workspace_text=workspace_text,
        stdout_raw=stdout_raw,
        stderr_raw=stderr_raw,
        gate_start=gate_start,
        gate_finish=gate_finish,
    )
    _validate_junit(
        junit_raw,
        value["junit"],
        expected_paths["junit"],
        collection_nodeids=collection_nodeids,
    )

    contract = _exact_keys(
        value["contract"],
        {"identity", "path", "schema", "version"},
        code="E260",
        label="receipt contract",
    )
    contract_path = _absolute_text(
        contract["path"],
        code="E260",
        label="receipt contract path",
    )
    if contract["schema"] != CONTRACT_SCHEMA or contract["version"] != CONTRACT_VERSION:
        _reject("E260", "receipt contract schema/version differs")
    identity = _exact_keys(
        contract["identity"],
        {"mode_octal", "path", "sha256", "size_bytes"},
        code="E260",
        label="receipt contract identity",
    )
    if (
        identity["path"] != contract_path
        or identity["mode_octal"] not in {"0644", "0755"}
        or type(identity["size_bytes"]) is not int
        or identity["size_bytes"] <= 0
    ):
        _reject("E260", "receipt contract identity differs")
    _digest(identity["sha256"], code="E260", label="contract digest")

    bound_files = _validate_claimed_bound_files(value["bound_files"])
    inventory = _validate_inventory_claim(value["source_inventory"])
    repository_wrapper = _exact_keys(
        value["repository"],
        {"git_pre", "git_post"},
        code="E270",
        label="receipt repository",
    )
    if repository_wrapper["git_pre"] != repository_wrapper["git_post"]:
        _reject("E270", "Git identity changed across the gate")
    git = _validate_git_record(repository_wrapper["git_pre"], mode=str(mode))
    return {
        "bound_files": bound_files,
        "contract": contract,
        "git": git,
        "inventory": inventory,
        "mode": mode,
        "receipt_sha256": _sha256(receipt_raw),
        "workspace_text": workspace_text,
    }


def _real_workspace(path: Path) -> Path:
    try:
        before = path.lstat()
        resolved = path.resolve(strict=True)
    except OSError:
        _reject("E350", "live workspace cannot be resolved")
    if not stat.S_ISDIR(before.st_mode) or resolved != path:
        _reject("E350", "live workspace is not a canonical real directory")
    return resolved


def verify_source_receipt(
    *,
    receipt: str | Path,
    workspace: str | Path | None = None,
) -> dict[str, object]:
    """Verify retained D0R1 source evidence, optionally against live source."""

    receipt_path = Path(receipt).resolve(strict=False)
    receipt_raw, _ = _read_regular(
        receipt_path,
        label="D0R1 source receipt",
        maximum=MAX_RECEIPT_BYTES,
    )
    sibling_paths = {
        role: _actual_sibling(receipt_path, role)
        for role in ("junit", "stdout", "stderr")
    }
    junit_raw, _ = _read_regular(
        sibling_paths["junit"],
        label="retained D0R1 JUnit",
        maximum=MAX_EVIDENCE_BYTES,
    )
    stdout_raw, _ = _read_regular(
        sibling_paths["stdout"],
        label="retained D0R1 stdout",
        maximum=MAX_EVIDENCE_BYTES,
        allow_empty=True,
    )
    stderr_raw, _ = _read_regular(
        sibling_paths["stderr"],
        label="retained D0R1 stderr",
        maximum=MAX_EVIDENCE_BYTES,
        allow_empty=True,
    )
    receipt_value = _parse_canonical_json(
        receipt_raw,
        label="D0R1 source receipt",
    )
    structural = _validate_receipt_structure(
        receipt_value,
        receipt_raw=receipt_raw,
        junit_raw=junit_raw,
        stdout_raw=stdout_raw,
        stderr_raw=stderr_raw,
    )
    git = structural["git"]
    inventory = structural["inventory"]
    contract_claim = structural["contract"]
    assert isinstance(git, dict)
    assert isinstance(inventory, dict)
    assert isinstance(contract_claim, dict)
    identity = contract_claim["identity"]
    assert isinstance(identity, dict)
    result: dict[str, object] = {
        "authority": dict(SOURCE_ONLY_AUTHORITY),
        "commit_a": git["commit_a"],
        "commit_b": git["commit_b"],
        "contract_sha256": identity["sha256"],
        "junit_sha256": _sha256(junit_raw),
        "live_workspace_verified": False,
        "manifest_sha256": inventory["sha256"],
        "mode": structural["mode"],
        "receipt_sha256": structural["receipt_sha256"],
        "schema": RESULT_SCHEMA,
        "source_qualified": False,
        "status": "structurally-verified",
        "stderr_sha256": _sha256(stderr_raw),
        "stdout_sha256": _sha256(stdout_raw),
        "tree_a": git["tree_a"],
        "tree_b": git["tree_b"],
        "verification_mode": "offline-structural",
        "version": RESULT_VERSION,
    }
    if workspace is None:
        return result

    workspace_path = _real_workspace(Path(workspace).resolve(strict=False))
    if str(workspace_path) != structural["workspace_text"]:
        _reject("E351", "live workspace differs from receipt execution origin")
    contract_path = workspace_path / Path(*PurePosixPath(CONTRACT_PATH).parts)
    manifest_path = workspace_path / Path(*PurePosixPath(MANIFEST_PATH).parts)
    if contract_claim["path"] != str(contract_path):
        _reject("E351", "receipt contract path differs from live workspace")
    contract_raw, contract_info = _read_regular(
        contract_path,
        label="live D0R1 contract",
        maximum=MAX_CONTRACT_BYTES,
    )
    manifest_raw, _ = _read_regular(
        manifest_path,
        label="live D0R1 source manifest",
        maximum=MAX_MANIFEST_BYTES,
    )
    contract_value = _parse_canonical_json(contract_raw, label="live D0R1 contract")
    qualification = _validate_contract(contract_value)
    builder, _builder_payload, builder_identity = _load_contract_builder(workspace_path)
    try:
        builder_value = builder.parse_contract_bytes(contract_raw)
    except Exception:  # noqa: BLE001 - bound parser must fail closed
        _reject("E356", "live contract fails its exact bound contract parser")
    if builder_value != contract_value:
        _reject("E356", "independent and bound contract parsers disagree")
    _validate_source_tag_policy(contract_value)
    control_claims = qualification["control_bindings"]
    assert isinstance(control_claims, dict)
    if control_claims.get("contract_builder") != builder_identity:
        _reject("E356", "live contract-builder identity differs from its binding")
    live_mode = f"{stat.S_IMODE(contract_info.st_mode):04o}"
    if (
        identity["path"] != str(contract_path)
        or identity["size_bytes"] != len(contract_raw)
        or identity["sha256"] != _sha256(contract_raw)
        or (os.name == "posix" and identity["mode_octal"] != live_mode)
    ):
        _reject("E352", "receipt and live contract identity differ")

    live_bound = _verify_live_bound_files(workspace_path, qualification)
    if live_bound != structural["bound_files"]:
        _reject("E352", "receipt, contract, and live bound files differ")
    manifest_header, manifest_records = _parse_manifest(manifest_raw)
    manifest_binding = qualification["source_manifest"]
    assert isinstance(manifest_binding, dict)
    if (
        manifest_binding["sha256"] != _sha256(manifest_raw)
        or manifest_binding["records_sha256"] != manifest_header["records_sha256"]
        or manifest_binding["size_bytes"] != len(manifest_raw)
        or manifest_binding["entry_count"] != len(manifest_records)
    ):
        _reject("E353", "contract and live manifest binding differ")
    if (
        inventory["sha256"] != _sha256(manifest_raw)
        or inventory["records_sha256"] != manifest_header["records_sha256"]
        or inventory["size_bytes"] != len(manifest_raw)
        or inventory["entry_count"] != len(manifest_records)
    ):
        _reject("E353", "receipt and live manifest binding differ")
    if _inventory_workspace(workspace_path) != manifest_records:
        _reject("E353", "live workspace inventory differs from the manifest")
    record_paths = {str(record["path"]) for record in manifest_records}
    required_paths = {
        *RUFF_FILES,
        PROTOCOL_PATH,
        *GENERIC_EVIDENCE_PATHS.values(),
        *(str(item["path"]) for item in qualification["control_bindings"].values()),
    }
    if not required_paths.issubset(record_paths):
        _reject("E354", "source manifest omits a required D0R1 path")
    executing_verifier, _ = _read_regular(
        Path(__file__).resolve(strict=True),
        label="executing D0R1 source verifier",
        maximum=MAX_SOURCE_FILE_BYTES,
    )
    live_verifier, _ = _read_regular(
        workspace_path / Path(*PurePosixPath(OUTER_VERIFIER_PATH).parts),
        label="workspace D0R1 source verifier",
        maximum=MAX_SOURCE_FILE_BYTES,
    )
    if executing_verifier != live_verifier:
        _reject("E354", "executing verifier differs from the workspace inventory")
    repository = qualification["repository"]
    assert isinstance(repository, dict)
    live_git = _verify_git_live(
        workspace_path,
        mode=str(structural["mode"]),
        repository=repository,
        contract=contract_value,
        contract_sha256=_sha256(contract_raw),
    )
    if live_git != git:
        _reject("E355", "receipt and live Git custody records differ")

    result.update(
        {
            "contract_sha256": _sha256(contract_raw),
            "live_workspace_verified": True,
            "manifest_sha256": _sha256(manifest_raw),
            "source_qualified": True,
            "status": "qualified",
            "verification_mode": "live-workspace",
        }
    )
    return result


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise VerificationError("E001", "invalid command-line arguments")


def main(argv: list[str] | None = None) -> int:
    parser = _ArgumentParser(
        description="Independently verify one D0R1 source-gate receipt."
    )
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--workspace", type=Path)
    try:
        arguments = parser.parse_args(argv)
        result = verify_source_receipt(
            receipt=arguments.receipt,
            workspace=arguments.workspace,
        )
    except VerificationError as error:
        message = " ".join(str(error).split())[:192]
        print(
            f"D0R1 source receipt rejected [{error.code}]: {message}",
            file=sys.stderr,
        )
        return 2
    except (OSError, ValueError):
        print(
            "D0R1 source receipt rejected [E999]: internal verification failure",
            file=sys.stderr,
        )
        return 3
    print(_canonical_json_bytes(result).decode("ascii"))
    return 0 if result["source_qualified"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
