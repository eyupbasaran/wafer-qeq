"""Deterministic source-package and upload-image emitter for Experiment016.

This module does not invoke ``cslc`` and does not launch a simulator.  It
materializes an SDK-2.10-facing compile candidate into a fresh directory,
including byte-checked copies of the vendored all-reduce dependency and exact
little-endian host/device images for the three-PE poison line.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct
from typing import Any

from .abi import (
    UNUSED_POISON,
    DeviceLogicalContract,
    content_addressed_program_digest,
    encode_program_bytes,
    encode_program_words,
)
from .lowering import (
    CausalLineFixture,
    lower_causal_line,
    minimal_causal_line_fixture,
)
from .replay import replay_causal_line_program
from .verify import verify_causal_line_program


PROGRAM_WORD_CAPACITY = 64
ARENA_WORD_CAPACITY = 8
STATUS_WORD_CAPACITY = 16
TRACE_EVENT_CAPACITY = 32
TRACE_EVENT_WORDS = 4
TRACE_WORD_CAPACITY = TRACE_EVENT_CAPACITY * TRACE_EVENT_WORDS

COMPLETION_OK = 1
COMPLETION_VALIDATED = 3
PHASE_IDLE = 0
PHASE_DONE = 3

IMAGE_SCHEMA = "waferqeq.experiment016.line-image.v2"
PACKAGE_SCHEMA = "waferqeq.experiment016.source-package.v2"
UPLOAD_TRANSDUCTION = (
    "canonical LE-u32 bytes -> parsed unsigned u32 scalars -> "
    "SDK MEMCPY_32BIT COL_MAJOR upload"
)

EXPERIMENT_DIR = Path(__file__).resolve().parent
EXPERIMENTS_DIR = EXPERIMENT_DIR.parent
VENDORED_ALLREDUCE_DIR = (
    EXPERIMENTS_DIR
    / "006_cho105_sparse_wse"
    / "third_party"
    / "cerebras_allreduce"
)

VENDORED_ALLREDUCE_SHA256 = {
    "layout.csl": "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3",
    "pe.csl": "6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb",
    "LICENSE": "c95bae1d1ce0235ecccd3560b772ec1efb97f348a79f0fbe0a634f0c2ccefe2c",
    "NOTICE": "4d11985db5d873fea6df34936daca4e69fa0e57bf10ab4a35e16aba91e7a4448",
}


class SourcePackageError(RuntimeError):
    """A deterministic source package could not be emitted safely."""


@dataclass(frozen=True, slots=True)
class RankLineImage:
    """One PE's exact fixed-capacity upload and expected readback arrays."""

    rank: int
    encoded_program_words: int
    program_upload_words: tuple[int, ...]
    initial_arena_words: tuple[int, ...]
    validation_status_words: tuple[int, ...]
    final_arena_words: tuple[int, ...]
    final_status_words: tuple[int, ...]
    final_trace_words: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class LineImageBundle:
    """The complete three-rank source-independent run image."""

    image_sha256: str
    device_program_sha256: str
    rank_count: int
    stage_count: int
    operation_count: int
    logical_contract: DeviceLogicalContract
    ranks: tuple[RankLineImage, ...]


@dataclass(frozen=True, slots=True)
class EmittedSourcePackage:
    """Paths and digest facts for one fresh emitted package."""

    root: Path
    image_sha256: str
    device_program_sha256: str
    manifest_sha256: str
    file_sha256: tuple[tuple[str, str], ...]


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _u32_bytes(words: tuple[int, ...]) -> bytes:
    return struct.pack(f"<{len(words)}I", *words)


def _expected_validation_status(
    rank: int,
    magic: int,
    tag: tuple[int, int, int, int],
) -> tuple[int, ...]:
    return (
        COMPLETION_VALIDATED,
        rank,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        magic,
        *tag,
        PHASE_IDLE,
        0,
    )


