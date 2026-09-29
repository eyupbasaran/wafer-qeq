#!/usr/bin/env python3
"""Host-only CHO105 trajectory sizing study for the prospective M2 replay.

This module is additive: it reuses the frozen M1 ordered-f32 solver and gates
without modifying M0/M1 sources or results.  Fabric Simulator costs emitted by
this script are calibrated models, never device measurements of M2.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, fields, replace
import json
from pathlib import Path
from typing import Any, Literal

import numpy as np

from m1_reference import (
    M1GateLimits,
    M1ReferenceError,
    M1ReferenceResult,
    _mesh_dot,
    _mesh_sum,
    _spmv,
    solve_ordered_f32,
    validate_candidate,
)
from preprocess import (
    DATASET_ID,
    FRAME_COUNT,
    N_ATOMS,
    PreparedFrame,
    default_dataset_dir,
    prepare_frame,
)

Arm = Literal["cold", "previous", "linear_extrapolated", "lammps_source"]
ARMS: tuple[Arm, ...] = (
    "cold",
    "previous",
    "linear_extrapolated",
    "lammps_source",
)
SETTINGS = {
    "rtol": 1.0e-5,
    "atol": 1.0e-7,
    "max_iterations": 128,
    "replace_interval": 8,
}
DIAGNOSTIC_PAYLOAD_LANES = 444
ZERO_UPDATE_FULL_PAYLOAD_LANES = 439
ROUTED_DATA_LINKS_PER_LANE = 1154


@dataclass(frozen=True, slots=True)
class TimingModel:
    """Two-point M1 payload-lane model plus a simulator-rate envelope."""

    label: str
    one_update_measured_cycles: int
    full_measured_cycles: int
    full_synchronized_updates: int
    full_shared_refreshes: int
    diagnostic_anchor_payload_lanes: int
    full_anchor_payload_lanes: int
    zero_update_full_payload_lanes: int
    routed_data_links_per_lane: int
    cycle_intercept: float
    cycles_per_payload_lane: float
    simulator_startup_cycles: float
    slow_cycles_per_second: float
    fast_cycles_per_second: float
    calibration_sources: dict[str, str]

    def frame_payload_lanes(
        self, synchronized_updates: int, shared_refreshes: int
    ) -> int:
        if synchronized_updates < 0 or shared_refreshes < 0:
            raise ValueError("update and refresh counts must be nonnegative")
        if synchronized_updates == 0:
            if shared_refreshes != 0:
                raise ValueError("a zero-update solve cannot have a refresh")
            return self.zero_update_full_payload_lanes
        # 220 bootstrap + 218*U update + 6*(U-1) continuation + 214*R
        # reliable refresh + 219 final = 433 + 224*U + 214*R.
        return 433 + 224 * synchronized_updates + 214 * shared_refreshes

    def cycles_for_payload_lanes(self, payload_lanes: int) -> float:
        return self.cycle_intercept + self.cycles_per_payload_lane * payload_lanes

    def frame_cycles(self, synchronized_updates: int, shared_refreshes: int) -> float:
        return self.cycles_for_payload_lanes(
            self.frame_payload_lanes(synchronized_updates, shared_refreshes)
        )

    def resident_run_estimate(
        self, phase_cycles: float, payload_lanes: int
    ) -> dict[str, float | int | str]:
        total_cycles = phase_cycles + self.simulator_startup_cycles
        fast_seconds = total_cycles / self.fast_cycles_per_second
        slow_seconds = total_cycles / self.slow_cycles_per_second
        return {
            "label": self.label,
            "planned_allreduce_payload_lanes": payload_lanes,
            "planned_routed_data_link_traversals": (
                payload_lanes * self.routed_data_links_per_lane
            ),
            "modeled_timestamped_cycles": phase_cycles,
            "modeled_total_simulator_cycles": total_cycles,
            "modeled_wall_seconds_fast_bound": fast_seconds,
            "modeled_wall_seconds_slow_bound": slow_seconds,
            "planning_wall_seconds": slow_seconds,
        }


@dataclass(frozen=True, slots=True)
class ZeroUpdateResult:
    """M1-compatible fields for a start that passes both fresh thresholds."""

    auxiliary: np.ndarray
    charges: np.ndarray
    lagrange_multiplier: float
    fresh_residual2: tuple[float, float]
    threshold2: tuple[float, float]
    iterations: tuple[int, int] = (0, 0)
    synchronized_iterations: int = 0
    replacement_counts: tuple[int, int] = (0, 0)


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object in {path}")
    return value


def build_timing_model(experiment_dir: Path | None = None) -> TimingModel:
    """Calibrate a transparent phase model from the two frozen M1 runs."""

    root = experiment_dir or Path(__file__).resolve().parent
    one_path = root / "M1_ONE_UPDATE_RESULT.json"
    full_path = root / "M1_FULL_RESULT.json"
    calibration_path = root / "M2_TIMING_CALIBRATION.json"
    one = _read_json(one_path)
    full = _read_json(full_path)
    calibration = _read_json(calibration_path)
    one_stats = calibration["one_update"]
    full_stats = calibration["full"]
    if not isinstance(one_stats, dict) or not isinstance(full_stats, dict):
        raise ValueError("M2 timing calibration profiles must be objects")
    if (
        int(calibration["zero_update_full_payload_lanes"])
        != ZERO_UPDATE_FULL_PAYLOAD_LANES
        or int(calibration["routed_data_links_per_lane"])
        != ROUTED_DATA_LINKS_PER_LANE
    ):
        raise ValueError("M2 durable call-graph constants are inconsistent")

    one_cycles = int(one["simulator_cycles"])
    full_cycles = int(full["simulator_cycles"])
    if one_cycles != int(one_stats["timestamped_cycles"]) or full_cycles != int(
        full_stats["timestamped_cycles"]
    ):
        raise ValueError("M2 timing calibration disagrees with frozen M1 results")
    full_run_stats = [int(value) for value in full["stats"]]
    synchronized_updates = full_run_stats[0]
    shared_refreshes = max(full_run_stats[6:8])
    diagnostic_lanes = int(one_stats["call_graph_payload_lanes"])
    full_lanes = 433 + 224 * synchronized_updates + 214 * shared_refreshes
    if diagnostic_lanes != DIAGNOSTIC_PAYLOAD_LANES or full_lanes != int(
        full_stats["call_graph_payload_lanes"]
    ):
        raise ValueError("M2 call-graph lane calibration is inconsistent")
    lane_delta = full_lanes - diagnostic_lanes
    if lane_delta <= 0 or full_cycles <= one_cycles:
        raise ValueError("M1 timing anchors cannot calibrate a positive lane model")
    cycles_per_lane = (full_cycles - one_cycles) / lane_delta
    cycle_intercept = one_cycles - cycles_per_lane * diagnostic_lanes

    startup_samples = (
        float(one_stats["total_simulator_cycles"]) - one_cycles,
        float(full_stats["total_simulator_cycles"]) - full_cycles,
    )
    if min(startup_samples) <= 0.0:
        raise ValueError("M1 simulator startup-cycle anchors must be positive")
    rates = (
        float(one_stats["cycles_per_second"]),
        float(full_stats["cycles_per_second"]),
    )
    if min(rates) <= 0.0:
        raise ValueError("M1 simulator rates must be positive")
    return TimingModel(
        label=(
            "two-point planning model from M1 measured call-graph payload lanes; "
            "not an M2 Fabric Simulator measurement"
        ),
        one_update_measured_cycles=one_cycles,
        full_measured_cycles=full_cycles,
        full_synchronized_updates=synchronized_updates,
        full_shared_refreshes=shared_refreshes,
        diagnostic_anchor_payload_lanes=diagnostic_lanes,
        full_anchor_payload_lanes=full_lanes,
        zero_update_full_payload_lanes=ZERO_UPDATE_FULL_PAYLOAD_LANES,
        routed_data_links_per_lane=ROUTED_DATA_LINKS_PER_LANE,
        cycle_intercept=cycle_intercept,
        cycles_per_payload_lane=cycles_per_lane,
        simulator_startup_cycles=float(np.mean(startup_samples)),
        slow_cycles_per_second=min(rates),
        fast_cycles_per_second=max(rates),
        calibration_sources={
            "one_update_result": one_path.relative_to(root).as_posix(),
            "full_result": full_path.relative_to(root).as_posix(),
            "durable_wall_rate_calibration": calibration_path.relative_to(
                root
            ).as_posix(),
        },
    )


def _f32_linear_extrapolation(previous: np.ndarray, older: np.ndarray) -> np.ndarray:
    doubled = np.multiply(previous, np.float32(2.0), dtype=np.float32)
    return np.subtract(doubled, older, dtype=np.float32)


def select_initial(
    arm: Arm,
    prepared: PreparedFrame,
    history: list[np.ndarray],
) -> tuple[np.ndarray, str]:
    """Construct one normalized two-RHS start using explicit f32 arithmetic."""

    if arm == "cold":
        return np.zeros((N_ATOMS, 2), dtype=np.float32), "bitwise-zero"
    if arm == "previous":
        if not history:
            return np.zeros((N_ATOMS, 2), dtype=np.float32), "frame-0-zero"
        return history[-1].copy(), "previous ordered-f32 auxiliary solution"
    if arm == "linear_extrapolated":
        if not history:
            return np.zeros((N_ATOMS, 2), dtype=np.float32), "frame-0-zero"
        if len(history) == 1:
            return history[-1].copy(), "frame-1 previous-solution fallback"
        return (
            _f32_linear_extrapolation(history[-1], history[-2]),
            "2*x[t-1]-x[t-2], ordered float32",
        )
    if arm == "lammps_source":
        arrays = prepared.evidence.arrays
        index = prepared.frame_index
        return (
            np.column_stack(
                (arrays["source_s_start"][index], arrays["wafer_t_start"][index])
            ).astype(np.float32),
            "LAMMPS source_s_start and sign-normalized wafer_t_start",
        )
    raise ValueError(f"unknown arm: {arm}")


def _with_initial(prepared: PreparedFrame, initial: np.ndarray) -> PreparedFrame:
    start = np.asarray(initial, dtype=np.float32)
    if start.shape != (N_ATOMS, 2) or not np.all(np.isfinite(start)):
        raise ValueError("initial auxiliary state must be finite with shape (105,2)")
    arrays = dict(prepared.evidence.arrays)
    source_s_start = arrays["source_s_start"].copy()
    wafer_t_start = arrays["wafer_t_start"].copy()
    source_s_start[prepared.frame_index] = start[:, 0]
    wafer_t_start[prepared.frame_index] = start[:, 1]
    arrays["source_s_start"] = source_s_start
    arrays["wafer_t_start"] = wafer_t_start
    evidence = replace(prepared.evidence, arrays=arrays)
    return replace(prepared, evidence=evidence)


def solve_with_initial(
    prepared: PreparedFrame,
    initial: np.ndarray,
    *,
    settings: dict[str, float | int] | None = None,
) -> M1ReferenceResult | ZeroUpdateResult:
    """Run the frozen M1 recurrence after substituting only its legal start."""

    options = SETTINGS if settings is None else settings
    total_charge = prepared.trajectory.frames[prepared.frame_index].problem.total_charge
    prepared_with_start = _with_initial(prepared, initial)
    residual2, threshold2 = _ordered_residual_state(
        prepared_with_start, initial, options
    )
    if np.all(residual2 <= threshold2):
        return _zero_update_result(
            initial,
            residual2,
            threshold2,
            total_charge=float(total_charge),
        )
    return solve_ordered_f32(
        prepared_with_start,
        total_charge=total_charge,
        **options,
    )


def _ordered_residual_state(
    prepared: PreparedFrame,
    initial: np.ndarray,
    settings: dict[str, float | int],
) -> tuple[np.ndarray, np.ndarray]:
    start = np.asarray(initial, dtype=np.float32)
    rhs = prepared.expected_rhs.reshape(N_ATOMS, 2).astype(np.float32)
    ax = _spmv(prepared, start)
    residual = np.empty_like(rhs)
    for rank in range(N_ATOMS):
        for column in range(2):
            residual[rank, column] = np.float32(
                rhs[rank, column] - ax[rank, column]
            )
    residual2 = np.asarray(
        [_mesh_dot(residual[:, column], residual[:, column]) for column in range(2)],
        dtype=np.float32,
    )
    rhs2 = np.asarray(
        [_mesh_dot(rhs[:, column], rhs[:, column]) for column in range(2)],
        dtype=np.float32,
    )
    threshold2 = np.empty(2, dtype=np.float32)
    for column in range(2):
        threshold = np.float32(
            np.float32(settings["atol"])
            + np.float32(
                np.float32(settings["rtol"])
                * np.float32(np.sqrt(rhs2[column]))
            )
        )
        threshold2[column] = np.float32(threshold * threshold)
    return residual2, threshold2


def _zero_update_result(
    initial: np.ndarray,
    residual2: np.ndarray,
    threshold2: np.ndarray,
    *,
    total_charge: float,
) -> ZeroUpdateResult:
    """Mirror M1's final charge path for an initially converged device solve."""

    x = np.asarray(initial, dtype=np.float32).copy()
    sum_s = _mesh_sum(x[:, 0])
    sum_t = _mesh_sum(x[:, 1])
    sum_abs_t = _mesh_sum(np.abs(x[:, 1]).astype(np.float32))
    unit_roundoff = np.float32(2.0**-24)
    gamma_n = np.float32(
        np.float32(np.float32(N_ATOMS) * unit_roundoff)
        / np.float32(
            np.float32(1.0) - np.float32(np.float32(N_ATOMS) * unit_roundoff)
        )
    )
    denominator_guard = np.float32(
        np.float32(8.0) * np.float32(gamma_n * sum_abs_t)
    )
    if (
        not np.isfinite(sum_t)
        or sum_t <= np.float32(0.0)
        or abs(float(sum_t)) <= float(denominator_guard)
    ):
        raise M1ReferenceError("unreliable charge-constraint denominator")
    lagrange = np.float32(
        np.float32(sum_s - np.float32(total_charge)) / sum_t
    )
    charges = np.empty(N_ATOMS, dtype=np.float32)
    for rank in range(N_ATOMS):
        charges[rank] = np.float32(
            x[rank, 0] - np.float32(lagrange * x[rank, 1])
        )
    if not np.all(np.isfinite(charges)):
        raise M1ReferenceError("nonfinite zero-update charge reconstruction")
    return ZeroUpdateResult(
        auxiliary=x,
        charges=charges,
        lagrange_multiplier=float(lagrange),
        fresh_residual2=tuple(float(value) for value in residual2),
        threshold2=tuple(float(value) for value in threshold2),
    )


