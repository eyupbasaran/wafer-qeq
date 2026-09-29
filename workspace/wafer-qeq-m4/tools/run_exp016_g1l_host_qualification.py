"""Run the Experiment016 G1-L same-host SDK/runtime qualification.

This gate performs only bounded, read-only identity/version probes.  It does
not invoke ``cslc``, ``cs_python``, ``sdk_debug_shell``, SdkRuntime, the Fabric
Simulator, or a physical WSE.  Every terminal outcome is execution-ineligible.
"""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import signal
import stat
import subprocess
import sys
import threading
import time
from typing import Callable, Final


CONTRACT = importlib.import_module("experiments.016_generic_csl_backend.g1l_contract")

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
FROZEN_CONTRACT_PATH: Final = (
    REPOSITORY_ROOT / "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"
)
DEFAULT_EVIDENCE_ROOT: Final = Path("/home/ubuntu/wafer-qeq-evidence/exp016-g1l")
LOCK_NAME: Final = "compiler-simulator.lock"
RECEIPT_NAME: Final = "exp016-g1l-receipt.json"
RECEIPT_DIGEST_NAME: Final = "exp016-g1l-receipt.sha256"
ATTEMPT_CLAIM_NAME: Final = "attempt.claim"
MAX_CONTRACT_BYTES: Final = 2 * 1024 * 1024
MAX_NETWORK_RECORD_BYTES: Final = 2 * 1024 * 1024
MAX_PROCESS_STREAM_BYTES: Final = 1024 * 1024
PROCESS_TIMEOUT_SECONDS: Final = 60
PROCESS_TERMINATION_GRACE_SECONDS: Final = 10
PROCESS_MONITOR_INTERVAL_SECONDS: Final = 0.05
MAX_PROCESS_CENSUS_ROWS: Final = 4_096
MAX_MONITOR_ANOMALIES: Final = 128
MAX_TCB_FILE_BYTES: Final = 4 * 1024 * 1024 * 1024
RUN_NAME_PATTERN: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
NETWORK_RECORD_PATHS: Final = {
    "ipv4_route": Path("/proc/net/route"),
    "ipv6_route": Path("/proc/net/ipv6_route"),
    "net_dev": Path("/proc/net/dev"),
    "resolv_conf": Path("/etc/resolv.conf"),
}


class G1LQualificationError(RuntimeError):
    """A fail-closed qualification error with a stable reason code."""

    def __init__(self, code: str, step: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.step = step
        self.message = message


class _CollectorTerminationSignal(KeyboardInterrupt):
    """SIGTERM converted into a catchable retained-attempt interruption."""

    def __init__(self, signum: int) -> None:
        super().__init__(f"collector received signal {signum}")
        self.signum = signum


class _DeferredTerminationSignals:
    """Convert SIGINT/SIGTERM into an observed flag inside critical cleanup."""

    def __init__(self) -> None:
        self.interruption_signal: int | None = None
        self._previous: dict[int, object] = {}
        self._installed = False

    def _observe(self, signum: int, _frame: object) -> None:
        if self.interruption_signal is None:
            self.interruption_signal = signum

    def __enter__(self) -> _DeferredTerminationSignals:
        if threading.current_thread() is threading.main_thread():
            for signum in (int(signal.SIGINT), int(signal.SIGTERM)):
                self._previous[signum] = signal.getsignal(signum)
                signal.signal(signum, self._observe)
            self._installed = True
        return self

    def __exit__(
        self,
        _error_type: object,
        _error: object,
        _traceback: object,
    ) -> None:
        if self._installed:
            for signum, previous in self._previous.items():
                signal.signal(signum, previous)


@dataclass(frozen=True, slots=True)
class BoundedProcessResult:
    """One exact bounded process observation."""

    started_utc: str
    ended_utc: str
    duration_ns: int
    exit_status: int | None
    stdout: bytes
    stderr: bytes
    stdout_total_bytes: int
    stderr_total_bytes: int
    stdout_sha256: str
    stderr_sha256: str
    stdout_truncated: bool
    stderr_truncated: bool
    timed_out: bool
    output_limit_exceeded: bool
    capture_complete: bool
    group_termination_attempted: bool
    group_termination_result: str
    interruption_signal: int | None


@dataclass(frozen=True, slots=True)
class G1LQualificationResult:
    """Terminal receipt location and gate outcome."""

    run_root: Path
    receipt_path: Path
    receipt_sha256: str
    status: str
    exit_status: int


ProcessRunner = Callable[
    [tuple[str, ...], Path, Path, int, int, dict[str, str]],
    BoundedProcessResult,
]


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _raise_collector_termination(signum: int, _frame: object) -> None:
    raise _CollectorTerminationSignal(signum)


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise G1LQualificationError(
                "contract-invalid",
                "contract",
                f"duplicate contract field {key!r}",
            )
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise G1LQualificationError(
        "contract-invalid",
        "contract",
        f"non-finite contract value {value!r}",
    )


def _read_bounded_regular(
    path: Path,
    *,
    maximum: int,
    follow_final_symlink: bool = False,
) -> tuple[bytes, Path, os.stat_result]:
    if maximum <= 0:
        raise ValueError("file bound must be positive")
    try:
        declared = path.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "file-unavailable",
            "file-identity",
            f"required file is unavailable: {path}",
        ) from error
    is_link = stat.S_ISLNK(declared.st_mode)
    if is_link and not follow_final_symlink:
        raise G1LQualificationError(
            "file-unsafe",
            "file-identity",
            f"symlink is forbidden for this role: {path}",
        )
    try:
        resolved = path.resolve(strict=True)
        before = resolved.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "file-unavailable",
            "file-identity",
            f"required file cannot be resolved: {path}",
        ) from error
    if not stat.S_ISREG(before.st_mode):
        raise G1LQualificationError(
            "file-unsafe",
            "file-identity",
            f"required path is not a regular file: {path}",
        )
    if before.st_size > maximum:
        raise G1LQualificationError(
            "file-too-large",
            "file-identity",
            f"required file exceeds its byte bound: {path}",
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(resolved, flags)
    try:
        opened = os.fstat(descriptor)
        if (
            opened.st_dev,
            opened.st_ino,
            opened.st_size,
            opened.st_mtime_ns,
        ) != (
            before.st_dev,
            before.st_ino,
            before.st_size,
            before.st_mtime_ns,
        ):
            raise G1LQualificationError(
                "file-raced",
                "file-identity",
                f"required file changed before read: {path}",
            )
        payload = bytearray()
        while len(payload) < opened.st_size:
            chunk = os.read(descriptor, min(1 << 20, opened.st_size - len(payload)))
            if not chunk:
                raise G1LQualificationError(
                    "file-raced",
                    "file-identity",
                    f"required file ended early: {path}",
                )
            payload.extend(chunk)
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after_path = resolved.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "file-raced",
            "file-identity",
            f"required file disappeared after read: {path}",
        ) from error
    fingerprint = (
        before.st_dev,
        before.st_ino,
        before.st_size,
        before.st_mtime_ns,
    )
    if fingerprint != (
        after_open.st_dev,
        after_open.st_ino,
        after_open.st_size,
        after_open.st_mtime_ns,
    ) or fingerprint != (
        after_path.st_dev,
        after_path.st_ino,
        after_path.st_size,
        after_path.st_mtime_ns,
    ):
        raise G1LQualificationError(
            "file-raced",
            "file-identity",
            f"required file changed while observed: {path}",
        )
    return bytes(payload), resolved, before


def _hash_bounded_regular(
    path: Path,
    *,
    maximum: int,
    follow_final_symlink: bool = False,
) -> tuple[str, Path, os.stat_result]:
    """Stream one regular file into SHA-256 without retaining its payload."""

    if maximum <= 0:
        raise ValueError("file bound must be positive")
    try:
        declared = path.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "file-unavailable",
            "file-identity",
            f"required file is unavailable: {path}",
        ) from error
    if stat.S_ISLNK(declared.st_mode) and not follow_final_symlink:
        raise G1LQualificationError(
            "file-unsafe",
            "file-identity",
            f"symlink is forbidden for this role: {path}",
        )
    try:
        resolved = path.resolve(strict=True)
        before = resolved.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "file-unavailable",
            "file-identity",
            f"required file cannot be resolved: {path}",
        ) from error
    if not stat.S_ISREG(before.st_mode):
        raise G1LQualificationError(
            "file-unsafe",
            "file-identity",
            f"required path is not a regular file: {path}",
        )
    if before.st_size > maximum:
        raise G1LQualificationError(
            "file-too-large",
            "file-identity",
            f"required file exceeds its byte bound: {path}",
        )
    fingerprint = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_uid,
        before.st_gid,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(resolved, flags)
    try:
        opened = os.fstat(descriptor)
        if fingerprint != (
            opened.st_dev,
            opened.st_ino,
            opened.st_mode,
            opened.st_nlink,
            opened.st_uid,
            opened.st_gid,
            opened.st_size,
            opened.st_mtime_ns,
            opened.st_ctime_ns,
        ):
            raise G1LQualificationError(
                "file-raced",
                "file-identity",
                f"required file changed before hashing: {path}",
            )
        hasher = hashlib.sha256()
        total = 0
        while total < opened.st_size:
            chunk = os.read(descriptor, min(1 << 20, opened.st_size - total))
            if not chunk:
                raise G1LQualificationError(
                    "file-raced",
                    "file-identity",
                    f"required file ended early while hashing: {path}",
                )
            hasher.update(chunk)
            total += len(chunk)
        if os.read(descriptor, 1):
            raise G1LQualificationError(
                "file-raced",
                "file-identity",
                f"required file grew while hashing: {path}",
            )
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after_path = resolved.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "file-raced",
            "file-identity",
            f"required file disappeared after hashing: {path}",
        ) from error
    for observed in (after_open, after_path):
        if fingerprint != (
            observed.st_dev,
            observed.st_ino,
            observed.st_mode,
            observed.st_nlink,
            observed.st_uid,
            observed.st_gid,
            observed.st_size,
            observed.st_mtime_ns,
            observed.st_ctime_ns,
        ):
            raise G1LQualificationError(
                "file-raced",
                "file-identity",
                f"required file changed while hashed: {path}",
            )
    return hasher.hexdigest(), resolved, before


