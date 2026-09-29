"""Independently verify an Experiment016 G1 source-gate success receipt.

This verifier deliberately does not import the gate runner, the JUnit verifier,
or the v6 contract helper.  It reconstructs their security-relevant constants,
parses the retained JUnit independently, and compares the frozen source
manifest with a fresh inventory of the whole workspace.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import xml.etree.ElementTree as ET


CONTRACT_PATH = "provenance/g1/exp016-g1-linux-source-gate-v6.json"
SOURCE_MANIFEST_PATH = "provenance/g1/exp016-g1-source-manifest-v4.jsonl"
RECEIPT_NAME = "exp016-g1-source-v4.receipt.json"
JUNIT_NAME = "exp016-g1-source-v4.junit.xml"
STDOUT_NAME = "exp016-g1-source-v4.stdout.txt"
STDERR_NAME = "exp016-g1-source-v4.stderr.txt"
RUNNER_PATH = "tools/run_exp016_g1_source_gate.py"
COLLECTION_LEDGER_PATH = "provenance/g1/exp016-g1-linux-testcase-ledger-v4.jsonl"
COLLECTION_RECEIPT_PATH = (
    "provenance/g1/exp016-g1-linux-testcase-collection-receipt-v4.json"
)
JUNIT_VERIFIER_PATH = "tools/verify_exp016_g1_junit.py"
OUTER_VERIFIER_PATH = "tools/verify_exp016_g1_source_receipt.py"

CONTRACT_SCHEMA = "waferqeq.exp016.g1-linux-source-gate.v6"
RECORD_SCHEMA = "waferqeq.exp016.g1-linux-source-gate-record.v6"
CONTRACT_VERSION = 6
RECORD_VERSION = 6
COLLECTOR_PATH = "tools/collect_exp016_g1_testcase_ledger.py"
RECEIPT_SCHEMA = "waferqeq.exp016.g1-linux-source-gate-receipt.v2"
INNER_RESULT_SCHEMA = "waferqeq.exp016.g1-linux-source-gate-result.v1"
OUTER_RESULT_SCHEMA = "waferqeq.exp016.g1-linux-source-gate-outer-result.v1"
SOURCE_MANIFEST_SCHEMA = "waferqeq.exp016.g1-source-manifest.v2"
SOURCE_MODE_SCOPE = (
    "regular-file-mode-normalized-to-100755-if-any-execute-bit-else-100644-v1"
)
SOURCE_RECORDS_SCOPE = "sha256-of-sorted-canonical-ascii-json-file-records-with-lf-v1"
TESTCASE_DIGEST_SCOPE = (
    "sha256-of-sorted-canonical-ascii-json-testcase-tuples-with-lf-v1"
)
JUNIT_SUITE_NAME = "exp016-g1-source-v4"
SOURCE_INVENTORY_SCOPE = (
    "all-regular-workspace-files-except-dot-git-and-two-control-files-v1"
)
PYTEST_TIMEOUT_SECONDS = 900
TERMINATION_GRACE_SECONDS = 10

MAX_CONTRACT_BYTES = 1 * 1024 * 1024
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_JUNIT_BYTES = 16 * 1024 * 1024
MAX_STDIO_BYTES = 16 * 1024 * 1024
NODEID_DIGEST_SCOPE = "sha256-of-sorted-canonical-ascii-json-nodeids-with-lf-v1"
LEDGER_HEADER_SCHEMA = "waferqeq.exp016.g1-testcase-ledger-header.v1"
LEDGER_ENTRY_SCHEMA = "waferqeq.exp016.g1-testcase-ledger-entry.v1"
COLLECTION_RECEIPT_SCHEMA = "waferqeq.exp016.g1-testcase-collection-receipt.v2"
COLLECTION_RECEIPT_VERSION = 2
COLLECTION_PATH_SEMANTICS = (
    "absolute-collection-origin-provenance-with-role-relative-replay-v1"
)
RECEIPT_PATH_SEMANTICS = (
    "absolute-execution-origin-provenance-with-role-relative-replay-v1"
)
COLLECTION_SYSTEM_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
COLLECTION_MODE = "pytest-collect-only-no-test-call-v1"
EXPECTED_PYTEST = "9.1.1"
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
MAX_XML_ELEMENTS = 10_000
MAX_XML_DEPTH = 8
MAX_TESTCASE_TEXT_CHARS = 32_768
MAX_SOURCE_FILE_BYTES = 64 * 1024 * 1024
MAX_SOURCE_FILES = 100_000
MAX_SOURCE_TOTAL_BYTES = 8 * 1024 * 1024 * 1024

SHA256_RE = re.compile(r"[0-9a-f]{64}")
GIT_OID_RE = re.compile(r"[0-9a-f]{40}")
UTC_SECONDS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
GIT_REGULAR_MODES = frozenset({"100644", "100755"})

TEST_FILES = (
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

DESELECTED_NODES = (
    "tests/test_experiment016_observation_supervisor.py::"
    "test_supervisor_is_explicitly_unrunnable_on_non_posix",
    "tests/test_experiment016_runtime_production.py::"
    "test_supervisor_is_explicitly_posix_only",
)

AUTHORIZATION = {
    "compiler_observation": False,
    "compile_promotion": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "wse_launch": False,
    "performance_claim": False,
}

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

EXPECTED_OWNER = {
    "name": "Ey\u00fcp Ba\u015faran",
    "github": "eyupbasaran",
    "email": "ebasaran21@ku.edu.tr",
}

CONTROL_BINDING_PATHS = {
    "contract_loader": "tools/exp016_g1_contract.py",
    "contract_minter": "tools/mint_exp016_g1_contract.py",
    "junit_verifier": JUNIT_VERIFIER_PATH,
    "source_manifest_builder": "tools/build_exp016_g1_source_manifest.py",
    "ledger_collector": COLLECTOR_PATH,
    "outer_receipt_verifier": OUTER_VERIFIER_PATH,
    "runner": RUNNER_PATH,
    "pretag_workflow": ".github/workflows/exp016-g1-source-v4-pretag.yml",
    "workflow": ".github/workflows/exp016-g1-source-v4.yml",
}

TRUST_DOCUMENT_PATHS = (
    ("trust_decision", "provenance/g1/exp016-simulator-trust-boundary-v1.json"),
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

CONTROL_EXCLUSIONS = (CONTRACT_PATH, SOURCE_MANIFEST_PATH)


class ReceiptError(ValueError):
    """A retained receipt or one of its bound inputs is not exact."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _reject(code: str, message: str) -> None:
    raise ReceiptError(code, message)


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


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


def _validate_json_tree(value: object, *, depth: int = 0) -> int:
    if depth > 32:
        _reject("E123", "JSON nesting exceeds the accepted limit")
    if value is None or isinstance(value, (str, bool)):
        return 1
    if type(value) is int:
        if not -(2**63) <= value < 2**63:
            _reject("E124", "JSON integer is outside the accepted range")
        return 1
    if isinstance(value, float):
        _reject("E125", "JSON floating-point values are forbidden")
    if isinstance(value, list):
        nodes = 1 + sum(_validate_json_tree(item, depth=depth + 1) for item in value)
    elif isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            _reject("E126", "JSON object key is not text")
        nodes = 1 + sum(
            _validate_json_tree(item, depth=depth + 1) for item in value.values()
        )
    else:
        _reject("E127", "JSON contains an unsupported value")
    if nodes > 200_000:
        _reject("E128", "JSON node count exceeds the accepted limit")
    return nodes


def _parse_json_bytes(
    payload: bytes,
    *,
    label: str,
    canonical_document: bool,
    trailing_lf: bool = True,
) -> dict[str, object]:
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        _reject("E120", f"{label} is not strict UTF-8")
    if text.startswith("\ufeff"):
        _reject("E120", f"{label} has a forbidden UTF-8 BOM")
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except ReceiptError:
        raise
    except (UnicodeError, json.JSONDecodeError):
        _reject("E120", f"{label} is not valid JSON")
    if not isinstance(value, dict):
        _reject("E120", f"{label} is not a JSON object")
    _validate_json_tree(value)
    terminator = b"\n" if trailing_lf else b""
    if canonical_document and payload != _canonical_json_bytes(value) + terminator:
        _reject("E129", f"{label} canonical ASCII JSON framing differs")
    return value


