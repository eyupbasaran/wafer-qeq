from __future__ import annotations

import pytest

pytest.importorskip('scipy')

from waferqeq_compiler import (
    AbstractProfile,
    MeshSpec,
    ValueDemand,
    WorkloadIR,
    synthesize_exact_schedule,
    verify_schedule,
)
from waferqeq_compiler.exact_fixed_tree import solve_fixed_tree_milp


def _profile(
    name: str,
    *,
    slots: int = 1,
    batch_words: int = 2,
    outgoing: int = 1,
    incoming: int = 1,
    resident_words: int = 8,
) -> AbstractProfile:
    return AbstractProfile(
        profile_id=name,
        slots_per_epoch=slots,
        max_batch_words=batch_words,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=resident_words,
        resource_capacities=(
            ('receiver:recv0', incoming),
            ('sender:send0', outgoing),
        ),
    )


def _cases() -> tuple[tuple[WorkloadIR, AbstractProfile], ...]:
    return (
        (
            WorkloadIR(
                MeshSpec(3, 1),
                (
                    ValueDemand(0, 0, (0, 2), 1),
                    ValueDemand(1, 0, (0, 2), 1),
                ),
                'agreement-packed-line',
            ),
            _profile('agreement-packed-line'),
        ),
        (
            WorkloadIR(
                MeshSpec(2, 2),
                (ValueDemand(0, 0, (0, 1, 2, 3), 1),),
                'agreement-branch',
            ),
            _profile('agreement-branch', batch_words=1, resident_words=1),
        ),
        (
            WorkloadIR(
                MeshSpec(2, 2),
                (
                    ValueDemand(0, 0, (0, 3), 1),
                    ValueDemand(1, 3, (0, 3), 1),
                ),
                'agreement-crossed-diagonals',
            ),
            _profile('agreement-crossed-diagonals', resident_words=2),
        ),
        (
            WorkloadIR(
                MeshSpec(3, 1),
                (ValueDemand(0, 1, (0, 1, 2), 1),),
                'agreement-two-way-fanout',
            ),
            _profile(
                'agreement-two-way-fanout',
                batch_words=1,
                outgoing=2,
                resident_words=1,
            ),
        ),
        (
            WorkloadIR(
                MeshSpec(2, 1),
                (
                    ValueDemand(0, 0, (0, 1), 1),
                    ValueDemand(1, 1, (0, 1), 1),
                ),
                'agreement-opposite-links',
            ),
            _profile('agreement-opposite-links', batch_words=1, resident_words=2),
        ),
        (
            WorkloadIR(
                MeshSpec(2, 2),
                (
                    ValueDemand(0, 0, (0, 3), 1),
                    ValueDemand(1, 1, (1,), 1),
                ),
                'agreement-memory-detour',
            ),
            _profile('agreement-memory-detour', batch_words=1, resident_words=1),
        ),
        (
            WorkloadIR(
                MeshSpec(2, 2),
                (
                    ValueDemand(0, 0, (0, 1, 2), 1),
                    ValueDemand(1, 3, (1, 2, 3), 1),
                ),
                'agreement-two-slots',
            ),
            _profile(
                'agreement-two-slots',
                slots=2,
                batch_words=1,
                resident_words=2,
            ),
        ),
        (
            WorkloadIR(
                MeshSpec(4, 1),
                (ValueDemand(0, 0, (0, 3), 1),),
                'agreement-four-pe-line',
            ),
            _profile('agreement-four-pe-line', batch_words=1, resident_words=1),
        ),
        (
            WorkloadIR(
                MeshSpec(2, 2),
                (
                    ValueDemand(0, 0, (0, 1, 2, 3), 1),
                    ValueDemand(1, 3, (0, 1, 2, 3), 1),
                ),
                'agreement-two-broadcasts',
            ),
            _profile('agreement-two-broadcasts', resident_words=2),
        ),
        (
            WorkloadIR(
                MeshSpec(1, 1),
                (ValueDemand(0, 0, (0,), 7),),
                'agreement-local-only',
            ),
            _profile(
                'agreement-local-only',
                batch_words=1,
                resident_words=7,
            ),
        ),
    )


@pytest.mark.parametrize(('workload', 'profile'), _cases())
def test_independent_milp_matches_exhaustive_oracle(
    workload: WorkloadIR,
    profile: AbstractProfile,
) -> None:
    oracle = synthesize_exact_schedule(workload, profile=profile)
    assert oracle.status == 'optimal'
    assert oracle.schedule is not None
    verify_schedule(oracle.schedule, profile=profile)

    milp = solve_fixed_tree_milp(
        workload,
        oracle.schedule.trees,
        profile,
        incumbent=oracle.schedule,
    )

    assert milp.certificate.optimal_epoch_count == oracle.optimal_epoch_count
    assert milp.verification.epoch_count == oracle.optimal_epoch_count
    assert milp.certificate.integer_rows_replayed is True
    assert milp.certificate.verifier_replayed is True
