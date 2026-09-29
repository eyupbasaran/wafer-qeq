from __future__ import annotations

from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys

import pytest

import waferqeq_compiler.scalable as scalable_module
from waferqeq_compiler.frontier import attempt_fixed_tree_horizon
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
    schedule_sha256,
)
from waferqeq_compiler.scalable import compile_fixed_trees
from waferqeq_compiler.search_audit import (
    encode_search_audit_bytes,
    search_audit_sha256,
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
    resident_words: int = 8,
    sender_resources: int = 1,
    receiver_resources: int = 1,
) -> AbstractProfile:
    resources = [
        *(('receiver:recv0', receiver_resources),),
        *(('sender:send0', sender_resources),),
    ]
    return AbstractProfile(
        profile_id=f'frontier-test:{label}',
        slots_per_epoch=slots,
        max_batch_words=batch_words,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=resident_words,
        resource_capacities=tuple(sorted(resources)),
    )


def _compile(
    width: int,
    height: int,
    demands: tuple[ValueDemand, ...],
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    label: str,
):
    workload = WorkloadIR(MeshSpec(width, height), demands, label)
    result = compile_fixed_trees(workload, trees, profile)
    assert result.status == 'feasible'
    assert result.schedule is not None
    assert result.verification is not None
    verify_schedule(result.schedule, profile=profile)
    return result


def _cross_link_gap_fixture() -> tuple[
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
    profile = AbstractProfile(
        profile_id='edge-gap',
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1000,
        resource_capacities=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
        ),
    )
    return WorkloadIR(MeshSpec(3, 2), demands, 'edge-gap'), trees, profile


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
    profile = AbstractProfile(
        profile_id='packing-gap',
        slots_per_epoch=1,
        max_batch_words=10,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1000,
        resource_capacities=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
        ),
    )
    return WorkloadIR(MeshSpec(2, 1), demands, 'packing-gap'), trees, profile


def test_line_obeys_epoch_barrier_even_with_two_slots() -> None:
    demands = (ValueDemand(0, 0, (0, 2), 1),)
    trees = (MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),)
    result = _compile(
        3,
        1,
        demands,
        trees,
        _profile('line', slots=2),
        'frontier-line',
    )

    assert result.verification.epoch_count == 2
    assert [batch.epoch for batch in result.schedule.batches] == [0, 1]
    assert result.matched_lower_bound is True


def test_branch_uses_two_named_sender_capacity_units() -> None:
    demands = (ValueDemand(0, 1, (0, 1, 2), 1),)
    trees = (MulticastTree(0, 1, (0, 1, 2), ((1, 0), (1, 2))),)
    result = _compile(
        3,
        1,
        demands,
        trees,
        _profile(
            'branch',
            outgoing=2,
            sender_resources=2,
        ),
        'frontier-branch',
    )

    assert result.verification.epoch_count == 1
    assert len(result.schedule.batches) == 2
    assert {batch.receiver_pe for batch in result.schedule.batches} == {0, 2}


def test_opposite_directed_links_share_one_slot() -> None:
    demands = (
        ValueDemand(0, 0, (0, 1), 1),
        ValueDemand(1, 1, (0, 1), 1),
    )
    trees = (
        MulticastTree(0, 0, (0, 1), ((0, 1),)),
        MulticastTree(1, 1, (0, 1), ((1, 0),)),
    )
    result = _compile(
        2,
        1,
        demands,
        trees,
        _profile('opposite', resident_words=2),
        'frontier-opposite',
    )

    assert result.verification.epoch_count == 1
    assert {
        (batch.sender_pe, batch.receiver_pe, batch.slot)
        for batch in result.schedule.batches
    } == {(0, 1, 0), (1, 0, 0)}


