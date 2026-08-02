from __future__ import annotations

import base64
import hashlib
import importlib
import importlib.util
import io
import json
import os
import shutil
import stat
import sys
import time
from collections.abc import Callable
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_compile_receipt_tests",
    EXPERIMENT / "__init__.py",
    submodule_search_locations=[str(EXPERIMENT)],
)
assert SPEC is not None and SPEC.loader is not None
WQ = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = WQ
SPEC.loader.exec_module(WQ)
COMPILE = importlib.import_module(f"{SPEC.name}.compile_development")


def test_stream_capture_closes_owned_reader() -> None:
    overflow = COMPILE.threading.Event()
    stream = io.BytesIO(b"bounded output")
    capture = COMPILE._StreamCapture(1024, overflow)

    capture.read_from(stream)

    assert stream.closed is True
    assert capture.snapshot() == (
        b"bounded output",
        len(b"bounded output"),
        hashlib.sha256(b"bounded output").hexdigest(),
        False,
        True,
    )


def _process_result(
    *,
    exit_status: int | None = 0,
    stdout: bytes = b"",
    stderr: bytes = b"",
    timed_out: bool = False,
    output_limit_exceeded: bool = False,
) -> object:
    return COMPILE.BoundedProcessResult(
        started_utc="2026-07-26T12:00:00.000000Z",
        ended_utc="2026-07-26T12:00:00.100000Z",
        duration_ns=100_000_000,
        exit_status=exit_status,
        stdout=stdout,
        stderr=stderr,
        stdout_total_bytes=len(stdout),
        stderr_total_bytes=len(stderr),
        stdout_sha256=hashlib.sha256(stdout).hexdigest(),
        stderr_sha256=hashlib.sha256(stderr).hexdigest(),
        stdout_truncated=False,
        stderr_truncated=False,
        timed_out=timed_out,
        output_limit_exceeded=output_limit_exceeded,
        capture_complete=True,
        group_termination_attempted=False,
        group_termination_result="not-needed",
    )


class FakeCompiler:
    def __init__(
        self,
        compile_action: Callable[[Path], None],
        *,
        compile_exit_status: int = 0,
        version_action: Callable[[Path, Path], None] | None = None,
        version_stdout: bytes = COMPILE.EXPECTED_CSLC_VERSION_STDOUT,
    ) -> None:
        self.compile_action = compile_action
        self.compile_exit_status = compile_exit_status
        self.version_action = version_action
        self.version_stdout = version_stdout
        self.calls: list[
            tuple[tuple[str, ...], Path, Path, int, int, dict[str, str]]
        ] = []

    def __call__(
        self,
        argv: tuple[str, ...],
        executable: Path,
        cwd: Path,
        timeout_seconds: int,
        max_output_bytes: int,
        environment: dict[str, str],
    ) -> object:
        self.calls.append(
            (
                argv,
                executable,
                cwd,
                timeout_seconds,
                max_output_bytes,
                dict(environment),
            )
        )
        if argv == ("cslc-version-probe", "--version"):
            if self.version_action is not None:
                self.version_action(cwd, executable)
            return _process_result(stdout=self.version_stdout)
        assert argv == COMPILE.DOCUMENTED_ARGV
        self.compile_action(cwd)
        return _process_result(
            exit_status=self.compile_exit_status,
            stdout=b"compile stdout\n",
            stderr=b"compile stderr\n" if self.compile_exit_status else b"",
        )


def _valid_output(cwd: Path) -> None:
    output = cwd / "out"
    (output / "routes").mkdir(parents=True)
    (output / "artifact.bin").write_bytes(b"compiled-image")
    (output / "routes/routes.json").write_bytes(b'{"route":"east"}\n')


def _executable_copy(root: Path, name: str) -> Path:
    target = root / f"{name}{Path(sys.executable).suffix}"
    shutil.copy2(sys.executable, target)
    if os.name != "nt":
        target.chmod(target.stat().st_mode | stat.S_IXUSR)
    return target


