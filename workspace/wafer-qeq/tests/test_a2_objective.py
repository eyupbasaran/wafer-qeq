from __future__ import annotations

from dataclasses import replace
import hashlib
import json

import pytest

from waferqeq_compiler.a2_objective import (
    A2Objective,
    encode_objective_bytes,
    encode_semantic_state_bytes,
    evaluate_a2_objective,
    objective_record,
    objective_sha256,
    semantic_state_record,
)
from waferqeq_compiler.a2_semantic_encoding import (
    encode_semantic_state_parts_bytes,
    semantic_batch_record,
    semantic_tree_record,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
)
from waferqeq_compiler.verify import ScheduleViolation


PROFILE = AbstractProfile(
    profile_id="a2-objective-test",
    slots_per_epoch=1,
    max_batch_words=4,
    max_outgoing_batches_per_pe_slot=1,
    max_incoming_batches_per_pe_slot=1,
    max_resident_words_per_pe=8,
    resource_capacities=(
        ("receiver:recv0", 1),
        ("receiver:recv1", 1),
        ("sender:send0", 1),
        ("sender:send1", 1),
    ),
)


def _relay_schedule() -> ScheduleIR:
    workload = WorkloadIR(
        mesh=MeshSpec(width=3, height=1),
        demands=(
            ValueDemand(
                value_id=0,
                source_pe=0,
                terminal_pes=(0, 2),
                payload_words=2,
            ),
        ),
        label="relay",
        provenance=(("generator", "synthetic"),),
    )
    return ScheduleIR(
        workload=workload,
        trees=(
            MulticastTree(
                value_id=0,
                root_pe=0,
                terminal_pes=(0, 2),
                edges=((0, 1), (1, 2)),
            ),
        ),
        batches=(
            TransferBatch(
                epoch=0,
                slot=0,
                sender_pe=0,
                receiver_pe=1,
                value_ids=(0,),
            ),
            TransferBatch(
                epoch=1,
                slot=0,
                sender_pe=1,
                receiver_pe=2,
                value_ids=(0,),
            ),
        ),
        abstract_profile_sha256=abstract_profile_sha256(PROFILE),
        algorithm="synthetic-relay",
        provenance=(("method", "fixture-a"),),
    )


def test_objective_is_derived_after_independent_verification() -> None:
    evaluation = evaluate_a2_objective(_relay_schedule(), profile=PROFILE)
    assert evaluation.verification.abstract_resources_verified
    assert evaluation.objective.scientific_tuple == (2, 2, 1, 4, 2)
    state = json.loads(evaluation.objective.canonical_state_bytes)
    assert state["schema"] == "waferqeq.a2-semantic-schedule-state"
    assert len(state["trees"]) == 1
    assert len(state["batches"]) == 2


def test_semantic_state_excludes_algorithm_labels_and_provenance() -> None:
    first = _relay_schedule()
    changed_workload = replace(
        first.workload,
        label="another-label",
        provenance=(("private-note", "different"),),
    )
    second = replace(
        first,
        workload=changed_workload,
        algorithm="another-method-name",
        provenance=(("method", "fixture-b"),),
    )
    assert encode_semantic_state_bytes(first) == encode_semantic_state_bytes(second)
    assert (
        evaluate_a2_objective(first, profile=PROFILE).objective
        == evaluate_a2_objective(second, profile=PROFILE).objective
    )
    record_text = encode_semantic_state_bytes(second).decode("ascii")
    assert "another-method-name" not in record_text
    assert "private-note" not in record_text


def test_resource_choice_is_an_exact_final_tie_break() -> None:
    first = _relay_schedule()
    changed_batch = replace(
        first.batches[0],
        send_resource="send1",
        receive_resource="recv1",
    )
    second = replace(first, batches=(changed_batch, first.batches[1]))
    first_objective = evaluate_a2_objective(first, profile=PROFILE).objective
    second_objective = evaluate_a2_objective(second, profile=PROFILE).objective
    assert first_objective.scientific_tuple == second_objective.scientific_tuple
    assert first_objective != second_objective
    assert first_objective.selection_tuple < second_objective.selection_tuple
    assert first_objective.tuple == first_objective.selection_tuple


def test_invalid_schedule_never_receives_an_objective() -> None:
    schedule = _relay_schedule()
    incomplete = replace(schedule, batches=schedule.batches[:1])
    with pytest.raises(ScheduleViolation, match="tree edge is not scheduled"):
        evaluate_a2_objective(incomplete, profile=PROFILE)
    wrong_profile = replace(
        PROFILE,
        profile_id="wrong",
    )
    with pytest.raises(ScheduleViolation, match="profile digest"):
        evaluate_a2_objective(schedule, profile=wrong_profile)


def test_empty_local_schedule_has_zero_integer_components() -> None:
    workload = WorkloadIR(
        mesh=MeshSpec(width=1, height=1),
        demands=(
            ValueDemand(
                value_id=0,
                source_pe=0,
                terminal_pes=(0,),
                payload_words=3,
            ),
        ),
        label="local",
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=(
            MulticastTree(
                value_id=0,
                root_pe=0,
                terminal_pes=(0,),
                edges=(),
            ),
        ),
        batches=(),
        abstract_profile_sha256=abstract_profile_sha256(PROFILE),
        algorithm="local",
    )
    objective = evaluate_a2_objective(schedule, profile=PROFILE).objective
    assert objective.scientific_tuple == (0, 0, 0, 0, 0)
    assert objective.canonical_state_bytes


def test_objective_record_retains_exact_state_not_only_its_digest() -> None:
    objective = evaluate_a2_objective(_relay_schedule(), profile=PROFILE).objective
    record = objective_record(objective)
    assert bytes.fromhex(record["canonical_state_hex"]) == (
        objective.canonical_state_bytes
    )
    assert (
        record["canonical_state_sha256"]
        == hashlib.sha256(objective.canonical_state_bytes).hexdigest()
    )
    assert (
        objective_sha256(objective)
        == hashlib.sha256(encode_objective_bytes(objective)).hexdigest()
    )


def test_objective_record_rejects_postconstruction_mutation() -> None:
    objective = evaluate_a2_objective(_relay_schedule(), profile=PROFILE).objective
    object.__setattr__(objective, "occupied_epochs", -1)

    with pytest.raises(ValueError, match="occupied_epochs"):
        objective_record(objective)

def test_objective_rejects_noninteger_or_missing_state() -> None:
    with pytest.raises(ValueError, match="occupied_epochs"):
        A2Objective(
            occupied_epochs=True,
            launched_batches=0,
            maximum_directed_link_batches=0,
            payload_word_hops=0,
            transit_resident_words=0,
            canonical_state_bytes=b"{}",
        )
    with pytest.raises(ValueError, match="canonical_state_bytes"):
        A2Objective(
            occupied_epochs=0,
            launched_batches=0,
            maximum_directed_link_batches=0,
            payload_word_hops=0,
            transit_resident_words=0,
            canonical_state_bytes=b"",
        )


def test_semantic_state_record_has_closed_top_level_fields() -> None:
    assert set(semantic_state_record(_relay_schedule())) == {
        "schema",
        "version",
        "trees",
        "batches",
    }


def test_shared_semantic_parts_encoding_is_byte_identical() -> None:
    schedule = _relay_schedule()
    encoded_from_parts = encode_semantic_state_parts_bytes(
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

    assert encoded_from_parts == encode_semantic_state_bytes(schedule)
