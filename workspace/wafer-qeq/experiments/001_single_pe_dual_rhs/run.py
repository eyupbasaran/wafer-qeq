#!/usr/bin/env cs_python
"""Run and validate the single-PE f32 WaferQEq feasibility kernel."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from waferqeq.direct import solve_dual_direct, solve_kkt  # noqa: E402
from waferqeq.observables import compare_to_oracle, evaluate_solution  # noqa: E402
from waferqeq.problem import QEqProblem  # noqa: E402
from waferqeq.solution import QEqSolution  # noqa: E402
from waferqeq.systems import (  # noqa: E402
    alternating_chain,
    diatomic_exact,
    fixed_hardness_chain,
    identical_atoms,
    spectral_stress,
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


def make_problem(case: str, n: int, frame: int, condition: float) -> QEqProblem:
    if case == "diatomic":
        problem = diatomic_exact()
    elif case == "diagonal":
        if n != 4:
            raise ValueError("the diagonal exact case requires N=4")
        problem = QEqProblem(
            hessian=np.diag([2.0, 4.0, 5.0, 10.0]),
            electronegativity=np.array([1.0, -2.0, 3.0, -4.0]),
            total_charge=0.5,
            label="diagonal-one-iteration",
        )
    elif case == "independent-mask":
        problem = QEqProblem(
            hessian=np.diag(np.linspace(2.0, 5.0, num=n)),
            electronegativity=np.zeros(n),
            total_charge=1.0,
            label=f"independent-mask-{n}",
        )
    elif case == "identical":
        problem = identical_atoms(n, total_charge=1.5)
    elif case == "alternating":
        problem = alternating_chain(n, frame=frame)
    elif case == "fixed":
        problem = fixed_hardness_chain(n, frame=frame)
    elif case == "spectral":
        problem = spectral_stress(n, condition_number=condition)
    else:
        raise ValueError(f"unknown case: {case}")
    if problem.n_atoms != n:
        raise ValueError(
            f"case {case!r} contains {problem.n_atoms} atoms but the ELF uses N={n}"
        )
    return problem


def u48(words: np.ndarray) -> int:
    values = [int(value) & 0xFFFF for value in words]
    return values[0] | (values[1] << 16) | (values[2] << 32)


def json_float(value: float | np.floating) -> float | str:
    """Encode non-finite diagnostics without emitting non-standard JSON NaN."""

    result = float(value)
    if np.isnan(result):
        return "nan"
    if np.isposinf(result):
        return "inf"
    if np.isneginf(result):
        return "-inf"
    return result


def is_expected_max_iteration_failure(
    rhs_status: tuple[int, int], q_status: int, *, enabled: bool
) -> bool:
    """Accept the intended stress outcome, never a numerical breakdown."""

    return (
        enabled
        and q_status == 2
        and all(code in (0, 1) for code in rhs_status)
        and any(code == 1 for code in rhs_status)
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", help="CSL compiler output directory")
    parser.add_argument("--cmaddr", help="IP:port for a CS system")
    parser.add_argument(
        "--case",
        choices=(
            "diatomic",
            "diagonal",
            "independent-mask",
            "identical",
            "alternating",
            "fixed",
            "spectral",
        ),
        default="fixed",
    )
    parser.add_argument("--frame", type=int, default=0)
    parser.add_argument("--condition", type=float, default=1e2)
    parser.add_argument("--max-iters", type=int, default=128)
    parser.add_argument("--rtol", type=float, default=1e-5)
    parser.add_argument("--atol", type=float, default=1e-7)
    parser.add_argument("--initial", choices=("zero", "direct"), default="zero")
    parser.add_argument("--max-charge-error", type=float, default=1e-3)
    parser.add_argument("--max-constraint-error", type=float, default=1e-4)
    parser.add_argument("--max-scaled-kkt-error", type=float, default=1e-4)
    parser.add_argument(
        "--allow-max-iterations",
        action="store_true",
        help="accept only the specific max-iteration failure class",
    )
    parser.add_argument(
        "--host-only-n",
        type=int,
        help="generate and validate a host case without importing the Cerebras runtime",
    )
    return parser.parse_args()


def host_only_summary(args: argparse.Namespace) -> int:
    n = args.host_only_n
    if n is None:
        raise ValueError("--host-only-n is required for host-only mode")
    problem = make_problem(args.case, n, args.frame, args.condition)
    oracle = solve_kkt(problem)
    dual = solve_dual_direct(problem)
    comparison = compare_to_oracle(problem, dual, oracle)
    metrics = evaluate_solution(problem, dual)
    print(
        json.dumps(
            {
                "case": problem.label,
                "n": n,
                "condition_number": comparison.condition_number,
                "dual_vs_kkt_charge_max_error": comparison.charge_max_error,
                "scaled_kkt_backward_error": metrics.scaled_kkt_backward_error,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


def run_device(args: argparse.Namespace) -> int:
    if not args.name:
        raise ValueError("--name is required unless --host-only-n is used")
    if not 0 < args.max_iters <= np.iinfo(np.int16).max:
        raise ValueError("--max-iters must be in [1, 32767]")
    if (
        not np.isfinite(args.rtol)
        or not np.isfinite(args.atol)
        or args.rtol < 0.0
        or args.atol < 0.0
        or (args.rtol == 0.0 and args.atol == 0.0)
    ):
        raise ValueError("--rtol and --atol must be finite, nonnegative, and not both zero")
    rtol_device = np.float32(args.rtol)
    atol_device = np.float32(args.atol)
    if (
        not np.isfinite(rtol_device)
        or not np.isfinite(atol_device)
        or (rtol_device == 0.0 and atol_device == 0.0)
    ):
        raise ValueError("tolerances are invalid after conversion to f32")

    from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=import-error,no-name-in-module
        MemcpyDataType,
        MemcpyOrder,
        SdkRuntime,
    )

    with open(Path(args.name) / "out.json", encoding="utf-8") as json_file:
        compile_data = json.load(json_file)
    n = int(compile_data["params"]["N"])
    replace_interval = int(compile_data["params"]["REPLACE_INTERVAL"])
    problem = make_problem(args.case, n, args.frame, args.condition)

    h_device = np.ascontiguousarray(problem.hessian, dtype=np.float32)
    chi_device = np.ascontiguousarray(problem.electronegativity, dtype=np.float32)
    total_charge_device = np.float32(problem.total_charge)
    rhs_device = np.concatenate(
        (-chi_device, np.ones(n, dtype=np.float32))
    ).astype(np.float32, copy=False)
    rhs_matrix_device = np.column_stack((rhs_device[:n], rhs_device[n:]))
    rhs_norms_device = np.sqrt(
        np.sum(rhs_matrix_device * rhs_matrix_device, axis=0, dtype=np.float32)
    ).astype(np.float32)
    thresholds_device = (
        atol_device + rtol_device * rhs_norms_device
    ).astype(np.float32)
    if np.any(~np.isfinite(thresholds_device)) or np.any(thresholds_device <= 0.0):
        raise ValueError("convergence threshold is invalid after f32 arithmetic")

    if args.initial == "direct":
        direct = solve_dual_direct(problem)
        assert direct.auxiliary is not None
        x_device = np.concatenate(
            (direct.auxiliary[:, 0], direct.auxiliary[:, 1])
        ).astype(np.float32)
    else:
        x_device = np.zeros(2 * n, dtype=np.float32)

    runner = SdkRuntime(args.name, cmaddr=args.cmaddr)
    symbols = {
        name: runner.get_id(name)
        for name in ("H", "rhs", "x", "q", "metrics", "stats", "time_words")
    }
    runner.load()
    runner.run()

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

    try:
        h2d("H", h_device.ravel(order="C"), n * n)
        h2d("rhs", rhs_device, 2 * n)
        h2d("x", x_device, 2 * n)
        runner.launch("enable_timer", nonblock=False)
        runner.launch(
            "solve",
            np.int16(args.max_iters),
            rtol_device,
            atol_device,
            total_charge_device,
            nonblock=False,
        )

        x_result = d2h_f32("x", 2 * n)
        q_result = d2h_f32("q", n)
        metrics_result = d2h_f32("metrics", 18)

        stats_result = np.zeros(8, dtype=np.uint32)
        runner.memcpy_d2h(
            stats_result,
            symbols["stats"],
            0,
            0,
            1,
            1,
            8,
            streaming=False,
            order=MemcpyOrder.ROW_MAJOR,
            data_type=MemcpyDataType.MEMCPY_32BIT,
            nonblock=False,
        )

        time_raw = np.zeros(6, dtype=np.uint32)
        runner.memcpy_d2h(
            time_raw,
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
    finally:
        runner.stop()

    cycles = (u48(time_raw[3:6]) - u48(time_raw[0:3])) & ((1 << 48) - 1)
    rhs_status = (int(stats_result[3]), int(stats_result[4]))
    q_status = int(stats_result[5])

    # Describe the exact f32-rounded problem actually uploaded to the device.
    rounded_problem = QEqProblem(
        hessian=h_device.astype(np.float64),
        electronegativity=chi_device.astype(np.float64),
        total_charge=float(total_charge_device),
        positions=problem.positions,
        label=f"{problem.label}-f32-rounded",
    )
    auxiliary = np.column_stack((x_result[:n], x_result[n:])).astype(np.float64)
    rhs_host = np.column_stack(
        (-rounded_problem.electronegativity, np.ones(n, dtype=np.float64))
    )
    thresholds = args.atol + args.rtol * np.linalg.norm(rhs_host, axis=0)
    if np.all(np.isfinite(auxiliary)):
        fresh_residual_norms = np.linalg.norm(
            rhs_host - rounded_problem.hessian @ auxiliary, axis=0
        )
    else:
        fresh_residual_norms = np.full(2, np.nan, dtype=np.float64)

    outputs_finite = bool(
        np.all(np.isfinite(x_result))
        and np.all(np.isfinite(q_result))
        and np.all(np.isfinite(metrics_result))
    )
    converged = rhs_status == (0, 0) and q_status == 0

    record = {
        "case": problem.label,
        "n": n,
        "replace_interval": replace_interval,
        "rtol": args.rtol,
        "atol": args.atol,
        "max_iterations": args.max_iters,
        "initial": args.initial,
        "global_iterations": int(stats_result[0]),
        "rhs_iterations": [int(stats_result[1]), int(stats_result[2])],
        "rhs_status": [RHS_STATUS.get(code, f"unknown_{code}") for code in rhs_status],
        "q_status": Q_STATUS.get(q_status, f"unknown_{q_status}"),
        "replacement_counts": [int(stats_result[6]), int(stats_result[7])],
        "outputs_finite": outputs_finite,
        "fresh_residual_norms_host": [json_float(v) for v in fresh_residual_norms],
        "thresholds_host": thresholds.tolist(),
        "charge_residual_host": None,
        "stationarity_inf_host": None,
        "scaled_kkt_backward_error_host": None,
        "charge_max_error_vs_rounded_oracle": None,
        "charge_rmse_vs_rounded_oracle": None,
        "charge_max_error_vs_original_oracle": None,
        "charge_rmse_vs_original_oracle": None,
        "energy_abs_error_vs_rounded_oracle": None,
        "energy_error_per_atom_vs_rounded_oracle": None,
        "dipole_error_norm_vs_rounded_oracle": None,
        "condition_number_rounded": float(np.linalg.cond(rounded_problem.hessian)),
        "estimated_static_data_bytes": 4 * (n * n + 16 * n + 18) + 8 * 4 + 12 * 2,
        "simulator_cycles": cycles,
        "device_final_squared_residual_gap": [
            json_float(metrics_result[16]),
            json_float(metrics_result[17]),
        ],
        "device_metrics": [json_float(v) for v in metrics_result],
    }

    if not converged:
        print("RESULT_JSON: " + json.dumps(record, sort_keys=True))
        expected_max_iterations = is_expected_max_iteration_failure(
            rhs_status,
            q_status,
            enabled=args.allow_max_iterations,
        )
        if expected_max_iterations:
            print("EXPECTED_MAX_ITERATIONS")
            return 0
        raise AssertionError(
            f"device solve failed: rhs_status={record['rhs_status']}, "
            f"q_status={record['q_status']}"
        )

    if not outputs_finite:
        print("RESULT_JSON: " + json.dumps(record, sort_keys=True))
        raise AssertionError("device reported success with non-finite output")

    # Only a status-valid, finite result is allowed to become a QEqSolution.
    # This keeps expected failure cases and non-finite diagnostics distinct
    # from mathematical solutions.
    original_oracle = solve_kkt(problem)
    rounded_oracle = solve_kkt(rounded_problem)
    device_solution = QEqSolution(
        charges=q_result.astype(np.float64),
        lagrange_multiplier=float(metrics_result[0]),
        method="wse3-fabric-simulator-f32",
        auxiliary=auxiliary,
        iterations=(int(stats_result[1]), int(stats_result[2])),
        converged=(True, True),
        linear_residual_norms=(
            float(np.sqrt(metrics_result[3])),
            float(np.sqrt(metrics_result[4])),
        ),
    )
    rounded_comparison = compare_to_oracle(
        rounded_problem, device_solution, rounded_oracle
    )
    original_comparison = compare_to_oracle(problem, device_solution, original_oracle)
    device_kkt_metrics = evaluate_solution(rounded_problem, device_solution)
    record.update(
        {
            "charge_residual_host": device_kkt_metrics.charge_residual,
            "stationarity_inf_host": device_kkt_metrics.stationarity_inf,
            "scaled_kkt_backward_error_host": (
                device_kkt_metrics.scaled_kkt_backward_error
            ),
            "charge_max_error_vs_rounded_oracle": (
                rounded_comparison.charge_max_error
            ),
            "charge_rmse_vs_rounded_oracle": rounded_comparison.charge_rmse,
            "charge_max_error_vs_original_oracle": (
                original_comparison.charge_max_error
            ),
            "charge_rmse_vs_original_oracle": original_comparison.charge_rmse,
            "energy_abs_error_vs_rounded_oracle": (
                rounded_comparison.energy_abs_error
            ),
            "energy_error_per_atom_vs_rounded_oracle": (
                rounded_comparison.energy_per_atom_abs_error
            ),
            "dipole_error_norm_vs_rounded_oracle": (
                rounded_comparison.dipole_error_norm
            ),
        }
    )
    print("RESULT_JSON: " + json.dumps(record, sort_keys=True))

    # Device and host residual calculations use different f32/f64 accumulation
    # orders, so validate the mathematical threshold with a small safety factor.
    if np.any(fresh_residual_norms > 1.25 * thresholds):
        raise AssertionError(
            f"fresh host residual exceeds tolerance: {fresh_residual_norms} > {thresholds}"
        )
    if rounded_comparison.charge_max_error > args.max_charge_error:
        raise AssertionError(
            "charge error versus f32-rounded oracle exceeds gate: "
            f"{rounded_comparison.charge_max_error} > {args.max_charge_error}"
        )
    if device_kkt_metrics.charge_residual > args.max_constraint_error:
        raise AssertionError(
            "charge-constraint residual exceeds gate: "
            f"{device_kkt_metrics.charge_residual} > {args.max_constraint_error}"
        )
    if device_kkt_metrics.scaled_kkt_backward_error > args.max_scaled_kkt_error:
        raise AssertionError(
            "scaled KKT backward error exceeds gate: "
            f"{device_kkt_metrics.scaled_kkt_backward_error} > "
            f"{args.max_scaled_kkt_error}"
        )

    np.testing.assert_allclose(
        float(metrics_result[5]),
        device_kkt_metrics.charge_residual,
        rtol=5e-3,
        atol=5e-7,
    )
    np.testing.assert_allclose(
        float(metrics_result[6]),
        device_kkt_metrics.stationarity_inf,
        rtol=5e-3,
        atol=5e-6,
    )
    print("SUCCESS!")
    return 0


def main() -> int:
    args = parse_args()
    if args.host_only_n is not None:
        return host_only_summary(args)
    return run_device(args)


if __name__ == "__main__":
    raise SystemExit(main())
