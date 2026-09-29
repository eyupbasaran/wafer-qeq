from __future__ import annotations

from collections import Counter
from dataclasses import replace
from math import ceil

import pytest

from waferqeq_compiler import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    verify_schedule,
)
from waferqeq_compiler.verify import ScheduleViolation


_TREE_EDGES = (
    (0, 1),
    (0, 3),
    (1, 2),
    (3, 4),
)
_EDGE_DEPTH = {
    (0, 1): 0,
    (0, 3): 0,
    (1, 2): 1,
    (3, 4): 1,
}
_SEND_RESOURCE = {
    (0, 1): 'send0',
    (0, 3): 'send1',
    (1, 2): 'send0',
    (3, 4): 'send0',
}


def _is_plain_positive_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _minimum_bin_partition(
    payloads: tuple[int, ...],
    capacity: int,
) -> tuple[tuple[int, ...], ...]:
    """Return a canonical exact bin partition for the small theorem fixtures."""

    if not _is_plain_positive_int(capacity):
        raise ValueError('capacity must be a positive plain integer')
    if any(
        not _is_plain_positive_int(payload) or payload > capacity
        for payload in payloads
    ):
        raise ValueError('payloads must be positive plain integers that fit one bin')
    if not payloads:
        return ()
    value_order = tuple(
        sorted(range(len(payloads)), key=lambda value_id: (-payloads[value_id], value_id))
    )
    best: tuple[tuple[int, ...], ...] | None = None
    bins: list[list[int]] = []
    loads: list[int] = []

    def search(position: int) -> None:
        nonlocal best
        if best is not None and len(bins) > len(best):
            return
        if position == len(value_order):
            candidate = tuple(
                sorted(tuple(sorted(bin_value_ids)) for bin_value_ids in bins)
            )
            if best is None or (len(candidate), candidate) < (len(best), best):
                best = candidate
            return

        value_id = value_order[position]
        payload = payloads[value_id]
        seen_loads: set[int] = set()
        for bin_index, load in enumerate(loads):
            if load in seen_loads or load + payload > capacity:
                continue
            seen_loads.add(load)
            bins[bin_index].append(value_id)
            loads[bin_index] += payload
            search(position + 1)
            loads[bin_index] -= payload
            bins[bin_index].pop()

        if best is None or len(bins) < len(best):
            bins.append([value_id])
            loads.append(payload)
            search(position + 1)
            loads.pop()
            bins.pop()

    search(0)
    if best is None:
        raise AssertionError('nonempty fitting payloads must have a bin partition')
    return best


def _aligned_tree_epoch_formula(
    payloads: tuple[int, ...],
    capacity: int,
    slots_per_epoch: int,
    depth: int,
) -> int:
    if not _is_plain_positive_int(slots_per_epoch):
        raise ValueError('slots_per_epoch must be a positive plain integer')
    if not isinstance(depth, int) or isinstance(depth, bool) or depth < 0:
        raise ValueError('depth must be a nonnegative plain integer')
    packs = _minimum_bin_partition(payloads, capacity)
    if not payloads or depth == 0:
        return 0
    return ceil(len(packs) / slots_per_epoch) + depth - 1


def _aligned_tree_pipeline(
    payloads: tuple[int, ...],
    *,
    capacity: int,
    slots_per_epoch: int,
) -> tuple[AbstractProfile, ScheduleIR, int]:
    packs = _minimum_bin_partition(payloads, capacity)
    profile = AbstractProfile(
        profile_id=(
            f'aligned-tree-pipeline-b{capacity}-k{slots_per_epoch}-'
            f'p{len(packs)}'
        ),
        slots_per_epoch=slots_per_epoch,
        max_batch_words=capacity,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=sum(payloads),
        resource_capacities=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
            ('sender:send1', 1),
        ),
    )
    terminals = (0, 2, 4)
    workload = WorkloadIR(
        mesh=MeshSpec(3, 2),
        demands=tuple(
            ValueDemand(value_id, 0, terminals, payload)
            for value_id, payload in enumerate(payloads)
        ),
        label='aligned-common-tree-pipeline',
    )
    trees = tuple(
        MulticastTree(value_id, 0, terminals, _TREE_EDGES)
        for value_id in range(len(payloads))
    )
    batches = []
    for pack_index, value_ids in enumerate(packs):
        first_epoch = pack_index // slots_per_epoch
        slot = pack_index % slots_per_epoch
        for edge in _TREE_EDGES:
            batches.append(
                TransferBatch(
                    first_epoch + _EDGE_DEPTH[edge],
                    slot,
                    edge[0],
                    edge[1],
                    value_ids,
                    send_resource=_SEND_RESOURCE[edge],
                )
            )
    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=tuple(sorted(batches, key=lambda batch: batch.sort_key)),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='aligned-common-tree-consistent-pack-pipeline',
    )
    return profile, schedule, len(packs)