def _receipt(path: Path) -> tuple[bytes, dict[str, object]]:
    payload = path.read_bytes()
    value = json.loads(payload)
    assert payload == COMPILE._canonical_json_bytes(value) + b"\n"
    return payload, value


def test_documented_compile_argv_is_exact() -> None:
    assert COMPILE.DOCUMENTED_ARGV == (
        "cslc",
        "./layout.csl",
        "--arch=wse3",
        "--fabric-dims=10,3",
        "--fabric-offsets=4,1",
        "--params=width:3,height:1,REDUCE_COLOR_ID:8",
        "--memcpy",
        "--channels=1",
        "--width-west-buf=0",
        "--width-east-buf=0",
        "-o",
        "out",
        "--out-routes",
    )


def test_document_preserves_development_only_claim_boundary() -> None:
    document = (EXPERIMENT / "DEVELOPMENT_COMPILE_RECEIPT.md").read_text(
        encoding="utf-8"
    )
    normalized = " ".join(document.split())
    assert "compiler-untrusted; execution-ineligible" in normalized
    assert "does not import the Cerebras runtime" in normalized
    assert "Fabric Simulator or physical WSE-3 evidence" in normalized
    assert "independently trusted compile-tree/fact auditor" in normalized
    assert "without an OS sandbox" in normalized
    assert "spawn descendants or contact networks" in normalized
    assert "does not use a Windows Job Object" in normalized


def test_real_process_adapter_enforces_timeout_and_output_cap(
    tmp_path: Path,
) -> None:
    timed = COMPILE._run_bounded_process(
        ("python", "-c", "import time; time.sleep(5)"),
        Path(sys.executable),
        tmp_path,
        1,
        1024,
    )
    assert timed.timed_out
    assert not timed.output_limit_exceeded

    noisy = COMPILE._run_bounded_process(
        (
            "python",
            "-c",
            (
                "import sys,time;sys.stdout.write('x'*8192);"
                "sys.stdout.flush();time.sleep(5)"
            ),
        ),
        Path(sys.executable),
        tmp_path,
        5,
        128,
    )
    assert noisy.output_limit_exceeded
    assert noisy.stdout_truncated
    assert len(noisy.stdout) == 128
    assert noisy.stdout_total_bytes == 8192


def test_parent_exit_with_descendant_holding_streams_obeys_one_deadline(
    tmp_path: Path,
) -> None:
    child = (
        "import subprocess,sys;"
        "subprocess.Popen([sys.executable,'-c',"
        "'import time; time.sleep(3)'],stdout=sys.stdout,stderr=sys.stderr)"
    )
    started = time.monotonic()
    result = COMPILE._run_bounded_process(
        ("python", "-c", child),
        Path(sys.executable),
        tmp_path,
        1,
        1024,
    )
    elapsed = time.monotonic() - started

    assert 0.8 <= elapsed < 1.8
    assert result.timed_out is True
    assert result.capture_complete is False
    assert result.group_termination_attempted is True
    assert result.group_termination_result != "not-needed"


def test_posix_group_signal_is_attempted_after_leader_exit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class ExitedLeader:
        pid = 424242

        @staticmethod
        def poll() -> int:
            return 0

    calls: list[tuple[int, int]] = []

    def absent_group(process_group: int, requested_signal: int) -> None:
        calls.append((process_group, requested_signal))
        raise ProcessLookupError

    monkeypatch.setattr(COMPILE, "_POSIX_PROCESS_GROUPS", True)
    monkeypatch.setattr(COMPILE.os, "killpg", absent_group, raising=False)
    result = COMPILE._terminate_process_group(
        ExitedLeader(),
        deadline=time.monotonic() + 0.1,
    )

    assert calls == [(ExitedLeader.pid, COMPILE.signal.SIGTERM)]
    assert result == "process-group-absent"


