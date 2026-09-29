"""Source-independent chemistry-occurrence foundation for Experiment 017.

This module freezes only exact, outcome-free geometry and graph semantics.  It
does not read C0 envelopes, construct real parent catalogs, generate null
replicates, run a compiler, inspect a simulator, or establish evidence.
"""

from __future__ import annotations

import hashlib
import json
import math


CONTRACT_VERSION = 1
CONTRACT_ID = "waferqeq-qeq-packing-occurrence-catalog-v1"
DOCUMENT_STATUS = "prefreeze-not-activated"

PLACEMENT_SCHEMA = "waferqeq.qeq-packing-rank-grid-placement"
D4_REGISTRY_SCHEMA = "waferqeq.qeq-packing-d4-placement-registry"
GRAPH_SCHEMA = "waferqeq.qeq-packing-simple-undirected-graph"
WITNESS_SCHEMA = "waferqeq.qeq-packing-suffix-witnesses"
METRIC_SCHEMA = "waferqeq.qeq-packing-occurrence-metrics"
CONTRACT_SCHEMA = "waferqeq.qeq-packing-occurrence-contract"

LIFT_ID = "ascending-atom-rank-near-square-row-major-v1"
MAX_ATOM_ID = (1 << 64) - 1

IDENTITY = "identity"
MIRROR_X = "mirror-x"
MIRROR_Y = "mirror-y"
ROTATE_180 = "rotate-180"
TRANSPOSE_MAIN = "transpose-main"
ROTATE_90_CLOCKWISE = "rotate-90-clockwise"
ROTATE_90_COUNTERCLOCKWISE = "rotate-90-counterclockwise"
TRANSPOSE_ANTI = "transpose-anti"

D4_ACTIONS = (
    IDENTITY,
    MIRROR_X,
    MIRROR_Y,
    ROTATE_180,
    TRANSPOSE_MAIN,
    ROTATE_90_CLOCKWISE,
    ROTATE_90_COUNTERCLOCKWISE,
    TRANSPOSE_ANTI,
)

_D4_INVERSES = {
    IDENTITY: IDENTITY,
    MIRROR_X: MIRROR_X,
    MIRROR_Y: MIRROR_Y,
    ROTATE_180: ROTATE_180,
    TRANSPOSE_MAIN: TRANSPOSE_MAIN,
    ROTATE_90_CLOCKWISE: ROTATE_90_COUNTERCLOCKWISE,
    ROTATE_90_COUNTERCLOCKWISE: ROTATE_90_CLOCKWISE,
    TRANSPOSE_ANTI: TRANSPOSE_ANTI,
}

ORIENTATION_IDS = (
    "vertical-u-to-v-north-suffix-east",
    "vertical-u-to-v-north-suffix-west",
    "vertical-u-to-v-south-suffix-east",
    "vertical-u-to-v-south-suffix-west",
    "horizontal-u-to-v-east-suffix-north",
    "horizontal-u-to-v-east-suffix-south",
    "horizontal-u-to-v-west-suffix-north",
    "horizontal-u-to-v-west-suffix-south",
)

ACTIVATION_REQUIRED_NULL_FIELDS = (
    "graph_null_replicate_count",
    "placement_null_replicate_count",
    "periodic_distance_bin_grid",
    "graph_swap_proposal_budget",
    "graph_swap_mixing_diagnostic",
    "graph_swap_mixing_floor",
    "domain_separated_seed_registry",
    "suffix_pair_fraction_practical_effect_floor",
    "suffix_edge_mass_practical_effect_floor",
)

Coordinate = tuple[int, int]
AtomCoordinate = tuple[int, Coordinate]
UndirectedEdge = tuple[int, int]
Adjacency = tuple[tuple[int, tuple[int, ...]], ...]


class ChemistryOccurrenceContractV1Error(ValueError):
    """Raised when an input violates the pre-C0 occurrence contract."""


def _fail(message: str) -> None:
    raise ChemistryOccurrenceContractV1Error(message)


def _validate_json_tree(value: object, *, path: str = "$") -> None:
    value_type = type(value)
    if value is None or value_type in (bool, int, str):
        return
    if value_type is list:
        for index, item in enumerate(value):
            _validate_json_tree(item, path=f"{path}[{index}]")
        return
    if value_type is dict:
        for key, item in value.items():  # type: ignore[union-attr]
            if type(key) is not str:
                _fail(f"{path} contains a non-string JSON object key")
            _validate_json_tree(item, path=f"{path}.{key}")
        return
    _fail(f"{path} contains a noncanonical JSON type")


