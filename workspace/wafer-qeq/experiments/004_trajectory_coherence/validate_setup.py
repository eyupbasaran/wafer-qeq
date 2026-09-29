#!/usr/bin/env python3
"""Fail early on malformed experiment-004 sources."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SINGLE_PE = ROOT.parent / "001_single_pe_dual_rhs"


def require_tokens(relative_path: str, tokens: tuple[str, ...]) -> None:
    path = ROOT / relative_path
    if not path.is_file():
        raise ValueError(f"missing required file: {relative_path}")
    text = path.read_text(encoding="utf-8")
    for token in tokens:
        if token not in text:
            raise ValueError(f"{relative_path} is missing required token {token!r}")


def main() -> int:
    subprocess.run(
        [sys.executable, str(SINGLE_PE / "validate_setup.py")], check=True
    )
    require_tokens(
        "run.py",
        (
            "predict_auxiliary",
            '"prepare_initial", np.int16(PREDICTOR_CODES[mode])',
            'runner.launch("reset_sequence", nonblock=False)',
            "f32-rounded",
            "total_device_cycles_steady",
            "charge_max_error_vs_rounded_oracle",
            "--require-previous-benefit",
        ),
    )
    require_tokens(
        "commands.sh",
        (
            "--arch=wse3",
            "--modes cold previous extrapolated",
            "--require-previous-benefit",
            "001_single_pe_dual_rhs",
        ),
    )
    print("validated experiment 004 and shared single-PE sources")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
