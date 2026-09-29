"""Create and validate the D0R4 v2 failure-only recovery seal.

The recovery seal is a new namespace.  It never writes to the consumed D0R4
campaign and never reuses the original canonical core-seal path.  The complete
live campaign is captured through descriptor-relative, no-follow reads and is
required to equal the byte-pinned 63-member emergency inventory.  The 18
permissive members are admitted only because the same pinned inventory places
all of them under the compiler-created ``source/out`` subtree.

The raw emergency tar remains external.  Its bytes are rehashed and bound, but
are not vendored into the recovery seal.  This module never launches a
compiler, simulator, runtime, or WSE workload.
"""

from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
import io
import json
import os
import stat
import sys
import tarfile
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Final

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
SEALER_PATH: Final = Path(__file__).resolve()
VERIFIER_RELATIVE_PATH: Final = Path(
    "tools/verify_exp016_d0r4_v2_failure_repair_v1.py"
)
VERIFIER_PATH: Final = REPOSITORY_ROOT / VERIFIER_RELATIVE_PATH
VERIFIER_SHA256: Final = (
    "3f1594070e1b5d0aa8d736ffebb1ea5080f88bbe44d43dc8f60badacaaf09bba"
)
MANIFEST_SCHEMA_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/exp016-d0r4-v2-failure-recovery-seal-manifest-schema-v1.json"
)

CAMPAIGN_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001"
)
CAMPAIGN_CONTAINER_ROOT: Final = CAMPAIGN_ROOT.parent
CAMPAIGN_INVENTORY_ROOT: Final = "exp016-d0r4-target-compile-v2"
UNSAFE_PREFIX: Final = (
    "exp016-d0r4-target-compile-v2/run-001/source/out"
)
EXPECTED_MEMBER_COUNT: Final = 63
EXPECTED_UNSAFE_MEMBER_COUNT: Final = 18

RECOVERY_SEAL_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence-archives/"
    "exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1"
)
RECOVERY_SEAL_STAGING_ROOT: Final = RECOVERY_SEAL_ROOT.with_name(
    f"{RECOVERY_SEAL_ROOT.name}.staging"
)
RECOVERY_ARCHIVE_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1.tar"
)
RECOVERY_MANIFEST_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1.manifest.json"
)

INVENTORY_SHA256: Final = (
    "669dc0b39484106caf3e452b7509ed1565e6453c09c12ef15c071dac08cbd4dd"
)
INVENTORY_SIZE: Final = 11_946
RAW_ARCHIVE_SHA256: Final = (
    "f8a11b521addee2fb423b15a4e98de803bf14cb4515e51c243034d4269599350"
)
RAW_ARCHIVE_SIZE: Final = 952_320
RECEIPT_SHA256: Final = (
    "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3"
)
RECEIPT_SIZE: Final = 533_996
SIDECAR_SHA256: Final = (
    "73a96b21f865e5e9393434743ebd17d6b77dd31b140ef1c23fa95017b0b38af3"
)
CLAIM_SHA256: Final = (
    "a7f21de0bbcb0f6f1f17f978c8aee633f1d73e643499c80f80cabc29e1495f8b"
)
REPLAY_STDOUT_SHA256: Final = hashlib.sha256(b"").hexdigest()
REPLAY_STDOUT_SIZE: Final = 0
REPLAY_STDERR_SHA256: Final = (
    "a93e7bb464ea6d3e2f4704c5f103110eaff0b85ea7c11894b78c9494b89279c3"
)
REPLAY_STDERR_SIZE: Final = 1_230
REPLAY_EXIT_SHA256: Final = (
    "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b"
)
REPLAY_EXIT_BYTES: Final = b"1"

MANIFEST_SCHEMA: Final = (
    "waferqeq.experiment016.d0r4-v2-failure-recovery-seal-manifest.v1"
)
MANIFEST_VERSION: Final = 1
MANIFEST_STATUS: Final = "sealed-quarantined-d0r4-v2-failure-only"
ARCHIVE_PROFILE: Final = "waferqeq.d0r4-v2-failure-recovery-ustar.v1"
AUTHORITY: Final = {
    "advances_to_f0": False,
    "chemistry_claim": False,
    "compiler_observation_authenticated": False,
    "eligible_for_f0_closure": False,
    "execution": False,
    "output_custody_authenticated": False,
    "performance_claim": False,
    "runtime_launch": False,
    "simulator_launch": False,
    "target_compile_established": False,
    "trusted_compile": False,
    "wse_launch": False,
}

MAX_INPUT_BYTES: Final = 64 * 1024 * 1024
MAX_ARCHIVE_BYTES: Final = 64 * 1024 * 1024
MAX_MEMBERS: Final = 256
MAX_CAMPAIGN_FILE_BYTES: Final = 4 * 1024 * 1024


class RecoverySealError(RuntimeError):
    """Raised when recovery sealing or validation fails closed."""


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=True,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_json(payload: bytes, *, context: str) -> object:
    def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in items:
            if key in result:
                raise RecoverySealError(f"{context} has duplicate key {key!r}")
            result[key] = value
        return result

    try:
        return json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=pairs,
            parse_constant=lambda token: (_ for _ in ()).throw(
                ValueError(f"non-finite token {token}")
            ),
        )
    except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
        raise RecoverySealError(f"{context} is not strict JSON") from error


def _fingerprint(value: os.stat_result) -> tuple[int, ...]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_uid,
        value.st_gid,
        value.st_nlink,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _host_identity(value: os.stat_result) -> dict[str, object]:
    return {
        "device": value.st_dev,
        "gid": value.st_gid,
        "inode": value.st_ino,
        "mode_octal": f"{stat.S_IMODE(value.st_mode):04o}",
        "nlink": value.st_nlink,
        "size_bytes": value.st_size,
        "uid": value.st_uid,
    }


def _directory_anchor(value: os.stat_result) -> tuple[int, int, int, int, int]:
    return (value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid)


