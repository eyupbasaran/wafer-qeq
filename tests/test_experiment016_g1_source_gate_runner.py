"""Mocked checks for the Experiment016 G1 source-only runner."""

from __future__ import annotations

import importlib
import json
from pathlib import Path
import subprocess

import pytest


RUNNER = importlib.import_module("tools.run_exp016_g1_source_gate")
CONTRACT = importlib.import_module("tools.exp016_g1_contract")

EXPECTED_TEST_FILES = (
    "tests/test_experiment016_device_program.py",
    "tests/test_experiment016_csl_source.py",
    "tests/test_experiment016_descriptor_2d_v2.py",
    "tests/test_experiment016_descriptor_2d_csl_candidate_v1.py",
    "tests/test_experiment016_compile_development.py",
    "tests/test_experiment016_compile_audit.py",
    "tests/test_experiment016_compiler_facts_v2.py",
    "tests/test_experiment016_runtime_untimed.py",
    "tests/test_experiment016_runtime_production.py",
    "tests/test_experiment016_observation_supervisor.py",
    "tests/test_experiment016_observe_compile_v2.py",
    "tests/test_experiment016_isolation_handoff_v2.py",
    "tests/test_experiment016_isolation_launcher_linux.py",
    "tests/test_experiment016_g1_protocol.py",
    "tests/test_experiment016_g1_junit_contract.py",
    "tests/test_experiment016_g1_source_gate_runner.py",
    "tests/test_experiment016_g1_collection_ledger.py",
    "tests/test_experiment016_g1_contract_v2.py",
    "tests/test_experiment016_g1_source_receipt_verifier.py",
    "tests/test_experiment016_g1l_contract.py",
    "tests/test_experiment016_g1l_version_probe.py",
    "tests/test_experiment016_g1l_receipt_verifier.py",
)

EXPECTED_DESELECTIONS = (
    "tests/test_experiment016_observation_supervisor.py::"
    "test_supervisor_is_explicitly_unrunnable_on_non_posix",
    "tests/test_experiment016_runtime_production.py::"
    "test_supervisor_is_explicitly_posix_only",
)


def _workspace(tmp_path: Path) -> Path:
    workspace = tmp_path / "workspace"
    (workspace / "src").mkdir(parents=True)
    for relative in EXPECTED_TEST_FILES:
        path = workspace / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# source-only test fixture\n", encoding="utf-8")
    return workspace


