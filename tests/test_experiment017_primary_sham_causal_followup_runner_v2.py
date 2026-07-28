"""Outcome-free tests for the privacy-safe Experiment 017 causal runner v2."""

from __future__ import annotations

import ast
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import shutil
from typing import Any

import pytest

from tools import (
    build_experiment017_primary_sham_causal_followup_protocol_v2 as protocol_builder,
)
from tools import (
    run_experiment017_primary_sham_causal_followups_v2 as runner,
)
from tools import (
    verify_experiment017_masked_execution_preflight_v2 as preflight,
)
from tools import (
    verify_experiment017_primary_sham_causal_followup_protocol_v2 as protocol_verifier,
)


ROOT = Path(__file__).resolve().parents[1]
PLAN_HASHES = {
    runner.DESIGN_S: (
        "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"
    ),
    runner.DESIGN_M: (
        "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
    ),
    runner.DESIGN_L: (
        "1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab"
    ),
    runner.DESIGN_L_NEW_SHAM: (
        "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
    ),
}
RETAINED_OUTCOME_FREE_V2_CONTROLS = (
    runner.PROTOCOL_PATH,
    runner.PROTOCOL_RECEIPT_PATH,
    runner.DISCLOSURE_PATH,
    runner.MASKED_PREFLIGHT_RECEIPT_PATH,
)
FORBIDDEN_PRODUCTION_CUSTODY_ARTIFACTS = (
    runner.EXPERIMENT / "primary_sham_causal_execution_package_v2.json",
    (
        runner.EXPERIMENT
        / "primary_sham_causal_execution_package_external_anchor_v1.json"
    ),
    (
        runner.EXPERIMENT
        / "primary_sham_causal_execution_package_external_anchor_v2.json"
    ),
)


@dataclass(frozen=True)
class IsolatedCampaign:
    """Fully verified safe artifacts without production retention."""

    root: Path
    layout: runner.RunnerLayout
    context: dict[str, Any]
    readiness: dict[str, Any]
    closure: dict[str, Any]
    snapshot: dict[Path, bytes]
    protocol_bytes: bytes
    receipt_bytes: bytes
    preflight_bytes: bytes


def _artifact_path(root: Path, relative: object) -> Path:
    return root.joinpath(*relative.parts)


def _disclosure_bytes() -> bytes:
    record = protocol_verifier._expected_disclosure_record()
    envelope = {
        "record": record,
        "record_sha256": protocol_verifier.sha256_record(record),
        "record_sha256_scope": protocol_verifier.ENVELOPE_SCOPE,
    }
    raw = protocol_verifier.canonical_json_bytes(envelope) + b"\n"
    assert len(raw) == 6012
    assert hashlib.sha256(raw).hexdigest() == runner.DISCLOSURE_FILE_SHA256
    assert envelope["record_sha256"] == runner.DISCLOSURE_RECORD_SHA256
    return raw


