from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "tools/run_exp016_d0r4_target_compile_v2.py"


def _load(name: str, path: Path) -> object:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


RUNNER = _load(
    "exp016_d0r4_target_runner_v2_for_verifier",
    ROOT / "tools/run_exp016_d0r4_target_compile_v2.py",
)
VERIFIER = _load(
    "exp016_d0r4_target_verifier_v2",
    ROOT / "tools/verify_exp016_d0r4_target_compile_receipt_v2.py",
)
READINESS = _load(
    "exp016_d0r4_readiness_for_verifier_integration",
    ROOT / "tools/exp016_d0r2_sdk_readiness.py",
)
PLAN_V2 = _load(
    "exp016_d0r4_plan_v2_for_verifier_integration",
    ROOT / "tools/generate_exp016_d0r4_target_compile_plan_v2.py",
)

# These failures occur before an authoritative claim exists, while assembling or
# publishing a terminal receipt, or at the platform boundary.  They can never
# be a normal retained receipt reason.  Any new exclusion is a protocol change.
NON_NORMAL_PROBE_ERROR_BINDINGS = frozenset(
    {
        ("attempt-already-consumed", "attempt"),
        ("attempt-arguments-invalid", "attempt"),
        ("attempt-claim-invalid", "attempt"),
        ("attempt-custody-missing", "attempt"),
        ("attempt-custody-missing", "terminal"),
        ("attempt-directory-raced", "attempt"),
        ("attempt-directory-raced", "terminal"),
        ("attempt-directory-unsafe", "attempt"),
        ("attempt-preclaim-residue", "attempt"),
        ("directory-create-raced", "attempt"),
        ("directory-final-unsafe", "attempt"),
        ("directory-platform", "attempt"),
        ("emergency-terminal-receipt-invalid", "terminal"),
        ("evidence-root-mismatch", "attempt"),
        ("host-python-control-mismatch", "platform"),
        ("host-python-invocation-mismatch", "platform"),
        ("platform-unsupported", "platform"),
        ("preclaim-static-custody-invalid", "custody"),
        ("runner-startup-environment-mismatch", "environment"),
        ("sdk-readiness-failed", "readiness"),
        ("sdk-readiness-lock-path", "readiness"),
        ("sdk-readiness-module-mismatch", "readiness"),
        ("sdk-readiness-record-invalid", "readiness"),
        ("terminal-publication-ambiguous", "terminal"),
        ("terminal-receipt-invalid", "terminal"),
    }
)


def _literal_runner_probe_error_bindings() -> frozenset[tuple[str, str]]:
    tree = ast.parse(RUNNER_PATH.read_text(encoding="utf-8"), filename=str(RUNNER_PATH))
    bindings: set[tuple[str, str]] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "ProbeError"
        ):
            assert len(node.args) >= 2, f"ProbeError call at line {node.lineno}"
            code = ast.literal_eval(node.args[0])
            step = ast.literal_eval(node.args[1])
            assert isinstance(code, str) and isinstance(step, str)
            bindings.add((code, step))
    return frozenset(bindings)


NORMAL_PROBE_ERROR_BINDINGS = tuple(
    sorted(_literal_runner_probe_error_bindings() - NON_NORMAL_PROBE_ERROR_BINDINGS)
)


def _process(*, version: bool, exit_status: int = 0) -> object:
    stdout = RUNNER.EXPECTED_VERSION_STDOUT if version else b""
    stderr = b"" if version else b"compiler note\n"
    return RUNNER.ProcessResult(
        started_utc="2026-07-30T00:00:00.000000Z",
        ended_utc="2026-07-30T00:00:00.001000Z",
        duration_ns=1_000_000,
        exit_status=exit_status,
        stdout=stdout,
        stderr=stderr,
        stdout_total_bytes=len(stdout),
        stderr_total_bytes=len(stderr),
        stdout_sha256=hashlib.sha256(stdout).hexdigest(),
        stderr_sha256=hashlib.sha256(stderr).hexdigest(),
        stdout_truncated=False,
        stderr_truncated=False,
        timed_out=False,
        output_limit_exceeded=False,
        capture_complete=True,
        group_termination_attempted=False,
        group_termination_result="not-needed",
    )


class _Monitor:
    def start(self) -> None:
        return None

    def stop(self) -> dict[str, object]:
        state = next(
            row
            for row in RUNNER.SDK_DEBUG_SHELL_COMPILE_EXEC_STATES
            if row[0] == RUNNER.REQUIRED_SDK_DEBUG_SHELL_EXEC_STATE
        )
        observed = {
            "argv": list(state[2]),
            "executable": state[1],
            "pid": 501,
            "ppid": 500,
        }
        return {
            "anomalies": [],
            "complete": True,
            "interval_milliseconds": 50,
            "observed_relevant_processes": [observed],
            "sample_count": 2,
        }


def _exec_state_row(name: str, *, pid: int = 501) -> dict[str, object]:
    state = next(
        row for row in RUNNER.SDK_DEBUG_SHELL_COMPILE_EXEC_STATES if row[0] == name
    )
    return {
        "argv": list(state[2]),
        "executable": state[1],
        "pid": pid,
        "ppid": 500,
    }


class _AnomalousMonitor:
    def start(self) -> None:
        return None

    def stop(self) -> dict[str, object]:
        observed = _exec_state_row("in-sif-python")
        observed["argv"][2] = "run"
        return {
            "anomalies": [copy.deepcopy(observed), copy.deepcopy(observed)],
            "complete": True,
            "interval_milliseconds": 50,
            "observed_relevant_processes": [observed],
            "sample_count": 2,
        }


class _StopFailingMonitor:
    def start(self) -> None:
        return None

    def stop(self) -> dict[str, object]:
        raise RuntimeError("synthetic monitor stop failure")


def test_runner_and_verifier_exec_state_classifiers_match_exactly() -> None:
    for name in ("in-sif-env", "in-sif-python"):
        row = _exec_state_row(name)
        assert RUNNER._sdk_debug_shell_compile_exec_state(row) == name
        assert VERIFIER._sdk_debug_shell_compile_exec_state(row) == name
        changed = copy.deepcopy(row)
        changed["argv"][-1] = "--channels=2"
        assert RUNNER._sdk_debug_shell_compile_exec_state(changed) is None
        assert VERIFIER._sdk_debug_shell_compile_exec_state(changed) is None


def test_monitor_rows_allow_exec_transition_but_reject_duplicate_state() -> None:
    rows = [_exec_state_row("in-sif-env"), _exec_state_row("in-sif-python")]
    rows.sort(key=lambda row: VERIFIER._sha(VERIFIER.canonical_json_bytes(row)))
    monitor = {
        "anomalies": [],
        "complete": True,
        "interval_milliseconds": 50,
        "observed_relevant_processes": rows,
        "sample_count": 2,
    }
    assert VERIFIER._validate_monitor(monitor, complete=True) == monitor
    duplicate = copy.deepcopy(monitor)
    duplicate["observed_relevant_processes"].append(copy.deepcopy(rows[0]))
    duplicate["observed_relevant_processes"].sort(
        key=lambda row: VERIFIER._sha(VERIFIER.canonical_json_bytes(row))
    )
    with pytest.raises(VERIFIER.VerificationError, match="duplicated"):
        VERIFIER._validate_monitor(duplicate, complete=False)


def test_repeated_sampled_anomalies_are_valid_terminal_evidence() -> None:
    row = _exec_state_row("in-sif-python")
    row["argv"][2] = "run"
    monitor = {
        "anomalies": [copy.deepcopy(row), copy.deepcopy(row)],
        "complete": True,
        "interval_milliseconds": 50,
        "observed_relevant_processes": [row],
        "sample_count": 2,
    }
    assert VERIFIER._validate_monitor(monitor, complete=False) == monitor
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER._validate_monitor(monitor, complete=True)


def test_census_rows_still_require_unique_pids() -> None:
    row = _exec_state_row("in-sif-python")
    with pytest.raises(VERIFIER.VerificationError, match="IDs are duplicated"):
        VERIFIER._process_rows(
            [row, copy.deepcopy(row)],
            context="synthetic census",
            sorted_by_pid=False,
        )


