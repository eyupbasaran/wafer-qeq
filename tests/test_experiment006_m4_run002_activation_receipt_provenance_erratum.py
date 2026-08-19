from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ERRATUM = (
    ROOT / "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_2026-08-19.md"
)
REPAIR_RECEIPT = (
    ROOT / "provenance/protocol_freezes/"
    "m4_sparse_multicast_run002_activation_repair_v1.json"
)

ERRATUM_BYTES = 4102
ERRATUM_SHA256 = "2fb1f90fb6d6aa1430a6a56991933ca74ad871643a6aee5e556908a07e13328e"
REPAIR_RECEIPT_BYTES = 9511
REPAIR_RECEIPT_SHA256 = (
    "2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec"
)
G10 = "9c9208687b6f377d855f7837e2ad085b07461769"
Q6 = "94c00328a26a76a4ec13343b7e7492a39ca18208"
A = "128bb33412f4cc786632f992ce5e0edcda8d742d"
HISTORICAL_BLOB = "53fbf5b72ed2a59c083010937c8f1f99844d4b5b"
HISTORICAL_SHA256 = "e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08"
ACTIVE_AMENDMENT_3_SHA256 = (
    "6df08c80c370e9320520ad2fa257e1c1862c4da4a068501788e12c81d60d9e2e"
)


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _receipt() -> tuple[bytes, dict[str, Any]]:
    raw = REPAIR_RECEIPT.read_bytes()
    record = json.loads(raw)
    assert isinstance(record, dict)
    return raw, record


def test_erratum_identity_and_append_only_scope_are_exact() -> None:
    raw = ERRATUM.read_bytes()
    assert len(raw) == ERRATUM_BYTES
    assert _sha256(raw) == ERRATUM_SHA256
    assert b"\r" not in raw and b"\x00" not in raw and raw.endswith(b"\n")
    text = raw.decode("ascii")
    for statement in (
        "does not alter the M4 scientific source",
        "does not authorize execution",
        "The repair is forward-only",
        "There is no duplicate deterministic\npytest suite after the claim",
    ):
        assert statement in text


def test_inactive_repair_receipt_is_canonical_and_grants_no_authority() -> None:
    raw, record = _receipt()
    assert len(raw) == REPAIR_RECEIPT_BYTES
    assert _sha256(raw) == REPAIR_RECEIPT_SHA256
    assert raw == (
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode("ascii")
        + b"\n"
    )
    assert record["schema"] == (
        "waferqeq.m4-sparse-multicast-run002-activation-repair-freeze"
    )
    assert record["version"] == 1
    assert record["status"] == "owner-review-pending-inactive"
    assert record["freeze_date_utc"] is None
    assert record["owner_approval"] is None
    assert set(record["authority"].values()) == {False}


def test_embedded_historical_record_has_exact_git_provenance_and_semantics() -> None:
    _, record = _receipt()
    historical = record["historical_inactive_amendment3"]
    assert {key: historical[key] for key in historical if key != "record"} == {
        "bytes": 5986,
        "git_blob_oid": HISTORICAL_BLOB,
        "path": (
            "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
        ),
        "qualification_custody_commit": Q6,
        "sha256": HISTORICAL_SHA256,
        "source_commit": G10,
    }
    embedded = historical["record"]
    assert embedded["schema"] == "waferqeq.m4-sparse-multicast-amendment-3-freeze"
    assert embedded["status"] == "owner-review-pending-inactive"
    assert embedded["freeze_date_utc"] is None
    assert embedded["owner_approval"] is None
    assert set(embedded["authority"].values()) == {False}
    assert embedded["execution_scope"]["retained"]["conditionally_authorized"] is False


def test_predecessor_and_forward_dynamic_bindings_are_disjoint() -> None:
    _, record = _receipt()
    bindings = record["bindings"]
    assert bindings["prior_activation_commit"] == A
    assert bindings["prior_governance_commit"] == G10
    assert bindings["prior_qualification_custody_commit"] == Q6
    assert bindings["prior_active_amendment_3_receipt"] == {
        "bytes": 5329,
        "path": (
            "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
        ),
        "sha256": ACTIVE_AMENDMENT_3_SHA256,
    }
    assert bindings["preactivation_qualification"] == {
        "bytes": None,
        "path": (
            "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json"
        ),
        "sha256": None,
    }
    for key in (
        "governance_commit",
        "qualification_custody_commit",
        "activation_parent_commit",
    ):
        assert bindings[key] is None


def test_erratum_freezes_preclaim_suite_and_one_file_activation_topology() -> None:
    text = ERRATUM.read_text(encoding="ascii")
    assert "The complete focused compiler-free suite runs before" in text
    assert "It emits no persistent run-002 result or\nJUnit file" in text
    assert "Git custody and the activation gate are rechecked after the suite" in text
    assert "G11 adds this erratum" in text
    assert "Q7 adds one fresh compiler-free preactivation qualification" in text
    assert "A2 changes only the activation-repair receipt" in text