def _file_snapshot(info: os.stat_result) -> tuple[int, int, int, int, int, int]:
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
    max_bytes: int,
    allow_empty: bool = False,
) -> tuple[bytes, os.stat_result]:
    try:
        before = path.lstat()
    except OSError:
        _reject("E110", f"{label} cannot be stated")
    if not stat.S_ISREG(before.st_mode):
        _reject("E111", f"{label} is not a regular file")
    if before.st_size < 0 or before.st_size > max_bytes:
        _reject("E112", f"{label} size is outside the accepted limit")
    if not allow_empty and before.st_size == 0:
        _reject("E112", f"{label} must not be empty")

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
        if not stat.S_ISREG(opened.st_mode):
            _reject("E111", f"{label} opened object is not regular")
        if _file_snapshot(before) != _file_snapshot(opened):
            _reject("E113", f"{label} identity changed before opening")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(1024 * 1024, max_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > max_bytes:
                _reject("E112", f"{label} size is outside the accepted limit")
        after_read = os.fstat(descriptor)
    except ReceiptError:
        raise
    except OSError:
        _reject("E114", f"{label} cannot be opened or read")
    finally:
        if descriptor is not None:
            os.close(descriptor)

    try:
        after_path = path.lstat()
    except OSError:
        _reject("E115", f"{label} disappeared while being read")
    snapshot = _file_snapshot(opened)
    if snapshot != _file_snapshot(after_read) or snapshot != _file_snapshot(after_path):
        _reject("E116", f"{label} identity changed while being read")
    payload = b"".join(chunks)
    if len(payload) != opened.st_size:
        _reject("E116", f"{label} size changed while being read")
    return payload, opened


def _real_directory(path: Path, *, label: str) -> Path:
    try:
        info = path.lstat()
        resolved = path.resolve(strict=True)
    except OSError:
        _reject("E100", f"{label} cannot be resolved")
    if not stat.S_ISDIR(info.st_mode):
        _reject("E101", f"{label} is not a real directory")
    return resolved


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def _exact_keys(value: object, expected: set[str], *, code: str, label: str) -> dict:
    if not isinstance(value, dict) or set(value) != expected:
        _reject(code, f"{label} field shape differs")
    return value


def _exact_int(value: object, *, code: str, label: str, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        _reject(code, f"{label} is not an accepted integer")
    return value


def _exact_text(
    value: object,
    *,
    code: str,
    label: str,
    maximum: int = 4096,
) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > maximum
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        _reject(code, f"{label} is not accepted text")
    return value


def _testcase_identity_text(
    value: object,
    *,
    code: str,
    label: str,
) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > MAX_TESTCASE_TEXT_CHARS
        or any(
            ord(character) < 32
            or ord(character) == 127
            or 0xD800 <= ord(character) <= 0xDFFF
            for character in value
        )
    ):
        _reject(code, f"{label} is not accepted testcase identity text")
    return value


def _lower_sha256(value: object, *, code: str, label: str) -> str:
    if not isinstance(value, str) or SHA256_RE.fullmatch(value) is None:
        _reject(code, f"{label} is not lowercase SHA-256")
    return value


def _utc_seconds(value: object, *, code: str, label: str) -> datetime:
    if not isinstance(value, str) or UTC_SECONDS_RE.fullmatch(value) is None:
        _reject(code, f"{label} is not canonical UTC seconds")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        _reject(code, f"{label} is not a real UTC timestamp")


def _safe_relative_path(value: object, *, code: str, label: str) -> str:
    text = _exact_text(value, code=code, label=label, maximum=8192)
    if "\\" in text or text.startswith("/") or text.endswith("/"):
        _reject(code, f"{label} is not a canonical relative POSIX path")
    parts = PurePosixPath(text).parts
    if not parts or any(part in {"", ".", ".."} for part in parts):
        _reject(code, f"{label} is not a canonical relative POSIX path")
    if PurePosixPath(*parts).as_posix() != text:
        _reject(code, f"{label} is not a canonical relative POSIX path")
    return text


def _mode_string(info: os.stat_result) -> str:
    return "100755" if info.st_mode & 0o111 else "100644"


def _file_evidence(
    value: object,
    *,
    path: Path | PurePosixPath,
    code: str,
    label: str,
    payload: bytes | None,
    max_size: int,
) -> dict:
    evidence = _exact_keys(
        value,
        {"exists", "path", "regular_file", "size_bytes", "sha256"},
        code=code,
        label=label,
    )
    if evidence["exists"] is not True or evidence["regular_file"] is not True:
        _reject(code, f"{label} does not attest a regular file")
    if evidence["path"] != str(path):
        _reject(code, f"{label} path differs")
    size = _exact_int(
        evidence["size_bytes"], code=code, label=f"{label} size", minimum=0
    )
    if size > max_size:
        _reject(code, f"{label} size exceeds the accepted limit")
    digest = _lower_sha256(evidence["sha256"], code=code, label=f"{label} digest")
    if payload is not None and (size != len(payload) or digest != _sha256(payload)):
        _reject(code, f"{label} byte evidence differs")
    return evidence


def _parse_source_manifest(payload: bytes) -> tuple[dict, list[dict]]:
    if not payload.endswith(b"\n") or b"\r" in payload:
        _reject("E140", "source manifest line framing differs")
    raw_lines = payload[:-1].split(b"\n")
    if len(raw_lines) < 2 or any(not line for line in raw_lines):
        _reject("E140", "source manifest must contain a header and records")
    parsed: list[dict] = []
    for line in raw_lines:
        value = _parse_json_bytes(
            line,
            label="source manifest line",
            canonical_document=False,
        )
        if line != _canonical_json_bytes(value):
            _reject("E141", "source manifest line is not canonical ASCII JSON")
        parsed.append(value)

    header = _exact_keys(
        parsed[0],
        {
            "schema",
            "version",
            "inventory_scope",
            "mode_scope",
            "hash_algorithm",
            "entry_count",
            "records_digest_scope",
            "records_sha256",
            "control_paths_excluded_from_records",
        },
        code="E142",
        label="source manifest header",
    )
    if (
        header["schema"] != SOURCE_MANIFEST_SCHEMA
        or header["version"] != 2
        or type(header["version"]) is not int
        or header["inventory_scope"] != SOURCE_INVENTORY_SCOPE
        or header["hash_algorithm"] != "sha256"
        or header["mode_scope"] != SOURCE_MODE_SCOPE
        or header["records_digest_scope"] != SOURCE_RECORDS_SCOPE
        or header["control_paths_excluded_from_records"] != list(CONTROL_EXCLUSIONS)
    ):
        _reject("E142", "source manifest header identity differs")
    records = parsed[1:]
    if _exact_int(
        header["entry_count"],
        code="E142",
        label="source manifest entry count",
        minimum=1,
    ) != len(records):
        _reject("E142", "source manifest entry count differs")

    previous: str | None = None
    folded_paths: set[str] = set()
    for record in records:
        item = _exact_keys(
            record,
            {"path", "mode", "size_bytes", "sha256"},
            code="E143",
            label="source manifest record",
        )
        path = _safe_relative_path(
            item["path"], code="E143", label="source manifest record path"
        )
        mode = item["mode"]
        if not isinstance(mode, str) or mode not in GIT_REGULAR_MODES:
            _reject("E143", "source manifest record mode differs")
        size = _exact_int(
            item["size_bytes"],
            code="E143",
            label="source manifest record size",
            minimum=0,
        )
        if size > MAX_SOURCE_FILE_BYTES:
            _reject("E143", "source manifest record size exceeds the limit")
        _lower_sha256(
            item["sha256"],
            code="E143",
            label="source manifest record digest",
        )
        if path in CONTROL_EXCLUSIONS or path == ".git" or path.startswith(".git/"):
            _reject("E143", "source manifest includes an excluded control path")
        folded = path.casefold()
        if previous is not None and path <= previous:
            _reject("E143", "source manifest paths are not strictly sorted")
        if folded in folded_paths:
            _reject("E143", "source manifest has a case-fold path collision")
        previous = path
        folded_paths.add(folded)

    records_bytes = b"".join(_canonical_json_bytes(item) + b"\n" for item in records)
    expected_digest = _lower_sha256(
        header["records_sha256"],
        code="E142",
        label="source manifest records digest",
    )
    if _sha256(records_bytes) != expected_digest:
        _reject("E144", "source manifest records digest differs")
    return header, records


def _inventory_workspace(workspace: Path) -> tuple[list[dict], dict[str, bytes]]:
    records: list[dict] = []
    payloads: dict[str, bytes] = {}
    folded_paths: set[str] = set()
    total_bytes = 0

    def visit(directory: Path, prefix: tuple[str, ...]) -> None:
        nonlocal total_bytes
        if len(prefix) > 64:
            _reject("E150", "workspace directory depth exceeds the accepted limit")
        try:
            entries = sorted(os.scandir(directory), key=lambda item: item.name)
        except OSError:
            _reject("E150", "workspace directory cannot be enumerated")
        try:
            for entry in entries:
                if not prefix and entry.name == ".git":
                    continue
                relative = "/".join((*prefix, entry.name))
                _safe_relative_path(
                    relative, code="E150", label="workspace inventory path"
                )
                path = Path(entry.path)
                try:
                    info = entry.stat(follow_symlinks=False)
                except OSError:
                    _reject("E150", "workspace inventory entry cannot be stated")
                if stat.S_ISLNK(info.st_mode):
                    _reject("E151", "workspace contains a symbolic link")
                if stat.S_ISDIR(info.st_mode):
                    visit(path, (*prefix, entry.name))
                    continue
                if not stat.S_ISREG(info.st_mode):
                    _reject("E151", "workspace contains a special file")
                if relative in CONTROL_EXCLUSIONS:
                    continue
                folded = relative.casefold()
                if folded in folded_paths:
                    _reject("E151", "workspace has a case-fold path collision")
                folded_paths.add(folded)
                if len(records) >= MAX_SOURCE_FILES:
                    _reject("E152", "workspace file count exceeds the accepted limit")
                payload, opened = _read_regular_bytes(
                    path,
                    label="workspace source file",
                    max_bytes=MAX_SOURCE_FILE_BYTES,
                    allow_empty=True,
                )
                total_bytes += len(payload)
                if total_bytes > MAX_SOURCE_TOTAL_BYTES:
                    _reject("E152", "workspace source bytes exceed the accepted limit")
                records.append(
                    {
                        "path": relative,
                        "mode": _mode_string(opened),
                        "size_bytes": len(payload),
                        "sha256": _sha256(payload),
                    }
                )
                payloads[relative] = payload
        finally:
            for entry in entries:
                entry = None

    visit(workspace, ())
    records.sort(key=lambda item: item["path"])
    if not records:
        _reject("E152", "workspace source inventory is empty")
    return records, payloads


def _contract_file_binding(value: object, *, label: str, path: str) -> dict:
    binding = _exact_keys(value, {"path", "sha256"}, code="E131", label=label)
    if _safe_relative_path(binding["path"], code="E131", label=f"{label} path") != path:
        _reject("E131", f"{label} path differs")
    _lower_sha256(binding["sha256"], code="E131", label=f"{label} digest")
    return binding


def _validate_claim_boundary(value: object) -> None:
    boundary = _exact_keys(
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
        code="E131",
        label="contract claim boundary",
    )
    expected = {
        "boundary": "non-hostile dedicated-VM scientific reproducibility",
        "gate_scope": "source-and-protocol-freeze",
        "source_only": True,
        "external_sdk_or_simulator_invocation_allowed": False,
        "malicious_same_uid_tamper_resistance_claimed": False,
        "malicious_root_tamper_resistance_claimed": False,
        "performance_evidence_allowed": False,
    }
    if boundary != expected:
        _reject("E131", "contract claim boundary differs")
    boolean_keys = set(expected) - {"boundary", "gate_scope"}
    if any(type(boundary[key]) is not bool for key in boolean_keys):
        _reject("E131", "contract claim-boundary Boolean type differs")


def _validate_authorization_map(value: object, *, code: str, label: str) -> dict:
    authorization = _exact_keys(value, set(AUTHORIZATION), code=code, label=label)
    if any(authorization[key] is not False for key in AUTHORIZATION):
        _reject(code, f"{label} differs")
    return authorization


def _validate_owner(value: object) -> None:
    owner = _exact_keys(value, set(EXPECTED_OWNER), code="E131", label="contract owner")
    if owner != EXPECTED_OWNER:
        _reject("E131", "contract owner differs")


def _validate_platform(value: object) -> None:
    platform = _exact_keys(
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
        code="E131",
        label="contract platform",
    )
    expected = {
        "os_release_id": "ubuntu",
        "os_release_version_id": "24.04",
        "architecture": "x86_64",
        "python_implementation": "CPython",
        "python_version": "3.12.3",
        "python_abi": "cp312",
        "pytest_version": EXPECTED_PYTEST,
        "locale": "C.UTF-8",
    }
    if any(platform.get(key) != item for key, item in expected.items()):
        _reject("E131", "contract platform differs")


def _validate_repository(value: object) -> None:
    repository = _exact_keys(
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
        code="E131",
        label="contract repository",
    )
    if (
        repository["origin"] != "https://github.com/eyupbasaran/wafer-qeq.git"
        or repository["visibility"] != "private"
    ):
        _reject("E131", "contract repository identity differs")
    g0 = _exact_keys(
        repository["g0_parent"],
        {"tag", "tag_object", "commit", "tree", "path_count"},
        code="E131",
        label="contract G0 parent",
    )
    if g0 != {
        "tag": "private-g0-source-v2",
        "tag_object": "c12837f173799602ae19e7232279c9ec08cb610a",
        "commit": "a29d94637e2e4cab3c217ad6f28db26f588dde14",
        "tree": "f7993213ffc9836cbed716ecb44096e252abb395",
        "path_count": 106,
    } or any(
        not isinstance(g0[key], str) or GIT_OID_RE.fullmatch(g0[key]) is None
        for key in ("tag_object", "commit", "tree")
    ):
        _reject("E131", "contract G0 parent differs")
    predecessor = _exact_keys(
        repository["qualified_g1_predecessor"],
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
        code="E131",
        label="contract qualified G1 predecessor",
    )
    expected_predecessor = {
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
        "authorization": dict(AUTHORIZATION),
        "immutable_and_qualified": True,
    }
    for key in (
        "tag_object",
        "commit",
        "tree",
    ):
        if (
            not isinstance(predecessor[key], str)
            or GIT_OID_RE.fullmatch(predecessor[key]) is None
        ):
            _reject("E131", "contract qualified G1 predecessor object differs")
    for key in (
        "contract_sha256",
        "contract_record_sha256",
        "source_manifest_sha256",
        "source_manifest_records_sha256",
        "collection_receipt_sha256",
        "collection_ledger_sha256",
        "workflow_sha256",
        "pretag_workflow_sha256",
        "github_artifact_sha256",
        "canonical_source_gate_receipt_sha256",
        "canonical_source_gate_outer_result_sha256",
    ):
        _lower_sha256(
            predecessor[key],
            code="E131",
            label=f"contract qualified G1 predecessor {key}",
        )
    for key in (
        "path_count",
        "github_run_id",
        "github_run_attempt",
        "github_job_id",
        "github_artifact_id",
        "github_artifact_size_bytes",
        "canonical_source_gate_receipt_replica",
        "canonical_source_gate_receipt_size_bytes",
        "passed",
        "failed",
        "errors",
        "skipped",
        "deselected",
    ):
        _exact_int(
            predecessor[key],
            code="E131",
            label=f"contract qualified G1 predecessor {key}",
            minimum=0,
        )
    for key in (
        "process_launched",
        "pytest_executed",
        "source_only",
        "immutable_and_qualified",
    ):
        if type(predecessor[key]) is not bool:
            _reject("E131", "contract qualified G1 predecessor Boolean differs")
    _validate_authorization_map(
        predecessor["authorization"],
        code="E131",
        label="contract qualified G1 predecessor authorization",
    )
    if predecessor != expected_predecessor:
        _reject("E131", "contract qualified G1 predecessor differs")

    tag = _exact_keys(
        repository["g1_tag_policy"],
        {
            "required_tag",
            "annotated_required",
            "signature_required",
            "g0_ancestry_required",
            "failed_g1_predecessor_ancestry_required",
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
            "qualified_g1_predecessor_ancestry_required",
            "prior_qualified_tag_object_in_message_required",
            "source_gate_status_in_message_required",
            "canonical_source_gate_receipt_replica_in_message_required",
            "canonical_source_gate_receipt_sha256_in_message_required",
            "canonical_source_gate_outer_result_sha256_in_message_required",
        },
        code="E131",
        label="contract G1 tag policy",
    )
    if (
        tag.get("required_tag") != "private-g1-exp016-source-v4"
        or tag.get("signature_required") is not False
        or any(
            item is not True
            for key, item in tag.items()
            if key not in {"required_tag", "signature_required"}
        )
    ):
        _reject("E131", "contract G1 tag policy differs")

    worktree = _exact_keys(
        repository["worktree_policy"],
        {
            "clean_required",
            "detached_head_required",
            "sparse_checkout_forbidden",
            "submodules_forbidden",
            "untracked_paths_forbidden",
        },
        code="E131",
        label="contract worktree policy",
    )
    if any(item is not True for item in worktree.values()):
        _reject("E131", "contract worktree policy differs")

    bindings = _exact_keys(
        repository["control_bindings"],
        set(CONTROL_BINDING_PATHS),
        code="E131",
        label="contract control bindings",
    )
    for role, path in CONTROL_BINDING_PATHS.items():
        _contract_file_binding(
            bindings[role], label=f"contract {role} binding", path=path
        )

    locks = _exact_keys(
        repository["dependency_locks"],
        {
            "development",
            "runtime_constraints",
            "install_arguments",
            "expected_distributions",
        },
        code="E131",
        label="contract dependency locks",
    )
    _contract_file_binding(
        locks["development"],
        label="contract development lock",
        path="requirements/linux-py312-dev-formal.txt",
    )
    _contract_file_binding(
        locks["runtime_constraints"],
        label="contract runtime lock",
        path="requirements/linux-py312-runtime-constraints.txt",
    )
    if locks["install_arguments"] != [
        "--require-hashes",
        "--only-binary=:all:",
        "--no-deps",
    ]:
        _reject("E131", "contract dependency install arguments differ")
    distributions = locks["expected_distributions"]
    if not isinstance(distributions, list):
        _reject("E131", "contract expected distributions differ")
    actual_distributions: list[tuple[str, str]] = []
    for item in distributions:
        distribution = _exact_keys(
            item,
            {"name", "version"},
            code="E131",
            label="contract expected distribution",
        )
        actual_distributions.append((distribution["name"], distribution["version"]))
    if tuple(actual_distributions) != EXPECTED_DISTRIBUTIONS:
        _reject("E131", "contract expected distributions differ")

    documents = repository["trust_documents"]
    if not isinstance(documents, list):
        _reject("E131", "contract trust documents differ")
    identities: list[tuple[str, str]] = []
    for item in documents:
        document = _exact_keys(
            item,
            {"role", "path", "sha256"},
            code="E131",
            label="contract trust-document binding",
        )
        identities.append((document["role"], document["path"]))
        _lower_sha256(
            document["sha256"],
            code="E131",
            label="trust-document digest",
        )
    if tuple(identities) != TRUST_DOCUMENT_PATHS:
        _reject("E131", "contract trust-document identities differ")


def _validate_contract_source_bindings(
    record: dict,
    source_payloads: dict[str, bytes],
) -> None:
    repository = record["repository"]
    assert isinstance(repository, dict)
    bindings = repository["control_bindings"]
    locks = repository["dependency_locks"]
    documents = repository["trust_documents"]
    assert isinstance(bindings, dict)
    assert isinstance(locks, dict)
    assert isinstance(documents, list)
    candidates: list[tuple[str, dict]] = []
    for role in CONTROL_BINDING_PATHS:
        binding = bindings[role]
        assert isinstance(binding, dict)
        candidates.append((f"control binding {role}", binding))
    for role in ("development", "runtime_constraints"):
        binding = locks[role]
        assert isinstance(binding, dict)
        candidates.append((f"dependency lock {role}", binding))
    for item in documents:
        assert isinstance(item, dict)
        candidates.append((f"trust document {item['role']}", item))
    for label, binding in candidates:
        path = binding["path"]
        digest = binding["sha256"]
        assert isinstance(path, str)
        assert isinstance(digest, str)
        payload = source_payloads.get(path)
        if payload is None:
            _reject("E156", f"workspace is missing a frozen {label}")
        if _sha256(payload) != digest:
            _reject("E156", f"workspace {label} digest differs")


def _validate_contract(contract: dict, manifest_raw: bytes) -> tuple[dict, dict]:
    envelope = _exact_keys(
        contract,
        {"schema", "version", "record", "record_sha256"},
        code="E130",
        label="v6 contract envelope",
    )
    if (
        envelope["schema"] != CONTRACT_SCHEMA
        or envelope["version"] != CONTRACT_VERSION
        or type(envelope["version"]) is not int
    ):
        _reject("E130", "v6 contract envelope identity differs")
    record = _exact_keys(
        envelope["record"],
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
        code="E131",
        label="v6 contract record",
    )
    if (
        record["schema"] != RECORD_SCHEMA
        or record["version"] != RECORD_VERSION
        or type(record["version"]) is not int
        or record["gate_id"] != "EXP016-G1-SOURCE"
        or record["state"] != "frozen-source-only"
    ):
        _reject("E131", "v6 contract record identity differs")
    _utc_seconds(record["frozen_at_utc"], code="E131", label="contract frozen time")
    _validate_claim_boundary(record["claim_boundary"])
    _validate_owner(record["owner"])
    _validate_repository(record["repository"])
    _validate_platform(record["platform"])

    record_digest = _lower_sha256(
        envelope["record_sha256"],
        code="E132",
        label="contract record digest",
    )
    if record_digest != _sha256(_canonical_json_bytes(record)):
        _reject("E132", "contract record digest differs")

    source = _exact_keys(
        record["source_manifest"],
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
        code="E133",
        label="contract source-manifest binding",
    )
    if (
        source["path"] != SOURCE_MANIFEST_PATH
        or source["schema"] != SOURCE_MANIFEST_SCHEMA
        or source["inventory_scope"] != SOURCE_INVENTORY_SCOPE
        or source["mode_scope"] != SOURCE_MODE_SCOPE
        or source["hash_algorithm"] != "sha256"
        or source["records_digest_scope"] != SOURCE_RECORDS_SCOPE
        or source["control_paths_excluded_from_records"] != list(CONTROL_EXCLUSIONS)
    ):
        _reject("E133", "contract source-manifest policy differs")
    if _exact_int(
        source["size_bytes"],
        code="E133",
        label="contract source-manifest size",
        minimum=1,
    ) != len(manifest_raw):
        _reject("E133", "contract source-manifest size differs")
    if _lower_sha256(
        source["raw_sha256"],
        code="E133",
        label="contract source-manifest raw digest",
    ) != _sha256(manifest_raw):
        _reject("E133", "contract source-manifest raw digest differs")
    _exact_int(
        source["entry_count"],
        code="E133",
        label="contract source-manifest entry count",
        minimum=1,
    )
    _lower_sha256(
        source["records_sha256"],
        code="E133",
        label="contract source-manifest records digest",
    )

    _validate_authorization_map(
        record["authorization"], code="E134", label="contract authorization"
    )
    _validate_contract_selection(record["selection"])
    _validate_contract_command(record["command"])
    _validate_contract_environment(record["environment"])
    _validate_contract_limits(record["limits"])
    _validate_receipt_policy(record["receipt_policy"])
    ledger = _validate_junit_ledger(record["junit_ledger"])
    return record, ledger


def _expected_normalized_argv() -> list[str]:
    return [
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
        f"junit_suite_name={JUNIT_SUITE_NAME}",
        "-o",
        "junit_logging=no",
        "--basetemp={temporary_root}/pytest-basetemp",
        *(f"--deselect={node}" for node in DESELECTED_NODES),
        "--junitxml={temporary_root}/pytest.junit.xml",
        *TEST_FILES,
    ]


def _validate_contract_selection(value: object) -> None:
    selection = _exact_keys(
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
        code="E135",
        label="contract selection",
    )
    expected = {
        "test_files": list(TEST_FILES),
        "deselected_nodes": list(DESELECTED_NODES),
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
        "junit_suite_name": JUNIT_SUITE_NAME,
    }
    boolean_keys = (
        "noconftest",
        "plugin_autoload_disabled",
        "cacheprovider_disabled",
        "strict_config",
        "strict_markers",
    )
    if any(selection[key] is not True for key in boolean_keys):
        _reject("E135", "contract selection Boolean policy differs")
    if selection != expected:
        _reject("E135", "contract selection differs")


def _validate_contract_command(value: object) -> None:
    command = _exact_keys(
        value,
        {"normalized_argv", "normalized_argv_sha256", "cwd", "shell"},
        code="E136",
        label="contract command",
    )
    argv = _expected_normalized_argv()
    if command["normalized_argv"] != argv:
        _reject("E136", "contract normalized command differs")
    if _lower_sha256(
        command["normalized_argv_sha256"],
        code="E136",
        label="contract normalized command digest",
    ) != _sha256(_canonical_json_bytes(argv)):
        _reject("E136", "contract normalized command digest differs")
    if command["cwd"] != "{workspace}" or command["shell"] is not False:
        _reject("E136", "contract command process policy differs")


def _environment_template() -> dict[str, str]:
    result = dict(FIXED_ENVIRONMENT)
    result.update(
        {
            "HOME": "{temporary_root}/home",
            "PATH": (
                "{python_directory}:/usr/local/sbin:/usr/local/bin:"
                "/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": "{workspace}/src",
            "TMPDIR": "{temporary_root}/tmp",
            "XDG_CACHE_HOME": "{temporary_root}/xdg-cache",
        }
    )
    return result


def _validate_contract_environment(value: object) -> None:
    environment = _exact_keys(
        value,
        {
            "constructed_without_inheritance",
            "static_values",
            "dynamic_values",
            "expected_key_count",
            "canonical_template_sha256",
        },
        code="E137",
        label="contract environment",
    )
    template = _environment_template()
    dynamic = {
        key: template[key]
        for key in ("HOME", "PATH", "PYTHONPATH", "TMPDIR", "XDG_CACHE_HOME")
    }
    if (
        environment["constructed_without_inheritance"] is not True
        or environment["static_values"] != FIXED_ENVIRONMENT
        or environment["dynamic_values"] != dynamic
        or environment["expected_key_count"] != len(template)
        or type(environment["expected_key_count"]) is not int
    ):
        _reject("E137", "contract environment template differs")
    if _lower_sha256(
        environment["canonical_template_sha256"],
        code="E137",
        label="contract environment template digest",
    ) != _sha256(_canonical_json_bytes(template)):
        _reject("E137", "contract environment template digest differs")


def _validate_contract_limits(value: object) -> None:
    limits = _exact_keys(
        value,
        {
            "max_contract_bytes",
            "max_manifest_bytes",
            "max_junit_bytes",
            "max_stdout_bytes",
            "max_stderr_bytes",
            "max_receipt_bytes",
            "max_xml_elements",
            "max_xml_depth",
            "pytest_timeout_seconds",
            "termination_grace_seconds",
        },
        code="E138",
        label="contract limits",
    )
    expected = {
        "max_contract_bytes": MAX_CONTRACT_BYTES,
        "max_manifest_bytes": MAX_MANIFEST_BYTES,
        "max_junit_bytes": MAX_JUNIT_BYTES,
        "max_stdout_bytes": MAX_STDIO_BYTES,
        "max_stderr_bytes": MAX_STDIO_BYTES,
        "max_receipt_bytes": MAX_RECEIPT_BYTES,
        "max_xml_elements": MAX_XML_ELEMENTS,
        "max_xml_depth": MAX_XML_DEPTH,
        "pytest_timeout_seconds": PYTEST_TIMEOUT_SECONDS,
        "termination_grace_seconds": TERMINATION_GRACE_SECONDS,
    }
    if limits != expected or any(type(item) is not int for item in limits.values()):
        _reject("E138", "contract resource limits differ")


def _validate_receipt_policy(value: object) -> None:
    policy = _exact_keys(
        value,
        {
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
        },
        code="E139",
        label="contract receipt policy",
    )
    if policy["runner_receipt_path_semantics"] != RECEIPT_PATH_SEMANTICS:
        _reject("E139", "contract runner-receipt path semantics differ")
    if any(
        item is not True
        for key, item in policy.items()
        if key != "runner_receipt_path_semantics"
    ):
        _reject("E139", "contract receipt policy is not fully enabled")


def _validate_junit_ledger(value: object) -> dict:
    ledger = _exact_keys(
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
        code="E145",
        label="contract JUnit ledger",
    )
    if (
        ledger["collection_mode"] != COLLECTION_MODE
        or ledger["collection_ledger_path"] != COLLECTION_LEDGER_PATH
        or ledger["collection_receipt_path"] != COLLECTION_RECEIPT_PATH
        or ledger["digest_scope"] != TESTCASE_DIGEST_SCOPE
        or ledger["nodeid_digest_scope"] != NODEID_DIGEST_SCOPE
        or ledger["expected_root"] != "testsuites"
        or ledger["expected_suite_count"] != 1
        or ledger["expected_suite_name"] != JUNIT_SUITE_NAME
        or type(ledger["expected_suite_count"]) is not int
        or any(
            ledger[key] != 0 or type(ledger[key]) is not int
            for key in (
                "expected_failures",
                "expected_errors",
                "expected_skipped",
                "expected_disabled",
            )
        )
    ):
        _reject("E145", "contract JUnit ledger policy differs")
    _lower_sha256(
        ledger["collection_ledger_raw_sha256"],
        code="E145",
        label="collection ledger raw digest",
    )
    _exact_int(
        ledger["collection_ledger_size_bytes"],
        code="E145",
        label="collection ledger size",
        minimum=1,
    )
    _lower_sha256(
        ledger["collection_receipt_raw_sha256"],
        code="E145",
        label="collection receipt raw digest",
    )
    _exact_int(
        ledger["collection_receipt_size_bytes"],
        code="E145",
        label="collection receipt size",
        minimum=1,
    )
    _lower_sha256(ledger["nodeid_sha256"], code="E145", label="nodeid digest")
    _exact_int(
        ledger["expected_passed"],
        code="E145",
        label="expected passed count",
        minimum=1,
    )
    _lower_sha256(
        ledger["passed_testcase_tuples_sha256"],
        code="E145",
        label="testcase tuple digest",
    )
    return ledger


def _parse_collection_ledger(payload: bytes) -> tuple[dict, list[dict]]:
    if not payload.endswith(b"\n") or b"\r" in payload:
        _reject("E220", "collection ledger line framing differs")
    raw_lines = payload[:-1].split(b"\n")
    if len(raw_lines) < 2 or any(not line for line in raw_lines):
        _reject("E220", "collection ledger must contain a header and entries")
    parsed: list[dict] = []
    for line in raw_lines:
        item = _parse_json_bytes(
            line,
            label="collection ledger line",
            canonical_document=False,
        )
        if line != _canonical_json_bytes(item):
            _reject("E221", "collection ledger line is not canonical ASCII JSON")
        parsed.append(item)

    header = _exact_keys(
        parsed[0],
        {
            "schema",
            "version",
            "collection_mode",
            "entry_count",
            "tuple_digest_scope",
            "tuple_sha256",
            "nodeid_digest_scope",
            "nodeid_sha256",
            "pytest_version",
            "suite_name",
            "test_files",
            "deselected_nodes",
            "marker_expression",
        },
        code="E222",
        label="collection ledger header",
    )
    if (
        header["schema"] != LEDGER_HEADER_SCHEMA
        or header["version"] != 1
        or type(header["version"]) is not int
        or header["collection_mode"] != COLLECTION_MODE
        or header["tuple_digest_scope"] != TESTCASE_DIGEST_SCOPE
        or header["nodeid_digest_scope"] != NODEID_DIGEST_SCOPE
        or header["pytest_version"] != EXPECTED_PYTEST
        or header["suite_name"] != JUNIT_SUITE_NAME
        or header["test_files"] != list(TEST_FILES)
        or header["deselected_nodes"] != list(DESELECTED_NODES)
        or header["marker_expression"] != "not artifact_required"
    ):
        _reject("E222", "collection ledger header policy differs")

    records = parsed[1:]
    if _exact_int(
        header["entry_count"],
        code="E222",
        label="collection ledger entry count",
        minimum=1,
    ) != len(records):
        _reject("E222", "collection ledger entry count differs")
    identities: set[tuple[str, str]] = set()
    nodeids: set[str] = set()
    previous: tuple[str, str, str] | None = None
    for record in records:
        entry = _exact_keys(
            record,
            {"schema", "classname", "name", "nodeid"},
            code="E223",
            label="collection ledger entry",
        )
        if entry["schema"] != LEDGER_ENTRY_SCHEMA:
            _reject("E223", "collection ledger entry schema differs")
        classname = _testcase_identity_text(
            entry["classname"],
            code="E223",
            label="collection ledger classname",
        )
        name = _testcase_identity_text(
            entry["name"],
            code="E223",
            label="collection ledger name",
        )
        nodeid = _testcase_identity_text(
            entry["nodeid"],
            code="E223",
            label="collection ledger nodeid",
        )
        node_path, separator, tail = nodeid.partition("::")
        if (
            separator != "::"
            or not node_path
            or not tail
            or node_path not in TEST_FILES
            or any(nodeid.startswith(prefix) for prefix in DESELECTED_NODES)
        ):
            _reject("E223", "collection ledger nodeid selection differs")
        ordering = (classname, name, nodeid)
        identity = (classname, name)
        if (
            identity in identities
            or nodeid in nodeids
            or (previous is not None and ordering <= previous)
        ):
            _reject("E223", "collection ledger entries are not unique and sorted")
        identities.add(identity)
        nodeids.add(nodeid)
        previous = ordering

    tuple_rows = sorted(
        _canonical_json_bytes([item["classname"], item["name"]]) + b"\n"
        for item in records
    )
    nodeid_rows = sorted(
        _canonical_json_bytes(item["nodeid"]) + b"\n" for item in records
    )
    tuple_digest = _lower_sha256(
        header["tuple_sha256"], code="E224", label="collection tuple digest"
    )
    nodeid_digest = _lower_sha256(
        header["nodeid_sha256"], code="E224", label="collection nodeid digest"
    )
    if _sha256(b"".join(tuple_rows)) != tuple_digest:
        _reject("E224", "collection ledger tuple digest differs")
    if _sha256(b"".join(nodeid_rows)) != nodeid_digest:
        _reject("E224", "collection ledger nodeid digest differs")
    return header, records


def _collection_evidence(
    value: object,
    *,
    label: str,
    code: str,
    payload: bytes | None,
    maximum: int,
) -> dict:
    evidence = _exact_keys(
        value,
        {"path", "size_bytes", "sha256"},
        code=code,
        label=label,
    )
    _exact_text(evidence["path"], code=code, label=f"{label} path", maximum=8192)
    size = _exact_int(
        evidence["size_bytes"], code=code, label=f"{label} size", minimum=0
    )
    digest = _lower_sha256(evidence["sha256"], code=code, label=f"{label} digest")
    if size > maximum:
        _reject(code, f"{label} size exceeds the accepted limit")
    if payload is not None and (size != len(payload) or digest != _sha256(payload)):
        _reject(code, f"{label} byte evidence differs")
    return evidence


def _canonical_posix_absolute_path(
    value: object,
    *,
    code: str,
    label: str,
) -> PurePosixPath:
    text = _exact_text(value, code=code, label=label, maximum=8192)
    path = PurePosixPath(text)
    if (
        not path.is_absolute()
        or text.startswith("//")
        or "\\" in text
        or path == PurePosixPath("/")
        or path.as_posix() != text
        or any(part in {".", ".."} for part in path.parts)
    ):
        _reject(code, f"{label} is not a canonical absolute POSIX path")
    return path


def _expected_collection_argv(origin: PurePosixPath, root: PurePosixPath) -> list[str]:
    return [
        "-c",
        "/dev/null",
        f"--rootdir={origin}",
        f"--confcutdir={origin}",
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
        "markers=artifact_required: requires an external artifact",
        f"--basetemp={root / 'pytest-basetemp'}",
        "--collect-only",
        *(f"--deselect={node}" for node in DESELECTED_NODES),
        *TEST_FILES,
    ]


def _expected_collection_environment(
    origin: PurePosixPath,
    root: PurePosixPath,
    python_directory: PurePosixPath,
) -> dict[str, str]:
    result = dict(FIXED_ENVIRONMENT)
    result.update(
        {
            "HOME": str(root / "home"),
            "PATH": f"{python_directory}:{COLLECTION_SYSTEM_PATH}",
            "PYTHONPATH": str(origin / "src"),
            "TMPDIR": str(root / "tmp"),
            "XDG_CACHE_HOME": str(root / "xdg-cache"),
        }
    )
    return result


def _validate_collection_receipt(
    payload: bytes,
    *,
    workspace: Path,
    ledger_raw: bytes,
    ledger_header: dict,
    source_payloads: dict[str, bytes],
) -> None:
    receipt = _parse_json_bytes(
        payload,
        label="collection receipt",
        canonical_document=True,
    )
    value = _exact_keys(
        receipt,
        {
            "schema",
            "version",
            "path_semantics",
            "status",
            "collection_only",
            "test_call_executed",
            "started_at_utc",
            "finished_at_utc",
            "workspace",
            "selection",
            "authorization",
            "pytest_version",
            "pytest_exit_code",
            "command",
            "environment",
            "collected",
            "tuple_sha256",
            "nodeid_sha256",
            "ledger",
            "runner",
            "collector",
        },
        code="E225",
        label="collection receipt",
    )
    origin = _canonical_posix_absolute_path(
        value["workspace"],
        code="E225",
        label="collection origin workspace",
    )
    if (
        value["schema"] != COLLECTION_RECEIPT_SCHEMA
        or type(value["version"]) is not int
        or value["version"] != COLLECTION_RECEIPT_VERSION
        or value["path_semantics"] != COLLECTION_PATH_SEMANTICS
        or value["status"] != "pass"
        or value["collection_only"] is not True
        or value["test_call_executed"] is not False
        or value["pytest_version"] != EXPECTED_PYTEST
        or value["pytest_exit_code"] != 0
        or type(value["pytest_exit_code"]) is not int
        or value["collected"] != ledger_header["entry_count"]
        or type(value["collected"]) is not int
        or value["tuple_sha256"] != ledger_header["tuple_sha256"]
        or value["nodeid_sha256"] != ledger_header["nodeid_sha256"]
    ):
        _reject("E225", "collection receipt outcome differs")
    _validate_authorization_map(
        value["authorization"], code="E225", label="collection authorization"
    )
    started = _utc_seconds(
        value["started_at_utc"], code="E225", label="collection start time"
    )
    finished = _utc_seconds(
        value["finished_at_utc"], code="E225", label="collection finish time"
    )
    if finished < started:
        _reject("E225", "collection receipt timestamps are reversed")
    if value["selection"] != {
        "test_files": list(TEST_FILES),
        "deselected_nodes": list(DESELECTED_NODES),
        "marker_expression": "not artifact_required",
    }:
        _reject("E226", "collection receipt selection differs")

    command = _exact_keys(
        value["command"], {"argv", "cwd"}, code="E226", label="collection command"
    )
    environment = _exact_keys(
        value["environment"],
        set(_environment_template()),
        code="E226",
        label="collection environment",
    )
    home = _canonical_posix_absolute_path(
        environment["HOME"],
        code="E226",
        label="collection HOME",
    )
    collection_root = home.parent
    path_value = _exact_text(
        environment["PATH"],
        code="E226",
        label="collection PATH",
        maximum=8192,
    )
    python_text, separator, system_path = path_value.partition(":")
    python_directory = _canonical_posix_absolute_path(
        python_text,
        code="E226",
        label="collection Python directory",
    )
    if (
        collection_root.name == ""
        or not collection_root.name.startswith("exp016-g1-collect-")
        or collection_root.name == "exp016-g1-collect-"
        or home != collection_root / "home"
        or origin.is_relative_to(collection_root)
        or collection_root.is_relative_to(origin)
        or separator != ":"
        or system_path != COLLECTION_SYSTEM_PATH
        or command["cwd"] != str(origin)
        or type(command["argv"]) is not list
        or command["argv"] != _expected_collection_argv(origin, collection_root)
    ):
        _reject("E226", "collection receipt command differs")
    if environment != _expected_collection_environment(
        origin, collection_root, python_directory
    ):
        _reject("E226", "collection receipt environment differs")

    ledger_evidence = _collection_evidence(
        value["ledger"],
        label="collection receipt ledger",
        code="E227",
        payload=ledger_raw,
        maximum=MAX_MANIFEST_BYTES,
    )
    runner_evidence = _collection_evidence(
        value["runner"],
        label="collection receipt runner",
        code="E227",
        payload=source_payloads[RUNNER_PATH],
        maximum=MAX_SOURCE_FILE_BYTES,
    )
    collector_evidence = _collection_evidence(
        value["collector"],
        label="collection receipt collector",
        code="E227",
        payload=source_payloads[COLLECTOR_PATH],
        maximum=MAX_SOURCE_FILE_BYTES,
    )

    ledger_path = _canonical_posix_absolute_path(
        ledger_evidence["path"],
        code="E227",
        label="collection receipt ledger path",
    )
    runner_path = _canonical_posix_absolute_path(
        runner_evidence["path"],
        code="E227",
        label="collection receipt runner path",
    )
    collector_path = _canonical_posix_absolute_path(
        collector_evidence["path"],
        code="E227",
        label="collection receipt collector path",
    )

    if (
        ledger_path != collection_root.parent / "collection-ledger.jsonl"
        or runner_path != origin / RUNNER_PATH
        or collector_path != origin / COLLECTOR_PATH
    ):
        _reject("E227", "collection receipt evidence path differs")


def _validate_collection_artifacts(
    ledger: dict,
    *,
    workspace: Path,
    source_payloads: dict[str, bytes],
) -> None:
    ledger_raw = source_payloads[COLLECTION_LEDGER_PATH]
    receipt_raw = source_payloads[COLLECTION_RECEIPT_PATH]
    if (
        ledger["collection_ledger_size_bytes"] != len(ledger_raw)
        or ledger["collection_ledger_raw_sha256"] != _sha256(ledger_raw)
        or ledger["collection_receipt_size_bytes"] != len(receipt_raw)
        or ledger["collection_receipt_raw_sha256"] != _sha256(receipt_raw)
    ):
        _reject("E228", "contract collection-artifact byte binding differs")
    header, records = _parse_collection_ledger(ledger_raw)
    if (
        ledger["collection_mode"] != header["collection_mode"]
        or ledger["digest_scope"] != header["tuple_digest_scope"]
        or ledger["nodeid_digest_scope"] != header["nodeid_digest_scope"]
        or ledger["nodeid_sha256"] != header["nodeid_sha256"]
        or ledger["expected_suite_name"] != header["suite_name"]
        or ledger["expected_passed"] != len(records)
        or ledger["passed_testcase_tuples_sha256"] != header["tuple_sha256"]
    ):
        _reject("E228", "contract and collection ledger differ")
    _validate_collection_receipt(
        receipt_raw,
        workspace=workspace,
        ledger_raw=ledger_raw,
        ledger_header=header,
        source_payloads=source_payloads,
    )


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _junit_suites(root: ET.Element) -> tuple[ET.Element, ...]:
    name = _local_name(root.tag)
    if name == "testsuite":
        return (root,)
    if name != "testsuites":
        _reject("E201", "JUnit root element differs")
    if set(root.attrib) - {"name"} or root.attrib.get("name") not in {
        None,
        "pytest tests",
    }:
        _reject("E201", "JUnit testsuites attribute shape differs")
    children = tuple(root)
    if not children or any(_local_name(child.tag) != "testsuite" for child in children):
        _reject("E201", "JUnit testsuites children differ")
    return children


def _junit_counter(suite: ET.Element, name: str) -> int:
    raw = suite.attrib.get(name)
    if raw is None or not raw.isascii() or not raw.isdecimal():
        _reject("E202", "JUnit suite counter is absent or invalid")
    return int(raw)


def _testcase_digest(identities: list[tuple[str, str]]) -> str:
    rows = sorted(
        _canonical_json_bytes([classname, name]) + b"\n"
        for classname, name in identities
    )
    return _sha256(b"".join(rows))


def _verify_junit(payload: bytes, ledger: dict) -> tuple[int, str]:
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        _reject("E200", "JUnit is not strict UTF-8")
    if text.startswith("\ufeff"):
        _reject("E200", "JUnit has a forbidden UTF-8 BOM")
    if text.startswith("<?xml"):
        end = text.find("?>")
        declaration = text[: end + 2] if end >= 0 else text
        if declaration != '<?xml version="1.0" encoding="utf-8"?>':
            _reject("E200", "JUnit XML declaration differs")
    upper = text.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        _reject("E200", "JUnit DTD or entity declaration is forbidden")
    try:
        parser = ET.iterparse(
            io.BytesIO(payload),
            events=("start", "end", "start-ns"),
        )
        depth = 0
        count = 0
        for event, _item in parser:
            if event == "start-ns":
                _reject("E200", "JUnit XML namespace is forbidden")
            if event == "start":
                depth += 1
                count += 1
                if depth > MAX_XML_DEPTH:
                    _reject("E200", "JUnit XML nesting exceeds the limit")
                if count > MAX_XML_ELEMENTS:
                    _reject("E200", "JUnit XML element count exceeds the limit")
            else:
                depth -= 1
        root = parser.root
    except ReceiptError:
        raise
    except ET.ParseError:
        _reject("E200", "JUnit XML is invalid")
    if _local_name(root.tag) != ledger["expected_root"]:
        _reject("E201", "JUnit root element differs from the frozen ledger")
    if any(
        "}" in element.tag or any("}" in key for key in element.attrib)
        for element in root.iter()
    ):
        _reject("E200", "JUnit XML namespace is forbidden")
    forbidden = {"failure", "error", "skipped"}
    if any(_local_name(element.tag) in forbidden for element in root.iter()):
        _reject("E203", "JUnit contains a non-pass outcome")

    suites = _junit_suites(root)
    if len(suites) != ledger["expected_suite_count"]:
        _reject("E201", "JUnit suite count differs")
    identities: list[tuple[str, str]] = []
    direct_cases = 0
    for suite in suites:
        if suite.attrib.get("name") != ledger["expected_suite_name"]:
            _reject("E201", "JUnit suite name differs")
        allowed_attributes = {
            "disabled",
            "errors",
            "failures",
            "hostname",
            "name",
            "skipped",
            "tests",
            "time",
            "timestamp",
        }
        if set(suite.attrib) - allowed_attributes:
            _reject("E201", "JUnit suite attribute shape differs")
        if any(_local_name(child.tag) != "testcase" for child in suite):
            _reject("E201", "JUnit suite child shape differs")
        cases = tuple(suite)
        direct_cases += len(cases)
        counters = {
            key: _junit_counter(suite, key)
            for key in ("tests", "failures", "errors", "skipped")
        }
        if counters["tests"] != len(cases):
            _reject("E202", "JUnit suite test counter differs")
        if (
            counters["failures"] != ledger["expected_failures"]
            or counters["errors"] != ledger["expected_errors"]
            or counters["skipped"] != ledger["expected_skipped"]
        ):
            _reject("E203", "JUnit suite outcome counter differs")
        if suite.attrib.get("disabled") is not None:
            _reject("E203", "JUnit suite declares disabled tests")
        for case in cases:
            if set(case.attrib) - {"classname", "name", "time"} or tuple(case):
                _reject("E204", "JUnit testcase shape differs")
            if "status" in case.attrib or "result" in case.attrib:
                _reject("E204", "JUnit testcase has ambiguous status")
            classname = _testcase_identity_text(
                case.attrib.get("classname"),
                code="E204",
                label="JUnit testcase classname",
            )
            name = _testcase_identity_text(
                case.attrib.get("name"),
                code="E204",
                label="JUnit testcase name",
            )
            identities.append((classname, name))
    all_cases = sum(
        1 for element in root.iter() if _local_name(element.tag) == "testcase"
    )
    if direct_cases != all_cases:
        _reject("E204", "JUnit contains a nested testcase")
    if len(identities) != len(set(identities)):
        _reject("E204", "JUnit testcase identities are not unique")
    digest = _testcase_digest(identities)
    if (
        len(identities) != ledger["expected_passed"]
        or digest != ledger["passed_testcase_tuples_sha256"]
    ):
        _reject("E205", "JUnit testcase ledger differs")
    return len(identities), digest


def _expected_origin_argv(
    workspace: PurePosixPath,
    temporary_root: PurePosixPath,
    python_executable: PurePosixPath,
) -> list[str]:
    replacements = {
        "{python_executable}": str(python_executable),
        "--rootdir={workspace}": f"--rootdir={workspace}",
        "--confcutdir={workspace}": f"--confcutdir={workspace}",
        "--basetemp={temporary_root}/pytest-basetemp": (
            f"--basetemp={temporary_root / 'pytest-basetemp'}"
        ),
        "--junitxml={temporary_root}/pytest.junit.xml": (
            f"--junitxml={temporary_root / 'pytest.junit.xml'}"
        ),
    }
    return [replacements.get(item, item) for item in _expected_normalized_argv()]


def _expected_origin_environment(
    workspace: PurePosixPath,
    temporary_root: PurePosixPath,
    python_directory: PurePosixPath,
) -> dict[str, str]:
    result = dict(FIXED_ENVIRONMENT)
    result.update(
        {
            "HOME": str(temporary_root / "home"),
            "PATH": (
                f"{python_directory}:/usr/local/sbin:/usr/local/bin:"
                "/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": str(workspace / "src"),
            "TMPDIR": str(temporary_root / "tmp"),
            "XDG_CACHE_HOME": str(temporary_root / "xdg-cache"),
        }
    )
    return result


def _validate_receipt(
    receipt: dict,
    *,
    receipt_path: Path,
    junit_path: Path,
    stdout_path: Path,
    stderr_path: Path,
    workspace: Path,
    contract_path: Path,
    contract_raw: bytes,
    contract: dict,
    record: dict,
    manifest_raw: bytes,
    manifest_header: dict,
    junit_raw: bytes,
    stdout_raw: bytes,
    stderr_raw: bytes,
    source_payloads: dict[str, bytes],
    passed: int,
    testcase_digest: str,
) -> None:
    value = _exact_keys(
        receipt,
        {
            "schema",
            "version",
            "path_semantics",
            "status",
            "outcome",
            "started_at_utc",
            "finished_at_utc",
            "source_only",
            "authorization",
            "workspace",
            "contract",
            "runner",
            "receipt_path",
            "junit",
            "selection",
            "command",
            "environment",
            "process",
            "verifier",
            "temporary_root",
            "source_inventory",
            "errors",
        },
        code="E160",
        label="successful receipt",
    )
    if (
        value["schema"] != RECEIPT_SCHEMA
        or value["version"] != 2
        or type(value["version"]) is not int
        or value["path_semantics"] != RECEIPT_PATH_SEMANTICS
        or value["status"] != "pass"
        or value["outcome"] != "source-gate-passed"
        or value["source_only"] is not True
        or value["errors"] != []
    ):
        _reject("E160", "successful receipt identity differs")
    started = _utc_seconds(
        value["started_at_utc"], code="E161", label="receipt start time"
    )
    finished = _utc_seconds(
        value["finished_at_utc"], code="E161", label="receipt finish time"
    )
    if finished < started:
        _reject("E161", "receipt timestamps are reversed")
    receipt_authorization = _validate_authorization_map(
        value["authorization"], code="E162", label="receipt authorization"
    )
    contract_authorization = _validate_authorization_map(
        record["authorization"], code="E162", label="contract authorization"
    )
    if receipt_authorization != contract_authorization:
        _reject("E162", "receipt and contract authorization differ")
    origin_workspace = _canonical_posix_absolute_path(
        value["workspace"],
        code="E163",
        label="receipt origin workspace",
    )
    origin_receipt_path = _canonical_posix_absolute_path(
        value["receipt_path"],
        code="E163",
        label="receipt origin path",
    )
    origin_evidence = origin_receipt_path.parent
    if (
        origin_receipt_path.name != RECEIPT_NAME
        or origin_workspace == origin_evidence
        or origin_workspace.is_relative_to(origin_evidence)
        or origin_evidence.is_relative_to(origin_workspace)
        or receipt_path.name != RECEIPT_NAME
        or junit_path.name != JUNIT_NAME
        or stdout_path.name != STDOUT_NAME
        or stderr_path.name != STDERR_NAME
        or type(value["command"]) is not dict
        or value["command"].get("cwd") != str(origin_workspace)
    ):
        _reject("E163", "receipt origin or replay role paths differ")

    inventory = _exact_keys(
        value["source_inventory"],
        {"pre", "post", "pre_post_equal"},
        code="E167",
        label="receipt source inventory",
    )
    if inventory["pre_post_equal"] is not True or inventory["pre"] != inventory["post"]:
        _reject("E167", "receipt pre/post source inventories differ")
    expected_inventory = {
        "manifest_path": str(origin_workspace / SOURCE_MANIFEST_PATH),
        "manifest_size_bytes": len(manifest_raw),
        "manifest_sha256": _sha256(manifest_raw),
        "entry_count": manifest_header["entry_count"],
        "records_sha256": manifest_header["records_sha256"],
        "workspace_inventory_equal": True,
    }
    for phase in ("pre", "post"):
        snapshot = _exact_keys(
            inventory[phase],
            {
                "manifest_path",
                "manifest_size_bytes",
                "manifest_sha256",
                "entry_count",
                "records_sha256",
                "workspace_inventory_equal",
            },
            code="E167",
            label=f"receipt {phase} source inventory",
        )
        if snapshot != expected_inventory:
            _reject("E167", f"receipt {phase} source inventory differs")

    contract_receipt = _exact_keys(
        value["contract"],
        {
            "path",
            "file",
            "schema",
            "version",
            "record_schema",
            "record_version",
        },
        code="E164",
        label="receipt contract",
    )
    origin_contract_path = origin_workspace / CONTRACT_PATH
    if (
        contract_receipt["path"] != str(origin_contract_path)
        or contract_receipt["schema"] != CONTRACT_SCHEMA
        or contract_receipt["version"] != CONTRACT_VERSION
        or type(contract_receipt["version"]) is not int
        or contract_receipt["record_schema"] != RECORD_SCHEMA
        or contract_receipt["record_version"] != RECORD_VERSION
        or type(contract_receipt["record_version"]) is not int
    ):
        _reject("E164", "receipt contract identity differs")
    _file_evidence(
        contract_receipt["file"],
        path=origin_contract_path,
        code="E164",
        label="receipt contract file",
        payload=contract_raw,
        max_size=MAX_CONTRACT_BYTES,
    )
    origin_runner_path = origin_workspace / RUNNER_PATH
    _file_evidence(
        value["runner"],
        path=origin_runner_path,
        code="E165",
        label="receipt runner",
        payload=source_payloads[RUNNER_PATH],
        max_size=MAX_SOURCE_FILE_BYTES,
    )
    _file_evidence(
        value["junit"],
        path=origin_evidence / JUNIT_NAME,
        code="E166",
        label="receipt JUnit",
        payload=junit_raw,
        max_size=MAX_JUNIT_BYTES,
    )

    selection = _exact_keys(
        value["selection"],
        {
            "test_files",
            "deselected_nodes",
            "marker_expression",
            "expected_failures",
            "expected_errors",
            "expected_skips",
        },
        code="E170",
        label="receipt selection",
    )
    expected_selection = {
        "test_files": list(TEST_FILES),
        "deselected_nodes": list(DESELECTED_NODES),
        "marker_expression": "not artifact_required",
        "expected_failures": 0,
        "expected_errors": 0,
        "expected_skips": 0,
    }
    if selection != expected_selection:
        _reject("E170", "receipt selection differs")

    if any(
        type(selection[key]) is not int
        for key in ("expected_failures", "expected_errors", "expected_skips")
    ):
        _reject("E170", "receipt selection counter type differs")
    temporary = _exact_keys(
        value["temporary_root"],
        {"created", "path", "cleanup_succeeded"},
        code="E171",
        label="receipt temporary root",
    )
    if temporary["created"] is not True or temporary["cleanup_succeeded"] is not True:
        _reject("E171", "receipt temporary-root lifecycle differs")
    temporary_root = _canonical_posix_absolute_path(
        temporary["path"],
        code="E171",
        label="receipt temporary-root path",
    )
    replay_temporary_root = receipt_path.parent / temporary_root.name
    if (
        temporary_root.parent != origin_evidence
        or not temporary_root.name.startswith("exp016-g1-source-")
        or temporary_root.name == "exp016-g1-source-"
        or replay_temporary_root.exists()
        or replay_temporary_root.is_symlink()
    ):
        _reject("E171", "receipt temporary-root path or cleanup differs")

    command = _exact_keys(
        value["command"],
        {"argv", "cwd", "shell", "timeout_seconds"},
        code="E180",
        label="receipt command",
    )
    argv = command["argv"]
    if (
        type(argv) is not list
        or not argv
        or any(type(argument) is not str for argument in argv)
    ):
        _reject("E180", "receipt command argv differs")
    python_executable = _canonical_posix_absolute_path(
        argv[0],
        code="E180",
        label="receipt Python executable",
    )
    if (
        argv
        != _expected_origin_argv(
            origin_workspace,
            temporary_root,
            python_executable,
        )
        or command["cwd"] != str(origin_workspace)
        or command["shell"] is not False
        or command["timeout_seconds"] != PYTEST_TIMEOUT_SECONDS
        or type(command["timeout_seconds"]) is not int
    ):
        _reject("E180", "receipt command differs")

    environment = _exact_keys(
        value["environment"],
        {"values", "canonical_sha256", "constructed_without_inheritance"},
        code="E181",
        label="receipt environment",
    )
    expected_environment = _expected_origin_environment(
        origin_workspace,
        temporary_root,
        python_executable.parent,
    )
    if (
        environment["values"] != expected_environment
        or environment["constructed_without_inheritance"] is not True
    ):
        _reject("E181", "receipt environment differs")
    if _lower_sha256(
        environment["canonical_sha256"],
        code="E181",
        label="receipt environment digest",
    ) != _sha256(_canonical_json_bytes(expected_environment)):
        _reject("E181", "receipt environment digest differs")

    process = _exact_keys(
        value["process"],
        {
            "launched",
            "pid",
            "returncode",
            "timed_out",
            "signal",
            "timeout_seconds",
            "started_at_utc",
            "finished_at_utc",
            "stdout",
            "stderr",
            "cleanup_error",
        },
        code="E190",
        label="receipt process",
    )
    if (
        process["launched"] is not True
        or type(process["pid"]) is not int
        or process["pid"] <= 0
        or process["returncode"] != 0
        or type(process["returncode"]) is not int
        or process["timed_out"] is not False
        or process["signal"] is not None
        or process["timeout_seconds"] != PYTEST_TIMEOUT_SECONDS
        or type(process["timeout_seconds"]) is not int
        or process["cleanup_error"] is not None
    ):
        _reject("E190", "receipt process outcome differs")
    process_started = _utc_seconds(
        process["started_at_utc"], code="E191", label="process start time"
    )
    process_finished = _utc_seconds(
        process["finished_at_utc"], code="E191", label="process finish time"
    )
    if (
        process_finished < process_started
        or process_started < started
        or process_finished > finished
    ):
        _reject("E191", "process timestamps escape the receipt interval")
    _file_evidence(
        process["stdout"],
        path=origin_evidence / STDOUT_NAME,
        code="E192",
        label="receipt process stdout",
        payload=stdout_raw,
        max_size=MAX_STDIO_BYTES,
    )
    _file_evidence(
        process["stderr"],
        path=origin_evidence / STDERR_NAME,
        code="E192",
        label="receipt process stderr",
        payload=stderr_raw,
        max_size=MAX_STDIO_BYTES,
    )

    expected_inner = {
        "schema": INNER_RESULT_SCHEMA,
        "passed": passed,
        "passed_testcase_tuples_sha256": testcase_digest,
        "digest_scope": TESTCASE_DIGEST_SCOPE,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
        "pytest_exit_code": 0,
        "junit_size_bytes": len(junit_raw),
        "junit_sha256": _sha256(junit_raw),
        "contract_record_sha256": contract["record_sha256"],
        "verifier_path": JUNIT_VERIFIER_PATH,
        "verifier_sha256": _sha256(source_payloads[JUNIT_VERIFIER_PATH]),
    }
    verifier = _exact_keys(
        value["verifier"],
        {"invoked", "passed", "result"},
        code="E210",
        label="receipt inner verifier",
    )
    if (
        verifier["invoked"] is not True
        or verifier["passed"] is not True
        or verifier["result"] != expected_inner
    ):
        _reject("E210", "receipt inner-verifier result differs")


def verify_source_receipt(
    *,
    workspace: str | Path,
    evidence_dir: str | Path,
) -> dict[str, object]:
    """Verify one exact successful G1 source-gate receipt and its source tree."""

    workspace_path = _real_directory(Path(workspace), label="workspace")
    evidence_path = _real_directory(Path(evidence_dir), label="evidence directory")
    if _is_relative_to(evidence_path, workspace_path) or _is_relative_to(
        workspace_path, evidence_path
    ):
        _reject("E102", "workspace and evidence directory must be disjoint")

    contract_path = workspace_path / CONTRACT_PATH
    manifest_path = workspace_path / SOURCE_MANIFEST_PATH
    runner_path = workspace_path / RUNNER_PATH
    inner_path = workspace_path / JUNIT_VERIFIER_PATH
    outer_path = workspace_path / OUTER_VERIFIER_PATH
    receipt_path = evidence_path / RECEIPT_NAME
    junit_path = evidence_path / JUNIT_NAME
    stdout_path = evidence_path / STDOUT_NAME
    stderr_path = evidence_path / STDERR_NAME

    contract_raw, _ = _read_regular_bytes(
        contract_path,
        label="v6 contract",
        max_bytes=MAX_CONTRACT_BYTES,
    )
    manifest_raw, _ = _read_regular_bytes(
        manifest_path,
        label="source manifest",
        max_bytes=MAX_MANIFEST_BYTES,
    )
    receipt_raw, _ = _read_regular_bytes(
        receipt_path,
        label="source-gate receipt",
        max_bytes=MAX_RECEIPT_BYTES,
    )
    junit_raw, _ = _read_regular_bytes(
        junit_path,
        label="retained JUnit",
        max_bytes=MAX_JUNIT_BYTES,
    )
    stdout_raw, _ = _read_regular_bytes(
        stdout_path,
        label="retained pytest stdout",
        max_bytes=MAX_STDIO_BYTES,
        allow_empty=True,
    )
    stderr_raw, _ = _read_regular_bytes(
        stderr_path,
        label="retained pytest stderr",
        max_bytes=MAX_STDIO_BYTES,
        allow_empty=True,
    )

    contract = _parse_json_bytes(
        contract_raw,
        label="v6 contract",
        canonical_document=True,
        trailing_lf=False,
    )
    record, ledger = _validate_contract(contract, manifest_raw)
    manifest_header, manifest_records = _parse_source_manifest(manifest_raw)
    source_binding = record["source_manifest"]
    assert isinstance(source_binding, dict)
    if (
        source_binding["entry_count"] != manifest_header["entry_count"]
        or source_binding["records_sha256"] != manifest_header["records_sha256"]
        or source_binding["mode_scope"] != manifest_header["mode_scope"]
    ):
        _reject("E146", "contract and source-manifest header differ")

    inventory_records, source_payloads = _inventory_workspace(workspace_path)
    if inventory_records != manifest_records:
        _reject("E153", "workspace source inventory differs from the manifest")
    inventory_raw = b"".join(
        _canonical_json_bytes(item) + b"\n" for item in inventory_records
    )
    inventory_digest = _sha256(inventory_raw)
    if inventory_digest != manifest_header["records_sha256"]:
        _reject("E153", "workspace source-inventory digest differs")
    for required in (
        *TEST_FILES,
        RUNNER_PATH,
        COLLECTOR_PATH,
        COLLECTION_LEDGER_PATH,
        COLLECTION_RECEIPT_PATH,
        JUNIT_VERIFIER_PATH,
        OUTER_VERIFIER_PATH,
    ):
        if required not in source_payloads:
            _reject("E154", "workspace is missing a required G1 source file")

    _validate_contract_source_bindings(record, source_payloads)
    executing_outer, _ = _read_regular_bytes(
        Path(__file__).resolve(),
        label="executing outer verifier",
        max_bytes=MAX_SOURCE_FILE_BYTES,
    )
    if executing_outer != source_payloads[OUTER_VERIFIER_PATH]:
        _reject("E155", "executing outer verifier differs from workspace source")
    for path, label in (
        (runner_path, "runner"),
        (inner_path, "JUnit verifier"),
        (outer_path, "outer verifier"),
    ):
        if not path.is_absolute():
            _reject("E155", f"{label} path is not absolute")

    _validate_collection_artifacts(
        ledger,
        workspace=workspace_path,
        source_payloads=source_payloads,
    )
    passed, testcase_digest = _verify_junit(junit_raw, ledger)
    receipt = _parse_json_bytes(
        receipt_raw,
        label="source-gate receipt",
        canonical_document=True,
    )
    _validate_receipt(
        receipt,
        receipt_path=receipt_path,
        junit_path=junit_path,
        stdout_path=stdout_path,
        stderr_path=stderr_path,
        workspace=workspace_path,
        contract_path=contract_path,
        contract_raw=contract_raw,
        contract=contract,
        record=record,
        junit_raw=junit_raw,
        source_payloads=source_payloads,
        manifest_raw=manifest_raw,
        manifest_header=manifest_header,
        stdout_raw=stdout_raw,
        stderr_raw=stderr_raw,
        passed=passed,
        testcase_digest=testcase_digest,
    )
    return {
        "schema": OUTER_RESULT_SCHEMA,
        "version": 1,
        "status": "verified",
        "receipt_sha256": _sha256(receipt_raw),
        "junit_sha256": _sha256(junit_raw),
        "contract_file_sha256": _sha256(contract_raw),
        "junit_verifier_sha256": _sha256(source_payloads[JUNIT_VERIFIER_PATH]),
        "outer_verifier_sha256": _sha256(source_payloads[OUTER_VERIFIER_PATH]),
        "runner_sha256": _sha256(source_payloads[RUNNER_PATH]),
        "source_inventory_sha256": inventory_digest,
        "passed": passed,
        "testcase_tuples_sha256": testcase_digest,
        "authorization": dict(AUTHORIZATION),
    }


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise ReceiptError("E001", "invalid command-line arguments")


def main(argv: list[str] | None = None) -> int:
    parser = _ArgumentParser(add_help=True)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--evidence-dir", required=True, type=Path)
    try:
        args = parser.parse_args(argv)
        result = verify_source_receipt(
            workspace=args.workspace,
            evidence_dir=args.evidence_dir,
        )
    except ReceiptError as error:
        message = " ".join(str(error).split())[:192]
        print(
            f"G1 outer receipt rejected [{error.code}]: {message}",
            file=sys.stderr,
        )
        return 2
    except (OSError, ValueError):
        print(
            "G1 outer receipt rejected [E999]: internal verification failure",
            file=sys.stderr,
        )
        return 3
    print(_canonical_json_bytes(result).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
