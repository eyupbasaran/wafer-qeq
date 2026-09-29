"""Outcome-free matched packing-control core for Experiment017 v3.

This module freezes one exact 4-by-5 focal workload and one common ordered
candidate portfolio.  The shared-detour main and overlap-broken sham are
designated alternatives drawn from that same portfolio.  The contract does
not import compiler, optimizer, scheduler, simulator, or device code, and it
does not claim that the current production candidate generator emits the
balanced sham candidate.
"""

from __future__ import annotations

import hashlib
import json


CONTRACT_SCHEMA = "waferqeq.a2-packing-matched-control"
CONTRACT_VERSION = 1
CONTRACT_ID = "A2-CP-DEV-v3-packing-matched-control-4x5-v1"
REGISTRY_ID = "A2-CP-DEV-v3-packing-core-portfolio-v1"

STATUS = "source-only-prefreeze-candidate"
EXECUTION_STATUS = "planned-unexecuted"

WIDTH = 4
HEIGHT = 5
PAYLOAD_WORDS = 1
COMMON_REMOTE = (3, 2)
SOURCES = ((1, 0), (1, 4))

FAMILY_XY = "frame-pruned-xy-v1"
FAMILY_YX = "frame-pruned-yx-v1"
FAMILY_BALANCED = "frame-shortest-path-union-v1"
FAMILY_ORDER = (FAMILY_XY, FAMILY_YX, FAMILY_BALANCED)

FAMILY_RULE_IDS = (
    "semantic-x-then-y-shortest-path-v1",
    "semantic-y-then-x-shortest-path-v1",
    "normalized-progress-balanced-semantic-x-first-shortest-path-v1",
)

STATE_ORDER = (
    "incumbent-0__incumbent-1",
    "alternative-0__incumbent-1",
    "incumbent-0__alternative-1",
    "alternative-0__alternative-1",
)

MAIN_ASSAY_ID = "shared-detour-main"
SHAM_ASSAY_ID = "overlap-broken-sham"
ASSAY_ORDER = (MAIN_ASSAY_ID, SHAM_ASSAY_ID)

EXPECTED_MAIN_OVERLAP = (0, 0, 0, 2)
EXPECTED_SHAM_OVERLAP = (0, 0, 0, 0)
EXPECTED_STATE_EVENTS = (8, 8, 8, 8)
EXPECTED_STATE_WORD_HOPS = (8, 8, 8, 8)
EXPECTED_STATE_TRANSIT_PROXY = (6, 6, 6, 6)

Coordinate = tuple[int, int]
Edge = tuple[Coordinate, Coordinate]
Path = tuple[Coordinate, ...]


class PackingMatchedControlV1Error(ValueError):
    """Raised when the v1 matched-control record is malformed."""


def _require_exact_keys(
    name: str,
    value: object,
    expected: frozenset[str],
) -> dict[str, object]:
    if type(value) is not dict:
        raise PackingMatchedControlV1Error(f"{name} must be an exact object")
    record = value
    if frozenset(record) != expected:
        raise PackingMatchedControlV1Error(f"{name} has non-v1 keys")
    return record


def _require_exact_list(
    name: str,
    value: object,
    length: int,
) -> list[object]:
    if type(value) is not list or len(value) != length:
        raise PackingMatchedControlV1Error(
            f"{name} must be an exact length-{length} list"
        )
    return value


def _require_exact_int(name: str, value: object, expected: int) -> None:
    if type(value) is not int or value != expected:
        raise PackingMatchedControlV1Error(f"{name} differs from v1")


def _require_exact_false(name: str, value: object) -> None:
    if type(value) is not bool or value:
        raise PackingMatchedControlV1Error(f"{name} must be false")


def _coordinate_record(coordinate: Coordinate) -> list[int]:
    return [coordinate[0], coordinate[1]]


def _path_record(path: Path) -> list[list[int]]:
    return [_coordinate_record(coordinate) for coordinate in path]


def _edge_record(edge: Edge) -> list[list[int]]:
    return [_coordinate_record(edge[0]), _coordinate_record(edge[1])]


def _parse_coordinate(name: str, value: object) -> Coordinate:
    parts = _require_exact_list(name, value, 2)
    if any(type(part) is not int for part in parts):
        raise PackingMatchedControlV1Error(
            f"{name} must contain exact integers"
        )
    coordinate = (parts[0], parts[1])
    if not 0 <= coordinate[0] < WIDTH or not 0 <= coordinate[1] < HEIGHT:
        raise PackingMatchedControlV1Error(f"{name} is outside the mesh")
    return coordinate


