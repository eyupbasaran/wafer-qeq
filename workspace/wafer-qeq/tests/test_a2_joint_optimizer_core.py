from __future__ import annotations

from dataclasses import replace
import hashlib

import pytest

import waferqeq_compiler.a2_joint_optimizer as joint
from waferqeq_compiler.a2_activation import A2ActivationError, A2Authorization
from waferqeq_compiler.a2_joint_optimizer import (
    A2DevelopmentOptimizerScope,
    A2JointDevelopmentOptions,
    A2JointOptimizationError,
    TREE_CANDIDATE_FAMILIES,
    a2_joint_result_record,
    a2_joint_result_sha256,
    certify_development_joint_result,
    encode_a2_joint_result_bytes,
    generate_development_tree_candidates,
    open_development_optimizer_scope,
    optimize_development_joint_tree_pack_epoch,
)
from waferqeq_compiler.a2_objective import evaluate_a2_objective
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
)
from waferqeq_compiler.lexicographic_fixed_tree import (
    FixedTreeExhaustiveOptions,
    solve_fixed_tree_lexicographic_exhaustive,
)
from waferqeq_compiler.verify import (
    ScheduleViolation,
    verify_multicast_trees,
    verify_schedule,
)


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _development_authorization() -> A2Authorization:
    return A2Authorization(
        cohort="development",
        protocol_sha256=_digest("a2-joint-development-protocol"),
        activation_closure_sha256=None,
    )


def _development_scope(
    schedule: ScheduleIR,
    profile: AbstractProfile,
) -> A2DevelopmentOptimizerScope:
    return open_development_optimizer_scope(
        schedule.workload,
        profile,
        _development_authorization(),
    )


def _parallel_paths_case() -> tuple[AbstractProfile, ScheduleIR]:
    profile = AbstractProfile(
        profile_id="a2-development-parallel-paths",
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=2,
        max_resident_words_per_pe=2,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("receiver:recv1", 1),
            ("sender:send0", 1),
            ("sender:send1", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(width=2, height=2),
        demands=(
            ValueDemand(
                value_id=0,
                source_pe=0,
                terminal_pes=(0, 3),
                payload_words=1,
            ),
            ValueDemand(
                value_id=1,
                source_pe=0,
                terminal_pes=(0, 3),
                payload_words=1,
            ),
        ),
        label="synthetic-development-parallel-paths",
        provenance=(("cohort", "development"),),
    )
    shared_xy = tuple(
        MulticastTree(
            value_id=value_id,
            root_pe=0,
            terminal_pes=(0, 3),
            edges=((0, 1), (1, 3)),
        )
        for value_id in range(2)
    )
    exact = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        shared_xy,
        profile,
    )
    assert exact.status == "optimal"
    assert exact.schedule is not None
    assert exact.verification is not None
    assert exact.verification.epoch_count == 3
    return profile, exact.schedule


def _packing_trap_case() -> tuple[AbstractProfile, ScheduleIR]:
    profile = AbstractProfile(
        profile_id="a2-development-packing-trap",
        slots_per_epoch=1,
        max_batch_words=2,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=3,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(width=4, height=1),
        demands=(
            ValueDemand(0, 0, (0, 2), 1),
            ValueDemand(1, 1, (1, 3), 1),
        ),
        label="synthetic-development-packing-trap",
        provenance=(("cohort", "development"),),
    )
    trees = (
        MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),
        MulticastTree(1, 1, (1, 3), ((1, 2), (2, 3))),
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 1, 2, (0, 1)),
            TransferBatch(2, 0, 2, 3, (1,)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm="synthetic-development-batch-first-trap",
    )
    assert verify_schedule(schedule, profile=profile).epoch_count == 3
    return profile, schedule


