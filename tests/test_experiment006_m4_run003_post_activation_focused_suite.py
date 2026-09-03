from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from types import ModuleType


ROOT = Path(__file__).resolve().parents[1]
SOURCE_COMMIT = "0090e7e9ee160f5043a8736be4e5d71e0b3ed7cc"
RECEIPT_RELATIVE = (
    "provenance/protocol_freezes/"
    "m4_sparse_multicast_amendment_4_freeze_v1.json"
)
INACTIVE_FIXTURE_RELATIVE = (
    "tests/fixtures/m4_sparse_multicast_amendment_4_freeze_inactive_v1.json"
)
PREACTIVATION_RELATIVE = (
    "provenance/qualifications/m4_sparse_multicast_run003_preactivation_v1.json"
)
GATE_RELATIVE = "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py"
WRAPPER_RELATIVE = (
    "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run003.sh"
)
SELF_RELATIVE = "tests/test_experiment006_m4_run003_post_activation_focused_suite.py"
GOVERNANCE_DIFF_ALLOWLIST = tuple(
    sorted(
        {
            GATE_RELATIVE,
            WRAPPER_RELATIVE,
            RECEIPT_RELATIVE,
            INACTIVE_FIXTURE_RELATIVE,
            "tests/test_experiment006_m4_amendment_4_inactive_receipt.py",
            "tests/test_experiment006_m4_run003_activation_gate.py",
            SELF_RELATIVE,
            "tests/test_experiment006_m4_run003_wrapper.py",
        }
    )
)
EXPECTED_FOCUSED_MODULES = (
    "tests/test_experiment016_compiler_facts_v2.py",
    "tests/test_experiment006_m4_sparse_multicast.py",
    "tests/test_experiment006_m4_device_contract.py",
    "tests/test_experiment006_m4_csl_source.py",
    "tests/test_experiment006_m4_runner.py",
    "tests/test_experiment006_m4_wrapper.py",
    "tests/test_experiment006_m4_compile_audit.py",
    "tests/test_experiment006_m4_preregistration_amendment_1.py",
    "tests/test_experiment006_m4_preregistration_amendment_2.py",
    "tests/test_experiment006_m4_activation_gate.py",
    "tests/test_experiment006_m4_run001_failure_closure.py",
    "tests/test_experiment006_m4_preregistration_amendment_3.py",
    "tests/test_experiment006_m4_run002_activation_gate.py",
    "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
    "tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py",
    "tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py",
    "tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py",
    "tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py",
    (
        "tests/test_experiment006_m4_run002_run001_replay_isolation_"
        "semantics_erratum.py"
    ),
    "tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py",
    "tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py",
    (
        "tests/test_experiment006_m4_run002_activation_receipt_"
        "provenance_erratum.py"
    ),
    "tests/test_experiment006_m4_run002_wrapper.py",
    "tests/test_experiment006_m4_preregistration_amendment_4.py",
    "tests/test_experiment006_m4_amendment_4_inactive_receipt.py",
    "tests/test_experiment006_m4_run003_activation_gate.py",
    "tests/test_experiment006_m4_run003_wrapper.py",
)
EXPECTED_FOCUSED_TEST_COUNT = 667
INACTIVE_RECEIPT_BYTES = 7557
INACTIVE_RECEIPT_SHA256 = (
    "54b1a973e3f073ef6bec85065d37fb263362549c9a029d66d3445c9eb687ed5e"
)
INACTIVE_RECEIPT_GIT_BLOB_OID = "31ee6e7cb9861117c7461859cab0612fa08233ec"
EXTERNAL_SIBLING_NAMES = (
    "wafer-qeq-m4-run-001-compile-failure-478a8079.tar",
    "m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json",
    "verify_m4_run002_g16_science_attempt004_failure_closure_v1.py",
    "m4-run002-g16-science-attempt004-evidence-v2.tar.gz",
)
LOCAL_IGNORED_SUPPORT_BINDINGS = (
    (
        (
            "evidence/gate-e/campaign-v4/"
            "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
        ),
        30_082_067,
        "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f",
    ),
    (
        "data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz",
        1_485_578,
        "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83",
    ),
    (
        "data/generated/lammps-reaxff-cho105-exact-v1/manifest.json",
        7_098,
        "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b",
    ),
    (
        "data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz",
        1_746_382,
        "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74",
    ),
)


