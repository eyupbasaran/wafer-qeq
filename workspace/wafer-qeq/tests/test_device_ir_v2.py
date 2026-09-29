'''Structural conformance tests for the isolated device IR v2 host slice.

All image contracts here are explicitly synthetic test fixtures.  The tests
do not claim a CSL compile or a Fabric Simulator execution.
'''

from __future__ import annotations

from collections import Counter
from dataclasses import replace
import hashlib
import json

import pytest

from waferqeq_compiler.device_codec import (
    decode_device_profile_bytes,
    decode_device_schedule_bytes,
    decode_image_contract_bytes,
    device_profile_sha256,
    encode_device_profile_bytes,
    encode_device_schedule_bytes,
    encode_image_contract_bytes,
    image_contract_sha256,
    operation_set_sha256,
)
from waferqeq_compiler.device_ir import (
    AddressSpaceResource,
    COMPILER_RECEIPT_KIND,
    TEST_RECEIPT_KIND,
    CompileParameter,
    CompiledImageContract,
    CompilerMemoryReceipt,
    DeviceProgramProfile,
    DeviceSchedule,
    DeviceTransferOperation,
    DsrResource,
    MicrothreadResource,
    NamedDigest,
    PackLane,
    QueueResource,
    RouteBinding,
    ScalarType,
    StorageAllocation,
    TaskResource,
    TerminalSlot,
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
    schedule_sha256,
    workload_sha256,
)


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode('ascii')).hexdigest()


