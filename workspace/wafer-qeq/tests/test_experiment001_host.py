from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "001_single_pe_dual_rhs"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_experiment001_sources_and_cases_validate() -> None:
    validator = load_module("experiment001_validate", EXPERIMENT / "validate_setup.py")
    validator.validate_sources()
    assert validator.validate_cases() == 8


def test_experiment001_problem_factory_covers_core_cases() -> None:
    runner = load_module("experiment001_run", EXPERIMENT / "run.py")
    specifications = [
        ("diatomic", 2, 1.0),
        ("diagonal", 4, 1.0),
        ("independent-mask", 8, 1.0),
        ("identical", 9, 1.0),
        ("alternating", 16, 1.0),
        ("fixed", 16, 1.0),
        ("spectral", 16, 1e4),
    ]
    for case, n, condition in specifications:
        problem = runner.make_problem(case, n, frame=0, condition=condition)
        assert problem.n_atoms == n
        np.linalg.cholesky(problem.hessian)


def test_diagonal_device_fixture_has_known_qeq_solution() -> None:
    runner = load_module("experiment001_run_exact", EXPERIMENT / "run.py")
    problem = runner.make_problem("diagonal", 4, frame=0, condition=1.0)
    answer = runner.solve_kkt(problem)
    np.testing.assert_allclose(
        answer.charges,
        [-1.0 / 6.0, 2.0 / 3.0, -7.0 / 15.0, 7.0 / 15.0],
        atol=1e-14,
    )
    np.testing.assert_allclose(answer.lagrange_multiplier, -2.0 / 3.0, atol=1e-14)


def test_u48_timestamp_decoding_and_wrap_arithmetic() -> None:
    runner = load_module("experiment001_run_time", EXPERIMENT / "run.py")
    assert runner.u48(np.array([0x5678, 0x1234, 0x0001], dtype=np.uint32)) == 0x000112345678
    start = (1 << 48) - 5
    end = 7
    elapsed = (end - start) & ((1 << 48) - 1)
    assert elapsed == 12


def test_expected_nonconvergence_cannot_hide_breakdowns() -> None:
    runner = load_module("experiment001_run_status", EXPERIMENT / "run.py")
    assert runner.is_expected_max_iteration_failure((1, 1), 2, enabled=True)
    assert runner.is_expected_max_iteration_failure((0, 1), 2, enabled=True)
    assert not runner.is_expected_max_iteration_failure((1, 1), 2, enabled=False)
    assert not runner.is_expected_max_iteration_failure((2, 1), 2, enabled=True)
    assert not runner.is_expected_max_iteration_failure((6, 1), 2, enabled=True)
    assert not runner.is_expected_max_iteration_failure((1, 1), 3, enabled=True)


def test_nonfinite_json_diagnostics_are_standard_json_values() -> None:
    runner = load_module("experiment001_run_json", EXPERIMENT / "run.py")
    assert runner.json_float(np.nan) == "nan"
    assert runner.json_float(np.inf) == "inf"
    assert runner.json_float(-np.inf) == "-inf"
    assert runner.json_float(np.float32(1.25)) == 1.25
