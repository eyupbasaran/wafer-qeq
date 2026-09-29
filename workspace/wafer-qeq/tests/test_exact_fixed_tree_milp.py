from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

pytest.importorskip('scipy')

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
from waferqeq_compiler.exact_fixed_tree import (
    FIXED_TREE_MILP_SCOPE,
    FIXED_TREE_OPTIMALITY_SCOPE,
    FixedTreeMilpIncomplete,
    FixedTreeMilpOptions,
    FixedTreeMilpSoundnessError,
    fixed_tree_milp_certificate_sha256,
    solve_fixed_tree_milp,
)


def _profile(
    *,
    profile_id: str,
    slots: int = 1,
    batch_words: int = 4,
    outgoing: int = 1,
    incoming: int = 1,
    resident_words: int = 16,
    resources: tuple[tuple[str, int], ...] = (
        ('receiver:recv0', 1),
        ('sender:send0', 1),
    ),
) -> AbstractProfile:
    return AbstractProfile(
        profile_id=profile_id,
        slots_per_epoch=slots,
        max_batch_words=batch_words,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=resident_words,
        resource_capacities=tuple(sorted(resources)),
    )


def _three_epoch_packed_line() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
    ScheduleIR,
]:
    profile = _profile(
        profile_id='exact-packed-line',
        batch_words=3,
        resident_words=3,
    )
    workload = WorkloadIR(
        mesh=MeshSpec(3, 1),
        demands=(
            ValueDemand(0, 0, (0, 1, 2), 2),
            ValueDemand(1, 0, (0, 1, 2), 1),
        ),
        label='exact-packed-line',
    )
    trees = tuple(
        MulticastTree(
            value_id,
            0,
            (0, 1, 2),
            ((0, 1), (1, 2)),
        )
        for value_id in range(2)
    )
    incumbent = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 0, 1, (1,)),
            TransferBatch(1, 0, 1, 2, (0,)),
            TransferBatch(2, 0, 1, 2, (1,)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='valid-but-unpacked-three-epoch-incumbent',
    )
    verify_schedule(incumbent, profile=profile)
    return workload, trees, profile, incumbent


def test_exact_model_improves_verified_horizon_and_is_reproducible() -> None:
    workload, trees, profile, incumbent = _three_epoch_packed_line()

    first = solve_fixed_tree_milp(
        workload, trees, profile, incumbent=incumbent
    )
    second = solve_fixed_tree_milp(
        workload, trees, profile, incumbent=incumbent
    )

    assert first.verification.epoch_count == 2
    assert first.verification.batch_count == 2
    assert first.certificate.horizon_epochs == 3
    assert first.certificate.optimal_epoch_count == 2
    assert first.certificate.integer_rows_replayed is True
    assert first.certificate.verifier_replayed is True
    assert first.certificate.formal_proof is False
    assert first.certificate.scope == FIXED_TREE_MILP_SCOPE
    assert (
        first.certificate.optimality_scope
        == FIXED_TREE_OPTIMALITY_SCOPE
    )
    assert first.certificate.mip_gap_hex == float(0.0).hex()
    assert first.certificate.model_sha256 == second.certificate.model_sha256
    assert (
        first.certificate.witness_sha256
        == second.certificate.witness_sha256
    )
    assert first.certificate.schedule_sha256 == (
        second.certificate.schedule_sha256
    )
    assert fixed_tree_milp_certificate_sha256(first.certificate) == (
        fixed_tree_milp_certificate_sha256(second.certificate)
    )
    assert tuple(batch.value_ids for batch in first.schedule.batches) == (
        (0, 1),
        (0, 1),
    )


def test_epoch_barrier_remains_strict_even_with_two_slots() -> None:
    profile = _profile(
        profile_id='exact-two-slot-line',
        slots=2,
        batch_words=1,
        resident_words=1,
    )
    workload = WorkloadIR(
        mesh=MeshSpec(3, 1),
        demands=(ValueDemand(0, 0, (0, 1, 2), 1),),
        label='exact-two-slot-line',
    )
    trees = (
        MulticastTree(0, 0, (0, 1, 2), ((0, 1), (1, 2))),
    )
    incumbent = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 1, 0, 1, (0,)),
            TransferBatch(1, 0, 1, 2, (0,)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='two-slot-line-incumbent',
    )

    result = solve_fixed_tree_milp(
        workload, trees, profile, incumbent=incumbent
    )

    assert result.verification.epoch_count == 2
    assert result.schedule.batches[0].epoch == 0
    assert result.schedule.batches[1].epoch == 1


