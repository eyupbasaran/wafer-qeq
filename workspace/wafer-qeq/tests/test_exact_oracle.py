from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

import pytest

from waferqeq_compiler import (
    AbstractProfile,
    LogicalExchangeProblem,
    LogicalValueDemand,
    MeshSpec,
    OracleSearchLimit,
    ValueDemand,
    WorkloadIR,
    compute_lower_bounds,
    exact_placement_result_record,
    exact_placement_result_sha256,
    logical_problem_sha256,
    oracle_result_record,
    oracle_result_sha256,
    schedule_sha256,
    synthesize_exact_placement_schedule,
    synthesize_exact_schedule,
    verify_schedule,
)


REPO = Path(__file__).resolve().parents[1]


def _profile(
    *,
    slots: int = 1,
    batch_words: int = 8,
    outgoing: int = 1,
    incoming: int = 1,
    resident_words: int = 64,
    send_resources: int | None = None,
    receive_resources: int | None = None,
) -> AbstractProfile:
    send_capacity = outgoing if send_resources is None else send_resources
    receive_capacity = incoming if receive_resources is None else receive_resources
    return AbstractProfile(
        profile_id=(
            f'test-exact-s{slots}-b{batch_words}-o{outgoing}-i{incoming}'
            f'-m{resident_words}-sr{send_capacity}-rr{receive_capacity}'
        ),
        slots_per_epoch=slots,
        max_batch_words=batch_words,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=resident_words,
        resource_capacities=(
            ('receiver:recv0', receive_capacity),
            ('sender:send0', send_capacity),
        ),
    )


def _workload(
    width: int,
    height: int,
    demands: tuple[ValueDemand, ...],
    label: str,
) -> WorkloadIR:
    return WorkloadIR(
        mesh=MeshSpec(width, height),
        demands=demands,
        label=label,
    )


def test_local_only_problem_has_certified_zero_epoch_optimum() -> None:
    workload = _workload(
        1,
        1,
        (ValueDemand(0, 0, (0,), 2),),
        'local-only',
    )
    profile = _profile(batch_words=2, resident_words=2)
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.status == 'optimal'
    assert result.optimal_epoch_count == 0
    assert result.schedule is not None
    assert result.schedule.batches == ()
    assert result.schedule.trees[0].edges == ()
    verify_schedule(result.schedule, profile=profile)


def test_line_requires_one_causal_epoch_per_hop_even_with_two_slots() -> None:
    workload = _workload(
        3,
        1,
        (ValueDemand(0, 0, (0, 2), 1),),
        'three-pe-line',
    )
    profile = _profile(slots=2, batch_words=1, resident_words=1)
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.status == 'optimal'
    assert result.optimal_epoch_count == 2
    assert result.schedule is not None
    assert result.schedule.trees[0].edges == ((0, 1), (1, 2))
    assert [batch.epoch for batch in result.schedule.batches] == [0, 1]


def test_oracle_chooses_one_of_two_minimum_routes_deterministically() -> None:
    workload = _workload(
        2,
        2,
        (ValueDemand(0, 0, (0, 3), 1),),
        'two-by-two-diagonal',
    )
    profile = _profile(batch_words=1, resident_words=1)
    first = synthesize_exact_schedule(workload, profile=profile)
    second = synthesize_exact_schedule(workload, profile=profile)
    assert first.optimal_epoch_count == 2
    assert first.schedule is not None and second.schedule is not None
    assert schedule_sha256(first.schedule) == schedule_sha256(second.schedule)
    assert first.schedule.trees[0].edges in (
        ((0, 1), (1, 3)),
        ((0, 2), (2, 3)),
    )


def test_shared_multicast_branches_and_reaches_three_terminals_in_two_epochs() -> None:
    workload = _workload(
        2,
        2,
        (ValueDemand(0, 0, (0, 1, 2, 3), 1),),
        'two-by-two-broadcast',
    )
    profile = _profile(batch_words=1, resident_words=1)
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.optimal_epoch_count == 2
    assert result.schedule is not None
    assert len(result.schedule.trees[0].edges) == 3
    verify_schedule(result.schedule, profile=profile)


