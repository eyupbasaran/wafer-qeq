"""Non-consuming SDK-tree readiness gate for Experiment016 D0R2.

This module is deliberately compiler-free.  It does not create an experiment
campaign or attempt claim, and it has no child-process launch path.  Its only
possible persistent host mutation is creation of the fixed shared lock file
when that coordination file does not already exist.

The future D0R2 runner must acquire :func:`acquire_shared_lock`, call
:func:`evaluate_sdk_readiness_under_lock`, and retain that same lock owner
continuously through claim creation and the claimed experiment.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Final, Self

SDK_ROOT_TEXT: Final = "/home/ubuntu/software/cerebras/sdk/cs_sdk"
SDK_ROOT: Final = Path(SDK_ROOT_TEXT)
SHARED_LOCK_PATH_TEXT: Final = "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
SHARED_LOCK_PATH: Final = Path(SHARED_LOCK_PATH_TEXT)
READINESS_SCHEMA: Final = "waferqeq.exp016.d0r2-sdk-readiness.v1"

EXPECTED_UID: Final = 1000
EXPECTED_SDK_ROOT_MODE: Final = 0o755
EXPECTED_SHARED_LOCK_MODE: Final = 0o600
MAX_TREE_ENTRIES: Final = 100_000
MAX_RELATIVE_PATH_BYTES: Final = 4_096
MAX_LINK_TEXT_BYTES: Final = 4_096
MAX_AGGREGATE_SIZE_BYTES: Final = 8 * 1024 * 1024 * 1024
MAX_DIRECTORY_DEPTH: Final = 128

AUTHORITY: Final = {
    "chemistry_claim": False,
    "compile_promotion": False,
    "compiler_observation": False,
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

ZERO_LAUNCH_COUNTS: Final = {
    "child_process": 0,
    "compiler": 0,
    "runtime": 0,
    "simulator": 0,
    "version_probe": 0,
    "wse": 0,
}


class ReadinessError(RuntimeError):
    """A fail-closed readiness infrastructure error with a stable code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _sha256(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def canonical_record_bytes(record: object) -> bytes:
    """Return canonical ASCII JSON plus exactly one terminal LF."""

    return _canonical(record) + b"\n"


def _mode_octal(mode: int) -> str:
    return f"{stat.S_IMODE(mode):04o}"


def _fingerprint(info: os.stat_result) -> tuple[int, ...]:
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_mode),
        int(info.st_nlink),
        int(info.st_size),
        int(getattr(info, "st_uid", 0)),
        int(getattr(info, "st_gid", 0)),
        int(getattr(info, "st_mtime_ns", 0)),
        int(getattr(info, "st_ctime_ns", 0)),
    )


def _identity_fields(
    info: os.stat_result,
    *,
    path: str,
    entry_type: str,
) -> dict[str, object]:
    return {
        "ctime_ns": int(getattr(info, "st_ctime_ns", 0)),
        "device": int(info.st_dev),
        "gid": int(getattr(info, "st_gid", 0)),
        "inode": int(info.st_ino),
        "mode_octal": _mode_octal(info.st_mode),
        "mtime_ns": int(getattr(info, "st_mtime_ns", 0)),
        "nlink": int(info.st_nlink),
        "path": path,
        "size_bytes": int(info.st_size),
        "type": entry_type,
        "uid": int(getattr(info, "st_uid", 0)),
    }


def _violation(
    code: str,
    path: str,
    *,
    entry_type: str | None = None,
    mode_octal: str | None = None,
) -> dict[str, object]:
    result: dict[str, object] = {"code": code, "path": path}
    if mode_octal is not None:
        result["mode_octal"] = mode_octal
    if entry_type is not None:
        result["type"] = entry_type
    return result


def _deduplicate_violations(
    violations: list[dict[str, object]],
) -> list[dict[str, object]]:
    by_canonical: dict[bytes, dict[str, object]] = {}
    for violation in violations:
        by_canonical[_canonical(violation)] = violation
    return [by_canonical[key] for key in sorted(by_canonical)]


def _safe_relative_path(relative: str) -> bool:
    try:
        encoded = relative.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        return False
    parsed = PurePosixPath(relative)
    return (
        bool(relative)
        and len(encoded) <= MAX_RELATIVE_PATH_BYTES
        and "\x00" not in relative
        and "\\" not in relative
        and not parsed.is_absolute()
        and "." not in parsed.parts
        and ".." not in parsed.parts
        and str(parsed) == relative
    )


def _directory_flags() -> int:
    return (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )


def _regular_file_flags() -> int:
    return (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )


