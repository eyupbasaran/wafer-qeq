#!/usr/bin/env cs_python
"""Run the M3 exact Hamiltonian-snake allgather-store gate.

The device contract intentionally mirrors ``run_m3_allgather.py``: it exports
``local_pair``, ``global_vector``, ``status``, ``time_words``, and ``time_ref``
and provides ``enable_timer``, ``sync``, ``reference_timestamps``, and the
snake-specific ``snake_allgather``.  Only the exchange route and completion
metadata differ.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

from preprocess import (
    DATASET_ID,
    HEIGHT,
    N_ATOMS,
    WIDTH,
    PreparedFrame,
    default_dataset_dir,
    prepare_frame,
)
from run_m1 import _copy_d2h, _copy_h2d, _reshape, timing_envelope
import run_m3_allgather as EXACT

WORDS_PER_OWNER = EXACT.WORDS_PER_OWNER
VECTOR_SLOTS = EXACT.VECTOR_SLOTS
PATH_EDGES = N_ATOMS - 1
MAX_DEPENDENT_STAGES = PATH_EDGES
COMPLETION_OK = 1
FINAL_PHASE = 4
COMPLETION_BARRIER_CODE = 0
SOURCE_COUNTED_PAYLOAD_WORD_HOPS = WORDS_PER_OWNER * N_ATOMS * PATH_EDGES

# These names are an explicit host/CSL ABI assumption, not name discovery.
DEVICE_SYMBOLS = (
    "local_pair",
    "global_vector",
    "status",
    "time_words",
    "time_ref",
)
ENTRY_POINTS = (
    "enable_timer",
    "sync",
    "reference_timestamps",
    "snake_allgather",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", help="compiled M3 snake output")
    parser.add_argument("--cmaddr", help="IP:port for a CS system")
    parser.add_argument("--dataset-dir", type=Path, default=default_dataset_dir())
    parser.add_argument("--timestep", type=int, default=0)
    parser.add_argument(
        "--runtime-dir",
        type=Path,
        help=(
            "existing directory for simulator logs and statistics; the runner "
            "changes directory only after resolving all input paths"
        ),
    )
    parser.add_argument(
        "--host-only",
        action="store_true",
        help="emit the matched input/oracle record without loading a device",
    )
    parser.add_argument(
        "--keep-simfab-trace",
        action="store_true",
        help=(
            "retain the very large simulator instruction trace; suppressed "
            "by default"
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="optional new path for the pretty machine-readable result",
    )
    return parser.parse_args()


def snake_path_positions() -> np.ndarray:
    """Return each row-major PE's position on the Hamiltonian snake."""

    result = np.empty((HEIGHT, WIDTH), dtype=np.uint32)
    for py in range(HEIGHT):
        for px in range(WIDTH):
            path_x = px if py % 2 == 0 else WIDTH - 1 - px
            result[py, px] = py * WIDTH + path_x
    return result


def expected_status() -> np.ndarray:
    """Return the complete snake-specific status tensor required by the host."""

    ranks = np.arange(N_ATOMS, dtype=np.uint32).reshape(HEIGHT, WIDTH)
    positions = snake_path_positions()
    result = np.zeros((HEIGHT, WIDTH, 8), dtype=np.uint32)
    result[:, :, 0] = COMPLETION_OK
    result[:, :, 1] = ranks
    result[:, :, 2] = positions
    result[:, :, 3] = np.uint32(PATH_EDGES) - positions
    result[:, :, 4] = FINAL_PHASE
    result[:, :, 5] = WORDS_PER_OWNER
    result[:, :, 6] = VECTOR_SLOTS
    result[:, :, 7] = COMPLETION_BARRIER_CODE
    return result


def validate_status(status: np.ndarray) -> None:
    """Fail closed unless every PE reports the exact frozen snake ABI."""

    observed = np.asarray(status, dtype=np.uint32)
    expected = expected_status()
    if observed.shape != expected.shape:
        raise AssertionError(
            f"status shape {observed.shape} does not match {expected.shape}"
        )
    mismatch = np.argwhere(observed != expected)
    if mismatch.size:
        py, px, slot = (int(value) for value in mismatch[0])
        raise AssertionError(
            "invalid M3 snake completion status at "
            f"PE ({px},{py}) slot {slot}: observed={int(observed[py, px, slot])}, "
            f"expected={int(expected[py, px, slot])}"
        )


def runtime_options(*, keep_simfab_trace: bool) -> dict[str, bool]:
    """Return the explicit SDK trace policy (suppressed by default)."""

    return {"suppress_simfab_trace": not keep_simfab_trace}


def host_record(
    prepared: PreparedFrame, *, suppress_simfab_trace: bool = True
) -> dict[str, object]:
    local_pairs = EXACT.frame_zero_direction(prepared)
    oracle = EXACT.expected_global_vector(local_pairs)
    return {
        "experiment": "006_cho105_sparse_wse_m3_hamiltonian_snake_allgather_store",
        "target": "host-oracle",
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "rectangle": [WIDTH, HEIGHT],
        "n_atoms": N_ATOMS,
        "words_per_owner": WORDS_PER_OWNER,
        "global_vector_slots_per_pe": VECTOR_SLOTS,
        "local_pair_sha256": EXACT._sha256_f32(local_pairs),
        "expected_global_vector_sha256": EXACT._sha256_f32(oracle),
        "exchange": {
            "implementation": "bidirectional-hamiltonian-snake-store",
            "path_nodes": N_ATOMS,
            "path_edges": PATH_EDGES,
            "maximum_dependent_stages": MAX_DEPENDENT_STAGES,
            "payload_word_hops": SOURCE_COUNTED_PAYLOAD_WORD_HOPS,
            "payload_word_hops_provenance": "source-counted: 2*N*(N-1)",
            "completion_allreduce_lanes": 0,
            "completion_barrier": "blocking portal command-stream completion",
        },
        "comparison_control": {
            "matched_2d_allgather_input": True,
            "matched_output_packing": "[p_s(:),p_t(:)]",
            "two_d_allgather_payload_word_hops": EXACT.EXACT_PAYLOAD_WORD_HOPS,
            "equal_payload_word_hops": (
                SOURCE_COUNTED_PAYLOAD_WORD_HOPS
                == EXACT.EXACT_PAYLOAD_WORD_HOPS
            ),
            "speedup_inferred": False,
            "reason": (
                "equal logical traffic does not determine simulator cycles; "
                "dependency depth and task overhead must be measured"
            ),
        },
        "runtime": {"suppress_simfab_trace": suppress_simfab_trace},
        "status": "oracle-ready",
    }


