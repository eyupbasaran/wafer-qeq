"""Verifier-derived lexicographic objective for prospective A2 search.

The evaluator accepts only a complete schedule that passes the independent
abstract verifier.  Its final byte component encodes semantic state only:
trees, packs, epochs, slots, endpoints, and resource choices.  Algorithm
names, labels, and provenance are deliberately absent.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
from typing import Any

from .a2_semantic_encoding import (
    SEMANTIC_STATE_SCHEMA as _SEMANTIC_STATE_SCHEMA,
    SEMANTIC_STATE_VERSION as _SEMANTIC_STATE_VERSION,
    canonical_json_bytes,
    encode_semantic_state_parts_bytes,
    semantic_batch_record,
    semantic_state_record_from_parts,
    semantic_tree_record,
)
from .ir import AbstractProfile, ScheduleIR
from .verify import VerificationReport, verify_schedule


SEMANTIC_STATE_SCHEMA = _SEMANTIC_STATE_SCHEMA
SEMANTIC_STATE_VERSION = _SEMANTIC_STATE_VERSION
OBJECTIVE_SCHEMA = "waferqeq.a2-objective"
OBJECTIVE_VERSION = 1


def _canonical_json_bytes(record: dict[str, Any]) -> bytes:
    """Compatibility wrapper for the shared canonical encoder."""

    return canonical_json_bytes(record)


def semantic_state_record(schedule: ScheduleIR) -> dict[str, Any]:
    """Return the exact schedule state used for equality and tie-breaking."""

    if not isinstance(schedule, ScheduleIR):
        raise TypeError("schedule must be a ScheduleIR")
    return semantic_state_record_from_parts(
        trees=(
            semantic_tree_record(
                value_id=tree.value_id,
                root_pe=tree.root_pe,
                terminal_pes=tree.terminal_pes,
                edges=tree.edges,
            )
            for tree in schedule.trees
        ),
        batches=(
            semantic_batch_record(
                epoch=batch.epoch,
                slot=batch.slot,
                sender_pe=batch.sender_pe,
                receiver_pe=batch.receiver_pe,
                value_ids=batch.value_ids,
                send_resource=batch.send_resource,
                receive_resource=batch.receive_resource,
            )
            for batch in schedule.batches
        ),
    )


def encode_semantic_state_bytes(schedule: ScheduleIR) -> bytes:
    if not isinstance(schedule, ScheduleIR):
        raise TypeError("schedule must be a ScheduleIR")
    return encode_semantic_state_parts_bytes(
        trees=(
            semantic_tree_record(
                value_id=tree.value_id,
                root_pe=tree.root_pe,
                terminal_pes=tree.terminal_pes,
                edges=tree.edges,
            )
            for tree in schedule.trees
        ),
        batches=(
            semantic_batch_record(
                epoch=batch.epoch,
                slot=batch.slot,
                sender_pe=batch.sender_pe,
                receiver_pe=batch.receiver_pe,
                value_ids=batch.value_ids,
                send_resource=batch.send_resource,
                receive_resource=batch.receive_resource,
            )
            for batch in schedule.batches
        ),
    )


def semantic_state_sha256(schedule: ScheduleIR) -> str:
    return hashlib.sha256(encode_semantic_state_bytes(schedule)).hexdigest()


@dataclass(frozen=True, slots=True, order=True)
class A2Objective:
    """Scientific metrics plus an identity-only deterministic tie-break."""

    occupied_epochs: int
    launched_batches: int
    maximum_directed_link_batches: int
    payload_word_hops: int
    transit_resident_words: int
    canonical_state_bytes: bytes

    def __post_init__(self) -> None:
        for name in (
            "occupied_epochs",
            "launched_batches",
            "maximum_directed_link_batches",
            "payload_word_hops",
            "transit_resident_words",
        ):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if (
            type(self.canonical_state_bytes) is not bytes
            or not self.canonical_state_bytes
        ):
            raise ValueError("canonical_state_bytes must be nonempty bytes")

    @property
    def scientific_tuple(self) -> tuple[int, int, int, int, int]:
        return (
            self.occupied_epochs,
            self.launched_batches,
            self.maximum_directed_link_batches,
            self.payload_word_hops,
            self.transit_resident_words,
        )

    @property
    def selection_tuple(self) -> tuple[int, int, int, int, int, bytes]:
        return (
            *self.scientific_tuple,
            self.canonical_state_bytes,
        )

    @property
    def tuple(self) -> tuple[int, int, int, int, int, bytes]:
        """Temporary compatibility alias for :attr:`selection_tuple`."""

        return self.selection_tuple


@dataclass(frozen=True, slots=True)
class ObjectiveEvaluation:
    objective: A2Objective
    verification: VerificationReport


def _maximum_directed_link_batches(schedule: ScheduleIR) -> int:
    counts = Counter((batch.sender_pe, batch.receiver_pe) for batch in schedule.batches)
    return max(counts.values(), default=0)


def _payload_word_hops(schedule: ScheduleIR) -> int:
    demands = schedule.workload.demands
    return sum(
        demands[value_id].payload_words
        for batch in schedule.batches
        for value_id in batch.value_ids
    )


def _transit_resident_words(schedule: ScheduleIR) -> int:
    """Sum final persistent payload words on nonterminal tree nodes.

    Under the monotone abstract schedule semantics, every tree node retains
    the value after receipt.  Each value/PE membership contributes its full
    payload once exactly when that PE is not a registered terminal for the
    value.  Source PEs are terminals by the IR contract and never count.
    """

    total = 0
    for demand, tree in zip(
        schedule.workload.demands,
        schedule.trees,
        strict=True,
    ):
        terminals = set(demand.terminal_pes)
        nodes = {tree.root_pe}
        for sender, receiver in tree.edges:
            nodes.add(sender)
            nodes.add(receiver)
        total += demand.payload_words * len(nodes - terminals)
    return total


def evaluate_a2_objective(
    schedule: ScheduleIR,
    *,
    profile: AbstractProfile,
) -> ObjectiveEvaluation:
    """Verify a complete schedule, then derive every objective component."""

    verification = verify_schedule(schedule, profile=profile)
    state_bytes = encode_semantic_state_bytes(schedule)
    objective = A2Objective(
        occupied_epochs=verification.epoch_count,
        launched_batches=verification.batch_count,
        maximum_directed_link_batches=_maximum_directed_link_batches(schedule),
        payload_word_hops=_payload_word_hops(schedule),
        transit_resident_words=_transit_resident_words(schedule),
        canonical_state_bytes=state_bytes,
    )
    return ObjectiveEvaluation(
        objective=objective,
        verification=verification,
    )


def objective_record(objective: A2Objective) -> dict[str, Any]:
    if type(objective) is not A2Objective:
        raise TypeError("objective must be exactly an A2Objective")
    A2Objective.__post_init__(objective)
    return {
        "schema": OBJECTIVE_SCHEMA,
        "version": OBJECTIVE_VERSION,
        "occupied_epochs": objective.occupied_epochs,
        "launched_batches": objective.launched_batches,
        "maximum_directed_link_batches": (objective.maximum_directed_link_batches),
        "payload_word_hops": objective.payload_word_hops,
        "transit_resident_words": objective.transit_resident_words,
        "canonical_state_hex": objective.canonical_state_bytes.hex(),
        "canonical_state_sha256": hashlib.sha256(
            objective.canonical_state_bytes
        ).hexdigest(),
    }


def encode_objective_bytes(objective: A2Objective) -> bytes:
    return _canonical_json_bytes(objective_record(objective))


def objective_sha256(objective: A2Objective) -> str:
    return hashlib.sha256(encode_objective_bytes(objective)).hexdigest()