def _require_posix() -> None:
    required_constants = ("O_CLOEXEC", "O_DIRECTORY", "O_NOFOLLOW")
    required_dir_fd = (os.open, os.readlink, os.stat)
    if (
        os.name != "posix"
        or not hasattr(os, "getuid")
        or not hasattr(os, "fchmod")
        or any(not getattr(os, name, 0) for name in required_constants)
        or any(function not in os.supports_dir_fd for function in required_dir_fd)
        or os.scandir not in os.supports_fd
        or os.stat not in os.supports_follow_symlinks
    ):
        raise ReadinessError(
            "readiness-platform",
            "descriptor-relative SDK readiness requires complete POSIX APIs",
        )


def _directory_component_safe(
    info: os.stat_result,
    *,
    allowed_uid: int,
    allow_root_sticky: bool,
) -> bool:
    mode = stat.S_IMODE(info.st_mode)
    uid = int(getattr(info, "st_uid", -1))
    sticky_test_ancestor = allow_root_sticky and uid == 0 and bool(mode & stat.S_ISVTX)
    return (
        stat.S_ISDIR(info.st_mode)
        and uid in {0, allowed_uid}
        and (not mode & 0o022 or sticky_test_ancestor)
    )


def _current_uid() -> int:
    _require_posix()
    return int(os.getuid())


def _open_canonical_directory(
    path: Path,
    *,
    allowed_uid: int = EXPECTED_UID,
    _allow_root_sticky: bool = False,
) -> int:
    """Open an absolute directory chain without following any symlink."""

    _require_posix()
    if (
        not path.is_absolute()
        or Path(os.path.abspath(path)) != path
        or any(part in {".", ".."} for part in path.parts)
    ):
        raise ReadinessError(
            "directory-path-noncanonical",
            "directory path is not absolute and canonical",
        )
    descriptor: int | None = None
    try:
        anchor = Path(path.anchor)
        anchor_before = anchor.lstat()
        descriptor = os.open(anchor, _directory_flags())
        anchor_opened = os.fstat(descriptor)
        if _fingerprint(anchor_before) != _fingerprint(
            anchor_opened
        ) or not _directory_component_safe(
            anchor_opened,
            allowed_uid=allowed_uid,
            allow_root_sticky=_allow_root_sticky,
        ):
            raise ReadinessError(
                "directory-chain-unsafe",
                "directory anchor identity, ownership, or mode is unsafe",
            )
        for component in path.parts[1:]:
            child: int | None = None
            try:
                before = os.stat(
                    component,
                    dir_fd=descriptor,
                    follow_symlinks=False,
                )
                if not _directory_component_safe(
                    before,
                    allowed_uid=allowed_uid,
                    allow_root_sticky=_allow_root_sticky,
                ):
                    raise ReadinessError(
                        "directory-chain-unsafe",
                        "directory component ownership or mode is unsafe",
                    )
                child = os.open(component, _directory_flags(), dir_fd=descriptor)
                opened = os.fstat(child)
                after = os.stat(
                    component,
                    dir_fd=descriptor,
                    follow_symlinks=False,
                )
                if _fingerprint(before) != _fingerprint(opened) or _fingerprint(
                    before
                ) != _fingerprint(after):
                    raise ReadinessError(
                        "directory-chain-raced",
                        "directory component changed while being opened",
                    )
                os.close(descriptor)
                descriptor = child
                child = None
            finally:
                if child is not None:
                    os.close(child)
        if path.resolve(strict=True) != path:
            raise ReadinessError(
                "directory-path-noncanonical",
                "directory path resolves through an alias",
            )
        assert descriptor is not None
        return descriptor
    except ReadinessError:
        if descriptor is not None:
            os.close(descriptor)
        raise
    except OSError as error:
        if descriptor is not None:
            os.close(descriptor)
        raise ReadinessError(
            "directory-chain-unsafe",
            "directory chain cannot be opened without symlinks",
        ) from error


def _snapshot(
    *,
    aggregate_size_bytes: int,
    entries: list[dict[str, object]],
    root: dict[str, object] | None,
    scan_complete: bool,
    violations: list[dict[str, object]],
) -> dict[str, object]:
    ordered_entries = sorted(entries, key=lambda row: str(row["path"]))
    ordered_violations = _deduplicate_violations(violations)
    tree = {"entries": ordered_entries, "root": root}
    return {
        "aggregate_size_bytes": aggregate_size_bytes,
        "entries": ordered_entries,
        "entry_count": len(ordered_entries),
        "root": root,
        "scan_complete": scan_complete,
        "tree_sha256": _sha256(tree),
        "violations": ordered_violations,
    }


