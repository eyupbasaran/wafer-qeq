"""Non-executing tests for the Experiment 017 replay comparator."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import shutil

import pytest

from tools import compare_experiment017_primary_sham_replays as comparator
from tools import run_experiment017_primary_sham_outcomes as runner


def _optimizer_failed_outcome(*, message: str) -> dict[str, object]:
    return {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [
            {
                "exception_message": message,
                "exception_type": (
                    "waferqeq_compiler.a2_joint_optimizer."
                    "A2JointOptimizationError"
                ),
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
def campaigns(
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    previous_environment = {
        name: os.environ.get(name)
        for name in runner.REQUIRED_PROCESS_ENVIRONMENT
    }
    os.environ.update(runner.REQUIRED_PROCESS_ENVIRONMENT)
    try:
        envelope = runner.load_sealed_manifest()
        plan = runner.build_execution_plan(envelope)
        execution_closure, source_snapshot = (
            runner.snapshot_execution_sources()
        )
        parent = tmp_path_factory.mktemp("experiment017-replay-campaigns")
        left = parent / "left"
        right = parent / "right"
        left.mkdir()
        right.mkdir()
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
            raw = runner.canonical_json_bytes(shard) + b"\n"
            filename = f"outcome-{ordinal:04d}.json"
            (left / filename).write_bytes(raw)
            (right / filename).write_bytes(raw)
        yield {
            "comparator_source_bytes": comparator.COMPARATOR_PATH.read_bytes(),
            "envelope": envelope,
            "execution_closure": execution_closure,
            "left": left,
            "plan": plan,
            "right": right,
            "source_snapshot": source_snapshot,
        }
    finally:
        for name, value in previous_environment.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def _comparison_record(
    campaigns: dict[str, object],
    left: Path,
    right: Path,
) -> dict[str, object]:
    return comparator._comparison_record(
        left,
        right,
        envelope=campaigns["envelope"],
        plan=campaigns["plan"],
        execution_closure=campaigns["execution_closure"],
        source_snapshot=campaigns["source_snapshot"],
        comparator_source_bytes=campaigns["comparator_source_bytes"],
    )


def _copied_campaign(source: Path, destination: Path) -> Path:
    shutil.copytree(source, destination)
    return destination


@pytest.fixture(scope="module")
def matching_record(
    campaigns: dict[str, object],
) -> dict[str, object]:
    return _comparison_record(
        campaigns,
        campaigns["left"],
        campaigns["right"],
    )


def test_all_560_exact_shards_verify_deterministic_replay(
    matching_record: dict[str, object],
) -> None:
    assert matching_record["deterministic_replay_verified"] is True
    assert matching_record["mismatch_count"] == 0
    assert matching_record["mismatch_ordinals"] == []
    assert matching_record["same_execution_plan_verified"] is True
    assert (
        matching_record["same_execution_source_closure_verified"] is True
    )
    assert matching_record["equality_counts"] == {
        "all_compared_fields_equal": 560,
        "endpoint_class": 560,
        "exact_canonical_shard_bytes_equal": 560,
        "outcome": 560,
        "record": 560,
        "scientific_tuple": 560,
        "search_stop_and_caps": 560,
        "stage_statuses": 560,
    }
    index = matching_record["ordered_comparison_index"]
    assert len(index) == 560
    assert [item["ordinal"] for item in index] == list(range(560))
    assert all(
        item["endpoint_class"]["left"] == "not-reached"
        and item["scientific_tuple"]["left"] is None
        and item["search_stop_and_caps"]["left"][
            "optimizer_stop_reason"
        ]
        == "not-reached"
        for item in index
    )
    assert matching_record["claim_boundary"][
        "cryptographic_authenticity_verified"
    ] is False
    assert matching_record["claim_boundary"]["evidence_eligible"] is False
    assert matching_record["claim_boundary"][
        "fabric_simulator_execution_verified"
    ] is False
    assert matching_record["claim_boundary"][
        "wse3_behavior_or_performance_claimed"
    ] is False


def test_one_valid_shard_mismatch_is_reported_without_filtering(
    campaigns: dict[str, object],
    tmp_path: Path,
) -> None:
    right = _copied_campaign(
        campaigns["right"],
        tmp_path / "right-mismatch",
    )
    path = right / "outcome-0123.json"
    shard = json.loads(path.read_text(encoding="ascii"))
    shard["record"]["outcome"]["failures"][0][
        "exception_message"
    ] = "different deterministic failure"
    shard["record_sha256"] = runner.sha256_record(shard["record"])
    path.write_bytes(runner.canonical_json_bytes(shard) + b"\n")

    record = _comparison_record(campaigns, campaigns["left"], right)
    assert record["deterministic_replay_verified"] is False
    assert record["mismatch_count"] == 1
    assert record["mismatch_ordinals"] == [123]
    item = record["ordered_comparison_index"][123]
    assert item["exact_canonical_shard_bytes_equal"] is False
    assert item["record"]["equal"] is False
    assert item["outcome"]["equal"] is False
    assert item["scientific_tuple"]["equal"] is True
    assert item["search_stop_and_caps"]["equal"] is True
    assert item["stage_statuses"]["equal"] is True
    assert item["endpoint_class"]["equal"] is True


@pytest.mark.parametrize("mode", ["missing", "extra"])
def test_missing_and_extra_entries_fail_closed(
    campaigns: dict[str, object],
    tmp_path: Path,
    mode: str,
) -> None:
    right = _copied_campaign(
        campaigns["right"],
        tmp_path / f"right-{mode}",
    )
    if mode == "missing":
        (right / "outcome-0559.json").unlink()
    else:
        (right / "notes.txt").write_text("extra", encoding="ascii")
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="exact 560-file set",
    ):
        comparator._read_campaign(
            right,
            plan=campaigns["plan"],
            execution_closure=campaigns["execution_closure"],
        )


def test_symlink_shard_fails_closed(
    campaigns: dict[str, object],
    tmp_path: Path,
) -> None:
    right = _copied_campaign(
        campaigns["right"],
        tmp_path / "right-symlink",
    )
    link = right / "outcome-0559.json"
    link.unlink()
    try:
        link.symlink_to(right / "outcome-0000.json")
    except OSError as error:
        pytest.skip(f"symlink creation unavailable: {error}")
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="symlink or non-file",
    ):
        comparator._read_campaign(
            right,
            plan=campaigns["plan"],
            execution_closure=campaigns["execution_closure"],
        )


def test_source_closure_drift_fails_closed(
    campaigns: dict[str, object],
) -> None:
    drifted = copy.deepcopy(campaigns["execution_closure"])
    drifted["closure_sha256"] = "0" * 64
    with pytest.raises(runner.PrimaryShamOutcomeError):
        comparator._read_campaign(
            campaigns["left"],
            plan=campaigns["plan"],
            execution_closure=drifted,
        )


def test_campaign_directories_must_be_physically_distinct(
    campaigns: dict[str, object],
) -> None:
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="physically distinct",
    ):
        comparator._distinct_campaign_directories(
            campaigns["left"],
            campaigns["left"],
        )


def test_self_hashed_report_and_atomic_no_clobber(
    matching_record: dict[str, object],
    tmp_path: Path,
) -> None:
    envelope = {
        "record": matching_record,
        "record_sha256": runner.sha256_record(matching_record),
        "record_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-record-field-v1"
        ),
    }
    data = runner.canonical_json_bytes(envelope) + b"\n"
    target = tmp_path / "comparison.json"
    comparator._publish_no_clobber(target, data)
    assert target.read_bytes() == data
    parsed = runner._parse_canonical(data, trailing_lf=True)
    assert parsed["record_sha256"] == runner.sha256_record(parsed["record"])
    with pytest.raises(
        runner.PrimaryShamOutcomeError,
        match="already exists",
    ):
        comparator._publish_no_clobber(target, data)
    assert target.read_bytes() == data
