#!/usr/bin/env python3
"""Verify the cycle-free external GitHub anchor for Experiment 017.

The v2 custody chain has three deliberately separate states:

* C0 is a root commit containing exactly the approved source allowlist.
* C1 has C0 as its sole parent and adds exactly one regular 100644 package
  receipt.  No C0 path, mode, or blob identity may change.
* C2 is a purpose-bound lightweight GitHub tag whose advertised object ID is
  exactly C1.

The package receipt lives in C1, so it may bind C0 but cannot bind C1, its own
file hash, or C2 without creating a hash cycle.  This separately retained
anchor is outside both commit trees and may therefore bind C0, C1, the package
blob, and C2 together.

This verifier treats the package's scientific v1-shaped subobjects as opaque.
It is authoritative for the exact v2 envelope, top-level key denominator, and
the exact nested C0, source-custody, and sanitized-disclosure bindings.

The module is read-only.  It has one guarded Git gateway, never creates an
object or ref, never stages or writes a file, and permits network access only
for two exact ``ls-remote`` resolutions of the purpose-bound tag.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
from typing import Any, Final
import unicodedata
from urllib.parse import urlsplit


ROOT: Final = Path(__file__).resolve().parents[1]
VERSION: Final = 2
CONTROL_VERSION: Final = 1
DISCLOSURE_VERSION: Final = 1

MAX_ANCHOR_BYTES: Final = 4 * 1024 * 1024
MAX_PACKAGE_BYTES: Final = 64 * 1024 * 1024
MAX_JSON_BYTES: Final = 16 * 1024 * 1024
MAX_SOURCE_FILE_BYTES: Final = 512 * 1024 * 1024
MAX_TOTAL_SOURCE_BYTES: Final = 2 * 1024 * 1024 * 1024
MAX_GIT_STDOUT_BYTES: Final = 512 * 1024 * 1024
MAX_GIT_STDERR_BYTES: Final = 64 * 1024
MAX_TREE_ENTRIES: Final = 100_000
MAX_PATH_BYTES: Final = 4096
GIT_TIMEOUT_SECONDS: Final = 60

ANCHOR_SCHEMA: Final = "waferqeq.experiment017-causal-external-github-anchor"
VERIFICATION_SCHEMA: Final = (
    "waferqeq.experiment017-causal-external-github-anchor-verification"
)
PACKAGE_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-seal"
)
PACKAGE_STATUS: Final = "outcome-free-causal-execution-package-sealed"
POLICY_SCHEMA: Final = "waferqeq.git-staging-allowlist-policy"
CLOSURE_SCHEMA: Final = "waferqeq.required-source-closures"
DISCLOSURE_SCHEMA: Final = (
    "waferqeq.experiment017-campaign-a-administrative-custody-disclosure"
)
DISCLOSURE_STATUS: Final = (
    "sanitized-derived-disclosure-of-private-pre-freeze-administrative-history"
)
RECORD_SHA256_SCOPE: Final = "sha256-of-canonical-ascii-json-of-record-field-v1"
SELF_HASH_SCOPE: Final = "integrity-not-authenticity-v1"
CLOSURE_AUTHORITY_SHA256_SCOPE: Final = (
    "sha256-of-canonical-required-source-closure-body-without-authority-sha256-v1"
)

ANCHOR_STATUS: Final = "externally-anchored-github-receipt-only-causal-package-v2"
VERIFICATION_STATUS: Final = "verified-external-github-receipt-only-causal-package-v2"

ANCHOR_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_external_anchor_v2.json"
)
PACKAGE_RECEIPT_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_v2.json"
)
ALLOWLIST_RELATIVE_PATH: Final = (
    "provenance/g0/experiment017-source-staging-allowlist-v1.txt"
)
POLICY_RELATIVE_PATH: Final = (
    "provenance/g0/experiment017-source-staging-policy-v1.json"
)
CLOSURE_MANIFEST_RELATIVE_PATH: Final = (
    "provenance/g0/experiment017-required-closures-v1.json"
)
DISCLOSURE_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "campaign_a_administrative_custody_disclosure_v1.json"
)
VERIFIER_RELATIVE_PATH: Final = (
    "tools/verify_experiment017_causal_external_anchor_v2.py"
)
REMOTE_NAME: Final = "origin"
TAG_PREFIX: Final = "refs/tags/waferqeq-experiment017-causal-package-v2-"
PACKAGE_BLOB_MODE: Final = "100644"

PACKAGE_RECORD_KEYS: Final = frozenset(
    {
        "c0_source_commit",
        "campaign_a_administrative_custody_disclosure",
        "checks",
        "claim_boundary",
        "designs",
        "deterministic_runtime_environment",
        "execution_census",
        "mint_time_causal_outcome_census",
        "package_source_binding",
        "protocol",
        "protocol_m_preflight_receipt",
        "protocol_verification_receipt",
        "runner",
        "schema",
        "self_hash_security_scope",
        "source_custody",
        "status",
        "version",
    }
)
C0_BINDING_KEYS: Final = frozenset(
    {
        "commit_oid",
        "git_object_format",
        "parent_count",
        "root_commit",
        "tree_oid",
    }
)
SOURCE_CUSTODY_KEYS: Final = frozenset(
    {
        "allowlist",
        "closures",
        "policy",
        "required_closure_manifest",
        "source_tree_path_count",
    }
)
ALLOWLIST_BINDING_KEYS: Final = frozenset(
    {
        "byte_count",
        "entry_count",
        "inventory_sha256",
        "path",
        "sha256",
    }
)
POLICY_BINDING_KEYS: Final = frozenset(
    {"byte_count", "path", "schema", "sha256", "status", "version"}
)
MANIFEST_BINDING_KEYS: Final = frozenset(
    {
        "byte_count",
        "closure_count",
        "path",
        "schema",
        "sha256",
        "version",
    }
)
CLOSURE_SUMMARY_KEYS: Final = frozenset(
    {
        "authority_sha256",
        "authority_sha256_scope",
        "file_count",
        "id",
        "member_inventory_sha256",
    }
)
DISCLOSURE_BINDING_KEYS: Final = frozenset(
    {
        "byte_count",
        "closure_ids",
        "file_sha256",
        "path",
        "record_sha256",
        "schema",
        "status",
        "version",
    }
)

POLICY_KEYS: Final = frozenset(
    {
        "allowlist",
        "classifications",
        "prohibited",
        "required_closure_manifests",
        "required_closures",
        "review",
        "schema",
        "status",
        "version",
    }
)
CLOSURE_MANIFEST_KEYS: Final = frozenset({"closures", "schema", "version"})
CLOSURE_KEYS: Final = frozenset(
    {
        "authority_sha256",
        "authority_sha256_scope",
        "file_count",
        "id",
        "member_inventory_sha256",
        "members",
    }
)
CLOSURE_MEMBER_KEYS: Final = frozenset(
    {"byte_count", "git_mode", "ordinal", "path", "role", "sha256"}
)

READ_ONLY_GIT_SUBCOMMANDS: Final = frozenset(
    {
        "cat-file",
        "config",
        "ls-remote",
        "ls-tree",
        "rev-parse",
    }
)
GIT_MODES: Final = frozenset({"100644", "100755"})
OBJECT_FORMAT_LENGTHS: Final = {"sha1": 40, "sha256": 64}
PRIVATE_C0_PREFIXES: Final = (
    "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/",
)
KNOWN_PRIVACY_BEARING_C0_PATHS: Final = frozenset(
    {
        ("docs/hardware/EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md"),
        (
            "docs/paper/"
            "EXPERIMENT017_PRIMARY_SHAM_CAUSAL_FOLLOWUP_ROADMAP_V1_"
            "2026-07-27.md"
        ),
        (
            "experiments/009_exact_schedule_oracle/evidence/"
            "m4-fixed-tree-19/controller.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "hardware_contract_closure_plan_v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_followup_protocol_v1.json"
        ),
        ("tools/build_experiment017_primary_sham_causal_followup_protocol_v1.py"),
        ("tools/verify_experiment017_primary_sham_causal_followup_protocol_v1.py"),
    }
)

ANCHOR_CHECKS: Final = {
    "c0_is_exact_root_source_commit": True,
    "c1_is_exact_receipt_only_child": True,
    "canonical_github_origin_bound": True,
    "closure_members_match_committed_and_live_bytes": True,
    "external_anchor_absent_from_both_commit_trees": True,
    "github_lightweight_tag_resolved_twice_to_c1": True,
    "package_custody_bindings_recomputed": True,
    "sanitized_disclosure_bound_in_required_closure": True,
}
VERIFICATION_CHECKS: Final = {
    "anchor_end_reread_match": True,
    "anchor_record_recomputed": True,
    "c0_c1_source_chain_reverified": True,
    "github_ref_resolved_twice": True,
    "package_and_source_end_rereads_match": True,
}

SHA256_PATTERN: Final = re.compile(r"[0-9a-f]{64}\Z")
OID_PATTERN: Final = re.compile(r"[0-9a-f]+\Z")
SLUG_PATTERN: Final = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
GITHUB_COMPONENT_PATTERN: Final = re.compile(r"[A-Za-z0-9_.-]+\Z")
CONTROL_CHARACTER_PATTERN: Final = re.compile(r"[\x00-\x1f\x7f]")
WINDOWS_FORBIDDEN_PATTERN: Final = re.compile(r'[:*?"<>|]')
WINDOWS_RESERVED: Final = frozenset(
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


class ExternalAnchorV2Error(ValueError):
    """Raised when any C0/C1/C2 custody invariant fails closed."""


@dataclass(frozen=True, slots=True)
class ExternalAnchorV2Layout:
    """Fixed paths for one source/package/anchor custody chain."""

    root: Path
    anchor_relative_path: str = ANCHOR_RELATIVE_PATH
    package_receipt_relative_path: str = PACKAGE_RECEIPT_RELATIVE_PATH
    allowlist_relative_path: str = ALLOWLIST_RELATIVE_PATH
    policy_relative_path: str = POLICY_RELATIVE_PATH
    closure_manifest_relative_path: str = CLOSURE_MANIFEST_RELATIVE_PATH
    disclosure_relative_path: str = DISCLOSURE_RELATIVE_PATH
    verifier_relative_path: str = VERIFIER_RELATIVE_PATH

    @property
    def anchor_path(self) -> Path:
        return self.root / Path(self.anchor_relative_path)

    @property
    def package_receipt_path(self) -> Path:
        return self.root / Path(self.package_receipt_relative_path)


@dataclass(frozen=True, slots=True)
class GitCommandResult:
    """Bounded result from an injected or production Git runner."""

    returncode: int
    stdout: bytes
    stderr: bytes

    def __post_init__(self) -> None:
        if type(self.returncode) is not int:
            raise TypeError("Git returncode must be exactly int")
        if type(self.stdout) is not bytes or type(self.stderr) is not bytes:
            raise TypeError("Git stdout and stderr must be exactly bytes")


@dataclass(frozen=True, slots=True)
class TreeEntry:
    """One complete recursive Git-tree entry."""

    mode: str
    object_type: str
    oid: str


GitRunner = Callable[[tuple[str, ...]], GitCommandResult]
RepositoryURLValidator = Callable[[str], str]


def production_layout() -> ExternalAnchorV2Layout:
    return ExternalAnchorV2Layout(root=ROOT)


def canonical_json_bytes(value: object) -> bytes:
    """Return canonical ASCII JSON without a trailing newline."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise ExternalAnchorV2Error(
            "value is not canonical ASCII JSON compatible"
        ) from error


