"""Synthetic-only tests for the external Experiment 017 package anchor."""

from __future__ import annotations

import ast
from collections.abc import Callable
from dataclasses import dataclass, field, replace
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from tools import verify_experiment017_causal_external_anchor_v1 as anchor_module
from tools.verify_experiment017_causal_external_anchor_v1 import (
    ANCHOR_SCHEMA,
    EXTERNAL_ANCHOR_TEST_RELATIVE_PATH,
    OPTIMALITY_CERTIFIER_RELATIVE_PATH,
    OPTIMALITY_CERTIFIER_TEST_RELATIVE_PATH,
    PACKAGE_SCHEMA,
    SHARD_VERIFIER_RELATIVE_PATH,
    SHARD_VERIFIER_TEST_RELATIVE_PATH,
    VERIFICATION_CHECKS,
    VERIFIER_RELATIVE_PATH,
    ExternalAnchorError,
    ExternalAnchorLayout,
    GitCommandResult,
    anchor_candidate_bytes,
    canonical_json_bytes,
    git_blob_sha1,
    sha256_bytes,
    sha256_record,
    verify_external_anchor,
)


RECORD_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"
SYNTHETIC_URL = "file:///synthetic/wafer-qeq.git"
CANONICAL_GITHUB_URL = "https://github.com/example/wafer-qeq.git"


def _write(root: Path, relative: str, raw: bytes) -> Path:
    path = root / Path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def _synthetic_url_validator(value: str) -> str:
    if value != SYNTHETIC_URL:
        raise ExternalAnchorError("unexpected synthetic remote")
    return value


@dataclass(slots=True)
class _SyntheticGit:
    root: Path
    package_relative: str
    package_raw: bytes
    repository_url: str = SYNTHETIC_URL
    commit: str = "1" * 40
    object_format: str = "sha1"
    head: str | None = None
    top_level: Path | None = None
    tracked_status: bytes = b""
    rewrite_returncode: int = 1
    rewrite_stdout: bytes = b""
    remote_commit: str | None = None
    remote_ref_override: str | None = None
    remote_extra_line: bool = False
    tree_mode: str = "100644"
    tree_object_sha1: str | None = None
    committed_package_raw: bytes | None = None
    mutate_on_second_remote: Callable[[], None] | None = None
    calls: list[tuple[str, ...]] = field(default_factory=list)
    remote_calls: int = 0

    def __call__(self, arguments: tuple[str, ...]) -> GitCommandResult:
        self.calls.append(arguments)
        if arguments == ("rev-parse", "--show-toplevel"):
            top = self.root if self.top_level is None else self.top_level
            return GitCommandResult(0, f"{top.resolve()}\n".encode("ascii"), b"")
        if arguments == ("rev-parse", "--show-object-format"):
            return GitCommandResult(0, f"{self.object_format}\n".encode("ascii"), b"")
        if arguments == ("rev-parse", "--verify", "HEAD^{commit}"):
            head = self.commit if self.head is None else self.head
            return GitCommandResult(0, f"{head}\n".encode("ascii"), b"")
        if arguments == ("status", "--porcelain=v1", "--untracked-files=no"):
            return GitCommandResult(0, self.tracked_status, b"")
        if arguments == (
            "config",
            "--local",
            "--name-only",
            "--get-regexp",
            "^url\\.",
        ):
            return GitCommandResult(
                self.rewrite_returncode,
                self.rewrite_stdout,
                b"",
            )
        if arguments == (
            "config",
            "--local",
            "--get-all",
            "remote.origin.url",
        ):
            return GitCommandResult(
                0,
                f"{self.repository_url}\n".encode("ascii"),
                b"",
            )
        if arguments[:3] == ("ls-remote", "--refs", "--exit-code"):
            self.remote_calls += 1
            if self.remote_calls == 2 and self.mutate_on_second_remote is not None:
                self.mutate_on_second_remote()
            requested_ref = arguments[4]
            retained_ref = (
                requested_ref
                if self.remote_ref_override is None
                else self.remote_ref_override
            )
            retained_commit = (
                self.commit if self.remote_commit is None else self.remote_commit
            )
            raw = f"{retained_commit}\t{retained_ref}\n".encode("ascii")
            if self.remote_extra_line:
                raw += f"{retained_commit}\trefs/tags/extra\n".encode("ascii")
            return GitCommandResult(0, raw, b"")
        if arguments[:2] == ("ls-tree", "-z"):
            object_sha1 = (
                git_blob_sha1(self.package_raw)
                if self.tree_object_sha1 is None
                else self.tree_object_sha1
            )
            raw = (
                f"{self.tree_mode} blob {object_sha1}\t{self.package_relative}\0"
            ).encode("utf-8")
            return GitCommandResult(0, raw, b"")
        if arguments[:2] == ("cat-file", "blob"):
            raw = (
                self.package_raw
                if self.committed_package_raw is None
                else self.committed_package_raw
            )
            return GitCommandResult(0, raw, b"")
        raise AssertionError(f"unexpected Git command: {arguments!r}")


