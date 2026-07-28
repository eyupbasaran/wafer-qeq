"""Fail-closed host run plan for the Experiment016 poison line.

The module defines every future SDK transfer, launch, and exact readback, but
does not import the Cerebras runtime and cannot execute a device image.  Launch
remains disabled until a separate trusted SDK 2.10 compile-audit authority is
implemented and bound to a content-addressed output directory.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .emit_line_image import (
    LineImageBundle,
    build_line_image_bundle,
)
from .lowering import CausalLineFixture


MESH_WIDTH = 3
MESH_HEIGHT = 1


class LaunchDisabledError(RuntimeError):
    """Execution is unavailable because no trusted compile audit exists."""


@dataclass(frozen=True, slots=True)
class SdkRectangleContract:
    """Arguments shared by every future SdkRuntime rectangle transfer."""

    x: int = 0
    y: int = 0
    width: int = MESH_WIDTH
    height: int = MESH_HEIGHT
    streaming: bool = False
    data_type: str = "MEMCPY_32BIT"
    order: str = "COL_MAJOR"
    nonblock: bool = False


@dataclass(frozen=True, slots=True)
class TransferContract:
    """One exact H2D upload or D2H equality check."""

    phase: str
    direction: str
    symbol: str
    local_words: int
    colmajor_words: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class LaunchContract:
    """One future blocking entrypoint launch."""

    phase: str
    entrypoint: str
    nonblock: bool = False


@dataclass(frozen=True, slots=True)
class StopContract:
    """The unconditional runtime cleanup required after every U0 attempt."""

    phase: str = "cleanup"
    operation: str = "stop"
    always: bool = True


U0Contract = TransferContract | LaunchContract | StopContract


@dataclass(frozen=True, slots=True)
class LineRunPlan:
    """Complete, non-executable SDK plan for one exact poison-line run."""

    image_sha256: str
    rectangle: SdkRectangleContract
    uploads: tuple[TransferContract, ...]
    upload_readbacks: tuple[TransferContract, ...]
    launches: tuple[LaunchContract, ...]
    validation_readbacks: tuple[TransferContract, ...]
    final_readbacks: tuple[TransferContract, ...]
    stop: StopContract

    @property
    def u0_transaction(self) -> tuple[U0Contract, ...]:
        """List the 14 U0 operations in their exact required order."""

        if len(self.launches) != 2:
            raise ValueError("the line plan requires exactly two launches")
        return (
            *self.uploads,
            *self.upload_readbacks,
            self.launches[0],
            *self.validation_readbacks,
            self.launches[1],
            *self.final_readbacks,
            self.stop,
        )


def _flatten_colmajor(
    per_rank_words: tuple[tuple[int, ...], ...],
) -> tuple[int, ...]:
    """Flatten ``[height=1,width=3,local_words]`` for COL_MAJOR memcpy."""

    if len(per_rank_words) != MESH_WIDTH:
        raise ValueError("the line plan requires exactly three rank arrays")
    local_words = len(per_rank_words[0])
    if any(len(words) != local_words for words in per_rank_words):
        raise ValueError("rank arrays have different local lengths")
    return tuple(
        per_rank_words[rank][local_word]
        for local_word in range(local_words)
        for rank in range(MESH_WIDTH)
    )


def _transfer(
    *,
    phase: str,
    direction: str,
    symbol: str,
    per_rank_words: tuple[tuple[int, ...], ...],
) -> TransferContract:
    if direction not in {"h2d", "d2h-exact"}:
        raise ValueError(f"unknown transfer direction: {direction}")
    return TransferContract(
        phase=phase,
        direction=direction,
        symbol=symbol,
        local_words=len(per_rank_words[0]),
        colmajor_words=_flatten_colmajor(per_rank_words),
    )


def build_line_run_plan(
    fixture: CausalLineFixture | None = None,
) -> LineRunPlan:
    """Construct the exact future SDK transaction without executing it."""

    bundle: LineImageBundle = build_line_image_bundle(fixture)
    programs = tuple(image.program_upload_words for image in bundle.ranks)
    initial_arenas = tuple(image.initial_arena_words for image in bundle.ranks)
    validation_status = tuple(image.validation_status_words for image in bundle.ranks)
    final_arenas = tuple(image.final_arena_words for image in bundle.ranks)
    final_status = tuple(image.final_status_words for image in bundle.ranks)
    final_trace = tuple(image.final_trace_words for image in bundle.ranks)

    uploads = (
        _transfer(
            phase="upload",
            direction="h2d",
            symbol="program",
            per_rank_words=programs,
        ),
        _transfer(
            phase="upload",
            direction="h2d",
            symbol="arena",
            per_rank_words=initial_arenas,
        ),
    )
    upload_readbacks = (
        _transfer(
            phase="pre-validation-readback",
            direction="d2h-exact",
            symbol="program",
            per_rank_words=programs,
        ),
        _transfer(
            phase="pre-validation-readback",
            direction="d2h-exact",
            symbol="arena",
            per_rank_words=initial_arenas,
        ),
    )
    validation_readbacks = (
        _transfer(
            phase="post-validation-readback",
            direction="d2h-exact",
            symbol="status",
            per_rank_words=validation_status,
        ),
        _transfer(
            phase="post-validation-readback",
            direction="d2h-exact",
            symbol="program",
            per_rank_words=programs,
        ),
        _transfer(
            phase="post-validation-readback",
            direction="d2h-exact",
            symbol="arena",
            per_rank_words=initial_arenas,
        ),
    )
    final_readbacks = (
        _transfer(
            phase="final-readback",
            direction="d2h-exact",
            symbol="arena",
            per_rank_words=final_arenas,
        ),
        _transfer(
            phase="final-readback",
            direction="d2h-exact",
            symbol="status",
            per_rank_words=final_status,
        ),
        _transfer(
            phase="final-readback",
            direction="d2h-exact",
            symbol="trace",
            per_rank_words=final_trace,
        ),
        _transfer(
            phase="final-readback",
            direction="d2h-exact",
            symbol="program",
            per_rank_words=programs,
        ),
    )
    return LineRunPlan(
        image_sha256=bundle.image_sha256,
        rectangle=SdkRectangleContract(),
        uploads=uploads,
        upload_readbacks=upload_readbacks,
        launches=(
            LaunchContract("device-precheck", "reset_and_validate"),
            LaunchContract("causal-line", "run_program"),
        ),
        validation_readbacks=validation_readbacks,
        final_readbacks=final_readbacks,
        stop=StopContract(),
    )


def launch_line(
    compile_path: str | Path,
    *,
    fixture: CausalLineFixture | None = None,
) -> None:
    """Refuse execution until an independently trusted compile audit exists."""

    del compile_path, fixture
    raise LaunchDisabledError(
        "Experiment016 launch is disabled: there is no trusted SDK 2.10 "
        "compile audit or content-addressed runtime authority yet"
    )
