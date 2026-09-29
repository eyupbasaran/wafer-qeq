"""Prospective freeze checks for primary-sham optimizer outcome analysis."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ANALYSIS_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "primary_sham_outcome_analysis_v1.json"
)
MANIFEST_PATH = (
    ROOT
    / "evidence"
    / "experiment017-primary-sham-portfolio-20260727"
    / "primary-sham-portfolio-manifest.json"
)
ANALYSIS_SHA256 = (
    "2ceff15691bc87220c3ad36b27add15706f2da8db8426ec21fc1d632730ef52b"
)


def test_analysis_addendum_discloses_post_freeze_exposure_and_manifest() -> None:
    analysis_bytes = ANALYSIS_PATH.read_bytes()
    assert hashlib.sha256(analysis_bytes).hexdigest() == ANALYSIS_SHA256
    analysis = json.loads(analysis_bytes.decode("ascii"))
    envelope = json.loads(MANIFEST_PATH.read_text(encoding="ascii"))
    manifest = envelope["manifest"]

    assert analysis["status"] == (
        "locally-frozen-before-all-known-optimizer-executions-with-one-"
        "post-freeze-unretained-diagnostic-before-sentinel-and-matrix-execution"
    )
    assert analysis["bindings"]["manifest_sha256"] == (
        envelope["manifest_sha256"]
    )
    assert analysis["matrix"]["planned_cell_count"] == 560
    assert analysis["matrix"]["confirmatory_core_cell_count"] == 24 * 8
    assert analysis["matrix"]["post_outcome_cell_replacement_allowed"] is False

    members = manifest["member_records"]
    explicit = [
        member
        for member in members
        if member["expected_resolution_class"] == "explicit-retained"
    ]
    aliases = [
        member
        for member in members
        if member["expected_resolution_class"] == "legacy-alias"
    ]
    strata = analysis["prespecified_strata"]
    assert (len(explicit), sum(x["confirmatory_core_member"] for x in explicit)) == (
        strata["explicit_retained"]["parent_count"],
        strata["explicit_retained"]["confirmatory_core_parent_count"],
    )
    assert (len(aliases), sum(x["confirmatory_core_member"] for x in aliases)) == (
        strata["legacy_alias"]["parent_count"],
        strata["legacy_alias"]["confirmatory_core_parent_count"],
    )
    assert strata["explicit_retained"]["cell_count"] == len(explicit) * 8
    assert strata["legacy_alias"]["cell_count"] == len(aliases) * 8
    assert (
        strata["explicit_retained"]["cell_count"]
        + strata["legacy_alias"]["cell_count"]
        == analysis["matrix"]["planned_cell_count"]
    )

    purpose = analysis["purpose"]
    assert purpose["pure_sham_only_optimizer_claimed"] is False
    assert purpose["main_vs_sham_causal_contrast_claimed"] is False
    assert purpose["optimizer_outcomes_observed_when_frozen"] is False
    exposure = analysis["post_freeze_diagnostic_exposure"]
    assert exposure["local_preoutcome_freeze_supported"] is True
    assert exposure["strict_external_preregistration_satisfied"] is False
    assert exposure["pre_diagnostic_analysis_sha256"] == (
        "0194c2c113137ebc14a5d898784eb0e45fa2484621c64379dc287ae9ebc0d630"
    )
    assert exposure["known_executed_cell_count_after_policy_freeze"] == 1
    assert exposure["known_executed_cell"] == {
        "zero_based_ordinal": 0,
        "member_id": "rectilinear-sp-v1-a01-b01-c02",
        "payload_words": 1,
        "capacity_factor": 1,
        "capacity_id": "p",
        "arm_id": "A1",
    }
    assert exposure["scientific_objective_tuple_exposed"] is False
    assert exposure["optimizer_stop_reason_exposed"] is False
    assert exposure["endpoint_class_exposed"] is False
    assert exposure["result_sha256_value_retained"] is False
    assert exposure["outcome_shard_written"] is False
    assert exposure["cell_excluded_or_replaced"] is False
    assert exposure["unexecuted_planned_cell_count_at_policy_freeze"] == 560
    assert exposure["unexecuted_planned_cell_count_after_diagnostic"] == 559
    assert analysis["claim_boundary"][
        "analysis_policy_locally_frozen_before_all_560_planned_cell_executions"
    ] is True
    assert analysis["claim_boundary"][
        "strict_preregistered_outcome_claim_allowed"
    ] is False
    assert analysis["objective_contract"][
        "canonical_state_tie_break_counts_as_scientific_gain"
    ] is False
    failure = analysis["failure_and_cap_policy"]
    assert failure["candidate_solve_cap_counts_as_local_optimum"] is False
    assert failure["candidate_solve_cap_exclusion_allowed"] is False
    assert failure["descent_step_cap_counts_as_local_optimum"] is False
    assert failure["success_filtering_allowed"] is False
    assert analysis["stage_custody"][
        "later_failure_retains_all_earlier_records"
    ] is True
    assert analysis["matched_main_comparator"][
        "historical_main_probe_is_eligible"
    ] is False

    restricted = analysis["restricted_four_state_sham_followup"]
    assert restricted["state_cell_count"] == len(members) * 2 * 2 * 4
    for member in members:
        parameters = member["parameters"]
        a = parameters["a"]
        b = parameters["b"]
        c = parameters["c"]
        d = 2 * a + b + 2 * c
        b_ii = d - a
        b_ai = d
        b_ia = d
        b_aa = d - a
        assert b_ai - b_ii == a
        assert b_ia - b_ii == a
        assert b_ii - b_aa == 0
        assert b_aa + b_ii - b_ai - b_ia == -2 * a
        assert (-(2 * a + c)) - (-2 * a) == -c
