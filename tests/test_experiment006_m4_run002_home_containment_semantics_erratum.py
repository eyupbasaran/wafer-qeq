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
    "M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_2026-08-17.md"
)
ERRATUM_BYTES = 9031
ERRATUM_SHA256 = "161cc0c1d641930e05c36fb0d2f063f7d2a5a48ba6e7bfe41fe28a65ac630460"
ATTEMPT004_CLOSURE = (
    ROOT / "provenance/m4/"
    "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
)
ATTEMPT004_CLOSURE_BYTES = 18933
ATTEMPT004_CLOSURE_SHA256 = (
    "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b"
)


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
    raw = ERRATUM.read_bytes()
    assert len(raw) == ERRATUM_BYTES
    assert hashlib.sha256(raw).hexdigest() == ERRATUM_SHA256
    text = raw.decode("utf-8")
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        flags=re.DOTALL,
    )
    assert match is not None
    return _strict_json(match.group(1))


def test_attempt004_binding_and_terminal_stage_are_exact() -> None:
    contract = _contract()
    raw = ATTEMPT004_CLOSURE.read_bytes()
    assert len(raw) == ATTEMPT004_CLOSURE_BYTES
    assert hashlib.sha256(raw).hexdigest() == ATTEMPT004_CLOSURE_SHA256
    closure = _strict_json(raw.decode("ascii"))
    attempt = contract["q4_attempt004"]

    assert attempt["closure"] == {
        "bytes": ATTEMPT004_CLOSURE_BYTES,
        "path": (
            "provenance/m4/"
            "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
        ),
        "sha256": ATTEMPT004_CLOSURE_SHA256,
    }
    assert (
        closure["failure"]["failure_class"]
        == attempt["failure_class"]
        == "container-home-containment-semantics-mismatch"
    )
    assert closure["failure"]["stage"] == attempt["failure_stage"] == "mount-probe"
    assert attempt["program_stderr"] == {
        "bytes": 43,
        "sha256": ("9f839209ccfdd47cb52e94240e897dc0b65d84a52750b1292199dcbe34716ffe"),
    }
    assert attempt["mount_record_created"] is False
    assert attempt["focused_tests_executed"] is False
    assert attempt["qualification_record_created"] is False
    assert attempt["run002_claim_created"] is False


def test_mountinfo_and_exact_bindpath_evidence_are_not_conflated() -> None:
    corrected = _contract()["corrected_home_containment_contract"]
    assert corrected["container_bind_schema"] == (
        "waferqeq.m4-run002-container-bind-qualification-v3"
    )
    assert corrected["mount_evidence_schema"] == (
        "waferqeq.m4-run002-q4-mount-evidence-v3"
    )
    assert corrected["contained_home_mount"] == {
        "classification": "containall-private-home",
        "decoded_exact_target": "/home/ubuntu",
        "mountinfo_fields_retained_exactly": [
            "mount_id",
            "parent_id",
            "major_minor",
            "root",
            "mount_point",
            "mount_options",
            "optional_fields",
            "filesystem_type",
            "mount_source",
            "super_options",
        ],
        "raw_mountinfo_line_authenticated": True,
        "source_or_filesystem_allowlist_frozen_before_observation": False,
    }
    assert corrected["explicit_apptainer_bindpath"] == {
        "exact_allowlist_required": True,
        "host_home_root_entry_present": False,
        "roles": [
            "external-run001-archive",
            "run001-claim",
            "frozen-sdk-directory",
        ],
        "value_and_sha256_required": True,
    }
    assert corrected["host_home_user_bind_requested"] is False
    assert corrected["legacy_broad_home_bind_present_key_allowed"] is False


def test_host_home_control_requires_inside_denial_and_host_reauthentication() -> None:
    corrected = _contract()["corrected_home_containment_contract"]
    assert corrected["host_home_control"] == {
        "bytes": 37,
        "host_before_and_after_identity_required": True,
        "host_mode": "0400",
        "inside_visible": False,
        "regular_non_symlink_required": True,
    }
    assert corrected["host_home_exposed"] is False
    assert corrected["unbound_home_control_visible"] is False
    prose = " ".join(ERRATUM.read_text(encoding="utf-8").split())
    assert (
        "Neither a containment classification nor mountinfo metadata can substitute"
        in prose
    )
    assert "path, bytes, SHA-256, type, symlink state, and mode before" in prose
    assert "exact before/after equality" in prose


def test_host_evidence_record_binds_the_successful_mount_record_without_splice() -> (
    None
):
    evidence = _contract()["corrected_home_containment_contract"][
        "host_evidence_record"
    ]
    assert evidence == {
        "filename": "home-containment-host.json",
        "mount_record_binding_fields": [
            "path",
            "bytes",
            "sha256",
            "host_rehashed",
        ],
        "mount_record_binding_must_equal_successful_probe": True,
        "mount_record_host_rehashed": True,
        "schema": "waferqeq.m4-run002-q4-home-containment-host-evidence-v1",
        "splice_between_probe_records_allowed": False,
    }
    prose = " ".join(ERRATUM.read_text(encoding="utf-8").split())
    assert (
        "must reject a host record and mount record assembled from different probes"
        in prose
    )


def test_q4_v4_is_fresh_and_strictly_non_authorizing() -> None:
    contract = _contract()
    assert contract["schema"] == (
        "waferqeq.m4-run002-home-containment-semantics-erratum-v1"
    )
    assert contract["version"] == 1
    assert contract["status"] == "compiler-free-governance-repair-no-authority"
    assert contract["authority"]
    assert not any(contract["authority"].values())
    assert contract["scientific_contract_changed"] is False
    assert contract["predecessor"] == {
        "g6_commit": "72a56bd5a3769204818ae01c756d0da516e59c04",
        "g6_tree": "e7ac3eb1d16a63fbc6500f384fa2e69435459da1",
        "scientific_bytes_changed_by_erratum": False,
    }
    assert contract["prospective_q4_v4"] == {
        "attempt004_failure_replay_required": True,
        "authority_granted_by_identity": False,
        "bytes": None,
        "fresh_attempt005_namespaces_required": True,
        "path": (
            "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v4.json"
        ),
        "required_status": "compiler-free-run002-preactivation-passed",
        "schema": ("waferqeq.m4-sparse-multicast-run002-preactivation-qualification"),
        "sha256": None,
        "version": 4,
    }
    assert "no retry" in contract["claim_boundary"]
    assert "physical WSE-3 authority" in contract["claim_boundary"]


def test_official_containall_semantics_are_cited_without_overclaim() -> None:
    prose = " ".join(ERRATUM.read_text(encoding="utf-8").split())
    assert "does not mount host `$HOME`" in prose
    assert "in-memory temporary directory" in prose
    assert (
        "https://docs.sylabs.io/guides/4.1/user-guide/"
        "bind_paths_and_mounts.html#contain-containall"
    ) in prose
    assert "Source and filesystem values are not prejudged" in prose
    assert "grants no execution authority" in prose


@pytest.mark.parametrize(
    "payload",
    [
        '{"x":1,"x":2}',
        '{"x":NaN}',
        '{"x":1.0}',
    ],
)
def test_strict_json_rejects_duplicate_nonfinite_or_float(payload: str) -> None:
    with pytest.raises((DuplicateKeyError, ValueError)):
        _strict_json(payload)
