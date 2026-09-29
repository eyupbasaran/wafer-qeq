#!/usr/bin/env python3
"""Independent verifier for the Experiment 017 rectilinear family registry.

This verifier is deliberately authority-independent.  It imports neither the
producer contract nor waferqeq_compiler.  It reconstructs the closed registry
from integer rules, checks canonical ASCII JSON and content hashes, and
independently enumerates synchronous fixed-path epoch actions for every
registered abstract cell.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


VERIFIER_ID = "experiment017-rectilinear-strict-pair-independent-verifier-v1"
SCHEMA_ID = "waferqeq.experiment017.rectilinear-strict-pair-family"
SCHEMA_VERSION = 1
REGISTRY_ID = "experiment017-rectilinear-strict-pair-family-v1"
MEMBER_SCHEMA_ID = "waferqeq.experiment017.rectilinear-strict-pair-member"
MEMBER_SCHEMA_VERSION = 1

EXPECTED_REGISTRY_SHA256 = (
    "5744c35ffc0f34bae6a342ab94aa388cdd64f8b4405950f8db8e46acf282ec79"
)
EXPECTED_CANONICAL_REGISTRY_BYTES = 628_797
MAX_INPUT_BYTES = 1_048_576

STATE_ORDER = ("II", "AI", "IA", "AA")
PAYLOAD_WORD_DOMAIN = (1, 2)
CAPACITY_ORDER = ("p", "2p")
OBJECTIVE_ORDER = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
)
MAX_TOTAL_ROLE_EDGE_INCIDENCES = 16
EXPECTED_MEMBER_COUNT = 112
EXPECTED_CORE_COUNT = 36
EXPECTED_CELL_COUNT = 1792

STRICT_FALSE_CLAIM_KEYS = (
    "production_candidate_generation_verified",
    "production_optimizer_behavior_verified",
    "runtime_local_plus_transit_merge_verified",
    "fabric_simulator_execution_verified",
    "chemistry_relevance_verified",
    "wse3_hardware_execution_verified",
)

Coordinate = tuple[int, int]
DirectedEdge = tuple[Coordinate, Coordinate]
LinkCounts = tuple[int, ...]


class VerificationError(ValueError):
    """Raised when an input or independently reconstructed invariant fails."""


def _canonical_json_bytes(value: Any) -> bytes:
    try:
        text = json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        )
        encoded = text.encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as error:
        raise VerificationError(f"value is not canonical-JSON compatible: {error}") from error
    if json.loads(encoded.decode("ascii")) != value:
        raise VerificationError("canonical JSON round trip changed the value")
    return encoded


def _canonical_json_text(value: Any) -> str:
    return _canonical_json_bytes(value).decode("ascii")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_json(value: Any) -> str:
    return _sha256_bytes(_canonical_json_bytes(value))


def _reject_constant(token: str) -> None:
    raise VerificationError(f"non-finite JSON constant is forbidden: {token}")


def _object_without_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise VerificationError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _parse_canonical_input(raw: bytes) -> Any:
    if not raw:
        raise VerificationError("input JSON is empty")
    if len(raw) > MAX_INPUT_BYTES:
        raise VerificationError(
            f"input JSON exceeds {MAX_INPUT_BYTES} bytes"
        )
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as error:
        raise VerificationError("input JSON is not ASCII") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_object_without_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as error:
        raise VerificationError(f"invalid JSON: {error}") from error
    if _canonical_json_bytes(value) != raw:
        raise VerificationError(
            "input is not exact canonical ASCII JSON "
            "(sorted keys, compact separators, and no trailing newline required)"
        )
    return value


def _member_id(a: int, b: int, c: int) -> str:
    return f"rectilinear-sp-v1-a{a:02d}-b{b:02d}-c{c:02d}"


def _yx_vertices(x: int, y: int) -> list[list[int]]:
    return (
        [[x, current_y] for current_y in range(y, -1, -1)]
        + [[current_x, 0] for current_x in range(x - 1, -1, -1)]
    )


def _xy_vertices(x: int, y: int) -> list[list[int]]:
    return (
        [[current_x, y] for current_x in range(x, -1, -1)]
        + [[0, current_y] for current_y in range(y - 1, -1, -1)]
    )


def _directed_edges(vertices: Sequence[Sequence[int]]) -> list[list[list[int]]]:
    return [
        [[first[0], first[1]], [second[0], second[1]]]
        for first, second in zip(vertices, vertices[1:])
    ]


def _path_record(family_id: str, vertices: list[list[int]]) -> dict[str, Any]:
    return {
        "family_id": family_id,
        "hop_count": len(vertices) - 1,
        "vertices": vertices,
        "directed_edges": _directed_edges(vertices),
    }


def _strict_false_claims() -> dict[str, bool]:
    return {key: False for key in STRICT_FALSE_CLAIM_KEYS}


def _parent_transform_policy() -> dict[str, Any]:
    return {
        "parent_identity_fields": ["a", "b", "c"],
        "canonical_template_padding_is_part_of_parent": True,
        "upper_template_padding_is_parent_axis": False,
        "translations_count_as_new_parents": False,
        "additional_inactive_padding_counts_as_new_parent": False,
        "rotations_count_as_new_parents": False,
        "reflections_count_as_new_parents": False,
        "payload_values_count_as_new_parents": False,
        "capacity_arms_count_as_new_parents": False,
        "state_arms_count_as_new_parents": False,
        "repeated_executions_count_as_new_parents": False,
        "transform_policy_id": "canonical-parent-with-clustered-transforms-v1",
    }


def _is_core(a: int, b: int, c: int) -> bool:
    scale_sum = a + c
    if scale_sum not in {2, 4, 6}:
        return False
    maximum_b = MAX_TOTAL_ROLE_EDGE_INCIDENCES - 2 * scale_sum
    return b in {
        1,
        (maximum_b + 2) // 3,
        (2 * maximum_b + 2) // 3,
        maximum_b,
    }


def _formula_objective(
    a: int,
    b: int,
    c: int,
    payload_words: int,
    capacity_id: str,
    state: str,
) -> list[int]:
    total_edges = 2 * a + b + 2 * c
    epochs = a + b + c
    if capacity_id == "2p":
        launched_batches = {
            "II": a + b + 2 * c,
            "AI": total_edges,
            "IA": total_edges,
            "AA": a + b + c,
        }[state]
        maximum_link_batches = 1
    elif capacity_id == "p":
        launched_batches = total_edges
        maximum_link_batches = 2 if state in {"II", "AA"} else 1
    else:
        raise VerificationError(f"unknown capacity ID: {capacity_id!r}")
    return [
        epochs,
        launched_batches,
        maximum_link_batches,
        payload_words * total_edges,
        payload_words * (total_edges - 2),
    ]


def _expected_cells(a: int, b: int, c: int) -> list[dict[str, Any]]:
    cells: list[dict[str, Any]] = []
    for payload_words in PAYLOAD_WORD_DOMAIN:
        for capacity_id in CAPACITY_ORDER:
            maximum_batch_words = (
                payload_words if capacity_id == "p" else 2 * payload_words
            )
            for state in STATE_ORDER:
                cells.append(
                    {
                        "cell_id": (
                            f"p{payload_words}-{capacity_id.lower()}-{state.lower()}"
                        ),
                        "payload_words": payload_words,
                        "capacity_id": capacity_id,
                        "max_batch_words": maximum_batch_words,
                        "state": state,
                        "objective": _formula_objective(
                            a,
                            b,
                            c,
                            payload_words,
                            capacity_id,
                            state,
                        ),
                    }
                )
    return cells


def _build_member(a: int, b: int, c: int) -> dict[str, Any]:
    total_edges = 2 * a + b + 2 * c
    role0_i = _yx_vertices(a, c)
    role0_a = _xy_vertices(a, c)
    role1_i = _yx_vertices(a + b, c)
    role1_a = _xy_vertices(a + b, c)
    square_member = a == b == c
    return {
        "schema": MEMBER_SCHEMA_ID,
        "schema_version": MEMBER_SCHEMA_VERSION,
        "member_id": _member_id(a, b, c),
        "parameters": {"a": a, "b": b, "c": c},
        "order_key": [a + c, a, c, b],
        "canonical_template_mesh": {
            "width": a + b + 1,
            "height": 2 * c + 1,
            "coordinate_lift": {
                "x_template_coordinates": [0, 1, 2],
                "x_lifted_coordinates": [0, a, a + b],
                "y_template_coordinates": [0, 1, 2],
                "y_lifted_coordinates": [0, c, 2 * c],
            },
            "upper_strip_policy": "frozen-template-padding",
        },
        "path_active_bounding_box": {
            "origin": [0, 0],
            "width": a + b + 1,
            "height": c + 1,
            "maximum_active_coordinate": [a + b, c],
        },
        "terminals": {
            "consumer": [0, 0],
            "role0_source": [a, c],
            "role1_source": [a + b, c],
            "sources_are_distinct": True,
            "consumer_is_common": True,
        },
        "paths": {
            "role0": {
                "I": _path_record("pruned-yx", role0_i),
                "A": _path_record("pruned-xy", role0_a),
            },
            "role1": {
                "I": _path_record("pruned-yx", role1_i),
                "A": _path_record("pruned-xy", role1_a),
            },
        },
        "derived": {
            "D_total_role_edge_incidences": total_edges,
            "R_longest_route_epochs": a + b + c,
            "role0_hops": a + c,
            "role1_hops": a + b + c,
            "transit_vertex_occurrences_per_word": total_edges - 2,
            "unilateral_batch_penalty_at_2p": a,
            "coordinated_batch_gain_at_2p": c,
        },
        "directed_cross_role_overlap": {
            "state_order": list(STATE_ORDER),
            "counts": [a, 0, 0, a + c],
            "formula": ["a", "0", "0", "a+c"],
        },
        "abstract_formula_contract": {
            "objective_order": list(OBJECTIVE_ORDER),
            "payload_word_hops": "p*D",
            "transit_resident_words": "p*(D-2)",
            "occupied_epochs": "R",
            "capacity_p": {
                "launched_batches": {
                    "II": "D",
                    "AI": "D",
                    "IA": "D",
                    "AA": "D",
                },
                "maximum_directed_link_batches": {
                    "II": 2,
                    "AI": 1,
                    "IA": 1,
                    "AA": 2,
                },
                "restricted_endpoint_class": ["AI", "IA"],
            },
            "capacity_2p": {
                "launched_batches": {
                    "II": "a+b+2*c",
                    "AI": "D",
                    "IA": "D",
                    "AA": "R",
                },
                "maximum_directed_link_batches": {
                    "II": 1,
                    "AI": 1,
                    "IA": 1,
                    "AA": 1,
                },
                "strict_order": [["AA"], ["II"], ["AI", "IA"]],
            },
        },
        "expected_abstract_cells": _expected_cells(a, b, c),
        "expected_abstract_cell_count": 16,
        "confirmatory_core_member": _is_core(a, b, c),
        "square_subfamily": {
            "is_member": square_member,
            "m": a if square_member else None,
            "relation": "a=b=c=m",
        },
        "parent_transform_policy": _parent_transform_policy(),
        "strict_false_claims": _strict_false_claims(),
    }


def _eligible_triples() -> list[tuple[int, int, int]]:
    triples = [
        (a, b, c)
        for a in range(1, MAX_TOTAL_ROLE_EDGE_INCIDENCES + 1)
        for c in range(1, MAX_TOTAL_ROLE_EDGE_INCIDENCES + 1)
        for b in range(1, MAX_TOTAL_ROLE_EDGE_INCIDENCES + 1)
        if 2 * a + b + 2 * c <= MAX_TOTAL_ROLE_EDGE_INCIDENCES
    ]
    triples.sort(
        key=lambda triple: (
            triple[0] + triple[2],
            triple[0],
            triple[2],
            triple[1],
        )
    )
    return triples


def _build_registry() -> dict[str, Any]:
    members = [_build_member(a, b, c) for a, b, c in _eligible_triples()]
    member_hashes = [
        {"member_id": member["member_id"], "sha256": _sha256_json(member)}
        for member in members
    ]
    hash_by_id = {
        record["member_id"]: record["sha256"] for record in member_hashes
    }
    core_ids = [
        member["member_id"]
        for member in members
        if member["confirmatory_core_member"]
    ]
    core_hashes = [
        {"member_id": member_id, "sha256": hash_by_id[member_id]}
        for member_id in core_ids
    ]
    square_ids = [
        member["member_id"]
        for member in members
        if member["square_subfamily"]["is_member"]
    ]
    return {
        "schema": SCHEMA_ID,
        "schema_version": SCHEMA_VERSION,
        "registry_id": REGISTRY_ID,
        "document_status": "outcome-free-structural-contract",
        "member_order": ["a+c", "a", "c", "b"],
        "eligibility": {
            "a_domain": "positive-integers",
            "b_domain": "positive-integers",
            "c_domain": "positive-integers",
            "formula": "2*a+b+2*c<=16",
            "maximum_total_role_edge_incidences": (
                MAX_TOTAL_ROLE_EDGE_INCIDENCES
            ),
        },
        "exact_domains": {
            "payload_words": list(PAYLOAD_WORD_DOMAIN),
            "capacity_ids": list(CAPACITY_ORDER),
            "states": list(STATE_ORDER),
            "objective_order": list(OBJECTIVE_ORDER),
        },
        "canonical_template_contract": {
            "mesh_width": "a+b+1",
            "mesh_height": "2*c+1",
            "active_path_box_width": "a+b+1",
            "active_path_box_height": "c+1",
            "upper_strip_policy": "frozen-template-padding",
            "padding_is_selection_axis": False,
        },
        "members": members,
        "member_count": len(members),
        "member_hash_algorithm": "sha256-canonical-ascii-json-v1",
        "member_hashes": member_hashes,
        "confirmatory_core": {
            "selection_id": "even-scale-four-separation-levels-v1",
            "selection_uses_outcomes": False,
            "selection_uses_hashes": False,
            "scale_sums": [2, 4, 6],
            "maximum_b_formula": "16-2*(a+c)",
            "b_selection_formula": [
                "1",
                "ceil(maximum_b/3)",
                "ceil(2*maximum_b/3)",
                "maximum_b",
            ],
            "member_count": len(core_ids),
            "member_ids": core_ids,
            "member_hashes": core_hashes,
        },
        "expected_abstract_cells": {
            "member_count": len(members),
            "payload_count": len(PAYLOAD_WORD_DOMAIN),
            "capacity_count": len(CAPACITY_ORDER),
            "state_count": len(STATE_ORDER),
            "independent_cell_count": (
                len(members)
                * len(PAYLOAD_WORD_DOMAIN)
                * len(CAPACITY_ORDER)
                * len(STATE_ORDER)
            ),
            "statistical_independence_claimed": False,
        },
        "square_subfamily": {
            "relation": "a=b=c=m",
            "m_domain_under_edge_bound": [1, 2, 3],
            "canonical_mesh_side": "2*m+1",
            "member_ids": square_ids,
        },
        "parent_transform_policy": _parent_transform_policy(),
        "strict_false_claims": _strict_false_claims(),
        "hash_firewall": {
            "hashes_bind_integrity_only": True,
            "hashes_used_for_selection": False,
            "hashes_used_for_ordering": False,
            "hashes_used_for_arm_assignment": False,
            "hashes_used_for_tie_breaking": False,
        },
    }


def _state_paths(
    a: int,
    b: int,
    c: int,
    state: str,
) -> tuple[tuple[Coordinate, ...], tuple[Coordinate, ...]]:
    if state not in STATE_ORDER:
        raise VerificationError(f"unknown state: {state!r}")
    role0 = _yx_vertices(a, c) if state[0] == "I" else _xy_vertices(a, c)
    role1 = (
        _yx_vertices(a + b, c)
        if state[1] == "I"
        else _xy_vertices(a + b, c)
    )
    return (
        tuple((vertex[0], vertex[1]) for vertex in role0),
        tuple((vertex[0], vertex[1]) for vertex in role1),
    )


def _insert_nondominated(
    records: set[LinkCounts],
    candidate: LinkCounts,
) -> None:
    for existing in records:
        if all(old <= new for old, new in zip(existing, candidate)):
            return
    dominated = {
        existing
        for existing in records
        if all(new <= old for new, old in zip(candidate, existing))
    }
    records.difference_update(dominated)
    records.add(candidate)


def _enumerate_fixed_path_actions(
    *,
    path0: tuple[Coordinate, ...],
    path1: tuple[Coordinate, ...],
    payload_words: int,
    maximum_batch_words: int,
) -> dict[str, Any]:
    """Exhaustively minimize epochs, batches, then max directed-link count."""

    edges0 = tuple(zip(path0, path0[1:]))
    edges1 = tuple(zip(path1, path1[1:]))
    all_edges = tuple(sorted(set(edges0) | set(edges1)))
    edge_index = {edge: index for index, edge in enumerate(all_edges)}
    zero_counts = (0,) * len(all_edges)
    final_position = (len(path0) - 1, len(path1) - 1)
    maximum_epochs = len(edges0) + len(edges1)

    frontier: dict[tuple[int, int], set[LinkCounts]] = {
        (0, 0): {zero_counts}
    }
    evaluated_action_transitions = 0
    reached_position_count = 1

    for epoch in range(1, maximum_epochs + 1):
        next_frontier: dict[tuple[int, int], set[LinkCounts]] = {}
        for position in sorted(frontier):
            index0, index1 = position
            can_move0 = index0 < len(edges0)
            can_move1 = index1 < len(edges1)
            choices0 = (False, True) if can_move0 else (False,)
            choices1 = (False, True) if can_move1 else (False,)

            for counts in sorted(frontier[position]):
                for move0 in choices0:
                    for move1 in choices1:
                        if not move0 and not move1:
                            continue

                        edge0 = edges0[index0] if move0 else None
                        edge1 = edges1[index1] if move1 else None
                        batch_edges: tuple[DirectedEdge, ...]

                        if edge0 is not None and edge1 is not None:
                            if edge0 == edge1:
                                if 2 * payload_words > maximum_batch_words:
                                    continue
                                batch_edges = (edge0,)
                            else:
                                # Outgoing and incoming PE resources are each
                                # capacity one.  Sending and receiving at the
                                # same PE are distinct resources.
                                if edge0[0] == edge1[0]:
                                    continue
                                if edge0[1] == edge1[1]:
                                    continue
                                batch_edges = (edge0, edge1)
                        elif edge0 is not None:
                            batch_edges = (edge0,)
                        elif edge1 is not None:
                            batch_edges = (edge1,)
                        else:
                            raise AssertionError("unreachable empty action")

                        evaluated_action_transitions += 1
                        updated = list(counts)
                        for edge in batch_edges:
                            updated[edge_index[edge]] += 1
                        updated_counts = tuple(updated)
                        next_position = (
                            index0 + int(move0),
                            index1 + int(move1),
                        )
                        records = next_frontier.setdefault(next_position, set())
                        _insert_nondominated(records, updated_counts)

        reached_position_count += len(next_frontier)
        terminal_counts = next_frontier.get(final_position)
        if terminal_counts:
            best_counts = min(
                terminal_counts,
                key=lambda counts: (
                    sum(counts),
                    max(counts, default=0),
                    counts,
                ),
            )
            return {
                "occupied_epochs": epoch,
                "launched_batches": sum(best_counts),
                "maximum_directed_link_batches": max(best_counts, default=0),
                "optimal_link_count_vector": list(best_counts),
                "directed_link_order": [
                    [[edge[0][0], edge[0][1]], [edge[1][0], edge[1][1]]]
                    for edge in all_edges
                ],
                "evaluated_action_transitions": evaluated_action_transitions,
                "reached_position_frontier_count": reached_position_count,
            }
        frontier = next_frontier

    raise VerificationError("fixed paths have no feasible complete schedule")


def _verify_cells(
    member: Mapping[str, Any],
) -> tuple[dict[str, Any], int]:
    parameters = member["parameters"]
    a = parameters["a"]
    b = parameters["b"]
    c = parameters["c"]
    cell_evidence: list[dict[str, Any]] = []

    for cell in member["expected_abstract_cells"]:
        payload_words = cell["payload_words"]
        capacity_id = cell["capacity_id"]
        maximum_batch_words = cell["max_batch_words"]
        state = cell["state"]
        formula_objective = _formula_objective(
            a,
            b,
            c,
            payload_words,
            capacity_id,
            state,
        )
        if cell["objective"] != formula_objective:
            raise VerificationError(
                f"{member['member_id']} {cell['cell_id']} record/formula mismatch"
            )

        path0, path1 = _state_paths(a, b, c, state)
        enumeration = _enumerate_fixed_path_actions(
            path0=path0,
            path1=path1,
            payload_words=payload_words,
            maximum_batch_words=maximum_batch_words,
        )
        enumerated_objective = [
            enumeration["occupied_epochs"],
            enumeration["launched_batches"],
            enumeration["maximum_directed_link_batches"],
            payload_words * ((len(path0) - 1) + (len(path1) - 1)),
            payload_words * ((len(path0) - 2) + (len(path1) - 2)),
        ]
        if enumerated_objective != formula_objective:
            raise VerificationError(
                f"{member['member_id']} {cell['cell_id']} "
                "action enumeration/formula mismatch: "
                f"{enumerated_objective!r} != {formula_objective!r}"
            )
        cell_evidence.append(
            {
                "cell_id": cell["cell_id"],
                "enumerated_objective": enumerated_objective,
                "optimal_link_count_vector_sha256": _sha256_json(
                    {
                        "directed_link_order": enumeration["directed_link_order"],
                        "optimal_link_count_vector": (
                            enumeration["optimal_link_count_vector"]
                        ),
                    }
                ),
                "evaluated_action_transitions": (
                    enumeration["evaluated_action_transitions"]
                ),
                "reached_position_frontier_count": (
                    enumeration["reached_position_frontier_count"]
                ),
            }
        )

    receipt_body = {
        "schema": (
            "waferqeq.experiment017.rectilinear-strict-pair-member-"
            "verification-receipt"
        ),
        "schema_version": 1,
        "verifier_id": VERIFIER_ID,
        "member_id": member["member_id"],
        "member_sha256": _sha256_json(member),
        "verified_cell_count": len(cell_evidence),
        "cell_evidence_sha256": _sha256_json(cell_evidence),
        "action_model": {
            "waiting_allowed": True,
            "same_epoch_forwarding_allowed": False,
            "directed_link_batches_per_epoch": 1,
            "outgoing_batches_per_pe_per_epoch": 1,
            "incoming_batches_per_pe_per_epoch": 1,
            "incoming_and_outgoing_are_distinct_resources": True,
            "packed_values_move_as_one_batch": True,
            "objective_order": list(OBJECTIVE_ORDER),
        },
    }
    receipt = dict(receipt_body)
    receipt["receipt_sha256"] = _sha256_json(receipt_body)
    return receipt, len(cell_evidence)


def verify_registry_bytes(raw: bytes) -> dict[str, Any]:
    """Verify one canonical producer registry and return a canonical receipt."""

    parsed = _parse_canonical_input(raw)
    if not isinstance(parsed, Mapping):
        raise VerificationError("top-level JSON value must be an object")

    independently_reconstructed = _build_registry()
    reconstructed_bytes = _canonical_json_bytes(independently_reconstructed)
    reconstructed_sha256 = _sha256_bytes(reconstructed_bytes)
    if len(reconstructed_bytes) != EXPECTED_CANONICAL_REGISTRY_BYTES:
        raise VerificationError(
            "internal reconstruction byte count drifted from the frozen value"
        )
    if reconstructed_sha256 != EXPECTED_REGISTRY_SHA256:
        raise VerificationError(
            "internal reconstruction hash drifted from the frozen value"
        )
    if raw != reconstructed_bytes:
        raise VerificationError(
            "input differs from the independently reconstructed closed registry"
        )

    # Recompute rather than trust every integrity binding in the parsed input.
    members = parsed["members"]
    if len(members) != EXPECTED_MEMBER_COUNT:
        raise VerificationError("member count is not 112")
    recomputed_member_hashes = [
        {"member_id": member["member_id"], "sha256": _sha256_json(member)}
        for member in members
    ]
    if recomputed_member_hashes != parsed["member_hashes"]:
        raise VerificationError("member hash bindings do not verify")
    if len({record["member_id"] for record in recomputed_member_hashes}) != (
        EXPECTED_MEMBER_COUNT
    ):
        raise VerificationError("member IDs are missing or duplicated")
    if len({record["sha256"] for record in recomputed_member_hashes}) != (
        EXPECTED_MEMBER_COUNT
    ):
        raise VerificationError("member hashes are duplicated")

    hash_by_id = {
        record["member_id"]: record["sha256"]
        for record in recomputed_member_hashes
    }
    expected_core_ids = [
        member["member_id"]
        for member in members
        if _is_core(
            member["parameters"]["a"],
            member["parameters"]["b"],
            member["parameters"]["c"],
        )
    ]
    expected_core_hashes = [
        {"member_id": member_id, "sha256": hash_by_id[member_id]}
        for member_id in expected_core_ids
    ]
    if len(expected_core_ids) != EXPECTED_CORE_COUNT:
        raise VerificationError("confirmatory core count is not 36")
    if parsed["confirmatory_core"]["member_ids"] != expected_core_ids:
        raise VerificationError("confirmatory core IDs do not verify")
    if parsed["confirmatory_core"]["member_hashes"] != expected_core_hashes:
        raise VerificationError("confirmatory core hashes do not verify")

    member_receipts: list[dict[str, Any]] = []
    verified_cell_count = 0
    for member in members:
        member_receipt, member_cell_count = _verify_cells(member)
        member_receipts.append(member_receipt)
        verified_cell_count += member_cell_count
    if verified_cell_count != EXPECTED_CELL_COUNT:
        raise VerificationError("verified independent cell count is not 1792")

    receipt_body = {
        "schema": (
            "waferqeq.experiment017.rectilinear-strict-pair-family-"
            "verification-receipt"
        ),
        "schema_version": 1,
        "verifier_id": VERIFIER_ID,
        "input_registry_id": parsed["registry_id"],
        "input_registry_sha256": _sha256_bytes(raw),
        "input_canonical_byte_count": len(raw),
        "verified_member_count": len(members),
        "verified_confirmatory_core_count": len(expected_core_ids),
        "verified_independent_cell_count": verified_cell_count,
        "member_receipts": member_receipts,
        "member_receipts_sha256": _sha256_json(member_receipts),
        "claim_boundary": {
            "producer_imported": False,
            "waferqeq_compiler_imported": False,
            "production_candidate_generation_verified": False,
            "production_optimizer_behavior_verified": False,
            "runtime_local_plus_transit_merge_verified": False,
            "fabric_simulator_execution_verified": False,
            "chemistry_relevance_verified": False,
            "wse3_hardware_execution_verified": False,
        },
    }
    receipt = dict(receipt_body)
    receipt["receipt_sha256"] = _sha256_json(receipt_body)
    _canonical_json_bytes(receipt)
    return receipt


def _build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Independently verify one canonical Experiment 017 rectilinear "
            "strict-pair family registry."
        )
    )
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="path to the canonical ASCII JSON registry",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_argument_parser()
    arguments = parser.parse_args(argv)
    try:
        input_size = arguments.input.stat().st_size
        if input_size > MAX_INPUT_BYTES:
            raise VerificationError(
                f"input JSON exceeds {MAX_INPUT_BYTES} bytes before read"
            )
        raw = arguments.input.read_bytes()
        receipt = verify_registry_bytes(raw)
    except (OSError, VerificationError) as error:
        sys.stderr.write(f"verification failed: {error}\n")
        return 1
    sys.stdout.write(_canonical_json_text(receipt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
