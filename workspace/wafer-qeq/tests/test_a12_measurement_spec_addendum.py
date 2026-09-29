from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO_ROOT / "docs/paper/a12-measurement-spec-addendum-v1.json"
SPEC_DOC_PATH = REPO_ROOT / "docs/paper/A12_MEASUREMENT_SPEC_ADDENDUM_V1.md"
PARENT_PATH = REPO_ROOT / "docs/paper/a12-e1-preregistration-v1.json"
SPEC_SHA256 = "e87bd2f6e1a940cb1af2809fa851cd121fbd8e5453508b0efeb2be616372752a"
PARENT_SHA256 = "67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf"
DECIMAL_U128 = re.compile(r"0|[1-9][0-9]*")
PROSPECTIVE_EXTENSION_COUNTERS = [
    "index_record_visits",
    "matching_node_scans",
    "matching_edge_scans",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return value


def _walk(value: object) -> list[object]:
    values = [value]
    if isinstance(value, dict):
        for child in value.values():
            values.extend(_walk(child))
    elif isinstance(value, list):
        for child in value:
            values.extend(_walk(child))
    return values


def test_measurement_addendum_is_sealed_and_still_a_freeze_candidate() -> None:
    assert _sha256(SPEC_PATH) == SPEC_SHA256
    assert _sha256(PARENT_PATH) == PARENT_SHA256
    assert SPEC_SHA256 in SPEC_DOC_PATH.read_text(encoding="utf-8")

    spec = _load(SPEC_PATH)
    assert spec["schema"] == "waferqeq.a12-measurement-spec-addendum"
    assert spec["version"] == 1
    assert spec["measurement_spec_id"] == "a12-work-and-structural-ledger-v1"
    assert spec["document_status"] == "freeze-candidate-not-externally-timestamped"
    assert spec["parent_protocol"]["sha256"] == PARENT_SHA256
    assert "external timestamp" in spec["effective_status_rule"]


def test_addendum_preserves_parent_counters_and_adds_only_frozen_extensions() -> None:
    spec = _load(SPEC_PATH)
    parent = _load(PARENT_PATH)
    experiment = parent["experiment014_a12_scaling"]

    work_names = [item["name"] for item in spec["required_work_counters"]]
    parent_names = experiment["required_work_counters"]
    assert [
        name for name in work_names if name not in PROSPECTIVE_EXTENSION_COUNTERS
    ] == parent_names
    assert [
        name for name in work_names if name in PROSPECTIVE_EXTENSION_COUNTERS
    ] == PROSPECTIVE_EXTENSION_COUNTERS
    assert (
        spec["parent_protocol"]["prospective_primary_counter_extensions"]
        == PROSPECTIVE_EXTENSION_COUNTERS
    )
    assert spec["work_aggregation"]["parent_required_counter_order"] == (parent_names)
    assert (
        spec["work_aggregation"]["prospective_extension_counter_order"]
        == PROSPECTIVE_EXTENSION_COUNTERS
    )
    assert work_names == spec["work_aggregation"]["required_counter_order"]
    assert len(work_names) == len(set(work_names)) == 20
    assert all(item["increment_events"] for item in spec["required_work_counters"])

    structural_names = [
        item["name"] for item in spec["structural_measurement"]["record_types"]
    ]
    assert structural_names == experiment["required_structural_peak_counters"]
    assert len(structural_names) == len(set(structural_names)) == 8


def test_compile_once_and_summed_attempt_scope_are_explicit() -> None:
    scope = _load(SPEC_PATH)["canonical_measurement_scope"]
    aggregation = _load(SPEC_PATH)["work_aggregation"]

    assert "prepared once" in scope["preparation"]
    assert "Attempts execute serially" in scope["attempt_order"]
    assert "attempt receives its own phase subledger" in (scope["attempt_scope"])
    assert (
        "every attempt that emits a schedule candidate" in (scope["verification_scope"])
    )
    assert "Preparation_i occurs exactly once" in (aggregation["compile_once_formula"])
    assert "ordered attempt totals" in aggregation["phase_reconciliation"]


def test_logical_matching_work_is_distinct_from_stored_edge_peak() -> None:
    spec = _load(SPEC_PATH)
    by_work_name = {item["name"]: item for item in spec["required_work_counters"]}
    by_peak_name = {
        item["name"]: item for item in spec["structural_measurement"]["record_types"]
    }

    logical_edges = by_work_name["matching_edges_materialized"]
    assert "add 2" in logical_edges["increment_events"][0]
    assert (
        "Forward and reverse residual records are separate"
        in (logical_edges["convention"])
    )

    stored_edges = by_peak_name["peak_matching_edges"]["live_definition"]
    assert "actually stored" in stored_edges
    assert "implicit reverse relation" in stored_edges
    assert "does not contribute to peak_matching_edges" in stored_edges

    scans = by_work_name["matching_edge_scans"]
    assert "capacity-zero" in scans["inclusions"][0]
    assert "same edge once per repeated inspection" in scans["inclusions"][1]
    assert "predecessor-path replay" in scans["inclusions"][3]
    assert scans["required_invariant"].startswith(
        "matching_edge_relaxations must be less than or equal to"
    )

    distinction = spec["measurement_layer_distinction"]
    assert "logical algorithm events" in distinction["work_counters"]
    assert "simultaneously live stored records" in (distinction["structural_counters"])


def test_every_identified_dominant_loop_has_a_pre_result_rule() -> None:
    spec = _load(SPEC_PATH)
    counters = {item["name"]: item for item in spec["required_work_counters"]}
    dominant = spec["dominant_loop_coverage"]

    assert "matching_edge_relaxations" in dominant["red_team_finding"]
    assert "aggregate_work is gameable" in dominant["red_team_finding"]
    assert counters["matching_node_scans"]["increment_events"]
    assert counters["matching_edge_scans"]["increment_events"]
    assert counters["index_record_visits"]["increment_events"]
    assert (
        "matching priority-queue"
        in (counters["index_record_visits"]["increment_events"][0])
    )
    assert (
        "opaque library index" in (counters["index_record_visits"]["opaque_index_rule"])
    )
    assert "exponentially weighted costs" in (dominant["matching_numeric_width_gate"])
    assert "failed pre-authoritative-run gate" in dominant["future_gap_rule"]


def test_structural_peak_uses_reconciling_pre_and_post_mutation_vectors() -> None:
    spec = _load(SPEC_PATH)
    ledger = spec["event_ledger"]
    structural = spec["structural_measurement"]

    fields = ledger["structural_event_fields"]
    for required in (
        "pre_event_live_vector",
        "pre_event_live_sum",
        "post_event_live_vector",
        "post_event_live_sum",
    ):
        assert required in fields
    assert "pre-event vector must equal" in ledger["structural_event_rule"]
    assert (
        "pre_vector[k] must equal post_vector[k-1]"
        in (structural["mutation_snapshot_rule"])
    )
    assert "both vectors are peak candidates" in (structural["mutation_snapshot_rule"])
    assert "pre-event and post-event" in structural["aggregate_structural_peak"]
    assert "earliest event ordinal" in structural["peak_witness"]
    assert (
        "structural_record_registry_sha256"
        in (spec["canonical_summary_requirements"]["required_fields"])
    )


def test_numeric_failure_and_amendment_rules_fail_closed() -> None:
    spec = _load(SPEC_PATH)
    numeric = spec["numeric_contract"]
    assert numeric["logical_type"] == "checked unsigned 128-bit integer"
    assert DECIMAL_U128.fullmatch(numeric["minimum_inclusive"])
    assert DECIMAL_U128.fullmatch(numeric["maximum_inclusive"])
    assert numeric["structural_delta_type"].startswith("signed magnitude")
    assert "negative zero are prohibited" in (numeric["structural_delta_serialization"])
    assert "Never wrap" in numeric["overflow"]
    assert "canonical_measurement_complete=false" in numeric["overflow"]

    assert not any(isinstance(value, float) for value in _walk(spec))
    failure = spec["failure_accounting"]
    assert (
        "partial counters are diagnostic only"
        in (failure["external_timeout_or_memory_kill"])
    )
    assert "first externally timestamped authoritative run" in (failure["retry_rule"])
    assert (
        "new numbered protocol/addendum"
        in (spec["amendment_boundary"]["future_change_rule"])
    )