def sha256_bytes(raw: bytes) -> str:
    if type(raw) is not bytes:
        raise TypeError("raw must be exactly bytes")
    return hashlib.sha256(raw).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def git_blob_oid(raw: bytes, object_format: str) -> str:
    """Compute a Git blob ID without creating a Git object."""

    if type(raw) is not bytes:
        raise TypeError("raw must be exactly bytes")
    if object_format not in OBJECT_FORMAT_LENGTHS:
        raise ExternalAnchorV2Error("unsupported Git object format")
    header = f"blob {len(raw)}\0".encode("ascii")
    return hashlib.new(object_format, header + raw).hexdigest()


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ExternalAnchorV2Error(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_float(_text: str) -> float:
    raise ExternalAnchorV2Error("JSON floats are forbidden")


def _reject_constant(token: str) -> None:
    raise ExternalAnchorV2Error(f"nonfinite JSON token is forbidden: {token}")


def _parse_canonical_json(
    raw: bytes,
    *,
    context: str,
    trailing_lf: bool = True,
) -> dict[str, Any]:
    if type(raw) is not bytes or not raw:
        raise ExternalAnchorV2Error(f"{context} is empty or not bytes")
    body = raw
    if trailing_lf:
        if not raw.endswith(b"\n") or raw.endswith(b"\r\n"):
            raise ExternalAnchorV2Error(f"{context} must end in exactly one LF")
        body = raw[:-1]
        if body.endswith((b"\n", b"\r")):
            raise ExternalAnchorV2Error(f"{context} has multiple trailing newlines")
    try:
        value = json.loads(
            body.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ExternalAnchorV2Error(f"{context} is not strict ASCII JSON") from error
    if type(value) is not dict:
        raise ExternalAnchorV2Error(f"{context} must be a JSON object")
    if canonical_json_bytes(value) != body:
        raise ExternalAnchorV2Error(f"{context} is not exact canonical ASCII JSON")
    return value


def _require_exact_keys(
    value: object,
    expected: frozenset[str] | set[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict or set(value) != set(expected):
        raise ExternalAnchorV2Error(f"{context} does not have the exact key set")
    return value


def _require_int(
    value: object,
    *,
    context: str,
    minimum: int = 0,
) -> int:
    if type(value) is not int or value < minimum:
        raise ExternalAnchorV2Error(f"{context} is not a valid integer")
    return value


def _require_string(value: object, *, context: str) -> str:
    if type(value) is not str or not value or CONTROL_CHARACTER_PATTERN.search(value):
        raise ExternalAnchorV2Error(f"{context} is not a plain string")
    return value


def _require_sha256(value: object, *, context: str) -> str:
    if type(value) is not str or SHA256_PATTERN.fullmatch(value) is None:
        raise ExternalAnchorV2Error(f"{context} must be a lowercase SHA-256 digest")
    return value


def _require_oid(
    value: object,
    *,
    object_format: str,
    context: str,
) -> str:
    if (
        type(value) is not str
        or object_format not in OBJECT_FORMAT_LENGTHS
        or len(value) != OBJECT_FORMAT_LENGTHS[object_format]
        or OID_PATTERN.fullmatch(value) is None
    ):
        raise ExternalAnchorV2Error(
            f"{context} is not a valid {object_format} object ID"
        )
    return value


def _canonical_relative_path(value: object, *, context: str) -> str:
    if type(value) is not str:
        raise ExternalAnchorV2Error(f"{context} must be a string")
    if (
        not value
        or len(value.encode("utf-8")) > MAX_PATH_BYTES
        or value != unicodedata.normalize("NFC", value)
        or CONTROL_CHARACTER_PATTERN.search(value)
        or "\\" in value
    ):
        raise ExternalAnchorV2Error(f"{context} is not a canonical path")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or path.as_posix() != value
        or any(part in {"", ".", ".."} for part in path.parts)
        or any(
            WINDOWS_FORBIDDEN_PATTERN.search(part)
            or part.endswith((" ", "."))
            or part.casefold().split(".", 1)[0] in WINDOWS_RESERVED
            for part in path.parts
        )
    ):
        raise ExternalAnchorV2Error(f"{context} is not a safe relative path")
    return value


def _contained_path(
    layout: ExternalAnchorV2Layout,
    relative: str,
    *,
    context: str,
    must_exist: bool,
) -> Path:
    canonical = _canonical_relative_path(relative, context=context)
    root = layout.root.resolve(strict=True)
    candidate = root.joinpath(*PurePosixPath(canonical).parts)
    if must_exist:
        if candidate.is_symlink() or not candidate.is_file():
            raise ExternalAnchorV2Error(
                f"{context} is missing, nonregular, or a symlink"
            )
        resolved = candidate.resolve(strict=True)
    else:
        resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise ExternalAnchorV2Error(f"{context} escapes the repository") from error
    return resolved


def _read_regular_bounded(
    path: Path,
    *,
    byte_limit: int,
    context: str,
) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise ExternalAnchorV2Error(f"{context} is inaccessible") from error
    try:
        opened = os.fstat(descriptor)
        path_before = os.lstat(path)
        reparse_mask = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)

        def signature(metadata: os.stat_result) -> tuple[int, ...]:
            return (
                metadata.st_dev,
                metadata.st_ino,
                metadata.st_mode,
                metadata.st_size,
                metadata.st_mtime_ns,
                metadata.st_ctime_ns,
                getattr(metadata, "st_file_attributes", 0),
            )

        if (
            not stat.S_ISREG(opened.st_mode)
            or stat.S_ISLNK(path_before.st_mode)
            or bool(getattr(opened, "st_file_attributes", 0) & reparse_mask)
            or bool(getattr(path_before, "st_file_attributes", 0) & reparse_mask)
            or opened.st_size < 0
            or opened.st_size > byte_limit
            or signature(opened) != signature(path_before)
        ):
            raise ExternalAnchorV2Error(
                f"{context} is nonregular, redirected, or outside byte limits"
            )
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(1024 * 1024, byte_limit + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > byte_limit:
                raise ExternalAnchorV2Error(f"{context} exceeds its byte limit")
        raw = b"".join(chunks)
        opened_after = os.fstat(descriptor)
        path_after = os.lstat(path)
        if (
            len(raw) != opened.st_size
            or signature(opened_after) != signature(opened)
            or signature(path_after) != signature(opened)
        ):
            raise ExternalAnchorV2Error(f"{context} changed during its read")
        return raw
    finally:
        os.close(descriptor)


def _live_bytes(
    layout: ExternalAnchorV2Layout,
    relative: str,
    *,
    byte_limit: int,
    context: str,
) -> bytes:
    selected = _contained_path(
        layout,
        relative,
        context=context,
        must_exist=True,
    )
    raw = _read_regular_bounded(
        selected,
        byte_limit=byte_limit,
        context=context,
    )
    if (
        _contained_path(
            layout,
            relative,
            context=f"{context} end containment check",
            must_exist=True,
        )
        != selected
    ):
        raise ExternalAnchorV2Error(f"{context} path changed during its read")
    return raw


def _uses_production_root(layout: ExternalAnchorV2Layout) -> bool:
    return layout.root.resolve(strict=True) == ROOT.resolve(strict=True)


def _canonical_github_url(value: str) -> str:
    if type(value) is not str:
        raise TypeError("repository URL must be exactly str")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as error:
        raise ExternalAnchorV2Error("GitHub URL is malformed") from error
    parts = parsed.path.split("/")
    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.netloc != "github.com"
        or parsed.username is not None
        or parsed.password is not None
        or port is not None
        or parsed.query
        or parsed.fragment
        or len(parts) != 3
        or parts[0] != ""
        or not parts[1]
        or not parts[2].endswith(".git")
    ):
        raise ExternalAnchorV2Error(
            "production anchor requires credential-free canonical GitHub HTTPS"
        )
    owner = parts[1]
    repository = parts[2][:-4]
    if (
        GITHUB_COMPONENT_PATTERN.fullmatch(owner) is None
        or GITHUB_COMPONENT_PATTERN.fullmatch(repository) is None
        or owner in {".", ".."}
        or repository in {".", ".."}
    ):
        raise ExternalAnchorV2Error("GitHub owner or repository name is invalid")
    canonical = f"https://github.com/{owner}/{repository}.git"
    if value != canonical:
        raise ExternalAnchorV2Error("GitHub URL is not exact canonical form")
    return value


def _purpose_bound_tag(package_file_sha256: str) -> str:
    return TAG_PREFIX + _require_sha256(
        package_file_sha256,
        context="package receipt file SHA-256",
    )


def _is_literal_oid(value: str) -> bool:
    return (
        type(value) is str
        and len(value) in set(OBJECT_FORMAT_LENGTHS.values())
        and OID_PATTERN.fullmatch(value) is not None
    )


def _validate_git_arguments(arguments: tuple[str, ...]) -> None:
    if (
        type(arguments) is not tuple
        or not arguments
        or not all(type(item) is str and item for item in arguments)
        or arguments[0] not in READ_ONLY_GIT_SUBCOMMANDS
    ):
        raise ExternalAnchorV2Error("Git invocation is outside the read-only gateway")
    command = arguments[0]
    valid = False
    if command == "rev-parse":
        valid = arguments in {
            ("rev-parse", "--show-toplevel"),
            ("rev-parse", "--show-object-format"),
            ("rev-parse", "--is-shallow-repository"),
            ("rev-parse", "--verify", "HEAD^{commit}"),
        }
    elif command == "ls-tree":
        valid = (
            len(arguments) == 5
            and arguments[1:4] == ("-r", "-z", "--full-tree")
            and _is_literal_oid(arguments[4])
        )
    elif command == "cat-file":
        valid = (
            len(arguments) == 3
            and arguments[1] in {"blob", "commit"}
            and _is_literal_oid(arguments[2])
        )
    elif command == "config":
        valid = arguments in {
            (
                "config",
                "--local",
                "--name-only",
                "--get-regexp",
                "^url\\.",
            ),
            ("config", "--local", "--get-all", "remote.origin.url"),
        }
    elif command == "ls-remote":
        valid = (
            len(arguments) == 5
            and arguments[1:3] == ("--refs", "--exit-code")
            and arguments[4].startswith(TAG_PREFIX)
            and SHA256_PATTERN.fullmatch(arguments[4][len(TAG_PREFIX) :]) is not None
        )
    if not valid:
        raise ExternalAnchorV2Error(
            "Git arguments are outside the fixed custody query grammar"
        )


def _subprocess_git_runner(layout: ExternalAnchorV2Layout) -> GitRunner:
    root = layout.root.resolve(strict=True)
    sterile_directory = tempfile.TemporaryDirectory(
        prefix="waferqeq-external-anchor-v2-"
    )

    def run(arguments: tuple[str, ...]) -> GitCommandResult:
        direct_remote = arguments[0] == "ls-remote"
        environment = {
            key: value
            for key, value in os.environ.items()
            if not key.upper().startswith("GIT_")
            and key.upper() not in {"SSH_ASKPASS", "SSH_ASKPASS_REQUIRE"}
        }
        environment.update(
            {
                "GCM_INTERACTIVE": "Never",
                "GIT_CONFIG_COUNT": "0",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CEILING_DIRECTORIES": sterile_directory.name,
                "GIT_NO_REPLACE_OBJECTS": "1",
                "GIT_OPTIONAL_LOCKS": "0",
                "GIT_TERMINAL_PROMPT": "0",
                "HOME": sterile_directory.name,
                "USERPROFILE": sterile_directory.name,
                "XDG_CACHE_HOME": sterile_directory.name,
                "XDG_CONFIG_HOME": sterile_directory.name,
            }
        )
        command = (
            ("git", *arguments)
            if direct_remote
            else ("git", "-C", str(root), *arguments)
        )
        cwd = Path(sterile_directory.name) if direct_remote else root
        with (
            tempfile.TemporaryFile() as stdout_file,
            tempfile.TemporaryFile() as stderr_file,
        ):
            completed = subprocess.run(
                command,
                cwd=cwd,
                env=environment,
                check=False,
                shell=False,
                stdout=stdout_file,
                stderr=stderr_file,
                timeout=GIT_TIMEOUT_SECONDS,
            )
            stdout_size = os.fstat(stdout_file.fileno()).st_size
            stderr_size = os.fstat(stderr_file.fileno()).st_size
            if stdout_size > MAX_GIT_STDOUT_BYTES or stderr_size > MAX_GIT_STDERR_BYTES:
                raise ExternalAnchorV2Error(
                    "Git subprocess output exceeds custody caps"
                )
            stdout_file.seek(0)
            stderr_file.seek(0)
            return GitCommandResult(
                completed.returncode,
                stdout_file.read(MAX_GIT_STDOUT_BYTES + 1),
                stderr_file.read(MAX_GIT_STDERR_BYTES + 1),
            )

    return run


def _run_git(
    runner: GitRunner,
    arguments: tuple[str, ...],
    *,
    context: str,
    stdout_limit: int = MAX_GIT_STDOUT_BYTES,
    allowed_returncodes: frozenset[int] = frozenset({0}),
) -> GitCommandResult:
    """The single guarded gateway for every Git query."""

    _validate_git_arguments(arguments)
    result = runner(arguments)
    if type(result) is not GitCommandResult:
        raise TypeError("Git runner must return exactly GitCommandResult")
    GitCommandResult.__post_init__(result)
    if (
        result.returncode not in allowed_returncodes
        or len(result.stdout) > stdout_limit
        or len(result.stderr) > MAX_GIT_STDERR_BYTES
    ):
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ExternalAnchorV2Error(f"{context} failed: {detail}")
    if result.stderr:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ExternalAnchorV2Error(f"{context} produced unexpected stderr: {detail}")
    return result


def _single_line(raw: bytes, *, context: str) -> str:
    if (
        not raw.endswith(b"\n")
        or raw.endswith(b"\r\n")
        or not raw[:-1]
        or b"\n" in raw[:-1]
        or b"\r" in raw[:-1]
    ):
        raise ExternalAnchorV2Error(f"{context} must be exactly one LF-terminated line")
    try:
        return raw[:-1].decode("ascii")
    except UnicodeDecodeError as error:
        raise ExternalAnchorV2Error(f"{context} returned non-ASCII bytes") from error


def _tree_map(
    runner: GitRunner,
    commit_oid: str,
    *,
    object_format: str,
    context: str,
) -> dict[str, TreeEntry]:
    _require_oid(commit_oid, object_format=object_format, context=f"{context} commit")
    raw = _run_git(
        runner,
        ("ls-tree", "-r", "-z", "--full-tree", commit_oid),
        context=context,
    ).stdout
    if not raw or not raw.endswith(b"\0"):
        raise ExternalAnchorV2Error(f"{context} is empty or not terminal-NUL-delimited")
    fields = raw[:-1].split(b"\0")
    if len(fields) > MAX_TREE_ENTRIES:
        raise ExternalAnchorV2Error(f"{context} exceeds its entry cap")
    result: dict[str, TreeEntry] = {}
    for field in fields:
        try:
            metadata, path_raw = field.split(b"\t", 1)
            mode, object_type, oid = metadata.decode("ascii").split(" ")
            path = path_raw.decode("utf-8")
        except (ValueError, UnicodeDecodeError) as error:
            raise ExternalAnchorV2Error(f"{context} has a malformed entry") from error
        canonical = _canonical_relative_path(path, context=f"{context} path")
        if canonical in result:
            raise ExternalAnchorV2Error(f"{context} duplicates a path")
        _require_oid(oid, object_format=object_format, context=f"{context} OID")
        result[canonical] = TreeEntry(mode, object_type, oid)
    return result


def _committed_blob(
    runner: GitRunner,
    commit_oid: str,
    relative: str,
    *,
    object_format: str,
    expected: TreeEntry,
    byte_limit: int,
    context: str,
) -> bytes:
    if expected.object_type != "blob" or expected.mode not in GIT_MODES:
        raise ExternalAnchorV2Error(f"{context} is not a regular Git blob")
    _require_oid(commit_oid, object_format=object_format, context=f"{context} commit")
    _canonical_relative_path(relative, context=f"{context} path")
    raw = _run_git(
        runner,
        ("cat-file", "blob", expected.oid),
        context=context,
        stdout_limit=byte_limit,
    ).stdout
    if git_blob_oid(raw, object_format) != expected.oid:
        raise ExternalAnchorV2Error(f"{context} bytes do not match the tree object ID")
    return raw


def _parse_allowlist(raw: bytes) -> list[str]:
    if (
        raw.startswith(b"\xef\xbb\xbf")
        or b"\r" in raw
        or not raw.endswith(b"\n")
        or raw.endswith(b"\n\n")
    ):
        raise ExternalAnchorV2Error(
            "source allowlist is not canonical LF-delimited UTF-8"
        )
    try:
        paths = [
            _canonical_relative_path(
                line,
                context="source allowlist entry",
            )
            for line in raw[:-1].decode("utf-8").split("\n")
        ]
    except UnicodeDecodeError as error:
        raise ExternalAnchorV2Error("source allowlist is not strict UTF-8") from error
    if (
        not paths
        or paths != sorted(paths, key=lambda item: item.encode("utf-8"))
        or len(paths) != len(set(paths))
    ):
        raise ExternalAnchorV2Error(
            "source allowlist must be nonempty, sorted, and unique"
        )
    required = {
        ".gitattributes",
        ALLOWLIST_RELATIVE_PATH,
        POLICY_RELATIVE_PATH,
        CLOSURE_MANIFEST_RELATIVE_PATH,
        DISCLOSURE_RELATIVE_PATH,
        VERIFIER_RELATIVE_PATH,
    }
    if not required.issubset(paths):
        raise ExternalAnchorV2Error("source allowlist omits a required custody path")
    if PACKAGE_RECEIPT_RELATIVE_PATH in paths or ANCHOR_RELATIVE_PATH in paths:
        raise ExternalAnchorV2Error(
            "package or external anchor appears in the C0 allowlist"
        )
    forbidden_paths = {path.casefold() for path in KNOWN_PRIVACY_BEARING_C0_PATHS}
    forbidden_prefixes = tuple(prefix.casefold() for prefix in PRIVATE_C0_PREFIXES)
    for path in paths:
        folded = path.casefold()
        if folded in forbidden_paths or folded.startswith(forbidden_prefixes):
            raise ExternalAnchorV2Error(
                f"privacy-bearing path is forbidden from C0: {path}"
            )
    return paths


def _validate_disclosure(
    raw: bytes,
) -> tuple[str, dict[str, Any]]:
    envelope = _parse_canonical_json(
        raw,
        context="sanitized Campaign-A disclosure",
    )
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="sanitized Campaign-A disclosure envelope",
    )
    record = envelope["record"]
    if type(record) is not dict:
        raise ExternalAnchorV2Error("sanitized disclosure record is not an object")
    record_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="sanitized disclosure record SHA-256",
    )
    if (
        envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record_sha256 != sha256_record(record)
        or record.get("schema") != DISCLOSURE_SCHEMA
        or record.get("status") != DISCLOSURE_STATUS
        or type(record.get("version")) is not int
        or record["version"] != DISCLOSURE_VERSION
    ):
        raise ExternalAnchorV2Error(
            "sanitized disclosure identity or self-hash changed"
        )
    return record_sha256, record


