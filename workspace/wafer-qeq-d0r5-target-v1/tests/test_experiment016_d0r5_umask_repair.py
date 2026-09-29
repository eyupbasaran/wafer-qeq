"""Focused compiler-free regressions for the D0R5 permission repair."""

from __future__ import annotations

import ast
import importlib.util
import os
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "tools/run_exp016_d0r5_target_compile_v1.py"
VERIFIER_PATH = ROOT / "tools/verify_exp016_d0r5_target_compile_receipt_v1.py"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r5_umask_runner",
    RUNNER_PATH,
)
assert SPEC is not None and SPEC.loader is not None
RUNNER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RUNNER
SPEC.loader.exec_module(RUNNER)
VERIFIER_SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r5_umask_verifier",
    VERIFIER_PATH,
)
assert VERIFIER_SPEC is not None and VERIFIER_SPEC.loader is not None
VERIFIER = importlib.util.module_from_spec(VERIFIER_SPEC)
sys.modules[VERIFIER_SPEC.name] = VERIFIER
VERIFIER_SPEC.loader.exec_module(VERIFIER)


def test_exact_inherited_0077_is_accepted_without_rewriting_it_twice(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[int] = []

    def fake_umask(mask: int) -> int:
        calls.append(mask)
        return 0o077

    monkeypatch.setattr(RUNNER.os, "umask", fake_umask)
    RUNNER._validate_effective_umask()
    assert calls == [0o077]


@pytest.mark.parametrize("inherited", [0o000, 0o002, 0o022])
def test_insecure_inherited_mask_is_specific_nonconsuming_preclaim_failure(
    monkeypatch: pytest.MonkeyPatch,
    inherited: int,
) -> None:
    events: list[object] = []

    def fake_umask(mask: int) -> int:
        events.append(("umask", mask))
        return inherited

    def forbidden_lock(_path: Path) -> object:
        pytest.fail("readiness lock must not be acquired after umask mismatch")

    hooks = SimpleNamespace(
        platform_ok=lambda: True,
        acquire_lock=forbidden_lock,
        create_attempt=lambda *_args: pytest.fail("claim must not be created"),
        readiness_under_lock=lambda *_args: pytest.fail("readiness must not run"),
        process_runner=lambda *_args: pytest.fail("compiler must not run"),
    )
    monkeypatch.setattr(RUNNER, "_default_hooks", lambda: hooks)
    monkeypatch.setattr(RUNNER.os, "umask", fake_umask)

    result = RUNNER.run_target_compile_probe()
    assert isinstance(result, RUNNER.PreclaimFailureResult)
    assert result.record["error"] == {
        "code": "runner-umask-mismatch",
        "message": "runner effective umask differs",
        "step": "environment",
    }
    assert result.record["attempt_consumed"] is False
    assert result.record["campaign_created"] is False
    assert result.record["launch_counts"] == {
        "child_process": 0,
        "compiler": 0,
        "runtime": 0,
        "simulator": 0,
        "version_probe": 0,
        "wse": 0,
    }
    assert events == [("umask", 0o077)]


def test_bounded_child_receives_exact_0077_without_launching_a_toolchain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed: dict[str, object] = {}

    def fail_before_launch(*args: object, **kwargs: object) -> object:
        observed["args"] = args
        observed["kwargs"] = kwargs
        raise OSError("synthetic compiler-free Popen boundary")

    monkeypatch.setattr(RUNNER.subprocess, "Popen", fail_before_launch)
    result = RUNNER._run_bounded_process(
        ("/synthetic/not-executed",),
        tmp_path,
        1,
        1024,
        {"PATH": "/usr/bin:/bin"},
    )
    assert result.exit_status is None
    assert observed["kwargs"]["umask"] == 0o077  # type: ignore[index]
    assert observed["kwargs"]["shell"] is False  # type: ignore[index]


@pytest.mark.skipif(os.name != "posix", reason="POSIX mode semantics required")
def test_posix_child_fixture_creates_0700_and_0600_from_default_requests(
    tmp_path: Path,
) -> None:
    script = (
        "import os, pathlib, sys; "
        "root=pathlib.Path(sys.argv[1]); "
        "(root/'created-dir').mkdir(mode=0o777); "
        "fd=os.open(root/'created-file', os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o666); "
        "os.write(fd,b'x'); os.close(fd)"
    )
    completed = subprocess.run(
        [sys.executable, "-I", "-B", "-c", script, str(tmp_path)],
        capture_output=True,
        check=False,
        stdin=subprocess.DEVNULL,
        shell=False,
        umask=RUNNER.REQUIRED_UMASK,
    )
    assert completed.returncode == 0, completed.stderr.decode(errors="replace")
    assert stat.S_IMODE((tmp_path / "created-dir").stat().st_mode) == 0o700
    assert stat.S_IMODE((tmp_path / "created-file").stat().st_mode) == 0o600


def _secure_workspace(tmp_path: Path) -> object:
    source = tmp_path / "source"
    source.mkdir(mode=0o700)
    out = source / "out"
    out.mkdir(mode=0o700)
    nested = out / "bin"
    nested.mkdir(mode=0o700)
    artifact = nested / "out_0_0.elf"
    artifact.write_bytes(b"ELF")
    if os.name == "posix":
        source.chmod(0o700)
        out.chmod(0o700)
        nested.chmod(0o700)
        artifact.chmod(0o600)
        descriptor = os.open(source, RUNNER._directory_flags())
    else:
        descriptor = None
    return RUNNER.Workspace(
        path=source,
        protocol_path="/campaign/source",
        descriptor=descriptor,
        source_records=[],
        identity=None,
    )


@pytest.mark.skipif(os.name != "posix", reason="POSIX mode semantics required")
def test_output_inventory_accepts_0700_directories_and_0600_files(
    tmp_path: Path,
) -> None:
    workspace = _secure_workspace(tmp_path)
    try:
        inventory = RUNNER._output_inventory(workspace)
    finally:
        workspace.close()
    assert inventory["exists"] is True
    assert inventory["root"]["mode_octal"] == "0700"
    assert inventory["directories"] == [{"mode_octal": "0700", "path": "bin"}]
    assert inventory["files"][0]["mode_octal"] == "0600"
    assert inventory["files"][0]["path"] == "bin/out_0_0.elf"


@pytest.mark.skipif(os.name != "posix", reason="POSIX mode semantics required")
@pytest.mark.parametrize("unsafe", ["root", "nested", "file"])
def test_output_inventory_rejects_group_writable_root_nested_and_file(
    tmp_path: Path,
    unsafe: str,
) -> None:
    workspace = _secure_workspace(tmp_path)
    target = {
        "root": workspace.path / "out",
        "nested": workspace.path / "out/bin",
        "file": workspace.path / "out/bin/out_0_0.elf",
    }[unsafe]
    target.chmod(0o775 if unsafe != "file" else 0o664)
    try:
        with pytest.raises(RUNNER.ProbeError) as captured:
            RUNNER._output_inventory(workspace)
    finally:
        workspace.close()
    assert captured.value.code in {
        "file-writable-by-others",
        "output-writable-by-others",
    }


def test_compiler_output_path_has_no_post_compile_chmod_repair() -> None:
    tree = ast.parse(RUNNER_PATH.read_text(encoding="utf-8"), filename=str(RUNNER_PATH))
    protected = {
        "_output_inventory_path",
        "_output_inventory",
        "_run_claimed_target_compile",
    }
    functions = {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name in protected
    }
    assert set(functions) == protected
    for name, function in functions.items():
        permission_mutators = [
            node
            for node in ast.walk(function)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"chmod", "fchmod"}
        ]
        assert permission_mutators == [], f"{name} normalizes compiler output modes"


