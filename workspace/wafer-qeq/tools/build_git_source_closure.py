"""Build a deterministic SHA-256 source closure for one committed Git tree.

The closure hashes raw Git blob objects rather than the working directory or
``git archive`` output. Consequently uncommitted edits, ignored files, mtimes,
host paths, export filters, and platform line-ending conversion cannot enter
the record. Hash the emitted file separately and bind that digest in the
external timestamp receipt or downstream experiment manifest.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
from typing import Any


SCHEMA = "waferqeq.git-source-closure"
VERSION = 1


class SourceClosureError(ValueError):
    """Raised when a revision or Git object cannot form a safe closure."""


def canonical_bytes(value: Any) -> bytes:
    """Return the repository's compact, portable JSON encoding."""

    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _canonical_git_path(name: str) -> str:
    if not isinstance(name, str) or not name or chr(92) in name:
        raise SourceClosureError("Git path is not canonical POSIX")
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise SourceClosureError("Git path escapes the repository tree")
    canonical = path.as_posix()
    if canonical != name:
        raise SourceClosureError("Git path is not canonical POSIX")
    return canonical


@dataclass(frozen=True, slots=True)
class GitTreeMember:
    path: str
    git_mode: str
    object_id: str


@dataclass(frozen=True, slots=True)
class SourceEntry:
    path: str
    git_mode: str
    kind: str
    size_bytes: int
    sha256: str
    link_target: str | None = None

    def record(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "git_mode": self.git_mode,
            "kind": self.kind,
            "path": self.path,
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
        }
        if self.link_target is not None:
            result["link_target"] = self.link_target
        return result


def parse_git_tree_listing(payload: bytes) -> tuple[GitTreeMember, ...]:
    """Parse ``git ls-tree -r -z`` without pathname quoting or extraction."""

    if not isinstance(payload, bytes):
        raise TypeError("tree listing must be bytes")
    members: list[GitTreeMember] = []
    observed_paths: set[str] = set()
    for raw_record in payload.split(b"\0"):
        if not raw_record:
            continue
        try:
            metadata, raw_path = raw_record.split(b"\t", 1)
            mode_bytes, kind_bytes, object_id_bytes = metadata.split(b" ", 2)
            mode = mode_bytes.decode("ascii")
            kind = kind_bytes.decode("ascii")
            object_id = object_id_bytes.decode("ascii")
            path = raw_path.decode("utf-8")
        except (ValueError, UnicodeDecodeError) as error:
            raise SourceClosureError("Git tree listing is malformed") from error
        path = _canonical_git_path(path)
        if path in observed_paths:
            raise SourceClosureError(f"duplicate Git path: {path}")
        observed_paths.add(path)
        if kind != "blob" or mode not in {"100644", "100755", "120000"}:
            raise SourceClosureError(
                f"unsupported Git object kind or mode for {path}: {kind} {mode}"
            )
        if len(object_id) not in {40, 64} or any(
            character not in "0123456789abcdef" for character in object_id
        ):
            raise SourceClosureError(f"invalid blob object ID for {path}")
        members.append(GitTreeMember(path=path, git_mode=mode, object_id=object_id))
    return tuple(sorted(members, key=lambda member: member.path))


def source_entries_from_objects(
    members: tuple[GitTreeMember, ...],
    blobs: dict[str, bytes],
) -> tuple[SourceEntry, ...]:
    """Bind parsed tree members to exact raw blob payloads."""

    entries: list[SourceEntry] = []
    for member in members:
        try:
            payload = blobs[member.object_id]
        except KeyError as error:
            raise SourceClosureError(
                f"blob payload is absent for {member.path}"
            ) from error
        if not isinstance(payload, bytes):
            raise TypeError("blob payload must be bytes")
        if member.git_mode == "120000":
            try:
                target = payload.decode("utf-8")
            except UnicodeDecodeError as error:
                raise SourceClosureError(
                    f"symlink target is not UTF-8: {member.path}"
                ) from error
            entries.append(
                SourceEntry(
                    path=member.path,
                    git_mode=member.git_mode,
                    kind="symlink",
                    size_bytes=len(payload),
                    sha256=_sha256(payload),
                    link_target=target,
                )
            )
        else:
            entries.append(
                SourceEntry(
                    path=member.path,
                    git_mode=member.git_mode,
                    kind="file",
                    size_bytes=len(payload),
                    sha256=_sha256(payload),
                )
            )
    return tuple(entries)