def _read_bounded_stream_snapshot(
    path: Path,
    *,
    maximum: int,
    follow_final_symlink: bool = False,
) -> tuple[bytes, Path]:
    """Read a bounded stream to EOF, including procfs files with size zero."""

    if maximum <= 0:
        raise ValueError("stream bound must be positive")
    try:
        declared = path.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "file-unavailable",
            "network",
            f"snapshot source is unavailable: {path}",
        ) from error
    if stat.S_ISLNK(declared.st_mode) and not follow_final_symlink:
        raise G1LQualificationError(
            "file-unsafe",
            "network",
            f"snapshot symlink is forbidden: {path}",
        )
    try:
        resolved = path.resolve(strict=True)
        before = resolved.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "file-unavailable",
            "network",
            f"snapshot source cannot be resolved: {path}",
        ) from error
    if not stat.S_ISREG(before.st_mode):
        raise G1LQualificationError(
            "file-unsafe",
            "network",
            f"snapshot source is not a regular file: {path}",
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(resolved, flags)
    try:
        opened = os.fstat(descriptor)
        if (before.st_dev, before.st_ino, before.st_mode) != (
            opened.st_dev,
            opened.st_ino,
            opened.st_mode,
        ):
            raise G1LQualificationError(
                "file-raced",
                "network",
                f"snapshot source changed before read: {path}",
            )
        payload = bytearray()
        while True:
            chunk = os.read(descriptor, min(1 << 16, maximum + 1 - len(payload)))
            if not chunk:
                break
            payload.extend(chunk)
            if len(payload) > maximum:
                raise G1LQualificationError(
                    "file-too-large",
                    "network",
                    f"snapshot source exceeds its byte bound: {path}",
                )
    finally:
        os.close(descriptor)
    return bytes(payload), resolved


def _hash_file_identity(
    path: Path,
    *,
    expected_size: int | None = None,
    expected_sha256: str | None = None,
    expected_mode_octal: str | None = None,
    follow_final_symlink: bool = False,
    maximum: int = MAX_TCB_FILE_BYTES,
) -> dict[str, object]:
    digest, resolved, info = _hash_bounded_regular(
        path,
        maximum=maximum,
        follow_final_symlink=follow_final_symlink,
    )
    mode_octal = f"{stat.S_IMODE(info.st_mode):04o}"
    if expected_size is not None and info.st_size != expected_size:
        raise G1LQualificationError(
            "file-size-mismatch",
            "file-identity",
            f"file size differs for {path}",
        )
    if expected_sha256 is not None and digest != expected_sha256:
        raise G1LQualificationError(
            "file-hash-mismatch",
            "file-identity",
            f"file digest differs for {path}",
        )
    if expected_mode_octal is not None and mode_octal != expected_mode_octal:
        raise G1LQualificationError(
            "file-mode-mismatch",
            "file-identity",
            f"file mode differs for {path}",
        )
    if stat.S_IMODE(info.st_mode) & 0o022:
        raise G1LQualificationError(
            "file-writable-by-others",
            "file-identity",
            f"TCB file is group/other writable: {path}",
        )
    return {
        "ctime_ns": int(info.st_ctime_ns),
        "device": int(info.st_dev),
        "gid": int(info.st_gid),
        "inode": int(info.st_ino),
        "mode_octal": mode_octal,
        "mtime_ns": int(info.st_mtime_ns),
        "nlink": int(info.st_nlink),
        "path": str(path),
        "resolved_path": str(resolved),
        "sha256": digest,
        "size_bytes": int(info.st_size),
        "stable": True,
        "uid": int(info.st_uid),
    }


def _assert_identity_unchanged(record: dict[str, object]) -> None:
    path = Path(str(record["resolved_path"]))
    try:
        info = path.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "file-postflight-missing",
            "postflight",
            f"TCB file disappeared: {path}",
        ) from error
    observed = (
        int(info.st_ctime_ns),
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_size),
        int(info.st_mtime_ns),
        int(info.st_nlink),
        f"{stat.S_IMODE(info.st_mode):04o}",
        int(info.st_uid),
        int(info.st_gid),
    )
    expected = (
        record["ctime_ns"],
        record["device"],
        record["inode"],
        record["size_bytes"],
        record["mtime_ns"],
        record["nlink"],
        record["mode_octal"],
        record["uid"],
        record["gid"],
    )
    if observed != expected:
        raise G1LQualificationError(
            "file-postflight-changed",
            "postflight",
            f"TCB file identity changed after probes: {path}",
        )


def _expected_probe_plan() -> dict[str, object]:
    sif = str(CONTRACT.SDK_SIF_PATH)
    driver = str(CONTRACT.CSLC_DRIVER_INTERNAL_PATH)
    python = str(CONTRACT.IN_SIF_PYTHON_PATH)
    identity_program = (
        "import platform;"
        "print(platform.python_implementation(),platform.python_version())"
    )
    return {
        "append_to_receipt_journal_before_validation": True,
        "commands": [
            {
                "actual_argv": [str(CONTRACT.APPTAINER_PATH), "version"],
                "id": "apptainer-version",
                "logical_argv": ["apptainer", "version"],
            },
            {
                "actual_argv": [str(CONTRACT.APPTAINER_PATH), "buildcfg"],
                "id": "apptainer-buildcfg",
                "logical_argv": ["apptainer", "buildcfg"],
            },
            {
                "actual_argv": [
                    str(CONTRACT.APPTAINER_PATH),
                    "exec",
                    "--cleanenv",
                    sif,
                    "/usr/bin/sha256sum",
                    driver,
                ],
                "id": "cslc-driver-hash",
                "logical_argv": [
                    "apptainer",
                    "exec",
                    "--cleanenv",
                    "SDK_SIF",
                    "/usr/bin/sha256sum",
                    "CSLC_DRIVER",
                ],
            },
            {
                "actual_argv": [
                    str(CONTRACT.APPTAINER_PATH),
                    "exec",
                    "--cleanenv",
                    sif,
                    "/usr/bin/stat",
                    "-Lc",
                    "%s %a",
                    driver,
                ],
                "id": "cslc-driver-stat",
                "logical_argv": [
                    "apptainer",
                    "exec",
                    "--cleanenv",
                    "SDK_SIF",
                    "/usr/bin/stat",
                    "-Lc",
                    "%s %a",
                    "CSLC_DRIVER",
                ],
            },
            {
                "actual_argv": [
                    f"{{repository_root}}/{CONTRACT.VERSION_PROBE_REPOSITORY_PATH}",
                    "--version",
                ],
                "id": "cslc-driver-version",
                "logical_argv": ["cslc-version-probe", "--version"],
            },
            {
                "actual_argv": [
                    str(CONTRACT.APPTAINER_PATH),
                    "exec",
                    "--cleanenv",
                    sif,
                    "/usr/bin/sha256sum",
                    python,
                ],
                "id": "in-sif-python-hash",
                "logical_argv": [
                    "apptainer",
                    "exec",
                    "--cleanenv",
                    "SDK_SIF",
                    "/usr/bin/sha256sum",
                    "IN_SIF_PYTHON",
                ],
            },
            {
                "actual_argv": [
                    str(CONTRACT.APPTAINER_PATH),
                    "exec",
                    "--cleanenv",
                    sif,
                    "/usr/bin/stat",
                    "-Lc",
                    "%s %a",
                    python,
                ],
                "id": "in-sif-python-stat",
                "logical_argv": [
                    "apptainer",
                    "exec",
                    "--cleanenv",
                    "SDK_SIF",
                    "/usr/bin/stat",
                    "-Lc",
                    "%s %a",
                    "IN_SIF_PYTHON",
                ],
            },
            {
                "actual_argv": [
                    str(CONTRACT.APPTAINER_PATH),
                    "exec",
                    "--cleanenv",
                    sif,
                    "/usr/bin/readlink",
                    "-f",
                    python,
                ],
                "id": "in-sif-python-resolve",
                "logical_argv": [
                    "apptainer",
                    "exec",
                    "--cleanenv",
                    "SDK_SIF",
                    "/usr/bin/readlink",
                    "-f",
                    "IN_SIF_PYTHON",
                ],
            },
            {
                "actual_argv": [
                    str(CONTRACT.APPTAINER_PATH),
                    "exec",
                    "--cleanenv",
                    sif,
                    python,
                    "-c",
                    identity_program,
                ],
                "id": "in-sif-python-identity",
                "logical_argv": [
                    "apptainer",
                    "exec",
                    "--cleanenv",
                    "SDK_SIF",
                    "IN_SIF_PYTHON",
                    "-c",
                    "IDENTITY_PROGRAM",
                ],
            },
        ],
        "forbidden_commands": [
            "host cslc --version",
            "any CSL compile",
            "host cs_python execution",
            "host sdk_debug_shell execution",
            "SdkRuntime construction",
            "Fabric Simulator launch",
            "physical WSE launch",
            "sim_stats.json parsing",
            "device cycle collection",
        ],
        "per_probe_timeout_seconds": PROCESS_TIMEOUT_SECONDS,
        "per_stream_limit_bytes": MAX_PROCESS_STREAM_BYTES,
        "per_stream_retained_total_limit_bytes": (
            CONTRACT.MAX_RETAINED_STREAM_TOTAL_BYTES
        ),
        "process_termination_grace_seconds": (PROCESS_TERMINATION_GRACE_SECONDS),
        "shell": False,
    }


