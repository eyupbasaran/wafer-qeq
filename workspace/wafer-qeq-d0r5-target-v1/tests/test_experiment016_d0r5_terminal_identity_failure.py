"""End-to-end D0R5 identity-failure receipt and closure regressions."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, relative: str) -> object:
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


RUNNER = _load(
    "_waferqeq_test_d0r5_terminal_runner",
    "tools/run_exp016_d0r5_target_compile_v1.py",
)
VERIFIER = _load(
    "_waferqeq_test_d0r5_terminal_verifier",
    "tools/verify_exp016_d0r5_target_compile_receipt_v1.py",
)
BUILDER = _load(
    "_waferqeq_test_d0r5_terminal_builder",
    "tools/build_exp016_d0r5_target_compile_closure_record_v1.py",
)


def _process(*, version: bool, exit_status: int = 0) -> object:
    stdout = RUNNER.EXPECTED_VERSION_STDOUT if version else b""
    stderr = b"" if version else b"compiler note\n"
    return RUNNER.ProcessResult(
        started_utc="2026-08-02T00:00:00.000000Z",
        ended_utc="2026-08-02T00:00:00.001000Z",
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


def _exec_state() -> dict[str, object]:
    state = next(
        row
        for row in RUNNER.SDK_DEBUG_SHELL_COMPILE_EXEC_STATES
        if row[0] == RUNNER.REQUIRED_SDK_DEBUG_SHELL_EXEC_STATE
    )
    return {
        "argv": list(state[2]),
        "executable": state[1],
        "pid": 501,
        "ppid": 500,
    }


class _Monitor:
    def start(self) -> None:
        return None

    def stop(self) -> dict[str, object]:
        return {
            "anomalies": [],
            "complete": True,
            "interval_milliseconds": 50,
            "observed_relevant_processes": [_exec_state()],
            "sample_count": 2,
        }


def _controls() -> list[dict[str, object]]:
    rows = copy.deepcopy(list(RUNNER.CONTROL_SPECS))
    for row in rows:
        if row["role"] == "version_probe":
            row["path"] = RUNNER.VERSION_PROBE_EXECUTION_PATH
    return rows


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
            f"{RUNNER.SDK_DIRECTORY_TEXT}/{name}"
            for name in RUNNER.SDK_SHADOW_NAMES
        ],
        "singularity_path_resolution": RUNNER.SINGULARITY_PATH_TEXT,
        "sole_sdk_sif": RUNNER.SIF_PATH_TEXT,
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
    relatives = {
        "closure_builder": RUNNER.CLOSURE_BUILDER_RELATIVE_PATH,
        "closure_schema": RUNNER.CLOSURE_SCHEMA_RELATIVE_PATH,
        "seal_manifest_schema": RUNNER.SEAL_MANIFEST_SCHEMA_RELATIVE_PATH,
        "launcher": RUNNER.LAUNCHER_RELATIVE_PATH,
        "readiness": "tools/exp016_d0r2_sdk_readiness.py",
        "runner": "tools/run_exp016_d0r5_target_compile_v1.py",
        "verifier": "tools/verify_exp016_d0r5_target_compile_receipt_v1.py",
    }
    records = {}
    for name, path in paths.items():
        payload = path.read_bytes()
        protocol_path = (
            f"{RUNNER.EXPECTED_REPOSITORY_ROOT_TEXT}/{relatives[name]}"
        )
        records[name] = {
            "mode_octal": "0755" if name == "launcher" else "0644",
            "path": protocol_path,
            "resolved_path": protocol_path,
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size_bytes": len(payload),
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
        RUNNER,
        "_tmpdir_snapshot",
        lambda _attempt: copy.deepcopy(tmpdir),
    )
    monkeypatch.setattr(
        RUNNER,
        "_repository_controls_snapshot",
        lambda: copy.deepcopy(repository_controls),
    )
    monkeypatch.setattr(RUNNER, "_file_identity", file_identity)


def _normalized_plan_loader(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> object:
    plan = json.loads(RUNNER.PLAN_PATH.read_bytes())
    raw = RUNNER._canonical(plan) + b"\n"
    plan_path = tmp_path / "normalized-plan.json"
    plan_path.write_bytes(raw)
    monkeypatch.setattr(VERIFIER, "PLAN_PATH", plan_path)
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
    return RUNNER._readiness_module()._lock_identity_record(  # type: ignore[attr-defined]
        info,
        descriptor=descriptor,
        path=PurePosixPath(RUNNER.SHARED_LOCK_PATH_TEXT),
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
        "tree_sha256": RUNNER._sha(
            RUNNER._canonical({"entries": [], "root": root})
        ),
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


def _failure(
    kind: str,
) -> tuple[str, str, str]:
    output_root = f"{RUNNER.TARGET_CAMPAIGN_ROOT_TEXT}/source/out"
    if kind == "file-permission":
        return (
            "file-writable-by-others",
            "identity",
            f"unsafe permissions: {output_root}/out.json",
        )
    if kind == "file-race":
        return (
            "file-raced",
            "identity",
            f"file changed: {output_root}/bin/out_0_0.elf",
        )
    if kind == "root-permission":
        return (
            "output-writable-by-others",
            "output",
            "output root is group/other writable",
        )
    if kind == "nested-permission":
        return (
            "output-writable-by-others",
            "output",
            "output directory is group/other writable: bin/nested",
        )
    raise AssertionError(kind)


def _run_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    kind: str = "file-permission",
    compiler_exit: int = 0,
) -> object:
    monkeypatch.setattr(RUNNER, "_git_custody", _fake_git)
    _install_protocol_fixtures(monkeypatch)
    load_plan = _normalized_plan_loader(tmp_path, monkeypatch)
    process_calls = 0

    def acquire(_path: Path) -> object:
        return RUNNER.HeldLock(9, _lock_record(9), lambda: None)

    def process(
        _argv: tuple[str, ...],
        _cwd: Path,
        _timeout: int,
        _maximum: int,
        _environment: dict[str, str],
    ) -> object:
        nonlocal process_calls
        process_calls += 1
        return _process(
            version=process_calls == 1,
            exit_status=0 if process_calls == 1 else compiler_exit,
        )

    def output(_workspace: object) -> dict[str, object]:
        code, step, message = _failure(kind)
        raise RUNNER.ProbeError(code, step, message)

    hooks = RUNNER.Hooks(
        platform_ok=lambda: True,
        create_attempt=_create_attempt,
        acquire_lock=acquire,
        census=list,
        unexpected=lambda _rows: [],
        monitor_factory=_Monitor,
        forbidden_environment=lambda: ([], []),
        load_plan=load_plan,
        source_snapshot=lambda: _source_records(working_copy=False),
        control_snapshot=_controls,
        launcher_snapshot=_launcher_snapshot,
        prepare_workspace=RUNNER._prepare_workspace,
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
        _evidence_root=tmp_path / "evidence",
        _hooks=hooks,
    )
    assert result.exit_status == 1
    return result


def _rewrite(result: object, receipt: dict[str, object]) -> None:
    raw = VERIFIER.canonical_json_bytes(receipt) + b"\n"
    result.receipt_path.write_bytes(raw)
    result.receipt_path.with_name(RUNNER.SIDECAR_NAME).write_bytes(
        (
            f"{hashlib.sha256(raw).hexdigest()}  {RUNNER.RECEIPT_NAME}\n"
        ).encode("ascii")
    )


def _secure_output() -> dict[str, object]:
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


@pytest.mark.parametrize(
    "kind",
    (
        "file-permission",
        "file-race",
        "root-permission",
        "nested-permission",
    ),
)
@pytest.mark.parametrize("compiler_exit", (0, 1))
def test_complete_terminal_verifier_accepts_exact_output_inventory_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
    compiler_exit: int,
) -> None:
    result = _run_failure(
        tmp_path,
        monkeypatch,
        kind=kind,
        compiler_exit=compiler_exit,
    )
    receipt = json.loads(result.receipt_path.read_bytes())
    code, step, message = _failure(kind)
    assert receipt["errors"] == [
        {"code": code, "message": message, "step": step}
    ]
    assert receipt["execution"]["version_probe_invocations"] == 1
    assert receipt["execution"]["compiler_invocations"] == 1
    assert receipt["output"] is None
    assert receipt["diagnostics"] == {
        "last_completed_stage": "lock-release-complete",
        "unexpected_exception_type": None,
    }
    assert receipt["exclusivity"]["census_pre"] == []
    assert receipt["exclusivity"]["census_post"] == []
    assert receipt["exclusivity"]["unexpected_pre"] == []
    assert receipt["exclusivity"]["unexpected_post"] == []
    assert receipt["exclusivity"]["lock"]["release_result"] == "released"
    assert receipt["source"]["repository_after"] is None
    assert receipt["source"]["working_copy_after"] is None
    assert receipt["controls"]["after"] is None
    assert receipt["repository_controls"]["after"] is None
    assert receipt["environment"]["tmpdir"]["after"] is None
    assert receipt["launcher_custody"]["after"] is None
    assert receipt["outcome"] == {
        "advances_to_f0": False,
        "compiler_observation_recorded": False,
        "eligible_for_f0_closure": False,
        "interpretation": RUNNER.FAILURE_OUTCOME_INTERPRETATION,
        "output_custody_recorded": False,
        "reason_codes": [code],
        "status": "invocation-failed-retained",
        "target_compile_established": False,
    }
    verified = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    assert verified["status"] == "verified-invocation-failed-retained"
    assert verified["compiler_observation_authenticated"] is False
    assert verified["output_custody_authenticated"] is False
    assert verified["eligible_for_f0_closure"] is False
    assert verified["target_compile_established"] is False
    assert verified["advances_to_f0"] is False


@pytest.mark.parametrize(
    "mutation",
    (
        "path-is-output-root",
        "path-outside-output",
        "path-not-normalized",
        "missing-pre-state",
        "repository-after",
        "working-copy-after",
        "controls-after",
        "repository-controls-after",
        "tmpdir-after",
        "launcher-after",
        "output-present",
        "diagnostics-not-complete",
        "monitor-missing-descendant",
        "post-census-absent",
        "post-census-unexpected",
        "lock-release-failed",
        "compiler-not-clean",
        "runtime-launch",
        "simulator-launch",
        "wse-launch",
        "advances-to-f0",
        "compiler-observation-recorded",
        "eligible-for-f0-closure",
        "output-custody-recorded",
        "target-compile-established",
    ),
)
def test_complete_terminal_verifier_rejects_neighboring_mutations(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    result = _run_failure(tmp_path, monkeypatch)
    receipt = json.loads(result.receipt_path.read_bytes())
    output_root = f"{RUNNER.TARGET_CAMPAIGN_ROOT_TEXT}/source/out"
    if mutation == "path-is-output-root":
        receipt["errors"][0]["message"] = f"unsafe permissions: {output_root}"
    elif mutation == "path-outside-output":
        receipt["errors"][0]["message"] = (
            f"unsafe permissions: {RUNNER.TARGET_CAMPAIGN_ROOT_TEXT}/source/pe.csl"
        )
    elif mutation == "path-not-normalized":
        receipt["errors"][0]["message"] = (
            f"unsafe permissions: {output_root}/bin/../out.json"
        )
    elif mutation == "missing-pre-state":
        receipt["source"]["working_copy_before"] = None
    elif mutation == "repository-after":
        receipt["source"]["repository_after"] = copy.deepcopy(
            receipt["source"]["repository_before"]
        )
        receipt["source"]["repository_unchanged"] = True
    elif mutation == "working-copy-after":
        receipt["source"]["working_copy_after"] = copy.deepcopy(
            receipt["source"]["working_copy_before"]
        )
        receipt["source"]["working_copy_unchanged"] = True
    elif mutation == "controls-after":
        receipt["controls"]["after"] = copy.deepcopy(
            receipt["controls"]["before"]
        )
        receipt["controls"]["unchanged"] = True
    elif mutation == "repository-controls-after":
        receipt["repository_controls"]["after"] = copy.deepcopy(
            receipt["repository_controls"]["before"]
        )
        receipt["repository_controls"]["unchanged"] = True
    elif mutation == "tmpdir-after":
        receipt["environment"]["tmpdir"]["after"] = copy.deepcopy(
            receipt["environment"]["tmpdir"]["before"]
        )
        receipt["environment"]["tmpdir"]["structural_identity_stable"] = True
    elif mutation == "launcher-after":
        receipt["launcher_custody"]["after"] = copy.deepcopy(
            receipt["launcher_custody"]["before"]
        )
        receipt["launcher_custody"]["unchanged"] = True
    elif mutation == "output-present":
        receipt["output"] = _secure_output()
    elif mutation == "diagnostics-not-complete":
        receipt["diagnostics"]["last_completed_stage"] = "post-census-complete"
    elif mutation == "monitor-missing-descendant":
        receipt["exclusivity"]["monitor"]["observed_relevant_processes"] = []
    elif mutation == "post-census-absent":
        receipt["exclusivity"]["census_post"] = None
        receipt["exclusivity"]["unexpected_post"] = None
    elif mutation == "post-census-unexpected":
        row = {
            "argv": ["/usr/bin/python3", "unexpected.py"],
            "executable": "/usr/bin/python3",
            "pid": 601,
            "ppid": 1,
        }
        receipt["exclusivity"]["census_post"] = [row]
        receipt["exclusivity"]["unexpected_post"] = [row]
    elif mutation == "lock-release-failed":
        lock = receipt["exclusivity"]["lock"]
        lock["release_completed"] = False
        lock["release_error_type"] = "OSError"
        lock["release_result"] = "error"
    elif mutation == "compiler-not-clean":
        receipt["execution"]["compile"]["timed_out"] = True
    elif mutation in {"runtime-launch", "simulator-launch", "wse-launch"}:
        field = mutation.replace("-", "_") + "es"
        if mutation == "runtime-launch":
            field = "runtime_launches"
        receipt["execution"][field] = 1
    elif mutation in {
        "advances-to-f0",
        "compiler-observation-recorded",
        "eligible-for-f0-closure",
        "output-custody-recorded",
        "target-compile-established",
    }:
        receipt["outcome"][mutation.replace("-", "_")] = True
    else:
        raise AssertionError(mutation)
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


@pytest.mark.parametrize(
    "message",
    (
        "output root is group/other writable: forged",
        "output directory is group/other writable: ../escape",
        "output directory is group/other writable: /absolute",
        "output directory is group/other writable: bin/../escape",
    ),
)
def test_output_permission_reason_rejects_forged_root_or_nested_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    message: str,
) -> None:
    result = _run_failure(tmp_path, monkeypatch, kind="root-permission")
    receipt = json.loads(result.receipt_path.read_bytes())
    receipt["errors"][0]["message"] = message
    _rewrite(result, receipt)
    with pytest.raises(VERIFIER.VerificationError):
        VERIFIER.verify_receipt_artifacts(result.receipt_path)


def test_closure_replays_exact_nonadvancing_identity_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = _run_failure(tmp_path, monkeypatch)
    offline = VERIFIER.verify_receipt_artifacts(result.receipt_path)
    monkeypatch.setattr(VERIFIER, "CAMPAIGN_ROOT", result.run_root)
    monkeypatch.setattr(VERIFIER, "_same_host_control_checks", lambda: None)
    monkeypatch.setattr(VERIFIER, "_same_host_git", lambda _git: None)
    monkeypatch.setattr(VERIFIER, "_same_uid_relevant_processes", list)
    same_host = VERIFIER.verify_receipt_artifacts(
        result.receipt_path,
        same_host=True,
    )
    receipt_payload = result.receipt_path.read_bytes()
    sidecar_payload = result.receipt_path.with_name(RUNNER.SIDECAR_NAME).read_bytes()
    claim_payload = result.run_root.joinpath(RUNNER.CLAIM_NAME).read_bytes()
    offline_payload = BUILDER.canonical_json_bytes(offline) + b"\n"
    same_host_payload = BUILDER.canonical_json_bytes(same_host) + b"\n"
    required_inputs = BUILDER._payload_input_rows(
        receipt_payload,
        sidecar_payload,
        claim_payload,
        offline_payload,
        same_host_payload,
    )
    binding = BUILDER.CoreSealBinding(
        archive_sha256="a" * 64,
        archive_size_bytes=1024,
        manifest_sha256="b" * 64,
        manifest_size_bytes=1024,
        member_count=8,
        regular_file_count=5,
        required_closure_inputs=required_inputs,
        total_regular_bytes=sum(
            row["size_bytes"] for row in required_inputs.values()
        ),
    )
    source_policy = BUILDER.SourcePolicy(
        target_source_tag=BUILDER.TARGET_SOURCE_TAG
    )
    payload, closure = BUILDER.assemble_closure_bytes(
        receipt_payload,
        sidecar_payload,
        claim_payload,
        offline_payload,
        same_host_payload,
        offline_replay_payload=offline_payload,
        same_host_replay_payload=same_host_payload,
        source_policy=source_policy,
        core_seal=binding,
    )
    assert payload == BUILDER.canonical_json_bytes(closure) + b"\n"
    assert closure["outcome"] == {
        "class": BUILDER.INFRASTRUCTURE_FAILURE_CLASS,
        "reason_codes": ["file-writable-by-others"],
        "status": BUILDER.INFRASTRUCTURE_FAILURE_STATUS,
        "target_compile_established": False,
    }
    assert closure["advances_to_f0"] is False
    assert closure["nonadvancing"] is True
    assert closure["compiled_output"] == {
        "output_custody_established": False,
        "quarantine_status": "not-established-runtime-ineligible",
        "runtime_eligible": False,
    }
    with pytest.raises(BUILDER.ClosureBuildError, match="offline.*replay bytes"):
        BUILDER.assemble_closure_bytes(
            receipt_payload,
            sidecar_payload,
            claim_payload,
            offline_payload,
            same_host_payload,
            offline_replay_payload=offline_payload + b"x",
            same_host_replay_payload=same_host_payload,
            source_policy=source_policy,
            core_seal=binding,
        )


def test_freeze_requires_launcher_git_mode_100755() -> None:
    protocol = (
        ROOT
        / "experiments/016_generic_csl_backend/"
        "D0R5_TARGET_COMPILE_RECOVERY_PROTOCOL_2026-08-02.md"
    ).read_text(encoding="utf-8")
    assert "git add --chmod=+x" in protocol
    assert "100755" in protocol
    plan = json.loads(RUNNER.PLAN_PATH.read_bytes())
    assert plan["repository_controls"]["launcher"]["mode_octal"] == "0755"
