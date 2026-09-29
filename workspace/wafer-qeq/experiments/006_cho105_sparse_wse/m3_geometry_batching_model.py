#!/usr/bin/env python3
"""Pre-timing structural model and ordered-f32 oracle for Gate E-A."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from typing import Iterator

import numpy as np

import m1_reference as M1
from preprocess import MAX_DEGREE, N_ATOMS, default_dataset_dir, prepare_frame


GEOMETRIES: tuple[tuple[str, int, int], ...] = (
    ("r1", 3, 35),
    ("r2", 35, 3),
    ("r3", 5, 21),
    ("r4", 21, 5),
    ("r5", 7, 15),
    ("r6", 15, 7),
)
PUBLICATION_RTOL = np.float32(2.0e-6)
PUBLICATION_ATOL = np.float32(1.0e-7)
PUBLICATION_MAX_ITERATIONS = 128
PUBLICATION_REPLACE_INTERVAL = 8
PUBLICATION_TOTAL_CHARGE = np.float32(0.0)


def _sha256_array(array: np.ndarray, dtype: np.dtype | type) -> str:
    contiguous = np.ascontiguousarray(array, dtype=dtype)
    return hashlib.sha256(contiguous.view(np.uint8)).hexdigest()


def _f32_bits(values: np.ndarray) -> list[str]:
    bits = np.ascontiguousarray(values, dtype=np.float32).view(np.uint32)
    return [f"0x{int(value):08x}" for value in bits]


@contextmanager
def _ordered_mesh(width: int, height: int) -> Iterator[None]:
    old_width, old_height = M1.WIDTH, M1.HEIGHT
    M1.WIDTH, M1.HEIGHT = width, height
    try:
        yield
    finally:
        M1.WIDTH, M1.HEIGHT = old_width, old_height


def route_record(width: int, height: int) -> dict[str, int]:
    n = width * height
    row = height * width * (width - 1) // 2
    column = width * height * (height - 1) // 2
    broadcast = n - 1
    return {
        "row_reduce_links_per_lane": row,
        "column_reduce_links_per_lane": column,
        "broadcast_links_per_lane": broadcast,
        "total_links_per_lane": row + column + broadcast,
    }


def structural_record(geometry_id: str, width: int, height: int) -> dict[str, object]:
    n = width * height
    if n != N_ATOMS:
        raise ValueError(f"{geometry_id} is not an N={N_ATOMS} rectangle")
    horizontal = n * (width - 1)
    split_vertical = 2 * n * (height - 1)
    batched_vertical = n * (height - 1)
    split_hops = horizontal * 2 + split_vertical * width
    batched_hops = horizontal * 2 + batched_vertical * (2 * width)
    expected_hops = 2 * n * (n - 1)
    if split_hops != expected_hops or batched_hops != expected_hops:
        raise AssertionError("exact-arm word-hop identity failed")
    route = route_record(width, height)
    return {
        "geometry_id": geometry_id,
        "rectangle": [width, height],
        "fabric_dimensions": [width + 7, height + 2],
        "fabric_offsets": [4, 1],
        "dependent_stages": width + height - 2,
        "vendored_allreduce_route": route,
        "control_word_hops_per_gather": 2 * n * route["total_links_per_lane"],
        "exact_word_hops_per_gather": expected_hops,
        "launches_per_gather": {
            "horizontal_pair": horizontal,
            "split_vertical_row": split_vertical,
            "batched_vertical_block": batched_vertical,
            "split_total": horizontal + split_vertical,
            "batched_total": horizontal + batched_vertical,
            "removed_by_batching": split_vertical - batched_vertical,
        },
        "state_machine_tasks_per_pe_per_gather": {
            "split": 7 * (width - 1) + 11 * (height - 1),
            "batched": 7 * (width + height - 2),
            "removed_by_batching": 4 * (height - 1),
        },
    }


def qualify_geometry(
    dataset_dir: Path, geometry_id: str, width: int, height: int
) -> dict[str, object]:
    prepared = prepare_frame(
        dataset_dir,
        timestep=0,
        width=width,
        height=height,
        max_degree=MAX_DEGREE,
    )
    with _ordered_mesh(width, height):
        reference = M1.solve_ordered_f32(
            prepared,
            rtol=float(PUBLICATION_RTOL),
            atol=float(PUBLICATION_ATOL),
            max_iterations=PUBLICATION_MAX_ITERATIONS,
            replace_interval=PUBLICATION_REPLACE_INTERVAL,
            total_charge=float(PUBLICATION_TOTAL_CHARGE),
        )
        gates = M1.validate_candidate(
            prepared,
            reference.charges,
            reference.lagrange_multiplier,
            total_charge=float(PUBLICATION_TOTAL_CHARGE),
        )
    return {
        **structural_record(geometry_id, width, height),
        "ordered_f32_oracle": {
            "stats": reference.stats.tolist(),
            "synchronized_gather_count": int(reference.synchronized_iterations),
            "metrics_f32_bits": _f32_bits(reference.metrics),
            "metrics_sha256": _sha256_array(reference.metrics, np.float32),
            "auxiliary_sha256": _sha256_array(reference.auxiliary, np.float32),
            "charges_sha256": _sha256_array(reference.charges, np.float32),
            "chemistry_gates": asdict(gates),
            "status": "passed",
        },
    }


def build_record(dataset_dir: Path) -> dict[str, object]:
    resolved = dataset_dir.resolve()
    geometries = [
        qualify_geometry(resolved, geometry_id, width, height)
        for geometry_id, width, height in GEOMETRIES
    ]
    first = prepare_frame(resolved, timestep=0)
    return {
        "schema": "waferqeq-m3-geometry-batching-host-qualification-v1",
        "experiment": "006_cho105_sparse_wse_m3_geometry_batching",
        "target": "host-pre-timing-qualification",
        "dataset_id": first.trajectory.dataset_id,
        "source_timestep": 0,
        "n_atoms": N_ATOMS,
        "max_degree": MAX_DEGREE,
        "input_hashes": {
            "chemistry_payload_sha256": first.trajectory.payload_sha256,
            "source_evidence_sha256": first.evidence.payload_sha256,
            "source_frame_sha256": first.source_frame_hashes[first.frame_index],
        },
        "settings": {
            "rtol": float(PUBLICATION_RTOL),
            "rtol_f32_bits": _f32_bits(np.asarray([PUBLICATION_RTOL]))[0],
            "atol": float(PUBLICATION_ATOL),
            "atol_f32_bits": _f32_bits(np.asarray([PUBLICATION_ATOL]))[0],
            "max_iterations": PUBLICATION_MAX_ITERATIONS,
            "replace_interval": PUBLICATION_REPLACE_INTERVAL,
            "total_charge": float(PUBLICATION_TOTAL_CHARGE),
        },
        "geometries": geometries,
        "all_host_chemistry_gates_passed": True,
        "retained_device_timing_inspected": False,
        "status": "passed",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", type=Path, default=default_dataset_dir())
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    record = build_record(args.dataset_dir)
    rendered = json.dumps(record, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        output = args.output.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(rendered)
    print(rendered, end="")


if __name__ == "__main__":
    main()
