'''Adversarial tests for the host-static device execution contract.

The fixtures remain synthetic and do not emit CSL or run Fabric Simulator.
'''

from __future__ import annotations

from dataclasses import replace
import hashlib

import pytest

from test_device_lower import _lower
from waferqeq_compiler.device_codec import (
    decode_device_execution_contract_bytes,
    device_execution_contract_sha256,
    encode_descriptor_values_bytes,
    encode_device_execution_contract_bytes,
    encode_operation_descriptor_bytes,
)
from waferqeq_compiler.device_execution import (
    BarrierEvent,
    DeviceExecutionContractViolation,
    build_device_execution_contract,
    canonical_barrier_trace,
    replay_aggregate_barrier,
    verify_device_execution_contract,
)
from waferqeq_compiler.device_ir import (
    CompileRectangle,
    DescriptorField,
    DescriptorLayout,
    NamedDigest,
    PeResourceOwnership,
    PeRouteBinding,
    RankCoordinateBinding,
)


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode('ascii')).hexdigest()


def _placement(profile):
    rectangle = CompileRectangle(origin_x=17, origin_y=29, width=8, height=8)
    ranks = tuple(
        RankCoordinateBinding(
            rank=rank,
            logical_x=profile.mesh.coordinates(rank)[0],
            logical_y=profile.mesh.coordinates(rank)[1],
            fabric_x=17 + profile.mesh.coordinates(rank)[0],
            fabric_y=29 + profile.mesh.coordinates(rank)[1],
        )
        for rank in range(profile.mesh.pe_count)
    )
    return rectangle, ranks


def _pe_routes(device, profile):
    by_edge = {}
    for operation in device.operations:
        by_edge[(operation.sender_pe, operation.receiver_pe)] = PeRouteBinding(
            sender_pe=operation.sender_pe,
            receiver_pe=operation.receiver_pe,
            direction=operation.direction,
            color_id=operation.color_id,
            sender_output_queue=operation.sender_output_queue,
            receiver_input_queue=operation.receiver_input_queue,
            sender_route_template=(
                f'tx-{operation.direction}-color-{operation.color_id}'
            ),
            receiver_route_template=(
                f'rx-{operation.direction}-color-{operation.color_id}'
            ),
            owner=profile.owner,
        )
    return tuple(by_edge[key] for key in sorted(by_edge))


def _resource_ownership(device, profile):
    profile_roles = {}
    for item in profile.queues:
        profile_roles[('queue', item.queue_id)] = (item.role,)
    for item in profile.tasks:
        profile_roles[('task', item.task_id)] = (item.role,)
    for item in profile.dsrs:
        profile_roles[('dsr', item.dsr_id)] = item.roles
    for item in profile.microthreads:
        profile_roles[('microthread', item.ut_id)] = (
            item.permitted_operation,
        )
    for item in profile.route_bindings:
        profile_roles[('color', item.color_id)] = (
            'route_receive',
            'route_send',
        )
    keys = set()
    for operation in device.operations:
        keys.update(
            {
                (operation.sender_pe, 'color', operation.color_id),
                (operation.receiver_pe, 'color', operation.color_id),
                (
                    operation.sender_pe,
                    'queue',
                    operation.sender_output_queue,
                ),
                (
                    operation.receiver_pe,
                    'queue',
                    operation.receiver_input_queue,
                ),
                (operation.sender_pe, 'task', operation.send_task_id),
                (operation.receiver_pe, 'task', operation.receive_task_id),
                (operation.receiver_pe, 'task', operation.stage_task_id),
                (operation.sender_pe, 'dsr', operation.send_dest_dsr_id),
                (operation.sender_pe, 'dsr', operation.send_source_dsr_id),
                (
                    operation.receiver_pe,
                    'dsr',
                    operation.receive_dest_dsr_id,
                ),
                (
                    operation.receiver_pe,
                    'dsr',
                    operation.receive_source_dsr_id,
                ),
                (
                    operation.sender_pe,
                    'microthread',
                    operation.send_ut_id,
                ),
            }
        )
    return tuple(
        PeResourceOwnership(
            pe=pe,
            resource_kind=kind,
            resource_id=resource_id,
            owner_kind='backend',
            owner=profile.owner,
            roles=profile_roles[(kind, resource_id)],
            schedule_allocatable=True,
        )
        for pe, kind, resource_id in sorted(keys)
    )