def _closure_evidence(
    manifest_raw: bytes,
    *,
    runner: GitRunner,
    layout: ExternalAnchorV2Layout,
    c0_oid: str,
    object_format: str,
    c0_tree: Mapping[str, TreeEntry],
    allowlisted_paths: set[str],
) -> tuple[list[dict[str, Any]], list[str]]:
    manifest = _parse_canonical_json(
        manifest_raw,
        context="required-closure manifest",
    )
    record = _require_exact_keys(
        manifest,
        CLOSURE_MANIFEST_KEYS,
        context="required-closure manifest",
    )
    if (
        record["schema"] != CLOSURE_SCHEMA
        or record["version"] != CONTROL_VERSION
        or type(record["closures"]) is not list
        or not record["closures"]
    ):
        raise ExternalAnchorV2Error("required-closure manifest identity changed")
    summaries: list[dict[str, Any]] = []
    disclosure_closures: list[str] = []
    identifiers: list[str] = []
    for closure_index, closure_value in enumerate(record["closures"]):
        closure = _require_exact_keys(
            closure_value,
            CLOSURE_KEYS,
            context=f"required closure {closure_index}",
        )
        identifier = closure["id"]
        if type(identifier) is not str or SLUG_PATTERN.fullmatch(identifier) is None:
            raise ExternalAnchorV2Error("required closure ID is not canonical")
        file_count = _require_int(
            closure["file_count"],
            context=f"closure {identifier} file count",
            minimum=1,
        )
        members = closure["members"]
        if type(members) is not list or len(members) != file_count:
            raise ExternalAnchorV2Error(
                f"closure {identifier} member denominator changed"
            )
        member_paths: list[str] = []
        for member_index, member_value in enumerate(members):
            member = _require_exact_keys(
                member_value,
                CLOSURE_MEMBER_KEYS,
                context=f"closure {identifier} member {member_index}",
            )
            if member["ordinal"] != member_index + 1:
                raise ExternalAnchorV2Error(f"closure {identifier} ordinals changed")
            path = _canonical_relative_path(
                member["path"],
                context=f"closure {identifier} member path",
            )
            if path not in allowlisted_paths or path not in c0_tree:
                raise ExternalAnchorV2Error(f"closure member is absent from C0: {path}")
            expected = c0_tree[path]
            if (
                member["git_mode"] not in GIT_MODES
                or member["git_mode"] != expected.mode
            ):
                raise ExternalAnchorV2Error(f"closure member mode changed: {path}")
            byte_count = _require_int(
                member["byte_count"],
                context=f"closure member byte count {path}",
            )
            expected_sha256 = _require_sha256(
                member["sha256"],
                context=f"closure member SHA-256 {path}",
            )
            _require_string(
                member["role"],
                context=f"closure member role {path}",
            )
            committed = _committed_blob(
                runner,
                c0_oid,
                path,
                object_format=object_format,
                expected=expected,
                byte_limit=MAX_SOURCE_FILE_BYTES,
                context=f"C0 closure member {path}",
            )
            live = _live_bytes(
                layout,
                path,
                byte_limit=MAX_SOURCE_FILE_BYTES,
                context=f"live closure member {path}",
            )
            if (
                committed != live
                or len(committed) != byte_count
                or sha256_bytes(committed) != expected_sha256
            ):
                raise ExternalAnchorV2Error(f"closure member bytes changed: {path}")
            member_paths.append(path)
        if member_paths != sorted(
            member_paths, key=lambda item: item.encode("utf-8")
        ) or len(member_paths) != len(set(member_paths)):
            raise ExternalAnchorV2Error(
                f"closure {identifier} paths are not sorted and unique"
            )
        inventory_sha256 = _require_sha256(
            closure["member_inventory_sha256"],
            context=f"closure {identifier} member inventory SHA-256",
        )
        authority_scope = _require_string(
            closure["authority_sha256_scope"],
            context=f"closure {identifier} authority scope",
        )
        authority_sha256 = _require_sha256(
            closure["authority_sha256"],
            context=f"closure {identifier} authority SHA-256",
        )
        body = {
            "authority_sha256_scope": authority_scope,
            "file_count": file_count,
            "id": identifier,
            "member_inventory_sha256": inventory_sha256,
            "members": members,
        }
        if (
            inventory_sha256 != sha256_bytes(canonical_json_bytes(members))
            or authority_scope != CLOSURE_AUTHORITY_SHA256_SCOPE
            or authority_sha256 != sha256_record(body)
        ):
            raise ExternalAnchorV2Error(f"closure {identifier} authority changed")
        identifiers.append(identifier)
        if DISCLOSURE_RELATIVE_PATH in member_paths:
            disclosure_closures.append(identifier)
        summaries.append(
            {
                "authority_sha256": authority_sha256,
                "authority_sha256_scope": authority_scope,
                "file_count": file_count,
                "id": identifier,
                "member_inventory_sha256": inventory_sha256,
            }
        )
    if identifiers != sorted(identifiers) or len(identifiers) != len(set(identifiers)):
        raise ExternalAnchorV2Error("required closure IDs are not sorted and unique")
    if not disclosure_closures:
        raise ExternalAnchorV2Error(
            "sanitized disclosure is absent from required closures"
        )
    return summaries, disclosure_closures


