import numpy as np
import pytest

from waferqeq.problem import QEqProblem


def test_rejects_nonsymmetric_hessian() -> None:
    with pytest.raises(ValueError, match="symmetric"):
        QEqProblem(np.array([[2.0, 1.0], [0.0, 2.0]]), np.ones(2))


def test_rejects_non_positive_definite_hessian() -> None:
    with pytest.raises(ValueError, match="positive definite"):
        QEqProblem(np.array([[1.0, 2.0], [2.0, 1.0]]), np.ones(2))


def test_rejects_nonfinite_input() -> None:
    with pytest.raises(ValueError, match="finite"):
        QEqProblem(np.eye(2), np.array([1.0, np.nan]))