@dataclass(frozen=True, slots=True)
class _SyntheticAnchor:
    layout: ExternalAnchorLayout
    git: _SyntheticGit
    component_paths: dict[str, str]


def _synthetic_anchor(
    tmp_path: Path,
    *,
    repository_url: str = SYNTHETIC_URL,
) -> _SyntheticAnchor:
    anchor_relative = "retained/external-anchor.json"
    package_relative = "retained/execution-package.json"
    layout = ExternalAnchorLayout(
        root=tmp_path,
        anchor_relative_path=anchor_relative,
        package_receipt_relative_path=package_relative,
        verifier_relative_path=VERIFIER_RELATIVE_PATH,
    )
    component_paths = {
        "campaign-driver": "tools/run_experiment017_primary_sham_causal_campaign.py",
        "campaign-driver-tests": (
            "tests/test_experiment017_primary_sham_causal_campaign.py"
        ),
        "aggregate-tool": (
            "tools/aggregate_experiment017_primary_sham_causal_followups.py"
        ),
        "aggregate-tool-tests": (
            "tests/test_experiment017_primary_sham_causal_aggregate.py"
        ),
        "replay-verifier": (
            "tools/verify_experiment017_primary_sham_causal_replays.py"
        ),
        "replay-verifier-tests": (
            "tests/test_experiment017_primary_sham_causal_replay.py"
        ),
        "causal-shard-verifier": SHARD_VERIFIER_RELATIVE_PATH,
        "causal-shard-verifier-tests": SHARD_VERIFIER_TEST_RELATIVE_PATH,
        "restricted-fixed-state-optimality-certifier": (
            OPTIMALITY_CERTIFIER_RELATIVE_PATH
        ),
        "restricted-fixed-state-optimality-certifier-tests": (
            OPTIMALITY_CERTIFIER_TEST_RELATIVE_PATH
        ),
        "external-anchor-verifier": VERIFIER_RELATIVE_PATH,
        "external-anchor-verifier-tests": EXTERNAL_ANCHOR_TEST_RELATIVE_PATH,
        "execution-package-verifier": (
            "tools/verify_experiment017_causal_execution_package_v1.py"
        ),
        "execution-package-verifier-tests": (
            "tests/test_experiment017_causal_execution_package_v1.py"
        ),
    }
    files = []
    for role, relative in component_paths.items():
        raw = f"# synthetic {role}\n".encode("ascii")
        _write(tmp_path, relative, raw)
        files.append(
            {
                "byte_count": len(raw),
                "path": relative,
                "role": role,
                "sha256": sha256_bytes(raw),
            }
        )
    source_body = {
        "file_count": len(files),
        "files": files,
        "receipt_path_excluded": package_relative,
        "runner_execution_source_closure_file_count": 65,
        "runner_execution_source_closure_sha256": "2" * 64,
        "schema": (
            "waferqeq.experiment017-primary-sham-causal-execution-package-"
            "source-binding"
        ),
        "version": 1,
    }
    source_binding = {
        **source_body,
        "source_binding_sha256": sha256_record(source_body),
        "source_binding_sha256_scope": (
            "sha256-of-canonical-phase3-files-plus-runner-closure-v1"
        ),
    }
    record = {
        "checks": {},
        "claim_boundary": {},
        "designs": [],
        "deterministic_runtime_environment": {},
        "execution_census": {},
        "mint_time_causal_outcome_census": {},
        "package_source_binding": source_binding,
        "protocol": {},
        "protocol_m_preflight_receipt": {},
        "protocol_verification_receipt": {},
        "runner": {},
        "schema": PACKAGE_SCHEMA,
        "self_hash_security_scope": "integrity-not-authenticity-v1",
        "status": "outcome-free-causal-execution-package-sealed",
        "version": 1,
    }
    package_raw = (
        canonical_json_bytes(
            {
                "record": record,
                "record_sha256": sha256_record(record),
                "record_sha256_scope": RECORD_SCOPE,
            }
        )
        + b"\n"
    )
    _write(tmp_path, package_relative, package_raw)
    git = _SyntheticGit(
        root=tmp_path,
        package_relative=package_relative,
        package_raw=package_raw,
        repository_url=repository_url,
    )
    return _SyntheticAnchor(
        layout=layout,
        git=git,
        component_paths=component_paths,
    )


