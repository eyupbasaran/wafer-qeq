"""Outcome-free square-family contract for the Experiment017 strict pair.

The records in this module freeze a finite exact-oracle registration
(``m=1,2,3``) inside the separately proved structural family for every
positive integer ``m``.  They contain no schedule, optimizer trace, chemistry
outcome, simulator result, or device result.
"""

from __future__ import annotations

import hashlib
import json


MEMBER_SCHEMA = "waferqeq.a2-critical-pair-square-family-member"
REGISTRY_SCHEMA = "waferqeq.a2-critical-pair-square-family-registry"
CONTRACT_VERSION = 1
FAMILY_ID = "A2-CP-DEV-v3-square-strict-pair-family-v1"
REGISTERED_EXACT_M_VALUES = (1, 2, 3)
VALIDATED_EXACT_ORACLE_EVENT_CAP = 16
STATE_ORDER = ("II", "AI", "IA", "AA")
OBJECTIVE_FIELD_ORDER = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
)

Coordinate = tuple[int, int]
Path = tuple[Coordinate, ...]
Edge = tuple[Coordinate, Coordinate]


class StrictPairFamilyContractV1Error(ValueError):
    """Raised when a square-family member is outside the frozen contract."""


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _registered_m(value: object) -> int:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value not in REGISTERED_EXACT_M_VALUES
    ):
        raise StrictPairFamilyContractV1Error(
            "m is outside the registered exact-oracle range"
        )
    return value


def _path_edges(path: Path) -> tuple[Edge, ...]:
    if len(path) < 2:
        raise AssertionError("family path has no edge")
    edges = tuple(zip(path, path[1:]))
    if any(
        abs(source[0] - target[0]) + abs(source[1] - target[1]) != 1
        for source, target in edges
    ):
        raise AssertionError("family path contains a nonunit edge")
    return edges


def _path_record(path: Path) -> list[list[int]]:
    return [[x, y] for x, y in path]


def _role_paths(m: int) -> tuple[tuple[Path, Path], tuple[Path, Path]]:
    incumbent_0 = tuple((m, y) for y in range(m, -1, -1)) + tuple(
        (x, 0) for x in range(m - 1, -1, -1)
    )
    alternative_0 = tuple((x, m) for x in range(m, -1, -1)) + tuple(
        (0, y) for y in range(m - 1, -1, -1)
    )
    incumbent_1 = tuple((2 * m, y) for y in range(m, -1, -1)) + tuple(
        (x, 0) for x in range(2 * m - 1, -1, -1)
    )
    alternative_1 = tuple((x, m) for x in range(2 * m, -1, -1)) + tuple(
        (0, y) for y in range(m - 1, -1, -1)
    )
    return (
        (incumbent_0, alternative_0),
        (incumbent_1, alternative_1),
    )


def _unit_payload_objectives(
    m: int,
    *,
    capacity_multiplier: int,
) -> list[list[int]]:
    epochs = 3 * m
    hops = 5 * m
    transit = 5 * m - 2
    if capacity_multiplier == 2:
        batches = (4 * m, 5 * m, 5 * m, 3 * m)
        maximum_link_batches = (1, 1, 1, 1)
    elif capacity_multiplier == 1:
        batches = (5 * m, 5 * m, 5 * m, 5 * m)
        maximum_link_batches = (2, 1, 1, 2)
    else:
        raise AssertionError("unknown capacity multiplier")
    return [
        [
            epochs,
            batches[index],
            maximum_link_batches[index],
            hops,
            transit,
        ]
        for index in range(len(STATE_ORDER))
    ]


