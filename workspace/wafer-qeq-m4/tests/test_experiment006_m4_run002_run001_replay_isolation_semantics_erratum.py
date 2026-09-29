from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
ERRATUM = (
    ROOT / "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_2026-08-18.md"
)
VERIFIER_V1 = ROOT / "tools/verify_m4_v2_run001_failure_closure.py"
VERIFIER_V2 = ROOT / "tools/verify_m4_v2_run001_failure_closure_v2.py"
ATTEMPT005_CLOSURE = (
    ROOT / "provenance/m4/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
)
ARCHIVE = ROOT.parent / "wafer-qeq-m4-run-001-compile-failure-478a8079.tar"
V1_BYTES = 37580
V1_SHA256 = "974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2"
RUN001_REPLAY_STDOUT_BYTES = 613
RUN001_REPLAY_STDOUT_SHA256 = (
    "60e1b613dfee17842c7de4acabd76fe36a7950de4098d5c968016c1a6bef6692"
)
V2_BYTES = 7505
V2_SHA256 = "b2d675544294a602ebe46ceb8d9bdd54400b6ac7a0691945623be358da4a83e8"
ERRATUM_BYTES = 7471
ERRATUM_SHA256 = "614d1dcc867413361fdb9141029640984ba5ce953e88b2d4c2a12721513a5da1"
ATTEMPT005_CLOSURE_BYTES = 29339
ATTEMPT005_CLOSURE_SHA256 = (
    "e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a"
)


