from __future__ import annotations

from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys

import pytest

import waferqeq_compiler.a2_joint_optimizer as joint
from test_a2_two_value_neighborhood import (
    _packing_synergy_case,
    _pair_result,
    _scope,
)
from waferqeq_compiler.a2_joint_optimizer import (
    A2JointDevelopmentOptions,
    A2JointOptimizationError,
    certify_development_joint_result,
    optimize_development_joint_tree_pack_epoch,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
)


def test_certifier_reconstructs_pair_portfolio_independently_from_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile, initial = _packing_synergy_case()
    development_scope = _scope(initial, profile)
    production_enumerator = joint._enumerate_reroute_trial_identities

    def omit_pair_identities(
        schedule: ScheduleIR,
        *,
        development_scope,
        max_values_per_move: int,
    ):
        return (
            identity
            for identity in production_enumerator(
                schedule,
                development_scope=development_scope,
                max_values_per_move=max_values_per_move,
            )
            if identity.phase != "two-value-reroute"
        )

    monkeypatch.setattr(
        joint,
        "_enumerate_reroute_trial_identities",
        omit_pair_identities,
    )
    truncated = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=A2JointDevelopmentOptions(max_values_per_move=2),
    )
    assert truncated.stop_reason == "candidate-portfolio-local-optimum"
    assert all(
        trial.phase != "two-value-reroute" for trial in truncated.trials
    )

    monkeypatch.setattr(
        joint,
        "_enumerate_reroute_trial_identities",
        production_enumerator,
    )
    with pytest.raises(
        A2JointOptimizationError,
        match="unexplained prefix",
    ):
        certify_development_joint_result(
            truncated,
            profile=profile,
            development_scope=development_scope,
        )


def test_certifier_does_not_share_production_candidate_generator_authority(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile, initial = _packing_synergy_case()
    development_scope = _scope(initial, profile)
    monkeypatch.setattr(
        joint,
        "generate_development_tree_candidates",
        lambda *args, **kwargs: (),
    )

    omitted = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=A2JointDevelopmentOptions(max_values_per_move=2),
    )
    assert omitted.stop_reason == "candidate-portfolio-local-optimum"
    assert tuple(trial.phase for trial in omitted.trials) == (
        "incumbent-repack",
    )

    with pytest.raises(
        A2JointOptimizationError,
        match="terminal candidate group is missing",
    ):
        certify_development_joint_result(
            omitted,
            profile=profile,
            development_scope=development_scope,
        )


def test_one_value_result_cannot_be_relabelled_as_complete_pair_neighborhood(
) -> None:
    profile, initial = _packing_synergy_case()
    development_scope = _scope(initial, profile)
    one_value = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=A2JointDevelopmentOptions(max_values_per_move=1),
    )
    relabelled = replace(
        one_value,
        options=replace(one_value.options, max_values_per_move=2),
    )

    with pytest.raises(
        A2JointOptimizationError,
        match="unexplained prefix",
    ):
        certify_development_joint_result(
            relabelled,
            profile=profile,
            development_scope=development_scope,
        )


def test_exact_solve_cap_pair_prefix_is_certifiable_but_not_local_optimum(
) -> None:
    profile, initial = _packing_synergy_case()
    development_scope = _scope(initial, profile)
    capped = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=A2JointDevelopmentOptions(
            max_candidate_solves=3,
            max_values_per_move=2,
        ),
    )

    assert capped.stop_reason == "candidate-solve-cap"
    assert capped.candidate_solve_count == 3
    assert tuple(trial.phase for trial in capped.trials) == (
        "incumbent-repack",
        "one-value-reroute",
        "one-value-reroute",
    )
    certify_development_joint_result(
        capped,
        profile=profile,
        development_scope=development_scope,
    )

    forged_local_optimum = replace(
        capped,
        stop_reason="candidate-portfolio-local-optimum",
    )
    with pytest.raises(
        A2JointOptimizationError,
        match="unexplained prefix",
    ):
        certify_development_joint_result(
            forged_local_optimum,
            profile=profile,
            development_scope=development_scope,
        )


