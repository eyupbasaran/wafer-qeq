#!/usr/bin/env python3
"""Convert exact LAMMPS QEq exporter frames to WaferQEq chemistry schema v1."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from waferqeq.lammps_export import (  # noqa: E402
    convert_qeq_exports,
    parse_type_mapping,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Convert WAFERQEQ_QEQ_SYSTEM v1 files into manifest.json, "
            "arrays.npz, and separately versioned source-evidence.npz"
        )
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="source .wqeq files or directories (directories are non-recursive)",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dataset-id", required=True)
    parser.add_argument(
        "--type-map",
        nargs="+",
        required=True,
        metavar="TYPE:ELEMENT",
        help="explicit source type map, for example: 1:H 2:C 3:O",
    )
    parser.add_argument(
        "--force-field",
        type=Path,
        required=True,
        help="exact force-field file used by LAMMPS (hashed, not copied)",
    )
    parser.add_argument(
        "--force-field-name",
        help="provenance label; defaults to the force-field filename",
    )
    parser.add_argument(
        "--redistribution-status",
        default="local-only-pending-review",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    summary = convert_qeq_exports(
        args.inputs,
        args.output,
        dataset_id=args.dataset_id,
        type_mapping=parse_type_mapping(args.type_map),
        force_field=args.force_field,
        force_field_name=args.force_field_name,
        redistribution_status=args.redistribution_status,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
