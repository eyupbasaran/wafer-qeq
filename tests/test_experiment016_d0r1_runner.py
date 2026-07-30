from __future__ import annotations

import json
import os
import stat
import sys
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "tools/run_exp016_d0r1_compiler_observation.py"
LOADER = SourceFileLoader(
    "waferqeq_exp016_d0r1_runner_tests",
    str(RUNNER_PATH),
)
SPEC = spec_from_loader(LOADER.name, LOADER)
assert SPEC is not None
RUNNER = module_from_spec(SPEC)
sys.modules[LOADER.name] = RUNNER
LOADER.exec_module(RUNNER)


class _Monitor:
    def __init__(self, state: dict[str, Any]) -> None:
        self.state = state

    def start(self) -> None:
        self.state["monitor_starts"] = int(self.state.get("monitor_starts", 0)) + 1

    def stop(self) -> dict[str, object]:
        self.state["monitor_stops"] = int(self.state.get("monitor_stops", 0)) + 1
        return {
            "interval_milliseconds": 50,
            "read_errors": [],
            "sample_count": 2,
            "thread_terminated": True,
            "unexpected": [],
            "unexpected_overflow": False,
        }


def _create_attempt(
    evidence_root: Path,
    run_name: str,
) -> tuple[Path, dict[str, object]]:
    evidence_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    run_root = evidence_root / run_name
    try:
        run_root.mkdir(mode=0o700)
    except FileExistsError as error:
        raise RUNNER.D0R1CollectorError(
            "attempt-not-fresh",
            "attempt",
            "synthetic attempt already exists",
        ) from error
    claim_path = run_root / RUNNER.CLAIM_NAME
    RUNNER._write_exclusive(claim_path, RUNNER.CLAIM_PAYLOAD)
    return run_root, {
        "mode_octal": "0600",
        "path": str(claim_path),
        "sha256": RUNNER._sha(RUNNER.CLAIM_PAYLOAD),
        "size_bytes": len(RUNNER.CLAIM_PAYLOAD),
    }


def _raw_evidence(outcome: str) -> dict[str, object]:
    record = {"outcome": outcome}
    payload = RUNNER._canonical(record) + b"\n"
    return {
        "canonical": True,
        "mode_octal": "0600",
        "path": RUNNER.RAW_WORKER_RECEIPT_NAME,
        "payload_b64": __import__("base64").b64encode(payload).decode("ascii"),
        "record": record,
        "sha256": RUNNER._sha(payload),
        "size_bytes": len(payload),
    }


def _capture(outcome: str) -> object:
    return RUNNER._WorkerCapture(
        raw=b"synthetic\n",
        raw_evidence=_raw_evidence(outcome),
        receipt={"outcome": outcome},
        processes={
            "compile": {"synthetic": True},
            "version_probe": {"synthetic": True},
        },
        outcome=outcome,
    )


def _controls() -> dict[str, object]:
    return {
        "worker": {
            "mode_octal": "0644",
            "path": ("experiments/016_generic_csl_backend/compile_development.py"),
            "sha256": "a" * 64,
            "size_bytes": 1,
        }
    }


def _synthetic_inventory(*, empty: bool) -> dict[str, object]:
    files = (
        []
        if empty
        else [
            {
                "mode_octal": "0600",
                "path": "compiler-temp",
                "sha256": "d" * 64,
                "size_bytes": 3,
            }
        ]
    )
    return {
        "complete_tree_sha256": "e" * 64,
        "directories": [],
        "entry_count": 0 if empty else 1,
        "file_tree_sha256": "f" * 64,
        "files": files,
        "root_mode_octal": "0700",
        "total_bytes": 0 if empty else 3,
    }


def _synthetic_launcher_snapshot(
    run_root: Path,
    *,
    post: bool,
    changed: bool = False,
) -> dict[str, object]:
    tmp_path = run_root / "tmp"
    tmpdir = {
        "ctime_ns": 2 if post else 1,
        "device": 7,
        "empty": not post,
        "gid": 1000,
        "inode": 9 if changed else 8,
        "inventory": _synthetic_inventory(empty=not post),
        "mode_octal": "0700",
        "mtime_ns": 2 if post else 1,
        "nlink": 2,
        "path": str(tmp_path),
        "resolved_path": str(tmp_path),
        "size_bytes": 4099 if post else 4096,
        "uid": 1000,
    }
    sdk = RUNNER.FIXED_CSLC_PATH.parent
    sdk_directory = {
        "ctime_ns": 11,
        "device": 12,
        "gid": 1000,
        "inode": 13,
        "mode_octal": "0755",
        "mtime_ns": 14,
        "nlink": 2,
        "path": str(sdk),
        "resolved_path": str(sdk),
        "size_bytes": 4096,
        "uid": 1000,
    }
    return {
        "sdk_sif_selection": {
            "directory": sdk_directory,
            "glob_pattern": str(sdk / "*.sif"),
            "matches": [str(RUNNER.FIXED_SIF_PATH)],
            "selected_path": str(RUNNER.FIXED_SIF_PATH),
        },
        "tmpdir": tmpdir,
    }


def _synthetic_lock_record(path: Path) -> dict[str, object]:
    return {
        "acquired": True,
        "mode_octal": "0600",
        "observation_window": (
            "acquired-before-pre-census-released-after-post-census-"
            "and-monitor-stop-before-receipt"
        ),
        "path": str(path),
        "release_attempted": False,
        "release_completed": False,
        "release_error_type": None,
        "release_result": "pending",
        "shared_across_campaigns": True,
    }


