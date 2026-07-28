"""Lower the first causal line fixture into explicit per-PE programs."""

from __future__ import annotations

from dataclasses import dataclass, replace

from .abi import (
    ABI_MAGIC,
    ABI_VERSION,
    BUFFER_POISON,
    TERMINAL_POISON,
    TRANSIT_POISON,
    UNUSED_POISON,
    U32_MAX,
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
    content_addressed_program_tag,
)


@dataclass(frozen=True, slots=True)
class CausalLineFixture:
    """One two-hop value whose second send depends on the first receive."""

    value_token: int = 1
    stage0_operation_token: int = 0x100
    stage1_operation_token: int = 0x101
    input_words: tuple[int, int] = (0x3F800001, 0xBF000003)


class CausalLineFixtureError(ValueError):
    """A causal-line fixture cannot support an unambiguous poison test."""


def minimal_causal_line_fixture() -> CausalLineFixture:
    return CausalLineFixture()


def validate_causal_line_fixture(
    fixture: CausalLineFixture,
) -> CausalLineFixture:
    """Reject ambiguous tokens, widths, and poison-colliding payload words."""

    if not isinstance(fixture, CausalLineFixture):
        raise CausalLineFixtureError("fixture must be a CausalLineFixture")

    def require_u32(name: str, value: int, *, nonzero: bool = False) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise CausalLineFixtureError(f"{name} must be an integer")
        if value < 0 or value > U32_MAX:
            raise CausalLineFixtureError(f"{name} is outside the u32 range")
        if nonzero and value == 0:
            raise CausalLineFixtureError(f"{name} must be nonzero")

    require_u32("value_token", fixture.value_token, nonzero=True)
    require_u32(
        "stage0_operation_token",
        fixture.stage0_operation_token,
        nonzero=True,
    )
    require_u32(
        "stage1_operation_token",
        fixture.stage1_operation_token,
        nonzero=True,
    )
    if fixture.stage0_operation_token == fixture.stage1_operation_token:
        raise CausalLineFixtureError("operation tokens must be distinct")
    if not isinstance(fixture.input_words, tuple) or len(fixture.input_words) != 2:
        raise CausalLineFixtureError("input_words must be an exact two-word tuple")
    for index, word in enumerate(fixture.input_words):
        require_u32(f"input_words[{index}]", word)
    if len(set(fixture.input_words)) != len(fixture.input_words):
        raise CausalLineFixtureError("input words must be pairwise distinct")
    poison_words = {
        TRANSIT_POISON,
        TERMINAL_POISON,
        BUFFER_POISON,
        UNUSED_POISON,
    }
    collisions = sorted(set(fixture.input_words) & poison_words)
    if collisions:
        raise CausalLineFixtureError(
            f"input words collide with poison sentinels: {collisions}"
        )
    return fixture


def causal_line_logical_contract(
    fixture: CausalLineFixture | None = None,
) -> DeviceLogicalContract:
    """Reconstruct the frozen scientific authority from fixture facts."""

    fixture = validate_causal_line_fixture(
        fixture or minimal_causal_line_fixture()
    )
    payload_words = len(fixture.input_words)
    return DeviceLogicalContract(
        contract_id="waferqeq.experiment016.causal-line.logical-v1",
        allowed_root_sources=(
            LogicalValueBinding(
                rank=0,
                value_token=fixture.value_token,
                local_word_offset=0,
                word_count=payload_words,
            ),
        ),
        required_terminal_destinations=(
            LogicalValueBinding(
                rank=2,
                value_token=fixture.value_token,
                local_word_offset=0,
                word_count=payload_words,
            ),
        ),
        send_provenance_rule=ProvenanceRule.ROOT_OR_STRICTLY_EARLIER_RECEIVE,
    )


def _region(
    region_id: str,
    kind: ArenaRegionKind,
    value_token: int,
    word_offset: int,
    initialization: ArenaInitialization,
    words: tuple[int, ...],
) -> ArenaRegion:
    return ArenaRegion(
        region_id=region_id,
        kind=kind,
        value_token=value_token,
        word_offset=word_offset,
        initialization=initialization,
        expected_initial_words=words,
    )


def _arena(limits: ProgramLimits, regions: tuple[ArenaRegion, ...]) -> tuple[int, ...]:
    words = [UNUSED_POISON] * limits.arena_words
    for region in regions:
        begin = region.word_offset
        end = begin + region.word_count
        words[begin:end] = region.expected_initial_words
    return tuple(words)