def _scan_sdk_tree_once(
    root: Path = SDK_ROOT,
    *,
    maximum_entries: int = MAX_TREE_ENTRIES,
    maximum_aggregate_size: int = MAX_AGGREGATE_SIZE_BYTES,
    expected_uid: int = EXPECTED_UID,
    _allow_root_sticky_ancestors: bool = False,
) -> dict[str, object]:
    """Return one bounded, descriptor-relative SDK metadata snapshot."""

    violations: list[dict[str, object]] = []
    rows: list[dict[str, object]] = []
    aggregate_size = 0
    scan_complete = True
    root_row: dict[str, object] | None = None

    try:
        _require_posix()
    except ReadinessError as error:
        violations.append(_violation(error.code, str(root), entry_type="directory"))
        return _snapshot(
            aggregate_size_bytes=0,
            entries=[],
            root=None,
            scan_complete=False,
            violations=violations,
        )

    try:
        before_path = root.lstat()
    except OSError:
        violations.append(
            _violation("sdk-root-unavailable", str(root), entry_type="directory")
        )
        return _snapshot(
            aggregate_size_bytes=0,
            entries=[],
            root=None,
            scan_complete=False,
            violations=violations,
        )

    if stat.S_ISLNK(before_path.st_mode):
        violations.append(
            _violation(
                "sdk-root-symlink",
                str(root),
                entry_type="symlink",
                mode_octal=_mode_octal(before_path.st_mode),
            )
        )
        return _snapshot(
            aggregate_size_bytes=0,
            entries=[],
            root=None,
            scan_complete=False,
            violations=violations,
        )
    if not stat.S_ISDIR(before_path.st_mode):
        violations.append(
            _violation(
                "sdk-root-unsafe",
                str(root),
                entry_type="unsupported",
                mode_octal=_mode_octal(before_path.st_mode),
            )
        )
        return _snapshot(
            aggregate_size_bytes=0,
            entries=[],
            root=None,
            scan_complete=False,
            violations=violations,
        )

    root_row = _identity_fields(
        before_path,
        path=str(root),
        entry_type="directory",
    )
    try:
        resolved_before = root.resolve(strict=True)
    except OSError:
        resolved_before = None
    root_row["resolved_path"] = (
        str(resolved_before) if resolved_before is not None else None
    )
    root_mode = stat.S_IMODE(before_path.st_mode)
    if root_mode != EXPECTED_SDK_ROOT_MODE:
        violations.append(
            _violation(
                "sdk-root-mode-mismatch",
                str(root),
                entry_type="directory",
                mode_octal=_mode_octal(before_path.st_mode),
            )
        )
    if int(getattr(before_path, "st_uid", -1)) != expected_uid:
        violations.append(
            _violation("sdk-root-owner-mismatch", str(root), entry_type="directory")
        )
    if resolved_before != root:
        violations.append(
            _violation("sdk-root-noncanonical", str(root), entry_type="directory")
        )
        scan_complete = False

    try:
        root_descriptor = _open_canonical_directory(
            root,
            allowed_uid=expected_uid,
            _allow_root_sticky=_allow_root_sticky_ancestors,
        )
    except ReadinessError as error:
        violations.append(_violation(error.code, str(root), entry_type="directory"))
        return _snapshot(
            aggregate_size_bytes=0,
            entries=[],
            root=root_row,
            scan_complete=False,
            violations=violations,
        )

    entry_bound_reached = False
    aggregate_bound_reported = False
    enumerated_entries = 0

    def add_race(relative: str, entry_type: str) -> None:
        nonlocal scan_complete
        scan_complete = False
        violations.append(
            _violation("sdk-entry-raced", relative, entry_type=entry_type)
        )

    def visit(descriptor: int, prefix: str, depth: int) -> None:
        nonlocal aggregate_bound_reported
        nonlocal aggregate_size
        nonlocal entry_bound_reached
        nonlocal enumerated_entries
        nonlocal scan_complete

        if entry_bound_reached:
            return
        if depth > MAX_DIRECTORY_DEPTH:
            scan_complete = False
            violations.append(
                _violation(
                    "sdk-tree-depth-bound-exceeded",
                    prefix or ".",
                    entry_type="directory",
                )
            )
            return

        overflow_name: str | None = None
        try:
            directory_before = os.fstat(descriptor)
            names: list[str] = []
            with os.scandir(descriptor) as iterator:
                for entry in iterator:
                    enumerated_entries += 1
                    if enumerated_entries > maximum_entries:
                        overflow_name = entry.name
                        break
                    names.append(entry.name)
            names.sort()
        except OSError:
            scan_complete = False
            violations.append(
                _violation(
                    "sdk-directory-unreadable",
                    prefix or ".",
                    entry_type="directory",
                )
            )
            return

        for name in names:
            if entry_bound_reached:
                break
            relative = f"{prefix}/{name}" if prefix else name
            if not _safe_relative_path(relative):
                scan_complete = False
                violations.append(
                    _violation(
                        "sdk-entry-path-unsafe",
                        prefix or ".",
                        entry_type="unsupported",
                    )
                )
                continue
            if len(rows) >= maximum_entries:
                entry_bound_reached = True
                scan_complete = False
                violations.append(
                    _violation(
                        "sdk-tree-entry-bound-exceeded",
                        relative,
                        entry_type="unsupported",
                    )
                )
                break

            try:
                info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
            except OSError:
                scan_complete = False
                violations.append(
                    _violation(
                        "sdk-entry-unavailable",
                        relative,
                        entry_type="unsupported",
                    )
                )
                continue

            if stat.S_ISDIR(info.st_mode):
                entry_type = "directory"
            elif stat.S_ISREG(info.st_mode):
                entry_type = "file"
            elif stat.S_ISLNK(info.st_mode):
                entry_type = "symlink"
            else:
                entry_type = "unsupported"

            row = _identity_fields(info, path=relative, entry_type=entry_type)
            rows.append(row)

            if entry_type in {"directory", "file"}:
                mode = stat.S_IMODE(info.st_mode)
                if mode & 0o022:
                    violations.append(
                        _violation(
                            "sdk-entry-writable-by-others",
                            relative,
                            entry_type=entry_type,
                            mode_octal=_mode_octal(info.st_mode),
                        )
                    )

            if entry_type == "file":
                aggregate_size += int(info.st_size)
                if (
                    aggregate_size > maximum_aggregate_size
                    and not aggregate_bound_reported
                ):
                    aggregate_bound_reported = True
                    scan_complete = False
                    violations.append(
                        _violation(
                            "sdk-tree-aggregate-size-bound-exceeded",
                            relative,
                            entry_type="file",
                        )
                    )
                if info.st_nlink != 1:
                    violations.append(
                        _violation(
                            "sdk-entry-hardlinked",
                            relative,
                            entry_type="file",
                        )
                    )
                file_descriptor: int | None = None
                try:
                    file_descriptor = os.open(
                        name,
                        _regular_file_flags(),
                        dir_fd=descriptor,
                    )
                    opened = os.fstat(file_descriptor)
                    if _fingerprint(opened) != _fingerprint(info):
                        add_race(relative, "file")
                    after_named = os.stat(
                        name,
                        dir_fd=descriptor,
                        follow_symlinks=False,
                    )
                    if _fingerprint(after_named) != _fingerprint(info):
                        add_race(relative, "file")
                except OSError:
                    add_race(relative, "file")
                finally:
                    if file_descriptor is not None:
                        os.close(file_descriptor)
            elif entry_type == "directory":
                child: int | None = None
                try:
                    child = os.open(name, _directory_flags(), dir_fd=descriptor)
                    opened = os.fstat(child)
                    if _fingerprint(opened) != _fingerprint(info):
                        add_race(relative, "directory")
                    else:
                        visit(child, relative, depth + 1)
                    after_named = os.stat(
                        name,
                        dir_fd=descriptor,
                        follow_symlinks=False,
                    )
                    if _fingerprint(after_named) != _fingerprint(info):
                        add_race(relative, "directory")
                except OSError:
                    add_race(relative, "directory")
                finally:
                    if child is not None:
                        os.close(child)
            elif entry_type == "symlink":
                try:
                    link_text = os.readlink(name, dir_fd=descriptor)
                    link_raw = link_text.encode("utf-8", errors="strict")
                    if len(link_raw) <= MAX_LINK_TEXT_BYTES:
                        row["link_text"] = link_text
                    else:
                        scan_complete = False
                        violations.append(
                            _violation(
                                "sdk-link-text-bound-exceeded",
                                relative,
                                entry_type="symlink",
                            )
                        )
                    after_named = os.stat(
                        name,
                        dir_fd=descriptor,
                        follow_symlinks=False,
                    )
                    if _fingerprint(after_named) != _fingerprint(info):
                        add_race(relative, "symlink")
                except (OSError, UnicodeEncodeError):
                    scan_complete = False
                    violations.append(
                        _violation(
                            "sdk-link-text-unsafe",
                            relative,
                            entry_type="symlink",
                        )
                    )
                violations.append(
                    _violation(
                        "sdk-entry-symlink",
                        relative,
                        entry_type="symlink",
                        mode_octal=_mode_octal(info.st_mode),
                    )
                )
            else:
                scan_complete = False
                violations.append(
                    _violation(
                        "sdk-entry-unsafe-type",
                        relative,
                        entry_type="unsupported",
                        mode_octal=_mode_octal(info.st_mode),
                    )
                )

        if overflow_name is not None and not entry_bound_reached:
            overflow_relative = f"{prefix}/{overflow_name}" if prefix else overflow_name
            entry_bound_reached = True
            scan_complete = False
            violations.append(
                _violation(
                    "sdk-tree-entry-bound-exceeded",
                    (
                        overflow_relative
                        if _safe_relative_path(overflow_relative)
                        else prefix or "."
                    ),
                    entry_type="unsupported",
                )
            )

        try:
            directory_after = os.fstat(descriptor)
            if _fingerprint(directory_after) != _fingerprint(directory_before):
                add_race(prefix or ".", "directory")
        except OSError:
            add_race(prefix or ".", "directory")

    try:
        opened_root = os.fstat(root_descriptor)
        if _fingerprint(opened_root) != _fingerprint(before_path):
            scan_complete = False
            violations.append(
                _violation("sdk-root-raced", str(root), entry_type="directory")
            )
        else:
            visit(root_descriptor, "", 0)
        try:
            after_open = os.fstat(root_descriptor)
        except OSError:
            after_open = None
    finally:
        os.close(root_descriptor)

    try:
        after_path = root.lstat()
        resolved_after = root.resolve(strict=True)
    except OSError:
        after_path = None
        resolved_after = None
    if (
        after_open is None
        or after_path is None
        or _fingerprint(after_open) != _fingerprint(before_path)
        or _fingerprint(after_path) != _fingerprint(before_path)
        or resolved_after != root
    ):
        scan_complete = False
        violations.append(
            _violation("sdk-root-raced", str(root), entry_type="directory")
        )

    return _snapshot(
        aggregate_size_bytes=aggregate_size,
        entries=rows,
        root=root_row,
        scan_complete=scan_complete,
        violations=violations,
    )


