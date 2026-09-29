"""Command-line emitter/verifier for descriptor-driven CSL candidates."""

from __future__ import annotations

import argparse
from pathlib import Path

from .candidate import (
    CANDIDATE_KINDS,
    emit_candidate_package,
    verify_candidate_package,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    emit = subparsers.add_parser("emit")
    emit.add_argument("--kind", choices=CANDIDATE_KINDS, required=True)
    emit.add_argument("--output", type=Path, required=True)
    verify = subparsers.add_parser("verify")
    verify.add_argument("--kind", choices=CANDIDATE_KINDS, required=True)
    verify.add_argument("--package", type=Path, required=True)
    return parser


def main() -> int:
    args = _parser().parse_args()
    if args.command == "emit":
        result = emit_candidate_package(args.output, args.kind)
        print(result.manifest_sha256)
        return 0
    report = verify_candidate_package(args.package, args.kind)
    print(report.manifest_sha256)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
