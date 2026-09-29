from __future__ import annotations

from dataclasses import replace
import json

import pytest

from waferqeq_compiler import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    ScheduleViolation,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    compute_lower_bounds,
    decode_abstract_profile_bytes,
    decode_schedule_bytes,
    decode_workload_bytes,
    encode_abstract_profile_bytes,
    encode_schedule_bytes,
    encode_workload_bytes,
    schedule_record,
    schedule_sha256,
    verify_multicast_trees,
    verify_schedule,
    verify_semantics,
    workload_sha256,
)
from waferqeq_compiler.search_audit import fixed_tree_set_sha256


TEST_PROFILE = AbstractProfile(
    profile_id='test-packed-line-v1',
    slots_per_epoch=1,
    max_batch_words=3,
    max_outgoing_batches_per_pe_slot=1,
    max_incoming_batches_per_pe_slot=1,
    max_resident_words_per_pe=3,
    resource_capacities=(('receiver:recv0', 1), ('sender:send0', 1)),
)


def _packed_line_schedule() -> ScheduleIR:
    mesh = MeshSpec(width=3, height=1)
    demands = (
        ValueDemand(0, 0, (0, 1, 2), 2),
        ValueDemand(1, 0, (0, 1, 2), 1),
    )
    workload = WorkloadIR(
        mesh=mesh,
        demands=demands,
        label='two-value-packed-line',
    )
    trees = tuple(
        MulticastTree(
            value_id=value_id,
            root_pe=0,
            terminal_pes=(0, 1, 2),
            edges=((0, 1), (1, 2)),
        )
        for value_id in range(2)
    )
    return ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0, 1)),
            TransferBatch(1, 0, 1, 2, (0, 1)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(TEST_PROFILE),
        algorithm='packed-line',
    )


def test_valid_packed_line_verifies_semantics_and_external_profile() -> None:
    schedule = _packed_line_schedule()
    semantic = verify_semantics(schedule)
    assert semantic.abstract_resources_verified is False
    assert semantic.scope == 'abstract-multicast-semantics-v1'
    report = verify_schedule(schedule, profile=TEST_PROFILE)
    assert report.abstract_resources_verified is True
    assert report.scope == 'abstract-link-slot-v1'
    assert report.abstract_profile_sha256 == abstract_profile_sha256(TEST_PROFILE)
    assert report.value_count == 2
    assert report.tree_edge_count == 4
    assert report.batch_count == 2
    assert report.epoch_count == 2
    assert report.delivered_memberships == 6
    assert report.transit_only_memberships == 0
    assert report.maximum_resident_values_on_one_pe == 2
    assert report.maximum_resident_words_on_one_pe == 3
    assert report.maximum_batch_words == 3
    assert report.schedule_sha256 == schedule_sha256(schedule)
    assert 'colors_and_router_configuration' in report.unverified_wse_features


def test_lower_bounds_are_exact_for_packed_line_fixture() -> None:
    schedule = _packed_line_schedule()
    bounds = compute_lower_bounds(
        schedule.workload,
        schedule=schedule,
        profile=TEST_PROFILE,
    )
    assert bounds.workload_sha256 == workload_sha256(schedule.workload)
    assert bounds.fixed_tree_set_sha256 == fixed_tree_set_sha256(
        schedule.workload,
        schedule.trees,
    )
    assert bounds.abstract_profile_sha256 == abstract_profile_sha256(
        TEST_PROFILE
    )
    assert bounds.schedule_sha256 == schedule_sha256(schedule)
    assert bounds.shortest_path_dilation_hops == 2
    assert bounds.maximum_source_injection_words == 3
    assert bounds.maximum_receiver_acceptance_words == 3
    assert bounds.maximum_axis_cut_average_words_per_link == 3
    assert bounds.maximum_singleton_cut_average_words_per_link == 3
    assert bounds.maximum_singleton_cut_indivisible_words_per_link == 3
    assert bounds.fixed_tree_dilation_hops == 2
    assert bounds.maximum_fixed_directed_link_words == 3
    assert bounds.maximum_fixed_outgoing_words_per_pe == 3
    assert bounds.maximum_fixed_incoming_words_per_pe == 3
    assert bounds.minimum_abstract_profile_epochs == 2
    assert bounds.schedule_epoch_count == 2


