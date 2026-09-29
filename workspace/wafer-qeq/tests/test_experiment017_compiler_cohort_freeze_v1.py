"""Non-vacuous tests for the prospective Experiment 017 compiler cohort."""

from __future__ import annotations

import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tools import build_experiment017_compiler_cohort_freeze_v1 as builder
from tools import verify_experiment017_compiler_cohort_freeze_v1 as verifier


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "017_a2_critical_pair_development"
FREEZE_PATH = EXPERIMENT / "compiler_cohort_freeze_v1.json"
RECEIPT_PATH = EXPERIMENT / "compiler_cohort_freeze_verification_v1.json"
BUILDER_PATH = ROOT / "tools" / "build_experiment017_compiler_cohort_freeze_v1.py"
VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_compiler_cohort_freeze_v1.py"
)

FREEZE_FILE_SHA256 = (
    "27ad7b115601184b55e33579f7177efdb88e0b14d9e024a0d27ad198c3ff845f"
)
FREEZE_SHA256 = (
    "19690a6855ddbdc773e0ad4576361e5a95dbfd3ff5197a2a800d981c8482b429"
)
RECEIPT_FILE_SHA256 = (
    "acbf2134aaafd2ec44582bc5f25c9b761af3e73a99fd9f53dab81069ee3e72c8"
)
BUILDER_SOURCE_SHA256 = (
    "f4b09524ec60bd5ba721de4be4d20920ddf93175738532238d666473d800be40"
)
VERIFIER_SOURCE_SHA256 = (
    "07247f535aafefcca80df4ba7628dfb044d21312021dc7dc0c0e8820a45986f1"
)
SENTINEL_ORDINALS = [0, 1, 78, 79, 146, 147, 204, 205]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def envelope() -> dict[str, Any]:
    return json.loads(FREEZE_PATH.read_text(encoding="ascii"))


@pytest.fixture(scope="module")
def freeze(envelope: dict[str, Any]) -> dict[str, Any]:
    return envelope["freeze"]


def test_exact_artifact_source_and_receipt_identities(
    envelope: dict[str, Any],
) -> None:
    assert _sha256(FREEZE_PATH) == FREEZE_FILE_SHA256
    assert envelope["freeze_sha256"] == FREEZE_SHA256
    assert builder.sha256_record(envelope["freeze"]) == FREEZE_SHA256
    assert verifier.FREEZE_FILE_SHA256 == FREEZE_FILE_SHA256
    assert verifier.FREEZE_SHA256 == FREEZE_SHA256
    assert _sha256(RECEIPT_PATH) == RECEIPT_FILE_SHA256
    assert _sha256(BUILDER_PATH) == BUILDER_SOURCE_SHA256
    assert _sha256(VERIFIER_PATH) == VERIFIER_SOURCE_SHA256


def test_builder_reconstructs_exact_freeze_without_outcomes(
    tmp_path: Path,
) -> None:
    rebuilt = builder.build_freeze()
    rebuilt_bytes = builder.canonical_json_bytes(rebuilt) + b"\n"
    assert rebuilt_bytes == FREEZE_PATH.read_bytes()
    target = tmp_path / "freeze.json"
    assert builder.write_freeze(target) == rebuilt
    assert target.read_bytes() == rebuilt_bytes
    assert builder.write_freeze(target) == rebuilt


def test_independent_verifier_matches_no_clobber_receipt(
    tmp_path: Path,
) -> None:
    observed = verifier.verify()
    expected = json.loads(RECEIPT_PATH.read_text(encoding="ascii"))
    assert observed == expected
    assert observed["status"] == "verified"
    assert observed["total_frozen_base_records"] == 490
    assert observed["zero_edge_control_member_count"] == 6
    target = tmp_path / "receipt.json"
    verifier._write_no_clobber(target, observed)
    verifier._write_no_clobber(target, observed)
    target.write_bytes(b"{}\n")
    with pytest.raises(
        verifier.CohortVerificationError,
        match="exists with different bytes",
    ):
        verifier._write_no_clobber(target, observed)


