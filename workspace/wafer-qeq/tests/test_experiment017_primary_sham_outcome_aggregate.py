"""Non-optimizer tests for the Experiment 017 terminal-shard aggregate."""

from __future__ import annotations

import copy
from collections.abc import Iterator
import json
from pathlib import Path
import shutil

import pytest

from tools import aggregate_experiment017_primary_sham_outcomes as aggregate
from tools import run_experiment017_primary_sham_outcomes as runner


@pytest.fixture(scope="module", autouse=True)
def deterministic_environment() -> Iterator[None]:
    patch = pytest.MonkeyPatch()
    try:
        for name, value in runner.REQUIRED_PROCESS_ENVIRONMENT.items():
            patch.setenv(name, value)
        yield
    finally:
        patch.undo()

def _optimizer_failed_outcome(*, message: str) -> dict[str, object]:
    return {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [
            {
                "exception_message": message,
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


@pytest.fixture(scope="module")
def campaign(
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    envelope = runner.load_sealed_manifest()
    plan = runner.build_execution_plan(envelope)
    execution_closure, source_snapshot = (
        runner.snapshot_execution_sources()
    )
    shard_dir = tmp_path_factory.mktemp("experiment017-aggregate-shards")
    for ordinal, cell in enumerate(plan["cells"]):
        outcome = _optimizer_failed_outcome(
            message=f"synthetic-nonoptimizer-failure-{ordinal:04d}"
        )
        shard = runner._shard_envelope(
            manifest=envelope["manifest"],
            plan_sha256=plan["plan_sha256"],
            cell=cell,
            execution_closure=execution_closure,
            outcome=outcome,
        )
        path = shard_dir / f"outcome-{ordinal:04d}.json"
        path.write_bytes(runner.canonical_json_bytes(shard) + b"\n")
    return {
        "envelope": envelope,
        "execution_closure": execution_closure,
        "plan": plan,
        "shard_dir": shard_dir,
        "source_snapshot": source_snapshot,
    }


def _copied_matrix(
    campaign: dict[str, object],
    tmp_path: Path,
) -> Path:
    destination = tmp_path / "shards"
    shutil.copytree(campaign["shard_dir"], destination)
    return destination


def _build_from_campaign(
    campaign: dict[str, object],
    shard_dir: Path,
) -> dict[str, object]:
    return aggregate._aggregate_record(
        shard_dir,
        envelope=campaign["envelope"],
        plan=campaign["plan"],
        execution_closure=campaign["execution_closure"],
        source_snapshot=campaign["source_snapshot"],
        aggregator_source_bytes=aggregate.AGGREGATOR_PATH.read_bytes(),
    )


def test_exact_failed_matrix_is_complete_but_not_all_passed(
    campaign: dict[str, object],
) -> None:
    record = _build_from_campaign(campaign, campaign["shard_dir"])
    assert record["matrix_complete"] is True
    assert record["all_stages_passed"] is False
    assert record["shard_count"] == 560
    assert len(record["ordered_shard_index"]) == 560
    assert record["ordered_shard_index_sha256"] == runner.sha256_record(
        record["ordered_shard_index"]
    )
    counts = record["counts"]
    assert counts["terminal_status"] == {"failed": 560}
    assert counts["terminal_stage"] == {"joint-optimizer": 560}
    assert counts["candidate_solve_cap"] == {"not-reached": 560}
    assert counts["resolution_stratum"] == {
        "explicit-retained": 400,
        "legacy-alias": 160,
    }
    assert counts["confirmatory_core_member"] == {
        "false": 368,
        "true": 192,
    }
    assert counts["payload_words"] == {"1": 280, "2": 280}
    assert counts["capacity_id"] == {"2p": 280, "p": 280}
    assert counts["arm_id"] == {"A1": 280, "A2": 280}
    assert record["claim_boundary"]["evidence_eligible"] is False
    assert record["claim_boundary"][
        "cryptographic_authenticity_verified"
    ] is False
    assert record["claim_boundary"][
        "strict_preregistered_outcome_claim_allowed"
    ] is False
    assert record["execution_source_closure"] == (
        campaign["execution_closure"]
    )
    assert record["execution_plan_sha256"] == (
        campaign["plan"]["plan_sha256"]
    )
    assert record[
        "one_identical_execution_source_closure_required_for_all_shards"
    ] is True
    assert record["analysis_custody_ledger"]["file_sha256"] == (
        aggregate.CUSTODY_LEDGER_FILE_SHA256
    )
    assert record["execution_policy"]["file_sha256"] == (
        aggregate.EXECUTION_POLICY_FILE_SHA256
    )
    readiness = record["implementation_complete_gate"]
    assert readiness["deterministic_replay_verified"] is False
    assert readiness["passed"] is False
    assert record["ordered_shard_index"][0]["plan_cell_sha256"] == (
        campaign["plan"]["cells"][0]["plan_cell_sha256"]
    )


def _synthetic_index_item(
    *,
    ordinal: int,
    terminal_status: str,
    all_passed: bool,
    cap_status: str,
    descent_cap_status: str,
    censoring: str,
    stop_reason: str,
) -> dict[str, object]:
    failed = terminal_status == "failed"
    stage_statuses = {
        stage: "passed" for stage in runner.STAGE_ORDER
    }
    failures: list[dict[str, str]] = []
    failed_stages: list[str] = []
    terminal_stage = "all-stages-passed"
    if failed:
        stage_statuses["joint-optimizer"] = "failed"
        for stage in runner.STAGE_ORDER[3:]:
            stage_statuses[stage] = "not-attempted"
        failed_stages = ["joint-optimizer"]
        terminal_stage = "joint-optimizer"
        failures = [
            {
                "exception_message": "synthetic-index-failure",
                "exception_type": "builtins.RuntimeError",
                "phase": "joint-optimizer",
            }
        ]
    return {
        "all_stages_passed": all_passed,
        "arm_id": "A1" if ordinal % 2 == 0 else "A2",
        "candidate_solve_cap": cap_status,
        "capacity_id": "p",
        "confirmatory_core_member": False,
        "configured_search_censoring": censoring,
        "descent_step_cap": descent_cap_status,
        "failed_stages": failed_stages,
        "failures": failures,
        "filename": f"outcome-{ordinal:04d}.json",
        "member_id": "synthetic-member",
        "optimizer_stop_reason": stop_reason,
        "ordinal": ordinal,
        "payload_words": 1,
        "record_sha256": "a" * 64,
        "resolution_stratum": "explicit-retained",
        "shard_file_sha256": "b" * 64,
        "stage_statuses": stage_statuses,
        "terminal_stage": terminal_stage,
        "terminal_status": terminal_status,
    }


def test_mixed_pass_failure_and_candidate_cap_are_not_filtered() -> None:
    index = [
        _synthetic_index_item(
            ordinal=0,
            terminal_status="completed",
            all_passed=True,
            cap_status="not-hit",
            descent_cap_status="not-hit",
            censoring="none",
            stop_reason="candidate-portfolio-local-optimum",
        ),
        _synthetic_index_item(
            ordinal=1,
            terminal_status="completed",
            all_passed=True,
            cap_status="hit",
            descent_cap_status="not-hit",
            censoring="candidate-solve-cap",
            stop_reason="candidate-solve-cap",
        ),
    ]
    index.extend(
        _synthetic_index_item(
            ordinal=ordinal,
            terminal_status="failed",
            all_passed=False,
            cap_status="not-reached",
            descent_cap_status="not-reached",
            censoring="not-reached",
            stop_reason="not-reached",
        )
        for ordinal in range(2, 560)
    )
    counts = aggregate._build_counts(index)
    assert counts["terminal_status"] == {
        "completed": 2,
        "failed": 558,
    }
    assert counts["candidate_solve_cap"] == {
        "hit": 1,
        "not-hit": 1,
        "not-reached": 558,
    }
    assert counts["configured_search_censoring"] == {
        "candidate-solve-cap": 1,
        "none": 1,
        "not-reached": 558,
    }
    assert counts["optimizer_stop_reason"] == {
        "candidate-portfolio-local-optimum": 1,
        "candidate-solve-cap": 1,
        "not-reached": 558,
    }
    assert counts["all_stages_passed"] == {
        "false": 558,
        "true": 2,
    }


@pytest.mark.parametrize("mode", ["missing", "extra", "wrong-name"])
def test_exact_filename_set_rejects_missing_extra_and_wrong_names(
    campaign: dict[str, object],
    tmp_path: Path,
    mode: str,
) -> None:
    shard_dir = _copied_matrix(campaign, tmp_path)
    if mode == "missing":
        (shard_dir / "outcome-0559.json").unlink()
    elif mode == "extra":
        (shard_dir / "notes.txt").write_text(
            "not a shard",
            encoding="ascii",
        )
    else:
        (shard_dir / "outcome-0559.json").rename(
            shard_dir / "outcome-5600.json"
        )
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="entries differ",
    ):
        _build_from_campaign(campaign, shard_dir)


def test_tampered_self_hash_fails_closed(
    campaign: dict[str, object],
    tmp_path: Path,
) -> None:
    shard_dir = _copied_matrix(campaign, tmp_path)
    path = shard_dir / "outcome-0000.json"
    envelope = json.loads(path.read_text(encoding="ascii"))
    envelope["record"]["outcome"]["failures"][0][
        "exception_message"
    ] = "tampered"
    path.write_bytes(runner.canonical_json_bytes(envelope) + b"\n")
    with pytest.raises(runner.PrimaryShamOutcomeError):
        _build_from_campaign(campaign, shard_dir)


def test_self_hashed_structurally_incomplete_completed_shard_is_rejected(
    campaign: dict[str, object],
) -> None:
    path = campaign["shard_dir"] / "outcome-0000.json"
    envelope = json.loads(path.read_text(encoding="ascii"))
    final_schedule: dict[str, object] = {}
    outcome = {
        "all_stages_passed": True,
        "certificate": {},
        "certificate_record_sha256": runner.sha256_record({}),
        "device_structural_lowering": {},
        "failures": [],
        "final_schedule": final_schedule,
        "final_schedule_sha256": runner.sha256_record(final_schedule),
        "optimizer": {},
        "stage_statuses": {
            stage: "passed" for stage in runner.STAGE_ORDER
        },
        "status": "completed",
    }
    envelope["record"]["outcome"] = outcome
    envelope["record_sha256"] = runner.sha256_record(envelope["record"])
    raw = runner.canonical_json_bytes(envelope) + b"\n"
    with pytest.raises(runner.PrimaryShamOutcomeError):
        runner._validate_resume(
            raw,
            cell=campaign["plan"]["cells"][0],
            plan_sha256=campaign["plan"]["plan_sha256"],
            execution_closure=campaign["execution_closure"],
        )

@pytest.mark.parametrize("binding", ["execution-source", "plan"])
def test_source_and_plan_drift_fail_closed(
    campaign: dict[str, object],
    binding: str,
) -> None:
    closure = campaign["execution_closure"]
    plan = campaign["plan"]
    if binding == "execution-source":
        closure = copy.deepcopy(closure)
        closure["closure_sha256"] = "0" * 64
    else:
        plan = copy.deepcopy(plan)
        plan["plan_sha256"] = "0" * 64
    with pytest.raises(runner.PrimaryShamOutcomeError):
        aggregate._read_and_validate_shards(
            campaign["shard_dir"],
            plan=plan,
            execution_closure=closure,
        )


def test_deterministic_record_and_no_clobber_publication(
    campaign: dict[str, object],
    tmp_path: Path,
) -> None:
    first = _build_from_campaign(campaign, campaign["shard_dir"])
    second = _build_from_campaign(campaign, campaign["shard_dir"])
    assert runner.canonical_json_bytes(first) == (
        runner.canonical_json_bytes(second)
    )

    target = tmp_path / "aggregate.json"
    data = runner.canonical_json_bytes(
        {
            "record": first,
            "record_sha256": runner.sha256_record(first),
        }
    ) + b"\n"
    aggregate._publish_no_clobber(target, data)
    assert target.read_bytes() == data
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="already exists",
    ):
        aggregate._publish_no_clobber(target, data)
    assert target.read_bytes() == data
