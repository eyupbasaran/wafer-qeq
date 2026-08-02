from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import os
import stat
import sys
from pathlib import Path, PurePosixPath
from types import ModuleType, SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "tools/run_exp016_d0r4_target_compile_v2.py"
READINESS_PATH = ROOT / "tools/exp016_d0r2_sdk_readiness.py"
SPEC = importlib.util.spec_from_file_location("exp016_d0r4_target_runner_v2", RUNNER_PATH)
assert SPEC is not None and SPEC.loader is not None
RUNNER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RUNNER
SPEC.loader.exec_module(RUNNER)
READINESS_SPEC = importlib.util.spec_from_file_location(
    "exp016_d0r4_readiness_for_runner_integration",
    READINESS_PATH,
)
assert READINESS_SPEC is not None and READINESS_SPEC.loader is not None
READINESS = importlib.util.module_from_spec(READINESS_SPEC)
sys.modules[READINESS_SPEC.name] = READINESS
READINESS_SPEC.loader.exec_module(READINESS)


def _process(
    *,
    exit_status: int = 0,
    stdout: bytes = b"",
    stderr: bytes = b"",
    timed_out: bool = False,
    capture_complete: bool = True,
    output_limit_exceeded: bool = False,
) -> object:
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
        timed_out=timed_out,
        output_limit_exceeded=output_limit_exceeded,
        capture_complete=capture_complete,
        group_termination_attempted=timed_out or output_limit_exceeded,
        group_termination_result=(
            "sigkill-process-group-exited"
            if timed_out or output_limit_exceeded
            else "not-needed"
        ),
    )


def _identity(name: str, digest: str = "a" * 64) -> dict[str, object]:
    return {
        "mode_octal": "0644",
        "path": f"/repo/{name}",
        "resolved_path": f"/repo/{name}",
        "sha256": digest,
        "size_bytes": 10,
    }


CONTROL_ROWS = [
    {
        **copy.deepcopy(record),
        "path": (
            RUNNER.VERSION_PROBE_EXECUTION_PATH
            if record["role"] == "version_probe"
            else record["path"]
        ),
    }
    for record in RUNNER.CONTROL_SPECS
]
SOURCE_ROWS = [
    {
        "mode_octal": "0644",
        "path": (
            f"{RUNNER.EXPECTED_REPOSITORY_ROOT_TEXT}/"
            + (
                "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
                if name == RUNNER.PACKAGE_FREEZE_WORK_NAME
                else (
                    "experiments/016_generic_csl_backend/d0r4_target_v2/package/"
                    + name
                )
            )
        ),
        "relative_path": (
            "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
            if name == RUNNER.PACKAGE_FREEZE_WORK_NAME
            else (
                "experiments/016_generic_csl_backend/d0r4_target_v2/package/" + name
            )
        ),
        "resolved_path": (
            f"{RUNNER.EXPECTED_REPOSITORY_ROOT_TEXT}/"
            + (
                "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
                if name == RUNNER.PACKAGE_FREEZE_WORK_NAME
                else (
                    "experiments/016_generic_csl_backend/d0r4_target_v2/package/"
                    + name
                )
            )
        ),
        "sha256": expected["sha256"],
        "size_bytes": expected["size_bytes"],
    }
    for name, expected in sorted(RUNNER.SOURCE_IDENTITIES.items())
]
REPOSITORY_ROWS = {
    "closure_builder": _identity("closure_builder", "e" * 64),
    "closure_schema": _identity("closure_schema", "f" * 64),
    "seal_manifest_schema": _identity("seal_manifest_schema", "8" * 64),
    "launcher": {
        **_identity("launcher", "9" * 64),
        "mode_octal": "0755",
    },
    "readiness": _identity("readiness", "d" * 64),
    "runner": _identity("runner", "b" * 64),
    "verifier": _identity("verifier", "c" * 64),
}


def _producer_lock_record(descriptor: int = 7) -> dict[str, object]:
    info = SimpleNamespace(
        st_ctime_ns=101,
        st_dev=11,
        st_gid=1000,
        st_ino=13,
        st_mode=0o100600,
        st_mtime_ns=103,
        st_nlink=1,
        st_size=0,
        st_uid=1000,
    )
    return READINESS._lock_identity_record(
        info,
        descriptor=descriptor,
        path=PurePosixPath(READINESS.SHARED_LOCK_PATH_TEXT),
    )


def _lock_record(descriptor: int = 7) -> dict[str, object]:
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


def _readiness_evidence(
    lock: object,
    *,
    qualified: bool = True,
) -> object:
    root = {
        "ctime_ns": 17,
        "device": 19,
        "gid": 1000,
        "inode": 23,
        "mode_octal": "0755",
        "mtime_ns": 29,
        "nlink": 2,
        "path": RUNNER.SDK_DIRECTORY_TEXT,
        "resolved_path": RUNNER.SDK_DIRECTORY_TEXT,
        "size_bytes": 4096,
        "type": "directory",
        "uid": 1000,
    }
    violations = (
        []
        if qualified
        else [
            {
                "code": "sdk-root-mode-mismatch",
                "mode_octal": "0775",
                "path": RUNNER.SDK_DIRECTORY_TEXT,
                "type": "directory",
            }
        ]
    )
    snapshot = {
        "aggregate_size_bytes": 0,
        "entries": [],
        "entry_count": 0,
        "root": root,
        "scan_complete": True,
        "tree_sha256": RUNNER._sha(RUNNER._canonical({"entries": [], "root": root})),
        "violations": violations,
    }
    source = lock.record
    record = {
        "advisory_only": True,
        "authority": copy.deepcopy(RUNNER.READINESS_AUTHORITY),
        "claim_consumed": False,
        "launch_counts": copy.deepcopy(RUNNER.READINESS_ZERO_LAUNCH_COUNTS),
        "qualified": qualified,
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
        "violations": copy.deepcopy(violations),
    }
    return RUNNER.ReadinessEvidence(
        record=record,
        record_sha256=RUNNER._sha(RUNNER._canonical(record) + b"\n"),
    )


LAUNCHER_SNAPSHOT = {
    "control_provenance": copy.deepcopy(RUNNER.CONTROL_PROVENANCE),
    "g1l_external_tcb_sha256": RUNNER.G1L_EXTERNAL_TCB_SHA256,
    "sdk_directory": {
        "entries": [],
        "entry_count": 0,
        "root": {
            "device": 1,
            "inode": 2,
            "mode_octal": "0755",
            "path": RUNNER.SDK_DIRECTORY_TEXT,
            "resolved_path": RUNNER.SDK_DIRECTORY_TEXT,
            "uid": 1000,
        },
        "tree_sha256": RUNNER._sha(RUNNER._canonical([])),
    },
    "sdk_shadow_paths_absent": [
        f"{RUNNER.SDK_DIRECTORY_TEXT}/{name}" for name in RUNNER.SDK_SHADOW_NAMES
    ],
    "singularity_path_resolution": RUNNER.SINGULARITY_PATH_TEXT,
    "sole_sdk_sif": RUNNER.SIF_PATH_TEXT,
}


class _Monitor:
    def __init__(
        self,
        *,
        anomalous: bool = False,
        stop_error: bool = False,
    ) -> None:
        self.anomalous = anomalous
        self.stop_error = stop_error
        self.started = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> dict[str, object]:
        if self.stop_error:
            raise RuntimeError("synthetic monitor stop failure")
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
            "anomalies": ([{"synthetic": True}] if self.anomalous else []),
            "complete": self.started,
            "interval_milliseconds": 50,
            "observed_relevant_processes": [observed],
            "sample_count": 2,
        }


def _output(*, root: str, marker: int = 0, exists: bool = True) -> dict[str, object]:
    core = {
        "directories": [],
        "files": (
            [
                {
                    "mode_octal": "0600",
                    "path": "artifact.bin",
                    "sha256": f"{marker:x}".rjust(64, "0"),
                    "size_bytes": 1,
                }
            ]
            if exists
            else []
        ),
    }
    return {
        **core,
        "entry_count": 1 if exists else 0,
        "exists": exists,
        "root": (
            {
                "device": 1,
                "inode": 3,
                "mode_octal": "0700",
                "path": root,
                "uid": 1000,
            }
            if exists
            else None
        ),
        "total_bytes": 1 if exists else 0,
        "tree_sha256": RUNNER._sha(RUNNER._canonical(core)),
    }


def _hooks(
    state: dict[str, object],
    *,
    compile_exit: int = 0,
    version_ok: bool = True,
    output_race: bool = False,
    unexpected: bool = False,
    monitor_anomaly: bool = False,
    monitor_stop_error: bool = False,
    readiness_qualified: bool = True,
) -> object:
    def acquire(_path: Path) -> object:
        state["lock_active"] = True
        state["release_count"] = 0
        state.setdefault("events", []).append("lock-acquired")
        record = _lock_record()

        def release() -> None:
            if state["lock_active"] is not True:
                return
            state["lock_active"] = False
            state["release_count"] += 1
            state["released"] = True
            state["events"].append("lock-released")

        return RUNNER.HeldLock(7, record, release)

    def readiness_under_lock(lock: object) -> object:
        assert state["lock_active"] is True
        assert lock.descriptor == 7
        state["events"].append("readiness")
        return _readiness_evidence(lock, qualified=readiness_qualified)

    def create_attempt(root: Path, run_name: str) -> object:
        assert state["lock_active"] is True
        state["events"].append("claim")
        return RUNNER._create_attempt_at_root(root, run_name)

    def process(
        argv: tuple[str, ...],
        _cwd: Path,
        _timeout: int,
        _maximum: int,
        _environment: dict[str, str],
    ) -> object:
        assert state["lock_active"] is True
        state.setdefault("events", []).append("process")
        state.setdefault("argv", []).append(argv)
        if len(state["argv"]) == 1:
            return _process(
                exit_status=0 if version_ok else 1,
                stdout=RUNNER.EXPECTED_VERSION_STDOUT if version_ok else b"",
                stderr=b"" if version_ok else b"version rejected\n",
            )
        return _process(exit_status=compile_exit, stderr=b"compiler diagnostic\n")

    inventory_count = 0

    def inventory(_work: object) -> dict[str, object]:
        nonlocal inventory_count
        inventory_count += 1
        return _output(
            root=f"{_work.protocol_path}/out",
            marker=inventory_count if output_race else 0,
        )

    census_calls = 0

    def census() -> list[dict[str, object]]:
        nonlocal census_calls
        census_calls += 1
        return [
            {
                "argv": ["python", "runner.py"],
                "executable": "/usr/bin/python",
                "pid": 100 + census_calls,
                "ppid": 1,
            }
        ]

    def load_plan() -> tuple[dict[str, object], dict[str, object]]:
        state["events"].append("plan-loaded")
        plan = json.loads(RUNNER.PLAN_PATH.read_bytes())
        plan["campaign_root"] = RUNNER.TARGET_CAMPAIGN_ROOT_TEXT
        plan["shared_lock_path"] = RUNNER.SHARED_LOCK_PATH_TEXT
        plan["environment"] = copy.deepcopy(RUNNER.ENVIRONMENT_POLICY)
        plan["launcher_custody"] = copy.deepcopy(RUNNER.LAUNCHER_CUSTODY_POLICY)
        return plan, {
            **_identity("plan", RUNNER._sha(RUNNER._canonical(plan) + b"\n")),
            "size_bytes": len(RUNNER._canonical(plan) + b"\n"),
        }

    return RUNNER.Hooks(
        platform_ok=lambda: True,
        create_attempt=create_attempt,
        acquire_lock=acquire,
        census=census,
        unexpected=lambda _rows: [{"synthetic": True}] if unexpected else [],
        monitor_factory=lambda: _Monitor(
            anomalous=monitor_anomaly,
            stop_error=monitor_stop_error,
        ),
        forbidden_environment=lambda: ([], []),
        load_plan=load_plan,
        source_snapshot=lambda: copy.deepcopy(SOURCE_ROWS),
        control_snapshot=lambda: copy.deepcopy(CONTROL_ROWS),
        launcher_snapshot=lambda: copy.deepcopy(LAUNCHER_SNAPSHOT),
        prepare_workspace=RUNNER._prepare_workspace,
        process_runner=process,
        output_inventory=inventory,
        host=lambda: {
            "architecture": "x86_64",
            "hostname": "synthetic",
            "os_name": "Synthetic",
            "python": "CPython 3.13.0",
            "uid": 1000,
        },
        readiness_under_lock=readiness_under_lock,
    )