def _abstract_profile() -> AbstractProfile:
    return AbstractProfile(
        profile_id='fixture-abstract-v1',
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
    if kind == 'line':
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
    elif kind == 'congested':
        mesh = MeshSpec(width=3, height=1)
        demands = (
            ValueDemand(0, 0, (0, 1), 2),
            ValueDemand(1, 0, (0, 1), 3),
            ValueDemand(2, 2, (1, 2), 2),
            ValueDemand(3, 2, (1, 2), 3),
        )
        trees = tuple(
            MulticastTree(
                demand.value_id,
                demand.source_pe,
                demand.terminal_pes,
                (
                    ((0, 1),)
                    if demand.source_pe == 0
                    else ((2, 1),)
                ),
            )
            for demand in demands
        )
        batches = (
            TransferBatch(0, 0, 0, 1, (0, 1)),
            TransferBatch(0, 0, 2, 1, (2, 3)),
        )
    else:
        raise AssertionError(kind)
    workload = WorkloadIR(
        mesh=mesh,
        demands=demands,
        label=f'device-v2-{kind}-fixture',
        provenance=(('scope', 'synthetic-structural-test-only'),),
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=batches,
        abstract_profile_sha256=abstract_profile_sha256(abstract),
        algorithm=f'{kind}-fixture',
        provenance=(('scope', 'synthetic-structural-test-only'),),
    )
    return schedule, abstract


def _device_profile(mesh: MeshSpec) -> DeviceProgramProfile:
    routes = (
        RouteBinding('east', 0, 10, 20, 2),
        RouteBinding('north', 3, 13, 23, 2),
        RouteBinding('south', 2, 12, 22, 2),
        RouteBinding('west', 1, 11, 21, 2),
    )
    queues = (
        QueueResource(10, 'fixture-backend', 'send', 'east', 0, 2),
        QueueResource(11, 'fixture-backend', 'send', 'west', 1, 2),
        QueueResource(12, 'fixture-backend', 'send', 'south', 2, 2),
        QueueResource(13, 'fixture-backend', 'send', 'north', 3, 2),
        QueueResource(20, 'fixture-backend', 'receive', 'west', 0, 2),
        QueueResource(21, 'fixture-backend', 'receive', 'east', 1, 2),
        QueueResource(22, 'fixture-backend', 'receive', 'north', 2, 2),
        QueueResource(23, 'fixture-backend', 'receive', 'south', 3, 2),
    )
    return DeviceProgramProfile(
        profile_id='device-v2-synthetic-fixture',
        owner='fixture-backend',
        architecture_id='synthetic-mesh',
        sdk_identity='no-sdk-synthetic-test',
        mesh=mesh,
        scalar_types=(ScalarType('f32', 4), ScalarType('u8', 1)),
        address_spaces=(AddressSpaceResource('local', 'local-sram', 10_000),),
        fabric_scalar_type='f32',
        minimum_alignment_bytes=4,
        route_bindings=routes,
        queues=queues,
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


def _motion(
    mesh: MeshSpec, sender: int, receiver: int
) -> tuple[str, int, int, int]:
    sx, sy = mesh.coordinates(sender)
    rx, ry = mesh.coordinates(receiver)
    return {
        (1, 0): ('east', 0, 10, 20),
        (-1, 0): ('west', 1, 11, 21),
        (0, 1): ('south', 2, 12, 22),
        (0, -1): ('north', 3, 13, 23),
    }[(rx - sx, ry - sy)]


def _device_fixture(
    kind: str,
) -> tuple[
    DeviceSchedule,
    ScheduleIR,
    AbstractProfile,
    DeviceProgramProfile,
    CompiledImageContract,
]:
    logical, abstract = _logical_fixture(kind)
    profile = _device_profile(logical.workload.mesh)
    offsets = [0 for _ in range(profile.mesh.pe_count)]
    allocations: list[StorageAllocation] = []

    def allocate(
        storage_id: str,
        pe: int,
        storage_kind: str,
        elements: int,
        scalar_type: str,
        value_id: int | None = None,
        descriptor_count: int | None = None,
    ) -> str:
        size = elements * (4 if scalar_type == 'f32' else 1)
        offset = (offsets[pe] + 3) // 4 * 4
        offsets[pe] = offset + size
        allocations.append(
            StorageAllocation(
                storage_id=storage_id,
                pe=pe,
                kind=storage_kind,
                value_id=value_id,
                descriptor_count=descriptor_count,
                scalar_type=scalar_type,
                element_count=elements,
                size_bytes=size,
                alignment_bytes=4,
                address_space='local',
                byte_offset=offset,
                lifetime_start_step=0,
                lifetime_end_step=99,
                compiler_symbol=f'sym_{storage_id}',
            )
        )
        return storage_id

    node_storage: dict[tuple[int, int], str] = {}
    terminal_slots: list[TerminalSlot] = []
    terminal_indices: Counter[int] = Counter()
    for demand, tree in zip(logical.workload.demands, logical.trees, strict=True):
        nodes = {tree.root_pe}
        nodes.update(receiver for _, receiver in tree.edges)
        for pe in sorted(nodes):
            if pe == demand.source_pe:
                storage_kind = 'resident_value'
            elif pe in demand.terminal_pes:
                storage_kind = 'terminal_slot'
            else:
                storage_kind = 'transit_slot'
            storage_id = allocate(
                f'value-{demand.value_id}-pe-{pe}',
                pe,
                storage_kind,
                demand.payload_words,
                'f32',
                demand.value_id,
            )
            node_storage[(demand.value_id, pe)] = storage_id
            if pe in demand.terminal_pes:
                terminal_slots.append(
                    TerminalSlot(
                        value_id=demand.value_id,
                        terminal_pe=pe,
                        local_slot=terminal_indices[pe],
                        word_offset=0,
                        word_count=demand.payload_words,
                        storage_id=storage_id,
                        consumer_id=f'consumer-pe-{pe}',
                    )
                )
                terminal_indices[pe] += 1

    operations: list[DeviceTransferOperation] = []
    for index, batch in enumerate(logical.batches):
        operation_id = f'op-{index:03d}'
        payload_words = sum(
            logical.workload.demands[value_id].payload_words
            for value_id in batch.value_ids
        )
        send_buffer = allocate(
            f'pack-{index}', batch.sender_pe, 'pack_buffer', payload_words, 'f32'
        )
        receive_buffer = allocate(
            f'receive-{index}',
            batch.receiver_pe,
            'receive_buffer',
            payload_words,
            'f32',
        )
        descriptor = allocate(
            f'descriptor-{index}',
            batch.sender_pe,
            'descriptor',
            32,
            'u8',
            descriptor_count=1,
        )
        batch_offset = 0
        lanes: list[PackLane] = []
        for value_id in batch.value_ids:
            demand = logical.workload.demands[value_id]
            receiver_terminal = batch.receiver_pe in demand.terminal_pes
            receiver_transit = any(
                sender == batch.receiver_pe
                for sender, _ in logical.trees[value_id].edges
            )
            if receiver_terminal and receiver_transit:
                destination_kind = 'terminal_and_transit'
            elif receiver_terminal:
                destination_kind = 'terminal'
            else:
                destination_kind = 'transit'
            lanes.append(
                PackLane(
                    value_id=value_id,
                    source_storage_id=node_storage[(value_id, batch.sender_pe)],
                    source_word_offset=0,
                    batch_word_offset=batch_offset,
                    word_count=demand.payload_words,
                    destination_storage_id=node_storage[
                        (value_id, batch.receiver_pe)
                    ],
                    destination_word_offset=0,
                    destination_kind=destination_kind,
                )
            )
            batch_offset += demand.payload_words
        direction, color, send_queue, receive_queue = _motion(
            profile.mesh, batch.sender_pe, batch.receiver_pe
        )
        pending_token = f'rx-{operation_id}'
        operations.append(
            DeviceTransferOperation(
                operation_id=operation_id,
                abstract_batch_index=index,
                epoch=batch.epoch,
                slot=batch.slot,
                sender_pe=batch.sender_pe,
                receiver_pe=batch.receiver_pe,
                direction=direction,
                payload_words=payload_words,
                installed_send_words=payload_words,
                installed_receive_words=payload_words,
                installed_unpack_words=payload_words,
                pack_lanes=tuple(lanes),
                color_id=color,
                sender_output_queue=send_queue,
                receiver_input_queue=receive_queue,
                send_task_id=30,
                receive_task_id=31,
                stage_task_id=32,
                send_dest_dsr_id=50,
                send_source_dsr_id=50,
                receive_dest_dsr_id=51,
                receive_source_dsr_id=51,
                send_ut_id=60,
                send_buffer_storage_id=send_buffer,
                receive_buffer_storage_id=receive_buffer,
                descriptor_storage_id=descriptor,
                pending_receive_token=pending_token,
                completion_dependencies=tuple(
                    sorted(
                        (
                            f'receive:{pending_token}',
                            f'send:{operation_id}',
                        )
                    )
                ),
            )
        )

    image = _synthetic_image(profile)
    operation_ids = tuple(sorted(item.operation_id for item in operations))
    device = DeviceSchedule(
        workload_sha256=workload_sha256(logical.workload),
        logical_schedule_sha256=schedule_sha256(logical),
        device_profile_sha256=device_profile_sha256(profile),
        image_contract_sha256=image_contract_sha256(image),
        backend_algorithm='synthetic-terminal-deposition-fixture',
        descriptor_layout_version='fixture-v1',
        envelope_policy_id='exact-ledger-v1',
        active_set_policy_id='all-active-v1',
        envelope_operation_ids=operation_ids,
        active_operation_ids=operation_ids,
        envelope_sha256=operation_set_sha256(
            'exact-ledger-v1', operation_ids
        ),
        active_set_sha256=operation_set_sha256('all-active-v1', operation_ids),
        storage_allocations=tuple(
            sorted(
                allocations,
                key=lambda item: (item.pe, item.byte_offset, item.storage_id),
            )
        ),
        terminal_slots=tuple(
            sorted(
                terminal_slots,
                key=lambda item: (
                    item.value_id,
                    item.terminal_pe,
                    item.local_slot,
                ),
            )
        ),
        operations=tuple(operations),
        provenance_digests=(
            NamedDigest('fixture-generator', _digest('test_device_ir_v2.py')),
        ),
    )
    return device, logical, abstract, profile, image


def _verify(
    fixture: tuple[
        DeviceSchedule,
        ScheduleIR,
        AbstractProfile,
        DeviceProgramProfile,
        CompiledImageContract,
    ],
):
    device, logical, abstract, profile, image = fixture
    return verify_device_schedule(
        device,
        logical_schedule=logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        allow_synthetic_test_fixture=True,
    )


@pytest.mark.parametrize('kind', ['line', 'branch', 'congested'])
def test_positive_structural_fixtures_are_explicit_nonclaims(kind: str) -> None:
    report = _verify(_device_fixture(kind))
    assert report.scope == 'wse-device-structure-v2-synthetic-test-fixture'
    assert not report.compiler_receipt_verified
    assert not report.image_binding_verified
    assert not report.simulator_launch_eligible
    assert 'no Fabric Simulator execution is represented' in report.nonclaims


def test_default_verifier_rejects_synthetic_receipt() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    with pytest.raises(DeviceScheduleViolation, match='compiler-origin receipt'):
        verify_device_schedule(
            device,
            logical_schedule=logical,
            abstract_profile=abstract,
            device_profile=profile,
            image_contract=image,
        )


def test_canonical_codecs_round_trip_and_reject_noncanonical_json() -> None:
    device, _, _, profile, image = _device_fixture('line')
    assert decode_device_profile_bytes(
        encode_device_profile_bytes(profile)
    ) == profile
    assert decode_image_contract_bytes(
        encode_image_contract_bytes(image)
    ) == image
    assert decode_device_schedule_bytes(
        encode_device_schedule_bytes(device)
    ) == device
    profile_record = json.loads(encode_device_profile_bytes(profile))
    noncanonical = json.dumps(profile_record, indent=2).encode('ascii')
    with pytest.raises(ValueError, match='not canonical'):
        decode_device_profile_bytes(noncanonical)
    duplicate = (
        b'{"kind":"device-profile","kind":"device-profile"}'
    )
    with pytest.raises(ValueError, match='duplicate JSON field'):
        decode_device_profile_bytes(duplicate)


def test_bad_logical_hash_is_rejected() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    bad = replace(device, logical_schedule_sha256='0' * 64)
    with pytest.raises(DeviceScheduleViolation, match='logical schedule digest'):
        _verify((bad, logical, abstract, profile, image))


def test_serialized_compiler_claim_cannot_self_authenticate() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    receipt_digest = _digest('invented-compiler-receipt')
    artifacts = tuple(
        sorted(
            (
                NamedDigest('binary', _digest('invented-binary')),
                NamedDigest('compiled-tree', _digest('invented-tree')),
                NamedDigest('out-json', _digest('invented-out-json')),
                NamedDigest('receipt', receipt_digest),
                NamedDigest('routes', _digest('invented-routes')),
            ),
            key=lambda item: item.name,
        )
    )
    forged = replace(
        image,
        artifact_digests=artifacts,
        receipt_kind=COMPILER_RECEIPT_KIND,
        compile_receipt_sha256=receipt_digest,
    )
    rebound = replace(
        device, image_contract_sha256=image_contract_sha256(forged)
    )
    with pytest.raises(DeviceScheduleViolation, match='trusted compiler artifact'):
        _verify((rebound, logical, abstract, profile, forged))


def test_logical_and_device_mesh_must_match_after_hash_rebinding() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    wrong_profile = replace(profile, mesh=MeshSpec(width=1, height=3))
    wrong_image = replace(
        image, profile_sha256=device_profile_sha256(wrong_profile)
    )
    rebound = replace(
        device,
        device_profile_sha256=device_profile_sha256(wrong_profile),
        image_contract_sha256=image_contract_sha256(wrong_image),
    )
    with pytest.raises(DeviceScheduleViolation, match='profile mesh differs'):
        _verify((rebound, logical, abstract, wrong_profile, wrong_image))


def test_lane_overlap_is_rejected() -> None:
    device, logical, abstract, profile, image = _device_fixture('congested')
    operation = device.operations[0]
    lanes = (
        operation.pack_lanes[0],
        replace(operation.pack_lanes[1], batch_word_offset=0),
    )
    bad_operation = replace(operation, pack_lanes=lanes)
    bad = replace(device, operations=(bad_operation, device.operations[1]))
    with pytest.raises(DeviceScheduleViolation, match='partition'):
        _verify((bad, logical, abstract, profile, image))


def test_queue_color_mismatch_is_rejected() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    bad_operation = replace(device.operations[0], color_id=1)
    bad = replace(
        device, operations=(bad_operation, *device.operations[1:])
    )
    with pytest.raises(DeviceScheduleViolation, match='route/color/queue'):
        _verify((bad, logical, abstract, profile, image))


def test_reserved_or_unknown_task_is_rejected() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    bad_operation = replace(device.operations[0], send_task_id=40)
    bad = replace(
        device, operations=(bad_operation, *device.operations[1:])
    )
    with pytest.raises(DeviceScheduleViolation, match='unknown resource'):
        _verify((bad, logical, abstract, profile, image))


def test_undersized_pack_buffer_is_rejected() -> None:
    device, logical, abstract, profile, image = _device_fixture('congested')
    target = device.operations[0].send_buffer_storage_id
    storage = tuple(
        replace(item, element_count=1, size_bytes=4)
        if item.storage_id == target
        else item
        for item in device.storage_allocations
    )
    bad = replace(device, storage_allocations=storage)
    with pytest.raises(DeviceScheduleViolation, match='undersized'):
        _verify((bad, logical, abstract, profile, image))


def test_unknown_physical_address_space_is_rejected() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    first = device.storage_allocations[0]
    storage = (
        replace(first, address_space='invented'),
        *device.storage_allocations[1:],
    )
    bad = replace(device, storage_allocations=storage)
    with pytest.raises(DeviceScheduleViolation, match='unknown physical'):
        _verify((bad, logical, abstract, profile, image))


def test_address_space_alias_cannot_bypass_overlap_check() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    spaces = (
        profile.address_spaces[0],
        AddressSpaceResource('shadow', 'local-sram', 10_000),
    )
    aliased_profile = replace(profile, address_spaces=spaces)
    aliased_image = replace(
        image, profile_sha256=device_profile_sha256(aliased_profile)
    )
    same_pe = [
        item
        for item in device.storage_allocations
        if item.pe == device.storage_allocations[0].pe
    ]
    first, second = same_pe[:2]
    storage = tuple(
        replace(
            item,
            address_space='shadow',
            byte_offset=first.byte_offset,
        )
        if item.storage_id == second.storage_id
        else item
        for item in device.storage_allocations
    )
    storage = tuple(
        sorted(storage, key=lambda item: (item.pe, item.byte_offset, item.storage_id))
    )
    bad = replace(
        device,
        device_profile_sha256=device_profile_sha256(aliased_profile),
        image_contract_sha256=image_contract_sha256(aliased_image),
        storage_allocations=storage,
    )
    with pytest.raises(DeviceScheduleViolation, match='allocations overlap'):
        _verify((bad, logical, abstract, aliased_profile, aliased_image))


def test_profile_scalar_names_have_unique_semantic_keys() -> None:
    _, _, _, profile, _ = _device_fixture('line')
    duplicate = (
        ScalarType('f32', 4),
        ScalarType('f32', 8),
        ScalarType('u8', 1),
    )
    with pytest.raises(ValueError, match='unique semantic keys'):
        replace(profile, scalar_types=duplicate)


def test_image_parameter_and_receipt_keys_are_unique() -> None:
    _, _, _, _, image = _device_fixture('line')
    duplicate_parameters = (
        image.parameters[0],
        replace(image.parameters[0], value='999'),
        image.parameters[1],
    )
    with pytest.raises(ValueError, match='unique semantic keys'):
        replace(image, parameters=duplicate_parameters)
    first = image.memory_receipts[0]
    duplicate_receipts = (
        first,
        replace(first, static_data_bytes=4_001, remaining_bytes=3_999),
        *image.memory_receipts[1:],
    )
    with pytest.raises(ValueError, match='unique semantic keys'):
        replace(image, memory_receipts=duplicate_receipts)


def test_premature_forward_is_rejected() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    bad_operation = replace(device.operations[1], epoch=0)
    bad = replace(
        device, operations=(device.operations[0], bad_operation)
    )
    with pytest.raises(DeviceScheduleViolation, match='canonical v1 batch'):
        _verify((bad, logical, abstract, profile, image))


def test_forwarded_range_must_equal_the_prior_deposited_range() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    first = device.operations[0]
    target_id = first.pack_lanes[0].destination_storage_id
    target = next(
        item for item in device.storage_allocations if item.storage_id == target_id
    )
    growth = 8
    storage = tuple(
        replace(item, element_count=4, size_bytes=16)
        if item.storage_id == target_id
        else (
            replace(item, byte_offset=item.byte_offset + growth)
            if item.pe == target.pe
            and item.byte_offset >= target.byte_offset + target.size_bytes
            else item
        )
        for item in device.storage_allocations
    )
    deposited_elsewhere = replace(
        first,
        pack_lanes=(
            replace(first.pack_lanes[0], destination_word_offset=2),
        ),
    )
    bad = replace(
        device,
        storage_allocations=storage,
        operations=(deposited_elsewhere, device.operations[1]),
    )
    with pytest.raises(DeviceScheduleViolation, match='no prior deposited value'):
        _verify((bad, logical, abstract, profile, image))


def test_excess_pending_receives_is_rejected_after_rebinding() -> None:
    device, logical, abstract, profile, image = _device_fixture('congested')
    narrow = replace(profile, max_pending_receives=1)
    rebound_image = replace(
        image, profile_sha256=device_profile_sha256(narrow)
    )
    rebound_device = replace(
        device,
        device_profile_sha256=device_profile_sha256(narrow),
        image_contract_sha256=image_contract_sha256(rebound_image),
    )
    with pytest.raises(DeviceScheduleViolation, match='pending receive'):
        _verify(
            (rebound_device, logical, abstract, narrow, rebound_image)
        )


def test_same_step_receive_buffer_reuse_is_rejected() -> None:
    device, logical, abstract, profile, image = _device_fixture('congested')
    first, second = device.operations
    bad = replace(
        device,
        operations=(
            first,
            replace(
                second,
                receive_buffer_storage_id=first.receive_buffer_storage_id,
            ),
        ),
    )
    with pytest.raises(DeviceScheduleViolation, match='reuses receive buffer'):
        _verify((bad, logical, abstract, profile, image))


def test_altered_compiler_parameter_breaks_image_hash_binding() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    parameters = (
        replace(image.parameters[0], value='999'),
        image.parameters[1],
    )
    altered = replace(image, parameters=parameters)
    with pytest.raises(DeviceScheduleViolation, match='image contract digest'):
        _verify((device, logical, abstract, profile, altered))


def test_thirty_percent_memory_margin_is_enforced() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    first = image.memory_receipts[0]
    too_tight = replace(
        first,
        static_data_bytes=5_001,
        remaining_bytes=2_999,
    )
    altered = replace(
        image,
        memory_receipts=(too_tight, *image.memory_receipts[1:]),
    )
    rebound = replace(
        device, image_contract_sha256=image_contract_sha256(altered)
    )
    with pytest.raises(DeviceScheduleViolation, match='30 percent'):
        _verify((rebound, logical, abstract, profile, altered))


def test_active_set_cannot_introduce_an_operation() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    active = (*device.active_operation_ids, 'op-999')
    bad = replace(
        device,
        active_operation_ids=active,
        active_set_sha256=operation_set_sha256(
            device.active_set_policy_id, active
        ),
    )
    with pytest.raises(DeviceScheduleViolation, match='not a subset'):
        _verify((bad, logical, abstract, profile, image))


def test_per_step_task_capacity_is_enforced() -> None:
    device, logical, abstract, profile, image = _device_fixture('branch')
    tasks = tuple(
        replace(item, capacity=1) if item.role == 'send' else item
        for item in profile.tasks
    )
    narrow = replace(profile, tasks=tasks)
    rebound_image = replace(
        image,
        profile_sha256=device_profile_sha256(narrow),
        actual_tasks=tasks,
    )
    rebound_device = replace(
        device,
        device_profile_sha256=device_profile_sha256(narrow),
        image_contract_sha256=image_contract_sha256(rebound_image),
    )
    with pytest.raises(DeviceScheduleViolation, match='exceeds capacity'):
        _verify(
            (rebound_device, logical, abstract, narrow, rebound_image)
        )


def test_storage_lifetime_must_cover_operation_step() -> None:
    device, logical, abstract, profile, image = _device_fixture('line')
    target = device.operations[1].send_buffer_storage_id
    storage = tuple(
        replace(item, lifetime_end_step=1)
        if item.storage_id == target
        else item
        for item in device.storage_allocations
    )
    bad = replace(device, storage_allocations=storage)
    with pytest.raises(DeviceScheduleViolation, match='outside its declared lifetime'):
        _verify((bad, logical, abstract, profile, image))


def test_descriptor_count_limit_is_enforced() -> None:
    device, logical, abstract, profile, image = _device_fixture('branch')
    narrow = replace(profile, max_descriptors_per_pe=1)
    rebound_image = replace(
        image, profile_sha256=device_profile_sha256(narrow)
    )
    rebound_device = replace(
        device,
        device_profile_sha256=device_profile_sha256(narrow),
        image_contract_sha256=image_contract_sha256(rebound_image),
    )
    with pytest.raises(DeviceScheduleViolation, match='descriptor count'):
        _verify(
            (rebound_device, logical, abstract, narrow, rebound_image)
        )
