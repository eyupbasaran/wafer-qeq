"""Deterministic host lowering from verified compiler IR to ProgramBindingV2."""

from __future__ import annotations

from dataclasses import replace

from waferqeq_compiler.device_codec import (
    device_execution_contract_sha256,
    device_profile_sha256,
    device_schedule_sha256,
    image_contract_sha256,
)
from waferqeq_compiler.device_execution import verify_device_execution_contract
from waferqeq_compiler.device_ir import (
    CompiledImageContract,
    DeviceExecutionContract,
    DeviceProgramProfile,
    DeviceSchedule,
    DeviceTransferOperation,
    StorageAllocation,
)
from waferqeq_compiler.device_verify import verify_device_schedule
from waferqeq_compiler.ir import (
    AbstractProfile,
    ScheduleIR,
    abstract_profile_sha256,
    schedule_sha256,
)

from ..abi import (
    ABI_MAGIC,
    ABI_VERSION,
    BUFFER_POISON,
    TERMINAL_POISON,
    TRANSIT_POISON,
    UNUSED_POISON,
    ActionRecord,
    ArenaInitialization,
    ArenaRegion,
    ArenaRegionKind,
    DeviceLogicalContract,
    DeviceProgram,
    Direction,
    LaneCopy,
    LogicalValueBinding,
    PeProgram,
    ProgramHeader,
    ProgramImage,
    ProgramLimits,
    ProvenanceRule,
    StageRecord,
    content_addressed_program_digest,
    content_addressed_program_tag,
)
from .model import (
    OperationBindingV2,
    ProgramBindingV2,
    SourceValueV2,
    StageBindingV2,
    StorageBindingV2,
)


class Descriptor2DV2LoweringError(ValueError):
    """The verified authorities cannot be represented by the phase-1 ABI."""


_DIRECTION = {
    "east": Direction.EAST,
    "west": Direction.WEST,
    "north": Direction.NORTH,
    "south": Direction.SOUTH,
}
_INVERSE = {
    Direction.EAST: Direction.WEST,
    Direction.WEST: Direction.EAST,
    Direction.NORTH: Direction.SOUTH,
    Direction.SOUTH: Direction.NORTH,
}
_REGION_KIND = {
    "resident_value": ArenaRegionKind.RESIDENT,
    "transit_slot": ArenaRegionKind.TRANSIT,
    "terminal_slot": ArenaRegionKind.TERMINAL,
    "pack_buffer": ArenaRegionKind.SEND_BUFFER,
    "receive_buffer": ArenaRegionKind.RECEIVE_BUFFER,
}
_REGION_POISON = {
    ArenaRegionKind.TRANSIT: TRANSIT_POISON,
    ArenaRegionKind.TERMINAL: TERMINAL_POISON,
    ArenaRegionKind.SEND_BUFFER: BUFFER_POISON,
    ArenaRegionKind.RECEIVE_BUFFER: BUFFER_POISON,
}


def _fail(message: str) -> None:
    raise Descriptor2DV2LoweringError(message)


def _word_bytes(profile: DeviceProgramProfile) -> int:
    matches = [
        item.size_bytes
        for item in profile.scalar_types
        if item.name == profile.fabric_scalar_type
    ]
    if len(matches) != 1:
        _fail("fabric scalar type is not uniquely defined")
    return matches[0]


def _word_range(allocation: StorageAllocation, *, word_bytes: int) -> tuple[int, int]:
    if allocation.scalar_type == "u8" and allocation.kind == "descriptor":
        _fail("descriptor storage has no fabric-word arena range")
    if allocation.byte_offset % word_bytes or allocation.size_bytes % word_bytes:
        _fail(f"storage {allocation.storage_id} is not fabric-word aligned")
    if allocation.element_count * word_bytes != allocation.size_bytes:
        _fail(f"storage {allocation.storage_id} has inconsistent scalar size")
    return allocation.byte_offset // word_bytes, allocation.size_bytes // word_bytes


def _correct_direction(
    schedule: ScheduleIR, operation: DeviceTransferOperation
) -> Direction:
    sx, sy = schedule.workload.mesh.coordinates(operation.sender_pe)
    rx, ry = schedule.workload.mesh.coordinates(operation.receiver_pe)
    expected = {
        (1, 0): Direction.EAST,
        (-1, 0): Direction.WEST,
        (0, 1): Direction.SOUTH,
        (0, -1): Direction.NORTH,
    }.get((rx - sx, ry - sy))
    if expected is None:
        _fail(f"operation {operation.operation_id} is not between adjacent PEs")
    actual = _DIRECTION.get(operation.direction)
    if actual is not expected:
        _fail(
            f"operation {operation.operation_id} direction disagrees with "
            "the y-positive-is-SOUTH convention"
        )
    return actual


