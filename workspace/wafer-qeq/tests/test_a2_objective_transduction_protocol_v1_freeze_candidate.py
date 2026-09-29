from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = (
    ROOT / "docs/paper/a2-objective-transduction-protocol-v1-freeze-candidate.json"
)
SCHEMA_PATH = (
    ROOT / "docs/paper/schemas/a2-objective-transduction-protocol-v1.schema.json"
)
DOC_PATH = (
    ROOT / "docs/paper/"
    "A2_OBJECTIVE_TRANSDUCTION_PROTOCOL_V1_FREEZE_CANDIDATE_2026-07-26.md"
)


def _strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load(path: Path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_strict_object,
    )


def test_protocol_and_schema_validate_as_strict_json() -> None:
    protocol = _load(PROTOCOL_PATH)
    schema = _load(SCHEMA_PATH)
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(
        schema,
        format_checker=FormatChecker(),
    ).validate(protocol)
    assert set(schema["required"]) == set(protocol)
    assert schema["additionalProperties"] is False


def test_candidate_is_inactive_and_all_external_bindings_are_null() -> None:
    protocol = _load(PROTOCOL_PATH)
    assert protocol["document_status"] == "freeze-candidate-not-activated"
    assert protocol["activation_contract"]["current_status"] == (
        "freeze-candidate-not-activated"
    )
    null_paths = (
        ("activation_contract", "immutable_repository_sha256"),
        ("activation_contract", "external_timestamp_receipt_sha256"),
        ("activation_contract", "independent_review_receipt_sha256"),
        ("cohort_contract", "partition_manifest_sha256"),
        ("cohort_contract", "group_counts"),
        ("backend_contract", "backend_source_closure_sha256"),
        ("backend_contract", "compiled_image_audit_sha256"),
        ("backend_contract", "compiler_environment_manifest_sha256"),
        ("backend_contract", "launch_authorization_source_sha256"),
        ("comparison_contract", "primary_control_freeze_receipt_sha256"),
        ("comparison_contract", "a2_configuration_sha256"),
        ("comparison_contract", "method_registry_sha256"),
        ("cycle_measurement_contract", "measurement_source_sha256"),
        ("analysis_contract", "analysis_source_sha256"),
    )
    for section, field in null_paths:
        assert protocol[section][field] is None
    assert protocol["activation_blockers"]


def test_audit_partition_is_disjoint_and_group_level() -> None:
    cohort = _load(PROTOCOL_PATH)["cohort_contract"]
    assert cohort["sampling_unit"] == "whole parent workload group"
    assert cohort["minimum_independent_groups_per_family"] == 8
    rule = cohort["partition_rule"]
    for forbidden_overlap in (
        "development",
        "validation-control-selection",
        "hyperparameter-tuning",
        "held-out",
    ):
        assert forbidden_overlap in rule


def test_backend_uses_one_image_and_exact_cold_repeats() -> None:
    protocol = _load(PROTOCOL_PATH)
    backend = protocol["backend_contract"]
    assert (
        "byte-identical generic layout and PE sources"
        in (backend["generic_engine_rule"])
    )
    assert backend["required_fixtures"] == [
        "causal-line",
        "branch",
        "congestion",
    ]
    measurement = protocol["cycle_measurement_contract"]
    assert measurement["repeat_count"] == 3
    assert (
        "byte-identical output, status, event trace"
        in (measurement["repeatability_rule"])
    )
    assert "no concurrent Fabric Simulator" in measurement["isolation_rule"]


def test_direction_and_cycle_gates_are_exact_and_family_specific() -> None:
    protocol = _load(PROTOCOL_PATH)
    analysis = protocol["analysis_contract"]
    assert "sign is exactly -1, 0, or +1" in analysis["case_direction"]
    assert "abstract ties are not removed" in analysis["case_direction"]
    assert "every whole group has equal weight" in analysis["family_concordance"]
    assert "precision 50" in analysis["numeric_rule"]
    assert analysis["bootstrap"]["replicates"] == 100000
    assert analysis["bootstrap"]["seed"] == 20260817
    gates = protocol["advance_and_kill_gates"]
    assert gates["direction_point_min_each_family"] == "0.80"
    assert gates["direction_bootstrap_lower_95_min_each_family"] == "0.60"
    assert gates["cycle_geometric_mean_ratio_strictly_less_than_each_family"] == "1"
    assert gates["all_must_pass"] is True
    assert "do not open or execute held-out A2" in gates["kill_rule"]


def test_markdown_preserves_claim_boundary() -> None:
    text = DOC_PATH.read_text(encoding="utf-8")
    normalized = " ".join(text.split()).replace("held- out", "held-out")
    assert "no simulator or held-out A2 run is authorized" in normalized
    assert "same compiled generic interpreter" in normalized
    assert "new untouched transduction partition" in normalized
    assert "would justify opening held-out A2 only" in normalized