def _run_git(
    repository: Path,
    *arguments: str,
    input_payload: bytes | None = None,
) -> bytes:
    try:
        completed = subprocess.run(
            ("git", "-c", f"safe.directory={repository.as_posix()}", *arguments),
            cwd=repository,
            check=True,
            input=input_payload,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except FileNotFoundError as error:
        raise SourceClosureError("git executable is unavailable") from error
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode("utf-8", errors="replace").strip()
        raise SourceClosureError(
            f"git {' '.join(arguments)} failed: {detail}"
        ) from error
    return completed.stdout


def _resolved_hex(repository: Path, expression: str, name: str) -> str:
    value = _run_git(repository, "rev-parse", "--verify", expression)
    try:
        decoded = value.decode("ascii").strip()
    except UnicodeDecodeError as error:
        raise SourceClosureError(f"{name} is not an ASCII object ID") from error
    if len(decoded) not in {40, 64} or any(
        character not in "0123456789abcdef" for character in decoded
    ):
        raise SourceClosureError(f"{name} is not a canonical Git object ID")
    return decoded


def _read_blob_batch(
    repository: Path,
    object_ids: tuple[str, ...],
) -> dict[str, bytes]:
    unique_ids = tuple(dict.fromkeys(object_ids))
    if not unique_ids:
        return {}
    query = b"".join(object_id.encode("ascii") + b"\n" for object_id in unique_ids)
    response = _run_git(
        repository,
        "cat-file",
        "--batch",
        input_payload=query,
    )
    cursor = 0
    blobs: dict[str, bytes] = {}
    for expected_id in unique_ids:
        header_end = response.find(b"\n", cursor)
        if header_end < 0:
            raise SourceClosureError("git cat-file response lacks a header")
        try:
            header_id, kind, size_bytes = (
                response[cursor:header_end].decode("ascii").split(" ")
            )
            size = int(size_bytes)
        except (UnicodeDecodeError, ValueError) as error:
            raise SourceClosureError("git cat-file header is malformed") from error
        if header_id != expected_id or kind != "blob" or size < 0:
            raise SourceClosureError("git cat-file returned an unexpected object")
        start = header_end + 1
        end = start + size
        if end >= len(response) or response[end : end + 1] != b"\n":
            raise SourceClosureError("git cat-file blob framing is malformed")
        blobs[expected_id] = response[start:end]
        cursor = end + 1
    if cursor != len(response):
        raise SourceClosureError("git cat-file returned trailing data")
    return blobs


def build_source_closure(
    repository: Path,
    *,
    revision: str,
    tag: str,
) -> dict[str, Any]:
    """Build a closure for ``revision`` and require ``tag`` to name it."""

    repository = repository.resolve()
    if not repository.is_dir():
        raise SourceClosureError("repository path is not a directory")
    if not isinstance(revision, str) or not revision:
        raise SourceClosureError("revision must be nonempty")
    if (
        not isinstance(tag, str)
        or not tag
        or tag.startswith("-")
        or any(character.isspace() for character in tag)
    ):
        raise SourceClosureError("tag must be a nonempty safe ref name")

    commit = _resolved_hex(repository, f"{revision}^{{commit}}", "commit")
    tag_commit = _resolved_hex(
        repository,
        f"refs/tags/{tag}^{{commit}}",
        "tag commit",
    )
    if tag_commit != commit:
        raise SourceClosureError("tag does not resolve to the requested commit")
    tree = _resolved_hex(repository, f"{commit}^{{tree}}", "tree")
    listing = _run_git(repository, "ls-tree", "-r", "-z", "--full-tree", commit)
    members = parse_git_tree_listing(listing)
    blobs = _read_blob_batch(
        repository,
        tuple(member.object_id for member in members),
    )
    entries = source_entries_from_objects(members, blobs)
    entry_records = [entry.record() for entry in entries]
    return {
        "schema": SCHEMA,
        "version": VERSION,
        "repository_commit": commit,
        "repository_tree": tree,
        "repository_tag": tag,
        "file_count": len(entries),
        "total_bytes": sum(entry.size_bytes for entry in entries),
        "entry_root_sha256": _sha256(canonical_bytes(entry_records)),
        "entries": entry_records,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build a deterministic SHA-256 closure for a tagged Git tree."
    )
    parser.add_argument(
        "--repository",
        type=Path,
        default=Path.cwd(),
        help="Git repository root (default: current directory).",
    )
    parser.add_argument(
        "--revision",
        default="HEAD",
        help="Commit-ish to close (default: HEAD).",
    )
    parser.add_argument(
        "--tag",
        required=True,
        help="Exact refs/tags name that must resolve to the revision.",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing byte-identical or stale output explicitly.",
    )
    return parser


def main() -> int:
    arguments = _parser().parse_args()
    output = arguments.output.resolve()
    if output.exists() and not arguments.force:
        raise SourceClosureError("output exists; pass --force to replace it")
    record = build_source_closure(
        arguments.repository,
        revision=arguments.revision,
        tag=arguments.tag,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(canonical_bytes(record) + b"\n")
    print(f"source_closure_sha256={_sha256(output.read_bytes())}")
    print(f"repository_commit={record['repository_commit']}")
    print(f"repository_tree={record['repository_tree']}")
    print(f"file_count={record['file_count']}")
    print(f"total_bytes={record['total_bytes']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