def _validate_frozen_contract(value: dict[str, object]) -> None:
    repository_contract = value.get("repository")
    if not isinstance(repository_contract, dict):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen G1-L repository policy is invalid",
        )
    control_bindings = repository_contract.get("control_bindings")
    expected_control_paths = {
        "collector": "tools/run_exp016_g1l_host_qualification.py",
        "independent_verifier": (
            "tools/verify_exp016_g1l_host_qualification_receipt.py"
        ),
        "pure_receipt_contract": (
            "experiments/016_generic_csl_backend/g1l_contract.py"
        ),
    }
    if not isinstance(control_bindings, dict) or set(control_bindings) != set(
        expected_control_paths
    ):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen G1-L control bindings are invalid",
        )
    for role, repository_path in expected_control_paths.items():
        record = control_bindings[role]
        if (
            not isinstance(record, dict)
            or set(record) != {"path", "sha256", "size_bytes"}
            or record.get("path") != repository_path
            or not isinstance(record.get("sha256"), str)
            or re.fullmatch(r"[0-9a-f]{64}", record["sha256"]) is None
            or type(record.get("size_bytes")) is not int
            or record["size_bytes"] <= 0
        ):
            raise G1LQualificationError(
                "contract-invalid",
                "contract",
                f"frozen G1-L {role} binding is invalid",
            )
        digest, resolved, info = _hash_bounded_regular(
            REPOSITORY_ROOT / repository_path,
            maximum=2 * 1024 * 1024,
        )
        if (
            resolved.parent != (REPOSITORY_ROOT / repository_path).parent
            or digest != record["sha256"]
            or info.st_size != record["size_bytes"]
            or (os.name == "posix" and stat.S_IMODE(info.st_mode) & 0o022)
        ):
            raise G1LQualificationError(
                "contract-invalid",
                "contract",
                f"live G1-L {role} binding differs",
            )
    expected_repository = {
        "control_bindings": control_bindings,
        "direct_g1s_to_g1l_sequencing_required": True,
        "g0_parent_commit": CONTRACT.G0_PARENT_COMMIT,
        "g0_parent_tag": CONTRACT.G0_PARENT_TAG,
        "origin": CONTRACT.EXPECTED_ORIGIN,
        "parent_g1_source_commit": CONTRACT.PARENT_G1_SOURCE_COMMIT,
        "parent_g1_source_tag": CONTRACT.PARENT_G1_SOURCE_TAG,
        "parent_g1_source_tag_object": CONTRACT.PARENT_G1_SOURCE_TAG_OBJECT,
        "qualifying_source_gate_receipt_binding_required": True,
        "qualifying_source_manifest_equality_required": True,
        "qualifying_source_must_be_clean": True,
        "qualifying_source_tag": CONTRACT.EXPECTED_SOURCE_TAG,
        "qualifying_source_tag_must_be_annotated": True,
        "source_gate_contract_path": (CONTRACT.SOURCE_GATE_CONTRACT_REPOSITORY_PATH),
        "source_manifest_path": CONTRACT.SOURCE_MANIFEST_REPOSITORY_PATH,
    }
    expected_host_controls = {
        "allowed_resident_same_uid_policy": (
            "exact-user-systemd-and-sd-pam-parent-cgroup-v1"
        ),
        "bounded_process_groups_required": True,
        "campaign_root_mode_octal": "0700",
        "claim_boundary": (
            "non-hostile-dedicated-vm-identity-qualification-no-performance-evidence-v1"
        ),
        "concurrent_experiments_allowed": False,
        "continuous_process_monitor_interval_milliseconds": int(
            PROCESS_MONITOR_INTERVAL_SECONDS * 1000
        ),
        "continuous_same_uid_process_monitor_required": True,
        "exclusive_compiler_simulator_lock_required": True,
        "exclusive_vm_required": True,
        "fresh_campaign_root_required": True,
        "network_state_recording_required": True,
        "one_shot_attempt_claim_required": True,
        "pre_and_post_process_census_required": True,
        "process_termination_grace_seconds": (PROCESS_TERMINATION_GRACE_SECONDS),
        "retain_every_attempt": True,
        "self_hosted_actions_runner_must_be_stopped": True,
        "zero_remaining_descendants_required": True,
    }
    expected_environment = {
        "forbidden_container_alias_prefixes_case_insensitive": [
            "APPTAINERENV_",
            "SINGULARITYENV_",
        ],
        "forbidden_names_case_insensitive": ["CMADDR", "CS_IP_ADDR"],
        "inherit_parent_environment": False,
        "literal_child_environment": {
            "APPTAINER_CACHEDIR": "{campaign_root}/apptainer-cache",
            "APPTAINER_TMPDIR": "{campaign_root}/apptainer-tmp",
            "HOME": "{campaign_root}/home",
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "/usr/bin:/bin",
            "PYTHONHASHSEED": "0",
            "TZ": "UTC",
        },
    }
    expected_receipt_policy = {
        "canonical_ascii_json_plus_lf": True,
        "complete_probe_journal_on_success_required": True,
        "continuous_exclusivity_evidence_required": True,
        "execution_prefix_probe_journal_on_failure_required": True,
        "external_sha256_required": True,
        "frozen_contract_identity_in_receipt_required": True,
        "independent_same_host_verification_required": True,
        "overwrite_forbidden": True,
        "raw_vendor_sif_in_repository_forbidden": True,
        "receipt_mode_octal": "0600",
        "schema": CONTRACT.RECEIPT_SCHEMA,
        "source_control_bindings_live_verified_required": True,
        "terminal_receipt_on_failure": True,
    }
    if (
        set(value)
        != {
            "authorization",
            "environment_policy",
            "external_tcb",
            "host_controls",
            "owner",
            "p0_inventory",
            "platform",
            "probe_plan",
            "receipt_policy",
            "repository",
            "schema",
            "state",
            "version",
        }
        or value["state"] != "frozen-after-nonqualifying-p0-before-g1l"
        or value["repository"] != expected_repository
        or value["host_controls"] != expected_host_controls
        or value["environment_policy"] != expected_environment
        or value["probe_plan"] != _expected_probe_plan()
        or value["receipt_policy"] != expected_receipt_policy
    ):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen G1-L control policy differs",
        )
    platform_contract = value["platform"]
    if not isinstance(platform_contract, dict) or (
        platform_contract.get("os_id") != CONTRACT.EXPECTED_OS_ID
        or platform_contract.get("os_version_id") != CONTRACT.EXPECTED_OS_VERSION_ID
        or platform_contract.get("os_release_sha256")
        != CONTRACT.EXPECTED_OS_RELEASE_SHA256
        or platform_contract.get("architecture") != CONTRACT.EXPECTED_ARCHITECTURE
        or platform_contract.get("host_python") != CONTRACT.EXPECTED_HOST_PYTHON
        or platform_contract.get("sdk_python")
        != CONTRACT.EXPECTED_IN_SIF_PYTHON.rstrip("\n")
        or platform_contract.get("required_host_distributions")
        != CONTRACT.EXPECTED_DEPENDENCIES
    ):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen G1-L platform policy differs",
        )
    external = value["external_tcb"]
    assert isinstance(external, dict)
    version_probe = external.get("version_probe")
    in_sif = external.get("in_sif")
    if (
        not isinstance(version_probe, dict)
        or version_probe
        != {
            "interpreter_mode_octal": "0755",
            "interpreter_path": str(CONTRACT.VERSION_PROBE_INTERPRETER_PATH),
            "interpreter_sha256": (CONTRACT.VERSION_PROBE_INTERPRETER_SHA256),
            "interpreter_size_bytes": (CONTRACT.VERSION_PROBE_INTERPRETER_SIZE_BYTES),
            "mode_octal": "0755",
            "repository_path": CONTRACT.VERSION_PROBE_REPOSITORY_PATH,
            "sha256": CONTRACT.VERSION_PROBE_SHA256,
            "size_bytes": CONTRACT.VERSION_PROBE_SIZE_BYTES,
        }
        or not isinstance(in_sif, dict)
        or in_sif.get("cslc_driver", {}).get("path")
        != str(CONTRACT.CSLC_DRIVER_INTERNAL_PATH)
        or in_sif.get("cslc_driver", {}).get("sha256") != CONTRACT.CSLC_DRIVER_SHA256
        or in_sif.get("cslc_driver", {}).get("size_bytes")
        != CONTRACT.CSLC_DRIVER_SIZE_BYTES
        or in_sif.get("python", {}).get("path") != str(CONTRACT.IN_SIF_PYTHON_PATH)
        or in_sif.get("python", {}).get("resolved_path")
        != str(CONTRACT.IN_SIF_PYTHON_RESOLVED_PATH)
        or in_sif.get("python", {}).get("sha256") != CONTRACT.IN_SIF_PYTHON_SHA256
        or in_sif.get("python", {}).get("size_bytes")
        != CONTRACT.IN_SIF_PYTHON_SIZE_BYTES
    ):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen G1-L probe identity differs",
        )


def _load_contract() -> tuple[dict[str, object], dict[str, object]]:
    payload, resolved, info = _read_bounded_regular(
        FROZEN_CONTRACT_PATH,
        maximum=MAX_CONTRACT_BYTES,
    )
    try:
        value = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as error:
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen G1-L contract is invalid JSON",
        ) from error
    if not isinstance(value, dict):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen G1-L contract root is not an object",
        )
    if (
        value.get("schema") != "waferqeq.exp016.g1l-sdk-runtime-contract.v1"
        or value.get("version") != 1
        or value.get("authorization") != CONTRACT.AUTHORIZATION_FALSE
    ):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen G1-L contract authority differs",
        )
    external = value.get("external_tcb")
    if not isinstance(external, dict):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen G1-L external TCB is absent",
        )
    sif = external.get("sdk_sif")
    if not isinstance(sif, dict) or (
        sif.get("path") != str(CONTRACT.SDK_SIF_PATH)
        or sif.get("size_bytes") != CONTRACT.SDK_SIF_SIZE_BYTES
        or sif.get("sha256") != CONTRACT.SDK_SIF_SHA256
    ):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "frozen SDK SIF contract differs",
        )
    _validate_frozen_contract(value)
    return value, {
        "path": str(FROZEN_CONTRACT_PATH.relative_to(REPOSITORY_ROOT).as_posix()),
        "resolved_path": str(resolved),
        "sha256": _sha256_bytes(payload),
        "size_bytes": int(info.st_size),
        "mode_octal": f"{stat.S_IMODE(info.st_mode):04o}",
    }


class _StreamCapture:
    def __init__(self, maximum: int, overflow: threading.Event) -> None:
        self.maximum = maximum
        self.overflow = overflow
        self._prefix = bytearray()
        self._total = 0
        self._digest = hashlib.sha256()
        self._complete = False
        self._lock = threading.Lock()

    def read_from(self, stream: object) -> None:
        reader = getattr(stream, "read")
        try:
            while True:
                chunk = reader(65536)
                if not chunk:
                    with self._lock:
                        self._complete = True
                    return
                with self._lock:
                    self._total += len(chunk)
                    self._digest.update(chunk)
                    remaining = self.maximum - len(self._prefix)
                    if remaining > 0:
                        self._prefix.extend(chunk[:remaining])
                    if self._total > self.maximum:
                        self.overflow.set()
                        return
        except (OSError, ValueError):
            return
        finally:
            try:
                getattr(stream, "close")()
            except (OSError, ValueError):
                pass

    def snapshot(self) -> tuple[bytes, int, str, bool, bool]:
        with self._lock:
            return (
                bytes(self._prefix),
                self._total,
                self._digest.copy().hexdigest(),
                self._total > self.maximum,
                self._complete,
            )


def _process_group_exists(process_group: int) -> bool:
    try:
        os.killpg(process_group, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _wait_until(deadline: float, predicate: Callable[[], bool]) -> bool:
    while True:
        if predicate():
            return True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(0.01, remaining))


def _terminate_process_group(
    process: subprocess.Popen[bytes],
    *,
    deadline: float,
) -> str:
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        process.poll()
        return "process-group-absent"
    except OSError:
        return "process-group-signal-failed"

    def group_gone() -> bool:
        process.poll()
        return not _process_group_exists(process.pid)

    if _wait_until(min(deadline, time.monotonic() + 1.0), group_gone):
        return "sigterm-process-group-exited"
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        process.poll()
        return "sigterm-process-group-exited"
    except OSError:
        return "sigkill-process-group-signal-failed"
    if _wait_until(deadline, group_gone):
        return "sigkill-process-group-exited"
    return "sigkill-process-group-still-present"