class DuplicateKeyError(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(key)
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant: {value}")


def _reject_float(value: str) -> None:
    raise ValueError(f"floating-point JSON number is forbidden: {value}")


def _strict_json(payload: str) -> dict[str, Any]:
    value = json.loads(
        payload,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_constant,
        parse_float=_reject_float,
    )
    assert isinstance(value, dict)
    return value


def _contract() -> dict[str, Any]:
    raw = ERRATUM.read_bytes()
    assert len(raw) == ERRATUM_BYTES
    assert hashlib.sha256(raw).hexdigest() == ERRATUM_SHA256
    match = re.search(
        rb"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        rb"<!-- CONTRACT:END -->",
        raw,
        flags=re.DOTALL,
    )
    assert match is not None
    return _strict_json(match.group(1).decode("ascii"))


def _run_v2(
    *arguments: str,
    isolated: bool = True,
    environment: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    command = [sys.executable]
    if isolated:
        command.extend(("-I", "-B"))
    command.append(str(VERIFIER_V2))
    command.extend(arguments)
    return subprocess.run(
        command,
        cwd=ROOT,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_erratum_and_attempt005_closure_identities_are_exact() -> None:
    contract = _contract()
    closure_raw = ATTEMPT005_CLOSURE.read_bytes()
    assert len(closure_raw) == ATTEMPT005_CLOSURE_BYTES
    assert hashlib.sha256(closure_raw).hexdigest() == ATTEMPT005_CLOSURE_SHA256
    assert contract["q4_attempt005"]["closure"] == {
        "path": (
            "provenance/m4/"
            "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
        ),
        "bytes": ATTEMPT005_CLOSURE_BYTES,
        "sha256": ATTEMPT005_CLOSURE_SHA256,
    }
    assert contract["q4_attempt005"]["failure_stage"] == "failure-replay"
    assert contract["q4_attempt005"]["failure_class"] == (
        "container-python-environment-custody-mismatch"
    )


def test_v1_is_immutable_and_v2_is_independently_bound() -> None:
    contract = _contract()["corrected_run001_replay_contract"]
    v1_raw = VERIFIER_V1.read_bytes()
    v2_raw = VERIFIER_V2.read_bytes()
    assert (len(v1_raw), hashlib.sha256(v1_raw).hexdigest()) == (
        V1_BYTES,
        V1_SHA256,
    )
    assert (len(v2_raw), hashlib.sha256(v2_raw).hexdigest()) == (
        V2_BYTES,
        V2_SHA256,
    )
    assert contract["historical_v1"] == {
        "path": "tools/verify_m4_v2_run001_failure_closure.py",
        "bytes": V1_BYTES,
        "sha256": V1_SHA256,
        "bytes_must_remain_unchanged": True,
        "cli_executed": False,
        "authenticated_verify_archive_api_executed": True,
    }
    assert contract["corrected_v2"] == {
        "path": "tools/verify_m4_v2_run001_failure_closure_v2.py",
        "bytes": V2_BYTES,
        "sha256": V2_SHA256,
        "prospective_q4_replay_executions_exactly": 1,
        "result_must_type_equal_v1_canonical_result": True,
    }


def test_visible_pythonpath_and_hostile_import_are_ignored_under_i(
    tmp_path: Path,
) -> None:
    marker = tmp_path / "hostile-import-executed"
    (tmp_path / "hashlib.py").write_text(
        f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\n",
        encoding="utf-8",
    )
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(tmp_path)
    result = _run_v2(environment=environment)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.startswith("RESULT_JSON={")
    stdout = result.stdout.encode("utf-8")
    assert len(stdout) == RUN001_REPLAY_STDOUT_BYTES
    assert hashlib.sha256(stdout).hexdigest() == RUN001_REPLAY_STDOUT_SHA256
    assert not marker.exists()


@pytest.mark.parametrize(
    "name",
    ["PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONUSERBASE"],
)
def test_other_visible_python_injection_variables_fail_cleanly(name: str) -> None:
    environment = os.environ.copy()
    environment[name] = "hostile-value"
    result = _run_v2(environment=environment)
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == (
        f"VERIFICATION_ERROR: Python injection environment variable is forbidden: "
        f"{name}\n"
    )
    assert "Traceback" not in result.stderr


def test_mutable_environment_controls_cannot_spoof_immutable_flags() -> None:
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["PYTHONNOUSERSITE"] = "1"
    result = _run_v2(isolated=False, environment=environment)
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.count("\n") == 1
    assert result.stderr.startswith(
        "VERIFICATION_ERROR: CLI requires exact isolated no-bytecode flags: "
    )
    assert "Traceback" not in result.stderr


def test_cli_parse_and_verification_failures_are_single_line() -> None:
    parse_failure = _run_v2("--unknown-option")
    verify_failure = _run_v2("--closure", "definitely-absent.json")
    for result in (parse_failure, verify_failure):
        assert result.returncode == 1
        assert result.stdout == ""
        assert result.stderr.startswith("VERIFICATION_ERROR: ")
        assert result.stderr.count("\n") == 1
        assert "Traceback" not in result.stderr


def test_changed_v1_bytes_are_rejected_before_execution(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location("run001_failure_v2", VERIFIER_V2)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tools = tmp_path / "tools"
    tools.mkdir()
    changed = tools / "verify_m4_v2_run001_failure_closure.py"
    changed.write_bytes(VERIFIER_V1.read_bytes() + b"\n")
    module.ROOT = tmp_path
    with pytest.raises(module.ReplayVerificationError, match="byte size differs"):
        module._load_exact_v1()


def test_q4_v5_and_authority_boundary_are_exact() -> None:
    contract = _contract()
    assert contract["schema"] == (
        "waferqeq.m4-run002-run001-replay-isolation-semantics-erratum-v1"
    )
    assert contract["version"] == 1
    assert contract["status"] == "compiler-free-governance-repair-no-authority"
    assert contract["prospective_q4_v5"] == {
        "path": (
            "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v5.json"
        ),
        "schema": ("waferqeq.m4-sparse-multicast-run002-preactivation-qualification"),
        "version": 5,
        "required_status": "compiler-free-run002-preactivation-passed",
        "attempt005_failure_replay_required": True,
        "fresh_attempt006_namespaces_required": True,
        "authority_granted_by_identity": False,
        "bytes": None,
        "sha256": None,
    }
    assert contract["scientific_contract_changed"] is False
    assert contract["authority"]
    assert not any(contract["authority"].values())
    assert "no retry" in contract["claim_boundary"]
    assert "physical WSE-3 authority" in contract["claim_boundary"]


@pytest.mark.parametrize("payload", ['{"x":1,"x":2}', '{"x":NaN}', '{"x":1.0}'])
def test_strict_json_rejects_duplicate_nonfinite_or_float(payload: str) -> None:
    with pytest.raises((DuplicateKeyError, ValueError)):
        _strict_json(payload)
