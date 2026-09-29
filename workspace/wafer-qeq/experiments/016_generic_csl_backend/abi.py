"""Fixed-width host ABI for the generic descriptor-driven CSL backend.

The first slice deliberately models only host-side facts.  Every wire field is
one little-endian ``u32``.  A later CSL implementation will consume the same
record order from a fixed-capacity exported ``program`` array.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import IntEnum
import hashlib
import struct


ABI_MAGIC = 0x51455157  # The little-endian bytes spell ``WQEQ``.
ABI_VERSION = 1

HEADER_WORDS = 16
STAGE_RECORD_WORDS = 6
ACTION_RECORD_WORDS = 9
LANE_RECORD_WORDS = 5

U16_MAX = (1 << 16) - 1
I16_MAX = (1 << 15) - 1
U32_MAX = (1 << 32) - 1

TRANSIT_POISON = 0xD15EA5E1
TERMINAL_POISON = 0xD15EA5E2
BUFFER_POISON = 0xD15EA5E3
UNUSED_POISON = 0xD15EA5EF


class AbiError(ValueError):
    """The encoded program violates the fixed-width ABI."""


class Direction(IntEnum):
    EAST = 1
    WEST = 2
    NORTH = 3
    SOUTH = 4


class ArenaRegionKind(IntEnum):
    RESIDENT = 1
    TRANSIT = 2
    TERMINAL = 3
    SEND_BUFFER = 4
    RECEIVE_BUFFER = 5


class ArenaInitialization(IntEnum):
    SOURCE_INPUT = 1
    POISON = 2


class ProvenanceRule(IntEnum):
    """Allowed origin rule for a non-root send lane."""

    ROOT_OR_STRICTLY_EARLIER_RECEIVE = 1


def _u32(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise AbiError(f"{name} must be an integer")
    if value < 0 or value > U32_MAX:
        raise AbiError(f"{name} is outside the u32 range")
    return value


def _words(name: str, values: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(_u32(f"{name}[{index}]", value) for index, value in enumerate(values))


@dataclass(frozen=True, slots=True)
class ProgramHeader:
    magic: int
    version: int
    rank: int
    rank_count: int
    stage_count: int
    send_action_count: int
    receive_action_count: int
    send_lane_count: int
    receive_lane_count: int
    arena_words: int
    trace_capacity: int
    flags: int
    program_tag: tuple[int, int, int, int]

    def to_words(self) -> tuple[int, ...]:
        if len(self.program_tag) != 4:
            raise AbiError("program_tag must contain four u32 words")
        values = (
            self.magic,
            self.version,
            self.rank,
            self.rank_count,
            self.stage_count,
            self.send_action_count,
            self.receive_action_count,
            self.send_lane_count,
            self.receive_lane_count,
            self.arena_words,
            self.trace_capacity,
            self.flags,
            *self.program_tag,
        )
        if len(values) != HEADER_WORDS:
            raise AssertionError("internal header width mismatch")
        return _words("header", values)


@dataclass(frozen=True, slots=True)
class StageRecord:
    epoch: int
    slot: int
    send_begin: int
    send_count: int
    receive_begin: int
    receive_count: int

    def to_words(self) -> tuple[int, ...]:
        values = (
            self.epoch,
            self.slot,
            self.send_begin,
            self.send_count,
            self.receive_begin,
            self.receive_count,
        )
        return _words("stage", values)


@dataclass(frozen=True, slots=True)
class ActionRecord:
    operation_token: int
    stage_index: int
    peer_rank: int
    direction: Direction
    payload_words: int
    buffer_word_offset: int
    lane_begin: int
    lane_count: int
    flags: int = 0

    def to_words(self) -> tuple[int, ...]:
        values = (
            self.operation_token,
            self.stage_index,
            self.peer_rank,
            int(self.direction),
            self.payload_words,
            self.buffer_word_offset,
            self.lane_begin,
            self.lane_count,
            self.flags,
        )
        return _words("action", values)


@dataclass(frozen=True, slots=True)
class LaneCopy:
    value_token: int
    buffer_word_offset: int
    local_word_offset: int
    word_count: int
    storage_kind: ArenaRegionKind

    def to_words(self) -> tuple[int, ...]:
        values = (
            self.value_token,
            self.buffer_word_offset,
            self.local_word_offset,
            self.word_count,
            int(self.storage_kind),
        )
        return _words("lane", values)


@dataclass(frozen=True, slots=True)
class ProgramImage:
    header: ProgramHeader
    stages: tuple[StageRecord, ...]
    send_actions: tuple[ActionRecord, ...]
    receive_actions: tuple[ActionRecord, ...]
    send_lanes: tuple[LaneCopy, ...]
    receive_lanes: tuple[LaneCopy, ...]


@dataclass(frozen=True, slots=True)
class ArenaRegion:
    region_id: str
    kind: ArenaRegionKind
    value_token: int
    word_offset: int
    initialization: ArenaInitialization
    expected_initial_words: tuple[int, ...]

    @property
    def word_count(self) -> int:
        return len(self.expected_initial_words)


@dataclass(frozen=True, slots=True)
class PeProgram:
    image: ProgramImage
    arena_regions: tuple[ArenaRegion, ...]
    initial_arena: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class ProgramLimits:
    rank_count: int
    max_stages: int
    max_send_actions_per_pe: int
    max_receive_actions_per_pe: int
    max_send_lanes_per_pe: int
    max_receive_lanes_per_pe: int
    arena_words: int
    max_payload_words: int
    max_trace_events: int


@dataclass(frozen=True, slots=True, order=True)
class LogicalValueBinding:
    """One exact logical ``(rank, value, local word range)`` binding."""

    rank: int
    value_token: int
    local_word_offset: int
    word_count: int

    @property
    def end(self) -> int:
        return self.local_word_offset + self.word_count

    def contains(self, other: LogicalValueBinding) -> bool:
        return (
            self.rank == other.rank
            and self.value_token == other.value_token
            and self.local_word_offset <= other.local_word_offset
            and other.end <= self.end
        )


@dataclass(frozen=True, slots=True)
class DeviceLogicalContract:
    """Scientific source, terminal, and send-provenance authority."""

    contract_id: str
    allowed_root_sources: tuple[LogicalValueBinding, ...]
    required_terminal_destinations: tuple[LogicalValueBinding, ...]
    send_provenance_rule: ProvenanceRule


@dataclass(frozen=True, slots=True)
class DeviceProgram:
    name: str
    mesh_width: int
    mesh_height: int
    limits: ProgramLimits
    pe_programs: tuple[PeProgram, ...]
    logical_contract: DeviceLogicalContract
    unused_arena_word: int = UNUSED_POISON


PROGRAM_TAG_SCHEMA = b"waferqeq.generic-csl.device-program-tag.v1"


def content_addressed_program_digest(device: DeviceProgram) -> str:
    """Return the full SHA-256 of the complete host program authority.

    Header tag words are normalized to zero while hashing, so the digest is
    non-circular. The tag covers the mesh and limits, every encoded program
    table, arena-region metadata and initial word, and the logical contract.
    It is a content address rather than a signature; experiment-specific
    authorization must still compare against independently pinned scientific
    intent.
    """

    digest = hashlib.sha256()
    digest.update(PROGRAM_TAG_SCHEMA + b"\0")

    def add_u32(name: str, value: int) -> None:
        digest.update(struct.pack("<I", _u32(name, value)))

    def add_words(name: str, values: tuple[int, ...]) -> None:
        add_u32(f"{name}.count", len(values))
        for index, value in enumerate(values):
            add_u32(f"{name}[{index}]", value)

    def add_text(name: str, value: str) -> None:
        if not isinstance(value, str):
            raise AbiError(f"{name} must be a string")
        payload = value.encode("utf-8")
        add_u32(f"{name}.bytes", len(payload))
        digest.update(payload)

    add_text("device.name", device.name)
    add_u32("device.mesh_width", device.mesh_width)
    add_u32("device.mesh_height", device.mesh_height)
    for field in (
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
        add_u32(f"limits.{field}", getattr(device.limits, field))
    add_u32("device.unused_arena_word", device.unused_arena_word)

    contract = device.logical_contract
    add_text("contract.contract_id", contract.contract_id)
    add_u32("contract.send_provenance_rule", int(contract.send_provenance_rule))
    for name, bindings in (
        ("contract.allowed_root_sources", contract.allowed_root_sources),
        (
            "contract.required_terminal_destinations",
            contract.required_terminal_destinations,
        ),
    ):
        add_u32(f"{name}.count", len(bindings))
        for index, binding in enumerate(bindings):
            add_u32(f"{name}[{index}].rank", binding.rank)
            add_u32(f"{name}[{index}].value_token", binding.value_token)
            add_u32(
                f"{name}[{index}].local_word_offset",
                binding.local_word_offset,
            )
            add_u32(f"{name}[{index}].word_count", binding.word_count)

    add_u32("device.pe_programs.count", len(device.pe_programs))
    for rank, program in enumerate(device.pe_programs):
        untagged_header = replace(
            program.image.header,
            program_tag=(0, 0, 0, 0),
        )
        untagged_image = replace(program.image, header=untagged_header)
        encoded = encode_program_bytes(untagged_image)
        add_u32(f"pe[{rank}].program_bytes", len(encoded))
        digest.update(encoded)
        add_u32(f"pe[{rank}].arena_regions.count", len(program.arena_regions))
        for region_index, region in enumerate(program.arena_regions):
            prefix = f"pe[{rank}].arena_regions[{region_index}]"
            add_text(f"{prefix}.region_id", region.region_id)
            add_u32(f"{prefix}.kind", int(region.kind))
            add_u32(f"{prefix}.value_token", region.value_token)
            add_u32(f"{prefix}.word_offset", region.word_offset)
            add_u32(f"{prefix}.initialization", int(region.initialization))
            add_words(
                f"{prefix}.expected_initial_words",
                region.expected_initial_words,
            )
        add_words(f"pe[{rank}].initial_arena", program.initial_arena)

    return digest.hexdigest()


def content_addressed_program_tag(
    device: DeviceProgram,
) -> tuple[int, int, int, int]:
    """Return the 128-bit runtime correlation tag derived from the full digest."""

    full_digest = bytes.fromhex(content_addressed_program_digest(device))
    return struct.unpack("<4I", full_digest[:16])


def encode_program_words(image: ProgramImage) -> tuple[int, ...]:
    """Encode one PE image in canonical table order."""

    header = image.header
    counts = (
        ("stage_count", header.stage_count, len(image.stages)),
        ("send_action_count", header.send_action_count, len(image.send_actions)),
        (
            "receive_action_count",
            header.receive_action_count,
            len(image.receive_actions),
        ),
        ("send_lane_count", header.send_lane_count, len(image.send_lanes)),
        ("receive_lane_count", header.receive_lane_count, len(image.receive_lanes)),
    )
    for name, declared, actual in counts:
        if declared != actual:
            raise AbiError(f"{name} differs from the encoded table length")

    words: list[int] = list(header.to_words())
    for stage in image.stages:
        words.extend(stage.to_words())
    for action in image.send_actions:
        words.extend(action.to_words())
    for action in image.receive_actions:
        words.extend(action.to_words())
    for lane in image.send_lanes:
        words.extend(lane.to_words())
    for lane in image.receive_lanes:
        words.extend(lane.to_words())
    return tuple(words)


def encode_program_bytes(image: ProgramImage) -> bytes:
    """Encode one PE image as canonical little-endian u32 bytes."""

    words = encode_program_words(image)
    return struct.pack(f"<{len(words)}I", *words)


def _enum_value(enum_type: type[IntEnum], name: str, value: int) -> IntEnum:
    try:
        return enum_type(value)
    except ValueError as error:
        raise AbiError(f"{name} has unknown value {value}") from error


def decode_program_bytes(payload: bytes) -> ProgramImage:
    """Decode one exact ABI image and reject truncation or trailing words."""

    if len(payload) % 4:
        raise AbiError("program byte length is not a multiple of four")
    if len(payload) < HEADER_WORDS * 4:
        raise AbiError("program image is shorter than its header")
    words = struct.unpack(f"<{len(payload) // 4}I", payload)
    header_words = words[:HEADER_WORDS]
    header = ProgramHeader(
        magic=header_words[0],
        version=header_words[1],
        rank=header_words[2],
        rank_count=header_words[3],
        stage_count=header_words[4],
        send_action_count=header_words[5],
        receive_action_count=header_words[6],
        send_lane_count=header_words[7],
        receive_lane_count=header_words[8],
        arena_words=header_words[9],
        trace_capacity=header_words[10],
        flags=header_words[11],
        program_tag=tuple(header_words[12:16]),
    )
    expected_words = (
        HEADER_WORDS
        + header.stage_count * STAGE_RECORD_WORDS
        + (header.send_action_count + header.receive_action_count) * ACTION_RECORD_WORDS
        + (header.send_lane_count + header.receive_lane_count) * LANE_RECORD_WORDS
    )
    if len(words) != expected_words:
        raise AbiError(
            f"program image has {len(words)} words; header requires {expected_words}"
        )

    cursor = HEADER_WORDS

    def take(width: int) -> tuple[int, ...]:
        nonlocal cursor
        record = tuple(words[cursor : cursor + width])
        cursor += width
        return record

    stages = tuple(
        StageRecord(*take(STAGE_RECORD_WORDS)) for _ in range(header.stage_count)
    )

    def action() -> ActionRecord:
        record = take(ACTION_RECORD_WORDS)
        return ActionRecord(
            operation_token=record[0],
            stage_index=record[1],
            peer_rank=record[2],
            direction=_enum_value(Direction, "action direction", record[3]),
            payload_words=record[4],
            buffer_word_offset=record[5],
            lane_begin=record[6],
            lane_count=record[7],
            flags=record[8],
        )

    send_actions = tuple(action() for _ in range(header.send_action_count))
    receive_actions = tuple(action() for _ in range(header.receive_action_count))

    def lane() -> LaneCopy:
        record = take(LANE_RECORD_WORDS)
        return LaneCopy(
            value_token=record[0],
            buffer_word_offset=record[1],
            local_word_offset=record[2],
            word_count=record[3],
            storage_kind=_enum_value(ArenaRegionKind, "lane storage kind", record[4]),
        )

    send_lanes = tuple(lane() for _ in range(header.send_lane_count))
    receive_lanes = tuple(lane() for _ in range(header.receive_lane_count))
    if cursor != len(words):
        raise AssertionError("internal decoder cursor mismatch")
    return ProgramImage(
        header=header,
        stages=stages,
        send_actions=send_actions,
        receive_actions=receive_actions,
        send_lanes=send_lanes,
        receive_lanes=receive_lanes,
    )
