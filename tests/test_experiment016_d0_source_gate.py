"""Pure, mocked checks for the Experiment016 D0 source-only gate."""

from __future__ import annotations

import copy
import importlib
import json
import os
import subprocess
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

import pytest

GATE = importlib.import_module("tools.run_exp016_d0_source_gate")
MANIFEST = importlib.import_module("tools.build_exp016_g1_source_manifest")
ROOT = Path(__file__).resolve().parents[1]


def _path(root: Path, relative: str) -> Path:
    return root / Path(*PurePosixPath(relative).parts)


def _canonical(value: object) -> bytes:
    return GATE._canonical_json_bytes(value) + b"\n"


def _write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    if os.name == "posix":
        path.chmod(0o644)


def _make_workspace(tmp_path: Path) -> tuple[Path, Path, dict[str, object]]:
    workspace = (tmp_path / "workspace").resolve()
    workspace.mkdir(parents=True)
    required = (
        set(GATE.RUFF_FILES)
        | set(GATE.CONTROL_PATHS.values())
        | {
            GATE.CONTRACT_PATH,
            GATE.MANIFEST_PATH,
            GATE.MANIFEST_TOOL_PATH,
        }
    )
    for relative in sorted(required - {GATE.CONTRACT_PATH, GATE.MANIFEST_PATH}):
        target = _path(workspace, relative)
        if relative == GATE.MANIFEST_TOOL_PATH:
            payload = (ROOT / relative).read_bytes()
        else:
            payload = f"# fixture for {relative}\n".encode()
        _write(target, payload)
    version_probe = _path(workspace, GATE.CONTROL_PATHS["version_probe"])
    if os.name == "posix":
        version_probe.chmod(0o755)

    manifest_payload, manifest_header = MANIFEST.build_manifest_bytes(
        workspace,
        contract_path=GATE.CONTRACT_PATH,
        manifest_path=GATE.MANIFEST_PATH,
    )
    manifest_path = _path(workspace, GATE.MANIFEST_PATH)
    _write(manifest_path, manifest_payload)

    bindings: dict[str, object] = {}
    for role, relative in sorted(GATE.CONTROL_PATHS.items()):
        payload = _path(workspace, relative).read_bytes()
        bindings[role] = {
            "mode_octal": "0755" if role == "version_probe" else "0644",
            "path": relative,
            "sha256": GATE._sha256(payload),
            "size_bytes": len(payload),
        }
    contract: dict[str, object] = {
        "authority": dict(GATE.D0_AUTHORITY),
        "compiler_observation_plan": {"fixed": True},
        "environment_policy": {"constructed_without_inheritance": True},
        "external_tcb": [],
        "host_controls": {"source_only": True},
        "owner": {
            "email": "ebasaran21@ku.edu.tr",
            "github": "eyupbasaran",
            "name": "Eyüp Başaran",
        },
        "platform": {"source_gate": "linux-ci"},
        "predecessor_evidence": {"g1s": "qualified"},
        "receipt_policy": {"canonical_ascii_json_plus_lf": True},
        "repository": {
            "control_bindings": bindings,
            "origin": GATE.EXPECTED_ORIGIN,
            "parent_g1s_commit": GATE.PARENT_G1S_COMMIT,
            "parent_g1s_tag": GATE.PARENT_G1S_TAG,
            "parent_g1s_tag_object": GATE.PARENT_G1S_TAG_OBJECT,
            "parent_g1s_tree": GATE.PARENT_G1S_TREE,
            "parent_v4_diff_allowlist": ["synthetic-added.py"],
            "qualification_tag": GATE.EXPECTED_QUALIFICATION_TAG,
            "source_manifest_entry_count": manifest_header["entry_count"],
            "source_manifest_path": GATE.MANIFEST_PATH,
            "source_manifest_records_sha256": manifest_header["records_sha256"],
            "source_manifest_sha256": GATE._sha256(manifest_payload),
            "source_manifest_size_bytes": len(manifest_payload),
            "source_tag": GATE.EXPECTED_SOURCE_TAG,
            "visibility": "private",
        },
        "schema": GATE.CONTRACT_SCHEMA,
        "state": "frozen-prospective-source-only",
        "version": GATE.CONTRACT_VERSION,
    }
    contract_path = _path(workspace, GATE.CONTRACT_PATH)
    _write(contract_path, _canonical(contract))
    return workspace, contract_path, contract