@pytest.mark.parametrize(
    ("launcher_stable", "controls_stable", "tmpdir_stable", "required", "expected"),
    (
        (True, True, True, True, True),
        (False, True, True, True, False),
        (True, False, True, True, False),
        (True, True, False, True, False),
        (True, True, True, False, False),
    ),
)
def test_launcher_custody_truth_table_includes_required_monitor_state(
    launcher_stable: bool,
    controls_stable: bool,
    tmpdir_stable: bool,
    required: bool,
    expected: bool,
) -> None:
    snapshot = _launcher_snapshot()
    controls = _controls()
    launcher = {
        "after": copy.deepcopy(snapshot) if launcher_stable else None,
        "before": copy.deepcopy(snapshot),
        "custody_requirements_satisfied": expected,
        "policy": copy.deepcopy(VERIFIER.LAUNCHER_CUSTODY_POLICY),
        "unchanged": launcher_stable,
    }
    control_record = {
        "after": copy.deepcopy(controls) if controls_stable else None,
        "before": copy.deepcopy(controls),
        "unchanged": controls_stable,
    }
    monitor = {
        "anomalies": [],
        "complete": True,
        "interval_milliseconds": 50,
        "observed_relevant_processes": [
            _exec_state_row("in-sif-python" if required else "in-sif-env")
        ],
        "sample_count": 1,
    }
    VERIFIER._validate_launcher_custody(
        launcher,
        controls=control_record,
        monitor=monitor,
        tmpdir_stable=tmpdir_stable,
        complete=expected,
    )


def _controls() -> list[dict[str, object]]:
    rows = copy.deepcopy(list(RUNNER.CONTROL_SPECS))
    for row in rows:
        if row["role"] == "version_probe":
            row["path"] = RUNNER.VERSION_PROBE_EXECUTION_PATH
    return rows


def _launcher_snapshot() -> dict[str, object]:
    entry = {
        "ctime_ns": 1,
        "device": 1,
        "inode": 2,
        "mode_octal": "0444",
        "mtime_ns": 1,
        "nlink": 1,
        "path": Path(RUNNER.SIF_PATH_TEXT).name,
        "size_bytes": 3_456_897_024,
        "type": "file",
        "uid": 1000,
    }
    entries = [entry]
    return {
        "control_provenance": copy.deepcopy(RUNNER.CONTROL_PROVENANCE),
        "g1l_external_tcb_sha256": RUNNER.G1L_EXTERNAL_TCB_SHA256,
        "sdk_directory": {
            "entries": entries,
            "entry_count": len(entries),
            "root": {
                "device": 1,
                "inode": 1,
                "mode_octal": "0755",
                "path": RUNNER.SDK_DIRECTORY_TEXT,
                "resolved_path": RUNNER.SDK_DIRECTORY_TEXT,
                "uid": 1000,
            },
            "tree_sha256": RUNNER._sha(RUNNER._canonical(entries)),
        },
        "sdk_shadow_paths_absent": [
            f"{RUNNER.SDK_DIRECTORY_TEXT}/{name}" for name in RUNNER.SDK_SHADOW_NAMES
        ],
        "singularity_path_resolution": RUNNER.SINGULARITY_PATH_TEXT,
        "sole_sdk_sif": RUNNER.SIF_PATH_TEXT,
    }


def _output() -> dict[str, object]:
    core = {
        "directories": [],
        "files": [
            {
                "mode_octal": "0600",
                "path": "artifact.bin",
                "sha256": hashlib.sha256(b"x").hexdigest(),
                "size_bytes": 1,
            }
        ],
    }
    return {
        **core,
        "entry_count": 1,
        "exists": True,
        "root": {
            "device": 1,
            "inode": 3,
            "mode_octal": "0700",
            "path": f"{RUNNER.TARGET_CAMPAIGN_ROOT_TEXT}/source/out",
            "uid": 1000,
        },
        "total_bytes": 1,
        "tree_sha256": RUNNER._sha(RUNNER._canonical(core)),
    }