def test_receiver_capacity_serializes_two_incoming_links() -> None:
    demands = (
        ValueDemand(0, 0, (0, 1), 1),
        ValueDemand(1, 2, (1, 2), 1),
    )
    trees = (
        MulticastTree(0, 0, (0, 1), ((0, 1),)),
        MulticastTree(1, 2, (1, 2), ((2, 1),)),
    )
    result = _compile(
        3,
        1,
        demands,
        trees,
        _profile('receiver', resident_words=2),
        'frontier-receiver-bottleneck',
    )

    assert result.verification.epoch_count == 2
    assert {batch.epoch for batch in result.schedule.batches} == {0, 1}


def test_ready_cotraveling_values_pack_on_each_line_edge() -> None:
    demands = (
        ValueDemand(0, 0, (0, 2), 1),
        ValueDemand(1, 0, (0, 2), 1),
    )
    trees = (
        MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),
        MulticastTree(1, 0, (0, 2), ((0, 1), (1, 2))),
    )
    result = _compile(
        3,
        1,
        demands,
        trees,
        _profile('packed-line', batch_words=2, resident_words=2),
        'frontier-packed-line',
    )

    assert result.verification.epoch_count == 2
    assert result.verification.batch_count == 2
    assert all(
        batch.value_ids == (0, 1) for batch in result.schedule.batches
    )


def test_packing_trap_stays_as_two_parallel_causal_chains() -> None:
    demands = (
        ValueDemand(0, 0, (0, 2), 1),
        ValueDemand(1, 1, (1, 3), 1),
    )
    trees = (
        MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),
        MulticastTree(1, 1, (1, 3), ((1, 2), (2, 3))),
    )
    result = _compile(
        4,
        1,
        demands,
        trees,
        _profile('packing-trap', batch_words=2, resident_words=2),
        'frontier-packing-trap',
    )

    assert result.verification.epoch_count == 2
    assert result.verification.batch_count == 4
    assert all(len(batch.value_ids) == 1 for batch in result.schedule.batches)
    assert result.matched_lower_bound is True


def test_cross_link_adversary_preserves_known_exact_range() -> None:
    workload, trees, profile = _cross_link_gap_fixture()
    result = compile_fixed_trees(workload, trees, profile)

    assert result.schedule is not None
    assert result.verification is not None
    verify_schedule(result.schedule, profile=profile)
    assert result.lower_bounds.minimum_abstract_profile_epochs == 3
    assert 3 <= result.verification.epoch_count <= 4
    assert result.audit.incumbent_schedule_sha256 == schedule_sha256(
        result.schedule
    )
    if result.verification.epoch_count == 4:
        assert result.matched_lower_bound is False
        assert result.audit.stop_reason == 'heuristic-horizon-failure'
        assert schedule_sha256(result.schedule) == (
            '856458ea14a0ea5d7be23e9a3fefaad4'
            '09d7e8cef76f53573d328c7ec2bef33a'
        )
        assert search_audit_sha256(result.audit) == (
            'f7863c466833cf2b6524553da2aa84a0'
            '37b23b9a48109f17f93b1b9036695abe'
        )
    else:
        assert result.matched_lower_bound is True
        assert result.audit.stop_reason == 'matched-lower-bound'


def test_heterogeneous_payload_adversary_preserves_known_exact_range() -> None:
    workload, trees, profile = _packing_gap_fixture()
    result = compile_fixed_trees(workload, trees, profile)

    assert result.schedule is not None
    assert result.verification is not None
    verify_schedule(result.schedule, profile=profile)
    assert result.lower_bounds.minimum_abstract_profile_epochs == 2
    assert 2 <= result.verification.epoch_count <= 3
    assert result.audit.incumbent_schedule_sha256 == schedule_sha256(
        result.schedule
    )
    if result.verification.epoch_count == 3:
        assert result.matched_lower_bound is False
        assert result.audit.stop_reason == 'heuristic-horizon-failure'
        assert schedule_sha256(result.schedule) == (
            '5e85af3d3ac606ea02dd217b560775dd'
            '2bb77eea212d3333a6bbb60091357bee'
        )
        assert search_audit_sha256(result.audit) == (
            'ff7b5ec5f30bad5d31675345b5241299'
            '12c26b1f9d67c115bd864f7353b8cca1'
        )
    else:
        assert result.matched_lower_bound is True
        assert result.audit.stop_reason == 'matched-lower-bound'


