from __future__ import annotations

import hashlib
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
    "M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_2026-08-17.md"
)
ATTEMPT003_CLOSURE = (
    ROOT / "provenance/m4/"
    "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
)
ATTEMPT003_CLOSURE_BYTES = 17802
ATTEMPT003_CLOSURE_SHA256 = (
    "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1"
)
V1_VERIFIER = (
    ROOT / "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"
)
V1_VERIFIER_BYTES = 33541
V1_VERIFIER_SHA256 = "a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e"
V2_VERIFIER = (
    ROOT / "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
)
V2_VERIFIER_BYTES = 6400
V2_VERIFIER_SHA256 = "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e"
ATTEMPT003_VERIFIER = (
    ROOT / "tools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
)
ATTEMPT003_VERIFIER_BYTES = 16408
ATTEMPT003_VERIFIER_SHA256 = (
    "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0"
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
    text = ERRATUM.read_text(encoding="utf-8")
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        flags=re.DOTALL,
    )
    assert match is not None
    return _strict_json(match.group(1))


def _identity(path: Path) -> tuple[int, str]:
    raw = path.read_bytes()
    return len(raw), hashlib.sha256(raw).hexdigest()


def test_attempt003_binding_and_no_overclaim_semantics_are_exact() -> None:
    contract = _contract()
    closure_raw = ATTEMPT003_CLOSURE.read_bytes()
    assert len(closure_raw) == ATTEMPT003_CLOSURE_BYTES
    assert hashlib.sha256(closure_raw).hexdigest() == ATTEMPT003_CLOSURE_SHA256
    assert closure_raw.decode("ascii").encode("ascii") == closure_raw
    closure = _strict_json(closure_raw.decode("ascii"))
    attempt = contract["q4_attempt003"]

    assert attempt["closure"] == {
        "bytes": ATTEMPT003_CLOSURE_BYTES,
        "path": (
            "provenance/m4/"
            "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
        ),
        "sha256": ATTEMPT003_CLOSURE_SHA256,
    }
    assert closure["schema"] == ("waferqeq.m4-run002-q4-attempt003-failure-closure.v1")
    assert (
        closure["status"]
        == attempt["status"]
        == ("consumed-terminal-compiler-free-attempt002-replay-isolation-failure")
    )
    assert (
        closure["failure"]["failure_class"]
        == attempt["failure_class"]
        == ("container-python-environment-custody-mismatch")
    )
    assert (
        closure["failure"]["stage"]
        == attempt["failure_stage"]
        == ("q4-attempt002-failure-replay")
    )
    classes = closure["stage_accounting"]["execution_classes"]
    assert classes["attempt002_closure_json_loaded"] is False
    assert classes["apptainer_container_hosted_python"] is True
    assert attempt["attempt002_closure_loaded"] is False
    assert attempt["container_hosted_python_started"] is True
    assert attempt["qualification_record_created"] is False
    assert attempt["run002_claim_created"] is False


def test_historical_v1_and_both_corrected_verifiers_are_exact() -> None:
    contract = _contract()
    assert _identity(V1_VERIFIER) == (V1_VERIFIER_BYTES, V1_VERIFIER_SHA256)
    assert _identity(V2_VERIFIER) == (V2_VERIFIER_BYTES, V2_VERIFIER_SHA256)
    assert _identity(ATTEMPT003_VERIFIER) == (
        ATTEMPT003_VERIFIER_BYTES,
        ATTEMPT003_VERIFIER_SHA256,
    )
    assert contract["historical_g5_verifier"] == {
        "bytes": V1_VERIFIER_BYTES,
        "path": ("tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"),
        "preserved_unchanged": True,
        "sha256": V1_VERIFIER_SHA256,
    }
    assert contract["corrected_verifiers"] == {
        "attempt002_replay_v2": {
            "bytes": V2_VERIFIER_BYTES,
            "path": (
                "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
            ),
            "sha256": V2_VERIFIER_SHA256,
            "exact_v1_result_preserved": True,
        },
        "attempt003_failure_closure_verifier": {
            "bytes": ATTEMPT003_VERIFIER_BYTES,
            "path": (
                "tools/verify_m4_run002_q4_attempt003_"
                "attempt002_replay_failure_closure.py"
            ),
            "sha256": ATTEMPT003_VERIFIER_SHA256,
        },
    }


