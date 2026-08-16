#!/usr/bin/env cs_python
"""Run the M3 exact 2-D allgather-store communication-only gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from m1_reference import frame0_initial_and_rhs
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

WORDS_PER_OWNER = 2
VECTOR_SLOTS = WORDS_PER_OWNER * N_ATOMS
HORIZONTAL_STAGES = WIDTH - 1
VERTICAL_STAGES = HEIGHT - 1
COMPLETION_OK = 1
FINAL_PHASE = 4
COMPLETION_BARRIER_CODE = 0
EXACT_PAYLOAD_WORD_HOPS = WORDS_PER_OWNER * N_ATOMS * (N_ATOMS - 1)
M1_ALLREDUCE_LINKS_PER_LANE = 1154
M1_VECTOR_WORD_HOPS = VECTOR_SLOTS * M1_ALLREDUCE_LINKS_PER_LANE


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", help="compiled M3 allgather output")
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
        help="emit the exact input/oracle record without loading a device",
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


def _sha256_f32(array: np.ndarray) -> str:
    contiguous = np.ascontiguousarray(array, dtype=np.float32)
    return hashlib.sha256(contiguous.view(np.uint8)).hexdigest()


def frame_zero_direction(prepared: PreparedFrame) -> np.ndarray:
    """Return M1's exact frame-zero Jacobi-PCG direction in owner-major form."""

    if prepared.source_timestep != 0:
        raise ValueError("the exchange-only gate is pinned to source timestep zero")
    initial, rhs = frame0_initial_and_rhs(prepared)
    # The normalized t predictor legitimately preserves source -0 signs.  All
    # entries are exact arithmetic zero; the direction itself comes from M^-1b.
    if np.any(initial != np.float32(0.0)):
        raise AssertionError("frame-zero M1 start is not exact zero")
    diag = prepared.diag.reshape(N_ATOMS).astype(np.float32, copy=False)
    if np.any(~np.isfinite(diag)) or np.any(diag <= np.float32(0.0)):
        raise ValueError("Jacobi diagonal must be finite and positive")
    result = np.empty((N_ATOMS, WORDS_PER_OWNER), dtype=np.float32)
    for owner in range(N_ATOMS):
        inverse = np.float32(np.float32(1.0) / diag[owner])
        for rhs_index in range(WORDS_PER_OWNER):
            result[owner, rhs_index] = np.float32(
                inverse * np.float32(rhs[owner, rhs_index])
            )
    if not np.all(np.isfinite(result)):
        raise AssertionError("frame-zero direction contains nonfinite values")
    return result


def expected_global_vector(local_pairs: np.ndarray) -> np.ndarray:
    """Pack owner pairs into M1's ``[p_s(:),p_t(:)]`` global-vector ABI."""

    pairs = np.asarray(local_pairs, dtype=np.float32)
    if pairs.shape != (N_ATOMS, WORDS_PER_OWNER):
        raise ValueError(f"local_pairs must have shape ({N_ATOMS},2)")
    result = np.empty(VECTOR_SLOTS, dtype=np.float32)
    result[:N_ATOMS] = pairs[:, 0]
    result[N_ATOMS:] = pairs[:, 1]
    return result


def expected_status() -> np.ndarray:
    """Return the complete per-PE status tensor required before data acceptance."""

    result = np.zeros((HEIGHT, WIDTH, 8), dtype=np.uint32)
    result[:, :, 0] = COMPLETION_OK
    result[:, :, 1] = np.arange(N_ATOMS, dtype=np.uint32).reshape(HEIGHT, WIDTH)
    result[:, :, 2] = HORIZONTAL_STAGES
    result[:, :, 3] = VERTICAL_STAGES
    result[:, :, 4] = FINAL_PHASE
    result[:, :, 5] = WORDS_PER_OWNER
    result[:, :, 6] = VECTOR_SLOTS
    result[:, :, 7] = COMPLETION_BARRIER_CODE
    return result


def validate_status(status: np.ndarray) -> None:
    """Fail closed unless every PE reports the exact frozen completion ABI."""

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
            "invalid M3 completion status at "
            f"PE ({px},{py}) slot {slot}: observed={int(observed[py, px, slot])}, "
            f"expected={int(expected[py, px, slot])}"
        )


