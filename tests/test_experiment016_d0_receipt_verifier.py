from __future__ import annotations

import ast
import base64
import hashlib
import importlib
import importlib.machinery
import importlib.util
import json
from copy import deepcopy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VERIFY_PATH = ROOT / "tools" / "verify_exp016_d0_compiler_observation_receipt.py"
LOADER = importlib.machinery.SourceFileLoader(
    "exp016_d0_verify_final", str(VERIFY_PATH)
)
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
assert SPEC is not None
verify = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(verify)

REPOSITORY = "/home/ubuntu/wafer-qeq-d0"
START = "2026-07-29T14:00:00.000000Z"
PROBE_END = "2026-07-29T14:00:01.000000Z"
COMPILE_START = "2026-07-29T14:00:02.000000Z"
END = "2026-07-29T14:00:03.000000Z"


def _canon(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _payload(value: object) -> bytes:
    return _canon(value) + b"\n"


def _stream(payload: bytes) -> dict[str, object]:
    return {
        "captured_base64": base64.b64encode(payload).decode("ascii"),
        "captured_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "total_bytes": len(payload),
        "truncated": False,
    }


def _environment() -> tuple[dict[str, str], str]:
    literal = verify.expected_environment(REPOSITORY)
    return literal, hashlib.sha256(_canon(literal)).hexdigest()


def _process(
    *,
    argv: list[str],
    executable: str,
    stdout: bytes,
    started: str,
    ended: str,
) -> dict[str, object]:
    _literal, digest = _environment()
    return {
        "argv": argv,
        "capture_complete": True,
        "cwd": f"{verify.CAMPAIGN_ROOT}/worker/compile/source-package",
        "duration_ns": 1_000_000,
        "ended_utc": ended,
        "environment_sha256": digest,
        "executable": executable,
        "exit_status": 0,
        "group_termination_attempted": False,
        "group_termination_result": "not-needed",
        "interruption_signal": None,
        "output_limit_exceeded": False,
        "started_utc": started,
        "stderr": _stream(b""),
        "stdout": _stream(stdout),
        "timed_out": False,
    }


def _projection(process: dict[str, object]) -> dict[str, object]:
    return {
        name: process[name]
        for name in (
            "capture_complete",
            "duration_ns",
            "ended_utc",
            "exit_status",
            "group_termination_attempted",
            "group_termination_result",
            "output_limit_exceeded",
            "started_utc",
            "stderr",
            "stdout",
            "timed_out",
        )
    }


def _processes() -> dict[str, object]:
    return {
        "compile": _process(
            argv=list(verify.COMPILE_ARGV),
            executable=verify.CSLC_PATH,
            stdout=b"compiler output\n",
            started=COMPILE_START,
            ended=END,
        ),
        "version_probe": _process(
            argv=list(verify.VERSION_PROBE_ARGV),
            executable=f"{REPOSITORY}/{verify.CONTROL_BINDINGS['version_probe'][0]}",
            stdout=verify.EXPECTED_VERSION_STDOUT,
            started=START,
            ended=PROBE_END,
        ),
    }


def _identity() -> dict[str, object]:
    return {
        "available": True,
        "device": 1,
        "error": None,
        "inode": 2,
        "mtime_ns": 3,
        "sha256": "a" * 64,
        "size_bytes": 4,
    }


def _raw_receipt(processes: dict[str, object]) -> dict[str, object]:
    identity = _identity()
    worker = verify.CONTROL_BINDINGS["worker"]
    return {
        "compiled_output": {
            "exists": True,
            "files": [
                {
                    "mode_octal": "0644",
                    "path": "bin/out_0_0.elf",
                    "sha256": "b" * 64,
                    "size_bytes": 4,
                }
            ],
            "integrity_error": None,
            "relative_root": "source-package/out",
            "total_bytes": 4,
            "tree_sha256": "c" * 64,
            "valid": True,
        },
        "compiler": {
            "compile_launcher": {
                "identity_after_compile": identity,
                "identity_after_probe": identity,
                "identity_before": identity,
                "requested_path": verify.CSLC_PATH,
                "resolved_path": verify.CSLC_PATH,
            },
            "version_probe": {
                "host_launcher_argv": list(verify.VERSION_PROBE_ARGV),
                "identity_after_compile": identity,
                "identity_after_probe": identity,
                "identity_before": identity,
                "internal_target_path": verify.IN_SIF_DRIVER_PATH,
                "process": _projection(processes["version_probe"]),
                "requested_path": f"{REPOSITORY}/{verify.CONTROL_BINDINGS['version_probe'][0]}",
                "resolved_path": f"{REPOSITORY}/{verify.CONTROL_BINDINGS['version_probe'][0]}",
                "target_argv": [verify.IN_SIF_DRIVER_PATH, "--version"],
            },
        },
        "host": {},
        "integrity": {
            "compiler_unchanged": True,
            "compiler_version_probe_unchanged": True,
            "package_integrity_error": None,
            "package_tree_sha256_after": "d" * 64,
            "source_closure_sha256_after": "e" * 64,
            "source_package_unchanged": True,
            "source_unchanged": True,
        },
        "invocation": {
            "argv": list(verify.COMPILE_ARGV),
            "limits": {
                "max_stream_bytes_per_stream": 4 * 1024 * 1024,
                "max_tree_bytes": 2 * 1024 * 1024 * 1024,
                "max_tree_entries": 100_000,
                "timeout_seconds": 60,
            },
            "process": _projection(processes["compile"]),
            "shell": False,
            "working_directory": "source-package",
        },
        "outcome": "compile-succeeded-development-only",
        "receipt_schema": verify.RAW_RECEIPT_SCHEMA,
        "receipt_version": verify.RAW_RECEIPT_VERSION,
        "source": {},
        "trust": dict(verify.RAW_TRUST),
        "wrapper": {
            "path": worker[0],
            "sha256": worker[2],
            "size_bytes": worker[3],
        },
    }


def _tree(
    raw_payload: bytes,
    package_records: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    files = [
        {
            "mode_octal": "0600",
            "path": verify.RAW_RECEIPT_NAME,
            "sha256": hashlib.sha256(raw_payload).hexdigest(),
            "size_bytes": len(raw_payload),
        },
        {
            "mode_octal": "0644",
            "path": "source-package/out/bin/out_0_0.elf",
            "sha256": hashlib.sha256(b"ELF!").hexdigest(),
            "size_bytes": 4,
        },
    ]
    if package_records is not None:
        for record in package_records:
            files.append(
                {
                    "mode_octal": "0644",
                    "path": f"source-package/{record['path']}",
                    "sha256": record["sha256"],
                    "size_bytes": record["size_bytes"],
                }
            )
    files.sort(key=lambda item: str(item["path"]))
    directories = [
        {"mode_octal": "0700", "path": "source-package"},
        {"mode_octal": "0700", "path": "source-package/out"},
        {"mode_octal": "0700", "path": "source-package/out/bin"},
    ]
    identity = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in files
    ]
    complete = {
        "directories": directories,
        "files": files,
        "root_mode_octal": "0700",
    }
    return {
        "complete_tree_sha256": hashlib.sha256(_canon(complete)).hexdigest(),
        "directories": directories,
        "entry_count": len(directories) + len(files),
        "file_tree_sha256": hashlib.sha256(_canon(identity)).hexdigest(),
        "files": files,
        "root_mode_octal": "0700",
        "total_bytes": sum(int(item["size_bytes"]) for item in files),
    }


def _importer(tree: dict[str, object], raw_payload: bytes) -> dict[str, object]:
    return {
        "authority": dict(verify.IMPORTER_AUTHORITY),
        "checker_tcb": {},
        "compiler_fact_import": {"status": "unverified"},
        "input_tree": tree,
        "invocation_profile": {},
        "namespace_custody": {
            "content_treated_as_hostile": True,
            "externally_proven_private_quiescent_read_only": False,
            "path_race_closed_by_importer": False,
            "required_precondition": "external supervisor required",
            "tree_identity_authoritative": False,
        },
        "observation_bounds": {},
        "observation_schema": verify.IMPORTER_SCHEMA,
        "observation_status": "partial-development-observation",
        "observation_version": verify.IMPORTER_VERSION,
        "receipt": {
            "receipt_identity": {
                "sha256": hashlib.sha256(raw_payload).hexdigest(),
                "size_bytes": len(raw_payload),
            }
        },
        "source_package": {},
        "unknown_or_unverified": ["compiler facts remain hostile"],
    }


def _byte_evidence(path: str, payload: bytes) -> dict[str, object]:
    return {
        "bytes_base64": base64.b64encode(payload).decode("ascii"),
        "path": path,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _controls() -> tuple[dict[str, object], dict[str, object]]:
    records: dict[str, object] = {}
    for role, (path, mode, digest, size) in verify.CONTROL_BINDINGS.items():
        records[role] = {
            "mode_octal": mode,
            "path": path,
            "sha256": digest or hashlib.sha256(role.encode()).hexdigest(),
            "size_bytes": size or 1234,
        }
    contract = {
        **records["contract"],
        "resolved_path": f"{REPOSITORY}/{verify.D0_CONTRACT_PATH}",
    }
    return records, contract


def _network_snapshot() -> dict[str, object]:
    paths = {
        "ipv4_route": "/proc/net/route",
        "ipv6_route": "/proc/net/ipv6_route",
        "net_dev": "/proc/net/dev",
        "resolv_conf": "/etc/resolv.conf",
    }
    return {
        name: {
            "path": path,
            "resolved_path": path,
            "sha256": hashlib.sha256(name.encode()).hexdigest(),
            "size_bytes": 10,
        }
        for name, path in paths.items()
    }


def _source_qualification(
    *,
    contract_sha256: str,
    contract_size_bytes: int,
    head: str,
    source_tag_object: str,
    tree: str,
) -> dict[str, object]:
    controls = {
        "contract": {
            "path": verify.D0_CONTRACT_PATH,
            "sha256": contract_sha256,
            "size_bytes": contract_size_bytes,
        },
        "pretag_workflow": {
            "path": verify.SOURCE_QUALIFICATION_CONTROL_PATHS["pretag_workflow"],
            "sha256": "6" * 64,
            "size_bytes": 126,
        },
        "protocol": {
            "path": verify.SOURCE_QUALIFICATION_CONTROL_PATHS["protocol"],
            "sha256": "7" * 64,
            "size_bytes": 127,
        },
        "source_manifest": {
            "path": verify.D0_MANIFEST_PATH,
            "sha256": "3" * 64,
            "size_bytes": 123,
        },
        "workflow": {
            "path": verify.SOURCE_QUALIFICATION_CONTROL_PATHS["workflow"],
            "sha256": "8" * 64,
            "size_bytes": 128,
        },
    }
    pretag_run_id = 101
    tagged_run_id = 501
    return {
        "causal_chain_complete": True,
        "controls": controls,
        "pretag": {
            "artifacts": [
                {
                    "digest": "sha256:" + str(replica + 3) * 64,
                    "id": 300 + replica,
                    "name": (
                        "exp016-d0-source-v3-pretag-replica-"
                        f"{replica}-{head}-{pretag_run_id}-1"
                    ),
                    "replica": replica,
                    "size_bytes": 400 + replica,
                }
                for replica in range(1, 4)
            ],
            "designated_replica": 1,
            "job_id": 202,
            "outer_result_sha256": "9" * 64,
            "receipt_sha256": "a" * 64,
            "run_attempt": 1,
            "run_id": pretag_run_id,
            "status": "qualified",
        },
        "tagged": {
            "artifact": {
                "digest": "sha256:" + "b" * 64,
                "id": 503,
                "name": f"exp016-d0-source-v3-{head}-{tagged_run_id}-1",
                "size_bytes": 504,
            },
            "job_id": 502,
            "outer_result_sha256": "c" * 64,
            "receipt_sha256": "d" * 64,
            "run_attempt": 1,
            "run_id": tagged_run_id,
            "source_tag_commit": head,
            "source_tag_object": source_tag_object,
            "source_tag_tree": tree,
            "status": "qualified",
        },
    }


def passing_receipt() -> dict[str, object]:
    processes = _processes()
    raw_payload = _payload(_raw_receipt(processes))
    tree = _tree(raw_payload)
    importer_payload = _payload(_importer(tree, raw_payload))
    controls, contract = _controls()
    literal, environment_sha = _environment()
    tcb = verify.expected_tcb(REPOSITORY)
    tcb_sha = hashlib.sha256(_canon(tcb)).hexdigest()
    claim = f"waferqeq-exp016-d0-attempt-v1 {verify.RUN_NAME}\n".encode("ascii")
    return {
        "attempt": {
            "campaign_root": verify.CAMPAIGN_ROOT,
            "campaign_root_mode_octal": "0700",
            "ended_utc": END,
            "freshly_created": True,
            "observation_class": verify.OBSERVATION_CLASS,
            "one_shot_claim": {
                "mode_octal": "0600",
                "path": f"{verify.CAMPAIGN_ROOT}/{verify.CLAIM_NAME}",
                "sha256": hashlib.sha256(claim).hexdigest(),
                "size_bytes": len(claim),
            },
            "rerun_permitted": False,
            "run_name": verify.RUN_NAME,
            "started_utc": START,
        },
        "authority": dict(verify.AUTHORITY),
        "contract": contract,
        "controls": controls,
        "environment": {"literal": literal, "sha256": environment_sha},
        "errors": [],
        "exclusivity": {
            "cleanup_verified": True,
            "lock": {
                "acquired": True,
                "mode_octal": "0600",
                "path": verify.SHARED_LOCK_PATH,
                "shared_across_campaigns": True,
            },
            "monitor": {
                "anomalies": [],
                "complete": True,
                "interval_milliseconds": 50,
                "sample_count": 2,
                "started_before_processes": True,
                "stopped_after_processes": True,
            },
            "post_census": [],
            "pre_census": [],
            "unexpected_post": [],
            "unexpected_pre": [],
        },
        "external_tcb": {
            "g1l_external_tcb_sha256": "f" * 64,
            "post": deepcopy(tcb),
            "post_sha256": tcb_sha,
            "pre": deepcopy(tcb),
            "pre_sha256": tcb_sha,
            "unchanged": True,
        },
        "g1l_evidence": deepcopy(verify.expected_g1l()),
        "g1s_evidence": deepcopy(verify.expected_g1s()),
        "host": deepcopy(verify.EXPECTED_HOST),
        "network": {
            "endpoint_aliases_present": [],
            "endpoint_keys_present": [],
            "post": _network_snapshot(),
            "pre": _network_snapshot(),
        },
        "outcome": {
            "compiler_observation_recorded": True,
            "next_gate": verify.NEXT_GATE,
            "reason_codes": [],
            "status": verify.PASS_STATUS,
        },
        "processes": processes,
        "schema": verify.RECEIPT_SCHEMA,
        "source": {
            "clean": True,
            "contract_diff_allowlist": sorted(
                {
                    verify.D0_CONTRACT_PATH,
                    verify.CONTROL_BINDINGS["runner"][0],
                    verify.CONTROL_BINDINGS["verifier"][0],
                }
            ),
            "contract_diff_matches": True,
            "detached_head": True,
            "exact_tags": list(verify.EXPECTED_HEAD_TAGS),
            "head": "1" * 40,
            "manifest_entry_count": 3,
            "manifest_path": verify.D0_MANIFEST_PATH,
            "manifest_records_sha256": "2" * 64,
            "manifest_sha256": "3" * 64,
            "manifest_size_bytes": 123,
            "manifest_workspace_equal": True,
            "origin": verify.EXPECTED_ORIGIN,
            "parent_v4_commit": verify.PARENT_COMMIT,
            "qualification_tag_object": "5" * 40,
            "parent_v4_is_ancestor": True,
            "parent_v4_tag": verify.PARENT_TAG,
            "parent_v4_tag_object": verify.PARENT_TAG_OBJECT,
            "parent_v4_tree": verify.PARENT_TREE,
            "repository_root": REPOSITORY,
            "requested_source_tag": verify.EXPECTED_SOURCE_TAG,
            "source_tag_object": "4" * 40,
            "source_tag_points_to_head": True,
            "source_qualification": _source_qualification(
                contract_sha256=str(contract["sha256"]),
                contract_size_bytes=int(contract["size_bytes"]),
                head="1" * 40,
                source_tag_object="4" * 40,
                tree="5" * 40,
            ),
            "tree": "5" * 40,
        },
        "verification": {
            "attempt_claim_retained": True,
            "independent_verification_performed_in_receipt": False,
            "independent_verification_required": True,
            "receipt_path": f"{verify.CAMPAIGN_ROOT}/{verify.RECEIPT_NAME}",
            "receipt_sidecar_path": f"{verify.CAMPAIGN_ROOT}/{verify.SIDECAR_NAME}",
            "rerun_forbidden": True,
            "terminal_receipt_retained": True,
        },
        "version": 1,
        "worker_evidence": {
            "importer": _byte_evidence(
                f"{verify.CAMPAIGN_ROOT}/{verify.OBSERVATION_NAME}",
                importer_payload,
            ),
            "raw_receipt": _byte_evidence(
                f"{verify.CAMPAIGN_ROOT}/worker/compile/{verify.RAW_RECEIPT_NAME}",
                raw_payload,
            ),
            "tree": tree,
        },
    }


def _failed_identity_exact(
    digest: str,
    size_bytes: int,
    *,
    inode: int,
) -> dict[str, object]:
    return {
        "available": True,
        "device": 1,
        "error": None,
        "inode": inode,
        "mtime_ns": 1,
        "sha256": digest,
        "size_bytes": size_bytes,
    }


def _failed_source_records() -> list[dict[str, object]]:
    payloads = {
        "experiments/016_generic_csl_backend/layout.csl": b"synthetic layout\n",
        "experiments/016_generic_csl_backend/pe.csl": b"synthetic pe\n",
    }
    return [
        {
            "path": path,
            "sha256": hashlib.sha256(payloads[path]).hexdigest(),
            "size_bytes": len(payloads[path]),
        }
        for path in sorted(payloads)
    ]


def _failed_package_records() -> list[dict[str, object]]:
    payloads = {
        "layout.csl": b"synthetic package layout\n",
        "manifest.json": b'{"schema":"synthetic-package-v1"}\n',
        "pe.csl": b"synthetic package pe\n",
    }
    return [
        {
            "path": path,
            "sha256": hashlib.sha256(payloads[path]).hexdigest(),
            "size_bytes": len(payloads[path]),
        }
        for path in sorted(payloads)
    ]


def _failed_raw_receipt(processes: dict[str, object]) -> dict[str, object]:
    launcher_identity = _failed_identity_exact(
        verify.CSLC_SHA256,
        verify.CSLC_SIZE_BYTES,
        inode=11,
    )
    probe_identity = _failed_identity_exact(
        str(verify.VERSION_PROBE_SHA256),
        int(verify.VERSION_PROBE_SIZE_BYTES),
        inode=12,
    )
    source_records = _failed_source_records()
    package_records = _failed_package_records()
    source_closure = hashlib.sha256(_canon(source_records)).hexdigest()
    package_tree = hashlib.sha256(_canon(package_records)).hexdigest()
    manifest_record = next(
        item for item in package_records if item["path"] == "manifest.json"
    )
    output_files = [
        {
            "path": "bin/out_0_0.elf",
            "sha256": hashlib.sha256(b"ELF!").hexdigest(),
            "size_bytes": 4,
        }
    ]
    probe_path = f"{REPOSITORY}/{verify.CONTROL_BINDINGS['version_probe'][0]}"
    worker = verify.CONTROL_BINDINGS["worker"]
    return {
        "compiled_output": {
            "exists": True,
            "files": output_files,
            "integrity_error": None,
            "relative_root": "source-package/out",
            "total_bytes": 4,
            "tree_sha256": hashlib.sha256(_canon(output_files)).hexdigest(),
            "valid": True,
        },
        "compiler": {
            "compile_launcher": {
                "identity_after_compile": deepcopy(launcher_identity),
                "identity_after_probe": deepcopy(launcher_identity),
                "identity_before": deepcopy(launcher_identity),
                "requested_path": verify.CSLC_PATH,
                "resolved_path": verify.CSLC_PATH,
            },
            "version_probe": {
                "host_launcher_argv": list(verify.VERSION_PROBE_ARGV),
                "identity_after_compile": deepcopy(probe_identity),
                "identity_after_probe": deepcopy(probe_identity),
                "identity_before": deepcopy(probe_identity),
                "internal_target_path": verify.IN_SIF_DRIVER_PATH,
                "process": _projection(processes["version_probe"]),
                "requested_path": probe_path,
                "resolved_path": probe_path,
                "target_argv": [verify.IN_SIF_DRIVER_PATH, "--version"],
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
            "argv": list(verify.COMPILE_ARGV),
            "limits": deepcopy(verify.WORKER_INVOCATION_LIMITS),
            "process": _projection(processes["compile"]),
            "shell": False,
            "working_directory": "source-package",
        },
        "outcome": "compile-failed",
        "receipt_schema": verify.RAW_RECEIPT_SCHEMA,
        "receipt_version": verify.RAW_RECEIPT_VERSION,
        "source": {
            "closure_sha256": source_closure,
            "device_program_sha256": "e" * 64,
            "files": source_records,
            "image_sha256": "f" * 64,
            "package_bytes": sum(int(item["size_bytes"]) for item in package_records),
            "package_manifest_sha256": manifest_record["sha256"],
            "package_tree_sha256": package_tree,
        },
        "trust": deepcopy(verify.RAW_TRUST),
        "wrapper": {
            "path": worker[0],
            "sha256": worker[2],
            "size_bytes": worker[3],
        },
    }


def _recompute_failed_tree(tree: dict[str, object]) -> None:
    files = tree["files"]
    directories = tree["directories"]
    identity = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in files
    ]
    complete = {
        "directories": directories,
        "files": files,
        "root_mode_octal": tree["root_mode_octal"],
    }
    tree["entry_count"] = len(directories) + len(files)
    tree["total_bytes"] = sum(int(item["size_bytes"]) for item in files)
    tree["file_tree_sha256"] = hashlib.sha256(_canon(identity)).hexdigest()
    tree["complete_tree_sha256"] = hashlib.sha256(_canon(complete)).hexdigest()


def _replace_failed_raw_payload(
    receipt: dict[str, object],
    payload: bytes,
    *,
    bind_tree: bool = True,
) -> None:
    receipt["worker_evidence"]["raw_receipt"] = _byte_evidence(
        f"{verify.CAMPAIGN_ROOT}/worker/compile/{verify.RAW_RECEIPT_NAME}",
        payload,
    )
    if bind_tree:
        tree = receipt["worker_evidence"]["tree"]
        raw_record = next(
            item for item in tree["files"] if item["path"] == verify.RAW_RECEIPT_NAME
        )
        raw_record["sha256"] = hashlib.sha256(payload).hexdigest()
        raw_record["size_bytes"] = len(payload)
        _recompute_failed_tree(tree)


def _replace_failed_raw(
    receipt: dict[str, object],
    raw: dict[str, object],
    *,
    bind_tree: bool = True,
) -> None:
    _replace_failed_raw_payload(receipt, _payload(raw), bind_tree=bind_tree)


def _failed_raw(receipt: dict[str, object]) -> dict[str, object]:
    payload = base64.b64decode(
        receipt["worker_evidence"]["raw_receipt"]["bytes_base64"],
        validate=True,
    )
    return json.loads(payload)


def retained_compile_failure_receipt() -> dict[str, object]:
    receipt = passing_receipt()
    receipt["processes"]["compile"]["exit_status"] = 1
    receipt["processes"]["compile"]["stderr"] = _stream(
        b"synthetic compiler diagnostic\n"
    )
    raw = _failed_raw_receipt(receipt["processes"])
    raw_payload = _payload(raw)
    receipt["worker_evidence"] = {
        "importer": None,
        "raw_receipt": _byte_evidence(
            f"{verify.CAMPAIGN_ROOT}/worker/compile/{verify.RAW_RECEIPT_NAME}",
            raw_payload,
        ),
        "tree": _tree(raw_payload, _failed_package_records()),
    }
    receipt["errors"] = [
        {
            "code": "compiler-observation-failed",
            "message": "development compiler returned a retained compile failure",
            "step": "worker",
        }
    ]
    receipt["outcome"] = {
        "compiler_observation_recorded": False,
        "next_gate": verify.NEXT_GATE,
        "reason_codes": ["compiler-observation-failed"],
        "status": verify.FAIL_STATUS,
    }
    return receipt


def _accepted(value: dict[str, object]) -> dict[str, object]:
    return verify.verify_receipt_bytes(_payload(value))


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


def _install_live_source_case(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[dict[str, object], dict[str, object]]:
    receipt = passing_receipt()
    source = receipt["source"]
    root = tmp_path.resolve()
    head = str(source["head"])
    tree = str(source["tree"])
    source_object = str(source["source_tag_object"])
    qualification_object = "6" * 40
    source["repository_root"] = str(root)
    source["qualification_tag_object"] = qualification_object

    payloads = {
        relative: f"{role} control\n".encode("ascii")
        for role, relative in verify.SOURCE_QUALIFICATION_CONTROL_PATHS.items()
    }
    controls = {
        role: {
            "path": relative,
            "sha256": hashlib.sha256(payloads[relative]).hexdigest(),
            "size_bytes": len(payloads[relative]),
        }
        for role, relative in verify.SOURCE_QUALIFICATION_CONTROL_PATHS.items()
    }
    qualification = source["source_qualification"]
    qualification["controls"] = controls
    manifest = controls["source_manifest"]
    source["manifest_sha256"] = manifest["sha256"]
    source["manifest_size_bytes"] = manifest["size_bytes"]

    pretag = qualification["pretag"]
    tagged = qualification["tagged"]
    source_values = {
        "d0-source-pretag-status": "qualified",
        "d0-source-pretag-receipt-sha256": pretag["receipt_sha256"],
        "d0-source-pretag-outer-result-sha256": pretag["outer_result_sha256"],
        "contract-sha256": controls["contract"]["sha256"],
        "source-manifest-sha256": controls["source_manifest"]["sha256"],
        "protocol-sha256": controls["protocol"]["sha256"],
        "workflow-sha256": controls["workflow"]["sha256"],
        "pretag-workflow-sha256": controls["pretag_workflow"]["sha256"],
        "parent-g1s-v4-tag-object": verify.PARENT_TAG_OBJECT,
        "parent-g1s-v4-commit": verify.PARENT_COMMIT,
        "parent-g1s-v4-tree": verify.PARENT_TREE,
        "pretag-run-id": str(pretag["run_id"]),
        "pretag-run-attempt": str(pretag["run_attempt"]),
        "pretag-job-id": str(pretag["job_id"]),
    }
    for artifact in pretag["artifacts"]:
        prefix = f"pretag-artifact-replica-{artifact['replica']}-"
        source_values.update(
            {
                prefix + "id": str(artifact["id"]),
                prefix + "name": artifact["name"],
                prefix + "digest": artifact["digest"],
                prefix + "size-bytes": str(artifact["size_bytes"]),
            }
        )
    tagged_artifact = tagged["artifact"]
    qualification_values = {
        "d0-source-tagged-status": "qualified",
        "source-tag-object": source_object,
        "source-tag-commit": head,
        "source-tag-tree": tree,
        "tagged-source-receipt-sha256": tagged["receipt_sha256"],
        "tagged-source-outer-result-sha256": tagged["outer_result_sha256"],
        "tagged-run-id": str(tagged["run_id"]),
        "tagged-run-attempt": str(tagged["run_attempt"]),
        "tagged-job-id": str(tagged["job_id"]),
        "tagged-artifact-id": str(tagged_artifact["id"]),
        "tagged-artifact-name": tagged_artifact["name"],
        "tagged-artifact-digest": tagged_artifact["digest"],
        "tagged-artifact-size-bytes": str(tagged_artifact["size_bytes"]),
    }
    state: dict[str, object] = {
        "absent_qualification": False,
        "control_reads": [],
        "payloads": payloads,
        "qualification_fields": [
            (key, qualification_values[key]) for key in verify.QUALIFICATION_TAG_FIELDS
        ],
        "source_fields": [
            (key, source_values[key]) for key in verify.SOURCE_TAG_FIELDS
        ],
        "tag_reads": [],
        "tags": list(verify.EXPECTED_HEAD_TAGS),
    }

    def fake_git(
        _root: Path,
        *arguments: str,
        allowed: tuple[int, ...] = (0,),
    ) -> tuple[int, str]:
        del allowed
        if arguments == ("rev-parse", "HEAD"):
            return 0, head + "\n"
        if arguments == ("rev-parse", "HEAD^{tree}"):
            return 0, tree + "\n"
        if arguments == ("status", "--porcelain=v1", "--untracked-files=all"):
            return 0, ""
        if arguments == ("symbolic-ref", "-q", "HEAD"):
            return 1, ""
        if arguments == ("remote", "get-url", "origin"):
            return 0, verify.EXPECTED_ORIGIN + "\n"
        for tag_name, tag_object in (
            (verify.EXPECTED_QUALIFICATION_TAG, qualification_object),
            (verify.EXPECTED_SOURCE_TAG, source_object),
        ):
            if arguments == ("rev-parse", f"refs/tags/{tag_name}"):
                if (
                    tag_name == verify.EXPECTED_QUALIFICATION_TAG
                    and state["absent_qualification"]
                ):
                    return 128, ""
                return 0, tag_object + "\n"
            if arguments == ("rev-parse", f"{tag_name}^{{commit}}"):
                return 0, head + "\n"
            if arguments == ("cat-file", "-t", tag_object):
                return 0, "tag\n"
            if arguments == ("cat-file", "tag", tag_object):
                state["tag_reads"].append(tag_name)
                fields = state[
                    "qualification_fields"
                    if tag_name == verify.EXPECTED_QUALIFICATION_TAG
                    else "source_fields"
                ]
                return 0, _render_tag(tag_name, head, fields)
        if arguments == ("tag", "--points-at", head):
            return 0, "".join(f"{tag}\n" for tag in state["tags"])
        if arguments == (
            "merge-base",
            "--is-ancestor",
            verify.PARENT_COMMIT,
            head,
        ):
            return 0, ""
        if arguments == (
            "diff",
            "--name-only",
            f"{verify.PARENT_COMMIT}..{head}",
        ):
            return 0, "".join(f"{path}\n" for path in source["contract_diff_allowlist"])
        raise AssertionError(arguments)

    def fake_read(path: Path, _maximum: int) -> tuple[bytes, str]:
        relative = path.relative_to(root).as_posix()
        state["control_reads"].append(relative)
        return state["payloads"][relative], "0644"

    monkeypatch.setattr(verify, "_git", fake_git)
    monkeypatch.setattr(verify, "_read_regular", fake_read)
    monkeypatch.setattr(verify, "_verify_manifest", lambda *_args: None)
    return receipt, state


def test_independent_verifier_imports_no_producer_or_contract() -> None:
    tree = ast.parse(VERIFY_PATH.read_text(encoding="utf-8"))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    } | {
        node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
    }
    forbidden = {
        "d0_contract",
        "compile_development",
        "observe_compile_v2",
        "compiler_facts_v2",
        "run_exp016_d0_compiler_observation",
    }
    assert not any(any(name in item for name in forbidden) for item in imported)


def test_pure_bytes_pass_is_exact_and_nonadvancing() -> None:
    result = _accepted(passing_receipt())
    assert set(result) == {
        "advances_to_f0",
        "authority",
        "compiler_observation_recorded",
        "receipt_sha256",
        "receipt_status",
        "same_host_live_checks_performed",
        "schema",
        "status",
        "verification_mode",
        "version",
    }
    assert result["advances_to_f0"] is False
    assert result["compiler_observation_recorded"] is False
    assert result["receipt_status"] == verify.PASS_STATUS
    assert result["same_host_live_checks_performed"] is False
    assert result["status"] == verify.VERIFIED_STRUCTURAL_PASS_STATUS
    assert result["verification_mode"] == verify.RECEIPT_BYTES_MODE
    assert result["authority"]["compiler_observation"] is True
    assert {
        value
        for key, value in result["authority"].items()
        if key != "compiler_observation"
    } == {False}
    assert result["version"] == 1


def test_independent_passing_fixture_satisfies_pure_contract() -> None:
    contract = importlib.import_module(
        "experiments.016_generic_csl_backend.d0_contract"
    )
    contract.validate_pass_receipt(deepcopy(passing_receipt()))


def test_validation_is_idempotent_and_does_not_mutate() -> None:
    receipt = passing_receipt()
    before = deepcopy(receipt)
    assert verify.validate_receipt(receipt) is True
    assert verify.validate_receipt(receipt) is True
    assert receipt == before


@pytest.mark.parametrize("field", sorted(verify.AUTHORITY))
def test_authority_closure_is_exact(field: str) -> None:
    receipt = passing_receipt()
    receipt["authority"][field] = not receipt["authority"][field]
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


@pytest.mark.parametrize(
    ("section", "field", "replacement"),
    [
        ("source", "parent_v4_commit", "0" * 40),
        ("source", "manifest_path", "../escape"),
        ("source", "source_tag_points_to_head", False),
        ("g1s_evidence", "qualified", False),
        ("g1l_evidence", "sidecar_sha256", "0" * 64),
        ("host", "hostname", "different-host"),
    ],
)
def test_parent_gate_and_source_bindings_are_exact(
    section: str, field: str, replacement: object
) -> None:
    receipt = passing_receipt()
    receipt[section][field] = replacement
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


def test_parent_and_final_g1s_are_independently_bound() -> None:
    for path in (
        ("parent_source_qualification", "source_gate_receipt_sha256"),
        ("final_tagged_replica", "receipt_sha256"),
        ("final_tagged_replica", "artifact_digest"),
    ):
        receipt = passing_receipt()
        receipt["g1s_evidence"][path[0]][path[1]] = "0" * 64
        with pytest.raises(verify.D0ReceiptVerificationError):
            _accepted(receipt)


@pytest.mark.parametrize(
    "mutator",
    [
        lambda value: value["source"].__setitem__(
            "exact_tags",
            [verify.EXPECTED_SOURCE_TAG],
        ),
        lambda value: value["source"].__setitem__(
            "qualification_tag_object",
            "0" * 39,
        ),
        lambda value: value["source"]["source_qualification"].__setitem__(
            "causal_chain_complete",
            False,
        ),
        lambda value: value["source"]["source_qualification"]["controls"][
            "contract"
        ].__setitem__("sha256", "0" * 64),
        lambda value: value["source"]["source_qualification"]["controls"][
            "source_manifest"
        ].__setitem__("size_bytes", 124),
        lambda value: value["source"]["source_qualification"]["pretag"][
            "artifacts"
        ].reverse(),
        lambda value: value["source"]["source_qualification"]["pretag"]["artifacts"][
            2
        ].__setitem__("id", 301),
        lambda value: value["source"]["source_qualification"]["pretag"].__setitem__(
            "designated_replica",
            2,
        ),
        lambda value: value["source"]["source_qualification"]["tagged"].__setitem__(
            "source_tag_tree",
            "0" * 40,
        ),
        lambda value: value["source"]["source_qualification"]["tagged"][
            "artifact"
        ].__setitem__("name", "forged"),
    ],
)
def test_two_tag_source_qualification_is_exact_and_cross_bound(mutator) -> None:
    receipt = passing_receipt()
    mutator(receipt)
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


@pytest.mark.parametrize(
    ("role", "field", "replacement"),
    [
        ("worker", "sha256", "0" * 64),
        ("parser", "size_bytes", 1),
        ("version_probe", "mode_octal", "0775"),
        ("g1l_verifier", "path", "../verifier"),
    ],
)
def test_control_identities_fail_closed(
    role: str, field: str, replacement: object
) -> None:
    receipt = passing_receipt()
    receipt["controls"][role][field] = replacement
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


def test_receipt_contract_and_manifest_builder_bindings_are_exact() -> None:
    assert verify.CONTROL_BINDINGS["receipt_contract_module"] == (
        "experiments/016_generic_csl_backend/d0_contract.py",
        "0644",
        None,
        None,
    )
    assert verify.CONTROL_BINDINGS["source_manifest_builder"] == (
        "tools/build_exp016_g1_source_manifest.py",
        "0644",
        "95f6351f34ee305d29d733a9dc1277d89191dd561bbf7f62ccc55acbd6a6f67c",
        14_914,
    )
    receipt = passing_receipt()
    receipt["controls"]["source_manifest_builder"]["sha256"] = "0" * 64
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)
    receipt = passing_receipt()
    receipt["controls"]["receipt_contract_module"]["sha256"] = "f" * 64
    result = _accepted(receipt)
    assert result["advances_to_f0"] is False
    assert result["verification_mode"] == verify.RECEIPT_BYTES_MODE


def test_literal_environment_and_endpoint_absence_are_exact() -> None:
    for mutate in ("inherit", "endpoint", "digest"):
        receipt = passing_receipt()
        if mutate == "inherit":
            receipt["environment"]["literal"]["PATH"] = "/usr/bin"
        elif mutate == "endpoint":
            receipt["network"]["endpoint_keys_present"] = ["CMADDR"]
        else:
            receipt["environment"]["sha256"] = "0" * 64
        with pytest.raises(verify.D0ReceiptVerificationError):
            _accepted(receipt)


@pytest.mark.parametrize(
    ("path", "replacement"),
    [
        (("exclusivity", "cleanup_verified"), False),
        (("exclusivity", "lock", "shared_across_campaigns"), False),
        (("exclusivity", "monitor", "interval_milliseconds"), 100),
        (("exclusivity", "monitor", "anomalies"), ["cslc"]),
    ],
)
def test_exclusivity_lock_monitor_and_cleanup_are_required(
    path: tuple[str, ...], replacement: object
) -> None:
    receipt = passing_receipt()
    target = receipt
    for component in path[:-1]:
        target = target[component]
    target[path[-1]] = replacement
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


def test_external_tcb_modes_hashes_and_pre_post_equality_are_exact() -> None:
    for mutation in ("mode", "hash", "post"):
        receipt = passing_receipt()
        if mutation == "mode":
            receipt["external_tcb"]["pre"][0]["mode_octal"] = "0775"
        elif mutation == "hash":
            receipt["external_tcb"]["pre"][3]["sha256"] = "0" * 64
        else:
            receipt["external_tcb"]["post"].pop()
        with pytest.raises(verify.D0ReceiptVerificationError):
            _accepted(receipt)


@pytest.mark.parametrize(
    ("process", "field", "replacement"),
    [
        ("version_probe", "argv", ["cslc", "--version"]),
        ("compile", "executable", "/forged/cslc"),
        ("compile", "timed_out", True),
        ("compile", "capture_complete", False),
    ],
)
def test_exactly_one_probe_and_one_compile_are_clean(
    process: str, field: str, replacement: object
) -> None:
    receipt = passing_receipt()
    receipt["processes"][process][field] = replacement
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)
    receipt = passing_receipt()
    receipt["processes"]["extra"] = deepcopy(receipt["processes"]["compile"])
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