def _portfolio_case() -> tuple[AbstractProfile, ScheduleIR]:
    profile = AbstractProfile(
        profile_id="a2-development-tree-portfolio",
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
            ("sender:send1", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(width=3, height=3),
        demands=(
            ValueDemand(
                value_id=0,
                source_pe=0,
                terminal_pes=(0, 5, 7),
                payload_words=1,
            ),
        ),
        label="synthetic-development-tree-portfolio",
        provenance=(("cohort", "development"),),
    )
    tree = MulticastTree(
        value_id=0,
        root_pe=0,
        terminal_pes=(0, 5, 7),
        edges=((0, 1), (1, 4), (4, 5), (4, 7)),
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=(tree,),
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 1, 4, (0,)),
            TransferBatch(2, 0, 4, 5, (0,), "send0", "recv0"),
            TransferBatch(2, 0, 4, 7, (0,), "send1", "recv0"),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm="synthetic-development-tree-portfolio-incumbent",
    )
    verify_schedule(schedule, profile=profile)
    return profile, schedule


def _portfolio_gap_case() -> tuple[
    AbstractProfile,
    ScheduleIR,
    MulticastTree,
]:
    profile = AbstractProfile(
        profile_id="a2-development-portfolio-gap",
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(3, 3),
        demands=(ValueDemand(0, 0, (0, 8), 1),),
        label="synthetic-development-portfolio-gap",
        provenance=(("cohort", "development"),),
    )
    incumbent_tree = MulticastTree(
        0,
        0,
        (0, 8),
        ((0, 1), (1, 4), (4, 5), (5, 8)),
    )
    omitted_legal_tree = MulticastTree(
        0,
        0,
        (0, 8),
        ((0, 1), (1, 4), (4, 7), (7, 8)),
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=(incumbent_tree,),
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 1, 4, (0,)),
            TransferBatch(2, 0, 4, 5, (0,)),
            TransferBatch(3, 0, 5, 8, (0,)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm="synthetic-development-portfolio-gap-incumbent",
    )
    verify_schedule(schedule, profile=profile)
    verify_multicast_trees(workload, (omitted_legal_tree,))
    return profile, schedule, omitted_legal_tree


def _parallel_result(
    *,
    options: A2JointDevelopmentOptions | None = None,
):
    profile, initial = _parallel_paths_case()
    development_scope = _development_scope(initial, profile)
    result = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=options,
    )
    return profile, initial, development_scope, result


def _replace_trial(result, attempt_index, changed_trial):
    trials = list(result.trials)
    trials[attempt_index] = changed_trial
    return replace(result, trials=tuple(trials))


def test_tree_candidates_are_canonical_unique_and_never_identity_moves() -> None:
    profile, schedule = _portfolio_case()
    development_scope = _development_scope(schedule, profile)
    first = generate_development_tree_candidates(
        schedule,
        value_id=0,
        development_scope=development_scope,
    )
    second = generate_development_tree_candidates(
        schedule,
        value_id=0,
        development_scope=development_scope,
    )

    assert first == second
    families = tuple(item.family for item in first)
    assert len(families) >= 2
    assert families == tuple(
        family for family in TREE_CANDIDATE_FAMILIES if family in families
    )
    assert len({item.tree for item in first}) == len(first)
    assert all(item.tree != schedule.trees[0] for item in first)
    for item in first:
        verify_multicast_trees(schedule.workload, (item.tree,))


def test_candidate_portfolio_explicitly_omits_a_legal_shortest_tree() -> None:
    profile, schedule, omitted_legal_tree = _portfolio_gap_case()
    development_scope = _development_scope(schedule, profile)
    candidates = generate_development_tree_candidates(
        schedule,
        value_id=0,
        development_scope=development_scope,
    )

    assert tuple(candidate.family for candidate in candidates) == (
        "pruned-xy",
        "pruned-yx",
        "congestion-priced-terminal-attachment",
    )
    assert omitted_legal_tree not in {
        candidate.tree for candidate in candidates
    }