def test_explicit_distinct_version_probe_is_mandatory(tmp_path: Path) -> None:
    missing_runner = FakeCompiler(_valid_output)
    with pytest.raises(
        COMPILE.CompilerResolutionError,
        match="explicit cslc version-probe launcher path is required",
    ):
        COMPILE.run_development_compile(
            workspace=tmp_path,
            run_name="missing-probe",
            cslc_path=Path(sys.executable),
            _process_runner=missing_runner,
        )
    assert missing_runner.calls == []

    same_runner = FakeCompiler(_valid_output)
    with pytest.raises(
        COMPILE.CompilerResolutionError,
        match="must be distinct executables",
    ):
        COMPILE.run_development_compile(
            workspace=tmp_path,
            run_name="same-probe",
            cslc_path=Path(sys.executable),
            cslc_version_probe_path=Path(sys.executable),
            _process_runner=same_runner,
        )
    assert same_runner.calls == []


def test_hardlinked_version_probe_is_rejected(tmp_path: Path) -> None:
    compiler_path = _executable_copy(tmp_path, "hardlink-compiler")
    probe_path = tmp_path / f"hardlink-probe{Path(sys.executable).suffix}"
    try:
        os.link(compiler_path, probe_path)
    except (OSError, NotImplementedError):
        pytest.skip("hardlink creation is unavailable")

    runner = FakeCompiler(_valid_output)
    with pytest.raises(
        COMPILE.CompilerResolutionError,
        match="must be distinct executables",
    ):
        COMPILE.run_development_compile(
            workspace=tmp_path,
            run_name="hardlinked-probe",
            cslc_path=compiler_path,
            cslc_version_probe_path=probe_path,
            _process_runner=runner,
        )
    assert runner.calls == []


def test_unexpected_version_bytes_are_retained_and_compile_is_not_run(
    tmp_path: Path,
) -> None:
    runner = FakeCompiler(
        _valid_output,
        version_stdout=b"cslc 2.10.0\n",
    )
    result = COMPILE.run_development_compile(
        workspace=tmp_path,
        run_name="unexpected-version-bytes",
        cslc_path=Path(sys.executable),
        cslc_version_probe_path=_executable_copy(
            tmp_path,
            "probe-unexpected-version-bytes",
        ),
        _process_runner=runner,
    )
    _, receipt = _receipt(result.receipt_path)

    assert result.outcome == "compiler-version-probe-unexpected-output"
    assert result.wrapper_exit_status == 127
    assert [call[0] for call in runner.calls] == [("cslc-version-probe", "--version")]
    stdout = receipt["compiler"]["version_probe"]["process"]["stdout"]
    assert base64.b64decode(stdout["captured_base64"]) == b"cslc 2.10.0\n"
    assert receipt["receipt_version"] == 3
    assert receipt["trust"]["execution_eligible"] is False


