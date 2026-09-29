from __future__ import annotations

from dataclasses import replace
from itertools import product

import pytest

from waferqeq_compiler.batch_bounds import (
    FIXED_TREE_BATCH_BOUND_DERIVATION,
    FIXED_TREE_BATCH_BOUND_SCOPE,
    BatchLowerBoundClaimBoundary,
    compute_fixed_tree_batch_lower_bounds,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    workload_sha256,
)
from waferqeq_compiler.verify import ScheduleViolation
from waferqeq_compiler.search_audit import fixed_tree_set_sha256


def _profile(capacity: int) -> AbstractProfile:
    return AbstractProfile(
        profile_id=f'test-batch-bound-capacity-{capacity}',
        slots_per_epoch=3,
        max_batch_words=capacity,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=2,
        max_resident_words_per_pe=1_000,
        resource_capacities=(
            ('receiver:recv0', 2),
            ('sender:send0', 2),
        ),
    )


def _minimum_bin_count(weights: tuple[int, ...], capacity: int) -> int:
    '''Tiny exact oracle used only to check that volume bounds never exceed.'''

    if not weights:
        return 0
    if any(weight > capacity for weight in weights):
        raise ValueError('tiny oracle requires individually feasible weights')
    ordered = tuple(sorted(weights, reverse=True))
    incumbent = len(ordered)
    remaining_by_bin: list[int] = []

    def search(item_index: int) -> None:
        nonlocal incumbent
        if len(remaining_by_bin) >= incumbent:
            return
        if item_index == len(ordered):
            incumbent = len(remaining_by_bin)
            return
        weight = ordered[item_index]
        tried_remaining: set[int] = set()
        for index, remaining in enumerate(remaining_by_bin):
            if remaining < weight or remaining in tried_remaining:
                continue
            tried_remaining.add(remaining)
            remaining_by_bin[index] -= weight
            search(item_index + 1)
            remaining_by_bin[index] += weight
        remaining_by_bin.append(capacity - weight)
        search(item_index + 1)
        remaining_by_bin.pop()

    search(0)
    return incumbent


def _one_link_fixture(
    payloads: tuple[int, ...],
) -> tuple[WorkloadIR, tuple[MulticastTree, ...]]:
    demands = tuple(
        ValueDemand(value_id, 0, (0, 1), payload)
        for value_id, payload in enumerate(payloads)
    )
    workload = WorkloadIR(
        mesh=MeshSpec(2, 1),
        demands=demands,
        label='one-link-batch-bound-fixture',
    )
    trees = tuple(
        MulticastTree(value_id, 0, (0, 1), ((0, 1),))
        for value_id in range(len(payloads))
    )
    return workload, trees


def test_heterogeneous_links_make_link_sum_stronger_than_global_volume() -> None:
    workload = WorkloadIR(
        mesh=MeshSpec(3, 1),
        demands=(
            ValueDemand(0, 0, (0, 1, 2), 6),
            ValueDemand(1, 0, (0, 1), 5),
            ValueDemand(2, 1, (1, 2), 3),
        ),
        label='heterogeneous-directed-link-volumes',
    )
    trees = (
        MulticastTree(0, 0, (0, 1, 2), ((0, 1), (1, 2))),
        MulticastTree(1, 0, (0, 1), ((0, 1),)),
        MulticastTree(2, 1, (1, 2), ((1, 2),)),
    )
    profile = _profile(10)

    report = compute_fixed_tree_batch_lower_bounds(workload, trees, profile)

    assert report.workload_sha256 == workload_sha256(workload)
    assert report.fixed_tree_set_sha256 == fixed_tree_set_sha256(
        workload,
        trees,
    )
    assert report.abstract_profile_sha256 == abstract_profile_sha256(profile)
    assert report.value_count == 3
    assert report.tree_edge_operation_count == 4
    assert report.directed_link_count == 2
    assert report.total_transfer_payload_words == 20
    assert report.global_volume_batch_lower_bound == 2
    assert report.sum_directed_link_batch_lower_bound == 3
    assert report.strongest_batch_count_lower_bound == 3
    assert tuple(
        (
            entry.link,
            entry.value_ids,
            entry.tree_edge_operation_count,
            entry.payload_words,
            entry.batch_volume_lower_bound,
        )
        for entry in report.directed_links
    ) == (
        ((0, 1), (0, 1), 2, 11, 2),
        ((1, 2), (0, 2), 2, 9, 1),
    )
    assert report.scope == FIXED_TREE_BATCH_BOUND_SCOPE
    assert report.derivation == FIXED_TREE_BATCH_BOUND_DERIVATION


def test_volume_formula_is_a_lower_bound_against_tiny_exact_bin_packing() -> None:
    capacity = 5
    profile = _profile(capacity)
    for item_count in range(1, 6):
        for payloads in product(range(1, capacity + 1), repeat=item_count):
            workload, trees = _one_link_fixture(payloads)
            report = compute_fixed_tree_batch_lower_bounds(
                workload,
                trees,
                profile,
            )
            exact = _minimum_bin_count(payloads, capacity)
            assert report.strongest_batch_count_lower_bound <= exact
            assert report.global_volume_batch_lower_bound == (
                sum(payloads) + capacity - 1
            ) // capacity