def _normalized_plan_loader(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> object:
    plan = json.loads(RUNNER.PLAN_PATH.read_bytes())
    plan["environment"] = copy.deepcopy(RUNNER.ENVIRONMENT_POLICY)
    plan["launcher_custody"] = copy.deepcopy(RUNNER.LAUNCHER_CUSTODY_POLICY)
    raw = RUNNER._canonical(plan) + b"\n"
    local_path = tmp_path / "normalized-plan.json"
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_bytes(raw)
    local_path.chmod(0o644)
    monkeypatch.setattr(VERIFIER, "PLAN_PATH", local_path)
    identity = {
        "mode_octal": "0644",
        "path": VERIFIER.PLAN_PROTOCOL_PATH_TEXT,
        "resolved_path": VERIFIER.PLAN_PROTOCOL_PATH_TEXT,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "size_bytes": len(raw),
    }
    return lambda: (copy.deepcopy(plan), copy.deepcopy(identity))


def _create_attempt(root: Path, run_name: str) -> object:
    attempt = RUNNER._create_attempt_at_root(root, run_name)
    attempt.protocol_root = RUNNER.TARGET_CAMPAIGN_ROOT_TEXT
    assert attempt.claim is not None
    claim_path = f"{attempt.protocol_root}/{RUNNER.CLAIM_NAME}"
    attempt.claim.update(
        {
            "mode_octal": "0600",
            "path": claim_path,
            "resolved_path": claim_path,
        }
    )
    return attempt


def _directory_observation(
    path: str,
    *,
    mode: str,
    inode: int,
) -> dict[str, object]:
    entries: list[dict[str, object]] = []
    return {
        "entries": entries,
        "entry_count": 0,
        "root": {
            "device": 1,
            "inode": inode,
            "mode_octal": mode,
            "path": path,
            "resolved_path": path,
            "uid": 1000,
        },
        "tree_sha256": RUNNER._sha(RUNNER._canonical(entries)),
    }


def _source_records(*, working_copy: bool) -> list[dict[str, object]]:
    records = []
    for name, expected in sorted(RUNNER.SOURCE_IDENTITIES.items()):
        relative = (
            name
            if working_copy
            else (
                "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
                if name == RUNNER.PACKAGE_FREEZE_WORK_NAME
                else (
                    "experiments/016_generic_csl_backend/d0r4_target_v2/package/"
                    + name
                )
            )
        )
        path = (
            f"{RUNNER.TARGET_CAMPAIGN_ROOT_TEXT}/source/{name}"
            if working_copy
            else f"{RUNNER.EXPECTED_REPOSITORY_ROOT_TEXT}/{relative}"
        )
        records.append(
            {
                "mode_octal": "0600" if working_copy else "0644",
                "path": path,
                "relative_path": relative,
                "resolved_path": path,
                "sha256": expected["sha256"],
                "size_bytes": expected["size_bytes"],
            }
        )
    return records


def _prepare_workspace(attempt: object) -> object:
    return RUNNER._prepare_workspace(attempt)


def _repository_control_records() -> dict[str, dict[str, object]]:
    paths = {
        "closure_builder": RUNNER.CLOSURE_BUILDER_PATH,
        "closure_schema": RUNNER.CLOSURE_SCHEMA_PATH,
        "seal_manifest_schema": RUNNER.SEAL_MANIFEST_SCHEMA_PATH,
        "launcher": RUNNER.LAUNCHER_PATH,
        "readiness": RUNNER.READINESS_PATH,
        "runner": RUNNER.RUNNER_PATH,
        "verifier": VERIFIER.VERIFIER_PATH,
    }
    records = {}
    for name, local_path in paths.items():
        raw = local_path.read_bytes()
        relative = {
            "closure_builder": RUNNER.CLOSURE_BUILDER_RELATIVE_PATH,
            "closure_schema": RUNNER.CLOSURE_SCHEMA_RELATIVE_PATH,
            "seal_manifest_schema": RUNNER.SEAL_MANIFEST_SCHEMA_RELATIVE_PATH,
            "launcher": RUNNER.LAUNCHER_RELATIVE_PATH,
            "readiness": "tools/exp016_d0r2_sdk_readiness.py",
            "runner": "tools/run_exp016_d0r4_target_compile_v2.py",
            "verifier": "tools/verify_exp016_d0r4_target_compile_receipt_v2.py",
        }[name]
        path = f"{RUNNER.EXPECTED_REPOSITORY_ROOT_TEXT}/{relative}"
        records[name] = {
            "mode_octal": "0755" if name == "launcher" else "0644",
            "path": path,
            "resolved_path": path,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "size_bytes": len(raw),
        }
    return records


def _install_protocol_fixtures(monkeypatch: pytest.MonkeyPatch) -> None:
    tmpdir = _directory_observation(
        f"{RUNNER.TARGET_CAMPAIGN_ROOT_TEXT}/tmp",
        mode="0700",
        inode=4,
    )
    repository_controls = _repository_control_records()
    working = {
        row["relative_path"]: {
            key: value for key, value in row.items() if key != "relative_path"
        }
        for row in _source_records(working_copy=True)
    }
    original_file_identity = RUNNER._file_identity

    def file_identity(path: Path, **kwargs: object) -> dict[str, object]:
        if Path(path).name in working and Path(path).parent.name == "source":
            return copy.deepcopy(working[Path(path).name])
        return original_file_identity(path, **kwargs)

    monkeypatch.setattr(
        RUNNER, "_tmpdir_snapshot", lambda _attempt: copy.deepcopy(tmpdir)
    )
    monkeypatch.setattr(
        RUNNER,
        "_repository_controls_snapshot",
        lambda: copy.deepcopy(repository_controls),
    )
    monkeypatch.setattr(
        RUNNER,
        "_file_identity",
        file_identity,
    )


def _fake_git(**kwargs: object) -> dict[str, object]:
    commit = "1" * 40
    tree = "2" * 40
    _, fields = RUNNER._expected_tag_message(
        commit=commit,
        tree=tree,
        plan_identity=kwargs["plan_identity"],
        source_records=kwargs["source_records"],
        repository_controls=kwargs["repository_controls"],
    )
    return {
        "commit": commit,
        "detached_head": True,
        "exact_head_tags": [RUNNER.TARGET_SOURCE_TAG],
        "message_field_order": list(RUNNER.TAG_FIELD_ORDER),
        "message_fields": fields,
        "message_narrative": RUNNER.TAG_NARRATIVE,
        "origin": RUNNER.EXPECTED_ORIGIN,
        "read_only_git_probe_count": 10,
        "tag": RUNNER.TARGET_SOURCE_TAG,
        "tag_object": "3" * 40,
        "tagger_identity": RUNNER.TAGGER_IDENTITY,
        "tree": tree,
        "worktree_clean": True,
    }


def _producer_lock_record(descriptor: int) -> dict[str, object]:
    info = SimpleNamespace(
        st_ctime_ns=107,
        st_dev=31,
        st_gid=1000,
        st_ino=37,
        st_mode=0o100600,
        st_mtime_ns=109,
        st_nlink=1,
        st_size=0,
        st_uid=1000,
    )
    return READINESS._lock_identity_record(
        info,
        descriptor=descriptor,
        path=PurePosixPath(READINESS.SHARED_LOCK_PATH_TEXT),
    )


def _lock_record(descriptor: int) -> dict[str, object]:
    source = _producer_lock_record(descriptor)
    return {
        "acquired": True,
        "descriptor": descriptor,
        **{field: source[field] for field in RUNNER.LOCK_IDENTITY_FIELDS},
        "identity_sha256": source["identity_sha256"],
        "observation_window": (
            "acquired-before-readiness-retained-through-claim-pre-census-"
            "version-compile-post-census-and-release"
        ),
        "release_attempted": False,
        "release_completed": False,
        "release_error_type": None,
        "release_result": "pending",
        "shared_across_campaigns": True,
    }


def _readiness_evidence(lock: object) -> object:
    root = {
        "ctime_ns": 41,
        "device": 43,
        "gid": 1000,
        "inode": 47,
        "mode_octal": "0755",
        "mtime_ns": 53,
        "nlink": 2,
        "path": RUNNER.SDK_DIRECTORY_TEXT,
        "resolved_path": RUNNER.SDK_DIRECTORY_TEXT,
        "size_bytes": 4096,
        "type": "directory",
        "uid": 1000,
    }
    snapshot = {
        "aggregate_size_bytes": 0,
        "entries": [],
        "entry_count": 0,
        "root": root,
        "scan_complete": True,
        "tree_sha256": RUNNER._sha(RUNNER._canonical({"entries": [], "root": root})),
        "violations": [],
    }
    source = lock.record
    record = {
        "advisory_only": True,
        "authority": copy.deepcopy(RUNNER.READINESS_AUTHORITY),
        "claim_consumed": False,
        "launch_counts": copy.deepcopy(RUNNER.READINESS_ZERO_LAUNCH_COUNTS),
        "qualified": True,
        "schema": RUNNER.READINESS_SCHEMA,
        "sdk_root": {
            "expected_mode_octal": "0755",
            "expected_path": RUNNER.SDK_DIRECTORY_TEXT,
            "expected_uid": 1000,
        },
        "shared_lock": {
            "acquired": True,
            "active_after_readiness": True,
            "continuously_held_during_scans": True,
            "descriptor": source["descriptor"],
            **{field: source[field] for field in RUNNER.LOCK_IDENTITY_FIELDS},
            "identity_sha256": source["identity_sha256"],
        },
        "scans": {
            "count": 2,
            "first": copy.deepcopy(snapshot),
            "first_sha256": RUNNER._sha(RUNNER._canonical(snapshot)),
            "identical": True,
            "second": copy.deepcopy(snapshot),
            "second_sha256": RUNNER._sha(RUNNER._canonical(snapshot)),
        },
        "violations": [],
    }
    return RUNNER.ReadinessEvidence(
        record=record,
        record_sha256=RUNNER._sha(RUNNER._canonical(record) + b"\n"),
    )


def _run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    expected_exit_status: int = 0,
    break_readiness_continuity: bool = False,
    compiler_exit: int = 0,
) -> object:
    monkeypatch.setattr(RUNNER, "_git_custody", _fake_git)
    _install_protocol_fixtures(monkeypatch)
    load_plan = _normalized_plan_loader(tmp_path, monkeypatch)
    state = {"calls": 0}

    def acquire(_path: Path) -> object:
        held = RUNNER.HeldLock(9, _lock_record(9), lambda: None)
        state["held_lock"] = held
        return held

    def create_attempt(root: Path, run_name: str) -> object:
        attempt = _create_attempt(root, run_name)
        if break_readiness_continuity:
            state["held_lock"].descriptor += 1
        return attempt

    def process(
        _argv: tuple[str, ...],
        _cwd: Path,
        _timeout: int,
        _maximum: int,
        _environment: dict[str, str],
    ) -> object:
        state["calls"] += 1
        version = state["calls"] == 1
        return _process(
            version=version,
            exit_status=0 if version else compiler_exit,
        )

    hooks = RUNNER.Hooks(
        platform_ok=lambda: True,
        create_attempt=create_attempt,
        acquire_lock=acquire,
        census=list,
        unexpected=lambda _rows: [],
        monitor_factory=_Monitor,
        forbidden_environment=lambda: ([], []),
        load_plan=load_plan,
        source_snapshot=lambda: _source_records(working_copy=False),
        control_snapshot=_controls,
        launcher_snapshot=_launcher_snapshot,
        prepare_workspace=_prepare_workspace,
        process_runner=process,
        output_inventory=lambda _work: copy.deepcopy(_output()),
        host=lambda: {
            "architecture": "x86_64",
            "hostname": "synthetic",
            "os_name": "posix",
            "python": "3.12.0",
            "uid": 1000,
        },
        readiness_under_lock=_readiness_evidence,
    )
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "evidence",
        _hooks=hooks,
    )
    assert result.exit_status == expected_exit_status
    return result


