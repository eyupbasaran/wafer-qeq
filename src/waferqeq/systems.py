"""Deterministic, generated QEq-shaped numerical benchmarks."""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
from numpy.typing import NDArray

from .problem import QEqProblem


def smooth_cutoff(
    distances: NDArray[np.float64], *, switch_on: float, cutoff: float
) -> NDArray[np.float64]:
    if not 0.0 <= switch_on < cutoff:
        raise ValueError("require 0 <= switch_on < cutoff")
    r = np.asarray(distances, dtype=np.float64)
    values = np.ones_like(r)
    values[r >= cutoff] = 0.0
    transition = (r > switch_on) & (r < cutoff)
    x = (r[transition] - switch_on) / (cutoff - switch_on)
    values[transition] = 1.0 - 10.0 * x**3 + 15.0 * x**4 - 6.0 * x**5
    return values


def hessian_from_positions(
    positions: NDArray[np.float64],
    hardness: NDArray[np.float64],
    *,
    interaction_scale: float = 1.0,
    shielding: float = 0.75,
    switch_on: float | None = None,
    cutoff: float | None = None,
    dominance_margin: float = 0.5,
    enforce_diagonal_dominance: bool = True,
) -> NDArray[np.float64]:
    """Build a deterministic SPD, QEq-shaped matrix.

    Strict diagonal dominance guarantees SPD for these generated numerical
    fixtures. This is not a production ReaxFF parameterization.
    """

    xyz = np.asarray(positions, dtype=np.float64)
    eta = np.asarray(hardness, dtype=np.float64)
    if xyz.ndim != 2 or xyz.shape[1] != 3:
        raise ValueError("positions must have shape (n_atoms, 3)")
    if (
        eta.shape != (xyz.shape[0],)
        or not np.all(np.isfinite(xyz))
        or not np.all(np.isfinite(eta))
        or np.any(eta <= 0.0)
    ):
        raise ValueError("hardness must be a positive length-n vector")
    if not np.isfinite(interaction_scale) or interaction_scale < 0.0:
        raise ValueError("interaction_scale must be finite and nonnegative")
    if (
        not np.isfinite(shielding)
        or not np.isfinite(dominance_margin)
        or shielding <= 0.0
        or dominance_margin <= 0.0
    ):
        raise ValueError("shielding and dominance_margin must be positive")
    if (switch_on is None) != (cutoff is None):
        raise ValueError("switch_on and cutoff must be provided together")

    displacement = xyz[:, None, :] - xyz[None, :, :]
    distances = np.linalg.norm(displacement, axis=2)
    interaction = interaction_scale / np.sqrt(distances**2 + shielding**2)
    np.fill_diagonal(interaction, 0.0)
    if cutoff is not None and switch_on is not None:
        interaction *= smooth_cutoff(
            distances, switch_on=switch_on, cutoff=cutoff
        )
        np.fill_diagonal(interaction, 0.0)

    hessian = interaction
    if enforce_diagonal_dominance:
        diagonal = eta + dominance_margin + np.sum(np.abs(interaction), axis=1)
    else:
        diagonal = eta
    hessian[np.diag_indices_from(hessian)] = diagonal
    return hessian


def diatomic_exact() -> QEqProblem:
    return QEqProblem(
        hessian=np.array([[10.0, 2.0], [2.0, 12.0]], dtype=np.float64),
        electronegativity=np.array([4.0, 8.0], dtype=np.float64),
        total_charge=0.0,
        positions=np.array([[0.0, 0.0, 0.0], [1.25, 0.0, 0.0]]),
        label="diatomic-exact",
    )


def identical_atoms(n_atoms: int = 8, total_charge: float = 1.0) -> QEqProblem:
    if n_atoms < 1:
        raise ValueError("n_atoms must be positive")
    hessian = 3.0 * np.eye(n_atoms) + 0.25 * np.ones((n_atoms, n_atoms))
    positions = np.column_stack(
        (np.arange(n_atoms, dtype=np.float64), np.zeros((n_atoms, 2)))
    )
    return QEqProblem(
        hessian=hessian,
        electronegativity=np.full(n_atoms, 5.0),
        total_charge=total_charge,
        positions=positions,
        label=f"identical-{n_atoms}",
    )


