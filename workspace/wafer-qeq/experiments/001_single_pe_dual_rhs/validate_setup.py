#!/usr/bin/env python3
"""Fail early on malformed experiment-001 sources or case definitions."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXPECTED_COLUMNS = [
    "name",
    "N",
    "case",
    "frame",
    "condition",
    "max_iters",
    "rtol",
    "atol",
    "replace_interval",
    "initial",
    "allow_max_iterations",
]
ALLOWED_CASES = {
    "diatomic",
    "diagonal",
    "independent-mask",
    "identical",
    "alternating",
    "fixed",
    "spectral",
}


def validate_sources() -> None:
    required = {
        "layout.csl": (
            '@export_name("H"',
            '@export_name("rhs"',
            '@export_name("solve"',
            '@export_name("prepare_initial"',
            "REPLACE_INTERVAL",
            'fn(i16, f32, f32, f32)void',
        ),
        "pe.csl": (
            "timestamp.get_timestamp(&tsc_start)",
            "timestamp.get_timestamp(&tsc_end)",
            "rhs[i] - Hx_s",
            "rhs[N + i] - Hx_t",
            "p[i] = z[i]",
            "p[N + i] = z[N + i]",
            "stats[5] = 2",
            "stats[3] = 6",
            "is_finite_f32",
            "math_lib.sqrt",
            "metrics[17]",
            "sys_mod.unblock_cmd_stream()",
            "fn prepare_initial(predictor_mode: i16)",
        ),
        "run.py": (
            "solve_kkt",
            "f32-rounded",
            "fresh_residual_norms",
            "RESULT_JSON:",
            "MEMCPY_16BIT",
            "--allow-max-iterations",
        ),
        "commands.sh": (
            "--arch=wse3",
            "--fabric-dims=8,3",
            "--out-routes",
            '--atol "${ATOL}"',
        ),
    }
    for relative_path, tokens in required.items():
        path = ROOT / relative_path
        if not path.is_file():
            raise ValueError(f"missing required file: {relative_path}")
        text = path.read_text(encoding="utf-8")
        for token in tokens:
            if token not in text:
                raise ValueError(f"{relative_path} is missing required token {token!r}")


def validate_cases() -> int:
    path = ROOT / "cases.tsv"
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != EXPECTED_COLUMNS:
            raise ValueError(
                f"unexpected cases.tsv columns: {reader.fieldnames}; "
                f"expected {EXPECTED_COLUMNS}"
            )
        rows = list(reader)

    if not rows:
        raise ValueError("cases.tsv must contain at least one case")
    names: set[str] = set()
    for line_number, row in enumerate(rows, start=2):
        name = row["name"]
        if not name or name in names:
            raise ValueError(f"line {line_number}: case name must be unique and nonempty")
        names.add(name)
        n = int(row["N"])
        max_iters = int(row["max_iters"])
        replace_interval = int(row["replace_interval"])
        rtol = float(row["rtol"])
        atol = float(row["atol"])
        condition = float(row["condition"])
        if not 2 <= n <= 32:
            raise ValueError(f"line {line_number}: N must be in [2, 32]")
        if row["case"] not in ALLOWED_CASES:
            raise ValueError(f"line {line_number}: unknown case {row['case']!r}")
        if row["case"] == "diatomic" and n != 2:
            raise ValueError(f"line {line_number}: diatomic requires N=2")
        if row["case"] == "diagonal" and n != 4:
            raise ValueError(f"line {line_number}: diagonal requires N=4")
        if max_iters < 1 or replace_interval < 1:
            raise ValueError(f"line {line_number}: iteration counts must be positive")
        if not 0.0 <= rtol < 1.0 or atol < 0.0 or (rtol == 0.0 and atol == 0.0):
            raise ValueError(f"line {line_number}: invalid tolerances")
        if condition < 1.0:
            raise ValueError(f"line {line_number}: invalid condition number")
        if row["initial"] not in {"zero", "direct"}:
            raise ValueError(f"line {line_number}: invalid initial mode")
        if row["allow_max_iterations"] not in {"0", "1"}:
            raise ValueError(f"line {line_number}: allow_max_iterations must be 0 or 1")

        f32_values = n * n + 16 * n + 18
        estimated_bytes = 4 * f32_values + 8 * 4 + 12 * 2
        if estimated_bytes >= 24_576:
            raise ValueError(
                f"line {line_number}: conservative data estimate {estimated_bytes} "
                "bytes exceeds the established safe single-PE data budget"
            )
    return len(rows)


def main() -> int:
    validate_sources()
    count = validate_cases()
    print(f"validated experiment 001 sources and {count} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
