"""Independent verifier for Experiment017 square strict-pair family records.

This tool intentionally imports neither the producer contract nor
``waferqeq_compiler``.  It reconstructs every registered byte from primitive
integer ``m`` and rejects any deviation before emitting a canonical receipt.
"""

from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from typing import Any


MEMBER_SCHEMA = "waferqeq.a2-critical-pair-square-family-member"
REGISTRY_SCHEMA = "waferqeq.a2-critical-pair-square-family-registry"
RECEIPT_SCHEMA = "waferqeq.a2-critical-pair-square-family-verification"
VERSION = 1
FAMILY_ID = "A2-CP-DEV-v3-square-strict-pair-family-v1"
VERIFIER_ID = "experiment017-square-strict-pair-independent-v1"
REGISTERED_M_VALUES = (1, 2, 3)
EVENT_CAP = 16
STATE_ORDER = ("II", "AI", "IA", "AA")
OBJECTIVE_FIELDS = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
)
MAX_INPUT_BYTES = 1024 * 1024
MAX_INTEGER_DIGITS = 32


class StrictPairFamilyVerificationError(ValueError):
    """Raised when an input family record differs from independent bytes."""


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _pairs_without_duplicates(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise StrictPairFamilyVerificationError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _bounded_integer(value: str) -> int:
    if len(value.lstrip("-")) > MAX_INTEGER_DIGITS:
        raise StrictPairFamilyVerificationError("JSON integer is too large")
    return int(value)


def _registered_m(value: object) -> int:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value not in REGISTERED_M_VALUES
    ):
        raise StrictPairFamilyVerificationError(
            "m is outside the registered exact range"
        )
    return value


def _paths(m: int) -> list[list[list[list[int]]]]:
    i0 = [[m, y] for y in range(m, -1, -1)] + [[x, 0] for x in range(m - 1, -1, -1)]
    a0 = [[x, m] for x in range(m, -1, -1)] + [[0, y] for y in range(m - 1, -1, -1)]
    i1 = [[2 * m, y] for y in range(m, -1, -1)] + [
        [x, 0] for x in range(2 * m - 1, -1, -1)
    ]
    a1 = [[x, m] for x in range(2 * m, -1, -1)] + [[0, y] for y in range(m - 1, -1, -1)]
    return [[i0, a0], [i1, a1]]


def _objectives(m: int, capacity_multiplier: int) -> list[list[int]]:
    if capacity_multiplier == 2:
        batches = [4 * m, 5 * m, 5 * m, 3 * m]
        links = [1, 1, 1, 1]
    elif capacity_multiplier == 1:
        batches = [5 * m] * 4
        links = [2, 1, 1, 2]
    else:
        raise AssertionError("unknown capacity")
    return [
        [3 * m, batches[index], links[index], 5 * m, 5 * m - 2] for index in range(4)
    ]


def _portfolio(m: int) -> dict[str, object]:
    if m == 1:
        families = [["pruned-xy"], ["pruned-xy"]]
        state = "IA"
        endpoint = ["incumbent", "pruned-xy"]
    elif m == 2:
        families = [
            ["pruned-xy", "congestion-priced-terminal-attachment"],
            ["pruned-xy", "congestion-priced-terminal-attachment"],
        ]
        state = "A0+C1"
        endpoint = [
            "pruned-xy",
            "congestion-priced-terminal-attachment",
        ]
    elif m == 3:
        families = [
            ["pruned-xy", "congestion-priced-terminal-attachment"],
            ["pruned-xy", "congestion-priced-terminal-attachment"],
        ]
        state = "I0+C1"
        endpoint = [
            "incumbent",
            "congestion-priced-terminal-attachment",
        ]
    else:
        raise AssertionError("registered m is not reconstructed")
    return {
        "candidate_families_by_role": families,
        "capacity_2p_a1_expected_state_id": "II",
        "capacity_2p_a2_expected_state_id": "AA",
        "capacity_2p_a2_expected_move_families": [
            "pruned-xy",
            "pruned-xy",
        ],
        "capacity_p_a1_a2_identical_path_bytes_required": True,
        "capacity_p_expected_state_id": state,
        "capacity_p_expected_families_by_role": endpoint,
        "capacity_p_ia_generalized_beyond_m1": False,
    }


