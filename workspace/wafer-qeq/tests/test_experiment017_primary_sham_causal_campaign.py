"""Outcome-free tests for the Experiment 017 causal campaign driver."""

from __future__ import annotations

from pathlib import Path
import stat
import sys
from typing import Any

import pytest

from tools import run_experiment017_primary_sham_causal_campaign as campaign


def _runtime_environment() -> dict[str, Any]:
    body = {
        "deterministic_process_environment": (campaign.REQUIRED_PROCESS_ENVIRONMENT),
        "deterministic_solver_options": campaign.DETERMINISTIC_SOLVER_OPTIONS,
        "highs_version": "test-no-solver-execution",
        "numpy_version": "test-no-import",
        "platform_architecture": "test",
        "platform_machine": "test",
        "platform_release": "test",
        "platform_system": "test",
        "python_byteorder": "little",
        "python_cache_tag": "test",
        "python_compiler": "test",
        "python_implementation": "CPython",
        "python_version": "3.test",
        "schema": "waferqeq.deterministic-runtime-environment",
        "scipy_solver_api": "scipy.optimize.milp",
        "scipy_version": "test-no-import",
        "version": 2,
    }
    return {
        **body,
        "environment_sha256": campaign.sha256_record(body),
    }


def _dry_plan() -> dict[str, Any]:
    runner_raw = campaign._read_regular(
        campaign.RUNNER_PATH,
        byte_limit=campaign.MAX_RECEIPT_BYTES,
    )
    files = [
        {
            "byte_count": len(runner_raw),
            "path": ("tools/run_experiment017_primary_sham_causal_followups.py"),
            "sha256": campaign.sha256_bytes(runner_raw),
        }
    ]
    runtime = _runtime_environment()
    payload = {"files": files, "runtime_environment": runtime}
    closure = {
        "closure_sha256": campaign.sha256_record(payload),
        "closure_sha256_scope": campaign.SOURCE_CLOSURE_SCOPE,
        "file_count": len(files),
        "files": files,
        "runtime_environment": runtime,
    }
    return {
        "claim_boundary": campaign.CLAIM_BOUNDARY,
        "execution_modes": campaign.RUNNER_MODES,
        "execution_source_closure": closure,
        "masked_execution_readiness": campaign.MASKED_EXECUTION_READINESS,
        "pair_custody": campaign.PAIR_CUSTODY,
        "protocol_file_sha256": campaign.PROTOCOL_FILE_SHA256,
        "protocol_sha256": campaign.PROTOCOL_SHA256,
        "status": "causal-followup-dry-plan-verified",
    }


def _package_receipt() -> dict[str, Any]:
    record = {
        "schema": campaign.PACKAGE_RECEIPT_SCHEMA,
        "self_hash_security_scope": campaign.SELF_HASH_SCOPE,
        "status": "outcome-free-test-package",
        "version": campaign.VERSION,
    }
    return campaign._envelope(record)


def _package_verification() -> dict[str, Any]:
    plan = _dry_plan()
    closure = plan["execution_source_closure"]
    receipt_raw = campaign._read_regular(
        campaign.PACKAGE_RECEIPT_PATH,
        byte_limit=campaign.MAX_RECEIPT_BYTES,
    )
    receipt = campaign._validate_package_receipt(receipt_raw)
    receipt_file_sha256 = campaign.sha256_bytes(receipt_raw)
    return {
        "checks": campaign.PACKAGE_VERIFICATION_CHECKS,
        "environment_sha256": closure["runtime_environment"]["environment_sha256"],
        "external_anchor_file_sha256": "3" * 64,
        "external_anchor_record_sha256": "4" * 64,
        "external_anchor_verifier_source_sha256": "5" * 64,
        "external_github_repository_url": ("https://github.com/example/wafer-qeq.git"),
        "external_github_tag_ref": (
            "refs/tags/waferqeq-experiment017-causal-package-v1-" + receipt_file_sha256
        ),
        "external_source_commit_sha1": "a" * 40,
        "mint_census_sha256": "1" * 64,
        "phase3_source_binding_sha256": "2" * 64,
        "receipt_file_sha256": receipt_file_sha256,
        "record_sha256": receipt["record_sha256"],
        "runner_dry_plan_sha256": campaign.sha256_bytes(
            campaign.canonical_json_bytes(plan)
        ),
        "runner_execution_source_closure_file_count": closure["file_count"],
        "runner_execution_source_closure_sha256": closure["closure_sha256"],
        "schema": campaign.PACKAGE_VERIFICATION_SCHEMA,
        "status": "verified-causal-execution-package-source-closure",
        "verifier_source_sha256": campaign._sha256_regular(
            campaign.PACKAGE_VERIFIER_PATH,
            byte_limit=campaign.MAX_RECEIPT_BYTES,
        ),
        "version": campaign.VERSION,
    }