def _production_portfolio_expectation(m: int) -> dict[str, object]:
    if m == 1:
        families = [["pruned-xy"], ["pruned-xy"]]
        capacity_p_state_id = "IA"
        capacity_p_families = ["incumbent", "pruned-xy"]
    else:
        families = [
            [
                "pruned-xy",
                "congestion-priced-terminal-attachment",
            ],
            [
                "pruned-xy",
                "congestion-priced-terminal-attachment",
            ],
        ]
        if m == 2:
            capacity_p_state_id = "A0+C1"
            capacity_p_families = [
                "pruned-xy",
                "congestion-priced-terminal-attachment",
            ]
        elif m == 3:
            capacity_p_state_id = "I0+C1"
            capacity_p_families = [
                "incumbent",
                "congestion-priced-terminal-attachment",
            ]
        else:
            raise AssertionError("registered member lacks a portfolio expectation")
    return {
        "candidate_families_by_role": families,
        "capacity_2p_a1_expected_state_id": "II",
        "capacity_2p_a2_expected_state_id": "AA",
        "capacity_2p_a2_expected_move_families": [
            "pruned-xy",
            "pruned-xy",
        ],
        "capacity_p_a1_a2_identical_path_bytes_required": True,
        "capacity_p_expected_state_id": capacity_p_state_id,
        "capacity_p_expected_families_by_role": capacity_p_families,
        "capacity_p_ia_generalized_beyond_m1": False,
    }


def strict_pair_family_member_record_v1(m: int) -> dict[str, object]:
    """Return one canonical source-only record in the exact registered range."""

    m = _registered_m(m)
    width = 2 * m + 1
    paths = _role_paths(m)
    overlap_counts = []
    for left_key, right_key in ((0, 0), (1, 0), (0, 1), (1, 1)):
        left_edges = set(_path_edges(paths[0][left_key]))
        right_edges = set(_path_edges(paths[1][right_key]))
        overlap_counts.append(len(left_edges & right_edges))
    if overlap_counts != [m, 0, 0, 2 * m]:
        raise AssertionError("family overlap construction drifted")
    event_count = 5 * m
    if event_count > VALIDATED_EXACT_ORACLE_EVENT_CAP:
        raise AssertionError("registered family member exceeds the oracle cap")
    return {
        "schema": MEMBER_SCHEMA,
        "version": CONTRACT_VERSION,
        "family_id": FAMILY_ID,
        "member_id": f"a2-cp-v3-square-strict-pair-m{m}-v1",
        "m": m,
        "dimensions": {"width": width, "height": width},
        "pe_serialization": "row-major-y-times-width-plus-x-v1",
        "common_consumer": [0, 0],
        "roles": [
            {
                "role_ordinal": role,
                "source": [m, m] if role == 0 else [2 * m, m],
                "remote_terminal": [0, 0],
                "incumbent_family_id": "pruned-yx",
                "alternative_family_id": "pruned-xy",
                "incumbent_path": _path_record(paths[role][0]),
                "alternative_path": _path_record(paths[role][1]),
                "incumbent_edge_count": len(paths[role][0]) - 1,
                "alternative_edge_count": len(paths[role][1]) - 1,
                "terminal_depth": (2 + role) * m,
            }
            for role in range(2)
        ],
        "state_order": list(STATE_ORDER),
        "structural_invariants": {
            "directed_cross_role_overlap_counts": overlap_counts,
            "total_focal_edge_incidence_by_state": [event_count] * 4,
            "role_terminal_depths": [2 * m, 3 * m],
            "payload_word_hop_coefficient": 5 * m,
            "transit_resident_word_coefficient": 5 * m - 2,
            "occupied_epoch_prediction": 3 * m,
            "ordinary_transit_merge_required_in_ii": True,
            "local_plus_transit_merge_required_in_aa": True,
            "role1_alternative_visits_role0_source": True,
        },
        "production_portfolio_expectation": (_production_portfolio_expectation(m)),
        "capacity_contract": {
            "payload_symbol": "p-positive-integer",
            "only_max_batch_words_changes": True,
            "shared_profile_fields": {
                "slots_per_epoch": 1,
                "max_outgoing_batches_per_pe_slot": 1,
                "max_incoming_batches_per_pe_slot": 1,
                "max_resident_words_multiplier": 4,
                "resource_capacities": {
                    "receiver:recv0": 1,
                    "sender:send0": 1,
                },
            },
            "capacity_2p": {
                "max_batch_words_multiplier": 2,
                "unit_payload_objectives_by_state": _unit_payload_objectives(
                    m,
                    capacity_multiplier=2,
                ),
                "a1_expected_state": "II",
                "a2_expected_state": "AA",
                "strict_pair_expected": True,
            },
            "capacity_p": {
                "max_batch_words_multiplier": 1,
                "unit_payload_objectives_by_state": _unit_payload_objectives(
                    m,
                    capacity_multiplier=1,
                ),
                "registered_four_state_optimal_states": ["AI", "IA"],
                "production_a1_a2_identical_path_bytes_required": True,
                "production_endpoint_is_four_state_ia_only_for_m1": True,
                "strict_pair_expected": False,
            },
        },
        "exact_oracle_boundary": {
            "event_count": event_count,
            "validated_event_cap": VALIDATED_EXACT_ORACLE_EVENT_CAP,
            "registered_exact_member": True,
        },
        "claim_boundary": {
            "structural_all_positive_m_theorem_recorded_separately": True,
            "production_candidate_presence_claimed_by_record": False,
            "exact_oracle_execution_claimed_by_record": False,
            "production_optimizer_all_m_claimed": False,
            "runtime_merge_support_claimed": False,
            "chemistry_occurrence_claimed": False,
            "simulator_or_device_used": False,
            "physical_wse3_claimed": False,
            "evidence_eligible": False,
        },
    }


