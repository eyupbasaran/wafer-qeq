from __future__ import annotations

from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys

import pytest

import waferqeq_compiler.scalable_v2 as scalable_v2_module
from waferqeq_compiler.frontier_v2 import ADMISSION_POLICIES
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from waferqeq_compiler.precedence import (
    fixed_batch_precedence_certificate_sha256,
    verify_fixed_batch_precedence_certificate,
)
from waferqeq_compiler.scalable_v2 import (
    A11_SELECTION_OBJECTIVE,
    A11_SELECTION_SCOPE,
    A11SearchConfig,
    DEFAULT_A11_SECONDARY_SLACK_HORIZONS,
    a11_search_configuration_record,
    compile_fixed_trees_a11,
)
from waferqeq_compiler.search_audit import fixed_tree_set_sha256
from waferqeq_compiler.verify import verify_schedule


REPO = Path(__file__).resolve().parents[1]


def _profile(
    label: str,
    *,
    slots: int = 1,
    batch_words: int = 1,
    outgoing: int = 1,
    incoming: int = 1,
) -> AbstractProfile:
    return AbstractProfile(
        profile_id=f'scalable-v2:{label}',
        slots_per_epoch=slots,
        max_batch_words=batch_words,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=1000,
        resource_capacities=(
            ('receiver:recv0', incoming),
            ('sender:send0', outgoing),
        ),
    )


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
        WorkloadIR(MeshSpec(3, 2), demands, 'scalable-v2-edge-gap'),
        trees,
        _profile('edge-gap'),
    )


def _packing_gap_fixture() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
]:
    payloads = (6, 5, 3, 2, 2, 2)
    workload = WorkloadIR(
        MeshSpec(2, 1),
        tuple(
            ValueDemand(value_id, 0, (0, 1), payload)
            for value_id, payload in enumerate(payloads)
        ),
        'scalable-v2-packing-gap',
    )
    trees = tuple(
        MulticastTree(value_id, 0, (0, 1), ((0, 1),))
        for value_id in range(len(payloads))
    )
    return workload, trees, _profile('packing-gap', batch_words=10)


def _cross_horizon_secondary_gap_fixture() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
]:
    demands = (
        (3, (0, 1, 2, 3, 5, 7), 4),
        (7, (7,), 1),
        (2, (2,), 5),
        (3, (0, 1, 2, 3, 6, 7), 5),
        (5, (0, 1, 2, 3, 4, 5, 6, 7), 2),
        (1, (0, 1, 2, 3, 4, 5, 6, 7), 5),
    )
    edges = (
        ((1, 0), (2, 1), (3, 2), (3, 7), (5, 4), (6, 5), (7, 6)),
        ((0, 4), (1, 0), (5, 1), (6, 2), (6, 5), (7, 3), (7, 6)),
        ((0, 4), (1, 0), (1, 5), (2, 1), (2, 3), (2, 6), (3, 7)),
        ((0, 4), (1, 0), (1, 5), (2, 1), (3, 2), (3, 7), (5, 6)),
        ((1, 0), (1, 2), (2, 3), (5, 1), (5, 4), (5, 6), (6, 7)),
        ((0, 4), (1, 0), (1, 2), (1, 5), (2, 3), (5, 6), (6, 7)),
    )
    workload = WorkloadIR(
        MeshSpec(4, 2),
        tuple(
            ValueDemand(value_id, root, terminals, payload)
            for value_id, (root, terminals, payload) in enumerate(demands)
        ),
        'cross-horizon-secondary-gap',
    )
    trees = tuple(
        MulticastTree(value_id, root, terminals, edges[value_id])
        for value_id, (root, terminals, _) in enumerate(demands)
    )
    profile = AbstractProfile(
        profile_id='cross-horizon-secondary-gap',
        slots_per_epoch=2,
        max_batch_words=10,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=10**9,
        resource_capacities=(('receiver:r', 1), ('sender:s', 2)),
    )
    return workload, trees, profile