def _bind_active_venv(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    prefix = (tmp_path / "venv").resolve()
    base_prefix = (tmp_path / "base-python").resolve()
    executable = prefix / "bin" / "python"
    monkeypatch.setattr(RUNNER.sys, "executable", str(executable))
    monkeypatch.setattr(RUNNER.sys, "prefix", str(prefix))
    monkeypatch.setattr(RUNNER.sys, "exec_prefix", str(prefix))
    monkeypatch.setattr(RUNNER.sys, "base_prefix", str(base_prefix))
    monkeypatch.setattr(RUNNER.sys, "base_exec_prefix", str(base_prefix))
    return executable


class _FakeVerifier:
    def __init__(
        self,
        *,
        rejection: str | None = None,
        junit_sha256: str | None = None,
    ) -> None:
        self.rejection = rejection
        self.junit_sha256 = junit_sha256
        self.exit_codes: list[int] = []

    def verify_junit(self, junit_path, contract, *, pytest_exit_code):
        self.exit_codes.append(pytest_exit_code)
        if self.rejection is not None:
            raise ValueError(self.rejection)
        assert Path(junit_path).is_file()
        assert contract["schema"] == "test-contract"
        result = {
            "schema": "test-verification",
            "pytest_exit_code": pytest_exit_code,
            "passed": 1,
        }
        if self.junit_sha256 is not None:
            result["junit_sha256"] = self.junit_sha256
        return result


def _install_contract(
    monkeypatch: pytest.MonkeyPatch,
    verifier: _FakeVerifier,
) -> None:
    contract = {
        "schema": "test-contract",
        "version": 1,
        "record": {"schema": "test-record", "version": 1},
    }
    monkeypatch.setattr(
        RUNNER,
        "_load_contract_context",
        lambda _path: (verifier, contract, contract["record"]),
    )


def _install_fake_process(
    monkeypatch: pytest.MonkeyPatch,
    *,
    returncode: int = 0,
    timeout: bool = False,
    repeat_timeout: bool = False,
    wait_error: subprocess.SubprocessError | None = None,
    launch_error: OSError | None = None,
) -> dict[str, object]:
    observed: dict[str, object] = {}

    class FakeProcess:
        def __init__(self, argv, **kwargs) -> None:
            if launch_error is not None:
                raise launch_error
            observed["argv"] = tuple(argv)
            observed["kwargs"] = kwargs
            self.pid = 4242
            self.returncode = None if timeout else returncode
            self._first_communicate = True
            junit_argument = next(
                item for item in argv if item.startswith("--junitxml=")
            )
            Path(junit_argument.split("=", 1)[1]).write_text(
                '<testsuite tests="1" failures="0" errors="0" skipped="0">'
                '<testcase classname="source" name="test_mocked" />'
                "</testsuite>",
                encoding="utf-8",
            )
            kwargs["stdout"].write(b"mocked pytest stdout\n")
            kwargs["stderr"].write(b"")

        def communicate(self, timeout=None):
            if (
                timeout is not None
                and (repeat_timeout or self._first_communicate)
                and (repeat_timeout or self.returncode is None)
            ):
                self._first_communicate = False
                raise subprocess.TimeoutExpired(observed["argv"], timeout)
            return (None, None)

        def kill(self) -> None:
            self.returncode = -9

        def wait(self, timeout=None):
            if wait_error is not None:
                raise wait_error
            return self.returncode

    monkeypatch.setattr(RUNNER.subprocess, "Popen", FakeProcess)

    def terminate(process) -> None:
        observed["terminated_pid"] = process.pid
        process.returncode = -9
        return None

    monkeypatch.setattr(RUNNER, "_terminate_process_group", terminate)
    return observed


def _run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    verifier: _FakeVerifier,
    *,
    inventory_snapshots: tuple[dict[str, object], dict[str, object]] | None = None,
    preexisting_junit: bool = False,
) -> tuple[dict[str, object], Path]:
    workspace = _workspace(tmp_path)
    contract = tmp_path / "contract.json"
    contract.write_text('{"schema":"test-contract"}\n', encoding="utf-8")
    receipt = tmp_path / "evidence" / "gate.receipt.json"
    if preexisting_junit:
        receipt.parent.mkdir(parents=True)
        for output in (
            receipt.with_name("gate.junit.xml"),
            receipt.with_name("gate.stdout.txt"),
            receipt.with_name("gate.stderr.txt"),
        ):
            output.write_text("stale evidence", encoding="utf-8")
    monkeypatch.setattr(RUNNER, "_require_linux", lambda: None)
    monkeypatch.setattr(
        RUNNER,
        "_active_venv_python",
        lambda: Path(RUNNER.sys.executable),
    )
    monkeypatch.setattr(RUNNER, "_validate_source_residency", lambda **_kwargs: None)
    _install_contract(monkeypatch, verifier)
    default_inventory = {
        "manifest_path": str(workspace / "provenance/g1/source-manifest.jsonl"),
        "manifest_size_bytes": 123,
        "manifest_sha256": "a" * 64,
        "entry_count": len(EXPECTED_TEST_FILES),
        "records_sha256": "b" * 64,
        "workspace_inventory_equal": True,
    }
    snapshots = inventory_snapshots or (
        default_inventory,
        dict(default_inventory),
    )
    snapshot_iterator = iter(snapshots)
    monkeypatch.setattr(
        RUNNER,
        "_validate_source_inventory",
        lambda **_kwargs: dict(next(snapshot_iterator)),
    )
    monkeypatch.setattr(
        RUNNER,
        "_validate_contract_execution",
        lambda **_kwargs: None,
    )
    result = RUNNER.run_gate(
        contract_path=contract,
        workspace=workspace,
        receipt_path=receipt,
    )
    assert json.loads(receipt.read_text(encoding="ascii")) == result
    return result, receipt


