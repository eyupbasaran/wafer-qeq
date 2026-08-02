"""Independent verification and deterministic replay for ProgramBindingV2."""

from __future__ import annotations

from dataclasses import dataclass, replace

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
    ProvenanceRule,
    StageRecord,
    content_addressed_program_digest,
    content_addressed_program_tag,
)
from ..replay import TraceEvent, TraceKind, replay_device_program
from ..verify import verify_device_program
from .model import (
    OperationBindingV2,
    ProgramBindingV2,
    StageBindingV2,
    StorageBindingV2,
    program_binding_sha256,
)


class Descriptor2DV2VerificationError(ValueError):
    """An independently reconstructed v2 invariant did not hold."""


@dataclass(frozen=True, slots=True)
class ReplayTransferV2:
    stage_index: int
    operation_token: int
    sender_rank: int
    receiver_rank: int
    payload: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class BarrierSnapshotV2:
    stage_index: int
    arenas: tuple[tuple[int, ...], ...]


@dataclass(frozen=True, slots=True)
class ReplayResultV2:
    binding_sha256: str
    transfers: tuple[ReplayTransferV2, ...]
    barrier_snapshots: tuple[BarrierSnapshotV2, ...]
    trace_by_rank: tuple[tuple[TraceEvent, ...], ...]
    final_arenas: tuple[tuple[int, ...], ...]
    terminal_bindings_verified: int


@dataclass(frozen=True, slots=True)
class VerificationReportV2:
    binding_sha256: str
    device_program_sha256: str
    rank_count: int
    stage_count: int
    operation_count: int
    logical_value_count: int
    storage_binding_count: int
    packed_lane_count: int
    barrier_snapshot_count: int
    terminal_binding_count: int
    device_schedule_verified: bool
    execution_contract_verified: bool
    legacy_structural_shadow_verified: bool
    replay_verified: bool
    compiler_binding_verified: bool = False
    fabric_simulator_executed: bool = False
    simulator_launch_eligible: bool = False
    performance_claim_eligible: bool = False


_U32_MAX = (1 << 32) - 1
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
_POISON = {
    ArenaRegionKind.TRANSIT: TRANSIT_POISON,
    ArenaRegionKind.TERMINAL: TERMINAL_POISON,
    ArenaRegionKind.SEND_BUFFER: BUFFER_POISON,
    ArenaRegionKind.RECEIVE_BUFFER: BUFFER_POISON,
}


def _fail(message: str) -> None:
    raise Descriptor2DV2VerificationError(message)


def _u32(name: str, value: object, *, positive: bool = False) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        _fail(f"{name} must be an integer")
    lower = 1 if positive else 0
    if value < lower or value > _U32_MAX:
        _fail(f"{name} is outside its u32 envelope")
    return value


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
    if allocation.byte_offset % word_bytes or allocation.size_bytes % word_bytes:
        _fail(f"storage {allocation.storage_id} is not fabric-word aligned")
    if allocation.element_count * word_bytes != allocation.size_bytes:
        _fail(f"storage {allocation.storage_id} has inconsistent scalar width")
    return allocation.byte_offset // word_bytes, allocation.size_bytes // word_bytes


def _direction(logical: ScheduleIR, operation: DeviceTransferOperation) -> Direction:
    sx, sy = logical.workload.mesh.coordinates(operation.sender_pe)
    rx, ry = logical.workload.mesh.coordinates(operation.receiver_pe)
    expected = {
        (1, 0): Direction.EAST,
        (-1, 0): Direction.WEST,
        (0, 1): Direction.SOUTH,
        (0, -1): Direction.NORTH,
    }.get((rx - sx, ry - sy))
    if expected is None:
        _fail(f"operation {operation.operation_id} is not a mesh neighbor")
    if _DIRECTION.get(operation.direction) is not expected:
        _fail(f"operation {operation.operation_id} violates y-positive-is-SOUTH")
    return expected