def _run_bounded_process_impl(
    argv: tuple[str, ...],
    executable: Path,
    cwd: Path,
    timeout_seconds: int,
    max_output_bytes: int,
    environment: dict[str, str],
    deferred: _DeferredTerminationSignals,
) -> BoundedProcessResult:
    if timeout_seconds <= 0 or max_output_bytes <= 0:
        raise ValueError("process bounds must be positive")
    started_utc = _utc_now()
    started_ns = time.monotonic_ns()
    deadline = time.monotonic() + timeout_seconds
    try:
        process = subprocess.Popen(
            argv,
            executable=str(executable),
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            env=environment,
            start_new_session=True,
        )
    except OSError as error:
        diagnostic = (f"{type(error).__name__}: {error}").encode(
            "utf-8", errors="backslashreplace"
        )
        return BoundedProcessResult(
            started_utc=started_utc,
            ended_utc=_utc_now(),
            duration_ns=time.monotonic_ns() - started_ns,
            exit_status=None,
            stdout=b"",
            stderr=diagnostic,
            stdout_total_bytes=0,
            stderr_total_bytes=len(diagnostic),
            stdout_sha256=_sha256_bytes(b""),
            stderr_sha256=_sha256_bytes(diagnostic),
            stdout_truncated=False,
            stderr_truncated=False,
            timed_out=False,
            output_limit_exceeded=False,
            capture_complete=True,
            group_termination_attempted=False,
            group_termination_result="not-started",
            interruption_signal=deferred.interruption_signal,
        )
    assert process.stdout is not None and process.stderr is not None
    overflow = threading.Event()
    stdout_capture = _StreamCapture(max_output_bytes, overflow)
    stderr_capture = _StreamCapture(max_output_bytes, overflow)
    threads = (
        threading.Thread(
            target=stdout_capture.read_from,
            args=(process.stdout,),
            daemon=True,
        ),
        threading.Thread(
            target=stderr_capture.read_from,
            args=(process.stderr,),
            daemon=True,
        ),
    )
    for thread in threads:
        thread.start()
    timed_out = False
    exceeded = False
    capture_complete = False
    interruption_signal: int | None = None
    try:
        while True:
            if deferred.interruption_signal is not None:
                interruption_signal = deferred.interruption_signal
                break
            stdout_state = stdout_capture.snapshot()
            stderr_state = stderr_capture.snapshot()
            streams_done = stdout_state[4] and stderr_state[4]
            if overflow.is_set():
                exceeded = True
                break
            if process.poll() is not None and streams_done:
                capture_complete = True
                break
            if time.monotonic() >= deadline:
                timed_out = True
                break
            time.sleep(0.01)
    except _CollectorTerminationSignal as error:
        interruption_signal = error.signum
    except KeyboardInterrupt:
        interruption_signal = int(signal.SIGINT)
    termination_attempted = False
    termination_result = "not-needed"
    group_still_present = _process_group_exists(process.pid)
    if (
        timed_out
        or exceeded
        or interruption_signal is not None
        or process.poll() is None
        or group_still_present
    ):
        termination_attempted = True
        cleanup_deadline = time.monotonic() + PROCESS_TERMINATION_GRACE_SECONDS
        termination_result = _terminate_process_group(
            process,
            deadline=cleanup_deadline,
        )
        _wait_until(
            cleanup_deadline,
            lambda: not any(thread.is_alive() for thread in threads),
        )
    else:
        cleanup_deadline = time.monotonic()
    for thread in threads:
        thread.join(timeout=max(0.0, cleanup_deadline - time.monotonic()))
    process.poll()
    if interruption_signal is None:
        interruption_signal = deferred.interruption_signal
    stdout, stdout_total, stdout_hash, stdout_truncated, stdout_done = (
        stdout_capture.snapshot()
    )
    stderr, stderr_total, stderr_hash, stderr_truncated, stderr_done = (
        stderr_capture.snapshot()
    )
    return BoundedProcessResult(
        started_utc=started_utc,
        ended_utc=_utc_now(),
        duration_ns=time.monotonic_ns() - started_ns,
        exit_status=process.returncode,
        stdout=stdout,
        stderr=stderr,
        stdout_total_bytes=stdout_total,
        stderr_total_bytes=stderr_total,
        stdout_sha256=stdout_hash,
        stderr_sha256=stderr_hash,
        stdout_truncated=stdout_truncated,
        stderr_truncated=stderr_truncated,
        timed_out=timed_out,
        output_limit_exceeded=exceeded or overflow.is_set(),
        capture_complete=capture_complete and stdout_done and stderr_done,
        group_termination_attempted=termination_attempted,
        group_termination_result=termination_result,
        interruption_signal=interruption_signal,
    )


def _run_bounded_process(
    argv: tuple[str, ...],
    executable: Path,
    cwd: Path,
    timeout_seconds: int,
    max_output_bytes: int,
    environment: dict[str, str],
) -> BoundedProcessResult:
    with _DeferredTerminationSignals() as deferred:
        return _run_bounded_process_impl(
            argv,
            executable,
            cwd,
            timeout_seconds,
            max_output_bytes,
            environment,
            deferred,
        )


def _stream_record(
    payload: bytes,
    *,
    total_bytes: int,
    digest: str,
    truncated: bool,
) -> dict[str, object]:
    return {
        "captured_base64": base64.b64encode(payload).decode("ascii"),
        "captured_bytes": len(payload),
        "sha256": digest,
        "total_bytes": total_bytes,
        "truncated": truncated,
    }


def _process_record(
    result: BoundedProcessResult,
    *,
    argv: tuple[str, ...],
    executable: Path,
    cwd: Path,
    environment: dict[str, str],
) -> dict[str, object]:
    return {
        "argv": list(argv),
        "capture_complete": result.capture_complete,
        "cwd": str(cwd),
        "duration_ns": result.duration_ns,
        "ended_utc": result.ended_utc,
        "environment_sha256": _sha256_bytes(_canonical_json_bytes(environment)),
        "executable": str(executable.resolve(strict=True)),
        "exit_status": result.exit_status,
        "group_termination_attempted": result.group_termination_attempted,
        "group_termination_result": result.group_termination_result,
        "interruption_signal": result.interruption_signal,
        "output_limit_exceeded": result.output_limit_exceeded,
        "started_utc": result.started_utc,
        "stderr": _stream_record(
            result.stderr,
            total_bytes=result.stderr_total_bytes,
            digest=result.stderr_sha256,
            truncated=result.stderr_truncated,
        ),
        "stdout": _stream_record(
            result.stdout,
            total_bytes=result.stdout_total_bytes,
            digest=result.stdout_sha256,
            truncated=result.stdout_truncated,
        ),
        "timed_out": result.timed_out,
    }


def _run_checked(
    argv: tuple[str, ...],
    executable: Path,
    cwd: Path,
    environment: dict[str, str],
    *,
    journal: dict[str, object],
    probe_id: str,
    expected_stdout: bytes | None = None,
    expected_stderr: bytes = b"",
    runner: ProcessRunner = _run_bounded_process,
) -> tuple[dict[str, object], bytes]:
    result = runner(
        argv,
        executable,
        cwd,
        PROCESS_TIMEOUT_SECONDS,
        MAX_PROCESS_STREAM_BYTES,
        environment,
    )
    record = _process_record(
        result,
        argv=argv,
        executable=executable,
        cwd=cwd,
        environment=environment,
    )
    if probe_id in journal:
        raise G1LQualificationError(
            "probe-journal-duplicate",
            "runtime-probe",
            f"probe journal already contains {probe_id!r}",
        )
    journal[probe_id] = record
    if result.interruption_signal is not None:
        raise G1LQualificationError(
            "collector-interrupted",
            "collector",
            f"G1-L collector received signal {result.interruption_signal}",
        )
    if (
        result.exit_status != 0
        or not result.capture_complete
        or result.timed_out
        or result.output_limit_exceeded
        or result.group_termination_attempted
        or result.stderr != expected_stderr
        or (expected_stdout is not None and result.stdout != expected_stdout)
    ):
        raise G1LQualificationError(
            "probe-failed",
            "runtime-probe",
            f"bounded identity probe failed: {argv[0]}",
        )
    return record, result.stdout


