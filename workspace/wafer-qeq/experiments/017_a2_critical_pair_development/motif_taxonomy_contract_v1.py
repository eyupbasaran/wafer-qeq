"""Outcome-free structural taxonomy for Experiment 017 v3 motif cores.

The producer accepts eight JSON-native motif-template records and derives
graph, transition, hierarchy, nuisance, and overlap fingerprints from those
records.  It intentionally imports no motif producer, workload constructor,
compiler, scheduler, optimizer, simulator, or device interface.
"""

from __future__ import annotations

from collections import Counter, deque
import hashlib
import json


TAXONOMY_SCHEMA = "waferqeq.a2-critical-pair-motif-taxonomy"
TAXONOMY_VERSION = 1
TAXONOMY_CONTRACT_ID = "A2-CP-DEV-v3-motif-taxonomy-v1"

SOURCE_MOTIF_SCHEMA = "waferqeq.a2-critical-pair-motif-template"
SOURCE_MOTIF_VERSION = 1
SOURCE_MOTIF_CONTRACT_ID = "A2-CP-DEV-v3-motif-core-v1"

MOTIF_ORDER = (
    "packing-shared-detour",
    "cut-exchange",
    "causal-path-release",
    "hotspot-transfer",
    "multicast-trunk-attachment",
    "crossing-swap",
    "disjoint-additive",
    "symmetric-decoy",
)

STATE_ORDER = (
    "incumbent-0__incumbent-1",
    "alternative-0__incumbent-1",
    "incumbent-0__alternative-1",
    "alternative-0__alternative-1",
)
_STATE_CHOICES = ((0, 0), (1, 0), (0, 1), (1, 1))

MECHANISM_ROOT = "two-role-i-a-core"
TOPOLOGY_ROOT = "rectilinear-focal-core"
CONTROL_ROOT = "focal-core-control-audit"

MECHANISM_NODE_SPECS = (
    (MECHANISM_ROOT, ()),
    ("shared-capable-resource", (MECHANISM_ROOT,)),
    ("joint-alternative-concentration", ("shared-capable-resource",)),
    ("incumbent-to-alternative-release", ("shared-capable-resource",)),
    ("joint-only-release", ("incumbent-to-alternative-release",)),
    ("stepwise-release", ("incumbent-to-alternative-release",)),
    ("unilateral-exchange-trap", ("shared-capable-resource",)),
    (
        "exact-balanced-two-channel-exchange",
        ("unilateral-exchange-trap",),
    ),
    (
        "routed-resource-exchange",
        ("exact-balanced-two-channel-exchange",),
    ),
    (
        "attachment-resource-exchange",
        ("exact-balanced-two-channel-exchange",),
    ),
    ("role-local-additive-control", (MECHANISM_ROOT,)),
)

TOPOLOGY_NODE_SPECS = (
    (TOPOLOGY_ROOT, ()),
    ("path-only", (TOPOLOGY_ROOT,)),
    ("branched-multicast", (TOPOLOGY_ROOT,)),
    ("coincident-source", (TOPOLOGY_ROOT,)),
    ("common-remote", (TOPOLOGY_ROOT,)),
    ("all-state-role-vertex-disjoint", (TOPOLOGY_ROOT,)),
    ("some-state-directed-edge-sharing", (TOPOLOGY_ROOT,)),
    ("state-preserving-role-swap-grid-automorphism", (TOPOLOGY_ROOT,)),
)

CONTROL_NODE_SPECS = (
    (CONTROL_ROOT, ()),
    ("automorphic-local-feature-tie-control", (CONTROL_ROOT,)),
)

NUISANCE_FIELD_SPECS = (
    ("mesh_dimensions", "balance-eligible"),
    ("mesh_area", "balance-eligible"),
    ("active_vertex_count", "balance-eligible"),
    ("terminal_distance_multiset", "balance-eligible"),
    ("remote_terminal_count", "balance-eligible"),
    ("source_coincidence", "balance-eligible"),
    ("common_terminal_coincidence", "balance-eligible"),
    ("i_a_edge_count_vector", "balance-eligible"),
    ("symmetric_difference_edge_count", "mechanism-entangled"),
    ("designated_h_unit_count", "balance-eligible"),
    ("branch_excess", "mechanism-entangled"),
    ("transition_tensor_equality", "mechanism-entangled"),
    ("automorphism_count", "report-only"),
)

NUISANCE_STATUS_SEMANTICS = {
    "balance-eligible": (
        "prospective-exact-matching-or-audit-only-never-covariate-adjustment"
    ),
    "mechanism-entangled": (
        "defines-topology-or-transition-behavior-and-cannot-be-adjusted-away"
    ),
    "report-only": "descriptive-or-control-validation-only",
}

CHANNEL_KIND_BY_MOTIF = {
    "packing-shared-detour": "ordered-complete-directed-path-role-load-v1",
    "cut-exchange": "ordered-directed-edge-role-load-v1",
    "causal-path-release": "ordered-directed-edge-role-load-v1",
    "hotspot-transfer": "ordered-directed-edge-role-load-v1",
    "multicast-trunk-attachment": "ordered-branch-attachment-role-load-v1",
    "crossing-swap": "ordered-complete-directed-path-role-load-v1",
    "disjoint-additive": "ordered-directed-edge-role-load-v1",
    "symmetric-decoy": "ordered-directed-edge-role-load-v1",
}

EXPECTED_CHANNEL_TENSORS = {
    "packing-shared-detour": ((0,), (1,), (1,), (2,)),
    "cut-exchange": ((1, 1), (0, 2), (2, 0), (1, 1)),
    "causal-path-release": ((2, 2), (1, 2), (2, 1), (1, 1)),
    "hotspot-transfer": ((1, 1), (0, 2), (2, 0), (1, 1)),
    "multicast-trunk-attachment": (
        (1, 1),
        (0, 2),
        (2, 0),
        (1, 1),
    ),
    "crossing-swap": ((1, 1), (0, 2), (2, 0), (1, 1)),
    "disjoint-additive": ((1, 1), (0, 1), (1, 0), (0, 0)),
    "symmetric-decoy": ((2,), (1,), (1,), (0,)),
}

PACKING_SIGNATURE_ID = (
    "distinct-source-common-remote-equal-hop-strict-1-0-0-2-overlap-v1"
)