def test_truncated_process_stream_cannot_pass() -> None:
    receipt = passing_receipt()
    stream = receipt["processes"]["compile"]["stdout"]
    stream["total_bytes"] += 1
    stream["truncated"] = True
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


def test_worker_raw_receipt_and_process_projection_are_exact() -> None:
    for mutation in ("raw-hash", "raw-trust", "projection"):
        receipt = passing_receipt()
        if mutation == "raw-hash":
            receipt["worker_evidence"]["raw_receipt"]["sha256"] = "0" * 64
        else:
            raw = json.loads(
                base64.b64decode(
                    receipt["worker_evidence"]["raw_receipt"]["bytes_base64"]
                )
            )
            if mutation == "raw-trust":
                raw["trust"]["execution_eligible"] = True
            else:
                raw["invocation"]["process"]["exit_status"] = 2
            raw_payload = _payload(raw)
            receipt["worker_evidence"]["raw_receipt"] = _byte_evidence(
                f"{verify.CAMPAIGN_ROOT}/worker/compile/{verify.RAW_RECEIPT_NAME}",
                raw_payload,
            )
        with pytest.raises(verify.D0ReceiptVerificationError):
            _accepted(receipt)


def test_importer_facts_never_grant_eligibility() -> None:
    receipt = passing_receipt()
    importer = json.loads(
        base64.b64decode(receipt["worker_evidence"]["importer"]["bytes_base64"])
    )
    importer["compiler_fact_import"]["execution_eligible"] = True
    payload = _payload(importer)
    receipt["worker_evidence"]["importer"] = _byte_evidence(
        f"{verify.CAMPAIGN_ROOT}/{verify.OBSERVATION_NAME}", payload
    )
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


