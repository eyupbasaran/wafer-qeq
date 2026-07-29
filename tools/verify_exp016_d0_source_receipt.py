#!/usr/bin/env python3
"""Independently verify an Experiment016 D0 source-gate receipt.

The offline mode validates only the retained receipt and its three sibling
artifacts.  It is intentionally nonqualifying.  Supplying ``--workspace``
adds fresh contract, control, manifest, workspace-inventory, executing-
verifier, and read-only Git checks; only that mode can report ``qualified``.

This module does not import the D0 source-gate producer, compiler collector,
receipt contract, compiler-observation verifier, worker, importer, or parser.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import xml.etree.ElementTree as ET


RECEIPT_SCHEMA = "waferqeq.experiment016.d0-source-gate-receipt.v1"
RESULT_SCHEMA = "waferqeq.experiment016.d0-source-gate-verification.v1"
CONTRACT_SCHEMA = "waferqeq.exp016.d0-compiler-observation-contract.v1"
MANIFEST_SCHEMA = "waferqeq.exp016.g1-source-manifest.v2"
RECEIPT_VERSION = 1
RESULT_VERSION = 1
CONTRACT_VERSION = 1
MANIFEST_VERSION = 2

CONTRACT_PATH = "provenance/d0/exp016-d0-compiler-observation-contract-v1.json"
MANIFEST_PATH = "provenance/d0/exp016-d0-source-manifest-v1.jsonl"
SOURCE_GATE_PATH = "tools/run_exp016_d0_source_gate.py"
OUTER_VERIFIER_PATH = "tools/verify_exp016_d0_source_receipt.py"

EXPECTED_ORIGIN = "https://github.com/eyupbasaran/wafer-qeq.git"
EXPECTED_SOURCE_TAG = "private-d0-exp016-source-v1"
EXPECTED_QUALIFICATION_TAG = "private-d0-exp016-qualified-v1"
PARENT_G1S_TAG = "private-g1-exp016-source-v4"
PARENT_G1S_TAG_OBJECT = "1954d4da2979b12153c5404548ad7753a5a7e402"
PARENT_G1S_COMMIT = "6690c1571445c067ae705d8c18ea8cb67495e21b"
PARENT_G1S_TREE = "3fabe660644a0c54d6e4ff2752fbf107105d2e6d"

SOURCE_MODE_SCOPE = (
    "regular-file-mode-normalized-to-100755-if-any-execute-bit-else-100644-v1"
)
SOURCE_RECORDS_SCOPE = "sha256-of-sorted-canonical-ascii-json-file-records-with-lf-v1"
SOURCE_INVENTORY_SCOPE = (
    "all-regular-workspace-files-except-dot-git-and-two-control-files-v1"
)

D0_AUTHORITY = {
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
SOURCE_ONLY_AUTHORITY = {name: False for name in D0_AUTHORITY}

CONTROL_PATHS = {
    "g1l_collector": "tools/run_exp016_g1l_host_qualification.py",
    "g1l_contract": "experiments/016_generic_csl_backend/g1l_contract.py",
    "g1l_frozen_contract": "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json",
    "g1l_verifier": "tools/verify_exp016_g1l_host_qualification_receipt.py",
    "importer": "experiments/016_generic_csl_backend/observe_compile_v2.py",
    "parser": "experiments/016_generic_csl_backend/compiler_facts_v2.py",
    "receipt_contract_module": "experiments/016_generic_csl_backend/d0_contract.py",
    "runner": "tools/run_exp016_d0_compiler_observation.py",
    "source_manifest_builder": "tools/build_exp016_g1_source_manifest.py",
    "verifier": "tools/verify_exp016_d0_compiler_observation_receipt.py",
    "version_probe": "tools/exp016_cslc_version_probe_v1",
    "worker": "experiments/016_generic_csl_backend/compile_development.py",
}

D0_SOURCE_FILES = (
    "experiments/016_generic_csl_backend/d0_contract.py",
    "tools/run_exp016_d0_compiler_observation.py",
    "tools/verify_exp016_d0_compiler_observation_receipt.py",
    OUTER_VERIFIER_PATH,
    SOURCE_GATE_PATH,
)
D0_TEST_FILES = (
    "tests/test_experiment016_d0_contract.py",
    "tests/test_experiment016_d0_runner.py",
    "tests/test_experiment016_d0_receipt_verifier.py",
    "tests/test_experiment016_d0_source_receipt_verifier.py",
    "tests/test_experiment016_d0_source_gate.py",
    "tests/test_experiment016_d0_source_controls.py",
)
RUFF_FILES = D0_SOURCE_FILES + D0_TEST_FILES
COMMAND_NAMES = ("ruff-check", "ruff-format-check", "pytest")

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

CONTRACT_TOP_LEVEL_KEYS = {
    "schema",
    "version",
    "state",
    "owner",
    "authority",
    "repository",
    "predecessor_evidence",
    "platform",
    "host_controls",
    "environment_policy",
    "external_tcb",
    "compiler_observation_plan",
    "receipt_policy",
}
REPOSITORY_KEYS = {
    "visibility",
    "origin",
    "source_tag",
    "qualification_tag",
    "parent_g1s_tag",
    "parent_g1s_tag_object",
    "parent_g1s_commit",
    "parent_g1s_tree",
    "source_manifest_path",
    "source_manifest_sha256",
    "source_manifest_records_sha256",
    "source_manifest_size_bytes",
    "source_manifest_entry_count",
    "parent_v4_diff_allowlist",
    "control_bindings",
}
RECEIPT_KEYS = {
    "authority",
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
GIT_RECORD_KEYS = {
    "clean",
    "diff_allowlist",
    "diff_matches",
    "exact_tags",
    "head",
    "mode",
    "origin",
    "parent_g1s_commit",
    "parent_g1s_is_ancestor",
    "parent_g1s_tag",
    "parent_g1s_tag_object",
    "parent_g1s_tree",
    "source_tag",
    "source_tag_object",
    "tree",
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

HEX40 = re.compile(r"[0-9a-f]{40}")
HEX64 = re.compile(r"[0-9a-f]{64}")
UTC_MICROSECONDS = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z")
GIT_REGULAR_MODES = frozenset({"100644", "100755"})

RUFF_TIMEOUT_SECONDS = 300
PYTEST_TIMEOUT_SECONDS = 900
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
MAX_CONTRACT_BYTES = 4 * 1024 * 1024
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_EVIDENCE_BYTES = 32 * 1024 * 1024
MAX_JUNIT_BYTES = 16 * 1024 * 1024
MAX_SOURCE_FILE_BYTES = 64 * 1024 * 1024
MAX_SOURCE_FILES = 100_000
MAX_SOURCE_TOTAL_BYTES = 8 * 1024 * 1024 * 1024
MAX_GIT_BYTES = 4 * 1024 * 1024
MAX_XML_ELEMENTS = 100_000
MAX_XML_DEPTH = 16
GIT_TIMEOUT_SECONDS = 30


class VerificationError(ValueError):
    """A source receipt or one of its bindings is not exact."""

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


def _validate_json_tree(value: object, *, depth: int = 0) -> int:
    if depth > 32:
        _reject("E124", "JSON nesting exceeds the accepted limit")
    if value is None or isinstance(value, (str, bool)):
        return 1
    if type(value) is int:
        if not -(2**63) <= value < 2**63:
            _reject("E125", "JSON integer is outside the accepted range")
        return 1
    if isinstance(value, list):
        nodes = 1 + sum(_validate_json_tree(item, depth=depth + 1) for item in value)
    elif isinstance(value, dict):
        nodes = 1 + sum(
            _validate_json_tree(item, depth=depth + 1) for item in value.values()
        )
    else:
        _reject("E126", "JSON contains an unsupported value")
    if nodes > 300_000:
        _reject("E127", "JSON node count exceeds the accepted limit")
    return nodes


def _parse_canonical_json(payload: bytes, *, label: str) -> dict[str, object]:
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError:
        _reject("E120", f"{label} is not canonical ASCII JSON")
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except VerificationError:
        raise
    except (json.JSONDecodeError, RecursionError):
        _reject("E120", f"{label} is not valid JSON")
    if not isinstance(value, dict):
        _reject("E120", f"{label} root is not an object")
    _validate_json_tree(value)
    if payload != _canonical_json_bytes(value) + b"\n":
        _reject("E129", f"{label} is not canonical ASCII JSON plus one LF")
    return value


def _snapshot(info: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        stat.S_IFMT(info.st_mode),
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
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
        if _snapshot(opened) != _snapshot(before) or not stat.S_ISREG(opened.st_mode):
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


def _lower_sha(value: object, *, code: str, label: str) -> str:
    if not isinstance(value, str) or HEX64.fullmatch(value) is None:
        _reject(code, f"{label} is not lowercase SHA-256")
    return value


def _git_oid(value: object, *, code: str, label: str) -> str:
    if not isinstance(value, str) or HEX40.fullmatch(value) is None:
        _reject(code, f"{label} is not a lowercase Git object ID")
    return value


def _int(
    value: object,
    *,
    code: str,
    label: str,
    minimum: int = 0,
    maximum: int = 2**63 - 1,
) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        _reject(code, f"{label} is outside its accepted integer range")
    return value


def _timestamp(value: object, *, code: str, label: str) -> datetime:
    if not isinstance(value, str) or UTC_MICROSECONDS.fullmatch(value) is None:
        _reject(code, f"{label} is not canonical UTC microseconds")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError:
        _reject(code, f"{label} is not a real UTC timestamp")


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


def _recorded_sibling(receipt_path: str, role: str) -> str:
    receipt: Path | PurePosixPath = (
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
    size = _int(record["size_bytes"], code=code, label=f"{label} size")
    digest = _lower_sha(record["sha256"], code=code, label=f"{label} digest")
    if payload is not None and (size != len(payload) or digest != _sha256(payload)):
        _reject(code, f"{label} byte identity differs")
    return record


def _validate_junit(payload: bytes, receipt_value: object, expected_path: str) -> int:
    record = _exact_keys(
        receipt_value,
        {
            "exists",
            "path",
            "sha256",
            "size_bytes",
            "tests",
            "failures",
            "errors",
            "skipped",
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
        _reject("E210", "receipt JUnit identity or XML policy differs")
    if not payload or len(payload) > MAX_JUNIT_BYTES:
        _reject("E211", "retained JUnit size differs")
    try:
        root = ET.fromstring(payload)
    except ET.ParseError:
        _reject("E211", "retained JUnit is not well-formed XML")
    if root.tag == "testsuite":
        suites = [root]
    elif root.tag == "testsuites":
        suites = list(root.findall("testsuite"))
        if len(suites) != len(list(root)):
            _reject("E212", "retained JUnit root contains an unexpected element")
    else:
        _reject("E212", "retained JUnit root differs")
    if len(suites) != 1 or suites[0].attrib.get("name") != "exp016-d0-source-v1":
        _reject("E212", "retained JUnit suite identity differs")
    element_count = 0

    def visit(element: ET.Element, depth: int) -> None:
        nonlocal element_count
        if depth > MAX_XML_DEPTH:
            _reject("E213", "retained JUnit nesting exceeds the accepted limit")
        element_count += 1
        if element_count > MAX_XML_ELEMENTS:
            _reject("E213", "retained JUnit element count exceeds the accepted limit")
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
    if len(testcases) != totals["tests"]:
        _reject("E214", "retained JUnit testcase count differs")
    observed_skips = 0
    for testcase in testcases:
        children = list(testcase)
        if any(child.tag in {"failure", "error"} for child in children):
            _reject("E214", "retained JUnit contains a nonpassing testcase")
        observed_skips += sum(child.tag == "skipped" for child in children)
    if observed_skips != totals["skipped"]:
        _reject("E214", "retained JUnit skipped count differs")
    return totals["tests"]


def _path_parent_text(value: str) -> str:
    if value.startswith("/"):
        return str(PurePosixPath(value).parent)
    return str(Path(value).parent)


def _validate_commands(
    value: object,
    *,
    workspace_text: str,
    stdout_raw: bytes,
    stderr_raw: bytes,
    gate_start: datetime,
    gate_finish: datetime,
) -> None:
    if not isinstance(value, list) or len(value) != 3:
        _reject("E220", "receipt command count differs")
    commands: list[dict[str, object]] = []
    for index, item in enumerate(value):
        command = _exact_keys(
            item,
            COMMAND_KEYS,
            code="E220",
            label=f"receipt command {index}",
        )
        commands.append(command)
    if [item["name"] for item in commands] != list(COMMAND_NAMES):
        _reject("E220", "receipt command names or order differ")

    first_argv = commands[0]["argv"]
    if not isinstance(first_argv, list) or not first_argv:
        _reject("E221", "receipt Ruff argv differs")
    python = _absolute_text(first_argv[0], code="E221", label="Python executable")
    expected_ruff = {
        "ruff-check": [
            python,
            "-B",
            "-m",
            "ruff",
            "check",
            "--no-cache",
            *RUFF_FILES,
        ],
        "ruff-format-check": [
            python,
            "-B",
            "-m",
            "ruff",
            "format",
            "--check",
            "--no-cache",
            *RUFF_FILES,
        ],
    }
    if (
        commands[0]["argv"] != expected_ruff["ruff-check"]
        or commands[1]["argv"] != expected_ruff["ruff-format-check"]
    ):
        _reject("E221", "receipt fixed Ruff argv differs")

    pytest_argv = commands[2]["argv"]
    if not isinstance(pytest_argv, list) or any(
        not isinstance(item, str) for item in pytest_argv
    ):
        _reject("E222", "receipt pytest argv differs")
    fixed_pytest_prefix = [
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
        "-p",
        "no:cacheprovider",
        "-W",
        "error",
        "--color=no",
        "-o",
        "junit_family=xunit2",
        "-o",
        "junit_suite_name=exp016-d0-source-v1",
        "-o",
        "junit_logging=no",
    ]
    suffix_count = len(D0_TEST_FILES)
    if (
        len(pytest_argv) != len(fixed_pytest_prefix) + 2 + suffix_count
        or pytest_argv[: len(fixed_pytest_prefix)] != fixed_pytest_prefix
        or pytest_argv[-suffix_count:] != list(D0_TEST_FILES)
    ):
        _reject("E222", "receipt fixed pytest argv differs")
    basetemp_arg, junit_arg = pytest_argv[
        len(fixed_pytest_prefix) : len(fixed_pytest_prefix) + 2
    ]
    if not basetemp_arg.startswith("--basetemp=") or not junit_arg.startswith(
        "--junitxml="
    ):
        _reject("E222", "receipt pytest temporary-output argv differs")
    basetemp = basetemp_arg.removeprefix("--basetemp=")
    junit_private = junit_arg.removeprefix("--junitxml=")
    temporary_root = _path_parent_text(basetemp)
    if (
        Path(basetemp).name != "pytest-basetemp"
        or _path_parent_text(junit_private) != temporary_root
        or Path(junit_private).name != "pytest.junit.xml"
        or not Path(temporary_root).name.startswith("exp016-d0-source-gate-")
    ):
        _reject("E222", "receipt pytest temporary root differs")

    python_directory = _path_parent_text(python)
    environment = dict(FIXED_ENVIRONMENT)
    environment.update(
        {
            "HOME": f"{temporary_root}/home",
            "PATH": f"{python_directory}:/usr/bin:/bin",
            "TMPDIR": f"{temporary_root}/tmp",
            "XDG_CACHE_HOME": f"{temporary_root}/cache",
        }
    )
    environment_sha = _sha256(_canonical_json_bytes(environment))
    previous_end = gate_start
    expected_timeouts = (
        RUFF_TIMEOUT_SECONDS,
        RUFF_TIMEOUT_SECONDS,
        PYTEST_TIMEOUT_SECONDS,
    )
    for index, command in enumerate(commands):
        if (
            command["cwd"] != workspace_text
            or command["environment_sha256"] != environment_sha
            or command["launched"] is not True
            or command["returncode"] != 0
            or type(command["returncode"]) is not int
            or command["shell"] is not False
            or command["signal"] is not None
            or command["timed_out"] is not False
            or command["execution_error"] is not None
            or command["cleanup_error"] is not None
            or command["timeout_seconds"] != expected_timeouts[index]
        ):
            _reject("E223", f"receipt command {index} success result differs")
        started = _timestamp(
            command["started_utc"], code="E224", label=f"command {index} start"
        )
        ended = _timestamp(
            command["ended_utc"], code="E224", label=f"command {index} end"
        )
        if not gate_start <= previous_end <= started <= ended <= gate_finish:
            _reject("E224", "receipt command chronology differs")
        previous_end = ended

    for stream_name, raw in (("stdout", stdout_raw), ("stderr", stderr_raw)):
        offsets: list[int] = []
        stream_records: list[dict[str, object]] = []
        for index, command in enumerate(commands):
            record = _exact_keys(
                command[stream_name],
                {"offset_bytes", "sha256", "size_bytes"},
                code="E225",
                label=f"command {index} {stream_name}",
            )
            offset = _int(
                record["offset_bytes"],
                code="E225",
                label=f"command {index} {stream_name} offset",
            )
            _int(
                record["size_bytes"],
                code="E225",
                label=f"command {index} {stream_name} size",
            )
            _lower_sha(
                record["sha256"],
                code="E225",
                label=f"command {index} {stream_name} digest",
            )
            offsets.append(offset)
            stream_records.append(record)
        if offsets[0] != 0 or offsets != sorted(offsets):
            _reject("E225", f"receipt {stream_name} offsets differ")
        for index, record in enumerate(stream_records):
            end = offsets[index + 1] if index + 1 < len(offsets) else len(raw)
            start = offsets[index]
            if end < start or end > len(raw):
                _reject("E225", f"receipt {stream_name} slice differs")
            segment = raw[start:end]
            if record["size_bytes"] != len(segment) or record["sha256"] != _sha256(
                segment
            ):
                _reject("E225", f"receipt command {stream_name} identity differs")


def _validate_git_record(
    value: object,
    *,
    mode: str,
    allowlist: list[str],
) -> dict[str, object]:
    record = _exact_keys(
        value,
        GIT_RECORD_KEYS,
        code="E230",
        label="receipt Git record",
    )
    source_tag_object = record["source_tag_object"]
    expected_tags: list[str]
    if mode == "pretag":
        expected_tags = []
        if source_tag_object is not None:
            _reject("E230", "pretag receipt has a source-tag object")
    else:
        expected_tags = [EXPECTED_SOURCE_TAG]
        _git_oid(
            source_tag_object,
            code="E230",
            label="receipt source-tag object",
        )
    if (
        record["clean"] is not True
        or record["diff_allowlist"] != allowlist
        or record["diff_matches"] is not True
        or record["exact_tags"] != expected_tags
        or record["mode"] != mode
        or record["origin"] != EXPECTED_ORIGIN
        or record["parent_g1s_commit"] != PARENT_G1S_COMMIT
        or record["parent_g1s_is_ancestor"] is not True
        or record["parent_g1s_tag"] != PARENT_G1S_TAG
        or record["parent_g1s_tag_object"] != PARENT_G1S_TAG_OBJECT
        or record["parent_g1s_tree"] != PARENT_G1S_TREE
        or record["source_tag"] != EXPECTED_SOURCE_TAG
    ):
        _reject("E230", "receipt Git custody record differs")
    _git_oid(record["head"], code="E230", label="receipt Git HEAD")
    _git_oid(record["tree"], code="E230", label="receipt Git tree")
    return record


def _validate_embedded_controls(value: object) -> dict[str, dict[str, object]]:
    if not isinstance(value, dict) or set(value) != set(CONTROL_PATHS):
        _reject("E231", "receipt control-binding roles differ")
    result: dict[str, dict[str, object]] = {}
    for role, expected_path in sorted(CONTROL_PATHS.items()):
        binding = _exact_keys(
            value[role],
            {"mode_octal", "path", "sha256", "size_bytes"},
            code="E231",
            label=f"receipt control binding {role}",
        )
        if binding["path"] != expected_path or binding["mode_octal"] not in {
            "0644",
            "0755",
        }:
            _reject("E231", f"receipt control identity differs: {role}")
        _lower_sha(
            binding["sha256"],
            code="E231",
            label=f"receipt control digest {role}",
        )
        _int(
            binding["size_bytes"],
            code="E231",
            label=f"receipt control size {role}",
        )
        result[role] = binding
    return result


def _validate_inventory_claim(value: object) -> dict[str, object]:
    record = _exact_keys(
        value,
        {
            "entry_count",
            "path",
            "records_sha256",
            "sha256",
            "size_bytes",
            "workspace_inventory_equal",
        },
        code="E232",
        label="receipt source-inventory claim",
    )
    if (
        record["path"] != MANIFEST_PATH
        or record["workspace_inventory_equal"] is not True
    ):
        _reject("E232", "receipt source-inventory claim differs")
    _int(
        record["entry_count"],
        code="E232",
        label="source-inventory entry count",
        minimum=1,
    )
    _int(record["size_bytes"], code="E232", label="source-manifest size", minimum=1)
    _lower_sha(
        record["records_sha256"],
        code="E232",
        label="source records digest",
    )
    _lower_sha(record["sha256"], code="E232", label="source manifest digest")
    return record


def _validate_receipt_structure(
    receipt: dict[str, object],
    *,
    receipt_path: Path,
    receipt_raw: bytes,
    junit_raw: bytes,
    stdout_raw: bytes,
    stderr_raw: bytes,
) -> dict[str, object]:
    if set(receipt) != RECEIPT_KEYS:
        _reject("E200", "source receipt top-level field shape differs")
    if (
        receipt["schema"] != RECEIPT_SCHEMA
        or type(receipt["version"]) is not int
        or receipt["version"] != RECEIPT_VERSION
        or receipt["source_only"] is not True
        or receipt["authority"] != SOURCE_ONLY_AUTHORITY
        or receipt["status"] != "pass"
        or receipt["outcome"] != "source-qualified"
        or receipt["errors"] != []
    ):
        _reject("E200", "source receipt schema, authority, or outcome differs")
    mode = receipt["mode"]
    if mode not in {"pretag", "tag"}:
        _reject("E200", "source receipt mode differs")
    workspace_text = _absolute_text(
        receipt["workspace"],
        code="E201",
        label="receipt workspace",
    )
    recorded_receipt = _absolute_text(
        receipt["receipt_path"],
        code="E201",
        label="recorded receipt path",
    )
    recorded_receipt_name = (
        PurePosixPath(recorded_receipt).name
        if recorded_receipt.startswith("/")
        else Path(recorded_receipt).name
    )
    if recorded_receipt_name != receipt_path.name:
        _reject("E201", "replayed receipt basename differs from the recorded path")
    gate_start = _timestamp(
        receipt["started_utc"], code="E202", label="source gate start"
    )
    gate_finish = _timestamp(
        receipt["finished_utc"], code="E202", label="source gate finish"
    )
    if gate_finish < gate_start:
        _reject("E202", "source gate chronology differs")

    contract = _exact_keys(
        receipt["contract"],
        {"identity", "path", "schema", "version"},
        code="E203",
        label="receipt contract",
    )
    recorded_contract = _absolute_text(
        contract["path"], code="E203", label="recorded contract path"
    )
    identity = _exact_keys(
        contract["identity"],
        {"mode_octal", "path", "sha256", "size_bytes"},
        code="E203",
        label="receipt contract identity",
    )
    if (
        contract["schema"] != CONTRACT_SCHEMA
        or contract["version"] != CONTRACT_VERSION
        or type(contract["version"]) is not int
        or identity["path"] != recorded_contract
        or not isinstance(identity["mode_octal"], str)
        or re.fullmatch(r"0[0-7]{3}", identity["mode_octal"]) is None
    ):
        _reject("E203", "receipt contract identity differs")
    _lower_sha(identity["sha256"], code="E203", label="receipt contract digest")
    _int(
        identity["size_bytes"],
        code="E203",
        label="receipt contract size",
        minimum=1,
    )

    for role, raw in (
        ("junit", junit_raw),
        ("stdout", stdout_raw),
        ("stderr", stderr_raw),
    ):
        expected_recorded = _recorded_sibling(recorded_receipt, role)
        if role == "junit":
            _validate_junit(raw, receipt[role], expected_recorded)
        else:
            _file_identity(
                receipt[role],
                expected_path=expected_recorded,
                payload=raw,
                code="E204",
                label=f"receipt {role}",
                exists=True,
            )

    repository = _exact_keys(
        receipt["repository"],
        {"control_bindings", "git_pre", "git_post"},
        code="E205",
        label="receipt repository",
    )
    controls = _validate_embedded_controls(repository["control_bindings"])
    git_pre_raw = repository["git_pre"]
    if not isinstance(git_pre_raw, dict):
        _reject("E205", "receipt preflight Git record is absent")
    allowlist_value = git_pre_raw.get("diff_allowlist")
    if (
        not isinstance(allowlist_value, list)
        or not allowlist_value
        or any(not isinstance(item, str) for item in allowlist_value)
    ):
        _reject("E205", "receipt add-only allowlist differs")
    allowlist = [
        _safe_relative(item, code="E205", label="receipt add-only path")
        for item in allowlist_value
    ]
    if allowlist != sorted(set(allowlist)):
        _reject("E205", "receipt add-only allowlist is not sorted and unique")
    git_pre = _validate_git_record(git_pre_raw, mode=mode, allowlist=allowlist)
    git_post = _validate_git_record(
        repository["git_post"], mode=mode, allowlist=allowlist
    )
    if git_pre != git_post:
        _reject("E205", "receipt pre/post Git identity differs")

    inventory = _exact_keys(
        receipt["source_inventory"],
        {"pre", "post", "pre_post_equal"},
        code="E206",
        label="receipt source inventory",
    )
    pre = _validate_inventory_claim(inventory["pre"])
    post = _validate_inventory_claim(inventory["post"])
    if inventory["pre_post_equal"] is not True or pre != post:
        _reject("E206", "receipt pre/post source inventory differs")

    _validate_commands(
        receipt["commands"],
        workspace_text=workspace_text,
        stdout_raw=stdout_raw,
        stderr_raw=stderr_raw,
        gate_start=gate_start,
        gate_finish=gate_finish,
    )
    return {
        "allowlist": allowlist,
        "contract": contract,
        "controls": controls,
        "git": git_pre,
        "inventory": pre,
        "mode": mode,
        "receipt_sha256": _sha256(receipt_raw),
        "workspace_text": workspace_text,
    }


def _parse_manifest(
    payload: bytes,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    if (
        not payload
        or len(payload) > MAX_MANIFEST_BYTES
        or b"\r" in payload
        or not payload.endswith(b"\n")
        or payload.endswith(b"\n\n")
    ):
        _reject("E300", "source manifest framing differs")
    lines = payload[:-1].split(b"\n")
    if len(lines) < 2 or any(not line for line in lines):
        _reject("E300", "source manifest requires a header and records")
    values: list[dict[str, object]] = []
    for line in lines:
        try:
            text = line.decode("ascii")
            value = json.loads(
                text,
                object_pairs_hook=_strict_object,
                parse_constant=_reject_constant,
                parse_float=_reject_float,
            )
        except VerificationError:
            raise
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
            _reject("E301", "source manifest line is not canonical JSON")
        if not isinstance(value, dict) or line != _canonical_json_bytes(value):
            _reject("E301", "source manifest line is not canonical ASCII JSON")
        values.append(value)
    header = _exact_keys(
        values[0],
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
        code="E302",
        label="source manifest header",
    )
    records = values[1:]
    if (
        header["schema"] != MANIFEST_SCHEMA
        or type(header["version"]) is not int
        or header["version"] != MANIFEST_VERSION
        or header["inventory_scope"] != SOURCE_INVENTORY_SCOPE
        or header["mode_scope"] != SOURCE_MODE_SCOPE
        or header["hash_algorithm"] != "sha256"
        or header["records_digest_scope"] != SOURCE_RECORDS_SCOPE
        or header["control_paths_excluded_from_records"]
        != [CONTRACT_PATH, MANIFEST_PATH]
        or type(header["entry_count"]) is not int
        or header["entry_count"] != len(records)
        or header["entry_count"] <= 0
    ):
        _reject("E302", "source manifest header differs")
    _lower_sha(
        header["records_sha256"],
        code="E302",
        label="source manifest records digest",
    )
    previous: str | None = None
    folded: set[str] = set()
    for record in records:
        _exact_keys(
            record,
            {"path", "mode", "size_bytes", "sha256"},
            code="E303",
            label="source manifest record",
        )
        path = _safe_relative(
            record["path"],
            code="E303",
            label="source manifest record path",
        )
        if (
            path in {CONTRACT_PATH, MANIFEST_PATH}
            or (previous is not None and path <= previous)
            or path.casefold() in folded
            or record["mode"] not in GIT_REGULAR_MODES
        ):
            _reject("E303", "source manifest record identity or order differs")
        _int(
            record["size_bytes"],
            code="E303",
            label="source manifest record size",
            maximum=MAX_SOURCE_FILE_BYTES,
        )
        _lower_sha(
            record["sha256"],
            code="E303",
            label="source manifest record digest",
        )
        folded.add(path.casefold())
        previous = path
    record_rows = b"".join(_canonical_json_bytes(record) + b"\n" for record in records)
    if _sha256(record_rows) != header["records_sha256"]:
        _reject("E304", "source manifest records digest differs")
    return header, records


def _source_record(root: Path, relative: str) -> dict[str, object]:
    path = root / Path(*PurePosixPath(relative).parts)
    payload, info = _read_regular(
        path,
        label=f"workspace source {relative}",
        maximum=MAX_SOURCE_FILE_BYTES,
        allow_empty=True,
    )
    return {
        "mode": "100755" if info.st_mode & 0o111 else "100644",
        "path": relative,
        "sha256": _sha256(payload),
        "size_bytes": len(payload),
    }


def _inventory_workspace(
    workspace: Path,
) -> tuple[list[dict[str, object]], dict[str, bytes]]:
    paths: list[str] = []
    folded: set[str] = set()

    def visit(directory: Path, prefix: PurePosixPath | None = None) -> None:
        try:
            with os.scandir(directory) as iterator:
                entries = sorted(iterator, key=lambda entry: entry.name)
        except OSError:
            _reject("E310", "workspace directory cannot be scanned")
        for entry in entries:
            if prefix is None and entry.name == ".git":
                continue
            relative_path = (
                PurePosixPath(entry.name) if prefix is None else prefix / entry.name
            )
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
                folded_path = relative.casefold()
                if folded_path in folded:
                    _reject("E310", "workspace has a case-fold path collision")
                folded.add(folded_path)
                paths.append(relative)
            else:
                _reject("E310", "workspace special files are forbidden")

    visit(workspace)
    paths.sort()
    if len(paths) > MAX_SOURCE_FILES:
        _reject("E310", "workspace source-file count exceeds the accepted limit")
    records: list[dict[str, object]] = []
    payloads: dict[str, bytes] = {}
    total = 0
    for relative in paths:
        record = _source_record(workspace, relative)
        total += int(record["size_bytes"])
        if total > MAX_SOURCE_TOTAL_BYTES:
            _reject("E310", "workspace source bytes exceed the accepted limit")
        records.append(record)
        if relative in {SOURCE_GATE_PATH, OUTER_VERIFIER_PATH, *CONTROL_PATHS.values()}:
            source_path = workspace / Path(*PurePosixPath(relative).parts)
            payloads[relative] = _read_regular(
                source_path,
                label=f"required source {relative}",
                maximum=MAX_SOURCE_FILE_BYTES,
                allow_empty=True,
            )[0]
    return records, payloads


def _validate_contract(
    value: dict[str, object],
    *,
    payload: bytes,
    manifest_payload: bytes,
    manifest_header: dict[str, object],
) -> tuple[dict[str, object], list[str]]:
    if set(value) != CONTRACT_TOP_LEVEL_KEYS:
        _reject("E320", "D0 contract top-level shape differs")
    if (
        value["schema"] != CONTRACT_SCHEMA
        or type(value["version"]) is not int
        or value["version"] != CONTRACT_VERSION
        or value["authority"] != D0_AUTHORITY
        or not isinstance(value["state"], str)
        or not value["state"]
        or value["owner"]
        != {
            "email": "ebasaran21@ku.edu.tr",
            "github": "eyupbasaran",
            "name": "Ey\u00fcp Ba\u015faran",
        }
    ):
        _reject("E320", "D0 contract identity, owner, or authority differs")
    repository = _exact_keys(
        value["repository"],
        REPOSITORY_KEYS,
        code="E321",
        label="D0 contract repository",
    )
    fixed = {
        "visibility": "private",
        "origin": EXPECTED_ORIGIN,
        "source_tag": EXPECTED_SOURCE_TAG,
        "qualification_tag": EXPECTED_QUALIFICATION_TAG,
        "parent_g1s_tag": PARENT_G1S_TAG,
        "parent_g1s_tag_object": PARENT_G1S_TAG_OBJECT,
        "parent_g1s_commit": PARENT_G1S_COMMIT,
        "parent_g1s_tree": PARENT_G1S_TREE,
        "source_manifest_path": MANIFEST_PATH,
        "source_manifest_sha256": _sha256(manifest_payload),
        "source_manifest_records_sha256": manifest_header["records_sha256"],
        "source_manifest_size_bytes": len(manifest_payload),
        "source_manifest_entry_count": manifest_header["entry_count"],
    }
    if any(repository[name] != expected for name, expected in fixed.items()):
        _reject("E321", "D0 contract source/repository binding differs")
    allowlist_value = repository["parent_v4_diff_allowlist"]
    if (
        not isinstance(allowlist_value, list)
        or not allowlist_value
        or any(not isinstance(item, str) for item in allowlist_value)
    ):
        _reject("E321", "D0 contract add-only allowlist differs")
    allowlist = [
        _safe_relative(item, code="E321", label="D0 contract add-only path")
        for item in allowlist_value
    ]
    if allowlist != sorted(set(allowlist)):
        _reject("E321", "D0 contract add-only allowlist is not sorted and unique")
    controls = _validate_embedded_controls(repository["control_bindings"])
    if "contract" in controls:
        _reject("E321", "D0 contract has a forbidden self-hash binding")
    if not payload.endswith(b"\n"):
        _reject("E320", "D0 contract framing differs")
    return repository, allowlist


def _validate_live_controls(
    workspace: Path,
    contract_repository: dict[str, object],
    receipt_controls: dict[str, dict[str, object]],
) -> None:
    contract_controls = contract_repository["control_bindings"]
    if contract_controls != receipt_controls:
        _reject("E330", "receipt and contract control bindings differ")
    assert isinstance(contract_controls, dict)
    for role, relative in sorted(CONTROL_PATHS.items()):
        binding = contract_controls[role]
        assert isinstance(binding, dict)
        path = workspace / Path(*PurePosixPath(relative).parts)
        try:
            resolved = path.resolve(strict=True)
            resolved.relative_to(workspace)
        except (OSError, ValueError):
            _reject("E330", f"live control escapes or is absent: {role}")
        if resolved != path:
            _reject("E330", f"live control traverses a link: {role}")
        payload, info = _read_regular(
            path,
            label=f"live control {role}",
            maximum=MAX_SOURCE_FILE_BYTES,
            allow_empty=True,
        )
        live_mode = f"{stat.S_IMODE(info.st_mode):04o}"
        if (
            binding["size_bytes"] != len(payload)
            or binding["sha256"] != _sha256(payload)
            or (os.name == "posix" and binding["mode_octal"] != live_mode)
        ):
            _reject("E330", f"live control bytes or mode differ: {role}")


_ALLOWED_GIT_PREFIXES = {
    ("rev-parse", "--verify", "HEAD"),
    ("rev-parse", "HEAD^{tree}"),
    ("status", "--porcelain=v1", "--untracked-files=all"),
    ("remote", "get-url", "origin"),
    ("cat-file", "-t", f"refs/tags/{PARENT_G1S_TAG}"),
    ("rev-parse", f"refs/tags/{PARENT_G1S_TAG}"),
    ("rev-parse", f"{PARENT_G1S_TAG}^{{commit}}"),
    ("rev-parse", f"{PARENT_G1S_COMMIT}^{{tree}}"),
    ("merge-base", "--is-ancestor", PARENT_G1S_COMMIT),
    ("diff", "--name-status", "--no-renames", PARENT_G1S_COMMIT),
    ("tag", "--points-at"),
    ("cat-file", "-t", f"refs/tags/{EXPECTED_SOURCE_TAG}"),
    ("rev-parse", f"refs/tags/{EXPECTED_SOURCE_TAG}"),
    ("rev-parse", f"{EXPECTED_SOURCE_TAG}^{{commit}}"),
}


def _git_query(
    workspace: Path,
    arguments: tuple[str, ...],
    *,
    accepted: frozenset[int] = frozenset({0}),
) -> tuple[int, str]:
    normalized = arguments
    if arguments[:2] == ("merge-base", "--is-ancestor") and len(arguments) == 4:
        policy_key = arguments[:3]
    elif (
        arguments[:4]
        == (
            "diff",
            "--name-status",
            "--no-renames",
            PARENT_G1S_COMMIT,
        )
        and len(arguments) == 5
    ):
        policy_key = arguments[:4]
    elif arguments[:2] == ("tag", "--points-at") and len(arguments) == 3:
        policy_key = arguments[:2]
    else:
        policy_key = normalized
    if policy_key not in _ALLOWED_GIT_PREFIXES:
        _reject("E340", "Git query is outside the read-only verifier allowlist")
    try:
        completed = subprocess.run(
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


def _verify_git_live(
    workspace: Path,
    *,
    mode: str,
    allowlist: list[str],
) -> dict[str, object]:
    head = _git_text(workspace, "rev-parse", "--verify", "HEAD").strip()
    tree = _git_text(workspace, "rev-parse", "HEAD^{tree}").strip()
    _git_oid(head, code="E341", label="live Git HEAD")
    _git_oid(tree, code="E341", label="live Git tree")
    if _git_text(workspace, "status", "--porcelain=v1", "--untracked-files=all"):
        _reject("E341", "live D0 source checkout is not clean")
    if _git_text(workspace, "remote", "get-url", "origin").strip() != EXPECTED_ORIGIN:
        _reject("E341", "live Git origin differs")
    if (
        _git_text(workspace, "cat-file", "-t", f"refs/tags/{PARENT_G1S_TAG}").strip()
        != "tag"
        or _git_text(workspace, "rev-parse", f"refs/tags/{PARENT_G1S_TAG}").strip()
        != PARENT_G1S_TAG_OBJECT
        or _git_text(workspace, "rev-parse", f"{PARENT_G1S_TAG}^{{commit}}").strip()
        != PARENT_G1S_COMMIT
        or _git_text(workspace, "rev-parse", f"{PARENT_G1S_COMMIT}^{{tree}}").strip()
        != PARENT_G1S_TREE
    ):
        _reject("E341", "live qualified G1 parent custody differs")
    ancestor_code, _ = _git_query(
        workspace,
        ("merge-base", "--is-ancestor", PARENT_G1S_COMMIT, head),
        accepted=frozenset({0, 1}),
    )
    if ancestor_code != 0:
        _reject("E341", "live qualified G1 parent is not an ancestor")
    diff_rows: list[tuple[str, str]] = []
    for line in _git_text(
        workspace,
        "diff",
        "--name-status",
        "--no-renames",
        PARENT_G1S_COMMIT,
        head,
    ).splitlines():
        parts = line.split("\t")
        if len(parts) != 2:
            _reject("E342", "live Git diff row is malformed")
        diff_rows.append((parts[0], parts[1]))
    if (
        any(status_code != "A" for status_code, _path in diff_rows)
        or sorted(path for _status, path in diff_rows) != allowlist
    ):
        _reject("E342", "live parent-to-D0 diff is not the add-only allowlist")
    tags = sorted(
        line
        for line in _git_text(workspace, "tag", "--points-at", head).splitlines()
        if line
    )
    source_tag_object: str | None = None
    if mode == "pretag":
        if tags:
            _reject("E343", "live pretag HEAD unexpectedly has a tag")
    elif mode == "tag":
        if tags != [EXPECTED_SOURCE_TAG]:
            _reject("E343", "live tag-mode exact tag set differs")
        if (
            _git_text(
                workspace, "cat-file", "-t", f"refs/tags/{EXPECTED_SOURCE_TAG}"
            ).strip()
            != "tag"
        ):
            _reject("E343", "live D0 source tag is not annotated")
        source_tag_object = _git_text(
            workspace, "rev-parse", f"refs/tags/{EXPECTED_SOURCE_TAG}"
        ).strip()
        _git_oid(source_tag_object, code="E343", label="live D0 source tag object")
        if (
            _git_text(
                workspace, "rev-parse", f"{EXPECTED_SOURCE_TAG}^{{commit}}"
            ).strip()
            != head
        ):
            _reject("E343", "live D0 source tag target differs")
    else:
        _reject("E343", "live source-gate mode differs")
    return {
        "clean": True,
        "diff_allowlist": list(allowlist),
        "diff_matches": True,
        "exact_tags": tags,
        "head": head,
        "mode": mode,
        "origin": EXPECTED_ORIGIN,
        "parent_g1s_commit": PARENT_G1S_COMMIT,
        "parent_g1s_is_ancestor": True,
        "parent_g1s_tag": PARENT_G1S_TAG,
        "parent_g1s_tag_object": PARENT_G1S_TAG_OBJECT,
        "parent_g1s_tree": PARENT_G1S_TREE,
        "source_tag": EXPECTED_SOURCE_TAG,
        "source_tag_object": source_tag_object,
        "tree": tree,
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
    """Verify retained source evidence, optionally against its live workspace."""

    receipt_path = Path(receipt).resolve(strict=False)
    receipt_raw, _ = _read_regular(
        receipt_path,
        label="D0 source receipt",
        maximum=MAX_RECEIPT_BYTES,
    )
    junit_path = _actual_sibling(receipt_path, "junit")
    stdout_path = _actual_sibling(receipt_path, "stdout")
    stderr_path = _actual_sibling(receipt_path, "stderr")
    junit_raw, _ = _read_regular(
        junit_path,
        label="retained D0 JUnit",
        maximum=MAX_JUNIT_BYTES,
    )
    stdout_raw, _ = _read_regular(
        stdout_path,
        label="retained D0 stdout",
        maximum=MAX_EVIDENCE_BYTES,
        allow_empty=True,
    )
    stderr_raw, _ = _read_regular(
        stderr_path,
        label="retained D0 stderr",
        maximum=MAX_EVIDENCE_BYTES,
        allow_empty=True,
    )
    receipt_value = _parse_canonical_json(receipt_raw, label="D0 source receipt")
    structural = _validate_receipt_structure(
        receipt_value,
        receipt_path=receipt_path,
        receipt_raw=receipt_raw,
        junit_raw=junit_raw,
        stdout_raw=stdout_raw,
        stderr_raw=stderr_raw,
    )

    base_result: dict[str, object] = {
        "authority": dict(SOURCE_ONLY_AUTHORITY),
        "contract_sha256": structural["contract"]["identity"]["sha256"],
        "head": structural["git"]["head"],
        "junit_sha256": _sha256(junit_raw),
        "live_workspace_verified": False,
        "manifest_sha256": structural["inventory"]["sha256"],
        "mode": structural["mode"],
        "receipt_sha256": _sha256(receipt_raw),
        "schema": RESULT_SCHEMA,
        "source_qualified": False,
        "status": "structurally-verified",
        "stderr_sha256": _sha256(stderr_raw),
        "stdout_sha256": _sha256(stdout_raw),
        "tree": structural["git"]["tree"],
        "verification_mode": "offline-structural",
        "version": RESULT_VERSION,
    }
    if workspace is None:
        return base_result

    workspace_path = _real_workspace(Path(workspace).resolve(strict=False))
    if str(workspace_path) != structural["workspace_text"]:
        _reject("E351", "live workspace differs from the receipt execution origin")
    contract_path = workspace_path / Path(*PurePosixPath(CONTRACT_PATH).parts)
    manifest_path = workspace_path / Path(*PurePosixPath(MANIFEST_PATH).parts)
    expected_contract_text = str(contract_path)
    if structural["contract"]["path"] != expected_contract_text:
        _reject("E351", "receipt contract path differs from the live workspace")
    contract_raw, contract_info = _read_regular(
        contract_path,
        label="live D0 contract",
        maximum=MAX_CONTRACT_BYTES,
    )
    manifest_raw, _ = _read_regular(
        manifest_path,
        label="live D0 source manifest",
        maximum=MAX_MANIFEST_BYTES,
    )
    contract_value = _parse_canonical_json(contract_raw, label="live D0 contract")
    manifest_header, manifest_records = _parse_manifest(manifest_raw)
    contract_repository, contract_allowlist = _validate_contract(
        contract_value,
        payload=contract_raw,
        manifest_payload=manifest_raw,
        manifest_header=manifest_header,
    )
    identity = structural["contract"]["identity"]
    live_mode = f"{stat.S_IMODE(contract_info.st_mode):04o}"
    if (
        identity["path"] != expected_contract_text
        or identity["size_bytes"] != len(contract_raw)
        or identity["sha256"] != _sha256(contract_raw)
        or (os.name == "posix" and identity["mode_octal"] != live_mode)
    ):
        _reject("E352", "receipt and live contract identity differ")
    if structural["allowlist"] != contract_allowlist:
        _reject("E352", "receipt and contract add-only allowlists differ")
    _validate_live_controls(
        workspace_path,
        contract_repository,
        structural["controls"],
    )

    inventory_records, source_payloads = _inventory_workspace(workspace_path)
    if inventory_records != manifest_records:
        _reject("E353", "live workspace inventory differs from the source manifest")
    manifest_claim = structural["inventory"]
    if (
        manifest_claim["entry_count"] != manifest_header["entry_count"]
        or manifest_claim["records_sha256"] != manifest_header["records_sha256"]
        or manifest_claim["sha256"] != _sha256(manifest_raw)
        or manifest_claim["size_bytes"] != len(manifest_raw)
    ):
        _reject("E353", "receipt, contract, and live manifest bindings differ")
    for required in (*D0_SOURCE_FILES, *D0_TEST_FILES):
        if not any(record["path"] == required for record in manifest_records):
            _reject("E354", f"source manifest omits required D0 path: {required}")
    executing_verifier, _ = _read_regular(
        Path(__file__).resolve(strict=True),
        label="executing D0 source verifier",
        maximum=MAX_SOURCE_FILE_BYTES,
    )
    if source_payloads.get(OUTER_VERIFIER_PATH) != executing_verifier:
        _reject("E354", "executing verifier differs from the live source inventory")
    if source_payloads.get(SOURCE_GATE_PATH) is None:
        _reject("E354", "source manifest omits the D0 source-gate producer")

    live_git = _verify_git_live(
        workspace_path,
        mode=str(structural["mode"]),
        allowlist=contract_allowlist,
    )
    if live_git != structural["git"]:
        _reject("E355", "receipt and live Git custody records differ")

    base_result.update(
        {
            "contract_sha256": _sha256(contract_raw),
            "live_workspace_verified": True,
            "manifest_sha256": _sha256(manifest_raw),
            "source_qualified": True,
            "status": "qualified",
            "verification_mode": "live-workspace",
        }
    )
    return base_result


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise VerificationError("E001", "invalid command-line arguments")


def main(argv: list[str] | None = None) -> int:
    parser = _ArgumentParser(
        description="Independently verify one D0 source-gate receipt."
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
            f"D0 source receipt rejected [{error.code}]: {message}",
            file=sys.stderr,
        )
        return 2
    except (OSError, ValueError):
        print(
            "D0 source receipt rejected [E999]: internal verification failure",
            file=sys.stderr,
        )
        return 3
    print(_canonical_json_bytes(result).decode("ascii"))
    return 0 if result["source_qualified"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
