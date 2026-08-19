from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/006_cho105_sparse_wse"
DOCUMENT = EXP / "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
RECEIPT = (
    ROOT
    / "provenance/protocol_freezes/"
    "m4_sparse_multicast_amendment_3_freeze_v1.json"
)
ACTIVATION_REPAIR_RECEIPT = (
    ROOT / "provenance/protocol_freezes/"
    "m4_sparse_multicast_run002_activation_repair_v1.json"
)
CLOSURE = ROOT / "provenance/m4/m4_v2_run001_failure_closure_v1.json"
ARCHIVE_MANIFEST = (
    ROOT
    / "provenance/m4/run001-evidence/"
    "m4_v2_run001_failure_archive_manifest_v1.json"
)
AMENDMENT_2_RECEIPT = (
    ROOT
    / "provenance/protocol_freezes/"
    "m4_sparse_multicast_amendment_2_freeze_v1.json"
)
PE = EXP / "pe_m4_sparse_multicast_v2.csl"

F_COMMIT = "c24ec9955f330a81c912a9005d00d938fe83898a"
R_COMMIT = "aac03152703fc91c3d9af7e5cb2ff291289f10a6"
RUN001_ACTIVATION = "478a8079a58af174afd9df70656c5badb7a4f3de"
OLD_PE_SHA256 = "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012"
NEW_PE_SHA256 = "c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2"
G10_COMMIT = "9c9208687b6f377d855f7837e2ad085b07461769"
Q6_COMMIT = "94c00328a26a76a4ec13343b7e7492a39ca18208"
HISTORICAL_RECEIPT_BLOB = "53fbf5b72ed2a59c083010937c8f1f99844d4b5b"
HISTORICAL_RECEIPT_BYTES = 5986
HISTORICAL_RECEIPT_SHA256 = (
    "e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08"
)
ACTIVE_RECEIPT_BYTES = 5329
ACTIVE_RECEIPT_SHA256 = (
    "6df08c80c370e9320520ad2fa257e1c1862c4da4a068501788e12c81d60d9e2e"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _reject_duplicate_keys(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant: {value}")


def _strict_json(path: Path) -> dict[str, object]:
    payload = path.read_bytes()
    text = payload.decode("utf-8")
    assert text.encode("utf-8") == payload
    value = json.loads(
        text,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_constant,
    )
    assert isinstance(value, dict)
    return value


def _activation_repair() -> dict[str, object]:
    repair = _strict_json(ACTIVATION_REPAIR_RECEIPT)
    assert repair["schema"] == (
        "waferqeq.m4-sparse-multicast-run002-activation-repair-freeze"
    )
    assert repair["version"] == 1
    return repair


def _historical_inactive_amendment3() -> dict[str, object]:
    historical = _activation_repair()["historical_inactive_amendment3"]
    assert isinstance(historical, dict)
    record = historical.get("record")
    assert isinstance(record, dict)
    assert historical == {
        "source_commit": G10_COMMIT,
        "qualification_custody_commit": Q6_COMMIT,
        "git_blob_oid": HISTORICAL_RECEIPT_BLOB,
        "path": (
            "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
        ),
        "bytes": HISTORICAL_RECEIPT_BYTES,
        "sha256": HISTORICAL_RECEIPT_SHA256,
        "record": record,
    }
    return record


def _contract() -> dict[str, object]:
    text = DOCUMENT.read_text(encoding="utf-8")
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        flags=re.DOTALL,
    )
    assert match is not None
    return json.loads(match.group(1))


def _executable_csl(text: str) -> str:
    return "\n".join(line.split("//", 1)[0] for line in text.splitlines())


def test_document_and_receipt_grant_no_authority() -> None:
    text = DOCUMENT.read_text(encoding="utf-8")
    contract = _contract()
    receipt = _historical_inactive_amendment3()
    live_receipt = _json(RECEIPT)
    repair = _activation_repair()
    assert "grants no compile or execution authority" in text
    assert contract["document_authority"] == {
        "compile_authorized": False,
        "execution_authorized": False,
        "observations_recorded_for_run002": False,
        "current_authority_source": (
            "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
        ),
    }
    assert receipt["status"] == "owner-review-pending-inactive"
    assert receipt["freeze_date_utc"] is None
    assert receipt["owner_approval"] is None
    assert receipt["authority"] and not any(receipt["authority"].values())
    assert set(receipt) == {
        "schema",
        "version",
        "status",
        "freeze_date_utc",
        "authority",
        "owner_approval",
        "execution_scope",
        "pre_activation_observations",
        "bindings",
        "claim_boundary",
    }
    assert RECEIPT.stat().st_size == ACTIVE_RECEIPT_BYTES
    assert _sha256(RECEIPT) == ACTIVE_RECEIPT_SHA256
    assert live_receipt["status"] == "active-owner-authorized"
    assert repair["bindings"]["prior_active_amendment_3_receipt"] == {
        "path": (
            "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
        ),
        "bytes": ACTIVE_RECEIPT_BYTES,
        "sha256": ACTIVE_RECEIPT_SHA256,
    }


def test_run001_closure_and_archive_are_exactly_bound() -> None:
    contract = _contract()
    predecessor = contract["predecessor"]
    closure = _json(CLOSURE)
    archive = _json(ARCHIVE_MANIFEST)
    assert predecessor["run001_activation_commit"] == RUN001_ACTIVATION
    assert predecessor["failure_closure_commit"] == F_COMMIT
    assert predecessor["source_repair_commit"] == R_COMMIT
    assert predecessor["run001_failure_closure"] == {
        "path": "provenance/m4/m4_v2_run001_failure_closure_v1.json",
        "bytes": CLOSURE.stat().st_size,
        "sha256": _sha256(CLOSURE),
    }
    assert predecessor["run001_archive_manifest"] == {
        "path": (
            "provenance/m4/run001-evidence/"
            "m4_v2_run001_failure_archive_manifest_v1.json"
        ),
        "bytes": ARCHIVE_MANIFEST.stat().st_size,
        "sha256": _sha256(ARCHIVE_MANIFEST),
    }
    assert predecessor["external_archive"] == {
        "name": archive["archive"]["name"],
        "bytes": archive["archive"]["bytes"],
        "sha256": archive["archive"]["sha256"],
        "retained_outside_repository": True,
    }
    assert closure["custody"]["activation_commit"] == RUN001_ACTIVATION


def test_run001_observation_is_terminal_and_has_no_downstream_result() -> None:
    observed = _contract()["run001_terminal_observation"]
    closure = _json(CLOSURE)
    assert observed == {
        "campaign_id": "m4-v2-run-001",
        "status": "consumed-terminal-compile-syntax-failure",
        "compiler_executed": True,
        "compiled_tree_audit_executed": False,
        "materialization_executed": False,
        "fabric_simulator_executed": False,
        "timer_free_qualification_executed": False,
        "retained_timing_executed": False,
        "chemistry_outcome_observed": False,
        "performance_outcome_observed": False,
        "physical_wse3_executed": False,
    }
    assert closure["status"] == observed["status"]
    assert closure["compiler_failure"]["compiler_observed"] is True
    for key in (
        "compiled_tree_audit_executed",
        "materialization_executed",
        "fabric_simulator_executed",
        "timer_free_qualification_executed",
        "retained_timing_executed",
        "chemistry_outcome_observed",
        "performance_outcome_observed",
        "physical_wse3_executed",
    ):
        assert closure["downstream_absence"][key] is False


def test_repair_is_exact_twelve_token_reverse_normalization() -> None:
    repair = _contract()["lexical_repair"]
    payload = PE.read_bytes()
    text = payload.decode("utf-8")
    executable = _executable_csl(text)
    assert repair["before"] == {
        "bytes": 30728,
        "sha256": OLD_PE_SHA256,
        "identifier": "packed",
    }
    assert repair["after"] == {
        "bytes": 30800,
        "sha256": NEW_PE_SHA256,
        "identifier": "packed_index",
    }
    assert len(payload) == repair["after"]["bytes"]
    assert hashlib.sha256(payload).hexdigest() == repair["after"]["sha256"]
    assert len(re.findall(r"\bpacked_index\b", executable)) == 12
    assert re.search(r"\bpacked\b", executable) is None
    normalized = re.sub(rb"\bpacked_index\b", b"packed", payload)
    assert len(normalized) == repair["before"]["bytes"]
    assert hashlib.sha256(normalized).hexdigest() == repair["before"]["sha256"]
    assert repair["executable_identifier_token_replacements_exactly"] == 12
    assert repair["reverse_normalization_reconstructs_before_bytes"] is True
    assert repair["scientific_logic_changed"] is False
    assert repair["compiler_acceptance_observed"] is False


def test_scientific_contract_and_run002_process_order_are_unchanged() -> None:
    contract = _contract()
    assert contract["scientific_contract"] == {
        "arms": {"P": "packed_exact", "S": "packed_sparse"},
        "control_denominator": "same-image-P",
        "fixed_process_order": ["P", "S", "S", "P"],
        "primary_difference": "D_r = C_S,r - C_P,r",
        "primary_statistic": "median_r(D_r)",
        "directional_support": ("median_r(D_r) < 0 and every retained D_r < 0"),
        "correctness_mandatory": True,
        "strong_effect_threshold_percent": 5,
    }
    run002 = contract["proposed_run002"]
    assert run002["campaign_id"] == "m4-v2-run-002"
    assert run002["machine_global_claim"] == (
        "/home/ubuntu/.waferqeq-m4-v2-run-002.claim"
    )
    assert run002["results_root"] == "results/m4-v2-run-002"
    assert run002["compile"]["cslc_invocations_exactly"] == 1
    assert run002["compile"]["compiled_tree_audit_invocations_exactly"] == 1
    assert run002["qualification"]["arm_order"] == ["P", "S"]
    assert run002["qualification"]["total_processes_exactly"] == 4
    assert run002["retained"]["arm_order"] == ["P", "S", "S", "P"]
    assert run002["retained"]["total_processes_exactly"] == 6
    assert run002["retained"]["conditionally_authorized"] is False
    assert run002["automatic_retry_authorized"] is False
    assert run002["physical_wse3_execution_authorized"] is False

    scope = _historical_inactive_amendment3()["execution_scope"]
    assert scope["campaign_id"] == "m4-v2-run-002"
    assert scope["campaigns_maximum"] == 1
    assert scope["machine_global_claim"] == (
        "/home/ubuntu/.waferqeq-m4-v2-run-002.claim"
    )
    assert scope["results_root"] == "results/m4-v2-run-002"
    assert scope["prior_campaign"] == {
        "campaign_id": "m4-v2-run-001",
        "machine_global_claim": ("/home/ubuntu/.waferqeq-m4-v2-run-001.claim"),
        "consumed": True,
        "deletion_rename_or_reuse_authorized": False,
    }
    assert scope["compile"] == {
        "cslc_invocations_exactly": 1,
        "compiled_tree_audit_invocations_exactly": 1,
        "layout": (
            "experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl"
        ),
        "arch": "wse3",
        "calibration_compile_authorized": False,
        "automatic_retry_authorized": False,
    }
    assert scope["qualification"]["arm_order"] == ["P", "S"]
    assert scope["qualification"]["total_processes_exactly"] == 4
    assert scope["qualification"]["must_pass_before_retained"] is True
    assert scope["retained"]["conditionally_authorized"] is False
    assert scope["retained"]["arm_order"] == ["P", "S", "S", "P"]
    assert scope["retained"]["total_processes_exactly"] == 6


def test_future_hashes_are_deferred_without_circular_binding() -> None:
    future = _contract()["future_artifacts"]
    assert future == {
        "activation_gate_path": (
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"
        ),
        "wrapper_path": (
            "experiments/006_cho105_sparse_wse/"
            "commands_m4_sparse_multicast_run002.sh"
        ),
        "preactivation_qualification_path": (
            "provenance/qualifications/"
            "m4_sparse_multicast_run002_preactivation_v1.json"
        ),
        "activation_receipt_path": (
            "provenance/protocol_freezes/"
            "m4_sparse_multicast_amendment_3_freeze_v1.json"
        ),
        "hashes_deferred_to_preactivation_and_active_receipt": True,
    }
    serialized = json.dumps(_contract(), sort_keys=True)
    assert "m4_run002_activation_gate.py" in serialized
    assert "commands_m4_sparse_multicast_run002.sh" in serialized
    assert "gate_sha256" not in serialized
    assert "wrapper_sha256" not in serialized


def test_inactive_receipt_binds_only_stable_predecessor_bytes() -> None:
    receipt = _historical_inactive_amendment3()
    bindings = receipt["bindings"]
    assert receipt["schema"] == "waferqeq.m4-sparse-multicast-amendment-3-freeze"
    assert receipt["version"] == 1
    assert bindings["failure_closure_commit"] == F_COMMIT
    assert bindings["source_repair_commit"] == R_COMMIT
    assert bindings["run001_activation_commit"] == RUN001_ACTIVATION
    for key, path in (
        ("amendment_3", DOCUMENT),
        ("amendment_2_receipt", AMENDMENT_2_RECEIPT),
        ("run001_failure_closure", CLOSURE),
        ("run001_archive_manifest", ARCHIVE_MANIFEST),
    ):
        assert bindings[key]["sha256"] == _sha256(path)
        assert bindings[key]["bytes"] == path.stat().st_size
    assert bindings["external_run001_archive"] == {
        "sibling_filename": ("wafer-qeq-m4-run-001-compile-failure-478a8079.tar"),
        "location_policy": "sibling-of-repository-root",
        "sha256": ("e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3"),
        "bytes": 133120,
    }
    assert bindings["repaired_pe"]["after_sha256"] == NEW_PE_SHA256
    assert bindings["repaired_pe"]["after_bytes"] == 30800
    assert bindings["repaired_pe"]["before_sha256"] == OLD_PE_SHA256
    assert bindings["repaired_pe"]["before_bytes"] == 30728
    assert (
        bindings["repaired_pe"]["executable_identifier_token_replacements_exactly"]
        == 12
    )
    assert (
        bindings["repaired_pe"]["reverse_normalization_reconstructs_before_bytes"]
        is True
    )
    assert bindings["preactivation_qualification"] == {
        "path": (
            "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v1.json"
        ),
        "sha256": None,
        "bytes": None,
    }
    assert bindings["governance_commit"] is None
    assert bindings["qualification_custody_commit"] is None
    assert bindings["activation_parent_commit"] is None


def test_run002_preactivation_observations_and_nonclaims_are_all_false() -> None:
    receipt = _json(RECEIPT)
    observations = receipt["pre_activation_observations"]
    assert observations["historical_run001"]["compiler_executed"] is True
    assert sum(observations["historical_run001"].values()) == 1
    assert observations["run002_pre_activation"]
    assert not any(observations["run002_pre_activation"].values())
    assert not any(_contract()["nonclaims"].values())