def test_oracle_packs_cotraveling_values_when_batch_capacity_allows() -> None:
    workload = _workload(
        3,
        1,
        (
            ValueDemand(0, 0, (0, 2), 1),
            ValueDemand(1, 0, (0, 2), 1),
        ),
        'packed-two-value-line',
    )
    profile = _profile(batch_words=2, resident_words=2)
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.optimal_epoch_count == 2
    assert result.schedule is not None
    assert len(result.schedule.batches) == 2
    assert all(batch.value_ids == (0, 1) for batch in result.schedule.batches)


def test_slots_allow_resource_reuse_without_same_epoch_forwarding() -> None:
    workload = _workload(
        2,
        1,
        (
            ValueDemand(0, 0, (0, 1), 1),
            ValueDemand(1, 0, (0, 1), 1),
        ),
        'two-values-two-slots',
    )
    profile = _profile(slots=2, batch_words=1, resident_words=2)
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.optimal_epoch_count == 1
    assert result.schedule is not None
    assert len(result.schedule.batches) == 2
    assert {batch.slot for batch in result.schedule.batches} == {0, 1}


def test_multiple_named_resource_capacity_allows_two_branches_in_one_slot() -> None:
    workload = _workload(
        3,
        1,
        (ValueDemand(0, 1, (0, 1, 2), 1),),
        'two-way-branch',
    )
    profile = _profile(
        batch_words=1,
        outgoing=2,
        resident_words=1,
        send_resources=2,
    )
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.optimal_epoch_count == 1
    assert result.schedule is not None
    assert len(result.schedule.batches) == 2
    assert {batch.receiver_pe for batch in result.schedule.batches} == {0, 2}
    verify_schedule(result.schedule, profile=profile)


def test_memory_and_payload_limits_produce_proven_infeasibility() -> None:
    initial_overflow = _workload(
        2,
        1,
        (
            ValueDemand(0, 0, (0, 1), 2),
            ValueDemand(1, 0, (0, 1), 2),
        ),
        'initial-overflow',
    )
    memory_profile = _profile(batch_words=4, resident_words=3)
    memory_result = synthesize_exact_schedule(
        initial_overflow,
        profile=memory_profile,
    )
    assert memory_result.status == 'infeasible'
    assert memory_result.schedule is None
    assert memory_result.expanded_state_count == 0

    oversized_payload = _workload(
        2,
        1,
        (ValueDemand(0, 0, (0, 1), 2),),
        'oversized-payload',
    )
    batch_profile = _profile(batch_words=1, resident_words=2)
    batch_result = synthesize_exact_schedule(
        oversized_payload,
        profile=batch_profile,
    )
    assert batch_result.status == 'infeasible'
    assert batch_result.explored_state_count == 1


def test_exact_result_is_a_content_addressed_replayable_summary() -> None:
    workload = _workload(
        3,
        1,
        (ValueDemand(0, 0, (0, 2), 1),),
        'certificate-line',
    )
    profile = _profile(batch_words=1, resident_words=1)
    result = synthesize_exact_schedule(workload, profile=profile)
    record = oracle_result_record(result)
    assert record['status'] == 'optimal'
    assert record['optimal_epoch_count'] == 2
    assert record['schedule_sha256'] == schedule_sha256(result.schedule)
    assert len(result.frontier_sha256) == 3
    assert len(oracle_result_sha256(result)) == 64