def test_joint_reroute_repacks_reschedules_and_uses_exact_tie_break() -> None:
    profile, initial, development_scope, first = _parallel_result()
    _other_profile, _other_initial, _other_scope, second = _parallel_result()

    assert encode_a2_joint_result_bytes(first) == (
        encode_a2_joint_result_bytes(second)
    )
    assert a2_joint_result_sha256(first) == a2_joint_result_sha256(second)
    assert first.initial_objective.occupied_epochs == 3
    assert first.final_objective.occupied_epochs == 2
    assert first.stop_reason == "candidate-portfolio-local-optimum"
    assert first.evidence_eligible is False
    assert first.scope == joint.A2_DEVELOPMENT_SCOPE
    assert first.development_scope_sha256 == development_scope.scope_sha256
    assert all(
        trial.solver_result.full_fixed_tree_a2_objective_oracle
        for trial in first.trials
    )
    assert verify_schedule(first.final_schedule, profile=profile).epoch_count == 2
    assert first.final_schedule.workload == initial.workload
    assert first.final_schedule.trees != initial.trees

    reroute_trials = tuple(
        trial for trial in first.trials if trial.iteration == 1
    )
    improving = tuple(
        trial
        for trial in reroute_trials
        if trial.objective is not None
        and trial.disposition != "duplicate-state"
        and trial.objective.selection_tuple
        < first.initial_objective.selection_tuple
    )
    assert len(improving) == 2
    assert len(
        {trial.objective.scientific_tuple for trial in improving}
    ) == 1
    accepted = next(
        trial for trial in reroute_trials if trial.disposition == "accepted"
    )
    assert accepted.objective == min(
        (trial.objective for trial in improving),
        key=lambda objective: objective.selection_tuple,
    )
    assert all(
        step.after_objective.selection_tuple
        < step.before_objective.selection_tuple
        for step in first.descent_steps
    )
    certificate = certify_development_joint_result(
        first,
        profile=profile,
        development_scope=development_scope,
    )
    assert certificate.verifier_replayed
    assert certificate.strict_descent_replayed
    assert certificate.deterministic_candidate_sequence_replayed
    assert certificate.termination_replayed
    assert certificate.all_tree_local_optimality_claimed is False
    assert certificate.global_joint_optimality_claimed is False
    assert (
        certificate.development_scope_sha256
        == development_scope.scope_sha256
    )
    assert certificate.evidence_eligible is False
    assert certificate.final_schedule_sha256 == schedule_sha256(
        first.final_schedule
    )


def test_incumbent_repack_accepts_more_batches_for_fewer_epochs() -> None:
    profile, initial = _packing_trap_case()
    development_scope = _development_scope(initial, profile)
    result = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
    )

    assert result.initial_objective.scientific_tuple[:2] == (3, 3)
    assert result.final_objective.scientific_tuple[:2] == (2, 4)
    assert len(result.descent_steps) == 1
    accepted = result.trials[
        result.descent_steps[0].accepted_attempt_index
    ]
    assert accepted.phase == "incumbent-repack"
    assert accepted.candidate_trees == initial.trees
    certify_development_joint_result(
        result,
        profile=profile,
        development_scope=development_scope,
    )


def test_identity_schedule_stops_without_a_false_descent() -> None:
    profile = AbstractProfile(
        profile_id="a2-development-local",
        slots_per_epoch=1,
        max_batch_words=4,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=4,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(1, 1),
        demands=(ValueDemand(0, 0, (0,), 1),),
        label="synthetic-development-local",
        provenance=(("cohort", "development"),),
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=(MulticastTree(0, 0, (0,), ()),),
        batches=(),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm="synthetic-development-local",
    )
    development_scope = _development_scope(schedule, profile)

    assert not generate_development_tree_candidates(
        schedule,
        value_id=0,
        development_scope=development_scope,
    )
    result = optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=development_scope,
    )
    assert result.final_schedule == schedule
    assert result.descent_steps == ()
    assert result.trials[0].disposition == "duplicate-state"
    assert result.stop_reason == "candidate-portfolio-local-optimum"
    certify_development_joint_result(
        result,
        profile=profile,
        development_scope=development_scope,
    )


