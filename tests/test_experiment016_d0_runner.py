from __future__ import annotations

import json
import os
import sys
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "tools/run_exp016_d0_compiler_observation.py"
LOADER = SourceFileLoader("waferqeq_exp016_d0_runner_tests", str(RUNNER_PATH))
SPEC = spec_from_loader(LOADER.name, LOADER)
assert SPEC is not None
RUNNER = module_from_spec(SPEC)
sys.modules[LOADER.name] = RUNNER
LOADER.exec_module(RUNNER)


def _write(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    raw = RUNNER._canonical(value) + b"\n"
    RUNNER._write_exclusive(path, raw)


def _stream(payload: bytes = b"") -> dict[str, object]:
    return {
        "captured_base64": __import__("base64").b64encode(payload).decode("ascii"),
        "captured_bytes": len(payload),
        "sha256": RUNNER._sha(payload),
        "total_bytes": len(payload),
        "truncated": False,
    }


def _process(
    stdout: bytes = b"",
    *,
    stderr: bytes = b"",
    exit_status: int = 0,
) -> dict[str, object]:
    started = RUNNER._utc_now()
    ended = RUNNER._utc_now()
    return {
        "capture_complete": True,
        "duration_ns": 1,
        "ended_utc": ended,
        "exit_status": exit_status,
        "group_termination_attempted": False,
        "group_termination_result": "not-needed",
        "output_limit_exceeded": False,
        "started_utc": started,
        "stderr": _stream(stderr),
        "stdout": _stream(stdout),
        "timed_out": False,
    }


def _source_records() -> list[dict[str, object]]:
    payloads = {
        "experiments/016_generic_csl_backend/layout.csl": b"synthetic layout\n",
        "experiments/016_generic_csl_backend/pe.csl": b"synthetic pe\n",
    }
    return [
        {
            "path": path,
            "sha256": RUNNER._sha(payloads[path]),
            "size_bytes": len(payloads[path]),
        }
        for path in sorted(payloads)
    ]


def _package_payloads() -> dict[str, bytes]:
    payloads = {
        "compile-request.json": RUNNER._canonical(
            {
                "argv": RUNNER.WORKER_COMPILE_ARGV,
                "execution_authorized": False,
                "working_directory": ".",
            }
        )
        + b"\n",
        "layout.csl": b"synthetic package layout\n",
        "line-image.json": RUNNER._canonical(
            {
                "device_program_sha256": "5" * 64,
                "image_sha256": "6" * 64,
            }
        )
        + b"\n",
        "pe.csl": b"synthetic package pe\n",
    }
    manifest = {
        "device_program_sha256": "5" * 64,
        "files": [
            {"path": path, "sha256": RUNNER._sha(payloads[path])}
            for path in sorted(payloads)
        ],
        "image_sha256": "6" * 64,
        "launch_enabled": False,
        "schema": "synthetic-source-package-v1",
    }
    payloads["manifest.json"] = RUNNER._canonical(manifest) + b"\n"
    return payloads


def _package_records() -> list[dict[str, object]]:
    payloads = _package_payloads()
    return [
        {
            "path": path,
            "sha256": RUNNER._sha(payloads[path]),
            "size_bytes": len(payloads[path]),
        }
        for path in sorted(payloads)
    ]


def _tree(run_root: Path) -> dict[str, object]:
    directories = [
        {"mode_octal": "0700", "path": path.relative_to(run_root).as_posix()}
        for path in sorted(
            (item for item in run_root.rglob("*") if item.is_dir()),
            key=lambda item: item.relative_to(run_root).as_posix(),
        )
    ]
    files = []
    for path in sorted(
        (item for item in run_root.rglob("*") if item.is_file()),
        key=lambda item: item.relative_to(run_root).as_posix(),
    ):
        payload = path.read_bytes()
        files.append(
            {
                "mode_octal": "0600",
                "path": path.relative_to(run_root).as_posix(),
                "sha256": RUNNER._sha(payload),
                "size_bytes": len(payload),
            }
        )
    file_identity = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in files
    ]
    complete_identity = {
        "directories": directories,
        "files": files,
        "root_mode_octal": "0700",
    }
    return {
        "complete_tree_sha256": RUNNER._sha(RUNNER._canonical(complete_identity)),
        "directories": directories,
        "entry_count": len(directories) + len(files),
        "file_tree_sha256": RUNNER._sha(RUNNER._canonical(file_identity)),
        "files": files,
        "root_mode_octal": "0700",
        "total_bytes": sum(int(item["size_bytes"]) for item in files),
    }


def _identity(digest: str, size_bytes: int, *, inode: int) -> dict[str, object]:
    return {
        "available": True,
        "device": 1,
        "error": None,
        "inode": inode,
        "mtime_ns": 1,
        "sha256": digest,
        "size_bytes": size_bytes,
    }


