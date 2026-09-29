#!/usr/bin/env python3
"""Capture one unvalidated, untimed Gate E-A invocation for failure analysis."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--compiled", type=Path, required=True)
    parser.add_argument("--runtime-dir", type=Path, required=True)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    return parser.parse_args()


def f32_bits(values: np.ndarray) -> list[str]:
    words = np.ascontiguousarray(values, dtype=np.float32).view(np.uint32)
    return [f"0x{int(word):08x}" for word in words.reshape(-1)]


def main() -> None:
    args = parse_args()
    repo_root = args.repo_root.resolve(strict=True)
    experiment_dir = repo_root / "experiments" / "006_cho105_sparse_wse"
    sys.path.insert(0, str(experiment_dir))

    import run_m3_geometry_batching as runner  # pylint: disable=import-error
    from preprocess import MAX_DEGREE, prepare_frame  # pylint: disable=import-error

    runner.configure_geometry("r1", 3, 35)
    prepared = prepare_frame(
        repo_root / "data" / "generated" / "lammps-reaxff-cho105-exact-v1",
        timestep=0,
        width=3,
        height=35,
        max_degree=MAX_DEGREE,
    )
    capture = runner._run_untimed_binary(
        args.compiled.resolve(strict=True),
        args.runtime_dir.resolve(strict=True),
        prepared,
        arm="control",
        trace_options=runner.runtime_options(keep_simfab_trace=False),
    )
    metadata = {
        "schema": "waferqeq-m3-v3-failure-diagnostic-v1",
        "source_campaign": "m3-geometry-batching-campaign-v3",
        "geometry_id": "r1",
        "arm": "control",
        "validated": False,
        "timing_eligible": False,
        "timer_symbols_resolved": False,
        "purpose": "capture-before-validation for v3 metric[2] mismatch",
    }
    capture_sha256 = runner.save_qualification_capture(
        args.capture.resolve(), capture, metadata
    )
    metrics = np.asarray(capture.metrics[0], dtype=np.float32)
    diagnostics = np.asarray(capture.diagnostics[0], dtype=np.float32)
    stats = np.asarray(capture.stats[0], dtype=np.uint32)
    summary = {
        **metadata,
        "capture_sha256": capture_sha256,
        "metrics_f32_bits": f32_bits(metrics),
        "metrics_f32": [float(value) for value in metrics],
        "diagnostics_f32_bits": f32_bits(diagnostics),
        "diagnostics_f32": [float(value) for value in diagnostics],
        "stats_u32": [int(value) for value in stats],
        "active_trace_u32": [
            int(value) for value in np.asarray(capture.active_trace[0]).reshape(-1)
        ],
    }
    output = args.summary.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(summary, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