def test_hard_solve_and_descent_caps_are_retained_and_certified() -> None:
    solve_options = A2JointDevelopmentOptions(
        max_descent_steps=8,
        max_candidate_solves=1,
    )
    profile, initial, development_scope, solve_capped = _parallel_result(
        options=solve_options
    )
    assert solve_capped.stop_reason == "candidate-solve-cap"
    assert solve_capped.candidate_solve_count == 1
    assert solve_capped.options == solve_options
    solve_certificate = certify_development_joint_result(
        solve_capped,
        profile=profile,
        development_scope=development_scope,
    )
    assert solve_certificate.candidate_solve_count == 1
    assert solve_certificate.candidate_solve_cap == 1

    step_options = A2JointDevelopmentOptions(
        max_descent_steps=1,
        max_candidate_solves=16,
    )
    step_capped = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=step_options,
    )
    assert step_capped.stop_reason == "descent-step-cap"
    assert len(step_capped.descent_steps) == 1
    step_certificate = certify_development_joint_result(
        step_capped,
        profile=profile,
        development_scope=development_scope,
    )
    assert step_certificate.strict_descent_step_count == 1
    assert step_certificate.strict_descent_step_cap == 1


def test_certificate_rejects_truncated_false_portfolio_local_optimum() -> None:
    profile, initial, development_scope, result = _parallel_result()
    truncated = replace(
        result,
        final_schedule=initial,
        final_objective=result.initial_objective,
        trials=(result.trials[0],),
        descent_steps=(),
        candidate_solve_count=1,
        stop_reason="candidate-portfolio-local-optimum",
    )

    with pytest.raises(
        A2JointOptimizationError,
        match="terminal candidate group",
    ):
        certify_development_joint_result(
            truncated,
            profile=profile,
            development_scope=development_scope,
        )


@pytest.mark.parametrize(
    "stop_reason",
    ("candidate-solve-cap", "descent-step-cap"),
)
def test_certificate_rejects_forged_terminal_cap_reason(
    stop_reason: str,
) -> None:
    profile, _initial, development_scope, result = _parallel_result()
    if stop_reason == "candidate-solve-cap":
        forged_options = replace(
            result.options,
            max_candidate_solves=result.candidate_solve_count,
        )
    else:
        forged_options = replace(
            result.options,
            max_descent_steps=len(result.descent_steps),
        )
    forged = replace(
        result,
        options=forged_options,
        stop_reason=stop_reason,
    )

    with pytest.raises(
        A2JointOptimizationError,
        match="terminal candidate group",
    ):
        certify_development_joint_result(
            forged,
            profile=profile,
            development_scope=development_scope,
        )


def test_certificate_reruns_solver_under_retained_exhaustive_options() -> None:
    profile, _initial, development_scope, result = _parallel_result()
    forged_exhaustive_options = replace(
        result.options.exhaustive_options,
        max_events=1,
    )
    forged = replace(
        result,
        options=replace(
            result.options,
            exhaustive_options=forged_exhaustive_options,
        ),
    )

    with pytest.raises(
        A2JointOptimizationError,
        match="independent fixed-tree replay",
    ):
        certify_development_joint_result(
            forged,
            profile=profile,
            development_scope=development_scope,
        )


@pytest.mark.parametrize(
    "provenance",
    (
        (),
        (("cohort", "validation"),),
        (("cohort", "held-out"),),
        (("cohort", "mystery"),),
        (("cohort", "development"), ("dataset", "synthetic")),
    ),
)
def test_development_scope_rejects_missing_or_conflicting_provenance(
    provenance: tuple[tuple[str, str], ...],
) -> None:
    profile, initial = _parallel_paths_case()
    changed_workload = replace(initial.workload, provenance=provenance)
    with pytest.raises(
        A2JointOptimizationError,
        match="development provenance",
    ):
        open_development_optimizer_scope(
            changed_workload,
            profile,
            _development_authorization(),
        )


