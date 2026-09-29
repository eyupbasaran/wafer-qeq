"""Independent, fail-closed compile-tree audit for Experiment 016.

This module intentionally does not import ``compile_development`` or trust any
of its conclusions.  It re-reads the retained receipt, source package,
compiler output, SDK launchers, and PE ELFs.  A successful audit returns an
opaque, process-local, one-shot capability.  JSON, a digest string, or an
object allocated with ``object.__new__`` cannot reconstruct that capability.

The capability is deliberately not timing authority.  It can authorize only
the untimed runtime qualification boundary, and every SDK-runtime
construction or execution attempt must consume it first.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import subprocess
import sys
import threading
from typing import Callable
import weakref


RECEIPT_SCHEMA = "waferqeq.experiment016.development-compile-receipt"
RECEIPT_VERSION = 3
SOURCE_PACKAGE_SCHEMA = "waferqeq.experiment016.source-package.v2"

EXPECTED_ARCHITECTURE = "wse3"
EXPECTED_ELF_MACHINE = 248
EXPECTED_PROGRAM_DIMENSIONS = (3, 1)
EXPECTED_FABRIC_DIMENSIONS = (10, 3)
EXPECTED_FABRIC_OFFSETS = (4, 1)
EXPECTED_PARAMETERS = (
    ("REDUCE_COLOR_ID", 8),
    ("height", 1),
    ("width", 3),
)
EXPECTED_RPC_SYMBOLS = (
    ("arena", "arena_ptr", "Var", "[*]u32"),
    ("program", "program_ptr", "Var", "[*]u32"),
    ("reset_and_validate", "reset_and_validate", "Func", "void"),
    ("run_program", "run_program", "Func", "void"),
    ("status", "status_ptr", "Var", "[*]u32"),
    ("trace", "trace_ptr", "Var", "[*]u32"),
)
EXPECTED_ARRAY_SYMBOL_BYTES = (
    ("arena", 8 * 4),
    ("program", 64 * 4),
    ("status", 16 * 4),
    ("trace", 32 * 4 * 4),
)
EXPECTED_TASK_IDS = (
    ("generic_send_task", 14),
    ("generic_receive_task", 15),
    ("generic_stage_task", 16),
)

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

FROZEN_PACKAGE_MANIFEST_SHA256 = (
    "0ae930842692a605de62a9232d40fc782265d8e2d2bb23b32d19561118dc1b0f"
)
FROZEN_COMPILE_REQUEST_SHA256 = (
    "79d507027842d9da1b563fdff8a4e7538b10a4028fd15cdbb8754d6a0bfb937d"
)
FROZEN_IMAGE_SHA256 = (
    "363652048897ee769d4e3e4b6872e4041db65a855f44d60c5430ab8a627bf41a"
)
FROZEN_DEVICE_PROGRAM_SHA256 = (
    "f1a6ad00add251bba20ec4cab7a9f14feaec12d7eda97e6682e88b9d8f05df7a"
)

# This is independently duplicated rather than imported from the development
# wrapper.  A change on either side therefore breaks the binding rather than
# silently changing both the producer and checker.
FROZEN_SOURCE_SHA256 = {
    "experiments/006_cho105_sparse_wse/third_party/"
    "cerebras_allreduce/LICENSE": (
        "c95bae1d1ce0235ecccd3560b772ec1efb97f348a79f0fbe0a634f0c2ccefe2c"
    ),
    "experiments/006_cho105_sparse_wse/third_party/"
    "cerebras_allreduce/NOTICE": (
        "4d11985db5d873fea6df34936daca4e69fa0e57bf10ab4a35e16aba91e7a4448"
    ),
    "experiments/006_cho105_sparse_wse/third_party/"
    "cerebras_allreduce/layout.csl": (
        "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3"
    ),
    "experiments/006_cho105_sparse_wse/third_party/"
    "cerebras_allreduce/pe.csl": (
        "6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb"
    ),
    "experiments/016_generic_csl_backend/__init__.py": (
        "a2e9d1ad7c1ecfebc0de82bf234caec3ef302f0decc908d8b4ec5d0f1c4c765a"
    ),
    "experiments/016_generic_csl_backend/abi.py": (
        "af11216bcd4f160a473f90d2d814163bb73e5a9988d8e0b2a9f0157c28d1ace7"
    ),
    "experiments/016_generic_csl_backend/emit_line_image.py": (
        "5bf165d40e38131a346d534bf7718381134fe4913341fb49fffdcd8849e522ca"
    ),
    "experiments/016_generic_csl_backend/layout.csl": (
        "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32"
    ),
    "experiments/016_generic_csl_backend/lowering.py": (
        "607575405ec18a945e5e66c9d0eded6b30960120e35120493b02278ce63dcf27"
    ),
    "experiments/016_generic_csl_backend/pe.csl": (
        "84f333779d364a6bfbd16066d4441a602f0d5e25932e6d9759497d7cd974d6ed"
    ),
    "experiments/016_generic_csl_backend/replay.py": (
        "51014e12dde94baff3653cd0bbe3008b78350a6b606df2fe44797d8576d13ea0"
    ),
    "experiments/016_generic_csl_backend/run_line.py": (
        "340dceaff1fd4851f0d391f6886eaa4b41e7f58fe88702691dd1fac669b46a8a"
    ),
    "experiments/016_generic_csl_backend/verify.py": (
        "10f4d2ed775949ad541b1cf8f09031c17c587bf10b5096fd95d18b0db6dde2fa"
    ),
}

SDK_DIRECTORY = Path("/home/ubuntu/software/cerebras/sdk/cs_sdk")
SDK_SIF_NAME = "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
SDK_SIF_SHA256 = (
    "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
)
SDK_SIF_SIZE_BYTES = 3_456_897_024
CSLC_SHA256 = (
    "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
)
CSLC_SIZE_BYTES = 413
CS_PYTHON_SHA256 = (
    "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
)
CS_PYTHON_SIZE_BYTES = 881
CSLC_DRIVER_INTERNAL_PATH = (
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/"
    "bin/cslc-driver"
)
EXPECTED_VERSION_PROBE_ARGUMENTS = ("--version",)
EXPECTED_CSLC_VERSION_STDOUT = b"CSL version 2.10 (Cerebras SDK)\n"

# Deliberate hard gate: retained Gate E artifacts are useful schema
# evidence, but they do not establish the exact Experiment 016 output
# contract.  This remains false until a real Experiment 016 compile is
# retained and the pending facts below are independently frozen.
PRODUCTION_AUTHORIZATION_READY = False
_PRODUCTION_AUTHORIZATION_PENDING = (
    "production authorization is disabled pending the retained real "
    "Experiment 016 contract: exact compiler-version stdout bytes, helper-ELF "
    "inventory and structure, --out-routes stdout, and generated-ELF "
    "lineage"
)

LOCAL_MEMORY_LIMIT_BYTES = 48 * 1024
MINIMUM_HEADROOM_NUMERATOR = 3
MINIMUM_HEADROOM_DENOMINATOR = 10

MAX_RECEIPT_BYTES = 16 * 1024 * 1024
MAX_JSON_BYTES = 16 * 1024 * 1024
MAX_TREE_ENTRIES = 100_000
MAX_TREE_BYTES = 2 * 1024 * 1024 * 1024

FROZEN_BINARY_NAMES = (
    "program.bin",
    "arena-initial.bin",
    "status-validation-expected.bin",
    "arena-final-expected.bin",
    "status-final-expected.bin",
    "trace-final-expected.bin",
)
RUNTIME_GENERATED_PATHS = frozenset(
    {
        "generated/MEMCPY_XY_ROUTES.elf",
        "generated/coord.elf",
        "generated/default.elf",
    }
)
_PRISTINE_COMPILE_DIRECTORIES = frozenset(
    {"bin", "east", "east/bin", "west", "west/bin"}
)
_MATERIALIZED_COMPILE_DIRECTORIES = (
    _PRISTINE_COMPILE_DIRECTORIES | {"generated"}
)

_REQUIRED_ELF_SECTIONS = frozenset(
    {
        ".active_ival",
        ".blocked_ut_ival",
        ".bss",
        ".ce_in_q",
        ".ce_out_q",
        ".data",
        ".data.hi",
        ".data.lo",
        ".fabric_routes",
        ".fabric_switches",
        ".filters",
        ".note",
        ".pe_debug_info",
        ".strtab",
        ".symtab",
        ".task_table",
        ".text",
    }
)
_EXPECTED_TRUST_RECORD = {
    "classification": "development-only-compiler-untrusted",
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "simulator_launch_authorized": False,
    "wse_launch_authorized": False,
}
_HEX_SHA256 = re.compile(r"[0-9a-f]{64}")
_HEX_GIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_INTEGER_TEXT = re.compile(r"-?(?:0|[1-9][0-9]*)")
_PE_ELF = re.compile(r"bin/out_([0-9]+)_([0-9]+)\.elf")


class CompileAuditError(RuntimeError):
    """Base class for an Experiment 016 independent-audit failure."""


class AuditPathError(CompileAuditError):
    """A path, tree entry, or file identity is unsafe."""


class ReceiptAuditError(CompileAuditError):
    """The retained development receipt is malformed or contradicted."""


class IdentityAuditError(CompileAuditError):
    """A source, Git, SDK, compiler, or module identity is not exact."""


class CompilerFactAuditError(CompileAuditError):
    """Compiler output facts are missing, malformed, or inconsistent."""


class AuthorizationError(CompileAuditError):
    """An audit capability is absent, forged, stale, reused, or mis-scoped."""


class AuthorizationPurpose(str, Enum):
    """The only operations for which a one-shot capability can be consumed."""

    INITIAL_MATERIALIZATION = "initial-materialization"
    VERIFY_MATERIALIZATION = "verify-materialization"
    UNTIMED_EXECUTION = "untimed-execution"


@dataclass(frozen=True, slots=True, order=True)
class FileFact:
    """Stable identity of one regular file relative to an audited root."""

    relative_path: str
    size_bytes: int
    sha256: str


@dataclass(frozen=True, slots=True)
class FileIdentity:
    """Stable identity of one absolute regular file."""

    path: Path
    device: int
    inode: int
    mtime_ns: int
    size_bytes: int
    sha256: str


@dataclass(frozen=True, slots=True)
class FrozenBinaryPayload:
    """One exact source-package payload rooted unambiguously at the package."""

    relative_path: str
    path: Path
    size_bytes: int
    sha256: str


@dataclass(frozen=True, slots=True)
class RpcSymbolFact:
    """One compiler-reported host RPC symbol."""

    symbol_id: int
    name: str
    symbol_name: str
    kind: str
    type_name: str


@dataclass(frozen=True, slots=True)
class ElfSectionFact:
    """One ELF section needed for independent compiler-fact reconstruction."""

    name: str
    section_type: int
    flags: int
    address: int
    size_bytes: int
    payload_sha256: str


@dataclass(frozen=True, slots=True)
class TaskFact:
    """A task trampoline decoded relative to the compiler task table."""

    name: str
    task_id: int
    trampoline_address: int


@dataclass(frozen=True, slots=True)
class ColorRouteFact:
    """One route/color record decoded from compiler PE debug metadata."""

    color_id: int
    receive: tuple[str, ...]
    transmit: tuple[str, ...]
    position_one_receive: str | None
    known_names: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class QueueBindingFact:
    """A WSE-3 command-engine queue/color binding decoded from ELF sections."""

    direction: str
    queue_id: int
    color_id: int


@dataclass(frozen=True, slots=True)
class PeImageFact:
    """Audited facts for one coordinate-specific PE ELF."""

    relative_path: str
    coordinate: tuple[int, int]
    sha256: str
    machine: int
    source_filename: str
    local_memory_high_watermark_bytes: int
    local_memory_headroom_bytes: int
    local_memory_headroom_ppm: int
    sections: tuple[ElfSectionFact, ...]
    tasks: tuple[TaskFact, ...]
    colors: tuple[ColorRouteFact, ...]
    queues: tuple[QueueBindingFact, ...]
    blocked_ut_mask: int
    dsr_initialization_record_count: int


@dataclass(frozen=True, slots=True)
class CompilerFacts:
    """Independently reconstructed facts bound by the authorization."""

    architecture: str
    fabric_dimensions: tuple[int, int]
    fabric_offsets: tuple[int, int]
    parameters: tuple[tuple[str, int], ...]
    rpc_symbols: tuple[RpcSymbolFact, ...]
    pe_images: tuple[PeImageFact, ...]
    output_files: tuple[FileFact, ...]
    local_memory_limit_bytes: int
    minimum_headroom_numerator: int
    minimum_headroom_denominator: int
    queue_semantics_authenticated: bool
    task_semantics_authenticated: bool
    route_semantics_authenticated: bool
    timing_eligible: bool


@dataclass(frozen=True, slots=True)
class TreeSnapshot:
    """Complete safe-tree snapshot, including otherwise invisible directories."""

    root: Path
    files: tuple[FileFact, ...]
    directories: tuple[str, ...]
    file_tree_sha256: str
    complete_tree_sha256: str
    total_bytes: int


@dataclass(frozen=True, slots=True)
class PostConsumptionTreeEvidence:
    """Typed post-operation evidence; this object is not launch authority."""

    purpose: AuthorizationPurpose
    compile_root: Path
    before_tree_sha256: str
    after_tree_sha256: str
    added_files: tuple[FileFact, ...]
    unchanged: bool


@dataclass(frozen=True, slots=True)
class _GitIdentity:
    repository_root: Path
    head: str


@dataclass(frozen=True, slots=True)
class _AuditBindings:
    git: _GitIdentity
    sdk_sif: FileIdentity
    cslc: FileIdentity
    version_probe: FileIdentity | None
    version_probe_arguments: tuple[str, ...]
    version_probe_internal_path: str
    cs_python: FileIdentity
    auditor_module: FileIdentity
    runtime_module: FileIdentity
    expected_version_stdout: bytes


@dataclass(frozen=True, slots=True)
class _AuthorizationRecord:
    run_root: Path
    source_package_root: Path
    compile_root: Path
    receipt_sha256: str
    compile_snapshot: TreeSnapshot
    compiler_output_state: str
    frozen_binary_payloads: tuple[FrozenBinaryPayload, ...]
    compiler_facts: CompilerFacts
    git_head: str
    sdk_sif: FileIdentity
    cslc: FileIdentity
    cs_python: FileIdentity
    auditor_module: FileIdentity
    runtime_module: FileIdentity


@dataclass(frozen=True, slots=True)
class _ConsumedRecord:
    authorization: _AuthorizationRecord
    purpose: AuthorizationPurpose
    before: TreeSnapshot
    allow_materialization_delta: bool


class CompileAuditAuthorization:
    """Opaque process-local one-shot compile authorization.

    The constructor is intentionally unavailable.  The live record exists
    only in a private weak registry and disappears permanently on consumption.
    """

    __slots__ = ("__weakref__",)

    def __new__(cls) -> CompileAuditAuthorization:
        raise TypeError("CompileAuditAuthorization has no public constructor")

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("CompileAuditAuthorization cannot be subclassed")

    def __reduce__(self) -> object:
        raise TypeError("CompileAuditAuthorization cannot be serialized")

    @property
    def run_root(self) -> Path:
        return _live_authorization(self).run_root

    @property
    def source_package_root(self) -> Path:
        return _live_authorization(self).source_package_root

    @property
    def compile_root(self) -> Path:
        return _live_authorization(self).compile_root

    @property
    def compile_tree_sha256(self) -> str:
        return _live_authorization(self).compile_snapshot.complete_tree_sha256

    @property
    def compiler_output_state(self) -> str:
        return _live_authorization(self).compiler_output_state

    @property
    def frozen_binary_payloads(self) -> tuple[FrozenBinaryPayload, ...]:
        return _live_authorization(self).frozen_binary_payloads

    @property
    def compiler_facts(self) -> CompilerFacts:
        return _live_authorization(self).compiler_facts

    @property
    def timing_eligible(self) -> bool:
        _live_authorization(self)
        return False

    def __repr__(self) -> str:
        with _CAPABILITY_LOCK:
            state = "live" if self in _AUTHORIZATIONS else "consumed"
        return f"<CompileAuditAuthorization {state}>"


class ConsumedCompileAuthorization:
    """One pending post-operation check issued by atomic capability consume."""

    __slots__ = ("__weakref__",)

    def __new__(cls) -> ConsumedCompileAuthorization:
        raise TypeError("ConsumedCompileAuthorization has no public constructor")

    def __init_subclass__(cls, **kwargs: object) -> None:
        raise TypeError("ConsumedCompileAuthorization cannot be subclassed")

    def __reduce__(self) -> object:
        raise TypeError("ConsumedCompileAuthorization cannot be serialized")

    @property
    def purpose(self) -> AuthorizationPurpose:
        return _live_consumed(self).purpose

    @property
    def run_root(self) -> Path:
        return _live_consumed(self).authorization.run_root

    @property
    def source_package_root(self) -> Path:
        return _live_consumed(self).authorization.source_package_root

    @property
    def compile_root(self) -> Path:
        return _live_consumed(self).authorization.compile_root

    @property
    def compile_tree_sha256(self) -> str:
        return _live_consumed(self).before.complete_tree_sha256

    @property
    def frozen_binary_payloads(self) -> tuple[FrozenBinaryPayload, ...]:
        return _live_consumed(self).authorization.frozen_binary_payloads

    @property
    def compiler_facts(self) -> CompilerFacts:
        return _live_consumed(self).authorization.compiler_facts

    @property
    def timing_eligible(self) -> bool:
        _live_consumed(self)
        return False


_CAPABILITY_LOCK = threading.Lock()
_AUTHORIZATIONS: weakref.WeakKeyDictionary[
    CompileAuditAuthorization, _AuthorizationRecord
] = weakref.WeakKeyDictionary()
_CONSUMED: weakref.WeakKeyDictionary[
    ConsumedCompileAuthorization, _ConsumedRecord
] = weakref.WeakKeyDictionary()


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ReceiptAuditError(f"duplicate JSON field {key!r}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise ReceiptAuditError(f"non-finite JSON constant {value!r}")


def _strict_json(
    payload: bytes,
    *,
    context: str,
    canonical_receipt: bool = False,
) -> object:
    if len(payload) > MAX_JSON_BYTES:
        raise ReceiptAuditError(f"{context} exceeds the JSON byte bound")
    try:
        text = payload.decode("ascii" if canonical_receipt else "utf-8")
        decoder = json.JSONDecoder(
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
        value, end = decoder.raw_decode(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReceiptAuditError(f"{context} is not strict JSON") from error
    if text[end:].strip():
        raise ReceiptAuditError(f"{context} has trailing JSON content")
    if canonical_receipt and payload != _canonical_json_bytes(value) + b"\n":
        raise ReceiptAuditError(
            f"{context} is not canonical ASCII JSON plus one newline"
        )
    return value


def _is_reparse(info: os.stat_result) -> bool:
    attributes = getattr(info, "st_file_attributes", 0)
    marker = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(attributes & marker)


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int]:
    mtime_ns = getattr(info, "st_mtime_ns", int(info.st_mtime * 1_000_000_000))
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_size),
        int(mtime_ns),
    )


def _safe_relative(name: str) -> PurePosixPath:
    parsed = PurePosixPath(name)
    if (
        not name
        or "\\" in name
        or parsed.is_absolute()
        or "." in parsed.parts
        or ".." in parsed.parts
        or str(parsed) != name
    ):
        raise AuditPathError(f"unsafe relative path {name!r}")
    return parsed


def _safe_directory(path: Path, *, parent: Path | None = None) -> Path:
    try:
        info = path.lstat()
    except FileNotFoundError as error:
        raise AuditPathError(f"directory is absent: {path}") from error
    if stat.S_ISLNK(info.st_mode) or _is_reparse(info):
        raise AuditPathError(f"symlink or reparse directory is forbidden: {path}")
    if not stat.S_ISDIR(info.st_mode):
        raise AuditPathError(f"non-directory is forbidden: {path}")
    resolved = path.resolve(strict=True)
    if parent is not None:
        try:
            resolved.relative_to(parent)
        except ValueError as error:
            raise AuditPathError(f"directory escapes its trusted root: {path}") from error
    return resolved


def _observe_regular_file(
    path: Path,
    *,
    parent: Path,
    max_bytes: int | None = None,
    capture: bool = False,
    expected_lstat: os.stat_result | None = None,
) -> tuple[FileIdentity, bytes | None]:
    before = path.lstat() if expected_lstat is None else expected_lstat
    if stat.S_ISLNK(before.st_mode) or _is_reparse(before):
        raise AuditPathError(f"symlink or reparse file is forbidden: {path}")
    if not stat.S_ISREG(before.st_mode):
        raise AuditPathError(f"non-regular file is forbidden: {path}")
    if max_bytes is not None and int(before.st_size) > max_bytes:
        raise AuditPathError(f"file exceeds byte bound: {path}")
    resolved = path.resolve(strict=True)
    try:
        resolved.relative_to(parent)
    except ValueError as error:
        raise AuditPathError(f"file escapes its trusted root: {path}") from error

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    digest = hashlib.sha256()
    payload = bytearray() if capture else None
    read_count = 0
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            raise AuditPathError(f"opened object is not regular: {path}")
        if _stat_identity(opened) != _stat_identity(before):
            raise AuditPathError(f"file identity changed before read: {path}")
        expected_size = int(before.st_size)
        while read_count < expected_size:
            chunk = os.read(descriptor, min(1 << 20, expected_size - read_count))
            if not chunk:
                raise AuditPathError(f"file ended before lstat size: {path}")
            read_count += len(chunk)
            digest.update(chunk)
            if payload is not None:
                payload.extend(chunk)
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after_path = path.lstat()
    except FileNotFoundError as error:
        raise AuditPathError(f"file disappeared while hashing: {path}") from error
    identity = _stat_identity(before)
    if identity != _stat_identity(after_open) or identity != _stat_identity(
        after_path
    ):
        raise AuditPathError(f"file changed while hashing: {path}")
    if read_count != int(before.st_size):
        raise AuditPathError(f"file size changed while hashing: {path}")
    record = FileIdentity(
        path=resolved,
        device=identity[0],
        inode=identity[1],
        size_bytes=identity[2],
        mtime_ns=identity[3],
        sha256=digest.hexdigest(),
    )
    return record, bytes(payload) if payload is not None else None


def _read_regular_file(
    path: Path,
    *,
    parent: Path,
    max_bytes: int,
) -> tuple[FileIdentity, bytes]:
    identity, payload = _observe_regular_file(
        path,
        parent=parent,
        max_bytes=max_bytes,
        capture=True,
    )
    assert payload is not None
    return identity, payload


def _file_fact(identity: FileIdentity, *, root: Path) -> FileFact:
    return FileFact(
        relative_path=identity.path.relative_to(root).as_posix(),
        size_bytes=identity.size_bytes,
        sha256=identity.sha256,
    )


def _file_tree_digest(files: tuple[FileFact, ...]) -> str:
    records = [
        {
            "path": item.relative_path,
            "sha256": item.sha256,
            "size_bytes": item.size_bytes,
        }
        for item in files
    ]
    return _sha256_bytes(_canonical_json_bytes(records))


def _complete_tree_digest(
    files: tuple[FileFact, ...],
    directories: tuple[str, ...],
) -> str:
    value = {
        "directories": list(directories),
        "files": [
            {
                "path": item.relative_path,
                "sha256": item.sha256,
                "size_bytes": item.size_bytes,
            }
            for item in files
        ],
    }
    return _sha256_bytes(_canonical_json_bytes(value))


def _inventory_tree(
    root: Path,
    *,
    max_entries: int = MAX_TREE_ENTRIES,
    max_total_bytes: int = MAX_TREE_BYTES,
    exclude_top_level: frozenset[str] = frozenset(),
) -> TreeSnapshot:
    if max_entries <= 0 or max_total_bytes <= 0:
        raise ValueError("tree inventory bounds must be positive")
    resolved_root = _safe_directory(root)
    candidates: list[tuple[str, Path, os.stat_result]] = []
    directories: list[str] = []
    total_entries = 0
    declared_bytes = 0
    root_identity_before = _stat_identity(root.lstat())

    for directory, names, filenames in os.walk(root, followlinks=False):
        names.sort()
        filenames.sort()
        directory_path = Path(directory)
        if directory_path == root:
            names[:] = [name for name in names if name not in exclude_top_level]
            filenames = [
                name for name in filenames if name not in exclude_top_level
            ]
        total_entries += len(names) + len(filenames)
        if total_entries > max_entries:
            raise AuditPathError("tree exceeds total-entry bound")
        resolved_directory = _safe_directory(
            directory_path,
            parent=resolved_root,
        )
        if resolved_directory != resolved_root:
            relative_directory = resolved_directory.relative_to(
                resolved_root
            ).as_posix()
            _safe_relative(relative_directory)
            directories.append(relative_directory)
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
                or _is_reparse(info)
                or not stat.S_ISREG(info.st_mode)
            ):
                raise AuditPathError(f"unsafe tree file: {candidate}")
            declared_bytes += int(info.st_size)
            if declared_bytes > max_total_bytes:
                raise AuditPathError("tree exceeds byte-count bound")
            candidates.append((relative, candidate, info))

    facts: list[FileFact] = []
    total_bytes = 0
    for relative, candidate, info in sorted(candidates):
        identity, _ = _observe_regular_file(
            candidate,
            parent=resolved_root,
            max_bytes=max_total_bytes - total_bytes,
            expected_lstat=info,
        )
        total_bytes += identity.size_bytes
        facts.append(
            FileFact(
                relative_path=relative,
                size_bytes=identity.size_bytes,
                sha256=identity.sha256,
            )
        )
    if _stat_identity(root.lstat()) != root_identity_before:
        raise AuditPathError("tree root changed during inventory")
    canonical_files = tuple(facts)
    canonical_directories = tuple(sorted(set(directories)))
    return TreeSnapshot(
        root=resolved_root,
        files=canonical_files,
        directories=canonical_directories,
        file_tree_sha256=_file_tree_digest(canonical_files),
        complete_tree_sha256=_complete_tree_digest(
            canonical_files,
            canonical_directories,
        ),
        total_bytes=total_bytes,
    )


def _require_object(
    value: object,
    *,
    context: str,
    keys: frozenset[str] | None = None,
) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ReceiptAuditError(f"{context} must be a JSON object")
    if keys is not None and frozenset(value) != keys:
        raise ReceiptAuditError(f"{context} fields differ")
    return value


def _require_array(value: object, *, context: str) -> list[object]:
    if not isinstance(value, list):
        raise ReceiptAuditError(f"{context} must be a JSON array")
    return value


def _require_sha256(value: object, *, context: str) -> str:
    if not isinstance(value, str) or _HEX_SHA256.fullmatch(value) is None:
        raise ReceiptAuditError(f"{context} is not a lowercase SHA-256")
    return value


def _require_int(value: object, *, context: str) -> int:
    if isinstance(value, bool):
        raise ReceiptAuditError(f"{context} is Boolean, not integer")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and _INTEGER_TEXT.fullmatch(value):
        return int(value)
    raise ReceiptAuditError(f"{context} is not a canonical integer")


def _receipt_file_facts(value: object, *, context: str) -> tuple[FileFact, ...]:
    records: list[FileFact] = []
    seen: set[str] = set()
    for index, raw in enumerate(_require_array(value, context=context)):
        item = _require_object(
            raw,
            context=f"{context}[{index}]",
            keys=frozenset({"path", "sha256", "size_bytes"}),
        )
        name = item["path"]
        if not isinstance(name, str):
            raise ReceiptAuditError(f"{context}[{index}].path is not text")
        _safe_relative(name)
        if name in seen:
            raise ReceiptAuditError(f"{context} repeats path {name!r}")
        seen.add(name)
        size = _require_int(
            item["size_bytes"],
            context=f"{context}[{index}].size_bytes",
        )
        if size < 0:
            raise ReceiptAuditError(f"{context}[{index}] has negative size")
        records.append(
            FileFact(
                relative_path=name,
                size_bytes=size,
                sha256=_require_sha256(
                    item["sha256"],
                    context=f"{context}[{index}].sha256",
                ),
            )
        )
    if tuple(records) != tuple(sorted(records)):
        raise ReceiptAuditError(f"{context} is not path-sorted")
    return tuple(records)


def _decode_stream(
    value: object,
    *,
    context: str,
) -> bytes:
    stream = _require_object(
        value,
        context=context,
        keys=frozenset(
            {
                "captured_base64",
                "captured_bytes",
                "sha256",
                "total_bytes",
                "truncated",
            }
        ),
    )
    encoded = stream["captured_base64"]
    if not isinstance(encoded, str):
        raise ReceiptAuditError(f"{context}.captured_base64 is not text")
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (ValueError, base64.binascii.Error) as error:
        raise ReceiptAuditError(f"{context} has invalid Base64") from error
    captured = _require_int(
        stream["captured_bytes"],
        context=f"{context}.captured_bytes",
    )
    total = _require_int(
        stream["total_bytes"],
        context=f"{context}.total_bytes",
    )
    if captured != len(payload) or total != len(payload):
        raise ReceiptAuditError(f"{context} byte counts differ")
    if stream["truncated"] is not False:
        raise ReceiptAuditError(f"{context} is truncated")
    expected = _require_sha256(stream["sha256"], context=f"{context}.sha256")
    if _sha256_bytes(payload) != expected:
        raise ReceiptAuditError(f"{context} digest differs")
    return payload


def _validate_success_process(
    value: object,
    *,
    context: str,
) -> tuple[bytes, bytes]:
    process = _require_object(
        value,
        context=context,
        keys=frozenset(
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
    if (
        process["capture_complete"] is not True
        or process["exit_status"] != 0
        or process["group_termination_attempted"] is not False
        or process["group_termination_result"] != "not-needed"
        or process["output_limit_exceeded"] is not False
        or process["timed_out"] is not False
    ):
        raise ReceiptAuditError(f"{context} is not a clean successful process")
    duration = _require_int(
        process["duration_ns"],
        context=f"{context}.duration_ns",
    )
    if duration < 0:
        raise ReceiptAuditError(f"{context} has negative duration")
    for field in ("started_utc", "ended_utc"):
        if not isinstance(process[field], str) or not process[field].endswith("Z"):
            raise ReceiptAuditError(f"{context}.{field} is not UTC text")
    return (
        _decode_stream(process["stdout"], context=f"{context}.stdout"),
        _decode_stream(process["stderr"], context=f"{context}.stderr"),
    )


def _source_closure_facts(repo_root: Path) -> tuple[FileFact, ...]:
    facts: list[FileFact] = []
    for name, expected in sorted(FROZEN_SOURCE_SHA256.items()):
        relative = _safe_relative(name)
        path = repo_root.joinpath(*relative.parts)
        identity, _ = _observe_regular_file(
            path,
            parent=repo_root,
            max_bytes=MAX_TREE_BYTES,
        )
        if identity.sha256 != expected:
            raise IdentityAuditError(
                f"frozen source digest differs for {name}: {identity.sha256}"
            )
        facts.append(
            FileFact(
                relative_path=name,
                size_bytes=identity.size_bytes,
                sha256=identity.sha256,
            )
        )
    return tuple(facts)


def _validate_package(
    package_root: Path,
    *,
    receipt_source: dict[str, object],
) -> tuple[TreeSnapshot, tuple[FrozenBinaryPayload, ...]]:
    package_snapshot = _inventory_tree(
        package_root,
        exclude_top_level=frozenset({"out"}),
    )
    manifest_identity, manifest_payload = _read_regular_file(
        package_root / "manifest.json",
        parent=package_root,
        max_bytes=MAX_JSON_BYTES,
    )
    if manifest_identity.sha256 != FROZEN_PACKAGE_MANIFEST_SHA256:
        raise IdentityAuditError("source-package manifest digest differs")
    manifest = _require_object(
        _strict_json(manifest_payload, context="source-package manifest"),
        context="source-package manifest",
    )
    if (
        manifest.get("schema") != SOURCE_PACKAGE_SCHEMA
        or manifest.get("launch_enabled") is not False
        or manifest.get("image_sha256") != FROZEN_IMAGE_SHA256
        or manifest.get("device_program_sha256") != FROZEN_DEVICE_PROGRAM_SHA256
    ):
        raise IdentityAuditError("source-package manifest identity differs")
    listed_raw = _require_array(
        manifest.get("files"),
        context="source-package manifest files",
    )
    listed: dict[str, str] = {}
    for index, raw in enumerate(listed_raw):
        item = _require_object(
            raw,
            context=f"source-package manifest files[{index}]",
            keys=frozenset({"path", "sha256"}),
        )
        name = item["path"]
        digest = item["sha256"]
        if not isinstance(name, str):
            raise ReceiptAuditError("manifest path is not text")
        _safe_relative(name)
        if name in listed:
            raise ReceiptAuditError("manifest repeats a path")
        listed[name] = _require_sha256(
            digest,
            context=f"manifest digest for {name}",
        )
    actual_without_manifest = {
        item.relative_path: item.sha256
        for item in package_snapshot.files
        if item.relative_path != "manifest.json"
    }
    if actual_without_manifest != listed:
        raise IdentityAuditError("source-package manifest inventory differs")

    compile_identity, compile_payload = _read_regular_file(
        package_root / "compile-request.json",
        parent=package_root,
        max_bytes=MAX_JSON_BYTES,
    )
    if compile_identity.sha256 != FROZEN_COMPILE_REQUEST_SHA256:
        raise IdentityAuditError("compile-request digest differs")
    request = _require_object(
        _strict_json(compile_payload, context="compile request"),
        context="compile request",
    )
    if (
        request.get("argv") != list(DOCUMENTED_ARGV)
        or request.get("working_directory") != "."
        or request.get("execution_authorized") is not False
    ):
        raise IdentityAuditError("compile-request contract differs")

    _, line_payload = _read_regular_file(
        package_root / "line-image.json",
        parent=package_root,
        max_bytes=MAX_JSON_BYTES,
    )
    line_image = _require_object(
        _strict_json(line_payload, context="line image"),
        context="line image",
    )
    if (
        line_image.get("image_sha256") != FROZEN_IMAGE_SHA256
        or line_image.get("device_program_sha256")
        != FROZEN_DEVICE_PROGRAM_SHA256
    ):
        raise IdentityAuditError("line-image identity differs")

    receipt_package_tree = _require_sha256(
        receipt_source.get("package_tree_sha256"),
        context="receipt source.package_tree_sha256",
    )
    receipt_package_bytes = _require_int(
        receipt_source.get("package_bytes"),
        context="receipt source.package_bytes",
    )
    if (
        package_snapshot.file_tree_sha256 != receipt_package_tree
        or package_snapshot.total_bytes != receipt_package_bytes
    ):
        raise ReceiptAuditError("receipt source-package inventory differs")
    if (
        receipt_source.get("package_manifest_sha256")
        != FROZEN_PACKAGE_MANIFEST_SHA256
        or receipt_source.get("image_sha256") != FROZEN_IMAGE_SHA256
        or receipt_source.get("device_program_sha256")
        != FROZEN_DEVICE_PROGRAM_SHA256
    ):
        raise ReceiptAuditError("receipt source-package identities differ")

    package_facts = {item.relative_path: item for item in package_snapshot.files}
    payloads: list[FrozenBinaryPayload] = []
    expected_paths: set[str] = set()
    for rank in range(3):
        for name in FROZEN_BINARY_NAMES:
            relative_name = f"images/rank-{rank}/{name}"
            expected_paths.add(relative_name)
            fact = package_facts.get(relative_name)
            if fact is None:
                raise IdentityAuditError(
                    f"frozen binary payload is absent: {relative_name}"
                )
            path = package_root.joinpath(*PurePosixPath(relative_name).parts)
            resolved = path.resolve(strict=True)
            if resolved.parent != path.parent.resolve(strict=True):
                raise AuditPathError(f"payload path aliases unexpectedly: {path}")
            payloads.append(
                FrozenBinaryPayload(
                    relative_path=relative_name,
                    path=resolved,
                    size_bytes=fact.size_bytes,
                    sha256=fact.sha256,
                )
            )
    observed_binary_paths = {
        item.relative_path
        for item in package_snapshot.files
        if item.relative_path.startswith("images/")
        and item.relative_path.endswith(".bin")
    }
    if observed_binary_paths != expected_paths:
        raise IdentityAuditError("frozen binary payload set differs")
    return package_snapshot, tuple(payloads)


def _section_payload(
    payload: bytes,
    section: tuple[int, int, int, int, int, int, int, int, int, int],
) -> bytes:
    section_type = section[1]
    offset = section[4]
    size = section[5]
    if section_type == 8:  # SHT_NOBITS
        return b""
    end = offset + size
    if offset < 0 or size < 0 or end < offset or end > len(payload):
        raise CompilerFactAuditError("ELF section exceeds file")
    return payload[offset:end]


def _cstring(table: bytes, offset: int, *, context: str) -> str:
    if offset < 0 or offset >= len(table):
        raise CompilerFactAuditError(f"{context} string offset is out of range")
    end = table.find(b"\0", offset)
    if end < 0:
        raise CompilerFactAuditError(f"{context} string is unterminated")
    try:
        return table[offset:end].decode("utf-8")
    except UnicodeDecodeError as error:
        raise CompilerFactAuditError(f"{context} string is not UTF-8") from error


@dataclass(frozen=True, slots=True)
class _ElfSymbol:
    name: str
    binding: int
    symbol_type: int
    section_index: int
    value: int
    size_bytes: int


def _parse_elf64(
    payload: bytes,
    *,
    relative_path: str,
    expected_coordinate: tuple[int, int],
) -> PeImageFact:
    if len(payload) < 64 or payload[:4] != b"\x7fELF":
        raise CompilerFactAuditError(f"{relative_path} is not ELF")
    if payload[4:7] != b"\x02\x01\x01":
        raise CompilerFactAuditError(
            f"{relative_path} is not ELF64 little-endian version 1"
        )
    try:
        header = struct.unpack_from("<HHIQQQIHHHHHH", payload, 16)
    except struct.error as error:
        raise CompilerFactAuditError(f"{relative_path} has short ELF header") from error
    machine = header[1]
    if machine != EXPECTED_ELF_MACHINE:
        raise CompilerFactAuditError(
            f"{relative_path} machine {machine} is not WSE-3 compiler machine "
            f"{EXPECTED_ELF_MACHINE}"
        )
    section_offset = header[5]
    section_entry_size = header[10]
    section_count = header[11]
    section_name_index = header[12]
    if (
        section_entry_size != 64
        or section_count <= 0
        or section_name_index <= 0
        or section_name_index >= section_count
    ):
        raise CompilerFactAuditError(f"{relative_path} has unsupported sections")
    section_end = section_offset + section_entry_size * section_count
    if section_offset < 64 or section_end > len(payload):
        raise CompilerFactAuditError(f"{relative_path} section table exceeds file")
    sections = tuple(
        struct.unpack_from(
            "<IIQQQQIIQQ",
            payload,
            section_offset + index * section_entry_size,
        )
        for index in range(section_count)
    )
    names_section = sections[section_name_index]
    names_payload = _section_payload(payload, names_section)
    names = tuple(
        _cstring(
            names_payload,
            section[0],
            context=f"{relative_path} section[{index}]",
        )
        for index, section in enumerate(sections)
    )
    if len(set(names)) != len(names):
        raise CompilerFactAuditError(f"{relative_path} repeats a section name")
    section_by_name = dict(zip(names, sections, strict=True))
    missing = _REQUIRED_ELF_SECTIONS - set(section_by_name)
    if missing:
        raise CompilerFactAuditError(
            f"{relative_path} lacks required sections: {sorted(missing)}"
        )

    section_facts: list[ElfSectionFact] = []
    high_watermark = 0
    for name, section in zip(names, sections, strict=True):
        section_type = section[1]
        flags = section[2]
        address = section[3]
        size = section[5]
        section_bytes = _section_payload(payload, section)
        section_facts.append(
            ElfSectionFact(
                name=name,
                section_type=section_type,
                flags=flags,
                address=address,
                size_bytes=size,
                payload_sha256=_sha256_bytes(section_bytes),
            )
        )
        if flags & 0x2 and address < LOCAL_MEMORY_LIMIT_BYTES:
            end = address + size
            if end < address or end > LOCAL_MEMORY_LIMIT_BYTES:
                raise CompilerFactAuditError(
                    f"{relative_path} local section {name} exceeds PE memory"
                )
            high_watermark = max(high_watermark, end)
    if high_watermark <= 0:
        raise CompilerFactAuditError(f"{relative_path} has no local allocation")
    headroom = LOCAL_MEMORY_LIMIT_BYTES - high_watermark
    if (
        headroom * MINIMUM_HEADROOM_DENOMINATOR
        < LOCAL_MEMORY_LIMIT_BYTES * MINIMUM_HEADROOM_NUMERATOR
    ):
        raise CompilerFactAuditError(
            f"{relative_path} local-memory headroom is below 30%: "
            f"{headroom}/{LOCAL_MEMORY_LIMIT_BYTES}"
        )
    data_hi = section_by_name.get(".data.hi")
    if data_hi is not None and data_hi[3] != high_watermark:
        raise CompilerFactAuditError(
            f"{relative_path} .data.hi does not equal local-memory high watermark"
        )

    symtab = section_by_name[".symtab"]
    if symtab[1] != 2 or symtab[9] != 24:
        raise CompilerFactAuditError(f"{relative_path} has unsupported symtab")
    linked_index = symtab[6]
    if linked_index <= 0 or linked_index >= len(sections):
        raise CompilerFactAuditError(f"{relative_path} symtab link is invalid")
    string_table = _section_payload(payload, sections[linked_index])
    symbol_payload = _section_payload(payload, symtab)
    if len(symbol_payload) % 24:
        raise CompilerFactAuditError(f"{relative_path} symtab is misaligned")
    symbols: list[_ElfSymbol] = []
    for offset in range(0, len(symbol_payload), 24):
        name_offset, info, _other, index, value, size = struct.unpack_from(
            "<IBBHQQ",
            symbol_payload,
            offset,
        )
        name = (
            ""
            if name_offset == 0
            else _cstring(
                string_table,
                name_offset,
                context=f"{relative_path} symbol",
            )
        )
        symbols.append(
            _ElfSymbol(
                name=name,
                binding=info >> 4,
                symbol_type=info & 0xF,
                section_index=index,
                value=value,
                size_bytes=size,
            )
        )
    for expected_name, expected_size in EXPECTED_ARRAY_SYMBOL_BYTES:
        matches = [item for item in symbols if item.name == expected_name]
        if len(matches) != 1 or matches[0].size_bytes != expected_size:
            raise CompilerFactAuditError(
                f"{relative_path} array symbol {expected_name!r} differs"
            )
    for function in ("reset_and_validate", "run_program"):
        matches = [item for item in symbols if item.name == function]
        if len(matches) != 1 or matches[0].symbol_type != 2:
            raise CompilerFactAuditError(
                f"{relative_path} function symbol {function!r} differs"
            )

    task_table_address = section_by_name[".task_table"][3]
    task_table_size = section_by_name[".task_table"][5]
    task_facts: list[TaskFact] = []
    for name, expected_id in EXPECTED_TASK_IDS:
        matches = [
            item
            for item in symbols
            if item.name == f"trampoline.{name}"
            or item.name.endswith(f".{name}")
        ]
        if len(matches) != 1:
            raise CompilerFactAuditError(
                f"{relative_path} task trampoline {name!r} is not unique"
            )
        delta = matches[0].value - task_table_address
        if (
            delta < 0
            or delta % 16
            or delta >= task_table_size
            or delta // 16 != expected_id
        ):
            raise CompilerFactAuditError(
                f"{relative_path} task ID for {name!r} differs"
            )
        task_facts.append(
            TaskFact(
                name=name,
                task_id=expected_id,
                trampoline_address=matches[0].value,
            )
        )

    dsr_records = [
        item
        for item in symbols
        if item.name.startswith("__dsr_lowmeminit")
        and item.size_bytes == 8
    ]
    if len(dsr_records) < 4:
        raise CompilerFactAuditError(
            f"{relative_path} lacks expected DSR initialization records"
        )

    debug_payload = _section_payload(payload, section_by_name[".pe_debug_info"])
    debug = _require_object(
        _strict_json(debug_payload, context=f"{relative_path} PE debug info"),
        context=f"{relative_path} PE debug info",
        keys=frozenset({"filename", "color_info"}),
    )
    filename = debug["filename"]
    if (
        not isinstance(filename, str)
        or "\\" in filename
        or not filename.endswith("pe.csl")
        or PurePosixPath(filename).is_absolute()
        or ".." in PurePosixPath(filename).parts
    ):
        raise CompilerFactAuditError(
            f"{relative_path} PE source filename is unsafe or unexpected"
        )
    colors: list[ColorRouteFact] = []
    seen_colors: set[int] = set()
    for index, raw in enumerate(
        _require_array(
            debug["color_info"],
            context=f"{relative_path} color_info",
        )
    ):
        item = _require_object(
            raw,
            context=f"{relative_path} color_info[{index}]",
        )
        allowed = frozenset({"id", "rx", "tx", "pos1", "known_names"})
        if not set(item).issubset(allowed) or "id" not in item:
            raise CompilerFactAuditError(
                f"{relative_path} color record fields differ"
            )
        color_id = _require_int(
            item["id"],
            context=f"{relative_path} color id",
        )
        if color_id < 0 or color_id in seen_colors:
            raise CompilerFactAuditError(
                f"{relative_path} repeats or invalidates a color ID"
            )
        seen_colors.add(color_id)
        receive_raw = item.get("rx", [])
        transmit_raw = item.get("tx", [])
        known_raw = item.get("known_names", [])
        if not all(
            isinstance(value, list)
            for value in (receive_raw, transmit_raw, known_raw)
        ):
            raise CompilerFactAuditError(
                f"{relative_path} color arrays are malformed"
            )
        if not all(
            isinstance(value, str)
            for value in (*receive_raw, *transmit_raw, *known_raw)
        ):
            raise CompilerFactAuditError(
                f"{relative_path} color arrays contain non-text"
            )
        position_one_receive: str | None = None
        if "pos1" in item:
            pos1 = _require_object(
                item["pos1"],
                context=f"{relative_path} color pos1",
                keys=frozenset({"rx"}),
            )
            if not isinstance(pos1["rx"], str):
                raise CompilerFactAuditError(
                    f"{relative_path} color pos1.rx is not text"
                )
            position_one_receive = pos1["rx"]
        colors.append(
            ColorRouteFact(
                color_id=color_id,
                receive=tuple(receive_raw),
                transmit=tuple(transmit_raw),
                position_one_receive=position_one_receive,
                known_names=tuple(known_raw),
            )
        )
    _validate_line_colors(
        tuple(colors),
        coordinate=expected_coordinate,
        relative_path=relative_path,
    )

    input_payload = _section_payload(payload, section_by_name[".ce_in_q"])
    output_payload = _section_payload(payload, section_by_name[".ce_out_q"])
    if len(input_payload) != 28 or len(output_payload) != 14:
        raise CompilerFactAuditError(
            f"{relative_path} command-engine queue sections differ"
        )
    input_words = struct.unpack("<14H", input_payload)
    output_words = struct.unpack("<7H", output_payload)
    input_colors = tuple(input_words[index * 2] & 0x3F for index in range(7))
    output_colors = tuple((output_words[index] >> 4) & 0x3F for index in range(7))
    px, _py = expected_coordinate
    expected_queue_colors = _expected_line_color_ids(px)
    queue_facts = (
        QueueBindingFact("input", 3, input_colors[3]),
        QueueBindingFact("input", 4, input_colors[4]),
        QueueBindingFact("output", 3, output_colors[3]),
        QueueBindingFact("output", 4, output_colors[4]),
    )
    required_queue_colors = (
        expected_queue_colors["receive_west"],
        expected_queue_colors["receive_east"],
        expected_queue_colors["send_east"],
        expected_queue_colors["send_west"],
    )
    if tuple(item.color_id for item in queue_facts) != required_queue_colors:
        raise CompilerFactAuditError(
            f"{relative_path} queue/color bindings differ"
        )

    blocked_ut_payload = _section_payload(
        payload,
        section_by_name[".blocked_ut_ival"],
    )
    if len(blocked_ut_payload) != 4:
        raise CompilerFactAuditError(
            f"{relative_path} blocked UT mask has unexpected size"
        )
    blocked_ut_mask = int.from_bytes(blocked_ut_payload, "little")
    if blocked_ut_mask & (1 << 2):
        raise CompilerFactAuditError(
            f"{relative_path} required UT 2 is compiler-blocked"
        )
    return PeImageFact(
        relative_path=relative_path,
        coordinate=expected_coordinate,
        sha256=_sha256_bytes(payload),
        machine=machine,
        source_filename=filename,
        local_memory_high_watermark_bytes=high_watermark,
        local_memory_headroom_bytes=headroom,
        local_memory_headroom_ppm=(
            headroom * 1_000_000 // LOCAL_MEMORY_LIMIT_BYTES
        ),
        sections=tuple(section_facts),
        tasks=tuple(task_facts),
        colors=tuple(colors),
        queues=queue_facts,
        blocked_ut_mask=blocked_ut_mask,
        dsr_initialization_record_count=len(dsr_records),
    )


def _expected_line_color_ids(px: int) -> dict[str, int]:
    if px % 2 == 0:
        return {
            "receive_west": 1,
            "send_east": 0,
            "receive_east": 2,
            "send_west": 3,
        }
    return {
        "receive_west": 0,
        "send_east": 1,
        "receive_east": 3,
        "send_west": 2,
    }


def _validate_line_colors(
    colors: tuple[ColorRouteFact, ...],
    *,
    coordinate: tuple[int, int],
    relative_path: str,
) -> None:
    by_id = {item.color_id: item for item in colors}
    if not set(range(4)).issubset(by_id) or 8 not in by_id:
        raise CompilerFactAuditError(
            f"{relative_path} lacks generic/all-reduce colors"
        )
    px, py = coordinate
    if py != 0 or px not in range(3):
        raise CompilerFactAuditError(f"{relative_path} coordinate is out of line")
    identifiers = _expected_line_color_ids(px)
    expected_names = {
        "receive_west": "c_receive_west",
        "send_east": "c_send_east",
        "receive_east": "c_receive_east",
        "send_west": "c_send_west",
    }
    expected_routes: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
        "receive_west": (
            (("west",), ("ramp",)) if px > 0 else ((), ())
        ),
        "send_east": (
            (("ramp",), ("east",)) if px < 2 else ((), ())
        ),
        "receive_east": (
            (("east",), ("ramp",)) if px < 2 else ((), ())
        ),
        "send_west": (
            (("ramp",), ("west",)) if px > 0 else ((), ())
        ),
    }
    for role, color_id in identifiers.items():
        fact = by_id[color_id]
        if expected_names[role] not in fact.known_names:
            raise CompilerFactAuditError(
                f"{relative_path} color {color_id} lacks role {role}"
            )
        if (fact.receive, fact.transmit) != expected_routes[role]:
            raise CompilerFactAuditError(
                f"{relative_path} route for {role} differs"
            )
        if fact.position_one_receive is not None:
            raise CompilerFactAuditError(
                f"{relative_path} generic color has unexpected pos1 route"
            )
    reduce = by_id[8]
    if (
        not any("reduce" in name.lower() for name in reduce.known_names)
        or not reduce.receive
        or not reduce.transmit
    ):
        raise CompilerFactAuditError(
            f"{relative_path} all-reduce color fact is incomplete"
        )
    memcpy_colors = [
        fact
        for fact in colors
        if any("sys_mod" in name for name in fact.known_names)
    ]
    if {item.color_id for item in memcpy_colors} != {21, 22, 23}:
        raise CompilerFactAuditError(
            f"{relative_path} memcpy color facts differ"
        )


def _parse_rpc_symbols(
    payload: bytes,
    *,
    relative_path: str,
) -> tuple[RpcSymbolFact, ...]:
    root = _require_object(
        _strict_json(payload, context=relative_path),
        context=relative_path,
        keys=frozenset({"rpc_symbols"}),
    )
    records: list[RpcSymbolFact] = []
    ids: set[int] = set()
    names: set[str] = set()
    for index, raw in enumerate(
        _require_array(root["rpc_symbols"], context=f"{relative_path}.rpc_symbols")
    ):
        item = _require_object(
            raw,
            context=f"{relative_path}.rpc_symbols[{index}]",
        )
        required = {"id", "kind", "name", "sym_name", "type"}
        if not required.issubset(item) or not set(item).issubset(
            required | {"immutable", "inputs"}
        ):
            raise CompilerFactAuditError(
                f"{relative_path} RPC symbol fields differ"
            )
        symbol_id = _require_int(
            item["id"],
            context=f"{relative_path} RPC id",
        )
        kind = item["kind"]
        name = item["name"]
        symbol_name = item["sym_name"]
        type_name = item["type"]
        if (
            symbol_id < 0
            or symbol_id in ids
            or not all(
                isinstance(value, str)
                for value in (kind, name, symbol_name, type_name)
            )
            or name in names
            or kind not in {"Var", "Func"}
        ):
            raise CompilerFactAuditError(f"{relative_path} RPC symbol is invalid")
        if kind == "Var":
            if item.get("immutable") != 0 or "inputs" in item:
                raise CompilerFactAuditError(
                    f"{relative_path} variable RPC metadata differs"
                )
        elif item.get("inputs", []) != [] or "immutable" in item:
            raise CompilerFactAuditError(
                f"{relative_path} function RPC metadata differs"
            )
        ids.add(symbol_id)
        names.add(name)
        records.append(
            RpcSymbolFact(
                symbol_id=symbol_id,
                name=name,
                symbol_name=symbol_name,
                kind=kind,
                type_name=type_name,
            )
        )
    observed = {
        (item.name, item.symbol_name, item.kind, item.type_name)
        for item in records
    }
    if observed != set(EXPECTED_RPC_SYMBOLS):
        raise CompilerFactAuditError("compiler RPC symbol ledger differs")
    return tuple(sorted(records, key=lambda item: item.name))


def _parse_out_parameters(payload: bytes) -> tuple[tuple[str, int], ...]:
    root = _require_object(
        _strict_json(payload, context="compiled out.json"),
        context="compiled out.json",
        keys=frozenset({"params", "colors"}),
    )
    if root["colors"] != {}:
        raise CompilerFactAuditError("compiled out.json colors are unexpected")
    params = _require_object(root["params"], context="compiled out.json params")
    observed = tuple(
        sorted(
            (
                name,
                _require_int(value, context=f"compiled parameter {name}"),
            )
            for name, value in params.items()
        )
    )
    if observed != EXPECTED_PARAMETERS:
        raise CompilerFactAuditError(
            f"compiled parameters differ: {observed!r}"
        )
    return observed


def _validate_io_out_json(payload: bytes, *, direction: str) -> None:
    root = _require_object(
        _strict_json(payload, context=f"{direction}/out.json"),
        context=f"{direction}/out.json",
        keys=frozenset({"params", "colors"}),
    )
    if root["colors"] != {}:
        raise CompilerFactAuditError(f"{direction}/out.json colors differ")
    params = _require_object(
        root["params"],
        context=f"{direction}/out.json params",
    )
    required = (
        {"height": 1, "width_east_buf": 0}
        if direction == "east"
        else {"height": 1, "width_west_buf": 0}
    )
    for name, expected in required.items():
        if _require_int(
            params.get(name),
            context=f"{direction}/out.json parameter {name}",
        ) != expected:
            raise CompilerFactAuditError(
                f"{direction}/out.json parameter {name} differs"
            )


def _audit_compiler_facts(
    compile_root: Path,
    snapshot: TreeSnapshot,
) -> CompilerFacts:
    files = {item.relative_path: item for item in snapshot.files}
    required_metadata = {
        "out.json",
        "bin/out_rpc.json",
        "east/out.json",
        "west/out.json",
    }
    if not required_metadata.issubset(files):
        raise CompilerFactAuditError(
            "compiled tree lacks out/RPC/east/west metadata"
        )
    bin_files = {
        name for name in files if PurePosixPath(name).parent.as_posix() == "bin"
    }
    pe_paths: dict[tuple[int, int], str] = {}
    for name in bin_files:
        match = _PE_ELF.fullmatch(name)
        if match is None:
            continue
        coordinate = (int(match.group(1)), int(match.group(2)))
        if coordinate in pe_paths:
            raise CompilerFactAuditError("duplicate PE coordinate ELF")
        pe_paths[coordinate] = name
    expected_coordinates = {(0, 0), (1, 0), (2, 0)}
    if set(pe_paths) != expected_coordinates:
        raise CompilerFactAuditError(
            f"PE ELF coordinate set differs: {sorted(pe_paths)}"
        )
    if bin_files != {"bin/out_rpc.json", *pe_paths.values()}:
        raise CompilerFactAuditError("compiled bin/ contains unexpected files")

    _, out_payload = _read_regular_file(
        compile_root / "out.json",
        parent=compile_root,
        max_bytes=MAX_JSON_BYTES,
    )
    parameters = _parse_out_parameters(out_payload)
    _, rpc_payload = _read_regular_file(
        compile_root / "bin/out_rpc.json",
        parent=compile_root,
        max_bytes=MAX_JSON_BYTES,
    )
    rpc_symbols = _parse_rpc_symbols(
        rpc_payload,
        relative_path="bin/out_rpc.json",
    )
    for direction in ("east", "west"):
        _, io_payload = _read_regular_file(
            compile_root / direction / "out.json",
            parent=compile_root,
            max_bytes=MAX_JSON_BYTES,
        )
        _validate_io_out_json(io_payload, direction=direction)

    pe_images: list[PeImageFact] = []
    for coordinate, name in sorted(pe_paths.items()):
        _, payload = _read_regular_file(
            compile_root.joinpath(*PurePosixPath(name).parts),
            parent=compile_root,
            max_bytes=MAX_TREE_BYTES,
        )
        pe_images.append(
            _parse_elf64(
                payload,
                relative_path=name,
                expected_coordinate=coordinate,
            )
        )
    return CompilerFacts(
        architecture=EXPECTED_ARCHITECTURE,
        fabric_dimensions=EXPECTED_FABRIC_DIMENSIONS,
        fabric_offsets=EXPECTED_FABRIC_OFFSETS,
        parameters=parameters,
        rpc_symbols=rpc_symbols,
        pe_images=tuple(pe_images),
        output_files=snapshot.files,
        local_memory_limit_bytes=LOCAL_MEMORY_LIMIT_BYTES,
        minimum_headroom_numerator=MINIMUM_HEADROOM_NUMERATOR,
        minimum_headroom_denominator=MINIMUM_HEADROOM_DENOMINATOR,
        queue_semantics_authenticated=True,
        task_semantics_authenticated=True,
        route_semantics_authenticated=True,
        timing_eligible=False,
    )


def _compiler_identity_from_receipt(
    value: object,
    *,
    context: str,
) -> dict[str, object]:
    return _require_object(
        value,
        context=context,
        keys=frozenset(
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


def _validate_receipt(
    run_root: Path,
    *,
    bindings: _AuditBindings,
    source_facts: tuple[FileFact, ...],
    package_snapshot: TreeSnapshot | None = None,
) -> tuple[
    dict[str, object],
    str,
    tuple[FileFact, ...],
]:
    receipt_identity, receipt_payload = _read_regular_file(
        run_root / "development-compile-receipt.json",
        parent=run_root,
        max_bytes=MAX_RECEIPT_BYTES,
    )
    receipt = _require_object(
        _strict_json(
            receipt_payload,
            context="development compile receipt",
            canonical_receipt=True,
        ),
        context="development compile receipt",
        keys=frozenset(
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
        or receipt["trust"] != _EXPECTED_TRUST_RECORD
    ):
        raise ReceiptAuditError("receipt schema/outcome/trust boundary differs")

    compiler = _require_object(
        receipt["compiler"],
        context="receipt compiler",
        keys=frozenset({"compile_launcher", "version_probe"}),
    )
    compile_launcher = _require_object(
        compiler["compile_launcher"],
        context="receipt compiler.compile_launcher",
        keys=frozenset(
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
        compile_launcher["requested_path"] != os.fspath(bindings.cslc.path)
        or compile_launcher["resolved_path"] != os.fspath(bindings.cslc.path)
    ):
        raise IdentityAuditError("receipt compile-launcher path differs")
    expected_compile_identity = {
        "available": True,
        "device": bindings.cslc.device,
        "error": None,
        "inode": bindings.cslc.inode,
        "mtime_ns": bindings.cslc.mtime_ns,
        "sha256": bindings.cslc.sha256,
        "size_bytes": bindings.cslc.size_bytes,
    }
    compile_identities = tuple(
        _compiler_identity_from_receipt(
            compile_launcher[name],
            context=f"receipt compiler.compile_launcher.{name}",
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    )
    if any(
        identity != expected_compile_identity
        for identity in compile_identities
    ):
        raise IdentityAuditError("receipt compile-launcher identities differ")

    if bindings.version_probe is None:
        raise IdentityAuditError("version-probe launcher binding is not frozen")
    version_probe = _require_object(
        compiler["version_probe"],
        context="receipt compiler.version_probe",
        keys=frozenset(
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
    expected_probe_argv = list(bindings.version_probe_arguments)
    if (
        version_probe["requested_path"]
        != os.fspath(bindings.version_probe.path)
        or version_probe["resolved_path"]
        != os.fspath(bindings.version_probe.path)
        or version_probe["host_launcher_argv"]
        != ["cslc-version-probe", *expected_probe_argv]
        or version_probe["internal_target_path"]
        != bindings.version_probe_internal_path
        or version_probe["target_argv"]
        != [bindings.version_probe_internal_path, *expected_probe_argv]
    ):
        raise IdentityAuditError("receipt version-probe contract differs")
    expected_probe_identity = {
        "available": True,
        "device": bindings.version_probe.device,
        "error": None,
        "inode": bindings.version_probe.inode,
        "mtime_ns": bindings.version_probe.mtime_ns,
        "sha256": bindings.version_probe.sha256,
        "size_bytes": bindings.version_probe.size_bytes,
    }
    probe_identities = tuple(
        _compiler_identity_from_receipt(
            version_probe[name],
            context=f"receipt compiler.version_probe.{name}",
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    )
    if any(identity != expected_probe_identity for identity in probe_identities):
        raise IdentityAuditError("receipt version-probe identities differ")
    version_stdout, version_stderr = _validate_success_process(
        version_probe["process"],
        context="receipt compiler.version_probe.process",
    )
    if (
        version_stdout != bindings.expected_version_stdout
        or version_stderr != b""
    ):
        raise IdentityAuditError("exact cslc version bytes differ")

    invocation = _require_object(
        receipt["invocation"],
        context="receipt invocation",
    )
    if set(invocation) != {
        "argv",
        "limits",
        "process",
        "shell",
        "working_directory",
    }:
        raise ReceiptAuditError("receipt invocation fields differ")
    if (
        invocation["argv"] != list(DOCUMENTED_ARGV)
        or invocation["working_directory"] != "source-package"
        or invocation["shell"] is not False
    ):
        raise ReceiptAuditError("receipt compile invocation differs")
    _validate_success_process(
        invocation["process"],
        context="receipt invocation.process",
    )
    limits = _require_object(
        invocation["limits"],
        context="receipt invocation.limits",
        keys=frozenset(
            {
                "max_stream_bytes_per_stream",
                "max_tree_bytes",
                "max_tree_entries",
                "timeout_seconds",
            }
        ),
    )
    if any(
        _require_int(value, context=f"receipt limit {name}") <= 0
        for name, value in limits.items()
    ):
        raise ReceiptAuditError("receipt invocation has nonpositive limit")

    integrity = _require_object(
        receipt["integrity"],
        context="receipt integrity",
        keys=frozenset(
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
        or integrity["source_package_unchanged"] is not True
        or integrity["source_unchanged"] is not True
        or integrity["package_integrity_error"] is not None
    ):
        raise ReceiptAuditError("receipt integrity conclusions are not clean")

    source = _require_object(
        receipt["source"],
        context="receipt source",
        keys=frozenset(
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
    receipt_sources = _receipt_file_facts(
        source["files"],
        context="receipt source.files",
    )
    if receipt_sources != source_facts:
        raise ReceiptAuditError("receipt frozen source inventory differs")
    source_tree_sha = _file_tree_digest(source_facts)
    if (
        source["closure_sha256"] != source_tree_sha
        or integrity["source_closure_sha256_after"] != source_tree_sha
    ):
        raise ReceiptAuditError("receipt source closure digest differs")
    if package_snapshot is not None and (
        integrity["package_tree_sha256_after"]
        != package_snapshot.file_tree_sha256
    ):
        raise ReceiptAuditError("receipt post-compile package digest differs")

    output = _require_object(
        receipt["compiled_output"],
        context="receipt compiled_output",
        keys=frozenset(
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
        raise ReceiptAuditError("receipt compiled-output status differs")
    output_facts = _receipt_file_facts(
        output["files"],
        context="receipt compiled_output.files",
    )
    if not output_facts:
        raise ReceiptAuditError("receipt compiled output is empty")
    if (
        output["tree_sha256"] != _file_tree_digest(output_facts)
        or output["total_bytes"] != sum(item.size_bytes for item in output_facts)
    ):
        raise ReceiptAuditError("receipt compiled-output aggregate differs")

    wrapper = _require_object(
        receipt["wrapper"],
        context="receipt wrapper",
        keys=frozenset({"path", "sha256", "size_bytes"}),
    )
    wrapper_path = bindings.git.repository_root / (
        "experiments/016_generic_csl_backend/compile_development.py"
    )
    wrapper_identity, _ = _observe_regular_file(
        wrapper_path,
        parent=bindings.git.repository_root,
        max_bytes=MAX_JSON_BYTES,
    )
    if wrapper != {
        "path": "experiments/016_generic_csl_backend/compile_development.py",
        "sha256": wrapper_identity.sha256,
        "size_bytes": wrapper_identity.size_bytes,
    }:
        raise IdentityAuditError("receipt wrapper identity differs")
    return receipt, receipt_identity.sha256, output_facts


def _compare_output_to_receipt(
    snapshot: TreeSnapshot,
    receipt_facts: tuple[FileFact, ...],
) -> str:
    generated = tuple(
        item
        for item in snapshot.files
        if item.relative_path in RUNTIME_GENERATED_PATHS
    )
    unexpected_generated = tuple(
        item.relative_path
        for item in snapshot.files
        if item.relative_path.startswith("generated/")
        and item.relative_path not in RUNTIME_GENERATED_PATHS
    )
    if unexpected_generated:
        raise AuditPathError(
            f"unexpected runtime-generated files: {unexpected_generated!r}"
        )
    baseline = tuple(
        item
        for item in snapshot.files
        if item.relative_path not in RUNTIME_GENERATED_PATHS
    )
    if baseline != receipt_facts:
        raise ReceiptAuditError("current compiler output contradicts receipt")
    generated_names = {item.relative_path for item in generated}
    directories = frozenset(snapshot.directories)
    if not generated_names:
        if directories != _PRISTINE_COMPILE_DIRECTORIES:
            raise AuditPathError(
                "pristine compiler-output directory ledger differs"
            )
        return "pristine"
    if generated_names != RUNTIME_GENERATED_PATHS:
        raise AuditPathError("runtime materialization is partial")
    if directories != _MATERIALIZED_COMPILE_DIRECTORIES:
        raise AuditPathError(
            "materialized compiler-output directory ledger differs"
        )
    raise CompilerFactAuditError(
        "runtime-generated ELF lineage contract is not frozen; "
        "materialized compiler output cannot be authorized"
    )


def _audit_compile_tree_with_bindings(
    run_root: Path,
    *,
    bindings: _AuditBindings,
    snapshotter: Callable[[Path], TreeSnapshot] = _inventory_tree,
    after_first_snapshot: Callable[[], None] | None = None,
) -> _AuthorizationRecord:
    resolved_run = _safe_directory(run_root)
    if bindings.git.repository_root != bindings.git.repository_root.resolve(
        strict=True
    ):
        raise IdentityAuditError("Git repository root is not resolved")
    top_entries = sorted(path.name for path in resolved_run.iterdir())
    if top_entries != ["development-compile-receipt.json", "source-package"]:
        raise AuditPathError("compile run root entries differ")
    package_root = _safe_directory(
        resolved_run / "source-package",
        parent=resolved_run,
    )
    compile_root = _safe_directory(package_root / "out", parent=package_root)

    run_before = snapshotter(resolved_run)
    source_facts = _source_closure_facts(bindings.git.repository_root)
    receipt_pre, _, _ = _validate_receipt(
        resolved_run,
        bindings=bindings,
        source_facts=source_facts,
    )
    source_record = _require_object(
        receipt_pre["source"],
        context="receipt source",
    )
    package_snapshot, payloads = _validate_package(
        package_root,
        receipt_source=source_record,
    )
    receipt, receipt_sha256, receipt_output = _validate_receipt(
        resolved_run,
        bindings=bindings,
        source_facts=source_facts,
        package_snapshot=package_snapshot,
    )
    del receipt
    output_before = snapshotter(compile_root)
    output_state = _compare_output_to_receipt(output_before, receipt_output)
    compiler_facts = _audit_compiler_facts(compile_root, output_before)

    if after_first_snapshot is not None:
        after_first_snapshot()
    output_after = snapshotter(compile_root)
    run_after = snapshotter(resolved_run)
    if output_after != output_before or run_after != run_before:
        raise AuditPathError("compile tree mutated during independent audit")

    return _AuthorizationRecord(
        run_root=resolved_run,
        source_package_root=package_root,
        compile_root=compile_root,
        receipt_sha256=receipt_sha256,
        compile_snapshot=output_after,
        compiler_output_state=output_state,
        frozen_binary_payloads=payloads,
        compiler_facts=compiler_facts,
        git_head=bindings.git.head,
        sdk_sif=bindings.sdk_sif,
        cslc=bindings.cslc,
        cs_python=bindings.cs_python,
        auditor_module=bindings.auditor_module,
        runtime_module=bindings.runtime_module,
    )


def _run_git(
    repo_root: Path,
    argv: tuple[str, ...],
) -> bytes:
    try:
        result = subprocess.run(
            ("git", "-C", os.fspath(repo_root), *argv),
            check=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
            shell=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise IdentityAuditError("bounded Git identity probe failed") from error
    if result.returncode != 0 or len(result.stdout) > 1_000_000:
        raise IdentityAuditError("Git identity probe was not successful")
    return result.stdout


def _production_git_identity(repo_root: Path) -> _GitIdentity:
    top = _run_git(repo_root, ("rev-parse", "--show-toplevel"))
    try:
        observed_root = Path(top.decode("utf-8").strip()).resolve(strict=True)
    except (UnicodeDecodeError, OSError) as error:
        raise IdentityAuditError("Git top-level output is invalid") from error
    if observed_root != repo_root:
        raise IdentityAuditError("auditor is not inside the expected Git root")
    head_bytes = _run_git(repo_root, ("rev-parse", "--verify", "HEAD^{commit}"))
    try:
        head = head_bytes.decode("ascii").strip()
    except UnicodeDecodeError as error:
        raise IdentityAuditError("Git HEAD is not ASCII") from error
    if _HEX_GIT.fullmatch(head) is None:
        raise IdentityAuditError("repository has no real immutable Git HEAD")
    bound_paths = tuple(sorted(FROZEN_SOURCE_SHA256)) + (
        "experiments/016_generic_csl_backend/audit_compile.py",
        "experiments/016_generic_csl_backend/compile_development.py",
        "experiments/016_generic_csl_backend/runtime_untimed.py",
    )
    status = _run_git(
        repo_root,
        (
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
            "--",
            *bound_paths,
        ),
    )
    if status:
        raise IdentityAuditError(
            "Git-bound auditor/runtime/source closure is dirty or untracked"
        )
    return _GitIdentity(repository_root=repo_root, head=head)


def _exact_file_identity(
    path: Path,
    *,
    parent: Path,
    expected_size: int | None = None,
    expected_sha256: str | None = None,
) -> FileIdentity:
    identity, _ = _observe_regular_file(
        path,
        parent=parent,
        max_bytes=MAX_TREE_BYTES * 2,
    )
    if expected_size is not None and identity.size_bytes != expected_size:
        raise IdentityAuditError(f"file size differs: {path}")
    if expected_sha256 is not None and identity.sha256 != expected_sha256:
        raise IdentityAuditError(f"file digest differs: {path}")
    return identity


def _production_bindings() -> _AuditBindings:
    if os.name != "posix" or not sys.platform.startswith("linux"):
        raise IdentityAuditError(
            "production compile audit requires Linux/POSIX containment"
        )
    auditor_path = Path(__file__).resolve(strict=True)
    repo_root = auditor_path.parents[2]
    git = _production_git_identity(repo_root)
    sdk_root = _safe_directory(SDK_DIRECTORY)
    sif_candidates = tuple(sorted(sdk_root.glob("*.sif")))
    expected_sif = sdk_root / SDK_SIF_NAME
    if sif_candidates != (expected_sif,):
        raise IdentityAuditError("SDK directory does not contain one exact SIF")
    sdk_sif = _exact_file_identity(
        expected_sif,
        parent=sdk_root,
        expected_size=SDK_SIF_SIZE_BYTES,
        expected_sha256=SDK_SIF_SHA256,
    )
    cslc = _exact_file_identity(
        sdk_root / "cslc",
        parent=sdk_root,
        expected_size=CSLC_SIZE_BYTES,
        expected_sha256=CSLC_SHA256,
    )
    cs_python = _exact_file_identity(
        sdk_root / "cs_python",
        parent=sdk_root,
        expected_size=CS_PYTHON_SIZE_BYTES,
        expected_sha256=CS_PYTHON_SHA256,
    )
    auditor_module = _exact_file_identity(
        auditor_path,
        parent=repo_root,
    )
    runtime_module = _exact_file_identity(
        auditor_path.with_name("runtime_untimed.py"),
        parent=repo_root,
    )
    return _AuditBindings(
        git=git,
        sdk_sif=sdk_sif,
        cslc=cslc,
        version_probe=None,
        version_probe_arguments=EXPECTED_VERSION_PROBE_ARGUMENTS,
        version_probe_internal_path=CSLC_DRIVER_INTERNAL_PATH,
        cs_python=cs_python,
        auditor_module=auditor_module,
        runtime_module=runtime_module,
        expected_version_stdout=EXPECTED_CSLC_VERSION_STDOUT,
    )


def _issue_authorization(
    record: _AuthorizationRecord,
) -> CompileAuditAuthorization:
    capability = object.__new__(CompileAuditAuthorization)
    with _CAPABILITY_LOCK:
        _AUTHORIZATIONS[capability] = record
    return capability


def _live_authorization(
    capability: CompileAuditAuthorization,
) -> _AuthorizationRecord:
    if type(capability) is not CompileAuditAuthorization:
        raise AuthorizationError("compile authorization has wrong exact type")
    with _CAPABILITY_LOCK:
        record = _AUTHORIZATIONS.get(capability)
    if record is None:
        raise AuthorizationError(
            "compile authorization is forged, stale, or already consumed"
        )
    return record


def _live_consumed(
    consumed: ConsumedCompileAuthorization,
) -> _ConsumedRecord:
    if type(consumed) is not ConsumedCompileAuthorization:
        raise AuthorizationError("consumed authorization has wrong exact type")
    with _CAPABILITY_LOCK:
        record = _CONSUMED.get(consumed)
    if record is None:
        raise AuthorizationError(
            "consumed authorization is forged or already post-audited"
        )
    return record


def audit_compile_tree(run_root: str | Path) -> CompileAuditAuthorization:
    """Independently audit one retained compile run and issue one-shot authority.

    This production entrypoint accepts no caller-declared SDK/compiler facts
    and no bypass flag.  It fails until the repository has a real, clean Git
    HEAD containing the auditor, runtime, and frozen source closure.
    """

    if not PRODUCTION_AUTHORIZATION_READY:
        raise IdentityAuditError(_PRODUCTION_AUTHORIZATION_PENDING)
    bindings = _production_bindings()
    record = _audit_compile_tree_with_bindings(
        Path(run_root),
        bindings=bindings,
    )
    return _issue_authorization(record)


def require_compile_authorization(
    authorization: CompileAuditAuthorization,
    *,
    compile_root: str | Path,
) -> CompileAuditAuthorization:
    """Validate live authority without consuming or replacing it.

    This compatibility check is not permission to construct or use
    an SDK runtime.  Such use must still call the atomic one-shot
    ``consume_compile_authorization`` boundary.
    """

    if type(authorization) is not CompileAuditAuthorization:
        raise AuthorizationError(
            "compile authorization has wrong exact type"
        )
    with _CAPABILITY_LOCK:
        record = _AUTHORIZATIONS.get(authorization)
    if record is None:
        raise AuthorizationError(
            "compile authorization is forged, stale, or consumed"
        )
    requested = _safe_directory(Path(compile_root))
    if requested != record.compile_root:
        raise AuthorizationError(
            "compile root does not match authorization"
        )
    current = _inventory_tree(record.compile_root)
    if current != record.compile_snapshot:
        raise AuthorizationError(
            "compile tree changed after authorization"
        )
    with _CAPABILITY_LOCK:
        if _AUTHORIZATIONS.get(authorization) is not record:
            raise AuthorizationError(
                "compile authorization became stale during check"
            )
    return authorization


def consume_compile_authorization(
    authorization: CompileAuditAuthorization,
    *,
    compile_root: str | Path,
    purpose: AuthorizationPurpose,
) -> ConsumedCompileAuthorization:
    """Atomically rehash and irrevocably consume authority before SDK use."""

    if type(authorization) is not CompileAuditAuthorization:
        raise AuthorizationError("compile authorization has wrong exact type")
    if type(purpose) is not AuthorizationPurpose:
        raise AuthorizationError("authorization purpose must be exact enum")
    with _CAPABILITY_LOCK:
        record = _AUTHORIZATIONS.pop(authorization, None)
    if record is None:
        raise AuthorizationError(
            "compile authorization is forged, stale, or already consumed"
        )
    requested = _safe_directory(Path(compile_root))
    if requested != record.compile_root:
        raise AuthorizationError("compile root does not match authorization")

    # The capability stays consumed even if this re-inventory fails.
    current = _inventory_tree(record.compile_root)
    if current != record.compile_snapshot:
        raise AuthorizationError("compile tree changed before consumption")
    if record.compiler_output_state == "pristine":
        if purpose is not AuthorizationPurpose.INITIAL_MATERIALIZATION:
            raise AuthorizationError(
                "pristine compile tree may only authorize initial materialization"
            )
        allow_materialization_delta = True
    elif record.compiler_output_state == "materialized":
        if purpose is AuthorizationPurpose.INITIAL_MATERIALIZATION:
            raise AuthorizationError(
                "materialized tree cannot authorize initial materialization"
            )
        allow_materialization_delta = False
    else:
        raise AuthorizationError("authorization has unknown compiler state")
    consumed_record = _ConsumedRecord(
        authorization=record,
        purpose=purpose,
        before=current,
        allow_materialization_delta=allow_materialization_delta,
    )
    consumed = object.__new__(ConsumedCompileAuthorization)
    with _CAPABILITY_LOCK:
        _CONSUMED[consumed] = consumed_record
    return consumed


def audit_post_consumption_tree(
    consumed: ConsumedCompileAuthorization,
    *,
    compile_root: str | Path,
) -> PostConsumptionTreeEvidence:
    """Consume the post ticket and verify the exact allowed tree transition.

    This returns evidence only.  The caller must invoke ``audit_compile_tree``
    explicitly again to obtain any further authorization.
    """

    if type(consumed) is not ConsumedCompileAuthorization:
        raise AuthorizationError("consumed authorization has wrong exact type")
    with _CAPABILITY_LOCK:
        record = _CONSUMED.pop(consumed, None)
    if record is None:
        raise AuthorizationError(
            "consumed authorization is forged or already post-audited"
        )
    requested = _safe_directory(Path(compile_root))
    if requested != record.authorization.compile_root:
        raise AuthorizationError("post-audit compile root differs")
    after = _inventory_tree(requested)
    before = record.before
    before_files = {item.relative_path: item for item in before.files}
    after_files = {item.relative_path: item for item in after.files}
    added_names = set(after_files) - set(before_files)
    removed_names = set(before_files) - set(after_files)
    changed_names = {
        name
        for name in set(before_files) & set(after_files)
        if before_files[name] != after_files[name]
    }
    before_directories = frozenset(before.directories)
    after_directories = frozenset(after.directories)
    if record.allow_materialization_delta:
        if (
            added_names != RUNTIME_GENERATED_PATHS
            or removed_names
            or changed_names
            or before_directories != _PRISTINE_COMPILE_DIRECTORIES
            or after_directories
            != _MATERIALIZED_COMPILE_DIRECTORIES
        ):
            raise AuthorizationError(
                "runtime materialization tree delta differs"
            )
        added = tuple(after_files[name] for name in sorted(added_names))
        unchanged = False
    else:
        if after != before:
            raise AuthorizationError("compile tree changed during authorized use")
        added = ()
        unchanged = True
    return PostConsumptionTreeEvidence(
        purpose=record.purpose,
        compile_root=requested,
        before_tree_sha256=before.complete_tree_sha256,
        after_tree_sha256=after.complete_tree_sha256,
        added_files=added,
        unchanged=unchanged,
    )


__all__ = [
    "AuthorizationError",
    "AuthorizationPurpose",
    "CompileAuditAuthorization",
    "CompileAuditError",
    "CompilerFactAuditError",
    "CompilerFacts",
    "ConsumedCompileAuthorization",
    "FileFact",
    "FrozenBinaryPayload",
    "IdentityAuditError",
    "PostConsumptionTreeEvidence",
    "PRODUCTION_AUTHORIZATION_READY",
    "ReceiptAuditError",
    "audit_compile_tree",
    "audit_post_consumption_tree",
    "consume_compile_authorization",
    "require_compile_authorization",
]
