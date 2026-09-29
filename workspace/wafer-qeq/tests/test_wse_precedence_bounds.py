from __future__ import annotations

from dataclasses import replace

import pytest

from waferqeq_compiler.ir import (
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
)
from waferqeq_compiler.bounds import compute_lower_bounds
from waferqeq_compiler.precedence import (
    FIXED_BATCH_PRECEDENCE_SCOPE,
    PrecedenceCertificateViolation,
    build_fixed_batch_dependency_graph,
    build_fixed_batch_precedence_certificate,
    encode_fixed_batch_precedence_certificate_bytes,
    fixed_batch_precedence_certificate_record,
    fixed_batch_precedence_certificate_sha256,
    verify_fixed_batch_precedence_certificate,
)


def _packing_coupled_schedule() -> ScheduleIR:
    workload = WorkloadIR(
        mesh=MeshSpec(4, 1),
        demands=(
            ValueDemand(0, 0, (0, 2), 1),
            ValueDemand(1, 1, (1, 3), 1),
        ),
        label='packing-couples-two-short-chains',
    )
    return ScheduleIR(
        workload=workload,
        trees=(
            MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),
            MulticastTree(1, 1, (1, 3), ((1, 2), (2, 3))),
        ),
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 1, 2, (0, 1)),
            TransferBatch(2, 0, 2, 3, (1,)),
        ),
        abstract_profile_sha256='0' * 64,
        algorithm='packing-coupled-chain-fixture',
    )


def test_packing_can_lengthen_the_fixed_batch_causal_path() -> None:
    schedule = _packing_coupled_schedule()
    tree_bounds = compute_lower_bounds(
        schedule.workload,
        trees=schedule.trees,
    )
    assert tree_bounds.fixed_tree_dilation_hops == 2

    graph = build_fixed_batch_dependency_graph(schedule)
    assert tuple(
        (
            dependency.predecessor_batch_id,
            dependency.successor_batch_id,
            dependency.witness_value_ids,
        )
        for dependency in graph.dependencies
    ) == ((0, 1, (0,)), (1, 2, (1,)))

    certificate = build_fixed_batch_precedence_certificate(schedule)
    report = verify_fixed_batch_precedence_certificate(
        schedule, certificate
    )
    assert report.scope == FIXED_BATCH_PRECEDENCE_SCOPE
    assert report.path_batch_ids == (0, 1, 2)
    assert report.path_length_batches == 3
    assert report.minimum_causal_epochs == 3
    assert tuple(
        witness.value_id for witness in certificate.path_witnesses
    ) == (0, 1)


def test_certificate_encoding_and_digest_are_deterministic() -> None:
    schedule = _packing_coupled_schedule()
    first = build_fixed_batch_precedence_certificate(schedule)
    second = build_fixed_batch_precedence_certificate(schedule)
    assert first == second
    assert (
        encode_fixed_batch_precedence_certificate_bytes(first)
        == encode_fixed_batch_precedence_certificate_bytes(second)
    )
    assert (
        fixed_batch_precedence_certificate_sha256(first)
        == fixed_batch_precedence_certificate_sha256(second)
    )
    record = fixed_batch_precedence_certificate_record(first)
    assert record['scope'] == FIXED_BATCH_PRECEDENCE_SCOPE
    assert record['path_length_batches'] == 3
    assert record['minimum_causal_epochs'] == 3


def test_replay_rejects_digest_path_and_witness_tampering() -> None:
    schedule = _packing_coupled_schedule()
    certificate = build_fixed_batch_precedence_certificate(schedule)

    with pytest.raises(
        PrecedenceCertificateViolation, match='schedule digest'
    ):
        verify_fixed_batch_precedence_certificate(
            schedule,
            replace(certificate, schedule_sha256='f' * 64),
        )

    shortened = replace(
        certificate,
        path_batch_ids=(0, 1),
        path_witnesses=certificate.path_witnesses[:1],
    )
    with pytest.raises(
        PrecedenceCertificateViolation, match='canonical longest path'
    ):
        verify_fixed_batch_precedence_certificate(schedule, shortened)

    corrupted_witness = replace(
        certificate.path_witnesses[0],
        value_id=1,
    )
    corrupted = replace(
        certificate,
        path_witnesses=(
            corrupted_witness,
            certificate.path_witnesses[1],
        ),
    )
    with pytest.raises(
        PrecedenceCertificateViolation, match='causal witnesses'
    ):
        verify_fixed_batch_precedence_certificate(schedule, corrupted)


def test_all_local_workload_has_zero_batch_precedence_bound() -> None:
    workload = WorkloadIR(
        mesh=MeshSpec(1, 1),
        demands=(ValueDemand(0, 0, (0,), 1),),
        label='all-local-no-transfer',
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=(MulticastTree(0, 0, (0,), ()),),
        batches=(),
        abstract_profile_sha256='0' * 64,
        algorithm='no-transfer',
    )
    certificate = build_fixed_batch_precedence_certificate(schedule)
    report = verify_fixed_batch_precedence_certificate(
        schedule, certificate
    )
    assert certificate.path_batch_ids == ()
    assert certificate.path_witnesses == ()
    assert report.minimum_causal_epochs == 0