@dataclass(slots=True)
class _LockState:
    descriptor: int | None
    identity: tuple[int, ...]
    owner_token: object | None
    path: Path
    record: dict[str, object]
    unlock: Callable[[int], None]


class ReadinessLock:
    """The sole owning handle for the fixed shared compiler/simulator lock."""

    __slots__ = ("_state", "_token")

    def __init__(self, state: _LockState, token: object) -> None:
        self._state = state
        self._token = token

    @property
    def active(self) -> bool:
        return (
            self._state.descriptor is not None
            and self._state.owner_token is self._token
        )

    @property
    def descriptor(self) -> int:
        if not self.active or self._state.descriptor is None:
            raise ReadinessError(
                "shared-lock-owner-inactive",
                "this object no longer owns the shared lock",
            )
        return self._state.descriptor

    @property
    def record(self) -> dict[str, object]:
        return self._state.record

    def transfer(self) -> ReadinessLock:
        """Transfer sole release ownership without unlocking or closing."""

        if not self.active:
            raise ReadinessError(
                "shared-lock-owner-inactive",
                "inactive shared lock ownership cannot be transferred",
            )
        token = object()
        self._state.owner_token = token
        return ReadinessLock(self._state, token)

    def release(self) -> None:
        """Release exactly once; calls by a transferred owner are harmless."""

        if not self.active:
            return
        descriptor = self.descriptor
        self._state.owner_token = None
        self._state.descriptor = None
        record = self._state.record
        record["release_attempted"] = True
        first_error: BaseException | None = None
        try:
            named = self._state.path.lstat()
            resolved = self._state.path.resolve(strict=True)
            if (
                _fingerprint(named) != self._state.identity
                or resolved != self._state.path
            ):
                first_error = ReadinessError(
                    "shared-lock-raced",
                    "shared lock identity changed before release",
                )
        except BaseException as error:  # noqa: BLE001
            first_error = error
        try:
            self._state.unlock(descriptor)
        except BaseException as error:  # noqa: BLE001
            if first_error is None:
                first_error = error
        try:
            os.close(descriptor)
        except BaseException as error:  # noqa: BLE001
            if first_error is None:
                first_error = error
        if first_error is not None:
            record["release_error_code"] = (
                first_error.code
                if isinstance(first_error, ReadinessError)
                else "shared-lock-release-error"
            )
            record["release_result"] = "error"
            raise first_error
        record["release_completed"] = True
        record["release_result"] = "released"

    def __enter__(self) -> Self:
        if not self.active:
            raise ReadinessError(
                "shared-lock-owner-inactive",
                "inactive shared lock cannot enter a context",
            )
        return self

    def __exit__(
        self,
        _error_type: object,
        _error: object,
        _traceback: object,
    ) -> None:
        self.release()