def _write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _copy_protocol_inputs(root: Path) -> None:
    for relative in (
        protocol_builder.MANIFEST_RELATIVE_PATH,
        protocol_builder.ANALYSIS_RELATIVE_PATH,
        protocol_builder.CUSTODY_RELATIVE_PATH,
        protocol_builder.EXECUTION_POLICY_RELATIVE_PATH,
    ):
        source = _artifact_path(ROOT, relative)
        target = _artifact_path(root, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    _write_bytes(
        _artifact_path(root, protocol_builder.DISCLOSURE_RELATIVE_PATH),
        _disclosure_bytes(),
    )


def _materialize_isolated_campaign(root: Path) -> IsolatedCampaign:
    _copy_protocol_inputs(root)
    protocol_layout = protocol_builder.ProtocolBuildLayout(root=root.resolve())
    protocol_bytes = protocol_builder.build_protocol_candidate_bytes(protocol_layout)
    _write_bytes(
        _artifact_path(root, runner.PROTOCOL_RELATIVE_PATH),
        protocol_bytes,
    )

    verification_layout = protocol_verifier.ProtocolVerificationLayout(
        root=root.resolve()
    )
    receipt_bytes = protocol_verifier.build_verification_candidate_bytes(
        verification_layout
    )
    _write_bytes(
        _artifact_path(root, runner.PROTOCOL_RECEIPT_RELATIVE_PATH),
        receipt_bytes,
    )

    preflight_layout = preflight.PreflightLayout(
        repository_root=ROOT.resolve(),
        artifact_root=root.resolve(),
    )
    preflight_bytes = preflight.build_preflight_candidate_bytes(preflight_layout)
    _write_bytes(
        _artifact_path(root, runner.MASKED_PREFLIGHT_RECEIPT_RELATIVE_PATH),
        preflight_bytes,
    )

    layout = runner.RunnerLayout(
        repository_root=ROOT.resolve(),
        artifact_root=root.resolve(),
    )
    context = runner.load_causal_context(layout)
    readiness = runner.verify_masked_execution_preflight(layout)
    closure, snapshot = runner.snapshot_execution_sources(readiness, layout)
    return IsolatedCampaign(
        root=root,
        layout=layout,
        context=context,
        readiness=readiness,
        closure=closure,
        snapshot=snapshot,
        protocol_bytes=protocol_bytes,
        receipt_bytes=receipt_bytes,
        preflight_bytes=preflight_bytes,
    )


@pytest.fixture(scope="module")
def campaign(tmp_path_factory: pytest.TempPathFactory) -> IsolatedCampaign:
    root = tmp_path_factory.mktemp("experiment017-runner-v2-layout").resolve()
    return _materialize_isolated_campaign(root)


def _fixed_closure() -> dict[str, Any]:
    environment = {
        "environment_sha256": "1" * 64,
        "schema": "test-deterministic-runtime-environment",
    }
    return {
        "closure_sha256": "2" * 64,
        "closure_sha256_scope": "test-fixed-authority",
        "file_count": 0,
        "files": [],
        "runtime_environment": environment,
    }


def _fixed_readiness() -> dict[str, Any]:
    return {
        "receipt_file_sha256": "3" * 64,
        "record": {
            "adapter": {"cell_count": runner.CELL_COUNTS[runner.DESIGN_M]},
            "execution_census": {
                "certifier_invocation_count": 0,
                "frozen_masked_outcome_count": 0,
                "gate_evaluation_count": 0,
                "gate_instantiation_count": 0,
                "masked_producer_invocation_count": 0,
                "solver_invocation_count": 0,
            },
            "gate_identity": {"sha256": "4" * 64},
            "source_binding": {"source_binding_sha256": "5" * 64},
        },
        "record_sha256": "6" * 64,
        "status": "masked-execution-preflight-v2-ready-outcomes-unobserved",
    }


def _failed_outcome(message: str) -> dict[str, Any]:
    return {
        "all_stages_passed": False,
        "failures": [
            {
                "exception_message": message,
                "exception_type": "builtins.RuntimeError",
                "phase": "fixed-tree-exhaustive-solve",
            }
        ],
        "stage_statuses": {
            "registered-input-reconstruction": "passed",
            "fixed-tree-context-reconstruction": "passed",
            "fixed-tree-exhaustive-solve": "failed",
            "fixed-tree-optimality-and-verification": "not-attempted",
            "structural-prediction-check": "not-attempted",
        },
        "status": "failed",
    }


def _forbid_execution(*_args: object, **_kwargs: object) -> object:
    raise AssertionError("an outcome executor was reached before all gates passed")


def test_retained_v2_controls_are_outcome_free_and_custody_is_absent() -> None:
    assert all(
        path.is_file() and not path.is_symlink()
        for path in RETAINED_OUTCOME_FREE_V2_CONTROLS
    )
    assert runner.PROTOCOL_PATH.read_bytes() == (
        protocol_builder.build_protocol_candidate_bytes(
            protocol_builder.ProtocolBuildLayout(root=ROOT.resolve())
        )
    )
    assert runner.PROTOCOL_RECEIPT_PATH.read_bytes() == (
        protocol_verifier.build_verification_candidate_bytes(
            protocol_verifier.ProtocolVerificationLayout(root=ROOT.resolve())
        )
    )
    assert runner.DISCLOSURE_PATH.read_bytes() == _disclosure_bytes()
    assert runner.MASKED_PREFLIGHT_RECEIPT_PATH.read_bytes() == (
        preflight.build_preflight_candidate_bytes(
            preflight.PreflightLayout(
                repository_root=ROOT.resolve(),
                artifact_root=ROOT.resolve(),
            )
        )
    )
    assert all(
        not path.exists() and not path.is_symlink()
        for path in FORBIDDEN_PRODUCTION_CUSTODY_ARTIFACTS
    )


def test_isolated_artifacts_reproduce_byte_identically(
    campaign: IsolatedCampaign,
) -> None:
    protocol_layout = protocol_builder.ProtocolBuildLayout(root=campaign.root)
    verification_layout = protocol_verifier.ProtocolVerificationLayout(
        root=campaign.root
    )
    preflight_layout = preflight.PreflightLayout(
        repository_root=ROOT.resolve(),
        artifact_root=campaign.root,
    )
    assert (
        protocol_builder.build_protocol_candidate_bytes(protocol_layout)
        == campaign.protocol_bytes
    )
    assert (
        protocol_verifier.build_verification_candidate_bytes(verification_layout)
        == campaign.receipt_bytes
    )
    assert (
        preflight.build_preflight_candidate_bytes(preflight_layout)
        == campaign.preflight_bytes
    )
    assert hashlib.sha256(campaign.protocol_bytes).hexdigest() == (
        runner.PROTOCOL_FILE_SHA256
    )
    assert hashlib.sha256(campaign.receipt_bytes).hexdigest() == (
        runner.PROTOCOL_RECEIPT_FILE_SHA256
    )
    assert hashlib.sha256(_disclosure_bytes()).hexdigest() == (
        runner.DISCLOSURE_FILE_SHA256
    )


def test_dry_plan_bytes_and_authority_are_deterministic_and_exact(
    campaign: IsolatedCampaign,
) -> None:
    closure = _fixed_closure()
    readiness = _fixed_readiness()
    summary = runner.dry_plan_summary(campaign.context, closure, readiness)
    expected_modes = [
        {
            "cell_count": runner.CELL_COUNTS[design_id],
            "design_id": design_id,
            "execution_status": runner.EXECUTION_STATUS[design_id],
            "plan_sha256": PLAN_HASHES[design_id],
            "protocol_design_key": runner.PROTOCOL_DESIGN_KEY[design_id],
            "verified_plan_cell_count": runner.CELL_COUNTS[design_id],
        }
        for design_id in runner.DESIGN_ORDER
    ]
    expected = {
        "claim_boundary": runner.CLAIM_BOUNDARY,
        "execution_modes": expected_modes,
        "execution_source_closure": closure,
        "masked_execution_readiness": {
            "execution_census": readiness["record"]["execution_census"],
            "gate_identity_sha256": "4" * 64,
            "outcomes_observed": False,
            "receipt_file_sha256": "3" * 64,
            "record_sha256": "6" * 64,
            "source_binding_sha256": "5" * 64,
            "status": readiness["status"],
            "validated_spec_template_count": 1120,
        },
        "pair_custody": runner.PAIR_CUSTODY,
        "protocol_file_sha256": runner.PROTOCOL_FILE_SHA256,
        "protocol_sha256": runner.PROTOCOL_SHA256,
        "status": "causal-followup-dry-plan-verified",
    }
    assert summary == expected
    first = runner.canonical_json_bytes(summary)
    second = runner.canonical_json_bytes(
        runner.dry_plan_summary(campaign.context, closure, readiness)
    )
    assert first == second == runner.canonical_json_bytes(expected)
    assert b'"outcome":' not in first
    assert b'"outcomes":' not in first


def test_runtime_closure_is_exactly_66_files_and_preflight_authorized(
    campaign: IsolatedCampaign,
) -> None:
    closure = campaign.closure
    files = closure["files"]
    paths = [item["path"] for item in files]
    preflight_files = campaign.readiness["record"]["source_binding"]["files"]
    preflight_paths = [item["path"] for item in preflight_files]
    receipt_path = runner.MASKED_PREFLIGHT_RECEIPT_RELATIVE_PATH.as_posix()

    assert closure["file_count"] == len(files) == len(campaign.snapshot) == 66
    assert len(preflight_files) == 65
    assert campaign.readiness["record"]["source_binding"]["file_count"] == 65
    assert paths == sorted(paths)
    assert len(paths) == len(set(paths))
    assert set(paths) == set(preflight_paths) | {receipt_path}
    assert receipt_path not in preflight_paths
    assert closure["closure_sha256"] == runner.sha256_record(
        {
            "files": files,
            "runtime_environment": closure["runtime_environment"],
        }
    )
    summary = runner.dry_plan_summary(
        campaign.context,
        closure,
        campaign.readiness,
    )
    assert summary["execution_source_closure"] == closure
    assert (
        summary["masked_execution_readiness"]["source_binding_sha256"]
        == (campaign.readiness["record"]["source_binding"]["source_binding_sha256"])
    )


def test_four_scientific_plans_keep_hashes_order_and_3360_cell_census(
    campaign: IsolatedCampaign,
) -> None:
    observed: list[tuple[str, int]] = []
    for design_id in runner.DESIGN_ORDER:
        plan = runner._mode_plan(campaign.context, design_id)
        cells = plan["cells"]
        assert PLAN_HASHES[design_id] == runner.PLAN_SHA256[design_id]
        assert len(cells) == runner.CELL_COUNTS[design_id]
        assert [cell["ordinal"] for cell in cells] == list(range(len(cells)))
        assert len({runner._cell_sha256(design_id, cell) for cell in cells}) == len(
            cells
        )
        observed.extend((design_id, cell["ordinal"]) for cell in cells)

    assert len(observed) == sum(runner.CELL_COUNTS.values()) == 3360
    assert len(set(observed)) == 3360
    assert observed[0] == (runner.DESIGN_S, 0)
    assert observed[-1] == (runner.DESIGN_L_NEW_SHAM, 559)

    masked = runner._mode_plan(campaign.context, runner.DESIGN_M)["cells"]
    assert Counter(cell["masked_condition"] for cell in masked) == {
        "main-A0": 560,
        "sham-S0": 560,
    }
    restricted = runner._mode_plan(campaign.context, runner.DESIGN_S)
    assert restricted["state_order"] == list(runner.STATE_ORDER)


def test_v2_protocol_receipt_preflight_and_disclosure_bindings_are_exact(
    campaign: IsolatedCampaign,
) -> None:
    protocol = json.loads(campaign.protocol_bytes)["protocol"]
    receipt = json.loads(campaign.receipt_bytes)
    disclosure = json.loads(_disclosure_bytes())
    preflight_envelope = json.loads(campaign.preflight_bytes)
    preflight_record = preflight_envelope["record"]

    assert protocol["version"] == runner.PROTOCOL_VERSION == 2
    assert protocol["schema"] == runner.PROTOCOL_SCHEMA
    assert receipt["record"]["version"] == 2
    assert receipt["record_sha256"] == runner.PROTOCOL_RECEIPT_RECORD_SHA256
    assert receipt["record"]["protocol_file_sha256"] == runner.PROTOCOL_FILE_SHA256
    assert receipt["record"]["protocol_sha256"] == runner.PROTOCOL_SHA256
    assert disclosure["record_sha256"] == runner.DISCLOSURE_RECORD_SHA256
    assert disclosure["record"]["version"] == 1
    assert preflight_record["version"] == runner.VERSION == 2
    assert preflight_record["protocol"] == {
        "file_sha256": runner.PROTOCOL_FILE_SHA256,
        "receipt_file_sha256": runner.PROTOCOL_RECEIPT_FILE_SHA256,
        "sha256": runner.PROTOCOL_SHA256,
        "verifier_source_sha256": runner.PROTOCOL_VERIFIER_SOURCE_SHA256,
    }
    assert (
        preflight_record["campaign_a_custody"]["disclosure_file_sha256"]
        == runner.DISCLOSURE_FILE_SHA256
    )
    assert (
        preflight_record["campaign_a_custody"]["disclosure_record_sha256"]
        == runner.DISCLOSURE_RECORD_SHA256
    )
    assert (
        preflight_record["campaign_a_custody"]["raw_lifecycle_receipt_read_count"] == 0
    )
    assert preflight_record["campaign_a_custody"]["raw_outcome_shard_read_count"] == 0
    assert set(preflight_record["execution_census"].values()) == {0}
    assert campaign.readiness["status"] == (
        "masked-execution-preflight-v2-ready-outcomes-unobserved"
    )


@pytest.mark.parametrize(
    "relative",
    (
        runner.DISCLOSURE_RELATIVE_PATH,
        runner.PROTOCOL_RELATIVE_PATH,
        runner.PROTOCOL_RECEIPT_RELATIVE_PATH,
        runner.MASKED_PREFLIGHT_RECEIPT_RELATIVE_PATH,
    ),
    ids=("disclosure", "protocol", "protocol-receipt", "masked-preflight"),
)
@pytest.mark.parametrize("mutation", ("missing", "tampered"))
def test_missing_or_tampered_safe_artifact_fails_before_output_or_execution(
    campaign: IsolatedCampaign,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    relative: object,
    mutation: str,
) -> None:
    root = tmp_path / f"{mutation}-campaign"
    shutil.copytree(campaign.root, root)
    target = _artifact_path(root, relative)
    if mutation == "missing":
        target.unlink()
    else:
        raw = bytearray(target.read_bytes())
        raw[len(raw) // 2] ^= 1
        target.write_bytes(raw)

    layout = runner.RunnerLayout(
        repository_root=ROOT.resolve(),
        artifact_root=root.resolve(),
    )
    monkeypatch.setattr(runner, "production_layout", lambda: layout)
    monkeypatch.setattr(runner, "_execute_design_cell", _forbid_execution)
    output = tmp_path / "must-not-exist"

    assert (
        runner.main(
            [
                "run",
                "--design-id",
                runner.DESIGN_S,
                "--ordinal",
                "0",
                "--output-dir",
                str(output),
            ]
        )
        == 1
    )
    assert not output.exists()


def test_source_drift_fails_before_output_or_execution(
    campaign: IsolatedCampaign,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "source-membership-drift"
    shutil.copytree(campaign.root, root)
    added_source = root / "tests" / "unregistered-runtime-source.py"
    _write_bytes(added_source, b"# unregistered source membership drift\n")
    layout = runner.RunnerLayout(
        repository_root=ROOT.resolve(),
        artifact_root=root.resolve(),
    )
    original_paths = runner._execution_source_paths

    def drifted_paths(
        selected: runner.RunnerLayout | None = None,
    ) -> tuple[Path, ...]:
        paths = (*original_paths(selected), added_source.resolve())
        return tuple(
            sorted(
                paths,
                key=lambda path: runner._relative_source_path(path, layout),
            )
        )

    monkeypatch.setattr(runner, "production_layout", lambda: layout)
    monkeypatch.setattr(runner, "_execution_source_paths", drifted_paths)
    monkeypatch.setattr(runner, "_execute_design_cell", _forbid_execution)
    output = tmp_path / "must-not-exist"
    assert (
        runner.main(
            [
                "run",
                "--design-id",
                runner.DESIGN_S,
                "--ordinal",
                "0",
                "--output-dir",
                str(output),
            ]
        )
        == 1
    )
    assert not output.exists()


def test_cli_plan_emits_only_deterministic_outcome_free_bytes(
    campaign: IsolatedCampaign,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    closure = _fixed_closure()
    readiness = _fixed_readiness()
    snapshot: dict[Path, bytes] = {}
    monkeypatch.setattr(runner, "load_causal_context", lambda: campaign.context)
    monkeypatch.setattr(
        runner,
        "verify_masked_execution_preflight",
        lambda: readiness,
    )
    monkeypatch.setattr(
        runner,
        "snapshot_execution_sources",
        lambda _readiness: (closure, snapshot),
    )
    monkeypatch.setattr(
        runner,
        "_assert_execution_context_unchanged",
        lambda _snapshot, _environment: None,
    )
    monkeypatch.setattr(runner, "_execute_design_cell", _forbid_execution)

    assert runner.main(["plan"]) == 0
    captured = capsys.readouterr()
    expected = runner.canonical_json_bytes(
        runner.dry_plan_summary(campaign.context, closure, readiness)
    ).decode("ascii")
    assert captured.out == expected
    assert captured.err == ""
    parsed = json.loads(captured.out)
    assert parsed["status"] == "causal-followup-dry-plan-verified"
    assert parsed["masked_execution_readiness"]["outcomes_observed"] is False


def test_cli_run_is_bounded_to_at_most_16_ordinals(
    campaign: IsolatedCampaign,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[tuple[str, tuple[int, ...], Path]] = []

    def fake_run(
        _context: object,
        design_id: str,
        ordinals: object,
        *,
        output_dir: Path,
    ) -> list[dict[str, Any]]:
        calls.append((design_id, tuple(ordinals), output_dir))
        return []

    monkeypatch.setattr(runner, "load_causal_context", lambda: campaign.context)
    monkeypatch.setattr(runner, "run_ordinals", fake_run)
    output = tmp_path / "bounded-output"
    argv = [
        "run",
        "--design-id",
        runner.DESIGN_M,
        "--start-ordinal",
        "0",
        "--end-ordinal",
        "15",
        "--output-dir",
        str(output),
    ]
    assert runner.main(argv) == 0
    assert calls == [(runner.DESIGN_M, tuple(range(16)), output)]
    assert json.loads(capsys.readouterr().out)["status"] == (
        "completed-bounded-causal-run"
    )

    argv[argv.index("15")] = "16"
    assert runner.main(argv) == 1
    assert len(calls) == 1
    assert "selection must contain 1-16 ordinals" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("kwargs", "match"),
    (
        (
            {
                "ordinal": 0,
                "start_ordinal": 0,
                "end_ordinal": 0,
                "cell_count": 1120,
            },
            "cannot be combined",
        ),
        (
            {
                "ordinal": None,
                "start_ordinal": None,
                "end_ordinal": None,
                "cell_count": 1120,
            },
            "requires --ordinal",
        ),
        (
            {
                "ordinal": None,
                "start_ordinal": 1,
                "end_ordinal": 0,
                "cell_count": 1120,
            },
            "range is reversed",
        ),
        (
            {
                "ordinal": None,
                "start_ordinal": 0,
                "end_ordinal": 16,
                "cell_count": 1120,
            },
            "1-16 ordinals",
        ),
        (
            {
                "ordinal": 1120,
                "start_ordinal": None,
                "end_ordinal": None,
                "cell_count": 1120,
            },
            "1-16 ordinals",
        ),
    ),
)
def test_selector_rejects_every_unbounded_or_ambiguous_shape(
    kwargs: dict[str, Any],
    match: str,
) -> None:
    with pytest.raises(runner.CausalFollowupRunnerError, match=match):
        runner._select_ordinals(**kwargs)


def test_no_clobber_resume_requires_a_fresh_byte_exact_replay(
    campaign: IsolatedCampaign,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closure = _fixed_closure()
    message = "retained synthetic failure"
    call_count = 0

    def fake_execute(
        _context: object,
        _design_id: object,
        _cell: object,
        _execution_closure: object,
    ) -> dict[str, Any]:
        nonlocal call_count
        call_count += 1
        return _failed_outcome(message)

    monkeypatch.setattr(
        runner,
        "verify_masked_execution_preflight",
        _fixed_readiness,
    )
    monkeypatch.setattr(
        runner,
        "snapshot_execution_sources",
        lambda _readiness: (closure, {}),
    )
    monkeypatch.setattr(
        runner,
        "_assert_execution_context_unchanged",
        lambda _snapshot, _environment: None,
    )
    monkeypatch.setattr(runner, "_execute_design_cell", fake_execute)

    first = runner.run_ordinals(
        campaign.context,
        runner.DESIGN_S,
        (0,),
        output_dir=tmp_path,
    )
    second = runner.run_ordinals(
        campaign.context,
        runner.DESIGN_S,
        (0,),
        output_dir=tmp_path,
    )
    assert call_count == 2
    assert first[0]["publication"] == "written"
    assert second[0]["publication"] == "resumed"
    path = Path(second[0]["path"])
    envelope = json.loads(path.read_bytes())
    record = envelope["record"]
    assert envelope["record_sha256"] == runner.sha256_record(record)
    assert record["version"] == 2
    assert record["protocol_file_sha256"] == runner.PROTOCOL_FILE_SHA256
    assert record["protocol_verification_file_sha256"] == (
        runner.PROTOCOL_RECEIPT_FILE_SHA256
    )

    message = "different freshly replayed failure"
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="freshly replayed outcome",
    ):
        runner.run_ordinals(
            campaign.context,
            runner.DESIGN_S,
            (0,),
            output_dir=tmp_path,
        )
    assert call_count == 3


def test_plan_and_snapshot_read_no_raw_diagnostics_or_outcomes(
    campaign: IsolatedCampaign,
) -> None:
    retained_before = {
        path: path.read_bytes() for path in RETAINED_OUTCOME_FREE_V2_CONTROLS
    }
    before = {
        path.relative_to(campaign.root).as_posix()
        for path in campaign.root.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    runner.dry_plan_summary(
        campaign.context,
        campaign.closure,
        campaign.readiness,
    )
    after = {
        path.relative_to(campaign.root).as_posix()
        for path in campaign.root.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    assert after == before
    source_paths = [item["path"] for item in campaign.closure["files"]]
    assert not any("diag" + "nostics" in Path(path).parts for path in source_paths)
    assert not any("/shards/" in path for path in source_paths)
    assert not any("causal-followup-outcome-" in path for path in source_paths)
    assert {
        path: path.read_bytes() for path in RETAINED_OUTCOME_FREE_V2_CONTROLS
    } == retained_before
    assert all(
        not path.exists() and not path.is_symlink()
        for path in FORBIDDEN_PRODUCTION_CUSTODY_ARTIFACTS
    )


def test_runner_source_has_only_plan_and_bounded_run_cli() -> None:
    source = Path(runner.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    string_literals = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    parser = runner._argument_parser()
    assert parser.parse_args(["plan"]).command == "plan"
    with pytest.raises(SystemExit):
        parser.parse_args(["full"])
    assert "--full" not in string_literals
    assert "run-all" not in string_literals
    forbidden_diagnostics = "/".join(
        (
            "diag" + "nostics",
            "experiment017-primary-sham-local-windows-" + "campaign-a-v1",
        )
    )
    assert forbidden_diagnostics not in string_literals