def _initial_residual2(prepared: PreparedFrame, initial: np.ndarray) -> list[float]:
    residual2, _ = _ordered_residual_state(prepared, initial, SETTINGS)
    return [float(value) for value in residual2]


def _unbounded_limits() -> M1GateLimits:
    return M1GateLimits(**{field.name: float("inf") for field in fields(M1GateLimits)})


def _gate_status(metrics: dict[str, float]) -> tuple[dict[str, bool], bool]:
    limits = asdict(M1GateLimits())
    status = {
        name: bool(np.isfinite(metrics[name]) and metrics[name] <= limit)
        for name, limit in limits.items()
    }
    return status, all(status.values())


def run_arm(
    arm: Arm,
    prepared_frames: tuple[PreparedFrame, ...],
    timing: TimingModel,
    *,
    settings: dict[str, float | int] | None = None,
) -> dict[str, Any]:
    options = SETTINGS if settings is None else settings
    history: list[np.ndarray] = []
    frame_records: list[dict[str, Any]] = []
    for prepared in prepared_frames:
        initial, provenance = select_initial(arm, prepared, history)
        initial_residual2, _ = _ordered_residual_state(prepared, initial, options)
        result = solve_with_initial(prepared, initial, settings=options)
        total_charge = prepared.trajectory.frames[
            prepared.frame_index
        ].problem.total_charge
        gates = validate_candidate(
            prepared,
            result.charges,
            result.lagrange_multiplier,
            limits=_unbounded_limits(),
            total_charge=total_charge,
        )
        gate_metrics = asdict(gates)
        gate_status, gates_passed = _gate_status(gate_metrics)
        shared_refreshes = max(result.replacement_counts)
        payload_lanes = timing.frame_payload_lanes(
            result.synchronized_iterations, shared_refreshes
        )
        modeled_cycles = timing.frame_cycles(
            result.synchronized_iterations, shared_refreshes
        )
        frame_records.append(
            {
                "frame_index": prepared.frame_index,
                "source_timestep": prepared.source_timestep,
                "source_frame_sha256": prepared.source_frame_hashes[
                    prepared.frame_index
                ],
                "initial_provenance": provenance,
                "initial_residual2": [float(value) for value in initial_residual2],
                "rhs_updates": list(result.iterations),
                "synchronized_updates": result.synchronized_iterations,
                "rhs_refreshes": list(result.replacement_counts),
                "shared_refreshes": shared_refreshes,
                "fresh_residual2": list(result.fresh_residual2),
                "threshold2": list(result.threshold2),
                "gate_metrics": gate_metrics,
                "gate_pass": gate_status,
                "all_gates_passed": gates_passed,
                "planned_allreduce_payload_lanes": payload_lanes,
                "planned_routed_data_link_traversals": (
                    payload_lanes * timing.routed_data_links_per_lane
                ),
                "modeled_timestamped_cycles": modeled_cycles,
            }
        )
        history.append(result.auxiliary.copy())

    phase_cycles = float(
        sum(record["modeled_timestamped_cycles"] for record in frame_records)
    )
    payload_lanes = sum(
        record["planned_allreduce_payload_lanes"] for record in frame_records
    )
    gate_names = asdict(M1GateLimits()).keys()
    aggregate = {
        "rhs_updates": [
            sum(record["rhs_updates"][column] for record in frame_records)
            for column in range(2)
        ],
        "synchronized_updates": sum(
            record["synchronized_updates"] for record in frame_records
        ),
        "rhs_refreshes": [
            sum(record["rhs_refreshes"][column] for record in frame_records)
            for column in range(2)
        ],
        "shared_refreshes": sum(
            record["shared_refreshes"] for record in frame_records
        ),
        "max_gate_metrics": {
            name: max(record["gate_metrics"][name] for record in frame_records)
            for name in gate_names
        },
        "all_gates_passed": all(
            record["all_gates_passed"] for record in frame_records
        ),
        "fabric_simulator_estimate": timing.resident_run_estimate(
            phase_cycles, payload_lanes
        ),
    }
    return {"arm": arm, "frames": frame_records, "aggregate": aggregate}


