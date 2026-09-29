"""Export only the verified input's nonzero pattern for a portable LaTeX figure.

Reads preserved local evidence. Runs no solver and makes no network connection.
"""
from pathlib import Path
import hashlib
import json
import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "profiling_20260905/package-v1/repo/data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz"
EXPECTED = "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == EXPECTED
with np.load(SOURCE, allow_pickle=False) as data:
    h = data["hessian"][0]
    support = h != 0
    degree = support.sum(axis=1) - 1
    assert h.shape == (105, 105)
    assert int(support.sum()) == 4239
    assert np.array_equal(support, support.T)
    assert int(np.any(data["hessian"] != 0, axis=0).sum()) == 4253
    assert dict(zip(*np.unique(data["atomic_numbers"], return_counts=True))) == {1: 60, 6: 25, 8: 20}

folder = HERE / "figures"
folder.mkdir(exist_ok=True)
target = folder / "matrix-pattern.tex"
with target.open("x", encoding="utf-8") as out:
    out.write("% Actual CHO105 frame-zero support; zero-based indices.\n")
    out.write("% Source SHA-256: " + EXPECTED + "\n")
    for color, cells in [
        ("blueink", np.argwhere(support & ~np.eye(105, dtype=bool))),
        ("remote", np.argwhere(np.eye(105, dtype=bool))),
    ]:
        out.write("\\fill[" + color + "]\n")
        out.write("\n".join(f" ({j},{i}) rectangle ({j+1},{i+1})" for i, j in cells))
        out.write(";\n")
qa = HERE / "tmp" / "pdfs"
qa.mkdir(parents=True, exist_ok=True)
checks = {
    "source_sha256": EXPECTED,
    "frame_zero_nnz": int(support.sum()),
    "density_percent": 100 * float(support.mean()),
    "degree_mean": float(degree.mean()),
    "degree_max": int(degree.max()),
    "degree_histogram": np.histogram(degree, bins=np.arange(10, 81, 10))[0].tolist(),
    "clear_reduction_percent": 100 * (1196301 - 781717) / 1196301,
    "custom_slower_percent": 100 * (822868 - 781717) / 781717,
    "unroll_reduction_percent": 100 * (988488 - 925451) / 988488,
    "unrolled_vs_r1_percent": 100 * (925451 - 832521) / 832521,
    "r3_local_fraction_percent": 100 * 289 / 4239,
}
with (qa / "evidence_checks.json").open("x", encoding="utf-8") as out:
    json.dump(checks, out, indent=2)
print(json.dumps(checks, indent=2))
