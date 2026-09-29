from __future__ import annotations

import importlib
import importlib.util
import inspect
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_observation_supervisor_tests",
    EXPERIMENT / "__init__.py",
    submodule_search_locations=[str(EXPERIMENT)],
)
assert SPEC is not None and SPEC.loader is not None
WQ = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = WQ
SPEC.loader.exec_module(WQ)
SUPERVISOR = importlib.import_module(f"{SPEC.name}.observation_supervisor")
PRODUCTION_PARENT = importlib.import_module(f"{SPEC.name}.runtime_production_parent")
PRODUCTION_CHILD = importlib.import_module(f"{SPEC.name}.runtime_production_child")


def _limits(
    *,
    timeout_seconds: float = 2.0,
    max_stream_bytes: int = 1024,
    max_processes: int = 32,
) -> object:
    return SUPERVISOR.ResourceLimits(
        timeout_seconds=timeout_seconds,
        max_stream_bytes=max_stream_bytes,
        max_address_space_bytes=512 * 1024**2,
        max_file_bytes=16 * 1024**2,
        max_processes=max_processes,
        max_open_files=128,
    )


def _request(tmp_path: Path) -> object:
    workspace = tmp_path / "workspace"
    campaign = workspace / "observe-1"
    claim = tmp_path / "claims" / f"{'b' * 64}.claim"
    for path in (tmp_path / "repo", workspace, campaign, claim.parent):
        path.mkdir(exist_ok=True)
    return SUPERVISOR.ObservationRequest(
        nonce="a" * 64,
        campaign_id="b" * 64,
        run_name="observe-1",
        repo_root=os.path.normpath(str((tmp_path / "repo").resolve())),
        repo_commit="c" * 40,
        repo_tag="g0-v1",
        origin_url="ssh://example.invalid/wafer-qeq.git",
        workspace_root=os.path.normpath(str(workspace.resolve())),
        campaign_root=os.path.normpath(str(campaign.resolve())),
        claim_path=os.path.normpath(str(claim.resolve())),
        issued_unix_ns=1_800_000_000_000_000_000,
        expires_unix_ns=1_800_000_002_000_000_000,
        trust_roots_sha256="d" * 64,
        isolation_contract_sha256="e" * 64,
        limits=_limits(),
    )


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _git(
    executable: Path,
    repo: Path,
    *arguments: str,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [str(executable), "-C", str(repo), *arguments],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        timeout=10,
        env=env,
    )


def _initialized_git_repo(tmp_path: Path) -> tuple[Path, Path, str]:
    discovered = shutil.which("git")
    if discovered is None:
        pytest.skip("Git is unavailable")
    git = Path(discovered).resolve(strict=True)
    repo = tmp_path / "source"
    repo.mkdir()
    subprocess.run(
        [str(git), "init", "-q", str(repo)],
        check=True,
        timeout=10,
    )
    environment = dict(os.environ)
    environment.update(
        {
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_AUTHOR_NAME": "Observation Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Observation Test",
        }
    )
    (repo / "tracked.txt").write_text("sealed\n", encoding="utf-8")
    _git(git, repo, "add", "tracked.txt", env=environment)
    _git(git, repo, "commit", "-q", "-m", "seal", env=environment)
    _git(git, repo, "tag", "-a", "g0-v1", "-m", "g0", env=environment)
    _git(
        git,
        repo,
        "remote",
        "add",
        "origin",
        "ssh://example.invalid/wafer-qeq.git",
        env=environment,
    )
    commit = _git(git, repo, "rev-parse", "HEAD", env=environment).stdout
    return repo, git, commit.decode("ascii").strip()


def test_every_observation_and_production_gate_remains_false() -> None:
    assert SUPERVISOR.OBSERVATION_INVOCATION_READY is False
    assert SUPERVISOR.FD_PINNED_EXECUTION_READY is False
    assert SUPERVISOR.ISOLATION_CONTRACT_RUNTIME_PROOF_READY is False
    assert SUPERVISOR.REGISTERED_TRUST_ROOTS is None
    assert PRODUCTION_PARENT.PRODUCTION_RUNTIME_READY is False
    assert PRODUCTION_CHILD.PRODUCTION_RUNTIME_READY is False