def test_development_scope_is_bound_to_exact_workload_and_profile() -> None:
    profile, initial = _parallel_paths_case()
    development_scope = _development_scope(initial, profile)
    changed_schedule = replace(
        initial,
        workload=replace(
            initial.workload,
            label="changed-development-workload",
        ),
    )
    with pytest.raises(A2JointOptimizationError, match="workload digest"):
        optimize_development_joint_tree_pack_epoch(
            changed_schedule,
            profile=profile,
            development_scope=development_scope,
        )

    changed_profile = replace(
        profile,
        profile_id="changed-development-profile",
    )
    with pytest.raises(A2JointOptimizationError, match="profile digest"):
        optimize_development_joint_tree_pack_epoch(
            initial,
            profile=changed_profile,
            development_scope=development_scope,
        )


@pytest.mark.parametrize("bad_scope", ("development", object()))
def test_free_scope_labels_and_objects_fail_closed(bad_scope: object) -> None:
    profile, initial = _parallel_paths_case()
    with pytest.raises(TypeError, match="A2DevelopmentOptimizerScope"):
        optimize_development_joint_tree_pack_epoch(
            initial,
            profile=profile,
            development_scope=bad_scope,  # type: ignore[arg-type]
        )
    with pytest.raises(
        TypeError,
        match="A2DevelopmentOptimizerScope",
    ):
        generate_development_tree_candidates(
            initial,
            value_id=0,
            development_scope=bad_scope,  # type: ignore[arg-type]
        )


def test_scope_digest_mutation_and_substitution_fail_closed() -> None:
    profile, initial, development_scope, result = _parallel_result()
    tampered_scope = _development_scope(initial, profile)
    object.__setattr__(
        tampered_scope,
        "scope_sha256",
        _digest("tampered-development-scope"),
    )
    with pytest.raises(A2JointOptimizationError, match="scope digest"):
        optimize_development_joint_tree_pack_epoch(
            initial,
            profile=profile,
            development_scope=tampered_scope,
        )

    other_profile = replace(
        profile,
        profile_id="substituted-development-profile",
    )
    substituted_scope = _development_scope(initial, other_profile)
    with pytest.raises(A2JointOptimizationError, match="profile digest"):
        optimize_development_joint_tree_pack_epoch(
            initial,
            profile=profile,
            development_scope=substituted_scope,
        )

    changed_result = replace(
        result,
        development_scope_sha256=_digest("different-result-scope"),
    )
    with pytest.raises(
        A2JointOptimizationError,
        match="result development scope digest",
    ):
        certify_development_joint_result(
            changed_result,
            profile=profile,
            development_scope=development_scope,
        )


def test_verifier_failure_aborts_without_mutating_the_incumbent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile, initial = _parallel_paths_case()
    development_scope = _development_scope(initial, profile)
    before_hash = schedule_sha256(initial)
    real_evaluate = joint.evaluate_a2_objective

    def reject_reroutes(schedule, *, profile):
        if schedule.trees != initial.trees:
            raise ScheduleViolation("synthetic independent-verifier failure")
        return real_evaluate(schedule, profile=profile)

    monkeypatch.setattr(
        joint,
        "evaluate_a2_objective",
        reject_reroutes,
    )
    with pytest.raises(
        ScheduleViolation,
        match="independent-verifier failure",
    ):
        optimize_development_joint_tree_pack_epoch(
            initial,
            profile=profile,
            development_scope=development_scope,
        )

    assert schedule_sha256(initial) == before_hash
    assert evaluate_a2_objective(
        initial,
        profile=profile,
    ).objective.occupied_epochs == 3


