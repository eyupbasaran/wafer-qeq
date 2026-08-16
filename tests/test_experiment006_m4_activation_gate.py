from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "experiments/006_cho105_sparse_wse/m4_activation_gate.py"
SPEC = importlib.util.spec_from_file_location("m4_activation_gate", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _fixture(tmp_path: Path, *, active: bool = True) -> tuple[Path, Path, Path]:
    amendment = tmp_path / "amendment.md"
    amendment.write_text("prospective amendment\n", encoding="utf-8")
    freeze_1 = tmp_path / "freeze-1.json"
    freeze_1.write_text("{}\n", encoding="utf-8")
    authority = {key: active for key in GATE.REQUIRED_AUTHORITY}
    authority["physical_wse3_execution_authorized"] = False
    receipt = {
        "schema": GATE.SCHEMA,
        "version": 1,
        "status": GATE.ACTIVE_STATUS if active else "owner-review-pending-inactive",
        "authority": authority,
        "bindings": {
            "amendment_2": {"sha256": _sha256(amendment)},
            "amendment_1_freeze": {"sha256": _sha256(freeze_1)},
        },
    }
    receipt_path = tmp_path / "receipt.json"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    return receipt_path, amendment, freeze_1


def test_active_bound_receipt_passes(tmp_path: Path) -> None:
    receipt, amendment, freeze_1 = _fixture(tmp_path)
    result = GATE.validate_activation(receipt, amendment, freeze_1)
    assert result["status"] == "activation-gate-passed"
    assert "no compiler" in result["claim_boundary"]


def test_inactive_receipt_fails_closed(tmp_path: Path) -> None:
    receipt, amendment, freeze_1 = _fixture(tmp_path, active=False)
    with pytest.raises(ValueError, match="inactive"):
        GATE.validate_activation(receipt, amendment, freeze_1)


def test_missing_authority_fails_closed(tmp_path: Path) -> None:
    receipt, amendment, freeze_1 = _fixture(tmp_path)
    record = json.loads(receipt.read_text(encoding="utf-8"))
    record["authority"]["retained_timing_authorized"] = False
    receipt.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ValueError, match="incomplete"):
        GATE.validate_activation(receipt, amendment, freeze_1)


def test_amendment_tamper_fails_closed(tmp_path: Path) -> None:
    receipt, amendment, freeze_1 = _fixture(tmp_path)
    amendment.write_text("changed\n", encoding="utf-8")
    with pytest.raises(ValueError, match="digest differs"):
        GATE.validate_activation(receipt, amendment, freeze_1)


def test_physical_wse_authority_is_rejected(tmp_path: Path) -> None:
    receipt, amendment, freeze_1 = _fixture(tmp_path)
    record = json.loads(receipt.read_text(encoding="utf-8"))
    record["authority"]["physical_wse3_execution_authorized"] = True
    receipt.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ValueError, match="must not authorize"):
        GATE.validate_activation(receipt, amendment, freeze_1)