def _path_edges(path: Path) -> tuple[Edge, ...]:
    return tuple(zip(path, path[1:]))


def _parse_path(
    name: str,
    value: object,
    *,
    source: Coordinate,
    remote: Coordinate,
) -> Path:
    parts = _require_exact_list(name, value, 5)
    path = tuple(
        _parse_coordinate(f"{name} coordinate {ordinal}", coordinate)
        for ordinal, coordinate in enumerate(parts)
    )
    if path[0] != source or path[-1] != remote:
        raise PackingMatchedControlV1Error(
            f"{name} has the wrong endpoints"
        )
    if len(set(path)) != len(path):
        raise PackingMatchedControlV1Error(f"{name} repeats a coordinate")
    for sender, receiver in _path_edges(path):
        if (
            abs(sender[0] - receiver[0])
            + abs(sender[1] - receiver[1])
            != 1
        ):
            raise PackingMatchedControlV1Error(
                f"{name} contains a non-mesh edge"
            )
    if len(path) - 1 != (
        abs(source[0] - remote[0]) + abs(source[1] - remote[1])
    ):
        raise PackingMatchedControlV1Error(
            f"{name} is not Manhattan-shortest"
        )
    return path


def _step_toward(current: int, target: int) -> int:
    return 1 if target > current else -1


def _dimension_order_path(
    source: Coordinate,
    remote: Coordinate,
    *,
    x_first: bool,
) -> Path:
    x, y = source
    path = [source]

    def finish_x() -> None:
        nonlocal x
        while x != remote[0]:
            x += _step_toward(x, remote[0])
            path.append((x, y))

    def finish_y() -> None:
        nonlocal y
        while y != remote[1]:
            y += _step_toward(y, remote[1])
            path.append((x, y))

    if x_first:
        finish_x()
        finish_y()
    else:
        finish_y()
        finish_x()
    return tuple(path)


def _balanced_shortest_path(
    source: Coordinate,
    remote: Coordinate,
) -> Path:
    """Interleave semantic X/Y steps by normalized completed progress."""

    x, y = source
    x_steps = abs(remote[0] - x)
    y_steps = abs(remote[1] - y)
    x_done = 0
    y_done = 0
    path = [source]
    while x_done < x_steps or y_done < y_steps:
        choose_x = (
            x_done < x_steps
            and (
                y_done == y_steps
                or x_done * y_steps <= y_done * x_steps
            )
        )
        if choose_x:
            x += _step_toward(x, remote[0])
            x_done += 1
        else:
            y += _step_toward(y, remote[1])
            y_done += 1
        path.append((x, y))
    return tuple(path)


def _family_path(
    family_id: str,
    source: Coordinate,
    remote: Coordinate,
) -> Path:
    if family_id == FAMILY_XY:
        return _dimension_order_path(source, remote, x_first=True)
    if family_id == FAMILY_YX:
        return _dimension_order_path(source, remote, x_first=False)
    if family_id == FAMILY_BALANCED:
        return _balanced_shortest_path(source, remote)
    raise PackingMatchedControlV1Error("unknown focal-core family")


def _candidate_record(
    *,
    family_ordinal: int,
    source: Coordinate,
) -> dict[str, object]:
    family_id = FAMILY_ORDER[family_ordinal]
    return {
        "candidate_ordinal": family_ordinal,
        "family_id": family_id,
        "family_ordinal": family_ordinal,
        "path": _path_record(_family_path(family_id, source, COMMON_REMOTE)),
    }


def _portfolio_record(
    *,
    role_ordinal: int,
    source: Coordinate,
) -> dict[str, object]:
    return {
        "role_ordinal": role_ordinal,
        "candidates": [
            _candidate_record(
                family_ordinal=family_ordinal,
                source=source,
            )
            for family_ordinal in range(len(FAMILY_ORDER))
        ],
    }


def _family_semantics_record(
    family_ordinal: int,
) -> dict[str, object]:
    return {
        "family_id": FAMILY_ORDER[family_ordinal],
        "family_ordinal": family_ordinal,
        "rule_id": FAMILY_RULE_IDS[family_ordinal],
        "optimizer_inputs_used": False,
        "outcome_inputs_used": False,
        "schedule_inputs_used": False,
    }