def _install_custody(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        RUNNER,
        "_repository_controls_snapshot",
        lambda: copy.deepcopy(REPOSITORY_ROWS),
    )
    monkeypatch.setattr(
        RUNNER,
        "_git_custody",
        lambda **_kwargs: {
            "commit": "1" * 40,
            "detached_head": True,
            "exact_head_tags": [RUNNER.TARGET_SOURCE_TAG],
            "message_field_order": list(RUNNER.TAG_FIELD_ORDER),
            "message_fields": {},
            "message_narrative": RUNNER.TAG_NARRATIVE,
            "origin": RUNNER.EXPECTED_ORIGIN,
            "read_only_git_probe_count": 10,
            "tag": RUNNER.TARGET_SOURCE_TAG,
            "tag_object": "2" * 40,
            "tagger_identity": RUNNER.TAGGER_IDENTITY,
            "tree": "3" * 40,
            "worktree_clean": True,
        },
    )


def _receipt(result: object) -> dict[str, object]:
    raw = result.receipt_path.read_bytes()
    assert raw == RUNNER._canonical(json.loads(raw)) + b"\n"
    sidecar = result.receipt_path.with_name(RUNNER.SIDECAR_NAME).read_bytes()
    assert sidecar == (
        f"{hashlib.sha256(raw).hexdigest()}  {RUNNER.RECEIPT_NAME}\n".encode("ascii")
    )
    return json.loads(raw)


def test_target_package_sources_are_exact_lf_ascii_and_fully_frozen() -> None:
    layout = (RUNNER.SOURCE_ROOT / "layout.csl").read_bytes()
    pe = (RUNNER.SOURCE_ROOT / "pe.csl").read_bytes()
    for name, raw in (("layout.csl", layout), ("pe.csl", pe)):
        assert b"\r" not in raw
        assert not raw.startswith(b"\xef\xbb\xbf")
        raw.decode("ascii")
        assert raw.endswith(b"\n")
        assert (
            hashlib.sha256(raw).hexdigest()
            == (RUNNER.SOURCE_IDENTITIES[name]["sha256"])
        )
        assert len(raw) == RUNNER.SOURCE_IDENTITIES[name]["size_bytes"]
    layout_text = layout.decode("ascii")
    pe_text = pe.decode("ascii")
    assert "@comptime_assert(width == 3);" in layout_text
    assert "@comptime_assert(height == 1);" in layout_text
    assert "@comptime_assert(REDUCE_COLOR_ID == 8);" in layout_text
    assert layout_text.count('@import_module("<memcpy/get_params>"') == 1
    assert layout_text.count(
        '@import_module("third_party/cerebras_allreduce/layout.csl"'
    ) == 1
    assert '@set_tile_code(px, py, "pe.csl"' in layout_text
    assert '@export_name("program", [*]u32, true);' in layout_text
    assert pe_text.count('@import_module("<memcpy/memcpy>"') == 1
    assert pe_text.count("@export_symbol(run_program);") == 1

    observed: dict[str, dict[str, object]] = {}
    for path in sorted(RUNNER.SOURCE_ROOT.rglob("*")):
        if path.is_file():
            relative = path.relative_to(RUNNER.SOURCE_ROOT).as_posix()
            raw = path.read_bytes()
            observed[relative] = {
                "sha256": hashlib.sha256(raw).hexdigest(),
                "size_bytes": len(raw),
            }
    freeze = RUNNER.PACKAGE_FREEZE_PATH.read_bytes()
    observed[RUNNER.PACKAGE_FREEZE_WORK_NAME] = {
        "sha256": hashlib.sha256(freeze).hexdigest(),
        "size_bytes": len(freeze),
    }
    assert observed == RUNNER.SOURCE_IDENTITIES


def test_plan_is_canonical_ascii_lf_and_closed() -> None:
    raw = RUNNER.PLAN_PATH.read_bytes()
    assert b"\r" not in raw
    assert not raw.startswith(b"\xef\xbb\xbf")
    raw.decode("ascii")
    plan = json.loads(raw)
    assert raw == RUNNER._canonical(plan) + b"\n"
    RUNNER._validate_plan_closed(plan)
    assert plan["authority"] == RUNNER.AUTHORITY
    assert len(plan["authority"]) == 14
    assert plan["authority"]["compiler_observation"] is True
    assert sum(plan["authority"].values()) == 1
    assert plan["compile_argv"] == list(RUNNER.COMPILE_ARGV)
    assert plan["compile_command"] == RUNNER.DOCUMENTED_COMMAND
    assert list(RUNNER.COMPILE_ARGV) == [
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
        "./layout.csl",
        "--arch=wse3",
        "--fabric-dims=10,3",
        "--fabric-offsets=4,1",
        "--params=width:3,height:1,REDUCE_COLOR_ID:8",
        "--memcpy",
        "--channels=1",
        "--width-west-buf=0",
        "--width-east-buf=0",
        "-o",
        "out",
        "--out-routes",
    ]
    assert RUNNER.DOCUMENTED_COMMAND == " ".join(RUNNER.COMPILE_ARGV)
    assert plan["source_files"] == RUNNER.PLAN_SOURCE_IDENTITIES
    assert plan["target_package"] == RUNNER.TARGET_PACKAGE_POLICY
    assert plan["d0r3_predecessor"] == RUNNER.D0R3_PREDECESSOR
    assert plan["schema"] == RUNNER.PLAN_SCHEMA
    assert plan["version"] == RUNNER.PLAN_VERSION
    assert plan["preclaim_failure_policy"] == RUNNER.PRECLAIM_FAILURE_POLICY
    assert plan["closure_policy"] == RUNNER.CLOSURE_POLICY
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
    assert set(RUNNER.REPOSITORY_CONTROL_NAMES) == {
        "closure_builder",
        "closure_schema",
        "seal_manifest_schema",
        "launcher",
        "readiness",
        "runner",
        "verifier",
    }
    assert plan["git_custody"]["message_field_order"] == list(RUNNER.TAG_FIELD_ORDER)
    assert plan["launch_counts"] == {"runtime": 0, "simulator": 0, "wse": 0}
    assert not any(
        key in plan["git_custody"] for key in ("commit", "tree", "tag_object")
    )


@pytest.mark.parametrize(
    "mutation",
    (
        "top-extra",
        "claim-extra",
        "tag-order",
        "limit",
        "predecessor",
        "preclaim-policy",
        "closure-policy",
        "core-seal",
        "repository-controls",
        "source-extra",
        "transport",
        "runner-startup",
        "host-python-control",
        "git-environment",
        "git-executable",
        "git-options",
    ),
)
def test_plan_closed_schema_rejects_adversarial_mutation(mutation: str) -> None:
    plan = json.loads(RUNNER.PLAN_PATH.read_bytes())
    if mutation == "top-extra":
        plan["ignored"] = True
    elif mutation == "claim-extra":
        plan["claim_policy"]["ignored"] = True
    elif mutation == "tag-order":
        plan["git_custody"]["message_field_order"][0:2] = reversed(
            plan["git_custody"]["message_field_order"][0:2]
        )
    elif mutation == "limit":
        plan["limits"]["compile_timeout_seconds"] = 61
    elif mutation == "predecessor":
        plan["d0r3_predecessor"]["advances_to_target_compile"] = True
    elif mutation == "preclaim-policy":
        plan["preclaim_failure_policy"]["attempt_consumed"] = True
    elif mutation == "closure-policy":
        plan["closure_policy"]["advances_to_f0"] = True
    elif mutation == "core-seal":
        plan["closure_policy"]["core_seal"]["archive_format"] = "pax"
    elif mutation == "repository-controls":
        plan["repository_controls"]["closure_builder"]["path"] = "substitute.py"
    elif mutation == "transport":
        plan["launcher_custody"]["transport"]["argv"][0] = "/bin/env"
    elif mutation == "runner-startup":
        plan["environment"]["runner_startup"]["literal"]["PATH"] = "/usr/local/bin"
    elif mutation == "host-python-control":
        host_python = next(
            row
            for row in plan["external_controls"]
            if row["role"] == "host_python"
        )
        host_python["sha256"] = "0" * 64
    elif mutation == "git-environment":
        plan["git_custody"]["environment"]["GIT_CONFIG_NOSYSTEM"] = "0"
    elif mutation == "git-executable":
        plan["git_custody"]["executable"] = "git"
    elif mutation == "git-options":
        plan["git_custody"]["global_options"].pop()
    else:
        plan["source_files"]["target.csl"] = {"sha256": "0" * 64, "size_bytes": 1}
    with pytest.raises(RUNNER.ProbeError):
        RUNNER._validate_plan_closed(plan)


def test_transport_policy_is_an_independent_exact_nonretrying_literal() -> None:
    environment = {
        "HOME": "/home/ubuntu",
        "LANG": "C",
        "LC_ALL": "C",
        "LOGNAME": "ubuntu",
        "PATH": "/usr/bin:/bin",
        "SHELL": "/usr/bin/bash",
        "TZ": "UTC",
        "USER": "ubuntu",
    }
    socket_path = (
        "/home/ubuntu/wafer-qeq-evidence/d0r4-target-run001-v2.tmux.sock"
    )
    session_name = "waferqeq-d0r4-target-run001-v2"
    payload = (
        "exec /usr/bin/python3 -I -B "
        "/home/ubuntu/wafer-qeq-d0r4-target-source-v2/"
        "tools/launch_exp016_d0r4_target_run001_v2.py"
    )
    argv = [
        "/usr/bin/env",
        "-i",
        *(f"{key}={value}" for key, value in sorted(environment.items())),
        "/usr/bin/tmux",
        "-S",
        socket_path,
        "-f",
        "/dev/null",
        "new-session",
        "-d",
        "-s",
        session_name,
        payload,
    ]
    expected = {
        "argv": argv,
        "campaign_absent_before_launch": True,
        "completion_observed_before_verification": True,
        "configuration_path": "/dev/null",
        "dedicated_server_required": True,
        "environment": environment,
        "environment_clear_required": True,
        "retry_permitted": False,
        "server_socket_path": socket_path,
        "session_absent_before_launch": True,
        "session_name": session_name,
        "socket_absent_before_launch": True,
    }
    assert RUNNER.TRANSPORT_POLICY == expected
    assert RUNNER.LAUNCHER_CUSTODY_POLICY["transport"] == expected
    assert argv[0:2] == ["/usr/bin/env", "-i"]
    assert argv[10:12] == ["/usr/bin/tmux", "-S"]


