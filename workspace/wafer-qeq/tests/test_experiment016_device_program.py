from __future__ import annotations

from dataclasses import replace
import importlib.util
from pathlib import Path
import sys

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_generic_csl_backend",
    EXPERIMENT / "__init__.py",
    submodule_search_locations=[str(EXPERIMENT)],
)
assert SPEC is not None and SPEC.loader is not None
WQ = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = WQ
SPEC.loader.exec_module(WQ)


def _replace_pe(device, rank: int, program):
    programs = list(device.pe_programs)
    programs[rank] = program
    return replace(device, pe_programs=tuple(programs))


def _retag(device):
    tag = WQ.content_addressed_program_tag(device)
    return replace(
        device,
        pe_programs=tuple(
            replace(
                program,
                image=replace(
                    program.image,
                    header=replace(program.image.header, program_tag=tag),
                ),
            )
            for program in device.pe_programs
        ),
    )


def test_fixed_width_little_endian_codec_has_a_golden_vector() -> None:
    header = WQ.ProgramHeader(
        magic=WQ.ABI_MAGIC,
        version=WQ.ABI_VERSION,
        rank=2,
        rank_count=3,
        stage_count=1,
        send_action_count=1,
        receive_action_count=1,
        send_lane_count=1,
        receive_lane_count=1,
        arena_words=8,
        trace_capacity=32,
        flags=0,
        program_tag=(0x11223344, 0x55667788, 0x99AABBCC, 0xDDEEFF00),
    )
    stage = WQ.StageRecord(7, 8, 0, 1, 0, 1)
    send = WQ.ActionRecord(
        operation_token=0xA0,
        stage_index=0,
        peer_rank=1,
        direction=WQ.Direction.EAST,
        payload_words=2,
        buffer_word_offset=4,
        lane_begin=0,
        lane_count=1,
    )
    receive = WQ.ActionRecord(
        operation_token=0xA0,
        stage_index=0,
        peer_rank=0,
        direction=WQ.Direction.WEST,
        payload_words=2,
        buffer_word_offset=6,
        lane_begin=0,
        lane_count=1,
    )
    send_lane = WQ.LaneCopy(
        value_token=9,
        buffer_word_offset=0,
        local_word_offset=0,
        word_count=2,
        storage_kind=WQ.ArenaRegionKind.RESIDENT,
    )
    receive_lane = WQ.LaneCopy(
        value_token=9,
        buffer_word_offset=0,
        local_word_offset=2,
        word_count=2,
        storage_kind=WQ.ArenaRegionKind.TRANSIT,
    )
    image = WQ.ProgramImage(
        header=header,
        stages=(stage,),
        send_actions=(send,),
        receive_actions=(receive,),
        send_lanes=(send_lane,),
        receive_lanes=(receive_lane,),
    )

    assert header.to_words() == (
        0x51455157,
        1,
        2,
        3,
        1,
        1,
        1,
        1,
        1,
        8,
        32,
        0,
        0x11223344,
        0x55667788,
        0x99AABBCC,
        0xDDEEFF00,
    )
    assert stage.to_words() == (7, 8, 0, 1, 0, 1)
    assert send.to_words() == (0xA0, 0, 1, 1, 2, 4, 0, 1, 0)
    assert receive.to_words() == (0xA0, 0, 0, 2, 2, 6, 0, 1, 0)
    assert send_lane.to_words() == (9, 0, 0, 2, 1)
    assert receive_lane.to_words() == (9, 0, 2, 2, 2)

    payload = WQ.encode_program_bytes(image)
    assert payload[: WQ.HEADER_WORDS * 4] == bytes.fromhex(
        "57514551"
        "01000000"
        "02000000"
        "03000000"
        "01000000"
        "01000000"
        "01000000"
        "01000000"
        "01000000"
        "08000000"
        "20000000"
        "00000000"
        "44332211"
        "88776655"
        "ccbbaa99"
        "00ffeedd"
    )
    assert WQ.decode_program_bytes(payload) == image


