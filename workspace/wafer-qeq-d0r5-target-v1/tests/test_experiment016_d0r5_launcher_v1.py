"""Static and mocked checks for the non-shell one-shot D0R5 v1 launcher."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
LAUNCHER_PATH = REPOSITORY_ROOT / "tools/launch_exp016_d0r5_target_run001_v1.py"
SPEC = importlib.util.spec_from_file_location("exp016_d0r5_launcher_v1", LAUNCHER_PATH)
assert SPEC is not None and SPEC.loader is not None
LAUNCHER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LAUNCHER)

EXPECTED_ENVIRONMENT = {
    "HOME": "/home/ubuntu",
    "USER": "ubuntu",
    "LOGNAME": "ubuntu",
    "PATH": "/usr/bin:/bin",
    "LANG": "C",
    "LC_ALL": "C",
    "TZ": "UTC",
}
EXPECTED_ARGV = (
    "/usr/bin/python3",
    "-I",
    "-B",
    (
        "/home/ubuntu/wafer-qeq-d0r5-target-source-v1/"
        "tools/run_exp016_d0r5_target_compile_v1.py"
    ),
    "--run-name",
    "run-001",
)


def _text() -> str:
    payload = LAUNCHER_PATH.read_bytes()
    assert not payload.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in payload
    text = payload.decode("ascii")
    assert text.endswith("\n")
    return text


def test_launcher_is_isolated_absolute_python_and_lf_only() -> None:
    text = _text()
    assert text.splitlines()[0] == "#!/usr/bin/python3 -IB"
    assert LAUNCHER.PYTHON_EXECUTABLE == "/usr/bin/python3"
    assert LAUNCHER.PYTHON_RESOLVED_PATH == "/usr/bin/python3.12"
    assert "subprocess" not in text
    assert "/bin/bash" not in text
    assert "shell=True" not in text


def test_launcher_freezes_exact_runner_argv_and_seven_key_environment() -> None:
    assert LAUNCHER.RUNNER_ARGV == EXPECTED_ARGV
    assert dict(LAUNCHER.RUNNER_ENVIRONMENT) == EXPECTED_ENVIRONMENT
    assert len(LAUNCHER.RUNNER_ENVIRONMENT) == 7
    for forbidden in (
        "BASH_ENV",
        "ENV",
        "SHELLOPTS",
        "BASHOPTS",
        "LD_PRELOAD",
        "LD_LIBRARY_PATH",
        "PYTHONPATH",
        "GIT_DIR",
        "CMADDR",
        "CS_IP_ADDR",
    ):
        assert forbidden not in LAUNCHER.RUNNER_ENVIRONMENT


def test_launcher_rejects_arguments_before_handoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called = False

    def forbidden_execve(*_args: object) -> None:
        nonlocal called
        called = True

    monkeypatch.setattr(LAUNCHER.os, "execve", forbidden_execve)
    assert LAUNCHER.main(["unexpected"]) == 64
    assert called is False


@pytest.mark.parametrize("prior_umask", [0o000, 0o002, 0o022, 0o077])
def test_launcher_execves_exact_runner_once_with_no_inherited_environment(
    monkeypatch: pytest.MonkeyPatch,
    prior_umask: int,
) -> None:
    observed: dict[str, object] = {}
    events: list[str] = []

    def fake_umask(mask: int) -> int:
        events.append("umask")
        observed["umask"] = mask
        return prior_umask

    def fake_chdir(path: str) -> None:
        events.append("chdir")
        observed["cwd"] = path

    def fake_execve(path: str, argv: tuple[str, ...], env: dict[str, str]) -> None:
        events.append("execve")
        observed["path"] = path
        observed["argv"] = argv
        observed["env"] = env
        raise OSError("synthetic nonlaunching exec boundary")

    monkeypatch.setattr(LAUNCHER.sys, "executable", "/usr/bin/python3")
    monkeypatch.setattr(LAUNCHER, "_python_flags_are_exact", lambda: True)
    monkeypatch.setattr(
        LAUNCHER.os.path,
        "realpath",
        lambda _path: "/usr/bin/python3.12",
    )
    monkeypatch.setattr(LAUNCHER.os, "umask", fake_umask)
    monkeypatch.setattr(LAUNCHER.os, "chdir", fake_chdir)
    monkeypatch.setattr(LAUNCHER.os, "execve", fake_execve)
    monkeypatch.setenv("BASH_ENV", "/tmp/hostile")
    monkeypatch.setenv("GIT_DIR", "/tmp/hostile.git")
    monkeypatch.setenv("CMADDR", "forbidden")

    assert LAUNCHER.main([]) == 71
    assert observed == {
        "umask": 0o077,
        "cwd": "/home/ubuntu/wafer-qeq-d0r5-target-source-v1",
        "path": "/usr/bin/python3",
        "argv": EXPECTED_ARGV,
        "env": EXPECTED_ENVIRONMENT,
    }
    assert events == ["umask", "chdir", "execve"]


def test_launcher_refuses_wrong_interpreter_before_chdir_or_exec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(LAUNCHER.sys, "executable", "/tmp/python3")
    monkeypatch.setattr(
        LAUNCHER.os,
        "umask",
        lambda _mask: pytest.fail("umask must not change for a rejected launcher"),
    )
    monkeypatch.setattr(
        LAUNCHER.os,
        "chdir",
        lambda _path: pytest.fail("chdir must not occur"),
    )
    monkeypatch.setattr(
        LAUNCHER.os,
        "execve",
        lambda *_args: pytest.fail("execve must not occur"),
    )
    assert LAUNCHER.main([]) == 78


def test_launcher_refuses_wrong_python_flags_before_chdir_or_exec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(LAUNCHER.sys, "executable", "/usr/bin/python3")
    monkeypatch.setattr(
        LAUNCHER.os.path,
        "realpath",
        lambda _path: "/usr/bin/python3.12",
    )
    monkeypatch.setattr(LAUNCHER, "_python_flags_are_exact", lambda: False)
    monkeypatch.setattr(
        LAUNCHER.os,
        "umask",
        lambda _mask: pytest.fail("umask must not change for a rejected launcher"),
    )
    monkeypatch.setattr(
        LAUNCHER.os,
        "chdir",
        lambda _path: pytest.fail("chdir must not occur"),
    )
    monkeypatch.setattr(
        LAUNCHER.os,
        "execve",
        lambda *_args: pytest.fail("execve must not occur"),
    )
    assert LAUNCHER.main([]) == 78


def test_launcher_contains_one_execve_and_no_retry_or_custody_mutation() -> None:
    text = _text()
    assert text.count("os.execve(") == 1
    assert text.count("os.umask(REQUIRED_UMASK)") == 1
    assert LAUNCHER.REQUIRED_UMASK == 0o077
    assert text.count("--run-name") == 1
    for forbidden in (
        "mkdir",
        "rmdir",
        "unlink",
        "remove(",
        "tmux",
        "screen",
        "nohup",
        "while ",
        "attempt.claim",
        "wafer-qeq-evidence",
    ):
        assert forbidden not in text