def _git_text(*arguments: str) -> str:
    try:
        completed = subprocess.run(
            ("git", *arguments),
            cwd=REPOSITORY_ROOT,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            check=False,
            timeout=15,
            env={
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise G1LQualificationError(
            "git-observation-failed",
            "source",
            "bounded Git observation failed",
        ) from error
    if completed.returncode != 0 or completed.stderr:
        raise G1LQualificationError(
            "git-observation-failed",
            "source",
            f"Git observation failed: {' '.join(arguments)}",
        )
    if len(completed.stdout) > 2 * 1024 * 1024:
        raise G1LQualificationError(
            "git-observation-overflow",
            "source",
            f"Git observation exceeded its output bound: {' '.join(arguments)}",
        )
    return completed.stdout.decode("utf-8", errors="strict")


def _git_is_ancestor(ancestor: str, descendant: str) -> bool:
    try:
        completed = subprocess.run(
            ("git", "merge-base", "--is-ancestor", ancestor, descendant),
            cwd=REPOSITORY_ROOT,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=False,
            check=False,
            timeout=15,
            env={
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise G1LQualificationError(
            "source-ancestry-failed",
            "source",
            "source ancestry observation failed",
        ) from error
    return completed.returncode == 0


def _source_manifest_verifier() -> object:
    module_path = REPOSITORY_ROOT / "tools/build_exp016_g1_source_manifest.py"
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_g1l_source_manifest",
        module_path,
    )
    if spec is None or spec.loader is None:
        raise G1LQualificationError(
            "source-manifest-verifier-unavailable",
            "source",
            "source-manifest verifier cannot be loaded",
        )
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise G1LQualificationError(
            "source-manifest-verifier-unavailable",
            "source",
            "source-manifest verifier import failed",
        ) from error
    return module


def _tag_field(tag_contents: str, name: str, pattern: re.Pattern[str]) -> str:
    prefix = f"{name}: "
    values = [
        line.removeprefix(prefix)
        for line in tag_contents.splitlines()
        if line.startswith(prefix)
    ]
    if len(values) != 1 or pattern.fullmatch(values[0]) is None:
        raise G1LQualificationError(
            "source-tag-message-invalid",
            "source",
            f"source tag does not contain one valid {name!r} field",
        )
    return values[0]


def _source_identity(
    source_tag: str,
    frozen_contract_identity: dict[str, object],
) -> dict[str, object]:
    if source_tag != CONTRACT.EXPECTED_SOURCE_TAG:
        raise G1LQualificationError(
            "source-tag-invalid",
            "source",
            "source tag is not the exact fresh G1-S qualification tag",
        )
    head = _git_text("rev-parse", "--verify", "HEAD").strip()
    if re.fullmatch(r"[0-9a-f]{40}", head) is None:
        raise G1LQualificationError(
            "source-head-invalid",
            "source",
            "source HEAD is not one exact commit",
        )
    status = _git_text(
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
    )
    if status:
        raise G1LQualificationError(
            "source-dirty",
            "source",
            "qualifying source repository is dirty or untracked",
        )
    exact_tags = sorted(
        line for line in _git_text("tag", "--points-at", "HEAD").splitlines() if line
    )
    if exact_tags != [source_tag]:
        raise G1LQualificationError(
            "source-tag-set-mismatch",
            "source",
            "HEAD does not have exactly the requested source tag",
        )
    if _git_text("cat-file", "-t", f"refs/tags/{source_tag}").strip() != "tag":
        raise G1LQualificationError(
            "source-tag-lightweight",
            "source",
            "qualifying source tag is not annotated",
        )
    peeled = _git_text("rev-parse", f"{source_tag}^{{commit}}").strip()
    if peeled != head:
        raise G1LQualificationError(
            "source-tag-target-mismatch",
            "source",
            "qualifying source tag does not target HEAD",
        )
    source_tag_object = _git_text("rev-parse", f"refs/tags/{source_tag}").strip()
    tree = _git_text("rev-parse", "HEAD^{tree}").strip()
    try:
        ancestor = subprocess.run(
            (
                "git",
                "merge-base",
                "--is-ancestor",
                CONTRACT.G0_PARENT_COMMIT,
                head,
            ),
            cwd=REPOSITORY_ROOT,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=False,
            check=False,
            timeout=15,
            env={
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise G1LQualificationError(
            "source-ancestry-failed",
            "source",
            "source ancestry observation failed",
        ) from error
    if ancestor.returncode != 0:
        raise G1LQualificationError(
            "source-ancestry-mismatch",
            "source",
            "G0 is not an ancestor of qualifying source",
        )
    if (
        _git_text(
            "cat-file",
            "-t",
            f"refs/tags/{CONTRACT.PARENT_G1_SOURCE_TAG}",
        ).strip()
        != "tag"
        or _git_text(
            "rev-parse",
            f"refs/tags/{CONTRACT.PARENT_G1_SOURCE_TAG}",
        ).strip()
        != CONTRACT.PARENT_G1_SOURCE_TAG_OBJECT
        or _git_text(
            "rev-parse",
            f"{CONTRACT.PARENT_G1_SOURCE_TAG}^{{commit}}",
        ).strip()
        != CONTRACT.PARENT_G1_SOURCE_COMMIT
        or not _git_is_ancestor(CONTRACT.PARENT_G1_SOURCE_COMMIT, head)
    ):
        raise G1LQualificationError(
            "source-parent-g1-mismatch",
            "source",
            "frozen parent G1-S v3 custody or ancestry differs",
        )
    origin = _git_text("remote", "get-url", "origin").strip()
    if origin != CONTRACT.EXPECTED_ORIGIN:
        raise G1LQualificationError(
            "source-origin-mismatch",
            "source",
            "source repository origin differs",
        )
    manifest_path = REPOSITORY_ROOT / CONTRACT.SOURCE_MANIFEST_REPOSITORY_PATH
    manifest_payload, _, _ = _read_bounded_regular(
        manifest_path,
        maximum=4 * 1024 * 1024,
    )
    source_contract_path = (
        REPOSITORY_ROOT / CONTRACT.SOURCE_GATE_CONTRACT_REPOSITORY_PATH
    )
    source_contract_payload, _, _ = _read_bounded_regular(
        source_contract_path,
        maximum=2 * 1024 * 1024,
    )
    verifier = _source_manifest_verifier()
    try:
        manifest_header, manifest_records = verifier.parse_manifest_bytes(
            manifest_payload
        )
        verification = verifier.verify_workspace(
            REPOSITORY_ROOT,
            manifest_payload,
        )
    except Exception as error:
        raise G1LQualificationError(
            "source-manifest-mismatch",
            "source",
            "fresh G1-S source manifest does not equal the workspace",
        ) from error
    if (
        not isinstance(manifest_header, dict)
        or manifest_header.get("control_paths_excluded_from_records")
        != [
            CONTRACT.SOURCE_GATE_CONTRACT_REPOSITORY_PATH,
            CONTRACT.SOURCE_MANIFEST_REPOSITORY_PATH,
        ]
        or not isinstance(manifest_records, list)
        or not isinstance(verification, dict)
    ):
        raise G1LQualificationError(
            "source-manifest-mismatch",
            "source",
            "fresh G1-S manifest binding differs",
        )
    frozen_contract_repository_path = FROZEN_CONTRACT_PATH.relative_to(
        REPOSITORY_ROOT
    ).as_posix()
    frozen_contract_records = [
        record
        for record in manifest_records
        if isinstance(record, dict)
        and record.get("path") == frozen_contract_repository_path
    ]
    expected_contract_record = {
        "mode": "100644",
        "path": frozen_contract_repository_path,
        "sha256": frozen_contract_identity["sha256"],
        "size_bytes": frozen_contract_identity["size_bytes"],
    }
    if frozen_contract_records != [expected_contract_record]:
        raise G1LQualificationError(
            "source-manifest-contract-mismatch",
            "source",
            "fresh G1-S manifest does not bind the observed G1-L contract",
        )
    manifest_sha256 = _sha256_bytes(manifest_payload)
    source_contract_sha256 = _sha256_bytes(source_contract_payload)
    tag_contents = _git_text(
        "for-each-ref",
        "--format=%(contents)",
        f"refs/tags/{source_tag}",
    )
    hex64 = re.compile(r"[0-9a-f]{64}")
    if _tag_field(tag_contents, "source-manifest-sha256", hex64) != manifest_sha256:
        raise G1LQualificationError(
            "source-tag-manifest-mismatch",
            "source",
            "source tag manifest binding differs",
        )
    if _tag_field(tag_contents, "contract-sha256", hex64) != source_contract_sha256:
        raise G1LQualificationError(
            "source-tag-contract-mismatch",
            "source",
            "source tag G1-S contract binding differs",
        )
    source_gate_receipt_sha256 = _tag_field(
        tag_contents,
        "source-gate-receipt-sha256",
        hex64,
    )
    if tag_contents.splitlines().count("source-gate-status: qualified") != 1:
        raise G1LQualificationError(
            "source-tag-status-mismatch",
            "source",
            "source tag does not record one qualified G1-S status",
        )
    return {
        "clean": True,
        "exact_tags": exact_tags,
        "g0_is_ancestor": True,
        "g0_parent_commit": CONTRACT.G0_PARENT_COMMIT,
        "g0_parent_tag": CONTRACT.G0_PARENT_TAG,
        "g1l_contract_manifest_record": expected_contract_record,
        "head": head,
        "origin": origin,
        "parent_g1_is_ancestor": True,
        "parent_g1_source_commit": CONTRACT.PARENT_G1_SOURCE_COMMIT,
        "parent_g1_source_tag": CONTRACT.PARENT_G1_SOURCE_TAG,
        "parent_g1_source_tag_object": CONTRACT.PARENT_G1_SOURCE_TAG_OBJECT,
        "repository_root": str(REPOSITORY_ROOT),
        "requested_source_tag": source_tag,
        "source_gate_contract_path": (CONTRACT.SOURCE_GATE_CONTRACT_REPOSITORY_PATH),
        "source_gate_contract_sha256": source_contract_sha256,
        "source_gate_receipt_sha256": source_gate_receipt_sha256,
        "source_gate_status": "qualified",
        "source_manifest_entry_count": verification["entry_count"],
        "source_manifest_path": CONTRACT.SOURCE_MANIFEST_REPOSITORY_PATH,
        "source_manifest_records_sha256": verification["records_sha256"],
        "source_manifest_sha256": manifest_sha256,
        "source_manifest_size_bytes": len(manifest_payload),
        "source_manifest_workspace_equal": True,
        "source_tag_object": source_tag_object,
        "source_tag_points_to_head": True,
        "tree": tree,
    }


def _parse_os_release(payload: bytes) -> dict[str, str]:
    result: dict[str, str] = {}
    for raw_line in payload.decode("utf-8").splitlines():
        if not raw_line or raw_line.startswith("#") or "=" not in raw_line:
            continue
        key, value = raw_line.split("=", 1)
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        result[key] = value
    return result


def _host_identity() -> dict[str, object]:
    if os.name != "posix" or not sys.platform.startswith("linux"):
        raise G1LQualificationError(
            "host-platform-mismatch",
            "host",
            "G1-L qualification requires Linux/POSIX",
        )
    os_payload, _, _ = _read_bounded_regular(
        Path("/etc/os-release"),
        maximum=64 * 1024,
        follow_final_symlink=True,
    )
    os_release = _parse_os_release(os_payload)
    os_release_sha256 = _sha256_bytes(os_payload)
    python_identity = f"{platform.python_implementation()} {platform.python_version()}"
    if (
        os_release.get("ID") != CONTRACT.EXPECTED_OS_ID
        or os_release.get("VERSION_ID") != CONTRACT.EXPECTED_OS_VERSION_ID
        or os_release_sha256 != CONTRACT.EXPECTED_OS_RELEASE_SHA256
        or platform.machine() != CONTRACT.EXPECTED_ARCHITECTURE
        or python_identity != CONTRACT.EXPECTED_HOST_PYTHON
    ):
        raise G1LQualificationError(
            "host-platform-mismatch",
            "host",
            "host OS, architecture, or Python differs",
        )
    return {
        "architecture": platform.machine(),
        "hostname": platform.node(),
        "os_id": os_release["ID"],
        "os_release_sha256": os_release_sha256,
        "os_version_id": os_release["VERSION_ID"],
        "python": python_identity,
        "python_executable": str(Path(sys.executable).resolve(strict=True)),
        "uid": os.getuid(),
    }


def _dependency_identity() -> dict[str, object]:
    installed: dict[str, str] = {}
    for name, expected in CONTRACT.EXPECTED_DEPENDENCIES.items():
        try:
            observed = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError as error:
            raise G1LQualificationError(
                "dependency-missing",
                "dependencies",
                f"required host distribution is absent: {name}",
            ) from error
        if observed != expected:
            raise G1LQualificationError(
                "dependency-version-mismatch",
                "dependencies",
                f"host distribution version differs: {name}",
            )
        installed[name] = observed
    locks: list[dict[str, object]] = []
    for relative in (
        "requirements/linux-py312-dev-formal.txt",
        "requirements/linux-py312-runtime-constraints.txt",
    ):
        path = REPOSITORY_ROOT / relative
        payload, _, _ = _read_bounded_regular(path, maximum=2 * 1024 * 1024)
        locks.append(
            {
                "path": relative,
                "sha256": _sha256_bytes(payload),
                "size_bytes": len(payload),
            }
        )
    return {"installed_versions": installed, "lock_files": locks}


def _read_proc_row(pid: int) -> dict[str, object] | None:
    root = Path("/proc") / str(pid)
    try:
        stat_payload = (root / "stat").read_bytes()
        status_payload = (root / "status").read_text(encoding="ascii")
        cgroup_payload = (root / "cgroup").read_text(encoding="ascii")
    except (FileNotFoundError, ProcessLookupError, PermissionError, OSError):
        return None
    if (
        len(stat_payload) > 64 * 1024
        or len(status_payload) > 256 * 1024
        or len(cgroup_payload) > 64 * 1024
    ):
        return None
    try:
        text = stat_payload.decode("utf-8")
        left = text.index("(")
        right = text.rindex(")")
        comm = text[left + 1 : right]
        fields = text[right + 2 :].split()
        ppid = int(fields[1])
        start_ticks = int(fields[19])
        uid_line = next(
            line for line in status_payload.splitlines() if line.startswith("Uid:")
        )
        gid_line = next(
            line for line in status_payload.splitlines() if line.startswith("Gid:")
        )
        uid = int(uid_line.split()[1])
        gid = int(gid_line.split()[1])
    except (ValueError, IndexError, StopIteration):
        return None
    return {
        "cgroup": cgroup_payload.rstrip("\n"),
        "comm": comm,
        "gid": gid,
        "pid": pid,
        "ppid": ppid,
        "start_ticks": start_ticks,
        "uid": uid,
    }


def _process_census() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        if len(rows) >= MAX_PROCESS_CENSUS_ROWS:
            raise G1LQualificationError(
                "process-census-limit",
                "exclusivity",
                "process census exceeds its frozen row bound",
            )
        row = _read_proc_row(int(entry.name))
        if row is not None:
            rows.append(row)
    rows.sort(key=lambda row: (int(row["pid"]), int(row["start_ticks"])))
    return rows


def _ancestor_pids(census: list[dict[str, object]]) -> set[int]:
    parents = {int(row["pid"]): int(row["ppid"]) for row in census}
    result: set[int] = set()
    cursor = os.getpid()
    while cursor > 0 and cursor not in result:
        result.add(cursor)
        cursor = parents.get(cursor, 0)
    return result


def _descendant_pids(census: list[dict[str, object]]) -> set[int]:
    result = {os.getpid()}
    changed = True
    while changed:
        changed = False
        for row in census:
            pid = int(row["pid"])
            if int(row["ppid"]) in result and pid not in result:
                result.add(pid)
                changed = True
    return result


def _is_allowed_resident_same_uid(
    row: dict[str, object],
    by_pid: dict[int, dict[str, object]],
) -> bool:
    uid = os.getuid()
    expected_cgroup = f"0::/user.slice/user-{uid}.slice/user@{uid}.service/init.scope"
    if row["uid"] != uid or row["cgroup"] != expected_cgroup:
        return False
    if row["comm"] == "systemd":
        return row["ppid"] == 1
    if row["comm"] != "(sd-pam)":
        return False
    parent = by_pid.get(int(row["ppid"]))
    return (
        parent is not None
        and parent["uid"] == uid
        and parent["comm"] == "systemd"
        and parent["ppid"] == 1
        and parent["cgroup"] == expected_cgroup
    )


def _unexpected_same_uid(
    census: list[dict[str, object]],
) -> list[dict[str, object]]:
    permitted = _ancestor_pids(census) | _descendant_pids(census)
    uid = os.getuid()
    by_pid = {int(row["pid"]): row for row in census}
    return [
        row
        for row in census
        if row["uid"] == uid
        and row["pid"] not in permitted
        and not _is_allowed_resident_same_uid(row, by_pid)
    ]


class _ProcessExclusivityMonitor:
    """Continuously sample same-UID process exclusivity during one attempt."""

    def __init__(self) -> None:
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._thread = threading.Thread(
            target=self._run,
            name="exp016-g1l-process-monitor",
            daemon=True,
        )
        self._started_utc = ""
        self._ended_utc = ""
        self._sample_count = 0
        self._read_errors: list[str] = []
        self._unexpected: dict[tuple[int, int], dict[str, object]] = {}
        self._unexpected_overflow = False

    def _sample(self) -> None:
        try:
            census = _process_census()
            unexpected = _unexpected_same_uid(census)
        except Exception as error:
            diagnostic = f"{type(error).__name__}: {error}"
            with self._lock:
                self._sample_count += 1
                if len(self._read_errors) < MAX_MONITOR_ANOMALIES:
                    self._read_errors.append(diagnostic[:1024])
            return
        with self._lock:
            self._sample_count += 1
            for row in unexpected:
                identity = (int(row["pid"]), int(row["start_ticks"]))
                if identity in self._unexpected:
                    continue
                if len(self._unexpected) >= MAX_MONITOR_ANOMALIES:
                    self._unexpected_overflow = True
                    continue
                self._unexpected[identity] = row

    def _run(self) -> None:
        while not self._stop.wait(PROCESS_MONITOR_INTERVAL_SECONDS):
            self._sample()

    def start(self) -> None:
        self._started_utc = _utc_now()
        self._sample()
        self._thread.start()

    def stop(self) -> dict[str, object]:
        self._stop.set()
        self._thread.join(timeout=PROCESS_TERMINATION_GRACE_SECONDS)
        self._ended_utc = _utc_now()
        with self._lock:
            return {
                "ended_utc": self._ended_utc,
                "interval_milliseconds": int(PROCESS_MONITOR_INTERVAL_SECONDS * 1000),
                "read_errors": list(self._read_errors),
                "sample_count": self._sample_count,
                "started_utc": self._started_utc,
                "thread_terminated": not self._thread.is_alive(),
                "unexpected": sorted(
                    self._unexpected.values(),
                    key=lambda row: (
                        int(row["pid"]),
                        int(row["start_ticks"]),
                    ),
                ),
                "unexpected_overflow": self._unexpected_overflow,
            }


def _network_file_record(path: Path) -> dict[str, object]:
    payload, resolved = _read_bounded_stream_snapshot(
        path,
        maximum=MAX_NETWORK_RECORD_BYTES,
        follow_final_symlink=True,
    )
    return {
        "path": str(path),
        "resolved_path": str(resolved),
        "sha256": _sha256_bytes(payload),
        "size_bytes": len(payload),
    }


def _network_state() -> dict[str, object]:
    return {
        name: _network_file_record(path)
        for name, path in sorted(NETWORK_RECORD_PATHS.items())
    }


def _forbidden_environment() -> tuple[list[str], list[str]]:
    keys: list[str] = []
    aliases: list[str] = []
    for name in os.environ:
        folded = name.upper()
        if folded in {item.upper() for item in CONTRACT.ENDPOINT_ENVIRONMENT_KEYS}:
            keys.append(name)
        if folded.startswith(("APPTAINERENV_", "SINGULARITYENV_")):
            aliases.append(name)
    return sorted(keys), sorted(aliases)


def _literal_environment(run_root: Path) -> dict[str, str]:
    home = run_root / "home"
    cache = run_root / "apptainer-cache"
    temporary = run_root / "apptainer-tmp"
    for path in (home, cache, temporary):
        path.mkdir(mode=0o700)
    return {
        "APPTAINER_CACHEDIR": str(cache),
        "APPTAINER_TMPDIR": str(temporary),
        "HOME": str(home),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "TZ": "UTC",
    }


def _expected_file(
    raw: object,
    *,
    default_mode: str | None = None,
    follow_final_symlink: bool = False,
) -> dict[str, object]:
    if not isinstance(raw, dict):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "TCB file contract is not an object",
        )
    path = raw.get("path")
    size = raw.get("size_bytes")
    digest = raw.get("sha256")
    mode = raw.get("mode_octal", default_mode)
    if (
        not isinstance(path, str)
        or type(size) is not int
        or not isinstance(digest, str)
        or (mode is not None and not isinstance(mode, str))
    ):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "TCB file contract fields are invalid",
        )
    return _hash_file_identity(
        Path(path),
        expected_size=size,
        expected_sha256=digest,
        expected_mode_octal=mode,
        follow_final_symlink=follow_final_symlink,
    )


def _collect_external_tcb(
    frozen: dict[str, object],
    *,
    run_root: Path,
    environment: dict[str, str],
    journal: dict[str, object],
    runner: ProcessRunner,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    external_raw = frozen["external_tcb"]
    if not isinstance(external_raw, dict):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "external TCB contract is invalid",
        )
    sdk_directory = Path(str(external_raw["sdk_directory"]))
    try:
        sif_candidates = sorted(
            entry.name
            for entry in sdk_directory.iterdir()
            if entry.name.endswith(".sif")
        )
    except OSError as error:
        raise G1LQualificationError(
            "sdk-directory-unavailable",
            "external-tcb",
            "SDK directory cannot be enumerated",
        ) from error
    if sif_candidates != [CONTRACT.SDK_SIF_NAME]:
        raise G1LQualificationError(
            "sdk-sif-count-mismatch",
            "external-tcb",
            "SDK directory does not contain exactly one expected SIF",
        )
    observed: list[dict[str, object]] = []
    sdk_sif = _expected_file(external_raw["sdk_sif"])
    observed.append(sdk_sif)
    wrappers_raw = external_raw.get("sdk_wrappers")
    if not isinstance(wrappers_raw, list):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "SDK wrapper contract is invalid",
        )
    wrapper_by_role: dict[str, dict[str, object]] = {}
    for item in wrappers_raw:
        if not isinstance(item, dict) or not isinstance(item.get("role"), str):
            raise G1LQualificationError(
                "contract-invalid",
                "contract",
                "SDK wrapper role is invalid",
            )
        identity = _expected_file(item)
        wrapper_by_role[str(item["role"])] = identity
        observed.append(identity)
    if set(wrapper_by_role) != {"cslc", "cs_python", "sdk_debug_shell"}:
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "SDK wrapper role set differs",
        )
    version_raw = external_raw.get("version_probe")
    if not isinstance(version_raw, dict):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "version-probe contract is invalid",
        )
    version_probe_path = REPOSITORY_ROOT / str(version_raw["repository_path"])
    version_probe = _hash_file_identity(
        version_probe_path,
        expected_size=int(version_raw["size_bytes"]),
        expected_sha256=str(version_raw["sha256"]),
        expected_mode_octal=str(version_raw["mode_octal"]),
    )
    if not os.access(version_probe_path, os.X_OK):
        raise G1LQualificationError(
            "version-probe-not-executable",
            "external-tcb",
            "version-probe source is not executable",
        )
    if (
        version_probe["device"],
        version_probe["inode"],
    ) == (
        wrapper_by_role["cslc"]["device"],
        wrapper_by_role["cslc"]["inode"],
    ):
        raise G1LQualificationError(
            "version-probe-not-distinct",
            "external-tcb",
            "version probe and cslc are the same file",
        )
    observed.append(version_probe)
    version_probe_interpreter = _hash_file_identity(
        Path(str(version_raw["interpreter_path"])),
        expected_size=int(version_raw["interpreter_size_bytes"]),
        expected_sha256=str(version_raw["interpreter_sha256"]),
        expected_mode_octal=str(version_raw["interpreter_mode_octal"]),
    )
    if version_probe_interpreter["resolved_path"] != str(
        CONTRACT.VERSION_PROBE_INTERPRETER_PATH
    ):
        raise G1LQualificationError(
            "version-probe-interpreter-mismatch",
            "external-tcb",
            "version-probe interpreter resolution differs",
        )
    observed.append(version_probe_interpreter)
    apptainer_raw = external_raw.get("apptainer")
    if not isinstance(apptainer_raw, dict):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "Apptainer contract is invalid",
        )
    apptainer = _expected_file(apptainer_raw)
    observed.append(apptainer)
    config_raw = apptainer_raw.get("config_closure")
    helper_raw = apptainer_raw.get("helper_closure")
    dynamic_raw = apptainer_raw.get("dynamic_closure")
    if not all(
        isinstance(value, list) for value in (config_raw, helper_raw, dynamic_raw)
    ):
        raise G1LQualificationError(
            "contract-invalid",
            "contract",
            "Apptainer closure lists are invalid",
        )
    expected_config_paths = sorted(str(item["path"]) for item in config_raw)
    expected_helper_paths = sorted(str(item["path"]) for item in helper_raw)
    actual_config_paths = sorted(
        str(path) for path in Path("/etc/apptainer").rglob("*") if path.is_file()
    )
    actual_helper_paths = sorted(
        str(path)
        for path in Path("/usr/libexec/apptainer").rglob("*")
        if path.is_file()
    )
    if actual_config_paths != expected_config_paths:
        raise G1LQualificationError(
            "apptainer-config-closure-mismatch",
            "external-tcb",
            "Apptainer configuration closure differs",
        )
    if actual_helper_paths != expected_helper_paths:
        raise G1LQualificationError(
            "apptainer-helper-closure-mismatch",
            "external-tcb",
            "Apptainer helper closure differs",
        )
    config_files = sorted(
        (_expected_file(item) for item in config_raw),
        key=lambda item: str(item["path"]),
    )
    helper_files = sorted(
        (_expected_file(item) for item in helper_raw),
        key=lambda item: str(item["path"]),
    )
    dynamic_files = sorted(
        (_expected_file(item, follow_final_symlink=True) for item in dynamic_raw),
        key=lambda item: str(item["path"]),
    )
    observed.extend(config_files)
    observed.extend(helper_files)
    observed.extend(dynamic_files)

    apptainer_path = Path(CONTRACT.APPTAINER_PATH)
    version_process, _ = _run_checked(
        ("apptainer", "version"),
        apptainer_path,
        run_root,
        environment,
        journal=journal,
        probe_id="apptainer-version",
        expected_stdout=str(apptainer_raw["version_stdout"]).encode("ascii"),
        runner=runner,
    )
    buildcfg_process, buildcfg_stdout = _run_checked(
        ("apptainer", "buildcfg"),
        apptainer_path,
        run_root,
        environment,
        journal=journal,
        probe_id="apptainer-buildcfg",
        runner=runner,
    )
    if _sha256_bytes(buildcfg_stdout) != apptainer_raw["buildcfg_stdout_sha256"]:
        raise G1LQualificationError(
            "apptainer-buildcfg-mismatch",
            "runtime-probe",
            "Apptainer build configuration differs",
        )
    driver_hash_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        str(CONTRACT.SDK_SIF_PATH),
        "/usr/bin/sha256sum",
        str(CONTRACT.CSLC_DRIVER_INTERNAL_PATH),
    )
    driver_expected = (
        f"{CONTRACT.CSLC_DRIVER_SHA256}  {CONTRACT.CSLC_DRIVER_INTERNAL_PATH}\n"
    ).encode("ascii")
    driver_hash_process, _ = _run_checked(
        driver_hash_argv,
        apptainer_path,
        run_root,
        environment,
        journal=journal,
        probe_id="cslc-driver-hash",
        expected_stdout=driver_expected,
        runner=runner,
    )
    driver_stat_process, _ = _run_checked(
        (
            "apptainer",
            "exec",
            "--cleanenv",
            str(CONTRACT.SDK_SIF_PATH),
            "/usr/bin/stat",
            "-Lc",
            "%s %a",
            str(CONTRACT.CSLC_DRIVER_INTERNAL_PATH),
        ),
        apptainer_path,
        run_root,
        environment,
        journal=journal,
        probe_id="cslc-driver-stat",
        expected_stdout=(
            f"{CONTRACT.CSLC_DRIVER_SIZE_BYTES} {CONTRACT.CSLC_DRIVER_MODE_OCTAL}\n"
        ).encode("ascii"),
        runner=runner,
    )
    version_probe_process, _ = _run_checked(
        ("cslc-version-probe", "--version"),
        version_probe_path,
        run_root,
        environment,
        journal=journal,
        probe_id="cslc-driver-version",
        expected_stdout=CONTRACT.EXPECTED_CSLC_VERSION_STDOUT,
        runner=runner,
    )
    python_hash_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        str(CONTRACT.SDK_SIF_PATH),
        "/usr/bin/sha256sum",
        str(CONTRACT.IN_SIF_PYTHON_PATH),
    )
    python_hash_expected = (
        f"{CONTRACT.IN_SIF_PYTHON_SHA256}  {CONTRACT.IN_SIF_PYTHON_PATH}\n"
    ).encode("ascii")
    python_hash_process, _ = _run_checked(
        python_hash_argv,
        apptainer_path,
        run_root,
        environment,
        journal=journal,
        probe_id="in-sif-python-hash",
        expected_stdout=python_hash_expected,
        runner=runner,
    )
    python_stat_process, _ = _run_checked(
        (
            "apptainer",
            "exec",
            "--cleanenv",
            str(CONTRACT.SDK_SIF_PATH),
            "/usr/bin/stat",
            "-Lc",
            "%s %a",
            str(CONTRACT.IN_SIF_PYTHON_PATH),
        ),
        apptainer_path,
        run_root,
        environment,
        journal=journal,
        probe_id="in-sif-python-stat",
        expected_stdout=(
            f"{CONTRACT.IN_SIF_PYTHON_SIZE_BYTES} {CONTRACT.IN_SIF_PYTHON_MODE_OCTAL}\n"
        ).encode("ascii"),
        runner=runner,
    )
    python_resolve_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        str(CONTRACT.SDK_SIF_PATH),
        "/usr/bin/readlink",
        "-f",
        str(CONTRACT.IN_SIF_PYTHON_PATH),
    )
    python_resolve_process, _ = _run_checked(
        python_resolve_argv,
        apptainer_path,
        run_root,
        environment,
        journal=journal,
        probe_id="in-sif-python-resolve",
        expected_stdout=(f"{CONTRACT.IN_SIF_PYTHON_RESOLVED_PATH}\n".encode("ascii")),
        runner=runner,
    )
    identity_program = (
        "import platform;"
        "print(platform.python_implementation(),platform.python_version())"
    )
    python_version_argv = (
        "apptainer",
        "exec",
        "--cleanenv",
        str(CONTRACT.SDK_SIF_PATH),
        str(CONTRACT.IN_SIF_PYTHON_PATH),
        "-c",
        identity_program,
    )
    python_version_process, _ = _run_checked(
        python_version_argv,
        apptainer_path,
        run_root,
        environment,
        journal=journal,
        probe_id="in-sif-python-identity",
        expected_stdout=CONTRACT.EXPECTED_IN_SIF_PYTHON.encode("ascii"),
        runner=runner,
    )
    for identity in observed:
        _assert_identity_unchanged(identity)
    return (
        {
            "apptainer": {
                "buildcfg_process": buildcfg_process,
                "config_files": config_files,
                "dynamic_libraries": dynamic_files,
                "executable": apptainer,
                "helper_files": helper_files,
                "version_process": version_process,
            },
            "cs_python": wrapper_by_role["cs_python"],
            "cslc": wrapper_by_role["cslc"],
            "in_sif": {
                "driver_hash_process": driver_hash_process,
                "driver_path": str(CONTRACT.CSLC_DRIVER_INTERNAL_PATH),
                "driver_sha256": CONTRACT.CSLC_DRIVER_SHA256,
                "driver_size_bytes": CONTRACT.CSLC_DRIVER_SIZE_BYTES,
                "driver_stat_process": driver_stat_process,
                "python_hash_process": python_hash_process,
                "python_path": str(CONTRACT.IN_SIF_PYTHON_PATH),
                "python_resolve_process": python_resolve_process,
                "python_resolved_path": str(CONTRACT.IN_SIF_PYTHON_RESOLVED_PATH),
                "python_sha256": CONTRACT.IN_SIF_PYTHON_SHA256,
                "python_size_bytes": CONTRACT.IN_SIF_PYTHON_SIZE_BYTES,
                "python_stat_process": python_stat_process,
                "python_version_process": python_version_process,
            },
            "sdk_debug_shell": wrapper_by_role["sdk_debug_shell"],
            "sdk_directory": {
                "path": str(sdk_directory),
                "sif_candidates": sif_candidates,
            },
            "sdk_sif": sdk_sif,
            "version_probe": version_probe,
            "version_probe_interpreter": version_probe_interpreter,
            "version_probe_process": version_probe_process,
        },
        observed,
    )


