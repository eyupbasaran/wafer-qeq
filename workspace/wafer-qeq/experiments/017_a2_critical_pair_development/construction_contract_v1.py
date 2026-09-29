"""Scalar, outcome-free construction rules for Experiment017 v3.

This module freezes pressure tiers, span predicates, background-role
selection, exact-oracle lower bounds, and failure precedence.  It does not
place a source or terminal, construct a tree or schedule, or inspect an
optimizer/simulator outcome.
"""

from __future__ import annotations

import hashlib


CONTRACT_SCHEMA = "waferqeq.a2-critical-pair-construction-scalars"
CONTRACT_VERSION = 1
CONTRACT_ID = "A2-CP-DEV-v3-construction-scalars-v1"

PRESSURE_TIERS = ("loose", "knee", "tight")
SPAN_TIERS = ("local", "mixed", "global")
BACKGROUND_TIERS = ("zero", "one-third", "two-thirds")
VALIDATED_EXACT_ORACLE_EVENT_CAP = 16

FAILURE_PRECEDENCE = (
    "schema-invalid",
    "parent-binding-invalid",
    "transform-invalid",
    "general-cardinality-infeasible",
    "motif-domain-infeasible",
    "embedding-domain-empty",
    "span-unsatisfied",
    "background-placement-unsatisfied",
    "profile-serial-feasibility-failed",
    "oracle-minimum-event-bound-exceeded",
    "candidate-family-presence-failed",
    "oracle-candidate-state-event-cap-exceeded",
    "candidate-equivariance-failed",
    "independent-reconstruction-mismatch",
)

_BACKGROUND_DOMAIN = b"A2-CP-DEV-v3-background-rank-v1\x00"


class ConstructionContractV1Error(ValueError):
    """Raised when scalar construction inputs violate the v1 contract."""


