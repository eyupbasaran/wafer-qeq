"""Non-optimizer tests for the Experiment 017 campaign lifecycle driver."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
from typing import Any

import pytest

from tools import run_experiment017_primary_sham_campaign as campaign
from tools import run_experiment017_primary_sham_outcomes as runner


def _dry_plan() -> dict[str, Any]:
    return {
        "analysis_custody_file_sha256": (
            campaign.EXPECTED_ANALYSIS_CUSTODY_SHA256
        ),
        "analysis_plan_file_sha256": campaign.EXPECTED_ANALYSIS_PLAN_SHA256,
        "cell_count": campaign.PLAN_CELL_COUNT,
        "claim_boundary": runner.CLAIM_BOUNDARY,

        "execution_policy_file_sha256": (
            campaign.EXPECTED_EXECUTION_POLICY_SHA256
        ),
        "formal_cost_ceiling": {"test_fixture": "no-optimizer-execution"},
        "manifest_sha256": runner.MANIFEST_SHA256,
        "ordering": "test-fixture-matches-frozen-order",
        "plan_sha256": campaign.EXPECTED_PLAN_SHA256,
        "sentinel_ordinals": list(campaign.EXPECTED_SENTINEL_ORDINALS),
        "sentinel_plan_file_sha256": runner.SENTINEL_PLAN_FILE_SHA256,
        "status": "dry-plan-verified",
    }


def _result(value: dict[str, Any]) -> campaign.ProcessResult:
    return campaign.ProcessResult(
        returncode=0,
        stdout=campaign.canonical_json_bytes(value),
        stderr=b"",
    )


def _write_fake_shard(path: Path, ordinal: int, *, status: str = "completed") -> str:
    record = {
        "analysis_custody_file_sha256": (
            campaign.EXPECTED_ANALYSIS_CUSTODY_SHA256
        ),
        "analysis_plan_file_sha256": campaign.EXPECTED_ANALYSIS_PLAN_SHA256,
        "claim_boundary": runner.CLAIM_BOUNDARY,
        "execution_source_closure": {
            "files": [
                {
                    "path": (
                        "tools/"
                        "run_experiment017_primary_sham_outcomes.py"
                    ),
                    "sha256": campaign._sha256_regular(
                        campaign.RUNNER_PATH
                    ),
                }
            ],
            "runtime_environment": {
                "deterministic_process_environment": (
                    campaign.REQUIRED_PROCESS_ENVIRONMENT
                )
            },
        },
        "execution_plan_sha256": campaign.EXPECTED_PLAN_SHA256,
        "execution_policy_file_sha256": (
            campaign.EXPECTED_EXECUTION_POLICY_SHA256
        ),
        "matrix_complete": False,
        "outcome": {"status": status},
        "plan_cell": {"ordinal": ordinal},
        "schema": runner.SHARD_SCHEMA,
        "self_hash_security_scope": campaign.SELF_HASH_SCOPE,
        "version": runner.VERSION,
    }
    envelope = {
        "record": record,
        "record_sha256": campaign.sha256_record(record),
        "record_sha256_scope": campaign.ENVELOPE_SCOPE,
    }
    path.write_bytes(campaign.canonical_json_bytes(envelope) + b"\n")
    return envelope["record_sha256"]


class FakeRunner:
    """Fake plan/run subprocess that never imports or calls an optimizer."""

    def __init__(self) -> None:
        self.run_calls = 0
        self.plan_calls = 0
        self.behavior = "success"

    def __call__(self, arguments: list[str]) -> campaign.ProcessResult:
        if arguments[-1] == "plan":
            self.plan_calls += 1
            return _result(_dry_plan())
        assert "run" in arguments
        self.run_calls += 1
        if self.behavior == "keyboard-interrupt":
            raise KeyboardInterrupt
        if self.behavior == "nonzero":
            return campaign.ProcessResult(
                returncode=7,
                stdout=b"",
                stderr=b"synthetic subprocess failure",
            )
        output_directory = Path(
            arguments[arguments.index("--output-dir") + 1]
        )
        if "--benchmark" in arguments:
            ordinals = list(campaign.EXPECTED_SENTINEL_ORDINALS)
        else:
            start = int(arguments[arguments.index("--start-ordinal") + 1])
            end = int(arguments[arguments.index("--end-ordinal") + 1])
            ordinals = list(range(start, end + 1))
        summaries = []
        for ordinal in ordinals:
            path = output_directory / f"outcome-{ordinal:04d}.json"
            existed = path.exists()
            if self.behavior != "missing-shard":
                record_sha256 = (
                    campaign._validate_shard(
                        path,
                        ordinal=ordinal,
                        runner_source_sha256=campaign._sha256_regular(
                            campaign.RUNNER_PATH
                        ),
                    )["record_sha256"]
                    if existed
                    else _write_fake_shard(path, ordinal)
                )
            else:
                record_sha256 = "0" * 64
            summaries.append(
                {
                    "ordinal": ordinal,
                    "outcome_status": "completed",
                    "path": str(path),
                    "publication": "resumed" if existed else "written",
                    "record_sha256": record_sha256,
                }
            )
        if self.behavior == "wrong-ordinal":
            summaries[0]["ordinal"] = ordinals[0] + 1
        if self.behavior == "wrong-shard":
            first = output_directory / f"outcome-{ordinals[0]:04d}.json"
            _write_fake_shard(first, ordinals[0] + 1)
        value = {
            "administrative_host_elapsed_seconds": "0.000001",
            "administrative_timing_is_not_scientific_performance": True,
            "claim_boundary": runner.CLAIM_BOUNDARY,
            "shards": summaries,
            "status": "completed-bounded-run",
        }
        if self.behavior == "noncanonical-stdout":
            raw = campaign.canonical_json_bytes(value) + b"\n"
            return campaign.ProcessResult(0, raw, b"")
        return _result(value)


@pytest.fixture(autouse=True)
def deterministic_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in campaign.REQUIRED_PROCESS_ENVIRONMENT.items():
        monkeypatch.setenv(key, value)


@pytest.fixture
def fake_runner(monkeypatch: pytest.MonkeyPatch) -> FakeRunner:
    fake = FakeRunner()
    monkeypatch.setattr(campaign, "_execute_process", fake)
    return fake


def _initialize(tmp_path: Path, fake: FakeRunner) -> Path:
    root = tmp_path / "campaign"
    result = campaign.initialize_campaign(root)
    assert result["status"] == "campaign-initialized"
    assert fake.plan_calls == 1
    return root.resolve()


def _receipt(root: Path, name: str, schema: str) -> dict[str, Any]:
    return campaign._validate_envelope(
        (root / "lifecycle" / name).read_bytes(),
        expected_schema=schema,
    )


def test_initialize_requires_new_root_and_writes_bound_preflight(
    tmp_path: Path,
    fake_runner: FakeRunner,
) -> None:
    root = _initialize(tmp_path, fake_runner)
    assert (root / "shards").is_dir()
    assert (root / "lifecycle").is_dir()
    preflight = _receipt(root, "preflight.json", campaign.PREFLIGHT_SCHEMA)
    record = preflight["record"]
    assert record["bindings"]["dry_plan_sha256"] == (
        campaign.EXPECTED_PLAN_SHA256
    )
    assert record["bindings"]["runner_source_sha256"] == (
        campaign._sha256_regular(campaign.RUNNER_PATH)
    )
    assert record["bindings"]["driver_source_sha256"] == (
        campaign._sha256_regular(campaign.DRIVER_PATH)
    )
    assert record["required_process_environment"] == (
        campaign.REQUIRED_PROCESS_ENVIRONMENT
    )
    assert record["nonclaims"]["initialization_executes_optimizer_cells"] is False
    assert record["nonclaims"][
        "campaign_receipt_self_hash_establishes_authenticity"
    ] is False
    with pytest.raises(campaign.CampaignError, match="must not already exist"):
        campaign.initialize_campaign(root)
    assert _receipt(root, "preflight.json", campaign.PREFLIGHT_SCHEMA) == preflight


def test_success_writes_start_then_strict_completion_and_supports_resume(
    tmp_path: Path,
    fake_runner: FakeRunner,
) -> None:
    root = _initialize(tmp_path, fake_runner)
    first = campaign.execute_range(root, 12, 13)
    assert first["selected_ordinals"] == [12, 13]
    start = _receipt(
        root,
        "invocation-000000-start.json",
        campaign.START_SCHEMA,
    )
    completion = _receipt(
        root,
        "invocation-000000-completion.json",
        campaign.COMPLETION_SCHEMA,
    )
    assert completion["record"]["start_record_sha256"] == (
        start["record_sha256"]
    )
    assert [
        item["publication"]
        for item in completion["record"]["shard_records"]
    ] == ["written", "written"]
    second = campaign.execute_range(root, 12, 13)
    assert second["sequence"] == 1
    resumed = _receipt(
        root,
        "invocation-000001-completion.json",
        campaign.COMPLETION_SCHEMA,
    )
    assert [
        item["publication"] for item in resumed["record"]["shard_records"]
    ] == ["resumed", "resumed"]
    assert fake_runner.run_calls == 2


def test_frozen_sentinel_is_the_only_noncontiguous_selection(
    tmp_path: Path,
    fake_runner: FakeRunner,
) -> None:
    root = _initialize(tmp_path, fake_runner)
    result = campaign.execute_sentinel(root)
    assert result["selected_ordinals"] == list(
        campaign.EXPECTED_SENTINEL_ORDINALS
    )
    start = _receipt(
        root,
        "invocation-000000-start.json",
        campaign.START_SCHEMA,
    )
    assert start["record"]["runner_command"][-1] == "--benchmark"
    with pytest.raises(campaign.CampaignError, match="bounded exact range"):
        campaign.execute_range(root, 0, 16)


def test_nonzero_exit_writes_abort_and_permanently_refuses_reuse(
    tmp_path: Path,
    fake_runner: FakeRunner,
) -> None:
    root = _initialize(tmp_path, fake_runner)
    fake_runner.behavior = "nonzero"
    with pytest.raises(campaign.CampaignError, match="abort receipt"):
        campaign.execute_range(root, 4, 4)
    abort = _receipt(
        root,
        "invocation-000000-abort.json",
        campaign.ABORT_SCHEMA,
    )
    assert abort["record"]["runner_exit_code"] == 7
    fake_runner.behavior = "success"
    prior_calls = fake_runner.run_calls
    with pytest.raises(campaign.CampaignError, match="abort"):
        campaign.execute_range(root, 4, 4)
    assert fake_runner.run_calls == prior_calls


def test_external_kill_leaves_unmatched_start_and_permanently_refuses_reuse(
    tmp_path: Path,
    fake_runner: FakeRunner,
) -> None:
    root = _initialize(tmp_path, fake_runner)
    fake_runner.behavior = "keyboard-interrupt"
    with pytest.raises(KeyboardInterrupt):
        campaign.execute_range(root, 9, 9)
    assert (root / "lifecycle" / "invocation-000000-start.json").is_file()
    assert not (
        root / "lifecycle" / "invocation-000000-completion.json"
    ).exists()
    assert not (root / "lifecycle" / "invocation-000000-abort.json").exists()
    fake_runner.behavior = "success"
    prior_calls = fake_runner.run_calls
    with pytest.raises(campaign.CampaignError, match="unmatched start"):
        campaign.execute_range(root, 9, 9)
    assert fake_runner.run_calls == prior_calls


def test_environment_drift_writes_permanent_poison(
    tmp_path: Path,
    fake_runner: FakeRunner,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _initialize(tmp_path, fake_runner)
    expected = campaign.REQUIRED_PROCESS_ENVIRONMENT["OMP_NUM_THREADS"]
    monkeypatch.setenv("OMP_NUM_THREADS", "9")
    with pytest.raises(campaign.CampaignError, match="permanently poisoned"):
        campaign.execute_range(root, 0, 0)
    poison = _receipt(root, "poison.json", campaign.POISON_SCHEMA)
    assert "required_process_environment" in poison["record"]["differences"]
    monkeypatch.setenv("OMP_NUM_THREADS", expected)
    with pytest.raises(campaign.CampaignError, match="permanently poisoned"):
        campaign.execute_range(root, 0, 0)
    assert fake_runner.run_calls == 0


def test_runner_source_drift_writes_permanent_poison(
    tmp_path: Path,
    fake_runner: FakeRunner,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    copied_runner = tmp_path / "runner.py"
    shutil.copyfile(campaign.RUNNER_PATH, copied_runner)
    monkeypatch.setattr(campaign, "RUNNER_PATH", copied_runner)
    root = _initialize(tmp_path, fake_runner)
    original = copied_runner.read_bytes()
    copied_runner.write_bytes(original + b"\n# drift\n")
    with pytest.raises(campaign.CampaignError, match="permanently poisoned"):
        campaign.execute_range(root, 1, 1)
    poison = _receipt(root, "poison.json", campaign.POISON_SCHEMA)
    assert "runner_source_sha256" in poison["record"]["differences"]
    copied_runner.write_bytes(original)
    with pytest.raises(campaign.CampaignError, match="permanently poisoned"):
        campaign.execute_range(root, 1, 1)
    assert fake_runner.run_calls == 0


@pytest.mark.parametrize(
    "behavior",
    [
        "noncanonical-stdout",
        "wrong-ordinal",
        "missing-shard",
        "wrong-shard",
    ],
)
def test_wrong_stdout_ordinals_or_shards_abort_campaign(
    tmp_path: Path,
    fake_runner: FakeRunner,
    behavior: str,
) -> None:
    root = _initialize(tmp_path, fake_runner)
    fake_runner.behavior = behavior
    with pytest.raises(campaign.CampaignError):
        campaign.execute_range(root, 20, 20)
    abort = _receipt(
        root,
        "invocation-000000-abort.json",
        campaign.ABORT_SCHEMA,
    )
    assert abort["record"]["reason"] == (
        "invalid-exit-zero-runner-output-or-shards"
    )
    assert not (
        root / "lifecycle" / "invocation-000000-completion.json"
    ).exists()


def test_atomic_no_clobber_is_race_safe(tmp_path: Path) -> None:
    path = tmp_path / "receipt.json"
    first = campaign._envelope(
        {
            "schema": "test",
            "self_hash_security_scope": campaign.SELF_HASH_SCOPE,
            "value": 1,
            "version": campaign.VERSION,
        }
    )
    second = campaign._envelope(
        {
            "schema": "test",
            "self_hash_security_scope": campaign.SELF_HASH_SCOPE,
            "value": 2,
            "version": campaign.VERSION,
        }
    )

    def publish(value: dict[str, Any]) -> str:
        try:
            campaign._publish_no_clobber(path, value)
        except campaign.CampaignError:
            return "rejected"
        return "published"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(publish, (first, second)))
    assert sorted(results) == ["published", "rejected"]
    assert path.read_bytes() in {
        campaign.canonical_json_bytes(first) + b"\n",
        campaign.canonical_json_bytes(second) + b"\n",
    }
