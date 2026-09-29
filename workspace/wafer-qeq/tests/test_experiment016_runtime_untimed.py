from __future__ import annotations

from dataclasses import dataclass
import hashlib
import importlib
import importlib.util
import inspect
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
import sys

import numpy as np
import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_runtime_tests",
    EXPERIMENT / "__init__.py",
    submodule_search_locations=[str(EXPERIMENT)],
)
assert SPEC is not None and SPEC.loader is not None
WQ = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = WQ
SPEC.loader.exec_module(WQ)
RUNTIME = importlib.import_module(f"{SPEC.name}.runtime_untimed")
SYMBOL_IDS = {
    "program": 11,
    "arena": 12,
    "status": 13,
    "trace": 14,
}


def _tree_files(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


@dataclass(frozen=True)
class FakeFrozenBinaryPayload:
    relative_path: str
    path: Path
    size_bytes: int
    sha256: str


@dataclass(frozen=True)
class FakeRpcSymbol:
    name: str
    symbol_id: int


@dataclass
class FakeAuthorization:
    compile_root: Path
    source_package_root: Path
    frozen_binary_payloads: tuple[FakeFrozenBinaryPayload, ...]
    compiler_facts: object
    consumed: bool = False

    @property
    def compile_tree_sha256(self) -> str:
        return _tree_digest(_tree_files(self.compile_root))


@dataclass
class FakeConsumed:
    compile_root: Path
    compile_tree_sha256: str
    before: dict[str, str]
    purpose: object
    compiler_facts: object
    post_consumed: bool = False


@dataclass(frozen=True)
class FakePostEvidence:
    added_files: tuple[str, ...]
    removed_files: tuple[str, ...]
    modified_files: tuple[str, ...]


def _tree_digest(files: dict[str, str]) -> str:
    payload = "".join(
        f"{name}\0{digest}\n" for name, digest in sorted(files.items())
    ).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def _purpose_text(purpose: object) -> str:
    return (
        str(getattr(purpose, "name", ""))
        + " "
        + str(getattr(purpose, "value", purpose))
    ).lower()


def _install_fake_audit(
    monkeypatch: pytest.MonkeyPatch,
    calls: list[tuple[object, ...]],
) -> None:
    monkeypatch.setattr(
        RUNTIME.audit_compile,
        "CompileAuditAuthorization",
        FakeAuthorization,
    )
    monkeypatch.setattr(
        RUNTIME.audit_compile,
        "FrozenBinaryPayload",
        FakeFrozenBinaryPayload,
    )

    def require(
        authorization: FakeAuthorization,
        *,
        compile_root: Path,
    ) -> FakeAuthorization:
        calls.append(("audit-require", compile_root))
        if (
            type(authorization) is not FakeAuthorization
            or authorization.consumed
            or compile_root != authorization.compile_root
        ):
            raise RuntimeError("not a live fake authorization")
        return authorization

    def consume(
        authorization: FakeAuthorization,
        *,
        compile_root: Path,
        purpose: object,
    ) -> FakeConsumed:
        calls.append(("audit-consume", purpose))
        require(authorization, compile_root=compile_root)
        authorization.consumed = True
        before = _tree_files(compile_root)
        return FakeConsumed(
            compile_root=compile_root,
            compile_tree_sha256=_tree_digest(before),
            before=before,
            purpose=purpose,
            compiler_facts=authorization.compiler_facts,
        )

    def post(
        consumed: FakeConsumed,
        *,
        compile_root: Path,
    ) -> FakePostEvidence:
        calls.append(("audit-post", consumed.purpose))
        if (
            type(consumed) is not FakeConsumed
            or consumed.post_consumed
            or compile_root != consumed.compile_root
        ):
            raise RuntimeError("not a live fake post ticket")
        consumed.post_consumed = True
        after = _tree_files(compile_root)
        added = tuple(sorted(set(after) - set(consumed.before)))
        removed = tuple(sorted(set(consumed.before) - set(after)))
        modified = tuple(
            sorted(
                name
                for name in set(after) & set(consumed.before)
                if after[name] != consumed.before[name]
            )
        )
        purpose = _purpose_text(consumed.purpose)
        if "initial" in purpose:
            if (
                set(added) != set(RUNTIME.GENERATED_SUPPORT_PATHS)
                or removed
                or modified
            ):
                raise RuntimeError("initial materialization delta differs")
        elif added or removed or modified:
            raise RuntimeError("compile tree changed")
        return FakePostEvidence(added, removed, modified)

    monkeypatch.setattr(
        RUNTIME.audit_compile,
        "require_compile_authorization",
        require,
    )
    monkeypatch.setattr(
        RUNTIME.audit_compile,
        "consume_compile_authorization",
        consume,
    )
    monkeypatch.setattr(
        RUNTIME.audit_compile,
        "audit_post_consumption_tree",
        post,
    )


def _frozen_package(
    tmp_path: Path,
) -> tuple[FakeAuthorization, dict[str, np.ndarray]]:
    source_root = tmp_path / "source-package"
    compile_root = source_root / "out"
    compile_root.mkdir(parents=True)
    records: list[FakeFrozenBinaryPayload] = []
    per_key: dict[str, list[np.ndarray]] = {
        spec.key: [] for spec in RUNTIME._FROZEN_PAYLOAD_SPECS
    }
    for rank in range(RUNTIME.MESH_WIDTH):
        for spec_index, spec in enumerate(RUNTIME._FROZEN_PAYLOAD_SPECS):
            relative = f"images/rank-{rank}/{spec.filename}"
            path = source_root / Path(relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            base = (spec_index + 1) * 100_000 + rank * 10_000
            words = np.arange(
                base,
                base + spec.local_words,
                dtype=np.uint32,
            )
            payload = words.astype("<u4", copy=False).tobytes()
            path.write_bytes(payload)
            records.append(
                FakeFrozenBinaryPayload(
                    relative_path=relative,
                    path=path,
                    size_bytes=len(payload),
                    sha256=hashlib.sha256(payload).hexdigest(),
                )
            )
            per_key[spec.key].append(words)
    flat = {
        spec.key: np.ascontiguousarray(
            np.stack(per_key[spec.key], axis=0).T.reshape(-1),
            dtype=np.uint32,
        )
        for spec in RUNTIME._FROZEN_PAYLOAD_SPECS
    }
    return (
        FakeAuthorization(
            compile_root=compile_root,
            source_package_root=source_root,
            frozen_binary_payloads=tuple(records),
            compiler_facts=SimpleNamespace(
                rpc_symbols=tuple(
                    FakeRpcSymbol(name, symbol_id)
                    for name, symbol_id in SYMBOL_IDS.items()
                )
            ),
        ),
        flat,
    )


class FakeRunner:
    def __init__(
        self,
        calls: list[tuple[object, ...]],
        expected: dict[str, np.ndarray],
        *,
        fail_load: bool = False,
        mismatch_index: int | None = None,
        generated_paths: tuple[str, ...] = (),
        extra_runtime_file: bool = False,
        mutate_h2d: bool = False,
    ) -> None:
        self.calls = calls
        self.expected = expected
        self.fail_load = fail_load
        self.mismatch_index = mismatch_index
        self.generated_paths = generated_paths
        self.extra_runtime_file = extra_runtime_file
        self.mutate_h2d = mutate_h2d
        self.readbacks = [
            expected["program"],
            expected["arena_initial"],
            expected["status_validation"],
            expected["program"],
            expected["arena_initial"],
            expected["arena_final"],
            expected["status_final"],
            expected["trace_final"],
            expected["program"],
        ]
        self.readback_index = 0

    def get_id(self, name: str) -> int:
        self.calls.append(("get-id", name))
        return SYMBOL_IDS[name]

    def load(self) -> None:
        self.calls.append(("load",))
        if self.fail_load:
            raise RuntimeError("injected load failure")
        compile_root = Path(
            next(
                call[1]
                for call in self.calls
                if call and call[0] == "construct"
            )
        )
        for relative in self.generated_paths:
            path = compile_root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(relative.encode("ascii"))

    def run(self) -> None:
        self.calls.append(("run",))
        Path("sim.log").write_bytes(b"sim-log\n")
        Path("sim_stats.json").write_bytes(b'{"stats":[]}\n')
        Path("simconfig.json").write_bytes(b'{"config":[]}\n')
        if self.extra_runtime_file:
            Path("unexpected.txt").write_bytes(b"unexpected")

    def stop(self) -> None:
        self.calls.append(("stop",))

    def launch(self, entrypoint: str, *, nonblock: bool) -> None:
        self.calls.append(("launch", entrypoint, nonblock))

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
    ) -> None:
        self.calls.append(
            (
                "h2d",
                symbol,
                data.copy(),
                (x, y, width, height, local_words),
                streaming,
                data_type,
                order,
                nonblock,
            )
        )
        if self.mutate_h2d:
            data[0] ^= np.uint32(1)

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
    ) -> None:
        self.calls.append(
            (
                "d2h",
                symbol,
                data.shape,
                data.dtype,
                (x, y, width, height, local_words),
                streaming,
                data_type,
                order,
                nonblock,
            )
        )
        expected = self.readbacks[self.readback_index].copy()
        if self.mismatch_index == self.readback_index:
            expected[0] ^= np.uint32(1)
        self.readback_index += 1
        np.copyto(data, expected)