def test_codec_rejects_truncation_trailing_words_and_header_count_lies() -> None:
    device = WQ.lower_causal_line()
    image = device.pe_programs[0].image
    payload = WQ.encode_program_bytes(image)
    with pytest.raises(WQ.AbiError, match="multiple of four"):
        WQ.decode_program_bytes(payload[:-1])
    with pytest.raises(WQ.AbiError, match="header requires"):
        WQ.decode_program_bytes(payload + b"\0\0\0\0")
    lying = replace(
        image,
        header=replace(
            image.header,
            send_action_count=image.header.send_action_count + 1,
        ),
    )
    with pytest.raises(WQ.AbiError, match="send_action_count"):
        WQ.encode_program_bytes(lying)


def test_line_lowering_has_paired_actions_and_explicit_no_op_stages() -> None:
    device = WQ.lower_causal_line()
    report = WQ.verify_device_program(device)

    assert report.rank_count == 3
    assert report.stage_count == 2
    assert report.operation_count == 2
    assert report.send_action_count == report.receive_action_count == 2
    assert report.send_lane_count == report.receive_lane_count == 2
    assert report.explicit_stage_participation_count == 6
    assert report.poison_regions_verified == 6
    assert report.causal_forward_count == 1

    pe0, pe1, pe2 = device.pe_programs
    assert tuple(
        (stage.send_count, stage.receive_count) for stage in pe0.image.stages
    ) == ((1, 0), (0, 0))
    assert tuple(
        (stage.send_count, stage.receive_count) for stage in pe1.image.stages
    ) == ((0, 1), (1, 0))
    assert tuple(
        (stage.send_count, stage.receive_count) for stage in pe2.image.stages
    ) == ((0, 0), (0, 1))
    assert pe0.image.send_actions[0].operation_token == (
        pe1.image.receive_actions[0].operation_token
    )
    assert pe1.image.send_actions[0].operation_token == (
        pe2.image.receive_actions[0].operation_token
    )


def test_poison_replay_proves_two_barrier_causality() -> None:
    fixture = WQ.minimal_causal_line_fixture()
    device = WQ.lower_causal_line(fixture)
    result = WQ.replay_causal_line_program(device)

    assert result.initial_arenas[1][0:2] == (WQ.TRANSIT_POISON,) * 2
    assert result.initial_arenas[1][4:6] == (WQ.BUFFER_POISON,) * 2
    assert result.initial_arenas[2][0:2] == (WQ.TERMINAL_POISON,) * 2

    after_stage0, after_stage1 = result.barrier_snapshots
    assert after_stage0.stage_index == 0
    assert after_stage0.arenas[1][0:2] == fixture.input_words
    assert after_stage0.arenas[1][4:6] == (WQ.BUFFER_POISON,) * 2
    assert after_stage0.arenas[2][0:2] == (WQ.TERMINAL_POISON,) * 2
    assert after_stage1.stage_index == 1
    assert after_stage1.arenas[1][4:6] == fixture.input_words
    assert after_stage1.arenas[2][0:2] == fixture.input_words
    assert [transfer.payload for transfer in result.packed_transfers] == [
        fixture.input_words,
        fixture.input_words,
    ]

    for rank, trace in enumerate(result.trace_by_rank):
        assert sum(event.kind is WQ.TraceKind.BARRIER_ENTER for event in trace) == 2
        assert sum(event.kind is WQ.TraceKind.BARRIER_DONE for event in trace) == 2
        assert trace[-1] == WQ.TraceEvent(
            rank=rank,
            kind=WQ.TraceKind.FINAL,
            stage_index=2,
            operation_token=0,
        )


def test_program_tag_binds_every_program_and_fixture_word() -> None:
    fixture = WQ.minimal_causal_line_fixture()
    device = WQ.lower_causal_line(fixture)
    assert WQ.content_addressed_program_digest(device) == (
        WQ.FROZEN_CAUSAL_LINE_DEVICE_SHA256
    )
    tags = {
        program.image.header.program_tag for program in device.pe_programs
    }
    assert tags == {WQ.content_addressed_program_tag(device)}

    changed_fixture = replace(
        fixture,
        input_words=(fixture.input_words[0] ^ 1, fixture.input_words[1]),
    )
    changed = WQ.lower_causal_line(changed_fixture)
    assert changed.pe_programs[0].image.header.program_tag not in tags