def _worker_receipt(
    worker_control: dict[str, object],
    *,
    failed: bool,
) -> dict[str, object]:
    outcome = RUNNER.WORKER_FAILURE_OUTCOME if failed else RUNNER.WORKER_SUCCESS_OUTCOME
    launcher_identity = _identity(
        RUNNER.CSLC_SHA256,
        RUNNER.CSLC_SIZE_BYTES,
        inode=11,
    )
    probe_identity = _identity(
        RUNNER.VERSION_PROBE_SHA256,
        RUNNER.VERSION_PROBE_SIZE_BYTES,
        inode=12,
    )
    version_process = _process(RUNNER.EXPECTED_VERSION_PROBE_STDOUT)
    compile_process = _process(
        stderr=(b"synthetic compiler diagnostic\n" if failed else b""),
        exit_status=(1 if failed else 0),
    )
    source_records = _source_records()
    package_records = _package_records()
    source_closure = RUNNER._sha(RUNNER._canonical(source_records))
    package_tree = RUNNER._sha(RUNNER._canonical(package_records))
    manifest_record = next(
        item for item in package_records if item["path"] == "manifest.json"
    )
    return {
        "compiled_output": {
            "exists": True,
            "files": [],
            "integrity_error": None,
            "relative_root": "source-package/out",
            "total_bytes": 0,
            "tree_sha256": RUNNER._sha(RUNNER._canonical([])),
            "valid": True,
        },
        "compiler": {
            "compile_launcher": {
                "identity_after_compile": launcher_identity,
                "identity_after_probe": launcher_identity,
                "identity_before": launcher_identity,
                "requested_path": str(RUNNER.FIXED_CSLC_PATH),
                "resolved_path": str(RUNNER.FIXED_CSLC_PATH),
            },
            "version_probe": {
                "host_launcher_argv": RUNNER.WORKER_VERSION_PROBE_ARGV,
                "identity_after_compile": probe_identity,
                "identity_after_probe": probe_identity,
                "identity_before": probe_identity,
                "internal_target_path": RUNNER.CSLC_DRIVER_INTERNAL_PATH,
                "process": version_process,
                "requested_path": str(RUNNER.FIXED_VERSION_PROBE_PATH),
                "resolved_path": str(RUNNER.FIXED_VERSION_PROBE_PATH),
                "target_argv": [
                    RUNNER.CSLC_DRIVER_INTERNAL_PATH,
                    *RUNNER.FIXED_VERSION_PROBE_ARGUMENTS,
                ],
            },
        },
        "host": {"synthetic": True},
        "integrity": {
            "compiler_unchanged": True,
            "compiler_version_probe_unchanged": True,
            "package_integrity_error": None,
            "package_tree_sha256_after": package_tree,
            "source_closure_sha256_after": source_closure,
            "source_package_unchanged": True,
            "source_unchanged": True,
        },
        "invocation": {
            "argv": RUNNER.WORKER_COMPILE_ARGV,
            "limits": {
                "max_stream_bytes_per_stream": RUNNER.WORKER_MAX_STREAM_BYTES,
                "max_tree_bytes": RUNNER.WORKER_MAX_TREE_BYTES,
                "max_tree_entries": RUNNER.WORKER_MAX_TREE_ENTRIES,
                "timeout_seconds": RUNNER.WORKER_TIMEOUT_SECONDS,
            },
            "process": compile_process,
            "shell": False,
            "working_directory": "source-package",
        },
        "outcome": outcome,
        "receipt_schema": RUNNER.WORKER_RECEIPT_SCHEMA,
        "receipt_version": RUNNER.WORKER_RECEIPT_VERSION,
        "source": {
            "closure_sha256": source_closure,
            "device_program_sha256": "5" * 64,
            "files": source_records,
            "image_sha256": "6" * 64,
            "package_bytes": sum(int(item["size_bytes"]) for item in package_records),
            "package_manifest_sha256": manifest_record["sha256"],
            "package_tree_sha256": package_tree,
        },
        "trust": RUNNER.WORKER_TRUST,
        "wrapper": {
            name: worker_control[name] for name in ("path", "sha256", "size_bytes")
        },
    }


class _Monitor:
    def __init__(self, state: dict[str, object]) -> None:
        self.state = state

    def start(self) -> None:
        self.state["monitor_started"] = int(self.state.get("monitor_started", 0)) + 1

    def stop(self) -> dict[str, object]:
        self.state["monitor_stopped"] = int(self.state.get("monitor_stopped", 0)) + 1
        return {
            "ended_utc": RUNNER._utc_now(),
            "interval_milliseconds": 50,
            "read_errors": [],
            "sample_count": 2,
            "started_utc": RUNNER._utc_now(),
            "thread_terminated": True,
            "unexpected": [],
            "unexpected_overflow": False,
        }


def _test_attempt(evidence_root: Path, run_name: str) -> tuple[Path, dict[str, object]]:
    evidence_root.mkdir(parents=True, exist_ok=True)
    run_root = evidence_root / run_name
    try:
        run_root.mkdir()
    except FileExistsError as error:
        raise RUNNER.D0CollectorError(
            "attempt-not-fresh", "attempt", "synthetic attempt already exists"
        ) from error
    claim_path = run_root / RUNNER.CLAIM_NAME
    raw = f"waferqeq-exp016-d0-attempt-v1 {run_name}\n".encode("ascii")
    RUNNER._write_exclusive(claim_path, raw)
    return run_root, {
        "mode_octal": "0600",
        "path": str(claim_path),
        "sha256": RUNNER._sha(raw),
        "size_bytes": len(raw),
    }


def _fake_source(tag: str, _frozen: dict[str, object]) -> dict[str, object]:
    assert tag == RUNNER.EXPECTED_SOURCE_TAG
    return {
        "clean": True,
        "contract_diff_allowlist": ["synthetic"],
        "contract_diff_matches": True,
        "detached_head": True,
        "exact_tags": RUNNER.EXPECTED_HEAD_TAGS,
        "head": "1" * 40,
        "manifest_entry_count": 1,
        "manifest_path": RUNNER.DEFAULT_D0_MANIFEST_PATH,
        "manifest_records_sha256": "2" * 64,
        "manifest_sha256": "3" * 64,
        "manifest_size_bytes": 1,
        "manifest_workspace_equal": True,
        "origin": RUNNER.EXPECTED_ORIGIN,
        "parent_v4_commit": RUNNER.PARENT_V4_COMMIT,
        "qualification_tag_object": "9" * 40,
        "parent_v4_is_ancestor": True,
        "parent_v4_tag": RUNNER.PARENT_V4_TAG,
        "parent_v4_tag_object": RUNNER.PARENT_V4_TAG_OBJECT,
        "parent_v4_tree": RUNNER.PARENT_V4_TREE,
        "repository_root": str(ROOT),
        "requested_source_tag": tag,
        "source_tag_object": "4" * 40,
        "source_tag_points_to_head": True,
        "source_qualification": {
            "causal_chain_complete": True,
            "controls": {
                role: {
                    "path": f"synthetic/{role}",
                    "sha256": str(index) * 64,
                    "size_bytes": index,
                }
                for index, role in enumerate(
                    (
                        "contract",
                        "pretag_workflow",
                        "protocol",
                        "source_manifest",
                        "workflow",
                    ),
                    start=1,
                )
            },
            "pretag": {
                "artifacts": [
                    {
                        "digest": "sha256:" + str(replica) * 64,
                        "id": replica,
                        "name": f"synthetic-pretag-{replica}",
                        "replica": replica,
                        "size_bytes": replica,
                    }
                    for replica in range(1, 4)
                ],
                "designated_replica": 1,
                "job_id": 4,
                "outer_result_sha256": "5" * 64,
                "receipt_sha256": "6" * 64,
                "run_attempt": 1,
                "run_id": 7,
                "status": "qualified",
            },
            "tagged": {
                "artifact": {
                    "digest": "sha256:" + "8" * 64,
                    "id": 9,
                    "name": "synthetic-tagged",
                    "size_bytes": 10,
                },
                "job_id": 11,
                "outer_result_sha256": "a" * 64,
                "receipt_sha256": "b" * 64,
                "run_attempt": 1,
                "run_id": 12,
                "source_tag_commit": "1" * 40,
                "source_tag_object": "4" * 40,
                "source_tag_tree": "5" * 40,
                "status": "qualified",
            },
        },
        "tree": "5" * 40,
    }