@pytest.mark.parametrize(
    "mutation",
    [
        "before-hash",
        "after-hash",
        "before-objective",
        "after-objective",
        "trial-objective",
        "candidate-tree",
        "accepted-schedule",
        "final-objective",
    ],
)
def test_certificate_rejects_mutated_descent_custody(
    mutation: str,
) -> None:
    profile, _initial, development_scope, result = _parallel_result()
    step = result.descent_steps[0]
    accepted = result.trials[step.accepted_attempt_index]
    assert accepted.objective is not None
    assert accepted.solver_result.schedule is not None
    assert accepted.solver_result.verification is not None

    if mutation == "before-hash":
        changed_step = replace(
            step,
            before_schedule_sha256=_digest("changed-before"),
        )
        changed = replace(result, descent_steps=(changed_step,))
    elif mutation == "after-hash":
        changed_step = replace(
            step,
            after_schedule_sha256=_digest("changed-after"),
        )
        changed = replace(result, descent_steps=(changed_step,))
    elif mutation == "before-objective":
        changed_step = replace(
            step,
            before_objective=replace(
                step.before_objective,
                occupied_epochs=step.before_objective.occupied_epochs + 1,
            ),
        )
        changed = replace(result, descent_steps=(changed_step,))
    elif mutation == "after-objective":
        changed_step = replace(
            step,
            after_objective=replace(
                step.after_objective,
                launched_batches=step.after_objective.launched_batches + 1,
            ),
        )
        changed = replace(result, descent_steps=(changed_step,))
    elif mutation == "trial-objective":
        changed_trial = replace(
            accepted,
            objective=replace(
                accepted.objective,
                launched_batches=accepted.objective.launched_batches + 1,
            ),
        )
        changed = _replace_trial(
            result,
            accepted.attempt_index,
            changed_trial,
        )
    elif mutation == "candidate-tree":
        changed_trial = replace(
            accepted,
            candidate_trees=result.initial_schedule.trees,
        )
        changed = _replace_trial(
            result,
            accepted.attempt_index,
            changed_trial,
        )
    elif mutation == "accepted-schedule":
        changed_schedule = replace(
            accepted.solver_result.schedule,
            algorithm="tampered-development-schedule",
        )
        changed_verification = replace(
            accepted.solver_result.verification,
            schedule_sha256=schedule_sha256(changed_schedule),
        )
        changed_solver = replace(
            accepted.solver_result,
            schedule=changed_schedule,
            verification=changed_verification,
        )
        changed_trial = replace(
            accepted,
            solver_result=changed_solver,
        )
        changed = _replace_trial(
            result,
            accepted.attempt_index,
            changed_trial,
        )
    elif mutation == "final-objective":
        changed = replace(
            result,
            final_objective=replace(
                result.final_objective,
                launched_batches=result.final_objective.launched_batches + 1,
            ),
        )
    else:
        raise AssertionError(f"unhandled mutation {mutation}")

    with pytest.raises(A2JointOptimizationError):
        certify_development_joint_result(
            changed,
            profile=profile,
            development_scope=development_scope,
        )

@pytest.mark.parametrize(
    ("child", "attribute", "replacement", "message"),
    [
        ("trial", "phase", "forged-phase", "candidate-trial phase"),
        ("trial", "disposition", "forged-disposition", "disposition"),
        ("trial", "trees_sha256", "not-a-digest", "lowercase SHA-256"),
        ("step", "after_schedule_sha256", "not-a-digest", "lowercase SHA-256"),
    ],
)
def test_result_use_boundaries_replay_postconstruction_child_validation(
    child: str,
    attribute: str,
    replacement: str,
    message: str,
) -> None:
    profile, _initial, development_scope, result = _parallel_result()
    target = result.trials[0] if child == "trial" else result.descent_steps[0]
    object.__setattr__(target, attribute, replacement)

    with pytest.raises(A2JointOptimizationError, match=message):
        a2_joint_result_record(result)
    with pytest.raises(A2JointOptimizationError, match=message):
        certify_development_joint_result(
            result,
            profile=profile,
            development_scope=development_scope,
        )