def _bindings(
    calls: list[tuple[object, ...]],
    runner: FakeRunner,
) -> object:
    def factory(
        compile_path: str,
        *,
        cmaddr: None,
        suppress_simfab_trace: bool,
    ) -> FakeRunner:
        calls.append(
            (
                "construct",
                compile_path,
                cmaddr,
                suppress_simfab_trace,
            )
        )
        return runner

    return RUNTIME.SdkBindings(
        runtime_factory=factory,
        memcpy_32bit="MEMCPY_32BIT",
        col_major="COL_MAJOR",
    )


def _gate(
    stages: list[str],
) -> Callable[[str, Callable[[], object]], object]:
    def call(stage: str, operation: Callable[[], object]) -> object:
        stages.append(stage)
        return operation()

    return call


def _runtime_dir(tmp_path: Path, name: str = "runtime") -> Path:
    path = tmp_path / name
    path.mkdir()
    return path


def test_module_is_sdk_import_free_and_transactions_default_disabled() -> None:
    source = (EXPERIMENT / "runtime_untimed.py").read_text(encoding="utf-8")
    assert "cerebras.sdk." not in source.lower()
    assert (
        inspect.signature(RUNTIME.run_untimed_transaction)
        .parameters["enabled"]
        .default
        is False
    )
    assert (
        inspect.signature(RUNTIME.materialize_runtime_support)
        .parameters["enabled"]
        .default
        is False
    )