def _safe_evidence_root(path: Path) -> Path:
    if not path.is_absolute():
        raise G1LQualificationError(
            "evidence-root-invalid",
            "campaign",
            "evidence root must be absolute",
        )
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        info = path.lstat()
    except OSError as error:
        raise G1LQualificationError(
            "evidence-root-invalid",
            "campaign",
            "evidence root cannot be observed",
        ) from error
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise G1LQualificationError(
            "evidence-root-invalid",
            "campaign",
            "evidence root is not a safe directory",
        )
    if stat.S_IMODE(info.st_mode) != 0o700:
        raise G1LQualificationError(
            "evidence-root-mode",
            "campaign",
            "evidence root mode is not 0700",
        )
    return path.resolve(strict=True)


def _create_run_root(evidence_root: Path, run_name: str) -> Path:
    if RUN_NAME_PATTERN.fullmatch(run_name) is None:
        raise G1LQualificationError(
            "run-name-invalid",
            "campaign",
            "run name is not a safe identifier",
        )
    run_root = evidence_root / run_name
    try:
        run_root.mkdir(mode=0o700)
    except FileExistsError as error:
        raise G1LQualificationError(
            "attempt-not-fresh",
            "campaign",
            "qualifying attempt directory already exists",
        ) from error
    if run_root.resolve(strict=True).parent != evidence_root:
        raise G1LQualificationError(
            "attempt-path-escape",
            "campaign",
            "qualifying attempt escaped evidence root",
        )
    return run_root