def _validate_policy(
    raw: bytes,
    *,
    allowlist_raw: bytes,
    allowlist_count: int,
    manifest_raw: bytes,
    closure_summaries: list[dict[str, Any]],
) -> dict[str, Any]:
    policy = _parse_canonical_json(raw, context="source staging policy")
    record = _require_exact_keys(
        policy,
        POLICY_KEYS,
        context="source staging policy",
    )
    if (
        record["schema"] != POLICY_SCHEMA
        or record["version"] != CONTROL_VERSION
        or record["status"] != "approved"
    ):
        raise ExternalAnchorV2Error(
            "source staging policy is not approved v1 authority"
        )
    allowlist = _require_exact_keys(
        record["allowlist"],
        {"entry_count", "path", "sha256"},
        context="policy allowlist binding",
    )
    if allowlist != {
        "entry_count": allowlist_count,
        "path": ALLOWLIST_RELATIVE_PATH,
        "sha256": sha256_bytes(allowlist_raw),
    }:
        raise ExternalAnchorV2Error("policy allowlist binding does not match C0")
    manifest_bindings = record["required_closure_manifests"]
    if manifest_bindings != [
        {
            "path": CLOSURE_MANIFEST_RELATIVE_PATH,
            "sha256": sha256_bytes(manifest_raw),
        }
    ]:
        raise ExternalAnchorV2Error("policy required-closure manifest binding changed")
    expected_headers = [
        {
            "authority_sha256": item["authority_sha256"],
            "file_count": item["file_count"],
            "id": item["id"],
        }
        for item in closure_summaries
    ]
    if record["required_closures"] != expected_headers:
        raise ExternalAnchorV2Error("policy required-closure headers changed")
    review = record["review"]
    if type(review) is not dict or review.get("decision") != "approved":
        raise ExternalAnchorV2Error("source staging review is not approved")
    return record


