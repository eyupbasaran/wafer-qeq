"""Shared QEq solution container."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True, slots=True)
class QEqSolution:
    charges: NDArray[np.float64]
    lagrange_multiplier: float
    method: str
    auxiliary: NDArray[np.float64] | None = None
    iterations: tuple[int, ...] | None = None
    converged: tuple[bool, ...] | None = None
    linear_residual_norms: tuple[float, ...] | None = None

    def __post_init__(self) -> None:
        charges = np.array(self.charges, dtype=np.float64, copy=True)
        if charges.ndim != 1 or not np.all(np.isfinite(charges)):
            raise ValueError("charges must be a finite one-dimensional array")
        charges.flags.writeable = False
        object.__setattr__(self, "charges", charges)
        lagrange_multiplier = float(self.lagrange_multiplier)
        if not np.isfinite(lagrange_multiplier):
            raise ValueError("lagrange_multiplier must be finite")
        object.__setattr__(self, "lagrange_multiplier", lagrange_multiplier)

        if self.auxiliary is not None:
            auxiliary = np.array(self.auxiliary, dtype=np.float64, copy=True)
            if auxiliary.shape != (charges.size, 2):
                raise ValueError("auxiliary must have shape (n_atoms, 2)")
            if not np.all(np.isfinite(auxiliary)):
                raise ValueError("auxiliary values must be finite")
            auxiliary.flags.writeable = False
            object.__setattr__(self, "auxiliary", auxiliary)

        if self.linear_residual_norms is not None:
            residuals = tuple(float(value) for value in self.linear_residual_norms)
            if not all(np.isfinite(value) and value >= 0.0 for value in residuals):
                raise ValueError("linear residual norms must be finite and nonnegative")
            object.__setattr__(self, "linear_residual_norms", residuals)