def _read_stable_file(
    path: Path,
    *,
    maximum: int,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
    expected_mode: str | None = None,
) -> tuple[bytes, dict[str, object]]:
    try:
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode):
            raise RecoverySealError(f"unsafe file type: {path}")
        if before.st_nlink != 1:
            raise RecoverySealError(f"unsafe link count: {path}")
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        try:
            opened = os.fstat(descriptor)
            if _fingerprint(before) != _fingerprint(opened):
                raise RecoverySealError(f"file raced before open: {path}")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
                if not chunk:
                    break
                total += len(chunk)
                if total > maximum:
                    raise RecoverySealError(f"file exceeds bound: {path}")
                chunks.append(chunk)
            opened_after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        after = path.lstat()
    except OSError as error:
        raise RecoverySealError(f"cannot read stable file: {path}") from error
    if not (
        _fingerprint(before)
        == _fingerprint(opened)
        == _fingerprint(opened_after)
        == _fingerprint(after)
    ):
        raise RecoverySealError(f"file changed during read: {path}")
    payload = b"".join(chunks)
    digest = _sha(payload)
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if expected_sha256 is not None and digest != expected_sha256:
        raise RecoverySealError(f"file digest differs: {path}")
    if expected_size is not None and len(payload) != expected_size:
        raise RecoverySealError(f"file size differs: {path}")
    if os.name == "posix" and expected_mode is not None and mode != expected_mode:
        raise RecoverySealError(f"file mode differs: {path}")
    return payload, {
        "path": path.as_posix(),
        "sha256": digest,
        "size_bytes": len(payload),
    }


def _read_stable_file_at(
    directory_fd: int,
    name: str,
    display_path: Path,
    *,
    maximum: int,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
    expected_mode: str | None = None,
) -> tuple[bytes, dict[str, object]]:
    """Read one direct child through an already-custodied directory descriptor."""

    if not name or "/" in name or "\\" in name or name in {".", ".."}:
        raise RecoverySealError(f"unsafe direct child name: {name!r}")
    try:
        before = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
        if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode):
            raise RecoverySealError(f"unsafe file type: {display_path}")
        if before.st_nlink != 1:
            raise RecoverySealError(f"unsafe link count: {display_path}")
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(name, flags, dir_fd=directory_fd)
        try:
            opened = os.fstat(descriptor)
            if _fingerprint(before) != _fingerprint(opened):
                raise RecoverySealError(f"file raced before open: {display_path}")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
                if not chunk:
                    break
                total += len(chunk)
                if total > maximum:
                    raise RecoverySealError(f"file exceeds bound: {display_path}")
                chunks.append(chunk)
            opened_after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        after = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
    except OSError as error:
        raise RecoverySealError(f"cannot read stable file: {display_path}") from error
    if not (
        _fingerprint(before)
        == _fingerprint(opened)
        == _fingerprint(opened_after)
        == _fingerprint(after)
    ):
        raise RecoverySealError(f"file changed during read: {display_path}")
    payload = b"".join(chunks)
    digest = _sha(payload)
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if expected_sha256 is not None and digest != expected_sha256:
        raise RecoverySealError(f"file digest differs: {display_path}")
    if expected_size is not None and len(payload) != expected_size:
        raise RecoverySealError(f"file size differs: {display_path}")
    if os.name == "posix" and expected_mode is not None and mode != expected_mode:
        raise RecoverySealError(f"file mode differs: {display_path}")
    return payload, {
        "path": display_path.as_posix(),
        "sha256": digest,
        "size_bytes": len(payload),
    }


def _safe_relative(path: str) -> PurePosixPath:
    candidate = PurePosixPath(path)
    if (
        not path
        or candidate.is_absolute()
        or any(part in {"", ".", ".."} for part in candidate.parts)
        or "\\" in path
        or "\x00" in path
    ):
        raise RecoverySealError(f"unsafe relative path: {path!r}")
    return candidate


def validate_inventory(payload: bytes) -> tuple[dict[str, object], list[dict[str, object]]]:
    if _sha(payload) != INVENTORY_SHA256 or len(payload) != INVENTORY_SIZE:
        raise RecoverySealError("quarantine inventory identity differs")
    value = _strict_json(payload, context="quarantine inventory")
    if not isinstance(value, dict) or set(value) != {
        "archive_sha256",
        "archive_size_bytes",
        "authoritative_core_seal",
        "authority",
        "campaign_receipt_sha256",
        "label",
        "members",
        "schema",
    }:
        raise RecoverySealError("quarantine inventory root differs")
    if (
        value["archive_sha256"] != RAW_ARCHIVE_SHA256
        or value["archive_size_bytes"] != RAW_ARCHIVE_SIZE
        or value["authoritative_core_seal"] is not False
        or value["authority"]
        != {"compiler_observation": False, "target_compile_established": False}
        or value["campaign_receipt_sha256"] != RECEIPT_SHA256
        or value["label"]
        != "non-authoritative emergency preservation snapshot; not canonical closure evidence"
        or value["schema"]
        != "waferqeq.exp016.d0r4-v2-raw-quarantine-snapshot.v1"
        or not isinstance(value["members"], list)
        or len(value["members"]) != EXPECTED_MEMBER_COUNT
    ):
        raise RecoverySealError("quarantine inventory binding differs")
    rows: list[dict[str, object]] = []
    paths: list[str] = []
    unsafe: list[str] = []
    for item in value["members"]:
        if not isinstance(item, dict) or set(item) not in (
            {"mode_octal", "path", "size_bytes", "type"},
            {"mode_octal", "path", "sha256", "size_bytes", "type"},
        ):
            raise RecoverySealError("inventory member keys differ")
        path = item.get("path")
        kind = item.get("type")
        mode = item.get("mode_octal")
        if not isinstance(path, str) or not isinstance(mode, str):
            raise RecoverySealError("inventory member types differ")
        _safe_relative(path)
        if kind == "directory":
            if set(item) != {"mode_octal", "path", "size_bytes", "type"} or item[
                "size_bytes"
            ] != 0:
                raise RecoverySealError("inventory directory differs")
        elif kind == "file":
            if (
                set(item) != {"mode_octal", "path", "sha256", "size_bytes", "type"}
                or not isinstance(item["size_bytes"], int)
                or item["size_bytes"] < 0
                or item["size_bytes"] > MAX_CAMPAIGN_FILE_BYTES
                or not isinstance(item["sha256"], str)
                or len(item["sha256"]) != 64
            ):
                raise RecoverySealError("inventory file differs")
        else:
            raise RecoverySealError("inventory member type differs")
        try:
            mode_value = int(mode, 8)
        except ValueError as error:
            raise RecoverySealError("inventory mode differs") from error
        if f"{mode_value:04o}" != mode:
            raise RecoverySealError("inventory mode is noncanonical")
        if mode_value & 0o022:
            unsafe.append(path)
        rows.append(dict(item))
        paths.append(path)
    if paths != sorted(paths, key=lambda text: text.encode("ascii")) or len(paths) != len(
        set(paths)
    ):
        raise RecoverySealError("inventory member order differs")
    if paths[0] != CAMPAIGN_INVENTORY_ROOT:
        raise RecoverySealError("inventory campaign root differs")
    if len(unsafe) != EXPECTED_UNSAFE_MEMBER_COUNT or any(
        path != UNSAFE_PREFIX and not path.startswith(f"{UNSAFE_PREFIX}/")
        for path in unsafe
    ):
        raise RecoverySealError("unsafe member allowance differs")
    return value, rows