def _descriptor_layout(device):
    return DescriptorLayout(
        layout_id=device.descriptor_layout_version,
        record_size_bytes=32,
        alignment_bytes=4,
        storage_scalar_type='u8',
        fields=(
            DescriptorField(
                'abstract_batch_index', 'abstract_batch_index', 0, 'u32le'
            ),
            DescriptorField('epoch', 'epoch', 4, 'u32le'),
            DescriptorField('slot', 'slot', 8, 'u32le'),
            DescriptorField(
                'receiver_rank', 'receiver_rank', 12, 'u32le'
            ),
            DescriptorField(
                'payload_words', 'payload_words', 16, 'u32le'
            ),
            DescriptorField(
                'send_buffer_byte_offset',
                'send_buffer_byte_offset',
                20,
                'u32le',
            ),
            DescriptorField(
                'receive_buffer_byte_offset',
                'receive_buffer_byte_offset',
                24,
                'u32le',
            ),
        ),
    )


def _contract(kind='branch'):
    device, logical, abstract, profile, image = _lower(kind)
    rectangle, ranks = _placement(profile)
    contract = build_device_execution_contract(
        device,
        device_profile=profile,
        image_contract=image,
        contract_id=f'synthetic-{kind}-execution-contract-v1',
        owner=profile.owner,
        compile_rectangle=rectangle,
        rank_coordinates=ranks,
        pe_routes=_pe_routes(device, profile),
        resource_ownership=_resource_ownership(device, profile),
        descriptor_layout=_descriptor_layout(device),
        provenance_digests=(
            NamedDigest(
                'execution-contract-fixture',
                _digest('test_device_execution_contract.py'),
            ),
        ),
    )
    return contract, device, logical, abstract, profile, image


def _verify(fixture):
    contract, device, _, _, profile, image = fixture
    return verify_device_execution_contract(
        contract,
        device_schedule=device,
        device_profile=profile,
        image_contract=image,
    )


def test_contract_is_deterministic_canonical_and_an_explicit_nonclaim() -> None:
    first = _contract()
    second = _contract()
    assert first[0] == second[0]
    report = _verify(first)
    assert report.rank_count == 4
    assert report.pe_route_count == 2
    assert report.descriptor_record_count == 2
    assert report.barrier_stage_count == 1
    assert not report.compiler_binding_verified
    assert not report.simulator_launch_eligible
    payload = encode_device_execution_contract_bytes(first[0])
    assert decode_device_execution_contract_bytes(payload) == first[0]
    assert report.execution_contract_sha256 == device_execution_contract_sha256(
        first[0]
    )
    with pytest.raises(ValueError, match='not canonical'):
        decode_device_execution_contract_bytes(payload + b'\n')


def test_descriptor_binary_codec_is_exact_and_zero_padded() -> None:
    contract, *_ = _contract()
    descriptor = contract.operation_descriptors[0]
    encoded = encode_operation_descriptor_bytes(
        contract.descriptor_layout, descriptor
    )
    values = {item.field_name: item.value for item in descriptor.values}
    assert len(encoded) == 32
    assert int.from_bytes(encoded[0:4], 'little') == values[
        'abstract_batch_index'
    ]
    assert int.from_bytes(encoded[16:20], 'little') == values['payload_words']
    assert encoded[28:32] == b'\x00\x00\x00\x00'
    assert hashlib.sha256(encoded).hexdigest() == descriptor.record_sha256


def test_rank_mapping_outside_compile_rectangle_is_rejected() -> None:
    fixture = _contract()
    contract = fixture[0]
    bad_rank = replace(contract.rank_coordinates[1], fabric_x=10_000)
    mutated = replace(
        contract,
        rank_coordinates=(
            contract.rank_coordinates[0],
            bad_rank,
            *contract.rank_coordinates[2:],
        ),
    )
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='outside the compile rectangle',
    ):
        _verify((mutated, *fixture[1:]))


def test_nonadjacent_fabric_route_is_rejected_independently() -> None:
    fixture = _contract()
    contract = fixture[0]
    moved = replace(contract.rank_coordinates[1], fabric_x=20, fabric_y=31)
    ranks = tuple(
        moved if item.rank == moved.rank else item
        for item in contract.rank_coordinates
    )
    mutated = replace(contract, rank_coordinates=ranks)
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='not adjacent',
    ):
        _verify((mutated, *fixture[1:]))


def test_endpoint_route_mutation_is_rejected() -> None:
    fixture = _contract()
    contract = fixture[0]
    bad_route = replace(contract.pe_routes[0], color_id=3)
    mutated = replace(
        contract, pe_routes=(bad_route, *contract.pe_routes[1:])
    )
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='differs from its operation route tuple',
    ):
        _verify((mutated, *fixture[1:]))


def test_required_resource_cannot_be_marked_nonallocatable() -> None:
    fixture = _contract()
    contract = fixture[0]
    claim = contract.resource_ownership[0]
    mutated_claim = replace(claim, schedule_allocatable=False)
    claims = tuple(
        mutated_claim if item == claim else item
        for item in contract.resource_ownership
    )
    mutated = replace(contract, resource_ownership=claims)
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='operation cannot allocate',
    ):
        _verify((mutated, *fixture[1:]))


