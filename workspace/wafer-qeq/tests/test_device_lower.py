'''Conformance tests for the narrow structural device lowering scaffold.

These fixtures use synthetic image contracts.  They do not compile CSL or run
Fabric Simulator.
'''

from __future__ import annotations

from dataclasses import replace
import hashlib

import pytest

from waferqeq_compiler.device_codec import (
    device_profile_sha256,
    device_schedule_sha256,
)
from waferqeq_compiler.device_ir import (
    TEST_RECEIPT_KIND,
    AddressSpaceResource,
    CompileParameter,
    CompiledImageContract,
    CompilerMemoryReceipt,
    DeviceProgramProfile,
    DsrResource,
    MicrothreadResource,
    NamedDigest,
    QueueResource,
    RouteBinding,
    ScalarType,
    TaskResource,
)
from waferqeq_compiler.device_lower import (
    STRUCTURAL_LOWERING_NONCLAIMS,
    DeviceLoweringError,
    UniformDeviceLoweringPlan,
    lower_schedule_structure,
)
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


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode('ascii')).hexdigest()


def _abstract_profile() -> AbstractProfile:
    return AbstractProfile(
        profile_id='device-lowering-fixture-v1',
        slots_per_epoch=2,
        max_batch_words=64,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=2,
        max_resident_words_per_pe=128,
        resource_capacities=(
            ('receiver:recv0', 2),
            ('sender:send0', 2),
        ),
    )


def _logical_fixture(kind: str) -> tuple[ScheduleIR, AbstractProfile]:
    abstract = _abstract_profile()
    if kind == 'source-only':
        mesh = MeshSpec(width=1, height=1)
        demands = (ValueDemand(0, 0, (0,), 2),)
        trees = (MulticastTree(0, 0, (0,), ()),)
        batches = ()
    elif kind == 'line':
        mesh = MeshSpec(width=3, height=1)
        demands = (ValueDemand(0, 0, (0, 2), 2),)
        trees = (MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),)
        batches = (
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 1, 2, (0,)),
        )
    elif kind == 'branch':
        mesh = MeshSpec(width=2, height=2)
        demands = (ValueDemand(0, 0, (0, 1, 2), 2),)
        trees = (MulticastTree(0, 0, (0, 1, 2), ((0, 1), (0, 2))),)
        batches = (
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(0, 0, 0, 2, (0,)),
        )
    else:
        raise AssertionError(kind)
    workload = WorkloadIR(
        mesh=mesh,
        demands=demands,
        label=f'device-lowering-{kind}-fixture',
        provenance=(('scope', 'synthetic-structural-test-only'),),
    )
    return (
        ScheduleIR(
            workload=workload,
            trees=trees,
            batches=batches,
            abstract_profile_sha256=abstract_profile_sha256(abstract),
            algorithm=f'{kind}-fixture',
            provenance=(('scope', 'synthetic-structural-test-only'),),
        ),
        abstract,
    )