def test_postclaim_readiness_lock_continuity_failure_is_verifiable_terminal_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _run(
        tmp_path,
        monkeypatch,
        expected_exit_status=1,
        break_readiness_continuity=True,
    )
    receipt = json.loads(result.receipt_path.read_bytes())
    assert receipt["outcome"]["reason_codes"] == [
        "sdk-readiness-lock-continuity-failed"
    ]
    assert receipt["errors"][0]["step"] == "readiness"
    assert receipt["execution"]["version_probe_invocations"] == 0
    assert receipt["execution"]["compiler_invocations"] == 0
    assert receipt["diagnostics"] == {
        "last_completed_stage": "lock-release-complete",
        "unexpected_exception_type": None,
    }
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    assert verified["status"] == "verified-invocation-failed-retained"
    assert verified["target_compile_established"] is False
    assert verified["advances_to_f0"] is False


def _run_emergency(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> object:
    def fail_validator(*_args: object, **_kwargs: object) -> None:
        raise RUNNER.ProbeError(
            "synthetic-validator-fault",
            "terminal",
            "synthetic validator fault",
        )

    monkeypatch.setattr(
        RUNNER,
        "_validate_terminal_receipt_for_write",
        fail_validator,
    )
    return _run(
        tmp_path,
        monkeypatch,
        expected_exit_status=1,
    )


def _run_claim_postcommit_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> object:
    original_link = RUNNER.os.link

    def link_then_fault(
        source: object,
        destination: object,
        *args: object,
        **kwargs: object,
    ) -> None:
        original_link(source, destination, *args, **kwargs)
        if Path(destination).name == RUNNER.CLAIM_NAME:
            raise OSError("synthetic postlink claim publication fault")

    monkeypatch.setattr(RUNNER.os, "link", link_then_fault)
    return _run(
        tmp_path,
        monkeypatch,
        expected_exit_status=1,
    )


def _failed_version_process() -> object:
    stderr = b"version rejected\n"
    return RUNNER.ProcessResult(
        started_utc="2026-07-30T00:00:00.000000Z",
        ended_utc="2026-07-30T00:00:00.001000Z",
        duration_ns=1_000_000,
        exit_status=1,
        stdout=b"",
        stderr=stderr,
        stdout_total_bytes=0,
        stderr_total_bytes=len(stderr),
        stdout_sha256=hashlib.sha256(b"").hexdigest(),
        stderr_sha256=hashlib.sha256(stderr).hexdigest(),
        stdout_truncated=False,
        stderr_truncated=False,
        timed_out=False,
        output_limit_exceeded=False,
        capture_complete=True,
        group_termination_attempted=False,
        group_termination_result="not-needed",
    )


def _run_terminal_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    kind: str,
) -> object:
    monkeypatch.setattr(RUNNER, "_git_custody", _fake_git)
    _install_protocol_fixtures(monkeypatch)
    load_plan = _normalized_plan_loader(tmp_path, monkeypatch)
    output_calls = 0

    def acquire(_path: Path) -> object:
        return RUNNER.HeldLock(10, _lock_record(10), lambda: None)

    process_calls = 0
    preflight_process = {
        "argv": ["/usr/bin/python3", "other-probe.py"],
        "executable": "/usr/bin/python3",
        "pid": 601,
        "ppid": 1,
    }

    def process(
        _argv: tuple[str, ...],
        _cwd: Path,
        _timeout: int,
        _maximum: int,
        _environment: dict[str, str],
    ) -> object:
        nonlocal process_calls
        process_calls += 1
        if kind == "version":
            return _failed_version_process()
        return _process(version=process_calls == 1)

    def output(_work: Path) -> dict[str, object]:
        nonlocal output_calls
        output_calls += 1
        value = copy.deepcopy(_output())
        if kind == "tree-race" and output_calls == 2:
            value["files"][0]["sha256"] = "0" * 64
        return value

    launcher_calls = 0

    def launcher() -> dict[str, object]:
        nonlocal launcher_calls
        launcher_calls += 1
        if kind == "sdk-writable" and launcher_calls == 1:
            raise RUNNER.ProbeError(
                "sdk-entry-writable-by-others",
                "custody",
                "synthetic SDK entry is writable by group or other",
            )
        return _launcher_snapshot()

    hooks = RUNNER.Hooks(
        platform_ok=lambda: True,
        create_attempt=_create_attempt,
        acquire_lock=acquire,
        census=lambda: (
            [copy.deepcopy(preflight_process)] if kind == "preflight" else []
        ),
        unexpected=lambda rows: copy.deepcopy(rows) if kind == "preflight" else [],
        monitor_factory=(
            _AnomalousMonitor
            if kind == "monitor"
            else _StopFailingMonitor
            if kind == "monitor-stop"
            else _Monitor
        ),
        forbidden_environment=lambda: ([], []),
        load_plan=load_plan,
        source_snapshot=lambda: _source_records(working_copy=False),
        control_snapshot=_controls,
        launcher_snapshot=launcher,
        prepare_workspace=_prepare_workspace,
        process_runner=process,
        output_inventory=output,
        host=lambda: {
            "architecture": "x86_64",
            "hostname": "synthetic",
            "os_name": "posix",
            "python": "3.12.0",
            "uid": 1000,
        },
        readiness_under_lock=_readiness_evidence,
    )
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / kind,
        _hooks=hooks,
    )
    assert result.exit_status == 1
    return result


def _rewrite(result: object, receipt: dict[str, object]) -> None:
    raw = VERIFIER.canonical_json_bytes(receipt) + b"\n"
    result.receipt_path.write_bytes(raw)
    result.receipt_path.with_name(RUNNER.SIDECAR_NAME).write_bytes(
        (f"{hashlib.sha256(raw).hexdigest()}  {RUNNER.RECEIPT_NAME}\n").encode("ascii")
    )


def test_offline_verifier_is_nonadvancing_and_launches_no_subprocess(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _run(tmp_path, monkeypatch)
    monkeypatch.setattr(
        VERIFIER.subprocess,
        "run",
        lambda *_args, **_kwargs: pytest.fail("offline verifier launched subprocess"),
    )
    before = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in result.run_root.iterdir()
        if path.is_file()
    }
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    after = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in result.run_root.iterdir()
        if path.is_file()
    }
    assert before == after
    assert verified["status"] == "verified-exact-waferqeq-target-compile-recorded"
    assert verified["target_compile_established"] is False
    assert verified["compiler_observation_authenticated"] is True
    assert verified["output_custody_authenticated"] is True
    assert verified["eligible_for_f0_closure"] is True
    assert verified["same_host_checks_performed"] is False
    assert verified["offline_nonadvancing"] is True
    assert verified["advances_to_f0"] is False
    assert verified["authority"] == VERIFIER.AUTHORITY
    assert verified["authority"]["compiler_observation"] is True
    assert sum(verified["authority"].values()) == 1


@pytest.mark.parametrize(
    ("kind", "expected_status", "gated_exit"),
    (
        (
            "positive",
            "verified-exact-waferqeq-target-compile-recorded",
            0,
        ),
        (
            "rejection",
            "verified-retained-target-compile-failure",
            1,
        ),
        ("ordinary-terminal", "verified-invocation-failed-retained", 1),
        ("emergency", "verified-invocation-failed-retained", 1),
    ),
)
def test_cli_require_compatible_is_an_opt_in_exact_positive_gate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    kind: str,
    expected_status: str,
    gated_exit: int,
) -> None:
    if kind == "positive":
        result = _run(tmp_path, monkeypatch)
    elif kind == "rejection":
        result = _run(
            tmp_path,
            monkeypatch,
            expected_exit_status=1,
            compiler_exit=1,
        )
    elif kind == "ordinary-terminal":
        result = _run_terminal_failure(tmp_path, monkeypatch, kind="version")
    else:
        result = _run_emergency(tmp_path, monkeypatch)

    arguments = [str(result.receipt_path)]
    assert VERIFIER.main(arguments) == 0
    default_capture = capsys.readouterr()
    default_result = json.loads(default_capture.out)
    assert default_capture.err == ""
    assert default_result["status"] == expected_status
    assert default_capture.out.encode("ascii") == (
        VERIFIER.canonical_json_bytes(default_result) + b"\n"
    )

    assert VERIFIER.main([*arguments, "--require-compatible"]) == gated_exit
    gated_capture = capsys.readouterr()
    gated_result = json.loads(gated_capture.out)
    assert gated_capture.err == ""
    assert gated_result == default_result
    assert gated_capture.out.encode("ascii") == (
        VERIFIER.canonical_json_bytes(gated_result) + b"\n"
    )
    assert VERIFIER._is_exact_compatible_verification(
        gated_result,
        same_host=False,
    ) is (kind == "positive")


