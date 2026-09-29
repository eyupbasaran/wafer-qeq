"""Bounded, development-only compiler receipt for Experiment016.

The wrapper itself makes no Cerebras runtime, Fabric Simulator, or WSE call.
It does execute the resolved ``cslc`` without an OS sandbox, however; an
arbitrary compiler may spawn processes or contact networks.  Every emitted
receipt is compiler-untrusted, independently unaudited, and
execution-ineligible.
"""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
from typing import Callable

from .emit_line_image import emit_source_package


RECEIPT_SCHEMA = "waferqeq.experiment016.development-compile-receipt"
RECEIPT_VERSION = 3
SOURCE_PACKAGE_SCHEMA = "waferqeq.experiment016.source-package.v2"
RUN_NAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")

CSLC_DRIVER_INTERNAL_PATH = (
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/"
    "bin/cslc-driver"
)
DOCUMENTED_VERSION_ARGV = (
    "cslc-driver",
    "--version",
)
DEFAULT_VERSION_PROBE_ARGUMENTS = DOCUMENTED_VERSION_ARGV[1:]
EXPECTED_CSLC_VERSION_STDOUT = b"CSL version 2.10 (Cerebras SDK)\n"

DOCUMENTED_ARGV = (
    "cslc",
    "./layout.csl",
    "--arch=wse3",
    "--fabric-dims=10,3",
    "--fabric-offsets=4,1",
    "--params=width:3,height:1,REDUCE_COLOR_ID:8",
    "--memcpy",
    "--channels=1",
    "--width-west-buf=0",
    "--width-east-buf=0",
    "-o",
    "out",
    "--out-routes",
)

FROZEN_PACKAGE_MANIFEST_SHA256 = (
    "0ae930842692a605de62a9232d40fc782265d8e2d2bb23b32d19561118dc1b0f"
)
FROZEN_COMPILE_REQUEST_SHA256 = (
    "79d507027842d9da1b563fdff8a4e7538b10a4028fd15cdbb8754d6a0bfb937d"
)
FROZEN_IMAGE_SHA256 = (
    "363652048897ee769d4e3e4b6872e4041db65a855f44d60c5430ab8a627bf41a"
)
FROZEN_DEVICE_PROGRAM_SHA256 = (
    "f1a6ad00add251bba20ec4cab7a9f14feaec12d7eda97e6682e88b9d8f05df7a"
)

# This closure intentionally excludes this receipt wrapper, whose own bytes
# are recorded in every receipt.  It covers every source used to construct
# the package, the disabled run plan, and the exact vendored compile inputs.
FROZEN_SOURCE_SHA256 = {
    "experiments/006_cho105_sparse_wse/third_party/"
    "cerebras_allreduce/LICENSE": (
        "c95bae1d1ce0235ecccd3560b772ec1efb97f348a79f0fbe0a634f0c2ccefe2c"
    ),
    "experiments/006_cho105_sparse_wse/third_party/"
    "cerebras_allreduce/NOTICE": (
        "4d11985db5d873fea6df34936daca4e69fa0e57bf10ab4a35e16aba91e7a4448"
    ),
    "experiments/006_cho105_sparse_wse/third_party/"
    "cerebras_allreduce/layout.csl": (
        "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3"
    ),
    "experiments/006_cho105_sparse_wse/third_party/"
    "cerebras_allreduce/pe.csl": (
        "6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb"
    ),
    "experiments/016_generic_csl_backend/__init__.py": (
        "a2e9d1ad7c1ecfebc0de82bf234caec3ef302f0decc908d8b4ec5d0f1c4c765a"
    ),
    "experiments/016_generic_csl_backend/abi.py": (
        "af11216bcd4f160a473f90d2d814163bb73e5a9988d8e0b2a9f0157c28d1ace7"
    ),
    "experiments/016_generic_csl_backend/emit_line_image.py": (
        "5bf165d40e38131a346d534bf7718381134fe4913341fb49fffdcd8849e522ca"
    ),
    "experiments/016_generic_csl_backend/layout.csl": (
        "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32"
    ),
    "experiments/016_generic_csl_backend/lowering.py": (
        "607575405ec18a945e5e66c9d0eded6b30960120e35120493b02278ce63dcf27"
    ),
    "experiments/016_generic_csl_backend/pe.csl": (
        "84f333779d364a6bfbd16066d4441a602f0d5e25932e6d9759497d7cd974d6ed"
    ),
    "experiments/016_generic_csl_backend/replay.py": (
        "51014e12dde94baff3653cd0bbe3008b78350a6b606df2fe44797d8576d13ea0"
    ),
    "experiments/016_generic_csl_backend/run_line.py": (
        "340dceaff1fd4851f0d391f6886eaa4b41e7f58fe88702691dd1fac669b46a8a"
    ),
    "experiments/016_generic_csl_backend/verify.py": (
        "10f4d2ed775949ad541b1cf8f09031c17c587bf10b5096fd95d18b0db6dde2fa"
    ),
}

RECORDED_ENVIRONMENT_KEYS = (
    "CEREBRAS_INSTALL_PATH",
    "CPATH",
    "CSL_SDK_PATH",
    "LD_LIBRARY_PATH",
    "LIBRARY_PATH",
    "PATH",
    "PYTHONPATH",
    "VIRTUAL_ENV",
)

ENDPOINT_ENVIRONMENT_KEYS = (
    "CMADDR",
    "CS_IP_ADDR",
)

_POSIX_PROCESS_GROUPS = os.name == "posix"


class DevelopmentCompileError(RuntimeError):
    """Base class for a fail-closed development compile error."""


class FrozenSourceError(DevelopmentCompileError):
    """The checked-in compile closure differs from the frozen candidate."""


class WorkspaceError(DevelopmentCompileError):
    """The caller-selected workspace or fresh run path is unsafe."""


class PackageVerificationError(DevelopmentCompileError):
    """The emitted source package is incomplete, stale, or mutated."""


class CompilerResolutionError(DevelopmentCompileError):
    """The requested cslc executable cannot be resolved safely."""