def _run(
    argv: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout: int = 300,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argv,
        cwd=cwd,
        env=env,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _require_success(completed: subprocess.CompletedProcess[str]) -> None:
    assert completed.returncode == 0, (
        f"command failed with {completed.returncode}\n"
        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
    )


def _git(repository: Path, *arguments: str) -> str:
    completed = _run(["git", *arguments], cwd=repository)
    _require_success(completed)
    return completed.stdout.strip()


def _git_commit(repository: Path, message: str, timestamp: str) -> str:
    environment = os.environ.copy()
    environment.update(
        {
            "GIT_AUTHOR_DATE": timestamp,
            "GIT_COMMITTER_DATE": timestamp,
        }
    )
    completed = _run(
        ["git", "commit", "--quiet", "-m", message],
        cwd=repository,
        env=environment,
    )
    _require_success(completed)
    return _git(repository, "rev-parse", "HEAD")


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def _binding(repository: Path, relative: str) -> dict[str, object]:
    payload = (repository / relative).read_bytes()
    return {"path": relative, "bytes": len(payload), "sha256": _sha256(payload)}


def _load_gate() -> ModuleType:
    path = ROOT / GATE_RELATIVE
    spec = importlib.util.spec_from_file_location(
        "m4_run003_activation_gate_post_activation_regression",
        path,
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _assert_gate_constant(gate: ModuleType, name: str, expected: object) -> None:
    assert hasattr(gate, name), f"run003 gate must export {name}"
    assert getattr(gate, name) == expected


def _focused_modules(gate: ModuleType) -> list[str]:
    names = getattr(gate, "EXPECTED_FOCUSED_MODULES", None)
    if names is None:
        names = getattr(gate, "FOCUSED_TEST_MODULES", None)
    assert type(names) in {list, tuple}
    modules = list(names)
    assert modules
    assert all(type(path) is str and path.startswith("tests/") for path in modules)
    assert len(modules) == len(set(modules))
    assert SELF_RELATIVE not in modules
    assert tuple(modules) == EXPECTED_FOCUSED_MODULES
    return modules


def _pytest_environment() -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(
        {
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONHASHSEED": "0",
        }
    )
    return environment


def _run_focused_suite(repository: Path, modules: list[str]) -> int:
    completed = _run(
        [
            sys.executable,
            "-B",
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            *modules,
        ],
        cwd=repository,
        env=_pytest_environment(),
    )
    _require_success(completed)
    terminal = completed.stdout.rstrip().splitlines()[-1]
    match = re.fullmatch(r"([1-9][0-9]*) passed in [0-9]+(?:\.[0-9]+)?s", terminal)
    assert match is not None, completed.stdout
    assert completed.stderr == ""
    return int(match.group(1))


def _changed_paths(repository: Path, revision: str | None = None) -> list[str]:
    if revision is None:
        arguments = ["diff", "--name-only", "--no-renames", "--"]
    else:
        arguments = [
            "diff-tree",
            "--no-commit-id",
            "--name-only",
            "--no-renames",
            "-r",
            revision,
        ]
    return sorted(line for line in _git(repository, *arguments).splitlines() if line)


def _assert_clean(repository: Path) -> None:
    assert (
        _git(repository, "status", "--porcelain=v1", "--untracked-files=all") == ""
    )


def _copy_external_siblings(target_parent: Path) -> None:
    for name in EXTERNAL_SIBLING_NAMES:
        source = ROOT.parent / name
        assert source.is_file(), f"missing local frozen sibling evidence: {name}"
        shutil.copy2(source, target_parent / name)


def _copy_ignored_support_inputs(repository: Path) -> None:
    for relative, expected_bytes, expected_sha256 in LOCAL_IGNORED_SUPPORT_BINDINGS:
        source = ROOT / relative
        assert source.is_file() and not source.is_symlink()
        payload = source.read_bytes()
        assert len(payload) == expected_bytes
        assert _sha256(payload) == expected_sha256

        target = repository / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        assert target.is_file() and not target.is_symlink()
        copied = target.read_bytes()
        assert copied == payload
        assert len(copied) == expected_bytes
        assert _sha256(copied) == expected_sha256
        assert not os.path.samefile(source, target)
        ignored = _run(["git", "check-ignore", "--quiet", "--", relative], cwd=repository)
        assert ignored.returncode == 0


def _construct_synthetic_g(repository: Path) -> str:
    fixture_payload = (ROOT / INACTIVE_FIXTURE_RELATIVE).read_bytes()
    assert len(fixture_payload) == INACTIVE_RECEIPT_BYTES
    assert _sha256(fixture_payload) == INACTIVE_RECEIPT_SHA256

    for relative in GOVERNANCE_DIFF_ALLOWLIST:
        probe = _run(
            ["git", "cat-file", "-e", f"{SOURCE_COMMIT}:{relative}"],
            cwd=repository,
        )
        assert probe.returncode != 0
        source = ROOT / relative
        assert source.is_file() and not source.is_symlink()
        target = repository / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if relative == RECEIPT_RELATIVE:
            target.write_bytes(fixture_payload)
        else:
            shutil.copy2(source, target)

    _run_result = _run(
        ["git", "add", "--", *GOVERNANCE_DIFF_ALLOWLIST],
        cwd=repository,
    )
    _require_success(_run_result)
    staged = sorted(
        line
        for line in _git(
            repository,
            "diff",
            "--cached",
            "--name-only",
            "--no-renames",
            "--",
        ).splitlines()
        if line
    )
    assert staged == list(GOVERNANCE_DIFF_ALLOWLIST)
    governance_commit = _git_commit(
        repository,
        "synthetic run003 G-stage fixture",
        "2026-09-03T12:00:00Z",
    )
    assert _git(repository, "rev-parse", f"{governance_commit}^") == SOURCE_COMMIT
    assert _changed_paths(repository, governance_commit) == list(
        GOVERNANCE_DIFF_ALLOWLIST
    )
    for relative in (RECEIPT_RELATIVE, INACTIVE_FIXTURE_RELATIVE):
        assert (
            _git(repository, "rev-parse", f"{governance_commit}:{relative}")
            == INACTIVE_RECEIPT_GIT_BLOB_OID
        )
    _assert_clean(repository)
    return governance_commit


def _write_synthetic_q(
    repository: Path,
    governance_commit: str,
    focused_modules: list[str],
    focused_test_count: int,
) -> tuple[str, bytes]:
    record = {
        "authority": {
            "compile_authorized": False,
            "execution_authorized": False,
            "fabric_simulator_execution_authorized": False,
            "materialization_authorized": False,
            "network_authorized": False,
            "outcome_access_authorized": False,
            "physical_wse3_execution_authorized": False,
            "retained_timing_authorized": False,
        },
        "claim_boundary": (
            "Synthetic test-only qualification custody fixture; not an operational "
            "qualification and grants no network, compile, runtime, timing, outcome, "
            "or physical-WSE authority."
        ),
        "focused_suite": {
            "errors": 0,
            "failures": 0,
            "modules": focused_modules,
            "skipped": 0,
            "tests": focused_test_count,
        },
        "schema": "waferqeq.test-only.m4-run003-post-activation-qualification",
        "source": {
            "amendment_source_commit": SOURCE_COMMIT,
            "run003_governance_commit": governance_commit,
        },
        "status": "synthetic-test-only-no-operational-authority",
        "version": 1,
    }
    payload = _canonical(record)
    path = repository / PREACTIVATION_RELATIVE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    _require_success(_run(["git", "add", "--", PREACTIVATION_RELATIVE], cwd=repository))
    staged = _git(
        repository,
        "diff",
        "--cached",
        "--name-only",
        "--no-renames",
        "--",
    ).splitlines()
    assert staged == [PREACTIVATION_RELATIVE]
    qualification_commit = _git_commit(
        repository,
        "synthetic run003 Q custody fixture",
        "2026-09-03T12:01:00Z",
    )
    assert _git(repository, "rev-parse", f"{qualification_commit}^") == (
        governance_commit
    )
    assert _changed_paths(repository, qualification_commit) == [PREACTIVATION_RELATIVE]
    for relative in (RECEIPT_RELATIVE, INACTIVE_FIXTURE_RELATIVE):
        assert (
            _git(repository, "rev-parse", f"{qualification_commit}:{relative}")
            == INACTIVE_RECEIPT_GIT_BLOB_OID
        )
    _assert_clean(repository)
    return qualification_commit, payload


def _write_synthetic_active_receipt(
    repository: Path,
    gate: ModuleType,
    governance_commit: str,
    qualification_commit: str,
    qualification_payload: bytes,
) -> None:
    inactive_payload = (repository / INACTIVE_FIXTURE_RELATIVE).read_bytes()
    record = json.loads(inactive_payload.decode("ascii"))
    assert type(record) is dict
    assert hasattr(gate, "_active_authority")
    assert hasattr(gate, "EXPECTED_AUTHORIZED_HOST")
    assert hasattr(gate, "_active_scope")
    active_authority = gate._active_authority(record)  # type: ignore[attr-defined]
    active_scope = gate._active_scope(  # type: ignore[attr-defined]
        record,
        gate.EXPECTED_AUTHORIZED_HOST,
    )
    assert hasattr(gate, "_active_nonclaims")
    active_nonclaims = gate._active_nonclaims(record)  # type: ignore[attr-defined]
    record.update(
        {
            "authority": active_authority,
            "claim_boundary": gate.ACTIVE_CLAIM_BOUNDARY,
            "execution_scope": active_scope,
            "freeze_date_utc": getattr(gate, "ACTIVATION_DATE_UTC", "2026-09-03"),
            "nonclaims": active_nonclaims,
            "owner_approval": copy.deepcopy(gate.EXPECTED_OWNER_APPROVAL),
            "status": gate.ACTIVE_STATUS,
        }
    )
    record["historical_inactive_amendment4"] = {
        "bytes": INACTIVE_RECEIPT_BYTES,
        "git_blob_oid": INACTIVE_RECEIPT_GIT_BLOB_OID,
        "path": INACTIVE_FIXTURE_RELATIVE,
        "record": json.loads(inactive_payload.decode("ascii")),
        "sha256": INACTIVE_RECEIPT_SHA256,
        "source_commit": governance_commit,
    }
    bindings = record["bindings"]
    assert type(bindings) is dict
    bindings.update(
        {
            "activation_parent_commit": qualification_commit,
            "qualification_custody_commit": qualification_commit,
            "run003_activation_gate": _binding(repository, GATE_RELATIVE),
            "run003_governance_commit": governance_commit,
            "run003_preactivation_qualification": {
                "bytes": len(qualification_payload),
                "path": PREACTIVATION_RELATIVE,
                "sha256": _sha256(qualification_payload),
            },
            "run003_wrapper": _binding(repository, WRAPPER_RELATIVE),
        }
    )
    receipt_path = repository / RECEIPT_RELATIVE
    receipt_path.write_bytes(_canonical(record))


def test_post_activation_exact_focused_suite_passes_after_synthetic_q_and_a(
    tmp_path: Path,
) -> None:
    gate = _load_gate()
    for name, expected in (
        ("SOURCE_COMMIT", SOURCE_COMMIT),
        ("RECEIPT_RELATIVE", RECEIPT_RELATIVE),
        ("INACTIVE_FIXTURE_RELATIVE", INACTIVE_FIXTURE_RELATIVE),
        ("PREACTIVATION_RELATIVE", PREACTIVATION_RELATIVE),
        ("GATE_RELATIVE", GATE_RELATIVE),
        ("WRAPPER_RELATIVE", WRAPPER_RELATIVE),
    ):
        _assert_gate_constant(gate, name, expected)
    _assert_gate_constant(gate, "G_STAGE_PATHS", frozenset(GOVERNANCE_DIFF_ALLOWLIST))

    repository = tmp_path / "wafer-qeq-m4"
    clone = _run(
        [
            "git",
            "clone",
            "--quiet",
            "--no-hardlinks",
            "--no-checkout",
            str(ROOT),
            str(repository),
        ],
        cwd=tmp_path,
    )
    _require_success(clone)
    for argv in (
        ["git", "config", "core.autocrlf", "false"],
        ["git", "config", "core.longpaths", "true"],
        ["git", "config", "commit.gpgSign", "false"],
        ["git", "config", "user.name", "M4 run003 fixture regression"],
        ["git", "config", "user.email", "m4-run003-fixture-regression.invalid"],
        [
            "git",
            "checkout",
            "--quiet",
            "-B",
            "agent/m4-sparse-multicast-v2",
            SOURCE_COMMIT,
        ],
    ):
        _require_success(_run(argv, cwd=repository))
    _copy_external_siblings(tmp_path)
    _copy_ignored_support_inputs(repository)
    _assert_clean(repository)

    governance_commit = _construct_synthetic_g(repository)
    focused_modules = _focused_modules(gate)
    assert all((repository / relative).is_file() for relative in focused_modules)
    _assert_gate_constant(
        gate,
        "EXPECTED_FOCUSED_TEST_COUNT",
        EXPECTED_FOCUSED_TEST_COUNT,
    )
    focused_test_count = _run_focused_suite(repository, focused_modules)
    assert focused_test_count == EXPECTED_FOCUSED_TEST_COUNT
    _assert_clean(repository)

    qualification_commit, qualification_payload = _write_synthetic_q(
        repository,
        governance_commit,
        focused_modules,
        focused_test_count,
    )
    _write_synthetic_active_receipt(
        repository,
        gate,
        governance_commit,
        qualification_commit,
        qualification_payload,
    )
    assert _changed_paths(repository) == [RECEIPT_RELATIVE]
    _require_success(_run(["git", "add", "--", RECEIPT_RELATIVE], cwd=repository))
    activation_commit = _git_commit(
        repository,
        "synthetic run003 one-file active A fixture",
        "2026-09-03T12:02:00Z",
    )

    assert _git(repository, "rev-parse", f"{activation_commit}^") == (
        qualification_commit
    )
    assert _changed_paths(repository, activation_commit) == [RECEIPT_RELATIVE]
    assert _git(repository, "merge-base", "--is-ancestor", SOURCE_COMMIT, "HEAD") == ""
    assert _git(repository, "merge-base", "--is-ancestor", governance_commit, "HEAD") == ""
    assert _git(repository, "merge-base", "--is-ancestor", qualification_commit, "HEAD") == ""
    assert (
        _git(repository, "rev-parse", f"HEAD:{INACTIVE_FIXTURE_RELATIVE}")
        == INACTIVE_RECEIPT_GIT_BLOB_OID
    )
    assert _git(repository, "rev-parse", f"HEAD:{RECEIPT_RELATIVE}") != (
        INACTIVE_RECEIPT_GIT_BLOB_OID
    )
    _assert_clean(repository)

    post_activation_count = _run_focused_suite(repository, focused_modules)
    assert post_activation_count == focused_test_count
    _assert_clean(repository)