@pytest.mark.parametrize(
    ('payloads', 'capacity', 'slots_per_epoch'),
    (
        ((4, 3, 3, 2), 6, 1),
        ((4, 3, 3, 2), 6, 2),
        ((5, 4, 4, 3, 2), 7, 1),
        ((5, 4, 4, 3, 2), 7, 2),
        ((2, 2, 2, 2, 2, 2, 2), 6, 2),
        ((4, 4, 4, 4, 4, 4, 4), 6, 3),
        ((4, 3, 3, 2), 6, 3),
    ),
)
def test_aligned_tree_pipeline_attains_bin_groups_plus_depth(
    payloads: tuple[int, ...],
    capacity: int,
    slots_per_epoch: int,
) -> None:
    profile, schedule, minimum_bin_count = _aligned_tree_pipeline(
        payloads,
        capacity=capacity,
        slots_per_epoch=slots_per_epoch,
    )

    report = verify_schedule(schedule, profile=profile)
    tree_depth = 2
    expected_epochs = _aligned_tree_epoch_formula(
        payloads,
        capacity,
        slots_per_epoch,
        tree_depth,
    )

    assert report.epoch_count == expected_epochs
    assert report.batch_count == minimum_bin_count * len(_TREE_EDGES)
    assert report.maximum_resident_words_on_one_pe == sum(payloads)
    assert report.maximum_batch_words <= capacity

    deepest_root_edge_batches = tuple(
        batch
        for batch in schedule.batches
        if (batch.sender_pe, batch.receiver_pe) == (0, 1)
    )
    assert len(deepest_root_edge_batches) == minimum_bin_count
    assert max(batch.epoch for batch in deepest_root_edge_batches) == (
        ceil(minimum_bin_count / slots_per_epoch) - 1
    )
    batches_per_edge_epoch = Counter(
        (batch.sender_pe, batch.receiver_pe, batch.epoch)
        for batch in schedule.batches
    )
    assert max(batches_per_edge_epoch.values(), default=0) <= slots_per_epoch
    for sender_pe, receiver_pe, epoch in batches_per_edge_epoch:
        slots = tuple(
            batch.slot
            for batch in schedule.batches
            if (
                batch.sender_pe,
                batch.receiver_pe,
                batch.epoch,
            )
            == (sender_pe, receiver_pe, epoch)
        )
        assert len(slots) == len(set(slots))
        assert all(0 <= slot < slots_per_epoch for slot in slots)


@pytest.mark.parametrize('slots_per_epoch', (1, 2, 3))
def test_fixed_tree_milp_agrees_with_aligned_tree_formula(
    slots_per_epoch: int,
) -> None:
    pytest.importorskip('scipy')
    from waferqeq_compiler.exact_fixed_tree import solve_fixed_tree_milp

    profile, incumbent, minimum_bin_count = _aligned_tree_pipeline(
        (5, 4, 4, 3, 2),
        capacity=7,
        slots_per_epoch=slots_per_epoch,
    )

    result = solve_fixed_tree_milp(
        incumbent.workload,
        incumbent.trees,
        profile,
        incumbent=incumbent,
    )

    expected_epochs = _aligned_tree_epoch_formula(
        (5, 4, 4, 3, 2),
        7,
        slots_per_epoch,
        2,
    )
    assert result.verification.epoch_count == expected_epochs
    assert result.certificate.optimal_epoch_count == expected_epochs
    assert result.certificate.integer_rows_replayed is True
    assert result.certificate.verifier_replayed is True