def test_reported_profile_bound_never_exceeds_exact_tiny_optimum() -> None:
    fixtures = (
        _workload(2, 1, (ValueDemand(0, 0, (0, 1), 1),), 'one-hop'),
        _workload(3, 1, (ValueDemand(0, 0, (0, 2), 1),), 'two-hop'),
        _workload(2, 2, (ValueDemand(0, 0, (0, 1, 2, 3), 1),), 'branch'),
    )
    profile = _profile(batch_words=1, resident_words=1)
    for workload in fixtures:
        result = synthesize_exact_schedule(workload, profile=profile)
        assert result.schedule is not None
        bounds = compute_lower_bounds(
            workload,
            schedule=result.schedule,
            profile=profile,
        )
        assert bounds.minimum_abstract_profile_epochs <= result.optimal_epoch_count


def test_search_caps_abort_without_returning_a_false_certificate() -> None:
    workload = _workload(
        2,
        2,
        (ValueDemand(0, 0, (0, 1, 2, 3), 1),),
        'limited-search',
    )
    profile = _profile(batch_words=1, resident_words=1)
    with pytest.raises(OracleSearchLimit, match='state cap'):
        synthesize_exact_schedule(workload, profile=profile, max_states=1)


def test_exact_schedule_and_certificate_are_hash_seed_independent() -> None:
    code = '''
from waferqeq_compiler import *
w = WorkloadIR(MeshSpec(2, 2), (ValueDemand(0, 0, (0, 1, 2, 3), 1),), 'seed-test')
p = AbstractProfile('seed-profile', 1, 1, 1, 1, 1, (('receiver:recv0', 1), ('sender:send0', 1)))
r = synthesize_exact_schedule(w, profile=p)
print(schedule_sha256(r.schedule), oracle_result_sha256(r))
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


def test_joint_placement_oracle_checks_every_injective_mapping() -> None:
    problem = LogicalExchangeProblem(
        mesh=MeshSpec(3, 1),
        vertex_count=3,
        demands=(LogicalValueDemand(0, 0, (0, 1, 2), 1),),
        label='three-vertex-broadcast',
    )
    profile = _profile(
        batch_words=1,
        outgoing=2,
        resident_words=1,
        send_resources=2,
    )
    result = synthesize_exact_placement_schedule(problem, profile=profile)
    assert result.status == 'optimal'
    assert result.optimal_epoch_count == 1
    assert result.evaluated_placement_count == 6
    assert result.feasible_placement_count == 6
    assert result.placement is not None and result.placement[0] == 1
    assert result.schedule is not None
    assert result.schedule.workload.demands[0].source_pe == 1
    assert result.schedule.workload.provenance == (
        ('logical_problem_sha256', logical_problem_sha256(problem)),
        (
            'placement_vertex_to_pe',
            ','.join(str(pe) for pe in result.placement),
        ),
    )
    verify_schedule(result.schedule, profile=profile)
    record = exact_placement_result_record(result)
    assert record['optimal_epoch_count'] == 1
    assert len(exact_placement_result_sha256(result)) == 64


def test_joint_placement_oracle_proves_global_infeasibility() -> None:
    problem = LogicalExchangeProblem(
        mesh=MeshSpec(3, 1),
        vertex_count=3,
        demands=(LogicalValueDemand(0, 0, (0, 2), 2),),
        label='oversized-everywhere',
    )
    result = synthesize_exact_placement_schedule(
        problem,
        profile=_profile(batch_words=1, resident_words=2),
    )
    assert result.status == 'infeasible'
    assert result.placement is None
    assert result.schedule is None
    assert result.evaluated_placement_count == 6
    assert result.feasible_placement_count == 0


def test_joint_placement_cap_aborts_without_a_global_claim() -> None:
    problem = LogicalExchangeProblem(
        mesh=MeshSpec(3, 1),
        vertex_count=3,
        demands=(LogicalValueDemand(0, 0, (0,), 1),),
        label='placement-cap',
    )
    with pytest.raises(OracleSearchLimit, match='placement count'):
        synthesize_exact_placement_schedule(
            problem,
            profile=_profile(),
            max_placements=5,
        )


def test_joint_placement_certificate_is_hash_seed_independent() -> None:
    code = '''