@pytest.mark.parametrize('overlap_count', range(2, 9))
def test_frontier_recovers_two_epoch_separation_family(
    overlap_count: int,
) -> None:
    demands = tuple(
        ValueDemand(value_id, value_id, (value_id, value_id + 2), 1)
        for value_id in range(overlap_count)
    )
    trees = tuple(
        MulticastTree(
            value_id,
            value_id,
            (value_id, value_id + 2),
            (
                (value_id, value_id + 1),
                (value_id + 1, value_id + 2),
            ),
        )
        for value_id in range(overlap_count)
    )
    result = _compile(
        overlap_count + 2,
        1,
        demands,
        trees,
        _profile(
            f'separation-r{overlap_count}',
            batch_words=2,
            resident_words=3,
        ),
        f'frontier-separation-r{overlap_count}',
    )

    assert result.verification.epoch_count == 2
    assert result.verification.batch_count == 2 * overlap_count
    assert result.matched_lower_bound is True


def test_failed_horizon_is_a_trace_not_an_infeasibility_claim() -> None:
    workload = WorkloadIR(
        MeshSpec(3, 1),
        (ValueDemand(0, 0, (0, 2), 1),),
        'frontier-failed-horizon',
    )
    trees = (MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),)
    attempt = attempt_fixed_tree_horizon(
        workload,
        trees,
        _profile('failed-horizon'),
        horizon=1,
    )

    assert attempt.status == 'failed'
    assert attempt.schedule is None
    assert attempt.failure is not None
    assert attempt.failure.kind == 'deadline-missed'
    assert attempt.failure.horizon == 1
    assert attempt.failure.missed_operation_links == ((0, 1),)
    assert attempt.failure.missed_sender_pes == (0,)
    assert attempt.failure.missed_receiver_pes == (1,)
    assert attempt.failure.memory_overflow_pes == ()
    assert not hasattr(attempt.failure, 'blocked_links')
    assert 'infeasible' not in attempt.failure.message


def test_preflight_memory_reports_overflow_pes_separately() -> None:
    workload = WorkloadIR(
        MeshSpec(2, 1),
        (ValueDemand(0, 0, (0, 1), 2),),
        'frontier-memory-overflow',
    )
    trees = (MulticastTree(0, 0, (0, 1), ((0, 1),)),)
    attempt = attempt_fixed_tree_horizon(
        workload,
        trees,
        _profile('memory-overflow', batch_words=2, resident_words=1),
        horizon=1,
    )

    assert attempt.status == 'failed'
    assert attempt.failure is not None
    assert attempt.failure.kind == 'preflight-memory'
    assert attempt.failure.memory_overflow_pes == (0, 1)
    assert attempt.failure.missed_operation_links == ()
    assert attempt.failure.missed_sender_pes == ()
    assert attempt.failure.missed_receiver_pes == ()


def test_search_audit_is_canonical_and_binds_incumbent() -> None:
    result = _compile(
        2,
        1,
        (ValueDemand(0, 0, (0, 1), 1),),
        (MulticastTree(0, 0, (0, 1), ((0, 1),)),),
        _profile('audit'),
        'frontier-audit',
    )

    assert result.audit.incumbent_schedule_sha256 == schedule_sha256(
        result.schedule
    )
    assert result.audit.stop_reason == 'matched-lower-bound'
    assert encode_search_audit_bytes(result.audit) == (
        encode_search_audit_bytes(result.audit)
    )
    assert len(search_audit_sha256(result.audit)) == 64