def test_public_signature_has_no_command_or_authorization_injection() -> None:
    signature = inspect.signature(SUPERVISOR.run_observation_compile)
    assert tuple(signature.parameters) == (
        "repo_root",
        "workspace_root",
        "claim_root",
        "lock_root",
        "run_name",
        "expected_commit",
        "expected_tag",
        "expected_origin_url",
    )
    assert all(
        parameter.kind is inspect.Parameter.KEYWORD_ONLY
        for parameter in signature.parameters.values()
    )
    forbidden = {
        "argv",
        "command",
        "enabled",
        "environment",
        "runner",
        "authorization",
        "timing_eligible",
        "execution_eligible",
        "cmaddr",
        "cs_ip_addr",
    }
    assert forbidden.isdisjoint(signature.parameters)


def test_public_invocation_refuses_before_filesystem_or_spawn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("disabled public API crossed its first boundary")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(SUPERVISOR, "_verify_trust_roots", forbidden)
    expected = (
        SUPERVISOR.UnsupportedObservationPlatform
        if os.name != "posix"
        else SUPERVISOR.ObservationInvocationDisabled
    )
    with pytest.raises(expected):
        SUPERVISOR.run_observation_compile(
            repo_root="does-not-exist",
            workspace_root="must-not-exist",
            claim_root="must-not-exist",
            lock_root="must-not-exist",
            run_name="../attack",
            expected_commit="not-a-commit",
            expected_tag="../../attack",
            expected_origin_url="\n",
        )


def test_literal_environment_is_exact_and_rejects_endpoint_aliases() -> None:
    result = SUPERVISOR._literal_environment(
        {
            "PATH": "/attacker",
            "PYTHONPATH": "/attacker",
            "LD_PRELOAD": "/attacker.so",
            "UNRELATED": "ignored",
        }
    )
    assert result == SUPERVISOR._LITERAL_ENVIRONMENT
    assert "PYTHONPATH" not in result
    assert "LD_PRELOAD" not in result
    for name in (
        "CMADDR",
        "cmaddr",
        "CS_IP_ADDR",
        "ApptainerEnv_CMADDR",
        "SINGULARITYENV_cs_ip_addr",
    ):
        with pytest.raises(SUPERVISOR.UnsafeEnvironmentError):
            SUPERVISOR._literal_environment({name: "attacker"})


@pytest.mark.parametrize(
    "value",
    (
        "",
        ".",
        "..",
        "../escape",
        "a/b",
        r"a\b",
        " leading",
        "trailing ",
        "a\nb",
        "a\x00b",
        "a" * 129,
    ),
)
def test_adversarial_campaign_components_are_rejected(value: str) -> None:
    with pytest.raises(SUPERVISOR.UnsafePathError):
        SUPERVISOR._require_safe_run_name(value)


@pytest.mark.parametrize(
    "argv",
    (
        (),
        ("relative",),
        ("/bin/tool", ""),
        ("/bin/tool", "bad\x00arg"),
        ["/bin/tool"],
    ),
)
def test_argv_must_be_exact_absolute_bounded_and_shell_free(
    argv: object,
) -> None:
    with pytest.raises(SUPERVISOR.UnsafeArgvError):
        SUPERVISOR._validate_argv(argv)


def test_exact_regular_file_identity_detects_same_size_mutation(
    tmp_path: Path,
) -> None:
    target = tmp_path / "tool"
    target.write_bytes(b"original")
    identity = SUPERVISOR._identity_for_inert_test(target)
    SUPERVISOR._verify_regular_file_identity(identity)
    target.write_bytes(b"mutated!")
    with pytest.raises(SUPERVISOR.IdentityError):
        SUPERVISOR._verify_regular_file_identity(identity)


def test_exact_regular_file_identity_rejects_symlink_when_available(
    tmp_path: Path,
) -> None:
    target = tmp_path / "real"
    target.write_bytes(b"identity")
    link = tmp_path / "linked"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    direct = SUPERVISOR._identity_for_inert_test(target)
    linked = SUPERVISOR.RegularFileIdentity(
        path=os.path.normpath(str(link.absolute())),
        size_bytes=direct.size_bytes,
        sha256=direct.sha256,
    )
    with pytest.raises((SUPERVISOR.UnsafePathError, SUPERVISOR.IdentityError)):
        SUPERVISOR._verify_regular_file_identity(linked)