def _network() -> dict[str, object]:
    return {
        name: {
            "path": f"/{name}",
            "resolved_path": f"/{name}",
            "sha256": "0" * 64,
            "size_bytes": 0,
        }
        for name in ("ipv4_route", "ipv6_route", "net_dev", "resolv_conf")
    }


def _mutate_worker_fixture(
    receipt: dict[str, object],
    package_root: Path,
    mutation: str | None,
) -> None:
    if mutation is None:
        return
    source = receipt["source"]
    integrity = receipt["integrity"]
    assert isinstance(source, dict)
    assert isinstance(integrity, dict)

    def different_sha(value: object) -> str:
        assert isinstance(value, str)
        return ("0" if value[0] != "0" else "1") + value[1:]

    if mutation == "package-content":
        path = package_root / "pe.csl"
        payload = bytearray(path.read_bytes())
        payload[0] ^= 1
        path.write_bytes(payload)
    elif mutation == "package-tree-sha":
        changed = different_sha(source["package_tree_sha256"])
        source["package_tree_sha256"] = changed
        integrity["package_tree_sha256_after"] = changed
    elif mutation == "package-bytes":
        source["package_bytes"] = int(source["package_bytes"]) + 1
    elif mutation == "package-manifest-sha":
        source["package_manifest_sha256"] = different_sha(
            source["package_manifest_sha256"]
        )
    elif mutation == "source-files":
        files = source["files"]
        assert isinstance(files, list)
        first = files[0]
        assert isinstance(first, dict)
        first["sha256"] = different_sha(first["sha256"])
    elif mutation in {
        "source-files-duplicate",
        "source-files-unsafe",
        "source-files-unsorted",
    }:
        files = source["files"]
        assert isinstance(files, list)
        if mutation == "source-files-duplicate":
            first = files[0]
            assert isinstance(first, dict)
            files.append(dict(first))
        elif mutation == "source-files-unsafe":
            first = files[0]
            assert isinstance(first, dict)
            first["path"] = "../unsafe.csl"
        else:
            files.reverse()
        changed = RUNNER._sha(RUNNER._canonical(files))
        source["closure_sha256"] = changed
        integrity["source_closure_sha256_after"] = changed
    elif mutation == "source-closure-sha":
        changed = different_sha(source["closure_sha256"])
        source["closure_sha256"] = changed
        integrity["source_closure_sha256_after"] = changed
    else:
        raise AssertionError(f"unknown worker fixture mutation: {mutation}")