def test_success_retains_canonical_closure_eligible_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(state),
    )
    receipt = _receipt(result)
    assert result.exit_status == 0
    assert receipt["schema"] == RUNNER.RECEIPT_SCHEMA
    assert receipt["version"] == RUNNER.RECEIPT_VERSION
    assert receipt["outcome"]["status"] == "exact-waferqeq-target-compile-recorded"
    assert receipt["outcome"]["target_compile_established"] is False
    assert receipt["outcome"]["advances_to_f0"] is False
    assert receipt["outcome"]["eligible_for_f0_closure"] is True
    assert receipt["outcome"]["compiler_observation_recorded"] is True
    assert receipt["outcome"]["output_custody_recorded"] is True
    assert (
        receipt["outcome"]["interpretation"]
        == RUNNER.NORMAL_OUTCOME_INTERPRETATION
    )
    assert receipt["authority"] == RUNNER.AUTHORITY
    assert receipt["authority"]["compiler_observation"] is True
    assert sum(receipt["authority"].values()) == 1
    assert receipt["execution"]["compiler_invocations"] == 1
    assert receipt["execution"]["version_probe_invocations"] == 1
    assert receipt["execution"]["runtime_launches"] == 0
    assert receipt["execution"]["simulator_launches"] == 0
    assert receipt["execution"]["wse_launches"] == 0
    assert receipt["execution"]["compile"]["argv"] == list(RUNNER.COMPILE_ARGV)
    assert receipt["execution"]["version_probe"]["argv"] == list(RUNNER.VERSION_ARGV)
    assert state["argv"] == [RUNNER.VERSION_ARGV, RUNNER.COMPILE_ARGV]
    assert state["released"] is True
    assert receipt["controls"]["unchanged"] is True
    assert receipt["repository_controls"]["unchanged"] is True
    assert receipt["source"]["repository_unchanged"] is True
    assert receipt["source"]["working_copy_unchanged"] is True
    assert receipt["git"]["tag"] == RUNNER.TARGET_SOURCE_TAG
    assert state["release_count"] == 1
    assert state["events"][0:4] == [
        "lock-acquired",
        "readiness",
        "plan-loaded",
        "claim",
    ]
    assert state["events"][-1] == "lock-released"
    shared = receipt["readiness"]["record"]["shared_lock"]
    lock = receipt["exclusivity"]["lock"]
    for field in RUNNER.LOCK_BINDING_FIELDS:
        assert shared[field] == lock[field]


def test_clean_compiler_rejection_is_retained_without_compatibility(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks({}, compile_exit=1),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["outcome"]["target_compile_established"] is False
    assert receipt["outcome"]["advances_to_f0"] is False
    assert receipt["outcome"]["status"] == "verified-retained-target-compile-failure"
    assert receipt["outcome"]["reason_codes"] == ["compiler-rejected-waferqeq-target"]
    assert receipt["execution"]["compile"]["exit_status"] == 1
    assert receipt["errors"] == []
    assert receipt["authority"]["compiler_observation"] is True
    assert sum(receipt["authority"].values()) == 1


def test_version_failure_prevents_compiler(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(state, version_ok=False),
    )
    receipt = _receipt(result)
    assert state["argv"] == [RUNNER.VERSION_ARGV]
    assert receipt["execution"]["compiler_invocations"] == 0
    assert receipt["outcome"]["reason_codes"] == ["version-probe-failed"]
    assert receipt["outcome"]["target_compile_established"] is False


@pytest.mark.parametrize(
    ("options", "reason"),
    (
        ({"output_race": True}, "output-tree-raced"),
        ({"monitor_anomaly": True}, "process-monitor-anomaly"),
        ({"monitor_stop_error": True}, "process-monitor-anomaly"),
    ),
)
def test_adversarial_conditions_fail_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    options: dict[str, bool],
    reason: str,
) -> None:
    _install_custody(monkeypatch)
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / reason,
        _hooks=_hooks({}, **options),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["outcome"]["target_compile_established"] is False
    assert receipt["outcome"]["reason_codes"] == [reason]
    assert receipt["authority"] == RUNNER.AUTHORITY
    assert sum(receipt["authority"].values()) == 1
    if options.get("monitor_stop_error"):
        assert receipt["exclusivity"]["monitor"] == {
            "anomalies": [
                {"error_type": "RuntimeError", "monitor_failed": True}
            ],
            "complete": False,
            "interval_milliseconds": 50,
            "observed_relevant_processes": [],
            "sample_count": 0,
        }


def test_preclaim_exclusive_process_is_bounded_without_consuming_attempt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    root = tmp_path / "exclusive-process-present"
    state: dict[str, object] = {}
    result = RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=_hooks(state, unexpected=True),
    )
    assert isinstance(result, RUNNER.PreclaimFailureResult)
    assert result.record["error"] == {
        "code": "exclusive-process-present",
        "message": "relevant process is present during preclaim custody",
        "step": "exclusivity",
    }
    assert result.record["attempt_consumed"] is False
    assert result.record["campaign_created"] is False
    assert not root.exists()
    assert "claim" not in state.get("events", [])
    assert "argv" not in state


def test_attempt_is_irreversibly_consumed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    root = tmp_path / "evidence"
    RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=_hooks({}),
    )
    repeated = RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=_hooks({}),
    )
    assert isinstance(repeated, RUNNER.PreclaimFailureResult)
    assert repeated.record["error"]["code"] == "attempt-already-consumed"
    assert repeated.record["attempt_consumed"] is False
    claim = root / RUNNER.RUN_NAME / RUNNER.CLAIM_NAME
    assert claim.read_bytes() == RUNNER.CLAIM_BYTES


def _git_case() -> tuple[
    dict[tuple[str, ...], str],
    dict[str, object],
    list[dict[str, object]],
    dict[str, dict[str, object]],
]:
    commit = "1" * 40
    tree = "2" * 40
    tag_object = "3" * 40
    plan_identity = {"sha256": "4" * 64}
    sources = copy.deepcopy(SOURCE_ROWS)
    repositories = copy.deepcopy(REPOSITORY_ROWS)
    message, _ = RUNNER._expected_tag_message(
        commit=commit,
        tree=tree,
        plan_identity=plan_identity,
        source_records=sources,
        repository_controls=repositories,
    )
    raw_tag = (
        f"object {commit}\n"
        "type commit\n"
        f"tag {RUNNER.TARGET_SOURCE_TAG}\n"
        f"tagger {RUNNER.TAGGER_IDENTITY} 1785370000 +0300\n\n"
        f"{message}"
    )
    mapping = {
        ("rev-parse", "--verify", "HEAD"): commit + "\n",
        ("rev-parse", "HEAD^{tree}"): tree + "\n",
        ("rev-parse", "--abbrev-ref", "HEAD"): "HEAD\n",
        ("status", "--porcelain=v1", "--untracked-files=all"): "",
        ("remote", "get-url", "origin"): RUNNER.EXPECTED_ORIGIN + "\n",
        ("tag", "--points-at", "HEAD"): RUNNER.TARGET_SOURCE_TAG + "\n",
        ("cat-file", "-t", f"refs/tags/{RUNNER.TARGET_SOURCE_TAG}"): "tag\n",
        ("rev-parse", f"refs/tags/{RUNNER.TARGET_SOURCE_TAG}"): tag_object + "\n",
        (
            "rev-parse",
            f"{RUNNER.TARGET_SOURCE_TAG}^{{commit}}",
        ): commit + "\n",
        ("cat-file", "tag", tag_object): raw_tag,
    }
    return mapping, plan_identity, sources, repositories


def test_git_custody_reconstructs_dynamic_annotated_tag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mapping, plan_identity, sources, repositories = _git_case()
    monkeypatch.setattr(RUNNER, "_git_text", lambda *args: mapping[args])
    custody = RUNNER._git_custody(
        plan_identity=plan_identity,
        source_records=sources,
        repository_controls=repositories,
    )
    assert custody["commit"] == "1" * 40
    assert custody["tree"] == "2" * 40
    assert custody["tag_object"] == "3" * 40
    assert custody["message_field_order"] == list(RUNNER.TAG_FIELD_ORDER)
    assert custody["message_fields"]["runner-sha256"] == "b" * 64
    assert custody["message_fields"]["closure-builder-sha256"] == "e" * 64
    assert custody["message_fields"]["closure-schema-sha256"] == "f" * 64
    assert custody["message_fields"]["seal-manifest-schema-sha256"] == "8" * 64
    assert custody["read_only_git_probe_count"] == 10


@pytest.mark.parametrize(
    "mutation", ("attached", "dirty", "extra-tag", "tagger", "message")
)
def test_git_custody_rejects_mutation(
    monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    mapping, plan_identity, sources, repositories = _git_case()
    if mutation == "attached":
        mapping[("rev-parse", "--abbrev-ref", "HEAD")] = "main\n"
    elif mutation == "dirty":
        mapping[("status", "--porcelain=v1", "--untracked-files=all")] = " M x\n"
    elif mutation == "tagger":
        key = ("cat-file", "tag", "3" * 40)
        mapping[key] = mapping[key].replace(
            RUNNER.TAGGER_IDENTITY,
            "Someone Else <else@example.com>",
            1,
        )
    elif mutation == "extra-tag":
        mapping[("tag", "--points-at", "HEAD")] += "other\n"
    else:
        key = ("cat-file", "tag", "3" * 40)
        mapping[key] = mapping[key].replace("layout-sha256:", "unexpected-field:", 1)
    monkeypatch.setattr(RUNNER, "_git_text", lambda *args: mapping[args])
    with pytest.raises(RUNNER.ProbeError):
        RUNNER._git_custody(
            plan_identity=plan_identity,
            source_records=sources,
            repository_controls=repositories,
        )


def test_git_probe_uses_absolute_executable_closed_options_and_sterile_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, object]] = []

    def fake_run(argv: tuple[str, ...], **kwargs: object) -> object:
        calls.append({"argv": argv, **kwargs})
        return SimpleNamespace(returncode=0, stdout=b"head\n", stderr=b"")

    monkeypatch.setattr(RUNNER.subprocess, "run", fake_run)
    monkeypatch.setattr(
        RUNNER.os,
        "environ",
        {
            **RUNNER.RUNNER_STARTUP_ENVIRONMENT,
            "GIT_DIR": "/attacker/repository",
            "GIT_WORK_TREE": "/attacker/worktree",
        },
    )
    assert RUNNER._git_bytes("rev-parse", "--verify", "HEAD") == b"head\n"
    assert calls == [
        {
            "argv": (
                RUNNER.HOST_GIT_PATH_TEXT,
                *RUNNER.GIT_GLOBAL_OPTIONS,
                "rev-parse",
                "--verify",
                "HEAD",
            ),
            "capture_output": True,
            "check": False,
            "cwd": RUNNER.REPOSITORY_ROOT,
            "env": RUNNER.GIT_ENVIRONMENT,
            "shell": False,
            "stdin": RUNNER.subprocess.DEVNULL,
            "timeout": 10,
        }
    ]
    assert not any(
        key in calls[0]["env"] for key in ("GIT_DIR", "GIT_WORK_TREE")
    )