def independent_fixed_path_objective(
    *,
    m: int,
    payload_words: int,
    capacity_multiplier: int,
    state: str,
) -> tuple[int, int, int, int, int]:
    """Solve one bounded fixed-path cell without production scheduling helpers.

    The dynamic program enumerates every non-idle epoch action.  It preserves
    all componentwise-nondominated directed-link count vectors after first
    minimizing epochs and batches, which is sufficient to minimize the third
    objective component from an empty prefix.
    """

    m = _registered_m(m)
    if (
        not isinstance(payload_words, int)
        or isinstance(payload_words, bool)
        or payload_words not in (1, 2)
    ):
        raise StrictPairFamilyVerificationError(
            "payload_words is outside the bounded exact domain"
        )
    if (
        not isinstance(capacity_multiplier, int)
        or isinstance(capacity_multiplier, bool)
        or capacity_multiplier not in (1, 2)
    ):
        raise StrictPairFamilyVerificationError(
            "capacity_multiplier is outside the bounded exact domain"
        )
    if state not in STATE_ORDER:
        raise StrictPairFamilyVerificationError(
            "state is outside the bounded exact domain"
        )

    all_paths = _paths(m)
    selected_paths = [
        all_paths[role][1 if state[role] == "A" else 0] for role in range(2)
    ]
    role_edges = [
        tuple((tuple(source), tuple(target)) for source, target in zip(path, path[1:]))
        for path in selected_paths
    ]
    link_order = tuple(sorted(set(role_edges[0]) | set(role_edges[1])))
    link_index = {edge: index for index, edge in enumerate(link_order)}
    zero_counts = (0,) * len(link_order)
    max_batch_words = capacity_multiplier * payload_words

    def add_counts(
        counts: tuple[int, ...],
        increments: tuple[int, ...],
    ) -> tuple[int, ...]:
        return tuple(count + increment for count, increment in zip(counts, increments))

    def nondominated(
        vectors: set[tuple[int, ...]],
    ) -> tuple[tuple[int, ...], ...]:
        retained = []
        for candidate in sorted(vectors):
            if any(
                other != candidate
                and all(left <= right for left, right in zip(other, candidate))
                for other in vectors
            ):
                continue
            retained.append(candidate)
        return tuple(retained)

    @lru_cache(maxsize=None)
    def continuations(
        index0: int,
        index1: int,
    ) -> tuple[int, int, tuple[tuple[int, ...], ...]]:
        indices = (index0, index1)
        if all(index == len(role_edges[role]) for role, index in enumerate(indices)):
            return 0, 0, (zero_counts,)

        actions: list[tuple[tuple[int, ...], int, tuple[int, ...]]] = []
        ready = [
            role_edges[role][indices[role]]
            if indices[role] < len(role_edges[role])
            else None
            for role in range(2)
        ]
        for role, edge in enumerate(ready):
            if edge is None:
                continue
            increments = [0] * len(link_order)
            increments[link_index[edge]] = 1
            next_indices = list(indices)
            next_indices[role] += 1
            actions.append((tuple(next_indices), 1, tuple(increments)))

        edge0, edge1 = ready
        if edge0 is not None and edge1 is not None:
            if edge0 == edge1:
                if 2 * payload_words <= max_batch_words:
                    increments = [0] * len(link_order)
                    increments[link_index[edge0]] = 1
                    actions.append(((index0 + 1, index1 + 1), 1, tuple(increments)))
            elif edge0[0] != edge1[0] and edge0[1] != edge1[1]:
                increments = [0] * len(link_order)
                increments[link_index[edge0]] += 1
                increments[link_index[edge1]] += 1
                actions.append(((index0 + 1, index1 + 1), 2, tuple(increments)))

        outcomes: list[tuple[int, int, tuple[int, ...]]] = []
        for next_indices, action_batches, action_counts in actions:
            child_epochs, child_batches, child_vectors = continuations(*next_indices)
            for child_counts in child_vectors:
                outcomes.append(
                    (
                        child_epochs + 1,
                        child_batches + action_batches,
                        add_counts(action_counts, child_counts),
                    )
                )

        minimum_epochs = min(outcome[0] for outcome in outcomes)
        epoch_outcomes = [
            outcome for outcome in outcomes if outcome[0] == minimum_epochs
        ]
        minimum_batches = min(outcome[1] for outcome in epoch_outcomes)
        count_vectors = {
            outcome[2] for outcome in epoch_outcomes if outcome[1] == minimum_batches
        }
        return minimum_epochs, minimum_batches, nondominated(count_vectors)

    epochs, batches, count_vectors = continuations(0, 0)
    maximum_link_batches = min(max(vector, default=0) for vector in count_vectors)
    edge_count = sum(len(edges) for edges in role_edges)
    transit_memberships = sum(len(edges) - 1 for edges in role_edges)
    return (
        epochs,
        batches,
        maximum_link_batches,
        edge_count * payload_words,
        transit_memberships * payload_words,
    )


