"""Fail-closed, development-only Experiment016 compile observation importer.

File contents and receipt claims are treated as hostile evidence.  This
module invokes only the sibling ``compiler_facts_v2.py`` for compiler-fact
parsing.  The supported CLI is a direct-file invocation, so package
``__init__.py`` is not executed.  Namespace-level race freedom still requires
externally established private, quiescent, read-only custody; this importer
does not claim to prove that precondition.

The module does not import the compiler wrapper or first-generation auditor,
invoke a compiler, materialize generated files, construct an SDK runtime, or
launch a simulator/WSE.

The output is always non-authorizing.  Receipt-embedded stdout/stderr bytes
are retained exactly and checked for internal consistency, but their compiler
origin is not authenticated.  Likewise, successfully parsed compiler facts
remain development observations rather than execution or timing authority.
"""

from __future__ import annotations

import argparse
import ast
import base64
import binascii
from dataclasses import asdict, is_dataclass
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
from typing import Any


def _load_compiler_facts() -> object:
    path = Path(__file__).resolve(strict=True).with_name("compiler_facts_v2.py")
    module_name = "_waferqeq_experiment016_observer_compiler_facts_v2"
    specification = importlib.util.spec_from_file_location(module_name, path)
    if specification is None or specification.loader is None:
        raise RuntimeError("cannot load sibling compiler_facts_v2.py")
    module = importlib.util.module_from_spec(specification)
    sys.modules[module_name] = module
    specification.loader.exec_module(module)
    return module


facts = _load_compiler_facts()


OBSERVATION_SCHEMA = "waferqeq.experiment016.compile-observation.v2"
OBSERVATION_VERSION = 2
RECEIPT_SCHEMA = "waferqeq.experiment016.development-compile-receipt"
RECEIPT_VERSION = 3
CSLC_DRIVER_INTERNAL_PATH = (
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/"
    "bin/cslc-driver"
)
VERSION_PROBE_ARGUMENTS = ("--version",)
EXPECTED_CSLC_VERSION_STDOUT = b"CSL version 2.10 (Cerebras SDK)\n"
SOURCE_PACKAGE_SCHEMA = "waferqeq.experiment016.source-package.v2"
LINE_IMAGE_SCHEMA = "waferqeq.experiment016.line-image.v2"
TCB_SCHEMA = "waferqeq.experiment016.checker-tcb.v1"
TCB_VERSION = 1
TCB_SOURCE_NAMES = (
    "checker_tcb_v1.py",
    "compiler_facts_v2.py",
    "observe_compile_v2.py",
)
TCB_DYNAMIC_DEPENDENCIES = {
    "observe_compile_v2.py": ("compiler_facts_v2.py",),
}
TCB_PROHIBITED_MODULE_ROOTS = (
    "audit_compile",
    "cerebras",
    "cerebras_appliance",
    "compile_development",
    "ftplib",
    "http",
    "paramiko",
    "requests",
    "runtime_production_child",
    "runtime_production_parent",
    "runtime_production_protocol",
    "runtime_untimed",
    "socket",
    "subprocess",
    "urllib",
)
TCB_INVOCATION_PROFILES = {
    "checker_tcb_generation": {
        "argv_template": [
            "python3",
            "experiments/016_generic_csl_backend/checker_tcb_v1.py",
        ],
        "interpreter_identity_authenticated": False,
        "mode": "direct-file",
        "package_init_executed": False,
        "working_directory": "repository-root",
    },
    "compile_observation": {
        "argv_template": [
            "python3",
            "experiments/016_generic_csl_backend/observe_compile_v2.py",
            "--run-root",
            "<absolute-run-root>",
            "--output",
            "<absolute-output-path>",
        ],
        "interpreter_identity_authenticated": False,
        "mode": "direct-file",
        "package_init_executed": False,
        "working_directory": "repository-root",
    },
}

MAX_RECEIPT_BYTES = 16 * 1024 * 1024
MAX_TCB_BYTES = 4 * 1024 * 1024
DEFAULT_MAX_STREAM_BYTES = 4 * 1024 * 1024
DEFAULT_MAX_FACT_FILE_BYTES = 128 * 1024 * 1024
DEFAULT_MAX_TREE_ENTRIES = 100_000
DEFAULT_MAX_TREE_BYTES = 2 * 1024 * 1024 * 1024
MAX_JSON_DEPTH = 64
MAX_JSON_CONTAINER_ITEMS = 200_000

DOCUMENTED_ARGV = (
    "cslc",
    "./layout.csl",
    "--arch=wse3",
    "--fabric-dims=10,3",
    "--fabric-offsets=4,1",
    "--params=width:3,height:1,REDUCE_COLOR_ID:8",
    "--memcpy",
    "--channels=1",
    "--width-west-buf=0",
    "--width-east-buf=0",
    "-o",
    "out",
    "--out-routes",
)

FROZEN_SOURCE_PATHS = (
    "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/LICENSE",
    "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/NOTICE",
    "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/layout.csl",
    "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/pe.csl",
    "experiments/016_generic_csl_backend/__init__.py",
    "experiments/016_generic_csl_backend/abi.py",
    "experiments/016_generic_csl_backend/emit_line_image.py",
    "experiments/016_generic_csl_backend/layout.csl",
    "experiments/016_generic_csl_backend/lowering.py",
    "experiments/016_generic_csl_backend/pe.csl",
    "experiments/016_generic_csl_backend/replay.py",
    "experiments/016_generic_csl_backend/run_line.py",
    "experiments/016_generic_csl_backend/verify.py",
)

EXPECTED_TRUST = {
    "classification": "development-only-compiler-untrusted",
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "simulator_launch_authorized": False,
    "wse_launch_authorized": False,
}
NONELIGIBILITY = {
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "production_claim_eligible": False,
    "simulator_launch_authorized": False,
    "timing_eligible": False,
    "wse_launch_authorized": False,
}

_SHA256 = re.compile(r"[0-9a-f]{64}")
_PROGRAM_ELF = re.compile(r"bin/out_(0|[1-9][0-9]*)_(0|[1-9][0-9]*)\.elf")
_HELPER_ELF = re.compile(r"(east|west)/bin/out_(0|[1-9][0-9]*)_(0|[1-9][0-9]*)\.elf")
_RESOURCE_NAME = re.compile(
    r"(?:^|[-_.])(?:memory|resource|usage|stats?)(?:[-_.]|$)",
    re.IGNORECASE,
)
_EXPECTED_PROGRAM_PATHS = (
    "bin/out_0_0.elf",
    "bin/out_1_0.elf",
    "bin/out_2_0.elf",
)
_DSR_SECTION_NAMES = frozenset(
    {
        ".data.hi",
        ".data.lo",
        ".fabric_routes",
        ".fabric_switches",
        ".filters",
    }
)


class CompileObservationError(RuntimeError):
    """A hostile observation cannot be safely or consistently imported."""


class ObservationPathError(CompileObservationError):
    """An input path, file, directory, or tree identity is unsafe."""