def _result(
    value: dict[str, Any], *, trailing_lf: bool = False
) -> campaign.ProcessResult:
    stdout = campaign.canonical_json_bytes(value)
    if trailing_lf:
        stdout += b"\n"
    return campaign.ProcessResult(returncode=0, stdout=stdout, stderr=b"")


def _write_fake_shard(
    path: Path,
    *,
    design_id: str,
    ordinal: int,
) -> str:
    cell_body = {
        "fixture": "outcome-free-mocked-lifecycle",
        "ordinal": ordinal,
    }
    digest = campaign.sha256_record(cell_body)
    digest_key = (
        "plan_cell_sha256" if design_id == campaign.DESIGN_L_NEW_SHAM else "cell_sha256"
    )
    plan_cell = {**cell_body, digest_key: digest}
    record = {
        "claim_boundary": campaign.CLAIM_BOUNDARY,
        "design_id": design_id,
        "execution_plan_sha256": campaign.PLAN_SHA256[design_id],
        "execution_source_closure": _dry_plan()["execution_source_closure"],
        "matrix_complete": False,
        "outcome": {
            "all_stages_passed": True,
            "failures": [],
            "stage_statuses": {"mocked-stage": "passed"},
            "status": "completed",
        },
        "pair_custody": campaign.PAIR_CUSTODY,
        "plan_cell": plan_cell,
        "plan_cell_sha256": digest,
        "protocol_design_key": campaign.PROTOCOL_DESIGN_KEY[design_id],
        "protocol_file_sha256": campaign.PROTOCOL_FILE_SHA256,
        "protocol_sha256": campaign.PROTOCOL_SHA256,
        "protocol_verification_file_sha256": (campaign.PROTOCOL_RECEIPT_FILE_SHA256),
        "schema": campaign.RUNNER_SHARD_SCHEMA,
        "self_hash_security_scope": campaign.SELF_HASH_SCOPE,
        "version": campaign.VERSION,
    }
    envelope = campaign._envelope(record)
    path.write_bytes(campaign.canonical_json_bytes(envelope) + b"\n")
    return envelope["record_sha256"]