def _portable_row(
    relative: str,
    expected: dict[str, object],
    payload: bytes | None,
) -> dict[str, object]:
    row = {
        "mode_octal": expected["mode_octal"],
        "path": relative,
        "size_bytes": 0 if expected["type"] == "directory" else len(payload or b""),
        "type": expected["type"],
    }
    if expected["type"] == "file":
        row["sha256"] = _sha(payload or b"")
    return row


def capture_campaign(
    root: Path,
    expected_rows: list[dict[str, object]],
) -> tuple[list[dict[str, object]], dict[str, bytes], list[dict[str, object]]]:
    """Capture the complete campaign with descriptor-relative no-follow reads."""

    if os.name != "posix":
        raise RecoverySealError("campaign capture requires Linux descriptor semantics")
    expected = {str(row["path"]): row for row in expected_rows}
    if set(expected) != {str(row["path"]) for row in expected_rows}:
        raise RecoverySealError("duplicate expected campaign path")
    owner_uid = os.geteuid()
    owner_gid = os.getegid()
    portable: list[dict[str, object]] = []
    payloads: dict[str, bytes] = {}
    host_rows: list[dict[str, object]] = []

    root_parent = root.parent
    root_name = root.name
    parent_fd = os.open(
        root_parent,
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0),
    )

    def read_entry(parent: int, name: str, relative: str) -> None:
        expected_row = expected.get(relative)
        if expected_row is None:
            raise RecoverySealError(f"unexpected campaign member: {relative}")
        before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        if stat.S_ISLNK(before.st_mode):
            raise RecoverySealError(f"campaign symlink forbidden: {relative}")
        kind = str(expected_row["type"])
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        if kind == "directory":
            flags |= getattr(os, "O_DIRECTORY", 0)
        descriptor = os.open(name, flags, dir_fd=parent)
        try:
            opened = os.fstat(descriptor)
            if _fingerprint(before) != _fingerprint(opened):
                raise RecoverySealError(f"campaign member raced before open: {relative}")
            if opened.st_uid != owner_uid or opened.st_gid != owner_gid or opened.st_nlink < 1:
                raise RecoverySealError(f"campaign ownership differs: {relative}")
            mode = f"{stat.S_IMODE(opened.st_mode):04o}"
            if mode != expected_row["mode_octal"]:
                raise RecoverySealError(f"campaign mode differs: {relative}")
            payload: bytes | None = None
            if kind == "directory":
                if not stat.S_ISDIR(opened.st_mode):
                    raise RecoverySealError(f"campaign directory differs: {relative}")
                names = os.listdir(descriptor)
                if any(not isinstance(child, str) for child in names):
                    raise RecoverySealError("campaign name is not text")
                names.sort(key=lambda text: text.encode("utf-8"))
                for child in names:
                    if child in {"", ".", ".."} or "/" in child or "\x00" in child:
                        raise RecoverySealError("unsafe campaign child name")
                    read_entry(descriptor, child, f"{relative}/{child}")
            elif kind == "file":
                if not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1:
                    raise RecoverySealError(f"campaign file differs: {relative}")
                chunks: list[bytes] = []
                total = 0
                maximum = int(expected_row["size_bytes"])
                while True:
                    chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > maximum:
                        raise RecoverySealError(f"campaign file exceeds inventory: {relative}")
                    chunks.append(chunk)
                payload = b"".join(chunks)
            else:
                raise RecoverySealError("campaign member kind differs")
            opened_after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        after = os.stat(name, dir_fd=parent, follow_symlinks=False)
        if not (
            _fingerprint(before)
            == _fingerprint(opened)
            == _fingerprint(opened_after)
            == _fingerprint(after)
        ):
            raise RecoverySealError(f"campaign member changed during read: {relative}")
        row = _portable_row(relative, expected_row, payload)
        if row != expected_row:
            raise RecoverySealError(f"campaign member identity differs: {relative}")
        portable.append(row)
        if payload is not None:
            payloads[relative] = payload
        host_rows.append(
            {
                "before_open_after_equal": True,
                "identity": _host_identity(before),
                "path": relative,
            }
        )

    try:
        read_entry(parent_fd, root_name, root_name)
    finally:
        os.close(parent_fd)
    portable.sort(key=lambda row: str(row["path"]).encode("ascii"))
    host_rows.sort(key=lambda row: str(row["path"]).encode("ascii"))
    if portable != expected_rows or len(portable) != EXPECTED_MEMBER_COUNT:
        raise RecoverySealError("complete campaign membership differs")
    return portable, payloads, host_rows


def _load_verifier() -> ModuleType:
    if len(VERIFIER_SHA256) != 64:
        raise RecoverySealError("repair verifier pin is not frozen")
    payload, _identity_record = _read_stable_file(
        VERIFIER_PATH,
        maximum=4 * 1024 * 1024,
        expected_sha256=VERIFIER_SHA256,
        expected_mode="0644",
    )
    name = "_waferqeq_exp016_d0r4_v2_failure_repair_verifier"
    module = ModuleType(name)
    module.__file__ = str(VERIFIER_PATH)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(payload, str(VERIFIER_PATH), "exec", dont_inherit=True)
        exec(code, module.__dict__)  # noqa: S102 - digest/mode-pinned stable-read source bytes
    except Exception as error:
        raise RecoverySealError("repair verifier import failed") from error
    return module


def _identity(path: str, payload: bytes) -> dict[str, object]:
    return {"path": path, "sha256": _sha(payload), "size_bytes": len(payload)}


def _tar_member(
    archive: tarfile.TarFile,
    *,
    path: str,
    mode: int,
    payload: bytes | None,
) -> None:
    _safe_relative(path)
    info = tarfile.TarInfo(path + ("/" if payload is None and not path.endswith("/") else ""))
    info.mode = mode
    info.uid = 0
    info.gid = 0
    info.uname = ""
    info.gname = ""
    info.mtime = 0
    if payload is None:
        info.type = tarfile.DIRTYPE
        info.size = 0
        archive.addfile(info)
    else:
        info.type = tarfile.REGTYPE
        info.size = len(payload)
        archive.addfile(info, io.BytesIO(payload))