def test_cli_help_distinguishes_structural_and_compatible_exit_semantics() -> None:
    help_text = VERIFIER._parser().format_help()
    normalized = " ".join(help_text.split())
    assert "--require-compatible" in normalized
    assert "every structurally verified terminal outcome exits 0" in normalized
    assert "exit 0 only for the exact verified compatible outcome" in normalized
    assert "terminal failure JSON is still printed" in normalized


@pytest.mark.parametrize(
    "field",
    ("ctime_ns", "gid", "mtime_ns", "size_bytes", "identity_sha256"),
)
def test_verifier_rejects_recanonicalized_full_lock_identity_tamper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    field: str,
) -> None:
    result = _run(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    shared = receipt["readiness"]["record"]["shared_lock"]
    lock = receipt["exclusivity"]["lock"]
    if field == "identity_sha256":
        shared[field] = "0" * 64
        lock[field] = "0" * 64
    else:
        shared[field] += 1
        lock[field] += 1
    readiness = receipt["readiness"]
    readiness["record_sha256"] = RUNNER._sha(
        RUNNER._canonical(readiness["record"]) + b"\n"
    )
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


@pytest.mark.parametrize("kind", ("success", "rejection", "ordinary-terminal"))
def test_verifier_rejects_recanonicalized_residecar_interpretation_tamper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
) -> None:
    if kind == "success":
        result = _run(tmp_path, monkeypatch)
    elif kind == "rejection":
        result = _run(
            tmp_path,
            monkeypatch,
            expected_exit_status=1,
            compiler_exit=1,
        )
    else:
        result = _run_terminal_failure(tmp_path, monkeypatch, kind="version")
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    assert verified["advances_to_f0"] is False

    receipt = json.loads(result.receipt_path.read_bytes())
    expected_interpretation = (
        RUNNER.NORMAL_OUTCOME_INTERPRETATION
        if kind == "success"
        else RUNNER.FAILURE_OUTCOME_INTERPRETATION
    )
    verifier_interpretation = (
        VERIFIER.NORMAL_OUTCOME_INTERPRETATION
        if kind == "success"
        else VERIFIER.FAILURE_OUTCOME_INTERPRETATION
    )
    assert receipt["outcome"]["interpretation"] == expected_interpretation
    assert expected_interpretation == verifier_interpretation
    receipt["outcome"]["interpretation"] = (
        "Attacker-controlled narrative with a fresh receipt digest and sidecar."
    )
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


def test_exact_emergency_receipt_is_offline_nonadvancing_and_plan_independent(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = _run_emergency(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    assert receipt["recorded_at_utc"] is None
    assert receipt["host"] is None
    assert receipt["outcome"]["reason_codes"] == ["terminal-assembly-failed"]
    assert receipt["diagnostics"] == {
        "last_completed_stage": "attempt-created",
        "unexpected_exception_type": "ProbeError",
    }
    monkeypatch.setattr(VERIFIER, "PLAN_PATH", tmp_path / "absent-plan.json")
    monkeypatch.setattr(
        VERIFIER.subprocess,
        "run",
        lambda *_args, **_kwargs: pytest.fail("emergency verifier launched subprocess"),
    )
    before = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in result.run_root.iterdir()
        if path.is_file()
    }
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    after = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in result.run_root.iterdir()
        if path.is_file()
    }
    assert before == after
    assert verified["status"] == "verified-invocation-failed-retained"
    assert verified["target_compile_established"] is False
    assert verified["offline_nonadvancing"] is True
    assert verified["advances_to_f0"] is False
    assert verified["authority"] == VERIFIER.AUTHORITY