def _package_record(
    raw: bytes,
) -> tuple[dict[str, Any], str]:
    envelope = _parse_canonical_json(
        raw,
        context="causal execution package v2",
    )
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="causal execution package v2 envelope",
    )
    record = _require_exact_keys(
        envelope["record"],
        PACKAGE_RECORD_KEYS,
        context="causal execution package v2 record",
    )
    record_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="causal execution package v2 record SHA-256",
    )
    if (
        envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record_sha256 != sha256_record(record)
        or record["schema"] != PACKAGE_SCHEMA
        or record["status"] != PACKAGE_STATUS
        or record["self_hash_security_scope"] != SELF_HASH_SCOPE
        or type(record["version"]) is not int
        or record["version"] != VERSION
    ):
        raise ExternalAnchorV2Error("causal execution package v2 identity changed")
    return record, record_sha256


def _repository_identity(
    layout: ExternalAnchorV2Layout,
    runner: GitRunner,
    repository_url_validator: RepositoryURLValidator,
) -> dict[str, str]:
    top_level = _single_line(
        _run_git(
            runner,
            ("rev-parse", "--show-toplevel"),
            context="Git top-level query",
            stdout_limit=4096,
        ).stdout,
        context="Git top-level query",
    )
    if Path(top_level).resolve(strict=True) != layout.root.resolve(strict=True):
        raise ExternalAnchorV2Error("Git top-level differs from the package repository")
    object_format = _single_line(
        _run_git(
            runner,
            ("rev-parse", "--show-object-format"),
            context="Git object-format query",
            stdout_limit=128,
        ).stdout,
        context="Git object-format query",
    )
    if object_format not in OBJECT_FORMAT_LENGTHS:
        raise ExternalAnchorV2Error("Git object format is unsupported")
    shallow = _single_line(
        _run_git(
            runner,
            ("rev-parse", "--is-shallow-repository"),
            context="Git shallow-repository query",
            stdout_limit=16,
        ).stdout,
        context="Git shallow-repository query",
    )
    if shallow != "false":
        raise ExternalAnchorV2Error("shallow Git repositories are forbidden")
    c1_oid = _require_oid(
        _single_line(
            _run_git(
                runner,
                ("rev-parse", "--verify", "HEAD^{commit}"),
                context="Git HEAD query",
                stdout_limit=128,
            ).stdout,
            context="Git HEAD query",
        ),
        object_format=object_format,
        context="C1 commit",
    )
    rewrite = _run_git(
        runner,
        (
            "config",
            "--local",
            "--name-only",
            "--get-regexp",
            "^url\\.",
        ),
        context="local URL rewrite audit",
        stdout_limit=MAX_GIT_STDERR_BYTES,
        allowed_returncodes=frozenset({0, 1}),
    )
    if rewrite.returncode == 0 or rewrite.stdout:
        raise ExternalAnchorV2Error("local url.* rewrite configuration is forbidden")
    remote_raw = _run_git(
        runner,
        ("config", "--local", "--get-all", "remote.origin.url"),
        context="origin URL query",
        stdout_limit=4096,
    ).stdout
    repository_url = repository_url_validator(
        _single_line(remote_raw, context="origin URL query")
    )
    return {
        "c1_commit_oid": c1_oid,
        "git_object_format": object_format,
        "repository_url": repository_url,
    }