def assemble_archive(
    campaign_rows: list[dict[str, object]],
    campaign_payloads: dict[str, bytes],
    compact_inputs: dict[str, bytes],
) -> tuple[bytes, list[dict[str, object]]]:
    members: list[tuple[str, int, bytes | None]] = []
    for row in campaign_rows:
        path = f"campaign/{row['path']}"
        payload = (
            campaign_payloads[str(row["path"])] if row["type"] == "file" else None
        )
        members.append((path, int(str(row["mode_octal"]), 8), payload))
    for path, payload in compact_inputs.items():
        members.append((path, 0o600, payload))
    members.sort(key=lambda row: row[0].encode("ascii"))
    if len(members) > MAX_MEMBERS or len({row[0] for row in members}) != len(members):
        raise RecoverySealError("recovery archive member set differs")
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for path, mode, payload in members:
            _tar_member(archive, path=path, mode=mode, payload=payload)
    payload = buffer.getvalue()
    if len(payload) > MAX_ARCHIVE_BYTES:
        raise RecoverySealError("recovery archive exceeds bound")
    manifest_rows = []
    for path, mode, member_payload in members:
        row = {
            "mode_octal": f"{mode:04o}",
            "path": path,
            "size_bytes": 0 if member_payload is None else len(member_payload),
            "type": "directory" if member_payload is None else "file",
        }
        if member_payload is not None:
            row["sha256"] = _sha(member_payload)
        manifest_rows.append(row)
    return payload, manifest_rows


def _same_host_observations(
    scans: list[list[dict[str, object]]],
) -> list[dict[str, object]]:
    if len(scans) != 3:
        raise RecoverySealError("three campaign scans are required")
    by_scan = [
        {str(row["path"]): row for row in scan}
        for scan in scans
    ]
    paths = sorted(by_scan[0], key=lambda text: text.encode("ascii"))
    if any(set(rows) != set(paths) for rows in by_scan):
        raise RecoverySealError("campaign host scan membership differs")
    result = []
    for path in paths:
        observations = [rows[path]["identity"] for rows in by_scan]
        if observations[0] != observations[1] or observations[1] != observations[2]:
            raise RecoverySealError(f"campaign changed across seal scans: {path}")
        if any(rows[path]["before_open_after_equal"] is not True for rows in by_scan):
            raise RecoverySealError("direct-read continuity differs")
        result.append(
            {
                "before_open_after_equal": True,
                "observations": observations,
                "path": path,
            }
        )
    return result


def _verification_payload(
    verifier: ModuleType,
    path: Path,
    *,
    expected: dict[str, object],
    context: str,
) -> bytes:
    raw, _ = _read_stable_file(path, maximum=1024 * 1024, expected_mode="0600")
    if raw != verifier.canonical_json_bytes(expected) + b"\n":
        raise RecoverySealError(f"{context} verification record differs")
    return raw


def prepare_inputs(
    *,
    receipt_path: Path,
    sidecar_path: Path,
    claim_path: Path,
    offline_verification_path: Path,
    same_host_verification_path: Path,
    replay_stdout_path: Path,
    replay_stderr_path: Path,
    replay_exit_path: Path,
    inventory_path: Path,
    raw_archive_path: Path,
) -> tuple[
    ModuleType,
    list[dict[str, object]],
    dict[str, bytes],
    list[dict[str, object]],
]:
    verifier = _load_verifier()
    receipt, _ = _read_stable_file(
        receipt_path,
        maximum=MAX_INPUT_BYTES,
        expected_sha256=RECEIPT_SHA256,
        expected_size=RECEIPT_SIZE,
        expected_mode="0600",
    )
    sidecar, _ = _read_stable_file(
        sidecar_path,
        maximum=4096,
        expected_sha256=SIDECAR_SHA256,
        expected_mode="0600",
    )
    claim, _ = _read_stable_file(
        claim_path,
        maximum=4096,
        expected_sha256=CLAIM_SHA256,
        expected_mode="0600",
    )
    offline_expected = verifier.verify_failure_artifacts(
        receipt_path, sidecar_path, claim_path, same_host=False
    )
    same_host_expected = verifier.verify_failure_artifacts(
        receipt_path, sidecar_path, claim_path, same_host=True
    )
    verifier.validate_verification_result(offline_expected, same_host=False)
    verifier.validate_verification_result(same_host_expected, same_host=True)
    offline_controls = offline_expected["repair_tool_custody"]["controls"]
    same_host_controls = same_host_expected["repair_tool_custody"]["controls"]
    if offline_controls != same_host_controls:
        raise RecoverySealError("repair verification control custody differs")
    custody_by_path = {str(row["path"]): row for row in same_host_controls}
    if len(custody_by_path) != len(verifier.CONTROL_RELATIVE_PATHS):
        raise RecoverySealError("repair control custody membership differs")
    offline = _verification_payload(
        verifier,
        offline_verification_path,
        expected=offline_expected,
        context="offline",
    )
    same_host = _verification_payload(
        verifier,
        same_host_verification_path,
        expected=same_host_expected,
        context="same-host",
    )
    stdout, _ = _read_stable_file(
        replay_stdout_path,
        maximum=4096,
        expected_sha256=REPLAY_STDOUT_SHA256,
        expected_size=REPLAY_STDOUT_SIZE,
        expected_mode="0600",
    )
    stderr, _ = _read_stable_file(
        replay_stderr_path,
        maximum=4096,
        expected_sha256=REPLAY_STDERR_SHA256,
        expected_size=REPLAY_STDERR_SIZE,
        expected_mode="0600",
    )
    exit_status, _ = _read_stable_file(
        replay_exit_path,
        maximum=8,
        expected_sha256=REPLAY_EXIT_SHA256,
        expected_size=len(REPLAY_EXIT_BYTES),
        expected_mode="0600",
    )
    if exit_status != REPLAY_EXIT_BYTES:
        raise RecoverySealError("frozen verifier replay exit status differs")
    inventory, _ = _read_stable_file(
        inventory_path,
        maximum=64 * 1024,
        expected_sha256=INVENTORY_SHA256,
        expected_size=INVENTORY_SIZE,
        expected_mode="0600",
    )
    _, inventory_rows = validate_inventory(inventory)
    _read_stable_file(
        raw_archive_path,
        maximum=2 * 1024 * 1024,
        expected_sha256=RAW_ARCHIVE_SHA256,
        expected_size=RAW_ARCHIVE_SIZE,
        expected_mode="0600",
    )
    custody = verifier.canonical_json_bytes(
        same_host_expected["repair_tool_custody"]
    ) + b"\n"
    compact = {
        "closure-inputs/attempt.claim": claim,
        f"closure-inputs/{verifier.RECEIPT_NAME}": receipt,
        f"closure-inputs/{verifier.SIDECAR_NAME}": sidecar,
        "closure-inputs/frozen-verifier-replay.exit-status": exit_status,
        "closure-inputs/frozen-verifier-replay.stderr": stderr,
        "closure-inputs/frozen-verifier-replay.stdout": stdout,
        "closure-inputs/quarantine-inventory-v1.json": inventory,
        "closure-inputs/repair-tool-custody.json": custody,
        "closure-inputs/verification-offline.json": offline,
        "closure-inputs/verification-same-host.json": same_host,
    }
    for relative in verifier.CONTROL_RELATIVE_PATHS:
        control, control_identity = _read_stable_file(
            REPOSITORY_ROOT / relative,
            maximum=4 * 1024 * 1024,
            expected_mode="0644",
        )
        expected_control = custody_by_path.get(relative.as_posix())
        if expected_control != {
            "path": relative.as_posix(),
            "sha256": control_identity["sha256"],
            "size_bytes": control_identity["size_bytes"],
        }:
            raise RecoverySealError(
                f"repair control changed after verification: {relative.as_posix()}"
            )
        compact[f"controls/{relative.as_posix()}"] = control
    bindings = [_identity(path, compact[path]) for path in sorted(compact)]
    return verifier, inventory_rows, compact, bindings