@pytest.mark.parametrize(
    "mutation",
    (
        "root-key",
        "recorded-time",
        "host",
        "diagnostics-stage",
        "diagnostics-token",
        "execution-count",
        "error-message",
        "launcher-policy",
        "claim-path",
    ),
)
def test_emergency_receipt_rejects_every_recanonicalized_schema_mutation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    result = _run_emergency(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    if mutation == "root-key":
        receipt["unexpected"] = None
    elif mutation == "recorded-time":
        receipt["recorded_at_utc"] = "2026-07-30T00:00:00.000000Z"
    elif mutation == "host":
        receipt["host"] = {
            "architecture": "x86_64",
            "hostname": "synthetic",
            "os_name": "posix",
            "python": "3.12.0",
            "uid": 1000,
        }
    elif mutation == "diagnostics-stage":
        receipt["diagnostics"]["last_completed_stage"] = "lock-release-complete"
    elif mutation == "diagnostics-token":
        receipt["diagnostics"]["unexpected_exception_type"] = "bad-token"
    elif mutation == "execution-count":
        receipt["execution"]["version_probe_invocations"] = 1
    elif mutation == "error-message":
        receipt["errors"][0]["message"] = "changed"
    elif mutation == "launcher-policy":
        receipt["launcher_custody"]["policy"]["sole_sdk_sif"] = "/tmp/sdk.sif"
    elif mutation == "claim-path":
        receipt["claim"]["path"] = "/tmp/attempt.claim"
    else:
        raise AssertionError(mutation)
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


def test_claim_postcommit_failure_is_exact_normal_terminal_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = _run_claim_postcommit_failure(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    assert (
        result.run_root.joinpath(RUNNER.CLAIM_NAME).read_bytes() == RUNNER.CLAIM_BYTES
    )
    assert receipt["outcome"]["reason_codes"] == ["attempt-claim-postcommit-failed"]
    assert receipt["errors"][0]["step"] == "attempt"
    assert receipt["diagnostics"] == {
        "last_completed_stage": "lock-release-complete",
        "unexpected_exception_type": None,
    }
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    assert verified["status"] == "verified-invocation-failed-retained"
    assert verified["target_compile_established"] is False
    assert verified["advances_to_f0"] is False
    assert verified["authority"] == VERIFIER.AUTHORITY


@pytest.mark.parametrize(
    "mutation",
    ("diagnostics-stage", "diagnostics-token", "step", "later-evidence"),
)
def test_claim_postcommit_failure_rejects_stage_or_diagnostic_relabel(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    result = _run_claim_postcommit_failure(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    if mutation == "diagnostics-stage":
        receipt["diagnostics"]["last_completed_stage"] = "lock-acquired"
    elif mutation == "diagnostics-token":
        receipt["diagnostics"]["unexpected_exception_type"] = "OSError"
    elif mutation == "step":
        receipt["errors"][0]["step"] = "identity"
    elif mutation == "later-evidence":
        receipt["exclusivity"]["census_pre"] = []
    else:
        raise AssertionError(mutation)
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


@pytest.mark.parametrize(
    "mutation",
    (
        "authority",
        "compiler-count",
        "stream",
        "output",
        "output-entry-count",
        "output-root-path",
        "output-root-mode",
        "git",
        "repository-control",
        "closure-builder-control",
        "closure-schema-control",
        "seal-manifest-schema-control",
        "closure-builder-tag",
        "closure-schema-tag",
        "seal-manifest-schema-tag",
        "source",
        "control-alias-link",
        "environment-literal",
        "environment-sha",
        "tmpdir-root",
        "launcher-tree",
        "launcher-shadow",
        "launcher-aggregate",
        "lock-release",
        "diagnostics",
        "host",
        "recorded-time",
        "monitor",
    ),
)
def test_verifier_rejects_recanonicalized_adversarial_receipt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    result = _run(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    if mutation == "authority":
        receipt["authority"]["compiler_observation"] = False
    elif mutation == "compiler-count":
        receipt["execution"]["compiler_invocations"] = 0
    elif mutation == "stream":
        receipt["execution"]["compile"]["stdout"]["sha256"] = "0" * 64
    elif mutation == "output":
        receipt["output"]["tree_sha256"] = "0" * 64
    elif mutation == "output-entry-count":
        receipt["output"]["entry_count"] = 2
    elif mutation == "output-root-path":
        receipt["output"]["root"]["path"] = "/tmp/out"
    elif mutation == "output-root-mode":
        receipt["output"]["root"]["mode_octal"] = "0777"
    elif mutation == "git":
        receipt["git"]["message_fields"]["plan-sha256"] = "0" * 64
    elif mutation == "repository-control":
        receipt["repository_controls"]["before"]["verifier"]["sha256"] = "0" * 64
        receipt["repository_controls"]["after"]["verifier"]["sha256"] = "0" * 64
    elif mutation in {
        "closure-builder-control",
        "closure-schema-control",
        "seal-manifest-schema-control",
    }:
        name = mutation.removesuffix("-control").replace("-", "_")
        receipt["repository_controls"]["before"][name]["sha256"] = "0" * 64
        receipt["repository_controls"]["after"][name]["sha256"] = "0" * 64
    elif mutation in {
        "closure-builder-tag",
        "closure-schema-tag",
        "seal-manifest-schema-tag",
    }:
        field = mutation.removesuffix("-tag") + "-sha256"
        receipt["git"]["message_fields"][field] = "0" * 64
    elif mutation == "source":
        receipt["source"]["repository_before"][0]["sha256"] = "0" * 64
    elif mutation == "control-alias-link":
        for phase in ("before", "after"):
            alias = next(
                row
                for row in receipt["controls"][phase]
                if row["role"] == "singularity_alias"
            )
            alias["link_text"] = "wrong-target"
    elif mutation == "environment-literal":
        receipt["environment"]["literal"]["PATH"] = "/usr/bin:/bin"
    elif mutation == "environment-sha":
        receipt["environment"]["sha256"] = "0" * 64
    elif mutation == "tmpdir-root":
        receipt["environment"]["tmpdir"]["before"]["root"]["path"] = "/tmp"
    elif mutation == "launcher-tree":
        for phase in ("before", "after"):
            receipt["launcher_custody"][phase]["sdk_directory"]["tree_sha256"] = (
                "0" * 64
            )
    elif mutation == "launcher-shadow":
        receipt["launcher_custody"]["before"]["sdk_shadow_paths_absent"].append(
            f"{RUNNER.SDK_DIRECTORY_TEXT}/bash"
        )
    elif mutation == "launcher-aggregate":
        receipt["launcher_custody"]["custody_requirements_satisfied"] = False
    elif mutation == "lock-release":
        lock = receipt["exclusivity"]["lock"]
        lock["release_completed"] = False
        lock["release_error_type"] = "OSError"
        lock["release_result"] = "error"
    elif mutation == "diagnostics":
        receipt["diagnostics"]["last_completed_stage"] = "compile-complete"
    elif mutation == "host":
        receipt["host"]["hostname"] = ""
    elif mutation == "recorded-time":
        receipt["recorded_at_utc"] = "2026-07-30T00:00:00Z"
    elif mutation == "monitor":
        receipt["exclusivity"]["monitor"]["anomalies"] = [{"synthetic": True}]
    else:
        raise AssertionError(mutation)
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


def test_verifier_rejects_sidecar_and_claim_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _run(tmp_path, monkeypatch)
    sidecar = result.receipt_path.with_name(RUNNER.SIDECAR_NAME)
    sidecar.write_bytes(b"0" * 64 + b"  wrong.json\n")
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)

    result = _run(tmp_path / "missing-sidecar", monkeypatch)
    result.receipt_path.with_name(RUNNER.SIDECAR_NAME).unlink()
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)

    result = _run(tmp_path / "claim", monkeypatch)
    result.run_root.joinpath(RUNNER.CLAIM_NAME).write_bytes(b"mutated\n")
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


def test_same_host_mode_is_explicit_read_only_and_still_nonadvancing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _run(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    calls: list[str] = []
    monkeypatch.setattr(VERIFIER, "CAMPAIGN_ROOT", result.run_root)
    monkeypatch.setattr(
        VERIFIER,
        "_same_host_control_checks",
        lambda: calls.append("controls"),
    )
    monkeypatch.setattr(
        VERIFIER,
        "_same_host_git",
        lambda _git: calls.append("git"),
    )
    monkeypatch.setattr(
        VERIFIER,
        "_inventory_live_output",
        lambda _root: {
            row["path"]: {
                "sha256": row["sha256"],
                "size_bytes": row["size_bytes"],
            }
            for row in receipt["output"]["files"]
        },
    )
    monkeypatch.setattr(VERIFIER, "_same_uid_relevant_processes", list)
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path, same_host=True)
    assert calls == ["controls", "git"]
    assert verified["same_host_checks_performed"] is True
    assert verified["offline_nonadvancing"] is False
    assert verified["advances_to_f0"] is False


def test_same_host_git_probe_uses_absolute_executable_and_sterile_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, object]] = []

    def fake_run(argv: tuple[str, ...], **kwargs: object) -> object:
        calls.append({"argv": argv, **kwargs})
        return SimpleNamespace(returncode=0, stdout=b"HEAD\n", stderr=b"")

    monkeypatch.setattr(VERIFIER.subprocess, "run", fake_run)
    assert VERIFIER._git_text("rev-parse", "--abbrev-ref", "HEAD") == "HEAD\n"
    assert calls == [
        {
            "argv": (
                VERIFIER.HOST_GIT_PATH_TEXT,
                *VERIFIER.GIT_GLOBAL_OPTIONS,
                "rev-parse",
                "--abbrev-ref",
                "HEAD",
            ),
            "capture_output": True,
            "check": False,
            "cwd": VERIFIER.REPOSITORY_ROOT,
            "env": VERIFIER.GIT_ENVIRONMENT,
            "shell": False,
            "stdin": VERIFIER.subprocess.DEVNULL,
            "timeout": 10,
        }
    ]
    assert set(calls[0]["env"]) == {
        "GIT_CONFIG_GLOBAL",
        "GIT_CONFIG_NOSYSTEM",
        "GIT_NO_REPLACE_OBJECTS",
        "GIT_OPTIONAL_LOCKS",
        "GIT_PAGER",
        "GIT_TERMINAL_PROMPT",
        "HOME",
        "LANG",
        "LC_ALL",
        "PAGER",
        "PATH",
        "TZ",
    }


def test_same_host_argument_and_plan_schema_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _run(tmp_path, monkeypatch)
    with pytest.raises(TypeError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path, same_host="yes")
    plan = json.loads(VERIFIER.PLAN_PATH.read_bytes())
    plan["unexpected"] = True
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER._validate_plan(plan)
    plan = json.loads(VERIFIER.PLAN_PATH.read_bytes())
    plan["git_custody"]["unexpected"] = True
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER._validate_plan(plan)
    plan = json.loads(VERIFIER.PLAN_PATH.read_bytes())
    plan["environment"]["literal"]["TMPDIR"] = "/tmp"
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER._validate_plan(plan)
    plan = json.loads(VERIFIER.PLAN_PATH.read_bytes())
    plan["launcher_custody"]["sole_sdk_sif"] = "/tmp/sdk.sif"
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER._validate_plan(plan)
    plan = json.loads(VERIFIER.PLAN_PATH.read_bytes())
    plan["d0r3_predecessor"]["advances_to_target_compile"] = True
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER._validate_plan(plan)


def test_frozen_protocol_literals_are_posix_and_version_probe_is_absolute() -> None:
    path_values = (
        RUNNER.EXPECTED_REPOSITORY_ROOT_TEXT,
        RUNNER.EVIDENCE_ROOT_TEXT,
        RUNNER.SHARED_LOCK_PATH_TEXT,
        RUNNER.SDK_DIRECTORY_TEXT,
        RUNNER.SIF_PATH_TEXT,
        RUNNER.SINGULARITY_PATH_TEXT,
        RUNNER.VERSION_PROBE_EXECUTION_PATH,
        *(
            RUNNER.TARGET_ENVIRONMENT_LITERAL[name]
            for name in (
                "APPTAINER_CACHEDIR",
                "APPTAINER_TMPDIR",
                "CEREBRAS_INSTALL_PATH",
                "HOME",
                "PATH",
                "TMPDIR",
            )
        ),
    )
    assert all(value.startswith("/") for value in path_values)
    assert all(
        "\\" not in value for value in RUNNER.TARGET_ENVIRONMENT_LITERAL.values()
    )
    assert RUNNER.VERSION_ARGV == (RUNNER.VERSION_PROBE_EXECUTION_PATH, "--version")
    assert VERIFIER.VERSION_PROBE_EXECUTION_PATH == RUNNER.VERSION_PROBE_EXECUTION_PATH


@pytest.mark.parametrize(
    ("kind", "reason"),
    (
        ("version", "version-probe-failed"),
        ("tree-race", "output-tree-raced"),
        ("monitor", "process-monitor-anomaly"),
        ("monitor-stop", "process-monitor-anomaly"),
    ),
)
def test_outcome_aware_verifier_accepts_consumed_terminal_failure_shapes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
    reason: str,
) -> None:
    result = _run_terminal_failure(tmp_path, monkeypatch, kind=kind)
    receipt = json.loads(result.receipt_path.read_bytes())
    assert receipt["outcome"]["reason_codes"] == [reason]
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    assert verified["status"] == "verified-invocation-failed-retained"
    assert verified["target_compile_established"] is False
    assert verified["advances_to_f0"] is False
    assert verified["offline_nonadvancing"] is True
    assert verified["authority"] == VERIFIER.AUTHORITY
    if kind == "monitor-stop":
        assert receipt["exclusivity"]["monitor"] == {
            "anomalies": [
                {"error_type": "RuntimeError", "monitor_failed": True}
            ],
            "complete": False,
            "interval_milliseconds": 50,
            "observed_relevant_processes": [],
            "sample_count": 0,
        }


