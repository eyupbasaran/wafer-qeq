from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import re
import shutil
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
import run_m3_dual_rhs_batching as GATE_D  # noqa: E402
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
    for rank in range(GATE_D.N_ATOMS):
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
) -> GATE_D.DeviceCapture:
    reference = M1.solve_ordered_f32(
        prepared,
        rtol=1.0e-5,
        atol=1.0e-7,
        max_iterations=128,
        replace_interval=8,
    )
    frozen = GATE_D.load_frozen_m1_full_record()
    ap, fresh = _final_residual(prepared, reference.auxiliary)

    active = GATE_D.expected_active_trace()
    active_trace = np.broadcast_to(
        active, (GATE_D.N_ATOMS, GATE_D.MAX_GATHER_RECORDS)
    ).copy()
    p_trace = np.zeros(
        (GATE_D.N_ATOMS, GATE_D.MAX_GATHER_RECORDS, 2), dtype=np.float32
    )
    ap_trace = np.zeros_like(p_trace)
    _, rhs = M1.frame0_initial_and_rhs(prepared)
    initial_direction = GATE_B.expected_z(prepared, rhs)
    for event in range(GATE_D.EXPECTED_GATHERS):
        scale = np.float32(1.0 / (event + 1))
        direction = np.asarray(initial_direction * scale, dtype=np.float32)
        if not int(active[event]) & 1:
            direction[:, 0] = np.float32(0.0)
        if not int(active[event]) & 2:
            direction[:, 1] = np.float32(0.0)
        p_trace[:, event, :] = direction
        ap_trace[:, event, :] = M1._spmv(prepared, direction)

    rank = np.arange(GATE_D.N_ATOMS, dtype=np.int64)
    correction = (GATE_D.WIDTH + GATE_D.HEIGHT - 2) - (
        rank % GATE_D.WIDTH + rank // GATE_D.WIDTH
    )
    reference_time = np.full(GATE_D.N_ATOMS, 1_000_000, dtype=np.int64)
    time_ref = _u48_words(reference_time + correction)
    time_words = np.concatenate(
        (
            _u48_words(reference_time + 10),
            _u48_words(reference_time + 10 + cycles),
        ),
        axis=1,
    )
    gather_trace = np.zeros(
        (GATE_D.N_ATOMS, GATE_D.MAX_GATHER_RECORDS, 6), dtype=np.uint16
    )
    for event in range(GATE_D.EXPECTED_GATHERS):
        start = reference_time + 1_000 + event * 2_000
        gather_trace[:, event, :] = np.concatenate(
            (_u48_words(start), _u48_words(start + gather_duration)), axis=1
        )

    def replicated(values: np.ndarray) -> np.ndarray:
        return np.broadcast_to(values, (GATE_D.N_ATOMS,) + values.shape).copy()

    return GATE_D.DeviceCapture(
        x=reference.auxiliary.copy(),
        residual=np.zeros((GATE_D.N_ATOMS, 2), dtype=np.float32),
        z=np.zeros((GATE_D.N_ATOMS, 2), dtype=np.float32),
        p=np.zeros((GATE_D.N_ATOMS, 2), dtype=np.float32),
        ap=ap,
        fresh_residual=fresh,
        q=reference.charges.copy(),
        diagnostics=np.zeros((GATE_D.N_ATOMS, 12), dtype=np.float32),
        metrics=replicated(np.asarray(frozen["metrics"], dtype=np.float32)),
        stats=replicated(GATE_D.EXPECTED_STATS),
        status_words=GATE_D.expected_status(prepared).reshape(GATE_D.N_ATOMS, 4),
        path_audit=replicated(GATE_D.expected_path_audit(arm)),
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
    return {
        "control": _synthetic_capture(
            prepared, arm="control", cycles=1_200_000, gather_duration=100
        ),
        "split": _synthetic_capture(
            prepared, arm="split", cycles=1_242_000, gather_duration=110
        ),
        "batched": _synthetic_capture(
            prepared, arm="batched", cycles=1_220_000, gather_duration=104
        ),
    }


def test_host_record_freezes_gate_d_full_solve_contract(prepared) -> None:
    record = GATE_D.host_record(prepared)
    assert record["status"] == "oracle-ready"
    assert record["experiment"] == (
        "006_cho105_sparse_wse_m3_dual_rhs_batching_full_solve"
    )
    assert record["expected_stats"] == [43, 41, 43, 0, 0, 0, 6, 7]
    assert record["expected_gather_count"] == 43
    assert record["expected_active_masks"] == [3] * 41 + [2, 2]
    assert record["settings"]["rtol_f32_bits"] == "0x3727c5ac"
    assert record["settings"]["atol_f32_bits"] == "0x33d6bf95"
    assert record["frozen_m1_full"]["record_sha256"] == (
        "00c3663a0005f1d48f65e982637b33cc0e405c52d76c296fddc1a484dc96fe22"
    )


def test_frozen_m1_record_hash_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    corrupted = tmp_path / "M1_FULL_RESULT.json"
    corrupted.write_bytes(GATE_D.FROZEN_M1_FULL_PATH.read_bytes() + b"\n")
    monkeypatch.setattr(GATE_D, "FROZEN_M1_FULL_PATH", corrupted)
    with pytest.raises(AssertionError, match="record SHA256 differs"):
        GATE_D.load_frozen_m1_full_record()


def test_frozen_gate_d_abi_digest_is_exact_and_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected = "9b41f68bba47adc154b10f6d2b5bb8c8cffe89aeb3d1e4fb18f25672429ef6c3"
    assert GATE_D.FROZEN_GATE_D_ABI_SHA256 == expected
    assert GATE_D._sha256_file(EXPERIMENT / "M3_DUAL_RHS_BATCHING_ABI.md") == (
        expected
    )
    assert GATE_D._source_hashes()["abi_sha256"] == expected

    monkeypatch.setattr(GATE_D, "FROZEN_GATE_D_ABI_SHA256", "0" * 64)
    with pytest.raises(AssertionError, match="ABI SHA256 differs"):
        GATE_D._source_hashes()


def _copy_frozen_dataset_contract(destination: Path) -> Path:
    destination.mkdir()
    for name in ("manifest.json", "arrays.npz", "source-evidence.npz"):
        shutil.copy2(DATASET / name, destination / name)
    return destination


def test_frozen_dataset_payload_names_and_actual_bytes_fail_closed(
    tmp_path: Path,
) -> None:
    accepted = GATE_D.validate_frozen_dataset_files(DATASET)
    assert accepted["chemistry_payload_sha256"] == (
        GATE_D.FROZEN_CHEMISTRY_PAYLOAD_SHA256
    )
    assert accepted["source_evidence_sha256"] == (
        GATE_D.FROZEN_SOURCE_EVIDENCE_SHA256
    )

    for case, object_key, label in (
        ("wrong-chemistry-name", "payload", "chemistry_payload"),
        ("wrong-evidence-name", "source_evidence", "source_evidence"),
    ):
        dataset = _copy_frozen_dataset_contract(tmp_path / case)
        manifest_path = dataset / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if object_key == "payload":
            manifest["payload"] = "renamed-arrays.npz"
        else:
            manifest["source_evidence"]["payload"] = "renamed-evidence.npz"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with pytest.raises(
            AssertionError, match=rf"frozen {label} manifest binding differs"
        ):
            GATE_D.validate_frozen_dataset_files(dataset)

    for case, filename, label in (
        ("bad-chemistry-bytes", "arrays.npz", "chemistry_payload"),
        ("bad-evidence-bytes", "source-evidence.npz", "source_evidence"),
    ):
        dataset = _copy_frozen_dataset_contract(tmp_path / case)
        payload = dataset / filename
        raw = bytearray(payload.read_bytes())
        raw[-1] ^= 1
        payload.write_bytes(raw)
        with pytest.raises(AssertionError, match=rf"frozen {label} bytes differ"):
            GATE_D.validate_frozen_dataset_files(dataset)


def test_publication_settings_and_arm_table_fail_closed() -> None:
    assert GATE_D.ARM_ENTRY_POINTS == {
        "control": "solve_control",
        "split": "solve_split",
        "batched": "solve_batched",
    }
    assert GATE_D.FROZEN_BLOCK_ORDER == {
        "a": ("control", "split", "batched"),
        "b": ("split", "batched", "control"),
        "c": ("batched", "control", "split"),
    }
    base = {
        "cmaddr": None,
        "timestep": 0,
        "max_iterations": 128,
        "replace_interval": 8,
        "rtol": 1.0e-5,
        "atol": 1.0e-7,
        "total_charge": 0.0,
    }
    GATE_D.validate_publication_settings(SimpleNamespace(**base))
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
            GATE_D.validate_publication_settings(SimpleNamespace(**changed))


def test_three_arm_path_audit_is_six_words_and_fail_closed(
    prepared, captures
) -> None:
    expected = {
        "control": [0, 43, 43, 0, 0, 0],
        "split": [1, 43, 0, 43, 0, 0],
        "batched": [2, 43, 0, 0, 43, 0],
    }
    for arm, values in expected.items():
        assert GATE_D.expected_path_audit(arm).tolist() == values
        GATE_D.validate_path_audit(
            arm,
            captures[arm].path_audit.reshape(GATE_D.HEIGHT, GATE_D.WIDTH, 6),
            expected_gathers=43,
        )

    bad_audit = captures["batched"].path_audit.copy()
    bad_audit[:, 5] = 1
    with pytest.raises(AssertionError, match="expected counters"):
        GATE_D.validate_path_audit(
            "batched", bad_audit.reshape(7, 15, 6), expected_gathers=43
        )
    with pytest.raises(AssertionError, match="shape is invalid"):
        GATE_D.validate_path_audit(
            "control", np.zeros((7, 15, 5), dtype=np.uint32), expected_gathers=43
        )
    with pytest.raises(ValueError, match="unknown Gate D arm"):
        GATE_D.expected_path_audit("unknown")


def test_status_stats_and_metrics_remain_gate_c_fail_closed(
    prepared, captures
) -> None:
    control = captures["control"]
    GATE_D.validate_status(
        prepared, control.status_words.reshape(GATE_D.HEIGHT, GATE_D.WIDTH, 4)
    )
    GATE_D.validate_stats(control.stats.reshape(GATE_D.HEIGHT, GATE_D.WIDTH, 8))
    GATE_D.validate_metrics(
        control.metrics.reshape(GATE_D.HEIGHT, GATE_D.WIDTH, 16)
    )

    bad_status = control.status_words.copy()
    bad_status[104, 0] = 0
    with pytest.raises(AssertionError, match="full-solve status bitwise mismatch"):
        GATE_D.validate_status(prepared, bad_status.reshape(7, 15, 4))
    bad_stats = control.stats.copy()
    bad_stats[:, 0] = 42
    with pytest.raises(AssertionError, match="expected stats"):
        GATE_D.validate_stats(bad_stats.reshape(7, 15, 8))
    bad_metrics = control.metrics.copy()
    bad_metrics[:, 15] = np.float32(1.0)
    with pytest.raises(AssertionError, match="reserved metric"):
        GATE_D.validate_metrics(bad_metrics.reshape(7, 15, 16))


def test_single_capture_and_all_pairwise_three_arm_parity(
    prepared, captures
) -> None:
    for arm, capture in captures.items():
        validation = GATE_D.validate_single_capture(arm, capture, prepared)
        assert validation["timestamps"]["gather_count"] == 43
        assert validation["iteration_traces"]["active_masks"] == (
            [3] * 41 + [2, 2]
        )

    evidence = GATE_D.validate_three_arm_parity(captures, prepared)
    assert evidence["all_pairwise_scientific_trace_bitwise_equal"] is True
    assert evidence["first_mismatch"] is None
    assert evidence["compared_arm_pairs"] == [
        ["control", "split"],
        ["control", "batched"],
        ["split", "batched"],
    ]
    assert evidence["excluded_array"] == "path_audit"
    assert evidence["active_p_negative_zero_scan"]["counts"] == {
        "control": 0,
        "split": 0,
        "batched": 0,
    }
    assert evidence["active_p_negative_zero_scan"][
        "no_active_negative_zero"
    ] is True
    assert set(evidence["compared_arrays"]) == {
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
    assert evidence["path_audits"]["control"]["sha256"] != evidence[
        "path_audits"
    ]["split"]["sha256"]

    bad_x = captures["batched"].x.copy()
    bad_x.view(np.uint32)[104, 1] ^= np.uint32(1)
    with pytest.raises(AssertionError, match="control versus batched x bitwise"):
        GATE_D.validate_three_arm_parity(
            {**captures, "batched": replace(captures["batched"], x=bad_x)},
            prepared,
        )
    with pytest.raises(ValueError, match="requires control, split, and batched"):
        GATE_D.validate_three_arm_parity(
            {"control": captures["control"], "split": captures["split"]},
            prepared,
        )


def test_timestamp_trace_is_per_event_and_fail_closed(captures) -> None:
    control = captures["control"]
    evidence = GATE_D.validate_timestamps(control)
    assert evidence["whole_envelope_cycles"] == 1_200_000
    assert evidence["per_event_envelope_cycles"] == [100] * 43
    assert evidence["sum_event_envelope_cycles"] == 4_300
    assert evidence["unused_records_bitwise_zero"] is True

    bad_containment = control.gather_trace_words.copy()
    bad_containment[71, 4, :3] = _u48_words(
        np.asarray([3_000_000], dtype=np.int64)
    )[0]
    with pytest.raises(AssertionError, match="containment failed"):
        GATE_D.validate_timestamps(
            replace(control, gather_trace_words=bad_containment)
        )
    bad_unused = control.gather_trace_words.copy()
    bad_unused[0, 43, 0] = 1
    with pytest.raises(AssertionError, match="unused gather timestamp"):
        GATE_D.validate_timestamps(
            replace(control, gather_trace_words=bad_unused)
        )
    with pytest.raises(AssertionError, match="whole timestamp envelope"):
        GATE_D.validate_timestamps(replace(control, cycles=control.cycles + 1))


def test_iteration_transcript_closes_every_spmv(prepared, captures) -> None:
    control = captures["control"]
    evidence = GATE_D.validate_iteration_traces(control, prepared)
    assert evidence["gather_count"] == 43
    assert evidence["unused_records_bitwise_zero"] is True
    assert evidence["active_negative_zero_count"] == 0
    assert evidence["active_negative_zero_locations_rank_event_rhs"] == []

    negative_zero_p = control.p_trace.copy()
    negative_zero_p.view(np.uint32)[0, 0, 0] = np.uint32(0x80000000)
    negative_zero_ap = control.ap_trace.copy()
    negative_zero_ap[:, 0, :] = M1._spmv(prepared, negative_zero_p[:, 0, :])
    negative_zero_evidence = GATE_D.validate_iteration_traces(
        replace(control, p_trace=negative_zero_p, ap_trace=negative_zero_ap),
        prepared,
    )
    assert negative_zero_evidence["active_negative_zero_count"] == 1
    assert negative_zero_evidence[
        "active_negative_zero_locations_rank_event_rhs"
    ] == [[0, 0, 0]]

    bad_ap = control.ap_trace.copy()
    # The transcript contract is ordered-f32 bitwise, not a numerical
    # tolerance: a single representable-step corruption must be rejected.
    bad_ap.view(np.uint32)[19, 17, 1] ^= np.uint32(1)
    with pytest.raises(AssertionError, match="Ap trace event 17"):
        GATE_D.validate_iteration_traces(
            replace(control, ap_trace=bad_ap), prepared
        )
    bad_active = control.active_trace.copy()
    bad_active[:, 41] = 3
    with pytest.raises(AssertionError, match="expected active_trace"):
        GATE_D.validate_iteration_traces(
            replace(control, active_trace=bad_active), prepared
        )


def test_chemistry_rejects_fresh_residual_and_charge_corruption(
    prepared, captures
) -> None:
    control = captures["control"]
    evidence = GATE_D.validate_chemistry("control", control, prepared)
    assert evidence["gates"]["neutrality_error"] <= 2.0e-5
    assert evidence["frozen_m1_metrics_stats_phase_bitwise"] is True

    bad_fresh = control.fresh_residual.copy()
    bad_fresh[0, 0] += np.float32(0.1)
    with pytest.raises(AssertionError, match="exported fresh residual"):
        GATE_D.validate_chemistry(
            "control", replace(control, fresh_residual=bad_fresh), prepared
        )
    bad_q = control.q.copy()
    bad_q[0] += np.float32(0.1)
    with pytest.raises(AssertionError):
        GATE_D.validate_chemistry(
            "control", replace(control, q=bad_q), prepared
        )


def test_capture_roundtrip_is_lossless_exclusive_and_schema_checked(
    captures, tmp_path: Path
) -> None:
    control = captures["control"]
    path = tmp_path / "capture.npz"
    metadata = {"schema": GATE_D.CAPTURE_SCHEMA, "arm": "control"}
    digest = GATE_D.save_capture(path, control, metadata)
    assert len(digest) == 64
    loaded, loaded_metadata = GATE_D.load_capture(path)
    assert loaded_metadata == metadata
    for name, array in GATE_D._all_capture_arrays(control).items():
        np.testing.assert_array_equal(
            GATE_D._all_capture_arrays(loaded)[name].view(np.uint8),
            array.view(np.uint8),
        )
    np.testing.assert_array_equal(loaded.time_words, control.time_words)
    np.testing.assert_array_equal(
        loaded.gather_trace_words, control.gather_trace_words
    )
    with pytest.raises(FileExistsError):
        GATE_D.save_capture(path, control, metadata)


def test_endpoint_records_pair_deltas_and_conditionally_recovery() -> None:
    evidence = GATE_D._endpoint_record(
        {
            "control": [100, 100, 100],
            "split": [120, 120, 120],
            "batched": [110, 110, 110],
        }
    )
    assert evidence["arms"]["batched"] == {
        "individual": [110, 110, 110],
        "median": 110,
        "minimum": 110,
        "maximum": 110,
        "identical": True,
    }
    assert evidence["median_deltas"] == {
        "split_minus_control": 20,
        "batched_minus_split": -10,
        "batched_minus_control": 10,
    }
    assert evidence["paired_delta_cycles"]["batched_minus_split"][
        "individual"
    ] == [-10, -10, -10]
    assert evidence["recovered_fraction_split_control_denominator"] == 0.5
    assert evidence["predeclared_outcome"] == (
        "batching_helps_exact_deficit_remains"
    )

    no_denominator = GATE_D._endpoint_record(
        {
            "control": [100, 100, 100],
            "split": [90, 90, 90],
            "batched": [105, 105, 105],
        }
    )
    assert "recovered_fraction_split_control_denominator" not in no_denominator
    assert no_denominator["predeclared_outcome"] == "batching_hypothesis_reversed"
    reaches_control = GATE_D._endpoint_record(
        {
            "control": [100, 100, 100],
            "split": [120, 120, 120],
            "batched": [100, 100, 100],
        }
    )
    assert reaches_control["predeclared_outcome"] == (
        "batching_improves_and_batched_matches_control"
    )
    assert reaches_control["predeclared_conditions"] == {
        "batched_faster_than_split": True,
        "batched_equal_to_split": False,
        "batched_reaches_or_beats_control": True,
        "batched_equal_to_control": True,
    }

    equality = GATE_D._endpoint_record(
        {
            "control": [100, 100, 100],
            "split": [120, 120, 120],
            "batched": [120, 120, 120],
        }
    )
    assert equality["median_deltas"]["batched_minus_split"] == 0
    assert equality["predeclared_outcome"] == (
        "batching_hypothesis_unsupported_equal_to_split"
    )
    assert equality["predeclared_conditions"]["batched_equal_to_split"] is True

    beats_control = GATE_D._endpoint_record(
        {
            "control": [100, 100, 100],
            "split": [120, 120, 120],
            "batched": [90, 90, 90],
        }
    )
    assert beats_control["predeclared_outcome"] == (
        "batching_improves_and_batched_beats_control"
    )

    # Outcomes and recovery are medians of matched within-block differences,
    # not differences between the independently sorted arm medians.
    paired = GATE_D._endpoint_record(
        {
            "control": [0, 100, 100],
            "split": [10, 10, 110],
            "batched": [5, 5, 105],
        }
    )
    assert paired["arms"]["control"]["median"] == 100
    assert paired["arms"]["split"]["median"] == 10
    assert paired["median_deltas"] == {
        "split_minus_control": 10,
        "batched_minus_split": -5,
        "batched_minus_control": 5,
    }
    assert paired["paired_delta_cycles"]["split_minus_control"][
        "individual"
    ] == [10, -90, 10]
    assert paired["recovered_fraction_split_control_denominator"] == 0.5
    assert paired["predeclared_outcome"] == (
        "batching_helps_exact_deficit_remains"
    )
    with pytest.raises(ValueError, match="requires all three"):
        GATE_D._endpoint_record(
            {"control": [1, 1, 1], "split": [2, 2, 2]}
        )
    with pytest.raises(ValueError, match="require three values"):
        GATE_D._timing_summary([1, 1])


def _synthetic_gate_d_compile_tree(root: Path) -> Path:
    compile_path = root / "compiled"
    compile_path.mkdir()
    (compile_path / "out.json").write_text(
        json.dumps(
            {
                "params": {
                    "width": 15,
                    "height": 7,
                    "N": 105,
                    "MAX_DEGREE": 66,
                    "REDUCE_COLOR_ID": 8,
                    "REPLACE_INTERVAL": 8,
                    "MAX_GATHER_RECORDS": 128,
                }
            }
        ),
        encoding="utf-8",
    )
    (compile_path / "program.elf").write_bytes(b"synthetic compiled program\n")
    return compile_path


def _install_fake_materialization_runtime(
    monkeypatch: pytest.MonkeyPatch,
    writes: dict[str, bytes],
    expected: dict[str, bytes],
) -> list[str]:
    calls: list[str] = []

    class FakeSdkRuntime:
        def __init__(self, name: str, *, cmaddr, suppress_simfab_trace: bool):
            assert cmaddr is None
            assert suppress_simfab_trace is True
            calls.append("construct")
            compile_path = Path(name)
            for relative, payload in writes.items():
                path = compile_path / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(payload)

        def load(self) -> None:
            calls.append("load")

        def run(self) -> None:
            calls.append("run")

        def stop(self) -> None:
            calls.append("stop")
            Path("simconfig.json").write_text("{}\n", encoding="utf-8")
            Path("sim_stats.json").write_text("{}\n", encoding="utf-8")
            Path("sim.log").write_text(
                "synthetic no-launch lifecycle\n", encoding="utf-8"
            )

    monkeypatch.setattr(GATE_D, "_sdk_runtime_class", lambda: FakeSdkRuntime)
    monkeypatch.setattr(
        GATE_D,
        "EXPECTED_RUNTIME_SUPPORT_ARTIFACTS",
        {
            relative: hashlib.sha256(payload).hexdigest()
            for relative, payload in expected.items()
        },
    )
    return calls


def test_sdk_support_materialization_is_two_stable_no_launch_lifecycles(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    compile_path = _synthetic_gate_d_compile_tree(tmp_path)
    payloads = {
        "generated/MEMCPY_XY_ROUTES.elf": b"routes",
        "generated/coord.elf": b"coordinates",
        "generated/default.elf": b"default",
    }
    calls = _install_fake_materialization_runtime(
        monkeypatch, payloads, payloads
    )
    initial_runtime = tmp_path / "materialization-initial"
    initial_runtime.mkdir()
    initial = GATE_D.materialize_runtime_support_artifacts(
        compile_path,
        initial_runtime,
        pass_name="initial",
        trace_options={"suppress_simfab_trace": True},
    )
    assert calls == ["construct", "load", "run", "stop"]
    assert initial["added_files"] == sorted(payloads)
    assert initial["removed_files"] == []
    assert initial["modified_files"] == []
    assert initial["lifecycle"] == {
        "construct": 1,
        "load": 1,
        "run": 1,
        "stop": 1,
        "get_id": 0,
        "memcpy_h2d": 0,
        "memcpy_d2h": 0,
        "launch": 0,
        "capture": 0,
    }
    assert initial["timing_eligible"] is False
    assert initial["status"] == "materialization-passed"

    verify_runtime = tmp_path / "materialization-verify"
    verify_runtime.mkdir()
    verify = GATE_D.materialize_runtime_support_artifacts(
        compile_path,
        verify_runtime,
        pass_name="verify",
        trace_options={"suppress_simfab_trace": True},
    )
    assert calls == [
        "construct",
        "load",
        "run",
        "stop",
        "construct",
        "load",
        "run",
        "stop",
    ]
    assert verify["added_files"] == []
    assert verify["removed_files"] == []
    assert verify["modified_files"] == []
    assert (
        verify["compiled_tree_sha256_before"]
        == verify["compiled_tree_sha256_after"]
    )


@pytest.mark.parametrize(
    ("failure", "message"),
    (
        ("missing", "outside the frozen support-artifact contract"),
        ("extra", "outside the frozen support-artifact contract"),
        ("wrong-hash", "differ from the frozen set"),
    ),
)
def test_sdk_support_materialization_rejects_bad_generated_outputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
    message: str,
) -> None:
    compile_path = _synthetic_gate_d_compile_tree(tmp_path)
    expected = {
        "generated/MEMCPY_XY_ROUTES.elf": b"routes",
        "generated/coord.elf": b"coordinates",
        "generated/default.elf": b"default",
    }
    writes = dict(expected)
    if failure == "missing":
        writes.pop("generated/coord.elf")
    elif failure == "extra":
        writes["generated/unexpected.elf"] = b"unexpected"
    else:
        writes["generated/default.elf"] = b"wrong"
    _install_fake_materialization_runtime(monkeypatch, writes, expected)
    runtime_dir = tmp_path / "materialization-initial"
    runtime_dir.mkdir()
    with pytest.raises(AssertionError, match=message):
        GATE_D.materialize_runtime_support_artifacts(
            compile_path,
            runtime_dir,
            pass_name="initial",
            trace_options={"suppress_simfab_trace": True},
        )


def test_sdk_support_verification_rejects_preexisting_wrong_or_extra_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    compile_path = _synthetic_gate_d_compile_tree(tmp_path)
    expected = {
        "generated/MEMCPY_XY_ROUTES.elf": b"routes",
        "generated/coord.elf": b"coordinates",
        "generated/default.elf": b"default",
    }
    for relative, payload in expected.items():
        path = compile_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    (compile_path / "generated" / "unexpected.elf").write_bytes(b"unexpected")
    calls = _install_fake_materialization_runtime(
        monkeypatch, expected, expected
    )
    runtime_dir = tmp_path / "materialization-verify"
    runtime_dir.mkdir()
    with pytest.raises(AssertionError, match="requires exactly"):
        GATE_D.materialize_runtime_support_artifacts(
            compile_path,
            runtime_dir,
            pass_name="verify",
            trace_options={"suppress_simfab_trace": True},
        )
    assert calls == []

    (compile_path / "generated" / "unexpected.elf").unlink()
    (compile_path / "generated" / "coord.elf").write_bytes(b"wrong")
    with pytest.raises(AssertionError, match="hashes differ before"):
        GATE_D.materialize_runtime_support_artifacts(
            compile_path,
            runtime_dir,
            pass_name="verify",
            trace_options={"suppress_simfab_trace": True},
        )
    assert calls == []


def test_compiled_file_snapshot_rejects_symlinks(tmp_path: Path) -> None:
    compile_path = _synthetic_gate_d_compile_tree(tmp_path)
    generated = compile_path / "generated"
    generated.mkdir()
    link = generated / "linked.elf"
    try:
        link.symlink_to(compile_path / "program.elf")
    except OSError as exc:
        pytest.skip(f"symlink creation unavailable: {exc}")
    with pytest.raises(AssertionError, match="forbidden symlinks"):
        GATE_D._compiled_file_hashes(compile_path)


@dataclass(frozen=True)
class _CaptureCohort:
    paths: dict[str, Path]
    runtime_paths: dict[str, Path]
    compile_path: Path
    sdk_path: Path
    sdk_hash: str
    manifest_digest: str
    results_root: Path
    expected_support_artifacts: dict[str, str]

    def aggregate_kwargs(self) -> dict[str, object]:
        return {
            "runtime_paths": self.runtime_paths,
            "sdk_artifact_path_label": str(self.sdk_path.resolve()),
            "sdk_artifact_sha256": self.sdk_hash,
            "pre_run_manifest_sha256": self.manifest_digest,
        }


def _write_nine_capture_cohort(
    prepared, captures, tmp_path: Path
) -> _CaptureCohort:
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
    compiled_before = GATE_D._compiled_tree_sha256(compile_path)
    support_payloads = {
        "generated/MEMCPY_XY_ROUTES.elf": b"synthetic routes",
        "generated/coord.elf": b"synthetic coordinates",
        "generated/default.elf": b"synthetic default",
    }
    expected_support_artifacts = {
        relative: hashlib.sha256(payload).hexdigest()
        for relative, payload in support_payloads.items()
    }
    for relative, payload in support_payloads.items():
        path = compile_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    compiled_after = GATE_D._compiled_tree_sha256(compile_path)
    sdk_path = tmp_path / "sdk.sif"
    sdk_path.write_bytes(b"test-gate-d-sdk")
    # Aggregate provenance is bound to the preregistered SDK digest. The unit
    # test uses a path label only; it does not need the multi-gigabyte SDK SIF.
    sdk_hash = GATE_D.FROZEN_SDK_ARTIFACT_SHA256

    results_root = tmp_path / "results"
    logs = results_root / "logs"
    logs.mkdir(parents=True)
    (logs / "compile.log").write_bytes(b"synthetic Gate D compile log\n")
    (logs / "sdk-artifact.sha256").write_text(
        f"{sdk_hash}  {sdk_path.resolve()}\n", encoding="ascii"
    )
    expected_support_record = {
        relative: {
            "sha256": digest,
            "size_bytes": (compile_path / relative).stat().st_size,
        }
        for relative, digest in sorted(expected_support_artifacts.items())
    }
    for pass_name in GATE_D.MATERIALIZATION_PASSES:
        materialization_dir = results_root / f"materialization-{pass_name}"
        materialization_dir.mkdir()
        (materialization_dir / "simconfig.json").write_text(
            '{"fabric":"synthetic-materialization"}\n', encoding="utf-8"
        )
        (materialization_dir / "sim_stats.json").write_text(
            json.dumps({"pass": pass_name}) + "\n", encoding="utf-8"
        )
        (materialization_dir / "sim.log").write_text(
            f"synthetic materialization simulator log for {pass_name}\n",
            encoding="utf-8",
        )
        if pass_name == "initial":
            before_count = 1
            before_hash = compiled_before
            added_files = sorted(expected_support_artifacts)
        else:
            before_count = 4
            before_hash = compiled_after
            added_files = []
        record = {
            "experiment": (
                "006_cho105_sparse_wse_m3_dual_rhs_batching_"
                "sdk_materialization"
            ),
            "target": "wse3-fabric-simulator",
            "pass": pass_name,
            "lifecycle": dict(GATE_D.NO_LAUNCH_LIFECYCLE),
            "added_files": added_files,
            "removed_files": [],
            "modified_files": [],
            "support_artifacts": expected_support_record,
            "compiled_file_count_before": before_count,
            "compiled_file_count_after": 4,
            "compiled_tree_sha256_before": before_hash,
            "compiled_tree_sha256_after": compiled_after,
            "runtime_artifacts": GATE_D._runtime_artifact_hashes(
                materialization_dir
            ),
            "suppress_simfab_trace": True,
            "timing_eligible": False,
            "status": "materialization-passed",
            "sdk_artifact_path_label": str(sdk_path.resolve()),
            "sdk_artifact_sha256": sdk_hash,
        }
        (logs / f"materialize-{pass_name}.json").write_text(
            json.dumps(record, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        compact = json.dumps(record, sort_keys=True, separators=(",", ":"))
        (logs / f"materialize-{pass_name}.log").write_text(
            f"synthetic SDK wrapper preamble\nRESULT_JSON={compact}\n",
            encoding="utf-8",
        )
    (logs / "materialization-audit.json").write_text(
        '{"status":"materialization-evidence-passed"}\n', encoding="utf-8"
    )
    (logs / "materialization-audit.log").write_text(
        "synthetic materialization evidence audit\n", encoding="utf-8"
    )
    manifest_path = logs / "PRE_RUN_ARTIFACTS.sha256"
    manifest_path.write_bytes(
        b"0123456789abcdef  synthetic-frozen-publication-input\n"
    )
    manifest_digest = GATE_D._sha256_file(manifest_path)
    (logs / "PRE_RUN_ARTIFACTS.root.sha256").write_text(
        f"{manifest_digest}  PRE_RUN_ARTIFACTS.sha256\n",
        encoding="ascii",
        newline="\n",
    )

    runtime_paths: dict[str, Path] = {}
    for block in GATE_D.BLOCKS:
        for arm in GATE_D.ARM_ENTRY_POINTS:
            name = f"{block}_{arm}"
            runtime_dir = results_root / f"block-{block}" / arm
            runtime_dir.mkdir(parents=True)
            (runtime_dir / "simconfig.json").write_text(
                '{"fabric":"synthetic-gate-d"}\n', encoding="utf-8"
            )
            (runtime_dir / "sim_stats.json").write_text(
                json.dumps({"invocation": f"block-{block}-{arm}"}) + "\n",
                encoding="utf-8",
            )
            (runtime_dir / "sim.log").write_text(
                f"synthetic simulator log for block-{block}-{arm}\n",
                encoding="utf-8",
            )
            runtime_paths[name] = runtime_dir

    build_artifacts = GATE_D._build_artifact_hashes(
        runtime_paths["a_control"], manifest_digest
    )
    original_support_artifacts = GATE_D.EXPECTED_RUNTIME_SUPPORT_ARTIFACTS
    GATE_D.EXPECTED_RUNTIME_SUPPORT_ARTIFACTS = expected_support_artifacts
    try:
        materialization_evidence = GATE_D._validate_materialization_evidence(
            compile_path,
            results_root,
            sdk_artifact_path_label=str(sdk_path.resolve()),
            sdk_artifact_sha256=sdk_hash,
        )
    finally:
        GATE_D.EXPECTED_RUNTIME_SUPPORT_ARTIFACTS = original_support_artifacts
    common = {
        "schema": GATE_D.CAPTURE_SCHEMA,
        "dataset_id": GATE_D.DATASET_ID,
        "source_timestep": 0,
        "settings": GATE_D.publication_settings(),
        "compile_out_json_sha256": GATE_D._sha256_file(
            compile_path / "out.json"
        ),
        "compiled_tree_sha256": GATE_D._compiled_tree_sha256(compile_path),
        "compile_parameters": GATE_D._compile_parameters(compile_path),
        "source_hashes": GATE_D._source_hashes(),
        "input_hashes": GATE_D._input_hashes(prepared),
        "build_artifacts": build_artifacts,
        "materialization_evidence": materialization_evidence,
        "suppress_simfab_trace": True,
        "sdk_artifact_sha256": sdk_hash,
        "sdk_artifact_path_label": str(sdk_path.resolve()),
        "pre_run_manifest_sha256": manifest_digest,
    }
    paths: dict[str, Path] = {}
    for block in GATE_D.BLOCKS:
        for arm in GATE_D.ARM_ENTRY_POINTS:
            name = f"{block}_{arm}"
            metadata = dict(common)
            metadata.update(
                {
                    "arm": arm,
                    "entry_point": GATE_D.ARM_ENTRY_POINTS[arm],
                    "invocation_id": f"block-{block}-{arm}",
                    # Singularity may reuse its namespace-local PID.
                    "container_process_id": 42,
                    "runtime_artifacts": GATE_D._runtime_artifact_hashes(
                        runtime_paths[name]
                    ),
                }
            )
            path = results_root / "captures" / f"block-{block}-{arm}.npz"
            GATE_D.save_capture(path, replace(captures[arm]), metadata)
            paths[name] = path
    return _CaptureCohort(
        paths=paths,
        runtime_paths=runtime_paths,
        compile_path=compile_path,
        sdk_path=sdk_path,
        sdk_hash=sdk_hash,
        manifest_digest=manifest_digest,
        results_root=results_root,
        expected_support_artifacts=expected_support_artifacts,
    )


@contextmanager
def _cohort_support_contract(cohort: _CaptureCohort):
    original = GATE_D.EXPECTED_RUNTIME_SUPPORT_ARTIFACTS
    GATE_D.EXPECTED_RUNTIME_SUPPORT_ARTIFACTS = (
        cohort.expected_support_artifacts
    )
    try:
        yield
    finally:
        GATE_D.EXPECTED_RUNTIME_SUPPORT_ARTIFACTS = original


def _rewrite_materialization_record(
    cohort: _CaptureCohort, pass_name: str, record: dict[str, object]
) -> None:
    logs = cohort.results_root / "logs"
    (logs / f"materialize-{pass_name}.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    compact = json.dumps(record, sort_keys=True, separators=(",", ":"))
    (logs / f"materialize-{pass_name}.log").write_text(
        f"synthetic SDK wrapper preamble\nRESULT_JSON={compact}\n",
        encoding="utf-8",
    )


def test_materialization_evidence_crosslinks_passes_and_live_tree(
    prepared, captures, tmp_path: Path
) -> None:
    cohort = _write_nine_capture_cohort(prepared, captures, tmp_path)
    with _cohort_support_contract(cohort):
        valid = GATE_D._validate_materialization_evidence(
            cohort.compile_path,
            cohort.results_root,
            sdk_artifact_path_label=str(cohort.sdk_path.resolve()),
            sdk_artifact_sha256=cohort.sdk_hash,
        )
    assert valid["status"] == "materialization-evidence-passed"
    assert valid["compiled_tree_sha256"] == GATE_D._compiled_tree_sha256(
        cohort.compile_path
    )

    # Simulate a non-generated compiled-file mutation between the two process
    # records. Even if the verify record and live tree agree, the initial
    # after-tree remains an immutable cross-pass anchor and must reject it.
    out_json = cohort.compile_path / "out.json"
    out_json.write_bytes(out_json.read_bytes() + b"\n")
    changed_tree = GATE_D._compiled_tree_sha256(cohort.compile_path)
    verify_path = cohort.results_root / "logs" / "materialize-verify.json"
    verify = json.loads(verify_path.read_text(encoding="utf-8"))
    verify["compiled_tree_sha256_before"] = changed_tree
    verify["compiled_tree_sha256_after"] = changed_tree
    _rewrite_materialization_record(cohort, "verify", verify)
    with _cohort_support_contract(cohort):
        with pytest.raises(AssertionError, match="cross-pass"):
            GATE_D._validate_materialization_evidence(
                cohort.compile_path,
                cohort.results_root,
                sdk_artifact_path_label=str(cohort.sdk_path.resolve()),
                sdk_artifact_sha256=cohort.sdk_hash,
            )


def test_materialization_evidence_rehashes_setup_runtime_artifacts(
    prepared, captures, tmp_path: Path
) -> None:
    cohort = _write_nine_capture_cohort(prepared, captures, tmp_path)
    sim_log = cohort.results_root / "materialization-verify" / "sim.log"
    sim_log.write_bytes(sim_log.read_bytes() + b"post-record mutation\n")
    with _cohort_support_contract(cohort):
        with pytest.raises(AssertionError, match="evidence fields differ"):
            GATE_D._validate_materialization_evidence(
                cohort.compile_path,
                cohort.results_root,
                sdk_artifact_path_label=str(cohort.sdk_path.resolve()),
                sdk_artifact_sha256=cohort.sdk_hash,
            )


def _aggregate_cohort(cohort: _CaptureCohort, prepared) -> dict[str, object]:
    return _aggregate_cohort_with(cohort, prepared)


def _aggregate_cohort_with(
    cohort: _CaptureCohort,
    prepared,
    *,
    paths: dict[str, Path] | None = None,
    kwargs: dict[str, object] | None = None,
) -> dict[str, object]:
    with _cohort_support_contract(cohort):
        return GATE_D.aggregate_captures(
            cohort.paths if paths is None else paths,
            prepared,
            cohort.compile_path,
            **(cohort.aggregate_kwargs() if kwargs is None else kwargs),
        )


def test_nine_process_aggregate_checks_parity_replication_and_endpoints(
    prepared, captures, tmp_path: Path
) -> None:
    cohort = _write_nine_capture_cohort(
        prepared, captures, tmp_path
    )
    record = _aggregate_cohort(cohort, prepared)
    assert record["status"] == "passed"
    assert set(record["blocks"]) == {"a", "b", "c"}
    assert all(
        block["all_pairwise_scientific_trace_bitwise_equal"]
        for block in record["blocks"].values()
    )
    replication = record["replications"]
    assert replication["block_count"] == 3
    assert replication["replications_per_arm"] == 3
    assert replication["separate_cs_python_arm_invocations"] == 9
    assert replication["container_process_ids_required_unique"] is False
    assert replication["frozen_balanced_order"] == {
        "a": ["control", "split", "batched"],
        "b": ["split", "batched", "control"],
        "c": ["batched", "control", "split"],
    }
    for arm in GATE_D.ARM_ENTRY_POINTS:
        assert replication["arms"][arm]["replication_count"] == 3
        assert replication["arms"][arm]["full_solve_cycles_identical"] is True
        assert replication["arms"][arm][
            "per_event_gather_cycles_identical"
        ] is True

    full = record["measurement"]["full_solve_cycles"]
    assert full["arms"]["control"]["individual"] == [1_200_000] * 3
    assert full["arms"]["split"]["individual"] == [1_242_000] * 3
    assert full["arms"]["batched"]["individual"] == [1_220_000] * 3
    assert full["median_deltas"] == {
        "split_minus_control": 42_000,
        "batched_minus_split": -22_000,
        "batched_minus_control": 20_000,
    }
    assert full["recovered_fraction_split_control_denominator"] == pytest.approx(
        22_000 / 42_000
    )

    gathers = record["measurement"]["sum_gather_envelope_cycles"]
    assert gathers["arms"]["control"]["individual"] == [4_300] * 3
    assert gathers["arms"]["split"]["individual"] == [4_730] * 3
    assert gathers["arms"]["batched"]["individual"] == [4_472] * 3
    assert gathers["median_deltas"] == {
        "split_minus_control": 430,
        "batched_minus_split": -258,
        "batched_minus_control": 172,
    }
    assert gathers[
        "recovered_fraction_split_control_denominator"
    ] == pytest.approx(0.6)

    traffic = record["traffic"]
    assert traffic["control"]["payload_word_hops"] == 13_343_702
    assert traffic["split"]["payload_word_hops"] == 3_862_202
    assert traffic["batched"]["payload_word_hops"] == 3_862_202
    assert traffic["exact_arms_payload_word_hops_identical"] is True
    assert traffic["saved_payload_word_hops"] == 9_481_500
    assert len(record["provenance"]["capture_files"]) == 9


def test_aggregate_and_replication_fail_closed(
    prepared, captures, tmp_path: Path
) -> None:
    cohort = _write_nine_capture_cohort(
        prepared, captures, tmp_path
    )
    missing = dict(cohort.paths)
    missing.pop("c_split")
    with pytest.raises(ValueError, match="aggregate capture keys"):
        _aggregate_cohort_with(cohort, prepared, paths=missing)
    missing_runtime = dict(cohort.runtime_paths)
    missing_runtime.pop("c_split")
    kwargs = cohort.aggregate_kwargs()
    kwargs["runtime_paths"] = missing_runtime
    with pytest.raises(ValueError, match="aggregate runtime directory keys"):
        _aggregate_cohort_with(cohort, prepared, kwargs=kwargs)
    kwargs = cohort.aggregate_kwargs()
    kwargs["sdk_artifact_sha256"] = "0" * 64
    with pytest.raises(AssertionError, match="SDK artifact SHA256 differs"):
        _aggregate_cohort_with(cohort, prepared, kwargs=kwargs)

    capture, metadata = GATE_D.load_capture(cohort.paths["c_split"])
    metadata["invocation_id"] = "block-c-wrong"
    bad_path = tmp_path / "bad-invocation.npz"
    GATE_D.save_capture(bad_path, capture, metadata)
    bad_paths = {**cohort.paths, "c_split": bad_path}
    with pytest.raises(AssertionError, match="wrong invocation ID"):
        _aggregate_cohort_with(cohort, prepared, paths=bad_paths)

    control = captures["control"]
    drifted_end = _u48_words(
        np.full(
            GATE_D.N_ATOMS,
            1_000_000 + 10 + control.cycles + 1,
            dtype=np.int64,
        )
    )
    drifted = replace(
        control,
        cycles=control.cycles + 1,
        time_words=np.concatenate((control.time_words[:, :3], drifted_end), axis=1),
    )
    drift = GATE_D._replication_gate(
        "control", [control, replace(control), drifted]
    )
    assert drift["full_solve_cycles_identical"] is False
    assert drift["timing_deterministic"] is False
    assert drift["timing_drift_observed"] is True
    with pytest.raises(ValueError, match="exactly three captures"):
        GATE_D._replication_gate("control", [control, replace(control)])


def test_pre_run_manifest_is_cli_anchored_and_fails_closed(
    prepared, captures, tmp_path: Path
) -> None:
    cohort = _write_nine_capture_cohort(prepared, captures, tmp_path)
    runtime_dir = cohort.runtime_paths["a_control"]
    logs = cohort.results_root / "logs"
    manifest_path = logs / "PRE_RUN_ARTIFACTS.sha256"
    anchor_path = logs / "PRE_RUN_ARTIFACTS.root.sha256"
    manifest_bytes = manifest_path.read_bytes()
    anchor_bytes = anchor_path.read_bytes()

    valid = GATE_D._build_artifact_hashes(
        runtime_dir, cohort.manifest_digest
    )
    assert valid["anchored_pre_run_manifest_sha256"] == cohort.manifest_digest

    # Rewriting both mutable files cannot move the digest supplied by the
    # already-running shell process.
    manifest_path.write_bytes(manifest_bytes + b"tampered-after-anchor\n")
    tampered_digest = GATE_D._sha256_file(manifest_path)
    anchor_path.write_text(
        f"{tampered_digest}  PRE_RUN_ARTIFACTS.sha256\n",
        encoding="ascii",
        newline="\n",
    )
    with pytest.raises(AssertionError, match="manifest digest disagreement"):
        GATE_D._build_artifact_hashes(runtime_dir, cohort.manifest_digest)

    manifest_path.write_bytes(manifest_bytes)
    anchor_path.write_bytes(anchor_bytes)
    anchor_path.write_text(
        f"{cohort.manifest_digest} PRE_RUN_ARTIFACTS.sha256\n",
        encoding="ascii",
        newline="\n",
    )
    with pytest.raises(AssertionError, match="must contain exactly one"):
        GATE_D._build_artifact_hashes(runtime_dir, cohort.manifest_digest)

    anchor_path.unlink()
    with pytest.raises(FileNotFoundError, match="build artifacts are missing"):
        GATE_D._build_artifact_hashes(runtime_dir, cohort.manifest_digest)


def test_aggregate_rejects_runtime_artifact_changed_from_child_metadata(
    prepared, captures, tmp_path: Path
) -> None:
    cohort = _write_nine_capture_cohort(prepared, captures, tmp_path)
    sim_log = cohort.runtime_paths["b_split"] / "sim.log"
    sim_log.write_bytes(sim_log.read_bytes() + b"post-child mutation\n")

    with pytest.raises(
        AssertionError,
        match="runtime artifacts differ from the actual files",
    ):
        _aggregate_cohort(cohort, prepared)


def test_aggregate_rejects_capture_path_changed_after_snapshot(
    prepared,
    captures,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cohort = _write_nine_capture_cohort(prepared, captures, tmp_path)
    target = cohort.paths["a_control"].resolve()
    original_loader = GATE_D._load_capture_snapshot
    mutated = False

    def load_then_mutate(path: Path):
        nonlocal mutated
        snapshot = original_loader(path)
        if not mutated and path.resolve() == target:
            path.write_bytes(path.read_bytes() + b"post-snapshot mutation\n")
            mutated = True
        return snapshot

    monkeypatch.setattr(GATE_D, "_load_capture_snapshot", load_then_mutate)
    with pytest.raises(
        AssertionError, match="capture file changed during aggregation"
    ):
        _aggregate_cohort(cohort, prepared)
    assert mutated is True


def test_child_rejects_post_validation_frozen_state_drift_without_capture(
    prepared,
    captures,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runtime_dir = tmp_path / "results" / "block-a" / "control"
    runtime_dir.mkdir(parents=True)
    capture_path = tmp_path / "captures" / "block-a-control.npz"
    args = SimpleNamespace(
        name=str(tmp_path / "compiled"),
        cmaddr=None,
        dataset_dir=DATASET,
        timestep=0,
        max_iterations=GATE_D.PUBLICATION_MAX_ITERATIONS,
        rtol=float(GATE_D.PUBLICATION_RTOL),
        atol=float(GATE_D.PUBLICATION_ATOL),
        replace_interval=GATE_D.REPLACE_INTERVAL,
        total_charge=float(GATE_D.PUBLICATION_TOTAL_CHARGE),
        runtime_dir=runtime_dir,
        keep_simfab_trace=False,
        arm="control",
        capture=capture_path,
        invocation_id="block-a-control",
        sdk_artifact_path_label="/frozen/sdk.sif",
        sdk_artifact_sha256=GATE_D.FROZEN_SDK_ARTIFACT_SHA256,
        pre_run_manifest_sha256="a" * 64,
    )
    states = iter(({"frozen": "before"}, {"frozen": "after"}))
    frozen_calls = 0

    def changing_frozen_state(*_args, **_kwargs):
        nonlocal frozen_calls
        frozen_calls += 1
        return next(states)

    monkeypatch.setattr(
        GATE_D, "_frozen_publication_state", changing_frozen_state
    )
    monkeypatch.setattr(
        GATE_D,
        "_run_binary",
        lambda *_args, **_kwargs: replace(captures["control"]),
    )
    monkeypatch.setattr(
        GATE_D, "validate_single_capture", lambda *_args, **_kwargs: {}
    )
    monkeypatch.setattr(
        GATE_D,
        "_runtime_artifact_hashes",
        lambda _path: {"synthetic": "b" * 64},
    )

    with pytest.raises(
        AssertionError, match="frozen publication state changed"
    ):
        GATE_D.run_arm_child(args, prepared)
    assert frozen_calls == 2
    assert not capture_path.exists()


def test_imported_local_module_origins_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(
            GATE_D.M1,
            "__file__",
            str(tmp_path / "shadow" / "m1_reference.py"),
        )
        with pytest.raises(AssertionError, match="outside the frozen repository"):
            GATE_D._assert_imported_local_module_paths()

    with monkeypatch.context() as patch:
        patch.delattr(GATE_D.M1, "__file__")
        with pytest.raises(AssertionError, match="has no __file__"):
            GATE_D._assert_imported_local_module_paths()


def test_existing_result_verifier_requires_byte_exact_regeneration(
    prepared, captures, tmp_path: Path
) -> None:
    cohort = _write_nine_capture_cohort(prepared, captures, tmp_path)
    record = _aggregate_cohort(cohort, prepared)
    result_path = cohort.results_root / "result.json"
    result_path.write_bytes(GATE_D._pretty_result_bytes(record))

    with _cohort_support_contract(cohort):
        verified = GATE_D.verify_existing_result(
            result_path,
            cohort.paths,
            prepared,
            cohort.compile_path,
            **cohort.aggregate_kwargs(),
        )
    assert verified["status"] == "verification-passed"
    assert verified["verified_result_sha256"] == GATE_D._sha256_file(
        result_path
    )

    result_path.write_bytes(result_path.read_bytes() + b"\n")
    with pytest.raises(AssertionError, match="not byte-exactly equal"):
        with _cohort_support_contract(cohort):
            GATE_D.verify_existing_result(
                result_path,
                cohort.paths,
                prepared,
                cohort.compile_path,
                **cohort.aggregate_kwargs(),
            )


def test_runner_exposes_fail_closed_gate_d_abi() -> None:
    layout = (EXPERIMENT / "layout_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    for symbol in GATE_D.BASE_SYMBOLS + GATE_D.GATE_D_SYMBOLS:
        assert f'@export_name("{symbol}"' in layout
    for entry_point in GATE_D.COMMON_ENTRY_POINTS + tuple(
        GATE_D.ARM_ENTRY_POINTS.values()
    ):
        assert f'@export_name("{entry_point}"' in layout

    source = (EXPERIMENT / "run_m3_dual_rhs_batching.py").read_text(
        encoding="utf-8"
    )
    run_binary = source[
        source.index("def _run_binary(") : source.index("def save_capture(")
    ]
    payload_read = run_binary.index('raw = {')
    assert run_binary.index("validate_status(prepared, status)") < payload_read
    assert run_binary.index("validate_path_audit(") < payload_read
    assert 'symbols["path_audit"], 6' in run_binary
    assert "path_audit.reshape(N_ATOMS, 6)" in run_binary

    single_capture = source[
        source.index("def validate_single_capture(") : source.index(
            "def validate_three_arm_parity("
        )
    ]
    assert single_capture.index("iteration_traces =") < single_capture.index(
        "chemistry ="
    )
    assert single_capture.index("timestamps =") < single_capture.index(
        "chemistry ="
    )
    three_arm = source[
        source.index("def validate_three_arm_parity(") : source.index(
            "def _validate_compile_params("
        )
    ]
    for pair in (
        '("control", "split")',
        '("control", "batched")',
        '("split", "batched")',
    ):
        assert pair in three_arm
    assert 'if key != "path_audit"' in three_arm

    assert "allow_pickle=False" in source
    assert 'with path.open("xb")' in source
    assert 'with output.open("x"' in source
    assert "if any(runtime_dir.iterdir())" in source
    assert '"status": "capture-ready"' in source
    assert '"status": "passed"' in source
    assert "for block in BLOCKS" in source
    assert "len({str(item[\"invocation_id\"])" in source
    assert "!= 9" in source

    source_hashes = GATE_D._source_hashes()
    assert source_hashes["abi_sha256"] == GATE_D._sha256_file(
        EXPERIMENT / "M3_DUAL_RHS_BATCHING_ABI.md"
    )
    assert source_hashes["commands_sha256"] == GATE_D._sha256_file(
        EXPERIMENT / "commands_m3_dual_rhs_batching.sh"
    )
    assert source_hashes["layout_sha256"] == GATE_D._sha256_file(
        EXPERIMENT / "layout_m3_dual_rhs_batching.csl"
    )
    assert source_hashes["pe_sha256"] == GATE_D._sha256_file(
        EXPERIMENT / "pe_m3_dual_rhs_batching.csl"
    )
    assert len(source_hashes["waferqeq_python_tree_sha256"]) == 64


def test_wrapper_freezes_latin_order_isolation_and_pre_run_manifest() -> None:
    wrapper = (EXPERIMENT / "commands_m3_dual_rhs_batching.sh").read_text(
        encoding="utf-8"
    )
    calls = re.findall(
        r'^run_arm "([abc])" "(control|split|batched)"$',
        wrapper,
        flags=re.MULTILINE,
    )
    assert calls == [
        ("a", "control"),
        ("a", "split"),
        ("a", "batched"),
        ("b", "split"),
        ("b", "batched"),
        ("b", "control"),
        ("c", "batched"),
        ("c", "control"),
        ("c", "split"),
    ]
    assert "export PYTHONDONTWRITEBYTECODE=1" in wrapper
    assert "-p no:cacheprovider" in wrapper
    assert "tests/test_experiment006_m3_dual_rhs_batching.py" in wrapper
    assert (
        'readonly FROZEN_SDK_ARTIFACT_PATH="/home/ubuntu/software/cerebras/'
        'sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"'
        in wrapper
    )
    assert (
        'EXPECTED_SDK_ARTIFACT_SHA256="'
        + GATE_D.FROZEN_SDK_ARTIFACT_SHA256
        + '"'
    ) in wrapper

    launcher_function = wrapper[
        wrapper.index("resolve_sdk_launcher()") : wrapper.index(
            "sdk_inventory_contents()"
        )
    ]
    assert 'local path="${SDK_DIRECTORY}/${name}"' in launcher_function
    assert '[[ -f "${path}" && -x "${path}" && ! -L "${path}" ]]' in (
        launcher_function
    )
    assert 'resolved="$(realpath -e -- "${path}")"' in launcher_function
    assert '[[ "$(dirname -- "${resolved}")" == "${SDK_DIRECTORY}" ]]' in (
        launcher_function
    )
    for launcher in ("cs_python", "cslc", "sdk_debug_shell"):
        assert f'"$(resolve_sdk_launcher {launcher})"' in wrapper
    assert (
        "readonly SDK_ARTIFACT_PATH SDK_DIRECTORY CS_PYTHON CSLC "
        "SDK_DEBUG_SHELL"
    ) in wrapper

    sdk_verifier = wrapper[
        wrapper.index("verify_single_frozen_sdk()") : wrapper.index(
            "pre_run_sources=("
        )
    ]
    assert 'candidates=("${SDK_DIRECTORY}"/*.sif)' in sdk_verifier
    assert '[[ "${#candidates[@]}" -eq 1 ]]' in sdk_verifier
    assert '[[ "${resolved}" == "${SDK_ARTIFACT_PATH}" ]]' in sdk_verifier
    assert 'current_inventory="$(sdk_inventory_contents)"' in sdk_verifier
    assert '"${current_inventory}" == "$(<"${SDK_DIRECTORY_INVENTORY_PATH}")"' in (
        sdk_verifier
    )
    assert 'current_digest="$(sha256sum -- "${SDK_ARTIFACT_PATH}")"' in (
        sdk_verifier
    )
    assert '"${current_digest}" == "${EXPECTED_SDK_ARTIFACT_SHA256}"' in (
        sdk_verifier
    )

    preflight_index = wrapper.index('"${CS_PYTHON}" -B -m pytest -q')
    compile_index = wrapper.index('"${CSLC}" ./layout_m3_dual_rhs_batching.csl')
    assert preflight_index < compile_index
    assert '"${results_path}/logs/preflight-tests.log"' in wrapper
    assert '--runtime-dir "${results_path}/block-${block}/${arm}"' in wrapper
    assert '--capture "${results_path}/captures/block-${block}-${arm}.npz"' in wrapper
    assert '--invocation-id "block-${block}-${arm}"' in wrapper
    assert (
        wrapper.count(
            '--pre-run-manifest-sha256 "${PRE_RUN_MANIFEST_SHA256}"'
        )
        == 2
    )
    assert wrapper.count('--sdk-artifact-path-label "${SDK_ARTIFACT_PATH}"') == 4
    assert wrapper.count('--sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}"') == 4
    assert wrapper.count('"${CS_PYTHON}" -B') == 4
    for block in "abc":
        for arm in GATE_D.ARM_ENTRY_POINTS:
            capture_flag = f"--block-{block}-{arm}-capture"
            runtime_flag = f"--block-{block}-{arm}-runtime-dir"
            assert wrapper.count(capture_flag) == 1
            assert wrapper.count(runtime_flag) == 1

    pre_run_index = wrapper.index(
        'PRE_RUN_MANIFEST_PATH="${results_path}/logs/PRE_RUN_ARTIFACTS.sha256"'
    )
    materialize_index = wrapper.index(
        '--materialize-runtime-artifacts "${materialization_pass}"'
    )
    materialization_audit_index = wrapper.index(
        "--audit-materialization-evidence"
    )
    first_capture_index = wrapper.index('run_arm "a" "control"')
    aggregate_index = wrapper.index(
        'run_retained_python \\\n  "aggregate"', first_capture_index
    )
    assert (
        compile_index
        < materialize_index
        < materialization_audit_index
        < pre_run_index
        < first_capture_index
        < aggregate_index
    )
    assert "for materialization_pass in initial verify" in wrapper
    assert '--materialization-results-root "${results_path}"' in wrapper
    for pass_name in GATE_D.MATERIALIZATION_PASSES:
        assert f'"${{results_path}}/materialization-{pass_name}"' in wrapper
        assert f'"${{results_path}}/logs/materialize-{pass_name}.log"' in wrapper
        assert f'"${{results_path}}/logs/materialize-{pass_name}.json"' in wrapper
    verifier_index = wrapper.index(
        'run_retained_python \\\n  "verify-result"', aggregate_index
    )
    final_freeze_index = wrapper.index(
        "# Freeze every completed publication artifact"
    )
    assert aggregate_index < verifier_index < final_freeze_index
    assert '--verify-result "${results_path}/result.json"' in wrapper

    assert "readonly PRE_RUN_MANIFEST_PATH PRE_RUN_ANCHOR_PATH" in wrapper
    assert "readonly PRE_RUN_MANIFEST_SHA256" in wrapper
    assert "readonly PRE_RUN_ANCHOR_LINE" in wrapper
    assert (
        'PRE_RUN_ANCHOR_LINE="${PRE_RUN_MANIFEST_SHA256}  '
        'PRE_RUN_ARTIFACTS.sha256"'
    ) in wrapper
    assert (
        'chmod a-w -- "${PRE_RUN_MANIFEST_PATH}" "${PRE_RUN_ANCHOR_PATH}"'
        in wrapper
    )
    assert '"${recorded_anchor}" == "${PRE_RUN_ANCHOR_LINE}"' in wrapper
    assert "sha256sum --check --strict PRE_RUN_ARTIFACTS.root.sha256" in wrapper
    assert 'sha256sum --check --strict "${PRE_RUN_MANIFEST_PATH}"' in wrapper
    assert 'verify_pre_run_logged "initial"' in wrapper

    retained = wrapper[
        wrapper.index("run_retained_python()") : wrapper.index("trace_args=()")
    ]
    assert 'verify_pre_run_logged "before-${label}"' in retained
    assert 'verify_pre_run_logged "after-${label}"' in retained
    assert retained.index('verify_pre_run_logged "after-${label}"') > (
        retained.index("run_logged_with_fresh_pycache")
    )
    # One guarded call site backs all nine run_arm invocations; aggregate and
    # independent result verification each have their own guarded call site.
    assert wrapper.count("run_retained_python \\") == 3

    fresh_cache = wrapper[
        wrapper.index("run_logged_with_fresh_pycache()") : wrapper.index(
            "verify_single_frozen_sdk\ncd"
        )
    ]
    assert 'prefix="${results_path}/pycache-prefixes/${label}"' in fresh_cache
    assert "Refusing to reuse Python cache prefix" in fresh_cache
    assert 'PYTHONPYCACHEPREFIX="${prefix}" "$@"' in fresh_cache
    assert 'find "${prefix}" -mindepth 1 -print -quit' in fresh_cache
    assert "Isolated Python cache prefix is not empty" in fresh_cache
    assert "verify_no_bytecode()" in wrapper
    assert "Pre-existing Python bytecode is forbidden" in wrapper

    for frozen_path in (
        "M3_DUAL_RHS_BATCHING_ABI.md",
        "layout_m3_dual_rhs_batching.csl",
        "pe_m3_dual_rhs_batching.csl",
        "run_m3_dual_rhs_batching.py",
        "commands_m3_dual_rhs_batching.sh",
        "run_m3_allgather.py",
        "M1_FULL_RESULT.json",
        "pyproject.toml",
    ):
        assert frozen_path in wrapper
    for dependency in (
        '"${SDK_ARTIFACT_PATH}" \\',
        '"${CS_PYTHON}" \\',
        '"${CSLC}" \\',
        '"${SDK_DEBUG_SHELL}" \\',
        '"${SDK_DIRECTORY_INVENTORY_PATH}" \\',
        '"${results_path}/logs/sdk-artifact.sha256" \\',
        '"${results_path}/logs/preflight-tests.log" \\',
        '"${results_path}/logs/compile.log" \\',
        '"${results_path}/logs/materialize-initial.log" \\',
        '"${results_path}/logs/materialize-initial.json" \\',
        '"${results_path}/logs/materialize-verify.log" \\',
        '"${results_path}/logs/materialize-verify.json" \\',
        '"${results_path}/logs/materialization-audit.log" \\',
        '"${results_path}/logs/materialization-audit.json"',
    ):
        assert dependency in wrapper
    assert "sdk_dependency_line" in wrapper
    assert "Pre-run manifest does not bind the sole adjacent SIF" in wrapper
    assert "Pre-run manifest does not contain SDK dependency" in wrapper

    assert "find tests" in wrapper
    assert 'find "${dataset_path}" -type f -print0' in wrapper
    assert 'find "${out_path}" -type f -print0' in wrapper
    assert 'find "${results_path}/materialization-initial" -type f -print0' in wrapper
    assert 'find "${results_path}/materialization-verify" -type f -print0' in wrapper
    assert '[[ -L "${dataset_candidate}" ]]' in wrapper
    assert 'reject_tree_symlinks "Frozen dataset tree" "${dataset_path}"' in wrapper
    assert 'reject_tree_symlinks "Frozen compiled tree" "${out_path}"' in wrapper
    assert (
        'reject_overlap "dataset" "${dataset_path}" "compiled output" '
        '"${out_path}"'
    ) in wrapper
    assert (
        'reject_overlap "dataset" "${dataset_path}" "results" '
        '"${results_path}"'
    ) in wrapper
    assert (
        'reject_overlap "compiled output" "${out_path}" "results" '
        '"${results_path}"'
    ) in wrapper
    assert "Refusing to reuse canonical" in wrapper

    assert 'result_symlink="$(find "${results_path}" -type l -print -quit)"' in (
        wrapper
    )
    assert "Results tree contains a symlink" in wrapper
    assert "find . -type f ! -path './ARTIFACTS.sha256' -print0" in wrapper
    assert "! -name 'ARTIFACTS.sha256'" not in wrapper
    assert "sha256sum --check --strict ARTIFACTS.sha256" in wrapper
    assert "run_m3_pcg_full_solve.py" not in wrapper


def test_csl_preserves_planar_global_vector_and_mem4d_packet() -> None:
    source = (EXPERIMENT / "pe_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    assert "var global_vector = @zeros([2 * N]f32);" in source
    fused = source[source.index("fn fused_spmv(") : source.index("fn gather_x(")]
    for expression in (
        "vector[rank]",
        "vector[N + rank]",
        "vector[column]",
        "vector[N + column]",
    ):
        assert expression in fused
    gather_x = source[source.index("fn gather_x(") : source.index(
        "fn exchange_send_pair_east("
    )]
    assert "global_vector[rank] = x_local[0];" in gather_x
    assert "global_vector[N + rank] = x_local[1];" in gather_x
    gather_p = source[source.index("fn gather_p(") : source.index(
        "fn prepare_initial_scalars("
    )]
    assert "global_vector[rank] = p_local[0];" in gather_p
    assert "global_vector[N + rank] = p_local[1];" in gather_p

    planar_map = (
        ".tensor_access = |rhs, i|{2, width} ->\n"
        "      exchange_dummy_vector[rhs * N + i]"
    )
    assert source.count("@get_dsd(mem4d_dsd") == 2
    assert source.count(planar_map) == 2
    assert source.count(".extent = 2 * width") == 4
    assert "const base: i16 = owner_row * width;" in source
    assert "const base: i16 = rhs_offset + owner_row * width;" in source
    assert "exchange_send_row_south(py - exchange_stage_index, 0);" in source
    assert "exchange_send_row_south(py - exchange_stage_index, N);" in source
    assert "exchange_send_block_south(py - exchange_stage_index);" in source
    assert "exchange_recv_block_south(py + exchange_stage_index + 1);" in source
    assert ".tensor_access = |i|{2} -> exchange_dummy_vector[i * N]" in source


def test_csl_matches_control_vs_exact_start_and_indexed_completion_audit() -> None:
    source = (EXPERIMENT / "pe_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    gather_p = source[source.index("fn gather_p(") : source.index(
        "fn start_final_residual("
    )]
    assert gather_p.count("if (gather_mode == GATHER_CONTROL)") == 1
    assert "reduce_mod.allreduce(2 * N, &global_vector" in gather_p
    assert "} else {" in gather_p
    assert "exchange_axis = EXCHANGE_ROW;" in gather_p
    assert "exchange_stage_index = 0;" in gather_p
    assert "start_exchange_stage();" in gather_p
    assert "GATHER_SPLIT" not in gather_p
    assert "GATHER_BATCHED" not in gather_p

    finish = source[source.index("fn finish_p_gather(") : source.index(
        "fn finish_p_exchange("
    )]
    assert "path_audit[2 + gather_mode] += 1;" in finish
    assert "if (gather_mode" not in finish
    assert finish.index("timestamp.get_timestamp(&gather_tsc_end)") < finish.index(
        "path_audit[2 + gather_mode] += 1;"
    )


def test_csl_invalid_mode_guard_precedes_timing_and_indexed_audit() -> None:
    source = (EXPERIMENT / "pe_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    start = source[source.index("fn start_solve(") : source.index("fn solve(")]
    guard = "if ((gather_mode < GATHER_CONTROL) or (gather_mode > GATHER_BATCHED))"
    assert guard in start
    guard_index = start.index(guard)
    assert guard_index < start.index("path_audit[0] = @as(u32, gather_mode)")
    assert guard_index < start.index("timestamp.get_timestamp(&tsc_start)")
    guarded = start[guard_index : start.index("path_audit[0]", guard_index)]
    assert "path_audit[5] = 1;" in guarded
    assert "status[0] = 3;" in guarded
    assert "sys_mod.unblock_cmd_stream();" in guarded
    assert "return;" in guarded


def test_csl_colors_queues_tasks_and_four_direction_routes_are_disjoint() -> None:
    layout = (EXPERIMENT / "layout_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    source = (EXPERIMENT / "pe_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    wrapper = (EXPERIMENT / "commands_m3_dual_rhs_batching.sh").read_text(
        encoding="utf-8"
    )

    for color_id in range(8):
        assert f"const C{color_id}: color = @get_color({color_id});" in layout
    assert "const reduce_color: color = @get_color(REDUCE_COLOR_ID);" in layout
    assert "REDUCE_COLOR_ID:${REDUCE_COLOR_ID}" not in wrapper
    assert "REDUCE_COLOR_ID:8" in wrapper
    assert set(range(8)).isdisjoint({8})
    assert set(range(8)) | {8} == set(range(9))
    alternating_assignments = {
        "recv_west": "if (x_even) C1 else C0",
        "send_east": "if (x_even) C0 else C1",
        "recv_east": "if (x_even) C2 else C3",
        "send_west": "if (x_even) C3 else C2",
        "recv_south": "if (y_even) C4 else C5",
        "send_north": "if (y_even) C5 else C4",
        "recv_north": "if (y_even) C7 else C6",
        "send_south": "if (y_even) C6 else C7",
    }
    for field, assignment in alternating_assignments.items():
        assert f".{field} = {assignment}," in layout

    # Queues 0/1 belong to SDK memcpy, queue 2 to allreduce, and 3--6 to
    # exchange. Both input and output exchange queues cover the full set.
    assert "memcpy owns queues 0/1" in source
    assert ".queues = [1]u16{2}" in source
    input_queues = {
        int(value)
        for value in re.findall(r"@get_input_queue\(([3-6])\)", source)
    }
    output_queues = {
        int(value)
        for value in re.findall(r"@get_output_queue\(([3-6])\)", source)
    }
    assert input_queues == {3, 4, 5, 6}
    assert output_queues == {3, 4, 5, 6}
    assert {0, 1}.isdisjoint({2} | input_queues | output_queues)
    assert {2}.isdisjoint(input_queues | output_queues)

    task_ids = {
        name: int(value)
        for name, value in re.findall(
            r"const (reduce_entry_[0-3]|exchange_(?:send|recv|stage))"
            r": local_task_id = @get_local_task_id\((\d+)\);",
            layout,
        )
    }
    exchange_tasks = {
        task_ids["exchange_send"],
        task_ids["exchange_recv"],
        task_ids["exchange_stage"],
    }
    reduce_tasks = {task_ids[f"reduce_entry_{index}"] for index in range(4)}
    memcpy_tasks = {21, 22, 23}
    assert exchange_tasks == {14, 15, 16}
    assert reduce_tasks == {17, 18, 19, 20}
    assert "SDK memcpy owns 21--23" in layout
    assert exchange_tasks.isdisjoint(reduce_tasks | memcpy_tasks)
    assert reduce_tasks.isdisjoint(memcpy_tasks)
    assert exchange_tasks | reduce_tasks | memcpy_tasks == set(range(14, 24))

    route_bindings = {
        "c_send_east": ("RAMP", "EAST"),
        "c_send_west": ("RAMP", "WEST"),
        "c_send_north": ("RAMP", "NORTH"),
        "c_send_south": ("RAMP", "SOUTH"),
        "c_recv_west": ("WEST", "RAMP"),
        "c_recv_east": ("EAST", "RAMP"),
        "c_recv_south": ("SOUTH", "RAMP"),
        "c_recv_north": ("NORTH", "RAMP"),
    }
    for color_variable, (receive, transmit) in route_bindings.items():
        route = re.compile(
            rf"@set_local_color_config\({color_variable}, \.\{{.*?"
            rf"\.routes = \.\{{ \.rx = \.\{{{receive}\}}, "
            rf"\.tx = \.\{{{transmit}\}} \}}",
            flags=re.DOTALL,
        )
        assert route.search(source), color_variable
    for queue in (
        "iq_recv_west",
        "iq_recv_east",
        "iq_recv_south",
        "iq_recv_north",
        "oq_send_east",
        "oq_send_west",
        "oq_send_north",
        "oq_send_south",
    ):
        assert f"@initialize_queue({queue}" in source


def test_csl_launch_accounting_and_word_hops_are_exact() -> None:
    source = (EXPERIMENT / "pe_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    assert ".extent = 2" in source
    assert source.count(".extent = width") == 4
    assert source.count(".extent = 2 * width") == 4
    assert "exchange_stage_index < width - 1" in source
    assert "exchange_stage_index < height - 1" in source
    directional_predicates_and_calls = (
        "if ((px < width - 1) and (exchange_stage_index <= px)) {\n"
        "        exchange_send_pair_east(",
        "if ((px > 0) and (px + exchange_stage_index < width)) {\n"
        "        exchange_send_pair_west(",
        "if (px > exchange_stage_index) {\n"
        "        exchange_recv_pair_west(",
        "if (px + exchange_stage_index + 1 < width) {\n"
        "        exchange_recv_pair_east(",
        "if ((py < height - 1) and (exchange_stage_index <= py)) {\n"
        "          exchange_send_block_south(",
        "if ((py > 0) and (py + exchange_stage_index < height)) {\n"
        "          exchange_send_block_north(",
        "if (py > exchange_stage_index) {\n"
        "          exchange_recv_block_north(",
        "if (py + exchange_stage_index + 1 < height) {\n"
        "          exchange_recv_block_south(",
        "exchange_send_row_south(py - exchange_stage_index, 0);",
        "exchange_send_row_south(py - exchange_stage_index, N);",
        "exchange_send_row_north(py + exchange_stage_index, 0);",
        "exchange_send_row_north(py + exchange_stage_index, N);",
        "exchange_recv_row_north(py - exchange_stage_index - 1, 0);",
        "exchange_recv_row_north(py - exchange_stage_index - 1, N);",
        "exchange_recv_row_south(py + exchange_stage_index + 1, 0);",
        "exchange_recv_row_south(py + exchange_stage_index + 1, N);",
    )
    for pinned in directional_predicates_and_calls:
        assert pinned in source

    horizontal_pair_launches = (
        GATE_D.HEIGHT * GATE_D.WIDTH * (GATE_D.WIDTH - 1)
    )
    split_vertical_row_launches = (
        2 * GATE_D.WIDTH * GATE_D.HEIGHT * (GATE_D.HEIGHT - 1)
    )
    batched_vertical_block_launches = (
        GATE_D.WIDTH * GATE_D.HEIGHT * (GATE_D.HEIGHT - 1)
    )
    assert horizontal_pair_launches == 1_470
    assert split_vertical_row_launches == 1_260
    assert batched_vertical_block_launches == 630
    assert horizontal_pair_launches + split_vertical_row_launches == 2_730
    assert horizontal_pair_launches + batched_vertical_block_launches == 2_100

    split_word_hops = (
        horizontal_pair_launches * 2
        + split_vertical_row_launches * GATE_D.WIDTH
    )
    batched_word_hops = (
        horizontal_pair_launches * 2
        + batched_vertical_block_launches * (2 * GATE_D.WIDTH)
    )
    assert split_word_hops == 21_840
    assert batched_word_hops == 21_840
    traffic = GATE_D._traffic_record()
    assert traffic["split"]["gather_p_word_hops"] == 43 * split_word_hops
    assert traffic["batched"]["gather_p_word_hops"] == 43 * batched_word_hops


def test_csl_uses_disjoint_async_dsr_xdsr_and_scalar_registers() -> None:
    source = (EXPERIMENT / "pe_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    for declaration in (
        "exchange_dest_dsr_send = @get_dsr(dsr_dest, 2)",
        "exchange_src1_dsr_send = @get_dsr(dsr_src1, 2)",
        "exchange_dest_dsr_recv = @get_dsr(dsr_dest, 3)",
        "exchange_src1_dsr_recv = @get_dsr(dsr_src1, 3)",
        "exchange_send_xdsr = @get_xdsr(0)",
        "exchange_recv_xdsr = @get_xdsr(1)",
    ):
        assert declaration in source
    for index in range(3):
        assert f"exchange_send_sr{index} = @get_sr({index})" in source
        assert f"exchange_recv_sr{index} = @get_sr({index + 3})" in source

    assert source.count("@load_to_dsr_xdsr_sr(") == 4
    block_functions = source[
        source.index("fn exchange_send_block_south(") : source.index(
            "fn exchange_stream_finished("
        )
    ]
    assert block_functions.count("exchange_send_xdsr") == 2
    assert block_functions.count(
        ".{exchange_send_sr0, exchange_send_sr1, exchange_send_sr2}"
    ) == 2
    assert block_functions.count("exchange_recv_xdsr") == 2
    assert block_functions.count(
        ".{exchange_recv_sr0, exchange_recv_sr1, exchange_recv_sr2}"
    ) == 2
    assert ".dest_dsr_ids = [1]u16{1}" in source
    assert ".src0_dsr_ids = [1]u16{1}" in source
    assert ".src1_dsr_ids = [1]u16{1}" in source


def test_csl_state_machine_implies_164_vs_140_task_executions() -> None:
    source = (EXPERIMENT / "pe_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    send_task = source[
        source.index("task exchange_send_task(") : source.index(
            "task exchange_recv_task("
        )
    ]
    recv_task = source[
        source.index("task exchange_recv_task(") : source.index(
            "task exchange_stage_task("
        )
    ]
    for task, state in ((send_task, "send"), (recv_task, "recv")):
        # Row, batched-column, and split-column paths each pass states 1 and 2.
        assert task.count(f"exchange_{state}_state = 1;") == 3
        assert task.count(f"exchange_{state}_state = 2;") == 3
        # Only the split column path has the additional third and fourth moves.
        assert task.count(f"exchange_{state}_state = 3;") == 1
        assert task.count(f"exchange_{state}_state = 4;") == 1
        assert task.count("exchange_stream_finished();") == 3
        assert "if (gather_mode == GATHER_BATCHED)" in task

    assert "@activate(SEND_TASK);" in source[
        source.index("fn start_exchange_stage(") : source.index(
            "fn finish_p_gather("
        )
    ]
    assert "@activate(RECV_TASK);" in source[
        source.index("fn start_exchange_stage(") : source.index(
            "fn finish_p_gather("
        )
    ]
    stream_finished = source[
        source.index("fn exchange_stream_finished(") : source.index(
            "fn start_exchange_stage("
        )
    ]
    assert "exchange_streams_done == 2" in stream_finished
    assert "@activate(STAGE_TASK);" in stream_finished

    row_stages = GATE_D.WIDTH - 1
    column_stages = GATE_D.HEIGHT - 1
    row_stream_tasks = 2 + 1
    split_column_stream_tasks = 4 + 1
    batched_column_stream_tasks = 2 + 1
    stage_task = 1
    split_total = row_stages * (
        row_stream_tasks + row_stream_tasks + stage_task
    ) + column_stages * (
        split_column_stream_tasks + split_column_stream_tasks + stage_task
    )
    batched_total = row_stages * (
        row_stream_tasks + row_stream_tasks + stage_task
    ) + column_stages * (
        batched_column_stream_tasks + batched_column_stream_tasks + stage_task
    )
    assert split_total == 164
    assert batched_total == 140
    assert split_total - batched_total == 24