def _positive_integer(name: str, value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ConstructionContractV1Error(f"{name} must be a positive integer")
    return value


def _sha256(name: str, value: object) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ConstructionContractV1Error(f"{name} must be a lowercase SHA-256 digest")
    return value


def pressure_profile_record_v1(
    *,
    payload_words: int,
    tier: str,
) -> dict[str, object]:
    """Derive every abstract-profile field from payload and pressure tier."""

    payload_words = _positive_integer("payload_words", payload_words)
    if tier not in PRESSURE_TIERS:
        raise ConstructionContractV1Error("unknown resource-pressure tier")
    multiplier = {"tight": 1, "knee": 2, "loose": 4}[tier]
    slots = multiplier
    endpoint_capacity = 2 if tier == "loose" else 1
    sender_names = (
        ("sender:send0", "sender:send1") if tier == "loose" else ("sender:send0",)
    )
    receiver_names = (
        ("receiver:recv0", "receiver:recv1") if tier == "loose" else ("receiver:recv0",)
    )
    resources = {name: 1 for name in sorted((*sender_names, *receiver_names))}
    return {
        "schema": "waferqeq.abstract-link-slot-profile",
        "version": 1,
        "kind": "abstract-profile",
        "profile_id": (f"a2-cp-v3-pressure-v1:{tier}:payload-{payload_words}"),
        "slots_per_epoch": slots,
        "max_batch_words": multiplier * payload_words,
        "max_outgoing_batches_per_pe_slot": endpoint_capacity,
        "max_incoming_batches_per_pe_slot": endpoint_capacity,
        "max_resident_words_per_pe": multiplier * payload_words,
        "resource_capacities": resources,
    }


def span_threshold_record_v1(
    *,
    width: int,
    height: int,
) -> dict[str, int]:
    """Return the exact registered local/global Manhattan thresholds."""

    width = _positive_integer("width", width)
    height = _positive_integer("height", height)
    diameter = width + height - 2
    if diameter < 3:
        raise ConstructionContractV1Error(
            "registered span tiers require mesh diameter at least three"
        )
    local_maximum = max(1, diameter // 3)
    global_minimum = (2 * diameter + 2) // 3
    if not 1 <= local_maximum < global_minimum <= diameter:
        raise AssertionError("span thresholds are not strictly separated")
    return {
        "manhattan_diameter": diameter,
        "local_maximum": local_maximum,
        "global_minimum": global_minimum,
    }


def span_predicate_v1(
    *,
    width: int,
    height: int,
    tier: str,
    remote_terminals_per_value: int,
    focal_distances: tuple[tuple[int, ...], tuple[int, ...]],
) -> bool:
    """Evaluate a span tier over both complete focal distance groups."""

    if tier not in SPAN_TIERS:
        raise ConstructionContractV1Error("unknown source-terminal span tier")
    remote_terminals_per_value = _positive_integer(
        "remote_terminals_per_value",
        remote_terminals_per_value,
    )
    if (
        not isinstance(focal_distances, tuple)
        or len(focal_distances) != 2
        or any(
            not isinstance(group, tuple) or len(group) != remote_terminals_per_value
            for group in focal_distances
        )
    ):
        raise ConstructionContractV1Error(
            "focal distances must contain two complete remote-terminal groups"
        )
    flattened = tuple(distance for group in focal_distances for distance in group)
    thresholds = span_threshold_record_v1(width=width, height=height)
    diameter = thresholds["manhattan_diameter"]
    if any(
        not isinstance(distance, int)
        or isinstance(distance, bool)
        or not 1 <= distance <= diameter
        for distance in flattened
    ):
        raise ConstructionContractV1Error(
            "focal distance is outside the non-source mesh domain"
        )
    local_maximum = thresholds["local_maximum"]
    global_minimum = thresholds["global_minimum"]
    if tier == "local":
        return all(distance <= local_maximum for distance in flattened)
    if tier == "global":
        return all(distance >= global_minimum for distance in flattened)
    return any(distance <= local_maximum for distance in flattened) and any(
        distance >= global_minimum for distance in flattened
    )


def background_value_count_v1(
    *,
    value_count: int,
    tier: str,
) -> int:
    """Return the exact active-background count among nonfocal values."""

    value_count = _positive_integer("value_count", value_count)
    if value_count < 2:
        raise ConstructionContractV1Error("value_count must include two focal values")
    if tier not in BACKGROUND_TIERS:
        raise ConstructionContractV1Error("unknown background-load tier")
    nonfocal_count = value_count - 2
    if tier == "zero":
        return 0
    if nonfocal_count == 0:
        raise ConstructionContractV1Error(
            "nonzero background tier requires at least one nonfocal value"
        )
    if tier == "one-third":
        return (nonfocal_count + 2) // 3
    return (2 * nonfocal_count + 2) // 3


def background_role_partition_v1(
    *,
    cluster_seed_sha256: str,
    value_count: int,
    tier: str,
) -> dict[str, object]:
    """Hash-rank semantic roles once per parent/metamorphic cluster."""

    digest = bytes.fromhex(_sha256("cluster_seed_sha256", cluster_seed_sha256))
    value_count = _positive_integer("value_count", value_count)
    if value_count < 2:
        raise ConstructionContractV1Error("value_count must include two focal values")
    active_count = background_value_count_v1(
        value_count=value_count,
        tier=tier,
    )
    ranked = sorted(
        range(2, value_count),
        key=lambda role_ordinal: (
            hashlib.sha256(
                _BACKGROUND_DOMAIN + digest + role_ordinal.to_bytes(8, "big")
            ).digest(),
            role_ordinal,
        ),
    )
    active = tuple(sorted(ranked[:active_count]))
    passive = tuple(sorted(ranked[active_count:]))
    return {
        "formula_id": "a2-cp-v3-background-rank-v1",
        "focal_role_ordinals": [0, 1],
        "active_background_role_ordinals": list(active),
        "passive_nonfocal_role_ordinals": list(passive),
        "active_background_count": active_count,
        "nonfocal_count": value_count - 2,
        "cluster_seed_sha256": cluster_seed_sha256,
        "outcome_adaptive": False,
    }


def minimum_tree_event_count_v1(
    *,
    value_count: int,
    remote_terminals_per_value: int,
) -> int:
    """Return the topology-only lower bound V*R on transfer events."""

    value_count = _positive_integer("value_count", value_count)
    remote_terminals_per_value = _positive_integer(
        "remote_terminals_per_value",
        remote_terminals_per_value,
    )
    return value_count * remote_terminals_per_value


def exact_oracle_event_cap_record_v1(
    *,
    value_count: int,
    remote_terminals_per_value: int,
) -> dict[str, object]:
    """Record whether the necessary event lower bound fits current custody."""

    minimum = minimum_tree_event_count_v1(
        value_count=value_count,
        remote_terminals_per_value=remote_terminals_per_value,
    )
    return {
        "validated_event_cap": VALIDATED_EXACT_ORACLE_EVENT_CAP,
        "minimum_tree_event_count": minimum,
        "necessary_bound_passed": (minimum <= VALIDATED_EXACT_ORACLE_EVENT_CAP),
        "sufficient_feasibility_claimed": False,
    }


def construction_scalar_record_v1(
    *,
    case_plan_sha256: str,
    cluster_seed_sha256: str,
    width: int,
    height: int,
    value_count: int,
    remote_terminals_per_value: int,
    payload_words: int,
    resource_pressure: str,
    source_terminal_span: str,
    background_load: str,
) -> dict[str, object]:
    """Bind all scalar rules without constructing placement or outcomes."""

    width = _positive_integer("width", width)
    height = _positive_integer("height", height)
    value_count = _positive_integer("value_count", value_count)
    remote_terminals_per_value = _positive_integer(
        "remote_terminals_per_value",
        remote_terminals_per_value,
    )
    payload_words = _positive_integer("payload_words", payload_words)
    if value_count < 2:
        raise ConstructionContractV1Error("value_count must reserve two focal roles")
    if remote_terminals_per_value > width * height - 1:
        raise ConstructionContractV1Error(
            "remote terminal count exceeds distinct non-source PEs"
        )
    if source_terminal_span not in SPAN_TIERS:
        raise ConstructionContractV1Error("unknown source-terminal span tier")
    span_thresholds = span_threshold_record_v1(width=width, height=height)
    return {
        "schema": CONTRACT_SCHEMA,
        "version": CONTRACT_VERSION,
        "contract_id": CONTRACT_ID,
        "case_plan_sha256": _sha256(
            "case_plan_sha256",
            case_plan_sha256,
        ),
        "cluster_seed_sha256": _sha256(
            "cluster_seed_sha256",
            cluster_seed_sha256,
        ),
        "mesh": {"width": width, "height": height},
        "value_count": value_count,
        "remote_terminals_per_value": remote_terminals_per_value,
        "pressure": {
            "formula_id": "a2-cp-v3-pressure-v1",
            "tier": resource_pressure,
            "payload_words": payload_words,
            "outcome_adaptive": False,
            "abstract_profile": pressure_profile_record_v1(
                payload_words=payload_words,
                tier=resource_pressure,
            ),
        },
        "span": {
            "tier": source_terminal_span,
            "thresholds": span_thresholds,
            "remote_terminals_per_value": remote_terminals_per_value,
            "predicate_requires_bound_source_terminal_groups": True,
        },
        "background": {
            "tier": background_load,
            "formula_id": "a2-cp-v3-background-count-ceil-v1",
            "partition": background_role_partition_v1(
                cluster_seed_sha256=cluster_seed_sha256,
                value_count=value_count,
                tier=background_load,
            ),
        },
        "exact_oracle_event_bound": exact_oracle_event_cap_record_v1(
            value_count=value_count,
            remote_terminals_per_value=remote_terminals_per_value,
        ),
        "failure_precedence": list(FAILURE_PRECEDENCE),
        "placement_constructed": False,
        "tree_constructed": False,
        "schedule_constructed": False,
        "optimizer_executed": False,
        "simulator_or_device_used": False,
        "evidence_eligible": False,
    }