def run_study(
    dataset_dir: Path | str | None = None,
    *,
    arms: tuple[Arm, ...] = ARMS,
    experiment_dir: Path | None = None,
    settings: dict[str, float | int] | None = None,
) -> dict[str, Any]:
    options = SETTINGS if settings is None else settings
    dataset = Path(dataset_dir) if dataset_dir is not None else default_dataset_dir()
    prepared_frames = tuple(
        prepare_frame(dataset, timestep=timestep) for timestep in range(FRAME_COUNT)
    )
    timing = build_timing_model(experiment_dir)
    arm_records = [
        run_arm(arm, prepared_frames, timing, settings=options) for arm in arms
    ]
    cold_record = next(
        (record for record in arm_records if record["arm"] == "cold"), None
    )
    cold_cycles = (
        cold_record["aggregate"]["fabric_simulator_estimate"][
            "modeled_timestamped_cycles"
        ]
        if cold_record is not None
        else None
    )
    for record in arm_records:
        cycles = record["aggregate"]["fabric_simulator_estimate"][
            "modeled_timestamped_cycles"
        ]
        record["aggregate"]["modeled_speedup_vs_cold"] = (
            cold_cycles / cycles if cold_cycles is not None else None
        )

    trajectory = prepared_frames[0].trajectory
    evidence = prepared_frames[0].evidence
    all_passed = all(record["aggregate"]["all_gates_passed"] for record in arm_records)
    return {
        "experiment": "006_cho105_sparse_wse_m2_host_sizing",
        "target": "ordered-f32-host-model",
        "measurement_status": (
            "host iteration counts; Fabric Simulator cycles and wall times are "
            "modeled, not measured"
        ),
        "dataset_id": DATASET_ID,
        "chemistry_payload_sha256": trajectory.payload_sha256,
        "source_evidence_sha256": evidence.payload_sha256,
        "n_atoms": N_ATOMS,
        "frames": FRAME_COUNT,
        "settings": options,
        "gate_limits": asdict(M1GateLimits()),
        "timing_model": asdict(timing),
        "arms": arm_records,
        "status": "passed" if all_passed else "completed_with_gate_failures",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", type=Path, default=default_dataset_dir())
    parser.add_argument("--rtol", type=float, default=SETTINGS["rtol"])
    parser.add_argument("--atol", type=float, default=SETTINGS["atol"])
    parser.add_argument(
        "--max-iterations", type=int, default=SETTINGS["max_iterations"]
    )
    parser.add_argument(
        "--replace-interval", type=int, default=SETTINGS["replace_interval"]
    )
    parser.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "M2_HOST_RESULT.json",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = {
        "rtol": args.rtol,
        "atol": args.atol,
        "max_iterations": args.max_iterations,
        "replace_interval": args.replace_interval,
    }
    result = run_study(
        args.dataset_dir,
        arms=tuple(args.arms),
        settings=settings,
    )
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print("RESULT_JSON=" + json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