class ObservationSchemaError(CompileObservationError):
    """A receipt, source-package record, or TCB record is malformed."""


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ObservationSchemaError(f"duplicate JSON field {key!r}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise ObservationSchemaError(f"non-finite JSON value {value!r}")


def _validate_json_shape(
    value: object,
    *,
    context: str,
    depth: int = 0,
) -> None:
    if depth > MAX_JSON_DEPTH:
        raise ObservationSchemaError(f"{context} exceeds the JSON depth bound")
    if value is None or isinstance(value, (bool, str)):
        return
    if type(value) is int:
        if value < -(1 << 63) or value > (1 << 63) - 1:
            raise ObservationSchemaError(f"{context} contains an out-of-range integer")
        return
    if isinstance(value, float):
        raise ObservationSchemaError(f"{context} contains a float")
    if isinstance(value, list):
        if len(value) > MAX_JSON_CONTAINER_ITEMS:
            raise ObservationSchemaError(f"{context} exceeds the JSON array-item bound")
        for item in value:
            _validate_json_shape(
                item,
                context=context,
                depth=depth + 1,
            )
        return
    if isinstance(value, dict):
        if len(value) > MAX_JSON_CONTAINER_ITEMS:
            raise ObservationSchemaError(
                f"{context} exceeds the JSON object-item bound"
            )
        if any(not isinstance(key, str) for key in value):
            raise ObservationSchemaError(f"{context} contains a non-string object key")
        for item in value.values():
            _validate_json_shape(
                item,
                context=context,
                depth=depth + 1,
            )
        return
    raise ObservationSchemaError(f"{context} contains unsupported JSON value type")


def _strict_json(
    payload: bytes,
    *,
    context: str,
    canonical: bool = False,
) -> object:
    try:
        text = payload.decode("ascii" if canonical else "utf-8")
    except UnicodeDecodeError as error:
        raise ObservationSchemaError(
            f"{context} has an invalid text encoding"
        ) from error
    try:
        decoder = json.JSONDecoder(
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
        value, end = decoder.raw_decode(text)
    except (
        json.JSONDecodeError,
        RecursionError,
        ValueError,
    ) as error:
        raise ObservationSchemaError(f"{context} is not strict JSON") from error
    if text[end:].strip():
        raise ObservationSchemaError(f"{context} has trailing JSON content")
    _validate_json_shape(value, context=context)
    if canonical and payload != _canonical_json_bytes(value) + b"\n":
        raise ObservationSchemaError(
            f"{context} is not canonical ASCII JSON plus one newline"
        )
    return value


def _object(
    value: object,
    *,
    context: str,
    exact_keys: frozenset[str] | None = None,
) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ObservationSchemaError(f"{context} is not an object")
    if exact_keys is not None and frozenset(value) != exact_keys:
        raise ObservationSchemaError(f"{context} fields differ")
    return value


def _array(value: object, *, context: str) -> list[object]:
    if not isinstance(value, list):
        raise ObservationSchemaError(f"{context} is not an array")
    return value


def _exact_int(value: object, *, context: str, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ObservationSchemaError(f"{context} is not an exact integer")
    return value


def _sha256_text(value: object, *, context: str) -> str:
    if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
        raise ObservationSchemaError(f"{context} is not a lowercase SHA-256")
    return value


def _safe_relative(name: str) -> PurePosixPath:
    parsed = PurePosixPath(name)
    if (
        not name
        or "\\" in name
        or parsed.is_absolute()
        or "." in parsed.parts
        or ".." in parsed.parts
        or parsed.as_posix() != name
    ):
        raise ObservationPathError(f"unsafe relative path {name!r}")
    return parsed


def _stat_is_reparse(info: os.stat_result) -> bool:
    attributes = getattr(info, "st_file_attributes", 0)
    marker = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(attributes & marker)


def _stat_identity(
    info: os.stat_result,
) -> tuple[int, int, int, int, int, int]:
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_size),
        int(getattr(info, "st_mtime_ns", 0)),
        int(info.st_mode),
        int(info.st_nlink),
    )


def _safe_directory(path: Path, *, parent: Path | None = None) -> Path:
    try:
        info = path.lstat()
    except FileNotFoundError as error:
        raise ObservationPathError(f"directory is absent: {path}") from error
    if (
        stat.S_ISLNK(info.st_mode)
        or _stat_is_reparse(info)
        or not stat.S_ISDIR(info.st_mode)
    ):
        raise ObservationPathError(f"unsafe directory: {path}")
    resolved = path.resolve(strict=True)
    if parent is not None:
        try:
            resolved.relative_to(parent)
        except ValueError as error:
            raise ObservationPathError(
                f"directory escapes its trusted root: {path}"
            ) from error
    return resolved


def _observe_regular_file(
    path: Path,
    *,
    parent: Path,
    max_bytes: int,
    capture: bool,
    expected_lstat: os.stat_result | None = None,
) -> tuple[dict[str, object], bytes | None]:
    before = path.lstat() if expected_lstat is None else expected_lstat
    if (
        stat.S_ISLNK(before.st_mode)
        or _stat_is_reparse(before)
        or not stat.S_ISREG(before.st_mode)
        or int(before.st_nlink) != 1
    ):
        raise ObservationPathError(f"unsafe regular-file input: {path}")
    if int(before.st_size) > max_bytes:
        raise ObservationPathError(f"file exceeds its byte bound: {path}")
    resolved = path.resolve(strict=True)
    try:
        relative = resolved.relative_to(parent).as_posix()
    except ValueError as error:
        raise ObservationPathError(f"file escapes its trusted root: {path}") from error
    _safe_relative(relative)
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    digest = hashlib.sha256()
    payload = bytearray() if capture else None
    size = 0
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            raise ObservationPathError(f"opened input is not regular: {path}")
        if _stat_identity(opened) != _stat_identity(before):
            raise ObservationPathError(f"file identity changed before read: {path}")
        while size < int(before.st_size):
            chunk = os.read(
                descriptor,
                min(1 << 20, int(before.st_size) - size),
            )
            if not chunk:
                raise ObservationPathError(f"file ended before its lstat size: {path}")
            size += len(chunk)
            digest.update(chunk)
            if payload is not None:
                payload.extend(chunk)
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after_path = path.lstat()
    except FileNotFoundError as error:
        raise ObservationPathError(f"file disappeared while read: {path}") from error
    identity = _stat_identity(before)
    if _stat_identity(after_open) != identity or _stat_identity(after_path) != identity:
        raise ObservationPathError(f"file changed while read: {path}")
    record: dict[str, object] = {
        "mode_octal": format(stat.S_IMODE(before.st_mode), "04o"),
        "path": relative,
        "sha256": digest.hexdigest(),
        "size_bytes": size,
    }
    return record, bytes(payload) if payload is not None else None


def _inventory_tree(
    root: Path,
    *,
    max_entries: int,
    max_total_bytes: int,
) -> dict[str, object]:
    if (
        type(max_entries) is not int
        or type(max_total_bytes) is not int
        or max_entries <= 0
        or max_total_bytes <= 0
    ):
        raise ValueError("tree bounds must be positive exact integers")
    resolved_root = _safe_directory(root)
    root_before = root.lstat()
    candidates: list[tuple[str, Path, os.stat_result]] = []
    directories: list[dict[str, object]] = []
    entry_count = 0
    declared_bytes = 0
    for directory, names, filenames in os.walk(root, followlinks=False):
        names.sort()
        filenames.sort()
        directory_path = Path(directory)
        resolved_directory = _safe_directory(
            directory_path,
            parent=resolved_root,
        )
        if resolved_directory != resolved_root:
            relative = resolved_directory.relative_to(resolved_root).as_posix()
            _safe_relative(relative)
            info = directory_path.lstat()
            directories.append(
                {
                    "mode_octal": format(
                        stat.S_IMODE(info.st_mode),
                        "04o",
                    ),
                    "path": relative,
                }
            )
        entry_count += len(names) + len(filenames)
        if entry_count > max_entries:
            raise ObservationPathError("tree exceeds the entry-count bound")
        kept: list[str] = []
        for name in names:
            candidate = directory_path / name
            relative = candidate.relative_to(root).as_posix()
            _safe_relative(relative)
            _safe_directory(candidate, parent=resolved_root)
            kept.append(name)
        names[:] = kept
        for name in filenames:
            candidate = directory_path / name
            relative = candidate.relative_to(root).as_posix()
            _safe_relative(relative)
            info = candidate.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                or _stat_is_reparse(info)
                or not stat.S_ISREG(info.st_mode)
                or int(info.st_nlink) != 1
            ):
                raise ObservationPathError(f"unsafe tree file: {candidate}")
            declared_bytes += int(info.st_size)
            if declared_bytes > max_total_bytes:
                raise ObservationPathError("tree exceeds the byte-count bound")
            candidates.append((relative, candidate, info))
    files: list[dict[str, object]] = []
    total_bytes = 0
    for relative, path, info in sorted(candidates):
        record, _ = _observe_regular_file(
            path,
            parent=resolved_root,
            max_bytes=max_total_bytes - total_bytes,
            capture=False,
            expected_lstat=info,
        )
        if record["path"] != relative:
            raise ObservationPathError("tree-relative file identity differs")
        total_bytes += int(record["size_bytes"])
        files.append(record)
    if _stat_identity(root.lstat()) != _stat_identity(root_before):
        raise ObservationPathError("tree root changed during inventory")
    canonical_directories = sorted(
        directories,
        key=lambda item: str(item["path"]),
    )
    file_identity = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in files
    ]
    complete_identity = {
        "directories": canonical_directories,
        "files": files,
        "root_mode_octal": format(
            stat.S_IMODE(root_before.st_mode),
            "04o",
        ),
    }
    return {
        "complete_tree_sha256": _sha256(_canonical_json_bytes(complete_identity)),
        "directories": canonical_directories,
        "entry_count": entry_count,
        "file_tree_sha256": _sha256(_canonical_json_bytes(file_identity)),
        "files": files,
        "root_mode_octal": complete_identity["root_mode_octal"],
        "total_bytes": total_bytes,
    }