class FakeProcesses:
    """Package/plan/run subprocess fake that never executes a causal cell."""

    def __init__(self) -> None:
        self.behavior = "success"
        self.package_calls = 0
        self.plan_calls = 0
        self.run_calls = 0
        self.call_order: list[str] = []
        self.watched_root: Path | None = None

    def __call__(self, arguments: list[str]) -> campaign.ProcessResult:
        if "--receipt" in arguments:
            self.package_calls += 1
            self.call_order.append("package")
            if self.watched_root is not None:
                assert not self.watched_root.exists()
            if self.behavior == "package-failure":
                return campaign.ProcessResult(2, b"", b"fixture failure")
            return _result(_package_verification(), trailing_lf=True)
        if arguments[-1] == "plan":
            self.plan_calls += 1
            self.call_order.append("plan")
            if self.watched_root is not None:
                assert not self.watched_root.exists()
            return _result(_dry_plan())
        assert "run" in arguments
        self.run_calls += 1
        self.call_order.append("run")
        if self.behavior == "keyboard-interrupt":
            raise KeyboardInterrupt
        if self.behavior == "nonzero":
            return campaign.ProcessResult(7, b"", b"fixture runner failure")
        design_id = arguments[arguments.index("--design-id") + 1]
        output_directory = Path(arguments[arguments.index("--output-dir") + 1])
        start = int(arguments[arguments.index("--start-ordinal") + 1])
        end = int(arguments[arguments.index("--end-ordinal") + 1])
        ordinals = list(range(start, end + 1))
        summaries = []
        for ordinal in ordinals:
            path = output_directory / campaign._shard_name(
                design_id,
                ordinal,
            )
            existed = path.exists()
            if self.behavior == "missing-shard":
                record_sha256 = "0" * 64
            elif existed:
                preflight = campaign._load_preflight(
                    output_directory.parent,
                    design_id,
                )
                record_sha256 = campaign._validate_shard(
                    path,
                    ordinal=ordinal,
                    preflight=preflight,
                )["record_sha256"]
            else:
                record_sha256 = _write_fake_shard(
                    path,
                    design_id=design_id,
                    ordinal=ordinal,
                )
            summaries.append(
                {
                    "design_id": design_id,
                    "ordinal": ordinal,
                    "outcome_status": "completed",
                    "path": str(path),
                    "publication": "resumed" if existed else "written",
                    "record_sha256": record_sha256,
                }
            )
        if self.behavior == "wrong-ordinal":
            summaries[0]["ordinal"] += 1
        response = {
            "administrative_timing_omitted_and_scientifically_ineligible": True,
            "claim_boundary": campaign.CLAIM_BOUNDARY,
            "design_id": design_id,
            "shards": summaries,
            "status": "completed-bounded-causal-run",
        }
        if self.behavior == "noncanonical":
            return campaign.ProcessResult(
                0,
                campaign.canonical_json_bytes(response) + b"\n",
                b"",
            )
        return _result(response)


@pytest.fixture(autouse=True)
def deterministic_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in campaign.REQUIRED_PROCESS_ENVIRONMENT.items():
        monkeypatch.setenv(key, value)


@pytest.fixture
def fake_processes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> FakeProcesses:
    verifier = tmp_path / "package_verifier.py"
    verifier.write_bytes(b"# outcome-free package verifier fixture\n")
    receipt = tmp_path / "package_receipt.json"
    receipt.write_bytes(campaign.canonical_json_bytes(_package_receipt()) + b"\n")
    monkeypatch.setattr(campaign, "PACKAGE_VERIFIER_PATH", verifier)
    monkeypatch.setattr(campaign, "PACKAGE_RECEIPT_PATH", receipt)
    fake = FakeProcesses()
    monkeypatch.setattr(campaign, "_execute_process", fake)

    def accept_mocked_lifecycle_shard(
        raw: bytes,
        *,
        design_id: str,
        ordinal: int,
        execution_source_closure: dict[str, Any],
        validator_source_sha256: str,
    ) -> dict[str, Any]:
        del validator_source_sha256
        value = campaign._parse_canonical(
            raw,
            trailing_lf=True,
            byte_limit=campaign.MAX_SHARD_BYTES,
        )
        assert value["record"]["design_id"] == design_id
        assert value["record"]["plan_cell"]["ordinal"] == ordinal
        assert value["record"]["execution_source_closure"] == execution_source_closure
        return value

    monkeypatch.setattr(
        campaign,
        "_validate_shard_bytes_independently",
        accept_mocked_lifecycle_shard,
    )
    return fake


def _initialize(
    tmp_path: Path,
    fake: FakeProcesses,
    *,
    design_id: str = campaign.DESIGN_M,
) -> Path:
    root = tmp_path / "campaign"
    result = campaign.initialize_campaign(root, design_id)
    assert result["status"] == "causal-campaign-initialized"
    return root.resolve()


def _receipt(root: Path, name: str, schema: str) -> dict[str, Any]:
    return campaign._validate_envelope(
        (root / "lifecycle" / name).read_bytes(),
        expected_schema=schema,
    )


