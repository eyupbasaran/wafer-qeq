'''Write or independently replay the portable frozen K1 CMPS v2 corpus.'''

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys


REPO = Path(__file__).resolve().parents[2]
if str(REPO / 'src') not in sys.path:
    sys.path.insert(0, str(REPO / 'src'))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from corpus import verify_frozen_corpus, write_frozen_corpus  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Write or verify the portable frozen K1 CMPS v2 corpus.'
    )
    parser.add_argument(
        '--write',
        action='store_true',
        help='regenerate canonical case, summary, and manifest bytes',
    )
    parser.add_argument(
        '--integrity-only',
        action='store_true',
        help=(
            'check canonical source/content hashes without rerunning oracle '
            'and MILP solvers'
        ),
    )
    arguments = parser.parse_args()
    if arguments.write:
        write_frozen_corpus()
    report = verify_frozen_corpus(
        rerun_solvers=not arguments.integrity_only
    )
    record = asdict(report)
    record['elapsed_seconds'] = round(report.elapsed_seconds, 6)
    print(json.dumps(record, sort_keys=True, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