def test_current_plan_union_is_complete_and_deduplicated(
    freeze: dict[str, Any],
) -> None:
    source = freeze["base_membership"]["current_sham_enabled_plan"]
    members = source["members"]
    assert source["source_cell_count"] == 560
    assert source["source_plan_sha256"] == verifier.CURRENT_PLAN_SHA256
    assert source["count"] == len(members) == 292
    assert [item["ordinal"] for item in members] == sorted(
        item["ordinal"] for item in members
    )
    assert len({item["ordinal"] for item in members}) == 292
    reasons = Counter(
        reason for item in members for reason in item["selection_reasons"]
    )
    assert reasons == {
        "frozen-sentinel": 8,
        "confirmatory-core-complete-census": 192,
        "exact-legacy-alias-negative-control-complete-census": 160,
    }
    selected = {item["ordinal"]: item for item in members}
    assert set(SENTINEL_ORDINALS) <= set(selected)
    assert all(
        "frozen-sentinel" in selected[ordinal]["selection_reasons"]
        for ordinal in SENTINEL_ORDINALS
    )


def test_restricted_core_uses_every_distinct_topology_once_at_lowest_ordinal(
    freeze: dict[str, Any],
) -> None:
    source = freeze["base_membership"]["restricted_fixed_state_core"]
    members = source["members"]
    assert source["source_cell_count"] == 1120
    assert source["source_plan_sha256"] == verifier.RESTRICTED_PLAN_SHA256
    assert source["count"] == len(members) == 192
    assert len({item["topology_key_sha256"] for item in members}) == 192
    assert [item["ordinal"] for item in members] == sorted(
        item["ordinal"] for item in members
    )
    causal = json.loads(builder.CAUSAL_PATH.read_text(encoding="ascii"))
    cells = causal["protocol"]["designs"]["restricted_four_state_sham"]["cells"]
    core = [item for item in cells if item["confirmatory_core_member"] is True]
    assert len(core) == 384
    for member in members:
        matches = [
            item
            for item in core
            if verifier.sha256_record(
                {
                    "main_benchmark_fixed_tree_sha256": item[
                        "main_benchmark_fixed_tree_sha256"
                    ],
                    "sham_fixed_tree_sha256": item["sham_fixed_tree_sha256"],
                }
            )
            == member["topology_key_sha256"]
        ]
        assert member["ordinal"] == min(item["ordinal"] for item in matches)


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])
    return modules


def test_builder_and_verifier_are_stdlib_and_never_name_shard_inputs(
    freeze: dict[str, Any],
) -> None:
    allowed = {
        "__future__",
        "argparse",
        "collections",
        "hashlib",
        "json",
        "os",
        "pathlib",
        "re",
        "tempfile",
        "typing",
    }
    for path in (BUILDER_PATH, VERIFIER_PATH):
        assert _imported_modules(path) <= allowed
        source = path.read_text(encoding="utf-8")
        assert 'ROOT / "diagnostics"' not in source
        assert "CAMPAIGN_A_ROOT" not in source
        assert "waferqeq_compiler" not in source
    inputs = freeze["freeze_boundary"]["builder_input_paths"]
    assert len(inputs) == 8
    assert all(not path.startswith("diagnostics/") for path in inputs)
    assert freeze["claim_boundary"] == {
        "compiler_executed": False,
        "compiler_success_rate_known": False,
        "fabric_simulator_executed": False,
        "optimizer_outcomes_used_for_membership": False,
        "physical_wse3_executed": False,
        "scientific_outcome_values_inspected_by_builder": False,
        "structural_lowering_outcomes_used_for_base_membership": False,
    }


def test_additive_rule_cannot_remove_or_cherry_pick_failures(
    freeze: dict[str, Any],
) -> None:
    policy = freeze["additive_augmentation_policy"]
    assert policy["membership_is_additive_only"] is True
    assert policy["complete_event_census_required"] is True
    assert policy["deletion_or_replacement_forbidden"] is True
    assert policy["favorable_outcome_addition_forbidden"] is True
    assert policy["no_manual_case_choice"] is True
    assert set(policy["allowed_event_classes"]) == {
        "registered-structural-lowering-failure",
        "registered-compiler-failure",
        "registered-fabric-correctness-failure",
        "registered-scientific-counterexample",
    }


