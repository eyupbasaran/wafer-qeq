#!/usr/bin/env python3
"""Read-only, fail-closed audit of the Experiment 017 Git staging allowlist.

This program does not stage files, modify the index, create Git objects, write
receipts, contact a remote, or otherwise authorize a commit.  It authenticates
the fixed G0 control files, the exact working-tree bytes they describe, and,
when explicitly requested, an already-populated Git index.

The command-line interface always requires an approved owner review.  Tests
and prospective control-file builders may import :func:`audit` with
``require_approved=False`` to validate an ``owner-review-pending`` packet
without turning that packet into production authority.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Final, Mapping, Sequence


ROOT: Final = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


SCHEMA_VERSION: Final = 1
AUDIT_SCHEMA: Final = "waferqeq.git-staging-allowlist-audit"
POLICY_SCHEMA: Final = "waferqeq.git-staging-allowlist-policy"
CLOSURE_SCHEMA: Final = "waferqeq.required-source-closures"
CLOSURE_AUTHORITY_SHA256_SCOPE: Final = (
    "sha256-of-canonical-required-source-closure-body-without-authority-sha256-v1"
)
SOURCE_BOUNDARY_SCHEMA: Final = (
    "waferqeq.experiment017-source-release-boundary-verification"
)
SOURCE_BOUNDARY_RELEASE_SCOPE: Final = "whole-repository-source-only"
SOURCE_INVENTORY_SCHEMA: Final = "waferqeq.experiment017-g0-source-inventory"
SOURCE_INVENTORY_SHA256_SCOPE: Final = (
    "sha256-of-exact-canonical-g0-source-inventory-bytes-v1"
)
RUNNER_PLAN_SHA256_SCOPE: Final = (
    "sha256-of-exact-canonical-causal-runner-plan-bytes-v2"
)
SOURCE_BOUNDARY_CLAIM: Final = (
    "technical-source-boundary-verification-only;"
    "not-a-legal-clearance-owner-release-decision-or-scientific-result"
)
MANDATORY_PROTOCOL_BUILDER_PATH: Final = (
    "tools/build_experiment017_primary_sham_causal_followup_protocol_v2.py"
)
MANDATORY_HISTORICAL_PRESERVATION_PATHS: Final = (
    "tests/test_experiment017_causal_execution_package_v1.py",
    "tools/verify_experiment017_causal_execution_package_v1.py",
)
MANDATORY_CUSTODY_TOOL_PATHS: Final = (
    "tools/audit_git_staging_allowlist_v1.py",
    "tools/build_experiment017_g0_source_controls_v1.py",
    "tools/verify_experiment017_source_release_boundary_v1.py",
)
MANDATORY_CUSTODY_TEST_PATHS: Final = (
    "tests/test_experiment017_g0_source_controls_v1.py",
    "tests/test_experiment017_source_release_boundary_v1.py",
    "tests/test_git_staging_allowlist_v1.py",
)
MANDATORY_PACKAGE_MARKER_PATHS: Final = ("tests/__init__.py", "tools/__init__.py")
MANDATORY_RUNNER_PLAN_PATH: Final = (
    "provenance/g0/experiment017-causal-runner-plan-v2-linux.json"
)
MANDATORY_VALIDATION_LOCK_PATH: Final = "requirements/linux-py311-dev-formal.txt"
MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS: Final[Mapping[str, frozenset[str]]] = {
    ".gitattributes": frozenset({"source-custody-support"}),
    MANDATORY_PROTOCOL_BUILDER_PATH: frozenset(
        {"source-custody-support", "source-custody-tool"}
    ),
    MANDATORY_RUNNER_PLAN_PATH: frozenset({"source-custody-evidence"}),
    MANDATORY_VALIDATION_LOCK_PATH: frozenset({"build-metadata"}),
    **{
        path: frozenset({"source-custody-tool"})
        for path in (
            *MANDATORY_CUSTODY_TOOL_PATHS,
            MANDATORY_HISTORICAL_PRESERVATION_PATHS[1],
        )
    },
    **{
        path: frozenset({"source-custody-test"})
        for path in (
            *MANDATORY_CUSTODY_TEST_PATHS,
            MANDATORY_HISTORICAL_PRESERVATION_PATHS[0],
        )
    },
    **{
        path: frozenset({"source-custody-support"})
        for path in MANDATORY_PACKAGE_MARKER_PATHS
    },
}
MANDATORY_BOUNDARY_SUPPORT_PATHS: Final = tuple(
    sorted(
        MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS,
        key=lambda item: item.encode("utf-8"),
    )
)
MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT: Final = 86
MINIMUM_BOUNDARY_FILE_COUNT: Final = 85 + len(MANDATORY_BOUNDARY_SUPPORT_PATHS)

ALLOWLIST_PATH: Final = "provenance/g0/experiment017-source-staging-allowlist-v1.txt"
POLICY_PATH: Final = "provenance/g0/experiment017-source-staging-policy-v1.json"
CLOSURE_MANIFEST_PATH: Final = "provenance/g0/experiment017-required-closures-v1.json"
CUSTODY_V2_RECEIPT_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_v2.json"
)
CUSTODY_V2_RECEIPT_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-seal"
)
CUSTODY_V2_RECEIPT_STATUS: Final = "outcome-free-causal-execution-package-sealed"
CUSTODY_V2_RECEIPT_RECORD_SHA256_SCOPE: Final = (
    "sha256-of-canonical-ascii-json-of-record-field-v1"
)

CONTROL_PATHS: Final = frozenset({ALLOWLIST_PATH, POLICY_PATH, CLOSURE_MANIFEST_PATH})
REQUIRED_ALLOWLIST_PATHS: Final = CONTROL_PATHS | frozenset({".gitattributes"})

# This constant is part of the public safety contract.  Every Git invocation
# goes through _run_git, which accepts only these read-only builtins.
READ_ONLY_GIT_SUBCOMMANDS: Final = frozenset(
    {
        "check-attr",
        "check-ignore",
        "hash-object",
        "ls-files",
        "ls-tree",
        "rev-list",
        "rev-parse",
    }
)

_ATTRIBUTE_POLICY: Final = {
    "eol": "unspecified",
    "filter": "unspecified",
    "ident": "unspecified",
    "text": "unset",
    "working-tree-encoding": "unspecified",
}
_ATTRIBUTE_NAMES: Final = tuple(sorted(_ATTRIBUTE_POLICY))
_GIT_MODES: Final = frozenset({"100644", "100755"})
_OBJECT_FORMAT_LENGTHS: Final = {"sha1": 40, "sha256": 64}
_PROHIBITION_KINDS: Final = frozenset(
    {"basename", "component", "exact", "prefix", "suffix"}
)
BUILT_IN_PROHIBITED_EXACT_PATHS: Final = frozenset(
    {
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_execution_package_external_anchor_v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_execution_package_external_anchor_v2.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_followup_protocol_v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "hardware_contract_closure_plan_v1.json"
        ),
        ("docs/hardware/experiment017_simulator_to_wse3_ladder_2026-07-27.md"),
        (
            "docs/paper/"
            "experiment017_primary_sham_causal_followup_roadmap_v1_2026-07-27.md"
        ),
        (
            "experiments/009_exact_schedule_oracle/evidence/"
            "m4-fixed-tree-19/controller.json"
        ),
        "tools/build_experiment017_primary_sham_causal_followup_protocol_v1.py",
        "tools/verify_experiment017_primary_sham_causal_followup_protocol_v1.py",
    }
)
BUILT_IN_PROHIBITED_PREFIXES: Final = (
    "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/",
)
BUILT_IN_PROHIBITED_BASENAMES: Final = frozenset(
    {
        ".env",
        ".netrc",
        ".npmrc",
        ".pypirc",
        "client_secret.json",
        "credentials.json",
        "id_ed25519",
        "id_rsa",
    }
)
BUILT_IN_PROHIBITED_COMPONENTS: Final = frozenset({".aws", ".ssh"})
BUILT_IN_PROHIBITED_SUFFIXES: Final = (
    ".jks",
    ".key",
    ".kdbx",
    ".p12",
    ".pem",
    ".pfx",
)
_POLICY_STATUSES: Final = frozenset({"approved", "owner-review-pending"})
_PENDING_DECISIONS: Final = frozenset({"owner-review-pending", "pending"})

_MAX_ALLOWLIST_BYTES: Final = 2 * 1024 * 1024
_MAX_JSON_BYTES: Final = 16 * 1024 * 1024
_MAX_FILE_BYTES: Final = 512 * 1024 * 1024
_MAX_TOTAL_BYTES: Final = 2 * 1024 * 1024 * 1024
_MAX_ENTRIES: Final = 100_000
_MAX_JSON_DEPTH: Final = 64
_MAX_JSON_NODES: Final = 1_000_000
_MAX_INTEGER_DIGITS: Final = 20
_MAX_PATH_BYTES: Final = 4096
_MAX_GIT_OUTPUT_BYTES: Final = 64 * 1024 * 1024
_MAX_GIT_ERROR_BYTES: Final = 4096

_SHA256_RE: Final = re.compile(r"[0-9a-f]{64}\Z")
_SLUG_RE: Final = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
_REPOSITORY_TARGET_RE: Final = re.compile(
    r"(?:https://github\.com/)?"
    r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/"
    r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}(?:\.git)?\Z"
)
_GIT_OID_RE: Final = re.compile(r"[0-9a-f]+\Z")
_CONTROL_CHARACTER_RE: Final = re.compile(r"[\x00-\x1f\x7f]")
_WINDOWS_FORBIDDEN_RE: Final = re.compile(r'[:*?"<>|]')
_WINDOWS_RESERVED: Final = frozenset(
    {
        "aux",
        "clock$",
        "con",
        "nul",
        "prn",
        *(f"com{number}" for number in range(1, 10)),
        *(f"lpt{number}" for number in range(1, 10)),
    }
)
_EXACT_PLACEHOLDERS: Final = frozenset(
    {
        "",
        "anonymous",
        "none",
        "null",
        "owner-review-pending",
        "pending",
        "placeholder",
        "tbd",
        "todo",
        "unknown",
        "unset",
    }
)

_POLICY_KEYS: Final = frozenset(
    {
        "allowlist",
        "classifications",
        "prohibited",
        "required_closure_manifests",
        "required_closures",
        "review",
        "schema",
        "source_release_boundary",
        "status",
        "version",
    }
)
_ALLOWLIST_BINDING_KEYS: Final = frozenset({"entry_count", "path", "sha256"})
_SOURCE_BOUNDARY_KEYS: Final = frozenset(
    {
        "claim_boundary",
        "classification_counts",
        "file_count",
        "functional_file_count",
        "inventory_sha256",
        "inventory_sha256_scope",
        "legal_clearance_claimed",
        "mandatory_support_paths",
        "minimum_boundary_file_count",
        "minimum_scientific_dependency_file_count",
        "protocol_builder_is_nonfunctional_support",
        "public_release_policy_satisfied",
        "release_scope",
        "runner_plan_sha256",
        "runner_plan_sha256_scope",
        "schema",
        "status",
        "support_file_count",
        "version",
        "visibility",
    }
)
_REVIEW_KEYS: Final = frozenset(
    {"decision", "reviewed_at_utc", "reviewer_identity", "target"}
)
_CLASSIFICATION_KEYS: Final = frozenset({"id", "members"})
_CLASSIFICATION_MEMBER_KEYS: Final = frozenset({"git_mode", "path"})
_MANIFEST_BINDING_KEYS: Final = frozenset({"path", "sha256"})
_REQUIRED_CLOSURE_KEYS: Final = frozenset({"authority_sha256", "file_count", "id"})
_PROHIBITED_KEYS: Final = frozenset({"category_ids", "path_rules"})
_PATH_RULE_KEYS: Final = frozenset({"id", "kind", "value"})
_CLOSURE_MANIFEST_KEYS: Final = frozenset({"closures", "schema", "version"})
_CLOSURE_KEYS: Final = frozenset(
    {
        "authority_sha256",
        "authority_sha256_scope",
        "file_count",
        "id",
        "member_inventory_sha256",
        "members",
    }
)
_CLOSURE_MEMBER_KEYS: Final = frozenset(
    {"byte_count", "git_mode", "ordinal", "path", "role", "sha256"}
)


class AuditError(ValueError):
    """Raised when any staging-custody invariant fails closed."""


@dataclass(frozen=True)
class _Snapshot:
    relative_path: str
    absolute_path: Path
    raw: bytes
    sha256: str
    stat_signature: tuple[int, int, int, int, int, int]


def _canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise AuditError("value is not canonical ASCII JSON compatible") from error


def _sha256_bytes(raw: bytes) -> str:
    if type(raw) is not bytes:
        raise TypeError("raw must be exactly bytes")
    return hashlib.sha256(raw).hexdigest()


def _require_sha256(value: object, *, context: str) -> str:
    if type(value) is not str or _SHA256_RE.fullmatch(value) is None:
        raise AuditError(f"{context} must be a lowercase SHA-256 digest")
    return value


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise AuditError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _bounded_integer(token: str) -> int:
    if len(token.lstrip("-")) > _MAX_INTEGER_DIGITS:
        raise AuditError("JSON integer exceeds the digit limit")
    return int(token)


def _reject_float(token: str) -> None:
    raise AuditError(f"floating-point JSON is forbidden: {token}")


def _reject_constant(token: str) -> None:
    raise AuditError(f"non-finite JSON constant is forbidden: {token}")


def _assert_json_budget(value: object) -> None:
    pending = [(value, 0)]
    visited = 0
    while pending:
        current, depth = pending.pop()
        visited += 1
        if visited > _MAX_JSON_NODES:
            raise AuditError("JSON exceeds the node budget")
        if depth > _MAX_JSON_DEPTH:
            raise AuditError("JSON exceeds the depth budget")
        if type(current) is dict:
            pending.extend((item, depth + 1) for item in current.values())
        elif type(current) is list:
            pending.extend((item, depth + 1) for item in current)


def _require_exact_keys(
    value: object,
    expected: frozenset[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict:
        raise AuditError(f"{context} must be exactly an object")
    observed = frozenset(value)
    if observed != expected:
        raise AuditError(
            f"{context} key set changed; "
            f"missing={sorted(expected - observed)!r}, "
            f"unexpected={sorted(observed - expected)!r}"
        )
    return value


def _require_list(value: object, *, context: str) -> list[Any]:
    if type(value) is not list:
        raise AuditError(f"{context} must be exactly an array")
    return value


def _require_positive_integer(value: object, *, context: str) -> int:
    if type(value) is not int or value < 1:
        raise AuditError(f"{context} must be a positive integer")
    return value


def _require_nonnegative_integer(value: object, *, context: str) -> int:
    if type(value) is not int or value < 0:
        raise AuditError(f"{context} must be a nonnegative integer")
    return value


def _require_slug(value: object, *, context: str) -> str:
    if type(value) is not str or _SLUG_RE.fullmatch(value) is None:
        raise AuditError(f"{context} must be a lowercase hyphenated identifier")
    return value


def _require_plain_string(
    value: object,
    *,
    context: str,
    maximum_length: int = 512,
) -> str:
    if (
        type(value) is not str
        or not value
        or len(value) > maximum_length
        or unicodedata.normalize("NFC", value) != value
        or _CONTROL_CHARACTER_RE.search(value) is not None
    ):
        raise AuditError(f"{context} must be a nonempty canonical plain string")
    return value


def _is_placeholder(value: str) -> bool:
    normalized = value.strip().casefold()
    return (
        normalized in _EXACT_PLACEHOLDERS
        or "placeholder" in normalized
        or "review-pending" in normalized
        or normalized.startswith(("replace-", "replace_", "<", "["))
        or normalized.endswith((">", "]"))
    )


def _require_approved_timestamp(value: object) -> str:
    if type(value) is not str:
        raise AuditError("review.reviewed_at_utc must be a UTC timestamp")
    try:
        parsed = dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise AuditError(
            "review.reviewed_at_utc must use YYYY-MM-DDTHH:MM:SSZ"
        ) from error
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        raise AuditError("review.reviewed_at_utc is not canonical")
    return value


def _canonical_relative_path(value: object, *, context: str) -> str:
    if type(value) is not str:
        raise AuditError(f"{context} must be exactly a string")
    if (
        not value
        or len(value.encode("utf-8")) > _MAX_PATH_BYTES
        or unicodedata.normalize("NFC", value) != value
        or _CONTROL_CHARACTER_RE.search(value) is not None
        or "\\" in value
        or value.startswith("/")
        or value.endswith("/")
        or "//" in value
        or _WINDOWS_FORBIDDEN_RE.search(value) is not None
    ):
        raise AuditError(f"{context} is not a canonical portable path: {value!r}")
    pure = PurePosixPath(value)
    parts = pure.parts
    if (
        not parts
        or pure.is_absolute()
        or pure.as_posix() != value
        or any(part in {"", ".", ".."} for part in parts)
    ):
        raise AuditError(
            f"{context} path is not canonical repository-relative: {value!r}"
        )
    for part in parts:
        stem = part.split(".", 1)[0].casefold()
        if (
            part.endswith((" ", "."))
            or part.casefold() == ".git"
            or stem in _WINDOWS_RESERVED
        ):
            raise AuditError(
                f"{context} has a nonportable or reserved component: {value!r}"
            )
    return value


def _path_at_root(repository: Path, relative_path: str) -> Path:
    return repository.joinpath(*PurePosixPath(relative_path).parts)


def _stat_signature(metadata: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_size,
        metadata.st_mtime_ns,
        getattr(metadata, "st_ctime_ns", 0),
    )


def _is_reparse_point(metadata: os.stat_result) -> bool:
    flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(getattr(metadata, "st_file_attributes", 0) & flag)


def _require_unlinked_components(repository: Path, candidate: Path) -> None:
    relative = candidate.relative_to(repository)
    current = repository
    for component in relative.parts:
        current = current / component
        try:
            metadata = os.lstat(current)
        except OSError as error:
            raise AuditError(
                f"allowlisted path is inaccessible: {candidate}"
            ) from error
        if stat.S_ISLNK(metadata.st_mode) or _is_reparse_point(metadata):
            raise AuditError(
                f"allowlisted path traverses a symlink or reparse point: {candidate}"
            )


def _require_exact_disk_spelling(repository: Path, relative_path: str) -> None:
    if os.name != "nt":
        return
    current = repository
    for component in PurePosixPath(relative_path).parts:
        try:
            names = {entry.name for entry in current.iterdir()}
        except OSError as error:
            raise AuditError(
                f"cannot inspect path spelling under: {current}"
            ) from error
        if component not in names:
            raise AuditError(
                f"allowlisted path casing differs from disk: {relative_path!r}"
            )
        current = current / component


def _snapshot_regular_file(
    repository: Path,
    relative_path: str,
    *,
    byte_limit: int = _MAX_FILE_BYTES,
) -> _Snapshot:
    candidate = _path_at_root(repository, relative_path)
    _require_unlinked_components(repository, candidate)
    _require_exact_disk_spelling(repository, relative_path)
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(repository)
        metadata = os.lstat(candidate)
    except (OSError, ValueError) as error:
        raise AuditError(
            f"allowlisted path is absent or escapes the repository: {relative_path!r}"
        ) from error
    if (
        not stat.S_ISREG(metadata.st_mode)
        or stat.S_ISLNK(metadata.st_mode)
        or _is_reparse_point(metadata)
    ):
        raise AuditError(
            f"allowlisted path is not a regular nonsymlink file: {relative_path!r}"
        )
    if metadata.st_size > byte_limit:
        raise AuditError(f"allowlisted file exceeds its byte limit: {relative_path!r}")
    try:
        raw = _read_regular_bytes(candidate)
    except OSError as error:
        raise AuditError(
            f"allowlisted file cannot be read: {relative_path!r}"
        ) from error
    if len(raw) != metadata.st_size:
        raise AuditError(
            f"allowlisted file changed while being read: {relative_path!r}"
        )
    try:
        after = os.lstat(candidate)
    except OSError as error:
        raise AuditError(
            f"allowlisted file vanished while read: {relative_path!r}"
        ) from error
    if _stat_signature(after) != _stat_signature(metadata):
        raise AuditError(
            f"allowlisted file changed while being read: {relative_path!r}"
        )
    return _Snapshot(
        relative_path=relative_path,
        absolute_path=candidate,
        raw=raw,
        sha256=_sha256_bytes(raw),
        stat_signature=_stat_signature(metadata),
    )


def _read_regular_bytes(path: Path) -> bytes:
    """Read bytes without exposing any filesystem write surface."""

    return path.read_bytes()


def _parse_allowlist(raw: bytes) -> list[str]:
    if not raw or len(raw) > _MAX_ALLOWLIST_BYTES:
        raise AuditError("allowlist is empty or exceeds its byte limit")
    if raw.startswith(b"\xef\xbb\xbf") or b"\r" in raw:
        raise AuditError("allowlist must be UTF-8 without BOM or CR bytes")
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        raise AuditError("allowlist must end in exactly one LF")
    try:
        lines = raw[:-1].decode("utf-8").split("\n")
    except UnicodeDecodeError as error:
        raise AuditError("allowlist is not strict UTF-8") from error
    if not lines or len(lines) > _MAX_ENTRIES or any(not line for line in lines):
        raise AuditError("allowlist has an invalid entry count or blank entry")
    paths = [
        _canonical_relative_path(line, context=f"allowlist line {index}")
        for index, line in enumerate(lines, start=1)
    ]
    if paths != sorted(paths, key=lambda item: item.encode("utf-8")):
        raise AuditError("allowlist paths are not in canonical UTF-8 byte order")
    if len(paths) != len(set(paths)):
        raise AuditError("allowlist paths are not unique")
    folded: dict[str, str] = {}
    for path in paths:
        key = path.casefold()
        if key in folded:
            raise AuditError(
                f"allowlist contains a case-insensitive collision: "
                f"{folded[key]!r}, {path!r}"
            )
        folded[key] = path
    missing_controls = sorted(REQUIRED_ALLOWLIST_PATHS - set(paths))
    if missing_controls:
        raise AuditError(
            f"allowlist omits required control paths: {missing_controls!r}"
        )
    for path in paths:
        folded_path = path.casefold()
        folded_parts = tuple(part.casefold() for part in PurePosixPath(path).parts)
        basename = folded_parts[-1]
        if (
            folded_path in BUILT_IN_PROHIBITED_EXACT_PATHS
            or folded_path.startswith(BUILT_IN_PROHIBITED_PREFIXES)
            or basename in BUILT_IN_PROHIBITED_BASENAMES
            or basename.startswith(
                (".env.", "client_secret_", "id_ed25519.", "id_rsa.")
            )
            or ("service-account" in basename and basename.endswith(".json"))
            or any(part in BUILT_IN_PROHIBITED_COMPONENTS for part in folded_parts)
            or folded_path.endswith(BUILT_IN_PROHIBITED_SUFFIXES)
        ):
            raise AuditError(
                "allowlist contains a non-overridable sensitive or "
                f"hash-cycle path: {path!r}"
            )
    return paths


def _parse_canonical_json(raw: bytes, *, context: str) -> dict[str, Any]:
    if not raw or len(raw) > _MAX_JSON_BYTES:
        raise AuditError(f"{context} is empty or exceeds its byte limit")
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        raise AuditError(f"{context} must end in exactly one LF")
    try:
        text = raw[:-1].decode("ascii")
    except UnicodeDecodeError as error:
        raise AuditError(f"{context} is not canonical ASCII JSON") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
            parse_int=_bounded_integer,
        )
    except AuditError:
        raise
    except json.JSONDecodeError as error:
        raise AuditError(f"{context} is invalid JSON: {error}") from error
    _assert_json_budget(value)
    if type(value) is not dict:
        raise AuditError(f"{context} must contain exactly one JSON object")
    if _canonical_json_bytes(value) + b"\n" != raw:
        raise AuditError(f"{context} is not exact canonical ASCII JSON plus LF")
    return value


def _validate_custody_v2_receipt(raw: bytes) -> str:
    envelope = _parse_canonical_json(
        raw,
        context="custody-v2 package receipt",
    )
    if set(envelope) != {
        "record",
        "record_sha256",
        "record_sha256_scope",
    }:
        raise AuditError("custody-v2 package receipt envelope keys changed")
    record = envelope["record"]
    if type(record) is not dict:
        raise AuditError("custody-v2 package receipt record must be an object")
    retained_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="custody-v2 package receipt record_sha256",
    )
    if envelope[
        "record_sha256_scope"
    ] != CUSTODY_V2_RECEIPT_RECORD_SHA256_SCOPE or retained_sha256 != _sha256_bytes(
        _canonical_json_bytes(record)
    ):
        raise AuditError("custody-v2 package receipt canonical self-hash changed")
    if record.get("schema") != CUSTODY_V2_RECEIPT_SCHEMA:
        raise AuditError("custody-v2 package receipt schema changed")
    if type(record.get("version")) is not int or record["version"] != 2:
        raise AuditError("custody-v2 package receipt version must be exact int 2")
    if record.get("status") != CUSTODY_V2_RECEIPT_STATUS:
        raise AuditError("custody-v2 package receipt status changed")
    return retained_sha256


def _run_git(
    repository: Path,
    subcommand: str,
    arguments: Sequence[str] = (),
    *,
    input_bytes: bytes | None = None,
    accepted_returncodes: frozenset[int] = frozenset({0}),
) -> subprocess.CompletedProcess[bytes]:
    if subcommand not in READ_ONLY_GIT_SUBCOMMANDS:
        raise AuditError(f"Git subcommand is not read-only allowlisted: {subcommand!r}")
    if subcommand == "hash-object" and any(
        argument in {"-w", "--write"} for argument in arguments
    ):
        raise AuditError("write-enabled git hash-object is forbidden")
    if (
        type(arguments) not in {tuple, list}
        or any(
            type(argument) is not str or "\x00" in argument for argument in arguments
        )
        or type(accepted_returncodes) is not frozenset
        or not accepted_returncodes
    ):
        raise AuditError("invalid internal Git invocation")
    environment = {
        key: value
        for key, value in os.environ.items()
        if key
        in {
            "COMSPEC",
            "HOME",
            "HOMEDRIVE",
            "HOMEPATH",
            "PATH",
            "PATHEXT",
            "SYSTEMROOT",
            "TEMP",
            "TMP",
            "TMPDIR",
            "WINDIR",
        }
    }
    environment.update(
        {
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_PAGER": "cat",
            "GIT_TERMINAL_PROMPT": "0",
            "LC_ALL": "C",
            "PAGER": "cat",
        }
    )
    command = [
        "git",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.quotepath=false",
        "-c",
        "core.untrackedCache=false",
        "-C",
        os.fspath(repository),
        subcommand,
        *arguments,
    ]
    try:
        completed = subprocess.run(
            command,
            check=False,
            env=environment,
            input=input_bytes,
            stderr=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
    except OSError as error:
        raise AuditError(
            f"cannot execute read-only Git command: {subcommand}"
        ) from error
    if len(completed.stdout) > _MAX_GIT_OUTPUT_BYTES:
        raise AuditError(f"read-only Git output exceeds limit: {subcommand}")
    if completed.returncode not in accepted_returncodes:
        detail = completed.stderr[:_MAX_GIT_ERROR_BYTES].decode(
            "utf-8", errors="replace"
        )
        raise AuditError(
            f"read-only Git command failed ({subcommand}, "
            f"exit {completed.returncode}): {detail.strip()}"
        )
    return completed


def _repository_root(repository: Path) -> tuple[Path, str]:
    try:
        supplied = repository.resolve(strict=True)
    except OSError as error:
        raise AuditError("repository path does not exist") from error
    if not supplied.is_dir() or supplied.is_symlink():
        raise AuditError("repository path must be a nonsymlink directory")
    inside = _run_git(supplied, "rev-parse", ("--is-inside-work-tree",)).stdout
    if inside != b"true\n":
        raise AuditError("repository is not a Git working tree")
    raw_top = _run_git(supplied, "rev-parse", ("--show-toplevel",)).stdout
    if not raw_top.endswith(b"\n") or raw_top.count(b"\n") != 1:
        raise AuditError("Git returned a malformed top-level path")
    try:
        top = Path(raw_top[:-1].decode("utf-8")).resolve(strict=True)
    except (OSError, UnicodeDecodeError) as error:
        raise AuditError("Git top-level path is invalid") from error
    try:
        same = os.path.samefile(supplied, top)
    except OSError as error:
        raise AuditError("cannot compare repository identities") from error
    if not same:
        raise AuditError("repository argument must be the Git top-level directory")
    raw_format = _run_git(top, "rev-parse", ("--show-object-format",)).stdout
    try:
        object_format = raw_format.decode("ascii").rstrip("\n")
    except UnicodeDecodeError as error:
        raise AuditError("Git object format is malformed") from error
    if (
        raw_format != object_format.encode("ascii") + b"\n"
        or object_format not in _OBJECT_FORMAT_LENGTHS
    ):
        raise AuditError(f"unsupported Git object format: {object_format!r}")
    return top, object_format


def _validate_review(
    status: object,
    review_value: object,
    *,
    require_approved: bool,
) -> dict[str, str | None]:
    if type(status) is not str or status not in _POLICY_STATUSES:
        raise AuditError("policy.status is not an allowed lifecycle state")
    review = _require_exact_keys(review_value, _REVIEW_KEYS, context="review")
    decision = review["decision"]
    target = _require_plain_string(review["target"], context="review.target")
    reviewer = review["reviewer_identity"]
    reviewed_at = review["reviewed_at_utc"]
    if status == "approved":
        if decision != "approved":
            raise AuditError("approved policy requires review.decision='approved'")
        reviewer = _require_plain_string(reviewer, context="review.reviewer_identity")
        if _is_placeholder(reviewer) or _is_placeholder(target):
            raise AuditError(
                "approved review contains a placeholder identity or target"
            )
        reviewed_at = _require_approved_timestamp(reviewed_at)
    else:
        if decision not in _PENDING_DECISIONS:
            raise AuditError("pending policy has an inconsistent review decision")
        if reviewer is not None and type(reviewer) is not str:
            raise AuditError("pending reviewer_identity must be a string or null")
        if reviewed_at is not None and type(reviewed_at) is not str:
            raise AuditError("pending reviewed_at_utc must be a string or null")
    if require_approved and status != "approved":
        raise AuditError("production audit requires an owner-approved policy")
    return {
        "decision": decision,
        "reviewed_at_utc": reviewed_at,
        "reviewer_identity": reviewer,
        "target": target,
    }


def _validate_classifications(
    value: object,
    *,
    allowlisted_paths: list[str],
) -> tuple[dict[str, str], list[dict[str, Any]]]:
    classifications = _require_list(value, context="classifications")
    if not classifications:
        raise AuditError("classifications must not be empty")
    ids: list[str] = []
    expected_modes: dict[str, str] = {}
    summary: list[dict[str, Any]] = []
    for index, item in enumerate(classifications):
        record = _require_exact_keys(
            item,
            _CLASSIFICATION_KEYS,
            context=f"classifications[{index}]",
        )
        identifier = _require_slug(record["id"], context=f"classifications[{index}].id")
        members = _require_list(
            record["members"], context=f"classifications[{index}].members"
        )
        if not members:
            raise AuditError(f"classification {identifier!r} has no members")
        member_paths: list[str] = []
        for member_index, member_value in enumerate(members):
            member = _require_exact_keys(
                member_value,
                _CLASSIFICATION_MEMBER_KEYS,
                context=(f"classifications[{index}].members[{member_index}]"),
            )
            path = _canonical_relative_path(
                member["path"],
                context=(f"classifications[{index}].members[{member_index}].path"),
            )
            mode = member["git_mode"]
            if type(mode) is not str or mode not in _GIT_MODES:
                raise AuditError(
                    f"classification member has unsupported Git mode: {mode!r}"
                )
            if path in expected_modes:
                raise AuditError(
                    f"classifications are not a disjoint path partition: {path!r}"
                )
            expected_modes[path] = mode
            member_paths.append(path)
        if member_paths != sorted(member_paths, key=lambda item: item.encode("utf-8")):
            raise AuditError(f"classification {identifier!r} members are not sorted")
        ids.append(identifier)
        summary.append({"entry_count": len(member_paths), "id": identifier})
    if ids != sorted(ids) or len(ids) != len(set(ids)):
        raise AuditError("classification IDs must be sorted and unique")
    if set(expected_modes) != set(allowlisted_paths):
        raise AuditError(
            "classifications are not the exact disjoint union of the allowlist"
        )
    return expected_modes, summary


def _validate_prohibited(
    value: object,
    *,
    allowlisted_paths: list[str],
) -> list[str]:
    prohibited = _require_exact_keys(value, _PROHIBITED_KEYS, context="prohibited")
    category_values = _require_list(
        prohibited["category_ids"], context="prohibited.category_ids"
    )
    categories = [
        _require_slug(item, context=f"prohibited.category_ids[{index}]")
        for index, item in enumerate(category_values)
    ]
    if categories != sorted(categories) or len(categories) != len(set(categories)):
        raise AuditError("prohibited category IDs must be sorted and unique")
    category_set = set(categories)
    rule_values = _require_list(
        prohibited["path_rules"], context="prohibited.path_rules"
    )
    normalized_rules: list[tuple[str, str, str]] = []
    for index, value_item in enumerate(rule_values):
        rule = _require_exact_keys(
            value_item,
            _PATH_RULE_KEYS,
            context=f"prohibited.path_rules[{index}]",
        )
        identifier = _require_slug(
            rule["id"], context=f"prohibited.path_rules[{index}].id"
        )
        if identifier not in category_set:
            raise AuditError(
                f"prohibited path rule uses undeclared category: {identifier!r}"
            )
        kind = rule["kind"]
        if type(kind) is not str or kind not in _PROHIBITION_KINDS:
            raise AuditError(f"unsupported prohibited path-rule kind: {kind!r}")
        raw_value = rule["value"]
        if kind == "exact":
            normalized = _canonical_relative_path(
                raw_value,
                context=f"prohibited.path_rules[{index}].value",
            )
        elif kind == "prefix":
            prefix = _require_plain_string(
                raw_value,
                context=f"prohibited.path_rules[{index}].value",
                maximum_length=_MAX_PATH_BYTES,
            )
            if prefix.endswith("/"):
                prefix = prefix[:-1]
            normalized = _canonical_relative_path(
                prefix,
                context=f"prohibited.path_rules[{index}].value",
            )
        else:
            normalized = _require_plain_string(
                raw_value,
                context=f"prohibited.path_rules[{index}].value",
                maximum_length=_MAX_PATH_BYTES,
            )
            if (
                "/" in normalized
                or "\\" in normalized
                or _WINDOWS_FORBIDDEN_RE.search(normalized) is not None
            ):
                raise AuditError(
                    f"{kind} prohibition value must be one portable component"
                )
        normalized_rules.append((identifier, kind, normalized))
    if normalized_rules != sorted(normalized_rules):
        raise AuditError("prohibited path rules must be sorted canonically")
    if len(normalized_rules) != len(set(normalized_rules)):
        raise AuditError("prohibited path rules must be unique")
    for path in allowlisted_paths:
        parts = PurePosixPath(path).parts
        basename = parts[-1]
        for identifier, kind, value_text in normalized_rules:
            matched = (
                (kind == "exact" and path == value_text)
                or (
                    kind == "prefix"
                    and (path == value_text or path.startswith(value_text + "/"))
                )
                or (kind == "suffix" and path.endswith(value_text))
                or (kind == "basename" and basename == value_text)
                or (kind == "component" and value_text in parts)
            )
            if matched:
                raise AuditError(
                    f"allowlisted path violates prohibited category "
                    f"{identifier!r}: {path!r}"
                )
    return categories


def _approved_boundary_target(
    policy_status: str,
    review: Mapping[str, str | None],
) -> tuple[str, str]:
    if policy_status == "owner-review-pending":
        return "internal", SOURCE_BOUNDARY_RELEASE_SCOPE
    target_raw = review.get("target")
    if type(target_raw) is not str:
        raise AuditError("approved source-boundary target is malformed")
    try:
        target = json.loads(
            target_raw,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
            parse_int=_bounded_integer,
        )
    except (AuditError, json.JSONDecodeError) as error:
        raise AuditError("approved source-boundary target is invalid JSON") from error
    repository = target.get("repository") if type(target) is dict else None
    if (
        type(target) is not dict
        or set(target) != {"release_scope", "repository", "visibility"}
        or _canonical_json_bytes(target).decode("ascii") != target_raw
        or type(repository) is not str
        or _is_placeholder(repository)
        or _REPOSITORY_TARGET_RE.fullmatch(repository) is None
        or "example.invalid" in repository.casefold()
        or target["visibility"] not in {"internal", "private", "public"}
        or target["release_scope"] != SOURCE_BOUNDARY_RELEASE_SCOPE
    ):
        raise AuditError("approved source-boundary target changed")
    return target["visibility"], target["release_scope"]


def _validate_source_release_boundary(
    value: object,
    *,
    policy_status: str,
    review: Mapping[str, str | None],
    classification_summary: Sequence[Mapping[str, Any]],
    allowlisted_paths: Sequence[str],
    required_closures: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    record = _require_exact_keys(
        value,
        _SOURCE_BOUNDARY_KEYS,
        context="policy.source_release_boundary",
    )
    visibility, release_scope = _approved_boundary_target(policy_status, review)
    public = visibility == "public"
    expected_status = (
        "verified-public-policy-source-candidate"
        if public
        else "verified-internal-source-candidate-not-public-clearance"
    )
    classification_counts: dict[str, int] = {}
    raw_counts = record["classification_counts"]
    if type(raw_counts) is not dict or not raw_counts:
        raise AuditError("source-boundary classification_counts must be an object")
    for identifier, count in raw_counts.items():
        classification_counts[
            _require_slug(identifier, context="source-boundary classification ID")
        ] = _require_positive_integer(
            count,
            context=f"source-boundary classification count {identifier!r}",
        )
    summary_counts = {
        str(item["id"]): int(item["entry_count"]) for item in classification_summary
    }
    if summary_counts.get("source-custody-controls") != len(CONTROL_PATHS):
        raise AuditError("control classification denominator changed")
    expected_source_counts = dict(summary_counts)
    expected_source_counts.pop("source-custody-controls")
    required_counts = {
        str(item["id"]): int(item["file_count"]) for item in required_closures
    }
    source_file_count = len(allowlisted_paths) - len(CONTROL_PATHS)
    support_count = source_file_count - 85
    if (
        record["schema"] != SOURCE_BOUNDARY_SCHEMA
        or record["version"] != SCHEMA_VERSION
        or record["release_scope"] != release_scope
        or record["visibility"] != visibility
        or record["status"] != expected_status
        or record["public_release_policy_satisfied"] is not public
        or record["legal_clearance_claimed"] is not False
        or record["claim_boundary"] != SOURCE_BOUNDARY_CLAIM
        or record["inventory_sha256_scope"] != SOURCE_INVENTORY_SHA256_SCOPE
        or record["runner_plan_sha256_scope"] != RUNNER_PLAN_SHA256_SCOPE
        or record["mandatory_support_paths"] != list(MANDATORY_BOUNDARY_SUPPORT_PATHS)
        or record["protocol_builder_is_nonfunctional_support"] is not True
        or record["minimum_scientific_dependency_file_count"]
        != MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT
        or record["minimum_boundary_file_count"] != MINIMUM_BOUNDARY_FILE_COUNT
        or record["functional_file_count"] != 85
        or record["file_count"] != source_file_count
        or record["support_file_count"] != support_count
        or source_file_count < MINIMUM_BOUNDARY_FILE_COUNT
        or classification_counts != expected_source_counts
        or sum(classification_counts.values()) != source_file_count
        or set(required_counts)
        != {
            "causal-runner-v2",
            "complete-c0-nonfunctional-support-v1",
            "phase3-v2",
            "sealed-portfolio-v1",
        }
        or required_counts.get("causal-runner-v2") != 66
        or required_counts.get("phase3-v2") != 14
        or required_counts.get("sealed-portfolio-v1") != 5
        or required_counts.get("complete-c0-nonfunctional-support-v1") != support_count
        or _require_sha256(
            record["inventory_sha256"],
            context="source-boundary inventory SHA-256",
        )
        != record["inventory_sha256"]
        or _require_sha256(
            record["runner_plan_sha256"],
            context="source-boundary runner-plan SHA-256",
        )
        != record["runner_plan_sha256"]
    ):
        raise AuditError("source_release_boundary policy record is inconsistent")
    return dict(record)


def _reconstructed_source_inventory_raw(
    policy: Mapping[str, Any],
    manifest: Mapping[str, Any],
) -> bytes:
    classifications: dict[str, str] = {}
    control_members: set[str] = set()
    for classification in policy["classifications"]:
        identifier = classification["id"]
        for member in classification["members"]:
            path = member["path"]
            classifications[path] = identifier
            if identifier == "source-custody-controls":
                control_members.add(path)
    if control_members != set(CONTROL_PATHS):
        raise AuditError("source-custody-controls is not exactly the three G0 controls")
    source_paths = set(classifications) - set(CONTROL_PATHS)
    entries: list[dict[str, Any]] = []
    observed: set[str] = set()
    support_members: set[str] = set()
    for closure in manifest["closures"]:
        identifier = closure["id"]
        functional_closure = (
            None if identifier == "complete-c0-nonfunctional-support-v1" else identifier
        )
        for member in closure["members"]:
            path = member["path"]
            classification = classifications.get(path)
            if (
                path in observed
                or path not in source_paths
                or classification is None
                or classification == "source-custody-controls"
            ):
                raise AuditError(
                    f"source inventory closure partition changed: {path!r}"
                )
            observed.add(path)
            if functional_closure is None:
                support_members.add(path)
            entries.append(
                {
                    "byte_count": member["byte_count"],
                    "classification": classification,
                    "functional_closure": functional_closure,
                    "git_mode": member["git_mode"],
                    "path": path,
                    "role": member["role"],
                    "sha256": member["sha256"],
                }
            )
    if observed != source_paths:
        raise AuditError(
            "required closures are not the exact non-control source partition"
        )
    if not set(MANDATORY_BOUNDARY_SUPPORT_PATHS).issubset(support_members):
        raise AuditError(
            "mandatory boundary support paths are not nonfunctional support"
        )
    entries.sort(key=lambda item: item["path"].encode("utf-8"))
    return (
        _canonical_json_bytes(
            {
                "entries": entries,
                "schema": SOURCE_INVENTORY_SCHEMA,
                "version": SCHEMA_VERSION,
            }
        )
        + b"\n"
    )


def _validate_canonical_inventory_policy(
    inventory_raw: bytes,
    *,
    expected_modes: Mapping[str, str],
    snapshots: Mapping[str, _Snapshot],
    visibility: str,
) -> None:
    """Apply the canonical source-boundary policy checks to one stable snapshot."""

    try:
        from tools import verify_experiment017_source_release_boundary_v1 as boundary

        entries = boundary.g0._parse_inventory(inventory_raw)
        source_snapshots = {
            entry.path: boundary.g0.FileSnapshot(
                absolute_path=snapshots[entry.path].absolute_path,
                byte_count=len(snapshots[entry.path].raw),
                git_mode=expected_modes[entry.path],
                path=entry.path,
                raw=snapshots[entry.path].raw,
                sha256=snapshots[entry.path].sha256,
                stat_signature=snapshots[entry.path].stat_signature,
            )
            for entry in entries
        }
        boundary.verify_inventory_policy_evidence(
            inventory_raw,
            entries,
            source_snapshots,
            visibility=visibility,
        )
    except (boundary.BoundaryError, boundary.g0.G0BuildError) as error:
        raise AuditError(
            f"canonical source-release policy verification failed: {error}"
        ) from error


def _validate_policy(
    policy: dict[str, Any],
    *,
    policy_raw: bytes,
    allowlist_raw: bytes,
    closure_raw: bytes,
    allowlisted_paths: list[str],
    require_approved: bool,
) -> tuple[
    dict[str, str],
    list[dict[str, Any]],
    list[dict[str, Any]],
    dict[str, str | None],
    list[str],
    dict[str, Any],
]:
    record = _require_exact_keys(policy, _POLICY_KEYS, context="policy")
    if record["schema"] != POLICY_SCHEMA or record["version"] != SCHEMA_VERSION:
        raise AuditError("policy schema or version changed")
    review = _validate_review(
        record["status"], record["review"], require_approved=require_approved
    )
    allowlist_binding = _require_exact_keys(
        record["allowlist"],
        _ALLOWLIST_BINDING_KEYS,
        context="policy.allowlist",
    )
    if (
        allowlist_binding["path"] != ALLOWLIST_PATH
        or _require_sha256(
            allowlist_binding["sha256"], context="policy.allowlist.sha256"
        )
        != _sha256_bytes(allowlist_raw)
        or _require_positive_integer(
            allowlist_binding["entry_count"],
            context="policy.allowlist.entry_count",
        )
        != len(allowlisted_paths)
    ):
        raise AuditError("policy allowlist binding does not match exact bytes")
    expected_modes, classification_summary = _validate_classifications(
        record["classifications"], allowlisted_paths=allowlisted_paths
    )
    manifest_bindings = _require_list(
        record["required_closure_manifests"],
        context="policy.required_closure_manifests",
    )
    if len(manifest_bindings) != 1:
        raise AuditError("policy must bind exactly one required-closure manifest")
    manifest_binding = _require_exact_keys(
        manifest_bindings[0],
        _MANIFEST_BINDING_KEYS,
        context="policy.required_closure_manifests[0]",
    )
    if manifest_binding["path"] != CLOSURE_MANIFEST_PATH or _require_sha256(
        manifest_binding["sha256"],
        context="policy.required_closure_manifests[0].sha256",
    ) != _sha256_bytes(closure_raw):
        raise AuditError("policy required-closure manifest binding changed")
    required_values = _require_list(
        record["required_closures"], context="policy.required_closures"
    )
    required: list[dict[str, Any]] = []
    required_ids: list[str] = []
    for index, value in enumerate(required_values):
        item = _require_exact_keys(
            value,
            _REQUIRED_CLOSURE_KEYS,
            context=f"policy.required_closures[{index}]",
        )
        identifier = _require_slug(
            item["id"], context=f"policy.required_closures[{index}].id"
        )
        required.append(
            {
                "authority_sha256": _require_sha256(
                    item["authority_sha256"],
                    context=(f"policy.required_closures[{index}].authority_sha256"),
                ),
                "file_count": _require_positive_integer(
                    item["file_count"],
                    context=f"policy.required_closures[{index}].file_count",
                ),
                "id": identifier,
            }
        )
        required_ids.append(identifier)
    if (
        not required
        or required_ids != sorted(required_ids)
        or len(required_ids) != len(set(required_ids))
    ):
        raise AuditError("required closure IDs must be nonempty, sorted, and unique")
    source_release_boundary = _validate_source_release_boundary(
        record["source_release_boundary"],
        policy_status=record["status"],
        review=review,
        classification_summary=classification_summary,
        allowlisted_paths=allowlisted_paths,
        required_closures=required,
    )
    prohibited_categories = _validate_prohibited(
        record["prohibited"], allowlisted_paths=allowlisted_paths
    )
    prohibited_classifications = sorted(
        {item["id"] for item in classification_summary}.intersection(
            prohibited_categories
        )
    )
    if prohibited_classifications:
        raise AuditError(
            "classifications use prohibited category IDs: "
            f"{prohibited_classifications!r}"
        )
    # Make policy_raw an authenticated, deliberately consumed input even though
    # its digest is reported rather than self-referentially embedded.
    if _sha256_bytes(policy_raw) != _sha256_bytes(
        _canonical_json_bytes(policy) + b"\n"
    ):
        raise AuditError("policy bytes changed after canonical validation")
    return (
        expected_modes,
        classification_summary,
        required,
        review,
        prohibited_categories,
        source_release_boundary,
    )


def _validate_closure_manifest(
    manifest: dict[str, Any],
    *,
    required_by_policy: list[dict[str, Any]],
    allowlisted_paths: list[str],
    expected_modes: Mapping[str, str],
    snapshots: Mapping[str, _Snapshot],
) -> list[dict[str, Any]]:
    record = _require_exact_keys(
        manifest, _CLOSURE_MANIFEST_KEYS, context="required-closure manifest"
    )
    if record["schema"] != CLOSURE_SCHEMA or record["version"] != SCHEMA_VERSION:
        raise AuditError("required-closure manifest schema or version changed")
    closure_values = _require_list(
        record["closures"], context="required-closure manifest.closures"
    )
    if not closure_values:
        raise AuditError("required-closure manifest has no closures")
    allowlisted_set = set(allowlisted_paths)
    observed_headers: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []
    ids: list[str] = []
    for index, value in enumerate(closure_values):
        closure = _require_exact_keys(
            value, _CLOSURE_KEYS, context=f"closures[{index}]"
        )
        identifier = _require_slug(closure["id"], context=f"closures[{index}].id")
        authority = _require_sha256(
            closure["authority_sha256"],
            context=f"closures[{index}].authority_sha256",
        )
        scope = _require_plain_string(
            closure["authority_sha256_scope"],
            context=f"closures[{index}].authority_sha256_scope",
        )
        file_count = _require_positive_integer(
            closure["file_count"], context=f"closures[{index}].file_count"
        )
        inventory_digest = _require_sha256(
            closure["member_inventory_sha256"],
            context=f"closures[{index}].member_inventory_sha256",
        )
        members = _require_list(
            closure["members"], context=f"closures[{index}].members"
        )
        if len(members) != file_count:
            raise AuditError(f"closure {identifier!r} member denominator changed")
        member_paths: list[str] = []
        for member_index, member_value in enumerate(members):
            member = _require_exact_keys(
                member_value,
                _CLOSURE_MEMBER_KEYS,
                context=f"closures[{index}].members[{member_index}]",
            )
            ordinal = _require_positive_integer(
                member["ordinal"],
                context=f"closures[{index}].members[{member_index}].ordinal",
            )
            if ordinal != member_index + 1:
                raise AuditError(
                    f"closure {identifier!r} ordinals must be exactly 1..N"
                )
            path = _canonical_relative_path(
                member["path"],
                context=f"closures[{index}].members[{member_index}].path",
            )
            if path not in allowlisted_set:
                raise AuditError(
                    f"required closure member is absent from allowlist: {path!r}"
                )
            git_mode = member["git_mode"]
            if (
                type(git_mode) is not str
                or git_mode not in _GIT_MODES
                or expected_modes[path] != git_mode
            ):
                raise AuditError(
                    "required closure member Git mode differs from the "
                    f"classified regular-file mode: {path!r}"
                )
            role = _require_plain_string(
                member["role"],
                context=f"closures[{index}].members[{member_index}].role",
            )
            del role
            expected_size = _require_nonnegative_integer(
                member["byte_count"],
                context=f"closures[{index}].members[{member_index}].byte_count",
            )
            expected_digest = _require_sha256(
                member["sha256"],
                context=f"closures[{index}].members[{member_index}].sha256",
            )
            snapshot = snapshots[path]
            if len(snapshot.raw) != expected_size or snapshot.sha256 != expected_digest:
                raise AuditError(f"required closure member bytes changed: {path!r}")
            member_paths.append(path)
        if member_paths != sorted(
            member_paths, key=lambda item: item.encode("utf-8")
        ) or len(member_paths) != len(set(member_paths)):
            raise AuditError(
                f"closure {identifier!r} member paths must be sorted and unique"
            )
        if _sha256_bytes(_canonical_json_bytes(members)) != inventory_digest:
            raise AuditError(f"closure {identifier!r} member inventory digest changed")
        authority_body = {
            "authority_sha256_scope": scope,
            "file_count": file_count,
            "id": identifier,
            "member_inventory_sha256": inventory_digest,
            "members": members,
        }
        if (
            scope != CLOSURE_AUTHORITY_SHA256_SCOPE
            or _sha256_bytes(_canonical_json_bytes(authority_body)) != authority
        ):
            raise AuditError(f"closure {identifier!r} recomputable authority changed")
        ids.append(identifier)
        observed_headers.append(
            {
                "authority_sha256": authority,
                "file_count": file_count,
                "id": identifier,
            }
        )
        summaries.append(
            {
                "authority_sha256": authority,
                "authority_sha256_scope": scope,
                "file_count": file_count,
                "id": identifier,
                "member_inventory_sha256": inventory_digest,
            }
        )
    if ids != sorted(ids) or len(ids) != len(set(ids)):
        raise AuditError("closure IDs must be sorted and unique")
    if observed_headers != required_by_policy:
        raise AuditError(
            "policy required closure cross-binding does not exactly match "
            "manifest authority/file_count headers"
        )
    return summaries


def _nul_join(paths: Sequence[str]) -> bytes:
    try:
        return b"".join(path.encode("utf-8") + b"\0" for path in paths)
    except UnicodeEncodeError as error:
        raise AuditError("path cannot be encoded as strict UTF-8") from error


def _decode_nul_fields(raw: bytes, *, context: str) -> list[str]:
    if not raw.endswith(b"\0"):
        raise AuditError(f"{context} is not terminal-NUL-delimited")
    fields = raw[:-1].split(b"\0")
    try:
        return [field.decode("utf-8") for field in fields]
    except UnicodeDecodeError as error:
        raise AuditError(f"{context} contains a non-UTF-8 path or field") from error


def _validate_not_ignored(repository: Path, paths: list[str]) -> bytes:
    result = _run_git(
        repository,
        "check-ignore",
        ("--no-index", "-z", "--stdin"),
        input_bytes=_nul_join(paths),
        accepted_returncodes=frozenset({0, 1}),
    )
    if result.returncode == 1:
        if result.stdout:
            raise AuditError("git check-ignore returned contradictory output")
        return result.stdout
    ignored = _decode_nul_fields(result.stdout, context="git check-ignore output")
    if not ignored:
        raise AuditError("git check-ignore reported a match without a path")
    raise AuditError(f"allowlisted paths are ignored: {sorted(ignored)!r}")


def _validate_attributes(repository: Path, paths: list[str]) -> bytes:
    result = _run_git(
        repository,
        "check-attr",
        ("-z", "--stdin", *_ATTRIBUTE_NAMES),
        input_bytes=_nul_join(paths),
    )
    fields = _decode_nul_fields(result.stdout, context="git check-attr output")
    if len(fields) % 3 != 0:
        raise AuditError("git check-attr output is not a sequence of triples")
    observed: dict[tuple[str, str], str] = {}
    for offset in range(0, len(fields), 3):
        path, attribute, value = fields[offset : offset + 3]
        key = (path, attribute)
        if key in observed:
            raise AuditError(f"git check-attr duplicated a record: {key!r}")
        observed[key] = value
    expected_keys = {
        (path, attribute) for path in paths for attribute in _ATTRIBUTE_NAMES
    }
    if set(observed) != expected_keys:
        raise AuditError("git check-attr path/attribute coverage changed")
    mismatches = [
        (path, attribute, observed[(path, attribute)], expected)
        for path in paths
        for attribute, expected in _ATTRIBUTE_POLICY.items()
        if observed[(path, attribute)] != expected
    ]
    if mismatches:
        raise AuditError(
            f"allowlisted paths violate the no-transform attributes: "
            f"{mismatches[:20]!r}"
        )
    return result.stdout


def _parse_git_oid(raw: bytes, *, object_format: str, context: str) -> str:
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as error:
        raise AuditError(f"{context} returned a non-ASCII object ID") from error
    if (
        not text.endswith("\n")
        or text.count("\n") != 1
        or _GIT_OID_RE.fullmatch(text[:-1]) is None
        or len(text[:-1]) != _OBJECT_FORMAT_LENGTHS[object_format]
    ):
        raise AuditError(f"{context} returned a malformed Git object ID")
    return text[:-1]


def _validate_root_head(
    raw: bytes,
    *,
    expected_head_oid: str,
    object_format: str,
) -> str:
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as error:
        raise AuditError("git rev-list HEAD returned non-ASCII output") from error
    if not text.endswith("\n") or text.count("\n") != 1:
        raise AuditError("git rev-list HEAD returned malformed parent output")
    fields = text[:-1].split(" ")
    if len(fields) != 1:
        raise AuditError("receipt-index requires HEAD to be a root commit")
    observed = fields[0]
    if (
        _GIT_OID_RE.fullmatch(observed) is None
        or len(observed) != _OBJECT_FORMAT_LENGTHS[object_format]
        or observed != expected_head_oid
    ):
        raise AuditError("git rev-list HEAD identity differs from rev-parse HEAD")
    return observed


def _validate_git_blobs(
    repository: Path,
    paths: list[str],
    snapshots: Mapping[str, _Snapshot],
    *,
    object_format: str,
) -> dict[str, str]:
    object_ids: dict[str, str] = {}
    for path in paths:
        raw = snapshots[path].raw
        raw_oid = _parse_git_oid(
            _run_git(
                repository,
                "hash-object",
                ("--stdin", "--no-filters"),
                input_bytes=raw,
            ).stdout,
            object_format=object_format,
            context=f"raw hash-object for {path!r}",
        )
        filtered_oid = _parse_git_oid(
            _run_git(
                repository,
                "hash-object",
                ("--stdin", f"--path={path}"),
                input_bytes=raw,
            ).stdout,
            object_format=object_format,
            context=f"path-filtered hash-object for {path!r}",
        )
        if raw_oid != filtered_oid:
            raise AuditError(f"Git would transform allowlisted bytes: {path!r}")
        object_ids[path] = raw_oid
    return object_ids


def _parse_index(
    raw: bytes,
    *,
    allowlisted_paths: list[str],
    expected_modes: Mapping[str, str],
    expected_oids: Mapping[str, str],
    object_format: str,
) -> int:
    if not raw:
        raise AuditError("Git index is empty")
    fields = _decode_nul_fields(raw, context="git ls-files --stage output")
    observed: dict[str, tuple[str, str]] = {}
    for field in fields:
        try:
            header, path = field.split("\t", 1)
            mode, object_id, stage_text = header.split(" ")
        except ValueError as error:
            raise AuditError("Git index entry has a malformed stage record") from error
        path = _canonical_relative_path(path, context="Git index path")
        if path in observed:
            raise AuditError(f"Git index has duplicate or conflicted path: {path!r}")
        if stage_text != "0":
            raise AuditError(f"Git index has a nonzero merge stage: {path!r}")
        if mode not in _GIT_MODES:
            raise AuditError(f"Git index has an unsupported file mode: {path!r}")
        if (
            _GIT_OID_RE.fullmatch(object_id) is None
            or len(object_id) != _OBJECT_FORMAT_LENGTHS[object_format]
        ):
            raise AuditError(f"Git index has a malformed object ID: {path!r}")
        observed[path] = (mode, object_id)
    if set(observed) != set(allowlisted_paths):
        missing = sorted(set(allowlisted_paths) - set(observed))
        unexpected = sorted(set(observed) - set(allowlisted_paths))
        raise AuditError(
            f"Git index is not the exact allowlist; missing={missing!r}, "
            f"unexpected={unexpected!r}"
        )
    for path in allowlisted_paths:
        mode, object_id = observed[path]
        if mode != expected_modes[path]:
            raise AuditError(f"Git index mode differs from policy: {path!r}")
        if object_id != expected_oids[path]:
            raise AuditError(f"Git index blob differs from working bytes: {path!r}")
    return len(observed)


def _parse_head_tree(
    raw: bytes,
    *,
    allowlisted_paths: list[str],
    expected_modes: Mapping[str, str],
    expected_oids: Mapping[str, str],
    object_format: str,
) -> int:
    if not raw:
        raise AuditError("HEAD tree is empty and cannot equal the source allowlist")
    fields = _decode_nul_fields(raw, context="git ls-tree HEAD output")
    observed: dict[str, tuple[str, str]] = {}
    for field in fields:
        try:
            header, path = field.split("\t", 1)
            mode, object_type, object_id = header.split(" ")
        except ValueError as error:
            raise AuditError("HEAD tree entry is malformed") from error
        path = _canonical_relative_path(path, context="HEAD tree path")
        if path in observed:
            raise AuditError(f"HEAD tree duplicated a path: {path!r}")
        if path == CUSTODY_V2_RECEIPT_PATH:
            raise AuditError("custody-v2 package receipt must be absent from HEAD")
        if object_type != "blob" or mode not in _GIT_MODES:
            raise AuditError(f"HEAD tree entry is not a regular blob: {path!r}")
        if (
            _GIT_OID_RE.fullmatch(object_id) is None
            or len(object_id) != _OBJECT_FORMAT_LENGTHS[object_format]
        ):
            raise AuditError(f"HEAD tree has a malformed object ID: {path!r}")
        observed[path] = (mode, object_id)
    if set(observed) != set(allowlisted_paths):
        missing = sorted(set(allowlisted_paths) - set(observed))
        unexpected = sorted(set(observed) - set(allowlisted_paths))
        raise AuditError(
            f"HEAD tree is not the exact reviewed source allowlist; "
            f"missing={missing!r}, unexpected={unexpected!r}"
        )
    for path in allowlisted_paths:
        mode, object_id = observed[path]
        if mode != expected_modes[path]:
            raise AuditError(
                f"HEAD tree mode differs from reviewed source policy: {path!r}"
            )
        if object_id != expected_oids[path]:
            raise AuditError(
                f"HEAD tree blob differs from live reviewed source: {path!r}"
            )
    return len(observed)


def _assert_snapshots_unchanged(snapshots: Mapping[str, _Snapshot]) -> None:
    for path, snapshot in snapshots.items():
        try:
            metadata = os.lstat(snapshot.absolute_path)
            raw = _read_regular_bytes(snapshot.absolute_path)
        except OSError as error:
            raise AuditError(
                f"allowlisted file vanished during audit: {path!r}"
            ) from error
        if (
            not stat.S_ISREG(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or _is_reparse_point(metadata)
            or _stat_signature(metadata) != snapshot.stat_signature
            or raw != snapshot.raw
        ):
            raise AuditError(f"allowlisted file changed during audit: {path!r}")


def _require_gitattributes_rule(snapshot: _Snapshot) -> None:
    if b"\r" in snapshot.raw:
        raise AuditError(".gitattributes must use LF line endings")
    if b"* -text" not in snapshot.raw.splitlines():
        raise AuditError(".gitattributes does not contain the exact '* -text' rule")


def audit(
    repository: Path,
    mode: str = "prestage",
    *,
    require_approved: bool = True,
) -> dict[str, Any]:
    """Authenticate the fixed allowlist and optional Git custody state.

    ``prestage`` proves that the reviewed path set is safe to stage without
    byte transformation.  ``index`` first repeats every prestage check, then
    requires the existing stage-0 index to contain all and only those exact
    paths, modes, and Git blob identities.  ``receipt-index`` requires an
    approved prestage packet, an exact source-only HEAD, and an index equal to
    that HEAD plus only the fixed canonical custody-v2 package receipt.
    No mode writes anything.
    """

    if not isinstance(repository, Path):
        raise AuditError("repository must be a pathlib.Path instance")
    if type(mode) is not str or mode not in {
        "index",
        "prestage",
        "receipt-index",
    }:
        raise AuditError("mode must be exactly 'prestage', 'index', or 'receipt-index'")
    if type(require_approved) is not bool:
        raise AuditError("require_approved must be exactly bool")
    root, object_format = _repository_root(repository)

    allowlist_control = _snapshot_regular_file(
        root, ALLOWLIST_PATH, byte_limit=_MAX_ALLOWLIST_BYTES
    )
    allowlisted_paths = _parse_allowlist(allowlist_control.raw)
    snapshots: dict[str, _Snapshot] = {}
    total_bytes = 0
    for path in allowlisted_paths:
        limit = (
            _MAX_ALLOWLIST_BYTES
            if path == ALLOWLIST_PATH
            else _MAX_JSON_BYTES
            if path in {POLICY_PATH, CLOSURE_MANIFEST_PATH}
            else _MAX_FILE_BYTES
        )
        snapshot = _snapshot_regular_file(root, path, byte_limit=limit)
        snapshots[path] = snapshot
        total_bytes += len(snapshot.raw)
        if total_bytes > _MAX_TOTAL_BYTES:
            raise AuditError("allowlisted working tree exceeds the total byte limit")
    if snapshots[ALLOWLIST_PATH].raw != allowlist_control.raw:
        raise AuditError("allowlist changed while its members were opened")
    _require_gitattributes_rule(snapshots[".gitattributes"])

    policy = _parse_canonical_json(snapshots[POLICY_PATH].raw, context="staging policy")
    manifest = _parse_canonical_json(
        snapshots[CLOSURE_MANIFEST_PATH].raw,
        context="required-closure manifest",
    )
    (
        expected_modes,
        classification_summary,
        required_by_policy,
        review,
        prohibited_categories,
        source_release_boundary,
    ) = _validate_policy(
        policy,
        policy_raw=snapshots[POLICY_PATH].raw,
        allowlist_raw=snapshots[ALLOWLIST_PATH].raw,
        closure_raw=snapshots[CLOSURE_MANIFEST_PATH].raw,
        allowlisted_paths=allowlisted_paths,
        require_approved=(True if mode == "receipt-index" else require_approved),
    )
    closure_summary = _validate_closure_manifest(
        manifest,
        required_by_policy=required_by_policy,
        allowlisted_paths=allowlisted_paths,
        expected_modes=expected_modes,
        snapshots=snapshots,
    )
    reconstructed_source_inventory_raw = _reconstructed_source_inventory_raw(
        policy, manifest
    )
    if (
        _sha256_bytes(reconstructed_source_inventory_raw)
        != source_release_boundary["inventory_sha256"]
    ):
        raise AuditError(
            "source_release_boundary inventory digest does not match "
            "the exact policy/closure reconstruction"
        )
    if (
        snapshots[MANDATORY_RUNNER_PLAN_PATH].sha256
        != source_release_boundary["runner_plan_sha256"]
    ):
        raise AuditError(
            "retained Linux runner plan does not match the boundary plan digest"
        )
    _validate_canonical_inventory_policy(
        reconstructed_source_inventory_raw,
        expected_modes=expected_modes,
        snapshots=snapshots,
        visibility=source_release_boundary["visibility"],
    )

    # These are the complete prestage controls.  receipt-index intentionally
    # touches neither HEAD, the index, nor the receipt until they all pass.
    ignore_output = _validate_not_ignored(root, allowlisted_paths)
    attribute_output = _validate_attributes(root, allowlisted_paths)
    object_ids = _validate_git_blobs(
        root,
        allowlisted_paths,
        snapshots,
        object_format=object_format,
    )
    _assert_snapshots_unchanged(snapshots)
    if _validate_not_ignored(root, allowlisted_paths) != ignore_output:
        raise AuditError("Git ignore policy changed during prestage audit")
    if _validate_attributes(root, allowlisted_paths) != attribute_output:
        raise AuditError("Git attribute policy changed during prestage audit")

    index_entry_count: int | None = None
    first_index_output: bytes | None = None
    first_head_output: bytes | None = None
    first_head_parents_output: bytes | None = None
    head_commit_oid: str | None = None
    head_entry_count: int | None = None
    receipt_snapshot: _Snapshot | None = None
    receipt_object_id: str | None = None
    receipt_record_sha256: str | None = None
    receipt_attribute_output: bytes | None = None
    if mode == "index":
        first_index_output = _run_git(root, "ls-files", ("--stage", "-z")).stdout
        index_entry_count = _parse_index(
            first_index_output,
            allowlisted_paths=allowlisted_paths,
            expected_modes=expected_modes,
            expected_oids=object_ids,
            object_format=object_format,
        )
    elif mode == "receipt-index":
        if CUSTODY_V2_RECEIPT_PATH in allowlisted_paths:
            raise AuditError(
                "custody-v2 package receipt must not be in the reviewed "
                "source allowlist"
            )
        try:
            head_commit_oid = _parse_git_oid(
                _run_git(root, "rev-parse", ("--verify", "HEAD")).stdout,
                object_format=object_format,
                context="rev-parse HEAD",
            )
        except AuditError as error:
            raise AuditError(
                "receipt-index requires an existing, resolvable HEAD commit"
            ) from error
        first_head_parents_output = _run_git(
            root,
            "rev-list",
            ("--parents", "-n", "1", "HEAD"),
        ).stdout
        _validate_root_head(
            first_head_parents_output,
            expected_head_oid=head_commit_oid,
            object_format=object_format,
        )
        first_head_output = _run_git(
            root,
            "ls-tree",
            ("-r", "-z", "--full-tree", "HEAD"),
        ).stdout
        head_entry_count = _parse_head_tree(
            first_head_output,
            allowlisted_paths=allowlisted_paths,
            expected_modes=expected_modes,
            expected_oids=object_ids,
            object_format=object_format,
        )
        receipt_snapshot = _snapshot_regular_file(
            root, CUSTODY_V2_RECEIPT_PATH, byte_limit=_MAX_JSON_BYTES
        )
        receipt_record_sha256 = _validate_custody_v2_receipt(receipt_snapshot.raw)
        receipt_attribute_output = _validate_attributes(root, [CUSTODY_V2_RECEIPT_PATH])
        receipt_object_id = _validate_git_blobs(
            root,
            [CUSTODY_V2_RECEIPT_PATH],
            {CUSTODY_V2_RECEIPT_PATH: receipt_snapshot},
            object_format=object_format,
        )[CUSTODY_V2_RECEIPT_PATH]
        staged_paths = sorted(
            [*allowlisted_paths, CUSTODY_V2_RECEIPT_PATH],
            key=lambda item: item.encode("utf-8"),
        )
        staged_modes = {
            **expected_modes,
            CUSTODY_V2_RECEIPT_PATH: "100644",
        }
        staged_oids = {
            **object_ids,
            CUSTODY_V2_RECEIPT_PATH: receipt_object_id,
        }
        first_index_output = _run_git(root, "ls-files", ("--stage", "-z")).stdout
        index_entry_count = _parse_index(
            first_index_output,
            allowlisted_paths=staged_paths,
            expected_modes=staged_modes,
            expected_oids=staged_oids,
            object_format=object_format,
        )

    final_snapshots = dict(snapshots)
    if receipt_snapshot is not None:
        final_snapshots[CUSTODY_V2_RECEIPT_PATH] = receipt_snapshot
    _assert_snapshots_unchanged(final_snapshots)
    if _validate_not_ignored(root, allowlisted_paths) != ignore_output:
        raise AuditError("Git ignore policy changed during audit")
    if _validate_attributes(root, allowlisted_paths) != attribute_output:
        raise AuditError("Git attribute policy changed during audit")
    if mode in {"index", "receipt-index"}:
        final_index_output = _run_git(root, "ls-files", ("--stage", "-z")).stdout
        if final_index_output != first_index_output:
            raise AuditError("Git index changed during audit")
    if mode == "receipt-index":
        final_head_commit_oid = _parse_git_oid(
            _run_git(root, "rev-parse", ("--verify", "HEAD")).stdout,
            object_format=object_format,
            context="final rev-parse HEAD",
        )
        final_head_output = _run_git(
            root,
            "ls-tree",
            ("-r", "-z", "--full-tree", "HEAD"),
        ).stdout
        final_head_parents_output = _run_git(
            root,
            "rev-list",
            ("--parents", "-n", "1", "HEAD"),
        ).stdout
        if (
            final_head_commit_oid != head_commit_oid
            or final_head_output != first_head_output
            or final_head_parents_output != first_head_parents_output
        ):
            raise AuditError("HEAD changed during receipt-index audit")
        _validate_root_head(
            final_head_parents_output,
            expected_head_oid=final_head_commit_oid,
            object_format=object_format,
        )
        if (
            _validate_attributes(root, [CUSTODY_V2_RECEIPT_PATH])
            != receipt_attribute_output
        ):
            raise AuditError(
                "Git attribute policy for the custody-v2 receipt changed during audit"
            )

    inventory = [
        {
            "byte_count": len(snapshots[path].raw),
            "git_mode": expected_modes[path],
            "git_oid": object_ids[path],
            "path": path,
            "sha256": snapshots[path].sha256,
        }
        for path in allowlisted_paths
    ]
    result: dict[str, Any] = {
        "allowlist": {
            "byte_count": len(snapshots[ALLOWLIST_PATH].raw),
            "entry_count": len(allowlisted_paths),
            "inventory_sha256": _sha256_bytes(_canonical_json_bytes(inventory)),
            "path": ALLOWLIST_PATH,
            "sha256": snapshots[ALLOWLIST_PATH].sha256,
            "total_file_bytes": total_bytes,
        },
        "classifications": classification_summary,
        "git": {
            "attribute_policy": dict(sorted(_ATTRIBUTE_POLICY.items())),
            "index_entry_count": index_entry_count,
            "index_verified": mode in {"index", "receipt-index"},
            "object_format": object_format,
            "raw_blob_match_count": len(object_ids)
            + (1 if mode == "receipt-index" else 0),
        },
        "mode": mode,
        "policy": {
            "path": POLICY_PATH,
            "review": review,
            "source_release_boundary": source_release_boundary,
            "sha256": snapshots[POLICY_PATH].sha256,
            "status": policy["status"],
        },
        "prohibited_category_ids": prohibited_categories,
        "required_closure_manifest": {
            "closure_count": len(closure_summary),
            "path": CLOSURE_MANIFEST_PATH,
            "sha256": snapshots[CLOSURE_MANIFEST_PATH].sha256,
        },
        "required_closures": closure_summary,
        "schema": AUDIT_SCHEMA,
        "status": "pass",
        "version": SCHEMA_VERSION,
    }
    if mode == "receipt-index":
        if (
            receipt_snapshot is None
            or receipt_object_id is None
            or receipt_record_sha256 is None
            or head_commit_oid is None
            or head_entry_count is None
        ):
            raise AuditError("internal receipt-index evidence is incomplete")
        result["git"].update(
            {
                "head_commit_oid": head_commit_oid,
                "head_entry_count": head_entry_count,
                "head_verified": True,
            }
        )
        result["receipt"] = {
            "byte_count": len(receipt_snapshot.raw),
            "git_mode": "100644",
            "git_oid": receipt_object_id,
            "path": CUSTODY_V2_RECEIPT_PATH,
            "record_sha256": receipt_record_sha256,
            "sha256": receipt_snapshot.sha256,
        }
    return result


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only audit of the fixed Experiment 017 source-staging "
            "allowlist and optional exact Git custody index."
        )
    )
    parser.add_argument(
        "--repository",
        type=Path,
        default=Path.cwd(),
        help="Git top-level working-tree directory (default: current directory)",
    )
    parser.add_argument(
        "--mode",
        choices=("prestage", "index", "receipt-index"),
        default="prestage",
        help=(
            "audit the working tree, the exact source index, or source-only "
            "HEAD plus the fixed custody-v2 receipt index"
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        result = audit(arguments.repository, mode=arguments.mode)
    except AuditError as error:
        failure = {
            "error": str(error),
            "mode": arguments.mode,
            "schema": AUDIT_SCHEMA,
            "status": "failed",
            "version": SCHEMA_VERSION,
        }
        sys.stdout.buffer.write(_canonical_json_bytes(failure) + b"\n")
        return 1
    sys.stdout.buffer.write(_canonical_json_bytes(result) + b"\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