def test_degenerate_formula_cases_have_zero_epochs() -> None:
    assert _aligned_tree_epoch_formula((), 6, 2, 2) == 0
    assert _aligned_tree_epoch_formula((4, 2), 6, 2, 0) == 0


def test_formula_rejects_invalid_domain_inputs() -> None:
    with pytest.raises(ValueError, match='capacity'):
        _minimum_bin_partition((1,), 0)

    for slots_per_epoch in (0, -1, 1.5, True):
        with pytest.raises(ValueError, match='slots_per_epoch'):
            _aligned_tree_epoch_formula((1,), 1, slots_per_epoch, 1)  # type: ignore[arg-type]

    for payload in (0, -1, 2, 1.5, float('inf'), True):
        with pytest.raises(ValueError, match='payloads'):
            _aligned_tree_epoch_formula((payload,), 1, 1, 1)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match='depth'):
        _aligned_tree_epoch_formula((1,), 1, 1, -1)


def test_same_epoch_forwarding_is_rejected_by_epoch_barrier() -> None:
    profile, schedule, _ = _aligned_tree_pipeline(
        (1,),
        capacity=1,
        slots_per_epoch=1,
    )
    child_batch = next(
        batch
        for batch in schedule.batches
        if (batch.sender_pe, batch.receiver_pe) == (1, 2)
    )
    mutated_batches = tuple(
        replace(batch, epoch=0) if batch == child_batch else batch
        for batch in schedule.batches
    )
    invalid = replace(
        schedule,
        batches=tuple(sorted(mutated_batches, key=lambda batch: batch.sort_key)),
    )

    with pytest.raises(ScheduleViolation, match='before it is resident'):
        verify_schedule(invalid, profile=profile)


def test_different_trees_can_beat_the_false_common_tree_formula() -> None:
    profile = AbstractProfile(
        profile_id='different-trees-two-epoch-boundary',
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=2,
        resource_capacities=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
            ('sender:send1', 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(3, 2),
        demands=(
            ValueDemand(0, 0, (0, 2, 4), 1),
            ValueDemand(1, 0, (0, 1), 1),
        ),
        label='different-trees-two-epoch-boundary',
    )
    trees = (
        MulticastTree(0, 0, (0, 2, 4), _TREE_EDGES),
        MulticastTree(1, 0, (0, 1), ((0, 1),)),
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,), send_resource='send0'),
            TransferBatch(0, 0, 0, 3, (0,), send_resource='send1'),
            TransferBatch(1, 0, 0, 1, (1,), send_resource='send0'),
            TransferBatch(1, 0, 1, 2, (0,), send_resource='send0'),
            TransferBatch(1, 0, 3, 4, (0,), send_resource='send0'),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='different-trees-two-epoch-boundary',
    )

    assert verify_schedule(schedule, profile=profile).epoch_count == 2
    assert _aligned_tree_epoch_formula((1, 1), 1, 1, 2) == 3


def test_cross_edge_fanout_outside_theorem_requires_extra_epoch() -> None:
    profile = AbstractProfile(
        profile_id='aligned-tree-insufficient-fanout',
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1,
        resource_capacities=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(3, 2),
        demands=(ValueDemand(0, 0, (0, 1, 3), 1),),
        label='aligned-tree-insufficient-fanout',
    )
    trees = (
        MulticastTree(0, 0, (0, 1, 3), ((0, 1), (0, 3))),
    )
    digest = abstract_profile_sha256(profile)
    impossible_one_epoch = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(0, 0, 0, 3, (0,)),
        ),
        abstract_profile_sha256=digest,
        algorithm='invalid-one-epoch-fanout',
    )
    with pytest.raises(ScheduleViolation, match='exceeding capacity|outgoing'):
        verify_schedule(impossible_one_epoch, profile=profile)

    two_epoch = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 0, 3, (0,)),
        ),
        abstract_profile_sha256=digest,
        algorithm='capacity-limited-two-epoch-fanout',
    )
    assert _aligned_tree_epoch_formula((1,), 1, 1, 1) == 1
    assert verify_schedule(two_epoch, profile=profile).epoch_count == 2
