#!/usr/bin/env python3
"""Trace late ordered-f32 host residual states for Gate E-A diagnosis."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "006_cho105_sparse_wse"
sys.path.insert(0, str(EXPERIMENT))

import m1_reference as M1  # noqa: E402
from preprocess import MAX_DEGREE, prepare_frame  # noqa: E402


def bits(values: np.ndarray) -> list[str]:
    words = np.ascontiguousarray(values, dtype=np.float32).view(np.uint32)
    return [f"0x{int(word):08x}" for word in words.reshape(-1)]


def main() -> None:
    prepared = prepare_frame(
        ROOT / "data" / "generated" / "lammps-reaxff-cho105-exact-v1",
        timestep=0,
        width=3,
        height=35,
        max_degree=MAX_DEGREE,
    )
    records: list[dict[str, object]] = []

    def tracer(frame, event, _arg):
        if frame.f_code.co_name != "solve_ordered_f32" or event != "line":
            return tracer
        if frame.f_lineno not in {414, 447, 474, 490}:
            return tracer
        local = frame.f_locals
        iteration = int(local.get("iteration", 0))
        if iteration < 45:
            return tracer
        residual = np.asarray(local["residual"], dtype=np.float32)
        recomputed = np.asarray(
            [M1._mesh_dot(residual[:, i], residual[:, i]) for i in range(2)],
            dtype=np.float32,
        )
        recursive = np.asarray(local["recursive2"], dtype=np.float32)
        records.append(
            {
                "line": frame.f_lineno,
                "iteration": iteration,
                "active": [bool(value) for value in local["active"]],
                "recursive_bits": bits(recursive),
                "recomputed_bits": bits(recomputed),
            }
        )
        return tracer

    old = sys.gettrace()
    sys.settrace(tracer)
    try:
        with M1.geometry(3, 35) if hasattr(M1, "geometry") else _geometry():
            result = M1.solve_ordered_f32(
                prepared,
                rtol=2.0e-6,
                atol=1.0e-7,
                max_iterations=128,
                replace_interval=8,
                total_charge=0.0,
            )
    finally:
        sys.settrace(old)
    print(json.dumps({"records": records, "metrics_bits": bits(result.metrics)}, indent=2))


class _geometry:
    def __enter__(self):
        self.old = M1.WIDTH, M1.HEIGHT
        M1.WIDTH, M1.HEIGHT = 3, 35

    def __exit__(self, *_exc):
        M1.WIDTH, M1.HEIGHT = self.old


if __name__ == "__main__":
    main()
