#!/usr/bin/env python3
"""Fail-fast host and source checks for experiment 006 M0."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from preprocess import (
    HEIGHT,
    MAX_DEGREE,
    N_ATOMS,
    WIDTH,
    default_dataset_dir,
    prepare_frame,
)


ROOT = Path(__file__).resolve().parent
VENDOR_HASHES = {
    "layout.csl": "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3",
    "pe.csl": "6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb",
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(dataset_dir: Path) -> dict[str, object]:
    prepared = prepare_frame(dataset_dir, timestep=0)

    expected_shapes = {
        "diag": ((HEIGHT, WIDTH, 1), np.dtype(np.float32)),
        "row_length": ((HEIGHT, WIDTH, 1), np.dtype(np.uint32)),
        "columns": ((HEIGHT, WIDTH, MAX_DEGREE), np.dtype(np.uint32)),
        "values": ((HEIGHT, WIDTH, MAX_DEGREE), np.dtype(np.float32)),
        "p_local": ((HEIGHT, WIDTH, 2), np.dtype(np.float32)),
        "expected_ap": ((HEIGHT, WIDTH, 2), np.dtype(np.float32)),
    }
    for name, (shape, dtype) in expected_shapes.items():
        value = getattr(prepared, name)
        if value.shape != shape or value.dtype != dtype:
            raise AssertionError(
                f"{name}: expected shape/dtype {shape}/{dtype}, got {value.shape}/{value.dtype}"
            )

    exact = {
        "frames": len(prepared.trajectory.frames),
        "atoms": prepared.trajectory.n_atoms,
        "frame0_edges": prepared.frame_edge_count,
        "union_edges": prepared.union_edge_count,
        "intersection_edges": prepared.intersection_edge_count,
        "max_union_degree": prepared.max_degree,
    }
    expected_exact = {
        "frames": 16,
        "atoms": N_ATOMS,
        "frame0_edges": 2067,
        "union_edges": 2074,
        "intersection_edges": 2061,
        "max_union_degree": 66,
    }
    if exact != expected_exact:
        raise AssertionError(f"exact-payload invariants changed: {exact}")

    rhs_t = prepared.expected_rhs[:, :, 1]
    if not np.array_equal(rhs_t, np.ones((HEIGHT, WIDTH), dtype=np.float32)):
        raise AssertionError("canonical WaferQEq t right-hand side is not exactly +1")
    raw_t = prepared.evidence.arrays["source_t_final_raw"][0].astype(np.float32)
    np.testing.assert_array_equal(prepared.p_local[:, :, 1], -raw_t.reshape(HEIGHT, WIDTH))

    residual = np.abs(
        prepared.expected_ap.astype(np.float64)
        - prepared.expected_rhs.astype(np.float64)
    )
    max_residual = float(residual.max())
    if max_residual > 3.0e-6:
        raise AssertionError(f"frame-0 final-vector residual too large: {max_residual}")

    vendor_dir = ROOT / "third_party" / "cerebras_allreduce"
    for filename, digest in VENDOR_HASHES.items():
        if _sha256(vendor_dir / filename) != digest:
            raise AssertionError(f"vendored {filename} differs from SDK 2.10.0 source")
    for filename in ("LICENSE", "NOTICE"):
        if not (vendor_dir / filename).is_file():
            raise AssertionError(f"missing third-party {filename}")

    layout = (ROOT / "layout.csl").read_text(encoding="utf-8")
    pe = (ROOT / "pe.csl").read_text(encoding="utf-8")
    source_markers = {
        "layout rectangle": "width == 15 and height == 7" in layout,
        "layout vendor module": "third_party/cerebras_allreduce/layout.csl" in layout,
        "pe vendor module": "third_party/cerebras_allreduce/pe.csl" in pe,
        "dual replication": "reduce_mod.allreduce(2 * N, &p_global" in pe,
        "row-local ELL": "while (slot < local_length)" in pe,
        "checksum reduction": "reduce_mod.allreduce(2, &checksum" in pe,
    }
    missing = [name for name, present in source_markers.items() if not present]
    if missing:
        raise AssertionError(f"missing expected CSL source markers: {missing}")

    return {
        **exact,
        "rectangle": [WIDTH, HEIGHT],
        "max_frame0_final_vector_residual": max_residual,
        "chemistry_payload_sha256": prepared.trajectory.payload_sha256,
        "source_evidence_sha256": prepared.evidence.payload_sha256,
        "frame0_source_sha256": prepared.source_frame_hashes[0],
        "sign_normalization": "passed",
        "vendor_provenance": "passed",
        "source_contract": "passed",
        "device_execution": "not-run",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset-dir", type=Path, default=default_dataset_dir()
    )
    args = parser.parse_args()
    print(
        "VALIDATION_JSON="
        + json.dumps(validate(args.dataset_dir), sort_keys=True, separators=(",", ":"))
    )


if __name__ == "__main__":
    main()
