"""Deterministic poison-based causal replay for host verification."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum

from .abi import DeviceProgram
from .verify import (
    VerificationReport,
    verify_causal_line_program,
    verify_device_program,
)


class TraceKind(IntEnum):
    STAGE_ENTER = 1
    SEND_START = 2
    SEND_DONE = 3
    SEND_STREAM_DONE = 4
    RECEIVE_START = 5
    RECEIVE_DONE = 6
    RECEIVE_STREAM_DONE = 7
    BARRIER_ENTER = 8
    BARRIER_DONE = 9
    FINAL = 10


@dataclass(frozen=True, slots=True)
class TraceEvent:
    rank: int
    kind: TraceKind
    stage_index: int
    operation_token: int


@dataclass(frozen=True, slots=True)
class PackedTransfer:
    stage_index: int
    operation_token: int
    sender_rank: int
    receiver_rank: int
    payload: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class BarrierSnapshot:
    stage_index: int
    arenas: tuple[tuple[int, ...], ...]


@dataclass(frozen=True, slots=True)
class ReplayResult:
    verification: VerificationReport
    initial_arenas: tuple[tuple[int, ...], ...]
    barrier_snapshots: tuple[BarrierSnapshot, ...]
    packed_transfers: tuple[PackedTransfer, ...]
    trace_by_rank: tuple[tuple[TraceEvent, ...], ...]
    final_arenas: tuple[tuple[int, ...], ...]


def replay_device_program(device: DeviceProgram) -> ReplayResult:
    """Structurally replay a generic program without authorizing intent."""

    verification = verify_device_program(device)
    arenas = [list(program.initial_arena) for program in device.pe_programs]
    initial_arenas = tuple(tuple(arena) for arena in arenas)
    traces: list[list[TraceEvent]] = [[] for _ in device.pe_programs]
    transfers: list[PackedTransfer] = []
    snapshots: list[BarrierSnapshot] = []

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

    for stage_index in range(verification.stage_count):
        payloads: dict[int, tuple[int, ...]] = {}
        endpoints: dict[int, tuple[int, int]] = {}
        for rank in range(verification.rank_count):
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
                    for word_index in range(lane.word_count):
                        arenas[rank][
                            action.buffer_word_offset
                            + lane.buffer_word_offset
                            + word_index
                        ] = arenas[rank][lane.local_word_offset + word_index]
                payload = tuple(
                    arenas[rank][
                        action.buffer_word_offset : action.buffer_word_offset
                        + action.payload_words
                    ]
                )
                payloads[action.operation_token] = payload
                endpoints[action.operation_token] = (rank, action.peer_rank)
                transfers.append(
                    PackedTransfer(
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
                payload = payloads[action.operation_token]
                sender_rank, receiver_rank = endpoints[action.operation_token]
                if action.peer_rank != sender_rank or receiver_rank != rank:
                    raise AssertionError("verified endpoint binding changed in replay")
                arenas[rank][
                    action.buffer_word_offset : action.buffer_word_offset
                    + action.payload_words
                ] = payload
                lanes = program.image.receive_lanes[
                    action.lane_begin : action.lane_begin + action.lane_count
                ]
                for lane in lanes:
                    for word_index in range(lane.word_count):
                        arenas[rank][lane.local_word_offset + word_index] = arenas[
                            rank
                        ][
                            action.buffer_word_offset
                            + lane.buffer_word_offset
                            + word_index
                        ]
                event(
                    rank,
                    TraceKind.RECEIVE_DONE,
                    stage_index,
                    action.operation_token,
                )
            event(rank, TraceKind.RECEIVE_STREAM_DONE, stage_index)

        for rank in range(verification.rank_count):
            event(rank, TraceKind.BARRIER_ENTER, stage_index)
        for rank in range(verification.rank_count):
            event(rank, TraceKind.BARRIER_DONE, stage_index)
        snapshots.append(
            BarrierSnapshot(
                stage_index=stage_index,
                arenas=tuple(tuple(arena) for arena in arenas),
            )
        )

    for rank in range(verification.rank_count):
        event(rank, TraceKind.FINAL, verification.stage_count)
        if len(traces[rank]) > device.pe_programs[rank].image.header.trace_capacity:
            raise AssertionError("verified trace capacity changed in replay")

    return ReplayResult(
        verification=verification,
        initial_arenas=initial_arenas,
        barrier_snapshots=tuple(snapshots),
        packed_transfers=tuple(transfers),
        trace_by_rank=tuple(tuple(trace) for trace in traces),
        final_arenas=tuple(tuple(arena) for arena in arenas),
    )


def replay_causal_line_program(
    device: DeviceProgram,
) -> ReplayResult:
    """Replay only after exact frozen causal-line authority is established."""

    verify_causal_line_program(device)
    return replay_device_program(device)