@pytest.mark.parametrize("mutation", ("count", "error", "promotion"))
def test_terminal_failure_mutations_never_become_eligible(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    result = _run_terminal_failure(tmp_path, monkeypatch, kind="version")
    receipt = json.loads(result.receipt_path.read_bytes())
    if mutation == "count":
        receipt["execution"]["compiler_invocations"] = 1
    elif mutation == "error":
        receipt["errors"][0]["code"] = "different-code"
    else:
        receipt["outcome"]["target_compile_established"] = True
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


@pytest.mark.parametrize(
    ("kind", "new_reason", "new_step"),
    (
        ("version", "output-tree-raced", "output"),
        ("tree-race", "version-probe-failed", "version-probe"),
        ("tree-race", "compiler-process-incomplete", "compiler"),
        ("monitor", "endpoint-environment-present", "environment"),
        ("monitor-stop", "version-probe-failed", "version-probe"),
    ),
)
def test_terminal_failure_reason_relabel_is_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
    new_reason: str,
    new_step: str,
) -> None:
    result = _run_terminal_failure(tmp_path, monkeypatch, kind=kind)
    receipt = json.loads(result.receipt_path.read_bytes())
    receipt["outcome"]["reason_codes"] = [new_reason]
    receipt["errors"][0].update(
        {
            "code": new_reason,
            "message": "recanonicalized inconsistent reason",
            "step": new_step,
        }
    )
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


def test_compiler_stage_rejects_corrupted_version_observation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _run_terminal_failure(tmp_path, monkeypatch, kind="tree-race")
    receipt = json.loads(result.receipt_path.read_bytes())
    payload = b"CSL version altered\n"
    receipt["execution"]["version_probe"]["stdout"] = RUNNER._stream_record(
        payload,
        len(payload),
        hashlib.sha256(payload).hexdigest(),
        False,
    )
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


def test_negative_compiler_exit_binds_only_to_incomplete_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _run_terminal_failure(tmp_path, monkeypatch, kind="tree-race")
    receipt = json.loads(result.receipt_path.read_bytes())
    receipt["execution"]["compile"]["exit_status"] = -9
    receipt["outcome"]["reason_codes"] = ["compiler-process-incomplete"]
    receipt["errors"][0].update(
        {
            "code": "compiler-process-incomplete",
            "message": "compiler exited by signal",
            "step": "compiler",
        }
    )
    _rewrite(result, receipt)
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    assert verified["status"] == "verified-invocation-failed-retained"
    assert verified["target_compile_established"] is False