def _candidate(package: _SyntheticAnchor) -> bytes:
    return anchor_candidate_bytes(
        layout=package.layout,
        git_runner=package.git,
        repository_url_validator=_synthetic_url_validator,
    )


def _retain_candidate(package: _SyntheticAnchor) -> bytes:
    raw = _candidate(package)
    _write(package.layout.root, package.layout.anchor_relative_path, raw)
    return raw


def test_clean_candidate_and_verification_are_exact_and_read_only(
    tmp_path: Path,
) -> None:
    package = _synthetic_anchor(tmp_path)
    raw = _retain_candidate(package)
    envelope = json.loads(raw.decode("ascii"))

    assert canonical_json_bytes(envelope) + b"\n" == raw
    assert envelope["record"]["schema"] == ANCHOR_SCHEMA
    assert envelope["record"]["external_git"]["repository_url"] == SYNTHETIC_URL
    assert envelope["record"]["external_git"]["ref"] == (
        anchor_module.TAG_PREFIX + sha256_bytes(package.git.package_raw)
    )

    summary = verify_external_anchor(
        package.layout.anchor_path,
        layout=package.layout,
        git_runner=package.git,
        repository_url_validator=_synthetic_url_validator,
    )
    assert summary == {
        "anchor_file_sha256": sha256_bytes(raw),
        "anchor_record_sha256": envelope["record_sha256"],
        "checks": VERIFICATION_CHECKS,
        "external_verifier_source_sha256": sha256_bytes(
            (tmp_path / VERIFIER_RELATIVE_PATH).read_bytes()
        ),
        "github_repository_url": SYNTHETIC_URL,
        "github_tag_ref": (
            anchor_module.TAG_PREFIX + sha256_bytes(package.git.package_raw)
        ),
        "package_receipt_file_sha256": sha256_bytes(package.git.package_raw),
        "package_receipt_record_sha256": json.loads(
            package.git.package_raw.decode("ascii")
        )["record_sha256"],
        "schema": anchor_module.VERIFICATION_SCHEMA,
        "source_commit_sha1": package.git.commit,
        "status": "verified-external-github-package-anchor",
        "version": 1,
    }
    assert package.git.remote_calls == 4
    assert {arguments[0] for arguments in package.git.calls} <= {
        "cat-file",
        "config",
        "ls-remote",
        "ls-tree",
        "rev-parse",
        "status",
    }
    assert not {
        "branch",
        "checkout",
        "clone",
        "commit",
        "fetch",
        "merge",
        "push",
        "reset",
        "tag",
    } & {arguments[0] for arguments in package.git.calls}


def test_candidate_refuses_existing_anchor_without_querying_git(
    tmp_path: Path,
) -> None:
    package = _synthetic_anchor(tmp_path)
    _retain_candidate(package)
    calls_before = list(package.git.calls)
    with pytest.raises(ExternalAnchorError, match="existing"):
        _candidate(package)
    assert package.git.calls == calls_before