def _assay_record(
    *,
    assay_id: str,
    alternative_family_id: str,
    expected_overlap: tuple[int, ...],
) -> dict[str, object]:
    alternative_ordinal = FAMILY_ORDER.index(alternative_family_id)
    paths = tuple(
        _family_path(alternative_family_id, source, COMMON_REMOTE)
        for source in SOURCES
    )
    shared_edges = tuple(sorted(set(_path_edges(paths[0])) & set(_path_edges(paths[1]))))
    return {
        "assay_id": assay_id,
        "designated_alternative_candidate_ordinal_by_role": [
            alternative_ordinal,
            alternative_ordinal,
        ],
        "designated_alternative_family_id": alternative_family_id,
        "expected_aa_shared_directed_edges": [
            _edge_record(edge) for edge in shared_edges
        ],
        "expected_cross_role_directed_overlap_by_state": list(
            expected_overlap
        ),
        "expected_payload_word_hops_by_state": list(
            EXPECTED_STATE_WORD_HOPS
        ),
        "expected_total_transfer_events_by_state": list(
            EXPECTED_STATE_EVENTS
        ),
        "expected_transit_structural_proxy_words_by_state": list(
            EXPECTED_STATE_TRANSIT_PROXY
        ),
        "state_order": list(STATE_ORDER),
    }


def _unvalidated_record() -> dict[str, object]:
    return {
        "schema": CONTRACT_SCHEMA,
        "version": CONTRACT_VERSION,
        "contract_id": CONTRACT_ID,
        "status": STATUS,
        "execution_status": EXECUTION_STATUS,
        "activated": False,
        "a2_over_a1_advantage_claimed": False,
        "essential_pair_claimed": False,
        "evidence_eligible": False,
        "optimizer_critical_pair_status": "unresolved",
        "mesh": {
            "width": WIDTH,
            "height": HEIGHT,
            "coordinate_system": "semantic-x-y-v1",
        },
        "workload": {
            "payload_words": PAYLOAD_WORDS,
            "roles": [
                {
                    "role_ordinal": role_ordinal,
                    "source": _coordinate_record(source),
                    "remote": _coordinate_record(COMMON_REMOTE),
                }
                for role_ordinal, source in enumerate(SOURCES)
            ],
        },
        "candidate_registry": {
            "registry_id": REGISTRY_ID,
            "scope": "exact-single-remote-focal-core-only-v1",
            "family_order": list(FAMILY_ORDER),
            "family_semantics": [
                _family_semantics_record(family_ordinal)
                for family_ordinal in range(len(FAMILY_ORDER))
            ],
            "incumbent_family_id": FAMILY_XY,
            "main_alternative_family_id": FAMILY_YX,
            "sham_alternative_family_id": FAMILY_BALANCED,
            "portfolios": [
                _portfolio_record(
                    role_ordinal=role_ordinal,
                    source=source,
                )
                for role_ordinal, source in enumerate(SOURCES)
            ],
            "current_production_generator_presence_claimed": False,
        },
        "assays": [
            _assay_record(
                assay_id=MAIN_ASSAY_ID,
                alternative_family_id=FAMILY_YX,
                expected_overlap=EXPECTED_MAIN_OVERLAP,
            ),
            _assay_record(
                assay_id=SHAM_ASSAY_ID,
                alternative_family_id=FAMILY_BALANCED,
                expected_overlap=EXPECTED_SHAM_OVERLAP,
            ),
        ],
        "matched_invariants": {
            "candidate_count_by_role": [3, 3],
            "candidate_family_ids_and_order_are_shared": True,
            "incumbent_paths_are_shared": True,
            "main_sham_overlap_difference_state_ordinals": [3],
            "per_role_alternative_edge_counts": [4, 4],
            "per_role_alternative_terminal_depths": [4, 4],
            "per_role_incumbent_edge_counts": [4, 4],
            "per_role_incumbent_terminal_depths": [4, 4],
            "single_workload_record_is_shared": True,
        },
        "scope_flags": {
            "background_placement_constructed": False,
            "complete_stage_f_candidate_portfolio_bound": False,
            "full_axis_embedding_constructed": False,
            "optimizer_executed": False,
            "production_candidate_generator_bound": False,
            "schedule_constructed": False,
            "simulator_or_device_used": False,
        },
    }