def _lock_identity_record(
    info: os.stat_result,
    *,
    descriptor: int,
    path: Path,
) -> dict[str, object]:
    identity_core: dict[str, object] = {
        "ctime_ns": int(getattr(info, "st_ctime_ns", 0)),
        "device": int(info.st_dev),
        "gid": int(getattr(info, "st_gid", 0)),
        "inode": int(info.st_ino),
        "mode_octal": _mode_octal(info.st_mode),
        "mtime_ns": int(getattr(info, "st_mtime_ns", 0)),
        "nlink": int(info.st_nlink),
        "path": str(path),
        "resolved_path": str(path),
        "size_bytes": int(info.st_size),
        "uid": int(getattr(info, "st_uid", 0)),
    }
    return {
        "acquired": True,
        "descriptor": descriptor,
        **identity_core,
        "identity_sha256": _sha256(identity_core),
        "release_attempted": False,
        "release_completed": False,
        "release_error_code": None,
        "release_result": "pending",
        "shared_across_campaigns": True,
    }


def acquire_shared_lock(
    *,
    _allow_root_sticky_ancestors: bool = False,
) -> ReadinessLock:
    """Acquire the exact fixed lock without touching any campaign directory."""

    _require_posix()
    uid = _current_uid()
    if uid != EXPECTED_UID:
        raise ReadinessError(
            "shared-lock-owner-mismatch",
            "shared lock must be acquired by the frozen host UID",
        )
    try:
        import fcntl
    except ImportError as error:
        raise ReadinessError(
            "shared-lock-unavailable",
            "POSIX flock is unavailable",
        ) from error

    parent_descriptor = _open_canonical_directory(
        SHARED_LOCK_PATH.parent,
        allowed_uid=EXPECTED_UID,
        _allow_root_sticky=_allow_root_sticky_ancestors,
    )
    descriptor: int | None = None
    locked = False
    try:
        flags = os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
        before: os.stat_result | None = None
        try:
            descriptor = os.open(
                SHARED_LOCK_PATH.name,
                flags | os.O_CREAT | os.O_EXCL,
                EXPECTED_SHARED_LOCK_MODE,
                dir_fd=parent_descriptor,
            )
            os.fchmod(descriptor, EXPECTED_SHARED_LOCK_MODE)
            os.fsync(parent_descriptor)
        except FileExistsError:
            before = os.stat(
                SHARED_LOCK_PATH.name,
                dir_fd=parent_descriptor,
                follow_symlinks=False,
            )
            if (
                not stat.S_ISREG(before.st_mode)
                or before.st_nlink != 1
                or stat.S_IMODE(before.st_mode) != EXPECTED_SHARED_LOCK_MODE
                or int(getattr(before, "st_uid", -1)) != EXPECTED_UID
            ):
                raise ReadinessError(
                    "shared-lock-unsafe",
                    "existing shared lock identity or mode is unsafe",
                )
            descriptor = os.open(
                SHARED_LOCK_PATH.name,
                flags,
                dir_fd=parent_descriptor,
            )
        assert descriptor is not None
        opened = os.fstat(descriptor)
        if before is not None and _fingerprint(before) != _fingerprint(opened):
            raise ReadinessError(
                "shared-lock-raced",
                "shared lock changed while being opened",
            )
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_nlink != 1
            or stat.S_IMODE(opened.st_mode) != EXPECTED_SHARED_LOCK_MODE
            or int(getattr(opened, "st_uid", -1)) != EXPECTED_UID
        ):
            raise ReadinessError(
                "shared-lock-unsafe",
                "shared lock identity or mode is unsafe",
            )
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ReadinessError(
                "shared-lock-busy",
                "shared compiler/simulator lock is held",
            ) from error
        locked = True
        named = os.stat(
            SHARED_LOCK_PATH.name,
            dir_fd=parent_descriptor,
            follow_symlinks=False,
        )
        lexical = SHARED_LOCK_PATH.lstat()
        if (
            _fingerprint(named) != _fingerprint(opened)
            or _fingerprint(lexical) != _fingerprint(opened)
            or SHARED_LOCK_PATH.resolve(strict=True) != SHARED_LOCK_PATH
        ):
            raise ReadinessError(
                "shared-lock-raced",
                "shared lock identity changed after acquisition",
            )
        record = _lock_identity_record(
            opened,
            descriptor=descriptor,
            path=SHARED_LOCK_PATH,
        )
        token = object()
        state = _LockState(
            descriptor=descriptor,
            identity=_fingerprint(opened),
            owner_token=token,
            path=SHARED_LOCK_PATH,
            record=record,
            unlock=lambda value: fcntl.flock(value, fcntl.LOCK_UN),
        )
        return ReadinessLock(state, token)
    except BaseException as error:
        if descriptor is not None:
            if locked:
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_UN)
                except BaseException:  # noqa: BLE001, S110
                    pass
            try:
                os.close(descriptor)
            except BaseException:  # noqa: BLE001, S110
                pass
        if isinstance(error, OSError):
            raise ReadinessError(
                "shared-lock-unsafe",
                "shared lock setup failed safely",
            ) from error
        raise
    finally:
        try:
            os.close(parent_descriptor)
        except OSError as error:
            if descriptor is not None:
                if locked:
                    try:
                        fcntl.flock(descriptor, fcntl.LOCK_UN)
                    except BaseException:  # noqa: BLE001, S110
                        pass
                try:
                    os.close(descriptor)
                except BaseException:  # noqa: BLE001, S110
                    pass
            raise ReadinessError(
                "shared-lock-parent-close",
                "shared lock parent descriptor could not be closed",
            ) from error