class TreeInventoryError(DevelopmentCompileError):
    """A file tree contains an unsafe or unbounded entry."""


@dataclass(frozen=True, slots=True)
class BoundedProcessResult:
    """Exact bounded-process observation used by the receipt."""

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


@dataclass(frozen=True, slots=True)
class DevelopmentCompileResult:
    """Location and high-level outcome of one retained receipt."""

    run_root: Path
    receipt_path: Path
    receipt_sha256: str
    outcome: str
    wrapper_exit_status: int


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


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    record: dict[str, object] = {}
    for key, value in pairs:
        if key in record:
            raise PackageVerificationError(f"duplicate JSON field {key!r}")
        record[key] = value
    return record


def _reject_constant(value: str) -> None:
    raise PackageVerificationError(f"non-finite JSON value {value!r}")


def _strict_json(payload: bytes, *, context: str) -> dict[str, object]:
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise PackageVerificationError(f"{context} is not ASCII") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, TypeError) as error:
        raise PackageVerificationError(f"{context} is invalid JSON") from error
    if not isinstance(value, dict):
        raise PackageVerificationError(f"{context} is not a JSON object")
    return value


def _is_reparse(path: Path) -> bool:
    return _stat_is_reparse(path.lstat())


def _stat_is_reparse(info: os.stat_result) -> bool:
    attributes = getattr(info, "st_file_attributes", 0)
    marker = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(attributes & marker)


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int]:
    mtime_ns = getattr(info, "st_mtime_ns", int(info.st_mtime * 1_000_000_000))
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_size),
        int(mtime_ns),
    )


def _require_safe_relative(name: str) -> PurePosixPath:
    parsed = PurePosixPath(name)
    if (
        not name
        or "\\" in name
        or parsed.is_absolute()
        or ".." in parsed.parts
        or "." in parsed.parts
        or str(parsed) != name
    ):
        raise TreeInventoryError(f"unsafe relative path {name!r}")
    return parsed


def _require_under(path: Path, parent: Path, *, context: str) -> Path:
    resolved = path.resolve(strict=True)
    try:
        resolved.relative_to(parent)
    except ValueError as error:
        raise TreeInventoryError(f"{context} escapes its trusted root") from error
    return resolved


def _observe_regular_file(
    path: Path,
    *,
    parent: Path,
    max_bytes: int | None,
    capture: bool,
    expected_lstat: os.stat_result | None = None,
) -> tuple[int, str, bytes | None]:
    if max_bytes is not None and max_bytes < 0:
        raise ValueError("file byte bound must be nonnegative")
    before = path.lstat() if expected_lstat is None else expected_lstat
    if stat.S_ISLNK(before.st_mode) or _stat_is_reparse(before):
        raise TreeInventoryError(f"symlink or reparse point is forbidden: {path}")
    if not stat.S_ISREG(before.st_mode):
        raise TreeInventoryError(f"non-regular file is forbidden: {path}")
    if max_bytes is not None and before.st_size > max_bytes:
        raise TreeInventoryError(f"file exceeds the remaining byte bound: {path}")
    _require_under(path, parent, context=str(path))
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    digest = hashlib.sha256()
    size = 0
    payload = bytearray() if capture else None
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            raise TreeInventoryError(f"opened object is not regular: {path}")
        if _stat_identity(opened) != _stat_identity(before):
            raise TreeInventoryError(f"file identity changed before read: {path}")
        expected_size = int(before.st_size)
        while size < expected_size:
            remaining = expected_size - size
            if max_bytes is not None:
                remaining = min(remaining, max_bytes - size)
            chunk = os.read(descriptor, min(1 << 20, remaining))
            if not chunk:
                raise TreeInventoryError(f"file ended before its lstat size: {path}")
            size += len(chunk)
            digest.update(chunk)
            if payload is not None:
                payload.extend(chunk)
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after_path = path.lstat()
    except FileNotFoundError as error:
        raise TreeInventoryError(f"file disappeared while hashing: {path}") from error
    identity_before = _stat_identity(before)
    if (
        identity_before != _stat_identity(after_open)
        or identity_before != _stat_identity(after_path)
    ):
        raise TreeInventoryError(f"file changed while hashing: {path}")
    if size != before.st_size:
        raise TreeInventoryError(f"file size changed while hashing: {path}")
    return size, digest.hexdigest(), bytes(payload) if payload is not None else None


def _hash_regular_file(
    path: Path,
    *,
    parent: Path,
    max_bytes: int | None = None,
    expected_lstat: os.stat_result | None = None,
) -> tuple[int, str]:
    size, digest, _ = _observe_regular_file(
        path,
        parent=parent,
        max_bytes=max_bytes,
        capture=False,
        expected_lstat=expected_lstat,
    )
    return size, digest


def _read_regular_file(
    path: Path,
    *,
    parent: Path,
    max_bytes: int | None = None,
) -> bytes:
    _, _, payload = _observe_regular_file(
        path,
        parent=parent,
        max_bytes=max_bytes,
        capture=True,
    )
    assert payload is not None
    return payload


def _tree_digest(files: tuple[dict[str, object], ...]) -> str:
    return _sha256_bytes(_canonical_json_bytes(list(files)))


