from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import pytest

from tools import verify_exp016_d0_source_receipt as VERIFY


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    if os.name == "posix":
        path.chmod(0o644)


def _mode(path: Path) -> str:
    return "100755" if path.stat().st_mode & 0o111 else "100644"


def _source_records(workspace: Path) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for path in sorted(
        (item for item in workspace.rglob("*") if item.is_file()),
        key=lambda item: item.relative_to(workspace).as_posix(),
    ):
        relative = path.relative_to(workspace).as_posix()
        if relative.startswith(".git/") or relative in {
            VERIFY.CONTRACT_PATH,
            VERIFY.MANIFEST_PATH,
        }:
            continue
        payload = path.read_bytes()
        records.append(
            {
                "mode": _mode(path),
                "path": relative,
                "sha256": _sha(payload),
                "size_bytes": len(payload),
            }
        )
    return records


def _manifest(records: list[dict[str, object]]) -> tuple[bytes, dict[str, object]]:
    rows = b"".join(_canonical(record) + b"\n" for record in records)
    header: dict[str, object] = {
        "control_paths_excluded_from_records": [
            VERIFY.CONTRACT_PATH,
            VERIFY.MANIFEST_PATH,
        ],
        "entry_count": len(records),
        "hash_algorithm": "sha256",
        "inventory_scope": VERIFY.SOURCE_INVENTORY_SCOPE,
        "mode_scope": VERIFY.SOURCE_MODE_SCOPE,
        "records_digest_scope": VERIFY.SOURCE_RECORDS_SCOPE,
        "records_sha256": _sha(rows),
        "schema": VERIFY.MANIFEST_SCHEMA,
        "version": VERIFY.MANIFEST_VERSION,
    }
    return _canonical(header) + b"\n" + rows, header


def _file_binding(path: Path, relative: str) -> dict[str, object]:
    payload = path.read_bytes()
    return {
        "mode_octal": "0755" if _mode(path) == "100755" else "0644",
        "path": relative,
        "sha256": _sha(payload),
        "size_bytes": len(payload),
    }


def _git_record(mode: str, allowlist: list[str]) -> dict[str, object]:
    return {
        "clean": True,
        "diff_allowlist": allowlist,
        "diff_matches": True,
        "exact_tags": [] if mode == "pretag" else [VERIFY.EXPECTED_SOURCE_TAG],
        "head": "1" * 40,
        "mode": mode,
        "origin": VERIFY.EXPECTED_ORIGIN,
        "parent_g1s_commit": VERIFY.PARENT_G1S_COMMIT,
        "parent_g1s_is_ancestor": True,
        "parent_g1s_tag": VERIFY.PARENT_G1S_TAG,
        "parent_g1s_tag_object": VERIFY.PARENT_G1S_TAG_OBJECT,
        "parent_g1s_tree": VERIFY.PARENT_G1S_TREE,
        "source_tag": VERIFY.EXPECTED_SOURCE_TAG,
        "source_tag_object": None if mode == "pretag" else "2" * 40,
        "tree": "3" * 40,
    }


@dataclass
class Fixture:
    workspace: Path
    evidence: Path
    receipt: Path
    junit: Path
    stdout: Path
    stderr: Path
    contract: Path
    manifest: Path