def _header(
    *,
    rank: int,
    limits: ProgramLimits,
    tag: tuple[int, int, int, int],
    stages: tuple[StageRecord, ...],
    send_actions: tuple[ActionRecord, ...],
    receive_actions: tuple[ActionRecord, ...],
    send_lanes: tuple[LaneCopy, ...],
    receive_lanes: tuple[LaneCopy, ...],
) -> ProgramHeader:
    return ProgramHeader(
        magic=ABI_MAGIC,
        version=ABI_VERSION,
        rank=rank,
        rank_count=limits.rank_count,
        stage_count=len(stages),
        send_action_count=len(send_actions),
        receive_action_count=len(receive_actions),
        send_lane_count=len(send_lanes),
        receive_lane_count=len(receive_lanes),
        arena_words=limits.arena_words,
        trace_capacity=limits.max_trace_events,
        flags=0,
        program_tag=tag,
    )


def _pe_program(
    *,
    rank: int,
    limits: ProgramLimits,
    tag: tuple[int, int, int, int],
    stages: tuple[StageRecord, ...],
    send_actions: tuple[ActionRecord, ...],
    receive_actions: tuple[ActionRecord, ...],
    send_lanes: tuple[LaneCopy, ...],
    receive_lanes: tuple[LaneCopy, ...],
    regions: tuple[ArenaRegion, ...],
) -> PeProgram:
    header = _header(
        rank=rank,
        limits=limits,
        tag=tag,
        stages=stages,
        send_actions=send_actions,
        receive_actions=receive_actions,
        send_lanes=send_lanes,
        receive_lanes=receive_lanes,
    )
    return PeProgram(
        image=ProgramImage(
            header=header,
            stages=stages,
            send_actions=send_actions,
            receive_actions=receive_actions,
            send_lanes=send_lanes,
            receive_lanes=receive_lanes,
        ),
        arena_regions=regions,
        initial_arena=_arena(limits, regions),
    )


