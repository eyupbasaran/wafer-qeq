"""Build the outcome-sensitive D0R4 v2 target-compile closure record.

The builder consumes a retained one-shot claim, receipt and sidecar plus
independently retained offline and same-host verification records.  Production
use is restricted to the co-resident repository.  The exact verifier bytes
are authenticated before they are compiled and executed, then both modes are
replayed and required to reproduce the retained bytes exactly.

Only a positively verified exact target compile advances to F0.  Compiler
rejection and infrastructure failure remain retained, nonadvancing outcomes.
Every outcome leaves compiler output quarantined and runtime-ineligible.  This
module never launches the compiler, simulator, runtime, or a WSE workload.
"""

from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Final, NamedTuple

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
BUILDER_RELATIVE_PATH: Final = Path(
    "tools/build_exp016_d0r4_target_compile_closure_record_v2.py"
)
VERIFIER_RELATIVE_PATH: Final = Path(
    "tools/verify_exp016_d0r4_target_compile_receipt_v2.py"
)
# The focused pin test makes any later verifier edit fail closed until this
# value is deliberately updated after the verifier is requalified.
VERIFIER_SHA256: Final = (
    "34abcdb535e74f2bebafe08d164197c61f7f1aed67e8f03022f7b8c7242e6924"
)
CLOSURE_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/exp016-d0r4-target-compile-v2-run-001-record-v2.json"
)
SCHEMA_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/exp016-d0r4-target-compile-closure-schema-v2.json"
)
SEAL_MANIFEST_SCHEMA_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/exp016-d0r4-core-evidence-seal-manifest-schema-v2.json"
)

SCHEMA: Final = "waferqeq.experiment016.d0r4-target-compile-closure.v2"
VERSION: Final = 2
RECEIPT_SCHEMA: Final = "waferqeq.exp016.d0r4-target-compile-receipt.v2"
RECEIPT_VERSION: Final = 2
VERIFICATION_SCHEMA: Final = "waferqeq.exp016.d0r4-target-compile-verification.v2"
VERIFICATION_VERSION: Final = 2
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
CAMPAIGN_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001"
)
RECEIPT_NAME: Final = "exp016-d0r4-target-compile-receipt.json"
SIDECAR_NAME: Final = "exp016-d0r4-target-compile-receipt.sha256"
OFFLINE_VERIFICATION_NAME: Final = (
    "exp016-d0r4-target-compile-verification-offline.json"
)
SAME_HOST_VERIFICATION_NAME: Final = (
    "exp016-d0r4-target-compile-verification-same-host.json"
)
CLAIM_NAME: Final = "attempt.claim"
CLAIM_BYTES: Final = b"waferqeq-exp016-d0r4-target-compile-v2-attempt run-001\n"
TARGET_SOURCE_TAG: Final = "private-d0r4-exp016-target-source-v2"
CORE_SEAL_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence-archives/"
    "exp016-d0r4-target-compile-v2-run-001-core-seal-v1"
)
CORE_SEAL_STAGING_ROOT: Final = CORE_SEAL_ROOT.with_name(
    f"{CORE_SEAL_ROOT.name}.staging"
)
CORE_SEAL_ARCHIVE_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-core-evidence-seal-v1.tar"
)
CORE_SEAL_MANIFEST_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-core-evidence-seal-v1.manifest.json"
)
CORE_SEAL_ARCHIVE_PATH: Final = CORE_SEAL_ROOT / CORE_SEAL_ARCHIVE_NAME
CORE_SEAL_MANIFEST_PATH: Final = CORE_SEAL_ROOT / CORE_SEAL_MANIFEST_NAME
CORE_SEAL_MANIFEST_SCHEMA: Final = (
    "waferqeq.experiment016.d0r4-core-evidence-seal-manifest.v2"
)
CORE_SEAL_MANIFEST_VERSION: Final = 2
CORE_SEAL_PROFILE: Final = "waferqeq.canonical-ustar.v1"

MAX_RECEIPT_BYTES: Final = 64 * 1024 * 1024
MAX_VERIFICATION_BYTES: Final = 1024 * 1024
MAX_SIDECAR_BYTES: Final = 4096
MAX_CLAIM_BYTES: Final = 4096
MAX_VERIFIER_BYTES: Final = 4 * 1024 * 1024
RUNNER_MAX_OUTPUT_BYTES: Final = 2 * 1024 * 1024 * 1024
RUNNER_MAX_OUTPUT_ENTRIES: Final = 100_000
# The compiler-created cache/tmp/home residue is not byte-bounded by the raw
# receipt.  The closure therefore gives abnormal residue an explicit 2 GiB
# fail-closed allowance; exceeding it preserves the raw terminal evidence but
# cannot create a closure under this versioned policy.
MAX_AUXILIARY_CAMPAIGN_BYTES: Final = 2 * 1024 * 1024 * 1024
MAX_SEAL_MEMBERS: Final = 500_000
MAX_SEAL_REGULAR_BYTES: Final = (
    RUNNER_MAX_OUTPUT_BYTES
    + MAX_AUXILIARY_CAMPAIGN_BYTES
    + 2 * MAX_RECEIPT_BYTES
    + 4 * MAX_VERIFICATION_BYTES
    + 2 * MAX_SIDECAR_BYTES
    + 2 * MAX_CLAIM_BYTES
)
USTAR_BLOCK_BYTES: Final = 512
# Every member has one header and every regular file can require at most 511
# padding bytes.  Directories need no data block, so 1023 bytes/member is a
# conservative exact upper bound, followed by the two mandated end blocks.
MAX_SEAL_ARCHIVE_BYTES: Final = (
    MAX_SEAL_REGULAR_BYTES
    + MAX_SEAL_MEMBERS * (2 * USTAR_BLOCK_BYTES - 1)
    + 2 * USTAR_BLOCK_BYTES
)
MAX_SEAL_MANIFEST_BYTES_PER_MEMBER: Final = 512
MAX_SEAL_MANIFEST_FIXED_BYTES: Final = 1024 * 1024
MAX_SEAL_MANIFEST_BYTES: Final = (
    MAX_SEAL_MEMBERS * MAX_SEAL_MANIFEST_BYTES_PER_MEMBER
    + MAX_SEAL_MANIFEST_FIXED_BYTES
)
CORE_SEAL_POLICY: Final = {
    "authenticated_input_cross_binding_required": True,
    "archive_format": "ustar",
    "archive_name": CORE_SEAL_ARCHIVE_NAME,
    "archive_path": CORE_SEAL_ARCHIVE_PATH.as_posix(),
    "automatic_retry_permitted": False,
    "canonical_profile": CORE_SEAL_PROFILE,
    "campaign_resident_input_roles": [
        "attempt_claim",
        "receipt",
        "receipt_sidecar",
    ],
    "close_mutates_campaign_or_seal": False,
    "closure_mode": "close",
    "closure_record_in_core_seal": False,
    "closure_input_members": [
        "closure-inputs/attempt.claim",
        "closure-inputs/exp016-d0r4-target-compile-receipt.json",
        "closure-inputs/exp016-d0r4-target-compile-receipt.sha256",
        "closure-inputs/exp016-d0r4-target-compile-verification-offline.json",
        "closure-inputs/exp016-d0r4-target-compile-verification-same-host.json",
    ],
    "complete_pre_post_inventory_required": True,
    "complete_campaign_prefix": "campaign/",
    "directory_fingerprint_continuity_required": True,
    "failed_staging_retained": True,
    "final_root_collision_fails_closed": True,
    "manifest_name": CORE_SEAL_MANIFEST_NAME,
    "manifest_path": CORE_SEAL_MANIFEST_PATH.as_posix(),
    "manifest_schema": CORE_SEAL_MANIFEST_SCHEMA,
    "manifest_schema_path": SEAL_MANIFEST_SCHEMA_RELATIVE_PATH.as_posix(),
    "manifest_version": CORE_SEAL_MANIFEST_VERSION,
    "max_archive_bytes": MAX_SEAL_ARCHIVE_BYTES,
    "max_manifest_bytes": MAX_SEAL_MANIFEST_BYTES,
    "max_members": MAX_SEAL_MEMBERS,
    "max_total_regular_bytes": MAX_SEAL_REGULAR_BYTES,
    "member_order": "ascii-bytewise-posix-path",
    "publication_mode": "sibling-staging-directory-atomic-rename-no-replace",
    "required_closure_inputs_digest": "canonical-json-sha256",
    "required_for_all_terminal_closures": True,
    "seal_mode": "seal-core",
    "seal_root": CORE_SEAL_ROOT.as_posix(),
    "seal_root_initially_absent": True,
    "staging_root": CORE_SEAL_STAGING_ROOT.as_posix(),
    "staging_root_initially_absent": True,
    "tar_directory_suffix_required": True,
    "tar_end_zero_blocks": 2,
    "tar_extensions_forbidden": ["gnu", "pax"],
    "tar_gid": 0,
    "tar_gname": "",
    "tar_mode_policy": "live-permission-bits",
    "tar_mtime": 0,
    "tar_record_padding_bytes": 0,
    "tar_types": ["directory", "file"],
    "tar_types_forbidden": [
        "block-device",
        "character-device",
        "fifo",
        "hardlink",
        "sparse",
        "symlink",
    ],
    "tar_uid": 0,
    "tar_uname": "",
    "verification_input_residency": "campaign-or-external-direct-regular",
}

SUCCESS_CLASS: Final = "success"
COMPILER_REJECTION_CLASS: Final = "compiler-rejection"
INFRASTRUCTURE_FAILURE_CLASS: Final = "infrastructure-failure"
OUTCOME_CLASSES: Final = frozenset(
    {SUCCESS_CLASS, COMPILER_REJECTION_CLASS, INFRASTRUCTURE_FAILURE_CLASS}
)
SUCCESS_STATUS: Final = "exact-waferqeq-target-compile-recorded"
COMPILER_REJECTION_STATUS: Final = "verified-retained-target-compile-failure"
INFRASTRUCTURE_FAILURE_STATUS: Final = "invocation-failed-retained"
SUCCESS_VERIFICATION_STATUS: Final = (
    "verified-exact-waferqeq-target-compile-recorded"
)
COMPILER_REJECTION_VERIFICATION_STATUS: Final = (
    "verified-retained-target-compile-failure"
)
INFRASTRUCTURE_FAILURE_VERIFICATION_STATUS: Final = (
    "verified-invocation-failed-retained"
)

EMPTY_SHA256: Final = hashlib.sha256(b"").hexdigest()
HEX40: Final = re.compile(r"[0-9a-f]{40}")
TAG_NAME: Final = re.compile(
    r"private-d0r4-exp016-target-source-v[1-9][0-9]*(?:-[a-z0-9][a-z0-9-]*)?"
)