def test_worker_tree_rejects_extra_or_mutated_files() -> None:
    for mutation in ("extra", "digest", "mode"):
        receipt = passing_receipt()
        tree = receipt["worker_evidence"]["tree"]
        if mutation == "extra":
            tree["files"].append(
                {
                    "mode_octal": "0644",
                    "path": "zzz-extra",
                    "sha256": hashlib.sha256(b"x").hexdigest(),
                    "size_bytes": 1,
                }
            )
        elif mutation == "digest":
            tree["files"][0]["sha256"] = "0" * 64
        else:
            tree["files"][0]["mode_octal"] = "0666"
        with pytest.raises(verify.D0ReceiptVerificationError):
            _accepted(receipt)


def test_strict_duplicate_free_canonical_json_plus_lf() -> None:
    payload = _payload(passing_receipt())
    verify.load_receipt_bytes(payload)
    for hostile in (
        payload[:-1],
        payload + b"\n",
        payload.replace(b'"version":1', b'"version":1.0', 1),
        payload.replace(b'"version":1', b'"version":1,"version":1', 1),
        b" " + payload,
    ):
        with pytest.raises(verify.D0ReceiptVerificationError):
            verify.load_receipt_bytes(hostile)


def test_exact_top_level_key_closure() -> None:
    receipt = passing_receipt()
    receipt["forged"] = True
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)
    receipt = passing_receipt()
    del receipt["network"]
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