def test_compiled_output_invalid_requires_exit_zero_and_stable_invalid_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _run(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    core = {"directories": [], "files": []}
    receipt["output"] = {
        **core,
        "entry_count": 0,
        "exists": False,
        "root": None,
        "total_bytes": 0,
        "tree_sha256": RUNNER._sha(RUNNER._canonical(core)),
    }
    receipt["outcome"]["status"] = "invocation-failed-retained"
    receipt["outcome"]["compiler_observation_recorded"] = False
    receipt["outcome"]["eligible_for_f0_closure"] = False
    receipt["outcome"]["output_custody_recorded"] = False
    receipt["outcome"]["target_compile_established"] = False
    receipt["outcome"]["interpretation"] = RUNNER.FAILURE_OUTCOME_INTERPRETATION
    receipt["outcome"]["reason_codes"] = ["compiled-output-invalid"]
    receipt["errors"] = []
    _rewrite(result, receipt)
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    assert verified["status"] == "verified-invocation-failed-retained"

    receipt["execution"]["compile"]["exit_status"] = -9
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


@pytest.mark.parametrize(
    "mutation",
    (
        "record-digest",
        "scan-digest",
        "lock-cross-bind",
        "readiness-authority",
        "readiness-launch-counts",
        "qualified-symlink",
    ),
)
def test_independent_verifier_rejects_readiness_forgery(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    result = _run(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    readiness = receipt["readiness"]
    record = readiness["record"]
    if mutation == "record-digest":
        readiness["record_sha256"] = "0" * 64
    elif mutation == "scan-digest":
        record["scans"]["first_sha256"] = "0" * 64
        readiness["record_sha256"] = RUNNER._sha(RUNNER._canonical(record) + b"\n")
    elif mutation == "lock-cross-bind":
        record["shared_lock"]["descriptor"] += 1
        readiness["record_sha256"] = RUNNER._sha(RUNNER._canonical(record) + b"\n")
    elif mutation == "readiness-authority":
        record["authority"]["compiler_observation"] = True
        readiness["record_sha256"] = RUNNER._sha(RUNNER._canonical(record) + b"\n")
    elif mutation == "readiness-launch-counts":
        record["launch_counts"]["compiler"] = 1
        readiness["record_sha256"] = RUNNER._sha(RUNNER._canonical(record) + b"\n")
    else:
        row = {
            "ctime_ns": 1,
            "device": 1,
            "gid": 1000,
            "inode": 2,
            "link_text": "target",
            "mode_octal": "0777",
            "mtime_ns": 1,
            "nlink": 1,
            "path": "forged-link",
            "size_bytes": 6,
            "type": "symlink",
            "uid": 1000,
        }
        for label in ("first", "second"):
            snapshot = record["scans"][label]
            snapshot["entries"] = [copy.deepcopy(row)]
            snapshot["entry_count"] = 1
            snapshot["tree_sha256"] = RUNNER._sha(
                RUNNER._canonical(
                    {"entries": snapshot["entries"], "root": snapshot["root"]}
                )
            )
            record["scans"][f"{label}_sha256"] = RUNNER._sha(
                RUNNER._canonical(snapshot)
            )
        readiness["record_sha256"] = RUNNER._sha(RUNNER._canonical(record) + b"\n")
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


@pytest.mark.parametrize(("reason", "step"), NORMAL_PROBE_ERROR_BINDINGS)
def test_every_normal_runner_probe_error_has_one_exact_verifier_binding(
    reason: str,
    step: str,
) -> None:
    matching = [
        group
        for group, reasons in VERIFIER.TERMINAL_REASON_GROUPS.items()
        if reason in reasons
    ]
    assert matching == [step]


def test_terminal_reason_groups_are_immutable_duplicate_free_and_exact() -> None:
    flattened = [
        (reason, step)
        for step, reasons in VERIFIER.TERMINAL_REASON_GROUPS.items()
        for reason in reasons
    ]
    assert len(flattened) == len({reason for reason, _step in flattened})
    assert set(flattened) == set(NORMAL_PROBE_ERROR_BINDINGS)
    with pytest.raises(TypeError):
        VERIFIER.TERMINAL_REASON_GROUPS["synthetic"] = frozenset()  # type: ignore[index]


def test_non_normal_probe_error_allowlist_is_frozen_and_exhaustive() -> None:
    all_bindings = _literal_runner_probe_error_bindings()
    assert NON_NORMAL_PROBE_ERROR_BINDINGS <= all_bindings
    assert all_bindings == (
        frozenset(NORMAL_PROBE_ERROR_BINDINGS) | NON_NORMAL_PROBE_ERROR_BINDINGS
    )


def test_verifier_v2_namespace_and_policies_match_canonical_generator() -> None:
    plan = PLAN_V2.build_plan_v2()
    VERIFIER._validate_plan(copy.deepcopy(plan))
    assert VERIFIER.PLAN_PATH == PLAN_V2.PLAN_PATH
    assert VERIFIER.EXPECTED_REPOSITORY_ROOT_TEXT == PLAN_V2.SOURCE_ROOT_TEXT
    assert VERIFIER.CAMPAIGN_ROOT_TEXT == PLAN_V2.CAMPAIGN_ROOT_TEXT
    assert VERIFIER.SHARED_LOCK_PATH == PLAN_V2.SHARED_LOCK_PATH_TEXT
    assert VERIFIER.CLAIM_BYTES == plan["claim_policy"][
        "attempt_claim_text"
    ].encode("ascii")
    assert VERIFIER.PLAN_SCHEMA == PLAN_V2.PLAN_SCHEMA
    assert VERIFIER.PLAN_VERSION == PLAN_V2.PLAN_VERSION == 2
    assert VERIFIER.RECEIPT_SCHEMA == PLAN_V2.RECEIPT_SCHEMA
    assert VERIFIER.RECEIPT_VERSION == PLAN_V2.RECEIPT_VERSION == 2
    assert VERIFIER.RESULT_SCHEMA == PLAN_V2.VERIFICATION_SCHEMA
    assert VERIFIER.RESULT_VERSION == PLAN_V2.VERIFICATION_VERSION == 2
    assert VERIFIER.TARGET_SOURCE_TAG == PLAN_V2.TARGET_SOURCE_TAG
    assert VERIFIER.TAG_NARRATIVE == PLAN_V2.TAG_NARRATIVE
    assert VERIFIER.TAG_FIELD_ORDER == PLAN_V2.TAG_FIELD_ORDER
    assert VERIFIER.PRECLAIM_FAILURE_POLICY == plan["preclaim_failure_policy"]
    assert VERIFIER.CLOSURE_POLICY == plan["closure_policy"]
    assert set(plan["repository_controls"]) == {
        "closure_builder",
        "closure_schema",
        "seal_manifest_schema",
        "launcher",
        "readiness",
        "runner",
        "verifier",
        "version_probe",
    }
    assert set(_repository_control_records()) == {
        "closure_builder",
        "closure_schema",
        "seal_manifest_schema",
        "launcher",
        "readiness",
        "runner",
        "verifier",
    }


@pytest.mark.parametrize(
    "mutation",
    (
        "preclaim-status",
        "preclaim-child-count",
        "preclaim-extra-key",
        "closure-mode",
        "closure-output",
        "core-seal",
        "closure-extra-key",
    ),
)
def test_verifier_rejects_any_v2_policy_drift(mutation: str) -> None:
    plan = PLAN_V2.build_plan_v2()
    if mutation == "preclaim-status":
        plan["preclaim_failure_policy"]["status"] = "changed"
    elif mutation == "preclaim-child-count":
        plan["preclaim_failure_policy"]["launch_counts"]["child_process"] = 1
    elif mutation == "preclaim-extra-key":
        plan["preclaim_failure_policy"]["unexpected"] = False
    elif mutation == "closure-mode":
        plan["closure_policy"]["required_verification_modes"] = ["offline"]
    elif mutation == "closure-output":
        plan["closure_policy"]["output_path"] = "changed.json"
    elif mutation == "core-seal":
        plan["closure_policy"]["core_seal"]["tar_mtime"] = 1
    else:
        plan["closure_policy"]["unexpected"] = False
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER._validate_plan(plan)


def test_verifier_uses_fresh_d0r4_namespace_selectively() -> None:
    assert "d0r4_target_v2/package" in VERIFIER.SOURCE_ROOT.as_posix()
    assert "exp016-d0r4-target-compile-v2" in VERIFIER.CAMPAIGN_ROOT_TEXT
    assert "wafer-qeq-d0r4-target-source-v2" in VERIFIER.EXPECTED_REPOSITORY_ROOT_TEXT
    assert VERIFIER.TARGET_SOURCE_TAG == "private-d0r4-exp016-target-source-v2"
    assert VERIFIER.PLAN_SCHEMA.endswith(".v2")
    assert VERIFIER.RECEIPT_SCHEMA.endswith(".v2")
    assert VERIFIER.RESULT_SCHEMA.endswith(".v2")
    assert VERIFIER.VERSION_PROBE_PATH.name.endswith("_v1")
    assert VERIFIER.READINESS_SCHEMA == PLAN_V2.READINESS_SCHEMA
    assert VERIFIER.PRECLAIM_FAILURE_SCHEMA == PLAN_V2.PRECLAIM_FAILURE_SCHEMA
    assert VERIFIER.CLOSURE_SCHEMA == PLAN_V2.CLOSURE_SCHEMA
    assert VERIFIER.CLOSURE_VERSION == PLAN_V2.CLOSURE_VERSION == 2
    assert VERIFIER.D0R3_PREDECESSOR["source_tag"].endswith("-v1")
    assert VERIFIER.D0R3_PREDECESSOR["evidence_tag"].endswith("-v1")


def test_verifier_readiness_contract_matches_producer_and_runner_exactly() -> None:
    assert VERIFIER.AUTHORITY["compiler_observation"] is True
    assert VERIFIER.READINESS_AUTHORITY["compiler_observation"] is False
    assert VERIFIER.READINESS_AUTHORITY is not VERIFIER.AUTHORITY
    assert not any(VERIFIER.READINESS_AUTHORITY.values())
    assert VERIFIER.READINESS_AUTHORITY == RUNNER.READINESS_AUTHORITY
    assert VERIFIER.READINESS_AUTHORITY == READINESS.AUTHORITY
    assert VERIFIER.READINESS_ZERO_LAUNCH_COUNTS == (
        RUNNER.READINESS_ZERO_LAUNCH_COUNTS
    )
    assert VERIFIER.READINESS_ZERO_LAUNCH_COUNTS == READINESS.ZERO_LAUNCH_COUNTS
    assert VERIFIER.SDK_READINESS_POLICY["record_authority"] == (
        VERIFIER.READINESS_AUTHORITY
    )


def test_receipt_keeps_compile_authority_separate_from_readiness_authority(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = _run(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    assert receipt["authority"] == VERIFIER.AUTHORITY
    assert receipt["authority"]["compiler_observation"] is True
    nested = receipt["readiness"]["record"]["authority"]
    assert nested == VERIFIER.READINESS_AUTHORITY
    assert nested["compiler_observation"] is False
    assert not any(nested.values())
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    assert verified["authority"] == VERIFIER.AUTHORITY
