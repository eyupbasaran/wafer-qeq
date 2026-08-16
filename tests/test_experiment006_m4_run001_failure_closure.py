from __future__ import annotations

import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools/verify_m4_v2_run001_failure_closure.py"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_m4_run001_failure_closure", MODULE_PATH
)
assert SPEC is not None and SPEC.loader is not None
VERIFIER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VERIFIER
SPEC.loader.exec_module(VERIFIER)

CLOSURE = ROOT / VERIFIER.CLOSURE_RELATIVE
MANIFEST = ROOT / VERIFIER.MANIFEST_RELATIVE
ARCHIVE = ROOT.parent / VERIFIER.ARCHIVE_NAME
AMENDMENT_2 = ROOT / VERIFIER.AMENDMENT_2_RELATIVE


def _contract() -> dict[str, object]:
    payload = VERIFIER._read_regular_once(AMENDMENT_2)
    text = payload.decode("utf-8")
    begin = text.index("<!-- CONTRACT:BEGIN -->")
    end = text.index("<!-- CONTRACT:END -->", begin)
    fragment = text[begin:end]
    value = json.loads(fragment[fragment.index("{") : fragment.rindex("}") + 1])
    assert isinstance(value, dict)
    return value


def _live() -> tuple[dict[str, object], dict[str, object]]:
    return VERIFIER.load_closure(CLOSURE, MANIFEST)


def test_live_closure_and_manifest_are_exact_and_non_authorizing() -> None:
    closure, manifest = _live()
    assert closure["status"] == "consumed-terminal-compile-syntax-failure"
    assert closure["campaign"]["consumed"] is True
    assert (
        closure["compiler_failure"][
            "controlled_campaign_cslc_invocations_exactly"
        ]
        == 1
    )
    assert (
        closure["compiler_failure"]["out_of_band_compiler_invocations_excluded"]
        is False
    )
    assert closure["compiler_failure"]["os_wait_status_observed"] is False
    assert closure["compiler_failure"]["os_wait_status"] is None
    assert not any(closure["authority"].values())
    assert closure["downstream_absence"][
        "live_campaign_or_sdk_processes_after_audit"
    ] is None
    assert manifest["archive"]["member_count"] == 39
    assert len(manifest["members"]) == 39


def test_historical_amendment_2_ledger_is_authenticated_by_failure_closure() -> None:
    closure, _manifest = _live()
    assert closure["source_manifest"]["amendment_2_source_bindings"] == (
        _contract()["source_bindings"]
    )
    assert closure["campaign"]["repository_head"] == VERIFIER.EXPECTED_HEAD
    assert (
        closure["custody"]["activation_receipt_sha256"]
        == VERIFIER.EXPECTED_RECEIPT_SHA256
    )


def test_external_archive_replays_exact_terminal_failure() -> None:
    result = VERIFIER.verify_archive(ARCHIVE, CLOSURE, MANIFEST)
    assert result == {
        "schema": "waferqeq.m4-v2-run001-failure-closure-verification",
        "version": 1,
        "status": "verified-consumed-terminal-compile-syntax-failure",
        "campaign_id": "m4-v2-run-001",
        "repository_head": VERIFIER.EXPECTED_HEAD,
        "controlled_campaign_cslc_invocations": 1,
        "invocation_count_scope": (
            "retained controlled-campaign logs plus frozen wrapper"
        ),
        "os_wait_status_observed": False,
        "compiled_tree_audit_executed": False,
        "fabric_simulator_executed": False,
        "retained_timing_executed": False,
        "physical_wse3_executed": False,
        "archive_sha256": VERIFIER.EXPECTED_ARCHIVE_SHA256,
    }