def lower_causal_line(
    fixture: CausalLineFixture | None = None,
) -> DeviceProgram:
    """Build a generic two-stage program for ranks ``0 -> 1 -> 2``.

    Each PE receives an explicit record for both stages.  A stage with no local
    action has a zero count; it is not omitted.  The intermediate send buffer
    begins poisoned and can only be populated from the stage-zero transit
    deposition after the first stage barrier.
    """

    fixture = validate_causal_line_fixture(
        fixture or minimal_causal_line_fixture()
    )
    payload_words = len(fixture.input_words)
    limits = ProgramLimits(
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
    tag = (0, 0, 0, 0)
    poison_payload = (BUFFER_POISON,) * payload_words

    pe0_regions = (
        _region(
            "resident-value-1",
            ArenaRegionKind.RESIDENT,
            fixture.value_token,
            0,
            ArenaInitialization.SOURCE_INPUT,
            fixture.input_words,
        ),
        _region(
            "send-stage-0",
            ArenaRegionKind.SEND_BUFFER,
            fixture.value_token,
            2,
            ArenaInitialization.POISON,
            poison_payload,
        ),
    )
    pe0_send_lanes = (
        LaneCopy(
            value_token=fixture.value_token,
            buffer_word_offset=0,
            local_word_offset=0,
            word_count=payload_words,
            storage_kind=ArenaRegionKind.RESIDENT,
        ),
    )
    pe0_send_actions = (
        ActionRecord(
            operation_token=fixture.stage0_operation_token,
            stage_index=0,
            peer_rank=1,
            direction=Direction.EAST,
            payload_words=payload_words,
            buffer_word_offset=2,
            lane_begin=0,
            lane_count=1,
        ),
    )
    pe0_stages = (
        StageRecord(0, 0, 0, 1, 0, 0),
        StageRecord(1, 0, 1, 0, 0, 0),
    )
    pe0 = _pe_program(
        rank=0,
        limits=limits,
        tag=tag,
        stages=pe0_stages,
        send_actions=pe0_send_actions,
        receive_actions=(),
        send_lanes=pe0_send_lanes,
        receive_lanes=(),
        regions=pe0_regions,
    )

    pe1_regions = (
        _region(
            "transit-value-1",
            ArenaRegionKind.TRANSIT,
            fixture.value_token,
            0,
            ArenaInitialization.POISON,
            (TRANSIT_POISON,) * payload_words,
        ),
        _region(
            "receive-stage-0",
            ArenaRegionKind.RECEIVE_BUFFER,
            fixture.value_token,
            2,
            ArenaInitialization.POISON,
            poison_payload,
        ),
        _region(
            "send-stage-1",
            ArenaRegionKind.SEND_BUFFER,
            fixture.value_token,
            4,
            ArenaInitialization.POISON,
            poison_payload,
        ),
    )
    pe1_receive_lanes = (
        LaneCopy(
            value_token=fixture.value_token,
            buffer_word_offset=0,
            local_word_offset=0,
            word_count=payload_words,
            storage_kind=ArenaRegionKind.TRANSIT,
        ),
    )
    pe1_send_lanes = (
        LaneCopy(
            value_token=fixture.value_token,
            buffer_word_offset=0,
            local_word_offset=0,
            word_count=payload_words,
            storage_kind=ArenaRegionKind.TRANSIT,
        ),
    )
    pe1_receive_actions = (
        ActionRecord(
            operation_token=fixture.stage0_operation_token,
            stage_index=0,
            peer_rank=0,
            direction=Direction.WEST,
            payload_words=payload_words,
            buffer_word_offset=2,
            lane_begin=0,
            lane_count=1,
        ),
    )
    pe1_send_actions = (
        ActionRecord(
            operation_token=fixture.stage1_operation_token,
            stage_index=1,
            peer_rank=2,
            direction=Direction.EAST,
            payload_words=payload_words,
            buffer_word_offset=4,
            lane_begin=0,
            lane_count=1,
        ),
    )
    pe1_stages = (
        StageRecord(0, 0, 0, 0, 0, 1),
        StageRecord(1, 0, 0, 1, 1, 0),
    )
    pe1 = _pe_program(
        rank=1,
        limits=limits,
        tag=tag,
        stages=pe1_stages,
        send_actions=pe1_send_actions,
        receive_actions=pe1_receive_actions,
        send_lanes=pe1_send_lanes,
        receive_lanes=pe1_receive_lanes,
        regions=pe1_regions,
    )

    pe2_regions = (
        _region(
            "terminal-value-1",
            ArenaRegionKind.TERMINAL,
            fixture.value_token,
            0,
            ArenaInitialization.POISON,
            (TERMINAL_POISON,) * payload_words,
        ),
        _region(
            "receive-stage-1",
            ArenaRegionKind.RECEIVE_BUFFER,
            fixture.value_token,
            2,
            ArenaInitialization.POISON,
            poison_payload,
        ),
    )
    pe2_receive_lanes = (
        LaneCopy(
            value_token=fixture.value_token,
            buffer_word_offset=0,
            local_word_offset=0,
            word_count=payload_words,
            storage_kind=ArenaRegionKind.TERMINAL,
        ),
    )
    pe2_receive_actions = (
        ActionRecord(
            operation_token=fixture.stage1_operation_token,
            stage_index=1,
            peer_rank=1,
            direction=Direction.WEST,
            payload_words=payload_words,
            buffer_word_offset=2,
            lane_begin=0,
            lane_count=1,
        ),
    )
    pe2_stages = (
        StageRecord(0, 0, 0, 0, 0, 0),
        StageRecord(1, 0, 0, 0, 0, 1),
    )
    pe2 = _pe_program(
        rank=2,
        limits=limits,
        tag=tag,
        stages=pe2_stages,
        send_actions=(),
        receive_actions=pe2_receive_actions,
        send_lanes=(),
        receive_lanes=pe2_receive_lanes,
        regions=pe2_regions,
    )

    candidate = DeviceProgram(
        name="minimal-causal-line-v1",
        mesh_width=3,
        mesh_height=1,
        limits=limits,
        pe_programs=(pe0, pe1, pe2),
        logical_contract=causal_line_logical_contract(fixture),
    )
    content_tag = content_addressed_program_tag(candidate)
    tagged_programs = tuple(
        replace(
            program,
            image=replace(
                program.image,
                header=replace(
                    program.image.header,
                    program_tag=content_tag,
                ),
            ),
        )
        for program in candidate.pe_programs
    )
    return replace(candidate, pe_programs=tagged_programs)