def _hooks(
    state: dict[str, Any],
    *,
    outcome: str = RUNNER.WORKER_SUCCESS_OUTCOME,
    trigger: str = "complete",
) -> object:
    controls = _controls()
    tree_a = {"identity": "a"}
    tree_b = {"identity": "b"}
    if trigger == "pre-import-tree-race":
        inventories = [tree_a, tree_b]
    elif trigger == "pre-import-tree-observation-failed-one":
        inventories = [
            RuntimeError("synthetic secret first inventory failure"),
            tree_a,
        ]
    elif trigger == "pre-import-tree-observation-failed-both":
        inventories = [
            RuntimeError("synthetic secret first inventory failure"),
            OSError("synthetic secret second inventory failure"),
        ]
    elif trigger == "post-import-tree-race":
        inventories = [tree_a, tree_a, tree_b]
    elif trigger == "post-import-tree-observation-failed":
        inventories = [
            tree_a,
            tree_a,
            RuntimeError("synthetic secret post inventory failure"),
        ]
    else:
        inventories = [tree_a, tree_a, tree_a]
    state["inventories"] = list(inventories)
    state["external_calls"] = 0
    state["network_calls"] = 0

    def load_contract() -> tuple[
        dict[str, object],
        dict[str, object],
        dict[str, object],
    ]:
        state["load_contract_calls"] = int(state.get("load_contract_calls", 0)) + 1
        return (
            {"synthetic": True},
            {"synthetic_contract": True},
            {"records": controls},
        )

    def acquire(path: Path) -> object:
        state.setdefault("events", []).append("lock-acquired")
        state["lock_path"] = path
        record = _synthetic_lock_record(path)
        state["lock_record"] = record

        def release() -> None:
            state.setdefault("events", []).append("lock-release")
            state["lock_release_calls"] = int(state.get("lock_release_calls", 0)) + 1
            state["lock_released"] = True
            if trigger in {
                "lock-release-failed",
                "pre-census-release-failed",
            }:
                raise OSError("synthetic secret release diagnostic")

        return RUNNER._HeldLock(
            descriptor=-1,
            record=record,
            release=release,
        )

    def source_and_gates(
        *_args: object,
    ) -> tuple[
        dict[str, object],
        dict[str, object],
    ]:
        state["source_calls"] = int(state.get("source_calls", 0)) + 1
        if trigger == "preflight-failed":
            raise RUNNER.D0R1CollectorError(
                "source-gate-rejected",
                "source",
                "synthetic source rejection",
            )
        return {"synthetic_source": True}, {"synthetic_gates": True}

    def worker(**arguments: object) -> object:
        state.setdefault("worker_calls", []).append(arguments)
        state["worker_environment"] = dict(os.environ)
        if trigger == "worker-exception":
            raise RuntimeError("synthetic worker exception")
        return SimpleNamespace(synthetic=True)

    def inventory(
        _run_root: Path,
        **bounds: object,
    ) -> dict[str, object]:
        state.setdefault("inventory_calls", []).append(bounds)
        index = len(state["inventory_calls"]) - 1
        observation = state["inventories"][index]
        if isinstance(observation, BaseException):
            raise observation
        return observation

    def importer(
        _run_root: Path,
        **bounds: object,
    ) -> dict[str, object]:
        state.setdefault("importer_calls", []).append(bounds)
        if trigger == "importer-failed":
            raise RuntimeError("synthetic importer failure")
        return {"synthetic_observation": True}

    def external_tcb() -> list[dict[str, object]]:
        state["external_calls"] += 1
        if trigger == "external-tcb-changed" and state["external_calls"] == 2:
            return [{"role": "changed"}]
        return [{"role": "stable"}]

    def controls_post(_frozen: dict[str, object]) -> dict[str, object]:
        if trigger == "controls-changed":
            return {
                **controls,
                "worker": {
                    **controls["worker"],
                    "sha256": "b" * 64,
                },
            }
        return controls

    def network_state() -> dict[str, object]:
        state["network_calls"] += 1
        # Deliberately different. Dynamic /proc counters are observational
        # evidence and cannot establish activity attribution or nonuse.
        return {"synthetic_counter": state["network_calls"]}

    def launcher_state(
        run_root: Path,
        environment: dict[str, str],
        phase: str,
    ) -> dict[str, object]:
        state.setdefault("launcher_calls", []).append(
            {
                "environment": dict(environment),
                "phase": phase,
                "run_root": run_root,
            }
        )
        if phase == "post" and trigger == "launcher-post-failed":
            raise OSError("synthetic launcher post failure")
        return _synthetic_launcher_snapshot(
            run_root,
            post=phase == "post",
            changed=phase == "post" and trigger == "launcher-custody-changed",
        )

    def validate_receipt(receipt: dict[str, object]) -> None:
        state.setdefault("events", []).append("validate")
        state.setdefault("validated_receipts", []).append(receipt)
        state["lock_released_before_validation"] = state.get("lock_released") is True

    def census() -> list[dict[str, object]]:
        state.setdefault("events", []).append("census")
        state["census_calls"] = int(state.get("census_calls", 0)) + 1
        if (
            trigger
            in {
                "pre-census-failed",
                "pre-census-release-failed",
            }
            and state["census_calls"] == 1
        ):
            raise OSError("synthetic secret pre-census diagnostic")
        if trigger == "unexpected-pre" and state["census_calls"] == 1:
            return [{"pid": 987654, "start_ticks": 123}]
        return []

    def unexpected(rows: list[dict[str, object]]) -> list[dict[str, object]]:
        return list(rows) if trigger == "unexpected-pre" else []

    return RUNNER._Hooks(
        create_attempt=_create_attempt,
        platform_ok=lambda: True,
        load_contract=load_contract,
        acquire_lock=acquire,
        census=census,
        unexpected=unexpected,
        descendants=lambda _rows: {os.getpid()},
        monitor_factory=lambda: _Monitor(state),
        forbidden_environment=lambda: ([], []),
        network_state=network_state,
        source_and_gates=source_and_gates,
        g1l=lambda: ({"synthetic_g1l": True}, "c" * 64),
        host=lambda: (
            {**RUNNER.EXPECTED_HOST, "uid": 999}
            if trigger == "host-changed"
            else dict(RUNNER.EXPECTED_HOST)
        ),
        external_tcb=external_tcb,
        launcher_state=launcher_state,
        controls_post=controls_post,
        validate_receipt=validate_receipt,
        worker=worker,
        inventory_worker_tree=inventory,
        importer=importer,
    )