@pytest.mark.parametrize(
    "fixture",
    [
        replace(WQ.CausalLineFixture(), value_token=0),
        replace(WQ.CausalLineFixture(), value_token=True),
        replace(WQ.CausalLineFixture(), stage0_operation_token=0),
        replace(
            WQ.CausalLineFixture(),
            stage1_operation_token=WQ.CausalLineFixture().stage0_operation_token,
        ),
        replace(WQ.CausalLineFixture(), input_words=(1,)),
        replace(WQ.CausalLineFixture(), input_words=[1, 2]),
        replace(WQ.CausalLineFixture(), input_words=(1, 1)),
        replace(WQ.CausalLineFixture(), input_words=(True, 2)),
        replace(WQ.CausalLineFixture(), input_words=(-1, 2)),
        replace(WQ.CausalLineFixture(), input_words=(1 << 32, 2)),
        *[
            replace(WQ.CausalLineFixture(), input_words=(poison, 7))
            for poison in (
                WQ.TRANSIT_POISON,
                WQ.TERMINAL_POISON,
                WQ.BUFFER_POISON,
                WQ.UNUSED_POISON,
            )
        ],
    ],
)
def test_causal_fixture_rejects_ambiguous_poison_tests(fixture) -> None:
    with pytest.raises(WQ.CausalLineFixtureError):
        WQ.lower_causal_line(fixture)


def test_full_program_digest_covers_every_authority_domain() -> None:
    device = WQ.lower_causal_line()
    base = WQ.content_addressed_program_digest(device)
    pe0 = device.pe_programs[0]
    action = replace(
        pe0.image.send_actions[0],
        operation_token=pe0.image.send_actions[0].operation_token + 1,
    )
    lane = replace(
        pe0.image.send_lanes[0],
        value_token=pe0.image.send_lanes[0].value_token + 1,
    )
    region = replace(pe0.arena_regions[0], region_id="changed-region-id")
    arena = list(pe0.initial_arena)
    arena[-1] ^= 1
    variants = (
        replace(device, name="changed-name"),
        replace(device, mesh_width=4),
        replace(device, limits=replace(device.limits, max_stages=3)),
        replace(
            device,
            logical_contract=replace(
                device.logical_contract,
                contract_id="changed-contract",
            ),
        ),
        _replace_pe(
            device,
            0,
            replace(pe0, image=replace(pe0.image, send_actions=(action,))),
        ),
        _replace_pe(
            device,
            0,
            replace(pe0, image=replace(pe0.image, send_lanes=(lane,))),
        ),
        _replace_pe(
            device,
            0,
            replace(pe0, arena_regions=(region, *pe0.arena_regions[1:])),
        ),
        _replace_pe(device, 0, replace(pe0, initial_arena=tuple(arena))),
    )
    assert all(WQ.content_addressed_program_digest(item) != base for item in variants)


def test_authority_rejects_stale_tag_and_retagged_nonsemantic_mutation() -> None:
    device = WQ.lower_causal_line()
    pe1 = device.pe_programs[1]
    changed_region = replace(pe1.arena_regions[0], region_id="renamed-transit")
    changed = _replace_pe(
        device,
        1,
        replace(pe1, arena_regions=(changed_region, *pe1.arena_regions[1:])),
    )
    assert WQ.verify_device_program(changed).operation_count == 2
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="tag does not bind",
    ):
        WQ.verify_causal_line_program(changed)

    retagged = _retag(changed)
    assert WQ.verify_device_program(retagged).operation_count == 2
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="pinned full SHA-256",
    ):
        WQ.verify_causal_line_program(retagged)


