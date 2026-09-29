"""Mint the prospective Experiment016 G1 JUnit identity ledger by collection only.

This tool imports and collects the frozen test selection but never executes a
test call phase.  Its deterministic JSONL output is later bound by the G1-S v4
contract before the qualifying source gate is allowed to run.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping, Sequence
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
from types import ModuleType


LEDGER_HEADER_SCHEMA = "waferqeq.exp016.g1-testcase-ledger-header.v1"
LEDGER_ENTRY_SCHEMA = "waferqeq.exp016.g1-testcase-ledger-entry.v1"
RECEIPT_SCHEMA = "waferqeq.exp016.g1-testcase-collection-receipt.v2"
RECEIPT_VERSION = 2
COLLECTION_PATH_SEMANTICS = (
    "absolute-collection-origin-provenance-with-role-relative-replay-v1"
)
DIGEST_SCOPE = "sha256-of-sorted-canonical-ascii-json-testcase-tuples-with-lf-v1"
NODEID_DIGEST_SCOPE = "sha256-of-sorted-canonical-ascii-json-nodeids-with-lf-v1"
EXPECTED_PYTHON = (3, 12, 3)
EXPECTED_PYTEST = "9.1.1"
MAX_LEDGER_BYTES = 4 * 1024 * 1024
MAX_TESTCASE_TEXT_CHARS = 32_768


class CollectionError(RuntimeError):
    """The outcome-free collection boundary could not be established."""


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


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _safe_testcase_text(value: object, *, label: str) -> str:
    if (
        type(value) is not str
        or not value
        or len(value) > MAX_TESTCASE_TEXT_CHARS
        or any(
            ord(character) < 32
            or ord(character) == 127
            or 0xD800 <= ord(character) <= 0xDFFF
            for character in value
        )
    ):
        raise CollectionError(f"{label} is absent or unsafe")
    return value


def testcase_tuple_digest(records: Sequence[Mapping[str, str]]) -> str:
    rows = sorted(
        _canonical_json_bytes([record["classname"], record["name"]]) + b"\n"
        for record in records
    )
    return _sha256(b"".join(rows))


def nodeid_digest(records: Sequence[Mapping[str, str]]) -> str:
    rows = sorted(_canonical_json_bytes(record["nodeid"]) + b"\n" for record in records)
    return _sha256(b"".join(rows))


def testcase_identity(
    nodeid: str,
    *,
    mangle: Callable[[str], list[str]],
    escape_name: Callable[[str], str],
) -> tuple[str, str]:
    safe_nodeid = _safe_testcase_text(nodeid, label="collected nodeid")
    address = mangle(safe_nodeid)
    if len(address) < 2 or any(
        type(component) is not str or not component for component in address
    ):
        raise CollectionError("pytest produced an invalid JUnit address")
    classname = ".".join(address[:-1])
    name = escape_name(address[-1])
    return (
        _safe_testcase_text(classname, label="pytest JUnit classname"),
        _safe_testcase_text(name, label="pytest JUnit name"),
    )


def _validate_records(records: Sequence[Mapping[str, str]]) -> None:
    if not records:
        raise CollectionError("collection produced no testcase identities")
    expected_keys = {"classname", "name", "nodeid", "schema"}
    identities: set[tuple[str, str]] = set()
    nodeids: set[str] = set()
    previous: tuple[str, str, str] | None = None
    for record in records:
        if set(record) != expected_keys or record["schema"] != LEDGER_ENTRY_SCHEMA:
            raise CollectionError("testcase ledger entry shape differs")
        values = (
            _safe_testcase_text(
                record["classname"],
                label="testcase ledger classname",
            ),
            _safe_testcase_text(
                record["name"],
                label="testcase ledger name",
            ),
            _safe_testcase_text(
                record["nodeid"],
                label="testcase ledger nodeid",
            ),
        )
        identity = values[:2]
        if identity in identities or values[2] in nodeids:
            raise CollectionError("testcase ledger identities must be unique")
        if previous is not None and values <= previous:
            raise CollectionError("testcase ledger entries must be strictly sorted")
        identities.add(identity)
        nodeids.add(values[2])
        previous = values


def render_ledger(
    records: Sequence[Mapping[str, str]],
    *,
    test_files: Sequence[str],
    deselected_nodes: Sequence[str],
    suite_name: str,
) -> bytes:
    _validate_records(records)
    header = {
        "schema": LEDGER_HEADER_SCHEMA,
        "version": 1,
        "collection_mode": "pytest-collect-only-no-test-call-v1",
        "entry_count": len(records),
        "tuple_digest_scope": DIGEST_SCOPE,
        "tuple_sha256": testcase_tuple_digest(records),
        "nodeid_digest_scope": NODEID_DIGEST_SCOPE,
        "nodeid_sha256": nodeid_digest(records),
        "pytest_version": EXPECTED_PYTEST,
        "suite_name": suite_name,
        "test_files": list(test_files),
        "deselected_nodes": list(deselected_nodes),
        "marker_expression": "not artifact_required",
    }
    payload = (
        b"\n".join(
            [_canonical_json_bytes(header)]
            + [_canonical_json_bytes(dict(record)) for record in records]
        )
        + b"\n"
    )
    if len(payload) > MAX_LEDGER_BYTES:
        raise CollectionError("testcase ledger exceeds the byte limit")
    return payload


def _load_runner(workspace: Path) -> ModuleType:
    path = workspace / "tools/run_exp016_g1_source_gate.py"
    spec = importlib.util.spec_from_file_location("_exp016_g1_runner", path)
    if spec is None or spec.loader is None:
        raise CollectionError("source-gate runner cannot be imported")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _collection_args(runner: ModuleType, workspace: Path, basetemp: Path) -> list[str]:
    arguments = [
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
        "markers=artifact_required: requires an external artifact",
        f"--basetemp={basetemp}",
        "--collect-only",
        *(f"--deselect={node}" for node in runner.DESELECTED_NODES),
        *runner.TEST_FILES,
    ]
    if any(argument.startswith("--junitxml=") for argument in arguments):
        raise CollectionError("collection command must not request outcome XML")
    return arguments


def _require_host() -> None:
    if os.name != "posix" or not sys.platform.startswith("linux"):
        raise CollectionError("collection requires Linux/POSIX")
    if sys.flags.isolated != 1 or sys.flags.no_user_site != 1:
        raise CollectionError("collection requires Python isolated mode (-I)")
    if sys.implementation.name != "cpython" or sys.version_info[:3] != EXPECTED_PYTHON:
        raise CollectionError("collection requires exact CPython 3.12.3")
    if platform.machine() != "x86_64":
        raise CollectionError("collection requires x86_64")
    release: dict[str, str] = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                release[key] = value.strip('"')
    except OSError as error:
        raise CollectionError("/etc/os-release cannot be read") from error
    if release.get("ID") != "ubuntu" or release.get("VERSION_ID") != "24.04":
        raise CollectionError("collection requires Ubuntu 24.04")
    if importlib.metadata.version("pytest") != EXPECTED_PYTEST:
        raise CollectionError("collection requires exact pytest 9.1.1")
    _active_venv_python()


def _active_venv_python() -> Path:
    values = (
        sys.executable,
        sys.prefix,
        sys.base_prefix,
        sys.exec_prefix,
        sys.base_exec_prefix,
    )
    if any(type(value) is not str or value == "" for value in values):
        raise CollectionError("Python environment identity is absent")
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
        raise CollectionError(
            "Python environment paths are not canonical absolute paths"
        )
    if (
        sys.prefix == sys.base_prefix
        or sys.exec_prefix != sys.prefix
        or sys.base_exec_prefix != sys.base_prefix
    ):
        raise CollectionError("collection requires an active virtual environment")
    if executable != prefix / "bin" / "python":
        raise CollectionError("the active virtual-environment Python path differs")
    return executable


def _owned_environment(
    runner: ModuleType, workspace: Path, root: Path
) -> dict[str, str]:
    for name in ("home", "tmp", "xdg-cache"):
        (root / name).mkdir(mode=0o700)
    python_directory = _active_venv_python().parent
    environment = dict(runner.FIXED_ENVIRONMENT)
    environment.update(
        {
            "HOME": str(root / "home"),
            "PATH": (
                f"{python_directory}:/usr/local/sbin:/usr/local/bin:"
                "/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": str(workspace / "src"),
            "TMPDIR": str(root / "tmp"),
            "XDG_CACHE_HOME": str(root / "xdg-cache"),
        }
    )
    os.environ.clear()
    os.environ.update(environment)
    return environment


class _CollectionPlugin:
    def __init__(
        self,
        *,
        mangle: Callable[[str], list[str]],
        escape_name: Callable[[str], str],
    ) -> None:
        self._mangle = mangle
        self._escape_name = escape_name
        self.test_call_executed = False
        self.records: list[dict[str, str]] = []

    def pytest_collection_finish(self, session) -> None:
        records: list[dict[str, str]] = []
        for item in session.items:
            classname, name = testcase_identity(
                item.nodeid,
                mangle=self._mangle,
                escape_name=self._escape_name,
            )
            records.append(
                {
                    "schema": LEDGER_ENTRY_SCHEMA,
                    "classname": classname,
                    "name": name,
                    "nodeid": item.nodeid,
                }
            )
        self.records = sorted(
            records,
            key=lambda record: (
                record["classname"],
                record["name"],
                record["nodeid"],
            ),
        )

    def pytest_runtest_call(self, item) -> None:
        del item
        self.test_call_executed = True
        raise CollectionError("test call phase is forbidden during collection")


def _atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists() or path.is_symlink():
            raise CollectionError("collection output already exists")
        os.replace(temporary, path)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


def _evidence(path: Path) -> dict[str, object]:
    payload = path.read_bytes()
    return {"path": str(path), "size_bytes": len(payload), "sha256": _sha256(payload)}


def collect_ledger(
    *,
    workspace: Path,
    ledger_path: Path,
    receipt_path: Path,
) -> dict[str, object]:
    _require_host()
    workspace = workspace.resolve(strict=True)
    ledger_path = ledger_path.resolve(strict=False)
    receipt_path = receipt_path.resolve(strict=False)
    if ledger_path == receipt_path:
        raise CollectionError("ledger and receipt paths must differ")
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    if not workspace.is_dir() or not (workspace / "src").is_dir():
        raise CollectionError("workspace is incomplete")
    for output in (ledger_path, receipt_path):
        try:
            output.relative_to(workspace)
        except ValueError:
            pass
        else:
            raise CollectionError("collection outputs must be outside the workspace")
        if output.exists() or output.is_symlink():
            raise CollectionError("collection output already exists")
    if (
        ledger_path.parent != receipt_path.parent
        or ledger_path.name != "collection-ledger.jsonl"
        or receipt_path.name != "collection-receipt.json"
    ):
        raise CollectionError("collection output roles or layout differ")

    runner = _load_runner(workspace)
    root = Path(tempfile.mkdtemp(prefix="exp016-g1-collect-", dir=receipt_path.parent))
    started = _utc_now()
    receipt: dict[str, object] = {
        "schema": RECEIPT_SCHEMA,
        "version": RECEIPT_VERSION,
        "status": "fail",
        "collection_only": True,
        "test_call_executed": False,
        "started_at_utc": started,
        "finished_at_utc": None,
        "workspace": str(workspace),
        "path_semantics": COLLECTION_PATH_SEMANTICS,
        "selection": {
            "test_files": list(runner.TEST_FILES),
            "deselected_nodes": list(runner.DESELECTED_NODES),
            "marker_expression": "not artifact_required",
        },
        "authorization": dict(runner.AUTHORIZATION),
    }
    stdout_path = root / "pytest-collect.stdout"
    stderr_path = root / "pytest-collect.stderr"
    try:
        environment = _owned_environment(runner, workspace, root)
        sys.path.insert(0, str(workspace / "src"))
        import pytest
        from _pytest.junitxml import bin_xml_escape, mangle_test_address

        plugin = _CollectionPlugin(
            mangle=mangle_test_address,
            escape_name=bin_xml_escape,
        )
        arguments = _collection_args(runner, workspace, root / "pytest-basetemp")
        previous = Path.cwd()
        try:
            os.chdir(workspace)
            with (
                stdout_path.open("x", encoding="utf-8") as stdout,
                stderr_path.open("x", encoding="utf-8") as stderr,
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                exit_code = int(pytest.main(arguments, plugins=[plugin]))
        finally:
            os.chdir(previous)
        receipt["test_call_executed"] = plugin.test_call_executed
        if plugin.test_call_executed:
            raise CollectionError("test call phase occurred during collection")

        if exit_code != 0:
            raise CollectionError(f"pytest collection exit code was {exit_code}")
        ledger = render_ledger(
            plugin.records,
            test_files=runner.TEST_FILES,
            deselected_nodes=runner.DESELECTED_NODES,
            suite_name=runner.JUNIT_SUITE_NAME,
        )
        _atomic_write(ledger_path, ledger)
        receipt.update(
            {
                "status": "pass",
                "pytest_version": pytest.__version__,
                "pytest_exit_code": exit_code,
                "command": {"argv": arguments, "cwd": str(workspace)},
                "environment": environment,
                "collected": len(plugin.records),
                "tuple_sha256": testcase_tuple_digest(plugin.records),
                "nodeid_sha256": nodeid_digest(plugin.records),
                "ledger": _evidence(ledger_path),
                "runner": _evidence(workspace / "tools/run_exp016_g1_source_gate.py"),
                "collector": _evidence(Path(__file__).resolve()),
            }
        )
    finally:
        receipt["finished_at_utc"] = _utc_now()
        shutil.rmtree(root)
    _atomic_write(receipt_path, _canonical_json_bytes(receipt) + b"\n")
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        receipt = collect_ledger(
            workspace=args.workspace,
            ledger_path=args.ledger,
            receipt_path=args.receipt,
        )
    except (CollectionError, OSError, ValueError) as error:
        message = " ".join(str(error).split())[:512]
        print(f"G1 collection rejected: {message}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, allow_nan=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
