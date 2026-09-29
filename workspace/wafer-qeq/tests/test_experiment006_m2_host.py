from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
import sys

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import m2_host_sizing as M2  # noqa: E402
from m1_reference import solve_ordered_f32  # noqa: E402
from preprocess import prepare_frame  # noqa: E402


def test_timing_model_reproduces_both_measured_m1_anchors() -> None:
    model = M2.build_timing_model()
    assert model.label.endswith("not an M2 Fabric Simulator measurement")
    assert model.cycles_for_payload_lanes(
        model.diagnostic_anchor_payload_lanes
    ) == pytest.approx(
        model.one_update_measured_cycles
    )
    assert model.frame_cycles(
        model.full_synchronized_updates, model.full_shared_refreshes
    ) == pytest.approx(model.full_measured_cycles)
    assert model.frame_payload_lanes(43, 7) == 11563
    assert model.frame_payload_lanes(0, 0) == 439
    assert model.frame_payload_lanes(43, 7) * model.routed_data_links_per_lane == (
        13_343_702
    )


def test_predictors_use_explicit_ordered_f32_state() -> None:
    older = np.full((M2.N_ATOMS, 2), np.float32(0.1), dtype=np.float32)
    previous = np.full((M2.N_ATOMS, 2), np.float32(0.3), dtype=np.float32)
    history = [older, previous]
    dummy = SimpleNamespace()
    cold, _ = M2.select_initial("cold", dummy, history)
    prior, _ = M2.select_initial("previous", dummy, history)
    extrapolated, _ = M2.select_initial("linear_extrapolated", dummy, history)
    assert np.all(cold == np.float32(0.0))
    assert np.array_equal(prior, previous)
    expected = np.subtract(
        np.multiply(previous, np.float32(2.0), dtype=np.float32),
        older,
        dtype=np.float32,
    )
    assert np.array_equal(extrapolated, expected)
    assert extrapolated.dtype == np.float32


def test_lammps_source_predictor_uses_sign_normalized_t_start() -> None:
    s = np.arange(2 * M2.N_ATOMS, dtype=np.float32).reshape(2, M2.N_ATOMS)
    t = -s
    prepared = SimpleNamespace(
        frame_index=1,
        evidence=SimpleNamespace(
            arrays={"source_s_start": s, "wafer_t_start": t}
        ),
    )
    initial, provenance = M2.select_initial("lammps_source", prepared, [])
    assert np.array_equal(initial[:, 0], s[1])
    assert np.array_equal(initial[:, 1], t[1])
    assert "sign-normalized" in provenance


@pytest.mark.skipif(not DATASET.is_dir(), reason="local CHO105 dataset absent")
def test_custom_cold_start_preserves_frozen_m1_frame_zero_result() -> None:
    prepared = prepare_frame(DATASET, timestep=0)
    initial, _ = M2.select_initial("cold", prepared, [])
    observed = M2.solve_with_initial(prepared, initial)
    expected = solve_ordered_f32(
        prepared,
        rtol=M2.SETTINGS["rtol"],
        atol=M2.SETTINGS["atol"],
        max_iterations=M2.SETTINGS["max_iterations"],
        replace_interval=M2.SETTINGS["replace_interval"],
        total_charge=0.0,
    )
    assert observed.iterations == expected.iterations
    assert observed.replacement_counts == expected.replacement_counts
    assert observed.synchronized_iterations == expected.synchronized_iterations
    assert np.array_equal(observed.auxiliary, expected.auxiliary)
    assert np.array_equal(observed.charges, expected.charges)


@pytest.mark.skipif(not DATASET.is_dir(), reason="local CHO105 dataset absent")
def test_initially_converged_source_start_uses_zero_update_path() -> None:
    prepared = prepare_frame(DATASET, timestep=9)
    initial, _ = M2.select_initial("lammps_source", prepared, [])
    result = M2.solve_with_initial(prepared, initial)
    assert isinstance(result, M2.ZeroUpdateResult)
    assert result.iterations == (0, 0)
    assert result.synchronized_iterations == 0
    assert np.all(np.asarray(result.fresh_residual2) <= result.threshold2)


def test_machine_results_are_labeled_and_gate_safe_profile_passes() -> None:
    publication = json.loads(
        (EXPERIMENT / "M2_HOST_RESULT.json").read_text(encoding="utf-8")
    )
    strict = json.loads(
        (EXPERIMENT / "M2_GATE_SAFE_RESULT.json").read_text(encoding="utf-8")
    )
    expected_arms = list(M2.ARMS)
    for result in (publication, strict):
        assert result["target"] == "ordered-f32-host-model"
        assert "modeled, not measured" in result["measurement_status"]
        assert [arm["arm"] for arm in result["arms"]] == expected_arms
        assert all(len(arm["frames"]) == M2.FRAME_COUNT for arm in result["arms"])
    assert publication["settings"]["rtol"] == 1.0e-5
    assert publication["status"] == "completed_with_gate_failures"
    assert strict["settings"]["rtol"] == 2.0e-6
    assert strict["status"] == "passed"
    assert all(arm["aggregate"]["all_gates_passed"] for arm in strict["arms"])