def _fake_git(
    monkeypatch: pytest.MonkeyPatch,
    *,
    mode: str,
) -> list[tuple[str, ...]]:
    observed: list[tuple[str, ...]] = []
    head = "1" * 40
    tree = "2" * 40
    source_tag_object = "3" * 40

    def call(
        _workspace: Path,
        arguments: tuple[str, ...],
        *,
        accepted_returncodes: frozenset[int] = frozenset({0}),
    ) -> tuple[int, str]:
        observed.append(arguments)
        values = {
            ("rev-parse", "--verify", "HEAD"): head + "\n",
            ("rev-parse", "HEAD^{tree}"): tree + "\n",
            ("status", "--porcelain=v1", "--untracked-files=all"): "",
            ("remote", "get-url", "origin"): GATE.EXPECTED_ORIGIN + "\n",
            (
                "cat-file",
                "-t",
                f"refs/tags/{GATE.PARENT_G1S_TAG}",
            ): "tag\n",
            (
                "rev-parse",
                f"refs/tags/{GATE.PARENT_G1S_TAG}",
            ): GATE.PARENT_G1S_TAG_OBJECT + "\n",
            (
                "rev-parse",
                f"{GATE.PARENT_G1S_TAG}^{{commit}}",
            ): GATE.PARENT_G1S_COMMIT + "\n",
            (
                "rev-parse",
                f"{GATE.PARENT_G1S_COMMIT}^{{tree}}",
            ): GATE.PARENT_G1S_TREE + "\n",
            (
                "diff",
                "--name-status",
                "--no-renames",
                GATE.PARENT_G1S_COMMIT,
                "HEAD",
            ): "A\tsynthetic-added.py\n",
            ("tag", "--points-at", "HEAD"): (
                "" if mode == "pretag" else GATE.EXPECTED_SOURCE_TAG + "\n"
            ),
            (
                "cat-file",
                "-t",
                f"refs/tags/{GATE.EXPECTED_SOURCE_TAG}",
            ): "tag\n",
            (
                "rev-parse",
                f"refs/tags/{GATE.EXPECTED_SOURCE_TAG}",
            ): source_tag_object + "\n",
            (
                "rev-parse",
                f"{GATE.EXPECTED_SOURCE_TAG}^{{commit}}",
            ): head + "\n",
        }
        if arguments[:2] == ("merge-base", "--is-ancestor"):
            assert 0 in accepted_returncodes
            return 0, ""
        try:
            return 0, values[arguments]
        except KeyError as error:
            raise AssertionError(f"unexpected Git query: {arguments}") from error

    monkeypatch.setattr(GATE, "_git_call", call)
    return observed


def _fake_processes(
    monkeypatch: pytest.MonkeyPatch,
    *,
    failing_name: str | None = None,
) -> list[dict[str, object]]:
    observed: list[dict[str, object]] = []

    class FakeProcess:
        def __init__(self, argv, **kwargs) -> None:
            arguments = tuple(argv)
            if arguments[3:5] == ("ruff", "check"):
                name = "ruff-check"
            elif arguments[3:5] == ("ruff", "format"):
                name = "ruff-format-check"
            elif arguments[3] == "pytest":
                name = "pytest"
            else:
                raise AssertionError(f"unexpected child command: {arguments}")
            observed.append(
                {
                    "argv": arguments,
                    "kwargs": kwargs,
                    "name": name,
                }
            )
            self.pid = 4200 + len(observed)
            self.returncode = 7 if name == failing_name else 0
            kwargs["stdout"].write(f"{name} stdout\n".encode("ascii"))
            kwargs["stderr"].write(b"")
            if name == "pytest":
                junit_argument = next(
                    item for item in arguments if item.startswith("--junitxml=")
                )
                Path(junit_argument.split("=", 1)[1]).write_bytes(
                    b'<testsuite tests="5" failures="0" errors="0" skipped="0">'
                    b'<testcase classname="d0" name="source-only"/>'
                    b"</testsuite>"
                )

        def communicate(self, timeout=None):
            return (None, None)

        def kill(self) -> None:
            self.returncode = -9

    monkeypatch.setattr(GATE.subprocess, "Popen", FakeProcess)
    return observed


