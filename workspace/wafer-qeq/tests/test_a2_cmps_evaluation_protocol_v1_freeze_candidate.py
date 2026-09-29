from __future__ import annotations

import hashlib
import json
from itertools import product
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "docs/paper/a2-cmps-evaluation-protocol-v1-freeze-candidate.json"
SCHEMA_PATH = ROOT / "docs/paper/schemas/a2-cmps-evaluation-protocol-v1.schema.json"
DOC_PATH = (
    ROOT / "docs/paper/A2_CMPS_EVALUATION_PROTOCOL_V1_FREEZE_CANDIDATE_2026-07-26.md"
)

OBJECTIVE_FIELDS = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
    "canonical_state_bytes",
)
BUDGET_IDS = {
    "core_seconds",
    "wall_seconds",
    "peak_RSS_bytes",
    "verifier_calls",
    "tree_candidates",
    "complete_schedule_candidates",
    "solver_queries",
    "persistent_state_bytes",
}
CONTROL_IDS = {
    "a12-fixed-tree",
    "xy-tree-then-schedule",
    "yx-tree-then-schedule",
    "shortest-path-union",
    "sfc-communication-model",
    "unbatched-congestion-dilation",
    "sun-faithful-sequential",
    "sun-strengthened-concurrent-link",
    "zhuang-broadcast-balance-order",
    "kapre-placement-fanout-synchronization",
    "strongest-expressible-collective-synthesis",
}
BLOCKING_PATHS = (
    ("cohort_contract", "held_out_group_counts"),
    ("cohort_contract", "validation_group_counts"),
    ("cohort_contract", "group_manifest_sha256"),
    ("cohort_contract", "split_seed_record_sha256"),
    ("method_registry", "registry_manifest_sha256"),
    ("a2_search_contract", "optimizer_source_sha256"),
    ("a2_search_contract", "price_and_repair_rule_sha256"),
    ("budget_contract", "numeric_profiles_manifest_sha256"),
    ("execution_contract", "host_environment_manifest_sha256"),
    ("execution_contract", "seed_and_restart_manifest_sha256"),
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
        path.read_text(encoding="utf-8"), object_pairs_hook=_strict_object
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _activation_ready(protocol: dict) -> bool:
    for path in BLOCKING_PATHS:
        value = protocol
        for key in path:
            value = value[key]
        if value is None:
            return False
    return not protocol["activation_blockers"]


def _sample_index(
    *,
    prefix: str,
    seed: int,
    comparison: str,
    family: str,
    replicate: int,
    draw: int,
    group_count: int,
) -> int:
    limit = 2**256 - (2**256 % group_count)
    retry = 0
    while True:
        payload = "|".join(
            (
                prefix,
                str(seed),
                comparison,
                family,
                str(replicate),
                str(draw),
                str(retry),
            )
        ).encode("ascii")
        value = int.from_bytes(hashlib.sha256(payload).digest(), "big")
        if value < limit:
            return value % group_count
        retry += 1


def test_protocol_and_schema_are_strict_json() -> None:
    protocol = _load(PROTOCOL_PATH)
    schema = _load(SCHEMA_PATH)
    assert protocol["schema"] == "waferqeq.a2-cmps-evaluation-protocol"
    assert protocol["schema_version"] == 1
    assert schema["$schema"].endswith("draft/2020-12/schema")
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(protocol)


def test_protocol_is_explicitly_inactive_and_not_activation_ready() -> None:
    protocol = _load(PROTOCOL_PATH)
    assert protocol["document_status"] == "freeze-candidate-not-activated"
    assert protocol["activation_contract"]["current_status"] == (
        "freeze-candidate-not-activated"
    )
    assert not _activation_ready(protocol)
    for path in BLOCKING_PATHS:
        value = protocol
        for key in path:
            value = value[key]
        assert value is None, path


def test_authority_bindings_match_current_bytes() -> None:
    protocol = _load(PROTOCOL_PATH)
    for binding in protocol["authority_bindings"]:
        path = ROOT / binding["path"]
        assert path.is_file()
        assert _sha256(path) == binding["sha256"], binding["path"]


def test_factorial_registry_contains_every_binary_combination_once() -> None:
    protocol = _load(PROTOCOL_PATH)
    cells = protocol["method_registry"]["factorial_ablations"]
    observed = {(cell["tree"], cell["packing"], cell["scheduling"]) for cell in cells}
    assert len(cells) == 8
    assert observed == set(product((False, True), repeat=3))
    assert {cell["id"] for cell in cells} == {
        "none",
        "T",
        "P",
        "S",
        "TP",
        "TS",
        "PS",
        "TPS",
    }


def test_search_objective_is_ordered_exact_and_device_surrogate_is_off() -> None:
    search = _load(PROTOCOL_PATH)["a2_search_contract"]
    assert search["device_surrogate_enabled"] is False
    objective = search["objective_tuple"]
    assert tuple(item["order"] for item in objective) == tuple(range(1, 7))
    assert tuple(item["field"] for item in objective) == OBJECTIVE_FIELDS
    assert objective[-1]["representation"] == "canonical-byte-string"
    semantics = search["objective_semantics"]
    assert "verifier must accept" in semantics["verification_precondition"]
    assert "ordered adjacent PE pair" in semantics["maximum_directed_link_batches"]
    assert "every value membership" in semantics["payload_word_hops"]
    assert (
        "not one of that value's registered terminal"
        in (semantics["transit_resident_words"])
    )
    assert "algorithm names" in semantics["canonical_state_bytes"]
    assert "Exact bytes, never a digest" in semantics["canonical_state_bytes"]


def test_control_and_budget_registries_are_closed() -> None:
    protocol = _load(PROTOCOL_PATH)
    controls = protocol["method_registry"]["required_control_ids"]
    assert len(controls) == len(set(controls))
    assert set(controls) == CONTROL_IDS
    dimensions = protocol["budget_contract"]["dimensions"]
    assert {item["id"] for item in dimensions} == BUDGET_IDS
    assert len(dimensions) == len(BUDGET_IDS)
    for item in dimensions:
        assert item["unit"]
        assert item["event_definition"]
    meter = protocol["budget_contract"]["meter_semantics"]
    assert meter["canonical_internal_time_unit"].startswith("integer nanoseconds")
    assert meter["simultaneous_cap_priority"] == [
        "peak_RSS_bytes",
        "wall_seconds",
        "core_seconds",
        "verifier_calls",
        "tree_candidates",
        "complete_schedule_candidates",
        "solver_queries",
        "persistent_state_bytes",
    ]
    assert "cgroup-v2 memory.peak" in meter["memory_source"]
    assert "charged before invocation" in meter["event_integrity"]


def test_control_envelope_forbids_per_case_oracle() -> None:
    envelope = _load(PROTOCOL_PATH)["control_envelope"]
    assert envelope["unit"] == "one coherent control per whole parent group"
    forbidden = envelope["forbidden_oracle"].lower()
    assert "per-case control selection" in forbidden
    assert "splicing" in forbidden
    assert "per-case minima" in forbidden


def test_bootstrap_contract_and_golden_sampler_vector() -> None:
    analysis = _load(PROTOCOL_PATH)["analysis_contract"]
    numeric = analysis["numeric_implementation"]
    assert numeric["precision_digits"] == 50
    assert numeric["rounding"] == "ROUND_HALF_EVEN"
    assert numeric["identifier_encoding"] == "nonempty ASCII"
    assert "binary float is forbidden" in numeric["number_system"]
    assert "unsigned 8-byte big-endian" in numeric["bootstrap_stream_digest"]
    bootstrap = analysis["bootstrap"]
    assert bootstrap["replicates"] == 100000
    assert bootstrap["seed"] == 20260809
    assert bootstrap["lower_order_index_zero_based"] == 2499
    assert bootstrap["upper_order_index_zero_based"] == 97499
    vector = [
        _sample_index(
            prefix=bootstrap["domain_prefix"],
            seed=bootstrap["seed"],
            comparison="a2-versus-whole-group-control-envelope",
            family="chemistry-derived",
            replicate=0,
            draw=draw,
            group_count=7,
        )
        for draw in range(5)
    ]
    assert vector == [3, 4, 3, 3, 3]


def test_missing_results_are_failures_without_imputation() -> None:
    protocol = _load(PROTOCOL_PATH)
    missing_policy = protocol["analysis_contract"]["missing_policy"].lower()
    envelope_coverage = protocol["control_envelope"]["coverage_rule"].lower()
    assert "fails" in missing_policy
    assert "no epoch ratio or penalty value is imputed" in missing_policy
    assert "fails" in envelope_coverage
    assert "no value is imputed" in envelope_coverage


def test_thresholds_are_decimal_strings_and_comparisons_are_strict() -> None:
    gates = _load(PROTOCOL_PATH)["advance_and_kill_gates"]
    exact = gates["exact_quality"]
    assert exact["case_count_per_family"] == 50
    assert exact["median_gap_max"] == "0.10"
    assert exact["p95_gap_max"] == "0.20"
    assert "ceil(0.95*n)-1" in exact["p95_rule"]
    assert "each independently" in exact["family_rule"]
    co_primary = gates["co_primary"]
    assert co_primary["upper_95_log_ratio_strictly_less_than"] == "0"
    assert co_primary["chemistry_geometric_mean_ratio_max"] == "0.95"
    assert co_primary["adversarial_geometric_mean_ratio_max"] == "0.90"
    assert co_primary["both_comparisons_must_pass"] is True
    factorial = gates["factorial_ablation"]
    assert factorial["pairwise_arm_ids"] == ["PS", "TP", "TS"]
    assert factorial["selection_unit"].startswith("one coherent")
    assert "strictly below zero" in factorial["gate"]
    assert "No per-case" in factorial["forbidden_oracle"]
    recovery = gates["gap_recovery"]
    assert recovery["threshold_rational"] == {"numerator": 1, "denominator": 3}
    assert recovery["clamping"].startswith("None")
    assert "zero-room cases" in recovery["aggregation"]
    robustness = gates["robustness"]
    assert robustness["grammar_count_min"] == 2
    assert "strictly below zero" in robustness["direction_gate"]


def test_markdown_states_scope_and_nonactivation() -> None:
    markdown = DOC_PATH.read_text(encoding="utf-8")
    assert "not externally activated" in markdown
    assert "no A2 result is authorized" in markdown
    assert "whole parent group" in markdown
    assert "100,000" in markdown
    assert "abstract CMPS algorithmic result only" in markdown