def test_cli_exposes_no_compiler_or_execution_override() -> None:
    with pytest.raises(SystemExit):
        RUNNER._parse_args(["--cslc", "/tmp/fake"])
    with pytest.raises(SystemExit):
        RUNNER._parse_args(["--run-name", "run-002"])


def test_import_has_no_probe_side_effects() -> None:
    assert isinstance(RUNNER, ModuleType)
    assert not (RUNNER.EVIDENCE_ROOT / RUNNER.RUN_NAME).exists()


def test_runtime_source_uses_only_the_fresh_d0r4_namespace() -> None:
    source = RUNNER_PATH.read_text(encoding="utf-8")
    for stale in (
        "wafer-qeq-d0r2-source-v2",
        "exp016-d0r2-compat-v2/run-001",
        "d0r2_compat_v2",
        "d0r2-target-compile-probe-plan-v2",
        "d0r2-target-compile-receipt.v2",
    ):
        assert stale not in source
    assert RUNNER.EXPECTED_REPOSITORY_ROOT_TEXT in source
    assert RUNNER.EVIDENCE_ROOT_TEXT in source
    assert RUNNER.RECEIPT_SCHEMA in source
    assert RUNNER.TARGET_SOURCE_TAG in source


def _d0r2_monitor_transcript() -> dict[str, object]:
    path = (
        ROOT
        / "tests/fixtures/exp016-d0r2-v2-run001-monitor-transcript-v1.json"
    )
    return json.loads(path.read_bytes())


def _exec_state_row(name: str) -> dict[str, object]:
    state = next(
        row for row in RUNNER.SDK_DEBUG_SHELL_COMPILE_EXEC_STATES if row[0] == name
    )
    return {
        "argv": list(state[2]),
        "executable": state[1],
        "pid": 173839,
        "ppid": 173813,
    }


def test_retained_d0r2_transcript_is_rejected_by_d0r4_target_policy() -> None:
    transcript = _d0r2_monitor_transcript()
    assert transcript["source_receipt_sha256"] == (
        "25a8b0060e98a8d9a23772b5288940496276a269f1587727a33f2b94226b4e90"
    )
    runner_pid = transcript["runner_pid"]
    anomalies: list[dict[str, object]] = []
    observed: dict[bytes, dict[str, object]] = {}
    for sample in transcript["samples"]:
        descendants = RUNNER._descendants(sample, runner_pid)
        for row in sample:
            if RUNNER._monitor_row_anomalous(row, descendants):
                anomalies.append(row)
            observed[RUNNER._canonical(row)] = row
    assert anomalies
    monitor = {
        "anomalies": anomalies,
        "complete": True,
        "interval_milliseconds": 50,
        "observed_relevant_processes": [
            observed[key] for key in sorted(observed, key=RUNNER._sha)
        ],
        "sample_count": len(transcript["samples"]),
    }
    assert not RUNNER._required_compile_descendant_observed(monitor)


def test_transient_env_state_is_allowed_but_not_sufficient() -> None:
    env_row = _exec_state_row("in-sif-env")
    python_row = _exec_state_row("in-sif-python")
    descendants = {int(env_row["pid"])}
    assert not RUNNER._monitor_row_anomalous(env_row, descendants)
    assert not RUNNER._monitor_row_anomalous(python_row, descendants)
    assert RUNNER._sdk_debug_shell_compile_exec_state(env_row) == "in-sif-env"
    assert (
        RUNNER._sdk_debug_shell_compile_exec_state(python_row)
        == RUNNER.REQUIRED_SDK_DEBUG_SHELL_EXEC_STATE
    )
    base = {
        "anomalies": [],
        "complete": True,
        "interval_milliseconds": 50,
        "sample_count": 1,
    }
    assert not RUNNER._required_compile_descendant_observed(
        {**base, "observed_relevant_processes": [env_row]}
    )
    assert RUNNER._required_compile_descendant_observed(
        {**base, "observed_relevant_processes": [python_row]}
    )


@pytest.mark.parametrize(
    ("field", "index", "replacement"),
    (
        ("executable", None, "/usr/bin/python3"),
        ("argv", 0, "python3"),
        ("argv", 1, "/tmp/sdk_debug_shell"),
        ("argv", 2, "run"),
        ("argv", 3, "./other.csl"),
        ("argv", 4, "--arch=wse2"),
        ("argv", 5, "--fabric-dims=9,3"),
        ("argv", 6, "--fabric-offsets=5,1"),
        ("argv", 7, "--output"),
        ("argv", 8, "other"),
        ("argv", 9, "--no-memcpy"),
        ("argv", 10, "--channels=2"),
    ),
)
def test_required_exec_state_rejects_every_single_field_mutation(
    field: str,
    index: int | None,
    replacement: str,
) -> None:
    row = _exec_state_row("in-sif-python")
    if field == "executable":
        row[field] = replacement
    else:
        assert index is not None
        row[field][index] = replacement
    assert RUNNER._sdk_debug_shell_compile_exec_state(row) is None
    assert RUNNER._monitor_row_anomalous(row, {int(row["pid"])})


@pytest.mark.parametrize("mutation", ("drop", "add", "duplicate", "reorder"))
def test_required_exec_state_rejects_structural_argv_mutation(
    mutation: str,
) -> None:
    row = _exec_state_row("in-sif-python")
    argv = row["argv"]
    if mutation == "drop":
        argv.pop()
    elif mutation == "add":
        argv.append("--extra")
    elif mutation == "duplicate":
        argv.insert(4, argv[3])
    else:
        argv[4], argv[5] = argv[5], argv[4]
    assert RUNNER._sdk_debug_shell_compile_exec_state(row) is None
    assert RUNNER._monitor_row_anomalous(row, {int(row["pid"])})


def test_lineage_and_forbidden_descendants_remain_fail_closed() -> None:
    row = _exec_state_row("in-sif-python")
    assert RUNNER._monitor_row_anomalous(row, set())
    for token in RUNNER.FORBIDDEN_DESCENDANT_TOKENS:
        forbidden = {
            "argv": [f"/opt/{token}"],
            "executable": f"/opt/{token}",
            "pid": 700,
            "ppid": 699,
        }
        assert RUNNER._monitor_row_anomalous(forbidden, {700})


@pytest.mark.parametrize(
    "mutation",
    ("incomplete", "zero-samples", "anomaly", "missing-required"),
)
def test_required_descendant_gate_fails_closed_on_monitor_defect(
    mutation: str,
) -> None:
    row = _exec_state_row("in-sif-python")
    monitor = {
        "anomalies": [],
        "complete": True,
        "interval_milliseconds": 50,
        "observed_relevant_processes": [row],
        "sample_count": 1,
    }
    if mutation == "incomplete":
        monitor["complete"] = False
    elif mutation == "zero-samples":
        monitor["sample_count"] = 0
    elif mutation == "anomaly":
        monitor["anomalies"] = [copy.deepcopy(row)]
    else:
        monitor["observed_relevant_processes"] = [_exec_state_row("in-sif-env")]
    assert not RUNNER._required_compile_descendant_observed(monitor)


def test_negative_compiler_exit_is_incomplete_not_invalid_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "negative-exit",
        _hooks=_hooks(state, compile_exit=-9),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["execution"]["compile"]["exit_status"] == -9
    assert receipt["outcome"]["reason_codes"] == ["compiler-process-incomplete"]
    assert receipt["errors"][0]["step"] == "compiler"
    assert receipt["output"] is None
    assert state["argv"] == [RUNNER.VERSION_ARGV, RUNNER.COMPILE_ARGV]


def test_terminal_validator_has_one_bounded_implementation() -> None:
    source = RUNNER_PATH.read_text(encoding="utf-8")
    assert source.count("def _validate_terminal_receipt_for_write(") == 1
    assert "_validate_terminal_receipt_for_write_legacy" not in source
    assert 'receipt["exclusivity"].get(' not in source


def test_terminal_validator_rejects_cross_field_mutations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "validator-mutations",
        _hooks=_hooks({}),
    )
    original = _receipt(result)
    mutations: list[dict[str, object]] = []

    mutated = copy.deepcopy(original)
    mutated["exclusivity"] = []
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["claim"]["sha256"] = "0" * 64
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["execution"]["runtime_launches"] = 1
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["execution"]["compile"]["cwd"] += "\\shadow"
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["controls"]["after"][0]["sha256"] = "0" * 64
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["output"]["total_bytes"] += 1
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["outcome"]["target_compile_established"] = True
    mutations.append(mutated)

    mutated = copy.deepcopy(original)
    mutated["outcome"]["interpretation"] = "recanonicalized substitute"
    mutations.append(mutated)

    for receipt in mutations:
        with pytest.raises(
            RUNNER.ProbeError,
            match="terminal",
        ) as captured:
            RUNNER._validate_terminal_receipt_for_write(
                receipt,
                status="exact-waferqeq-target-compile-recorded",
                exit_status=0,
            )
        assert captured.value.code == "terminal-receipt-invalid"


def test_full_validator_fault_uses_independent_clock_free_emergency_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)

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
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "validator-fault",
        _hooks=_hooks({}),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["recorded_at_utc"] is None
    assert receipt["outcome"]["target_compile_established"] is False
    assert receipt["outcome"]["reason_codes"] == ["terminal-assembly-failed"]
    assert receipt["errors"][0]["step"] == "terminal"
    assert receipt["claim"]["sha256"] == hashlib.sha256(RUNNER.CLAIM_BYTES).hexdigest()


def test_preclaim_publication_fault_rolls_back_exact_new_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "preclaim-rollback"

    def fail_publication(*_args: object, **_kwargs: object) -> object:
        raise OSError("synthetic preclaim publication fault")

    target = (
        "_commit_attempt_claim_at"
        if os.name == "posix"
        else "_commit_attempt_claim_path"
    )
    monkeypatch.setattr(RUNNER, target, fail_publication)
    with pytest.raises(OSError, match="synthetic preclaim publication fault"):
        RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    assert not (root / RUNNER.RUN_NAME).exists()


def test_existing_unclaimed_run_is_explicit_preclaim_residue(
    tmp_path: Path,
) -> None:
    root = tmp_path / "preclaim-residue"
    root.mkdir(mode=0o700)
    (root / RUNNER.RUN_NAME).mkdir(mode=0o700)
    with pytest.raises(RUNNER.ProbeError) as captured:
        RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    assert captured.value.code == "attempt-preclaim-residue"


@pytest.mark.skipif(
    os.name != "posix",
    reason="descriptor-relative rename custody is POSIX-only",
)
def test_attempt_run_rename_and_substitution_is_rejected(
    tmp_path: Path,
) -> None:
    root = tmp_path / "run-rename"
    attempt = RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    renamed = root / "run-renamed"
    try:
        (root / RUNNER.RUN_NAME).rename(renamed)
        (root / RUNNER.RUN_NAME).mkdir(mode=0o700)
        with pytest.raises(RUNNER.ProbeError) as captured:
            RUNNER._validate_attempt_custody(attempt)
        assert captured.value.code == "attempt-directory-raced"
    finally:
        attempt.close()


