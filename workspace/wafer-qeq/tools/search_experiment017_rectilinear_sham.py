#!/usr/bin/env python3
"""Outcome-free geometry search for an Experiment 017 matched sham.

The search uses only the registered finite geometry and path bytes.  It does
not import the optimizer, inspect optimizer outcomes, compile CSL, execute
Fabric Simulator, or establish a runtime, chemistry, or WSE-3 claim.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import importlib.util
from itertools import combinations
import json
from pathlib import Path
import sys
import time
from types import ModuleType
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "rectilinear_strict_pair_family_contract_v1.py"
)
SCHEMA_ID = "waferqeq.experiment017.rectilinear-sham-geometry-search"
SCHEMA_VERSION = 1
SEARCH_ID = "experiment017-rectilinear-sham-geometry-search-v1"
STATE_ORDER = ("II", "AI", "IA", "AA")
SOURCE_PATHS = (
    Path("experiments/017_a2_critical_pair_development/")
    / "rectilinear_strict_pair_family_contract_v1.py",
    Path("tools/search_experiment017_rectilinear_sham.py"),
)


def canonical_json_bytes(value: Any) -> bytes:
    encoded = json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
    if json.loads(encoded.decode("ascii")) != value:
        raise ValueError("canonical JSON round trip changed the value")
    return encoded


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_contract() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "experiment017_rectilinear_sham_contract_v1",
        CONTRACT_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load contract from {CONTRACT_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CONTRACT = _load_contract()

Coordinate = tuple[int, int]
DirectedEdge = tuple[Coordinate, Coordinate]


@dataclass(frozen=True, slots=True)
class MonotonePath:
    word: str
    vertices: tuple[Coordinate, ...]
    edges: frozenset[DirectedEdge]
    turn_count: int


def _path_from_word(
    source: Coordinate,
    word: str,
    *,
    target: Coordinate = (0, 0),
) -> MonotonePath:
    x, y = source
    vertices = [(x, y)]
    for symbol in word:
        if symbol == "W":
            x -= 1
        elif symbol == "N":
            y -= 1
        elif symbol == "E":
            x += 1
        elif symbol == "S":
            y += 1
        else:
            raise ValueError(f"unknown path symbol: {symbol!r}")
        vertices.append((x, y))
    if vertices[-1] != target:
        raise ValueError(
            f"path {word!r} ends at {vertices[-1]}, not {target}"
        )
    edges = frozenset(zip(vertices[:-1], vertices[1:], strict=True))
    if len(edges) != len(word):
        raise ValueError("path repeats a directed edge")
    turns = sum(
        word[index] != word[index - 1]
        for index in range(1, len(word))
    )
    return MonotonePath(
        word=word,
        vertices=tuple(vertices),
        edges=edges,
        turn_count=turns,
    )


def _monotone_paths(source: Coordinate) -> tuple[MonotonePath, ...]:
    x_steps, y_steps = source
    if x_steps < 0 or y_steps < 0:
        raise ValueError("fixed-endpoint search requires nonnegative source")
    length = x_steps + y_steps
    paths = []
    for north_positions_tuple in combinations(range(length), y_steps):
        north_positions = set(north_positions_tuple)
        word = "".join(
            "N" if index in north_positions else "W"
            for index in range(length)
        )
        paths.append(_path_from_word(source, word))
    return tuple(paths)


def _monotone_paths_between(
    source: Coordinate,
    target: Coordinate,
) -> tuple[MonotonePath, ...]:
    delta_x = target[0] - source[0]
    delta_y = target[1] - source[1]
    x_symbol = "E" if delta_x > 0 else "W"
    y_symbol = "S" if delta_y > 0 else "N"
    x_steps = abs(delta_x)
    y_steps = abs(delta_y)
    length = x_steps + y_steps
    paths = []
    for x_positions_tuple in combinations(range(length), x_steps):
        x_positions = set(x_positions_tuple)
        word = "".join(
            x_symbol if index in x_positions else y_symbol
            for index in range(length)
        )
        paths.append(
            _path_from_word(source, word, target=target)
        )
    return tuple(paths)


def _overlap(first: MonotonePath, second: MonotonePath) -> int:
    return len(first.edges & second.edges)


def _path_record(path: MonotonePath) -> dict[str, Any]:
    return {
        "step_word": path.word,
        "hop_count": len(path.word),
        "turn_count": path.turn_count,
        "vertices": [list(vertex) for vertex in path.vertices],
        "directed_edges": [
            [list(source), list(target)]
            for source, target in sorted(path.edges)
        ],
    }


def _parameters(member: Mapping[str, Any]) -> tuple[int, int, int]:
    parameters = member["parameters"]
    return parameters["a"], parameters["b"], parameters["c"]


def _fixed_paths(
    a: int,
    b: int,
    c: int,
) -> dict[str, MonotonePath]:
    role0_source = (a, c)
    role1_source = (a + b, c)
    return {
        "I0": _path_from_word(
            role0_source,
            "N" * c + "W" * a,
        ),
        "I1": _path_from_word(
            role1_source,
            "N" * c + "W" * (a + b),
        ),
        "main_A0": _path_from_word(
            role0_source,
            "W" * a + "N" * c,
        ),
        "main_A1": _path_from_word(
            role1_source,
            "W" * (a + b) + "N" * c,
        ),
    }


def _overlap_signature(
    role0_i: MonotonePath,
    role1_i: MonotonePath,
    role0_a: MonotonePath,
    role1_a: MonotonePath,
) -> tuple[int, int, int, int]:
    return (
        _overlap(role0_i, role1_i),
        _overlap(role0_a, role1_i),
        _overlap(role0_i, role1_a),
        _overlap(role0_a, role1_a),
    )


def _role0_source_is_role1_transit(
    role1_path: MonotonePath,
    role0_source: Coordinate,
) -> bool:
    return role0_source in role1_path.vertices[1:-1]


def _source_local_plus_transit_edge(
    role0_path: MonotonePath,
    role1_path: MonotonePath,
    role0_source: Coordinate,
) -> bool:
    if not _role0_source_is_role1_transit(
        role1_path,
        role0_source,
    ):
        return False
    role1_index = role1_path.vertices.index(role0_source)
    role1_edge = (
        role0_source,
        role1_path.vertices[role1_index + 1],
    )
    return role0_path.vertices[:2] == role1_edge


def _word_key(word: str) -> tuple[int, ...]:
    order = {"N": 0, "W": 1}
    return tuple(order[symbol] for symbol in word)


def _canonical_score(
    role0_a: MonotonePath,
    role1_a: MonotonePath,
    *,
    a: int,
    b: int,
    c: int,
) -> tuple[Any, ...]:
    role0_source = (a, c)
    local_merge = _source_local_plus_transit_edge(
        role0_a,
        role1_a,
        role0_source,
    )
    terminal_as_transit = _role0_source_is_role1_transit(
        role1_a,
        role0_source,
    )
    pruned_xy_matches = (
        int(role0_a.word == "W" * a + "N" * c)
        + int(role1_a.word == "W" * (a + b) + "N" * c)
    )
    return (
        not local_merge,
        not terminal_as_transit,
        -pruned_xy_matches,
        role0_a.turn_count + role1_a.turn_count,
        _word_key(role0_a.word),
        _word_key(role1_a.word),
    )


def _closed_form_sham(
    a: int,
    b: int,
    c: int,
) -> tuple[MonotonePath, MonotonePath, int, int]:
    if c < 2:
        raise ValueError("closed-form fixed-endpoint sham requires c>=2")
    if a == 1:
        initial_shared_west_edges = 0
    else:
        initial_shared_west_edges = max(1, a - c + 1)
    final_shared_vertical_edges = a - initial_shared_west_edges
    if not (
        0 <= initial_shared_west_edges <= a - 1
        and 1 <= final_shared_vertical_edges <= c - 1
    ):
        raise ValueError("closed-form shared-edge split is out of range")
    role0_word = (
        "W" * initial_shared_west_edges
        + "N" * (c - final_shared_vertical_edges)
        + "W" * final_shared_vertical_edges
        + "N" * final_shared_vertical_edges
    )
    role1_word = "W" * (a + b) + "N" * c
    return (
        _path_from_word((a, c), role0_word),
        _path_from_word((a + b, c), role1_word),
        initial_shared_west_edges,
        final_shared_vertical_edges,
    )


def _enumerate_fixed_endpoint_solutions(
    a: int,
    b: int,
    c: int,
) -> tuple[
    tuple[tuple[MonotonePath, MonotonePath], ...],
    tuple[MonotonePath, ...],
    tuple[MonotonePath, ...],
]:
    fixed = _fixed_paths(a, b, c)
    role0_pool = tuple(
        path
        for path in _monotone_paths((a, c))
        if _overlap(path, fixed["I1"]) == 0
    )
    role1_pool = tuple(
        path
        for path in _monotone_paths((a + b, c))
        if _overlap(fixed["I0"], path) == 0
    )
    solutions = tuple(
        (role0_path, role1_path)
        for role0_path in role0_pool
        for role1_path in role1_pool
        if _overlap(role0_path, role1_path) == a
    )
    return solutions, role0_pool, role1_pool


def _grid_degree(
    coordinate: Coordinate,
    *,
    width: int,
    height: int,
) -> int:
    x, y = coordinate
    return (
        int(x > 0)
        + int(x < width - 1)
        + int(y > 0)
        + int(y < height - 1)
    )


def _boundary_edge_count(
    path: MonotonePath,
    *,
    width: int,
    height: int,
) -> int:
    def boundary(edge: DirectedEdge) -> bool:
        first, second = edge
        return (
            first[0] == second[0] == 0
            or first[0] == second[0] == width - 1
            or first[1] == second[1] == 0
            or first[1] == second[1] == height - 1
        )

    return sum(boundary(edge) for edge in path.edges)


def _direction_counts(path: MonotonePath) -> dict[str, int]:
    return dict(sorted(Counter(path.word).items()))


def _state_paths(
    role0_i: MonotonePath,
    role1_i: MonotonePath,
    role0_a: MonotonePath,
    role1_a: MonotonePath,
) -> dict[str, tuple[MonotonePath, MonotonePath]]:
    return {
        state: (
            role0_a if state[0] == "A" else role0_i,
            role1_a if state[1] == "A" else role1_i,
        )
        for state in STATE_ORDER
    }


def _terminal_as_transit_by_state(
    states: Mapping[str, tuple[MonotonePath, MonotonePath]],
    *,
    role0_source: Coordinate,
    role1_source: Coordinate,
) -> dict[str, list[str]]:
    result = {}
    for state, (role0_path, role1_path) in states.items():
        labels = []
        if role0_source in role1_path.vertices[1:-1]:
            labels.append("role0-source-in-role1-path")
        if role1_source in role0_path.vertices[1:-1]:
            labels.append("role1-source-in-role0-path")
        result[state] = labels
    return result


def _local_plus_transit_by_state(
    states: Mapping[str, tuple[MonotonePath, MonotonePath]],
    *,
    role0_source: Coordinate,
    role1_source: Coordinate,
) -> dict[str, list[str]]:
    result = {}
    for state, (role0_path, role1_path) in states.items():
        labels = []
        if _source_local_plus_transit_edge(
            role0_path,
            role1_path,
            role0_source,
        ):
            labels.append("role0-source-shared-outgoing-edge")
        if _source_local_plus_transit_edge(
            role1_path,
            role0_path,
            role1_source,
        ):
            labels.append("role1-source-shared-outgoing-edge")
        result[state] = labels
    return result


def _nuisance_ledger(
    a: int,
    b: int,
    c: int,
    fixed: Mapping[str, MonotonePath],
    role0_sham: MonotonePath,
    role1_sham: MonotonePath,
) -> dict[str, Any]:
    width = a + b + 1
    height = 2 * c + 1
    role0_source = (a, c)
    role1_source = (a + b, c)
    consumer = (0, 0)
    main_states = _state_paths(
        fixed["I0"],
        fixed["I1"],
        fixed["main_A0"],
        fixed["main_A1"],
    )
    sham_states = _state_paths(
        fixed["I0"],
        fixed["I1"],
        role0_sham,
        role1_sham,
    )

    def union_sizes(
        states: Mapping[str, tuple[MonotonePath, MonotonePath]],
    ) -> dict[str, int]:
        return {
            state: len(role0.edges | role1.edges)
            for state, (role0, role1) in states.items()
        }

    def boundary_counts(
        paths: Mapping[str, MonotonePath],
    ) -> dict[str, int]:
        return {
            name: _boundary_edge_count(
                path,
                width=width,
                height=height,
            )
            for name, path in paths.items()
        }

    main_paths = {
        "I0": fixed["I0"],
        "I1": fixed["I1"],
        "A0": fixed["main_A0"],
        "A1": fixed["main_A1"],
    }
    sham_paths = {
        "I0": fixed["I0"],
        "I1": fixed["I1"],
        "A0": role0_sham,
        "A1": role1_sham,
    }
    total_edges = 2 * a + b + 2 * c
    longest_route = a + b + c
    main_terminal_transit = _terminal_as_transit_by_state(
        main_states,
        role0_source=role0_source,
        role1_source=role1_source,
    )
    sham_terminal_transit = _terminal_as_transit_by_state(
        sham_states,
        role0_source=role0_source,
        role1_source=role1_source,
    )
    main_local_transit = _local_plus_transit_by_state(
        main_states,
        role0_source=role0_source,
        role1_source=role1_source,
    )
    sham_local_transit = _local_plus_transit_by_state(
        sham_states,
        role0_source=role0_source,
        role1_source=role1_source,
    )
    return {
        "preserved": {
            "canonical_mesh_dimensions": {
                "main": [width, height],
                "sham": [width, height],
                "equal": True,
            },
            "endpoints": {
                "main": {
                    "consumer": list(consumer),
                    "role0_source": list(role0_source),
                    "role1_source": list(role1_source),
                },
                "sham": {
                    "consumer": list(consumer),
                    "role0_source": list(role0_source),
                    "role1_source": list(role1_source),
                },
                "equal": True,
            },
            "source_source_manhattan_distance": {
                "main": b,
                "sham": b,
                "equal": True,
            },
            "endpoint_grid_degrees": {
                "main": {
                    "consumer": _grid_degree(
                        consumer,
                        width=width,
                        height=height,
                    ),
                    "role0_source": _grid_degree(
                        role0_source,
                        width=width,
                        height=height,
                    ),
                    "role1_source": _grid_degree(
                        role1_source,
                        width=width,
                        height=height,
                    ),
                },
                "sham": {
                    "consumer": _grid_degree(
                        consumer,
                        width=width,
                        height=height,
                    ),
                    "role0_source": _grid_degree(
                        role0_source,
                        width=width,
                        height=height,
                    ),
                    "role1_source": _grid_degree(
                        role1_source,
                        width=width,
                        height=height,
                    ),
                },
                "equal": True,
            },
            "role_hop_counts": {
                "main": {
                    name: len(path.word)
                    for name, path in main_paths.items()
                },
                "sham": {
                    name: len(path.word)
                    for name, path in sham_paths.items()
                },
                "equal": all(
                    len(main_paths[name].word)
                    == len(sham_paths[name].word)
                    for name in main_paths
                ),
            },
            "role_direction_counts": {
                "main": {
                    name: _direction_counts(path)
                    for name, path in main_paths.items()
                },
                "sham": {
                    name: _direction_counts(path)
                    for name, path in sham_paths.items()
                },
                "equal": all(
                    _direction_counts(main_paths[name])
                    == _direction_counts(sham_paths[name])
                    for name in main_paths
                ),
            },
            "D_total_role_edge_incidences": {
                "main": total_edges,
                "sham": total_edges,
                "equal": True,
            },
            "R_longest_route_epochs": {
                "main": longest_route,
                "sham": longest_route,
                "equal": True,
            },
            "H_payload_word_hop_coefficient": {
                "main": total_edges,
                "sham": total_edges,
                "formula": "H=p*D",
                "equal": True,
            },
            "T_transit_resident_word_coefficient": {
                "main": total_edges - 2,
                "sham": total_edges - 2,
                "formula": "T=p*(D-2)",
                "equal": True,
            },
            "terminal_as_transit_by_state": {
                "main": main_terminal_transit,
                "sham": sham_terminal_transit,
                "equal": main_terminal_transit == sham_terminal_transit,
            },
        },
        "mechanism_and_residual_differences": {
            "directed_overlap_signature": {
                "main": list(
                    _overlap_signature(
                        fixed["I0"],
                        fixed["I1"],
                        fixed["main_A0"],
                        fixed["main_A1"],
                    )
                ),
                "sham": list(
                    _overlap_signature(
                        fixed["I0"],
                        fixed["I1"],
                        role0_sham,
                        role1_sham,
                    )
                ),
                "equal": False,
                "intended_control_difference": True,
            },
            "state_union_edge_counts": {
                "main": union_sizes(main_states),
                "sham": union_sizes(sham_states),
                "equal": union_sizes(main_states) == union_sizes(
                    sham_states
                ),
                "difference_is_implied_by_overlap_change": True,
            },
            "path_turn_counts": {
                "main": {
                    name: path.turn_count
                    for name, path in main_paths.items()
                },
                "sham": {
                    name: path.turn_count
                    for name, path in sham_paths.items()
                },
                "equal": all(
                    main_paths[name].turn_count
                    == sham_paths[name].turn_count
                    for name in main_paths
                ),
            },
            "canonical_mesh_boundary_edge_counts": {
                "main": boundary_counts(main_paths),
                "sham": boundary_counts(sham_paths),
                "equal": boundary_counts(main_paths)
                == boundary_counts(sham_paths),
            },
            "source_local_plus_transit_shared_edge_by_state": {
                "main": main_local_transit,
                "sham": sham_local_transit,
                "equal": main_local_transit == sham_local_transit,
                "a_equals_1_forces_mismatch": a == 1,
            },
        },
    }


def _relocated_c1_sensitivity(
    a: int,
    b: int,
) -> dict[str, Any]:
    width = a + b + 1
    height = 3
    consumer = (0, 0)
    role0_source = (a, 1)
    role1_source = (a + b - 1, 2)
    base = {
        "same_canonical_mesh_dimensions": True,
        "canonical_mesh_dimensions": [width, height],
        "consumer": list(consumer),
        "role0_source": list(role0_source),
        "relocated_role1_source": list(role1_source),
        "source_source_manhattan_distance": b,
        "endpoint_grid_degrees": {
            "consumer": _grid_degree(
                consumer,
                width=width,
                height=height,
            ),
            "role0_source": _grid_degree(
                role0_source,
                width=width,
                height=height,
            ),
            "role1_source": _grid_degree(
                role1_source,
                width=width,
                height=height,
            ),
        },
        "selected_as_genuine_matched_sham": False,
    }
    if a == b == 1:
        return {
            **base,
            "status": "infeasible-even-with-any-same-mesh-shortest-endpoints",
            "reason": (
                "exhaustive 3x3 endpoint and shortest-path search has zero "
                "solutions"
            ),
            "role1_direction_counts_match_main": False,
        }
    if a == 1:
        words = {
            "I0": "W" + "N",
            "I1": "W" * b + "N" * 2,
            "A0": "N" + "W",
            "A1": "N" * 2 + "W" * b,
        }
    else:
        words = {
            "I0": "W" * a + "N",
            "I1": "W" * b + "N" + "W" * (a - 1) + "N",
            "A0": "W" + "N" + "W" * (a - 1),
            "A1": "W" * b + "N" * 2 + "W" * (a - 1),
        }
    paths = {
        name: _path_from_word(
            role0_source if name.endswith("0") else role1_source,
            word,
        )
        for name, word in words.items()
    }
    signature = _overlap_signature(
        paths["I0"],
        paths["I1"],
        paths["A0"],
        paths["A1"],
    )
    if signature != (a, 0, 0, a):
        raise ValueError("relocated c=1 sensitivity construction failed")
    return {
        **base,
        "status": "structurally-feasible-but-direction-mismatched",
        "paths": {
            name: _path_record(path)
            for name, path in paths.items()
        },
        "directed_overlap_signature": list(signature),
        "role_hop_counts_match_main": True,
        "role1_direction_counts": {
            "main": {"N": 1, "W": a + b},
            "relocated": {"N": 2, "W": a + b - 1},
        },
        "role1_direction_counts_match_main": False,
        "rejection_reason": (
            "recovering c=1 changes the role1 directional nuisance vector"
        ),
    }


def _smallest_same_mesh_solution_count() -> tuple[int, int]:
    width = height = 3
    vertices = tuple(
        (x, y)
        for y in range(height)
        for x in range(width)
    )
    endpoint_triples = 0
    solution_count = 0
    for consumer in vertices:
        for role0_source in vertices:
            if (
                role0_source == consumer
                or _manhattan(role0_source, consumer) != 2
            ):
                continue
            for role1_source in vertices:
                if (
                    role1_source in {consumer, role0_source}
                    or _manhattan(role1_source, consumer) != 3
                    or _manhattan(role0_source, role1_source) != 1
                ):
                    continue
                endpoint_triples += 1
                role0_paths = _monotone_paths_between(
                    role0_source,
                    consumer,
                )
                role1_paths = _monotone_paths_between(
                    role1_source,
                    consumer,
                )
                pairs = tuple(
                    (role0_path, role1_path)
                    for role0_path in role0_paths
                    for role1_path in role1_paths
                    if _overlap(role0_path, role1_path) == 1
                )
                solution_count += sum(
                    _overlap(role0_i, role1_a) == 0
                    and _overlap(role0_a, role1_i) == 0
                    for role0_i, role1_i in pairs
                    for role0_a, role1_a in pairs
                )
    return endpoint_triples, solution_count


def _manhattan(first: Coordinate, second: Coordinate) -> int:
    return abs(first[0] - second[0]) + abs(first[1] - second[1])


def _member_record(member: Mapping[str, Any]) -> dict[str, Any]:
    a, b, c = _parameters(member)
    fixed = _fixed_paths(a, b, c)
    solutions, role0_pool, role1_pool = (
        _enumerate_fixed_endpoint_solutions(a, b, c)
    )
    identity = {
        "member_id": member["member_id"],
        "parameters": {"a": a, "b": b, "c": c},
        "confirmatory_core_member": member[
            "confirmatory_core_member"
        ],
    }
    if c == 1:
        if solutions:
            raise ValueError("c=1 unexpectedly has a fixed-endpoint solution")
        if len(role0_pool) != 1 or len(role1_pool) != 1:
            raise ValueError("c=1 mixed-zero pools are not uniquely forced")
        forced_overlap = _overlap(role0_pool[0], role1_pool[0])
        if (
            role0_pool[0].word != "W" * a + "N"
            or role1_pool[0].word != "W" * (a + b) + "N"
            or forced_overlap != a + 1
        ):
            raise ValueError("c=1 impossibility witness changed")
        return {
            **identity,
            "fixed_endpoint_status": "infeasible",
            "fixed_endpoint_solution_count": 0,
            "mixed_zero_role0_path_count": 1,
            "mixed_zero_role1_path_count": 1,
            "impossibility": {
                "condition": "c=1",
                "forced_role0_alternative_step_word": (
                    role0_pool[0].word
                ),
                "forced_role1_alternative_step_word": (
                    role1_pool[0].word
                ),
                "forced_AA_overlap": forced_overlap,
                "target_AA_overlap": a,
                "reason": (
                    "mixed-zero forbids bottom-row west edges; with c=1 "
                    "both shortest alternatives are forced to use every "
                    "west edge on y=1 and the final vertical edge"
                ),
            },
            "same_mesh_relocated_endpoint_sensitivity": (
                _relocated_c1_sensitivity(a, b)
            ),
        }

    if not solutions:
        raise ValueError("c>=2 unexpectedly lacks a fixed-endpoint solution")
    selected = min(
        solutions,
        key=lambda pair: _canonical_score(
            pair[0],
            pair[1],
            a=a,
            b=b,
            c=c,
        ),
    )
    closed_role0, closed_role1, shared_west, shared_vertical = (
        _closed_form_sham(a, b, c)
    )
    if selected != (closed_role0, closed_role1):
        raise ValueError("enumerator and closed-form canonical sham differ")
    signature = _overlap_signature(
        fixed["I0"],
        fixed["I1"],
        selected[0],
        selected[1],
    )
    if signature != (a, 0, 0, a):
        raise ValueError("selected sham overlap signature changed")
    ledger = _nuisance_ledger(
        a,
        b,
        c,
        fixed,
        selected[0],
        selected[1],
    )
    preserved = ledger["preserved"]
    if not all(
        preserved[name]["equal"]
        for name in (
            "canonical_mesh_dimensions",
            "endpoints",
            "source_source_manhattan_distance",
            "endpoint_grid_degrees",
            "role_hop_counts",
            "role_direction_counts",
            "D_total_role_edge_incidences",
            "R_longest_route_epochs",
            "H_payload_word_hop_coefficient",
            "T_transit_resident_word_coefficient",
            "terminal_as_transit_by_state",
        )
    ):
        raise ValueError("required sham nuisance equality changed")
    return {
        **identity,
        "fixed_endpoint_status": "feasible",
        "fixed_endpoint_solution_count": len(solutions),
        "mixed_zero_role0_path_count": len(role0_pool),
        "mixed_zero_role1_path_count": len(role1_pool),
        "selection": {
            "selection_uses_optimizer_outcomes": False,
            "selection_rule": (
                "prefer-source-local-plus-transit-edge-then-"
                "terminal-as-transit-then-pruned-xy-shape-count-then-"
                "minimum-turn-count-then-N-before-W-step-bytes-v1"
            ),
            "initial_shared_west_edges": shared_west,
            "final_shared_vertical_edges": shared_vertical,
            "closed_form": {
                "r": shared_west,
                "k": shared_vertical,
                "constraint": "r+k=a",
                "role0_A": "W^r N^(c-k) W^k N^k",
                "role1_A": "W^(a+b) N^c",
            },
        },
        "paths": {
            "I0": _path_record(fixed["I0"]),
            "I1": _path_record(fixed["I1"]),
            "A0": _path_record(selected[0]),
            "A1": _path_record(selected[1]),
        },
        "directed_overlap_signature": list(signature),
        "nuisance_ledger": ledger,
        "semantic_shape_annotations": {
            "role1_A_is_pruned_xy": (
                selected[1].word == "W" * (a + b) + "N" * c
            ),
            "role0_A_matches_current_static_priced_shape_if_a_equals_2": (
                a == 2
            ),
            "production_candidate_presence_verified_here": False,
            "annotation_did_not_affect_selection": True,
        },
    }


def _source_hashes() -> list[dict[str, Any]]:
    records = []
    for relative_path in SOURCE_PATHS:
        raw = (ROOT / relative_path).read_bytes()
        records.append(
            {
                "path": relative_path.as_posix(),
                "byte_count": len(raw),
                "sha256": _sha256_bytes(raw),
            }
        )
    return records


def build_receipt(*, include_records: bool = True) -> dict[str, Any]:
    CONTRACT.verify_registry(CONTRACT.REGISTRY)
    member_records = [
        _member_record(member)
        for member in CONTRACT.REGISTRY["members"]
    ]
    feasible = [
        record
        for record in member_records
        if record["fixed_endpoint_status"] == "feasible"
    ]
    infeasible = [
        record
        for record in member_records
        if record["fixed_endpoint_status"] == "infeasible"
    ]
    core = [
        record
        for record in member_records
        if record["confirmatory_core_member"]
    ]
    core_feasible = [
        record
        for record in core
        if record["fixed_endpoint_status"] == "feasible"
    ]
    core_infeasible = [
        record
        for record in core
        if record["fixed_endpoint_status"] == "infeasible"
    ]
    by_c = {}
    for c in sorted(
        {record["parameters"]["c"] for record in member_records}
    ):
        selected = [
            record
            for record in member_records
            if record["parameters"]["c"] == c
        ]
        by_c[str(c)] = {
            "parent_count": len(selected),
            "feasible_count": sum(
                record["fixed_endpoint_status"] == "feasible"
                for record in selected
            ),
            "infeasible_count": sum(
                record["fixed_endpoint_status"] == "infeasible"
                for record in selected
            ),
        }
    relocated = [
        record["same_mesh_relocated_endpoint_sensitivity"]
        for record in infeasible
    ]
    smallest_endpoint_triples, smallest_solutions = (
        _smallest_same_mesh_solution_count()
    )
    if smallest_solutions != 0:
        raise ValueError("smallest same-mesh endpoint search changed")
    canonical_full_family = [
        record
        for record in feasible
        if record["semantic_shape_annotations"][
            "role0_A_matches_current_static_priced_shape_if_a_equals_2"
        ]
    ]
    canonical_full_family_core = [
        record
        for record in canonical_full_family
        if record["confirmatory_core_member"]
    ]
    local_merge_preserved = [
        record
        for record in feasible
        if record["nuisance_ledger"][
            "mechanism_and_residual_differences"
        ]["source_local_plus_transit_shared_edge_by_state"]["equal"]
    ]
    receipt = {
        "schema": SCHEMA_ID,
        "schema_version": SCHEMA_VERSION,
        "search_id": SEARCH_ID,
        "artifact_status": "outcome-free-development-geometry-search",
        "claim_boundary": {
            "development_only": True,
            "outcome_free_geometry_selection": True,
            "optimizer_imported": False,
            "optimizer_outcomes_used_for_selection": False,
            "production_candidate_generation_verified": False,
            "executable_matched_control_established": False,
            "device_ir_lowering_verified": False,
            "csl_generated_or_compiled": False,
            "runtime_execution_verified": False,
            "fabric_simulator_execution_verified": False,
            "chemistry_relevance_verified": False,
            "physical_wse3_execution_verified": False,
            "evidence_eligible": False,
        },
        "search_scope": {
            "registered_parent_count": 112,
            "registered_core_parent_count": 36,
            "fixed_consumer": [0, 0],
            "fixed_role0_source": "[a,c]",
            "fixed_role1_source": "[a+b,c]",
            "fixed_incumbents": {
                "I0": "N^c W^a",
                "I1": "N^c W^(a+b)",
            },
            "alternative_domain": (
                "all-monotone-shortest-paths-at-fixed-endpoints"
            ),
            "target_overlap_signature": ["a", 0, 0, "a"],
            "selection_uses_optimizer_outcomes": False,
        },
        "source_hashes": _source_hashes(),
        "registered_source": {
            "registry_id": CONTRACT.REGISTRY["registry_id"],
            "registry_sha256": CONTRACT.REGISTRY_SHA256,
        },
        "summary": {
            "fixed_endpoint_theorem": (
                "target signature is feasible if and only if c>=2"
            ),
            "all_112": {
                "parent_count": len(member_records),
                "feasible_count": len(feasible),
                "infeasible_count": len(infeasible),
                "infeasible_member_ids": [
                    record["member_id"] for record in infeasible
                ],
            },
            "core_36": {
                "parent_count": len(core),
                "feasible_count": len(core_feasible),
                "infeasible_count": len(core_infeasible),
                "infeasible_member_ids": [
                    record["member_id"] for record in core_infeasible
                ],
            },
            "by_c": by_c,
            "canonical_nuisance_selection": {
                "terminal_as_transit_preserved_count": len(feasible),
                "source_local_plus_transit_edge_preserved_count": len(
                    local_merge_preserved
                ),
                "source_local_plus_transit_edge_forced_mismatch_count": (
                    len(feasible) - len(local_merge_preserved)
                ),
                "forced_mismatch_condition": "a=1",
                "role1_A_pruned_xy_shape_count": sum(
                    record["semantic_shape_annotations"][
                        "role1_A_is_pruned_xy"
                    ]
                    for record in feasible
                ),
                "closed_form_both_current_family_shape_count": len(
                    canonical_full_family
                ),
                "closed_form_both_current_family_shape_core_count": len(
                    canonical_full_family_core
                ),
                "production_presence_requires_separate_source_probe": True,
            },
            "same_mesh_relocated_c1_sensitivity_not_selected": {
                "c1_parent_count": len(relocated),
                "structurally_feasible_but_direction_mismatched_count": sum(
                    record["status"]
                    == "structurally-feasible-but-direction-mismatched"
                    for record in relocated
                ),
                "irreducible_smallest_count": sum(
                    record["status"].startswith(
                        "infeasible-even-with-any"
                    )
                    for record in relocated
                ),
                "smallest_3x3_distance_eligible_endpoint_triple_count": (
                    smallest_endpoint_triples
                ),
                "smallest_3x3_exact_signature_solution_count": (
                    smallest_solutions
                ),
                "selected_as_genuine_matched_sham": False,
                "reason": (
                    "relocation changes role1 from (a+b)W+1N to "
                    "(a+b-1)W+2N"
                ),
            },
        },
        "member_records": member_records if include_records else None,
    }
    receipt_bytes = canonical_json_bytes(receipt)
    return {
        "receipt": receipt,
        "receipt_sha256": _sha256_bytes(receipt_bytes),
        "receipt_sha256_scope": (
            "sha256-of-canonical-ascii-json-bytes-of-receipt-field"
        ),
    }


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Enumerate the outcome-free Experiment 017 rectilinear sham "
            "geometry over all 112 registered parents."
        )
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="omit per-member records from the canonical receipt",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write canonical JSON plus newline here instead of stdout",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _argument_parser().parse_args(argv)
    started = time.perf_counter()
    try:
        envelope = build_receipt(
            include_records=not args.summary_only
        )
        encoded = canonical_json_bytes(envelope) + b"\n"
        if args.output is None:
            sys.stdout.buffer.write(encoded)
            sys.stdout.buffer.flush()
        else:
            args.output.write_bytes(encoded)
        elapsed = time.perf_counter() - started
        print(
            f"{SEARCH_ID}: complete in {elapsed:.3f}s; "
            f"receipt_sha256={envelope['receipt_sha256']}",
            file=sys.stderr,
        )
        return 0
    except Exception as error:
        print(f"{SEARCH_ID}: error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