def test_portfolio_closes_edge_gap_and_selects_by_frozen_objective() -> None:
    workload, trees, profile = _edge_gap_fixture()
    result = compile_fixed_trees_a11(workload, trees, profile)

    assert result.status == 'feasible'
    assert result.schedule is not None
    assert result.verification is not None
    verify_schedule(result.schedule, profile=profile)
    assert result.verification.epoch_count == 3
    assert result.verification.batch_count == 10
    assert result.matched_epoch_lower_bound is True
    assert result.stop_reason == 'bounded-secondary-window-completed'
    assert result.first_feasible_requested_horizon == 3
    assert result.secondary_horizon_target == 7
    assert result.last_evaluated_requested_horizon == 7
    assert result.selected_requested_horizon == 3
    assert tuple(
        attempt.requested_horizon for attempt in result.attempts
    ) == tuple(
        horizon
        for horizon in range(3, 8)
        for _ in ADMISSION_POLICIES
    )
    assert tuple(
        attempt.admission_policy for attempt in result.attempts
    ) == ADMISSION_POLICIES * 5
    assert result.claim_boundary.bounded_evaluated_portfolio_selection_optimality_claimed
    assert result.claim_boundary.general_schedule_optimality_claimed is False
    assert result.selection_scope == A11_SELECTION_SCOPE
    assert result.selection_objective == A11_SELECTION_OBJECTIVE
    assert result.secondary_slack_horizons == (
        DEFAULT_A11_SECONDARY_SLACK_HORIZONS
    )
    feasible = tuple(
        attempt for attempt in result.attempts if attempt.status == 'feasible'
    )
    expected = min(
        feasible,
        key=lambda attempt: (
            attempt.epoch_count,
            attempt.batch_count,
            attempt.used_step_count,
            attempt.requested_horizon,
            attempt.schedule_sha256,
            attempt.admission_policy,
        ),
    )
    assert result.selected_admission_policy == expected.admission_policy
    assert schedule_sha256(result.schedule) == expected.schedule_sha256


def test_portfolio_closes_packing_gap_and_attaches_both_bounds() -> None:
    workload, trees, profile = _packing_gap_fixture()
    result = compile_fixed_trees_a11(workload, trees, profile)

    assert result.schedule is not None
    assert result.verification is not None
    assert result.precedence_certificate is not None
    assert result.precedence_report is not None
    verify_schedule(result.schedule, profile=profile)
    replayed = verify_fixed_batch_precedence_certificate(
        result.schedule,
        result.precedence_certificate,
    )
    assert replayed == result.precedence_report
    assert result.verification.epoch_count == 2
    assert result.verification.batch_count == 2
    assert result.lower_bounds.minimum_abstract_profile_epochs == 2
    assert result.batch_lower_bounds.strongest_batch_count_lower_bound == 2
    assert result.batch_lower_bounds.claim_boundary.batch_count_optimality_claimed is False
    assert result.claim_boundary.batch_count_optimality_claimed is False


def test_result_replays_canonical_empty_precedence_certificate() -> None:
    workload = WorkloadIR(
        MeshSpec(1, 1),
        (ValueDemand(0, 0, (0,), 17),),
        'scalable-v2-empty-precedence-replay',
    )
    trees = (MulticastTree(0, 0, (0,), ()),)
    result = compile_fixed_trees_a11(
        workload,
        trees,
        _profile('empty-precedence-replay'),
        config=A11SearchConfig(secondary_slack_horizons=0),
    )

    assert result.status == 'feasible'
    assert result.verification is not None
    assert result.precedence_certificate is not None
    assert result.precedence_report is not None
    assert result.verification.epoch_count == 0
    assert result.verification.batch_count == 0
    assert result.precedence_certificate.path_batch_ids == ()
    assert result.precedence_report.path_batch_ids == ()
    assert result.precedence_report.minimum_causal_epochs == 0