def _run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    mode: str = "pretag",
    failing_name: str | None = None,
) -> tuple[
    dict[str, object], Path, Path, list[dict[str, object]], list[tuple[str, ...]]
]:
    workspace, contract_path, _contract = _make_workspace(tmp_path)
    git_calls = _fake_git(monkeypatch, mode=mode)
    process_calls = _fake_processes(monkeypatch, failing_name=failing_name)
    receipt = (tmp_path / "evidence" / "d0-source.receipt.json").resolve()
    result = GATE.run_gate(
        workspace=workspace,
        contract=contract_path,
        receipt=receipt,
        mode=mode,
        _skip_platform_check=True,
        _skip_residency_check=True,
    )
    return result, receipt, workspace, process_calls, git_calls


@pytest.mark.skipif(os.name != "posix", reason="POSIX mode semantics required")
def test_workspace_fixture_modes_are_stable_under_restrictive_umask(
    tmp_path: Path,
) -> None:
    previous_umask = os.umask(0o077)
    try:
        workspace, _contract_path, _contract = _make_workspace(tmp_path)
    finally:
        os.umask(previous_umask)

    version_probe = GATE.CONTROL_PATHS["version_probe"]
    for path in (item for item in workspace.rglob("*") if item.is_file()):
        relative = path.relative_to(workspace).as_posix()
        expected = 0o755 if relative == version_probe else 0o644
        assert path.stat().st_mode & 0o777 == expected


@pytest.mark.skipif(os.name != "posix", reason="POSIX symlink semantics required")
def test_child_environment_uses_raw_symlinked_python_parent(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = tmp_path / "base" / "bin" / "python"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"#!/bin/sh\n")
    target.chmod(0o755)
    venv_bin = tmp_path / "venv" / "bin"
    venv_bin.mkdir(parents=True)
    symlinked_python = venv_bin / "python"
    symlinked_python.symlink_to(target)
    monkeypatch.setattr(GATE.sys, "executable", str(symlinked_python))

    temporary = tmp_path / "temporary"
    temporary.mkdir()
    environment = GATE._child_environment(temporary)

    assert environment["PATH"] == f"{venv_bin}:/usr/bin:/bin"
    assert Path(environment["PATH"].split(":", 1)[0]) != target.parent


def test_pass_receipt_is_canonical_exclusive_and_source_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, receipt, _workspace, _processes, _git = _run(tmp_path, monkeypatch)
    payload = receipt.read_bytes()
    assert payload == _canonical(json.loads(payload))
    assert json.loads(payload) == result
    assert result["schema"] == GATE.RECEIPT_SCHEMA
    assert result["version"] == 1
    assert result["status"] == "pass"
    assert result["outcome"] == "source-qualified"
    assert result["source_only"] is True
    assert result["authority"] == GATE.SOURCE_ONLY_AUTHORITY
    assert len(result["authority"]) == 14
    assert set(result["authority"].values()) == {False}
    assert result["contract"]["schema"] == GATE.CONTRACT_SCHEMA
    assert result["source_inventory"]["pre_post_equal"] is True
    assert result["repository"]["git_pre"] == result["repository"]["git_post"]
    for role in ("junit", "stdout", "stderr"):
        path = Path(result[role]["path"])
        assert path.is_file()
        assert GATE._sha256(path.read_bytes()) == result[role]["sha256"]

    with pytest.raises(GATE.SourceGateError, match="already exists"):
        GATE.run_gate(
            workspace=result["workspace"],
            contract=result["contract"]["path"],
            receipt=receipt,
            mode="pretag",
            _skip_platform_check=True,
            _skip_residency_check=True,
        )


