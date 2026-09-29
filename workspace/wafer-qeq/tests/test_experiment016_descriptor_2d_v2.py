"""Adversarial conformance tests for the additive host-only 2D v2 bridge."""

from __future__ import annotations

from dataclasses import replace
import importlib

import pytest


api = importlib.import_module("experiments.016_generic_csl_backend.descriptor_2d_v2")
abi = importlib.import_module("experiments.016_generic_csl_backend.abi")

EXPECTED_HASHES = {
    "line": (
        "69b7fadf3faf9e3f259e6809e1d1e2d39ec728169cd9077aa84ca5075f615ae7",
        "a6560d685b119827c4a084104532596e28e527422311563bd0d4436fc14543f2",
    ),
    "branch": (
        "143dc4a511f570f46089c3d5d81777b82b0201ae14c1557ba8eb5a3013c7e45c",
        "09a87f5167ba7b7027939750a03e45f75bd870c0e3d018cc71aa6858448506f3",
    ),
    "congested": (
        "209cde97637a8e7d04d595982c2252a411db7e2243e6fffd5ce47c4c2bf7afaa",
        "2be7bf5a86c844982f19e4c1dd7682aef666ef64ebc6454f8eb981eb1d8566eb",
    ),
}


def _verify(fixture, binding=None):
    return api.verify_descriptor_program_v2(
        fixture.binding if binding is None else binding,
        logical_schedule=fixture.logical_schedule,
        abstract_profile=fixture.abstract_profile,
        device_profile=fixture.device_profile,
        image_contract=fixture.image_contract,
        device_schedule=fixture.device_schedule,
        execution_contract=fixture.execution_contract,
    )


def _replay(fixture, binding=None):
    return api.replay_descriptor_program_v2(
        fixture.binding if binding is None else binding,
        logical_schedule=fixture.logical_schedule,
        abstract_profile=fixture.abstract_profile,
        device_profile=fixture.device_profile,
        image_contract=fixture.image_contract,
        device_schedule=fixture.device_schedule,
        execution_contract=fixture.execution_contract,
    )


def _retag(device):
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
    tag = abi.content_addressed_program_tag(untagged)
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


def _replace_pe(binding, rank, *, image=None, regions=None):
    programs = list(binding.device_program.pe_programs)
    program = programs[rank]
    programs[rank] = replace(
        program,
        image=program.image if image is None else image,
        arena_regions=program.arena_regions if regions is None else regions,
    )
    device = _retag(replace(binding.device_program, pe_programs=tuple(programs)))
    return replace(
        binding,
        device_program=device,
        device_program_sha256=abi.content_addressed_program_digest(device),
    )


@pytest.mark.parametrize("kind", api.CONFORMANCE_KINDS)
def test_exact_fixtures_are_deterministic_verified_nonclaims(kind):
    first = api.build_conformance_fixture_v2(kind)
    second = api.build_conformance_fixture_v2(kind)
    assert first == second
    assert first.binding.device_program_sha256 == EXPECTED_HASHES[kind][0]
    assert api.program_binding_sha256(first.binding) == EXPECTED_HASHES[kind][1]
    report = _verify(first)
    replay = _replay(first)
    assert report.binding_sha256 == EXPECTED_HASHES[kind][1]
    assert report.operation_count == len(first.device_schedule.operations)
    assert report.barrier_snapshot_count == len(
        first.execution_contract.barrier_protocol.stages
    )
    assert report.device_schedule_verified
    assert report.execution_contract_verified
    assert report.legacy_structural_shadow_verified
    assert report.replay_verified
    assert not report.compiler_binding_verified
    assert not report.fabric_simulator_executed
    assert not report.simulator_launch_eligible
    assert not report.performance_claim_eligible
    assert replay.binding_sha256 == report.binding_sha256
    assert replay.terminal_bindings_verified == report.terminal_binding_count


def test_branch_uses_east_and_y_positive_south_exactly():
    fixture = api.build_conformance_fixture_v2("branch")
    rank_zero = fixture.binding.device_program.pe_programs[0].image
    assert [action.direction for action in rank_zero.send_actions] == [
        abi.Direction.EAST,
        abi.Direction.SOUTH,
    ]
    rank_two = fixture.binding.device_program.pe_programs[2].image
    assert rank_two.receive_actions[0].direction is abi.Direction.NORTH
    assert [
        (item.logical_x, item.logical_y)
        for item in fixture.execution_contract.rank_coordinates
    ] == [(0, 0), (1, 0), (0, 1), (1, 1)]


def test_congested_fixture_is_two_sided_and_packed():
    fixture = api.build_conformance_fixture_v2("congested")
    programs = fixture.binding.device_program.pe_programs
    assert len(programs[0].image.send_actions) == 1
    assert len(programs[2].image.send_actions) == 1
    assert len(programs[1].image.receive_actions) == 2
    assert [item.lane_count for item in programs[1].image.receive_actions] == [
        2,
        2,
    ]
    assert [item.payload_words for item in programs[1].image.receive_actions] == [
        5,
        5,
    ]
    assert [item.peer_rank for item in programs[1].image.receive_actions] == [0, 2]