@pytest.mark.skipif(
    os.name != "posix",
    reason="descriptor-relative rename custody is POSIX-only",
)
def test_attempt_root_rename_and_substitution_is_rejected(
    tmp_path: Path,
) -> None:
    root = tmp_path / "root-rename"
    attempt = RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    renamed = tmp_path / "root-renamed"
    try:
        root.rename(renamed)
        root.mkdir(mode=0o700)
        with pytest.raises(RUNNER.ProbeError) as captured:
            RUNNER._validate_attempt_custody(attempt)
        assert captured.value.code == "attempt-directory-raced"
    finally:
        attempt.close()


def test_receipt_publish_postcommit_fault_never_overwrites(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    hooks = _hooks({})
    original_create = hooks.create_attempt

    def create_and_arm(root: Path, run_name: str) -> object:
        attempt = original_create(root, run_name)
        if os.name == "posix":
            original_publish = RUNNER._publish_exclusive_at

            def publish_then_fault(
                descriptor: int,
                name: str,
                display: str,
                payload: bytes,
            ) -> object:
                result = original_publish(descriptor, name, display, payload)
                if name == RUNNER.RECEIPT_NAME:
                    raise OSError("synthetic postcommit receipt fault")
                return result

        else:
            original_publish = RUNNER._publish_exclusive_path

            def publish_then_fault(path: Path, payload: bytes) -> object:
                result = original_publish(path, payload)
                if path.name == RUNNER.RECEIPT_NAME:
                    raise OSError("synthetic postcommit receipt fault")
                return result

        monkeypatch.setattr(
            RUNNER,
            (
                "_publish_exclusive_at"
                if os.name == "posix"
                else "_publish_exclusive_path"
            ),
            publish_then_fault,
        )
        return attempt

    hooks.create_attempt = create_and_arm
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "postcommit",
        _hooks=hooks,
    )
    raw = result.receipt_path.read_bytes()
    receipt = json.loads(raw)
    assert result.status == "exact-waferqeq-target-compile-recorded"
    assert result.exit_status == 0
    assert receipt["outcome"]["status"] == "exact-waferqeq-target-compile-recorded"
    assert RUNNER._result_pair_is_exact(result) is True
    assert list(result.run_root.glob(f"{RUNNER.RECEIPT_NAME}*")) == [
        result.receipt_path
    ]


def test_staged_claim_fault_leaves_no_claim_and_attempt_is_unconsumed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "staged-claim-fault"
    if os.name == "posix":
        original_write = RUNNER._write_exclusive_at

        def write_then_fault(
            descriptor: int,
            name: str,
            display: str,
            payload: bytes,
            *,
            mode: int = 0o600,
        ) -> object:
            original_write(
                descriptor,
                name,
                display,
                payload,
                mode=mode,
            )
            raise OSError("synthetic staged claim fsync fault")

        target = "_write_exclusive_at"
    else:
        original_write = RUNNER._write_exclusive

        def write_then_fault(
            path: Path,
            payload: bytes,
            *,
            mode: int = 0o600,
        ) -> object:
            original_write(path, payload, mode=mode)
            raise OSError("synthetic staged claim fsync fault")

        target = "_write_exclusive"

    monkeypatch.setattr(RUNNER, target, write_then_fault)
    with pytest.raises(OSError, match="staged claim"):
        RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    assert not (root / RUNNER.RUN_NAME / RUNNER.CLAIM_NAME).exists()
    assert not (root / RUNNER.RUN_NAME).exists()

    monkeypatch.setattr(RUNNER, target, original_write)
    attempt = RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    try:
        assert (root / RUNNER.RUN_NAME / RUNNER.CLAIM_NAME).read_bytes() == (
            RUNNER.CLAIM_BYTES
        )
    finally:
        attempt.close()


def test_persistent_sidecar_failure_never_exposes_receipt_commit_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    hooks = _hooks({})
    original_create = hooks.create_attempt

    def create_and_arm(root: Path, run_name: str) -> object:
        attempt = original_create(root, run_name)
        if os.name == "posix":
            original_publish = RUNNER._publish_exclusive_at

            def fail_sidecar(
                descriptor: int,
                name: str,
                display: str,
                payload: bytes,
            ) -> object:
                if name == RUNNER.SIDECAR_NAME:
                    raise OSError("synthetic sidecar fault")
                return original_publish(descriptor, name, display, payload)

        else:
            original_publish = RUNNER._publish_exclusive_path

            def fail_sidecar(path: Path, payload: bytes) -> object:
                if path.name == RUNNER.SIDECAR_NAME:
                    raise OSError("synthetic sidecar fault")
                return original_publish(path, payload)

        monkeypatch.setattr(
            RUNNER,
            (
                "_publish_exclusive_at"
                if os.name == "posix"
                else "_publish_exclusive_path"
            ),
            fail_sidecar,
        )
        return attempt

    hooks.create_attempt = create_and_arm
    evidence_root = tmp_path / "sidecar-fault"
    with pytest.raises(RUNNER.TerminalPublicationError):
        RUNNER.run_target_compile_probe(
            _evidence_root=evidence_root,
            _hooks=hooks,
        )
    run_root = evidence_root / RUNNER.RUN_NAME
    assert not run_root.joinpath(RUNNER.RECEIPT_NAME).exists()
    assert not run_root.joinpath(RUNNER.SIDECAR_NAME).exists()
    assert not run_root.joinpath(f".{RUNNER.SIDECAR_NAME}.pending").exists()


@pytest.mark.parametrize(
    ("publication_name", "fault_timing"),
    (
        (RUNNER.SIDECAR_NAME, "pre-effect"),
        (RUNNER.SIDECAR_NAME, "post-effect"),
        (RUNNER.RECEIPT_NAME, "pre-effect"),
        (RUNNER.RECEIPT_NAME, "post-effect"),
    ),
)
def test_terminal_publication_one_shot_fault_matrix_recovers_exact_pair(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    publication_name: str,
    fault_timing: str,
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    hooks = _hooks(state)
    original_create = hooks.create_attempt
    fired = False
    publications: list[str] = []

    def create_and_arm(root: Path, run_name: str) -> object:
        attempt = original_create(root, run_name)
        if os.name == "posix":
            original_publish = RUNNER._publish_exclusive_at

            def fault_once(
                descriptor: int,
                name: str,
                display: str,
                payload: bytes,
            ) -> object:
                nonlocal fired
                publications.append(name)
                targeted = name == publication_name and not fired
                if targeted and fault_timing == "pre-effect":
                    fired = True
                    raise OSError("synthetic pre-effect publication fault")
                result = original_publish(descriptor, name, display, payload)
                if targeted and fault_timing == "post-effect":
                    fired = True
                    raise OSError("synthetic post-effect publication fault")
                return result

        else:
            original_publish = RUNNER._publish_exclusive_path

            def fault_once(path: Path, payload: bytes) -> object:
                nonlocal fired
                publications.append(path.name)
                targeted = path.name == publication_name and not fired
                if targeted and fault_timing == "pre-effect":
                    fired = True
                    raise OSError("synthetic pre-effect publication fault")
                result = original_publish(path, payload)
                if targeted and fault_timing == "post-effect":
                    fired = True
                    raise OSError("synthetic post-effect publication fault")
                return result

        monkeypatch.setattr(
            RUNNER,
            (
                "_publish_exclusive_at"
                if os.name == "posix"
                else "_publish_exclusive_path"
            ),
            fault_once,
        )
        return attempt

    hooks.create_attempt = create_and_arm
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / f"{publication_name}-{fault_timing}",
        _hooks=hooks,
    )
    assert fired is True
    assert publications.index(RUNNER.SIDECAR_NAME) < publications.index(
        RUNNER.RECEIPT_NAME
    )
    assert result.status == "exact-waferqeq-target-compile-recorded"
    assert result.exit_status == 0
    assert RUNNER._result_pair_is_exact(result) is True
    assert not result.run_root.joinpath(
        f".{RUNNER.SIDECAR_NAME}.pending"
    ).exists()
    assert not result.run_root.joinpath(
        f".{RUNNER.RECEIPT_NAME}.pending"
    ).exists()


def test_descriptor_close_fault_preserves_committed_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    original_close = RUNNER.Attempt.close

    def close_then_fault(attempt: object) -> None:
        original_close(attempt)
        raise OSError("synthetic descriptor close fault")

    monkeypatch.setattr(RUNNER.Attempt, "close", close_then_fault)
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "close-fault",
        _hooks=_hooks({}),
    )
    receipt = _receipt(result)
    assert result.exit_status == 0
    assert receipt["outcome"]["status"] == "exact-waferqeq-target-compile-recorded"
    assert RUNNER._result_pair_is_exact(result) is True


@pytest.mark.skipif(
    os.name != "posix",
    reason="mode/uid descriptor custody is POSIX-only",
)
def test_attempt_root_mode_and_run_uid_mutations_are_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "mode-uid-mutation"
    attempt = RUNNER._create_attempt_at_root(root, RUNNER.RUN_NAME)
    try:
        root.chmod(0o755)
        with pytest.raises(RUNNER.ProbeError) as mode_error:
            RUNNER._validate_attempt_custody(attempt)
        assert mode_error.value.code == "attempt-directory-raced"
        root.chmod(0o700)

        original_fstat = RUNNER.os.fstat

        def altered_fstat(descriptor: int) -> object:
            observed = original_fstat(descriptor)
            if descriptor != attempt.descriptor:
                return observed
            return SimpleNamespace(
                st_dev=observed.st_dev,
                st_ino=observed.st_ino,
                st_mode=observed.st_mode,
                st_uid=observed.st_uid + 1,
            )

        monkeypatch.setattr(RUNNER.os, "fstat", altered_fstat)
        with pytest.raises(RUNNER.ProbeError) as uid_error:
            RUNNER._validate_attempt_custody(attempt)
        assert uid_error.value.code == "attempt-directory-raced"
    finally:
        root.chmod(0o700)
        attempt.close()


def test_serialized_protocol_evidence_contains_no_backslash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "protocol-paths",
        _hooks=_hooks({}),
    )
    raw = result.receipt_path.read_bytes()
    receipt = json.loads(raw)
    protocol_strings: list[str] = []

    def collect(value: object, key: str = "") -> None:
        if isinstance(value, dict):
            for child_key, child in value.items():
                collect(child, child_key)
        elif isinstance(value, list):
            for child in value:
                collect(child, key)
        elif isinstance(value, str) and (
            key in {"campaign_root", "cwd", "path", "resolved_path"}
            or key.endswith("argv")
        ):
            protocol_strings.append(value)

    collect(receipt)
    protocol_strings.extend(receipt["environment"]["literal"].values())
    assert protocol_strings
    assert all("\\" not in value for value in protocol_strings)
    assert all("\\" not in argument for argument in RUNNER.VERSION_ARGV)
    assert all("\\" not in argument for argument in RUNNER.COMPILE_ARGV)
    assert all(
        "\\" not in value
        for value in RUNNER._expected_compiler_environment(
            Path("/protocol/run-001")
        ).values()
    )
    assert result.exit_status == 0


