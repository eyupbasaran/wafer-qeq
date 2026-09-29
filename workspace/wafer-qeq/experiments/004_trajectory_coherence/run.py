#!/usr/bin/env cs_python
"""Measure trajectory-coherent QEq starts on one simulated WSE-3 PE."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from waferqeq.direct import solve_dual_direct, solve_kkt  # noqa: E402
from waferqeq.chemistry import (  # noqa: E402
    load_chemistry_trajectory,
    validate_chemistry_trajectory,
)
from waferqeq.observables import compare_to_oracle, evaluate_solution  # noqa: E402
from waferqeq.problem import QEqProblem  # noqa: E402
from waferqeq.solution import QEqSolution  # noqa: E402
from waferqeq.systems import alternating_chain  # noqa: E402
from waferqeq.trajectory import (  # noqa: E402
    PREDICTOR_CODES,
    PREDICTORS,
    Predictor,
    predict_auxiliary,
)

RHS_STATUS = {
    0: "converged",
    1: "max_iterations",
    2: "nonpositive_curvature",
    3: "nonpositive_rho",
    4: "bad_diagonal",
    5: "false_recursive_convergence",
    6: "nonfinite_state",
}
Q_STATUS = {
    0: "valid",
    1: "unreliable_constraint_denominator",
    2: "linear_solve_failed",
    3: "nonfinite_reconstruction",
}


@dataclass(frozen=True, slots=True)
class InputFrame:
    problem: QEqProblem
    source_timestep: int | None = None
    source_charges: np.ndarray | None = None
    source_converged: bool | None = None
    source_charge_residual: float | None = None
    source_scaled_kkt_backward_error: float | None = None
    source_charge_max_error_vs_oracle: float | None = None
    source_charge_rmse_vs_oracle: float | None = None


@dataclass(frozen=True, slots=True)
class InputSequence:
    kind: str
    frames: tuple[InputFrame, ...]
    dataset_id: str | None = None
    payload_sha256: str | None = None
    source_provenance: dict[str, object] | None = None


def u48(words: np.ndarray) -> int:
    values = [int(value) & 0xFFFF for value in words]
    return values[0] | (values[1] << 16) | (values[2] << 32)


def elapsed_cycles(time_raw: np.ndarray) -> int:
    return (u48(time_raw[3:6]) - u48(time_raw[0:3])) & ((1 << 48) - 1)


def pack_auxiliary(auxiliary: np.ndarray) -> np.ndarray:
    return np.concatenate((auxiliary[:, 0], auxiliary[:, 1])).astype(
        np.float32, copy=False
    )


def unpack_auxiliary(packed: np.ndarray, n: int) -> np.ndarray:
    return np.column_stack((packed[:n], packed[n:])).astype(np.float32, copy=False)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True, help="CSL compiler output directory")
    parser.add_argument("--cmaddr", help="IP:port for a CS system")
    parser.add_argument("--result-dir", required=True)
    parser.add_argument(
        "--trajectory",
        type=Path,
        help=(
            "chemistry trajectory directory containing manifest.json; when set, "
            "its H, chi, and total charge replace the generated trajectory"
        ),
    )
    parser.add_argument(
        "--frames",
        type=int,
        help="number of frames (default: all chemistry frames, otherwise 16)",
    )
    parser.add_argument(
        "--amplitude",
        type=float,
        default=0.03,
        help="generated-trajectory amplitude (ignored with --trajectory)",
    )
    parser.add_argument(
        "--total-charge",
        type=float,
        default=0.0,
        help="generated-trajectory charge (ignored with --trajectory)",
    )
    parser.add_argument("--max-iters", type=int, default=128)
    parser.add_argument("--rtol", type=float, default=1e-5)
    parser.add_argument("--atol", type=float, default=1e-7)
    parser.add_argument(
        "--modes", nargs="+", choices=PREDICTORS, default=list(PREDICTORS)
    )
    parser.add_argument("--max-charge-error", type=float, default=1e-3)
    parser.add_argument("--max-constraint-error", type=float, default=1e-4)
    parser.add_argument("--max-scaled-kkt-error", type=float, default=1e-4)
    parser.add_argument(
        "--require-previous-benefit",
        action="store_true",
        help="fail unless previous-frame starts reduce steady-state cycles and iterations",
    )
    return parser.parse_args()


def validate_args(args: argparse.Namespace) -> None:
    if args.frames is not None and args.frames < 2:
        raise ValueError("--frames must be at least 2")
    if not 0 < args.max_iters <= np.iinfo(np.int16).max:
        raise ValueError("--max-iters must be in [1, 32767]")
    if not np.isfinite(args.amplitude) or args.amplitude < 0.0:
        raise ValueError("--amplitude must be finite and nonnegative")
    if not np.isfinite(args.total_charge):
        raise ValueError("--total-charge must be finite")
    if (
        not np.isfinite(args.rtol)
        or not np.isfinite(args.atol)
        or args.rtol < 0.0
        or args.atol < 0.0
        or (args.rtol == 0.0 and args.atol == 0.0)
    ):
        raise ValueError("tolerances must be finite, nonnegative, and not both zero")
    if len(args.modes) != len(set(args.modes)):
        raise ValueError("--modes must not contain duplicates")
    if args.require_previous_benefit and not {"cold", "previous"}.issubset(args.modes):
        raise ValueError("the benefit gate requires cold and previous modes")
    for name in (
        "max_charge_error",
        "max_constraint_error",
        "max_scaled_kkt_error",
    ):
        value = getattr(args, name)
        if not np.isfinite(value) or value < 0.0:
            raise ValueError(f"--{name.replace('_', '-')} must be finite and nonnegative")


def build_input_sequence(args: argparse.Namespace, n: int) -> InputSequence:
    """Resolve either the generated workload or a validated chemistry trajectory."""
    if args.trajectory is None:
        frame_count = 16 if args.frames is None else args.frames
        return InputSequence(
            kind="generated",
            frames=tuple(
                InputFrame(
                    problem=alternating_chain(
                        n,
                        frame=frame,
                        amplitude=args.amplitude,
                        total_charge=args.total_charge,
                    )
                )
                for frame in range(frame_count)
            ),
        )

    trajectory = load_chemistry_trajectory(args.trajectory)
    if trajectory.n_atoms != n:
        raise ValueError(
            f"compiled N={n} does not match chemistry atom_count="
            f"{trajectory.n_atoms}"
        )
    frame_count = len(trajectory.frames) if args.frames is None else args.frames
    if frame_count > len(trajectory.frames):
        raise ValueError(
            f"--frames={frame_count} exceeds the chemistry trajectory's "
            f"{len(trajectory.frames)} frames"
        )
    report = validate_chemistry_trajectory(trajectory)
    validation_by_frame = {item.frame_index: item for item in report.frames}
    frames: list[InputFrame] = []
    for frame in trajectory.frames[:frame_count]:
        validation = validation_by_frame[frame.frame_index]
        frames.append(
            InputFrame(
                problem=frame.problem,
                source_timestep=frame.source_timestep,
                source_charges=frame.source_charges,
                source_converged=frame.source_converged,
                source_charge_residual=validation.charge_residual,
                source_scaled_kkt_backward_error=(
                    validation.scaled_kkt_backward_error
                ),
                source_charge_max_error_vs_oracle=(
                    validation.charge_max_error_vs_kkt
                ),
                source_charge_rmse_vs_oracle=validation.charge_rmse_vs_kkt,
            )
        )
    return InputSequence(
        kind="chemistry_trajectory",
        frames=tuple(frames),
        dataset_id=trajectory.dataset_id,
        payload_sha256=trajectory.payload_sha256,
        source_provenance=dict(trajectory.metadata["source"]),
    )


def rounded_problem(problem: QEqProblem) -> QEqProblem:
    return QEqProblem(
        hessian=problem.hessian.astype(np.float32).astype(np.float64),
        electronegativity=(
            problem.electronegativity.astype(np.float32).astype(np.float64)
        ),
        total_charge=float(np.float32(problem.total_charge)),
        positions=problem.positions,
        label=f"{problem.label}-f32-rounded",
    )


def max_present(records: list[dict[str, object]], key: str) -> float | None:
    values = [record[key] for record in records if record[key] is not None]
    return max(float(value) for value in values) if values else None


def summarize(records: list[dict[str, object]], modes: list[str]) -> dict[str, object]:
    by_mode: dict[str, dict[str, object]] = {}
    for mode in modes:
        selected = [record for record in records if record["mode"] == mode]
        steady = selected[1:]
        by_mode[mode] = {
            "frames": len(selected),
            "global_iterations_all": sum(
                int(record["global_iterations"]) for record in selected
            ),
            "global_iterations_steady": sum(
                int(record["global_iterations"]) for record in steady
            ),
            "predictor_cycles_all": sum(
                int(record["predictor_cycles"]) for record in selected
            ),
            "solver_cycles_all": sum(
                int(record["solver_cycles"]) for record in selected
            ),
            "total_device_cycles_all": sum(
                int(record["total_device_cycles"]) for record in selected
            ),
            "total_device_cycles_steady": sum(
                int(record["total_device_cycles"]) for record in steady
            ),
            "zero_iteration_frames": sum(
                int(record["global_iterations"]) == 0 for record in selected
            ),
            "max_charge_error": max(
                float(record["charge_max_error_vs_rounded_oracle"])
                for record in selected
            ),
            "max_constraint_error": max(
                float(record["charge_residual_host"]) for record in selected
            ),
            "max_scaled_kkt_error": max(
                float(record["scaled_kkt_backward_error_host"])
                for record in selected
            ),
            "max_source_charge_error_vs_oracle": max_present(
                selected, "source_charge_max_error_vs_oracle"
            ),
            "max_device_charge_error_vs_source": max_present(
                selected, "device_charge_max_error_vs_source"
            ),
            "max_device_charge_rmse_vs_source": max_present(
                selected, "device_charge_rmse_vs_source"
            ),
        }

    if "cold" in by_mode:
        cold_iterations = int(by_mode["cold"]["global_iterations_steady"])
        cold_cycles = int(by_mode["cold"]["total_device_cycles_steady"])
        for mode in modes:
            mode_iterations = int(by_mode[mode]["global_iterations_steady"])
            mode_cycles = int(by_mode[mode]["total_device_cycles_steady"])
            by_mode[mode]["steady_iteration_reduction_vs_cold"] = (
                1.0 - mode_iterations / cold_iterations
                if cold_iterations > 0
                else None
            )
            by_mode[mode]["steady_cycle_speedup_vs_cold"] = (
                cold_cycles / mode_cycles if mode_cycles > 0 else None
            )

    return {
        "measurement_scope": (
            "on-PE predictor plus solver cycles; host-to-device matrix/RHS transfers "
            "and validation transfers excluded"
        ),
        "frame_zero_policy": "all modes start from zero; steady excludes frame 0",
        "modes": by_mode,
    }


def write_outputs(
    result_dir: Path,
    records: list[dict[str, object]],
    summary: dict[str, object],
) -> None:
    (result_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    flat_rows: list[dict[str, object]] = []
    mode_summaries = summary["modes"]
    assert isinstance(mode_summaries, dict)
    for mode, values in mode_summaries.items():
        assert isinstance(values, dict)
        flat_rows.append({"mode": mode, **values})
    with (result_dir / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat_rows[0]))
        writer.writeheader()
        writer.writerows(flat_rows)
    with (result_dir / "records.jsonl").open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, sort_keys=True) + "\n")


def run_device(args: argparse.Namespace) -> int:
    validate_args(args)
    result_dir = Path(args.result_dir)
    result_dir.mkdir(parents=True, exist_ok=False)

    rtol_device = np.float32(args.rtol)
    atol_device = np.float32(args.atol)
    if (
        not np.isfinite(rtol_device)
        or not np.isfinite(atol_device)
        or (rtol_device == 0.0 and atol_device == 0.0)
    ):
        raise ValueError("tolerances are invalid after f32 conversion")

    from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=import-error,no-name-in-module
        MemcpyDataType,
        MemcpyOrder,
        SdkRuntime,
    )

    with open(Path(args.name) / "out.json", encoding="utf-8") as json_file:
        compile_data = json.load(json_file)
    n = int(compile_data["params"]["N"])
    replace_interval = int(compile_data["params"]["REPLACE_INTERVAL"])
    input_sequence = build_input_sequence(args, n)

    runner = SdkRuntime(args.name, cmaddr=args.cmaddr)
    symbols = {
        name: runner.get_id(name)
        for name in ("H", "rhs", "x", "q", "metrics", "stats", "time_words")
    }

    def h2d(symbol: str, values: np.ndarray, count: int) -> None:
        runner.memcpy_h2d(
            symbols[symbol],
            values,
            0,
            0,
            1,
            1,
            count,
            streaming=False,
            order=MemcpyOrder.ROW_MAJOR,
            data_type=MemcpyDataType.MEMCPY_32BIT,
            nonblock=False,
        )

    def d2h_f32(symbol: str, count: int) -> np.ndarray:
        result = np.zeros(count, dtype=np.float32)
        runner.memcpy_d2h(
            result,
            symbols[symbol],
            0,
            0,
            1,
            1,
            count,
            streaming=False,
            order=MemcpyOrder.ROW_MAJOR,
            data_type=MemcpyDataType.MEMCPY_32BIT,
            nonblock=False,
        )
        return result

    def d2h_u32(symbol: str, count: int) -> np.ndarray:
        result = np.zeros(count, dtype=np.uint32)
        runner.memcpy_d2h(
            result,
            symbols[symbol],
            0,
            0,
            1,
            1,
            count,
            streaming=False,
            order=MemcpyOrder.ROW_MAJOR,
            data_type=MemcpyDataType.MEMCPY_32BIT,
            nonblock=False,
        )
        return result

    def read_time() -> np.ndarray:
        result = np.zeros(6, dtype=np.uint32)
        runner.memcpy_d2h(
            result,
            symbols["time_words"],
            0,
            0,
            1,
            1,
            6,
            streaming=False,
            order=MemcpyOrder.ROW_MAJOR,
            data_type=MemcpyDataType.MEMCPY_16BIT,
            nonblock=False,
        )
        return result

    records: list[dict[str, object]] = []
    runner.load()
    runner.run()
    try:
        runner.launch("enable_timer", nonblock=False)
        for mode_name in args.modes:
            mode: Predictor = mode_name
            history: list[np.ndarray] = []
            runner.launch("reset_sequence", nonblock=False)
            for frame, input_frame in enumerate(input_sequence.frames):
                problem = input_frame.problem
                rounded = rounded_problem(problem)
                h_device = np.ascontiguousarray(problem.hessian, dtype=np.float32)
                chi_device = np.ascontiguousarray(
                    problem.electronegativity, dtype=np.float32
                )
                rhs_device = np.concatenate(
                    (-chi_device, np.ones(n, dtype=np.float32))
                ).astype(np.float32, copy=False)
                rhs_host = np.column_stack(
                    (-rounded.electronegativity, np.ones(n, dtype=np.float64))
                )
                thresholds = args.atol + args.rtol * np.linalg.norm(rhs_host, axis=0)

                expected_initial = predict_auxiliary(
                    mode, history, shape=(n, 2)
                )
                h2d("H", h_device.ravel(order="C"), n * n)
                h2d("rhs", rhs_device, 2 * n)
                runner.launch(
                    "prepare_initial", np.int16(PREDICTOR_CODES[mode]), nonblock=False
                )
                predictor_cycles = elapsed_cycles(read_time())
                initial_packed = d2h_f32("x", 2 * n)
                initial_auxiliary = unpack_auxiliary(initial_packed, n)
                np.testing.assert_allclose(
                    initial_auxiliary, expected_initial, rtol=0.0, atol=2e-7
                )
                initial_residual_norms = np.linalg.norm(
                    rhs_host
                    - rounded.hessian @ initial_auxiliary.astype(np.float64),
                    axis=0,
                )
                direct = solve_dual_direct(rounded)
                assert direct.auxiliary is not None
                initial_error = float(
                    np.linalg.norm(
                        initial_auxiliary.astype(np.float64) - direct.auxiliary
                    )
                )
                direct_norm = float(np.linalg.norm(direct.auxiliary))

                runner.launch(
                    "solve",
                    np.int16(args.max_iters),
                    rtol_device,
                    atol_device,
                    np.float32(problem.total_charge),
                    nonblock=False,
                )
                solver_cycles = elapsed_cycles(read_time())
                x_result = d2h_f32("x", 2 * n)
                q_result = d2h_f32("q", n)
                metrics_result = d2h_f32("metrics", 18)
                stats_result = d2h_u32("stats", 8)

                auxiliary = unpack_auxiliary(x_result, n).astype(np.float64)
                fresh_residual_norms = np.linalg.norm(
                    rhs_host - rounded.hessian @ auxiliary, axis=0
                )
                rhs_status = (int(stats_result[3]), int(stats_result[4]))
                q_status = int(stats_result[5])
                outputs_finite = bool(
                    np.all(np.isfinite(x_result))
                    and np.all(np.isfinite(q_result))
                    and np.all(np.isfinite(metrics_result))
                )
                device_charge_max_error_vs_source = None
                device_charge_rmse_vs_source = None
                if input_frame.source_charges is not None and np.all(
                    np.isfinite(q_result)
                ):
                    source_difference = (
                        q_result.astype(np.float64) - input_frame.source_charges
                    )
                    device_charge_max_error_vs_source = float(
                        np.max(np.abs(source_difference))
                    )
                    device_charge_rmse_vs_source = float(
                        np.sqrt(np.mean(source_difference**2))
                    )

                record: dict[str, object] = {
                    "case": problem.label,
                    "input_kind": input_sequence.kind,
                    "dataset_id": input_sequence.dataset_id,
                    "payload_sha256": input_sequence.payload_sha256,
                    "mode": mode,
                    "frame": frame,
                    "source_timestep": input_frame.source_timestep,
                    "source_converged": input_frame.source_converged,
                    "n": n,
                    "amplitude": (
                        args.amplitude if input_sequence.kind == "generated" else None
                    ),
                    "total_charge": problem.total_charge,
                    "replace_interval": replace_interval,
                    "rtol": args.rtol,
                    "atol": args.atol,
                    "max_iterations": args.max_iters,
                    "global_iterations": int(stats_result[0]),
                    "rhs_iterations": [
                        int(stats_result[1]),
                        int(stats_result[2]),
                    ],
                    "rhs_status": [
                        RHS_STATUS.get(code, f"unknown_{code}") for code in rhs_status
                    ],
                    "q_status": Q_STATUS.get(q_status, f"unknown_{q_status}"),
                    "replacement_counts": [
                        int(stats_result[6]),
                        int(stats_result[7]),
                    ],
                    "outputs_finite": outputs_finite,
                    "initial_residual_norms_host": initial_residual_norms.tolist(),
                    "thresholds_host": thresholds.tolist(),
                    "initial_auxiliary_error_l2_vs_direct": initial_error,
                    "initial_auxiliary_relative_error_vs_direct": (
                        initial_error / direct_norm if direct_norm > 0.0 else 0.0
                    ),
                    "fresh_residual_norms_host": fresh_residual_norms.tolist(),
                    "predictor_cycles": predictor_cycles,
                    "solver_cycles": solver_cycles,
                    "total_device_cycles": predictor_cycles + solver_cycles,
                    "charge_residual_host": None,
                    "scaled_kkt_backward_error_host": None,
                    "charge_max_error_vs_rounded_oracle": None,
                    "source_charge_residual": input_frame.source_charge_residual,
                    "source_scaled_kkt_backward_error": (
                        input_frame.source_scaled_kkt_backward_error
                    ),
                    "source_charge_max_error_vs_oracle": (
                        input_frame.source_charge_max_error_vs_oracle
                    ),
                    "source_charge_rmse_vs_oracle": (
                        input_frame.source_charge_rmse_vs_oracle
                    ),
                    "device_charge_max_error_vs_source": (
                        device_charge_max_error_vs_source
                    ),
                    "device_charge_rmse_vs_source": device_charge_rmse_vs_source,
                }

                if rhs_status != (0, 0) or q_status != 0 or not outputs_finite:
                    print("FRAME_JSON: " + json.dumps(record, sort_keys=True))
                    raise AssertionError(
                        f"frame failed for {mode} frame {frame}: "
                        f"rhs={record['rhs_status']}, q={record['q_status']}, "
                        f"finite={outputs_finite}"
                    )

                device_solution = QEqSolution(
                    charges=q_result.astype(np.float64),
                    lagrange_multiplier=float(metrics_result[0]),
                    method="wse3-fabric-simulator-f32-trajectory",
                    auxiliary=auxiliary,
                    iterations=(int(stats_result[1]), int(stats_result[2])),
                    converged=(True, True),
                    linear_residual_norms=tuple(float(value) for value in fresh_residual_norms),
                )
                oracle = solve_kkt(rounded)
                comparison = compare_to_oracle(rounded, device_solution, oracle)
                kkt_metrics = evaluate_solution(rounded, device_solution)
                record.update(
                    {
                        "charge_residual_host": kkt_metrics.charge_residual,
                        "scaled_kkt_backward_error_host": (
                            kkt_metrics.scaled_kkt_backward_error
                        ),
                        "charge_max_error_vs_rounded_oracle": (
                            comparison.charge_max_error
                        ),
                    }
                )
                print("FRAME_JSON: " + json.dumps(record, sort_keys=True))

                if np.any(fresh_residual_norms > 1.25 * thresholds):
                    raise AssertionError(
                        f"fresh residual gate failed for {mode} frame {frame}"
                    )
                if comparison.charge_max_error > args.max_charge_error:
                    raise AssertionError(
                        f"charge-error gate failed for {mode} frame {frame}"
                    )
                if kkt_metrics.charge_residual > args.max_constraint_error:
                    raise AssertionError(
                        f"constraint gate failed for {mode} frame {frame}"
                    )
                if (
                    kkt_metrics.scaled_kkt_backward_error
                    > args.max_scaled_kkt_error
                ):
                    raise AssertionError(
                        f"KKT gate failed for {mode} frame {frame}"
                    )

                records.append(record)
                history.append(unpack_auxiliary(x_result, n).copy())
    finally:
        runner.stop()

    summary = summarize(records, list(args.modes))
    summary.update(
        {
            "input_kind": input_sequence.kind,
            "dataset_id": input_sequence.dataset_id,
            "payload_sha256": input_sequence.payload_sha256,
            "source_provenance": input_sequence.source_provenance,
            "n": n,
            "frames": len(input_sequence.frames),
            "amplitude": (
                args.amplitude if input_sequence.kind == "generated" else None
            ),
            "total_charge": (
                args.total_charge if input_sequence.kind == "generated" else None
            ),
            "rtol": args.rtol,
            "atol": args.atol,
            "max_iterations": args.max_iters,
            "replace_interval": replace_interval,
        }
    )
    write_outputs(result_dir, records, summary)
    print("SUMMARY_JSON: " + json.dumps(summary, sort_keys=True))

    if args.require_previous_benefit:
        modes = summary["modes"]
        assert isinstance(modes, dict)
        cold = modes["cold"]
        previous = modes["previous"]
        assert isinstance(cold, dict) and isinstance(previous, dict)
        if not (
            int(previous["global_iterations_steady"])
            < int(cold["global_iterations_steady"])
            and int(previous["total_device_cycles_steady"])
            < int(cold["total_device_cycles_steady"])
        ):
            raise AssertionError(
                "previous-frame starts did not reduce both steady-state iterations "
                "and on-PE cycles"
            )
    print("SUCCESS!")
    return 0


def main() -> int:
    return run_device(parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