def _source_map(
    schedule: ScheduleIR, source_values: tuple[SourceValueV2, ...]
) -> dict[int, SourceValueV2]:
    if tuple(sorted(source_values)) != source_values:
        _fail("source values must be canonical")
    values = {item.value_id: item for item in source_values}
    demands = {item.value_id: item for item in schedule.workload.demands}
    if values.keys() != demands.keys():
        _fail("source value IDs differ from workload demand IDs")
    for value_id, demand in demands.items():
        if len(values[value_id].words) != demand.payload_words:
            _fail(f"source value {value_id} has the wrong word count")
    return values


def _storage_token(
    allocation: StorageAllocation,
    *,
    buffer_tokens: dict[str, int],
) -> int:
    if allocation.kind in {"resident_value", "transit_slot", "terminal_slot"}:
        if allocation.value_id is None:
            _fail(f"data storage {allocation.storage_id} has no logical value")
        return allocation.value_id + 1
    try:
        return buffer_tokens[allocation.storage_id]
    except KeyError:
        _fail(f"buffer storage {allocation.storage_id} has no unique operation")


def _build_regions(
    *,
    rank: int,
    allocations: tuple[StorageAllocation, ...],
    arena_words: int,
    word_bytes: int,
    sources: dict[int, SourceValueV2],
    buffer_tokens: dict[str, int],
) -> tuple[tuple[ArenaRegion, ...], tuple[int, ...], tuple[StorageBindingV2, ...]]:
    arena = [UNUSED_POISON] * arena_words
    regions: list[ArenaRegion] = []
    bindings: list[StorageBindingV2] = []
    occupied: set[int] = set()
    for allocation in allocations:
        if allocation.pe != rank or allocation.kind not in _REGION_KIND:
            continue
        begin, count = _word_range(allocation, word_bytes=word_bytes)
        kind = _REGION_KIND[allocation.kind]
        token = _storage_token(allocation, buffer_tokens=buffer_tokens)
        if kind is ArenaRegionKind.RESIDENT:
            if allocation.value_id is None or allocation.value_id not in sources:
                _fail(f"resident storage {allocation.storage_id} has no source words")
            words = sources[allocation.value_id].words
            initialization = ArenaInitialization.SOURCE_INPUT
        else:
            words = (_REGION_POISON[kind],) * count
            initialization = ArenaInitialization.POISON
        if len(words) != count:
            _fail(f"storage {allocation.storage_id} word count disagrees")
        for index in range(begin, begin + count):
            if index in occupied:
                _fail(f"arena storage overlaps on PE {rank}")
            occupied.add(index)
        arena[begin : begin + count] = words
        regions.append(
            ArenaRegion(
                region_id=allocation.storage_id,
                kind=kind,
                value_token=token,
                word_offset=begin,
                initialization=initialization,
                expected_initial_words=words,
            )
        )
        bindings.append(
            StorageBindingV2(
                storage_id=allocation.storage_id,
                pe=rank,
                kind=kind,
                word_offset=begin,
                word_count=count,
                value_token=token,
            )
        )
    regions.sort(key=lambda item: (item.word_offset, item.region_id))
    return tuple(regions), tuple(arena), tuple(bindings)


def _lane_kind(allocation: StorageAllocation) -> ArenaRegionKind:
    try:
        kind = _REGION_KIND[allocation.kind]
    except KeyError:
        _fail(f"lane storage {allocation.storage_id} has unsupported kind")
    if kind in {ArenaRegionKind.SEND_BUFFER, ArenaRegionKind.RECEIVE_BUFFER}:
        _fail(f"lane storage {allocation.storage_id} names a buffer")
    return kind


def _retag(device: DeviceProgram) -> DeviceProgram:
    untagged = replace(
        device,
        pe_programs=tuple(
            replace(
                program,
                image=replace(
                    program.image,
                    header=replace(program.image.header, program_tag=(0, 0, 0, 0)),
                ),
            )
            for program in device.pe_programs
        ),
    )
    tag = content_addressed_program_tag(untagged)
    return replace(
        untagged,
        pe_programs=tuple(
            replace(
                program,
                image=replace(
                    program.image,
                    header=replace(program.image.header, program_tag=tag),
                ),
            )
            for program in untagged.pe_programs
        ),
    )