@pytest.mark.parametrize(
    ("child", "attribute", "message"),
    [
        ("trial", "trees_sha256", "candidate tree digest"),
        ("step", "after_schedule_sha256", "descent step differs from replay"),
    ],
)
def test_certificate_rejects_well_formed_nested_digest_substitution(
    child: str,
    attribute: str,
    message: str,
) -> None:
    profile, _initial, development_scope, result = _parallel_result()
    target = result.trials[0] if child == "trial" else result.descent_steps[0]
    object.__setattr__(target, attribute, _digest(f"substituted-{child}-digest"))

    with pytest.raises(A2JointOptimizationError, match=message):
        certify_development_joint_result(
            result,
            profile=profile,
            development_scope=development_scope,
        )


def test_nested_fixed_tree_options_are_revalidated_after_construction() -> None:
    invalid_at_construction = FixedTreeExhaustiveOptions()
    object.__setattr__(invalid_at_construction, "max_events", -1)
    with pytest.raises(
        ValueError,
        match=r"exhaustive_options\.max_events must be a positive integer",
    ):
        A2JointDevelopmentOptions(
            exhaustive_options=invalid_at_construction,
        )

    profile, initial = _parallel_paths_case()
    development_scope = _development_scope(initial, profile)
    options = A2JointDevelopmentOptions()
    object.__setattr__(options.exhaustive_options, "max_events", -1)
    with pytest.raises(
        ValueError,
        match=r"exhaustive_options\.max_events must be a positive integer",
    ):
        optimize_development_joint_tree_pack_epoch(
            initial,
            profile=profile,
            development_scope=development_scope,
            options=options,
        )


def test_scope_opening_revalidates_mutated_workload_profile_and_authority() -> None:
    profile, initial = _parallel_paths_case()
    object.__setattr__(initial.workload, "label", "")
    with pytest.raises(ValueError, match="workload label must be nonempty"):
        open_development_optimizer_scope(
            initial.workload,
            profile,
            _development_authorization(),
        )

    profile, initial = _parallel_paths_case()
    object.__setattr__(profile, "max_batch_words", 0)
    with pytest.raises(
        ValueError,
        match="max_batch_words must be a positive integer",
    ):
        open_development_optimizer_scope(
            initial.workload,
            profile,
            _development_authorization(),
        )

    profile, initial = _parallel_paths_case()
    authorization = _development_authorization()
    object.__setattr__(authorization, "protocol_sha256", "not-a-digest")
    with pytest.raises(
        A2ActivationError,
        match="protocol_sha256 must be a nonzero lowercase SHA-256 digest",
    ):
        open_development_optimizer_scope(
            initial.workload,
            profile,
            authorization,
        )


def test_descent_certificate_cannot_be_constructed_without_certifier_token() -> None:
    profile, _initial, development_scope, result = _parallel_result()
    certificate = certify_development_joint_result(
        result,
        profile=profile,
        development_scope=development_scope,
    )

    with pytest.raises(
        TypeError,
        match=(
            "A2DevelopmentDescentCertificate can only be minted by "
            "certify_development_joint_result"
        ),
    ):
        joint.A2DevelopmentDescentCertificate(
            result_sha256=certificate.result_sha256,
            initial_schedule_sha256=certificate.initial_schedule_sha256,
            final_schedule_sha256=certificate.final_schedule_sha256,
            candidate_attempt_count=certificate.candidate_attempt_count,
            candidate_solve_count=certificate.candidate_solve_count,
            strict_descent_step_count=certificate.strict_descent_step_count,
            candidate_solve_cap=certificate.candidate_solve_cap,
            strict_descent_step_cap=certificate.strict_descent_step_cap,
            development_scope_sha256=certificate.development_scope_sha256,
            candidate_neighborhood_sha256=(
                certificate.candidate_neighborhood_sha256
            ),
            max_values_per_move=certificate.max_values_per_move,
        )