def _inventory_tree(
    root: Path,
    *,
    max_entries: int,
    max_total_bytes: int,
    exclude_top_level: frozenset[str] = frozenset(),
) -> tuple[tuple[dict[str, object], ...], str, int]:
    if max_entries <= 0 or max_total_bytes <= 0:
        raise ValueError("tree inventory bounds must be positive")
    root_stat = root.lstat()
    if (
        stat.S_ISLNK(root_stat.st_mode)
        or _stat_is_reparse(root_stat)
        or not stat.S_ISDIR(root_stat.st_mode)
    ):
        raise TreeInventoryError(f"tree root is not a safe directory: {root}")
    resolved_root = root.resolve(strict=True)
    candidates: list[tuple[str, Path, os.stat_result]] = []
    declared_total_bytes = 0
    total_entries = 0
    for directory, names, filenames in os.walk(root, followlinks=False):
        names.sort()
        filenames.sort()
        directory_path = Path(directory)
        if directory_path == root:
            names[:] = [name for name in names if name not in exclude_top_level]
            filenames = [
                name for name in filenames if name not in exclude_top_level
            ]
        total_entries += len(names) + len(filenames)
        if total_entries > max_entries:
            raise TreeInventoryError("tree exceeds the total-entry bound")
        _require_under(
            directory_path,
            resolved_root,
            context=f"directory {directory_path}",
        )
        kept_names: list[str] = []
        for name in names:
            candidate = directory_path / name
            relative = candidate.relative_to(root).as_posix()
            _require_safe_relative(relative)
            info = candidate.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                or _stat_is_reparse(info)
                or not stat.S_ISDIR(info.st_mode)
            ):
                raise TreeInventoryError(
                    f"unsafe directory entry in tree: {candidate}"
                )
            kept_names.append(name)
        names[:] = kept_names
        for name in filenames:
            candidate = directory_path / name
            relative = candidate.relative_to(root).as_posix()
            _require_safe_relative(relative)
            info = candidate.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                or _stat_is_reparse(info)
                or not stat.S_ISREG(info.st_mode)
            ):
                raise TreeInventoryError(
                    f"unsafe file entry in tree: {candidate}"
                )
            declared_total_bytes += int(info.st_size)
            if declared_total_bytes > max_total_bytes:
                raise TreeInventoryError("tree exceeds the byte-count bound")
            candidates.append((relative, candidate, info))

    records: list[dict[str, object]] = []
    total_bytes = 0
    for relative, candidate, info in sorted(candidates, key=lambda item: item[0]):
        remaining_bytes = max_total_bytes - total_bytes
        size, digest = _hash_regular_file(
                candidate,
                parent=resolved_root,
                max_bytes=remaining_bytes,
                expected_lstat=info,
        )
        total_bytes += size
        records.append(
            {
                "path": relative,
                "sha256": digest,
                "size_bytes": size,
            }
        )
    canonical = tuple(records)
    return canonical, _tree_digest(canonical), total_bytes


def _repository_root() -> Path:
    return Path(__file__).resolve(strict=True).parents[2]


def verify_frozen_source_closure() -> tuple[tuple[dict[str, object], ...], str]:
    """Verify every frozen source byte before package generation or cslc."""

    root = _repository_root()
    records: list[dict[str, object]] = []
    for name, expected_digest in sorted(FROZEN_SOURCE_SHA256.items()):
        relative = _require_safe_relative(name)
        path = root.joinpath(*relative.parts)
        try:
            size, observed = _hash_regular_file(path, parent=root)
        except (FileNotFoundError, TreeInventoryError) as error:
            raise FrozenSourceError(f"frozen source is unsafe or absent: {name}") from error
        if observed != expected_digest:
            raise FrozenSourceError(
                f"frozen source digest differs for {name}: {observed}"
            )
        records.append(
            {
                "path": name,
                "sha256": observed,
                "size_bytes": size,
            }
        )
    canonical = tuple(records)
    return canonical, _tree_digest(canonical)


def _verify_source_package(
    root: Path,
    *,
    max_entries: int,
    max_total_bytes: int,
) -> tuple[tuple[dict[str, object], ...], str, int]:
    manifest_path = root / "manifest.json"
    manifest_payload = _read_regular_file(
        manifest_path,
        parent=root.resolve(strict=True),
        max_bytes=max_total_bytes,
    )
    manifest_digest = _sha256_bytes(manifest_payload)
    if manifest_digest != FROZEN_PACKAGE_MANIFEST_SHA256:
        raise PackageVerificationError(
            f"source-package manifest differs: {manifest_digest}"
        )
    manifest = _strict_json(manifest_payload, context="source-package manifest")
    if manifest.get("schema") != SOURCE_PACKAGE_SCHEMA:
        raise PackageVerificationError("source-package schema differs")
    if manifest.get("launch_enabled") is not False:
        raise PackageVerificationError("source package unexpectedly enables launch")
    if manifest.get("image_sha256") != FROZEN_IMAGE_SHA256:
        raise PackageVerificationError("source-package image digest differs")
    if manifest.get("device_program_sha256") != FROZEN_DEVICE_PROGRAM_SHA256:
        raise PackageVerificationError("source-package device digest differs")

    files, _, _ = _inventory_tree(
        root,
        max_entries=max_entries,
        max_total_bytes=max_total_bytes,
        exclude_top_level=frozenset({"manifest.json"}),
    )
    actual = {
        str(item["path"]): str(item["sha256"])
        for item in files
    }
    listed = manifest.get("files")
    if not isinstance(listed, list):
        raise PackageVerificationError("source-package files are not an array")
    expected: dict[str, str] = {}
    for item in listed:
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise PackageVerificationError("invalid source-package file record")
        name = item["path"]
        digest = item["sha256"]
        if not isinstance(name, str) or not isinstance(digest, str):
            raise PackageVerificationError("invalid source-package file identity")
        _require_safe_relative(name)
        if name in expected:
            raise PackageVerificationError("duplicate source-package path")
        expected[name] = digest
    if actual != expected:
        raise PackageVerificationError("source-package inventory differs")

    compile_request_path = root / "compile-request.json"
    compile_payload = _read_regular_file(
        compile_request_path,
        parent=root.resolve(strict=True),
        max_bytes=max_total_bytes,
    )
    if _sha256_bytes(compile_payload) != FROZEN_COMPILE_REQUEST_SHA256:
        raise PackageVerificationError("compile request digest differs")
    compile_request = _strict_json(
        compile_payload,
        context="compile request",
    )
    if compile_request.get("argv") != list(DOCUMENTED_ARGV):
        raise PackageVerificationError("compile argv differs")
    if compile_request.get("working_directory") != ".":
        raise PackageVerificationError("compile working directory differs")
    if compile_request.get("execution_authorized") is not False:
        raise PackageVerificationError("compile request authorizes execution")

    line_image = _strict_json(
        _read_regular_file(
            root / "line-image.json",
            parent=root.resolve(strict=True),
            max_bytes=max_total_bytes,
        ),
        context="line image",
    )
    if line_image.get("image_sha256") != FROZEN_IMAGE_SHA256:
        raise PackageVerificationError("line-image digest differs")
    if line_image.get("device_program_sha256") != FROZEN_DEVICE_PROGRAM_SHA256:
        raise PackageVerificationError("line-image device digest differs")

    complete, tree_digest, total_bytes = _inventory_tree(
        root,
        max_entries=max_entries,
        max_total_bytes=max_total_bytes,
    )
    return complete, tree_digest, total_bytes


