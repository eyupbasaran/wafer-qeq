"""Independent dense KKT oracle and direct two-RHS cross-check."""

from __future__ import annotations

import numpy as np

from .problem import QEqProblem
from .solution import QEqSolution


def solve_kkt(problem: QEqProblem) -> QEqSolution:
    """Solve the full constrained KKT system in FP64.

    This is the independent correctness oracle. It does not use the dual
    two-RHS construction intended for the WSE implementation.
    """

    n = problem.n_atoms
    kkt = np.empty((n + 1, n + 1), dtype=np.float64)
    kkt[:n, :n] = problem.hessian
    kkt[:n, n] = 1.0
    kkt[n, :n] = 1.0
    kkt[n, n] = 0.0
    rhs = np.concatenate((-problem.electronegativity, [problem.total_charge]))
    answer = np.linalg.solve(kkt, rhs)
    return QEqSolution(
        charges=answer[:n],
        lagrange_multiplier=answer[n],
        method="dense-kkt-f64",
    )


def solve_dual_direct(problem: QEqProblem) -> QEqSolution:
    """Solve both unconstrained systems directly and enforce total charge."""

    rhs = np.column_stack(
        (-problem.electronegativity, np.ones(problem.n_atoms, dtype=np.float64))
    )
    auxiliary = np.linalg.solve(problem.hessian, rhs)
    linear_residuals = np.linalg.norm(
        rhs - problem.hessian @ auxiliary, axis=0
    )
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
        method="dual-direct-f64",
        auxiliary=auxiliary,
        iterations=(1, 1),
        converged=(True, True),
        linear_residual_norms=tuple(float(value) for value in linear_residuals),
    )
