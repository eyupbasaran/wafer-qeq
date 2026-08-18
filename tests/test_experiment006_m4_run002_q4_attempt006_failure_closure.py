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
    ROOT
    / "tools/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py"
)
MODULE_BYTES = 26620
MODULE_SHA256 = "416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10"
RESULT_STDOUT_BYTES = 726
RESULT_STDOUT_SHA256 = (
    "b5774e84e88e351371f8b59f2bf25d44e03a0e8caf3b61cd28eb4fe9553092b3"
)

SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_m4_q4_attempt006_failure_closure", MODULE_PATH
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


def _isolated_cli_environment() -> dict[str, str]:
    environment: dict[str, str] = {}
    for name in ("PATH", "SYSTEMROOT", "WINDIR"):
        if name in os.environ:
            environment[name] = os.environ[name]
    return environment


def test_closure_bytes_are_exact_canonical_and_non_authorizing() -> None:
    raw = VERIFIER._stable_read(CLOSURE)
    assert len(raw) == VERIFIER.EXPECTED_BYTES == 14582
    assert hashlib.sha256(raw).hexdigest() == VERIFIER.EXPECTED_SHA256
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n")
    assert b"\r" not in raw
    record = _live()
    assert raw == (
        json.dumps(record, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("ascii")
    assert record["schema"] == VERIFIER.EXPECTED_SCHEMA
    assert record["status"] == VERIFIER.EXPECTED_STATUS
    assert not any(record["authority"].values())  # type: ignore[union-attr]


def test_verifier_identity_and_canonical_result_are_frozen() -> None:
    raw = MODULE_PATH.read_bytes()
    assert len(raw) == MODULE_BYTES
    assert hashlib.sha256(raw).hexdigest() == MODULE_SHA256
    result = {
        "bytes": 14582,
        "contained_machine_id_empty_input": True,
        "failure_class": "contained-machine-id-empty-input",
        "failure_stage": "q4-builder",
        "governance_commit": VERIFIER.EXPECTED_G8,
        "host_machine_id_sha256": VERIFIER.EXPECTED_HOST_MACHINE_ID_SHA256,
        "physical_wse3_executed": False,
        "q4_record_created": False,
        "run002_claim_created": False,
        "schema": (
            "waferqeq.m4-run002-q4-attempt006-container-machine-id-"
            "failure-closure-verification.v1"
        ),
        "sha256": VERIFIER.EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": (
            "verified-consumed-terminal-compiler-free-q4-builder-"
            "container-machine-id-failure"
        ),
        "tests_completed": 516,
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


def test_terminal_streams_recompute_exact_empty_machine_id_failure() -> None:
    logs = _live()["failure"]["terminal_logs"]
    banner = logs["launcher_banner"]["content_utf8"].encode("utf-8")
    stderr = logs["program_stderr"]["content_utf8"].encode("utf-8")
    stdout = logs["program_stdout"]["content_utf8"].encode("utf-8")
    status = logs["status"]["content_utf8"].encode("utf-8")
    assert banner == VERIFIER.EXPECTED_LAUNCHER_BANNER.encode("utf-8")
    assert stderr == b"ERROR: input must not be empty: /etc/machine-id\n"
    assert (len(stderr), hashlib.sha256(stderr).hexdigest()) == (
        48,
        "e8c26346426e584db3aed10097d35530835aa9361b092cc398acaea8d454d437",
    )
    assert (len(banner + stderr), hashlib.sha256(banner + stderr).hexdigest()) == (
        223,
        "7e2d012506c55cc2b5e216e12cc91db22f1adf13292283a0c1161d240a8722ac",
    )
    assert stdout == b"" and hashlib.sha256(stdout).hexdigest() == VERIFIER.EMPTY_SHA256
    assert status == b"1\n"
    assert hashlib.sha256(status).hexdigest() == VERIFIER.ONE_STATUS_SHA256
    assert logs["qualifier_terminal_message"] == {
        "captured_verbatim": False,
        "deterministic_from_frozen_source": (
            "QUALIFICATION_ERROR: q4-builder exited 1; expected 0"
        ),
    }


def test_builder_control_flow_frontier_is_exact() -> None:
    failure = _live()["failure"]
    assert failure["builder_control_flow"] == VERIFIER.EXPECTED_CONTROL_FLOW
    assert failure["container_machine_id_observation"] == (
        VERIFIER.EXPECTED_MACHINE_ID_OBSERVATION
    )
    interpretation = failure["interpretation_boundary"]
    assert (
        interpretation["exact_container_mount_or_namespace_mechanism_established"]
        is False
    )
    assert interpretation["host_machine_id_invalid_established"] is False
    assert interpretation["qualification_evidence_invalidity_established"] is False
    assert interpretation["simulator_lock_caused_builder_failure"] is False


def test_host_and_contained_machine_identity_views_remain_distinct() -> None:
    record = _live()
    host = record["frozen_inputs"]["host_machine_id"]
    contained = record["failure"]["container_machine_id_observation"]
    assert host == {
        "bytes": 33,
        "path": "/etc/machine-id",
        "sha256": VERIFIER.EXPECTED_HOST_MACHINE_ID_SHA256,
    }
    assert contained["bytes_observed"] == 0
    assert contained["sha256"] == VERIFIER.EMPTY_SHA256
    assert contained["host_identity_equivalence_established"] is False
    assert contained["snapshot_returned"] is False


def test_successful_prefix_is_exact_through_inactive_gate() -> None:
    prefix = _live()["successful_prefix"]
    assert prefix["focused_tests"] == {
        "junit_verify_exit_status": 0,
        "pytest_exit_status": 0,
        "tests": 516,
    }
    assert prefix["replays"] == VERIFIER.EXPECTED_REPLAYS
    assert prefix["stage_statuses"] == VERIFIER.EXPECTED_STAGE_STATUSES
    assert prefix["stage_statuses"][-1] == {
        "expected": 1,
        "name": "inactive-gate",
        "observed": 1,
    }


def test_package_repository_and_governance_are_exact() -> None:
    frozen = _live()["frozen_inputs"]
    package = frozen["package"]
    assert package["inventory_complete"] is True
    assert package["member_count"] == 10
    assert package["inventory"] == VERIFIER.EXPECTED_PACKAGE_INVENTORY
    repository = frozen["repository"]
    assert repository["head"] == VERIFIER.EXPECTED_G8
    assert repository["tree"] == VERIFIER.EXPECTED_G8_TREE
    assert repository["parent"] == VERIFIER.EXPECTED_G7
    assert repository["clean_porcelain_v1_after_failure"] is True


def test_retained_state_and_observation_limitations_are_honest() -> None:
    observation = _live()["observation"]
    assert observation["post_failure_process_census"]["relevant_process_count"] == 0
    retained = observation["retained_state"]
    assert retained["root_clean_porcelain_v1"] is True
    assert retained["run002_claim_absent"] is True
    assert retained["run002_results_absent"] is True
    assert retained["q4_v5_absent"] is True
    assert retained["post_builder_one_shot_state_identity_recorded"] is False
    assert retained["simulator_lock_custody_authenticated"] is False
    assert retained["simulator_lock_exact_lstat_recorded"] is False
    audit = observation["audit"]
    assert audit["body_completion_marker_observed"] is False
    assert audit["builder_evidence_emitted_before_terminal_check"] is True
    assert audit["terminal_audit_failure_class"] == (
        "strict-simulator-lock-custody-mismatch"
    )


def test_not_reached_and_prohibited_execution_classes_remain_distinct() -> None:
    stages = _live()["stage_accounting"]
    assert stages["failure_stage"] == "q4-builder"
    assert stages["qualification_stages_completed"] is False
    assert stages["not_reached_after_failure"] == VERIFIER.EXPECTED_NOT_REACHED
    assert stages["execution_classes"] == VERIFIER.EXPECTED_EXECUTION_CLASSES
    for name in (
        "cerebras_runtime",
        "compiler",
        "fabric_simulator",
        "physical_wse3",
        "q4_record_created",
        "retained_timing",
        "run002_claim_creation",
        "run002_wrapper",
    ):
        assert stages["execution_classes"][name] is False


@pytest.mark.parametrize(
    ("path", "replacement", "message"),
    [
        (("version",), True, "version differs"),
        (("authority", "compile_authorized"), True, "authority differs"),
        (
            ("failure", "terminal_logs", "program_stderr", "content_utf8"),
            "different\n",
            "program stderr differs",
        ),
        (
            ("failure", "container_machine_id_observation", "bytes_observed"),
            33,
            "container machine-id observation differs",
        ),
        (
            ("failure", "builder_control_flow", "evidence_collection_reached"),
            True,
            "builder control flow differs",
        ),
        (
            ("successful_prefix", "focused_tests", "tests"),
            515,
            "focused tests differs",
        ),
        (
            ("observation", "retained_state", "q4_v5_absent"),
            False,
            "retained state boundary differs",
        ),
        (
            ("stage_accounting", "execution_classes", "compiler"),
            True,
            "stage accounting differs",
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


def test_extra_or_missing_top_level_keys_are_rejected() -> None:
    extra = copy.deepcopy(_live())
    extra["unexpected"] = False
    with pytest.raises(
        VERIFIER.ClosureVerificationError, match="closure top-level keys differs"
    ):
        VERIFIER.validate_closure_record(extra)
    missing = copy.deepcopy(_live())
    del missing["failure"]["builder_control_flow"]["gate_loaded"]
    with pytest.raises(
        VERIFIER.ClosureVerificationError, match="builder control flow differs"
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
def test_strict_json_rejects_duplicate_nonfinite_float_or_noncanonical_bytes(
    payload: bytes,
) -> None:
    with pytest.raises(VERIFIER.ClosureVerificationError):
        VERIFIER.strict_json_bytes(payload, "mutation")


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
    result = json.loads(completed.stdout.removeprefix("RESULT_JSON="))
    assert result == VERIFIER.verify(CLOSURE)
    assert not sentinel.exists()


@pytest.mark.parametrize("flags", [[], ["-B"], ["-I"]])
def test_cli_rejects_missing_isolation_or_no_bytecode_flag(flags: list[str]) -> None:
    completed = subprocess.run(
        [sys.executable, *flags, str(MODULE_PATH), "--closure", str(CLOSURE)],
        check=False,
        capture_output=True,
        env=_isolated_cli_environment(),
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