def _secure_output_record() -> dict[str, object]:
    core = {
        "directories": [{"mode_octal": "0700", "path": "bin"}],
        "files": [
            {
                "mode_octal": "0600",
                "path": "bin/out_0_0.elf",
                "sha256": "a" * 64,
                "size_bytes": 3,
            }
        ],
    }
    return {
        **core,
        "entry_count": 2,
        "exists": True,
        "root": {
            "device": 1,
            "inode": 2,
            "mode_octal": "0700",
            "path": f"{VERIFIER.CAMPAIGN_ROOT_TEXT}/source/out",
            "uid": 1000,
        },
        "total_bytes": 3,
        "tree_sha256": RUNNER._sha(RUNNER._canonical(core)),
    }


def test_receipt_and_independent_verifier_accept_secure_output_modes() -> None:
    output = _secure_output_record()
    assert RUNNER._receipt_output(
        output,
        campaign_root=VERIFIER.CAMPAIGN_ROOT_TEXT,
    ) == output
    assert VERIFIER._validate_output(output) == output


@pytest.mark.parametrize("unsafe", ["root", "nested", "file"])
def test_receipt_and_independent_verifier_reject_unsafe_recorded_modes(
    unsafe: str,
) -> None:
    output = _secure_output_record()
    if unsafe == "root":
        output["root"]["mode_octal"] = "0775"  # type: ignore[index]
    elif unsafe == "nested":
        output["directories"][0]["mode_octal"] = "0775"  # type: ignore[index]
    else:
        output["files"][0]["mode_octal"] = "0664"  # type: ignore[index]
    core = {"directories": output["directories"], "files": output["files"]}
    output["tree_sha256"] = RUNNER._sha(RUNNER._canonical(core))
    with pytest.raises(RUNNER.ProbeError):
        RUNNER._receipt_output(output, campaign_root=VERIFIER.CAMPAIGN_ROOT_TEXT)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER._validate_output(output)


def test_umask_is_bound_by_plan_not_encoded_as_an_environment_variable() -> None:
    assert RUNNER.ENVIRONMENT_POLICY["umask"] == RUNNER.UMASK_POLICY
    assert RUNNER.UMASK_POLICY["post_compile_permission_normalization"] is False
    assert RUNNER.UMASK_POLICY["umask_not_environment_encoded"] is True
    for environment in (
        RUNNER.RUNNER_STARTUP_ENVIRONMENT,
        RUNNER.TARGET_ENVIRONMENT_LITERAL,
        RUNNER.TRANSPORT_ENVIRONMENT,
    ):
        assert not any("UMASK" in key.upper() for key in environment)