def _hooks(
    state: dict[str, object],
    *,
    worker_failure: bool = False,
    worker_exception: bool = False,
    worker_mutation: str | None = None,
    result_outcome: str | None = None,
    unstable_inventory: bool = False,
    lock_failure: bool = False,
    platform_ok: bool = True,
    unexpected_pre: bool = False,
) -> object:
    worker_control = {
        "mode_octal": "0644",
        "path": "experiments/016_generic_csl_backend/compile_development.py",
        "sha256": "d" * 64,
        "size_bytes": 1,
    }
    controls = {
        "synthetic": {
            "mode_octal": "0644",
            "path": "synthetic",
            "sha256": "6" * 64,
            "size_bytes": 1,
        },
        "worker": worker_control,
    }
    frozen = {
        "repository": {
            "parent_v4_diff_allowlist": ["synthetic"],
            "control_bindings": {},
        }
    }

    def load_contract() -> tuple[dict, dict, dict]:
        return (
            frozen,
            {
                "mode_octal": "0644",
                "path": "provenance/d0/contract.json",
                "resolved_path": str(ROOT / "provenance/d0/contract.json"),
                "sha256": "7" * 64,
                "size_bytes": 1,
            },
            {"identities": {}, "records": controls},
        )

    def acquire(path: Path) -> object:
        state["lock_path"] = path
        if lock_failure:
            raise RUNNER.D0CollectorError(
                "exclusive-lock-busy", "exclusivity", "synthetic busy lock"
            )

        def release() -> None:
            state["lock_released"] = True

        return RUNNER._HeldLock(
            descriptor=-1,
            record={
                "acquired": True,
                "mode_octal": "0600",
                "path": str(path),
                "shared_across_campaigns": True,
            },
            release=release,
        )

    def census() -> list[dict[str, object]]:
        state["census_calls"] = int(state.get("census_calls", 0)) + 1
        return []

    def unexpected(_rows: list[dict[str, object]]) -> list[dict[str, object]]:
        if unexpected_pre and int(state.get("unexpected_calls", 0)) == 0:
            state["unexpected_calls"] = 1
            return [
                {
                    "cgroup": "synthetic",
                    "comm": "other",
                    "gid": 1,
                    "pid": 2,
                    "ppid": 1,
                    "start_ticks": 3,
                    "uid": 1,
                }
            ]
        state["unexpected_calls"] = int(state.get("unexpected_calls", 0)) + 1
        return []

    def worker(**kwargs: object) -> object:
        state.setdefault("worker_calls", []).append(kwargs)
        state["worker_environment"] = dict(os.environ)
        if worker_exception:
            raise RuntimeError("synthetic compiler failure")
        run_root = Path(kwargs["workspace"]) / str(kwargs["run_name"])
        package_root = run_root / "source-package"
        (package_root / "out").mkdir(mode=0o700, parents=True)
        for relative, payload in _package_payloads().items():
            RUNNER._write_exclusive(package_root / relative, payload)
        receipt = _worker_receipt(worker_control, failed=worker_failure)
        _mutate_worker_fixture(receipt, package_root, worker_mutation)
        receipt_path = run_root / RUNNER.RAW_WORKER_RECEIPT_NAME
        _write(receipt_path, receipt)
        raw = receipt_path.read_bytes()
        outcome = str(receipt["outcome"])
        return SimpleNamespace(
            outcome=(result_outcome if result_outcome is not None else outcome),
            receipt_path=receipt_path,
            receipt_sha256=RUNNER._sha(raw),
            run_root=run_root,
            wrapper_exit_status=(1 if worker_failure else 0),
        )

    def observer(
        run_root: Path, output: Path, **bounds: object
    ) -> tuple[str, dict[str, object]]:
        state.setdefault("observer_calls", []).append((run_root, output, bounds))
        record = {
            "authority": {
                "compiler_trusted": False,
                "execution_eligible": False,
                "simulator_launch_authorized": False,
            },
            "input_tree": _tree(run_root),
        }
        raw = RUNNER._canonical(record) + b"\n"
        RUNNER._write_exclusive(output, raw)
        return RUNNER._sha(raw), record

    def inventory_worker_tree(run_root: Path, **bounds: object) -> dict[str, object]:
        state.setdefault("inventory_calls", []).append((run_root, bounds))
        tree = _tree(run_root)
        if unstable_inventory and len(state["inventory_calls"]) > 1:
            tree["complete_tree_sha256"] = "f" * 64
        return tree

    return RUNNER._Hooks(
        platform_ok=lambda: platform_ok,
        create_attempt=_test_attempt,
        load_contract=load_contract,
        acquire_lock=acquire,
        census=census,
        unexpected=unexpected,
        descendants=lambda _rows: {os.getpid()},
        monitor_factory=lambda: _Monitor(state),
        forbidden_environment=lambda: ([], []),
        network_state=_network,
        source=_fake_source,
        g1l=lambda: (
            {
                "qualified": True,
                "status": "verified-qualified",
            },
            "8" * 64,
        ),
        host=lambda: {"synthetic": True},
        external_tcb=lambda: [{"role": "synthetic"}],
        controls_post=lambda _value: controls,
        validate_receipt=lambda _receipt: None,
        worker=worker,
        inventory_worker_tree=inventory_worker_tree,
        observer=observer,
    )


def _receipt(result: object) -> dict[str, object]:
    return json.loads(Path(result.receipt_path).read_text(encoding="ascii"))


def _render_tag(
    tag_name: str,
    target: str,
    fields: list[tuple[str, str]],
) -> str:
    rows = "\n".join(f"{key}: {value}" for key, value in fields)
    return "\n".join(
        (
            f"object {target}",
            "type commit",
            f"tag {tag_name}",
            "tagger D0 Test <d0@example.invalid> 1 +0000",
            "",
            f"Synthetic custody record for {tag_name}",
            "",
            rows,
            "",
        )
    )


def _source_case() -> dict[str, object]:
    head = "a" * 40
    tree = "b" * 40
    source_object = "c" * 40
    qualification_object = "d" * 40
    payloads = {
        RUNNER.FROZEN_CONTRACT_PATH: b"contract\n",
        ROOT / RUNNER.DEFAULT_D0_MANIFEST_PATH: b"manifest\n",
        RUNNER.PROTOCOL_PATH: b"protocol\n",
        RUNNER.TAGGED_WORKFLOW_PATH: b"tagged workflow\n",
        RUNNER.PRETAG_WORKFLOW_PATH: b"pretag workflow\n",
    }
    source_values = {
        "d0-source-pretag-status": "qualified",
        "d0-source-pretag-receipt-sha256": "1" * 64,
        "d0-source-pretag-outer-result-sha256": "2" * 64,
        "contract-sha256": RUNNER._sha(payloads[RUNNER.FROZEN_CONTRACT_PATH]),
        "source-manifest-sha256": RUNNER._sha(
            payloads[ROOT / RUNNER.DEFAULT_D0_MANIFEST_PATH]
        ),
        "protocol-sha256": RUNNER._sha(payloads[RUNNER.PROTOCOL_PATH]),
        "workflow-sha256": RUNNER._sha(payloads[RUNNER.TAGGED_WORKFLOW_PATH]),
        "pretag-workflow-sha256": RUNNER._sha(payloads[RUNNER.PRETAG_WORKFLOW_PATH]),
        "parent-g1s-v4-tag-object": RUNNER.PARENT_V4_TAG_OBJECT,
        "parent-g1s-v4-commit": RUNNER.PARENT_V4_COMMIT,
        "parent-g1s-v4-tree": RUNNER.PARENT_V4_TREE,
        "pretag-run-id": "101",
        "pretag-run-attempt": "1",
        "pretag-job-id": "202",
    }
    for replica in range(1, 4):
        prefix = f"pretag-artifact-replica-{replica}-"
        source_values.update(
            {
                prefix + "id": str(300 + replica),
                prefix + "name": (
                    f"exp016-d0-source-v3-pretag-replica-{replica}-{head}-101-1"
                ),
                prefix + "digest": "sha256:" + str(replica + 3) * 64,
                prefix + "size-bytes": str(400 + replica),
            }
        )
    qualification_values = {
        "d0-source-tagged-status": "qualified",
        "source-tag-object": source_object,
        "source-tag-commit": head,
        "source-tag-tree": tree,
        "tagged-source-receipt-sha256": "7" * 64,
        "tagged-source-outer-result-sha256": "8" * 64,
        "tagged-run-id": "501",
        "tagged-run-attempt": "1",
        "tagged-job-id": "502",
        "tagged-artifact-id": "503",
        "tagged-artifact-name": f"exp016-d0-source-v3-{head}-501-1",
        "tagged-artifact-digest": "sha256:" + "9" * 64,
        "tagged-artifact-size-bytes": "504",
    }
    source_fields = [(key, source_values[key]) for key in RUNNER.SOURCE_TAG_FIELDS]
    qualification_fields = [
        (key, qualification_values[key]) for key in RUNNER.QUALIFICATION_TAG_FIELDS
    ]
    return {
        "diff": ["new"],
        "file_payloads": payloads,
        "head": head,
        "qualification_fields": qualification_fields,
        "qualification_object": qualification_object,
        "source_fields": source_fields,
        "source_object": source_object,
        "tag_targets": {
            RUNNER.EXPECTED_QUALIFICATION_TAG: head,
            RUNNER.EXPECTED_SOURCE_TAG: head,
        },
        "tag_types": {
            RUNNER.EXPECTED_QUALIFICATION_TAG: "tag",
            RUNNER.EXPECTED_SOURCE_TAG: "tag",
        },
        "tags": list(RUNNER.EXPECTED_HEAD_TAGS),
        "tree": tree,
    }


