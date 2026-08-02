"""Single-use, untimed Experiment016 SDK transaction adapters.

This module deliberately has no Cerebras SDK import.  A caller must provide
the SDK bindings and a call gate explicitly, and must opt in with
``enabled=True``.  The call gate is an instrumentation boundary, not a claim
that Python can cancel a stuck native call: production use requires a fresh
subprocess/process group with an external timeout and kill boundary.

Both public transactions consume a genuine in-process compile-audit
authorization before constructing a runtime.  The authorization and
transaction must be created and consumed inside the same fresh child process.
The capability cannot cross a process boundary, be serialized, recreated, or
reused for a second runtime construction.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path, PurePosixPath
import stat
from typing import Callable, Literal, Protocol, TypeVar

import numpy as np

from . import audit_compile
from .emit_line_image import (
    ARENA_WORD_CAPACITY,
    PROGRAM_WORD_CAPACITY,
    STATUS_WORD_CAPACITY,
    TRACE_WORD_CAPACITY,
)


MESH_WIDTH = 3
MESH_HEIGHT = 1
MAX_RUNTIME_ARTIFACT_BYTES = 64 * 1024 * 1024
RUNTIME_ARTIFACT_PATHS = (
    "sim.log",
    "sim_stats.json",
    "simconfig.json",
)
GENERATED_SUPPORT_PATHS = (
    "generated/MEMCPY_XY_ROUTES.elf",
    "generated/coord.elf",
    "generated/default.elf",
)
RESOLVED_SYMBOLS = ("program", "arena", "status", "trace")
ENTRYPOINTS = ("reset_and_validate", "run_program")


class RuntimeUntimedError(RuntimeError):
    """Base class for a fail-closed Experiment016 runtime error."""


class RuntimeDisabledError(RuntimeUntimedError):
    """A runtime transaction was not explicitly enabled."""


class RuntimeDependencyError(RuntimeUntimedError):
    """Injected SDK bindings or the call gate violate their contract."""


class RuntimeDirectoryError(RuntimeUntimedError):
    """The isolated runtime directory is unsafe or has unexpected contents."""


class FrozenBinaryError(RuntimeUntimedError):
    """An authenticated emitted binary is absent, malformed, or changed."""


class ReadbackMismatchError(RuntimeUntimedError):
    """A device readback differs from its frozen emitted binary."""


class RuntimeCallError(RuntimeUntimedError):
    """A gated runtime operation was skipped or invoked more than once."""


_T = TypeVar("_T")


class CallGate(Protocol):
    """Required per-call boundary supplied by a fresh-process wrapper."""

    def __call__(
        self,
        stage: str,
        operation: Callable[[], _T],
    ) -> _T:
        """Execute *operation* exactly once or raise."""


class RuntimeHandle(Protocol):
    """Minimal SDK 2.10 surface used by the transaction."""

    def get_id(self, name: str) -> object:
        """Resolve one audited RPC symbol."""

    def load(self) -> object:
        """Load the compiled image."""

    def run(self) -> object:
        """Start the loaded image."""

    def stop(self) -> object:
        """Stop the runtime."""

    def launch(
        self,
        entrypoint: str,
        *,
        nonblock: bool,
    ) -> object:
        """Launch one blocking audited entrypoint."""

    def memcpy_h2d(
        self,
        symbol: object,
        data: np.ndarray,
        x: int,
        y: int,
        width: int,
        height: int,
        local_words: int,
        *,
        streaming: bool,
        data_type: object,
        order: object,
        nonblock: bool,
    ) -> object:
        """Copy one exact uint32 rectangle to device memory."""

    def memcpy_d2h(
        self,
        data: np.ndarray,
        symbol: object,
        x: int,
        y: int,
        width: int,
        height: int,
        local_words: int,
        *,
        streaming: bool,
        data_type: object,
        order: object,
        nonblock: bool,
    ) -> object:
        """Copy one exact uint32 rectangle from device memory."""


class RuntimeFactory(Protocol):
    """Injected constructor compatible with ``SdkRuntime``."""

    def __call__(
        self,
        compile_path: str,
        *,
        cmaddr: None,
        suppress_simfab_trace: bool,
    ) -> RuntimeHandle:
        """Construct a simulator runtime for *compile_path*."""


@dataclass(frozen=True, slots=True)
class SdkBindings:
    """Only the three SDK objects the untimed transaction may consume."""

    runtime_factory: RuntimeFactory
    memcpy_32bit: object
    col_major: object

    def __post_init__(self) -> None:
        if not callable(self.runtime_factory):
            raise TypeError("runtime_factory must be callable")


@dataclass(frozen=True, slots=True)
class FileEvidence:
    """Content identity for one isolated runtime output."""

    path: str
    size_bytes: int
    sha256: str


@dataclass(frozen=True, slots=True)
class ReadbackEvidence:
    """Content identity for one exact readback comparison."""

    phase: str
    symbol: str
    word_count: int
    sha256: str


@dataclass(frozen=True, slots=True)
class UntimedTransactionEvidence:
    """Development-adapter readback record; never simulator evidence."""

    status: str
    compile_root: Path
    compile_tree_sha256_before: str
    readbacks: tuple[ReadbackEvidence, ...]
    runtime_artifacts: tuple[FileEvidence, ...]
    post_tree_evidence: audit_compile.PostConsumptionTreeEvidence
    execution_evidence_eligible: bool = False
    timing_eligible: bool = False


@dataclass(frozen=True, slots=True)
class MaterializationEvidence:
    """Development-adapter materialization record; never simulator evidence."""

    status: str
    pass_name: Literal["initial", "verify"]
    compile_root: Path
    compile_tree_sha256_before: str
    runtime_artifacts: tuple[FileEvidence, ...]
    post_tree_evidence: audit_compile.PostConsumptionTreeEvidence
    execution_evidence_eligible: bool = False
    timing_eligible: bool = False


@dataclass(frozen=True, slots=True)
class _FrozenPayloadSpec:
    key: str
    filename: str
    local_words: int


_FROZEN_PAYLOAD_SPECS = (
    _FrozenPayloadSpec("program", "program.bin", PROGRAM_WORD_CAPACITY),
    _FrozenPayloadSpec(
        "arena_initial",
        "arena-initial.bin",
        ARENA_WORD_CAPACITY,
    ),
    _FrozenPayloadSpec(
        "status_validation",
        "status-validation-expected.bin",
        STATUS_WORD_CAPACITY,
    ),
    _FrozenPayloadSpec(
        "arena_final",
        "arena-final-expected.bin",
        ARENA_WORD_CAPACITY,
    ),
    _FrozenPayloadSpec(
        "status_final",
        "status-final-expected.bin",
        STATUS_WORD_CAPACITY,
    ),
    _FrozenPayloadSpec(
        "trace_final",
        "trace-final-expected.bin",
        TRACE_WORD_CAPACITY,
    ),
)
FROZEN_BINARY_PATHS = tuple(
    f"images/rank-{rank}/{spec.filename}"
    for rank in range(MESH_WIDTH)
    for spec in _FROZEN_PAYLOAD_SPECS
)


def _is_reparse(info: os.stat_result) -> bool:
    attributes = getattr(info, "st_file_attributes", 0)
    marker = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(attributes & marker)


def _identity(info: os.stat_result) -> tuple[int, int, int, int]:
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_size),
        int(info.st_mtime_ns),
    )


def _require_runtime_dir(runtime_dir: str | Path) -> Path:
    candidate = Path(runtime_dir)
    try:
        info = candidate.lstat()
    except FileNotFoundError as error:
        raise RuntimeDirectoryError("runtime directory does not exist") from error
    if (
        stat.S_ISLNK(info.st_mode)
        or _is_reparse(info)
        or not stat.S_ISDIR(info.st_mode)
    ):
        raise RuntimeDirectoryError(
            "runtime directory must be a non-link directory"
        )
    resolved = candidate.resolve(strict=True)
    if any(resolved.iterdir()):
        raise RuntimeDirectoryError("runtime directory must be empty")
    return resolved


def _require_regular_parent_chain(root: Path, relative: str) -> Path:
    pure = PurePosixPath(relative)
    if (
        pure.is_absolute()
        or not pure.parts
        or any(part in {"", ".", ".."} for part in pure.parts)
    ):
        raise FrozenBinaryError(f"unsafe frozen binary path: {relative!r}")
    current = root
    for part in pure.parts[:-1]:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError as error:
            raise FrozenBinaryError(
                f"frozen binary parent is missing: {relative}"
            ) from error
        if (
            stat.S_ISLNK(info.st_mode)
            or _is_reparse(info)
            or not stat.S_ISDIR(info.st_mode)
        ):
            raise FrozenBinaryError(
                f"unsafe frozen binary parent: {relative}"
            )
    return current / pure.name


def _read_exact_regular_file(
    path: Path,
    *,
    expected_size: int,
) -> bytes:
    try:
        before = path.lstat()
    except FileNotFoundError as error:
        raise FrozenBinaryError(f"frozen binary is missing: {path}") from error
    if (
        stat.S_ISLNK(before.st_mode)
        or _is_reparse(before)
        or not stat.S_ISREG(before.st_mode)
        or before.st_size != expected_size
    ):
        raise FrozenBinaryError(
            f"frozen binary is not an exact regular payload: {path}"
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise FrozenBinaryError(f"cannot open frozen binary: {path}") from error
    payload = bytearray()
    try:
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or _identity(opened) != _identity(before)
        ):
            raise FrozenBinaryError(
                f"frozen binary identity changed before read: {path}"
            )
        while len(payload) < expected_size:
            chunk = os.read(descriptor, expected_size - len(payload))
            if not chunk:
                raise FrozenBinaryError(
                    f"frozen binary ended before its declared size: {path}"
                )
            payload.extend(chunk)
        if os.read(descriptor, 1):
            raise FrozenBinaryError(f"frozen binary grew while read: {path}")
        opened_after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after = path.lstat()
    except FileNotFoundError as error:
        raise FrozenBinaryError(
            f"frozen binary disappeared while read: {path}"
        ) from error
    if (
        _identity(before) != _identity(opened_after)
        or _identity(before) != _identity(after)
    ):
        raise FrozenBinaryError(f"frozen binary changed while read: {path}")
    return bytes(payload)


def _preflight_authorization(
    authorization: audit_compile.CompileAuditAuthorization,
) -> tuple[Path, audit_compile.CompileAuditAuthorization]:
    if type(authorization) is not audit_compile.CompileAuditAuthorization:
        raise RuntimeDependencyError(
            "an exact live CompileAuditAuthorization is required"
        )
    try:
        compile_root = Path(authorization.compile_root)
    except (AttributeError, TypeError) as error:
        raise RuntimeDependencyError(
            "compile authorization has no valid compile root"
        ) from error
    validated = audit_compile.require_compile_authorization(
        authorization,
        compile_root=compile_root,
    )
    if validated is not authorization:
        raise RuntimeDependencyError(
            "compile authorization verifier changed object identity"
        )
    return compile_root, validated


def _load_frozen_payloads(
    authorization: audit_compile.CompileAuditAuthorization,
    *,
    compile_root: Path,
) -> dict[str, np.ndarray]:
    source_root = Path(authorization.source_package_root)
    if source_root != compile_root.parent:
        raise FrozenBinaryError(
            "authorized source-package root is not the compile-root parent"
        )
    try:
        source_info = source_root.lstat()
    except FileNotFoundError as error:
        raise FrozenBinaryError(
            "authorized source-package root is missing"
        ) from error
    if (
        stat.S_ISLNK(source_info.st_mode)
        or _is_reparse(source_info)
        or not stat.S_ISDIR(source_info.st_mode)
        or source_root.resolve(strict=True) != source_root
    ):
        raise FrozenBinaryError(
            "authorized source-package root is not a safe resolved directory"
        )
    expected_paths = set(FROZEN_BINARY_PATHS)
    records: dict[str, audit_compile.FrozenBinaryPayload] = {}
    for record in authorization.frozen_binary_payloads:
        if type(record) is not audit_compile.FrozenBinaryPayload:
            raise FrozenBinaryError(
                "authorized frozen binary has wrong exact type"
            )
        if record.relative_path in records:
            raise FrozenBinaryError(
                f"duplicate authorized frozen binary: {record.relative_path}"
            )
        records[record.relative_path] = record
    if set(records) != expected_paths:
        raise FrozenBinaryError(
            "authorized frozen binary inventory differs from the runtime ABI"
        )

    per_key: dict[str, list[np.ndarray]] = {
        spec.key: [] for spec in _FROZEN_PAYLOAD_SPECS
    }
    for rank in range(MESH_WIDTH):
        for spec in _FROZEN_PAYLOAD_SPECS:
            relative = f"images/rank-{rank}/{spec.filename}"
            path = _require_regular_parent_chain(source_root, relative)
            record = records[relative]
            authorized_path = Path(record.path)
            if not authorized_path.is_absolute() or authorized_path != path:
                raise FrozenBinaryError(
                    f"authorized rooted binary path differs: {relative}"
                )
            if record.size_bytes != spec.local_words * 4:
                raise FrozenBinaryError(
                    f"authorized frozen binary size differs: {relative}"
                )
            payload = _read_exact_regular_file(
                path,
                expected_size=spec.local_words * 4,
            )
            observed_digest = hashlib.sha256(payload).hexdigest()
            if observed_digest != record.sha256:
                raise FrozenBinaryError(
                    f"frozen binary digest differs: {relative}"
                )
            words = np.frombuffer(payload, dtype="<u4").astype(
                np.uint32,
                copy=True,
            )
            if words.shape != (spec.local_words,):
                raise FrozenBinaryError(
                    f"frozen binary word shape differs: {relative}"
                )
            per_key[spec.key].append(words)

    flattened: dict[str, np.ndarray] = {}
    for spec in _FROZEN_PAYLOAD_SPECS:
        ranks = per_key[spec.key]
        if len(ranks) != MESH_WIDTH:
            raise FrozenBinaryError(
                f"frozen rank count differs for {spec.key}"
            )
        flat = np.stack(ranks, axis=0).T.reshape(-1)
        flat = np.ascontiguousarray(flat, dtype=np.uint32)
        if flat.shape != (MESH_WIDTH * spec.local_words,):
            raise FrozenBinaryError(
                f"frozen rectangle shape differs for {spec.key}"
            )
        flattened[spec.key] = flat
    return flattened


def _gated_call(
    gate: CallGate,
    stage: str,
    operation: Callable[[], _T],
) -> _T:
    calls = 0

    def invoke_once() -> _T:
        nonlocal calls
        calls += 1
        if calls != 1:
            raise RuntimeCallError(
                f"call gate invoked {stage!r} more than once"
            )
        return operation()

    result = gate(stage, invoke_once)
    if calls != 1:
        raise RuntimeCallError(
            f"call gate did not invoke {stage!r} exactly once"
        )
    return result


def _copy_h2d(
    runner: RuntimeHandle,
    symbol: object,
    words: np.ndarray,
    *,
    local_words: int,
    bindings: SdkBindings,
    gate: CallGate,
    stage: str,
) -> None:
    baseline = np.array(words, dtype=np.uint32, order="C", copy=True)
    exact = baseline.copy()
    if exact.shape != (MESH_WIDTH * MESH_HEIGHT * local_words,):
        raise RuntimeDependencyError(f"invalid H2D shape at {stage}")

    def operation() -> object:
        return runner.memcpy_h2d(
            symbol,
            exact,
            0,
            0,
            MESH_WIDTH,
            MESH_HEIGHT,
            local_words,
            streaming=False,
            data_type=bindings.memcpy_32bit,
            order=bindings.col_major,
            nonblock=False,
        )

    _gated_call(gate, stage, operation)
    if (
        exact.dtype != np.dtype(np.uint32)
        or exact.shape != baseline.shape
        or not np.array_equal(exact, baseline)
    ):
        raise RuntimeDependencyError(f"SDK mutated H2D input at {stage}")


def _copy_d2h_exact(
    runner: RuntimeHandle,
    symbol: object,
    expected: np.ndarray,
    *,
    phase: str,
    symbol_name: str,
    local_words: int,
    bindings: SdkBindings,
    gate: CallGate,
    ordinal: int,
) -> ReadbackEvidence:
    observed = np.zeros(
        MESH_WIDTH * MESH_HEIGHT * local_words,
        dtype=np.uint32,
    )
    stage = f"d2h:{ordinal}:{phase}:{symbol_name}"

    def operation() -> object:
        return runner.memcpy_d2h(
            observed,
            symbol,
            0,
            0,
            MESH_WIDTH,
            MESH_HEIGHT,
            local_words,
            streaming=False,
            data_type=bindings.memcpy_32bit,
            order=bindings.col_major,
            nonblock=False,
        )

    _gated_call(gate, stage, operation)
    exact = np.ascontiguousarray(expected, dtype=np.uint32)
    if (
        observed.dtype != np.dtype(np.uint32)
        or observed.shape != exact.shape
        or not np.array_equal(observed, exact)
    ):
        mismatch = np.flatnonzero(observed != exact)
        first = int(mismatch[0]) if mismatch.size else None
        raise ReadbackMismatchError(
            f"{phase} {symbol_name} exact readback differs"
            + (f" at flat word {first}" if first is not None else "")
        )
    return ReadbackEvidence(
        phase=phase,
        symbol=symbol_name,
        word_count=int(observed.size),
        sha256=hashlib.sha256(
            observed.astype("<u4", copy=False).tobytes()
        ).hexdigest(),
    )


def _launch(
    runner: RuntimeHandle,
    entrypoint: str,
    *,
    gate: CallGate,
) -> None:
    if entrypoint not in ENTRYPOINTS:
        raise RuntimeDependencyError(f"unknown entrypoint: {entrypoint}")
    _gated_call(
        gate,
        f"launch:{entrypoint}",
        lambda: runner.launch(entrypoint, nonblock=False),
    )


def _read_runtime_artifact(path: Path) -> bytes:
    try:
        before = path.lstat()
    except FileNotFoundError as error:
        raise RuntimeDirectoryError(
            f"runtime output is missing: {path.name}"
        ) from error
    if (
        stat.S_ISLNK(before.st_mode)
        or _is_reparse(before)
        or not stat.S_ISREG(before.st_mode)
    ):
        raise RuntimeDirectoryError(
            f"runtime output is not regular: {path.name}"
        )
    if before.st_size > MAX_RUNTIME_ARTIFACT_BYTES:
        raise RuntimeDirectoryError(
            f"runtime output exceeds byte bound: {path.name}"
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise RuntimeDirectoryError(
            f"cannot open runtime output: {path.name}"
        ) from error
    payload = bytearray()
    try:
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or _identity(opened) != _identity(before)
        ):
            raise RuntimeDirectoryError(
                f"runtime output changed before read: {path.name}"
            )
        while len(payload) < before.st_size:
            chunk = os.read(descriptor, before.st_size - len(payload))
            if not chunk:
                raise RuntimeDirectoryError(
                    f"runtime output ended early: {path.name}"
                )
            payload.extend(chunk)
        if os.read(descriptor, 1):
            raise RuntimeDirectoryError(
                f"runtime output grew while read: {path.name}"
            )
        opened_after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after = path.lstat()
    except FileNotFoundError as error:
        raise RuntimeDirectoryError(
            f"runtime output disappeared: {path.name}"
        ) from error
    if (
        _identity(before) != _identity(opened_after)
        or _identity(before) != _identity(after)
    ):
        raise RuntimeDirectoryError(
            f"runtime output changed while read: {path.name}"
        )
    return bytes(payload)


def _runtime_artifacts(runtime_dir: Path) -> tuple[FileEvidence, ...]:
    expected = set(RUNTIME_ARTIFACT_PATHS)
    observed: set[str] = set()
    for index, path in enumerate(runtime_dir.iterdir()):
        if index >= len(expected) + 1:
            raise RuntimeDirectoryError("runtime output has too many entries")
        observed.add(path.name)
    if observed != expected:
        raise RuntimeDirectoryError(
            "runtime output inventory differs: "
            f"{sorted(observed)} != {sorted(expected)}"
        )
    evidence: list[FileEvidence] = []
    for relative in RUNTIME_ARTIFACT_PATHS:
        path = runtime_dir / relative
        payload = _read_runtime_artifact(path)
        evidence.append(
            FileEvidence(
                path=relative,
                size_bytes=len(payload),
                sha256=hashlib.sha256(payload).hexdigest(),
            )
        )
    return tuple(evidence)


def _raise_failures(failures: list[BaseException]) -> None:
    if not failures:
        return
    if len(failures) == 1:
        raise failures[0]
    if all(isinstance(error, Exception) for error in failures):
        raise ExceptionGroup(
            "untimed runtime transaction and finalization failed",
            [error for error in failures if isinstance(error, Exception)],
        )
    raise BaseExceptionGroup(
        "untimed runtime transaction and finalization failed",
        failures,
    )


def _require_enabled_dependencies(
    *,
    enabled: bool,
    bindings: SdkBindings | None,
    call_gate: CallGate | None,
) -> tuple[SdkBindings, CallGate]:
    if enabled is not True:
        raise RuntimeDisabledError(
            "Experiment016 runtime is disabled unless enabled=True"
        )
    if bindings is None:
        raise RuntimeDependencyError("explicit SDK bindings are required")
    if call_gate is None or not callable(call_gate):
        raise RuntimeDependencyError("an explicit callable call gate is required")
    return bindings, call_gate


def _audited_symbol_ids(
    authorization: audit_compile.CompileAuditAuthorization,
) -> dict[str, int]:
    expected: dict[str, int] = {}
    for fact in authorization.compiler_facts.rpc_symbols:
        if fact.name not in RESOLVED_SYMBOLS:
            continue
        if fact.name in expected:
            raise RuntimeDependencyError(
                f"duplicate audited RPC symbol: {fact.name}"
            )
        if type(fact.symbol_id) is not int or fact.symbol_id < 0:
            raise RuntimeDependencyError(
                f"invalid audited RPC ID: {fact.name}"
            )
        expected[fact.name] = fact.symbol_id
    if set(expected) != set(RESOLVED_SYMBOLS):
        raise RuntimeDependencyError(
            "audited runtime symbol inventory differs"
        )
    return expected


def _construct_runtime(
    bindings: SdkBindings,
    compile_root: Path,
    gate: CallGate,
    capture: list[RuntimeHandle],
) -> RuntimeHandle:
    def operation() -> RuntimeHandle:
        if capture:
            raise RuntimeCallError(
                "runtime constructor invoked more than once"
            )
        candidate = bindings.runtime_factory(
            str(compile_root),
            cmaddr=None,
            suppress_simfab_trace=True,
        )
        if candidate is None:
            raise RuntimeDependencyError(
                "runtime factory returned no handle"
            )
        capture.append(candidate)
        return candidate

    returned = _gated_call(gate, "construct", operation)
    if len(capture) != 1 or returned is not capture[0]:
        raise RuntimeDependencyError(
            "call gate substituted the runtime handle"
        )
    return capture[0]


def _run_runtime_body(
    runner: RuntimeHandle,
    *,
    payloads: dict[str, np.ndarray],
    expected_symbol_ids: dict[str, int],
    bindings: SdkBindings,
    gate: CallGate,
) -> tuple[ReadbackEvidence, ...]:
    symbols = {
        name: _gated_call(
            gate,
            f"get-id:{name}",
            lambda name=name: runner.get_id(name),
        )
        for name in RESOLVED_SYMBOLS
    }
    for name, identifier in symbols.items():
        if (
            type(identifier) is not int
            or identifier != expected_symbol_ids[name]
        ):
            raise RuntimeDependencyError(
                f"runtime symbol ID differs: {name}"
            )

    _gated_call(gate, "load", runner.load)
    _gated_call(gate, "run", runner.run)
    _copy_h2d(
        runner,
        symbols["program"],
        payloads["program"],
        local_words=PROGRAM_WORD_CAPACITY,
        bindings=bindings,
        gate=gate,
        stage="h2d:0:upload:program",
    )
    _copy_h2d(
        runner,
        symbols["arena"],
        payloads["arena_initial"],
        local_words=ARENA_WORD_CAPACITY,
        bindings=bindings,
        gate=gate,
        stage="h2d:1:upload:arena",
    )

    readbacks: list[ReadbackEvidence] = []
    readbacks.append(
        _copy_d2h_exact(
            runner,
            symbols["program"],
            payloads["program"],
            phase="pre-validation-readback",
            symbol_name="program",
            local_words=PROGRAM_WORD_CAPACITY,
            bindings=bindings,
            gate=gate,
            ordinal=0,
        )
    )
    readbacks.append(
        _copy_d2h_exact(
            runner,
            symbols["arena"],
            payloads["arena_initial"],
            phase="pre-validation-readback",
            symbol_name="arena",
            local_words=ARENA_WORD_CAPACITY,
            bindings=bindings,
            gate=gate,
            ordinal=1,
        )
    )
    _launch(runner, "reset_and_validate", gate=gate)
    readbacks.append(
        _copy_d2h_exact(
            runner,
            symbols["status"],
            payloads["status_validation"],
            phase="post-validation-readback",
            symbol_name="status",
            local_words=STATUS_WORD_CAPACITY,
            bindings=bindings,
            gate=gate,
            ordinal=2,
        )
    )
    readbacks.append(
        _copy_d2h_exact(
            runner,
            symbols["program"],
            payloads["program"],
            phase="post-validation-readback",
            symbol_name="program",
            local_words=PROGRAM_WORD_CAPACITY,
            bindings=bindings,
            gate=gate,
            ordinal=3,
        )
    )
    readbacks.append(
        _copy_d2h_exact(
            runner,
            symbols["arena"],
            payloads["arena_initial"],
            phase="post-validation-readback",
            symbol_name="arena",
            local_words=ARENA_WORD_CAPACITY,
            bindings=bindings,
            gate=gate,
            ordinal=4,
        )
    )
    _launch(runner, "run_program", gate=gate)
    readbacks.append(
        _copy_d2h_exact(
            runner,
            symbols["arena"],
            payloads["arena_final"],
            phase="final-readback",
            symbol_name="arena",
            local_words=ARENA_WORD_CAPACITY,
            bindings=bindings,
            gate=gate,
            ordinal=5,
        )
    )
    readbacks.append(
        _copy_d2h_exact(
            runner,
            symbols["status"],
            payloads["status_final"],
            phase="final-readback",
            symbol_name="status",
            local_words=STATUS_WORD_CAPACITY,
            bindings=bindings,
            gate=gate,
            ordinal=6,
        )
    )
    readbacks.append(
        _copy_d2h_exact(
            runner,
            symbols["trace"],
            payloads["trace_final"],
            phase="final-readback",
            symbol_name="trace",
            local_words=TRACE_WORD_CAPACITY,
            bindings=bindings,
            gate=gate,
            ordinal=7,
        )
    )
    readbacks.append(
        _copy_d2h_exact(
            runner,
            symbols["program"],
            payloads["program"],
            phase="final-readback",
            symbol_name="program",
            local_words=PROGRAM_WORD_CAPACITY,
            bindings=bindings,
            gate=gate,
            ordinal=8,
        )
    )
    return tuple(readbacks)


def run_untimed_transaction(
    authorization: audit_compile.CompileAuditAuthorization,
    runtime_dir: str | Path,
    *,
    bindings: SdkBindings | None = None,
    call_gate: CallGate | None = None,
    enabled: bool = False,
) -> UntimedTransactionEvidence:
    """Exercise injected bindings; never authenticate simulator execution."""

    bindings, gate = _require_enabled_dependencies(
        enabled=enabled,
        bindings=bindings,
        call_gate=call_gate,
    )
    isolated_runtime_dir = _require_runtime_dir(runtime_dir)
    compile_root, live_authorization = _preflight_authorization(authorization)
    payloads = _load_frozen_payloads(
        live_authorization,
        compile_root=compile_root,
    )
    compile_tree_sha256_before = (
        live_authorization.compile_tree_sha256
    )
    expected_symbol_ids = _audited_symbol_ids(live_authorization)
    previous_cwd = Path.cwd()
    runner: RuntimeHandle | None = None
    constructed: list[RuntimeHandle] = []
    readbacks: tuple[ReadbackEvidence, ...] | None = None
    failures: list[BaseException] = []
    changed_directory = False
    consumed = audit_compile.consume_compile_authorization(
        live_authorization,
        compile_root=compile_root,
        purpose=audit_compile.AuthorizationPurpose.UNTIMED_EXECUTION,
    )
    try:
        os.chdir(isolated_runtime_dir)
        changed_directory = True
        runner = _construct_runtime(
            bindings,
            compile_root,
            gate,
            constructed,
        )
        readbacks = _run_runtime_body(
            runner,
            payloads=payloads,
            expected_symbol_ids=expected_symbol_ids,
            bindings=bindings,
            gate=gate,
        )
    except BaseException as error:
        failures.append(error)
    finally:
        cleanup_runner = (
            runner
            if runner is not None
            else (constructed[0] if len(constructed) == 1 else None)
        )
        if cleanup_runner is not None:
            try:
                _gated_call(gate, "stop", cleanup_runner.stop)
            except BaseException as error:
                failures.append(error)
        if changed_directory:
            try:
                os.chdir(previous_cwd)
            except BaseException as error:
                failures.append(error)

    post_tree_evidence = None
    try:
        post_tree_evidence = audit_compile.audit_post_consumption_tree(
            consumed,
            compile_root=compile_root,
        )
    except BaseException as error:
        failures.append(error)

    runtime_artifacts = None
    if not failures:
        try:
            runtime_artifacts = _runtime_artifacts(isolated_runtime_dir)
        except BaseException as error:
            failures.append(error)
    _raise_failures(failures)
    assert readbacks is not None
    assert runtime_artifacts is not None
    assert post_tree_evidence is not None
    return UntimedTransactionEvidence(
        status="injected-runtime-readback-passed",
        compile_root=compile_root,
        compile_tree_sha256_before=compile_tree_sha256_before,
        readbacks=readbacks,
        runtime_artifacts=runtime_artifacts,
        post_tree_evidence=post_tree_evidence,
    )


def materialize_runtime_support(
    authorization: audit_compile.CompileAuditAuthorization,
    runtime_dir: str | Path,
    *,
    pass_name: Literal["initial", "verify"],
    bindings: SdkBindings | None = None,
    call_gate: CallGate | None = None,
    enabled: bool = False,
) -> MaterializationEvidence:
    """Exercise an injected no-symbol/no-transfer/no-launch lifecycle.

    ``initial`` permits only the three frozen ``generated/*.elf`` additions.
    ``verify`` permits no compile-tree change.  In both cases the authorization
    is consumed and the returned value is evidence only; callers must invoke
    ``audit_compile_tree`` again before constructing any other runtime.
    """

    bindings, gate = _require_enabled_dependencies(
        enabled=enabled,
        bindings=bindings,
        call_gate=call_gate,
    )
    if pass_name not in {"initial", "verify"}:
        raise ValueError("pass_name must be 'initial' or 'verify'")
    isolated_runtime_dir = _require_runtime_dir(runtime_dir)
    compile_root, live_authorization = _preflight_authorization(authorization)
    purpose = (
        audit_compile.AuthorizationPurpose.INITIAL_MATERIALIZATION
        if pass_name == "initial"
        else audit_compile.AuthorizationPurpose.VERIFY_MATERIALIZATION
    )
    compile_tree_sha256_before = (
        live_authorization.compile_tree_sha256
    )
    previous_cwd = Path.cwd()
    runner: RuntimeHandle | None = None
    constructed: list[RuntimeHandle] = []
    failures: list[BaseException] = []
    changed_directory = False
    consumed = audit_compile.consume_compile_authorization(
        live_authorization,
        compile_root=compile_root,
        purpose=purpose,
    )
    try:
        os.chdir(isolated_runtime_dir)
        changed_directory = True
        runner = _construct_runtime(
            bindings,
            compile_root,
            gate,
            constructed,
        )
        _gated_call(gate, "load", runner.load)
        _gated_call(gate, "run", runner.run)
    except BaseException as error:
        failures.append(error)
    finally:
        cleanup_runner = (
            runner
            if runner is not None
            else (constructed[0] if len(constructed) == 1 else None)
        )
        if cleanup_runner is not None:
            try:
                _gated_call(gate, "stop", cleanup_runner.stop)
            except BaseException as error:
                failures.append(error)
        if changed_directory:
            try:
                os.chdir(previous_cwd)
            except BaseException as error:
                failures.append(error)

    post_tree_evidence = None
    try:
        post_tree_evidence = audit_compile.audit_post_consumption_tree(
            consumed,
            compile_root=compile_root,
        )
    except BaseException as error:
        failures.append(error)

    runtime_artifacts = None
    if not failures:
        try:
            runtime_artifacts = _runtime_artifacts(isolated_runtime_dir)
        except BaseException as error:
            failures.append(error)
    _raise_failures(failures)
    assert runtime_artifacts is not None
    assert post_tree_evidence is not None
    return MaterializationEvidence(
        status="injected-runtime-materialization-passed",
        pass_name=pass_name,
        compile_root=compile_root,
        compile_tree_sha256_before=compile_tree_sha256_before,
        runtime_artifacts=runtime_artifacts,
        post_tree_evidence=post_tree_evidence,
    )