def test_external_isolation_contract_is_hash_bound_and_exact(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    launcher = tmp_path / "isolate"
    launcher.write_bytes(b"inert launcher fixture")
    launcher_identity = SUPERVISOR._identity_for_inert_test(launcher)
    contract = tmp_path / "contract.json"
    contract.write_bytes((EXPERIMENT / "isolation_contract_v2.json").read_bytes())
    contract_identity = SUPERVISOR._identity_for_inert_test(contract)

    def forbidden_reopen(_path: Path) -> bytes:
        raise AssertionError("contract pathname was reopened")

    with monkeypatch.context() as scoped:
        scoped.setattr(Path, "read_bytes", forbidden_reopen)
        parsed = SUPERVISOR._parse_development_isolation_contract(
            contract_identity,
            launcher_identity,
        )
    assert parsed.runtime_proof_present is False
    assert parsed.execution_eligible is False
    with pytest.raises(
        SUPERVISOR.IsolationContractError,
        match="not runtime proof",
    ):
        SUPERVISOR._validate_isolation_contract(
            contract_identity,
            launcher_identity,
        )

    weakened = json.loads(contract.read_bytes())
    weakened["gates"]["compile_operation_ready"] = True
    contract.write_bytes(_canonical(weakened))
    weakened_identity = SUPERVISOR._identity_for_inert_test(contract)
    with pytest.raises(SUPERVISOR.IsolationContractError):
        SUPERVISOR._parse_development_isolation_contract(
            weakened_identity,
            launcher_identity,
        )

    legacy = {
        "guarantees": {"network_egress_denied": True},
        "launcher_sha256": launcher_identity.sha256,
        "profile": SUPERVISOR.OBSERVATION_CLASSIFICATION,
        "schema": SUPERVISOR.LEGACY_ISOLATION_CONTRACT_SCHEMA,
        "version": 1,
    }
    contract.write_bytes(_canonical(legacy))
    legacy_identity = SUPERVISOR._identity_for_inert_test(contract)
    with pytest.raises(SUPERVISOR.IsolationContractError):
        SUPERVISOR._parse_development_isolation_contract(
            legacy_identity,
            launcher_identity,
        )


@pytest.mark.skipif(os.name != "posix", reason="POSIX rename race required")
def test_contract_path_mutation_during_descriptor_read_fails_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    launcher = tmp_path / "isolate"
    launcher.write_bytes(b"inert launcher fixture")
    launcher_identity = SUPERVISOR._identity_for_inert_test(launcher)
    contract = tmp_path / "contract.json"
    contract.write_bytes((EXPERIMENT / "isolation_contract_v2.json").read_bytes())
    contract_identity = SUPERVISOR._identity_for_inert_test(contract)
    contract_inode = contract.stat().st_ino
    original_read = os.read
    raced = False

    def race_path(descriptor: int, count: int) -> bytes:
        nonlocal raced
        chunk = original_read(descriptor, count)
        if not raced and chunk and os.fstat(descriptor).st_ino == contract_inode:
            raced = True
            contract.rename(tmp_path / "contract.original")
            contract.write_bytes(b"{}")
        return chunk

    monkeypatch.setattr(SUPERVISOR.os, "read", race_path)
    with pytest.raises(SUPERVISOR.IdentityError):
        SUPERVISOR._parse_development_isolation_contract(
            contract_identity,
            launcher_identity,
        )
    assert raced is True


def test_diagnostic_is_canonical_request_bound_and_never_eligible(
    tmp_path: Path,
) -> None:
    request = _request(tmp_path)
    result = SUPERVISOR.SupervisedProcessResult(
        returncode=0,
        stdout=b"ok\n",
        stderr=b"",
        duration_ns=123,
    )
    diagnostic = SUPERVISOR._diagnostic_for_result(request, result)
    payload = diagnostic.to_bytes()
    parsed = SUPERVISOR.ObservationDiagnostic.from_bytes(
        payload,
        expected_nonce=request.nonce,
        expected_request_sha256=SUPERVISOR._sha256_bytes(request.to_bytes()),
    )
    assert parsed == diagnostic
    mapping = json.loads(payload)
    assert mapping["classification"] == "development-observation-only"
    for name in (
        "compiler_trusted",
        "execution_eligible",
        "independently_audited",
        "production_eligible",
        "simulator_launch_authorized",
        "timing_eligible",
        "wse_launch_authorized",
    ):
        assert mapping[name] is False

    mapping["execution_eligible"] = True
    with pytest.raises(SUPERVISOR.DiagnosticError):
        SUPERVISOR.ObservationDiagnostic.from_bytes(
            _canonical(mapping),
            expected_nonce=request.nonce,
            expected_request_sha256=SUPERVISOR._sha256_bytes(request.to_bytes()),
        )
    with pytest.raises(SUPERVISOR.DiagnosticError):
        SUPERVISOR.ObservationDiagnostic.from_bytes(
            payload,
            expected_nonce="f" * 64,
            expected_request_sha256=SUPERVISOR._sha256_bytes(request.to_bytes()),
        )


def test_supervisor_is_explicitly_unrunnable_on_non_posix(
    tmp_path: Path,
) -> None:
    if os.name == "posix":
        pytest.skip("non-POSIX fail-closed assertion")
    with pytest.raises(SUPERVISOR.UnsupportedObservationPlatform):
        SUPERVISOR._run_supervised(
            (sys.executable, "-c", "pass"),
            cwd=tmp_path,
            environment=os.environ,
            limits=_limits(),
        )


def test_nested_custody_roots_are_rejected() -> None:
    repo = Path("/safe/repo")
    workspace = repo / "workspace"
    claims = Path("/safe/claims")
    with pytest.raises(SUPERVISOR.UnsafePathError):
        SUPERVISOR._require_pairwise_disjoint_roots(
            repo_root=repo,
            workspace_root=workspace,
            claim_root=claims,
        )
    with pytest.raises(SUPERVISOR.UnsafePathError):
        SUPERVISOR._require_pairwise_disjoint_roots(
            repo_root=repo,
            workspace_root=claims,
            claim_root=claims / "nested",
        )


@pytest.mark.skipif(os.name != "posix", reason="POSIX ownership required")
def test_writable_custody_root_must_be_private_current_uid(
    tmp_path: Path,
) -> None:
    unsafe = tmp_path / "unsafe"
    unsafe.mkdir(mode=0o755)
    unsafe.chmod(0o755)
    with pytest.raises(SUPERVISOR.UnsafePathError):
        SUPERVISOR._canonical_private_directory(unsafe, "unsafe")
    unsafe.chmod(0o700)
    assert (
        SUPERVISOR._canonical_private_directory(
            unsafe,
            "unsafe",
        )
        == unsafe.resolve()
    )


@pytest.mark.skipif(os.name != "posix", reason="POSIX custody required")
def test_campaign_is_fresh_exclusive_and_replay_denied(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    workspace = tmp_path / "workspace"
    claims = tmp_path / "claims"
    for path in (repo, workspace, claims):
        path.mkdir()
    workspace.chmod(0o700)
    claims.chmod(0o700)
    arguments = {
        "repo_root": repo,
        "workspace_root": workspace,
        "claim_root": claims,
        "run_name": "observe-g0",
        "repo_commit": "a" * 40,
        "repo_tag": "g0-v1",
        "origin_url": "ssh://example.invalid/wafer-qeq.git",
        "trust_roots_sha256": "b" * 64,
        "isolation_contract_sha256": "c" * 64,
        "limits": _limits(),
        "now_unix_ns": 1_800_000_000_000_000_000,
        "nonce": "d" * 64,
    }
    admission = SUPERVISOR._prepare_campaign(**arguments)
    assert admission.request_path.is_file()
    assert admission.claim_path.is_file()
    assert sorted(path.name for path in admission.campaign_root.iterdir()) == [
        "home",
        "output",
        "request.json",
        "tmp",
    ]
    assert admission.request_sha256 == SUPERVISOR._sha256_bytes(
        admission.request_path.read_bytes()
    )
    with pytest.raises(SUPERVISOR.CampaignReplayError):
        SUPERVISOR._prepare_campaign(**arguments)


@pytest.mark.skipif(os.name != "posix", reason="POSIX flock required")
def test_cooperative_host_lock_refuses_a_second_owner(tmp_path: Path) -> None:
    lock_root = tmp_path / "locks"
    lock_root.mkdir()
    lock_root.chmod(0o700)
    first = SUPERVISOR.CooperativeHostLock.acquire(
        lock_root=lock_root,
        owner="campaign-one",
    )
    try:
        with pytest.raises(SUPERVISOR.CooperativeLockError):
            SUPERVISOR.CooperativeHostLock.acquire(
                lock_root=lock_root,
                owner="campaign-two",
            )
    finally:
        first.release()
    with SUPERVISOR.CooperativeHostLock.acquire(
        lock_root=lock_root,
        owner="campaign-two",
    ):
        assert (lock_root / "compiler-simulator.lock").is_file()


@pytest.mark.skipif(os.name != "posix", reason="POSIX hardlinks required")
def test_host_lock_rejects_attacker_hardlink_without_mutating_target(
    tmp_path: Path,
) -> None:
    lock_root = tmp_path / "locks"
    lock_root.mkdir()
    lock_root.chmod(0o700)
    target = tmp_path / "victim"
    target.write_bytes(b"do-not-truncate")
    target.chmod(0o600)
    os.link(target, lock_root / "compiler-simulator.lock")
    with pytest.raises(SUPERVISOR.CooperativeLockError):
        SUPERVISOR.CooperativeHostLock.acquire(
            lock_root=lock_root,
            owner="campaign",
        )
    assert target.read_bytes() == b"do-not-truncate"


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups required")
def test_inert_supervisor_accepts_bounded_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import resource

    observed_rlimits: list[tuple[int, tuple[int, int]]] = []
    with monkeypatch.context() as scoped:
        scoped.setattr(
            resource,
            "setrlimit",
            lambda kind, values: observed_rlimits.append((kind, values)),
        )
        SUPERVISOR._set_child_rlimits(_limits(max_processes=1))
    observed_kinds = {kind for kind, _values in observed_rlimits}
    assert {
        resource.RLIMIT_CORE,
        resource.RLIMIT_AS,
        resource.RLIMIT_FSIZE,
        resource.RLIMIT_NOFILE,
        resource.RLIMIT_CPU,
    }.issubset(observed_kinds)
    if hasattr(resource, "RLIMIT_NPROC"):
        assert resource.RLIMIT_NPROC not in observed_kinds

    executable = os.path.normpath(str(Path(sys.executable).resolve()))
    result = SUPERVISOR._run_supervised(
        (executable, "-c", "print('ok')"),
        cwd=tmp_path,
        environment=os.environ,
        limits=_limits(),
    )
    assert result.returncode == 0
    assert result.stdout == b"ok\n"
    assert result.stderr == b""
    assert result.execution_evidence_eligible is False
    assert result.timing_eligible is False


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups required")
def test_output_flood_terminates_the_complete_group(tmp_path: Path) -> None:
    executable = os.path.normpath(str(Path(sys.executable).resolve()))
    pid_path = tmp_path / "leader.pid"
    code = (
        "import os,sys,time;"
        f"open({str(pid_path)!r},'w').write(str(os.getpid()));"
        "sys.stdout.write('x'*8192);sys.stdout.flush();time.sleep(30)"
    )
    with pytest.raises(SUPERVISOR.ChildOutputLimitError):
        SUPERVISOR._run_supervised(
            (executable, "-c", code),
            cwd=tmp_path,
            environment=os.environ,
            limits=_limits(max_stream_bytes=1024),
        )
    process_group = int(pid_path.read_text(encoding="utf-8"))
    assert SUPERVISOR._posix_group_exists(process_group) is False
    with pytest.raises(ProcessLookupError):
        os.kill(process_group, 0)
    with pytest.raises(ProcessLookupError):
        os.killpg(process_group, 0)


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups required")
def test_total_deadline_kills_a_stubborn_child(tmp_path: Path) -> None:
    executable = os.path.normpath(str(Path(sys.executable).resolve()))
    pid_path = tmp_path / "leader.pid"
    code = (
        "import os,signal,time;"
        f"open({str(pid_path)!r},'w').write(str(os.getpid()));"
        "signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(30)"
    )
    started = time.monotonic()
    with pytest.raises(SUPERVISOR.ChildTimeoutError):
        SUPERVISOR._run_supervised(
            (executable, "-c", code),
            cwd=tmp_path,
            environment=os.environ,
            limits=_limits(timeout_seconds=0.3),
        )
    assert time.monotonic() - started < 1.5
    process_group = int(pid_path.read_text(encoding="utf-8"))
    assert SUPERVISOR._posix_group_exists(process_group) is False
    with pytest.raises(ProcessLookupError):
        os.kill(process_group, 0)


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups required")
def test_descendant_holding_pipes_cannot_extend_deadline(tmp_path: Path) -> None:
    executable = os.path.normpath(str(Path(sys.executable).resolve()))
    pid_path = tmp_path / "leader.pid"
    descendant_pid_path = tmp_path / "descendant.pid"
    code = (
        "import os,subprocess,sys;"
        f"open({str(pid_path)!r},'w').write(str(os.getpid()));"
        "child=subprocess.Popen([sys.executable,'-c',"
        "'import signal,time;"
        "signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(30)']);"
        f"open({str(descendant_pid_path)!r},'w').write(str(child.pid))"
    )
    started = time.monotonic()
    try:
        result = SUPERVISOR._run_supervised(
            (executable, "-c", code),
            cwd=tmp_path,
            environment=os.environ,
            limits=_limits(timeout_seconds=0.3, max_processes=1),
        )
    except SUPERVISOR.ChildTimeoutError:
        pass
    else:
        pytest.fail(
            "descendant holder returned without a timeout: "
            f"returncode={result.returncode}, stderr={result.stderr!r}"
        )
    assert time.monotonic() - started < 1.5
    process_group = int(pid_path.read_text(encoding="utf-8"))
    descendant_pid = int(descendant_pid_path.read_text(encoding="utf-8"))
    assert descendant_pid != process_group
    assert SUPERVISOR._posix_group_exists(process_group) is False
    with pytest.raises(ProcessLookupError):
        os.killpg(process_group, 0)
    with pytest.raises(ProcessLookupError):
        os.kill(descendant_pid, 0)


@pytest.mark.skipif(os.name != "posix", reason="POSIX Git custody required")
def test_git_preflight_rejects_repository_without_head(tmp_path: Path) -> None:
    discovered = shutil.which("git")
    if discovered is None:
        pytest.skip("Git is unavailable")
    git = Path(discovered).resolve(strict=True)
    repo = tmp_path / "source"
    repo.mkdir()
    subprocess.run(
        [str(git), "init", "-q", str(repo)],
        check=True,
        timeout=10,
    )
    identity = SUPERVISOR._identity_for_inert_test(git)
    with pytest.raises(SUPERVISOR.GitStateError):
        SUPERVISOR._verify_clean_git_repository(
            repo_root=repo,
            git=identity,
            expected_commit="a" * 40,
            expected_tag="g0-v1",
            expected_origin_url="ssh://example.invalid/wafer-qeq.git",
        )


@pytest.mark.skipif(os.name != "posix", reason="POSIX Git custody required")
def test_git_preflight_accepts_exact_seal_then_rejects_dirty_tree(
    tmp_path: Path,
) -> None:
    repo, git, commit = _initialized_git_repo(tmp_path)
    identity = SUPERVISOR._identity_for_inert_test(git)
    result = SUPERVISOR._verify_clean_git_repository(
        repo_root=repo,
        git=identity,
        expected_commit=commit,
        expected_tag="g0-v1",
        expected_origin_url="ssh://example.invalid/wafer-qeq.git",
    )
    assert result == repo.resolve()
    (repo / "untracked.txt").write_text("dirty\n", encoding="utf-8")
    with pytest.raises(SUPERVISOR.GitStateError):
        SUPERVISOR._verify_clean_git_repository(
            repo_root=repo,
            git=identity,
            expected_commit=commit,
            expected_tag="g0-v1",
            expected_origin_url="ssh://example.invalid/wafer-qeq.git",
        )


def test_source_contains_no_compiler_or_simulator_launch_path() -> None:
    source = (EXPERIMENT / "observation_supervisor.py").read_text(encoding="utf-8")
    assert "compile_development import" not in source
    assert "runtime_untimed import" not in source
    assert "SdkRuntime" not in source
    assert "FabricSimulation" not in source