def _commit_metadata(
    runner: GitRunner,
    commit_oid: str,
    *,
    object_format: str,
    context: str,
) -> tuple[str, list[str]]:
    _require_oid(commit_oid, object_format=object_format, context=f"{context} commit")
    raw = _run_git(
        runner,
        ("cat-file", "commit", commit_oid),
        context=context,
        stdout_limit=MAX_JSON_BYTES,
    ).stdout
    if b"\0" in raw or b"\n\n" not in raw:
        raise ExternalAnchorV2Error(f"{context} object is malformed")
    header = raw.split(b"\n\n", 1)[0]
    lines = header.split(b"\n")
    if not lines or not lines[0].startswith(b"tree "):
        raise ExternalAnchorV2Error(f"{context} lacks its leading tree header")
    tree_lines = [line[5:] for line in lines if line.startswith(b"tree ")]
    parent_lines = [line[7:] for line in lines if line.startswith(b"parent ")]
    if len(tree_lines) != 1:
        raise ExternalAnchorV2Error(f"{context} has an invalid tree denominator")
    try:
        tree_oid = tree_lines[0].decode("ascii")
        parents = [line.decode("ascii") for line in parent_lines]
    except UnicodeDecodeError as error:
        raise ExternalAnchorV2Error(f"{context} has non-ASCII object IDs") from error
    _require_oid(
        tree_oid,
        object_format=object_format,
        context=f"{context} tree",
    )
    for value in parents:
        _require_oid(
            value,
            object_format=object_format,
            context=f"{context} parent",
        )
    return tree_oid, parents


def _collect_custody_evidence(
    layout: ExternalAnchorV2Layout,
    runner: GitRunner,
    repository_url_validator: RepositoryURLValidator,
) -> dict[str, Any]:
    repository = _repository_identity(
        layout,
        runner,
        repository_url_validator,
    )
    object_format = repository["git_object_format"]
    c1_oid = repository["c1_commit_oid"]
    package_live = _live_bytes(
        layout,
        layout.package_receipt_relative_path,
        byte_limit=MAX_PACKAGE_BYTES,
        context="live causal package v2",
    )
    package_record, package_record_sha256 = _package_record(package_live)
    c0_binding = _require_exact_keys(
        package_record["c0_source_commit"],
        C0_BINDING_KEYS,
        context="package C0 source-commit binding",
    )
    c0_oid = _require_oid(
        c0_binding["commit_oid"],
        object_format=object_format,
        context="package-bound C0 commit",
    )
    c0_tree_oid, c0_parents = _commit_metadata(
        runner,
        c0_oid,
        object_format=object_format,
        context="raw C0 commit query",
    )
    c1_tree_oid, c1_parents = _commit_metadata(
        runner,
        c1_oid,
        object_format=object_format,
        context="raw C1 commit query",
    )
    if c0_parents or c1_parents != [c0_oid]:
        raise ExternalAnchorV2Error(
            "C0 must be root and C1 must have exactly C0 as its parent"
        )
    if c0_binding != {
        "commit_oid": c0_oid,
        "git_object_format": object_format,
        "parent_count": 0,
        "root_commit": True,
        "tree_oid": c0_tree_oid,
    }:
        raise ExternalAnchorV2Error(
            "package C0 source-commit binding does not match Git"
        )
    c0_tree = _tree_map(
        runner,
        c0_oid,
        object_format=object_format,
        context="complete C0 source tree",
    )
    c1_tree = _tree_map(
        runner,
        c1_oid,
        object_format=object_format,
        context="complete C1 package tree",
    )
    if (
        layout.package_receipt_relative_path in c0_tree
        or layout.anchor_relative_path in c0_tree
        or layout.anchor_relative_path in c1_tree
    ):
        raise ExternalAnchorV2Error(
            "package appears in C0 or external anchor appears in Git"
        )
    package_entry = c1_tree.get(layout.package_receipt_relative_path)
    expected_c1 = dict(c0_tree)
    if package_entry is not None:
        expected_c1[layout.package_receipt_relative_path] = package_entry
    if (
        package_entry is None
        or package_entry.object_type != "blob"
        or package_entry.mode != PACKAGE_BLOB_MODE
        or c1_tree != expected_c1
    ):
        raise ExternalAnchorV2Error(
            "C1 is not exactly C0 plus one regular 100644 package receipt"
        )
    package_committed = _committed_blob(
        runner,
        c1_oid,
        layout.package_receipt_relative_path,
        object_format=object_format,
        expected=package_entry,
        byte_limit=MAX_PACKAGE_BYTES,
        context="C1 package receipt",
    )
    if package_committed != package_live:
        raise ExternalAnchorV2Error("live package differs from the C1 package blob")

    allowlist_entry = c0_tree.get(layout.allowlist_relative_path)
    policy_entry = c0_tree.get(layout.policy_relative_path)
    manifest_entry = c0_tree.get(layout.closure_manifest_relative_path)
    disclosure_entry = c0_tree.get(layout.disclosure_relative_path)
    if any(
        entry is None
        for entry in (
            allowlist_entry,
            policy_entry,
            manifest_entry,
            disclosure_entry,
        )
    ):
        raise ExternalAnchorV2Error("C0 omits a required custody control")
    assert allowlist_entry is not None
    assert policy_entry is not None
    assert manifest_entry is not None
    assert disclosure_entry is not None

    allowlist_raw = _committed_blob(
        runner,
        c0_oid,
        layout.allowlist_relative_path,
        object_format=object_format,
        expected=allowlist_entry,
        byte_limit=MAX_JSON_BYTES,
        context="C0 source allowlist",
    )
    if allowlist_raw != _live_bytes(
        layout,
        layout.allowlist_relative_path,
        byte_limit=MAX_JSON_BYTES,
        context="live source allowlist",
    ):
        raise ExternalAnchorV2Error("live source allowlist differs from C0")
    allowlisted_paths = _parse_allowlist(allowlist_raw)
    if set(c0_tree) != set(allowlisted_paths):
        raise ExternalAnchorV2Error(
            "C0 tree is not exactly the canonical source allowlist"
        )
    if any(
        entry.object_type != "blob" or entry.mode not in GIT_MODES
        for entry in c0_tree.values()
    ):
        raise ExternalAnchorV2Error("C0 contains a nonregular tree entry")

    inventory: list[dict[str, Any]] = []
    total_source_bytes = 0
    for path in allowlisted_paths:
        committed = _committed_blob(
            runner,
            c0_oid,
            path,
            object_format=object_format,
            expected=c0_tree[path],
            byte_limit=MAX_SOURCE_FILE_BYTES,
            context=f"C0 allowlisted blob {path}",
        )
        total_source_bytes += len(committed)
        if total_source_bytes > MAX_TOTAL_SOURCE_BYTES:
            raise ExternalAnchorV2Error("C0 source tree exceeds its total byte cap")
        inventory.append(
            {
                "byte_count": len(committed),
                "git_mode": c0_tree[path].mode,
                "git_oid": c0_tree[path].oid,
                "path": path,
                "sha256": sha256_bytes(committed),
            }
        )

    manifest_raw = _committed_blob(
        runner,
        c0_oid,
        layout.closure_manifest_relative_path,
        object_format=object_format,
        expected=manifest_entry,
        byte_limit=MAX_JSON_BYTES,
        context="C0 required-closure manifest",
    )
    if manifest_raw != _live_bytes(
        layout,
        layout.closure_manifest_relative_path,
        byte_limit=MAX_JSON_BYTES,
        context="live required-closure manifest",
    ):
        raise ExternalAnchorV2Error("live required-closure manifest differs from C0")
    closure_summaries, disclosure_closure_ids = _closure_evidence(
        manifest_raw,
        runner=runner,
        layout=layout,
        c0_oid=c0_oid,
        object_format=object_format,
        c0_tree=c0_tree,
        allowlisted_paths=set(allowlisted_paths),
    )

    policy_raw = _committed_blob(
        runner,
        c0_oid,
        layout.policy_relative_path,
        object_format=object_format,
        expected=policy_entry,
        byte_limit=MAX_JSON_BYTES,
        context="C0 source staging policy",
    )
    if policy_raw != _live_bytes(
        layout,
        layout.policy_relative_path,
        byte_limit=MAX_JSON_BYTES,
        context="live source staging policy",
    ):
        raise ExternalAnchorV2Error("live source staging policy differs from C0")
    policy = _validate_policy(
        policy_raw,
        allowlist_raw=allowlist_raw,
        allowlist_count=len(allowlisted_paths),
        manifest_raw=manifest_raw,
        closure_summaries=closure_summaries,
    )

    disclosure_raw = _committed_blob(
        runner,
        c0_oid,
        layout.disclosure_relative_path,
        object_format=object_format,
        expected=disclosure_entry,
        byte_limit=MAX_JSON_BYTES,
        context="C0 sanitized disclosure",
    )
    if disclosure_raw != _live_bytes(
        layout,
        layout.disclosure_relative_path,
        byte_limit=MAX_JSON_BYTES,
        context="live sanitized disclosure",
    ):
        raise ExternalAnchorV2Error("live sanitized disclosure differs from C0")
    disclosure_record_sha256, _disclosure_record = _validate_disclosure(disclosure_raw)

    manifest = _parse_canonical_json(
        manifest_raw,
        context="required-closure manifest",
    )
    source_custody = _require_exact_keys(
        package_record["source_custody"],
        SOURCE_CUSTODY_KEYS,
        context="package source-custody binding",
    )
    _require_exact_keys(
        source_custody["allowlist"],
        ALLOWLIST_BINDING_KEYS,
        context="package source allowlist binding",
    )
    _require_exact_keys(
        source_custody["policy"],
        POLICY_BINDING_KEYS,
        context="package source policy binding",
    )
    _require_exact_keys(
        source_custody["required_closure_manifest"],
        MANIFEST_BINDING_KEYS,
        context="package required-closure manifest binding",
    )
    package_closures = source_custody["closures"]
    if type(package_closures) is not list:
        raise ExternalAnchorV2Error("package closure summaries are not a list")
    for index, value in enumerate(package_closures):
        _require_exact_keys(
            value,
            CLOSURE_SUMMARY_KEYS,
            context=f"package closure summary {index}",
        )
    expected_source_custody = {
        "allowlist": {
            "byte_count": len(allowlist_raw),
            "entry_count": len(allowlisted_paths),
            "inventory_sha256": sha256_bytes(canonical_json_bytes(inventory)),
            "path": layout.allowlist_relative_path,
            "sha256": sha256_bytes(allowlist_raw),
        },
        "closures": closure_summaries,
        "policy": {
            "byte_count": len(policy_raw),
            "path": layout.policy_relative_path,
            "schema": POLICY_SCHEMA,
            "sha256": sha256_bytes(policy_raw),
            "status": policy["status"],
            "version": CONTROL_VERSION,
        },
        "required_closure_manifest": {
            "byte_count": len(manifest_raw),
            "closure_count": len(closure_summaries),
            "path": layout.closure_manifest_relative_path,
            "schema": manifest["schema"],
            "sha256": sha256_bytes(manifest_raw),
            "version": manifest["version"],
        },
        "source_tree_path_count": len(c0_tree),
    }
    if source_custody != expected_source_custody:
        raise ExternalAnchorV2Error("package source-custody binding does not match C0")

    disclosure_binding = _require_exact_keys(
        package_record["campaign_a_administrative_custody_disclosure"],
        DISCLOSURE_BINDING_KEYS,
        context="package sanitized-disclosure binding",
    )
    expected_disclosure_binding = {
        "byte_count": len(disclosure_raw),
        "closure_ids": disclosure_closure_ids,
        "file_sha256": sha256_bytes(disclosure_raw),
        "path": layout.disclosure_relative_path,
        "record_sha256": disclosure_record_sha256,
        "schema": DISCLOSURE_SCHEMA,
        "status": DISCLOSURE_STATUS,
        "version": DISCLOSURE_VERSION,
    }
    if disclosure_binding != expected_disclosure_binding:
        raise ExternalAnchorV2Error(
            "package sanitized-disclosure binding does not match C0"
        )

    verifier_raw = _live_bytes(
        layout,
        layout.verifier_relative_path,
        byte_limit=MAX_SOURCE_FILE_BYTES,
        context="external anchor v2 verifier source",
    )
    verifier_entry = c0_tree.get(layout.verifier_relative_path)
    if (
        verifier_entry is None
        or _committed_blob(
            runner,
            c0_oid,
            layout.verifier_relative_path,
            object_format=object_format,
            expected=verifier_entry,
            byte_limit=MAX_SOURCE_FILE_BYTES,
            context="C0 external anchor v2 verifier source",
        )
        != verifier_raw
    ):
        raise ExternalAnchorV2Error("external anchor verifier source differs from C0")
    return {
        "c0_commit_oid": c0_oid,
        "c0_path_count": len(c0_tree),
        "c0_tree_oid": c0_tree_oid,
        "c1_commit_oid": c1_oid,
        "c1_path_count": len(c1_tree),
        "c1_tree_oid": c1_tree_oid,
        "disclosure": expected_disclosure_binding,
        "git_object_format": object_format,
        "package": {
            "byte_count": len(package_live),
            "file_sha256": sha256_bytes(package_live),
            "git_mode": package_entry.mode,
            "git_oid": package_entry.oid,
            "path": layout.package_receipt_relative_path,
            "record_sha256": package_record_sha256,
            "schema": PACKAGE_SCHEMA,
            "status": PACKAGE_STATUS,
            "version": VERSION,
        },
        "repository_url": repository["repository_url"],
        "source_custody": expected_source_custody,
        "verifier": {
            "path": layout.verifier_relative_path,
            "sha256": sha256_bytes(verifier_raw),
        },
    }


