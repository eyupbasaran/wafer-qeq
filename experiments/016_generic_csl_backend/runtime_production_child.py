"""Hard-disabled same-process Experiment016 production child skeleton.

The script accepts one canonical request path and is directly runnable from a
read-only adapter mount.  Its schema cannot carry an authorization, SDK
object, endpoint, compiler fact, or import path.  Real actions remain absent.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import importlib.util
import os
from pathlib import Path
import stat
import sys
import time
from typing import NoReturn, Sequence


def _load_protocol_module() -> object:
    """Load the fixed sibling when invoked as a mounted script."""

    module_name = "_waferqeq_exp016_runtime_production_protocol"
    module_path = Path(__file__).resolve().with_name(
        "runtime_production_protocol.py"
    )
    specification = importlib.util.spec_from_file_location(
        module_name,
        module_path,
    )
    if specification is None or specification.loader is None:
        raise RuntimeError("fixed sibling protocol module cannot be loaded")
    module = importlib.util.module_from_spec(specification)
    sys.modules[module_name] = module
    specification.loader.exec_module(module)
    return module


if __package__:
    from . import runtime_production_protocol as _protocol
else:
    _protocol = _load_protocol_module()

ChildDiagnostic = _protocol.ChildDiagnostic
ChildStateMachine = _protocol.ChildStateMachine
MAX_REQUEST_BYTES = _protocol.MAX_REQUEST_BYTES
ProductionRequest = _protocol.ProductionRequest
ProtocolError = _protocol.ProtocolError
canonical_json_bytes = _protocol.canonical_json_bytes
request_sha256 = _protocol.request_sha256


PRODUCTION_RUNTIME_READY = False
_REQUEST_FILE_NAME = "request.json"
_CLAIM_FILE_NAME = "request.claim"


class ProductionChildError(RuntimeError):
    """Base class for child-side failures."""


class ProductionChildDisabled(ProductionChildError):
    """The child reached a real-action boundary while hard-disabled."""


class UnsafeRequestPath(ProductionChildError):
    """The request or one of its roots violates path containment."""


class RequestReplayError(ProductionChildError):
    """The one-shot local claim already exists."""


@dataclass(frozen=True, slots=True)
class _BoundRequest:
    request: object
    request_sha256: str
    request_path: Path
    campaign_root: Path


def _read_bounded_regular_file(path: Path) -> bytes:
    try:
        before = path.lstat()
    except FileNotFoundError as exc:
        raise UnsafeRequestPath("request file does not exist") from exc
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        raise UnsafeRequestPath("request must be a non-symlink regular file")
    if before.st_size > MAX_REQUEST_BYTES:
        raise UnsafeRequestPath("request exceeds the strict byte bound")
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_dev != before.st_dev
            or opened.st_ino != before.st_ino
        ):
            raise UnsafeRequestPath("request inode changed during admission")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(64 * 1024, MAX_REQUEST_BYTES + 1))
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_REQUEST_BYTES:
                raise UnsafeRequestPath("request grew beyond its byte bound")
            chunks.append(chunk)
        after = os.fstat(descriptor)
        if (
            after.st_size != opened.st_size
            or after.st_mtime_ns != opened.st_mtime_ns
        ):
            raise UnsafeRequestPath("request changed while being read")
    finally:
        os.close(descriptor)
    return b"".join(chunks)


def _require_real_directory(path: Path, name: str) -> Path:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError as exc:
        raise UnsafeRequestPath(f"{name} does not exist") from exc
    if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
        raise UnsafeRequestPath(f"{name} must be a non-symlink directory")
    return path.resolve(strict=True)


def _parse_bound_request(
    request_path: str | Path,
    *,
    now_unix_ns: int | None = None,
) -> _BoundRequest:
    if type(request_path) not in (str, type(Path())):
        raise TypeError("request_path must be an exact str or Path")
    path = Path(request_path)
    payload = _read_bounded_regular_file(path)
    request = ProductionRequest.from_bytes(
        payload,
        now_unix_ns=time.time_ns() if now_unix_ns is None else now_unix_ns,
    )
    run_root = _require_real_directory(Path(request.run_root), "run_root")
    campaign_root = _require_real_directory(
        Path(request.campaign_root), "campaign_root"
    )
    expected = campaign_root / _REQUEST_FILE_NAME
    if path.resolve(strict=True) != expected:
        raise UnsafeRequestPath("request is outside the declared campaign")
    if os.path.normpath(str(run_root)) != request.run_root:
        raise UnsafeRequestPath("run_root does not resolve to its wire path")
    if os.path.normpath(str(campaign_root)) != request.campaign_root:
        raise UnsafeRequestPath(
            "campaign_root does not resolve to its wire path"
        )
    entries = tuple(sorted(item.name for item in campaign_root.iterdir()))
    if entries != (_REQUEST_FILE_NAME,):
        raise UnsafeRequestPath(
            "campaign must contain exactly the request at child admission"
        )
    return _BoundRequest(
        request=request,
        request_sha256=request_sha256(payload),
        request_path=expected,
        campaign_root=campaign_root,
    )


def _parse_request(
    request_path: str | Path,
    *,
    now_unix_ns: int | None = None,
) -> object:
    """Compatibility test seam returning only the authority-free request."""

    return _parse_bound_request(
        request_path,
        now_unix_ns=now_unix_ns,
    ).request


def _claim_request_once(bound: _BoundRequest) -> Path:
    """Atomically claim one already-validated local campaign request."""

    if type(bound) is not _BoundRequest:
        raise TypeError("bound request has the wrong exact type")
    claim_path = bound.campaign_root / _CLAIM_FILE_NAME
    payload = canonical_json_bytes(
        {
            "nonce": bound.request.nonce,
            "request_sha256": bound.request_sha256,
            "schema": "waferqeq.exp016.production-runtime-claim.v1",
        }
    )
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(claim_path, flags, 0o600)
    except FileExistsError as exc:
        raise RequestReplayError("request already has a local claim") from exc
    try:
        written = 0
        while written < len(payload):
            count = os.write(descriptor, payload[written:])
            if count <= 0:
                raise RequestReplayError("claim write made no progress")
            written += count
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return claim_path


def _execute_same_child_contract(
    request: object,
    state: object,
) -> NoReturn:
    """Represent the exact phase order while refusing every real action."""

    if type(request) is not ProductionRequest:
        raise TypeError("request must have exact ProductionRequest type")
    if type(state) is not ChildStateMachine:
        raise TypeError("state must have exact ChildStateMachine type")
    if PRODUCTION_RUNTIME_READY is not True:
        raise ProductionChildDisabled(
            "real pristine audit/materialize/lineage/verify/untimed actions "
            "are not implemented and cannot be authorized"
        )
    raise ProductionChildDisabled("production phase implementation is absent")


def _printable_detail(error: BaseException) -> str:
    detail = " ".join(str(error).split())
    if not detail:
        detail = type(error).__name__
    while len(detail.encode("utf-8")) > 1024:
        detail = detail[:-1]
    return detail


def _failure_diagnostic(
    *,
    nonce: str,
    request_hash: str,
    state: object,
    error: BaseException,
) -> object:
    return ChildDiagnostic(
        nonce=nonce,
        request_sha256=request_hash,
        status="failed-closed",
        completed_phases=tuple(phase.value for phase in state.completed),
        failure_class=type(error).__name__,
        detail=_printable_detail(error),
    )


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--request", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Claim one request and emit only its bound non-eligible diagnostic."""

    arguments = _argument_parser().parse_args(argv)
    state = ChildStateMachine()
    nonce = "0" * 64
    request_hash = hashlib.sha256(b"unparsed-request").hexdigest()
    try:
        bound = _parse_bound_request(arguments.request)
        nonce = bound.request.nonce
        request_hash = bound.request_sha256
        _claim_request_once(bound)
        _execute_same_child_contract(bound.request, state)
    except (ProductionChildError, ProtocolError, OSError, ValueError) as exc:
        diagnostic = _failure_diagnostic(
            nonce=nonce,
            request_hash=request_hash,
            state=state,
            error=exc,
        )
        sys.stdout.buffer.write(diagnostic.to_bytes())
        sys.stdout.buffer.flush()
        return 70
    raise AssertionError("production child returned without a terminal result")


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "PRODUCTION_RUNTIME_READY",
    "ProductionChildDisabled",
    "ProductionChildError",
    "main",
]
