"""Build and verify the canonical Experiment016 G1 source inventory."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import re
import sys
import tempfile


SCHEMA = "waferqeq.exp016.g1-source-manifest.v2"
VERSION = 2
MODE_SCOPE = "regular-file-mode-normalized-to-100755-if-any-execute-bit-else-100644-v1"
GIT_REGULAR_MODES = frozenset({"100644", "100755"})
RECORDS_DIGEST_SCOPE = "sha256-of-sorted-canonical-ascii-json-file-records-with-lf-v1"
INVENTORY_SCOPE = "all-regular-workspace-files-except-dot-git-and-two-control-files-v1"
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_SOURCE_FILE_BYTES = 64 * 1024 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")


class ManifestError(ValueError):
    """The source manifest or workspace inventory is not exact."""


def _canonical_json_bytes(value: object) -> bytes:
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
            raise ManifestError("duplicate JSON field")
        result[key] = value
    return result


def _reject_constant(_value: str) -> None:
    raise ManifestError("non-finite JSON number")


def _safe_path(value: object) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise ManifestError("manifest path is invalid")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or str(path) != value
        or any(part in {"", ".", ".."} for part in path.parts)
        or path.parts[0] == ".git"
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        raise ManifestError("manifest path is invalid")
    return value


def _snapshot(info: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        stat.S_IFMT(info.st_mode),
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _git_regular_mode(mode: int) -> str:
    return "100755" if mode & 0o111 else "100644"


def _stable_file_record(root: Path, relative: str) -> dict[str, object]:
    path = root / Path(*PurePosixPath(relative).parts)
    try:
        before = path.lstat()
    except OSError as error:
        raise ManifestError("source file cannot be stated") from error
    if not stat.S_ISREG(before.st_mode):
        raise ManifestError("source inventory contains a non-regular file")
    if before.st_size < 0 or before.st_size > MAX_SOURCE_FILE_BYTES:
        raise ManifestError("source file exceeds the byte limit")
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
        if _snapshot(before) != _snapshot(opened) or not stat.S_ISREG(opened.st_mode):
            raise ManifestError("source file identity changed before opening")
        digest = hashlib.sha256()
        total = 0
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_SOURCE_FILE_BYTES:
                raise ManifestError("source file exceeds the byte limit")
            digest.update(chunk)
        after = os.fstat(descriptor)
    except ManifestError:
        raise
    except OSError as error:
        raise ManifestError("source file cannot be read") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
    try:
        after_path = path.lstat()
    except OSError as error:
        raise ManifestError("source path disappeared") from error
    if _snapshot(opened) != _snapshot(after) or _snapshot(opened) != _snapshot(
        after_path
    ):
        raise ManifestError("source file changed while hashing")
    if total != opened.st_size:
        raise ManifestError("source file size changed while hashing")
    return {
        "path": relative,
        "size_bytes": total,
        "sha256": digest.hexdigest(),
        "mode": _git_regular_mode(opened.st_mode),
    }


def _workspace_paths(root: Path, exclusions: set[str]) -> list[str]:
    paths: list[str] = []
    folded: set[str] = set()

    def visit(directory: Path, prefix: PurePosixPath | None = None) -> None:
        try:
            with os.scandir(directory) as iterator:
                entries = sorted(iterator, key=lambda entry: entry.name)
        except OSError as error:
            raise ManifestError("workspace directory cannot be scanned") from error
        for entry in entries:
            if prefix is None and entry.name == ".git":
                continue
            relative_path = (
                PurePosixPath(entry.name) if prefix is None else prefix / entry.name
            )
            relative = _safe_path(relative_path.as_posix())
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError as error:
                raise ManifestError("workspace entry cannot be stated") from error
            if stat.S_ISLNK(info.st_mode):
                raise ManifestError("workspace symlinks are forbidden")
            if stat.S_ISDIR(info.st_mode):
                visit(Path(entry.path), relative_path)
            elif stat.S_ISREG(info.st_mode):
                if relative in exclusions:
                    continue
                casefolded = relative.casefold()
                if casefolded in folded:
                    raise ManifestError("workspace has a case-fold path collision")
                folded.add(casefolded)
                paths.append(relative)
            else:
                raise ManifestError("workspace special files are forbidden")

    visit(root)
    return sorted(paths)


def build_manifest_bytes(
    workspace: Path,
    *,
    contract_path: str,
    manifest_path: str,
) -> tuple[bytes, dict[str, object]]:
    try:
        workspace_info = workspace.lstat()
    except OSError as error:
        raise ManifestError("workspace cannot be stated") from error
    if not stat.S_ISDIR(workspace_info.st_mode):
        raise ManifestError("workspace must be a real directory")
    root = workspace.resolve(strict=True)
    contract_path = _safe_path(contract_path)
    manifest_path = _safe_path(manifest_path)
    if contract_path == manifest_path:
        raise ManifestError("contract and manifest paths must differ")
    exclusions = [contract_path, manifest_path]
    paths = _workspace_paths(root, set(exclusions))
    records = [_stable_file_record(root, relative) for relative in paths]
    record_rows = [_canonical_json_bytes(record) + b"\n" for record in records]
    records_sha256 = hashlib.sha256(b"".join(record_rows)).hexdigest()
    header: dict[str, object] = {
        "schema": SCHEMA,
        "version": VERSION,
        "inventory_scope": INVENTORY_SCOPE,
        "mode_scope": MODE_SCOPE,
        "hash_algorithm": "sha256",
        "entry_count": len(records),
        "records_digest_scope": RECORDS_DIGEST_SCOPE,
        "records_sha256": records_sha256,
        "control_paths_excluded_from_records": exclusions,
    }
    payload = _canonical_json_bytes(header) + b"\n" + b"".join(record_rows)
    if len(payload) > MAX_MANIFEST_BYTES:
        raise ManifestError("source manifest exceeds the byte limit")
    return payload, header


def parse_manifest_bytes(
    payload: bytes,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    if not payload or len(payload) > MAX_MANIFEST_BYTES:
        raise ManifestError("source manifest size differs")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise ManifestError("source manifest must be canonical ASCII") from error
    if "\r" in text or not text.endswith("\n") or text.endswith("\n\n"):
        raise ManifestError("source manifest line endings differ")
    lines = text[:-1].split("\n")
    if len(lines) < 2:
        raise ManifestError("source manifest has no records")
    values: list[object] = []
    for line in lines:
        try:
            value = json.loads(
                line,
                object_pairs_hook=_strict_object,
                parse_constant=_reject_constant,
            )
        except (json.JSONDecodeError, UnicodeError) as error:
            raise ManifestError("source manifest JSON is invalid") from error
        if _canonical_json_bytes(value).decode("ascii") != line:
            raise ManifestError("source manifest JSON is noncanonical")
        values.append(value)
    header = values[0]
    records = values[1:]
    if not isinstance(header, dict) or any(
        not isinstance(item, dict) for item in records
    ):
        raise ManifestError("source manifest record type differs")
    expected_header_keys = {
        "schema",
        "version",
        "inventory_scope",
        "mode_scope",
        "hash_algorithm",
        "entry_count",
        "records_digest_scope",
        "records_sha256",
        "control_paths_excluded_from_records",
    }
    if set(header) != expected_header_keys:
        raise ManifestError("source manifest header shape differs")
    if (
        header["schema"] != SCHEMA
        or type(header["version"]) is not int
        or header["version"] != VERSION
        or header["inventory_scope"] != INVENTORY_SCOPE
        or header["mode_scope"] != MODE_SCOPE
        or header["hash_algorithm"] != "sha256"
        or type(header["entry_count"]) is not int
        or header["entry_count"] != len(records)
        or header["entry_count"] <= 0
        or header["records_digest_scope"] != RECORDS_DIGEST_SCOPE
        or not isinstance(header["records_sha256"], str)
        or SHA256.fullmatch(header["records_sha256"]) is None
    ):
        raise ManifestError("source manifest header value differs")
    exclusions = header["control_paths_excluded_from_records"]
    if (
        not isinstance(exclusions, list)
        or len(exclusions) != 2
        or len(set(exclusions)) != 2
    ):
        raise ManifestError("source manifest exclusions differ")
    for value in exclusions:
        _safe_path(value)
    expected_record_keys = {"path", "mode", "size_bytes", "sha256"}
    previous: str | None = None
    folded: set[str] = set()
    for record in records:
        if set(record) != expected_record_keys:
            raise ManifestError("source manifest file-record shape differs")
        path = _safe_path(record["path"])
        if path in exclusions or (previous is not None and path <= previous):
            raise ManifestError("source manifest paths are not strictly sorted")
        if path.casefold() in folded:
            raise ManifestError("source manifest has a case-fold path collision")
        if (
            type(record["size_bytes"]) is not int
            or record["size_bytes"] < 0
            or record["size_bytes"] > MAX_SOURCE_FILE_BYTES
            or not isinstance(record["sha256"], str)
            or SHA256.fullmatch(record["sha256"]) is None
            or not isinstance(record["mode"], str)
            or record["mode"] not in GIT_REGULAR_MODES
        ):
            raise ManifestError("source manifest file-record value differs")
        previous = path
        folded.add(path.casefold())
    record_rows = [_canonical_json_bytes(record) + b"\n" for record in records]
    if hashlib.sha256(b"".join(record_rows)).hexdigest() != header["records_sha256"]:
        raise ManifestError("source manifest records digest differs")
    return header, records


def verify_workspace(
    workspace: Path,
    payload: bytes,
) -> dict[str, object]:
    header, _records = parse_manifest_bytes(payload)
    exclusions = header["control_paths_excluded_from_records"]
    rebuilt, rebuilt_header = build_manifest_bytes(
        workspace,
        contract_path=exclusions[0],
        manifest_path=exclusions[1],
    )
    if rebuilt != payload:
        raise ManifestError("workspace inventory differs from the source manifest")
    return {
        "entry_count": rebuilt_header["entry_count"],
        "records_sha256": rebuilt_header["records_sha256"],
        "raw_sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _atomic_create(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise ManifestError("manifest output already exists")
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists() or path.is_symlink():
            raise ManifestError("manifest output already exists")
        os.replace(temporary, path)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--contract-path", required=True)
    parser.add_argument("--manifest-path", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        workspace = args.workspace.resolve(strict=True)
        output = args.output.resolve(strict=False)
        try:
            output.relative_to(workspace)
        except ValueError:
            pass
        else:
            raise ManifestError("manifest output must be outside the workspace")
        payload, header = build_manifest_bytes(
            workspace,
            contract_path=args.contract_path,
            manifest_path=args.manifest_path,
        )
        _atomic_create(output, payload)
    except (ManifestError, OSError, ValueError) as error:
        message = " ".join(str(error).split())[:512]
        print(f"G1 source manifest rejected: {message}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "entry_count": header["entry_count"],
                "manifest_sha256": hashlib.sha256(payload).hexdigest(),
                "records_sha256": header["records_sha256"],
                "size_bytes": len(payload),
                "status": "built",
            },
            allow_nan=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