def test_secondary_slack_closes_seed903781_case88_regression() -> None:
    workload, trees, profile = _cross_horizon_secondary_gap_fixture()
    assert workload_sha256(workload) == (
        '1d228a405b5b4a2031abc3742e7c243cb87d3032f675bf91cc56073342715fab'
    )
    assert abstract_profile_sha256(profile) == (
        'fa2a9d59223f79cb45f2e89947a8956affe65de5a022814acde025351c0a0ebd'
    )
    assert fixed_tree_set_sha256(workload, trees) == (
        '73007788544655a5ea7d17e24fd2ac2507cea4d9766f024af888b11576c7e7ba'
    )

    result = compile_fixed_trees_a11(workload, trees, profile)

    assert result.status == 'feasible'
    assert result.schedule is not None
    assert result.verification is not None
    verify_schedule(result.schedule, profile=profile)
    assert result.lower_bounds.minimum_abstract_profile_epochs == 5
    assert result.first_feasible_requested_horizon == 5
    assert result.secondary_horizon_target == 9
    assert result.last_evaluated_requested_horizon == 9
    assert result.secondary_horizon_window_status == 'completed'
    assert result.stop_reason == 'bounded-secondary-window-completed'
    assert len(result.attempts) == 5 * len(ADMISSION_POLICIES)
    horizon_five = tuple(
        attempt for attempt in result.attempts
        if attempt.requested_horizon == 5
    )
    horizon_six = tuple(
        attempt for attempt in result.attempts
        if attempt.requested_horizon == 6
    )
    assert {attempt.batch_count for attempt in horizon_five} == {30}
    assert {attempt.batch_count for attempt in horizon_six} == {29}
    assert result.verification.epoch_count == 5
    assert result.verification.batch_count == 29
    assert result.verification.used_step_count == 8
    assert result.selected_requested_horizon == 6
    assert result.selected_admission_policy == ADMISSION_POLICIES[0]
    assert schedule_sha256(result.schedule) == (
        '245fbe3a63ee63ea6976f00b3f9bc6749b4d89bffe2b71aad1f51559ad66f37f'
    )


def test_secondary_window_reports_configured_cap_truncation() -> None:
    workload, trees, profile = _edge_gap_fixture()
    result = compile_fixed_trees_a11(
        workload,
        trees,
        profile,
        config=A11SearchConfig(
            max_horizon_expansions=0,
            secondary_slack_horizons=4,
        ),
    )

    assert result.status == 'feasible'
    assert result.search_horizon_cap == 3
    assert result.search_horizon_cap_reason == (
        'configured-max-horizon-expansions'
    )
    assert result.first_feasible_requested_horizon == 3
    assert result.secondary_horizon_target == 7
    assert result.last_evaluated_requested_horizon == 3
    assert result.secondary_horizon_window_status == (
        'truncated-by-configured-horizon-cap'
    )
    assert result.stop_reason == (
        'bounded-secondary-window-truncated-by-configured-cap'
    )
    assert len(result.attempts) == len(ADMISSION_POLICIES)


@pytest.mark.parametrize('bad_slack', (-1, True, 1.5))
def test_secondary_slack_rejects_invalid_values(bad_slack: object) -> None:
    with pytest.raises(ValueError, match='secondary_slack_horizons'):
        A11SearchConfig(secondary_slack_horizons=bad_slack)  # type: ignore[arg-type]


def test_result_fails_closed_on_bound_binding_or_selection_mutation() -> None:
    workload, trees, profile = _packing_gap_fixture()
    result = compile_fixed_trees_a11(workload, trees, profile)

    bad_profile_bounds = replace(
        result.batch_lower_bounds,
        abstract_profile_sha256='0' * 64,
    )
    with pytest.raises(ValueError, match='different profile'):
        replace(result, batch_lower_bounds=bad_profile_bounds)

    bad_tree_bounds = replace(
        result.batch_lower_bounds,
        fixed_tree_set_sha256='0' * 64,
    )
    with pytest.raises(ValueError, match='different fixed trees'):
        replace(result, batch_lower_bounds=bad_tree_bounds)

    bad_epoch_workload_bounds = replace(
        result.lower_bounds,
        workload_sha256='0' * 64,
    )
    with pytest.raises(ValueError, match='epoch bounds.*different workload'):
        replace(result, lower_bounds=bad_epoch_workload_bounds)

    bad_epoch_profile_bounds = replace(
        result.lower_bounds,
        abstract_profile_sha256='0' * 64,
    )
    with pytest.raises(ValueError, match='epoch bounds.*different profile'):
        replace(result, lower_bounds=bad_epoch_profile_bounds)

    bad_epoch_tree_bounds = replace(
        result.lower_bounds,
        fixed_tree_set_sha256='0' * 64,
    )
    with pytest.raises(ValueError, match='epoch bounds.*different fixed trees'):
        replace(result, lower_bounds=bad_epoch_tree_bounds)

    assert result.selected_requested_horizon is not None
    with pytest.raises(ValueError, match='bounded-portfolio minimum'):
        replace(
            result,
            selected_requested_horizon=result.selected_requested_horizon + 1,
        )