def _verify_bounded_exact_cells(m_values: tuple[int, ...]) -> int:
    verified_cells = 0
    for m in m_values:
        member = _expected_member(m)
        for payload_words in (1, 2):
            for capacity_key, capacity_multiplier in (
                ("capacity_2p", 2),
                ("capacity_p", 1),
            ):
                unit_objectives = member["capacity_contract"][capacity_key][
                    "unit_payload_objectives_by_state"
                ]
                for state_index, state in enumerate(STATE_ORDER):
                    unit = unit_objectives[state_index]
                    expected = (
                        unit[0],
                        unit[1],
                        unit[2],
                        unit[3] * payload_words,
                        unit[4] * payload_words,
                    )
                    observed = independent_fixed_path_objective(
                        m=m,
                        payload_words=payload_words,
                        capacity_multiplier=capacity_multiplier,
                        state=state,
                    )
                    if observed != expected:
                        raise StrictPairFamilyVerificationError(
                            "bounded exact cell differs from independent "
                            f"enumeration: m={m}, p={payload_words}, "
                            f"capacity={capacity_multiplier}p, state={state}"
                        )
                    verified_cells += 1
    return verified_cells


def _expected_member(m: int) -> dict[str, object]:
    m = _registered_m(m)
    width = 2 * m + 1
    paths = _paths(m)
    return {
        "schema": MEMBER_SCHEMA,
        "version": VERSION,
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
                "incumbent_path": paths[role][0],
                "alternative_path": paths[role][1],
                "incumbent_edge_count": (2 + role) * m,
                "alternative_edge_count": (2 + role) * m,
                "terminal_depth": (2 + role) * m,
            }
            for role in range(2)
        ],
        "state_order": list(STATE_ORDER),
        "structural_invariants": {
            "directed_cross_role_overlap_counts": [m, 0, 0, 2 * m],
            "total_focal_edge_incidence_by_state": [5 * m] * 4,
            "role_terminal_depths": [2 * m, 3 * m],
            "payload_word_hop_coefficient": 5 * m,
            "transit_resident_word_coefficient": 5 * m - 2,
            "occupied_epoch_prediction": 3 * m,
            "ordinary_transit_merge_required_in_ii": True,
            "local_plus_transit_merge_required_in_aa": True,
            "role1_alternative_visits_role0_source": True,
        },
        "production_portfolio_expectation": _portfolio(m),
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
                "unit_payload_objectives_by_state": _objectives(m, 2),
                "a1_expected_state": "II",
                "a2_expected_state": "AA",
                "strict_pair_expected": True,
            },
            "capacity_p": {
                "max_batch_words_multiplier": 1,
                "unit_payload_objectives_by_state": _objectives(m, 1),
                "registered_four_state_optimal_states": ["AI", "IA"],
                "production_a1_a2_identical_path_bytes_required": True,
                "production_endpoint_is_four_state_ia_only_for_m1": True,
                "strict_pair_expected": False,
            },
        },
        "exact_oracle_boundary": {
            "event_count": 5 * m,
            "validated_event_cap": EVENT_CAP,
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


def _expected_registry() -> dict[str, object]:
    return {
        "schema": REGISTRY_SCHEMA,
        "version": VERSION,
        "family_id": FAMILY_ID,
        "structural_theorem_domain": "all-positive-integer-m",
        "registered_exact_m_values": list(REGISTERED_M_VALUES),
        "registered_range_rule": (
            "all positive m with 5*m <= validated_exact_oracle_event_cap"
        ),
        "validated_exact_oracle_event_cap": EVENT_CAP,
        "members": [
            {
                "m": m,
                "member_id": f"a2-cp-v3-square-strict-pair-m{m}-v1",
                "member_sha256": hashlib.sha256(
                    _canonical_bytes(_expected_member(m))
                ).hexdigest(),
            }
            for m in REGISTERED_M_VALUES
        ],
        "objective_field_order": list(OBJECTIVE_FIELDS),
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


def verify_family_record(record: object) -> dict[str, object]:
    """Reconstruct and verify one member or registry record."""

    if not isinstance(record, dict):
        raise StrictPairFamilyVerificationError("family record is not an object")
    schema = record.get("schema")
    if schema == MEMBER_SCHEMA:
        expected = _expected_member(_registered_m(record.get("m")))
        kind = "member"
        member_m: int | None = expected["m"]
    elif schema == REGISTRY_SCHEMA:
        expected = _expected_registry()
        kind = "registry"
        member_m = None
    else:
        raise StrictPairFamilyVerificationError("family schema is unknown")
    if record != expected:
        raise StrictPairFamilyVerificationError(
            f"{kind} record differs from independent reconstruction"
        )
    exact_cell_count = _verify_bounded_exact_cells(
        (member_m,) if member_m is not None else REGISTERED_M_VALUES
    )
    record_sha256 = hashlib.sha256(_canonical_bytes(record)).hexdigest()
    return {
        "schema": RECEIPT_SCHEMA,
        "version": VERSION,
        "verifier_id": VERIFIER_ID,
        "record_kind": kind,
        "family_id": FAMILY_ID,
        "m": member_m,
        "record_sha256": record_sha256,
        "verified": True,
        "independent_exact_cell_count": exact_cell_count,
        "independent_exact_solver_used": True,
        "structural_formulas_replayed": True,
        "producer_contract_imported": False,
        "compiler_or_scheduler_imported": False,
        "execution_or_outcome_observed": False,
        "evidence_eligible": False,
    }


def parse_and_verify_family_bytes(payload: bytes) -> dict[str, object]:
    """Parse bounded strict ASCII JSON and independently verify the record."""

    if not isinstance(payload, bytes):
        raise StrictPairFamilyVerificationError("input payload must be bytes")
    if not payload or len(payload) > MAX_INPUT_BYTES:
        raise StrictPairFamilyVerificationError("input byte length is invalid")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise StrictPairFamilyVerificationError("input is not strict ASCII") from error
    try:
        record = json.loads(
            text,
            object_pairs_hook=_pairs_without_duplicates,
            parse_int=_bounded_integer,
            parse_constant=lambda value: (_ for _ in ()).throw(
                StrictPairFamilyVerificationError(f"non-finite JSON constant {value!r}")
            ),
        )
    except StrictPairFamilyVerificationError:
        raise
    except (json.JSONDecodeError, ValueError) as error:
        raise StrictPairFamilyVerificationError(
            "input is not bounded valid JSON"
        ) from error
    return verify_family_record(record)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    arguments = parser.parse_args()
    try:
        payload = arguments.input.read_bytes()
        receipt = parse_and_verify_family_bytes(payload)
    except (OSError, StrictPairFamilyVerificationError) as error:
        parser.error(str(error))
    print(_canonical_bytes(receipt).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
