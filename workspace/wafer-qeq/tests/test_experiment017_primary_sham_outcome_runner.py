"""Focused tests for the bounded Experiment017 primary-sham outcome runner."""

from __future__ import annotations

import argparse
import ast
import os
from pathlib import Path

import pytest

from tools import run_experiment017_primary_sham_outcomes as runner
from waferqeq_compiler.a2_explicit_portfolio import (
    explicit_candidate_portfolio_record,
)


ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = (
    ROOT / "tools" / "run_experiment017_primary_sham_outcomes.py"
)


@pytest.fixture(scope="module")
def sealed() -> tuple[dict[str, object], dict[str, object]]:
    envelope = runner.load_sealed_manifest()
    return envelope, runner.build_execution_plan(envelope)


def test_runner_never_imports_the_outcome_free_builder() -> None:
    tree = ast.parse(RUNNER_PATH.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.add(node.module)
    assert not any(
        "build_experiment017_primary_sham_portfolio_manifest" in name
        for name in imported
    )


def test_exact_zero_based_560_plan_and_frozen_sentinels(
    sealed: tuple[dict[str, object], dict[str, object]],
) -> None:
    _envelope, plan = sealed
    cells = plan["cells"]
    assert len(cells) == 560
    assert [cell["ordinal"] for cell in cells] == list(range(560))
    assert [cell["arm_id"] for cell in cells[:8]] == [
        "A1",
        "A2",
        "A1",
        "A2",
        "A1",
        "A2",
        "A1",
        "A2",
    ]
    assert plan["sentinel_ordinals"] == [0, 1, 78, 79, 146, 147, 204, 205]
    assert plan["sentinel_plan_file_sha256"] == (
        runner.SENTINEL_PLAN_FILE_SHA256
    )
    assert plan["analysis_plan_file_sha256"] == (
        runner.ANALYSIS_PLAN_FILE_SHA256
    )
    assert plan["analysis_custody_file_sha256"] == (
        runner.ANALYSIS_CUSTODY_FILE_SHA256
    )
    assert plan["formal_cost_ceiling"] == {
        "certifier_fixed_tree_replay_ceiling": 179_200,
        "combined_optimizer_and_certifier_ceiling": 358_400,
        "initial_fixed_tree_reconstruction_unique_context_count": 280,
        "optimizer_fixed_tree_solve_ceiling": 179_200,
        "per_shard_initial_fixed_tree_reconstruction_ceiling": 560,
        "total_per_shard_execution_ceiling": 358_960,
    }
    for cell in (cells[0], cells[279], cells[559]):
        body = dict(cell)
        observed = body.pop("plan_cell_sha256")
        assert observed == runner.sha256_record(body)


def test_first_cell_reconstructs_exact_portfolio_options_and_initial_context(
    sealed: tuple[dict[str, object], dict[str, object]],
) -> None:
    envelope, plan = sealed
    manifest = envelope["manifest"]
    cell = plan["cells"][0]
    member, payload, resolution, arm = runner._selected_context(
        manifest,
        cell,
    )
    portfolio = runner._portfolio_from_record(
        payload["portfolio"],
        cell["portfolio_sha256"],
    )
    assert explicit_candidate_portfolio_record(portfolio) == (
        payload["portfolio"]
    )
    options = runner._options_from_record(arm, portfolio)
    assert options.max_values_per_move == 1
    assert options.max_candidate_solves == 320
    assert member["member_id"] == cell["member_id"]
    assert resolution["capacity_factor"] == 1

    registered = {
        item["member_id"]: item
        for item in runner.base.CONTRACT.REGISTRY["members"]
    }[cell["member_id"]]
    profile, solved, _objective = runner.base._solve_initial(
        registered,
        payload_words=cell["payload_words"],
        capacity_factor=cell["capacity_factor"],
    )
    assert solved.status == "optimal"
    assert solved.schedule is not None
    scope = runner.base._development_scope(solved.schedule, profile)
    assert runner.schedule_sha256(solved.schedule) == (
        cell["initial_schedule_sha256"]
    )
    assert runner.abstract_profile_sha256(profile) == (
        cell["initial_abstract_profile_sha256"]
    )
    assert scope.scope_sha256 == cell["development_scope_sha256"]


def test_selector_is_bounded_and_frozen_benchmark_uses_all_eight(
    sealed: tuple[dict[str, object], dict[str, object]],
) -> None:
    _envelope, plan = sealed
    benchmark = argparse.Namespace(
        benchmark=True,
        ordinal=None,
        start_ordinal=None,
        end_ordinal=None,
    )
    assert runner._select_ordinals(benchmark, plan) == (
        0,
        1,
        78,
        79,
        146,
        147,
        204,
        205,
    )
    with pytest.raises(runner.PrimaryShamOutcomeError):
        runner.run_ordinals(
            sealed[0],
            plan,
            tuple(range(17)),
            output_dir=ROOT,
        )


def test_no_clobber_resume_requires_exact_fresh_bytes(
    sealed: tuple[dict[str, object], dict[str, object]],
    tmp_path: Path,
) -> None:
    envelope, plan = sealed
    cell = plan["cells"][0]
    execution_closure, _snapshot = runner.snapshot_execution_sources()
    failed_outcome = {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [
            {
                "exception_message": "synthetic test failure",
                "exception_type": "builtins.RuntimeError",
                "phase": "joint-optimizer",
            }
        ],
        "final_schedule": None,
        "final_schedule_sha256": None,
        "optimizer": None,
        "stage_statuses": {
            "registered-input-reconstruction": "passed",
            "initial-fixed-tree-reconstruction": "passed",
            "joint-optimizer": "failed",
            "independent-development-certifier": "not-attempted",
            "synthetic-structural-device-lowering": "not-attempted",
            "synthetic-structural-device-verification": "not-attempted",
        },
        "status": "failed",
    }
    shard = runner._shard_envelope(
        manifest=envelope["manifest"],
        plan_sha256=plan["plan_sha256"],
        cell=cell,
        execution_closure=execution_closure,
        outcome=failed_outcome,
    )
    data = runner.canonical_json_bytes(shard) + b"\n"
    path = tmp_path / "outcome-0000.json"
    kwargs = {
        "cell": cell,
        "plan_sha256": plan["plan_sha256"],
        "execution_closure": execution_closure,
    }
    assert runner._publish_or_resume(path, data, **kwargs) == "written"
    assert runner._publish_or_resume(path, data, **kwargs) == "resumed"
    changed = data.replace(
        b"synthetic test failure",
        b"different test failure",
    )
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="freshly replayed outcome",
    ):
        runner._publish_or_resume(path, changed, **kwargs)