def _assert_lock_active(lock: ReadinessLock) -> dict[str, object]:
    if not isinstance(lock, ReadinessLock) or not lock.active:
        raise ReadinessError(
            "shared-lock-owner-inactive",
            "readiness requires the active shared-lock owner",
        )
    if lock._state.path != SHARED_LOCK_PATH:
        raise ReadinessError(
            "shared-lock-path-mismatch",
            "readiness requires the exact fixed shared-lock path",
        )
    try:
        descriptor = lock.descriptor
        opened = os.fstat(descriptor)
        named = SHARED_LOCK_PATH.lstat()
        resolved = SHARED_LOCK_PATH.resolve(strict=True)
    except OSError as error:
        raise ReadinessError(
            "shared-lock-raced",
            "shared lock cannot be revalidated while held",
        ) from error
    if (
        _fingerprint(opened) != lock._state.identity
        or _fingerprint(named) != lock._state.identity
        or resolved != SHARED_LOCK_PATH
    ):
        raise ReadinessError(
            "shared-lock-raced",
            "shared lock identity changed during readiness",
        )
    observed = _lock_identity_record(
        opened,
        descriptor=descriptor,
        path=SHARED_LOCK_PATH,
    )
    return {
        key: value
        for key, value in observed.items()
        if key
        not in {
            "release_attempted",
            "release_completed",
            "release_error_code",
            "release_result",
            "shared_across_campaigns",
        }
    }