def test_values_pack_into_one_batch_when_word_capacity_allows() -> None:
    profile = _profile(
        profile_id='exact-one-link-packing',
        batch_words=4,
        resident_words=4,
    )
    workload = WorkloadIR(
        mesh=MeshSpec(2, 1),
        demands=(
            ValueDemand(0, 0, (0, 1), 2),
            ValueDemand(1, 0, (0, 1), 2),
        ),
        label='exact-one-link-packing',
    )
    trees = (
        MulticastTree(0, 0, (0, 1), ((0, 1),)),
        MulticastTree(1, 0, (0, 1), ((0, 1),)),
    )
    incumbent = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 0, 1, (1,)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='unpacked-one-link-incumbent',
    )

    result = solve_fixed_tree_milp(
        workload, trees, profile, incumbent=incumbent
    )

    assert result.verification.epoch_count == 1
    assert result.verification.batch_count == 1
    assert result.schedule.batches[0].value_ids == (0, 1)
    assert result.verification.maximum_batch_words == 4


def test_named_sender_resources_enable_same_step_fanout() -> None:
    profile = _profile(
        profile_id='exact-named-resource-fanout',
        batch_words=1,
        outgoing=2,
        incoming=1,
        resident_words=1,
        resources=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
            ('sender:send1', 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(2, 2),
        demands=(ValueDemand(0, 0, (0, 1, 2), 1),),
        label='exact-named-resource-fanout',
    )
    trees = (
        MulticastTree(0, 0, (0, 1, 2), ((0, 1), (0, 2))),
    )
    incumbent = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,), send_resource='send0'),
            TransferBatch(0, 0, 0, 2, (0,), send_resource='send1'),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='two-sender-resource-incumbent',
    )

    result = solve_fixed_tree_milp(
        workload, trees, profile, incumbent=incumbent
    )

    assert result.verification.epoch_count == 1
    assert {batch.send_resource for batch in result.schedule.batches} == {
        'send0',
        'send1',
    }


def test_empty_fixed_tree_has_analytical_zero_epoch_certificate() -> None:
    profile = _profile(profile_id='exact-empty-fixed-tree')
    workload = WorkloadIR(
        mesh=MeshSpec(1, 1),
        demands=(ValueDemand(0, 0, (0,), 1),),
        label='exact-empty-fixed-tree',
    )
    trees = (MulticastTree(0, 0, (0,), ()),)
    incumbent = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='empty-incumbent',
    )

    result = solve_fixed_tree_milp(
        workload, trees, profile, incumbent=incumbent
    )

    assert result.verification.epoch_count == 0
    assert result.certificate.optimal_epoch_count == 0
    assert result.certificate.solver_message == (
        'analytical empty fixed-tree event set'
    )
    assert result.certificate.integer_rows_replayed is True


def test_incumbent_must_bind_exact_workload_trees_and_profile() -> None:
    workload, trees, profile, incumbent = _three_epoch_packed_line()
    other_workload = replace(workload, label='different-workload')
    with pytest.raises(ValueError, match='incumbent workload differs'):
        solve_fixed_tree_milp(
            other_workload,
            trees,
            profile,
            incumbent=incumbent,
        )

    other_profile = replace(profile, profile_id='different-profile')
    with pytest.raises(ValueError, match='digest'):
        solve_fixed_tree_milp(
            workload,
            trees,
            other_profile,
            incumbent=incumbent,
        )


def test_exact_milp_entry_rejects_falsey_subclass_and_mutated_options() -> None:
    workload, trees, profile, incumbent = _three_epoch_packed_line()

    class FalseyMilpOptions(FixedTreeMilpOptions):
        def __bool__(self) -> bool:
            return False

    with pytest.raises(TypeError, match='exactly FixedTreeMilpOptions'):
        solve_fixed_tree_milp(
            workload,
            trees,
            profile,
            incumbent=incumbent,
            options=FalseyMilpOptions(),
        )

    options = FixedTreeMilpOptions()
    object.__setattr__(options, 'integrality_tolerance', 0.0)
    with pytest.raises(ValueError, match='integrality_tolerance'):
        solve_fixed_tree_milp(
            workload,
            trees,
            profile,
            incumbent=incumbent,
            options=options,
        )

def test_incomplete_and_fractional_solver_outputs_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import waferqeq_compiler.exact_fixed_tree as exact

    workload, trees, profile, incumbent = _three_epoch_packed_line()

    def incomplete(model, options):
        return SimpleNamespace(
            status=1,
            success=False,
            message='time limit',
        )

    monkeypatch.setattr(exact, '_run_milp', incomplete)
    with pytest.raises(FixedTreeMilpIncomplete, match='did not prove'):
        solve_fixed_tree_milp(
            workload, trees, profile, incumbent=incumbent
        )

    def fractional(model, options):
        return SimpleNamespace(
            status=0,
            success=True,
            message='claimed optimal',
            mip_gap=0.0,
            x=[0.5] * len(model.variable_names),
            fun=2.0,
            mip_dual_bound=2.0,
            mip_node_count=1,
        )

    monkeypatch.setattr(exact, '_run_milp', fractional)
    with pytest.raises(
        FixedTreeMilpSoundnessError, match='unambiguously binary'
    ):
        solve_fixed_tree_milp(
            workload, trees, profile, incumbent=incumbent
        )