def test_north_south_inversion_is_rejected_after_valid_retag():
    fixture = api.build_conformance_fixture_v2("branch")
    image = fixture.binding.device_program.pe_programs[0].image
    sends = list(image.send_actions)
    sends[1] = replace(sends[1], direction=abi.Direction.NORTH)
    bad = _replace_pe(
        fixture.binding, 0, image=replace(image, send_actions=tuple(sends))
    )
    with pytest.raises(api.Descriptor2DV2VerificationError, match="direction"):
        _verify(fixture, bad)


def test_transposed_or_wrong_peer_is_rejected_after_valid_retag():
    fixture = api.build_conformance_fixture_v2("branch")
    image = fixture.binding.device_program.pe_programs[0].image
    sends = list(image.send_actions)
    sends[1] = replace(sends[1], peer_rank=1)
    bad = _replace_pe(
        fixture.binding, 0, image=replace(image, send_actions=tuple(sends))
    )
    with pytest.raises(api.Descriptor2DV2VerificationError, match="peer"):
        _verify(fixture, bad)


def test_stage_barrier_mismatch_is_rejected():
    fixture = api.build_conformance_fixture_v2("line")
    operations = list(fixture.binding.operation_bindings)
    operations[1] = replace(operations[1], stage_index=0)
    bad = replace(fixture.binding, operation_bindings=tuple(operations))
    with pytest.raises(api.Descriptor2DV2VerificationError, match="stage"):
        _verify(fixture, bad)


def test_operation_token_mapping_is_rejected():
    fixture = api.build_conformance_fixture_v2("line")
    operations = list(fixture.binding.operation_bindings)
    operations[0] = replace(operations[0], operation_token=17)
    bad = replace(fixture.binding, operation_bindings=tuple(operations))
    with pytest.raises(api.Descriptor2DV2VerificationError, match="operation token"):
        _verify(fixture, bad)


def test_logical_value_token_mapping_is_rejected_after_valid_retag():
    fixture = api.build_conformance_fixture_v2("line")
    image = fixture.binding.device_program.pe_programs[0].image
    lanes = list(image.send_lanes)
    lanes[0] = replace(lanes[0], value_token=2)
    bad = _replace_pe(fixture.binding, 0, image=replace(image, send_lanes=tuple(lanes)))
    with pytest.raises(api.Descriptor2DV2VerificationError, match="lane/value"):
        _verify(fixture, bad)


def test_packed_lane_overlap_is_rejected_after_valid_retag():
    fixture = api.build_conformance_fixture_v2("congested")
    image = fixture.binding.device_program.pe_programs[0].image
    lanes = list(image.send_lanes)
    lanes[1] = replace(lanes[1], buffer_word_offset=0)
    bad = _replace_pe(fixture.binding, 0, image=replace(image, send_lanes=tuple(lanes)))
    with pytest.raises(api.Descriptor2DV2VerificationError, match="lane"):
        _verify(fixture, bad)


def test_buffer_alias_is_rejected_after_valid_retag():
    fixture = api.build_conformance_fixture_v2("branch")
    image = fixture.binding.device_program.pe_programs[0].image
    sends = list(image.send_actions)
    sends[1] = replace(sends[1], buffer_word_offset=sends[0].buffer_word_offset)
    bad = _replace_pe(
        fixture.binding, 0, image=replace(image, send_actions=tuple(sends))
    )
    with pytest.raises(api.Descriptor2DV2VerificationError, match="buffer"):
        _verify(fixture, bad)


def test_payload_overflow_is_rejected_after_valid_retag():
    fixture = api.build_conformance_fixture_v2("line")
    image = fixture.binding.device_program.pe_programs[0].image
    sends = list(image.send_actions)
    sends[0] = replace(sends[0], payload_words=0x10000)
    bad = _replace_pe(
        fixture.binding, 0, image=replace(image, send_actions=tuple(sends))
    )
    with pytest.raises(api.Descriptor2DV2VerificationError):
        _verify(fixture, bad)


@pytest.mark.parametrize(
    "poison",
    [
        abi.TRANSIT_POISON,
        abi.TERMINAL_POISON,
        abi.BUFFER_POISON,
        abi.UNUSED_POISON,
    ],
)
def test_source_word_poison_collision_is_rejected(poison):
    with pytest.raises(api.Descriptor2DV2Error, match="poison"):
        api.SourceValueV2(value_id=0, words=(poison,))


def test_stale_program_digest_is_rejected():
    fixture = api.build_conformance_fixture_v2("line")
    bad = replace(fixture.binding, device_program_sha256="0" * 64)
    with pytest.raises(api.Descriptor2DV2VerificationError, match="stale"):
        _verify(fixture, bad)


def test_stale_descriptor_record_digest_mapping_is_rejected():
    fixture = api.build_conformance_fixture_v2("branch")
    operations = list(fixture.binding.operation_bindings)
    operations[0] = replace(operations[0], descriptor_record_sha256="0" * 64)
    bad = replace(fixture.binding, operation_bindings=tuple(operations))
    with pytest.raises(api.Descriptor2DV2VerificationError, match="descriptor"):
        _verify(fixture, bad)
