import numpy as np
import pytest

from waferqeq.direct import solve_kkt
from waferqeq.pcg import fused_pcg, solve_dual_pcg
from waferqeq.systems import alternating_chain


def test_fused_two_rhs_pcg_matches_kkt_oracle() -> None:
    problem = alternating_chain(48)
    oracle = solve_kkt(problem)
    answer = solve_dual_pcg(problem, rtol=1e-12)

    assert answer.converged == (True, True)
    np.testing.assert_allclose(answer.charges, oracle.charges, rtol=1e-10, atol=1e-11)


def test_exact_warm_start_terminates_without_iterations() -> None:
    problem = alternating_chain(24)
    first = solve_dual_pcg(problem, rtol=1e-12)
    warm = solve_dual_pcg(
        problem, initial_auxiliary=first.auxiliary, rtol=1e-12
    )
    assert warm.iterations == (0, 0)
    np.testing.assert_allclose(warm.charges, first.charges, atol=1e-12)


def test_zero_rhs_terminates_cleanly() -> None:
    matrix = np.diag([2.0, 3.0, 4.0])
    result = fused_pcg(matrix, np.zeros((3, 2)))
    assert result.converged == (True, True)
    assert result.iterations == (0, 0)
    np.testing.assert_array_equal(result.solution, np.zeros((3, 2)))


def test_rhs_columns_have_independent_convergence_masks() -> None:
    matrix = np.array(
        [[4.0, 1.0, 0.0], [1.0, 3.0, 0.5], [0.0, 0.5, 2.0]]
    )
    rhs = np.column_stack((np.zeros(3), np.array([1.0, -2.0, 0.5])))
    result = fused_pcg(matrix, rhs, rtol=1e-12)

    assert result.iterations[0] == 0
    assert result.iterations[1] > 0
    np.testing.assert_array_equal(result.solution[:, 0], np.zeros(3))
    np.testing.assert_allclose(
        matrix @ result.solution[:, 1], rhs[:, 1], rtol=1e-11, atol=1e-12
    )


def test_reported_residuals_match_fresh_residuals() -> None:
    problem = alternating_chain(40)
    rhs = np.column_stack((-problem.electronegativity, np.ones(problem.n_atoms)))
    result = fused_pcg(
        problem.hessian,
        rhs,
        rtol=1e-12,
        residual_replacement_interval=3,
    )
    fresh_norms = np.linalg.norm(rhs - problem.hessian @ result.solution, axis=0)
    np.testing.assert_allclose(result.residual_norms, fresh_norms, rtol=1e-10, atol=1e-14)


def test_unconverged_solver_is_not_silently_accepted() -> None:
    problem = alternating_chain(32)
    with pytest.raises(RuntimeError, match="did not converge"):
        solve_dual_pcg(problem, rtol=1e-14, max_iterations=0)


@pytest.mark.parametrize(
    "matrix,rhs,initial,message",
    [
        (np.array([[2.0, 1.0], [0.0, 2.0]]), np.ones((2, 1)), None, "symmetric"),
        (np.eye(2), np.array([[1.0], [np.nan]]), None, "finite"),
        (np.eye(2), np.ones((2, 1)), np.array([[0.0], [np.inf]]), "finite"),
    ],
)
def test_public_pcg_rejects_invalid_numerical_inputs(
    matrix: np.ndarray,
    rhs: np.ndarray,
    initial: np.ndarray | None,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        fused_pcg(matrix, rhs, initial=initial)
