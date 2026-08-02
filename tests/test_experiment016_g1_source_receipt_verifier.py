"""Adversarial tests for the independent Experiment016 G1 receipt verifier."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import hashlib
import importlib
import json
import os
from pathlib import Path, PurePosixPath
import stat

import pytest


VERIFY = importlib.import_module("tools.verify_exp016_g1_source_receipt")

FILES = (
    "tests/test_experiment016_device_program.py",
    "tests/test_experiment016_csl_source.py",
    "tests/test_experiment016_descriptor_2d_v2.py",
    "tests/test_experiment016_descriptor_2d_csl_candidate_v1.py",
    "tests/test_experiment016_compile_development.py",
    "tests/test_experiment016_compile_audit.py",
    "tests/test_experiment016_compiler_facts_v2.py",
    "tests/test_experiment016_runtime_untimed.py",
    "tests/test_experiment016_runtime_production.py",
    "tests/test_experiment016_observation_supervisor.py",
    "tests/test_experiment016_observe_compile_v2.py",
    "tests/test_experiment016_isolation_handoff_v2.py",
    "tests/test_experiment016_isolation_launcher_linux.py",
    "tests/test_experiment016_g1_protocol.py",
    "tests/test_experiment016_g1_junit_contract.py",
    "tests/test_experiment016_g1_source_gate_runner.py",
    "tests/test_experiment016_g1_collection_ledger.py",
    "tests/test_experiment016_g1_contract_v2.py",
    "tests/test_experiment016_g1_source_receipt_verifier.py",
    "tests/test_experiment016_g1l_contract.py",
    "tests/test_experiment016_g1l_version_probe.py",
    "tests/test_experiment016_g1l_receipt_verifier.py",
)

DESELECTED = (
    "tests/test_experiment016_observation_supervisor.py::"
    "test_supervisor_is_explicitly_unrunnable_on_non_posix",
    "tests/test_experiment016_runtime_production.py::"
    "test_supervisor_is_explicitly_posix_only",
)

AUTHORIZATION = {
    "compiler_observation": False,
    "compile_promotion": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "wse_launch": False,
    "performance_claim": False,
}

STATIC_ENVIRONMENT = {
    "LANG": "C.UTF-8",
    "LC_ALL": "C.UTF-8",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONHASHSEED": "0",
    "PYTHONIOENCODING": "utf-8",
    "PYTHONNOUSERSITE": "1",
    "PYTHONUTF8": "1",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    "TZ": "UTC",
    "VECLIB_MAXIMUM_THREADS": "1",
}

CONTROL_PATHS = {
    "contract_loader": "tools/exp016_g1_contract.py",
    "contract_minter": "tools/mint_exp016_g1_contract.py",
    "junit_verifier": "tools/verify_exp016_g1_junit.py",
    "source_manifest_builder": "tools/build_exp016_g1_source_manifest.py",
    "ledger_collector": "tools/collect_exp016_g1_testcase_ledger.py",
    "outer_receipt_verifier": "tools/verify_exp016_g1_source_receipt.py",
    "runner": "tools/run_exp016_g1_source_gate.py",
    "pretag_workflow": ".github/workflows/exp016-g1-source-v4-pretag.yml",
    "workflow": ".github/workflows/exp016-g1-source-v4.yml",
}

TRUST_PATHS = (
    ("trust_decision", "provenance/g1/exp016-simulator-trust-boundary-v1.json"),
    (
        "trust_amendment",
        "experiments/016_generic_csl_backend/"
        "G1_SIMULATOR_TRUST_BOUNDARY_AMENDMENT_2026-07-28.md",
    ),
    (
        "readiness_runbook",
        "experiments/016_generic_csl_backend/"
        "B0_EXECUTABLE_READINESS_AND_RUNBOOK_2026-07-26.md",
    ),
    (
        "isolation_launcher_design",
        "docs/compiler/EXP016_EXTERNAL_ISOLATION_LAUNCHER_DESIGN_2026-07-26.md",
    ),
    (
        "audit_runtime_protocol",
        "experiments/016_generic_csl_backend/G1_AUDIT_RUNTIME_PROTOCOL.md",
    ),
    (
        "failed_v1_campaign_record",
        "provenance/g1/exp016-g1-source-v1-failure-record-v1.json",
    ),
    (
        "failed_v2_pretag_smoke_record",
        "provenance/g1/exp016-g1-source-v2-pretag-smoke-failure-record-v1.json",
    ),
    (
        "failed_v2_pretag_source_gate_record",
        "provenance/g1/exp016-g1-source-v2-pretag-source-gate-failure-record-v1.json",
    ),
    (
        "v2_prospective_correction",
        "experiments/016_generic_csl_backend/"
        "G1_SOURCE_V2_PROSPECTIVE_CORRECTION_2026-07-28.md",
    ),
    (
        "failed_v2_ci_campaign_record",
        "provenance/g1/exp016-g1-source-v2-ci-failure-record-v1.json",
    ),
    (
        "v3_prospective_correction",
        "experiments/016_generic_csl_backend/"
        "G1_SOURCE_V3_PROSPECTIVE_CORRECTION_2026-07-29.md",
    ),
    (
        "v3_external_portability_stress",
        "provenance/g1/exp016-g1-v3-external-portability-stress-v1.json",
    ),
    (
        "failed_v3_hosted_pretag_campaign_record",
        "provenance/g1/exp016-g1-source-v3-hosted-pretag-failure-record-v1.json",
    ),
)

LOCK_PATHS = (
    "requirements/linux-py312-dev-formal.txt",
    "requirements/linux-py312-runtime-constraints.txt",
)


@dataclass(frozen=True)
class Fixture:
    workspace: Path
    evidence: Path
    receipt: Path
    junit: Path
    contract: Path
    manifest: Path
    collection_ledger: Path
    collection_receipt: Path
    temporary_root: Path


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def _write_json(path: Path, value: object) -> None:
    _write(path, _canonical(value) + b"\n")


def _evidence(path: Path, payload: bytes) -> dict[str, object]:
    return {
        "exists": True,
        "path": str(path),
        "regular_file": True,
        "size_bytes": len(payload),
        "sha256": _sha(payload),
    }


def _normalized_argv() -> list[str]:
    return [
        "{python_executable}",
        "-B",
        "-m",
        "pytest",
        "-c",
        "/dev/null",
        "--rootdir={workspace}",
        "--confcutdir={workspace}",
        "-q",
        "--noconftest",
        "--strict-config",
        "--strict-markers",
        "-p",
        "no:cacheprovider",
        "-m",
        "not artifact_required",
        "-W",
        "error",
        "--color=no",
        "-o",
        "junit_family=xunit2",
        "-o",
        "markers=artifact_required: requires an external artifact",
        "-o",
        "junit_suite_name=exp016-g1-source-v4",
        "-o",
        "junit_logging=no",
        "--basetemp={temporary_root}/pytest-basetemp",
        *(f"--deselect={node}" for node in DESELECTED),
        "--junitxml={temporary_root}/pytest.junit.xml",
        *FILES,
    ]


def _environment_template() -> dict[str, str]:
    values = dict(STATIC_ENVIRONMENT)
    values.update(
        {
            "HOME": "{temporary_root}/home",
            "PATH": (
                "{python_directory}:/usr/local/sbin:/usr/local/bin:"
                "/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": "{workspace}/src",
            "TMPDIR": "{temporary_root}/tmp",
            "XDG_CACHE_HOME": "{temporary_root}/xdg-cache",
        }
    )
    return values


def _actual_argv(workspace: Path, temporary_root: Path) -> list[str]:
    replacements = {
        "{python_executable}": str(Path(os.sys.executable)),
        "--rootdir={workspace}": f"--rootdir={workspace}",
        "--confcutdir={workspace}": f"--confcutdir={workspace}",
        "--basetemp={temporary_root}/pytest-basetemp": (
            f"--basetemp={temporary_root / 'pytest-basetemp'}"
        ),
        "--junitxml={temporary_root}/pytest.junit.xml": (
            f"--junitxml={temporary_root / 'pytest.junit.xml'}"
        ),
    }
    return [replacements.get(item, item) for item in _normalized_argv()]


def _actual_environment(
    workspace: Path,
    temporary_root: Path,
) -> dict[str, str]:
    values = dict(STATIC_ENVIRONMENT)
    values.update(
        {
            "HOME": str(temporary_root / "home"),
            "PATH": (
                f"{Path(os.sys.executable).parent}:"
                "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": str(workspace / "src"),
            "TMPDIR": str(temporary_root / "tmp"),
            "XDG_CACHE_HOME": str(temporary_root / "xdg-cache"),
        }
    )
    return values


def _origin_argv(
    workspace: PurePosixPath,
    temporary_root: PurePosixPath,
    python_executable: PurePosixPath,
) -> list[str]:
    replacements = {
        "{python_executable}": str(python_executable),
        "--rootdir={workspace}": f"--rootdir={workspace}",
        "--confcutdir={workspace}": f"--confcutdir={workspace}",
        "--basetemp={temporary_root}/pytest-basetemp": (
            f"--basetemp={temporary_root / 'pytest-basetemp'}"
        ),
        "--junitxml={temporary_root}/pytest.junit.xml": (
            f"--junitxml={temporary_root / 'pytest.junit.xml'}"
        ),
    }
    return [replacements.get(item, item) for item in _normalized_argv()]


def _origin_environment(
    workspace: PurePosixPath,
    temporary_root: PurePosixPath,
    python_directory: PurePosixPath,
) -> dict[str, str]:
    values = dict(STATIC_ENVIRONMENT)
    values.update(
        {
            "HOME": str(temporary_root / "home"),
            "PATH": (
                f"{python_directory}:/usr/local/sbin:/usr/local/bin:"
                "/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": str(workspace / "src"),
            "TMPDIR": str(temporary_root / "tmp"),
            "XDG_CACHE_HOME": str(temporary_root / "xdg-cache"),
        }
    )
    return values


def _inventory(workspace: Path) -> list[dict[str, object]]:
    controls = {
        "provenance/g1/exp016-g1-linux-source-gate-v6.json",
        "provenance/g1/exp016-g1-source-manifest-v4.jsonl",
    }
    records: list[dict[str, object]] = []
    for path in sorted(workspace.rglob("*")):
        relative = path.relative_to(workspace).as_posix()
        if relative == ".git" or relative.startswith(".git/"):
            continue
        if not path.is_file() or relative in controls:
            continue
        info = path.lstat()
        payload = path.read_bytes()
        records.append(
            {
                "path": relative,
                "mode": "100755" if info.st_mode & 0o111 else "100644",
                "size_bytes": len(payload),
                "sha256": _sha(payload),
            }
        )
    return sorted(records, key=lambda item: item["path"])


def _junit() -> tuple[bytes, int, str]:
    identities = [("tests.alpha", "test_a"), ("tests.beta", "test_b[x]")]
    rows = sorted(_canonical(list(item)) + b"\n" for item in identities)
    digest = _sha(b"".join(rows))
    payload = (
        b'<?xml version="1.0" encoding="utf-8"?>'
        b'<testsuites name="pytest tests">'
        b'<testsuite name="exp016-g1-source-v4" errors="0" failures="0" '
        b'skipped="0" tests="2" time="0.010">'
        b'<testcase classname="tests.alpha" name="test_a" time="0.004" />'
        b'<testcase classname="tests.beta" name="test_b[x]" time="0.006" />'
        b"</testsuite></testsuites>"
    )
    return payload, len(identities), digest


def _compact_evidence(path: str | Path, payload: bytes) -> dict[str, object]:
    return {
        "path": str(path),
        "size_bytes": len(payload),
        "sha256": _sha(payload),
    }


def _collection_ledger() -> tuple[bytes, dict[str, object]]:
    entries = [
        {
            "schema": "waferqeq.exp016.g1-testcase-ledger-entry.v1",
            "classname": "tests.alpha",
            "name": "test_a",
            "nodeid": f"{FILES[0]}::test_a",
        },
        {
            "schema": "waferqeq.exp016.g1-testcase-ledger-entry.v1",
            "classname": "tests.beta",
            "name": "test_b[x]",
            "nodeid": f"{FILES[1]}::test_b[x]",
        },
    ]
    tuple_rows = sorted(
        _canonical([entry["classname"], entry["name"]]) + b"\n" for entry in entries
    )
    nodeid_rows = sorted(_canonical(entry["nodeid"]) + b"\n" for entry in entries)
    header = {
        "schema": "waferqeq.exp016.g1-testcase-ledger-header.v1",
        "version": 1,
        "collection_mode": "pytest-collect-only-no-test-call-v1",
        "entry_count": len(entries),
        "tuple_digest_scope": (
            "sha256-of-sorted-canonical-ascii-json-testcase-tuples-with-lf-v1"
        ),
        "tuple_sha256": _sha(b"".join(tuple_rows)),
        "nodeid_digest_scope": (
            "sha256-of-sorted-canonical-ascii-json-nodeids-with-lf-v1"
        ),
        "nodeid_sha256": _sha(b"".join(nodeid_rows)),
        "pytest_version": "9.1.1",
        "suite_name": "exp016-g1-source-v4",
        "test_files": list(FILES),
        "deselected_nodes": list(DESELECTED),
        "marker_expression": "not artifact_required",
    }
    raw = b"".join(_canonical(item) + b"\n" for item in [header, *entries])
    return raw, header


def _collection_receipt(
    workspace: Path,
    ledger_raw: bytes,
    ledger_header: dict[str, object],
) -> bytes:
    origin = "/srv/waferqeq/g1-source-origin"
    evidence_root = "/srv/waferqeq/g1-collection-evidence"
    root = f"{evidence_root}/exp016-g1-collect-fixture"
    python_directory = "/opt/waferqeq-g1-venv/bin"
    environment = dict(STATIC_ENVIRONMENT)
    environment.update(
        {
            "HOME": f"{root}/home",
            "PATH": (
                f"{python_directory}:"
                "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": f"{origin}/src",
            "TMPDIR": f"{root}/tmp",
            "XDG_CACHE_HOME": f"{root}/xdg-cache",
        }
    )
    arguments = [
        "-c",
        "/dev/null",
        f"--rootdir={origin}",
        f"--confcutdir={origin}",
        "-q",
        "--noconftest",
        "--strict-config",
        "--strict-markers",
        "-p",
        "no:cacheprovider",
        "-m",
        "not artifact_required",
        "-W",
        "error",
        "--color=no",
        "-o",
        "markers=artifact_required: requires an external artifact",
        f"--basetemp={root}/pytest-basetemp",
        "--collect-only",
        *(f"--deselect={node}" for node in DESELECTED),
        *FILES,
    ]
    value = {
        "schema": "waferqeq.exp016.g1-testcase-collection-receipt.v2",
        "version": 2,
        "path_semantics": (
            "absolute-collection-origin-provenance-with-role-relative-replay-v1"
        ),
        "status": "pass",
        "collection_only": True,
        "test_call_executed": False,
        "started_at_utc": "2026-07-28T11:59:00Z",
        "finished_at_utc": "2026-07-28T11:59:01Z",
        "workspace": origin,
        "selection": {
            "test_files": list(FILES),
            "deselected_nodes": list(DESELECTED),
            "marker_expression": "not artifact_required",
        },
        "authorization": AUTHORIZATION,
        "pytest_version": "9.1.1",
        "pytest_exit_code": 0,
        "command": {"argv": arguments, "cwd": origin},
        "environment": environment,
        "collected": ledger_header["entry_count"],
        "tuple_sha256": ledger_header["tuple_sha256"],
        "nodeid_sha256": ledger_header["nodeid_sha256"],
        "ledger": _compact_evidence(
            f"{evidence_root}/collection-ledger.jsonl", ledger_raw
        ),
        "runner": _compact_evidence(
            f"{origin}/tools/run_exp016_g1_source_gate.py",
            (workspace / "tools/run_exp016_g1_source_gate.py").read_bytes(),
        ),
        "collector": _compact_evidence(
            f"{origin}/tools/collect_exp016_g1_testcase_ledger.py",
            (workspace / "tools/collect_exp016_g1_testcase_ledger.py").read_bytes(),
        ),
    }
    return _canonical(value) + b"\n"


def _make_fixture(tmp_path: Path) -> Fixture:
    workspace = (tmp_path / "workspace").resolve()
    evidence = (tmp_path / "evidence").resolve()
    workspace.mkdir()
    evidence.mkdir()

    source_paths = (
        set(FILES)
        | set(CONTROL_PATHS.values())
        | {path for _role, path in TRUST_PATHS}
        | set(LOCK_PATHS)
        | {"src/waferqeq/__init__.py", "README.md"}
    )
    for relative in sorted(source_paths):
        _write(workspace / relative, f"fixture:{relative}\n".encode("ascii"))
    _write(
        workspace / "tools/verify_exp016_g1_source_receipt.py",
        Path(VERIFY.__file__).read_bytes(),
    )

    ledger_raw, ledger_header = _collection_ledger()
    collection_ledger = (
        workspace / "provenance/g1/exp016-g1-linux-testcase-ledger-v4.jsonl"
    )
    _write(collection_ledger, ledger_raw)
    collection_receipt = (
        workspace / "provenance/g1/exp016-g1-linux-testcase-collection-receipt-v4.json"
    )
    collection_receipt_raw = _collection_receipt(workspace, ledger_raw, ledger_header)
    _write(collection_receipt, collection_receipt_raw)

    records = _inventory(workspace)
    records_raw = b"".join(_canonical(item) + b"\n" for item in records)
    manifest_header = {
        "schema": "waferqeq.exp016.g1-source-manifest.v2",
        "version": 2,
        "inventory_scope": (
            "all-regular-workspace-files-except-dot-git-and-two-control-files-v1"
        ),
        "mode_scope": (
            "regular-file-mode-normalized-to-100755-if-any-execute-bit-else-100644-v1"
        ),
        "hash_algorithm": "sha256",
        "entry_count": len(records),
        "records_digest_scope": (
            "sha256-of-sorted-canonical-ascii-json-file-records-with-lf-v1"
        ),
        "records_sha256": _sha(records_raw),
        "control_paths_excluded_from_records": [
            "provenance/g1/exp016-g1-linux-source-gate-v6.json",
            "provenance/g1/exp016-g1-source-manifest-v4.jsonl",
        ],
    }
    manifest_raw = (
        _canonical(manifest_header)
        + b"\n"
        + b"".join(_canonical(item) + b"\n" for item in records)
    )
    manifest = workspace / "provenance/g1/exp016-g1-source-manifest-v4.jsonl"
    _write(manifest, manifest_raw)

    junit_raw, passed, testcase_digest = _junit()
    template = _environment_template()
    normalized_argv = _normalized_argv()
    control_bindings = {
        role: {"path": path, "sha256": _sha((workspace / path).read_bytes())}
        for role, path in CONTROL_PATHS.items()
    }
    trust_documents = [
        {
            "role": role,
            "path": path,
            "sha256": _sha((workspace / path).read_bytes()),
        }
        for role, path in TRUST_PATHS
    ]
    repository = {
        "origin": "https://github.com/eyupbasaran/wafer-qeq.git",
        "visibility": "private",
        "g0_parent": {
            "tag": "private-g0-source-v2",
            "tag_object": "c12837f173799602ae19e7232279c9ec08cb610a",
            "commit": "a29d94637e2e4cab3c217ad6f28db26f588dde14",
            "tree": "f7993213ffc9836cbed716ecb44096e252abb395",
            "path_count": 106,
        },
        "qualified_g1_predecessor": {
            "tag": "private-g1-exp016-source-v3",
            "tag_object": "7fa1b0842d6886ada38cbb14c09da9c647e70dff",
            "commit": "75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33",
            "tree": "c5956848fb52d45e2d47e3d8a086fe6c04dec8d6",
            "path_count": 206,
            "contract_sha256": (
                "7e97ae070607a8cb215d37223c3a8adeebc0ef6a2a35caaa95e6cee77a4c2121"
            ),
            "contract_record_sha256": (
                "69d797785f58260c8f2c747517cc0d16e3d58ff3328438d5236a934c8502ad87"
            ),
            "source_manifest_sha256": (
                "4c5964b039b916248c92f84d88b5bf971b19d7eccb09903c15ccf5964d84b300"
            ),
            "source_manifest_records_sha256": (
                "08cd9d284c0edc230ec38f9c2c9286f12bc5e158902b786e23643a0ab3097787"
            ),
            "collection_receipt_sha256": (
                "36633d03f8c6f8b5f081b196d072b31d771a3e36148d1241afe4f17047ccbdba"
            ),
            "collection_ledger_sha256": (
                "1802d4aa9ff0e924906c8d4bf16a8d07401dbd7a367aba3c45f7292722fa4088"
            ),
            "workflow_sha256": (
                "f0d5749cc1b5bf1287019a55599798b1ae6abe25cb7600c37f709c32b068273f"
            ),
            "pretag_workflow_sha256": (
                "41e93f3e3eb8ad129c20d115f640c9034af1b65251d7a2d8a29d3862804a493f"
            ),
            "github_run_id": 30439974088,
            "github_run_attempt": 1,
            "github_job_id": 90536676339,
            "github_artifact_id": 8719024467,
            "github_artifact_name": (
                "exp016-g1-source-v3-"
                "75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33-30439974088-1"
            ),
            "github_artifact_sha256": (
                "1c7beb33b143b9454e9074ab64c9755b389b72540b520e0822458d1e6de32a7f"
            ),
            "github_artifact_size_bytes": 99864,
            "canonical_source_gate_receipt_replica": 1,
            "canonical_source_gate_receipt_sha256": (
                "c1e04a0b04b8e19dae8335f49a49744b66299a8d84d9f1e48b5c98236da2e98b"
            ),
            "canonical_source_gate_receipt_size_bytes": 7767,
            "canonical_source_gate_outer_result_sha256": (
                "301b6da185e99ba990f8c3a889b8d35c32ae98fb16282547e6d1beabbdabdf9c"
            ),
            "source_gate_status": "pass",
            "source_gate_outcome": "source-gate-passed",
            "process_launched": True,
            "pytest_executed": True,
            "passed": 466,
            "failed": 0,
            "errors": 0,
            "skipped": 0,
            "deselected": 2,
            "source_only": True,
            "authorization": dict(AUTHORIZATION),
            "immutable_and_qualified": True,
        },
        "g1_tag_policy": {
            "required_tag": "private-g1-exp016-source-v4",
            "annotated_required": True,
            "signature_required": False,
            "g0_ancestry_required": True,
            "failed_g1_predecessor_ancestry_required": True,
            "contract_sha256_in_message_required": True,
            "manifest_sha256_in_message_required": True,
            "workflow_sha256_in_message_required": True,
            "pretag_workflow_sha256_in_message_required": True,
            "collection_ledger_sha256_in_message_required": True,
            "collection_receipt_sha256_in_message_required": True,
            "prior_failed_tag_object_in_message_required": True,
            "prior_failed_record_sha256_in_message_required": True,
            "hosted_pretag_evidence_in_message_required": True,
            "failed_v3_pretag_record_sha256_in_message_required": True,
            "qualified_g1_predecessor_ancestry_required": True,
            "prior_qualified_tag_object_in_message_required": True,
            "source_gate_status_in_message_required": True,
            "canonical_source_gate_receipt_replica_in_message_required": True,
            "canonical_source_gate_receipt_sha256_in_message_required": True,
            "canonical_source_gate_outer_result_sha256_in_message_required": True,
        },
        "worktree_policy": {
            "clean_required": True,
            "detached_head_required": True,
            "sparse_checkout_forbidden": True,
            "submodules_forbidden": True,
            "untracked_paths_forbidden": True,
        },
        "control_bindings": control_bindings,
        "dependency_locks": {
            "development": {
                "path": LOCK_PATHS[0],
                "sha256": _sha((workspace / LOCK_PATHS[0]).read_bytes()),
            },
            "runtime_constraints": {
                "path": LOCK_PATHS[1],
                "sha256": _sha((workspace / LOCK_PATHS[1]).read_bytes()),
            },
            "install_arguments": [
                "--require-hashes",
                "--only-binary=:all:",
                "--no-deps",
            ],
            "expected_distributions": [
                {"name": name, "version": version}
                for name, version in (
                    ("iniconfig", "2.3.0"),
                    ("numpy", "2.4.6"),
                    ("packaging", "26.2"),
                    ("pluggy", "1.6.0"),
                    ("pygments", "2.20.0"),
                    ("pytest", "9.1.1"),
                    ("ruff", "0.16.0"),
                    ("scipy", "1.17.1"),
                )
            ],
        },
        "trust_documents": trust_documents,
    }
    record = {
        "schema": "waferqeq.exp016.g1-linux-source-gate-record.v6",
        "version": 6,
        "gate_id": "EXP016-G1-SOURCE",
        "frozen_at_utc": "2026-07-28T12:00:00Z",
        "state": "frozen-source-only",
        "claim_boundary": {
            "boundary": "non-hostile dedicated-VM scientific reproducibility",
            "gate_scope": "source-and-protocol-freeze",
            "source_only": True,
            "external_sdk_or_simulator_invocation_allowed": False,
            "malicious_same_uid_tamper_resistance_claimed": False,
            "malicious_root_tamper_resistance_claimed": False,
            "performance_evidence_allowed": False,
        },
        "owner": {
            "name": "Ey\u00fcp Ba\u015faran",
            "github": "eyupbasaran",
            "email": "ebasaran21@ku.edu.tr",
        },
        "repository": repository,
        "source_manifest": {
            "path": "provenance/g1/exp016-g1-source-manifest-v4.jsonl",
            "schema": "waferqeq.exp016.g1-source-manifest.v2",
            "inventory_scope": (
                "all-regular-workspace-files-except-dot-git-and-two-control-files-v1"
            ),
            "mode_scope": (
                "regular-file-mode-normalized-to-100755-if-any-execute-bit-"
                "else-100644-v1"
            ),
            "hash_algorithm": "sha256",
            "raw_sha256": _sha(manifest_raw),
            "size_bytes": len(manifest_raw),
            "entry_count": len(records),
            "records_digest_scope": (
                "sha256-of-sorted-canonical-ascii-json-file-records-with-lf-v1"
            ),
            "records_sha256": _sha(records_raw),
            "control_paths_excluded_from_records": [
                "provenance/g1/exp016-g1-linux-source-gate-v6.json",
                "provenance/g1/exp016-g1-source-manifest-v4.jsonl",
            ],
        },
        "platform": {
            "os_release_id": "ubuntu",
            "os_release_version_id": "24.04",
            "architecture": "x86_64",
            "python_implementation": "CPython",
            "python_version": "3.12.3",
            "python_abi": "cp312",
            "pytest_version": "9.1.1",
            "locale": "C.UTF-8",
        },
        "selection": {
            "test_files": list(FILES),
            "deselected_nodes": list(DESELECTED),
            "marker_expression": "not artifact_required",
            "pytest_config": "/dev/null",
            "rootdir": "{workspace}",
            "confcutdir": "{workspace}",
            "noconftest": True,
            "plugin_autoload_disabled": True,
            "cacheprovider_disabled": True,
            "strict_config": True,
            "strict_markers": True,
            "warnings": "error",
            "junit_family": "xunit2",
            "junit_suite_name": "exp016-g1-source-v4",
        },
        "command": {
            "normalized_argv": normalized_argv,
            "normalized_argv_sha256": _sha(_canonical(normalized_argv)),
            "cwd": "{workspace}",
            "shell": False,
        },
        "environment": {
            "constructed_without_inheritance": True,
            "static_values": STATIC_ENVIRONMENT,
            "dynamic_values": {
                key: template[key]
                for key in (
                    "HOME",
                    "PATH",
                    "PYTHONPATH",
                    "TMPDIR",
                    "XDG_CACHE_HOME",
                )
            },
            "expected_key_count": 19,
            "canonical_template_sha256": _sha(_canonical(template)),
        },
        "limits": {
            "max_contract_bytes": 1 * 1024 * 1024,
            "max_manifest_bytes": 4 * 1024 * 1024,
            "max_junit_bytes": 16 * 1024 * 1024,
            "max_stdout_bytes": 16 * 1024 * 1024,
            "max_stderr_bytes": 16 * 1024 * 1024,
            "max_receipt_bytes": 8 * 1024 * 1024,
            "max_xml_elements": 10_000,
            "max_xml_depth": 8,
            "pytest_timeout_seconds": 900,
            "termination_grace_seconds": 10,
        },
        "junit_ledger": {
            "collection_mode": "pytest-collect-only-no-test-call-v1",
            "collection_ledger_path": (
                "provenance/g1/exp016-g1-linux-testcase-ledger-v4.jsonl"
            ),
            "collection_ledger_raw_sha256": _sha(ledger_raw),
            "collection_ledger_size_bytes": len(ledger_raw),
            "collection_receipt_path": (
                "provenance/g1/exp016-g1-linux-testcase-collection-receipt-v4.json"
            ),
            "collection_receipt_raw_sha256": _sha(collection_receipt_raw),
            "collection_receipt_size_bytes": len(collection_receipt_raw),
            "digest_scope": (
                "sha256-of-sorted-canonical-ascii-json-testcase-tuples-with-lf-v1"
            ),
            "nodeid_digest_scope": (
                "sha256-of-sorted-canonical-ascii-json-nodeids-with-lf-v1"
            ),
            "nodeid_sha256": ledger_header["nodeid_sha256"],
            "expected_root": "testsuites",
            "expected_suite_count": 1,
            "expected_suite_name": "exp016-g1-source-v4",
            "expected_passed": passed,
            "passed_testcase_tuples_sha256": ledger_header["tuple_sha256"],
            "expected_failures": 0,
            "expected_errors": 0,
            "expected_skipped": 0,
            "expected_disabled": 0,
        },
        "receipt_policy": {
            "fresh_receipt_path_required": True,
            "overwrite_forbidden": True,
            "terminal_failure_receipt_required": True,
            "pre_source_inventory_required": True,
            "post_source_inventory_required": True,
            "source_inventory_equality_required": True,
            "independent_outer_verification_required": True,
            "receipt_self_hash_forbidden": True,
            "external_receipt_sha256_required": True,
            "retain_all_attempts": True,
            "raw_junit_sha256_recorded": True,
            "runner_receipt_path_semantics": (
                "absolute-execution-origin-provenance-with-role-relative-replay-v1"
            ),
        },
        "authorization": AUTHORIZATION,
    }
    contract_value = {
        "schema": "waferqeq.exp016.g1-linux-source-gate.v6",
        "version": 6,
        "record": record,
        "record_sha256": _sha(_canonical(record)),
    }
    contract = workspace / "provenance/g1/exp016-g1-linux-source-gate-v6.json"
    _write(contract, _canonical(contract_value))
    contract_raw = contract.read_bytes()

    junit_path = evidence / "exp016-g1-source-v4.junit.xml"
    _write(junit_path, junit_raw)
    stdout_raw = b"two passed\n"
    stderr_raw = b""
    stdout_path = evidence / "exp016-g1-source-v4.stdout.txt"
    stderr_path = evidence / "exp016-g1-source-v4.stderr.txt"
    _write(stdout_path, stdout_raw)
    _write(stderr_path, stderr_raw)
    receipt_path = evidence / "exp016-g1-source-v4.receipt.json"
    temporary_root = evidence / "exp016-g1-source-golden"

    origin_workspace = PurePosixPath("/srv/waferqeq/g1-run-origin")
    origin_evidence = PurePosixPath("/srv/waferqeq/g1-run-evidence")
    origin_temporary_root = origin_evidence / "exp016-g1-source-golden"
    origin_python = PurePosixPath("/opt/waferqeq-g1-venv/bin/python")
    environment = _origin_environment(
        origin_workspace,
        origin_temporary_root,
        origin_python.parent,
    )
    runner_path = workspace / "tools/run_exp016_g1_source_gate.py"
    inner_path = workspace / "tools/verify_exp016_g1_junit.py"
    source_inventory = {
        "manifest_path": str(origin_workspace / VERIFY.SOURCE_MANIFEST_PATH),
        "manifest_size_bytes": len(manifest_raw),
        "manifest_sha256": _sha(manifest_raw),
        "entry_count": manifest_header["entry_count"],
        "records_sha256": manifest_header["records_sha256"],
        "workspace_inventory_equal": True,
    }
    receipt = {
        "schema": "waferqeq.exp016.g1-linux-source-gate-receipt.v2",
        "version": 2,
        "path_semantics": (
            "absolute-execution-origin-provenance-with-role-relative-replay-v1"
        ),
        "status": "pass",
        "outcome": "source-gate-passed",
        "started_at_utc": "2026-07-28T12:01:00Z",
        "finished_at_utc": "2026-07-28T12:01:03Z",
        "source_only": True,
        "authorization": AUTHORIZATION,
        "workspace": str(origin_workspace),
        "contract": {
            "path": str(origin_workspace / VERIFY.CONTRACT_PATH),
            "file": _evidence(
                origin_workspace / VERIFY.CONTRACT_PATH,
                contract_raw,
            ),
            "schema": "waferqeq.exp016.g1-linux-source-gate.v6",
            "version": 6,
            "record_schema": "waferqeq.exp016.g1-linux-source-gate-record.v6",
            "record_version": 6,
        },
        "runner": _evidence(
            origin_workspace / VERIFY.RUNNER_PATH,
            runner_path.read_bytes(),
        ),
        "receipt_path": str(origin_evidence / VERIFY.RECEIPT_NAME),
        "junit": _evidence(origin_evidence / VERIFY.JUNIT_NAME, junit_raw),
        "selection": {
            "test_files": list(FILES),
            "deselected_nodes": list(DESELECTED),
            "marker_expression": "not artifact_required",
            "expected_failures": 0,
            "expected_errors": 0,
            "expected_skips": 0,
        },
        "command": {
            "argv": _origin_argv(
                origin_workspace,
                origin_temporary_root,
                origin_python,
            ),
            "cwd": str(origin_workspace),
            "shell": False,
            "timeout_seconds": 900,
        },
        "environment": {
            "values": environment,
            "canonical_sha256": _sha(_canonical(environment)),
            "constructed_without_inheritance": True,
        },
        "process": {
            "launched": True,
            "pid": 4321,
            "returncode": 0,
            "timed_out": False,
            "signal": None,
            "timeout_seconds": 900,
            "started_at_utc": "2026-07-28T12:01:01Z",
            "finished_at_utc": "2026-07-28T12:01:02Z",
            "stdout": _evidence(origin_evidence / VERIFY.STDOUT_NAME, stdout_raw),
            "stderr": _evidence(origin_evidence / VERIFY.STDERR_NAME, stderr_raw),
            "cleanup_error": None,
        },
        "verifier": {
            "invoked": True,
            "passed": True,
            "result": {
                "schema": "waferqeq.exp016.g1-linux-source-gate-result.v1",
                "passed": passed,
                "passed_testcase_tuples_sha256": testcase_digest,
                "digest_scope": (
                    "sha256-of-sorted-canonical-ascii-json-testcase-tuples-with-lf-v1"
                ),
                "failures": 0,
                "errors": 0,
                "skipped": 0,
                "pytest_exit_code": 0,
                "junit_size_bytes": len(junit_raw),
                "junit_sha256": _sha(junit_raw),
                "contract_record_sha256": contract_value["record_sha256"],
                "verifier_path": "tools/verify_exp016_g1_junit.py",
                "verifier_sha256": _sha(inner_path.read_bytes()),
            },
        },
        "temporary_root": {
            "created": True,
            "path": str(origin_temporary_root),
            "cleanup_succeeded": True,
        },
        "source_inventory": {
            "pre": source_inventory,
            "post": dict(source_inventory),
            "pre_post_equal": True,
        },
        "errors": [],
    }
    _write_json(receipt_path, receipt)
    return Fixture(
        workspace=workspace,
        evidence=evidence,
        receipt=receipt_path,
        junit=junit_path,
        contract=contract,
        manifest=manifest,
        collection_ledger=collection_ledger,
        collection_receipt=collection_receipt,
        temporary_root=temporary_root,
    )


def _receipt_value(fixture: Fixture) -> dict:
    return json.loads(fixture.receipt.read_text(encoding="ascii"))


def _rewrite_receipt(fixture: Fixture, value: dict) -> None:
    _write_json(fixture.receipt, value)


def _verify(fixture: Fixture) -> dict[str, object]:
    return VERIFY.verify_source_receipt(
        workspace=fixture.workspace,
        evidence_dir=fixture.evidence,
    )


def _assert_rejected(fixture: Fixture, code: str) -> None:
    with pytest.raises(VERIFY.ReceiptError) as raised:
        _verify(fixture)
    assert raised.value.code == code


def test_exact_success_receipt_has_literal_deterministic_result(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    collection_receipt = json.loads(
        fixture.collection_receipt.read_text(encoding="ascii")
    )
    assert collection_receipt["schema"] == (
        "waferqeq.exp016.g1-testcase-collection-receipt.v2"
    )
    assert collection_receipt["version"] == 2
    assert collection_receipt["path_semantics"] == (
        "absolute-collection-origin-provenance-with-role-relative-replay-v1"
    )
    assert collection_receipt["workspace"] != str(fixture.workspace)
    runner_receipt = _receipt_value(fixture)
    assert runner_receipt["schema"] == (
        "waferqeq.exp016.g1-linux-source-gate-receipt.v2"
    )
    assert runner_receipt["version"] == 2
    assert runner_receipt["path_semantics"] == (
        "absolute-execution-origin-provenance-with-role-relative-replay-v1"
    )
    assert runner_receipt["workspace"] != str(fixture.workspace)
    assert runner_receipt["receipt_path"] != str(fixture.receipt)
    assert runner_receipt["process"]["stdout"]["path"] != str(
        fixture.evidence / VERIFY.STDOUT_NAME
    )
    assert runner_receipt["process"]["stderr"]["sha256"] == _sha(b"")

    result = _verify(fixture)
    assert set(result) == {
        "schema",
        "version",
        "status",
        "receipt_sha256",
        "junit_sha256",
        "contract_file_sha256",
        "junit_verifier_sha256",
        "outer_verifier_sha256",
        "runner_sha256",
        "source_inventory_sha256",
        "passed",
        "testcase_tuples_sha256",
        "authorization",
    }
    assert result["schema"] == ("waferqeq.exp016.g1-linux-source-gate-outer-result.v1")
    assert result["version"] == 1
    assert result["status"] == "verified"
    assert result["passed"] == 2
    assert result["authorization"] == {
        "compiler_observation": False,
        "compile_promotion": False,
        "simulator_launch": False,
        "timing_analysis": False,
        "wse_launch": False,
        "performance_claim": False,
    }
    assert result == _verify(fixture)


def test_outer_verifier_has_no_forbidden_project_imports() -> None:
    source = Path(VERIFY.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.add(node.module)
    assert imported <= {
        "__future__",
        "argparse",
        "datetime",
        "hashlib",
        "io",
        "json",
        "os",
        "pathlib",
        "re",
        "stat",
        "sys",
        "xml.etree.ElementTree",
    }


def test_real_runner_constants_match_independent_outer_contract(
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = importlib.import_module("tools.run_exp016_g1_source_gate")
    python_executable = (tmp_path / "venv" / "bin" / "python").resolve()
    monkeypatch.setattr(os.sys, "executable", str(python_executable))
    monkeypatch.setattr(
        runner,
        "_active_venv_python",
        lambda: python_executable,
    )
    workspace = (tmp_path / "workspace").resolve()
    temporary_root = (tmp_path / "attempt").resolve()
    workspace.mkdir()
    temporary_root.mkdir()
    assert tuple(runner.TEST_FILES) == FILES
    assert tuple(runner.DESELECTED_NODES) == DESELECTED
    assert runner.AUTHORIZATION == AUTHORIZATION
    assert runner.FIXED_ENVIRONMENT == STATIC_ENVIRONMENT
    assert runner.RECEIPT_SCHEMA == VERIFY.RECEIPT_SCHEMA
    assert runner.RECEIPT_PATH_SEMANTICS == VERIFY.RECEIPT_PATH_SEMANTICS
    assert runner.CONTRACT_SOURCE_PATH == VERIFY.CONTRACT_PATH
    receipt = tmp_path / VERIFY.RECEIPT_NAME
    assert runner._process_stream_sibling(receipt, "stdout").name == VERIFY.STDOUT_NAME
    assert runner._process_stream_sibling(receipt, "stderr").name == VERIFY.STDERR_NAME
    assert list(
        runner._pytest_argv(
            workspace=workspace,
            junit_path=temporary_root / "pytest.junit.xml",
            basetemp=temporary_root / "pytest-basetemp",
        )
    ) == _actual_argv(workspace, temporary_root)
    assert runner._build_child_environment(
        workspace,
        temporary_root,
    ) == _actual_environment(workspace, temporary_root)


def test_real_contract_control_set_matches_independent_outer_contract() -> None:
    builder = importlib.import_module("tools.build_exp016_g1_source_manifest")
    contract = importlib.import_module("tools.exp016_g1_contract")
    assert contract.CONTROL_BINDING_PATHS == CONTROL_PATHS
    assert contract.TRUST_DOCUMENT_PATHS == TRUST_PATHS
    assert contract.CONTRACT_PATH == VERIFY.CONTRACT_PATH
    assert contract.SOURCE_MANIFEST_PATH == VERIFY.SOURCE_MANIFEST_PATH
    assert (
        contract.SOURCE_MANIFEST_SCHEMA
        == VERIFY.SOURCE_MANIFEST_SCHEMA
        == builder.SCHEMA
        == "waferqeq.exp016.g1-source-manifest.v2"
    )
    assert builder.VERSION == 2
    assert (
        contract.SOURCE_MODE_SCOPE
        == VERIFY.SOURCE_MODE_SCOPE
        == builder.MODE_SCOPE
        == ("regular-file-mode-normalized-to-100755-if-any-execute-bit-else-100644-v1")
    )
    assert (
        builder.GIT_REGULAR_MODES
        == VERIFY.GIT_REGULAR_MODES
        == frozenset({"100644", "100755"})
    )
    assert contract.SOURCE_RECORDS_DIGEST_SCOPE == VERIFY.SOURCE_RECORDS_SCOPE
    assert contract.TESTCASE_DIGEST_SCOPE == VERIFY.TESTCASE_DIGEST_SCOPE
    assert contract.NODEID_DIGEST_SCOPE == VERIFY.NODEID_DIGEST_SCOPE
    assert contract.RUNNER_RECEIPT_PATH_SEMANTICS == VERIFY.RECEIPT_PATH_SEMANTICS
    assert tuple(contract.EXPECTED_TEST_FILES) == FILES
    assert tuple(contract.EXPECTED_DESELECTED_NODES) == DESELECTED
    assert contract.FIXED_ENVIRONMENT == STATIC_ENVIRONMENT
    assert contract.AUTHORIZATION == AUTHORIZATION

    for permissions, expected in (
        (0o600, "100644"),
        (0o644, "100644"),
        (0o664, "100644"),
        (0o700, "100755"),
        (0o744, "100755"),
        (0o755, "100755"),
    ):
        mode = stat.S_IFREG | permissions
        info = os.stat_result((mode, 0, 0, 0, 0, 0, 0, 0, 0, 0))
        assert builder._git_regular_mode(mode) == expected
        assert VERIFY._mode_string(info) == expected

    root = Path(contract.__file__).resolve().parents[1]
    stress_path = root / dict(TRUST_PATHS)["v3_external_portability_stress"]
    stress_raw = stress_path.read_bytes()
    stress = json.loads(stress_raw.decode("ascii"))
    assert stress_raw == _canonical(stress)
    assert set(stress) == {
        "authorization",
        "claim_boundary",
        "environment",
        "evidence",
        "observed_source",
        "protocol",
        "recorded_at_utc",
        "result",
        "schema",
        "version",
    }
    assert stress["schema"] == (
        "waferqeq.exp016.g1-v3-external-portability-stress-record.v1"
    )
    assert stress["version"] == 1
    assert stress["authorization"] == {
        "chemistry_observation": False,
        "compile_promotion": False,
        "compiler_observation": False,
        "performance_claim": False,
        "simulator_launch": False,
        "timing_analysis": False,
        "wse_launch": False,
    }
    assert stress["claim_boundary"] == {
        "external_scientific_system_invoked": False,
        "final_v3_commit_tested": False,
        "hosted_pretag_still_required": True,
        "purpose": "supportive-pre-control-portability-evidence",
        "qualifying_source_gate": False,
        "raw_log_archived_outside_repository": True,
        "raw_log_repository_resident": False,
    }
    environment = stress["environment"]
    assert environment["host_scope"] == "external-aws-ubuntu-24.04"
    assert environment["os_release_id"] == "ubuntu"
    assert environment["os_release_version_id"] == "24.04"
    assert environment["architecture"] == "x86_64"
    assert environment["python_implementation"] == "CPython"
    assert environment["python_version"] == "3.12.3"
    assert environment["pytest_version"] == "9.1.1"
    assert environment["ambient_uid_process_count"] == 11
    assert environment["ulimit_nproc"] == 62630
    assert environment["git"] == {
        "path": "/usr/bin/git",
        "sha256": ("2a8c18fbf43da9f692d75474c72bea9dfd796c260b0f3dfe456376abc3bbd668"),
        "version": "2.43.0",
    }
    assert environment["development_lock"]["sha256"] == (
        "6d0f2d3600b25e7feaa2283dc2ef03cb598ce94cb88b0586da46f938602ed51b"
    )
    assert environment["runtime_constraints"]["sha256"] == (
        "9942c5707c1486dad29df31f73910ae72c559caa2e44fc2c246d66e4202dc62e"
    )

    source = stress["observed_source"]
    assert source["commit"] == "69e5b11da94de614ada4d29430ee9b5be8f3458e"
    assert source["tree"] == "5d832b72bcec6af85cec7fda7e889c6ce1624573"
    assert source["path_count"] == 199
    assert source["bundle"] == {
        "archive_name": "wafer-qeq-g1-v3-69e5b11.bundle",
        "sha256": ("23229df640f270361bafbf20712e9d523a8ea151b4da93bfc08a433e581ca1b6"),
        "size_bytes": 1982075,
    }
    assert source["exercised_files"] == [
        {
            "path": ("experiments/016_generic_csl_backend/observation_supervisor.py"),
            "sha256": (
                "fee11d6acd15be8b85ef97c3e5f6c90e69eeeb9b52b0486e721a843b9f59d351"
            ),
            "size_bytes": 66911,
        },
        {
            "path": "tests/test_experiment016_observation_supervisor.py",
            "sha256": (
                "a07587d2ccd676013adf88201385f5aa93d193bbfe1b1aa8dd92e0a7db812bcc"
            ),
            "size_bytes": 25377,
        },
    ]

    protocol = stress["protocol"]
    assert protocol == {
        "attempt": 1,
        "constructed_environment_without_inheritance": True,
        "failed_repetitions": 0,
        "fresh_home_tmp_cache_and_basetemp_per_repetition": True,
        "fresh_processes": 100,
        "nodes": [
            (
                "tests/test_experiment016_observation_supervisor.py::"
                "test_descendant_holding_pipes_cannot_extend_deadline"
            ),
            (
                "tests/test_experiment016_observation_supervisor.py::"
                "test_git_preflight_accepts_exact_seal_then_rejects_dirty_tree"
            ),
        ],
        "outer_timeout_seconds_per_repetition": 20,
        "passed_repetitions": 100,
        "repetitions_required": 100,
        "retries": 0,
        "stop_on_first_failure": True,
        "testcases_per_repetition": 2,
        "total_passing_testcases": 200,
    }
    evidence = stress["evidence"]
    assert evidence["started_at_utc"] == "2026-07-29T00:45:52Z"
    assert evidence["finished_at_utc"] == "2026-07-29T00:47:10Z"
    assert evidence["independent_audit_completed_at_utc"] == ("2026-07-29T00:52:03Z")
    assert evidence["raw_log"] == {
        "archive_name": "exp016-g1-source-v3.external-portability-stress.txt",
        "schema": "waferqeq.exp016.g1-v3-external-portability-stress-log.v1",
        "sha256": ("ba17fbe7268de35cd7ee8c158935ed5c0ff21eb33d6a86059f2c1503d995c7ec"),
        "size_bytes": 22819,
    }
    assert evidence["log_line_count"] == 443
    assert evidence["iteration_sequence_exact_001_through_100"] is True
    assert evidence["iteration_start_markers"] == 100
    assert evidence["iteration_pass_markers"] == 100
    assert evidence["pytest_two_pass_summaries"] == 100
    assert evidence["forbidden_outcome_markers"] == 0
    assert evidence["no_leaked_related_processes_after_run"] is True
    assert len(evidence["archive_copies"]) == 2
    assert {item["sha256"] for item in evidence["archive_copies"]} == {
        "ba17fbe7268de35cd7ee8c158935ed5c0ff21eb33d6a86059f2c1503d995c7ec"
    }
    assert stress["result"]["status"] == "pass"
    assert stress["result"]["portability_correction_supported"] is True

    failure_path = root / dict(TRUST_PATHS)["failed_v3_hosted_pretag_campaign_record"]
    failure_raw = failure_path.read_bytes()
    failure = json.loads(failure_raw.decode("ascii"))
    assert failure_raw == _canonical(failure) + b"\n"
    assert _sha(failure_raw) == (
        "5ff3556cf2c8f0abac7d12f6accff644b228d0abeb501bb73e76aa3efb2bfe70"
    )
    assert set(failure) == {
        "authorization",
        "campaign",
        "claim_boundary",
        "controls",
        "diagnosis",
        "disposition",
        "github_actions",
        "recorded_at_utc",
        "result",
        "schema",
        "version",
    }
    assert failure["schema"] == (
        "waferqeq.exp016.g1-source-v3-hosted-pretag-failure-record.v1"
    )
    assert failure["version"] == 1
    assert failure["authorization"] == {
        "chemistry_observation": False,
        "compile_promotion": False,
        "compiler_observation": False,
        "performance_claim": False,
        "simulator_launch": False,
        "timing_analysis": False,
        "wse_launch": False,
    }
    assert failure["campaign"] == {
        "branch": "agent/private-g1-exp016-source-v3",
        "commit": "53e52a70b1152bc569098d3dbe88c62d0de02e22",
        "intended_tag": "private-g1-exp016-source-v3",
        "path_count": 204,
        "tag_created": False,
        "tag_ref_pushed": False,
        "tree": "84d5eee44ba38ed898808eea6747fe662e501f11",
    }
    assert failure["claim_boundary"] == {
        "chemistry_observed": False,
        "compiler_observed": False,
        "fabric_simulator_observed": False,
        "performance_observed": False,
        "physical_wse_observed": False,
        "portability_stress_only": True,
        "source_gate_pytest_executed": False,
        "timing_observed": False,
    }
    assert failure["diagnosis"]["scientific_system_implicated"] is False
    assert failure["diagnosis"]["defect_class"] == (
        "clone-nonreproducible-full-filesystem-mode-manifest"
    )
    confirmed = failure["diagnosis"]["confirmed_observations"]
    assert confirmed == {
        "git_blob_mode_counts": {"100644": 202},
        "manifest_mode_counts": {"100664": 202},
    }
    inference = failure["diagnosis"]["root_cause_inference"]
    assert inference["hosted_checkout_mode_counts"] == {"100644": 202}
    assert inference["mode_differences"] == 202
    assert inference["path_differences"] == 0
    assert inference["content_differences"] == 0
    assert inference["size_differences"] == 0
    assert inference["limitation"] == (
        "The failed artifacts did not retain a per-path hosted checkout "
        "inventory or modes; the checkout vector and zero path, content, "
        "and size differences are inferred from Git regular-file checkout "
        "semantics and the sole ManifestError."
    )
    assert failure["disposition"]["fresh_contract_schema_required"] == (
        "waferqeq.exp016.g1-linux-source-gate.v5"
    )
    assert failure["disposition"]["failed_run_qualification_eligible"] is False
    assert failure["disposition"]["rerun_for_qualification_forbidden"] is True

    actions = failure["github_actions"]
    assert actions["run"] == {
        "attempt": 1,
        "conclusion": "failure",
        "created_at_utc": "2026-07-29T01:44:48Z",
        "event": "push",
        "head_branch": "agent/private-g1-exp016-source-v3",
        "head_sha": "53e52a70b1152bc569098d3dbe88c62d0de02e22",
        "id": 30414942874,
        "run_number": 1,
        "status": "completed",
        "updated_at_utc": "2026-07-29T01:47:16Z",
        "url": ("https://github.com/eyupbasaran/wafer-qeq/actions/runs/30414942874"),
        "workflow_id": 322621576,
        "workflow_name": ("Experiment016 G1-S source qualification v3 pretag"),
        "workflow_path": ".github/workflows/exp016-g1-source-v3-pretag.yml",
    }
    missing = {
        "exp016-g1-source-v3.junit.xml",
        "exp016-g1-source-v3.stderr.txt",
        "exp016-g1-source-v3.stdout.txt",
    }
    retained = {
        "exp016-g1-host-provenance.txt",
        "exp016-g1-installed-packages.txt",
        "exp016-g1-source-v3.external.sha256",
        "exp016-g1-source-v3.outer-result.json",
        "exp016-g1-source-v3.portability-stress.txt",
        "exp016-g1-source-v3.receipt.json",
    }
    assert set(actions["missing_intended_artifact_roles"]) == missing
    assert len(actions["artifacts"]) == 3
    assert {item["replica"] for item in actions["artifacts"]} == {1, 2, 3}
    for artifact in actions["artifacts"]:
        extracted = artifact["extracted_files"]
        assert {item["path"] for item in extracted} == retained
        assert len(extracted) == 6
        assert {item["path"] for item in extracted}.isdisjoint(missing)
        assert artifact["zip_archived_outside_repository"] is True
        outer = next(item for item in extracted if item["role"] == "outer_result")
        assert outer["size_bytes"] == 0
        assert outer["sha256"] == _sha(b"")
    assert len(actions["receipts"]) == 3
    assert all(
        receipt["outcome"] == "runner-preflight-failed"
        and receipt["process_launched"] is False
        and receipt["pytest_executed"] is False
        for receipt in actions["receipts"]
    )
    assert len(actions["stress"]) == 3
    assert all(
        item["repetitions_required"] == 100
        and item["repetitions_passed"] == 100
        and item["failures"] == 0
        for item in actions["stress"]
    )
    assert failure["result"] == {
        "portable_mode_manifest_required": True,
        "scientific_result_observed": False,
        "status": "closed-failed-hosted-pretag-runner-preflight",
        "stress_repetitions_passed": 300,
        "stress_testcase_passes": 600,
    }


def test_outer_golden_contract_is_accepted_by_production_helper(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path)
    contract = importlib.import_module("tools.exp016_g1_contract")
    loaded = contract.load_contract(fixture.contract)
    assert loaded["record_sha256"] == _sha(_canonical(loaded["record"]))


@pytest.mark.parametrize(
    ("field", "value", "code"),
    (
        ("status", "fail", "E160"),
        ("outcome", "pytest-nonzero", "E160"),
        ("source_only", False, "E160"),
        ("errors", [{"stage": "x"}], "E160"),
        ("workspace", "/substituted/workspace", "E163"),
        ("receipt_path", "/substituted/receipt.json", "E163"),
    ),
)
def test_literal_receipt_identity_and_paths_are_bound(
    tmp_path: Path,
    field: str,
    value: object,
    code: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    receipt[field] = value
    _rewrite_receipt(fixture, receipt)
    _assert_rejected(fixture, code)


def test_receipt_pre_post_source_inventory_is_exact(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    receipt["source_inventory"]["post"]["records_sha256"] = "0" * 64
    receipt["source_inventory"]["pre_post_equal"] = True
    _rewrite_receipt(fixture, receipt)
    _assert_rejected(fixture, "E167")


def test_extra_receipt_field_is_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    receipt["self_sha256"] = "0" * 64
    _rewrite_receipt(fixture, receipt)
    _assert_rejected(fixture, "E160")


def test_selection_substitution_is_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    receipt["selection"]["test_files"] = receipt["selection"]["test_files"][:-1]
    _rewrite_receipt(fixture, receipt)
    _assert_rejected(fixture, "E170")


@pytest.mark.parametrize("substituted", (True, 0))
def test_authorization_substitution_is_rejected(
    tmp_path: Path,
    substituted: object,
) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    receipt["authorization"]["simulator_launch"] = substituted
    _rewrite_receipt(fixture, receipt)
    _assert_rejected(fixture, "E162")


def test_command_substitution_is_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    receipt["command"]["argv"].insert(4, "-k")
    _rewrite_receipt(fixture, receipt)
    _assert_rejected(fixture, "E180")


def test_environment_inheritance_or_key_substitution_is_rejected(
    tmp_path: Path,
) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    receipt["environment"]["constructed_without_inheritance"] = False
    receipt["environment"]["values"]["AWS_SECRET_ACCESS_KEY"] = "forbidden"
    _rewrite_receipt(fixture, receipt)
    _assert_rejected(fixture, "E181")


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("returncode", 1),
        ("timed_out", True),
        ("signal", 9),
        ("cleanup_error", "unproven"),
        ("pid", True),
    ),
)
def test_process_success_claim_is_exact(
    tmp_path: Path,
    field: str,
    value: object,
) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    receipt["process"][field] = value
    _rewrite_receipt(fixture, receipt)
    _assert_rejected(fixture, "E190")

    if field == "returncode":
        receipt["process"]["returncode"] = 0
        receipt["process"]["stdout"]["size_bytes"] = 12_345
        receipt["process"]["stdout"]["sha256"] = "f" * 64
        _rewrite_receipt(fixture, receipt)
        _assert_rejected(fixture, "E192")

        stdout_path = fixture.evidence / VERIFY.STDOUT_NAME
        stdout_raw = stdout_path.read_bytes()
        receipt["process"]["stdout"]["size_bytes"] = len(stdout_raw)
        receipt["process"]["stdout"]["sha256"] = _sha(stdout_raw)
        _rewrite_receipt(fixture, receipt)
        stdout_path.write_bytes(stdout_raw + b"tampered")
        _assert_rejected(fixture, "E192")


def test_inner_verifier_result_is_recomputed_not_trusted(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = _receipt_value(fixture)
    receipt["verifier"]["result"]["passed"] += 1
    _rewrite_receipt(fixture, receipt)
    _assert_rejected(fixture, "E210")


def test_junit_identity_is_recomputed_independently(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.junit.write_bytes(
        fixture.junit.read_bytes().replace(b'name="test_a"', b'name="test_z"')
    )
    _assert_rejected(fixture, "E205")

    fixture.junit.write_bytes(b"")
    _assert_rejected(fixture, "E112")

    base_ledger = json.loads(fixture.contract.read_text(encoding="ascii"))["record"][
        "junit_ledger"
    ]

    def render_junit(classname_attribute: str, name_attribute: str) -> bytes:
        return (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<testsuites name="pytest tests">'
            '<testsuite name="exp016-g1-source-v4" errors="0" failures="0" '
            'skipped="0" tests="1" time="0.010">'
            f'<testcase classname="{classname_attribute}" '
            f'name="{name_attribute}" time="0.004" />'
            "</testsuite></testsuites>"
        ).encode("utf-8")

    def matching_ledger(
        classname: str,
        name: str,
    ) -> tuple[dict[str, object], str]:
        digest = VERIFY._testcase_digest([(classname, name)])
        ledger = dict(base_ledger)
        ledger["expected_passed"] = 1
        ledger["passed_testcase_tuples_sha256"] = digest
        return ledger, digest

    observed_classname = "A" * 8_193
    observed_name = "b" * 16_443
    observed_ledger, observed_digest = matching_ledger(
        observed_classname,
        observed_name,
    )
    assert VERIFY._verify_junit(
        render_junit(observed_classname, observed_name),
        observed_ledger,
    ) == (1, observed_digest)

    for field in ("classname", "name"):
        exact_identity = {
            "classname": "tests.alpha",
            "name": "test_a",
        }
        exact_identity[field] = "x" * VERIFY.MAX_TESTCASE_TEXT_CHARS
        exact_ledger, exact_digest = matching_ledger(
            exact_identity["classname"],
            exact_identity["name"],
        )
        assert VERIFY._verify_junit(
            render_junit(
                exact_identity["classname"],
                exact_identity["name"],
            ),
            exact_ledger,
        ) == (1, exact_digest)

        oversized_identity = {
            "classname": "tests.alpha",
            "name": "test_a",
        }
        oversized_identity[field] = "z" * (VERIFY.MAX_TESTCASE_TEXT_CHARS + 1)
        oversized_ledger, _ = matching_ledger(
            oversized_identity["classname"],
            oversized_identity["name"],
        )
        with pytest.raises(VERIFY.ReceiptError) as raised:
            VERIFY._verify_junit(
                render_junit(
                    oversized_identity["classname"],
                    oversized_identity["name"],
                ),
                oversized_ledger,
            )
        assert raised.value.code == "E204"

    for field in ("classname", "name"):
        for entity, decoded in (
            ("&#9;", "\t"),
            ("&#10;", "\n"),
            ("&#13;", "\r"),
            ("&#127;", "\x7f"),
        ):
            logical_identity = {
                "classname": "tests.alpha",
                "name": "test_a",
            }
            serialized_identity = dict(logical_identity)
            logical_identity[field] = decoded
            serialized_identity[field] = entity
            unsafe_ledger, _ = matching_ledger(
                logical_identity["classname"],
                logical_identity["name"],
            )
            with pytest.raises(VERIFY.ReceiptError) as raised:
                VERIFY._verify_junit(
                    render_junit(
                        serialized_identity["classname"],
                        serialized_identity["name"],
                    ),
                    unsafe_ledger,
                )
            assert raised.value.code == "E204"


def test_junit_root_is_bound_to_testsuites(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    raw = fixture.junit.read_bytes()
    raw = raw.replace(b'<testsuites name="pytest tests">', b"")
    raw = raw.replace(b"</testsuites>", b"")
    fixture.junit.write_bytes(raw)
    _assert_rejected(fixture, "E201")


def test_collection_ledger_is_independently_recomputed(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    header, records = VERIFY._parse_collection_ledger(
        fixture.collection_ledger.read_bytes()
    )
    assert header["entry_count"] == len(records) == 2
    assert header["tuple_sha256"] == _junit()[2]
    assert VERIFY.MAX_TESTCASE_TEXT_CHARS == 32_768

    def render_ledger(candidate_records: list[dict[str, object]]) -> bytes:
        candidate_header = dict(header)
        tuple_rows = sorted(
            _canonical([record["classname"], record["name"]]) + b"\n"
            for record in candidate_records
        )
        nodeid_rows = sorted(
            _canonical(record["nodeid"]) + b"\n" for record in candidate_records
        )
        candidate_header["tuple_sha256"] = _sha(b"".join(tuple_rows))
        candidate_header["nodeid_sha256"] = _sha(b"".join(nodeid_rows))
        return b"".join(
            _canonical(item) + b"\n" for item in [candidate_header, *candidate_records]
        )

    long_nodeid_prefix = f"{FILES[0]}::"
    long_records = [dict(record) for record in records]
    long_records[0].update(
        {
            "classname": "A" * 8_193,
            "name": "b" * 16_443,
            "nodeid": long_nodeid_prefix + "c" * (16_491 - len(long_nodeid_prefix)),
        }
    )
    long_ledger_raw = render_ledger(long_records)
    _, accepted_records = VERIFY._parse_collection_ledger(long_ledger_raw)
    assert len(accepted_records[0]["classname"]) == 8_193
    assert len(accepted_records[0]["name"]) == 16_443
    assert len(accepted_records[0]["nodeid"]) == 16_491

    for field in ("classname", "name", "nodeid"):
        exact_records = [dict(record) for record in records]
        if field == "classname":
            exact_value = "A" * VERIFY.MAX_TESTCASE_TEXT_CHARS
        elif field == "name":
            exact_value = "x" * VERIFY.MAX_TESTCASE_TEXT_CHARS
        else:
            exact_value = long_nodeid_prefix + "n" * (
                VERIFY.MAX_TESTCASE_TEXT_CHARS - len(long_nodeid_prefix)
            )
        exact_records[0][field] = exact_value
        _, accepted_exact_records = VERIFY._parse_collection_ledger(
            render_ledger(exact_records)
        )
        assert len(accepted_exact_records[0][field]) == (VERIFY.MAX_TESTCASE_TEXT_CHARS)

    minter = importlib.import_module("tools.mint_exp016_g1_contract")
    collection_receipt_raw = fixture.collection_receipt.read_bytes()

    def minter_manifest_records(
        ledger_raw: bytes,
    ) -> dict[str, dict[str, object]]:
        return {
            VERIFY.COLLECTION_LEDGER_PATH: {
                "size_bytes": len(ledger_raw),
                "sha256": _sha(ledger_raw),
            },
            VERIFY.COLLECTION_RECEIPT_PATH: {
                "size_bytes": len(collection_receipt_raw),
                "sha256": _sha(collection_receipt_raw),
            },
        }

    fixture.collection_ledger.write_bytes(long_ledger_raw)
    minter_binding, minter_ledger_raw, _ = minter._junit_ledger_binding(
        fixture.workspace,
        minter_manifest_records(long_ledger_raw),
    )
    assert minter_ledger_raw == long_ledger_raw
    assert minter_binding["passed_testcase_tuples_sha256"] == (
        VERIFY._testcase_digest(
            [(record["classname"], record["name"]) for record in accepted_records]
        )
    )

    minter_oversized_records = [dict(record) for record in records]
    minter_oversized_records[0]["nodeid"] = long_nodeid_prefix + "z" * (
        VERIFY.MAX_TESTCASE_TEXT_CHARS + 1 - len(long_nodeid_prefix)
    )
    minter_oversized_raw = render_ledger(minter_oversized_records)
    fixture.collection_ledger.write_bytes(minter_oversized_raw)
    with pytest.raises(minter.MintError, match="collection ledger rejected"):
        minter._junit_ledger_binding(
            fixture.workspace,
            minter_manifest_records(minter_oversized_raw),
        )

    for field in ("classname", "name", "nodeid"):
        oversized_records = [dict(record) for record in records]
        record_index = 1 if field == "classname" else 0
        oversized_value = "z" * (VERIFY.MAX_TESTCASE_TEXT_CHARS + 1)
        if field == "nodeid":
            oversized_value = long_nodeid_prefix + "z" * (
                VERIFY.MAX_TESTCASE_TEXT_CHARS + 1 - len(long_nodeid_prefix)
            )
        oversized_records[record_index][field] = oversized_value
        with pytest.raises(VERIFY.ReceiptError) as raised:
            VERIFY._parse_collection_ledger(render_ledger(oversized_records))
        assert raised.value.code == "E223"

    for unsafe_text in ("\x00", "\x7f", "\ud800"):
        unsafe_records = [dict(record) for record in records]
        unsafe_records[0]["name"] = unsafe_text
        with pytest.raises(VERIFY.ReceiptError) as raised:
            VERIFY._parse_collection_ledger(render_ledger(unsafe_records))
        assert raised.value.code == "E223"

    nested_parameter_records = [dict(record) for record in records]
    nested_parameter_records[0]["nodeid"] = f"{FILES[0]}::test_a[a::b]"
    _, accepted_nested_parameter_records = VERIFY._parse_collection_ledger(
        render_ledger(nested_parameter_records)
    )
    assert accepted_nested_parameter_records[0]["nodeid"].endswith("[a::b]")

    invalid_nodeids = (
        FILES[0],
        "tests/foreign.py::test_a",
        f"{FILES[0]}-suffix::test_a",
        DESELECTED[0],
        f"{DESELECTED[0]}[parameter]",
    )
    for invalid_nodeid in invalid_nodeids:
        invalid_nodeid_records = [dict(record) for record in records]
        invalid_nodeid_records[0]["nodeid"] = invalid_nodeid
        with pytest.raises(VERIFY.ReceiptError) as raised:
            VERIFY._parse_collection_ledger(render_ledger(invalid_nodeid_records))
        assert raised.value.code == "E223"


def test_collection_ledger_selection_substitution_is_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    lines = fixture.collection_ledger.read_bytes().decode("ascii").splitlines()
    header = json.loads(lines[0])
    header["test_files"] = header["test_files"][:-1]
    substituted = (
        b"\n".join([_canonical(header), *(line.encode("ascii") for line in lines[1:])])
        + b"\n"
    )
    with pytest.raises(VERIFY.ReceiptError) as raised:
        VERIFY._parse_collection_ledger(substituted)
    assert raised.value.code == "E222"


def test_collection_receipt_no_test_call_claim_is_recomputed(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    receipt = json.loads(fixture.collection_receipt.read_text(encoding="ascii"))
    receipt["test_call_executed"] = True
    receipt_raw = _canonical(receipt) + b"\n"
    contract = json.loads(fixture.contract.read_text(encoding="ascii"))
    ledger = contract["record"]["junit_ledger"]
    ledger["collection_receipt_size_bytes"] = len(receipt_raw)
    ledger["collection_receipt_raw_sha256"] = _sha(receipt_raw)
    source_payloads = {
        "provenance/g1/exp016-g1-linux-testcase-ledger-v4.jsonl": (
            fixture.collection_ledger.read_bytes()
        ),
        "provenance/g1/exp016-g1-linux-testcase-collection-receipt-v4.json": (
            receipt_raw
        ),
        "tools/run_exp016_g1_source_gate.py": (
            fixture.workspace / "tools/run_exp016_g1_source_gate.py"
        ).read_bytes(),
        "tools/collect_exp016_g1_testcase_ledger.py": (
            fixture.workspace / "tools/collect_exp016_g1_testcase_ledger.py"
        ).read_bytes(),
    }
    with pytest.raises(VERIFY.ReceiptError) as raised:
        VERIFY._validate_collection_artifacts(
            ledger,
            workspace=fixture.workspace,
            source_payloads=source_payloads,
        )
    assert raised.value.code == "E225"


@pytest.mark.parametrize(
    ("substitution", "code"),
    (
        ("extra-pytest-argument", "E226"),
        ("unbound-dynamic-environment", "E226"),
        ("substituted-runner-path", "E227"),
    ),
)
def test_collection_execution_is_exactly_reconstructed(
    tmp_path: Path,
    substitution: str,
    code: str,
) -> None:
    grouped_mutations = {
        "extra-pytest-argument": (
            ("legacy-schema", "E225"),
            ("legacy-version", "E225"),
            ("substituted-path-semantics", "E225"),
            ("noncanonical-origin", "E225"),
            ("unclaimed-stdout-field", "E225"),
            ("extra-pytest-argument", "E226"),
        ),
        "unbound-dynamic-environment": (
            ("unbound-dynamic-environment", "E226"),
            ("noncanonical-root", "E226"),
            ("empty-root-suffix", "E226"),
            ("noncanonical-python-directory", "E226"),
        ),
        "substituted-runner-path": (
            ("substituted-runner-path", "E227"),
            ("origin-prefix-runner", "E227"),
            ("ledger-inside-origin", "E227"),
            ("unrelated-ledger", "E227"),
        ),
    }
    mutations = grouped_mutations[substitution]
    assert (substitution, code) in mutations

    for index, (mutation, expected_code) in enumerate(mutations):
        case_root = tmp_path / f"mutation-{index}"
        case_root.mkdir()
        fixture = _make_fixture(case_root)
        receipt = json.loads(fixture.collection_receipt.read_text(encoding="ascii"))
        if mutation == "legacy-schema":
            receipt["schema"] = "waferqeq.exp016.g1-testcase-collection-receipt.v1"
        elif mutation == "legacy-version":
            receipt["version"] = 1
        elif mutation == "substituted-path-semantics":
            receipt["path_semantics"] = "absolute-paths-bound-to-replay-workspace-v1"
        elif mutation == "noncanonical-origin":
            origin = receipt["workspace"]
            substituted_origin = "/srv/waferqeq/segment/../g1-source-origin"
            receipt["workspace"] = substituted_origin
            receipt["command"]["cwd"] = substituted_origin
            receipt["command"]["argv"] = [
                argument.replace(origin, substituted_origin)
                for argument in receipt["command"]["argv"]
            ]
            receipt["environment"]["PYTHONPATH"] = receipt["environment"][
                "PYTHONPATH"
            ].replace(origin, substituted_origin)
            for role in ("runner", "collector"):
                receipt[role]["path"] = receipt[role]["path"].replace(
                    origin, substituted_origin
                )
        elif mutation == "unclaimed-stdout-field":
            receipt["stdout"] = {
                "path": "/forged/stdout",
                "size_bytes": 12345,
                "sha256": "f" * 64,
            }
        elif mutation == "extra-pytest-argument":
            boundary = len(receipt["command"]["argv"]) - len(FILES)
            receipt["command"]["argv"][boundary:boundary] = ["-k", "test_a"]
        elif mutation == "unbound-dynamic-environment":
            receipt["environment"]["TMPDIR"] = "/srv/waferqeq/substituted-tmp"
        elif mutation in {"noncanonical-root", "empty-root-suffix"}:
            root = receipt["environment"]["HOME"].removesuffix("/home")
            if mutation == "noncanonical-root":
                substituted_root = (
                    "/srv/waferqeq/g1-collection-evidence/segment/../"
                    "exp016-g1-collect-fixture"
                )
            else:
                substituted_root = f"{root.rsplit('/', 1)[0]}/exp016-g1-collect-"
            for name in ("HOME", "TMPDIR", "XDG_CACHE_HOME"):
                receipt["environment"][name] = receipt["environment"][name].replace(
                    root, substituted_root
                )
            receipt["command"]["argv"] = [
                argument.replace(root, substituted_root)
                for argument in receipt["command"]["argv"]
            ]
        elif mutation == "noncanonical-python-directory":
            _python, separator, tail = receipt["environment"]["PATH"].partition(":")
            receipt["environment"]["PATH"] = (
                f"/opt/cpython/segment/../3.12.3/bin{separator}{tail}"
            )
        elif mutation == "substituted-runner-path":
            receipt["runner"]["path"] = (
                f"{receipt['workspace']}/tools/substituted_runner.py"
            )
        elif mutation == "origin-prefix-runner":
            receipt["runner"]["path"] = (
                f"{receipt['workspace']}-forged/tools/run_exp016_g1_source_gate.py"
            )
        elif mutation == "ledger-inside-origin":
            receipt["ledger"]["path"] = (
                f"{receipt['workspace']}/provenance/g1/collection-ledger.jsonl"
            )
        elif mutation == "unrelated-ledger":
            receipt["ledger"]["path"] = (
                "/unrelated/absolute/location/forged-ledger.jsonl"
            )
        else:
            raise AssertionError(f"unknown mutation: {mutation}")

        ledger_raw = fixture.collection_ledger.read_bytes()
        ledger_header, _records = VERIFY._parse_collection_ledger(ledger_raw)
        source_payloads = {
            "tools/run_exp016_g1_source_gate.py": (
                fixture.workspace / "tools/run_exp016_g1_source_gate.py"
            ).read_bytes(),
            "tools/collect_exp016_g1_testcase_ledger.py": (
                fixture.workspace / "tools/collect_exp016_g1_testcase_ledger.py"
            ).read_bytes(),
        }
        with pytest.raises(VERIFY.ReceiptError) as raised:
            VERIFY._validate_collection_receipt(
                _canonical(receipt) + b"\n",
                workspace=fixture.workspace,
                ledger_raw=ledger_raw,
                ledger_header=ledger_header,
                source_payloads=source_payloads,
            )
        assert raised.value.code == expected_code


def test_manifest_header_requires_exact_inventory_scope(tmp_path: Path) -> None:
    builder = importlib.import_module("tools.build_exp016_g1_source_manifest")
    fixture = _make_fixture(tmp_path)
    lines = fixture.manifest.read_bytes().decode("ascii").splitlines()
    original_header = json.loads(lines[0])
    original_records = [json.loads(line) for line in lines[1:]]

    parsed_header, parsed_records = VERIFY._parse_source_manifest(
        fixture.manifest.read_bytes()
    )
    builder_header, builder_records = builder.parse_manifest_bytes(
        fixture.manifest.read_bytes()
    )
    assert parsed_header == builder_header == original_header
    assert parsed_records == builder_records == original_records
    assert {record["mode"] for record in parsed_records} <= {"100644", "100755"}

    def render(header: dict, records: list[dict]) -> bytes:
        return b"".join(_canonical(item) + b"\n" for item in [header, *records])

    invalid_header = dict(original_header)
    invalid_header["inventory_scope"] = "partial-workspace"
    substituted = render(invalid_header, original_records)
    with pytest.raises(VERIFY.ReceiptError) as raised:
        VERIFY._parse_source_manifest(substituted)
    assert raised.value.code == "E142"
    with pytest.raises(builder.ManifestError):
        builder.parse_manifest_bytes(substituted)

    invalid_header = dict(original_header)
    invalid_header["mode_scope"] = "ambient-full-posix-mode"
    substituted = render(invalid_header, original_records)
    with pytest.raises(VERIFY.ReceiptError) as raised:
        VERIFY._parse_source_manifest(substituted)
    assert raised.value.code == "E142"
    with pytest.raises(builder.ManifestError):
        builder.parse_manifest_bytes(substituted)

    for invalid_mode in ("100664", "100600", "100744", "100000"):
        invalid_records = [dict(item) for item in original_records]
        invalid_records[0]["mode"] = invalid_mode
        substituted = render(original_header, invalid_records)
        with pytest.raises(VERIFY.ReceiptError) as raised:
            VERIFY._parse_source_manifest(substituted)
        assert raised.value.code == "E143"
        with pytest.raises(builder.ManifestError):
            builder.parse_manifest_bytes(substituted)


@pytest.mark.parametrize(
    "fragment",
    (
        b"<failure />",
        b"<skipped />",
        b'<testcase classname="tests.alpha" name="test_a" />',
    ),
)
def test_junit_nonpass_or_duplicate_evidence_is_rejected(
    tmp_path: Path,
    fragment: bytes,
) -> None:
    fixture = _make_fixture(tmp_path)
    raw = fixture.junit.read_bytes()
    if fragment.startswith(b"<testcase"):
        raw = raw.replace(b"</testsuite>", fragment + b"</testsuite>")
        raw = raw.replace(b'tests="2"', b'tests="3"')
    else:
        raw = raw.replace(b"</testcase>", fragment + b"</testcase>", 1)
        if b"</testcase>" not in raw:
            raw = raw.replace(b" />", b">" + fragment + b"</testcase>", 1)
    fixture.junit.write_bytes(raw)
    with pytest.raises(VERIFY.ReceiptError) as raised:
        _verify(fixture)
    assert raised.value.code in {"E203", "E204"}


def test_workspace_extra_file_is_not_hidden_by_manifest(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    _write(fixture.workspace / "unlisted.txt", b"extra\n")
    _assert_rejected(fixture, "E153")


def test_workspace_source_mutation_is_not_hidden_by_receipt(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    runner = fixture.workspace / "tools/run_exp016_g1_source_gate.py"
    runner.write_bytes(b"substituted runner\n")
    _assert_rejected(fixture, "E153")


def test_root_git_metadata_is_outside_source_inventory(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    _write(fixture.workspace / ".git/objects/fixture", b"ignored\n")
    assert _verify(fixture)["status"] == "verified"

    if os.name == "posix":
        permission_workspace = tmp_path / "permission-workspace"
        permission_workspace.mkdir()
        candidate = permission_workspace / "candidate.py"
        _write(candidate, b"pass\n")
        candidate.chmod(0o644)
        mode_0644 = _inventory(permission_workspace)[0]["mode"]
        candidate.chmod(0o664)
        mode_0664 = _inventory(permission_workspace)[0]["mode"]
        candidate.chmod(0o744)
        mode_0744 = _inventory(permission_workspace)[0]["mode"]
        candidate.chmod(0o755)
        mode_0755 = _inventory(permission_workspace)[0]["mode"]
        assert mode_0644 == mode_0664 == "100644"
        assert mode_0744 == mode_0755 == "100755"
        assert mode_0644 != mode_0744


def test_manifest_raw_bytes_are_bound_by_contract(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.manifest.write_bytes(fixture.manifest.read_bytes() + b"\n")
    _assert_rejected(fixture, "E133")


def test_contract_record_digest_is_recomputed(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    contract = json.loads(fixture.contract.read_text(encoding="ascii"))
    contract["record"]["frozen_at_utc"] = "2026-07-28T12:00:01Z"
    _write(fixture.contract, _canonical(contract))
    _assert_rejected(fixture, "E132")


@pytest.mark.parametrize("substitution", ("old-g0-tag-object", "signed-g1"))
def test_frozen_tag_custody_policy_is_not_self_authorizing(
    tmp_path: Path,
    substitution: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    contract = json.loads(fixture.contract.read_text(encoding="ascii"))
    if substitution == "old-g0-tag-object":
        contract["record"]["repository"]["g0_parent"]["tag_object"] = (
            "5f4857578671df06984a940af7d2f5be2915a83b"
        )
    else:
        contract["record"]["repository"]["g1_tag_policy"]["signature_required"] = True
    contract["record_sha256"] = _sha(_canonical(contract["record"]))
    with pytest.raises(VERIFY.ReceiptError) as raised:
        VERIFY._validate_contract(contract, fixture.manifest.read_bytes())
    assert raised.value.code == "E131"

    false_policy = json.loads(fixture.contract.read_text(encoding="ascii"))
    false_policy["record"]["repository"]["g1_tag_policy"][
        "failed_v3_pretag_record_sha256_in_message_required"
    ] = False
    false_policy["record_sha256"] = _sha(_canonical(false_policy["record"]))
    with pytest.raises(VERIFY.ReceiptError) as raised:
        VERIFY._validate_contract(false_policy, fixture.manifest.read_bytes())
    assert raised.value.code == "E131"

    if substitution == "old-g0-tag-object":
        predecessor_substitutions = (
            ("tag_object", "0" * 40),
            ("canonical_source_gate_receipt_replica", 2),
            ("canonical_source_gate_receipt_sha256", "0" * 64),
            ("canonical_source_gate_outer_result_sha256", "0" * 64),
            ("source_gate_status", "fail"),
        )
        for field, value in predecessor_substitutions:
            changed = json.loads(fixture.contract.read_text(encoding="ascii"))
            changed["record"]["repository"]["qualified_g1_predecessor"][field] = value
            changed["record_sha256"] = _sha(_canonical(changed["record"]))
            with pytest.raises(VERIFY.ReceiptError) as raised:
                VERIFY._validate_contract(changed, fixture.manifest.read_bytes())
            assert raised.value.code == "E131"

        for field in (
            "qualified_g1_predecessor_ancestry_required",
            "prior_qualified_tag_object_in_message_required",
            "source_gate_status_in_message_required",
            "canonical_source_gate_receipt_replica_in_message_required",
            "canonical_source_gate_receipt_sha256_in_message_required",
            "canonical_source_gate_outer_result_sha256_in_message_required",
        ):
            changed = json.loads(fixture.contract.read_text(encoding="ascii"))
            changed["record"]["repository"]["g1_tag_policy"][field] = False
            changed["record_sha256"] = _sha(_canonical(changed["record"]))
            with pytest.raises(VERIFY.ReceiptError) as raised:
                VERIFY._validate_contract(changed, fixture.manifest.read_bytes())
            assert raised.value.code == "E131"

    contract_loader = importlib.import_module("tools.exp016_g1_contract")
    _write(fixture.contract, _canonical(false_policy))
    with pytest.raises(contract_loader.ContractError):
        contract_loader.load_contract(fixture.contract)


def test_canonical_receipt_and_strict_json_are_required(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    raw = fixture.receipt.read_bytes()
    fixture.receipt.write_bytes(b'{"authorization":null,' + raw[1:])
    _assert_rejected(fixture, "E121")


def test_noncanonical_receipt_is_rejected(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    value = _receipt_value(fixture)
    fixture.receipt.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    _assert_rejected(fixture, "E129")


def test_temporary_root_must_be_proven_removed(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.temporary_root.mkdir()
    _assert_rejected(fixture, "E171")


def test_cli_success_is_one_canonical_json_line(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fixture = _make_fixture(tmp_path)
    assert (
        VERIFY.main(
            [
                "--workspace",
                str(fixture.workspace),
                "--evidence-dir",
                str(fixture.evidence),
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out.endswith("\n")
    assert captured.out.count("\n") == 1
    parsed = json.loads(captured.out)
    assert captured.out.encode("ascii") == _canonical(parsed) + b"\n"
    assert parsed["status"] == "verified"


def test_cli_rejection_is_bounded_traceback_free_and_deterministic(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    arguments = [
        "--workspace",
        str(tmp_path / "absent-workspace"),
        "--evidence-dir",
        str(tmp_path / "absent-evidence"),
    ]
    outputs: list[str] = []
    for _ in range(2):
        assert VERIFY.main(arguments) == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        outputs.append(captured.err)
    assert outputs[0] == outputs[1]
    assert outputs[0] == (
        "G1 outer receipt rejected [E100]: workspace cannot be resolved\n"
    )
    assert "Traceback" not in outputs[0]
    assert len(outputs[0]) <= 256


def test_cli_argument_error_is_bounded_and_deterministic(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert VERIFY.main([]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "G1 outer receipt rejected [E001]: invalid command-line arguments\n"
    )


def test_workspace_symlink_is_rejected_when_supported(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    target = fixture.workspace / "README.md"
    link = fixture.workspace / "linked-source"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("symlink creation is not available to this test account")
    _assert_rejected(fixture, "E151")