def test_production_root_rejects_dependency_injection() -> None:
    layout = anchor_module.production_layout()

    def runner(_arguments: tuple[str, ...]) -> GitCommandResult:
        return GitCommandResult(0, b"", b"")

    redirected = replace(layout, anchor_relative_path="elsewhere/anchor.json")
    with pytest.raises(ExternalAnchorError, match="canonical anchor layout"):
        anchor_candidate_bytes(layout=redirected)
    with pytest.raises(ExternalAnchorError, match="injection is forbidden"):
        anchor_candidate_bytes(layout=layout, git_runner=runner)
    with pytest.raises(ExternalAnchorError, match="injection is forbidden"):
        verify_external_anchor(
            layout.anchor_path,
            layout=layout,
            git_runner=runner,
        )


def test_production_policy_rejects_injected_local_remote_by_default(
    tmp_path: Path,
) -> None:
    package = _synthetic_anchor(tmp_path)
    with pytest.raises(ExternalAnchorError, match="canonical GitHub"):
        anchor_candidate_bytes(
            layout=package.layout,
            git_runner=package.git,
        )


@pytest.mark.parametrize(
    "repository_url",
    [
        "https://user@github.com/example/wafer-qeq.git",
        "https://github.com:443/example/wafer-qeq.git",
        "https://GITHUB.com/example/wafer-qeq.git",
        "https://github.com/example/wafer-qeq",
        "https://github.com/example/wafer-qeq.git?ref=x",
        "https://github.com:invalid/example/wafer-qeq.git",
    ],
)
def test_production_policy_rejects_noncanonical_github_urls(
    tmp_path: Path,
    repository_url: str,
) -> None:
    package = _synthetic_anchor(tmp_path, repository_url=repository_url)
    with pytest.raises(ExternalAnchorError):
        anchor_candidate_bytes(
            layout=package.layout,
            git_runner=package.git,
        )


def test_insteadof_rewrite_cannot_authenticate_canonical_github_url(
    tmp_path: Path,
) -> None:
    package = _synthetic_anchor(
        tmp_path,
        repository_url=CANONICAL_GITHUB_URL,
    )
    package.git.rewrite_returncode = 0
    package.git.rewrite_stdout = b"url.file:///attacker/local.git.insteadof\n"

    with pytest.raises(ExternalAnchorError, match=r"local url\.\*"):
        anchor_candidate_bytes(
            layout=package.layout,
            git_runner=package.git,
        )
    assert not any(call[0] == "ls-remote" for call in package.git.calls)


