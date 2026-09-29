import numpy as np

from waferqeq.direct import solve_kkt
from waferqeq.observables import compare_to_oracle, evaluate_solution
from waferqeq.pcg import solve_dual_pcg
from waferqeq.problem import QEqProblem
from waferqeq.systems import (
    alternating_chain,
    fixed_hardness_chain,
    hessian_from_positions,
    smooth_cutoff,
    smooth_trajectory,
    spectral_stress,
)
from waferqeq.trajectory import PREDICTOR_CODES, predict_auxiliary


def test_energy_gradient_and_feasible_directional_derivative() -> None:
    problem = fixed_hardness_chain(16)
    answer = solve_kkt(problem)
    rng = np.random.default_rng(7)
    direction = rng.normal(size=problem.n_atoms)
    direction -= np.mean(direction)
    direction /= np.linalg.norm(direction)
    epsilon = 1e-6

    def energy(charges: np.ndarray) -> float:
        return float(
            problem.electronegativity @ charges
            + 0.5 * charges @ problem.hessian @ charges
        )

    finite_difference = (
        energy(answer.charges + epsilon * direction)
        - energy(answer.charges - epsilon * direction)
    ) / (2.0 * epsilon)
    analytic = float(
        direction @ (problem.electronegativity + problem.hessian @ answer.charges)
    )
    np.testing.assert_allclose(finite_difference, analytic, atol=1e-9)
    assert abs(analytic) < 1e-12


def test_distance_hessian_is_rigid_motion_invariant() -> None:
    rng = np.random.default_rng(11)
    positions = rng.normal(size=(12, 3))
    hardness = np.linspace(12.0, 15.0, num=12)
    rotation, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    moved = positions @ rotation.T + np.array([3.0, -4.0, 2.0])

    original = hessian_from_positions(
        positions,
        hardness,
        interaction_scale=0.5,
        shielding=0.8,
        enforce_diagonal_dominance=False,
    )
    transformed = hessian_from_positions(
        moved,
        hardness,
        interaction_scale=0.5,
        shielding=0.8,
        enforce_diagonal_dominance=False,
    )
    np.testing.assert_allclose(original, transformed, rtol=1e-13, atol=1e-13)


def test_positive_scaling_leaves_charges_unchanged() -> None:
    problem = fixed_hardness_chain(20)
    original = solve_kkt(problem)
    scale = 3.25
    scaled_problem = QEqProblem(
        hessian=scale * problem.hessian,
        electronegativity=scale * problem.electronegativity,
        total_charge=problem.total_charge,
        positions=problem.positions,
        label="scaled",
    )
    scaled = solve_kkt(scaled_problem)
    np.testing.assert_allclose(scaled.charges, original.charges, atol=1e-12)
    np.testing.assert_allclose(
        scaled.lagrange_multiplier,
        scale * original.lagrange_multiplier,
        atol=1e-12,
    )


def test_cutoff_endpoints_and_generated_matrix_properties() -> None:
    values = smooth_cutoff(
        np.array([0.0, 3.0, 4.0, 5.0, 6.0]), switch_on=3.0, cutoff=5.0
    )
    np.testing.assert_allclose(values[[0, 1]], 1.0)
    assert 0.0 < values[2] < 1.0
    np.testing.assert_allclose(values[[3, 4]], 0.0)

    problem = fixed_hardness_chain(32)
    np.testing.assert_allclose(problem.hessian, problem.hessian.T, atol=1e-14)
    assert np.min(np.linalg.eigvalsh(problem.hessian)) > 0.0


def test_spectral_stress_has_requested_conditioning_and_small_backward_error() -> None:
    for requested in (1e2, 1e4, 1e6):
        problem = spectral_stress(20, condition_number=requested)
        measured = np.linalg.cond(problem.hessian)
        np.testing.assert_allclose(measured, requested, rtol=1e-9)
        answer = solve_dual_pcg(
            problem,
            rtol=1e-9,
            max_iterations=1000,
            residual_replacement_interval=20,
            require_convergence=requested < 1e6,
        )
        assert evaluate_solution(problem, answer).scaled_kkt_backward_error < 1e-8
        if requested < 1e6:
            assert answer.converged == (True, True)
        else:
            # The unpreconditioned spectral extreme is a deliberate failure
            # case: it must remain explicitly marked unconverged.
            assert answer.converged == (False, False)


def test_oracle_comparison_reports_full_metric_set() -> None:
    problem = alternating_chain(16)
    oracle = solve_kkt(problem)
    candidate = solve_dual_pcg(problem, rtol=1e-11)
    comparison = compare_to_oracle(problem, candidate, oracle)

    assert comparison.charge_max_error >= 0.0
    assert comparison.charge_rmse >= 0.0
    assert comparison.energy_abs_error >= 0.0
    assert comparison.energy_per_atom_abs_error >= 0.0
    assert comparison.dipole_error_norm is not None
    assert comparison.condition_number >= 1.0


def test_previous_frame_warm_start_reduces_trajectory_iterations() -> None:
    cold_total = 0
    warm_total = 0
    previous = None
    for problem in smooth_trajectory(32, 8):
        cold = solve_dual_pcg(problem, rtol=1e-10)
        warm = solve_dual_pcg(
            problem, initial_auxiliary=previous, rtol=1e-10
        )
        cold_total += max(cold.iterations or (0,))
        warm_total += max(warm.iterations or (0,))
        np.testing.assert_allclose(warm.charges, solve_kkt(problem).charges, atol=1e-10)
        previous = warm.auxiliary

    assert warm_total < cold_total


def test_trajectory_predictor_reference_semantics() -> None:
    first = np.arange(8, dtype=np.float32).reshape(4, 2)
    second = first + np.float32(0.25)

    np.testing.assert_array_equal(
        predict_auxiliary("cold", [first, second], shape=(4, 2)),
        np.zeros((4, 2), dtype=np.float32),
    )
    np.testing.assert_array_equal(
        predict_auxiliary("previous", [first, second], shape=(4, 2)), second
    )
    np.testing.assert_array_equal(
        predict_auxiliary("extrapolated", [first], shape=(4, 2)), first
    )
    np.testing.assert_array_equal(
        predict_auxiliary("extrapolated", [first, second], shape=(4, 2)),
        np.float32(2.0) * second - first,
    )
    assert PREDICTOR_CODES == {"cold": 0, "previous": 1, "extrapolated": 2}