def _snapshot_file_map(
    snapshot: dict[str, object],
) -> dict[str, dict[str, object]]:
    records = snapshot["files"]
    assert isinstance(records, list)
    return {str(item["path"]): item for item in records}


def _read_snapshot_file(
    root: Path,
    snapshot: dict[str, object],
    relative_path: str,
    *,
    max_bytes: int,
) -> bytes:
    relative = _safe_relative(relative_path)
    expected = _snapshot_file_map(snapshot).get(relative_path)
    if expected is None:
        raise ObservationPathError(
            f"required observation file is absent: {relative_path}"
        )
    resolved_root = root.resolve(strict=True)
    record, payload = _observe_regular_file(
        root.joinpath(*relative.parts),
        parent=resolved_root,
        max_bytes=max_bytes,
        capture=True,
    )
    if record != expected:
        raise ObservationPathError(
            f"observation file contradicts the tree: {relative_path}"
        )
    assert payload is not None
    return payload


def _receipt_file_records(
    value: object,
    *,
    context: str,
) -> tuple[dict[str, object], ...]:
    records: list[dict[str, object]] = []
    seen: set[str] = set()
    for index, raw in enumerate(_array(value, context=context)):
        item = _object(
            raw,
            context=f"{context}[{index}]",
            exact_keys=frozenset({"path", "sha256", "size_bytes"}),
        )
        name = item["path"]
        if not isinstance(name, str):
            raise ObservationSchemaError(f"{context}[{index}].path is not text")
        _safe_relative(name)
        if name in seen:
            raise ObservationSchemaError(f"{context} repeats {name!r}")
        seen.add(name)
        records.append(
            {
                "path": name,
                "sha256": _sha256_text(
                    item["sha256"],
                    context=f"{context}[{index}].sha256",
                ),
                "size_bytes": _exact_int(
                    item["size_bytes"],
                    context=f"{context}[{index}].size_bytes",
                ),
            }
        )
    if records != sorted(records, key=lambda item: str(item["path"])):
        raise ObservationSchemaError(f"{context} is not path-sorted")
    return tuple(records)


def _manifest_file_records(
    value: object,
    *,
    context: str,
) -> tuple[dict[str, object], ...]:
    records: list[dict[str, object]] = []
    seen: set[str] = set()
    for index, raw in enumerate(_array(value, context=context)):
        item = _object(
            raw,
            context=f"{context}[{index}]",
            exact_keys=frozenset({"path", "sha256"}),
        )
        name = item["path"]
        if not isinstance(name, str):
            raise ObservationSchemaError(f"{context}[{index}].path is not text")
        _safe_relative(name)
        if name in seen:
            raise ObservationSchemaError(f"{context} repeats {name!r}")
        seen.add(name)
        records.append(
            {
                "path": name,
                "sha256": _sha256_text(
                    item["sha256"],
                    context=f"{context}[{index}].sha256",
                ),
            }
        )
    if records != sorted(records, key=lambda item: str(item["path"])):
        raise ObservationSchemaError(f"{context} is not path-sorted")
    return tuple(records)


def _compatible_file_records(
    records: list[dict[str, object]],
    *,
    prefix: str,
) -> tuple[dict[str, object], ...]:
    result: list[dict[str, object]] = []
    for item in records:
        name = str(item["path"])
        if name.startswith(prefix):
            result.append(
                {
                    "path": name[len(prefix) :],
                    "sha256": item["sha256"],
                    "size_bytes": item["size_bytes"],
                }
            )
    return tuple(result)


def _file_tree_sha256(
    records: tuple[dict[str, object], ...],
) -> str:
    return _sha256(_canonical_json_bytes(list(records)))


def _stream_observation(
    value: object,
    *,
    context: str,
    max_stream_bytes: int,
) -> tuple[dict[str, object], bytes]:
    item = _object(
        value,
        context=context,
        exact_keys=frozenset(
            {
                "captured_base64",
                "captured_bytes",
                "sha256",
                "total_bytes",
                "truncated",
            }
        ),
    )
    encoded = item["captured_base64"]
    if not isinstance(encoded, str) or not encoded.isascii():
        raise ObservationSchemaError(f"{context} base64 is not ASCII text")
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ObservationSchemaError(f"{context} has invalid base64") from error
    if base64.b64encode(payload).decode("ascii") != encoded:
        raise ObservationSchemaError(f"{context} base64 is not canonical")
    captured = _exact_int(
        item["captured_bytes"],
        context=f"{context}.captured_bytes",
    )
    total = _exact_int(
        item["total_bytes"],
        context=f"{context}.total_bytes",
    )
    digest = _sha256_text(
        item["sha256"],
        context=f"{context}.sha256",
    )
    if (
        item["truncated"] is not False
        or len(payload) != captured
        or captured != total
        or total > max_stream_bytes
        or _sha256(payload) != digest
    ):
        raise ObservationSchemaError(
            f"{context} is truncated, oversized, or self-contradictory"
        )
    return (
        {
            "bytes_base64": encoded,
            "compiler_origin_authenticated": False,
            "custody": "receipt-embedded-untrusted",
            "receipt_claim_consistent": True,
            "sha256": digest,
            "size_bytes": len(payload),
        },
        payload,
    )


def _process_observation(
    value: object,
    *,
    context: str,
    max_stream_bytes: int,
) -> tuple[dict[str, object], bytes, bytes]:
    item = _object(
        value,
        context=context,
        exact_keys=frozenset(
            {
                "capture_complete",
                "duration_ns",
                "ended_utc",
                "exit_status",
                "group_termination_attempted",
                "group_termination_result",
                "output_limit_exceeded",
                "started_utc",
                "stderr",
                "stdout",
                "timed_out",
            }
        ),
    )
    for name in ("started_utc", "ended_utc", "group_termination_result"):
        if not isinstance(item[name], str) or not item[name]:
            raise ObservationSchemaError(f"{context}.{name} is not text")
    if (
        item["capture_complete"] is not True
        or item["exit_status"] != 0
        or type(item["exit_status"]) is not int
        or item["group_termination_attempted"] is not False
        or item["group_termination_result"] != "not-needed"
        or item["output_limit_exceeded"] is not False
        or item["timed_out"] is not False
    ):
        raise ObservationSchemaError(f"{context} is not a clean process")
    duration = _exact_int(
        item["duration_ns"],
        context=f"{context}.duration_ns",
    )
    stdout_record, stdout = _stream_observation(
        item["stdout"],
        context=f"{context}.stdout",
        max_stream_bytes=max_stream_bytes,
    )
    stderr_record, stderr = _stream_observation(
        item["stderr"],
        context=f"{context}.stderr",
        max_stream_bytes=max_stream_bytes,
    )
    return (
        {
            "capture_complete_claim": True,
            "declared_duration_ns": duration,
            "declared_ended_utc": item["ended_utc"],
            "declared_exit_status": 0,
            "declared_started_utc": item["started_utc"],
            "process_metadata_authenticated": False,
            "stderr": stderr_record,
            "stdout": stdout_record,
        },
        stdout,
        stderr,
    )


