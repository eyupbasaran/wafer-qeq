#!/usr/bin/env python3
"""Verify the external GitHub anchor for the Experiment 017 causal package.

The anchor is retained separately from the source commit that it names.  It
does not claim authenticity from its own SHA-256.  Instead, this verifier
requires a canonical GitHub remote to advertise a purpose-bound lightweight
tag at the exact local HEAD commit, and requires that commit's tree to contain
the exact live causal execution-package receipt bytes.

Production policy accepts only a credential-free canonical HTTPS GitHub URL,
strips Git config-injection variables, disables system/global config, rejects
local ``url.*`` rewrites, and resolves the direct URL from a sterile
non-repository directory.  Tests may inject a Git runner and URL policy only
when the layout uses a non-production repository root; the CLI exposes no
injection path.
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
import subprocess
import sys
import tempfile
from typing import Any, Final
from urllib.parse import urlsplit


ROOT: Final = Path(__file__).resolve().parents[1]
VERSION: Final = 1
MAX_ANCHOR_BYTES: Final = 1024 * 1024
MAX_PACKAGE_RECEIPT_BYTES: Final = 4 * 1024 * 1024
MAX_GIT_STDOUT_BYTES: Final = 5 * 1024 * 1024
MAX_GIT_STDERR_BYTES: Final = 64 * 1024
GIT_TIMEOUT_SECONDS: Final = 30

ANCHOR_SCHEMA: Final = "waferqeq.experiment017-causal-external-github-anchor"
VERIFICATION_SCHEMA: Final = (
    "waferqeq.experiment017-causal-external-github-anchor-verification"
)
PACKAGE_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-seal"
)
PACKAGE_SOURCE_BINDING_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-source-binding"
)
RECORD_SHA256_SCOPE: Final = "sha256-of-canonical-ascii-json-of-record-field-v1"
SELF_HASH_SCOPE: Final = "integrity-not-authenticity-v1"

ANCHOR_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_external_anchor_v1.json"
)
PACKAGE_RECEIPT_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_v1.json"
)
VERIFIER_RELATIVE_PATH: Final = (
    "tools/verify_experiment017_causal_external_anchor_v1.py"
)
EXTERNAL_ANCHOR_TEST_RELATIVE_PATH: Final = (
    "tests/test_experiment017_causal_external_anchor_v1.py"
)
SHARD_VERIFIER_RELATIVE_PATH: Final = (
    "tools/verify_experiment017_primary_sham_causal_shards_v1.py"
)
SHARD_VERIFIER_TEST_RELATIVE_PATH: Final = (
    "tests/test_experiment017_primary_sham_causal_shards_v1.py"
)
OPTIMALITY_CERTIFIER_RELATIVE_PATH: Final = (
    "tools/certify_experiment017_restricted_fixed_state_optimality_v1.py"
)
OPTIMALITY_CERTIFIER_TEST_RELATIVE_PATH: Final = (
    "tests/test_experiment017_restricted_fixed_state_optimality_v1.py"
)

EXPECTED_PACKAGE_SOURCE_FILE_COUNT: Final = 14
REMOTE_NAME: Final = "origin"
GIT_OBJECT_FORMAT: Final = "sha1"
PACKAGE_BLOB_MODE: Final = "100644"
TAG_PREFIX: Final = "refs/tags/waferqeq-experiment017-causal-package-v1-"
SHA1_PATTERN: Final = re.compile(r"[0-9a-f]{40}")
SHA256_PATTERN: Final = re.compile(r"[0-9a-f]{64}")
GITHUB_COMPONENT_PATTERN: Final = re.compile(r"[A-Za-z0-9_.-]+")

REQUIRED_PACKAGE_COMPONENTS: Final = {
    "campaign-driver": "tools/run_experiment017_primary_sham_causal_campaign.py",
    "campaign-driver-tests": "tests/test_experiment017_primary_sham_causal_campaign.py",
    "aggregate-tool": (
        "tools/aggregate_experiment017_primary_sham_causal_followups.py"
    ),
    "aggregate-tool-tests": "tests/test_experiment017_primary_sham_causal_aggregate.py",
    "replay-verifier": "tools/verify_experiment017_primary_sham_causal_replays.py",
    "replay-verifier-tests": "tests/test_experiment017_primary_sham_causal_replay.py",
    "causal-shard-verifier": SHARD_VERIFIER_RELATIVE_PATH,
    "causal-shard-verifier-tests": SHARD_VERIFIER_TEST_RELATIVE_PATH,
    "restricted-fixed-state-optimality-certifier": (OPTIMALITY_CERTIFIER_RELATIVE_PATH),
    "restricted-fixed-state-optimality-certifier-tests": (
        OPTIMALITY_CERTIFIER_TEST_RELATIVE_PATH
    ),
    "external-anchor-verifier": VERIFIER_RELATIVE_PATH,
    "external-anchor-verifier-tests": EXTERNAL_ANCHOR_TEST_RELATIVE_PATH,
    "execution-package-verifier": (
        "tools/verify_experiment017_causal_execution_package_v1.py"
    ),
    "execution-package-verifier-tests": (
        "tests/test_experiment017_causal_execution_package_v1.py"
    ),
}

ANCHOR_CHECKS: Final = {
    "canonical_github_origin_bound": True,
    "exact_head_commit_bound": True,
    "exact_package_blob_bound": True,
    "github_lightweight_tag_resolved_twice": True,
    "package_and_anchor_self_hashes_are_integrity_only": True,
    "tracked_worktree_clean": True,
}
VERIFICATION_CHECKS: Final = {
    "anchor_and_package_end_reread_match": True,
    "canonical_anchor_authenticated": True,
    "github_ref_resolved_twice": True,
    "head_and_tracked_worktree_match": True,
    "package_blob_matches_live_receipt": True,
    "package_receipt_hashes_match": True,
}


class ExternalAnchorError(ValueError):
    """Raised when the external package anchor fails closed."""


@dataclass(frozen=True, slots=True)
class ExternalAnchorLayout:
    """Fixed repository paths used by one anchor."""

    root: Path
    anchor_relative_path: str
    package_receipt_relative_path: str
    verifier_relative_path: str

    @property
    def anchor_path(self) -> Path:
        return self.root / Path(self.anchor_relative_path)

    @property
    def package_receipt_path(self) -> Path:
        return self.root / Path(self.package_receipt_relative_path)


@dataclass(frozen=True, slots=True)
class GitCommandResult:
    """Bounded result returned by an injected or production Git runner."""

    returncode: int
    stdout: bytes
    stderr: bytes

    def __post_init__(self) -> None:
        if type(self.returncode) is not int:
            raise TypeError("Git returncode must be exactly int")
        if type(self.stdout) is not bytes or type(self.stderr) is not bytes:
            raise TypeError("Git stdout/stderr must be exactly bytes")


GitRunner = Callable[[tuple[str, ...]], GitCommandResult]
RepositoryURLValidator = Callable[[str], str]


def production_layout() -> ExternalAnchorLayout:
    return ExternalAnchorLayout(
        root=ROOT,
        anchor_relative_path=ANCHOR_RELATIVE_PATH,
        package_receipt_relative_path=PACKAGE_RECEIPT_RELATIVE_PATH,
        verifier_relative_path=VERIFIER_RELATIVE_PATH,
    )


def _uses_production_root(layout: ExternalAnchorLayout) -> bool:
    return layout.root.resolve(strict=True) == ROOT.resolve(strict=True)


def canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as error:
        raise ExternalAnchorError(
            "record is not canonical ASCII JSON encodable"
        ) from error


def sha256_bytes(data: bytes) -> str:
    if type(data) is not bytes:
        raise TypeError("data must be exactly bytes")
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def git_blob_sha1(data: bytes) -> str:
    if type(data) is not bytes:
        raise TypeError("blob data must be exactly bytes")
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()  # noqa: S324


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ExternalAnchorError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _parse_canonical_bytes(raw: bytes, *, context: str) -> dict[str, Any]:
    if type(raw) is not bytes or not raw:
        raise ExternalAnchorError(f"{context} is empty or not bytes")
    if not raw.endswith(b"\n") or raw.endswith(b"\r\n"):
        raise ExternalAnchorError(f"{context} must end in exactly one LF")
    body = raw[:-1]
    if body.endswith((b"\n", b"\r")):
        raise ExternalAnchorError(f"{context} has multiple trailing newlines")
    try:
        value = json.loads(
            body.decode("ascii"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda token: (_ for _ in ()).throw(
                ExternalAnchorError(f"{context} contains nonfinite JSON token {token}")
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ExternalAnchorError(f"{context} is not strict ASCII JSON") from error
    if type(value) is not dict:
        raise ExternalAnchorError(f"{context} must be a JSON object")
    if canonical_json_bytes(value) != body:
        raise ExternalAnchorError(f"{context} is not exact canonical ASCII JSON")
    return value


def _require_exact_keys(
    value: object,
    expected: set[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict or set(value) != expected:
        raise ExternalAnchorError(f"{context} does not have the exact key set")
    return value


def _require_sha256(value: object, *, context: str) -> str:
    if type(value) is not str or SHA256_PATTERN.fullmatch(value) is None:
        raise ExternalAnchorError(f"{context} must be a lowercase SHA-256 digest")
    return value


def _require_sha1(value: object, *, context: str) -> str:
    if type(value) is not str or SHA1_PATTERN.fullmatch(value) is None:
        raise ExternalAnchorError(
            f"{context} must be a lowercase 40-hex SHA-1 object id"
        )
    return value


def _safe_relative(relative: str, *, context: str) -> PurePosixPath:
    if type(relative) is not str:
        raise TypeError(f"{context} path must be exactly str")
    parsed = PurePosixPath(relative)
    if (
        parsed.is_absolute()
        or not parsed.parts
        or any(part in {"", ".", ".."} for part in parsed.parts)
        or "\\" in relative
        or parsed.as_posix() != relative
    ):
        raise ExternalAnchorError(f"{context} is not a canonical contained POSIX path")
    return parsed


def _contained_path(
    layout: ExternalAnchorLayout,
    relative: str,
    *,
    context: str,
    must_exist: bool,
) -> Path:
    parsed = _safe_relative(relative, context=context)
    root = layout.root.resolve(strict=True)
    candidate = root.joinpath(*parsed.parts)
    if must_exist:
        if candidate.is_symlink() or not candidate.is_file():
            raise ExternalAnchorError(f"{context} is missing, nonregular, or a symlink")
        resolved = candidate.resolve(strict=True)
    else:
        resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise ExternalAnchorError(f"{context} escapes repository root") from error
    return resolved


def _read_regular_bounded(
    path: Path,
    *,
    byte_limit: int,
    context: str,
) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ExternalAnchorError(f"{context} is missing, nonregular, or a symlink")
    before = path.stat()
    if before.st_size <= 0 or before.st_size > byte_limit:
        raise ExternalAnchorError(f"{context} exceeds its bounded byte range")
    raw = path.read_bytes()
    after = path.stat()
    if (
        len(raw) != before.st_size
        or before.st_size != after.st_size
        or before.st_mtime_ns != after.st_mtime_ns
    ):
        raise ExternalAnchorError(f"{context} changed during bounded read")
    return raw


def _canonical_github_url(value: str) -> str:
    if type(value) is not str:
        raise TypeError("repository URL must be exactly str")
    try:
        parsed = urlsplit(value)
        parsed_port = parsed.port
    except ValueError as error:
        raise ExternalAnchorError("GitHub URL is malformed") from error
    parts = parsed.path.split("/")
    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.netloc != "github.com"
        or parsed.username is not None
        or parsed.password is not None
        or parsed_port is not None
        or parsed.query
        or parsed.fragment
        or len(parts) != 3
        or parts[0] != ""
        or not parts[1]
        or not parts[2].endswith(".git")
    ):
        raise ExternalAnchorError(
            "production anchor requires credential-free canonical GitHub HTTPS URL"
        )
    owner = parts[1]
    repository = parts[2][:-4]
    if (
        GITHUB_COMPONENT_PATTERN.fullmatch(owner) is None
        or GITHUB_COMPONENT_PATTERN.fullmatch(repository) is None
        or owner in {".", ".."}
        or repository in {".", ".."}
    ):
        raise ExternalAnchorError("GitHub owner or repository name is invalid")
    canonical = f"https://github.com/{owner}/{repository}.git"
    if value != canonical:
        raise ExternalAnchorError("GitHub URL is not exact canonical form")
    return value


def _purpose_bound_tag(package_file_sha256: str) -> str:
    return TAG_PREFIX + _require_sha256(
        package_file_sha256,
        context="package receipt file SHA-256",
    )


def _subprocess_git_runner(layout: ExternalAnchorLayout) -> GitRunner:
    root = layout.root.resolve(strict=True)
    sterile_directory = tempfile.TemporaryDirectory(
        prefix="waferqeq-external-anchor-git-"
    )

    def run(arguments: tuple[str, ...]) -> GitCommandResult:
        if (
            type(arguments) is not tuple
            or not arguments
            or not all(type(item) is str and item for item in arguments)
        ):
            raise TypeError("Git arguments must be a nonempty string tuple")
        if arguments[0] not in {
            "cat-file",
            "config",
            "ls-remote",
            "ls-tree",
            "rev-parse",
            "status",
        }:
            raise ExternalAnchorError("Git command is outside the read-only allowlist")
        environment = {
            key: value
            for key, value in os.environ.items()
            if not key.upper().startswith("GIT_")
        }
        environment.update(
            {
                "GCM_INTERACTIVE": "Never",
                "GIT_CONFIG_COUNT": "0",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CEILING_DIRECTORIES": sterile_directory.name,
                "GIT_TERMINAL_PROMPT": "0",
            }
        )
        direct_remote_query = arguments[0] == "ls-remote"
        command = (
            ("git", *arguments)
            if direct_remote_query
            else ("git", "-C", str(root), *arguments)
        )
        working_directory = (
            Path(sterile_directory.name) if direct_remote_query else root
        )
        with (
            tempfile.TemporaryFile() as stdout_file,
            tempfile.TemporaryFile() as stderr_file,
        ):
            completed = subprocess.run(
                command,
                cwd=working_directory,
                env=environment,
                check=False,
                stdout=stdout_file,
                stderr=stderr_file,
                timeout=GIT_TIMEOUT_SECONDS,
            )
            stdout_size = os.fstat(stdout_file.fileno()).st_size
            stderr_size = os.fstat(stderr_file.fileno()).st_size
            if stdout_size > MAX_GIT_STDOUT_BYTES or stderr_size > MAX_GIT_STDERR_BYTES:
                raise ExternalAnchorError("Git subprocess output exceeds custody caps")
            stdout_file.seek(0)
            stderr_file.seek(0)
            return GitCommandResult(
                returncode=completed.returncode,
                stdout=stdout_file.read(MAX_GIT_STDOUT_BYTES + 1),
                stderr=stderr_file.read(MAX_GIT_STDERR_BYTES + 1),
            )

    return run


def _git_bytes(
    runner: GitRunner,
    arguments: tuple[str, ...],
    *,
    context: str,
    stdout_limit: int = MAX_GIT_STDOUT_BYTES,
) -> bytes:
    result = runner(arguments)
    if type(result) is not GitCommandResult:
        raise TypeError("injected Git runner must return GitCommandResult")
    GitCommandResult.__post_init__(result)
    if len(result.stdout) > stdout_limit or len(result.stderr) > MAX_GIT_STDERR_BYTES:
        raise ExternalAnchorError(f"{context} exceeds subprocess output caps")
    if result.returncode != 0 or result.stderr:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ExternalAnchorError(f"{context} failed: {detail}")
    return result.stdout


def _single_ascii_line(raw: bytes, *, context: str) -> str:
    if not raw.endswith(b"\n") or raw.endswith(b"\r\n"):
        raise ExternalAnchorError(f"{context} must return one LF-terminated line")
    body = raw[:-1]
    if not body or b"\n" in body or b"\r" in body:
        raise ExternalAnchorError(f"{context} returned multiple or empty lines")
    try:
        return body.decode("ascii")
    except UnicodeDecodeError as error:
        raise ExternalAnchorError(f"{context} returned non-ASCII bytes") from error


def _git_repository_state(
    layout: ExternalAnchorLayout,
    runner: GitRunner,
    repository_url_validator: RepositoryURLValidator,
) -> dict[str, str]:
    top_level = _single_ascii_line(
        _git_bytes(
            runner,
            ("rev-parse", "--show-toplevel"),
            context="Git repository root query",
            stdout_limit=4096,
        ),
        context="Git repository root query",
    )
    if Path(top_level).resolve(strict=True) != layout.root.resolve(strict=True):
        raise ExternalAnchorError("Git top-level differs from package repository")
    object_format = _single_ascii_line(
        _git_bytes(
            runner,
            ("rev-parse", "--show-object-format"),
            context="Git object-format query",
            stdout_limit=128,
        ),
        context="Git object-format query",
    )
    if object_format != GIT_OBJECT_FORMAT:
        raise ExternalAnchorError("Git object format must be exact sha1")
    commit = _require_sha1(
        _single_ascii_line(
            _git_bytes(
                runner,
                ("rev-parse", "--verify", "HEAD^{commit}"),
                context="Git HEAD commit query",
                stdout_limit=128,
            ),
            context="Git HEAD commit query",
        ),
        context="Git HEAD commit",
    )
    tracked_status = _git_bytes(
        runner,
        ("status", "--porcelain=v1", "--untracked-files=no"),
        context="Git tracked-worktree status",
        stdout_limit=MAX_GIT_STDERR_BYTES,
    )
    if tracked_status:
        raise ExternalAnchorError("tracked Git worktree is not clean")
    rewrite_query = runner(
        ("config", "--local", "--name-only", "--get-regexp", "^url\\.")
    )
    if type(rewrite_query) is not GitCommandResult:
        raise TypeError("injected Git runner must return GitCommandResult")
    GitCommandResult.__post_init__(rewrite_query)
    if (
        len(rewrite_query.stdout) > MAX_GIT_STDERR_BYTES
        or len(rewrite_query.stderr) > MAX_GIT_STDERR_BYTES
        or rewrite_query.stderr
        or rewrite_query.returncode not in {0, 1}
        or (rewrite_query.returncode == 1 and rewrite_query.stdout)
    ):
        raise ExternalAnchorError("local Git URL-rewrite audit failed closed")
    if rewrite_query.returncode == 0:
        raise ExternalAnchorError(
            "local url.* Git configuration is forbidden during external anchoring"
        )
    repository_url = repository_url_validator(
        _single_ascii_line(
            _git_bytes(
                runner,
                ("config", "--local", "--get-all", f"remote.{REMOTE_NAME}.url"),
                context="Git origin URL query",
                stdout_limit=4096,
            ),
            context="Git origin URL query",
        )
    )
    return {
        "commit_sha1": commit,
        "git_object_format": object_format,
        "repository_url": repository_url,
    }


def _remote_tag_commit(
    runner: GitRunner,
    *,
    repository_url: str,
    tag_ref: str,
) -> str:
    raw = _git_bytes(
        runner,
        (
            "ls-remote",
            "--refs",
            "--exit-code",
            repository_url,
            tag_ref,
        ),
        context="GitHub tag resolution",
        stdout_limit=4096,
    )
    line = _single_ascii_line(raw, context="GitHub tag resolution")
    parts = line.split("\t")
    if len(parts) != 2 or parts[1] != tag_ref:
        raise ExternalAnchorError(
            "GitHub tag resolution did not return the exact single full ref"
        )
    return _require_sha1(parts[0], context="GitHub tag commit")


def _package_receipt_binding(
    layout: ExternalAnchorLayout,
) -> tuple[bytes, dict[str, Any], dict[str, object]]:
    path = _contained_path(
        layout,
        layout.package_receipt_relative_path,
        context="causal package receipt",
        must_exist=True,
    )
    raw = _read_regular_bounded(
        path,
        byte_limit=MAX_PACKAGE_RECEIPT_BYTES,
        context="causal package receipt",
    )
    envelope = _parse_canonical_bytes(raw, context="causal package receipt")
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="causal package receipt envelope",
    )
    record = _require_exact_keys(
        envelope["record"],
        {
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
            "status",
            "version",
        },
        context="causal package receipt record",
    )
    record_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="causal package record SHA-256",
    )
    if (
        envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record_sha256 != sha256_record(record)
        or record["schema"] != PACKAGE_SCHEMA
        or type(record["version"]) is not int
        or record["version"] != VERSION
        or record["self_hash_security_scope"] != SELF_HASH_SCOPE
        or record["status"] != "outcome-free-causal-execution-package-sealed"
    ):
        raise ExternalAnchorError("causal package receipt identity changed")
    source_binding = _require_exact_keys(
        record["package_source_binding"],
        {
            "file_count",
            "files",
            "receipt_path_excluded",
            "runner_execution_source_closure_file_count",
            "runner_execution_source_closure_sha256",
            "schema",
            "source_binding_sha256",
            "source_binding_sha256_scope",
            "version",
        },
        context="causal package source binding",
    )
    files = source_binding["files"]
    source_body = {
        "file_count": source_binding["file_count"],
        "files": files,
        "receipt_path_excluded": source_binding["receipt_path_excluded"],
        "runner_execution_source_closure_file_count": source_binding[
            "runner_execution_source_closure_file_count"
        ],
        "runner_execution_source_closure_sha256": source_binding[
            "runner_execution_source_closure_sha256"
        ],
        "schema": source_binding["schema"],
        "version": source_binding["version"],
    }
    if (
        type(source_binding["file_count"]) is not int
        or source_binding["file_count"] != EXPECTED_PACKAGE_SOURCE_FILE_COUNT
        or type(files) is not list
        or len(files) != EXPECTED_PACKAGE_SOURCE_FILE_COUNT
        or source_binding["receipt_path_excluded"]
        != layout.package_receipt_relative_path
        or type(source_binding["runner_execution_source_closure_file_count"]) is not int
        or source_binding["runner_execution_source_closure_file_count"] != 65
        or _require_sha256(
            source_binding["runner_execution_source_closure_sha256"],
            context="runner execution source closure SHA-256",
        )
        != source_binding["runner_execution_source_closure_sha256"]
        or source_binding["schema"] != PACKAGE_SOURCE_BINDING_SCHEMA
        or type(source_binding["version"]) is not int
        or source_binding["version"] != VERSION
        or source_binding["source_binding_sha256_scope"]
        != "sha256-of-canonical-phase3-files-plus-runner-closure-v1"
        or _require_sha256(
            source_binding["source_binding_sha256"],
            context="package source-binding SHA-256",
        )
        != sha256_record(source_body)
    ):
        raise ExternalAnchorError(
            "causal package source-binding identity or denominator changed"
        )
    observed_components: list[tuple[str, str]] = []
    for item in files:
        component = _require_exact_keys(
            item,
            {"byte_count", "path", "role", "sha256"},
            context="causal package source component",
        )
        role = component["role"]
        relative = component["path"]
        if (
            type(role) is not str
            or not role
            or type(relative) is not str
            or type(component["byte_count"]) is not int
            or component["byte_count"] <= 0
        ):
            raise ExternalAnchorError("causal package source component is invalid")
        _safe_relative(relative, context=f"package-bound source {role}")
        retained_sha256 = _require_sha256(
            component["sha256"],
            context=f"package-bound source SHA-256 {role}",
        )
        observed_components.append((role, relative))
        source_path = _contained_path(
            layout,
            relative,
            context=f"package-bound source {role}",
            must_exist=True,
        )
        source_raw = _read_regular_bounded(
            source_path,
            byte_limit=MAX_PACKAGE_RECEIPT_BYTES,
            context=f"package-bound source {role}",
        )
        if component["byte_count"] != len(
            source_raw
        ) or retained_sha256 != sha256_bytes(source_raw):
            raise ExternalAnchorError(f"package-bound source drifted: {role}")
    if observed_components != list(REQUIRED_PACKAGE_COMPONENTS.items()):
        raise ExternalAnchorError(
            "causal package source roles, paths, or order differ from policy"
        )
    binding = {
        "file_byte_count": len(raw),
        "file_sha256": sha256_bytes(raw),
        "path": layout.package_receipt_relative_path,
        "record_sha256": record_sha256,
        "schema": PACKAGE_SCHEMA,
        "version": VERSION,
    }
    return raw, envelope, binding


def _package_blob_binding(
    layout: ExternalAnchorLayout,
    runner: GitRunner,
    *,
    commit_sha1: str,
    package_raw: bytes,
) -> dict[str, str]:
    relative = layout.package_receipt_relative_path
    tree_raw = _git_bytes(
        runner,
        ("ls-tree", "-z", commit_sha1, "--", relative),
        context="Git package-receipt tree lookup",
        stdout_limit=4096,
    )
    if not tree_raw.endswith(b"\0") or tree_raw.count(b"\0") != 1:
        raise ExternalAnchorError("Git tree lookup did not return exactly one entry")
    entry = tree_raw[:-1]
    try:
        metadata, retained_path = entry.split(b"\t", maxsplit=1)
        mode, object_type, object_sha1 = metadata.decode("ascii").split(" ")
        path_text = retained_path.decode("utf-8")
    except (ValueError, UnicodeDecodeError) as error:
        raise ExternalAnchorError("Git tree entry is malformed") from error
    if (
        mode != PACKAGE_BLOB_MODE
        or object_type != "blob"
        or path_text != relative
        or _require_sha1(object_sha1, context="package blob object id")
        != git_blob_sha1(package_raw)
    ):
        raise ExternalAnchorError(
            "Git source commit does not bind the exact regular package blob"
        )
    committed = _git_bytes(
        runner,
        ("cat-file", "blob", f"{commit_sha1}:{relative}"),
        context="Git committed package receipt read",
        stdout_limit=MAX_PACKAGE_RECEIPT_BYTES,
    )
    if committed != package_raw:
        raise ExternalAnchorError(
            "Git committed package receipt differs from live receipt bytes"
        )
    return {
        "blob_mode": mode,
        "blob_object_sha1": object_sha1,
    }


def _build_anchor_record(
    layout: ExternalAnchorLayout,
    *,
    git_runner: GitRunner,
    repository_url_validator: RepositoryURLValidator,
) -> dict[str, object]:
    package_raw, _package_envelope, package = _package_receipt_binding(layout)
    verifier_path = _contained_path(
        layout,
        layout.verifier_relative_path,
        context="external anchor verifier source",
        must_exist=True,
    )
    verifier_raw = _read_regular_bounded(
        verifier_path,
        byte_limit=MAX_PACKAGE_RECEIPT_BYTES,
        context="external anchor verifier source",
    )
    initial_state = _git_repository_state(
        layout,
        git_runner,
        repository_url_validator,
    )
    tag_ref = _purpose_bound_tag(package["file_sha256"])
    first_remote_commit = _remote_tag_commit(
        git_runner,
        repository_url=initial_state["repository_url"],
        tag_ref=tag_ref,
    )
    if first_remote_commit != initial_state["commit_sha1"]:
        raise ExternalAnchorError(
            "GitHub lightweight tag does not resolve to exact local HEAD"
        )
    blob = _package_blob_binding(
        layout,
        git_runner,
        commit_sha1=initial_state["commit_sha1"],
        package_raw=package_raw,
    )
    second_remote_commit = _remote_tag_commit(
        git_runner,
        repository_url=initial_state["repository_url"],
        tag_ref=tag_ref,
    )
    final_state = _git_repository_state(
        layout,
        git_runner,
        repository_url_validator,
    )
    final_package_raw, _final_envelope, final_package = _package_receipt_binding(layout)
    final_verifier_raw = _read_regular_bounded(
        verifier_path,
        byte_limit=MAX_PACKAGE_RECEIPT_BYTES,
        context="external anchor verifier source",
    )
    if (
        second_remote_commit != first_remote_commit
        or final_state != initial_state
        or final_package_raw != package_raw
        or final_package != package
        or final_verifier_raw != verifier_raw
    ):
        raise ExternalAnchorError(
            "GitHub tag, Git state, package, or verifier changed during anchoring"
        )
    return {
        "checks": dict(ANCHOR_CHECKS),
        "claim_boundary": {
            "anchor_self_hash_establishes_authenticity": False,
            "external_github_ref_and_content_addressed_commit_required": True,
            "outcome_roots_required_outside_repository": True,
            "package_self_hash_establishes_authenticity": False,
            "tracked_worktree_must_remain_clean": True,
        },
        "external_git": {
            "commit_sha1": initial_state["commit_sha1"],
            "git_object_format": initial_state["git_object_format"],
            "provider": "github",
            "ref": tag_ref,
            "ref_kind": "lightweight-tag",
            "remote_name": REMOTE_NAME,
            "remote_resolution_count": 2,
            "repository_url": initial_state["repository_url"],
        },
        "package_receipt": package,
        "schema": ANCHOR_SCHEMA,
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "source_commit_binding": {
            "head_must_equal_commit": True,
            "package_blob_mode": blob["blob_mode"],
            "package_blob_object_sha1": blob["blob_object_sha1"],
            "package_receipt_path": layout.package_receipt_relative_path,
            "tracked_worktree_clean_ignoring_untracked": True,
        },
        "status": "externally-anchored-github-package-commit",
        "verifier_source": {
            "path": layout.verifier_relative_path,
            "sha256": sha256_bytes(verifier_raw),
        },
        "version": VERSION,
    }


def build_anchor_candidate_envelope(
    *,
    layout: ExternalAnchorLayout | None = None,
    git_runner: GitRunner | None = None,
    repository_url_validator: RepositoryURLValidator | None = None,
) -> dict[str, object]:
    """Build but never write the anchor, after the remote tag already exists."""

    selected = production_layout() if layout is None else layout
    if type(selected) is not ExternalAnchorLayout:
        raise TypeError("layout must be exactly ExternalAnchorLayout")
    if _uses_production_root(selected) and selected != production_layout():
        raise ExternalAnchorError(
            "production repository requires the exact canonical anchor layout"
        )
    if _uses_production_root(selected) and (
        git_runner is not None or repository_url_validator is not None
    ):
        raise ExternalAnchorError(
            "dependency injection is forbidden for the production repository"
        )
    anchor_path = _contained_path(
        selected,
        selected.anchor_relative_path,
        context="external anchor receipt",
        must_exist=False,
    )
    if anchor_path.exists() or anchor_path.is_symlink():
        raise ExternalAnchorError(
            "anchor candidate emission refuses an existing anchor receipt"
        )
    if repository_url_validator is not None and git_runner is None:
        raise ExternalAnchorError(
            "custom repository policy requires an injected Git runner"
        )
    runner = _subprocess_git_runner(selected) if git_runner is None else git_runner
    validator = (
        _canonical_github_url
        if repository_url_validator is None
        else repository_url_validator
    )
    record = _build_anchor_record(
        selected,
        git_runner=runner,
        repository_url_validator=validator,
    )
    if anchor_path.exists() or anchor_path.is_symlink():
        raise ExternalAnchorError("anchor receipt appeared during candidate emission")
    return {
        "record": record,
        "record_sha256": sha256_record(record),
        "record_sha256_scope": RECORD_SHA256_SCOPE,
    }


def anchor_candidate_bytes(
    *,
    layout: ExternalAnchorLayout | None = None,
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


def _verification_record(
    *,
    anchor_raw: bytes,
    anchor_envelope: Mapping[str, Any],
    expected_record: Mapping[str, Any],
) -> dict[str, object]:
    external_git = expected_record["external_git"]
    package = expected_record["package_receipt"]
    verifier = expected_record["verifier_source"]
    return {
        "anchor_file_sha256": sha256_bytes(anchor_raw),
        "anchor_record_sha256": anchor_envelope["record_sha256"],
        "checks": dict(VERIFICATION_CHECKS),
        "external_verifier_source_sha256": verifier["sha256"],
        "github_repository_url": external_git["repository_url"],
        "github_tag_ref": external_git["ref"],
        "package_receipt_file_sha256": package["file_sha256"],
        "package_receipt_record_sha256": package["record_sha256"],
        "schema": VERIFICATION_SCHEMA,
        "source_commit_sha1": external_git["commit_sha1"],
        "status": "verified-external-github-package-anchor",
        "version": VERSION,
    }


def verify_external_anchor(
    anchor_path: Path,
    *,
    layout: ExternalAnchorLayout | None = None,
    git_runner: GitRunner | None = None,
    repository_url_validator: RepositoryURLValidator | None = None,
) -> dict[str, object]:
    """Verify retained anchor, remote tag, HEAD, and committed package bytes."""

    selected = production_layout() if layout is None else layout
    if type(selected) is not ExternalAnchorLayout:
        raise TypeError("layout must be exactly ExternalAnchorLayout")
    if _uses_production_root(selected) and selected != production_layout():
        raise ExternalAnchorError(
            "production repository requires the exact canonical anchor layout"
        )
    if _uses_production_root(selected) and (
        git_runner is not None or repository_url_validator is not None
    ):
        raise ExternalAnchorError(
            "dependency injection is forbidden for the production repository"
        )
    if anchor_path.is_symlink() or not anchor_path.is_file():
        raise ExternalAnchorError(
            "external anchor is missing, nonregular, or a symlink"
        )
    supplied = anchor_path.resolve(strict=True)
    expected = selected.anchor_path.resolve(strict=False)
    if supplied != expected:
        raise ExternalAnchorError("anchor path differs from fixed package layout")
    if repository_url_validator is not None and git_runner is None:
        raise ExternalAnchorError(
            "custom repository policy requires an injected Git runner"
        )
    anchor_raw = _read_regular_bounded(
        supplied,
        byte_limit=MAX_ANCHOR_BYTES,
        context="external anchor receipt",
    )
    envelope = _parse_canonical_bytes(
        anchor_raw,
        context="external anchor receipt",
    )
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="external anchor envelope",
    )
    record = _require_exact_keys(
        envelope["record"],
        {
            "checks",
            "claim_boundary",
            "external_git",
            "package_receipt",
            "schema",
            "self_hash_security_scope",
            "source_commit_binding",
            "status",
            "verifier_source",
            "version",
        },
        context="external anchor record",
    )
    record_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="external anchor record SHA-256",
    )
    if (
        envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record_sha256 != sha256_record(record)
        or record["schema"] != ANCHOR_SCHEMA
        or record["self_hash_security_scope"] != SELF_HASH_SCOPE
        or record["status"] != "externally-anchored-github-package-commit"
        or record["version"] != VERSION
    ):
        raise ExternalAnchorError("external anchor identity or record hash changed")
    runner = _subprocess_git_runner(selected) if git_runner is None else git_runner
    validator = (
        _canonical_github_url
        if repository_url_validator is None
        else repository_url_validator
    )
    expected_record = _build_anchor_record(
        selected,
        git_runner=runner,
        repository_url_validator=validator,
    )
    if record != expected_record:
        raise ExternalAnchorError(
            "retained anchor differs from live GitHub/package verification"
        )
    final_anchor_raw = _read_regular_bounded(
        supplied,
        byte_limit=MAX_ANCHOR_BYTES,
        context="external anchor receipt",
    )
    if final_anchor_raw != anchor_raw:
        raise ExternalAnchorError("external anchor changed during verification")
    return _verification_record(
        anchor_raw=anchor_raw,
        anchor_envelope=envelope,
        expected_record=expected_record,
    )


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Emit or verify the separately retained GitHub anchor for the "
            "Experiment 017 causal package without creating refs or outcomes."
        )
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--emit-candidate",
        action="store_true",
        help=(
            "emit an anchor candidate only after the exact purpose-bound "
            "lightweight tag already resolves remotely"
        ),
    )
    mode.add_argument(
        "--anchor",
        type=Path,
        help="verify the fixed retained external anchor receipt",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        if arguments.emit_candidate:
            output = anchor_candidate_bytes()
        else:
            output = (
                canonical_json_bytes(verify_external_anchor(arguments.anchor)) + b"\n"
            )
        sys.stdout.buffer.write(output)
        return 0
    except (
        ExternalAnchorError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        sys.stderr.write(f"external causal anchor verification failed: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "ExternalAnchorError",
    "ExternalAnchorLayout",
    "GitCommandResult",
    "anchor_candidate_bytes",
    "build_anchor_candidate_envelope",
    "canonical_json_bytes",
    "git_blob_sha1",
    "production_layout",
    "sha256_bytes",
    "sha256_record",
    "verify_external_anchor",
]