def test_lower_bound_report_rejects_malformed_or_missing_bindings() -> None:
    schedule = _packed_line_schedule()
    bounds = compute_lower_bounds(
        schedule.workload,
        schedule=schedule,
        profile=TEST_PROFILE,
    )

    for field in (
        'workload_sha256',
        'fixed_tree_set_sha256',
        'abstract_profile_sha256',
        'schedule_sha256',
    ):
        with pytest.raises(ValueError, match='lowercase SHA-256'):
            replace(bounds, **{field: 'not-a-digest'})

    with pytest.raises(ValueError, match='fixed-tree digest'):
        replace(bounds, fixed_tree_set_sha256=None)
    with pytest.raises(ValueError, match='profile ID and digest'):
        replace(bounds, abstract_profile_sha256=None)
    with pytest.raises(ValueError, match='schedule digest'):
        replace(bounds, schedule_sha256=None)


def test_lower_bound_report_rejects_mutated_counter_witnesses() -> None:
    schedule = _packed_line_schedule()
    bounds = compute_lower_bounds(
        schedule.workload,
        schedule=schedule,
        profile=TEST_PROFILE,
    )
    maximum_and_witness_fields = (
        (
            'maximum_fixed_directed_link_words',
            'maximum_fixed_directed_link_words_edge',
        ),
        (
            'maximum_fixed_outgoing_words_per_pe',
            'maximum_fixed_outgoing_words_pe',
        ),
        (
            'maximum_fixed_incoming_words_per_pe',
            'maximum_fixed_incoming_words_pe',
        ),
        (
            'maximum_fixed_directed_link_batches',
            'maximum_fixed_directed_link_batches_edge',
        ),
        (
            'maximum_fixed_outgoing_batches_per_pe',
            'maximum_fixed_outgoing_batches_pe',
        ),
        (
            'maximum_fixed_incoming_batches_per_pe',
            'maximum_fixed_incoming_batches_pe',
        ),
    )

    for maximum_field, witness_field in maximum_and_witness_fields:
        with pytest.raises(ValueError, match='witness'):
            replace(bounds, **{witness_field: None})
        with pytest.raises(ValueError, match='witness'):
            replace(bounds, **{maximum_field: 0})

    unbound = compute_lower_bounds(schedule.workload)
    with pytest.raises(ValueError, match='witness'):
        replace(unbound, maximum_fixed_directed_link_words_edge=(0, 1))
    with pytest.raises(ValueError, match='witness'):
        replace(unbound, maximum_fixed_outgoing_batches_pe=0)


def test_lower_bound_tree_binding_distinguishes_equal_size_transplants() -> None:
    workload = WorkloadIR(
        mesh=MeshSpec(2, 2),
        demands=(
            ValueDemand(0, 0, (0, 3), 4),
            ValueDemand(1, 0, (0, 3), 4),
        ),
        label='lower-bound-tree-binding-transplant',
    )
    shared_path = (
        MulticastTree(0, 0, (0, 3), ((0, 1), (1, 3))),
        MulticastTree(1, 0, (0, 3), ((0, 1), (1, 3))),
    )
    split_paths = (
        MulticastTree(0, 0, (0, 3), ((0, 1), (1, 3))),
        MulticastTree(1, 0, (0, 3), ((0, 2), (2, 3))),
    )
    profile = replace(
        TEST_PROFILE,
        profile_id='lower-bound-tree-binding-profile',
        max_batch_words=10,
        max_resident_words_per_pe=100,
    )

    shared = compute_lower_bounds(
        workload,
        trees=shared_path,
        profile=profile,
    )
    split = compute_lower_bounds(
        workload,
        trees=split_paths,
        profile=profile,
    )

    assert shared.workload_sha256 == split.workload_sha256
    assert shared.abstract_profile_sha256 == split.abstract_profile_sha256
    assert shared.fixed_tree_set_sha256 != split.fixed_tree_set_sha256
    assert shared.maximum_fixed_directed_link_words == 8
    assert split.maximum_fixed_directed_link_words == 4


def test_lower_bound_schedule_binding_distinguishes_schedule_transplants() -> None:
    packed = _packed_line_schedule()
    split = replace(
        packed,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 0, 1, (1,)),
            TransferBatch(1, 0, 1, 2, (0,)),
            TransferBatch(2, 0, 1, 2, (1,)),
        ),
        algorithm='split-line',
    )
    packed_bounds = compute_lower_bounds(
        packed.workload,
        schedule=packed,
        profile=TEST_PROFILE,
    )
    split_bounds = compute_lower_bounds(
        split.workload,
        schedule=split,
        profile=TEST_PROFILE,
    )

    assert packed_bounds.workload_sha256 == split_bounds.workload_sha256
    assert (
        packed_bounds.fixed_tree_set_sha256
        == split_bounds.fixed_tree_set_sha256
    )
    assert (
        packed_bounds.abstract_profile_sha256
        == split_bounds.abstract_profile_sha256
    )
    assert packed_bounds.schedule_sha256 != split_bounds.schedule_sha256
    assert packed_bounds.total_fixed_batches == 2
    assert split_bounds.total_fixed_batches == 4
    assert packed_bounds.schedule_epoch_count == 2
    assert split_bounds.schedule_epoch_count == 3


