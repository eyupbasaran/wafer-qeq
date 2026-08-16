from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/006_cho105_sparse_wse"
AMENDMENT = EXP / "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md"
WRAPPER = EXP / "commands_m4_sparse_multicast.sh"
SCHEDULE = EXP / "m4_sparse_schedule.py"
ABI = EXP / "M4_SPARSE_MULTICAST_ABI.md"
RECEIPT = ROOT / "provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json"
FREEZE_1 = ROOT / "provenance/protocol_freezes/m4_sparse_multicast_amendment_1_freeze_v1.json"
PREACTIVATION = (
    ROOT
    / "provenance/qualifications/m4_sparse_multicast_one_shot_repair_v1.json"
)
GATE_PATH = EXP / "m4_activation_gate.py"
GATE_SPEC = importlib.util.spec_from_file_location("m4_activation_gate_real", GATE_PATH)
assert GATE_SPEC is not None and GATE_SPEC.loader is not None
GATE = importlib.util.module_from_spec(GATE_SPEC)
GATE_SPEC.loader.exec_module(GATE)
FAILURE_VERIFIER_PATH = ROOT / "tools/verify_m4_v2_run001_failure_closure.py"
FAILURE_SPEC = importlib.util.spec_from_file_location(
    "m4_run001_failure_closure_historical", FAILURE_VERIFIER_PATH
)
assert FAILURE_SPEC is not None and FAILURE_SPEC.loader is not None
FAILURE_VERIFIER = importlib.util.module_from_spec(FAILURE_SPEC)
sys.modules[FAILURE_SPEC.name] = FAILURE_VERIFIER
FAILURE_SPEC.loader.exec_module(FAILURE_VERIFIER)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _contract() -> dict[str, object]:
    text = AMENDMENT.read_text(encoding="utf-8")
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        re.DOTALL,
    )
    assert match is not None
    return json.loads(match.group(1))


def test_amendment_document_grants_no_authority_and_is_outcome_free() -> None:
    text = AMENDMENT.read_text(encoding="utf-8")
    assert "grants no authority by itself" in text
    contract = _contract()
    assert contract["document_authority"] == {
        "compile_authorized": False,
        "execution_authorized": False,
        "observations_recorded": False,
        "current_authority_source": (
            "provenance/protocol_freezes/"
            "m4_sparse_multicast_amendment_2_freeze_v1.json"
        ),
    }


def test_scientific_contract_is_unchanged() -> None:
    scientific = _contract()["scientific_contract"]
    assert scientific["arms"] == {"P": "packed_exact", "S": "packed_sparse"}
    assert scientific["fixed_process_order"] == ["P", "S", "S", "P"]
    assert scientific["strong_effect_threshold_percent"] == 5.0


def test_wrapper_binds_all_governance_files() -> None:
    text = WRAPPER.read_text(encoding="utf-8")
    for token in (
        "M4_AMENDMENT_1_RELATIVE",
        "M4_AMENDMENT_1_FREEZE_RELATIVE",
        "M4_AMENDMENT_2_RELATIVE",
        "M4_AMENDMENT_2_FREEZE_RELATIVE",
    ):
        assert token in text
    for copied in (
        "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md",
        "m4_sparse_multicast_amendment_1_freeze_v1.json",
        "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md",
        "m4_sparse_multicast_amendment_2_freeze_v1.json",
    ):
        assert text.count(copied) >= 3


def test_activation_gate_precedes_campaign_namespace_creation() -> None:
    text = WRAPPER.read_text(encoding="utf-8")
    assert text.index("m4_activation_gate.py") < text.index("campaign_request=")


def test_focused_gate_includes_governance_tests() -> None:
    text = WRAPPER.read_text(encoding="utf-8")
    assert "test_experiment006_m4_preregistration_amendment_1.py" in text
    assert "test_experiment006_m4_preregistration_amendment_2.py" in text
    assert "test_experiment006_m4_activation_gate.py" in text


