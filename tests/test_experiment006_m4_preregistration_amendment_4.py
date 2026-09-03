from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/006_cho105_sparse_wse"
DOCUMENT = EXP / "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_4.md"
AUDITOR = EXP / "m4_compiled_v2_audit.py"

OLD_AUDITOR_BYTES = 32_289
OLD_AUDITOR_SHA256 = (
    "a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6"
)
NEW_AUDITOR_BYTES = 32_333
NEW_AUDITOR_SHA256 = (
    "b517344e5dcaa041740e36f5b2c5306572ba1793ba4d6aca97765a2bce9d712c"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _contract() -> dict[str, object]:
    text = DOCUMENT.read_text(encoding="utf-8")
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        flags=re.DOTALL,
    )
    assert match is not None
    value = json.loads(match.group(1))
    assert value["schema"] == "waferqeq-m4-preregistration-amendment-4-document-v1"
    assert value["version"] == 1
    return value


def test_amendment_grants_no_authority_and_closes_run002() -> None:
    text = DOCUMENT.read_text(encoding="utf-8")
    contract = _contract()
    assert "grants no compile or execution authority" in text
    assert contract["document_authority"] == {
        "network_authorized": False,
        "compile_authorized": False,
        "execution_authorized": False,
        "materialization_authorized": False,
        "fabric_simulator_execution_authorized": False,
        "retained_timing_authorized": False,
        "retry_authorized": False,
        "outcome_access_authorized": False,
        "cleanup_authorized": False,
        "overwrite_authorized": False,
        "scope_expansion_authorized": False,
        "physical_wse3_execution_authorized": False,
    }
    terminal = contract["terminal_predecessor"]
    assert terminal["campaign_id"] == "m4-v2-run-002"
    assert terminal["attempt"] == 4
    assert terminal["status"] == (
        "closed-postclaim-postcompile-compiled-tree-audit-symbol-selector-"
        "failure-no-scientific-result"
    )
    assert terminal["connection_allowance_consumed"] == "1/1"
    assert terminal["wrapper_allowance_consumed"] == "1/1"
    assert terminal["connection_processes_started"] == 1
    assert terminal["wrapper_invocations"] == 1
    assert terminal["cslc_invocations"] == 1
    assert terminal["claim_created"] is True
    assert terminal["one_shot_science_campaign_consumed"] is True
    assert terminal["machine_global_run002_claim_consumed"] is True
    assert terminal["compile_executed"] is True
    assert terminal["compiled_tree_audit_executed"] is True
    assert terminal["compiled_tree_audit_passed"] is False
    assert terminal["scientific_entrypoints_executed"] is False
    assert terminal["scientific_result_exists"] is False
    assert terminal["remote_namespace_recorded_preserved_at_termination"] is True
    assert terminal["remote_state_reobserved_after_termination"] is False
    assert terminal["claim_or_compiled_tree_reuse_allowed"] is False
    for key in (
        "materialization_executed",
        "fabric_simulator_executed",
        "qualification_executed",
        "retained_timing_executed",
        "chemistry_outcome_observed",
        "performance_outcome_observed",
        "physical_wse3_executed",
    ):
        assert terminal[key] is False


def test_selector_repair_is_exact_and_reverse_normalizes() -> None:
    repair = _contract()["selector_erratum"]
    assert repair["path"] == (
        "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py"
    )
    assert repair["supersedes"] == (
        "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md "
        "reduce-task selector strings only"
    )
    assert repair["before"] == {
        "bytes": OLD_AUDITOR_BYTES,
        "sha256": OLD_AUDITOR_SHA256,
        "tasks": {
            "reduce_mod.f_send_ctrl": 17,
            "reduce_mod.f_send_data": 18,
            "reduce_mod.f_state_entry": 19,
            "reduce_mod.f_lock": 20,
        },
    }
    assert repair["after"]["tasks"] == {
        "trampoline.reduce_mod.f_send_ctrl": 17,
        "trampoline.reduce_mod.f_send_data": 18,
        "trampoline.reduce_mod.f_state_entry": 19,
        "trampoline.reduce_mod.f_lock": 20,
    }
    assert repair["structural_predicates"] == [
        "binding == 0",
        "symbol_type == 2",
        "section_index == task_table.index",
        "symbol.value == task_table.address + task_id * 16",
        "size_bytes == 16",
    ]
    assert repair["task_ids_changed"] is False
    assert repair["predicates_changed"] is False
    assert repair["exact_fully_qualified_name_required"] is True
    assert repair["alias_or_fallback_matching_allowed"] is False
    assert repair["selector_replacements_exactly"] == 4
    assert repair["reverse_normalization_reconstructs_before_bytes"] is True
    payload = AUDITOR.read_bytes()
    assert len(payload) == NEW_AUDITOR_BYTES == repair["after"]["bytes"]
    assert hashlib.sha256(payload).hexdigest() == NEW_AUDITOR_SHA256
    assert NEW_AUDITOR_SHA256 == repair["after"]["sha256"]
    assert payload.count(b"trampoline.reduce_mod.") == 4
    normalized = payload.replace(b"trampoline.reduce_mod.", b"reduce_mod.")
    assert len(normalized) == OLD_AUDITOR_BYTES
    assert hashlib.sha256(normalized).hexdigest() == OLD_AUDITOR_SHA256


