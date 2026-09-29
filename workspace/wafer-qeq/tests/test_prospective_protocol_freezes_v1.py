"""Fail-closed tests for owner-approved prospective protocol freezes."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[1]
FREEZE_ROOT = ROOT / "provenance" / "protocol_freezes"
OWNER_PATH = ROOT / "provenance" / "owner_decisions_v1.json"
M4_PATH = FREEZE_ROOT / "m4_sparse_multicast_amendment_1_freeze_v1.json"
CPU_GPU_PATH = FREEZE_ROOT / "experiment017_cpu_gpu_cohort_policy_freeze_v1.json"
EXPECTED_ARMS = [
    "REF64",
    "CPU-PROD",
    "GPU-PROD",
    "CPU-SAME",
    "GPU-SAME",
    "WSE-C",
    "WSE-P",
    "WSE-G",
    "WSE-A",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict[str, Any]:
    assert path.is_file() and not path.is_symlink()
    return json.loads(path.read_text(encoding="utf-8"))


def _bound_file(binding: dict[str, Any]) -> Path:
    path = ROOT / binding["path"]
    assert path.is_file() and not path.is_symlink()
    assert path.stat().st_size == binding["bytes"] > 0
    assert _sha256(path) == binding["sha256"]
    return path


def _candidate_contract(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        flags=re.DOTALL,
    )
    assert match is not None
    return json.loads(match.group(1))


def _canonical_sha256(value: Any) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def _assert_all_false(record: dict[str, Any], keys: tuple[str, ...]) -> None:
    for key in keys:
        assert record[key] is False


def _validate_m4(record: dict[str, Any]) -> None:
    assert record["schema"] == "waferqeq.m4-sparse-multicast-amendment-freeze"
    assert record["version"] == 1
    assert record["status"] == "prospective-procedural-amendment-frozen-inactive"
    authority = record["authority"]
    assert authority["owner_review_completed_for_this_prospective_freeze"] is True
    assert authority["procedural_amendment_bytes_frozen"] is True
    _assert_all_false(
        authority,
        (
            "compile_authorized",
            "materialization_authorized",
            "fabric_simulator_execution_authorized",
            "retained_timing_authorized",
            "physical_wse3_execution_authorized",
            "outcome_access_authorized",
            "production_readiness_claimed",
            "scientific_evidence",
        ),
    )
    scope = record["frozen_scope"]
    assert scope == {
        "changes_procedure_and_provenance_only": True,
        "scientific_contract_inherited_without_change": True,
        "arms": {"P": "packed_exact", "S": "packed_sparse"},
        "control_denominator": "same-image-P",
        "historical_m3_substitution_allowed": False,
        "fixed_process_order": ["P", "S", "S", "P"],
        "primary_difference": "D_r = C_S,r - C_P,r",
        "primary_statistic": "median_r(D_r)",
        "directional_support": ("median_r(D_r) < 0 and every retained D_r < 0"),
        "strong_cho105_exchange_reduction_percent_at_least": 5.0,
    }
    assert all(record["pre_activation_gates"].values())
    assert not any(record["nonclaims"].values())


def _validate_cpu_gpu(record: dict[str, Any]) -> None:
    assert record["schema"] == "waferqeq.experiment017-cpu-gpu-cohort-policy-freeze"
    assert record["version"] == 1
    assert record["status"] == "prospective-policy-envelope-frozen-inactive"
    assert (
        record["freeze_tier"]
        == "policy-envelope-v1-not-an-executable-activation-receipt"
    )
    authority = record["authority"]
    assert authority["owner_review_completed_for_this_prospective_policy_freeze"]
    assert authority["policy_source_bytes_frozen"]
    _assert_all_false(
        authority,
        (
            "protected_chemistry_implementation_authorized",
            "chemistry_acquisition_authorized",
            "validation_execution_authorized",
            "blind_execution_authorized",
            "validation_or_blind_outcome_access_authorized",
            "gpu_timing_authorized",
            "paid_compute_authorized",
            "fabric_simulator_execution_authorized",
            "physical_wse3_execution_authorized",
            "external_upload_or_message_authorized",
            "activation_receipt_created",
            "scientific_evidence",
        ),
    )
    policy = record["frozen_policy"]
    assert policy["arm_universe"] == EXPECTED_ARMS
    assert policy["cohort"]["blind_parent_groups_total"] == 24
    assert policy["cohort"]["minimum_ics"] == {
        "size_cells_per_parent": 2,
        "blind_parent_size_sequences": 48,
        "frames_per_sequence": 16,
        "nested_performance_frames": 768,
        "scaling_claim_allowed": False,
    }
    assert policy["cohort"]["credible_sc"]["blind_parent_size_sequences"] == 72
    assert policy["cohort"]["credible_sc"]["nested_performance_frames"] == 1152
    assert policy["cohort"]["credible_sc"]["three_sizes_alone_prove_scaling"] is False
    assert (
        policy["timing"]["fabric_simulator_host_wall_time_eligible_for_speedup"]
        is False
    )
    assert policy["analysis_candidate"]["bootstrap"] == {
        "replicates": 100000,
        "rng": "PCG64",
        "seed": 20260728,
        "resampling_unit": "whole-parent-within-regime",
        "interval": "two-sided-percentile-95-percent",
    }
    assert not any(record["activation_prerequisites"].values())
    assert not any(record["nonclaims"].values())
    assert record["candidate_metadata_disposition"] == {
        "source_owner_review_pending_superseded_only_for_policy_review": True,
        "source_inactive_status_remains_in_force": True,
        "source_file_remains_immutable": True,
        "final_machine_readable_protocol_closure_claimed": False,
        "final_activation_claimed": False,
    }


def test_owner_decision_exactly_authorizes_freeze_but_not_activation() -> None:
    owner = _load(OWNER_PATH)
    protocol = owner["protocol_policy"]
    assert protocol["decision"] == "approve-recommended-prospective-freeze-process"
    assert protocol["m4_amendment_candidate"][
        "owner_approved_for_separate_machine_readable_freeze"
    ]
    assert protocol["experiment017_cpu_gpu_cohort_correction"][
        "owner_reviewed_as_prospective_policy"
    ]
    assert (
        protocol["experiment017_cpu_gpu_cohort_correction"]["activation_authorized"]
        is False
    )
    _assert_all_false(
        protocol,
        (
            "protected_execution_authorized",
            "validation_or_blind_outcome_access_authorized",
            "physical_wse3_execution_authorized",
        ),
    )
    _assert_all_false(
        owner["authority"],
        (
            "g0_complete",
            "public_release_authorized",
            "compile_authorized",
            "experiment_execution_authorized",
            "scientific_evidence",
        ),
    )


def test_m4_receipt_binds_candidate_and_preserves_scientific_contract() -> None:
    record = _load(M4_PATH)
    _validate_m4(record)
    owner_binding = record["bindings"]["owner_decision"]
    assert _bound_file(owner_binding) == OWNER_PATH
    candidate_binding = record["bindings"]["amendment_candidate"]
    candidate_path = _bound_file(candidate_binding)
    contract = _candidate_contract(candidate_path)
    assert contract["schema"] == candidate_binding["embedded_contract_schema"]
    assert (
        _canonical_sha256(contract)
        == candidate_binding["embedded_contract_canonical_sha256"]
    )
    assert contract["authority"] == {
        "compile_authorized": False,
        "evidence": False,
        "execution_authorized": False,
        "frozen": False,
        "observations_recorded": False,
        "owner_review_pending": True,
        "production": False,
        "readiness_claimed": False,
    }
    assert contract["scientific_contract"]["fixed_process_order"] == [
        "P",
        "S",
        "S",
        "P",
    ]
    assert contract["scientific_contract"]["control_denominator"] == {
        "historical_m3_substitution_allowed": False,
        "same_compiled_image_required": True,
        "value": "P",
    }
    base = record["bindings"]["base_preregistration"]
    base_path = ROOT / base["path"]
    assert base_path.is_file() and not base_path.is_symlink()
    assert _sha256(base_path) == base["sha256"]


def test_cpu_gpu_receipt_binds_policy_and_materializes_critical_values() -> None:
    record = _load(CPU_GPU_PATH)
    _validate_cpu_gpu(record)
    assert _bound_file(record["bindings"]["owner_decision"]) == OWNER_PATH
    source_path = _bound_file(record["bindings"]["policy_source"])
    text = " ".join(source_path.read_text(encoding="utf-8").split())
    for source_fact in (
        "seed indices 4-11: eight blind parent groups",
        "3 regimes x 8 blind parents = 24 independent parent groups",
        "48 blind parent-size sequences",
        "72 blind parent-size sequences",
        "100,000 stratified whole-parent PCG64 bootstrap replicates",
        "WSE-A / WSE-C",
        "at most 0.80",
        "at least 1.25",
        "less than 5%",
    ):
        assert source_fact in text
    assert record["application_dependency"] == {
        "professor_or_pi_identity_required_to_freeze_this_policy": False,
        "professor_or_pi_identity_and_institutional_approval_required_for_alcf_application": True,
        "professor_or_pi_identity_known": False,
    }
    assert len(record["still_null_or_requires_subordinate_seal"]) == 11


@pytest.mark.parametrize(
    ("artifact", "path", "replacement"),
    [
        pytest.param(
            "m4",
            ("authority", "compile_authorized"),
            True,
            id="m4-compile-authority",
        ),
        pytest.param(
            "m4",
            ("frozen_scope", "fixed_process_order"),
            ["P", "P", "S", "S"],
            id="m4-process-order",
        ),
        pytest.param(
            "m4",
            ("frozen_scope", "control_denominator"),
            "M3",
            id="m4-denominator",
        ),
        pytest.param(
            "cpu",
            ("authority", "blind_execution_authorized"),
            True,
            id="cpu-blind-authority",
        ),
        pytest.param(
            "cpu",
            ("frozen_policy", "arm_universe"),
            EXPECTED_ARMS[:-1],
            id="cpu-missing-arm",
        ),
        pytest.param(
            "cpu",
            ("frozen_policy", "cohort", "blind_parent_groups_total"),
            6,
            id="cpu-pseudoreplication",
        ),
        pytest.param(
            "cpu",
            (
                "candidate_metadata_disposition",
                "final_activation_claimed",
            ),
            True,
            id="cpu-false-activation",
        ),
    ],
)
def test_authority_and_contract_mutations_fail_closed(
    artifact: str,
    path: tuple[str, ...],
    replacement: Any,
) -> None:
    record = _load(M4_PATH if artifact == "m4" else CPU_GPU_PATH)
    mutated = deepcopy(record)
    cursor = mutated
    for key in path[:-1]:
        cursor = cursor[key]
    cursor[path[-1]] = replacement
    with pytest.raises(AssertionError):
        (_validate_m4 if artifact == "m4" else _validate_cpu_gpu)(mutated)