def assemble_manifest(
    *,
    archive_path: Path,
    archive_payload: bytes,
    member_rows: list[dict[str, object]],
    input_bindings: list[dict[str, object]],
    host_observations: list[dict[str, object]],
) -> dict[str, object]:
    return {
        "archive": _identity(archive_path.as_posix(), archive_payload),
        "authority": dict(AUTHORITY),
        "campaign_capture": {
            "host_identity_observations": host_observations,
            "inventory_sha256": INVENTORY_SHA256,
            "member_count": EXPECTED_MEMBER_COUNT,
            "scan_count": 3,
            "stable_direct_reads": True,
            "unsafe_member_count": EXPECTED_UNSAFE_MEMBER_COUNT,
            "unsafe_member_prefix": UNSAFE_PREFIX,
        },
        "external_raw_quarantine": {
            "archive_rehashed": True,
            "sha256": RAW_ARCHIVE_SHA256,
            "size_bytes": RAW_ARCHIVE_SIZE,
            "vendored_in_recovery_seal": False,
        },
        "input_bindings": input_bindings,
        "members": member_rows,
        "profile": ARCHIVE_PROFILE,
        "schema": MANIFEST_SCHEMA,
        "status": MANIFEST_STATUS,
        "version": MANIFEST_VERSION,
    }


def _write_file(path: Path, payload: bytes) -> None:
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0),
        0o600,
    )
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise RecoverySealError("seal write failed")
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _path_lexists(path: Path) -> bool:
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    except OSError as error:
        raise RecoverySealError(f"cannot inspect publication path: {path}") from error
    return True


def _open_secure_directory(
    path: Path, *, expected_mode: str
) -> tuple[int, tuple[int, int, int, int, int]]:
    """Open one owner-controlled directory without following the leaf."""

    try:
        before = path.lstat()
        if not stat.S_ISDIR(before.st_mode) or stat.S_ISLNK(before.st_mode):
            raise RecoverySealError(f"unsafe directory type: {path}")
        descriptor = os.open(
            path,
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_NOFOLLOW", 0),
        )
        opened = os.fstat(descriptor)
        after = path.lstat()
    except OSError as error:
        raise RecoverySealError(f"cannot open secure directory: {path}") from error
    if not (
        _fingerprint(before) == _fingerprint(opened) == _fingerprint(after)
        and opened.st_uid == os.geteuid()
        and opened.st_gid == os.getegid()
        and opened.st_nlink >= 2
        and f"{stat.S_IMODE(opened.st_mode):04o}" == expected_mode
    ):
        os.close(descriptor)
        raise RecoverySealError(f"directory custody differs: {path}")
    return descriptor, _directory_anchor(opened)


def _entry_absent(directory_fd: int, name: str) -> bool:
    try:
        os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
    except FileNotFoundError:
        return True
    except OSError as error:
        raise RecoverySealError(f"cannot inspect publication entry: {name}") from error
    return False


def _write_file_at(directory_fd: int, name: str, payload: bytes) -> None:
    descriptor = os.open(
        name,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0),
        0o600,
        dir_fd=directory_fd,
    )
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise RecoverySealError("seal write failed")
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _rename_no_replace_at(
    parent_fd: int,
    source_name: str,
    target_name: str,
) -> None:
    try:
        renameat2 = ctypes.CDLL(None, use_errno=True).renameat2
    except (AttributeError, OSError) as error:
        raise RecoverySealError("atomic no-replace publication is unavailable") from error
    renameat2.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint,
    ]
    renameat2.restype = ctypes.c_int
    result = renameat2(
        parent_fd,
        os.fsencode(source_name),
        parent_fd,
        os.fsencode(target_name),
        1,
    )
    if result != 0:
        error_number = ctypes.get_errno()
        if error_number == errno.EEXIST:
            raise RecoverySealError("recovery seal already exists")
        raise RecoverySealError("atomic no-replace publication failed") from OSError(
            error_number, os.strerror(error_number)
        )


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(
        path,
        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0),
    )
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def seal_recovery(
    *,
    seal_root: Path,
    staging_root: Path,
    campaign_root: Path,
    receipt_path: Path,
    sidecar_path: Path,
    claim_path: Path,
    offline_verification_path: Path,
    same_host_verification_path: Path,
    replay_stdout_path: Path,
    replay_stderr_path: Path,
    replay_exit_path: Path,
    inventory_path: Path,
    raw_archive_path: Path,
) -> dict[str, object]:
    if os.name != "posix":
        raise RecoverySealError("recovery sealing requires Linux")
    if _path_lexists(seal_root) or _path_lexists(staging_root):
        raise RecoverySealError("recovery seal or staging root already exists")
    if seal_root.parent != staging_root.parent or staging_root.name != f"{seal_root.name}.staging":
        raise RecoverySealError("recovery staging namespace differs")
    (
        _verifier,
        inventory_rows,
        compact_inputs,
        input_bindings,
    ) = prepare_inputs(
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        claim_path=claim_path,
        offline_verification_path=offline_verification_path,
        same_host_verification_path=same_host_verification_path,
        replay_stdout_path=replay_stdout_path,
        replay_stderr_path=replay_stderr_path,
        replay_exit_path=replay_exit_path,
        inventory_path=inventory_path,
        raw_archive_path=raw_archive_path,
    )
    first_rows, first_payloads, first_host = capture_campaign(
        campaign_root, inventory_rows
    )
    archive_payload, member_rows = assemble_archive(
        first_rows, first_payloads, compact_inputs
    )
    second_rows, second_payloads, second_host = capture_campaign(
        campaign_root, inventory_rows
    )
    if first_rows != second_rows or first_payloads != second_payloads:
        raise RecoverySealError("campaign changed before seal transaction")

    parent_fd, parent_fingerprint = _open_secure_directory(
        seal_root.parent, expected_mode="0700"
    )
    staging_fd: int | None = None
    try:
        if not _entry_absent(parent_fd, seal_root.name) or not _entry_absent(
            parent_fd, staging_root.name
        ):
            raise RecoverySealError("recovery seal publication collision")
        os.mkdir(staging_root.name, 0o700, dir_fd=parent_fd)
        staging_fd = os.open(
            staging_root.name,
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=parent_fd,
        )
        staging_identity = _directory_anchor(os.fstat(staging_fd))
        if (
            os.fstat(staging_fd).st_uid != os.geteuid()
            or os.fstat(staging_fd).st_gid != os.getegid()
            or f"{stat.S_IMODE(os.fstat(staging_fd).st_mode):04o}" != "0700"
        ):
            raise RecoverySealError("recovery staging custody differs")
        _write_file_at(staging_fd, RECOVERY_ARCHIVE_NAME, archive_payload)
        third_rows, third_payloads, third_host = capture_campaign(
            campaign_root, inventory_rows
        )
        if first_rows != third_rows or first_payloads != third_payloads:
            raise RecoverySealError("campaign changed during seal transaction")
        host_observations = _same_host_observations(
            [first_host, second_host, third_host]
        )
        final_archive_path = seal_root / RECOVERY_ARCHIVE_NAME
        manifest = assemble_manifest(
            archive_path=final_archive_path,
            archive_payload=archive_payload,
            member_rows=member_rows,
            input_bindings=input_bindings,
            host_observations=host_observations,
        )
        manifest_payload = canonical_json_bytes(manifest) + b"\n"
        _write_file_at(staging_fd, RECOVERY_MANIFEST_NAME, manifest_payload)
        os.fsync(staging_fd)
        if (
            _directory_anchor(os.fstat(staging_fd)) != staging_identity
            or _directory_anchor(os.fstat(parent_fd)) != parent_fingerprint
        ):
            raise RecoverySealError("publication directory identity changed")
        _rename_no_replace_at(parent_fd, staging_root.name, seal_root.name)
        os.fsync(parent_fd)
    finally:
        if staging_fd is not None:
            os.close(staging_fd)
        os.close(parent_fd)
    return manifest