def _safe_workspace(workspace: Path, run_name: str) -> tuple[Path, Path]:
    if RUN_NAME_PATTERN.fullmatch(run_name) is None:
        raise WorkspaceError("run_name must be a safe 1-128 character identifier")
    try:
        workspace_info = workspace.lstat()
    except FileNotFoundError as error:
        raise WorkspaceError("workspace does not exist") from error
    if (
        stat.S_ISLNK(workspace_info.st_mode)
        or _is_reparse(workspace)
        or not stat.S_ISDIR(workspace_info.st_mode)
    ):
        raise WorkspaceError("workspace must be a non-symlink directory")
    resolved_workspace = workspace.resolve(strict=True)
    run_root = resolved_workspace / run_name
    if run_root.exists() or run_root.is_symlink():
        raise WorkspaceError("development run directory must be fresh")
    run_root.mkdir(mode=0o700)
    if run_root.resolve(strict=True).parent != resolved_workspace:
        raise WorkspaceError("development run directory escaped the workspace")
    return resolved_workspace, run_root


def _resolve_cslc(requested: str | Path | None) -> tuple[str, Path]:
    if requested is None:
        launcher = shutil.which("cslc")
        if launcher is None:
            raise CompilerResolutionError("cslc is not on PATH")
        requested_text = "cslc"
        candidate = Path(launcher)
    else:
        requested_text = os.fspath(requested)
        candidate = Path(requested_text)
        if not candidate.is_absolute():
            raise CompilerResolutionError("explicit cslc path must be absolute")
    try:
        resolved = candidate.resolve(strict=True)
        info = resolved.lstat()
    except FileNotFoundError as error:
        raise CompilerResolutionError("cslc path does not exist") from error
    if (
        stat.S_ISLNK(info.st_mode)
        or _is_reparse(resolved)
        or not stat.S_ISREG(info.st_mode)
    ):
        raise CompilerResolutionError("resolved cslc is not a regular file")
    if os.name != "nt" and not os.access(resolved, os.X_OK):
        raise CompilerResolutionError("resolved cslc is not executable")
    return requested_text, resolved


def _resolve_cslc_version_probe(
    requested: str | Path | None,
) -> tuple[str, Path]:
    """Resolve the explicit host launcher for the in-SIF driver probe."""

    if requested is None:
        raise CompilerResolutionError(
            "explicit cslc version-probe launcher path is required"
        )
    requested_text = os.fspath(requested)
    candidate = Path(requested_text)
    if not candidate.is_absolute():
        raise CompilerResolutionError(
            "explicit cslc version-probe launcher path must be absolute"
        )
    try:
        resolved = candidate.resolve(strict=True)
        info = resolved.lstat()
    except FileNotFoundError as error:
        raise CompilerResolutionError(
            "cslc version-probe launcher path does not exist"
        ) from error
    if (
        stat.S_ISLNK(info.st_mode)
        or _is_reparse(resolved)
        or not stat.S_ISREG(info.st_mode)
    ):
        raise CompilerResolutionError(
            "resolved cslc version-probe launcher is not a regular file"
        )
    if os.name != "nt" and not os.access(resolved, os.X_OK):
        raise CompilerResolutionError(
            "resolved cslc version-probe launcher is not executable"
        )
    return requested_text, resolved


def _compiler_identity_snapshot(path: Path) -> dict[str, object]:
    """Return a canonical, nonthrowing executable identity observation."""

    unavailable: dict[str, object] = {
        "available": False,
        "device": None,
        "error": None,
        "inode": None,
        "mtime_ns": None,
        "sha256": None,
        "size_bytes": None,
    }
    try:
        info = path.lstat()
        size, digest = _hash_regular_file(
            path,
            parent=path.parent,
            expected_lstat=info,
        )
    except FileNotFoundError:
        unavailable["error"] = "absent"
        return unavailable
    except TreeInventoryError:
        unavailable["error"] = "unsafe-or-unstable"
        return unavailable
    except OSError:
        unavailable["error"] = "os-error"
        return unavailable
    except Exception:
        unavailable["error"] = "observation-error"
        return unavailable
    identity = _stat_identity(info)
    return {
        "available": True,
        "device": identity[0],
        "error": None,
        "inode": identity[1],
        "mtime_ns": identity[3],
        "sha256": digest,
        "size_bytes": size,
    }


def _compiler_environment(
    source: dict[str, str] | None = None,
) -> dict[str, str]:
    environment = dict(os.environ if source is None else source)
    for name in ENDPOINT_ENVIRONMENT_KEYS:
        environment.pop(name, None)
    return environment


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
                    exceeded = self._total > self.maximum
                if exceeded:
                    self.overflow.set()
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
    """Attempt bounded containment without assuming the leader is alive."""

    if _POSIX_PROCESS_GROUPS:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            process.poll()
            return "process-group-absent"
        except OSError:
            return "process-group-signal-failed"
        term_deadline = min(deadline, time.monotonic() + 0.1)

        def group_gone() -> bool:
            process.poll()
            return not _process_group_exists(process.pid)

        if _wait_until(term_deadline, group_gone):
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

    if process.poll() is not None:
        return "leader-exited-descendants-uncontained"
    try:
        process.terminate()
    except OSError:
        return "leader-terminate-failed"
    term_deadline = min(deadline, time.monotonic() + 0.1)
    if _wait_until(term_deadline, lambda: process.poll() is not None):
        return "leader-terminated-descendants-uncontained"
    try:
        process.kill()
    except OSError:
        return "leader-kill-failed"
    if _wait_until(deadline, lambda: process.poll() is not None):
        return "leader-killed-descendants-uncontained"
    return "leader-still-running-descendants-uncontained"


