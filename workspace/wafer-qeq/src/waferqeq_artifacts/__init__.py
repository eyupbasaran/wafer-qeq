"""Standalone fail-closed acquisition and verification for WaferQEq artifacts.

The source repository deliberately does not carry every claim-critical payload.
This module interprets the versioned, source-resident artifact index, verifies
local installations, and installs only content that matches that index.

The implementation has two intentionally narrow artifact kinds:

``file-set``
    A flat directory whose complete member set, byte counts, SHA-256 digests,
    cross-file JSON declarations, and optional semantic validators are frozen.

``opaque-archive``
    A tar+gzip file installed as one opaque object.  Verification checks the
    outer object first and then audits the complete tar member set and its
    internal SHA-256 manifest.  The archive is never extracted.
"""

from __future__ import annotations

import argparse
import ctypes
from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
import tarfile
import tempfile
from typing import Any, BinaryIO, Iterable, Mapping, Sequence
import urllib.error
import urllib.parse
import urllib.request


INDEX_SCHEMA = "waferqeq.artifact-index"
INDEX_SCHEMA_VERSION = 1
HASH_ALGORITHM = "sha256"
FILE_SET_INVENTORY_FORMAT = "posix-path-tab-size_bytes-tab-sha256-lf-v1"
SOURCE_SEAL_MODE = "external-receipt"
ARCHIVE_MANIFEST_FORMAT = "gnu-sha256sum-relative-v1"
ARCHIVE_MANIFEST_COVERAGE = "all-regular-files-except-self"

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_ARTIFACT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
_ROLE_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
_CLAIM_ID_RE = re.compile(r"^[A-Z0-9][A-Z0-9._-]*$")
_PORTABLE_PATH_COMPONENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_PORTABLE_FLAT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_WINDOWS_RESERVED_COMPONENT_RE = re.compile(
    r"^(?:aux|con|nul|prn|com[1-9]|lpt[1-9])(?:\.|$)",
    re.IGNORECASE,
)
_MANIFEST_LINE_RE = re.compile(r"^([0-9a-f]{64})  \./(.+)$")
_SEMANTIC_VALIDATORS = {
    "waferqeq-chemistry-trajectory-v1",
    "waferqeq-source-evidence-v1",
}
_AVAILABILITY_CLASSES = {"public", "restricted", "regenerable"}
_REVIEW_STATES = {"pending", "approved", "denied", "not-required"}
_RELEASE_STATES = {"draft", "sealed"}
_FILE_ATTRIBUTE_REPARSE_POINT = 0x400
_COPY_CHUNK_BYTES = 1024 * 1024


class ArtifactError(ValueError):
    """Raised when an index, artifact, or installation is not exact and safe."""


@dataclass(frozen=True, slots=True)
class SourceLocation:
    """One index-bound HTTPS retrieval location."""

    url: str


@dataclass(frozen=True, slots=True)
class FileMember:
    """One exact member of a flat file-set artifact."""

    path: str
    size_bytes: int
    sha256: str
    media_type: str
    format: str
    sources: tuple[SourceLocation, ...]


@dataclass(frozen=True, slots=True)
class JsonCrossLink:
    """A JSON value that must equal another member's SHA-256 digest."""

    json_member: str
    json_pointer: str
    target_member: str


@dataclass(frozen=True, slots=True)
class FileSetContent:
    """The complete content contract for a file-set."""

    total_size_bytes: int
    inventory_format: str
    inventory_root_sha256: str
    members: tuple[FileMember, ...]
    cross_links: tuple[JsonCrossLink, ...]
    semantic_validators: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ArchiveManifest:
    """The exact internal checksum-manifest contract for an archive."""

    path: str
    size_bytes: int
    sha256: str
    format: str
    line_count: int
    coverage: str


@dataclass(frozen=True, slots=True)
class CriticalArchiveMember:
    """A paper-critical member that receives a direct index binding."""

    path: str
    size_bytes: int
    sha256: str


@dataclass(frozen=True, slots=True)
class ArchiveStructure:
    """The exact type, count, and internal-manifest contract for a tar."""

    root_prefix: str
    member_count: int
    regular_file_count: int
    directory_count: int
    total_regular_size_bytes: int
    maximum_regular_file_size_bytes: int
    manifest: ArchiveManifest
    critical_members: tuple[CriticalArchiveMember, ...]


@dataclass(frozen=True, slots=True)
class ArchiveContent:
    """The outer and inner content contract for an opaque archive."""

    size_bytes: int
    sha256: str
    media_type: str
    format: str
    sources: tuple[SourceLocation, ...]
    archive: ArchiveStructure


@dataclass(frozen=True, slots=True)
class Availability:
    """Publication and license-review status; not a legal conclusion."""

    availability_class: str
    public_payload_available: bool
    redistribution_status: str
    payload_spdx: str | None
    review_status: str


@dataclass(frozen=True, slots=True)
class ProvenanceBinding:
    """A typed exact producer or dependency binding."""

    name: str
    kind: str
    value: str


@dataclass(frozen=True, slots=True)
class ArtifactEntry:
    """One validated artifact-index entry."""

    artifact_id: str
    artifact_version: int
    description: str
    kind: str
    roles: tuple[str, ...]
    claim_ids: tuple[str, ...]
    install_path: str
    availability: Availability
    dependencies: tuple[str, ...]
    provenance: tuple[ProvenanceBinding, ...]
    content: FileSetContent | ArchiveContent

    @property
    def reference(self) -> str:
        return f"{self.artifact_id}@{self.artifact_version}"


@dataclass(frozen=True, slots=True)
class ArtifactIndex:
    """A strict parsed artifact index."""

    index_id: str
    release_state: str
    artifacts: tuple[ArtifactEntry, ...]

    def entry(self, artifact_id: str) -> ArtifactEntry:
        matches = [
            entry for entry in self.artifacts if entry.artifact_id == artifact_id
        ]
        if len(matches) != 1:
            raise ArtifactError(f"artifact ID is absent or ambiguous: {artifact_id}")
        return matches[0]


@dataclass(slots=True)
class _CapturedRegularFile:
    """One held source descriptor backing a private verified snapshot member."""

    path: Path
    stream: BinaryIO
    initial_status: os.stat_result
    size_bytes: int
    sha256: str


def _reject_duplicate_keys(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ArtifactError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def strict_json_bytes(payload: bytes, *, label: str) -> Any:
    """Parse UTF-8 JSON while rejecting duplicate keys and nonfinite numbers."""

    if not isinstance(payload, bytes):
        raise TypeError("JSON payload must be bytes")

    def reject_constant(value: str) -> Any:
        raise ArtifactError(f"{label} contains nonfinite JSON number: {value}")

    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ArtifactError(f"{label} is not UTF-8") from error
    if text.startswith("\ufeff"):
        raise ArtifactError(f"{label} has a forbidden UTF-8 BOM")
    try:
        return json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=reject_constant,
        )
    except ArtifactError:
        raise
    except (json.JSONDecodeError, RecursionError) as error:
        raise ArtifactError(f"{label} is malformed JSON") from error