def _archive_members(payload: bytes) -> tuple[list[dict[str, object]], dict[str, bytes]]:
    rows: list[dict[str, object]] = []
    files: dict[str, bytes] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:") as archive:
            members = archive.getmembers()
            if len(members) > MAX_MEMBERS:
                raise RecoverySealError("recovery archive member bound exceeded")
            for member in members:
                path = member.name[:-1] if member.isdir() and member.name.endswith("/") else member.name
                _safe_relative(path)
                if (
                    member.uid != 0
                    or member.gid != 0
                    or member.uname != ""
                    or member.gname != ""
                    or member.mtime != 0
                    or not (member.isdir() or member.isfile())
                ):
                    raise RecoverySealError("recovery archive metadata differs")
                row = {
                    "mode_octal": f"{member.mode:04o}",
                    "path": path,
                    "size_bytes": member.size,
                    "type": "directory" if member.isdir() else "file",
                }
                if member.isfile():
                    extracted = archive.extractfile(member)
                    if extracted is None:
                        raise RecoverySealError("recovery archive file unavailable")
                    file_payload = extracted.read(MAX_ARCHIVE_BYTES + 1)
                    if len(file_payload) != member.size:
                        raise RecoverySealError("recovery archive file size differs")
                    row["sha256"] = _sha(file_payload)
                    files[path] = file_payload
                rows.append(row)
    except (tarfile.TarError, OSError) as error:
        raise RecoverySealError("recovery archive is invalid") from error
    if [str(row["path"]) for row in rows] != sorted(
        (str(row["path"]) for row in rows), key=lambda text: text.encode("ascii")
    ) or len({str(row["path"]) for row in rows}) != len(rows):
        raise RecoverySealError("recovery archive order differs")
    return rows, files