def test_causal_authority_rejects_retagged_program_contract_comutation() -> None:
    """Generic structure is not authority for the frozen scientific intent."""

    fixture = WQ.minimal_causal_line_fixture()
    device = WQ.lower_causal_line(fixture)
    pe0, pe1, pe2 = device.pe_programs

    rank1_terminal = replace(
        pe1.arena_regions[0],
        region_id="redirected-terminal-value-1",
        kind=WQ.ArenaRegionKind.TERMINAL,
        expected_initial_words=(WQ.TERMINAL_POISON,) * 2,
    )
    rank1_arena = list(pe1.initial_arena)
    rank1_arena[0:2] = (WQ.TERMINAL_POISON,) * 2
    rank1_receive_lane = replace(
        pe1.image.receive_lanes[0],
        storage_kind=WQ.ArenaRegionKind.TERMINAL,
    )
    rank1_image = replace(
        pe1.image,
        header=replace(
            pe1.image.header,
            send_action_count=0,
            send_lane_count=0,
        ),
        stages=(
            pe1.image.stages[0],
            replace(pe1.image.stages[1], send_count=0),
        ),
        send_actions=(),
        send_lanes=(),
        receive_lanes=(rank1_receive_lane,),
    )

    rank2_transit = replace(
        pe2.arena_regions[0],
        region_id="orphaned-transit-value-1",
        kind=WQ.ArenaRegionKind.TRANSIT,
        expected_initial_words=(WQ.TRANSIT_POISON,) * 2,
    )
    rank2_arena = list(pe2.initial_arena)
    rank2_arena[0:2] = (WQ.TRANSIT_POISON,) * 2
    rank2_image = replace(
        pe2.image,
        header=replace(
            pe2.image.header,
            receive_action_count=0,
            receive_lane_count=0,
        ),
        stages=(
            pe2.image.stages[0],
            replace(pe2.image.stages[1], receive_count=0),
        ),
        receive_actions=(),
        receive_lanes=(),
    )

    redirected_contract = replace(
        device.logical_contract,
        required_terminal_destinations=(
            WQ.LogicalValueBinding(1, fixture.value_token, 0, 2),
        ),
    )
    comutated = replace(
        device,
        pe_programs=(
            pe0,
            replace(
                pe1,
                image=rank1_image,
                arena_regions=(rank1_terminal, *pe1.arena_regions[1:]),
                initial_arena=tuple(rank1_arena),
            ),
            replace(
                pe2,
                image=rank2_image,
                arena_regions=(rank2_transit, *pe2.arena_regions[1:]),
                initial_arena=tuple(rank2_arena),
            ),
        ),
        logical_contract=redirected_contract,
    )
    comutated = _retag(comutated)

    structural = WQ.verify_device_program(comutated)
    assert structural.operation_count == 1
    replay = WQ.replay_device_program(comutated)
    assert replay.final_arenas[1][0:2] == fixture.input_words
    assert replay.final_arenas[2][0:2] == (WQ.TRANSIT_POISON,) * 2

    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="frozen causal-line authority",
    ):
        WQ.verify_causal_line_program(comutated)
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="frozen causal-line authority",
    ):
        WQ.replay_causal_line_program(comutated)


def test_verifier_rejects_a_missing_receive_endpoint() -> None:
    device = WQ.lower_causal_line()
    pe2 = device.pe_programs[2]
    stages = (
        pe2.image.stages[0],
        replace(pe2.image.stages[1], receive_count=0),
    )
    image = replace(
        pe2.image,
        header=replace(
            pe2.image.header,
            receive_action_count=0,
            receive_lane_count=0,
        ),
        stages=stages,
        receive_actions=(),
        receive_lanes=(),
    )
    mutated = _replace_pe(device, 2, replace(pe2, image=image))
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="operation-token sets differ",
    ):
        WQ.verify_device_program(mutated)


def test_verifier_rejects_wrong_direction_lane_gaps_and_bounds() -> None:
    device = WQ.lower_causal_line()

    pe2 = device.pe_programs[2]
    wrong_receive = replace(
        pe2.image.receive_actions[0],
        direction=WQ.Direction.NORTH,
    )
    wrong_direction = _replace_pe(
        device,
        2,
        replace(
            pe2,
            image=replace(pe2.image, receive_actions=(wrong_receive,)),
        ),
    )
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="peer/direction is not a neighbor",
    ):
        WQ.verify_device_program(wrong_direction)

    pe0 = device.pe_programs[0]
    short_lane = replace(pe0.image.send_lanes[0], word_count=1)
    lane_gap = _replace_pe(
        device,
        0,
        replace(pe0, image=replace(pe0.image, send_lanes=(short_lane,))),
    )
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="do not exactly cover",
    ):
        WQ.verify_device_program(lane_gap)

    overflowing_action = replace(
        pe0.image.send_actions[0],
        buffer_word_offset=device.limits.arena_words - 1,
    )
    overflow = _replace_pe(
        device,
        0,
        replace(
            pe0,
            image=replace(pe0.image, send_actions=(overflowing_action,)),
        ),
    )
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="buffer exceeds the arena",
    ):
        WQ.verify_device_program(overflow)