def _install_state_machine_fakes(
    monkeypatch: pytest.MonkeyPatch,
    state: dict[str, Any],
    *,
    outcome: str,
    trigger: str,
) -> None:
    capture = _capture(outcome)

    def capture_worker(*_args: object, **_kwargs: object) -> object:
        if trigger == "worker-receipt-invalid":
            raise RUNNER.D0R1CollectorError(
                "synthetic-invalid",
                "worker",
                "synthetic invalid worker receipt",
            )
        return capture

    monkeypatch.setattr(
        RUNNER,
        "_capture_worker_receipt",
        capture_worker,
    )
    monkeypatch.setattr(
        RUNNER,
        "_raw_worker_receipt",
        lambda _root: capture.raw_evidence,
    )
    monkeypatch.setattr(
        RUNNER,
        "_bind_worker_tree",
        lambda _capture_value, tree: tree,
    )
    monkeypatch.setattr(
        RUNNER,
        "_validate_importer_record",
        lambda record, **_kwargs: record,
    )

    def importer_evidence(
        record: dict[str, object],
        **_kwargs: object,
    ) -> dict[str, object]:
        if trigger == "importer-record-write-failed":
            raise RUNNER.D0R1CollectorError(
                "synthetic-write-failed",
                "importer",
                "synthetic importer write failure",
            )
        payload = RUNNER._canonical(record) + b"\n"
        return {
            "mode_octal": "0600",
            "path": RUNNER.OBSERVATION_NAME,
            "payload_b64": __import__("base64").b64encode(payload).decode("ascii"),
            "record": record,
            "sha256": RUNNER._sha(payload),
            "size_bytes": len(payload),
        }

    monkeypatch.setattr(
        RUNNER,
        "_importer_evidence",
        importer_evidence,
    )


def _run_case(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    outcome: str = RUNNER.WORKER_SUCCESS_OUTCOME,
    trigger: str = "complete",
    events: list[str] | None = None,
) -> tuple[object, dict[str, object], dict[str, Any]]:
    state: dict[str, Any] = {
        "events": [] if events is None else events,
    }
    _install_state_machine_fakes(
        monkeypatch,
        state,
        outcome=outcome,
        trigger=trigger,
    )
    result = RUNNER.run_d0r1_compiler_observation(
        run_name=RUNNER.EXPECTED_RUN_NAME,
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        qualification_tag=RUNNER.EXPECTED_QUALIFICATION_TAG,
        source_gate_receipt=tmp_path / "source.receipt.json",
        source_gate_outer_result=tmp_path / "source.outer.json",
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(state, outcome=outcome, trigger=trigger),
    )
    receipt = json.loads(result.receipt_path.read_text(encoding="ascii"))
    return result, receipt, state


@pytest.mark.parametrize(
    (
        "trigger",
        "outcome",
        "expected_stage",
        "expected_status",
        "worker_calls",
        "importer_calls",
        "inventory_calls",
    ),
    (
        (
            "complete",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "complete-success",
            RUNNER.PASS_STATUS,
            1,
            1,
            3,
        ),
        (
            "complete",
            RUNNER.WORKER_FAILURE_OUTCOME,
            "complete-compiler-failure",
            RUNNER.RETAINED_FAILURE_STATUS,
            1,
            1,
            3,
        ),
        (
            "preflight-failed",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "not-started",
            RUNNER.COLLECTION_FAILURE_STATUS,
            0,
            0,
            0,
        ),
        (
            "worker-exception",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "worker-exception",
            RUNNER.COLLECTION_FAILURE_STATUS,
            1,
            0,
            0,
        ),
        (
            "worker-receipt-invalid",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "worker-receipt-invalid",
            RUNNER.COLLECTION_FAILURE_STATUS,
            1,
            0,
            0,
        ),
        (
            "pre-import-tree-race",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "pre-import-tree-race",
            RUNNER.COLLECTION_FAILURE_STATUS,
            1,
            0,
            2,
        ),
        (
            "pre-import-tree-observation-failed-one",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "pre-import-tree-observation-failed",
            RUNNER.COLLECTION_FAILURE_STATUS,
            1,
            0,
            2,
        ),
        (
            "pre-import-tree-observation-failed-both",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "pre-import-tree-observation-failed",
            RUNNER.COLLECTION_FAILURE_STATUS,
            1,
            0,
            2,
        ),
        (
            "importer-failed",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "importer-failed",
            RUNNER.COLLECTION_FAILURE_STATUS,
            1,
            1,
            2,
        ),
        (
            "importer-record-write-failed",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "importer-record-write-failed",
            RUNNER.COLLECTION_FAILURE_STATUS,
            1,
            1,
            2,
        ),
        (
            "post-import-tree-race",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "post-import-tree-race",
            RUNNER.COLLECTION_FAILURE_STATUS,
            1,
            1,
            3,
        ),
        (
            "post-import-tree-observation-failed",
            RUNNER.WORKER_SUCCESS_OUTCOME,
            "post-import-tree-observation-failed",
            RUNNER.COLLECTION_FAILURE_STATUS,
            1,
            1,
            3,
        ),
    ),
)
def test_stage_machine_is_one_shot_and_retains_exact_partial_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    trigger: str,
    outcome: str,
    expected_stage: str,
    expected_status: str,
    worker_calls: int,
    importer_calls: int,
    inventory_calls: int,
) -> None:
    result, receipt, state = _run_case(
        tmp_path,
        monkeypatch,
        outcome=outcome,
        trigger=trigger,
    )
    worker = receipt["worker_evidence"]
    assert worker["stage"] == expected_stage
    assert receipt["outcome"]["status"] == expected_status
    assert len(state.get("worker_calls", [])) == worker_calls
    assert len(state.get("importer_calls", [])) == importer_calls
    assert len(state.get("inventory_calls", [])) == inventory_calls
    assert state["lock_path"] == RUNNER.SHARED_LOCK_PATH
    assert state["lock_released"] is True
    assert state["lock_release_calls"] == 1
    assert state["lock_released_before_validation"] is True
    assert receipt["exclusivity"]["lock"] == {
        **_synthetic_lock_record(RUNNER.SHARED_LOCK_PATH),
        "release_attempted": True,
        "release_completed": True,
        "release_error_type": None,
        "release_result": "released",
    }
    assert result.receipt_path.with_name(RUNNER.SIDECAR_NAME).is_file()
    assert result.run_root.joinpath(RUNNER.CLAIM_NAME).is_file()
    assert receipt["outcome"]["reason_codes"] == [
        item["code"] for item in receipt["errors"]
    ]
    if expected_stage in {
        "worker-exception",
        "worker-receipt-invalid",
        "pre-import-tree-observation-failed",
        "pre-import-tree-race",
        "importer-failed",
        "importer-record-write-failed",
        "post-import-tree-observation-failed",
        "post-import-tree-race",
    }:
        assert receipt["errors"] == [
            {
                "code": expected_stage,
                "message": receipt["errors"][0]["message"],
                "stage": expected_stage,
            }
        ]
    if expected_stage == "pre-import-tree-race":
        assert worker["tree"] is None
        assert [row["phase"] for row in worker["tree_observations"]] == [
            "pre-import-1",
            "pre-import-2",
        ]
        assert all(row["tree"] is not None for row in worker["tree_observations"])
    if expected_stage == "pre-import-tree-observation-failed":
        assert worker["tree"] is None
        assert [row["phase"] for row in worker["tree_observations"]] == [
            "pre-import-1",
            "pre-import-2",
        ]
        assert any(row["tree"] is None for row in worker["tree_observations"])
        assert receipt["errors"] == [
            {
                "code": "pre-import-tree-observation-failed",
                "message": (
                    "one or more pre-import worker inventories failed: RuntimeError"
                ),
                "stage": "pre-import-tree-observation-failed",
            }
        ]
        assert "secret" not in json.dumps(receipt)
    if expected_stage == "post-import-tree-race":
        assert worker["importer"] is not None
        assert len(worker["tree_observations"]) == 3
        assert worker["tree_observations"][2]["tree"] is not None
    if expected_stage == "post-import-tree-observation-failed":
        assert worker["importer"] is not None
        assert len(worker["tree_observations"]) == 3
        assert worker["tree_observations"][2]["tree"] is None
        assert receipt["errors"] == [
            {
                "code": "post-import-tree-observation-failed",
                "message": "post-import worker inventory failed: RuntimeError",
                "stage": "post-import-tree-observation-failed",
            }
        ]
        assert "secret" not in json.dumps(receipt)
    if expected_status == RUNNER.PASS_STATUS:
        assert receipt["errors"] == []
        assert receipt["outcome"]["advances_to_f0"] is True
    else:
        assert receipt["outcome"]["advances_to_f0"] is False
    if trigger == "preflight-failed":
        assert receipt["launcher_custody"] is None
    else:
        custody = receipt["launcher_custody"]
        assert custody["custody_requirements_satisfied"] is True
        assert custody["pre"]["tmpdir"]["empty"] is True
        assert custody["post"]["tmpdir"]["empty"] is False
        assert custody["pre"] != custody["post"]


