from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = ROOT / "tools" / "run_experiment017_rectilinear_production_probe.py"
SPEC = importlib.util.spec_from_file_location(
    "experiment017_rectilinear_production_probe_v1",
    TOOL_PATH,
)
assert SPEC is not None and SPEC.loader is not None
probe = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = probe
SPEC.loader.exec_module(probe)

EXCEPTION_2P_IDS = {
    "rectilinear-sp-v1-a02-b01-c02",
    "rectilinear-sp-v1-a02-b01-c04",
    "rectilinear-sp-v1-a03-b01-c03",
}
CAPACITY_P_BYTE_MISMATCH_IDS = {
    "rectilinear-sp-v1-a02-b01-c04",
}


def _member(a: int, b: int, c: int):
    matches = [
        member
        for member in probe.CONTRACT.REGISTRY["members"]
        if member["parameters"] == {"a": a, "b": b, "c": c}
    ]
    assert len(matches) == 1
    return matches[0]


def _synthetic_cell(
    *,
    member_id: str,
    capacity_id: str,
    a1_endpoint: str,
    a2_endpoint: str,
    a1_tuple: list[int],
    a2_tuple: list[int],
    registered_ii: list[int],
    registered_aa: list[int],
    a2_literal_state: str | None,
    schedule_bytes_equal: bool,
) -> dict[str, object]:
    return {
        "member_id": member_id,
        "parameters": {"a": 1, "b": 1, "c": 1},
        "payload_words": 1,
        "capacity_id": capacity_id,
        "registered_scientific_tuples": {
            "II": registered_ii,
            "AA": registered_aa,
        },
        "a1": {
            "endpoint_id": a1_endpoint,
            "scientific_tuple": a1_tuple,
        },
        "a2": {
            "endpoint_id": a2_endpoint,
            "scientific_tuple": a2_tuple,
            "literal_registered_state_id": a2_literal_state,
        },
        "representation_invariant_checks": {
            "a1_scientific_equals_registered_ii": a1_tuple == registered_ii,
            "a2_scientific_equals_registered_aa": a2_tuple == registered_aa,
            "a1_a2_scientific_equal": a1_tuple == a2_tuple,
        },
        "canonical_tie_diagnostics": {
            "a1_a2_final_schedule_bytes_equal": schedule_bytes_equal,
        },
    }


def test_registered_core_is_reconstructed_exactly() -> None:
    members, core = probe._registry_members()
    assert len(members) == 112
    assert len(core) == 36
    assert [member["member_id"] for member in core] == list(
        probe.CONTRACT.CONFIRMATORY_CORE_IDS
    )
    assert {
        probe._member_parameters(member)[0]
        + probe._member_parameters(member)[2]
        for member in core
    } == {2, 4, 6}


def test_summary_keeps_scientific_checks_primary_and_bytes_diagnostic() -> None:
    cap2 = _synthetic_cell(
        member_id="cap2-tie",
        capacity_id="2p",
        a1_endpoint="II",
        a2_endpoint="C0+C1",
        a1_tuple=[5, 7, 1, 9, 7],
        a2_tuple=[5, 5, 1, 9, 7],
        registered_ii=[5, 7, 1, 9, 7],
        registered_aa=[5, 5, 1, 9, 7],
        a2_literal_state=None,
        schedule_bytes_equal=False,
    )
    capacity_p = _synthetic_cell(
        member_id="capacity-p-tie",
        capacity_id="p",
        a1_endpoint="I0+C1",
        a2_endpoint="C0+Y1",
        a1_tuple=[7, 13, 1, 13, 11],
        a2_tuple=[7, 13, 1, 13, 11],
        registered_ii=[7, 13, 2, 13, 11],
        registered_aa=[7, 13, 2, 13, 11],
        a2_literal_state=None,
        schedule_bytes_equal=False,
    )
    summary = probe.summarize_optimizer_records([cap2, capacity_p])

    primary = summary["primary_representation_invariant_checks"]
    assert primary["all_primary_checks_passed"] is True
    assert primary["capacity_2p_a1_scientific_equals_registered_ii"][
        "passed"
    ] is True
    assert primary["capacity_2p_a2_scientific_equals_registered_aa"][
        "passed"
    ] is True
    assert primary["capacity_p_a1_a2_scientific_equal"]["passed"] is True

    diagnostics = summary["canonical_tie_diagnostics_not_primary_failures"]
    assert diagnostics["capacity_2p_a2_nonliteral_aa_parent_ids"] == [
        "cap2-tie"
    ]
    assert diagnostics[
        "capacity_p_a1_a2_schedule_byte_mismatch_parent_ids"
    ] == ["capacity-p-tie"]
    assert summary["by_payload_and_capacity"]["p1-2p"][
        "canonical_tie_diagnostics"
    ]["a1_a2_schedule_byte_mismatch_records"] == []
    assert summary["by_payload_and_capacity"]["p1-p"][
        "canonical_tie_diagnostics"
    ]["a2_nonliteral_aa_records"] == []