def test_corrected_isolation_contract_is_complete_and_non_scrubbing() -> None:
    isolation = _contract()["corrected_isolation_contract"]
    assert isolation == {
        "required_flags": {
            "dont_write_bytecode": True,
            "ignore_environment": 1,
            "isolated": 1,
            "no_user_site": 1,
        },
        "pythonpath": {
            "allowed_only_under_required_flags": True,
            "environment_scrubbed": False,
            "ignored_for_interpreter_path_configuration": True,
            "may_remain_visible_in_os_environ": True,
        },
        "still_rejected_environment_variables": [
            "PYTHONHOME",
            "PYTHONSTARTUP",
            "PYTHONINSPECT",
            "PYTHONUSERBASE",
        ],
    }
    prose = " ".join(ERRATUM.read_text(encoding="utf-8").split())
    assert "must not delete, overwrite, or conceal it" in prose
    assert "before loading the closure" in prose


@pytest.mark.parametrize("verifier", [V2_VERIFIER, ATTEMPT003_VERIFIER])
def test_corrected_verifier_observes_but_does_not_scrub_pythonpath(
    verifier: Path,
) -> None:
    value = "opaque-launcher-injected-pythonpath"
    environment: dict[str, str] = {"PYTHONPATH": value}
    for name in ("PATH", "SYSTEMROOT", "WINDIR"):
        if name in os.environ:
            environment[name] = os.environ[name]
    program = (
        "import os,runpy;"
        "before=os.environ['PYTHONPATH'];"
        f"namespace=runpy.run_path({str(verifier)!r},run_name='_custody_audit');"
        "namespace['_require_isolated_cli']();"
        "assert os.environ['PYTHONPATH']==before;"
        "print('pythonpath-preserved')"
    )
    completed = subprocess.run(
        [sys.executable, "-I", "-B", "-c", program],
        check=False,
        capture_output=True,
        env=environment,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout == "pythonpath-preserved\n"
    assert completed.stderr == ""


def test_q4_v3_requires_both_failure_replays_and_fresh_attempt004() -> None:
    prospective = _contract()["prospective_q4_v3"]
    assert prospective == {
        "path": (
            "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json"
        ),
        "schema": ("waferqeq.m4-sparse-multicast-run002-preactivation-qualification"),
        "version": 3,
        "required_status": "compiler-free-run002-preactivation-passed",
        "required_failure_replays": [
            "q4_attempt002_failure_closure_replay",
            "q4_attempt003_failure_closure_replay",
        ],
        "fresh_attempt004_namespaces_required": True,
        "authority_granted_by_identity": False,
        "bytes": None,
        "sha256": None,
    }


def test_erratum_is_strictly_non_authorizing_and_non_scientific() -> None:
    contract = _contract()
    prose = " ".join(ERRATUM.read_text(encoding="utf-8").split())
    assert contract["schema"] == (
        "waferqeq.m4-run002-python-isolation-semantics-erratum-v1"
    )
    assert contract["version"] == 1
    assert contract["status"] == "compiler-free-governance-repair-no-authority"
    assert contract["authority"]
    assert not any(contract["authority"].values())
    assert contract["scientific_contract_changed"] is False
    assert contract["predecessor"] == {
        "g5_commit": "98b8805bd69ecd588287b9cb98d563383a1f245a",
        "g5_tree": "7b096ef2904522d476e3915596ff01a39fa736ba",
        "scientific_bytes_changed_by_erratum": False,
    }
    assert "grants no execution authority" in prose
    assert "physical WSE-3 authority" in contract["claim_boundary"]


@pytest.mark.parametrize(
    "payload",
    [
        '{"x":1,"x":2}',
        '{"x":NaN}',
        '{"x":1.0}',
    ],
)
def test_strict_json_rejects_duplicate_nonfinite_or_float(payload: str) -> None:
    with pytest.raises((DuplicateKeyError, ValueError)):
        _strict_json(payload)
