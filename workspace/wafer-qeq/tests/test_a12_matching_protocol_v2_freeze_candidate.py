from __future__ import annotations

from collections import deque
import hashlib
import json
from pathlib import Path
from typing import Any

from waferqeq_compiler.bmatching import (
    CapacityCandidate,
    select_capacity_matching,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO_ROOT / "docs/paper/a12-matching-protocol-v2-freeze-candidate.json"
DOC_PATH = (
    REPO_ROOT / "docs/paper/A12_MATCHING_PROTOCOL_V2_FREEZE_CANDIDATE_2026-07-26.md"
)
PARENT_PATH = REPO_ROOT / "docs/paper/a12-e1-preregistration-v1.json"
MEASUREMENT_PATH = REPO_ROOT / "docs/paper/a12-measurement-spec-addendum-v1.json"
SPEC_SHA256 = "a7d96b2ec59e3a51825ff050345ae4192899ac84b691c1b0e4eb50cc03511e5e"
PARENT_SHA256 = "67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf"
MEASUREMENT_SHA256 = "e87bd2f6e1a940cb1af2809fa851cd121fbd8e5453508b0efeb2be616372752a"
V1_MATCHER_SHA256 = "fb229283a391bafb19d10432c1c9deaafbb17f9caa45c52ba43a9e3d3e8f8d97"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return value


def _walk(value: object) -> list[object]:
    result = [value]
    if isinstance(value, dict):
        for child in value.values():
            result.extend(_walk(child))
    elif isinstance(value, list):
        for child in value:
            result.extend(_walk(child))
    return result


def _connected_stress_graph(n: int) -> tuple[set[str], dict[str, set[str]]]:
    nodes = {
        *(f"u{i}" for i in range(n)),
        *(f"v{i}" for i in range(n)),
    }
    graph = {node: set() for node in nodes}
    for i in range(n):
        for receiver in (i, (i + 1) % n, (i - 1) % n):
            sender_node = f"u{i}"
            receiver_node = f"v{receiver}"
            graph[sender_node].add(receiver_node)
            graph[receiver_node].add(sender_node)
    return nodes, graph


def test_v2_candidate_is_byte_sealed_but_not_activated() -> None:
    assert _sha256(SPEC_PATH) == SPEC_SHA256
    assert _sha256(PARENT_PATH) == PARENT_SHA256
    assert _sha256(MEASUREMENT_PATH) == MEASUREMENT_SHA256
    assert (
        _sha256(REPO_ROOT / "src/waferqeq_compiler/bmatching.py") == V1_MATCHER_SHA256
    )
    assert SPEC_SHA256 in DOC_PATH.read_text(encoding="utf-8")

    spec = _load(SPEC_PATH)
    assert spec["schema"] == "waferqeq.a12-matching-protocol"
    assert spec["version"] == 2
    assert (
        spec["document_status"]
        == "freeze-candidate-requires-review-commit-external-timestamp"
    )
    effective = spec["effective_status_rule"]
    assert "technical review" in effective
    assert "repository commit" in effective
    assert "external timestamp" in effective
    assert "before any v2 implementation is started" in effective
    assert "before any v2 development" in effective
    assert "exploratory" in spec["premature_activity_rule"]


def test_every_reviewed_input_hash_matches_the_worktree() -> None:
    spec = _load(SPEC_PATH)
    for item in spec["reviewed_inputs"]:
        assert _sha256(REPO_ROOT / item["path"]) == item["sha256"]

    relation = spec["relationship_to_parent_v1"]
    assert relation["parent_protocol_sha256"] == PARENT_SHA256
    assert relation["measurement_addendum_sha256"] == MEASUREMENT_SHA256
    control = spec["v1_exact_control"]
    assert control["source_sha256"] == V1_MATCHER_SHA256
    assert "not the production v2 fallback" in control["role"]


def test_due_first_stagewise_cardinality_contract_is_exact_and_non_unionable() -> None:
    spec = _load(SPEC_PATH)
    admission = spec["admission_contract"]
    resources = spec["resource_and_cardinality_semantics"]
    arms = spec["v2_execution_arms"]

    assert spec["policy_identity"] == (
        "due-first-stagewise-canonical-maxcardinality-v2"
    )
    assert len(admission["stage_order"]) == 4
    assert admission["stage_order"][0].startswith("Stage D:")
    assert admission["stage_order"][2].startswith("Stage N:")
    assert "nonconforming" in admission["no_union_substitution"]
    assert "due_operation_count is greater than zero" in (admission["due_partition"])
    assert "greatest possible number" in resources["maximum_cardinality_rule"]
    assert "integral maximum-flow value" in resources["maximum_cardinality_rule"]
    assert "min(residual base capacity" in resources["effective_capacity"]
    assert "Parallel candidates are distinct" in resources["parallel_rule"]
    assert "exact assigned per-name uses" in resources["residual_rule"]
    assert arms["parent_matrix_policy_order"] == [
        "due-first-stagewise-canonical-maxcardinality-v2",
        "reverse-urgency-greedy-admission-v1",
    ]
    assert "cannot enter v2 portfolio" in (arms["v1_control_is_outside_portfolio"])
    assert arms["family_specific_tuning"] is False


def test_flow_identity_is_coefficient_free_and_traversal_complete() -> None:
    spec = _load(SPEC_PATH)
    algorithm = spec["coefficient_free_batched_flow_algorithm"]
    layered = algorithm["layered_blocking_flow"]
    arithmetic = spec["fixed_width_arithmetic"]

    assert spec["engine_identity"] == (
        "componentwise-capacitated-dinic-canonical-witness-v2"
    )
    objective = algorithm["objective_coefficients"]
    assert objective.startswith("No candidate cost")
    assert "unit capacity" in objective
    assert "to exhaustion" in layered["bfs"]
    assert "Do not stop when T is first reached" in layered["bfs"]
    assert "persistent monotone next-arc cursors" in (layered["blocking_phase"])
    assert "bottleneck must equal one" in layered["path_application"]
    assert "No K-round shortest-path loop" in (layered["blocking_completion"])
    assert (
        "does not establish the v1 incidence-vector" in (layered["correctness_basis"])
    )

    prohibited = arithmetic["prohibited"]
    assert "powers-of-two candidate weights" in prohibited
    assert "candidate-count-width big integers" in prohibited
    assert "variable-width bitsets used as tie labels" in prohibited
    assert not any(isinstance(value, float) for value in _walk(spec))


def test_non_equivalence_witness_is_feasible_maximum_and_v1_prefers_other_ids() -> None:
    spec = _load(SPEC_PATH)
    witness = spec["coefficient_free_batched_flow_algorithm"]["witness_rule"][
        "concrete_non_equivalence_witness"
    ]
    v1_ids = tuple(witness["v1_selection"])
    v2_ids = tuple(witness["v2_selection_under_frozen_sender_order"])
    assert v1_ids == ("c1", "c4")
    assert v2_ids == ("c2", "c3")
    assert set(v1_ids).isdisjoint(v2_ids)

    candidates = (
        CapacityCandidate(1, 1, 0, (1,)),
        CapacityCandidate(2, 0, 0, (2,)),
        CapacityCandidate(3, 1, 1, (3,)),
        CapacityCandidate(4, 0, 1, (4,)),
    )
    exact_v1 = select_capacity_matching(
        candidates,
        sender_capacities={0: 1, 1: 1},
        receiver_capacities={0: 1, 1: 1},
    )
    assert exact_v1.cardinality == 2
    assert exact_v1.selected_candidate_ids == (1, 4)

    endpoints = {
        "c1": ("u1", "v0"),
        "c2": ("u0", "v0"),
        "c3": ("u1", "v1"),
        "c4": ("u0", "v1"),
    }
    for selection in (v1_ids, v2_ids):
        selected_endpoints = [endpoints[item] for item in selection]
        assert len({sender for sender, _ in selected_endpoints}) == 2
        assert len({receiver for _, receiver in selected_endpoints}) == 2
    assert (
        "not selected-candidate-ID equivalent"
        in (spec["relationship_to_parent_v1"]["not_equivalent"])
    )


def test_all_red_teamed_counters_have_v2_event_rules() -> None:
    spec = _load(SPEC_PATH)
    addendum = _load(MEASUREMENT_PATH)
    measurement = spec["measurement_contract"]
    expected = addendum["work_aggregation"]["required_counter_order"]

    assert measurement["identity"] == addendum["measurement_spec_id"]
    assert measurement["sha256"] == MEASUREMENT_SHA256
    assert measurement["required_counter_order"] == expected
    assert len(expected) == len(set(expected)) == 20
    event_names = [item["name"] for item in measurement["counter_event_contract"]]
    assert event_names == expected
    assert all(item["v2_rule"] for item in (measurement["counter_event_contract"]))

    rules = {
        item["name"]: item["v2_rule"] for item in measurement["counter_event_contract"]
    }
    edge_rule = rules["matching_edge_scans"]
    for phrase in (
        "zero-capacity",
        "wrong-level",
        "failed searches",
        "predecessor-stack",
        "Repeated inspections",
    ):
        assert phrase in edge_rule
    assert "full reached/level or next-arc node sweep" in (rules["matching_node_scans"])
    assert "first labels an unreached node" in (rules["matching_edge_relaxations"])
    assert "bottleneck one" in rules["matching_augmentations"]
    assert (
        "matching_edge_relaxations is less than or equal to"
        in (measurement["scan_invariants"][0])
    )
    assert "no library call" in measurement["scan_invariants"][-1]


def test_connected_stress_family_is_one_growing_component_with_known_optimum() -> None:
    family = _load(SPEC_PATH)["connected_matching_stress_family"]
    n_values = family["parameters"]["n_values"]
    assert n_values == [64, 128, 256, 512, 1024]
    assert family["parameters"]["candidate_count"] == "3*n"

    for n in (4, 7, n_values[0]):
        nodes, graph = _connected_stress_graph(n)
        seen = {"u0"}
        queue = deque(seen)
        while queue:
            node = queue.popleft()
            for neighbor in graph[node]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
        assert seen == nodes
        assert sum(len(neighbors) for neighbors in graph.values()) // 2 == 3 * n
        rung_matching = {(f"u{i}", f"v{i}") for i in range(n)}
        assert len(rung_matching) == n
        assert len({sender for sender, _ in rung_matching}) == n
        assert len({receiver for _, receiver in rung_matching}) == n

    assert "exactly one connected component" in (family["connectedness_proof"])
    assert family["known_optimum"].endswith("K_star=n.")
    assert family["required_structure_facts"][0] == "component_count equals 1"
    assert "at most 2.5" in family["growth_gate"]["gate"]
    assert "not a replacement" in family["status"]


def test_parent_quality_hash_seed_stop_and_claim_boundaries_are_preserved() -> None:
    spec = _load(SPEC_PATH)
    parent = _load(PARENT_PATH)["experiment014_a12_scaling"]
    gates = spec["correctness_quality_and_determinism_gates"]
    preserved = gates["parent_experiment014_gates_preserved"]
    parent_gates = parent["correctness_and_quality_gates"]

    assert preserved["independent_verifier_success_rate"] == "1.0"
    assert parent_gates["independent_verifier_success_rate"] == 1.0
    for key in (
        "unexpected_fallback_count",
        "unexpected_truncation_count",
        "development_exact_case_epoch_matches",
        "m4_epoch_count_max",
        "m4_batch_count_max",
        "m4_packing_fallback_count_max",
        "m4_packing_truncation_count_max",
    ):
        assert preserved[key] == parent_gates[key]
    assert "2.5" in preserved["aggregate_work_growth_gate"]
    assert "2.5" in preserved["aggregate_structural_peak_gate"]

    hash_gate = gates["hash_seed_gate"]
    assert hash_gate["python_hash_seeds"] == ["0", "1", "777"]
    assert len(hash_gate["candidate_input_permutations"]) == 3
    assert "byte-identical" in hash_gate["rule"]
    assert "byte-identical" in hash_gate["permutation_rule"]

    stop = spec["execution_order_and_stop_rules"]
    assert "retains its exact evidence prefix" in stop["algorithmic_failure"]
    assert "partial counters are diagnostic only" in stop["external_failure"]
    assert (
        "first externally timestamped authoritative execution"
        in (stop["no_silent_retry"])
    )
    assert "Do not continue" in stop["stop_after_gate_failure"]

    prohibited = spec["claim_boundary"]["prohibited"]
    assert "exact lexicographic matching" in prohibited
    assert "same matching objective as v1" in prohibited
    assert "asymptotic near-linear Dinic without a separate proof" in prohibited
    assert len(spec["unresolved_formal_details"]) >= 5