def test_epoch_barrier_rejects_forwarding_before_residency() -> None:
    schedule = _packed_line_schedule()
    bad = replace(
        schedule,
        batches=(schedule.batches[0], replace(schedule.batches[1], epoch=0)),
    )
    with pytest.raises(ScheduleViolation, match='before it is resident'):
        verify_schedule(bad, profile=TEST_PROFILE)


def test_split_batch_rejects_directed_link_reuse() -> None:
    schedule = _packed_line_schedule()
    bad = replace(
        schedule,
        batches=(
            replace(schedule.batches[0], value_ids=(0,)),
            replace(schedule.batches[0], value_ids=(1,)),
            schedule.batches[1],
        ),
    )
    with pytest.raises(ScheduleViolation, match='reuses directed link'):
        verify_schedule(bad, profile=TEST_PROFILE)


def test_missing_tree_edge_operation_fails_closed() -> None:
    schedule = _packed_line_schedule()
    bad = replace(schedule, batches=(schedule.batches[0],))
    with pytest.raises(ScheduleViolation, match='tree edge is not scheduled'):
        verify_schedule(bad, profile=TEST_PROFILE)


def test_profile_hash_and_unknown_resources_fail_closed() -> None:
    schedule = _packed_line_schedule()
    with pytest.raises(ScheduleViolation, match='digest'):
        verify_schedule(
            replace(schedule, abstract_profile_sha256='0' * 64),
            profile=TEST_PROFILE,
        )
    bad_batch = replace(schedule.batches[0], send_resource='invented')
    bad = replace(schedule, batches=(bad_batch, schedule.batches[1]))
    with pytest.raises(ScheduleViolation, match='unknown abstract resource'):
        verify_schedule(bad, profile=TEST_PROFILE)


def test_resident_word_limit_is_mandatory_and_enforced() -> None:
    schedule = _packed_line_schedule()
    small_profile = replace(
        TEST_PROFILE,
        profile_id='test-packed-line-small-memory-v1',
        max_resident_words_per_pe=2,
    )
    bad = replace(
        schedule,
        abstract_profile_sha256=abstract_profile_sha256(small_profile),
    )
    with pytest.raises(ScheduleViolation, match='maximum resident words'):
        verify_schedule(bad, profile=small_profile)


def test_tree_only_verifier_rejects_nonadjacent_wrong_root_and_detached_cycle() -> None:
    schedule = _packed_line_schedule()
    nonadjacent = replace(schedule.trees[0], edges=((0, 2),))
    with pytest.raises(ScheduleViolation, match='non-adjacent'):
        verify_multicast_trees(
            schedule.workload,
            (nonadjacent, schedule.trees[1]),
        )

    wrong_root = MulticastTree(
        value_id=0,
        root_pe=1,
        terminal_pes=(0, 1, 2),
        edges=((1, 0), (1, 2)),
    )
    with pytest.raises(ScheduleViolation, match='root differs'):
        verify_multicast_trees(
            schedule.workload,
            (wrong_root, schedule.trees[1]),
        )

    cycle_workload = WorkloadIR(
        mesh=MeshSpec(3, 2),
        demands=(ValueDemand(0, 0, (0, 2), 1),),
        label='detached-cycle',
    )
    detached_cycle = MulticastTree(
        value_id=0,
        root_pe=0,
        terminal_pes=(0, 2),
        edges=((0, 1), (1, 2), (3, 4), (4, 3)),
    )
    with pytest.raises(ScheduleViolation, match='detached cycle'):
        compute_lower_bounds(cycle_workload, trees=(detached_cycle,))


def test_fixed_tree_dilation_counts_detours_and_nonterminal_leaves() -> None:
    profile = AbstractProfile(
        profile_id='test-2x2-v1',
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=4,
        resource_capacities=(('receiver:recv0', 1), ('sender:send0', 1)),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(2, 2),
        demands=(ValueDemand(0, 0, (0, 1), 1),),
        label='detour',
    )
    detour = MulticastTree(0, 0, (0, 1), ((0, 2), (2, 3), (3, 1)))
    bounds = compute_lower_bounds(workload, trees=(detour,), profile=profile)
    assert bounds.shortest_path_dilation_hops == 1
    assert bounds.fixed_tree_dilation_hops == 3
    assert bounds.minimum_abstract_profile_epochs >= 3

    branch = MulticastTree(0, 0, (0, 1), ((0, 1), (0, 2), (2, 3)))
    branch_bounds = compute_lower_bounds(
        workload, trees=(branch,), profile=profile
    )
    assert branch_bounds.fixed_tree_dilation_hops == 2


