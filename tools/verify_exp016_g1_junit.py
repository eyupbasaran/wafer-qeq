"""Verify the exact, zero-skip Experiment016 G1 Linux JUnit ledger.

This verifier is deliberately source-only. It reads the frozen v5 contract,
the source-resident outcome-free collection ledger and receipt, and one JUnit
file. It never imports test modules or invokes pytest, an SDK, a compiler, a
simulator, or an experiment.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from datetime import datetime
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
from types import ModuleType
from typing import NoReturn
import xml.etree.ElementTree as ET


COLLECTION_LEDGER_PATH = "provenance/g1/exp016-g1-linux-testcase-ledger-v3.jsonl"
COLLECTION_RECEIPT_PATH = (
    "provenance/g1/exp016-g1-linux-testcase-collection-receipt-v3.json"
)
LEDGER_HEADER_SCHEMA = "waferqeq.exp016.g1-testcase-ledger-header.v1"
LEDGER_ENTRY_SCHEMA = "waferqeq.exp016.g1-testcase-ledger-entry.v1"
COLLECTION_RECEIPT_SCHEMA = "waferqeq.exp016.g1-testcase-collection-receipt.v2"
COLLECTION_PATH_SEMANTICS = (
    "absolute-collection-origin-provenance-with-role-relative-replay-v1"
)
COLLECTION_MODE = "pytest-collect-only-no-test-call-v1"
EXPECTED_PYTEST = "9.1.1"
MAX_LEDGER_BYTES = 4 * 1024 * 1024
MAX_COLLECTION_RECEIPT_BYTES = 8 * 1024 * 1024
MAX_SOURCE_FILE_BYTES = 4 * 1024 * 1024
MAX_STDIO_BYTES = 16 * 1024 * 1024
MAX_TESTCASE_TEXT_CHARS = 32_768
SHA256 = re.compile(r"[0-9a-f]{64}")
UTC_SECONDS = re.compile(
    r"[0-9]{4}-(?:0[1-9]|1[0-2])-"
    r"(?:0[1-9]|[12][0-9]|3[01])T"
    r"(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z"
)


class GateError(ValueError):
    """The result or its frozen contract/evidence is not exact."""


def _load_contract_helper() -> ModuleType:
    path = Path(__file__).resolve().with_name("exp016_g1_contract.py")
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_g1_contract_for_junit",
        path,
    )
    if spec is None or spec.loader is None:
        raise GateError("strict v5 contract helper cannot be imported")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise GateError("strict v5 contract helper cannot be imported") from error
    return module


_CONTRACT_HELPER = _load_contract_helper()
SCHEMA = _CONTRACT_HELPER.SCHEMA
MAX_CONTRACT_BYTES = _CONTRACT_HELPER.MAX_CONTRACT_BYTES
MAX_JUNIT_BYTES = _CONTRACT_HELPER.MAX_JUNIT_BYTES
MAX_XML_ELEMENTS = _CONTRACT_HELPER.MAX_XML_ELEMENTS
MAX_XML_DEPTH = _CONTRACT_HELPER.MAX_XML_DEPTH
DIGEST_SCOPE = _CONTRACT_HELPER.TESTCASE_DIGEST_SCOPE
NODEID_DIGEST_SCOPE = _CONTRACT_HELPER.NODEID_DIGEST_SCOPE

# A plain v5 envelope cannot carry process-local path metadata without changing
# its self-hash. Keep the exact object returned by load_contract alive and bind
# only that identity to its derived workspace.
_CONTRACT_CONTEXTS: dict[int, tuple[dict[str, object], Path]] = {}


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise GateError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def _reject_nonfinite(token: str) -> NoReturn:
    raise GateError(f"non-finite JSON number is forbidden: {token}")


def _canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode("ascii")
    except (TypeError, ValueError) as error:
        raise GateError("value cannot be represented as canonical JSON") from error


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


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
) -> bytes:
    try:
        before = path.lstat()
    except OSError as error:
        raise GateError(f"{label} file cannot be stated") from error
    if not stat.S_ISREG(before.st_mode):
        raise GateError(f"{label} must be a regular file, not a link or special file")
    if before.st_size <= 0 or before.st_size > max_bytes:
        raise GateError(f"{label} byte size is outside the accepted envelope")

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
            raise GateError(f"{label} opened object is not a regular file")
        if _file_snapshot(before) != _file_snapshot(opened):
            raise GateError(f"{label} identity changed before opening")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(1024 * 1024, max_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > max_bytes:
                raise GateError(f"{label} byte size is outside the accepted envelope")
        after_read = os.fstat(descriptor)
    except GateError:
        raise
    except OSError as error:
        raise GateError(f"{label} file cannot be opened or read") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)

    try:
        after_path = path.lstat()
    except OSError as error:
        raise GateError(f"{label} path disappeared after reading") from error
    snapshot = _file_snapshot(opened)
    if snapshot != _file_snapshot(after_read) or snapshot != _file_snapshot(after_path):
        raise GateError(f"{label} identity or content metadata changed while reading")
    payload = b"".join(chunks)
    if len(payload) != opened.st_size:
        raise GateError(f"{label} size changed while reading")
    return payload


def _exact_keys(value: object, expected: set[str], *, label: str) -> dict[str, object]:
    if type(value) is not dict or set(value) != expected:
        raise GateError(f"{label} key set differs")
    return value


def _safe_text(value: object, *, label: str, maximum: int = 8192) -> str:
    if (
        type(value) is not str
        or not value
        or len(value) > maximum
        or any(
            ord(character) < 32
            or ord(character) == 127
            or 0xD800 <= ord(character) <= 0xDFFF
            for character in value
        )
    ):
        raise GateError(f"{label} is absent or unsafe")
    return value


def _absolute_posix_path(value: object, *, label: str) -> PurePosixPath:
    text = _safe_text(value, label=label)
    path = PurePosixPath(text)
    if (
        not text.startswith("/")
        or text.startswith("//")
        or "\\" in text
        or path == PurePosixPath("/")
        or path.as_posix() != text
        or any(part in {".", ".."} for part in path.parts)
    ):
        raise GateError(f"{label} must be a canonical absolute POSIX path")
    return path


def _paths_overlap(left: PurePosixPath, right: PurePosixPath) -> bool:
    return left == right or left in right.parents or right in left.parents


def _exact_integer(
    value: object,
    *,
    label: str,
    minimum: int = 0,
    maximum: int = 2**63 - 1,
) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise GateError(f"{label} is not a bounded integer")
    return value


def _lower_sha256(value: object, *, label: str) -> str:
    if type(value) is not str or SHA256.fullmatch(value) is None:
        raise GateError(f"{label} must be lowercase SHA-256")
    return value


def _parse_canonical_document(payload: bytes, *, label: str) -> dict[str, object]:
    if not payload.endswith(b"\n") or b"\r" in payload:
        raise GateError(f"{label} must be canonical JSON followed by one LF")
    body = payload[:-1]
    if not body or b"\n" in body:
        raise GateError(f"{label} line framing differs")
    try:
        text = body.decode("ascii")
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_nonfinite,
        )
    except (UnicodeError, json.JSONDecodeError) as error:
        raise GateError(f"{label} is not strict canonical ASCII JSON") from error
    if type(value) is not dict or _canonical_json_bytes(value) != body:
        raise GateError(f"{label} is not strict canonical ASCII JSON")
    return value


def testcase_tuple_digest(identities: list[tuple[str, str]]) -> str:
    records = sorted(
        _canonical_json_bytes([classname, name]) + b"\n"
        for classname, name in identities
    )
    return _sha256(b"".join(records))


def _nodeid_digest(nodeids: list[str]) -> str:
    records = sorted(_canonical_json_bytes(nodeid) + b"\n" for nodeid in nodeids)
    return _sha256(b"".join(records))


def _parse_collection_ledger(
    payload: bytes,
    *,
    record: Mapping[str, object],
) -> tuple[dict[str, object], list[dict[str, object]]]:
    if not payload.endswith(b"\n") or b"\r" in payload:
        raise GateError("collection ledger line framing differs")
    lines = payload[:-1].split(b"\n")
    if len(lines) < 2 or any(not line for line in lines):
        raise GateError("collection ledger must contain a header and entries")

    decoded: list[dict[str, object]] = []
    for line in lines:
        try:
            value = json.loads(
                line.decode("ascii"),
                object_pairs_hook=_strict_object,
                parse_constant=_reject_nonfinite,
            )
        except (UnicodeError, json.JSONDecodeError) as error:
            raise GateError("collection ledger line is invalid JSON") from error
        if type(value) is not dict or _canonical_json_bytes(value) != line:
            raise GateError("collection ledger line is not canonical ASCII JSON")
        decoded.append(value)

    selection = record["selection"]
    if not isinstance(selection, Mapping):
        raise GateError("contract selection is absent")
    ledger_binding = record["junit_ledger"]
    if not isinstance(ledger_binding, Mapping):
        raise GateError("contract JUnit ledger is absent")
    header = _exact_keys(
        decoded[0],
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
        label="collection ledger header",
    )
    expected_header = {
        "schema": LEDGER_HEADER_SCHEMA,
        "version": 1,
        "collection_mode": COLLECTION_MODE,
        "tuple_digest_scope": DIGEST_SCOPE,
        "nodeid_digest_scope": NODEID_DIGEST_SCOPE,
        "pytest_version": EXPECTED_PYTEST,
        "suite_name": selection["junit_suite_name"],
        "test_files": selection["test_files"],
        "deselected_nodes": selection["deselected_nodes"],
        "marker_expression": selection["marker_expression"],
    }
    if any(header.get(key) != value for key, value in expected_header.items()):
        raise GateError("collection ledger header policy differs")

    records = decoded[1:]
    entry_count = _exact_integer(
        header["entry_count"],
        label="collection ledger entry count",
        minimum=1,
        maximum=MAX_XML_ELEMENTS,
    )
    if entry_count != len(records):
        raise GateError("collection ledger entry count differs")

    test_files = selection["test_files"]
    deselected_nodes = selection["deselected_nodes"]
    if not isinstance(test_files, list) or not isinstance(deselected_nodes, list):
        raise GateError("contract selection shape differs")
    identities: set[tuple[str, str]] = set()
    nodeids: set[str] = set()
    previous: tuple[str, str, str] | None = None
    for raw_record in records:
        entry = _exact_keys(
            raw_record,
            {"schema", "classname", "name", "nodeid"},
            label="collection ledger entry",
        )
        if entry["schema"] != LEDGER_ENTRY_SCHEMA:
            raise GateError("collection ledger entry schema differs")
        classname = _safe_text(
            entry["classname"],
            label="ledger classname",
            maximum=MAX_TESTCASE_TEXT_CHARS,
        )
        name = _safe_text(
            entry["name"],
            label="ledger name",
            maximum=MAX_TESTCASE_TEXT_CHARS,
        )
        nodeid = _safe_text(
            entry["nodeid"],
            label="ledger nodeid",
            maximum=MAX_TESTCASE_TEXT_CHARS,
        )
        node_path, separator, node_name = nodeid.partition("::")
        if (
            separator != "::"
            or not node_name
            or node_path not in test_files
            or any(nodeid.startswith(prefix) for prefix in deselected_nodes)
        ):
            raise GateError("collection ledger nodeid escapes the frozen selection")
        ordering = (classname, name, nodeid)
        identity = (classname, name)
        if (
            identity in identities
            or nodeid in nodeids
            or (previous is not None and ordering <= previous)
        ):
            raise GateError("collection ledger entries are not unique and sorted")
        identities.add(identity)
        nodeids.add(nodeid)
        previous = ordering

    tuple_digest = testcase_tuple_digest(list(identities))
    node_digest = _nodeid_digest(list(nodeids))
    if (
        _lower_sha256(header["tuple_sha256"], label="ledger tuple digest")
        != tuple_digest
        or _lower_sha256(header["nodeid_sha256"], label="ledger nodeid digest")
        != node_digest
    ):
        raise GateError("collection ledger recomputed digest differs")
    if (
        ledger_binding["collection_mode"] != header["collection_mode"]
        or ledger_binding["digest_scope"] != header["tuple_digest_scope"]
        or ledger_binding["nodeid_digest_scope"] != header["nodeid_digest_scope"]
        or ledger_binding["nodeid_sha256"] != node_digest
        or ledger_binding["expected_suite_name"] != header["suite_name"]
        or ledger_binding["expected_passed"] != len(records)
        or ledger_binding["passed_testcase_tuples_sha256"] != tuple_digest
    ):
        raise GateError("contract and collection ledger differ")
    return header, records


def _evidence(
    value: object,
    *,
    label: str,
    payload: bytes | None,
    maximum: int,
) -> dict[str, object]:
    result = _exact_keys(
        value,
        {"path", "size_bytes", "sha256"},
        label=label,
    )
    _safe_text(result["path"], label=f"{label} path")
    size = _exact_integer(
        result["size_bytes"],
        label=f"{label} size",
        maximum=maximum,
    )
    digest = _lower_sha256(result["sha256"], label=f"{label} digest")
    if payload is not None and (size != len(payload) or digest != _sha256(payload)):
        raise GateError(f"{label} byte evidence differs")
    return result


def _timestamp(value: object, *, label: str) -> datetime:
    text = _safe_text(value, label=label, maximum=20)
    if UTC_SECONDS.fullmatch(text) is None:
        raise GateError(f"{label} timestamp dialect differs")
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise GateError(f"{label} timestamp is not real") from error


def _validate_collection_receipt(
    payload: bytes,
    *,
    workspace: Path,
    record: Mapping[str, object],
    ledger_raw: bytes,
    ledger_header: Mapping[str, object],
) -> None:
    receipt = _exact_keys(
        _parse_canonical_document(payload, label="collection receipt"),
        {
            "schema",
            "version",
            "status",
            "collection_only",
            "test_call_executed",
            "started_at_utc",
            "finished_at_utc",
            "workspace",
            "path_semantics",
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
        label="collection receipt",
    )
    ledger_binding = record["junit_ledger"]
    selection = record["selection"]
    authorization = record["authorization"]
    if (
        not isinstance(ledger_binding, Mapping)
        or not isinstance(selection, Mapping)
        or not isinstance(authorization, Mapping)
    ):
        raise GateError("contract collection bindings are absent")
    expected_selection = {
        "test_files": selection["test_files"],
        "deselected_nodes": selection["deselected_nodes"],
        "marker_expression": selection["marker_expression"],
    }
    origin_workspace = _absolute_posix_path(
        receipt["workspace"],
        label="collection receipt workspace",
    )
    if (
        receipt["schema"] != COLLECTION_RECEIPT_SCHEMA
        or type(receipt["version"]) is not int
        or receipt["version"] != 2
        or receipt["path_semantics"] != COLLECTION_PATH_SEMANTICS
        or receipt["status"] != "pass"
        or receipt["collection_only"] is not True
        or receipt["test_call_executed"] is not False
        or receipt["selection"] != expected_selection
        or receipt["authorization"] != dict(authorization)
        or receipt["pytest_version"] != EXPECTED_PYTEST
        or type(receipt["pytest_exit_code"]) is not int
        or receipt["pytest_exit_code"] != 0
        or type(receipt["collected"]) is not int
        or receipt["collected"] != ledger_header["entry_count"]
        or receipt["tuple_sha256"] != ledger_header["tuple_sha256"]
        or receipt["nodeid_sha256"] != ledger_header["nodeid_sha256"]
    ):
        raise GateError("collection receipt outcome or binding differs")
    started = _timestamp(receipt["started_at_utc"], label="collection start")
    finished = _timestamp(receipt["finished_at_utc"], label="collection finish")
    if finished < started:
        raise GateError("collection receipt timestamps are reversed")

    environment = receipt["environment"]
    fixed_environment = _CONTRACT_HELPER.FIXED_ENVIRONMENT
    dynamic_environment = _CONTRACT_HELPER.DYNAMIC_ENVIRONMENT
    if (
        type(environment) is not dict
        or set(environment) != set(fixed_environment) | set(dynamic_environment)
        or any(type(item) is not str or not item for item in environment.values())
    ):
        raise GateError("collection receipt environment differs")
    home = _absolute_posix_path(
        environment["HOME"],
        label="collection receipt HOME",
    )
    collection_root = home.parent
    root_prefix = "exp016-g1-collect-"
    if (
        home != collection_root / "home"
        or not collection_root.name.startswith(root_prefix)
        or len(collection_root.name) == len(root_prefix)
        or _paths_overlap(collection_root, origin_workspace)
    ):
        raise GateError("collection receipt environment differs")
    python_path = _absolute_posix_path(
        environment["PYTHONPATH"],
        label="collection receipt PYTHONPATH",
    )
    temporary_directory = _absolute_posix_path(
        environment["TMPDIR"],
        label="collection receipt TMPDIR",
    )
    cache_directory = _absolute_posix_path(
        environment["XDG_CACHE_HOME"],
        label="collection receipt XDG_CACHE_HOME",
    )
    path_value = _safe_text(
        environment["PATH"],
        label="collection receipt PATH",
    )
    path_components = path_value.split(":")
    path_tail = [
        "/usr/local/sbin",
        "/usr/local/bin",
        "/usr/sbin",
        "/usr/bin",
        "/sbin",
        "/bin",
    ]
    if len(path_components) != len(path_tail) + 1:
        raise GateError("collection receipt environment differs")
    python_directory = _absolute_posix_path(
        path_components[0],
        label="collection receipt Python directory",
    )
    expected_environment = dict(fixed_environment)
    expected_environment.update(
        {
            "HOME": str(collection_root / "home"),
            "PATH": ":".join([str(python_directory), *path_tail]),
            "PYTHONPATH": str(origin_workspace / "src"),
            "TMPDIR": str(collection_root / "tmp"),
            "XDG_CACHE_HOME": str(collection_root / "xdg-cache"),
        }
    )
    if (
        environment != expected_environment
        or python_path != origin_workspace / "src"
        or temporary_directory != collection_root / "tmp"
        or cache_directory != collection_root / "xdg-cache"
    ):
        raise GateError("collection receipt environment differs")

    command = _exact_keys(
        receipt["command"],
        {"argv", "cwd"},
        label="collection receipt command",
    )
    command_cwd = _absolute_posix_path(
        command["cwd"],
        label="collection receipt command cwd",
    )
    argv = command["argv"]
    expected_argv = [
        "-c",
        "/dev/null",
        f"--rootdir={origin_workspace}",
        f"--confcutdir={origin_workspace}",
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
        f"--basetemp={collection_root / 'pytest-basetemp'}",
        "--collect-only",
        *(f"--deselect={node}" for node in selection["deselected_nodes"]),
        *selection["test_files"],
    ]
    if (
        type(argv) is not list
        or any(type(item) is not str for item in argv)
        or argv != expected_argv
        or command_cwd != origin_workspace
        or "--collect-only" not in argv
        or any(item.startswith("--junitxml=") for item in argv)
    ):
        raise GateError("collection receipt command differs")

    runner_path = workspace / "tools/run_exp016_g1_source_gate.py"
    collector_path = workspace / "tools/collect_exp016_g1_testcase_ledger.py"
    runner_raw = _read_regular_bytes(
        runner_path,
        label="collection-bound runner source",
        max_bytes=MAX_SOURCE_FILE_BYTES,
    )
    collector_raw = _read_regular_bytes(
        collector_path,
        label="collection-bound collector source",
        max_bytes=MAX_SOURCE_FILE_BYTES,
    )
    ledger_evidence = _evidence(
        receipt["ledger"],
        label="collection receipt ledger",
        payload=ledger_raw,
        maximum=MAX_LEDGER_BYTES,
    )
    runner_evidence = _evidence(
        receipt["runner"],
        label="collection receipt runner",
        payload=runner_raw,
        maximum=MAX_SOURCE_FILE_BYTES,
    )
    collector_evidence = _evidence(
        receipt["collector"],
        label="collection receipt collector",
        payload=collector_raw,
        maximum=MAX_SOURCE_FILE_BYTES,
    )

    evidence_root = collection_root.parent
    evidence_paths = {
        "ledger": _absolute_posix_path(
            ledger_evidence["path"],
            label="collection receipt ledger path",
        ),
        "runner": _absolute_posix_path(
            runner_evidence["path"],
            label="collection receipt runner path",
        ),
        "collector": _absolute_posix_path(
            collector_evidence["path"],
            label="collection receipt collector path",
        ),
    }
    expected_evidence_paths = {
        "ledger": evidence_root / "collection-ledger.jsonl",
        "runner": origin_workspace / "tools/run_exp016_g1_source_gate.py",
        "collector": (origin_workspace / "tools/collect_exp016_g1_testcase_ledger.py"),
    }
    if evidence_paths != expected_evidence_paths or _paths_overlap(
        evidence_paths["ledger"], origin_workspace
    ):
        raise GateError("collection receipt evidence paths differ")


def _resident_file(workspace: Path, relative: object, *, expected: str) -> Path:
    if relative != expected:
        raise GateError("contract collection-artifact path differs")
    path = workspace.joinpath(*PurePosixPath(expected).parts)
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError) as error:
        raise GateError(
            "source-resident collection artifact escapes workspace"
        ) from error
    if resolved != path:
        raise GateError("source-resident collection artifact path is indirect")
    return path


def _validate_collection_artifacts(
    workspace: Path,
    record: Mapping[str, object],
) -> list[dict[str, object]]:
    ledger_binding = record.get("junit_ledger")
    if not isinstance(ledger_binding, Mapping):
        raise GateError("contract JUnit ledger is absent")
    ledger_path = _resident_file(
        workspace,
        ledger_binding.get("collection_ledger_path"),
        expected=COLLECTION_LEDGER_PATH,
    )
    receipt_path = _resident_file(
        workspace,
        ledger_binding.get("collection_receipt_path"),
        expected=COLLECTION_RECEIPT_PATH,
    )
    ledger_raw = _read_regular_bytes(
        ledger_path,
        label="collection ledger",
        max_bytes=MAX_LEDGER_BYTES,
    )
    receipt_raw = _read_regular_bytes(
        receipt_path,
        label="collection receipt",
        max_bytes=MAX_COLLECTION_RECEIPT_BYTES,
    )
    if (
        ledger_binding.get("collection_ledger_size_bytes") != len(ledger_raw)
        or ledger_binding.get("collection_ledger_raw_sha256") != _sha256(ledger_raw)
        or ledger_binding.get("collection_receipt_size_bytes") != len(receipt_raw)
        or ledger_binding.get("collection_receipt_raw_sha256") != _sha256(receipt_raw)
    ):
        raise GateError("contract collection-artifact byte binding differs")
    header, records = _parse_collection_ledger(ledger_raw, record=record)
    _validate_collection_receipt(
        receipt_raw,
        workspace=workspace,
        record=record,
        ledger_raw=ledger_raw,
        ledger_header=header,
    )
    return records


def _workspace_for_contract(path: Path) -> Path:
    resolved = path.resolve(strict=True)
    parts = PurePosixPath(_CONTRACT_HELPER.CONTRACT_PATH).parts
    workspace = resolved
    for _part in parts:
        workspace = workspace.parent
    expected = workspace.joinpath(*parts)
    if expected != resolved or not workspace.is_dir():
        raise GateError("contract is not at its frozen source-resident path")
    return workspace


def load_contract(path: str | Path) -> dict[str, object]:
    """Load a strict v5 envelope and validate resident collection evidence."""

    contract_path = Path(path)
    try:
        contract = _CONTRACT_HELPER.load_contract(contract_path)
        record = _CONTRACT_HELPER.contract_record(contract)
    except _CONTRACT_HELPER.ContractError as error:
        raise GateError(f"strict v5 contract rejected: {error}") from error
    if type(contract) is not dict or type(record) is not dict:
        raise GateError("strict v5 contract helper returned an invalid value")
    workspace = _workspace_for_contract(contract_path)
    _validate_collection_artifacts(workspace, record)
    _CONTRACT_CONTEXTS[id(contract)] = (contract, workspace)
    return contract


def _contract_context(
    contract: dict[str, object],
) -> tuple[dict[str, object], Path, dict[str, object]]:
    context = _CONTRACT_CONTEXTS.get(id(contract))
    if context is None or context[0] is not contract:
        raise GateError("contract must be the exact object returned by load_contract")
    try:
        record = _CONTRACT_HELPER.contract_record(contract)
    except _CONTRACT_HELPER.ContractError as error:
        raise GateError(f"strict v5 contract rejected after load: {error}") from error
    if type(record) is not dict:
        raise GateError("strict v5 contract record is invalid")
    return context[0], context[1], record


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _read_junit(path: Path) -> tuple[str, bytes]:
    payload = _read_regular_bytes(path, label="JUnit", max_bytes=MAX_JUNIT_BYTES)
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise GateError("JUnit must be strict UTF-8") from error
    if text.startswith("\ufeff"):
        raise GateError("JUnit UTF-8 BOM is forbidden")
    if text.startswith("<?xml"):
        declaration_end = text.find("?>")
        declaration = text[: declaration_end + 2] if declaration_end >= 0 else text
        if declaration != '<?xml version="1.0" encoding="utf-8"?>':
            raise GateError("JUnit XML declaration differs from the frozen dialect")
    upper = text.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise GateError("JUnit DTD or entity declarations are forbidden")
    return text, payload


def _counter(suite: ET.Element, name: str) -> int:
    raw = suite.attrib.get(name)
    if raw is None or not raw.isascii() or not raw.isdecimal():
        raise GateError(f"JUnit suite {name} counter is absent or invalid")
    return int(raw)


def _suites(root: ET.Element) -> tuple[ET.Element, ...]:
    if _local_name(root.tag) != "testsuites":
        raise GateError("JUnit root must be exactly testsuites")
    if set(root.attrib) - {"name"} or root.attrib.get("name") not in {
        None,
        "pytest tests",
    }:
        raise GateError("JUnit testsuites attribute shape differs")
    children = tuple(root)
    if not children or any(_local_name(child.tag) != "testsuite" for child in children):
        raise GateError("JUnit testsuites children differ")
    return children


def verify_junit(
    junit_path: str | Path,
    contract: dict[str, object],
    *,
    pytest_exit_code: int,
) -> dict[str, object]:
    if (
        isinstance(pytest_exit_code, bool)
        or not isinstance(pytest_exit_code, int)
        or pytest_exit_code != 0
    ):
        raise GateError("pytest exit code is not exactly zero")
    envelope, workspace, record = _contract_context(contract)
    collection_records = _validate_collection_artifacts(workspace, record)
    ledger = record["junit_ledger"]
    if not isinstance(ledger, Mapping):
        raise GateError("contract JUnit ledger is absent")

    _text, junit_bytes = _read_junit(Path(junit_path))
    try:
        parser = ET.iterparse(
            io.BytesIO(junit_bytes), events=("start", "end", "start-ns")
        )
        depth = 0
        element_count = 0
        for event, _item in parser:
            if event == "start-ns":
                raise GateError("JUnit XML namespaces are forbidden")
            if event == "start":
                depth += 1
                element_count += 1
                if depth > MAX_XML_DEPTH:
                    raise GateError("JUnit XML nesting depth exceeds the limit")
                if element_count > MAX_XML_ELEMENTS:
                    raise GateError("JUnit XML element count exceeds the limit")
            else:
                depth -= 1
        root = parser.root
    except ET.ParseError as error:
        raise GateError("JUnit XML is invalid") from error
    if any(
        "}" in element.tag or any("}" in name for name in element.attrib)
        for element in root.iter()
    ):
        raise GateError("JUnit XML namespaces are forbidden")
    forbidden = {"failure", "error", "skipped"}
    outcomes = {
        _local_name(element.tag)
        for element in root.iter()
        if _local_name(element.tag) in forbidden
    }
    if outcomes:
        raise GateError(f"JUnit contains non-pass outcome: {sorted(outcomes)}")

    suites = _suites(root)
    if len(suites) != ledger["expected_suite_count"]:
        raise GateError("JUnit suite count differs")
    identities: list[tuple[str, str]] = []
    direct_case_count = 0
    for suite in suites:
        if suite.attrib.get("name") != ledger["expected_suite_name"]:
            raise GateError("JUnit suite name differs")
        allowed_suite_attributes = {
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
        if set(suite.attrib) - allowed_suite_attributes:
            raise GateError("JUnit suite attribute shape differs")
        if suite.text is not None and suite.text.strip():
            raise GateError("JUnit suite contains unsupported text")
        if any(_local_name(child.tag) != "testcase" for child in suite):
            raise GateError("JUnit suite contains an unsupported child")
        cases = tuple(child for child in suite if _local_name(child.tag) == "testcase")
        direct_case_count += len(cases)
        counters = {
            name: _counter(suite, name)
            for name in ("tests", "failures", "errors", "skipped")
        }
        if counters["tests"] != len(cases):
            raise GateError("JUnit suite test counter differs")
        if any(counters[name] != 0 for name in ("failures", "errors", "skipped")):
            raise GateError("JUnit suite declares a non-pass count")
        disabled = suite.attrib.get("disabled")
        if disabled is not None:
            raise GateError("JUnit suite declares disabled tests")
        for case in cases:
            if "status" in case.attrib or "result" in case.attrib:
                raise GateError("JUnit testcase has ambiguous status metadata")
            if set(case.attrib) - {"classname", "name", "time"}:
                raise GateError("JUnit testcase attribute shape differs")
            if tuple(case):
                raise GateError("JUnit testcase contains an unsupported child")
            if (case.text is not None and case.text.strip()) or (
                case.tail is not None and case.tail.strip()
            ):
                raise GateError("JUnit testcase contains unsupported text")
            classname = _safe_text(
                case.attrib.get("classname"),
                label="JUnit testcase identity",
                maximum=MAX_TESTCASE_TEXT_CHARS,
            )
            name = _safe_text(
                case.attrib.get("name"),
                label="JUnit testcase identity",
                maximum=MAX_TESTCASE_TEXT_CHARS,
            )
            identities.append((classname, name))

    all_case_count = sum(
        1 for element in root.iter() if _local_name(element.tag) == "testcase"
    )
    if direct_case_count != all_case_count:
        raise GateError("JUnit contains a nested testcase")
    if len(identities) != len(set(identities)):
        raise GateError("JUnit contains duplicate testcase identities")

    expected_identities = {
        (str(item["classname"]), str(item["name"])) for item in collection_records
    }
    if set(identities) != expected_identities:
        raise GateError("JUnit identities differ from the collection ledger mapping")
    digest = testcase_tuple_digest(identities)
    if len(identities) != ledger["expected_passed"]:
        raise GateError("JUnit passed-node count differs")
    if digest != ledger["passed_testcase_tuples_sha256"]:
        raise GateError("JUnit passed-node digest differs")
    verifier_sha256 = _sha256(Path(__file__).read_bytes())
    return {
        "schema": "waferqeq.exp016.g1-linux-source-gate-result.v1",
        "passed": len(identities),
        "passed_testcase_tuples_sha256": digest,
        "digest_scope": DIGEST_SCOPE,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
        "pytest_exit_code": 0,
        "junit_size_bytes": len(junit_bytes),
        "junit_sha256": _sha256(junit_bytes),
        "contract_record_sha256": envelope["record_sha256"],
        "verifier_path": "tools/verify_exp016_g1_junit.py",
        "verifier_sha256": verifier_sha256,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--junit", required=True, type=Path)
    parser.add_argument("--pytest-exit-code", required=True, type=int)
    args = parser.parse_args(argv)
    try:
        result = verify_junit(
            args.junit,
            load_contract(args.contract),
            pytest_exit_code=args.pytest_exit_code,
        )
    except GateError as error:
        message = " ".join(str(error).split())[:512]
        print(f"G1 JUnit gate rejected: {message}", file=sys.stderr)
        return 2
    print(json.dumps(result, allow_nan=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
