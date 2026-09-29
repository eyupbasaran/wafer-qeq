"""Validated QEq problem definition."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class QEqProblem:
    """A convex charge-equilibration problem.

    The MVP deliberately requires a symmetric positive-definite Hessian. This
    is stricter than convexity only on the charge-conserving subspace, but it
    makes PCG and the two-RHS formulation unambiguous.
    """

    hessian: FloatArray
    electronegativity: FloatArray
    total_charge: float = 0.0
    positions: FloatArray | None = None
    label: str = "unnamed"

    def __post_init__(self) -> None:
        hessian = np.array(self.hessian, dtype=np.float64, copy=True)
        chi = np.array(self.electronegativity, dtype=np.float64, copy=True)

        if hessian.ndim != 2 or hessian.shape[0] != hessian.shape[1]:
            raise ValueError("hessian must be a square matrix")
        if chi.ndim != 1 or chi.shape[0] != hessian.shape[0]:
            raise ValueError("electronegativity must have one value per atom")
        if hessian.shape[0] == 0:
            raise ValueError("a QEq problem must contain at least one atom")
        if not np.all(np.isfinite(hessian)) or not np.all(np.isfinite(chi)):
            raise ValueError("hessian and electronegativity must be finite")
        if not np.isfinite(self.total_charge):
            raise ValueError("total_charge must be finite")
        if not np.allclose(hessian, hessian.T, rtol=1e-12, atol=1e-12):
            raise ValueError("hessian must be symmetric")

        try:
            np.linalg.cholesky(hessian)
        except np.linalg.LinAlgError as exc:
            raise ValueError("hessian must be positive definite for the MVP") from exc

        positions: FloatArray | None = None
        if self.positions is not None:
            positions = np.array(self.positions, dtype=np.float64, copy=True)
            if positions.shape != (hessian.shape[0], 3):
                raise ValueError("positions must have shape (n_atoms, 3)")
            if not np.all(np.isfinite(positions)):
                raise ValueError("positions must be finite")
            positions.flags.writeable = False

        hessian.flags.writeable = False
        chi.flags.writeable = False
        object.__setattr__(self, "hessian", hessian)
        object.__setattr__(self, "electronegativity", chi)
        object.__setattr__(self, "positions", positions)
        object.__setattr__(self, "total_charge", float(self.total_charge))

    @property
    def n_atoms(self) -> int:
        return self.hessian.shape[0]