_PRIMITIVE_BY_MOTIF = {
    "packing-shared-detour": "joint-alternative-concentration",
    "cut-exchange": "routed-resource-exchange",
    "causal-path-release": "joint-only-release",
    "hotspot-transfer": "routed-resource-exchange",
    "multicast-trunk-attachment": "attachment-resource-exchange",
    "crossing-swap": "routed-resource-exchange",
    "disjoint-additive": "role-local-additive-control",
    "symmetric-decoy": "stepwise-release",
}

_MECHANISM_MEMBERSHIPS = {
    "packing-shared-detour": (
        MECHANISM_ROOT,
        "shared-capable-resource",
        "joint-alternative-concentration",
    ),
    "cut-exchange": (
        MECHANISM_ROOT,
        "shared-capable-resource",
        "unilateral-exchange-trap",
        "exact-balanced-two-channel-exchange",
        "routed-resource-exchange",
    ),
    "causal-path-release": (
        MECHANISM_ROOT,
        "shared-capable-resource",
        "incumbent-to-alternative-release",
        "joint-only-release",
    ),
    "hotspot-transfer": (
        MECHANISM_ROOT,
        "shared-capable-resource",
        "unilateral-exchange-trap",
        "exact-balanced-two-channel-exchange",
        "routed-resource-exchange",
    ),
    "multicast-trunk-attachment": (
        MECHANISM_ROOT,
        "shared-capable-resource",
        "unilateral-exchange-trap",
        "exact-balanced-two-channel-exchange",
        "attachment-resource-exchange",
    ),
    "crossing-swap": (
        MECHANISM_ROOT,
        "shared-capable-resource",
        "unilateral-exchange-trap",
        "exact-balanced-two-channel-exchange",
        "routed-resource-exchange",
    ),
    "disjoint-additive": (
        MECHANISM_ROOT,
        "role-local-additive-control",
    ),
    "symmetric-decoy": (
        MECHANISM_ROOT,
        "shared-capable-resource",
        "incumbent-to-alternative-release",
        "stepwise-release",
    ),
}