def test_production_candidate_and_two_representative_ties() -> None:
    runner = probe.ProbeRunner(certify=False)
    simple = runner.candidate_record(_member(1, 1, 1))
    assert simple["candidate_families_by_role"] == [
        ["pruned-xy"],
        ["pruned-xy"],
    ]
    assert simple[
        "pruned_xy_matches_registered_alternative_by_role"
    ] == [True, True]

    cap2 = runner.optimizer_cell(
        _member(2, 1, 2),
        payload_words=1,
        capacity_factor=2,
    )
    assert cap2["a1"]["endpoint_id"] == "II"
    assert cap2["a2"]["endpoint_id"] == "C0+C1"
    assert cap2["a2"]["literal_registered_state_id"] is None
    assert cap2["a2"]["scientific_tuple"] == [5, 5, 1, 9, 7]
    assert cap2["representation_invariant_checks"][
        "a1_scientific_equals_registered_ii"
    ] is True
    assert cap2["representation_invariant_checks"][
        "a2_scientific_equals_registered_aa"
    ] is True

    capacity_p = runner.optimizer_cell(
        _member(2, 1, 4),
        payload_words=1,
        capacity_factor=1,
    )
    assert capacity_p["a1"]["endpoint_id"] == "I0+C1"
    assert capacity_p["a2"]["endpoint_id"] == "C0+Y1"
    assert capacity_p["a1"]["scientific_tuple"] == [7, 13, 1, 13, 11]
    assert capacity_p["a2"]["scientific_tuple"] == [7, 13, 1, 13, 11]
    assert capacity_p["representation_invariant_checks"][
        "a1_a2_scientific_equal"
    ] is True
    assert capacity_p["canonical_tie_diagnostics"][
        "a1_a2_final_schedule_bytes_equal"
    ] is False


def test_case_cli_emits_canonical_source_bound_receipt(
    tmp_path: Path,
) -> None:
    output = tmp_path / "receipt.json"
    assert probe.main(
        ["--case", "1,1,1", "--output", str(output)]
    ) == 0
    raw = output.read_bytes()
    assert raw.endswith(b"\n")
    envelope = json.loads(raw.decode("ascii"))
    assert raw[:-1] == probe.canonical_json_bytes(envelope)
    receipt_bytes = probe.canonical_json_bytes(envelope["receipt"])
    assert envelope["receipt_sha256"] == hashlib.sha256(
        receipt_bytes
    ).hexdigest()

    receipt = envelope["receipt"]
    assert receipt["requested_scope"] == "case"
    assert receipt["optimizer_replay"]["summary"][
        "primary_representation_invariant_checks"
    ]["all_primary_checks_passed"] is True
    assert receipt["claim_boundary"]["runtime_equivalence_claimed"] is False
    assert receipt["claim_boundary"][
        "fabric_simulator_execution_verified"
    ] is False
    assert receipt["claim_boundary"]["chemistry_input_used"] is False
    assert receipt["claim_boundary"][
        "physical_wse3_execution_verified"
    ] is False
    source_paths = {
        item["path"] for item in receipt["source_hashes"]
    }
    assert "tools/run_experiment017_rectilinear_production_probe.py" in (
        source_paths
    )


@pytest.mark.skipif(
    os.environ.get("WAFERQEQ_RUN_RECTILINEAR_CORE_PROBE") != "1",
    reason=(
        "explicit slow/manual gate; set "
        "WAFERQEQ_RUN_RECTILINEAR_CORE_PROBE=1"
    ),
)
def test_complete_core_replay_manual_gate() -> None:
    envelope = probe.build_receipt(scope="core", certify=False)
    receipt = envelope["receipt"]
    assert receipt["candidate_audit"]["summary"]["parent_count"] == 36
    summary = receipt["optimizer_replay"]["summary"]
    assert summary["optimizer_cell_count"] == 144
    primary = summary["primary_representation_invariant_checks"]
    assert primary["capacity_2p_a1_scientific_equals_registered_ii"][
        "observation_count"
    ] == 72
    assert primary["capacity_2p_a2_scientific_equals_registered_aa"][
        "observation_count"
    ] == 72
    assert primary["capacity_p_a1_a2_scientific_equal"][
        "observation_count"
    ] == 72
    assert primary["all_primary_checks_passed"] is True
    diagnostics = summary["canonical_tie_diagnostics_not_primary_failures"]
    assert set(
        diagnostics["capacity_2p_a2_nonliteral_aa_parent_ids"]
    ) == EXCEPTION_2P_IDS
    assert set(
        diagnostics[
            "capacity_p_a1_a2_schedule_byte_mismatch_parent_ids"
        ]
    ) == CAPACITY_P_BYTE_MISMATCH_IDS
