from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import run_m2 as M2_DEVICE  # noqa: E402
from m2_host_sizing import select_initial, solve_with_initial  # noqa: E402
from preprocess import prepare_frame  # noqa: E402


def test_initial_bit_check_distinguishes_signed_zero() -> None:
    positive = np.zeros((M2_DEVICE.N_ATOMS, 2), dtype=np.float32)
    negative = positive.copy()
    negative[:, 1] = np.float32(-0.0)
    M2_DEVICE._assert_initial_bits(positive, positive.copy())
    with pytest.raises(AssertionError):
        M2_DEVICE._assert_initial_bits(positive, negative)


def test_compile_contract_rejects_wrong_replacement_interval(tmp_path: Path) -> None:
    params = {
        "width": 15,
        "height": 7,
        "N": 105,
        "MAX_DEGREE": 66,
        "REPLACE_INTERVAL": 4,
    }
    (tmp_path / "out.json").write_text(
        json.dumps({"params": params}), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="REPLACE_INTERVAL"):
        M2_DEVICE._validate_compile(tmp_path, 8)


def test_aggregate_preserves_counts_gate_maxima_and_sequence_hashes() -> None:
    frames = []
    for index in range(2):
        frames.append(
            {
                "simulator_cycles": 10 + index,
                "x_sha256": str(index) * 64,
                "q_sha256": str(index + 2) * 64,
                "validation": {
                    "stats": [3 + index, 2, 3, 0, 0, 0, 1, 1],
                    "gates": {"neutrality_error": float(index + 1)},
                },
            }
        )
    aggregate = M2_DEVICE._aggregate(frames)
    assert aggregate["simulator_cycles_sum"] == 21
    assert aggregate["synchronized_updates_sum"] == 7
    assert aggregate["rhs_updates_sum"] == [4, 6]
    assert aggregate["rhs_refreshes_sum"] == [2, 2]
    assert aggregate["max_gate_metrics"]["neutrality_error"] == 2.0
    assert len(aggregate["x_sequence_sha256"]) == 64
    assert len(aggregate["q_sequence_sha256"]) == 64


@pytest.mark.skipif(not DATASET.is_dir(), reason="local CHO105 dataset absent")
def test_host_solution_passes_device_independent_validation_path() -> None:
    prepared = prepare_frame(DATASET, timestep=0)
    initial, _ = select_initial("cold", prepared, [])
    settings = M2_DEVICE.DEFAULT_SETTINGS.copy()
    reference = solve_with_initial(prepared, initial, settings=settings)
    validation = M2_DEVICE._validate_solution(
        prepared,
        initial,
        reference.auxiliary,
        reference.charges,
        reference.stats,
        reference.metrics,
        settings,
    )
    assert validation["stats"][3:6] == [0, 0, 0]
    assert validation["independent_neutrality_error"] <= 2.0e-5
    assert validation["max_charge_abs_error_vs_ordered_host"] == 0.0


@pytest.mark.skipif(not DATASET.is_dir(), reason="local CHO105 dataset absent")
def test_topology_is_static_across_trajectory_prefix() -> None:
    frames = tuple(prepare_frame(DATASET, timestep=index) for index in range(3))
    M2_DEVICE._validate_topology(frames)


def test_compact_full_result_is_internally_consistent() -> None:
    record = json.loads(
        (EXPERIMENT / "M2_FULL_RESULT.json").read_text(encoding="utf-8")
    )
    frames = record["per_frame"]
    aggregate = record["aggregate"]
    assert record["status"] == "passed"
    assert [frame["frame"] for frame in frames] == list(range(16))
    assert sum(frame["simulator_cycles"] for frame in frames) == aggregate[
        "simulator_cycles"
    ]
    assert sum(frame["device_stats"][0] for frame in frames) == aggregate[
        "synchronized_updates"
    ]
    for rhs in range(2):
        assert sum(frame["device_stats"][1 + rhs] for frame in frames) == aggregate[
            "rhs_updates"
        ][rhs]
        assert sum(frame["device_stats"][6 + rhs] for frame in frames) == aggregate[
            "rhs_refreshes"
        ][rhs]
    x_hash = hashlib.sha256(
        "".join(frame["x_sha256"] for frame in frames).encode("ascii")
    ).hexdigest()
    q_hash = hashlib.sha256(
        "".join(frame["q_sha256"] for frame in frames).encode("ascii")
    ).hexdigest()
    assert x_hash == aggregate["x_sequence_sha256"]
    assert q_hash == aggregate["q_sequence_sha256"]
    replications = record["replications"]
    assert replications["status"] == "passed-two-separate-deterministic-runs"
    assert replications["scientific_result_bitwise_identical"] is True
    assert replications["timestamped_cycles_identical"] is True
    assert (
        replications["run_a"]["result_json_sha256"]
        == replications["run_b"]["result_json_sha256"]
        == replications["common_scientific_result_json_sha256"]
    )
    assert (
        replications["run_b"]["raw_total_simulator_cycles"]
        - replications["run_a"]["raw_total_simulator_cycles"]
        == replications["raw_total_cycle_difference_b_minus_a"]
    )
    assert "no device cold-control speedup" in record["claim_boundary"]