def _expected_final_status(
    *,
    rank: int,
    stage_count: int,
    send_count: int,
    receive_count: int,
    trace_count: int,
    magic: int,
    tag: tuple[int, int, int, int],
) -> tuple[int, ...]:
    return (
        COMPLETION_OK,
        rank,
        0,
        stage_count,
        send_count,
        receive_count,
        stage_count,
        0,
        trace_count,
        magic,
        *tag,
        PHASE_DONE,
        0,
    )


def _trace_words(events: tuple[Any, ...]) -> tuple[int, ...]:
    words: list[int] = []
    for event in events:
        words.extend(
            (
                int(event.kind),
                event.rank,
                event.stage_index,
                event.operation_token,
            )
        )
    if len(words) > TRACE_WORD_CAPACITY:
        raise SourcePackageError("replay trace exceeds the fixed device capacity")
    words.extend([0] * (TRACE_WORD_CAPACITY - len(words)))
    return tuple(words)


def _bundle_digest(
    ranks: tuple[RankLineImage, ...],
    contract: DeviceLogicalContract,
    device_program_sha256: str,
) -> str:
    digest = hashlib.sha256()
    digest.update(IMAGE_SCHEMA.encode("ascii") + b"\0")
    digest.update(bytes.fromhex(device_program_sha256))
    digest.update(contract.contract_id.encode("utf-8") + b"\0")
    digest.update(struct.pack("<I", int(contract.send_provenance_rule)))
    for marker, bindings in (
        (b"R", contract.allowed_root_sources),
        (b"T", contract.required_terminal_destinations),
    ):
        digest.update(marker + struct.pack("<I", len(bindings)))
        for binding in bindings:
            digest.update(
                struct.pack(
                    "<4I",
                    binding.rank,
                    binding.value_token,
                    binding.local_word_offset,
                    binding.word_count,
                )
            )
    for image in ranks:
        digest.update(struct.pack("<I", image.rank))
        digest.update(_u32_bytes(image.program_upload_words))
        digest.update(_u32_bytes(image.initial_arena_words))
        digest.update(_u32_bytes(image.validation_status_words))
        digest.update(_u32_bytes(image.final_arena_words))
        digest.update(_u32_bytes(image.final_status_words))
        digest.update(_u32_bytes(image.final_trace_words))
    return digest.hexdigest()


def build_line_image_bundle(
    fixture: CausalLineFixture | None = None,
) -> LineImageBundle:
    """Build and host-verify every exact upload/readback word.

    ``encode_program_bytes`` remains the canonical LE-u32 ABI.  The emitted
    ``program-rank-*.bin`` files preserve those bytes plus LE poison padding.
    For the SDK call, the wrapper must parse each four-byte little-endian word
    into an unsigned scalar and upload those values as 32-bit words.
    """

    frozen_fixture = minimal_causal_line_fixture()
    if fixture is not None and fixture != frozen_fixture:
        raise SourcePackageError(
            "authoritative line images permit only the frozen minimal fixture"
        )
    device = lower_causal_line(frozen_fixture)
    verification = verify_causal_line_program(device)
    replay = replay_causal_line_program(device)
    device_program_sha256 = content_addressed_program_digest(device)
    ranks: list[RankLineImage] = []
    for rank, pe_program in enumerate(device.pe_programs):
        encoded_words = encode_program_words(pe_program.image)
        canonical_bytes = encode_program_bytes(pe_program.image)
        if canonical_bytes != _u32_bytes(encoded_words):
            raise AssertionError("LE-u32 encoder and word encoder disagree")
        if len(encoded_words) > PROGRAM_WORD_CAPACITY:
            raise SourcePackageError(
                f"rank {rank} program needs {len(encoded_words)} words"
            )
        program_words = (
            *encoded_words,
            *(
                [UNUSED_POISON]
                * (PROGRAM_WORD_CAPACITY - len(encoded_words))
            ),
        )
        initial_arena = pe_program.initial_arena
        if len(initial_arena) != ARENA_WORD_CAPACITY:
            raise SourcePackageError(
                f"rank {rank} arena differs from fixed device capacity"
            )
        trace_events = replay.trace_by_rank[rank]
        trace_words = _trace_words(trace_events)
        tag = pe_program.image.header.program_tag
        validation_status = _expected_validation_status(
            rank,
            pe_program.image.header.magic,
            tag,
        )
        final_status = _expected_final_status(
            rank=rank,
            stage_count=verification.stage_count,
            send_count=len(pe_program.image.send_actions),
            receive_count=len(pe_program.image.receive_actions),
            trace_count=len(trace_events),
            magic=pe_program.image.header.magic,
            tag=tag,
        )
        if len(validation_status) != STATUS_WORD_CAPACITY:
            raise AssertionError("validation status width differs")
        if len(final_status) != STATUS_WORD_CAPACITY:
            raise AssertionError("final status width differs")
        ranks.append(
            RankLineImage(
                rank=rank,
                encoded_program_words=len(encoded_words),
                program_upload_words=tuple(program_words),
                initial_arena_words=initial_arena,
                validation_status_words=validation_status,
                final_arena_words=replay.final_arenas[rank],
                final_status_words=final_status,
                final_trace_words=trace_words,
            )
        )

    rank_images = tuple(ranks)
    return LineImageBundle(
        image_sha256=_bundle_digest(
            rank_images,
            device.logical_contract,
            device_program_sha256,
        ),
        device_program_sha256=device_program_sha256,
        rank_count=verification.rank_count,
        stage_count=verification.stage_count,
        operation_count=verification.operation_count,
        logical_contract=device.logical_contract,
        ranks=rank_images,
    )