def test_verifier_rejects_duplicate_receive_deposition() -> None:
    device = WQ.lower_causal_line()
    pe2 = device.pe_programs[2]
    original = pe2.image.receive_lanes[0]
    duplicate_region = WQ.ArenaRegion(
        region_id="duplicate-terminal-value-1",
        kind=WQ.ArenaRegionKind.TERMINAL,
        value_token=original.value_token,
        word_offset=4,
        initialization=WQ.ArenaInitialization.POISON,
        expected_initial_words=(WQ.TERMINAL_POISON,) * original.word_count,
    )
    duplicate_lane = replace(original, local_word_offset=4)
    arena = list(pe2.initial_arena)
    arena[4:6] = (WQ.TERMINAL_POISON,) * 2
    image = replace(
        pe2.image,
        header=replace(pe2.image.header, receive_lane_count=2),
        receive_actions=(replace(pe2.image.receive_actions[0], lane_count=2),),
        receive_lanes=(original, duplicate_lane),
    )
    mutated = replace(
        device,
        limits=replace(device.limits, max_receive_lanes_per_pe=2),
    )
    mutated = _replace_pe(
        mutated,
        2,
        replace(
            pe2,
            image=image,
            arena_regions=(*pe2.arena_regions, duplicate_region),
            initial_arena=tuple(arena),
        ),
    )
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="receive lanes do not exactly cover",
    ):
        WQ.verify_device_program(mutated)


def test_verifier_rejects_preseed_even_if_metadata_calls_it_poison() -> None:
    fixture = WQ.minimal_causal_line_fixture()
    device = WQ.lower_causal_line(fixture)
    pe1 = device.pe_programs[1]
    transit = pe1.arena_regions[0]
    regions = (
        replace(transit, expected_initial_words=fixture.input_words),
        *pe1.arena_regions[1:],
    )
    arena = list(pe1.initial_arena)
    arena[0:2] = fixture.input_words
    preseeded = _replace_pe(
        device,
        1,
        replace(
            pe1,
            arena_regions=regions,
            initial_arena=tuple(arena),
        ),
    )
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="does not use fixed poison",
    ):
        WQ.verify_device_program(preseeded)


def test_verifier_rejects_omitted_stage_and_same_stage_forwarding() -> None:
    device = WQ.lower_causal_line()
    pe2 = device.pe_programs[2]
    omitted_image = replace(
        pe2.image,
        stages=(pe2.image.stages[0],),
        receive_actions=(),
        receive_lanes=(),
        header=replace(
            pe2.image.header,
            stage_count=1,
            receive_action_count=0,
            receive_lane_count=0,
        ),
    )
    omitted = _replace_pe(device, 2, replace(pe2, image=omitted_image))
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="same explicit stage sequence",
    ):
        WQ.verify_device_program(omitted)

    pe1 = device.pe_programs[1]
    pe1_send = replace(pe1.image.send_actions[0], stage_index=0)
    pe1_stages = (
        replace(pe1.image.stages[0], send_count=1),
        replace(pe1.image.stages[1], send_begin=1, send_count=0),
    )
    pe1_image = replace(
        pe1.image,
        send_actions=(pe1_send,),
        stages=pe1_stages,
    )

    pe2_receive = replace(pe2.image.receive_actions[0], stage_index=0)
    pe2_stages = (
        replace(pe2.image.stages[0], receive_count=1),
        replace(pe2.image.stages[1], receive_begin=1, receive_count=0),
    )
    pe2_image = replace(
        pe2.image,
        receive_actions=(pe2_receive,),
        stages=pe2_stages,
    )
    same_stage = _replace_pe(device, 1, replace(pe1, image=pe1_image))
    same_stage = _replace_pe(
        same_stage,
        2,
        replace(pe2, image=pe2_image),
    )
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="without an earlier receive",
    ):
        WQ.verify_device_program(same_stage)


