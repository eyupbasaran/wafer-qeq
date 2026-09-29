"""Independent reconstruction of the LAMMPS ``fix qeq/reaxff`` operator."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from .problem import QEqProblem

# This is the exact constant used by LAMMPS fix_qeq_reaxff.cpp. Despite the
# historical source-code name, its role here is the shielded Coulomb factor in
# eV Angstrom / e^2.
COULOMB_EV_ANGSTROM = 14.4


@dataclass(frozen=True, slots=True)
class ReaxFFQEqParameters:
    """LAMMPS atom-type QEq parameters, indexed by positive type ID."""

    chi: NDArray[np.float64]
    eta: NDArray[np.float64]
    gamma: NDArray[np.float64]

    def __post_init__(self) -> None:
        arrays = [np.array(value, dtype=np.float64, copy=True) for value in (
            self.chi,
            self.eta,
            self.gamma,
        )]
        if any(array.ndim != 1 for array in arrays):
            raise ValueError("QEq parameter arrays must be one-dimensional")
        if len({array.shape for array in arrays}) != 1 or arrays[0].size < 2:
            raise ValueError("QEq parameter arrays must share length and include a type")
        for array in arrays:
            if not np.all(np.isfinite(array[1:])):
                raise ValueError("QEq parameters for positive type IDs must be finite")
            array.flags.writeable = False
        if np.any(arrays[1][1:] <= 0.0) or np.any(arrays[2][1:] <= 0.0):
            raise ValueError("eta and gamma must be positive")
        object.__setattr__(self, "chi", arrays[0])
        object.__setattr__(self, "eta", arrays[1])
        object.__setattr__(self, "gamma", arrays[2])

    @property
    def n_types(self) -> int:
        return self.chi.size - 1


def read_lammps_qeq_parameters(path: str | Path) -> ReaxFFQEqParameters:
    """Read ``itype chi eta gamma`` parameters accepted by LAMMPS.

    LAMMPS parameter files already contain the doubled ReaxFF hardness used as
    the diagonal of H; this function intentionally applies no extra factor.
    """

    entries: dict[int, tuple[float, float, float]] = {}
    for line_number, raw_line in enumerate(
        Path(path).read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw_line.split("#", maxsplit=1)[0].strip()
        if not line:
            continue
        fields = line.split()
        if len(fields) != 4:
            raise ValueError(f"line {line_number}: expected itype chi eta gamma")
        try:
            atom_type = int(fields[0])
            values = tuple(float(value) for value in fields[1:])
        except ValueError as exc:
            raise ValueError(f"line {line_number}: invalid QEq parameter") from exc
        if atom_type < 1 or atom_type in entries:
            raise ValueError(f"line {line_number}: type IDs must be positive and unique")
        entries[atom_type] = values
    if not entries or set(entries) != set(range(1, max(entries) + 1)):
        raise ValueError("QEq parameter type IDs must be contiguous starting at one")

    n_types = max(entries)
    chi = np.full(n_types + 1, np.nan, dtype=np.float64)
    eta = np.full(n_types + 1, np.nan, dtype=np.float64)
    gamma = np.full(n_types + 1, np.nan, dtype=np.float64)
    for atom_type, values in entries.items():
        chi[atom_type], eta[atom_type], gamma[atom_type] = values
    return ReaxFFQEqParameters(chi=chi, eta=eta, gamma=gamma)


def taper_coefficients(cutlo: float, cuthi: float) -> NDArray[np.float64]:
    """Return the eighth-order-array coefficients used by LAMMPS QEq."""

    if (
        not np.isfinite(cutlo)
        or not np.isfinite(cuthi)
        or cutlo < 0.0
        or cuthi <= cutlo
    ):
        raise ValueError("require finite 0 <= cutlo < cuthi")
    a = float(cutlo)
    b = float(cuthi)
    a2, a3 = a * a, a * a * a
    b2, b3 = b * b, b * b * b
    d7 = (b - a) ** 7
    return np.array(
        [
            (-35.0 * a3 * b2 * b2 + 21.0 * a2 * b3 * b2 - 7.0 * a * b3 * b3 + b3 * b3 * b) / d7,
            140.0 * a3 * b3 / d7,
            -210.0 * (a3 * b2 + a2 * b3) / d7,
            140.0 * (a3 * b + 3.0 * a2 * b2 + a * b3) / d7,
            -35.0 * (a3 + 9.0 * a2 * b + 9.0 * a * b2 + b3) / d7,
            84.0 * (a2 + 3.0 * a * b + b2) / d7,
            -70.0 * (a + b) / d7,
            20.0 / d7,
        ],
        dtype=np.float64,
    )


def evaluate_taper(
    distance: float | NDArray[np.float64], coefficients: NDArray[np.float64]
) -> float | NDArray[np.float64]:
    """Evaluate the LAMMPS Horner polynomial without changing its ordering."""

    r = np.asarray(distance, dtype=np.float64)
    tap = np.asarray(coefficients, dtype=np.float64)
    if tap.shape != (8,) or not np.all(np.isfinite(tap)):
        raise ValueError("coefficients must be a finite length-eight vector")
    result = np.full_like(r, tap[7])
    for index in range(6, -1, -1):
        result = result * r + tap[index]
    if r.ndim == 0:
        return float(result)
    return result


def _minimum_image_displacements(
    displacement: NDArray[np.float64],
    cell: NDArray[np.float64] | None,
    pbc: NDArray[np.bool_] | None,
) -> NDArray[np.float64]:
    if cell is None and pbc is None:
        return displacement
    if cell is None or pbc is None:
        raise ValueError("cell and pbc must be provided together")
    lattice = np.asarray(cell, dtype=np.float64)
    periodic = np.asarray(pbc, dtype=np.bool_)
    if lattice.shape != (3, 3) or periodic.shape != (3,):
        raise ValueError("cell must be 3x3 and pbc must have length three")
    if not np.all(np.isfinite(lattice)) or abs(np.linalg.det(lattice)) <= 1e-12:
        raise ValueError("cell must be finite and nonsingular")
    fractional = displacement @ np.linalg.inv(lattice)
    fractional[..., periodic] -= np.rint(fractional[..., periodic])
    return fractional @ lattice


def reconstruct_reaxff_qeq_problem(
    positions: NDArray[np.float64],
    atom_types: NDArray[np.integer],
    parameters: ReaxFFQEqParameters,
    *,
    cutlo: float = 0.0,
    cuthi: float = 10.0,
    total_charge: float = 0.0,
    cell: NDArray[np.float64] | None = None,
    pbc: NDArray[np.bool_] | None = None,
    label: str = "lammps-reaxff-qeq",
) -> QEqProblem:
    """Reconstruct dense H and chi from a LAMMPS ReaxFF/QEq snapshot."""

    xyz = np.asarray(positions, dtype=np.float64)
    types = np.asarray(atom_types)
    if xyz.ndim != 2 or xyz.shape[1] != 3 or not np.all(np.isfinite(xyz)):
        raise ValueError("positions must be a finite array with shape (N, 3)")
    if types.shape != (xyz.shape[0],) or not np.issubdtype(types.dtype, np.integer):
        raise ValueError("atom_types must be an integer length-N vector")
    types = types.astype(np.int64, copy=False)
    if np.any(types < 1) or np.any(types > parameters.n_types):
        raise ValueError("atom type is outside the QEq parameter table")

    coefficients = taper_coefficients(cutlo, cuthi)
    n_atoms = xyz.shape[0]
    hessian = np.zeros((n_atoms, n_atoms), dtype=np.float64)
    hessian[np.diag_indices(n_atoms)] = parameters.eta[types]
    displacement = xyz[None, :, :] - xyz[:, None, :]
    displacement = _minimum_image_displacements(displacement, cell, pbc)
    distances = np.linalg.norm(displacement, axis=2)
    for i in range(n_atoms):
        for j in range(i + 1, n_atoms):
            distance = float(distances[i, j])
            if distance <= 1e-12:
                raise ValueError("distinct atoms occupy the same position")
            if distance <= cuthi:
                shielding = (parameters.gamma[types[i]] * parameters.gamma[types[j]]) ** -1.5
                denominator = (distance**3 + shielding) ** (1.0 / 3.0)
                value = (
                    float(evaluate_taper(distance, coefficients))
                    * COULOMB_EV_ANGSTROM
                    / denominator
                )
                hessian[i, j] = value
                hessian[j, i] = value

    return QEqProblem(
        hessian=hessian,
        electronegativity=parameters.chi[types],
        total_charge=total_charge,
        positions=xyz,
        label=label,
    )
