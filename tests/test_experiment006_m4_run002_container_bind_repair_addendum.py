from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/006_cho105_sparse_wse"
ADDENDUM = EXP / "M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_2026-08-17.md"
AMENDMENT_3 = EXP / "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
AMENDMENT_3_RECEIPT = (
    ROOT
    / "provenance/protocol_freezes/"
    "m4_sparse_multicast_amendment_3_freeze_v1.json"
)
ACTIVATION_REPAIR_RECEIPT = (
    ROOT / "provenance/protocol_freezes/"
    "m4_sparse_multicast_run002_activation_repair_v1.json"
)
Q3_CLOSURE = (
    ROOT / "provenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json"
)

G3_COMMIT = "33deff448d313e99e7e443aa8ea8cdb60d823c2a"
AMENDMENT_3_BYTES = 8468
AMENDMENT_3_SHA256 = (
    "29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327"
)
AMENDMENT_3_RECEIPT_BYTES = 5986
AMENDMENT_3_RECEIPT_SHA256 = (
    "e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08"
)
ACTIVE_AMENDMENT_3_RECEIPT_BYTES = 5329
ACTIVE_AMENDMENT_3_RECEIPT_SHA256 = (
    "6df08c80c370e9320520ad2fa257e1c1862c4da4a068501788e12c81d60d9e2e"
)
G10_COMMIT = "9c9208687b6f377d855f7837e2ad085b07461769"
Q6_COMMIT = "94c00328a26a76a4ec13343b7e7492a39ca18208"
HISTORICAL_RECEIPT_BLOB = "53fbf5b72ed2a59c083010937c8f1f99844d4b5b"
Q3_CLOSURE_BYTES = 9609
Q3_CLOSURE_SHA256 = (
    "a23a399a7a5a57428455c0ea466e6d4c0e5a023cd010d0a057c797a44837d247"
)
SHELL_V5_SHA256 = (
    "5b5787d3fb61d734060bfa8e7f8333016d93f96ae3209970ed2ba0beb71fbbe7"
)
PYTHON_V4_SHA256 = (
    "bd036baaab74c16124b92858769c97cc946c68fd70cda8455b9286872d77fa00"
)


class DuplicateKeyError(ValueError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(key)
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant: {value}")


def _strict_json(payload: str) -> dict[str, Any]:
    value = json.loads(
        payload,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_constant,
    )
    assert isinstance(value, dict)
    return value


def _activation_repair() -> dict[str, Any]:
    payload = ACTIVATION_REPAIR_RECEIPT.read_bytes()
    text = payload.decode("utf-8")
    assert text.encode("utf-8") == payload
    repair = _strict_json(text)
    assert repair["schema"] == (
        "waferqeq.m4-sparse-multicast-run002-activation-repair-freeze"
    )
    assert repair["version"] == 1
    return repair


def _historical_inactive_amendment3() -> dict[str, Any]:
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
        "bytes": AMENDMENT_3_RECEIPT_BYTES,
        "sha256": AMENDMENT_3_RECEIPT_SHA256,
        "record": record,
    }
    return record


def _contract() -> dict[str, Any]:
    text = ADDENDUM.read_text(encoding="utf-8")
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        flags=re.DOTALL,
    )
    assert match is not None
    return _strict_json(match.group(1))


def _closure() -> dict[str, Any]:
    payload = Q3_CLOSURE.read_bytes()
    assert payload.decode("utf-8").encode("utf-8") == payload
    return _strict_json(payload.decode("utf-8"))