def test_absent_output_is_valid_nonadvancing_failure_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    hooks = _hooks({})
    hooks.output_inventory = lambda workspace: _output(
        root=f"{workspace.protocol_path}/out",
        exists=False,
    )
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "absent-output",
        _hooks=hooks,
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["outcome"]["reason_codes"] == ["compiled-output-invalid"]
    assert receipt["outcome"]["target_compile_established"] is False
    assert receipt["output"]["exists"] is False


def _arm_claim_postlink_fault(monkeypatch: pytest.MonkeyPatch) -> None:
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


def test_claim_postlink_fault_returns_exact_terminal_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    _arm_claim_postlink_fault(monkeypatch)
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "claim-postlink",
        _hooks=_hooks({}),
    )
    receipt = _receipt(result)
    claim_path = result.run_root / RUNNER.CLAIM_NAME
    assert claim_path.read_bytes() == RUNNER.CLAIM_BYTES
    assert receipt["claim"]["sha256"] == hashlib.sha256(RUNNER.CLAIM_BYTES).hexdigest()
    assert receipt["outcome"]["target_compile_established"] is False
    assert receipt["outcome"]["reason_codes"] == ["attempt-claim-postcommit-failed"]
    assert receipt["errors"][0]["step"] == "attempt"
    assert result.exit_status == 1
    assert RUNNER._result_pair_is_exact(result) is True


def test_claim_postlink_plus_first_observation_fault_terminalizes_without_compile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    _arm_claim_postlink_fault(monkeypatch)
    state: dict[str, object] = {}
    observation_faulted = False
    if os.name == "posix":
        original_optional_stat = RUNNER._optional_stat_at

        def fail_first_claim_observation(
            descriptor: int,
            name: str,
        ) -> object:
            nonlocal observation_faulted
            if name == RUNNER.CLAIM_NAME and not observation_faulted:
                observation_faulted = True
                raise OSError("synthetic first claim observation fault")
            return original_optional_stat(descriptor, name)

        monkeypatch.setattr(RUNNER, "_optional_stat_at", fail_first_claim_observation)
    else:
        original_optional_stat = RUNNER._optional_stat_path

        def fail_first_claim_observation(path: Path) -> object:
            nonlocal observation_faulted
            if path.name == RUNNER.CLAIM_NAME and not observation_faulted:
                observation_faulted = True
                raise OSError("synthetic first claim observation fault")
            return original_optional_stat(path)

        monkeypatch.setattr(
            RUNNER,
            "_optional_stat_path",
            fail_first_claim_observation,
        )

    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "claim-postlink-observation",
        _hooks=_hooks(state),
    )
    receipt = _receipt(result)
    claim_path = result.run_root / RUNNER.CLAIM_NAME
    assert observation_faulted is True
    assert claim_path.read_bytes() == RUNNER.CLAIM_BYTES
    assert claim_path.lstat().st_nlink == 1
    assert not result.run_root.joinpath(f".{RUNNER.CLAIM_NAME}.pending").exists()
    assert receipt["outcome"]["reason_codes"] == [
        "attempt-claim-postcommit-failed"
    ]
    assert receipt["outcome"]["target_compile_established"] is False
    assert "argv" not in state
    assert RUNNER._result_pair_is_exact(result) is True


def test_claim_pending_unlink_fault_once_recovers_exact_negative_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    unlink_faulted = False
    pending_name = f".{RUNNER.CLAIM_NAME}.pending"
    if os.name == "posix":
        original_unlink = RUNNER.os.unlink

        def fail_claim_pending_unlink_once(
            path: object,
            *args: object,
            **kwargs: object,
        ) -> None:
            nonlocal unlink_faulted
            if Path(path).name == pending_name and not unlink_faulted:
                unlink_faulted = True
                raise OSError("synthetic claim pending unlink fault")
            original_unlink(path, *args, **kwargs)

        monkeypatch.setattr(RUNNER.os, "unlink", fail_claim_pending_unlink_once)
    else:
        original_unlink = Path.unlink

        def fail_claim_pending_unlink_once(
            path: Path,
            *args: object,
            **kwargs: object,
        ) -> None:
            nonlocal unlink_faulted
            if path.name == pending_name and not unlink_faulted:
                unlink_faulted = True
                raise OSError("synthetic claim pending unlink fault")
            original_unlink(path, *args, **kwargs)

        monkeypatch.setattr(Path, "unlink", fail_claim_pending_unlink_once)

    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "claim-pending-unlink",
        _hooks=_hooks(state),
    )
    receipt = _receipt(result)
    claim_path = result.run_root / RUNNER.CLAIM_NAME
    assert unlink_faulted is True
    assert claim_path.read_bytes() == RUNNER.CLAIM_BYTES
    assert claim_path.lstat().st_nlink == 1
    assert not result.run_root.joinpath(pending_name).exists()
    assert receipt["outcome"]["reason_codes"] == [
        "attempt-claim-postcommit-failed"
    ]
    assert "argv" not in state
    assert RUNNER._result_pair_is_exact(result) is True


def test_postclaim_pre_return_fault_is_terminalized_and_never_compiles(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    target = (
        "_commit_attempt_claim_at"
        if os.name == "posix"
        else "_commit_attempt_claim_path"
    )
    original_commit = getattr(RUNNER, target)

    def commit_then_fault(attempt: object, payload: bytes) -> None:
        original_commit(attempt, payload)
        raise OSError("synthetic postclaim pre-return fault")

    monkeypatch.setattr(RUNNER, target, commit_then_fault)
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "postclaim-pre-return",
        _hooks=_hooks(state),
    )
    receipt = _receipt(result)
    assert receipt["outcome"]["reason_codes"] == [
        "attempt-claim-postcommit-failed"
    ]
    assert receipt["outcome"]["target_compile_established"] is False
    assert "argv" not in state
    assert RUNNER._result_pair_is_exact(result) is True


def test_persistent_final_claim_identity_fault_is_not_reused_after_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install_custody(monkeypatch)
    _arm_claim_postlink_fault(monkeypatch)
    final_identity_calls = 0
    if os.name == "posix":
        original_identity = RUNNER._file_identity_at

        def reject_final_claim_identity(
            descriptor: int,
            name: str,
            display: str,
            **kwargs: object,
        ) -> object:
            nonlocal final_identity_calls
            if name == RUNNER.CLAIM_NAME:
                final_identity_calls += 1
                raise RUNNER.ProbeError(
                    "synthetic-persistent-claim-identity-fault",
                    "identity",
                    "synthetic persistent final claim identity fault",
                )
            return original_identity(
                descriptor,
                name,
                display,
                **kwargs,
            )

        monkeypatch.setattr(
            RUNNER,
            "_file_identity_at",
            reject_final_claim_identity,
        )
    else:
        original_identity = RUNNER._file_identity

        def reject_final_claim_identity(
            path: Path,
            **kwargs: object,
        ) -> object:
            nonlocal final_identity_calls
            if path.name == RUNNER.CLAIM_NAME:
                final_identity_calls += 1
                raise RUNNER.ProbeError(
                    "synthetic-persistent-claim-identity-fault",
                    "identity",
                    "synthetic persistent final claim identity fault",
                )
            return original_identity(path, **kwargs)

        monkeypatch.setattr(
            RUNNER,
            "_file_identity",
            reject_final_claim_identity,
        )

    evidence_root = tmp_path / "persistent-claim-identity"
    state: dict[str, object] = {}
    with pytest.raises(RUNNER.ClaimedAttemptHandoff):
        RUNNER.run_target_compile_probe(
            _evidence_root=evidence_root,
            _hooks=_hooks(state),
        )
    run_root = evidence_root / RUNNER.RUN_NAME
    assert final_identity_calls >= 2 * RUNNER.CLAIM_RECOVERY_ATTEMPTS
    assert (run_root / RUNNER.CLAIM_NAME).read_bytes() == RUNNER.CLAIM_BYTES
    assert not (run_root / RUNNER.RECEIPT_NAME).exists()
    assert not (run_root / RUNNER.SIDECAR_NAME).exists()
    assert "argv" not in state


@pytest.mark.skipif(
    os.name != "posix",
    reason="SDK entry permission custody is POSIX-only",
)
@pytest.mark.parametrize(
    ("kind", "mode"),
    (
        ("file", 0o620),
        ("file", 0o602),
        ("directory", 0o720),
        ("directory", 0o702),
    ),
)
def test_sdk_inventory_rejects_group_or_other_writable_entries(
    tmp_path: Path,
    kind: str,
    mode: int,
) -> None:
    root = tmp_path / "sdk"
    root.mkdir(mode=0o755)
    root.chmod(0o755)
    entry = root / "entry"
    if kind == "directory":
        entry.mkdir()
    else:
        entry.write_bytes(b"sdk control")
    entry.chmod(mode)

    with pytest.raises(RUNNER.ProbeError) as captured:
        RUNNER._bounded_directory_observation(root, expected_mode="0755")

    assert (captured.value.code, captured.value.step) == (
        "sdk-entry-writable-by-others",
        "custody",
    )


def test_unqualified_readiness_is_nonconsuming_and_launch_free(tmp_path: Path) -> None:
    root = tmp_path / "unqualified"
    state: dict[str, object] = {}
    result = RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=_hooks(state, readiness_qualified=False),
    )
    assert isinstance(result, RUNNER.ReadinessAdvisoryResult)
    assert result.status == "sdk-readiness-not-qualified"
    assert result.record["qualified"] is False
    assert state["events"] == ["lock-acquired", "readiness", "lock-released"]
    assert state["release_count"] == 1
    assert "argv" not in state
    assert not root.exists()
    assert not (root / RUNNER.RUN_NAME / RUNNER.CLAIM_NAME).exists()
    assert not (root / RUNNER.RUN_NAME / RUNNER.RECEIPT_NAME).exists()
    shared = result.record["shared_lock"]
    produced = _producer_lock_record()
    for field in RUNNER.LOCK_BINDING_FIELDS:
        assert shared[field] == produced[field]


def _install_valid_production_startup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected = next(
        row for row in RUNNER.CONTROL_SPECS if row["role"] == "host_python"
    )
    link_info = SimpleNamespace(
        st_ctime_ns=8,
        st_dev=1,
        st_ino=2,
        st_mode=stat.S_IFLNK | 0o777,
        st_mtime_ns=7,
        st_nlink=1,
        st_size=len(str(expected["link_text"])),
        st_uid=0,
    )

    class FrozenHostPython:
        def lstat(self) -> object:
            return link_info

        def resolve(self, *, strict: bool) -> str:
            assert strict is True
            return str(expected["resolved_path"])

    monkeypatch.setattr(
        RUNNER.os,
        "environ",
        dict(RUNNER.RUNNER_STARTUP_ENVIRONMENT),
    )
    monkeypatch.setattr(
        RUNNER,
        "sys",
        SimpleNamespace(
            executable=RUNNER.HOST_PYTHON_PATH_TEXT,
            flags=SimpleNamespace(dont_write_bytecode=1, isolated=1),
        ),
    )
    monkeypatch.setattr(RUNNER, "HOST_PYTHON_PATH", FrozenHostPython())
    monkeypatch.setattr(
        RUNNER.os,
        "readlink",
        lambda _path: str(expected["link_text"]),
    )
    monkeypatch.setattr(
        RUNNER,
        "_file_identity",
        lambda *_args, **_kwargs: {
            "resolved_path": str(expected["resolved_path"])
        },
    )