def test_disabled_path_touches_no_authority_runtime_or_gate(
    tmp_path: Path,
) -> None:
    def forbidden(*args: object, **kwargs: object) -> object:
        del args, kwargs
        raise AssertionError("disabled path touched a dependency")

    with pytest.raises(RUNTIME.RuntimeDisabledError):
        RUNTIME.run_untimed_transaction(
            object(),
            _runtime_dir(tmp_path),
            bindings=RUNTIME.SdkBindings(forbidden, object(), object()),
            call_gate=forbidden,
        )


def test_exact_untimed_transaction_order_shapes_and_readbacks(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    stages: list[str] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    runner = FakeRunner(calls, expected)
    evidence = RUNTIME.run_untimed_transaction(
        authorization,
        _runtime_dir(tmp_path),
        bindings=_bindings(calls, runner),
        call_gate=_gate(stages),
        enabled=True,
    )

    runtime_calls = [
        call[0]
        for call in calls
        if call[0]
        not in {"audit-require", "audit-consume", "audit-post"}
    ]
    assert runtime_calls == [
        "construct",
        "get-id",
        "get-id",
        "get-id",
        "get-id",
        "load",
        "run",
        "h2d",
        "h2d",
        "d2h",
        "d2h",
        "launch",
        "d2h",
        "d2h",
        "d2h",
        "launch",
        "d2h",
        "d2h",
        "d2h",
        "d2h",
        "stop",
    ]
    assert [call[1] for call in calls if call[0] == "get-id"] == list(
        RUNTIME.RESOLVED_SYMBOLS
    )
    assert [
        (call[1], call[2])
        for call in calls
        if call[0] == "launch"
    ] == [
        ("reset_and_validate", False),
        ("run_program", False),
    ]

    h2d = [call for call in calls if call[0] == "h2d"]
    assert [call[1] for call in h2d] == [
        SYMBOL_IDS["program"],
        SYMBOL_IDS["arena"],
    ]
    assert [call[2].shape for call in h2d] == [(192,), (24,)]
    assert all(call[2].dtype == np.dtype(np.uint32) for call in h2d)
    assert all(call[3][:4] == (0, 0, 3, 1) for call in h2d)
    assert all(call[4:] == (False, "MEMCPY_32BIT", "COL_MAJOR", False) for call in h2d)

    d2h = [call for call in calls if call[0] == "d2h"]
    assert [call[2] for call in d2h] == [
        (192,),
        (24,),
        (48,),
        (192,),
        (24,),
        (24,),
        (48,),
        (384,),
        (192,),
    ]
    assert all(call[3] == np.dtype(np.uint32) for call in d2h)
    assert all(call[4][:4] == (0, 0, 3, 1) for call in d2h)
    assert all(
        call[5:] == (False, "MEMCPY_32BIT", "COL_MAJOR", False)
        for call in d2h
    )
    assert len(evidence.readbacks) == 9
    assert evidence.status == "injected-runtime-readback-passed"
    assert evidence.execution_evidence_eligible is False
    assert evidence.timing_eligible is False
    assert [item.path for item in evidence.runtime_artifacts] == list(
        RUNTIME.RUNTIME_ARTIFACT_PATHS
    )
    assert stages[0] == "construct"
    assert stages[-1] == "stop"
    forbidden = ("timer", "cycle")
    assert not any(
        token in stage.lower() for stage in stages for token in forbidden
    )
    assert not any(
        token in field.lower()
        for field in evidence.__dataclass_fields__
        for token in forbidden
    )


@pytest.mark.parametrize("failure", ["readback", "load"])
def test_runtime_failure_still_stops_and_post_audits(
    failure: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    stages: list[str] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    runner = FakeRunner(
        calls,
        expected,
        fail_load=failure == "load",
        mismatch_index=0 if failure == "readback" else None,
    )
    expected_error = (
        RUNTIME.ReadbackMismatchError
        if failure == "readback"
        else RuntimeError
    )
    with pytest.raises(expected_error):
        RUNTIME.run_untimed_transaction(
            authorization,
            _runtime_dir(tmp_path),
            bindings=_bindings(calls, runner),
            call_gate=_gate(stages),
            enabled=True,
        )
    assert ("stop",) in calls
    assert any(call[0] == "audit-post" for call in calls)
    assert stages[-1] == "stop"


def test_frozen_binary_digest_failure_prevents_consumption_and_construction(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    first = authorization.frozen_binary_payloads[0].path
    first.write_bytes(b"\x00" * first.stat().st_size)
    runner = FakeRunner(calls, expected)
    with pytest.raises(RUNTIME.FrozenBinaryError):
        RUNTIME.run_untimed_transaction(
            authorization,
            _runtime_dir(tmp_path),
            bindings=_bindings(calls, runner),
            call_gate=_gate([]),
            enabled=True,
        )
    assert not authorization.consumed
    assert not any(call[0] == "construct" for call in calls)


def test_wrong_authorization_type_is_rejected_before_runtime(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    _, expected = _frozen_package(tmp_path)
    runner = FakeRunner(calls, expected)
    with pytest.raises(RUNTIME.RuntimeDependencyError):
        RUNTIME.run_untimed_transaction(
            SimpleNamespace(compile_root=tmp_path),
            _runtime_dir(tmp_path),
            bindings=_bindings(calls, runner),
            call_gate=_gate([]),
            enabled=True,
        )
    assert not calls


def test_invalid_audited_id_fails_before_authorization_consumption(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    authorization.compiler_facts = SimpleNamespace(
        rpc_symbols=(FakeRpcSymbol("program", -1),)
    )
    runner = FakeRunner(calls, expected)
    with pytest.raises(
        RUNTIME.RuntimeDependencyError,
        match="invalid audited RPC ID",
    ):
        RUNTIME.run_untimed_transaction(
            authorization,
            _runtime_dir(tmp_path),
            bindings=_bindings(calls, runner),
            call_gate=_gate([]),
            enabled=True,
        )
    assert not authorization.consumed
    assert not any(call[0] == "audit-consume" for call in calls)
    assert not any(call[0] == "construct" for call in calls)


def test_cwd_failure_occurs_before_authorization_consumption(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    runner = FakeRunner(calls, expected)
    real_path = RUNTIME.Path

    class FailingCwdPath:
        def __new__(cls, *parts: object) -> Path:
            del cls
            return real_path(*parts)

        @classmethod
        def cwd(cls) -> Path:
            del cls
            raise OSError("injected cwd failure")

    monkeypatch.setattr(RUNTIME, "Path", FailingCwdPath)
    with pytest.raises(OSError, match="injected cwd failure"):
        RUNTIME.run_untimed_transaction(
            authorization,
            _runtime_dir(tmp_path),
            bindings=_bindings(calls, runner),
            call_gate=_gate([]),
            enabled=True,
        )
    assert not authorization.consumed
    assert not any(call[0] == "audit-consume" for call in calls)
    assert not any(call[0] == "construct" for call in calls)


def test_postconsume_chdir_failure_still_post_audits(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    runner = FakeRunner(calls, expected)

    def fail_chdir(path: object) -> None:
        del path
        raise OSError("injected chdir failure")

    monkeypatch.setattr(RUNTIME.os, "chdir", fail_chdir)
    with pytest.raises(OSError, match="injected chdir failure"):
        RUNTIME.run_untimed_transaction(
            authorization,
            _runtime_dir(tmp_path),
            bindings=_bindings(calls, runner),
            call_gate=_gate([]),
            enabled=True,
        )
    assert authorization.consumed
    assert not any(call[0] == "construct" for call in calls)
    audit_order = [
        call[0]
        for call in calls
        if call[0] in {"audit-consume", "audit-post"}
    ]
    assert audit_order == ["audit-consume", "audit-post"]


def test_call_gate_cannot_silently_skip_constructor(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    runner = FakeRunner(calls, expected)

    def skipping_gate(
        stage: str,
        operation: Callable[[], object],
    ) -> object:
        del operation
        if stage == "construct":
            return runner
        raise AssertionError("later stage must not run")

    with pytest.raises(RUNTIME.RuntimeCallError):
        RUNTIME.run_untimed_transaction(
            authorization,
            _runtime_dir(tmp_path),
            bindings=_bindings(calls, runner),
            call_gate=skipping_gate,
            enabled=True,
        )
    assert any(call[0] == "audit-post" for call in calls)


def test_call_gate_substitution_stops_captured_runner(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    runner = FakeRunner(calls, expected)

    def substituting_gate(
        stage: str,
        operation: Callable[[], object],
    ) -> object:
        result = operation()
        return object() if stage == "construct" else result

    with pytest.raises(RUNTIME.RuntimeDependencyError, match="substituted"):
        RUNTIME.run_untimed_transaction(
            authorization,
            _runtime_dir(tmp_path),
            bindings=_bindings(calls, runner),
            call_gate=substituting_gate,
            enabled=True,
        )
    assert ("stop",) in calls
    assert any(call[0] == "audit-post" for call in calls)


def test_sdk_cannot_mutate_h2d_oracle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    runner = FakeRunner(calls, expected, mutate_h2d=True)
    with pytest.raises(RUNTIME.RuntimeDependencyError, match="mutated H2D"):
        RUNTIME.run_untimed_transaction(
            authorization,
            _runtime_dir(tmp_path),
            bindings=_bindings(calls, runner),
            call_gate=_gate([]),
            enabled=True,
        )
    assert ("stop",) in calls
    assert sum(call[0] == "audit-post" for call in calls) == 1


@pytest.mark.parametrize("pass_name", ["initial", "verify"])
def test_materialization_is_constructor_only_and_returns_evidence_only(
    pass_name: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    stages: list[str] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    if pass_name == "verify":
        for relative in RUNTIME.GENERATED_SUPPORT_PATHS:
            path = authorization.compile_root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(relative.encode("ascii"))
        generated_paths: tuple[str, ...] = ()
    else:
        generated_paths = RUNTIME.GENERATED_SUPPORT_PATHS
    runner = FakeRunner(
        calls,
        expected,
        generated_paths=generated_paths,
    )
    evidence = RUNTIME.materialize_runtime_support(
        authorization,
        _runtime_dir(tmp_path),
        pass_name=pass_name,
        bindings=_bindings(calls, runner),
        call_gate=_gate(stages),
        enabled=True,
    )
    runtime_calls = [
        call[0]
        for call in calls
        if call[0]
        not in {"audit-require", "audit-consume", "audit-post"}
    ]
    assert runtime_calls == ["construct", "load", "run", "stop"]
    assert stages == ["construct", "load", "run", "stop"]
    assert evidence.pass_name == pass_name
    assert evidence.status == "injected-runtime-materialization-passed"
    assert evidence.execution_evidence_eligible is False
    assert evidence.timing_eligible is False
    assert authorization.consumed

    with pytest.raises(RuntimeError, match="not a live"):
        RUNTIME.materialize_runtime_support(
            authorization,
            _runtime_dir(tmp_path, "runtime-again"),
            pass_name=pass_name,
            bindings=_bindings(calls, runner),
            call_gate=_gate([]),
            enabled=True,
        )


def test_materialization_rejects_wrong_compile_delta(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    runner = FakeRunner(
        calls,
        expected,
        generated_paths=("generated/not-allowed.elf",),
    )
    with pytest.raises(RuntimeError, match="delta differs"):
        RUNTIME.materialize_runtime_support(
            authorization,
            _runtime_dir(tmp_path),
            pass_name="initial",
            bindings=_bindings(calls, runner),
            call_gate=_gate([]),
            enabled=True,
        )
    assert calls.count(("stop",)) == 1


def test_materialization_rejects_extra_runtime_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[object, ...]] = []
    _install_fake_audit(monkeypatch, calls)
    authorization, expected = _frozen_package(tmp_path)
    runner = FakeRunner(
        calls,
        expected,
        generated_paths=RUNTIME.GENERATED_SUPPORT_PATHS,
        extra_runtime_file=True,
    )
    with pytest.raises(RUNTIME.RuntimeDirectoryError, match="inventory differs"):
        RUNTIME.materialize_runtime_support(
            authorization,
            _runtime_dir(tmp_path),
            pass_name="initial",
            bindings=_bindings(calls, runner),
            call_gate=_gate([]),
            enabled=True,
        )
    assert ("stop",) in calls