def _expect_object(value: Any, *, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ArtifactError(f"{label} must be an object")
    return value


def _expect_exact_keys(
    value: Mapping[str, Any], *, expected: set[str], label: str
) -> None:
    observed = set(value)
    if observed != expected:
        missing = sorted(expected - observed)
        unknown = sorted(observed - expected)
        raise ArtifactError(
            f"{label} keys differ: missing={missing}, unknown={unknown}"
        )


def _expect_string(value: Any, *, label: str, nonempty: bool = True) -> str:
    if not isinstance(value, str) or (nonempty and not value):
        raise ArtifactError(f"{label} must be a nonempty string")
    if "\x00" in value:
        raise ArtifactError(f"{label} contains NUL")
    return value


def _expect_bool(value: Any, *, label: str) -> bool:
    if not isinstance(value, bool):
        raise ArtifactError(f"{label} must be boolean")
    return value


def _expect_int(value: Any, *, label: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ArtifactError(f"{label} must be an integer >= {minimum}")
    return value


def _expect_sha256(value: Any, *, label: str) -> str:
    digest = _expect_string(value, label=label)
    if _SHA256_RE.fullmatch(digest) is None:
        raise ArtifactError(f"{label} must be lowercase SHA-256")
    return digest


def canonical_posix_path(value: Any, *, label: str) -> str:
    """Require a portable, relative, ordinally comparable POSIX path."""

    path_text = _expect_string(value, label=label)
    if not path_text.isascii():
        raise ArtifactError(f"{label} must be ASCII")
    if "\\" in path_text or ":" in path_text:
        raise ArtifactError(f"{label} is not a portable POSIX path")
    path = PurePosixPath(path_text)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ArtifactError(f"{label} escapes its logical root")
    if path.as_posix() != path_text:
        raise ArtifactError(f"{label} is not canonical POSIX")
    for part in path.parts:
        if _PORTABLE_PATH_COMPONENT_RE.fullmatch(part) is None:
            raise ArtifactError(f"{label} is not a portable POSIX path")
        if part.endswith("."):
            raise ArtifactError(f"{label} has a Windows-ambiguous path component")
        if _WINDOWS_RESERVED_COMPONENT_RE.match(part) is not None:
            raise ArtifactError(f"{label} contains a Windows-reserved path component")
    return path_text


def _expect_unique_strings(
    value: Any,
    *,
    label: str,
    pattern: re.Pattern[str] | None = None,
    minimum_items: int = 0,
) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ArtifactError(f"{label} must be an array")
    if len(value) < minimum_items:
        raise ArtifactError(f"{label} must contain at least {minimum_items} item(s)")
    result: list[str] = []
    for index, item in enumerate(value):
        text = _expect_string(item, label=f"{label}[{index}]")
        if pattern is not None and pattern.fullmatch(text) is None:
            raise ArtifactError(f"{label}[{index}] has invalid syntax")
        result.append(text)
    if len(result) != len(set(result)):
        raise ArtifactError(f"{label} contains duplicates")
    if result != sorted(result):
        raise ArtifactError(f"{label} must be ordinally sorted")
    return tuple(result)


def _parse_sources(value: Any, *, label: str) -> tuple[SourceLocation, ...]:
    if not isinstance(value, list):
        raise ArtifactError(f"{label} must be an array")
    sources: list[SourceLocation] = []
    for index, raw in enumerate(value):
        record = _expect_object(raw, label=f"{label}[{index}]")
        _expect_exact_keys(
            record,
            expected={"url"},
            label=f"{label}[{index}]",
        )
        url = _expect_string(record["url"], label=f"{label}[{index}].url")
        parsed = urllib.parse.urlsplit(url)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
        ):
            raise ArtifactError(f"{label}[{index}].url is not safe immutable HTTPS")
        if parsed.hostname and not parsed.hostname.isascii():
            raise ArtifactError(f"{label}[{index}].url hostname must be ASCII")
        sources.append(SourceLocation(url=url))
    urls = [source.url for source in sources]
    if len(urls) != len(set(urls)):
        raise ArtifactError(f"{label} contains duplicate URLs")
    return tuple(sources)


def _inventory_bytes(members: Iterable[FileMember]) -> bytes:
    records = [
        f"{member.path}\t{member.size_bytes}\t{member.sha256}\n"
        for member in sorted(members, key=lambda item: item.path)
    ]
    return "".join(records).encode("ascii")


def _parse_file_member(value: Any, *, label: str) -> FileMember:
    record = _expect_object(value, label=label)
    _expect_exact_keys(
        record,
        expected={
            "path",
            "size_bytes",
            "sha256",
            "media_type",
            "format",
            "sources",
        },
        label=label,
    )
    path = canonical_posix_path(record["path"], label=f"{label}.path")
    if "/" in path or _PORTABLE_FLAT_NAME_RE.fullmatch(path) is None:
        raise ArtifactError(f"{label}.path must be a portable flat file-set child")
    return FileMember(
        path=path,
        size_bytes=_expect_int(record["size_bytes"], label=f"{label}.size_bytes"),
        sha256=_expect_sha256(record["sha256"], label=f"{label}.sha256"),
        media_type=_expect_string(record["media_type"], label=f"{label}.media_type"),
        format=_expect_string(record["format"], label=f"{label}.format"),
        sources=_parse_sources(record["sources"], label=f"{label}.sources"),
    )


def _parse_cross_link(value: Any, *, label: str) -> JsonCrossLink:
    record = _expect_object(value, label=label)
    _expect_exact_keys(
        record,
        expected={"json_member", "json_pointer", "target_member"},
        label=label,
    )
    json_member = canonical_posix_path(
        record["json_member"], label=f"{label}.json_member"
    )
    target_member = canonical_posix_path(
        record["target_member"], label=f"{label}.target_member"
    )
    if (
        "/" in json_member
        or "/" in target_member
        or _PORTABLE_FLAT_NAME_RE.fullmatch(json_member) is None
        or _PORTABLE_FLAT_NAME_RE.fullmatch(target_member) is None
    ):
        raise ArtifactError(f"{label} members must be portable flat file-set children")
    pointer = _expect_string(
        record["json_pointer"],
        label=f"{label}.json_pointer",
        nonempty=False,
    )
    if pointer and not pointer.startswith("/"):
        raise ArtifactError(f"{label}.json_pointer is not RFC 6901 syntax")
    return JsonCrossLink(
        json_member=json_member,
        json_pointer=pointer,
        target_member=target_member,
    )


def _parse_file_set_content(value: Any, *, label: str) -> FileSetContent:
    record = _expect_object(value, label=label)
    _expect_exact_keys(
        record,
        expected={
            "total_size_bytes",
            "inventory_format",
            "inventory_root_sha256",
            "members",
            "cross_links",
            "semantic_validators",
        },
        label=label,
    )
    if not isinstance(record["members"], list) or not record["members"]:
        raise ArtifactError(f"{label}.members must be a nonempty array")
    members = tuple(
        _parse_file_member(item, label=f"{label}.members[{index}]")
        for index, item in enumerate(record["members"])
    )
    paths = [member.path for member in members]
    if paths != sorted(paths) or len(paths) != len(set(paths)):
        raise ArtifactError(f"{label}.members must have unique sorted paths")
    folded_paths = [path.casefold() for path in paths]
    if len(folded_paths) != len(set(folded_paths)):
        raise ArtifactError(f"{label}.members contains case-fold-colliding paths")
    total_size = _expect_int(
        record["total_size_bytes"], label=f"{label}.total_size_bytes"
    )
    if total_size != sum(member.size_bytes for member in members):
        raise ArtifactError(f"{label}.total_size_bytes does not match members")
    inventory_format = _expect_string(
        record["inventory_format"], label=f"{label}.inventory_format"
    )
    if inventory_format != FILE_SET_INVENTORY_FORMAT:
        raise ArtifactError(f"{label}.inventory_format is unsupported")
    inventory_root = _expect_sha256(
        record["inventory_root_sha256"],
        label=f"{label}.inventory_root_sha256",
    )
    observed_root = hashlib.sha256(_inventory_bytes(members)).hexdigest()
    if inventory_root != observed_root:
        raise ArtifactError(f"{label}.inventory_root_sha256 does not match members")
    if not isinstance(record["cross_links"], list):
        raise ArtifactError(f"{label}.cross_links must be an array")
    cross_links = tuple(
        _parse_cross_link(item, label=f"{label}.cross_links[{index}]")
        for index, item in enumerate(record["cross_links"])
    )
    cross_link_keys = [
        (link.json_member, link.json_pointer, link.target_member)
        for link in cross_links
    ]
    if cross_link_keys != sorted(cross_link_keys) or len(cross_link_keys) != len(
        set(cross_link_keys)
    ):
        raise ArtifactError(f"{label}.cross_links must be unique and sorted")
    member_set = set(paths)
    for cross_link in cross_links:
        if (
            cross_link.json_member not in member_set
            or cross_link.target_member not in member_set
        ):
            raise ArtifactError(f"{label}.cross_links references an absent member")
    semantic_validators = _expect_unique_strings(
        record["semantic_validators"],
        label=f"{label}.semantic_validators",
    )
    if not set(semantic_validators) <= _SEMANTIC_VALIDATORS:
        raise ArtifactError(f"{label}.semantic_validators contains an unknown value")
    return FileSetContent(
        total_size_bytes=total_size,
        inventory_format=inventory_format,
        inventory_root_sha256=inventory_root,
        members=members,
        cross_links=cross_links,
        semantic_validators=semantic_validators,
    )


def _parse_archive_manifest(value: Any, *, label: str) -> ArchiveManifest:
    record = _expect_object(value, label=label)
    _expect_exact_keys(
        record,
        expected={
            "path",
            "size_bytes",
            "sha256",
            "format",
            "line_count",
            "coverage",
        },
        label=label,
    )
    manifest_format = _expect_string(record["format"], label=f"{label}.format")
    coverage = _expect_string(record["coverage"], label=f"{label}.coverage")
    if manifest_format != ARCHIVE_MANIFEST_FORMAT:
        raise ArtifactError(f"{label}.format is unsupported")
    if coverage != ARCHIVE_MANIFEST_COVERAGE:
        raise ArtifactError(f"{label}.coverage is unsupported")
    return ArchiveManifest(
        path=canonical_posix_path(record["path"], label=f"{label}.path"),
        size_bytes=_expect_int(record["size_bytes"], label=f"{label}.size_bytes"),
        sha256=_expect_sha256(record["sha256"], label=f"{label}.sha256"),
        format=manifest_format,
        line_count=_expect_int(
            record["line_count"], label=f"{label}.line_count", minimum=1
        ),
        coverage=coverage,
    )


def _parse_critical_member(value: Any, *, label: str) -> CriticalArchiveMember:
    record = _expect_object(value, label=label)
    _expect_exact_keys(
        record,
        expected={"path", "size_bytes", "sha256"},
        label=label,
    )
    return CriticalArchiveMember(
        path=canonical_posix_path(record["path"], label=f"{label}.path"),
        size_bytes=_expect_int(record["size_bytes"], label=f"{label}.size_bytes"),
        sha256=_expect_sha256(record["sha256"], label=f"{label}.sha256"),
    )


def _parse_archive_structure(value: Any, *, label: str) -> ArchiveStructure:
    record = _expect_object(value, label=label)
    _expect_exact_keys(
        record,
        expected={
            "root_prefix",
            "member_count",
            "regular_file_count",
            "directory_count",
            "total_regular_size_bytes",
            "maximum_regular_file_size_bytes",
            "manifest",
            "critical_members",
        },
        label=label,
    )
    root_prefix = canonical_posix_path(
        record["root_prefix"], label=f"{label}.root_prefix"
    )
    manifest = _parse_archive_manifest(record["manifest"], label=f"{label}.manifest")
    if not manifest.path.startswith(root_prefix + "/"):
        raise ArtifactError(f"{label}.manifest is outside root_prefix")
    if (
        not isinstance(record["critical_members"], list)
        or not record["critical_members"]
    ):
        raise ArtifactError(f"{label}.critical_members must be a nonempty array")
    critical = tuple(
        _parse_critical_member(item, label=f"{label}.critical_members[{index}]")
        for index, item in enumerate(record["critical_members"])
    )
    critical_paths = [member.path for member in critical]
    if critical_paths != sorted(critical_paths) or len(critical_paths) != len(
        set(critical_paths)
    ):
        raise ArtifactError(f"{label}.critical_members must have unique sorted paths")
    folded_critical_paths = [path.casefold() for path in critical_paths]
    if len(folded_critical_paths) != len(set(folded_critical_paths)):
        raise ArtifactError(
            f"{label}.critical_members contains case-fold-colliding paths"
        )
    for member in critical:
        if not member.path.startswith(root_prefix + "/"):
            raise ArtifactError(f"{label}.critical_members leaves root_prefix")
        if member.path.casefold() == manifest.path.casefold():
            raise ArtifactError(f"{label}.critical_members repeats manifest")
    member_count = _expect_int(
        record["member_count"], label=f"{label}.member_count", minimum=1
    )
    regular_count = _expect_int(
        record["regular_file_count"],
        label=f"{label}.regular_file_count",
        minimum=1,
    )
    directory_count = _expect_int(
        record["directory_count"], label=f"{label}.directory_count", minimum=1
    )
    if member_count != regular_count + directory_count:
        raise ArtifactError(f"{label} type counts do not sum to member_count")
    return ArchiveStructure(
        root_prefix=root_prefix,
        member_count=member_count,
        regular_file_count=regular_count,
        directory_count=directory_count,
        total_regular_size_bytes=_expect_int(
            record["total_regular_size_bytes"],
            label=f"{label}.total_regular_size_bytes",
            minimum=1,
        ),
        maximum_regular_file_size_bytes=_expect_int(
            record["maximum_regular_file_size_bytes"],
            label=f"{label}.maximum_regular_file_size_bytes",
            minimum=1,
        ),
        manifest=manifest,
        critical_members=critical,
    )


def _parse_archive_content(value: Any, *, label: str) -> ArchiveContent:
    record = _expect_object(value, label=label)
    _expect_exact_keys(
        record,
        expected={
            "size_bytes",
            "sha256",
            "media_type",
            "format",
            "sources",
            "archive",
        },
        label=label,
    )
    media_type = _expect_string(record["media_type"], label=f"{label}.media_type")
    archive_format = _expect_string(record["format"], label=f"{label}.format")
    if media_type != "application/gzip" or archive_format != "tar+gzip":
        raise ArtifactError(f"{label} must describe application/gzip tar+gzip")
    return ArchiveContent(
        size_bytes=_expect_int(
            record["size_bytes"], label=f"{label}.size_bytes", minimum=1
        ),
        sha256=_expect_sha256(record["sha256"], label=f"{label}.sha256"),
        media_type=media_type,
        format=archive_format,
        sources=_parse_sources(record["sources"], label=f"{label}.sources"),
        archive=_parse_archive_structure(record["archive"], label=f"{label}.archive"),
    )


def _parse_availability(value: Any, *, label: str) -> Availability:
    record = _expect_object(value, label=label)
    _expect_exact_keys(
        record,
        expected={
            "class",
            "public_payload_available",
            "redistribution_status",
            "payload_spdx",
            "review_status",
        },
        label=label,
    )
    availability_class = _expect_string(record["class"], label=f"{label}.class")
    if availability_class not in _AVAILABILITY_CLASSES:
        raise ArtifactError(f"{label}.class is unsupported")
    payload_spdx_raw = record["payload_spdx"]
    if payload_spdx_raw is not None:
        payload_spdx = _expect_string(payload_spdx_raw, label=f"{label}.payload_spdx")
    else:
        payload_spdx = None
    review_status = _expect_string(
        record["review_status"], label=f"{label}.review_status"
    )
    if review_status not in _REVIEW_STATES:
        raise ArtifactError(f"{label}.review_status is unsupported")
    public_payload = _expect_bool(
        record["public_payload_available"],
        label=f"{label}.public_payload_available",
    )
    if public_payload and availability_class != "public":
        raise ArtifactError(f"{label}.public_payload_available conflicts with class")
    return Availability(
        availability_class=availability_class,
        public_payload_available=public_payload,
        redistribution_status=_expect_string(
            record["redistribution_status"],
            label=f"{label}.redistribution_status",
        ),
        payload_spdx=payload_spdx,
        review_status=review_status,
    )


def _parse_provenance(value: Any, *, label: str) -> tuple[ProvenanceBinding, ...]:
    if not isinstance(value, list):
        raise ArtifactError(f"{label} must be an array")
    result: list[ProvenanceBinding] = []
    for index, raw in enumerate(value):
        item_label = f"{label}[{index}]"
        record = _expect_object(raw, label=item_label)
        _expect_exact_keys(
            record,
            expected={"name", "kind", "value"},
            label=item_label,
        )
        name = _expect_string(record["name"], label=f"{item_label}.name")
        kind = _expect_string(record["kind"], label=f"{item_label}.kind")
        binding_value = _expect_string(record["value"], label=f"{item_label}.value")
        if kind == "sha256":
            _expect_sha256(binding_value, label=f"{item_label}.value")
        elif kind != "identifier":
            raise ArtifactError(f"{item_label}.kind is unsupported")
        result.append(ProvenanceBinding(name=name, kind=kind, value=binding_value))
    names = [binding.name for binding in result]
    if names != sorted(names) or len(names) != len(set(names)):
        raise ArtifactError(f"{label} must have unique sorted names")
    return tuple(result)


def _parse_artifact(value: Any, *, label: str) -> ArtifactEntry:
    record = _expect_object(value, label=label)
    _expect_exact_keys(
        record,
        expected={
            "artifact_id",
            "artifact_version",
            "description",
            "kind",
            "roles",
            "claim_ids",
            "install_path",
            "availability",
            "dependencies",
            "provenance",
            "content",
        },
        label=label,
    )
    artifact_id = _expect_string(record["artifact_id"], label=f"{label}.artifact_id")
    if _ARTIFACT_ID_RE.fullmatch(artifact_id) is None:
        raise ArtifactError(f"{label}.artifact_id has invalid syntax")
    artifact_version = _expect_int(
        record["artifact_version"],
        label=f"{label}.artifact_version",
        minimum=1,
    )
    kind = _expect_string(record["kind"], label=f"{label}.kind")
    if kind == "file-set":
        content: FileSetContent | ArchiveContent = _parse_file_set_content(
            record["content"], label=f"{label}.content"
        )
    elif kind == "opaque-archive":
        content = _parse_archive_content(record["content"], label=f"{label}.content")
    else:
        raise ArtifactError(f"{label}.kind is unsupported")
    return ArtifactEntry(
        artifact_id=artifact_id,
        artifact_version=artifact_version,
        description=_expect_string(record["description"], label=f"{label}.description"),
        kind=kind,
        roles=_expect_unique_strings(
            record["roles"],
            label=f"{label}.roles",
            pattern=_ROLE_RE,
            minimum_items=1,
        ),
        claim_ids=_expect_unique_strings(
            record["claim_ids"],
            label=f"{label}.claim_ids",
            pattern=_CLAIM_ID_RE,
            minimum_items=1,
        ),
        install_path=canonical_posix_path(
            record["install_path"], label=f"{label}.install_path"
        ),
        availability=_parse_availability(
            record["availability"], label=f"{label}.availability"
        ),
        dependencies=_expect_unique_strings(
            record["dependencies"], label=f"{label}.dependencies"
        ),
        provenance=_parse_provenance(record["provenance"], label=f"{label}.provenance"),
        content=content,
    )


def parse_index(value: Any) -> ArtifactIndex:
    """Validate and parse the complete artifact-index object."""

    record = _expect_object(value, label="artifact index")
    _expect_exact_keys(
        record,
        expected={
            "schema",
            "schema_version",
            "index_id",
            "release_state",
            "hash_algorithm",
            "source_seal",
            "artifacts",
        },
        label="artifact index",
    )
    if record["schema"] != INDEX_SCHEMA:
        raise ArtifactError("artifact index schema is unsupported")
    if record["schema_version"] != INDEX_SCHEMA_VERSION:
        raise ArtifactError("artifact index schema_version is unsupported")
    if record["hash_algorithm"] != HASH_ALGORITHM:
        raise ArtifactError("artifact index hash_algorithm is unsupported")
    index_id = _expect_string(record["index_id"], label="artifact index.index_id")
    if _ARTIFACT_ID_RE.fullmatch(index_id) is None:
        raise ArtifactError("artifact index.index_id has invalid syntax")
    release_state = _expect_string(
        record["release_state"], label="artifact index.release_state"
    )
    if release_state not in _RELEASE_STATES:
        raise ArtifactError("artifact index.release_state is unsupported")
    source_seal = _expect_object(
        record["source_seal"], label="artifact index.source_seal"
    )
    _expect_exact_keys(
        source_seal,
        expected={"mode", "required_for_registered_runs"},
        label="artifact index.source_seal",
    )
    if source_seal["mode"] != SOURCE_SEAL_MODE:
        raise ArtifactError("artifact index.source_seal.mode is unsupported")
    _expect_bool(
        source_seal["required_for_registered_runs"],
        label="artifact index.source_seal.required_for_registered_runs",
    )
    if not isinstance(record["artifacts"], list) or not record["artifacts"]:
        raise ArtifactError("artifact index.artifacts must be a nonempty array")
    artifacts = tuple(
        _parse_artifact(item, label=f"artifact index.artifacts[{index}]")
        for index, item in enumerate(record["artifacts"])
    )
    references = [entry.reference for entry in artifacts]
    if references != sorted(references) or len(references) != len(set(references)):
        raise ArtifactError("artifact entries must have unique sorted references")
    ids = [entry.artifact_id for entry in artifacts]
    if len(ids) != len(set(ids)):
        raise ArtifactError("artifact IDs must be unique in schema version 1")
    install_paths = [entry.install_path for entry in artifacts]
    if len(install_paths) != len(set(install_paths)):
        raise ArtifactError("artifact install paths must be unique")
    folded_install_parts = [
        tuple(part.casefold() for part in PurePosixPath(path).parts)
        for path in install_paths
    ]
    if len(folded_install_parts) != len(set(folded_install_parts)):
        raise ArtifactError("artifact install paths contain a case-fold collision")
    for index, left in enumerate(folded_install_parts):
        for right in folded_install_parts[index + 1 :]:
            common = min(len(left), len(right))
            if left[:common] == right[:common]:
                raise ArtifactError("artifact install paths overlap hierarchically")
    reference_set = set(references)
    for entry in artifacts:
        for dependency in entry.dependencies:
            if dependency not in reference_set:
                raise ArtifactError(
                    f"{entry.reference} has absent dependency {dependency}"
                )
            if dependency == entry.reference:
                raise ArtifactError(f"{entry.reference} depends on itself")
    _require_acyclic_dependencies(artifacts)
    return ArtifactIndex(
        index_id=index_id,
        release_state=release_state,
        artifacts=artifacts,
    )


def _require_acyclic_dependencies(artifacts: Sequence[ArtifactEntry]) -> None:
    graph = {entry.reference: entry.dependencies for entry in artifacts}
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(reference: str) -> None:
        if reference in visiting:
            raise ArtifactError("artifact dependency graph contains a cycle")
        if reference in visited:
            return
        visiting.add(reference)
        for dependency in graph[reference]:
            visit(dependency)
        visiting.remove(reference)
        visited.add(reference)

    for reference in sorted(graph):
        visit(reference)


def load_index(path: str | Path) -> ArtifactIndex:
    """Read and strictly parse an artifact index from disk."""

    index_path = Path(path)
    try:
        status = os.lstat(index_path)
    except FileNotFoundError as error:
        raise ArtifactError(f"artifact index does not exist: {index_path}") from error
    _require_regular_status(status, label=f"artifact index {index_path}")
    stream, before = _open_source_regular(index_path)
    try:
        with stream:
            payload = stream.read()
        after = os.lstat(index_path)
    except OSError as error:
        raise ArtifactError(f"cannot read artifact index: {index_path}") from error
    if (after.st_dev, after.st_ino, after.st_size) != (
        before.st_dev,
        before.st_ino,
        before.st_size,
    ) or after.st_mtime_ns != before.st_mtime_ns:
        raise ArtifactError(f"artifact index changed while reading: {index_path}")
    return parse_index(strict_json_bytes(payload, label="artifact index"))


def _is_reparse(status: os.stat_result) -> bool:
    return bool(
        getattr(status, "st_file_attributes", 0) & _FILE_ATTRIBUTE_REPARSE_POINT
    )


def _require_regular_status(status: os.stat_result, *, label: str) -> None:
    if stat.S_ISLNK(status.st_mode) or _is_reparse(status):
        raise ArtifactError(f"{label} is a link or reparse point")
    if not stat.S_ISREG(status.st_mode):
        raise ArtifactError(f"{label} is not a regular file")


def _require_directory_status(status: os.stat_result, *, label: str) -> None:
    if stat.S_ISLNK(status.st_mode) or _is_reparse(status):
        raise ArtifactError(f"{label} is a link or reparse point")
    if not stat.S_ISDIR(status.st_mode):
        raise ArtifactError(f"{label} is not a directory")


def _lexists(path: Path) -> bool:
    try:
        os.lstat(path)
    except FileNotFoundError:
        return False
    return True


def _status_signature(status: os.stat_result) -> tuple[int, int, int, int, int, int]:
    """Return metadata that must remain stable across one verification snapshot."""

    return (
        status.st_dev,
        status.st_ino,
        status.st_mode,
        status.st_size,
        status.st_mtime_ns,
        status.st_ctime_ns,
    )


def _sha256_stream(stream: BinaryIO, *, expected_size: int) -> str:
    digest = hashlib.sha256()
    total = 0
    while True:
        chunk = stream.read(_COPY_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > expected_size:
            raise ArtifactError("file exceeds index-bound byte count")
        digest.update(chunk)
    if total != expected_size:
        raise ArtifactError(
            f"file byte count differs: observed={total}, expected={expected_size}"
        )
    return digest.hexdigest()


def _verify_regular_file(path: Path, *, size_bytes: int, sha256: str) -> os.stat_result:
    try:
        before = os.lstat(path)
    except FileNotFoundError as error:
        raise ArtifactError(f"artifact file is absent: {path}") from error
    _require_regular_status(before, label=f"artifact file {path}")
    if before.st_size != size_bytes:
        raise ArtifactError(
            f"artifact file size differs for {path}: "
            f"observed={before.st_size}, expected={size_bytes}"
        )
    try:
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            _require_regular_status(opened, label=f"opened artifact file {path}")
            if _status_signature(before) != _status_signature(opened):
                raise ArtifactError(f"artifact file changed while opening: {path}")
            observed = _sha256_stream(stream, expected_size=size_bytes)
    except ArtifactError:
        raise
    except OSError as error:
        raise ArtifactError(f"cannot read artifact file: {path}") from error
    if observed != sha256:
        raise ArtifactError(
            f"artifact file SHA-256 differs for {path}: "
            f"observed={observed}, expected={sha256}"
        )
    try:
        after = os.lstat(path)
    except FileNotFoundError as error:
        raise ArtifactError(f"artifact file disappeared: {path}") from error
    _require_regular_status(after, label=f"artifact file {path}")
    if _status_signature(after) != _status_signature(before):
        raise ArtifactError(f"artifact file changed during verification: {path}")
    return after


def _resolve_json_pointer(value: Any, pointer: str, *, label: str) -> Any:
    if pointer == "":
        return value
    current = value
    for raw_token in pointer[1:].split("/"):
        if re.search(r"~(?![01])", raw_token):
            raise ArtifactError(f"{label} contains invalid JSON Pointer escape")
        token = raw_token.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict):
            if token not in current:
                raise ArtifactError(f"{label} does not resolve")
            current = current[token]
        elif isinstance(current, list):
            if not token.isdigit() or (len(token) > 1 and token.startswith("0")):
                raise ArtifactError(f"{label} has invalid array index")
            index = int(token)
            if index >= len(current):
                raise ArtifactError(f"{label} array index is absent")
            current = current[index]
        else:
            raise ArtifactError(f"{label} traverses a scalar")
    return current


def _verify_cross_links(root: Path, content: FileSetContent) -> None:
    parsed_json: dict[str, Any] = {}
    members = {member.path: member for member in content.members}
    for link in content.cross_links:
        if link.json_member not in parsed_json:
            payload = (root / link.json_member).read_bytes()
            parsed_json[link.json_member] = strict_json_bytes(
                payload, label=f"artifact JSON member {link.json_member}"
            )
        observed = _resolve_json_pointer(
            parsed_json[link.json_member],
            link.json_pointer,
            label=(f"cross-link {link.json_member}#{link.json_pointer}"),
        )
        expected = members[link.target_member].sha256
        if observed != expected:
            raise ArtifactError(
                f"cross-link {link.json_member}#{link.json_pointer} "
                f"does not bind {link.target_member}"
            )


def _verify_semantics(root: Path, validators: Sequence[str]) -> None:
    for validator in validators:
        if validator == "waferqeq-chemistry-trajectory-v1":
            from waferqeq.chemistry import load_chemistry_trajectory

            load_chemistry_trajectory(root, verify_checksum=True)
        elif validator == "waferqeq-source-evidence-v1":
            from waferqeq.lammps_export import load_source_evidence

            load_source_evidence(root, verify_checksum=True)
        else:  # pragma: no cover - parser prevents this branch
            raise ArtifactError(f"unknown semantic validator: {validator}")


def verify_file_set(root: Path, content: FileSetContent) -> None:
    """Verify a complete flat file-set, including declarations and semantics."""

    try:
        root_status = os.lstat(root)
    except FileNotFoundError as error:
        raise ArtifactError(f"artifact directory is absent: {root}") from error
    _require_directory_status(root_status, label=f"artifact directory {root}")
    expected_names = [member.path for member in content.members]
    observed_names: list[str] = []
    try:
        with os.scandir(root) as iterator:
            entries = list(iterator)
    except OSError as error:
        raise ArtifactError(f"cannot enumerate artifact directory: {root}") from error
    for entry in entries:
        if not entry.name.isascii() or entry.name in {".", ".."}:
            raise ArtifactError("artifact directory has a noncanonical child")
        status = entry.stat(follow_symlinks=False)
        _require_regular_status(status, label=f"artifact member {root / entry.name}")
        observed_names.append(entry.name)
    observed_names.sort()
    if observed_names != expected_names:
        raise ArtifactError(
            "artifact directory member set differs: "
            f"observed={observed_names}, expected={expected_names}"
        )
    captured: list[_CapturedRegularFile] = []
    try:
        with tempfile.TemporaryDirectory(
            prefix="waferqeq-artifact-verify-"
        ) as temporary:
            snapshot = Path(temporary)
            os.chmod(snapshot, 0o700)
            _require_directory_status(
                os.lstat(snapshot), label="private artifact verification snapshot"
            )
            for member in content.members:
                captured.append(
                    _capture_exact_file(
                        root / member.path,
                        snapshot / member.path,
                        size_bytes=member.size_bytes,
                        sha256=member.sha256,
                    )
                )
            for member in content.members:
                _verify_regular_file(
                    snapshot / member.path,
                    size_bytes=member.size_bytes,
                    sha256=member.sha256,
                )
            _verify_cross_links(snapshot, content)
            try:
                _verify_semantics(snapshot, content.semantic_validators)
            except ArtifactError:
                raise
            except Exception as error:
                raise ArtifactError("artifact semantic validation failed") from error
            for capture in captured:
                _recertify_capture(capture)
            try:
                final_root_status = os.lstat(root)
            except FileNotFoundError as error:
                raise ArtifactError(
                    f"artifact directory disappeared: {root}"
                ) from error
            _require_directory_status(
                final_root_status, label=f"artifact directory {root}"
            )
            if _status_signature(final_root_status) != _status_signature(root_status):
                raise ArtifactError(
                    f"artifact directory changed during verification: {root}"
                )
    finally:
        for capture in captured:
            capture.stream.close()


def _hash_tar_member(
    archive: tarfile.TarFile,
    member: tarfile.TarInfo,
    *,
    retain: bool,
) -> tuple[str, bytes | None]:
    stream = archive.extractfile(member)
    if stream is None:
        raise ArtifactError(f"archive regular member cannot be read: {member.name}")
    digest = hashlib.sha256()
    total = 0
    retained: bytearray | None = bytearray() if retain else None
    while True:
        chunk = stream.read(_COPY_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > member.size:
            raise ArtifactError(f"archive member exceeds declared size: {member.name}")
        digest.update(chunk)
        if retained is not None:
            retained.extend(chunk)
    if total != member.size:
        raise ArtifactError(f"archive member is truncated: {member.name}")
    return digest.hexdigest(), bytes(retained) if retained is not None else None


def _parse_internal_manifest(
    payload: bytes,
    *,
    spec: ArchiveManifest,
    root_prefix: str,
    regular_digests: Mapping[str, str],
) -> None:
    if len(payload) != spec.size_bytes:
        raise ArtifactError("archive internal manifest size differs")
    if hashlib.sha256(payload).hexdigest() != spec.sha256:
        raise ArtifactError("archive internal manifest SHA-256 differs")
    if not payload.endswith(b"\n"):
        raise ArtifactError("archive internal manifest lacks final LF")
    try:
        lines = payload.decode("ascii").splitlines()
    except UnicodeDecodeError as error:
        raise ArtifactError("archive internal manifest is not ASCII") from error
    if len(lines) != spec.line_count:
        raise ArtifactError("archive internal manifest line count differs")
    declared: dict[str, str] = {}
    ordered_paths: list[str] = []
    for line_number, line in enumerate(lines, start=1):
        match = _MANIFEST_LINE_RE.fullmatch(line)
        if match is None:
            raise ArtifactError(
                f"archive internal manifest line {line_number} is malformed"
            )
        digest, relative = match.groups()
        relative = canonical_posix_path(
            relative,
            label=f"archive internal manifest line {line_number} path",
        )
        full_path = f"{root_prefix}/{relative}"
        if full_path in declared:
            raise ArtifactError("archive internal manifest repeats a path")
        declared[full_path] = digest
        ordered_paths.append(full_path)
    if ordered_paths != sorted(ordered_paths):
        raise ArtifactError("archive internal manifest paths are not sorted")
    expected_paths = set(regular_digests) - {spec.path}
    if set(declared) != expected_paths:
        raise ArtifactError("archive internal manifest coverage differs")
    mismatches = [
        path for path, digest in declared.items() if regular_digests[path] != digest
    ]
    if mismatches:
        raise ArtifactError(
            f"archive internal manifest digest mismatch: {mismatches[0]}"
        )


def verify_opaque_archive(path: Path, content: ArchiveContent) -> None:
    """Verify the exact outer archive and its complete internal closure."""

    stream, before = _open_source_regular(path)
    structure = content.archive
    try:
        if before.st_size != content.size_bytes:
            raise ArtifactError(
                f"artifact file size differs for {path}: "
                f"observed={before.st_size}, expected={content.size_bytes}"
            )
        observed_outer = _sha256_stream(stream, expected_size=content.size_bytes)
        if observed_outer != content.sha256:
            raise ArtifactError(
                f"artifact file SHA-256 differs for {path}: "
                f"observed={observed_outer}, expected={content.sha256}"
            )
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r:gz") as archive:
            members = archive.getmembers()
            if len(members) != structure.member_count:
                raise ArtifactError("archive member count differs")
            names = [member.name for member in members]
            if len(names) != len(set(names)):
                raise ArtifactError("archive contains duplicate member paths")
            folded = [name.casefold() for name in names]
            if len(folded) != len(set(folded)):
                raise ArtifactError("archive contains case-fold-colliding paths")
            regular_members: list[tarfile.TarInfo] = []
            directory_members: list[tarfile.TarInfo] = []
            for member in members:
                name = canonical_posix_path(member.name, label="archive member path")
                if name != structure.root_prefix and not name.startswith(
                    structure.root_prefix + "/"
                ):
                    raise ArtifactError("archive member leaves root_prefix")
                if member.isfile():
                    if member.size < 0:
                        raise ArtifactError("archive member has negative size")
                    regular_members.append(member)
                elif member.isdir():
                    if member.size != 0:
                        raise ArtifactError("archive directory has nonzero size")
                    directory_members.append(member)
                else:
                    raise ArtifactError(
                        f"archive contains forbidden member type: {member.name}"
                    )
            if len(regular_members) != structure.regular_file_count:
                raise ArtifactError("archive regular-file count differs")
            if len(directory_members) != structure.directory_count:
                raise ArtifactError("archive directory count differs")
            root_directories = {member.name for member in directory_members}
            if structure.root_prefix not in root_directories:
                raise ArtifactError("archive lacks its exact root directory")
            total_regular = sum(member.size for member in regular_members)
            maximum_regular = max(member.size for member in regular_members)
            if total_regular != structure.total_regular_size_bytes:
                raise ArtifactError("archive total regular byte count differs")
            if maximum_regular != structure.maximum_regular_file_size_bytes:
                raise ArtifactError("archive maximum regular member size differs")
            regular_digests: dict[str, str] = {}
            manifest_payload: bytes | None = None
            for member in regular_members:
                digest, retained = _hash_tar_member(
                    archive,
                    member,
                    retain=member.name == structure.manifest.path,
                )
                regular_digests[member.name] = digest
                if member.name == structure.manifest.path:
                    manifest_payload = retained
            if manifest_payload is None:
                raise ArtifactError("archive internal manifest is absent")
            _parse_internal_manifest(
                manifest_payload,
                spec=structure.manifest,
                root_prefix=structure.root_prefix,
                regular_digests=regular_digests,
            )
            member_sizes = {member.name: member.size for member in regular_members}
            for critical in structure.critical_members:
                if member_sizes.get(critical.path) != critical.size_bytes:
                    raise ArtifactError(
                        f"critical archive member size differs: {critical.path}"
                    )
                if regular_digests.get(critical.path) != critical.sha256:
                    raise ArtifactError(
                        f"critical archive member SHA-256 differs: {critical.path}"
                    )
        stream.seek(0)
        observed_after = _sha256_stream(stream, expected_size=content.size_bytes)
        if observed_after != content.sha256:
            raise ArtifactError("archive outer bytes changed during verification")
        opened_after = os.fstat(stream.fileno())
        try:
            path_after = os.lstat(path)
        except FileNotFoundError as error:
            raise ArtifactError(f"archive path disappeared: {path}") from error
        _require_regular_status(opened_after, label=f"opened artifact file {path}")
        _require_regular_status(path_after, label=f"artifact file {path}")
        expected_status = _status_signature(before)
        if (
            _status_signature(opened_after) != expected_status
            or _status_signature(path_after) != expected_status
        ):
            raise ArtifactError(f"archive path changed during verification: {path}")
    except ArtifactError:
        raise
    except (tarfile.TarError, EOFError, OSError) as error:
        raise ArtifactError(f"archive cannot be parsed safely: {path}") from error
    finally:
        stream.close()


def _safe_repository_root(root: str | Path) -> Path:
    repository = Path(root).absolute()
    try:
        status = os.lstat(repository)
    except FileNotFoundError as error:
        raise ArtifactError(f"repository root is absent: {repository}") from error
    _require_directory_status(status, label=f"repository root {repository}")
    return repository


def _ensure_safe_parent(root: Path, install_path: str, *, create: bool) -> Path:
    parts = PurePosixPath(install_path).parts
    current = root
    for part in parts[:-1]:
        current = current / part
        try:
            status = os.lstat(current)
        except FileNotFoundError:
            if not create:
                raise ArtifactError(f"artifact parent directory is absent: {current}")
            try:
                current.mkdir(mode=0o700)
            except FileExistsError:
                status = os.lstat(current)
                _require_directory_status(
                    status, label=f"artifact parent directory {current}"
                )
            else:
                status = os.lstat(current)
                _require_directory_status(
                    status, label=f"created artifact parent directory {current}"
                )
        else:
            _require_directory_status(
                status, label=f"artifact parent directory {current}"
            )
    return current


def _artifact_target(
    root: str | Path,
    entry: ArtifactEntry,
    *,
    create_parent: bool,
) -> Path:
    repository = _safe_repository_root(root)
    parent = _ensure_safe_parent(repository, entry.install_path, create=create_parent)
    return parent / PurePosixPath(entry.install_path).name


def verify_artifact(
    index: ArtifactIndex,
    artifact_id: str,
    *,
    root: str | Path,
) -> Path:
    """Verify one installed artifact and return its canonical local path."""

    entry = index.entry(artifact_id)
    target = _artifact_target(root, entry, create_parent=False)
    if entry.kind == "file-set":
        assert isinstance(entry.content, FileSetContent)
        verify_file_set(target, entry.content)
    else:
        assert isinstance(entry.content, ArchiveContent)
        verify_opaque_archive(target, entry.content)
    return target


def _open_source_regular(path: Path) -> tuple[BinaryIO, os.stat_result]:
    try:
        before = os.lstat(path)
    except FileNotFoundError as error:
        raise ArtifactError(f"source artifact is absent: {path}") from error
    _require_regular_status(before, label=f"source artifact {path}")
    try:
        stream = path.open("rb")
    except OSError as error:
        raise ArtifactError(f"cannot open source artifact: {path}") from error
    opened = os.fstat(stream.fileno())
    try:
        _require_regular_status(opened, label=f"opened source artifact {path}")
        if _status_signature(before) != _status_signature(opened):
            raise ArtifactError(f"source artifact changed while opening: {path}")
    except Exception:
        stream.close()
        raise
    return stream, before


def _capture_exact_file(
    source: Path,
    destination: Path,
    *,
    size_bytes: int,
    sha256: str,
) -> _CapturedRegularFile:
    """Copy exact bytes while retaining the verified source descriptor."""

    stream, before = _open_source_regular(source)
    if before.st_size != size_bytes:
        stream.close()
        raise ArtifactError(
            f"source artifact size differs: "
            f"observed={before.st_size}, expected={size_bytes}"
        )
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        descriptor = os.open(destination, flags, 0o600)
    except OSError as error:
        stream.close()
        raise ArtifactError(
            f"cannot create private staging file: {destination}"
        ) from error
    digest = hashlib.sha256()
    total = 0
    try:
        with os.fdopen(descriptor, "wb") as output:
            while True:
                chunk = stream.read(_COPY_CHUNK_BYTES)
                if not chunk:
                    break
                total += len(chunk)
                if total > size_bytes:
                    raise ArtifactError(f"source artifact exceeds size: {source}")
                output.write(chunk)
                digest.update(chunk)
            output.flush()
            os.fsync(output.fileno())
        opened_after = os.fstat(stream.fileno())
        after = os.lstat(source)
        _require_regular_status(opened_after, label=f"opened source artifact {source}")
        _require_regular_status(after, label=f"source artifact {source}")
        if _status_signature(opened_after) != _status_signature(
            before
        ) or _status_signature(after) != _status_signature(before):
            raise ArtifactError(f"source artifact changed while copying: {source}")
        if total != size_bytes:
            raise ArtifactError(
                f"source artifact size differs: observed={total}, expected={size_bytes}"
            )
        observed = digest.hexdigest()
        if observed != sha256:
            raise ArtifactError(
                f"source artifact SHA-256 differs: "
                f"observed={observed}, expected={sha256}"
            )
        return _CapturedRegularFile(
            path=source,
            stream=stream,
            initial_status=before,
            size_bytes=size_bytes,
            sha256=sha256,
        )
    except Exception:
        stream.close()
        try:
            destination.unlink()
        except FileNotFoundError:
            pass
        raise


def _recertify_capture(captured: _CapturedRegularFile) -> None:
    """Rehash one held descriptor and bind its pathname through completion."""

    try:
        captured.stream.seek(0)
        observed = _sha256_stream(captured.stream, expected_size=captured.size_bytes)
        opened_after = os.fstat(captured.stream.fileno())
        path_after = os.lstat(captured.path)
    except OSError as error:
        raise ArtifactError(
            f"source artifact changed during snapshot verification: {captured.path}"
        ) from error
    _require_regular_status(
        opened_after, label=f"opened source artifact {captured.path}"
    )
    _require_regular_status(path_after, label=f"source artifact {captured.path}")
    expected_status = _status_signature(captured.initial_status)
    if (
        _status_signature(opened_after) != expected_status
        or _status_signature(path_after) != expected_status
    ):
        raise ArtifactError(
            f"source artifact changed during snapshot verification: {captured.path}"
        )
    if observed != captured.sha256:
        raise ArtifactError(
            f"source artifact SHA-256 changed during snapshot verification: "
            f"{captured.path}"
        )


def _copy_exact_file(
    source: Path,
    destination: Path,
    *,
    size_bytes: int,
    sha256: str,
) -> None:
    captured = _capture_exact_file(
        source,
        destination,
        size_bytes=size_bytes,
        sha256=sha256,
    )
    captured.stream.close()


def _safe_remove_stage(stage: Path, *, parent: Path) -> None:
    try:
        stage_absolute = stage.absolute()
        parent_absolute = parent.absolute()
        stage_absolute.relative_to(parent_absolute)
    except ValueError as error:  # pragma: no cover - internal invariant
        raise ArtifactError("refusing to remove staging path outside parent") from error
    if not stage.name.startswith(".waferqeq-artifact-stage-"):
        raise ArtifactError("refusing to remove an unrecognized staging path")
    if _lexists(stage):
        shutil.rmtree(stage)


class _InstallLock:
    def __init__(self, parent: Path) -> None:
        self.path = parent / ".waferqeq-artifact-install.lock"
        self.descriptor: int | None = None
        self.identity: tuple[int, int] | None = None

    def __enter__(self) -> "_InstallLock":
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        try:
            descriptor = os.open(self.path, flags, 0o600)
        except FileExistsError as error:
            raise ArtifactError(
                f"artifact installation is already locked: {self.path}"
            ) from error
        self.descriptor = descriptor
        status = os.fstat(descriptor)
        self.identity = (status.st_dev, status.st_ino)
        os.write(descriptor, f"pid={os.getpid()}\n".encode("ascii"))
        os.fsync(descriptor)
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        if self.descriptor is not None:
            os.close(self.descriptor)
            self.descriptor = None
        try:
            status = os.lstat(self.path)
        except FileNotFoundError:
            return
        if self.identity != (status.st_dev, status.st_ino):
            raise ArtifactError("installation lock identity changed")
        _require_regular_status(status, label="artifact installation lock")
        self.path.unlink()


def _rename_noreplace(source: Path, target: Path) -> None:
    if _lexists(target):
        raise ArtifactError(f"artifact target already exists: {target}")
    source_status = os.lstat(source)
    if stat.S_ISREG(source_status.st_mode):
        try:
            os.link(source, target, follow_symlinks=False)
        except FileExistsError as error:
            raise ArtifactError(f"artifact target already exists: {target}") from error
        except OSError as error:
            raise ArtifactError(
                f"cannot atomically install artifact at {target}"
            ) from error
        source.unlink()
        return
    _require_directory_status(source_status, label="staged artifact directory")
    if os.name == "nt":
        try:
            os.rename(source, target)
        except FileExistsError as error:
            raise ArtifactError(f"artifact target already exists: {target}") from error
        except OSError as error:
            raise ArtifactError(
                f"cannot atomically install artifact at {target}"
            ) from error
        return
    if not sys.platform.startswith("linux"):
        raise ArtifactError(
            "atomic no-replace directory installation is unsupported on this host"
        )
    try:
        renameat2 = ctypes.CDLL(None, use_errno=True).renameat2
    except AttributeError as error:
        raise ArtifactError("host libc lacks atomic renameat2") from error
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
    if result == 0:
        return
    error_number = ctypes.get_errno()
    if error_number == errno.EEXIST:
        raise ArtifactError(f"artifact target already exists: {target}")
    if error_number in {errno.ENOSYS, errno.EINVAL}:
        raise ArtifactError("host kernel lacks atomic renameat2 no-replace")
    try:
        detail = os.strerror(error_number)
    except ValueError:
        detail = "unknown error"
    raise ArtifactError(f"cannot atomically install artifact at {target}: {detail}")


def _verify_source_file_set(source: Path, content: FileSetContent) -> None:
    try:
        status = os.lstat(source)
    except FileNotFoundError as error:
        raise ArtifactError(f"source artifact directory is absent: {source}") from error
    _require_directory_status(status, label=f"source artifact directory {source}")
    verify_file_set(source, content)


def install_artifact(
    index: ArtifactIndex,
    artifact_id: str,
    *,
    source: str | Path,
    root: str | Path,
) -> Path:
    """Install one exact local object through private staging without merging."""

    entry = index.entry(artifact_id)
    target = _artifact_target(root, entry, create_parent=True)
    parent = target.parent
    source_path = Path(source).absolute()
    if _lexists(target):
        raise ArtifactError(f"artifact target already exists: {target}")
    with _InstallLock(parent):
        if _lexists(target):
            raise ArtifactError(f"artifact target already exists: {target}")
        stage = Path(
            tempfile.mkdtemp(
                prefix=".waferqeq-artifact-stage-",
                dir=parent,
            )
        )
        os.chmod(stage, 0o700)
        payload = stage / "payload"
        installed = False
        try:
            if entry.kind == "file-set":
                assert isinstance(entry.content, FileSetContent)
                _verify_source_file_set(source_path, entry.content)
                payload.mkdir(mode=0o700)
                for member in entry.content.members:
                    _copy_exact_file(
                        source_path / member.path,
                        payload / member.path,
                        size_bytes=member.size_bytes,
                        sha256=member.sha256,
                    )
                verify_file_set(payload, entry.content)
            else:
                assert isinstance(entry.content, ArchiveContent)
                _copy_exact_file(
                    source_path,
                    payload,
                    size_bytes=entry.content.size_bytes,
                    sha256=entry.content.sha256,
                )
                verify_opaque_archive(payload, entry.content)
            _rename_noreplace(payload, target)
            installed = True
            if entry.kind == "file-set":
                assert isinstance(entry.content, FileSetContent)
                verify_file_set(target, entry.content)
            else:
                assert isinstance(entry.content, ArchiveContent)
                verify_opaque_archive(target, entry.content)
        except Exception:
            if installed and _lexists(target):
                if entry.kind == "file-set":
                    shutil.rmtree(target)
                else:
                    target.unlink()
            raise
        finally:
            _safe_remove_stage(stage, parent=parent)
    return target


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        request: urllib.request.Request,
        file_pointer: BinaryIO,
        code: int,
        message: str,
        headers: Mapping[str, str],
        new_url: str,
    ) -> None:
        return None


def _download_exact(
    source: SourceLocation,
    destination: Path,
    *,
    size_bytes: int,
    sha256: str,
    timeout_seconds: float,
) -> None:
    opener = urllib.request.build_opener(_RejectRedirects())
    request = urllib.request.Request(
        source.url,
        headers={"User-Agent": "WaferQEq-artifact-manager/1"},
    )
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        descriptor = os.open(destination, flags, 0o600)
    except OSError as error:
        raise ArtifactError(
            f"cannot create private download file: {destination}"
        ) from error
    try:
        try:
            response = opener.open(request, timeout=timeout_seconds)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as error:
            raise ArtifactError(
                f"artifact HTTPS retrieval failed: {source.url}"
            ) from error
        digest = hashlib.sha256()
        total = 0
        with response, os.fdopen(descriptor, "wb") as output:
            if response.geturl() != source.url:
                raise ArtifactError("artifact HTTPS retrieval redirected")
            content_length = response.headers.get("Content-Length")
            if content_length is not None:
                try:
                    declared_length = int(content_length)
                except ValueError as error:
                    raise ArtifactError(
                        "artifact Content-Length is malformed"
                    ) from error
                if declared_length != size_bytes:
                    raise ArtifactError("artifact Content-Length differs from index")
            while True:
                chunk = response.read(_COPY_CHUNK_BYTES)
                if not chunk:
                    break
                total += len(chunk)
                if total > size_bytes:
                    raise ArtifactError("download exceeds index-bound byte count")
                output.write(chunk)
                digest.update(chunk)
            output.flush()
            os.fsync(output.fileno())
        if total != size_bytes:
            raise ArtifactError(
                f"download byte count differs: observed={total}, expected={size_bytes}"
            )
        if digest.hexdigest() != sha256:
            raise ArtifactError("download SHA-256 differs from index")
    except Exception:
        try:
            os.close(descriptor)
        except OSError:
            pass
        try:
            destination.unlink()
        except FileNotFoundError:
            pass
        raise


def fetch_artifact(
    index: ArtifactIndex,
    artifact_id: str,
    *,
    root: str | Path,
    timeout_seconds: float = 60.0,
) -> Path:
    """Fetch from exact index-bound HTTPS URLs and install after full checking."""

    if timeout_seconds <= 0:
        raise ArtifactError("timeout_seconds must be positive")
    entry = index.entry(artifact_id)
    if entry.kind == "file-set":
        assert isinstance(entry.content, FileSetContent)
        missing = [
            member.path for member in entry.content.members if not member.sources
        ]
        if missing:
            raise ArtifactError(
                f"artifact has no index-bound HTTPS source for {missing[0]}"
            )
    else:
        assert isinstance(entry.content, ArchiveContent)
        if not entry.content.sources:
            raise ArtifactError("artifact has no index-bound HTTPS source")
    if entry.availability.review_status not in {"approved", "not-required"}:
        raise ArtifactError("artifact retrieval review is not approved")
    repository = _safe_repository_root(root)
    fetch_stage = Path(
        tempfile.mkdtemp(
            prefix=".waferqeq-artifact-stage-",
            dir=repository,
        )
    )
    os.chmod(fetch_stage, 0o700)
    try:
        if entry.kind == "file-set":
            assert isinstance(entry.content, FileSetContent)
            payload = fetch_stage / "source"
            payload.mkdir(mode=0o700)
            for member in entry.content.members:
                _download_exact(
                    member.sources[0],
                    payload / member.path,
                    size_bytes=member.size_bytes,
                    sha256=member.sha256,
                    timeout_seconds=timeout_seconds,
                )
        else:
            assert isinstance(entry.content, ArchiveContent)
            payload = fetch_stage / "source"
            _download_exact(
                entry.content.sources[0],
                payload,
                size_bytes=entry.content.size_bytes,
                sha256=entry.content.sha256,
                timeout_seconds=timeout_seconds,
            )
        return install_artifact(
            index,
            artifact_id,
            source=payload,
            root=repository,
        )
    finally:
        _safe_remove_stage(fetch_stage, parent=repository)


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check, verify, install, or fetch WaferQEq research artifacts."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check-index", help="strictly validate the index")
    check.add_argument(
        "--index",
        type=Path,
        default=Path("evidence/artifact-index-v1.json"),
    )

    for command in ("verify", "install", "fetch"):
        subparser = subparsers.add_parser(command)
        subparser.add_argument(
            "--index",
            type=Path,
            default=Path("evidence/artifact-index-v1.json"),
        )
        subparser.add_argument("--root", type=Path, default=Path.cwd())
        subparser.add_argument("--artifact-id", required=True)
        if command == "install":
            subparser.add_argument("--from", dest="source", type=Path, required=True)
        if command == "fetch":
            subparser.add_argument("--timeout-seconds", type=float, default=60.0)
    return parser


def main(arguments: Sequence[str] | None = None) -> int:
    """CLI entry point shared by ``python -m`` and the thin tool wrapper."""

    parser = _argument_parser()
    parsed = parser.parse_args(arguments)
    try:
        index = load_index(parsed.index)
        if parsed.command == "check-index":
            print(f"index_id={index.index_id}")
            print(f"release_state={index.release_state}")
            print(f"artifact_count={len(index.artifacts)}")
            return 0
        if parsed.command == "verify":
            target = verify_artifact(index, parsed.artifact_id, root=parsed.root)
        elif parsed.command == "install":
            target = install_artifact(
                index,
                parsed.artifact_id,
                source=parsed.source,
                root=parsed.root,
            )
        else:
            target = fetch_artifact(
                index,
                parsed.artifact_id,
                root=parsed.root,
                timeout_seconds=parsed.timeout_seconds,
            )
    except ArtifactError as error:
        parser.error(str(error))
    print(f"artifact_id={parsed.artifact_id}")
    print(f"verified_path={target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