def _parse_roles(value: object) -> tuple[Coordinate, Coordinate]:
    roles = _require_exact_list("workload roles", value, 2)
    parsed: list[Coordinate] = []
    for role_ordinal, role_value in enumerate(roles):
        role = _require_exact_keys(
            f"workload role {role_ordinal}",
            role_value,
            frozenset({"role_ordinal", "source", "remote"}),
        )
        _require_exact_int(
            f"workload role {role_ordinal} ordinal",
            role["role_ordinal"],
            role_ordinal,
        )
        source = _parse_coordinate(
            f"workload role {role_ordinal} source",
            role["source"],
        )
        remote = _parse_coordinate(
            f"workload role {role_ordinal} remote",
            role["remote"],
        )
        if source != SOURCES[role_ordinal] or remote != COMMON_REMOTE:
            raise PackingMatchedControlV1Error(
                "workload coordinates differ from v1"
            )
        parsed.append(source)
    if parsed[0] == parsed[1]:
        raise PackingMatchedControlV1Error("focal sources must be distinct")
    return parsed[0], parsed[1]


def _parse_portfolios(
    value: object,
    sources: tuple[Coordinate, Coordinate],
) -> tuple[dict[str, Path], dict[str, Path]]:
    portfolios = _require_exact_list("candidate portfolios", value, 2)
    parsed: list[dict[str, Path]] = []
    for role_ordinal, portfolio_value in enumerate(portfolios):
        portfolio = _require_exact_keys(
            f"candidate portfolio {role_ordinal}",
            portfolio_value,
            frozenset({"role_ordinal", "candidates"}),
        )
        _require_exact_int(
            f"candidate portfolio {role_ordinal} ordinal",
            portfolio["role_ordinal"],
            role_ordinal,
        )
        candidates = _require_exact_list(
            f"candidate portfolio {role_ordinal} candidates",
            portfolio["candidates"],
            len(FAMILY_ORDER),
        )
        role_paths: dict[str, Path] = {}
        for family_ordinal, candidate_value in enumerate(candidates):
            candidate = _require_exact_keys(
                f"role {role_ordinal} candidate {family_ordinal}",
                candidate_value,
                frozenset(
                    {
                        "candidate_ordinal",
                        "family_id",
                        "family_ordinal",
                        "path",
                    }
                ),
            )
            _require_exact_int(
                f"role {role_ordinal} candidate ordinal",
                candidate["candidate_ordinal"],
                family_ordinal,
            )
            _require_exact_int(
                f"role {role_ordinal} family ordinal",
                candidate["family_ordinal"],
                family_ordinal,
            )
            family_id = candidate["family_id"]
            if type(family_id) is not str or family_id != FAMILY_ORDER[family_ordinal]:
                raise PackingMatchedControlV1Error(
                    "candidate family ID/order differs from v1"
                )
            path = _parse_path(
                f"role {role_ordinal} {family_id} path",
                candidate["path"],
                source=sources[role_ordinal],
                remote=COMMON_REMOTE,
            )
            expected_path = _family_path(
                family_id,
                sources[role_ordinal],
                COMMON_REMOTE,
            )
            if path != expected_path:
                raise PackingMatchedControlV1Error(
                    "candidate path differs from its outcome-free family rule"
                )
            if path in role_paths.values():
                raise PackingMatchedControlV1Error(
                    "focal candidate portfolio contains a duplicate tree"
                )
            role_paths[family_id] = path
        parsed.append(role_paths)
    return parsed[0], parsed[1]


def _state_paths(
    portfolios: tuple[dict[str, Path], dict[str, Path]],
    alternative_family_id: str,
) -> tuple[tuple[Path, Path], ...]:
    incumbents = (
        portfolios[0][FAMILY_XY],
        portfolios[1][FAMILY_XY],
    )
    alternatives = (
        portfolios[0][alternative_family_id],
        portfolios[1][alternative_family_id],
    )
    return (
        incumbents,
        (alternatives[0], incumbents[1]),
        (incumbents[0], alternatives[1]),
        alternatives,
    )


