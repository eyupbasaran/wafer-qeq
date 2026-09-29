#!/usr/bin/env python3
"""Verify and run a detached historical WaferQEq source overlay.

The live compiler sources are an intentional Experiment 017 successor.  This
tool never changes them.  It verifies a content-addressed predecessor capsule,
materializes a fresh repository copy, applies exactly the declared overrides,
and optionally runs the bound historical tests in that detached copy.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Any, NoReturn


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = (
    ROOT
    / "provenance"
    / "historical_source_overlays"
    / "pre_e17_shared_compiler_v1"
    / "manifest.json"
)
SCHEMA = "waferqeq.historical-source-overlay"
VERSION = 1
SHA256_HEX = frozenset("0123456789abcdef")
IGNORED_DIRECTORY_NAMES = frozenset(
    {".git", ".pytest_cache", ".ruff_cache", "__pycache__"}
)
IGNORED_FILE_SUFFIXES = (".pyc", ".pyo")


class HistoricalOverlayError(RuntimeError):
    """Raised when an overlay input, destination, or replay is unsafe."""


@dataclass(frozen=True, slots=True)
class FileBinding:
    path: str
    byte_count: int
    sha256: str


@dataclass(frozen=True, slots=True)
class OverrideBinding:
    path: str
    payload_path: str
    byte_count: int
    sha256: str
    successor_byte_count: int
    successor_sha256: str


@dataclass(frozen=True, slots=True)
class OverlaySpec:
    root: Path
    manifest_path: Path
    manifest_sha256: str
    overlay_id: str
    copy_files: tuple[str, ...]
    copy_trees: tuple[str, ...]
    authorities: tuple[FileBinding, ...]
    overrides: tuple[OverrideBinding, ...]
    test_files: tuple[FileBinding, ...]


def _fail(message: str) -> NoReturn:
    raise HistoricalOverlayError(message)


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            _fail(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> NoReturn:
    _fail(f"non-finite JSON constant is forbidden: {value}")


def _canonical_json_bytes(value: Any) -> bytes:
    try:
        encoded = json.dumps(
            value,
            sort_keys=True,
            indent=2,
            ensure_ascii=True,
            allow_nan=False,
        )
    except (TypeError, ValueError) as error:
        raise HistoricalOverlayError(
            f"manifest cannot be canonically encoded: {error}"
        ) from error
    return encoded.encode("ascii") + b"\n"


def _parse_manifest(path: Path) -> tuple[dict[str, Any], bytes]:
    payload = _read_regular(path, "overlay manifest")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise HistoricalOverlayError("overlay manifest must be ASCII") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as error:
        raise HistoricalOverlayError(
            f"overlay manifest is invalid JSON: {error}"
        ) from error
    if type(value) is not dict:
        _fail("overlay manifest must be a JSON object")
    if payload != _canonical_json_bytes(value):
        _fail("overlay manifest bytes are not canonical")
    return value, payload


def _require_keys(
    value: object,
    expected: frozenset[str],
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict:
        _fail(f"{context} must be an object")
    record = value
    if frozenset(record) != expected:
        _fail(
            f"{context} fields differ: "
            f"observed={sorted(record)}, expected={sorted(expected)}"
        )
    return record


def _require_nonempty_string(value: object, context: str) -> str:
    if type(value) is not str or not value:
        _fail(f"{context} must be a nonempty exact string")
    return value


def _require_sha256(value: object, context: str) -> str:
    digest = _require_nonempty_string(value, context)
    if len(digest) != 64 or any(character not in SHA256_HEX for character in digest):
        _fail(f"{context} must be a lowercase SHA-256 digest")
    return digest


def _require_positive_int(value: object, context: str) -> int:
    if type(value) is not int or value <= 0:
        _fail(f"{context} must be a positive exact integer")
    return value


def _require_relative_path(value: object, context: str) -> str:
    path_text = _require_nonempty_string(value, context)
    if "\\" in path_text:
        _fail(f"{context} must use canonical POSIX separators")
    pure = PurePosixPath(path_text)
    if (
        pure.is_absolute()
        or pure.as_posix() != path_text
        or any(part in {"", ".", ".."} for part in pure.parts)
    ):
        _fail(f"{context} is not a canonical repository-relative path")
    return path_text


def _repository_path(root: Path, relative: str) -> Path:
    candidate = root.joinpath(*PurePosixPath(relative).parts)
    resolved_root = root.resolve()
    resolved_candidate = candidate.resolve(strict=False)
    if (
        resolved_candidate == resolved_root
        or resolved_root not in resolved_candidate.parents
    ):
        _fail(f"path escapes repository root: {relative}")
    return candidate


def _read_regular(path: Path, context: str) -> bytes:
    try:
        metadata = path.lstat()
    except OSError as error:
        raise HistoricalOverlayError(
            f"cannot stat {context}: {path}: {error}"
        ) from error
    if path.is_symlink() or not stat.S_ISREG(metadata.st_mode):
        _fail(f"{context} is not a regular non-symlink file: {path}")
    try:
        return path.read_bytes()
    except OSError as error:
        raise HistoricalOverlayError(
            f"cannot read {context}: {path}: {error}"
        ) from error


def _verify_file(path: Path, binding: FileBinding, context: str) -> bytes:
    payload = _read_regular(path, context)
    if len(payload) != binding.byte_count:
        _fail(
            f"{context} byte count differs for {binding.path}: "
            f"observed={len(payload)}, expected={binding.byte_count}"
        )
    observed = hashlib.sha256(payload).hexdigest()
    if observed != binding.sha256:
        _fail(
            f"{context} SHA-256 differs for {binding.path}: "
            f"observed={observed}, expected={binding.sha256}"
        )
    return payload


def _parse_file_bindings(
    value: object,
    context: str,
) -> tuple[FileBinding, ...]:
    if type(value) is not list or not value:
        _fail(f"{context} must be a nonempty array")
    bindings: list[FileBinding] = []
    for index, item in enumerate(value):
        record = _require_keys(
            item,
            frozenset({"bytes", "path", "sha256"}),
            f"{context}[{index}]",
        )
        bindings.append(
            FileBinding(
                path=_require_relative_path(record["path"], f"{context}[{index}].path"),
                byte_count=_require_positive_int(
                    record["bytes"], f"{context}[{index}].bytes"
                ),
                sha256=_require_sha256(record["sha256"], f"{context}[{index}].sha256"),
            )
        )
    paths = tuple(binding.path for binding in bindings)
    if paths != tuple(sorted(set(paths))):
        _fail(f"{context} paths must be sorted and unique")
    return tuple(bindings)


def _parse_overrides(value: object) -> tuple[OverrideBinding, ...]:
    if type(value) is not list or not value:
        _fail("overrides must be a nonempty array")
    bindings: list[OverrideBinding] = []
    expected = frozenset(
        {
            "bytes",
            "path",
            "payload_path",
            "sha256",
            "successor_bytes",
            "successor_sha256",
        }
    )
    for index, item in enumerate(value):
        record = _require_keys(item, expected, f"overrides[{index}]")
        bindings.append(
            OverrideBinding(
                path=_require_relative_path(record["path"], f"overrides[{index}].path"),
                payload_path=_require_relative_path(
                    record["payload_path"], f"overrides[{index}].payload_path"
                ),
                byte_count=_require_positive_int(
                    record["bytes"], f"overrides[{index}].bytes"
                ),
                sha256=_require_sha256(record["sha256"], f"overrides[{index}].sha256"),
                successor_byte_count=_require_positive_int(
                    record["successor_bytes"],
                    f"overrides[{index}].successor_bytes",
                ),
                successor_sha256=_require_sha256(
                    record["successor_sha256"],
                    f"overrides[{index}].successor_sha256",
                ),
            )
        )
    paths = tuple(binding.path for binding in bindings)
    payload_paths = tuple(binding.payload_path for binding in bindings)
    if paths != tuple(sorted(set(paths))):
        _fail("override paths must be sorted and unique")
    if len(payload_paths) != len(set(payload_paths)):
        _fail("override payload paths must be unique")
    return tuple(bindings)


def _parse_relative_path_list(value: object, context: str) -> tuple[str, ...]:
    if type(value) is not list or not value:
        _fail(f"{context} must be a nonempty array")
    paths = tuple(
        _require_relative_path(item, f"{context}[{index}]")
        for index, item in enumerate(value)
    )
    if paths != tuple(sorted(set(paths))):
        _fail(f"{context} must be sorted and unique")
    return paths


def load_and_verify(
    *,
    root: Path = ROOT,
    manifest_path: Path = DEFAULT_MANIFEST,
) -> OverlaySpec:
    """Load a manifest and verify every live and archived control input."""

    resolved_root = root.resolve()
    resolved_manifest = manifest_path.resolve()
    if resolved_root not in resolved_manifest.parents:
        _fail("overlay manifest must reside beneath the repository root")
    record, manifest_payload = _parse_manifest(resolved_manifest)
    expected_top = frozenset(
        {
            "copy_files",
            "copy_trees",
            "forbid_in_place_materialization",
            "historical_authorities",
            "nonclaims",
            "overlay_id",
            "overrides",
            "recovery",
            "schema",
            "test_files",
            "version",
        }
    )
    _require_keys(record, expected_top, "overlay manifest")
    if record["schema"] != SCHEMA or type(record["schema"]) is not str:
        _fail("overlay manifest schema differs")
    if record["version"] != VERSION or type(record["version"]) is not int:
        _fail("overlay manifest version differs")
    if record["forbid_in_place_materialization"] is not True:
        _fail("overlay must forbid in-place materialization")
    nonclaims = _require_keys(
        record["nonclaims"],
        frozenset(
            {
                "contemporaneous_git_commit_recovered",
                "historical_timestamp_authenticated",
                "live_successor_may_be_replaced_in_place",
                "older_rectilinear_receipts_fully_replayable",
            }
        ),
        "nonclaims",
    )
    if any(value is not False for value in nonclaims.values()):
        _fail("every overlay nonclaim must be exactly false")
    recovery = _require_keys(
        record["recovery"],
        frozenset({"corroboration", "discovered_utc_date", "source_label"}),
        "recovery",
    )
    for key, value in recovery.items():
        _require_nonempty_string(value, f"recovery.{key}")

    spec = OverlaySpec(
        root=resolved_root,
        manifest_path=resolved_manifest,
        manifest_sha256=hashlib.sha256(manifest_payload).hexdigest(),
        overlay_id=_require_nonempty_string(record["overlay_id"], "overlay_id"),
        copy_files=_parse_relative_path_list(record["copy_files"], "copy_files"),
        copy_trees=_parse_relative_path_list(record["copy_trees"], "copy_trees"),
        authorities=_parse_file_bindings(
            record["historical_authorities"], "historical_authorities"
        ),
        overrides=_parse_overrides(record["overrides"]),
        test_files=_parse_file_bindings(record["test_files"], "test_files"),
    )

    for relative in spec.copy_files:
        _read_regular(_repository_path(spec.root, relative), f"copy file {relative}")
    for relative in spec.copy_trees:
        source = _repository_path(spec.root, relative)
        try:
            metadata = source.lstat()
        except OSError as error:
            raise HistoricalOverlayError(
                f"cannot stat copy tree {relative}: {error}"
            ) from error
        if source.is_symlink() or not stat.S_ISDIR(metadata.st_mode):
            _fail(f"copy tree is not a regular non-symlink directory: {relative}")

    for binding in spec.authorities:
        _verify_file(
            _repository_path(spec.root, binding.path),
            binding,
            "historical authority",
        )
    for binding in spec.test_files:
        _verify_file(
            _repository_path(spec.root, binding.path),
            binding,
            "historical replay test",
        )
    for binding in spec.overrides:
        payload_binding = FileBinding(
            binding.payload_path,
            binding.byte_count,
            binding.sha256,
        )
        _verify_file(
            _repository_path(spec.root, binding.payload_path),
            payload_binding,
            "archived override",
        )
        successor_binding = FileBinding(
            binding.path,
            binding.successor_byte_count,
            binding.successor_sha256,
        )
        _verify_file(
            _repository_path(spec.root, binding.path),
            successor_binding,
            "live successor",
        )
        if not any(
            binding.path == tree or binding.path.startswith(tree + "/")
            for tree in spec.copy_trees
        ):
            _fail(f"override is not contained by a copied tree: {binding.path}")
    return spec


def _copy_regular_file(source: Path, destination: Path, context: str) -> None:
    _read_regular(source, context)
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copyfile(source, destination, follow_symlinks=False)
    except OSError as error:
        raise HistoricalOverlayError(
            f"cannot copy {context}: {source} -> {destination}: {error}"
        ) from error


def _copy_tree_strict(source: Path, destination: Path, relative: str) -> None:
    try:
        destination.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        raise HistoricalOverlayError(
            f"cannot create copied tree {destination}: {error}"
        ) from error
    for directory, directory_names, file_names in os.walk(
        source, topdown=True, followlinks=False
    ):
        directory_path = Path(directory)
        kept_directories: list[str] = []
        for name in sorted(directory_names):
            if name in IGNORED_DIRECTORY_NAMES:
                continue
            child = directory_path / name
            try:
                metadata = child.lstat()
            except OSError as error:
                raise HistoricalOverlayError(
                    f"cannot stat copy-tree directory {child}: {error}"
                ) from error
            if child.is_symlink() or not stat.S_ISDIR(metadata.st_mode):
                _fail(f"copy tree contains a non-directory or symlink: {child}")
            kept_directories.append(name)
        directory_names[:] = kept_directories
        relative_directory = directory_path.relative_to(source)
        target_directory = destination / relative_directory
        target_directory.mkdir(parents=True, exist_ok=True)
        for name in sorted(file_names):
            if name.endswith(IGNORED_FILE_SUFFIXES):
                continue
            child = directory_path / name
            target = target_directory / name
            _copy_regular_file(
                child,
                target,
                f"copy tree {relative}/{relative_directory.as_posix()}/{name}",
            )


def _destination_is_safe(root: Path, destination: Path) -> Path:
    resolved_root = root.resolve()
    resolved_destination = destination.resolve(strict=False)
    if (
        resolved_destination == resolved_root
        or resolved_root in resolved_destination.parents
    ):
        _fail("destination must be outside the live repository")
    if destination.exists() or destination.is_symlink():
        _fail("destination must not already exist")
    return resolved_destination


def materialize(spec: OverlaySpec, destination: Path) -> dict[str, Any]:
    """Materialize the verified overlay into a fresh external directory."""

    target_root = _destination_is_safe(spec.root, destination)
    try:
        target_root.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        raise HistoricalOverlayError(
            f"cannot create overlay destination {target_root}: {error}"
        ) from error

    for relative in spec.copy_trees:
        _copy_tree_strict(
            _repository_path(spec.root, relative),
            _repository_path(target_root, relative),
            relative,
        )
    for relative in spec.copy_files:
        _copy_regular_file(
            _repository_path(spec.root, relative),
            _repository_path(target_root, relative),
            f"copy file {relative}",
        )
    for binding in spec.test_files:
        _copy_regular_file(
            _repository_path(spec.root, binding.path),
            _repository_path(target_root, binding.path),
            f"historical replay test {binding.path}",
        )
    for binding in spec.overrides:
        source = _repository_path(spec.root, binding.payload_path)
        target = _repository_path(target_root, binding.path)
        _copy_regular_file(source, target, f"override {binding.path}")
        _verify_file(
            target,
            FileBinding(binding.path, binding.byte_count, binding.sha256),
            "materialized override",
        )
    for binding in spec.authorities:
        _verify_file(
            _repository_path(target_root, binding.path),
            binding,
            "materialized historical authority",
        )
    for binding in spec.test_files:
        _verify_file(
            _repository_path(target_root, binding.path),
            binding,
            "materialized historical replay test",
        )
    return {
        "authority_count": len(spec.authorities),
        "destination": str(target_root),
        "manifest_sha256": spec.manifest_sha256,
        "overlay_id": spec.overlay_id,
        "override_count": len(spec.overrides),
        "status": "materialized",
        "test_file_count": len(spec.test_files),
    }


def _validate_node(node: str, spec: OverlaySpec) -> str:
    value = _require_nonempty_string(node, "test node")
    relative = value.split("::", 1)[0]
    allowed = frozenset(binding.path for binding in spec.test_files)
    if relative not in allowed:
        _fail(f"test node is outside the bound historical files: {value}")
    return value


def run_tests(
    spec: OverlaySpec,
    *,
    selection: str,
    nodes: tuple[str, ...],
    junit: Path | None,
    timeout_seconds: int,
) -> int:
    """Run bound historical tests inside a disposable materialization."""

    if type(timeout_seconds) is not int or timeout_seconds <= 0:
        _fail("timeout_seconds must be a positive exact integer")
    if selection not in {"all", "artifact-required", "non-artifact"}:
        _fail(f"unsupported historical test selection: {selection}")
    selected_nodes = (
        tuple(_validate_node(node, spec) for node in nodes)
        if nodes
        else tuple(binding.path for binding in spec.test_files)
    )
    if junit is not None:
        resolved_junit = junit.resolve(strict=False)
        if resolved_junit.exists() or resolved_junit.is_symlink():
            _fail("JUnit output path must not already exist")
        resolved_junit.parent.mkdir(parents=True, exist_ok=True)
    else:
        resolved_junit = None

    with tempfile.TemporaryDirectory(
        prefix="waferqeq-historical-overlay-"
    ) as temporary:
        target_root = Path(temporary) / "repository"
        materialize(spec, target_root)
        command = [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "--strict-markers",
            "--tb=short",
        ]
        if selection == "artifact-required":
            command.extend(["-m", "artifact_required"])
        elif selection == "non-artifact":
            command.extend(["-m", "not artifact_required"])
        if resolved_junit is not None:
            command.append(f"--junitxml={resolved_junit}")
        command.extend(selected_nodes)
        environment = os.environ.copy()
        environment.update(
            {
                "BLIS_NUM_THREADS": "1",
                "MKL_NUM_THREADS": "1",
                "NUMEXPR_NUM_THREADS": "1",
                "OMP_NUM_THREADS": "1",
                "OPENBLAS_NUM_THREADS": "1",
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONHASHSEED": "0",
                "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                "VECLIB_MAXIMUM_THREADS": "1",
            }
        )
        try:
            completed = subprocess.run(
                command,
                cwd=target_root,
                env=environment,
                check=False,
                timeout=timeout_seconds,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise HistoricalOverlayError(
                f"historical pytest subprocess failed to run: {error}"
            ) from error
    return completed.returncode


def _json_line(value: dict[str, Any]) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("verify")
    materialize_parser = subparsers.add_parser("materialize")
    materialize_parser.add_argument("--destination", type=Path, required=True)
    run_parser = subparsers.add_parser("run-tests")
    run_parser.add_argument(
        "--selection",
        choices=("all", "artifact-required", "non-artifact"),
        default="all",
    )
    run_parser.add_argument("--node", action="append", default=[])
    run_parser.add_argument("--junit", type=Path)
    run_parser.add_argument("--timeout-seconds", type=int, default=300)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        root = arguments.root.resolve()
        manifest = arguments.manifest
        if not manifest.is_absolute():
            manifest = root / manifest
        spec = load_and_verify(root=root, manifest_path=manifest)
        if arguments.command == "verify":
            print(
                _json_line(
                    {
                        "authority_count": len(spec.authorities),
                        "manifest_sha256": spec.manifest_sha256,
                        "overlay_id": spec.overlay_id,
                        "override_count": len(spec.overrides),
                        "status": "verified",
                        "test_file_count": len(spec.test_files),
                    }
                )
            )
        elif arguments.command == "materialize":
            print(_json_line(materialize(spec, arguments.destination)))
        elif arguments.command == "run-tests":
            return run_tests(
                spec,
                selection=arguments.selection,
                nodes=tuple(arguments.node),
                junit=arguments.junit,
                timeout_seconds=arguments.timeout_seconds,
            )
        else:  # pragma: no cover - argparse enforces commands.
            _fail(f"unsupported command: {arguments.command}")
    except HistoricalOverlayError as error:
        print(f"historical source overlay failed: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
