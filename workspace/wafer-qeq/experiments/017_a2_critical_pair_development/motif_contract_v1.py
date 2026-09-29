"""Normative planted-motif core templates for Experiment017 v3.

The eight records in this module resolve the previously open motif semantics
with explicit, legal focal incumbent/alternative arborescences.  They are
outcome-free core templates: they do not place nonfocal values, prove a full
axis embedding, generate optimizer candidates, construct a schedule, or run a
simulator/device.
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
import hashlib
import json
from typing import Callable


MOTIF_SCHEMA = "waferqeq.a2-critical-pair-motif-template"
MOTIF_VERSION = 1
MOTIF_CONTRACT_ID = "A2-CP-DEV-v3-motif-core-v1"

MOTIFS = (
    "packing-shared-detour",
    "cut-exchange",
    "causal-path-release",
    "hotspot-transfer",
    "multicast-trunk-attachment",
    "crossing-swap",
    "disjoint-additive",
    "symmetric-decoy",
)

HOTSPOT_STATE_ORDER = (
    "incumbent-0__incumbent-1",
    "alternative-0__incumbent-1",
    "incumbent-0__alternative-1",
    "alternative-0__alternative-1",
)
HOTSPOT_EXPECTED_LOADS = ((1, 1), (0, 2), (2, 0), (1, 1))
HOTSPOT_EXPECTED_PEAK_LOADS = (1, 2, 2, 1)
HOTSPOT_SIGNATURE_ID = "two-directed-edge-exchange-trap-1-1-0-2-2-0-1-1-v1"
HOTSPOT_TOTAL_LOAD_FORMULA_ID = "fixed-background-plus-payload-times-focal-count-v1"
TRUNK_SHARING_SCOPE = "cross-role-common-directed-trunk-with-attachment-exchange-v1"
CROSSING_SUFFIX_SCOPE = "complete-c-to-d-path-with-common-endpoints-v1"
PACKING_SIGNATURE_ID = (
    "distinct-source-common-remote-equal-hop-strict-1-0-0-2-overlap-v1"
)
PACKING_EXPECTED_PATH_LOADS = (0, 1, 1, 2)
PACKING_EXPECTED_SHARED_EDGE_COUNTS = (1, 0, 0, 2)
PACKING_EXPECTED_TOTAL_EDGE_COUNTS = (5, 5, 5, 5)

LOCAL_SELECTOR_FEATURE_FIELDS = (
    "source_terminal_manhattan",
    "incumbent_edge_count",
    "alternative_edge_count",
    "incumbent_terminal_depths",
    "alternative_terminal_depths",
    "incumbent_branch_excess",
    "alternative_branch_excess",
    "incumbent_pressure_edge_count",
    "alternative_pressure_edge_count",
    "incumbent_alternative_symmetric_difference",
)
LOCAL_SELECTOR_FEATURE_REGISTRY_ID = (
    "a2-cp-v3-symmetric-decoy-local-selector-features-v1"
)

Coordinate = tuple[int, int]
Edge = tuple[Coordinate, Coordinate]


class MotifContractV1Error(ValueError):
    """Raised when a v1 motif template or witness is malformed."""


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _require_exact_keys(
    name: str,
    record: object,
    expected: frozenset[str],
) -> dict[str, object]:
    if not isinstance(record, dict) or set(record) != expected:
        raise MotifContractV1Error(f"{name} fields are not exact")
    return record


def _positive_integer(name: str, value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise MotifContractV1Error(f"{name} must be a positive integer")
    return value


def _nonnegative_integer(name: str, value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise MotifContractV1Error(f"{name} must be a nonnegative integer")
    return value


def _coordinate_record(coordinate: Coordinate) -> list[int]:
    return [coordinate[0], coordinate[1]]


def _edge_record(edge: Edge) -> list[list[int]]:
    return [_coordinate_record(edge[0]), _coordinate_record(edge[1])]


def _parse_coordinate(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
) -> Coordinate:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or any(not isinstance(component, int) or isinstance(component, bool) for component in value)
    ):
        raise MotifContractV1Error(f"{name} is not an integer coordinate")
    coordinate = (value[0], value[1])
    if not 0 <= coordinate[0] < width or not 0 <= coordinate[1] < height:
        raise MotifContractV1Error(f"{name} is outside the template mesh")
    return coordinate


def _parse_edge(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
) -> Edge:
    if not isinstance(value, list) or len(value) != 2:
        raise MotifContractV1Error(f"{name} is not a directed edge")
    source = _parse_coordinate(
        f"{name} source",
        value[0],
        width=width,
        height=height,
    )
    target = _parse_coordinate(
        f"{name} target",
        value[1],
        width=width,
        height=height,
    )
    if abs(source[0] - target[0]) + abs(source[1] - target[1]) != 1:
        raise MotifContractV1Error(f"{name} is not a unit mesh edge")
    return source, target


def _parse_coordinate_list(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
    canonical: bool,
    nonempty: bool = True,
) -> tuple[Coordinate, ...]:
    if not isinstance(value, list) or (nonempty and not value):
        raise MotifContractV1Error(f"{name} must be a coordinate list")
    parsed = tuple(
        _parse_coordinate(
            f"{name}[{index}]",
            item,
            width=width,
            height=height,
        )
        for index, item in enumerate(value)
    )
    if len(set(parsed)) != len(parsed):
        raise MotifContractV1Error(f"{name} contains duplicate coordinates")
    if canonical and parsed != tuple(sorted(parsed)):
        raise MotifContractV1Error(f"{name} is not canonically ordered")
    return parsed


def _parse_edge_list(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
    canonical: bool,
    nonempty: bool = True,
) -> tuple[Edge, ...]:
    if not isinstance(value, list) or (nonempty and not value):
        raise MotifContractV1Error(f"{name} must be an edge list")
    parsed = tuple(
        _parse_edge(
            f"{name}[{index}]",
            item,
            width=width,
            height=height,
        )
        for index, item in enumerate(value)
    )
    if len(set(parsed)) != len(parsed):
        raise MotifContractV1Error(f"{name} contains duplicate edges")
    if canonical and parsed != tuple(sorted(parsed)):
        raise MotifContractV1Error(f"{name} is not canonically ordered")
    return parsed


def _path_edges(path: tuple[Coordinate, ...]) -> tuple[Edge, ...]:
    if len(path) < 2:
        raise MotifContractV1Error("a declared path must contain at least one edge")
    edges = tuple(zip(path, path[1:]))
    if any(
        abs(source[0] - target[0]) + abs(source[1] - target[1]) != 1
        for source, target in edges
    ):
        raise MotifContractV1Error("a declared path contains a nonunit step")
    return edges


def _paths_to_edges(*paths: tuple[Coordinate, ...]) -> tuple[Edge, ...]:
    return tuple(sorted({edge for path in paths for edge in _path_edges(path)}))


def _coordinates_record(
    coordinates: tuple[Coordinate, ...],
    *,
    canonical: bool = True,
) -> list[list[int]]:
    ordered = tuple(sorted(coordinates)) if canonical else coordinates
    return [_coordinate_record(coordinate) for coordinate in ordered]


def _edges_record(
    edges: tuple[Edge, ...],
    *,
    canonical: bool = True,
) -> list[list[list[int]]]:
    ordered = tuple(sorted(edges)) if canonical else edges
    return [_edge_record(edge) for edge in ordered]


@dataclass(frozen=True, slots=True)
class _TreeFacts:
    nodes: frozenset[Coordinate]
    depths: dict[Coordinate, int]
    outdegree: Counter[Coordinate]


def _tree_facts(
    *,
    width: int,
    height: int,
    source: Coordinate,
    remotes: tuple[Coordinate, ...],
    edges: tuple[Edge, ...],
    name: str,
) -> _TreeFacts:
    if source in remotes:
        raise MotifContractV1Error(f"{name} source is also a remote terminal")
    if not remotes:
        raise MotifContractV1Error(f"{name} has no remote terminals")
    indegree: Counter[Coordinate] = Counter()
    outdegree: Counter[Coordinate] = Counter()
    children: dict[Coordinate, list[Coordinate]] = {}
    nodes = {source, *remotes}
    for edge_index, (sender, receiver) in enumerate(edges):
        _parse_edge(
            f"{name} edge {edge_index}",
            _edge_record((sender, receiver)),
            width=width,
            height=height,
        )
        nodes.update((sender, receiver))
        indegree[receiver] += 1
        outdegree[sender] += 1
        children.setdefault(sender, []).append(receiver)
    if indegree[source] != 0:
        raise MotifContractV1Error(f"{name} root has positive indegree")
    if any(indegree[node] != 1 for node in nodes if node != source):
        raise MotifContractV1Error(f"{name} is not a rooted arborescence")
    if len(edges) != len(nodes) - 1:
        raise MotifContractV1Error(f"{name} has the wrong arborescence edge count")
    depths = {source: 0}
    frontier = deque((source,))
    while frontier:
        sender = frontier.popleft()
        for receiver in sorted(children.get(sender, ())):
            if receiver in depths:
                raise MotifContractV1Error(f"{name} contains a directed cycle")
            depths[receiver] = depths[sender] + 1
            frontier.append(receiver)
    if set(depths) != nodes:
        raise MotifContractV1Error(f"{name} contains unreachable nodes")
    if not set(remotes).issubset(depths):
        raise MotifContractV1Error(f"{name} does not reach every remote")
    return _TreeFacts(frozenset(nodes), depths, outdegree)


def _tree_record(
    *,
    role_ordinal: int,
    source: Coordinate,
    remotes: tuple[Coordinate, ...],
    incumbent_paths: tuple[tuple[Coordinate, ...], ...],
    alternative_paths: tuple[tuple[Coordinate, ...], ...],
) -> dict[str, object]:
    return {
        "semantic_role_ordinal": role_ordinal,
        "source": _coordinate_record(source),
        "remote_terminals": _coordinates_record(remotes),
        "incumbent_edges": _edges_record(_paths_to_edges(*incumbent_paths)),
        "alternative_edges": _edges_record(_paths_to_edges(*alternative_paths)),
    }


def _parse_tree_record(
    record: object,
    *,
    role_ordinal: int,
    width: int,
    height: int,
    remote_count: int,
) -> tuple[
    Coordinate,
    tuple[Coordinate, ...],
    tuple[Edge, ...],
    tuple[Edge, ...],
    _TreeFacts,
    _TreeFacts,
]:
    tree = _require_exact_keys(
        f"focal tree {role_ordinal}",
        record,
        frozenset(
            {
                "semantic_role_ordinal",
                "source",
                "remote_terminals",
                "incumbent_edges",
                "alternative_edges",
            }
        ),
    )
    if (
        type(tree["semantic_role_ordinal"]) is not int
        or tree["semantic_role_ordinal"] != role_ordinal
    ):
        raise MotifContractV1Error("focal semantic roles are not exactly 0,1")
    source = _parse_coordinate(
        f"focal tree {role_ordinal} source",
        tree["source"],
        width=width,
        height=height,
    )
    remotes = _parse_coordinate_list(
        f"focal tree {role_ordinal} remotes",
        tree["remote_terminals"],
        width=width,
        height=height,
        canonical=True,
    )
    if len(remotes) != remote_count:
        raise MotifContractV1Error("focal remote count differs from the template")
    incumbent = _parse_edge_list(
        f"focal tree {role_ordinal} incumbent",
        tree["incumbent_edges"],
        width=width,
        height=height,
        canonical=True,
    )
    alternative = _parse_edge_list(
        f"focal tree {role_ordinal} alternative",
        tree["alternative_edges"],
        width=width,
        height=height,
        canonical=True,
    )
    if incumbent == alternative:
        raise MotifContractV1Error("focal alternative equals its incumbent")
    incumbent_facts = _tree_facts(
        width=width,
        height=height,
        source=source,
        remotes=remotes,
        edges=incumbent,
        name=f"focal tree {role_ordinal} incumbent",
    )
    alternative_facts = _tree_facts(
        width=width,
        height=height,
        source=source,
        remotes=remotes,
        edges=alternative,
        name=f"focal tree {role_ordinal} alternative",
    )
    return (
        source,
        remotes,
        incumbent,
        alternative,
        incumbent_facts,
        alternative_facts,
    )


def _template_base(
    *,
    motif: str,
    width: int,
    height: int,
    remote_count: int,
    focal_trees: list[dict[str, object]],
    pressure_edges: tuple[Edge, ...],
    witness: dict[str, object],
) -> dict[str, object]:
    return {
        "schema": MOTIF_SCHEMA,
        "version": MOTIF_VERSION,
        "contract_id": MOTIF_CONTRACT_ID,
        "motif": motif,
        "template_id": f"a2-cp-v3-{motif}-core-v1",
        "template_dimensions": {"width": width, "height": height},
        "minimum_remote_terminals_per_value": remote_count,
        "focal_trees": focal_trees,
        "pressure_edges": _edges_record(pressure_edges),
        "witness": witness,
        "protocol_decisions": {
            "hotspot_signature_id": HOTSPOT_SIGNATURE_ID,
            "hotspot_state_order": list(HOTSPOT_STATE_ORDER),
            "hotspot_expected_loads": [list(loads) for loads in HOTSPOT_EXPECTED_LOADS],
            "hotspot_expected_peak_loads": list(HOTSPOT_EXPECTED_PEAK_LOADS),
            "hotspot_total_load_formula_id": HOTSPOT_TOTAL_LOAD_FORMULA_ID,
            "hotspot_fixed_background_vector_binding_required": True,
            "trunk_sharing_scope": TRUNK_SHARING_SCOPE,
            "crossing_suffix_scope": CROSSING_SUFFIX_SCOPE,
            "motif_promises_objective_improvement": False,
        },
        "embedding_scope": {
            "scope": "normative-focal-core-template-v1",
            "full_axis_embedding_constructed": False,
            "background_placement_constructed": False,
            "candidate_family_presence_proved": False,
            "finite_coordinate_domain_frozen": False,
        },
        "schedule_constructed": False,
        "optimizer_executed": False,
        "simulator_or_device_used": False,
        "evidence_eligible": False,
    }


def _packing_shared_detour() -> dict[str, object]:
    shared_alternative_path = ((1, 1), (0, 1), (0, 0))
    shared_incumbent_edge = ((1, 0), (0, 0))
    common_remote_terminal = (0, 0)
    return _template_base(
        motif="packing-shared-detour",
        width=3,
        height=3,
        remote_count=1,
        focal_trees=[
            _tree_record(
                role_ordinal=0,
                source=(1, 1),
                remotes=(common_remote_terminal,),
                incumbent_paths=(((1, 1), (1, 0), (0, 0)),),
                alternative_paths=(shared_alternative_path,),
            ),
            _tree_record(
                role_ordinal=1,
                source=(2, 1),
                remotes=(common_remote_terminal,),
                incumbent_paths=(
                    ((2, 1), (2, 0), (1, 0), (0, 0)),
                ),
                alternative_paths=(
                    ((2, 1), (1, 1), (0, 1), (0, 0)),
                ),
            ),
        ],
        pressure_edges=_path_edges(shared_alternative_path),
        witness={
            "signature_id": PACKING_SIGNATURE_ID,
            "shared_alternative_path": _coordinates_record(
                shared_alternative_path,
                canonical=False,
            ),
            "shared_incumbent_edge": _edge_record(shared_incumbent_edge),
            "common_remote_terminal": _coordinate_record(
                common_remote_terminal
            ),
            "state_order": list(HOTSPOT_STATE_ORDER),
            "expected_shared_path_role_loads": list(PACKING_EXPECTED_PATH_LOADS),
            "expected_directed_shared_edge_counts": list(
                PACKING_EXPECTED_SHARED_EDGE_COUNTS
            ),
            "expected_total_focal_edge_counts": list(
                PACKING_EXPECTED_TOTAL_EDGE_COUNTS
            ),
        },
    )

def _cut_exchange() -> dict[str, object]:
    crossing_0 = ((0, 0), (1, 0))
    crossing_1 = ((0, 2), (1, 2))
    side_0 = tuple((0, y) for y in range(3))
    side_1 = tuple((1, y) for y in range(3))
    return _template_base(
        motif="cut-exchange",
        width=2,
        height=3,
        remote_count=1,
        focal_trees=[
            _tree_record(
                role_ordinal=0,
                source=(0, 0),
                remotes=((1, 2),),
                incumbent_paths=(
                    ((0, 0), (1, 0), (1, 1), (1, 2)),
                ),
                alternative_paths=(
                    ((0, 0), (0, 1), (0, 2), (1, 2)),
                ),
            ),
            _tree_record(
                role_ordinal=1,
                source=(0, 2),
                remotes=((1, 0),),
                incumbent_paths=(
                    ((0, 2), (1, 2), (1, 1), (1, 0)),
                ),
                alternative_paths=(
                    ((0, 2), (0, 1), (0, 0), (1, 0)),
                ),
            ),
        ],
        pressure_edges=(crossing_0, crossing_1),
        witness={
            "cut_sides": [
                _coordinates_record(side_0),
                _coordinates_record(side_1),
            ],
            "incumbent_crossing_edge_by_role": [
                _edge_record(crossing_0),
                _edge_record(crossing_1),
            ],
            "alternative_crossing_edge_by_role": [
                _edge_record(crossing_1),
                _edge_record(crossing_0),
            ],
        },
    )


def _causal_path_release() -> dict[str, object]:
    shared_path = ((0, 1), (1, 1), (2, 1))
    shared_edges = _path_edges(shared_path)
    return _template_base(
        motif="causal-path-release",
        width=3,
        height=3,
        remote_count=1,
        focal_trees=[
            _tree_record(
                role_ordinal=0,
                source=(0, 0),
                remotes=((2, 0),),
                incumbent_paths=(
                    ((0, 0), (0, 1), (1, 1), (2, 1), (2, 0)),
                ),
                alternative_paths=(
                    ((0, 0), (1, 0), (1, 1), (2, 1), (2, 0)),
                ),
            ),
            _tree_record(
                role_ordinal=1,
                source=(0, 2),
                remotes=((2, 2),),
                incumbent_paths=(
                    ((0, 2), (0, 1), (1, 1), (2, 1), (2, 2)),
                ),
                alternative_paths=(
                    ((0, 2), (0, 1), (1, 1), (1, 2), (2, 2)),
                ),
            ),
        ],
        pressure_edges=shared_edges,
        witness={
            "shared_incumbent_path": _coordinates_record(
                shared_path,
                canonical=False,
            ),
            "removed_edge_by_alternative_role": [
                _edge_record(shared_edges[0]),
                _edge_record(shared_edges[1]),
            ],
        },
    )


def _hotspot_transfer() -> dict[str, object]:
    hotspot_0 = ((1, 1), (2, 1))
    hotspot_1 = ((1, 2), (2, 2))
    return _template_base(
        motif="hotspot-transfer",
        width=3,
        height=3,
        remote_count=1,
        focal_trees=[
            _tree_record(
                role_ordinal=0,
                source=(0, 0),
                remotes=((2, 0),),
                incumbent_paths=(
                    ((0, 0), (0, 1), (1, 1), (2, 1), (2, 0)),
                ),
                alternative_paths=(
                    ((0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0)),
                ),
            ),
            _tree_record(
                role_ordinal=1,
                source=(0, 2),
                remotes=((2, 2),),
                incumbent_paths=(((0, 2), (1, 2), (2, 2)),),
                alternative_paths=(
                    ((0, 2), (0, 1), (1, 1), (2, 1), (2, 2)),
                ),
            ),
        ],
        pressure_edges=(hotspot_0, hotspot_1),
        witness={
            "signature_id": HOTSPOT_SIGNATURE_ID,
            "hotspot_edges": [_edge_record(hotspot_0), _edge_record(hotspot_1)],
            "state_order": list(HOTSPOT_STATE_ORDER),
            "expected_directed_edge_loads": [
                list(loads) for loads in HOTSPOT_EXPECTED_LOADS
            ],
            "expected_peak_focal_loads": list(HOTSPOT_EXPECTED_PEAK_LOADS),
            "total_load_formula_id": HOTSPOT_TOTAL_LOAD_FORMULA_ID,
            "fixed_background_vector_binding_required": True,
        },
    )

def _multicast_trunk_attachment() -> dict[str, object]:
    source = (0, 1)
    attachment_0 = (1, 1)
    attachment_1 = (2, 1)
    fixed_remote = (3, 1)
    trunk = (source, attachment_0, attachment_1, fixed_remote)
    return _template_base(
        motif="multicast-trunk-attachment",
        width=4,
        height=3,
        remote_count=2,
        focal_trees=[
            _tree_record(
                role_ordinal=0,
                source=source,
                remotes=((1, 2), fixed_remote),
                incumbent_paths=(trunk, (source, attachment_0, (1, 2))),
                alternative_paths=(
                    trunk,
                    (source, attachment_0, attachment_1, (2, 2), (1, 2)),
                ),
            ),
            _tree_record(
                role_ordinal=1,
                source=source,
                remotes=((2, 0), fixed_remote),
                incumbent_paths=(
                    trunk,
                    (source, attachment_0, attachment_1, (2, 0)),
                ),
                alternative_paths=(trunk, (source, attachment_0, (1, 0), (2, 0))),
            ),
        ],
        pressure_edges=_path_edges(trunk),
        witness={
            "trunk_sharing_scope": TRUNK_SHARING_SCOPE,
            "common_directed_trunk": _coordinates_record(trunk, canonical=False),
            "fixed_remote_beyond_trunk": _coordinate_record(fixed_remote),
            "attachment_points": [
                _coordinate_record(attachment_0),
                _coordinate_record(attachment_1),
            ],
            "state_order": list(HOTSPOT_STATE_ORDER),
            "expected_attachment_loads": [
                list(loads) for loads in HOTSPOT_EXPECTED_LOADS
            ],
            "incumbent_branch_point_by_role": [
                _coordinate_record(attachment_0),
                _coordinate_record(attachment_1),
            ],
            "alternative_branch_point_by_role": [
                _coordinate_record(attachment_1),
                _coordinate_record(attachment_0),
            ],
        },
    )

def _crossing_swap() -> dict[str, object]:
    center = (1, 1)
    reconvergence = (2, 2)
    prefix_0 = ((0, 1), center)
    prefix_1 = ((1, 0), center)
    suffix_0 = (center, (2, 1), reconvergence)
    suffix_1 = (center, (1, 2), reconvergence)
    return _template_base(
        motif="crossing-swap",
        width=3,
        height=3,
        remote_count=1,
        focal_trees=[
            _tree_record(
                role_ordinal=0,
                source=(0, 1),
                remotes=(reconvergence,),
                incumbent_paths=(((0, 1), *suffix_0),),
                alternative_paths=(((0, 1), *suffix_1),),
            ),
            _tree_record(
                role_ordinal=1,
                source=(1, 0),
                remotes=(reconvergence,),
                incumbent_paths=(((1, 0), *suffix_1),),
                alternative_paths=(((1, 0), *suffix_0),),
            ),
        ],
        pressure_edges=(*_path_edges(suffix_0), *_path_edges(suffix_1)),
        witness={
            "suffix_exchange_scope": CROSSING_SUFFIX_SCOPE,
            "crossing_coordinate": _coordinate_record(center),
            "reconvergence_coordinate": _coordinate_record(reconvergence),
            "incumbent_prefix_edge_by_role": [
                _edge_record(prefix_0),
                _edge_record(prefix_1),
            ],
            "incumbent_suffix_path_by_role": [
                _coordinates_record(suffix_0, canonical=False),
                _coordinates_record(suffix_1, canonical=False),
            ],
            "alternative_suffix_path_by_role": [
                _coordinates_record(suffix_1, canonical=False),
                _coordinates_record(suffix_0, canonical=False),
            ],
        },
    )

def _disjoint_additive() -> dict[str, object]:
    region_0 = ((0, 0), (0, 1), (1, 0), (1, 1))
    region_1 = ((2, 0), (2, 1), (3, 0), (3, 1))
    cycle_0 = ((0, 0), (1, 0), (1, 1), (0, 1))
    cycle_1 = ((2, 0), (3, 0), (3, 1), (2, 1))
    return _template_base(
        motif="disjoint-additive",
        width=4,
        height=2,
        remote_count=1,
        focal_trees=[
            _tree_record(
                role_ordinal=0,
                source=(0, 0),
                remotes=((1, 1),),
                incumbent_paths=(((0, 0), (1, 0), (1, 1)),),
                alternative_paths=(((0, 0), (0, 1), (1, 1)),),
            ),
            _tree_record(
                role_ordinal=1,
                source=(2, 0),
                remotes=((3, 1),),
                incumbent_paths=(((2, 0), (3, 0), (3, 1)),),
                alternative_paths=(((2, 0), (2, 1), (3, 1)),),
            ),
        ],
        pressure_edges=(((0, 0), (1, 0)), ((2, 0), (3, 0))),
        witness={
            "region_vertices_by_role": [
                _coordinates_record(region_0),
                _coordinates_record(region_1),
            ],
            "cycle_vertices_by_role": [
                _coordinates_record(cycle_0, canonical=False),
                _coordinates_record(cycle_1, canonical=False),
            ],
        },
    )


def _mirror_x_map(width: int, height: int) -> list[dict[str, object]]:
    return [
        {
            "source": _coordinate_record((x, y)),
            "target": _coordinate_record((width - 1 - x, y)),
        }
        for y in range(height)
        for x in range(width)
    ]


def _symmetric_decoy() -> dict[str, object]:
    pressure_edges = (((1, 0), (1, 1)),)
    focal_trees = [
        _tree_record(
            role_ordinal=0,
            source=(0, 0),
            remotes=((1, 2),),
            incumbent_paths=(((0, 0), (1, 0), (1, 1), (1, 2)),),
            alternative_paths=(((0, 0), (0, 1), (0, 2), (1, 2)),),
        ),
        _tree_record(
            role_ordinal=1,
            source=(2, 0),
            remotes=((1, 2),),
            incumbent_paths=(((2, 0), (1, 0), (1, 1), (1, 2)),),
            alternative_paths=(((2, 0), (2, 1), (2, 2), (1, 2)),),
        ),
    ]
    provisional = _template_base(
        motif="symmetric-decoy",
        width=3,
        height=3,
        remote_count=1,
        focal_trees=focal_trees,
        pressure_edges=pressure_edges,
        witness={},
    )
    features = [
        _feature_record(
            width=3,
            height=3,
            tree_record=focal_trees[role],
            remote_count=1,
            pressure_edges=pressure_edges,
        )
        for role in range(2)
    ]
    provisional["witness"] = {
        "automorphism_id": "mirror-x-template-automorphism-v1",
        "automorphism_coordinate_map": _mirror_x_map(3, 3),
        "feature_registry_id": LOCAL_SELECTOR_FEATURE_REGISTRY_ID,
        "feature_fields": list(LOCAL_SELECTOR_FEATURE_FIELDS),
        "local_selector_features_by_role": features,
    }
    return provisional


_TEMPLATE_BUILDERS: dict[str, Callable[[], dict[str, object]]] = {
    "packing-shared-detour": _packing_shared_detour,
    "cut-exchange": _cut_exchange,
    "causal-path-release": _causal_path_release,
    "hotspot-transfer": _hotspot_transfer,
    "multicast-trunk-attachment": _multicast_trunk_attachment,
    "crossing-swap": _crossing_swap,
    "disjoint-additive": _disjoint_additive,
    "symmetric-decoy": _symmetric_decoy,
}


def _feature_record(
    *,
    width: int,
    height: int,
    tree_record: dict[str, object],
    remote_count: int,
    pressure_edges: tuple[Edge, ...],
) -> dict[str, object]:
    role = tree_record["semantic_role_ordinal"]
    assert isinstance(role, int)
    (
        source,
        remotes,
        incumbent,
        alternative,
        incumbent_facts,
        alternative_facts,
    ) = _parse_tree_record(
        tree_record,
        role_ordinal=role,
        width=width,
        height=height,
        remote_count=remote_count,
    )
    incumbent_set = set(incumbent)
    alternative_set = set(alternative)
    return {
        "source_terminal_manhattan": sorted(
            abs(source[0] - terminal[0]) + abs(source[1] - terminal[1])
            for terminal in remotes
        ),
        "incumbent_edge_count": len(incumbent),
        "alternative_edge_count": len(alternative),
        "incumbent_terminal_depths": sorted(
            incumbent_facts.depths[terminal] for terminal in remotes
        ),
        "alternative_terminal_depths": sorted(
            alternative_facts.depths[terminal] for terminal in remotes
        ),
        "incumbent_branch_excess": sum(
            max(0, degree - 1) for degree in incumbent_facts.outdegree.values()
        ),
        "alternative_branch_excess": sum(
            max(0, degree - 1) for degree in alternative_facts.outdegree.values()
        ),
        "incumbent_pressure_edge_count": len(incumbent_set & set(pressure_edges)),
        "alternative_pressure_edge_count": len(
            alternative_set & set(pressure_edges)
        ),
        "incumbent_alternative_symmetric_difference": len(
            incumbent_set ^ alternative_set
        ),
    }


def _parse_path_witness(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
    exact_coordinate_count: int | None = None,
) -> tuple[Coordinate, ...]:
    path = _parse_coordinate_list(
        name,
        value,
        width=width,
        height=height,
        canonical=False,
    )
    if exact_coordinate_count is not None and len(path) != exact_coordinate_count:
        raise MotifContractV1Error(f"{name} has the wrong coordinate count")
    _path_edges(path)
    return path


def _verify_packing(
    witness: object,
    *,
    width: int,
    height: int,
    trees: list[tuple[object, ...]],
) -> None:
    record = _require_exact_keys(
        "packing witness",
        witness,
        frozenset(
            {
                "signature_id",
                "shared_alternative_path",
                "shared_incumbent_edge",
                "common_remote_terminal",
                "state_order",
                "expected_shared_path_role_loads",
                "expected_directed_shared_edge_counts",
                "expected_total_focal_edge_counts",
            }
        ),
    )
    if record["signature_id"] != PACKING_SIGNATURE_ID:
        raise MotifContractV1Error("packing signature ID differs from v1")
    if record["state_order"] != list(HOTSPOT_STATE_ORDER):
        raise MotifContractV1Error("packing state order differs from v1")
    if record["expected_shared_path_role_loads"] != list(
        PACKING_EXPECTED_PATH_LOADS
    ):
        raise MotifContractV1Error("packing shared-path loads differ from v1")
    if record["expected_directed_shared_edge_counts"] != list(
        PACKING_EXPECTED_SHARED_EDGE_COUNTS
    ):
        raise MotifContractV1Error("packing shared-edge counts differ from v1")
    if record["expected_total_focal_edge_counts"] != list(
        PACKING_EXPECTED_TOTAL_EDGE_COUNTS
    ):
        raise MotifContractV1Error("packing total edge counts differ from v1")
    alternative_path = _parse_path_witness(
        "shared alternative path",
        record["shared_alternative_path"],
        width=width,
        height=height,
        exact_coordinate_count=3,
    )
    shared_incumbent_edge = _parse_edge(
        "shared incumbent edge",
        record["shared_incumbent_edge"],
        width=width,
        height=height,
    )
    common_remote = _parse_coordinate(
        "common remote terminal",
        record["common_remote_terminal"],
        width=width,
        height=height,
    )
    alternative_path_edges = set(_path_edges(alternative_path))
    incumbents = [set(tree[2]) for tree in trees]
    alternatives = [set(tree[3]) for tree in trees]
    if trees[0][0] == trees[1][0]:
        raise MotifContractV1Error("packing roles do not have distinct sources")
    if any(tree[1] != (common_remote,) for tree in trees):
        raise MotifContractV1Error(
            "packing roles do not have the exact common remote terminal"
        )
    if alternative_path[0] != trees[0][0] or alternative_path[0] == trees[1][0]:
        raise MotifContractV1Error(
            "packing shared path does not begin at exactly role 0's source"
        )
    if alternative_path[-1] != common_remote:
        raise MotifContractV1Error(
            "packing shared path does not end at the common remote"
        )
    if alternatives[0] & alternatives[1] != alternative_path_edges:
        raise MotifContractV1Error("declared packing path is not the exact AA overlap")
    if incumbents[0] & incumbents[1] != {shared_incumbent_edge}:
        raise MotifContractV1Error(
            "packing incumbents do not share exactly the declared edge"
        )
    if any(alternative_path_edges & incumbent for incumbent in incumbents):
        raise MotifContractV1Error("packing path leaks into an incumbent")
    if alternatives[0] & incumbents[1] or incumbents[0] & alternatives[1]:
        raise MotifContractV1Error("packing mixed state contains directed overlap")
    for tree in trees:
        if len(tree[2]) != len(tree[3]):
            raise MotifContractV1Error("packing transition changes a role's edge count")
        incumbent_depths = tuple(
            sorted(tree[4].depths[remote] for remote in tree[1])
        )
        alternative_depths = tuple(
            sorted(tree[5].depths[remote] for remote in tree[1])
        )
        if incumbent_depths != alternative_depths:
            raise MotifContractV1Error("packing transition changes terminal depth")
    choices = (
        (incumbents[0], incumbents[1]),
        (alternatives[0], incumbents[1]),
        (incumbents[0], alternatives[1]),
        (alternatives[0], alternatives[1]),
    )
    path_loads = tuple(
        sum(alternative_path_edges.issubset(selected) for selected in state)
        for state in choices
    )
    shared_edge_counts = tuple(len(state[0] & state[1]) for state in choices)
    total_edge_counts = tuple(
        sum(len(selected) for selected in state) for state in choices
    )
    if path_loads != PACKING_EXPECTED_PATH_LOADS:
        raise MotifContractV1Error("packing AA-only path signature is not realized")
    if shared_edge_counts != PACKING_EXPECTED_SHARED_EDGE_COUNTS:
        raise MotifContractV1Error("packing shared-edge signature is not realized")
    if total_edge_counts != PACKING_EXPECTED_TOTAL_EDGE_COUNTS:
        raise MotifContractV1Error("packing states do not preserve total edge count")

def _cut_crossings(
    edges: tuple[Edge, ...],
    side_by_coordinate: dict[Coordinate, int],
) -> tuple[Edge, ...]:
    return tuple(
        edge
        for edge in edges
        if side_by_coordinate[edge[0]] != side_by_coordinate[edge[1]]
    )


def _verify_cut(
    witness: object,
    *,
    width: int,
    height: int,
    trees: list[tuple[object, ...]],
) -> None:
    record = _require_exact_keys(
        "cut witness",
        witness,
        frozenset(
            {
                "cut_sides",
                "incumbent_crossing_edge_by_role",
                "alternative_crossing_edge_by_role",
            }
        ),
    )
    sides_value = record["cut_sides"]
    if not isinstance(sides_value, list) or len(sides_value) != 2:
        raise MotifContractV1Error("cut witness must contain two sides")
    sides = [
        _parse_coordinate_list(
            f"cut side {side}",
            sides_value[side],
            width=width,
            height=height,
            canonical=True,
        )
        for side in range(2)
    ]
    if not sides[0] or not sides[1] or set(sides[0]) & set(sides[1]):
        raise MotifContractV1Error("cut sides are empty or overlapping")
    all_coordinates = {(x, y) for y in range(height) for x in range(width)}
    if set(sides[0]) | set(sides[1]) != all_coordinates:
        raise MotifContractV1Error("cut sides do not partition the mesh")
    side_by_coordinate = {
        coordinate: side for side, coordinates in enumerate(sides) for coordinate in coordinates
    }
    incumbent_declared = _parse_edge_list(
        "incumbent cut crossings",
        record["incumbent_crossing_edge_by_role"],
        width=width,
        height=height,
        canonical=False,
    )
    alternative_declared = _parse_edge_list(
        "alternative cut crossings",
        record["alternative_crossing_edge_by_role"],
        width=width,
        height=height,
        canonical=False,
    )
    if len(incumbent_declared) != 2 or len(alternative_declared) != 2:
        raise MotifContractV1Error("cut crossing lists must be role-indexed pairs")
    if incumbent_declared[0] == incumbent_declared[1]:
        raise MotifContractV1Error("cut incumbent crossings are not distinct")
    if any(
        side_by_coordinate[edge[0]] != 0 or side_by_coordinate[edge[1]] != 1
        for edge in incumbent_declared
    ):
        raise MotifContractV1Error("cut orientation is not canonically side-0 to side-1")
    if alternative_declared != (
        incumbent_declared[1],
        incumbent_declared[0],
    ):
        raise MotifContractV1Error("cut alternatives do not exchange crossings")
    for role, tree in enumerate(trees):
        incumbent_crossings = _cut_crossings(tree[2], side_by_coordinate)
        alternative_crossings = _cut_crossings(tree[3], side_by_coordinate)
        if incumbent_crossings != (incumbent_declared[role],):
            raise MotifContractV1Error("incumbent does not cross the cut exactly once")
        if alternative_crossings != (alternative_declared[role],):
            raise MotifContractV1Error("alternative does not cross the cut exactly once")


def _verify_causal(
    witness: object,
    *,
    width: int,
    height: int,
    trees: list[tuple[object, ...]],
) -> None:
    record = _require_exact_keys(
        "causal witness",
        witness,
        frozenset(
            {
                "shared_incumbent_path",
                "removed_edge_by_alternative_role",
            }
        ),
    )
    path = _parse_path_witness(
        "shared incumbent path",
        record["shared_incumbent_path"],
        width=width,
        height=height,
        exact_coordinate_count=3,
    )
    shared_edges = _path_edges(path)
    removed = _parse_edge_list(
        "removed causal edges",
        record["removed_edge_by_alternative_role"],
        width=width,
        height=height,
        canonical=False,
    )
    if removed != shared_edges:
        raise MotifContractV1Error("causal alternatives do not remove different path edges")
    for tree in trees:
        if not set(shared_edges).issubset(tree[2]):
            raise MotifContractV1Error("causal incumbent path is not shared")
    for role, tree in enumerate(trees):
        own_removed = shared_edges[role]
        retained = shared_edges[1 - role]
        if own_removed in tree[3] or retained not in tree[3]:
            raise MotifContractV1Error(
                "causal alternative does not release exactly its declared edge"
            )


def _verify_hotspot(
    witness: object,
    *,
    width: int,
    height: int,
    trees: list[tuple[object, ...]],
) -> None:
    record = _require_exact_keys(
        "hotspot witness",
        witness,
        frozenset(
            {
                "signature_id",
                "hotspot_edges",
                "state_order",
                "expected_directed_edge_loads",
                "expected_peak_focal_loads",
                "total_load_formula_id",
                "fixed_background_vector_binding_required",
            }
        ),
    )
    if record["signature_id"] != HOTSPOT_SIGNATURE_ID:
        raise MotifContractV1Error("hotspot signature ID differs from v1")
    if record["state_order"] != list(HOTSPOT_STATE_ORDER):
        raise MotifContractV1Error("hotspot state order differs from v1")
    if record["expected_directed_edge_loads"] != [
        list(loads) for loads in HOTSPOT_EXPECTED_LOADS
    ]:
        raise MotifContractV1Error("hotspot expected signature differs from v1")
    if record["expected_peak_focal_loads"] != list(HOTSPOT_EXPECTED_PEAK_LOADS):
        raise MotifContractV1Error("hotspot peak-load signature differs from v1")
    if record["total_load_formula_id"] != HOTSPOT_TOTAL_LOAD_FORMULA_ID:
        raise MotifContractV1Error("hotspot total-load formula differs from v1")
    if record["fixed_background_vector_binding_required"] is not True:
        raise MotifContractV1Error("hotspot background binding must remain required")
    hotspot_edges = _parse_edge_list(
        "hotspot edges",
        record["hotspot_edges"],
        width=width,
        height=height,
        canonical=False,
    )
    if len(hotspot_edges) != 2 or hotspot_edges[0] == hotspot_edges[1]:
        raise MotifContractV1Error("hotspot witness needs two distinct edges")
    choices = (
        (trees[0][2], trees[1][2]),
        (trees[0][3], trees[1][2]),
        (trees[0][2], trees[1][3]),
        (trees[0][3], trees[1][3]),
    )
    observed = tuple(
        tuple(sum(edge in selected for selected in state) for edge in hotspot_edges)
        for state in choices
    )
    if observed != HOTSPOT_EXPECTED_LOADS:
        raise MotifContractV1Error("focal trees do not realize the hotspot signature")
    if tuple(max(loads) for loads in observed) != HOTSPOT_EXPECTED_PEAK_LOADS:
        raise MotifContractV1Error("focal trees do not realize the peak-load trap")


def _root_to_target_path(
    *,
    source: Coordinate,
    target: Coordinate,
    edges: tuple[Edge, ...],
    name: str,
) -> tuple[Coordinate, ...]:
    parent: dict[Coordinate, Coordinate] = {}
    for sender, receiver in edges:
        if receiver in parent:
            raise MotifContractV1Error(f"{name} has multiple parents")
        parent[receiver] = sender
    reverse_path = [target]
    while reverse_path[-1] != source:
        if reverse_path[-1] not in parent:
            raise MotifContractV1Error(f"{name} target is unreachable")
        reverse_path.append(parent[reverse_path[-1]])
        if len(reverse_path) > len(edges) + 1:
            raise MotifContractV1Error(f"{name} parent chain is cyclic")
    return tuple(reversed(reverse_path))


def _trunk_branch_attachment(
    *,
    source: Coordinate,
    movable_remote: Coordinate,
    edges: tuple[Edge, ...],
    trunk: tuple[Coordinate, ...],
    name: str,
) -> tuple[Coordinate, Edge]:
    branch_path = _root_to_target_path(
        source=source,
        target=movable_remote,
        edges=edges,
        name=name,
    )
    trunk_vertices = set(trunk)
    shared_vertices = tuple(vertex for vertex in branch_path if vertex in trunk_vertices)
    if not shared_vertices:
        raise MotifContractV1Error(f"{name} does not meet the common trunk")
    attachment = shared_vertices[-1]
    attachment_index = trunk.index(attachment)
    if attachment_index == len(trunk) - 1:
        raise MotifContractV1Error(f"{name} attaches beyond the ordered points")
    if branch_path[: attachment_index + 1] != trunk[: attachment_index + 1]:
        raise MotifContractV1Error(f"{name} does not follow the trunk prefix")
    if set(branch_path[attachment_index + 1 :]) & trunk_vertices:
        raise MotifContractV1Error(f"{name} rejoins the trunk after leaving it")
    expected_edges = set(_path_edges(trunk)) | set(_path_edges(branch_path))
    if set(edges) != expected_edges:
        raise MotifContractV1Error(f"{name} has edges outside trunk and remote paths")
    return attachment, (attachment, branch_path[attachment_index + 1])

def _verify_trunk(
    witness: object,
    *,
    width: int,
    height: int,
    remote_count: int,
    trees: list[tuple[object, ...]],
) -> None:
    record = _require_exact_keys(
        "trunk witness",
        witness,
        frozenset(
            {
                "trunk_sharing_scope",
                "common_directed_trunk",
                "fixed_remote_beyond_trunk",
                "attachment_points",
                "state_order",
                "expected_attachment_loads",
                "incumbent_branch_point_by_role",
                "alternative_branch_point_by_role",
            }
        ),
    )
    if remote_count != 2:
        raise MotifContractV1Error("trunk motif needs exactly two remotes")
    if record["trunk_sharing_scope"] != TRUNK_SHARING_SCOPE:
        raise MotifContractV1Error("trunk sharing scope differs from v1")
    if record["state_order"] != list(HOTSPOT_STATE_ORDER):
        raise MotifContractV1Error("trunk state order differs from v1")
    if record["expected_attachment_loads"] != [
        list(loads) for loads in HOTSPOT_EXPECTED_LOADS
    ]:
        raise MotifContractV1Error("trunk attachment signature differs from v1")
    trunk = _parse_path_witness(
        "common directed trunk",
        record["common_directed_trunk"],
        width=width,
        height=height,
        exact_coordinate_count=4,
    )
    fixed_remote = _parse_coordinate(
        "fixed remote beyond trunk",
        record["fixed_remote_beyond_trunk"],
        width=width,
        height=height,
    )
    if fixed_remote != trunk[-1]:
        raise MotifContractV1Error("fixed remote is not beyond the common trunk")
    attachment_points = _parse_coordinate_list(
        "trunk attachment points",
        record["attachment_points"],
        width=width,
        height=height,
        canonical=False,
    )
    if len(attachment_points) != 2 or attachment_points != trunk[1:3]:
        raise MotifContractV1Error("trunk attachment points are not ordered a,b")
    incumbent_points = _parse_coordinate_list(
        "incumbent trunk branch points",
        record["incumbent_branch_point_by_role"],
        width=width,
        height=height,
        canonical=False,
    )
    alternative_points = _parse_coordinate_list(
        "alternative trunk branch points",
        record["alternative_branch_point_by_role"],
        width=width,
        height=height,
        canonical=False,
    )
    if incumbent_points != attachment_points:
        raise MotifContractV1Error("incumbent attachments do not occupy a,b")
    if alternative_points != tuple(reversed(attachment_points)):
        raise MotifContractV1Error("alternative attachments do not exchange a,b")
    trunk_edges = set(_path_edges(trunk))
    observed_by_variant: list[tuple[Coordinate, Coordinate]] = []
    branch_edges_by_variant: list[tuple[Edge, Edge]] = []
    for role, tree in enumerate(trees):
        source = tree[0]
        remotes = tree[1]
        if source != trunk[0]:
            raise MotifContractV1Error("common trunk does not start at both sources")
        if fixed_remote not in remotes:
            raise MotifContractV1Error("fixed trunk remote is absent from a role")
        movable_remotes = tuple(remote for remote in remotes if remote != fixed_remote)
        if len(movable_remotes) != 1:
            raise MotifContractV1Error("trunk role needs exactly one movable remote")
        observed_points = []
        branch_edges = []
        for variant, edges, facts, declared_point in (
            ("incumbent", tree[2], tree[4], incumbent_points[role]),
            ("alternative", tree[3], tree[5], alternative_points[role]),
        ):
            if not trunk_edges.issubset(edges):
                raise MotifContractV1Error("common trunk is absent from a focal tree")
            observed_point, branch_edge = _trunk_branch_attachment(
                source=source,
                movable_remote=movable_remotes[0],
                edges=edges,
                trunk=trunk,
                name=f"role {role} {variant} branch",
            )
            if observed_point != declared_point:
                raise MotifContractV1Error("declared trunk branch point is not realized")
            if facts.outdegree[observed_point] != 2:
                raise MotifContractV1Error("declared attachment is not a binary branch")
            observed_points.append(observed_point)
            branch_edges.append(branch_edge)
        observed_by_variant.append((observed_points[0], observed_points[1]))
        branch_edges_by_variant.append((branch_edges[0], branch_edges[1]))
    if branch_edges_by_variant[0][1] == branch_edges_by_variant[1][0]:
        raise MotifContractV1Error("AI branches share their first off-trunk edge")
    if branch_edges_by_variant[0][0] == branch_edges_by_variant[1][1]:
        raise MotifContractV1Error("IA branches share their first off-trunk edge")
    attachment_states = (
        (observed_by_variant[0][0], observed_by_variant[1][0]),
        (observed_by_variant[0][1], observed_by_variant[1][0]),
        (observed_by_variant[0][0], observed_by_variant[1][1]),
        (observed_by_variant[0][1], observed_by_variant[1][1]),
    )
    observed_loads = tuple(
        tuple(state.count(point) for point in attachment_points)
        for state in attachment_states
    )
    if observed_loads != HOTSPOT_EXPECTED_LOADS:
        raise MotifContractV1Error("focal trees do not realize attachment exchange")
    if tuple(max(loads) for loads in observed_loads) != HOTSPOT_EXPECTED_PEAK_LOADS:
        raise MotifContractV1Error("attachment exchange lacks the peak-load trap")

def _direction(source: Coordinate, target: Coordinate) -> Coordinate:
    return target[0] - source[0], target[1] - source[1]


def _verify_crossing(
    witness: object,
    *,
    width: int,
    height: int,
    trees: list[tuple[object, ...]],
) -> None:
    record = _require_exact_keys(
        "crossing witness",
        witness,
        frozenset(
            {
                "suffix_exchange_scope",
                "crossing_coordinate",
                "reconvergence_coordinate",
                "incumbent_prefix_edge_by_role",
                "incumbent_suffix_path_by_role",
                "alternative_suffix_path_by_role",
            }
        ),
    )
    if width < 3 or height < 3:
        raise MotifContractV1Error("crossing motif needs a 3-by-3 domain")
    if record["suffix_exchange_scope"] != CROSSING_SUFFIX_SCOPE:
        raise MotifContractV1Error("crossing suffix scope differs from v1")
    center = _parse_coordinate(
        "crossing coordinate",
        record["crossing_coordinate"],
        width=width,
        height=height,
    )
    reconvergence = _parse_coordinate(
        "crossing reconvergence coordinate",
        record["reconvergence_coordinate"],
        width=width,
        height=height,
    )
    if not 0 < center[0] < width - 1 or not 0 < center[1] < height - 1:
        raise MotifContractV1Error("crossing coordinate is not internal")
    prefixes = _parse_edge_list(
        "crossing incumbent prefixes",
        record["incumbent_prefix_edge_by_role"],
        width=width,
        height=height,
        canonical=False,
    )
    suffix_values = record["incumbent_suffix_path_by_role"]
    alternative_values = record["alternative_suffix_path_by_role"]
    if (
        len(prefixes) != 2
        or not isinstance(suffix_values, list)
        or len(suffix_values) != 2
        or not isinstance(alternative_values, list)
        or len(alternative_values) != 2
    ):
        raise MotifContractV1Error("crossing path fields must be role-indexed pairs")
    suffixes = tuple(
        _parse_path_witness(
            f"crossing incumbent suffix {role}",
            suffix_values[role],
            width=width,
            height=height,
            exact_coordinate_count=3,
        )
        for role in range(2)
    )
    alternatives = tuple(
        _parse_path_witness(
            f"crossing alternative suffix {role}",
            alternative_values[role],
            width=width,
            height=height,
            exact_coordinate_count=3,
        )
        for role in range(2)
    )
    if alternatives != (suffixes[1], suffixes[0]):
        raise MotifContractV1Error("crossing alternatives do not exchange c-to-d paths")
    if any(path[0] != center or path[-1] != reconvergence for path in suffixes):
        raise MotifContractV1Error("crossing suffixes lack common c-to-d endpoints")
    if set(suffixes[0]) & set(suffixes[1]) != {center, reconvergence}:
        raise MotifContractV1Error("crossing suffix paths are not internally disjoint")
    if any(edge[1] != center for edge in prefixes):
        raise MotifContractV1Error("crossing prefixes do not meet at c")
    incident_directions = {
        _direction(center, prefixes[0][0]),
        _direction(center, prefixes[1][0]),
        _direction(center, suffixes[0][1]),
        _direction(center, suffixes[1][1]),
    }
    if incident_directions != {(-1, 0), (1, 0), (0, -1), (0, 1)}:
        raise MotifContractV1Error("crossing does not use four incident directions")
    if set(trees[0][2]) & set(trees[1][2]):
        raise MotifContractV1Error("crossing incumbents share a directed edge")
    for role, tree in enumerate(trees):
        if center in {tree[0], *tree[1]}:
            raise MotifContractV1Error("crossing c must not be a source or terminal")
        if tree[0] != prefixes[role][0]:
            raise MotifContractV1Error("crossing prefix does not start at its source")
        if tree[1] != (reconvergence,):
            raise MotifContractV1Error("crossing exchange does not preserve its terminal")
        incumbent_expected = {prefixes[role], *_path_edges(suffixes[role])}
        alternative_expected = {prefixes[role], *_path_edges(alternatives[role])}
        if set(tree[2]) != incumbent_expected:
            raise MotifContractV1Error("incumbent is not its complete c-to-d path")
        if set(tree[3]) != alternative_expected:
            raise MotifContractV1Error("alternative does not swap the complete c-to-d path")

def _cycle_undirected_edges(cycle: tuple[Coordinate, ...]) -> set[frozenset[Coordinate]]:
    return {
        frozenset((cycle[index], cycle[(index + 1) % len(cycle)]))
        for index in range(len(cycle))
    }


def _verify_disjoint(
    witness: object,
    *,
    width: int,
    height: int,
    trees: list[tuple[object, ...]],
) -> None:
    record = _require_exact_keys(
        "disjoint witness",
        witness,
        frozenset({"region_vertices_by_role", "cycle_vertices_by_role"}),
    )
    regions_value = record["region_vertices_by_role"]
    cycles_value = record["cycle_vertices_by_role"]
    if (
        not isinstance(regions_value, list)
        or len(regions_value) != 2
        or not isinstance(cycles_value, list)
        or len(cycles_value) != 2
    ):
        raise MotifContractV1Error("disjoint fields must be role-indexed pairs")
    regions = [
        _parse_coordinate_list(
            f"disjoint region {role}",
            regions_value[role],
            width=width,
            height=height,
            canonical=True,
        )
        for role in range(2)
    ]
    if set(regions[0]) & set(regions[1]):
        raise MotifContractV1Error("disjoint regions share a vertex")
    for role, tree in enumerate(trees):
        cycle = _parse_coordinate_list(
            f"disjoint cycle {role}",
            cycles_value[role],
            width=width,
            height=height,
            canonical=False,
        )
        if len(cycle) != 4 or not set(cycle).issubset(regions[role]):
            raise MotifContractV1Error("declared 2-by-2 cycle is malformed")
        xs = {coordinate[0] for coordinate in cycle}
        ys = {coordinate[1] for coordinate in cycle}
        if (
            len(xs) != 2
            or len(ys) != 2
            or max(xs) - min(xs) != 1
            or max(ys) - min(ys) != 1
        ):
            raise MotifContractV1Error("declared cycle is not one 2-by-2 cell")
        canonical_cycle = (
            (min(xs), min(ys)),
            (max(xs), min(ys)),
            (max(xs), max(ys)),
            (min(xs), max(ys)),
        )
        if cycle != canonical_cycle:
            raise MotifContractV1Error("declared cycle is not canonically oriented")
        cycle_edges = _cycle_undirected_edges(cycle)
        if len(cycle_edges) != 4:
            raise MotifContractV1Error("declared cycle order is not simple")
        union_edges = {
            frozenset(edge) for edge in (*tree[2], *tree[3])
        }
        if not cycle_edges.issubset(union_edges):
            raise MotifContractV1Error("incumbent/alternative union misses the cycle")
        if not tree[4].nodes.issubset(regions[role]) or not tree[5].nodes.issubset(
            regions[role]
        ):
            raise MotifContractV1Error("focal tree escapes its disjoint region")


def _verify_symmetric(
    witness: object,
    *,
    width: int,
    height: int,
    remote_count: int,
    pressure_edges: tuple[Edge, ...],
    trees: list[tuple[object, ...]],
    focal_tree_records: list[dict[str, object]],
) -> None:
    record = _require_exact_keys(
        "symmetric witness",
        witness,
        frozenset(
            {
                "automorphism_id",
                "automorphism_coordinate_map",
                "feature_registry_id",
                "feature_fields",
                "local_selector_features_by_role",
            }
        ),
    )
    if record["automorphism_id"] != "mirror-x-template-automorphism-v1":
        raise MotifContractV1Error("symmetric automorphism ID differs from v1")
    mapping_value = record["automorphism_coordinate_map"]
    if not isinstance(mapping_value, list) or len(mapping_value) != width * height:
        raise MotifContractV1Error("automorphism map is not exhaustive")
    mapping: dict[Coordinate, Coordinate] = {}
    for index, item in enumerate(mapping_value):
        pair = _require_exact_keys(
            f"automorphism pair {index}",
            item,
            frozenset({"source", "target"}),
        )
        source = _parse_coordinate(
            f"automorphism source {index}",
            pair["source"],
            width=width,
            height=height,
        )
        target = _parse_coordinate(
            f"automorphism target {index}",
            pair["target"],
            width=width,
            height=height,
        )
        if source in mapping:
            raise MotifContractV1Error("automorphism source is duplicated")
        mapping[source] = target
    expected_sources = tuple((x, y) for y in range(height) for x in range(width))
    if tuple(mapping) != expected_sources:
        raise MotifContractV1Error("automorphism sources are not row-major")
    if set(mapping.values()) != set(expected_sources):
        raise MotifContractV1Error("automorphism is not a PE bijection")
    expected_mapping = {
        coordinate: (width - 1 - coordinate[0], coordinate[1])
        for coordinate in expected_sources
    }
    if mapping != expected_mapping:
        raise MotifContractV1Error("automorphism map is not the declared mirror-x")
    if any(mapping[mapping[coordinate]] != coordinate for coordinate in mapping):
        raise MotifContractV1Error("symmetric automorphism is not order two")
    for coordinate, mapped in mapping.items():
        for delta in ((1, 0), (0, 1)):
            neighbor = (coordinate[0] + delta[0], coordinate[1] + delta[1])
            if neighbor not in mapping:
                continue
            mapped_neighbor = mapping[neighbor]
            if (
                abs(mapped[0] - mapped_neighbor[0])
                + abs(mapped[1] - mapped_neighbor[1])
                != 1
            ):
                raise MotifContractV1Error(
                    "symmetric automorphism does not preserve adjacency"
                )

    def map_edge(edge: Edge) -> Edge:
        return mapping[edge[0]], mapping[edge[1]]

    if mapping[trees[0][0]] != trees[1][0] or mapping[trees[1][0]] != trees[0][0]:
        raise MotifContractV1Error("automorphism does not swap focal sources")
    if {mapping[terminal] for terminal in trees[0][1]} != set(trees[1][1]):
        raise MotifContractV1Error("automorphism does not map role-0 remotes")
    if {mapping[terminal] for terminal in trees[1][1]} != set(trees[0][1]):
        raise MotifContractV1Error("automorphism does not map role-1 remotes")
    if {map_edge(edge) for edge in trees[0][2]} != set(trees[1][2]) or {
        map_edge(edge) for edge in trees[1][2]
    } != set(trees[0][2]):
        raise MotifContractV1Error("automorphism does not swap focal incumbents")
    if {map_edge(edge) for edge in trees[0][3]} != set(trees[1][3]) or {
        map_edge(edge) for edge in trees[1][3]
    } != set(trees[0][3]):
        raise MotifContractV1Error("automorphism does not swap focal alternatives")
    if {map_edge(edge) for edge in pressure_edges} != set(pressure_edges):
        raise MotifContractV1Error("automorphism does not preserve pressure edges")
    if record["feature_registry_id"] != LOCAL_SELECTOR_FEATURE_REGISTRY_ID:
        raise MotifContractV1Error("local-selector feature registry differs from v1")
    if record["feature_fields"] != list(LOCAL_SELECTOR_FEATURE_FIELDS):
        raise MotifContractV1Error("local-selector feature fields differ from v1")
    expected_features = [
        _feature_record(
            width=width,
            height=height,
            tree_record=focal_tree_records[role],
            remote_count=remote_count,
            pressure_edges=pressure_edges,
        )
        for role in range(2)
    ]
    if record["local_selector_features_by_role"] != expected_features:
        raise MotifContractV1Error("local-selector feature bytes are not reconstructed")
    if expected_features[0] != expected_features[1]:
        raise MotifContractV1Error("symmetric roles have unequal local features")


def validate_motif_template_record_v1(record: object) -> None:
    """Validate one JSON-native motif core record and its graph predicates."""

    top = _require_exact_keys(
        "motif template",
        record,
        frozenset(
            {
                "schema",
                "version",
                "contract_id",
                "motif",
                "template_id",
                "template_dimensions",
                "minimum_remote_terminals_per_value",
                "focal_trees",
                "pressure_edges",
                "witness",
                "protocol_decisions",
                "embedding_scope",
                "schedule_constructed",
                "optimizer_executed",
                "simulator_or_device_used",
                "evidence_eligible",
            }
        ),
    )
    if (
        top["schema"] != MOTIF_SCHEMA
        or type(top["version"]) is not int
        or top["version"] != MOTIF_VERSION
        or top["contract_id"] != MOTIF_CONTRACT_ID
    ):
        raise MotifContractV1Error("motif contract identity differs from v1")
    motif = top["motif"]
    if motif not in MOTIFS:
        raise MotifContractV1Error("motif is not registered")
    if top["template_id"] != f"a2-cp-v3-{motif}-core-v1":
        raise MotifContractV1Error("template ID differs from the motif")
    dimensions = _require_exact_keys(
        "template dimensions",
        top["template_dimensions"],
        frozenset({"width", "height"}),
    )
    width = _positive_integer("template width", dimensions["width"])
    height = _positive_integer("template height", dimensions["height"])
    remote_count = _positive_integer(
        "minimum remote terminals per value",
        top["minimum_remote_terminals_per_value"],
    )
    focal_tree_values = top["focal_trees"]
    if not isinstance(focal_tree_values, list) or len(focal_tree_values) != 2:
        raise MotifContractV1Error("template must contain exactly two focal trees")
    focal_tree_records = []
    trees = []
    for role in range(2):
        value = focal_tree_values[role]
        if not isinstance(value, dict):
            raise MotifContractV1Error("focal tree record is not an object")
        focal_tree_records.append(value)
        trees.append(
            _parse_tree_record(
                value,
                role_ordinal=role,
                width=width,
                height=height,
                remote_count=remote_count,
            )
        )
    pressure_edges = _parse_edge_list(
        "pressure edges",
        top["pressure_edges"],
        width=width,
        height=height,
        canonical=True,
    )
    focal_edge_union = {
        edge for tree in trees for edge_set in (tree[2], tree[3]) for edge in edge_set
    }
    if not set(pressure_edges).issubset(focal_edge_union):
        raise MotifContractV1Error("pressure edge is absent from all focal trees")
    expected_decisions = {
        "hotspot_signature_id": HOTSPOT_SIGNATURE_ID,
        "hotspot_state_order": list(HOTSPOT_STATE_ORDER),
        "hotspot_expected_loads": [list(loads) for loads in HOTSPOT_EXPECTED_LOADS],
        "hotspot_expected_peak_loads": list(HOTSPOT_EXPECTED_PEAK_LOADS),
        "hotspot_total_load_formula_id": HOTSPOT_TOTAL_LOAD_FORMULA_ID,
        "hotspot_fixed_background_vector_binding_required": True,
        "trunk_sharing_scope": TRUNK_SHARING_SCOPE,
        "crossing_suffix_scope": CROSSING_SUFFIX_SCOPE,
        "motif_promises_objective_improvement": False,
    }
    decisions = top["protocol_decisions"]
    if not isinstance(decisions, dict) or decisions != expected_decisions:
        raise MotifContractV1Error("protocol decisions differ from v1")
    if decisions["motif_promises_objective_improvement"] is not False:
        raise MotifContractV1Error("motif outcome promise must remain false")
    if decisions["hotspot_fixed_background_vector_binding_required"] is not True:
        raise MotifContractV1Error("hotspot background binding must remain required")
    embedding = top["embedding_scope"]
    expected_embedding = {
        "scope": "normative-focal-core-template-v1",
        "full_axis_embedding_constructed": False,
        "background_placement_constructed": False,
        "candidate_family_presence_proved": False,
        "finite_coordinate_domain_frozen": False,
    }
    if not isinstance(embedding, dict) or embedding != expected_embedding:
        raise MotifContractV1Error("motif embedding boundary is not exact")
    for field in (
        "full_axis_embedding_constructed",
        "background_placement_constructed",
        "candidate_family_presence_proved",
        "finite_coordinate_domain_frozen",
    ):
        if embedding[field] is not False:
            raise MotifContractV1Error(f"embedding field {field} must remain false")
    for field in (
        "schedule_constructed",
        "optimizer_executed",
        "simulator_or_device_used",
        "evidence_eligible",
    ):
        if top[field] is not False:
            raise MotifContractV1Error(f"{field} must remain false")

    if motif == "packing-shared-detour":
        _verify_packing(top["witness"], width=width, height=height, trees=trees)
    elif motif == "cut-exchange":
        _verify_cut(top["witness"], width=width, height=height, trees=trees)
    elif motif == "causal-path-release":
        _verify_causal(top["witness"], width=width, height=height, trees=trees)
    elif motif == "hotspot-transfer":
        _verify_hotspot(top["witness"], width=width, height=height, trees=trees)
    elif motif == "multicast-trunk-attachment":
        _verify_trunk(
            top["witness"],
            width=width,
            height=height,
            remote_count=remote_count,
            trees=trees,
        )
    elif motif == "crossing-swap":
        _verify_crossing(top["witness"], width=width, height=height, trees=trees)
    elif motif == "disjoint-additive":
        _verify_disjoint(top["witness"], width=width, height=height, trees=trees)
    elif motif == "symmetric-decoy":
        _verify_symmetric(
            top["witness"],
            width=width,
            height=height,
            remote_count=remote_count,
            pressure_edges=pressure_edges,
            trees=trees,
            focal_tree_records=focal_tree_records,
        )
    else:
        raise AssertionError("registered motif has no predicate checker")


def motif_template_record_v1(motif: str) -> dict[str, object]:
    """Build and validate the one normative focal-core template for a motif."""

    if motif not in MOTIFS:
        raise MotifContractV1Error("motif is not registered")
    record = _TEMPLATE_BUILDERS[motif]()
    validate_motif_template_record_v1(record)
    return record


def motif_template_bytes_v1(motif: str) -> bytes:
    """Return canonical ASCII JSON bytes for one normative template."""

    return _canonical_bytes(motif_template_record_v1(motif))


def motif_template_sha256_v1(motif: str) -> str:
    """Return the canonical digest of one normative template."""

    return hashlib.sha256(motif_template_bytes_v1(motif)).hexdigest()


def motif_contract_record_v1() -> dict[str, object]:
    """Return the outcome-free registry and hash of every normative template."""

    return {
        "schema": "waferqeq.a2-critical-pair-motif-contract",
        "version": MOTIF_VERSION,
        "contract_id": MOTIF_CONTRACT_ID,
        "motif_order": list(MOTIFS),
        "protocol_decisions": {
            "hotspot_signature_id": HOTSPOT_SIGNATURE_ID,
            "hotspot_state_order": list(HOTSPOT_STATE_ORDER),
            "hotspot_expected_loads": [
                list(loads) for loads in HOTSPOT_EXPECTED_LOADS
            ],
            "hotspot_expected_peak_loads": list(HOTSPOT_EXPECTED_PEAK_LOADS),
            "hotspot_total_load_formula_id": HOTSPOT_TOTAL_LOAD_FORMULA_ID,
            "hotspot_fixed_background_vector_binding_required": True,
            "trunk_sharing_scope": TRUNK_SHARING_SCOPE,
            "crossing_suffix_scope": CROSSING_SUFFIX_SCOPE,
        },
        "templates": [
            {
                "motif": motif,
                "template_id": f"a2-cp-v3-{motif}-core-v1",
                "template_sha256": motif_template_sha256_v1(motif),
            }
            for motif in MOTIFS
        ],
        "scope": "normative-focal-core-only-v1",
        "full_axis_embedding_constructed": False,
        "stage_f_catalog_constructed": False,
        "schedule_constructed": False,
        "optimizer_executed": False,
        "simulator_or_device_used": False,
        "evidence_eligible": False,
    }