def _compiler_identity_claim(
    value: object,
    *,
    context: str,
) -> dict[str, object]:
    item = _object(
        value,
        context=context,
        exact_keys=frozenset(
            {
                "available",
                "device",
                "error",
                "inode",
                "mtime_ns",
                "sha256",
                "size_bytes",
            }
        ),
    )
    if item["available"] is not True or item["error"] is not None:
        raise ObservationSchemaError(f"{context} is not an available identity")
    for name in ("device", "inode", "mtime_ns", "size_bytes"):
        _exact_int(item[name], context=f"{context}.{name}")
    _sha256_text(item["sha256"], context=f"{context}.sha256")
    return dict(item)


def _repository_root() -> Path:
    return Path(__file__).resolve(strict=True).parents[2]


def _observe_frozen_source_closure() -> tuple[
    tuple[dict[str, object], ...],
    str,
]:
    root = _repository_root()
    records: list[dict[str, object]] = []
    for name in FROZEN_SOURCE_PATHS:
        relative = _safe_relative(name)
        record, _ = _observe_regular_file(
            root.joinpath(*relative.parts),
            parent=root,
            max_bytes=DEFAULT_MAX_FACT_FILE_BYTES,
            capture=False,
        )
        records.append(
            {
                "path": name,
                "sha256": record["sha256"],
                "size_bytes": record["size_bytes"],
            }
        )
    canonical = tuple(records)
    return canonical, _file_tree_sha256(canonical)