def test_success_receipt_is_canonical_bounded_and_ineligible(
    tmp_path: Path,
) -> None:
    compiler = FakeCompiler(_valid_output)
    result = COMPILE.run_development_compile(
        workspace=tmp_path,
        run_name="success",
        cslc_path=Path(sys.executable),
        cslc_version_probe_path=_executable_copy(tmp_path, "probe-success"),
        timeout_seconds=30,
        max_stream_bytes=4096,
        _process_runner=compiler,
    )

    payload, receipt = _receipt(result.receipt_path)
    assert result.receipt_sha256 == hashlib.sha256(payload).hexdigest()
    assert result.outcome == "compile-succeeded-development-only"
    assert result.wrapper_exit_status == 0
    assert [call[0] for call in compiler.calls] == [
        ("cslc-version-probe", "--version"),
        COMPILE.DOCUMENTED_ARGV,
    ]
    assert compiler.calls[0][1] != compiler.calls[1][1]
    assert compiler.calls[1][1] == Path(sys.executable).resolve()
    assert receipt["invocation"]["shell"] is False
    assert receipt["invocation"]["argv"] == list(COMPILE.DOCUMENTED_ARGV)
    assert receipt["invocation"]["limits"]["timeout_seconds"] == 30
    assert receipt["invocation"]["process"]["capture_complete"] is True
    assert receipt["invocation"]["process"]["group_termination_attempted"] is False
    assert receipt["invocation"]["process"]["group_termination_result"] == (
        "not-needed"
    )
    compile_launcher = receipt["compiler"]["compile_launcher"]
    version_probe = receipt["compiler"]["version_probe"]
    assert compile_launcher["resolved_path"] == str(Path(sys.executable).resolve())
    assert version_probe["process"]["exit_status"] == 0
    assert version_probe["host_launcher_argv"] == [
        "cslc-version-probe",
        "--version",
    ]
    assert version_probe["internal_target_path"] == (COMPILE.CSLC_DRIVER_INTERNAL_PATH)
    assert version_probe["target_argv"] == [
        COMPILE.CSLC_DRIVER_INTERNAL_PATH,
        "--version",
    ]
    assert compile_launcher["identity_before"]["available"] is True
    assert (
        compile_launcher["identity_after_probe"]
        == (compile_launcher["identity_before"])
    )
    assert (
        compile_launcher["identity_after_compile"]
        == (compile_launcher["identity_before"])
    )
    assert version_probe["identity_after_probe"] == version_probe["identity_before"]
    assert version_probe["identity_after_compile"] == (version_probe["identity_before"])
    assert (
        base64.b64decode(version_probe["process"]["stdout"]["captured_base64"])
        == COMPILE.EXPECTED_CSLC_VERSION_STDOUT
    )
    assert receipt["compiled_output"]["valid"] is True
    assert [item["path"] for item in receipt["compiled_output"]["files"]] == [
        "artifact.bin",
        "routes/routes.json",
    ]
    assert receipt["source"]["package_manifest_sha256"] == (
        COMPILE.FROZEN_PACKAGE_MANIFEST_SHA256
    )
    assert receipt["source"]["image_sha256"] == COMPILE.FROZEN_IMAGE_SHA256
    assert receipt["source"]["device_program_sha256"] == (
        COMPILE.FROZEN_DEVICE_PROGRAM_SHA256
    )
    assert receipt["trust"] == {
        "classification": "development-only-compiler-untrusted",
        "compiler_trusted": False,
        "execution_eligible": False,
        "independently_audited": False,
        "simulator_launch_authorized": False,
        "wse_launch_authorized": False,
    }


