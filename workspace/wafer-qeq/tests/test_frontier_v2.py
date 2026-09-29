from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

from waferqeq_compiler.frontier_v2 import (
    BACKWARD_FRONTIER_ALGORITHM,
    DUE_FIRST_BMATCHING_ADMISSION,
    attempt_fixed_tree_horizon_backward,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
    schedule_sha256,
)
from waferqeq_compiler.verify import verify_schedule


REPO = Path(__file__).resolve().parents[1]


def _profile(
    label: str,
    *,
    slots: int = 1,
    batch_words: int = 1,
    outgoing: int = 1,
    incoming: int = 1,
    resident_words: int = 1000,
    sender_resources: int = 1,
    receiver_resources: int = 1,
) -> AbstractProfile:
    return AbstractProfile(
        profile_id=f'frontier-v2:{label}',
        slots_per_epoch=slots,
        max_batch_words=batch_words,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=resident_words,
        resource_capacities=(
            ('receiver:recv0', receiver_resources),
            ('sender:send0', sender_resources),
        ),
    )


def _line_fixture() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
]:
    workload = WorkloadIR(
        MeshSpec(3, 1),
        (ValueDemand(0, 0, (0, 2), 1),),
        'frontier-v2-line',
    )
    trees = (MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),)
    return workload, trees, _profile('line', slots=2)


def _edge_gap_fixture() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
]:
    edges = (
        (3, 0),
        (3, 4),
        (2, 1),
        (4, 5),
        (0, 3),
        (4, 3),
        (2, 1),
        (4, 5),
        (0, 3),
        (2, 5),
    )
    demands = tuple(
        ValueDemand(value_id, sender, tuple(sorted((sender, receiver))), 1)
        for value_id, (sender, receiver) in enumerate(edges)
    )
    trees = tuple(
        MulticastTree(
            value_id,
            sender,
            tuple(sorted((sender, receiver))),
            ((sender, receiver),),
        )
        for value_id, (sender, receiver) in enumerate(edges)
    )
    return (
        WorkloadIR(MeshSpec(3, 2), demands, 'frontier-v2-edge-gap'),
        trees,
        _profile('edge-gap'),
    )


def _packing_gap_fixture() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
]:
    payloads = (6, 5, 3, 2, 2, 2)
    demands = tuple(
        ValueDemand(value_id, 0, (0, 1), payload)
        for value_id, payload in enumerate(payloads)
    )
    trees = tuple(
        MulticastTree(value_id, 0, (0, 1), ((0, 1),))
        for value_id in range(len(payloads))
    )
    return (
        WorkloadIR(MeshSpec(2, 1), demands, 'frontier-v2-packing-gap'),
        trees,
        _profile('packing-gap', batch_words=10),
    )


def test_backward_line_freezes_epoch_readiness_and_verifies() -> None:
    workload, trees, profile = _line_fixture()
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=2,
    )

    assert attempt.status == 'feasible'
    assert attempt.schedule is not None
    assert attempt.verification is not None
    verify_schedule(attempt.schedule, profile=profile)
    assert attempt.schedule.algorithm == BACKWARD_FRONTIER_ALGORITHM
    assert attempt.verification.epoch_count == 2
    assert tuple(
        (batch.epoch, batch.sender_pe, batch.receiver_pe)
        for batch in attempt.schedule.batches
    ) == ((0, 0, 1), (1, 1, 2))
    assert attempt.primitive_audit.packing_fallback_call_count == 0
    assert attempt.primitive_audit.global_horizon_optimality_claimed is False
    assert (
        attempt.primitive_audit.global_batch_count_optimality_claimed is False
    )


def test_backward_schedule_compacts_an_oversized_horizon_canonically() -> None:
    workload, trees, profile = _line_fixture()
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=5,
    )

    assert attempt.schedule is not None
    assert attempt.verification is not None
    assert attempt.verification.epoch_count == 2
    assert tuple(batch.epoch for batch in attempt.schedule.batches) == (0, 1)
    provenance = dict(attempt.schedule.provenance)
    assert provenance['canonical_epoch_shift'] == '3'
    assert provenance['requested_horizon'] == '5'


def test_backward_branch_uses_multiple_named_capacity_units() -> None:
    workload = WorkloadIR(
        MeshSpec(3, 1),
        (ValueDemand(0, 1, (0, 1, 2), 1),),
        'frontier-v2-branch',
    )
    trees = (MulticastTree(0, 1, (0, 1, 2), ((1, 0), (1, 2))),)
    profile = _profile(
        'branch',
        outgoing=2,
        sender_resources=2,
    )
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=1,
    )

    assert attempt.schedule is not None
    assert attempt.verification is not None
    assert attempt.verification.epoch_count == 1
    assert attempt.verification.batch_count == 2
    assert {batch.receiver_pe for batch in attempt.schedule.batches} == {0, 2}


