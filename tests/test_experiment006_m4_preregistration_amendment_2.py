from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/006_cho105_sparse_wse"
AMENDMENT = EXP / "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md"
WRAPPER = EXP / "commands_m4_sparse_multicast.sh"
SCHEDULE = EXP / "m4_sparse_schedule.py"
ABI = EXP / "M4_SPARSE_MULTICAST_ABI.md"
RECEIPT = ROOT / "provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json"
FREEZE_1 = ROOT / "provenance/protocol_freezes/m4_sparse_multicast_amendment_1_freeze_v1.json"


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


def test_amendment_is_prospective_and_outcome_free() -> None:
    text = AMENDMENT.read_text(encoding="utf-8")
    assert "owner-review-pending" in text
    contract = _contract()
    assert contract["authority"] == {
        "compile_authorized": False,
        "execution_authorized": False,
        "frozen": False,
        "observations_recorded": False,
        "owner_review_pending": True,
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


def test_source_bindings_match() -> None:
    bindings = _contract()["source_bindings"]
    for relative, expected in bindings.items():
        assert _sha256(ROOT / relative) == expected


def test_inactive_receipt_binds_amendment_and_prior_freeze() -> None:
    record = json.loads(RECEIPT.read_text(encoding="utf-8"))
    assert record["status"] == "owner-review-pending-inactive"
    assert not any(record["authority"].values())
    assert record["bindings"]["amendment_2"]["sha256"] == _sha256(AMENDMENT)
    assert record["bindings"]["amendment_1_freeze"]["sha256"] == _sha256(FREEZE_1)