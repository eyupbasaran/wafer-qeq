"""Fail-closed parent skeleton for an Experiment016 production child.

The public API rejects before validation, filesystem changes, child process
construction, or SDK-related import while ``PRODUCTION_RUNTIME_READY`` is
false.  Private helpers specify a canonical one-shot request, request-bound
response, fixed shell-free argv, literal environment, output limit, and one
POSIX process-group deadline.  They are test seams, not launch alternatives.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import os
from pathlib import Path
import posixpath
import secrets
import signal
import stat
import subprocess
import threading
import time
from typing import Mapping, NoReturn, Sequence

from .runtime_production_protocol import (
    ChildDiagnostic,
    MAX_VALIDITY_NS,
    ProductionRequest,
    ProtocolError,
    request_sha256,
)


PRODUCTION_RUNTIME_READY = False
PINNED_APPTAINER = "/usr/bin/apptainer"
PINNED_SDK_SIF = (
    "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
# This remains a freeze candidate, not an authenticated production identity.
PINNED_CHILD_PYTHON_CANDIDATE = "/opt/cerebras/bin/cs_python"
_HOST_ADAPTER_DIR = Path(__file__).resolve().parent
_CONTAINER_ADAPTER_DIR = "/opt/waferqeq-exp016-adapter"
_CONTAINER_CHILD_FILE = (
    f"{_CONTAINER_ADAPTER_DIR}/runtime_production_child.py"
)
_REQUEST_FILE_NAME = "request.json"
_MIN_TIMEOUT_SECONDS = 1.0
_MAX_TIMEOUT_SECONDS = 15 * 60.0
_MIN_STREAM_BYTES = 1024
_MAX_STREAM_BYTES = 16 * 1024 * 1024
_ENDPOINT_NAMES = frozenset({"CMADDR", "CS_IP_ADDR"})
_ENDPOINT_PREFIXES = ("APPTAINERENV_", "SINGULARITYENV_")
_CLEAN_ENVIRONMENT = {
    "HOME": "/tmp/waferqeq-exp016-home",
    "LANG": "C",
    "LC_ALL": "C",
    "PATH": "/usr/bin:/bin",
    "PYTHONHASHSEED": "0",
    "TZ": "UTC",
}


class ProductionParentError(RuntimeError):
    """Base class for parent-side production adapter failures."""


class ProductionRuntimeDisabled(ProductionParentError):
    """The unvalidated production path was invoked."""


class UnsupportedProductionPlatform(ProductionParentError):
    """The process-tree guarantees are unavailable on this platform."""


class UnsafeEnvironmentError(ProductionParentError):
    """An endpoint-bearing host environment could cross the boundary."""


class UnsafeCampaignError(ProductionParentError):
    """A run or campaign path is stale, linked, or otherwise unsafe."""


class UnsafeBindPathError(ProductionParentError):
    """A host path is ambiguous in Apptainer bind grammar."""


class ChildTimeoutError(ProductionParentError):
    """The child group exceeded its single parent-owned deadline."""


class ChildOutputLimitError(ProductionParentError):
    """A child stream crossed its exact byte cap."""


class ChildProcessGroupError(ProductionParentError):
    """A child left an unexpected descendant or undrainable pipe."""


class ChildResponseError(ProductionParentError):
    """The child response is absent, malformed, or request-unbound."""


@dataclass(frozen=True, slots=True)
class SupervisedProcessResult:
    """Bounded diagnostic result that can never be execution evidence."""

    returncode: int
    stdout: bytes
    stderr: bytes
    execution_evidence_eligible: bool = field(default=False, init=False)
    timing_eligible: bool = field(default=False, init=False)


class _BoundedCollector:
    def __init__(self, maximum: int, overflow: threading.Event) -> None:
        self._maximum = maximum
        self._overflow = overflow
        self._data = bytearray()
        self.error: BaseException | None = None

    def consume(self, stream: object) -> None:
        read = getattr(stream, "read", None)
        if not callable(read):
            self.error = TypeError("child stream is not readable")
            self._overflow.set()
            return
        try:
            while True:
                chunk = read(min(64 * 1024, self._maximum + 1))
                if not chunk:
                    return
                remaining = self._maximum - len(self._data)
                if len(chunk) > remaining:
                    if remaining > 0:
                        self._data.extend(chunk[:remaining])
                    self._overflow.set()
                    return
                self._data.extend(chunk)
        except BaseException as exc:
            self.error = exc
            self._overflow.set()

    def bytes(self) -> bytes:
        return bytes(self._data)


def _reject_endpoint_environment(source: Mapping[str, str]) -> None:
    for key in source:
        if type(key) is not str:
            raise UnsafeEnvironmentError("environment keys must be strings")
        upper = key.upper()
        if upper in _ENDPOINT_NAMES:
            raise UnsafeEnvironmentError(
                f"forbidden endpoint environment variable: {key}"
            )
        for prefix in _ENDPOINT_PREFIXES:
            if (
                upper.startswith(prefix)
                and upper[len(prefix) :] in _ENDPOINT_NAMES
            ):
                raise UnsafeEnvironmentError(
                    f"forbidden endpoint alias environment variable: {key}"
                )


def _build_clean_environment(source: Mapping[str, str]) -> dict[str, str]:
    """Reject endpoint attacks, then return a literal allowlisted env."""

    _reject_endpoint_environment(source)
    return dict(_CLEAN_ENVIRONMENT)


def _require_exact_numeric_bounds(
    timeout_seconds: float,
    max_stream_bytes: int,
) -> None:
    if type(timeout_seconds) not in (int, float):
        raise TypeError("timeout_seconds must be an exact int or float")
    if not math.isfinite(timeout_seconds):
        raise ValueError("timeout_seconds must be finite")
    if not (_MIN_TIMEOUT_SECONDS <= timeout_seconds <= _MAX_TIMEOUT_SECONDS):
        raise ValueError("timeout_seconds is outside the strict bound")
    if type(max_stream_bytes) is not int:
        raise TypeError("max_stream_bytes must be an exact integer")
    if not (_MIN_STREAM_BYTES <= max_stream_bytes <= _MAX_STREAM_BYTES):
        raise ValueError("max_stream_bytes is outside the strict bound")


def _reject_linked_components(path: Path) -> None:
    for component in (path, *path.parents):
        try:
            mode = component.lstat().st_mode
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(mode):
            raise UnsafeCampaignError(
                f"linked path component is forbidden: {component}"
            )


def _require_existing_run_root(run_root: str | Path) -> Path:
    if type(run_root) not in (str, type(Path())):
        raise TypeError("run_root must be an exact str or Path")
    path = Path(run_root)
    _reject_linked_components(path)
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError as exc:
        raise UnsafeCampaignError("run_root does not exist") from exc
    if not stat.S_ISDIR(mode):
        raise UnsafeCampaignError("run_root must be a real directory")
    return path.resolve(strict=True)


def _create_fresh_campaign_root(campaign_root: str | Path) -> Path:
    if type(campaign_root) not in (str, type(Path())):
        raise TypeError("campaign_root must be an exact str or Path")
    path = Path(campaign_root)
    _reject_linked_components(path)
    if path.exists() or path.is_symlink():
        raise UnsafeCampaignError("campaign_root must not already exist")
    parent = path.parent
    _reject_linked_components(parent)
    if not parent.is_dir():
        raise UnsafeCampaignError("campaign parent must be a real directory")
    try:
        path.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise UnsafeCampaignError("campaign_root lost its freshness race") from exc
    if path.is_symlink() or not path.is_dir():
        raise UnsafeCampaignError("created campaign_root is not a real directory")
    return path.resolve(strict=True)


def _write_request_exclusive(path: Path, payload: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(path, flags, 0o600)
    try:
        written = 0
        while written < len(payload):
            count = os.write(descriptor, payload[written:])
            if count <= 0:
                raise UnsafeCampaignError("request write made no progress")
            written += count
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    mode = path.lstat().st_mode
    if not stat.S_ISREG(mode) or path.is_symlink():
        raise UnsafeCampaignError("request path is not a real regular file")


def _prepare_campaign(
    *,
    run_root: str | Path,
    campaign_root: str | Path,
    timeout_seconds: float,
    now_unix_ns: int | None = None,
) -> tuple[Path, Path, ProductionRequest]:
    """Create one fresh campaign and canonical exclusive request."""

    canonical_run = _require_existing_run_root(run_root)
    canonical_campaign = _create_fresh_campaign_root(campaign_root)
    issued = time.time_ns() if now_unix_ns is None else now_unix_ns
    if type(issued) is not int:
        raise TypeError("now_unix_ns must be an exact integer")
    validity = min(int(timeout_seconds * 1_000_000_000), MAX_VALIDITY_NS)
    request = ProductionRequest(
        nonce=secrets.token_hex(32),
        run_root=os.path.normpath(str(canonical_run)),
        campaign_root=os.path.normpath(str(canonical_campaign)),
        issued_unix_ns=issued,
        expires_unix_ns=issued + validity,
    )
    request_path = canonical_campaign / _REQUEST_FILE_NAME
    _write_request_exclusive(request_path, request.to_bytes())
    return canonical_run, request_path, request


def _safe_bind_path(path: str | os.PathLike[str], name: str) -> str:
    text = os.fspath(path)
    if type(text) is not str or not text.startswith("/"):
        raise UnsafeBindPathError(f"{name} must be an absolute POSIX path")
    if any(character in text for character in (":", ",", "\n", "\r", "\x00")):
        raise UnsafeBindPathError(
            f"{name} contains an Apptainer bind delimiter"
        )
    if "\\" in text or posixpath.normpath(text) != text:
        raise UnsafeBindPathError(f"{name} is not a normalized POSIX path")
    return text


def _build_child_argv(
    *,
    run_root: str | os.PathLike[str],
    campaign_root: str | os.PathLike[str],
    request_path: str | os.PathLike[str],
    adapter_root: str | os.PathLike[str] | None = None,
) -> tuple[str, ...]:
    """Return the exact shell-free, delimiter-safe candidate argv."""

    run = _safe_bind_path(run_root, "run_root")
    campaign = _safe_bind_path(campaign_root, "campaign_root")
    request = _safe_bind_path(request_path, "request_path")
    adapter = _safe_bind_path(
        _HOST_ADAPTER_DIR if adapter_root is None else adapter_root,
        "adapter_root",
    )
    if posixpath.dirname(request) != campaign:
        raise UnsafeBindPathError("request is not directly in campaign_root")
    return (
        PINNED_APPTAINER,
        "exec",
        "--cleanenv",
        "--containall",
        "--no-home",
        "--pwd",
        run,
        "--bind",
        f"{run}:{run}:ro",
        "--bind",
        f"{campaign}:{campaign}:rw",
        "--bind",
        f"{adapter}:{_CONTAINER_ADAPTER_DIR}:ro",
        PINNED_SDK_SIF,
        PINNED_CHILD_PYTHON_CANDIDATE,
        _CONTAINER_CHILD_FILE,
        "--request",
        request,
    )


def _posix_group_exists(process_group: int) -> bool:
    try:
        os.killpg(process_group, 0)
    except ProcessLookupError:
        return False
    return True


def _terminate_posix_group(
    process_group: int,
    process: subprocess.Popen[bytes],
    *,
    deadline: float,
    allow_term_grace: bool,
) -> None:
    """Terminate one session without adding a second timeout budget."""

    if allow_term_grace and time.monotonic() < deadline:
        try:
            os.killpg(process_group, signal.SIGTERM)
        except ProcessLookupError:
            pass
        grace_end = min(deadline, time.monotonic() + 0.2)
        while time.monotonic() < grace_end and _posix_group_exists(
            process_group
        ):
            pause = grace_end - time.monotonic()
            if pause <= 0:
                break
            time.sleep(min(0.01, pause))
    if _posix_group_exists(process_group):
        try:
            os.killpg(process_group, signal.SIGKILL)
        except ProcessLookupError:
            pass
    remaining = deadline - time.monotonic()
    if remaining > 0 and process.poll() is None:
        try:
            process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            pass


def _run_supervised(
    argv: Sequence[str],
    *,
    cwd: Path,
    environment: Mapping[str, str],
    timeout_seconds: float,
    max_stream_bytes: int,
) -> SupervisedProcessResult:
    """Run one POSIX child group under one deadline and exact stream caps."""

    if os.name != "posix":
        raise UnsupportedProductionPlatform(
            "process-group supervision is production-defined only on POSIX"
        )
    if type(argv) not in (tuple, list) or not argv:
        raise TypeError("argv must be a nonempty exact tuple or list")
    if any(type(item) is not str or "\x00" in item for item in argv):
        raise TypeError("argv entries must be exact NUL-free strings")
    if type(timeout_seconds) not in (int, float) or not math.isfinite(
        timeout_seconds
    ):
        raise TypeError("timeout_seconds must be finite")
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    if type(max_stream_bytes) is not int or max_stream_bytes <= 0:
        raise ValueError("max_stream_bytes must be a positive exact integer")

    deadline = time.monotonic() + timeout_seconds
    process = subprocess.Popen(
        list(argv),
        cwd=str(cwd),
        env=dict(environment),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=False,
        close_fds=True,
        start_new_session=True,
    )
    process_group = process.pid
    assert process.stdout is not None
    assert process.stderr is not None
    overflow = threading.Event()
    stdout = _BoundedCollector(max_stream_bytes, overflow)
    stderr = _BoundedCollector(max_stream_bytes, overflow)
    threads = (
        threading.Thread(
            target=stdout.consume,
            args=(process.stdout,),
            daemon=True,
        ),
        threading.Thread(
            target=stderr.consume,
            args=(process.stderr,),
            daemon=True,
        ),
    )
    for thread in threads:
        thread.start()

    failure: ProductionParentError | None = None
    while True:
        if overflow.is_set():
            failure = ChildOutputLimitError(
                "child output crossed an exact stream cap"
            )
            _terminate_posix_group(
                process_group,
                process,
                deadline=deadline,
                allow_term_grace=True,
            )
            break
        if process.poll() is not None and all(
            not thread.is_alive() for thread in threads
        ):
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            failure = ChildTimeoutError(
                "child group exceeded its single deadline"
            )
            _terminate_posix_group(
                process_group,
                process,
                deadline=deadline,
                allow_term_grace=False,
            )
            break
        overflow.wait(min(0.01, remaining))

    for thread in threads:
        remaining = max(0.0, deadline - time.monotonic())
        thread.join(timeout=remaining)
    if any(thread.is_alive() for thread in threads):
        _terminate_posix_group(
            process_group,
            process,
            deadline=deadline,
            allow_term_grace=False,
        )
        process.stdout.close()
        process.stderr.close()
        if failure is None:
            failure = ChildProcessGroupError(
                "child pipes remained open at the single deadline"
            )
    else:
        process.stdout.close()
        process.stderr.close()

    if failure is not None:
        raise failure
    if stdout.error is not None or stderr.error is not None:
        raise ChildProcessGroupError("bounded stream reader failed")
    if _posix_group_exists(process_group):
        _terminate_posix_group(
            process_group,
            process,
            deadline=deadline,
            allow_term_grace=True,
        )
        raise ChildProcessGroupError(
            "direct child exited while an unexpected descendant remained"
        )
    returncode = process.poll()
    if type(returncode) is not int:
        raise ChildProcessGroupError("direct child was not reaped")
    return SupervisedProcessResult(
        returncode=returncode,
        stdout=stdout.bytes(),
        stderr=stderr.bytes(),
    )


def _validate_child_response(
    result: SupervisedProcessResult,
    request: ProductionRequest,
) -> ChildDiagnostic:
    """Authenticate the exact request-bound fail-closed child response."""

    if type(result) is not SupervisedProcessResult:
        raise ChildResponseError("child result has the wrong exact type")
    if type(request) is not ProductionRequest:
        raise ChildResponseError("request has the wrong exact type")
    if result.returncode != 70 or result.stderr != b"":
        raise ChildResponseError("child exit/status streams are not exact")
    try:
        return ChildDiagnostic.from_bytes(
            result.stdout,
            expected_nonce=request.nonce,
            expected_request_sha256=request_sha256(request.to_bytes()),
        )
    except ProtocolError as exc:
        raise ChildResponseError("child response failed authentication") from exc


def run_production_runtime(
    *,
    run_root: str | Path,
    campaign_root: str | Path,
    timeout_seconds: float,
    max_stream_bytes: int,
) -> NoReturn:
    """Run only after a future reviewed commit lifts every hard gate."""

    if PRODUCTION_RUNTIME_READY is not True:
        raise ProductionRuntimeDisabled(
            "Experiment016 production runtime is hard-disabled: exact SDK "
            "child identity, inode-pinned POSIX traversal, and real "
            "audit/runtime integration remain unfrozen"
        )

    if os.name != "posix":
        raise UnsupportedProductionPlatform(
            "Experiment016 production runtime requires POSIX"
        )
    _require_exact_numeric_bounds(timeout_seconds, max_stream_bytes)
    environment = _build_clean_environment(os.environ)
    canonical_run, request_path, request = _prepare_campaign(
        run_root=run_root,
        campaign_root=campaign_root,
        timeout_seconds=timeout_seconds,
    )
    argv = _build_child_argv(
        run_root=canonical_run,
        campaign_root=request_path.parent,
        request_path=request_path,
    )
    result = _run_supervised(
        argv,
        cwd=canonical_run,
        environment=environment,
        timeout_seconds=timeout_seconds,
        max_stream_bytes=max_stream_bytes,
    )
    _validate_child_response(result, request)
    raise ProductionRuntimeDisabled(
        "child returned only authenticated fail-closed diagnostics"
    )


__all__ = [
    "PRODUCTION_RUNTIME_READY",
    "ProductionParentError",
    "ProductionRuntimeDisabled",
    "run_production_runtime",
]