def test_import_resource_must_name_a_hashed_image_import() -> None:
    fixture = _contract()
    contract = fixture[0]
    imported = PeResourceOwnership(
        pe=3,
        resource_kind='task',
        resource_id=999,
        owner_kind='import',
        owner='synthetic-memcpy-import',
        roles=('stage',),
        schedule_allocatable=False,
        import_name='missing-import.csl',
    )
    claims = tuple(
        sorted(
            (*contract.resource_ownership, imported),
            key=lambda item: (item.pe, item.resource_kind, item.resource_id),
        )
    )
    mutated = replace(contract, resource_ownership=claims)
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='unhashed import',
    ):
        _verify((mutated, *fixture[1:]))


def test_descriptor_semantic_mutation_fails_even_with_recomputed_digest() -> None:
    fixture = _contract()
    contract = fixture[0]
    record = contract.operation_descriptors[0]
    values = tuple(
        replace(item, value=item.value + 1)
        if item.field_name == 'payload_words'
        else item
        for item in record.values
    )
    digest = hashlib.sha256(
        encode_descriptor_values_bytes(contract.descriptor_layout, values)
    ).hexdigest()
    bad_record = replace(record, values=values, record_sha256=digest)
    records = tuple(
        bad_record if item == record else item
        for item in contract.operation_descriptors
    )
    mutated = replace(contract, operation_descriptors=records)
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='values differ from operation',
    ):
        _verify((mutated, *fixture[1:]))


def test_descriptor_digest_and_table_symbol_are_independently_bound() -> None:
    fixture = _contract()
    contract = fixture[0]
    record = contract.operation_descriptors[0]
    bad_digest = replace(record, record_sha256='0' * 64)
    records = tuple(
        bad_digest if item == record else item
        for item in contract.operation_descriptors
    )
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='record digest binding failed',
    ):
        _verify((replace(contract, operation_descriptors=records), *fixture[1:]))
    bad_symbol = replace(record, table_symbol='wrong_symbol')
    records = tuple(
        bad_symbol if item == record else item
        for item in contract.operation_descriptors
    )
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='table symbol is not storage-bound',
    ):
        _verify((replace(contract, operation_descriptors=records), *fixture[1:]))


def test_descriptor_codec_rejects_width_overflow() -> None:
    contract, *_ = _contract()
    values = tuple(
        replace(item, value=1 << 32)
        if item.field_name == 'payload_words'
        else item
        for item in contract.operation_descriptors[0].values
    )
    with pytest.raises(ValueError, match='exceeds'):
        encode_descriptor_values_bytes(contract.descriptor_layout, values)


def test_aggregate_barrier_rejects_premature_and_duplicate_completion() -> None:
    contract, *_ = _contract()
    stage = contract.barrier_protocol.stages[0]
    premature = (
        BarrierEvent(0, 'arm'),
        BarrierEvent(0, 'issue'),
        BarrierEvent(0, 'send_complete', stage.operation_ids[0]),
        BarrierEvent(0, 'release'),
    )
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='before all sends complete',
    ):
        replay_aggregate_barrier(contract.barrier_protocol, premature)
    duplicate = (
        BarrierEvent(0, 'arm'),
        BarrierEvent(0, 'issue'),
        BarrierEvent(0, 'send_complete', stage.operation_ids[0]),
        BarrierEvent(0, 'send_complete', stage.operation_ids[0]),
    )
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='duplicated',
    ):
        replay_aggregate_barrier(contract.barrier_protocol, duplicate)


def test_aggregate_barrier_membership_is_exact() -> None:
    fixture = _contract()
    contract = fixture[0]
    stage = contract.barrier_protocol.stages[0]
    bad_stage = replace(stage, operation_ids=(stage.operation_ids[0],))
    protocol = replace(contract.barrier_protocol, stages=(bad_stage,))
    mutated = replace(contract, barrier_protocol=protocol)
    with pytest.raises(
        DeviceExecutionContractViolation,
        match='membership differs',
    ):
        _verify((mutated, *fixture[1:]))


def test_canonical_barrier_trace_reaches_completion() -> None:
    contract, *_ = _contract('line')
    trace = canonical_barrier_trace(contract.barrier_protocol)
    assert [event.event for event in trace].count('release') == 2
    replay_aggregate_barrier(contract.barrier_protocol, trace)


def test_empty_schedule_has_an_explicit_terminal_barrier_transition() -> None:
    fixture = _contract('source-only')
    report = _verify(fixture)
    contract = fixture[0]
    assert report.pe_route_count == 0
    assert report.descriptor_record_count == 0
    assert report.barrier_stage_count == 0
    assert canonical_barrier_trace(contract.barrier_protocol) == (
        BarrierEvent(None, 'finish_empty'),
    )
