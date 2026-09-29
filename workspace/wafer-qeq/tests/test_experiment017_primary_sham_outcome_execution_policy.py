"""Fail-closed checks for the primary-sham outcome execution policy."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "primary_sham_outcome_execution_policy_v1.json"
)


def test_execution_policy_freezes_resume_and_retry_without_scientific_change() -> None:
    policy = json.loads(POLICY_PATH.read_text(encoding="ascii"))

    assert policy["status"] == (
        "frozen-after-one-disclosed-post-policy-diagnostic-before-"
        "sentinel-and-matrix-execution"
    )
    assert policy["reason"]["outcome_driven_selection"] is False
    assert policy["reason"]["security_or_custody_scope_only"] is True

    resume = policy["resume_policy"]
    assert resume["preexisting_shard_skips_execution"] is False
    assert resume["exact_cell_is_always_reexecuted"] is True
    assert resume["preexisting_shard_must_validate_before_comparison"] is True
    assert resume["fresh_and_preexisting_canonical_bytes_must_match"] is True
    assert resume["byte_mismatch_is_campaign_fatal"] is True
    assert resume["self_hash_establishes_integrity_not_authenticity"] is True
    assert resume["committed_shard_may_be_replaced"] is False

    failure = policy["failure_classification"]
    assert failure["classification_is_a_complete_infrastructure_oracle"] is False
    assert failure["ambiguous_failure_action"].startswith("abort the campaign")
    assert failure["candidate_solve_cap_is_exception"] is False
    assert failure["candidate_solve_cap_remains_equal_budget_censoring"] is True

    campaign = policy["new_campaign_policy"]
    assert campaign["required_after_infrastructure_failure"] is True
    assert campaign["required_after_source_or_environment_change"] is True
    assert campaign["requires_new_output_directory"] is True
    assert campaign["may_replace_or_delete_prior_campaign_shards"] is False

    scientific = policy["scientific_policy_unchanged"]
    assert scientific["planned_cell_count"] == 560
    changed_keys = [key for key in scientific if key.endswith("_changed")]
    assert changed_keys
    assert all(scientific[key] is False for key in changed_keys)
    assert scientific["success_filtering_allowed"] is False
    assert scientific["failed_or_capped_cell_exclusion_allowed"] is False
    assert policy["claim_boundary"]["evidence_eligible"] is False
    assert policy["claim_boundary"][
        "formal_external_preregistration_claim_allowed"
    ] is False
