"""Custody checks for the primary-sham prospective analysis policy."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CUSTODY_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "primary_sham_outcome_analysis_custody_v1.json"
)
ANALYSIS_PATH = CUSTODY_PATH.with_name("primary_sham_outcome_analysis_v1.json")
ANALYSIS_SHA256 = (
    "2ceff15691bc87220c3ad36b27add15706f2da8db8426ec21fc1d632730ef52b"
)


def test_custody_discloses_local_ordering_and_unretained_bytes() -> None:
    custody = json.loads(CUSTODY_PATH.read_text(encoding="ascii"))

    assert custody["status"] == "frozen-before-any-further-optimizer-execution"
    pre = custody["analysis_artifacts"]["pre_diagnostic_policy"]
    assert pre["sha256"] == (
        "0194c2c113137ebc14a5d898784eb0e45fa2484621c64379dc287ae9ebc0d630"
    )
    assert pre["exact_bytes_retained"] is False
    assert pre["exact_bytes_reconstructable_from_local_artifacts"] is False
    assert pre["rendered_content_is_byte_exact_evidence"] is False

    current = custody["analysis_artifacts"]["current_corrected_addendum"]
    assert current["sha256"] == ANALYSIS_SHA256
    assert hashlib.sha256(ANALYSIS_PATH.read_bytes()).hexdigest() == ANALYSIS_SHA256
    assert current["amended_after_diagnostic_execution"] is True
    assert current["amendment_scope"] == "custody classification and disclosure only"

    diagnostic = custody["diagnostic_execution"]
    assert diagnostic["known_execution_count"] == 1
    assert diagnostic["cell"]["zero_based_ordinal"] == 0
    assert diagnostic["diagnostic_test_source_sha256"] == (
        "a474a257fc1958355d06e7ac2edcfaab602adab79c3000c932d5579d51c5c20e"
    )
    assert diagnostic["diagnostic_test_source_exact_bytes_retained"] is False
    assert diagnostic["diagnostic_runner_source_sha256"] is None
    assert diagnostic["diagnostic_runner_source_exact_bytes_retained"] is False
    assert diagnostic["cell_excluded_replaced_or_relabelled"] is False

    ordering = custody["ordering_conclusion"]
    assert ordering["local_preoutcome_policy_ordering_strongly_supported"] is True
    assert ordering["independent_timestamp_or_external_seal_available"] is False
    assert ordering["formal_external_preregistration_claim_allowed"] is False
    assert ordering["pre_diagnostic_digest_reproducible_from_retained_bytes"] is False

    policy = custody["scientific_policy_custody"]
    changed_keys = [
        key
        for key in policy
        if key.endswith("_changed_by_correction")
    ]
    assert changed_keys
    assert all(policy[key] is False for key in changed_keys)
    assert policy[
        "no_substantive_scientific_rule_change_independently_verifiable_from_pre_diagnostic_bytes"
    ] is False
    assert custody["claim_boundary"]["evidence_eligible"] is False
    assert custody["claim_boundary"][
        "strict_preregistered_outcome_claim_allowed"
    ] is False