def test_initialize_verifies_package_then_plan_before_root_mutation(
    tmp_path: Path,
    fake_processes: FakeProcesses,
) -> None:
    root = tmp_path / "campaign"
    fake_processes.watched_root = root
    initialized = campaign.initialize_campaign(root, campaign.DESIGN_M)
    assert fake_processes.call_order == ["package", "plan"]
    preflight = _receipt(
        root.resolve(),
        "preflight.json",
        campaign.PREFLIGHT_SCHEMA,
    )["record"]
    assert initialized["registered_denominator"] == 1120
    assert preflight["design_id"] == campaign.DESIGN_M
    assert (
        preflight["execution_plan_sha256"] == (campaign.PLAN_SHA256[campaign.DESIGN_M])
    )
    assert (
        preflight["execution_source_closure"]
        == (_dry_plan()["execution_source_closure"])
    )
    assert preflight["masked_execution_readiness"] == (
        campaign.MASKED_EXECUTION_READINESS
    )
    assert preflight["package_verification"]["checks"] == (
        campaign.PACKAGE_VERIFICATION_CHECKS
    )
    assert preflight["bindings"]["shard_validator_source_sha256"] == (
        campaign._sha256_regular(
            campaign.SHARD_VALIDATOR_PATH,
            byte_limit=campaign.MAX_RECEIPT_BYTES,
        )
    )
    assert preflight["allowed_execution"]["commands"] == ["range"]
    assert (
        preflight["allowed_execution"]["sentinel_or_outcome_based_selection_available"]
        is False
    )


def test_package_failure_makes_no_campaign_mutation(
    tmp_path: Path,
    fake_processes: FakeProcesses,
) -> None:
    root = tmp_path / "campaign"
    fake_processes.behavior = "package-failure"
    with pytest.raises(campaign.CampaignError, match="package verification"):
        campaign.initialize_campaign(root, campaign.DESIGN_S)
    assert not root.exists()
    assert fake_processes.plan_calls == 0
    assert fake_processes.run_calls == 0


def test_package_verification_requires_exact_external_anchor_identity(
    fake_processes: FakeProcesses,
) -> None:
    receipt_raw = campaign._read_regular(
        campaign.PACKAGE_RECEIPT_PATH,
        byte_limit=campaign.MAX_RECEIPT_BYTES,
    )
    receipt = campaign._validate_package_receipt(receipt_raw)
    verifier_source_sha256 = campaign._sha256_regular(
        campaign.PACKAGE_VERIFIER_PATH,
        byte_limit=campaign.MAX_RECEIPT_BYTES,
    )
    valid = _package_verification()
    mutations = (
        ("external_anchor_file_sha256", "0" * 63),
        ("external_github_repository_url", "file:///tmp/forged.git"),
        ("external_github_tag_ref", "refs/tags/unbound"),
        ("external_source_commit_sha1", "a" * 39),
    )
    for key, replacement in mutations:
        altered = dict(valid)
        altered[key] = replacement
        with pytest.raises(campaign.CampaignError, match="contract changed"):
            campaign._validate_package_verification(
                _result(altered, trailing_lf=True),
                receipt_raw=receipt_raw,
                receipt=receipt,
                verifier_source_sha256=verifier_source_sha256,
            )

    altered = dict(valid)
    altered["checks"] = {
        **valid["checks"],
        "external_github_anchor_verified": False,
    }
    with pytest.raises(campaign.CampaignError, match="contract changed"):
        campaign._validate_package_verification(
            _result(altered, trailing_lf=True),
            receipt_raw=receipt_raw,
            receipt=receipt,
            verifier_source_sha256=verifier_source_sha256,
        )