def _device_profile(mesh: MeshSpec) -> DeviceProgramProfile:
    return DeviceProgramProfile(
        profile_id='device-lowering-synthetic-profile',
        owner='fixture-backend',
        architecture_id='synthetic-mesh',
        sdk_identity='no-sdk-synthetic-test',
        mesh=mesh,
        scalar_types=(ScalarType('f32', 4), ScalarType('u8', 1)),
        address_spaces=(AddressSpaceResource('local', 'local-sram', 10_000),),
        fabric_scalar_type='f32',
        minimum_alignment_bytes=4,
        route_bindings=(
            RouteBinding('east', 0, 10, 20, 2),
            RouteBinding('north', 3, 13, 23, 2),
            RouteBinding('south', 2, 12, 22, 2),
            RouteBinding('west', 1, 11, 21, 2),
        ),
        queues=(
            QueueResource(10, 'fixture-backend', 'send', 'east', 0, 2),
            QueueResource(11, 'fixture-backend', 'send', 'west', 1, 2),
            QueueResource(12, 'fixture-backend', 'send', 'south', 2, 2),
            QueueResource(13, 'fixture-backend', 'send', 'north', 3, 2),
            QueueResource(20, 'fixture-backend', 'receive', 'west', 0, 2),
            QueueResource(21, 'fixture-backend', 'receive', 'east', 1, 2),
            QueueResource(22, 'fixture-backend', 'receive', 'north', 2, 2),
            QueueResource(23, 'fixture-backend', 'receive', 'south', 3, 2),
        ),
        tasks=(
            TaskResource(30, 'fixture-backend', 'send', 2),
            TaskResource(31, 'fixture-backend', 'receive', 2),
            TaskResource(32, 'fixture-backend', 'stage', 2),
        ),
        dsrs=(
            DsrResource(
                50,
                'fixture-backend',
                ('send_destination', 'send_source'),
                2,
                True,
            ),
            DsrResource(
                51,
                'fixture-backend',
                ('receive_destination', 'receive_source'),
                2,
                True,
            ),
        ),
        microthreads=(MicrothreadResource(60, 'fixture-backend', 'send', 2),),
        reserved_task_ids=(40,),
        permitted_storage_kinds=(
            'descriptor',
            'pack_buffer',
            'receive_buffer',
            'resident_value',
            'status',
            'terminal_slot',
            'transit_slot',
        ),
        permitted_entrypoints=('fixture-entrypoint',),
        permitted_state_machines=('strict-epoch-barrier',),
        max_pending_receives=2,
        max_payload_words=64,
        max_dynamic_dsd_words=64,
        max_pack_buffer_bytes=512,
        max_receive_buffer_bytes=512,
        max_transit_buffer_bytes=512,
        max_terminal_slot_bytes=512,
        max_descriptors_per_pe=128,
        max_descriptor_bytes_per_pe=512,
        total_local_memory_bytes=10_000,
    )


def _synthetic_image(
    profile: DeviceProgramProfile,
) -> CompiledImageContract:
    receipts = tuple(
        CompilerMemoryReceipt(
            pe=pe,
            code_bytes=1_000,
            static_data_bytes=4_000,
            stack_bytes=500,
            descriptor_bytes=500,
            remaining_bytes=4_000,
            total_bytes=10_000,
        )
        for pe in range(profile.mesh.pe_count)
    )
    return CompiledImageContract(
        profile_sha256=device_profile_sha256(profile),
        architecture_id=profile.architecture_id,
        sdk_identity=profile.sdk_identity,
        compiler_version='synthetic-test-no-compiler',
        normalized_command=('cslc', 'synthetic-fixture.csl'),
        normalized_options=(),
        source_digests=(NamedDigest('synthetic-fixture.csl', _digest('source')),),
        import_digests=(),
        parameters=(
            CompileParameter('mesh_height', 'u16', str(profile.mesh.height)),
            CompileParameter('mesh_width', 'u16', str(profile.mesh.width)),
        ),
        exports=('fixture_entry',),
        artifact_digests=(
            NamedDigest('synthetic-structure-ledger', _digest('ledger')),
        ),
        complete_tree_sha256=_digest('synthetic-tree'),
        entrypoint_template='fixture-entrypoint',
        state_machine_template='strict-epoch-barrier',
        actual_route_bindings=profile.route_bindings,
        actual_queues=profile.queues,
        actual_tasks=profile.tasks,
        actual_dsrs=profile.dsrs,
        actual_microthreads=profile.microthreads,
        memory_receipts=receipts,
        receipt_kind=TEST_RECEIPT_KIND,
        compile_receipt_sha256=None,
    )


def _plan(profile: DeviceProgramProfile) -> UniformDeviceLoweringPlan:
    return UniformDeviceLoweringPlan(
        backend_algorithm='structural-uniform-route-fixture-v1',
        descriptor_layout_version='opaque-32-byte-fixture-v0',
        envelope_policy_id='exact-operation-ledger-v1',
        active_set_policy_id='all-active-v1',
        address_space='local',
        descriptor_scalar_type='u8',
        descriptor_record_bytes=32,
        alignment_bytes=4,
        routes=profile.route_bindings,
        send_task_id=30,
        receive_task_id=31,
        stage_task_id=32,
        send_dest_dsr_id=50,
        send_source_dsr_id=50,
        receive_dest_dsr_id=51,
        receive_source_dsr_id=51,
        send_ut_id=60,
    )