def test_retained_failure_is_valid_nonadvancing_and_prefix_only() -> None:
    receipt = passing_receipt()
    for name in verify._FAILURE_PREFIX:
        receipt[name] = None
    receipt["errors"] = [{"code": "preflight-failed", "message": "x", "step": "source"}]
    receipt["outcome"] = {
        "compiler_observation_recorded": False,
        "next_gate": verify.NEXT_GATE,
        "reason_codes": ["preflight-failed"],
        "status": verify.FAIL_STATUS,
    }
    result = _accepted(receipt)
    assert result["advances_to_f0"] is False
    assert result["same_host_live_checks_performed"] is False
    assert result["status"] == verify.VERIFIED_FAILURE_STATUS
    assert result["verification_mode"] == verify.RECEIPT_BYTES_MODE
    assert result["receipt_status"] == verify.FAIL_STATUS
    receipt = passing_receipt()
    receipt["contract"] = None
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


def test_deep_retained_compile_failure_is_valid_nonadvancing() -> None:
    result = _accepted(retained_compile_failure_receipt())
    assert result["advances_to_f0"] is False
    assert result["compiler_observation_recorded"] is False
    assert result["status"] == verify.VERIFIED_FAILURE_STATUS


@pytest.mark.parametrize(
    "mutation",
    (
        "missing-compile-process",
        "extra-process",
        "importer-nonnull",
        "raw-noncanonical",
        "raw-extra-key",
        "raw-schema",
        "raw-version",
        "raw-outcome",
        "raw-trust",
        "raw-wrapper",
        "raw-argv",
        "raw-limits",
        "compile-zero-exit",
        "compile-negative-exit",
        "compile-capture-incomplete",
        "compile-stream-truncated",
        "compile-timeout",
        "compile-output-limit",
        "compile-interruption",
        "compile-group-termination",
        "probe-nonzero",
        "probe-stdout-drift",
        "probe-stderr-nonempty",
        "compile-projection",
        "probe-projection",
        "raw-tree-binding",
        "raw-receipt-mode",
        "compiler-identity-changed",
        "probe-identity-changed",
        "source-integrity-false",
        "package-integrity-false",
        "package-integrity-error",
        "source-digest-crossbind",
        "package-digest-crossbind",
        "source-record-content",
        "source-record-fields",
        "source-record-duplicate",
        "source-record-unsafe",
        "source-record-order",
        "source-closure",
        "package-tree-content",
        "package-tree-hash",
        "package-bytes",
        "package-manifest",
        "package-manifest-missing",
        "package-tree-duplicate",
        "package-tree-unsafe",
        "package-tree-order",
        "output-status",
        "output-file-binding",
        "output-total",
        "output-tree-sha",
        "output-tree-file",
        "terminal-reason",
        "terminal-error-code",
    ),
)
def test_deep_retained_compile_failure_mutations_fail_closed(
    mutation: str,
) -> None:
    receipt = retained_compile_failure_receipt()
    raw = _failed_raw(receipt)
    replace_raw = False

    if mutation == "missing-compile-process":
        del receipt["processes"]["compile"]
    elif mutation == "extra-process":
        receipt["processes"]["extra"] = deepcopy(receipt["processes"]["version_probe"])
    elif mutation == "importer-nonnull":
        receipt["worker_evidence"]["importer"] = deepcopy(
            receipt["worker_evidence"]["raw_receipt"]
        )
    elif mutation == "raw-noncanonical":
        payload = json.dumps(raw, indent=2, sort_keys=True).encode("ascii") + b"\n"
        _replace_failed_raw_payload(receipt, payload)
    elif mutation == "raw-extra-key":
        raw["extra"] = False
        replace_raw = True
    elif mutation == "raw-schema":
        raw["receipt_schema"] = "wrong"
        replace_raw = True
    elif mutation == "raw-version":
        raw["receipt_version"] = 2
        replace_raw = True
    elif mutation == "raw-outcome":
        raw["outcome"] = "compile-succeeded-development-only"
        replace_raw = True
    elif mutation == "raw-trust":
        raw["trust"]["execution_eligible"] = True
        replace_raw = True
    elif mutation == "raw-wrapper":
        raw["wrapper"]["sha256"] = "0" * 64
        replace_raw = True
    elif mutation == "raw-argv":
        raw["invocation"]["argv"] = ["cslc", "./other.csl"]
        replace_raw = True
    elif mutation == "raw-limits":
        raw["invocation"]["limits"]["timeout_seconds"] = 61
        replace_raw = True
    elif mutation in {"compile-zero-exit", "compile-negative-exit"}:
        receipt["processes"]["compile"]["exit_status"] = (
            0 if mutation == "compile-zero-exit" else -1
        )
        raw["invocation"]["process"] = _projection(receipt["processes"]["compile"])
        replace_raw = True
    elif mutation == "compile-capture-incomplete":
        receipt["processes"]["compile"]["capture_complete"] = False
        raw["invocation"]["process"] = _projection(receipt["processes"]["compile"])
        replace_raw = True
    elif mutation == "compile-stream-truncated":
        stream = receipt["processes"]["compile"]["stderr"]
        stream["total_bytes"] = int(stream["captured_bytes"]) + 1
        stream["truncated"] = True
        raw["invocation"]["process"] = _projection(receipt["processes"]["compile"])
        replace_raw = True
    elif mutation in {"compile-timeout", "compile-output-limit"}:
        field = (
            "timed_out" if mutation == "compile-timeout" else "output_limit_exceeded"
        )
        receipt["processes"]["compile"][field] = True
        raw["invocation"]["process"] = _projection(receipt["processes"]["compile"])
        replace_raw = True
    elif mutation == "compile-interruption":
        receipt["processes"]["compile"]["interruption_signal"] = 15
    elif mutation == "compile-group-termination":
        receipt["processes"]["compile"]["group_termination_attempted"] = True
        receipt["processes"]["compile"]["group_termination_result"] = "terminated"
        raw["invocation"]["process"] = _projection(receipt["processes"]["compile"])
        replace_raw = True
    elif mutation in {"probe-nonzero", "probe-stdout-drift", "probe-stderr-nonempty"}:
        probe = receipt["processes"]["version_probe"]
        if mutation == "probe-nonzero":
            probe["exit_status"] = 1
        elif mutation == "probe-stdout-drift":
            probe["stdout"] = _stream(b"wrong version\n")
        else:
            probe["stderr"] = _stream(b"unexpected\n")
        raw["compiler"]["version_probe"]["process"] = _projection(probe)
        replace_raw = True
    elif mutation == "compile-projection":
        raw["invocation"]["process"]["duration_ns"] = 2
        replace_raw = True
    elif mutation == "probe-projection":
        raw["compiler"]["version_probe"]["process"]["duration_ns"] = 2
        replace_raw = True
    elif mutation == "raw-tree-binding":
        raw["host"]["mutated"] = True
        _replace_failed_raw(receipt, raw, bind_tree=False)
    elif mutation == "raw-receipt-mode":
        receipt["worker_evidence"]["tree"]["files"][0]["mode_octal"] = "0644"
        _recompute_failed_tree(receipt["worker_evidence"]["tree"])
    elif mutation == "compiler-identity-changed":
        raw["compiler"]["compile_launcher"]["identity_after_compile"]["inode"] = 99
        replace_raw = True
    elif mutation == "probe-identity-changed":
        raw["compiler"]["version_probe"]["identity_after_compile"]["inode"] = 99
        replace_raw = True
    elif mutation == "source-integrity-false":
        raw["integrity"]["source_unchanged"] = False
        replace_raw = True
    elif mutation == "package-integrity-false":
        raw["integrity"]["source_package_unchanged"] = False
        replace_raw = True
    elif mutation == "package-integrity-error":
        raw["integrity"]["package_integrity_error"] = "retained error"
        replace_raw = True
    elif mutation == "source-digest-crossbind":
        raw["integrity"]["source_closure_sha256_after"] = "0" * 64
        replace_raw = True
    elif mutation == "package-digest-crossbind":
        raw["integrity"]["package_tree_sha256_after"] = "0" * 64
        replace_raw = True
    elif mutation == "source-record-content":
        raw["source"]["files"][0]["sha256"] = "0" * 64
        replace_raw = True
    elif mutation == "source-record-fields":
        raw["source"]["files"][0]["mode_octal"] = "0644"
        replace_raw = True
    elif mutation in {
        "source-record-duplicate",
        "source-record-unsafe",
        "source-record-order",
    }:
        files = raw["source"]["files"]
        if mutation == "source-record-duplicate":
            files.append(deepcopy(files[0]))
        elif mutation == "source-record-unsafe":
            files[0]["path"] = "../unsafe.csl"
        else:
            files.reverse()
        source_sha256 = hashlib.sha256(_canon(files)).hexdigest()
        raw["source"]["closure_sha256"] = source_sha256
        raw["integrity"]["source_closure_sha256_after"] = source_sha256
        replace_raw = True
    elif mutation == "source-closure":
        raw["source"]["closure_sha256"] = "0" * 64
        raw["integrity"]["source_closure_sha256_after"] = "0" * 64
        replace_raw = True
    elif mutation == "package-tree-content":
        tree = receipt["worker_evidence"]["tree"]
        record = next(
            item
            for item in tree["files"]
            if item["path"] == "source-package/layout.csl"
        )
        record["sha256"] = "0" * 64
        _recompute_failed_tree(tree)
    elif mutation == "package-tree-hash":
        raw["source"]["package_tree_sha256"] = "0" * 64
        raw["integrity"]["package_tree_sha256_after"] = "0" * 64
        replace_raw = True
    elif mutation == "package-bytes":
        raw["source"]["package_bytes"] += 1
        replace_raw = True
    elif mutation == "package-manifest":
        raw["source"]["package_manifest_sha256"] = "0" * 64
        replace_raw = True
    elif mutation == "package-manifest-missing":
        tree = receipt["worker_evidence"]["tree"]
        tree["files"] = [
            item
            for item in tree["files"]
            if item["path"] != "source-package/manifest.json"
        ]
        _recompute_failed_tree(tree)
        package_records = [
            {
                "path": item["path"][len("source-package/") :],
                "sha256": item["sha256"],
                "size_bytes": item["size_bytes"],
            }
            for item in tree["files"]
            if item["path"].startswith("source-package/")
            and not item["path"].startswith("source-package/out/")
        ]
        package_tree_sha256 = hashlib.sha256(_canon(package_records)).hexdigest()
        raw["source"]["package_tree_sha256"] = package_tree_sha256
        raw["integrity"]["package_tree_sha256_after"] = package_tree_sha256
        raw["source"]["package_bytes"] = sum(
            int(item["size_bytes"]) for item in package_records
        )
        replace_raw = True
    elif mutation == "package-tree-duplicate":
        tree = receipt["worker_evidence"]["tree"]
        record = next(
            item
            for item in tree["files"]
            if item["path"] == "source-package/layout.csl"
        )
        tree["files"].append(deepcopy(record))
        tree["files"].sort(key=lambda item: item["path"])
        _recompute_failed_tree(tree)
    elif mutation == "package-tree-unsafe":
        tree = receipt["worker_evidence"]["tree"]
        record = next(
            item
            for item in tree["files"]
            if item["path"] == "source-package/layout.csl"
        )
        record["path"] = "source-package/../unsafe.csl"
        tree["files"].sort(key=lambda item: item["path"])
        _recompute_failed_tree(tree)
    elif mutation == "package-tree-order":
        tree = receipt["worker_evidence"]["tree"]
        tree["files"].reverse()
        _recompute_failed_tree(tree)
    elif mutation == "output-status":
        raw["compiled_output"]["valid"] = False
        replace_raw = True
    elif mutation == "output-file-binding":
        raw["compiled_output"]["files"][0]["sha256"] = "0" * 64
        replace_raw = True
    elif mutation == "output-total":
        raw["compiled_output"]["total_bytes"] = 5
        replace_raw = True
    elif mutation == "output-tree-sha":
        raw["compiled_output"]["tree_sha256"] = "0" * 64
        replace_raw = True
    elif mutation == "output-tree-file":
        tree = receipt["worker_evidence"]["tree"]
        tree["files"].append(
            {
                "mode_octal": "0644",
                "path": "source-package/out/extra.bin",
                "sha256": hashlib.sha256(b"x").hexdigest(),
                "size_bytes": 1,
            }
        )
        tree["files"].sort(key=lambda item: str(item["path"]))
        _recompute_failed_tree(tree)
    elif mutation == "terminal-reason":
        receipt["outcome"]["reason_codes"] = ["other-failure"]
    elif mutation == "terminal-error-code":
        receipt["errors"][0]["code"] = "other-failure"
    else:
        raise AssertionError(f"unhandled mutation: {mutation}")

    if replace_raw:
        _replace_failed_raw(receipt, raw)
    with pytest.raises(verify.D0ReceiptVerificationError):
        _accepted(receipt)