def test_campaign_uses_independent_frozen_cell_validator() -> None:
    source_sha256 = campaign._sha256_regular(
        campaign.SHARD_VALIDATOR_PATH,
        byte_limit=campaign.MAX_RECEIPT_BYTES,
    )
    module, catalog = campaign._load_shard_validator(source_sha256)
    cell = catalog.expected_cell(campaign.DESIGN_S, 0)
    closure = _dry_plan()["execution_source_closure"]
    stages = {
        "registered-input-reconstruction": "passed",
        "fixed-tree-context-reconstruction": "passed",
        "fixed-tree-exhaustive-solve": "failed",
        "fixed-tree-optimality-and-verification": "not-attempted",
        "structural-prediction-check": "not-attempted",
    }
    outcome = {
        "all_stages_passed": False,
        "cap_status": None,
        "failures": [
            {
                "exception_message": "bounded producer failure fixture",
                "exception_type": "RuntimeError",
                "phase": "fixed-tree-exhaustive-solve",
            }
        ],
        "fixed_tree_result": None,
        "fixed_tree_result_sha256": None,
        "objective": None,
        "objective_sha256": None,
        "schedule": None,
        "schedule_sha256": None,
        "stage_statuses": stages,
        "status": "failed",
    }
    record = {
        "claim_boundary": campaign.CLAIM_BOUNDARY,
        "design_id": campaign.DESIGN_S,
        "execution_plan_sha256": campaign.PLAN_SHA256[campaign.DESIGN_S],
        "execution_source_closure": closure,
        "matrix_complete": False,
        "outcome": outcome,
        "pair_custody": campaign.PAIR_CUSTODY,
        "plan_cell": cell,
        "plan_cell_sha256": catalog.cell_sha256s[campaign.DESIGN_S][0],
        "protocol_design_key": campaign.PROTOCOL_DESIGN_KEY[campaign.DESIGN_S],
        "protocol_file_sha256": campaign.PROTOCOL_FILE_SHA256,
        "protocol_sha256": campaign.PROTOCOL_SHA256,
        "protocol_verification_file_sha256": (campaign.PROTOCOL_RECEIPT_FILE_SHA256),
        "schema": campaign.RUNNER_SHARD_SCHEMA,
        "self_hash_security_scope": campaign.SELF_HASH_SCOPE,
        "version": campaign.VERSION,
    }
    raw = campaign.canonical_json_bytes(campaign._envelope(record)) + b"\n"
    validated = campaign._validate_shard_bytes_independently(
        raw,
        design_id=campaign.DESIGN_S,
        ordinal=0,
        execution_source_closure=closure,
        validator_source_sha256=source_sha256,
    )
    assert validated["record"]["outcome"]["status"] == "failed"

    forged_record = dict(record)
    forged_record["outcome"] = {
        "all_stages_passed": True,
        "failures": [],
        "stage_statuses": {"arbitrary-self-hashed-stage": "passed"},
        "status": "completed",
    }
    forged = campaign.canonical_json_bytes(campaign._envelope(forged_record)) + b"\n"
    with pytest.raises(
        campaign.CampaignError,
        match="independent causal shard validation failed",
    ):
        campaign._validate_shard_bytes_independently(
            forged,
            design_id=campaign.DESIGN_S,
            ordinal=0,
            execution_source_closure=closure,
            validator_source_sha256=source_sha256,
        )


def test_subprocess_capture_is_disk_backed_bounded_and_timed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = campaign._execute_process(
        [
            sys.executable,
            "-I",
            "-c",
            "import sys; sys.stdout.buffer.write(b'ok')",
        ]
    )
    assert result.returncode == 0
    assert result.stdout == b"ok"
    assert result.stderr == b""

    monkeypatch.setattr(campaign, "MAX_RUNNER_STDOUT_BYTES", 4)
    with pytest.raises(campaign.CampaignError, match="exceeds custody limits"):
        campaign._execute_process(
            [
                sys.executable,
                "-I",
                "-c",
                "import sys; sys.stdout.buffer.write(b'12345')",
            ]
        )

    monkeypatch.setattr(campaign, "VERIFICATION_TIMEOUT_SECONDS", 1)
    with pytest.raises(campaign.CampaignError, match="exceeded 1 seconds"):
        campaign._execute_process(
            [sys.executable, "-I", "-c", "import time; time.sleep(2)"],
        )


def test_range_only_interface_is_bounded_and_design_specific(
    tmp_path: Path,
    fake_processes: FakeProcesses,
) -> None:
    root = _initialize(
        tmp_path,
        fake_processes,
        design_id=campaign.DESIGN_L,
    )
    help_text = campaign._argument_parser().format_help()
    assert "sentinel" in help_text
    assert "No sentinel" in help_text
    assert set(campaign._argument_parser()._subparsers._group_actions[0].choices) == {
        "initialize",
        "range",
        "audit",
    }
    with pytest.raises(campaign.CampaignError, match="sixteen"):
        campaign.execute_range(root, campaign.DESIGN_L, 0, 16)
    with pytest.raises(campaign.CampaignError, match="preflight contract"):
        campaign.execute_range(root, campaign.DESIGN_M, 0, 0)
    assert fake_processes.run_calls == 0