def test_predecessor_amendment_and_inactive_receipt_bytes_are_preserved() -> None:
    assert AMENDMENT_3.stat().st_size == AMENDMENT_3_BYTES
    assert _sha256(AMENDMENT_3) == AMENDMENT_3_SHA256
    historical_receipt = _historical_inactive_amendment3()
    assert historical_receipt["status"] == "owner-review-pending-inactive"
    assert historical_receipt["authority"]
    assert not any(historical_receipt["authority"].values())

    assert AMENDMENT_3_RECEIPT.stat().st_size == ACTIVE_AMENDMENT_3_RECEIPT_BYTES
    assert _sha256(AMENDMENT_3_RECEIPT) == ACTIVE_AMENDMENT_3_RECEIPT_SHA256
    live_receipt = _strict_json(AMENDMENT_3_RECEIPT.read_text(encoding="utf-8"))
    assert live_receipt["status"] == "active-owner-authorized"
    assert _activation_repair()["bindings"]["prior_active_amendment_3_receipt"] == {
        "path": (
            "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
        ),
        "bytes": ACTIVE_AMENDMENT_3_RECEIPT_BYTES,
        "sha256": ACTIVE_AMENDMENT_3_RECEIPT_SHA256,
    }

    preserved = _contract()["preserved_predecessors"]
    assert preserved["g3_commit"] == G3_COMMIT
    assert preserved["amendment_3"] == {
        "path": (
            "experiments/006_cho105_sparse_wse/"
            "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
        ),
        "bytes": AMENDMENT_3_BYTES,
        "sha256": AMENDMENT_3_SHA256,
    }
    assert preserved["amendment_3_inactive_receipt_path"] == (
        "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
    )
    assert preserved["amendment_3_and_receipt_modified_by_addendum"] is False


def test_q3_attempt001_closure_is_exact_and_terminal() -> None:
    assert Q3_CLOSURE.stat().st_size == Q3_CLOSURE_BYTES
    assert _sha256(Q3_CLOSURE) == Q3_CLOSURE_SHA256
    closure = _closure()
    bound = _contract()["q3_attempt001"]

    assert closure["schema"] == (
        "waferqeq.m4-run002-q3-preactivation-failure-closure"
    )
    assert closure["version"] == 1
    assert closure["status"] == (
        "consumed-terminal-compiler-free-qualification-failure"
    )
    assert closure["git"]["head"] == G3_COMMIT
    assert closure["terminal_failure"] == {
        "container_archive_visible": False,
        "duration_seconds": 4.84,
        "failure_class": "container-path-visibility",
        "failure_partition": {
            "run001_failure_closure_tests": 3,
            "run002_activation_gate_tests": 24,
        },
        "pytest_exit_status": 1,
        "stage": "focused-pytest",
        "tests_collected": 256,
        "tests_failed": 27,
        "tests_passed": 229,
    }
    assert bound["closure"] == {
        "path": (
            "provenance/m4/"
            "m4_run002_q3_attempt001_failure_closure_v1.json"
        ),
        "bytes": Q3_CLOSURE_BYTES,
        "sha256": Q3_CLOSURE_SHA256,
    }
    assert bound["status"] == closure["status"]
    assert bound["failure_class"] == closure["root_cause"]["classification"]
    assert bound["tests_collected"] == 256
    assert bound["tests_passed"] == 229
    assert bound["tests_failed"] == 27
    assert bound["compiler_executed"] is False
    assert bound["simulator_or_runtime_executed"] is False
    assert bound["timing_or_outcomes_observed"] is False
    assert bound["run002_claim_created"] is False
    assert bound["run002_results_created"] is False
    assert closure["created"] == {
        "q3": False,
        "run002_claim": False,
        "run002_results": False,
    }
    assert closure["recovery"] == {
        "attempt001_retained_terminal": True,
        "automatic_retry_authorized": False,
        "deletion_authorized": False,
        "next_attempt_requires_fresh_namespaces": True,
        "overwrite_authorized": False,
    }


