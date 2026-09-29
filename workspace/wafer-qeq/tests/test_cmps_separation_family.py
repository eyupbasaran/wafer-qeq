from __future__ import annotations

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
    compute_lower_bounds,
    verify_schedule,
)
from waferqeq_compiler.precedence import (
    build_fixed_batch_precedence_certificate,
    verify_fixed_batch_precedence_certificate,
)


def _separation_instance(
    overlap_count: int,
) -> tuple[AbstractProfile, tuple[MulticastTree, ...], ScheduleIR, ScheduleIR]:
    profile = AbstractProfile(
        profile_id=f'cmps-separation-r{overlap_count}',
        slots_per_epoch=1,
        max_batch_words=2,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=3,
        resource_capacities=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(overlap_count + 2, 1),
        demands=tuple(
            ValueDemand(value_id, value_id, (value_id, value_id + 2), 1)
            for value_id in range(overlap_count)
        ),
        label=f'cmps-unbounded-separation-r{overlap_count}',
    )
    trees = tuple(
        MulticastTree(
            value_id,
            value_id,
            (value_id, value_id + 2),
            ((value_id, value_id + 1), (value_id + 1, value_id + 2)),
        )
        for value_id in range(overlap_count)
    )
    profile_hash = abstract_profile_sha256(profile)

    packed_batches = []
    for link_index in range(overlap_count + 1):
        if link_index == 0:
            value_ids = (0,)
        elif link_index == overlap_count:
            value_ids = (overlap_count - 1,)
        else:
            value_ids = (link_index - 1, link_index)
        packed_batches.append(
            TransferBatch(
                link_index,
                0,
                link_index,
                link_index + 1,
                value_ids,
            )
        )
    batch_minimum_schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=tuple(packed_batches),
        abstract_profile_sha256=profile_hash,
        algorithm='minimum-batch-first-separation-fixture',
    )

    joint_batches = [
        TransferBatch(0, 0, value_id, value_id + 1, (value_id,))
        for value_id in range(overlap_count)
    ]
    joint_batches.extend(
        TransferBatch(1, 0, value_id + 1, value_id + 2, (value_id,))
        for value_id in range(overlap_count)
    )
    joint_schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=tuple(
            sorted(joint_batches, key=lambda batch: batch.sort_key)
        ),
        abstract_profile_sha256=profile_hash,
        algorithm='joint-cmps-separation-fixture',
    )
    return profile, trees, batch_minimum_schedule, joint_schedule


@pytest.mark.parametrize('overlap_count', range(2, 9))
def test_batch_count_first_has_unbounded_causal_separation(
    overlap_count: int,
) -> None:
    profile, trees, packed, joint = _separation_instance(overlap_count)

    packed_report = verify_schedule(packed, profile=profile)
    joint_report = verify_schedule(joint, profile=profile)
    packed_precedence = verify_fixed_batch_precedence_certificate(
        packed,
        build_fixed_batch_precedence_certificate(packed),
    )
    bounds = compute_lower_bounds(
        joint.workload,
        trees=trees,
        schedule=joint,
        profile=profile,
    )

    used_links = {
        edge for tree in trees for edge in tree.edges
    }
    assert len(used_links) == overlap_count + 1
    assert packed_report.batch_count == len(used_links)
    assert packed_report.epoch_count == overlap_count + 1
    assert packed_precedence.minimum_causal_epochs == overlap_count + 1

    assert joint_report.batch_count == 2 * overlap_count
    assert joint_report.epoch_count == 2
    assert bounds.fixed_tree_dilation_hops == 2
    assert bounds.minimum_abstract_profile_epochs == 2
    assert packed_report.epoch_count / joint_report.epoch_count == (
        overlap_count + 1
    ) / 2
