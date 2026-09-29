from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
RUNNER_PATH = (
    REPO
    / 'experiments'
    / '009_exact_schedule_oracle'
    / 'run_m4_fixed_tree_19.py'
)
SPEC = importlib.util.spec_from_file_location(
    'run_m4_fixed_tree_19', RUNNER_PATH
)
assert SPEC is not None and SPEC.loader is not None
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


def test_status_classifier_never_promotes_limits_to_infeasibility() -> None:
    assert RUNNER.classify_attempt(
        solver_status=0,
        verified_witness=True,
        zero_gap=True,
        objective_matches_certified_lower_bound=True,
    ) == 'exact-19'
    assert RUNNER.classify_attempt(
        solver_status=1, verified_witness=False
    ) == 'incomplete'
    assert RUNNER.classify_attempt(
        solver_status=4, verified_witness=False
    ) == 'incomplete'
    assert RUNNER.classify_attempt(
        solver_status=2, verified_witness=False
    ) == 'infeasible-at-most-19'
    assert RUNNER.classify_attempt(
        solver_status=1, verified_witness=True
    ) == 'feasible-at-most-19'
    assert RUNNER.classify_attempt(
        solver_status=0,
        verified_witness=True,
        zero_gap=False,
        objective_matches_certified_lower_bound=True,
    ) == 'feasible-at-most-19'
    assert RUNNER.classify_attempt(
        solver_status=0, verified_witness=False
    ) == 'soundness-error'
    assert RUNNER.classify_attempt(
        solver_status=3, verified_witness=False
    ) == 'soundness-error'


def test_canonical_evidence_writer_is_hash_stable(tmp_path: Path) -> None:
    first = tmp_path / 'first.json'
    second = tmp_path / 'second.json'
    record = {'z': [3, 2, 1], 'a': {'finite': True, 'value': 2}}
    first_hash = RUNNER._write_json(first, record)
    second_hash = RUNNER._write_json(second, record)

    assert first.read_bytes() == second.read_bytes()
    assert first_hash == second_hash
    assert json.loads(first.read_text(encoding='ascii')) == record


def test_float_records_preserve_exact_hex_and_nonfinite_state() -> None:
    finite = RUNNER._optional_float(19.0)
    assert finite == {
        'finite': True,
        'decimal': 19.0,
        'hex': float(19.0).hex(),
    }
    assert RUNNER._optional_float(None) is None
    assert RUNNER._optional_float('not-a-number') is None
    assert RUNNER._optional_float(float('inf')) == {
        'finite': False,
        'repr': 'inf',
    }


def test_windows_watchdog_reads_current_process_rss_when_available() -> None:
    observed = RUNNER._windows_process_rss(os.getpid())
    if os.name == 'nt':
        assert observed is not None
        assert observed > 0
    else:
        assert observed is None
