from __future__ import annotations

import hashlib
from collections.abc import Iterator

import pytest

import waferqeq_compiler.a2_joint_optimizer as joint
from waferqeq_compiler.a2_activation import A2Authorization
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
)
from waferqeq_compiler.verify import verify_schedule


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _scope(schedule: ScheduleIR, profile: AbstractProfile):
    return joint.open_development_optimizer_scope(
        schedule.workload,
        profile,
        A2Authorization(
            cohort="development",
            protocol_sha256=_digest("a2-streaming-redteam-protocol"),
            activation_closure_sha256=None,
        ),
    )


def _packing_case() -> tuple[AbstractProfile, ScheduleIR]:
    profile = AbstractProfile(
        profile_id="a2-streaming-redteam-packing",
        slots_per_epoch=1,
        max_batch_words=2,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=4,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(3, 2),
        demands=(
            ValueDemand(0, 0, (0, 4), 1),
            ValueDemand(1, 0, (0, 5), 1),
        ),
        label="synthetic-development-streaming-redteam",
        provenance=(("cohort", "development"),),
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=(
            MulticastTree(0, 0, (0, 4), ((0, 1), (1, 4))),
            MulticastTree(
                1,
                0,
                (0, 5),
                ((0, 1), (1, 2), (2, 5)),
            ),
        ),
        batches=(
            TransferBatch(0, 0, 0, 1, (0, 1)),
            TransferBatch(1, 0, 1, 2, (1,)),
            TransferBatch(2, 0, 1, 4, (0,)),
            TransferBatch(2, 0, 2, 5, (1,)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm="synthetic-development-streaming-redteam",
    )
    verify_schedule(schedule, profile=profile)
    return profile, schedule


def _high_value_case(
    value_count: int = 100,
) -> tuple[AbstractProfile, ScheduleIR]:
    profile = AbstractProfile(
        profile_id="a2-streaming-redteam-high-value",
        slots_per_epoch=1,
        max_batch_words=value_count,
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
        label="synthetic-development-streaming-high-value",
        provenance=(("cohort", "development"),),
    )
    return profile, ScheduleIR(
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
        algorithm="synthetic-development-streaming-high-value",
    )


class _TrackedCandidates:
    def __init__(
        self,
        candidates: tuple[joint.A2TreeCandidate, ...],
        *,
        inactive_iteration_count: list[int],
    ) -> None:
        self._candidates = candidates
        self._inactive_iteration_count = inactive_iteration_count

    def __bool__(self) -> bool:
        return bool(self._candidates)

    def __iter__(self) -> Iterator[joint.A2TreeCandidate]:
        if not self._candidates:
            self._inactive_iteration_count[0] += 1
            raise AssertionError("inactive value entered a Cartesian loop")
        yield from self._candidates


@pytest.mark.parametrize(
    ("candidate_helper_name", "identity_helper_name"),
    [
        (
            "generate_development_tree_candidates",
            "_enumerate_reroute_trial_identities",
        ),
        (
            "_reconstruct_development_tree_candidates",
            "_reconstruct_reroute_trial_identities",
        ),
    ],
)
def test_identity_streams_skip_inactive_values_before_pair_products(
    monkeypatch: pytest.MonkeyPatch,
    candidate_helper_name: str,
    identity_helper_name: str,
) -> None:
    profile, schedule = _high_value_case()
    development_scope = _scope(schedule, profile)
    candidate_calls: list[int] = []
    inactive_iteration_count = [0]
    verification_count = [0]

    def candidates(
        _schedule,
        *,
        value_id,
        development_scope: object,
    ):
        del development_scope
        candidate_calls.append(value_id)
        if value_id not in {0, 99}:
            return _TrackedCandidates(
                (),
                inactive_iteration_count=inactive_iteration_count,
            )
        return _TrackedCandidates(
            (
                joint.A2TreeCandidate(
                    family="pruned-yx",
                    tree=MulticastTree(
                        value_id,
                        0,
                        (0, 3),
                        ((0, 2), (2, 3)),
                    ),
                ),
            ),
            inactive_iteration_count=inactive_iteration_count,
        )

    def count_verification(_workload, _trees) -> None:
        verification_count[0] += 1

    monkeypatch.setattr(joint, candidate_helper_name, candidates)
    monkeypatch.setattr(joint, "verify_multicast_trees", count_verification)
    identities = getattr(joint, identity_helper_name)(
        schedule,
        development_scope=development_scope,
        max_values_per_move=2,
    )

    first = next(identities)
    assert first.phase == "one-value-reroute"
    assert first.value_id == 0
    assert candidate_calls == list(range(100))
    assert inactive_iteration_count == [0]
    assert verification_count == [1]


def test_certificate_does_not_share_production_candidate_generator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile, schedule = _packing_case()
    development_scope = _scope(schedule, profile)
    monkeypatch.setattr(
        joint,
        "generate_development_tree_candidates",
        lambda *_args, **_kwargs: (),
    )
    result = joint.optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=development_scope,
        options=joint.A2JointDevelopmentOptions(max_values_per_move=2),
    )
    assert result.stop_reason == "candidate-portfolio-local-optimum"
    assert len(result.trials) == 1

    with pytest.raises(
        joint.A2JointOptimizationError,
        match="terminal candidate group is missing",
    ):
        joint.certify_development_joint_result(
            result,
            profile=profile,
            development_scope=development_scope,
        )


def test_certificate_does_not_share_production_identity_enumerator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile, schedule = _packing_case()
    development_scope = _scope(schedule, profile)
    production = joint._enumerate_reroute_trial_identities

    def reversed_identities(*args, **kwargs):
        return iter(reversed(tuple(production(*args, **kwargs))))

    monkeypatch.setattr(
        joint,
        "_enumerate_reroute_trial_identities",
        reversed_identities,
    )
    result = joint.optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=development_scope,
        options=joint.A2JointDevelopmentOptions(max_values_per_move=2),
    )

    with pytest.raises(
        joint.A2JointOptimizationError,
        match="deterministic generated portfolio prefix",
    ):
        joint.certify_development_joint_result(
            result,
            profile=profile,
            development_scope=development_scope,
        )
