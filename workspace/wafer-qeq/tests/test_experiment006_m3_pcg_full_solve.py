from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import m1_reference as M1  # noqa: E402
import preprocess as PREPROCESS  # noqa: E402
import run_m3_pcg_full_solve as GATE_C  # noqa: E402
import run_m3_pcg_one_update as GATE_B  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason="local converted CHO105 dataset absent"
)


@pytest.fixture(scope="module")
def prepared():
    return PREPROCESS.prepare_frame(DATASET, timestep=0)


def _u48_words(values: np.ndarray) -> np.ndarray:
    source = np.asarray(values, dtype=np.int64)
    return np.stack(
        (
            source & 0xFFFF,
            (source >> 16) & 0xFFFF,
            (source >> 32) & 0xFFFF,
        ),
        axis=-1,
    ).astype(np.uint16)


def _final_residual(prepared, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    _, rhs = M1.frame0_initial_and_rhs(prepared)
    ap = M1._spmv(prepared, x)
    residual = np.empty_like(rhs)
    for rank in range(GATE_C.N_ATOMS):
        for rhs_index in range(2):
            residual[rank, rhs_index] = np.float32(
                rhs[rank, rhs_index] - ap[rank, rhs_index]
            )
    return ap, residual


def _synthetic_capture(
    prepared,
    *,
    arm: str,
    cycles: int,
    gather_duration: int,
) -> GATE_C.DeviceCapture:
    reference = M1.solve_ordered_f32(
        prepared,
        rtol=1.0e-5,
        atol=1.0e-7,
        max_iterations=128,
        replace_interval=8,
    )
    frozen = GATE_C.load_frozen_m1_full_record()
    ap, fresh = _final_residual(prepared, reference.auxiliary)

    active = GATE_C.expected_active_trace()
    active_trace = np.broadcast_to(
        active, (GATE_C.N_ATOMS, GATE_C.MAX_GATHER_RECORDS)
    ).copy()
    p_trace = np.zeros(
        (GATE_C.N_ATOMS, GATE_C.MAX_GATHER_RECORDS, 2), dtype=np.float32
    )
    ap_trace = np.zeros_like(p_trace)
    _, rhs = M1.frame0_initial_and_rhs(prepared)
    initial_direction = GATE_B.expected_z(prepared, rhs)
    for event in range(GATE_C.EXPECTED_GATHERS):
        scale = np.float32(1.0 / (event + 1))
        direction = np.asarray(initial_direction * scale, dtype=np.float32)
        if not int(active[event]) & 1:
            direction[:, 0] = np.float32(0.0)
        if not int(active[event]) & 2:
            direction[:, 1] = np.float32(0.0)
        p_trace[:, event, :] = direction
        ap_trace[:, event, :] = M1._spmv(prepared, direction)

    rank = np.arange(GATE_C.N_ATOMS, dtype=np.int64)
    correction = (GATE_C.WIDTH + GATE_C.HEIGHT - 2) - (
        rank % GATE_C.WIDTH + rank // GATE_C.WIDTH
    )
    reference_time = np.full(GATE_C.N_ATOMS, 1_000_000, dtype=np.int64)
    time_ref = _u48_words(reference_time + correction)
    time_words = np.concatenate(
        (
            _u48_words(reference_time + 10),
            _u48_words(reference_time + 10 + cycles),
        ),
        axis=1,
    )
    gather_trace = np.zeros(
        (GATE_C.N_ATOMS, GATE_C.MAX_GATHER_RECORDS, 6), dtype=np.uint16
    )
    for event in range(GATE_C.EXPECTED_GATHERS):
        start = reference_time + 1_000 + event * 2_000
        gather_trace[:, event, :] = np.concatenate(
            (_u48_words(start), _u48_words(start + gather_duration)), axis=1
        )

    def replicated(values: np.ndarray) -> np.ndarray:
        return np.broadcast_to(values, (GATE_C.N_ATOMS,) + values.shape).copy()

    return GATE_C.DeviceCapture(
        x=reference.auxiliary.copy(),
        residual=np.zeros((GATE_C.N_ATOMS, 2), dtype=np.float32),
        z=np.zeros((GATE_C.N_ATOMS, 2), dtype=np.float32),
        p=np.zeros((GATE_C.N_ATOMS, 2), dtype=np.float32),
        ap=ap,
        fresh_residual=fresh,
        q=reference.charges.copy(),
        diagnostics=np.zeros((GATE_C.N_ATOMS, 12), dtype=np.float32),
        metrics=replicated(np.asarray(frozen["metrics"], dtype=np.float32)),
        stats=replicated(GATE_C.EXPECTED_STATS),
        status_words=GATE_C.expected_status(prepared).reshape(GATE_C.N_ATOMS, 4),
        path_audit=replicated(GATE_C.expected_path_audit(arm)),
        p_trace=p_trace,
        ap_trace=ap_trace,
        active_trace=active_trace,
        cycles=cycles,
        time_words=time_words,
        gather_trace_words=gather_trace,
        time_ref=time_ref,
    )


@pytest.fixture(scope="module")
def captures(prepared):
    return (
        _synthetic_capture(
            prepared, arm="control", cycles=1_200_000, gather_duration=100
        ),
        _synthetic_capture(
            prepared, arm="exact", cycles=1_242_000, gather_duration=110
        ),
    )


def test_host_record_freezes_full_solve_contract(prepared) -> None:
    record = GATE_C.host_record(prepared)
    assert record["status"] == "oracle-ready"
    assert record["expected_stats"] == [43, 41, 43, 0, 0, 0, 6, 7]
    assert record["expected_gather_count"] == 43
    assert record["expected_active_masks"] == [3] * 41 + [2, 2]
    assert record["settings"]["rtol_f32_bits"] == "0x3727c5ac"
    assert record["settings"]["atol_f32_bits"] == "0x33d6bf95"
    assert record["frozen_m1_full"]["record_sha256"] == (
        "00c3663a0005f1d48f65e982637b33cc0e405c52d76c296fddc1a484dc96fe22"
    )
    assert record["frozen_m1_full"]["recorded_cycles"] == 1_185_126


def test_frozen_m1_record_hash_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    corrupted = tmp_path / "M1_FULL_RESULT.json"
    corrupted.write_bytes(GATE_C.FROZEN_M1_FULL_PATH.read_bytes() + b"\n")
    monkeypatch.setattr(GATE_C, "FROZEN_M1_FULL_PATH", corrupted)
    with pytest.raises(AssertionError, match="record SHA256 differs"):
        GATE_C.load_frozen_m1_full_record()


def test_publication_settings_fail_closed() -> None:
    base = {
        "cmaddr": None,
        "timestep": 0,
        "max_iterations": 128,
        "replace_interval": 8,
        "rtol": 1.0e-5,
        "atol": 1.0e-7,
        "total_charge": 0.0,
    }
    GATE_C.validate_publication_settings(SimpleNamespace(**base))
    for key, value in (
        ("cmaddr", "system:9000"),
        ("timestep", 1),
        ("max_iterations", 129),
        ("replace_interval", 4),
        ("rtol", 2.0e-5),
        ("atol", 2.0e-7),
        ("total_charge", 1.0),
    ):
        changed = dict(base)
        changed[key] = value
        with pytest.raises(ValueError):
            GATE_C.validate_publication_settings(SimpleNamespace(**changed))


def test_status_stats_metrics_and_path_audit_fail_closed(prepared, captures) -> None:
    control, _ = captures
    GATE_C.validate_status(
        prepared, control.status_words.reshape(GATE_C.HEIGHT, GATE_C.WIDTH, 4)
    )
    GATE_C.validate_stats(control.stats.reshape(GATE_C.HEIGHT, GATE_C.WIDTH, 8))
    GATE_C.validate_metrics(
        control.metrics.reshape(GATE_C.HEIGHT, GATE_C.WIDTH, 16)
    )
    GATE_C.validate_path_audit(
        "control",
        control.path_audit.reshape(GATE_C.HEIGHT, GATE_C.WIDTH, 5),
        expected_gathers=43,
    )

    bad_status = control.status_words.copy()
    bad_status[104, 0] = 0
    with pytest.raises(AssertionError, match="full-solve status bitwise mismatch"):
        GATE_C.validate_status(prepared, bad_status.reshape(7, 15, 4))
    bad_stats = control.stats.copy()
    bad_stats[:, 0] = 42
    with pytest.raises(AssertionError, match="expected stats"):
        GATE_C.validate_stats(bad_stats.reshape(7, 15, 8))
    bad_metrics = control.metrics.copy()
    bad_metrics[:, 15] = np.float32(1.0)
    with pytest.raises(AssertionError, match="reserved metric"):
        GATE_C.validate_metrics(bad_metrics.reshape(7, 15, 16))
    bad_audit = control.path_audit.copy()
    bad_audit[:, 4] = 1
    with pytest.raises(AssertionError, match="expected counters"):
        GATE_C.validate_path_audit(
            "control", bad_audit.reshape(7, 15, 5), expected_gathers=43
        )


def test_single_capture_and_dual_path_validation_are_complete(
    prepared, captures
) -> None:
    control, exact = captures
    control_validation = GATE_C.validate_single_capture(
        "control", control, prepared
    )
    assert control_validation["timestamps"]["gather_count"] == 43
    assert control_validation["iteration_traces"]["active_masks"] == (
        [3] * 41 + [2, 2]
    )
    pair = GATE_C.validate_control_and_exact(control, exact, prepared)
    assert pair["control_exact_bitwise_equal"] is True
    assert pair["first_mismatch"] is None
    assert pair["active_p_negative_zero_scan"] == {
        "control_count": 0,
        "exact_count": 0,
        "control_locations_rank_event_rhs": [],
        "exact_locations_rank_event_rhs": [],
        "no_active_negative_zero": True,
        "comparison_policy": (
            "strict uint32-bitwise parity; no signed-zero canonicalization"
        ),
        "zero_sign_fallback_used": False,
    }
    assert set(pair["compared_arrays"]) == {
        "x",
        "r",
        "z",
        "p",
        "Ap",
        "fresh_r",
        "q",
        "diagnostics",
        "metrics",
        "stats",
        "status",
        "p_trace",
        "ap_trace",
        "active_trace",
    }

    bad_x = exact.x.copy()
    bad_x.view(np.uint32)[104, 1] ^= np.uint32(1)
    with pytest.raises(AssertionError, match="control versus exact x bitwise"):
        GATE_C.validate_control_and_exact(
            control, replace(exact, x=bad_x), prepared
        )


def test_timestamp_trace_is_per_event_and_fail_closed(prepared, captures) -> None:
    control, _ = captures
    evidence = GATE_C.validate_timestamps(control)
    assert evidence["whole_envelope_cycles"] == 1_200_000
    assert evidence["per_event_envelope_cycles"] == [100] * 43
    assert evidence["sum_event_envelope_cycles"] == 4_300
    assert evidence["unused_records_bitwise_zero"] is True

    bad_containment = control.gather_trace_words.copy()
    bad_containment[71, 4, :3] = _u48_words(
        np.asarray([3_000_000], dtype=np.int64)
    )[0]
    with pytest.raises(AssertionError, match="containment failed"):
        GATE_C.validate_timestamps(
            replace(control, gather_trace_words=bad_containment)
        )
    bad_unused = control.gather_trace_words.copy()
    bad_unused[0, 43, 0] = 1
    with pytest.raises(AssertionError, match="unused gather timestamp"):
        GATE_C.validate_timestamps(replace(control, gather_trace_words=bad_unused))


def test_iteration_transcript_closes_every_spmv(prepared, captures) -> None:
    control, _ = captures
    evidence = GATE_C.validate_iteration_traces(control, prepared)
    assert evidence["gather_count"] == 43
    assert evidence["unused_records_bitwise_zero"] is True
    assert evidence["active_negative_zero_count"] == 0
    assert evidence["active_negative_zero_locations_rank_event_rhs"] == []

    negative_zero_p = control.p_trace.copy()
    negative_zero_p.view(np.uint32)[0, 0, 0] = np.uint32(0x80000000)
    negative_zero_ap = control.ap_trace.copy()
    negative_zero_ap[:, 0, :] = M1._spmv(prepared, negative_zero_p[:, 0, :])
    negative_zero_evidence = GATE_C.validate_iteration_traces(
        replace(
            control,
            p_trace=negative_zero_p,
            ap_trace=negative_zero_ap,
        ),
        prepared,
    )
    assert negative_zero_evidence["active_negative_zero_count"] == 1
    assert negative_zero_evidence[
        "active_negative_zero_locations_rank_event_rhs"
    ] == [[0, 0, 0]]

    bad_ap = control.ap_trace.copy()
    bad_ap.view(np.uint32)[19, 17, 1] ^= np.uint32(1 << 16)
    with pytest.raises(AssertionError, match="Ap trace event 17"):
        GATE_C.validate_iteration_traces(
            replace(control, ap_trace=bad_ap), prepared
        )
    bad_active = control.active_trace.copy()
    bad_active[:, 41] = 3
    with pytest.raises(AssertionError, match="expected active_trace"):
        GATE_C.validate_iteration_traces(
            replace(control, active_trace=bad_active), prepared
        )


def test_chemistry_rejects_fresh_residual_and_charge_corruption(
    prepared, captures
) -> None:
    control, _ = captures
    evidence = GATE_C.validate_chemistry("control", control, prepared)
    assert evidence["gates"]["neutrality_error"] <= 2.0e-5
    assert evidence["frozen_m1_metrics_stats_phase_bitwise"] is True

    bad_fresh = control.fresh_residual.copy()
    bad_fresh[0, 0] += np.float32(0.1)
    with pytest.raises(AssertionError, match="exported fresh residual"):
        GATE_C.validate_chemistry(
            "control", replace(control, fresh_residual=bad_fresh), prepared
        )
    bad_q = control.q.copy()
    bad_q[0] += np.float32(0.1)
    with pytest.raises(AssertionError):
        GATE_C.validate_chemistry("control", replace(control, q=bad_q), prepared)


def test_capture_roundtrip_is_lossless_and_exclusive(
    captures, tmp_path: Path
) -> None:
    control, _ = captures
    path = tmp_path / "capture.npz"
    metadata = {"schema": GATE_C.CAPTURE_SCHEMA, "arm": "control"}
    digest = GATE_C.save_capture(path, control, metadata)
    assert len(digest) == 64
    loaded, loaded_metadata = GATE_C.load_capture(path)
    assert loaded_metadata == metadata
    for name, array in GATE_C._all_capture_arrays(control).items():
        np.testing.assert_array_equal(
            GATE_C._all_capture_arrays(loaded)[name].view(np.uint8),
            array.view(np.uint8),
        )
    np.testing.assert_array_equal(loaded.time_words, control.time_words)
    np.testing.assert_array_equal(
        loaded.gather_trace_words, control.gather_trace_words
    )
    with pytest.raises(FileExistsError):
        GATE_C.save_capture(path, control, metadata)


def test_four_process_aggregate_checks_provenance_and_replication(
    prepared, captures, tmp_path: Path
) -> None:
    compile_path = tmp_path / "compiled"
    compile_path.mkdir()
    params = {
        "width": 15,
        "height": 7,
        "N": 105,
        "MAX_DEGREE": 66,
        "REDUCE_COLOR_ID": 8,
        "REPLACE_INTERVAL": 8,
        "MAX_GATHER_RECORDS": 128,
    }
    (compile_path / "out.json").write_text(
        json.dumps({"params": params}), encoding="utf-8"
    )
    sdk_path = tmp_path / "sdk.sif"
    sdk_path.write_bytes(b"test-gate-c-sdk")
    sdk_hash = GATE_C._sha256_file(sdk_path)
    control, exact = captures
    capture_map = {
        "a_control": control,
        "a_exact": exact,
        "b_control": replace(control),
        "b_exact": replace(exact),
    }
    common = {
        "schema": GATE_C.CAPTURE_SCHEMA,
        "dataset_id": GATE_C.DATASET_ID,
        "source_timestep": 0,
        "settings": GATE_C.publication_settings(),
        "compile_out_json_sha256": GATE_C._sha256_file(
            compile_path / "out.json"
        ),
        "compiled_tree_sha256": GATE_C._compiled_tree_sha256(compile_path),
        "compile_parameters": GATE_C._compile_parameters(compile_path),
        "source_hashes": GATE_C._source_hashes(),
        "input_hashes": GATE_C._input_hashes(prepared),
        "build_artifacts": {
            "compile.log_sha256": "1" * 64,
            "sdk-artifact.sha256_sha256": "2" * 64,
        },
        "suppress_simfab_trace": True,
        "sdk_artifact_sha256": sdk_hash,
        "sdk_artifact_path_label": str(sdk_path.resolve()),
    }
    paths: dict[str, Path] = {}
    for index, (name, capture) in enumerate(capture_map.items()):
        pair, arm = name.split("_", maxsplit=1)
        metadata = dict(common)
        metadata.update(
            {
                "arm": arm,
                "entry_point": GATE_C.ARM_ENTRY_POINTS[arm],
                "invocation_id": f"pair-{pair}-{arm}",
                # Singularity may reuse its namespace-local PID.
                "container_process_id": 42,
                "runtime_artifacts": {
                    "simconfig.json_sha256": "3" * 64,
                    "sim_stats.json_sha256": f"{index + 4:x}" * 64,
                    "sim.log_sha256": f"{index + 8:x}" * 64,
                },
            }
        )
        path = tmp_path / f"{name}.npz"
        GATE_C.save_capture(path, capture, metadata)
        paths[name] = path

    record = GATE_C.aggregate_captures(
        paths,
        prepared,
        compile_path,
        sdk_artifact_path_label=str(sdk_path.resolve()),
        sdk_artifact_sha256=sdk_hash,
    )
    assert record["status"] == "passed"
    assert record["replications"]["pair_count"] == 2
    assert record["replications"]["container_process_ids_required_unique"] is False
    assert record["measurement"]["exact_minus_control_cycles"] == 42_000
    assert record["measurement"]["gate_b_predeclared_delta_cycles"] == 42_355
    assert record["traffic"]["control"]["payload_word_hops"] == 13_343_702
    assert record["traffic"]["exact"]["payload_word_hops"] == 3_862_202
    assert record["traffic"]["saved_payload_word_hops"] == 9_481_500

    with pytest.raises(AssertionError, match="full-solve cycles differ"):
        GATE_C._replication_gate(
            "control", control, replace(control, cycles=control.cycles + 1)
        )


def test_csl_and_runner_expose_the_fail_closed_abi() -> None:
    layout = (EXPERIMENT / "layout_m3_pcg_full_solve.csl").read_text(
        encoding="utf-8"
    )
    for symbol in GATE_C.BASE_SYMBOLS + GATE_C.GATE_C_SYMBOLS:
        assert f'@export_name("{symbol}"' in layout
    for entry_point in GATE_C.COMMON_ENTRY_POINTS + tuple(
        GATE_C.ARM_ENTRY_POINTS.values()
    ):
        assert f'@export_name("{entry_point}"' in layout

    source = (EXPERIMENT / "run_m3_pcg_full_solve.py").read_text(
        encoding="utf-8"
    )
    run_binary = source[
        source.index("def _run_binary(") : source.index("def save_capture(")
    ]
    assert run_binary.index("validate_status(prepared, status)") < run_binary.index(
        'raw = {'
    )
    assert run_binary.index("validate_path_audit(") < run_binary.index("raw = {")
    single_capture = source[
        source.index("def validate_single_capture(") : source.index(
            "def validate_control_and_exact("
        )
    ]
    assert single_capture.index("iteration_traces =") < single_capture.index(
        "chemistry ="
    )
    assert single_capture.index("timestamps =") < single_capture.index("chemistry =")
    assert "allow_pickle=False" in source
    assert 'with path.open("xb")' in source
    assert 'with output.open("x"' in source
    assert '"status": "capture-ready"' in source

    source_hashes = GATE_C._source_hashes()
    assert source_hashes["abi_sha256"] == GATE_C._sha256_file(
        EXPERIMENT / "M3_PCG_FULL_SOLVE_ABI.md"
    )
    assert source_hashes["commands_sha256"] == GATE_C._sha256_file(
        EXPERIMENT / "commands_m3_pcg_full_solve.sh"
    )
    assert source_hashes["waferqeq_python_tree_sha256"] == (
        "5aca755dc1408bf35e02f59bfe5f9faa8aaa66977411a9e971b269453e86ece2"
    )