def _write_exclusive(path: Path, payload: bytes, mode: int = 0o600) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, mode)
    try:
        written = 0
        while written < len(payload):
            count = os.write(descriptor, payload[written:])
            if count <= 0:
                raise OSError("short write")
            written += count
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _failure_receipt(
    *,
    run_name: str,
    run_root: Path,
    started_utc: str,
    error: G1LQualificationError,
    facts: dict[str, object],
) -> dict[str, object]:
    return {
        "attempt": {
            "campaign_root": str(run_root),
            "campaign_root_mode_octal": "0700",
            "ended_utc": _utc_now(),
            "freshly_created": True,
            "one_shot_claim": facts.get("attempt_claim"),
            "qualification_class": CONTRACT.QUALIFICATION_CLASS,
            "run_name": run_name,
            "started_utc": started_utc,
        },
        "authorization": dict(CONTRACT.AUTHORIZATION_FALSE),
        "contract": facts.get("contract"),
        "dependencies": facts.get("dependencies"),
        "errors": [
            {
                "code": error.code,
                "message": error.message,
                "step": error.step,
            }
        ],
        "exclusivity": facts.get("exclusivity"),
        "external_tcb": facts.get("external_tcb"),
        "host": facts.get("host"),
        "network": facts.get("network"),
        "outcome": {
            "g1l_qualified": False,
            "next_gate": CONTRACT.NEXT_GATE,
            "reason_codes": [error.code],
            "status": CONTRACT.FAIL_STATUS,
        },
        "probes": facts["probes"],
        "schema": CONTRACT.RECEIPT_SCHEMA,
        "source": facts.get("source"),
        "version": CONTRACT.RECEIPT_VERSION,
    }


def _pass_receipt(
    *,
    run_name: str,
    run_root: Path,
    started_utc: str,
    facts: dict[str, object],
) -> dict[str, object]:
    return {
        "attempt": {
            "campaign_root": str(run_root),
            "campaign_root_mode_octal": "0700",
            "ended_utc": _utc_now(),
            "freshly_created": True,
            "one_shot_claim": facts["attempt_claim"],
            "qualification_class": CONTRACT.QUALIFICATION_CLASS,
            "run_name": run_name,
            "started_utc": started_utc,
        },
        "authorization": dict(CONTRACT.AUTHORIZATION_FALSE),
        "contract": facts["contract"],
        "dependencies": facts["dependencies"],
        "errors": [],
        "exclusivity": facts["exclusivity"],
        "external_tcb": facts["external_tcb"],
        "host": facts["host"],
        "network": facts["network"],
        "outcome": {
            "g1l_qualified": True,
            "next_gate": CONTRACT.NEXT_GATE,
            "reason_codes": [],
            "status": CONTRACT.PASS_STATUS,
        },
        "probes": facts.get("probes", {}),
        "schema": CONTRACT.RECEIPT_SCHEMA,
        "source": facts["source"],
        "version": CONTRACT.RECEIPT_VERSION,
    }


