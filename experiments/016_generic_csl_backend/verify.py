"""Fail-closed verifier for the host-side generic device program."""

from __future__ import annotations

from dataclasses import dataclass

from .abi import (
    ABI_MAGIC,
    ABI_VERSION,
    BUFFER_POISON,
    I16_MAX,
    TERMINAL_POISON,
    TRANSIT_POISON,
    U16_MAX,
    U32_MAX,
    AbiError,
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
    ProgramLimits,
    ProvenanceRule,
    content_addressed_program_digest,
    content_addressed_program_tag,
    encode_program_words,
)


FROZEN_CAUSAL_LINE_DEVICE_SHA256 = (
    "f1a6ad00add251bba20ec4cab7a9f14feaec12d7eda97e6682e88b9d8f05df7a"
)


class DeviceProgramVerificationError(ValueError):
    """Structural or experiment-specific device verification failed."""


@dataclass(frozen=True, slots=True)
class VerificationReport:
    rank_count: int
    stage_count: int
    operation_count: int
    send_action_count: int
    receive_action_count: int
    send_lane_count: int
    receive_lane_count: int
    explicit_stage_participation_count: int
    poison_regions_verified: int
    causal_forward_count: int


def _fail(message: str) -> None:
    raise DeviceProgramVerificationError(message)


