from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
GATE_PATH = ROOT / "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"
SPEC = importlib.util.spec_from_file_location(
    "m4_run002_activation_gate_post_activation_regression", GATE_PATH
)
assert SPEC is not None and SPEC.loader is not None
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)

RECEIPT_RELATIVE = Path(GATE.RECEIPT_RELATIVE)
HISTORICAL_FIXTURE_RELATIVE = Path(
    "tests/fixtures/"
    "m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json"
)
EXTERNAL_ARCHIVE = ROOT.parent / GATE.EXTERNAL_ARCHIVE_NAME


def _run(
    argv: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout: int = 300,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argv,
        cwd=cwd,
        env=env,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _require_success(completed: subprocess.CompletedProcess[str]) -> None:
    assert completed.returncode == 0, (
        f"command failed with {completed.returncode}\n"
        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
    )


def _write_synthetic_active_receipt(repository: Path) -> None:
    receipt_path = repository / RECEIPT_RELATIVE
    record = json.loads(receipt_path.read_text(encoding="ascii"))
    governance_commit = "e" * 40
    qualification_commit = "f" * 40

    record.update(
        {
            "authority": copy.deepcopy(GATE.ACTIVE_AUTHORITY),
            "claim_boundary": GATE.ACTIVE_REPAIR_CLAIM_BOUNDARY,
            "execution_scope": copy.deepcopy(GATE.ACTIVE_EXECUTION_SCOPE),
            "freeze_date_utc": "2026-09-02",
            "owner_approval": copy.deepcopy(GATE.EXPECTED_OWNER_APPROVAL),
            "status": GATE.ACTIVE_STATUS,
        }
    )
    record["bindings"].update(
        {
            "activation_parent_commit": qualification_commit,
            "governance_commit": governance_commit,
            "preactivation_qualification": {
                "bytes": 1,
                "path": GATE.PREACTIVATION_RELATIVE,
                "sha256": "0" * 64,
            },
            "qualification_custody_commit": qualification_commit,
        }
    )
    receipt_path.write_bytes(
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode("ascii")
        + b"\n"
    )


def _git_changed_paths(repository: Path) -> list[str]:
    completed = _run(
        ["git", "diff", "--name-only", "--no-renames", "--"], cwd=repository
    )
    _require_success(completed)
    return [line for line in completed.stdout.splitlines() if line]


def test_post_activation_exact_focused_suite_passes_with_one_file_a2(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "wafer-qeq-m4"
    shutil.copytree(
        ROOT,
        repository,
        symlinks=True,
        ignore=shutil.ignore_patterns(
            ".git",
            ".pytest_cache",
            ".ruff_cache",
            "__pycache__",
            "*.py[co]",
            "results",
        ),
    )
    shutil.copy2(EXTERNAL_ARCHIVE, tmp_path / EXTERNAL_ARCHIVE.name)

    fixture_path = repository / HISTORICAL_FIXTURE_RELATIVE
    receipt_path = repository / RECEIPT_RELATIVE
    historical_payload = fixture_path.read_bytes()
    assert len(historical_payload) == 9511
    assert hashlib.sha256(historical_payload).hexdigest() == (
        "2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec"
    )
    # Seed only the temporary copy. This keeps the regression reproducible when
    # its source repository has already crossed the real A2 activation commit.
    receipt_path.write_bytes(historical_payload)

    for argv in (
        ["git", "init", "--quiet"],
        ["git", "config", "core.autocrlf", "false"],
        ["git", "config", "core.longpaths", "true"],
        ["git", "config", "user.name", "M4 fixture regression"],
        ["git", "config", "user.email", "m4-fixture-regression.invalid"],
        ["git", "add", "--all"],
        ["git", "commit", "--quiet", "-m", "temporary pre-A2 baseline"],
    ):
        _require_success(_run(argv, cwd=repository))

    assert receipt_path.read_bytes() == historical_payload

    _write_synthetic_active_receipt(repository)
    assert fixture_path.read_bytes() == historical_payload
    assert _git_changed_paths(repository) == [GATE.RECEIPT_RELATIVE]

    focused_modules = list(GATE.EXPECTED_FOCUSED_MODULES)
    assert len(focused_modules) == 26
    assert GATE.EXPECTED_FOCUSED_TEST_COUNT == 583
    assert Path(__file__).name not in {Path(path).name for path in focused_modules}
    environment = os.environ.copy()
    environment.update(
        {
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONHASHSEED": "0",
        }
    )
    completed = _run(
        [
            sys.executable,
            "-B",
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            *focused_modules,
        ],
        cwd=repository,
        env=environment,
    )
    _require_success(completed)
    terminal = completed.stdout.rstrip().splitlines()[-1]
    assert re.fullmatch(r"583 passed in [0-9]+(?:\.[0-9]+)?s", terminal), (
        completed.stdout
    )
    assert completed.stderr == ""
    assert _git_changed_paths(repository) == [GATE.RECEIPT_RELATIVE]
    status = _run(
        ["git", "status", "--porcelain=v1", "--untracked-files=all"], cwd=repository
    )
    _require_success(status)
    assert status.stdout.splitlines() == [f" M {GATE.RECEIPT_RELATIVE}"]