def _persist_terminal_receipt(
    *,
    run_name: str,
    run_root: Path,
    receipt_path: Path,
    digest_path: Path,
    started_utc: str,
    terminal_error: G1LQualificationError | None,
    facts: dict[str, object],
) -> G1LQualificationResult:
    if terminal_error is None:
        receipt = _pass_receipt(
            run_name=run_name,
            run_root=run_root,
            started_utc=started_utc,
            facts=facts,
        )
        try:
            CONTRACT.validate_receipt(receipt)
        except Exception as error:
            terminal_error = G1LQualificationError(
                "receipt-self-validation-failed",
                "receipt",
                f"G1-L pass receipt failed its pure contract: {error}",
            )
            receipt = _failure_receipt(
                run_name=run_name,
                run_root=run_root,
                started_utc=started_utc,
                error=terminal_error,
                facts=facts,
            )
    else:
        receipt = _failure_receipt(
            run_name=run_name,
            run_root=run_root,
            started_utc=started_utc,
            error=terminal_error,
            facts=facts,
        )
    CONTRACT.validate_receipt(receipt)
    payload = _canonical_json_bytes(receipt) + b"\n"
    digest = _sha256_bytes(payload)
    _write_exclusive(receipt_path, payload)
    _write_exclusive(
        digest_path,
        f"{digest}  {RECEIPT_NAME}\n".encode("ascii"),
    )
    passed = receipt["outcome"]["g1l_qualified"] is True
    return G1LQualificationResult(
        run_root=run_root,
        receipt_path=receipt_path,
        receipt_sha256=digest,
        status=str(receipt["outcome"]["status"]),
        exit_status=0 if passed else 1,
    )


def _postflight_and_persist(
    *,
    run_name: str,
    run_root: Path,
    receipt_path: Path,
    digest_path: Path,
    started_utc: str,
    facts: dict[str, object],
    lock_descriptor: int | None,
    process_monitor: _ProcessExclusivityMonitor | None,
    terminal_error: G1LQualificationError | None,
    deferred: _DeferredTerminationSignals,
) -> G1LQualificationResult:
    if lock_descriptor is not None and "exclusivity" in facts:
        try:
            post_census = _process_census()
            unexpected_by_identity = {
                (int(row["pid"]), int(row["start_ticks"])): row
                for row in _unexpected_same_uid(post_census)
            }
            descendant_pids = _descendant_pids(post_census) - {os.getpid()}
            for row in post_census:
                if int(row["pid"]) in descendant_pids:
                    unexpected_by_identity[
                        (int(row["pid"]), int(row["start_ticks"]))
                    ] = row
            unexpected_post = sorted(
                unexpected_by_identity.values(),
                key=lambda row: (
                    int(row["pid"]),
                    int(row["start_ticks"]),
                ),
            )
            facts["exclusivity"]["post_census"] = post_census
            facts["exclusivity"]["unexpected_post"] = unexpected_post
            facts["exclusivity"]["cleanup_verified"] = not unexpected_post
        except Exception as error:
            facts["exclusivity"]["cleanup_verified"] = False
            if terminal_error is None:
                terminal_error = G1LQualificationError(
                    "cleanup-census-failed",
                    "cleanup",
                    f"postflight process census failed: {type(error).__name__}",
                )
        else:
            if unexpected_post and terminal_error is None:
                terminal_error = G1LQualificationError(
                    "cleanup-process-residue",
                    "cleanup",
                    "unexpected process or collector descendant remains",
                )
    if "network" in facts:
        try:
            facts["network"]["post"] = _network_state()
        except Exception as error:
            if terminal_error is None:
                terminal_error = G1LQualificationError(
                    "network-postflight-failed",
                    "network",
                    f"postflight network snapshot failed: {type(error).__name__}",
                )

    if process_monitor is not None and "exclusivity" in facts:
        try:
            monitor_record = process_monitor.stop()
        except Exception as error:
            facts["exclusivity"]["cleanup_verified"] = False
            if terminal_error is None:
                terminal_error = G1LQualificationError(
                    "process-monitor-stop-failed",
                    "exclusivity",
                    f"process monitor stop failed: {type(error).__name__}",
                )
        else:
            facts["exclusivity"]["monitor"] = monitor_record
            monitor_ok = (
                monitor_record["thread_terminated"] is True
                and monitor_record["sample_count"] > 0
                and monitor_record["read_errors"] == []
                and monitor_record["unexpected"] == []
                and monitor_record["unexpected_overflow"] is False
            )
            facts["exclusivity"]["cleanup_verified"] = (
                facts["exclusivity"]["cleanup_verified"] is True and monitor_ok
            )
            if not monitor_ok and terminal_error is None:
                terminal_error = G1LQualificationError(
                    "continuous-exclusivity-failed",
                    "exclusivity",
                    "continuous same-UID process exclusivity was not demonstrated",
                )

    if deferred.interruption_signal is not None and terminal_error is None:
        terminal_error = G1LQualificationError(
            "collector-interrupted",
            "collector",
            f"G1-L collector received signal {deferred.interruption_signal}",
        )
    return _persist_terminal_receipt(
        run_name=run_name,
        run_root=run_root,
        receipt_path=receipt_path,
        digest_path=digest_path,
        started_utc=started_utc,
        terminal_error=terminal_error,
        facts=facts,
    )


def run_g1l_qualification(
    *,
    run_name: str,
    source_tag: str,
    evidence_root: Path = DEFAULT_EVIDENCE_ROOT,
    _process_runner: ProcessRunner = _run_bounded_process,
) -> G1LQualificationResult:
    """Run one retained G1-L attempt and return its terminal receipt."""

    if os.name != "posix" or not sys.platform.startswith("linux"):
        raise G1LQualificationError(
            "host-platform-mismatch",
            "preflight",
            "G1-L qualification is Linux-only",
        )
    started_utc = _utc_now()
    safe_root = _safe_evidence_root(evidence_root)
    run_root = _create_run_root(safe_root, run_name)
    receipt_path = run_root / RECEIPT_NAME
    digest_path = run_root / RECEIPT_DIGEST_NAME
    claim_path = run_root / ATTEMPT_CLAIM_NAME
    claim_payload = f"waferqeq-exp016-g1l-attempt-v1 {run_name}\n".encode("ascii")
    _write_exclusive(claim_path, claim_payload)
    facts: dict[str, object] = {
        "attempt_claim": {
            "mode_octal": "0600",
            "path": str(claim_path),
            "sha256": _sha256_bytes(claim_payload),
            "size_bytes": len(claim_payload),
        },
        "probes": {},
    }
    lock_descriptor: int | None = None
    process_monitor: _ProcessExclusivityMonitor | None = None
    terminal_error: G1LQualificationError | None = None
    previous_sigterm = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGTERM, _raise_collector_termination)
    try:
        frozen, contract_identity = _load_contract()
        facts["contract"] = contract_identity
        lock_path = safe_root / LOCK_NAME
        lock_descriptor = os.open(
            lock_path,
            os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        try:
            fcntl.flock(lock_descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise G1LQualificationError(
                "exclusive-lock-busy",
                "exclusivity",
                "compiler/simulator campaign lock is already held",
            ) from error
        lock_info = os.fstat(lock_descriptor)
        lock_path_info = lock_path.lstat()
        if (
            not stat.S_ISREG(lock_info.st_mode)
            or lock_info.st_uid != os.getuid()
            or stat.S_IMODE(lock_info.st_mode) != 0o600
            or lock_info.st_nlink != 1
            or (lock_info.st_dev, lock_info.st_ino)
            != (lock_path_info.st_dev, lock_path_info.st_ino)
        ):
            raise G1LQualificationError(
                "exclusive-lock-unsafe",
                "exclusivity",
                "compiler/simulator campaign lock identity is unsafe",
            )
        pre_census = _process_census()
        unexpected_pre = _unexpected_same_uid(pre_census)
        facts["exclusivity"] = {
            "cleanup_verified": False,
            "lock_acquired": True,
            "lock_path": str(lock_path),
            "monitor": None,
            "post_census": [],
            "pre_census": pre_census,
            "unexpected_post": [],
            "unexpected_pre": unexpected_pre,
        }
        if unexpected_pre:
            raise G1LQualificationError(
                "concurrent-process-detected",
                "exclusivity",
                "unexpected same-UID process exists on the dedicated VM",
            )
        process_monitor = _ProcessExclusivityMonitor()
        process_monitor.start()
        forbidden_keys, forbidden_aliases = _forbidden_environment()
        pre_network = _network_state()
        facts["network"] = {
            "endpoint_aliases_present": forbidden_aliases,
            "endpoint_keys_present": forbidden_keys,
            "post": {},
            "pre": pre_network,
        }
        if forbidden_keys or forbidden_aliases:
            raise G1LQualificationError(
                "endpoint-environment-present",
                "environment",
                "forbidden endpoint or container-alias environment is present",
            )
        facts["source"] = _source_identity(source_tag, contract_identity)
        facts["host"] = _host_identity()
        facts["dependencies"] = _dependency_identity()
        environment = _literal_environment(run_root)
        external_tcb, _ = _collect_external_tcb(
            frozen,
            run_root=run_root,
            environment=environment,
            journal=facts["probes"],
            runner=_process_runner,
        )
        facts["external_tcb"] = external_tcb
    except G1LQualificationError as error:
        terminal_error = error
    except KeyboardInterrupt:
        terminal_error = G1LQualificationError(
            "collector-interrupted",
            "collector",
            "G1-L collector was interrupted",
        )
    except Exception as error:
        terminal_error = G1LQualificationError(
            "unexpected-collector-error",
            "collector",
            f"{type(error).__name__}: {error}",
        )

    try:
        with _DeferredTerminationSignals() as deferred:
            return _postflight_and_persist(
                run_name=run_name,
                run_root=run_root,
                receipt_path=receipt_path,
                digest_path=digest_path,
                started_utc=started_utc,
                facts=facts,
                lock_descriptor=lock_descriptor,
                process_monitor=process_monitor,
                terminal_error=terminal_error,
                deferred=deferred,
            )
    finally:
        if lock_descriptor is not None:
            try:
                fcntl.flock(lock_descriptor, fcntl.LOCK_UN)
            finally:
                os.close(lock_descriptor)
        signal.signal(signal.SIGTERM, previous_sigterm)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run one retained Experiment016 G1-L qualification."
    )
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--source-tag", required=True)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments = _parse_args(argv)
    try:
        result = run_g1l_qualification(
            run_name=arguments.run_name,
            source_tag=arguments.source_tag,
        )
    except G1LQualificationError as error:
        print(
            f"G1-L preflight rejected: {error.code}: {error.message}", file=sys.stderr
        )
        return 2
    print(
        json.dumps(
            {
                "receipt_path": str(result.receipt_path),
                "receipt_sha256": result.receipt_sha256,
                "status": result.status,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return result.exit_status


if __name__ == "__main__":
    raise SystemExit(main())