def _state_metrics(
    choices: tuple[tuple[Path, Path], ...],
) -> tuple[tuple[int, ...], tuple[int, ...], tuple[int, ...], tuple[int, ...]]:
    overlaps: list[int] = []
    events: list[int] = []
    word_hops: list[int] = []
    transit_proxy: list[int] = []
    for role_paths in choices:
        edge_sets = tuple(set(_path_edges(path)) for path in role_paths)
        role_depths = tuple(len(path) - 1 for path in role_paths)
        overlaps.append(len(edge_sets[0] & edge_sets[1]))
        events.append(sum(role_depths))
        word_hops.append(PAYLOAD_WORDS * sum(role_depths))
        transit_proxy.append(
            PAYLOAD_WORDS * sum(depth - 1 for depth in role_depths)
        )
    return (
        tuple(overlaps),
        tuple(events),
        tuple(word_hops),
        tuple(transit_proxy),
    )


def _parse_exact_int_vector(
    name: str,
    value: object,
    expected: tuple[int, ...],
) -> None:
    parts = _require_exact_list(name, value, len(expected))
    if any(type(part) is not int for part in parts) or tuple(parts) != expected:
        raise PackingMatchedControlV1Error(f"{name} differs from v1")


def _parse_assays(
    value: object,
    portfolios: tuple[dict[str, Path], dict[str, Path]],
) -> None:
    assays = _require_exact_list("assays", value, 2)
    observed_overlap_vectors: list[tuple[int, ...]] = []
    definitions = (
        (MAIN_ASSAY_ID, FAMILY_YX, EXPECTED_MAIN_OVERLAP),
        (SHAM_ASSAY_ID, FAMILY_BALANCED, EXPECTED_SHAM_OVERLAP),
    )
    for assay_ordinal, (
        assay_id,
        alternative_family_id,
        expected_overlap,
    ) in enumerate(definitions):
        assay = _require_exact_keys(
            f"assay {assay_ordinal}",
            assays[assay_ordinal],
            frozenset(
                {
                    "assay_id",
                    "designated_alternative_candidate_ordinal_by_role",
                    "designated_alternative_family_id",
                    "expected_aa_shared_directed_edges",
                    "expected_cross_role_directed_overlap_by_state",
                    "expected_payload_word_hops_by_state",
                    "expected_total_transfer_events_by_state",
                    "expected_transit_structural_proxy_words_by_state",
                    "state_order",
                }
            ),
        )
        if assay["assay_id"] != assay_id:
            raise PackingMatchedControlV1Error("assay order differs from v1")
        if assay["designated_alternative_family_id"] != alternative_family_id:
            raise PackingMatchedControlV1Error(
                "assay alternative family differs from v1"
            )
        alternative_ordinal = FAMILY_ORDER.index(alternative_family_id)
        _parse_exact_int_vector(
            "assay alternative candidate ordinals",
            assay["designated_alternative_candidate_ordinal_by_role"],
            (alternative_ordinal, alternative_ordinal),
        )
        state_order = _require_exact_list(
            "assay state order",
            assay["state_order"],
            len(STATE_ORDER),
        )
        if tuple(state_order) != STATE_ORDER or any(
            type(state) is not str for state in state_order
        ):
            raise PackingMatchedControlV1Error(
                "assay state order differs from v1"
            )
        choices = _state_paths(portfolios, alternative_family_id)
        overlaps, events, word_hops, transit_proxy = _state_metrics(choices)
        if overlaps != expected_overlap:
            raise PackingMatchedControlV1Error(
                "assay does not realize its overlap signature"
            )
        _parse_exact_int_vector(
            "assay expected overlap",
            assay["expected_cross_role_directed_overlap_by_state"],
            overlaps,
        )
        _parse_exact_int_vector(
            "assay expected events",
            assay["expected_total_transfer_events_by_state"],
            events,
        )
        _parse_exact_int_vector(
            "assay expected word hops",
            assay["expected_payload_word_hops_by_state"],
            word_hops,
        )
        _parse_exact_int_vector(
            "assay expected transit proxy",
            assay["expected_transit_structural_proxy_words_by_state"],
            transit_proxy,
        )
        shared_edges_value = assay["expected_aa_shared_directed_edges"]
        if type(shared_edges_value) is not list:
            raise PackingMatchedControlV1Error(
                "AA shared edges must be an exact list"
            )
        parsed_shared: list[Edge] = []
        for edge_ordinal, edge_value in enumerate(shared_edges_value):
            parts = _require_exact_list(
                f"AA shared edge {edge_ordinal}",
                edge_value,
                2,
            )
            parsed_shared.append(
                (
                    _parse_coordinate(
                        f"AA shared edge {edge_ordinal} sender",
                        parts[0],
                    ),
                    _parse_coordinate(
                        f"AA shared edge {edge_ordinal} receiver",
                        parts[1],
                    ),
                )
            )
        actual_shared = tuple(
            sorted(
                set(_path_edges(choices[3][0]))
                & set(_path_edges(choices[3][1]))
            )
        )
        if tuple(parsed_shared) != actual_shared:
            raise PackingMatchedControlV1Error(
                "declared AA shared edges differ from the selected trees"
            )
        observed_overlap_vectors.append(overlaps)
    changed_states = tuple(
        ordinal
        for ordinal, (main, sham) in enumerate(
            zip(
                observed_overlap_vectors[0],
                observed_overlap_vectors[1],
            )
        )
        if main != sham
    )
    if changed_states != (3,):
        raise PackingMatchedControlV1Error(
            "main/sham overlap differs outside AA"
        )