def _make_fixture(tmp_path: Path, *, mode: str = "pretag") -> Fixture:
    workspace = (tmp_path / "workspace").resolve()
    evidence = (tmp_path / "evidence").resolve()
    workspace.mkdir(parents=True)
    evidence.mkdir()

    executing_verifier = Path(VERIFY.__file__).resolve().read_bytes()
    for relative in {
        *VERIFY.D0_SOURCE_FILES,
        *VERIFY.D0_TEST_FILES,
        *VERIFY.CONTROL_PATHS.values(),
        (
            "experiments/016_generic_csl_backend/"
            "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
        ),
        ".github/workflows/exp016-d0-source-v3-pretag.yml",
        ".github/workflows/exp016-d0-source-v3.yml",
    }:
        payload = f"fixture source: {relative}\n".encode("ascii")
        if relative == VERIFY.OUTER_VERIFIER_PATH:
            payload = executing_verifier
        _write(workspace / Path(*PurePosixPath(relative).parts), payload)
    version_probe = workspace / Path(
        *PurePosixPath(VERIFY.CONTROL_PATHS["version_probe"]).parts
    )
    if os.name == "posix":
        version_probe.chmod(0o755)

    records = _source_records(workspace)
    manifest_raw, manifest_header = _manifest(records)
    manifest_path = workspace / Path(*PurePosixPath(VERIFY.MANIFEST_PATH).parts)
    _write(manifest_path, manifest_raw)

    controls = {
        role: _file_binding(
            workspace / Path(*PurePosixPath(relative).parts),
            relative,
        )
        for role, relative in sorted(VERIFY.CONTROL_PATHS.items())
    }
    allowlist = sorted(
        {
            VERIFY.CONTRACT_PATH,
            VERIFY.MANIFEST_PATH,
            *(record["path"] for record in records),
        }
    )
    contract_value = {
        "authority": dict(VERIFY.D0_AUTHORITY),
        "compiler_observation_plan": {},
        "environment_policy": {},
        "external_tcb": {},
        "host_controls": {},
        "owner": {
            "email": "ebasaran21@ku.edu.tr",
            "github": "eyupbasaran",
            "name": "Ey\u00fcp Ba\u015faran",
        },
        "platform": {},
        "predecessor_evidence": {},
        "receipt_policy": {},
        "repository": {
            "control_bindings": controls,
            "origin": VERIFY.EXPECTED_ORIGIN,
            "parent_g1s_commit": VERIFY.PARENT_G1S_COMMIT,
            "parent_g1s_tag": VERIFY.PARENT_G1S_TAG,
            "parent_g1s_tag_object": VERIFY.PARENT_G1S_TAG_OBJECT,
            "parent_g1s_tree": VERIFY.PARENT_G1S_TREE,
            "parent_v4_diff_allowlist": allowlist,
            "qualification_tag": VERIFY.EXPECTED_QUALIFICATION_TAG,
            "source_manifest_entry_count": manifest_header["entry_count"],
            "source_manifest_path": VERIFY.MANIFEST_PATH,
            "source_manifest_records_sha256": manifest_header["records_sha256"],
            "source_manifest_sha256": _sha(manifest_raw),
            "source_manifest_size_bytes": len(manifest_raw),
            "source_tag": VERIFY.EXPECTED_SOURCE_TAG,
            "visibility": "private",
        },
        "schema": VERIFY.CONTRACT_SCHEMA,
        "state": "frozen-source-only",
        "version": VERIFY.CONTRACT_VERSION,
    }
    contract_raw = _canonical(contract_value) + b"\n"
    contract_path = workspace / Path(*PurePosixPath(VERIFY.CONTRACT_PATH).parts)
    _write(contract_path, contract_raw)

    name = "exp016-d0-source-v3"
    receipt_path = evidence / f"{name}.receipt.json"
    junit_path = evidence / f"{name}.junit.xml"
    stdout_path = evidence / f"{name}.stdout.txt"
    stderr_path = evidence / f"{name}.stderr.txt"
    junit_raw = (
        b'<testsuites><testsuite name="exp016-d0-source-v3" tests="2" '
        b'failures="0" errors="0" skipped="0">'
        b'<testcase classname="tests.alpha" name="test_a" />'
        b'<testcase classname="tests.beta" name="test_b" />'
        b"</testsuite></testsuites>"
    )
    stdout_segments = (b"ruff-check-ok\n", b"ruff-format-ok\n", b"pytest-ok\n")
    stderr_segments = (b"", b"", b"")
    stdout_raw = b"".join(stdout_segments)
    stderr_raw = b"".join(stderr_segments)
    _write(junit_path, junit_raw)
    _write(stdout_path, stdout_raw)
    _write(stderr_path, stderr_raw)

    temporary_root = str(evidence / "exp016-d0-source-gate-fixture")
    python = str((tmp_path / "python" / "python.exe").resolve())
    fixed_pytest = [
        python,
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
        "-W",
        "error",
        "--color=no",
        "-o",
        "junit_family=xunit2",
        "-o",
        "junit_suite_name=exp016-d0-source-v3",
        "-o",
        "junit_logging=no",
        f"--basetemp={temporary_root}/pytest-basetemp",
        f"--junitxml={temporary_root}/pytest.junit.xml",
        *VERIFY.D0_TEST_FILES,
    ]
    environment = dict(VERIFY.FIXED_ENVIRONMENT)
    environment.update(
        {
            "HOME": f"{temporary_root}/home",
            "PATH": f"{Path(python).parent}:/usr/bin:/bin",
            "TMPDIR": f"{temporary_root}/tmp",
            "XDG_CACHE_HOME": f"{temporary_root}/cache",
        }
    )
    environment_sha = _sha(_canonical(environment))
    command_argv = (
        [
            python,
            "-B",
            "-m",
            "ruff",
            "check",
            "--no-cache",
            *VERIFY.RUFF_FILES,
        ],
        [
            python,
            "-B",
            "-m",
            "ruff",
            "format",
            "--check",
            "--no-cache",
            *VERIFY.RUFF_FILES,
        ],
        fixed_pytest,
    )
    timestamps = (
        ("2026-07-29T10:00:01.000000Z", "2026-07-29T10:00:02.000000Z"),
        ("2026-07-29T10:00:03.000000Z", "2026-07-29T10:00:04.000000Z"),
        ("2026-07-29T10:00:05.000000Z", "2026-07-29T10:00:06.000000Z"),
    )
    commands: list[dict[str, object]] = []
    stdout_offset = 0
    stderr_offset = 0
    for index, command_name in enumerate(VERIFY.COMMAND_NAMES):
        stdout_segment = stdout_segments[index]
        stderr_segment = stderr_segments[index]
        commands.append(
            {
                "argv": command_argv[index],
                "cleanup_error": None,
                "cwd": str(workspace),
                "ended_utc": timestamps[index][1],
                "environment_sha256": environment_sha,
                "execution_error": None,
                "launched": True,
                "name": command_name,
                "returncode": 0,
                "shell": False,
                "signal": None,
                "started_utc": timestamps[index][0],
                "stderr": {
                    "offset_bytes": stderr_offset,
                    "sha256": _sha(stderr_segment),
                    "size_bytes": len(stderr_segment),
                },
                "stdout": {
                    "offset_bytes": stdout_offset,
                    "sha256": _sha(stdout_segment),
                    "size_bytes": len(stdout_segment),
                },
                "timed_out": False,
                "timeout_seconds": (
                    VERIFY.PYTEST_TIMEOUT_SECONDS
                    if command_name == "pytest"
                    else VERIFY.RUFF_TIMEOUT_SECONDS
                ),
            }
        )
        stdout_offset += len(stdout_segment)
        stderr_offset += len(stderr_segment)

    git = _git_record(mode, allowlist)
    inventory_claim = {
        "entry_count": manifest_header["entry_count"],
        "path": VERIFY.MANIFEST_PATH,
        "records_sha256": manifest_header["records_sha256"],
        "sha256": _sha(manifest_raw),
        "size_bytes": len(manifest_raw),
        "workspace_inventory_equal": True,
    }
    receipt_value = {
        "authority": dict(VERIFY.SOURCE_ONLY_AUTHORITY),
        "commands": commands,
        "contract": {
            "identity": {
                "mode_octal": "0644",
                "path": str(contract_path),
                "sha256": _sha(contract_raw),
                "size_bytes": len(contract_raw),
            },
            "path": str(contract_path),
            "schema": VERIFY.CONTRACT_SCHEMA,
            "version": VERIFY.CONTRACT_VERSION,
        },
        "errors": [],
        "finished_utc": "2026-07-29T10:00:07.000000Z",
        "junit": {
            "errors": 0,
            "exists": True,
            "failures": 0,
            "path": str(junit_path),
            "sha256": _sha(junit_raw),
            "size_bytes": len(junit_raw),
            "skipped": 0,
            "tests": 2,
        },
        "mode": mode,
        "outcome": "source-qualified",
        "receipt_path": str(receipt_path),
        "repository": {
            "control_bindings": controls,
            "git_post": git,
            "git_pre": git,
        },
        "schema": VERIFY.RECEIPT_SCHEMA,
        "source_inventory": {
            "post": inventory_claim,
            "pre": inventory_claim,
            "pre_post_equal": True,
        },
        "source_only": True,
        "started_utc": "2026-07-29T10:00:00.000000Z",
        "status": "pass",
        "stderr": {
            "exists": True,
            "path": str(stderr_path),
            "sha256": _sha(stderr_raw),
            "size_bytes": len(stderr_raw),
        },
        "stdout": {
            "exists": True,
            "path": str(stdout_path),
            "sha256": _sha(stdout_raw),
            "size_bytes": len(stdout_raw),
        },
        "version": VERIFY.RECEIPT_VERSION,
        "workspace": str(workspace),
    }
    _write(receipt_path, _canonical(receipt_value) + b"\n")
    return Fixture(
        workspace=workspace,
        evidence=evidence,
        receipt=receipt_path,
        junit=junit_path,
        stdout=stdout_path,
        stderr=stderr_path,
        contract=contract_path,
        manifest=manifest_path,
    )


