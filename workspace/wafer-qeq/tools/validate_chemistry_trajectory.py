#!/usr/bin/env python3
"""Validate a WaferQEq chemistry trajectory and print its oracle report."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from waferqeq.chemistry import (  # noqa: E402
    load_chemistry_trajectory,
    validate_chemistry_trajectory,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("trajectory", type=Path)
    parser.add_argument("--tolerance", type=float, default=1e-8)
    args = parser.parse_args()
    trajectory = load_chemistry_trajectory(args.trajectory)
    report = validate_chemistry_trajectory(
        trajectory,
        max_charge_residual=args.tolerance,
        max_scaled_kkt_error=args.tolerance,
        max_charge_error_vs_kkt=args.tolerance,
    )
    print(json.dumps(asdict(report), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