def _rank_json(image: RankLineImage) -> dict[str, Any]:
    return {
        "rank": image.rank,
        "encoded_program_words": image.encoded_program_words,
        "program_upload_words": list(image.program_upload_words),
        "initial_arena_words": list(image.initial_arena_words),
        "validation_status_words": list(image.validation_status_words),
        "final_arena_words": list(image.final_arena_words),
        "final_status_words": list(image.final_status_words),
        "final_trace_words": list(image.final_trace_words),
    }


def line_image_json(bundle: LineImageBundle) -> bytes:
    """Return the canonical JSON representation of an image bundle."""

    payload = {
        "schema": IMAGE_SCHEMA,
        "image_sha256": bundle.image_sha256,
        "device_program_sha256": bundle.device_program_sha256,
        "abi": {
            "wire": "little-endian u32",
            "sdk_upload": "MEMCPY_32BIT",
            "sdk_order": "COL_MAJOR",
            "transduction": UPLOAD_TRANSDUCTION,
        },
        "capacities": {
            "program_words_per_pe": PROGRAM_WORD_CAPACITY,
            "arena_words_per_pe": ARENA_WORD_CAPACITY,
            "status_words_per_pe": STATUS_WORD_CAPACITY,
            "trace_events_per_pe": TRACE_EVENT_CAPACITY,
            "trace_words_per_event": TRACE_EVENT_WORDS,
            "trace_words_per_pe": TRACE_WORD_CAPACITY,
        },
        "logical_contract": {
            "contract_id": bundle.logical_contract.contract_id,
            "send_provenance_rule": int(
                bundle.logical_contract.send_provenance_rule
            ),
            "allowed_root_sources": [
                {
                    "rank": binding.rank,
                    "value_token": binding.value_token,
                    "local_word_offset": binding.local_word_offset,
                    "word_count": binding.word_count,
                }
                for binding in bundle.logical_contract.allowed_root_sources
            ],
            "required_terminal_destinations": [
                {
                    "rank": binding.rank,
                    "value_token": binding.value_token,
                    "local_word_offset": binding.local_word_offset,
                    "word_count": binding.word_count,
                }
                for binding in (
                    bundle.logical_contract.required_terminal_destinations
                )
            ],
        },
        "rank_count": bundle.rank_count,
        "stage_count": bundle.stage_count,
        "operation_count": bundle.operation_count,
        "ranks": [_rank_json(image) for image in bundle.ranks],
    }
    return (
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    ).encode("ascii")


