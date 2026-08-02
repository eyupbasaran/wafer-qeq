"""Run the exact Experiment016 G1 source-only gate and retain a receipt.

This runner owns the pytest command, environment, temporary root, JUnit path,
and timeout.  It does not contain an SDK, compiler, simulator, or appliance
launch path.  The only child it can start is the pinned host Python running the
fixed source-test selection below.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
from types import ModuleType


RECEIPT_SCHEMA = "waferqeq.exp016.g1-linux-source-gate-receipt.v2"
RECEIPT_PATH_SEMANTICS = (
    "absolute-execution-origin-provenance-with-role-relative-replay-v1"
)
JUNIT_SUITE_NAME = "exp016-g1-source-v4"
PYTEST_TIMEOUT_SECONDS = 900
TERMINATION_GRACE_SECONDS = 10
MAX_JUNIT_BYTES = 16 * 1024 * 1024
MAX_STDOUT_BYTES = 16 * 1024 * 1024
MAX_STDERR_BYTES = 16 * 1024 * 1024
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
SOURCE_MANIFEST_PATH = "provenance/g1/exp016-g1-source-manifest-v4.jsonl"
SOURCE_MANIFEST_TOOL = "build_exp016_g1_source_manifest.py"

RUNNER_SOURCE_PATH = "tools/run_exp016_g1_source_gate.py"
CONTRACT_SOURCE_PATH = "provenance/g1/exp016-g1-linux-source-gate-v6.json"
TEST_FILES = (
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

DESELECTED_NODES = (
    "tests/test_experiment016_observation_supervisor.py::"
    "test_supervisor_is_explicitly_unrunnable_on_non_posix",
    "tests/test_experiment016_runtime_production.py::"
    "test_supervisor_is_explicitly_posix_only",
)

AUTHORIZATION = {
    "compiler_observation": False,
    "compile_promotion": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "wse_launch": False,
    "performance_claim": False,
}

FIXED_ENVIRONMENT = {
    "LANG": "C.UTF-8",
    "LC_ALL": "C.UTF-8",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONHASHSEED": "0",
    "PYTHONIOENCODING": "utf-8",
    "PYTHONNOUSERSITE": "1",
    "PYTHONUTF8": "1",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    "TZ": "UTC",
    "VECLIB_MAXIMUM_THREADS": "1",
}


class RunnerError(RuntimeError):
    """The source-only runner could not establish its execution boundary."""


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    )


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _error_record(stage: str, error: BaseException) -> dict[str, str]:
    return {
        "stage": stage,
        "type": type(error).__name__,
        "message": str(error),
    }


def _file_snapshot(info: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        stat.S_IFMT(info.st_mode),
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _read_bounded_regular_file(
    path: Path,
    *,
    label: str,
    max_bytes: int,
    allow_empty: bool = False,
) -> bytes:
    try:
        before = path.lstat()
    except OSError as error:
        raise RunnerError(f"{label} cannot be stated") from error
    if not stat.S_ISREG(before.st_mode):
        raise RunnerError(f"{label} must be a regular file")
    if (
        before.st_size < 0
        or (before.st_size == 0 and not allow_empty)
        or before.st_size > max_bytes
    ):
        raise RunnerError(f"{label} size is outside the accepted envelope")

    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptor: int | None = None
    try:
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            raise RunnerError(f"{label} opened object is not a regular file")
        if _file_snapshot(before) != _file_snapshot(opened):
            raise RunnerError(f"{label} identity changed before opening")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(1024 * 1024, max_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > max_bytes:
                raise RunnerError(f"{label} size is outside the accepted envelope")
        after_read = os.fstat(descriptor)
    except RunnerError:
        raise
    except OSError as error:
        raise RunnerError(f"{label} cannot be opened or read") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)

    try:
        after_path = path.lstat()
    except OSError as error:
        raise RunnerError(f"{label} disappeared after reading") from error
    snapshot = _file_snapshot(opened)
    if snapshot != _file_snapshot(after_read) or snapshot != _file_snapshot(after_path):
        raise RunnerError(f"{label} identity or metadata changed while reading")
    payload = b"".join(chunks)
    if len(payload) != opened.st_size:
        raise RunnerError(f"{label} size changed while reading")
    return payload


def _file_evidence(path: Path) -> dict[str, object]:
    try:
        info = path.lstat()
    except OSError as error:
        return {
            "exists": False,
            "path": str(path),
            "error": f"{type(error).__name__}: {error}",
        }
    if not stat.S_ISREG(info.st_mode):
        return {
            "exists": True,
            "path": str(path),
            "regular_file": False,
            "size_bytes": info.st_size,
        }
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
    except OSError as error:
        return {
            "exists": True,
            "path": str(path),
            "regular_file": True,
            "size_bytes": info.st_size,
            "error": f"{type(error).__name__}: {error}",
        }
    return {
        "exists": True,
        "path": str(path),
        "regular_file": True,
        "size_bytes": info.st_size,
        "sha256": digest.hexdigest(),
    }


def _fsync_parent(path: Path) -> None:
    if os.name != "posix":
        return
    descriptor: int | None = None
    try:
        descriptor = os.open(path, os.O_RDONLY)
        os.fsync(descriptor)
    finally:
        if descriptor is not None:
            os.close(descriptor)


def _atomic_write_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise RunnerError("evidence output path must be fresh")
    descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as error:
            raise RunnerError("evidence output path must be fresh") from error
        except OSError as error:
            raise RunnerError(
                "evidence output cannot be atomically published"
            ) from error
        _fsync_parent(path.parent)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


def _atomic_write_json(path: Path, value: Mapping[str, object]) -> None:
    _atomic_write_bytes(path, _canonical_json_bytes(value) + b"\n")


def _junit_sibling(receipt_path: Path) -> Path:
    suffix = ".receipt.json"
    if receipt_path.name.endswith(suffix):
        stem = receipt_path.name[: -len(suffix)]
        return receipt_path.with_name(f"{stem}.junit.xml")
    return receipt_path.with_suffix(".junit.xml")


def _process_stream_sibling(receipt_path: Path, stream: str) -> Path:
    if stream not in {"stdout", "stderr"}:
        raise RunnerError("unknown pytest process stream")
    suffix = ".receipt.json"
    if receipt_path.name.endswith(suffix):
        stem = receipt_path.name[: -len(suffix)]
        return receipt_path.with_name(f"{stem}.{stream}.txt")
    return receipt_path.with_suffix(f".{stream}.txt")


def _publish_regular_file(
    source: Path,
    destination: Path,
    *,
    label: str,
    max_bytes: int,
    allow_empty: bool,
) -> dict[str, object]:
    payload = _read_bounded_regular_file(
        source,
        label=label,
        max_bytes=max_bytes,
        allow_empty=allow_empty,
    )
    _atomic_write_bytes(destination, payload)
    return {
        "exists": True,
        "path": str(destination),
        "regular_file": True,
        "size_bytes": len(payload),
        "sha256": _sha256_bytes(payload),
    }


def _publish_junit(source: Path, destination: Path) -> dict[str, object]:
    return _publish_regular_file(
        source,
        destination,
        label="pytest JUnit",
        max_bytes=MAX_JUNIT_BYTES,
        allow_empty=False,
    )


def _publish_process_stream(
    source: Path,
    destination: Path,
    *,
    stream: str,
) -> dict[str, object]:
    limits = {
        "stdout": MAX_STDOUT_BYTES,
        "stderr": MAX_STDERR_BYTES,
    }
    try:
        max_bytes = limits[stream]
    except KeyError as error:
        raise RunnerError("unknown pytest process stream") from error
    return _publish_regular_file(
        source,
        destination,
        label=f"pytest {stream}",
        max_bytes=max_bytes,
        allow_empty=True,
    )


def _require_fresh_output(path: Path, *, label: str) -> None:
    if path.exists() or path.is_symlink():
        raise RunnerError(f"pre-existing {label} output is forbidden")


def _require_linux() -> None:
    if not sys.platform.startswith("linux") or os.name != "posix":
        raise RunnerError("the G1 source gate requires Linux/POSIX")


def _active_venv_python() -> Path:
    values = (
        sys.executable,
        sys.prefix,
        sys.base_prefix,
        sys.exec_prefix,
        sys.base_exec_prefix,
    )
    if any(type(value) is not str or value == "" for value in values):
        raise RunnerError("Python environment identity is absent")
    executable = Path(sys.executable)
    prefix = Path(sys.prefix)
    if (
        not executable.is_absolute()
        or str(executable) != sys.executable
        or executable != Path(os.path.abspath(sys.executable))
        or not prefix.is_absolute()
        or str(prefix) != sys.prefix
        or prefix != Path(os.path.abspath(sys.prefix))
    ):
        raise RunnerError("Python environment paths are not canonical absolute paths")
    if (
        sys.prefix == sys.base_prefix
        or sys.exec_prefix != sys.prefix
        or sys.base_exec_prefix != sys.base_prefix
    ):
        raise RunnerError("the G1 source gate requires an active virtual environment")
    if executable != prefix / "bin" / "python":
        raise RunnerError("the active virtual-environment Python path differs")
    return executable


def _validate_workspace(workspace: Path) -> Path:
    try:
        resolved = workspace.resolve(strict=True)
    except OSError as error:
        raise RunnerError("workspace cannot be resolved") from error
    if not resolved.is_dir():
        raise RunnerError("workspace must be a directory")
    required = TEST_FILES
    for relative in required:
        candidate = resolved / relative
        try:
            info = candidate.lstat()
        except OSError as error:
            raise RunnerError(f"required source path is absent: {relative}") from error
        if not stat.S_ISREG(info.st_mode):
            raise RunnerError(f"required source path is not regular: {relative}")
        try:
            candidate.resolve(strict=True).relative_to(resolved)
        except (OSError, ValueError) as error:
            raise RunnerError(
                f"required source path escapes the workspace: {relative}"
            ) from error
    source = resolved / "src"
    try:
        source_info = source.lstat()
    except OSError as error:
        raise RunnerError("workspace src directory is absent") from error
    if not stat.S_ISDIR(source_info.st_mode):
        raise RunnerError("workspace src must be a real directory")
    try:
        source.resolve(strict=True).relative_to(resolved)
    except (OSError, ValueError) as error:
        raise RunnerError("workspace src directory escapes the workspace") from error
    return resolved


def _validate_source_residency(
    *,
    workspace: Path,
    contract_path: Path,
) -> None:
    expected_runner = workspace / RUNNER_SOURCE_PATH
    expected_contract = workspace / CONTRACT_SOURCE_PATH
    try:
        executing_runner = Path(__file__).resolve(strict=True)
    except OSError as error:
        raise RunnerError("executing runner source cannot be resolved") from error
    if executing_runner != expected_runner:
        raise RunnerError("executing runner is not the exact workspace-resident source")
    if contract_path != expected_contract:
        raise RunnerError("contract is not the exact workspace-resident v6 source")

    for path, label in (
        (expected_runner, "workspace runner source"),
        (expected_contract, "workspace contract source"),
    ):
        try:
            info = path.lstat()
            resolved = path.resolve(strict=True)
        except OSError as error:
            raise RunnerError(f"{label} cannot be resolved") from error
        if not stat.S_ISREG(info.st_mode):
            raise RunnerError(f"{label} must be a regular file")
        if resolved != path:
            raise RunnerError(f"{label} must not traverse a symlink")


def _build_child_environment(
    workspace: Path,
    temporary_root: Path,
) -> dict[str, str]:
    home = temporary_root / "home"
    pytest_tmp = temporary_root / "tmp"
    cache = temporary_root / "xdg-cache"

    for directory in (home, pytest_tmp, cache):
        directory.mkdir(mode=0o700)
    python_directory = _active_venv_python().parent
    environment = dict(FIXED_ENVIRONMENT)
    environment.update(
        {
            "HOME": str(home),
            "PATH": (
                f"{python_directory}:/usr/local/sbin:/usr/local/bin:"
                "/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": str(workspace / "src"),
            "TMPDIR": str(pytest_tmp),
            "XDG_CACHE_HOME": str(cache),
        }
    )
    return environment


def _pytest_argv(
    *,
    workspace: Path,
    junit_path: Path,
    basetemp: Path,
) -> tuple[str, ...]:
    python_executable = _active_venv_python()
    options = (
        str(python_executable),
        "-B",
        "-m",
        "pytest",
        "-c",
        "/dev/null",
        f"--rootdir={workspace}",
        f"--confcutdir={workspace}",
        "-q",
        "--noconftest",
        "--strict-config",
        "--strict-markers",
        "-p",
        "no:cacheprovider",
        "-m",
        "not artifact_required",
        "-W",
        "error",
        "--color=no",
        "-o",
        "junit_family=xunit2",
        "-o",
        "markers=artifact_required: requires an external artifact",
        "-o",
        f"junit_suite_name={JUNIT_SUITE_NAME}",
        "-o",
        "junit_logging=no",
        f"--basetemp={basetemp}",
        *(f"--deselect={node}" for node in DESELECTED_NODES),
        f"--junitxml={junit_path}",
        *TEST_FILES,
    )
    if options[:4] != (
        str(python_executable),
        "-B",
        "-m",
        "pytest",
    ):
        raise RunnerError("internal pytest command invariant failed")
    return options


def _render_contract_template(
    value: object,
    *,
    workspace: Path,
    temporary_root: Path,
) -> str:
    if not isinstance(value, str):
        raise RunnerError("contract template value must be a string")
    python_executable = _active_venv_python()
    replacements = (
        ("{temporary_root}/", f"{temporary_root}{os.sep}"),
        ("{workspace}/", f"{workspace}{os.sep}"),
        ("{python_directory}/", f"{python_executable.parent}{os.sep}"),
        ("{python_executable}", str(python_executable)),
        ("{python_directory}", str(python_executable.parent)),
        ("{temporary_root}", str(temporary_root)),
        ("{workspace}", str(workspace)),
    )
    rendered = value
    for placeholder, replacement in replacements:
        rendered = rendered.replace(placeholder, replacement)
    if "{" in rendered or "}" in rendered:
        raise RunnerError("contract template contains an unknown placeholder")
    return rendered


def _validate_contract_execution(
    *,
    record: Mapping[str, object],
    workspace: Path,
    temporary_root: Path,
    argv: tuple[str, ...],
    environment: Mapping[str, str],
) -> None:
    if (
        record.get("gate_id") != "EXP016-G1-SOURCE"
        or record.get("state") != "frozen-source-only"
    ):
        raise RunnerError("contract gate identity differs from the runner")

    selection = record.get("selection")
    if not isinstance(selection, Mapping):
        raise RunnerError("contract selection is absent")
    expected_selection = {
        "test_files": list(TEST_FILES),
        "deselected_nodes": list(DESELECTED_NODES),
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
        "junit_suite_name": JUNIT_SUITE_NAME,
    }
    if dict(selection) != expected_selection:
        raise RunnerError("contract selection differs from the runner")

    command = record.get("command")
    if not isinstance(command, Mapping):
        raise RunnerError("contract command is absent")
    normalized_argv = command.get("normalized_argv")
    if not isinstance(normalized_argv, list):
        raise RunnerError("contract normalized argv is absent")
    expected_argv = tuple(
        _render_contract_template(
            item,
            workspace=workspace,
            temporary_root=temporary_root,
        )
        for item in normalized_argv
    )
    if (
        argv != expected_argv
        or _render_contract_template(
            command.get("cwd"),
            workspace=workspace,
            temporary_root=temporary_root,
        )
        != str(workspace)
        or command.get("shell") is not False
    ):
        raise RunnerError("contract command differs from the runner")

    environment_record = record.get("environment")
    if not isinstance(environment_record, Mapping):
        raise RunnerError("contract environment is absent")
    static_values = environment_record.get("static_values")
    dynamic_values = environment_record.get("dynamic_values")
    if not isinstance(static_values, Mapping) or not isinstance(
        dynamic_values, Mapping
    ):
        raise RunnerError("contract environment values are absent")
    expected_environment: dict[str, str] = {}
    for key, value in static_values.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise RunnerError("contract static environment is malformed")
        expected_environment[key] = value
    for key, value in dynamic_values.items():
        if not isinstance(key, str):
            raise RunnerError("contract dynamic environment is malformed")
        expected_environment[key] = _render_contract_template(
            value,
            workspace=workspace,
            temporary_root=temporary_root,
        )
    if (
        dict(static_values) != FIXED_ENVIRONMENT
        or dict(environment) != expected_environment
        or environment_record.get("constructed_without_inheritance") is not True
        or environment_record.get("expected_key_count") != len(expected_environment)
    ):
        raise RunnerError("contract environment differs from the runner")

    limits = record.get("limits")
    if not isinstance(limits, Mapping) or any(
        limits.get(key) != expected
        for key, expected in {
            "max_junit_bytes": MAX_JUNIT_BYTES,
            "max_stdout_bytes": MAX_STDOUT_BYTES,
            "max_stderr_bytes": MAX_STDERR_BYTES,
            "max_manifest_bytes": MAX_MANIFEST_BYTES,
            "pytest_timeout_seconds": PYTEST_TIMEOUT_SECONDS,
            "termination_grace_seconds": TERMINATION_GRACE_SECONDS,
        }.items()
    ):
        raise RunnerError("contract limits differ from the runner")
    if record.get("authorization") != AUTHORIZATION:
        raise RunnerError("contract authorization differs from the runner")


def _terminate_process_group(process: subprocess.Popen[bytes]) -> str | None:
    group_error: OSError | None = None
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except OSError as error:
        group_error = error
        try:
            process.kill()
        except OSError as kill_error:
            return (
                f"process-group kill failed ({group_error}); "
                f"direct kill failed ({kill_error})"
            )
    return None if group_error is None else f"process-group kill failed: {group_error}"


def _execute_pytest(
    argv: tuple[str, ...],
    *,
    workspace: Path,
    environment: Mapping[str, str],
    temporary_root: Path,
) -> dict[str, object]:
    stdout_path = temporary_root / "pytest.stdout"
    stderr_path = temporary_root / "pytest.stderr"
    started_at = _utc_now()
    process: subprocess.Popen[bytes] | None = None
    timed_out = False
    cleanup_error: str | None = None
    execution_error: BaseException | None = None
    with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
        try:
            process = subprocess.Popen(
                argv,
                cwd=workspace,
                env=dict(environment),
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=stderr,
                shell=False,
                close_fds=True,
                start_new_session=True,
            )
        except OSError as error:
            execution_error = error
        if process is not None:
            try:
                process.communicate(timeout=PYTEST_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                timed_out = True
                cleanup_error = _terminate_process_group(process)
                try:
                    process.communicate(timeout=TERMINATION_GRACE_SECONDS)
                except (OSError, subprocess.SubprocessError) as error:
                    execution_error = error
                    retry_cleanup = _terminate_process_group(process)
                    if retry_cleanup is not None:
                        cleanup_error = (
                            retry_cleanup
                            if cleanup_error is None
                            else f"{cleanup_error}; {retry_cleanup}"
                        )
                    try:
                        process.wait(timeout=TERMINATION_GRACE_SECONDS)
                    except (OSError, subprocess.SubprocessError) as wait_error:
                        cleanup_error = (
                            str(wait_error)
                            if cleanup_error is None
                            else f"{cleanup_error}; {wait_error}"
                        )
            except (OSError, subprocess.SubprocessError) as error:
                execution_error = error
                cleanup_error = _terminate_process_group(process)
                try:
                    process.wait(timeout=TERMINATION_GRACE_SECONDS)
                except (OSError, subprocess.SubprocessError) as wait_error:
                    if cleanup_error is None:
                        cleanup_error = str(wait_error)

    returncode = None if process is None else process.returncode
    signal_number = -returncode if type(returncode) is int and returncode < 0 else None
    result: dict[str, object] = {
        "launched": process is not None,
        "pid": None if process is None else process.pid,
        "returncode": returncode,
        "timed_out": timed_out,
        "signal": signal_number,
        "timeout_seconds": PYTEST_TIMEOUT_SECONDS,
        "started_at_utc": started_at,
        "finished_at_utc": _utc_now(),
        "stdout": _file_evidence(stdout_path),
        "stderr": _file_evidence(stderr_path),
        "cleanup_error": cleanup_error,
    }
    if execution_error is not None:
        result["execution_error"] = {
            "type": type(execution_error).__name__,
            "message": str(execution_error),
        }
    return result


def _load_verifier_module() -> ModuleType:
    verifier_path = Path(__file__).resolve().with_name("verify_exp016_g1_junit.py")
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_g1_junit_verifier",
        verifier_path,
    )
    if spec is None or spec.loader is None:
        raise RunnerError("JUnit verifier cannot be imported")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_source_manifest_module() -> ModuleType:
    module_path = Path(__file__).resolve().with_name(SOURCE_MANIFEST_TOOL)
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_g1_source_manifest",
        module_path,
    )
    if spec is None or spec.loader is None:
        raise RunnerError("source-manifest verifier cannot be imported")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _validate_source_inventory(
    *,
    workspace: Path,
    record: Mapping[str, object],
) -> dict[str, object]:
    binding = record.get("source_manifest")
    if not isinstance(binding, Mapping):
        raise RunnerError("contract source-manifest binding is absent")
    if binding.get("path") != SOURCE_MANIFEST_PATH:
        raise RunnerError("contract source-manifest path differs")
    manifest_path = workspace / SOURCE_MANIFEST_PATH
    try:
        manifest_path.resolve(strict=True).relative_to(workspace)
    except (OSError, ValueError) as error:
        raise RunnerError("source manifest escapes the workspace") from error
    payload = _read_bounded_regular_file(
        manifest_path,
        label="source manifest",
        max_bytes=MAX_MANIFEST_BYTES,
    )
    expected_size = binding.get("size_bytes")
    expected_sha256 = binding.get("raw_sha256")
    if (
        type(expected_size) is not int
        or expected_size != len(payload)
        or not isinstance(expected_sha256, str)
        or expected_sha256 != _sha256_bytes(payload)
    ):
        raise RunnerError("source manifest raw binding differs")
    verifier = _load_source_manifest_module()
    verification = verifier.verify_workspace(workspace, payload)
    if not isinstance(verification, Mapping):
        raise RunnerError("source-manifest verifier returned a non-mapping")
    expected = {
        "entry_count": binding.get("entry_count"),
        "records_sha256": binding.get("records_sha256"),
        "raw_sha256": expected_sha256,
        "size_bytes": expected_size,
    }
    if dict(verification) != expected:
        raise RunnerError("source manifest semantic binding differs")
    return {
        "manifest_path": str(manifest_path),
        "manifest_size_bytes": expected_size,
        "manifest_sha256": expected_sha256,
        "entry_count": binding.get("entry_count"),
        "records_sha256": binding.get("records_sha256"),
        "workspace_inventory_equal": True,
    }


def _contract_record(contract: Mapping[str, object]) -> Mapping[str, object]:
    record = contract.get("record")
    if record is None:
        return contract
    if not isinstance(record, Mapping):
        raise RunnerError("contract record must be a mapping")
    return record


def _load_contract_context(
    contract_path: Path,
) -> tuple[ModuleType, Mapping[str, object], Mapping[str, object]]:
    """Load the current or future envelope behind one adaptable boundary."""

    verifier = _load_verifier_module()
    contract = verifier.load_contract(contract_path)
    if not isinstance(contract, Mapping):
        raise RunnerError("verifier returned a non-mapping contract")
    return verifier, contract, _contract_record(contract)


def _contract_metadata(
    contract: Mapping[str, object],
    record: Mapping[str, object],
) -> dict[str, object]:
    return {
        "schema": contract.get("schema"),
        "version": contract.get("version"),
        "record_schema": record.get("schema"),
        "record_version": record.get("version"),
    }


def _base_receipt(
    *,
    contract_path: Path,
    workspace: Path,
    receipt_path: Path,
) -> dict[str, object]:
    runner_path = Path(__file__).resolve()
    return {
        "schema": RECEIPT_SCHEMA,
        "version": 2,
        "path_semantics": RECEIPT_PATH_SEMANTICS,
        "status": "fail",
        "outcome": "runner-not-started",
        "started_at_utc": _utc_now(),
        "finished_at_utc": None,
        "source_only": True,
        "authorization": dict(AUTHORIZATION),
        "workspace": str(workspace),
        "contract": {
            "path": str(contract_path),
            "file": _file_evidence(contract_path),
        },
        "runner": _file_evidence(runner_path),
        "receipt_path": str(receipt_path),
        "junit": {
            "exists": False,
            "path": str(_junit_sibling(receipt_path)),
        },
        "selection": {
            "test_files": list(TEST_FILES),
            "deselected_nodes": list(DESELECTED_NODES),
            "marker_expression": "not artifact_required",
            "expected_failures": 0,
            "expected_errors": 0,
            "expected_skips": 0,
        },
        "command": None,
        "environment": None,
        "process": {
            "launched": False,
            "returncode": None,
            "timed_out": False,
            "signal": None,
            "stdout": {
                "exists": False,
                "path": str(_process_stream_sibling(receipt_path, "stdout")),
            },
            "stderr": {
                "exists": False,
                "path": str(_process_stream_sibling(receipt_path, "stderr")),
            },
        },
        "verifier": {
            "invoked": False,
            "passed": False,
            "result": None,
        },
        "source_inventory": {
            "pre": None,
            "post": None,
            "pre_post_equal": False,
        },
        "temporary_root": {
            "created": False,
            "path": None,
            "cleanup_succeeded": None,
        },
        "errors": [],
    }


def run_gate(
    *,
    contract_path: str | Path,
    workspace: str | Path,
    receipt_path: str | Path,
) -> dict[str, object]:
    contract_path = Path(contract_path).resolve(strict=False)
    workspace_path = Path(workspace).resolve(strict=False)
    receipt_path = Path(receipt_path).resolve(strict=False)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    _require_fresh_output(receipt_path, label="receipt")
    receipt = _base_receipt(
        contract_path=contract_path,
        workspace=workspace_path,
        receipt_path=receipt_path,
    )
    errors = receipt["errors"]
    assert isinstance(errors, list)
    junit_output = _junit_sibling(receipt_path)
    stdout_output = _process_stream_sibling(receipt_path, "stdout")
    stderr_output = _process_stream_sibling(receipt_path, "stderr")

    temporary_root: Path | None = None
    outcome = "runner-preflight-failed"
    post_inventory_failed = False
    try:
        junit_receipt = receipt["junit"]
        assert isinstance(junit_receipt, dict)
        junit_receipt["preexisting_removed"] = False
        _require_fresh_output(junit_output, label="JUnit")
        _require_fresh_output(stdout_output, label="stdout")
        _require_fresh_output(stderr_output, label="stderr")
        _require_linux()
        _active_venv_python()
        workspace_path = _validate_workspace(workspace_path)
        receipt["workspace"] = str(workspace_path)

        _validate_source_residency(
            workspace=workspace_path,
            contract_path=contract_path,
        )
        verifier, contract, record = _load_contract_context(contract_path)
        contract_receipt = receipt["contract"]
        assert isinstance(contract_receipt, dict)
        contract_receipt.update(_contract_metadata(contract, record))
        source_inventory_receipt = receipt["source_inventory"]
        assert isinstance(source_inventory_receipt, dict)
        source_inventory_receipt["pre"] = _validate_source_inventory(
            workspace=workspace_path,
            record=record,
        )

        temporary_root = Path(
            tempfile.mkdtemp(
                prefix="exp016-g1-source-",
                dir=receipt_path.parent,
            )
        )
        temporary_receipt = receipt["temporary_root"]
        assert isinstance(temporary_receipt, dict)
        temporary_receipt.update(
            {
                "created": True,
                "path": str(temporary_root),
            }
        )
        junit_private = temporary_root / "pytest.junit.xml"
        basetemp = temporary_root / "pytest-basetemp"
        environment = _build_child_environment(workspace_path, temporary_root)
        argv = _pytest_argv(
            workspace=workspace_path,
            junit_path=junit_private,
            basetemp=basetemp,
        )
        _validate_contract_execution(
            record=record,
            workspace=workspace_path,
            temporary_root=temporary_root,
            argv=argv,
            environment=environment,
        )
        receipt["command"] = {
            "argv": list(argv),
            "cwd": str(workspace_path),
            "shell": False,
            "timeout_seconds": PYTEST_TIMEOUT_SECONDS,
        }
        receipt["environment"] = {
            "values": dict(environment),
            "canonical_sha256": _sha256_bytes(_canonical_json_bytes(environment)),
            "constructed_without_inheritance": True,
        }

        process = _execute_pytest(
            argv,
            workspace=workspace_path,
            environment=environment,
            temporary_root=temporary_root,
        )
        receipt["process"] = process

        process_publication_failed = False
        for stream, source, destination in (
            ("stdout", temporary_root / "pytest.stdout", stdout_output),
            ("stderr", temporary_root / "pytest.stderr", stderr_output),
        ):
            try:
                process[stream] = _publish_process_stream(
                    source,
                    destination,
                    stream=stream,
                )
            except Exception as error:
                process_publication_failed = True
                process[stream] = _file_evidence(destination)
                errors.append(_error_record(f"pytest-{stream}-publication", error))

        junit_publication_failed = False
        if junit_private.exists() or junit_private.is_symlink():
            try:
                receipt["junit"] = _publish_junit(junit_private, junit_output)
            except Exception as error:
                junit_publication_failed = True
                errors.append(_error_record("junit-publication", error))

        returncode = process.get("returncode")
        verifier_receipt = receipt["verifier"]
        assert isinstance(verifier_receipt, dict)
        if type(returncode) is int:
            verifier_receipt["invoked"] = True
            try:
                verification = verifier.verify_junit(
                    junit_output,
                    contract,
                    pytest_exit_code=returncode,
                )
                if not isinstance(verification, Mapping):
                    raise RunnerError("verifier returned a non-mapping result")
                published = receipt["junit"]
                assert isinstance(published, dict)
                verified_junit_sha256 = verification.get("junit_sha256")
                if (
                    verified_junit_sha256 is not None
                    and verified_junit_sha256 != published.get("sha256")
                ):
                    raise RunnerError(
                        "verified and published JUnit SHA-256 values differ"
                    )
                verifier_receipt["passed"] = True
                verifier_receipt["result"] = dict(verification)
            except Exception as error:
                verifier_receipt["error"] = _error_record(
                    "junit-verification",
                    error,
                )
                errors.append(verifier_receipt["error"])

        try:
            post_inventory = _validate_source_inventory(
                workspace=workspace_path,
                record=record,
            )
            source_inventory_receipt = receipt["source_inventory"]
            assert isinstance(source_inventory_receipt, dict)
            source_inventory_receipt["post"] = post_inventory
            pre_inventory = source_inventory_receipt["pre"]
            source_inventory_receipt["pre_post_equal"] = pre_inventory == post_inventory
            if not source_inventory_receipt["pre_post_equal"]:
                raise RunnerError("pre/post source inventories differ")
        except Exception as error:
            post_inventory_failed = True
            errors.append(_error_record("post-source-inventory", error))

        if not process.get("launched"):
            outcome = "pytest-launch-failed"
        elif process.get("timed_out"):
            outcome = "pytest-timeout"
        elif process.get("signal") is not None:
            outcome = "pytest-signal"
        elif type(returncode) is not int:
            outcome = "pytest-returncode-unavailable"
        elif returncode != 0:
            outcome = "pytest-nonzero"
        elif process.get("execution_error") is not None:
            outcome = "pytest-execution-failed"
        elif process.get("cleanup_error") is not None:
            outcome = "pytest-process-cleanup-failed"
        elif process_publication_failed:
            outcome = "process-evidence-publication-failed"
        elif junit_publication_failed:
            outcome = "junit-publication-failed"
        elif not verifier_receipt["passed"]:
            outcome = "junit-verifier-rejected"
        elif post_inventory_failed:
            outcome = "post-source-inventory-rejected"
        else:
            outcome = "source-gate-passed"
            receipt["status"] = "pass"
    except Exception as error:
        errors.append(_error_record("runner-preflight-or-execution", error))
    finally:
        cleanup_succeeded: bool | None = None
        if temporary_root is not None:
            process_record = receipt.get("process")
            process_cleanup_unproven = (
                isinstance(process_record, Mapping)
                and process_record.get("cleanup_error") is not None
            )
            if process_cleanup_unproven:
                cleanup_succeeded = False
                errors.append(
                    _error_record(
                        "temporary-root-cleanup",
                        RunnerError(
                            "temporary root retained because process cleanup "
                            "was not proven"
                        ),
                    )
                )
            else:
                try:
                    shutil.rmtree(temporary_root)
                    cleanup_succeeded = True
                except OSError as error:
                    cleanup_succeeded = False
                    errors.append(_error_record("temporary-root-cleanup", error))
        temporary_receipt = receipt["temporary_root"]
        assert isinstance(temporary_receipt, dict)
        temporary_receipt["cleanup_succeeded"] = cleanup_succeeded
        if cleanup_succeeded is False:
            receipt["status"] = "fail"
            outcome = "temporary-root-cleanup-failed"

    receipt["outcome"] = outcome
    receipt["finished_at_utc"] = _utc_now()
    _atomic_write_json(receipt_path, receipt)
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the exact Experiment016 G1 source-only gate."
    )
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        receipt = run_gate(
            contract_path=args.contract,
            workspace=args.workspace,
            receipt_path=args.receipt,
        )
    except (RunnerError, OSError, ValueError) as error:
        message = " ".join(str(error).split())[:256]
        print(f"G1 source gate rejected: {message}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "outcome": receipt["outcome"],
                "receipt": str(args.receipt.resolve(strict=False)),
                "status": receipt["status"],
            },
            sort_keys=True,
        )
    )
    return 0 if receipt["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
