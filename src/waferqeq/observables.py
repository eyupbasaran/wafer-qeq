"""Physical observables and numerical validation metrics."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .problem import QEqProblem
from .solution import QEqSolution


@dataclass(frozen=True, slots=True)
class QEqMetrics:
    energy: float
    charge_residual: float
    stationarity_inf: float
    scaled_kkt_backward_error: float


@dataclass(frozen=True, slots=True)
class QEqComparison:
    charge_max_error: float
    charge_rmse: float
    energy_abs_error: float
    energy_per_atom_abs_error: float
    dipole_error_norm: float | None
    condition_number: float


def energy(problem: QEqProblem, charges: NDArray[np.float64]) -> float:
    q = np.asarray(charges, dtype=np.float64)
    return float(
        problem.electronegativity @ q + 0.5 * q @ problem.hessian @ q
    )


def dipole(
    problem: QEqProblem,
    charges: NDArray[np.float64],
    *,
    origin: NDArray[np.float64] | None = None,
) -> NDArray[np.float64]:
    if problem.positions is None:
        raise ValueError("dipole requires atomic positions")
    if origin is None:
        origin_array = np.zeros(3, dtype=np.float64)
    else:
        origin_array = np.asarray(origin, dtype=np.float64)
        if origin_array.shape != (3,):
            raise ValueError("origin must have shape (3,)")
    return np.asarray(charges, dtype=np.float64) @ (
        problem.positions - origin_array
    )


def evaluate_solution(problem: QEqProblem, solution: QEqSolution) -> QEqMetrics:
    q = solution.charges
    stationarity = (
        problem.hessian @ q
        + problem.electronegativity
        + solution.lagrange_multiplier
    )
    charge_residual = abs(float(np.sum(q) - problem.total_charge))

    n = problem.n_atoms
    kkt = np.empty((n + 1, n + 1), dtype=np.float64)
    kkt[:n, :n] = problem.hessian
    kkt[:n, n] = 1.0
    kkt[n, :n] = 1.0
    kkt[n, n] = 0.0
    state = np.concatenate((q, [solution.lagrange_multiplier]))
    rhs = np.concatenate((-problem.electronegativity, [problem.total_charge]))
    residual = kkt @ state - rhs
    scale = (
        np.linalg.norm(kkt, ord=np.inf) * np.linalg.norm(state, ord=np.inf)
        + np.linalg.norm(rhs, ord=np.inf)
    )
    backward_error = float(
        np.linalg.norm(residual, ord=np.inf) / max(scale, np.finfo(np.float64).tiny)
    )
    return QEqMetrics(
        energy=energy(problem, q),
        charge_residual=charge_residual,
        stationarity_inf=float(np.linalg.norm(stationarity, ord=np.inf)),
        scaled_kkt_backward_error=backward_error,
    )


def compare_to_oracle(
    problem: QEqProblem,
    candidate: QEqSolution,
    oracle: QEqSolution,
) -> QEqComparison:
    charge_delta = candidate.charges - oracle.charges
    candidate_energy = energy(problem, candidate.charges)
    oracle_energy = energy(problem, oracle.charges)
    dipole_error_norm: float | None = None
    if problem.positions is not None:
        dipole_error_norm = float(
            np.linalg.norm(
                dipole(problem, candidate.charges) - dipole(problem, oracle.charges)
            )
        )
    energy_error = abs(candidate_energy - oracle_energy)
    return QEqComparison(
        charge_max_error=float(np.max(np.abs(charge_delta))),
        charge_rmse=float(np.sqrt(np.mean(charge_delta**2))),
        energy_abs_error=energy_error,
        energy_per_atom_abs_error=energy_error / problem.n_atoms,
        dipole_error_norm=dipole_error_norm,
        condition_number=float(np.linalg.cond(problem.hessian)),
    )