def run_device(args: argparse.Namespace, prepared: PreparedFrame) -> dict[str, object]:
    if not args.name:
        raise ValueError("--name is required for a device run")
    from cerebras.sdk.runtime.sdkruntimepybind import (  # pylint: disable=import-error,no-name-in-module
        MemcpyDataType,
        MemcpyOrder,
        SdkRuntime,
    )

    compile_path = Path(args.name).resolve()
    with (compile_path / "out.json").open(encoding="utf-8") as handle:
        params = json.load(handle)["params"]
    for key, expected in (("width", WIDTH), ("height", HEIGHT), ("N", N_ATOMS)):
        if int(params[key]) != expected:
            raise ValueError(
                f"compiled {key}={params[key]} does not match expected {expected}"
            )
    if int(params["REDUCE_COLOR_ID"]) != 8:
        raise ValueError("compiled REDUCE_COLOR_ID must be 8")

    local_pairs = EXACT.frame_zero_direction(prepared)
    oracle = EXACT.expected_global_vector(local_pairs)
    pair_tensor = local_pairs.reshape(HEIGHT, WIDTH, WORDS_PER_OWNER)
    trace_options = runtime_options(keep_simfab_trace=args.keep_simfab_trace)

    runtime_dir = None
    if args.runtime_dir is not None:
        runtime_dir = args.runtime_dir.resolve()
        if not runtime_dir.is_dir():
            raise NotADirectoryError(runtime_dir)
        os.chdir(runtime_dir)
    runner = SdkRuntime(str(compile_path), cmaddr=args.cmaddr, **trace_options)
    symbols = {name: runner.get_id(name) for name in DEVICE_SYMBOLS}
    order = MemcpyOrder.COL_MAJOR
    word32 = MemcpyDataType.MEMCPY_32BIT

    runner.load()
    runner.run()
    try:
        _copy_h2d(
            runner,
            symbols["local_pair"],
            pair_tensor,
            WORDS_PER_OWNER,
            word32,
            order,
        )
        runner.launch(ENTRY_POINTS[0], nonblock=False)
        runner.launch(ENTRY_POINTS[1], nonblock=False)
        runner.launch(ENTRY_POINTS[2], nonblock=False)
        runner.launch(ENTRY_POINTS[3], nonblock=False)

        # Completion metadata is accepted before any exchanged payload is
        # copied or interpreted, so incomplete PEs cannot be hidden by data.
        raw_status = _copy_d2h(
            runner, symbols["status"], 8, np.uint32, word32, order
        )
        status = _reshape(raw_status, 8, np.uint32)
        validate_status(status)

        raw_vector = _copy_d2h(
            runner,
            symbols["global_vector"],
            VECTOR_SLOTS,
            np.float32,
            word32,
            order,
        )
        raw_time = _copy_d2h(
            runner,
            symbols["time_words"],
            6,
            np.uint32,
            MemcpyDataType.MEMCPY_16BIT,
            order,
        )
        raw_ref = _copy_d2h(
            runner,
            symbols["time_ref"],
            3,
            np.uint32,
            MemcpyDataType.MEMCPY_16BIT,
            order,
        )
    finally:
        runner.stop()

    global_vectors = _reshape(raw_vector, VECTOR_SLOTS, np.float32)
    EXACT.validate_global_vector(global_vectors, oracle)
    time_words = _reshape(raw_time, 6, np.uint16)
    time_ref = _reshape(raw_ref, 3, np.uint16)
    cycles = timing_envelope(time_words, time_ref)
    if cycles <= 0:
        raise AssertionError("snake timing envelope is not positive")

    record = host_record(
        prepared,
        suppress_simfab_trace=trace_options["suppress_simfab_trace"],
    )
    record["runtime"]["isolated_working_directory"] = runtime_dir is not None
    record.update(
        {
            "target": "wse3-fabric-simulator",
            "simulator_cycles": cycles,
            "verified_pe_vectors": N_ATOMS,
            "verified_f32_slots": N_ATOMS * VECTOR_SLOTS,
            "validation": "uint32-bitwise-equality",
            "final_phase": int(status[0, 0, 4]),
            "status": "passed",
        }
    )
    return record


def _emit(record: dict[str, object], output: Path | None) -> None:
    compact = json.dumps(record, sort_keys=True, separators=(",", ":"))
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(record, handle, indent=2, sort_keys=True)
            handle.write("\n")
    print("RESULT_JSON=" + compact)


def main() -> None:
    args = parse_args()
    prepared = prepare_frame(args.dataset_dir, timestep=args.timestep)
    if args.host_only or not args.name:
        record = host_record(
            prepared,
            suppress_simfab_trace=not args.keep_simfab_trace,
        )
    else:
        record = run_device(args, prepared)
    _emit(record, args.output)


if __name__ == "__main__":
    main()
