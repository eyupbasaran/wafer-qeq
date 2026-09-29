import numpy as np

from waferqeq.direct import solve_kkt
from waferqeq.observables import evaluate_solution
from waferqeq.problem import QEqProblem
from waferqeq.systems import alternating_chain


def test_atom_permutation_permutes_charges_and_preserves_energy() -> None:
    problem = alternating_chain(18)
    original = solve_kkt(problem)
    permutation = np.array([5, 1, 17, 3, 12, 8, 0, 9, 2, 16, 4, 11, 7, 6, 10, 15, 13, 14])
    permuted_problem = QEqProblem(
        hessian=problem.hessian[np.ix_(permutation, permutation)],
        electronegativity=problem.electronegativity[permutation],
        total_charge=problem.total_charge,
        positions=problem.positions[permutation] if problem.positions is not None else None,
        label="permuted",
    )
    permuted = solve_kkt(permuted_problem)

    np.testing.assert_allclose(permuted.charges, original.charges[permutation], atol=1e-12)
    np.testing.assert_allclose(
        evaluate_solution(permuted_problem, permuted).energy,
        evaluate_solution(problem, original).energy,
        atol=1e-12,
    )


def test_uniform_electronegativity_shift_leaves_charges_unchanged() -> None:
    problem = alternating_chain(20)
    original = solve_kkt(problem)
    shift = 2.75
    shifted_problem = QEqProblem(
        hessian=problem.hessian,
        electronegativity=problem.electronegativity + shift,
        total_charge=problem.total_charge,
        positions=problem.positions,
        label="chi-shifted",
    )
    shifted = solve_kkt(shifted_problem)

    np.testing.assert_allclose(shifted.charges, original.charges, atol=1e-12)
    np.testing.assert_allclose(
        shifted.lagrange_multiplier,
        original.lagrange_multiplier - shift,
        atol=1e-12,
    )


def test_optimum_beats_charge_conserving_perturbations() -> None:
    problem = alternating_chain(16)
    optimum = solve_kkt(problem)
    optimum_energy = evaluate_solution(problem, optimum).energy
    rng = np.random.default_rng(20260718)

    for _ in range(20):
        perturbation = rng.normal(scale=1e-2, size=problem.n_atoms)
        perturbation -= np.mean(perturbation)
        trial = optimum.charges + perturbation
        trial_energy = float(
            problem.electronegativity @ trial
            + 0.5 * trial @ problem.hessian @ trial
        )
        assert trial_energy >= optimum_energy - 1e-13