def test_success_writes_bound_completion_and_supports_resume(
    tmp_path: Path,
    fake_processes: FakeProcesses,
) -> None:
    root = _initialize(tmp_path, fake_processes)
    first = campaign.execute_range(root, campaign.DESIGN_M, 12, 13)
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
    assert completion["record"]["start_record_sha256"] == (start["record_sha256"])
    assert [item["publication"] for item in completion["record"]["shard_records"]] == [
        "written",
        "written",
    ]
    assert "elapsed" not in campaign.canonical_json_bytes(completion).decode()
    assert "seconds" not in campaign.canonical_json_bytes(completion).decode()
    second = campaign.execute_range(root, campaign.DESIGN_M, 12, 13)
    assert second["sequence"] == 1
    resumed = _receipt(
        root,
        "invocation-000001-completion.json",
        campaign.COMPLETION_SCHEMA,
    )
    assert [item["publication"] for item in resumed["record"]["shard_records"]] == [
        "resumed",
        "resumed",
    ]
    assert fake_processes.run_calls == 2


def test_nonzero_exit_aborts_and_permanently_refuses_reuse(
    tmp_path: Path,
    fake_processes: FakeProcesses,
) -> None:
    root = _initialize(tmp_path, fake_processes)
    fake_processes.behavior = "nonzero"
    with pytest.raises(campaign.CampaignError, match="abort receipt"):
        campaign.execute_range(root, campaign.DESIGN_M, 4, 4)
    abort = _receipt(
        root,
        "invocation-000000-abort.json",
        campaign.ABORT_SCHEMA,
    )
    assert abort["record"]["runner_exit_code"] == 7
    fake_processes.behavior = "success"
    prior_calls = fake_processes.run_calls
    with pytest.raises(campaign.CampaignError, match="permanent abort"):
        campaign.execute_range(root, campaign.DESIGN_M, 4, 4)
    assert fake_processes.run_calls == prior_calls
    assert (root / "lifecycle" / "poison.json").is_file()


def test_unmatched_start_and_foreign_files_fail_closed(
    tmp_path: Path,
    fake_processes: FakeProcesses,
) -> None:
    root = _initialize(tmp_path, fake_processes)
    fake_processes.behavior = "keyboard-interrupt"
    with pytest.raises(KeyboardInterrupt):
        campaign.execute_range(root, campaign.DESIGN_M, 9, 9)
    fake_processes.behavior = "success"
    prior_calls = fake_processes.run_calls
    with pytest.raises(campaign.CampaignError, match="unmatched start"):
        campaign.execute_range(root, campaign.DESIGN_M, 9, 9)
    assert fake_processes.run_calls == prior_calls
    assert (root / "lifecycle" / "poison.json").is_file()

    second = tmp_path / "foreign-campaign"
    campaign.initialize_campaign(second, campaign.DESIGN_S)
    (second / "shards" / "foreign.json").write_bytes(b"foreign\n")
    with pytest.raises(campaign.CampaignError, match="foreign file"):
        campaign.execute_range(second, campaign.DESIGN_S, 0, 0)
    assert (second / "lifecycle" / "poison.json").is_file()

    third = tmp_path / "foreign-root-campaign"
    campaign.initialize_campaign(third, campaign.DESIGN_S)
    (third / "untracked-outcome-material.json").write_bytes(b"foreign\n")
    prior_calls = fake_processes.run_calls
    with pytest.raises(campaign.CampaignError, match="campaign root"):
        campaign.execute_range(third, campaign.DESIGN_S, 0, 0)
    assert fake_processes.run_calls == prior_calls


