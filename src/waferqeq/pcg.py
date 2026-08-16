"""Fused/batched two-right-hand-side preconditioned conjugate gradient."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from .problem import QEqProblem
from .solution import QEqSolution


@dataclass(frozen=True, slots=True)
class FusedPCGResult:
    solution: NDArray[np.float64]
    iterations: tuple[int, ...]
    converged: tuple[bool, ...]
    residual_norms: tuple[float, ...]
    residual_history: tuple[tuple[float, ...], ...]


def fused_pcg(
    matrix: NDArray[np.float64],
    rhs: NDArray[np.float64],
    *,
    initial: NDArray[np.float64] | None = None,
    inverse_diagonal: NDArray[np.float64] | None = None,
    rtol: float = 1e-10,
    atol: float = 0.0,
    max_iterations: int | None = None,
    residual_replacement_interval: int | None = None,
) -> FusedPCGResult:
    """Solve one or more SPD systems while sharing each matrix application.

    Every right-hand side retains independent alpha, beta, and convergence
    state. This is intentionally not described as true block-PCG.
    """

    a = np.asarray(matrix, dtype=np.float64)
    b = np.asarray(rhs, dtype=np.float64)
    if b.ndim == 1:
        b = b[:, None]
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError("matrix must be square")
    if b.ndim != 2 or b.shape[0] != a.shape[0]:
        raise ValueError("rhs must have shape (n, n_rhs)")
    if rtol < 0.0 or atol < 0.0:
        raise ValueError("rtol and atol must be nonnegative")
    if not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError("matrix and rhs must be finite")
    if not np.allclose(a, a.T, rtol=1e-12, atol=1e-12):
        raise ValueError("matrix must be symmetric")
    if residual_replacement_interval is not None and residual_replacement_interval < 1:
        raise ValueError("residual_replacement_interval must be positive")

    n, n_rhs = b.shape
    if max_iterations is None:
        max_iterations = max(1, 10 * n)
    if max_iterations < 0:
        raise ValueError("max_iterations must be nonnegative")

    if initial is None:
        x = np.zeros_like(b)
    else:
        x = np.array(initial, dtype=np.float64, copy=True)
        if x.shape != b.shape:
            raise ValueError("initial must have the same shape as rhs")
        if not np.all(np.isfinite(x)):
            raise ValueError("initial must be finite")

    if inverse_diagonal is None:
        diagonal = np.diag(a)
        if np.any(diagonal <= 0.0):
            raise ValueError("Jacobi preconditioner requires a positive diagonal")
        m_inv = 1.0 / diagonal
    else:
        m_inv = np.asarray(inverse_diagonal, dtype=np.float64)
        if m_inv.shape != (n,) or not np.all(np.isfinite(m_inv)):
            raise ValueError("inverse_diagonal must be a finite length-n vector")
        if np.any(m_inv <= 0.0):
            raise ValueError("inverse_diagonal must be positive")

    residual = b - a @ x
    z = m_inv[:, None] * residual
    direction = z.copy()
    rho = np.sum(residual * z, axis=0)
    rhs_norms = np.linalg.norm(b, axis=0)
    thresholds = atol + rtol * rhs_norms
    residual_norms = np.linalg.norm(residual, axis=0)
    history: list[tuple[float, ...]] = [tuple(float(v) for v in residual_norms)]
    iteration_counts = np.zeros(n_rhs, dtype=np.int64)
    converged = residual_norms <= thresholds

    for iteration in range(1, max_iterations + 1):
        active = ~converged
        if not np.any(active):
            break

        direction[:, ~active] = 0.0
        a_direction = a @ direction
        denominator = np.sum(direction * a_direction, axis=0)
        if np.any(denominator[active] <= 0.0):
            raise np.linalg.LinAlgError("PCG lost positive curvature")

        alpha = np.zeros(n_rhs, dtype=np.float64)
        alpha[active] = rho[active] / denominator[active]
        x[:, active] += direction[:, active] * alpha[active]
        residual[:, active] -= a_direction[:, active] * alpha[active]
        iteration_counts[active] = iteration

        residual_norms = np.linalg.norm(residual, axis=0)
        recursive_candidate = active & (residual_norms <= thresholds)
        periodic_refresh = np.zeros(n_rhs, dtype=bool)
        if (
            residual_replacement_interval is not None
            and iteration % residual_replacement_interval == 0
        ):
            periodic_refresh = active.copy()
        refresh = recursive_candidate | periodic_refresh
        if np.any(refresh):
            residual[:, refresh] = b[:, refresh] - a @ x[:, refresh]
            residual_norms[refresh] = np.linalg.norm(residual[:, refresh], axis=0)
        history.append(tuple(float(v) for v in residual_norms))
        newly_converged = active & (residual_norms <= thresholds)
        converged |= newly_converged
        still_active = ~converged
        if not np.any(still_active):
            break

        z = m_inv[:, None] * residual
        rho_new = np.sum(residual * z, axis=0)
        continuing = still_active & ~refresh
        restarting = still_active & refresh
        beta = np.zeros(n_rhs, dtype=np.float64)
        beta[continuing] = rho_new[continuing] / rho[continuing]
        direction[:, continuing] = (
            z[:, continuing] + direction[:, continuing] * beta[continuing]
        )
        direction[:, restarting] = z[:, restarting]
        direction[:, converged] = 0.0
        rho = rho_new

    return FusedPCGResult(
        solution=x,
        iterations=tuple(int(v) for v in iteration_counts),
        converged=tuple(bool(v) for v in converged),
        residual_norms=tuple(float(v) for v in residual_norms),
        residual_history=tuple(history),
    )


def solve_dual_pcg(
    problem: QEqProblem,
    *,
    initial_auxiliary: NDArray[np.float64] | None = None,
    rtol: float = 1e-10,
    atol: float = 0.0,
    max_iterations: int | None = None,
    residual_replacement_interval: int | None = None,
    require_convergence: bool = True,
) -> QEqSolution:
    """Solve the QEq dual systems with fused PCG and enforce total charge."""

    rhs = np.column_stack(
        (-problem.electronegativity, np.ones(problem.n_atoms, dtype=np.float64))
    )
    result = fused_pcg(
        problem.hessian,
        rhs,
        initial=initial_auxiliary,
        rtol=rtol,
        atol=atol,
        max_iterations=max_iterations,
        residual_replacement_interval=residual_replacement_interval,
    )
    if require_convergence and not all(result.converged):
        raise RuntimeError(
            "fused PCG did not converge: "
            f"iterations={result.iterations}, residuals={result.residual_norms}"
        )

    auxiliary = result.solution
    denominator = float(np.sum(auxiliary[:, 1]))
    scale = np.linalg.norm(auxiliary[:, 1], ord=1)
    if abs(denominator) <= np.finfo(np.float64).eps * max(1.0, scale):
        raise np.linalg.LinAlgError("dual charge-constraint denominator is too small")
    lagrange = float(
        (np.sum(auxiliary[:, 0]) - problem.total_charge) / denominator
    )
    charges = auxiliary[:, 0] - lagrange * auxiliary[:, 1]
    return QEqSolution(
        charges=charges,
        lagrange_multiplier=lagrange,
        method="fused-two-rhs-pcg-f64",
        auxiliary=auxiliary,
        iterations=result.iterations,
        converged=result.converged,
        linear_residual_norms=result.residual_norms,
    )
