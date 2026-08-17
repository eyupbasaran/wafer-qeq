from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[1]
ERRATUM = (
    ROOT / "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_2026-08-17.md"
)
CLOSURE = (
    ROOT / "provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
)
CLOSURE_BYTES = 26816
CLOSURE_SHA256 = "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48"


class DuplicateKeyError(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(key)
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant: {value}")


def _reject_float(value: str) -> None:
    raise ValueError(f"floating-point JSON number is forbidden: {value}")


def _strict_json(payload: str) -> dict[str, Any]:
    value = json.loads(
        payload,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_constant,
        parse_float=_reject_float,
    )
    assert isinstance(value, dict)
    return value


def _contract() -> dict[str, Any]:
    text = ERRATUM.read_text(encoding="utf-8")
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        flags=re.DOTALL,
    )
    assert match is not None
    return _strict_json(match.group(1))


def _closure() -> dict[str, Any]:
    raw = CLOSURE.read_bytes()
    assert len(raw) == CLOSURE_BYTES
    assert hashlib.sha256(raw).hexdigest() == CLOSURE_SHA256
    assert raw.decode("ascii").encode("ascii") == raw
    return _strict_json(raw.decode("ascii"))


def test_attempt002_closure_binding_and_failure_semantics_are_exact() -> None:
    contract = _contract()
    closure = _closure()
    attempt = contract["q4_attempt002"]

    assert attempt["closure"] == {
        "bytes": CLOSURE_BYTES,
        "path": (
            "provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
        ),
        "sha256": CLOSURE_SHA256,
    }
    assert closure["schema"] == (
        "waferqeq.m4-run002-q4-attempt002-mount-probe-failure-closure-v1"
    )
    assert (
        closure["status"]
        == attempt["status"]
        == ("consumed-terminal-compiler-free-mount-probe-failure")
    )
    assert (
        closure["failure"]["failure_class"]
        == attempt["failure_class"]
        == ("controlled-errno-contract-mismatch")
    )
    assert closure["failure"]["stage"] == (
        "mount-probe-external-archive-write-open-errno-check"
    )
    assert closure["failure"]["errno_contract"] == {
        "external_archive_write_open_succeeded": False,
        "external_archive_write_performed": False,
        "frozen_expected_errno_name": "EROFS",
        "frozen_expected_errno_number": 30,
        "observed_errno_name": "EACCES",
        "observed_errno_number": 13,
        "write_rejection_observed": True,
    }
    assert attempt["frozen_expected_errno"] == {"name": "EROFS", "number": 30}
    assert attempt["observed_errno"] == {"name": "EACCES", "number": 13}
    assert attempt["write_open_succeeded"] is False
    assert attempt["write_performed"] is False
    assert attempt["qualification_record_created"] is False
    assert attempt["run002_claim_created"] is False


def test_exact_mountinfo_remains_primary_and_errno_pairs_are_bounded() -> None:
    corrected = _contract()["corrected_container_bind_contract"]
    assert corrected == {
        "schema": "waferqeq.m4-run002-container-bind-qualification-v2",
        "mountinfo": {
            "exact_target_required": True,
            "read_only_roles": [
                "external_run001_archive",
                "run001_claim",
                "sdk_directory",
            ],
            "read_only_options": {"ro": True, "rw": False},
            "repository_root_options": {"ro": False, "rw": True},
            "repository_root_role": "repository_root_pwd_bind",
        },
        "write_open_denial": {
            "actual_errno_required": True,
            "allowed_errno_pairs": [
                {"name": "EACCES", "number": 13},
                {"name": "EROFS", "number": 30},
            ],
            "errno_name_number_pair_must_match": True,
            "mountinfo_remains_primary": True,
            "write_open_rejected_must_be_true": True,
        },
        "typing": {
            "boolean_is_not_integer": True,
            "exact_keys_required": True,
            "unknown_keys_rejected": True,
        },
    }
    assert "write_rejected_with_erofs" not in json.dumps(corrected)


def test_valid_v5_fixture_probe_is_preserved_not_reinterpreted() -> None:
    contract = _contract()
    probe = contract["preserved_v5_fixture_probe"]
    assert probe == {
        "observation_remains_valid": True,
        "python_v4": {
            "bytes": 3382,
            "sha256": (
                "bd036baaab74c16124b92858769c97cc946c68fd70cda8455b9286872d77fa00"
            ),
        },
        "read_only_directory_write_open_errno": {
            "name": "EROFS",
            "number": 30,
        },
        "read_only_file_write_open_errno": {
            "name": "EROFS",
            "number": 30,
        },
        "shell_v5": {
            "bytes": 10495,
            "sha256": (
                "5b5787d3fb61d734060bfa8e7f8333016d93f96ae3209970ed2ba0beb71fbbe7"
            ),
        },
        "unbound_control_visible": False,
    }
    prose = " ".join(ERRATUM.read_text(encoding="utf-8").split())
    assert "remains a valid observation" in prose
    assert "does not rewrite that observation as `EACCES`" in prose


def test_erratum_is_strictly_non_authorizing_and_non_scientific() -> None:
    contract = _contract()
    text = ERRATUM.read_text(encoding="utf-8")
    prose = " ".join(text.split())
    assert contract["schema"] == (
        "waferqeq.m4-run002-mount-denial-semantics-erratum-v1"
    )
    assert contract["version"] == 1
    assert contract["status"] == ("compiler-free-governance-repair-no-authority")
    assert contract["authority"]
    assert not any(contract["authority"].values())
    assert contract["scientific_contract_changed"] is False
    assert contract["predecessor"] == {
        "g4r_commit": "3d3a78f4c6442e4e9c3479360d0d942b81941041",
        "g4r_tree": "f8d8171bd20cd5cce02a3b2f0a5220d91a86a4bf",
        "scientific_bytes_changed_by_erratum": False,
    }
    assert contract["required_sequence"] == {
        "fresh_namespaces_required": True,
        "g5_candidate_grants_qualification_authority": False,
        "next_qualification_requires_fresh_owner_authorization": True,
        "qualification_grants_campaign_activation": False,
        "separate_owner_activation_required_before_campaign_execution": True,
    }
    assert "grants no execution authority" in prose
    assert "requires fresh explicit authorization" in prose
    assert "no retry" in contract["claim_boundary"]
    assert "physical WSE-3 authority" in contract["claim_boundary"]


@pytest.mark.parametrize(
    "payload",
    [
        '{"x":1,"x":2}',
        '{"x":NaN}',
        '{"x":1.0}',
    ],
)
def test_strict_json_rejects_duplicate_nonfinite_or_float(
    payload: str,
) -> None:
    with pytest.raises((DuplicateKeyError, ValueError)):
        _strict_json(payload)