def test_production_startup_accepts_only_exact_isolated_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_valid_production_startup(monkeypatch)
    RUNNER._validate_production_startup()
    assert RUNNER.RUNNER_STARTUP_ENVIRONMENT == {
        "HOME": "/home/ubuntu",
        "LANG": "C",
        "LC_ALL": "C",
        "LOGNAME": "ubuntu",
        "PATH": "/usr/bin:/bin",
        "TZ": "UTC",
        "USER": "ubuntu",
    }


@pytest.mark.parametrize(
    ("mutation", "expected_code"),
    (
        ("environment", "runner-startup-environment-mismatch"),
        ("executable", "host-python-invocation-mismatch"),
        ("isolated", "host-python-invocation-mismatch"),
        ("bytecode", "host-python-invocation-mismatch"),
        ("link", "host-python-control-mismatch"),
    ),
)
def test_production_startup_rejects_every_boundary_drift(
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
    expected_code: str,
) -> None:
    _install_valid_production_startup(monkeypatch)
    if mutation == "environment":
        RUNNER.os.environ["UNFROZEN"] = "1"
    elif mutation == "executable":
        RUNNER.sys.executable = "/usr/bin/python"
    elif mutation == "isolated":
        RUNNER.sys.flags.isolated = 0
    elif mutation == "bytecode":
        RUNNER.sys.flags.dont_write_bytecode = 0
    else:
        monkeypatch.setattr(RUNNER.os, "readlink", lambda _path: "python3.11")

    with pytest.raises(RUNNER.ProbeError) as captured:
        RUNNER._validate_production_startup()
    assert captured.value.code == expected_code


def test_preclaim_readiness_hash_mismatch_is_bounded_and_nonconsuming(
    tmp_path: Path,
) -> None:
    root = tmp_path / "malformed-readiness"
    state: dict[str, object] = {}
    hooks = _hooks(state)
    original = hooks.readiness_under_lock
    assert original is not None

    def malformed(lock: object) -> object:
        evidence = original(lock)
        evidence.record["scans"]["first_sha256"] = "0" * 64
        evidence = RUNNER.ReadinessEvidence(
            record=evidence.record,
            record_sha256=RUNNER._sha(RUNNER._canonical(evidence.record) + b"\n"),
        )
        return evidence

    hooks.readiness_under_lock = malformed
    result = RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=hooks,
    )
    assert isinstance(result, RUNNER.PreclaimFailureResult)
    expected = copy.deepcopy(RUNNER.PRECLAIM_FAILURE_POLICY)
    expected_exit_status = expected.pop("exit_status")
    expected["authority"] = RUNNER.AUTHORITY
    expected["run_name"] = RUNNER.RUN_NAME
    assert result.record == expected
    assert result.status == expected["status"]
    assert result.exit_status == expected_exit_status
    raw = RUNNER._canonical(result.record) + b"\n"
    assert result.record_sha256 == hashlib.sha256(raw).hexdigest()
    assert state["release_count"] == 1
    assert "claim" not in state["events"]
    assert "argv" not in state
    assert not root.exists()


def test_preclaim_readiness_hook_policy_error_is_bounded_and_nonconsuming(
    tmp_path: Path,
) -> None:
    root = tmp_path / "readiness-hook-rejection"
    state: dict[str, object] = {}
    hooks = _hooks(state)

    def rejected(_lock: object) -> object:
        state["events"].append("readiness")
        raise RUNNER.ProbeError(
            "sdk-readiness-record-invalid",
            "readiness",
            "untrusted producer detail that must not escape",
        )

    hooks.readiness_under_lock = rejected
    result = RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=hooks,
    )

    assert isinstance(result, RUNNER.PreclaimFailureResult)
    assert result.record["attempt_consumed"] is False
    assert result.record["launch_counts"] == {
        "child_process": 0,
        "compiler": 0,
        "runtime": 0,
        "simulator": 0,
        "version_probe": 0,
        "wse": 0,
    }
    assert state["events"] == ["lock-acquired", "readiness", "lock-released"]
    assert state["release_count"] == 1
    assert "argv" not in state
    assert not root.exists()
    assert b"untrusted producer detail" not in RUNNER._canonical(result.record)


@pytest.mark.parametrize("failure", ("missing", "unknown-code", "exception"))
def test_preclaim_readiness_hook_fault_is_normalized_without_traceback(
    tmp_path: Path,
    failure: str,
) -> None:
    root = tmp_path / failure
    state: dict[str, object] = {}
    hooks = _hooks(state)
    if failure == "missing":
        hooks.readiness_under_lock = None
    elif failure == "unknown-code":

        def unknown(_lock: object) -> object:
            raise RUNNER.ProbeError(
                "untrusted-readiness-code",
                "readiness",
                "untrusted readiness detail",
            )

        hooks.readiness_under_lock = unknown
    else:

        def unexpected(_lock: object) -> object:
            raise RuntimeError("untrusted readiness exception detail")

        hooks.readiness_under_lock = unexpected

    result = RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=hooks,
    )
    assert isinstance(result, RUNNER.PreclaimFailureResult)
    assert result.record["error"] == {
        "code": "sdk-readiness-failed",
        "message": "preclaim readiness evaluation failed",
        "step": "readiness",
    }
    assert result.record["attempt_consumed"] is False
    assert result.record["campaign_created"] is False
    assert result.record["launch_counts"]["child_process"] == 0
    assert state["events"] == ["lock-acquired", "lock-released"]
    assert state["release_count"] == 1
    assert "argv" not in state
    assert not root.exists()
    raw = RUNNER._canonical(result.record)
    assert b"untrusted readiness" not in raw


@pytest.mark.parametrize(
    "stage",
    ("source", "controls", "launcher", "repository", "git", "census", "endpoint"),
)
def test_every_preclaim_static_hook_failure_is_bounded_and_nonconsuming(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    stage: str,
) -> None:
    _install_custody(monkeypatch)
    root = tmp_path / stage
    state: dict[str, object] = {}
    hooks = _hooks(state)

    def fail() -> object:
        raise RuntimeError(f"untrusted {stage} detail")

    if stage == "source":
        hooks.source_snapshot = fail
    elif stage == "controls":
        hooks.control_snapshot = fail
    elif stage == "launcher":
        hooks.launcher_snapshot = fail
    elif stage == "repository":
        monkeypatch.setattr(RUNNER, "_repository_controls_snapshot", fail)
    elif stage == "git":
        monkeypatch.setattr(RUNNER, "_git_custody", lambda **_kwargs: fail())
    elif stage == "census":
        hooks.census = fail
    else:
        hooks.forbidden_environment = lambda: (["CMADDR"], [])

    result = RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=hooks,
    )
    assert isinstance(result, RUNNER.PreclaimFailureResult)
    expected_code = (
        "endpoint-environment-present"
        if stage == "endpoint"
        else "preclaim-static-custody-invalid"
    )
    assert result.record["error"]["code"] == expected_code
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
    assert state["events"] == [
        "lock-acquired",
        "readiness",
        "plan-loaded",
        "lock-released",
    ]
    assert state["release_count"] == 1
    assert "argv" not in state
    assert not root.exists()
    assert f"untrusted {stage} detail".encode() not in RUNNER._canonical(
        result.record
    )


@pytest.mark.parametrize(
    "stage",
    ("source", "controls", "launcher", "repository", "git"),
)
def test_static_custody_change_across_claim_terminalizes_without_process_launch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    stage: str,
) -> None:
    _install_custody(monkeypatch)
    state: dict[str, object] = {}
    hooks = _hooks(state)
    calls = 0

    def changed(value: object, mutate: object) -> object:
        nonlocal calls
        calls += 1
        current = copy.deepcopy(value)
        if calls == 2:
            mutate(current)
        return current

    if stage == "source":
        hooks.source_snapshot = lambda: changed(
            SOURCE_ROWS,
            lambda rows: rows[0].__setitem__("sha256", "0" * 64),
        )
    elif stage == "controls":
        hooks.control_snapshot = lambda: changed(
            CONTROL_ROWS,
            lambda rows: rows[0].__setitem__("sha256", "0" * 64),
        )
    elif stage == "launcher":
        hooks.launcher_snapshot = lambda: changed(
            LAUNCHER_SNAPSHOT,
            lambda snapshot: snapshot["sdk_directory"].__setitem__(
                "tree_sha256", "0" * 64
            ),
        )
    elif stage == "repository":
        monkeypatch.setattr(
            RUNNER,
            "_repository_controls_snapshot",
            lambda: changed(
                REPOSITORY_ROWS,
                lambda records: records["verifier"].__setitem__(
                    "sha256", "0" * 64
                ),
            ),
        )
    else:
        git = {
            "commit": "1" * 40,
            "detached_head": True,
            "exact_head_tags": [RUNNER.TARGET_SOURCE_TAG],
            "message_field_order": list(RUNNER.TAG_FIELD_ORDER),
            "message_fields": {},
            "message_narrative": RUNNER.TAG_NARRATIVE,
            "origin": RUNNER.EXPECTED_ORIGIN,
            "read_only_git_probe_count": 10,
            "tag": RUNNER.TARGET_SOURCE_TAG,
            "tag_object": "2" * 40,
            "tagger_identity": RUNNER.TAGGER_IDENTITY,
            "tree": "3" * 40,
            "worktree_clean": True,
        }
        monkeypatch.setattr(
            RUNNER,
            "_git_custody",
            lambda **_kwargs: changed(
                git,
                lambda record: record.__setitem__("commit", "4" * 40),
            ),
        )

    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / stage,
        _hooks=hooks,
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    expected_reason = (
        "terminal-assembly-failed"
        if stage in {"source", "controls", "launcher"}
        else "preclaim-static-custody-changed"
    )
    assert receipt["outcome"]["reason_codes"] == [expected_reason]
    assert receipt["outcome"]["target_compile_established"] is False
    assert receipt["outcome"]["advances_to_f0"] is False
    if expected_reason == "terminal-assembly-failed":
        assert receipt["errors"] == [
            {
                "code": "terminal-assembly-failed",
                "message": "terminal receipt assembly or validation failed",
                "step": "terminal",
            }
        ]
    assert "argv" not in state
    assert state["release_count"] == 1


@pytest.mark.parametrize(
    "field",
    ("ctime_ns", "gid", "mtime_ns", "size_bytes", "identity_sha256"),
)
def test_preclaim_full_lock_identity_tamper_is_nonconsuming(
    tmp_path: Path,
    field: str,
) -> None:
    root = tmp_path / field
    state: dict[str, object] = {}
    hooks = _hooks(state)
    original = hooks.readiness_under_lock
    assert original is not None

    def malformed(lock: object) -> object:
        evidence = original(lock)
        shared = evidence.record["shared_lock"]
        if field == "identity_sha256":
            shared[field] = "0" * 64
            lock.record[field] = "0" * 64
        else:
            shared[field] += 1
            lock.record[field] += 1
        return RUNNER.ReadinessEvidence(
            record=evidence.record,
            record_sha256=RUNNER._sha(RUNNER._canonical(evidence.record) + b"\n"),
        )

    hooks.readiness_under_lock = malformed
    result = RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=hooks,
    )
    assert isinstance(result, RUNNER.PreclaimFailureResult)
    assert result.record["attempt_consumed"] is False
    assert result.record["launch_counts"] == {
        "child_process": 0,
        "compiler": 0,
        "runtime": 0,
        "simulator": 0,
        "version_probe": 0,
        "wse": 0,
    }
    assert state["events"] == ["lock-acquired", "readiness", "lock-released"]
    assert not root.exists()