def strict_pair_family_member_bytes_v1(m: int) -> bytes:
    """Return canonical ASCII JSON bytes for one registered member."""

    return _canonical_bytes(strict_pair_family_member_record_v1(m))


def strict_pair_family_member_sha256_v1(m: int) -> str:
    """Return the canonical digest of one registered member."""

    return hashlib.sha256(strict_pair_family_member_bytes_v1(m)).hexdigest()


def strict_pair_family_registry_record_v1() -> dict[str, object]:
    """Return the finite exact registration and its structural theorem boundary."""

    return {
        "schema": REGISTRY_SCHEMA,
        "version": CONTRACT_VERSION,
        "family_id": FAMILY_ID,
        "structural_theorem_domain": "all-positive-integer-m",
        "registered_exact_m_values": list(REGISTERED_EXACT_M_VALUES),
        "registered_range_rule": (
            "all positive m with 5*m <= validated_exact_oracle_event_cap"
        ),
        "validated_exact_oracle_event_cap": VALIDATED_EXACT_ORACLE_EVENT_CAP,
        "members": [
            {
                "m": m,
                "member_id": f"a2-cp-v3-square-strict-pair-m{m}-v1",
                "member_sha256": strict_pair_family_member_sha256_v1(m),
            }
            for m in REGISTERED_EXACT_M_VALUES
        ],
        "objective_field_order": list(OBJECTIVE_FIELD_ORDER),
        "structural_formula_ids": [
            "overlap-m-0-0-2m-v1",
            "batch-2p-4m-5m-5m-3m-v1",
            "batch-p-5m-all-v1",
            "epochs-3m-v1",
            "word-hops-5mp-v1",
            "transit-resident-5m-minus-2-times-p-v1",
        ],
        "runtime_merge_support_required": True,
        "production_optimizer_all_m_claimed": False,
        "chemistry_occurrence_claimed": False,
        "simulator_or_device_used": False,
        "physical_wse3_claimed": False,
        "evidence_eligible": False,
    }


def strict_pair_family_registry_bytes_v1() -> bytes:
    """Return canonical ASCII JSON bytes for the family registry."""

    return _canonical_bytes(strict_pair_family_registry_record_v1())


def strict_pair_family_registry_sha256_v1() -> str:
    """Return the canonical family-registry digest."""

    return hashlib.sha256(strict_pair_family_registry_bytes_v1()).hexdigest()