def _remote_tag_commit(
    runner: GitRunner,
    *,
    repository_url: str,
    tag_ref: str,
    object_format: str,
) -> str:
    raw = _run_git(
        runner,
        (
            "ls-remote",
            "--refs",
            "--exit-code",
            repository_url,
            tag_ref,
        ),
        context="purpose-bound GitHub tag resolution",
        stdout_limit=1024,
    ).stdout
    line = _single_line(raw, context="purpose-bound GitHub tag resolution")
    try:
        oid, observed_ref = line.split("\t")
    except ValueError as error:
        raise ExternalAnchorV2Error(
            "purpose-bound tag resolution is malformed"
        ) from error
    if observed_ref != tag_ref:
        raise ExternalAnchorV2Error("remote returned a different tag reference")
    return _require_oid(
        oid,
        object_format=object_format,
        context="remote C2 tag object",
    )


def _anchor_record(
    layout: ExternalAnchorV2Layout,
    *,
    git_runner: GitRunner,
    repository_url_validator: RepositoryURLValidator,
) -> dict[str, Any]:
    first = _collect_custody_evidence(
        layout,
        git_runner,
        repository_url_validator,
    )
    tag_ref = _purpose_bound_tag(first["package"]["file_sha256"])
    first_remote = _remote_tag_commit(
        git_runner,
        repository_url=first["repository_url"],
        tag_ref=tag_ref,
        object_format=first["git_object_format"],
    )
    second_remote = _remote_tag_commit(
        git_runner,
        repository_url=first["repository_url"],
        tag_ref=tag_ref,
        object_format=first["git_object_format"],
    )
    second = _collect_custody_evidence(
        layout,
        git_runner,
        repository_url_validator,
    )
    if (
        first_remote != first["c1_commit_oid"]
        or second_remote != first_remote
        or second != first
    ):
        raise ExternalAnchorV2Error(
            "C0/C1/package/tag custody changed during anchoring"
        )
    return {
        "campaign_a_administrative_custody_disclosure": first["disclosure"],
        "checks": dict(ANCHOR_CHECKS),
        "claim_boundary": {
            "anchor_self_hash_establishes_authenticity": False,
            "c0_precedes_package_receipt": True,
            "c1_or_tag_identity_embedded_in_package": False,
            "external_anchor_committed_to_c0_or_c1": False,
            "outcome_roots_required_outside_source_chain": True,
            "package_self_hash_establishes_authenticity": False,
        },
        "external_git": {
            "c1_commit_oid": first["c1_commit_oid"],
            "c1_tree_oid": first["c1_tree_oid"],
            "git_object_format": first["git_object_format"],
            "provider": "github",
            "ref": tag_ref,
            "ref_kind": "lightweight-tag",
            "remote_name": REMOTE_NAME,
            "remote_resolution_count": 2,
            "repository_url": first["repository_url"],
        },
        "package_receipt": first["package"],
        "schema": ANCHOR_SCHEMA,
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "source_chain": {
            "c0_commit_oid": first["c0_commit_oid"],
            "c0_parent_count": 0,
            "c0_source_path_count": first["c0_path_count"],
            "c0_tree_oid": first["c0_tree_oid"],
            "c1_commit_oid": first["c1_commit_oid"],
            "c1_parent_count": 1,
            "c1_parent_oid": first["c0_commit_oid"],
            "c1_path_count": first["c1_path_count"],
            "c1_tree_oid": first["c1_tree_oid"],
            "receipt_only_transition": True,
        },
        "source_custody": first["source_custody"],
        "status": ANCHOR_STATUS,
        "verifier_source": first["verifier"],
        "version": VERSION,
    }