def test_result_fails_closed_on_verification_or_precedence_transplant() -> None:
    workload, trees, profile = _packing_gap_fixture()
    result = compile_fixed_trees_a11(workload, trees, profile)
    assert result.verification is not None
    assert result.precedence_certificate is not None
    assert result.precedence_report is not None

    bad_verification = replace(
        result.verification,
        schedule_sha256='0' * 64,
    )
    with pytest.raises(ValueError, match='verification.*different.*schedule'):
        replace(result, verification=bad_verification)

    other_workload, other_trees, other_profile = _edge_gap_fixture()
    other = compile_fixed_trees_a11(
        other_workload,
        other_trees,
        other_profile,
    )
    assert other.precedence_certificate is not None
    assert other.precedence_report is not None

    with pytest.raises(ValueError, match='certificate.*different schedule'):
        replace(
            result,
            precedence_certificate=other.precedence_certificate,
            precedence_report=other.precedence_report,
        )
    with pytest.raises(ValueError, match='certificate.*different schedule'):
        replace(
            result,
            precedence_certificate=other.precedence_certificate,
        )
    with pytest.raises(ValueError, match='report.*different schedule'):
        replace(result, precedence_report=other.precedence_report)

    wrong_certificate_digest = replace(
        result.precedence_report,
        certificate_sha256='0' * 64,
    )
    with pytest.raises(ValueError, match='different certificate'):
        replace(result, precedence_report=wrong_certificate_digest)

    wrong_path_length = replace(
        result.precedence_report,
        path_length_batches=(
            result.precedence_report.path_length_batches + 1
        ),
    )
    with pytest.raises(ValueError, match='differs from its certificate'):
        replace(result, precedence_report=wrong_path_length)

    assert result.precedence_certificate.path_batch_ids == (0,)
    coherent_forged_certificate = replace(
        result.precedence_certificate,
        path_batch_ids=(1,),
        path_witnesses=(),
    )
    coherent_forged_report = replace(
        result.precedence_report,
        certificate_sha256=fixed_batch_precedence_certificate_sha256(
            coherent_forged_certificate
        ),
        path_batch_ids=coherent_forged_certificate.path_batch_ids,
        path_length_batches=(
            coherent_forged_certificate.path_length_batches
        ),
        minimum_causal_epochs=(
            coherent_forged_certificate.minimum_causal_epochs
        ),
    )
    with pytest.raises(ValueError, match='fails independent replay'):
        replace(
            result,
            precedence_certificate=coherent_forged_certificate,
            precedence_report=coherent_forged_report,
        )