def alternating_chain(
    n_atoms: int = 32,
    *,
    frame: int = 0,
    amplitude: float = 0.03,
    total_charge: float = 0.0,
) -> QEqProblem:
    if n_atoms < 2:
        raise ValueError("n_atoms must be at least two")
    index = np.arange(n_atoms, dtype=np.float64)
    phase = 0.25 * frame
    positions = np.column_stack(
        (
            1.45 * index,
            amplitude * np.sin(0.37 * index + phase),
            amplitude * np.cos(0.23 * index - phase),
        )
    )
    species = np.arange(n_atoms) % 2
    chi = np.where(species == 0, 4.2, 7.6).astype(np.float64)
    hardness = np.where(species == 0, 8.0, 10.5).astype(np.float64)
    hessian = hessian_from_positions(
        positions,
        hardness,
        interaction_scale=1.25,
        shielding=0.7,
        switch_on=3.0,
        cutoff=5.0,
    )
    return QEqProblem(
        hessian=hessian,
        electronegativity=chi,
        total_charge=total_charge,
        positions=positions,
        label=f"alternating-chain-{n_atoms}-frame-{frame}",
    )


def smooth_trajectory(
    n_atoms: int = 32, frames: int = 8, *, total_charge: float = 0.0
) -> Iterator[QEqProblem]:
    if frames < 1:
        raise ValueError("frames must be positive")
    for frame in range(frames):
        yield alternating_chain(
            n_atoms=n_atoms, frame=frame, total_charge=total_charge
        )


def fixed_hardness_chain(n_atoms: int = 32, *, frame: int = 0) -> QEqProblem:
    """A distance-derived fixture whose diagonal hardness stays fixed."""

    index = np.arange(n_atoms, dtype=np.float64)
    positions = np.column_stack(
        (
            1.5 * index,
            0.02 * np.sin(0.31 * index + 0.2 * frame),
            0.02 * np.cos(0.19 * index - 0.2 * frame),
        )
    )
    species = np.arange(n_atoms) % 2
    chi = np.where(species == 0, 4.2, 7.6).astype(np.float64)
    hardness = np.where(species == 0, 14.0, 16.0).astype(np.float64)
    hessian = hessian_from_positions(
        positions,
        hardness,
        interaction_scale=0.75,
        shielding=0.8,
        switch_on=3.0,
        cutoff=5.0,
        enforce_diagonal_dominance=False,
    )
    return QEqProblem(
        hessian=hessian,
        electronegativity=chi,
        positions=positions,
        label=f"fixed-hardness-chain-{n_atoms}-frame-{frame}",
    )


def spectral_stress(
    n_atoms: int = 24,
    *,
    condition_number: float = 1e4,
    seed: int = 20260718,
) -> QEqProblem:
    """Generate a deterministic nonchemical SPD conditioning stress case."""

    if n_atoms < 2:
        raise ValueError("n_atoms must be at least two")
    if not np.isfinite(condition_number) or condition_number < 1.0:
        raise ValueError("condition_number must be finite and at least one")
    rng = np.random.default_rng(seed)
    orthogonal, _ = np.linalg.qr(rng.normal(size=(n_atoms, n_atoms)))
    eigenvalues = np.geomspace(1.0, condition_number, num=n_atoms)
    hessian = (orthogonal * eigenvalues) @ orthogonal.T
    hessian = 0.5 * (hessian + hessian.T)
    chi = rng.normal(size=n_atoms)
    return QEqProblem(
        hessian=hessian,
        electronegativity=chi,
        label=f"spectral-stress-kappa-{condition_number:.0e}",
    )
