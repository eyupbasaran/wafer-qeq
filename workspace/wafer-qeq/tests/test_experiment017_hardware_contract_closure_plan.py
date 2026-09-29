from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "hardware_contract_closure_plan_v1.json"
)
PLAN_RELATIVE = PLAN_PATH.relative_to(ROOT).as_posix()
EXPECTED_SOURCES = {
    "experiments/007_wse3_hardware_validation/"
    "HARDWARE_VALIDATION_PREREGISTRATION_DRAFT.md",
    "experiments/007_wse3_hardware_validation/"
    "hardware_validation_contract_draft.json",
    "experiments/007_wse3_hardware_validation/"
    "SIMULATOR_TO_HARDWARE_PROTOCOL_V1.md",
    "docs/G0_IMMUTABLE_BASELINE_CHECKLIST.md",
    "experiments/016_generic_csl_backend/"
    "B0_EXECUTABLE_READINESS_AND_RUNBOOK_2026-07-26.md",
    "experiments/016_generic_csl_backend/G1_AUDIT_RUNTIME_PROTOCOL.md",
    "experiments/016_generic_csl_backend/runtime_production_protocol.py",
    "experiments/016_generic_csl_backend/runtime_untimed.py",
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_followup_protocol_v1.json",
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_followup_protocol_verification_v1.json",
    "experiments/017_a2_critical_pair_development/compiler_cohort_freeze_v1.json",
    "experiments/017_a2_critical_pair_development/"
    "compiler_cohort_freeze_verification_v1.json",
    "experiments/017_a2_critical_pair_development/"
    "zero_edge_local_only_control_manifest_v1.json",
    "experiments/017_a2_critical_pair_development/"
    "zero_edge_local_only_control_verification_v1.json",
    "docs/hardware/EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md",
}
EXPECTED_CLOSURE_IDS = [
    "global-g0-and-backend-execution-authority",
    "physical-access-and-publication-authority",
    "platform-and-software-identity",
    "clock-power-and-session-semantics",
    "chemistry-cohort",
    "arms-and-scientific-equivalence",
    "simulator-runtime-qualification",
    "physical-target-untimed-qualification",
    "nonretained-calibration-policy",
    "failure-invalidation-and-rerun-policy",
    "retained-schedule",
    "physical-analysis-and-blind-custody",
    "artifact-license-and-independent-seal",
]
EXPECTED_FREEZE_ORDER = [
    "freeze-compiler-cohort-before-more-L1-or-L2-outcomes",
    "complete-local-L1-through-L4-development-and-replay",
    "close-global-G0-and-backend-authority-before-L5",
    "complete-L5-through-L7-before-L8",
    "complete-L8-and-L9",
    "bind-physical-target-environment-and-deviations",
    "complete-L10a",
    "complete-L10b",
    "resolve-pre-retained-items-and-hash-analysis-schedule-custody-and-final-physical-contract",
    "externally-timestamp-and-seal-before-retained-outcomes",
    "execute-blind-L11",
    "execute-L12-then-release-unblind-and-independent-seal",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _plan() -> dict[str, Any]:
    return json.loads(PLAN_PATH.read_text(encoding="utf-8"))


def test_source_bindings_are_exact_live_external_files_without_self_binding() -> None:
    plan = _plan()
    bindings = {binding["path"]: binding for binding in plan["source_bindings"]}

    assert plan["status"] == "planning-only-not-preregistered-not-evidence"
    assert plan["gate_namespace"] == "E17-L0-through-E17-L12-with-global-G0-distinct"
    assert plan["global_g0_status"].startswith("unresolved-")
    assert set(bindings) == EXPECTED_SOURCES
    assert PLAN_RELATIVE not in bindings
    for relative, binding in bindings.items():
        path = ROOT / relative
        assert path.stat().st_size == binding["bytes"]
        assert _sha256(path) == binding["sha256"]

    prior = plan["draft_document_identities"]
    assert prior == [
        {
            "path": PLAN_RELATIVE,
            "role": "draft-pre-amendment-identity-only-not-a-live-self-binding",
            "bytes": 9787,
            "sha256": (
                "01ab053d153113bbbcedfd02ab112a8cacd0d745fe3a2f4daeec9e60a5c4a120"
            ),
        },
        {
            "path": PLAN_RELATIVE,
            "role": "draft-before-verified-cohort-integration-not-a-live-self-binding",
            "bytes": 22499,
            "sha256": (
                "e737e9fe3421192698546283a8636d5fca43efcd35c29a44cab452fb0ec50ce2"
            ),
        },
    ]

def test_campaign_snapshot_binds_all_and_only_live_sentinel_custody() -> None:
    snapshot = _plan()["campaign_a_snapshot"]

    assert snapshot["plan_cell_count"] == 560
    assert snapshot["terminal_shard_count"] == 8
    assert snapshot["remaining_unexecuted_cell_count"] == 552
    assert snapshot["campaign_b_status"] == "absent"
    assert snapshot["selected_ordinals"] == [0, 1, 78, 79, 146, 147, 204, 205]
    assert snapshot["dry_plan_digest_is_raw_plan_file_sha256"] is False
    assert snapshot["scientific_outcome_values_inspected_before_causal_protocol_freeze"] is False
    assert snapshot["administrative_wall_time_eligible"] is False
    assert snapshot["uncontended_claim_allowed"] is False
    assert snapshot["eligible_for_future_same_source_paired_causal_claim"] is False
    assert snapshot["concurrency_deviation"] == {
        "unrelated_process_pid": 29784,
        "unrelated_process_local_start": "2026-07-27T17:40:30",
        "lifecycle_local_start": "2026-07-27T17:41:44",
        "lifecycle_local_completion": "2026-07-27T17:41:57",
        "time_basis": "Europe/Istanbul-local-as-observed",
        "wall_time_and_throughput_permanently_excluded": True,
    }

    for binding in snapshot["lifecycle_files"]:
        path = ROOT / binding["path"]
        wrapper = json.loads(path.read_text(encoding="utf-8"))
        assert path.stat().st_size == binding["bytes"]
        assert _sha256(path) == binding["sha256"]
        assert wrapper["record_sha256"] == binding["record_sha256"]

    shard_bindings = snapshot["shards"]
    assert [entry["ordinal"] for entry in shard_bindings] == snapshot["selected_ordinals"]
    for binding in shard_bindings:
        path = ROOT / binding["path"]
        assert path.stat().st_size == binding["bytes"]
        assert _sha256(path) == binding["sha256"]


def test_compiler_freeze_and_namespace_mapping_are_explicit() -> None:
    plan = _plan()
    freeze = plan["compiler_cohort_freeze"]

    assert freeze["status"] == (
        "verified-prospective-base-freeze-with-zero-edge-closure-complete"
    )
    assert freeze["base_membership_frozen"] is True
    assert freeze["combined_verification_status"] == "green"
    assert freeze["freeze_before_additional_outcomes"] is True
    assert freeze["selection_may_read_outcome_fields"] is False
    assert freeze["scientific_outcome_values_used_for_membership"] is False
    assert freeze["campaign_a_remaining_unexecuted_cells"] == 552
    assert freeze["campaign_a_remaining_cells_eligible_to_resume_under_this_gate"] is True
    assert freeze["base_record_counts"] == {
        "current_sham_enabled_plan": 292,
        "restricted_fixed_state_topology": 192,
        "zero_edge_local_only_controls": 6,
        "total": 490,
    }
    assert freeze["base_union_rules"] == [
        "current-plan-eight-sentinels-plus-complete-confirmatory-core-plus-complete-exact-legacy-alias-negative-control-census",
        "within-confirmatory-core-lowest-source-ordinal-per-distinct-ordered-main_benchmark_fixed_tree_sha256-and-sham_fixed_tree_sha256-topology-key",
        "complete-three-case-by-two-arm-independently-verified-zero-edge-local-only-control-cross-product",
    ]
    assert freeze["cross_source_deduplication_allowed"] is False
    assert freeze["additive_only_rules"][-1] == "never-remove-or-replace-a-base-member"
    assert freeze["zero_edge_base_closure"] == {
        "status": "satisfied-and-independently-verified",
        "case_count": 3,
        "arm_count": 2,
        "record_count": 6,
        "source_engine_requirement": (
            "same-descriptor-engine-and-ABI-as-all-nonzero-line-branch-and-"
            "congested-fixtures"
        ),
    }
    assert freeze["preclosure_draft_disposition"][
        "additional_optimizer_or_causal_outcome_executions_between_drafts"
    ] == 0
    assert freeze["preclosure_draft_disposition"]["eligible_as_final_freeze"] is False
    assert freeze["E17_L4_disposition"] == {
        "base_membership_subgate": "passed",
        "common_descriptor_engine_source_generation": "pending",
        "source_conformance_execution": "pending",
        "compiler_execution": False,
        "E17_L4_gate_passed": False,
    }

    artifacts = freeze["artifact_bindings"]
    for binding in artifacts.values():
        artifact_path = ROOT / binding["path"]
        assert artifact_path.stat().st_size == binding["bytes"]
        assert _sha256(artifact_path) == binding["sha256"]

    frozen = json.loads((ROOT / artifacts["freeze"]["path"]).read_text("utf-8"))
    receipt = json.loads(
        (ROOT / artifacts["freeze_verification"]["path"]).read_text("utf-8")
    )
    controls = json.loads(
        (ROOT / artifacts["zero_edge_manifest"]["path"]).read_text("utf-8")
    )
    control_receipt = json.loads(
        (ROOT / artifacts["zero_edge_verification"]["path"]).read_text("utf-8")
    )
    assert frozen["freeze_sha256"] == artifacts["freeze"]["inner_sha256"]
    assert receipt["status"] == "verified"
    assert receipt["freeze_file_sha256"] == artifacts["freeze"]["sha256"]
    assert receipt["freeze_sha256"] == artifacts["freeze"]["inner_sha256"]
    assert receipt["current_plan_member_count"] == 292
    assert receipt["restricted_topology_member_count"] == 192
    assert receipt["zero_edge_control_member_count"] == 6
    assert receipt["total_frozen_base_records"] == 490
    assert all(receipt["checks"].values())
    assert controls["manifest_sha256"] == artifacts["zero_edge_manifest"]["inner_sha256"]
    assert controls["manifest"]["complete_population_rule"]["control_record_count"] == 6
    assert control_receipt["status"] == "verified"
    assert control_receipt["control_record_count"] == 6
    assert all(control_receipt["checks"].values())

    mapping = plan["gate_namespace_mapping"]
    assert mapping["outcome_analysis"] == {
        "G0": "E17-L0",
        "G1_G2": "E17-L1",
        "G3_G4": "E17-L2",
        "G5": "E17-L3",
    }
    assert mapping["causal_followup"]["G10"] == (
        "barrier-applicable-to-E17-L7-through-E17-L11"
    )

def test_historical_scope_evidence_anchors_and_closure_items_fail_closed() -> None:
    plan = _plan()
    historical = plan["historical_e006_disposition"]

    assert historical["canonical_experiment006_finite_historical_claims_unchanged"] is True
    assert historical["exclusion_scope"] == "Experiment017-evidence-chain-only"
    assert historical["eligibility_for_experiment017"] is False

    anchors = plan["required_experiment017_anchors"]
    assert [(item["gate"], item["status"]) for item in anchors] == [
        ("E17-L7", "absent"),
        ("E17-L8", "absent"),
        ("E17-L9", "absent"),
        ("E17-L10a", "absent"),
        ("E17-L11", "absent"),
    ]
    assert all(item["required_binding"] for item in anchors)

    items = plan["closure_items"]
    assert [item["id"] for item in items] == EXPECTED_CLOSURE_IDS
    assert all(item["status"] == "unresolved" for item in items)
    for item in items:
        assert item["must_bind"]
        assert item["authoritative_evidence"]
        assert item["locks_before"]
        assert item["blocked_claim"]

    assert items[0]["locks_before"] == "E17-L5-observation-compile"
    assert items[7]["locks_before"] == "E17-L10b"


def test_physical_substages_and_analysis_contract_are_fully_structured() -> None:
    plan = _plan()
    stages = plan["physical_gate_substages"]
    contract = plan["physical_analysis_contract"]

    assert [stage["id"] for stage in stages] == ["E17-L10a", "E17-L10b"]
    assert stages[0]["timing_allowed"] is False
    assert stages[0]["must_pass_before"] == "E17-L10b"
    assert stages[1]["retained_case_overlap_allowed"] is False

    assert contract["primary_population"] == {
        "symbol": "K",
        "finite_and_nonempty": True,
        "membership_frozen_before_retained_outcomes": True,
        "required_case_flag": "larger_case=true",
        "case_weighting": "equal",
    }
    assert contract["primary_endpoint"] == "loaded-kernel-complete-QEq-wall-time"
    assert contract["estimands"] == {
        "block_log_ratio": "d[k,b]=ln(t_C[k,b])-ln(t_A[k,b])",
        "case_speedup": "S[k]=exp(median_b(d[k,b]))",
        "aggregate_speedup": "S=exp(mean_k(ln(S[k])))",
        "strictly_faster_rule": "S[k]>1",
        "tie_rule": "S[k]=1-is-not-faster",
    }

    denominator = contract["denominator"]
    assert denominator["target_valid_complete_paired_blocks_per_case"] == 30
    assert denominator["minimum_only_if_frozen_justified_and_sealed_before_retained_timing"] == 20
    assert denominator["whole_pair_invalidation"] is True
    assert denominator["single_arm_salvage_allowed"] is False
    assert denominator["imputation_allowed"] is False
    assert denominator["unscheduled_replacement_allowed"] is False
    assert denominator["fewer_than_frozen_denominator_action"] == "fail-E17-L11"

    ci = contract["confidence_intervals"]
    assert ci["method"] == "stratified-paired-block-bootstrap-with-K-fixed"
    assert ci["replicates"] == 100000
    assert ci["rng"] == "numpy.random.Generator(PCG64)"
    assert ci["percentiles"] == [2.5, 97.5]
    assert ci["percentile_method"] == "linear"

    speed = contract["primary_speed_gate"]
    assert speed["minimum_aggregate_speedup"] == 1.25
    assert speed["lower_confidence_limit_strictly_greater_than"] == 1.0
    assert speed["minimum_fraction_K_strictly_faster"] == 0.8
    assert speed["target_speedup_not_pass_threshold"] == 1.5
    assert speed["all_conditions_required"] is True

    model = contract["model_gate"]
    assert model["population"] == "every-exact-frozen-matched-case-arm-cell"
    assert model["minimum_exact_matched_cells"] == 12
    assert model["maximum_upper_95pct_MAPE_confidence_limit"] == 0.15
    assert model["minimum_lower_95pct_Spearman_confidence_limit"] == 0.9
    assert model["missing_prediction_or_observation_action"].endswith("no-imputation")

    multiplicity = contract["multiplicity"]
    assert multiplicity["familywise_alpha"] == 0.05
    assert multiplicity["hierarchical_order"] == [
        "complete-primary-speed-intersection",
        "MAPE-and-Spearman-intersection-only-if-speed-passes",
    ]
    assert multiplicity["other_inferential_families"] == (
        "Holm-two-sided-familywise-alpha-0.05"
    )

    blind = contract["blind_custody"]
    assert blind["calibration_and_retained_cohorts_disjoint"] is True
    assert blind["timing_and_model_fields_hidden_from_analysis_and_optimization_team"] is True
    assert blind["designated_custodian_complete_release_only_after_terminal_ledger"] is True
    assert blind["selective_unblinding_or_release_allowed"] is False
    assert blind["outcome_dependent_stopping_allowed"] is False


def test_freeze_order_is_exact_and_retained_execution_is_last() -> None:
    plan = _plan()

    assert plan["freeze_order"] == EXPECTED_FREEZE_ORDER
    assert plan["freeze_order_progress"] == {
        "completed": ["freeze-compiler-cohort-before-more-L1-or-L2-outcomes"],
        "next": "complete-local-L1-through-L4-development-and-replay",
        "E17_L4_gate_passed": False,
    }
    assert plan["freeze_order"].index("complete-L10a") < plan["freeze_order"].index(
        "complete-L10b"
    )
    assert plan["freeze_order"].index("execute-blind-L11") < plan[
        "freeze_order"
    ].index("execute-L12-then-release-unblind-and-independent-seal")