def evaluate_sdk_readiness_under_lock(
    lock: ReadinessLock,
) -> dict[str, object]:
    """Run exactly two scans while leaving the caller's lock ownership active."""

    completed_scans: list[dict[str, object]] = []
    try:
        lock_before = _assert_lock_active(lock)
        first = _scan_sdk_tree_once()
        completed_scans.append(first)
        lock_between = _assert_lock_active(lock)
        second = _scan_sdk_tree_once()
        completed_scans.append(second)
        lock_after = _assert_lock_active(lock)
        if lock_before != lock_between or lock_before != lock_after:
            raise ReadinessError(
                "shared-lock-raced",
                "shared lock identity differed across readiness scans",
            )
    except ReadinessError as error:
        error.completed_scans = completed_scans
        raise
    except Exception as error:
        wrapped = ReadinessError(
            "sdk-readiness-evaluation-error",
            "SDK readiness evaluation failed safely",
        )
        wrapped.completed_scans = completed_scans
        raise wrapped from error

    first_sha256 = _sha256(first)
    second_sha256 = _sha256(second)
    identical = first == second and first_sha256 == second_sha256
    violations = [
        *list(first["violations"]),
        *list(second["violations"]),
    ]
    if not identical:
        violations.append(
            _violation("sdk-snapshot-drift", SDK_ROOT_TEXT, entry_type="directory")
        )
    violations = _deduplicate_violations(violations)
    qualified = (
        bool(first["scan_complete"])
        and bool(second["scan_complete"])
        and identical
        and not violations
    )
    return {
        "advisory_only": True,
        "authority": dict(AUTHORITY),
        "claim_consumed": False,
        "launch_counts": dict(ZERO_LAUNCH_COUNTS),
        "qualified": qualified,
        "schema": READINESS_SCHEMA,
        "sdk_root": {
            "expected_mode_octal": f"{EXPECTED_SDK_ROOT_MODE:04o}",
            "expected_path": SDK_ROOT_TEXT,
            "expected_uid": EXPECTED_UID,
        },
        "shared_lock": {
            **lock_before,
            "active_after_readiness": lock.active,
            "continuously_held_during_scans": True,
        },
        "scans": {
            "count": 2,
            "first": first,
            "first_sha256": first_sha256,
            "identical": identical,
            "second": second,
            "second_sha256": second_sha256,
        },
        "violations": violations,
    }