def test_same_image_control_wording_is_corrected() -> None:
    schedule = SCHEDULE.read_text(encoding="utf-8")
    abi = ABI.read_text(encoding="utf-8")
    assert "accepted exact allgather control" not in schedule
    assert "packed-exact P" in schedule
    assert "historical accepted M3 allgather" in abi


def test_source_bindings_match_authenticated_run001_manifest() -> None:
    bindings = _contract()["source_bindings"]
    closure, _manifest = FAILURE_VERIFIER.load_closure()
    assert closure["source_manifest"]["amendment_2_source_bindings"] == bindings
    assert closure["status"] == "consumed-terminal-compile-syntax-failure"
    assert closure["campaign"]["id"] == "m4-v2-run-001"
    assert closure["campaign"]["repository_head"] == (
        "478a8079a58af174afd9df70656c5badb7a4f3de"
    )
    assert closure["custody"]["activation_receipt_sha256"] == _sha256(RECEIPT)

def test_receipt_state_is_consistent_bound_and_gate_checked() -> None:
    record = json.loads(RECEIPT.read_text(encoding="utf-8"))
    assert record["schema"] == "waferqeq.m4-sparse-multicast-amendment-2-freeze"
    assert record["version"] == 1
    amendment_binding = record["bindings"]["amendment_2"]
    assert amendment_binding == {
        "path": (
            "experiments/006_cho105_sparse_wse/"
            "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md"
        ),
        "sha256": _sha256(AMENDMENT),
        "bytes": AMENDMENT.stat().st_size,
    }
    freeze_binding = record["bindings"]["amendment_1_freeze"]
    assert freeze_binding == {
        "path": (
            "provenance/protocol_freezes/"
            "m4_sparse_multicast_amendment_1_freeze_v1.json"
        ),
        "sha256": _sha256(FREEZE_1),
        "bytes": FREEZE_1.stat().st_size,
    }
    gate_args = (RECEIPT, AMENDMENT, FREEZE_1, PREACTIVATION)
    if record["status"] == "owner-review-pending-inactive":
        assert record["authority"] == {
            "owner_review_completed": False,
            "procedural_repair_bytes_frozen": False,
            "compile_authorized": False,
            "materialization_authorized": False,
            "fabric_simulator_execution_authorized": False,
            "retained_timing_authorized": False,
            "outcome_access_authorized": False,
            "physical_wse3_execution_authorized": False,
        }
        assert record["bindings"]["base_commit"] == (
            "5225f6a0ca9e97c62104cd17799a370d97510987"
        )
        assert record["activation_source"] == (
            "separate explicit owner approval still required"
        )
        assert not any(record["nonclaims"].values())
        with pytest.raises(ValueError, match="activation receipt is inactive"):
            GATE.validate_activation(*gate_args)
        return
    assert record["status"] == "active-owner-authorized"
    assert record["authority"] == GATE.EXPECTED_AUTHORITY
    assert record["owner_approval"] == GATE.EXPECTED_OWNER_APPROVAL
    assert record["execution_scope"] == GATE.EXPECTED_EXECUTION_SCOPE
    assert record["bindings"]["preactivation_qualification"]["sha256"] == (
        _sha256(PREACTIVATION)
    )
    assert record["bindings"]["qualified_source_commit"] == (
        "edf1b4a21982f5297d543ef503b955961afc45c3"
    )
    assert record["bindings"]["qualification_custody_commit"] == (
        "cb9e095478c3a28d90a6463b66e75bc9e53393af"
    )
    result = GATE.validate_activation(*gate_args)
    assert result["status"] == "activation-gate-passed"
    assert result["receipt_sha256"] == _sha256(RECEIPT)
    assert result["amendment_2_sha256"] == _sha256(AMENDMENT)
    assert result["preactivation_qualification_sha256"] == _sha256(PREACTIVATION)