def test_volume_bound_does_not_claim_indivisible_bin_packing_optimum() -> None:
    workload, trees = _one_link_fixture((3, 3, 3))
    report = compute_fixed_tree_batch_lower_bounds(
        workload,
        trees,
        _profile(5),
    )

    assert report.strongest_batch_count_lower_bound == 2
    assert _minimum_bin_count((3, 3, 3), 5) == 3
    assert report.claim_boundary.batch_count_optimality_claimed is False


def test_claim_boundary_excludes_feasibility_device_and_performance_claims() -> None:
    workload, trees = _one_link_fixture((1,))
    report = compute_fixed_tree_batch_lower_bounds(
        workload,
        trees,
        _profile(2),
    )
    boundary = report.claim_boundary

    assert boundary.verified_fixed_trees is True
    assert boundary.abstract_profile_only is True
    assert boundary.conditional_batch_count_lower_bound is True
    assert boundary.batch_count_optimality_claimed is False
    assert boundary.schedule_feasibility_claimed is False
    assert boundary.epoch_or_slot_feasibility_claimed is False
    assert boundary.device_legality_claimed is False
    assert boundary.physical_performance_claimed is False
    with pytest.raises(ValueError, match='claim boundary changed'):
        BatchLowerBoundClaimBoundary(schedule_feasibility_claimed=True)


def test_oversized_payload_is_diagnostic_not_a_feasibility_claim() -> None:
    workload, trees = _one_link_fixture((6,))
    report = compute_fixed_tree_batch_lower_bounds(
        workload,
        trees,
        _profile(5),
    )

    assert report.total_transfer_payload_words == 6
    assert report.strongest_batch_count_lower_bound == 2
    assert report.oversized_tree_edge_operation_count == 1
    assert report.oversized_value_ids == (0,)
    assert report.all_tree_edge_payloads_fit_one_batch is False
    assert report.claim_boundary.schedule_feasibility_claimed is False


def test_source_only_tree_has_zero_transfer_volume_and_zero_bound() -> None:
    workload = WorkloadIR(
        mesh=MeshSpec(1, 1),
        demands=(ValueDemand(0, 0, (0,), 17),),
        label='source-only-zero-transfer',
    )
    trees = (MulticastTree(0, 0, (0,), ()),)
    report = compute_fixed_tree_batch_lower_bounds(
        workload,
        trees,
        _profile(5),
    )

    assert report.tree_edge_operation_count == 0
    assert report.directed_link_count == 0
    assert report.total_transfer_payload_words == 0
    assert report.global_volume_batch_lower_bound == 0
    assert report.sum_directed_link_batch_lower_bound == 0
    assert report.oversized_tree_edge_operation_count == 0
    assert report.oversized_value_ids == ()
    assert report.all_tree_edge_payloads_fit_one_batch is True


def test_invalid_tree_is_rejected_before_any_bound_is_returned() -> None:
    workload, trees = _one_link_fixture((1,))
    bad_tree = replace(trees[0], edges=((1, 0),))

    with pytest.raises(ScheduleViolation, match='root has an incoming edge'):
        compute_fixed_tree_batch_lower_bounds(
            workload,
            (bad_tree,),
            _profile(2),
        )


def test_report_is_deterministic_and_profile_capacity_bound() -> None:
    workload, trees = _one_link_fixture((2, 1, 2))
    first = compute_fixed_tree_batch_lower_bounds(
        workload,
        trees,
        _profile(3),
    )
    second = compute_fixed_tree_batch_lower_bounds(
        workload,
        trees,
        _profile(3),
    )
    wider = compute_fixed_tree_batch_lower_bounds(
        workload,
        trees,
        _profile(5),
    )

    assert first == second
    assert first.strongest_batch_count_lower_bound == 2
    assert wider.strongest_batch_count_lower_bound == 1


def test_report_rejects_malformed_input_digests() -> None:
    workload, trees = _one_link_fixture((1,))
    report = compute_fixed_tree_batch_lower_bounds(
        workload,
        trees,
        _profile(2),
    )

    for field in (
        'workload_sha256',
        'fixed_tree_set_sha256',
        'abstract_profile_sha256',
    ):
        with pytest.raises(ValueError, match='lowercase SHA-256'):
            replace(report, **{field: 'not-a-digest'})


def test_tree_binding_distinguishes_equal_size_transplants() -> None:
    workload = WorkloadIR(
        mesh=MeshSpec(2, 2),
        demands=(
            ValueDemand(0, 0, (0, 3), 4),
            ValueDemand(1, 0, (0, 3), 4),
        ),
        label='equal-size-tree-binding-transplant',
    )
    shared_path = (
        MulticastTree(0, 0, (0, 3), ((0, 1), (1, 3))),
        MulticastTree(1, 0, (0, 3), ((0, 1), (1, 3))),
    )
    split_paths = (
        MulticastTree(0, 0, (0, 3), ((0, 1), (1, 3))),
        MulticastTree(1, 0, (0, 3), ((0, 2), (2, 3))),
    )
    profile = _profile(10)

    shared = compute_fixed_tree_batch_lower_bounds(
        workload,
        shared_path,
        profile,
    )
    split = compute_fixed_tree_batch_lower_bounds(
        workload,
        split_paths,
        profile,
    )

    assert shared.workload_sha256 == split.workload_sha256
    assert shared.abstract_profile_sha256 == split.abstract_profile_sha256
    assert shared.tree_edge_operation_count == split.tree_edge_operation_count == 4
    assert shared.fixed_tree_set_sha256 != split.fixed_tree_set_sha256
    assert shared.strongest_batch_count_lower_bound == 2
    assert split.strongest_batch_count_lower_bound == 4