def _select_runtime(
    layout: ExternalAnchorV2Layout | None,
    git_runner: GitRunner | None,
    repository_url_validator: RepositoryURLValidator | None,
) -> tuple[
    ExternalAnchorV2Layout,
    GitRunner,
    RepositoryURLValidator,
]:
    selected = production_layout() if layout is None else layout
    if type(selected) is not ExternalAnchorV2Layout:
        raise TypeError("layout must be exactly ExternalAnchorV2Layout")
    if _uses_production_root(selected) and selected != production_layout():
        raise ExternalAnchorV2Error(
            "production repository requires the exact canonical v2 layout"
        )
    if _uses_production_root(selected) and (
        git_runner is not None or repository_url_validator is not None
    ):
        raise ExternalAnchorV2Error(
            "dependency injection is forbidden on the production root"
        )
    if repository_url_validator is not None and git_runner is None:
        raise ExternalAnchorV2Error(
            "custom repository policy requires an injected Git runner"
        )
    runner = _subprocess_git_runner(selected) if git_runner is None else git_runner
    validator = (
        _canonical_github_url
        if repository_url_validator is None
        else repository_url_validator
    )
    return selected, runner, validator


def build_anchor_candidate_envelope(
    *,
    layout: ExternalAnchorV2Layout | None = None,
    git_runner: GitRunner | None = None,
    repository_url_validator: RepositoryURLValidator | None = None,
) -> dict[str, Any]:
    """Build but never retain an anchor after C2 already exists remotely."""

    selected, runner, validator = _select_runtime(
        layout,
        git_runner,
        repository_url_validator,
    )
    anchor_path = _contained_path(
        selected,
        selected.anchor_relative_path,
        context="external anchor v2",
        must_exist=False,
    )
    if anchor_path.exists() or anchor_path.is_symlink():
        raise ExternalAnchorV2Error(
            "anchor candidate emission refuses an existing anchor"
        )
    record = _anchor_record(
        selected,
        git_runner=runner,
        repository_url_validator=validator,
    )
    if anchor_path.exists() or anchor_path.is_symlink():
        raise ExternalAnchorV2Error(
            "external anchor appeared during candidate emission"
        )
    return {
        "record": record,
        "record_sha256": sha256_record(record),
        "record_sha256_scope": RECORD_SHA256_SCOPE,
    }


def anchor_candidate_bytes(
    *,
    layout: ExternalAnchorV2Layout | None = None,
    git_runner: GitRunner | None = None,
    repository_url_validator: RepositoryURLValidator | None = None,
) -> bytes:
    return (
        canonical_json_bytes(
            build_anchor_candidate_envelope(
                layout=layout,
                git_runner=git_runner,
                repository_url_validator=repository_url_validator,
            )
        )
        + b"\n"
    )


def verify_external_anchor(
    anchor_path: Path,
    *,
    layout: ExternalAnchorV2Layout | None = None,
    git_runner: GitRunner | None = None,
    repository_url_validator: RepositoryURLValidator | None = None,
) -> dict[str, Any]:
    """Recompute a retained anchor and re-read every custody boundary."""

    selected, runner, validator = _select_runtime(
        layout,
        git_runner,
        repository_url_validator,
    )
    if anchor_path.is_symlink() or not anchor_path.is_file():
        raise ExternalAnchorV2Error(
            "external anchor is missing, nonregular, or a symlink"
        )
    supplied = anchor_path.resolve(strict=True)
    expected = selected.anchor_path.resolve(strict=False)
    if supplied != expected:
        raise ExternalAnchorV2Error("anchor path differs from the fixed v2 layout")
    raw = _live_bytes(
        selected,
        selected.anchor_relative_path,
        byte_limit=MAX_ANCHOR_BYTES,
        context="retained external anchor v2",
    )
    envelope = _parse_canonical_json(
        raw,
        context="retained external anchor v2",
    )
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="external anchor v2 envelope",
    )
    record = envelope["record"]
    if type(record) is not dict:
        raise ExternalAnchorV2Error("external anchor record is not an object")
    record_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="external anchor record SHA-256",
    )
    if (
        envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record_sha256 != sha256_record(record)
        or record.get("schema") != ANCHOR_SCHEMA
        or record.get("status") != ANCHOR_STATUS
        or record.get("version") != VERSION
        or record.get("self_hash_security_scope") != SELF_HASH_SCOPE
    ):
        raise ExternalAnchorV2Error("external anchor identity or self-hash changed")
    expected_record = _anchor_record(
        selected,
        git_runner=runner,
        repository_url_validator=validator,
    )
    if record != expected_record:
        raise ExternalAnchorV2Error(
            "retained anchor differs from recomputed C0/C1/C2 custody"
        )
    final_raw = _live_bytes(
        selected,
        selected.anchor_relative_path,
        byte_limit=MAX_ANCHOR_BYTES,
        context="retained external anchor v2 end reread",
    )
    if final_raw != raw:
        raise ExternalAnchorV2Error("external anchor changed during verification")
    package = expected_record["package_receipt"]
    external = expected_record["external_git"]
    chain = expected_record["source_chain"]
    verifier = expected_record["verifier_source"]
    return {
        "anchor_file_sha256": sha256_bytes(raw),
        "anchor_record_sha256": record_sha256,
        "c0_commit_oid": chain["c0_commit_oid"],
        "c1_commit_oid": chain["c1_commit_oid"],
        "checks": dict(VERIFICATION_CHECKS),
        "external_verifier_source_sha256": verifier["sha256"],
        "github_repository_url": external["repository_url"],
        "github_tag_ref": external["ref"],
        "package_receipt_file_sha256": package["file_sha256"],
        "package_receipt_record_sha256": package["record_sha256"],
        "schema": VERIFICATION_SCHEMA,
        "status": VERIFICATION_STATUS,
        "version": VERSION,
    }


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Emit or verify the read-only C0-root/C1-receipt-only/C2-tag "
            "external anchor for Experiment 017."
        )
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--emit-candidate",
        action="store_true",
        help="emit a candidate only after the exact remote C2 tag exists",
    )
    mode.add_argument(
        "--anchor",
        type=Path,
        help="verify the fixed separately retained external anchor",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        output = (
            anchor_candidate_bytes()
            if arguments.emit_candidate
            else canonical_json_bytes(verify_external_anchor(arguments.anchor)) + b"\n"
        )
        sys.stdout.buffer.write(output)
        return 0
    except (
        ExternalAnchorV2Error,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        sys.stderr.write(f"external causal anchor v2 verification failed: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "ALLOWLIST_BINDING_KEYS",
    "ALLOWLIST_RELATIVE_PATH",
    "ANCHOR_RELATIVE_PATH",
    "ANCHOR_SCHEMA",
    "ANCHOR_STATUS",
    "C0_BINDING_KEYS",
    "CLOSURE_AUTHORITY_SHA256_SCOPE",
    "CLOSURE_MANIFEST_RELATIVE_PATH",
    "CLOSURE_SCHEMA",
    "CLOSURE_SUMMARY_KEYS",
    "CONTROL_VERSION",
    "DISCLOSURE_BINDING_KEYS",
    "DISCLOSURE_RELATIVE_PATH",
    "DISCLOSURE_SCHEMA",
    "DISCLOSURE_STATUS",
    "DISCLOSURE_VERSION",
    "ExternalAnchorV2Error",
    "ExternalAnchorV2Layout",
    "GitCommandResult",
    "MANIFEST_BINDING_KEYS",
    "KNOWN_PRIVACY_BEARING_C0_PATHS",
    "PACKAGE_RECEIPT_RELATIVE_PATH",
    "PACKAGE_RECORD_KEYS",
    "PACKAGE_SCHEMA",
    "PACKAGE_STATUS",
    "POLICY_BINDING_KEYS",
    "POLICY_RELATIVE_PATH",
    "POLICY_SCHEMA",
    "PRIVATE_C0_PREFIXES",
    "READ_ONLY_GIT_SUBCOMMANDS",
    "RECORD_SHA256_SCOPE",
    "SELF_HASH_SCOPE",
    "SOURCE_CUSTODY_KEYS",
    "TAG_PREFIX",
    "TreeEntry",
    "VERIFICATION_CHECKS",
    "VERIFICATION_SCHEMA",
    "VERIFICATION_STATUS",
    "VERIFIER_RELATIVE_PATH",
    "VERSION",
    "anchor_candidate_bytes",
    "build_anchor_candidate_envelope",
    "canonical_json_bytes",
    "git_blob_oid",
    "production_layout",
    "sha256_bytes",
    "sha256_record",
    "verify_external_anchor",
]