def validate_global_vector(observed: np.ndarray, expected: np.ndarray) -> None:
    """Require all 210 slots on all 105 PEs to match as raw f32 bits."""

    values = np.asarray(observed, dtype=np.float32)
    oracle = np.asarray(expected, dtype=np.float32)
    if values.shape != (HEIGHT, WIDTH, VECTOR_SLOTS):
        raise AssertionError(
            "global_vector shape must be "
            f"({HEIGHT},{WIDTH},{VECTOR_SLOTS}), found {values.shape}"
        )
    if oracle.shape != (VECTOR_SLOTS,):
        raise AssertionError(f"oracle shape must be ({VECTOR_SLOTS},)")
    value_bits = values.view(np.uint32)
    oracle_bits = np.broadcast_to(oracle.view(np.uint32), value_bits.shape)
    mismatch = np.argwhere(value_bits != oracle_bits)
    if mismatch.size:
        py, px, slot = (int(value) for value in mismatch[0])
        raise AssertionError(
            "bitwise allgather mismatch at "
            f"PE ({px},{py}) slot {slot}: observed=0x{value_bits[py, px, slot]:08x}, "
            f"expected=0x{oracle_bits[py, px, slot]:08x}"
        )


def runtime_options(*, keep_simfab_trace: bool) -> dict[str, bool]:
    """Return the explicit SDK trace policy (safe/suppressed by default)."""

    return {"suppress_simfab_trace": not keep_simfab_trace}


def host_record(
    prepared: PreparedFrame, *, suppress_simfab_trace: bool = True
) -> dict[str, object]:
    local_pairs = frame_zero_direction(prepared)
    oracle = expected_global_vector(local_pairs)
    return {
        "experiment": "006_cho105_sparse_wse_m3_2d_allgather_store",
        "target": "host-oracle",
        "dataset_id": DATASET_ID,
        "source_timestep": prepared.source_timestep,
        "rectangle": [WIDTH, HEIGHT],
        "n_atoms": N_ATOMS,
        "words_per_owner": WORDS_PER_OWNER,
        "global_vector_slots_per_pe": VECTOR_SLOTS,
        "local_pair_sha256": _sha256_f32(local_pairs),
        "expected_global_vector_sha256": _sha256_f32(oracle),
        "exchange": {
            "horizontal_stages": HORIZONTAL_STAGES,
            "vertical_stages": VERTICAL_STAGES,
            "payload_word_hops": EXACT_PAYLOAD_WORD_HOPS,
            "completion_allreduce_lanes": 0,
            "completion_barrier": "blocking portal command-stream completion",
        },
        "comparison_control": {
            "m1_allreduce_link_traversals_per_lane": M1_ALLREDUCE_LINKS_PER_LANE,
            "m1_two_rhs_vector_word_hops": M1_VECTOR_WORD_HOPS,
            "speedup_inferred": False,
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

    local_pairs = frame_zero_direction(prepared)
    oracle = expected_global_vector(local_pairs)
    pair_tensor = local_pairs.reshape(HEIGHT, WIDTH, WORDS_PER_OWNER)

    trace_options = runtime_options(keep_simfab_trace=args.keep_simfab_trace)
    runtime_dir = None
    if args.runtime_dir is not None:
        runtime_dir = args.runtime_dir.resolve()
        if not runtime_dir.is_dir():
            raise NotADirectoryError(runtime_dir)
        os.chdir(runtime_dir)
    runner = SdkRuntime(str(compile_path), cmaddr=args.cmaddr, **trace_options)
    names = ("local_pair", "global_vector", "status", "time_words", "time_ref")
    symbols = {name: runner.get_id(name) for name in names}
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
        runner.launch("enable_timer", nonblock=False)
        runner.launch("sync", nonblock=False)
        runner.launch("reference_timestamps", nonblock=False)
        runner.launch("allgather", nonblock=False)

        # Status is transferred and validated before the exchanged payload is
        # copied or interpreted.  A failed/incomplete PE cannot be masked by a
        # coincidentally correct vector on other PEs.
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
    validate_global_vector(global_vectors, oracle)
    time_words = _reshape(raw_time, 6, np.uint16)
    time_ref = _reshape(raw_ref, 3, np.uint16)
    cycles = timing_envelope(time_words, time_ref)
    if cycles <= 0:
        raise AssertionError("allgather timing envelope is not positive")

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