def _u32(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        _fail(f"{name} must be an integer")
    if value < 0 or value > U32_MAX:
        _fail(f"{name} is outside the u32 range")


def _positive(name: str, value: int) -> None:
    _u32(name, value)
    if value == 0:
        _fail(f"{name} must be positive")


def _verify_limits(device: DeviceProgram) -> ProgramLimits:
    if not device.name:
        _fail("device program name must be nonempty")
    _positive("mesh_width", device.mesh_width)
    _positive("mesh_height", device.mesh_height)
    limits = device.limits
    for name in (
        "rank_count",
        "max_stages",
        "max_send_actions_per_pe",
        "max_receive_actions_per_pe",
        "max_send_lanes_per_pe",
        "max_receive_lanes_per_pe",
        "arena_words",
        "max_payload_words",
        "max_trace_events",
    ):
        _positive(name, getattr(limits, name))
    if limits.rank_count != device.mesh_width * device.mesh_height:
        _fail("rank_count differs from the mesh area")
    if limits.max_payload_words > U16_MAX:
        _fail("max_payload_words exceeds the DSD u16 length")
    if limits.arena_words - 1 > I16_MAX:
        _fail("arena cannot be addressed by the planned signed i16 DSD offset")
    if device.unused_arena_word != 0xD15EA5EF:
        _fail("unused arena words must use the fixed ABI poison")
    return limits


def _region_for_range(
    program: PeProgram,
    begin: int,
    count: int,
    *,
    expected_kinds: set[ArenaRegionKind],
    context: str,
) -> ArenaRegion:
    end = begin + count
    matches = [
        region
        for region in program.arena_regions
        if region.kind in expected_kinds
        and region.word_offset <= begin
        and end <= region.word_offset + region.word_count
    ]
    if len(matches) != 1:
        _fail(f"{context} is not contained in exactly one expected arena region")
    return matches[0]


def _verify_regions(
    program: PeProgram,
    *,
    rank: int,
    limits: ProgramLimits,
    unused_word: int,
) -> int:
    if len(program.initial_arena) != limits.arena_words:
        _fail(f"PE {rank} initial arena length differs from its fixed capacity")
    for index, word in enumerate(program.initial_arena):
        _u32(f"PE {rank} initial_arena[{index}]", word)

    region_ids: set[str] = set()
    occupied: dict[int, str] = {}
    poison_regions = 0
    fixed_poison = {
        ArenaRegionKind.TRANSIT: TRANSIT_POISON,
        ArenaRegionKind.TERMINAL: TERMINAL_POISON,
        ArenaRegionKind.SEND_BUFFER: BUFFER_POISON,
        ArenaRegionKind.RECEIVE_BUFFER: BUFFER_POISON,
    }
    for region in program.arena_regions:
        if not region.region_id or region.region_id in region_ids:
            _fail(f"PE {rank} arena region IDs must be unique and nonempty")
        region_ids.add(region.region_id)
        if not isinstance(region.kind, ArenaRegionKind):
            _fail(f"PE {rank} region {region.region_id} has an invalid kind")
        _u32(f"PE {rank} region value_token", region.value_token)
        _u32(f"PE {rank} region word_offset", region.word_offset)
        if not region.expected_initial_words:
            _fail(f"PE {rank} region {region.region_id} is empty")
        end = region.word_offset + region.word_count
        if end > limits.arena_words:
            _fail(f"PE {rank} region {region.region_id} exceeds the arena")
        for index, word in enumerate(region.expected_initial_words):
            _u32(f"PE {rank} region initial word {index}", word)
        actual = program.initial_arena[region.word_offset : end]
        if actual != region.expected_initial_words:
            _fail(f"PE {rank} region {region.region_id} initial bytes differ")

        if region.kind is ArenaRegionKind.RESIDENT:
            if region.initialization is not ArenaInitialization.SOURCE_INPUT:
                _fail("resident values must be the only source-initialized regions")
        else:
            if region.initialization is not ArenaInitialization.POISON:
                _fail("transit, terminal, and buffer regions must start poisoned")
            expected_poison = fixed_poison[region.kind]
            if any(word != expected_poison for word in region.expected_initial_words):
                _fail(f"PE {rank} region {region.region_id} does not use fixed poison")
            poison_regions += 1

        for word_index in range(region.word_offset, end):
            if word_index in occupied:
                _fail(
                    f"PE {rank} regions {occupied[word_index]} and "
                    f"{region.region_id} overlap"
                )
            occupied[word_index] = region.region_id

    for word_index, word in enumerate(program.initial_arena):
        if word_index not in occupied and word != unused_word:
            _fail(f"PE {rank} uncovered arena word {word_index} is not poisoned")
    return poison_regions


def _neighbor_rank(
    device: DeviceProgram, rank: int, direction: Direction
) -> int | None:
    x = rank % device.mesh_width
    y = rank // device.mesh_width
    if direction is Direction.EAST:
        return rank + 1 if x + 1 < device.mesh_width else None
    if direction is Direction.WEST:
        return rank - 1 if x > 0 else None
    if direction is Direction.NORTH:
        return rank + device.mesh_width if y + 1 < device.mesh_height else None
    if direction is Direction.SOUTH:
        return rank - device.mesh_width if y > 0 else None
    return None


def _inverse(direction: Direction) -> Direction:
    return {
        Direction.EAST: Direction.WEST,
        Direction.WEST: Direction.EAST,
        Direction.NORTH: Direction.SOUTH,
        Direction.SOUTH: Direction.NORTH,
    }[direction]


def _stage_actions(
    actions: tuple[ActionRecord, ...],
    begin: int,
    count: int,
) -> tuple[ActionRecord, ...]:
    return actions[begin : begin + count]


def _verify_stage_ranges(program: PeProgram, rank: int) -> None:
    send_cursor = 0
    receive_cursor = 0
    previous_key: tuple[int, int] | None = None
    for stage_index, stage in enumerate(program.image.stages):
        for name, value in (
            ("epoch", stage.epoch),
            ("slot", stage.slot),
            ("send_begin", stage.send_begin),
            ("send_count", stage.send_count),
            ("receive_begin", stage.receive_begin),
            ("receive_count", stage.receive_count),
        ):
            _u32(f"PE {rank} stage {stage_index} {name}", value)
        key = (stage.epoch, stage.slot)
        if previous_key is not None and key <= previous_key:
            _fail(f"PE {rank} stage keys are not strictly increasing")
        previous_key = key
        if stage.send_begin != send_cursor:
            _fail(f"PE {rank} stage {stage_index} send range is not contiguous")
        if stage.receive_begin != receive_cursor:
            _fail(f"PE {rank} stage {stage_index} receive range is not contiguous")
        send_slice = _stage_actions(
            program.image.send_actions, stage.send_begin, stage.send_count
        )
        receive_slice = _stage_actions(
            program.image.receive_actions,
            stage.receive_begin,
            stage.receive_count,
        )
        if len(send_slice) != stage.send_count:
            _fail(f"PE {rank} stage {stage_index} send range exceeds its table")
        if len(receive_slice) != stage.receive_count:
            _fail(f"PE {rank} stage {stage_index} receive range exceeds its table")
        if any(action.stage_index != stage_index for action in send_slice):
            _fail(f"PE {rank} send action is bound to the wrong stage")
        if any(action.stage_index != stage_index for action in receive_slice):
            _fail(f"PE {rank} receive action is bound to the wrong stage")
        send_cursor += stage.send_count
        receive_cursor += stage.receive_count
    if send_cursor != len(program.image.send_actions):
        _fail(f"PE {rank} stages do not cover every send action")
    if receive_cursor != len(program.image.receive_actions):
        _fail(f"PE {rank} stages do not cover every receive action")


def _verify_lane_table(
    *,
    device: DeviceProgram,
    program: PeProgram,
    rank: int,
    actions: tuple[ActionRecord, ...],
    lanes: tuple[LaneCopy, ...],
    sending: bool,
    receive_writes: set[tuple[int, int, int]],
) -> None:
    lane_cursor = 0
    buffer_kind = (
        ArenaRegionKind.SEND_BUFFER if sending else ArenaRegionKind.RECEIVE_BUFFER
    )
    local_kinds = {
        ArenaRegionKind.RESIDENT,
        ArenaRegionKind.TRANSIT,
        ArenaRegionKind.TERMINAL,
    }
    for action_index, action in enumerate(actions):
        context = "send" if sending else "receive"
        if not isinstance(action.direction, Direction):
            _fail(f"PE {rank} {context} action has an invalid direction")
        for name, value in (
            ("operation_token", action.operation_token),
            ("stage_index", action.stage_index),
            ("peer_rank", action.peer_rank),
            ("payload_words", action.payload_words),
            ("buffer_word_offset", action.buffer_word_offset),
            ("lane_begin", action.lane_begin),
            ("lane_count", action.lane_count),
            ("flags", action.flags),
        ):
            _u32(f"PE {rank} {context} action {action_index} {name}", value)
        if action.operation_token == 0:
            _fail("operation token zero is reserved")
        if action.flags != 0:
            _fail("ABI v1 action flags must be zero")
        if action.stage_index >= len(program.image.stages):
            _fail(f"PE {rank} {context} action names a missing stage")
        expected_peer = _neighbor_rank(device, rank, action.direction)
        if expected_peer is None or action.peer_rank != expected_peer:
            _fail(f"PE {rank} {context} action peer/direction is not a neighbor")
        if (
            action.payload_words == 0
            or action.payload_words > device.limits.max_payload_words
            or action.payload_words > U16_MAX
        ):
            _fail(f"PE {rank} {context} payload does not fit the DSD limit")
        if action.buffer_word_offset > I16_MAX:
            _fail(f"PE {rank} {context} buffer offset does not fit i16")
        if action.buffer_word_offset + action.payload_words > device.limits.arena_words:
            _fail(f"PE {rank} {context} buffer exceeds the arena")
        buffer_region = _region_for_range(
            program,
            action.buffer_word_offset,
            action.payload_words,
            expected_kinds={buffer_kind},
            context=f"PE {rank} {context} buffer",
        )
        if buffer_region.value_token == 0:
            _fail(f"PE {rank} {context} buffer has no value identity")
        if action.lane_begin != lane_cursor or action.lane_count == 0:
            _fail(f"PE {rank} {context} lane ranges must be nonempty and contiguous")
        action_lanes = lanes[action.lane_begin : action.lane_begin + action.lane_count]
        if len(action_lanes) != action.lane_count:
            _fail(f"PE {rank} {context} lane range exceeds its table")

        coverage = [0] * action.payload_words
        for lane_index, lane in enumerate(action_lanes):
            if not isinstance(lane.storage_kind, ArenaRegionKind):
                _fail(f"PE {rank} {context} lane has an invalid storage kind")
            for name, value in (
                ("value_token", lane.value_token),
                ("buffer_word_offset", lane.buffer_word_offset),
                ("local_word_offset", lane.local_word_offset),
                ("word_count", lane.word_count),
            ):
                _u32(
                    f"PE {rank} {context} lane {lane_index} {name}",
                    value,
                )
            if lane.value_token == 0 or lane.word_count == 0:
                _fail(f"PE {rank} {context} lane is empty or anonymous")
            if lane.storage_kind not in local_kinds:
                _fail(f"PE {rank} {context} lane names a buffer as local storage")
            if lane.local_word_offset > I16_MAX:
                _fail(f"PE {rank} {context} local lane offset does not fit i16")
            if lane.buffer_word_offset + lane.word_count > action.payload_words:
                _fail(f"PE {rank} {context} lane exceeds the packed payload")
            if lane.local_word_offset + lane.word_count > device.limits.arena_words:
                _fail(f"PE {rank} {context} lane exceeds the local arena")
            local_region = _region_for_range(
                program,
                lane.local_word_offset,
                lane.word_count,
                expected_kinds={lane.storage_kind},
                context=f"PE {rank} {context} lane local storage",
            )
            if local_region.value_token != lane.value_token:
                _fail(f"PE {rank} {context} lane value differs from its region")
            if buffer_region.value_token != lane.value_token:
                _fail(f"PE {rank} {context} lane value differs from its buffer")
            for payload_index in range(
                lane.buffer_word_offset,
                lane.buffer_word_offset + lane.word_count,
            ):
                coverage[payload_index] += 1
            if not sending:
                for local_index in range(
                    lane.local_word_offset,
                    lane.local_word_offset + lane.word_count,
                ):
                    key = (action.stage_index, rank, local_index)
                    if key in receive_writes:
                        _fail("two receive lanes write one local word in a stage")
                    receive_writes.add(key)

        if sending and any(count != 1 for count in coverage):
            _fail(f"PE {rank} send lanes do not exactly cover the payload")
        if not sending and any(count != 1 for count in coverage):
            _fail(f"PE {rank} receive lanes do not exactly cover the payload")
        lane_cursor += action.lane_count
    if lane_cursor != len(lanes):
        context = "send" if sending else "receive"
        _fail(f"PE {rank} {context} actions do not cover every lane")


def _lane_signature(
    action: ActionRecord, lanes: tuple[LaneCopy, ...]
) -> tuple[tuple[int, int, int], ...]:
    selected = lanes[action.lane_begin : action.lane_begin + action.lane_count]
    return tuple(
        sorted(
            {
                (lane.value_token, lane.buffer_word_offset, lane.word_count)
                for lane in selected
            }
        )
    )


def _verify_endpoints(
    device: DeviceProgram,
) -> tuple[
    dict[int, tuple[int, ActionRecord]],
    dict[int, tuple[int, ActionRecord]],
]:
    sends: dict[int, tuple[int, ActionRecord]] = {}
    receives: dict[int, tuple[int, ActionRecord]] = {}
    programs = {program.image.header.rank: program for program in device.pe_programs}
    for rank, program in programs.items():
        for action in program.image.send_actions:
            if action.operation_token in sends:
                _fail(f"operation {action.operation_token} has two send endpoints")
            sends[action.operation_token] = (rank, action)
        for action in program.image.receive_actions:
            if action.operation_token in receives:
                _fail(f"operation {action.operation_token} has two receive endpoints")
            receives[action.operation_token] = (rank, action)
    if sends.keys() != receives.keys():
        _fail("send and receive operation-token sets differ")

    for token in sorted(sends):
        sender_rank, send = sends[token]
        receiver_rank, receive = receives[token]
        if send.peer_rank != receiver_rank or receive.peer_rank != sender_rank:
            _fail(f"operation {token} endpoint ranks do not match")
        if receive.direction is not _inverse(send.direction):
            _fail(f"operation {token} endpoint directions are not inverse")
        if send.stage_index != receive.stage_index:
            _fail(f"operation {token} endpoints name different stages")
        if send.payload_words != receive.payload_words:
            _fail(f"operation {token} endpoint payload widths differ")
        send_program = programs[sender_rank]
        receive_program = programs[receiver_rank]
        send_signature = _lane_signature(send, send_program.image.send_lanes)
        receive_signature = _lane_signature(
            receive, receive_program.image.receive_lanes
        )
        if send_signature != receive_signature:
            _fail(f"operation {token} endpoint lane semantics differ")
    return sends, receives


def _verify_causality(
    device: DeviceProgram,
    sends: dict[int, tuple[int, ActionRecord]],
) -> int:
    programs = {program.image.header.rank: program for program in device.pe_programs}
    prior_writes: list[tuple[int, int, LaneCopy]] = []
    for rank, program in programs.items():
        for action in program.image.receive_actions:
            lanes = program.image.receive_lanes[
                action.lane_begin : action.lane_begin + action.lane_count
            ]
            prior_writes.extend((rank, action.stage_index, lane) for lane in lanes)

    causal_forwards = 0
    for sender_rank, action in sends.values():
        program = programs[sender_rank]
        lanes = program.image.send_lanes[
            action.lane_begin : action.lane_begin + action.lane_count
        ]
        for lane in lanes:
            region = _region_for_range(
                program,
                lane.local_word_offset,
                lane.word_count,
                expected_kinds={lane.storage_kind},
                context="send lane causal source",
            )
            if region.initialization is ArenaInitialization.SOURCE_INPUT:
                continue
            matching_prior = [
                write
                for rank, stage_index, write in prior_writes
                if rank == sender_rank
                and stage_index < action.stage_index
                and write.value_token == lane.value_token
                and write.local_word_offset <= lane.local_word_offset
                and (
                    lane.local_word_offset + lane.word_count
                    <= write.local_word_offset + write.word_count
                )
            ]
            if not matching_prior:
                _fail(
                    f"PE {sender_rank} operation {action.operation_token} "
                    "forwards poisoned storage without an earlier receive"
                )
            causal_forwards += 1
    return causal_forwards


def _logical_binding_for_region(
    rank: int, region: ArenaRegion
) -> LogicalValueBinding:
    return LogicalValueBinding(
        rank=rank,
        value_token=region.value_token,
        local_word_offset=region.word_offset,
        word_count=region.word_count,
    )


def _logical_binding_for_lane(
    rank: int, lane: LaneCopy
) -> LogicalValueBinding:
    return LogicalValueBinding(
        rank=rank,
        value_token=lane.value_token,
        local_word_offset=lane.local_word_offset,
        word_count=lane.word_count,
    )


def _verify_contract_binding(
    *,
    device: DeviceProgram,
    binding: LogicalValueBinding,
    context: str,
) -> None:
    if not isinstance(binding, LogicalValueBinding):
        _fail(f"{context} is not a LogicalValueBinding")
    for name, value in (
        ("rank", binding.rank),
        ("value_token", binding.value_token),
        ("local_word_offset", binding.local_word_offset),
        ("word_count", binding.word_count),
    ):
        _u32(f"{context} {name}", value)
    if binding.rank >= device.limits.rank_count:
        _fail(f"{context} rank exceeds the device")
    if binding.value_token == 0 or binding.word_count == 0:
        _fail(f"{context} must name a nonempty value")
    if binding.end > device.limits.arena_words:
        _fail(f"{context} exceeds the local arena")


def _verify_logical_contract(device: DeviceProgram) -> None:
    """Validate the caller-declared logical dataflow contract."""

    contract = device.logical_contract
    if not isinstance(contract, DeviceLogicalContract):
        _fail("device logical_contract has an invalid type")
    if not isinstance(contract.contract_id, str) or not contract.contract_id:
        _fail("logical contract ID must be a nonempty string")
    if not isinstance(contract.allowed_root_sources, tuple):
        _fail("logical contract root sources must be an immutable tuple")
    if not isinstance(contract.required_terminal_destinations, tuple):
        _fail("logical contract terminals must be an immutable tuple")
    if not contract.allowed_root_sources:
        _fail("logical contract must authorize at least one root source")
    if not contract.required_terminal_destinations:
        _fail("logical contract must require at least one terminal destination")
    if (
        contract.send_provenance_rule
        is not ProvenanceRule.ROOT_OR_STRICTLY_EARLIER_RECEIVE
    ):
        _fail("logical contract uses an unsupported send provenance rule")

    for index, binding in enumerate(contract.allowed_root_sources):
        _verify_contract_binding(
            device=device,
            binding=binding,
            context=f"logical root source {index}",
        )
    for index, binding in enumerate(
        contract.required_terminal_destinations
    ):
        _verify_contract_binding(
            device=device,
            binding=binding,
            context=f"logical terminal destination {index}",
        )
    if len(set(contract.allowed_root_sources)) != len(
        contract.allowed_root_sources
    ):
        _fail("logical contract contains duplicate root sources")
    if len(set(contract.required_terminal_destinations)) != len(
        contract.required_terminal_destinations
    ):
        _fail("logical contract contains duplicate terminal destinations")

    declared_roots: set[LogicalValueBinding] = set()
    declared_terminals: set[LogicalValueBinding] = set()
    terminal_deposition_counts: dict[LogicalValueBinding, int] = {}
    prior_receives: list[tuple[int, LogicalValueBinding]] = []
    for rank, program in enumerate(device.pe_programs):
        for region in program.arena_regions:
            binding = _logical_binding_for_region(rank, region)
            if region.initialization is ArenaInitialization.SOURCE_INPUT:
                declared_roots.add(binding)
            if region.kind is ArenaRegionKind.TERMINAL:
                declared_terminals.add(binding)

        image = program.image
        for action in image.receive_actions:
            lanes = image.receive_lanes[
                action.lane_begin : action.lane_begin + action.lane_count
            ]
            for lane in lanes:
                binding = _logical_binding_for_lane(rank, lane)
                prior_receives.append((action.stage_index, binding))
                if lane.storage_kind is ArenaRegionKind.TERMINAL:
                    terminal_deposition_counts[binding] = (
                        terminal_deposition_counts.get(binding, 0) + 1
                    )

    allowed_roots = set(contract.allowed_root_sources)
    required_terminals = set(contract.required_terminal_destinations)
    if declared_roots != allowed_roots:
        _fail(
            "declared source roots differ from the logical contract; "
            f"unexpected={sorted(declared_roots - allowed_roots)}, "
            f"missing={sorted(allowed_roots - declared_roots)}"
        )
    if declared_terminals != required_terminals:
        _fail(
            "declared terminal regions differ from the logical contract; "
            f"unexpected={sorted(declared_terminals - required_terminals)}, "
            f"missing={sorted(required_terminals - declared_terminals)}"
        )
    terminal_depositions = set(terminal_deposition_counts)
    if terminal_depositions != required_terminals:
        _fail(
            "terminal receive depositions differ from the logical contract; "
            f"unexpected={sorted(terminal_depositions - required_terminals)}, "
            f"missing={sorted(required_terminals - terminal_depositions)}"
        )
    repeated_terminals = sorted(
        binding
        for binding, count in terminal_deposition_counts.items()
        if count != 1
    )
    if repeated_terminals:
        _fail(
            "each logical terminal must receive exactly one deposition; "
            f"repeated={repeated_terminals}"
        )

    for rank, program in enumerate(device.pe_programs):
        image = program.image
        for action in image.send_actions:
            lanes = image.send_lanes[
                action.lane_begin : action.lane_begin + action.lane_count
            ]
            for lane in lanes:
                binding = _logical_binding_for_lane(rank, lane)
                if any(root.contains(binding) for root in allowed_roots):
                    continue
                if not any(
                    receive_stage < action.stage_index
                    and receive_binding.contains(binding)
                    for receive_stage, receive_binding in prior_receives
                ):
                    _fail(
                        f"non-root send on PE {rank} operation "
                        f"{action.operation_token} does not derive from a "
                        "strictly earlier receive"
                    )


def verify_device_program(device: DeviceProgram) -> VerificationReport:
    """Verify generic structural consistency, not experiment-specific intent."""

    limits = _verify_limits(device)
    if len(device.pe_programs) != limits.rank_count:
        _fail("device program does not contain exactly one program per rank")
    ranks = tuple(program.image.header.rank for program in device.pe_programs)
    if ranks != tuple(range(limits.rank_count)):
        _fail("PE programs must be in canonical contiguous rank order")

    stage_keys: tuple[tuple[int, int], ...] | None = None
    program_tag: tuple[int, int, int, int] | None = None
    poison_regions = 0
    receive_writes: set[tuple[int, int, int]] = set()
    for rank, program in enumerate(device.pe_programs):
        image = program.image
        header = image.header
        try:
            encode_program_words(image)
        except AbiError as error:
            _fail(f"PE {rank} ABI encoding failed: {error}")
        if header.magic != ABI_MAGIC or header.version != ABI_VERSION:
            _fail(f"PE {rank} uses an unsupported ABI header")
        if header.rank != rank or header.rank_count != limits.rank_count:
            _fail(f"PE {rank} header rank facts differ")
        if header.flags != 0:
            _fail("ABI v1 header flags must be zero")
        if header.arena_words != limits.arena_words:
            _fail(f"PE {rank} header arena capacity differs")
        if header.trace_capacity != limits.max_trace_events:
            _fail(f"PE {rank} trace capacity differs from the fixed envelope")
        if header.stage_count == 0 or header.stage_count > limits.max_stages:
            _fail(f"PE {rank} stage count exceeds the fixed envelope")
        if header.send_action_count > limits.max_send_actions_per_pe:
            _fail(f"PE {rank} send action count exceeds the fixed envelope")
        if header.receive_action_count > limits.max_receive_actions_per_pe:
            _fail(f"PE {rank} receive action count exceeds the fixed envelope")
        if header.send_lane_count > limits.max_send_lanes_per_pe:
            _fail(f"PE {rank} send lane count exceeds the fixed envelope")
        if header.receive_lane_count > limits.max_receive_lanes_per_pe:
            _fail(f"PE {rank} receive lane count exceeds the fixed envelope")
        if program_tag is None:
            program_tag = header.program_tag
            if not any(program_tag):
                _fail("program tag cannot be all zero")
        elif header.program_tag != program_tag:
            _fail("PE headers do not share one program tag")

        current_stage_keys = tuple((stage.epoch, stage.slot) for stage in image.stages)
        if stage_keys is None:
            stage_keys = current_stage_keys
        elif current_stage_keys != stage_keys:
            _fail("every PE must carry the same explicit stage sequence")
        _verify_stage_ranges(program, rank)
        poison_regions += _verify_regions(
            program,
            rank=rank,
            limits=limits,
            unused_word=device.unused_arena_word,
        )
        _verify_lane_table(
            device=device,
            program=program,
            rank=rank,
            actions=image.send_actions,
            lanes=image.send_lanes,
            sending=True,
            receive_writes=receive_writes,
        )
        _verify_lane_table(
            device=device,
            program=program,
            rank=rank,
            actions=image.receive_actions,
            lanes=image.receive_lanes,
            sending=False,
            receive_writes=receive_writes,
        )
        expected_trace_events = (
            1
            + len(image.stages) * 5
            + 2 * (len(image.send_actions) + len(image.receive_actions))
        )
        if header.trace_capacity < expected_trace_events:
            _fail(f"PE {rank} trace capacity cannot hold the complete event trace")

    assert stage_keys is not None
    sends, _ = _verify_endpoints(device)
    causal_forwards = _verify_causality(device, sends)
    _verify_logical_contract(device)
    send_count = sum(len(program.image.send_actions) for program in device.pe_programs)
    receive_count = sum(
        len(program.image.receive_actions) for program in device.pe_programs
    )
    return VerificationReport(
        rank_count=limits.rank_count,
        stage_count=len(stage_keys),
        operation_count=len(sends),
        send_action_count=send_count,
        receive_action_count=receive_count,
        send_lane_count=sum(
            len(program.image.send_lanes) for program in device.pe_programs
        ),
        receive_lane_count=sum(
            len(program.image.receive_lanes) for program in device.pe_programs
        ),
        explicit_stage_participation_count=limits.rank_count * len(stage_keys),
        poison_regions_verified=poison_regions,
        causal_forward_count=causal_forwards,
    )


def _verify_frozen_causal_line_semantics(
    device: DeviceProgram,
    report: VerificationReport,
) -> None:
    """Check scientific intent without invoking the lowering implementation."""

    expected_limits = ProgramLimits(
        rank_count=3,
        max_stages=2,
        max_send_actions_per_pe=1,
        max_receive_actions_per_pe=1,
        max_send_lanes_per_pe=1,
        max_receive_lanes_per_pe=1,
        arena_words=8,
        max_payload_words=16,
        max_trace_events=32,
    )
    expected_contract = DeviceLogicalContract(
        contract_id="waferqeq.experiment016.causal-line.logical-v1",
        allowed_root_sources=(LogicalValueBinding(0, 1, 0, 2),),
        required_terminal_destinations=(LogicalValueBinding(2, 1, 0, 2),),
        send_provenance_rule=ProvenanceRule.ROOT_OR_STRICTLY_EARLIER_RECEIVE,
    )
    if (
        device.name != "minimal-causal-line-v1"
        or device.mesh_width != 3
        or device.mesh_height != 1
        or device.limits != expected_limits
        or device.logical_contract != expected_contract
    ):
        _fail("device differs from the frozen causal-line authority envelope")
    if (
        report.rank_count,
        report.stage_count,
        report.operation_count,
        report.send_action_count,
        report.receive_action_count,
        report.causal_forward_count,
    ) != (3, 2, 2, 2, 2, 1):
        _fail("device differs from the frozen causal-line authority counts")

    pe0, pe1, pe2 = device.pe_programs
    expected_stage_keys = ((0, 0), (1, 0))
    if any(
        tuple((stage.epoch, stage.slot) for stage in pe.image.stages)
        != expected_stage_keys
        for pe in (pe0, pe1, pe2)
    ):
        _fail("device differs from the frozen causal-line authority stages")

    def endpoint(action: ActionRecord) -> tuple[int, int, int, Direction, int]:
        return (
            action.operation_token,
            action.stage_index,
            action.peer_rank,
            action.direction,
            action.payload_words,
        )

    if (
        tuple(map(endpoint, pe0.image.send_actions))
        != ((0x100, 0, 1, Direction.EAST, 2),)
        or pe0.image.receive_actions
        or tuple(map(endpoint, pe1.image.receive_actions))
        != ((0x100, 0, 0, Direction.WEST, 2),)
        or tuple(map(endpoint, pe1.image.send_actions))
        != ((0x101, 1, 2, Direction.EAST, 2),)
        or pe2.image.send_actions
        or tuple(map(endpoint, pe2.image.receive_actions))
        != ((0x101, 1, 1, Direction.WEST, 2),)
    ):
        _fail("device differs from the frozen causal-line authority path")
    if pe0.initial_arena[0:2] != (0x3F800001, 0xBF000003):
        _fail("device differs from the frozen causal-line authority payload")


def verify_causal_line_program(device: DeviceProgram) -> VerificationReport:
    """Authorize exactly the frozen Experiment016 causal-line program.

    The generic verifier deliberately accepts any internally consistent
    descriptor program and its accompanying logical contract. It therefore
    cannot establish that a caller supplied the intended scientific
    experiment. This wrapper reconstructs that intent from the frozen
    authority manifest, checks the full content address, and requires the
    independently pinned device digest before causal-line replay, emission,
    compile audit, or launch.
    """

    report = verify_device_program(device)
    _verify_frozen_causal_line_semantics(device, report)
    observed_tag = device.pe_programs[0].image.header.program_tag
    try:
        full_digest = content_addressed_program_digest(device)
        computed_tag = content_addressed_program_tag(device)
    except (AbiError, TypeError, ValueError) as error:
        _fail(f"causal-line content tag could not be recomputed: {error}")
    if observed_tag != computed_tag:
        _fail("causal-line program tag does not bind the complete program")
    if full_digest != FROZEN_CAUSAL_LINE_DEVICE_SHA256:
        _fail(
            "device program differs from the pinned full SHA-256 causal-line "
            "authority"
        )
    return report