def test_exact_integer_ceiling_survives_beyond_float_precision() -> None:
    payload = 2**53 + 1
    workload = WorkloadIR(
        mesh=MeshSpec(2, 1),
        demands=(ValueDemand(0, 0, (0, 1), payload),),
        label='large-integer-ceiling',
    )
    profile = AbstractProfile(
        profile_id='test-large-integer-v1',
        slots_per_epoch=1,
        max_batch_words=2,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=payload,
        resource_capacities=(('receiver:recv0', 1), ('sender:send0', 1)),
    )
    bounds = compute_lower_bounds(workload, profile=profile)
    assert bounds.axis_cut_epoch_bound == 4_503_599_627_370_497


def test_tiny_feasible_line_sweep_never_exceeds_verified_epochs() -> None:
    for width in range(2, 6):
        for payload in range(1, 4):
            profile = AbstractProfile(
                profile_id=f'tiny-line-{width}-{payload}',
                slots_per_epoch=1,
                max_batch_words=payload,
                max_outgoing_batches_per_pe_slot=1,
                max_incoming_batches_per_pe_slot=1,
                max_resident_words_per_pe=payload,
                resource_capacities=(
                    ('receiver:recv0', 1),
                    ('sender:send0', 1),
                ),
            )
            workload = WorkloadIR(
                mesh=MeshSpec(width, 1),
                demands=(
                    ValueDemand(0, 0, tuple(range(width)), payload),
                ),
                label=f'tiny-line-{width}-{payload}',
            )
            tree = MulticastTree(
                0,
                0,
                tuple(range(width)),
                tuple((pe, pe + 1) for pe in range(width - 1)),
            )
            schedule = ScheduleIR(
                workload=workload,
                trees=(tree,),
                batches=tuple(
                    TransferBatch(epoch, 0, epoch, epoch + 1, (0,))
                    for epoch in range(width - 1)
                ),
                abstract_profile_sha256=abstract_profile_sha256(profile),
                algorithm='tiny-line-path',
            )
            report = verify_schedule(schedule, profile=profile)
            bounds = compute_lower_bounds(
                workload, schedule=schedule, profile=profile
            )
            assert bounds.minimum_abstract_profile_epochs <= report.epoch_count


def test_canonical_codecs_round_trip_and_reject_malformed_records() -> None:
    schedule = _packed_line_schedule()
    profile_bytes = encode_abstract_profile_bytes(TEST_PROFILE)
    workload_bytes = encode_workload_bytes(schedule.workload)
    schedule_bytes = encode_schedule_bytes(schedule)
    assert decode_abstract_profile_bytes(profile_bytes) == TEST_PROFILE
    assert decode_workload_bytes(workload_bytes) == schedule.workload
    assert decode_schedule_bytes(schedule_bytes) == schedule
    assert encode_schedule_bytes(decode_schedule_bytes(schedule_bytes)) == schedule_bytes

    record = schedule_record(schedule)
    record['unknown'] = 1
    unknown = json.dumps(record, sort_keys=True, separators=(',', ':')).encode('ascii')
    with pytest.raises(ValueError, match='unknown'):
        decode_schedule_bytes(unknown)

    record = schedule_record(schedule)
    del record['algorithm']
    missing = json.dumps(record, sort_keys=True, separators=(',', ':')).encode('ascii')
    with pytest.raises(ValueError, match='missing'):
        decode_schedule_bytes(missing)

    record = schedule_record(schedule)
    record['batches'][0]['epoch'] = False
    boolean = json.dumps(record, sort_keys=True, separators=(',', ':')).encode('ascii')
    with pytest.raises(ValueError, match='nonnegative integer'):
        decode_schedule_bytes(boolean)

    with pytest.raises(ValueError, match='canonical'):
        decode_schedule_bytes(schedule_bytes + b' ')


def test_huge_epoch_rejects_immediately_and_batches_require_canonical_order() -> None:
    with pytest.raises(ValueError, match='epoch exceeds'):
        TransferBatch(2**63, 0, 0, 1, (0,))
    schedule = _packed_line_schedule()
    with pytest.raises(ValueError, match='canonical order'):
        replace(schedule, batches=tuple(reversed(schedule.batches)))
