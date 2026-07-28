"""Outcome-free registry for the Experiment 017 rectilinear strict-pair family.

This module contains structural, abstract-model expectations only.  It does not
claim production candidate generation, production optimizer behavior, runtime
merge legality, simulator execution, chemistry relevance, or WSE-3 execution.

The registry is deterministic and uses canonical ASCII JSON.  Content hashes
bind already-selected members; hashes are never used as selection entropy.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any


SCHEMA_ID = "waferqeq.experiment017.rectilinear-strict-pair-family"
SCHEMA_VERSION = 1
REGISTRY_ID = "experiment017-rectilinear-strict-pair-family-v1"
MEMBER_SCHEMA_ID = "waferqeq.experiment017.rectilinear-strict-pair-member"
MEMBER_SCHEMA_VERSION = 1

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
EXPECTED_CONFIRMATORY_CORE_COUNT = 36
EXPECTED_INDEPENDENT_CELL_COUNT = 1792

STRICT_FALSE_CLAIM_KEYS = (
    "production_candidate_generation_verified",
    "production_optimizer_behavior_verified",
    "runtime_local_plus_transit_merge_verified",
    "fabric_simulator_execution_verified",
    "chemistry_relevance_verified",
    "wse3_hardware_execution_verified",
)


def canonical_json_bytes(value: Any) -> bytes:
    """Return deterministic, whitespace-free, canonical ASCII JSON bytes."""

    text = json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    )
    encoded = text.encode("ascii")
    if json.loads(encoded.decode("ascii")) != value:
        raise ValueError("canonical JSON round trip changed the value")
    return encoded


def canonical_json_text(value: Any) -> str:
    """Return deterministic canonical ASCII JSON text."""

    return canonical_json_bytes(value).decode("ascii")


def sha256_hex(value: Any) -> str:
    """Hash a JSON-compatible value using canonical ASCII JSON bytes."""

    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def _require_exact_int(name: str, value: Any, *, minimum: int = 1) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an exact integer >= {minimum}")
    return value


def _require_exact_keys(
    name: str,
    value: Mapping[str, Any],
    expected: set[str],
) -> None:
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValueError(
            f"{name} keys mismatch: missing={missing!r}, extra={extra!r}"
        )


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


def _edge_set(vertices: Sequence[Sequence[int]]) -> set[tuple[tuple[int, int], tuple[int, int]]]:
    return {
        ((first[0], first[1]), (second[0], second[1]))
        for first, second in zip(vertices, vertices[1:])
    }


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


def _objective(
    *,
    a: int,
    b: int,
    c: int,
    payload_words: int,
    capacity_id: str,
    state: str,
) -> list[int]:
    total_edges = 2 * a + b + 2 * c
    epochs = a + b + c
    word_hops = payload_words * total_edges
    transit_words = payload_words * (total_edges - 2)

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
        raise ValueError(f"unknown capacity_id: {capacity_id!r}")

    return [
        epochs,
        launched_batches,
        maximum_link_batches,
        word_hops,
        transit_words,
    ]


def _expected_cells(a: int, b: int, c: int) -> list[dict[str, Any]]:
    cells: list[dict[str, Any]] = []
    for payload_words in PAYLOAD_WORD_DOMAIN:
        for capacity_id in CAPACITY_ORDER:
            capacity_words = payload_words if capacity_id == "p" else 2 * payload_words
            for state in STATE_ORDER:
                cells.append(
                    {
                        "cell_id": (
                            f"p{payload_words}-{capacity_id.lower()}-{state.lower()}"
                        ),
                        "payload_words": payload_words,
                        "capacity_id": capacity_id,
                        "max_batch_words": capacity_words,
                        "state": state,
                        "objective": _objective(
                            a=a,
                            b=b,
                            c=c,
                            payload_words=payload_words,
                            capacity_id=capacity_id,
                            state=state,
                        ),
                    }
                )
    return cells


def is_confirmatory_core_triple(a: int, b: int, c: int) -> bool:
    """Return the outcome-free arithmetic core-selection decision."""

    _require_exact_int("a", a)
    _require_exact_int("b", b)
    _require_exact_int("c", c)
    scale_sum = a + c
    if scale_sum not in {2, 4, 6}:
        return False
    maximum_b = MAX_TOTAL_ROLE_EDGE_INCIDENCES - 2 * scale_sum
    selected_b = {
        1,
        (maximum_b + 2) // 3,
        (2 * maximum_b + 2) // 3,
        maximum_b,
    }
    return b in selected_b


def build_member(a: int, b: int, c: int) -> dict[str, Any]:
    """Build one canonical family member without consulting outcomes."""

    a = _require_exact_int("a", a)
    b = _require_exact_int("b", b)
    c = _require_exact_int("c", c)
    total_edges = 2 * a + b + 2 * c
    if total_edges > MAX_TOTAL_ROLE_EDGE_INCIDENCES:
        raise ValueError(
            "2*a+b+2*c exceeds the registered role-edge-incidence bound"
        )

    role0_i = _yx_vertices(a, c)
    role0_a = _xy_vertices(a, c)
    role1_i = _yx_vertices(a + b, c)
    role1_a = _xy_vertices(a + b, c)
    square_member = a == b == c

    member = {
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
        "expected_abstract_cell_count": (
            len(PAYLOAD_WORD_DOMAIN) * len(CAPACITY_ORDER) * len(STATE_ORDER)
        ),
        "confirmatory_core_member": is_confirmatory_core_triple(a, b, c),
        "square_subfamily": {
            "is_member": square_member,
            "m": a if square_member else None,
            "relation": "a=b=c=m",
        },
        "parent_transform_policy": _parent_transform_policy(),
        "strict_false_claims": _strict_false_claims(),
    }
    verify_member(member)
    return member


def _verify_unit_path(
    *,
    name: str,
    record: Mapping[str, Any],
    expected_vertices: list[list[int]],
    expected_family_id: str,
    expected_mesh_width: int,
    expected_mesh_height: int,
) -> None:
    _require_exact_keys(
        name,
        record,
        {"family_id", "hop_count", "vertices", "directed_edges"},
    )
    if record.get("family_id") != expected_family_id:
        raise ValueError(f"{name} family_id mismatch")
    if record.get("vertices") != expected_vertices:
        raise ValueError(f"{name} vertices mismatch")
    if record.get("hop_count") != len(expected_vertices) - 1:
        raise ValueError(f"{name} hop_count mismatch")
    if record.get("directed_edges") != _directed_edges(expected_vertices):
        raise ValueError(f"{name} directed_edges mismatch")

    seen: set[tuple[int, int]] = set()
    for index, vertex in enumerate(expected_vertices):
        if (
            type(vertex) is not list
            or len(vertex) != 2
            or type(vertex[0]) is not int
            or type(vertex[1]) is not int
        ):
            raise ValueError(f"{name} vertex {index} is not an exact coordinate")
        x, y = vertex
        if not (0 <= x < expected_mesh_width and 0 <= y < expected_mesh_height):
            raise ValueError(f"{name} vertex {index} is outside the mesh")
        coordinate = (x, y)
        if coordinate in seen:
            raise ValueError(f"{name} is not simple")
        seen.add(coordinate)

    for first, second in zip(expected_vertices, expected_vertices[1:]):
        if abs(first[0] - second[0]) + abs(first[1] - second[1]) != 1:
            raise ValueError(f"{name} contains a non-unit edge")
        if second[0] > first[0] or second[1] > first[1]:
            raise ValueError(f"{name} is not monotone toward the consumer")


def verify_member(member: Mapping[str, Any]) -> None:
    """Fail closed if a member differs from its registered construction."""

    if not isinstance(member, Mapping):
        raise ValueError("member must be a mapping")
    _require_exact_keys(
        "member",
        member,
        {
            "schema",
            "schema_version",
            "member_id",
            "parameters",
            "order_key",
            "canonical_template_mesh",
            "path_active_bounding_box",
            "terminals",
            "paths",
            "derived",
            "directed_cross_role_overlap",
            "abstract_formula_contract",
            "expected_abstract_cells",
            "expected_abstract_cell_count",
            "confirmatory_core_member",
            "square_subfamily",
            "parent_transform_policy",
            "strict_false_claims",
        },
    )
    if member.get("schema") != MEMBER_SCHEMA_ID:
        raise ValueError("member schema mismatch")
    if type(member.get("schema_version")) is not int:
        raise ValueError("member schema_version must be an exact integer")
    if member["schema_version"] != MEMBER_SCHEMA_VERSION:
        raise ValueError("member schema_version mismatch")

    parameters = member.get("parameters")
    if not isinstance(parameters, Mapping):
        raise ValueError("member parameters must be a mapping")
    _require_exact_keys("member parameters", parameters, {"a", "b", "c"})
    a = _require_exact_int("parameters.a", parameters.get("a"))
    b = _require_exact_int("parameters.b", parameters.get("b"))
    c = _require_exact_int("parameters.c", parameters.get("c"))
    total_edges = 2 * a + b + 2 * c
    if total_edges > MAX_TOTAL_ROLE_EDGE_INCIDENCES:
        raise ValueError("member exceeds the registered role-edge-incidence bound")
    if member.get("member_id") != _member_id(a, b, c):
        raise ValueError("member_id mismatch")
    if member.get("order_key") != [a + c, a, c, b]:
        raise ValueError("order_key mismatch")

    template_mesh = member.get("canonical_template_mesh")
    expected_template_mesh = {
        "width": a + b + 1,
        "height": 2 * c + 1,
        "coordinate_lift": {
            "x_template_coordinates": [0, 1, 2],
            "x_lifted_coordinates": [0, a, a + b],
            "y_template_coordinates": [0, 1, 2],
            "y_lifted_coordinates": [0, c, 2 * c],
        },
        "upper_strip_policy": "frozen-template-padding",
    }
    if template_mesh != expected_template_mesh:
        raise ValueError("canonical_template_mesh mismatch")

    active_box = member.get("path_active_bounding_box")
    if active_box != {
        "origin": [0, 0],
        "width": a + b + 1,
        "height": c + 1,
        "maximum_active_coordinate": [a + b, c],
    }:
        raise ValueError("path_active_bounding_box mismatch")

    if member.get("terminals") != {
        "consumer": [0, 0],
        "role0_source": [a, c],
        "role1_source": [a + b, c],
        "sources_are_distinct": True,
        "consumer_is_common": True,
    }:
        raise ValueError("terminal contract mismatch")

    paths = member.get("paths")
    if not isinstance(paths, Mapping):
        raise ValueError("paths must be a mapping")
    _require_exact_keys("paths", paths, {"role0", "role1"})
    role0 = paths.get("role0")
    role1 = paths.get("role1")
    if not isinstance(role0, Mapping) or not isinstance(role1, Mapping):
        raise ValueError("role path records must be mappings")
    _require_exact_keys("paths.role0", role0, {"I", "A"})
    _require_exact_keys("paths.role1", role1, {"I", "A"})

    expected_paths = {
        "role0.I": (role0.get("I"), _yx_vertices(a, c), "pruned-yx"),
        "role0.A": (role0.get("A"), _xy_vertices(a, c), "pruned-xy"),
        "role1.I": (role1.get("I"), _yx_vertices(a + b, c), "pruned-yx"),
        "role1.A": (role1.get("A"), _xy_vertices(a + b, c), "pruned-xy"),
    }
    for name, (record, vertices, family_id) in expected_paths.items():
        if not isinstance(record, Mapping):
            raise ValueError(f"{name} record must be a mapping")
        _verify_unit_path(
            name=name,
            record=record,
            expected_vertices=vertices,
            expected_family_id=family_id,
            expected_mesh_width=a + b + 1,
            expected_mesh_height=2 * c + 1,
        )

    role0_i = _yx_vertices(a, c)
    role0_a = _xy_vertices(a, c)
    role1_i = _yx_vertices(a + b, c)
    role1_a = _xy_vertices(a + b, c)
    computed_overlap = [
        len(_edge_set(role0_i) & _edge_set(role1_i)),
        len(_edge_set(role0_a) & _edge_set(role1_i)),
        len(_edge_set(role0_i) & _edge_set(role1_a)),
        len(_edge_set(role0_a) & _edge_set(role1_a)),
    ]
    if computed_overlap != [a, 0, 0, a + c]:
        raise ValueError("computed overlap does not satisfy the family theorem")
    if member.get("directed_cross_role_overlap") != {
        "state_order": list(STATE_ORDER),
        "counts": computed_overlap,
        "formula": ["a", "0", "0", "a+c"],
    }:
        raise ValueError("directed_cross_role_overlap mismatch")

    expected_derived = {
        "D_total_role_edge_incidences": total_edges,
        "R_longest_route_epochs": a + b + c,
        "role0_hops": a + c,
        "role1_hops": a + b + c,
        "transit_vertex_occurrences_per_word": total_edges - 2,
        "unilateral_batch_penalty_at_2p": a,
        "coordinated_batch_gain_at_2p": c,
    }
    if member.get("derived") != expected_derived:
        raise ValueError("derived quantities mismatch")

    expected_formula_contract = {
        "objective_order": list(OBJECTIVE_ORDER),
        "payload_word_hops": "p*D",
        "transit_resident_words": "p*(D-2)",
        "occupied_epochs": "R",
        "capacity_p": {
            "launched_batches": {"II": "D", "AI": "D", "IA": "D", "AA": "D"},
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
    }
    if member.get("abstract_formula_contract") != expected_formula_contract:
        raise ValueError("abstract_formula_contract mismatch")

    expected_cells = _expected_cells(a, b, c)
    if member.get("expected_abstract_cells") != expected_cells:
        raise ValueError("expected_abstract_cells mismatch")
    if member.get("expected_abstract_cell_count") != len(expected_cells):
        raise ValueError("expected_abstract_cell_count mismatch")
    if len({cell["cell_id"] for cell in expected_cells}) != len(expected_cells):
        raise ValueError("duplicate expected cell IDs")

    if member.get("confirmatory_core_member") is not is_confirmatory_core_triple(
        a, b, c
    ):
        raise ValueError("confirmatory_core_member mismatch")
    square_member = a == b == c
    if member.get("square_subfamily") != {
        "is_member": square_member,
        "m": a if square_member else None,
        "relation": "a=b=c=m",
    }:
        raise ValueError("square_subfamily mismatch")
    if member.get("parent_transform_policy") != _parent_transform_policy():
        raise ValueError("parent_transform_policy mismatch")

    claims = member.get("strict_false_claims")
    if not isinstance(claims, Mapping) or set(claims) != set(
        STRICT_FALSE_CLAIM_KEYS
    ):
        raise ValueError("strict_false_claims keys mismatch")
    if any(type(claims[key]) is not bool or claims[key] is not False for key in claims):
        raise ValueError("all strict false claims must be exact false booleans")

    canonical_json_bytes(dict(member))


def _eligible_triples() -> list[tuple[int, int, int]]:
    triples: list[tuple[int, int, int]] = []
    for a in range(1, MAX_TOTAL_ROLE_EDGE_INCIDENCES + 1):
        for c in range(1, MAX_TOTAL_ROLE_EDGE_INCIDENCES + 1):
            for b in range(1, MAX_TOTAL_ROLE_EDGE_INCIDENCES + 1):
                if 2 * a + b + 2 * c <= MAX_TOTAL_ROLE_EDGE_INCIDENCES:
                    triples.append((a, b, c))
    triples.sort(key=lambda triple: (triple[0] + triple[2], triple[0], triple[2], triple[1]))
    return triples


def build_registry() -> dict[str, Any]:
    """Build the exhaustive deterministic registry and its confirmatory core."""

    members = [build_member(a, b, c) for a, b, c in _eligible_triples()]
    member_hashes = [
        {"member_id": member["member_id"], "sha256": sha256_hex(member)}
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

    registry = {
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
    verify_registry(registry)
    return registry


def verify_registry(registry: Mapping[str, Any]) -> None:
    """Fail closed unless the registry is exhaustive and internally exact."""

    if not isinstance(registry, Mapping):
        raise ValueError("registry must be a mapping")
    _require_exact_keys(
        "registry",
        registry,
        {
            "schema",
            "schema_version",
            "registry_id",
            "document_status",
            "member_order",
            "eligibility",
            "exact_domains",
            "canonical_template_contract",
            "members",
            "member_count",
            "member_hash_algorithm",
            "member_hashes",
            "confirmatory_core",
            "expected_abstract_cells",
            "square_subfamily",
            "parent_transform_policy",
            "strict_false_claims",
            "hash_firewall",
        },
    )
    if registry.get("schema") != SCHEMA_ID:
        raise ValueError("registry schema mismatch")
    if type(registry.get("schema_version")) is not int:
        raise ValueError("registry schema_version must be an exact integer")
    if registry["schema_version"] != SCHEMA_VERSION:
        raise ValueError("registry schema_version mismatch")
    if registry.get("registry_id") != REGISTRY_ID:
        raise ValueError("registry_id mismatch")
    if registry.get("document_status") != "outcome-free-structural-contract":
        raise ValueError("document_status mismatch")
    if registry.get("member_order") != ["a+c", "a", "c", "b"]:
        raise ValueError("member_order mismatch")

    expected_triples = _eligible_triples()
    if len(expected_triples) != EXPECTED_MEMBER_COUNT:
        raise ValueError("internal eligible-triple count is not 112")
    members = registry.get("members")
    if type(members) is not list:
        raise ValueError("members must be a list")
    if len(members) != EXPECTED_MEMBER_COUNT:
        raise ValueError("member count is not 112")
    if registry.get("member_count") != EXPECTED_MEMBER_COUNT:
        raise ValueError("registered member_count is not 112")

    observed_triples: list[tuple[int, int, int]] = []
    observed_ids: list[str] = []
    for member in members:
        if not isinstance(member, Mapping):
            raise ValueError("every member must be a mapping")
        verify_member(member)
        parameters = member["parameters"]
        observed_triples.append(
            (parameters["a"], parameters["b"], parameters["c"])
        )
        observed_ids.append(member["member_id"])
    if observed_triples != expected_triples:
        raise ValueError("members are not exhaustive in registered order")
    if len(set(observed_ids)) != len(observed_ids):
        raise ValueError("duplicate member IDs")

    expected_member_hashes = [
        {"member_id": member["member_id"], "sha256": sha256_hex(member)}
        for member in members
    ]
    if registry.get("member_hash_algorithm") != (
        "sha256-canonical-ascii-json-v1"
    ):
        raise ValueError("member_hash_algorithm mismatch")
    if registry.get("member_hashes") != expected_member_hashes:
        raise ValueError("member hashes mismatch")
    if len({record["sha256"] for record in expected_member_hashes}) != len(
        expected_member_hashes
    ):
        raise ValueError("member hash collision")

    expected_core_ids = [
        member["member_id"]
        for member in members
        if is_confirmatory_core_triple(
            member["parameters"]["a"],
            member["parameters"]["b"],
            member["parameters"]["c"],
        )
    ]
    if len(expected_core_ids) != EXPECTED_CONFIRMATORY_CORE_COUNT:
        raise ValueError("internal confirmatory core count is not 36")
    hash_by_id = {
        record["member_id"]: record["sha256"]
        for record in expected_member_hashes
    }
    expected_core_hashes = [
        {"member_id": member_id, "sha256": hash_by_id[member_id]}
        for member_id in expected_core_ids
    ]
    expected_core = {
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
        "member_count": EXPECTED_CONFIRMATORY_CORE_COUNT,
        "member_ids": expected_core_ids,
        "member_hashes": expected_core_hashes,
    }
    if registry.get("confirmatory_core") != expected_core:
        raise ValueError("confirmatory_core mismatch")

    expected_cells = {
        "member_count": EXPECTED_MEMBER_COUNT,
        "payload_count": len(PAYLOAD_WORD_DOMAIN),
        "capacity_count": len(CAPACITY_ORDER),
        "state_count": len(STATE_ORDER),
        "independent_cell_count": EXPECTED_INDEPENDENT_CELL_COUNT,
        "statistical_independence_claimed": False,
    }
    if registry.get("expected_abstract_cells") != expected_cells:
        raise ValueError("expected_abstract_cells registry summary mismatch")
    actual_cell_count = sum(
        member["expected_abstract_cell_count"] for member in members
    )
    if actual_cell_count != EXPECTED_INDEPENDENT_CELL_COUNT:
        raise ValueError("member cells do not total 1792")

    expected_square_ids = [
        _member_id(m, m, m) for m in (1, 2, 3)
    ]
    if registry.get("square_subfamily") != {
        "relation": "a=b=c=m",
        "m_domain_under_edge_bound": [1, 2, 3],
        "canonical_mesh_side": "2*m+1",
        "member_ids": expected_square_ids,
    }:
        raise ValueError("square_subfamily registry mismatch")

    if registry.get("parent_transform_policy") != _parent_transform_policy():
        raise ValueError("registry parent_transform_policy mismatch")
    claims = registry.get("strict_false_claims")
    if not isinstance(claims, Mapping) or set(claims) != set(
        STRICT_FALSE_CLAIM_KEYS
    ):
        raise ValueError("registry strict_false_claims keys mismatch")
    if any(type(claims[key]) is not bool or claims[key] is not False for key in claims):
        raise ValueError("registry claims must be exact false booleans")

    if registry.get("hash_firewall") != {
        "hashes_bind_integrity_only": True,
        "hashes_used_for_selection": False,
        "hashes_used_for_ordering": False,
        "hashes_used_for_arm_assignment": False,
        "hashes_used_for_tie_breaking": False,
    }:
        raise ValueError("hash_firewall mismatch")

    canonical_json_bytes(dict(registry))


# Compatibility-friendly explicit names for callers and future validators.
build_rectilinear_strict_pair_member = build_member
verify_rectilinear_strict_pair_member = verify_member
build_rectilinear_strict_pair_family_registry = build_registry
verify_rectilinear_strict_pair_family_registry = verify_registry


REGISTRY = build_registry()
REGISTRY_SHA256 = sha256_hex(REGISTRY)
MEMBERS = tuple(REGISTRY["members"])
MEMBER_HASHES = tuple(REGISTRY["member_hashes"])
CONFIRMATORY_CORE_IDS = tuple(REGISTRY["confirmatory_core"]["member_ids"])
CONFIRMATORY_CORE_HASHES = tuple(
    REGISTRY["confirmatory_core"]["member_hashes"]
)

