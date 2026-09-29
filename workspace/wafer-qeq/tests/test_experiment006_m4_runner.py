from __future__ import annotations

import inspect
from pathlib import Path
from types import ModuleType, SimpleNamespace
import sys

import numpy as np
import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import m4_device_contract as CONTRACT  # noqa: E402
import m4_sparse_schedule as M4  # noqa: E402
import preprocess as PREPROCESS  # noqa: E402
import run_m4_sparse_multicast as RUNNER  # noqa: E402


@pytest.fixture(scope="module")
def prepared():
    if not DATASET.is_dir():
        pytest.skip("local converted CHO105 dataset absent")
    return PREPROCESS.prepare_frame(DATASET, timestep=0)


@pytest.fixture(scope="module")
def schedule(prepared):
    return M4.build_sparse_schedule(prepared)


def _mode_args(**overrides):
    values = {
        "qualification_arm": None,
        "arm": None,
        "aggregate_qualification": False,
        "verify_qualification_result": None,
        "aggregate": False,
        "verify_result": None,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _encode_u48(values: np.ndarray) -> np.ndarray:
    source = np.asarray(values, dtype=np.int64)
    return np.stack(
        (
            source & 0xFFFF,
            (source >> 16) & 0xFFFF,
            (source >> 32) & 0xFFFF,
        ),
        axis=-1,
    ).astype(np.uint16)


def _empty_untimed_capture() -> RUNNER.UntimedCapture:
    return RUNNER.UntimedCapture(
        exchange_vector=np.zeros(
            (RUNNER.HEIGHT, RUNNER.WIDTH, RUNNER.VECTOR_SLOTS),
            dtype=np.float32,
        ),
        ap=np.zeros((RUNNER.HEIGHT, RUNNER.WIDTH, 2), dtype=np.float32),
        precheck_status=np.zeros(
            (RUNNER.HEIGHT, RUNNER.WIDTH, RUNNER.STATUS_WORDS),
            dtype=np.uint32,
        ),
        status_words=np.zeros(
            (RUNNER.HEIGHT, RUNNER.WIDTH, RUNNER.STATUS_WORDS),
            dtype=np.uint32,
        ),
        path_audit=np.zeros(
            (RUNNER.HEIGHT, RUNNER.WIDTH, RUNNER.PATH_AUDIT_WORDS),
            dtype=np.uint32,
        ),
    )


def test_host_record_pins_v2_abi_and_exact_path_totals(prepared, schedule) -> None:
    record = RUNNER.host_record(prepared, schedule)
    assert record["schema_version"] == 2
    assert record["v1_execution_allowed"] is False
    assert record["abi"] == {
        "input_symbols": list(RUNNER.INPUT_SYMBOLS),
        "output_symbols": list(RUNNER.OUTPUT_SYMBOLS),
        "timer_symbols": list(RUNNER.TIMER_SYMBOLS),
        "entry_points": dict(RUNNER.ARM_ENTRY_POINTS),
        "precheck_entry_point": "reset_and_validate",
        "path_audit_words": 16,
        "status_words": 8,
        "exchange_vector_slots_per_pe": 210,
    }
    assert record["qualification_policy"] == {
        "fresh_process_per_arm": True,
        "timer_symbols_resolved": False,
        "timer_entry_points_launched": False,
        "timer_arrays_copied": False,
        "cycle_values_emitted": False,
    }
    assert record["arms"][RUNNER.ARM_PACKED_EXACT]["global_audit_sums"] == {
        "horizontal_owner_edges": 1_470,
        "vertical_nonempty_batches": 630,
        "vertical_owner_edges": 9_450,
        "payload_words": 21_840,
        "physical_send_operations": 2_100,
    }
    assert record["arms"][RUNNER.ARM_PACKED_SPARSE]["global_audit_sums"] == {
        "horizontal_owner_edges": 1_466,
        "vertical_nonempty_batches": 551,
        "vertical_owner_edges": 4_822,
        "payload_words": 12_576,
        "physical_send_operations": 2_017,
    }


def test_sparse_slot_membership_is_explicit_and_preregistered(
    prepared, schedule
) -> None:
    arm = RUNNER.ARM_PACKED_SPARSE
    inputs = RUNNER._device_inputs(prepared, schedule, arm)
    capture = RUNNER.UntimedCapture(
        exchange_vector=RUNNER.expected_exchange_vector(prepared, schedule, arm),
        ap=RUNNER.expected_ap(prepared),
        precheck_status=CONTRACT.expected_precheck_status(prepared, arm),
        status_words=CONTRACT.expected_status(prepared, arm),
        path_audit=RUNNER.expected_path_audit(inputs, arm),
    )
    validation = RUNNER.validate_capture(capture, inputs, prepared, schedule, arm)
    assert validation["predicted_present_f32_slots"] == 12_786
    assert validation["raw_positive_zero_absent_slots"] == 9_264
    source = inspect.getsource(RUNNER.validate_capture)
    assert "schedule.membership" in source
    assert "expected_bits ==" not in source


def test_qualification_never_resolves_or_uses_timer_api() -> None:
    assert set(RUNNER.TIMER_SYMBOLS).isdisjoint(
        RUNNER.INPUT_SYMBOLS + RUNNER.OUTPUT_SYMBOLS
    )
    source = inspect.getsource(RUNNER._run_untimed_binary)
    assert "INPUT_SYMBOLS + OUTPUT_SYMBOLS" in source
    assert "TIMER_SYMBOLS" not in source
    assert "COMMON_ENTRY_POINTS" not in source
    for timer_symbol in RUNNER.TIMER_SYMBOLS:
        assert timer_symbol not in source


def test_u48_decode_wrap_and_signed_relative_correction() -> None:
    raw_values = np.asarray([0, 1, (1 << 16) + 3, RUNNER.U48_MASK], dtype=np.int64)
    np.testing.assert_array_equal(
        RUNNER._decode_u48(_encode_u48(raw_values)),
        raw_values,
    )
    reference = np.asarray([RUNNER.U48_MASK - 4, 3, 0, 0], dtype=np.int64)
    raw = np.asarray(
        [3, RUNNER.U48_MASK - 4, RUNNER.U48_HALF - 1, RUNNER.U48_HALF],
        dtype=np.int64,
    )
    np.testing.assert_array_equal(
        RUNNER._relative_u48(raw, reference),
        np.asarray([8, -8, RUNNER.U48_HALF - 1, -RUNNER.U48_HALF]),
    )


def test_timestamp_component_mesh_correction_survives_u48_wrap() -> None:
    rank = np.arange(RUNNER.N_ATOMS, dtype=np.int64)
    px = rank % RUNNER.WIDTH
    py = rank // RUNNER.WIDTH
    distance = (RUNNER.WIDTH + RUNNER.HEIGHT - 2) - (px + py)
    global_reference = RUNNER.U48_MASK - 7
    time_ref = _encode_u48((global_reference + distance) & RUNNER.U48_MASK)
    total_words = np.concatenate(
        (
            _encode_u48(
                np.full(
                    RUNNER.N_ATOMS,
                    (global_reference + 5) & RUNNER.U48_MASK,
                    dtype=np.int64,
                )
            ),
            _encode_u48(
                np.full(
                    RUNNER.N_ATOMS,
                    (global_reference + 25) & RUNNER.U48_MASK,
                    dtype=np.int64,
                )
            ),
        ),
        axis=1,
    )
    exchange_words = np.concatenate(
        (
            total_words[:, :3],
            _encode_u48(
                np.full(
                    RUNNER.N_ATOMS,
                    (global_reference + 15) & RUNNER.U48_MASK,
                    dtype=np.int64,
                )
            ),
        ),
        axis=1,
    )
    total_start, total_end, exchange_start, exchange_end = RUNNER._timestamp_components(
        exchange_words, total_words, time_ref
    )
    np.testing.assert_array_equal(total_start, np.full(105, 5))
    np.testing.assert_array_equal(total_end, np.full(105, 25))
    np.testing.assert_array_equal(exchange_start, np.full(105, 5))
    np.testing.assert_array_equal(exchange_end, np.full(105, 15))


def test_capture_schemas_are_exact_and_disjoint(tmp_path: Path) -> None:
    capture = _empty_untimed_capture()
    good = tmp_path / "qualification.npz"
    RUNNER.save_qualification_capture(
        good, capture, {"schema": RUNNER.QUALIFICATION_SCHEMA}
    )
    loaded, metadata, _ = RUNNER._read_capture(good, retained=False)
    assert isinstance(loaded, RUNNER.UntimedCapture)
    assert metadata["schema"] == RUNNER.QUALIFICATION_SCHEMA
    with pytest.raises(AssertionError, match="capture schema differs"):
        RUNNER._read_capture(good, retained=True)

    wrong_schema = tmp_path / "wrong-schema.npz"
    RUNNER.save_qualification_capture(
        wrong_schema, capture, {"schema": RUNNER.CAPTURE_SCHEMA}
    )
    with pytest.raises(AssertionError, match="unsupported capture schema"):
        RUNNER._read_capture(wrong_schema, retained=False)


@pytest.mark.parametrize(
    ("args", "expected"),
    (
        (_mode_args(), "host"),
        (
            _mode_args(qualification_arm=RUNNER.ARM_PACKED_EXACT),
            "qualification-child",
        ),
        (_mode_args(arm=RUNNER.ARM_PACKED_SPARSE), "retained-child"),
        (
            _mode_args(aggregate_qualification=True),
            "qualification-aggregate",
        ),
        (
            _mode_args(verify_qualification_result=Path("qualification.json")),
            "qualification-verify",
        ),
        (_mode_args(aggregate=True), "retained-aggregate"),
        (_mode_args(verify_result=Path("result.json")), "retained-verify"),
    ),
)
def test_mode_dispatch_is_exact(args, expected: str) -> None:
    assert RUNNER._selected_mode(args) == expected


def test_mode_dispatch_rejects_ambiguous_execution() -> None:
    args = _mode_args(
        qualification_arm=RUNNER.ARM_PACKED_EXACT,
        aggregate_qualification=True,
    )
    with pytest.raises(ValueError, match="mutually exclusive"):
        RUNNER._selected_mode(args)


def test_schedule_readback_static_order_is_precheck_then_arm() -> None:
    qualification = inspect.getsource(RUNNER._run_untimed_binary)
    qualification_order = (
        qualification.index('"reset_and_validate"'),
        qualification.index("precheck ="),
        qualification.index("_readback_and_validate_schedule("),
        qualification.index("runner.launch(ARM_ENTRY_POINTS[arm]"),
    )
    assert qualification_order == tuple(sorted(qualification_order))

    retained = inspect.getsource(RUNNER._run_binary)
    retained_order = (
        retained.index('"reset_and_validate"'),
        retained.index("precheck ="),
        retained.index("_readback_and_validate_schedule("),
        retained.index("for entry_point in COMMON_ENTRY_POINTS"),
        retained.index("runner.launch(ARM_ENTRY_POINTS[arm]"),
    )
    assert retained_order == tuple(sorted(retained_order))

    helper = inspect.getsource(RUNNER._readback_and_validate_schedule)
    for symbol in RUNNER.SCHEDULE_SYMBOLS:
        assert symbol in helper or "SCHEDULE_SYMBOLS" in helper
    assert "sparse_send_south_masks" in helper
    assert "sparse_recv_from_north_masks" in helper
    assert "sparse_send_north_masks" in helper
    assert "sparse_recv_from_south_masks" in helper


@pytest.mark.parametrize(
    "function",
    (RUNNER._run_untimed_binary, RUNNER._run_binary),
)
def test_runtime_cleanup_encloses_get_id_load_and_run(function) -> None:
    source = inspect.getsource(function)
    positions = (
        source.index("runner = None"),
        source.index("try:"),
        source.index("runner = SdkRuntime"),
        source.index("runner.get_id"),
        source.index("runner.load()"),
        source.index("runner.run()"),
        source.index("finally:"),
        source.index("runner.stop()"),
        source.index("os.chdir(previous_cwd)"),
    )
    assert positions == tuple(sorted(positions))
    assert "if runner is not None:" in source


@pytest.mark.parametrize(
    ("function", "failure_stage"),
    (
        (RUNNER._run_untimed_binary, "load"),
        (RUNNER._run_untimed_binary, "run"),
        (RUNNER._run_binary, "load"),
        (RUNNER._run_binary, "run"),
    ),
)
def test_constructed_runtime_is_stopped_on_load_or_run_failure(
    function,
    failure_stage: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    instances = []

    class FailingRuntime:
        def __init__(self, *_args, **_kwargs):
            self.stop_calls = 0
            instances.append(self)

        def get_id(self, _name):
            return 1

        def load(self):
            if failure_stage == "load":
                raise RuntimeError("synthetic load failure")

        def run(self):
            if failure_stage == "run":
                raise RuntimeError("synthetic run failure")

        def stop(self):
            self.stop_calls += 1

    runtime_module = ModuleType("cerebras.sdk.runtime.sdkruntimepybind")
    runtime_module.SdkRuntime = FailingRuntime
    runtime_module.MemcpyDataType = SimpleNamespace(MEMCPY_32BIT=1)
    runtime_module.MemcpyOrder = SimpleNamespace(COL_MAJOR=1)
    for name in ("cerebras", "cerebras.sdk", "cerebras.sdk.runtime"):
        package = ModuleType(name)
        package.__path__ = []
        monkeypatch.setitem(sys.modules, name, package)
    monkeypatch.setitem(
        sys.modules,
        "cerebras.sdk.runtime.sdkruntimepybind",
        runtime_module,
    )
    monkeypatch.setattr(RUNNER, "_validate_compile_params", lambda _path: None)
    runtime_dir = tmp_path / f"runtime-{failure_stage}"
    runtime_dir.mkdir()
    previous_cwd = Path.cwd()
    with pytest.raises(RuntimeError, match=failure_stage):
        function(
            tmp_path / "compiled-v2",
            runtime_dir,
            None,
            None,
            None,
            arm=RUNNER.ARM_PACKED_EXACT,
            trace_options={},
        )
    assert len(instances) == 1
    assert instances[0].stop_calls == 1
    assert Path.cwd() == previous_cwd