def test_probe_binding_is_exact_external_observation_not_campaign_authority() -> None:
    probe = _contract()["capability_probe"]
    assert probe["authorization_scope"] == (
        "exactly-one-compiler-free-v5-v4-bind-capability-probe"
    )
    assert probe["remote_namespace"] == (
        "/home/ubuntu/wafer-qeq-m4-cs-python-bind-probe-v5"
    )
    assert probe["retained_outside_git"] is True
    assert probe["frozen_programs"] == {
        "shell_v5": {
            "bytes": 10495,
            "mode": "0400",
            "sha256": SHELL_V5_SHA256,
        },
        "python_v4": {
            "bytes": 3382,
            "mode": "0400",
            "sha256": PYTHON_V4_SHA256,
        },
    }
    expected_result = {
        "mountinfo_read_only_directory": True,
        "mountinfo_read_only_file": True,
        "mountinfo_read_write_directory": True,
        "read_only_directory_write_rejected_with_erofs": True,
        "read_only_file_write_rejected_with_erofs": True,
        "read_only_inputs_visible": True,
        "read_write_marker_created": True,
        "status": "mount-contract-passed",
        "unbound_control_visible": False,
    }
    assert probe["result"] == expected_result
    exact_stdout = (
        "RESULT_JSON="
        + json.dumps(expected_result, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")
    assert len(exact_stdout) == probe["result_stdout"]["bytes"] == 352
    assert hashlib.sha256(exact_stdout).hexdigest() == (
        probe["result_stdout"]["sha256"]
    )
    assert probe["exit_status"] == {
        "bytes": 2,
        "sha256": (
            "9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa"
        ),
        "value": 0,
    }
    marker = b"waferqeq-bind-probe-readwrite-v5\n"
    assert len(marker) == probe["read_write_marker"]["bytes"] == 33
    assert hashlib.sha256(marker).hexdigest() == (
        probe["read_write_marker"]["sha256"]
    )
    assert probe["pre_process_census"]["relevant_processes"] == []
    assert probe["post_process_census"]["relevant_processes"] == []
    assert probe["namespace_inventory"] == {
        "directories": 8,
        "directory_mode": "0700",
        "regular_files": 13,
        "symlinks": 0,
        "special_files": 0,
        "tmp_empty": True,
    }
    assert probe["run002_claim_absent"] is True
    assert probe["compiler_simulator_runtime_timing_or_wse_executed"] is False
    assert probe["run002_wrapper_executed"] is False
    assert "does not qualify or authorize" in probe["claim_boundary"]


def test_addendum_is_strictly_non_authorizing_and_requires_g4_then_q4() -> None:
    contract = _contract()
    text = ADDENDUM.read_text(encoding="utf-8")
    assert contract["schema"] == (
        "waferqeq.m4-run002-container-bind-repair-addendum-v1"
    )
    assert contract["version"] == 1
    assert contract["status"] == (
        "compiler-free-procedural-recovery-no-authority"
    )
    assert contract["authority"]
    assert not any(contract["authority"].values())
    assert contract["scientific_contract_changed"] is False
    assert contract["required_sequence"] == {
        "g4": (
            "tracked procedural wrapper, gate, test, closure, and addendum "
            "repair commit"
        ),
        "q4": "fresh compiler-free qualification bound to the exact G4 commit",
        "activation": (
            "separate owner-approved active Amendment 3 receipt bound to "
            "exact G4 and Q4 bytes"
        ),
        "order": ["G4", "Q4", "separate-owner-activation"],
        "q4_must_pass_before_activation": True,
        "fresh_q4_namespaces_required": True,
        "q3_attempt001_reuse_authorized": False,
    }
    assert contract["prospective_q4_identity"] == {
        "path": (
            "provenance/qualifications/"
            "m4_sparse_multicast_run002_preactivation_v2.json"
        ),
        "schema": (
            "waferqeq.m4-sparse-multicast-"
            "run002-preactivation-qualification"
        ),
        "version": 2,
        "required_status": "compiler-free-run002-preactivation-passed",
        "sha256": None,
        "bytes": None,
        "authority_granted_by_identity": False,
    }
    assert "grants no compile or execution authority" in text
    assert "G4 is not qualified merely by being committed" in text
    assert "Only after G4 and Q4 pass" in text
    assert "confer no authority to compile or execute" in text


@pytest.mark.parametrize(
    "payload",
    [
        '{"x":1,"x":2}',
        '{"x":NaN}',
        '{"x":Infinity}',
    ],
)
def test_strict_json_rejects_ambiguous_values(payload: str) -> None:
    with pytest.raises((DuplicateKeyError, ValueError)):
        _strict_json(payload)