def test_parent_waits_until_epoch_after_its_last_child() -> None:
    workload = WorkloadIR(
        MeshSpec(3, 2),
        (ValueDemand(0, 0, (0, 2, 4), 1),),
        'frontier-v2-delayed-branch-child',
    )
    trees = (
        MulticastTree(
            0,
            0,
            (0, 2, 4),
            ((0, 1), (1, 2), (1, 4)),
        ),
    )
    profile = _profile('delayed-branch-child')
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=3,
    )

    assert attempt.schedule is not None
    assert attempt.verification is not None
    verify_schedule(attempt.schedule, profile=profile)
    epoch_by_link = {
        (batch.sender_pe, batch.receiver_pe): batch.epoch
        for batch in attempt.schedule.batches
    }
    assert epoch_by_link[(0, 1)] == 0
    assert {epoch_by_link[(1, 2)], epoch_by_link[(1, 4)]} == {1, 2}


def test_distinct_named_resources_are_assigned_canonically() -> None:
    workload = WorkloadIR(
        MeshSpec(3, 1),
        (ValueDemand(0, 1, (0, 1, 2), 1),),
        'frontier-v2-distinct-resources',
    )
    trees = (MulticastTree(0, 1, (0, 1, 2), ((1, 0), (1, 2))),)
    profile = AbstractProfile(
        profile_id='frontier-v2:distinct-resources',
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1000,
        resource_capacities=(
            ('receiver:recv-a', 1),
            ('receiver:recv-b', 1),
            ('sender:send-a', 1),
            ('sender:send-b', 1),
        ),
    )
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=1,
    )

    assert attempt.schedule is not None
    assert tuple(
        (batch.send_resource, batch.receive_resource)
        for batch in attempt.schedule.batches
    ) == (('send-a', 'recv-a'), ('send-b', 'recv-a'))


def test_exact_bmatching_closes_the_sealed_four_to_three_gap() -> None:
    workload, trees, profile = _edge_gap_fixture()
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=3,
    )

    assert attempt.status == 'feasible'
    assert attempt.schedule is not None
    assert attempt.verification is not None
    verify_schedule(attempt.schedule, profile=profile)
    assert attempt.verification.epoch_count == 3
    assert attempt.verification.batch_count == 10
    assert attempt.primitive_audit.admission_slot_count == 3
    assert attempt.primitive_audit.bmatching_primitive_call_count == 3
    assert attempt.primitive_audit.admission_selected_count == 10
    assert attempt.primitive_audit.admission_policy == (
        DUE_FIRST_BMATCHING_ADMISSION
    )
    assert (
        attempt.primitive_audit.admission_objective_algorithmically_exact
        is False
    )
    assert attempt.primitive_audit.bmatching_stages_algorithmically_exact is True


def test_exact_pack_frontier_closes_the_sealed_three_to_two_gap() -> None:
    workload, trees, profile = _packing_gap_fixture()
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=2,
    )

    assert attempt.status == 'feasible'
    assert attempt.schedule is not None
    assert attempt.verification is not None
    verify_schedule(attempt.schedule, profile=profile)
    assert attempt.verification.epoch_count == 2
    assert attempt.verification.batch_count == 2
    assert tuple(
        tuple(
            workload.demands[value_id].payload_words
            for value_id in batch.value_ids
        )
        for batch in attempt.schedule.batches
    ) == ((5, 3, 2), (6, 2, 2))
    assert attempt.primitive_audit.packing_fallback_call_count == 0
    assert (
        attempt.primitive_audit.packing_selected_payload_optimal_call_count
        == 2
    )


def test_too_short_horizon_fails_without_an_infeasibility_claim() -> None:
    workload, trees, profile = _line_fixture()
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=1,
    )

    assert attempt.status == 'failed'
    assert attempt.schedule is None
    assert attempt.failure is not None
    assert attempt.failure.kind == 'earliest-window-missed'
    assert 'infeasible' not in attempt.failure.message.lower()
    assert attempt.failure.missed_operation_links == ((1, 2),)