def _source_package_observation(
    run_root: Path,
    snapshot: dict[str, object],
    receipt_source: dict[str, object],
    integrity: dict[str, object],
) -> dict[str, object]:
    all_files = snapshot["files"]
    assert isinstance(all_files, list)
    static_records = tuple(
        {
            "path": str(item["path"])[len("source-package/") :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in all_files
        if str(item["path"]).startswith("source-package/")
        and not str(item["path"]).startswith("source-package/out/")
    )
    manifest_payload = _read_snapshot_file(
        run_root,
        snapshot,
        "source-package/manifest.json",
        max_bytes=MAX_RECEIPT_BYTES,
    )
    request_payload = _read_snapshot_file(
        run_root,
        snapshot,
        "source-package/compile-request.json",
        max_bytes=MAX_RECEIPT_BYTES,
    )
    line_image_payload = _read_snapshot_file(
        run_root,
        snapshot,
        "source-package/line-image.json",
        max_bytes=MAX_RECEIPT_BYTES,
    )
    manifest = _object(
        _strict_json(
            manifest_payload,
            context="source-package manifest",
        ),
        context="source-package manifest",
        exact_keys=frozenset(
            {
                "device_program_sha256",
                "files",
                "image_sha256",
                "launch_enabled",
                "schema",
            }
        ),
    )
    if (
        manifest["schema"] != SOURCE_PACKAGE_SCHEMA
        or manifest["launch_enabled"] is not False
    ):
        raise ObservationSchemaError(
            "source-package manifest schema or launch boundary differs"
        )
    image_sha = _sha256_text(
        manifest["image_sha256"],
        context="manifest.image_sha256",
    )
    device_sha = _sha256_text(
        manifest["device_program_sha256"],
        context="manifest.device_program_sha256",
    )
    manifest_ledger = _manifest_file_records(
        manifest["files"],
        context="source-package manifest.files",
    )
    actual_manifest_files = tuple(
        {
            "path": record["path"],
            "sha256": record["sha256"],
        }
        for record in static_records
        if record["path"] != "manifest.json"
    )
    if manifest_ledger != actual_manifest_files:
        raise ObservationSchemaError(
            "source-package manifest does not list exact observed files"
        )
    request = _object(
        _strict_json(request_payload, context="compile request"),
        context="compile request",
        exact_keys=frozenset(
            {
                "argv",
                "execution_authorized",
                "required_next_gate",
                "schema",
                "working_directory",
            }
        ),
    )
    if (
        request["schema"] != SOURCE_PACKAGE_SCHEMA
        or request["argv"] != list(DOCUMENTED_ARGV)
        or request["working_directory"] != "."
        or request["execution_authorized"] is not False
        or request["required_next_gate"] != "trusted SDK 2.10 compile audit"
    ):
        raise ObservationSchemaError(
            "compile request differs or declares execution authority"
        )
    line_image = _object(
        _strict_json(line_image_payload, context="line image"),
        context="line image",
    )
    if (
        line_image.get("schema") != LINE_IMAGE_SCHEMA
        or line_image.get("image_sha256") != image_sha
        or line_image.get("device_program_sha256") != device_sha
    ):
        raise ObservationSchemaError("line-image and manifest identities differ")
    static_tree_sha = _file_tree_sha256(static_records)
    static_bytes = sum(int(item["size_bytes"]) for item in static_records)
    if (
        receipt_source.get("package_manifest_sha256") != _sha256(manifest_payload)
        or receipt_source.get("package_tree_sha256") != static_tree_sha
        or receipt_source.get("package_bytes") != static_bytes
        or receipt_source.get("image_sha256") != image_sha
        or receipt_source.get("device_program_sha256") != device_sha
        or integrity.get("package_tree_sha256_after") != static_tree_sha
        or integrity.get("source_package_unchanged") is not True
        or integrity.get("package_integrity_error") is not None
    ):
        raise ObservationSchemaError(
            "receipt source-package claims contradict observed bytes"
        )
    return {
        "compile_request": {
            "argv": list(DOCUMENTED_ARGV),
            "execution_authorized": False,
            "sha256": _sha256(request_payload),
            "size_bytes": len(request_payload),
            "working_directory": ".",
        },
        "device_program_sha256": device_sha,
        "identity_basis": (
            "observed source-package bytes and cross-consistent internal "
            "identifiers; semantic image identity is not authenticated"
        ),
        "image_identity_authenticated": False,
        "image_sha256": image_sha,
        "manifest_sha256": _sha256(manifest_payload),
        "static_file_tree_sha256": static_tree_sha,
        "static_files": list(static_records),
        "static_total_bytes": static_bytes,
    }


def _receipt_observation(
    run_root: Path,
    snapshot: dict[str, object],
    *,
    max_stream_bytes: int,
) -> tuple[
    dict[str, object],
    bytes,
    tuple[dict[str, object], ...],
    dict[str, object],
]:
    receipt_payload = _read_snapshot_file(
        run_root,
        snapshot,
        "development-compile-receipt.json",
        max_bytes=MAX_RECEIPT_BYTES,
    )
    receipt = _object(
        _strict_json(
            receipt_payload,
            context="development compile receipt",
            canonical=True,
        ),
        context="development compile receipt",
        exact_keys=frozenset(
            {
                "compiler",
                "compiled_output",
                "host",
                "integrity",
                "invocation",
                "outcome",
                "receipt_schema",
                "receipt_version",
                "source",
                "trust",
                "wrapper",
            }
        ),
    )
    if (
        receipt["receipt_schema"] != RECEIPT_SCHEMA
        or receipt["receipt_version"] != RECEIPT_VERSION
        or receipt["outcome"] != "compile-succeeded-development-only"
        or receipt["trust"] != EXPECTED_TRUST
    ):
        raise ObservationSchemaError(
            "receipt schema, outcome, or nonauthority boundary differs"
        )
    invocation = _object(
        receipt["invocation"],
        context="receipt invocation",
        exact_keys=frozenset(
            {
                "argv",
                "limits",
                "process",
                "shell",
                "working_directory",
            }
        ),
    )
    if (
        invocation["argv"] != list(DOCUMENTED_ARGV)
        or invocation["shell"] is not False
        or invocation["working_directory"] != "source-package"
    ):
        raise ObservationSchemaError("receipt compile invocation differs")
    limits = _object(
        invocation["limits"],
        context="receipt invocation.limits",
        exact_keys=frozenset(
            {
                "max_stream_bytes_per_stream",
                "max_tree_bytes",
                "max_tree_entries",
                "timeout_seconds",
            }
        ),
    )
    for name, value in limits.items():
        _exact_int(value, context=f"receipt invocation.limits.{name}", minimum=1)
    compile_process, compile_stdout, _ = _process_observation(
        invocation["process"],
        context="receipt invocation.process",
        max_stream_bytes=max_stream_bytes,
    )
    compiler = _object(
        receipt["compiler"],
        context="receipt compiler",
        exact_keys=frozenset({"compile_launcher", "version_probe"}),
    )
    compile_launcher = _object(
        compiler["compile_launcher"],
        context="receipt compiler.compile_launcher",
        exact_keys=frozenset(
            {
                "identity_after_compile",
                "identity_after_probe",
                "identity_before",
                "requested_path",
                "resolved_path",
            }
        ),
    )
    if (
        not isinstance(compile_launcher["requested_path"], str)
        or not isinstance(compile_launcher["resolved_path"], str)
    ):
        raise ObservationSchemaError(
            "receipt compile-launcher claim schema differs"
        )
    compile_identities = tuple(
        _compiler_identity_claim(
            compile_launcher[name],
            context=f"receipt compiler.compile_launcher.{name}",
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    )
    if (
        compile_identities[0] != compile_identities[1]
        or compile_identities[0] != compile_identities[2]
    ):
        raise ObservationSchemaError(
            "receipt compile-launcher identity claims are not stable"
        )
    version_probe = _object(
        compiler["version_probe"],
        context="receipt compiler.version_probe",
        exact_keys=frozenset(
            {
                "host_launcher_argv",
                "identity_after_compile",
                "identity_after_probe",
                "identity_before",
                "internal_target_path",
                "process",
                "requested_path",
                "resolved_path",
                "target_argv",
            }
        ),
    )
    if (
        not isinstance(version_probe["requested_path"], str)
        or not isinstance(version_probe["resolved_path"], str)
        or version_probe["host_launcher_argv"]
        != ["cslc-version-probe", *VERSION_PROBE_ARGUMENTS]
        or version_probe["internal_target_path"] != CSLC_DRIVER_INTERNAL_PATH
        or version_probe["target_argv"]
        != [CSLC_DRIVER_INTERNAL_PATH, *VERSION_PROBE_ARGUMENTS]
    ):
        raise ObservationSchemaError("receipt version-probe contract differs")
    probe_identities = tuple(
        _compiler_identity_claim(
            version_probe[name],
            context=f"receipt compiler.version_probe.{name}",
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    )
    if (
        probe_identities[0] != probe_identities[1]
        or probe_identities[0] != probe_identities[2]
    ):
        raise ObservationSchemaError(
            "receipt version-probe identity claims are not stable"
        )
    if (
        compile_launcher["resolved_path"] == version_probe["resolved_path"]
        or (
            compile_identities[0]["device"],
            compile_identities[0]["inode"],
        )
        == (
            probe_identities[0]["device"],
            probe_identities[0]["inode"],
        )
    ):
        raise ObservationSchemaError(
            "receipt compile launcher and version probe are not distinct"
        )
    version_process, version_stdout, version_stderr = _process_observation(
        version_probe["process"],
        context="receipt compiler.version_probe.process",
        max_stream_bytes=max_stream_bytes,
    )
    if (
        version_stdout != EXPECTED_CSLC_VERSION_STDOUT
        or version_stderr != b""
    ):
        raise ObservationSchemaError("receipt exact cslc version bytes differ")
    integrity = _object(
        receipt["integrity"],
        context="receipt integrity",
        exact_keys=frozenset(
            {
                "compiler_unchanged",
                "compiler_version_probe_unchanged",
                "package_integrity_error",
                "package_tree_sha256_after",
                "source_closure_sha256_after",
                "source_package_unchanged",
                "source_unchanged",
            }
        ),
    )
    if (
        integrity["compiler_unchanged"] is not True
        or integrity["compiler_version_probe_unchanged"] is not True
        or integrity["source_unchanged"] is not True
    ):
        raise ObservationSchemaError("receipt integrity claims are not clean")
    source = _object(
        receipt["source"],
        context="receipt source",
        exact_keys=frozenset(
            {
                "closure_sha256",
                "device_program_sha256",
                "files",
                "image_sha256",
                "package_bytes",
                "package_manifest_sha256",
                "package_tree_sha256",
            }
        ),
    )
    source_claims = _receipt_file_records(
        source["files"],
        context="receipt source.files",
    )
    observed_source, source_sha = _observe_frozen_source_closure()
    if (
        source_claims != observed_source
        or source.get("closure_sha256") != source_sha
        or integrity.get("source_closure_sha256_after") != source_sha
    ):
        raise ObservationSchemaError(
            "receipt frozen-source claims contradict current source bytes"
        )
    wrapper = _object(
        receipt["wrapper"],
        context="receipt wrapper",
        exact_keys=frozenset({"path", "sha256", "size_bytes"}),
    )
    expected_wrapper = "experiments/016_generic_csl_backend/compile_development.py"
    if wrapper.get("path") != expected_wrapper:
        raise ObservationSchemaError("receipt wrapper path differs")
    wrapper_relative = _safe_relative(expected_wrapper)
    repository = _repository_root()
    wrapper_record, _ = _observe_regular_file(
        repository.joinpath(*wrapper_relative.parts),
        parent=repository,
        max_bytes=DEFAULT_MAX_FACT_FILE_BYTES,
        capture=False,
    )
    if (
        wrapper.get("sha256") != wrapper_record["sha256"]
        or wrapper.get("size_bytes") != wrapper_record["size_bytes"]
    ):
        raise ObservationSchemaError(
            "receipt wrapper claim contradicts current wrapper bytes"
        )
    output = _object(
        receipt["compiled_output"],
        context="receipt compiled_output",
        exact_keys=frozenset(
            {
                "exists",
                "files",
                "integrity_error",
                "relative_root",
                "total_bytes",
                "tree_sha256",
                "valid",
            }
        ),
    )
    if (
        output["exists"] is not True
        or output["valid"] is not True
        or output["integrity_error"] is not None
        or output["relative_root"] != "source-package/out"
    ):
        raise ObservationSchemaError("receipt compiled output status differs")
    output_claims = _receipt_file_records(
        output["files"],
        context="receipt compiled_output.files",
    )
    all_files = snapshot["files"]
    assert isinstance(all_files, list)
    observed_output = _compatible_file_records(
        all_files,
        prefix="source-package/out/",
    )
    if not observed_output:
        raise ObservationSchemaError("observed compiler output is empty")
    if (
        output_claims != observed_output
        or output.get("tree_sha256") != _file_tree_sha256(observed_output)
        or output.get("total_bytes")
        != sum(int(item["size_bytes"]) for item in observed_output)
    ):
        raise ObservationSchemaError(
            "receipt compiled-output claims contradict observed files"
        )
    source_observation = _source_package_observation(
        run_root,
        snapshot,
        source,
        integrity,
    )
    host = _object(receipt["host"], context="receipt host")
    receipt_record = {
        "compiler_claim": {
            "authenticated": False,
            "identity_claim": compile_identities[0],
            "requested_path": compile_launcher["requested_path"],
            "resolved_path": compile_launcher["resolved_path"],
        },
        "compile_process": compile_process,
        "host_claim_sha256": _sha256(_canonical_json_bytes(host)),
        "receipt_identity": {
            "sha256": _sha256(receipt_payload),
            "size_bytes": len(receipt_payload),
        },
        "receipt_schema": RECEIPT_SCHEMA,
        "receipt_version": RECEIPT_VERSION,
        "source_claims_match_independent_observation": True,
        "trust_boundary": dict(NONELIGIBILITY),
        "version_process": version_process,
    }
    return receipt_record, compile_stdout, observed_output, source_observation


def _jsonable(value: object) -> object:
    if is_dataclass(value):
        return _jsonable(asdict(value))
    if isinstance(value, tuple):
        return [_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    return value


def _parser_error(error: facts.CompilerFactsV2Error) -> dict[str, object]:
    return {
        "error_class": type(error).__name__,
        "error_message": str(error),
        "parsed": False,
    }


def _dsr_structural_record(
    program: facts.ProgramElfFacts,
) -> dict[str, object]:
    sections = [
        {
            "name": section.name,
            "payload_sha256": section.payload_sha256,
            "size_bytes": section.size_bytes,
        }
        for section in program.structure.sections
        if section.name in _DSR_SECTION_NAMES
    ]
    return {
        "logical_dsr_ids_authenticated": False,
        "record_count": None,
        "section_payloads": sections,
        "status": "section-identity-only",
    }


def _import_compiler_facts(
    run_root: Path,
    snapshot: dict[str, object],
    output_records: tuple[dict[str, object], ...],
    compile_stdout: bytes,
    *,
    max_fact_file_bytes: int,
) -> dict[str, object]:
    output_names = tuple(str(item["path"]) for item in output_records)
    attempts: dict[str, object] = {}
    gaps: list[str] = []
    parameters: facts.ParameterFacts | None = None
    rpc: tuple[facts.RpcSymbolFact, ...] | None = None
    if "out.json" in output_names:
        payload = _read_snapshot_file(
            run_root,
            snapshot,
            "source-package/out/out.json",
            max_bytes=min(max_fact_file_bytes, 4 * 1024 * 1024),
        )
        try:
            parameters = facts.parse_experiment016_parameters(payload)
            attempts["parameters"] = {
                "facts": _jsonable(parameters),
                "parsed": True,
            }
        except facts.CompilerFactsV2Error as error:
            attempts["parameters"] = _parser_error(error)
            gaps.append("exact Experiment016 out.json was rejected")
    else:
        attempts["parameters"] = {"parsed": False, "status": "absent"}
        gaps.append("exact Experiment016 out.json is absent")
    if "bin/out_rpc.json" in output_names:
        payload = _read_snapshot_file(
            run_root,
            snapshot,
            "source-package/out/bin/out_rpc.json",
            max_bytes=min(max_fact_file_bytes, 4 * 1024 * 1024),
        )
        try:
            rpc = facts.parse_experiment016_rpc(payload)
            attempts["rpc"] = {
                "facts": _jsonable(rpc),
                "parsed": True,
            }
        except facts.CompilerFactsV2Error as error:
            attempts["rpc"] = _parser_error(error)
            gaps.append("exact Experiment016 RPC ledger was rejected")
    else:
        attempts["rpc"] = {"parsed": False, "status": "absent"}
        gaps.append("exact Experiment016 RPC ledger is absent")

    program_paths: list[str] = []
    helper_paths: list[str] = []
    unclassified_elf_paths: list[str] = []
    for name in output_names:
        if _PROGRAM_ELF.fullmatch(name):
            program_paths.append(name)
        elif _HELPER_ELF.fullmatch(name):
            helper_paths.append(name)
        elif name.endswith(".elf"):
            unclassified_elf_paths.append(name)
    if len(program_paths) != len(set(program_paths)):
        raise ObservationSchemaError("duplicate program ELF facts")
    if len(helper_paths) != len(set(helper_paths)):
        raise ObservationSchemaError("duplicate helper ELF facts")

    program_records: list[dict[str, object]] = []
    parsed_programs: list[tuple[str, facts.ProgramElfFacts]] = []
    observed_expected_paths = sorted(
        name for name in program_paths if name in _EXPECTED_PROGRAM_PATHS
    )
    extra_program_paths = sorted(
        name for name in program_paths if name not in _EXPECTED_PROGRAM_PATHS
    )
    missing_program_paths = sorted(
        set(_EXPECTED_PROGRAM_PATHS) - set(observed_expected_paths)
    )
    for name in sorted(program_paths):
        payload = _read_snapshot_file(
            run_root,
            snapshot,
            f"source-package/out/{name}",
            max_bytes=max_fact_file_bytes,
        )
        match = _PROGRAM_ELF.fullmatch(name)
        assert match is not None
        coordinate = (int(match.group(1)), int(match.group(2)))
        if name not in _EXPECTED_PROGRAM_PATHS:
            try:
                structure = facts.parse_elf_structure(
                    payload,
                    label=name,
                    expected_fabric_dimensions=(10, 3),
                )
                program_records.append(
                    {
                        "classification": (
                            "program-shaped-path-outside-frozen-rectangle"
                        ),
                        "facts": {
                            "structure": _jsonable(structure),
                        },
                        "logical_coordinate_authenticated": False,
                        "parsed": True,
                        "path": name,
                    }
                )
            except facts.CompilerFactsV2Error as error:
                program_records.append(
                    {
                        **_parser_error(error),
                        "path": name,
                    }
                )
            continue
        try:
            parsed = facts.parse_program_elf(
                payload,
                logical_coordinate=coordinate,
                label=name,
            )
            parsed_programs.append((name, parsed))
            program_records.append(
                {
                    "dsr_structural": _dsr_structural_record(parsed),
                    "facts": _jsonable(parsed),
                    "loaded_image_symbol_binding_authenticated": False,
                    "parsed": True,
                    "path": name,
                }
            )
        except facts.CompilerFactsV2Error as error:
            program_records.append({**_parser_error(error), "path": name})
            gaps.append(f"program ELF rejected: {name}")
    if missing_program_paths:
        gaps.append("one or more exact 3x1 program ELFs are absent")
    if extra_program_paths:
        gaps.append("program-shaped ELFs exist outside the exact 3x1 paths")

    helper_records: list[dict[str, object]] = []
    seen_helper_coordinates: set[tuple[str, int, int]] = set()
    for name in sorted(helper_paths):
        match = _HELPER_ELF.fullmatch(name)
        assert match is not None
        side = match.group(1)
        key = (side, int(match.group(2)), int(match.group(3)))
        if key in seen_helper_coordinates:
            raise ObservationSchemaError("duplicate helper coordinate facts")
        seen_helper_coordinates.add(key)
        payload = _read_snapshot_file(
            run_root,
            snapshot,
            f"source-package/out/{name}",
            max_bytes=max_fact_file_bytes,
        )
        try:
            parsed = facts.parse_helper_elf(
                payload,
                side=side,
                expected_fabric_dimensions=(10, 3),
                label=name,
            )
            helper_records.append(
                {
                    "facts": _jsonable(parsed),
                    "helper_inventory_frozen": False,
                    "parsed": True,
                    "path": name,
                }
            )
        except facts.CompilerFactsV2Error as error:
            helper_records.append({**_parser_error(error), "path": name})
            gaps.append(f"helper ELF rejected: {name}")
    if not helper_records:
        gaps.append("real east/west helper ELF inventory is absent")

    unclassified_records: list[dict[str, object]] = []
    for name in sorted(unclassified_elf_paths):
        payload = _read_snapshot_file(
            run_root,
            snapshot,
            f"source-package/out/{name}",
            max_bytes=max_fact_file_bytes,
        )
        try:
            parsed = facts.parse_elf_structure(payload, label=name)
            unclassified_records.append(
                {
                    "facts": _jsonable(parsed),
                    "parsed": True,
                    "path": name,
                    "role": "unclassified",
                }
            )
        except facts.CompilerFactsV2Error as error:
            unclassified_records.append(
                {
                    **_parser_error(error),
                    "path": name,
                    "role": "unclassified",
                }
            )
        gaps.append(f"ELF role is unclassified: {name}")

    try:
        route = facts.parse_experiment016_route_stdout(compile_stdout)
        route_record: dict[str, object] = {
            "compiler_origin_authenticated": False,
            "facts": _jsonable(route),
            "parsed": True,
            "stdout_contract_frozen": False,
        }
    except facts.CompilerFactsV2Error as error:
        route_record = _parser_error(error)
        route_record["compiler_origin_authenticated"] = False
        route_record["stdout_contract_frozen"] = False
        gaps.append("receipt-embedded compiler stdout grammar was rejected")

    linkage_records: list[dict[str, object]] = []
    if rpc is not None and parsed_programs:
        for name, program in parsed_programs:
            for symbol in rpc:
                declaration_name = (
                    symbol.name if symbol.kind == "Var" else symbol.symbol_name
                )
                matches = [
                    candidate
                    for candidate in program.symbols
                    if candidate.name == declaration_name
                ]
                linkage_records.append(
                    {
                        "candidate_declaration_name": declaration_name,
                        "declaration_match_count": len(matches),
                        "linkage_basis": (
                            "RPC API name for Var records and compiler symbol "
                            "name for Func records, compared with parser-returned "
                            "ELF symbol-table declarations"
                        ),
                        "loaded_image_linkage_authenticated": False,
                        "path": name,
                        "rpc_name": symbol.name,
                        "rpc_symbol_id": symbol.symbol_id,
                        "symbol_name": symbol.symbol_name,
                    }
                )
                if len(matches) != 1:
                    gaps.append(
                        f"RPC symbol declaration linkage differs: {name}:{symbol.name}"
                    )
    else:
        gaps.append("RPC-to-program declaration linkage is incomplete")

    resource_candidates = sorted(
        name for name in output_names if _RESOURCE_NAME.search(PurePosixPath(name).name)
    )
    gaps.extend(
        (
            "exact real helper inventory/schema is not frozen",
            "exact Experiment016 stdout grammar is not frozen",
            "compiler resource-report format and used-byte facts are unverified",
            "DSR logical semantics are not authenticated",
            "generated-support lineage contract is not frozen",
            "negative mutation corpus over real Experiment016 outputs is absent",
        )
    )
    return {
        "exact_output_schema_frozen": False,
        "generated_support_candidate_contract_frozen": False,
        "gaps": sorted(set(gaps)),
        "helpers": helper_records,
        "metadata": attempts,
        "negative_mutation_corpus_retained": False,
        "programs": program_records,
        "resource_report": {
            "candidate_paths_by_filename_only": resource_candidates,
            "format": None,
            "reported_used_bytes": None,
            "status": "unverified",
        },
        "route_stdout": route_record,
        "rpc_to_program_symbol_declarations": linkage_records,
        "unclassified_elfs": unclassified_records,
    }


def _tcb_is_docstring_statement(node: ast.stmt) -> bool:
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def _tcb_import_names(tree: ast.AST) -> tuple[str, ...]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * node.level
            if node.module is not None:
                names.add(prefix + node.module)
            else:
                names.update(prefix + alias.name for alias in node.names)
    return tuple(sorted(names))


def _tcb_source_metrics(
    payload: bytes,
    *,
    relative_path: str,
) -> tuple[dict[str, object], tuple[str, ...]]:
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ObservationSchemaError(
            f"checker TCB source is not UTF-8: {relative_path}"
        ) from error
    try:
        tree = ast.parse(text, filename=relative_path)
    except SyntaxError as error:
        raise ObservationSchemaError(
            f"checker TCB source is invalid Python: {relative_path}"
        ) from error
    statements = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.stmt) and not _tcb_is_docstring_statement(node)
    ]
    executable_lines: set[int] = set()
    for node in statements:
        start = getattr(node, "lineno", None)
        end = getattr(node, "end_lineno", start)
        if start is not None and end is not None:
            executable_lines.update(range(start, end + 1))
    return (
        {
            "ast_expression_count": sum(
                isinstance(node, ast.expr) for node in ast.walk(tree)
            ),
            "ast_node_count": sum(1 for _ in ast.walk(tree)),
            "ast_statement_count_excluding_docstrings": len(statements),
            "executable_source_line_count": len(executable_lines),
            "path": relative_path,
            "sha256": _sha256(payload),
            "size_bytes": len(payload),
            "source_line_count": len(text.splitlines()),
        },
        _tcb_import_names(tree),
    )


def _tcb_internal_dependencies(
    source_name: str,
    imports: tuple[str, ...],
) -> tuple[str, ...]:
    dependencies = set(TCB_DYNAMIC_DEPENDENCIES.get(source_name, ()))
    for name in imports:
        root = name.lstrip(".").split(".", 1)[0]
        candidate = f"{root}.py"
        if candidate in TCB_SOURCE_NAMES:
            dependencies.add(candidate)
    return tuple(sorted(dependencies))


def _reconstruct_tcb_manifest(
    experiment_root: Path,
) -> dict[str, object]:
    source_records: list[dict[str, object]] = []
    imports_by_file: dict[str, tuple[str, ...]] = {}
    for name in TCB_SOURCE_NAMES:
        record, payload = _observe_regular_file(
            experiment_root / name,
            parent=experiment_root,
            max_bytes=DEFAULT_MAX_FACT_FILE_BYTES,
            capture=True,
        )
        assert payload is not None
        metrics, imports = _tcb_source_metrics(
            payload,
            relative_path=name,
        )
        if (
            metrics["sha256"] != record["sha256"]
            or metrics["size_bytes"] != record["size_bytes"]
        ):
            raise ObservationSchemaError(
                f"checker TCB source changed while parsed: {name}"
            )
        source_records.append(metrics)
        imports_by_file[name] = imports
    violations: list[dict[str, str]] = []
    prohibited = set(TCB_PROHIBITED_MODULE_ROOTS)
    for source_name, imports in sorted(imports_by_file.items()):
        for imported in imports:
            root = imported.lstrip(".").split(".", 1)[0]
            if root in prohibited:
                violations.append({"import": imported, "source": source_name})
    if violations:
        raise ObservationSchemaError(
            "checker TCB source imports a prohibited dependency"
        )
    core: dict[str, object] = {
        "authority": {
            "execution_eligible": False,
            "simulator_launch_authorized": False,
            "timing_eligible": False,
            "wse_launch_authorized": False,
        },
        "dependency_graph": {
            name: list(
                _tcb_internal_dependencies(
                    name,
                    imports_by_file[name],
                )
            )
            for name in TCB_SOURCE_NAMES
        },
        "imports": {name: list(imports_by_file[name]) for name in TCB_SOURCE_NAMES},
        "invocation_profiles": TCB_INVOCATION_PROFILES,
        "manifest_schema": TCB_SCHEMA,
        "manifest_version": TCB_VERSION,
        "prohibited_import_ledger": {
            "no_prohibited_imports_observed": True,
            "prohibited_module_roots": list(TCB_PROHIBITED_MODULE_ROOTS),
            "violations": [],
        },
        "review_state": {
            "external_reviewed": False,
            "externally_timestamped": False,
            "frozen": False,
            "state": "development-generated-unfrozen",
        },
        "size_definition": {
            "executable_source_line_count": (
                "union of source lines spanned by Python ast.stmt nodes, "
                "excluding string-only docstring statements"
            ),
            "source_bytes": "exact UTF-8 file byte length",
        },
        "source_files": source_records,
        "totals": {
            "ast_node_count": sum(
                int(record["ast_node_count"]) for record in source_records
            ),
            "ast_statement_count_excluding_docstrings": sum(
                int(record["ast_statement_count_excluding_docstrings"])
                for record in source_records
            ),
            "executable_source_line_count": sum(
                int(record["executable_source_line_count"]) for record in source_records
            ),
            "size_bytes": sum(int(record["size_bytes"]) for record in source_records),
            "source_line_count": sum(
                int(record["source_line_count"]) for record in source_records
            ),
        },
    }
    return {
        **core,
        "manifest_sha256": _sha256(_canonical_json_bytes(core)),
    }


def _validate_tcb_record() -> dict[str, object]:
    experiment_root = Path(__file__).resolve(strict=True).parent
    record, payload = _observe_regular_file(
        experiment_root / "checker_tcb_v1.json",
        parent=experiment_root,
        max_bytes=MAX_TCB_BYTES,
        capture=True,
    )
    assert payload is not None
    retained = _object(
        _strict_json(payload, context="checker TCB record", canonical=True),
        context="checker TCB record",
    )
    reconstructed = _reconstruct_tcb_manifest(experiment_root)
    if retained != reconstructed:
        raise ObservationSchemaError(
            "checker TCB record differs from independent reconstruction"
        )
    source_files = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in reconstructed["source_files"]
    ]
    return {
        "external_reviewed": False,
        "externally_timestamped": False,
        "frozen": False,
        "manifest_sha256": reconstructed["manifest_sha256"],
        "record_sha256": record["sha256"],
        "record_size_bytes": record["size_bytes"],
        "source_files": source_files,
        "state": "development-generated-unfrozen",
    }


def build_observation(
    run_root: str | Path,
    *,
    max_stream_bytes: int = DEFAULT_MAX_STREAM_BYTES,
    max_fact_file_bytes: int = DEFAULT_MAX_FACT_FILE_BYTES,
    max_tree_entries: int = DEFAULT_MAX_TREE_ENTRIES,
    max_tree_bytes: int = DEFAULT_MAX_TREE_BYTES,
) -> dict[str, object]:
    """Build one deterministic, always-noneligible observation record."""

    for name, value in (
        ("max_stream_bytes", max_stream_bytes),
        ("max_fact_file_bytes", max_fact_file_bytes),
        ("max_tree_entries", max_tree_entries),
        ("max_tree_bytes", max_tree_bytes),
    ):
        if type(value) is not int or value <= 0:
            raise ValueError(f"{name} must be a positive exact integer")
    root = Path(run_root)
    resolved_root = _safe_directory(root)
    before = _inventory_tree(
        root,
        max_entries=max_tree_entries,
        max_total_bytes=max_tree_bytes,
    )
    top_files = {
        str(item["path"]) for item in before["files"] if "/" not in str(item["path"])
    }
    top_directories = {
        str(item["path"])
        for item in before["directories"]
        if "/" not in str(item["path"])
    }
    if top_files != {"development-compile-receipt.json"} or (
        top_directories != {"source-package"}
    ):
        raise ObservationPathError("development run top-level inventory differs")
    if any(
        str(item["path"]) == "source-package/out/generated"
        or str(item["path"]).startswith("source-package/out/generated/")
        for collection in (before["directories"], before["files"])
        for item in collection
    ):
        raise ObservationPathError(
            "pristine development output contains generated support"
        )
    tcb = _validate_tcb_record()
    receipt, stdout, output_records, source = _receipt_observation(
        root,
        before,
        max_stream_bytes=max_stream_bytes,
    )
    compiler_fact_record = _import_compiler_facts(
        root,
        before,
        output_records,
        stdout,
        max_fact_file_bytes=max_fact_file_bytes,
    )
    after = _inventory_tree(
        root,
        max_entries=max_tree_entries,
        max_total_bytes=max_tree_bytes,
    )
    if after != before or root.resolve(strict=True) != resolved_root:
        raise ObservationPathError("development run tree changed during observation")
    unknowns = [
        "compiler executable and SDK container origin are receipt-declared",
        "receipt-embedded stdout/stderr compiler origin is unauthenticated",
        "exact helper inventory and helper schema are not frozen",
        "exact Experiment016 stdout grammar is not frozen",
        "compiler resource report and actual used memory are unverified",
        "symbol declarations are not loaded-image bindings",
        "logical DSR semantics are unauthenticated",
        "generated-support lineage has not been observed",
        "checker TCB is neither externally reviewed nor timestamped",
        "private quiescent read-only namespace custody is not proven by the importer",
    ]
    return {
        "authority": dict(NONELIGIBILITY),
        "checker_tcb": tcb,
        "compiler_fact_import": compiler_fact_record,
        "input_tree": before,
        "invocation_profile": TCB_INVOCATION_PROFILES["compile_observation"],
        "namespace_custody": {
            "content_treated_as_hostile": True,
            "externally_proven_private_quiescent_read_only": False,
            "path_race_closed_by_importer": False,
            "required_precondition": (
                "an external supervisor must establish private, quiescent, "
                "read-only namespace custody for an authoritative tree identity"
            ),
            "tree_identity_authoritative": False,
        },
        "observation_bounds": {
            "max_fact_file_bytes": max_fact_file_bytes,
            "max_stream_bytes": max_stream_bytes,
            "max_tree_bytes": max_tree_bytes,
            "max_tree_entries": max_tree_entries,
        },
        "observation_schema": OBSERVATION_SCHEMA,
        "observation_status": "partial-development-observation",
        "observation_version": OBSERVATION_VERSION,
        "receipt": receipt,
        "source_package": source,
        "unknown_or_unverified": unknowns,
    }


def _write_fresh_observation(
    output_path: Path,
    payload: bytes,
    *,
    run_root: Path,
) -> None:
    if output_path.exists() or output_path.is_symlink():
        raise ObservationPathError("observation output path must be fresh")
    output_parent = _safe_directory(output_path.parent)
    run_resolved = _safe_directory(run_root)
    try:
        output_parent.relative_to(run_resolved)
    except ValueError:
        pass
    else:
        raise ObservationPathError(
            "observation output must be outside the observed run tree"
        )
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_BINARY", 0)
    descriptor = os.open(output_path, flags, 0o600)
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_observation(
    run_root: str | Path,
    output_path: str | Path,
    **bounds: Any,
) -> tuple[str, dict[str, object]]:
    """Build and exclusively retain a canonical noneligible observation."""

    record = build_observation(run_root, **bounds)
    payload = _canonical_json_bytes(record) + b"\n"
    _write_fresh_observation(
        Path(output_path),
        payload,
        run_root=Path(run_root),
    )
    return _sha256(payload), record


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Inventory one hostile Experiment016 development compile and "
            "write an always-noneligible observation record."
        )
    )
    parser.add_argument("--run-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--max-stream-bytes",
        type=int,
        default=DEFAULT_MAX_STREAM_BYTES,
    )
    parser.add_argument(
        "--max-fact-file-bytes",
        type=int,
        default=DEFAULT_MAX_FACT_FILE_BYTES,
    )
    parser.add_argument(
        "--max-tree-entries",
        type=int,
        default=DEFAULT_MAX_TREE_ENTRIES,
    )
    parser.add_argument(
        "--max-tree-bytes",
        type=int,
        default=DEFAULT_MAX_TREE_BYTES,
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    digest, record = write_observation(
        arguments.run_root,
        arguments.output,
        max_stream_bytes=arguments.max_stream_bytes,
        max_fact_file_bytes=arguments.max_fact_file_bytes,
        max_tree_entries=arguments.max_tree_entries,
        max_tree_bytes=arguments.max_tree_bytes,
    )
    print(
        json.dumps(
            {
                "authority": record["authority"],
                "observation_path": os.fspath(arguments.output),
                "observation_sha256": digest,
                "observation_status": record["observation_status"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