def test_pure_verifier_never_executes_process(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("pure verification executed a process")

    monkeypatch.setattr(verify.subprocess, "run", forbidden)
    result = _accepted(passing_receipt())
    assert result["advances_to_f0"] is False
    assert result["same_host_live_checks_performed"] is False


def test_exact_sidecar_and_nonsymlink_receipt(tmp_path: Path) -> None:
    payload = _payload(passing_receipt())
    receipt = tmp_path / verify.RECEIPT_NAME
    sidecar = tmp_path / verify.SIDECAR_NAME
    receipt.write_bytes(payload)
    sidecar.write_bytes(
        f"{hashlib.sha256(payload).hexdigest()}  {verify.RECEIPT_NAME}\n".encode()
    )
    result = verify.verify_receipt_artifacts(receipt, sidecar, same_host=False)
    assert result["advances_to_f0"] is False
    assert result["same_host_live_checks_performed"] is False
    assert result["status"] == verify.VERIFIED_STRUCTURAL_PASS_STATUS
    assert result["verification_mode"] == verify.OFFLINE_ARTIFACTS_MODE
    sidecar.write_text("0" * 64 + f"  {verify.RECEIPT_NAME}\n", encoding="ascii")
    with pytest.raises(verify.D0ReceiptVerificationError):
        verify.verify_receipt_artifacts(receipt, sidecar, same_host=False)
    link = tmp_path / "linked.json"
    try:
        link.symlink_to(receipt)
    except OSError:
        pytest.skip("symlink unavailable")
    with pytest.raises(verify.D0ReceiptVerificationError):
        verify.verify_receipt_path(link)


def test_live_inventory_detects_retained_tree_change(tmp_path: Path) -> None:
    root = tmp_path / "compile"
    root.mkdir(mode=0o700)
    (root / "one").write_bytes(b"1")
    first = verify._inventory_tree(root)
    (root / "extra").write_bytes(b"2")
    second = verify._inventory_tree(root)
    assert first != second
    assert first["complete_tree_sha256"] != second["complete_tree_sha256"]


def test_live_source_reconstructs_both_tags_and_all_five_controls(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    receipt, state = _install_live_source_case(tmp_path, monkeypatch)
    verify._verify_source(receipt)
    assert state["tag_reads"] == [
        verify.EXPECTED_SOURCE_TAG,
        verify.EXPECTED_QUALIFICATION_TAG,
    ]
    assert state["control_reads"] == list(
        verify.SOURCE_QUALIFICATION_CONTROL_PATHS.values()
    )


@pytest.mark.parametrize(
    "mutation",
    [
        "live-tags-differ",
        "absent-qualification-tag",
        "reordered-qualification-message",
        "mutated-control",
    ],
)
def test_live_two_tag_or_control_divergence_fails_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    receipt, state = _install_live_source_case(tmp_path, monkeypatch)
    if mutation == "live-tags-differ":
        state["tags"] = [verify.EXPECTED_SOURCE_TAG]
    elif mutation == "absent-qualification-tag":
        state["absent_qualification"] = True
    elif mutation == "reordered-qualification-message":
        fields = state["qualification_fields"]
        fields[0], fields[1] = fields[1], fields[0]
    else:
        protocol_path = verify.SOURCE_QUALIFICATION_CONTROL_PATHS["protocol"]
        state["payloads"][protocol_path] += b"mutated\n"
    with pytest.raises(verify.D0ReceiptVerificationError):
        verify._verify_source(receipt)


def test_same_host_live_checks_are_the_only_path_to_advancement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _payload(passing_receipt())
    receipt = tmp_path / verify.RECEIPT_NAME
    sidecar = tmp_path / verify.SIDECAR_NAME
    receipt.write_bytes(payload)
    sidecar.write_bytes(
        f"{hashlib.sha256(payload).hexdigest()}  {verify.RECEIPT_NAME}\n".encode()
    )
    calls: list[Path] = []

    def successful_live_check(
        checked_receipt: dict[str, object], checked_path: Path
    ) -> None:
        assert checked_receipt["outcome"]["status"] == verify.PASS_STATUS
        calls.append(checked_path)

    monkeypatch.setattr(verify, "_verify_same_host", successful_live_check)
    result = verify.verify_receipt_artifacts(receipt, sidecar, same_host=True)
    assert calls == [receipt]
    assert result["advances_to_f0"] is True
    assert result["compiler_observation_recorded"] is True
    assert result["same_host_live_checks_performed"] is True
    assert result["status"] == verify.VERIFIED_PASS_STATUS
    assert result["verification_mode"] == verify.SAME_HOST_LIVE_MODE


def test_cli_offline_pass_exits_one_with_exact_nonadvancing_status(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    payload = _payload(passing_receipt())
    receipt = tmp_path / verify.RECEIPT_NAME
    sidecar = tmp_path / verify.SIDECAR_NAME
    receipt.write_bytes(payload)
    sidecar.write_bytes(
        f"{hashlib.sha256(payload).hexdigest()}  {verify.RECEIPT_NAME}\n".encode()
    )
    assert (
        verify.main(
            [
                "--receipt",
                str(receipt),
                "--receipt-sha256",
                str(sidecar),
                "--offline",
            ]
        )
        == 1
    )
    output = json.loads(capsys.readouterr().out)
    assert output["advances_to_f0"] is False
    assert output["same_host_live_checks_performed"] is False
    assert output["status"] == verify.VERIFIED_STRUCTURAL_PASS_STATUS
    assert output["verification_mode"] == verify.OFFLINE_ARTIFACTS_MODE


def test_cli_live_pass_exits_zero_only_after_live_check(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = _payload(passing_receipt())
    receipt = tmp_path / verify.RECEIPT_NAME
    sidecar = tmp_path / verify.SIDECAR_NAME
    receipt.write_bytes(payload)
    sidecar.write_bytes(
        f"{hashlib.sha256(payload).hexdigest()}  {verify.RECEIPT_NAME}\n".encode()
    )
    calls = 0

    def successful_live_check(
        _checked_receipt: dict[str, object], _checked_path: Path
    ) -> None:
        nonlocal calls
        calls += 1

    monkeypatch.setattr(verify, "_verify_same_host", successful_live_check)
    assert (
        verify.main(["--receipt", str(receipt), "--receipt-sha256", str(sidecar)]) == 0
    )
    output = json.loads(capsys.readouterr().out)
    assert calls == 1
    assert output["advances_to_f0"] is True
    assert output["same_host_live_checks_performed"] is True
    assert output["status"] == verify.VERIFIED_PASS_STATUS
    assert output["verification_mode"] == verify.SAME_HOST_LIVE_MODE