def test_fixed_selection_and_command_have_no_sdk_launch_path(tmp_path, monkeypatch):
    assert RUNNER.TEST_FILES == EXPECTED_TEST_FILES
    assert RUNNER.DESELECTED_NODES == EXPECTED_DESELECTIONS
    junit = tmp_path / "owned-junit.xml"
    basetemp = tmp_path / "owned-basetemp"
    workspace = tmp_path / "workspace"
    python_executable = _bind_active_venv(monkeypatch, tmp_path)
    assert RUNNER._active_venv_python() == python_executable
    with monkeypatch.context() as inactive:
        inactive.setattr(RUNNER.sys, "base_prefix", RUNNER.sys.prefix)
        with pytest.raises(RUNNER.RunnerError, match="active virtual environment"):
            RUNNER._active_venv_python()
    with monkeypatch.context() as substituted:
        substituted.setattr(
            RUNNER.sys,
            "executable",
            str(Path(RUNNER.sys.base_prefix) / "bin" / "python3.12"),
        )
        with pytest.raises(RUNNER.RunnerError, match="Python path differs"):
            RUNNER._active_venv_python()
    argv = RUNNER._pytest_argv(workspace=workspace, junit_path=junit, basetemp=basetemp)
    assert argv[:4] == (
        str(python_executable),
        "-B",
        "-m",
        "pytest",
    )
    assert (
        tuple(
            item.removeprefix("--deselect=")
            for item in argv
            if item.startswith("--deselect=")
        )
        == EXPECTED_DESELECTIONS
    )
    assert argv[-len(EXPECTED_TEST_FILES) :] == EXPECTED_TEST_FILES
    assert f"--junitxml={junit}" in argv
    assert argv[4:6] == ("-c", "/dev/null")
    assert f"--rootdir={workspace}" in argv
    assert f"--confcutdir={workspace}" in argv
    assert "--noconftest" in argv
    assert "markers=artifact_required: requires an external artifact" in argv
    assert f"--basetemp={basetemp}" in argv
    assert not any(
        item in {"cslc", "cs_python", "csrun", "fabric_simulator", "apptainer"}
        for item in argv
    )
    resident_runner = workspace / RUNNER.RUNNER_SOURCE_PATH
    resident_contract = workspace / RUNNER.CONTRACT_SOURCE_PATH
    resident_runner.parent.mkdir(parents=True)
    resident_contract.parent.mkdir(parents=True)
    resident_runner.write_text("# exact runner source\n", encoding="utf-8")
    resident_contract.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(RUNNER, "__file__", str(resident_runner))
    RUNNER._validate_source_residency(
        workspace=workspace.resolve(),
        contract_path=resident_contract.resolve(),
    )
    with pytest.raises(RUNNER.RunnerError, match="contract is not the exact"):
        RUNNER._validate_source_residency(
            workspace=workspace.resolve(),
            contract_path=(tmp_path / "substituted-contract.json").resolve(),
        )
    substituted_runner = tmp_path / "substituted-runner.py"
    substituted_runner.write_text("# substituted runner\n", encoding="utf-8")
    monkeypatch.setattr(RUNNER, "__file__", str(substituted_runner))
    with pytest.raises(RUNNER.RunnerError, match="runner is not the exact"):
        RUNNER._validate_source_residency(
            workspace=workspace.resolve(),
            contract_path=resident_contract.resolve(),
        )