def test_zero_edge_control_is_exactly_bound_and_not_an_outcome_filter(
    freeze: dict[str, Any],
) -> None:
    control = freeze["mandatory_zero_edge_control_closure"]
    resume = freeze["campaign_resume_gate"]
    assert control == {
        "addition_is_mechanical_not_discretionary": True,
        "compiler_or_source_generation_may_start_before_closure": False,
        "control_id": "qeq-zero-edge-local-only-complete-control-population",
        "exact_control_manifest_bound": True,
        "manifest_file_sha256": (
            "ca7a1d27f83c4f21c84ed7d6d30bc24b9f72acb7a869d7943d0d75b3b13087ed"
        ),
        "manifest_sha256": (
            "14ed7e229ac622c19ee3fe7223beeb715ab461b3a80beb8a71544b031942cc74"
        ),
        "status": "closed-for-base-membership-E17-L4-execution-still-pending",
        "verification_file_sha256": (
            "3312eee91d45f81a232596a1ef48c116a13e110ec1a95fb416e0776e2631f77c"
        ),
    }
    assert resume["local_zero_edge_control_closure_is_satisfied"] is True
    assert resume[
        "local_zero_edge_control_closure_is_not_a_reason_to_select_or_filter_local_optimizer_outcomes"
    ] is True
    assert resume[
        "no_additional_campaign_a_or_causal_outcome_access_before_verification"
    ] is True
    controls = freeze["base_membership"]["zero_edge_local_only_controls"]
    assert controls["count"] == len(controls["members"]) == 6
    assert [item["ordinal"] for item in controls["members"]] == list(range(6))


def test_source_bindings_are_exact_nonempty_files(
    freeze: dict[str, Any],
) -> None:
    expected_paths = {
        "evidence/experiment017-primary-sham-portfolio-20260727/"
        "primary-sham-portfolio-manifest.json",
        "experiments/017_a2_critical_pair_development/"
        "primary_sham_outcome_sentinel_plan_v1.json",
        "experiments/017_a2_critical_pair_development/"
        "primary_sham_outcome_analysis_v1.json",
        "experiments/017_a2_critical_pair_development/"
        "primary_sham_outcome_analysis_custody_v1.json",
        "experiments/017_a2_critical_pair_development/"
        "primary_sham_outcome_execution_policy_v1.json",
        "experiments/017_a2_critical_pair_development/"
        "primary_sham_causal_followup_protocol_v1.json",
        "experiments/017_a2_critical_pair_development/"
        "zero_edge_local_only_control_manifest_v1.json",
        "experiments/017_a2_critical_pair_development/"
        "zero_edge_local_only_control_verification_v1.json",
    }
    bindings = freeze["bindings"]
    assert {item["path"] for item in bindings} == expected_paths
    for binding in bindings:
        path = ROOT / binding["path"]
        assert path.is_file() and binding["bytes"] == path.stat().st_size > 0
        assert binding["sha256"] == _sha256(path)


def test_preclosure_draft_is_disclosed_and_retained(
    freeze: dict[str, Any],
) -> None:
    draft = freeze["preclosure_draft_disposition"]
    assert draft[
        "additional_optimizer_or_causal_outcome_executions_between_drafts"
    ] == 0
    assert draft["eligible_as_final_freeze"] is False
    root = ROOT / draft["retained_repo_relative_root"]
    assert _sha256(root / "compiler_cohort_freeze_v1.json") == (
        draft["file_sha256"]
    )
    assert _sha256(
        root / "compiler_cohort_freeze_verification_v1.json"
    ) == draft["receipt_file_sha256"]


def test_independent_verifier_rejects_tampered_freeze(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    value = json.loads(FREEZE_PATH.read_text(encoding="ascii"))
    value["freeze"]["base_membership"]["total_frozen_base_records"] = 483
    path = tmp_path / "tampered.json"
    path.write_bytes(verifier.canonical_json_bytes(value) + b"\n")
    monkeypatch.setattr(verifier, "FREEZE_PATH", path)
    with pytest.raises(
        verifier.CohortVerificationError,
        match="file digest changed",
    ):
        verifier.verify()
