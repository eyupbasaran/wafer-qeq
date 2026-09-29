"""Tests for the explicit synthetic-only structural device support bundle."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, replace

import pytest

from tools.experiment017_synthetic_device_support import (
    DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS,
    DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE,
    DevelopmentSyntheticDeviceSupport,
    build_development_synthetic_device_support,
)
from waferqeq_compiler.device_ir import (
    DEVICE_NONCLAIMS,
    TEST_RECEIPT_KIND,
    NamedDigest,
)
from waferqeq_compiler.device_lower import lower_schedule_structure
from waferqeq_compiler.device_verify import (
    DeviceScheduleViolation,
    verify_device_schedule,
)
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


def _fixture() -> tuple[ScheduleIR, AbstractProfile]:
    abstract = AbstractProfile(
        profile_id="development-synthetic-device-test",
        slots_per_epoch=1,
        max_batch_words=4,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=8,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(width=3, height=1),
        demands=(ValueDemand(0, 0, (0, 2), 2),),
        label="development-synthetic-device-test",
        provenance=(("scope", "synthetic-structural-test-only"),),
    )
    return (
        ScheduleIR(
            workload=workload,
            trees=(MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),),
            batches=(
                TransferBatch(0, 0, 0, 1, (0,)),
                TransferBatch(1, 0, 1, 2, (0,)),
            ),
            abstract_profile_sha256=abstract_profile_sha256(abstract),
            algorithm="development-synthetic-device-test",
            provenance=(("scope", "synthetic-structural-test-only"),),
        ),
        abstract,
    )


def test_builder_reproduces_the_frozen_fixture_contract() -> None:
    support = build_development_synthetic_device_support(
        MeshSpec(width=3, height=2)
    )

    profile = support.device_profile
    image = support.image_contract
    plan = support.lowering_plan
    assert profile.profile_id == "device-lowering-synthetic-profile"
    assert profile.owner == "fixture-backend"
    assert profile.architecture_id == "synthetic-mesh"
    assert profile.sdk_identity == "no-sdk-synthetic-test"
    assert tuple(route.direction for route in profile.route_bindings) == (
        "east",
        "north",
        "south",
        "west",
    )
    assert tuple(item.queue_id for item in profile.queues) == (
        10,
        11,
        12,
        13,
        20,
        21,
        22,
        23,
    )
    assert tuple(item.task_id for item in profile.tasks) == (30, 31, 32)
    assert tuple(item.dsr_id for item in profile.dsrs) == (50, 51)
    assert tuple(item.ut_id for item in profile.microthreads) == (60,)
    assert len(image.memory_receipts) == 6
    assert image.receipt_kind == TEST_RECEIPT_KIND
    assert image.compile_receipt_sha256 is None
    assert image.actual_route_bindings == profile.route_bindings
    assert image.actual_queues == profile.queues
    assert image.actual_tasks == profile.tasks
    assert image.actual_dsrs == profile.dsrs
    assert image.actual_microthreads == profile.microthreads
    assert plan.routes == profile.route_bindings
    assert plan.send_task_id == 30
    assert plan.receive_task_id == 31
    assert plan.stage_task_id == 32
    assert plan.send_dest_dsr_id == plan.send_source_dsr_id == 50
    assert plan.receive_dest_dsr_id == plan.receive_source_dsr_id == 51
    assert plan.send_ut_id == 60


def test_support_lowers_and_verifies_only_with_explicit_synthetic_opt_in() -> None:
    logical, abstract = _fixture()
    support = build_development_synthetic_device_support(
        logical.workload.mesh
    )
    device = lower_schedule_structure(
        logical,
        abstract_profile=abstract,
        device_profile=support.device_profile,
        image_contract=support.image_contract,
        plan=support.lowering_plan,
        provenance_digests=(
            NamedDigest("fixture-generator", "0" * 64),
        ),
    )

    with pytest.raises(
        DeviceScheduleViolation,
        match="compiler-origin receipt is required",
    ):
        verify_device_schedule(
            device,
            logical_schedule=logical,
            abstract_profile=abstract,
            device_profile=support.device_profile,
            image_contract=support.image_contract,
        )

    report = verify_device_schedule(
        device,
        logical_schedule=logical,
        abstract_profile=abstract,
        device_profile=support.device_profile,
        image_contract=support.image_contract,
        allow_synthetic_test_fixture=True,
    )
    assert report.scope == DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
    assert report.compiler_receipt_verified is False
    assert report.image_binding_verified is False
    assert report.simulator_launch_eligible is False
    assert report.nonclaims == DEVICE_NONCLAIMS
    assert support.evidence_eligible is False
    assert support.nonclaims == DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS


def test_builder_is_deterministic_and_support_is_frozen() -> None:
    mesh = MeshSpec(width=2, height=2)
    first = build_development_synthetic_device_support(mesh)
    second = build_development_synthetic_device_support(mesh)
    assert first == second
    with pytest.raises(FrozenInstanceError):
        first.evidence_eligible = True  # type: ignore[misc]


def test_support_rejects_compiler_and_cross_mesh_claims() -> None:
    support = build_development_synthetic_device_support(
        MeshSpec(width=2, height=1)
    )
    compiler_claim = replace(
        support.image_contract,
        receipt_kind="compiler",
        compile_receipt_sha256="0" * 64,
    )
    with pytest.raises(ValueError, match="synthetic receipt"):
        DevelopmentSyntheticDeviceSupport(
            mesh=support.mesh,
            device_profile=support.device_profile,
            image_contract=compiler_claim,
            lowering_plan=support.lowering_plan,
        )

    with pytest.raises(ValueError, match="different mesh"):
        DevelopmentSyntheticDeviceSupport(
            mesh=MeshSpec(width=1, height=1),
            device_profile=support.device_profile,
            image_contract=support.image_contract,
            lowering_plan=support.lowering_plan,
        )


def test_builder_revalidates_mutated_mesh() -> None:
    mesh = MeshSpec(width=1, height=1)
    object.__setattr__(mesh, "width", 0)
    with pytest.raises(ValueError, match="mesh width"):
        build_development_synthetic_device_support(mesh)
