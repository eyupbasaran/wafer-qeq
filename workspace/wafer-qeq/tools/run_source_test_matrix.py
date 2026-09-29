#!/usr/bin/env python3
"""Run the current and detached-historical WaferQEq test lanes."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import time
from typing import Any
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
OVERLAY_TOOL = ROOT / "tools" / "historical_source_overlay.py"
OVERLAY_MANIFEST = (
    ROOT
    / "provenance"
    / "historical_source_overlays"
    / "pre_e17_shared_compiler_v1"
    / "manifest.json"
)
SELECTIONS = ("all", "artifact-required", "non-artifact")


class TestMatrixError(RuntimeError):
    """Raised before either test lane when matrix inputs are unsafe."""


def _environment() -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(
        {
            "BLIS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "NUMEXPR_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONHASHSEED": "0",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "VECLIB_MAXIMUM_THREADS": "1",
        }
    )
    return environment


def _prepare_junit(path: Path | None, context: str) -> Path | None:
    if path is None:
        return None
    resolved = path.resolve(strict=False)
    if resolved.exists() or resolved.is_symlink():
        raise TestMatrixError(f"{context} JUnit path must not already exist")
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return resolved


def _canonical_test_path(raw: object, context: str) -> str:
    if type(raw) is not str or not raw:
        raise TestMatrixError(f"{context} must be a nonempty exact string")
    path = PurePosixPath(raw)
    if (
        path.is_absolute()
        or path.as_posix() != raw
        or len(path.parts) != 2
        or path.parts[0] != "tests"
        or path.suffix != ".py"
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise TestMatrixError(f"{context} is not a canonical test-module path: {raw!r}")
    return raw


def _historical_test_paths() -> frozenset[str]:
    try:
        payload = json.loads(OVERLAY_MANIFEST.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise TestMatrixError(
            f"cannot read historical overlay manifest {OVERLAY_MANIFEST}: {error}"
        ) from error
    if not isinstance(payload, dict) or not isinstance(payload.get("test_files"), list):
        raise TestMatrixError("historical overlay manifest has no test_files list")
    paths = tuple(
        _canonical_test_path(entry.get("path"), "historical test path")
        if isinstance(entry, dict)
        else _canonical_test_path(None, "historical test path")
        for entry in payload["test_files"]
    )
    if not paths or len(paths) != len(set(paths)):
        raise TestMatrixError(
            "historical overlay manifest test paths must be nonempty and unique"
        )
    return frozenset(paths)


def _validate_lane_nodes(
    nodes: tuple[str, ...],
    *,
    historical: bool,
) -> tuple[str, ...]:
    historical_paths = _historical_test_paths()
    validated: list[str] = []
    seen: set[str] = set()
    for node in nodes:
        if type(node) is not str or not node:
            raise TestMatrixError("test node must be a nonempty exact string")
        path_text, separator, target = node.partition("::")
        path = _canonical_test_path(path_text, "test node path")
        if separator and not target:
            raise TestMatrixError(f"test node has an empty target: {node!r}")
        is_historical = path in historical_paths
        if historical != is_historical:
            required_lane = "historical" if is_historical else "current"
            raise TestMatrixError(
                f"test node belongs to the {required_lane} source lane: {node}"
            )
        if node in seen:
            raise TestMatrixError(f"duplicate test node: {node}")
        seen.add(node)
        validated.append(node)
    return tuple(validated)


def merge_junit(
    current: Path,
    historical: Path,
    output: Path,
) -> None:
    """Merge two pytest JUnit roots without changing testcase outcomes."""

    destination = _prepare_junit(output, "combined")
    assert destination is not None
    combined = ET.Element("testsuites")
    for context, path in (("current", current), ("historical", historical)):
        try:
            root = ET.parse(path).getroot()
        except (OSError, ET.ParseError) as error:
            raise TestMatrixError(
                f"cannot parse {context} JUnit report {path}: {error}"
            ) from error
        if root.tag == "testsuite":
            combined.append(root)
        elif root.tag == "testsuites":
            suites = list(root)
            if not suites or any(suite.tag != "testsuite" for suite in suites):
                raise TestMatrixError(
                    f"{context} JUnit contains an invalid testsuites root"
                )
            combined.extend(suites)
        else:
            raise TestMatrixError(
                f"{context} JUnit root must be testsuite or testsuites"
            )
    ET.ElementTree(combined).write(
        destination,
        encoding="utf-8",
        xml_declaration=True,
    )


def current_command(
    *,
    selection: str,
    junit: Path | None,
    nodes: tuple[str, ...] = (),
) -> tuple[str, ...]:
    if selection not in SELECTIONS:
        raise TestMatrixError(f"unsupported selection: {selection}")
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        "--strict-markers",
        "--tb=short",
    ]
    if selection == "artifact-required":
        command.extend(["-m", "artifact_required"])
    elif selection == "non-artifact":
        command.extend(["-m", "not artifact_required"])
    if junit is not None:
        command.append(f"--junitxml={junit}")
    command.extend(_validate_lane_nodes(nodes, historical=False))
    return tuple(command)


def historical_command(
    *,
    selection: str,
    junit: Path | None,
    timeout_seconds: int,
    nodes: tuple[str, ...] = (),
) -> tuple[str, ...]:
    if selection not in SELECTIONS:
        raise TestMatrixError(f"unsupported selection: {selection}")
    command = [
        sys.executable,
        "-I",
        str(OVERLAY_TOOL),
        "run-tests",
        "--selection",
        selection,
        "--timeout-seconds",
        str(timeout_seconds),
    ]
    if junit is not None:
        command.extend(["--junit", str(junit)])
    for node in _validate_lane_nodes(nodes, historical=True):
        command.extend(["--node", node])
    return tuple(command)


def _run(command: tuple[str, ...], timeout_seconds: int) -> tuple[int, float]:
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            cwd=ROOT,
            env=_environment(),
            check=False,
            timeout=timeout_seconds,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise TestMatrixError(f"test lane could not complete: {error}") from error
    return completed.returncode, time.monotonic() - started


def _json_line(value: dict[str, Any]) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", choices=SELECTIONS, default="all")
    parser.add_argument("--current-junit", type=Path)
    parser.add_argument("--historical-junit", type=Path)
    parser.add_argument("--combined-junit", type=Path)
    parser.add_argument("--current-node", action="append", default=[])
    parser.add_argument("--historical-node", action="append", default=[])
    parser.add_argument("--current-timeout-seconds", type=int, default=900)
    parser.add_argument("--historical-timeout-seconds", type=int, default=300)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        if (
            type(arguments.current_timeout_seconds) is not int
            or arguments.current_timeout_seconds <= 0
            or type(arguments.historical_timeout_seconds) is not int
            or arguments.historical_timeout_seconds <= 0
        ):
            raise TestMatrixError("lane timeouts must be positive exact integers")
        current_nodes = tuple(arguments.current_node)
        historical_nodes = tuple(arguments.historical_node)
        if bool(current_nodes) != bool(historical_nodes):
            raise TestMatrixError(
                "node-specific matrix runs require both current and historical nodes"
            )
        current_junit = _prepare_junit(arguments.current_junit, "current")
        historical_junit = _prepare_junit(arguments.historical_junit, "historical")
        if arguments.combined_junit is not None and (
            current_junit is None or historical_junit is None
        ):
            raise TestMatrixError(
                "--combined-junit requires both lane-specific JUnit paths"
            )
        current_process = current_command(
            selection=arguments.selection,
            junit=current_junit,
            nodes=current_nodes,
        )
        historical_process = historical_command(
            selection=arguments.selection,
            junit=historical_junit,
            timeout_seconds=arguments.historical_timeout_seconds,
            nodes=historical_nodes,
        )
        current_status, current_elapsed = _run(
            current_process,
            arguments.current_timeout_seconds,
        )
        historical_status, historical_elapsed = _run(
            historical_process,
            arguments.historical_timeout_seconds + 60,
        )
        if arguments.combined_junit is not None:
            assert current_junit is not None
            assert historical_junit is not None
            merge_junit(
                current_junit,
                historical_junit,
                arguments.combined_junit,
            )
        passed = current_status == 0 and historical_status == 0
        print(
            _json_line(
                {
                    "current_elapsed_seconds": round(current_elapsed, 6),
                    "current_returncode": current_status,
                    "historical_elapsed_seconds": round(historical_elapsed, 6),
                    "historical_returncode": historical_status,
                    "selection": arguments.selection,
                    "status": "passed" if passed else "failed",
                }
            )
        )
        return 0 if passed else 1
    except TestMatrixError as error:
        print(f"source test matrix failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