def test_compile_fails_closed_on_lower_bound_contradiction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workload = WorkloadIR(
        MeshSpec(2, 1),
        (ValueDemand(0, 0, (0, 1), 1),),
        'frontier-bound-contradiction',
    )
    trees = (MulticastTree(0, 0, (0, 1), ((0, 1),)),)
    profile = _profile('bound-contradiction')
    original_compute = scalable_module.compute_lower_bounds

    def inconsistent_compute(*args, **kwargs):
        report = original_compute(*args, **kwargs)
        return replace(report, minimum_abstract_profile_epochs=2)

    monkeypatch.setattr(
        scalable_module,
        'compute_lower_bounds',
        inconsistent_compute,
    )
    with pytest.raises(
        AssertionError,
        match='verified incumbent epoch count is below',
    ):
        compile_fixed_trees(workload, trees, profile)


def test_search_attempt_audit_rejects_contradictory_counts() -> None:
    result = _compile(
        2,
        1,
        (ValueDemand(0, 0, (0, 1), 1),),
        (MulticastTree(0, 0, (0, 1), ((0, 1),)),),
        _profile('attempt-tamper'),
        'frontier-attempt-tamper',
    )
    attempt = result.audit.attempts[0]

    with pytest.raises(ValueError, match='exceeds requested horizon'):
        replace(attempt, epoch_count=attempt.requested_horizon + 1)
    with pytest.raises(ValueError, match='remaining operations'):
        replace(attempt, remaining_operation_count=1)
    with pytest.raises(ValueError, match='batch_count'):
        replace(attempt, batch_count=-1)


def test_search_audit_rejects_tampered_sequence_and_incumbent() -> None:
    result = _compile(
        2,
        1,
        (ValueDemand(0, 0, (0, 1), 1),),
        (MulticastTree(0, 0, (0, 1), ((0, 1),)),),
        _profile('audit-tamper'),
        'frontier-audit-tamper',
    )
    audit = result.audit
    assert audit.incumbent_epoch_count is not None

    with pytest.raises(ValueError, match='nonempty attempt sequence'):
        replace(audit, attempts=())
    first_as_descent = replace(
        audit.attempts[0],
        phase='horizon-descent',
    )
    with pytest.raises(ValueError, match='phases are not canonical'):
        replace(audit, attempts=(first_as_descent,))
    with pytest.raises(ValueError, match='last feasible attempt'):
        replace(audit, incumbent_schedule_sha256='0' * 64)
    with pytest.raises(ValueError, match='lower bound exceeds incumbent'):
        replace(
            audit,
            lower_bound_epochs=audit.incumbent_epoch_count + 1,
        )
    with pytest.raises(ValueError, match='stop_reason is invalid'):
        replace(audit, stop_reason='arbitrary')
    with pytest.raises(ValueError, match='heuristic failure stop reason'):
        replace(audit, stop_reason='heuristic-horizon-failure')

    workload, trees, profile = _cross_link_gap_fixture()
    gap_audit = compile_fixed_trees(workload, trees, profile).audit
    tampered_descent = replace(
        gap_audit.attempts[1],
        requested_horizon=gap_audit.attempts[1].requested_horizon - 1,
    )
    with pytest.raises(ValueError, match='horizon descent is inconsistent'):
        replace(
            gap_audit,
            attempts=(gap_audit.attempts[0], tampered_descent),
        )


def test_schedule_and_audit_are_hash_seed_independent() -> None:
    code = '''
from waferqeq_compiler.ir import AbstractProfile, MeshSpec, MulticastTree, ValueDemand, WorkloadIR, schedule_sha256
from waferqeq_compiler.scalable import compile_fixed_trees
from waferqeq_compiler.search_audit import search_audit_sha256
w = WorkloadIR(MeshSpec(3, 1), (ValueDemand(0, 0, (0, 2), 1),), 'seed-frontier')
t = (MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),)
p = AbstractProfile('seed-frontier', 2, 1, 1, 1, 1, (('receiver:recv0', 1), ('sender:send0', 1)))
r = compile_fixed_trees(w, t, p)
print(schedule_sha256(r.schedule), search_audit_sha256(r.audit))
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
