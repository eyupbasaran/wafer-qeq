"""Pure, outcome-aware Experiment016 development compile importer.

The importer accepts exactly two worker receipt outcomes:

* ``compile-succeeded-development-only`` is delegated to the v2 success
  parser, remains non-authorizing, and may contain parser-derived compiler
  facts.
* ``compile-failed`` is retained as a rejected compiler outcome only when the
  version probe, compiler identities, source package, wrapper, integrity
  claims, streams, and any partial output are exact and mutually consistent.

Failure observations never parse compiler facts and never make compiler
output eligible for execution, simulation, timing, or a scientific claim.
All input operations are bounded and read-only.  This module has no writer,
compiler, subprocess, simulator, runtime, or network path.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any


def _load_observer_v2() -> object:
    path = Path(__file__).resolve(strict=True).with_name("observe_compile_v2.py")
    module_name = "_waferqeq_experiment016_observe_compile_v2_for_v3"
    specification = importlib.util.spec_from_file_location(module_name, path)
    if specification is None or specification.loader is None:
        raise RuntimeError("cannot load sibling observe_compile_v2.py")
    module = importlib.util.module_from_spec(specification)
    sys.modules[module_name] = module
    specification.loader.exec_module(module)
    return module


v2 = _load_observer_v2()

OBSERVATION_SCHEMA = "waferqeq.experiment016.compile-observation.v3"
OBSERVATION_VERSION = 3
SUCCESS_OUTCOME = "compile-succeeded-development-only"
FAILURE_OUTCOME = "compile-failed"
CLOSED_WORKER_OUTCOMES = (SUCCESS_OUTCOME, FAILURE_OUTCOME)

RECEIPT_SCHEMA = v2.RECEIPT_SCHEMA
RECEIPT_VERSION = v2.RECEIPT_VERSION
DOCUMENTED_ARGV = v2.DOCUMENTED_ARGV
EXPECTED_TRUST = dict(v2.EXPECTED_TRUST)
CSLC_DRIVER_INTERNAL_PATH = v2.CSLC_DRIVER_INTERNAL_PATH
VERSION_PROBE_ARGUMENTS = v2.VERSION_PROBE_ARGUMENTS
EXPECTED_CSLC_VERSION_STDOUT = v2.EXPECTED_CSLC_VERSION_STDOUT
FROZEN_SOURCE_PATHS = tuple(v2.FROZEN_SOURCE_PATHS)

PACKAGED_SOURCE_BINDINGS = {
    "layout.csl": "experiments/016_generic_csl_backend/layout.csl",
    "pe.csl": "experiments/016_generic_csl_backend/pe.csl",
    "third_party/cerebras_allreduce/LICENSE": (
        "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/LICENSE"
    ),
    "third_party/cerebras_allreduce/NOTICE": (
        "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/NOTICE"
    ),
    "third_party/cerebras_allreduce/layout.csl": (
        "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/layout.csl"
    ),
    "third_party/cerebras_allreduce/pe.csl": (
        "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/pe.csl"
    ),
}

DEFAULT_MAX_STREAM_BYTES = v2.DEFAULT_MAX_STREAM_BYTES
DEFAULT_MAX_FACT_FILE_BYTES = v2.DEFAULT_MAX_FACT_FILE_BYTES
DEFAULT_MAX_TREE_ENTRIES = v2.DEFAULT_MAX_TREE_ENTRIES
DEFAULT_MAX_TREE_BYTES = v2.DEFAULT_MAX_TREE_BYTES
MAX_RECEIPT_BYTES = v2.MAX_RECEIPT_BYTES

RECORDED_ENVIRONMENT_KEYS = (
    "CEREBRAS_INSTALL_PATH",
    "CPATH",
    "CSL_SDK_PATH",
    "LD_LIBRARY_PATH",
    "LIBRARY_PATH",
    "PATH",
    "PYTHONPATH",
    "VIRTUAL_ENV",
)
ENDPOINT_ENVIRONMENT_KEYS = ("CMADDR", "CS_IP_ADDR")

AUTHORITY = {
    "compile_promotion_eligible": False,
    "compiler_facts_eligible": False,
    "compiler_output_eligible": False,
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "production_claim_eligible": False,
    "simulator_launch_authorized": False,
    "timing_eligible": False,
    "wse_launch_authorized": False,
}

INVOCATION_PROFILE = {
    "interpreter_identity_authenticated": False,
    "mode": "library-call",
    "network_used": False,
    "package_init_executed": False,
    "read_only": True,
    "subprocess_used": False,
}

_RECEIPT_KEYS = frozenset(
    {
        "compiler",
        "compiled_output",
        "host",
        "integrity",
        "invocation",
        "outcome",
        "receipt_schema",
        "receipt_version",
        "source",
        "trust",
        "wrapper",
    }
)

CompileObservationError = v2.CompileObservationError
ObservationPathError = v2.ObservationPathError
ObservationSchemaError = v2.ObservationSchemaError
_canonical_json_bytes = v2._canonical_json_bytes


def _positive_bound(value: object, *, name: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive exact integer")
    return value


def _text(value: object, *, context: str) -> str:
    if not isinstance(value, str) or not value:
        raise ObservationSchemaError(f"{context} is not nonempty text")
    return value


def snapshot_tree(
    root: str | Path,
    *,
    max_tree_entries: int = DEFAULT_MAX_TREE_ENTRIES,
    max_tree_bytes: int = DEFAULT_MAX_TREE_BYTES,
) -> dict[str, object]:
    """Return one bounded, outcome-neutral, read-only tree snapshot.

    No receipt is required and no outcome is interpreted.  Symlinks, reparse
    points, hard-linked files, changing identities, and bound overruns are
    rejected by the inherited v2 byte observer.
    """

    entries = _positive_bound(max_tree_entries, name="max_tree_entries")
    total_bytes = _positive_bound(max_tree_bytes, name="max_tree_bytes")
    return v2._inventory_tree(
        Path(root),
        max_entries=entries,
        max_total_bytes=total_bytes,
    )


def _load_worker_receipt(
    run_root: Path,
    snapshot: dict[str, object],
) -> tuple[dict[str, object], bytes]:
    payload = v2._read_snapshot_file(
        run_root,
        snapshot,
        "development-compile-receipt.json",
        max_bytes=MAX_RECEIPT_BYTES,
    )
    receipt = v2._object(
        v2._strict_json(
            payload,
            context="development compile receipt",
            canonical=True,
        ),
        context="development compile receipt",
        exact_keys=_RECEIPT_KEYS,
    )
    if (
        receipt["receipt_schema"] != RECEIPT_SCHEMA
        or receipt["receipt_version"] != RECEIPT_VERSION
        or receipt["trust"] != EXPECTED_TRUST
    ):
        raise ObservationSchemaError(
            "receipt schema, version, or nonauthority boundary differs"
        )
    outcome = receipt["outcome"]
    if outcome not in CLOSED_WORKER_OUTCOMES:
        raise ObservationSchemaError("worker outcome is outside the closed union")
    return receipt, payload


def _failed_process_observation(
    value: object,
    *,
    context: str,
    max_stream_bytes: int,
) -> tuple[dict[str, object], bytes, bytes]:
    item = v2._object(
        value,
        context=context,
        exact_keys=frozenset(
            {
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
            }
        ),
    )
    started = _text(item["started_utc"], context=f"{context}.started_utc")
    ended = _text(item["ended_utc"], context=f"{context}.ended_utc")
    exit_status = item["exit_status"]
    if (
        type(exit_status) is not int
        or exit_status <= 0
        or item["capture_complete"] is not True
        or item["group_termination_attempted"] is not False
        or item["group_termination_result"] != "not-needed"
        or item["output_limit_exceeded"] is not False
        or item["timed_out"] is not False
        or not started.endswith("Z")
        or not ended.endswith("Z")
    ):
        raise ObservationSchemaError(
            f"{context} is not a fully captured, uninterrupted nonzero process"
        )
    duration = v2._exact_int(
        item["duration_ns"],
        context=f"{context}.duration_ns",
    )
    stdout_record, stdout = v2._stream_observation(
        item["stdout"],
        context=f"{context}.stdout",
        max_stream_bytes=max_stream_bytes,
    )
    stderr_record, stderr = v2._stream_observation(
        item["stderr"],
        context=f"{context}.stderr",
        max_stream_bytes=max_stream_bytes,
    )
    return (
        {
            "capture_complete_claim": True,
            "declared_duration_ns": duration,
            "declared_ended_utc": ended,
            "declared_exit_status": exit_status,
            "declared_started_utc": started,
            "interrupted": False,
            "process_metadata_authenticated": False,
            "stderr": stderr_record,
            "stdout": stdout_record,
        },
        stdout,
        stderr,
    )


def _compiler_claims(
    value: object,
    *,
    max_stream_bytes: int,
) -> tuple[dict[str, object], dict[str, object]]:
    compiler = v2._object(
        value,
        context="receipt compiler",
        exact_keys=frozenset({"compile_launcher", "version_probe"}),
    )
    launcher = v2._object(
        compiler["compile_launcher"],
        context="receipt compiler.compile_launcher",
        exact_keys=frozenset(
            {
                "identity_after_compile",
                "identity_after_probe",
                "identity_before",
                "requested_path",
                "resolved_path",
            }
        ),
    )
    requested = _text(
        launcher["requested_path"],
        context="receipt compiler.compile_launcher.requested_path",
    )
    resolved = _text(
        launcher["resolved_path"],
        context="receipt compiler.compile_launcher.resolved_path",
    )
    launcher_identities = tuple(
        v2._compiler_identity_claim(
            launcher[name],
            context=f"receipt compiler.compile_launcher.{name}",
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    )
    if len({v2._canonical_json_bytes(item) for item in launcher_identities}) != 1:
        raise ObservationSchemaError(
            "receipt compile-launcher identity claims are not stable"
        )

    probe = v2._object(
        compiler["version_probe"],
        context="receipt compiler.version_probe",
        exact_keys=frozenset(
            {
                "host_launcher_argv",
                "identity_after_compile",
                "identity_after_probe",
                "identity_before",
                "internal_target_path",
                "process",
                "requested_path",
                "resolved_path",
                "target_argv",
            }
        ),
    )
    probe_requested = _text(
        probe["requested_path"],
        context="receipt compiler.version_probe.requested_path",
    )
    probe_resolved = _text(
        probe["resolved_path"],
        context="receipt compiler.version_probe.resolved_path",
    )
    if (
        probe["host_launcher_argv"] != ["cslc-version-probe", *VERSION_PROBE_ARGUMENTS]
        or probe["internal_target_path"] != CSLC_DRIVER_INTERNAL_PATH
        or probe["target_argv"] != [CSLC_DRIVER_INTERNAL_PATH, *VERSION_PROBE_ARGUMENTS]
    ):
        raise ObservationSchemaError("receipt version-probe contract differs")
    probe_identities = tuple(
        v2._compiler_identity_claim(
            probe[name],
            context=f"receipt compiler.version_probe.{name}",
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    )
    if len({v2._canonical_json_bytes(item) for item in probe_identities}) != 1:
        raise ObservationSchemaError(
            "receipt version-probe identity claims are not stable"
        )
    if resolved == probe_resolved or (
        launcher_identities[0]["device"],
        launcher_identities[0]["inode"],
    ) == (
        probe_identities[0]["device"],
        probe_identities[0]["inode"],
    ):
        raise ObservationSchemaError(
            "receipt compile launcher and version probe are not distinct"
        )
    version_process, version_stdout, version_stderr = v2._process_observation(
        probe["process"],
        context="receipt compiler.version_probe.process",
        max_stream_bytes=max_stream_bytes,
    )
    if version_stdout != EXPECTED_CSLC_VERSION_STDOUT or version_stderr != b"":
        raise ObservationSchemaError("receipt exact cslc version bytes differ")
    return (
        {
            "authenticated": False,
            "identity_claim": launcher_identities[0],
            "requested_path": requested,
            "resolved_path": resolved,
        },
        {
            **version_process,
            "requested_path": probe_requested,
            "resolved_path": probe_resolved,
        },
    )


def _host_claim_sha256(value: object) -> str:
    host = v2._object(
        value,
        context="receipt host",
        exact_keys=frozenset(
            {
                "compiler_child_environment",
                "endpoint_environment",
                "environment",
                "hostname",
                "platform",
                "python",
                "python_import_path",
            }
        ),
    )
    child = v2._object(
        host["compiler_child_environment"],
        context="receipt host.compiler_child_environment",
        exact_keys=frozenset({"removed_endpoint_keys"}),
    )
    if child["removed_endpoint_keys"] != list(ENDPOINT_ENVIRONMENT_KEYS):
        raise ObservationSchemaError(
            "receipt compiler-child endpoint-removal ledger differs"
        )
    endpoint = v2._object(
        host["endpoint_environment"],
        context="receipt host.endpoint_environment",
        exact_keys=frozenset(ENDPOINT_ENVIRONMENT_KEYS),
    )
    for name in ENDPOINT_ENVIRONMENT_KEYS:
        item = v2._object(
            endpoint[name],
            context=f"receipt host.endpoint_environment.{name}",
            exact_keys=frozenset({"present", "value_sha256"}),
        )
        if item["present"] is True:
            v2._sha256_text(
                item["value_sha256"],
                context=f"receipt host.endpoint_environment.{name}.value_sha256",
            )
        elif item["present"] is False and item["value_sha256"] is None:
            pass
        else:
            raise ObservationSchemaError(
                f"receipt endpoint claim is inconsistent: {name}"
            )
    environment = v2._object(
        host["environment"],
        context="receipt host.environment",
        exact_keys=frozenset(RECORDED_ENVIRONMENT_KEYS),
    )
    if any(
        value is not None and not isinstance(value, str)
        for value in environment.values()
    ):
        raise ObservationSchemaError("receipt selected environment schema differs")
    for name in ("hostname", "platform", "python"):
        _text(host[name], context=f"receipt host.{name}")
    import_path = v2._array(
        host["python_import_path"],
        context="receipt host.python_import_path",
    )
    if any(not isinstance(item, str) for item in import_path):
        raise ObservationSchemaError("receipt Python import path schema differs")
    return v2._sha256(v2._canonical_json_bytes(host))


def _historical_source_and_integrity(
    receipt: dict[str, object],
) -> tuple[
    dict[str, object],
    dict[str, object],
    dict[str, object],
    dict[str, object],
]:
    integrity = v2._object(
        receipt["integrity"],
        context="receipt integrity",
        exact_keys=frozenset(
            {
                "compiler_unchanged",
                "compiler_version_probe_unchanged",
                "package_integrity_error",
                "package_tree_sha256_after",
                "source_closure_sha256_after",
                "source_package_unchanged",
                "source_unchanged",
            }
        ),
    )
    if (
        integrity["compiler_unchanged"] is not True
        or integrity["compiler_version_probe_unchanged"] is not True
        or integrity["package_integrity_error"] is not None
        or integrity["source_package_unchanged"] is not True
        or integrity["source_unchanged"] is not True
    ):
        raise ObservationSchemaError("receipt integrity claims are not exact and clean")
    source = v2._object(
        receipt["source"],
        context="receipt source",
        exact_keys=frozenset(
            {
                "closure_sha256",
                "device_program_sha256",
                "files",
                "image_sha256",
                "package_bytes",
                "package_manifest_sha256",
                "package_tree_sha256",
            }
        ),
    )
    source_claims = v2._receipt_file_records(
        source["files"],
        context="receipt source.files",
    )
    if tuple(item["path"] for item in source_claims) != FROZEN_SOURCE_PATHS:
        raise ObservationSchemaError(
            "receipt source ledger paths differ from the frozen closure"
        )
    source_sha256 = v2._file_tree_sha256(source_claims)
    if (
        source.get("closure_sha256") != source_sha256
        or integrity.get("source_closure_sha256_after") != source_sha256
    ):
        raise ObservationSchemaError(
            "receipt frozen-source ledger is internally inconsistent"
        )
    for name in (
        "device_program_sha256",
        "image_sha256",
        "package_manifest_sha256",
        "package_tree_sha256",
    ):
        v2._sha256_text(source[name], context=f"receipt source.{name}")
    v2._exact_int(
        source["package_bytes"],
        context="receipt source.package_bytes",
        minimum=1,
    )
    wrapper = v2._object(
        receipt["wrapper"],
        context="receipt wrapper",
        exact_keys=frozenset({"path", "sha256", "size_bytes"}),
    )
    wrapper_path = "experiments/016_generic_csl_backend/compile_development.py"
    if wrapper.get("path") != wrapper_path:
        raise ObservationSchemaError("receipt wrapper path differs")
    wrapper_sha256 = v2._sha256_text(
        wrapper["sha256"],
        context="receipt wrapper.sha256",
    )
    wrapper_size = v2._exact_int(
        wrapper["size_bytes"],
        context="receipt wrapper.size_bytes",
        minimum=1,
    )
    source_claim = {
        "closure_sha256": source_sha256,
        "files": list(source_claims),
        "repository_bytes_authenticated": False,
        "self_consistent": True,
    }
    wrapper_claim = {
        "path": wrapper_path,
        "repository_bytes_authenticated": False,
        "sha256": wrapper_sha256,
        "size_bytes": wrapper_size,
    }
    return source, integrity, source_claim, wrapper_claim


def _bind_packaged_source(
    source_observation: dict[str, object],
    source_claim: dict[str, object],
) -> list[dict[str, object]]:
    static_files = source_observation["static_files"]
    source_files = source_claim["files"]
    assert isinstance(static_files, list)
    assert isinstance(source_files, list)
    package_by_path = {str(item["path"]): item for item in static_files}
    source_by_path = {str(item["path"]): item for item in source_files}
    bindings: list[dict[str, object]] = []
    for package_path, source_path in PACKAGED_SOURCE_BINDINGS.items():
        package_record = package_by_path.get(package_path)
        source_record = source_by_path.get(source_path)
        if (
            package_record is None
            or source_record is None
            or package_record["sha256"] != source_record["sha256"]
            or package_record["size_bytes"] != source_record["size_bytes"]
        ):
            raise ObservationSchemaError(
                "retained package source differs from its receipt source ledger"
            )
        bindings.append(
            {
                "package_path": package_path,
                "receipt_source_path": source_path,
                "sha256": package_record["sha256"],
                "size_bytes": package_record["size_bytes"],
                "tree_bytes_cross_bound": True,
            }
        )
    return bindings


def _partial_output_snapshot(
    snapshot: dict[str, object],
) -> dict[str, object] | None:
    directories = snapshot["directories"]
    files = snapshot["files"]
    assert isinstance(directories, list)
    assert isinstance(files, list)
    root_records = [
        item for item in directories if item["path"] == "source-package/out"
    ]
    descendants = [
        item
        for item in directories
        if str(item["path"]).startswith("source-package/out/")
    ]
    output_files = [
        item for item in files if str(item["path"]).startswith("source-package/out/")
    ]
    if not root_records:
        if (
            descendants
            or output_files
            or any(item["path"] == "source-package/out" for item in files)
        ):
            raise ObservationPathError("partial output root has an unsafe shape")
        return None
    if len(root_records) != 1:
        raise ObservationPathError("partial output root is not unique")
    prefix = len("source-package/out/")
    relative_directories = [
        {
            "mode_octal": item["mode_octal"],
            "path": str(item["path"])[prefix:],
        }
        for item in descendants
    ]
    relative_files = [
        {
            "mode_octal": item["mode_octal"],
            "path": str(item["path"])[prefix:],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in output_files
    ]
    file_identity = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in relative_files
    ]
    complete_identity = {
        "directories": relative_directories,
        "files": relative_files,
        "root_mode_octal": root_records[0]["mode_octal"],
    }
    return {
        "complete_tree_sha256": v2._sha256(v2._canonical_json_bytes(complete_identity)),
        "directories": relative_directories,
        "entry_count": len(relative_directories) + len(relative_files),
        "file_tree_sha256": v2._sha256(v2._canonical_json_bytes(file_identity)),
        "files": relative_files,
        "root_mode_octal": root_records[0]["mode_octal"],
        "total_bytes": sum(int(item["size_bytes"]) for item in relative_files),
    }


def _cross_bind_failed_output(
    value: object,
    snapshot: dict[str, object],
) -> dict[str, object]:
    output = v2._object(
        value,
        context="receipt compiled_output",
        exact_keys=frozenset(
            {
                "exists",
                "files",
                "integrity_error",
                "relative_root",
                "total_bytes",
                "tree_sha256",
                "valid",
            }
        ),
    )
    if output["relative_root"] != "source-package/out":
        raise ObservationSchemaError("receipt compiled output root differs")
    claims = v2._receipt_file_records(
        output["files"],
        context="receipt compiled_output.files",
    )
    partial = _partial_output_snapshot(snapshot)
    if partial is None:
        if (
            output["exists"] is not False
            or output["valid"] is not False
            or output["integrity_error"] != "compiled output directory is absent"
            or claims
            or output["total_bytes"] != 0
            or output["tree_sha256"] is not None
        ):
            raise ObservationSchemaError(
                "absent compiled-output claims contradict the observed tree"
            )
        return {
            "compiler_fact_import_emitted": False,
            "compiler_output_eligible": False,
            "exists": False,
            "snapshot": None,
        }
    observed = tuple(
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in partial["files"]
    )
    if (
        output["exists"] is not True
        or output["valid"] is not True
        or output["integrity_error"] is not None
        or claims != observed
        or output["tree_sha256"] != partial["file_tree_sha256"]
        or output["total_bytes"] != partial["total_bytes"]
    ):
        raise ObservationSchemaError(
            "compiled-failure output claims contradict the observed tree"
        )
    return {
        "compiler_fact_import_emitted": False,
        "compiler_output_eligible": False,
        "exists": True,
        "snapshot": partial,
    }


def _invocation(
    value: object,
    *,
    max_stream_bytes: int,
) -> tuple[dict[str, object], bytes, bytes]:
    invocation = v2._object(
        value,
        context="receipt invocation",
        exact_keys=frozenset(
            {
                "argv",
                "limits",
                "process",
                "shell",
                "working_directory",
            }
        ),
    )
    if (
        invocation["argv"] != list(DOCUMENTED_ARGV)
        or invocation["shell"] is not False
        or invocation["working_directory"] != "source-package"
    ):
        raise ObservationSchemaError("receipt compile invocation differs")
    limits = v2._object(
        invocation["limits"],
        context="receipt invocation.limits",
        exact_keys=frozenset(
            {
                "max_stream_bytes_per_stream",
                "max_tree_bytes",
                "max_tree_entries",
                "timeout_seconds",
            }
        ),
    )
    for name, item in limits.items():
        v2._exact_int(
            item,
            context=f"receipt invocation.limits.{name}",
            minimum=1,
        )
    return _failed_process_observation(
        invocation["process"],
        context="receipt invocation.process",
        max_stream_bytes=max_stream_bytes,
    )


def _importer_record() -> dict[str, object]:
    experiment_root = Path(__file__).resolve(strict=True).parent
    source, _ = v2._observe_regular_file(
        Path(__file__).resolve(strict=True),
        parent=experiment_root,
        max_bytes=DEFAULT_MAX_FACT_FILE_BYTES,
        capture=False,
    )
    return {
        "adapter_source": {
            "path": source["path"],
            "sha256": source["sha256"],
            "size_bytes": source["size_bytes"],
        },
        "external_reviewed": False,
        "externally_timestamped": False,
        "frozen": False,
        "state": "development-generated-unfrozen",
        "v2_success_parser_tcb": v2._validate_tcb_record(),
    }


def _namespace_custody() -> dict[str, object]:
    return {
        "content_treated_as_hostile": True,
        "externally_proven_private_quiescent_read_only": False,
        "path_race_closed_by_importer": False,
        "required_precondition": (
            "an external supervisor must establish private, quiescent, "
            "read-only namespace custody for an authoritative tree identity"
        ),
        "tree_identity_authoritative": False,
    }


def _compiler_outcome(outcome: str) -> dict[str, object]:
    accepted = outcome == SUCCESS_OUTCOME
    return {
        "accepted_outcome": outcome if accepted else None,
        "closed_union": list(CLOSED_WORKER_OUTCOMES),
        "compiler_accepted": accepted,
        "rejected_outcome": None if accepted else outcome,
        "worker_outcome": outcome,
    }


def _failure_observation(
    run_root: Path,
    snapshot: dict[str, object],
    receipt: dict[str, object],
    receipt_payload: bytes,
    *,
    max_stream_bytes: int,
) -> tuple[dict[str, object], dict[str, object], dict[str, object]]:
    if receipt["outcome"] != FAILURE_OUTCOME:
        raise ObservationSchemaError("failure parser received a nonfailure outcome")
    compile_process, _, _ = _invocation(
        receipt["invocation"],
        max_stream_bytes=max_stream_bytes,
    )
    compiler_claim, version_process = _compiler_claims(
        receipt["compiler"],
        max_stream_bytes=max_stream_bytes,
    )
    source, integrity, source_claim, wrapper_claim = _historical_source_and_integrity(
        receipt
    )
    source_observation = v2._source_package_observation(
        run_root,
        snapshot,
        source,
        integrity,
    )
    packaged_source_bindings = _bind_packaged_source(
        source_observation,
        source_claim,
    )
    source_observation = {
        **source_observation,
        "packaged_source_bindings": packaged_source_bindings,
        "receipt_source_claim": source_claim,
        "repository_source_authenticated": False,
    }
    output_observation = _cross_bind_failed_output(
        receipt["compiled_output"],
        snapshot,
    )
    receipt_record = {
        "compiler_claim": compiler_claim,
        "compile_process": compile_process,
        "host_claim_sha256": _host_claim_sha256(receipt["host"]),
        "receipt_identity": {
            "sha256": v2._sha256(receipt_payload),
            "size_bytes": len(receipt_payload),
        },
        "receipt_schema": RECEIPT_SCHEMA,
        "receipt_version": RECEIPT_VERSION,
        "repository_source_authenticated": False,
        "repository_wrapper_authenticated": False,
        "packaged_source_claims_match_observed_tree": True,
        "receipt_source_ledger_self_consistent": True,
        "trust_boundary": dict(AUTHORITY),
        "version_process": version_process,
        "wrapper_claim": wrapper_claim,
    }
    failure = {
        "compiler_fact_import_emitted": False,
        "compiler_output_eligible": False,
        "partial_output": output_observation,
        "reason_interpreted": False,
        "stderr_interpreted": False,
    }
    return receipt_record, source_observation, failure


def _validate_run_top_level(snapshot: dict[str, object]) -> None:
    files = snapshot["files"]
    directories = snapshot["directories"]
    assert isinstance(files, list)
    assert isinstance(directories, list)
    top_files = {str(item["path"]) for item in files if "/" not in str(item["path"])}
    top_directories = {
        str(item["path"]) for item in directories if "/" not in str(item["path"])
    }
    if top_files != {"development-compile-receipt.json"} or (
        top_directories != {"source-package"}
    ):
        raise ObservationPathError("development run top-level inventory differs")


def build_observation(
    run_root: str | Path,
    *,
    max_stream_bytes: int = DEFAULT_MAX_STREAM_BYTES,
    max_fact_file_bytes: int = DEFAULT_MAX_FACT_FILE_BYTES,
    max_tree_entries: int = DEFAULT_MAX_TREE_ENTRIES,
    max_tree_bytes: int = DEFAULT_MAX_TREE_BYTES,
) -> dict[str, object]:
    """Import one exact success/failure worker receipt without side effects."""

    stream_bound = _positive_bound(max_stream_bytes, name="max_stream_bytes")
    fact_bound = _positive_bound(
        max_fact_file_bytes,
        name="max_fact_file_bytes",
    )
    entry_bound = _positive_bound(max_tree_entries, name="max_tree_entries")
    tree_bound = _positive_bound(max_tree_bytes, name="max_tree_bytes")
    root = Path(run_root)
    resolved_root = v2._safe_directory(root)
    before = snapshot_tree(
        root,
        max_tree_entries=entry_bound,
        max_tree_bytes=tree_bound,
    )
    _validate_run_top_level(before)
    receipt, receipt_payload = _load_worker_receipt(root, before)
    outcome = str(receipt["outcome"])
    importer = _importer_record()
    bounds = {
        "max_fact_file_bytes": fact_bound,
        "max_stream_bytes": stream_bound,
        "max_tree_bytes": tree_bound,
        "max_tree_entries": entry_bound,
    }

    if outcome == SUCCESS_OUTCOME:
        delegated = v2.build_observation(
            root,
            max_stream_bytes=stream_bound,
            max_fact_file_bytes=fact_bound,
            max_tree_entries=entry_bound,
            max_tree_bytes=tree_bound,
        )
        if delegated["input_tree"] != before:
            raise ObservationPathError("success parser observed a different input tree")
        record: dict[str, object] = {
            "authority": dict(AUTHORITY),
            "checker_tcb": delegated["checker_tcb"],
            "compiler_fact_import": delegated["compiler_fact_import"],
            "compiler_outcome": _compiler_outcome(outcome),
            "importer": importer,
            "input_tree": before,
            "invocation_profile": dict(INVOCATION_PROFILE),
            "namespace_custody": delegated["namespace_custody"],
            "observation_bounds": bounds,
            "observation_schema": OBSERVATION_SCHEMA,
            "observation_status": ("accepted-compiler-success-development-observation"),
            "observation_version": OBSERVATION_VERSION,
            "receipt": delegated["receipt"],
            "source_package": delegated["source_package"],
            "unknown_or_unverified": [
                *delegated["unknown_or_unverified"],
                "the v3 outcome adapter is neither externally reviewed nor frozen",
            ],
        }
    elif outcome == FAILURE_OUTCOME:
        receipt_record, source, failure = _failure_observation(
            root,
            before,
            receipt,
            receipt_payload,
            max_stream_bytes=stream_bound,
        )
        record = {
            "authority": dict(AUTHORITY),
            "compile_failure": failure,
            "compiler_outcome": _compiler_outcome(outcome),
            "importer": importer,
            "input_tree": before,
            "invocation_profile": dict(INVOCATION_PROFILE),
            "namespace_custody": _namespace_custody(),
            "observation_bounds": bounds,
            "observation_schema": OBSERVATION_SCHEMA,
            "observation_status": "retained-compiler-failure-observation",
            "observation_version": OBSERVATION_VERSION,
            "receipt": receipt_record,
            "source_package": source,
            "unknown_or_unverified": [
                "compiler executable and SDK container origin are receipt-declared",
                (
                    "receipt source and wrapper claims are not compared with "
                    "the current repository checkout"
                ),
                "the nonzero compiler reason and stderr grammar are uninterpreted",
                "receipt-embedded stdout/stderr compiler origin is unauthenticated",
                "partial compiler output has no fact, execution, or timing eligibility",
                "checker TCB and v3 adapter are not externally reviewed or timestamped",
                (
                    "private quiescent read-only namespace custody is not proven "
                    "by the importer"
                ),
            ],
        }
    else:  # pragma: no cover - guarded by _load_worker_receipt.
        raise ObservationSchemaError("worker outcome is outside the closed union")

    after = snapshot_tree(
        root,
        max_tree_entries=entry_bound,
        max_tree_bytes=tree_bound,
    )
    if after != before or root.resolve(strict=True) != resolved_root:
        raise ObservationPathError("development run tree changed during observation")
    return record


def replay_extracted_archive(
    run_root: str | Path,
    **bounds: Any,
) -> dict[str, object]:
    """Replay an extracted archive from its exact source checkout.

    The helper deliberately performs no extraction.  A retained failure is
    checked against its own package tree and receipt ledgers, so historical
    source and wrapper claims need not equal the current checkout.  A retained
    success still delegates to v2 and therefore requires its exact source
    checkout.
    """

    return build_observation(run_root, **bounds)
