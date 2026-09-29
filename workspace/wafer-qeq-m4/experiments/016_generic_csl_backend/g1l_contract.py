"""Pure contract for Experiment016 G1-L qualification receipts.

G1-L authenticates the same-host SDK and runtime boundary.  It never compiles
CSL, launches the Fabric Simulator, reads timing data, or grants an executable
capability.  A passing receipt makes the retained D0 observation compile the
next reviewable gate; a separate source decision must still authorize D0.
"""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import PurePosixPath
import re
from typing import Final


RECEIPT_SCHEMA: Final = "waferqeq.experiment016.g1l-qualification-receipt.v1"
RECEIPT_VERSION: Final = 1
QUALIFICATION_CLASS: Final = "same-host-sdk-runtime-qualification"
PASS_STATUS: Final = "qualified-candidate"
FAIL_STATUS: Final = "qualification-failed"
NEXT_GATE: Final = "D0 nonpromotable compiler observation"

G0_PARENT_COMMIT: Final = "a29d94637e2e4cab3c217ad6f28db26f588dde14"
G0_PARENT_TAG: Final = "private-g0-source-v2"
PARENT_G1_SOURCE_COMMIT: Final = "75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33"
PARENT_G1_SOURCE_TAG: Final = "private-g1-exp016-source-v3"
PARENT_G1_SOURCE_TAG_OBJECT: Final = "7fa1b0842d6886ada38cbb14c09da9c647e70dff"
EXPECTED_SOURCE_TAG: Final = "private-g1-exp016-source-v4"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
SOURCE_GATE_CONTRACT_REPOSITORY_PATH: Final = (
    "provenance/g1/exp016-g1-linux-source-gate-v6.json"
)
SOURCE_MANIFEST_REPOSITORY_PATH: Final = (
    "provenance/g1/exp016-g1-source-manifest-v4.jsonl"
)
FROZEN_CONTRACT_REPOSITORY_PATH: Final = (
    "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"
)

EXPECTED_OS_ID: Final = "ubuntu"
EXPECTED_OS_VERSION_ID: Final = "24.04"
EXPECTED_OS_RELEASE_SHA256: Final = (
    "01af466feb100306498c86aa6bad1815e33036019aa34d4362c20f374ea5c829"
)
EXPECTED_ARCHITECTURE: Final = "x86_64"
EXPECTED_HOST_PYTHON: Final = "CPython 3.12.3"
EXPECTED_IN_SIF_PYTHON: Final = "CPython 3.11.8\n"

SDK_DIRECTORY: Final = PurePosixPath("/home/ubuntu/software/cerebras/sdk/cs_sdk")
SDK_SIF_NAME: Final = "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
SDK_SIF_PATH: Final = SDK_DIRECTORY / SDK_SIF_NAME
SDK_SIF_SIZE_BYTES: Final = 3_456_897_024
SDK_SIF_SHA256: Final = (
    "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
)
CSLC_PATH: Final = SDK_DIRECTORY / "cslc"
CSLC_SIZE_BYTES: Final = 413
CSLC_SHA256: Final = "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
CS_PYTHON_PATH: Final = SDK_DIRECTORY / "cs_python"
CS_PYTHON_SIZE_BYTES: Final = 881
CS_PYTHON_SHA256: Final = (
    "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
)
SDK_DEBUG_SHELL_PATH: Final = SDK_DIRECTORY / "sdk_debug_shell"
SDK_DEBUG_SHELL_SIZE_BYTES: Final = 2_054
SDK_DEBUG_SHELL_SHA256: Final = (
    "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
)
APPTAINER_PATH: Final = PurePosixPath("/usr/bin/apptainer")
APPTAINER_VERSION_STDOUT: Final = b"1.5.1\n"
APPTAINER_BUILDCFG_STDOUT_SHA256: Final = (
    "445f295046cc3f2f9f2bff4a11b0510cc1278c419fb9b26951d2457c99394071"
)
APPTAINER_SIZE_BYTES: Final = 47_876_784
APPTAINER_SHA256: Final = (
    "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"
)
VERSION_PROBE_INTERPRETER_PATH: Final = PurePosixPath("/usr/bin/dash")
VERSION_PROBE_INTERPRETER_SIZE_BYTES: Final = 129_784
VERSION_PROBE_INTERPRETER_SHA256: Final = (
    "86d31f6fb799e91fa21bad341484564510ca287703a16e9e46c53338776f4f42"
)
CSLC_DRIVER_INTERNAL_PATH: Final = PurePosixPath(
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver"
)
IN_SIF_PYTHON_PATH: Final = PurePosixPath("/python/python-x86_64/bin/python")
IN_SIF_PYTHON_RESOLVED_PATH: Final = PurePosixPath(
    "/cb/toolchains/buildroot/buildroot-all/main/202601080020-115-9c2a6e07/"
    "monolith/rootfs-x86_64/usr/bin/python3.11"
)
IN_SIF_PYTHON_SIZE_BYTES: Final = 28_448
IN_SIF_PYTHON_SHA256: Final = (
    "39803b35bcbcc580b50c12f32341a4fd61f0c389fa071f00a04c53d4f68773f7"
)
IN_SIF_PYTHON_MODE_OCTAL: Final = "755"
CSLC_DRIVER_SIZE_BYTES: Final = 117_616
CSLC_DRIVER_SHA256: Final = (
    "2e9df78a57195087745d02dd4df6ca8880976fa4634ed23ad358544643312e35"
)
CSLC_DRIVER_MODE_OCTAL: Final = "755"
EXPECTED_CSLC_VERSION_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"

ENDPOINT_ENVIRONMENT_KEYS: Final = ("CMADDR", "CS_IP_ADDR")
ENDPOINT_ENVIRONMENT_PREFIXES: Final = (
    "APPTAINERENV_CMADDR",
    "APPTAINERENV_CS_IP_ADDR",
    "SINGULARITYENV_CMADDR",
    "SINGULARITYENV_CS_IP_ADDR",
)

EXPECTED_DEPENDENCIES: Final = {
    "iniconfig": "2.3.0",
    "numpy": "2.4.6",
    "packaging": "26.2",
    "pluggy": "1.6.0",
    "pygments": "2.20.0",
    "pytest": "9.1.1",
    "ruff": "0.16.0",
    "scipy": "1.17.1",
}

AUTHORIZATION_FALSE: Final = {
    "compile_promotion": False,
    "compiler_observation": False,
    "performance_claim": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "wse_launch": False,
}

