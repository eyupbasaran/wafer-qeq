import numpy as np

from waferqeq.direct import solve_dual_direct, solve_kkt
from waferqeq.observables import evaluate_solution
from waferqeq.systems import alternating_chain, diatomic_exact, identical_atoms


def test_diatomic_matches_analytic_solution() -> None:
    problem = diatomic_exact()
    answer = solve_kkt(problem)

    np.testing.assert_allclose(answer.charges, [2.0 / 9.0, -2.0 / 9.0])
    np.testing.assert_allclose(answer.lagrange_multiplier, -52.0 / 9.0)
    np.testing.assert_allclose(evaluate_solution(problem, answer).energy, -4.0 / 9.0)


def test_dual_direct_matches_independent_kkt_oracle() -> None:
    problem = alternating_chain(24)
    kkt = solve_kkt(problem)
    dual = solve_dual_direct(problem)

    np.testing.assert_allclose(dual.charges, kkt.charges, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(
        dual.lagrange_multiplier, kkt.lagrange_multiplier, rtol=1e-12, atol=1e-12
    )
    assert evaluate_solution(problem, dual).scaled_kkt_backward_error < 1e-14


def test_identical_atoms_share_nonzero_charge_equally() -> None:
    problem = identical_atoms(9, total_charge=1.5)
    answer = solve_kkt(problem)
    np.testing.assert_allclose(answer.charges, np.full(9, 1.5 / 9.0), atol=1e-13)