def test_failure_evidence_and_literal_gate_e_fixture_are_bound() -> None:
    evidence = _contract()["evidence"]
    for key in (
        "attempt004_failure_closure",
        "attempt004_failure_verifier",
        "attempt004_curated_terminal_archive",
    ):
        record = evidence[key]
        assert record["location_policy"] == "sibling-of-repository-root"
        sibling = ROOT.parent / record["name"]
        if sibling.is_file():
            assert sibling.stat().st_size == record["bytes"]
            assert _sha256(sibling) == record["sha256"]

    assert evidence["gate_e_archive"] == {
        "path": (
            "evidence/gate-e/campaign-v4/"
            "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
        ),
        "bytes": 30_082_067,
        "sha256": (
            "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"
        ),
        "sdk_sha256": (
            "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
        ),
    }

    fixture_record = evidence["literal_symbol_fixture"]
    fixture_path = ROOT / fixture_record["path"]
    assert fixture_path.stat().st_size == fixture_record["bytes"]
    assert _sha256(fixture_path) == fixture_record["sha256"]
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["source"]["archive_sha256"] == evidence["gate_e_archive"]["sha256"]
    assert fixture["source"]["sdk_sha256"] == evidence["gate_e_archive"]["sdk_sha256"]
    assert fixture["source"]["elf_member"] == fixture_record["elf_member"]
    assert fixture["source"]["elf_size_bytes"] == fixture_record["elf_bytes"]
    assert fixture["source"]["elf_sha256"] == fixture_record["elf_sha256"]
    assert evidence["offline_regression"] == {
        "authenticated_program_elfs_checked": 630,
        "corrected_seven_task_assertions_checked": 4410,
        "corrected_assertions_failed": 0,
        "historical_r2_selector_failures": "105/105",
        "attempt004_exact_elf_directly_rechecked": False,
    }


def test_consumed_history_is_byte_exact_and_unchanged() -> None:
    history = _contract()["immutable_history"]
    assert set(history) == {
        "base_preregistration",
        "amendment_1",
        "amendment_1_freeze",
        "amendment_2",
        "amendment_2_freeze",
        "amendment_3",
        "amendment_3_active_receipt",
        "run002_activation_repair_receipt",
        "run002_preactivation_v6",
        "run002_preactivation_v7",
        "run002_gate",
        "run002_wrapper",
    }
    for record in history.values():
        path = ROOT / record["path"]
        assert path.stat().st_size == record["bytes"]
        assert _sha256(path) == record["sha256"]


def test_science_contract_is_unchanged_and_run003_is_not_authorized() -> None:
    contract = _contract()
    assert contract["scientific_contract_unchanged"] == {
        "arms": {"P": "packed_exact", "S": "packed_sparse"},
        "control_denominator": "same-image-P",
        "retained_process_order": ["P", "S", "S", "P"],
        "primary_difference": "D_r = C_S,r - C_P,r",
        "primary_statistic": "median_r(D_r)",
        "directional_support": "median_r(D_r) < 0 and every retained D_r < 0",
        "correctness_mandatory": True,
        "strong_effect_threshold_percent": 5,
    }
    future = contract["future_campaign"]
    assert future["status"] == "next-proposed-campaign-if-separately-authorized"
    assert future["campaign_id"] == "m4-v2-run-003"
    assert future["machine_global_claim"] == (
        "/home/ubuntu/.waferqeq-m4-v2-run-003.claim"
    )
    assert future["results_root"] == "results/m4-v2-run-003"
    assert future["fresh_namespace_required"] is True
    assert future["fresh_authoritative_compile_and_compiled_tree_required"] is True
    assert future["attempt004_claim_or_compiled_tree_salvage_allowed"] is False
    assert future["attempt004_artifacts_promotable"] is False
    assert future["automatic_retry_authorized"] is False
    assert future["activation_receipt_path"] == (
        "provenance/protocol_freezes/"
        "m4_sparse_multicast_amendment_4_freeze_v1.json"
    )
    assert future["activation_gate_path"] == (
        "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py"
    )
    assert future["wrapper_path"] == (
        "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run003.sh"
    )
    assert future["preactivation_qualification_path"] == (
        "provenance/qualifications/"
        "m4_sparse_multicast_run003_preactivation_v1.json"
    )
    assert future["inactive_amendment_4_receipt_required"] is True
    assert future["fresh_gate_and_wrapper_required"] is True
    assert future["fresh_compiler_free_qualification_required"] is True
    assert future["separate_explicit_owner_activation_required"] is True
    assert future["currently_authorized"] is False
    assert contract["nonclaims"] == {
        "attempt004_exact_elf_passes_corrected_audit": False,
        "run003_ready": False,
        "run003_authorized": False,
        "timing_observed": False,
        "chemistry_outcome_observed": False,
        "performance_outcome_observed": False,
        "physical_wse3_executed": False,
    }