VERSION_PROBE_REPOSITORY_PATH: Final = "tools/exp016_cslc_version_probe_v1"
VERSION_PROBE_SIZE_BYTES: Final = 456
VERSION_PROBE_SHA256: Final = (
    "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"
)
PROBE_ORDER: Final = (
    "apptainer-version",
    "apptainer-buildcfg",
    "cslc-driver-hash",
    "cslc-driver-stat",
    "cslc-driver-version",
    "in-sif-python-hash",
    "in-sif-python-stat",
    "in-sif-python-resolve",
    "in-sif-python-identity",
)
MAX_RETAINED_STREAM_CAPTURE_BYTES: Final = 1_048_576
MAX_RETAINED_STREAM_TOTAL_BYTES: Final = 16_777_216
PROCESS_MONITOR_INTERVAL_MILLISECONDS: Final = 50
MAX_PROCESS_CENSUS_ROWS: Final = 4_096
MAX_MONITOR_ANOMALIES: Final = 128

_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX40 = re.compile(r"[0-9a-f]{40}")
_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z")
_RUN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


class G1LContractError(ValueError):
    """A receipt is malformed, noncanonical, or does not satisfy G1-L."""


def canonical_json_bytes(value: object) -> bytes:
    """Encode canonical ASCII JSON without a trailing newline."""

    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise G1LContractError(f"duplicate JSON field {key!r}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise G1LContractError(f"non-finite JSON value {value!r}")


def load_receipt_bytes(payload: bytes) -> dict[str, object]:
    """Load one strict canonical receipt and validate its complete contract."""

    try:
        text = payload.decode("ascii")
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as error:
        raise G1LContractError("receipt is not strict ASCII JSON") from error
    if not isinstance(value, dict):
        raise G1LContractError("receipt root is not an object")
    if payload != canonical_json_bytes(value) + b"\n":
        raise G1LContractError("receipt is not canonical ASCII JSON plus one newline")
    validate_receipt(value)
    return value


def _require_object(value: object, context: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise G1LContractError(f"{context} is not an object")
    return value


def _require_list(value: object, context: str) -> list[object]:
    if not isinstance(value, list):
        raise G1LContractError(f"{context} is not an array")
    return value


def _require_exact_keys(
    value: dict[str, object],
    expected: set[str],
    context: str,
) -> None:
    if set(value) != expected:
        raise G1LContractError(f"{context} fields differ")


def _require_text(value: object, context: str) -> str:
    if not isinstance(value, str):
        raise G1LContractError(f"{context} is not text")
    return value


def _require_bool(value: object, context: str) -> bool:
    if type(value) is not bool:
        raise G1LContractError(f"{context} is not Boolean")
    return value


def _require_int(value: object, context: str, *, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise G1LContractError(f"{context} is not an integer >= {minimum}")
    return value


def _require_hex(
    value: object,
    context: str,
    *,
    pattern: re.Pattern[str] = _HEX64,
) -> str:
    text = _require_text(value, context)
    if pattern.fullmatch(text) is None:
        raise G1LContractError(f"{context} is not a lowercase hex digest")
    return text


def _validate_file_identity(
    raw: object,
    context: str,
    *,
    expected_path: PurePosixPath | None = None,
    expected_size: int | None = None,
    expected_sha256: str | None = None,
) -> dict[str, object]:
    value = _require_object(raw, context)
    _require_exact_keys(
        value,
        {
            "ctime_ns",
            "device",
            "gid",
            "inode",
            "mode_octal",
            "mtime_ns",
            "nlink",
            "path",
            "resolved_path",
            "sha256",
            "size_bytes",
            "stable",
            "uid",
        },
        context,
    )
    path = _require_text(value["path"], f"{context}.path")
    resolved = _require_text(
        value["resolved_path"],
        f"{context}.resolved_path",
    )
    if expected_path is not None and path != str(expected_path):
        raise G1LContractError(f"{context}.path differs")
    if not PurePosixPath(path).is_absolute():
        raise G1LContractError(f"{context}.path is not absolute")
    if not PurePosixPath(resolved).is_absolute():
        raise G1LContractError(f"{context}.resolved_path is not absolute")
    for name in (
        "ctime_ns",
        "device",
        "gid",
        "inode",
        "mtime_ns",
        "nlink",
        "size_bytes",
        "uid",
    ):
        _require_int(value[name], f"{context}.{name}")
    if value["nlink"] < 1:
        raise G1LContractError(f"{context}.nlink is invalid")
    mode_octal = _require_text(value["mode_octal"], f"{context}.mode_octal")
    if re.fullmatch(r"0[0-7]{3}", mode_octal) is None:
        raise G1LContractError(f"{context}.mode_octal is invalid")
    if int(mode_octal, 8) & 0o022:
        raise G1LContractError(f"{context} is group/other writable")
    digest = _require_hex(value["sha256"], f"{context}.sha256")
    if _require_bool(value["stable"], f"{context}.stable") is not True:
        raise G1LContractError(f"{context} was not stable while observed")
    if expected_size is not None and value["size_bytes"] != expected_size:
        raise G1LContractError(f"{context}.size_bytes differs")
    if expected_sha256 is not None and digest != expected_sha256:
        raise G1LContractError(f"{context}.sha256 differs")
    return value


def _decode_stream(raw: object, context: str) -> bytes:
    value = _require_object(raw, context)
    _require_exact_keys(
        value,
        {
            "captured_base64",
            "captured_bytes",
            "sha256",
            "total_bytes",
            "truncated",
        },
        context,
    )
    encoded = _require_text(value["captured_base64"], f"{context}.captured_base64")
    try:
        payload = base64.b64decode(encoded, validate=True)
    except ValueError as error:
        raise G1LContractError(f"{context} has invalid base64") from error
    if _require_int(value["captured_bytes"], f"{context}.captured_bytes") != len(
        payload
    ):
        raise G1LContractError(f"{context}.captured_bytes differs")
    total = _require_int(value["total_bytes"], f"{context}.total_bytes")
    truncated = _require_bool(value["truncated"], f"{context}.truncated")
    if total != len(payload) or truncated:
        raise G1LContractError(f"{context} is incomplete or truncated")
    if (
        _require_hex(value["sha256"], f"{context}.sha256")
        != hashlib.sha256(payload).hexdigest()
    ):
        raise G1LContractError(f"{context}.sha256 differs")
    return payload


def _validate_process(
    raw: object,
    context: str,
    *,
    expected_argv: list[str] | None = None,
    expected_cwd: str | None = None,
    expected_environment_sha256: str | None = None,
    expected_executable: str | None = None,
    earliest_utc: str | None = None,
    latest_utc: str | None = None,
    expected_stdout: bytes | None = None,
    expected_stderr: bytes = b"",
) -> dict[str, object]:
    value = _require_object(raw, context)
    _require_exact_keys(
        value,
        {
            "argv",
            "capture_complete",
            "cwd",
            "duration_ns",
            "ended_utc",
            "environment_sha256",
            "executable",
            "exit_status",
            "group_termination_attempted",
            "group_termination_result",
            "interruption_signal",
            "output_limit_exceeded",
            "started_utc",
            "stderr",
            "stdout",
            "timed_out",
        },
        context,
    )
    argv_raw = _require_list(value["argv"], f"{context}.argv")
    if not all(isinstance(item, str) for item in argv_raw):
        raise G1LContractError(f"{context}.argv contains non-text")
    argv = list(argv_raw)
    executable = _require_text(value["executable"], f"{context}.executable")
    cwd = _require_text(value["cwd"], f"{context}.cwd")
    environment_sha256 = _require_hex(
        value["environment_sha256"],
        f"{context}.environment_sha256",
    )
    _require_int(value["duration_ns"], f"{context}.duration_ns")
    for name in ("started_utc", "ended_utc"):
        if _UTC.fullmatch(_require_text(value[name], f"{context}.{name}")) is None:
            raise G1LContractError(f"{context}.{name} is not canonical UTC")
    if value["started_utc"] > value["ended_utc"]:
        raise G1LContractError(f"{context} timestamps are reversed")
    if earliest_utc is not None and value["started_utc"] < earliest_utc:
        raise G1LContractError(f"{context} starts before its attempt")
    if latest_utc is not None and value["ended_utc"] > latest_utc:
        raise G1LContractError(f"{context} ends after its attempt")
    if value["exit_status"] != 0:
        raise G1LContractError(f"{context}.exit_status is not zero")
    if (
        _require_bool(value["capture_complete"], f"{context}.capture_complete")
        is not True
    ):
        raise G1LContractError(f"{context} capture is incomplete")
    if _require_bool(value["timed_out"], f"{context}.timed_out"):
        raise G1LContractError(f"{context} timed out")
    if _require_bool(
        value["output_limit_exceeded"],
        f"{context}.output_limit_exceeded",
    ):
        raise G1LContractError(f"{context} exceeded its output bound")
    if _require_bool(
        value["group_termination_attempted"],
        f"{context}.group_termination_attempted",
    ):
        raise G1LContractError(f"{context} required forced cleanup")
    if value["group_termination_result"] != "not-needed":
        raise G1LContractError(f"{context} cleanup result differs")
    if value["interruption_signal"] is not None:
        raise G1LContractError(f"{context} was interrupted")
    stdout = _decode_stream(value["stdout"], f"{context}.stdout")
    stderr = _decode_stream(value["stderr"], f"{context}.stderr")
    if expected_argv is not None and argv != expected_argv:
        raise G1LContractError(f"{context}.argv differs")
    if expected_cwd is not None and cwd != expected_cwd:
        raise G1LContractError(f"{context}.cwd differs")
    if (
        expected_environment_sha256 is not None
        and environment_sha256 != expected_environment_sha256
    ):
        raise G1LContractError(f"{context}.environment_sha256 differs")
    if expected_executable is not None and executable != expected_executable:
        raise G1LContractError(f"{context}.executable differs")
    if expected_stdout is not None and stdout != expected_stdout:
        raise G1LContractError(f"{context}.stdout differs")
    if stderr != expected_stderr:
        raise G1LContractError(f"{context}.stderr differs")
    return value


def _validate_retained_stream(raw: object, context: str) -> None:
    value = _require_object(raw, context)
    _require_exact_keys(
        value,
        {
            "captured_base64",
            "captured_bytes",
            "sha256",
            "total_bytes",
            "truncated",
        },
        context,
    )
    encoded = _require_text(
        value["captured_base64"],
        f"{context}.captured_base64",
    )
    try:
        payload = base64.b64decode(encoded, validate=True)
    except ValueError as error:
        raise G1LContractError(f"{context} has invalid base64") from error
    captured = _require_int(
        value["captured_bytes"],
        f"{context}.captured_bytes",
    )
    total = _require_int(value["total_bytes"], f"{context}.total_bytes")
    truncated = _require_bool(value["truncated"], f"{context}.truncated")
    digest = _require_hex(value["sha256"], f"{context}.sha256")
    if (
        captured != len(payload)
        or captured > MAX_RETAINED_STREAM_CAPTURE_BYTES
        or total < captured
        or total > MAX_RETAINED_STREAM_TOTAL_BYTES
        or truncated is not (total > captured)
    ):
        raise G1LContractError(f"{context} retained stream bounds differ")
    if not truncated and digest != hashlib.sha256(payload).hexdigest():
        raise G1LContractError(f"{context}.sha256 differs")


def _validate_retained_process(
    raw: object,
    context: str,
    *,
    campaign_root: str,
    environment_sha256: str,
    earliest_utc: str,
    latest_utc: str,
) -> None:
    value = _require_object(raw, context)
    _require_exact_keys(
        value,
        {
            "argv",
            "capture_complete",
            "cwd",
            "duration_ns",
            "ended_utc",
            "environment_sha256",
            "executable",
            "exit_status",
            "group_termination_attempted",
            "group_termination_result",
            "interruption_signal",
            "output_limit_exceeded",
            "started_utc",
            "stderr",
            "stdout",
            "timed_out",
        },
        context,
    )
    argv = _require_list(value["argv"], f"{context}.argv")
    if not argv or not all(isinstance(item, str) and item for item in argv):
        raise G1LContractError(f"{context}.argv is invalid")
    if value["cwd"] != campaign_root:
        raise G1LContractError(f"{context}.cwd differs")
    executable = _require_text(value["executable"], f"{context}.executable")
    if not PurePosixPath(executable).is_absolute():
        raise G1LContractError(f"{context}.executable is not absolute")
    if value["environment_sha256"] != environment_sha256:
        raise G1LContractError(f"{context}.environment_sha256 differs")
    _require_int(value["duration_ns"], f"{context}.duration_ns")
    for name in ("started_utc", "ended_utc"):
        timestamp = _require_text(value[name], f"{context}.{name}")
        if _UTC.fullmatch(timestamp) is None:
            raise G1LContractError(f"{context}.{name} is not canonical UTC")
    if (
        value["started_utc"] > value["ended_utc"]
        or value["started_utc"] < earliest_utc
        or value["ended_utc"] > latest_utc
    ):
        raise G1LContractError(f"{context} timestamps escape the attempt")
    if value["exit_status"] is not None:
        if type(value["exit_status"]) is not int:
            raise G1LContractError(f"{context}.exit_status is not an integer")
    for name in (
        "capture_complete",
        "group_termination_attempted",
        "output_limit_exceeded",
        "timed_out",
    ):
        _require_bool(value[name], f"{context}.{name}")
    _require_text(
        value["group_termination_result"],
        f"{context}.group_termination_result",
    )
    interruption_signal = value["interruption_signal"]
    if interruption_signal is not None and (
        type(interruption_signal) is not int or interruption_signal not in {2, 15}
    ):
        raise G1LContractError(f"{context}.interruption_signal is invalid")
    _validate_retained_stream(value["stdout"], f"{context}.stdout")
    _validate_retained_stream(value["stderr"], f"{context}.stderr")


def _validate_census(raw: object, context: str) -> None:
    rows = _require_list(raw, context)
    if len(rows) > MAX_PROCESS_CENSUS_ROWS:
        raise G1LContractError(f"{context} exceeds its row bound")
    seen: set[int] = set()
    ordering: list[tuple[int, int]] = []
    for index, raw_row in enumerate(rows):
        row_context = f"{context}[{index}]"
        row = _require_object(raw_row, row_context)
        _require_exact_keys(
            row,
            {"cgroup", "comm", "gid", "pid", "ppid", "start_ticks", "uid"},
            row_context,
        )
        pid = _require_int(row["pid"], f"{row_context}.pid", minimum=1)
        if pid in seen:
            raise G1LContractError(f"{context} repeats a PID")
        seen.add(pid)
        _require_int(row["ppid"], f"{row_context}.ppid")
        _require_int(row["uid"], f"{row_context}.uid")
        _require_int(row["gid"], f"{row_context}.gid")
        _require_int(row["start_ticks"], f"{row_context}.start_ticks")
        _require_text(row["cgroup"], f"{row_context}.cgroup")
        _require_text(row["comm"], f"{row_context}.comm")
        ordering.append((pid, int(row["start_ticks"])))
    if ordering != sorted(ordering):
        raise G1LContractError(f"{context} is not canonically ordered")


def _validate_process_monitor(
    raw: object,
    context: str,
    *,
    earliest_utc: str,
    latest_utc: str,
) -> None:
    value = _require_object(raw, context)
    _require_exact_keys(
        value,
        {
            "ended_utc",
            "interval_milliseconds",
            "read_errors",
            "sample_count",
            "started_utc",
            "thread_terminated",
            "unexpected",
            "unexpected_overflow",
        },
        context,
    )
    for name in ("started_utc", "ended_utc"):
        timestamp = _require_text(value[name], f"{context}.{name}")
        if _UTC.fullmatch(timestamp) is None:
            raise G1LContractError(f"{context}.{name} is not canonical UTC")
    if (
        value["started_utc"] < earliest_utc
        or value["started_utc"] > value["ended_utc"]
        or value["ended_utc"] > latest_utc
    ):
        raise G1LContractError(f"{context} timestamps escape the attempt")
    if (
        _require_int(
            value["interval_milliseconds"],
            f"{context}.interval_milliseconds",
            minimum=1,
        )
        != PROCESS_MONITOR_INTERVAL_MILLISECONDS
    ):
        raise G1LContractError(f"{context} interval differs")
    _require_int(
        value["sample_count"],
        f"{context}.sample_count",
        minimum=1,
    )
    errors = _require_list(value["read_errors"], f"{context}.read_errors")
    if len(errors) > MAX_MONITOR_ANOMALIES or not all(
        isinstance(item, str) and 0 < len(item) <= 1024 for item in errors
    ):
        raise G1LContractError(f"{context}.read_errors is invalid")
    _validate_census(value["unexpected"], f"{context}.unexpected")
    if (
        _require_bool(
            value["thread_terminated"],
            f"{context}.thread_terminated",
        )
        is not True
        or _require_bool(
            value["unexpected_overflow"],
            f"{context}.unexpected_overflow",
        )
        is not False
        or errors
        or value["unexpected"] != []
    ):
        raise G1LContractError(f"{context} did not demonstrate exclusivity")


def _validate_pass(
    value: dict[str, object],
    *,
    campaign_root: str,
    attempt_started_utc: str,
    attempt_ended_utc: str,
) -> None:
    literal_environment = {
        "APPTAINER_CACHEDIR": f"{campaign_root}/apptainer-cache",
        "APPTAINER_TMPDIR": f"{campaign_root}/apptainer-tmp",
        "HOME": f"{campaign_root}/home",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "TZ": "UTC",
    }
    environment_sha256 = hashlib.sha256(
        canonical_json_bytes(literal_environment)
    ).hexdigest()

    def validate_process(
        raw: object,
        context: str,
        **expectations: object,
    ) -> dict[str, object]:
        return _validate_process(
            raw,
            context,
            expected_cwd=campaign_root,
            expected_environment_sha256=environment_sha256,
            earliest_utc=attempt_started_utc,
            latest_utc=attempt_ended_utc,
            **expectations,
        )

    source = _require_object(value["source"], "source")
    _require_exact_keys(
        source,
        {
            "clean",
            "exact_tags",
            "g0_is_ancestor",
            "g0_parent_commit",
            "g0_parent_tag",
            "g1l_contract_manifest_record",
            "head",
            "origin",
            "parent_g1_is_ancestor",
            "parent_g1_source_commit",
            "parent_g1_source_tag",
            "parent_g1_source_tag_object",
            "repository_root",
            "requested_source_tag",
            "source_gate_contract_path",
            "source_gate_contract_sha256",
            "source_gate_receipt_sha256",
            "source_gate_status",
            "source_manifest_entry_count",
            "source_manifest_path",
            "source_manifest_records_sha256",
            "source_manifest_sha256",
            "source_manifest_size_bytes",
            "source_manifest_workspace_equal",
            "source_tag_object",
            "source_tag_points_to_head",
            "tree",
        },
        "source",
    )
    if _require_bool(source["clean"], "source.clean") is not True:
        raise G1LContractError("source is dirty")
    if _require_bool(source["g0_is_ancestor"], "source.g0_is_ancestor") is not True:
        raise G1LContractError("G0 is not an ancestor")
    if source["g0_parent_commit"] != G0_PARENT_COMMIT:
        raise G1LContractError("G0 parent commit differs")
    if source["g0_parent_tag"] != G0_PARENT_TAG:
        raise G1LContractError("G0 parent tag differs")
    frozen_contract_record = _require_object(
        source["g1l_contract_manifest_record"],
        "source.g1l_contract_manifest_record",
    )
    _require_exact_keys(
        frozen_contract_record,
        {"mode", "path", "sha256", "size_bytes"},
        "source.g1l_contract_manifest_record",
    )
    contract = _require_object(value["contract"], "contract")
    if (
        frozen_contract_record["mode"] != "100644"
        or frozen_contract_record["path"] != FROZEN_CONTRACT_REPOSITORY_PATH
        or frozen_contract_record["sha256"] != contract["sha256"]
        or frozen_contract_record["size_bytes"] != contract["size_bytes"]
    ):
        raise G1LContractError("G1-S manifest binding to the G1-L contract differs")
    head = _require_hex(source["head"], "source.head", pattern=_HEX40)
    _require_hex(source["tree"], "source.tree", pattern=_HEX40)
    _require_hex(
        source["source_tag_object"],
        "source.source_tag_object",
        pattern=_HEX40,
    )
    if source["origin"] != EXPECTED_ORIGIN:
        raise G1LContractError("source origin differs")
    if (
        source["parent_g1_is_ancestor"] is not True
        or source["parent_g1_source_commit"] != PARENT_G1_SOURCE_COMMIT
        or source["parent_g1_source_tag"] != PARENT_G1_SOURCE_TAG
        or source["parent_g1_source_tag_object"] != PARENT_G1_SOURCE_TAG_OBJECT
    ):
        raise G1LContractError("parent G1-S custody differs")
    tag = _require_text(source["requested_source_tag"], "source.requested_source_tag")
    if tag != EXPECTED_SOURCE_TAG:
        raise G1LContractError("source tag differs")
    if (
        _require_bool(
            source["source_tag_points_to_head"],
            "source.source_tag_points_to_head",
        )
        is not True
    ):
        raise G1LContractError("source tag does not point to HEAD")
    exact_tags = _require_list(source["exact_tags"], "source.exact_tags")
    if exact_tags != [tag]:
        raise G1LContractError("source exact-tag set differs")
    repository_root = _require_text(
        source["repository_root"],
        "source.repository_root",
    )
    if not PurePosixPath(repository_root).is_absolute():
        raise G1LContractError("source.repository_root is not absolute")
    if contract["resolved_path"] != (
        f"{repository_root}/{FROZEN_CONTRACT_REPOSITORY_PATH}"
    ):
        raise G1LContractError("frozen contract resolved path differs")
    if (
        source["source_gate_status"] != "qualified"
        or source["source_gate_contract_path"] != SOURCE_GATE_CONTRACT_REPOSITORY_PATH
        or source["source_manifest_path"] != SOURCE_MANIFEST_REPOSITORY_PATH
        or source["source_manifest_workspace_equal"] is not True
    ):
        raise G1LContractError("fresh G1-S source binding differs")
    for name in (
        "source_gate_contract_sha256",
        "source_gate_receipt_sha256",
        "source_manifest_records_sha256",
        "source_manifest_sha256",
    ):
        _require_hex(source[name], f"source.{name}")
    _require_int(
        source["source_manifest_entry_count"],
        "source.source_manifest_entry_count",
        minimum=1,
    )
    _require_int(
        source["source_manifest_size_bytes"],
        "source.source_manifest_size_bytes",
        minimum=1,
    )

    host = _require_object(value["host"], "host")
    _require_exact_keys(
        host,
        {
            "architecture",
            "hostname",
            "os_id",
            "os_release_sha256",
            "os_version_id",
            "python",
            "python_executable",
            "uid",
        },
        "host",
    )
    if host["architecture"] != EXPECTED_ARCHITECTURE:
        raise G1LContractError("host architecture differs")
    if host["os_id"] != EXPECTED_OS_ID:
        raise G1LContractError("host OS differs")
    if host["os_version_id"] != EXPECTED_OS_VERSION_ID:
        raise G1LContractError("host OS version differs")
    if host["os_release_sha256"] != EXPECTED_OS_RELEASE_SHA256:
        raise G1LContractError("host OS-release digest differs")
    if host["python"] != EXPECTED_HOST_PYTHON:
        raise G1LContractError("host Python differs")
    _require_text(host["hostname"], "host.hostname")
    _require_text(host["python_executable"], "host.python_executable")
    _require_int(host["uid"], "host.uid")

    exclusivity = _require_object(value["exclusivity"], "exclusivity")
    _require_exact_keys(
        exclusivity,
        {
            "cleanup_verified",
            "lock_acquired",
            "lock_path",
            "monitor",
            "post_census",
            "pre_census",
            "unexpected_post",
            "unexpected_pre",
        },
        "exclusivity",
    )
    if (
        _require_bool(exclusivity["lock_acquired"], "exclusivity.lock_acquired")
        is not True
    ):
        raise G1LContractError("exclusive lock was not acquired")
    if (
        _require_bool(
            exclusivity["cleanup_verified"],
            "exclusivity.cleanup_verified",
        )
        is not True
    ):
        raise G1LContractError("cleanup was not verified")
    _require_text(exclusivity["lock_path"], "exclusivity.lock_path")
    expected_lock_path = str(
        PurePosixPath(campaign_root).parent / "compiler-simulator.lock"
    )
    if exclusivity["lock_path"] != expected_lock_path:
        raise G1LContractError("exclusive lock path differs")
    _validate_census(exclusivity["pre_census"], "exclusivity.pre_census")
    _validate_census(exclusivity["post_census"], "exclusivity.post_census")
    _validate_process_monitor(
        exclusivity["monitor"],
        "exclusivity.monitor",
        earliest_utc=attempt_started_utc,
        latest_utc=attempt_ended_utc,
    )
    if exclusivity["unexpected_pre"] != []:
        raise G1LContractError("unexpected pre-existing process detected")
    if exclusivity["unexpected_post"] != []:
        raise G1LContractError("unexpected post-run process detected")

    network = _require_object(value["network"], "network")
    _require_exact_keys(
        network,
        {
            "endpoint_aliases_present",
            "endpoint_keys_present",
            "post",
            "pre",
        },
        "network",
    )
    if network["endpoint_keys_present"] != []:
        raise G1LContractError("forbidden endpoint environment key is present")
    if network["endpoint_aliases_present"] != []:
        raise G1LContractError("forbidden endpoint environment alias is present")
    for phase in ("pre", "post"):
        records = _require_object(network[phase], f"network.{phase}")
        if set(records) != {
            "ipv4_route",
            "ipv6_route",
            "net_dev",
            "resolv_conf",
        }:
            raise G1LContractError(f"network.{phase} fields differ")
        for name, record in records.items():
            item = _require_object(record, f"network.{phase}.{name}")
            _require_exact_keys(
                item,
                {"path", "resolved_path", "sha256", "size_bytes"},
                f"network.{phase}.{name}",
            )
            _require_text(item["path"], f"network.{phase}.{name}.path")
            _require_text(
                item["resolved_path"],
                f"network.{phase}.{name}.resolved_path",
            )
            _require_hex(item["sha256"], f"network.{phase}.{name}.sha256")
            _require_int(
                item["size_bytes"],
                f"network.{phase}.{name}.size_bytes",
            )
            if name != "resolv_conf" and item["size_bytes"] <= 0:
                raise G1LContractError(f"network.{phase}.{name} snapshot is empty")

    dependencies = _require_object(value["dependencies"], "dependencies")
    _require_exact_keys(
        dependencies,
        {"installed_versions", "lock_files"},
        "dependencies",
    )
    if dependencies["installed_versions"] != EXPECTED_DEPENDENCIES:
        raise G1LContractError("installed dependency versions differ")
    locks = _require_list(dependencies["lock_files"], "dependencies.lock_files")
    if len(locks) != 2:
        raise G1LContractError("dependency lock-file count differs")
    expected_lock_paths = {
        "requirements/linux-py312-dev-formal.txt",
        "requirements/linux-py312-runtime-constraints.txt",
    }
    observed_lock_paths: set[str] = set()
    for index, raw_lock in enumerate(locks):
        lock = _require_object(raw_lock, f"dependencies.lock_files[{index}]")
        _require_exact_keys(
            lock,
            {"path", "sha256", "size_bytes"},
            f"dependencies.lock_files[{index}]",
        )
        observed_lock_paths.add(
            _require_text(
                lock["path"],
                f"dependencies.lock_files[{index}].path",
            )
        )
        _require_hex(
            lock["sha256"],
            f"dependencies.lock_files[{index}].sha256",
        )
        _require_int(
            lock["size_bytes"],
            f"dependencies.lock_files[{index}].size_bytes",
        )
    if observed_lock_paths != expected_lock_paths:
        raise G1LContractError("dependency lock-file paths differ")

    tcb = _require_object(value["external_tcb"], "external_tcb")
    _require_exact_keys(
        tcb,
        {
            "apptainer",
            "cs_python",
            "cslc",
            "in_sif",
            "sdk_debug_shell",
            "sdk_directory",
            "sdk_sif",
            "version_probe",
            "version_probe_interpreter",
            "version_probe_process",
        },
        "external_tcb",
    )
    sdk_directory = _require_object(tcb["sdk_directory"], "external_tcb.sdk_directory")
    _require_exact_keys(
        sdk_directory,
        {"path", "sif_candidates"},
        "external_tcb.sdk_directory",
    )
    if sdk_directory["path"] != str(SDK_DIRECTORY):
        raise G1LContractError("SDK directory differs")
    if sdk_directory["sif_candidates"] != [SDK_SIF_NAME]:
        raise G1LContractError("SDK directory does not contain one exact SIF")
    sif = _validate_file_identity(
        tcb["sdk_sif"],
        "external_tcb.sdk_sif",
        expected_path=SDK_SIF_PATH,
        expected_size=SDK_SIF_SIZE_BYTES,
        expected_sha256=SDK_SIF_SHA256,
    )
    cslc = _validate_file_identity(
        tcb["cslc"],
        "external_tcb.cslc",
        expected_path=CSLC_PATH,
        expected_size=CSLC_SIZE_BYTES,
        expected_sha256=CSLC_SHA256,
    )
    _validate_file_identity(
        tcb["cs_python"],
        "external_tcb.cs_python",
        expected_path=CS_PYTHON_PATH,
        expected_size=CS_PYTHON_SIZE_BYTES,
        expected_sha256=CS_PYTHON_SHA256,
    )
    _validate_file_identity(
        tcb["sdk_debug_shell"],
        "external_tcb.sdk_debug_shell",
        expected_path=SDK_DEBUG_SHELL_PATH,
        expected_size=SDK_DEBUG_SHELL_SIZE_BYTES,
        expected_sha256=SDK_DEBUG_SHELL_SHA256,
    )
    probe = _validate_file_identity(
        tcb["version_probe"],
        "external_tcb.version_probe",
        expected_path=(PurePosixPath(repository_root) / VERSION_PROBE_REPOSITORY_PATH),
        expected_sha256=VERSION_PROBE_SHA256,
        expected_size=VERSION_PROBE_SIZE_BYTES,
    )
    if (probe["device"], probe["inode"]) == (cslc["device"], cslc["inode"]):
        raise G1LContractError("version probe and cslc are the same file")
    _validate_file_identity(
        tcb["version_probe_interpreter"],
        "external_tcb.version_probe_interpreter",
        expected_path=VERSION_PROBE_INTERPRETER_PATH,
        expected_size=VERSION_PROBE_INTERPRETER_SIZE_BYTES,
        expected_sha256=VERSION_PROBE_INTERPRETER_SHA256,
    )
    version_probe_process = validate_process(
        tcb["version_probe_process"],
        "external_tcb.version_probe_process",
        expected_argv=["cslc-version-probe", "--version"],
        expected_executable=probe["resolved_path"],
        expected_stdout=EXPECTED_CSLC_VERSION_STDOUT,
    )

    apptainer = _require_object(tcb["apptainer"], "external_tcb.apptainer")
    _require_exact_keys(
        apptainer,
        {
            "buildcfg_process",
            "config_files",
            "dynamic_libraries",
            "executable",
            "helper_files",
            "version_process",
        },
        "external_tcb.apptainer",
    )
    apptainer_executable = _validate_file_identity(
        apptainer["executable"],
        "external_tcb.apptainer.executable",
        expected_path=APPTAINER_PATH,
        expected_size=APPTAINER_SIZE_BYTES,
        expected_sha256=APPTAINER_SHA256,
    )
    apptainer_version_process = validate_process(
        apptainer["version_process"],
        "external_tcb.apptainer.version_process",
        expected_argv=["apptainer", "version"],
        expected_executable=apptainer_executable["resolved_path"],
        expected_stdout=APPTAINER_VERSION_STDOUT,
    )
    apptainer_buildcfg_process = validate_process(
        apptainer["buildcfg_process"],
        "external_tcb.apptainer.buildcfg_process",
        expected_argv=["apptainer", "buildcfg"],
        expected_executable=apptainer_executable["resolved_path"],
    )
    if (
        apptainer_buildcfg_process["stdout"]["sha256"]
        != APPTAINER_BUILDCFG_STDOUT_SHA256
    ):
        raise G1LContractError("Apptainer buildcfg output digest differs")
    for name in ("config_files", "helper_files", "dynamic_libraries"):
        files = _require_list(
            apptainer[name],
            f"external_tcb.apptainer.{name}",
        )
        if not files:
            raise G1LContractError(f"external_tcb.apptainer.{name} is empty")
        paths: list[str] = []
        for index, raw_file in enumerate(files):
            identity = _validate_file_identity(
                raw_file,
                f"external_tcb.apptainer.{name}[{index}]",
            )
            paths.append(str(identity["path"]))
        if paths != sorted(set(paths)):
            raise G1LContractError(
                f"external_tcb.apptainer.{name} is not unique and sorted"
            )
    config_paths = {
        item["path"] for item in apptainer["config_files"] if isinstance(item, dict)
    }
    if "/etc/apptainer/apptainer.conf" not in config_paths:
        raise G1LContractError("Apptainer configuration closure is incomplete")

    in_sif = _require_object(tcb["in_sif"], "external_tcb.in_sif")
    _require_exact_keys(
        in_sif,
        {
            "driver_hash_process",
            "driver_path",
            "driver_sha256",
            "driver_size_bytes",
            "driver_stat_process",
            "python_hash_process",
            "python_path",
            "python_resolve_process",
            "python_resolved_path",
            "python_sha256",
            "python_size_bytes",
            "python_stat_process",
            "python_version_process",
        },
        "external_tcb.in_sif",
    )
    if in_sif["driver_path"] != str(CSLC_DRIVER_INTERNAL_PATH):
        raise G1LContractError("in-SIF cslc-driver path differs")
    if (
        _require_int(
            in_sif["driver_size_bytes"],
            "external_tcb.in_sif.driver_size_bytes",
        )
        != CSLC_DRIVER_SIZE_BYTES
    ):
        raise G1LContractError("in-SIF cslc-driver size differs")
    driver_sha = _require_hex(
        in_sif["driver_sha256"],
        "external_tcb.in_sif.driver_sha256",
    )
    driver_hash_process = validate_process(
        in_sif["driver_hash_process"],
        "external_tcb.in_sif.driver_hash_process",
        expected_argv=[
            "apptainer",
            "exec",
            "--cleanenv",
            str(SDK_SIF_PATH),
            "/usr/bin/sha256sum",
            str(CSLC_DRIVER_INTERNAL_PATH),
        ],
        expected_executable=str(APPTAINER_PATH),
        expected_stdout=(f"{CSLC_DRIVER_SHA256}  {CSLC_DRIVER_INTERNAL_PATH}\n").encode(
            "ascii"
        ),
    )
    driver_hash_stdout = _decode_stream(
        driver_hash_process["stdout"],
        "external_tcb.in_sif.driver_hash_process.stdout",
    )
    if driver_hash_stdout != (
        f"{driver_sha}  {CSLC_DRIVER_INTERNAL_PATH}\n".encode("ascii")
    ):
        raise G1LContractError("in-SIF cslc-driver hash stdout differs")
    if driver_sha != CSLC_DRIVER_SHA256:
        raise G1LContractError("in-SIF cslc-driver digest differs")
    driver_stat_process = validate_process(
        in_sif["driver_stat_process"],
        "external_tcb.in_sif.driver_stat_process",
        expected_argv=[
            "apptainer",
            "exec",
            "--cleanenv",
            str(SDK_SIF_PATH),
            "/usr/bin/stat",
            "-Lc",
            "%s %a",
            str(CSLC_DRIVER_INTERNAL_PATH),
        ],
        expected_executable=str(APPTAINER_PATH),
        expected_stdout=(f"{CSLC_DRIVER_SIZE_BYTES} {CSLC_DRIVER_MODE_OCTAL}\n").encode(
            "ascii"
        ),
    )
    if in_sif["python_path"] != str(IN_SIF_PYTHON_PATH):
        raise G1LContractError("in-SIF Python path differs")
    if in_sif["python_resolved_path"] != str(IN_SIF_PYTHON_RESOLVED_PATH):
        raise G1LContractError("in-SIF Python resolved path differs")
    if (
        _require_int(
            in_sif["python_size_bytes"],
            "external_tcb.in_sif.python_size_bytes",
        )
        != IN_SIF_PYTHON_SIZE_BYTES
    ):
        raise G1LContractError("in-SIF Python size differs")
    python_sha = _require_hex(
        in_sif["python_sha256"],
        "external_tcb.in_sif.python_sha256",
    )
    if python_sha != IN_SIF_PYTHON_SHA256:
        raise G1LContractError("in-SIF Python digest differs")
    python_hash_process = validate_process(
        in_sif["python_hash_process"],
        "external_tcb.in_sif.python_hash_process",
        expected_argv=[
            "apptainer",
            "exec",
            "--cleanenv",
            str(SDK_SIF_PATH),
            "/usr/bin/sha256sum",
            str(IN_SIF_PYTHON_PATH),
        ],
        expected_executable=str(APPTAINER_PATH),
        expected_stdout=(f"{IN_SIF_PYTHON_SHA256}  {IN_SIF_PYTHON_PATH}\n").encode(
            "ascii"
        ),
    )
    python_hash_stdout = _decode_stream(
        python_hash_process["stdout"],
        "external_tcb.in_sif.python_hash_process.stdout",
    )
    if python_hash_stdout != (f"{python_sha}  {IN_SIF_PYTHON_PATH}\n".encode("ascii")):
        raise G1LContractError("in-SIF Python hash stdout differs")
    python_stat_process = validate_process(
        in_sif["python_stat_process"],
        "external_tcb.in_sif.python_stat_process",
        expected_argv=[
            "apptainer",
            "exec",
            "--cleanenv",
            str(SDK_SIF_PATH),
            "/usr/bin/stat",
            "-Lc",
            "%s %a",
            str(IN_SIF_PYTHON_PATH),
        ],
        expected_executable=str(APPTAINER_PATH),
        expected_stdout=(
            f"{IN_SIF_PYTHON_SIZE_BYTES} {IN_SIF_PYTHON_MODE_OCTAL}\n"
        ).encode("ascii"),
    )
    python_resolve_process = validate_process(
        in_sif["python_resolve_process"],
        "external_tcb.in_sif.python_resolve_process",
        expected_argv=[
            "apptainer",
            "exec",
            "--cleanenv",
            str(SDK_SIF_PATH),
            "/usr/bin/readlink",
            "-f",
            str(IN_SIF_PYTHON_PATH),
        ],
        expected_executable=str(APPTAINER_PATH),
        expected_stdout=f"{IN_SIF_PYTHON_RESOLVED_PATH}\n".encode("ascii"),
    )
    identity_program = (
        "import platform;"
        "print(platform.python_implementation(),platform.python_version())"
    )
    python_version_process = validate_process(
        in_sif["python_version_process"],
        "external_tcb.in_sif.python_version_process",
        expected_argv=[
            "apptainer",
            "exec",
            "--cleanenv",
            str(SDK_SIF_PATH),
            str(IN_SIF_PYTHON_PATH),
            "-c",
            identity_program,
        ],
        expected_executable=str(APPTAINER_PATH),
        expected_stdout=EXPECTED_IN_SIF_PYTHON.encode("ascii"),
    )

    expected_probes = {
        "apptainer-buildcfg": apptainer_buildcfg_process,
        "apptainer-version": apptainer_version_process,
        "cslc-driver-hash": driver_hash_process,
        "cslc-driver-stat": driver_stat_process,
        "cslc-driver-version": version_probe_process,
        "in-sif-python-hash": python_hash_process,
        "in-sif-python-identity": python_version_process,
        "in-sif-python-resolve": python_resolve_process,
        "in-sif-python-stat": python_stat_process,
    }
    probes = _require_object(value["probes"], "probes")
    if probes != expected_probes:
        raise G1LContractError("probe journal differs from observed processes")

    if sif["sha256"] != SDK_SIF_SHA256 or head != source["head"]:
        raise G1LContractError("internal pass binding differs")


def validate_receipt(value: dict[str, object]) -> None:
    """Validate a parsed receipt, including every advancing G1-L condition."""

    _require_exact_keys(
        value,
        {
            "attempt",
            "authorization",
            "contract",
            "dependencies",
            "errors",
            "exclusivity",
            "external_tcb",
            "host",
            "network",
            "outcome",
            "probes",
            "schema",
            "source",
            "version",
        },
        "receipt",
    )
    if value["schema"] != RECEIPT_SCHEMA or value["version"] != RECEIPT_VERSION:
        raise G1LContractError("receipt schema/version differs")
    attempt = _require_object(value["attempt"], "attempt")
    _require_exact_keys(
        attempt,
        {
            "campaign_root",
            "campaign_root_mode_octal",
            "ended_utc",
            "freshly_created",
            "one_shot_claim",
            "qualification_class",
            "run_name",
            "started_utc",
        },
        "attempt",
    )
    run_name = _require_text(attempt["run_name"], "attempt.run_name")
    if _RUN_NAME.fullmatch(run_name) is None:
        raise G1LContractError("attempt.run_name is unsafe")
    if attempt["qualification_class"] != QUALIFICATION_CLASS:
        raise G1LContractError("attempt qualification class differs")
    campaign_root = _require_text(
        attempt["campaign_root"],
        "attempt.campaign_root",
    )
    campaign_path = PurePosixPath(campaign_root)
    if not campaign_path.is_absolute() or campaign_path.name != run_name:
        raise G1LContractError("attempt campaign root differs")
    if attempt["campaign_root_mode_octal"] != "0700":
        raise G1LContractError("attempt campaign-root mode differs")
    if attempt["freshly_created"] is not True:
        raise G1LContractError("attempt was not freshly created")
    claim = _require_object(attempt["one_shot_claim"], "attempt.one_shot_claim")
    _require_exact_keys(
        claim,
        {"mode_octal", "path", "sha256", "size_bytes"},
        "attempt.one_shot_claim",
    )
    expected_claim = f"waferqeq-exp016-g1l-attempt-v1 {run_name}\n".encode("ascii")
    if (
        claim["path"] != f"{campaign_root}/attempt.claim"
        or claim["mode_octal"] != "0600"
        or claim["size_bytes"] != len(expected_claim)
        or claim["sha256"] != hashlib.sha256(expected_claim).hexdigest()
    ):
        raise G1LContractError("attempt one-shot claim differs")
    for name in ("started_utc", "ended_utc"):
        if _UTC.fullmatch(_require_text(attempt[name], f"attempt.{name}")) is None:
            raise G1LContractError(f"attempt.{name} is not canonical UTC")
    if attempt["started_utc"] > attempt["ended_utc"]:
        raise G1LContractError("attempt timestamps are reversed")

    contract = value["contract"]
    if contract is not None:
        contract = _require_object(contract, "contract")
        _require_exact_keys(
            contract,
            {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"},
            "contract",
        )
        if contract[
            "path"
        ] != "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json" or contract[
            "mode_octal"
        ] not in {"0644", "0444"}:
            raise G1LContractError("frozen contract path/mode differs")
        _require_text(contract["resolved_path"], "contract.resolved_path")
        _require_hex(contract["sha256"], "contract.sha256")
        _require_int(contract["size_bytes"], "contract.size_bytes", minimum=1)
    _require_object(value["probes"], "probes")
    literal_environment = {
        "APPTAINER_CACHEDIR": f"{campaign_root}/apptainer-cache",
        "APPTAINER_TMPDIR": f"{campaign_root}/apptainer-tmp",
        "HOME": f"{campaign_root}/home",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "TZ": "UTC",
    }
    environment_sha256 = hashlib.sha256(
        canonical_json_bytes(literal_environment)
    ).hexdigest()
    probes = _require_object(value["probes"], "probes")
    if set(probes) not in (
        {probe_id for probe_id in PROBE_ORDER[:count]}
        for count in range(len(PROBE_ORDER) + 1)
    ):
        raise G1LContractError("probe journal is not an execution prefix")
    for probe_id, process in probes.items():
        _validate_retained_process(
            process,
            f"probes.{probe_id}",
            campaign_root=campaign_root,
            environment_sha256=environment_sha256,
            earliest_utc=attempt["started_utc"],
            latest_utc=attempt["ended_utc"],
        )

    outcome = _require_object(value["outcome"], "outcome")
    _require_exact_keys(
        outcome,
        {
            "g1l_qualified",
            "next_gate",
            "reason_codes",
            "status",
        },
        "outcome",
    )
    status = _require_text(outcome["status"], "outcome.status")
    qualified = _require_bool(outcome["g1l_qualified"], "outcome.g1l_qualified")
    if outcome["next_gate"] != NEXT_GATE:
        raise G1LContractError("outcome next gate differs")
    reasons = _require_list(outcome["reason_codes"], "outcome.reason_codes")
    if not all(isinstance(item, str) and item for item in reasons):
        raise G1LContractError("outcome reason codes are invalid")
    errors = _require_list(value["errors"], "errors")
    for index, raw_error in enumerate(errors):
        error = _require_object(raw_error, f"errors[{index}]")
        _require_exact_keys(
            error,
            {"code", "message", "step"},
            f"errors[{index}]",
        )
        for name in ("code", "message", "step"):
            if not _require_text(
                error[name],
                f"errors[{index}].{name}",
            ):
                raise G1LContractError(f"errors[{index}].{name} is empty")
    if value["authorization"] != AUTHORIZATION_FALSE:
        raise G1LContractError("receipt grants forbidden authorization")

    if status == PASS_STATUS:
        if not qualified or reasons or errors:
            raise G1LContractError("passing outcome flags differ")
        if any(
            value[name] is None
            for name in (
                "contract",
                "dependencies",
                "exclusivity",
                "external_tcb",
                "host",
                "network",
                "source",
            )
        ):
            raise G1LContractError("passing receipt omits required facts")
        _validate_pass(
            value,
            campaign_root=campaign_root,
            attempt_started_utc=attempt["started_utc"],
            attempt_ended_utc=attempt["ended_utc"],
        )
        return
    if status != FAIL_STATUS:
        raise G1LContractError("outcome status differs")
    if qualified or not reasons or not errors:
        raise G1LContractError("failure outcome flags differ")
