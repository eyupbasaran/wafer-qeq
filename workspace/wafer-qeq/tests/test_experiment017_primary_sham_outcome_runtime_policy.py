from __future__ import annotations

import os

import pytest
import scipy
import scipy.optimize

from tools import run_experiment017_primary_sham_outcomes as runner


def _pin_process_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in runner.REQUIRED_PROCESS_ENVIRONMENT.items():
        monkeypatch.setenv(name, value)


def test_execution_policy_is_exactly_pinned() -> None:
    policy = runner._validate_execution_policy()
    assert policy["resume_policy"]["exact_cell_is_always_reexecuted"] is True
    assert (
        policy["resume_policy"][
            "fresh_and_preexisting_canonical_bytes_must_match"
        ]
        is True
    )


def test_controlled_milp_injects_exact_highs_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, object]] = []

    def fake_milp(*_args: object, **kwargs: object) -> object:
        calls.append(dict(kwargs["options"]))
        return object()

    monkeypatch.setattr(scipy.optimize, "milp", fake_milp)
    with runner._deterministic_scipy_milp():
        scipy.optimize.milp(options={"presolve": True})
    assert calls == [
        {
            "parallel": "off",
            "presolve": True,
            "random_seed": 0,
            "threads": 1,
        }
    ]
    assert scipy.optimize.milp is fake_milp

    with runner._deterministic_scipy_milp():
        with pytest.raises(
            runner.PrimaryShamOutcomeError,
            match="conflicting deterministic HiGHS controls",
        ):
            scipy.optimize.milp(options={"threads": 2})


def test_runtime_environment_fails_closed_on_unknown_highs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _pin_process_environment(monkeypatch)
    monkeypatch.setattr(
        runner,
        "_solver_versions",
        lambda: (scipy.__version__, "unknown"),
    )
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="HiGHS version must resolve exactly",
    ):
        runner.runtime_environment_record()


def test_runtime_boundary_detects_process_environment_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _pin_process_environment(monkeypatch)
    expected = runner.runtime_environment_record()
    monkeypatch.setattr(
        runner,
        "_assert_source_snapshot_unchanged",
        lambda _snapshot: None,
    )
    monkeypatch.setenv("OMP_NUM_THREADS", "2")
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="deterministic process environment is not pinned",
    ):
        runner._assert_execution_context_unchanged({}, expected)


def test_only_explicit_domain_failures_become_cell_failures() -> None:
    retained = runner._retained_stage_failure(
        runner.A2JointOptimizationError("deterministic"),
        "joint-optimizer",
    )
    assert retained["exception_type"].endswith(".A2JointOptimizationError")

    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="campaign-fatal infrastructure failure",
    ):
        runner._retained_stage_failure(
            OSError("disk unavailable"),
            "joint-optimizer",
        )
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="campaign-fatal ambiguous failure",
    ):
        runner._retained_stage_failure(
            TypeError("unexpected implementation error"),
            "joint-optimizer",
        )


def test_required_environment_names_are_non_identifying() -> None:
    assert "HOSTNAME" not in runner.REQUIRED_PROCESS_ENVIRONMENT
    assert "COMPUTERNAME" not in runner.REQUIRED_PROCESS_ENVIRONMENT
    assert os.environ is not None