def evaluate_sdk_readiness() -> dict[str, object]:
    """Acquire/release the shared lock for a repeatable advisory check."""

    try:
        lock = acquire_shared_lock()
    except ReadinessError as error:
        return _infrastructure_failure_record(error)
    except Exception:
        return _infrastructure_failure_record(
            ReadinessError(
                "shared-lock-acquisition-error",
                "shared lock acquisition failed safely",
            )
        )

    release_error: BaseException | None = None
    try:
        try:
            record = evaluate_sdk_readiness_under_lock(lock)
        except ReadinessError as error:
            record = _infrastructure_failure_record(error, lock=lock)
        except Exception:
            record = _infrastructure_failure_record(
                ReadinessError(
                    "sdk-readiness-evaluation-error",
                    "SDK readiness evaluation failed safely",
                ),
                lock=lock,
            )
    finally:
        try:
            lock.release()
        except (KeyboardInterrupt, SystemExit):
            raise
        except BaseException as error:  # noqa: BLE001
            release_error = error

    shared = record["shared_lock"]
    assert isinstance(shared, dict)
    shared.update(
        {
            "active_after_readiness": lock.active,
            "release_attempted": lock.record["release_attempted"],
            "release_completed": lock.record["release_completed"],
            "release_error_code": lock.record["release_error_code"],
            "release_result": lock.record["release_result"],
            "released_before_output": lock.record["release_completed"] is True,
        }
    )
    if release_error is not None:
        record["qualified"] = False
        violations = list(record["violations"])
        violations.append(
            _violation("shared-lock-release-error", SHARED_LOCK_PATH_TEXT)
        )
        record["violations"] = _deduplicate_violations(violations)
    return record


def _infrastructure_failure_record(
    error: ReadinessError,
    *,
    lock: ReadinessLock | None = None,
) -> dict[str, object]:
    completed = getattr(error, "completed_scans", [])
    if not isinstance(completed, list) or any(
        not isinstance(snapshot, dict) for snapshot in completed
    ):
        completed = []
    completed = completed[:2]
    first = completed[0] if completed else None
    second = completed[1] if len(completed) == 2 else None
    first_sha256 = _sha256(first) if first is not None else None
    second_sha256 = _sha256(second) if second is not None else None
    identical = (
        first is not None
        and second is not None
        and first == second
        and first_sha256 == second_sha256
    )
    violations: list[dict[str, object]] = []
    for snapshot in completed:
        snapshot_violations = snapshot.get("violations")
        if isinstance(snapshot_violations, list):
            violations.extend(
                violation
                for violation in snapshot_violations
                if isinstance(violation, dict)
            )
    violations.append(_violation(error.code, SHARED_LOCK_PATH_TEXT))

    if lock is None:
        shared_lock: dict[str, object] = {
            "acquired": False,
            "active_after_readiness": False,
            "continuously_held_during_scans": False,
            "ctime_ns": None,
            "descriptor": None,
            "device": None,
            "gid": None,
            "identity_sha256": None,
            "inode": None,
            "mode_octal": None,
            "mtime_ns": None,
            "nlink": None,
            "path": SHARED_LOCK_PATH_TEXT,
            "release_attempted": False,
            "release_completed": False,
            "release_error_code": None,
            "release_result": "not-acquired",
            "released_before_output": False,
            "resolved_path": None,
            "size_bytes": None,
            "uid": None,
        }
    else:
        source = lock.record
        shared_lock = {
            key: source[key]
            for key in (
                "acquired",
                "ctime_ns",
                "descriptor",
                "device",
                "gid",
                "identity_sha256",
                "inode",
                "mode_octal",
                "mtime_ns",
                "nlink",
                "path",
                "resolved_path",
                "size_bytes",
                "uid",
            )
        }
        shared_lock.update(
            {
                "active_after_readiness": lock.active,
                "continuously_held_during_scans": False,
                "release_attempted": source["release_attempted"],
                "release_completed": source["release_completed"],
                "release_error_code": source["release_error_code"],
                "release_result": source["release_result"],
                "released_before_output": False,
            }
        )

    return {
        "advisory_only": True,
        "authority": dict(AUTHORITY),
        "claim_consumed": False,
        "launch_counts": dict(ZERO_LAUNCH_COUNTS),
        "qualified": False,
        "schema": READINESS_SCHEMA,
        "sdk_root": {
            "expected_mode_octal": f"{EXPECTED_SDK_ROOT_MODE:04o}",
            "expected_path": SDK_ROOT_TEXT,
            "expected_uid": EXPECTED_UID,
        },
        "shared_lock": shared_lock,
        "scans": {
            "count": len(completed),
            "first": first,
            "first_sha256": first_sha256,
            "identical": identical,
            "second": second,
            "second_sha256": second_sha256,
        },
        "violations": _deduplicate_violations(violations),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the non-consuming Experiment016 D0R2 SDK readiness gate."
    )
    parser.parse_args(argv)
    try:
        record = evaluate_sdk_readiness()
    except ReadinessError as error:
        record = _infrastructure_failure_record(error)
    sys.stdout.buffer.write(canonical_record_bytes(record))
    return 0 if record["qualified"] is True else 3


if __name__ == "__main__":
    raise SystemExit(main())