def test_child_environment_is_allowlisted_and_uses_controlled_source(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv("CMADDR", "forbidden")
    monkeypatch.setenv("CS_IP_ADDR", "forbidden")
    monkeypatch.setenv("PYTEST_ADDOPTS", "--collect-only")
    monkeypatch.setenv("PYTHONPATH", "host-contamination")
    workspace = _workspace(tmp_path)
    temporary_root = tmp_path / "owned-root"
    temporary_root.mkdir()
    python_executable = _bind_active_venv(monkeypatch, tmp_path)
    environment = RUNNER._build_child_environment(workspace, temporary_root)
    assert set(environment) == set(RUNNER.FIXED_ENVIRONMENT) | {
        "HOME",
        "PATH",
        "PYTHONPATH",
        "TMPDIR",
        "XDG_CACHE_HOME",
    }
    assert environment["PYTHONPATH"] == str(workspace / "src")
    assert environment["PATH"].startswith(f"{python_executable.parent}:")
    for forbidden in ("CMADDR", "CS_IP_ADDR", "PYTEST_ADDOPTS"):
        assert forbidden not in environment
    assert environment["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] == "1"


def _contract_execution_record() -> dict[str, object]:
    return {
        "gate_id": CONTRACT.GATE_ID,
        "state": CONTRACT.FROZEN_STATE,
        "selection": {
            "test_files": list(CONTRACT.EXPECTED_TEST_FILES),
            "deselected_nodes": list(CONTRACT.EXPECTED_DESELECTED_NODES),
            "marker_expression": "not artifact_required",
            "pytest_config": "/dev/null",
            "rootdir": "{workspace}",
            "confcutdir": "{workspace}",
            "noconftest": True,
            "plugin_autoload_disabled": True,
            "cacheprovider_disabled": True,
            "strict_config": True,
            "strict_markers": True,
            "warnings": "error",
            "junit_family": "xunit2",
            "junit_suite_name": RUNNER.JUNIT_SUITE_NAME,
        },
        "command": {
            "normalized_argv": list(CONTRACT.EXPECTED_NORMALIZED_ARGV),
            "cwd": "{workspace}",
            "shell": False,
        },
        "environment": {
            "static_values": dict(CONTRACT.FIXED_ENVIRONMENT),
            "dynamic_values": dict(CONTRACT.DYNAMIC_ENVIRONMENT),
            "constructed_without_inheritance": True,
            "expected_key_count": len(CONTRACT.FIXED_ENVIRONMENT)
            + len(CONTRACT.DYNAMIC_ENVIRONMENT),
        },
        "limits": {
            "max_junit_bytes": CONTRACT.MAX_JUNIT_BYTES,
            "max_stdout_bytes": CONTRACT.MAX_STDOUT_BYTES,
            "max_stderr_bytes": CONTRACT.MAX_STDERR_BYTES,
            "max_manifest_bytes": CONTRACT.MAX_MANIFEST_BYTES,
            "pytest_timeout_seconds": CONTRACT.PYTEST_TIMEOUT_SECONDS,
            "termination_grace_seconds": CONTRACT.TERMINATION_GRACE_SECONDS,
        },
        "authorization": dict(CONTRACT.AUTHORIZATION),
    }


def test_frozen_contract_templates_equal_the_actual_runner_boundary(
    tmp_path,
    monkeypatch,
):
    workspace = _workspace(tmp_path)
    temporary_root = tmp_path / "owned-contract-root"
    temporary_root.mkdir()
    _bind_active_venv(monkeypatch, tmp_path)
    environment = RUNNER._build_child_environment(workspace, temporary_root)
    argv = RUNNER._pytest_argv(
        workspace=workspace,
        junit_path=temporary_root / "pytest.junit.xml",
        basetemp=temporary_root / "pytest-basetemp",
    )
    record = _contract_execution_record()
    RUNNER._validate_contract_execution(
        record=record,
        workspace=workspace,
        temporary_root=temporary_root,
        argv=argv,
        environment=environment,
    )

    changed = json.loads(json.dumps(record))
    changed["selection"]["test_files"] = list(reversed(EXPECTED_TEST_FILES))
    with pytest.raises(RUNNER.RunnerError, match="selection differs"):
        RUNNER._validate_contract_execution(
            record=changed,
            workspace=workspace,
            temporary_root=temporary_root,
            argv=argv,
            environment=environment,
        )


def test_success_uses_actual_zero_exit_and_publishes_owned_junit(
    tmp_path,
    monkeypatch,
):
    verifier = _FakeVerifier()
    observed = _install_fake_process(monkeypatch)
    result, receipt = _run(tmp_path, monkeypatch, verifier)
    assert result["status"] == "pass"
    assert result["outcome"] == "source-gate-passed"
    assert result["schema"] == RUNNER.RECEIPT_SCHEMA
    assert result["version"] == 2
    assert result["path_semantics"] == RUNNER.RECEIPT_PATH_SEMANTICS
    assert result["process"]["returncode"] == 0
    assert result["process"]["timed_out"] is False
    assert result["process"]["signal"] is None
    assert verifier.exit_codes == [0]
    assert result["verifier"]["passed"] is True
    assert result["source_inventory"]["pre_post_equal"] is True
    assert result["source_inventory"]["pre"] == result["source_inventory"]["post"]
    assert result["source_inventory"]["pre"]["workspace_inventory_equal"] is True
    assert result["authorization"] == RUNNER.AUTHORIZATION
    assert set(result["authorization"].values()) == {False}
    junit = receipt.with_name("gate.junit.xml")
    assert result["junit"]["path"] == str(junit)
    assert junit.is_file()
    stdout = receipt.with_name("gate.stdout.txt")
    stderr = receipt.with_name("gate.stderr.txt")
    assert result["process"]["stdout"]["path"] == str(stdout)
    assert result["process"]["stderr"]["path"] == str(stderr)
    assert stdout.read_bytes() == b"mocked pytest stdout\n"
    assert stderr.read_bytes() == b""
    assert result["process"]["stdout"]["sha256"] == RUNNER._sha256_bytes(
        stdout.read_bytes()
    )
    assert result["process"]["stderr"]["sha256"] == RUNNER._sha256_bytes(b"")
    assert not Path(result["temporary_root"]["path"]).exists()
    kwargs = observed["kwargs"]
    assert kwargs["shell"] is False
    assert kwargs["start_new_session"] is True
    assert kwargs["env"] == result["environment"]["values"]


def test_post_source_inventory_change_is_fail_closed(tmp_path, monkeypatch):
    verifier = _FakeVerifier()
    _install_fake_process(monkeypatch)
    pre = {
        "manifest_path": "source-manifest.jsonl",
        "manifest_size_bytes": 123,
        "manifest_sha256": "a" * 64,
        "entry_count": len(EXPECTED_TEST_FILES),
        "records_sha256": "b" * 64,
        "workspace_inventory_equal": True,
    }
    post = dict(pre)
    post["records_sha256"] = "c" * 64
    result, _receipt = _run(
        tmp_path,
        monkeypatch,
        verifier,
        inventory_snapshots=(pre, post),
    )
    assert result["status"] == "fail"
    assert result["outcome"] == "post-source-inventory-rejected"
    assert result["source_inventory"] == {
        "pre": pre,
        "post": post,
        "pre_post_equal": False,
    }
    assert result["errors"][-1]["stage"] == "post-source-inventory"
    assert "inventories differ" in result["errors"][-1]["message"]


def test_nonzero_exit_is_not_replaceable_by_a_claimed_zero(
    tmp_path,
    monkeypatch,
):
    verifier = _FakeVerifier(rejection="pytest exit code is not exactly zero")
    _install_fake_process(monkeypatch, returncode=7)
    result, _receipt = _run(tmp_path, monkeypatch, verifier)
    assert result["status"] == "fail"
    assert result["outcome"] == "pytest-nonzero"
    assert result["process"]["returncode"] == 7
    assert verifier.exit_codes == [7]
    assert result["verifier"]["passed"] is False


def test_timeout_records_killed_process_group_and_signal(
    tmp_path,
    monkeypatch,
):
    verifier = _FakeVerifier(rejection="pytest exit code is not exactly zero")
    observed = _install_fake_process(monkeypatch, timeout=True)
    result, _receipt = _run(tmp_path, monkeypatch, verifier)
    assert result["status"] == "fail"
    assert result["outcome"] == "pytest-timeout"
    assert result["process"]["timed_out"] is True
    assert result["process"]["returncode"] == -9
    assert result["process"]["signal"] == 9
    assert observed["terminated_pid"] == 4242
    assert verifier.exit_codes == [-9]


def test_repeated_timeout_retains_temporary_root_when_cleanup_is_unproven(
    tmp_path,
    monkeypatch,
):
    verifier = _FakeVerifier(rejection="pytest exit code is not exactly zero")
    _install_fake_process(
        monkeypatch,
        timeout=True,
        repeat_timeout=True,
        wait_error=subprocess.TimeoutExpired(("wait",), 1),
    )
    result, _receipt = _run(tmp_path, monkeypatch, verifier)
    assert result["status"] == "fail"
    assert result["outcome"] == "temporary-root-cleanup-failed"
    assert result["process"]["timed_out"] is True
    assert result["process"]["cleanup_error"] is not None
    assert result["temporary_root"]["cleanup_succeeded"] is False
    assert Path(result["temporary_root"]["path"]).is_dir()
    assert result["errors"][-1]["stage"] == "temporary-root-cleanup"
    assert "retained" in result["errors"][-1]["message"]


def test_signal_exit_is_recorded_exactly(tmp_path, monkeypatch):
    verifier = _FakeVerifier(rejection="pytest exit code is not exactly zero")
    _install_fake_process(monkeypatch, returncode=-15)
    result, _receipt = _run(tmp_path, monkeypatch, verifier)
    assert result["status"] == "fail"
    assert result["outcome"] == "pytest-signal"
    assert result["process"]["returncode"] == -15
    assert result["process"]["signal"] == 15
    assert verifier.exit_codes == [-15]


def test_zero_exit_with_verifier_rejection_still_writes_failure_receipt(
    tmp_path,
    monkeypatch,
):
    verifier = _FakeVerifier(rejection="JUnit digest differs")
    _install_fake_process(monkeypatch)
    result, receipt = _run(tmp_path, monkeypatch, verifier)
    assert result["status"] == "fail"
    assert result["outcome"] == "junit-verifier-rejected"
    assert receipt.is_file()
    assert result["errors"][-1]["stage"] == "junit-verification"


def test_subprocess_launch_failure_still_writes_terminal_receipt(
    tmp_path,
    monkeypatch,
):
    verifier = _FakeVerifier()
    _install_fake_process(
        monkeypatch,
        launch_error=OSError("mocked launch failure"),
    )
    result, receipt = _run(tmp_path, monkeypatch, verifier)
    assert result["status"] == "fail"
    assert result["outcome"] == "pytest-launch-failed"
    assert result["process"]["launched"] is False
    assert result["process"]["returncode"] is None
    assert "mocked launch failure" in result["process"]["execution_error"]["message"]
    assert result["verifier"]["invoked"] is False
    assert receipt.is_file()
    assert not list(receipt.parent.glob(f".{receipt.name}.*.tmp"))


def test_contract_record_accessor_supports_legacy_and_envelope_shapes():
    legacy = {"schema": "legacy", "version": 1}
    record = {"schema": "record", "version": 1}
    assert RUNNER._contract_record(legacy) is legacy
    assert RUNNER._contract_record({"record": record}) is record
    with pytest.raises(RUNNER.RunnerError, match="must be a mapping"):
        RUNNER._contract_record({"record": []})


def test_preexisting_junit_is_removed_before_launch_failure(tmp_path, monkeypatch):
    verifier = _FakeVerifier()
    _install_fake_process(
        monkeypatch,
        launch_error=OSError("mocked launch failure"),
    )
    result, receipt = _run(
        tmp_path,
        monkeypatch,
        verifier,
        preexisting_junit=True,
    )
    assert result["outcome"] == "runner-preflight-failed"
    assert result["junit"]["preexisting_removed"] is False
    assert receipt.with_name("gate.junit.xml").read_text(encoding="utf-8") == (
        "stale evidence"
    )
    assert receipt.with_name("gate.stdout.txt").read_text(encoding="utf-8") == (
        "stale evidence"
    )
    assert receipt.with_name("gate.stderr.txt").read_text(encoding="utf-8") == (
        "stale evidence"
    )
    assert "pre-existing JUnit output is forbidden" in result["errors"][0]["message"]


def test_published_and_verified_junit_digest_must_match(tmp_path, monkeypatch):
    verifier = _FakeVerifier(junit_sha256="0" * 64)
    _install_fake_process(monkeypatch)
    result, receipt = _run(tmp_path, monkeypatch, verifier)
    assert result["status"] == "fail"
    assert result["outcome"] == "junit-verifier-rejected"
    assert receipt.with_name("gate.junit.xml").is_file()
    assert "SHA-256 values differ" in result["verifier"]["error"]["message"]


def test_workspace_rejects_src_symlink_escape_where_supported(tmp_path):
    workspace = _workspace(tmp_path)
    source = workspace / "src"
    source.rmdir()
    outside = tmp_path / "outside-src"
    outside.mkdir()
    try:
        source.symlink_to(outside, target_is_directory=True)
    except OSError as error:
        pytest.skip(f"symlink creation is unavailable: {error}")
    with pytest.raises(RUNNER.RunnerError, match="src must be a real directory"):
        RUNNER._validate_workspace(workspace)


def test_bounded_reader_rejects_symlink_where_supported(tmp_path):
    target = tmp_path / "target.xml"
    target.write_text("<testsuite/>", encoding="utf-8")
    link = tmp_path / "link.xml"
    try:
        link.symlink_to(target)
    except OSError as error:
        pytest.skip(f"symlink creation is unavailable: {error}")
    with pytest.raises(RUNNER.RunnerError, match="regular file"):
        RUNNER._read_bounded_regular_file(link, label="JUnit", max_bytes=1024)