def test_bounded_portfolio_exhaustion_is_not_an_infeasibility_result() -> None:
    payloads = (2, 4, 4, 8, 6, 3, 3)
    workload = WorkloadIR(
        MeshSpec(2, 1),
        tuple(
            ValueDemand(value_id, 0, (0, 1), payload)
            for value_id, payload in enumerate(payloads)
        ),
        'scalable-v2-packing-nonproof',
    )
    trees = tuple(
        MulticastTree(value_id, 0, (0, 1), ((0, 1),))
        for value_id in range(len(payloads))
    )
    result = compile_fixed_trees_a11(
        workload,
        trees,
        _profile('packing-nonproof', slots=3, batch_words=10),
        config=A11SearchConfig(max_horizon_expansions=0),
    )

    assert result.status == 'no-incumbent'
    assert result.schedule is None
    assert result.stop_reason == 'bounded-portfolio-exhausted'
    assert result.claim_boundary.heuristic_failure_proves_infeasibility is False
    assert result.secondary_horizon_window_status == (
        'not-opened-no-feasible-attempt'
    )
    assert result.secondary_horizon_target is None
    assert result.last_evaluated_requested_horizon == (
        result.search_horizon_cap
    )
    assert len(result.attempts) == len(ADMISSION_POLICIES)
    assert all(attempt.status == 'failed' for attempt in result.attempts)

    binding_mutations = (
        ('workload_sha256', '0' * 64, 'different workload'),
        ('abstract_profile_id', 'transplanted-profile', 'different profile ID'),
        ('abstract_profile_sha256', '1' * 64, 'different profile'),
        ('fixed_tree_set_sha256', '2' * 64, 'different fixed trees'),
    )
    for field, transplanted_value, message in binding_mutations:
        with pytest.raises(ValueError, match=message):
            replace(
                result,
                lower_bounds=replace(
                    result.lower_bounds,
                    **{field: transplanted_value},
                ),
            )
        with pytest.raises(ValueError, match=message):
            replace(
                result,
                batch_lower_bounds=replace(
                    result.batch_lower_bounds,
                    **{field: transplanted_value},
                ),
            )


def test_search_configuration_record_freezes_every_deterministic_cap() -> None:
    config = A11SearchConfig(
        max_horizon_expansions=7,
        secondary_slack_horizons=3,
    )
    record = a11_search_configuration_record(config)

    assert record['algorithm_id'] == config.algorithm_id
    assert record['selection_objective'] == A11_SELECTION_OBJECTIVE
    assert record['selection_scope'] == A11_SELECTION_SCOPE
    assert record['max_horizon_expansions'] == 7
    assert record['secondary_slack_horizons'] == 3
    assert tuple(record['admission_policies']) == ADMISSION_POLICIES
    assert record['horizon_policy'] == (
        'epoch-lower-bound-upward-to-first-feasible-then-secondary-'
        'slack-within-total-configured-and-ir-cap-v2'
    )
    assert record['schedule_digest_tie_break_preceded_by_requested_horizon']
    assert record['selection_optimality_scope'] == (
        'evaluated-bounded-verified-candidates-only'
    )
    assert record['failed_attempt_is_infeasibility_proof'] is False
    assert record['milp_used'] is False


def test_lower_bound_contradiction_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workload, trees, profile = _packing_gap_fixture()
    original = scalable_v2_module.compute_lower_bounds

    def inconsistent(*args, **kwargs):
        report = original(*args, **kwargs)
        return replace(report, minimum_abstract_profile_epochs=3)

    monkeypatch.setattr(scalable_v2_module, 'compute_lower_bounds', inconsistent)
    with pytest.raises(
        AssertionError,
        match='verified A1.1 schedule is below',
    ):
        compile_fixed_trees_a11(
            workload,
            trees,
            profile,
            config=A11SearchConfig(max_horizon_expansions=0),
        )


def test_portfolio_result_is_hash_seed_independent() -> None:
    code = '''
from waferqeq_compiler.ir import AbstractProfile, MeshSpec, MulticastTree, ValueDemand, WorkloadIR, schedule_sha256
from waferqeq_compiler.scalable_v2 import compile_fixed_trees_a11
w = WorkloadIR(MeshSpec(2, 1), tuple(ValueDemand(i, 0, (0, 1), p) for i, p in enumerate((6, 5, 3, 2, 2, 2))), 'seed-scalable-v2')
t = tuple(MulticastTree(i, 0, (0, 1), ((0, 1),)) for i in range(6))
p = AbstractProfile('seed-scalable-v2', 1, 10, 1, 1, 1000, (('receiver:recv0', 1), ('sender:send0', 1)))
r = compile_fixed_trees_a11(w, t, p)
print(schedule_sha256(r.schedule), r.selected_admission_policy, r.attempts)
'''
    observed = []
    for seed in ('0', '1', '982451653'):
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

    assert len(set(observed)) == 1
