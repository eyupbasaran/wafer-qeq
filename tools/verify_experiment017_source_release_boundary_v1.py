#!/usr/bin/env python3
"""Verify a prospective Experiment 017 source-release boundary without writes.

This verifier is deliberately a candidate-side, read-only control.  It accepts
only an explicit G0 source inventory and the canonical causal-runner plan; it
does not discover files, stage Git paths, create receipts, or express an owner
release decision.

The frozen functional denominator remains 85 files:

* 66 causal-runner-v2 files;
* 14 phase3-v2 files; and
* five sealed-portfolio-v1 files.

The v2 protocol builder remains the one nonfunctional member of the 86-file
scientific dependency set. The complete boundary additionally requires the
self-audit chain, its focused tests, byte-preserved v1 lineage sources,
deterministic package markers, the canonical Linux runner plan, the validation
lock, and .gitattributes.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from typing import Any, Final
import unicodedata


sys.dont_write_bytecode = True

ROOT: Final = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import audit_git_staging_allowlist_v1 as staging_auditor  # noqa: E402
from tools import build_experiment017_g0_source_controls_v1 as g0  # noqa: E402


SCHEMA: Final = "waferqeq.experiment017-source-release-boundary-verification"
VERSION: Final = 1
VISIBILITIES: Final = frozenset({"internal", "private", "public"})
MANDATORY_PROTOCOL_BUILDER_PATH: Final = staging_auditor.MANDATORY_PROTOCOL_BUILDER_PATH
MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT: Final = (
    staging_auditor.MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT
)
MINIMUM_BOUNDARY_FILE_COUNT: Final = staging_auditor.MINIMUM_BOUNDARY_FILE_COUNT
THIRD_PARTY_PATH: Final = "THIRD_PARTY.json"
RELEASE_SCOPE: Final = "whole-repository-source-only"
INVENTORY_SHA256_SCOPE: Final = "sha256-of-exact-canonical-g0-source-inventory-bytes-v1"
RUNNER_PLAN_SHA256_SCOPE: Final = (
    "sha256-of-exact-canonical-causal-runner-plan-bytes-v2"
)
CLAIM_BOUNDARY: Final = (
    "technical-source-boundary-verification-only;"
    "not-a-legal-clearance-owner-release-decision-or-scientific-result"
)
MANDATORY_SUPPORT_PATHS: Final = staging_auditor.MANDATORY_BOUNDARY_SUPPORT_PATHS
MANDATORY_SUPPORT_CLASSIFICATIONS: Final = (
    staging_auditor.MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS
)

ALLOWED_CLASSIFICATIONS: Final = frozenset(
    {
        "build-metadata",
        "documentation",
        "functional-source",
        "project-source",
        "project-test",
        "release-metadata",
        "sealed-portfolio-evidence",
        "source-custody-evidence",
        "source-custody-support",
        "source-custody-test",
        "source-custody-tool",
        "third-party-license",
        "third-party-source",
        "workflow-source",
    }
)
FUNCTIONAL_CLASSIFICATIONS: Final = {
    g0.RUNNER_CLOSURE_ID: "functional-source",
    g0.PHASE3_CLOSURE_ID: "functional-source",
    g0.PORTFOLIO_CLOSURE_ID: "sealed-portfolio-evidence",
}

PREREGISTRATION_CORRECTION_PATHS: Final = frozenset(
    {
        (
            "post_run_corrections/"
            "experiment017_primary_sham_preregistration_readme_v1/README.md"
        ),
        (
            "post_run_corrections/"
            "experiment017_primary_sham_preregistration_readme_v1/correction.json"
        ),
    }
)
PORTFOLIO_PATHS: Final = frozenset(g0.PORTFOLIO_ROLE_PATHS.values())
PUBLIC_PREFIX_EXCEPTIONS: Final = PREREGISTRATION_CORRECTION_PATHS | PORTFOLIO_PATHS

HISTORICAL_PRIVATE_EXACT_PATHS: Final = frozenset(
    {
        ("experiments/017_a2_critical_pair_development/compiler_cohort_freeze_v1.json"),
        (
            "experiments/017_a2_critical_pair_development/"
            "compiler_cohort_freeze_verification_v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_followup_protocol_verification_v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_masked_execution_preflight_v1.json"
        ),
    }
)
ALWAYS_DENIED_EXACT_PATHS: Final = frozenset(
    {
        *g0.CONTROL_PATHS,
        *g0.ANCHOR_PATHS,
        *staging_auditor.BUILT_IN_PROHIBITED_EXACT_PATHS,
        *HISTORICAL_PRIVATE_EXACT_PATHS,
        g0.PACKAGE_RECEIPT_PATH,
        ("data/generated/lammps-reaxff-cho105-exact-v1/manifest.json"),
        ("data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz"),
        ("data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz"),
        "dist/wafer-qeq-m4-v2-20260725.tar.gz",
        (
            "evidence/gate-e/campaign-v4/"
            "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
        ),
    }
)
PUBLIC_DENIED_EXACT_PATHS: Final = frozenset(
    {
        "experiments/005_reaxff_trajectory/generate.py",
        "src/waferqeq/lammps_export.py",
        "src/waferqeq/reaxff_qeq.py",
    }
)
ALWAYS_DENIED_PREFIXES: Final = (
    ".git/",
    ".mypy_cache/",
    ".pytest_cache/",
    ".ruff_cache/",
    ".tox/",
    ".venv/",
    "__pycache__/",
    "build/",
    "data/generated/",
    "data/raw/",
    "dist/",
    "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/",
    "results/",
)
PUBLIC_DENIED_PREFIXES: Final = (
    "diagnostics/",
    "evidence/",
    "post_run_corrections/",
    "provenance/source_blobs/",
)
DENIED_COMPONENTS: Final = frozenset(
    {
        ".aws",
        ".git",
        ".ssh",
        "__pycache__",
        "out",
        "results",
        "simfab_traces",
        "worktree",
    }
)
DENIED_BASENAMES: Final = frozenset(
    {
        *staging_auditor.BUILT_IN_PROHIBITED_BASENAMES,
        ".coverage",
        "sim.log",
        "sim_stats.json",
        "simconfig.json",
    }
)
DENIED_SUFFIXES: Final = (
    *staging_auditor.BUILT_IN_PROHIBITED_SUFFIXES,
    ".7z",
    ".a",
    ".bin",
    ".bz2",
    ".db",
    ".dll",
    ".dylib",
    ".elf",
    ".exe",
    ".gif",
    ".gz",
    ".inventory",
    ".jpeg",
    ".jpg",
    ".log",
    ".npy",
    ".npz",
    ".o",
    ".pdf",
    ".png",
    ".rar",
    ".sif",
    ".so",
    ".sqlite",
    ".sqlite3",
    ".tar",
    ".tgz",
    ".tiff",
    ".webp",
    ".xz",
    ".zip",
    ".zst",
)

MAGIC_PREFIXES: Final = (
    (b"\x7fELF", "ELF"),
    (b"\x1f\x8b", "gzip"),
    (b"PK\x03\x04", "ZIP"),
    (b"PK\x05\x06", "ZIP"),
    (b"PK\x07\x08", "ZIP"),
    (b"7z\xbc\xaf\x27\x1c", "7-Zip"),
    (b"Rar!\x1a\x07", "RAR"),
    (b"%PDF-", "PDF"),
    (b"\x89PNG\r\n\x1a\n", "PNG"),
    (b"\xff\xd8\xff", "JPEG"),
    (b"SQLite format 3\x00", "SQLite"),
    (b"\x93NUMPY", "NumPy"),
    (b"BZh", "bzip2"),
    (b"\xfd7zXZ\x00", "XZ"),
    (b"\x28\xb5\x2f\xfd", "Zstandard"),
)
STRONG_SECRET_PATTERNS: Final = (
    (re.compile(rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"), "private-key PEM"),
    (re.compile(rb"(?<![A-Z0-9])AKIA[0-9A-Z]{16}(?![A-Z0-9])"), "AWS access key"),
    (
        re.compile(
            rb"(?m)^(?:ssh-rsa|ssh-ed25519|ecdsa-sha2-nistp\d+) [A-Za-z0-9+/=]+"
        ),
        "SSH key",
    ),
)
LOCAL_PATH_PATTERNS: Final = (
    re.compile(r"(?i)(?<![A-Za-z0-9_])/[Hh]ome/[A-Za-z0-9._-]+/"),
    re.compile(r"(?i)(?<![A-Za-z0-9_])/[Uu]sers/[A-Za-z0-9._-]+/"),
    re.compile(r"(?i)(?<![A-Za-z0-9_])[A-Z]:[\\/]+Users[\\/]+[^\\/\s]+"),
    re.compile(r"(?i)\bip-172-(?:1[6-9]|2[0-9]|3[01])-[0-9-]+\b"),
)
IPV4_TOKEN_RE: Final = re.compile(r"(?<![0-9.])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9.])")
PRIVACY_TEXT_SUFFIXES: Final = frozenset(
    {".csv", ".json", ".md", ".rst", ".toml", ".txt", ".yaml", ".yml"}
)
SENSITIVE_JSON_KEYS: Final = frozenset(
    {
        "absolute_path",
        "access_key",
        "api_key",
        "authorization",
        "aws_access_key_id",
        "aws_secret_access_key",
        "client_secret",
        "credential",
        "credentials",
        "cwd",
        "home",
        "host",
        "hostname",
        "ip",
        "ip_address",
        "ipv4",
        "password",
        "private_key",
        "public_address",
        "public_ip",
        "secret",
        "secret_key",
        "token",
        "user",
        "username",
    }
)
REDACTED_VALUES: Final = frozenset(
    {
        "",
        "<redacted>",
        "false",
        "none",
        "not-recorded",
        "null",
        "redacted",
        "sanitized",
        "unset",
    }
)
THIRD_PARTY_KEYS: Final = frozenset(
    {
        "audit_date_utc",
        "project_license",
        "release_blockers",
        "release_state",
        "restricted_artifacts",
        "schema",
        "schema_version",
        "source_reviews",
        "third_party_components",
    }
)
PROJECT_LICENSE_KEYS: Final = frozenset(
    {"cleared_for_external_distribution", "path", "status"}
)
THIRD_PARTY_COMPONENT_KEYS: Final = frozenset(
    {
        "files",
        "id",
        "kind",
        "release_blocking",
        "repository_policy",
        "review_status",
        "upstream",
    }
)
SOURCE_REVIEW_KEYS: Final = frozenset(
    {
        "evidence",
        "id",
        "kind",
        "local_files",
        "release_blocking",
        "required_resolution",
        "review_status",
    }
)
RESTRICTED_ARTIFACT_KEYS: Final = frozenset(
    {
        "availability",
        "evidence",
        "files",
        "id",
        "kind",
        "release_blocking",
        "required_resolution",
        "review_status",
    }
)
THIRD_PARTY_FILE_KEYS: Final = frozenset(
    {"bytes", "path", "presence_policy", "role", "sha256"}
)
RELEASE_BLOCKER_KEYS: Final = frozenset({"id", "status", "summary"})
PUBLIC_RELEASE_STATES: Final = frozenset(
    {
        "approved",
        "cleared",
        "cleared-for-external-distribution",
        "source-release-approved",
    }
)
PUBLIC_LICENSE_STATUSES: Final = frozenset({"approved", "cleared", "selected"})
THIRD_PARTY_SOURCE_CLASSIFICATIONS: Final = frozenset(
    {"third-party-license", "third-party-source"}
)
MAX_JSON_DEPTH: Final = 64
MAX_JSON_NODES: Final = 1_000_000
MAX_JSON_BYTES: Final = 16 * 1024 * 1024
MAX_INTEGER_DIGITS: Final = 20
MAX_FLOAT_TOKEN_LENGTH: Final = 128
MAX_FLOAT_DIGITS: Final = 40
MAX_EXPONENT_DIGITS: Final = 4


class BoundaryError(ValueError):
    """Raised when a candidate source boundary violates a fixed policy."""


@dataclass(frozen=True)
class BoundaryResult:
    """Validated, deterministic candidate-boundary summary."""

    classification_counts: Mapping[str, int]
    file_count: int
    functional_file_count: int
    inventory_sha256: str
    public_release_policy_satisfied: bool
    runner_plan_sha256: str
    support_file_count: int
    visibility: str

    def record(self) -> dict[str, Any]:
        public = self.visibility == "public"
        return {
            "claim_boundary": CLAIM_BOUNDARY,
            "classification_counts": dict(sorted(self.classification_counts.items())),
            "file_count": self.file_count,
            "functional_file_count": self.functional_file_count,
            "inventory_sha256": self.inventory_sha256,
            "inventory_sha256_scope": INVENTORY_SHA256_SCOPE,
            "legal_clearance_claimed": False,
            "mandatory_support_paths": list(MANDATORY_SUPPORT_PATHS),
            "minimum_boundary_file_count": MINIMUM_BOUNDARY_FILE_COUNT,
            "minimum_scientific_dependency_file_count": (
                MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT
            ),
            "protocol_builder_is_nonfunctional_support": True,
            "release_scope": RELEASE_SCOPE,
            "public_release_policy_satisfied": (self.public_release_policy_satisfied),
            "runner_plan_sha256": self.runner_plan_sha256,
            "runner_plan_sha256_scope": RUNNER_PLAN_SHA256_SCOPE,
            "schema": SCHEMA,
            "status": (
                "verified-public-policy-source-candidate"
                if public
                else "verified-internal-source-candidate-not-public-clearance"
            ),
            "support_file_count": self.support_file_count,
            "version": VERSION,
            "visibility": self.visibility,
        }


def _boundary_error(error: Exception) -> BoundaryError:
    return BoundaryError(str(error))


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise BoundaryError(f"duplicate JSON key: {key!r}")
        value[key] = item
    return value


def _reject_constant(token: str) -> None:
    raise BoundaryError(f"non-finite JSON is forbidden: {token}")


def _bounded_integer(token: str) -> int:
    if len(token.lstrip("-")) > MAX_INTEGER_DIGITS:
        raise BoundaryError("JSON integer exceeds the digit limit")
    return int(token)


def _bounded_decimal(token: str) -> Decimal:
    mantissa, marker, exponent = token.lower().partition("e")
    digits = sum(character.isdigit() for character in mantissa)
    if (
        len(token) > MAX_FLOAT_TOKEN_LENGTH
        or digits > MAX_FLOAT_DIGITS
        or (marker and len(exponent.lstrip("+-")) > MAX_EXPONENT_DIGITS)
    ):
        raise BoundaryError("JSON floating-point token exceeds its numeric budget")
    try:
        value = Decimal(token)
    except InvalidOperation as error:
        raise BoundaryError("JSON floating-point token is invalid") from error
    if not value.is_finite():
        raise BoundaryError("non-finite JSON floating-point value is forbidden")
    return value


def _lexical_json_budget(text: str, *, context: str) -> None:
    depth = 0
    nodes = 1
    in_string = False
    escaped = False
    for character in text:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            in_string = True
        elif character in "[{":
            depth += 1
            nodes += 1
            if depth > MAX_JSON_DEPTH:
                raise BoundaryError(f"{context} exceeds the JSON depth limit")
        elif character in "]}":
            depth -= 1
            if depth < 0:
                raise BoundaryError(f"{context} has unbalanced JSON structure")
        elif character == ",":
            nodes += 1
        if nodes > MAX_JSON_NODES:
            raise BoundaryError(f"{context} exceeds the JSON node limit")
    if in_string or depth != 0:
        raise BoundaryError(f"{context} has unterminated JSON structure")


def _parse_json(raw: bytes, *, context: str) -> Any:
    if not raw or len(raw) > MAX_JSON_BYTES:
        raise BoundaryError(f"{context} is empty or exceeds its JSON byte limit")
    try:
        text = raw.decode("utf-8")
        _lexical_json_budget(text, context=context)
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_bounded_decimal,
            parse_int=_bounded_integer,
        )
    except BoundaryError:
        raise
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        OverflowError,
        RecursionError,
        ValueError,
    ) as error:
        raise BoundaryError(f"{context} is not strict UTF-8 JSON") from error
    _validate_json_shape(value, context=context)
    return value


def _validate_json_shape(value: Any, *, context: str) -> None:
    pending: list[tuple[Any, int]] = [(value, 0)]
    count = 0
    while pending:
        current, depth = pending.pop()
        count += 1
        if count > MAX_JSON_NODES:
            raise BoundaryError(f"{context} exceeds the JSON node limit")
        if depth > MAX_JSON_DEPTH:
            raise BoundaryError(f"{context} exceeds the JSON depth limit")
        if type(current) is dict:
            pending.extend((item, depth + 1) for item in current.values())
        elif type(current) is list:
            pending.extend((item, depth + 1) for item in current)


def _canonical_path(value: object, *, context: str) -> str:
    try:
        return staging_auditor._canonical_relative_path(value, context=context)
    except staging_auditor.AuditError as error:
        raise BoundaryError(str(error)) from error


def _parse_inventory(raw: bytes) -> list[g0.InventoryEntry]:
    try:
        entries = g0._parse_inventory(raw)
    except g0.G0BuildError as error:
        raise _boundary_error(error) from error
    folded: dict[str, str] = {}
    for entry in entries:
        key = unicodedata.normalize("NFC", entry.path).casefold()
        previous = folded.setdefault(key, entry.path)
        if previous != entry.path:
            raise BoundaryError(
                "source inventory contains a case or Unicode path alias: "
                f"{previous!r}, {entry.path!r}"
            )
        if entry.classification not in ALLOWED_CLASSIFICATIONS:
            raise BoundaryError(
                "source inventory classification is not in the fixed allowlist: "
                f"{entry.classification!r}"
            )
    return entries


def _snapshot_external(path: Path, *, context: str) -> tuple[bytes, tuple[int, ...]]:
    try:
        return g0._snapshot_external_file(path, context=context)
    except g0.G0BuildError as error:
        raise _boundary_error(error) from error


def _snapshot_source(
    repository: Path,
    entry: g0.InventoryEntry,
) -> g0.FileSnapshot:
    try:
        snapshot = g0._snapshot_repository_file(
            repository,
            entry.path,
            git_mode=entry.git_mode,
        )
    except g0.G0BuildError as error:
        raise _boundary_error(error) from error
    if snapshot.byte_count != entry.byte_count or snapshot.sha256 != entry.sha256:
        raise BoundaryError(
            f"source bytes differ from explicit inventory: {entry.path!r}"
        )
    return snapshot


def _component_denied(path: str) -> str | None:
    for component in PurePosixPath(path).parts:
        if component.casefold() in DENIED_COMPONENTS:
            return component
        if component.casefold().startswith("out-"):
            return component
    return None


def _enforce_path_policy(path: str, *, visibility: str) -> None:
    folded = path.casefold()
    basename = PurePosixPath(folded).name
    if folded in ALWAYS_DENIED_EXACT_PATHS:
        raise BoundaryError(f"nonoverridable exact-path denial: {path!r}")
    if any(folded.startswith(prefix) for prefix in ALWAYS_DENIED_PREFIXES):
        raise BoundaryError(f"nonoverridable prefix denial: {path!r}")
    component = _component_denied(path)
    if component is not None:
        raise BoundaryError(
            f"nonoverridable denied path component {component!r}: {path!r}"
        )
    if basename in DENIED_BASENAMES:
        raise BoundaryError(f"nonoverridable denied basename: {path!r}")
    if folded.endswith(DENIED_SUFFIXES):
        raise BoundaryError(f"nonoverridable denied source suffix: {path!r}")
    if visibility == "public":
        if folded in PUBLIC_DENIED_EXACT_PATHS:
            raise BoundaryError(f"unresolved public source path: {path!r}")
        if path not in PUBLIC_PREFIX_EXCEPTIONS and any(
            folded.startswith(prefix) for prefix in PUBLIC_DENIED_PREFIXES
        ):
            raise BoundaryError(f"public source prefix is not reviewed: {path!r}")


def _scan_magic(path: str, raw: bytes) -> None:
    for prefix, identifier in MAGIC_PREFIXES:
        if raw.startswith(prefix):
            raise BoundaryError(
                f"{identifier} file magic is forbidden in source custody: {path!r}"
            )
    if b"\x00" in raw:
        raise BoundaryError(f"NUL-bearing binary content is forbidden: {path!r}")


def _scan_strong_secrets(path: str, raw: bytes) -> None:
    for pattern, identifier in STRONG_SECRET_PATTERNS:
        if pattern.search(raw) is not None:
            raise BoundaryError(
                f"{identifier} material appears in source content: {path!r}"
            )


def _scan_local_paths(path: str, text: str) -> None:
    for pattern in LOCAL_PATH_PATTERNS:
        if pattern.search(text) is not None:
            raise BoundaryError(
                f"local user, host, or absolute path appears in source: {path!r}"
            )


def _scan_global_ipv4(path: str, text: str) -> None:
    for match in IPV4_TOKEN_RE.finditer(text):
        try:
            address = ipaddress.IPv4Address(match.group(0))
        except ipaddress.AddressValueError:
            continue
        if address.is_global and not address.is_multicast and not address.is_reserved:
            raise BoundaryError(
                f"globally routable IPv4 literal appears in source: {path!r}"
            )


def _sensitive_json_value(key: str, value: Any) -> bool:
    if value is None or value is False:
        return False
    if type(value) is str:
        return value.strip().casefold() not in REDACTED_VALUES
    if type(value) in {list, dict}:
        return bool(value)
    return True


def _string_is_address(value: str) -> bool:
    try:
        ipaddress.ip_address(value.strip("[]"))
    except ValueError:
        return False
    return True


def _scan_json_privacy(path: str, value: Any) -> None:
    pending = [value]
    while pending:
        current = pending.pop()
        if type(current) is dict:
            schema = current.get("schema")
            if type(schema) is str and schema in g0.FORBIDDEN_ARTIFACT_SCHEMAS:
                raise BoundaryError(
                    f"production outcome/custody schema appears in {path!r}: {schema!r}"
                )
            for key, item in current.items():
                normalized = key.strip().casefold().replace("-", "_")
                if normalized in SENSITIVE_JSON_KEYS and _sensitive_json_value(
                    normalized, item
                ):
                    if (
                        normalized not in {"host", "ip", "ip_address", "ipv4"}
                        or type(item) is not str
                        or _string_is_address(item)
                        or item.strip()
                    ):
                        raise BoundaryError(
                            f"privacy-risk JSON field {key!r} appears in {path!r}"
                        )
                pending.append(item)
        elif type(current) is list:
            pending.extend(current)
        elif type(current) is str:
            _scan_local_paths(path, current)


def _scan_content(path: str, raw: bytes) -> None:
    _scan_magic(path, raw)
    _scan_strong_secrets(path, raw)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise BoundaryError(f"source is not strict UTF-8 text: {path!r}") from error
    _scan_global_ipv4(path, text)
    suffix = PurePosixPath(path).suffix.casefold()
    if suffix in PRIVACY_TEXT_SUFFIXES:
        _scan_local_paths(path, text)
    if suffix == ".json":
        value = _parse_json(raw, context=path)
        _scan_json_privacy(path, value)


def _validate_classifications(entries: Sequence[g0.InventoryEntry]) -> None:
    by_path = {entry.path: entry for entry in entries}
    for entry in entries:
        if entry.functional_closure is not None:
            expected = FUNCTIONAL_CLASSIFICATIONS[entry.functional_closure]
            if entry.classification != expected:
                raise BoundaryError(
                    f"functional classification mismatch for {entry.path!r}: "
                    f"expected {expected!r}"
                )
        elif entry.classification in set(FUNCTIONAL_CLASSIFICATIONS.values()):
            raise BoundaryError(
                f"functional classification forged onto support: {entry.path!r}"
            )
    for path in MANDATORY_SUPPORT_PATHS:
        support = by_path.get(path)
        allowed = MANDATORY_SUPPORT_CLASSIFICATIONS[path]
        if support is None:
            raise BoundaryError(f"mandatory nonfunctional support is absent: {path!r}")
        if support.functional_closure is not None:
            raise BoundaryError(
                f"mandatory support entered the frozen functional union: {path!r}"
            )
        if support.classification not in allowed:
            raise BoundaryError(
                f"mandatory support classification is unsupported: {path!r}"
            )
    for path in sorted(PREREGISTRATION_CORRECTION_PATHS):
        correction = by_path.get(path)
        if (
            correction is None
            or correction.functional_closure != g0.RUNNER_CLOSURE_ID
            or correction.classification != "functional-source"
        ):
            raise BoundaryError(
                "both exact preregistration correction companions must remain "
                f"reviewed causal-runner functional sources: {path!r}"
            )


def _validate_functional_closure(
    entries: Sequence[g0.InventoryEntry],
    runner_files: Sequence[Mapping[str, Any]],
) -> None:
    try:
        g0._validate_phase3_and_portfolio(entries)
        g0._validate_inventory_against_plan(entries, runner_files)
    except g0.G0BuildError as error:
        raise _boundary_error(error) from error
    functional = {
        entry.path for entry in entries if entry.functional_closure is not None
    }
    support = {entry.path for entry in entries if entry.functional_closure is None}
    if len(functional) != g0.FUNCTIONAL_UNION_COUNT:
        raise BoundaryError("functional union denominator changed from 85")
    if functional & support or functional | support != {
        entry.path for entry in entries
    }:
        raise BoundaryError("functional and support partitions are not disjoint")
    missing_support = sorted(set(MANDATORY_SUPPORT_PATHS) - support)
    if missing_support:
        raise BoundaryError(
            "complete boundary lacks mandatory nonfunctional support: "
            + ", ".join(missing_support)
        )


def _exact_mapping(
    value: Any,
    keys: frozenset[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict or frozenset(value) != keys:
        observed = frozenset(value) if type(value) is dict else frozenset()
        raise BoundaryError(
            f"{context} key set changed; "
            f"missing={sorted(keys - observed)!r}, "
            f"unexpected={sorted(observed - keys)!r}"
        )
    return value


def _validate_reviewed_third_party_sources(
    record: Mapping[str, Any],
    entries: Mapping[str, g0.InventoryEntry],
    snapshots: Mapping[str, g0.FileSnapshot],
) -> None:
    groups = (
        (
            record.get("third_party_components"),
            THIRD_PARTY_COMPONENT_KEYS,
            "files",
            "third_party_components",
        ),
        (
            record.get("source_reviews"),
            SOURCE_REVIEW_KEYS,
            "local_files",
            "source_reviews",
        ),
    )
    declared: dict[str, Mapping[str, Any]] = {}
    for group, keys, files_key, context in groups:
        if type(group) is not list:
            raise BoundaryError("THIRD_PARTY source groups must be arrays")
        for index, item in enumerate(group):
            source_record = _exact_mapping(
                item,
                keys,
                context=f"THIRD_PARTY {context}[{index}]",
            )
            if source_record["release_blocking"] is not False:
                raise BoundaryError(
                    "public policy requires release_blocking exactly false for "
                    f"every source record: {source_record['id']!r}"
                )
            files = source_record[files_key]
            if type(files) is not list or not files:
                raise BoundaryError(
                    f"THIRD_PARTY {context}[{index}].{files_key} must be nonempty"
                )
            for file_index, value in enumerate(files):
                file_record = _exact_mapping(
                    value,
                    THIRD_PARTY_FILE_KEYS,
                    context=(
                        f"THIRD_PARTY {context}[{index}].{files_key}[{file_index}]"
                    ),
                )
                if file_record["presence_policy"] != "required-source":
                    continue
                path = _canonical_path(
                    file_record["path"],
                    context="THIRD_PARTY required-source path",
                )
                if path in declared:
                    raise BoundaryError(
                        f"duplicate THIRD_PARTY required-source path: {path!r}"
                    )
                declared[path] = file_record
                entry = entries.get(path)
                snapshot = snapshots.get(path)
                if entry is None or snapshot is None:
                    raise BoundaryError(
                        f"reviewed required third-party source is absent: {path!r}"
                    )
                if entry.classification not in THIRD_PARTY_SOURCE_CLASSIFICATIONS:
                    raise BoundaryError(
                        f"third-party source classification mismatch: {path!r}"
                    )
                if (
                    file_record["bytes"] != snapshot.byte_count
                    or file_record["sha256"] != snapshot.sha256
                ):
                    raise BoundaryError(
                        f"third-party source binding differs from inventory: {path!r}"
                    )
    classified = {
        path
        for path, entry in entries.items()
        if entry.classification in THIRD_PARTY_SOURCE_CLASSIFICATIONS
    }
    if classified != set(declared):
        missing = sorted(set(declared) - classified)
        undeclared = sorted(classified - set(declared))
        raise BoundaryError(
            "THIRD_PARTY classified-source inverse binding failed; "
            f"missing={missing!r}, undeclared={undeclared!r}"
        )


def _validate_restricted_artifacts_absent(
    value: Any,
    entries: Mapping[str, g0.InventoryEntry],
) -> None:
    if type(value) is not list:
        raise BoundaryError("THIRD_PARTY restricted_artifacts must be an array")
    declared: set[str] = set()
    for index, item in enumerate(value):
        artifact = _exact_mapping(
            item,
            RESTRICTED_ARTIFACT_KEYS,
            context=f"THIRD_PARTY restricted_artifacts[{index}]",
        )
        if artifact["release_blocking"] is not True:
            raise BoundaryError(
                "restricted artifact release_blocking must be exactly true"
            )
        files = artifact["files"]
        if type(files) is not list or not files:
            raise BoundaryError("restricted artifact files must be a nonempty array")
        for file_index, file_value in enumerate(files):
            file_record = _exact_mapping(
                file_value,
                THIRD_PARTY_FILE_KEYS,
                context=(
                    f"THIRD_PARTY restricted_artifacts[{index}].files[{file_index}]"
                ),
            )
            path = _canonical_path(
                file_record["path"],
                context="THIRD_PARTY restricted artifact path",
            )
            if path in declared:
                raise BoundaryError(f"duplicate restricted-artifact path: {path!r}")
            declared.add(path)
            if path in entries:
                raise BoundaryError(
                    f"restricted artifact appears in public inventory: {path!r}"
                )


def _validate_public_policy(
    entries: Sequence[g0.InventoryEntry],
    snapshots: Mapping[str, g0.FileSnapshot],
) -> None:
    entry_by_path = {entry.path: entry for entry in entries}
    snapshot = snapshots.get(THIRD_PARTY_PATH)
    if snapshot is None:
        raise BoundaryError("public policy requires THIRD_PARTY.json in inventory")
    if entry_by_path[THIRD_PARTY_PATH].classification != "release-metadata":
        raise BoundaryError("THIRD_PARTY.json must be classified as release-metadata")
    parsed = _parse_json(snapshot.raw, context=THIRD_PARTY_PATH)
    record = _exact_mapping(parsed, THIRD_PARTY_KEYS, context=THIRD_PARTY_PATH)
    if (
        record["schema"] != "waferqeq.third-party-release-inventory"
        or record["schema_version"] != 2
    ):
        raise BoundaryError("THIRD_PARTY schema or version changed")
    if record["release_state"] not in PUBLIC_RELEASE_STATES:
        raise BoundaryError(
            f"THIRD_PARTY release state is not public-ready: "
            f"{record['release_state']!r}"
        )
    license_record = _exact_mapping(
        record["project_license"],
        PROJECT_LICENSE_KEYS,
        context="THIRD_PARTY project_license",
    )
    if (
        license_record["status"] not in PUBLIC_LICENSE_STATUSES
        or license_record["cleared_for_external_distribution"] is not True
    ):
        raise BoundaryError("project license is unselected or not distribution-cleared")
    license_path = _canonical_path(
        license_record["path"],
        context="THIRD_PARTY project license path",
    )
    if "/" in license_path or PurePosixPath(license_path).name.casefold() not in {
        "copying",
        "license",
        "license.md",
        "license.txt",
    }:
        raise BoundaryError("project license must be a bound root license file")
    license_entry = entry_by_path.get(license_path)
    license_snapshot = snapshots.get(license_path)
    if (
        license_entry is None
        or license_snapshot is None
        or license_entry.classification != "release-metadata"
        or not license_snapshot.raw.strip()
    ):
        raise BoundaryError("bound root project license is absent or misclassified")
    blockers = record["release_blockers"]
    if type(blockers) is not list:
        raise BoundaryError("THIRD_PARTY release_blockers must be an array")
    open_blockers: list[Any] = []
    for index, value in enumerate(blockers):
        blocker = _exact_mapping(
            value,
            RELEASE_BLOCKER_KEYS,
            context=f"THIRD_PARTY release_blockers[{index}]",
        )
        if blocker["status"] != "closed":
            open_blockers.append(blocker["id"])
    if open_blockers:
        raise BoundaryError(
            f"THIRD_PARTY release blockers remain open: {open_blockers!r}"
        )
    _validate_restricted_artifacts_absent(
        record["restricted_artifacts"],
        entry_by_path,
    )
    _validate_reviewed_third_party_sources(record, entry_by_path, snapshots)


def verify_inventory_policy_evidence(
    inventory_raw: bytes,
    entries: Sequence[g0.InventoryEntry],
    snapshots: Mapping[str, g0.FileSnapshot],
    *,
    visibility: str,
) -> None:
    """Verify canonical source-policy evidence without a runner-plan dependency."""

    if visibility not in VISIBILITIES:
        raise BoundaryError("visibility must be exactly internal, private, or public")
    if type(inventory_raw) is not bytes:
        raise BoundaryError("inventory evidence must be exact bytes")
    parsed_entries = _parse_inventory(inventory_raw)
    if list(entries) != parsed_entries:
        raise BoundaryError(
            "supplied parsed evidence differs from exact source inventory bytes"
        )
    _validate_classifications(parsed_entries)
    try:
        g0._validate_phase3_and_portfolio(parsed_entries)
    except g0.G0BuildError as error:
        raise _boundary_error(error) from error
    if len(parsed_entries) < MINIMUM_BOUNDARY_FILE_COUNT:
        raise BoundaryError(
            "complete source-boundary inventory contains fewer than "
            f"{MINIMUM_BOUNDARY_FILE_COUNT} files"
        )
    functional_count = sum(
        entry.functional_closure is not None for entry in parsed_entries
    )
    if functional_count != g0.FUNCTIONAL_UNION_COUNT:
        raise BoundaryError("functional union denominator changed from 85")
    paths = [entry.path for entry in parsed_entries]
    if set(snapshots) != set(paths):
        raise BoundaryError("source snapshots are not the exact explicit inventory")
    for entry in parsed_entries:
        snapshot = snapshots[entry.path]
        if (
            type(snapshot) is not g0.FileSnapshot
            or snapshot.path != entry.path
            or snapshot.git_mode != entry.git_mode
            or snapshot.byte_count != entry.byte_count
            or snapshot.sha256 != entry.sha256
            or g0.sha256_bytes(snapshot.raw) != entry.sha256
        ):
            raise BoundaryError(
                f"source snapshot differs from explicit inventory: {entry.path!r}"
            )
        _enforce_path_policy(entry.path, visibility=visibility)
        _scan_content(entry.path, snapshot.raw)
    gitattributes = snapshots.get(".gitattributes")
    if (
        gitattributes is None
        or b"\r" in gitattributes.raw
        or b"* -text" not in gitattributes.raw.splitlines()
    ):
        raise BoundaryError(".gitattributes must contain exact LF rule '* -text'")
    if visibility == "public":
        _validate_public_policy(parsed_entries, snapshots)


def verify_boundary_evidence(
    repository: Path,
    inventory_raw: bytes,
    runner_plan_raw: bytes,
    entries: Sequence[g0.InventoryEntry],
    runner_binding: g0.RunnerPlanBinding,
    snapshots: Mapping[str, g0.FileSnapshot],
    *,
    visibility: str,
) -> BoundaryResult:
    """Verify one already-snapshotted evidence set without external re-reads."""

    if visibility not in VISIBILITIES:
        raise BoundaryError("visibility must be exactly internal, private, or public")
    if type(inventory_raw) is not bytes or type(runner_plan_raw) is not bytes:
        raise BoundaryError("inventory and runner-plan evidence must be exact bytes")
    try:
        root, _object_format = staging_auditor._repository_root(repository)
        metadata = os.lstat(root)
    except (OSError, staging_auditor.AuditError) as error:
        raise _boundary_error(error) from error
    if g0._is_reparse_point(metadata):
        raise BoundaryError("repository root must not be a reparse point")

    parsed_entries = _parse_inventory(inventory_raw)
    try:
        parsed_binding = g0._parse_runner_plan(runner_plan_raw)
    except g0.G0BuildError as error:
        raise _boundary_error(error) from error
    if list(entries) != parsed_entries or runner_binding != parsed_binding:
        raise BoundaryError(
            "supplied parsed evidence differs from exact inventory or runner-plan bytes"
        )

    _validate_classifications(parsed_entries)
    _validate_functional_closure(parsed_entries, parsed_binding.files)
    if len(parsed_entries) < MINIMUM_BOUNDARY_FILE_COUNT:
        raise BoundaryError(
            "complete source-boundary inventory contains fewer than "
            f"{MINIMUM_BOUNDARY_FILE_COUNT} files"
        )
    paths = [entry.path for entry in parsed_entries]
    if set(snapshots) != set(paths):
        raise BoundaryError("source snapshots are not the exact explicit inventory")
    try:
        staging_auditor._validate_not_ignored(root, paths)
        staging_auditor._validate_attributes(root, paths)
    except staging_auditor.AuditError as error:
        raise _boundary_error(error) from error

    for entry in parsed_entries:
        snapshot = snapshots[entry.path]
        if (
            type(snapshot) is not g0.FileSnapshot
            or snapshot.path != entry.path
            or snapshot.git_mode != entry.git_mode
            or snapshot.byte_count != entry.byte_count
            or snapshot.sha256 != entry.sha256
            or g0.sha256_bytes(snapshot.raw) != entry.sha256
        ):
            raise BoundaryError(
                f"source snapshot differs from explicit inventory: {entry.path!r}"
            )
        try:
            if not os.path.samefile(
                snapshot.absolute_path,
                root.joinpath(*PurePosixPath(entry.path).parts),
            ):
                raise BoundaryError(
                    f"source snapshot path identity changed: {entry.path!r}"
                )
        except OSError as error:
            raise BoundaryError(
                f"source snapshot path is inaccessible: {entry.path!r}"
            ) from error
        _enforce_path_policy(entry.path, visibility=visibility)
        _scan_content(entry.path, snapshot.raw)

    gitattributes = snapshots.get(".gitattributes")
    if (
        gitattributes is None
        or b"\r" in gitattributes.raw
        or b"* -text" not in gitattributes.raw.splitlines()
    ):
        raise BoundaryError(".gitattributes must contain exact LF rule '* -text'")
    if visibility == "public":
        _validate_public_policy(parsed_entries, snapshots)

    try:
        g0._assert_sources_unchanged(snapshots)
    except g0.G0BuildError as error:
        raise _boundary_error(error) from error
    functional_count = sum(
        entry.functional_closure is not None for entry in parsed_entries
    )
    return BoundaryResult(
        classification_counts=Counter(entry.classification for entry in parsed_entries),
        file_count=len(parsed_entries),
        functional_file_count=functional_count,
        inventory_sha256=g0.sha256_bytes(inventory_raw),
        public_release_policy_satisfied=visibility == "public",
        runner_plan_sha256=g0.sha256_bytes(runner_plan_raw),
        support_file_count=len(parsed_entries) - functional_count,
        visibility=visibility,
    )


def verify_boundary(
    repository: Path,
    source_inventory_path: Path,
    runner_plan_path: Path,
    *,
    visibility: str,
) -> BoundaryResult:
    """Snapshot and verify one explicit candidate tree without retaining output."""

    inventory_raw, inventory_signature = _snapshot_external(
        source_inventory_path,
        context="source inventory",
    )
    runner_raw, runner_signature = _snapshot_external(
        runner_plan_path,
        context="runner plan",
    )
    entries = _parse_inventory(inventory_raw)
    try:
        runner_binding = g0._parse_runner_plan(runner_raw)
        root, _object_format = staging_auditor._repository_root(repository)
    except (g0.G0BuildError, staging_auditor.AuditError) as error:
        raise _boundary_error(error) from error
    snapshots = {entry.path: _snapshot_source(root, entry) for entry in entries}
    result = verify_boundary_evidence(
        root,
        inventory_raw,
        runner_raw,
        entries,
        runner_binding,
        snapshots,
        visibility=visibility,
    )
    try:
        g0._assert_external_unchanged(
            source_inventory_path,
            inventory_signature,
            context="source inventory",
        )
        g0._assert_external_unchanged(
            runner_plan_path,
            runner_signature,
            context="runner plan",
        )
    except g0.G0BuildError as error:
        raise _boundary_error(error) from error
    return result


def _emit(record: Mapping[str, Any]) -> None:
    sys.stdout.write(
        g0.canonical_json_bytes(dict(record), trailing_lf=True).decode("ascii")
    )


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only verification of an explicit Experiment017 source boundary"
        )
    )
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--source-inventory", type=Path, required=True)
    parser.add_argument("--runner-plan", type=Path, required=True)
    parser.add_argument(
        "--visibility",
        choices=sorted(VISIBILITIES),
        required=True,
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    try:
        result = verify_boundary(
            args.repository,
            args.source_inventory,
            args.runner_plan,
            visibility=args.visibility,
        )
    except BoundaryError as error:
        _emit(
            {
                "claim_boundary": (
                    "candidate-rejected;not-a-legal-clearance-or-owner-release-decision"
                ),
                "legal_clearance_claimed": False,
                "reason": str(error),
                "schema": SCHEMA,
                "status": "rejected",
                "version": VERSION,
                "visibility": args.visibility,
            }
        )
        return 1
    _emit(result.record())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