@pytest.mark.parametrize(
    ("path", "replacement", "message"),
    [
        (("recorded_date_utc",), "2026-08-17T00:00:00Z", "recorded date differs"),
        (("status",), "completed", "closure status differs"),
        (("campaign", "consumed"), False, "campaign differs"),
        (("custody", "wrapper_sha256"), "0" * 64, "custody differs"),
        (("claim", "claim_text_sha256"), "0" * 64, "claim differs"),
        (
            ("execution_environment", "hostname"),
            "different-host",
            "environment differs",
        ),
        (
            ("precompile_gates", "host_oracle", "cycle_values_emitted"),
            True,
            "precompile gates differs",
        ),
        (
            (
                "compiler_failure",
                "controlled_campaign_cslc_invocations_exactly",
            ),
            2,
            "compiler failure differs",
        ),
        (
            (
                "compiler_failure",
                "out_of_band_compiler_invocations_excluded",
            ),
            True,
            "compiler failure differs",
        ),
        (
            ("compiler_failure", "os_wait_status_observed"),
            True,
            "compiler failure differs",
        ),
        (
            ("downstream_absence", "fabric_simulator_executed"),
            True,
            "downstream absence differs",
        ),
        (
            (
                "downstream_absence",
                "live_campaign_or_sdk_processes_after_audit",
            ),
            0,
            "downstream absence differs",
        ),
        (
            ("diagnosis", "classification"),
            "compiler-success",
            "diagnosis differs",
        ),
        (("authority", "compiler_authorized"), True, "authority differs"),
        (("authority", "compiler_authorized"), 0, "authority differs"),
    ],
)
def test_neighboring_closure_claims_are_rejected(
    path: tuple[str, ...], replacement: object, message: str
) -> None:
    closure, manifest = _live()
    changed = copy.deepcopy(closure)
    current: object = changed
    for component in path[:-1]:
        current = current[component]  # type: ignore[index]
    current[path[-1]] = replacement  # type: ignore[index]
    with pytest.raises(VERIFIER.ClosureVerificationError, match=message):
        VERIFIER.validate_closure_record(changed, manifest)


def test_manifest_rejects_path_traversal() -> None:
    closure, manifest = _live()
    changed = copy.deepcopy(manifest)
    changed["members"][0]["path"] = "../escape"
    with pytest.raises(
        VERIFIER.ClosureVerificationError,
        match="unsafe or duplicate archive member path",
    ):
        VERIFIER.validate_closure_record(closure, changed)


@pytest.mark.parametrize(
    "payload",
    [
        b'{"x":1,"x":2}',
        b'{"x":NaN}',
        b'{"x":Infinity}',
    ],
)
def test_strict_json_rejects_duplicate_keys_and_nonfinite_values(
    payload: bytes,
) -> None:
    with pytest.raises(VERIFIER.ClosureVerificationError):
        VERIFIER.strict_json_bytes(payload, "mutation")


def test_archive_digest_mismatch_is_rejected(tmp_path: Path) -> None:
    changed = bytearray(VERIFIER._read_regular_once(ARCHIVE))
    changed[-1] ^= 1
    path = tmp_path / VERIFIER.ARCHIVE_NAME
    path.write_bytes(changed)
    with pytest.raises(
        VERIFIER.ClosureVerificationError, match="archive identity differs"
    ):
        VERIFIER.verify_archive(path, CLOSURE, MANIFEST)


def test_cli_rejects_nonisolated_interpreter() -> None:
    environment = os.environ.copy()
    for name in (
        "PYTHONPATH",
        "PYTHONHOME",
        "PYTHONSTARTUP",
        "PYTHONINSPECT",
        "PYTHONUSERBASE",
    ):
        environment.pop(name, None)
    completed = subprocess.run(
        [sys.executable, "-B", str(MODULE_PATH)],
        cwd=ROOT,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode != 0
    assert "requires an isolated no-bytecode interpreter" in completed.stderr


def test_cli_accepts_only_isolated_no_bytecode_replay() -> None:
    environment = os.environ.copy()
    for name in (
        "PYTHONPATH",
        "PYTHONHOME",
        "PYTHONSTARTUP",
        "PYTHONINSPECT",
        "PYTHONUSERBASE",
    ):
        environment.pop(name, None)
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(MODULE_PATH),
            "--archive",
            str(ARCHIVE),
        ],
        cwd=ROOT,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert (
        '"status":"verified-consumed-terminal-compile-syntax-failure"'
        in completed.stdout
    )
