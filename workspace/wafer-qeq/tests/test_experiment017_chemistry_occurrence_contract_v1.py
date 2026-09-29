from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "chemistry_occurrence_contract_v1.py"
)
SPEC = importlib.util.spec_from_file_location(
    "experiment017_chemistry_occurrence_contract_v1",
    CONTRACT_PATH,
)
assert SPEC is not None and SPEC.loader is not None
contract = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = contract
SPEC.loader.exec_module(contract)

EXPECTED_SOURCE_SHA256 = (
    "0c2c2fb9d872499043110d5ba5e5721c1021e64d2272ceb2c03280490d4180b4"
)
EXPECTED_CONTRACT_SHA256 = (
    "f448dcee944ed88d910d06a7b7d4afaa7f52ab784c719c092abc6c7d85deece6"
)
EXPECTED_PLACEMENT_SHA256 = (
    "857213ed2e42cbc4d3f760de99abeb4277de6e8054c4d6ce0662462dcc5ae6a1"
)
EXPECTED_D4_REGISTRY_SHA256 = (
    "c8b77dc92190414ca024087be4b1a64962f712c9d5b42ae57bffa4ea0f53fd17"
)
ATOM_IDS = tuple(range(1, 10))
EDGES = ((1, 8), (3, 8), (1, 6), (7, 6))


def _claim_flags(record: dict[str, object]) -> dict[str, bool]:
    flags = record["claim_boundary"]
    assert isinstance(flags, dict)
    return flags


def _independent_dimensions(atom_count: int) -> tuple[int, int]:
    width = math.isqrt(atom_count)
    if width * width < atom_count:
        width += 1
    return width, (atom_count + width - 1) // width


def _independent_map(
    action: str,
    *,
    width: int,
    height: int,
    coordinate: tuple[int, int],
) -> tuple[int, int]:
    x, y = coordinate
    if action == "identity":
        return x, y
    if action == "mirror-x":
        return width - 1 - x, y
    if action == "mirror-y":
        return x, height - 1 - y
    if action == "rotate-180":
        return width - 1 - x, height - 1 - y
    if action == "transpose-main":
        return y, x
    if action == "rotate-90-clockwise":
        return height - 1 - y, x
    if action == "rotate-90-counterclockwise":
        return y, width - 1 - x
    if action == "transpose-anti":
        return height - 1 - y, width - 1 - x
    raise AssertionError(action)


def _independent_path(
    start: tuple[int, int],
    end: tuple[int, int],
) -> list[list[int]]:
    if start[1] == end[1]:
        step = 1 if end[0] > start[0] else -1
        return [[x, start[1]] for x in range(start[0], end[0] + step, step)]
    assert start[0] == end[0]
    step = 1 if end[1] > start[1] else -1
    return [[start[0], y] for y in range(start[1], end[1] + step, step)]