def canonical_ascii_bytes_v1(record: object) -> bytes:
    """Return strict compact, sorted-key, ASCII JSON bytes."""

    _validate_json_tree(record)
    try:
        text = json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
        return text.encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise ChemistryOccurrenceContractV1Error(
            "record cannot be encoded as canonical ASCII JSON"
        ) from error


def canonical_sha256_v1(record: object) -> str:
    """Return the lowercase SHA-256 of canonical ASCII JSON bytes."""

    return hashlib.sha256(canonical_ascii_bytes_v1(record)).hexdigest()


def _claim_boundary_v1() -> dict[str, bool]:
    return {
        "real_parent_catalog_constructed": False,
        "c0_or_raw_chemistry_ingested": False,
        "source_exact_chemistry_occurrence_measured": False,
        "chemistry_enrichment_established": False,
        "matched_complete_tree_occurrence_established": False,
        "graph_null_constructed": False,
        "placement_null_constructed": False,
        "compiler_or_scheduler_used": False,
        "compiler_benefit_established": False,
        "fabric_simulator_used": False,
        "fabric_simulator_performance_established": False,
        "physical_wse3_used": False,
        "physical_wse3_performance_established": False,
        "chemistry_accuracy_established": False,
        "evidence_eligible": False,
    }


def _positive_atom_id(value: object, *, name: str) -> int:
    if type(value) is not int or not 1 <= value <= MAX_ATOM_ID:
        _fail(f"{name} must be a positive unsigned-64 atom ID")
    return value


def _canonical_atom_ids(atom_ids: object) -> tuple[int, ...]:
    if type(atom_ids) is not tuple or not atom_ids:
        _fail("atom_ids must be a nonempty exact tuple")
    checked = tuple(
        _positive_atom_id(value, name=f"atom_ids[{index}]")
        for index, value in enumerate(atom_ids)
    )
    if len(set(checked)) != len(checked):
        _fail("atom_ids must be unique")
    return tuple(sorted(checked))


def _action_id(value: object) -> str:
    if type(value) is not str or value not in D4_ACTIONS:
        _fail("action_id is not one of the eight registered D4 actions")
    return value


def _rank_grid_dimensions(atom_count: int) -> tuple[int, int]:
    if type(atom_count) is not int or atom_count <= 0:
        _fail("atom_count must be a positive exact integer")
    width = math.isqrt(atom_count)
    if width * width < atom_count:
        width += 1
    height = (atom_count + width - 1) // width
    return width, height