def validate_packing_matched_control_record_v1(
    value: object,
) -> None:
    """Validate one exact v1 matched-control source record."""

    top = _require_exact_keys(
        "packing matched-control record",
        value,
        frozenset(
            {
                "activated",
                "a2_over_a1_advantage_claimed",
                "assays",
                "candidate_registry",
                "contract_id",
                "evidence_eligible",
                "essential_pair_claimed",
                "execution_status",
                "matched_invariants",
                "mesh",
                "optimizer_critical_pair_status",
                "schema",
                "scope_flags",
                "status",
                "version",
                "workload",
            }
        ),
    )
    if top["schema"] != CONTRACT_SCHEMA:
        raise PackingMatchedControlV1Error("schema differs from v1")
    _require_exact_int("version", top["version"], CONTRACT_VERSION)
    if top["contract_id"] != CONTRACT_ID:
        raise PackingMatchedControlV1Error("contract ID differs from v1")
    if top["status"] != STATUS or top["execution_status"] != EXECUTION_STATUS:
        raise PackingMatchedControlV1Error("status differs from v1")
    _require_exact_false("activated", top["activated"])
    _require_exact_false(
        "A2-over-A1 advantage claim",
        top["a2_over_a1_advantage_claimed"],
    )
    _require_exact_false(
        "essential-pair claim",
        top["essential_pair_claimed"],
    )
    _require_exact_false("evidence eligible", top["evidence_eligible"])
    if top["optimizer_critical_pair_status"] != "unresolved":
        raise PackingMatchedControlV1Error(
            "optimizer critical-pair status must remain unresolved"
        )

    mesh = _require_exact_keys(
        "mesh",
        top["mesh"],
        frozenset({"coordinate_system", "height", "width"}),
    )
    _require_exact_int("mesh width", mesh["width"], WIDTH)
    _require_exact_int("mesh height", mesh["height"], HEIGHT)
    if mesh["coordinate_system"] != "semantic-x-y-v1":
        raise PackingMatchedControlV1Error(
            "coordinate system differs from v1"
        )

    workload = _require_exact_keys(
        "workload",
        top["workload"],
        frozenset({"payload_words", "roles"}),
    )
    _require_exact_int(
        "payload words",
        workload["payload_words"],
        PAYLOAD_WORDS,
    )
    sources = _parse_roles(workload["roles"])

    registry = _require_exact_keys(
        "candidate registry",
        top["candidate_registry"],
        frozenset(
            {
                "current_production_generator_presence_claimed",
                "family_order",
                "family_semantics",
                "incumbent_family_id",
                "main_alternative_family_id",
                "portfolios",
                "registry_id",
                "scope",
                "sham_alternative_family_id",
            }
        ),
    )
    if (
        registry["registry_id"] != REGISTRY_ID
        or registry["scope"] != "exact-single-remote-focal-core-only-v1"
    ):
        raise PackingMatchedControlV1Error(
            "candidate registry identity differs from v1"
        )
    family_order = _require_exact_list(
        "family order",
        registry["family_order"],
        len(FAMILY_ORDER),
    )
    if tuple(family_order) != FAMILY_ORDER or any(
        type(family) is not str for family in family_order
    ):
        raise PackingMatchedControlV1Error(
            "candidate family order differs from v1"
        )
    if (
        registry["incumbent_family_id"] != FAMILY_XY
        or registry["main_alternative_family_id"] != FAMILY_YX
        or registry["sham_alternative_family_id"] != FAMILY_BALANCED
    ):
        raise PackingMatchedControlV1Error(
            "candidate family roles differ from v1"
        )
    _require_exact_false(
        "current production generator presence claim",
        registry["current_production_generator_presence_claimed"],
    )
    family_semantics = _require_exact_list(
        "family semantics",
        registry["family_semantics"],
        len(FAMILY_ORDER),
    )
    for family_ordinal, semantic_value in enumerate(family_semantics):
        semantic = _require_exact_keys(
            f"family semantics {family_ordinal}",
            semantic_value,
            frozenset(
                {
                    "family_id",
                    "family_ordinal",
                    "optimizer_inputs_used",
                    "outcome_inputs_used",
                    "rule_id",
                    "schedule_inputs_used",
                }
            ),
        )
        if (
            semantic["family_id"] != FAMILY_ORDER[family_ordinal]
            or semantic["rule_id"] != FAMILY_RULE_IDS[family_ordinal]
        ):
            raise PackingMatchedControlV1Error(
                "family semantics differs from v1"
            )
        _require_exact_int(
            f"family semantics {family_ordinal} ordinal",
            semantic["family_ordinal"],
            family_ordinal,
        )
        for flag in (
            "optimizer_inputs_used",
            "outcome_inputs_used",
            "schedule_inputs_used",
        ):
            _require_exact_false(
                f"family semantics {family_ordinal} {flag}",
                semantic[flag],
            )
    portfolios = _parse_portfolios(registry["portfolios"], sources)
    _parse_assays(top["assays"], portfolios)

    invariants = _require_exact_keys(
        "matched invariants",
        top["matched_invariants"],
        frozenset(
            {
                "candidate_count_by_role",
                "candidate_family_ids_and_order_are_shared",
                "incumbent_paths_are_shared",
                "main_sham_overlap_difference_state_ordinals",
                "per_role_alternative_edge_counts",
                "per_role_alternative_terminal_depths",
                "per_role_incumbent_edge_counts",
                "per_role_incumbent_terminal_depths",
                "single_workload_record_is_shared",
            }
        ),
    )
    _parse_exact_int_vector(
        "candidate count by role",
        invariants["candidate_count_by_role"],
        (3, 3),
    )
    _parse_exact_int_vector(
        "main/sham overlap difference states",
        invariants["main_sham_overlap_difference_state_ordinals"],
        (3,),
    )
    for name in (
        "per_role_alternative_edge_counts",
        "per_role_alternative_terminal_depths",
        "per_role_incumbent_edge_counts",
        "per_role_incumbent_terminal_depths",
    ):
        _parse_exact_int_vector(name, invariants[name], (4, 4))
    for name in (
        "candidate_family_ids_and_order_are_shared",
        "incumbent_paths_are_shared",
        "single_workload_record_is_shared",
    ):
        if type(invariants[name]) is not bool or not invariants[name]:
            raise PackingMatchedControlV1Error(
                f"matched invariant {name} must be true"
            )

    scope_flags = _require_exact_keys(
        "scope flags",
        top["scope_flags"],
        frozenset(
            {
                "background_placement_constructed",
                "complete_stage_f_candidate_portfolio_bound",
                "full_axis_embedding_constructed",
                "optimizer_executed",
                "production_candidate_generator_bound",
                "schedule_constructed",
                "simulator_or_device_used",
            }
        ),
    )
    for name, flag in scope_flags.items():
        _require_exact_false(f"scope flag {name}", flag)


def packing_matched_control_record_v1() -> dict[str, object]:
    """Return the validated canonical v1 matched-control record."""

    record = _unvalidated_record()
    validate_packing_matched_control_record_v1(record)
    return record


def packing_matched_control_bytes_v1(
    value: object | None = None,
) -> bytes:
    """Encode a validated v1 record as canonical JSON plus LF."""

    record = packing_matched_control_record_v1() if value is None else value
    validate_packing_matched_control_record_v1(record)
    return (
        json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
        + "\n"
    ).encode("ascii")


def packing_matched_control_sha256_v1(
    value: object | None = None,
) -> str:
    """Return the canonical SHA-256 binding for a validated v1 record."""

    return hashlib.sha256(
        packing_matched_control_bytes_v1(value)
    ).hexdigest()