@pytest.mark.skipif(
    os.environ.get("WAFERQEQ_RUN_OPTIMIZER_CELL") != "1",
    reason="explicit opt-in required for a post-freeze optimizer diagnostic",
)
def test_one_full_cell_runs_certifies_and_lowers_synthetically(    sealed: tuple[dict[str, object], dict[str, object]],
) -> None:
    envelope, plan = sealed
    execution_closure, snapshot = runner.snapshot_execution_sources()
    outcome = runner._execute_cell(
        envelope["manifest"],
        plan["cells"][0],
        execution_closure,
    )
    runner._assert_source_snapshot_unchanged(snapshot)
    assert outcome["status"] == "completed"
    assert outcome["all_stages_passed"] is True
    assert set(outcome["stage_statuses"].values()) == {"passed"}
    assert outcome["failures"] == []
    assert outcome["optimizer"]["result_sha256"]
    assert outcome["certificate_record_sha256"] == runner.sha256_record(
        outcome["certificate"]
    )
    device = outcome["device_structural_lowering"]
    report = device["verification_report"]
    assert report["scope"] == runner.synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
    assert report["compiler_receipt_verified"] is False
    assert report["image_binding_verified"] is False
    assert report["simulator_launch_eligible"] is False
    assert runner.CLAIM_BOUNDARY["evidence_eligible"] is False


def test_registered_input_integrity_failure_is_campaign_fatal(
    sealed: tuple[dict[str, object], dict[str, object]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    envelope, plan = sealed
    execution_closure, _snapshot = runner.snapshot_execution_sources()

    def fail_portfolio(*_args: object, **_kwargs: object) -> object:
        raise runner.PrimaryShamOutcomeError("forced input mismatch")

    monkeypatch.setattr(runner, "_portfolio_from_record", fail_portfolio)
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="campaign-fatal integrity/reconstruction",
    ):
        runner._execute_cell(
            envelope["manifest"],
            plan["cells"][0],
            execution_closure,
        )

def test_runtime_environment_fingerprint_detects_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = runner.runtime_environment_record()
    assert "hostname" not in first
    assert "timestamp" not in first
    assert first["scipy_solver_api"] == "scipy.optimize.milp"
    monkeypatch.setattr(runner.platform, "machine", lambda: "drifted-machine")
    second = runner.runtime_environment_record()
    assert second["environment_sha256"] != first["environment_sha256"]


def test_resume_requires_fresh_exact_cell_replay(
    sealed: tuple[dict[str, object], dict[str, object]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    envelope, plan = sealed
    call_count = 0
    failure_message = "synthetic optimizer failure"

    def fake_execution(*_args: object, **_kwargs: object) -> dict[str, object]:
        nonlocal call_count
        call_count += 1
        return {
            "all_stages_passed": False,
            "certificate": None,
            "certificate_record_sha256": None,
            "device_structural_lowering": None,
            "failures": [
                {
                    "exception_message": failure_message,
                    "exception_type": "builtins.RuntimeError",
                    "phase": "joint-optimizer",
                }
            ],
            "final_schedule": None,
            "final_schedule_sha256": None,
            "optimizer": None,
            "stage_statuses": {
                "registered-input-reconstruction": "passed",
                "initial-fixed-tree-reconstruction": "passed",
                "joint-optimizer": "failed",
                "independent-development-certifier": "not-attempted",
                "synthetic-structural-device-lowering": "not-attempted",
                "synthetic-structural-device-verification": "not-attempted",
            },
            "status": "failed",
        }

    monkeypatch.setattr(runner, "_execute_cell", fake_execution)
    first = runner.run_ordinals(
        envelope,
        plan,
        (0,),
        output_dir=tmp_path,
    )
    second = runner.run_ordinals(
        envelope,
        plan,
        (0,),
        output_dir=tmp_path,
    )
    assert call_count == 2
    assert first[0]["publication"] == "written"
    assert second[0]["publication"] == "resumed"
    assert second[0]["outcome_status"] == "failed"

    failure_message = "different freshly replayed outcome"
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="freshly replayed outcome",
    ):
        runner.run_ordinals(
            envelope,
            plan,
            (0,),
            output_dir=tmp_path,
        )
    assert call_count == 3