def _base_mapping(atom_ids: tuple[int, ...]) -> tuple[int, int, tuple[AtomCoordinate, ...]]:
    width, height = _rank_grid_dimensions(len(atom_ids))
    mapping = tuple(
        (atom_id, (index % width, index // width))
        for index, atom_id in enumerate(atom_ids)
    )
    return width, height, mapping


def _realized_dimensions(
    action_id: str,
    *,
    width: int,
    height: int,
) -> tuple[int, int]:
    if action_id in (
        TRANSPOSE_MAIN,
        ROTATE_90_CLOCKWISE,
        ROTATE_90_COUNTERCLOCKWISE,
        TRANSPOSE_ANTI,
    ):
        return height, width
    return width, height


def _map_coordinate(
    action_id: str,
    *,
    width: int,
    height: int,
    coordinate: Coordinate,
) -> Coordinate:
    x, y = coordinate
    if not (0 <= x < width and 0 <= y < height):
        raise AssertionError("internal coordinate lies outside its source mesh")
    if action_id == IDENTITY:
        return x, y
    if action_id == MIRROR_X:
        return width - 1 - x, y
    if action_id == MIRROR_Y:
        return x, height - 1 - y
    if action_id == ROTATE_180:
        return width - 1 - x, height - 1 - y
    if action_id == TRANSPOSE_MAIN:
        return y, x
    if action_id == ROTATE_90_CLOCKWISE:
        return height - 1 - y, x
    if action_id == ROTATE_90_COUNTERCLOCKWISE:
        return y, width - 1 - x
    if action_id == TRANSPOSE_ANTI:
        return height - 1 - y, width - 1 - x
    raise AssertionError("registered D4 action is not implemented")


def _map_placement(
    mapping: tuple[AtomCoordinate, ...],
    *,
    width: int,
    height: int,
    action_id: str,
) -> tuple[int, int, tuple[AtomCoordinate, ...]]:
    realized_width, realized_height = _realized_dimensions(
        action_id,
        width=width,
        height=height,
    )
    realized = tuple(
        (
            atom_id,
            _map_coordinate(
                action_id,
                width=width,
                height=height,
                coordinate=coordinate,
            ),
        )
        for atom_id, coordinate in mapping
    )
    if len({coordinate for _atom_id, coordinate in realized}) != len(realized):
        raise AssertionError("D4 action broke placement injectivity")
    if any(
        not (
            0 <= coordinate[0] < realized_width
            and 0 <= coordinate[1] < realized_height
        )
        for _atom_id, coordinate in realized
    ):
        raise AssertionError("D4 action produced an out-of-bounds coordinate")
    return realized_width, realized_height, realized


def _mapping_payload(
    *,
    width: int,
    height: int,
    mapping: tuple[AtomCoordinate, ...],
) -> dict[str, object]:
    return {
        "dimensions": {"width": width, "height": height},
        "atom_to_coordinate": [
            {"atom_id": atom_id, "coordinate": [coordinate[0], coordinate[1]]}
            for atom_id, coordinate in mapping
        ],
    }


def mapped_rank_grid_placement_record_v1(
    atom_ids: tuple[int, ...],
    *,
    action_id: str = IDENTITY,
) -> dict[str, object]:
    """Return one exact graph-blind rank-grid placement or D4 child."""

    canonical_ids = _canonical_atom_ids(atom_ids)
    action = _action_id(action_id)
    width, height, source_mapping = _base_mapping(canonical_ids)
    realized_width, realized_height, realized_mapping = _map_placement(
        source_mapping,
        width=width,
        height=height,
        action_id=action,
    )
    inverse = _D4_INVERSES[action]
    roundtrip_width, roundtrip_height, roundtrip_mapping = _map_placement(
        realized_mapping,
        width=realized_width,
        height=realized_height,
        action_id=inverse,
    )
    if (
        roundtrip_width != width
        or roundtrip_height != height
        or roundtrip_mapping != source_mapping
    ):
        raise AssertionError("D4 placement failed inverse roundtrip")
    source_payload = _mapping_payload(
        width=width,
        height=height,
        mapping=source_mapping,
    )
    realized_payload = _mapping_payload(
        width=realized_width,
        height=realized_height,
        mapping=realized_mapping,
    )
    return {
        "schema": PLACEMENT_SCHEMA,
        "version": CONTRACT_VERSION,
        "status": DOCUMENT_STATUS,
        "lift_id": LIFT_ID,
        "action_id": action,
        "inverse_action_id": inverse,
        "verification_child": action != IDENTITY,
        "independent_sample": False,
        "placement_reads_graph": False,
        "placement_reads_outcomes": False,
        "atom_ids": list(canonical_ids),
        "source_mapping": source_payload,
        "source_mapping_sha256": canonical_sha256_v1(source_payload),
        "realized_mapping": realized_payload,
        "realized_mapping_sha256": canonical_sha256_v1(realized_payload),
        "inverse_roundtrip_mapping_sha256": canonical_sha256_v1(
            _mapping_payload(
                width=roundtrip_width,
                height=roundtrip_height,
                mapping=roundtrip_mapping,
            )
        ),
        "inverse_roundtrip_equal": True,
        "one_atom_per_active_pe": True,
        "colocation_allowed": False,
        "device_footprint_claimed": False,
        "claim_boundary": _claim_boundary_v1(),
    }


def rank_grid_placement_record_v1(
    atom_ids: tuple[int, ...],
) -> dict[str, object]:
    """Return the identity graph-blind near-square rank-grid placement."""

    return mapped_rank_grid_placement_record_v1(atom_ids, action_id=IDENTITY)


def rank_grid_placement_bytes_v1(atom_ids: tuple[int, ...]) -> bytes:
    """Return canonical bytes for the primary rank-grid placement."""

    return canonical_ascii_bytes_v1(rank_grid_placement_record_v1(atom_ids))


def rank_grid_placement_sha256_v1(atom_ids: tuple[int, ...]) -> str:
    """Return the canonical primary-placement digest."""

    return hashlib.sha256(rank_grid_placement_bytes_v1(atom_ids)).hexdigest()


def d4_mapped_placement_registry_record_v1(
    atom_ids: tuple[int, ...],
) -> dict[str, object]:
    """Evaluate all eight D4 actions and canonically deduplicate mappings."""

    canonical_ids = _canonical_atom_ids(atom_ids)
    action_records: list[dict[str, object]] = []
    unique_records: list[dict[str, object]] = []
    representative_by_bytes: dict[bytes, str] = {}
    unique_index_by_action: dict[str, int] = {}

    for action in D4_ACTIONS:
        placement = mapped_rank_grid_placement_record_v1(
            canonical_ids,
            action_id=action,
        )
        realized_payload = placement["realized_mapping"]
        realized_bytes = canonical_ascii_bytes_v1(realized_payload)
        representative = representative_by_bytes.get(realized_bytes)
        if representative is None:
            representative = action
            representative_by_bytes[realized_bytes] = action
            unique_index_by_action[action] = len(unique_records)
            unique_records.append(
                {
                    "representative_action_id": action,
                    "equivalent_action_ids": [action],
                    "realized_mapping": realized_payload,
                    "realized_mapping_sha256": placement[
                        "realized_mapping_sha256"
                    ],
                }
            )
        else:
            unique_index = unique_index_by_action[representative]
            equivalent = unique_records[unique_index]["equivalent_action_ids"]
            if type(equivalent) is not list:
                raise AssertionError("internal D4 deduplication record is malformed")
            equivalent.append(action)
        action_records.append(
            {
                "action_id": action,
                "inverse_action_id": placement["inverse_action_id"],
                "canonical_representative_action_id": representative,
                "deduplicated": representative != action,
                "realized_mapping": realized_payload,
                "realized_mapping_sha256": placement["realized_mapping_sha256"],
                "inverse_roundtrip_equal": placement[
                    "inverse_roundtrip_equal"
                ],
            }
        )

    if len(action_records) != len(D4_ACTIONS):
        raise AssertionError("not every registered D4 action was evaluated")
    return {
        "schema": D4_REGISTRY_SCHEMA,
        "version": CONTRACT_VERSION,
        "status": DOCUMENT_STATUS,
        "lift_id": LIFT_ID,
        "action_order": list(D4_ACTIONS),
        "all_eight_actions_evaluated": True,
        "canonical_deduplication": (
            "source-dimension-and-atom-mapping-canonical-bytes-first-action-v1"
        ),
        "actions": action_records,
        "unique_placement_count": len(unique_records),
        "unique_placements": unique_records,
        "children_are_independent_samples": False,
        "children_are_null_replicates": False,
        "children_are_reseeded": False,
        "claim_boundary": _claim_boundary_v1(),
    }


def d4_mapped_placement_registry_bytes_v1(
    atom_ids: tuple[int, ...],
) -> bytes:
    """Return canonical bytes for the complete D4 mapping registry."""

    return canonical_ascii_bytes_v1(
        d4_mapped_placement_registry_record_v1(atom_ids)
    )


def d4_mapped_placement_registry_sha256_v1(
    atom_ids: tuple[int, ...],
) -> str:
    """Return the complete D4 mapping-registry digest."""

    return hashlib.sha256(
        d4_mapped_placement_registry_bytes_v1(atom_ids)
    ).hexdigest()


def _canonical_edges(
    atom_ids: tuple[int, ...],
    edges: object,
) -> tuple[UndirectedEdge, ...]:
    if type(edges) is not tuple:
        _fail("edges must be an exact tuple")
    atom_set = set(atom_ids)
    normalized: list[UndirectedEdge] = []
    for index, edge in enumerate(edges):
        if type(edge) is not tuple or len(edge) != 2:
            _fail(f"edges[{index}] must be an exact two-item tuple")
        left = _positive_atom_id(edge[0], name=f"edges[{index}][0]")
        right = _positive_atom_id(edge[1], name=f"edges[{index}][1]")
        if left == right:
            _fail("simple graph edges cannot be self loops")
        if left not in atom_set or right not in atom_set:
            _fail("edge endpoint is absent from atom_ids")
        normalized.append((min(left, right), max(left, right)))
    if len(set(normalized)) != len(normalized):
        _fail("simple graph edges must be unique after undirected normalization")
    return tuple(sorted(normalized))


def simple_undirected_adjacency_v1(
    atom_ids: tuple[int, ...],
    edges: tuple[tuple[int, int], ...],
) -> Adjacency:
    """Return exact sorted adjacency, retaining every isolated atom."""

    canonical_ids = _canonical_atom_ids(atom_ids)
    canonical_edges = _canonical_edges(canonical_ids, edges)
    neighbors: dict[int, set[int]] = {atom_id: set() for atom_id in canonical_ids}
    for left, right in canonical_edges:
        neighbors[left].add(right)
        neighbors[right].add(left)
    return tuple(
        (atom_id, tuple(sorted(neighbors[atom_id])))
        for atom_id in canonical_ids
    )


def simple_undirected_graph_record_v1(
    atom_ids: tuple[int, ...],
    edges: tuple[tuple[int, int], ...],
) -> dict[str, object]:
    """Return one canonical source-independent simple-graph record."""

    canonical_ids = _canonical_atom_ids(atom_ids)
    canonical_edges = _canonical_edges(canonical_ids, edges)
    adjacency = simple_undirected_adjacency_v1(
        canonical_ids,
        canonical_edges,
    )
    return {
        "schema": GRAPH_SCHEMA,
        "version": CONTRACT_VERSION,
        "status": DOCUMENT_STATUS,
        "atom_ids": list(canonical_ids),
        "atom_count": len(canonical_ids),
        "logical_pair_count": len(canonical_edges),
        "edges": [[left, right] for left, right in canonical_edges],
        "adjacency": [
            {
                "atom_id": atom_id,
                "neighbor_atom_ids": list(neighbor_ids),
            }
            for atom_id, neighbor_ids in adjacency
        ],
        "isolated_atoms_retained": True,
        "current_frame_only": True,
        "image_multiplicity_already_collapsed": True,
        "claim_boundary": _claim_boundary_v1(),
    }


def _unit_axis_path(start: Coordinate, end: Coordinate) -> tuple[Coordinate, ...]:
    start_x, start_y = start
    end_x, end_y = end
    if start_y == end_y and start_x != end_x:
        step = 1 if end_x > start_x else -1
        return tuple(
            (x, start_y)
            for x in range(start_x, end_x + step, step)
        )
    if start_x == end_x and start_y != end_y:
        step = 1 if end_y > start_y else -1
        return tuple(
            (start_x, y)
            for y in range(start_y, end_y + step, step)
        )
    raise AssertionError("suffix endpoints do not define a nonempty axis path")


def _passing_witness(
    *,
    source_lo: int,
    source_hi: int,
    terminal: int,
    coordinates: dict[int, Coordinate],
) -> tuple[tuple[object, ...], dict[str, object]] | None:
    x_u, y_u = coordinates[source_lo]
    x_v, y_v = coordinates[source_hi]
    x_w, y_w = coordinates[terminal]

    if (
        x_u == x_v
        and min(y_u, y_v) < y_w < max(y_u, y_v)
        and abs(x_w - x_u) >= 2
    ):
        dimension_order = "YX"
        bend = (x_u, y_w)
        source_direction = "north" if y_v > y_u else "south"
        suffix_direction = "east" if x_w > x_u else "west"
        orientation = (
            f"vertical-u-to-v-{source_direction}-suffix-{suffix_direction}"
        )
    elif (
        y_u == y_v
        and min(x_u, x_v) < x_w < max(x_u, x_v)
        and abs(y_w - y_u) >= 2
    ):
        dimension_order = "XY"
        bend = (x_w, y_u)
        source_direction = "east" if x_v > x_u else "west"
        suffix_direction = "north" if y_w > y_u else "south"
        orientation = (
            f"horizontal-u-to-v-{source_direction}-suffix-{suffix_direction}"
        )
    else:
        return None

    if orientation not in ORIENTATION_IDS:
        raise AssertionError("witness produced an unregistered orientation")
    path = _unit_axis_path(bend, (x_w, y_w))
    path_record = [[x, y] for x, y in path]
    path_bytes = canonical_ascii_bytes_v1(path_record)
    link_count = len(path) - 1
    if link_count < 2:
        raise AssertionError("passing predicate produced a short suffix")
    selection_key: tuple[object, ...] = (
        source_lo,
        source_hi,
        terminal,
        orientation,
        path_bytes,
    )
    witness = {
        "source_atom_lo": source_lo,
        "source_atom_hi": source_hi,
        "terminal_atom_id": terminal,
        "dimension_order": dimension_order,
        "normalized_orientation": orientation,
        "bend": [bend[0], bend[1]],
        "directed_path": path_record,
        "directed_path_bytes_ascii": path_bytes.decode("ascii"),
        "directed_path_sha256": hashlib.sha256(path_bytes).hexdigest(),
        "suffix_link_count": link_count,
        "selection_key": [
            source_lo,
            source_hi,
            terminal,
            orientation,
            path_bytes.decode("ascii"),
        ],
    }
    return selection_key, witness


def occurrence_witness_record_v1(
    atom_ids: tuple[int, ...],
    edges: tuple[tuple[int, int], ...],
    *,
    action_id: str = IDENTITY,
) -> dict[str, object]:
    """Enumerate and select exact placement-realized suffix witnesses."""

    canonical_ids = _canonical_atom_ids(atom_ids)
    canonical_edges = _canonical_edges(canonical_ids, edges)
    action = _action_id(action_id)
    adjacency = simple_undirected_adjacency_v1(
        canonical_ids,
        canonical_edges,
    )
    neighbor_map = dict(adjacency)
    placement = mapped_rank_grid_placement_record_v1(
        canonical_ids,
        action_id=action,
    )
    realized_mapping = placement["realized_mapping"]
    if type(realized_mapping) is not dict:
        raise AssertionError("internal placement mapping is malformed")
    atom_to_coordinate = realized_mapping["atom_to_coordinate"]
    if type(atom_to_coordinate) is not list:
        raise AssertionError("internal placement entries are malformed")
    coordinates = {
        entry["atom_id"]: (entry["coordinate"][0], entry["coordinate"][1])
        for entry in atom_to_coordinate
    }

    selected: list[dict[str, object]] = []
    passing_triple_count = 0
    for source_index, source_lo in enumerate(canonical_ids):
        for source_hi in canonical_ids[source_index + 1 :]:
            terminals = tuple(
                sorted(
                    set(neighbor_map[source_lo])
                    & set(neighbor_map[source_hi])
                )
            )
            choices: list[tuple[tuple[object, ...], dict[str, object]]] = []
            for terminal in terminals:
                candidate = _passing_witness(
                    source_lo=source_lo,
                    source_hi=source_hi,
                    terminal=terminal,
                    coordinates=coordinates,
                )
                if candidate is not None:
                    passing_triple_count += 1
                    choices.append(candidate)
            if choices:
                choices.sort(key=lambda item: item[0])
                selected.append(choices[0][1])

    graph_record = simple_undirected_graph_record_v1(
        canonical_ids,
        canonical_edges,
    )
    return {
        "schema": WITNESS_SCHEMA,
        "version": CONTRACT_VERSION,
        "status": DOCUMENT_STATUS,
        "graph_sha256": canonical_sha256_v1(graph_record),
        "placement_mapping_sha256": placement["realized_mapping_sha256"],
        "placement_action_id": action,
        "source_pair_order": "source_atom_lo-source_atom_hi-ascending-v1",
        "terminal_order": "terminal_atom_id-ascending-v1",
        "per_pair_selection_order": [
            "source_atom_lo",
            "source_atom_hi",
            "terminal_atom_id",
            "normalized_orientation",
            "directed_path_bytes",
        ],
        "passing_triple_count": passing_triple_count,
        "selected_witness_count": len(selected),
        "selected_witnesses": selected,
        "complete_tree_match_required": False,
        "schedule_or_candidate_state_read": False,
        "claim_boundary": _claim_boundary_v1(),
    }


def occurrence_metric_record_v1(
    atom_ids: tuple[int, ...],
    edges: tuple[tuple[int, int], ...],
    *,
    action_id: str = IDENTITY,
) -> dict[str, object]:
    """Return exact integer graph and suffix-occurrence metrics."""

    canonical_ids = _canonical_atom_ids(atom_ids)
    if len(canonical_ids) < 2:
        _fail("occurrence metrics require at least two atoms")
    canonical_edges = _canonical_edges(canonical_ids, edges)
    adjacency = simple_undirected_adjacency_v1(
        canonical_ids,
        canonical_edges,
    )
    neighbor_map = dict(adjacency)
    common_source_pairs = 0
    common_neighbor_triples = 0
    for source_index, source_lo in enumerate(canonical_ids):
        for source_hi in canonical_ids[source_index + 1 :]:
            common_count = len(
                set(neighbor_map[source_lo])
                & set(neighbor_map[source_hi])
            )
            if common_count:
                common_source_pairs += 1
                common_neighbor_triples += common_count

    witness_record = occurrence_witness_record_v1(
        canonical_ids,
        canonical_edges,
        action_id=action_id,
    )
    witnesses = witness_record["selected_witnesses"]
    if type(witnesses) is not list:
        raise AssertionError("internal witness list is malformed")
    suffix_edge_sum = sum(
        witness["suffix_link_count"] for witness in witnesses
    )
    if type(suffix_edge_sum) is not int:
        raise AssertionError("suffix edge sum is not an exact integer")
    possible_source_pairs = len(canonical_ids) * (len(canonical_ids) - 1) // 2
    fused_suffix_word_edge_sum = 2 * suffix_edge_sum
    return {
        "schema": METRIC_SCHEMA,
        "version": CONTRACT_VERSION,
        "status": DOCUMENT_STATUS,
        "placement_action_id": _action_id(action_id),
        "graph_sha256": canonical_sha256_v1(
            simple_undirected_graph_record_v1(
                canonical_ids,
                canonical_edges,
            )
        ),
        "witness_record_sha256": canonical_sha256_v1(witness_record),
        "atom_count": len(canonical_ids),
        "possible_source_pairs": possible_source_pairs,
        "logical_pair_count": len(canonical_edges),
        "common_source_pairs": common_source_pairs,
        "common_neighbor_triples": common_neighbor_triples,
        "suffix_source_pairs": len(witnesses),
        "suffix_edge_sum": suffix_edge_sum,
        "fused_suffix_word_edge_sum": fused_suffix_word_edge_sum,
        "common_pair_fraction": {
            "numerator": common_source_pairs,
            "denominator": possible_source_pairs,
        },
        "suffix_pair_fraction": {
            "numerator": len(witnesses),
            "denominator": possible_source_pairs,
        },
        "suffix_edge_mass": {
            "numerator": suffix_edge_sum,
            "denominator": possible_source_pairs,
        },
        "common_neighbor_triples_is_enrichment_statistic": False,
        "integer_metrics_only": True,
        "fused_payload_words_per_source": 2,
        "claim_boundary": _claim_boundary_v1(),
    }


def activation_required_nulls_record_v1() -> dict[str, None]:
    """Return the unresolved fields that deliberately block activation."""

    return {field: None for field in ACTIVATION_REQUIRED_NULL_FIELDS}


def validate_activation_required_nulls_v1(
    parameters: dict[str, object],
    *,
    request_real_activation: bool = False,
) -> None:
    """Validate the prefreeze null record and always refuse real activation."""

    if type(parameters) is not dict:
        _fail("activation parameters must be an exact dictionary")
    if any(type(key) is not str for key in parameters):
        _fail("activation parameter names must be exact strings")
    expected = set(ACTIVATION_REQUIRED_NULL_FIELDS)
    if set(parameters) != expected:
        _fail("activation parameters have missing or unknown fields")
    if any(parameters[field] is not None for field in ACTIVATION_REQUIRED_NULL_FIELDS):
        _fail("activation-required fields must remain null in this prefreeze module")
    if type(request_real_activation) is not bool:
        _fail("request_real_activation must be an exact Boolean")
    if request_real_activation:
        _fail("real activation is prohibited by the pre-C0 v1 foundation")


def chemistry_occurrence_contract_record_v1() -> dict[str, object]:
    """Return the inactive source-independent foundation record."""

    activation_parameters = activation_required_nulls_record_v1()
    validate_activation_required_nulls_v1(activation_parameters)
    return {
        "schema": CONTRACT_SCHEMA,
        "version": CONTRACT_VERSION,
        "contract_id": CONTRACT_ID,
        "status": DOCUMENT_STATUS,
        "evidence_eligible": False,
        "source_independent": True,
        "protected_parent_rows_present": False,
        "protected_occurrence_rows_present": False,
        "c0_ingestion_implemented": False,
        "real_parent_plan_implemented": False,
        "null_generation_implemented": False,
        "lift_id": LIFT_ID,
        "d4_action_order": list(D4_ACTIONS),
        "orientation_ids": list(ORIENTATION_IDS),
        "activation_required_parameters": activation_parameters,
        "activation_rule": (
            "refuse real activation while this pre-C0 foundation is in force"
        ),
        "claim_boundary": _claim_boundary_v1(),
    }


def chemistry_occurrence_contract_bytes_v1() -> bytes:
    """Return canonical bytes for the inactive foundation record."""

    return canonical_ascii_bytes_v1(chemistry_occurrence_contract_record_v1())


def chemistry_occurrence_contract_sha256_v1() -> str:
    """Return the inactive foundation-record digest."""

    return hashlib.sha256(chemistry_occurrence_contract_bytes_v1()).hexdigest()


def self_check_v1() -> dict[str, object]:
    """Run bounded synthetic checks without opening C0 or real chemistry."""

    atom_ids = tuple(range(1, 10))
    edges = ((1, 8), (3, 8), (1, 6), (7, 6))

    placement = rank_grid_placement_record_v1(atom_ids)
    dimensions = placement["realized_mapping"]["dimensions"]  # type: ignore[index]
    if dimensions != {"width": 3, "height": 3}:
        raise AssertionError("synthetic placement dimensions are wrong")

    adjacency = dict(simple_undirected_adjacency_v1(atom_ids, edges))
    if adjacency[2] != () or adjacency[9] != ():
        raise AssertionError("isolated atoms were not retained")

    expected_metrics = {
        "atom_count": 9,
        "possible_source_pairs": 36,
        "logical_pair_count": 4,
        "common_source_pairs": 3,
        "common_neighbor_triples": 3,
        "suffix_source_pairs": 2,
        "suffix_edge_sum": 4,
        "fused_suffix_word_edge_sum": 8,
    }
    metric_hashes = []
    for action in D4_ACTIONS:
        metrics = occurrence_metric_record_v1(
            atom_ids,
            edges,
            action_id=action,
        )
        for field, expected_value in expected_metrics.items():
            if metrics[field] != expected_value:
                raise AssertionError(
                    f"synthetic metric {field} changed under {action}"
                )
        metric_hashes.append(canonical_sha256_v1(metrics))

    registry = d4_mapped_placement_registry_record_v1(atom_ids)
    if len(registry["actions"]) != 8:  # type: ignore[arg-type]
        raise AssertionError("D4 registry did not evaluate eight actions")
    if registry["unique_placement_count"] != 8:
        raise AssertionError("full 3-by-3 fixture should have eight D4 mappings")

    nulls = activation_required_nulls_record_v1()
    validate_activation_required_nulls_v1(nulls)
    try:
        validate_activation_required_nulls_v1(
            nulls,
            request_real_activation=True,
        )
    except ChemistryOccurrenceContractV1Error:
        pass
    else:
        raise AssertionError("real activation was not refused")

    rejected = 0
    for invalid_atom_ids in ([1, 2], (1, True), (1, 1)):
        try:
            rank_grid_placement_record_v1(invalid_atom_ids)  # type: ignore[arg-type]
        except ChemistryOccurrenceContractV1Error:
            rejected += 1
    if rejected != 3:
        raise AssertionError("strict atom-ID type checks did not fail closed")

    return {
        "schema": "waferqeq.qeq-packing-occurrence-self-check",
        "version": CONTRACT_VERSION,
        "status": "pass",
        "fixture_kind": "synthetic-source-independent-only",
        "d4_action_count": len(D4_ACTIONS),
        "d4_unique_placement_count": registry["unique_placement_count"],
        "metric_record_sha256_by_action": metric_hashes,
        "strict_invalid_input_rejection_count": rejected,
        "real_activation_refused": True,
        "claim_boundary": _claim_boundary_v1(),
    }


__all__ = [
    "ACTIVATION_REQUIRED_NULL_FIELDS",
    "CONTRACT_ID",
    "CONTRACT_VERSION",
    "ChemistryOccurrenceContractV1Error",
    "D4_ACTIONS",
    "DOCUMENT_STATUS",
    "LIFT_ID",
    "ORIENTATION_IDS",
    "activation_required_nulls_record_v1",
    "canonical_ascii_bytes_v1",
    "canonical_sha256_v1",
    "chemistry_occurrence_contract_bytes_v1",
    "chemistry_occurrence_contract_record_v1",
    "chemistry_occurrence_contract_sha256_v1",
    "d4_mapped_placement_registry_bytes_v1",
    "d4_mapped_placement_registry_record_v1",
    "d4_mapped_placement_registry_sha256_v1",
    "mapped_rank_grid_placement_record_v1",
    "occurrence_metric_record_v1",
    "occurrence_witness_record_v1",
    "rank_grid_placement_bytes_v1",
    "rank_grid_placement_record_v1",
    "rank_grid_placement_sha256_v1",
    "self_check_v1",
    "simple_undirected_adjacency_v1",
    "simple_undirected_graph_record_v1",
    "validate_activation_required_nulls_v1",
]


if __name__ == "__main__":
    print(canonical_ascii_bytes_v1(self_check_v1()).decode("ascii"))