_WITNESS_KEYS = {
    "packing-shared-detour": frozenset(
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
    "cut-exchange": frozenset(
        {
            "cut_sides",
            "incumbent_crossing_edge_by_role",
            "alternative_crossing_edge_by_role",
        }
    ),
    "causal-path-release": frozenset(
        {
            "shared_incumbent_path",
            "removed_edge_by_alternative_role",
        }
    ),
    "hotspot-transfer": frozenset(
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
    "multicast-trunk-attachment": frozenset(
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
    "crossing-swap": frozenset(
        {
            "suffix_exchange_scope",
            "crossing_coordinate",
            "reconvergence_coordinate",
            "incumbent_prefix_edge_by_role",
            "incumbent_suffix_path_by_role",
            "alternative_suffix_path_by_role",
        }
    ),
    "disjoint-additive": frozenset(
        {
            "region_vertices_by_role",
            "cycle_vertices_by_role",
        }
    ),
    "symmetric-decoy": frozenset(
        {
            "automorphism_id",
            "automorphism_coordinate_map",
            "feature_registry_id",
            "feature_fields",
            "local_selector_features_by_role",
        }
    ),
}

_TOP_LEVEL_SOURCE_KEYS = frozenset(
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
)
_TREE_KEYS = frozenset(
    {
        "semantic_role_ordinal",
        "source",
        "remote_terminals",
        "incumbent_edges",
        "alternative_edges",
    }
)
_PROTOCOL_DECISION_KEYS = frozenset(
    {
        "hotspot_signature_id",
        "hotspot_state_order",
        "hotspot_expected_loads",
        "hotspot_expected_peak_loads",
        "hotspot_total_load_formula_id",
        "hotspot_fixed_background_vector_binding_required",
        "trunk_sharing_scope",
        "crossing_suffix_scope",
        "motif_promises_objective_improvement",
    }
)
_EMBEDDING_KEYS = frozenset(
    {
        "scope",
        "full_axis_embedding_constructed",
        "background_placement_constructed",
        "candidate_family_presence_proved",
        "finite_coordinate_domain_frozen",
    }
)

_ACTIONS = (
    "identity",
    "rotate-90",
    "rotate-180",
    "rotate-270",
    "mirror-x",
    "mirror-y",
    "transpose-main",
    "transpose-anti",
)


class MotifTaxonomyContractV1Error(ValueError):
    """Raised when a taxonomy input or record violates the v1 contract."""


def _canonical_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError) as exc:
        raise MotifTaxonomyContractV1Error(
            "value is not canonical JSON-native data"
        ) from exc


def _sha256(value: object) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _require_json_native(name: str, value: object) -> None:
    value_type = type(value)
    if value_type is dict:
        if any(type(key) is not str for key in value):
            raise MotifTaxonomyContractV1Error(f"{name} has a non-string key")
        for key, item in value.items():
            _require_json_native(f"{name}.{key}", item)
        return
    if value_type is list:
        for index, item in enumerate(value):
            _require_json_native(f"{name}[{index}]", item)
        return
    if value_type not in (str, int, bool):
        raise MotifTaxonomyContractV1Error(f"{name} is not exact JSON-native v1 data")


def _require_dict(
    name: str,
    value: object,
    keys: frozenset[str],
) -> dict[str, object]:
    if type(value) is not dict or set(value) != keys:
        raise MotifTaxonomyContractV1Error(f"{name} fields are not exact")
    return value


def _require_list(name: str, value: object, length: int | None = None) -> list[object]:
    if type(value) is not list or (length is not None and len(value) != length):
        raise MotifTaxonomyContractV1Error(f"{name} is not an exact list")
    return value


def _require_positive_int(name: str, value: object) -> int:
    if type(value) is not int or value <= 0:
        raise MotifTaxonomyContractV1Error(f"{name} must be a positive integer")
    return value


def _require_exact_value(name: str, observed: object, expected: object) -> None:
    if type(observed) is not type(expected):
        raise MotifTaxonomyContractV1Error(f"{name} has the wrong exact type")
    if type(expected) is dict:
        observed_dict = observed
        expected_dict = expected
        if set(observed_dict) != set(expected_dict):
            raise MotifTaxonomyContractV1Error(f"{name} fields are not exact")
        for key in expected_dict:
            _require_exact_value(
                f"{name}.{key}",
                observed_dict[key],
                expected_dict[key],
            )
        return
    if type(expected) is list:
        observed_list = observed
        expected_list = expected
        if len(observed_list) != len(expected_list):
            raise MotifTaxonomyContractV1Error(f"{name} length differs from v1")
        for index, (observed_item, expected_item) in enumerate(
            zip(observed_list, expected_list)
        ):
            _require_exact_value(
                f"{name}[{index}]",
                observed_item,
                expected_item,
            )
        return
    if observed != expected:
        raise MotifTaxonomyContractV1Error(f"{name} differs from v1")


def _coordinate(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
) -> tuple[int, int]:
    items = _require_list(name, value, 2)
    if any(type(component) is not int for component in items):
        raise MotifTaxonomyContractV1Error(f"{name} is not an integer coordinate")
    coordinate = (items[0], items[1])
    if not 0 <= coordinate[0] < width or not 0 <= coordinate[1] < height:
        raise MotifTaxonomyContractV1Error(f"{name} is outside the motif mesh")
    return coordinate


def _edge(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
) -> tuple[tuple[int, int], tuple[int, int]]:
    items = _require_list(name, value, 2)
    source = _coordinate(
        f"{name}.source",
        items[0],
        width=width,
        height=height,
    )
    target = _coordinate(
        f"{name}.target",
        items[1],
        width=width,
        height=height,
    )
    if abs(source[0] - target[0]) + abs(source[1] - target[1]) != 1:
        raise MotifTaxonomyContractV1Error(f"{name} is not a unit directed edge")
    return source, target


def _coordinate_list(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
    canonical: bool,
) -> tuple[tuple[int, int], ...]:
    values = _require_list(name, value)
    if not values:
        raise MotifTaxonomyContractV1Error(f"{name} must be nonempty")
    coordinates = tuple(
        _coordinate(
            f"{name}[{index}]",
            item,
            width=width,
            height=height,
        )
        for index, item in enumerate(values)
    )
    if len(set(coordinates)) != len(coordinates):
        raise MotifTaxonomyContractV1Error(f"{name} contains duplicates")
    if canonical and coordinates != tuple(sorted(coordinates)):
        raise MotifTaxonomyContractV1Error(f"{name} is not canonical")
    return coordinates


def _edge_list(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
) -> tuple[tuple[tuple[int, int], tuple[int, int]], ...]:
    values = _require_list(name, value)
    if not values:
        raise MotifTaxonomyContractV1Error(f"{name} must be nonempty")
    edges = tuple(
        _edge(
            f"{name}[{index}]",
            item,
            width=width,
            height=height,
        )
        for index, item in enumerate(values)
    )
    if len(set(edges)) != len(edges):
        raise MotifTaxonomyContractV1Error(f"{name} contains duplicate edges")
    if edges != tuple(sorted(edges)):
        raise MotifTaxonomyContractV1Error(f"{name} is not canonical")
    return edges


def _path(
    name: str,
    value: object,
    *,
    width: int,
    height: int,
) -> tuple[tuple[int, int], ...]:
    path = _coordinate_list(
        name,
        value,
        width=width,
        height=height,
        canonical=False,
    )
    if len(path) < 2:
        raise MotifTaxonomyContractV1Error(f"{name} has no edge")
    _path_edges(path)
    return path


def _path_edges(
    path: tuple[tuple[int, int], ...],
) -> frozenset[tuple[tuple[int, int], tuple[int, int]]]:
    edges = tuple(zip(path, path[1:]))
    if any(
        abs(source[0] - target[0]) + abs(source[1] - target[1]) != 1
        for source, target in edges
    ):
        raise MotifTaxonomyContractV1Error(
            "declared path contains a nonunit directed edge"
        )
    if len(set(edges)) != len(edges):
        raise MotifTaxonomyContractV1Error("declared path repeats an edge")
    return frozenset(edges)


def _tree_facts(
    *,
    name: str,
    source: tuple[int, int],
    remotes: tuple[tuple[int, int], ...],
    edges: tuple[tuple[tuple[int, int], tuple[int, int]], ...],
) -> dict[str, object]:
    indegree: Counter[tuple[int, int]] = Counter()
    outdegree: Counter[tuple[int, int]] = Counter()
    children: dict[tuple[int, int], list[tuple[int, int]]] = {}
    nodes = {source, *remotes}
    for sender, receiver in edges:
        indegree[receiver] += 1
        outdegree[sender] += 1
        children.setdefault(sender, []).append(receiver)
        nodes.update((sender, receiver))
    if source in remotes or indegree[source] != 0:
        raise MotifTaxonomyContractV1Error(f"{name} has an invalid root")
    if any(indegree[node] != 1 for node in nodes if node != source):
        raise MotifTaxonomyContractV1Error(f"{name} is not an arborescence")
    if len(edges) != len(nodes) - 1:
        raise MotifTaxonomyContractV1Error(
            f"{name} has the wrong arborescence edge count"
        )
    depths = {source: 0}
    frontier = deque((source,))
    while frontier:
        sender = frontier.popleft()
        for receiver in sorted(children.get(sender, ())):
            if receiver in depths:
                raise MotifTaxonomyContractV1Error(f"{name} contains a cycle")
            depths[receiver] = depths[sender] + 1
            frontier.append(receiver)
    if set(depths) != nodes or not set(remotes).issubset(depths):
        raise MotifTaxonomyContractV1Error(f"{name} is not fully reachable")
    return {
        "nodes": frozenset(nodes),
        "edges": frozenset(edges),
        "depths": depths,
        "outdegree": outdegree,
        "branch_excess": sum(max(0, degree - 1) for degree in outdegree.values()),
    }


def _parse_source_motif(record: object) -> dict[str, object]:
    _require_json_native("source motif", record)
    top = _require_dict("source motif", record, _TOP_LEVEL_SOURCE_KEYS)
    if (
        top["schema"] != SOURCE_MOTIF_SCHEMA
        or type(top["version"]) is not int
        or top["version"] != SOURCE_MOTIF_VERSION
        or top["contract_id"] != SOURCE_MOTIF_CONTRACT_ID
    ):
        raise MotifTaxonomyContractV1Error("source motif identity differs from v1")
    motif = top["motif"]
    if type(motif) is not str or motif not in MOTIF_ORDER:
        raise MotifTaxonomyContractV1Error("source motif is not registered")
    if top["template_id"] != f"a2-cp-v3-{motif}-core-v1":
        raise MotifTaxonomyContractV1Error("source template ID differs from motif")

    dimensions = _require_dict(
        "source dimensions",
        top["template_dimensions"],
        frozenset({"width", "height"}),
    )
    width = _require_positive_int("source width", dimensions["width"])
    height = _require_positive_int("source height", dimensions["height"])
    remote_count = _require_positive_int(
        "source remote count",
        top["minimum_remote_terminals_per_value"],
    )

    focal_values = _require_list("source focal trees", top["focal_trees"], 2)
    trees = []
    for role, focal_value in enumerate(focal_values):
        focal = _require_dict(
            f"source focal tree {role}",
            focal_value,
            _TREE_KEYS,
        )
        if (
            type(focal["semantic_role_ordinal"]) is not int
            or focal["semantic_role_ordinal"] != role
        ):
            raise MotifTaxonomyContractV1Error(
                "source focal semantic roles are not exactly 0,1"
            )
        source = _coordinate(
            f"source focal tree {role}.source",
            focal["source"],
            width=width,
            height=height,
        )
        remotes = _coordinate_list(
            f"source focal tree {role}.remote_terminals",
            focal["remote_terminals"],
            width=width,
            height=height,
            canonical=True,
        )
        if len(remotes) != remote_count:
            raise MotifTaxonomyContractV1Error(
                "source remote count differs from template arity"
            )
        choice_facts = []
        for choice_name, field in (
            ("incumbent", "incumbent_edges"),
            ("alternative", "alternative_edges"),
        ):
            edges = _edge_list(
                f"source focal tree {role}.{field}",
                focal[field],
                width=width,
                height=height,
            )
            choice_facts.append(
                _tree_facts(
                    name=f"source focal tree {role}.{choice_name}",
                    source=source,
                    remotes=remotes,
                    edges=edges,
                )
            )
        if choice_facts[0]["edges"] == choice_facts[1]["edges"]:
            raise MotifTaxonomyContractV1Error(
                "source alternative equals its incumbent"
            )
        trees.append(
            {
                "source": source,
                "remotes": remotes,
                "choices": tuple(choice_facts),
            }
        )

    pressure_edges = _edge_list(
        "source pressure edges",
        top["pressure_edges"],
        width=width,
        height=height,
    )
    focal_edge_union = {
        edge for tree in trees for choice in tree["choices"] for edge in choice["edges"]
    }
    if not set(pressure_edges).issubset(focal_edge_union):
        raise MotifTaxonomyContractV1Error(
            "source pressure edge is absent from focal trees"
        )

    _require_dict(
        "source witness",
        top["witness"],
        _WITNESS_KEYS[motif],
    )
    decisions = _require_dict(
        "source protocol decisions",
        top["protocol_decisions"],
        _PROTOCOL_DECISION_KEYS,
    )
    if (
        decisions["motif_promises_objective_improvement"] is not False
        or decisions["hotspot_fixed_background_vector_binding_required"] is not True
        or decisions["hotspot_state_order"] != list(STATE_ORDER)
    ):
        raise MotifTaxonomyContractV1Error(
            "source protocol decisions violate the outcome-free v1 boundary"
        )
    embedding = _require_dict(
        "source embedding scope",
        top["embedding_scope"],
        _EMBEDDING_KEYS,
    )
    if embedding["scope"] != "normative-focal-core-template-v1":
        raise MotifTaxonomyContractV1Error("source embedding scope differs from v1")
    for field in (
        "full_axis_embedding_constructed",
        "background_placement_constructed",
        "candidate_family_presence_proved",
        "finite_coordinate_domain_frozen",
    ):
        if embedding[field] is not False:
            raise MotifTaxonomyContractV1Error(
                f"source embedding flag {field} must remain false"
            )
    for field in (
        "schedule_constructed",
        "optimizer_executed",
        "simulator_or_device_used",
        "evidence_eligible",
    ):
        if top[field] is not False:
            raise MotifTaxonomyContractV1Error(
                f"source activation flag {field} must remain false"
            )

    return {
        "motif": motif,
        "template_id": top["template_id"],
        "width": width,
        "height": height,
        "remote_count": remote_count,
        "trees": tuple(trees),
        "pressure_edges": tuple(pressure_edges),
        "witness": top["witness"],
        "source_sha256": _sha256(top),
    }


def _selected_edges(
    parsed: dict[str, object],
    state: tuple[int, int],
) -> tuple[frozenset[object], frozenset[object]]:
    trees = parsed["trees"]
    return (
        trees[0]["choices"][state[0]]["edges"],
        trees[1]["choices"][state[1]]["edges"],
    )


def _edge_tensor(
    parsed: dict[str, object],
    channels: tuple[tuple[tuple[int, int], tuple[int, int]], ...],
) -> tuple[tuple[int, ...], ...]:
    return tuple(
        tuple(
            sum(channel in role_edges for role_edges in edges) for channel in channels
        )
        for state in _STATE_CHOICES
        for edges in (_selected_edges(parsed, state),)
    )


def _path_tensor(
    parsed: dict[str, object],
    paths: tuple[tuple[tuple[int, int], ...], ...],
) -> tuple[tuple[int, ...], ...]:
    channel_edges = tuple(_path_edges(path) for path in paths)
    return tuple(
        tuple(
            sum(path_edges.issubset(role_edges) for role_edges in edges)
            for path_edges in channel_edges
        )
        for state in _STATE_CHOICES
        for edges in (_selected_edges(parsed, state),)
    )


def _root_to_target_path(
    tree: dict[str, object],
    target: tuple[int, int],
) -> tuple[tuple[int, int], ...]:
    source = tree["source"]
    children: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for sender, receiver in tree["edges"]:
        children.setdefault(sender, []).append(receiver)
    parent = {source: None}
    frontier = deque((source,))
    while frontier:
        sender = frontier.popleft()
        for receiver in sorted(children.get(sender, ())):
            parent[receiver] = sender
            frontier.append(receiver)
    if target not in parent:
        raise MotifTaxonomyContractV1Error("trunk movable remote is unreachable")
    reverse_path = []
    cursor = target
    while cursor is not None:
        reverse_path.append(cursor)
        cursor = parent[cursor]
    return tuple(reversed(reverse_path))


def _branch_attachment(
    *,
    tree: dict[str, object],
    trunk: tuple[tuple[int, int], ...],
    movable_remote: tuple[int, int],
) -> tuple[int, int]:
    path = _root_to_target_path(tree, movable_remote)
    shared_prefix = 0
    while (
        shared_prefix < len(path)
        and shared_prefix < len(trunk)
        and path[shared_prefix] == trunk[shared_prefix]
    ):
        shared_prefix += 1
    if shared_prefix == 0 or shared_prefix == len(path):
        raise MotifTaxonomyContractV1Error(
            "movable branch has no exact off-trunk attachment"
        )
    attachment = path[shared_prefix - 1]
    if any(vertex in trunk for vertex in path[shared_prefix:]):
        raise MotifTaxonomyContractV1Error("movable branch rejoins the common trunk")
    return attachment


def _trunk_tensor(
    parsed: dict[str, object],
    *,
    width: int,
    height: int,
) -> tuple[tuple[tuple[int, ...], ...], tuple[str, ...]]:
    witness = parsed["witness"]
    trunk = _path(
        "trunk witness.common_directed_trunk",
        witness["common_directed_trunk"],
        width=width,
        height=height,
    )
    fixed_remote = _coordinate(
        "trunk witness.fixed_remote_beyond_trunk",
        witness["fixed_remote_beyond_trunk"],
        width=width,
        height=height,
    )
    attachment_points = _coordinate_list(
        "trunk witness.attachment_points",
        witness["attachment_points"],
        width=width,
        height=height,
        canonical=False,
    )
    if len(attachment_points) != 2 or attachment_points[0] == attachment_points[1]:
        raise MotifTaxonomyContractV1Error(
            "trunk must declare two distinct attachment channels"
        )
    trunk_edges = _path_edges(trunk)
    assignment = []
    for role, tree in enumerate(parsed["trees"]):
        if fixed_remote not in tree["remotes"]:
            raise MotifTaxonomyContractV1Error(
                "trunk fixed remote is not common to both roles"
            )
        movable = tuple(remote for remote in tree["remotes"] if remote != fixed_remote)
        if len(movable) != 1:
            raise MotifTaxonomyContractV1Error(
                "trunk role does not have exactly one movable remote"
            )
        role_assignment = []
        for choice in tree["choices"]:
            if not trunk_edges.issubset(choice["edges"]):
                raise MotifTaxonomyContractV1Error(
                    "trunk choice omits a common directed trunk edge"
                )
            attachment = _branch_attachment(
                tree={
                    "source": tree["source"],
                    "edges": choice["edges"],
                },
                trunk=trunk,
                movable_remote=movable[0],
            )
            if attachment not in attachment_points:
                raise MotifTaxonomyContractV1Error(
                    "trunk branch uses an undeclared attachment"
                )
            role_assignment.append(attachment_points.index(attachment))
        assignment.append(tuple(role_assignment))
    tensor = tuple(
        tuple(
            sum(assignment[role][state[role]] == channel for role in range(2))
            for channel in range(2)
        )
        for state in _STATE_CHOICES
    )
    expected_incumbent = [
        list(attachment_points[assignment[role][0]]) for role in range(2)
    ]
    expected_alternative = [
        list(attachment_points[assignment[role][1]]) for role in range(2)
    ]
    _require_exact_value(
        "trunk incumbent attachment witness",
        witness["incumbent_branch_point_by_role"],
        expected_incumbent,
    )
    _require_exact_value(
        "trunk alternative attachment witness",
        witness["alternative_branch_point_by_role"],
        expected_alternative,
    )
    return tensor, tuple(
        f"attachment:{point[0]},{point[1]}" for point in attachment_points
    )


def _channels(
    parsed: dict[str, object],
) -> tuple[tuple[tuple[int, ...], ...], tuple[str, ...]]:
    motif = parsed["motif"]
    width = parsed["width"]
    height = parsed["height"]
    witness = parsed["witness"]
    if motif == "packing-shared-detour":
        path = _path(
            "packing witness.shared_alternative_path",
            witness["shared_alternative_path"],
            width=width,
            height=height,
        )
        path_edges = _path_edges(path)
        shared_incumbent_edge = _edge(
            "packing witness.shared_incumbent_edge",
            witness["shared_incumbent_edge"],
            width=width,
            height=height,
        )
        common_remote = _coordinate(
            "packing witness.common_remote_terminal",
            witness["common_remote_terminal"],
            width=width,
            height=height,
        )
        _require_exact_value(
            "packing signature",
            witness["signature_id"],
            PACKING_SIGNATURE_ID,
        )
        _require_exact_value(
            "packing state order",
            witness["state_order"],
            list(STATE_ORDER),
        )
        if any(tree["remotes"] != (common_remote,) for tree in parsed["trees"]):
            raise MotifTaxonomyContractV1Error(
                "packing common remote witness differs from focal trees"
            )
        if frozenset(parsed["pressure_edges"]) != path_edges:
            raise MotifTaxonomyContractV1Error(
                "packing pressure edges differ from the shared alternative path"
            )
        tensor = _path_tensor(parsed, (path,))
        selected = tuple(_selected_edges(parsed, state) for state in _STATE_CHOICES)
        intersections = tuple(role_edges[0] & role_edges[1] for role_edges in selected)
        if intersections != (
            frozenset((shared_incumbent_edge,)),
            frozenset(),
            frozenset(),
            path_edges,
        ):
            raise MotifTaxonomyContractV1Error(
                "packing incumbent/alternative overlap anatomy differs from v1"
            )
        directed_shared_counts = [len(intersection) for intersection in intersections]
        total_focal_counts = [
            len(role_edges[0]) + len(role_edges[1]) for role_edges in selected
        ]
        _require_exact_value(
            "packing shared-path witness",
            witness["expected_shared_path_role_loads"],
            [row[0] for row in tensor],
        )
        _require_exact_value(
            "packing directed-overlap witness",
            witness["expected_directed_shared_edge_counts"],
            directed_shared_counts,
        )
        _require_exact_value(
            "packing total-edge witness",
            witness["expected_total_focal_edge_counts"],
            total_focal_counts,
        )
        return tensor, ("shared-alternative-path",)
    if motif == "cut-exchange":
        values = _require_list(
            "cut witness.incumbent_crossing_edge_by_role",
            witness["incumbent_crossing_edge_by_role"],
            2,
        )
        channels = tuple(
            _edge(
                f"cut channel {index}",
                value,
                width=width,
                height=height,
            )
            for index, value in enumerate(values)
        )
        return _edge_tensor(parsed, channels), _edge_channel_ids(channels)
    if motif == "causal-path-release":
        path = _path(
            "causal witness.shared_incumbent_path",
            witness["shared_incumbent_path"],
            width=width,
            height=height,
        )
        channels = tuple(zip(path, path[1:]))
        return _edge_tensor(parsed, channels), _edge_channel_ids(channels)
    if motif == "hotspot-transfer":
        values = _require_list(
            "hotspot witness.hotspot_edges",
            witness["hotspot_edges"],
            2,
        )
        channels = tuple(
            _edge(
                f"hotspot channel {index}",
                value,
                width=width,
                height=height,
            )
            for index, value in enumerate(values)
        )
        tensor = _edge_tensor(parsed, channels)
        _require_exact_value(
            "hotspot load witness",
            witness["expected_directed_edge_loads"],
            [list(row) for row in tensor],
        )
        _require_exact_value(
            "hotspot peak witness",
            witness["expected_peak_focal_loads"],
            [max(row) for row in tensor],
        )
        if witness["fixed_background_vector_binding_required"] is not True:
            raise MotifTaxonomyContractV1Error(
                "hotspot background vector binding must remain required"
            )
        return tensor, _edge_channel_ids(channels)
    if motif == "multicast-trunk-attachment":
        tensor, channel_ids = _trunk_tensor(
            parsed,
            width=width,
            height=height,
        )
        _require_exact_value(
            "trunk attachment-load witness",
            witness["expected_attachment_loads"],
            [list(row) for row in tensor],
        )
        return tensor, channel_ids
    if motif == "crossing-swap":
        values = _require_list(
            "crossing witness.incumbent_suffix_path_by_role",
            witness["incumbent_suffix_path_by_role"],
            2,
        )
        paths = tuple(
            _path(
                f"crossing suffix path {index}",
                value,
                width=width,
                height=height,
            )
            for index, value in enumerate(values)
        )
        return _path_tensor(parsed, paths), tuple(
            f"suffix-path:{index}" for index in range(2)
        )
    if motif in ("disjoint-additive", "symmetric-decoy"):
        channels = parsed["pressure_edges"]
        return _edge_tensor(parsed, channels), _edge_channel_ids(channels)
    raise AssertionError("registered motif has no channel extractor")


def _edge_channel_ids(
    channels: tuple[tuple[tuple[int, int], tuple[int, int]], ...],
) -> tuple[str, ...]:
    return tuple(
        f"edge:{source[0]},{source[1]}->{target[0]},{target[1]}"
        for source, target in channels
    )


def _realized_dimensions(action: str, width: int, height: int) -> tuple[int, int]:
    if action in ("rotate-90", "rotate-270", "transpose-main", "transpose-anti"):
        return height, width
    return width, height


def _map_coordinate(
    action: str,
    width: int,
    height: int,
    coordinate: tuple[int, int],
) -> tuple[int, int]:
    x, y = coordinate
    if action == "identity":
        return x, y
    if action == "rotate-90":
        return height - 1 - y, x
    if action == "rotate-180":
        return width - 1 - x, height - 1 - y
    if action == "rotate-270":
        return y, width - 1 - x
    if action == "mirror-x":
        return width - 1 - x, y
    if action == "mirror-y":
        return x, height - 1 - y
    if action == "transpose-main":
        return y, x
    if action == "transpose-anti":
        return height - 1 - y, width - 1 - x
    raise AssertionError("unknown canonical-shape action")


def _coordinate_record(coordinate: tuple[int, int]) -> list[int]:
    return [coordinate[0], coordinate[1]]


def _edge_record(
    edge: tuple[tuple[int, int], tuple[int, int]],
) -> list[list[int]]:
    return [_coordinate_record(edge[0]), _coordinate_record(edge[1])]


def _shape_record(
    parsed: dict[str, object],
    *,
    action: str,
    swap_roles: bool,
) -> dict[str, object]:
    width = parsed["width"]
    height = parsed["height"]
    realized_width, realized_height = _realized_dimensions(action, width, height)

    def map_coordinate(coordinate: tuple[int, int]) -> tuple[int, int]:
        return _map_coordinate(action, width, height, coordinate)

    order = (1, 0) if swap_roles else (0, 1)
    trees = []
    for role in order:
        tree = parsed["trees"][role]
        choices = []
        for choice in tree["choices"]:
            edges = tuple(
                sorted(
                    (map_coordinate(source), map_coordinate(target))
                    for source, target in choice["edges"]
                )
            )
            choices.append([_edge_record(edge) for edge in edges])
        trees.append(
            {
                "source": _coordinate_record(map_coordinate(tree["source"])),
                "remote_terminals": [
                    _coordinate_record(coordinate)
                    for coordinate in sorted(map(map_coordinate, tree["remotes"]))
                ],
                "incumbent_edges": choices[0],
                "alternative_edges": choices[1],
            }
        )
    pressure_edges = tuple(
        sorted(
            (map_coordinate(source), map_coordinate(target))
            for source, target in parsed["pressure_edges"]
        )
    )
    return {
        "dimensions": [realized_width, realized_height],
        "focal_trees": trees,
        "pressure_edges": [_edge_record(edge) for edge in pressure_edges],
    }


def _canonical_shape(parsed: dict[str, object]) -> dict[str, object]:
    candidates = [
        _shape_record(parsed, action=action, swap_roles=swap_roles)
        for action in _ACTIONS
        for swap_roles in (False, True)
    ]
    return min(candidates, key=_canonical_bytes)


def _automorphism_facts(parsed: dict[str, object]) -> tuple[int, bool]:
    identity_shape = _shape_record(
        parsed,
        action="identity",
        swap_roles=False,
    )
    count = 0
    role_swap_exists = False
    for action in _ACTIONS:
        if _realized_dimensions(action, parsed["width"], parsed["height"]) != (
            parsed["width"],
            parsed["height"],
        ):
            continue
        for swap_roles in (False, True):
            if (
                _shape_record(
                    parsed,
                    action=action,
                    swap_roles=swap_roles,
                )
                == identity_shape
            ):
                count += 1
                role_swap_exists = role_swap_exists or swap_roles
    if count < 1:
        raise AssertionError("identity must be a shape automorphism")
    return count, role_swap_exists


def _topology_memberships(
    parsed: dict[str, object],
    *,
    role_swap_automorphism: bool,
) -> tuple[str, ...]:
    branch_excesses = [
        choice["branch_excess"]
        for tree in parsed["trees"]
        for choice in tree["choices"]
    ]
    all_path_only = all(value == 0 for value in branch_excesses)
    source_coincidence = parsed["trees"][0]["source"] == parsed["trees"][1]["source"]
    common_remote = bool(
        set(parsed["trees"][0]["remotes"]) & set(parsed["trees"][1]["remotes"])
    )
    vertex_disjoint = all(
        not (
            parsed["trees"][0]["choices"][state[0]]["nodes"]
            & parsed["trees"][1]["choices"][state[1]]["nodes"]
        )
        for state in _STATE_CHOICES
    )
    directed_edge_sharing = any(
        bool(edges[0] & edges[1])
        for state in _STATE_CHOICES
        for edges in (_selected_edges(parsed, state),)
    )
    predicates = {
        TOPOLOGY_ROOT: True,
        "path-only": all_path_only,
        "branched-multicast": not all_path_only,
        "coincident-source": source_coincidence,
        "common-remote": common_remote,
        "all-state-role-vertex-disjoint": vertex_disjoint,
        "some-state-directed-edge-sharing": directed_edge_sharing,
        "state-preserving-role-swap-grid-automorphism": role_swap_automorphism,
    }
    return tuple(
        class_id for class_id, _parents in TOPOLOGY_NODE_SPECS if predicates[class_id]
    )


def _control_memberships(motif: str) -> tuple[str, ...]:
    memberships = [CONTROL_ROOT]
    if motif == "symmetric-decoy":
        memberships.append("automorphic-local-feature-tie-control")
    return tuple(memberships)


def _transition_equality(
    tensor: tuple[tuple[int, ...], ...],
) -> list[list[int]]:
    groups: list[list[int]] = []
    for state_index, row in enumerate(tensor):
        for group in groups:
            if tensor[group[0]] == row:
                group.append(state_index)
                break
        else:
            groups.append([state_index])
    return groups


def _nuisance_values(
    parsed: dict[str, object],
    *,
    tensor: tuple[tuple[int, ...], ...],
    automorphism_count: int,
) -> dict[str, object]:
    trees = parsed["trees"]
    active_vertices = {
        vertex
        for tree in trees
        for choice in tree["choices"]
        for vertex in choice["nodes"]
    }
    terminal_distances = sorted(
        abs(tree["source"][0] - remote[0]) + abs(tree["source"][1] - remote[1])
        for tree in trees
        for remote in tree["remotes"]
    )
    return {
        "mesh_dimensions": [parsed["width"], parsed["height"]],
        "mesh_area": parsed["width"] * parsed["height"],
        "active_vertex_count": len(active_vertices),
        "terminal_distance_multiset": terminal_distances,
        "remote_terminal_count": parsed["remote_count"],
        "source_coincidence": trees[0]["source"] == trees[1]["source"],
        "common_terminal_coincidence": bool(
            set(trees[0]["remotes"]) & set(trees[1]["remotes"])
        ),
        "i_a_edge_count_vector": [
            [len(choice["edges"]) for choice in tree["choices"]] for tree in trees
        ],
        "symmetric_difference_edge_count": [
            len(tree["choices"][0]["edges"] ^ tree["choices"][1]["edges"])
            for tree in trees
        ],
        "designated_h_unit_count": len(parsed["pressure_edges"]),
        "branch_excess": [
            [choice["branch_excess"] for choice in tree["choices"]] for tree in trees
        ],
        "transition_tensor_equality": _transition_equality(tensor),
        "automorphism_count": automorphism_count,
    }


def _fingerprint_from_parsed(parsed: dict[str, object]) -> dict[str, object]:
    motif = parsed["motif"]
    tensor, channel_ids = _channels(parsed)
    expected_tensor = EXPECTED_CHANNEL_TENSORS[motif]
    if tensor != expected_tensor:
        raise MotifTaxonomyContractV1Error(
            f"{motif} four-state channel tensor differs from v1"
        )
    canonical_shape = _canonical_shape(parsed)
    automorphism_count, role_swap_automorphism = _automorphism_facts(parsed)
    topology_memberships = _topology_memberships(
        parsed,
        role_swap_automorphism=role_swap_automorphism,
    )
    nuisance_values = _nuisance_values(
        parsed,
        tensor=tensor,
        automorphism_count=automorphism_count,
    )
    body = {
        "motif": motif,
        "source_template_id": parsed["template_id"],
        "source_template_sha256": parsed["source_sha256"],
        "primitive_id": _PRIMITIVE_BY_MOTIF[motif],
        "channel_kind": CHANNEL_KIND_BY_MOTIF[motif],
        "channel_ids": list(channel_ids),
        "four_state_channel_tensor": [list(row) for row in tensor],
        "shareable_channel_count": sum(
            any(row[column] >= 2 for row in tensor) for column in range(len(tensor[0]))
        ),
        "canonical_shape": canonical_shape,
        "canonical_shape_sha256": _sha256(canonical_shape),
        "mechanism_class_ids": list(_MECHANISM_MEMBERSHIPS[motif]),
        "topology_class_ids": list(topology_memberships),
        "control_class_ids": list(_control_memberships(motif)),
        "nuisance_vector": [
            {"field_id": field_id, "value": nuisance_values[field_id]}
            for field_id, _status in NUISANCE_FIELD_SPECS
        ],
    }
    return {**body, "fingerprint_sha256": _sha256(body)}


def motif_structural_fingerprint_v1(
    motif_record: object,
) -> dict[str, object]:
    """Derive one source-bound, outcome-free structural fingerprint."""

    return _fingerprint_from_parsed(_parse_source_motif(motif_record))


def _hierarchy_record(
    *,
    hierarchy_id: str,
    root_id: str,
    node_specs: tuple[tuple[str, tuple[str, ...]], ...],
    fingerprints: tuple[dict[str, object], ...],
    membership_field: str,
) -> dict[str, object]:
    nodes = []
    for class_id, parent_ids in node_specs:
        members = [
            fingerprint["motif"]
            for fingerprint in fingerprints
            if class_id in fingerprint[membership_field]
        ]
        nodes.append(
            {
                "class_id": class_id,
                "parent_ids": list(parent_ids),
                "member_motifs": members,
            }
        )
    return {
        "hierarchy_id": hierarchy_id,
        "root_id": root_id,
        "nodes": nodes,
    }


def _shared_memberships(
    left: dict[str, object],
    right: dict[str, object],
    *,
    field: str,
    order: tuple[str, ...],
    root_id: str,
) -> list[str]:
    shared = set(left[field]) & set(right[field])
    if left["motif"] != right["motif"]:
        shared.discard(root_id)
    return [class_id for class_id in order if class_id in shared]


def _nuisance_map(fingerprint: dict[str, object]) -> dict[str, object]:
    return {item["field_id"]: item["value"] for item in fingerprint["nuisance_vector"]}


def _overlap_cell(
    left: dict[str, object],
    right: dict[str, object],
) -> dict[str, object]:
    left_nuisance = _nuisance_map(left)
    right_nuisance = _nuisance_map(right)
    equal_nuisance = [
        field_id
        for field_id, _status in NUISANCE_FIELD_SPECS
        if left_nuisance[field_id] == right_nuisance[field_id]
    ]
    different_nuisance = [
        field_id
        for field_id, _status in NUISANCE_FIELD_SPECS
        if left_nuisance[field_id] != right_nuisance[field_id]
    ]
    return {
        "left_motif": left["motif"],
        "right_motif": right["motif"],
        "same_primitive": left["primitive_id"] == right["primitive_id"],
        "canonical_shape_equal": (
            left["canonical_shape_sha256"] == right["canonical_shape_sha256"]
        ),
        "channel_kind_equal": left["channel_kind"] == right["channel_kind"],
        "channel_tensor_equal": (
            left["four_state_channel_tensor"] == right["four_state_channel_tensor"]
        ),
        "shared_mechanism_superclass_ids": _shared_memberships(
            left,
            right,
            field="mechanism_class_ids",
            order=tuple(class_id for class_id, _parents in MECHANISM_NODE_SPECS),
            root_id=MECHANISM_ROOT,
        ),
        "shared_topology_superclass_ids": _shared_memberships(
            left,
            right,
            field="topology_class_ids",
            order=tuple(class_id for class_id, _parents in TOPOLOGY_NODE_SPECS),
            root_id=TOPOLOGY_ROOT,
        ),
        "shared_control_superclass_ids": _shared_memberships(
            left,
            right,
            field="control_class_ids",
            order=tuple(class_id for class_id, _parents in CONTROL_NODE_SPECS),
            root_id=CONTROL_ROOT,
        ),
        "equal_nuisance_field_ids": equal_nuisance,
        "different_nuisance_field_ids": different_nuisance,
    }


def _parse_source_set(motif_records: object) -> tuple[dict[str, object], ...]:
    records = _require_list("motif record set", motif_records, len(MOTIF_ORDER))
    parsed_by_motif: dict[str, dict[str, object]] = {}
    for index, record in enumerate(records):
        parsed = _parse_source_motif(record)
        motif = parsed["motif"]
        if motif in parsed_by_motif:
            raise MotifTaxonomyContractV1Error(
                f"duplicate motif record at input index {index}"
            )
        parsed_by_motif[motif] = parsed
    if set(parsed_by_motif) != set(MOTIF_ORDER):
        raise MotifTaxonomyContractV1Error(
            "motif record set does not contain the exact registry"
        )
    return tuple(parsed_by_motif[motif] for motif in MOTIF_ORDER)


def _taxonomy_record(motif_records: object) -> dict[str, object]:
    parsed_records = _parse_source_set(motif_records)
    fingerprints = tuple(_fingerprint_from_parsed(parsed) for parsed in parsed_records)
    source_bindings = [
        {
            "motif": fingerprint["motif"],
            "template_id": fingerprint["source_template_id"],
            "template_sha256": fingerprint["source_template_sha256"],
        }
        for fingerprint in fingerprints
    ]
    mechanism = _hierarchy_record(
        hierarchy_id="mechanism-dag-v1",
        root_id=MECHANISM_ROOT,
        node_specs=MECHANISM_NODE_SPECS,
        fingerprints=fingerprints,
        membership_field="mechanism_class_ids",
    )
    topology = _hierarchy_record(
        hierarchy_id="topology-overlap-hierarchy-v1",
        root_id=TOPOLOGY_ROOT,
        node_specs=TOPOLOGY_NODE_SPECS,
        fingerprints=fingerprints,
        membership_field="topology_class_ids",
    )
    control = _hierarchy_record(
        hierarchy_id="orthogonal-control-hierarchy-v1",
        root_id=CONTROL_ROOT,
        node_specs=CONTROL_NODE_SPECS,
        fingerprints=fingerprints,
        membership_field="control_class_ids",
    )
    return {
        "schema": TAXONOMY_SCHEMA,
        "version": TAXONOMY_VERSION,
        "contract_id": TAXONOMY_CONTRACT_ID,
        "motif_order": list(MOTIF_ORDER),
        "state_order": list(STATE_ORDER),
        "source_scope": "passed-json-native-normative-focal-core-records-only-v1",
        "source_template_bindings": source_bindings,
        "source_template_set_sha256": _sha256(source_bindings),
        "hierarchies": {
            "mechanism": mechanism,
            "topology": topology,
            "control": control,
        },
        "nuisance_status_semantics": dict(NUISANCE_STATUS_SEMANTICS),
        "nuisance_registry": [
            {"field_id": field_id, "status": status}
            for field_id, status in NUISANCE_FIELD_SPECS
        ],
        "fingerprints": list(fingerprints),
        "overlap_matrix": [
            [_overlap_cell(left, right) for right in fingerprints]
            for left in fingerprints
        ],
        "claim_boundary": {
            "full_axis_embedding_constructed": False,
            "background_placement_constructed": False,
            "candidate_family_presence_proved": False,
            "schedule_constructed": False,
            "optimizer_executed": False,
            "simulator_used": False,
            "device_used": False,
            "outcome_observed": False,
            "evidence_eligible": False,
        },
    }


def motif_taxonomy_record_v1(
    motif_records: object,
) -> dict[str, object]:
    """Build the exact v1 registry in canonical motif order."""

    return _taxonomy_record(motif_records)


def validate_motif_taxonomy_record_v1(
    record: object,
    motif_records: object,
) -> None:
    """Reconstruct v1 from its source motifs and require exact equality."""

    _require_json_native("motif taxonomy", record)
    expected = _taxonomy_record(motif_records)
    _require_exact_value("motif taxonomy", record, expected)


def motif_taxonomy_bytes_v1(motif_records: object) -> bytes:
    """Return canonical ASCII JSON bytes for the source-bound v1 taxonomy."""

    return _canonical_bytes(_taxonomy_record(motif_records))


def motif_taxonomy_sha256_v1(motif_records: object) -> str:
    """Return the canonical digest of the source-bound v1 taxonomy."""

    return hashlib.sha256(motif_taxonomy_bytes_v1(motif_records)).hexdigest()
