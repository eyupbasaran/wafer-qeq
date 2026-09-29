#!/usr/bin/python3 -IB
"""Sterile one-shot launcher for the D0R5 v1 target-compile runner."""

from __future__ import annotations

import os
import sys
from types import MappingProxyType

REPOSITORY_ROOT = "/home/ubuntu/wafer-qeq-d0r5-target-source-v1"
RUNNER_PATH = f"{REPOSITORY_ROOT}/tools/run_exp016_d0r5_target_compile_v1.py"
PYTHON_EXECUTABLE = "/usr/bin/python3"
PYTHON_RESOLVED_PATH = "/usr/bin/python3.12"
RUN_NAME = "run-001"
REQUIRED_UMASK = 0o077
RUNNER_ARGV = (
    PYTHON_EXECUTABLE,
    "-I",
    "-B",
    RUNNER_PATH,
    "--run-name",
    RUN_NAME,
)
RUNNER_ENVIRONMENT = MappingProxyType(
    {
        "HOME": "/home/ubuntu",
        "USER": "ubuntu",
        "LOGNAME": "ubuntu",
        "PATH": "/usr/bin:/bin",
        "LANG": "C",
        "LC_ALL": "C",
        "TZ": "UTC",
    }
)


def _error(message: bytes) -> None:
    os.write(2, message)


def _python_flags_are_exact() -> bool:
    return (
        sys.flags.isolated == 1
        and sys.flags.dont_write_bytecode == 1
        and sys.flags.ignore_environment == 1
        and sys.flags.no_user_site == 1
        and sys.flags.safe_path is True
    )


def main(argv: list[str] | None = None) -> int:
    """Set the frozen mask, then replace this process with the D0R5 runner."""

    arguments = sys.argv[1:] if argv is None else argv
    if arguments:
        _error(b"usage: launch_exp016_d0r5_target_run001_v1.py\n")
        return 64
    if (
        sys.executable != PYTHON_EXECUTABLE
        or os.path.realpath(sys.executable) != PYTHON_RESOLVED_PATH
        or not _python_flags_are_exact()
    ):
        _error(b"D0R5 v1 launcher interpreter identity differs\n")
        return 78
    try:
        os.umask(REQUIRED_UMASK)
        os.chdir(REPOSITORY_ROOT)
        os.execve(PYTHON_EXECUTABLE, RUNNER_ARGV, dict(RUNNER_ENVIRONMENT))
    except OSError:
        _error(b"D0R5 v1 launcher failed before runner handoff\n")
        return 71
    raise AssertionError("os.execve returned unexpectedly")


if __name__ == "__main__":
    raise SystemExit(main())