def test_pair_member_reversal_and_all_pair_claims_fail_closed() -> None:
    profile, _initial, development_scope, result = _pair_result()
    pair_trial = next(
        trial
        for trial in result.trials
        if trial.phase == "two-value-reroute"
    )
    assert pair_trial.secondary_value_id is not None

    with pytest.raises(
        A2JointOptimizationError,
        match="canonical candidate identity",
    ):
        replace(
            pair_trial,
            value_id=pair_trial.secondary_value_id,
            secondary_value_id=pair_trial.value_id,
        )
    with pytest.raises(
        A2JointOptimizationError,
        match="cannot claim all-pair locality",
    ):
        replace(result, all_pair_local_optimality_claimed=True)

    certificate = certify_development_joint_result(
        result,
        profile=profile,
        development_scope=development_scope,
    )
    with pytest.raises(
        A2JointOptimizationError,
        match="fixed candidate portfolio",
    ):
        replace(certificate, all_pair_local_optimality_claimed=True)


def _many_value_schedule(
    value_count: int = 64,
) -> tuple[AbstractProfile, ScheduleIR]:
    profile = AbstractProfile(
        profile_id="a2-redteam-many-values",
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=value_count,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(2, 2),
        demands=tuple(
            ValueDemand(value_id, 0, (0, 3), 1)
            for value_id in range(value_count)
        ),
        label="synthetic-development-many-value-lazy-pairs",
        provenance=(("cohort", "development"),),
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=tuple(
            MulticastTree(
                value_id,
                0,
                (0, 3),
                ((0, 1), (1, 3)),
            )
            for value_id in range(value_count)
        ),
        batches=(),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm="synthetic-development-lazy-pair-enumeration",
    )
    return profile, schedule


@pytest.mark.parametrize(
    ("stream_name", "candidate_builder_name"),
    (
        (
            "_enumerate_reroute_trial_identities",
            "generate_development_tree_candidates",
        ),
        (
            "_reconstruct_reroute_trial_identities",
            "_reconstruct_development_tree_candidates",
        ),
    ),
)
def test_pair_cartesian_identities_are_verified_lazily(
    monkeypatch: pytest.MonkeyPatch,
    stream_name: str,
    candidate_builder_name: str,
) -> None:
    profile, schedule = _many_value_schedule()
    development_scope = _scope(schedule, profile)

    def one_candidate(
        _schedule: ScheduleIR,
        *,
        value_id: int,
        development_scope,
    ):
        assert development_scope is not None
        return (
            joint.A2TreeCandidate(
                family="pruned-yx",
                tree=MulticastTree(
                    value_id,
                    0,
                    (0, 3),
                    ((0, 2), (2, 3)),
                ),
            ),
        )

    verification_count = 0

    def count_verification(_workload: WorkloadIR, _trees) -> None:
        nonlocal verification_count
        verification_count += 1

    monkeypatch.setattr(joint, candidate_builder_name, one_candidate)
    monkeypatch.setattr(
        joint,
        "verify_multicast_trees",
        count_verification,
    )

    identity_stream = getattr(joint, stream_name)(
        schedule,
        development_scope=development_scope,
        max_values_per_move=2,
    )
    first = next(iter(identity_stream))

    assert first.phase == "one-value-reroute"
    assert first.value_id == 0
    assert verification_count == 1


def test_pair_result_digest_is_pythonhashseed_independent() -> None:
    repository = Path(__file__).resolve().parents[1]
    script = """
from test_a2_two_value_neighborhood import _packing_synergy_case, _scope
from waferqeq_compiler.a2_joint_optimizer import (
    A2JointDevelopmentOptions,
    a2_joint_result_sha256,
    certify_development_joint_result,
    optimize_development_joint_tree_pack_epoch,
)

profile, initial = _packing_synergy_case()
development_scope = _scope(initial, profile)
result = optimize_development_joint_tree_pack_epoch(
    initial,
    profile=profile,
    development_scope=development_scope,
    options=A2JointDevelopmentOptions(max_values_per_move=2),
)
certificate = certify_development_joint_result(
    result,
    profile=profile,
    development_scope=development_scope,
)
print(a2_joint_result_sha256(result))
print(certificate.result_sha256)
"""
    observed: list[str] = []
    for seed in ("0", "982451653"):
        environment = os.environ.copy()
        environment["PYTHONHASHSEED"] = seed
        existing = environment.get("PYTHONPATH")
        local_paths = os.pathsep.join(
            (str(repository / "src"), str(repository / "tests"))
        )
        environment["PYTHONPATH"] = (
            local_paths
            if not existing
            else local_paths + os.pathsep + existing
        )
        observed.append(
            subprocess.check_output(
                [sys.executable, "-c", script],
                cwd=repository,
                env=environment,
                text=True,
            ).strip()
        )

    assert observed[0] == observed[1]