def test_production_runner_rejects_real_local_insteadof_config(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()

    def git(*arguments: str) -> None:
        subprocess.run(
            ("git", "-C", str(repository), *arguments),
            check=True,
            capture_output=True,
            timeout=10,
        )

    git("init")
    git("config", "--local", "core.autocrlf", "false")
    tracked = repository / "tracked.txt"
    tracked.write_text("tracked\n", encoding="ascii")
    git("add", "tracked.txt")
    git(
        "-c",
        "user.name=Synthetic Test",
        "-c",
        "user.email=synthetic@example.invalid",
        "commit",
        "-m",
        "synthetic",
    )
    git("remote", "add", "origin", CANONICAL_GITHUB_URL)
    git(
        "config",
        "--local",
        "url.file:///attacker/local.git.insteadOf",
        CANONICAL_GITHUB_URL,
    )
    layout = ExternalAnchorLayout(
        root=repository,
        anchor_relative_path="anchor.json",
        package_receipt_relative_path="package.json",
        verifier_relative_path="verifier.py",
    )

    with pytest.raises(ExternalAnchorError, match=r"local url\.\*"):
        anchor_module._git_repository_state(
            layout,
            anchor_module._subprocess_git_runner(layout),
            anchor_module._canonical_github_url,
        )


@pytest.mark.parametrize(
    "mutation",
    [
        "wrong-top-level",
        "wrong-object-format",
        "wrong-head",
        "dirty",
        "rewrite-audit-error",
        "multiple-origin-urls",
        "wrong-remote-commit",
        "wrong-remote-ref",
        "multiple-remote-lines",
        "wrong-tree-mode",
        "wrong-tree-object",
        "wrong-committed-bytes",
    ],
)
def test_candidate_fails_closed_on_git_or_blob_mismatch(
    tmp_path: Path,
    mutation: str,
) -> None:
    package = _synthetic_anchor(tmp_path)
    if mutation == "wrong-top-level":
        other = tmp_path / "other"
        other.mkdir()
        package.git.top_level = other
    elif mutation == "wrong-object-format":
        package.git.object_format = "sha256"
    elif mutation == "wrong-head":
        package.git.head = "A" * 40
    elif mutation == "dirty":
        package.git.tracked_status = b" M tracked.py\n"
    elif mutation == "rewrite-audit-error":
        package.git.rewrite_returncode = 2
    elif mutation == "multiple-origin-urls":
        package.git.repository_url = SYNTHETIC_URL + "\nfile:///second.git"
    elif mutation == "wrong-remote-commit":
        package.git.remote_commit = "3" * 40
    elif mutation == "wrong-remote-ref":
        package.git.remote_ref_override = "refs/tags/wrong"
    elif mutation == "multiple-remote-lines":
        package.git.remote_extra_line = True
    elif mutation == "wrong-tree-mode":
        package.git.tree_mode = "100755"
    elif mutation == "wrong-tree-object":
        package.git.tree_object_sha1 = "4" * 40
    else:
        package.git.committed_package_raw = package.git.package_raw + b"x"

    with pytest.raises(ExternalAnchorError):
        _candidate(package)


@pytest.mark.parametrize("mutation", ["missing", "relabelled"])
def test_candidate_rejects_optimality_certifier_manifest_tampering(
    tmp_path: Path,
    mutation: str,
) -> None:
    package = _synthetic_anchor(tmp_path)
    envelope = json.loads(package.git.package_raw.decode("ascii"))
    record = envelope["record"]
    binding = record["package_source_binding"]
    files = binding["files"]
    index = next(
        offset
        for offset, component in enumerate(files)
        if component["role"] == "restricted-fixed-state-optimality-certifier"
    )
    if mutation == "missing":
        files.pop(index)
        binding["file_count"] = len(files)
    else:
        files[index]["role"] = "forged-optimality-certifier"
    source_body = {
        "file_count": binding["file_count"],
        "files": files,
        "receipt_path_excluded": binding["receipt_path_excluded"],
        "runner_execution_source_closure_file_count": binding[
            "runner_execution_source_closure_file_count"
        ],
        "runner_execution_source_closure_sha256": binding[
            "runner_execution_source_closure_sha256"
        ],
        "schema": binding["schema"],
        "version": binding["version"],
    }
    binding["source_binding_sha256"] = sha256_record(source_body)
    envelope["record_sha256"] = sha256_record(record)
    changed = canonical_json_bytes(envelope) + b"\n"
    package.layout.package_receipt_path.write_bytes(changed)
    package.git.package_raw = changed

    with pytest.raises(ExternalAnchorError):
        _candidate(package)


@pytest.mark.parametrize(
    "mutation",
    [
        "noncanonical-anchor",
        "package-drift",
        "verifier-drift",
        "campaign-drift",
        "optimality-drift",
    ],
)
def test_verification_rejects_retained_or_bound_source_drift(
    tmp_path: Path,
    mutation: str,
) -> None:
    package = _synthetic_anchor(tmp_path)
    raw = _retain_candidate(package)
    if mutation == "noncanonical-anchor":
        package.layout.anchor_path.write_bytes(raw[:-1] + b" \n")
    elif mutation == "package-drift":
        package.layout.package_receipt_path.write_bytes(
            package.layout.package_receipt_path.read_bytes() + b"x"
        )
    elif mutation == "verifier-drift":
        verifier = tmp_path / VERIFIER_RELATIVE_PATH
        verifier.write_bytes(verifier.read_bytes() + b"# drift\n")
    elif mutation == "campaign-drift":
        campaign = tmp_path / package.component_paths["campaign-driver"]
        campaign.write_bytes(campaign.read_bytes() + b"# drift\n")
    else:
        certifier = tmp_path / OPTIMALITY_CERTIFIER_RELATIVE_PATH
        certifier.write_bytes(certifier.read_bytes() + b"# drift\n")

    with pytest.raises(ExternalAnchorError):
        verify_external_anchor(
            package.layout.anchor_path,
            layout=package.layout,
            git_runner=package.git,
            repository_url_validator=_synthetic_url_validator,
        )


@pytest.mark.parametrize("target", ["package", "anchor"])
def test_end_rereads_reject_second_resolution_races(
    tmp_path: Path,
    target: str,
) -> None:
    package = _synthetic_anchor(tmp_path)
    original_anchor = _retain_candidate(package)
    package.git.remote_calls = 0

    def mutate() -> None:
        if target == "package":
            package.layout.package_receipt_path.write_bytes(
                package.layout.package_receipt_path.read_bytes() + b"x"
            )
        else:
            replacement = bytearray(original_anchor)
            replacement[0] = ord("[")
            package.layout.anchor_path.write_bytes(bytes(replacement))

    package.git.mutate_on_second_remote = mutate
    with pytest.raises(ExternalAnchorError):
        verify_external_anchor(
            package.layout.anchor_path,
            layout=package.layout,
            git_runner=package.git,
            repository_url_validator=_synthetic_url_validator,
        )


def test_injected_runner_output_caps_fail_closed(tmp_path: Path) -> None:
    package = _synthetic_anchor(tmp_path)

    def oversized(_arguments: tuple[str, ...]) -> GitCommandResult:
        return GitCommandResult(
            0,
            b"x" * (anchor_module.MAX_GIT_STDOUT_BYTES + 1),
            b"",
        )

    with pytest.raises(ExternalAnchorError, match="caps"):
        anchor_candidate_bytes(
            layout=package.layout,
            git_runner=oversized,
            repository_url_validator=_synthetic_url_validator,
        )


def test_production_runner_sanitizes_config_and_uses_sterile_remote_cwd(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package = _synthetic_anchor(tmp_path)
    observed: dict[str, object] = {}
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "attacker.git"))
    monkeypatch.setenv(
        "GIT_CONFIG_PARAMETERS",
        "'url.file:///attacker/.insteadOf=https://github.com/'",
    )
    monkeypatch.setattr(anchor_module, "MAX_GIT_STDOUT_BYTES", 4)

    def fake_run(command: tuple[str, ...], **kwargs: object) -> SimpleNamespace:
        observed["command"] = command
        observed["cwd"] = kwargs["cwd"]
        observed["env"] = kwargs["env"]
        observed["timeout"] = kwargs["timeout"]
        stdout = kwargs["stdout"]
        assert hasattr(stdout, "write")
        stdout.write(b"12345")
        stdout.flush()
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(anchor_module.subprocess, "run", fake_run)
    runner = anchor_module._subprocess_git_runner(package.layout)
    with pytest.raises(ExternalAnchorError, match="output"):
        runner(
            (
                "ls-remote",
                "--refs",
                "--exit-code",
                CANONICAL_GITHUB_URL,
                "refs/tags/synthetic",
            )
        )

    assert observed["command"] == (
        "git",
        "ls-remote",
        "--refs",
        "--exit-code",
        CANONICAL_GITHUB_URL,
        "refs/tags/synthetic",
    )
    assert Path(observed["cwd"]) != tmp_path.resolve()
    environment = observed["env"]
    assert isinstance(environment, dict)
    assert "GIT_DIR" not in environment
    assert "GIT_CONFIG_PARAMETERS" not in environment
    assert environment["GIT_CONFIG_GLOBAL"] == os.devnull
    assert environment["GIT_CONFIG_NOSYSTEM"] == "1"
    assert environment["GIT_CONFIG_COUNT"] == "0"
    assert environment["GIT_CEILING_DIRECTORIES"] == str(observed["cwd"])
    assert observed["timeout"] == anchor_module.GIT_TIMEOUT_SECONDS


def test_verifier_source_exposes_no_mutating_cli_or_solver_import() -> None:
    repository = Path(__file__).resolve().parents[1]
    source_path = (
        repository / "tools" / "verify_experiment017_causal_external_anchor_v1.py"
    )
    source = source_path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.add(node.module)
    assert not any(
        forbidden in module
        for module in imports
        for forbidden in (
            "optimizer",
            "run_experiment017_primary_sham_causal_followups",
            "solver",
            "waferqeq_compiler",
        )
    )
    subprocess_calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "run"
    ]
    assert len(subprocess_calls) == 1
    assert "--git-runner" not in source
    assert "--repository-url-validator" not in source
    for mutating in ("checkout", "clone", "commit", "fetch", "merge", "push", "reset"):
        assert f'("{mutating}",' not in source
