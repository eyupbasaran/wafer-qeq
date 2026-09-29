from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT / "tools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
)
MODULE_BYTES = 16408
MODULE_SHA256 = "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0"
RESULT_STDOUT_BYTES = 586
RESULT_STDOUT_SHA256 = (
    "39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1"
)
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_m4_q4_attempt003_failure_closure", MODULE_PATH
)
assert SPEC is not None and SPEC.loader is not None
VERIFIER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VERIFIER
SPEC.loader.exec_module(VERIFIER)

CLOSURE = ROOT / VERIFIER.CLOSURE_RELATIVE


def _live() -> dict[str, object]:
    return VERIFIER.load_closure(CLOSURE)


def _mutate(
    record: dict[str, object], path: tuple[str | int, ...], replacement: object
) -> None:
    current: object = record
    for component in path[:-1]:
        current = current[component]  # type: ignore[index]
    current[path[-1]] = replacement  # type: ignore[index]


def test_closure_bytes_are_exact_canonical_and_non_authorizing() -> None:
    raw = VERIFIER._stable_read(CLOSURE)
    assert len(raw) == VERIFIER.EXPECTED_BYTES == 17802
    assert hashlib.sha256(raw).hexdigest() == VERIFIER.EXPECTED_SHA256
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n")
    assert b"\r" not in raw
    record = _live()
    assert raw == (
        json.dumps(record, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("ascii")
    assert record["status"] == (
        "consumed-terminal-compiler-free-attempt002-replay-isolation-failure"
    )
    assert not any(record["authority"].values())  # type: ignore[union-attr]


def test_verifier_identity_and_read_only_result_are_frozen() -> None:
    raw = MODULE_PATH.read_bytes()
    assert len(raw) == MODULE_BYTES
    assert hashlib.sha256(raw).hexdigest() == MODULE_SHA256
    result = {
        "attempt002_closure_loaded": False,
        "bytes": 17802,
        "failure_class": "container-python-environment-custody-mismatch",
        "failure_stage": "q4-attempt002-failure-replay",
        "governance_commit": VERIFIER.EXPECTED_G5,
        "physical_wse3_executed": False,
        "run002_claim_created": False,
        "schema": ("waferqeq.m4-run002-q4-attempt003-failure-closure-verification.v1"),
        "sha256": VERIFIER.EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": (
            "verified-consumed-terminal-compiler-free-"
            "attempt002-replay-isolation-failure"
        ),
        "version": 1,
    }
    assert VERIFIER.verify(CLOSURE) == result
    rendered = (
        "RESULT_JSON="
        + json.dumps(result, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("ascii")
    assert len(rendered) == RESULT_STDOUT_BYTES
    assert hashlib.sha256(rendered).hexdigest() == RESULT_STDOUT_SHA256


def test_exact_replay_streams_recompute_and_bind_the_traceback() -> None:
    logs = _live()["failure"]["terminal_logs"]
    banner = logs["launcher_banner"]["content_utf8"].encode("utf-8")
    program = logs["program_stderr"]["content_utf8"].encode("utf-8")
    stdout = logs["program_stdout"]["content_utf8"].encode("utf-8")
    status = logs["status"]["content_utf8"].encode("utf-8")
    assert (len(banner), hashlib.sha256(banner).hexdigest()) == (
        175,
        "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e",
    )
    assert (len(program), hashlib.sha256(program).hexdigest()) == (
        945,
        "539addd8a8842694b95347fafbcf31068d4b2a55f2df4718022adc32f7910522",
    )
    assert (len(banner + program), hashlib.sha256(banner + program).hexdigest()) == (
        1120,
        "fb969b1e3215a12534709b746e65c241cd108690af8d6b93a91411cfe25ab745",
    )
    assert stdout == b""
    assert hashlib.sha256(stdout).hexdigest() == VERIFIER.EMPTY_SHA256
    assert status == b"1\n"
    assert hashlib.sha256(status).hexdigest() == VERIFIER.ONE_STATUS_SHA256
    assert program == VERIFIER.EXPECTED_PROGRAM_STDERR.encode("utf-8")
    assert program.endswith(
        b"Python injection environment variable is forbidden: PYTHONPATH\n"
    )


def test_failure_is_environment_custody_not_successful_closure_verification() -> None:
    record = _live()
    failure = record["failure"]
    assert failure["failure_class"] == "container-python-environment-custody-mismatch"
    assert failure["stage"] == "q4-attempt002-failure-replay"
    environment = failure["environment_contract"]
    assert environment == {
        "host_env_i_rejected_inherited_python_variables": True,
        "isolated_flag_ignores_pythonpath_for_path_configuration": True,
        "isolated_flag_removes_pythonpath_from_os_environ": False,
        "launcher_injected_variable_name": "PYTHONPATH",
        "launcher_injected_variable_value_retained": False,
        "python_flags": ["-I", "-B"],
        "verifier_checked_variable_presence": True,
        "verifier_reached_closure_load": False,
    }
    assert "does not invalidate or successfully reverify" in failure["root_cause"]
    assert (
        "not proof that the attempt-002 closure verified successfully"
        in record["claim_boundary"]
    )


def test_package_bundle_and_g5_custody_are_exact() -> None:
    inputs = _live()["frozen_inputs"]
    package = inputs["package"]
    assert package["member_count"] == 4
    assert package["inventory_complete"] is True
    assert [
        (item["name"], item["bytes"], item["sha256"]) for item in package["inventory"]
    ] == VERIFIER.EXPECTED_PACKAGE_IDENTITIES
    assert all(
        item["mode"] == "0400"
        and item["type"] == "regular"
        and item["symlink"] is False
        for item in package["inventory"]
    )
    bundle = inputs["bundle"]
    assert (bundle["bytes"], bundle["sha256"]) == (
        3525712,
        "8c14200953f5cedd37515735eeaadc45506c4295fa48b2207aabf6090f554810",
    )
    assert bundle["sole_ref_commit"] == VERIFIER.EXPECTED_G5
    assert bundle["sole_ref_name"] == "refs/heads/agent/m4-sparse-multicast-v2"
    repository = inputs["repository"]
    assert repository["head"] == VERIFIER.EXPECTED_G5
    assert repository["tree"] == VERIFIER.EXPECTED_TREE
    assert repository["post_failure_audit_clean_porcelain_v1"] is True
    assert repository["package_attempt002_closure_equal_to_tracked_copy_before_failure"]
    assert repository[
        "package_attempt002_verifier_equal_to_tracked_copy_before_failure"
    ]


def test_complete_scratch_and_evidence_inventories_are_exact() -> None:
    retained = _live()["retained_state"]
    scratch = retained["scratch"]
    evidence = retained["evidence"]
    assert scratch["inventory_complete"] is True
    assert scratch["entry_count_including_root"] == 8
    assert len(scratch["members"]) == 7
    assert {item["name"] for item in scratch["members"]} == {
        "logs",
        "logs/bundle-verify.exit-status",
        "logs/bundle-verify.stderr",
        "logs/bundle-verify.stdout",
        "logs/clone.exit-status",
        "logs/clone.stderr",
        "logs/clone.stdout",
    }
    assert evidence["inventory_complete"] is True
    assert evidence["entry_count_including_root"] == 9
    assert len(evidence["members"]) == 8
    assert {item["name"] for item in evidence["members"]} == {
        "launch",
        "logs",
        "logs/q4-attempt002-failure-replay.exit-status",
        "logs/q4-attempt002-failure-replay.launcher-stderr",
        "logs/q4-attempt002-failure-replay.stderr",
        "logs/q4-attempt002-failure-replay.stdout",
        "records",
        "tmp",
    }


def test_direct_absence_and_incomplete_audit_boundaries_are_not_overclaimed() -> None:
    retained = _live()["retained_state"]
    absences = retained["direct_absence_observations"]
    assert [item["path"] for item in absences] == VERIFIER.EXPECTED_ABSENT_PATHS
    assert all(
        item
        == {
            "exists": False,
            "observed_before_and_after_audit_body": True,
            "path": item["path"],
            "symlink": False,
        }
        for item in absences
    )
    assert retained["root"] == {
        "complete_inventory_entry_count_including_root": 641,
        "complete_member_ledger_retained": False,
        "mode": "0700",
        "owner": "ubuntu",
        "path": "/home/ubuntu/wafer-qeq-m4-g5-98b8805b-q4-attempt-003",
        "symlink": False,
        "type": "directory",
    }
    assert retained["unbound_control"]["directly_audited"] is False
    assert (
        "not a direct filesystem absence observation"
        in retained["unbound_control"]["source_order_inference"]
    )


def test_audit_body_completion_and_process_census_scope_are_exact() -> None:
    observation = _live()["observation"]
    assert observation["audit"] == {
        "body_completed_utc": "2026-08-17T16:21:50Z",
        "body_completion_marker_observed": True,
        "body_started_utc": "2026-08-17T16:21:45Z",
        "post_marker_trailing_carriage_return_command_observed": True,
        "post_marker_transport_status_retained": False,
        "read_only": True,
    }
    assert observation["post_failure_process_censuses"] == [
        {
            "observed_timestamp_utc": "2026-08-17T16:21:45Z",
            "phase": "pre",
            "relevant_process_count": 0,
        },
        {
            "observed_timestamp_utc": "2026-08-17T16:21:50Z",
            "phase": "post",
            "relevant_process_count": 0,
        },
    ]
    assert (
        "not a global, historical, or future-state proof"
        in observation["process_observation_scope"]
    )


def test_downstream_and_prohibited_execution_classes_are_false() -> None:
    stages = _live()["stage_accounting"]
    assert stages["failure_stage"] == "q4-attempt002-failure-replay"
    assert stages["qualification_stages_completed"] is False
    assert stages["never_reached_callsites"] == [
        "attempt002-replay-success-log-authentication",
        "attempt003-unbound-control-creation",
        "builder-staging",
        "G5-change-ledger-verification",
        "mount-probe",
        "pytest-324-focused-tests",
        "JUnit-verification",
        "run001-failure-replay",
        "host-only-oracle",
        "inactive-activation-gate-check",
        "host-parity-record",
        "post-process-census-record",
        "Q4-record-builder",
    ]
    execution = stages["execution_classes"]
    assert execution["apptainer_container_hosted_python"] is True
    assert execution["attempt002_closure_verifier_started"] is True
    assert execution["attempt002_closure_json_loaded"] is False
    for name in (
        "cerebras_runtime",
        "compiler",
        "fabric_simulator",
        "focused_pytest",
        "host_only_oracle",
        "inactive_activation_gate",
        "junit_verification",
        "mount_probe",
        "physical_wse3",
        "q4_record_builder",
        "retained_timing",
        "run001_failure_replay",
        "run002_claim_creation",
        "run002_wrapper",
    ):
        assert execution[name] is False


@pytest.mark.parametrize(
    ("path", "replacement", "message"),
    [
        (("version",), True, "version differs"),
        (("authority", "compile_authorized"), True, "authority differs"),
        (
            ("failure", "environment_contract", "launcher_injected_variable_name"),
            "PYTHONHOME",
            "variable differs",
        ),
        (
            ("failure", "environment_contract", "verifier_reached_closure_load"),
            True,
            "closure load differs",
        ),
        (
            ("failure", "terminal_logs", "program_stderr", "content_utf8"),
            "different\n",
            "stderr text differs",
        ),
        (
            ("frozen_inputs", "bundle", "sha256"),
            "0" * 64,
            "bundle SHA-256 differs",
        ),
        (
            ("frozen_inputs", "package", "inventory", 0, "bytes"),
            57877,
            "package identities differs",
        ),
        (("invocation", "invocation_count"), 2, "canonical SHA-256 differs"),
        (
            (
                "retained_state",
                "direct_absence_observations",
                0,
                "exists",
            ),
            True,
            "absence observation boundary differs",
        ),
        (
            ("retained_state", "root", "complete_member_ledger_retained"),
            True,
            "root ledger retention boundary differs",
        ),
        (
            ("retained_state", "unbound_control", "directly_audited"),
            True,
            "unbound-control audit boundary differs",
        ),
        (
            ("stage_accounting", "execution_classes", "compiler"),
            True,
            "execution class compiler differs",
        ),
        (("status",), "passed", "status differs"),
    ],
)
def test_neighboring_or_type_confused_claims_are_rejected(
    path: tuple[str | int, ...], replacement: object, message: str
) -> None:
    changed = copy.deepcopy(_live())
    _mutate(changed, path, replacement)
    with pytest.raises(VERIFIER.ClosureVerificationError, match=message):
        VERIFIER.validate_closure_record(changed)


def test_extra_or_missing_keys_are_rejected() -> None:
    extra = copy.deepcopy(_live())
    extra["unexpected"] = False
    with pytest.raises(
        VERIFIER.ClosureVerificationError, match="closure top-level keys differ"
    ):
        VERIFIER.validate_closure_record(extra)
    missing = copy.deepcopy(_live())
    del missing["failure"]["environment_contract"]["launcher_injected_variable_name"]
    with pytest.raises(
        VERIFIER.ClosureVerificationError, match="closure structure differs"
    ):
        VERIFIER.validate_closure_record(missing)


@pytest.mark.parametrize(
    "payload",
    [
        b'{"x":1,"x":2}\n',
        b'{"x":NaN}\n',
        b'{"x":Infinity}\n',
        b'{"x":1.5}\n',
        b'{"x":1}\n',
    ],
)
def test_strict_json_rejects_ambiguous_or_noncanonical_bytes(
    payload: bytes,
) -> None:
    with pytest.raises(VERIFIER.ClosureVerificationError):
        VERIFIER.strict_json_bytes(payload, "mutation")


def _isolated_cli_environment() -> dict[str, str]:
    environment: dict[str, str] = {}
    for name in ("PATH", "SYSTEMROOT", "WINDIR"):
        if name in os.environ:
            environment[name] = os.environ[name]
    return environment


def test_cli_allows_hostile_pythonpath_but_isolated_imports_ignore_it(
    tmp_path: Path,
) -> None:
    hostile = tmp_path / "hostile"
    hostile.mkdir()
    sentinel = tmp_path / "hostile-imported.txt"
    (hostile / "hashlib.py").write_text(
        "from pathlib import Path\n"
        f"Path({str(sentinel)!r}).write_text('imported', encoding='utf-8')\n"
        "raise RuntimeError('hostile hashlib imported')\n",
        encoding="utf-8",
    )
    environment = _isolated_cli_environment()
    environment["PYTHONPATH"] = str(hostile)
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(MODULE_PATH),
            "--closure",
            str(CLOSURE),
        ],
        check=False,
        capture_output=True,
        env=environment,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == ""
    assert completed.stdout.startswith("RESULT_JSON=")
    result = json.loads(completed.stdout.removeprefix("RESULT_JSON="))
    assert result == VERIFIER.verify(CLOSURE)
    assert not sentinel.exists()


@pytest.mark.parametrize("flags", [[], ["-B"], ["-I"]])
def test_cli_rejects_missing_isolation_or_no_bytecode_flag(flags: list[str]) -> None:
    environment = _isolated_cli_environment()
    completed = subprocess.run(
        [sys.executable, *flags, str(MODULE_PATH), "--closure", str(CLOSURE)],
        check=False,
        capture_output=True,
        env=environment,
        text=True,
    )
    assert completed.returncode == 1
    assert completed.stdout == ""
    assert completed.stderr.startswith("VERIFICATION_ERROR: CLI requires exact ")
    assert "Traceback" not in completed.stderr


def test_cli_rejects_mutable_no_bytecode_spoof_without_dash_b() -> None:
    program = (
        "import runpy,sys;"
        "sys.dont_write_bytecode=True;"
        f"sys.argv=[{str(MODULE_PATH)!r},'--closure',{str(CLOSURE)!r}];"
        f"runpy.run_path({str(MODULE_PATH)!r},run_name='__main__')"
    )
    completed = subprocess.run(
        [sys.executable, "-I", "-c", program],
        check=False,
        capture_output=True,
        cwd=ROOT,
        env=_isolated_cli_environment(),
        text=True,
    )
    assert completed.returncode == 1
    assert completed.stdout == ""
    assert completed.stderr.startswith("VERIFICATION_ERROR: CLI requires exact ")
    assert "Traceback" not in completed.stderr


@pytest.mark.parametrize(
    "name", ["PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONUSERBASE"]
)
def test_cli_rejects_other_python_injection_variables_cleanly(name: str) -> None:
    environment = _isolated_cli_environment()
    environment[name] = "forbidden"
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(MODULE_PATH),
            "--closure",
            str(CLOSURE),
        ],
        check=False,
        capture_output=True,
        cwd=ROOT,
        env=environment,
        text=True,
    )
    assert completed.returncode == 1
    assert completed.stdout == ""
    assert completed.stderr.splitlines() == [
        f"VERIFICATION_ERROR: Python injection environment variable is forbidden: {name}"
    ]
    assert "Traceback" not in completed.stderr


def test_verifier_has_no_subprocess_network_or_filesystem_write_capability() -> None:
    source = MODULE_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported_roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_roots.add(node.module.split(".", 1)[0])
    assert imported_roots.isdisjoint(
        {"http", "requests", "socket", "subprocess", "urllib"}
    )
    assert "os.O_RDONLY" in source
    assert "sys.flags.dont_write_bytecode" in source
    assert 'getattr(os, "O_NOFOLLOW", 0)' in source
    for forbidden in (
        "os.O_APPEND",
        "os.O_CREAT",
        "os.O_TRUNC",
        "os.O_WRONLY",
        ".mkdir(",
        ".rename(",
        ".replace(",
        ".unlink(",
        ".write_bytes(",
        ".write_text(",
    ):
        assert forbidden not in source