def test_public_verifier_requires_the_declared_terminal_deposition() -> None:
    fixture = WQ.minimal_causal_line_fixture()
    device = WQ.lower_causal_line(fixture)
    pe2 = device.pe_programs[2]
    redirected_region = WQ.ArenaRegion(
        region_id="redirected-transit-value-1",
        kind=WQ.ArenaRegionKind.TRANSIT,
        value_token=fixture.value_token,
        word_offset=4,
        initialization=WQ.ArenaInitialization.POISON,
        expected_initial_words=(WQ.TRANSIT_POISON,) * 2,
    )
    redirected_lane = replace(
        pe2.image.receive_lanes[0],
        local_word_offset=4,
        storage_kind=WQ.ArenaRegionKind.TRANSIT,
    )
    arena = list(pe2.initial_arena)
    arena[4:6] = (WQ.TRANSIT_POISON,) * 2
    redirected = _replace_pe(
        device,
        2,
        replace(
            pe2,
            image=replace(
                pe2.image,
                receive_lanes=(redirected_lane,),
            ),
            arena_regions=(*pe2.arena_regions, redirected_region),
            initial_arena=tuple(arena),
        ),
    )

    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="terminal receive depositions differ",
    ):
        WQ.verify_device_program(redirected)
    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="terminal receive depositions differ",
    ):
        WQ.replay_device_program(redirected)


def test_public_verifier_rejects_an_undeclared_duplicate_root_bypass() -> None:
    fixture = WQ.minimal_causal_line_fixture()
    device = WQ.lower_causal_line(fixture)
    pe1 = device.pe_programs[1]
    duplicate_root = WQ.ArenaRegion(
        region_id="unauthorized-resident-value-1",
        kind=WQ.ArenaRegionKind.RESIDENT,
        value_token=fixture.value_token,
        word_offset=6,
        initialization=WQ.ArenaInitialization.SOURCE_INPUT,
        expected_initial_words=fixture.input_words,
    )
    bypass_lane = replace(
        pe1.image.send_lanes[0],
        local_word_offset=6,
        storage_kind=WQ.ArenaRegionKind.RESIDENT,
    )
    arena = list(pe1.initial_arena)
    arena[6:8] = fixture.input_words
    bypass = _replace_pe(
        device,
        1,
        replace(
            pe1,
            image=replace(pe1.image, send_lanes=(bypass_lane,)),
            arena_regions=(*pe1.arena_regions, duplicate_root),
            initial_arena=tuple(arena),
        ),
    )

    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="declared source roots differ",
    ):
        WQ.verify_device_program(bypass)


def test_public_verifier_rejects_a_later_duplicate_terminal_deposition() -> None:
    device = WQ.lower_causal_line()
    pe0, pe1, pe2 = device.pe_programs
    duplicate_token = 0x102

    pe0_image = replace(
        pe0.image,
        header=replace(pe0.image.header, stage_count=3),
        stages=(
            *pe0.image.stages,
            WQ.StageRecord(2, 0, 1, 0, 0, 0),
        ),
    )

    duplicate_send = replace(
        pe1.image.send_actions[0],
        operation_token=duplicate_token,
        stage_index=2,
        lane_begin=1,
    )
    pe1_image = replace(
        pe1.image,
        header=replace(
            pe1.image.header,
            stage_count=3,
            send_action_count=2,
            send_lane_count=2,
        ),
        stages=(
            *pe1.image.stages,
            WQ.StageRecord(2, 0, 1, 1, 1, 0),
        ),
        send_actions=(*pe1.image.send_actions, duplicate_send),
        send_lanes=(*pe1.image.send_lanes, pe1.image.send_lanes[0]),
    )

    duplicate_receive = replace(
        pe2.image.receive_actions[0],
        operation_token=duplicate_token,
        stage_index=2,
        lane_begin=1,
    )
    pe2_image = replace(
        pe2.image,
        header=replace(
            pe2.image.header,
            stage_count=3,
            receive_action_count=2,
            receive_lane_count=2,
        ),
        stages=(
            *pe2.image.stages,
            WQ.StageRecord(2, 0, 0, 0, 1, 1),
        ),
        receive_actions=(*pe2.image.receive_actions, duplicate_receive),
        receive_lanes=(*pe2.image.receive_lanes, pe2.image.receive_lanes[0]),
    )

    duplicated = replace(
        device,
        limits=replace(
            device.limits,
            max_stages=3,
            max_send_actions_per_pe=2,
            max_receive_actions_per_pe=2,
            max_send_lanes_per_pe=2,
            max_receive_lanes_per_pe=2,
        ),
        pe_programs=(
            replace(pe0, image=pe0_image),
            replace(pe1, image=pe1_image),
            replace(pe2, image=pe2_image),
        ),
    )

    with pytest.raises(
        WQ.DeviceProgramVerificationError,
        match="exactly one deposition",
    ):
        WQ.verify_device_program(duplicated)
