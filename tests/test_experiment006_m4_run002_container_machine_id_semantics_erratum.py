from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
ERRATUM = (
    ROOT / "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_2026-08-18.md"
)
CLOSURE = (
    ROOT / "provenance/m4/"
    "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
)
ERRATUM_BYTES = 8042
ERRATUM_SHA256 = "3f69d17845bbec040a561284f2e62c0096c613e70751a61eaf63241a4d1ec40b"
CLOSURE_BYTES = 14582
CLOSURE_SHA256 = "38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8"
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
HOST_SHA256 = "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"


class DuplicateKeyError(ValueError):
    pass


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(key)
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(value)


def _reject_float(value: str) -> None:
    raise ValueError(value)


def _strict_json(payload: str) -> dict[str, Any]:
    value = json.loads(
        payload,
        object_pairs_hook=_pairs,
        parse_constant=_reject_constant,
        parse_float=_reject_float,
    )
    assert isinstance(value, dict)
    return value


def _contract() -> dict[str, Any]:
    raw = ERRATUM.read_bytes()
    assert (len(raw), hashlib.sha256(raw).hexdigest()) == (
        ERRATUM_BYTES,
        ERRATUM_SHA256,
    )
    match = re.search(
        rb"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        rb"<!-- CONTRACT:END -->",
        raw,
        flags=re.DOTALL,
    )
    assert match is not None
    return _strict_json(match.group(1).decode("ascii"))


def test_erratum_and_attempt006_closure_identities_are_exact() -> None:
    contract = _contract()
    closure_raw = CLOSURE.read_bytes()
    assert (len(closure_raw), hashlib.sha256(closure_raw).hexdigest()) == (
        CLOSURE_BYTES,
        CLOSURE_SHA256,
    )
    assert contract["q4_attempt006"]["closure"] == {
        "path": (
            "provenance/m4/"
            "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
        ),
        "bytes": CLOSURE_BYTES,
        "sha256": CLOSURE_SHA256,
    }


def test_attempt006_terminal_frontier_is_exact_and_non_scientific() -> None:
    attempt = _contract()["q4_attempt006"]
    assert attempt["failure_stage"] == "q4-builder"
    assert attempt["failure_class"] == "contained-machine-id-empty-input"
    assert attempt["q4_builder"] == {
        "exit_status": 1,
        "stdout": {"bytes": 0, "sha256": EMPTY_SHA256},
        "stderr": {
            "bytes": 48,
            "sha256": (
                "e8c26346426e584db3aed10097d35530835aa9361b092cc398acaea8d454d437"
            ),
            "exact_utf8": "ERROR: input must not be empty: /etc/machine-id\n",
        },
    }
    assert attempt["qualification_record_created"] is False
    assert attempt["run002_claim_created"] is False
    assert attempt["simulator_or_runtime_executed"] is False
    assert attempt["physical_wse3_executed"] is False
    assert attempt["successful_prefix"] == [
        "package-and-prelaunch-custody",
        "q4-attempt002-failure-replay",
        "q4-attempt003-failure-replay",
        "q4-attempt004-failure-replay",
        "q4-attempt005-failure-replay",
        "bash-syntax",
        "mount-probe-and-home-containment",
        "focused-tests-516-passed-and-junit-verified",
        "corrected-run001-failure-replay",
        "host-only-oracle",
        "inactive-activation-gate",
    ]


def test_host_and_contained_observations_are_distinct() -> None:
    observations = _contract()["machine_identity_observations"]
    assert observations["host"] == {
        "path": "/etc/machine-id",
        "bytes": 33,
        "sha256": HOST_SHA256,
        "regular_non_symlink": True,
        "symlink": False,
    }
    assert observations["contained_builder_view"] == {
        "path": "/etc/machine-id",
        "bytes": 0,
        "sha256": EMPTY_SHA256,
        "regular_non_symlink": True,
        "symlink": False,
    }
    assert observations["container_path_equivalence_assumed"] is False
    assert observations["cause_of_empty_contained_view_observed"] is False


def test_corrected_host_identity_contract_is_fail_closed() -> None:
    corrected = _contract()["corrected_host_machine_identity_contract"]
    assert corrected == {
        "schema": "waferqeq.m4-run002-q4-host-machine-identity-evidence-v1",
        "version": 1,
        "required_status": "host-machine-identity-authenticated",
        "host_path": "/etc/machine-id",
        "host_bytes": 33,
        "host_sha256": HOST_SHA256,
        "host_regular_non_symlink": True,
        "container_path_equivalence_assumed": False,
        "canonical_record_required": True,
        "no_clobber_creation_required": True,
        "host_rehash_before_builder_required": True,
        "builder_contained_machine_id_read_allowed": False,
        "fallback_identity_source_allowed": False,
    }


def test_q4_v6_and_authority_boundary_are_exact() -> None:
    contract = _contract()
    assert contract["schema"] == (
        "waferqeq.m4-run002-container-machine-id-semantics-erratum-v1"
    )
    assert contract["version"] == 1
    assert contract["status"] == "compiler-free-governance-repair-no-authority"
    assert contract["prospective_q4_v6"] == {
        "path": (
            "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json"
        ),
        "schema": "waferqeq.m4-sparse-multicast-run002-preactivation-qualification",
        "version": 6,
        "required_status": "compiler-free-run002-preactivation-passed",
        "attempt006_failure_replay_required": True,
        "host_machine_identity_evidence_required": True,
        "fresh_attempt007_namespaces_required": True,
        "authority_granted_by_identity": False,
        "bytes": None,
        "sha256": None,
    }
    assert contract["scientific_contract_changed"] is False
    assert contract["authority"] and not any(contract["authority"].values())
    assert "no retry" in contract["claim_boundary"]
    assert "physical WSE-3 authority" in contract["claim_boundary"]


def test_predecessor_and_narrative_boundary_are_exact() -> None:
    assert _contract()["predecessor"] == {
        "g8_commit": "77131ff68d2aa59c7b2532a6c7e20fc645f5867e",
        "g8_tree": "903743767c5c89b113dac04d3abdcad411bacbc3",
        "scientific_bytes_changed_by_erratum": False,
    }
    text = ERRATUM.read_text(encoding="utf-8")
    assert "that cause was not observed" in text
    assert "must not read\n`/etc/machine-id` from inside `cs_python`" in text
    assert "does not authorize a fresh qualifier" in text


@pytest.mark.parametrize("payload", ['{"x":1,"x":2}', '{"x":NaN}', '{"x":1.0}'])
def test_strict_json_rejects_duplicate_nonfinite_or_float(payload: str) -> None:
    with pytest.raises((DuplicateKeyError, ValueError)):
        _strict_json(payload)