def test_preclaim_failure_cli_is_canonical_and_traceback_free(
    monkeypatch: pytest.MonkeyPatch,
    capsysbinary: pytest.CaptureFixture[bytes],
) -> None:
    result = RUNNER._preclaim_failure_result(
        RUNNER.ProbeError(
            "sdk-readiness-record-invalid",
            "readiness",
            "untrusted detail that must not be emitted",
        ),
        run_name=RUNNER.RUN_NAME,
    )
    monkeypatch.setattr(
        RUNNER,
        "run_target_compile_probe",
        lambda **_kwargs: result,
    )
    assert RUNNER.main([]) == RUNNER.PRECLAIM_FAILURE_POLICY["exit_status"]
    captured = capsysbinary.readouterr()
    assert captured.out == RUNNER._canonical(result.record) + b"\n"
    assert captured.err == b""
    assert b"untrusted detail" not in captured.out


def test_existing_campaign_is_rejected_before_readiness_scan(tmp_path: Path) -> None:
    root = tmp_path / "existing-campaign"
    (root / RUNNER.RUN_NAME).mkdir(parents=True)
    state: dict[str, object] = {}
    result = RUNNER.run_target_compile_probe(
        _evidence_root=root,
        _hooks=_hooks(state),
    )
    assert isinstance(result, RUNNER.PreclaimFailureResult)
    assert result.record["error"]["code"] == "attempt-preclaim-residue"
    assert state["events"] == ["lock-acquired", "lock-released"]
    assert state["release_count"] == 1
    assert "argv" not in state


def test_readiness_validator_rejects_forged_qualified_symlink(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_custody(monkeypatch)
    result = RUNNER.run_target_compile_probe(
        _evidence_root=tmp_path / "forged-readiness-symlink",
        _hooks=_hooks({}),
    )
    receipt = _receipt(result)
    mutated = copy.deepcopy(receipt)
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
        snapshot = mutated["readiness"]["record"]["scans"][label]
        snapshot["entries"] = [copy.deepcopy(row)]
        snapshot["entry_count"] = 1
        snapshot["tree_sha256"] = RUNNER._sha(
            RUNNER._canonical(
                {"entries": snapshot["entries"], "root": snapshot["root"]}
            )
        )
        mutated["readiness"]["record"]["scans"][f"{label}_sha256"] = RUNNER._sha(
            RUNNER._canonical(snapshot)
        )
    record = mutated["readiness"]["record"]
    mutated["readiness"]["record_sha256"] = RUNNER._sha(
        RUNNER._canonical(record) + b"\n"
    )
    with pytest.raises(RUNNER.ProbeError) as captured:
        RUNNER._validate_terminal_receipt_for_write(
            mutated,
            status="exact-waferqeq-target-compile-recorded",
            exit_status=0,
        )
    assert captured.value.code == "terminal-receipt-invalid"


def test_direct_entry_guard_is_last_after_all_runtime_bindings() -> None:
    tree = ast.parse(RUNNER_PATH.read_text(encoding="utf-8"), filename=str(RUNNER_PATH))
    guards = [
        (index, node)
        for index, node in enumerate(tree.body)
        if isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and isinstance(node.test.left, ast.Name)
        and node.test.left.id == "__name__"
        and len(node.test.ops) == 1
        and isinstance(node.test.ops[0], ast.Eq)
        and len(node.test.comparators) == 1
        and isinstance(node.test.comparators[0], ast.Constant)
        and node.test.comparators[0].value == "__main__"
    ]
    assert len(guards) == 1
    guard_index, guard = guards[0]
    assert guard_index == len(tree.body) - 1
    assert isinstance(guard.body[0], ast.Raise)

    repository_control_bindings = [
        index
        for index, node in enumerate(tree.body)
        if isinstance(node, ast.AnnAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id == "REPOSITORY_CONTROL_NAMES"
    ]
    assert len(repository_control_bindings) == 1
    assert repository_control_bindings[0] < guard_index


def _literal_probe_error_bindings() -> frozenset[tuple[str, str]]:
    tree = ast.parse(RUNNER_PATH.read_text(encoding="utf-8"), filename=str(RUNNER_PATH))
    bindings: set[tuple[str, str]] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "ProbeError"
        ):
            assert len(node.args) >= 2
            code = ast.literal_eval(node.args[0])
            step = ast.literal_eval(node.args[1])
            assert isinstance(code, str) and isinstance(step, str)
            bindings.add((code, step))
    return frozenset(bindings)


def test_runner_reason_policy_is_independently_exact_immutable_and_duplicate_free() -> (
    None
):
    nonnormal = frozenset(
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
    emitted = _literal_probe_error_bindings()
    flattened = [
        (reason, step)
        for step, reasons in RUNNER.TERMINAL_REASON_GROUPS.items()
        for reason in reasons
    ]
    assert len(flattened) == len({reason for reason, _step in flattened})
    assert set(flattened) == set(emitted - nonnormal)
    assert emitted == frozenset(flattened) | nonnormal
    assert all(
        isinstance(reasons, frozenset)
        for reasons in RUNNER.TERMINAL_REASON_GROUPS.values()
    )
    with pytest.raises(TypeError):
        RUNNER.TERMINAL_REASON_GROUPS["synthetic"] = frozenset()  # type: ignore[index]


def test_readiness_authority_is_distinct_all_false_and_matches_producer() -> None:
    assert RUNNER.AUTHORITY["compiler_observation"] is True
    assert RUNNER.READINESS_AUTHORITY["compiler_observation"] is False
    assert RUNNER.READINESS_AUTHORITY is not RUNNER.AUTHORITY
    assert not any(RUNNER.READINESS_AUTHORITY.values())
    assert RUNNER.READINESS_AUTHORITY == READINESS.AUTHORITY
    assert RUNNER.READINESS_ZERO_LAUNCH_COUNTS == READINESS.ZERO_LAUNCH_COUNTS
    assert RUNNER.SDK_READINESS_POLICY["record_authority"] == (
        RUNNER.READINESS_AUTHORITY
    )


def test_readiness_module_accepts_only_the_exact_producer_contract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    imported: list[str] = []

    def load(name: str) -> object:
        imported.append(name)
        return READINESS

    monkeypatch.setattr(RUNNER.importlib, "import_module", load)
    assert RUNNER._readiness_module() is READINESS
    assert imported == ["tools.exp016_d0r2_sdk_readiness"]


@pytest.mark.parametrize(
    "mutation",
    ("authority", "launch-counts", "missing-authority", "missing-launch-counts"),
)
def test_readiness_module_rejects_every_producer_contract_drift(
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    producer = SimpleNamespace(
        SDK_ROOT=READINESS.SDK_ROOT,
        SHARED_LOCK_PATH=READINESS.SHARED_LOCK_PATH,
        READINESS_SCHEMA=READINESS.READINESS_SCHEMA,
        AUTHORITY=copy.deepcopy(READINESS.AUTHORITY),
        ZERO_LAUNCH_COUNTS=copy.deepcopy(READINESS.ZERO_LAUNCH_COUNTS),
    )
    if mutation == "authority":
        producer.AUTHORITY["compiler_observation"] = True
    elif mutation == "launch-counts":
        producer.ZERO_LAUNCH_COUNTS["compiler"] = 1
    elif mutation == "missing-authority":
        del producer.AUTHORITY
    else:
        del producer.ZERO_LAUNCH_COUNTS
    monkeypatch.setattr(RUNNER.importlib, "import_module", lambda _name: producer)

    with pytest.raises(RUNNER.ProbeError) as captured:
        RUNNER._readiness_module()
    assert (captured.value.code, captured.value.step) == (
        "sdk-readiness-module-mismatch",
        "readiness",
    )


@pytest.mark.parametrize(
    ("mutation", "expected_message"),
    (
        ("authority", "readiness evidence policy differs"),
        ("launch-counts", "readiness evidence policy differs"),
        ("record-digest", "readiness evidence digest differs"),
    ),
)
def test_preclaim_consumer_splits_policy_and_digest_contract_rejection(
    mutation: str,
    expected_message: str,
) -> None:
    state: dict[str, object] = {}
    hooks = _hooks(state)
    lock = hooks.acquire_lock(RUNNER.SHARED_LOCK_PATH)
    try:
        evidence = _readiness_evidence(lock)
        if mutation == "authority":
            evidence.record["authority"]["compiler_observation"] = True
            evidence = RUNNER.ReadinessEvidence(
                record=evidence.record,
                record_sha256=RUNNER._sha(RUNNER._canonical(evidence.record) + b"\n"),
            )
        elif mutation == "launch-counts":
            evidence.record["launch_counts"]["compiler"] = 1
            evidence = RUNNER.ReadinessEvidence(
                record=evidence.record,
                record_sha256=RUNNER._sha(RUNNER._canonical(evidence.record) + b"\n"),
            )
        else:
            evidence = RUNNER.ReadinessEvidence(
                record=evidence.record,
                record_sha256="0" * 64,
            )

        with pytest.raises(RUNNER.ProbeError) as captured:
            RUNNER._validate_preclaim_readiness(evidence, lock)
        assert (captured.value.code, captured.value.step) == (
            "sdk-readiness-record-invalid",
            "readiness",
        )
        assert captured.value.message == expected_message
    finally:
        lock.release()


@pytest.mark.parametrize("mutation", ("authority", "launch-counts"))
def test_recanonicalized_readiness_contract_drift_is_bounded_and_nonconsuming(
    tmp_path: Path,
    mutation: str,
) -> None:
    root = tmp_path / mutation
    state: dict[str, object] = {}
    hooks = _hooks(state)
    original = hooks.readiness_under_lock
    assert original is not None

    def forged(lock: object) -> object:
        evidence = original(lock)
        if mutation == "authority":
            evidence.record["authority"]["compiler_observation"] = True
        else:
            evidence.record["launch_counts"]["compiler"] = 1
        return RUNNER.ReadinessEvidence(
            record=evidence.record,
            record_sha256=RUNNER._sha(RUNNER._canonical(evidence.record) + b"\n"),
        )

    hooks.readiness_under_lock = forged
    result = RUNNER.run_target_compile_probe(_evidence_root=root, _hooks=hooks)
    assert isinstance(result, RUNNER.PreclaimFailureResult)
    assert result.record["error"] == {
        "code": "sdk-readiness-record-invalid",
        "message": "preclaim readiness authentication rejected",
        "step": "readiness",
    }
    assert result.record["attempt_consumed"] is False
    assert result.record["campaign_created"] is False
    assert result.record["launch_counts"] == RUNNER.READINESS_ZERO_LAUNCH_COUNTS
    assert state["events"] == ["lock-acquired", "readiness", "lock-released"]
    assert "argv" not in state
    assert not root.exists()
