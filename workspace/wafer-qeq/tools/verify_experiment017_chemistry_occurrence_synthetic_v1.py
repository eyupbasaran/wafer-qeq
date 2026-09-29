#!/usr/bin/env python3
"""Authority-independent verifier for the synthetic occurrence pipeline.

This pure-stdlib verifier imports neither the producer, the chemistry
occurrence contract, C0, nor waferqeq_compiler.  It reconstructs the closed
9-atom fixture, rank-grid placements, D4 children, witnesses, metrics, plan,
and receipt from independent integer rules.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_DIR = ROOT / "experiments" / "017_a2_critical_pair_development"
CONTRACT_PATH = EXPERIMENT_DIR / "chemistry_occurrence_contract_v1.py"
PROTOCOL_PATH = (
    ROOT / "docs" / "paper" / "qeq-packing-occurrence-catalog-v1-prefreeze.json"
)
NARRATIVE_PATH = (
    ROOT / "docs" / "paper" / "QEQ_PACKING_OCCURRENCE_CATALOG_V1_PREFREEZE.md"
)
PLAN_SCHEMA_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "schemas"
    / "qeq-packing-parent-lift-plan-v1.schema.json"
)
RECEIPT_SCHEMA_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "schemas"
    / "qeq-packing-occurrence-receipt-v1.schema.json"
)
BUILDER_PATH = (
    ROOT / "tools" / "build_experiment017_chemistry_occurrence_synthetic_v1.py"
)
VERIFIER_PATH = Path(__file__).resolve()

VERIFIER_ID = "experiment017-chemistry-occurrence-synthetic-verifier-v1"
PLAN_SCHEMA_ID = "waferqeq.qeq-packing-parent-lift-plan"
RECEIPT_SCHEMA_ID = "waferqeq.qeq-packing-occurrence-receipt"
PLAN_ID = "synthetic-qeq-packing-parent-lift-plan-v1"
RECEIPT_ID = "synthetic-qeq-packing-occurrence-receipt-v1"
PARENT_ID = "synthetic-parent-9atom-v1"
PARTITION_ID = "synthetic-software-qualification"
FRAME_ID = "synthetic-frame-000000"
FIXTURE_ID = "synthetic-explicit-graph-9atom-v1"
LIFT_ID = "ascending-atom-rank-near-square-row-major-v1"

PLAN_MAX_BYTES = 262_144
RECEIPT_MAX_BYTES = 1_048_576

ATOM_IDS = tuple(range(1, 10))
EXPLICIT_IMAGE_EDGES = (
    (1, 6, (0, 0, 0)),
    (1, 8, (0, 0, 0)),
    (1, 8, (1, 0, 0)),
    (3, 8, (0, 0, 0)),
    (6, 7, (0, 0, 0)),
)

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
D4_INVERSES = {
    IDENTITY: IDENTITY,
    MIRROR_X: MIRROR_X,
    MIRROR_Y: MIRROR_Y,
    ROTATE_180: ROTATE_180,
    TRANSPOSE_MAIN: TRANSPOSE_MAIN,
    ROTATE_90_CLOCKWISE: ROTATE_90_COUNTERCLOCKWISE,
    ROTATE_90_COUNTERCLOCKWISE: ROTATE_90_CLOCKWISE,
    TRANSPOSE_ANTI: TRANSPOSE_ANTI,
}

ACTIVATION_FIELDS = (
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
METRIC_FIELDS = (
    "atom_count",
    "possible_source_pairs",
    "logical_pair_count",
    "common_source_pairs",
    "common_neighbor_triples",
    "suffix_source_pairs",
    "suffix_edge_sum",
    "fused_suffix_word_edge_sum",
)
FAILURE_PRECEDENCE = (
    "schema-invalid",
    "source-closure-drift",
    "parent-partition-invalid",
    "frame-chain-invalid",
    "source-authority-invalid",
    "raw-source-reconstruction-invalid",
    "c0-envelope-invalid",
    "demand-graph-mismatch",
    "atom-set-drift",
    "mesh-infeasible",
    "lift-mismatch",
    "d4-equivariance-invalid",
    "witness-reconstruction-mismatch",
    "graph-null-construction-failed",
    "placement-null-construction-failed",
    "independent-verifier-mismatch",
    "feasible",
)
PROHIBITED_INPUTS = (
    "logical graph statistics",
    "occurrence metrics",
    "candidate trees",
    "schedules",
    "objectives",
    "optimizer traces",
    "cycle counts",
    "wall time",
    "simulator observations",
    "device observations",
)


class SyntheticOccurrenceVerificationV1Error(ValueError):
    """Raised when either synthetic pipeline artifact fails closed."""


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise SyntheticOccurrenceVerificationV1Error(
            "value is not canonical ASCII JSON compatible"
        ) from error


def _sha256_record(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject_constant(token: str) -> None:
    raise SyntheticOccurrenceVerificationV1Error(
        f"non-finite JSON constant is forbidden: {token}"
    )


def _reject_float(token: str) -> None:
    raise SyntheticOccurrenceVerificationV1Error(
        f"JSON floating-point value is forbidden: {token}"
    )


def _object_without_duplicate_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise SyntheticOccurrenceVerificationV1Error(
                f"duplicate JSON object key: {key!r}"
            )
        result[key] = value
    return result


def _parse_canonical(raw: bytes, *, maximum_bytes: int) -> Any:
    if type(raw) is not bytes:
        raise SyntheticOccurrenceVerificationV1Error(
            "input must be exact bytes"
        )
    if not raw:
        raise SyntheticOccurrenceVerificationV1Error("input JSON is empty")
    if len(raw) > maximum_bytes:
        raise SyntheticOccurrenceVerificationV1Error(
            f"input JSON exceeds {maximum_bytes} bytes"
        )
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as error:
        raise SyntheticOccurrenceVerificationV1Error(
            "input JSON is not ASCII"
        ) from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_object_without_duplicate_keys,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except json.JSONDecodeError as error:
        raise SyntheticOccurrenceVerificationV1Error(
            f"invalid JSON: {error}"
        ) from error
    if _canonical_bytes(value) != raw:
        raise SyntheticOccurrenceVerificationV1Error(
            "input is not exact canonical ASCII JSON"
        )
    return value


def _strict_false_claims() -> dict[str, bool]:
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


def _activation_nulls() -> dict[str, None]:
    return {field: None for field in ACTIVATION_FIELDS}


def _source_closure() -> dict[str, object]:
    builder_sha256 = _file_sha256(BUILDER_PATH)
    return {
        "protocol_sha256": _file_sha256(PROTOCOL_PATH),
        "narrative_document_sha256": _file_sha256(NARRATIVE_PATH),
        "parent_lift_plan_schema_sha256": _file_sha256(PLAN_SCHEMA_PATH),
        "occurrence_receipt_schema_sha256": _file_sha256(RECEIPT_SCHEMA_PATH),
        "contract_source_sha256": _file_sha256(CONTRACT_PATH),
        "plan_builder_sha256": builder_sha256,
        "occurrence_builder_sha256": builder_sha256,
        "independent_verifier_sha256": _file_sha256(VERIFIER_PATH),
        "activation_receipt_sha256": None,
    }


def _fixture() -> dict[str, object]:
    return {
        "schema": "waferqeq.synthetic-explicit-logical-graph-fixture",
        "version": 1,
        "fixture_id": FIXTURE_ID,
        "atom_ids": list(ATOM_IDS),
        "explicit_image_edges": [
            {
                "edge_lo_id": left,
                "edge_hi_id": right,
                "image": list(image),
            }
            for left, right, image in EXPLICIT_IMAGE_EDGES
        ],
        "current_frame_only": True,
        "protected_data": False,
        "real_chemistry": False,
        "source_exact_chemistry_claimed": False,
    }


def _simple_edges() -> tuple[tuple[int, int], ...]:
    return tuple(
        sorted(
            {
                (min(left, right), max(left, right))
                for left, right, _image in EXPLICIT_IMAGE_EDGES
            }
        )
    )


def _identity_manifest() -> dict[str, object]:
    return {
        "schema": "waferqeq.synthetic-occurrence-identity-manifest",
        "version": 1,
        "parent_id": PARENT_ID,
        "source_system_id": FIXTURE_ID,
        "frame_slots": [
            {
                "frame_id": FRAME_ID,
                "frame_index": 0,
                "source_timestep": 0,
                "raw_frame_sha256": _sha256_record(_fixture()),
            }
        ],
        "protected_data": False,
    }


def _partition_manifest() -> dict[str, object]:
    return {
        "schema": "waferqeq.synthetic-occurrence-partition-manifest",
        "version": 1,
        "partition_id": PARTITION_ID,
        "ordered_parent_ids": [PARENT_ID],
        "whole_parent_partitioning": True,
        "protected_data": False,
    }


def _acquisition_protocol() -> dict[str, object]:
    return {
        "schema": "waferqeq.synthetic-occurrence-acquisition-protocol",
        "version": 1,
        "fixture_id": FIXTURE_ID,
        "current_frame_only": True,
        "real_chemistry": False,
        "protected_data": False,
    }


def _expected_plan() -> dict[str, object]:
    identity_manifest = _identity_manifest()
    return {
        "schema": PLAN_SCHEMA_ID,
        "version": 1,
        "plan_id": PLAN_ID,
        "status": "synthetic-software-qualification-only",
        "evidence_eligible": False,
        "protocol_sha256": _file_sha256(PROTOCOL_PATH),
        "source_closure": _source_closure(),
        "acquisition_manifest_sha256": _sha256_record(identity_manifest),
        "partition_manifest_sha256": _sha256_record(_partition_manifest()),
        "activation_required_parameters": _activation_nulls(),
        "ordered_parents": [
            {
                "parent_id": PARENT_ID,
                "partition_id": PARTITION_ID,
                "regime_id": "synthetic-not-chemistry",
                "source_system_id": FIXTURE_ID,
                "condition_id": "synthetic-single-frame",
                "replication_id": "synthetic-replication-000",
                "trajectory_seed_id": "none-synthetic",
                "upstream_input_manifest_sha256": _sha256_record(
                    identity_manifest
                ),
                "acquisition_protocol_sha256": _sha256_record(
                    _acquisition_protocol()
                ),
                "ordered_frame_slots": [
                    {
                        "frame_id": FRAME_ID,
                        "frame_index": 0,
                        "source_timestep": 0,
                        "raw_frame_sha256": _sha256_record(_fixture()),
                        "previous_frame_slot_id": None,
                    }
                ],
                "atom_set_contract": {
                    "atom_count": len(ATOM_IDS),
                    "ascending_atom_ids": list(ATOM_IDS),
                    "atom_ids_sha256": _sha256_record(list(ATOM_IDS)),
                    "constant_across_parent": True,
                },
                "primary_lift_id": LIFT_ID,
                "verification_child_ids": list(D4_ACTIONS[1:]),
                "graph_null_replicate_ids": [],
                "placement_null_replicate_ids": [],
            }
        ],
        "failure_contract": {
            "precedence": list(FAILURE_PRECEDENCE),
            "one_terminal_disposition_per_planned_unit": True,
            "failure_witness_required": True,
            "failure_retained": True,
            "failure_replacement_allowed": False,
            "occurrence_based_failure_or_exclusion_allowed": False,
        },
        "prohibited_inputs": list(PROHIBITED_INPUTS),
        "claim_boundary": _strict_false_claims(),
    }


def _mapping_payload(
    width: int,
    height: int,
    mapping: tuple[tuple[int, tuple[int, int]], ...],
) -> dict[str, object]:
    return {
        "dimensions": {"width": width, "height": height},
        "atom_to_coordinate": [
            {"atom_id": atom_id, "coordinate": [coordinate[0], coordinate[1]]}
            for atom_id, coordinate in mapping
        ],
    }


def _base_mapping() -> tuple[int, int, tuple[tuple[int, tuple[int, int]], ...]]:
    width = math.isqrt(len(ATOM_IDS))
    if width * width < len(ATOM_IDS):
        width += 1
    height = (len(ATOM_IDS) + width - 1) // width
    mapping = tuple(
        (atom_id, (index % width, index // width))
        for index, atom_id in enumerate(ATOM_IDS)
    )
    return width, height, mapping


def _map_coordinate(
    action_id: str,
    width: int,
    height: int,
    coordinate: tuple[int, int],
) -> tuple[int, int]:
    x, y = coordinate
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
    raise AssertionError("unknown D4 action")


def _mapped(
    action_id: str,
    width: int,
    height: int,
    mapping: tuple[tuple[int, tuple[int, int]], ...],
) -> tuple[int, int, tuple[tuple[int, tuple[int, int]], ...]]:
    swaps_dimensions = action_id in {
        TRANSPOSE_MAIN,
        ROTATE_90_CLOCKWISE,
        ROTATE_90_COUNTERCLOCKWISE,
        TRANSPOSE_ANTI,
    }
    realized_width, realized_height = (
        (height, width) if swaps_dimensions else (width, height)
    )
    return (
        realized_width,
        realized_height,
        tuple(
            (
                atom_id,
                _map_coordinate(action_id, width, height, coordinate),
            )
            for atom_id, coordinate in mapping
        ),
    )


def _placement_record(action_id: str) -> dict[str, object]:
    width, height, source_mapping = _base_mapping()
    realized_width, realized_height, realized_mapping = _mapped(
        action_id,
        width,
        height,
        source_mapping,
    )
    inverse_action = D4_INVERSES[action_id]
    roundtrip_width, roundtrip_height, roundtrip_mapping = _mapped(
        inverse_action,
        realized_width,
        realized_height,
        realized_mapping,
    )
    if (
        roundtrip_width,
        roundtrip_height,
        roundtrip_mapping,
    ) != (width, height, source_mapping):
        raise AssertionError("independent D4 inverse reconstruction failed")
    source_payload = _mapping_payload(width, height, source_mapping)
    realized_payload = _mapping_payload(
        realized_width,
        realized_height,
        realized_mapping,
    )
    return {
        "schema": "waferqeq.qeq-packing-rank-grid-placement",
        "version": 1,
        "status": "prefreeze-not-activated",
        "lift_id": LIFT_ID,
        "action_id": action_id,
        "inverse_action_id": inverse_action,
        "verification_child": action_id != IDENTITY,
        "independent_sample": False,
        "placement_reads_graph": False,
        "placement_reads_outcomes": False,
        "atom_ids": list(ATOM_IDS),
        "source_mapping": source_payload,
        "source_mapping_sha256": _sha256_record(source_payload),
        "realized_mapping": realized_payload,
        "realized_mapping_sha256": _sha256_record(realized_payload),
        "inverse_roundtrip_mapping_sha256": _sha256_record(
            _mapping_payload(
                roundtrip_width,
                roundtrip_height,
                roundtrip_mapping,
            )
        ),
        "inverse_roundtrip_equal": True,
        "one_atom_per_active_pe": True,
        "colocation_allowed": False,
        "device_footprint_claimed": False,
        "claim_boundary": _strict_false_claims(),
    }


def _d4_registry() -> dict[str, object]:
    actions: list[dict[str, object]] = []
    unique: list[dict[str, object]] = []
    representative_by_bytes: dict[bytes, str] = {}
    unique_index_by_action: dict[str, int] = {}
    for action_id in D4_ACTIONS:
        placement = _placement_record(action_id)
        realized = placement["realized_mapping"]
        realized_bytes = _canonical_bytes(realized)
        representative = representative_by_bytes.get(realized_bytes)
        if representative is None:
            representative = action_id
            representative_by_bytes[realized_bytes] = representative
            unique_index_by_action[representative] = len(unique)
            unique.append(
                {
                    "representative_action_id": representative,
                    "equivalent_action_ids": [action_id],
                    "realized_mapping": realized,
                    "realized_mapping_sha256": placement[
                        "realized_mapping_sha256"
                    ],
                }
            )
        else:
            equivalent = unique[
                unique_index_by_action[representative]
            ]["equivalent_action_ids"]
            if type(equivalent) is not list:
                raise AssertionError("D4 deduplication state is malformed")
            equivalent.append(action_id)
        actions.append(
            {
                "action_id": action_id,
                "inverse_action_id": placement["inverse_action_id"],
                "canonical_representative_action_id": representative,
                "deduplicated": representative != action_id,
                "realized_mapping": realized,
                "realized_mapping_sha256": placement[
                    "realized_mapping_sha256"
                ],
                "inverse_roundtrip_equal": True,
            }
        )
    return {
        "schema": "waferqeq.qeq-packing-d4-placement-registry",
        "version": 1,
        "status": "prefreeze-not-activated",
        "lift_id": LIFT_ID,
        "action_order": list(D4_ACTIONS),
        "all_eight_actions_evaluated": True,
        "canonical_deduplication": (
            "source-dimension-and-atom-mapping-canonical-bytes-first-action-v1"
        ),
        "actions": actions,
        "unique_placement_count": len(unique),
        "unique_placements": unique,
        "children_are_independent_samples": False,
        "children_are_null_replicates": False,
        "children_are_reseeded": False,
        "claim_boundary": _strict_false_claims(),
    }


def _graph_record() -> dict[str, object]:
    edges = _simple_edges()
    neighbors = {atom_id: set() for atom_id in ATOM_IDS}
    for left, right in edges:
        neighbors[left].add(right)
        neighbors[right].add(left)
    return {
        "schema": "waferqeq.qeq-packing-simple-undirected-graph",
        "version": 1,
        "status": "prefreeze-not-activated",
        "atom_ids": list(ATOM_IDS),
        "atom_count": len(ATOM_IDS),
        "logical_pair_count": len(edges),
        "edges": [[left, right] for left, right in edges],
        "adjacency": [
            {
                "atom_id": atom_id,
                "neighbor_atom_ids": sorted(neighbors[atom_id]),
            }
            for atom_id in ATOM_IDS
        ],
        "isolated_atoms_retained": True,
        "current_frame_only": True,
        "image_multiplicity_already_collapsed": True,
        "claim_boundary": _strict_false_claims(),
    }


def _axis_path(
    start: tuple[int, int],
    end: tuple[int, int],
) -> tuple[tuple[int, int], ...]:
    if start[1] == end[1] and start[0] != end[0]:
        step = 1 if end[0] > start[0] else -1
        return tuple(
            (x, start[1])
            for x in range(start[0], end[0] + step, step)
        )
    if start[0] == end[0] and start[1] != end[1]:
        step = 1 if end[1] > start[1] else -1
        return tuple(
            (start[0], y)
            for y in range(start[1], end[1] + step, step)
        )
    raise AssertionError("invalid suffix endpoints")


def _witness_record(action_id: str) -> dict[str, object]:
    graph = _graph_record()
    neighbor_map = {
        entry["atom_id"]: tuple(entry["neighbor_atom_ids"])
        for entry in graph["adjacency"]
    }
    placement = _placement_record(action_id)
    mapping = placement["realized_mapping"]["atom_to_coordinate"]
    coordinates = {
        entry["atom_id"]: tuple(entry["coordinate"]) for entry in mapping
    }
    selected: list[dict[str, object]] = []
    passing_triples = 0
    for source_index, source_lo in enumerate(ATOM_IDS):
        for source_hi in ATOM_IDS[source_index + 1 :]:
            terminals = sorted(
                set(neighbor_map[source_lo]) & set(neighbor_map[source_hi])
            )
            choices: list[tuple[tuple[object, ...], dict[str, object]]] = []
            for terminal in terminals:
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
                        f"vertical-u-to-v-{source_direction}-"
                        f"suffix-{suffix_direction}"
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
                        f"horizontal-u-to-v-{source_direction}-"
                        f"suffix-{suffix_direction}"
                    )
                else:
                    continue
                path = _axis_path(bend, (x_w, y_w))
                path_record = [[x, y] for x, y in path]
                path_bytes = _canonical_bytes(path_record)
                key = (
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
                    "directed_path_sha256": hashlib.sha256(
                        path_bytes
                    ).hexdigest(),
                    "suffix_link_count": len(path) - 1,
                    "selection_key": [
                        source_lo,
                        source_hi,
                        terminal,
                        orientation,
                        path_bytes.decode("ascii"),
                    ],
                }
                passing_triples += 1
                choices.append((key, witness))
            if choices:
                choices.sort(key=lambda item: item[0])
                selected.append(choices[0][1])
    return {
        "schema": "waferqeq.qeq-packing-suffix-witnesses",
        "version": 1,
        "status": "prefreeze-not-activated",
        "graph_sha256": _sha256_record(graph),
        "placement_mapping_sha256": placement["realized_mapping_sha256"],
        "placement_action_id": action_id,
        "source_pair_order": "source_atom_lo-source_atom_hi-ascending-v1",
        "terminal_order": "terminal_atom_id-ascending-v1",
        "per_pair_selection_order": [
            "source_atom_lo",
            "source_atom_hi",
            "terminal_atom_id",
            "normalized_orientation",
            "directed_path_bytes",
        ],
        "passing_triple_count": passing_triples,
        "selected_witness_count": len(selected),
        "selected_witnesses": selected,
        "complete_tree_match_required": False,
        "schedule_or_candidate_state_read": False,
        "claim_boundary": _strict_false_claims(),
    }


def _metric_record(action_id: str) -> dict[str, object]:
    graph = _graph_record()
    adjacency = {
        entry["atom_id"]: set(entry["neighbor_atom_ids"])
        for entry in graph["adjacency"]
    }
    common_pairs = 0
    common_triples = 0
    for source_index, source_lo in enumerate(ATOM_IDS):
        for source_hi in ATOM_IDS[source_index + 1 :]:
            count = len(adjacency[source_lo] & adjacency[source_hi])
            if count:
                common_pairs += 1
                common_triples += count
    witness = _witness_record(action_id)
    selected = witness["selected_witnesses"]
    suffix_edge_sum = sum(item["suffix_link_count"] for item in selected)
    possible_pairs = len(ATOM_IDS) * (len(ATOM_IDS) - 1) // 2
    return {
        "schema": "waferqeq.qeq-packing-occurrence-metrics",
        "version": 1,
        "status": "prefreeze-not-activated",
        "placement_action_id": action_id,
        "graph_sha256": _sha256_record(graph),
        "witness_record_sha256": _sha256_record(witness),
        "atom_count": len(ATOM_IDS),
        "possible_source_pairs": possible_pairs,
        "logical_pair_count": len(_simple_edges()),
        "common_source_pairs": common_pairs,
        "common_neighbor_triples": common_triples,
        "suffix_source_pairs": len(selected),
        "suffix_edge_sum": suffix_edge_sum,
        "fused_suffix_word_edge_sum": 2 * suffix_edge_sum,
        "common_pair_fraction": {
            "numerator": common_pairs,
            "denominator": possible_pairs,
        },
        "suffix_pair_fraction": {
            "numerator": len(selected),
            "denominator": possible_pairs,
        },
        "suffix_edge_mass": {
            "numerator": suffix_edge_sum,
            "denominator": possible_pairs,
        },
        "common_neighbor_triples_is_enrichment_statistic": False,
        "integer_metrics_only": True,
        "fused_payload_words_per_source": 2,
        "claim_boundary": _strict_false_claims(),
    }


def _metric_projection(record: dict[str, object]) -> dict[str, int]:
    return {field: record[field] for field in METRIC_FIELDS}  # type: ignore[misc]


def _expected_receipt(plan: dict[str, object]) -> dict[str, object]:
    graph = _graph_record()
    primary_placement = _placement_record(IDENTITY)
    d4_registry = _d4_registry()
    primary_witness = _witness_record(IDENTITY)
    primary_metric_record = _metric_record(IDENTITY)
    primary_metrics = _metric_projection(primary_metric_record)
    children = []
    for action_id in D4_ACTIONS[1:]:
        placement = _placement_record(action_id)
        witness = _witness_record(action_id)
        metric_record = _metric_record(action_id)
        metrics = _metric_projection(metric_record)
        if metrics != primary_metrics:
            raise AssertionError("independent D4 metric reconstruction drifted")
        children.append(
            {
                "action_id": action_id,
                "placement_record_sha256": _sha256_record(placement),
                "witness_record_sha256": _sha256_record(witness),
                "metric_record_sha256": _sha256_record(metric_record),
                "metrics": metrics,
                "equals_primary_metric_tuple": True,
                "independent_sample": False,
            }
        )
    claim_boundary = _strict_false_claims()
    frame: dict[str, object] = {
        "frame_slot_id": FRAME_ID,
        "source_kind": "synthetic-explicit-graph-v1",
        "status": "synthetic-software-qualification-pass",
        "raw_frame_sha256": _sha256_record(_fixture()),
        "c0_manifest_sha256": None,
        "c0_payload_sha256": None,
        "raw_source_reconstruction_receipt_sha256": None,
        "logical_demand_graph_kind": (
            "synthetic-simple-undirected-fixture-not-c0"
        ),
        "logical_demand_graph_sha256": _sha256_record(graph),
        "primary_placement_sha256": _sha256_record(primary_placement),
        "d4_placement_registry_sha256": _sha256_record(d4_registry),
        "witness_record_sha256": _sha256_record(primary_witness),
        "graph_null_receipt_sha256": None,
        "placement_null_receipt_sha256": None,
        **primary_metrics,
        "d4_verification_children": children,
        "claim_boundary": claim_boundary,
    }
    parent_plan = plan["ordered_parents"][0]  # type: ignore[index]
    return {
        "schema": RECEIPT_SCHEMA_ID,
        "version": 1,
        "receipt_id": RECEIPT_ID,
        "status": "synthetic-software-qualification-pass",
        "evidence_eligible": False,
        "protocol_sha256": plan["protocol_sha256"],
        "parent_lift_plan_sha256": _sha256_record(plan),
        "activation_receipt_sha256": None,
        "source_closure": plan["source_closure"],
        "activation_required_parameters": _activation_nulls(),
        "ordered_parent_receipts": [
            {
                "parent_id": PARENT_ID,
                "partition_id": PARTITION_ID,
                "parent_plan_record_sha256": _sha256_record(parent_plan),
                "status": "synthetic-software-qualification-pass",
                "ordered_frame_receipts": [frame],
                "parent_summary": {
                    "status": "synthetic-software-qualification-pass",
                    "frame_count": 1,
                    "equal_frame_mean_metrics": primary_metrics,
                    "inference_performed": False,
                    "null_center_computed": False,
                },
                "claim_boundary": claim_boundary,
            }
        ],
        "aggregate_claim_flags": claim_boundary,
        "claim_boundary": claim_boundary,
    }


def verify_pipeline_bytes(
    plan_raw: bytes,
    receipt_raw: bytes,
    *,
    request_real_activation: bool = False,
) -> dict[str, object]:
    """Verify exact producer bytes and independently reconstruct all bindings."""

    if type(request_real_activation) is not bool:
        raise SyntheticOccurrenceVerificationV1Error(
            "request_real_activation must be an exact Boolean"
        )
    if request_real_activation:
        raise SyntheticOccurrenceVerificationV1Error(
            "real activation is prohibited by the pre-C0 synthetic verifier"
        )
    plan = _parse_canonical(plan_raw, maximum_bytes=PLAN_MAX_BYTES)
    receipt = _parse_canonical(receipt_raw, maximum_bytes=RECEIPT_MAX_BYTES)
    if type(plan) is not dict or type(receipt) is not dict:
        raise SyntheticOccurrenceVerificationV1Error(
            "plan and receipt must be JSON objects"
        )
    expected_plan = _expected_plan()
    if plan_raw != _canonical_bytes(expected_plan):
        raise SyntheticOccurrenceVerificationV1Error(
            "plan differs from independent closed reconstruction"
        )
    expected_receipt = _expected_receipt(expected_plan)
    if receipt_raw != _canonical_bytes(expected_receipt):
        raise SyntheticOccurrenceVerificationV1Error(
            "receipt differs from independent closed reconstruction"
        )
    if receipt["parent_lift_plan_sha256"] != hashlib.sha256(plan_raw).hexdigest():
        raise SyntheticOccurrenceVerificationV1Error(
            "receipt does not bind the exact parent/lift plan"
        )
    frame = receipt["ordered_parent_receipts"][0]["ordered_frame_receipts"][0]
    metrics = {field: frame[field] for field in METRIC_FIELDS}
    if metrics != {
        "atom_count": 9,
        "possible_source_pairs": 36,
        "logical_pair_count": 4,
        "common_source_pairs": 3,
        "common_neighbor_triples": 3,
        "suffix_source_pairs": 2,
        "suffix_edge_sum": 4,
        "fused_suffix_word_edge_sum": 8,
    }:
        raise SyntheticOccurrenceVerificationV1Error(
            "synthetic fixture metrics are not the registered tuple"
        )
    verification_body = {
        "schema": "waferqeq.synthetic-occurrence-pipeline-verification",
        "version": 1,
        "verifier_id": VERIFIER_ID,
        "status": "pass",
        "plan_sha256": hashlib.sha256(plan_raw).hexdigest(),
        "receipt_sha256": hashlib.sha256(receipt_raw).hexdigest(),
        "verified_parent_count": 1,
        "verified_frame_count": 1,
        "verified_d4_action_count": 8,
        "verified_metric_tuple": metrics,
        "producer_imported": False,
        "chemistry_contract_imported": False,
        "c0_imported": False,
        "compiler_imported": False,
        "real_activation": False,
        "evidence_eligible": False,
        "claim_boundary": _strict_false_claims(),
    }
    result = dict(verification_body)
    result["verification_sha256"] = _sha256_record(verification_body)
    return result


def _read_bounded(path: Path, *, maximum_bytes: int) -> bytes:
    """Read one stable regular file through a single bounded descriptor."""

    if not isinstance(path, Path):
        raise SyntheticOccurrenceVerificationV1Error(
            "input path must be a pathlib.Path"
        )
    if type(maximum_bytes) is not int or maximum_bytes < 0:
        raise SyntheticOccurrenceVerificationV1Error(
            "maximum_bytes must be a nonnegative exact integer"
        )
    path_stat = path.lstat()
    if stat.S_ISLNK(path_stat.st_mode):
        raise SyntheticOccurrenceVerificationV1Error(
            f"refusing symlink input: {path}"
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened_stat = os.fstat(descriptor)
        if not stat.S_ISREG(opened_stat.st_mode):
            raise SyntheticOccurrenceVerificationV1Error(
                f"input is not a regular file: {path}"
            )
        path_identity = (path_stat.st_dev, path_stat.st_ino)
        opened_identity = (opened_stat.st_dev, opened_stat.st_ino)
        if path_identity != opened_identity:
            raise SyntheticOccurrenceVerificationV1Error(
                f"input path changed while opening: {path}"
            )
        opened_path_stat = path.lstat()
        if (
            stat.S_ISLNK(opened_path_stat.st_mode)
            or (opened_path_stat.st_dev, opened_path_stat.st_ino)
            != opened_identity
        ):
            raise SyntheticOccurrenceVerificationV1Error(
                f"input path changed while opening: {path}"
            )
        if opened_stat.st_size > maximum_bytes:
            raise SyntheticOccurrenceVerificationV1Error(
                f"input exceeds {maximum_bytes} bytes before read"
            )
        with os.fdopen(descriptor, "rb", closefd=True) as stream:
            descriptor = -1
            raw = stream.read(maximum_bytes + 1)
            after_stat = os.fstat(stream.fileno())
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    if len(raw) > maximum_bytes:
        raise SyntheticOccurrenceVerificationV1Error(
            f"input exceeds {maximum_bytes} bytes during read"
        )
    final_path_stat = path.lstat()
    if (
        stat.S_ISLNK(final_path_stat.st_mode)
        or (final_path_stat.st_dev, final_path_stat.st_ino)
        != opened_identity
        or after_stat.st_size != opened_stat.st_size
        or after_stat.st_mtime_ns != opened_stat.st_mtime_ns
        or len(raw) != after_stat.st_size
    ):
        raise SyntheticOccurrenceVerificationV1Error(
            f"input changed while reading: {path}"
        )
    return raw


def _build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Independently verify the pre-C0 synthetic chemistry occurrence "
            "parent/lift plan and bound receipt."
        )
    )
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--request-real-activation", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _build_argument_parser().parse_args(argv)
    try:
        plan_raw = _read_bounded(
            arguments.plan,
            maximum_bytes=PLAN_MAX_BYTES,
        )
        receipt_raw = _read_bounded(
            arguments.receipt,
            maximum_bytes=RECEIPT_MAX_BYTES,
        )
        verification = verify_pipeline_bytes(
            plan_raw,
            receipt_raw,
            request_real_activation=arguments.request_real_activation,
        )
    except (OSError, SyntheticOccurrenceVerificationV1Error) as error:
        sys.stderr.write(f"synthetic occurrence verification failed: {error}\n")
        return 1
    sys.stdout.write(_canonical_bytes(verification).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