def compile_request_json() -> bytes:
    """Return a documentary, never-executed SDK 2.10 compile request."""

    payload = {
        "schema": PACKAGE_SCHEMA,
        "working_directory": ".",
        "argv": [
            "cslc",
            "./layout.csl",
            "--arch=wse3",
            "--fabric-dims=10,3",
            "--fabric-offsets=4,1",
            "--params=width:3,height:1,REDUCE_COLOR_ID:8",
            "--memcpy",
            "--channels=1",
            "--width-west-buf=0",
            "--width-east-buf=0",
            "-o",
            "out",
            "--out-routes",
        ],
        "execution_authorized": False,
        "required_next_gate": "trusted SDK 2.10 compile audit",
    }
    return (
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    ).encode("ascii")


def _checked_vendor_payload(name: str) -> bytes:
    path = VENDORED_ALLREDUCE_DIR / name
    if not path.is_file() or path.is_symlink():
        raise SourcePackageError(
            f"vendored all-reduce dependency is not a regular file: {path}"
        )
    payload = path.read_bytes()
    observed = _sha256(payload)
    expected = VENDORED_ALLREDUCE_SHA256[name]
    if observed != expected:
        raise SourcePackageError(
            f"vendored all-reduce {name} SHA-256 differs: {observed}"
        )
    return payload


def _write_fresh(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def emit_source_package(
    output_dir: str | Path,
    fixture: CausalLineFixture | None = None,
) -> EmittedSourcePackage:
    """Emit one fresh, content-addressed, non-executable source package."""

    root = Path(output_dir)
    if root.exists() or root.is_symlink():
        raise FileExistsError(root)
    if not root.parent.is_dir():
        raise NotADirectoryError(root.parent)

    bundle = build_line_image_bundle(fixture)
    payloads: dict[str, bytes] = {
        "layout.csl": (EXPERIMENT_DIR / "layout.csl").read_bytes(),
        "pe.csl": (EXPERIMENT_DIR / "pe.csl").read_bytes(),
        "line-image.json": line_image_json(bundle),
        "compile-request.json": compile_request_json(),
    }
    for name in VENDORED_ALLREDUCE_SHA256:
        payloads[f"third_party/cerebras_allreduce/{name}"] = (
            _checked_vendor_payload(name)
        )
    for image in bundle.ranks:
        prefix = f"images/rank-{image.rank}"
        payloads[f"{prefix}/program.bin"] = _u32_bytes(
            image.program_upload_words
        )
        payloads[f"{prefix}/arena-initial.bin"] = _u32_bytes(
            image.initial_arena_words
        )
        payloads[f"{prefix}/status-validation-expected.bin"] = _u32_bytes(
            image.validation_status_words
        )
        payloads[f"{prefix}/arena-final-expected.bin"] = _u32_bytes(
            image.final_arena_words
        )
        payloads[f"{prefix}/status-final-expected.bin"] = _u32_bytes(
            image.final_status_words
        )
        payloads[f"{prefix}/trace-final-expected.bin"] = _u32_bytes(
            image.final_trace_words
        )

    file_sha256 = tuple(
        sorted((name, _sha256(payload)) for name, payload in payloads.items())
    )
    root.mkdir()
    for name, payload in sorted(payloads.items()):
        _write_fresh(root / name, payload)

    manifest_payload = (
        json.dumps(
            {
                "schema": PACKAGE_SCHEMA,
                "image_sha256": bundle.image_sha256,
                "device_program_sha256": bundle.device_program_sha256,
                "launch_enabled": False,
                "files": [
                    {"path": name, "sha256": digest}
                    for name, digest in file_sha256
                ],
            },
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
        )
        + "\n"
    ).encode("ascii")
    _write_fresh(root / "manifest.json", manifest_payload)
    return EmittedSourcePackage(
        root=root,
        image_sha256=bundle.image_sha256,
        device_program_sha256=bundle.device_program_sha256,
        manifest_sha256=_sha256(manifest_payload),
        file_sha256=file_sha256,
    )