def test_exact_fixed_commands_and_read_only_git_queries(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, _receipt, workspace, processes, git_calls = _run(
        tmp_path,
        monkeypatch,
    )
    assert [item["name"] for item in processes] == list(GATE.COMMAND_NAMES)
    assert [item["argv"] for item in processes] == [
        tuple(record["argv"]) for record in result["commands"]
    ]
    assert processes[0]["argv"] == GATE._ruff_argv("check")
    assert processes[1]["argv"] == GATE._ruff_argv("format")
    pytest_argv = processes[2]["argv"]
    assert pytest_argv[:4] == (GATE.sys.executable, "-B", "-m", "pytest")
    assert pytest_argv[-len(GATE.D0_TEST_FILES) :] == GATE.D0_TEST_FILES
    assert (
        "tests/test_experiment016_d0_source_receipt_verifier.py" in GATE.D0_TEST_FILES
    )
    assert "tests/test_experiment016_d0_source_controls.py" in GATE.D0_TEST_FILES
    assert "tools/verify_exp016_d0_source_receipt.py" in GATE.D0_SOURCE_FILES
    assert f"--rootdir={workspace}" in pytest_argv
    assert f"--confcutdir={workspace}" in pytest_argv
    assert "--noconftest" in pytest_argv
    assert all(item["kwargs"]["cwd"] == workspace for item in processes)
    assert all(item["kwargs"]["shell"] is False for item in processes)
    environments = [item["kwargs"]["env"] for item in processes]
    assert all(environment == environments[0] for environment in environments)
    assert set(environments[0]) == set(GATE.FIXED_ENVIRONMENT) | {
        "HOME",
        "PATH",
        "TMPDIR",
        "XDG_CACHE_HOME",
    }
    assert "PYTHONPATH" not in environments[0]
    assert "PYTEST_ADDOPTS" not in environments[0]
    assert environments[0]["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] == "1"
    assert ("status", "--porcelain=v1", "--untracked-files=all") in git_calls
    assert (
        "diff",
        "--name-status",
        "--no-renames",
        GATE.PARENT_G1S_COMMIT,
        "HEAD",
    ) in git_calls
    assert all(
        call[0]
        in {
            "cat-file",
            "diff",
            "merge-base",
            "remote",
            "rev-parse",
            "status",
            "tag",
        }
        for call in git_calls
    )
    child_tokens = {token.casefold() for item in processes for token in item["argv"]}
    assert child_tokens.isdisjoint(
        {
            "apptainer",
            "cslc",
            "cs_python",
            "csrun",
            "fabric_simulator",
        }
    )


def test_nonzero_check_retains_terminal_failure_receipt_and_streams(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, receipt, _workspace, processes, _git = _run(
        tmp_path,
        monkeypatch,
        failing_name="ruff-format-check",
    )
    assert result["status"] == "fail"
    assert result["outcome"] == "source-check-failed"
    assert receipt.is_file()
    assert [item["name"] for item in processes] == [
        "ruff-check",
        "ruff-format-check",
    ]
    assert result["commands"][-1]["returncode"] == 7
    assert Path(result["stdout"]["path"]).is_file()
    assert Path(result["stderr"]["path"]).is_file()
    assert result["authority"] == GATE.SOURCE_ONLY_AUTHORITY


def test_contract_schema_authority_and_canonicality_reject_fail_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace, contract_path, contract = _make_workspace(tmp_path)
    changed = copy.deepcopy(contract)
    changed["authority"]["compiler_observation"] = False
    _write(contract_path, _canonical(changed))
    _fake_git(monkeypatch, mode="pretag")
    _fake_processes(monkeypatch)
    receipt = (tmp_path / "evidence" / "bad-contract.receipt.json").resolve()
    result = GATE.run_gate(
        workspace=workspace,
        contract=contract_path,
        receipt=receipt,
        mode="pretag",
        _skip_platform_check=True,
        _skip_residency_check=True,
    )
    assert result["status"] == "fail"
    assert result["outcome"] == "source-gate-preflight-failed"
    assert result["commands"] == []
    assert "schema/version/authority differs" in result["errors"][0]["message"]
    assert receipt.is_file()

    workspace2, contract_path2, _contract2 = _make_workspace(tmp_path / "second")
    contract_path2.write_bytes(contract_path2.read_bytes().replace(b":", b": ", 1))
    receipt2 = (tmp_path / "second-evidence" / "noncanonical.receipt.json").resolve()
    result2 = GATE.run_gate(
        workspace=workspace2,
        contract=contract_path2,
        receipt=receipt2,
        mode="pretag",
        _skip_platform_check=True,
        _skip_residency_check=True,
    )
    assert result2["status"] == "fail"
    assert "not canonical" in result2["errors"][0]["message"]


def test_manifest_and_control_changes_are_rejected_before_children(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for index, target_kind in enumerate(("manifest", "control")):
        workspace, contract_path, _contract = _make_workspace(tmp_path / str(index))
        if target_kind == "manifest":
            target = _path(workspace, GATE.RUNNER_PATH)
        else:
            target = _path(workspace, GATE.CONTROL_PATHS["worker"])
        target.write_bytes(target.read_bytes() + b"# mutation\n")
        _fake_git(monkeypatch, mode="pretag")
        processes = _fake_processes(monkeypatch)
        receipt = (tmp_path / f"evidence-{index}" / "rejected.receipt.json").resolve()
        result = GATE.run_gate(
            workspace=workspace,
            contract=contract_path,
            receipt=receipt,
            mode="pretag",
            _skip_platform_check=True,
            _skip_residency_check=True,
        )
        assert result["status"] == "fail"
        assert processes == []
        assert receipt.is_file()
        if target_kind == "manifest":
            assert "manifest" in result["errors"][0]["message"]
        else:
            assert "control bytes or mode differ" in result["errors"][0]["message"]


def test_tag_mode_requires_one_annotated_source_tag(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, _receipt, _workspace, _processes, git_calls = _run(
        tmp_path,
        monkeypatch,
        mode="tag",
    )
    assert result["status"] == "pass"
    source = result["repository"]["git_pre"]
    assert source["exact_tags"] == [GATE.EXPECTED_SOURCE_TAG]
    assert source["source_tag_object"] == "3" * 40
    assert (
        "cat-file",
        "-t",
        f"refs/tags/{GATE.EXPECTED_SOURCE_TAG}",
    ) in git_calls


def test_fixed_selection_includes_every_d0_source_control() -> None:
    assert GATE.D0_TEST_FILES == (
        "tests/test_experiment016_d0_contract.py",
        "tests/test_experiment016_d0_runner.py",
        "tests/test_experiment016_d0_receipt_verifier.py",
        "tests/test_experiment016_d0_source_receipt_verifier.py",
        "tests/test_experiment016_d0_source_gate.py",
        "tests/test_experiment016_d0_source_controls.py",
    )
    assert set(GATE.CONTROL_PATHS) == {
        "g1l_collector",
        "g1l_contract",
        "g1l_frozen_contract",
        "g1l_verifier",
        "importer",
        "parser",
        "receipt_contract_module",
        "runner",
        "source_manifest_builder",
        "verifier",
        "version_probe",
        "worker",
    }
    assert "contract" not in GATE.CONTROL_PATHS
    assert GATE.SOURCE_ONLY_AUTHORITY == {name: False for name in GATE.D0_AUTHORITY}
    with pytest.raises(SystemExit):
        GATE._parse_args(
            [
                "--workspace",
                "/tmp/workspace",
                "--contract",
                "/tmp/contract",
                "--receipt",
                "/tmp/receipt",
                "--mode",
                "pretag",
                "--run",
                "anything",
            ]
        )


def test_git_subprocess_boundary_is_read_only_and_bounded(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed: dict[str, object] = {}

    def run(argv, **kwargs):
        observed["argv"] = tuple(argv)
        observed["kwargs"] = kwargs
        return SimpleNamespace(returncode=0, stdout=b"head\n", stderr=b"")

    monkeypatch.setattr(GATE.subprocess, "run", run)
    code, output = GATE._git_call(
        tmp_path,
        ("rev-parse", "--verify", "HEAD"),
    )
    assert code == 0
    assert output == "head\n"
    assert observed["argv"] == ("git", "rev-parse", "--verify", "HEAD")
    kwargs = observed["kwargs"]
    assert kwargs["cwd"] == tmp_path
    assert kwargs["stdin"] is subprocess.DEVNULL
    assert kwargs["stdout"] is subprocess.PIPE
    assert kwargs["stderr"] is subprocess.PIPE
    assert kwargs["shell"] is False
    assert kwargs["check"] is False
    assert kwargs["timeout"] == GATE.GIT_TIMEOUT_SECONDS