def _receipt_value(fixture: Fixture) -> dict[str, object]:
    return json.loads(fixture.receipt.read_text(encoding="ascii"))


def _replace_receipt(fixture: Fixture, value: dict[str, object]) -> None:
    fixture.receipt.write_bytes(_canonical(value) + b"\n")


def _rejects(fixture: Fixture, code: str, *, live: bool = False) -> None:
    with pytest.raises(VERIFY.VerificationError) as raised:
        VERIFY.verify_source_receipt(
            receipt=fixture.receipt,
            workspace=fixture.workspace if live else None,
        )
    assert raised.value.code == code


@pytest.mark.skipif(os.name != "posix", reason="POSIX mode semantics required")
def test_fixture_live_verification_survives_restrictive_umask(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    previous_umask = os.umask(0o077)
    try:
        fixture = _make_fixture(tmp_path)
    finally:
        os.umask(previous_umask)

    version_probe = VERIFY.CONTROL_PATHS["version_probe"]
    for path in (item for item in fixture.workspace.rglob("*") if item.is_file()):
        relative = path.relative_to(fixture.workspace).as_posix()
        expected = 0o755 if relative == version_probe else 0o644
        assert path.stat().st_mode & 0o777 == expected

    receipt = _receipt_value(fixture)
    monkeypatch.setattr(
        VERIFY,
        "_verify_git_live",
        lambda *_args, **_kwargs: receipt["repository"]["git_pre"],
    )
    result = VERIFY.verify_source_receipt(
        receipt=fixture.receipt,
        workspace=fixture.workspace,
    )
    assert result["status"] == "qualified"


def test_offline_verification_is_structural_and_nonqualifying(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)

    def forbidden_process(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("offline verification invoked a process")

    monkeypatch.setattr(subprocess, "run", forbidden_process)
    result = VERIFY.verify_source_receipt(receipt=fixture.receipt)
    assert result["status"] == "structurally-verified"
    assert result["verification_mode"] == "offline-structural"
    assert result["source_qualified"] is False
    assert result["live_workspace_verified"] is False
    assert result["authority"] == VERIFY.SOURCE_ONLY_AUTHORITY


@pytest.mark.parametrize("mode", ("pretag", "tag"))
def test_live_verification_is_the_only_qualified_result(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
) -> None:
    fixture = _make_fixture(tmp_path, mode=mode)
    receipt = _receipt_value(fixture)
    monkeypatch.setattr(
        VERIFY,
        "_verify_git_live",
        lambda *_args, **_kwargs: receipt["repository"]["git_pre"],
    )
    result = VERIFY.verify_source_receipt(
        receipt=fixture.receipt,
        workspace=fixture.workspace,
    )
    assert result["status"] == "qualified"
    assert result["verification_mode"] == "live-workspace"
    assert result["source_qualified"] is True
    assert result["live_workspace_verified"] is True


def test_duplicate_and_noncanonical_receipts_are_rejected(tmp_path: Path) -> None:
    duplicate_fixture = _make_fixture(tmp_path / "duplicate")
    raw = duplicate_fixture.receipt.read_bytes()
    duplicate_fixture.receipt.write_bytes(b'{"authority":null,' + raw[1:])
    _rejects(duplicate_fixture, "E121")

    pretty_fixture = _make_fixture(tmp_path / "pretty")
    value = _receipt_value(pretty_fixture)
    pretty_fixture.receipt.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    _rejects(pretty_fixture, "E129")


@pytest.mark.parametrize(
    ("role", "code"),
    (
        ("stdout", "E204"),
        ("stderr", "E204"),
        ("junit", "E210"),
    ),
)
def test_swapped_or_substituted_evidence_is_rejected(
    tmp_path: Path,
    role: str,
    code: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    path = getattr(fixture, role)
    substitution = fixture.junit.read_bytes() if role != "junit" else b"pytest-ok\n"
    path.write_bytes(substitution)
    _rejects(fixture, code)


def test_recorded_sidecar_path_swap_is_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    value = _receipt_value(fixture)
    value["stdout"]["path"] = value["stderr"]["path"]
    _replace_receipt(fixture, value)
    _rejects(fixture, "E204")


@pytest.mark.parametrize(
    "mutation",
    (
        "authority",
        "extra-command",
        "wrong-argv",
        "failed-command",
        "wrong-outcome",
    ),
)
def test_authority_command_and_outcome_mutations_are_rejected(
    tmp_path: Path,
    mutation: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    value = _receipt_value(fixture)
    if mutation == "authority":
        value["authority"]["compiler_observation"] = True
    elif mutation == "extra-command":
        value["commands"].append(value["commands"][-1])
    elif mutation == "wrong-argv":
        value["commands"][0]["argv"].insert(4, "--unsafe-substitution")
    elif mutation == "failed-command":
        value["commands"][1]["returncode"] = 1
    elif mutation == "wrong-outcome":
        value["outcome"] = "compiler-observed"
    else:
        raise AssertionError(mutation)
    _replace_receipt(fixture, value)
    _rejects(
        fixture,
        "E200"
        if mutation in {"authority", "wrong-outcome"}
        else "E220"
        if mutation == "extra-command"
        else "E221"
        if mutation == "wrong-argv"
        else "E223",
    )


def test_combined_stream_segments_are_independently_bound(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    raw = fixture.stdout.read_bytes()
    changed = raw[::-1]
    fixture.stdout.write_bytes(changed)
    value = _receipt_value(fixture)
    value["stdout"]["sha256"] = _sha(changed)
    value["stdout"]["size_bytes"] = len(changed)
    _replace_receipt(fixture, value)
    _rejects(fixture, "E225")


@pytest.mark.parametrize("drift", ("extra", "missing", "modified"))
def test_live_manifest_workspace_drift_is_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    drift: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    monkeypatch.setattr(
        VERIFY,
        "_verify_git_live",
        lambda *_args, **_kwargs: receipt["repository"]["git_pre"],
    )
    if drift == "extra":
        _write(fixture.workspace / "unlisted.txt", b"extra\n")
    elif drift == "missing":
        (
            fixture.workspace
            / Path(
                *PurePosixPath("tests/test_experiment016_d0_source_controls.py").parts
            )
        ).unlink()
    else:
        path = fixture.workspace / Path(*PurePosixPath(VERIFY.SOURCE_GATE_PATH).parts)
        path.write_bytes(path.read_bytes() + b"changed\n")
    _rejects(fixture, "E353", live=True)


def test_live_control_substitution_is_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    monkeypatch.setattr(
        VERIFY,
        "_verify_git_live",
        lambda *_args, **_kwargs: receipt["repository"]["git_pre"],
    )
    control = fixture.workspace / Path(
        *PurePosixPath(VERIFY.CONTROL_PATHS["worker"]).parts
    )
    control.write_bytes(control.read_bytes() + b"substituted\n")
    _rejects(fixture, "E330", live=True)


def test_contract_and_manifest_byte_bindings_are_live_checked(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    monkeypatch.setattr(
        VERIFY,
        "_verify_git_live",
        lambda *_args, **_kwargs: receipt["repository"]["git_pre"],
    )
    fixture.manifest.write_bytes(fixture.manifest.read_bytes() + b"\n")
    _rejects(fixture, "E300", live=True)


def test_live_git_result_must_equal_both_retained_snapshots(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    changed = dict(receipt["repository"]["git_pre"])
    changed["tree"] = "f" * 40
    monkeypatch.setattr(
        VERIFY,
        "_verify_git_live",
        lambda *_args, **_kwargs: changed,
    )
    _rejects(fixture, "E355", live=True)


def test_manifest_duplicate_json_and_record_digest_are_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    lines = fixture.manifest.read_bytes().splitlines()
    duplicate = b'{"schema":"forged",' + lines[0][1:]
    with pytest.raises(VERIFY.VerificationError) as raised:
        VERIFY._parse_manifest(duplicate + b"\n" + b"\n".join(lines[1:]) + b"\n")
    assert raised.value.code == "E121"

    header = json.loads(lines[0])
    header["records_sha256"] = "0" * 64
    with pytest.raises(VERIFY.VerificationError) as raised:
        VERIFY._parse_manifest(
            _canonical(header) + b"\n" + b"\n".join(lines[1:]) + b"\n"
        )
    assert raised.value.code == "E304"


def test_junit_counter_and_nonpass_mutations_are_rejected(tmp_path: Path) -> None:
    counter_fixture = _make_fixture(tmp_path / "counter")
    value = _receipt_value(counter_fixture)
    value["junit"]["tests"] = 3
    _replace_receipt(counter_fixture, value)
    _rejects(counter_fixture, "E214")

    failure_fixture = _make_fixture(tmp_path / "failure")
    raw = (
        failure_fixture.junit.read_bytes()
        .replace(
            b'failures="0"',
            b'failures="1"',
        )
        .replace(
            b'<testcase classname="tests.alpha" name="test_a" />',
            b'<testcase classname="tests.alpha" name="test_a"><failure /></testcase>',
        )
    )
    failure_fixture.junit.write_bytes(raw)
    value = _receipt_value(failure_fixture)
    value["junit"]["sha256"] = _sha(raw)
    value["junit"]["size_bytes"] = len(raw)
    value["junit"]["failures"] = 1
    _replace_receipt(failure_fixture, value)
    _rejects(failure_fixture, "E214")


def test_missing_or_nonregular_evidence_is_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.stderr.unlink()
    _rejects(fixture, "E110")


def test_verifier_has_no_forbidden_imports_or_process_apis() -> None:
    path = Path(VERIFY.__file__).resolve()
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imported: set[str] = set()
    calls: list[ast.Call] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
        elif isinstance(node, ast.Call):
            calls.append(node)
    forbidden_imports = {
        "tools.run_exp016_d0_source_gate",
        "tools.run_exp016_d0_compiler_observation",
        "tools.verify_exp016_d0_compiler_observation_receipt",
        "experiments.016_generic_csl_backend.d0_contract",
        "experiments.016_generic_csl_backend.compile_development",
        "experiments.016_generic_csl_backend.observe_compile_v2",
        "experiments.016_generic_csl_backend.compiler_facts_v2",
        "requests",
        "socket",
        "urllib",
    }
    assert imported.isdisjoint(forbidden_imports)
    subprocess_calls = [
        node
        for node in calls
        if isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "subprocess"
    ]
    assert len(subprocess_calls) == 1
    assert subprocess_calls[0].func.attr == "run"
    assert not any(
        isinstance(node.func, ast.Attribute)
        and node.func.attr in {"Popen", "call", "check_call", "check_output"}
        for node in calls
    )


def test_git_query_allowlist_rejects_prohibited_process_before_launch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    launched = False

    def forbidden_process(*_args: object, **_kwargs: object) -> None:
        nonlocal launched
        launched = True

    monkeypatch.setattr(subprocess, "run", forbidden_process)
    with pytest.raises(VERIFY.VerificationError) as raised:
        VERIFY._git_query(tmp_path, ("cslc", "--version"))
    assert raised.value.code == "E340"
    assert launched is False


def test_cli_offline_result_is_canonical_but_nonzero(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fixture = _make_fixture(tmp_path)
    assert VERIFY.main(["--receipt", str(fixture.receipt)]) == 1
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out.count("\n") == 1
    result = json.loads(captured.out)
    assert captured.out.encode("ascii") == _canonical(result) + b"\n"
    assert result["source_qualified"] is False


def test_cli_rejection_is_bounded_and_traceback_free(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    missing = tmp_path / "missing.receipt.json"
    assert VERIFY.main(["--receipt", str(missing)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("D0 source receipt rejected [E110]:")
    assert "Traceback" not in captured.err
    assert len(captured.err) < 256