def _case_field(
    case: dict[str, object],
    section: str,
    key: str,
    value: str,
) -> None:
    fields = case[section]
    assert isinstance(fields, list)
    for index, (candidate, _old) in enumerate(fields):
        if candidate == key:
            fields[index] = (key, value)
            return
    raise AssertionError(key)


def _install_source_case(
    monkeypatch: pytest.MonkeyPatch,
    case: dict[str, object],
) -> dict[str, object]:
    head = str(case["head"])
    tree = str(case["tree"])
    source_object = str(case["source_object"])
    qualification_object = str(case["qualification_object"])

    def git_text(*arguments: str) -> str:
        if arguments == ("rev-parse", "--verify", "HEAD"):
            return head + "\n"
        if arguments == ("rev-parse", "HEAD^{tree}"):
            return tree + "\n"
        if arguments == ("rev-parse", "--abbrev-ref", "HEAD"):
            return "HEAD\n"
        if arguments == ("status", "--porcelain=v1", "--untracked-files=all"):
            return ""
        if arguments == ("tag", "--points-at", "HEAD"):
            return "".join(f"{tag}\n" for tag in case["tags"])
        if arguments[:2] == ("cat-file", "-t") and arguments[2].startswith(
            "refs/tags/"
        ):
            tag_name = arguments[2].removeprefix("refs/tags/")
            if tag_name == RUNNER.PARENT_V4_TAG:
                return "tag\n"
            return str(case["tag_types"][tag_name]) + "\n"
        for tag_name in RUNNER.EXPECTED_HEAD_TAGS:
            if arguments == ("rev-parse", f"{tag_name}^{{commit}}"):
                return str(case["tag_targets"][tag_name]) + "\n"
            if arguments == ("rev-parse", f"refs/tags/{tag_name}"):
                tag_object = (
                    qualification_object
                    if tag_name == RUNNER.EXPECTED_QUALIFICATION_TAG
                    else source_object
                )
                return tag_object + "\n"
        if arguments == ("cat-file", "tag", source_object):
            return _render_tag(
                RUNNER.EXPECTED_SOURCE_TAG,
                head,
                case["source_fields"],
            )
        if arguments == ("cat-file", "tag", qualification_object):
            return _render_tag(
                RUNNER.EXPECTED_QUALIFICATION_TAG,
                head,
                case["qualification_fields"],
            )
        if arguments == ("rev-parse", f"refs/tags/{RUNNER.PARENT_V4_TAG}"):
            return RUNNER.PARENT_V4_TAG_OBJECT + "\n"
        if arguments == ("rev-parse", f"{RUNNER.PARENT_V4_TAG}^{{commit}}"):
            return RUNNER.PARENT_V4_COMMIT + "\n"
        if arguments == ("rev-parse", f"{RUNNER.PARENT_V4_COMMIT}^{{tree}}"):
            return RUNNER.PARENT_V4_TREE + "\n"
        if arguments == ("remote", "get-url", "origin"):
            return RUNNER.EXPECTED_ORIGIN + "\n"
        if arguments == (
            "diff",
            "--name-status",
            "--no-renames",
            RUNNER.PARENT_V4_COMMIT,
            "HEAD",
        ):
            return "".join(f"A\t{path}\n" for path in case["diff"])
        raise AssertionError(arguments)

    def read_file(
        path: Path,
        *,
        maximum: int,
        expected_sha256: str | None = None,
        expected_mode: str | None = None,
    ) -> tuple[bytes, dict[str, object]]:
        del maximum, expected_mode
        payload = case["file_payloads"][Path(path)]
        digest = RUNNER._sha(payload)
        assert expected_sha256 in (None, digest)
        return payload, {
            "mode_octal": "0644",
            "path": str(path),
            "resolved_path": str(path),
            "sha256": digest,
            "size_bytes": len(payload),
        }

    manifest_path = ROOT / RUNNER.DEFAULT_D0_MANIFEST_PATH
    manifest_sha = RUNNER._sha(case["file_payloads"][manifest_path])
    manifest_module = SimpleNamespace(
        verify_workspace=lambda _root, _raw: {
            "entry_count": 1,
            "raw_sha256": manifest_sha,
            "records_sha256": "e" * 64,
        }
    )
    monkeypatch.setattr(RUNNER, "_git_text", git_text)
    monkeypatch.setattr(
        RUNNER,
        "_git_is_ancestor",
        lambda ancestor, descendant: (
            ancestor == RUNNER.PARENT_V4_COMMIT and descendant == head
        ),
    )
    monkeypatch.setattr(RUNNER, "_read_file", read_file)
    monkeypatch.setattr(
        RUNNER,
        "importlib",
        SimpleNamespace(import_module=lambda _name: manifest_module),
    )
    return {
        "repository": {
            "parent_v4_diff_allowlist": list(case["diff"]),
            "source_manifest_path": RUNNER.DEFAULT_D0_MANIFEST_PATH,
            "source_manifest_sha256": manifest_sha,
        }
    }