def _independent_metrics_and_witnesses(
    atom_ids: tuple[int, ...],
    edges: tuple[tuple[int, int], ...],
    action: str,
) -> tuple[dict[str, int], list[dict[str, object]]]:
    canonical_ids = tuple(sorted(atom_ids))
    width, height = _independent_dimensions(len(canonical_ids))
    coordinates = {
        atom_id: _independent_map(
            action,
            width=width,
            height=height,
            coordinate=(index % width, index // width),
        )
        for index, atom_id in enumerate(canonical_ids)
    }
    neighbors = {atom_id: set() for atom_id in canonical_ids}
    for left, right in edges:
        neighbors[left].add(right)
        neighbors[right].add(left)

    common_pairs = 0
    common_triples = 0
    witnesses = []
    for source_index, source_lo in enumerate(canonical_ids):
        for source_hi in canonical_ids[source_index + 1 :]:
            terminals = sorted(neighbors[source_lo] & neighbors[source_hi])
            common_pairs += bool(terminals)
            common_triples += len(terminals)
            choices = []
            for terminal in terminals:
                x_u, y_u = coordinates[source_lo]
                x_v, y_v = coordinates[source_hi]
                x_w, y_w = coordinates[terminal]
                if (
                    x_u == x_v
                    and min(y_u, y_v) < y_w < max(y_u, y_v)
                    and abs(x_w - x_u) >= 2
                ):
                    order = "YX"
                    bend = (x_u, y_w)
                    orientation = (
                        "vertical-u-to-v-"
                        + ("north" if y_v > y_u else "south")
                        + "-suffix-"
                        + ("east" if x_w > x_u else "west")
                    )
                elif (
                    y_u == y_v
                    and min(x_u, x_v) < x_w < max(x_u, x_v)
                    and abs(y_w - y_u) >= 2
                ):
                    order = "XY"
                    bend = (x_w, y_u)
                    orientation = (
                        "horizontal-u-to-v-"
                        + ("east" if x_v > x_u else "west")
                        + "-suffix-"
                        + ("north" if y_w > y_u else "south")
                    )
                else:
                    continue
                path = _independent_path(bend, (x_w, y_w))
                path_bytes = json.dumps(
                    path,
                    separators=(",", ":"),
                ).encode("ascii")
                choices.append(
                    (
                        (
                            source_lo,
                            source_hi,
                            terminal,
                            orientation,
                            path_bytes,
                        ),
                        {
                            "source_atom_lo": source_lo,
                            "source_atom_hi": source_hi,
                            "terminal_atom_id": terminal,
                            "dimension_order": order,
                            "normalized_orientation": orientation,
                            "directed_path": path,
                            "suffix_link_count": len(path) - 1,
                        },
                    )
                )
            if choices:
                witnesses.append(min(choices, key=lambda item: item[0])[1])

    suffix_edge_sum = sum(
        witness["suffix_link_count"] for witness in witnesses
    )
    metrics = {
        "atom_count": len(canonical_ids),
        "possible_source_pairs": (
            len(canonical_ids) * (len(canonical_ids) - 1) // 2
        ),
        "logical_pair_count": len(edges),
        "common_source_pairs": common_pairs,
        "common_neighbor_triples": common_triples,
        "suffix_source_pairs": len(witnesses),
        "suffix_edge_sum": suffix_edge_sum,
        "fused_suffix_word_edge_sum": 2 * suffix_edge_sum,
    }
    return metrics, witnesses


def test_source_and_canonical_foundation_hashes_are_pinned() -> None:
    assert hashlib.sha256(CONTRACT_PATH.read_bytes()).hexdigest() == (
        EXPECTED_SOURCE_SHA256
    )
    assert contract.chemistry_occurrence_contract_sha256_v1() == (
        EXPECTED_CONTRACT_SHA256
    )
    assert contract.rank_grid_placement_sha256_v1(ATOM_IDS) == (
        EXPECTED_PLACEMENT_SHA256
    )
    assert contract.d4_mapped_placement_registry_sha256_v1(ATOM_IDS) == (
        EXPECTED_D4_REGISTRY_SHA256
    )
    decoded = json.loads(contract.chemistry_occurrence_contract_bytes_v1())
    assert decoded == contract.chemistry_occurrence_contract_record_v1()
    assert all(value is False for value in _claim_flags(decoded).values())


def test_rank_grid_is_graph_blind_sorted_injective_and_near_square() -> None:
    record = contract.rank_grid_placement_record_v1(tuple(reversed(ATOM_IDS)))
    mapping = record["realized_mapping"]
    assert mapping["dimensions"] == {"width": 3, "height": 3}
    assert [item["atom_id"] for item in mapping["atom_to_coordinate"]] == list(
        ATOM_IDS
    )
    assert [item["coordinate"] for item in mapping["atom_to_coordinate"]] == [
        [index % 3, index // 3] for index in range(9)
    ]
    assert record["placement_reads_graph"] is False
    assert record["placement_reads_outcomes"] is False
    assert record["colocation_allowed"] is False
    assert all(value is False for value in _claim_flags(record).values())


@pytest.mark.parametrize("atom_count", (1, 2, 5, 6, 7, 15, 16, 17))
def test_rank_grid_dimensions_follow_exact_integer_rules(atom_count: int) -> None:
    atom_ids = tuple(range(1, atom_count + 1))
    record = contract.rank_grid_placement_record_v1(atom_ids)
    assert tuple(record["realized_mapping"]["dimensions"].values()) == (
        _independent_dimensions(atom_count)
    )


def test_d4_registry_evaluates_every_action_and_deduplicates_only_bytes() -> None:
    full = contract.d4_mapped_placement_registry_record_v1(ATOM_IDS)
    assert full["action_order"] == list(contract.D4_ACTIONS)
    assert len(full["actions"]) == 8
    assert full["unique_placement_count"] == 8
    assert all(action["inverse_roundtrip_equal"] for action in full["actions"])
    assert full["children_are_independent_samples"] is False
    assert full["children_are_null_replicates"] is False

    singleton = contract.d4_mapped_placement_registry_record_v1((7,))
    assert singleton["unique_placement_count"] == 1
    assert singleton["unique_placements"][0]["equivalent_action_ids"] == list(
        contract.D4_ACTIONS
    )


def test_adjacency_retains_isolates_and_is_input_order_invariant() -> None:
    expected = contract.simple_undirected_adjacency_v1(ATOM_IDS, EDGES)
    observed = contract.simple_undirected_adjacency_v1(
        tuple(reversed(ATOM_IDS)),
        tuple((right, left) for left, right in reversed(EDGES)),
    )
    assert observed == expected
    adjacency = dict(expected)
    assert adjacency[2] == ()
    assert adjacency[9] == ()
    assert adjacency[1] == (6, 8)


@pytest.mark.parametrize("action", contract.D4_ACTIONS)
def test_metrics_and_selected_witnesses_match_independent_bruteforce(
    action: str,
) -> None:
    expected_metrics, expected_witnesses = _independent_metrics_and_witnesses(
        ATOM_IDS,
        EDGES,
        action,
    )
    observed_metrics = contract.occurrence_metric_record_v1(
        ATOM_IDS,
        EDGES,
        action_id=action,
    )
    observed_witnesses = contract.occurrence_witness_record_v1(
        ATOM_IDS,
        EDGES,
        action_id=action,
    )["selected_witnesses"]
    assert {
        field: observed_metrics[field] for field in expected_metrics
    } == expected_metrics
    assert [
        {
            field: witness[field]
            for field in (
                "source_atom_lo",
                "source_atom_hi",
                "terminal_atom_id",
                "dimension_order",
                "normalized_orientation",
                "directed_path",
                "suffix_link_count",
            )
        }
        for witness in observed_witnesses
    ] == expected_witnesses
    assert observed_metrics["fused_suffix_word_edge_sum"] == (
        2 * observed_metrics["suffix_edge_sum"]
    )
    assert observed_metrics["integer_metrics_only"] is True
    assert all(value is False for value in _claim_flags(observed_metrics).values())


def test_multiple_passing_terminals_use_frozen_lexicographic_choice() -> None:
    atom_ids = tuple(range(1, 17))
    edges = (
        (1, 10),
        (4, 10),
        (1, 11),
        (4, 11),
    )
    witness_record = contract.occurrence_witness_record_v1(atom_ids, edges)
    assert witness_record["passing_triple_count"] == 2
    assert witness_record["selected_witness_count"] == 1
    witness = witness_record["selected_witnesses"][0]
    assert witness["source_atom_lo"] == 1
    assert witness["source_atom_hi"] == 4
    assert witness["terminal_atom_id"] == 10
    assert witness["directed_path"] == [[1, 0], [1, 1], [1, 2]]


def test_metric_denominator_includes_every_isolated_atom() -> None:
    metrics = contract.occurrence_metric_record_v1(
        (1, 2, 3, 4, 5),
        ((1, 2),),
    )
    assert metrics["atom_count"] == 5
    assert metrics["possible_source_pairs"] == 10
    assert metrics["logical_pair_count"] == 1
    assert metrics["common_source_pairs"] == 0
    assert metrics["common_pair_fraction"] == {
        "numerator": 0,
        "denominator": 10,
    }


@pytest.mark.parametrize(
    ("atom_ids", "edges"),
    (
        ([1, 2], ()),
        ((1, True), ()),
        ((0, 1), ()),
        ((1, 1), ()),
        ((1, 2), [(1, 2)]),
        ((1, 2), ((1, 1),)),
        ((1, 2), ((1, 2), (2, 1))),
        ((1, 2), ((1, 3),)),
    ),
)
def test_graph_and_atom_inputs_fail_closed(
    atom_ids: object,
    edges: object,
) -> None:
    with pytest.raises(contract.ChemistryOccurrenceContractV1Error):
        contract.simple_undirected_graph_record_v1(atom_ids, edges)


def test_activation_fields_remain_null_and_real_activation_is_refused() -> None:
    parameters = contract.activation_required_nulls_record_v1()
    assert tuple(parameters) == contract.ACTIVATION_REQUIRED_NULL_FIELDS
    assert all(value is None for value in parameters.values())
    contract.validate_activation_required_nulls_v1(parameters)

    mutated = dict(parameters)
    mutated["graph_null_replicate_count"] = 100
    with pytest.raises(contract.ChemistryOccurrenceContractV1Error):
        contract.validate_activation_required_nulls_v1(mutated)
    with pytest.raises(contract.ChemistryOccurrenceContractV1Error):
        contract.validate_activation_required_nulls_v1(
            parameters,
            request_real_activation=True,
        )
    with pytest.raises(contract.ChemistryOccurrenceContractV1Error):
        contract.validate_activation_required_nulls_v1(
            parameters,
            request_real_activation=1,
        )


@pytest.mark.parametrize(
    "record",
    (
        {"float": 1.0},
        {"tuple": (1, 2)},
        {1: "bad-key"},
    ),
)
def test_canonical_encoder_rejects_noncanonical_json_types(
    record: object,
) -> None:
    with pytest.raises(contract.ChemistryOccurrenceContractV1Error):
        contract.canonical_ascii_bytes_v1(record)


def test_source_has_no_protected_or_outcome_bearing_imports() -> None:
    source = CONTRACT_PATH.read_text(encoding="utf-8")
    forbidden_roots = {
        "waferqeq_interchange",
        "waferqeq_compiler",
        "qeq_operator_v2",
        "fabric_simulator",
        "boto3",
        "paramiko",
    }
    imported_roots: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.partition(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported_roots.add(node.module.partition(".")[0])
    assert imported_roots.isdisjoint(forbidden_roots)


def test_self_check_is_pythonhashseed_and_call_order_invariant() -> None:
    script = (
        "import importlib.util,json,pathlib;"
        f"p=pathlib.Path({str(CONTRACT_PATH)!r});"
        "s=importlib.util.spec_from_file_location('c',p);"
        "m=importlib.util.module_from_spec(s);s.loader.exec_module(m);"
        "m.rank_grid_placement_record_v1(tuple(range(9,0,-1)));"
        "print(m.canonical_ascii_bytes_v1(m.self_check_v1()).decode('ascii'))"
    )
    outputs = []
    for seed in ("0", "1", "777"):
        completed = subprocess.run(
            [sys.executable, "-I", "-B", "-c", script],
            cwd=ROOT,
            env={
                "PYTHONHASHSEED": seed,
                "PYTHONDONTWRITEBYTECODE": "1",
            },
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        outputs.append(completed.stdout)
    assert len(set(outputs)) == 1
