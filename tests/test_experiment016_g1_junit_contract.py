"""Adversarial checks for the exact Exp016 G1-S v4 JUnit verifier."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import importlib
import json
from pathlib import Path, PurePosixPath

import pytest


VERIFY = importlib.import_module("tools.verify_exp016_g1_junit")
COLLECT = importlib.import_module("tools.collect_exp016_g1_testcase_ledger")
CONTRACT = VERIFY._CONTRACT_HELPER
ZERO_SHA = "0" * 64
V2_FAILURE_RECORD_SHA256 = (
    "2e96ce118b4e8a1ed3303e4d78f5b5f44218df036909e72fdef1c52794954dd3"
)


@dataclass(frozen=True)
class Fixture:
    workspace: Path
    contract: Path
    ledger: Path
    collection_receipt: Path
    identities: tuple[tuple[str, str], ...]
    nodeids: tuple[str, ...]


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


def _evidence(
    path: Path | PurePosixPath,
    payload: bytes,
) -> dict[str, object]:
    return {
        "path": str(path),
        "size_bytes": len(payload),
        "sha256": _sha(payload),
    }


def _records(
    identities: list[tuple[str, str]],
    *,
    nodeids: list[str] | None = None,
) -> list[dict[str, str]]:
    if nodeids is not None and len(nodeids) != len(identities):
        raise ValueError("nodeid fixture count differs")
    records = [
        {
            "schema": VERIFY.LEDGER_ENTRY_SCHEMA,
            "classname": classname,
            "name": name,
            "nodeid": (
                nodeids[index]
                if nodeids is not None
                else (
                    f"{CONTRACT.EXPECTED_TEST_FILES[index % len(CONTRACT.EXPECTED_TEST_FILES)]}"
                    f"::test_frozen_{index}"
                )
            ),
        }
        for index, (classname, name) in enumerate(identities)
    ]
    return sorted(
        records,
        key=lambda item: (item["classname"], item["name"], item["nodeid"]),
    )


def _ledger(
    records: list[dict[str, str]],
) -> tuple[bytes, dict[str, object]]:
    identities = [(item["classname"], item["name"]) for item in records]
    nodeids = [item["nodeid"] for item in records]
    header: dict[str, object] = {
        "schema": VERIFY.LEDGER_HEADER_SCHEMA,
        "version": 1,
        "collection_mode": VERIFY.COLLECTION_MODE,
        "entry_count": len(records),
        "tuple_digest_scope": VERIFY.DIGEST_SCOPE,
        "tuple_sha256": VERIFY.testcase_tuple_digest(identities),
        "nodeid_digest_scope": VERIFY.NODEID_DIGEST_SCOPE,
        "nodeid_sha256": VERIFY._nodeid_digest(nodeids),
        "pytest_version": VERIFY.EXPECTED_PYTEST,
        "suite_name": "exp016-g1-source-v4",
        "test_files": list(CONTRACT.EXPECTED_TEST_FILES),
        "deselected_nodes": list(CONTRACT.EXPECTED_DESELECTED_NODES),
        "marker_expression": "not artifact_required",
    }
    raw = (
        b"\n".join([_canonical(header)] + [_canonical(item) for item in records])
        + b"\n"
    )
    return raw, header


def _collection_receipt(
    _workspace: Path,
    *,
    ledger_raw: bytes,
    ledger_header: dict[str, object],
    runner_raw: bytes,
    collector_raw: bytes,
    overrides: dict[str, object] | None = None,
) -> bytes:
    origin_workspace = PurePosixPath("/srv/wafer-qeq/collection-origin")
    evidence_root = PurePosixPath("/srv/wafer-qeq/collection-evidence")
    dynamic_root = evidence_root / "exp016-g1-collect-fixture"
    python_directory = PurePosixPath("/opt/waferqeq-g1-venv/bin")
    environment = dict(CONTRACT.FIXED_ENVIRONMENT)
    environment.update(
        {
            "HOME": str(dynamic_root / "home"),
            "PATH": (
                f"{python_directory}:/usr/local/sbin:/usr/local/bin:"
                "/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": str(origin_workspace / "src"),
            "TMPDIR": str(dynamic_root / "tmp"),
            "XDG_CACHE_HOME": str(dynamic_root / "xdg-cache"),
        }
    )
    command = [
        "-c",
        "/dev/null",
        f"--rootdir={origin_workspace}",
        f"--confcutdir={origin_workspace}",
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
        f"--basetemp={dynamic_root / 'pytest-basetemp'}",
        "--collect-only",
        *(f"--deselect={node}" for node in CONTRACT.EXPECTED_DESELECTED_NODES),
        *CONTRACT.EXPECTED_TEST_FILES,
    ]
    receipt: dict[str, object] = {
        "schema": VERIFY.COLLECTION_RECEIPT_SCHEMA,
        "version": 2,
        "status": "pass",
        "collection_only": True,
        "test_call_executed": False,
        "started_at_utc": "2026-07-28T10:00:00Z",
        "finished_at_utc": "2026-07-28T10:00:01Z",
        "workspace": str(origin_workspace),
        "path_semantics": VERIFY.COLLECTION_PATH_SEMANTICS,
        "selection": {
            "test_files": list(CONTRACT.EXPECTED_TEST_FILES),
            "deselected_nodes": list(CONTRACT.EXPECTED_DESELECTED_NODES),
            "marker_expression": "not artifact_required",
        },
        "authorization": dict(CONTRACT.AUTHORIZATION),
        "pytest_version": VERIFY.EXPECTED_PYTEST,
        "pytest_exit_code": 0,
        "command": {"argv": command, "cwd": str(origin_workspace)},
        "environment": environment,
        "collected": ledger_header["entry_count"],
        "tuple_sha256": ledger_header["tuple_sha256"],
        "nodeid_sha256": ledger_header["nodeid_sha256"],
        "ledger": _evidence(
            evidence_root / "collection-ledger.jsonl",
            ledger_raw,
        ),
        "runner": _evidence(
            origin_workspace / "tools/run_exp016_g1_source_gate.py",
            runner_raw,
        ),
        "collector": _evidence(
            origin_workspace / "tools/collect_exp016_g1_testcase_ledger.py",
            collector_raw,
        ),
    }
    if overrides:
        receipt.update(overrides)
    return _canonical(receipt) + b"\n"


def _record(
    *,
    ledger_raw: bytes,
    collection_receipt_raw: bytes,
    ledger_header: dict[str, object],
    ledger_overrides: dict[str, object] | None = None,
) -> dict[str, object]:
    controls = {
        role: {"path": path, "sha256": ZERO_SHA}
        for role, path in CONTRACT.CONTROL_BINDING_PATHS.items()
    }
    trust_documents = [
        {
            "role": role,
            "path": path,
            "sha256": (
                V2_FAILURE_RECORD_SHA256
                if role == "failed_v2_ci_campaign_record"
                else ZERO_SHA
            ),
        }
        for role, path in CONTRACT.TRUST_DOCUMENT_PATHS
    ]
    static_values = dict(CONTRACT.FIXED_ENVIRONMENT)
    dynamic_values = dict(CONTRACT.DYNAMIC_ENVIRONMENT)
    environment_template = dict(static_values)
    environment_template.update(dynamic_values)
    normalized_argv = list(CONTRACT.EXPECTED_NORMALIZED_ARGV)
    ledger: dict[str, object] = {
        "collection_mode": VERIFY.COLLECTION_MODE,
        "collection_ledger_path": VERIFY.COLLECTION_LEDGER_PATH,
        "collection_ledger_raw_sha256": _sha(ledger_raw),
        "collection_ledger_size_bytes": len(ledger_raw),
        "collection_receipt_path": VERIFY.COLLECTION_RECEIPT_PATH,
        "collection_receipt_raw_sha256": _sha(collection_receipt_raw),
        "collection_receipt_size_bytes": len(collection_receipt_raw),
        "digest_scope": VERIFY.DIGEST_SCOPE,
        "nodeid_digest_scope": VERIFY.NODEID_DIGEST_SCOPE,
        "nodeid_sha256": ledger_header["nodeid_sha256"],
        "expected_root": "testsuites",
        "expected_suite_count": 1,
        "expected_suite_name": "exp016-g1-source-v4",
        "expected_passed": ledger_header["entry_count"],
        "passed_testcase_tuples_sha256": ledger_header["tuple_sha256"],
        "expected_failures": 0,
        "expected_errors": 0,
        "expected_skipped": 0,
        "expected_disabled": 0,
    }
    if ledger_overrides:
        ledger.update(ledger_overrides)
    return {
        "schema": CONTRACT.RECORD_SCHEMA,
        "version": CONTRACT.VERSION,
        "gate_id": CONTRACT.GATE_ID,
        "frozen_at_utc": "2026-07-28T10:00:02Z",
        "state": CONTRACT.FROZEN_STATE,
        "claim_boundary": {
            "boundary": "non-hostile dedicated-VM scientific reproducibility",
            "gate_scope": "source-and-protocol-freeze",
            "source_only": True,
            "external_sdk_or_simulator_invocation_allowed": False,
            "malicious_same_uid_tamper_resistance_claimed": False,
            "malicious_root_tamper_resistance_claimed": False,
            "performance_evidence_allowed": False,
        },
        "owner": dict(CONTRACT.EXPECTED_OWNER),
        "repository": {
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
                "authorization": dict(CONTRACT.AUTHORIZATION),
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
            "control_bindings": controls,
            "dependency_locks": {
                "development": {
                    "path": "requirements/linux-py312-dev-formal.txt",
                    "sha256": ZERO_SHA,
                },
                "runtime_constraints": {
                    "path": "requirements/linux-py312-runtime-constraints.txt",
                    "sha256": ZERO_SHA,
                },
                "install_arguments": [
                    "--require-hashes",
                    "--only-binary=:all:",
                    "--no-deps",
                ],
                "expected_distributions": [
                    {"name": name, "version": version}
                    for name, version in CONTRACT.EXPECTED_DISTRIBUTIONS
                ],
            },
            "trust_documents": trust_documents,
        },
        "source_manifest": {
            "path": CONTRACT.SOURCE_MANIFEST_PATH,
            "schema": CONTRACT.SOURCE_MANIFEST_SCHEMA,
            "raw_sha256": ZERO_SHA,
            "size_bytes": 1,
            "entry_count": 1,
            "inventory_scope": (
                "all-regular-workspace-files-except-dot-git-and-two-control-files-v1"
            ),
            "mode_scope": CONTRACT.SOURCE_MODE_SCOPE,
            "hash_algorithm": "sha256",
            "records_digest_scope": CONTRACT.SOURCE_RECORDS_DIGEST_SCOPE,
            "records_sha256": ZERO_SHA,
            "control_paths_excluded_from_records": [
                CONTRACT.CONTRACT_PATH,
                CONTRACT.SOURCE_MANIFEST_PATH,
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
            "test_files": list(CONTRACT.EXPECTED_TEST_FILES),
            "deselected_nodes": list(CONTRACT.EXPECTED_DESELECTED_NODES),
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
            "static_values": static_values,
            "dynamic_values": dynamic_values,
            "expected_key_count": len(environment_template),
            "canonical_template_sha256": _sha(_canonical(environment_template)),
        },
        "limits": {
            "max_contract_bytes": CONTRACT.MAX_CONTRACT_BYTES,
            "max_manifest_bytes": CONTRACT.MAX_MANIFEST_BYTES,
            "max_junit_bytes": CONTRACT.MAX_JUNIT_BYTES,
            "max_stdout_bytes": CONTRACT.MAX_STDOUT_BYTES,
            "max_stderr_bytes": CONTRACT.MAX_STDERR_BYTES,
            "max_receipt_bytes": CONTRACT.MAX_RECEIPT_BYTES,
            "max_xml_elements": CONTRACT.MAX_XML_ELEMENTS,
            "max_xml_depth": CONTRACT.MAX_XML_DEPTH,
            "pytest_timeout_seconds": CONTRACT.PYTEST_TIMEOUT_SECONDS,
            "termination_grace_seconds": CONTRACT.TERMINATION_GRACE_SECONDS,
        },
        "junit_ledger": ledger,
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
            "runner_receipt_path_semantics": (CONTRACT.RUNNER_RECEIPT_PATH_SEMANTICS),
        },
        "authorization": dict(CONTRACT.AUTHORIZATION),
    }


def _fixture(
    tmp_path: Path,
    identities: list[tuple[str, str]],
    *,
    nodeids: list[str] | None = None,
    ledger_overrides: dict[str, object] | None = None,
    receipt_overrides: dict[str, object] | None = None,
) -> Fixture:
    index = len(tuple(tmp_path.glob("workspace-*")))
    workspace = (tmp_path / f"workspace-{index}").resolve()
    runner_raw = b"# frozen runner fixture\n"
    collector_raw = b"# frozen collector fixture\n"
    _write(workspace / "tools/run_exp016_g1_source_gate.py", runner_raw)
    _write(
        workspace / "tools/collect_exp016_g1_testcase_ledger.py",
        collector_raw,
    )
    (workspace / "src").mkdir(parents=True)
    records = _records(identities, nodeids=nodeids)
    ledger_raw, header = _ledger(records)
    ledger_path = workspace.joinpath(*Path(VERIFY.COLLECTION_LEDGER_PATH).parts)
    _write(ledger_path, ledger_raw)
    collection_receipt_raw = _collection_receipt(
        workspace,
        ledger_raw=ledger_raw,
        ledger_header=header,
        runner_raw=runner_raw,
        collector_raw=collector_raw,
        overrides=receipt_overrides,
    )
    collection_receipt_path = workspace.joinpath(
        *Path(VERIFY.COLLECTION_RECEIPT_PATH).parts
    )
    _write(collection_receipt_path, collection_receipt_raw)
    record = _record(
        ledger_raw=ledger_raw,
        collection_receipt_raw=collection_receipt_raw,
        ledger_header=header,
        ledger_overrides=ledger_overrides,
    )
    envelope = {
        "schema": CONTRACT.SCHEMA,
        "version": CONTRACT.VERSION,
        "record": record,
        "record_sha256": _sha(_canonical(record)),
    }
    contract_path = workspace.joinpath(*Path(CONTRACT.CONTRACT_PATH).parts)
    _write(contract_path, _canonical(envelope))
    return Fixture(
        workspace=workspace,
        contract=contract_path,
        ledger=ledger_path,
        collection_receipt=collection_receipt_path,
        identities=tuple(identities),
        nodeids=tuple(item["nodeid"] for item in records),
    )


def _loaded(
    tmp_path: Path,
    identities: list[tuple[str, str]],
    **kwargs,
) -> tuple[Fixture, dict[str, object]]:
    fixture = _fixture(tmp_path, identities, **kwargs)
    return fixture, VERIFY.load_contract(fixture.contract)


def _junit(
    tmp_path: Path,
    cases: str,
    *,
    bare_suite_root: bool = False,
    suite_name: str = "exp016-g1-source-v4",
) -> Path:
    path = tmp_path / "junit.xml"
    count = cases.count("<testcase ")
    suite = (
        f'<testsuite name="{suite_name}" tests="{count}" failures="0" '
        f'errors="0" skipped="0">{cases}</testsuite>'
    )
    payload = suite if bare_suite_root else f"<testsuites>{suite}</testsuites>"
    path.write_text(payload, encoding="utf-8")
    return path


def test_exact_v2_zero_skip_ledger_passes(tmp_path: Path) -> None:
    assert VERIFY.MAX_TESTCASE_TEXT_CHARS == COLLECT.MAX_TESTCASE_TEXT_CHARS == 32_768
    maximum = VERIFY.MAX_TESTCASE_TEXT_CHARS
    long_name_prefix = "test_request_utf8_depth_and_size_are_bounded["
    long_name = long_name_prefix + "x" * (16_443 - len(long_name_prefix) - 1) + "]"
    long_nodeid = "tests/test_experiment016_runtime_production.py::" + long_name
    assert len(long_name) == 16_443
    assert len(long_nodeid) == 16_491
    boundary_classname = "c" * maximum
    boundary_name = "n" * maximum
    boundary_nodeid_prefix = "tests/test_experiment016_device_program.py::"
    boundary_nodeid = boundary_nodeid_prefix + "z" * (
        maximum - len(boundary_nodeid_prefix)
    )
    assert (
        len(boundary_classname) == len(boundary_name) == len(boundary_nodeid) == maximum
    )
    identities = [
        ("suite.alpha", long_name),
        ("suite.beta", "test_b[a::b]"),
        (boundary_classname, boundary_name),
    ]
    nodeids = [
        long_nodeid,
        "tests/test_experiment016_device_program.py::test_b[a::b]",
        boundary_nodeid,
    ]
    fixture, contract = _loaded(tmp_path, identities, nodeids=nodeids)
    junit = _junit(
        tmp_path,
        '<testcase classname="suite.beta" name="test_b[a::b]" />'
        f'<testcase classname="suite.alpha" name="{long_name}" />'
        f'<testcase classname="{boundary_classname}" '
        f'name="{boundary_name}" />',
    )
    result = VERIFY.verify_junit(junit, contract, pytest_exit_code=0)
    expected = {
        "schema": "waferqeq.exp016.g1-linux-source-gate-result.v1",
        "passed": len(identities),
        "passed_testcase_tuples_sha256": VERIFY.testcase_tuple_digest(identities),
        "digest_scope": VERIFY.DIGEST_SCOPE,
        "failures": 0,
        "pytest_exit_code": 0,
        "errors": 0,
        "skipped": 0,
    }
    assert {key: result[key] for key in expected} == expected
    junit_raw = junit.read_bytes()
    assert result["junit_size_bytes"] == len(junit_raw)
    assert result["junit_sha256"] == _sha(junit_raw)
    envelope = json.loads(fixture.contract.read_text(encoding="ascii"))
    receipt = json.loads(fixture.collection_receipt.read_text(encoding="ascii"))
    assert receipt["workspace"] == "/srv/wafer-qeq/collection-origin"
    assert receipt["workspace"] != str(fixture.workspace)
    assert receipt["path_semantics"] == VERIFY.COLLECTION_PATH_SEMANTICS
    assert result["contract_record_sha256"] == envelope["record_sha256"]
    verifier_path = Path(VERIFY.__file__)
    assert result["verifier_path"] == "tools/verify_exp016_g1_junit.py"
    assert result["verifier_sha256"] == _sha(verifier_path.read_bytes())


def test_bare_testsuite_root_is_rejected(tmp_path: Path) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = _junit(
        tmp_path,
        '<testcase classname="suite.alpha" name="test_a" />',
        bare_suite_root=True,
    )
    with pytest.raises(VERIFY.GateError, match="root must be exactly testsuites"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


@pytest.mark.parametrize("outcome", ("failure", "error", "skipped"))
def test_any_nonpass_outcome_is_rejected(
    tmp_path: Path,
    outcome: str,
) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = _junit(
        tmp_path,
        f'<testcase classname="suite.alpha" name="test_a"><{outcome}/></testcase>',
    )
    with pytest.raises(VERIFY.GateError, match="non-pass outcome"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_duplicate_identity_is_rejected(tmp_path: Path) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    case = '<testcase classname="suite.alpha" name="test_a" />'
    with pytest.raises(VERIFY.GateError, match="duplicate testcase"):
        VERIFY.verify_junit(
            _junit(tmp_path, case + case),
            contract,
            pytest_exit_code=0,
        )


@pytest.mark.parametrize(
    "ledger_overrides",
    (
        {"expected_passed": 2},
        {"passed_testcase_tuples_sha256": ZERO_SHA},
        {"nodeid_sha256": ZERO_SHA},
    ),
)
def test_contract_scalars_cannot_substitute_for_resident_ledger(
    tmp_path: Path,
    ledger_overrides: dict[str, object],
) -> None:
    fixture = _fixture(
        tmp_path,
        [("suite.alpha", "test_a")],
        ledger_overrides=ledger_overrides,
    )
    with pytest.raises(VERIFY.GateError, match="contract and collection ledger"):
        VERIFY.load_contract(fixture.contract)


def test_junit_identity_must_equal_ledger_mapping(tmp_path: Path) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = _junit(
        tmp_path,
        '<testcase classname="suite.alpha" name="test_other" />',
    )
    with pytest.raises(VERIFY.GateError, match="ledger mapping"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_collection_receipt_must_prove_no_test_call(tmp_path: Path) -> None:
    fixture = _fixture(
        tmp_path,
        [("suite.alpha", "test_a")],
        receipt_overrides={"test_call_executed": True},
    )
    with pytest.raises(VERIFY.GateError, match="receipt outcome"):
        VERIFY.load_contract(fixture.contract)

    deselected_prefix = CONTRACT.EXPECTED_DESELECTED_NODES[0]
    deselected_nodeid = f"{deselected_prefix}[a::b]"
    deselected_fixture = _fixture(
        tmp_path,
        [("suite.alpha", "test_deselected[a::b]")],
        nodeids=[deselected_nodeid],
    )
    with pytest.raises(VERIFY.GateError, match="escapes the frozen selection"):
        VERIFY.load_contract(deselected_fixture.contract)

    valid = _fixture(tmp_path, [("suite.alpha", "test_a")])
    receipt = json.loads(valid.collection_receipt.read_text(encoding="ascii"))
    envelope = json.loads(valid.contract.read_text(encoding="ascii"))
    record = envelope["record"]
    assert isinstance(record, dict)
    ledger_raw = valid.ledger.read_bytes()
    ledger_header, _records_value = VERIFY._parse_collection_ledger(
        ledger_raw,
        record=record,
    )

    def replaced(keys: tuple[str, ...], value: object) -> dict[str, object]:
        result = json.loads(json.dumps(receipt))
        cursor = result
        for key in keys[:-1]:
            child = cursor[key]
            assert isinstance(child, dict)
            cursor = child
        cursor[keys[-1]] = value
        return result

    command = receipt["command"]
    assert isinstance(command, dict)
    argv = command["argv"]
    assert isinstance(argv, list)
    argument_mutations = []
    for index, option in (
        (2, "--rootdir=/srv/wafer-qeq/wrong-origin"),
        (3, "--confcutdir=/srv/wafer-qeq/wrong-origin"),
        (
            17,
            "--basetemp=/srv/wafer-qeq/collection-evidence/wrong-root/pytest-basetemp",
        ),
    ):
        changed = list(argv)
        changed[index] = option
        argument_mutations.append(
            (f"argv-{index}", replaced(("command", "argv"), changed))
        )

    invalid_receipts = [
        ("receipt-version", replaced(("version",), 1)),
        (
            "path-semantics",
            replaced(("path_semantics",), "current-workspace-paths"),
        ),
        (
            "noncanonical-workspace",
            replaced(
                ("workspace",),
                "/srv/wafer-qeq/origin/../collection-origin",
            ),
        ),
        (
            "command-cwd",
            replaced(("command", "cwd"), "/srv/wafer-qeq/wrong-origin"),
        ),
        *argument_mutations,
        (
            "home-overlaps-origin",
            replaced(
                ("environment", "HOME"),
                "/srv/wafer-qeq/collection-origin/exp016-g1-collect-overlap/home",
            ),
        ),
        (
            "path-tail",
            replaced(
                ("environment", "PATH"),
                "/usr/bin:/usr/local/sbin:/usr/local/bin:"
                "/usr/sbin:/usr/bin:/sbin:/wrong-bin",
            ),
        ),
        (
            "pythonpath",
            replaced(
                ("environment", "PYTHONPATH"),
                "/srv/wafer-qeq/wrong-origin/src",
            ),
        ),
        (
            "tmpdir",
            replaced(
                ("environment", "TMPDIR"),
                "/srv/wafer-qeq/collection-evidence/"
                "exp016-g1-collect-fixture/wrong-tmp",
            ),
        ),
        (
            "xdg-cache",
            replaced(
                ("environment", "XDG_CACHE_HOME"),
                "/srv/wafer-qeq/collection-evidence/"
                "exp016-g1-collect-fixture/wrong-cache",
            ),
        ),
        (
            "ledger",
            replaced(
                ("ledger", "path"),
                "/srv/wafer-qeq/collection-evidence/wrong-ledger.jsonl",
            ),
        ),
        (
            "runner-noncanonical",
            replaced(
                ("runner", "path"),
                "/srv/wafer-qeq/collection-origin/tools/../tools/"
                "run_exp016_g1_source_gate.py",
            ),
        ),
        (
            "collector",
            replaced(
                ("collector", "path"),
                "/srv/wafer-qeq/collection-origin/tools/wrong-collector.py",
            ),
        ),
        (
            "stdout",
            replaced(("stdout",), {"unretained_diagnostic": "forged"}),
        ),
        (
            "stderr",
            replaced(("stderr",), {"unretained_diagnostic": "forged"}),
        ),
    ]
    for _label, invalid_receipt in invalid_receipts:
        with pytest.raises(VERIFY.GateError, match="collection receipt"):
            VERIFY._validate_collection_receipt(
                _canonical(invalid_receipt) + b"\n",
                workspace=valid.workspace,
                record=record,
                ledger_raw=ledger_raw,
                ledger_header=ledger_header,
            )


def test_collection_ledger_and_receipt_are_rechecked_after_load(
    tmp_path: Path,
) -> None:
    fixture, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    fixture.ledger.write_bytes(fixture.ledger.read_bytes() + b" ")
    junit = _junit(
        tmp_path,
        '<testcase classname="suite.alpha" name="test_a" />',
    )
    with pytest.raises(VERIFY.GateError, match="byte binding"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_collection_source_evidence_is_rechecked_after_load(
    tmp_path: Path,
) -> None:
    fixture, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    runner = fixture.workspace / "tools/run_exp016_g1_source_gate.py"
    runner.write_bytes(b"# changed after collection\n")
    junit = _junit(
        tmp_path,
        '<testcase classname="suite.alpha" name="test_a" />',
    )
    with pytest.raises(VERIFY.GateError, match="runner byte evidence"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_contract_object_must_be_loaded_and_remain_self_hashed(tmp_path: Path) -> None:
    fixture, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = _junit(
        tmp_path,
        '<testcase classname="suite.alpha" name="test_a" />',
    )
    with pytest.raises(VERIFY.GateError, match="exact object"):
        VERIFY.verify_junit(
            junit,
            json.loads(fixture.contract.read_text(encoding="ascii")),
            pytest_exit_code=0,
        )
    contract["record"]["junit_ledger"]["expected_passed"] = 2
    with pytest.raises(VERIFY.GateError, match="rejected after load"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_unsafe_or_ambiguous_xml_is_rejected(tmp_path: Path) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = tmp_path / "junit.xml"
    junit.write_text(
        '<!DOCTYPE x [<!ENTITY y "z">]><testsuites><testsuite>'
        '<testcase classname="suite.alpha" name="test_a" />'
        "</testsuite></testsuites>",
        encoding="utf-8",
    )
    with pytest.raises(VERIFY.GateError, match="DTD or entity"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)
    junit.write_text(
        '<testsuites><testsuite name="exp016-g1-source-v4" tests="1" '
        'failures="0" errors="0" skipped="0">'
        '<testcase classname="suite.alpha" /></testsuite></testsuites>',
        encoding="utf-8",
    )
    with pytest.raises(VERIFY.GateError, match="identity"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_utf16_dtd_and_entity_expansion_are_rejected_before_parse(
    tmp_path: Path,
) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = tmp_path / "junit.xml"
    text = (
        '<?xml version="1.0" encoding="UTF-16"?>'
        '<!DOCTYPE x [<!ENTITY y "test_a">]>'
        '<testsuites><testsuite name="exp016-g1-source-v4" tests="1" '
        'failures="0" errors="0" skipped="0">'
        '<testcase classname="suite.alpha" name="&y;" />'
        "</testsuite></testsuites>"
    )
    junit.write_bytes(text.encode("utf-16"))
    with pytest.raises(VERIFY.GateError, match="strict UTF-8"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_contradictory_suite_counters_and_case_status_are_rejected(
    tmp_path: Path,
) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = tmp_path / "junit.xml"
    junit.write_text(
        '<testsuites><testsuite name="exp016-g1-source-v4" tests="1" '
        'failures="1" errors="0" skipped="0">'
        '<testcase classname="suite.alpha" name="test_a" />'
        "</testsuite></testsuites>",
        encoding="utf-8",
    )
    with pytest.raises(VERIFY.GateError, match="non-pass count"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)
    junit.write_text(
        '<testsuites><testsuite name="exp016-g1-source-v4" tests="1" '
        'failures="0" errors="0" skipped="0">'
        '<testcase classname="suite.alpha" name="test_a" '
        'status="notrun" result="skipped" /></testsuite></testsuites>',
        encoding="utf-8",
    )
    with pytest.raises(VERIFY.GateError, match="ambiguous status"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


@pytest.mark.parametrize("exit_code", (1, 5, False, True))
def test_nonzero_or_boolean_pytest_exit_code_is_rejected(
    tmp_path: Path,
    exit_code: object,
) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = _junit(
        tmp_path,
        '<testcase classname="suite.alpha" name="test_a" />',
    )
    with pytest.raises(VERIFY.GateError, match="exit code"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=exit_code)


def test_contract_rejects_duplicates_noncanonical_and_wrong_record_hash(
    tmp_path: Path,
) -> None:
    fixture = _fixture(tmp_path, [("suite.alpha", "test_a")])
    fixture.contract.write_text(
        '{"schema":"x","schema":"y","version":2,"record":{},'
        '"record_sha256":"' + ZERO_SHA + '"}',
        encoding="utf-8",
    )
    with pytest.raises(VERIFY.GateError, match="duplicate JSON"):
        VERIFY.load_contract(fixture.contract)

    fixture = _fixture(tmp_path, [("suite.alpha", "test_a")])
    value = json.loads(fixture.contract.read_text(encoding="ascii"))
    value["record_sha256"] = ZERO_SHA
    fixture.contract.write_bytes(_canonical(value))
    with pytest.raises(VERIFY.GateError, match="record SHA-256 differs"):
        VERIFY.load_contract(fixture.contract)

    fixture = _fixture(tmp_path, [("suite.alpha", "test_a")])
    fixture.contract.write_bytes(fixture.contract.read_bytes() + b"\n")
    with pytest.raises(VERIFY.GateError, match="noncanonical"):
        VERIFY.load_contract(fixture.contract)


def test_contract_must_use_frozen_source_resident_path(tmp_path: Path) -> None:
    fixture = _fixture(tmp_path, [("suite.alpha", "test_a")])
    moved = fixture.workspace / "contract.json"
    moved.write_bytes(fixture.contract.read_bytes())
    with pytest.raises(VERIFY.GateError, match="frozen source-resident path"):
        VERIFY.load_contract(moved)


def test_contract_and_junit_reject_nonregular_inputs(tmp_path: Path) -> None:
    contract_directory = tmp_path / "contract-directory"
    contract_directory.mkdir()
    with pytest.raises(VERIFY.GateError, match="regular file"):
        VERIFY.load_contract(contract_directory)

    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit_directory = tmp_path / "junit-directory"
    junit_directory.mkdir()
    with pytest.raises(VERIFY.GateError, match="regular file"):
        VERIFY.verify_junit(junit_directory, contract, pytest_exit_code=0)


def test_junit_symlink_is_rejected(tmp_path: Path) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    target = _junit(
        tmp_path,
        '<testcase classname="suite.alpha" name="test_a" />',
    )
    link = tmp_path / "junit-link.xml"
    try:
        link.symlink_to(target)
    except OSError as error:
        pytest.skip(f"symlink creation is unavailable: {error}")
    with pytest.raises(VERIFY.GateError, match="regular file"):
        VERIFY.verify_junit(link, contract, pytest_exit_code=0)


def test_namespaced_status_metadata_is_rejected(tmp_path: Path) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = tmp_path / "namespaced.xml"
    junit.write_text(
        '<testsuites xmlns:x="urn:waferqeq:adversarial"><testsuite '
        'name="exp016-g1-source-v4" tests="1" failures="0" errors="0" '
        'skipped="0"><testcase classname="suite.alpha" name="test_a" '
        'x:status="notrun" /></testsuite></testsuites>',
        encoding="utf-8",
    )
    with pytest.raises(VERIFY.GateError, match="namespaces are forbidden"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_testsuites_aggregate_counters_are_rejected(tmp_path: Path) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = tmp_path / "aggregate.xml"
    junit.write_text(
        '<testsuites tests="1" failures="1" errors="0" skipped="0">'
        '<testsuite name="exp016-g1-source-v4" tests="1" failures="0" '
        'errors="0" skipped="0"><testcase classname="suite.alpha" '
        'name="test_a" /></testsuite></testsuites>',
        encoding="utf-8",
    )
    with pytest.raises(VERIFY.GateError, match="testsuites attribute shape"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


@pytest.mark.parametrize(
    ("suite_attribute", "case_attribute", "message"),
    (
        (' status="failed"', "", "suite attribute shape"),
        ("", ' outcome="skipped"', "testcase attribute shape"),
    ),
)
def test_unfrozen_outcome_attributes_are_rejected(
    tmp_path: Path,
    suite_attribute: str,
    case_attribute: str,
    message: str,
) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = tmp_path / "outcome-attribute.xml"
    junit.write_text(
        '<testsuites><testsuite name="exp016-g1-source-v4" tests="1" '
        f'failures="0" errors="0" skipped="0"{suite_attribute}>'
        f'<testcase classname="suite.alpha" name="test_a"{case_attribute} />'
        "</testsuite></testsuites>",
        encoding="utf-8",
    )
    with pytest.raises(VERIFY.GateError, match=message):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


@pytest.mark.parametrize(
    "auxiliary",
    ("<properties/>", "<system-out>leaked</system-out>", "<system-err/>"),
)
def test_junit_auxiliary_output_is_rejected(
    tmp_path: Path,
    auxiliary: str,
) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = _junit(
        tmp_path,
        auxiliary + '<testcase classname="suite.alpha" name="test_a" />',
    )
    with pytest.raises(VERIFY.GateError, match="unsupported child"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_zero_disabled_count_and_wrong_suite_name_are_rejected(
    tmp_path: Path,
) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = tmp_path / "suite-metadata.xml"
    junit.write_text(
        '<testsuites><testsuite name="exp016-g1-source-v4" disabled="0" '
        'tests="1" failures="0" errors="0" skipped="0">'
        '<testcase classname="suite.alpha" name="test_a" />'
        "</testsuite></testsuites>",
        encoding="utf-8",
    )
    with pytest.raises(VERIFY.GateError, match="disabled tests"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)
    with pytest.raises(VERIFY.GateError, match="suite name differs"):
        VERIFY.verify_junit(
            _junit(
                tmp_path,
                '<testcase classname="suite.alpha" name="test_a" />',
                suite_name="other",
            ),
            contract,
            pytest_exit_code=0,
        )


def test_xml_depth_and_element_count_limits_are_enforced(tmp_path: Path) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    junit = tmp_path / "resource-limit.xml"
    depth = VERIFY.MAX_XML_DEPTH + 1
    junit.write_text("<x>" * depth + "</x>" * depth, encoding="utf-8")
    with pytest.raises(VERIFY.GateError, match="nesting depth"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)
    children = "<x/>" * VERIFY.MAX_XML_ELEMENTS
    junit.write_text(f"<testsuites>{children}</testsuites>", encoding="utf-8")
    with pytest.raises(VERIFY.GateError, match="element count"):
        VERIFY.verify_junit(junit, contract, pytest_exit_code=0)


def test_control_characters_in_testcase_identity_are_rejected(
    tmp_path: Path,
) -> None:
    _fixture_value, contract = _loaded(tmp_path, [("suite.alpha", "test_a")])
    invalid_values = (
        "test&#9;a",
        "test&#127;a",
        "x" * (VERIFY.MAX_TESTCASE_TEXT_CHARS + 1),
    )
    for attribute in ("classname", "name"):
        for value in invalid_values:
            attributes = {"classname": "suite.alpha", "name": "test_a"}
            attributes[attribute] = value
            junit = _junit(
                tmp_path,
                "<testcase "
                f'classname="{attributes["classname"]}" '
                f'name="{attributes["name"]}" />',
            )
            with pytest.raises(
                VERIFY.GateError,
                match="identity is absent or unsafe",
            ):
                VERIFY.verify_junit(junit, contract, pytest_exit_code=0)

    oversized = "x" * (VERIFY.MAX_TESTCASE_TEXT_CHARS + 1)
    oversized_ledger_fields = (
        ("classname", [(oversized, "test_a")], None),
        ("name", [("suite.alpha", oversized)], None),
        ("nodeid", [("suite.alpha", "test_a")], [oversized]),
    )
    for field, identities, nodeids in oversized_ledger_fields:
        oversized_fixture = _fixture(
            tmp_path,
            identities,
            nodeids=nodeids,
        )
        with pytest.raises(
            VERIFY.GateError,
            match=rf"ledger {field} is absent or unsafe",
        ):
            VERIFY.load_contract(oversized_fixture.contract)


def test_cli_rejection_is_bounded_and_has_no_traceback(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    junit = _junit(
        tmp_path,
        '<testcase classname="suite.alpha" name="test_a" />',
    )
    status = VERIFY.main(
        [
            "--contract",
            str(tmp_path / "absent-contract.json"),
            "--junit",
            str(junit),
            "--pytest-exit-code",
            "0",
        ]
    )
    captured = capsys.readouterr()
    assert status == 2
    assert captured.out == ""
    assert captured.err.startswith("G1 JUnit gate rejected: ")
    assert "Traceback" not in captured.err
    assert len(captured.err) <= 540