def test_symlink_and_environment_drift_poison_without_runner_launch(
    tmp_path: Path,
    fake_processes: FakeProcesses,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _initialize(tmp_path, fake_processes)
    expected = campaign.REQUIRED_PROCESS_ENVIRONMENT["OMP_NUM_THREADS"]
    monkeypatch.setenv("OMP_NUM_THREADS", "9")
    with pytest.raises(campaign.CampaignError, match="permanently poisoned"):
        campaign.execute_range(root, campaign.DESIGN_M, 0, 0)
    poison = _receipt(root, "poison.json", campaign.POISON_SCHEMA)
    assert "required_process_environment" in poison["record"]["differences"]
    monkeypatch.setenv("OMP_NUM_THREADS", expected)
    assert fake_processes.run_calls == 0

    symlink_root = tmp_path / "symlink-campaign"
    campaign.initialize_campaign(symlink_root, campaign.DESIGN_S)
    target = tmp_path / "foreign-target"
    target.write_bytes(b"foreign\n")
    link = symlink_root / "shards" / "s-restricted-fixed-state-outcome-0000.json"
    link.write_bytes(b"symlink-placeholder\n")
    path_type = type(link)
    real_lstat = path_type.lstat
    stat_result_type = type(real_lstat(link))

    def synthetic_symlink_lstat(path: Path) -> Any:
        info = real_lstat(path)
        if path == link:
            values = list(info)
            values[0] = stat.S_IFLNK | 0o777
            return stat_result_type(values)
        return info

    monkeypatch.setattr(path_type, "lstat", synthetic_symlink_lstat)
    with pytest.raises(campaign.CampaignError, match="symlink"):
        campaign.execute_range(symlink_root, campaign.DESIGN_S, 0, 0)


def test_context_reverification_failure_permanently_poisons(
    tmp_path: Path,
    fake_processes: FakeProcesses,
) -> None:
    root = _initialize(tmp_path, fake_processes)
    fake_processes.behavior = "package-failure"
    with pytest.raises(campaign.CampaignError, match="reverification failed"):
        campaign.execute_range(root, campaign.DESIGN_M, 0, 0)
    poison = _receipt(root, "poison.json", campaign.POISON_SCHEMA)
    assert poison["record"]["reason"] == "context-reverification-failure"
    assert "context_reverification" in poison["record"]["differences"]
    assert fake_processes.run_calls == 0

    fake_processes.behavior = "success"
    with pytest.raises(campaign.CampaignError, match="permanently poisoned"):
        campaign.execute_range(root, campaign.DESIGN_M, 0, 0)
    assert fake_processes.run_calls == 0


@pytest.mark.parametrize(
    "behavior",
    ["missing-shard", "wrong-ordinal", "noncanonical"],
)
def test_invalid_success_aborts_campaign(
    tmp_path: Path,
    fake_processes: FakeProcesses,
    behavior: str,
) -> None:
    root = _initialize(tmp_path, fake_processes)
    fake_processes.behavior = behavior
    with pytest.raises(campaign.CampaignError):
        campaign.execute_range(root, campaign.DESIGN_M, 20, 20)
    abort = _receipt(
        root,
        "invocation-000000-abort.json",
        campaign.ABORT_SCHEMA,
    )
    assert abort["record"]["reason"] == ("invalid-exit-zero-runner-output-or-shards")


def test_complete_audit_requires_exact_registered_denominator(
    tmp_path: Path,
    fake_processes: FakeProcesses,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    counts = dict(campaign.CELL_COUNTS)
    counts[campaign.DESIGN_L] = 2
    modes = [
        {
            **mode,
            **(
                {"cell_count": 2, "verified_plan_cell_count": 2}
                if mode["design_id"] == campaign.DESIGN_L
                else {}
            ),
        }
        for mode in campaign.RUNNER_MODES
    ]
    monkeypatch.setattr(campaign, "CELL_COUNTS", counts)
    monkeypatch.setattr(campaign, "RUNNER_MODES", modes)
    root = _initialize(
        tmp_path,
        fake_processes,
        design_id=campaign.DESIGN_L,
    )
    campaign.execute_range(root, campaign.DESIGN_L, 0, 0)
    with pytest.raises(campaign.CampaignError, match="exact registered"):
        campaign.audit_campaign(root, campaign.DESIGN_L)
    campaign.execute_range(root, campaign.DESIGN_L, 1, 1)
    audit = campaign.audit_campaign(root, campaign.DESIGN_L)
    assert audit["matrix_complete"] is True
    assert audit["registered_denominator"] == 2
    assert audit["shard_count"] == 2
    assert audit["all_stages_passed_not_implied"] is True
    assert audit["administrative_timing_omitted_and_scientifically_ineligible"] is True