# This is the maximum claim authority represented by the D0R4 closure.  The
# compile observation bit does not authorize execution of compiled output.
AUTHORITY: Final = {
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

OUTCOME_STATUS: Final = {
    SUCCESS_CLASS: SUCCESS_STATUS,
    COMPILER_REJECTION_CLASS: COMPILER_REJECTION_STATUS,
    INFRASTRUCTURE_FAILURE_CLASS: INFRASTRUCTURE_FAILURE_STATUS,
}
VERIFICATION_STATUS: Final = {
    SUCCESS_CLASS: SUCCESS_VERIFICATION_STATUS,
    COMPILER_REJECTION_CLASS: COMPILER_REJECTION_VERIFICATION_STATUS,
    INFRASTRUCTURE_FAILURE_CLASS: INFRASTRUCTURE_FAILURE_VERIFICATION_STATUS,
}


class ClosureBuildError(ValueError):
    """The retained D0R4 evidence cannot produce a closure record."""


class SourcePolicy(NamedTuple):
    """Source identity constants supplied by the exact frozen verifier."""

    target_source_tag: str
    expected_origin: str = EXPECTED_ORIGIN


class OutcomeProjection(NamedTuple):
    """The narrow receipt outcome retained in the closure."""

    outcome_class: str
    reason_codes: list[str]
    source_custody: dict[str, str] | None


class SealMember(NamedTuple):
    """One canonical USTAR member and its live source, if regular."""

    path: str
    kind: str
    mode_octal: str
    sha256: str
    size_bytes: int
    source_path: Path | None


class CoreSealBinding(NamedTuple):
    """Authenticated identities retained in the final closure."""

    archive_sha256: str
    archive_size_bytes: int
    manifest_sha256: str
    manifest_size_bytes: int
    member_count: int
    regular_file_count: int
    required_closure_inputs: dict[str, dict[str, object]]
    total_regular_bytes: int


class CoreSealValidation(NamedTuple):
    """A seal binding plus exact path fingerprints from its byte validation."""

    binding: CoreSealBinding
    archive_fingerprint: FileFingerprint
    manifest_fingerprint: FileFingerprint


class SealInventory(NamedTuple):
    """One complete inventory plus private continuity fingerprints."""

    members: list[SealMember]
    directory_fingerprints: tuple[tuple[str, FileFingerprint], ...]
    file_fingerprints: tuple[tuple[str, FileFingerprint], ...]


def canonical_json_bytes(value: object) -> bytes:
    """Return deterministic strict-ASCII JSON without a trailing newline."""

    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ClosureBuildError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_constant(_value: str) -> None:
    raise ClosureBuildError("non-finite JSON number")


def _reject_float(_value: str) -> None:
    raise ClosureBuildError("floating-point JSON is forbidden")


def parse_canonical_json(payload: bytes, *, context: str) -> dict[str, object]:
    """Load one canonical ASCII JSON object terminated by exactly one LF."""

    if not payload:
        raise ClosureBuildError(f"{context} is empty")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise ClosureBuildError(f"{context} is not ASCII") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except (json.JSONDecodeError, RecursionError) as error:
        raise ClosureBuildError(f"{context} is not strict JSON") from error
    if type(value) is not dict:
        raise ClosureBuildError(f"{context} root is not an object")
    if payload != canonical_json_bytes(value) + b"\n":
        raise ClosureBuildError(f"{context} is not canonical ASCII JSON plus one LF")
    return value


FileFingerprint = tuple[int, int, int, int, int, int, int, int, int, int]


class StagedPublication(NamedTuple):
    """A fully fsynced, read-back temporary file awaiting final rename."""

    path: Path
    fingerprint: FileFingerprint


def _snapshot(info: os.stat_result) -> FileFingerprint:
    return (
        info.st_dev,
        info.st_ino,
        stat.S_IFMT(info.st_mode),
        stat.S_IMODE(info.st_mode),
        int(getattr(info, "st_uid", 0)),
        int(getattr(info, "st_gid", 0)),
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _read_stable_regular(
    path: Path,
    *,
    maximum: int,
    context: str,
    expected_mode: str | None = None,
) -> tuple[bytes, dict[str, object], FileFingerprint]:
    """Boundedly read one non-linked regular file with stable identity."""

    try:
        before = path.lstat()
    except OSError as error:
        raise ClosureBuildError(f"{context} is unavailable") from error
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        raise ClosureBuildError(f"{context} is not a direct regular file")
    if before.st_nlink != 1:
        raise ClosureBuildError(f"{context} is hard-linked")
    if before.st_size < 0 or before.st_size > maximum:
        raise ClosureBuildError(f"{context} exceeds its byte bound")
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if os.name == "posix" and expected_mode is not None and mode != expected_mode:
        raise ClosureBuildError(f"{context} mode differs")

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
        if (
            _snapshot(opened) != _snapshot(before)
            or not stat.S_ISREG(opened.st_mode)
            or opened.st_nlink != 1
        ):
            raise ClosureBuildError(f"{context} identity changed before open")
        chunks: list[bytes] = []
        remaining = before.st_size
        while remaining:
            chunk = os.read(descriptor, min(1024 * 1024, remaining))
            if not chunk:
                raise ClosureBuildError(f"{context} was truncated while read")
            chunks.append(chunk)
            remaining -= len(chunk)
        if os.read(descriptor, 1):
            raise ClosureBuildError(f"{context} grew while read")
        after_open = os.fstat(descriptor)
    except ClosureBuildError:
        raise
    except OSError as error:
        raise ClosureBuildError(f"{context} cannot be read") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
    try:
        after_path = path.lstat()
    except OSError as error:
        raise ClosureBuildError(f"{context} disappeared") from error
    fingerprint = _snapshot(before)
    if _snapshot(after_open) != fingerprint or _snapshot(after_path) != fingerprint:
        raise ClosureBuildError(f"{context} changed while read")
    payload = b"".join(chunks)
    if len(payload) != before.st_size:
        raise ClosureBuildError(f"{context} size changed while read")
    identity = {
        "mode_octal": mode,
        "path": str(path),
        "resolved_path": str(path.resolve(strict=True)),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }
    return payload, identity, fingerprint


def _reread_unchanged(
    path: Path,
    *,
    maximum: int,
    context: str,
    expected_payload: bytes,
    expected_fingerprint: FileFingerprint,
    expected_mode: str | None = None,
) -> None:
    payload, _identity, fingerprint = _read_stable_regular(
        path,
        maximum=maximum,
        context=context,
        expected_mode=expected_mode,
    )
    if payload != expected_payload or fingerprint != expected_fingerprint:
        raise ClosureBuildError(f"{context} changed during verifier replay")


def _hash_stable_regular(
    path: Path,
    *,
    maximum: int,
    context: str,
    expected_mode: str | None = None,
) -> tuple[dict[str, object], FileFingerprint]:
    """Stream-hash one stable direct regular file without retaining its bytes."""

    try:
        before = path.lstat()
    except OSError as error:
        raise ClosureBuildError(f"{context} is unavailable") from error
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        raise ClosureBuildError(f"{context} is not a direct regular file")
    if before.st_nlink != 1:
        raise ClosureBuildError(f"{context} is hard-linked")
    if before.st_size < 0 or before.st_size > maximum:
        raise ClosureBuildError(f"{context} exceeds its byte bound")
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if os.name == "posix":
        if expected_mode is not None and mode != expected_mode:
            raise ClosureBuildError(f"{context} mode differs")
        if before.st_uid != os.getuid():
            raise ClosureBuildError(f"{context} owner differs")
        if stat.S_IMODE(before.st_mode) & 0o022:
            raise ClosureBuildError(f"{context} is writable by group or other")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptor: int | None = None
    digest = hashlib.sha256()
    try:
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        if _snapshot(opened) != _snapshot(before):
            raise ClosureBuildError(f"{context} identity changed before open")
        remaining = before.st_size
        while remaining:
            chunk = os.read(descriptor, min(1024 * 1024, remaining))
            if not chunk:
                raise ClosureBuildError(f"{context} was truncated while hashed")
            digest.update(chunk)
            remaining -= len(chunk)
        if os.read(descriptor, 1):
            raise ClosureBuildError(f"{context} grew while hashed")
        after_open = os.fstat(descriptor)
    except ClosureBuildError:
        raise
    except OSError as error:
        raise ClosureBuildError(f"{context} cannot be hashed") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
    try:
        after_path = path.lstat()
    except OSError as error:
        raise ClosureBuildError(f"{context} disappeared") from error
    fingerprint = _snapshot(before)
    if _snapshot(after_open) != fingerprint or _snapshot(after_path) != fingerprint:
        raise ClosureBuildError(f"{context} changed while hashed")
    return (
        {
            "mode_octal": mode,
            "path": str(path),
            "resolved_path": str(path.resolve(strict=True)),
            "sha256": digest.hexdigest(),
            "size_bytes": before.st_size,
        },
        fingerprint,
    )


def _directory_mode(path: Path, *, context: str) -> tuple[str, FileFingerprint]:
    try:
        info = path.lstat()
    except OSError as error:
        raise ClosureBuildError(f"{context} is unavailable") from error
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ClosureBuildError(f"{context} is not a direct directory")
    if os.name == "posix":
        if info.st_uid != os.getuid():
            raise ClosureBuildError(f"{context} owner differs")
        if stat.S_IMODE(info.st_mode) & 0o022:
            raise ClosureBuildError(f"{context} is writable by group or other")
    return f"{stat.S_IMODE(info.st_mode):04o}", _snapshot(info)


def _archive_path(path: str, *, directory: bool) -> str:
    if not path or path.startswith("/") or chr(92) in path:
        raise ClosureBuildError("core-seal member path is unsafe")
    if any(part in {"", ".", ".."} for part in path.rstrip("/").split("/")):
        raise ClosureBuildError("core-seal member path is unsafe")
    normalized = path.rstrip("/") + ("/" if directory else "")
    try:
        encoded = normalized.encode("ascii")
    except UnicodeEncodeError as error:
        raise ClosureBuildError("core-seal member path is not ASCII") from error
    if any(byte < 0x20 or byte > 0x7E for byte in encoded):
        raise ClosureBuildError("core-seal member path is not printable ASCII")
    if len(encoded) > 255:
        raise ClosureBuildError("core-seal member path exceeds USTAR bound")
    return normalized


def _inventory_campaign(root: Path) -> SealInventory:
    """Return a complete stable campaign inventory under campaign/."""

    root_mode, root_fingerprint = _directory_mode(root, context="campaign root")
    members: list[SealMember] = [
        SealMember("campaign/", "directory", root_mode, EMPTY_SHA256, 0, None)
    ]
    directory_fingerprints: dict[str, FileFingerprint] = {
        "campaign/": root_fingerprint
    }
    file_fingerprints: dict[str, FileFingerprint] = {}
    regular_bytes = 0
    pending_entry_count = 0

    def visit(directory: Path, relative: str) -> None:
        nonlocal pending_entry_count, regular_bytes
        try:
            before = directory.lstat()
            with os.scandir(directory) as iterator:
                entries = []
                for entry in iterator:
                    if len(members) + pending_entry_count >= MAX_SEAL_MEMBERS:
                        raise ClosureBuildError(
                            "core-seal member bound exceeded"
                        )
                    entries.append(entry)
                    pending_entry_count += 1
                entries.sort(key=lambda item: item.name.encode("utf-8"))
            after = directory.lstat()
        except OSError as error:
            raise ClosureBuildError("campaign directory traversal failed") from error
        if _snapshot(before) != _snapshot(after):
            raise ClosureBuildError("campaign directory changed while traversed")
        for entry in entries:
            pending_entry_count -= 1
            try:
                entry.name.encode("ascii")
            except UnicodeEncodeError as error:
                raise ClosureBuildError("campaign entry name is not ASCII") from error
            child = directory / entry.name
            child_relative = f"{relative}/{entry.name}" if relative else entry.name
            try:
                info = child.lstat()
            except OSError as error:
                raise ClosureBuildError("campaign entry became unavailable") from error
            if stat.S_ISLNK(info.st_mode):
                raise ClosureBuildError("campaign tree contains a symbolic link")
            if len(members) >= MAX_SEAL_MEMBERS:
                raise ClosureBuildError("core-seal member bound exceeded")
            if stat.S_ISDIR(info.st_mode):
                mode, fingerprint = _directory_mode(
                    child,
                    context=f"campaign directory {child_relative}",
                )
                archive_member_path = _archive_path(
                    f"campaign/{child_relative}", directory=True
                )
                directory_fingerprints[archive_member_path] = fingerprint
                members.append(
                    SealMember(
                        archive_member_path,
                        "directory",
                        mode,
                        EMPTY_SHA256,
                        0,
                        None,
                    )
                )
                visit(child, child_relative)
            elif stat.S_ISREG(info.st_mode):
                if info.st_size > MAX_SEAL_REGULAR_BYTES - regular_bytes:
                    raise ClosureBuildError(
                        "core-seal regular-byte budget would be exceeded"
                    )
                identity, fingerprint = _hash_stable_regular(
                    child,
                    maximum=MAX_SEAL_REGULAR_BYTES - regular_bytes,
                    context=f"campaign file {child_relative}",
                )
                archive_member_path = _archive_path(
                    f"campaign/{child_relative}", directory=False
                )
                file_fingerprints[archive_member_path] = fingerprint
                regular_bytes += int(identity["size_bytes"])
                members.append(
                    SealMember(
                        archive_member_path,
                        "file",
                        str(identity["mode_octal"]),
                        str(identity["sha256"]),
                        int(identity["size_bytes"]),
                        child,
                    )
                )
            else:
                raise ClosureBuildError("campaign tree contains a special file")
        current = directory.lstat()
        directory_member_path = _archive_path(
            f"campaign/{relative}" if relative else "campaign",
            directory=True,
        )
        if _snapshot(current) != directory_fingerprints[directory_member_path]:
            raise ClosureBuildError("campaign directory identity changed")

    visit(root, "")
    return SealInventory(
        members,
        tuple(sorted(directory_fingerprints.items())),
        tuple(sorted(file_fingerprints.items())),
    )


def _closure_input_sources(
    *,
    receipt_path: Path,
    sidecar_path: Path,
    offline_verification_path: Path,
    same_host_verification_path: Path,
) -> dict[str, Path]:
    return {
        "attempt_claim": receipt_path.with_name(CLAIM_NAME),
        "offline_verification": offline_verification_path,
        "receipt": receipt_path,
        "receipt_sidecar": sidecar_path,
        "same_host_verification": same_host_verification_path,
    }


def _core_seal_inventory(
    campaign_root: Path,
    input_sources: dict[str, Path],
) -> SealInventory:
    names = {
        "attempt_claim": CLAIM_NAME,
        "offline_verification": OFFLINE_VERIFICATION_NAME,
        "receipt": RECEIPT_NAME,
        "receipt_sidecar": SIDECAR_NAME,
        "same_host_verification": SAME_HOST_VERIFICATION_NAME,
    }
    campaign_inventory = _inventory_campaign(campaign_root)
    members = list(campaign_inventory.members)
    file_fingerprints = dict(campaign_inventory.file_fingerprints)
    members.append(
        SealMember(
            "closure-inputs/",
            "directory",
            "0700",
            EMPTY_SHA256,
            0,
            None,
        )
    )
    if len(members) > MAX_SEAL_MEMBERS:
        raise ClosureBuildError("core-seal member bound exceeded")
    regular_bytes = sum(
        member.size_bytes for member in members if member.kind == "file"
    )
    for role, name in names.items():
        source = input_sources[role]
        if source.name != name:
            raise ClosureBuildError(f"core-seal input filename differs: {role}")
        if len(members) >= MAX_SEAL_MEMBERS:
            raise ClosureBuildError("core-seal member bound exceeded")
        try:
            source_size = source.lstat().st_size
        except OSError as error:
            raise ClosureBuildError(
                f"core-seal input {role} is unavailable"
            ) from error
        if source_size > MAX_SEAL_REGULAR_BYTES - regular_bytes:
            raise ClosureBuildError(
                "core-seal regular-byte budget would be exceeded"
            )
        role_maximum = (
            MAX_RECEIPT_BYTES
            if role == "receipt"
            else MAX_VERIFICATION_BYTES
            if role in {"offline_verification", "same_host_verification"}
            else MAX_SIDECAR_BYTES
            if role == "receipt_sidecar"
            else MAX_CLAIM_BYTES
        )
        identity, fingerprint = _hash_stable_regular(
            source,
            maximum=min(
                role_maximum,
                MAX_SEAL_REGULAR_BYTES - regular_bytes,
            ),
            context=f"core-seal input {role}",
            expected_mode="0600",
        )
        archive_member_path = f"closure-inputs/{name}"
        file_fingerprints[archive_member_path] = fingerprint
        regular_bytes += int(identity["size_bytes"])
        members.append(
            SealMember(
                archive_member_path,
                "file",
                str(identity["mode_octal"]),
                str(identity["sha256"]),
                int(identity["size_bytes"]),
                source,
            )
        )
    members.sort(key=lambda member: member.path.encode("ascii"))
    paths = [member.path for member in members]
    if len(paths) != len(set(paths)):
        raise ClosureBuildError("core-seal member paths collide")
    if len(members) > MAX_SEAL_MEMBERS or regular_bytes > MAX_SEAL_REGULAR_BYTES:
        raise ClosureBuildError("core-seal inventory bound exceeded")
    return SealInventory(
        members,
        campaign_inventory.directory_fingerprints,
        tuple(sorted(file_fingerprints.items())),
    )


def _require_inventory_continuity(
    expected: SealInventory,
    actual: SealInventory,
    *,
    context: str,
) -> None:
    if _member_rows(expected.members) != _member_rows(actual.members):
        raise ClosureBuildError(f"{context} member inventory changed")
    if expected.directory_fingerprints != actual.directory_fingerprints:
        raise ClosureBuildError(f"{context} directory identity changed")
    if expected.file_fingerprints != actual.file_fingerprints:
        raise ClosureBuildError(f"{context} file identity changed")


def _require_cheap_inventory_continuity(
    expected: SealInventory,
    *,
    campaign_root: Path,
    input_sources: dict[str, Path],
    context: str,
) -> None:
    """Re-census every path and metadata fingerprint without rehashing bytes."""

    root_mode, root_fingerprint = _directory_mode(
        campaign_root,
        context=f"{context} campaign root",
    )
    directories: dict[str, FileFingerprint] = {"campaign/": root_fingerprint}
    files: dict[str, FileFingerprint] = {}
    entry_count = 1
    pending_entry_count = 0

    def visit(directory: Path, relative: str) -> None:
        nonlocal entry_count, pending_entry_count
        before = directory.lstat()
        try:
            with os.scandir(directory) as iterator:
                entries = []
                for entry in iterator:
                    if entry_count + pending_entry_count >= MAX_SEAL_MEMBERS:
                        raise ClosureBuildError(
                            f"{context} campaign member bound exceeded"
                        )
                    entries.append(entry)
                    pending_entry_count += 1
                entries.sort(key=lambda item: item.name.encode("utf-8"))
        except OSError as error:
            raise ClosureBuildError(f"{context} campaign census failed") from error
        if _snapshot(directory.lstat()) != _snapshot(before):
            raise ClosureBuildError(f"{context} campaign directory changed")
        for entry in entries:
            pending_entry_count -= 1
            try:
                entry.name.encode("ascii")
            except UnicodeEncodeError as error:
                raise ClosureBuildError(
                    f"{context} campaign path is not ASCII"
                ) from error
            child = directory / entry.name
            child_relative = f"{relative}/{entry.name}" if relative else entry.name
            info = child.lstat()
            if stat.S_ISLNK(info.st_mode):
                raise ClosureBuildError(f"{context} campaign link appeared")
            if stat.S_ISDIR(info.st_mode):
                archive_member_path = _archive_path(
                    f"campaign/{child_relative}",
                    directory=True,
                )
                directories[archive_member_path] = _snapshot(info)
                visit(child, child_relative)
            elif stat.S_ISREG(info.st_mode):
                if info.st_nlink != 1:
                    raise ClosureBuildError(f"{context} campaign hardlink appeared")
                archive_member_path = _archive_path(
                    f"campaign/{child_relative}",
                    directory=False,
                )
                files[archive_member_path] = _snapshot(info)
            else:
                raise ClosureBuildError(f"{context} campaign special file appeared")
            entry_count += 1
            if entry_count > MAX_SEAL_MEMBERS:
                raise ClosureBuildError(f"{context} campaign member bound exceeded")
        if _snapshot(directory.lstat()) != _snapshot(before):
            raise ClosureBuildError(f"{context} campaign directory changed")

    if os.name == "posix" and root_mode != "0700":
        raise ClosureBuildError(f"{context} campaign root mode differs")
    visit(campaign_root, "")
    names = {
        "attempt_claim": CLAIM_NAME,
        "offline_verification": OFFLINE_VERIFICATION_NAME,
        "receipt": RECEIPT_NAME,
        "receipt_sidecar": SIDECAR_NAME,
        "same_host_verification": SAME_HOST_VERIFICATION_NAME,
    }
    for role, name in names.items():
        source = input_sources[role]
        info = source.lstat()
        if (
            stat.S_ISLNK(info.st_mode)
            or not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
        ):
            raise ClosureBuildError(f"{context} closure input identity changed")
        files[f"closure-inputs/{name}"] = _snapshot(info)
    if tuple(sorted(directories.items())) != expected.directory_fingerprints:
        raise ClosureBuildError(f"{context} directory census changed")
    if tuple(sorted(files.items())) != expected.file_fingerprints:
        raise ClosureBuildError(f"{context} file census changed")


def _member_rows(members: list[SealMember]) -> list[dict[str, object]]:
    return [
        {
            "kind": member.kind,
            "mode_octal": member.mode_octal,
            "path": member.path,
            "sha256": member.sha256,
            "size_bytes": member.size_bytes,
        }
        for member in members
    ]


def _required_input_rows(members: list[SealMember]) -> dict[str, dict[str, object]]:
    by_path = {member.path: member for member in members}
    roles = {
        "attempt_claim": "closure-inputs/attempt.claim",
        "offline_verification": (
            "closure-inputs/exp016-d0r4-target-compile-verification-offline.json"
        ),
        "receipt": "closure-inputs/exp016-d0r4-target-compile-receipt.json",
        "receipt_sidecar": (
            "closure-inputs/exp016-d0r4-target-compile-receipt.sha256"
        ),
        "same_host_verification": (
            "closure-inputs/exp016-d0r4-target-compile-verification-same-host.json"
        ),
    }
    return {
        role: {
            "archive_path": path,
            "sha256": by_path[path].sha256,
            "size_bytes": by_path[path].size_bytes,
        }
        for role, path in roles.items()
    }


def _payload_input_rows(
    receipt_payload: bytes,
    sidecar_payload: bytes,
    claim_payload: bytes,
    offline_verification_payload: bytes,
    same_host_verification_payload: bytes,
) -> dict[str, dict[str, object]]:
    values = {
        "attempt_claim": (
            "closure-inputs/attempt.claim",
            claim_payload,
        ),
        "offline_verification": (
            "closure-inputs/exp016-d0r4-target-compile-verification-offline.json",
            offline_verification_payload,
        ),
        "receipt": (
            "closure-inputs/exp016-d0r4-target-compile-receipt.json",
            receipt_payload,
        ),
        "receipt_sidecar": (
            "closure-inputs/exp016-d0r4-target-compile-receipt.sha256",
            sidecar_payload,
        ),
        "same_host_verification": (
            "closure-inputs/exp016-d0r4-target-compile-verification-same-host.json",
            same_host_verification_payload,
        ),
    }
    return {
        role: {
            "archive_path": archive_path,
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size_bytes": len(payload),
        }
        for role, (archive_path, payload) in values.items()
    }


def _require_authenticated_inventory_binding(
    authenticated: AuthenticatedEvidence,
    inventory: SealInventory,
    *,
    context: str,
) -> None:
    expected = _payload_input_rows(
        authenticated.receipt_payload,
        authenticated.sidecar_payload,
        authenticated.claim_payload,
        authenticated.offline_verification_payload,
        authenticated.same_host_verification_payload,
    )
    if _required_input_rows(inventory.members) != expected:
        raise ClosureBuildError(f"{context} closure-input binding differs")
    inventory_fingerprints = dict(inventory.file_fingerprints)
    for role, row in expected.items():
        archive_path = str(row["archive_path"])
        if (
            inventory_fingerprints.get(archive_path)
            != authenticated.input_fingerprints[role]
        ):
            raise ClosureBuildError(
                f"{context} closure-input path identity differs"
            )


def _octal_field(value: int, width: int, *, context: str) -> bytes:
    if value < 0:
        raise ClosureBuildError(f"{context} is negative")
    encoded = f"{value:0{width - 1}o}".encode("ascii")
    if len(encoded) != width - 1:
        raise ClosureBuildError(f"{context} exceeds USTAR field")
    return encoded + b"\0"


def _ustar_name(path: str) -> tuple[bytes, bytes]:
    encoded = path.encode("ascii")
    if len(encoded) <= 100:
        return encoded, b""
    for index in range(len(encoded) - 1, -1, -1):
        if encoded[index : index + 1] != b"/":
            continue
        prefix = encoded[:index]
        name = encoded[index + 1 :]
        if prefix and name and len(prefix) <= 155 and len(name) <= 100:
            return name, prefix
    raise ClosureBuildError("core-seal member path cannot be represented in USTAR")


def _ustar_header(member: SealMember) -> bytes:
    name, prefix = _ustar_name(member.path)
    header = bytearray(USTAR_BLOCK_BYTES)
    header[0 : len(name)] = name
    header[100:108] = _octal_field(int(member.mode_octal, 8), 8, context="mode")
    header[108:116] = _octal_field(0, 8, context="uid")
    header[116:124] = _octal_field(0, 8, context="gid")
    header[124:136] = _octal_field(member.size_bytes, 12, context="size")
    header[136:148] = _octal_field(0, 12, context="mtime")
    header[148:156] = b"        "
    header[156:157] = b"5" if member.kind == "directory" else b"0"
    header[257:263] = b"ustar\0"
    header[263:265] = b"00"
    header[329:337] = _octal_field(0, 8, context="device major")
    header[337:345] = _octal_field(0, 8, context="device minor")
    header[345 : 345 + len(prefix)] = prefix
    checksum = sum(header)
    checksum_text = f"{checksum:06o}".encode("ascii")
    if len(checksum_text) != 6:
        raise ClosureBuildError("USTAR checksum exceeds field")
    header[148:156] = checksum_text + b"\0 "
    return bytes(header)


def _stream_member(member: SealMember, write: Callable[[bytes], None]) -> None:
    if member.kind != "file" or member.source_path is None:
        return
    path = member.source_path
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        raise ClosureBuildError("core-seal source is no longer a direct file")
    if before.st_nlink != 1 or before.st_size != member.size_bytes:
        raise ClosureBuildError("core-seal source identity differs")
    if f"{stat.S_IMODE(before.st_mode):04o}" != member.mode_octal:
        raise ClosureBuildError("core-seal source mode differs")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptor = os.open(path, flags)
    digest = hashlib.sha256()
    try:
        if _snapshot(os.fstat(descriptor)) != _snapshot(before):
            raise ClosureBuildError("core-seal source changed before open")
        remaining = member.size_bytes
        while remaining:
            chunk = os.read(descriptor, min(1024 * 1024, remaining))
            if not chunk:
                raise ClosureBuildError("core-seal source was truncated")
            write(chunk)
            digest.update(chunk)
            remaining -= len(chunk)
        if os.read(descriptor, 1):
            raise ClosureBuildError("core-seal source grew")
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    if (
        _snapshot(after_open) != _snapshot(before)
        or _snapshot(path.lstat()) != _snapshot(before)
        or digest.hexdigest() != member.sha256
    ):
        raise ClosureBuildError("core-seal source changed while archived")


def _emit_canonical_ustar(
    members: list[SealMember],
    write: Callable[[bytes], None],
) -> None:
    for member in members:
        write(_ustar_header(member))
        _stream_member(member, write)
        padding = (-member.size_bytes) % USTAR_BLOCK_BYTES
        if padding:
            write(b"\0" * padding)
    write(b"\0" * (2 * USTAR_BLOCK_BYTES))


def _manifest_value(
    members: list[SealMember],
    *,
    archive_sha256: str,
    archive_size_bytes: int,
) -> dict[str, object]:
    rows = _member_rows(members)
    regular = [member for member in members if member.kind == "file"]
    return {
        "archive": {
            "filename": CORE_SEAL_ARCHIVE_NAME,
            "format": "ustar",
            "profile": CORE_SEAL_PROFILE,
            "sha256": archive_sha256,
            "size_bytes": archive_size_bytes,
        },
        "campaign_root": CAMPAIGN_ROOT.as_posix(),
        "member_count": len(members),
        "members": rows,
        "members_sha256": hashlib.sha256(canonical_json_bytes(rows)).hexdigest(),
        "policy": CORE_SEAL_POLICY,
        "regular_file_count": len(regular),
        "required_closure_inputs": _required_input_rows(members),
        "schema": CORE_SEAL_MANIFEST_SCHEMA,
        "total_regular_bytes": sum(member.size_bytes for member in regular),
        "version": CORE_SEAL_MANIFEST_VERSION,
    }


def _validate_manifest(
    value: dict[str, object],
    members: list[SealMember],
    *,
    archive_sha256: str,
    archive_size_bytes: int,
) -> None:
    expected = _manifest_value(
        members,
        archive_sha256=archive_sha256,
        archive_size_bytes=archive_size_bytes,
    )
    if value != expected:
        raise ClosureBuildError("core-seal manifest differs")


def _write_all(descriptor: int, payload: bytes) -> None:
    view = memoryview(payload)
    while view:
        written = os.write(descriptor, view)
        if written <= 0:
            raise ClosureBuildError("core-seal archive write made no progress")
        view = view[written:]


def _emit_archive_pending(
    pending: Path,
    members: list[SealMember],
) -> tuple[str, int]:
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    descriptor = os.open(pending, flags, 0o600)
    digest = hashlib.sha256()
    total = 0

    def write(payload: bytes) -> None:
        nonlocal total
        total += len(payload)
        if total > MAX_SEAL_ARCHIVE_BYTES:
            raise ClosureBuildError("core-seal archive byte bound exceeded")
        digest.update(payload)
        _write_all(descriptor, payload)

    try:
        if os.name == "posix":
            os.fchmod(descriptor, 0o600)
        _emit_canonical_ustar(members, write)
        os.fsync(descriptor)
    except BaseException:
        os.close(descriptor)
        raise
    os.close(descriptor)
    return digest.hexdigest(), total


def _publish_pending_no_replace(pending: Path, output: Path) -> None:
    if output.exists() or output.is_symlink():
        raise ClosureBuildError("core-seal output already exists")
    try:
        pending_info = pending.lstat()
    except OSError as error:
        raise ClosureBuildError("core-seal pending output is unavailable") from error
    if (
        stat.S_ISLNK(pending_info.st_mode)
        or not stat.S_ISREG(pending_info.st_mode)
        or pending_info.st_nlink != 1
    ):
        raise ClosureBuildError("core-seal pending output identity differs")
    _rename_no_replace(pending, output, context="core-seal output")
    published_info = output.lstat()
    if (
        not stat.S_ISREG(published_info.st_mode)
        or published_info.st_nlink != 1
        # link/unlink may change ctime even though the published inode and
        # bytes are identical; every other custody field must remain exact.
        or _snapshot(published_info)[:9] != _snapshot(pending_info)[:9]
    ):
        raise ClosureBuildError("core-seal published output identity differs")
    if os.name == "posix":
        directory = os.open(output.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


def _compare_canonical_archive(
    archive: Path,
    members: list[SealMember],
) -> dict[str, object]:
    try:
        before = archive.lstat()
    except OSError as error:
        raise ClosureBuildError("core-seal archive is unavailable") from error
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        raise ClosureBuildError("core-seal archive is not a direct regular file")
    if before.st_nlink != 1 or before.st_size > MAX_SEAL_ARCHIVE_BYTES:
        raise ClosureBuildError("core-seal archive identity or size differs")
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if os.name == "posix" and mode != "0600":
        raise ClosureBuildError("core-seal archive mode differs")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptor = os.open(archive, flags)
    digest = hashlib.sha256()
    consumed = 0

    def compare(payload: bytes) -> None:
        nonlocal consumed
        chunks: list[bytes] = []
        remaining = len(payload)
        while remaining:
            chunk = os.read(descriptor, remaining)
            if not chunk:
                raise ClosureBuildError("core-seal archive is truncated")
            chunks.append(chunk)
            remaining -= len(chunk)
        actual = b"".join(chunks)
        if actual != payload:
            raise ClosureBuildError("core-seal archive is not canonical")
        digest.update(actual)
        consumed += len(actual)

    try:
        if _snapshot(os.fstat(descriptor)) != _snapshot(before):
            raise ClosureBuildError("core-seal archive changed before open")
        _emit_canonical_ustar(members, compare)
        if os.read(descriptor, 1):
            raise ClosureBuildError("core-seal archive has trailing bytes")
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_path = archive.lstat()
    if (
        _snapshot(after_open) != _snapshot(before)
        or _snapshot(after_path) != _snapshot(before)
        or consumed != before.st_size
    ):
        raise ClosureBuildError("core-seal archive changed while validated")
    return {
        "fingerprint": _snapshot(before),
        "mode_octal": mode,
        "path": str(archive),
        "resolved_path": str(archive.resolve(strict=True)),
        "sha256": digest.hexdigest(),
        "size_bytes": consumed,
    }


def _validate_seal_paths(
    *,
    seal_root: Path,
    archive: Path,
    manifest: Path,
) -> None:
    if (
        seal_root.resolve(strict=False) != CORE_SEAL_ROOT
        or archive.resolve(strict=False) != CORE_SEAL_ARCHIVE_PATH
        or manifest.resolve(strict=False) != CORE_SEAL_MANIFEST_PATH
        or archive.parent != seal_root
        or manifest.parent != seal_root
        or CORE_SEAL_STAGING_ROOT
        != CORE_SEAL_ROOT.with_name(f"{CORE_SEAL_ROOT.name}.staging")
        or CORE_SEAL_STAGING_ROOT.parent != seal_root.parent
    ):
        raise ClosureBuildError("core-seal path binding differs")
    try:
        CORE_SEAL_ROOT.relative_to(CAMPAIGN_ROOT)
    except ValueError:
        pass
    else:
        raise ClosureBuildError("core-seal namespace recurses into campaign")


def _validate_complete_seal_namespace(
    seal_root: Path,
    archive: Path,
    manifest: Path,
    *,
    expected_validation: CoreSealValidation | None = None,
    expected_root_fingerprint: FileFingerprint | None = None,
) -> FileFingerprint:
    mode, root_fingerprint = _directory_mode(
        seal_root,
        context="core-seal namespace",
    )
    if os.name == "posix" and mode != "0700":
        raise ClosureBuildError("core-seal namespace mode differs")
    if (
        expected_root_fingerprint is not None
        and root_fingerprint != expected_root_fingerprint
    ):
        raise ClosureBuildError("core-seal namespace identity changed")
    expected = {archive.name, manifest.name}
    try:
        with os.scandir(seal_root) as iterator:
            entries: dict[str, os.DirEntry[str]] = {}
            for entry in iterator:
                if len(entries) >= len(expected):
                    raise ClosureBuildError(
                        "core-seal namespace is incomplete or has residue"
                    )
                entries[entry.name] = entry
    except OSError as error:
        raise ClosureBuildError("core-seal namespace cannot be inventoried") from error
    if set(entries) != expected:
        raise ClosureBuildError("core-seal namespace is incomplete or has residue")
    child_fingerprints: dict[str, FileFingerprint] = {}
    for name in sorted(expected):
        path = seal_root / name
        info = path.lstat()
        if (
            stat.S_ISLNK(info.st_mode)
            or not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
        ):
            raise ClosureBuildError("core-seal namespace member identity differs")
        if os.name == "posix" and stat.S_IMODE(info.st_mode) != 0o600:
            raise ClosureBuildError("core-seal namespace member mode differs")
        child_fingerprints[name] = _snapshot(info)
    try:
        after_fingerprint = _snapshot(seal_root.lstat())
    except OSError as error:
        raise ClosureBuildError("core-seal namespace disappeared") from error
    if after_fingerprint != root_fingerprint:
        raise ClosureBuildError("core-seal namespace changed while inventoried")
    if expected_validation is not None:
        expected_children = {
            archive.name: expected_validation.archive_fingerprint,
            manifest.name: expected_validation.manifest_fingerprint,
        }
        if child_fingerprints != expected_children:
            raise ClosureBuildError("core-seal namespace member identity changed")
    return root_fingerprint


def _path_lexists(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def _create_fresh_staging_root(final_root: Path, staging_root: Path) -> None:
    parent = final_root.parent
    if staging_root.parent != parent:
        raise ClosureBuildError("core-seal staging root is not a sibling")
    mode, _fingerprint = _directory_mode(parent, context="core-seal parent")
    if os.name == "posix" and mode != "0700":
        raise ClosureBuildError("core-seal parent mode differs")
    if _path_lexists(final_root):
        raise ClosureBuildError("core-seal final namespace already exists")
    if _path_lexists(staging_root):
        raise ClosureBuildError("core-seal staging namespace already exists")
    try:
        os.mkdir(staging_root, 0o700)
    except FileExistsError as error:
        raise ClosureBuildError("core-seal staging namespace already exists") from error
    except OSError as error:
        raise ClosureBuildError("core-seal staging namespace cannot be created") from error
    mode, _created = _directory_mode(
        staging_root,
        context="core-seal staging namespace",
    )
    if os.name == "posix" and mode != "0700":
        raise ClosureBuildError("core-seal staging namespace mode differs")
    if os.name == "posix":
        descriptor = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def _rename_no_replace(source: Path, target: Path, *, context: str) -> None:
    if source.parent != target.parent:
        raise ClosureBuildError(f"{context} source is not a sibling")
    if _path_lexists(target):
        raise ClosureBuildError(f"{context} already exists")
    if os.name == "posix":
        try:
            renameat2 = ctypes.CDLL(None, use_errno=True).renameat2
        except (AttributeError, OSError) as error:
            raise ClosureBuildError(
                f"{context} atomic no-replace publication is unavailable"
            ) from error
        renameat2.argtypes = [
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_uint,
        ]
        renameat2.restype = ctypes.c_int
        result = renameat2(
            -100,
            os.fsencode(source),
            -100,
            os.fsencode(target),
            1,
        )
        if result != 0:
            error_number = ctypes.get_errno()
            if error_number == errno.EEXIST:
                raise ClosureBuildError(f"{context} already exists")
            raise ClosureBuildError(
                f"{context} atomic no-replace publication failed"
            ) from OSError(error_number, os.strerror(error_number))
    else:
        try:
            os.rename(source, target)
        except FileExistsError as error:
            raise ClosureBuildError(f"{context} already exists") from error
        except OSError as error:
            if _path_lexists(target):
                raise ClosureBuildError(f"{context} already exists") from error
            raise ClosureBuildError(
                f"{context} atomic no-replace publication failed"
            ) from error


def _publish_staging_directory_no_replace(
    staging_root: Path,
    final_root: Path,
    *,
    expected_fingerprint: FileFingerprint,
) -> FileFingerprint:
    _mode, current_fingerprint = _directory_mode(
        staging_root,
        context="core-seal staging namespace",
    )
    if current_fingerprint != expected_fingerprint:
        raise ClosureBuildError("core-seal staging namespace identity changed")
    _rename_no_replace(
        staging_root,
        final_root,
        context="core-seal final namespace",
    )
    if _path_lexists(staging_root):
        raise ClosureBuildError("core-seal staging namespace remained published")
    _mode, published_fingerprint = _directory_mode(
        final_root,
        context="core-seal final namespace",
    )
    if published_fingerprint[:9] != expected_fingerprint[:9]:
        raise ClosureBuildError("core-seal final namespace identity differs")
    if os.name == "posix":
        descriptor = os.open(final_root.parent, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    return published_fingerprint

def _core_seal_validation(
    *,
    archive_path: Path,
    manifest_path: Path,
    members: list[SealMember],
) -> CoreSealValidation:
    archive_identity = _compare_canonical_archive(archive_path, members)
    manifest_payload, _manifest_identity, manifest_fingerprint = _read_stable_regular(
        manifest_path,
        maximum=MAX_SEAL_MANIFEST_BYTES,
        context="core-seal manifest",
        expected_mode="0600",
    )
    manifest = parse_canonical_json(
        manifest_payload,
        context="core-seal manifest",
    )
    _validate_manifest(
        manifest,
        members,
        archive_sha256=str(archive_identity["sha256"]),
        archive_size_bytes=int(archive_identity["size_bytes"]),
    )
    return CoreSealValidation(
        binding=CoreSealBinding(
            archive_sha256=str(archive_identity["sha256"]),
            archive_size_bytes=int(archive_identity["size_bytes"]),
            manifest_sha256=hashlib.sha256(manifest_payload).hexdigest(),
            manifest_size_bytes=len(manifest_payload),
            member_count=int(manifest["member_count"]),
            regular_file_count=int(manifest["regular_file_count"]),
            required_closure_inputs={
                str(role): dict(binding)
                for role, binding in dict(
                    manifest["required_closure_inputs"]
                ).items()
            },
            total_regular_bytes=int(manifest["total_regular_bytes"]),
        ),
        archive_fingerprint=archive_identity["fingerprint"],
        manifest_fingerprint=manifest_fingerprint,
    )


def _core_seal_binding(
    *,
    archive_path: Path,
    manifest_path: Path,
    members: list[SealMember],
) -> CoreSealBinding:
    return _core_seal_validation(
        archive_path=archive_path,
        manifest_path=manifest_path,
        members=members,
    ).binding


def _require_seal_path_continuity(
    validation: CoreSealValidation,
    *,
    archive_path: Path,
    manifest_path: Path,
    context: str,
) -> None:
    try:
        archive_fingerprint = _snapshot(archive_path.lstat())
        manifest_fingerprint = _snapshot(manifest_path.lstat())
    except OSError as error:
        raise ClosureBuildError(f"{context} seal path disappeared") from error
    if (
        archive_fingerprint != validation.archive_fingerprint
        or manifest_fingerprint != validation.manifest_fingerprint
    ):
        raise ClosureBuildError(f"{context} seal path identity changed")


def _require_keys(
    value: object,
    expected: set[str],
    *,
    context: str,
) -> dict[str, object]:
    if type(value) is not dict or set(value) != expected:
        raise ClosureBuildError(f"{context} fields differ")
    return value


def _git_id(value: object, *, context: str) -> str:
    if type(value) is not str or HEX40.fullmatch(value) is None:
        raise ClosureBuildError(f"{context} is not a Git object ID")
    return value


def _source_custody(
    value: object,
    *,
    source_policy: SourcePolicy,
) -> dict[str, str] | None:
    if value is None:
        return None
    git = _require_keys(
        value,
        {
            "commit",
            "detached_head",
            "exact_head_tags",
            "message_field_order",
            "message_fields",
            "message_narrative",
            "origin",
            "read_only_git_probe_count",
            "tag",
            "tag_object",
            "tagger_identity",
            "tree",
            "worktree_clean",
        },
        context="target Git custody",
    )
    commit = _git_id(git["commit"], context="target source commit")
    tree = _git_id(git["tree"], context="target source tree")
    tag_object = _git_id(git["tag_object"], context="target source tag object")
    if (
        git["origin"] != source_policy.expected_origin
        or git["tag"] != source_policy.target_source_tag
        or git["exact_head_tags"] != [source_policy.target_source_tag]
        or git["detached_head"] is not True
        or git["worktree_clean"] is not True
    ):
        raise ClosureBuildError("target Git custody differs")
    return {
        "commit": commit,
        "origin": source_policy.expected_origin,
        "tag": source_policy.target_source_tag,
        "tag_object": tag_object,
        "tree": tree,
    }


def _classify_receipt(
    receipt: dict[str, object],
    *,
    source_policy: SourcePolicy,
) -> OutcomeProjection:
    if (
        receipt.get("schema") != RECEIPT_SCHEMA
        or receipt.get("version") != RECEIPT_VERSION
        or receipt.get("authority") != AUTHORITY
    ):
        raise ClosureBuildError("target receipt root or authority differs")
    campaign = _require_keys(
        receipt.get("campaign"),
        {"campaign_root", "classification", "run_name"},
        context="target campaign",
    )
    if campaign != {
        "campaign_root": CAMPAIGN_ROOT.as_posix(),
        "classification": "compile-only-waferqeq-target-compile",
        "run_name": "run-001",
    }:
        raise ClosureBuildError("target campaign identity differs")
    claim = _require_keys(
        receipt.get("claim"),
        {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"},
        context="target one-shot claim",
    )
    expected_claim_path = (CAMPAIGN_ROOT / CLAIM_NAME).as_posix()
    if claim != {
        "mode_octal": "0600",
        "path": expected_claim_path,
        "resolved_path": expected_claim_path,
        "sha256": hashlib.sha256(CLAIM_BYTES).hexdigest(),
        "size_bytes": len(CLAIM_BYTES),
    }:
        raise ClosureBuildError("target one-shot claim binding differs")

    execution = _require_keys(
        receipt.get("execution"),
        {
            "compile",
            "compiler_invocations",
            "runtime_launches",
            "simulator_launches",
            "version_probe",
            "version_probe_invocations",
            "wse_launches",
        },
        context="target execution",
    )
    if (
        type(execution["compiler_invocations"]) is not int
        or execution["compiler_invocations"] not in (0, 1)
        or type(execution["version_probe_invocations"]) is not int
        or execution["version_probe_invocations"] not in (0, 1)
        or execution["compiler_invocations"]
        > execution["version_probe_invocations"]
        or execution["runtime_launches"] != 0
        or execution["simulator_launches"] != 0
        or execution["wse_launches"] != 0
    ):
        raise ClosureBuildError("target invocation counts differ")

    outcome = _require_keys(
        receipt.get("outcome"),
        {
            "advances_to_f0",
            "compiler_observation_recorded",
            "eligible_for_f0_closure",
            "interpretation",
            "output_custody_recorded",
            "reason_codes",
            "status",
            "target_compile_established",
        },
        context="target outcome",
    )
    reasons = outcome["reason_codes"]
    if (
        not isinstance(reasons, list)
        or not all(
            type(code) is str
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", code) is not None
            for code in reasons
        )
        or type(outcome["interpretation"]) is not str
        or not outcome["interpretation"]
    ):
        raise ClosureBuildError("target outcome details differ")

    status = outcome["status"]
    established = outcome["target_compile_established"]
    advances = outcome["advances_to_f0"]
    observation_recorded = outcome["compiler_observation_recorded"]
    output_recorded = outcome["output_custody_recorded"]
    eligible = outcome["eligible_for_f0_closure"]
    if (
        status == SUCCESS_STATUS
        and established is False
        and advances is False
        and observation_recorded is True
        and output_recorded is True
        and eligible is True
        and reasons == []
    ):
        outcome_class = SUCCESS_CLASS
    elif (
        status == COMPILER_REJECTION_STATUS
        and established is False
        and advances is False
        and observation_recorded is False
        and output_recorded is False
        and eligible is False
        and reasons == ["compiler-rejected-waferqeq-target"]
    ):
        outcome_class = COMPILER_REJECTION_CLASS
    elif (
        status == INFRASTRUCTURE_FAILURE_STATUS
        and established is False
        and advances is False
        and observation_recorded is False
        and output_recorded is False
        and eligible is False
        and len(reasons) == 1
        and reasons != ["compiler-rejected-waferqeq-target"]
    ):
        outcome_class = INFRASTRUCTURE_FAILURE_CLASS
    else:
        raise ClosureBuildError("target outcome class differs")

    source = _source_custody(receipt.get("git"), source_policy=source_policy)
    if outcome_class in {SUCCESS_CLASS, COMPILER_REJECTION_CLASS}:
        if source is None:
            raise ClosureBuildError("complete target outcome lacks source custody")
        if (
            execution["compiler_invocations"] != 1
            or execution["version_probe_invocations"] != 1
        ):
            raise ClosureBuildError("complete target outcome invocation counts differ")
    return OutcomeProjection(outcome_class, list(reasons), source)


def _verification_expected(
    *,
    receipt_sha256: str,
    sidecar_sha256: str,
    same_host: bool,
    outcome_class: str,
) -> dict[str, object]:
    if outcome_class not in OUTCOME_CLASSES:
        raise ClosureBuildError("unknown target outcome class")
    return {
        "advances_to_f0": False,
        "authority": AUTHORITY,
        "compiler_observation_authenticated": outcome_class == SUCCESS_CLASS,
        "eligible_for_f0_closure": outcome_class == SUCCESS_CLASS,
        "offline_nonadvancing": not same_host,
        "output_custody_authenticated": outcome_class == SUCCESS_CLASS,
        "receipt_sha256": receipt_sha256,
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": [] if same_host else None,
        "schema": VERIFICATION_SCHEMA,
        "sidecar_sha256": sidecar_sha256,
        "status": VERIFICATION_STATUS[outcome_class],
        "target_compile_established": False,
        "version": VERIFICATION_VERSION,
    }


def _validate_authenticated_payloads(
    receipt_payload: bytes,
    sidecar_payload: bytes,
    claim_payload: bytes,
    offline_verification_payload: bytes,
    same_host_verification_payload: bytes,
    *,
    offline_replay_payload: bytes,
    same_host_replay_payload: bytes,
    source_policy: SourcePolicy,
) -> tuple[OutcomeProjection, dict[str, object], dict[str, object]]:
    """Validate the exact five retained inputs and both verifier replays."""

    receipt = parse_canonical_json(receipt_payload, context="target receipt")
    offline = parse_canonical_json(
        offline_verification_payload,
        context="offline verification",
    )
    same_host = parse_canonical_json(
        same_host_verification_payload,
        context="same-host verification",
    )
    if claim_payload != CLAIM_BYTES:
        raise ClosureBuildError("target one-shot claim bytes differ")
    receipt_sha256 = hashlib.sha256(receipt_payload).hexdigest()
    sidecar_sha256 = hashlib.sha256(sidecar_payload).hexdigest()
    expected_sidecar = f"{receipt_sha256}  {RECEIPT_NAME}\n".encode("ascii")
    if sidecar_payload != expected_sidecar:
        raise ClosureBuildError("target receipt sidecar differs")
    if offline_verification_payload != offline_replay_payload:
        raise ClosureBuildError(
            "retained offline verification differs from live verifier replay bytes"
        )
    if same_host_verification_payload != same_host_replay_payload:
        raise ClosureBuildError(
            "retained same-host verification differs from live verifier replay bytes"
        )
    if offline_verification_payload == same_host_verification_payload:
        raise ClosureBuildError("offline and same-host verification records coincide")

    projection = _classify_receipt(receipt, source_policy=source_policy)
    if offline != _verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=False,
        outcome_class=projection.outcome_class,
    ):
        raise ClosureBuildError("offline target verification differs")
    if same_host != _verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=True,
        outcome_class=projection.outcome_class,
    ):
        raise ClosureBuildError("same-host target verification differs")
    return projection, offline, same_host


def _validate_core_seal_binding(binding: CoreSealBinding) -> None:
    required_roles = {
        "attempt_claim",
        "offline_verification",
        "receipt",
        "receipt_sidecar",
        "same_host_verification",
    }
    if (
        re.fullmatch(r"[0-9a-f]{64}", binding.archive_sha256) is None
        or re.fullmatch(r"[0-9a-f]{64}", binding.manifest_sha256) is None
        or type(binding.archive_size_bytes) is not int
        or not 1 <= binding.archive_size_bytes <= MAX_SEAL_ARCHIVE_BYTES
        or type(binding.manifest_size_bytes) is not int
        or not 1 <= binding.manifest_size_bytes <= MAX_SEAL_MANIFEST_BYTES
        or type(binding.member_count) is not int
        or not 1 <= binding.member_count <= MAX_SEAL_MEMBERS
        or type(binding.regular_file_count) is not int
        or not 1 <= binding.regular_file_count <= binding.member_count
        or type(binding.required_closure_inputs) is not dict
        or set(binding.required_closure_inputs) != required_roles
        or any(
            type(value) is not dict
            or set(value) != {"archive_path", "sha256", "size_bytes"}
            or type(value["archive_path"]) is not str
            or re.fullmatch(r"[0-9a-f]{64}", value["sha256"]) is None
            or type(value["size_bytes"]) is not int
            or value["size_bytes"] < 1
            for value in binding.required_closure_inputs.values()
        )
        or type(binding.total_regular_bytes) is not int
        or not 1 <= binding.total_regular_bytes <= MAX_SEAL_REGULAR_BYTES
    ):
        raise ClosureBuildError("core-seal binding differs")


def assemble_closure_bytes(
    receipt_payload: bytes,
    sidecar_payload: bytes,
    claim_payload: bytes,
    offline_verification_payload: bytes,
    same_host_verification_payload: bytes,
    *,
    offline_replay_payload: bytes,
    same_host_replay_payload: bytes,
    source_policy: SourcePolicy,
    core_seal: CoreSealBinding,
) -> tuple[bytes, dict[str, object]]:
    """Assemble deterministic closure bytes from authenticated sealed inputs."""

    projection, offline, same_host = _validate_authenticated_payloads(
        receipt_payload,
        sidecar_payload,
        claim_payload,
        offline_verification_payload,
        same_host_verification_payload,
        offline_replay_payload=offline_replay_payload,
        same_host_replay_payload=same_host_replay_payload,
        source_policy=source_policy,
    )
    _validate_core_seal_binding(core_seal)
    payload_inputs = _payload_input_rows(
        receipt_payload,
        sidecar_payload,
        claim_payload,
        offline_verification_payload,
        same_host_verification_payload,
    )
    if core_seal.required_closure_inputs != payload_inputs:
        raise ClosureBuildError(
            "core-seal closure-inputs differ from authenticated payloads"
        )
    receipt_sha256 = hashlib.sha256(receipt_payload).hexdigest()
    sidecar_sha256 = hashlib.sha256(sidecar_payload).hexdigest()

    success = projection.outcome_class == SUCCESS_CLASS
    artifacts = {
        "attempt_claim": {
            "filename": CLAIM_NAME,
            "sha256": hashlib.sha256(claim_payload).hexdigest(),
            "size_bytes": len(claim_payload),
        },
        "offline_verification": {
            "filename": OFFLINE_VERIFICATION_NAME,
            "sha256": hashlib.sha256(offline_verification_payload).hexdigest(),
            "size_bytes": len(offline_verification_payload),
        },
        "receipt": {
            "filename": RECEIPT_NAME,
            "sha256": receipt_sha256,
            "size_bytes": len(receipt_payload),
        },
        "receipt_sidecar": {
            "filename": SIDECAR_NAME,
            "sha256": sidecar_sha256,
            "size_bytes": len(sidecar_payload),
        },
        "same_host_verification": {
            "filename": SAME_HOST_VERIFICATION_NAME,
            "sha256": hashlib.sha256(same_host_verification_payload).hexdigest(),
            "size_bytes": len(same_host_verification_payload),
        },
        "sealed_archive": {
            "filename": CORE_SEAL_ARCHIVE_NAME,
            "sha256": core_seal.archive_sha256,
            "size_bytes": core_seal.archive_size_bytes,
        },
        "sealed_manifest": {
            "filename": CORE_SEAL_MANIFEST_NAME,
            "sha256": core_seal.manifest_sha256,
            "size_bytes": core_seal.manifest_size_bytes,
        },
    }
    record: dict[str, object] = {
        "advances_to_f0": success,
        "artifacts": artifacts,
        "authority": dict(AUTHORITY),
        "compiled_output": {
            "output_custody_established": success,
            "quarantine_status": (
                "quarantined-observation-only"
                if success
                else "not-established-runtime-ineligible"
            ),
            "runtime_eligible": False,
        },
        "core_seal": {
            "archive_format": "ustar",
            "canonical_profile": CORE_SEAL_PROFILE,
            "closure_inputs_bound": True,
            "complete_campaign_bound": True,
            "manifest_schema": CORE_SEAL_MANIFEST_SCHEMA,
            "member_count": core_seal.member_count,
            "regular_file_count": core_seal.regular_file_count,
            "required_closure_inputs_sha256": hashlib.sha256(
                canonical_json_bytes(core_seal.required_closure_inputs)
            ).hexdigest(),
            "total_regular_bytes": core_seal.total_regular_bytes,
        },
        "nonadvancing": not success,
        "outcome": {
            "class": projection.outcome_class,
            "reason_codes": projection.reason_codes,
            "status": OUTCOME_STATUS[projection.outcome_class],
            "target_compile_established": success,
        },
        "schema": SCHEMA,
        "source_custody": projection.source_custody,
        "verification": {
            "compiler_observation_authenticated": success,
            "eligible_for_f0_closure": success,
            "offline_nonadvancing": True,
            "offline_status": offline["status"],
            "output_custody_authenticated": success,
            "raw_advances_to_f0": False,
            "raw_target_compile_established": False,
            "same_host_checks_performed": True,
            "same_host_status": same_host["status"],
        },
        "version": VERSION,
    }
    return canonical_json_bytes(record) + b"\n", record


def _source_policy_from_verifier(verifier: ModuleType) -> SourcePolicy:
    closure_policy = {
        "builder_path": BUILDER_RELATIVE_PATH.as_posix(),
        "core_seal": CORE_SEAL_POLICY,
        "failure_nonadvancing": True,
        "output_path": CLOSURE_RELATIVE_PATH.as_posix(),
        "positive_advances_to_f0": True,
        "required_verification_modes": ["offline", "same-host"],
        "schema": SCHEMA,
        "schema_path": SCHEMA_RELATIVE_PATH.as_posix(),
        "successful_receipt_required_for_positive_closure": True,
        "version": VERSION,
    }
    checks = {
        "AUTHORITY": AUTHORITY,
        "CAMPAIGN_ROOT": CAMPAIGN_ROOT,
        "CLAIM_BYTES": CLAIM_BYTES,
        "CLAIM_NAME": CLAIM_NAME,
        "CLOSURE_BUILDER_RELATIVE_PATH": BUILDER_RELATIVE_PATH.as_posix(),
        "CLOSURE_SCHEMA": SCHEMA,
        "CLOSURE_SCHEMA_RELATIVE_PATH": SCHEMA_RELATIVE_PATH.as_posix(),
        "CLOSURE_VERSION": VERSION,
        "CLOSURE_POLICY": closure_policy,
        "CORE_SEAL_POLICY": CORE_SEAL_POLICY,
        "EXPECTED_ORIGIN": EXPECTED_ORIGIN,
        "RECEIPT_NAME": RECEIPT_NAME,
        "RECEIPT_SCHEMA": RECEIPT_SCHEMA,
        "RECEIPT_VERSION": RECEIPT_VERSION,
        "RESULT_SCHEMA": VERIFICATION_SCHEMA,
        "RESULT_VERSION": VERIFICATION_VERSION,
        "SEAL_MANIFEST_SCHEMA_RELATIVE_PATH": (
            SEAL_MANIFEST_SCHEMA_RELATIVE_PATH.as_posix()
        ),
        "SIDECAR_NAME": SIDECAR_NAME,
    }
    for name, expected in checks.items():
        if getattr(verifier, name, None) != expected:
            raise ClosureBuildError(f"target verifier constant differs: {name}")
    tag = getattr(verifier, "TARGET_SOURCE_TAG", None)
    if (
        tag != TARGET_SOURCE_TAG
        or type(tag) is not str
        or TAG_NAME.fullmatch(tag) is None
    ):
        raise ClosureBuildError("target verifier source tag is invalid")
    return SourcePolicy(target_source_tag=tag)


def _load_verifier(
    workspace: Path,
) -> tuple[ModuleType, SourcePolicy, Path, bytes, FileFingerprint]:
    path = workspace / VERIFIER_RELATIVE_PATH
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError) as error:
        raise ClosureBuildError("target verifier is unavailable") from error
    if resolved != path:
        raise ClosureBuildError("target verifier traverses a link")
    payload, _identity, fingerprint = _read_stable_regular(
        path,
        maximum=MAX_VERIFIER_BYTES,
        context="target verifier",
        expected_mode="0644",
    )
    if hashlib.sha256(payload).hexdigest() != VERIFIER_SHA256:
        raise ClosureBuildError("target verifier digest differs")
    module = ModuleType("_waferqeq_exp016_d0r4_target_verifier_for_closure")
    module.__file__ = str(path)
    module.__package__ = ""
    try:
        code = compile(payload, str(path), "exec", dont_inherit=True, optimize=0)
        exec(code, module.__dict__)  # noqa: S102 - authenticated frozen bytes
    except Exception as error:
        raise ClosureBuildError("target verifier import failed") from error
    if not callable(getattr(module, "verify_receipt_artifacts", None)):
        raise ClosureBuildError("target verifier interface is absent")
    return module, _source_policy_from_verifier(module), path, payload, fingerprint


def _stage_payload_no_replace(
    output: Path,
    payload: bytes,
    *,
    mode: int = 0o644,
    context: str = "closure record",
) -> StagedPublication:
    """Write, fsync, and read back a fresh sibling staging file."""

    _directory_mode(output.parent, context="output parent")
    if output.exists() or output.is_symlink():
        raise ClosureBuildError("output already exists")
    descriptor = -1
    temporary: Path | None = None
    try:
        descriptor, name = tempfile.mkstemp(
            dir=output.parent,
            prefix=f".{output.name}.",
        )
        temporary = Path(name)
        if os.name == "posix":
            os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        staged, _identity, fingerprint = _read_stable_regular(
            temporary,
            maximum=len(payload),
            context=f"staged {context}",
            expected_mode=f"{mode:04o}",
        )
        if staged != payload:
            raise ClosureBuildError(f"staged {context} bytes differ")
        return StagedPublication(temporary, fingerprint)
    except BaseException:
        if descriptor >= 0:
            os.close(descriptor)
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise


def _require_staged_publication_continuity(
    staged: StagedPublication,
    payload: bytes,
    *,
    mode: int = 0o644,
    context: str = "closure record",
) -> None:
    current, _identity, fingerprint = _read_stable_regular(
        staged.path,
        maximum=len(payload),
        context=f"staged {context}",
        expected_mode=f"{mode:04o}",
    )
    if current != payload or fingerprint != staged.fingerprint:
        raise ClosureBuildError(f"staged {context} identity changed")


def _require_staged_publication_fingerprint(
    staged: StagedPublication,
    *,
    mode: int = 0o644,
    context: str = "closure record",
) -> None:
    """Cheaply prove the already-read staging inode is still at its path."""

    try:
        info = staged.path.lstat()
    except OSError as error:
        raise ClosureBuildError(f"staged {context} is unavailable") from error
    if (
        stat.S_ISLNK(info.st_mode)
        or not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or (os.name == "posix" and stat.S_IMODE(info.st_mode) != mode)
        or _snapshot(info) != staged.fingerprint
    ):
        raise ClosureBuildError(f"staged {context} identity changed")


def _publish_staged_no_replace(
    staged: StagedPublication,
    output: Path,
    payload: bytes,
    *,
    mode: int = 0o644,
    context: str = "closure record",
) -> None:
    """Commit one already-authenticated staging file by no-replace rename."""

    _rename_no_replace(staged.path, output, context=context)
    del payload
    try:
        published = output.lstat()
    except OSError as error:
        raise ClosureBuildError(f"published {context} is unavailable") from error
    if (
        stat.S_ISLNK(published.st_mode)
        or not stat.S_ISREG(published.st_mode)
        or published.st_nlink != 1
        or (os.name == "posix" and stat.S_IMODE(published.st_mode) != mode)
        or _snapshot(published)[:9] != staged.fingerprint[:9]
    ):
        raise ClosureBuildError(f"published {context} identity differs")
    if os.name == "posix":
        directory = os.open(output.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


def _discard_staged_publication(staged: StagedPublication) -> None:
    """Remove a nonauthoritative closure temp after success or failure."""

    staged.path.unlink(missing_ok=True)


def _atomic_publish_no_replace(
    output: Path,
    payload: bytes,
    *,
    mode: int = 0o644,
    context: str = "closure record",
) -> None:
    """Stage, validate, and atomically publish a small standalone artifact."""

    staged = _stage_payload_no_replace(
        output,
        payload,
        mode=mode,
        context=context,
    )
    try:
        _require_staged_publication_continuity(
            staged,
            payload,
            mode=mode,
            context=context,
        )
        _publish_staged_no_replace(
            staged,
            output,
            payload,
            mode=mode,
            context=context,
        )
    finally:
        _discard_staged_publication(staged)


VerifierCallable = Callable[[Path, Path | None, bool], dict[str, object]]


class AuthenticatedEvidence(NamedTuple):
    """Stable exact inputs after both authenticated verifier replays."""

    receipt_payload: bytes
    sidecar_payload: bytes
    claim_payload: bytes
    offline_verification_payload: bytes
    same_host_verification_payload: bytes
    offline_replay_payload: bytes
    same_host_replay_payload: bytes
    source_policy: SourcePolicy
    input_sources: dict[str, Path]
    input_fingerprints: dict[str, FileFingerprint]


def _workspace_root(
    workspace: Path,
    *,
    injected_verifier: bool,
) -> Path:
    try:
        root = workspace.resolve(strict=True)
    except OSError as error:
        raise ClosureBuildError("workspace is unavailable") from error
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ClosureBuildError("workspace is not a directory")
    if not injected_verifier:
        try:
            exact_root = REPOSITORY_ROOT.resolve(strict=True)
        except OSError as error:
            raise ClosureBuildError(
                "co-resident repository root is unavailable"
            ) from error
        if root != exact_root:
            raise ClosureBuildError(
                "production closure requires the co-resident repository workspace"
            )
    return root


def _require_direct_path(path: Path, *, context: str) -> Path:
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise ClosureBuildError(f"{context} is unavailable") from error
    if path != resolved:
        raise ClosureBuildError(f"{context} traverses a link or is not absolute")
    return resolved


def _validate_evidence_paths(
    *,
    receipt_path: Path,
    sidecar_path: Path,
    offline_verification_path: Path,
    same_host_verification_path: Path,
) -> None:
    _require_direct_path(CAMPAIGN_ROOT, context="campaign root")
    mode, _fingerprint = _directory_mode(
        CAMPAIGN_ROOT,
        context="campaign root",
    )
    if os.name == "posix" and mode != "0700":
        raise ClosureBuildError("campaign root mode differs")
    claim_path = receipt_path.with_name(CLAIM_NAME)
    campaign_paths = {
        receipt_path: CAMPAIGN_ROOT / RECEIPT_NAME,
        sidecar_path: CAMPAIGN_ROOT / SIDECAR_NAME,
        claim_path: CAMPAIGN_ROOT / CLAIM_NAME,
    }
    for path, expected in campaign_paths.items():
        if path.resolve(strict=False) != expected:
            raise ClosureBuildError(
                f"{path.name} is not retained at the campaign root"
            )
    named_paths = {
        receipt_path: RECEIPT_NAME,
        sidecar_path: SIDECAR_NAME,
        offline_verification_path: OFFLINE_VERIFICATION_NAME,
        same_host_verification_path: SAME_HOST_VERIFICATION_NAME,
        claim_path: CLAIM_NAME,
    }
    resolved_paths: list[Path] = []
    for path, expected_name in named_paths.items():
        if path.name != expected_name:
            raise ClosureBuildError(f"evidence filename differs: {expected_name}")
        resolved_paths.append(_require_direct_path(path, context=expected_name))
    if len(set(resolved_paths)) != len(resolved_paths):
        raise ClosureBuildError("closure evidence paths alias")


def _authenticate_evidence(
    *,
    workspace_root: Path,
    receipt_path: Path,
    sidecar_path: Path,
    offline_verification_path: Path,
    same_host_verification_path: Path,
    _verify: VerifierCallable | None,
    _source_policy: SourcePolicy | None,
) -> AuthenticatedEvidence:
    _validate_evidence_paths(
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        offline_verification_path=offline_verification_path,
        same_host_verification_path=same_host_verification_path,
    )
    claim_path = receipt_path.with_name(CLAIM_NAME)
    evidence_specs = (
        (receipt_path, MAX_RECEIPT_BYTES, "target receipt"),
        (sidecar_path, MAX_SIDECAR_BYTES, "target receipt sidecar"),
        (
            offline_verification_path,
            MAX_VERIFICATION_BYTES,
            "offline verification",
        ),
        (
            same_host_verification_path,
            MAX_VERIFICATION_BYTES,
            "same-host verification",
        ),
        (claim_path, MAX_CLAIM_BYTES, "one-shot claim"),
    )
    snapshots: dict[Path, tuple[bytes, FileFingerprint, int, str]] = {}
    for path, maximum, context in evidence_specs:
        payload, _identity, fingerprint = _read_stable_regular(
            path,
            maximum=maximum,
            context=context,
            expected_mode="0600",
        )
        snapshots[path] = (payload, fingerprint, maximum, context)
    if snapshots[claim_path][0] != CLAIM_BYTES:
        raise ClosureBuildError("target one-shot claim bytes differ")

    verifier_continuity: tuple[Path, bytes, FileFingerprint] | None = None
    if _verify is None:
        verifier, policy, verifier_path, verifier_payload, verifier_fingerprint = (
            _load_verifier(workspace_root)
        )
        verifier_continuity = (
            verifier_path,
            verifier_payload,
            verifier_fingerprint,
        )

        def verify(
            receipt: Path,
            sidecar: Path | None,
            same_host: bool,
        ) -> dict[str, object]:
            result = verifier.verify_receipt_artifacts(
                receipt,
                sidecar,
                same_host=same_host,
            )
            if type(result) is not dict:
                raise ClosureBuildError("target verifier result is not an object")
            return result

    else:
        if _source_policy is None:
            raise ClosureBuildError("injected verifier lacks an exact source policy")
        verify = _verify
        policy = _source_policy

    replay_payloads: dict[bool, bytes] = {}
    for same_host in (False, True):
        try:
            result = verify(receipt_path, sidecar_path, same_host)
        except ClosureBuildError:
            raise
        except Exception as error:
            mode_name = "same-host" if same_host else "offline"
            raise ClosureBuildError(
                f"{mode_name} target verifier replay failed"
            ) from error
        if type(result) is not dict:
            raise ClosureBuildError("target verifier result is not an object")
        try:
            replay_payloads[same_host] = canonical_json_bytes(result) + b"\n"
        except (TypeError, ValueError) as error:
            raise ClosureBuildError(
                "target verifier result is not canonicalizable"
            ) from error

    for path, (payload, fingerprint, maximum, context) in snapshots.items():
        _reread_unchanged(
            path,
            maximum=maximum,
            context=context,
            expected_payload=payload,
            expected_fingerprint=fingerprint,
            expected_mode="0600",
        )
    if verifier_continuity is not None:
        verifier_path, verifier_payload, verifier_fingerprint = verifier_continuity
        _reread_unchanged(
            verifier_path,
            maximum=MAX_VERIFIER_BYTES,
            context="target verifier",
            expected_payload=verifier_payload,
            expected_fingerprint=verifier_fingerprint,
            expected_mode="0644",
        )

    _validate_authenticated_payloads(
        snapshots[receipt_path][0],
        snapshots[sidecar_path][0],
        snapshots[claim_path][0],
        snapshots[offline_verification_path][0],
        snapshots[same_host_verification_path][0],
        offline_replay_payload=replay_payloads[False],
        same_host_replay_payload=replay_payloads[True],
        source_policy=policy,
    )
    input_sources = _closure_input_sources(
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        offline_verification_path=offline_verification_path,
        same_host_verification_path=same_host_verification_path,
    )
    input_fingerprints = {
        role: snapshots[path][1]
        for role, path in input_sources.items()
    }
    return AuthenticatedEvidence(
        snapshots[receipt_path][0],
        snapshots[sidecar_path][0],
        snapshots[claim_path][0],
        snapshots[offline_verification_path][0],
        snapshots[same_host_verification_path][0],
        replay_payloads[False],
        replay_payloads[True],
        policy,
        input_sources,
        input_fingerprints,
    )


def seal_core_evidence(
    *,
    workspace: Path,
    receipt_path: Path,
    sidecar_path: Path,
    offline_verification_path: Path,
    same_host_verification_path: Path,
    seal_root: Path,
    archive: Path,
    manifest: Path,
    _verify: VerifierCallable | None = None,
    _source_policy: SourcePolicy | None = None,
) -> dict[str, object]:
    """Authenticate exact inputs and commit one fresh canonical core seal."""

    root = _workspace_root(workspace, injected_verifier=_verify is not None)
    _validate_seal_paths(
        seal_root=seal_root,
        archive=archive,
        manifest=manifest,
    )
    staging_root = CORE_SEAL_STAGING_ROOT
    staged_archive = staging_root / archive.name
    staged_manifest = staging_root / manifest.name
    authenticated = _authenticate_evidence(
        workspace_root=root,
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        offline_verification_path=offline_verification_path,
        same_host_verification_path=same_host_verification_path,
        _verify=_verify,
        _source_policy=_source_policy,
    )
    initial = _core_seal_inventory(CAMPAIGN_ROOT, authenticated.input_sources)
    _require_authenticated_inventory_binding(
        authenticated,
        initial,
        context="core-seal initial inventory",
    )
    _create_fresh_staging_root(seal_root, staging_root)
    pending = staging_root / f".{archive.name}.pending"
    archive_sha256, archive_size_bytes = _emit_archive_pending(
        pending,
        initial.members,
    )
    after_emit = _core_seal_inventory(CAMPAIGN_ROOT, authenticated.input_sources)
    _require_authenticated_inventory_binding(
        authenticated,
        after_emit,
        context="core-seal post-emission",
    )
    _require_inventory_continuity(
        initial,
        after_emit,
        context="core-seal post-emission",
    )
    pending_identity = _compare_canonical_archive(pending, after_emit.members)
    if (
        pending_identity["sha256"] != archive_sha256
        or pending_identity["size_bytes"] != archive_size_bytes
    ):
        raise ClosureBuildError("core-seal pending archive readback differs")
    after_compare = _core_seal_inventory(CAMPAIGN_ROOT, authenticated.input_sources)
    _require_authenticated_inventory_binding(
        authenticated,
        after_compare,
        context="core-seal post-reconstruction",
    )
    _require_inventory_continuity(
        initial,
        after_compare,
        context="core-seal post-reconstruction",
    )
    _publish_pending_no_replace(pending, staged_archive)
    after_archive_publish = _core_seal_inventory(
        CAMPAIGN_ROOT,
        authenticated.input_sources,
    )
    _require_authenticated_inventory_binding(
        authenticated,
        after_archive_publish,
        context="core-seal pre-manifest",
    )
    _require_inventory_continuity(
        initial,
        after_archive_publish,
        context="core-seal pre-manifest",
    )
    manifest_value = _manifest_value(
        initial.members,
        archive_sha256=archive_sha256,
        archive_size_bytes=archive_size_bytes,
    )
    manifest_payload = canonical_json_bytes(manifest_value) + b"\n"
    if len(manifest_payload) > MAX_SEAL_MANIFEST_BYTES:
        raise ClosureBuildError("core-seal manifest byte bound exceeded")
    _atomic_publish_no_replace(
        staged_manifest,
        manifest_payload,
        mode=0o600,
        context="core-seal manifest",
    )
    cached_binding = CoreSealBinding(
        archive_sha256=archive_sha256,
        archive_size_bytes=archive_size_bytes,
        manifest_sha256=hashlib.sha256(manifest_payload).hexdigest(),
        manifest_size_bytes=len(manifest_payload),
        member_count=len(initial.members),
        regular_file_count=sum(
            member.kind == "file" for member in initial.members
        ),
        required_closure_inputs=_required_input_rows(initial.members),
        total_regular_bytes=sum(
            member.size_bytes
            for member in initial.members
            if member.kind == "file"
        ),
    )
    _validate_core_seal_binding(cached_binding)
    staging_root_fingerprint = _validate_complete_seal_namespace(
        staging_root,
        staged_archive,
        staged_manifest,
    )
    staged_validation = _core_seal_validation(
        archive_path=staged_archive,
        manifest_path=staged_manifest,
        members=initial.members,
    )
    binding = staged_validation.binding
    if binding != cached_binding:
        raise ClosureBuildError("published core-seal binding differs")
    after_manifest = _core_seal_inventory(
        CAMPAIGN_ROOT,
        authenticated.input_sources,
    )
    _require_authenticated_inventory_binding(
        authenticated,
        after_manifest,
        context="core-seal post-manifest",
    )
    _require_inventory_continuity(
        initial,
        after_manifest,
        context="core-seal post-manifest",
    )
    _require_cheap_inventory_continuity(
        initial,
        campaign_root=CAMPAIGN_ROOT,
        input_sources=authenticated.input_sources,
        context="core-seal final census",
    )
    _require_seal_path_continuity(
        staged_validation,
        archive_path=staged_archive,
        manifest_path=staged_manifest,
        context="core-seal pre-publication",
    )
    _validate_complete_seal_namespace(
        staging_root,
        staged_archive,
        staged_manifest,
        expected_validation=staged_validation,
        expected_root_fingerprint=staging_root_fingerprint,
    )
    final_root_fingerprint = _publish_staging_directory_no_replace(
        staging_root,
        seal_root,
        expected_fingerprint=staging_root_fingerprint,
    )
    if _path_lexists(staging_root):
        raise ClosureBuildError("core-seal staging namespace remained published")
    final_validation = _core_seal_validation(
        archive_path=archive,
        manifest_path=manifest,
        members=initial.members,
    )
    if final_validation != staged_validation or final_validation.binding != cached_binding:
        raise ClosureBuildError("final core-seal validation differs")
    _require_cheap_inventory_continuity(
        after_manifest,
        campaign_root=CAMPAIGN_ROOT,
        input_sources=authenticated.input_sources,
        context="core-seal post-publication census",
    )
    _require_seal_path_continuity(
        final_validation,
        archive_path=archive,
        manifest_path=manifest,
        context="core-seal post-publication",
    )
    _validate_complete_seal_namespace(
        seal_root,
        archive,
        manifest,
        expected_validation=final_validation,
        expected_root_fingerprint=final_root_fingerprint,
    )
    if _path_lexists(CORE_SEAL_STAGING_ROOT):
        raise ClosureBuildError("core-seal staging residue forbids sealed status")
    binding = final_validation.binding
    return {
        "archive": str(archive),
        "archive_sha256": binding.archive_sha256,
        "archive_size_bytes": binding.archive_size_bytes,
        "manifest": str(manifest),
        "manifest_sha256": binding.manifest_sha256,
        "manifest_size_bytes": binding.manifest_size_bytes,
        "member_count": binding.member_count,
        "mode": "seal-core",
        "regular_file_count": binding.regular_file_count,
        "status": "sealed",
        "total_regular_bytes": binding.total_regular_bytes,
    }


def build_closure_record(
    *,
    workspace: Path,
    receipt_path: Path,
    sidecar_path: Path,
    offline_verification_path: Path,
    same_host_verification_path: Path,
    sealed_archive_path: Path,
    sealed_manifest_path: Path,
    output: Path,
    _verify: VerifierCallable | None = None,
    _source_policy: SourcePolicy | None = None,
) -> dict[str, object]:
    """Authenticate a pre-existing core seal and exclusively publish closure."""

    root = _workspace_root(workspace, injected_verifier=_verify is not None)
    expected_output = root / CLOSURE_RELATIVE_PATH
    if output.resolve(strict=False) != expected_output:
        raise ClosureBuildError(
            "closure output is not the exact workspace provenance path"
        )
    _validate_seal_paths(
        seal_root=sealed_archive_path.parent,
        archive=sealed_archive_path,
        manifest=sealed_manifest_path,
    )
    if _path_lexists(CORE_SEAL_STAGING_ROOT):
        raise ClosureBuildError("core-seal staging residue forbids closure")
    authenticated = _authenticate_evidence(
        workspace_root=root,
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        offline_verification_path=offline_verification_path,
        same_host_verification_path=same_host_verification_path,
        _verify=_verify,
        _source_policy=_source_policy,
    )
    initial = _core_seal_inventory(CAMPAIGN_ROOT, authenticated.input_sources)
    _require_authenticated_inventory_binding(
        authenticated,
        initial,
        context="close initial inventory",
    )
    _validate_complete_seal_namespace(
        sealed_archive_path.parent,
        sealed_archive_path,
        sealed_manifest_path,
    )
    initial_validation = _core_seal_validation(
        archive_path=sealed_archive_path,
        manifest_path=sealed_manifest_path,
        members=initial.members,
    )
    binding = initial_validation.binding
    after_reconstruction = _core_seal_inventory(
        CAMPAIGN_ROOT,
        authenticated.input_sources,
    )
    _require_authenticated_inventory_binding(
        authenticated,
        after_reconstruction,
        context="close post-reconstruction",
    )
    _require_inventory_continuity(
        initial,
        after_reconstruction,
        context="close post-reconstruction",
    )
    _validate_complete_seal_namespace(
        sealed_archive_path.parent,
        sealed_archive_path,
        sealed_manifest_path,
    )
    payload, record = assemble_closure_bytes(
        authenticated.receipt_payload,
        authenticated.sidecar_payload,
        authenticated.claim_payload,
        authenticated.offline_verification_payload,
        authenticated.same_host_verification_payload,
        offline_replay_payload=authenticated.offline_replay_payload,
        same_host_replay_payload=authenticated.same_host_replay_payload,
        source_policy=authenticated.source_policy,
        core_seal=binding,
    )
    staged_closure = _stage_payload_no_replace(output, payload)
    try:
        _require_staged_publication_continuity(staged_closure, payload)
        final_inventory = _core_seal_inventory(
            CAMPAIGN_ROOT,
            authenticated.input_sources,
        )
        _require_authenticated_inventory_binding(
            authenticated,
            final_inventory,
            context="close pre-publication",
        )
        _require_inventory_continuity(
            initial,
            final_inventory,
            context="close pre-publication",
        )
        _validate_complete_seal_namespace(
            sealed_archive_path.parent,
            sealed_archive_path,
            sealed_manifest_path,
        )
        final_validation = _core_seal_validation(
            archive_path=sealed_archive_path,
            manifest_path=sealed_manifest_path,
            members=final_inventory.members,
        )
        final_binding = final_validation.binding
        if final_validation != initial_validation or final_binding != binding:
            raise ClosureBuildError(
                "core-seal identity or binding changed before closure"
            )
        _require_cheap_inventory_continuity(
            final_inventory,
            campaign_root=CAMPAIGN_ROOT,
            input_sources=authenticated.input_sources,
            context="close final census",
        )
        _require_seal_path_continuity(
            final_validation,
            archive_path=sealed_archive_path,
            manifest_path=sealed_manifest_path,
            context="close pre-publication",
        )
        _validate_complete_seal_namespace(
            sealed_archive_path.parent,
            sealed_archive_path,
            sealed_manifest_path,
            expected_validation=final_validation,
        )
        _require_staged_publication_fingerprint(staged_closure)
        if _path_lexists(CORE_SEAL_STAGING_ROOT):
            raise ClosureBuildError("core-seal staging residue forbids closure")
        _publish_staged_no_replace(staged_closure, output, payload)
    finally:
        _discard_staged_publication(staged_closure)
    outcome = record["outcome"]
    assert isinstance(outcome, dict)
    source = record["source_custody"]
    commit = source["commit"] if isinstance(source, dict) else None
    tree = source["tree"] if isinstance(source, dict) else None
    return {
        "advances_to_f0": record["advances_to_f0"],
        "closure_sha256": hashlib.sha256(payload).hexdigest(),
        "commit": commit,
        "core_seal_archive_sha256": binding.archive_sha256,
        "core_seal_manifest_sha256": binding.manifest_sha256,
        "mode": "close",
        "outcome_class": outcome["class"],
        "output": str(output),
        "runtime_eligible": False,
        "size_bytes": len(payload),
        "status": "built",
        "target_compile_established": outcome["target_compile_established"],
        "tree": tree,
    }

def _add_evidence_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--sidecar", required=True, type=Path)
    parser.add_argument("--offline-verification", required=True, type=Path)
    parser.add_argument("--same-host-verification", required=True, type=Path)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Authenticate D0R4 target-compile evidence, seal the exact "
            "pre-closure campaign, or consume that seal to publish closure."
        )
    )
    modes = parser.add_subparsers(dest="mode", required=True)
    seal = modes.add_parser(
        "seal-core",
        help="create one fresh deterministic pre-closure core evidence seal",
    )
    _add_evidence_arguments(seal)
    seal.add_argument("--seal-root", required=True, type=Path)
    seal.add_argument("--archive", required=True, type=Path)
    seal.add_argument("--manifest", required=True, type=Path)

    close = modes.add_parser(
        "close",
        help="authenticate one complete pre-existing core seal and close",
    )
    _add_evidence_arguments(close)
    close.add_argument("--sealed-archive", required=True, type=Path)
    close.add_argument("--sealed-manifest", required=True, type=Path)
    close.add_argument("--output", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        if arguments.mode == "seal-core":
            result = seal_core_evidence(
                workspace=arguments.workspace,
                receipt_path=arguments.receipt,
                sidecar_path=arguments.sidecar,
                offline_verification_path=arguments.offline_verification,
                same_host_verification_path=arguments.same_host_verification,
                seal_root=arguments.seal_root,
                archive=arguments.archive,
                manifest=arguments.manifest,
            )
        elif arguments.mode == "close":
            result = build_closure_record(
                workspace=arguments.workspace,
                receipt_path=arguments.receipt,
                sidecar_path=arguments.sidecar,
                offline_verification_path=arguments.offline_verification,
                same_host_verification_path=arguments.same_host_verification,
                sealed_archive_path=arguments.sealed_archive,
                sealed_manifest_path=arguments.sealed_manifest,
                output=arguments.output,
            )
        else:  # pragma: no cover - argparse enforces the closed mode set
            raise ClosureBuildError("unknown closure mode")
    except (ClosureBuildError, OSError, ValueError) as error:
        message = " ".join(str(error).split())[:512]
        print(f"D0R4 target-compile closure rejected: {message}", file=sys.stderr)
        return 2
    print(canonical_json_bytes(result).decode("ascii"))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