def test_exact_fifteen_key_environment_clears_inherited_extras_and_restores(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("D0R1_INHERITED_EXTRA", "must-not-leak")
    before = dict(os.environ)
    result, receipt, state = _run_case(tmp_path, monkeypatch)
    expected = RUNNER._expected_literal_environment(result.run_root)
    assert len(expected) == 15
    assert expected["TMPDIR"] == str(result.run_root / "tmp")
    assert "IMPORT_PATH" not in expected
    assert "CSL_IMPORT_PATH" not in expected
    assert state["worker_environment"] == expected
    assert "D0R1_INHERITED_EXTRA" not in state["worker_environment"]
    assert dict(os.environ) == before
    assert receipt["environment"] == {
        "literal": expected,
        "sha256": RUNNER._sha(RUNNER._canonical(expected)),
    }
    arguments = state["worker_calls"][0]
    assert arguments == {
        "workspace": result.run_root / RUNNER.WORKER_WORKSPACE_NAME,
        "run_name": RUNNER.WORKER_RUN_NAME,
        "cslc_path": RUNNER.FIXED_CSLC_PATH,
        "cslc_version_probe_path": RUNNER.FIXED_VERSION_PROBE_PATH,
        "cslc_version_probe_arguments": (RUNNER.FIXED_VERSION_PROBE_ARGUMENTS),
        "timeout_seconds": RUNNER.WORKER_TIMEOUT_SECONDS,
        "max_stream_bytes": RUNNER.WORKER_MAX_STREAM_BYTES,
        "max_tree_entries": RUNNER.WORKER_MAX_TREE_ENTRIES,
        "max_tree_bytes": RUNNER.WORKER_MAX_TREE_BYTES,
    }


def test_every_environment_mutation_missing_key_and_extra_rejects_prelaunch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_literal = RUNNER._literal_environment
    mutations: list[tuple[str, str | None]] = []
    for key in RUNNER._expected_literal_environment(tmp_path):
        mutations.append((key, "changed"))
        mutations.append((key, None))
    mutations.append(("D0R1_UNFROZEN_EXTRA", "extra"))
    for index, (key, value) in enumerate(mutations):
        state: dict[str, Any] = {}

        def bad_literal(
            run_root: Path,
            *,
            selected_key: str = key,
            selected_value: str | None = value,
        ) -> dict[str, str]:
            environment = RUNNER._expected_literal_environment(run_root)
            if selected_value is None:
                del environment[selected_key]
            else:
                environment[selected_key] = selected_value
            return environment

        monkeypatch.setattr(RUNNER, "_literal_environment", bad_literal)
        _install_state_machine_fakes(
            monkeypatch,
            state,
            outcome=RUNNER.WORKER_SUCCESS_OUTCOME,
            trigger="complete",
        )
        result = RUNNER.run_d0r1_compiler_observation(
            run_name=RUNNER.EXPECTED_RUN_NAME,
            source_tag=RUNNER.EXPECTED_SOURCE_TAG,
            qualification_tag=RUNNER.EXPECTED_QUALIFICATION_TAG,
            source_gate_receipt=tmp_path / "source.receipt.json",
            source_gate_outer_result=tmp_path / "source.outer.json",
            _evidence_root=tmp_path / f"evidence-{index}",
            _hooks=_hooks(state),
        )
        receipt = json.loads(result.receipt_path.read_text(encoding="ascii"))
        assert state.get("worker_calls", []) == []
        assert receipt["worker_evidence"]["stage"] == "not-started"
        assert receipt["outcome"]["reason_codes"] == ["literal-environment-mismatch"]
    monkeypatch.setattr(RUNNER, "_literal_environment", original_literal)


def test_environment_mutation_inside_worker_scope_fails_and_restores(
    tmp_path: Path,
) -> None:
    environment = RUNNER._expected_literal_environment(tmp_path)
    before = dict(os.environ)
    with (
        pytest.raises(
            RUNNER.D0R1CollectorError,
            match="mutated",
        ),
        RUNNER._temporary_environment(environment),
    ):
        assert dict(os.environ) == environment
        os.environ["UNFROZEN"] = "value"
    assert dict(os.environ) == before


def test_wrong_host_identity_rejects_before_environment_and_worker(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _result, receipt, state = _run_case(
        tmp_path,
        monkeypatch,
        trigger="host-changed",
    )
    assert state.get("worker_calls", []) == []
    assert state.get("launcher_calls", []) == []
    assert receipt["worker_evidence"]["stage"] == "not-started"
    assert receipt["outcome"]["reason_codes"] == ["host-identity-mismatch"]
    assert receipt["errors"] == [
        {
            "code": "host-identity-mismatch",
            "message": "live host differs from the frozen D0R1 host",
            "stage": "host",
        }
    ]


def test_tmpdir_content_and_timestamp_changes_are_observational() -> None:
    pre = _synthetic_launcher_snapshot(Path("/campaign"), post=False)
    post = _synthetic_launcher_snapshot(Path("/campaign"), post=True)
    assert pre != post
    assert pre["tmpdir"]["empty"] is True
    assert post["tmpdir"]["empty"] is False
    assert RUNNER._launcher_custody_requirements_satisfied(pre, post)
    changed = _synthetic_launcher_snapshot(
        Path("/campaign"),
        post=True,
        changed=True,
    )
    assert not RUNNER._launcher_custody_requirements_satisfied(pre, changed)


@pytest.mark.parametrize(
    ("trigger", "reason"),
    (
        ("launcher-custody-changed", "launcher-custody-changed"),
        ("launcher-post-failed", "launcher-custody-post-read-failed"),
    ),
)
def test_launcher_custody_failure_is_nonadvancing_collection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    trigger: str,
    reason: str,
) -> None:
    _result, receipt, state = _run_case(
        tmp_path,
        monkeypatch,
        trigger=trigger,
    )
    assert len(state["worker_calls"]) == 1
    assert receipt["worker_evidence"]["stage"] == "complete-success"
    assert receipt["outcome"]["status"] == RUNNER.COLLECTION_FAILURE_STATUS
    assert receipt["outcome"]["reason_codes"] == [reason]
    assert receipt["outcome"]["advances_to_f0"] is False


def test_lock_release_failure_is_bound_before_receipt_and_hides_diagnostic(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _result, receipt, state = _run_case(
        tmp_path,
        monkeypatch,
        trigger="lock-release-failed",
    )
    lock = receipt["exclusivity"]["lock"]
    assert state["lock_release_calls"] == 1
    assert state["lock_released_before_validation"] is True
    assert lock["release_attempted"] is True
    assert lock["release_completed"] is False
    assert lock["release_error_type"] == "OSError"
    assert lock["release_result"] == "failed"
    assert receipt["outcome"]["reason_codes"] == ["exclusive-lock-release-failed"]
    assert receipt["errors"] == [
        {
            "code": "exclusive-lock-release-failed",
            "message": "shared observation-window lock release failed",
            "stage": "lock-release",
        }
    ]
    assert "secret" not in json.dumps(receipt)


@pytest.mark.parametrize(
    ("trigger", "expected_reason", "expected_release"),
    (
        ("pre-census-failed", "pre-census-failed", "released"),
        ("unexpected-pre", "concurrent-process-detected", "released"),
        (
            "pre-census-release-failed",
            "exclusive-lock-release-failed",
            "failed",
        ),
    ),
)
def test_every_post_acquisition_early_failure_releases_before_receipt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    trigger: str,
    expected_reason: str,
    expected_release: str,
) -> None:
    events: list[str] = []
    original_persist = RUNNER._persist_receipt

    def persist(
        run_root: Path,
        receipt: dict[str, object],
    ) -> object:
        events.append("persist")
        assert receipt["exclusivity"]["lock"]["release_attempted"] is True
        return original_persist(run_root, receipt)

    monkeypatch.setattr(RUNNER, "_persist_receipt", persist)
    _result, receipt, state = _run_case(
        tmp_path,
        monkeypatch,
        trigger=trigger,
        events=events,
    )

    assert events.index("lock-release") < events.index("validate")
    assert events.index("validate") < events.index("persist")
    assert state["lock_release_calls"] == 1
    assert state["lock_released_before_validation"] is True
    assert len(state.get("worker_calls", [])) == 0
    assert receipt["outcome"]["reason_codes"] == [expected_reason]
    assert receipt["exclusivity"]["lock"]["release_result"] == expected_release
    assert receipt["exclusivity"]["monitor"] is None
    assert receipt["exclusivity"]["post_census"] == []
    if trigger == "unexpected-pre":
        assert receipt["exclusivity"]["pre_census"] == [
            {"pid": 987654, "start_ticks": 123}
        ]
        assert receipt["exclusivity"]["unexpected_pre"] == [
            {"pid": 987654, "start_ticks": 123}
        ]
    else:
        assert receipt["exclusivity"]["pre_census"] == []
        assert receipt["exclusivity"]["unexpected_pre"] == []
    if trigger == "pre-census-failed":
        assert receipt["errors"] == [
            {
                "code": "pre-census-failed",
                "message": "preflight process census failed: OSError",
                "stage": "exclusivity",
            }
        ]
    if trigger == "pre-census-release-failed":
        assert receipt["errors"] == [
            {
                "code": "exclusive-lock-release-failed",
                "message": "shared observation-window lock release failed",
                "stage": "lock-release",
            }
        ]
    assert "secret" not in json.dumps(receipt)


def test_dynamic_network_snapshots_are_retained_without_a_nonuse_claim(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result, receipt, state = _run_case(tmp_path, monkeypatch)
    assert result.status == RUNNER.PASS_STATUS
    network = receipt["network"]
    assert network == {
        "endpoint_environment_aliases": [],
        "endpoint_environment_variables": [],
        "network_activity_attribution": "not-established",
        "network_isolation_enforced": False,
        "network_nonuse_claim": False,
        "post": {"synthetic_counter": 2},
        "pre": {"synthetic_counter": 1},
    }
    assert network["pre"] != network["post"]
    assert state["network_calls"] == 2


@pytest.mark.parametrize(
    ("trigger", "reason"),
    (
        ("external-tcb-changed", "external-tcb-changed"),
        ("controls-changed", "control-tcb-changed"),
    ),
)
def test_complete_worker_plus_postflight_drift_becomes_collection_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    trigger: str,
    reason: str,
) -> None:
    _result, receipt, _state = _run_case(
        tmp_path,
        monkeypatch,
        trigger=trigger,
    )
    assert receipt["worker_evidence"]["stage"] == "complete-success"
    assert receipt["outcome"]["status"] == (RUNNER.COLLECTION_FAILURE_STATUS)
    assert receipt["outcome"]["reason_codes"] == [reason]
    assert receipt["outcome"]["advances_to_f0"] is False


def test_raw_worker_salvage_distinguishes_malformed_safe_bytes(
    tmp_path: Path,
) -> None:
    worker_root = tmp_path / "worker"
    worker_root.mkdir()
    path = worker_root / RUNNER.RAW_WORKER_RECEIPT_NAME
    RUNNER._write_exclusive(path, b"{malformed\n")
    evidence = RUNNER._raw_worker_receipt(worker_root)
    assert evidence is not None
    assert evidence["canonical"] is False
    assert evidence["record"] is None
    assert evidence["path"] == RUNNER.RAW_WORKER_RECEIPT_NAME
    assert evidence["sha256"] == RUNNER._sha(b"{malformed\n")


def test_importer_record_is_canonical_o_excl_and_cannot_be_selected_twice(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    capture = _capture(RUNNER.WORKER_SUCCESS_OUTCOME)
    tree = {"synthetic_tree": True}
    monkeypatch.setattr(
        RUNNER,
        "_validate_importer_record",
        lambda record, **_kwargs: record,
    )
    record = {"synthetic_observation": True}
    evidence = RUNNER._importer_evidence(
        record,
        capture=capture,
        tree=tree,
        run_root=tmp_path,
    )
    path = tmp_path / RUNNER.OBSERVATION_NAME
    assert path.read_bytes() == RUNNER._canonical(record) + b"\n"
    assert evidence["sha256"] == RUNNER._sha(path.read_bytes())
    with pytest.raises(
        RUNNER.D0R1CollectorError,
        match="exclusive",
    ):
        RUNNER._importer_evidence(
            record,
            capture=capture,
            tree=tree,
            run_root=tmp_path,
        )


def test_cli_has_only_fixed_evidence_arguments_and_git_reads_are_allowlisted() -> None:
    parsed = RUNNER._parse_args(
        [
            "--run-name",
            RUNNER.EXPECTED_RUN_NAME,
            "--source-tag",
            RUNNER.EXPECTED_SOURCE_TAG,
            "--qualification-tag",
            RUNNER.EXPECTED_QUALIFICATION_TAG,
            "--source-gate-receipt",
            "/tmp/source.receipt.json",
            "--source-gate-outer-result",
            "/tmp/source.outer.json",
        ]
    )
    assert set(vars(parsed)) == {
        "qualification_tag",
        "run_name",
        "source_gate_outer_result",
        "source_gate_receipt",
        "source_tag",
    }
    with pytest.raises(SystemExit):
        RUNNER._parse_args(
            [
                "--run-name",
                RUNNER.EXPECTED_RUN_NAME,
                "--source-tag",
                RUNNER.EXPECTED_SOURCE_TAG,
                "--qualification-tag",
                RUNNER.EXPECTED_QUALIFICATION_TAG,
                "--source-gate-receipt",
                "/tmp/source.receipt.json",
                "--source-gate-outer-result",
                "/tmp/source.outer.json",
                "--command",
                "cslc --anything",
            ]
        )
    assert RUNNER._git_arguments_allowed(("cat-file", "tag", "a" * 40))
    assert RUNNER._git_arguments_allowed(("rev-parse", "a" * 40 + "^{tree}"))
    assert not RUNNER._git_arguments_allowed(("fetch", "origin"))


def test_unexpected_exception_receipt_message_never_embeds_raw_text() -> None:
    class SyntheticSecretError(RuntimeError):
        pass

    error = RUNNER._error_from_exception(
        SyntheticSecretError("absolute/path SECRET_TOKEN=value"),
    )
    assert error.code == "unexpected-collector-error"
    assert error.stage == "collector"
    assert error.message == (
        "unexpected collector exception type: SyntheticSecretError"
    )
    assert "SECRET" not in error.message
    SyntheticSecretError.__name__ = "X" * 129
    bounded = RUNNER._error_from_exception(SyntheticSecretError("hidden"))
    assert bounded.message == "unexpected collector exception type: Exception"
    interrupted = RUNNER._error_from_exception(RUNNER._CollectorSignal(15))
    assert interrupted.message == "collector was interrupted"


@pytest.mark.skipif(os.name != "posix", reason="POSIX directory custody")
def test_safe_directory_rejects_final_and_intermediate_symlinks_before_chmod(
    tmp_path: Path,
) -> None:
    victim = tmp_path / "victim"
    victim.mkdir(mode=0o755)
    victim.chmod(0o755)
    final_link = tmp_path / "final-link"
    final_link.symlink_to(victim, target_is_directory=True)
    with pytest.raises(RUNNER.D0R1CollectorError):
        RUNNER._safe_directory(final_link, create=True)
    assert victim.stat().st_mode & 0o777 == 0o755

    intermediate = tmp_path / "intermediate"
    intermediate.symlink_to(victim, target_is_directory=True)
    escaped_child = intermediate / "child"
    with pytest.raises(RUNNER.D0R1CollectorError):
        RUNNER._safe_directory(escaped_child, create=True)
    assert not (victim / "child").exists()

    with pytest.raises(
        RUNNER.D0R1CollectorError,
        match="canonical",
    ):
        RUNNER._safe_directory(victim / ".." / "escape", create=True)


@pytest.mark.skipif(os.name != "posix", reason="POSIX directory custody")
def test_safe_directory_never_normalizes_an_existing_wrong_mode(
    tmp_path: Path,
) -> None:
    existing = tmp_path / "existing"
    existing.mkdir(mode=0o755)
    existing.chmod(0o755)

    with pytest.raises(
        RUNNER.D0R1CollectorError,
        match="not mode 0700",
    ):
        RUNNER._safe_directory(existing, create=True)

    assert stat.S_IMODE(existing.stat().st_mode) == 0o755


@pytest.mark.skipif(os.name != "posix", reason="POSIX directory custody")
def test_bounded_tmpdir_pre_empty_and_post_inventory_is_observational(
    tmp_path: Path,
) -> None:
    run_root = tmp_path / "campaign"
    run_root.mkdir(mode=0o700)
    run_root.chmod(0o700)
    tmpdir = run_root / "tmp"
    tmpdir.mkdir(mode=0o700)
    tmpdir.chmod(0o700)
    pre = RUNNER._bounded_tmpdir_state(
        tmpdir,
        run_root=run_root,
        require_empty=True,
    )
    assert pre["empty"] is True
    assert pre["inventory"]["entry_count"] == 0
    artifact = tmpdir / "compiler-temp"
    artifact.write_bytes(b"abc")
    artifact.chmod(0o600)
    post = RUNNER._bounded_tmpdir_state(
        tmpdir,
        run_root=run_root,
        require_empty=False,
    )
    assert post["empty"] is False
    assert post["inventory"]["entry_count"] == 1
    assert post["inventory"]["total_bytes"] == 3
    with pytest.raises(
        RUNNER.D0R1CollectorError,
        match="not empty",
    ):
        RUNNER._bounded_tmpdir_state(
            tmpdir,
            run_root=run_root,
            require_empty=True,
        )


@pytest.mark.skipif(os.name != "posix", reason="POSIX SIF glob custody")
def test_sdk_sif_selection_is_exact_and_rejects_a_second_candidate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir(mode=0o775)
    sdk.chmod(0o775)
    frozen = sdk / "frozen.sif"
    frozen.write_bytes(b"sif")
    monkeypatch.setattr(RUNNER, "FIXED_CSLC_PATH", sdk / "cslc")
    monkeypatch.setattr(RUNNER, "FIXED_SIF_PATH", frozen)
    with pytest.raises(
        RUNNER.D0R1CollectorError,
        match="mode or owner differs",
    ):
        RUNNER._sdk_sif_selection_state()
    sdk.chmod(0o755)
    selection = RUNNER._sdk_sif_selection_state()
    assert selection["glob_pattern"] == str(sdk / "*.sif")
    assert selection["matches"] == [str(frozen)]
    assert selection["selected_path"] == str(frozen)
    (sdk / "aaa.sif").write_bytes(b"shadow")
    with pytest.raises(
        RUNNER.D0R1CollectorError,
        match="sole SIF",
    ):
        RUNNER._sdk_sif_selection_state()


@pytest.mark.skipif(os.name != "posix", reason="POSIX flock custody")
@pytest.mark.parametrize("fault", ("fchmod", "flock", "lstat"))
def test_lock_acquisition_faults_close_every_descriptor(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
) -> None:
    import fcntl

    lock_path = tmp_path / fault / "compiler-simulator.lock"
    lock_path.parent.mkdir(mode=0o700)
    lock_path.parent.chmod(0o700)
    monkeypatch.setattr(RUNNER, "SHARED_LOCK_PATH", lock_path)

    def descriptor_count():
        return len(os.listdir("/proc/self/fd"))

    before = descriptor_count()
    if fault == "fchmod":
        original_fchmod = RUNNER.os.fchmod

        def fail_file_fchmod(descriptor: int, mode: int) -> None:
            if stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise OSError("synthetic fchmod failure")
            original_fchmod(descriptor, mode)

        monkeypatch.setattr(RUNNER.os, "fchmod", fail_file_fchmod)
    elif fault == "flock":
        original_flock = fcntl.flock

        def fail_exclusive_flock(descriptor: int, operation: int) -> None:
            if operation & fcntl.LOCK_EX:
                raise OSError("synthetic flock failure")
            original_flock(descriptor, operation)

        monkeypatch.setattr(fcntl, "flock", fail_exclusive_flock)
    else:
        original_lstat = Path.lstat

        def fail_lock_lstat(path: Path) -> os.stat_result:
            if path == lock_path:
                raise OSError("synthetic lstat failure")
            return original_lstat(path)

        monkeypatch.setattr(Path, "lstat", fail_lock_lstat)
    with pytest.raises(RUNNER.D0R1CollectorError):
        RUNNER._acquire_lock(lock_path)
    assert descriptor_count() == before


@pytest.mark.skipif(os.name != "posix", reason="POSIX flock custody")
def test_lock_release_is_stateful_and_closes_after_unlock_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import fcntl

    lock_path = tmp_path / "compiler-simulator.lock"
    monkeypatch.setattr(RUNNER, "SHARED_LOCK_PATH", lock_path)
    held = RUNNER._acquire_lock(lock_path)
    original_flock = fcntl.flock

    def fail_unlock(descriptor: int, operation: int) -> None:
        if operation & fcntl.LOCK_UN:
            raise OSError("synthetic unlock failure")
        original_flock(descriptor, operation)

    monkeypatch.setattr(fcntl, "flock", fail_unlock)
    with pytest.raises(OSError):
        held.release()
    held.release()
    with pytest.raises(OSError):
        os.fstat(held.descriptor)


def test_g1l_live_verification_hash_includes_canonical_final_lf() -> None:
    contract = RUNNER._contract_module()
    payload = RUNNER._canonical(contract.G1L_LIVE_VERIFICATION_RESULT)
    assert RUNNER._sha(payload + b"\n") == RUNNER.G1L_LIVE_VERIFICATION_SHA256
    assert RUNNER._sha(payload) != RUNNER.G1L_LIVE_VERIFICATION_SHA256
    assert RUNNER.G1L_LIVE_VERIFICATION_SHA256.startswith("e54f632b")


def test_g1l_external_tcb_whole_object_digest_is_frozen() -> None:
    assert RUNNER.G1L_EXTERNAL_TCB_SHA256 == (
        "512fcae9e125e39713d09d633477b26a6cc539f04cdeda90c9dd1efb7bf58f2b"
    )


def test_g1l_live_check_uses_exact_artifact_verifier_entrypoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = dict(RUNNER._contract_module().G1L_LIVE_VERIFICATION_RESULT)
    historical_external = {"synthetic": True}
    historical_receipt = {"external_tcb": historical_external}
    calls: list[tuple[Path, Path, bool]] = []

    class Verifier:
        @staticmethod
        def verify_receipt_artifacts(
            receipt_path: Path,
            sidecar_path: Path,
            *,
            same_host: bool,
        ) -> dict[str, object]:
            calls.append((receipt_path, sidecar_path, same_host))
            return result

    def read_file(path: Path, **_bounds: object) -> tuple[bytes, dict[str, object]]:
        if path == RUNNER.G1L_RECEIPT_PATH:
            return b"synthetic-receipt\n", {}
        if path == RUNNER.G1L_SIDECAR_PATH:
            return (
                (f"{RUNNER.G1L_RECEIPT_SHA256}  exp016-g1l-receipt.json\n").encode(
                    "ascii"
                ),
                {},
            )
        assert path == RUNNER.G1L_CLAIM_PATH
        return b"waferqeq-exp016-g1l-attempt-v1 run-001\n", {}

    monkeypatch.setattr(RUNNER, "_load_g1l_verifier", Verifier)
    monkeypatch.setattr(RUNNER, "_read_file", read_file)
    monkeypatch.setattr(
        RUNNER,
        "_strict_json",
        lambda _payload, _context: historical_receipt,
    )
    monkeypatch.setattr(
        RUNNER,
        "G1L_EXTERNAL_TCB_SHA256",
        RUNNER._sha(RUNNER._canonical(historical_external)),
    )
    monkeypatch.setattr(
        RUNNER,
        "G1L_LIVE_VERIFICATION_SHA256",
        RUNNER._sha(RUNNER._canonical(result) + b"\n"),
    )
    evidence, external_digest = RUNNER._g1l_evidence()
    assert calls == [(RUNNER.G1L_RECEIPT_PATH, RUNNER.G1L_SIDECAR_PATH, True)]
    assert evidence["live_verification_result"] == result
    assert external_digest == RUNNER._sha(RUNNER._canonical(historical_external))


def test_external_tcb_closes_exact_singularity_alias_role() -> None:
    records = RUNNER._expected_external_tcb()
    assert [record["role"] for record in records] == [
        "apptainer",
        "cs_python",
        "cslc",
        "host_bash",
        "host_dirname",
        "host_env",
        "host_realpath",
        "host_tr",
        "in_sif_cslc_driver",
        "in_sif_python",
        "sdk_debug_shell",
        "sdk_sif",
        "singularity_alias",
        "version_probe",
        "version_probe_interpreter",
    ]
    alias = next(record for record in records if record["role"] == "singularity_alias")
    assert alias == {
        "link_text": "apptainer",
        "mode_octal": "0755",
        "path": "/usr/bin/singularity",
        "resolved_path": "/usr/bin/apptainer",
        "role": "singularity_alias",
        "sha256": RUNNER.APPTAINER_SHA256,
        "size_bytes": RUNNER.APPTAINER_SIZE_BYTES,
    }
    expected_host_rows = {
        "host_bash": (
            RUNNER.FIXED_HOST_BASH_PATH,
            RUNNER.HOST_BASH_SHA256,
            RUNNER.HOST_BASH_SIZE_BYTES,
        ),
        "host_dirname": (
            RUNNER.FIXED_HOST_DIRNAME_PATH,
            RUNNER.HOST_DIRNAME_SHA256,
            RUNNER.HOST_DIRNAME_SIZE_BYTES,
        ),
        "host_env": (
            RUNNER.FIXED_HOST_ENV_PATH,
            RUNNER.HOST_ENV_SHA256,
            RUNNER.HOST_ENV_SIZE_BYTES,
        ),
        "host_realpath": (
            RUNNER.FIXED_HOST_REALPATH_PATH,
            RUNNER.HOST_REALPATH_SHA256,
            RUNNER.HOST_REALPATH_SIZE_BYTES,
        ),
        "host_tr": (
            RUNNER.FIXED_HOST_TR_PATH,
            RUNNER.HOST_TR_SHA256,
            RUNNER.HOST_TR_SIZE_BYTES,
        ),
    }
    by_role = {str(record["role"]): record for record in records}
    for role, (path, digest, size) in expected_host_rows.items():
        assert by_role[role] == {
            "mode_octal": "0755",
            "path": str(path),
            "resolved_path": str(path),
            "role": role,
            "sha256": digest,
            "size_bytes": size,
        }


@pytest.mark.parametrize(
    "shadow_name",
    ("bash", "dirname", "realpath", "singularity", "tr"),
)
def test_external_tcb_rejects_every_earlier_sdk_path_shadow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    shadow_name: str,
) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    (sdk / shadow_name).write_bytes(b"shadow")
    monkeypatch.setattr(RUNNER, "FIXED_CSLC_PATH", sdk / "cslc")
    monkeypatch.setattr(RUNNER, "_expected_external_tcb", list)

    class Runtime:
        pass

    with pytest.raises(
        RUNNER.D0R1CollectorError,
        match="shadows",
    ):
        RUNNER._external_tcb(Runtime())


def test_external_tcb_validates_alias_and_rejects_earlier_path_shadow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    binary_directory = tmp_path / "bin"
    binary_directory.mkdir()
    target = binary_directory / "apptainer"
    target.write_bytes(b"synthetic apptainer")
    alias = binary_directory / "singularity"
    try:
        alias.symlink_to("apptainer")
    except OSError:
        pytest.skip("local platform cannot create a test symlink")
    record = {
        "link_text": "apptainer",
        "mode_octal": "0644",
        "path": str(alias),
        "resolved_path": str(target.resolve(strict=True)),
        "role": "singularity_alias",
        "sha256": RUNNER._sha(target.read_bytes()),
        "size_bytes": target.stat().st_size,
    }
    monkeypatch.setattr(RUNNER, "FIXED_CSLC_PATH", sdk / "cslc")
    monkeypatch.setattr(
        RUNNER,
        "_expected_external_tcb",
        lambda: [record],
    )

    class Runtime:
        @staticmethod
        def _hash_file_identity(
            _path: Path,
            **_bounds: object,
        ) -> dict[str, object]:
            return {"resolved_path": record["resolved_path"]}

    assert RUNNER._external_tcb(Runtime()) == [record]
    (sdk / "singularity").write_bytes(b"shadow")
    with pytest.raises(
        RUNNER.D0R1CollectorError,
        match="shadows",
    ):
        RUNNER._external_tcb(Runtime())


@pytest.mark.skipif(os.name != "posix", reason="literal POSIX paths are required")
def test_runner_and_frozen_contract_host_environment_and_tcb_are_identical() -> None:
    contract = RUNNER._contract_module()
    run_root = RUNNER.DEFAULT_EVIDENCE_ROOT / RUNNER.EXPECTED_RUN_NAME

    assert RUNNER.EXPECTED_HOST == contract.EXPECTED_HOST
    assert (
        RUNNER._expected_literal_environment(run_root)
        == contract.expected_environment()
    )
    assert RUNNER._expected_external_tcb() == contract.expected_external_tcb()