def _lower(kind: str):
    logical, abstract = _logical_fixture(kind)
    profile = _device_profile(logical.workload.mesh)
    image = _synthetic_image(profile)
    device = lower_schedule_structure(
        logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        plan=_plan(profile),
        provenance_digests=(
            NamedDigest('fixture-generator', _digest('test_device_lower.py')),
        ),
    )
    return device, logical, abstract, profile, image


@pytest.mark.parametrize('kind', ['line', 'branch'])
def test_lowering_is_deterministic_and_structurally_verified(kind: str) -> None:
    first = _lower(kind)
    second = _lower(kind)
    assert first[0] == second[0]
    assert device_schedule_sha256(first[0]) == device_schedule_sha256(second[0])
    device, logical, abstract, profile, image = first
    report = verify_device_schedule(
        device,
        logical_schedule=logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        allow_synthetic_test_fixture=True,
    )
    assert report.operation_count == len(logical.batches)
    assert not report.image_binding_verified
    assert not report.simulator_launch_eligible
    assert STRUCTURAL_LOWERING_NONCLAIMS[2] == (
        'no Fabric Simulator execution or cycle count is represented'
    )
    assert 'no Fabric Simulator execution is represented' in report.nonclaims


def test_line_lowering_materializes_strict_transit_then_terminal_deposition() -> None:
    device, _, _, _, _ = _lower('line')
    assert [item.epoch for item in device.operations] == [0, 1]
    assert [item.direction for item in device.operations] == ['east', 'east']
    assert device.operations[0].pack_lanes[0].destination_kind == 'transit'
    assert device.operations[1].pack_lanes[0].destination_kind == 'terminal'
    assert {
        item.kind for item in device.storage_allocations
    } >= {
        'resident_value',
        'transit_slot',
        'terminal_slot',
        'pack_buffer',
        'receive_buffer',
        'descriptor',
    }


def test_source_only_terminal_reuses_resident_storage_without_operations() -> None:
    device, logical, abstract, profile, image = _lower('source-only')
    assert device.operations == ()
    assert device.envelope_operation_ids == ()
    assert device.active_operation_ids == ()
    assert len(device.storage_allocations) == 1
    assert device.storage_allocations[0].kind == 'resident_value'
    assert len(device.terminal_slots) == 1
    assert (
        device.terminal_slots[0].storage_id
        == device.storage_allocations[0].storage_id
    )
    report = verify_device_schedule(
        device,
        logical_schedule=logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        allow_synthetic_test_fixture=True,
    )
    assert report.operation_count == 0
    assert not report.simulator_launch_eligible


def test_root_send_cannot_use_an_unproven_duplicate_resident_copy() -> None:
    device, logical, abstract, profile, image = _lower('branch')
    root = next(
        item
        for item in device.storage_allocations
        if item.kind == 'resident_value'
    )
    duplicate = replace(
        root,
        storage_id='duplicate-root-resident',
        byte_offset=100,
        compiler_symbol='wq_duplicate_root_resident',
    )
    first = device.operations[0]
    lane = replace(
        first.pack_lanes[0],
        source_storage_id=duplicate.storage_id,
    )
    bad = replace(
        device,
        storage_allocations=tuple(
            sorted(
                (*device.storage_allocations, duplicate),
                key=lambda item: (
                    item.pe,
                    item.byte_offset,
                    item.storage_id,
                ),
            )
        ),
        operations=(
            replace(first, pack_lanes=(lane,)),
            device.operations[1],
        ),
    )
    with pytest.raises(
        DeviceScheduleViolation,
        match='differs from its source terminal resident storage range',
    ):
        verify_device_schedule(
            bad,
            logical_schedule=logical,
            abstract_profile=abstract,
            device_profile=profile,
            image_contract=image,
            allow_synthetic_test_fixture=True,
        )