def validate_preexisting_seal(
    seal_root: Path,
    *,
    current_campaign_root: Path | None = None,
    expected_inventory_rows: list[dict[str, object]] | None = None,
) -> tuple[dict[str, object], dict[str, bytes], dict[str, object]]:
    archive_path = seal_root / RECOVERY_ARCHIVE_NAME
    manifest_path = seal_root / RECOVERY_MANIFEST_NAME
    seal_fd, seal_anchor = _open_secure_directory(seal_root, expected_mode="0700")
    try:
        archive_payload, archive_identity = _read_stable_file_at(
            seal_fd,
            RECOVERY_ARCHIVE_NAME,
            archive_path,
            maximum=MAX_ARCHIVE_BYTES,
            expected_mode="0600",
        )
        manifest_payload, manifest_identity = _read_stable_file_at(
            seal_fd,
            RECOVERY_MANIFEST_NAME,
            manifest_path,
            maximum=4 * 1024 * 1024,
            expected_mode="0600",
        )
        try:
            seal_after = seal_root.lstat()
        except OSError as error:
            raise RecoverySealError("recovery seal root custody changed") from error
        if (
            _directory_anchor(os.fstat(seal_fd)) != seal_anchor
            or _directory_anchor(seal_after) != seal_anchor
            or not stat.S_ISDIR(seal_after.st_mode)
            or stat.S_ISLNK(seal_after.st_mode)
        ):
            raise RecoverySealError("recovery seal root custody changed")
    finally:
        os.close(seal_fd)
    manifest = _strict_json(manifest_payload, context="recovery manifest")
    if (
        not isinstance(manifest, dict)
        or set(manifest)
        != {
            "archive",
            "authority",
            "campaign_capture",
            "external_raw_quarantine",
            "input_bindings",
            "members",
            "profile",
            "schema",
            "status",
            "version",
        }
        or manifest_payload != canonical_json_bytes(manifest) + b"\n"
    ):
        raise RecoverySealError("recovery manifest root differs")
    if (
        manifest.get("schema") != MANIFEST_SCHEMA
        or manifest.get("version") != MANIFEST_VERSION
        or manifest.get("status") != MANIFEST_STATUS
        or manifest.get("profile") != ARCHIVE_PROFILE
        or manifest.get("authority") != AUTHORITY
        or manifest.get("archive")
        != {
            "path": archive_path.as_posix(),
            "sha256": archive_identity["sha256"],
            "size_bytes": archive_identity["size_bytes"],
        }
        or manifest.get("external_raw_quarantine")
        != {
            "archive_rehashed": True,
            "sha256": RAW_ARCHIVE_SHA256,
            "size_bytes": RAW_ARCHIVE_SIZE,
            "vendored_in_recovery_seal": False,
        }
    ):
        raise RecoverySealError("recovery manifest binding differs")
    rows, files = _archive_members(archive_payload)
    if len(rows) != 80 or manifest.get("members") != rows:
        raise RecoverySealError("recovery manifest member inventory differs")
    inventory_payload = files.get("closure-inputs/quarantine-inventory-v1.json")
    if inventory_payload is None:
        raise RecoverySealError("sealed inventory unavailable")
    _, sealed_inventory_rows = validate_inventory(inventory_payload)
    if expected_inventory_rows is not None and expected_inventory_rows != sealed_inventory_rows:
        raise RecoverySealError("caller inventory differs from sealed inventory")
    expected_inventory_rows = sealed_inventory_rows
    expected_campaign_rows = [
        {**row, "path": f"campaign/{row['path']}"}
        for row in expected_inventory_rows
    ]
    archived_by_path = {str(row["path"]): row for row in rows}
    if len(archived_by_path) != len(rows) or any(
        archived_by_path.get(str(row["path"])) != row
        for row in expected_campaign_rows
    ):
        raise RecoverySealError("archived campaign differs from pinned inventory")
    campaign_paths = {str(row["path"]) for row in expected_campaign_rows}
    noncampaign_rows = [row for row in rows if str(row["path"]) not in campaign_paths]
    if (
        len(noncampaign_rows) != 17
        or any(row["type"] != "file" or row["mode_octal"] != "0600" for row in noncampaign_rows)
    ):
        raise RecoverySealError("recovery evidence member set differs")
    compact_inputs = {
        path: payload for path, payload in files.items() if not path.startswith("campaign/")
    }
    campaign_payloads = {
        path[len("campaign/") :]: payload
        for path, payload in files.items()
        if path.startswith("campaign/")
    }
    rebuilt_archive, rebuilt_rows = assemble_archive(
        expected_inventory_rows,
        campaign_payloads,
        compact_inputs,
    )
    if rebuilt_archive != archive_payload or rebuilt_rows != rows:
        raise RecoverySealError("recovery archive is not canonical")

    bindings = manifest.get("input_bindings")
    expected_bindings = [
        _identity(path, compact_inputs[path]) for path in sorted(compact_inputs)
    ]
    if (
        not isinstance(bindings, list)
        or len(bindings) != 17
        or bindings != expected_bindings
        or len({str(row["path"]) for row in bindings}) != 17
    ):
        raise RecoverySealError("recovery input bindings differ")
    required = {
        "closure-inputs/attempt.claim": (CLAIM_SHA256, 55),
        "closure-inputs/exp016-d0r4-target-compile-receipt.json": (
            RECEIPT_SHA256,
            RECEIPT_SIZE,
        ),
        "closure-inputs/exp016-d0r4-target-compile-receipt.sha256": (
            SIDECAR_SHA256,
            106,
        ),
        "closure-inputs/frozen-verifier-replay.exit-status": (
            REPLAY_EXIT_SHA256,
            1,
        ),
        "closure-inputs/frozen-verifier-replay.stderr": (
            REPLAY_STDERR_SHA256,
            REPLAY_STDERR_SIZE,
        ),
        "closure-inputs/frozen-verifier-replay.stdout": (
            REPLAY_STDOUT_SHA256,
            REPLAY_STDOUT_SIZE,
        ),
        "closure-inputs/quarantine-inventory-v1.json": (
            INVENTORY_SHA256,
            INVENTORY_SIZE,
        ),
    }
    by_path = {str(row["path"]): row for row in bindings}
    if any(
        by_path.get(path)
        != {"path": path, "sha256": digest, "size_bytes": size}
        for path, (digest, size) in required.items()
    ):
        raise RecoverySealError("required recovery input binding differs")
    if (
        compact_inputs.get("closure-inputs/attempt.claim")
        != b"waferqeq-exp016-d0r4-target-compile-v2-attempt run-001\n"
        or compact_inputs.get(
            "closure-inputs/exp016-d0r4-target-compile-receipt.sha256"
        )
        != f"{RECEIPT_SHA256}  exp016-d0r4-target-compile-receipt.json\n".encode(
            "ascii"
        )
        or compact_inputs.get("closure-inputs/frozen-verifier-replay.exit-status")
        != REPLAY_EXIT_BYTES
    ):
        raise RecoverySealError("required recovery input bytes differ")

    verifier = _load_verifier()
    offline_raw = compact_inputs.get("closure-inputs/verification-offline.json")
    same_host_raw = compact_inputs.get("closure-inputs/verification-same-host.json")
    custody_raw = compact_inputs.get("closure-inputs/repair-tool-custody.json")
    if offline_raw is None or same_host_raw is None or custody_raw is None:
        raise RecoverySealError("repair verification inputs are absent")
    offline = verifier._strict_json(offline_raw, context="sealed offline verification")
    same_host = verifier._strict_json(
        same_host_raw, context="sealed same-host verification"
    )
    verifier.validate_verification_result(offline, same_host=False)
    verifier.validate_verification_result(same_host, same_host=True)
    if (
        offline_raw != verifier.canonical_json_bytes(offline) + b"\n"
        or same_host_raw != verifier.canonical_json_bytes(same_host) + b"\n"
        or offline["repair_tool_custody"]["controls"]
        != same_host["repair_tool_custody"]["controls"]
        or custody_raw
        != verifier.canonical_json_bytes(same_host["repair_tool_custody"]) + b"\n"
    ):
        raise RecoverySealError("repair verification cross-binding differs")
    expected_noncampaign_paths = {
        "closure-inputs/attempt.claim",
        "closure-inputs/exp016-d0r4-target-compile-receipt.json",
        "closure-inputs/exp016-d0r4-target-compile-receipt.sha256",
        "closure-inputs/frozen-verifier-replay.exit-status",
        "closure-inputs/frozen-verifier-replay.stderr",
        "closure-inputs/frozen-verifier-replay.stdout",
        "closure-inputs/quarantine-inventory-v1.json",
        "closure-inputs/repair-tool-custody.json",
        "closure-inputs/verification-offline.json",
        "closure-inputs/verification-same-host.json",
        *{
            f"controls/{relative.as_posix()}"
            for relative in verifier.CONTROL_RELATIVE_PATHS
        },
    }
    if set(compact_inputs) != expected_noncampaign_paths:
        raise RecoverySealError("recovery evidence paths differ")
    for control in same_host["repair_tool_custody"]["controls"]:
        archive_path_text = f"controls/{control['path']}"
        payload = compact_inputs.get(archive_path_text)
        if payload is None or _identity(archive_path_text, payload) != {
            "path": archive_path_text,
            "sha256": control["sha256"],
            "size_bytes": control["size_bytes"],
        }:
            raise RecoverySealError("archived repair control differs from custody")

    campaign_capture = manifest.get("campaign_capture")
    if (
        not isinstance(campaign_capture, dict)
        or set(campaign_capture)
        != {
            "host_identity_observations",
            "inventory_sha256",
            "member_count",
            "scan_count",
            "stable_direct_reads",
            "unsafe_member_count",
            "unsafe_member_prefix",
        }
        or campaign_capture.get("inventory_sha256") != INVENTORY_SHA256
        or campaign_capture.get("member_count") != EXPECTED_MEMBER_COUNT
        or campaign_capture.get("scan_count") != 3
        or campaign_capture.get("stable_direct_reads") is not True
        or campaign_capture.get("unsafe_member_count") != EXPECTED_UNSAFE_MEMBER_COUNT
        or campaign_capture.get("unsafe_member_prefix") != UNSAFE_PREFIX
        or not isinstance(campaign_capture.get("host_identity_observations"), list)
        or len(campaign_capture["host_identity_observations"]) != EXPECTED_MEMBER_COUNT
    ):
        raise RecoverySealError("campaign capture manifest differs")
    observations = campaign_capture["host_identity_observations"]
    inventory_by_path = {
        str(row["path"]): row for row in expected_inventory_rows
    }
    observed_paths: list[str] = []
    for row in observations:
        if not isinstance(row, dict) or set(row) != {
            "before_open_after_equal",
            "observations",
            "path",
        }:
            raise RecoverySealError("campaign host observation differs")
        path = row["path"]
        triplet = row["observations"]
        if (
            not isinstance(path, str)
            or path not in inventory_by_path
            or row["before_open_after_equal"] is not True
            or not isinstance(triplet, list)
            or len(triplet) != 3
            or triplet[0] != triplet[1]
            or triplet[1] != triplet[2]
        ):
            raise RecoverySealError("campaign host continuity differs")
        identity = triplet[0]
        if (
            not isinstance(identity, dict)
            or set(identity)
            != {"device", "gid", "inode", "mode_octal", "nlink", "size_bytes", "uid"}
            or type(identity["device"]) is not int
            or identity["device"] < 0
            or type(identity["inode"]) is not int
            or identity["inode"] < 1
            or type(identity["uid"]) is not int
            or identity["uid"] < 0
            or type(identity["gid"]) is not int
            or identity["gid"] < 0
            or type(identity["nlink"]) is not int
            or identity["nlink"] < 1
            or type(identity["size_bytes"]) is not int
            or identity["size_bytes"] < 0
            or identity["mode_octal"] != inventory_by_path[path]["mode_octal"]
            or (
                inventory_by_path[path]["type"] == "file"
                and identity["size_bytes"] != inventory_by_path[path]["size_bytes"]
            )
        ):
            raise RecoverySealError("campaign host identity differs")
        observed_paths.append(path)
    if observed_paths != sorted(inventory_by_path, key=lambda text: text.encode("ascii")):
        raise RecoverySealError("campaign host observation paths differ")
    if current_campaign_root is not None:
        live_rows, live_payloads, live_host = capture_campaign(
            current_campaign_root, expected_inventory_rows
        )
        sealed_campaign = {
            path[len("campaign/") :]: payload
            for path, payload in files.items()
            if path.startswith("campaign/")
        }
        if live_payloads != sealed_campaign or live_rows != expected_inventory_rows:
            raise RecoverySealError("live campaign differs from recovery seal")
        recorded_host = {
            str(row["path"]): row["observations"][0]
            for row in campaign_capture["host_identity_observations"]
        }
        if any(
            row["identity"] != recorded_host.get(str(row["path"]))
            for row in live_host
        ):
            raise RecoverySealError("live campaign host identity changed after seal")
    return manifest, files, {
        "archive": archive_identity,
        "manifest": manifest_identity,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--sidecar", type=Path)
    parser.add_argument("--claim", type=Path)
    parser.add_argument("--verification-offline", type=Path)
    parser.add_argument("--verification-same-host", type=Path)
    parser.add_argument("--frozen-replay-stdout", type=Path)
    parser.add_argument("--frozen-replay-stderr", type=Path)
    parser.add_argument("--frozen-replay-exit-status", type=Path)
    parser.add_argument("--quarantine-inventory", type=Path)
    parser.add_argument("--raw-quarantine-archive", type=Path)
    parser.add_argument("--validate-only", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
            raise RecoverySealError("canonical invocation requires python -I -B")
        if arguments.validate_only:
            manifest, _files, identities = validate_preexisting_seal(
                RECOVERY_SEAL_ROOT,
                current_campaign_root=CAMPAIGN_CONTAINER_ROOT,
            )
            result = {
                "archive": identities["archive"],
                "manifest": identities["manifest"],
                "status": manifest["status"],
                "validated": True,
            }
        else:
            construction_values = (
                arguments.receipt,
                arguments.sidecar,
                arguments.claim,
                arguments.verification_offline,
                arguments.verification_same_host,
                arguments.frozen_replay_stdout,
                arguments.frozen_replay_stderr,
                arguments.frozen_replay_exit_status,
                arguments.quarantine_inventory,
                arguments.raw_quarantine_archive,
            )
            if any(value is None for value in construction_values):
                raise RecoverySealError(
                    "seal construction requires all ten evidence paths"
                )
            result = seal_recovery(
                seal_root=RECOVERY_SEAL_ROOT,
                staging_root=RECOVERY_SEAL_STAGING_ROOT,
                campaign_root=CAMPAIGN_CONTAINER_ROOT,
                receipt_path=arguments.receipt,
                sidecar_path=arguments.sidecar,
                claim_path=arguments.claim,
                offline_verification_path=arguments.verification_offline,
                same_host_verification_path=arguments.verification_same_host,
                replay_stdout_path=arguments.frozen_replay_stdout,
                replay_stderr_path=arguments.frozen_replay_stderr,
                replay_exit_path=arguments.frozen_replay_exit_status,
                inventory_path=arguments.quarantine_inventory,
                raw_archive_path=arguments.raw_quarantine_archive,
            )
        sys.stdout.buffer.write(canonical_json_bytes(result) + b"\n")
    except (OSError, RecoverySealError) as error:
        parser.exit(1, f"failure recovery seal rejected: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