def lower_descriptor_program_v2(
    logical_schedule: ScheduleIR,
    *,
    abstract_profile: AbstractProfile,
    device_profile: DeviceProgramProfile,
    image_contract: CompiledImageContract,
    device_schedule: DeviceSchedule,
    execution_contract: DeviceExecutionContract,
    source_values: tuple[SourceValueV2, ...],
) -> ProgramBindingV2:
    """Build the deterministic, content-addressed phase-1 host program."""

    try:
        verify_device_schedule(
            device_schedule,
            logical_schedule=logical_schedule,
            abstract_profile=abstract_profile,
            device_profile=device_profile,
            image_contract=image_contract,
            allow_synthetic_test_fixture=True,
        )
        verify_device_execution_contract(
            execution_contract,
            device_schedule=device_schedule,
            device_profile=device_profile,
            image_contract=image_contract,
        )
    except ValueError as error:
        _fail(f"input authority verification failed: {error}")

    sources = _source_map(logical_schedule, source_values)
    word_bytes = _word_bytes(device_profile)
    for allocation in device_schedule.storage_allocations:
        if allocation.kind in _REGION_KIND:
            if allocation.scalar_type != device_profile.fabric_scalar_type:
                _fail(f"storage {allocation.storage_id} is not in the fabric scalar")
            _word_range(allocation, word_bytes=word_bytes)
        elif allocation.kind != "descriptor":
            _fail(f"unsupported storage kind {allocation.kind!r}")

    stages = execution_contract.barrier_protocol.stages
    if not stages:
        _fail("phase 1 requires at least one explicit aggregate-barrier stage")
    operation_to_stage: dict[str, int] = {}
    for stage in stages:
        for operation_id in stage.operation_ids:
            if operation_id in operation_to_stage:
                _fail(f"operation {operation_id} appears in two barrier stages")
            operation_to_stage[operation_id] = stage.stage_index
    if operation_to_stage.keys() != {
        item.operation_id for item in device_schedule.operations
    }:
        _fail("barrier operation membership differs from the device schedule")

    allocations = {
        item.storage_id: item for item in device_schedule.storage_allocations
    }
    descriptors = {
        item.operation_id: item for item in execution_contract.operation_descriptors
    }
    buffer_tokens: dict[str, int] = {}
    correct_directions: dict[str, Direction] = {}
    for operation in device_schedule.operations:
        token = operation.abstract_batch_index + 1
        correct_directions[operation.operation_id] = _correct_direction(
            logical_schedule, operation
        )
        for storage_id in (
            operation.send_buffer_storage_id,
            operation.receive_buffer_storage_id,
        ):
            prior = buffer_tokens.setdefault(storage_id, token)
            if prior != token:
                _fail(f"buffer {storage_id} is shared by distinct operations")

    relevant_allocations = tuple(
        item
        for item in device_schedule.storage_allocations
        if item.kind in _REGION_KIND
    )
    ends = [
        _word_range(item, word_bytes=word_bytes)[0]
        + _word_range(item, word_bytes=word_bytes)[1]
        for item in relevant_allocations
    ]
    arena_words = max(ends, default=0)
    if arena_words <= 0 or arena_words > (1 << 15):
        _fail("arena does not fit the positive signed-i16 ABI envelope")

    stage_bindings = tuple(
        StageBindingV2(
            stage_index=stage.stage_index,
            epoch=stage.epoch,
            slot=stage.slot,
            operation_ids=stage.operation_ids,
        )
        for stage in stages
    )
    operation_bindings: list[OperationBindingV2] = []
    for operation in device_schedule.operations:
        descriptor = descriptors.get(operation.operation_id)
        if descriptor is None:
            _fail(f"operation {operation.operation_id} has no descriptor binding")
        operation_bindings.append(
            OperationBindingV2(
                operation_id=operation.operation_id,
                abstract_batch_index=operation.abstract_batch_index,
                operation_token=operation.abstract_batch_index + 1,
                stage_index=operation_to_stage[operation.operation_id],
                sender_rank=operation.sender_pe,
                receiver_rank=operation.receiver_pe,
                direction=correct_directions[operation.operation_id],
                send_buffer_storage_id=operation.send_buffer_storage_id,
                receive_buffer_storage_id=operation.receive_buffer_storage_id,
                descriptor_storage_id=operation.descriptor_storage_id,
                descriptor_record_sha256=descriptor.record_sha256,
                value_tokens=tuple(lane.value_id + 1 for lane in operation.pack_lanes),
            )
        )

    send_by_rank_stage: dict[tuple[int, int], list[DeviceTransferOperation]] = {}
    receive_by_rank_stage: dict[tuple[int, int], list[DeviceTransferOperation]] = {}
    for operation in device_schedule.operations:
        stage_index = operation_to_stage[operation.operation_id]
        send_by_rank_stage.setdefault((operation.sender_pe, stage_index), []).append(
            operation
        )
        receive_by_rank_stage.setdefault(
            (operation.receiver_pe, stage_index), []
        ).append(operation)
    for table in (send_by_rank_stage, receive_by_rank_stage):
        for values in table.values():
            values.sort(key=lambda item: item.abstract_batch_index)

    pe_programs: list[PeProgram] = []
    all_storage_bindings: list[StorageBindingV2] = []
    rank_count = logical_schedule.workload.mesh.pe_count
    for rank in range(rank_count):
        regions, initial_arena, storage_bindings = _build_regions(
            rank=rank,
            allocations=relevant_allocations,
            arena_words=arena_words,
            word_bytes=word_bytes,
            sources=sources,
            buffer_tokens=buffer_tokens,
        )
        all_storage_bindings.extend(storage_bindings)
        send_actions: list[ActionRecord] = []
        receive_actions: list[ActionRecord] = []
        send_lanes: list[LaneCopy] = []
        receive_lanes: list[LaneCopy] = []
        stage_records: list[StageRecord] = []
        for stage in stages:
            send_begin = len(send_actions)
            receive_begin = len(receive_actions)
            for operation in send_by_rank_stage.get((rank, stage.stage_index), []):
                send_buffer = allocations[operation.send_buffer_storage_id]
                buffer_offset, _ = _word_range(send_buffer, word_bytes=word_bytes)
                lane_begin = len(send_lanes)
                for lane in operation.pack_lanes:
                    source = allocations[lane.source_storage_id]
                    source_offset, _ = _word_range(source, word_bytes=word_bytes)
                    send_lanes.append(
                        LaneCopy(
                            value_token=lane.value_id + 1,
                            buffer_word_offset=lane.batch_word_offset,
                            local_word_offset=source_offset + lane.source_word_offset,
                            word_count=lane.word_count,
                            storage_kind=_lane_kind(source),
                        )
                    )
                send_actions.append(
                    ActionRecord(
                        operation_token=operation.abstract_batch_index + 1,
                        stage_index=stage.stage_index,
                        peer_rank=operation.receiver_pe,
                        direction=correct_directions[operation.operation_id],
                        payload_words=operation.payload_words,
                        buffer_word_offset=buffer_offset,
                        lane_begin=lane_begin,
                        lane_count=len(operation.pack_lanes),
                    )
                )
            for operation in receive_by_rank_stage.get((rank, stage.stage_index), []):
                receive_buffer = allocations[operation.receive_buffer_storage_id]
                buffer_offset, _ = _word_range(receive_buffer, word_bytes=word_bytes)
                lane_begin = len(receive_lanes)
                for lane in operation.pack_lanes:
                    destination = allocations[lane.destination_storage_id]
                    destination_offset, _ = _word_range(
                        destination, word_bytes=word_bytes
                    )
                    receive_lanes.append(
                        LaneCopy(
                            value_token=lane.value_id + 1,
                            buffer_word_offset=lane.batch_word_offset,
                            local_word_offset=destination_offset
                            + lane.destination_word_offset,
                            word_count=lane.word_count,
                            storage_kind=_lane_kind(destination),
                        )
                    )
                receive_actions.append(
                    ActionRecord(
                        operation_token=operation.abstract_batch_index + 1,
                        stage_index=stage.stage_index,
                        peer_rank=operation.sender_pe,
                        direction=_INVERSE[correct_directions[operation.operation_id]],
                        payload_words=operation.payload_words,
                        buffer_word_offset=buffer_offset,
                        lane_begin=lane_begin,
                        lane_count=len(operation.pack_lanes),
                    )
                )
            stage_records.append(
                StageRecord(
                    epoch=stage.epoch,
                    slot=stage.slot,
                    send_begin=send_begin,
                    send_count=len(send_actions) - send_begin,
                    receive_begin=receive_begin,
                    receive_count=len(receive_actions) - receive_begin,
                )
            )
        pe_programs.append(
            PeProgram(
                image=ProgramImage(
                    header=ProgramHeader(
                        magic=ABI_MAGIC,
                        version=ABI_VERSION,
                        rank=rank,
                        rank_count=rank_count,
                        stage_count=len(stage_records),
                        send_action_count=len(send_actions),
                        receive_action_count=len(receive_actions),
                        send_lane_count=len(send_lanes),
                        receive_lane_count=len(receive_lanes),
                        arena_words=arena_words,
                        trace_capacity=0,
                        flags=0,
                        program_tag=(0, 0, 0, 0),
                    ),
                    stages=tuple(stage_records),
                    send_actions=tuple(send_actions),
                    receive_actions=tuple(receive_actions),
                    send_lanes=tuple(send_lanes),
                    receive_lanes=tuple(receive_lanes),
                ),
                arena_regions=regions,
                initial_arena=initial_arena,
            )
        )

    max_send_actions = max(len(item.image.send_actions) for item in pe_programs)
    max_receive_actions = max(len(item.image.receive_actions) for item in pe_programs)
    max_send_lanes = max(len(item.image.send_lanes) for item in pe_programs)
    max_receive_lanes = max(len(item.image.receive_lanes) for item in pe_programs)
    max_trace = max(
        1
        + len(item.image.stages) * 5
        + 2 * (len(item.image.send_actions) + len(item.image.receive_actions))
        for item in pe_programs
    )
    limits = ProgramLimits(
        rank_count=rank_count,
        max_stages=max(1, len(stages)),
        max_send_actions_per_pe=max(1, max_send_actions),
        max_receive_actions_per_pe=max(1, max_receive_actions),
        max_send_lanes_per_pe=max(1, max_send_lanes),
        max_receive_lanes_per_pe=max(1, max_receive_lanes),
        arena_words=arena_words,
        max_payload_words=device_profile.max_payload_words,
        max_trace_events=max_trace,
    )
    pe_programs = [
        replace(
            item,
            image=replace(
                item.image,
                header=replace(item.image.header, trace_capacity=max_trace),
            ),
        )
        for item in pe_programs
    ]

    roots = tuple(
        sorted(
            LogicalValueBinding(
                rank=item.pe,
                value_token=_storage_token(item, buffer_tokens=buffer_tokens),
                local_word_offset=_word_range(item, word_bytes=word_bytes)[0],
                word_count=_word_range(item, word_bytes=word_bytes)[1],
            )
            for item in relevant_allocations
            if item.kind == "resident_value"
        )
    )
    terminals = tuple(
        sorted(
            LogicalValueBinding(
                rank=item.pe,
                value_token=_storage_token(item, buffer_tokens=buffer_tokens),
                local_word_offset=_word_range(item, word_bytes=word_bytes)[0],
                word_count=_word_range(item, word_bytes=word_bytes)[1],
            )
            for item in relevant_allocations
            if item.kind == "terminal_slot"
        )
    )
    if not roots or not terminals:
        _fail("phase 1 requires explicit roots and remote terminal destinations")
    device = DeviceProgram(
        name=f"descriptor-2d-v2:{device_schedule_sha256(device_schedule)[:16]}",
        mesh_width=logical_schedule.workload.mesh.width,
        mesh_height=logical_schedule.workload.mesh.height,
        limits=limits,
        pe_programs=tuple(pe_programs),
        logical_contract=DeviceLogicalContract(
            contract_id=f"{execution_contract.contract_id}:descriptor-2d-v2",
            allowed_root_sources=roots,
            required_terminal_destinations=terminals,
            send_provenance_rule=ProvenanceRule.ROOT_OR_STRICTLY_EARLIER_RECEIVE,
        ),
    )
    device = _retag(device)
    device_digest = content_addressed_program_digest(device)
    return ProgramBindingV2(
        logical_schedule_sha256=schedule_sha256(logical_schedule),
        abstract_profile_sha256=abstract_profile_sha256(abstract_profile),
        device_profile_sha256=device_profile_sha256(device_profile),
        image_contract_sha256=image_contract_sha256(image_contract),
        device_schedule_sha256=device_schedule_sha256(device_schedule),
        execution_contract_sha256=device_execution_contract_sha256(execution_contract),
        source_values=source_values,
        storage_bindings=tuple(sorted(all_storage_bindings)),
        stage_bindings=stage_bindings,
        operation_bindings=tuple(sorted(operation_bindings)),
        device_program=device,
        device_program_sha256=device_digest,
    )