def test_due_edge_precedes_larger_shallow_matching() -> None:
    workload = WorkloadIR(
        MeshSpec(3, 2),
        (
            ValueDemand(0, 0, (0, 4), 1),
            ValueDemand(1, 1, (1, 2), 1),
            ValueDemand(2, 3, (3, 4), 1),
        ),
        'frontier-v2-due-before-cardinality',
    )
    trees = (
        MulticastTree(0, 0, (0, 4), ((0, 1), (1, 4))),
        MulticastTree(1, 1, (1, 2), ((1, 2),)),
        MulticastTree(2, 3, (3, 4), ((3, 4),)),
    )
    profile = _profile('due-before-cardinality')
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=2,
    )

    assert attempt.status == 'feasible'
    assert attempt.schedule is not None
    assert attempt.verification is not None
    verify_schedule(attempt.schedule, profile=profile)
    assert attempt.verification.epoch_count == 2
    assert tuple(
        (batch.epoch, batch.sender_pe, batch.receiver_pe)
        for batch in attempt.schedule.batches
    ) == (
        (0, 0, 1),
        (0, 1, 2),
        (0, 3, 4),
        (1, 1, 4),
    )


def test_repeated_local_packing_failure_remains_a_nonproof() -> None:
    payloads = (2, 4, 4, 8, 6, 3, 3)
    workload = WorkloadIR(
        MeshSpec(2, 1),
        tuple(
            ValueDemand(value_id, 0, (0, 1), payload)
            for value_id, payload in enumerate(payloads)
        ),
        'frontier-v2-global-packing-limit',
    )
    trees = tuple(
        MulticastTree(value_id, 0, (0, 1), ((0, 1),))
        for value_id in range(len(payloads))
    )
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        _profile('global-packing-limit', slots=3, batch_words=10),
        horizon=1,
    )

    assert attempt.status == 'failed'
    assert attempt.failure is not None
    assert attempt.failure.kind == 'earliest-window-missed'
    assert 'infeasible' not in attempt.failure.message.lower()
    assert attempt.scheduled_operation_count < attempt.operation_count


def test_memory_preflight_keeps_overflow_separate_from_missed_operations() -> None:
    workload = WorkloadIR(
        MeshSpec(2, 1),
        (ValueDemand(0, 0, (0, 1), 2),),
        'frontier-v2-memory',
    )
    trees = (MulticastTree(0, 0, (0, 1), ((0, 1),)),)
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        _profile('memory', batch_words=2, resident_words=1),
        horizon=1,
    )

    assert attempt.status == 'failed'
    assert attempt.failure is not None
    assert attempt.failure.kind == 'preflight-memory'
    assert attempt.failure.memory_overflow_pes == (0, 1)
    assert attempt.failure.missed_operation_keys == ()
    assert attempt.failure.missed_operation_links == ()


def test_source_only_workload_emits_the_canonical_empty_schedule() -> None:
    workload = WorkloadIR(
        MeshSpec(1, 1),
        (ValueDemand(0, 0, (0,), 17),),
        'frontier-v2-source-only',
    )
    trees = (MulticastTree(0, 0, (0,), ()),)
    profile = _profile('source-only', batch_words=1, resident_words=17)
    attempt = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=0,
    )

    assert attempt.status == 'feasible'
    assert attempt.schedule is not None
    assert attempt.verification is not None
    verify_schedule(attempt.schedule, profile=profile)
    assert attempt.schedule.batches == ()
    assert attempt.verification.epoch_count == 0
    assert attempt.verification.batch_count == 0
    assert attempt.primitive_audit.admission_slot_count == 0


def test_backward_schedule_is_hash_seed_independent() -> None:
    code = '''
from waferqeq_compiler.frontier_v2 import attempt_fixed_tree_horizon_backward
from waferqeq_compiler.ir import AbstractProfile, MeshSpec, MulticastTree, ValueDemand, WorkloadIR, schedule_sha256
w = WorkloadIR(MeshSpec(2, 1), tuple(ValueDemand(i, 0, (0, 1), p) for i, p in enumerate((6, 5, 3, 2, 2, 2))), 'seed-v2')
t = tuple(MulticastTree(i, 0, (0, 1), ((0, 1),)) for i in range(6))
p = AbstractProfile('seed-v2', 1, 10, 1, 1, 1000, (('receiver:recv0', 1), ('sender:send0', 1)))
r = attempt_fixed_tree_horizon_backward(w, t, p, horizon=2)
print(schedule_sha256(r.schedule), r.primitive_audit)
'''
    observed = []
    for seed in ('1', '982451653'):
        environment = dict(os.environ)
        environment['PYTHONHASHSEED'] = seed
        environment['PYTHONPATH'] = str(REPO / 'src')
        observed.append(
            subprocess.check_output(
                [sys.executable, '-c', code],
                cwd=REPO,
                env=environment,
                text=True,
            ).strip()
        )

    assert observed[0] == observed[1]


def test_schedule_digest_is_stable_on_repeated_construction() -> None:
    workload, trees, profile = _edge_gap_fixture()
    first = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=3,
    )
    second = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=3,
    )

    assert first.schedule is not None
    assert second.schedule is not None
    assert schedule_sha256(first.schedule) == schedule_sha256(second.schedule)
    assert first.primitive_audit == second.primitive_audit