from waferqeq_compiler import *
p = LogicalExchangeProblem(MeshSpec(3, 1), 3, (LogicalValueDemand(0, 0, (0, 1, 2), 1),), 'seed-placement')
q = AbstractProfile('seed-profile', 1, 1, 2, 1, 1, (('receiver:recv0', 1), ('sender:send0', 2)))
r = synthesize_exact_placement_schedule(p, profile=q)
print(r.placement, schedule_sha256(r.schedule), exact_placement_result_sha256(r))
'''
    observed = []
    for seed in ('17', '2147483647'):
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


def test_nonpackable_values_pipeline_but_require_three_line_epochs() -> None:
    workload = _workload(
        3,
        1,
        (
            ValueDemand(0, 0, (0, 2), 2),
            ValueDemand(1, 0, (0, 2), 2),
        ),
        'nonpackable-pipeline',
    )
    result = synthesize_exact_schedule(
        workload,
        profile=_profile(batch_words=3, resident_words=4),
    )
    assert result.optimal_epoch_count == 3
    assert result.schedule is not None
    verify_schedule(result.schedule, profile=_profile(batch_words=3, resident_words=4))


def test_opposite_directed_links_execute_in_the_same_slot() -> None:
    workload = _workload(
        2,
        1,
        (
            ValueDemand(0, 0, (0, 1), 1),
            ValueDemand(1, 1, (0, 1), 1),
        ),
        'opposite-links',
    )
    profile = _profile(batch_words=1, resident_words=2)
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.optimal_epoch_count == 1
    assert result.schedule is not None
    assert {(batch.sender_pe, batch.receiver_pe) for batch in result.schedule.batches} == {
        (0, 1),
        (1, 0),
    }


def test_named_sender_capacity_can_be_tighter_than_headline_fanout() -> None:
    workload = _workload(
        3,
        1,
        (ValueDemand(0, 1, (0, 1, 2), 1),),
        'named-sender-bottleneck',
    )
    profile = _profile(
        batch_words=1,
        outgoing=2,
        resident_words=1,
        send_resources=1,
    )
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.optimal_epoch_count == 2


def test_persistent_memory_forces_the_only_feasible_shortest_route() -> None:
    workload = _workload(
        2,
        2,
        (
            ValueDemand(0, 0, (0, 3), 1),
            ValueDemand(1, 1, (1,), 1),
        ),
        'memory-forced-route',
    )
    profile = _profile(batch_words=1, resident_words=1)
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.optimal_epoch_count == 2
    assert result.schedule is not None
    assert result.schedule.trees[0].edges == ((0, 2), (2, 3))


def test_persistent_memory_can_prove_a_unique_path_infeasible() -> None:
    workload = _workload(
        3,
        1,
        (
            ValueDemand(0, 0, (0, 2), 1),
            ValueDemand(1, 1, (1,), 1),
        ),
        'memory-blocked-line',
    )
    result = synthesize_exact_schedule(
        workload,
        profile=_profile(batch_words=1, resident_words=1),
    )
    assert result.status == 'infeasible'


def test_exact_integer_arithmetic_above_ieee754_range() -> None:
    huge = 2**60 + 3
    workload = _workload(
        2,
        1,
        (ValueDemand(0, 0, (0, 1), huge),),
        'large-integer-payload',
    )
    profile = _profile(batch_words=huge, resident_words=huge)
    result = synthesize_exact_schedule(workload, profile=profile)
    assert result.optimal_epoch_count == 1
    assert result.schedule is not None
    report = verify_schedule(result.schedule, profile=profile)
    assert report.maximum_batch_words == huge
    assert report.maximum_resident_words_on_one_pe == huge


def test_oversized_source_local_value_needs_no_transfer() -> None:
    workload = _workload(
        1,
        1,
        (ValueDemand(0, 0, (0,), 9),),
        'oversized-local-only',
    )
    result = synthesize_exact_schedule(
        workload,
        profile=_profile(batch_words=1, resident_words=9),
    )
    assert result.status == 'optimal'
    assert result.optimal_epoch_count == 0
