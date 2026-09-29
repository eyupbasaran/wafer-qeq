"""Outcome-free freeze checks for the Experiment 017 sentinel benchmark."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "primary_sham_outcome_sentinel_plan_v1.json"
)
MANIFEST_PATH = (
    ROOT
    / "evidence"
    / "experiment017-primary-sham-portfolio-20260727"
    / "primary-sham-portfolio-manifest.json"
)
PLAN_SHA256 = (
    "c8aaa400322e85efa12d465ad6898c3489954b01fe011395973685f3d5389bcc"
)
MANIFEST_FILE_SHA256 = (
    "e8efd824c232265e7f8db78a16da07615e8c768dba99a2eeaf00d79d3f787d29"
)
MANIFEST_SHA256 = (
    "eab5c6a223ea0009a20137c4bbb2c88a8c129ed2d0181d84994b6cbffb460693"
)


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(
        path.read_text(encoding="ascii"),
        object_pairs_hook=_strict_object,
        parse_constant=lambda value: (_ for _ in ()).throw(
            ValueError(f"non-finite JSON constant {value!r}")
        ),
    )
    assert isinstance(value, dict)
    return value


def _structural_size(member: dict[str, Any]) -> int:
    parameters = member["parameters"]
    return parameters["a"] + parameters["b"] + 2 * parameters["c"]


def test_sentinel_plan_is_frozen_before_optimizer_outcomes() -> None:
    plan_bytes = PLAN_PATH.read_bytes()
    manifest_bytes = MANIFEST_PATH.read_bytes()
    assert hashlib.sha256(plan_bytes).hexdigest() == PLAN_SHA256
    assert hashlib.sha256(manifest_bytes).hexdigest() == MANIFEST_FILE_SHA256

    plan = _load(PLAN_PATH)
    envelope = _load(MANIFEST_PATH)
    manifest = envelope["manifest"]
    assert envelope["manifest_sha256"] == MANIFEST_SHA256
    assert plan["manifest_bindings"] == {
        "manifest_file_sha256": MANIFEST_FILE_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "semantic_source_closure_sha256": (
            "ad68925a2f0c658bfd9eb41a99f168ae02bacaf36f5401f103ab7c490e59088a"
        ),
    }
    assert plan["selection_rule"]["observed_optimizer_outcomes_used"] is False
    assert plan["claim_boundary"] == {
        "sentinel_run_count": 8,
        "diagnostic_timing_only": True,
        "inferential_or_confirmatory_use": False,
        "may_change_worker_count_or_operational_scheduling": True,
        "may_change_manifest_cells_algorithms_caps_or_portfolios": False,
        "may_filter_full_matrix_by_sentinel_success_or_outcome": False,
        "fabric_simulator_or_wse3_measurement": False,
        "evidence_eligible": False,
    }

    members = manifest["member_records"]
    selected_members = []
    for resolution_class in ("explicit-retained", "legacy-alias"):
        stratum = [
            member
            for member in members
            if member["expected_resolution_class"] == resolution_class
        ]
        minimum = min(stratum, key=lambda member: _structural_size(member))
        maximum_size = max(_structural_size(member) for member in stratum)
        maximum = next(
            member
            for member in stratum
            if _structural_size(member) == maximum_size
        )
        selected_members.extend((minimum, maximum))

    factors = (
        (1, 1, "p"),
        (2, 2, "2p"),
        (1, 2, "2p"),
        (2, 1, "p"),
    )
    observed = plan["selected_cells"]
    assert len(observed) == 4
    for cell, member, factor in zip(
        observed,
        selected_members,
        factors,
        strict=True,
    ):
        payload_words, capacity_factor, capacity_id = factor
        assert cell["member_id"] == member["member_id"]
        assert cell["parameters"] == member["parameters"]
        assert cell["registry_ordinal"] == member["registry_ordinal"]
        assert cell["resolution_class"] == (
            member["expected_resolution_class"]
        )
        assert cell["initial_II_directed_edge_count"] == _structural_size(member)
        assert cell["payload_words"] == payload_words
        assert cell["capacity_factor"] == capacity_factor
        assert cell["capacity_id"] == capacity_id
        assert cell["arms"] == ["A1", "A2"]
