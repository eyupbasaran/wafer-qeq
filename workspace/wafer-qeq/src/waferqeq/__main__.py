"""Run the deterministic WaferQEq CPU milestone."""

from __future__ import annotations

import argparse

from .direct import solve_kkt
from .observables import compare_to_oracle, evaluate_solution
from .pcg import solve_dual_pcg
from .systems import smooth_trajectory


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare cold and trajectory-warm fused PCG with the KKT oracle"
    )
    parser.add_argument("--atoms", type=int, default=32)
    parser.add_argument("--frames", type=int, default=8)
    parser.add_argument("--rtol", type=float, default=1e-10)
    args = parser.parse_args()

    previous_auxiliary = None
    total_cold = 0
    total_warm = 0
    worst_charge_error = 0.0
    worst_backward_error = 0.0
    worst_energy_error = 0.0
    worst_dipole_error = 0.0
    condition_numbers: list[float] = []

    print("frame  cold(s,t)  warm(s,t)  max|dq|       charge-residual  kkt-backward")
    for frame, problem in enumerate(
        smooth_trajectory(args.atoms, args.frames), start=0
    ):
        oracle = solve_kkt(problem)
        cold = solve_dual_pcg(problem, rtol=args.rtol)
        warm = solve_dual_pcg(
            problem, initial_auxiliary=previous_auxiliary, rtol=args.rtol
        )
        metrics = evaluate_solution(problem, warm)
        comparison = compare_to_oracle(problem, warm, oracle)
        charge_error = comparison.charge_max_error
        worst_charge_error = max(worst_charge_error, charge_error)
        worst_energy_error = max(
            worst_energy_error, comparison.energy_per_atom_abs_error
        )
        worst_dipole_error = max(
            worst_dipole_error, comparison.dipole_error_norm or 0.0
        )
        condition_numbers.append(comparison.condition_number)
        worst_backward_error = max(
            worst_backward_error, metrics.scaled_kkt_backward_error
        )
        total_cold += max(cold.iterations or (0,))
        total_warm += max(warm.iterations or (0,))
        print(
            f"{frame:5d}  {str(cold.iterations):>9}  {str(warm.iterations):>9}  "
            f"{charge_error:11.3e}  {metrics.charge_residual:15.3e}  "
            f"{metrics.scaled_kkt_backward_error:12.3e}"
        )
        previous_auxiliary = warm.auxiliary

    print()
    print(f"aggregate synchronized iterations: cold={total_cold}, warm={total_warm}")
    print(f"worst max charge error vs KKT:     {worst_charge_error:.3e}")
    print(f"worst scaled KKT backward error:   {worst_backward_error:.3e}")
    print(f"worst energy error per atom:       {worst_energy_error:.3e}")
    print(f"worst dipole error norm:           {worst_dipole_error:.3e}")
    print(
        "H condition-number range:         "
        f"{min(condition_numbers):.3e} .. {max(condition_numbers):.3e}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
