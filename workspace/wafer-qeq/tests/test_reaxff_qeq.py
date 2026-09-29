from __future__ import annotations

import numpy as np
import pytest

from waferqeq.reaxff_qeq import (
    COULOMB_EV_ANGSTROM,
    ReaxFFQEqParameters,
    evaluate_taper,
    read_lammps_qeq_parameters,
    reconstruct_reaxff_qeq_problem,
    taper_coefficients,
)


def parameters() -> ReaxFFQEqParameters:
    return ReaxFFQEqParameters(
        chi=np.array([np.nan, 5.32, 5.8678]),
        eta=np.array([np.nan, 14.8732, 14.0]),
        gamma=np.array([np.nan, 1.0206, 0.9]),
    )


def test_read_lammps_qeq_parameters_preserves_hardness(tmp_path) -> None:
    path = tmp_path / "param.qeq"
    path.write_text(
        "# H and C\n1 5.3200 14.8732 1.0206\n2 5.8678 14.0000 0.9000\n",
        encoding="utf-8",
    )
    result = read_lammps_qeq_parameters(path)
    np.testing.assert_array_equal(result.eta[1:], [14.8732, 14.0])
    assert result.n_types == 2


def test_taper_matches_endpoint_contract() -> None:
    coefficients = taper_coefficients(0.0, 10.0)
    np.testing.assert_allclose(evaluate_taper(0.0, coefficients), 1.0)
    np.testing.assert_allclose(evaluate_taper(10.0, coefficients), 0.0, atol=1e-14)
    values = evaluate_taper(np.array([0.0, 2.5, 5.0, 7.5, 10.0]), coefficients)
    assert isinstance(values, np.ndarray)
    assert np.all(np.diff(values) <= 0.0)


def test_reconstructed_diatomic_matches_lammps_formula() -> None:
    distance = 1.5
    result = reconstruct_reaxff_qeq_problem(
        np.array([[0.0, 0.0, 0.0], [distance, 0.0, 0.0]]),
        np.array([1, 2], dtype=np.int32),
        parameters(),
    )
    shielding = (1.0206 * 0.9) ** -1.5
    expected = (
        evaluate_taper(distance, taper_coefficients(0.0, 10.0))
        * COULOMB_EV_ANGSTROM
        / (distance**3 + shielding) ** (1.0 / 3.0)
    )
    np.testing.assert_allclose(result.hessian[0, 1], expected, rtol=1e-14)
    np.testing.assert_array_equal(np.diag(result.hessian), [14.8732, 14.0])
    np.testing.assert_array_equal(result.electronegativity, [5.32, 5.8678])


def test_periodic_minimum_image_matches_nearby_pair() -> None:
    direct = reconstruct_reaxff_qeq_problem(
        np.array([[0.0, 0.0, 0.0], [0.5, 0.0, 0.0]]),
        np.array([1, 1]),
        parameters(),
    )
    periodic = reconstruct_reaxff_qeq_problem(
        np.array([[0.25, 0.0, 0.0], [24.75, 0.0, 0.0]]),
        np.array([1, 1]),
        parameters(),
        cell=np.diag([25.0, 25.0, 25.0]),
        pbc=np.array([True, True, True]),
    )
    np.testing.assert_allclose(periodic.hessian, direct.hessian)


def test_reconstruction_rejects_invalid_types_and_duplicate_positions() -> None:
    with pytest.raises(ValueError, match="outside"):
        reconstruct_reaxff_qeq_problem(
            np.zeros((2, 3)), np.array([1, 3]), parameters()
        )
    with pytest.raises(ValueError, match="same position"):
        reconstruct_reaxff_qeq_problem(
            np.zeros((2, 3)), np.array([1, 2]), parameters()
        )