def _run_bounded_process(
    argv: tuple[str, ...],
    executable: Path,
    cwd: Path,
    timeout_seconds: int,
    max_output_bytes: int,
    environment: dict[str, str] | None = None,
) -> BoundedProcessResult:
    if timeout_seconds <= 0 or max_output_bytes <= 0:
        raise ValueError("process bounds must be positive")
    started_utc = _utc_now()
    started_ns = time.monotonic_ns()
    deadline = time.monotonic() + timeout_seconds
    options: dict[str, object] = {
        "args": argv,
        "executable": os.fspath(executable),
        "cwd": os.fspath(cwd),
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "shell": False,
        "env": _compiler_environment(environment),
    }
    if _POSIX_PROCESS_GROUPS:
        options["start_new_session"] = True
    else:
        options["creationflags"] = getattr(
            subprocess,
            "CREATE_NEW_PROCESS_GROUP",
            0,
        )
    try:
        process = subprocess.Popen(**options)  # type: ignore[arg-type]
    except OSError as error:
        diagnostic = (
            f"{type(error).__name__}: {error}"
        ).encode("utf-8", errors="backslashreplace")
        ended_ns = time.monotonic_ns()
        return BoundedProcessResult(
            started_utc=started_utc,
            ended_utc=_utc_now(),
            duration_ns=ended_ns - started_ns,
            exit_status=None,
            stdout=b"",
            stderr=diagnostic,
            stdout_total_bytes=0,
            stderr_total_bytes=len(diagnostic),
            stdout_sha256=hashlib.sha256(b"").hexdigest(),
            stderr_sha256=hashlib.sha256(diagnostic).hexdigest(),
            stdout_truncated=False,
            stderr_truncated=False,
            timed_out=False,
            output_limit_exceeded=False,
            capture_complete=True,
            group_termination_attempted=False,
            group_termination_result="not-started",
        )
    assert process.stdout is not None
    assert process.stderr is not None
    overflow = threading.Event()
    stdout = _StreamCapture(max_output_bytes, overflow)
    stderr = _StreamCapture(max_output_bytes, overflow)
    threads = (
        threading.Thread(
            target=stdout.read_from,
            args=(process.stdout,),
            daemon=True,
        ),
        threading.Thread(
            target=stderr.read_from,
            args=(process.stderr,),
            daemon=True,
        ),
    )
    for thread in threads:
        thread.start()
    timed_out = False
    output_limit_exceeded = False
    group_termination_attempted = False
    group_termination_result = "not-needed"
    capture_complete_within_deadline = False
    while True:
        stdout_snapshot = stdout.snapshot()
        stderr_snapshot = stderr.snapshot()
        capture_complete = stdout_snapshot[4] and stderr_snapshot[4]
        if overflow.is_set():
            output_limit_exceeded = True
            break
        if process.poll() is not None and capture_complete:
            capture_complete_within_deadline = True
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            timed_out = True
            break
        time.sleep(min(0.01, remaining))
    if timed_out or output_limit_exceeded or process.poll() is None:
        group_termination_attempted = True
        termination_deadline = time.monotonic() + 0.25
        group_termination_result = _terminate_process_group(
            process,
            deadline=termination_deadline,
        )
        _wait_until(
            termination_deadline,
            lambda: not any(thread.is_alive() for thread in threads),
        )
    for thread in threads:
        thread.join(timeout=0)
    if not threads[0].is_alive():
        process.stdout.close()
    if not threads[1].is_alive():
        process.stderr.close()
    stdout_payload, stdout_total, stdout_digest, stdout_truncated, stdout_done = (
        stdout.snapshot()
    )
    stderr_payload, stderr_total, stderr_digest, stderr_truncated, stderr_done = (
        stderr.snapshot()
    )
    ended_ns = time.monotonic_ns()
    return BoundedProcessResult(
        started_utc=started_utc,
        ended_utc=_utc_now(),
        duration_ns=ended_ns - started_ns,
        exit_status=process.returncode,
        stdout=stdout_payload,
        stderr=stderr_payload,
        stdout_total_bytes=stdout_total,
        stderr_total_bytes=stderr_total,
        stdout_sha256=stdout_digest,
        stderr_sha256=stderr_digest,
        stdout_truncated=stdout_truncated,
        stderr_truncated=stderr_truncated,
        timed_out=timed_out,
        output_limit_exceeded=output_limit_exceeded or overflow.is_set(),
        capture_complete=(
            capture_complete_within_deadline and stdout_done and stderr_done
        ),
        group_termination_attempted=group_termination_attempted,
        group_termination_result=group_termination_result,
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


def _process_record(result: BoundedProcessResult) -> dict[str, object]:
    return {
        "capture_complete": result.capture_complete,
        "duration_ns": result.duration_ns,
        "ended_utc": result.ended_utc,
        "exit_status": result.exit_status,
        "group_termination_attempted": result.group_termination_attempted,
        "group_termination_result": result.group_termination_result,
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


def _selected_environment() -> dict[str, str | None]:
    return {name: os.environ.get(name) for name in RECORDED_ENVIRONMENT_KEYS}


def _endpoint_environment_record() -> dict[str, dict[str, object]]:
    record: dict[str, dict[str, object]] = {}
    for name in ENDPOINT_ENVIRONMENT_KEYS:
        value = os.environ.get(name)
        record[name] = {
            "present": value is not None,
            "value_sha256": (
                _sha256_bytes(value.encode("utf-8", errors="surrogatepass"))
                if value is not None
                else None
            ),
        }
    return record


def _write_receipt(path: Path, receipt: dict[str, object]) -> str:
    payload = _canonical_json_bytes(receipt) + b"\n"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    descriptor = os.open(path, flags, 0o600)
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return _sha256_bytes(payload)


def _wrapper_file_record() -> dict[str, object]:
    path = Path(__file__).resolve(strict=True)
    root = _repository_root()
    size, digest = _hash_regular_file(path, parent=root)
    return {
        "path": path.relative_to(root).as_posix(),
        "sha256": digest,
        "size_bytes": size,
    }


def _outcome(
    compile_result: BoundedProcessResult,
    *,
    compiler_unchanged: bool,
    version_probe_unchanged: bool,
    source_unchanged: bool,
    package_unchanged: bool,
    output_valid: bool,
    output_nonempty: bool,
) -> tuple[str, int]:
    if not compiler_unchanged:
        return "compiler-identity-changed", 126
    if not version_probe_unchanged:
        return "compiler-version-probe-identity-changed", 126
    if compile_result.timed_out:
        return "compile-timed-out", 124
    if compile_result.output_limit_exceeded:
        return "compile-output-limit-exceeded", 125
    if compile_result.exit_status != 0:
        return "compile-failed", 1
    if not compile_result.capture_complete:
        return "compile-capture-incomplete", 126
    if not source_unchanged:
        return "source-closure-mutated-during-compile", 126
    if not package_unchanged:
        return "source-package-mutated-during-compile", 126
    if not output_valid:
        return "compiled-output-invalid", 126
    if not output_nonempty:
        return "compile-produced-no-output", 126
    return "compile-succeeded-development-only", 0


def run_development_compile(
    *,
    workspace: str | Path,
    run_name: str,
    cslc_path: str | Path | None = None,
    cslc_version_probe_path: str | Path | None = None,
    cslc_version_probe_arguments: tuple[str, ...] | None = None,
    timeout_seconds: int = 60,
    max_stream_bytes: int = 4 * 1024 * 1024,
    max_tree_entries: int = 100_000,
    max_tree_bytes: int = 2 * 1024 * 1024 * 1024,
    _process_runner: ProcessRunner = _run_bounded_process,
) -> DevelopmentCompileResult:
    """Compile the frozen source package and retain an untrusted receipt."""

    for name, value in (
        ("timeout_seconds", timeout_seconds),
        ("max_stream_bytes", max_stream_bytes),
        ("max_tree_entries", max_tree_entries),
        ("max_tree_bytes", max_tree_bytes),
    ):
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ValueError(f"{name} must be a positive integer")

    source_before, source_closure_sha256 = verify_frozen_source_closure()
    _, run_root = _safe_workspace(Path(workspace), run_name)
    package_root = run_root / "source-package"
    emitted = emit_source_package(package_root)
    if (
        emitted.manifest_sha256 != FROZEN_PACKAGE_MANIFEST_SHA256
        or emitted.image_sha256 != FROZEN_IMAGE_SHA256
        or emitted.device_program_sha256 != FROZEN_DEVICE_PROGRAM_SHA256
    ):
        raise PackageVerificationError("emitter returned a non-frozen identity")
    package_before, package_tree_sha256, package_bytes = _verify_source_package(
        package_root,
        max_entries=max_tree_entries,
        max_total_bytes=max_tree_bytes,
    )
    source_after_emit, source_after_emit_sha256 = verify_frozen_source_closure()
    if (
        source_after_emit != source_before
        or source_after_emit_sha256 != source_closure_sha256
    ):
        raise FrozenSourceError("source closure changed during package emission")
    output_root = package_root / "out"
    if output_root.exists() or output_root.is_symlink():
        raise PackageVerificationError("compiled output path is not fresh")

    endpoint_environment = _endpoint_environment_record()
    compiler_environment = _compiler_environment()
    requested_cslc, resolved_cslc = _resolve_cslc(cslc_path)
    requested_version_probe, resolved_version_probe = (
        _resolve_cslc_version_probe(cslc_version_probe_path)
    )
    probe_arguments = (
        DEFAULT_VERSION_PROBE_ARGUMENTS
        if cslc_version_probe_arguments is None
        else cslc_version_probe_arguments
    )
    if (
        not isinstance(probe_arguments, tuple)
        or not probe_arguments
        or any(
            not isinstance(argument, str)
            or not argument
            or "\x00" in argument
            for argument in probe_arguments
        )
    ):
        raise ValueError(
            "cslc_version_probe_arguments must be a nonempty tuple of "
            "nonempty NUL-free strings"
        )
    compiler_identity_before = _compiler_identity_snapshot(resolved_cslc)
    version_probe_identity_before = _compiler_identity_snapshot(
        resolved_version_probe
    )
    if resolved_version_probe == resolved_cslc or (
        compiler_identity_before["available"] is True
        and version_probe_identity_before["available"] is True
        and compiler_identity_before["device"]
        == version_probe_identity_before["device"]
        and compiler_identity_before["inode"]
        == version_probe_identity_before["inode"]
    ):
        raise CompilerResolutionError(
            "cslc and its version-probe launcher must be distinct executables"
        )

    version_probe_host_argv = ("cslc-version-probe", *probe_arguments)
    version_probe_target_argv = (CSLC_DRIVER_INTERNAL_PATH, *probe_arguments)

    def compiler_record(
        *,
        compile_identity_after_probe: dict[str, object] | None,
        compile_identity_after_compile: dict[str, object] | None,
        probe_identity_after_probe: dict[str, object] | None,
        probe_identity_after_compile: dict[str, object] | None,
        version_result: BoundedProcessResult | None,
    ) -> dict[str, object]:
        return {
            "compile_launcher": {
                "identity_after_compile": compile_identity_after_compile,
                "identity_after_probe": compile_identity_after_probe,
                "identity_before": compiler_identity_before,
                "requested_path": requested_cslc,
                "resolved_path": os.fspath(resolved_cslc),
            },
            "version_probe": {
                "host_launcher_argv": list(version_probe_host_argv),
                "identity_after_compile": probe_identity_after_compile,
                "identity_after_probe": probe_identity_after_probe,
                "identity_before": version_probe_identity_before,
                "internal_target_path": CSLC_DRIVER_INTERNAL_PATH,
                "process": (
                    _process_record(version_result)
                    if version_result is not None
                    else None
                ),
                "requested_path": requested_version_probe,
                "resolved_path": os.fspath(resolved_version_probe),
                "target_argv": list(version_probe_target_argv),
            },
        }

    def retain_precompile_failure(
        *,
        outcome: str,
        wrapper_exit_status: int,
        version_result: BoundedProcessResult | None,
        compile_identity_after_probe: dict[str, object] | None,
        probe_identity_after_probe: dict[str, object] | None,
    ) -> DevelopmentCompileResult:
        receipt = {
            "compiler": compiler_record(
                compile_identity_after_probe=compile_identity_after_probe,
                compile_identity_after_compile=None,
                probe_identity_after_probe=probe_identity_after_probe,
                probe_identity_after_compile=None,
                version_result=version_result,
            ),
            "host": {
                "compiler_child_environment": {
                    "removed_endpoint_keys": list(ENDPOINT_ENVIRONMENT_KEYS),
                },
                "endpoint_environment": endpoint_environment,
                "environment": _selected_environment(),
                "hostname": platform.node(),
                "platform": platform.platform(),
                "python": sys.version,
                "python_import_path": list(sys.path),
            },
            "outcome": outcome,
            "receipt_schema": RECEIPT_SCHEMA,
            "receipt_version": RECEIPT_VERSION,
            "source": {
                "closure_sha256": source_closure_sha256,
                "device_program_sha256": emitted.device_program_sha256,
                "files": list(source_before),
                "image_sha256": emitted.image_sha256,
                "package_bytes": package_bytes,
                "package_manifest_sha256": emitted.manifest_sha256,
                "package_tree_sha256": package_tree_sha256,
            },
            "trust": {
                "classification": "development-only-compiler-untrusted",
                "compiler_trusted": False,
                "execution_eligible": False,
                "independently_audited": False,
                "simulator_launch_authorized": False,
                "wse_launch_authorized": False,
            },
            "wrapper": _wrapper_file_record(),
        }
        receipt_path = run_root / "development-compile-receipt.json"
        receipt_sha256 = _write_receipt(receipt_path, receipt)
        return DevelopmentCompileResult(
            run_root=run_root,
            receipt_path=receipt_path,
            receipt_sha256=receipt_sha256,
            outcome=outcome,
            wrapper_exit_status=wrapper_exit_status,
        )

    if compiler_identity_before["available"] is not True:
        return retain_precompile_failure(
            outcome="compiler-identity-changed",
            wrapper_exit_status=126,
            version_result=None,
            compile_identity_after_probe=None,
            probe_identity_after_probe=None,
        )
    if version_probe_identity_before["available"] is not True:
        return retain_precompile_failure(
            outcome="compiler-version-probe-identity-changed",
            wrapper_exit_status=126,
            version_result=None,
            compile_identity_after_probe=None,
            probe_identity_after_probe=None,
        )

    version_result = _process_runner(
        version_probe_host_argv,
        resolved_version_probe,
        package_root,
        min(timeout_seconds, 10),
        min(max_stream_bytes, 256 * 1024),
        dict(compiler_environment),
    )
    compiler_identity_after_probe = _compiler_identity_snapshot(resolved_cslc)
    version_probe_identity_after_probe = _compiler_identity_snapshot(
        resolved_version_probe
    )
    if compiler_identity_after_probe != compiler_identity_before:
        return retain_precompile_failure(
            outcome="compiler-identity-changed",
            wrapper_exit_status=126,
            version_result=version_result,
            compile_identity_after_probe=compiler_identity_after_probe,
            probe_identity_after_probe=version_probe_identity_after_probe,
        )
    if version_probe_identity_after_probe != version_probe_identity_before:
        return retain_precompile_failure(
            outcome="compiler-version-probe-identity-changed",
            wrapper_exit_status=126,
            version_result=version_result,
            compile_identity_after_probe=compiler_identity_after_probe,
            probe_identity_after_probe=version_probe_identity_after_probe,
        )
    if (
        version_result.exit_status != 0
        or version_result.timed_out
        or version_result.output_limit_exceeded
        or not version_result.capture_complete
    ):
        return retain_precompile_failure(
            outcome="compiler-version-probe-failed",
            wrapper_exit_status=127,
            version_result=version_result,
            compile_identity_after_probe=compiler_identity_after_probe,
            probe_identity_after_probe=version_probe_identity_after_probe,
        )
    if (
        version_result.stdout != EXPECTED_CSLC_VERSION_STDOUT
        or version_result.stderr != b""
    ):
        return retain_precompile_failure(
            outcome="compiler-version-probe-unexpected-output",
            wrapper_exit_status=127,
            version_result=version_result,
            compile_identity_after_probe=compiler_identity_after_probe,
            probe_identity_after_probe=version_probe_identity_after_probe,
        )

    compile_result = _process_runner(
        DOCUMENTED_ARGV,
        resolved_cslc,
        package_root,
        timeout_seconds,
        max_stream_bytes,
        dict(compiler_environment),
    )
    compiler_identity_after_compile = _compiler_identity_snapshot(resolved_cslc)
    version_probe_identity_after_compile = _compiler_identity_snapshot(
        resolved_version_probe
    )
    compiler_unchanged = compiler_identity_after_compile == compiler_identity_before
    version_probe_unchanged = (
        version_probe_identity_after_compile == version_probe_identity_before
    )

    source_unchanged = False
    source_after: tuple[dict[str, object], ...] = ()
    source_after_sha256: str | None = None
    try:
        source_after, source_after_sha256 = verify_frozen_source_closure()
        source_unchanged = (
            source_after == source_before
            and source_after_sha256 == source_closure_sha256
        )
    except FrozenSourceError:
        source_unchanged = False

    package_unchanged = False
    package_after_sha256: str | None = None
    package_integrity_error: str | None = None
    try:
        package_after, package_after_sha256, _ = _inventory_tree(
            package_root,
            max_entries=max_tree_entries,
            max_total_bytes=max_tree_bytes,
            exclude_top_level=frozenset({"out"}),
        )
        package_unchanged = (
            package_after == package_before
            and package_after_sha256 == package_tree_sha256
        )
    except (FileNotFoundError, TreeInventoryError) as error:
        package_integrity_error = str(error)

    output_valid = False
    output_files: tuple[dict[str, object], ...] = ()
    output_tree_sha256: str | None = None
    output_bytes = 0
    output_integrity_error: str | None = None
    if output_root.exists() or output_root.is_symlink():
        try:
            output_files, output_tree_sha256, output_bytes = _inventory_tree(
                output_root,
                max_entries=max_tree_entries,
                max_total_bytes=max_tree_bytes,
            )
            output_valid = True
        except (FileNotFoundError, TreeInventoryError) as error:
            output_integrity_error = str(error)
    else:
        output_integrity_error = "compiled output directory is absent"

    outcome, wrapper_exit_status = _outcome(
        compile_result,
        compiler_unchanged=compiler_unchanged,
        version_probe_unchanged=version_probe_unchanged,
        source_unchanged=source_unchanged,
        package_unchanged=package_unchanged,
        output_valid=output_valid,
        output_nonempty=bool(output_files),
    )
    receipt = {
        "compiler": compiler_record(
            compile_identity_after_probe=compiler_identity_after_probe,
            compile_identity_after_compile=compiler_identity_after_compile,
            probe_identity_after_probe=version_probe_identity_after_probe,
            probe_identity_after_compile=version_probe_identity_after_compile,
            version_result=version_result,
        ),
        "compiled_output": {
            "exists": output_root.exists(),
            "files": list(output_files),
            "integrity_error": output_integrity_error,
            "relative_root": "source-package/out",
            "total_bytes": output_bytes,
            "tree_sha256": output_tree_sha256,
            "valid": output_valid,
        },
        "host": {
            "compiler_child_environment": {
                "removed_endpoint_keys": list(ENDPOINT_ENVIRONMENT_KEYS),
            },
            "endpoint_environment": endpoint_environment,
            "environment": _selected_environment(),
            "hostname": platform.node(),
            "platform": platform.platform(),
            "python": sys.version,
            "python_import_path": list(sys.path),
        },
        "integrity": {
            "compiler_unchanged": compiler_unchanged,
            "compiler_version_probe_unchanged": version_probe_unchanged,
            "package_integrity_error": package_integrity_error,
            "package_tree_sha256_after": package_after_sha256,
            "source_closure_sha256_after": source_after_sha256,
            "source_unchanged": source_unchanged,
            "source_package_unchanged": package_unchanged,
        },
        "invocation": {
            "argv": list(DOCUMENTED_ARGV),
            "limits": {
                "max_stream_bytes_per_stream": max_stream_bytes,
                "max_tree_bytes": max_tree_bytes,
                "max_tree_entries": max_tree_entries,
                "timeout_seconds": timeout_seconds,
            },
            "process": _process_record(compile_result),
            "shell": False,
            "working_directory": "source-package",
        },
        "outcome": outcome,
        "receipt_schema": RECEIPT_SCHEMA,
        "receipt_version": RECEIPT_VERSION,
        "source": {
            "closure_sha256": source_closure_sha256,
            "device_program_sha256": emitted.device_program_sha256,
            "files": list(source_before),
            "image_sha256": emitted.image_sha256,
            "package_bytes": package_bytes,
            "package_manifest_sha256": emitted.manifest_sha256,
            "package_tree_sha256": package_tree_sha256,
        },
        "trust": {
            "classification": "development-only-compiler-untrusted",
            "compiler_trusted": False,
            "execution_eligible": False,
            "independently_audited": False,
            "simulator_launch_authorized": False,
            "wse_launch_authorized": False,
        },
        "wrapper": _wrapper_file_record(),
    }
    receipt_path = run_root / "development-compile-receipt.json"
    receipt_sha256 = _write_receipt(receipt_path, receipt)
    return DevelopmentCompileResult(
        run_root=run_root,
        receipt_path=receipt_path,
        receipt_sha256=receipt_sha256,
        outcome=outcome,
        wrapper_exit_status=wrapper_exit_status,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Compile the frozen Experiment016 source into a fresh development "
            "directory and retain an execution-ineligible receipt."
        )
    )
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--cslc", type=Path)
    parser.add_argument("--cslc-version-probe", required=True, type=Path)
    parser.add_argument(
        "--cslc-version-probe-argument",
        action="append",
        dest="cslc_version_probe_arguments",
        help="Exact argument for the authenticated host probe; repeat as needed.",
    )
    parser.add_argument("--timeout-seconds", type=int, default=60)
    parser.add_argument("--max-stream-bytes", type=int, default=4 * 1024 * 1024)
    parser.add_argument("--max-tree-entries", type=int, default=100_000)
    parser.add_argument(
        "--max-tree-bytes",
        type=int,
        default=2 * 1024 * 1024 * 1024,
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    result = run_development_compile(
        workspace=arguments.workspace,
        run_name=arguments.run_name,
        cslc_path=arguments.cslc,
        cslc_version_probe_path=arguments.cslc_version_probe,
        cslc_version_probe_arguments=(
            tuple(arguments.cslc_version_probe_arguments)
            if arguments.cslc_version_probe_arguments is not None
            else None
        ),
        timeout_seconds=arguments.timeout_seconds,
        max_stream_bytes=arguments.max_stream_bytes,
        max_tree_entries=arguments.max_tree_entries,
        max_tree_bytes=arguments.max_tree_bytes,
    )
    print(
        json.dumps(
            {
                "outcome": result.outcome,
                "receipt_path": os.fspath(result.receipt_path),
                "receipt_sha256": result.receipt_sha256,
                "wrapper_exit_status": result.wrapper_exit_status,
            },
            sort_keys=True,
        )
    )
    return result.wrapper_exit_status


if __name__ == "__main__":
    raise SystemExit(main())