def test_branch_lowering_uses_independent_east_and_south_routes() -> None:
    device, _, _, _, _ = _lower('branch')
    assert [(item.epoch, item.slot) for item in device.operations] == [
        (0, 0),
        (0, 0),
    ]
    assert [(item.direction, item.color_id) for item in device.operations] == [
        ('east', 0),
        ('south', 2),
    ]
    assert all(
        item.pack_lanes[0].destination_kind == 'terminal'
        for item in device.operations
    )


def test_same_step_branch_cannot_reuse_one_pack_buffer() -> None:
    device, logical, abstract, profile, image = _lower('branch')
    first, second = device.operations
    bad = replace(
        device,
        operations=(
            first,
            replace(
                second,
                send_buffer_storage_id=first.send_buffer_storage_id,
            ),
        ),
    )
    with pytest.raises(DeviceScheduleViolation, match='reuses pack buffer'):
        verify_device_schedule(
            bad,
            logical_schedule=logical,
            abstract_profile=abstract,
            device_profile=profile,
            image_contract=image,
            allow_synthetic_test_fixture=True,
        )


def test_lowering_rejects_a_used_direction_without_a_selected_route() -> None:
    logical, abstract = _logical_fixture('branch')
    profile = _device_profile(logical.workload.mesh)
    image = _synthetic_image(profile)
    east_only = replace(
        _plan(profile),
        routes=(profile.route_bindings[0],),
    )
    with pytest.raises(DeviceLoweringError, match='direction south'):
        lower_schedule_structure(
            logical,
            abstract_profile=abstract,
            device_profile=profile,
            image_contract=image,
            plan=east_only,
            provenance_digests=(
                NamedDigest('fixture-generator', _digest('missing-route')),
            ),
        )


def test_lowering_rejects_an_image_bound_to_another_profile() -> None:
    logical, abstract = _logical_fixture('line')
    profile = _device_profile(logical.workload.mesh)
    image = replace(_synthetic_image(profile), profile_sha256='0' * 64)
    with pytest.raises(DeviceLoweringError, match='different device profile'):
        lower_schedule_structure(
            logical,
            abstract_profile=abstract,
            device_profile=profile,
            image_contract=image,
            plan=_plan(profile),
            provenance_digests=(
                NamedDigest('fixture-generator', _digest('wrong-profile')),
            ),
        )


def test_alignment_padding_counts_against_compiler_static_data() -> None:
    logical, abstract = _logical_fixture('line')
    profile = _device_profile(logical.workload.mesh)
    image = _synthetic_image(profile)
    device = lower_schedule_structure(
        logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        plan=replace(_plan(profile), alignment_bytes=2_048),
        provenance_digests=(
            NamedDigest('fixture-generator', _digest('alignment-padding')),
        ),
    )
    pe = 1
    allocations = tuple(
        item for item in device.storage_allocations if item.pe == pe
    )
    receipt = image.memory_receipts[pe]
    assert sum(item.size_bytes for item in allocations) < (
        receipt.static_data_bytes
    )
    assert max(
        item.byte_offset + item.size_bytes for item in allocations
    ) > receipt.static_data_bytes
    with pytest.raises(
        DeviceScheduleViolation,
        match='allocations exceed compiler-reported static data',
    ):
        verify_device_schedule(
            device,
            logical_schedule=logical,
            abstract_profile=abstract,
            device_profile=profile,
            image_contract=image,
            allow_synthetic_test_fixture=True,
        )


def test_operation_descriptor_must_be_live_at_its_device_step() -> None:
    device, logical, abstract, profile, image = _lower('line')
    target = device.operations[1].descriptor_storage_id
    storage = tuple(
        replace(item, lifetime_end_step=1)
        if item.storage_id == target
        else item
        for item in device.storage_allocations
    )
    bad = replace(device, storage_allocations=storage)
    with pytest.raises(
        DeviceScheduleViolation,
        match='descriptor is outside its declared lifetime',
    ):
        verify_device_schedule(
            bad,
            logical_schedule=logical,
            abstract_profile=abstract,
            device_profile=profile,
            image_contract=image,
            allow_synthetic_test_fixture=True,
        )