def test_endpoint_variables_are_removed_and_only_hashes_are_receipted(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    values = {
        "CMADDR": "cmaddr-secret-1d70f3aa",
        "CS_IP_ADDR": "cs-ip-secret-cdf07abc",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)

    probe = COMPILE._run_bounded_process(
        (
            "python",
            "-c",
            (
                "import json,os;print(json.dumps({"
                "'CMADDR':os.environ.get('CMADDR'),"
                "'CS_IP_ADDR':os.environ.get('CS_IP_ADDR')}))"
            ),
        ),
        Path(sys.executable),
        tmp_path,
        5,
        4096,
        dict(os.environ),
    )
    assert probe.exit_status == 0
    assert json.loads(probe.stdout) == {"CMADDR": None, "CS_IP_ADDR": None}

    compiler = FakeCompiler(_valid_output)
    result = COMPILE.run_development_compile(
        workspace=tmp_path,
        run_name="endpoint-redaction",
        cslc_path=Path(sys.executable),
        cslc_version_probe_path=_executable_copy(tmp_path, "probe-endpoint-redaction"),
        _process_runner=compiler,
    )
    payload, receipt = _receipt(result.receipt_path)
    assert len(compiler.calls) == 2
    for call in compiler.calls:
        assert "CMADDR" not in call[5]
        assert "CS_IP_ADDR" not in call[5]
    for name, value in values.items():
        assert value.encode("ascii") not in payload
        assert receipt["host"]["endpoint_environment"][name] == {
            "present": True,
            "value_sha256": hashlib.sha256(value.encode("ascii")).hexdigest(),
        }


@pytest.mark.parametrize("stage", ["probe", "compile"])
def test_executable_disappearance_is_retained_as_identity_failure(
    tmp_path: Path,
    stage: str,
) -> None:
    compiler_path = _executable_copy(tmp_path, f"self-delete-{stage}")
    probe_path = _executable_copy(tmp_path, f"probe-self-delete-{stage}")

    def version_action(_cwd: Path, executable: Path) -> None:
        if stage == "probe":
            executable.unlink()

    def compile_action(cwd: Path) -> None:
        _valid_output(cwd)
        if stage == "compile":
            compiler_path.unlink()

    compiler = FakeCompiler(
        compile_action,
        version_action=version_action,
    )
    result = COMPILE.run_development_compile(
        workspace=tmp_path,
        run_name=f"self-delete-run-{stage}",
        cslc_path=compiler_path,
        cslc_version_probe_path=probe_path,
        _process_runner=compiler,
    )
    _, receipt = _receipt(result.receipt_path)

    expected_outcome = (
        "compiler-version-probe-identity-changed"
        if stage == "probe"
        else "compiler-identity-changed"
    )
    assert result.outcome == expected_outcome
    assert result.wrapper_exit_status == 126
    assert result.receipt_path.is_file()
    identity = (
        receipt["compiler"]["version_probe"]["identity_after_probe"]
        if stage == "probe"
        else receipt["compiler"]["compile_launcher"]["identity_after_compile"]
    )
    assert identity["available"] is False
    assert identity["error"] == "absent"
    assert receipt["trust"]["execution_eligible"] is False


def test_compiler_identity_snapshot_canonicalizes_unexpected_observer_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    compiler_path = _executable_copy(tmp_path, "snapshot-error")

    def fail_observation(*args: object, **kwargs: object) -> object:
        raise RuntimeError("attacker-controlled observer failure")

    monkeypatch.setattr(COMPILE, "_hash_regular_file", fail_observation)
    snapshot = COMPILE._compiler_identity_snapshot(compiler_path)

    assert snapshot == {
        "available": False,
        "device": None,
        "error": "observation-error",
        "inode": None,
        "mtime_ns": None,
        "sha256": None,
        "size_bytes": None,
    }


def test_nonzero_compile_receipt_retains_output_but_fails(
    tmp_path: Path,
) -> None:
    compiler = FakeCompiler(_valid_output, compile_exit_status=9)
    result = COMPILE.run_development_compile(
        workspace=tmp_path,
        run_name="failure",
        cslc_path=Path(sys.executable),
        cslc_version_probe_path=_executable_copy(tmp_path, "probe-failure"),
        _process_runner=compiler,
    )
    _, receipt = _receipt(result.receipt_path)

    assert result.outcome == "compile-failed"
    assert result.wrapper_exit_status == 1
    assert receipt["invocation"]["process"]["exit_status"] == 9
    assert receipt["compiled_output"]["exists"] is True
    assert receipt["compiled_output"]["files"]
    assert receipt["trust"]["execution_eligible"] is False


def test_compile_mutation_is_retained_as_integrity_failure(
    tmp_path: Path,
) -> None:
    def mutate_package(cwd: Path) -> None:
        _valid_output(cwd)
        (cwd / "layout.csl").write_bytes(b"mutated during compile\n")

    compiler = FakeCompiler(mutate_package)
    result = COMPILE.run_development_compile(
        workspace=tmp_path,
        run_name="mutation",
        cslc_path=Path(sys.executable),
        cslc_version_probe_path=_executable_copy(tmp_path, "probe-mutation"),
        _process_runner=compiler,
    )
    _, receipt = _receipt(result.receipt_path)

    assert result.outcome == "source-package-mutated-during-compile"
    assert result.wrapper_exit_status == 126
    assert receipt["integrity"]["source_package_unchanged"] is False
    assert receipt["invocation"]["process"]["exit_status"] == 0
    assert receipt["trust"]["execution_eligible"] is False


def test_stale_worktree_source_fails_before_compiler_invocation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stale = dict(COMPILE.FROZEN_SOURCE_SHA256)
    stale["experiments/016_generic_csl_backend/layout.csl"] = "0" * 64
    monkeypatch.setattr(COMPILE, "FROZEN_SOURCE_SHA256", stale)
    invoked = False

    def forbidden(*args: object, **kwargs: object) -> object:
        nonlocal invoked
        invoked = True
        raise AssertionError("compiler must not be invoked")

    with pytest.raises(COMPILE.FrozenSourceError, match="digest differs"):
        COMPILE.run_development_compile(
            workspace=tmp_path,
            run_name="stale",
            cslc_path=Path(sys.executable),
            _process_runner=forbidden,
        )
    assert not invoked
    assert not (tmp_path / "stale").exists()


def test_mutated_emitted_package_fails_before_compiler_invocation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = COMPILE.emit_source_package

    def mutate_emitted(root: Path) -> object:
        emitted = original(root)
        (root / "layout.csl").write_bytes(b"mutated package\n")
        return emitted

    monkeypatch.setattr(COMPILE, "emit_source_package", mutate_emitted)
    invoked = False

    def forbidden(*args: object, **kwargs: object) -> object:
        nonlocal invoked
        invoked = True
        raise AssertionError("compiler must not be invoked")

    with pytest.raises(
        COMPILE.PackageVerificationError,
        match="inventory differs",
    ):
        COMPILE.run_development_compile(
            workspace=tmp_path,
            run_name="bad-package",
            cslc_path=Path(sys.executable),
            _process_runner=forbidden,
        )
    assert not invoked


def test_output_tree_hash_is_creation_order_independent(
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    (first / "nested").mkdir()
    (first / "z.bin").write_bytes(b"z")
    (first / "nested/a.bin").write_bytes(b"a")
    (second / "nested").mkdir()
    (second / "nested/a.bin").write_bytes(b"a")
    (second / "z.bin").write_bytes(b"z")

    first_files, first_digest, first_bytes = COMPILE._inventory_tree(
        first,
        max_entries=10,
        max_total_bytes=100,
    )
    second_files, second_digest, second_bytes = COMPILE._inventory_tree(
        second,
        max_entries=10,
        max_total_bytes=100,
    )
    assert first_files == second_files
    assert first_digest == second_digest
    assert first_bytes == second_bytes == 2


def test_tree_entry_cap_counts_empty_directories_before_processing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "empty-directory-fanout"
    root.mkdir()
    for index in range(25):
        (root / f"d{index:02d}").mkdir()

    def forbidden(*args: object, **kwargs: object) -> object:
        raise AssertionError("entries must not be processed after cap rejection")

    monkeypatch.setattr(COMPILE, "_require_under", forbidden)
    with pytest.raises(COMPILE.TreeInventoryError, match="total-entry"):
        COMPILE._inventory_tree(
            root,
            max_entries=1,
            max_total_bytes=1024,
        )


def test_tree_byte_cap_rejects_lstat_size_before_hash_or_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "oversize"
    root.mkdir()
    (root / "8192.bin").write_bytes(b"x" * 8192)

    def forbidden(*args: object, **kwargs: object) -> object:
        raise AssertionError("oversize file must not be opened or hashed")

    monkeypatch.setattr(COMPILE, "_hash_regular_file", forbidden)
    with pytest.raises(COMPILE.TreeInventoryError, match="byte-count"):
        COMPILE._inventory_tree(
            root,
            max_entries=10,
            max_total_bytes=16,
        )


def test_output_tree_rejects_symlink(tmp_path: Path) -> None:
    root = tmp_path / "tree"
    root.mkdir()
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"outside")
    try:
        (root / "escape.bin").symlink_to(outside)
    except OSError:
        pytest.skip("host cannot create a test symlink")
    with pytest.raises(
        COMPILE.TreeInventoryError,
        match="unsafe file entry in tree",
    ):
        COMPILE._inventory_tree(
            root,
            max_entries=10,
            max_total_bytes=100,
        )


def test_fresh_run_directory_is_mandatory(tmp_path: Path) -> None:
    (tmp_path / "occupied").mkdir()
    with pytest.raises(COMPILE.WorkspaceError, match="must be fresh"):
        COMPILE.run_development_compile(
            workspace=tmp_path,
            run_name="occupied",
            cslc_path=Path(sys.executable),
        )
