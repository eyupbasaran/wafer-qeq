"""Run the prospective Experiment016 D0R1 source-only qualification gate.

The shared D0R1 compiler-observation contract freezes commit A literally.
Commit B cannot be embedded in bytes committed at B without a Git hash cycle,
so B is defined structurally: clean HEAD, direct child of A, with the exact
contract allowlist as an add-only A..B diff.  Receipts and annotated tags bind
the realized B commit and tree.

This program can launch only fixed Ruff and pytest development checks plus a
bounded, read-only Git query set.  It has no compiler, simulator, runtime,
network, or WSE launch path.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Final
from xml.etree import ElementTree

RECEIPT_SCHEMA: Final = "waferqeq.experiment016.d0r1-source-gate-receipt.v1"
RECEIPT_VERSION: Final = 1
CONTRACT_SCHEMA: Final = "waferqeq.exp016.d0r1-compiler-observation-contract.v1"
CONTRACT_VERSION: Final = 1
CONTRACT_PATH: Final = (
    "provenance/d0r1/exp016-d0r1-compiler-observation-contract-v1.json"
)
CONTRACT_BUILDER_PATH: Final = "tools/build_exp016_d0r1_contract.py"
MANIFEST_PATH: Final = "provenance/d0r1/exp016-d0r1-source-manifest-v1.jsonl"
MANIFEST_TOOL_PATH: Final = "tools/build_exp016_g1_source_manifest.py"
RUNNER_PATH: Final = "tools/run_exp016_d0r1_source_gate.py"
VERIFIER_PATH: Final = "tools/verify_exp016_d0r1_source_receipt.py"
PROTOCOL_PATH: Final = (
    "experiments/016_generic_csl_backend/"
    "D0R1_COMPILER_OBSERVATION_PROTOCOL_2026-07-30.md"
)
GENERIC_EVIDENCE_PATHS: Final = {
    "closure_record": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-record-v1.json"),
    "receipt": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.json"),
    "receipt_sidecar": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.sha256"),
    "same_host_verification": (
        "provenance/d0r1/exp016-d0r1-compat-v1-run-001-live-verification.json"
    ),
}

EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
EXPECTED_BRANCH: Final = "agent/private-d0r1-exp016-source-v1"
EXPECTED_SOURCE_TAG: Final = "private-d0r1-exp016-source-v1"
EXPECTED_QUALIFICATION_TAG: Final = "private-d0r1-exp016-qualified-v1"
EXPECTED_COMPATIBILITY_TAG: Final = "private-d0r1-exp016-compat-source-v1"
TAGGER_IDENTITY: Final = "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>"
SOURCE_TAG_NARRATIVE: Final = "WaferQEq Experiment016 D0R1 source v1."
SOURCE_TAG_FIELD_ORDER: Final = (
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
SOURCE_ARTIFACT_NAME_TEMPLATE: Final = (
    "exp016-d0r1-source-v1-pretag-replica-<replica>-<commit-b>-<pretag-run-id>-1"
)
REQUIRED_HISTORICAL_TAGS: Final = frozenset(
    {
        "private-d0-exp016-source-v3",
        "private-d0-exp016-qualified-v3",
    }
)

D0R1_AUTHORITY: Final = {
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
SOURCE_ONLY_AUTHORITY: Final = {name: False for name in D0R1_AUTHORITY}

SOURCE_QUALIFICATION_KEYS: Final = frozenset(
    {
        "state",
        "repository",
        "source_manifest",
        "protocol",
        "generic_compatibility_evidence",
        "control_bindings",
    }
)
REPOSITORY_POLICY_KEYS: Final = frozenset(
    {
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
)
EXACT_A_TO_B_ADD_ONLY_ALLOWLIST: Final = tuple(
    sorted({CONTRACT_PATH, MANIFEST_PATH, *GENERIC_EVIDENCE_PATHS.values()})
)
COMMIT_B_POLICY: Final = {
    "clean_head": True,
    "direct_child_of_commit_a": True,
    "identity_source": "realized-by-pretag-receipts-and-annotated-source-tag",
    "literal_self_reference_forbidden": True,
}
FILE_BINDING_KEYS: Final = frozenset({"mode_octal", "path", "sha256", "size_bytes"})
MANIFEST_BINDING_KEYS: Final = frozenset(
    {
        "path",
        "sha256",
        "records_sha256",
        "size_bytes",
        "entry_count",
    }
)
HISTORICAL_TAG_KEYS: Final = frozenset({"tag", "tag_object", "commit", "tree"})
REQUIRED_CONTROL_PATHS: Final = {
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
    "source_gate": RUNNER_PATH,
    "source_manifest_builder": MANIFEST_TOOL_PATH,
    "source_receipt_verifier": VERIFIER_PATH,
    "tagged_workflow": ".github/workflows/exp016-d0r1-source-v1.yml",
    "target_contract_module": ("experiments/016_generic_csl_backend/d0r1_contract.py"),
    "target_runner": "tools/run_exp016_d0r1_compiler_observation.py",
    "target_verifier": ("tools/verify_exp016_d0r1_compiler_observation_receipt.py"),
    "version_probe": "tools/exp016_cslc_version_probe_v1",
    "worker": "experiments/016_generic_csl_backend/compile_development.py",
}

D0R1_SOURCE_FILES: Final = (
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
    RUNNER_PATH,
    VERIFIER_PATH,
)
D0R1_TEST_FILES: Final = (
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
RUFF_FILES: Final = D0R1_SOURCE_FILES + D0R1_TEST_FILES
RUFF_EXTEND_PER_FILE_IGNORES: Final = (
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
COMMAND_NAMES: Final = ("ruff-check", "ruff-format-check", "pytest-collect", "pytest")

PYTEST_MARKER_REGISTRATION: Final = (
    "artifact_required: requires an external content-addressed artifact"
)
PYTEST_MARK_EXPRESSION: Final = "not artifact_required"
PYTEST_NODEID_SCOPE: Final = "sha256-of-sorted-utf8-nodeids-with-lf-v1"
ARTIFACT_REQUIRED_NODEID: Final = (
    "tests/test_experiment016_compiler_facts_v2.py::"
    "test_retained_gate_e_archive_direct_formats_hashes_and_queue_decoder"
)
EXPECTED_PYTEST_DESELECTED_COUNT: Final = 1
EXPECTED_PYTEST_SKIPPED_NODEIDS: Final = (
    (
        "tests/test_experiment016_observe_compile_v3.py::"
        "test_optional_exact_extracted_historical_failure_replay"
    ),
)
# Frozen from an isolated compiler-free collection on Ubuntu 24.04 with
# Python 3.12 after artifact-required deselection and Python ordinal sorting.
EXPECTED_PYTEST_NODEID_COUNT: Final = 844
EXPECTED_PYTEST_NODEIDS_SHA256: Final = (
    "5e8559fd28b27593050e9404e19b05d3aa09b6d6b16bf13fee0c17c5d222166a"
)

FIXED_ENVIRONMENT: Final = {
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

RUFF_TIMEOUT_SECONDS: Final = 300
PYTEST_TIMEOUT_SECONDS: Final = 900
TERMINATION_GRACE_SECONDS: Final = 10
GIT_TIMEOUT_SECONDS: Final = 30
MAX_CONTRACT_BYTES: Final = 4 * 1024 * 1024
MAX_MANIFEST_BYTES: Final = 4 * 1024 * 1024
MAX_CONTROL_BYTES: Final = 128 * 1024 * 1024
MAX_COMMAND_STREAM_BYTES: Final = 16 * 1024 * 1024
MAX_COMBINED_STREAM_BYTES: Final = 16 * 1024 * 1024
MAX_JUNIT_BYTES: Final = 16 * 1024 * 1024
MAX_GIT_BYTES: Final = 4 * 1024 * 1024
MAX_TAG_BYTES: Final = 32 * 1024
HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")
PYTEST_COLLECTION_SUMMARY: Final = re.compile(
    r"(?P<selected>[1-9][0-9]*)/(?P<total>[1-9][0-9]*) tests? collected "
    r"\((?P<deselected>[1-9][0-9]*) deselected\) in "
    r"[0-9]+(?:\.[0-9]+)?s"
)


class SourceGateError(RuntimeError):
    """The D0R1 source-only boundary could not be established."""


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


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
        raise SourceGateError("value is not canonical-JSON encodable") from error


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise SourceGateError(f"duplicate JSON field {key!r}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise SourceGateError(f"non-finite JSON value {value!r}")


def _reject_float(value: str) -> None:
    raise SourceGateError(f"floating-point JSON value {value!r}")


def _safe_relative(value: object, *, context: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 8192
        or "\\" in value
        or value.startswith("/")
        or value.endswith("/")
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        raise SourceGateError(f"{context} is not a canonical relative path")
    path = PurePosixPath(value)
    if (
        path.as_posix() != value
        or not path.parts
        or any(part in {"", ".", ".."} for part in path.parts)
        or path.parts[0] == ".git"
    ):
        raise SourceGateError(f"{context} is not a canonical relative path")
    return value


def _fingerprint(info: os.stat_result) -> tuple[int, ...]:
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_mode),
        int(info.st_nlink),
        int(info.st_size),
        int(getattr(info, "st_mtime_ns", 0)),
        int(getattr(info, "st_ctime_ns", 0)),
    )


def _read_regular(path: Path, *, maximum: int, context: str) -> bytes:
    try:
        before = path.lstat()
    except OSError as error:
        raise SourceGateError(f"{context} cannot be stated") from error
    if (
        stat.S_ISLNK(before.st_mode)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or before.st_size < 0
        or before.st_size > maximum
    ):
        raise SourceGateError(f"{context} is unsafe or outside its byte bound")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise SourceGateError(f"{context} cannot be opened") from error
    chunks: list[bytes] = []
    total = 0
    try:
        opened = os.fstat(descriptor)
        if _fingerprint(opened) != _fingerprint(before):
            raise SourceGateError(f"{context} changed before opening")
        while True:
            chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > maximum:
                raise SourceGateError(f"{context} exceeds its byte bound")
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after_path = path.lstat()
    except OSError as error:
        raise SourceGateError(f"{context} disappeared while reading") from error
    if (
        _fingerprint(opened) != _fingerprint(after)
        or _fingerprint(opened) != _fingerprint(after_path)
        or total != opened.st_size
    ):
        raise SourceGateError(f"{context} changed while reading")
    return b"".join(chunks)


def _write_exclusive(path: Path, payload: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags, 0o600)
    except FileExistsError as error:
        raise SourceGateError(f"output already exists: {path}") from error
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(descriptor, 0o600)
        view = memoryview(payload)
        while view:
            count = os.write(descriptor, view)
            if count <= 0:
                raise OSError("short exclusive write")
            view = view[count:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _output_sibling(receipt: Path, role: str) -> Path:
    suffixes = {
        "junit": ".junit.xml",
        "stdout": ".stdout.txt",
        "stderr": ".stderr.txt",
    }
    if role not in suffixes:
        raise SourceGateError("unknown output role")
    suffix = ".receipt.json"
    stem = (
        receipt.name[: -len(suffix)] if receipt.name.endswith(suffix) else receipt.stem
    )
    return receipt.with_name(stem + suffixes[role])


def _file_record(path: Path, payload: bytes) -> dict[str, object]:
    return {
        "path": str(path),
        "sha256": _sha256(payload),
        "size_bytes": len(payload),
    }


def _validate_file_binding(
    value: object,
    *,
    expected_path: str | None,
    context: str,
) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != FILE_BINDING_KEYS:
        raise SourceGateError(f"{context} binding fields differ")
    relative = _safe_relative(value["path"], context=f"{context} path")
    if expected_path is not None and relative != expected_path:
        raise SourceGateError(f"{context} path differs")
    digest = value["sha256"]
    size = value["size_bytes"]
    mode = value["mode_octal"]
    if (
        not isinstance(digest, str)
        or HEX64.fullmatch(digest) is None
        or type(size) is not int
        or size < 0
        or mode not in {"0644", "0755"}
    ):
        raise SourceGateError(f"{context} byte identity differs")
    return dict(value)


def _load_contract_builder(
    workspace: Path,
) -> tuple[ModuleType, bytes, dict[str, object]]:
    builder_path = workspace / Path(*PurePosixPath(CONTRACT_BUILDER_PATH).parts)
    try:
        resolved = builder_path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError) as error:
        raise SourceGateError(
            "contract builder is outside the live workspace"
        ) from error
    if resolved != builder_path:
        raise SourceGateError("contract builder is not the exact workspace file")
    payload = _read_regular(
        builder_path,
        maximum=MAX_CONTROL_BYTES,
        context="D0R1 contract builder",
    )
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_d0r1_contract_builder_for_source_gate",
        builder_path,
    )
    if spec is None or spec.loader is None:
        raise SourceGateError("D0R1 contract builder cannot be imported")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise SourceGateError("D0R1 contract builder cannot be imported") from error
    finally:
        sys.dont_write_bytecode = previous
    if not callable(getattr(module, "parse_contract_bytes", None)):
        raise SourceGateError("D0R1 contract builder parser is absent")
    mode = f"{stat.S_IMODE(builder_path.stat().st_mode):04o}"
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
        raise SourceGateError("D0R1 custody is absent")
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
        raise SourceGateError("D0R1 annotated-tag custody policy differs")


def _load_contract(
    workspace: Path,
    contract_path: Path,
) -> tuple[dict[str, object], bytes, dict[str, object]]:
    expected = workspace / Path(*PurePosixPath(CONTRACT_PATH).parts)
    if contract_path != expected:
        raise SourceGateError("contract is not the exact workspace-resident source")
    payload = _read_regular(
        contract_path,
        maximum=MAX_CONTRACT_BYTES,
        context="D0R1 contract",
    )
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise SourceGateError("D0R1 contract is not strict ASCII JSON") from error
    if not isinstance(value, dict):
        raise SourceGateError("D0R1 contract root is not an object")
    if payload != _canonical_json_bytes(value) + b"\n":
        raise SourceGateError("D0R1 contract is not canonical ASCII JSON plus LF")
    if (
        value.get("schema") != CONTRACT_SCHEMA
        or value.get("version") != CONTRACT_VERSION
        or value.get("authority") != D0R1_AUTHORITY
    ):
        raise SourceGateError("D0R1 contract schema/version/authority differs")
    builder, _builder_payload, builder_identity = _load_contract_builder(workspace)
    try:
        builder_value = builder.parse_contract_bytes(payload)
    except Exception as error:
        raise SourceGateError(
            "D0R1 contract fails its exact bound contract parser"
        ) from error
    if builder_value != value:
        raise SourceGateError("D0R1 independent and bound contract parsers disagree")
    _validate_source_tag_policy(value)
    qualification = value.get("source_qualification")
    if (
        not isinstance(qualification, dict)
        or set(qualification) != SOURCE_QUALIFICATION_KEYS
        or not isinstance(qualification["state"], str)
        or not qualification["state"]
    ):
        raise SourceGateError("D0R1 source-qualification policy fields differ")
    repository = qualification["repository"]
    if not isinstance(repository, dict) or set(repository) != REPOSITORY_POLICY_KEYS:
        raise SourceGateError("D0R1 repository policy fields differ")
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
        raise SourceGateError("D0R1 repository policy identity differs")
    for field in ("compatibility_tag_object", "commit_a", "tree_a"):
        item = repository[field]
        if not isinstance(item, str) or HEX40.fullmatch(item) is None:
            raise SourceGateError(f"D0R1 repository {field} differs")
    allowlist_value = repository["a_to_b_add_only_allowlist"]
    if (
        not isinstance(allowlist_value, list)
        or not allowlist_value
        or any(not isinstance(item, str) for item in allowlist_value)
    ):
        raise SourceGateError("D0R1 A..B allowlist is absent")
    allowlist = [
        _safe_relative(item, context="D0R1 A..B allowlist path")
        for item in allowlist_value
    ]
    if allowlist != sorted(set(allowlist)):
        raise SourceGateError("D0R1 A..B allowlist is not sorted and unique")
    if tuple(allowlist) != EXACT_A_TO_B_ADD_ONLY_ALLOWLIST:
        raise SourceGateError("D0R1 A..B allowlist is not the exact six-path closure")
    historical = repository["historical_tags"]
    if not isinstance(historical, list) or not historical:
        raise SourceGateError("D0R1 historical-tag policy is absent")
    seen: set[str] = set()
    for index, item in enumerate(historical):
        if not isinstance(item, dict) or set(item) != HISTORICAL_TAG_KEYS:
            raise SourceGateError(f"D0R1 historical tag {index} fields differ")
        tag = item["tag"]
        if (
            not isinstance(tag, str)
            or not tag
            or tag in seen
            or tag
            in {
                EXPECTED_SOURCE_TAG,
                EXPECTED_QUALIFICATION_TAG,
                EXPECTED_COMPATIBILITY_TAG,
            }
        ):
            raise SourceGateError("D0R1 historical tag name differs")
        seen.add(tag)
        for field in ("tag_object", "commit", "tree"):
            oid = item[field]
            if not isinstance(oid, str) or HEX40.fullmatch(oid) is None:
                raise SourceGateError("D0R1 historical tag identity differs")
    if [item["tag"] for item in historical] != sorted(seen):
        raise SourceGateError("D0R1 historical tags are not sorted and unique")
    if not REQUIRED_HISTORICAL_TAGS.issubset(seen):
        raise SourceGateError("D0R1 required historical D0 tags are absent")

    manifest = qualification["source_manifest"]
    if not isinstance(manifest, dict) or set(manifest) != MANIFEST_BINDING_KEYS:
        raise SourceGateError("D0R1 source-manifest binding fields differ")
    if manifest["path"] != MANIFEST_PATH:
        raise SourceGateError("D0R1 source-manifest path differs")
    for field in ("sha256", "records_sha256"):
        digest = manifest[field]
        if not isinstance(digest, str) or HEX64.fullmatch(digest) is None:
            raise SourceGateError("D0R1 source-manifest digest differs")
    for field in ("size_bytes", "entry_count"):
        number = manifest[field]
        if type(number) is not int or number <= 0:
            raise SourceGateError("D0R1 source-manifest count differs")

    _validate_file_binding(
        qualification["protocol"],
        expected_path=PROTOCOL_PATH,
        context="D0R1 protocol",
    )
    generic = qualification["generic_compatibility_evidence"]
    if not isinstance(generic, dict) or set(generic) != set(GENERIC_EVIDENCE_PATHS):
        raise SourceGateError("D0R1 generic evidence roles differ")
    for role, expected_path in sorted(GENERIC_EVIDENCE_PATHS.items()):
        _validate_file_binding(
            generic[role],
            expected_path=expected_path,
            context=f"D0R1 generic evidence {role}",
        )
    controls = qualification["control_bindings"]
    if not isinstance(controls, dict) or not controls:
        raise SourceGateError("D0R1 control bindings are absent")
    if not set(REQUIRED_CONTROL_PATHS).issubset(controls):
        raise SourceGateError("D0R1 required source controls are absent")
    if controls.get("contract_builder") != builder_identity:
        raise SourceGateError(
            "D0R1 contract-builder live identity differs from its binding"
        )
    control_paths: list[str] = []
    for role, binding in controls.items():
        if not isinstance(role, str) or re.fullmatch(r"[a-z][a-z0-9_]*", role) is None:
            raise SourceGateError("D0R1 control role differs")
        validated = _validate_file_binding(
            binding,
            expected_path=REQUIRED_CONTROL_PATHS.get(role),
            context=f"D0R1 control {role}",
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
        raise SourceGateError("D0R1 bound-file paths are not distinct and acyclic")
    identity = _file_record(contract_path, payload)
    identity["mode_octal"] = f"{stat.S_IMODE(contract_path.stat().st_mode):04o}"
    return value, payload, identity


def _qualification(contract: dict[str, object]) -> dict[str, object]:
    value = contract["source_qualification"]
    assert isinstance(value, dict)
    return value


def _verify_bound_files(
    workspace: Path,
    contract: dict[str, object],
) -> dict[str, object]:
    qualification = _qualification(contract)
    claims: dict[str, object] = {
        "control_bindings": {},
        "generic_compatibility_evidence": {},
        "protocol": None,
    }

    def verify(binding_value: object, *, context: str) -> dict[str, object]:
        binding = _validate_file_binding(
            binding_value,
            expected_path=None,
            context=context,
        )
        relative = str(binding["path"])
        path = workspace / Path(*PurePosixPath(relative).parts)
        try:
            resolved = path.resolve(strict=True)
            resolved.relative_to(workspace)
        except (OSError, ValueError) as error:
            raise SourceGateError(f"{context} escapes the workspace") from error
        if resolved != path:
            raise SourceGateError(f"{context} traverses a link")
        payload = _read_regular(path, maximum=MAX_CONTROL_BYTES, context=context)
        live_mode = f"{stat.S_IMODE(path.stat().st_mode):04o}"
        if (
            len(payload) != binding["size_bytes"]
            or _sha256(payload) != binding["sha256"]
            or (os.name == "posix" and live_mode != binding["mode_octal"])
        ):
            raise SourceGateError(f"{context} bytes or mode differ")
        return {
            "mode_octal": live_mode,
            "path": relative,
            "sha256": binding["sha256"],
            "size_bytes": binding["size_bytes"],
        }

    claims["protocol"] = verify(
        qualification["protocol"],
        context="D0R1 protocol",
    )
    generic = qualification["generic_compatibility_evidence"]
    assert isinstance(generic, dict)
    verified_generic = claims["generic_compatibility_evidence"]
    assert isinstance(verified_generic, dict)
    for role, binding in sorted(generic.items()):
        verified_generic[role] = verify(
            binding,
            context=f"D0R1 generic evidence {role}",
        )
    controls = qualification["control_bindings"]
    assert isinstance(controls, dict)
    verified_controls = claims["control_bindings"]
    assert isinstance(verified_controls, dict)
    for role, binding in sorted(controls.items()):
        verified_controls[role] = verify(
            binding,
            context=f"D0R1 control {role}",
        )
    return claims


def _load_manifest_module(workspace: Path) -> ModuleType:
    path = workspace / Path(*PurePosixPath(MANIFEST_TOOL_PATH).parts)
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError) as error:
        raise SourceGateError("source-manifest tool is unavailable") from error
    if resolved != path:
        raise SourceGateError("source-manifest tool traverses a link")
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_d0r1_source_manifest",
        path,
    )
    if spec is None or spec.loader is None:
        raise SourceGateError("source-manifest tool cannot be path-loaded")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def _verify_manifest(
    workspace: Path,
    contract: dict[str, object],
) -> dict[str, object]:
    qualification = _qualification(contract)
    binding = qualification["source_manifest"]
    assert isinstance(binding, dict)
    path = workspace / Path(*PurePosixPath(MANIFEST_PATH).parts)
    payload = _read_regular(
        path,
        maximum=MAX_MANIFEST_BYTES,
        context="D0R1 source manifest",
    )
    module = _load_manifest_module(workspace)
    try:
        header, records = module.parse_manifest_bytes(payload)
        verification = module.verify_workspace(workspace, payload)
    except Exception as error:
        raise SourceGateError(
            "D0R1 source manifest does not byte-equal the workspace inventory"
        ) from error
    if header.get("control_paths_excluded_from_records") != [
        CONTRACT_PATH,
        MANIFEST_PATH,
    ]:
        raise SourceGateError("D0R1 source-manifest exclusions differ")
    expected = {
        "entry_count": binding["entry_count"],
        "raw_sha256": binding["sha256"],
        "records_sha256": binding["records_sha256"],
        "size_bytes": binding["size_bytes"],
    }
    if dict(verification) != expected:
        raise SourceGateError("D0R1 source-manifest contract binding differs")
    recorded_paths = {item["path"] for item in records}
    required = {
        *RUFF_FILES,
        str(qualification["protocol"]["path"]),
        *(
            str(item["path"])
            for item in qualification["generic_compatibility_evidence"].values()
        ),
        *(str(item["path"]) for item in qualification["control_bindings"].values()),
    }
    if not required.issubset(recorded_paths):
        raise SourceGateError("D0R1 source manifest omits a required source path")
    return {
        "entry_count": verification["entry_count"],
        "path": MANIFEST_PATH,
        "records_sha256": verification["records_sha256"],
        "sha256": verification["raw_sha256"],
        "size_bytes": verification["size_bytes"],
        "workspace_inventory_equal": True,
    }


def _git_call(
    workspace: Path,
    arguments: tuple[str, ...],
    *,
    accepted_returncodes: frozenset[int] = frozenset({0}),
) -> tuple[int, str]:
    try:
        completed = subprocess.run(  # noqa: UP022
            ("git", *arguments),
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
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SourceGateError("bounded read-only Git query failed") from error
    if (
        completed.returncode not in accepted_returncodes
        or completed.stderr
        or len(completed.stdout) > MAX_GIT_BYTES
    ):
        raise SourceGateError(f"read-only Git query rejected: {' '.join(arguments)}")
    try:
        output = completed.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise SourceGateError("Git output is not strict UTF-8") from error
    return completed.returncode, output


def _git_text(workspace: Path, *arguments: str) -> str:
    return _git_call(workspace, tuple(arguments))[1]


def _tag_identity(
    workspace: Path,
    *,
    tag: str,
    expected_object: str,
    expected_commit: str,
    expected_tree: str,
    context: str,
) -> dict[str, str]:
    tag_ref = f"refs/tags/{tag}"
    observed = {
        "tag": tag,
        "tag_object": _git_text(workspace, "rev-parse", tag_ref).strip(),
        "commit": _git_text(workspace, "rev-parse", f"{tag}^{{commit}}").strip(),
        "tree": _git_text(workspace, "rev-parse", f"{tag}^{{tree}}").strip(),
    }
    if _git_text(workspace, "cat-file", "-t", tag_ref).strip() != "tag" or observed != {
        "tag": tag,
        "tag_object": expected_object,
        "commit": expected_commit,
        "tree": expected_tree,
    }:
        raise SourceGateError(f"{context} annotated-tag identity differs")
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
        raise SourceGateError("D0R1 source-tag payload is unsafe")
    header, separator, body = payload.partition(b"\n\n")
    if separator != b"\n\n" or not body.endswith(b"\n"):
        raise SourceGateError("D0R1 source-tag framing differs")
    headers = header.split(b"\n")
    if len(headers) != 4:
        raise SourceGateError("D0R1 source-tag header count differs")
    expected_headers = (
        f"object {commit_b}".encode("ascii"),
        b"type commit",
        f"tag {EXPECTED_SOURCE_TAG}".encode("ascii"),
    )
    if tuple(headers[:3]) != expected_headers:
        raise SourceGateError("D0R1 source-tag target header differs")
    try:
        tagger = headers[3].decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise SourceGateError("D0R1 source-tag tagger is not UTF-8") from error
    tagger_prefix = f"tagger {TAGGER_IDENTITY} "
    tagger_suffix = tagger.removeprefix(tagger_prefix)
    offset = r"[+-](?:(?:0[0-9]|1[0-3])[0-5][0-9]|1400)"
    if (
        tagger == tagger_suffix
        or re.fullmatch(rf"(?:0|[1-9][0-9]{{0,18}}) {offset}", tagger_suffix) is None
    ):
        raise SourceGateError("D0R1 source-tag tagger identity/date differs")
    try:
        rows = body[:-1].decode("ascii", errors="strict").split("\n")
    except UnicodeDecodeError as error:
        raise SourceGateError("D0R1 source-tag body is not ASCII") from error
    if not rows or rows[0] != SOURCE_TAG_NARRATIVE:
        raise SourceGateError("D0R1 source-tag narrative differs")
    fields: dict[str, str] = {}
    for row in rows[1:]:
        match = re.fullmatch(r"([a-z0-9][a-z0-9-]*): ([^\r\n]+)", row)
        if match is None:
            raise SourceGateError("D0R1 source-tag field syntax differs")
        key, value = match.groups()
        if key in fields or value != value.strip():
            raise SourceGateError("D0R1 source-tag field is duplicated or padded")
        fields[key] = value
    if tuple(fields) != SOURCE_TAG_FIELD_ORDER:
        raise SourceGateError("D0R1 source-tag field order differs")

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
        raise SourceGateError("D0R1 source-tag live binding differs")
    hex_fields = (
        "pretag-designated-receipt-sha256",
        "pretag-designated-outer-result-sha256",
    )
    if any(HEX64.fullmatch(fields[name]) is None for name in hex_fields):
        raise SourceGateError("D0R1 source-tag designated digest differs")
    run_id = fields["pretag-run-id"]
    if re.fullmatch(r"[1-9][0-9]{0,19}", run_id) is None:
        raise SourceGateError("D0R1 source-tag pretag run ID differs")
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
            raise SourceGateError("D0R1 source-tag artifact binding differs")
        artifact_ids.add(artifact_id)
    return fields


def _ref_exists(workspace: Path, ref: str) -> bool:
    code, output = _git_call(
        workspace,
        ("show-ref", "--verify", "--quiet", ref),
        accepted_returncodes=frozenset({0, 1}),
    )
    if output:
        raise SourceGateError("quiet Git ref query produced output")
    return code == 0


def _verify_git(
    workspace: Path,
    contract: dict[str, object],
    mode: str,
) -> dict[str, object]:
    qualification = _qualification(contract)
    repository = qualification["repository"]
    assert isinstance(repository, dict)
    commit_a = str(repository["commit_a"])
    tree_a = str(repository["tree_a"])
    head = _git_text(workspace, "rev-parse", "--verify", "HEAD").strip()
    tree = _git_text(workspace, "rev-parse", "HEAD^{tree}").strip()
    parents = _git_text(
        workspace,
        "rev-list",
        "--parents",
        "-n",
        "1",
        "HEAD",
    ).split()
    if any(HEX40.fullmatch(item) is None for item in (head, tree)):
        raise SourceGateError("Git B commit/tree identity is malformed")
    if parents != [head, commit_a]:
        raise SourceGateError("realized B does not have exactly one parent A")
    if _git_text(workspace, "rev-parse", f"{commit_a}^{{tree}}").strip() != tree_a:
        raise SourceGateError("contract A tree identity differs")
    if _git_text(
        workspace,
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
    ):
        raise SourceGateError("D0R1 source checkout is not clean")
    if _git_text(workspace, "remote", "get-url", "origin").strip() != EXPECTED_ORIGIN:
        raise SourceGateError("Git origin differs")

    compatibility = _tag_identity(
        workspace,
        tag=EXPECTED_COMPATIBILITY_TAG,
        expected_object=str(repository["compatibility_tag_object"]),
        expected_commit=commit_a,
        expected_tree=tree_a,
        context="D0R1 compatibility",
    )
    historical_claims = repository["historical_tags"]
    assert isinstance(historical_claims, list)
    historical = [
        _tag_identity(
            workspace,
            tag=str(item["tag"]),
            expected_object=str(item["tag_object"]),
            expected_commit=str(item["commit"]),
            expected_tree=str(item["tree"]),
            context=f"historical D0 tag {item['tag']}",
        )
        for item in historical_claims
    ]

    diff_rows: list[tuple[str, str]] = []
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
            raise SourceGateError("Git A..B diff row is malformed")
        diff_rows.append((parts[0], parts[1]))
    allowlist = repository["a_to_b_add_only_allowlist"]
    assert isinstance(allowlist, list)
    if (
        any(status_code != "A" for status_code, _path in diff_rows)
        or sorted(path for _status, path in diff_rows) != allowlist
    ):
        raise SourceGateError("Git A..B diff is not the exact add-only allowlist")

    tags_at_b = sorted(
        item
        for item in _git_text(workspace, "tag", "--points-at", "HEAD").splitlines()
        if item
    )
    source_ref = f"refs/tags/{EXPECTED_SOURCE_TAG}"
    qualification_ref = f"refs/tags/{EXPECTED_QUALIFICATION_TAG}"
    source_tag_object: str | None = None
    source_tag_fields: dict[str, str] | None = None
    if mode == "pretag":
        if tags_at_b:
            raise SourceGateError("pretag B unexpectedly has an exact tag")
        if _ref_exists(workspace, source_ref):
            raise SourceGateError("pretag source tag already exists")
    elif mode == "tag":
        if tags_at_b != [EXPECTED_SOURCE_TAG]:
            raise SourceGateError("tag-mode exact B tag set differs")
        if _git_text(workspace, "cat-file", "-t", source_ref).strip() != "tag":
            raise SourceGateError("D0R1 source tag is not annotated")
        source_tag_object = _git_text(
            workspace,
            "rev-parse",
            source_ref,
        ).strip()
        if (
            HEX40.fullmatch(source_tag_object) is None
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
            raise SourceGateError("D0R1 source tag identity or B target differs")
        raw_tag = _git_text(
            workspace,
            "cat-file",
            "tag",
            source_tag_object,
        ).encode("utf-8")
        contract_payload = _read_regular(
            workspace / Path(*PurePosixPath(CONTRACT_PATH).parts),
            maximum=MAX_CONTRACT_BYTES,
            context="D0R1 contract during source-tag verification",
        )
        source_tag_fields = _parse_source_tag_payload(
            raw_tag,
            commit_b=head,
            tree_b=tree,
            contract_sha256=_sha256(contract_payload),
            contract=contract,
        )
    else:
        raise SourceGateError("unknown source-gate mode")
    if _ref_exists(workspace, qualification_ref):
        raise SourceGateError("D0R1 qualification tag must remain absent")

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


def _validate_workspace(workspace: Path) -> Path:
    try:
        root = workspace.resolve(strict=True)
    except OSError as error:
        raise SourceGateError("workspace cannot be resolved") from error
    if root != workspace or not root.is_dir():
        raise SourceGateError("workspace is not a canonical directory")
    source_root = root / "src"
    try:
        source_root_resolved = source_root.resolve(strict=True)
        source_root_info = source_root.lstat()
    except OSError as error:
        raise SourceGateError("workspace src directory is absent") from error
    if (
        source_root_resolved != source_root
        or stat.S_ISLNK(source_root_info.st_mode)
        or not stat.S_ISDIR(source_root_info.st_mode)
    ):
        raise SourceGateError("workspace src directory is unsafe")
    required = set(RUFF_FILES) | {
        CONTRACT_PATH,
        MANIFEST_PATH,
        MANIFEST_TOOL_PATH,
    }
    for relative in sorted(required):
        path = root / Path(*PurePosixPath(relative).parts)
        try:
            resolved = path.resolve(strict=True)
            resolved.relative_to(root)
            info = path.lstat()
        except (OSError, ValueError) as error:
            raise SourceGateError(
                f"required source path is absent: {relative}"
            ) from error
        if (
            resolved != path
            or stat.S_ISLNK(info.st_mode)
            or not stat.S_ISREG(info.st_mode)
        ):
            raise SourceGateError(f"required source path is unsafe: {relative}")
    return root


def _validate_residency(workspace: Path, contract_path: Path) -> None:
    expected_runner = workspace / Path(*PurePosixPath(RUNNER_PATH).parts)
    expected_contract = workspace / Path(*PurePosixPath(CONTRACT_PATH).parts)
    try:
        executing_runner = Path(__file__).resolve(strict=True)
    except OSError as error:
        raise SourceGateError(
            "executing D0R1 source gate cannot be resolved"
        ) from error
    if executing_runner != expected_runner:
        raise SourceGateError("executing D0R1 source gate is not workspace-resident")
    if contract_path != expected_contract:
        raise SourceGateError("D0R1 contract is not workspace-resident")


def _child_environment(workspace: Path, temporary_root: Path) -> dict[str, str]:
    home = temporary_root / "home"
    tmpdir = temporary_root / "tmp"
    cache = temporary_root / "cache"
    for directory in (home, tmpdir, cache):
        directory.mkdir(mode=0o700)
    environment = dict(FIXED_ENVIRONMENT)
    environment.update(
        {
            "HOME": str(home),
            "PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin",
            "PYTHONPATH": str(workspace / "src"),
            "TMPDIR": str(tmpdir),
            "XDG_CACHE_HOME": str(cache),
        }
    )
    return environment


def _ruff_per_file_ignore_argv() -> tuple[str, ...]:
    return tuple(
        argument
        for path, codes in RUFF_EXTEND_PER_FILE_IGNORES
        for argument in (
            "--extend-per-file-ignores",
            ",".join(f"{path}:{code}" for code in codes),
        )
    )


def _ruff_argv(action: str) -> tuple[str, ...]:
    prefix = (sys.executable, "-B", "-m", "ruff")
    if action == "check":
        return (
            *prefix,
            "check",
            "--no-cache",
            *_ruff_per_file_ignore_argv(),
            *RUFF_FILES,
        )
    if action == "format":
        return (*prefix, "format", "--check", "--no-cache", *RUFF_FILES)
    raise SourceGateError("unknown fixed Ruff action")


def _pytest_common_argv(workspace: Path) -> tuple[str, ...]:
    return (
        sys.executable,
        "-B",
        "-m",
        "pytest",
        "-c",
        "/dev/null",
        f"--rootdir={workspace}",
        f"--confcutdir={workspace}",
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
    )


def _pytest_collect_argv(
    workspace: Path,
    basetemp: Path,
) -> tuple[str, ...]:
    return (
        *_pytest_common_argv(workspace),
        "--collect-only",
        f"--basetemp={basetemp}",
        *D0R1_TEST_FILES,
    )


def _pytest_argv(
    workspace: Path,
    junit: Path,
    basetemp: Path,
) -> tuple[str, ...]:
    return (
        *_pytest_common_argv(workspace),
        "-o",
        "junit_family=xunit2",
        "-o",
        "junit_suite_name=exp016-d0r1-source-v1",
        "-o",
        "junit_logging=no",
        f"--basetemp={basetemp}",
        f"--junitxml={junit}",
        *D0R1_TEST_FILES,
    )


def _fixed_commands(
    workspace: Path,
    temporary_root: Path,
) -> tuple[tuple[str, tuple[str, ...], int], ...]:
    return (
        ("ruff-check", _ruff_argv("check"), RUFF_TIMEOUT_SECONDS),
        ("ruff-format-check", _ruff_argv("format"), RUFF_TIMEOUT_SECONDS),
        (
            "pytest-collect",
            _pytest_collect_argv(
                workspace,
                temporary_root / "pytest-collect-basetemp",
            ),
            PYTEST_TIMEOUT_SECONDS,
        ),
        (
            "pytest",
            _pytest_argv(
                workspace,
                temporary_root / "pytest.junit.xml",
                temporary_root / "pytest-basetemp",
            ),
            PYTEST_TIMEOUT_SECONDS,
        ),
    )


def _terminate(process: subprocess.Popen[bytes]) -> str | None:
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
    except (OSError, ProcessLookupError) as error:
        return f"{type(error).__name__}: {error}"
    return None


def _run_one_command(
    *,
    name: str,
    argv: tuple[str, ...],
    timeout_seconds: int,
    workspace: Path,
    environment: dict[str, str],
    temporary_root: Path,
) -> tuple[dict[str, object], bytes, bytes]:
    if name not in COMMAND_NAMES:
        raise SourceGateError("command name is outside the fixed set")
    stdout_path = temporary_root / f"{name}.stdout"
    stderr_path = temporary_root / f"{name}.stderr"
    started = _utc_now()
    process: subprocess.Popen[bytes] | None = None
    timed_out = False
    execution_error: str | None = None
    cleanup_error: str | None = None
    with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
        try:
            process = subprocess.Popen(
                argv,
                cwd=workspace,
                env=environment,
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=stderr,
                shell=False,
                close_fds=True,
                start_new_session=True,
            )
            try:
                process.communicate(timeout=timeout_seconds)
            except subprocess.TimeoutExpired:
                timed_out = True
                cleanup_error = _terminate(process)
                try:
                    process.communicate(timeout=TERMINATION_GRACE_SECONDS)
                except (OSError, subprocess.SubprocessError) as error:
                    execution_error = f"{type(error).__name__}: {error}"
        except OSError as error:
            execution_error = f"{type(error).__name__}: {error}"
    stdout_payload = _read_regular(
        stdout_path,
        maximum=MAX_COMMAND_STREAM_BYTES,
        context=f"{name} stdout",
    )
    stderr_payload = _read_regular(
        stderr_path,
        maximum=MAX_COMMAND_STREAM_BYTES,
        context=f"{name} stderr",
    )
    returncode = None if process is None else process.returncode
    return (
        {
            "argv": list(argv),
            "cleanup_error": cleanup_error,
            "cwd": str(workspace),
            "ended_utc": _utc_now(),
            "environment_sha256": _sha256(_canonical_json_bytes(environment)),
            "execution_error": execution_error,
            "launched": process is not None,
            "name": name,
            "returncode": returncode,
            "shell": False,
            "signal": (
                -returncode if type(returncode) is int and returncode < 0 else None
            ),
            "started_utc": started,
            "stderr": {
                "sha256": _sha256(stderr_payload),
                "size_bytes": len(stderr_payload),
            },
            "stdout": {
                "sha256": _sha256(stdout_payload),
                "size_bytes": len(stdout_payload),
            },
            "timed_out": timed_out,
            "timeout_seconds": timeout_seconds,
        },
        stdout_payload,
        stderr_payload,
    )


def _nodeids_sha256(nodeids: tuple[str, ...]) -> str:
    return _sha256("".join(f"{nodeid}\n" for nodeid in nodeids).encode("utf-8"))


def _validate_nodeids(nodeids: list[str], *, context: str) -> tuple[str, ...]:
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
            raise SourceGateError(f"{context} contains an invalid nodeid")
    ordered = tuple(sorted(nodeids))
    if len(ordered) != len(set(ordered)):
        raise SourceGateError(f"{context} contains duplicate nodeids")
    if ARTIFACT_REQUIRED_NODEID in ordered:
        raise SourceGateError(f"{context} includes the artifact-required test")
    if (
        len(ordered) != EXPECTED_PYTEST_NODEID_COUNT
        or _nodeids_sha256(ordered) != EXPECTED_PYTEST_NODEIDS_SHA256
    ):
        raise SourceGateError(f"{context} differs from the frozen nodeid selection")
    return ordered


def _verify_pytest_collection(stdout: bytes, stderr: bytes) -> tuple[str, ...]:
    if stderr:
        raise SourceGateError("pytest collection wrote to stderr")
    if not stdout or b"\r" in stdout or b"\0" in stdout:
        raise SourceGateError("pytest collection stdout encoding differs")
    try:
        lines = stdout.decode("utf-8", errors="strict").splitlines()
    except UnicodeDecodeError as error:
        raise SourceGateError("pytest collection stdout is not UTF-8") from error
    summaries = [
        (index, PYTEST_COLLECTION_SUMMARY.fullmatch(line))
        for index, line in enumerate(lines)
        if PYTEST_COLLECTION_SUMMARY.fullmatch(line) is not None
    ]
    if len(summaries) != 1 or summaries[0][0] != len(lines) - 1:
        raise SourceGateError("pytest collection summary differs")
    summary = summaries[0][1]
    assert summary is not None
    nodeids = [line for line in lines[:-1] if line]
    ordered = _validate_nodeids(nodeids, context="pytest collection")
    selected = int(summary.group("selected"))
    total = int(summary.group("total"))
    deselected = int(summary.group("deselected"))
    if (
        selected != len(ordered)
        or deselected != EXPECTED_PYTEST_DESELECTED_COUNT
        or total != selected + deselected
    ):
        raise SourceGateError("pytest collection counters differ")
    return ordered


def _junit_nodeid(testcase: ElementTree.Element) -> str:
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
        raise SourceGateError("pytest JUnit testcase identity is malformed")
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
                raise SourceGateError("pytest JUnit testcase scope is malformed")
        else:
            continue
        return "::".join((path, *scopes, name))
    raise SourceGateError("pytest JUnit testcase module is outside the selection")


def _verify_junit(
    payload: bytes,
    *,
    collection_nodeids: tuple[str, ...],
) -> dict[str, object]:
    if not payload or len(payload) > MAX_JUNIT_BYTES:
        raise SourceGateError("pytest JUnit is empty or exceeds its byte bound")
    if b"<!DOCTYPE" in payload.upper() or b"<!ENTITY" in payload.upper():
        raise SourceGateError("pytest JUnit contains a forbidden declaration")
    try:
        root = ElementTree.fromstring(payload)
    except ElementTree.ParseError as error:
        raise SourceGateError("pytest JUnit is not well-formed XML") from error
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    if len(suites) != 1 or suites[0].attrib.get("name") != "exp016-d0r1-source-v1":
        raise SourceGateError("pytest JUnit suite identity differs")
    totals = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    try:
        for suite in suites:
            for name in totals:
                totals[name] += int(suite.attrib.get(name, "0"))
    except (TypeError, ValueError) as error:
        raise SourceGateError("pytest JUnit counters are malformed") from error
    if totals["tests"] <= 0 or totals["failures"] or totals["errors"]:
        raise SourceGateError("pytest JUnit does not prove a passing selection")
    testcases = suites[0].findall("testcase")
    observed_skips = 0
    junit_nodeids: list[str] = []
    skipped_nodeids: list[str] = []
    for testcase in testcases:
        children = list(testcase)
        if any(child.tag in {"failure", "error"} for child in children):
            raise SourceGateError("pytest JUnit contains a nonpassing testcase")
        nodeid = _junit_nodeid(testcase)
        junit_nodeids.append(nodeid)
        skip_count = sum(child.tag == "skipped" for child in children)
        if skip_count > 1:
            raise SourceGateError("pytest JUnit testcase has duplicate skip records")
        observed_skips += skip_count
        if skip_count:
            skipped_nodeids.append(nodeid)
    if len(testcases) != totals["tests"] or observed_skips != totals["skipped"]:
        raise SourceGateError("pytest JUnit testcase or skip count differs")
    ordered = _validate_nodeids(junit_nodeids, context="pytest JUnit")
    ordered_skips = tuple(sorted(skipped_nodeids))
    if (
        ordered != collection_nodeids
        or ordered_skips != EXPECTED_PYTEST_SKIPPED_NODEIDS
        or totals["tests"] - totals["skipped"] <= 0
    ):
        raise SourceGateError("pytest JUnit does not close the collected selection")
    return {
        **totals,
        "collection_nodeids_equal": True,
        "nodeid_count": len(ordered),
        "nodeid_scope": PYTEST_NODEID_SCOPE,
        "nodeids": list(ordered),
        "nodeids_sha256": _nodeids_sha256(ordered),
        "sha256": _sha256(payload),
        "size_bytes": len(payload),
        "skipped_nodeids": list(ordered_skips),
    }


def _base_receipt(
    *,
    workspace: Path,
    contract_path: Path,
    receipt_path: Path,
    mode: str,
) -> dict[str, object]:
    return {
        "authority": dict(SOURCE_ONLY_AUTHORITY),
        "bound_files": None,
        "commands": [],
        "contract": {
            "identity": None,
            "path": str(contract_path),
            "schema": None,
            "version": None,
        },
        "errors": [],
        "finished_utc": None,
        "junit": {
            "exists": False,
            "path": str(_output_sibling(receipt_path, "junit")),
        },
        "mode": mode,
        "outcome": "source-gate-preflight-failed",
        "receipt_path": str(receipt_path),
        "repository": None,
        "schema": RECEIPT_SCHEMA,
        "source_inventory": None,
        "source_only": True,
        "started_utc": _utc_now(),
        "status": "fail",
        "stderr": {
            "exists": False,
            "path": str(_output_sibling(receipt_path, "stderr")),
        },
        "stdout": {
            "exists": False,
            "path": str(_output_sibling(receipt_path, "stdout")),
        },
        "version": RECEIPT_VERSION,
        "workspace": str(workspace),
    }


def _error(stage: str, error: BaseException) -> dict[str, str]:
    return {
        "message": " ".join(str(error).split())[:1024],
        "stage": stage,
        "type": type(error).__name__,
    }


def run_gate(
    *,
    workspace: str | Path,
    contract: str | Path,
    receipt: str | Path,
    mode: str,
    _skip_platform_check: bool = False,
    _skip_residency_check: bool = False,
) -> dict[str, object]:
    """Run the closed D0R1 source gate and retain one terminal receipt."""

    workspace_path = Path(workspace).resolve(strict=False)
    contract_path = Path(contract).resolve(strict=False)
    receipt_path = Path(receipt).resolve(strict=False)
    if receipt_path.exists() or receipt_path.is_symlink():
        raise SourceGateError(f"output already exists: {receipt_path}")
    receipt_record = _base_receipt(
        workspace=workspace_path,
        contract_path=contract_path,
        receipt_path=receipt_path,
        mode=mode,
    )
    errors = receipt_record["errors"]
    assert isinstance(errors, list)
    temporary_root: Path | None = None
    stage = "preflight"
    try:
        if mode not in {"pretag", "tag"}:
            raise SourceGateError("mode must be pretag or tag")
        if not _skip_platform_check and (
            not sys.platform.startswith("linux") or os.name != "posix"
        ):
            raise SourceGateError("the D0R1 source gate requires Linux/POSIX")
        workspace_path = _validate_workspace(workspace_path)
        try:
            receipt_path.relative_to(workspace_path)
        except ValueError:
            pass
        else:
            raise SourceGateError("evidence outputs must be outside the workspace")
        receipt_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        contract_path = contract_path.resolve(strict=True)
        receipt_record["workspace"] = str(workspace_path)
        if not _skip_residency_check:
            _validate_residency(workspace_path, contract_path)

        frozen, contract_raw, contract_identity = _load_contract(
            workspace_path,
            contract_path,
        )
        contract_record = receipt_record["contract"]
        assert isinstance(contract_record, dict)
        contract_record.update(
            {
                "identity": contract_identity,
                "schema": frozen["schema"],
                "version": frozen["version"],
            }
        )
        stage = "bound-files"
        bound_pre = _verify_bound_files(workspace_path, frozen)
        receipt_record["bound_files"] = {"post": None, "pre": bound_pre}
        stage = "manifest"
        inventory_pre = _verify_manifest(workspace_path, frozen)
        stage = "git"
        git_pre = _verify_git(workspace_path, frozen, mode)
        receipt_record["repository"] = {"git_post": None, "git_pre": git_pre}
        receipt_record["source_inventory"] = {
            "post": None,
            "pre": inventory_pre,
            "pre_post_equal": False,
        }

        for output_role in ("junit", "stdout", "stderr"):
            output = _output_sibling(receipt_path, output_role)
            if output.exists() or output.is_symlink():
                raise SourceGateError(f"pre-existing {output_role} output is forbidden")

        stage = "commands"
        temporary_root = Path(
            tempfile.mkdtemp(
                prefix="exp016-d0r1-source-gate-",
                dir=receipt_path.parent,
            )
        )
        environment = _child_environment(workspace_path, temporary_root)
        all_stdout = bytearray()
        all_stderr = bytearray()
        command_records = receipt_record["commands"]
        assert isinstance(command_records, list)
        for name, argv, timeout_seconds in _fixed_commands(
            workspace_path,
            temporary_root,
        ):
            command_record, stdout_payload, stderr_payload = _run_one_command(
                name=name,
                argv=argv,
                timeout_seconds=timeout_seconds,
                workspace=workspace_path,
                environment=environment,
                temporary_root=temporary_root,
            )
            stdout_offset = len(all_stdout)
            stderr_offset = len(all_stderr)
            all_stdout.extend(stdout_payload)
            all_stderr.extend(stderr_payload)
            if (
                len(all_stdout) > MAX_COMBINED_STREAM_BYTES
                or len(all_stderr) > MAX_COMBINED_STREAM_BYTES
            ):
                raise SourceGateError("combined command stream exceeds its byte bound")
            command_record["stdout"]["offset_bytes"] = stdout_offset
            command_record["stderr"]["offset_bytes"] = stderr_offset
            command_records.append(command_record)
            if (
                command_record["returncode"] != 0
                or command_record["timed_out"] is not False
                or command_record["execution_error"] is not None
                or command_record["cleanup_error"] is not None
            ):
                break

        stdout_path = _output_sibling(receipt_path, "stdout")
        stderr_path = _output_sibling(receipt_path, "stderr")
        _write_exclusive(stdout_path, bytes(all_stdout))
        _write_exclusive(stderr_path, bytes(all_stderr))
        receipt_record["stdout"] = {
            "exists": True,
            **_file_record(stdout_path, bytes(all_stdout)),
        }
        receipt_record["stderr"] = {
            "exists": True,
            **_file_record(stderr_path, bytes(all_stderr)),
        }
        if (
            len(command_records) != len(COMMAND_NAMES)
            or [item["name"] for item in command_records] != list(COMMAND_NAMES)
            or any(item["returncode"] != 0 for item in command_records)
        ):
            raise SourceGateError("one or more fixed source checks failed")
        collect_record = command_records[COMMAND_NAMES.index("pytest-collect")]
        collect_stdout = collect_record["stdout"]
        collect_stderr = collect_record["stderr"]
        assert isinstance(collect_stdout, dict)
        assert isinstance(collect_stderr, dict)
        collect_stdout_offset = int(collect_stdout["offset_bytes"])
        collect_stdout_size = int(collect_stdout["size_bytes"])
        collect_stderr_offset = int(collect_stderr["offset_bytes"])
        collect_stderr_size = int(collect_stderr["size_bytes"])
        collection_nodeids = _verify_pytest_collection(
            bytes(
                all_stdout[
                    collect_stdout_offset : collect_stdout_offset + collect_stdout_size
                ]
            ),
            bytes(
                all_stderr[
                    collect_stderr_offset : collect_stderr_offset + collect_stderr_size
                ]
            ),
        )

        stage = "junit"
        junit_private = temporary_root / "pytest.junit.xml"
        junit_payload = _read_regular(
            junit_private,
            maximum=MAX_JUNIT_BYTES,
            context="pytest JUnit",
        )
        junit_verification = _verify_junit(
            junit_payload,
            collection_nodeids=collection_nodeids,
        )
        junit_path = _output_sibling(receipt_path, "junit")
        _write_exclusive(junit_path, junit_payload)
        receipt_record["junit"] = {
            "exists": True,
            "path": str(junit_path),
            **junit_verification,
        }

        stage = "postflight"
        frozen_post, contract_raw_post, contract_identity_post = _load_contract(
            workspace_path,
            contract_path,
        )
        bound_post = _verify_bound_files(workspace_path, frozen_post)
        if (
            frozen_post != frozen
            or contract_raw_post != contract_raw
            or contract_identity_post != contract_identity
            or bound_post != bound_pre
        ):
            raise SourceGateError(
                "D0R1 contract or bound files changed across qualification"
            )
        inventory_post = _verify_manifest(workspace_path, frozen_post)
        git_post = _verify_git(workspace_path, frozen_post, mode)
        bound_record = receipt_record["bound_files"]
        assert isinstance(bound_record, dict)
        bound_record["post"] = bound_post
        source_inventory = receipt_record["source_inventory"]
        assert isinstance(source_inventory, dict)
        source_inventory["post"] = inventory_post
        source_inventory["pre_post_equal"] = inventory_pre == inventory_post
        repository_record = receipt_record["repository"]
        assert isinstance(repository_record, dict)
        repository_record["git_post"] = git_post
        if inventory_pre != inventory_post or git_pre != git_post:
            raise SourceGateError("D0R1 source identity changed across qualification")

        receipt_record["status"] = "pass"
        receipt_record["outcome"] = "d0r1-source-qualified"
    except BaseException as error:  # noqa: BLE001
        wrapped = (
            SourceGateError(type(error).__name__)
            if isinstance(error, (KeyboardInterrupt, SystemExit))
            else error
        )
        errors.append(_error(stage, wrapped))
        receipt_record["status"] = "fail"
        if stage == "commands":
            receipt_record["outcome"] = "source-check-failed"
        elif stage == "postflight":
            receipt_record["outcome"] = "source-postflight-failed"
        else:
            receipt_record["outcome"] = "source-gate-preflight-failed"
    finally:
        if temporary_root is not None:
            try:
                shutil.rmtree(temporary_root)
            except OSError as error:
                errors.append(_error("cleanup", error))
                receipt_record["status"] = "fail"
                receipt_record["outcome"] = "source-gate-cleanup-failed"
        receipt_record["finished_utc"] = _utc_now()
        _write_exclusive(
            receipt_path,
            _canonical_json_bytes(receipt_record) + b"\n",
        )
    return receipt_record


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the fixed Experiment016 D0R1 source-only gate."
    )
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--mode", required=True, choices=("pretag", "tag"))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments = _parse_args(argv)
    try:
        result = run_gate(
            workspace=arguments.workspace,
            contract=arguments.contract,
            receipt=arguments.receipt,
            mode=arguments.mode,
        )
    except (OSError, SourceGateError, ValueError) as error:
        message = " ".join(str(error).split())[:512]
        print(f"D0R1 source gate rejected: {message}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "outcome": result["outcome"],
                "receipt": str(arguments.receipt.resolve(strict=False)),
                "status": result["status"],
            },
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        )
    )
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