def test_source_identity_requires_complete_two_tag_causal_chain(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case = _source_case()
    frozen = _install_source_case(monkeypatch, case)
    source = RUNNER._source_identity(RUNNER.EXPECTED_SOURCE_TAG, frozen)
    assert source["exact_tags"] == RUNNER.EXPECTED_HEAD_TAGS
    assert source["qualification_tag_object"] == case["qualification_object"]
    qualification = source["source_qualification"]
    assert qualification["causal_chain_complete"] is True
    assert qualification["pretag"]["designated_replica"] == 1
    assert [row["replica"] for row in qualification["pretag"]["artifacts"]] == [
        1,
        2,
        3,
    ]
    assert qualification["tagged"]["source_tag_object"] == case["source_object"]
    assert qualification["controls"]["contract"]["sha256"] == RUNNER._sha(
        case["file_payloads"][RUNNER.FROZEN_CONTRACT_PATH]
    )


@pytest.mark.parametrize(
    "mutation",
    ("missing", "duplicate", "unknown", "reordered", "crlf"),
)
def test_source_identity_rejects_noncanonical_tag_body(
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    case = _source_case()
    fields = case["source_fields"]
    if mutation == "missing":
        fields.pop(0)
    elif mutation == "duplicate":
        fields.append(fields[0])
    elif mutation == "unknown":
        fields.append(("unknown-custody-field", "value"))
    elif mutation == "reordered":
        fields[0], fields[1] = fields[1], fields[0]
    else:
        original = RUNNER._annotated_tag_fields

        def inject_crlf(**kwargs: object) -> dict[str, str]:
            monkeypatch.setattr(
                RUNNER,
                "_git_text",
                lambda *_args: "object " + str(case["head"]) + "\r\n",
            )
            return original(**kwargs)

        monkeypatch.setattr(RUNNER, "_annotated_tag_fields", inject_crlf)
    frozen = _install_source_case(monkeypatch, case)
    with pytest.raises(RUNNER.D0CollectorError):
        RUNNER._source_identity(RUNNER.EXPECTED_SOURCE_TAG, frozen)


@pytest.mark.parametrize("mutation", ("lightweight", "wrong-target"))
def test_source_identity_rejects_unqualified_tag_ref(
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    case = _source_case()
    if mutation == "lightweight":
        case["tag_types"][RUNNER.EXPECTED_QUALIFICATION_TAG] = "commit"
    else:
        case["tag_targets"][RUNNER.EXPECTED_QUALIFICATION_TAG] = "f" * 40
    frozen = _install_source_case(monkeypatch, case)
    with pytest.raises(RUNNER.D0CollectorError):
        RUNNER._source_identity(RUNNER.EXPECTED_SOURCE_TAG, frozen)


@pytest.mark.parametrize(
    "field",
    (
        "contract-sha256",
        "source-manifest-sha256",
        "protocol-sha256",
        "workflow-sha256",
        "pretag-workflow-sha256",
    ),
)
def test_source_identity_rejects_wrong_live_control_hash(
    monkeypatch: pytest.MonkeyPatch,
    field: str,
) -> None:
    case = _source_case()
    _case_field(case, "source_fields", field, "f" * 64)
    frozen = _install_source_case(monkeypatch, case)
    with pytest.raises(RUNNER.D0CollectorError, match=field):
        RUNNER._source_identity(RUNNER.EXPECTED_SOURCE_TAG, frozen)


@pytest.mark.parametrize(
    ("section", "key"),
    (
        ("source_fields", "pretag-run-attempt"),
        ("qualification_fields", "tagged-run-attempt"),
    ),
)
def test_source_identity_rejects_nonfirst_attempt(
    monkeypatch: pytest.MonkeyPatch,
    section: str,
    key: str,
) -> None:
    case = _source_case()
    _case_field(case, section, key, "2")
    frozen = _install_source_case(monkeypatch, case)
    with pytest.raises(RUNNER.D0CollectorError, match=key):
        RUNNER._source_identity(RUNNER.EXPECTED_SOURCE_TAG, frozen)


@pytest.mark.parametrize(
    ("section", "key", "value"),
    (
        (
            "source_fields",
            "pretag-artifact-replica-2-name",
            "wrong-artifact-name",
        ),
        (
            "qualification_fields",
            "tagged-artifact-digest",
            "sha256:not-a-digest",
        ),
    ),
)
def test_source_identity_rejects_artifact_binding_mismatch(
    monkeypatch: pytest.MonkeyPatch,
    section: str,
    key: str,
    value: str,
) -> None:
    case = _source_case()
    _case_field(case, section, key, value)
    frozen = _install_source_case(monkeypatch, case)
    with pytest.raises(RUNNER.D0CollectorError):
        RUNNER._source_identity(RUNNER.EXPECTED_SOURCE_TAG, frozen)


def test_source_identity_rejects_duplicate_pretag_artifact_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case = _source_case()
    _case_field(case, "source_fields", "pretag-artifact-replica-3-id", "301")
    frozen = _install_source_case(monkeypatch, case)
    with pytest.raises(RUNNER.D0CollectorError, match="pairwise distinct"):
        RUNNER._source_identity(RUNNER.EXPECTED_SOURCE_TAG, frozen)


def test_source_identity_rejects_absent_qualification_tag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case = _source_case()
    case["tags"] = [RUNNER.EXPECTED_SOURCE_TAG]
    frozen = _install_source_case(monkeypatch, case)
    with pytest.raises(RUNNER.D0CollectorError, match="exact HEAD tag set"):
        RUNNER._source_identity(RUNNER.EXPECTED_SOURCE_TAG, frozen)


def test_source_qualification_failure_prevents_worker_call(tmp_path: Path) -> None:
    state: dict[str, object] = {}
    hooks = _hooks(state)

    def reject_source(_tag: str, _frozen: dict[str, object]) -> dict[str, object]:
        raise RUNNER.D0CollectorError(
            "source-tag-set-mismatch", "source", "synthetic source rejection"
        )

    hooks.source = reject_source
    result = RUNNER.run_d0_compiler_observation(
        run_name="run-001",
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        _evidence_root=tmp_path / "evidence",
        _hooks=hooks,
    )
    assert result.exit_status == 1
    assert state.get("worker_calls", []) == []
    assert _receipt(result)["outcome"]["reason_codes"] == ["source-tag-set-mismatch"]


def test_success_uses_one_fixed_worker_and_observer_call(tmp_path: Path) -> None:
    state: dict[str, object] = {}
    result = RUNNER.run_d0_compiler_observation(
        run_name="run-001",
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(state),
    )
    assert result.exit_status == 0
    assert len(state["worker_calls"]) == 1
    assert len(state["observer_calls"]) == 1
    assert state.get("inventory_calls", []) == []
    arguments = state["worker_calls"][0]
    assert arguments == {
        "workspace": result.run_root / "worker",
        "run_name": "compile",
        "cslc_path": RUNNER.FIXED_CSLC_PATH,
        "cslc_version_probe_path": RUNNER.FIXED_VERSION_PROBE_PATH,
        "cslc_version_probe_arguments": ("--version",),
        "timeout_seconds": 60,
        "max_stream_bytes": 4 * 1024 * 1024,
        "max_tree_entries": 100_000,
        "max_tree_bytes": 2 * 1024 * 1024 * 1024,
    }
    observer = state["observer_calls"][0]
    assert observer[0] == result.run_root / "worker/compile"
    assert observer[1] == result.run_root / RUNNER.OBSERVATION_NAME
    assert state["lock_path"] == RUNNER.SHARED_LOCK_PATH
    assert state["lock_released"] is True
    assert state[
        "worker_environment"
    ] == RUNNER._contract_module().expected_environment(
        campaign_root=str(result.run_root),
        repository_root=str(RUNNER.REPOSITORY_ROOT),
    )


def test_receipt_never_widens_authority_and_binds_both_g1s_layers(
    tmp_path: Path,
) -> None:
    result = RUNNER.run_d0_compiler_observation(
        run_name="run-001",
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks({}),
    )
    receipt = _receipt(result)
    assert receipt["authority"] == RUNNER.AUTHORITY
    assert len(receipt["authority"]) == 14
    assert [name for name, value in receipt["authority"].items() if value is True] == [
        "compiler_observation"
    ]
    g1s = receipt["g1s_evidence"]
    assert g1s["parent_source_qualification"]["source_gate_receipt_sha256"] == (
        RUNNER.G1_PRETAG_RECEIPT_SHA256
    )
    assert g1s["final_tagged_replica"]["run_id"] == 30_456_969_885
    assert g1s["final_tagged_replica"]["artifact_id"] == 8_725_953_882
    assert receipt["verification"]["independent_verification_required"] is True
    assert (
        receipt["verification"]["independent_verification_performed_in_receipt"]
        is False
    )


def test_attempt_is_one_shot_and_never_reinvokes_worker(tmp_path: Path) -> None:
    state: dict[str, object] = {}
    hooks = _hooks(state)
    root = tmp_path / "evidence"
    RUNNER.run_d0_compiler_observation(
        run_name="run-001",
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        _evidence_root=root,
        _hooks=hooks,
    )
    with pytest.raises(RUNNER.D0CollectorError, match="already exists"):
        RUNNER.run_d0_compiler_observation(
            run_name="run-001",
            source_tag=RUNNER.EXPECTED_SOURCE_TAG,
            _evidence_root=root,
            _hooks=hooks,
        )
    assert len(state["worker_calls"]) == 1
    assert (root / "run-001" / RUNNER.CLAIM_NAME).is_file()


def test_worker_failure_retains_terminal_nonpromotable_receipt(
    tmp_path: Path,
) -> None:
    state: dict[str, object] = {}
    result = RUNNER.run_d0_compiler_observation(
        run_name="run-001",
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(state, worker_failure=True),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["outcome"]["status"] == RUNNER.FAIL_STATUS
    assert receipt["outcome"]["compiler_observation_recorded"] is False
    assert receipt["outcome"]["reason_codes"] == ["compiler-observation-failed"]
    assert receipt["errors"][0]["step"] == "worker"
    assert receipt["authority"] == RUNNER.AUTHORITY
    assert len(state["worker_calls"]) == 1
    assert state.get("observer_calls", []) == []
    assert len(state["inventory_calls"]) == 2
    assert all(
        bounds
        == {
            "max_tree_bytes": RUNNER.WORKER_MAX_TREE_BYTES,
            "max_tree_entries": RUNNER.WORKER_MAX_TREE_ENTRIES,
        }
        for _root, bounds in state["inventory_calls"]
    )
    assert receipt["processes"]["compile"]["exit_status"] == 1
    assert receipt["processes"]["version_probe"]["exit_status"] == 0
    evidence = receipt["worker_evidence"]
    assert evidence["importer"] is None
    raw = __import__("base64").b64decode(
        evidence["raw_receipt"]["bytes_base64"], validate=True
    )
    worker_receipt = RUNNER._strict_json(raw, "test worker receipt")
    assert worker_receipt["outcome"] == "compile-failed"
    source = worker_receipt["source"]
    assert source["files"] == _source_records()
    assert source["closure_sha256"] == RUNNER._sha(RUNNER._canonical(source["files"]))
    static_records = [
        {
            "path": str(item["path"])[len("source-package/") :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in evidence["tree"]["files"]
        if str(item["path"]).startswith("source-package/")
        and not str(item["path"]).startswith("source-package/out/")
    ]
    assert static_records == _package_records()
    assert source["package_tree_sha256"] == RUNNER._sha(
        RUNNER._canonical(static_records)
    )
    assert source["package_bytes"] == sum(
        int(item["size_bytes"]) for item in static_records
    )
    manifest = next(item for item in static_records if item["path"] == "manifest.json")
    assert source["package_manifest_sha256"] == manifest["sha256"]
    assert evidence["tree"]["files"][0]["sha256"] == RUNNER._sha(raw)
    assert not result.run_root.joinpath(RUNNER.OBSERVATION_NAME).exists()
    assert result.receipt_path.is_file()
    assert result.receipt_path.with_name(RUNNER.SIDECAR_NAME).is_file()
    assert result.run_root.joinpath(RUNNER.CLAIM_NAME).is_file()


@pytest.mark.parametrize(
    ("mutation", "reason_code", "inventory_count"),
    (
        ("package-content", "worker-package-binding", 2),
        ("package-tree-sha", "worker-package-binding", 2),
        ("package-bytes", "worker-package-binding", 2),
        ("package-manifest-sha", "worker-package-binding", 2),
        ("source-files", "worker-source-binding", 0),
        ("source-closure-sha", "worker-source-binding", 0),
        ("source-files-duplicate", "worker-source-schema", 0),
        ("source-files-unsafe", "worker-source-schema", 0),
        ("source-files-unsorted", "worker-source-schema", 0),
    ),
)
def test_worker_failure_rejects_mutated_package_and_source_bindings(
    tmp_path: Path,
    mutation: str,
    reason_code: str,
    inventory_count: int,
) -> None:
    state: dict[str, object] = {}
    result = RUNNER.run_d0_compiler_observation(
        run_name="run-001",
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(
            state,
            worker_failure=True,
            worker_mutation=mutation,
        ),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["outcome"]["reason_codes"] == [reason_code]
    assert receipt["processes"] is None
    assert receipt["worker_evidence"] is None
    assert state.get("observer_calls", []) == []
    assert len(state.get("inventory_calls", [])) == inventory_count


def test_worker_exception_never_calls_observer_or_tree_inventory(
    tmp_path: Path,
) -> None:
    state: dict[str, object] = {}
    result = RUNNER.run_d0_compiler_observation(
        run_name="run-001",
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(state, worker_exception=True),
    )
    receipt = _receipt(result)
    assert result.exit_status == 1
    assert receipt["outcome"]["reason_codes"] == ["unexpected-collector-error"]
    assert receipt["worker_evidence"] is None
    assert receipt["processes"] is None
    assert len(state["worker_calls"]) == 1
    assert state.get("observer_calls", []) == []
    assert state.get("inventory_calls", []) == []


def test_worker_result_mismatch_fails_before_observer(
    tmp_path: Path,
) -> None:
    state: dict[str, object] = {}
    result = RUNNER.run_d0_compiler_observation(
        run_name="run-001",
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(
            state,
            worker_failure=True,
            result_outcome=RUNNER.WORKER_SUCCESS_OUTCOME,
        ),
    )
    receipt = _receipt(result)
    assert receipt["outcome"]["reason_codes"] == ["worker-result-mismatch"]
    assert receipt["worker_evidence"] is None
    assert state.get("observer_calls", []) == []
    assert state.get("inventory_calls", []) == []


def test_compile_failure_tree_change_fails_closed_without_observer(
    tmp_path: Path,
) -> None:
    state: dict[str, object] = {}
    result = RUNNER.run_d0_compiler_observation(
        run_name="run-001",
        source_tag=RUNNER.EXPECTED_SOURCE_TAG,
        _evidence_root=tmp_path / "evidence",
        _hooks=_hooks(
            state,
            worker_failure=True,
            unstable_inventory=True,
        ),
    )
    receipt = _receipt(result)
    assert receipt["outcome"]["reason_codes"] == ["worker-tree-raced"]
    assert receipt["worker_evidence"] is None
    assert state.get("observer_calls", []) == []
    assert len(state["inventory_calls"]) == 2


def test_busy_lock_and_dirty_exclusivity_fail_before_worker(
    tmp_path: Path,
) -> None:
    for index, options in enumerate(({"lock_failure": True}, {"unexpected_pre": True})):
        state: dict[str, object] = {}
        result = RUNNER.run_d0_compiler_observation(
            run_name="run-001",
            source_tag=RUNNER.EXPECTED_SOURCE_TAG,
            _evidence_root=tmp_path / f"evidence-{index}",
            _hooks=_hooks(state, **options),
        )
        assert result.exit_status == 1
        assert _receipt(result)["outcome"]["status"] == RUNNER.FAIL_STATUS
        assert state.get("worker_calls", []) == []
        assert result.run_root.joinpath(RUNNER.CLAIM_NAME).is_file()


def test_linux_only_and_cli_exposes_no_execution_controls(
    tmp_path: Path,
) -> None:
    state: dict[str, object] = {}
    with pytest.raises(RUNNER.D0CollectorError, match="Linux-only"):
        RUNNER.run_d0_compiler_observation(
            run_name="run-001",
            source_tag=RUNNER.EXPECTED_SOURCE_TAG,
            _evidence_root=tmp_path / "never-created",
            _hooks=_hooks(state, platform_ok=False),
        )
    assert not (tmp_path / "never-created").exists()
    with pytest.raises(SystemExit):
        RUNNER._parse_args(
            [
                "--run-name",
                "run-001",
                "--source-tag",
                RUNNER.EXPECTED_SOURCE_TAG,
                "--cslc",
                "/tmp/fake",
            ]
        )


def test_isolated_python_loads_only_the_sealed_repository_modules() -> None:
    code = "\n".join(
        (
            "import runpy",
            (
                "ns = runpy.run_path("
                f"{str(RUNNER_PATH)!r}, run_name='d0_isolated_import_probe')"
            ),
            "ns['_contract_module']()",
            "ns['_load_g1l_verifier']()",
            "ns['_load_worker']()",
            "ns['_load_observer']()",
            ("ns['importlib'].import_module('tools.build_exp016_g1_source_manifest')"),
            "ns['_default_hooks']() if ns['os'].name == 'posix' else None",
            "print('isolated-imports-ok')",
        )
    )
    completed = RUNNER.subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout == "isolated-imports-ok\n"
    assert completed.stderr == ""