def _retag(device: DeviceProgram) -> DeviceProgram:
    zero = replace(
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
    tag = content_addressed_program_tag(zero)
    return replace(
        zero,
        pe_programs=tuple(
            replace(
                program,
                image=replace(
                    program.image,
                    header=replace(program.image.header, program_tag=tag),
                ),
            )
            for program in zero.pe_programs
        ),
    )


def _structural_shadow(device: DeviceProgram) -> DeviceProgram:
    """Adapt only identities/directions for the frozen v1 structural checker.

    The legacy checker uses the opposite vertical naming convention and gives a
    packed buffer a single logical-value token.  The original program is checked
    independently before this shadow is made.  Normalizing every value token to
    one preserves table ranges, payload bytes, causality, poison, and barriers
    while avoiding any claim that the legacy checker established v2 semantics.
    """

    def shadow_direction(direction: Direction) -> Direction:
        if direction is Direction.NORTH:
            return Direction.SOUTH
        if direction is Direction.SOUTH:
            return Direction.NORTH
        return direction

    programs = []
    for program in device.pe_programs:
        image = program.image
        programs.append(
            replace(
                program,
                image=replace(
                    image,
                    send_actions=tuple(
                        replace(
                            action,
                            direction=shadow_direction(action.direction),
                        )
                        for action in image.send_actions
                    ),
                    receive_actions=tuple(
                        replace(
                            action,
                            direction=shadow_direction(action.direction),
                        )
                        for action in image.receive_actions
                    ),
                    send_lanes=tuple(
                        replace(lane, value_token=1) for lane in image.send_lanes
                    ),
                    receive_lanes=tuple(
                        replace(lane, value_token=1) for lane in image.receive_lanes
                    ),
                ),
                arena_regions=tuple(
                    replace(region, value_token=1) for region in program.arena_regions
                ),
            )
        )
    contract = device.logical_contract
    shadow = replace(
        device,
        pe_programs=tuple(programs),
        logical_contract=replace(
            contract,
            allowed_root_sources=tuple(
                replace(item, value_token=1) for item in contract.allowed_root_sources
            ),
            required_terminal_destinations=tuple(
                replace(item, value_token=1)
                for item in contract.required_terminal_destinations
            ),
        ),
    )
    return _retag(shadow)


def _verify_authority_hashes(
    binding: ProgramBindingV2,
    *,
    logical: ScheduleIR,
    abstract: AbstractProfile,
    profile: DeviceProgramProfile,
    image: CompiledImageContract,
    schedule: DeviceSchedule,
    contract: DeviceExecutionContract,
) -> None:
    expected = {
        "logical_schedule_sha256": schedule_sha256(logical),
        "abstract_profile_sha256": abstract_profile_sha256(abstract),
        "device_profile_sha256": device_profile_sha256(profile),
        "image_contract_sha256": image_contract_sha256(image),
        "device_schedule_sha256": device_schedule_sha256(schedule),
        "execution_contract_sha256": device_execution_contract_sha256(contract),
    }
    for name, digest in expected.items():
        if getattr(binding, name) != digest:
            _fail(f"stale or foreign {name}")
    try:
        current_program_digest = content_addressed_program_digest(
            binding.device_program
        )
        expected_tag = content_addressed_program_tag(binding.device_program)
    except ValueError as error:
        _fail(f"device program cannot be content-addressed: {error}")
    if binding.device_program_sha256 != current_program_digest:
        _fail("stale device_program_sha256")
    tags = {
        item.image.header.program_tag for item in binding.device_program.pe_programs
    }
    if tags != {expected_tag}:
        _fail("device program tag is stale or inconsistent")


def _verify_source_values(
    binding: ProgramBindingV2, logical: ScheduleIR
) -> dict[int, tuple[int, ...]]:
    actual = {item.value_id: item.words for item in binding.source_values}
    demands = {item.value_id: item for item in logical.workload.demands}
    if actual.keys() != demands.keys():
        _fail("source value identities differ from workload demands")
    for value_id, words in actual.items():
        if len(words) != demands[value_id].payload_words:
            _fail(f"source value {value_id} has the wrong word count")
    return actual


def _verify_program_mapping(
    binding: ProgramBindingV2,
    *,
    logical: ScheduleIR,
    profile: DeviceProgramProfile,
    schedule: DeviceSchedule,
    contract: DeviceExecutionContract,
    source_words: dict[int, tuple[int, ...]],
) -> int:
    device = binding.device_program
    mesh = logical.workload.mesh
    if (device.mesh_width, device.mesh_height) != (mesh.width, mesh.height):
        _fail("device mesh differs from the logical schedule")
    if len(device.pe_programs) != mesh.pe_count:
        _fail("device rank count differs from the logical mesh")
    word_bytes = _word_bytes(profile)
    allocations = {item.storage_id: item for item in schedule.storage_allocations}
    relevant = tuple(
        item for item in schedule.storage_allocations if item.kind in _REGION_KIND
    )
    if any(
        item.kind not in _REGION_KIND and item.kind != "descriptor"
        for item in schedule.storage_allocations
    ):
        _fail("device schedule contains unsupported storage")
    for item in relevant:
        if item.scalar_type != profile.fabric_scalar_type:
            _fail(f"storage {item.storage_id} is not a fabric-word allocation")
    arena_words = max(
        (
            _word_range(item, word_bytes=word_bytes)[0]
            + _word_range(item, word_bytes=word_bytes)[1]
            for item in relevant
        ),
        default=0,
    )
    if arena_words <= 0 or arena_words > (1 << 15):
        _fail("arena exceeds the signed-i16 envelope")

    stage_by_operation: dict[str, int] = {}
    expected_stage_bindings = []
    for stage in contract.barrier_protocol.stages:
        expected_stage_bindings.append(
            StageBindingV2(
                stage_index=stage.stage_index,
                epoch=stage.epoch,
                slot=stage.slot,
                operation_ids=stage.operation_ids,
            )
        )
        for operation_id in stage.operation_ids:
            if operation_id in stage_by_operation:
                _fail("barrier duplicates an operation")
            stage_by_operation[operation_id] = stage.stage_index
    if binding.stage_bindings != tuple(expected_stage_bindings):
        _fail("stage/barrier binding mismatch")
    if set(stage_by_operation) != {item.operation_id for item in schedule.operations}:
        _fail("barrier membership differs from the operation ledger")

    descriptors = {item.operation_id: item for item in contract.operation_descriptors}
    operation_tokens: dict[str, int] = {}
    direction_by_operation: dict[str, Direction] = {}
    buffer_tokens: dict[str, int] = {}
    expected_operation_bindings = []
    for operation in schedule.operations:
        token = operation.abstract_batch_index + 1
        operation_tokens[operation.operation_id] = token
        direction = _direction(logical, operation)
        direction_by_operation[operation.operation_id] = direction
        descriptor = descriptors.get(operation.operation_id)
        if descriptor is None:
            _fail(f"operation {operation.operation_id} lacks a descriptor")
        expected_operation_bindings.append(
            OperationBindingV2(
                operation_id=operation.operation_id,
                abstract_batch_index=operation.abstract_batch_index,
                operation_token=token,
                stage_index=stage_by_operation[operation.operation_id],
                sender_rank=operation.sender_pe,
                receiver_rank=operation.receiver_pe,
                direction=direction,
                send_buffer_storage_id=operation.send_buffer_storage_id,
                receive_buffer_storage_id=operation.receive_buffer_storage_id,
                descriptor_storage_id=operation.descriptor_storage_id,
                descriptor_record_sha256=descriptor.record_sha256,
                value_tokens=tuple(lane.value_id + 1 for lane in operation.pack_lanes),
            )
        )
        for storage_id in (
            operation.send_buffer_storage_id,
            operation.receive_buffer_storage_id,
        ):
            prior = buffer_tokens.setdefault(storage_id, token)
            if prior != token:
                _fail("one buffer is bound to multiple operation tokens")
    if binding.operation_bindings != tuple(sorted(expected_operation_bindings)):
        _fail("operation token, descriptor, endpoint, or stage mapping differs")

    def storage_token(item: StorageAllocation) -> int:
        if item.kind in {"resident_value", "transit_slot", "terminal_slot"}:
            if item.value_id is None:
                _fail(f"data storage {item.storage_id} lacks a value identity")
            return item.value_id + 1
        try:
            return buffer_tokens[item.storage_id]
        except KeyError:
            _fail(f"buffer {item.storage_id} lacks an operation identity")

    expected_storage_bindings = tuple(
        sorted(
            StorageBindingV2(
                storage_id=item.storage_id,
                pe=item.pe,
                kind=_REGION_KIND[item.kind],
                word_offset=_word_range(item, word_bytes=word_bytes)[0],
                word_count=_word_range(item, word_bytes=word_bytes)[1],
                value_token=storage_token(item),
            )
            for item in relevant
        )
    )
    if binding.storage_bindings != expected_storage_bindings:
        _fail("storage-to-arena mapping differs from DeviceSchedule")

    expected_roots = []
    expected_terminals = []
    for item in relevant:
        begin, count = _word_range(item, word_bytes=word_bytes)
        logical_binding = LogicalValueBinding(
            rank=item.pe,
            value_token=storage_token(item),
            local_word_offset=begin,
            word_count=count,
        )
        if item.kind == "resident_value":
            expected_roots.append(logical_binding)
        elif item.kind == "terminal_slot":
            expected_terminals.append(logical_binding)
    expected_contract = DeviceLogicalContract(
        contract_id=f"{contract.contract_id}:descriptor-2d-v2",
        allowed_root_sources=tuple(sorted(expected_roots)),
        required_terminal_destinations=tuple(sorted(expected_terminals)),
        send_provenance_rule=ProvenanceRule.ROOT_OR_STRICTLY_EARLIER_RECEIVE,
    )
    if device.logical_contract != expected_contract:
        _fail("logical source/terminal contract differs")

    send_by_stage: dict[tuple[int, int], list[DeviceTransferOperation]] = {}
    receive_by_stage: dict[tuple[int, int], list[DeviceTransferOperation]] = {}
    for operation in schedule.operations:
        stage_index = stage_by_operation[operation.operation_id]
        send_by_stage.setdefault((operation.sender_pe, stage_index), []).append(
            operation
        )
        receive_by_stage.setdefault((operation.receiver_pe, stage_index), []).append(
            operation
        )
    for table in (send_by_stage, receive_by_stage):
        for values in table.values():
            values.sort(key=lambda item: item.abstract_batch_index)

    packed_lane_count = 0
    for rank, pe_program in enumerate(device.pe_programs):
        image_program = pe_program.image
        header = image_program.header
        for name, value in (
            ("rank", header.rank),
            ("rank_count", header.rank_count),
            ("stage_count", header.stage_count),
            ("send_action_count", header.send_action_count),
            ("receive_action_count", header.receive_action_count),
            ("send_lane_count", header.send_lane_count),
            ("receive_lane_count", header.receive_lane_count),
            ("arena_words", header.arena_words),
            ("trace_capacity", header.trace_capacity),
        ):
            _u32(f"PE {rank} header {name}", value)
        if header.magic != ABI_MAGIC or header.version != ABI_VERSION:
            _fail(f"PE {rank} has an unsupported ABI header")
        if header.rank != rank or header.rank_count != mesh.pe_count:
            _fail(f"PE {rank} header rank mapping differs")
        if header.flags != 0 or header.arena_words != arena_words:
            _fail(f"PE {rank} header envelope differs")

        expected_regions: list[ArenaRegion] = []
        expected_arena = [UNUSED_POISON] * arena_words
        occupied: set[int] = set()
        for item in relevant:
            if item.pe != rank:
                continue
            begin, count = _word_range(item, word_bytes=word_bytes)
            kind = _REGION_KIND[item.kind]
            token = storage_token(item)
            if kind is ArenaRegionKind.RESIDENT:
                if item.value_id is None or item.value_id not in source_words:
                    _fail(f"resident {item.storage_id} lacks source words")
                words = source_words[item.value_id]
                initialization = ArenaInitialization.SOURCE_INPUT
            else:
                words = (_POISON[kind],) * count
                initialization = ArenaInitialization.POISON
            for index in range(begin, begin + count):
                if index in occupied:
                    _fail(f"storage overlap on PE {rank}")
                occupied.add(index)
            expected_arena[begin : begin + count] = words
            expected_regions.append(
                ArenaRegion(
                    region_id=item.storage_id,
                    kind=kind,
                    value_token=token,
                    word_offset=begin,
                    initialization=initialization,
                    expected_initial_words=words,
                )
            )
        expected_regions.sort(key=lambda item: (item.word_offset, item.region_id))
        if pe_program.arena_regions != tuple(expected_regions):
            _fail(f"PE {rank} arena region mapping differs")
        if pe_program.initial_arena != tuple(expected_arena):
            _fail(f"PE {rank} arena initialization or poison differs")

        expected_send_actions: list[ActionRecord] = []
        expected_receive_actions: list[ActionRecord] = []
        expected_send_lanes: list[LaneCopy] = []
        expected_receive_lanes: list[LaneCopy] = []
        expected_stages: list[StageRecord] = []
        for stage in contract.barrier_protocol.stages:
            send_begin = len(expected_send_actions)
            receive_begin = len(expected_receive_actions)
            for operation in send_by_stage.get((rank, stage.stage_index), []):
                buffer_begin, _ = _word_range(
                    allocations[operation.send_buffer_storage_id],
                    word_bytes=word_bytes,
                )
                lane_begin = len(expected_send_lanes)
                for lane in operation.pack_lanes:
                    source = allocations[lane.source_storage_id]
                    local_begin, _ = _word_range(source, word_bytes=word_bytes)
                    expected_send_lanes.append(
                        LaneCopy(
                            value_token=lane.value_id + 1,
                            buffer_word_offset=lane.batch_word_offset,
                            local_word_offset=local_begin + lane.source_word_offset,
                            word_count=lane.word_count,
                            storage_kind=_REGION_KIND[source.kind],
                        )
                    )
                expected_send_actions.append(
                    ActionRecord(
                        operation_token=operation_tokens[operation.operation_id],
                        stage_index=stage.stage_index,
                        peer_rank=operation.receiver_pe,
                        direction=direction_by_operation[operation.operation_id],
                        payload_words=operation.payload_words,
                        buffer_word_offset=buffer_begin,
                        lane_begin=lane_begin,
                        lane_count=len(operation.pack_lanes),
                    )
                )
            for operation in receive_by_stage.get((rank, stage.stage_index), []):
                buffer_begin, _ = _word_range(
                    allocations[operation.receive_buffer_storage_id],
                    word_bytes=word_bytes,
                )
                lane_begin = len(expected_receive_lanes)
                for lane in operation.pack_lanes:
                    destination = allocations[lane.destination_storage_id]
                    local_begin, _ = _word_range(destination, word_bytes=word_bytes)
                    expected_receive_lanes.append(
                        LaneCopy(
                            value_token=lane.value_id + 1,
                            buffer_word_offset=lane.batch_word_offset,
                            local_word_offset=local_begin
                            + lane.destination_word_offset,
                            word_count=lane.word_count,
                            storage_kind=_REGION_KIND[destination.kind],
                        )
                    )
                expected_receive_actions.append(
                    ActionRecord(
                        operation_token=operation_tokens[operation.operation_id],
                        stage_index=stage.stage_index,
                        peer_rank=operation.sender_pe,
                        direction=_INVERSE[
                            direction_by_operation[operation.operation_id]
                        ],
                        payload_words=operation.payload_words,
                        buffer_word_offset=buffer_begin,
                        lane_begin=lane_begin,
                        lane_count=len(operation.pack_lanes),
                    )
                )
            expected_stages.append(
                StageRecord(
                    epoch=stage.epoch,
                    slot=stage.slot,
                    send_begin=send_begin,
                    send_count=len(expected_send_actions) - send_begin,
                    receive_begin=receive_begin,
                    receive_count=len(expected_receive_actions) - receive_begin,
                )
            )
        if image_program.stages != tuple(expected_stages):
            _fail(f"PE {rank} stage/barrier table mismatch")
        if image_program.send_actions != tuple(expected_send_actions):
            _fail(f"PE {rank} send peer/direction/token/buffer mapping differs")
        if image_program.receive_actions != tuple(expected_receive_actions):
            _fail(f"PE {rank} receive peer/direction/token/buffer mapping differs")
        if image_program.send_lanes != tuple(expected_send_lanes):
            _fail(f"PE {rank} send lane/value mapping or overlap differs")
        if image_program.receive_lanes != tuple(expected_receive_lanes):
            _fail(f"PE {rank} receive lane/value mapping or overlap differs")
        packed_lane_count += len(expected_send_lanes)

        for action, lanes in (
            *(
                (
                    action,
                    image_program.send_lanes[
                        action.lane_begin : action.lane_begin + action.lane_count
                    ],
                )
                for action in image_program.send_actions
            ),
            *(
                (
                    action,
                    image_program.receive_lanes[
                        action.lane_begin : action.lane_begin + action.lane_count
                    ],
                )
                for action in image_program.receive_actions
            ),
        ):
            for name, value in (
                ("operation token", action.operation_token),
                ("stage index", action.stage_index),
                ("peer rank", action.peer_rank),
                ("payload words", action.payload_words),
                ("buffer offset", action.buffer_word_offset),
                ("lane begin", action.lane_begin),
                ("lane count", action.lane_count),
            ):
                _u32(
                    name,
                    value,
                    positive=name in {"operation token", "payload words", "lane count"},
                )
            if (
                action.payload_words > profile.max_payload_words
                or action.payload_words > 0xFFFF
            ):
                _fail("action payload overflows the supported envelope")
            if action.buffer_word_offset + action.payload_words > arena_words:
                _fail("action buffer overflows the arena")
            coverage = [0] * action.payload_words
            for lane in lanes:
                if lane.buffer_word_offset + lane.word_count > action.payload_words:
                    _fail("lane overflows its packed buffer")
                for index in range(
                    lane.buffer_word_offset,
                    lane.buffer_word_offset + lane.word_count,
                ):
                    coverage[index] += 1
            if any(count != 1 for count in coverage):
                _fail("packed lanes overlap or leave a buffer gap")

        expected_trace = (
            1
            + len(expected_stages) * 5
            + 2 * (len(expected_send_actions) + len(expected_receive_actions))
        )
        if header.trace_capacity < expected_trace:
            _fail(f"PE {rank} trace capacity is undersized")

    limits = device.limits
    expected_maxima = (
        max(len(item.image.send_actions) for item in device.pe_programs),
        max(len(item.image.receive_actions) for item in device.pe_programs),
        max(len(item.image.send_lanes) for item in device.pe_programs),
        max(len(item.image.receive_lanes) for item in device.pe_programs),
    )
    expected_trace = max(
        item.image.header.trace_capacity for item in device.pe_programs
    )
    if (
        limits.rank_count != mesh.pe_count
        or limits.max_stages != max(1, len(contract.barrier_protocol.stages))
        or limits.max_send_actions_per_pe != max(1, expected_maxima[0])
        or limits.max_receive_actions_per_pe != max(1, expected_maxima[1])
        or limits.max_send_lanes_per_pe != max(1, expected_maxima[2])
        or limits.max_receive_lanes_per_pe != max(1, expected_maxima[3])
        or limits.arena_words != arena_words
        or limits.max_payload_words != profile.max_payload_words
        or limits.max_trace_events != expected_trace
    ):
        _fail("program limits differ from the exact derived envelope")
    return packed_lane_count


def _replay(
    binding: ProgramBindingV2,
) -> ReplayResultV2:
    device = binding.device_program
    arenas = [list(item.initial_arena) for item in device.pe_programs]
    transfers: list[ReplayTransferV2] = []
    snapshots: list[BarrierSnapshotV2] = []
    traces: list[list[TraceEvent]] = [[] for _ in device.pe_programs]

    def event(
        rank: int,
        kind: TraceKind,
        stage_index: int,
        operation_token: int = 0,
    ) -> None:
        traces[rank].append(
            TraceEvent(
                rank=rank,
                kind=kind,
                stage_index=stage_index,
                operation_token=operation_token,
            )
        )

    for stage_index in range(len(binding.stage_bindings)):
        payloads: dict[int, tuple[int, ...]] = {}
        endpoints: dict[int, tuple[int, int]] = {}
        for rank in range(len(device.pe_programs)):
            event(rank, TraceKind.STAGE_ENTER, stage_index)
        for rank, program in enumerate(device.pe_programs):
            stage = program.image.stages[stage_index]
            actions = program.image.send_actions[
                stage.send_begin : stage.send_begin + stage.send_count
            ]
            for action in actions:
                event(
                    rank,
                    TraceKind.SEND_START,
                    stage_index,
                    action.operation_token,
                )
                lanes = program.image.send_lanes[
                    action.lane_begin : action.lane_begin + action.lane_count
                ]
                for lane in lanes:
                    source = arenas[rank][
                        lane.local_word_offset : lane.local_word_offset
                        + lane.word_count
                    ]
                    begin = action.buffer_word_offset + lane.buffer_word_offset
                    arenas[rank][begin : begin + lane.word_count] = source
                payload = tuple(
                    arenas[rank][
                        action.buffer_word_offset : action.buffer_word_offset
                        + action.payload_words
                    ]
                )
                if action.operation_token in payloads:
                    _fail("replay encountered a duplicate send operation token")
                payloads[action.operation_token] = payload
                endpoints[action.operation_token] = (rank, action.peer_rank)
                transfers.append(
                    ReplayTransferV2(
                        stage_index=stage_index,
                        operation_token=action.operation_token,
                        sender_rank=rank,
                        receiver_rank=action.peer_rank,
                        payload=payload,
                    )
                )
                event(
                    rank,
                    TraceKind.SEND_DONE,
                    stage_index,
                    action.operation_token,
                )
            event(rank, TraceKind.SEND_STREAM_DONE, stage_index)
        for rank, program in enumerate(device.pe_programs):
            stage = program.image.stages[stage_index]
            actions = program.image.receive_actions[
                stage.receive_begin : stage.receive_begin + stage.receive_count
            ]
            for action in actions:
                event(
                    rank,
                    TraceKind.RECEIVE_START,
                    stage_index,
                    action.operation_token,
                )
                if action.operation_token not in payloads:
                    _fail("receive has no same-stage packed send")
                sender, receiver = endpoints[action.operation_token]
                if (action.peer_rank, rank) != (sender, receiver):
                    _fail("replay endpoint mapping differs")
                payload = payloads[action.operation_token]
                begin = action.buffer_word_offset
                arenas[rank][begin : begin + action.payload_words] = payload
                lanes = program.image.receive_lanes[
                    action.lane_begin : action.lane_begin + action.lane_count
                ]
                for lane in lanes:
                    source_begin = begin + lane.buffer_word_offset
                    words = arenas[rank][source_begin : source_begin + lane.word_count]
                    arenas[rank][
                        lane.local_word_offset : lane.local_word_offset
                        + lane.word_count
                    ] = words
                event(
                    rank,
                    TraceKind.RECEIVE_DONE,
                    stage_index,
                    action.operation_token,
                )
            event(rank, TraceKind.RECEIVE_STREAM_DONE, stage_index)
        for rank in range(len(device.pe_programs)):
            event(rank, TraceKind.BARRIER_ENTER, stage_index)
        for rank in range(len(device.pe_programs)):
            event(rank, TraceKind.BARRIER_DONE, stage_index)
        snapshots.append(
            BarrierSnapshotV2(
                stage_index=stage_index,
                arenas=tuple(tuple(arena) for arena in arenas),
            )
        )

    for rank, program in enumerate(device.pe_programs):
        event(rank, TraceKind.FINAL, len(binding.stage_bindings))
        if len(traces[rank]) > program.image.header.trace_capacity:
            _fail(f"PE {rank} replay trace exceeds the frozen capacity")

    words_by_token = {item.value_id + 1: item.words for item in binding.source_values}
    terminals = binding.device_program.logical_contract.required_terminal_destinations
    for terminal in terminals:
        expected = words_by_token.get(terminal.value_token)
        if expected is None:
            _fail("terminal token does not name a source value")
        actual = tuple(
            arenas[terminal.rank][
                terminal.local_word_offset : terminal.local_word_offset
                + terminal.word_count
            ]
        )
        if actual != expected:
            _fail("deterministic replay terminal words differ from the source")
    return ReplayResultV2(
        binding_sha256=program_binding_sha256(binding),
        transfers=tuple(transfers),
        barrier_snapshots=tuple(snapshots),
        trace_by_rank=tuple(tuple(trace) for trace in traces),
        final_arenas=tuple(tuple(arena) for arena in arenas),
        terminal_bindings_verified=len(terminals),
    )


def _verify_all(
    binding: ProgramBindingV2,
    *,
    logical_schedule: ScheduleIR,
    abstract_profile: AbstractProfile,
    device_profile: DeviceProgramProfile,
    image_contract: CompiledImageContract,
    device_schedule: DeviceSchedule,
    execution_contract: DeviceExecutionContract,
) -> tuple[VerificationReportV2, ReplayResultV2]:
    try:
        schedule_report = verify_device_schedule(
            device_schedule,
            logical_schedule=logical_schedule,
            abstract_profile=abstract_profile,
            device_profile=device_profile,
            image_contract=image_contract,
            allow_synthetic_test_fixture=True,
        )
        execution_report = verify_device_execution_contract(
            execution_contract,
            device_schedule=device_schedule,
            device_profile=device_profile,
            image_contract=image_contract,
        )
    except ValueError as error:
        _fail(f"independent compiler-IR verifier rejected authority: {error}")
    _verify_authority_hashes(
        binding,
        logical=logical_schedule,
        abstract=abstract_profile,
        profile=device_profile,
        image=image_contract,
        schedule=device_schedule,
        contract=execution_contract,
    )
    source_words = _verify_source_values(binding, logical_schedule)
    packed_lane_count = _verify_program_mapping(
        binding,
        logical=logical_schedule,
        profile=device_profile,
        schedule=device_schedule,
        contract=execution_contract,
        source_words=source_words,
    )
    shadow = _structural_shadow(binding.device_program)
    try:
        legacy_report = verify_device_program(shadow)
        legacy_replay = replay_device_program(shadow)
    except ValueError as error:
        _fail(f"frozen structural verifier rejected normalized shadow: {error}")
    replay = _replay(binding)
    if replay.final_arenas != legacy_replay.final_arenas:
        _fail("independent replay differs from the frozen structural replay")
    if replay.trace_by_rank != legacy_replay.trace_by_rank:
        _fail("independent trace differs from the frozen structural replay")
    if len(replay.transfers) != legacy_report.operation_count:
        _fail("replay operation count differs from structural verification")
    if schedule_report.operation_count != len(binding.operation_bindings):
        _fail("verified DeviceSchedule operation count differs")
    if execution_report.barrier_stage_count != len(binding.stage_bindings):
        _fail("verified execution-contract barrier count differs")
    report = VerificationReportV2(
        binding_sha256=program_binding_sha256(binding),
        device_program_sha256=binding.device_program_sha256,
        rank_count=len(binding.device_program.pe_programs),
        stage_count=len(binding.stage_bindings),
        operation_count=len(binding.operation_bindings),
        logical_value_count=len(binding.source_values),
        storage_binding_count=len(binding.storage_bindings),
        packed_lane_count=packed_lane_count,
        barrier_snapshot_count=len(replay.barrier_snapshots),
        terminal_binding_count=replay.terminal_bindings_verified,
        device_schedule_verified=True,
        execution_contract_verified=True,
        legacy_structural_shadow_verified=True,
        replay_verified=True,
    )
    return report, replay


def verify_descriptor_program_v2(
    binding: ProgramBindingV2,
    *,
    logical_schedule: ScheduleIR,
    abstract_profile: AbstractProfile,
    device_profile: DeviceProgramProfile,
    image_contract: CompiledImageContract,
    device_schedule: DeviceSchedule,
    execution_contract: DeviceExecutionContract,
) -> VerificationReportV2:
    """Verify all hashes, mappings, barriers, storage, tokens, and replay."""

    report, _ = _verify_all(
        binding,
        logical_schedule=logical_schedule,
        abstract_profile=abstract_profile,
        device_profile=device_profile,
        image_contract=image_contract,
        device_schedule=device_schedule,
        execution_contract=execution_contract,
    )
    return report


def replay_descriptor_program_v2(
    binding: ProgramBindingV2,
    *,
    logical_schedule: ScheduleIR,
    abstract_profile: AbstractProfile,
    device_profile: DeviceProgramProfile,
    image_contract: CompiledImageContract,
    device_schedule: DeviceSchedule,
    execution_contract: DeviceExecutionContract,
) -> ReplayResultV2:
    """Replay only after the same complete independent verification."""

    _, replay = _verify_all(
        binding,
        logical_schedule=logical_schedule,
        abstract_profile=abstract_profile,
        device_profile=device_profile,
        image_contract=image_contract,
        device_schedule=device_schedule,
        execution_contract=execution_contract,
    )
    return replay
