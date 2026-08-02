"""Adversarial tests for the canonical Experiment016 G1 v6 contract."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import importlib
import json
from pathlib import Path, PurePosixPath

import pytest


CONTRACT = importlib.import_module("tools.exp016_g1_contract")
MINT = importlib.import_module("tools.mint_exp016_g1_contract")
ZERO_SHA256 = "0" * 64
V2_FAILURE_RECORD_SHA256 = (
    "2e96ce118b4e8a1ed3303e4d78f5b5f44218df036909e72fdef1c52794954dd3"
)


def _digest(value: object) -> str:
    return hashlib.sha256(CONTRACT.canonical_json_bytes(value)).hexdigest()


def _record() -> dict[str, object]:
    environment_template = dict(CONTRACT.FIXED_ENVIRONMENT)
    environment_template.update(CONTRACT.DYNAMIC_ENVIRONMENT)
    argv = list(CONTRACT.EXPECTED_NORMALIZED_ARGV)
    return {
        "schema": CONTRACT.RECORD_SCHEMA,
        "version": CONTRACT.VERSION,
        "gate_id": CONTRACT.GATE_ID,
        "frozen_at_utc": "2026-07-28T18:00:00Z",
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
                "qualified_g1_predecessor_ancestry_required": True,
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
            "control_bindings": {
                role: {"path": path, "sha256": ZERO_SHA256}
                for role, path in CONTRACT.CONTROL_BINDING_PATHS.items()
            },
            "dependency_locks": {
                "development": {
                    "path": "requirements/linux-py312-dev-formal.txt",
                    "sha256": ZERO_SHA256,
                },
                "runtime_constraints": {
                    "path": "requirements/linux-py312-runtime-constraints.txt",
                    "sha256": ZERO_SHA256,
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
            "trust_documents": [
                {
                    "role": role,
                    "path": path,
                    "sha256": (
                        V2_FAILURE_RECORD_SHA256
                        if role == "failed_v2_ci_campaign_record"
                        else ZERO_SHA256
                    ),
                }
                for role, path in CONTRACT.TRUST_DOCUMENT_PATHS
            ],
        },
        "source_manifest": {
            "path": CONTRACT.SOURCE_MANIFEST_PATH,
            "schema": CONTRACT.SOURCE_MANIFEST_SCHEMA,
            "inventory_scope": CONTRACT.SOURCE_INVENTORY_SCOPE,
            "mode_scope": CONTRACT.SOURCE_MODE_SCOPE,
            "hash_algorithm": "sha256",
            "raw_sha256": ZERO_SHA256,
            "size_bytes": 4096,
            "entry_count": 128,
            "records_digest_scope": CONTRACT.SOURCE_RECORDS_DIGEST_SCOPE,
            "records_sha256": ZERO_SHA256,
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
            "normalized_argv": argv,
            "normalized_argv_sha256": _digest(argv),
            "cwd": "{workspace}",
            "shell": False,
        },
        "environment": {
            "constructed_without_inheritance": True,
            "static_values": dict(CONTRACT.FIXED_ENVIRONMENT),
            "dynamic_values": dict(CONTRACT.DYNAMIC_ENVIRONMENT),
            "expected_key_count": len(environment_template),
            "canonical_template_sha256": _digest(environment_template),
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
        "junit_ledger": {
            "collection_mode": "pytest-collect-only-no-test-call-v1",
            "collection_ledger_path": CONTRACT.COLLECTION_LEDGER_PATH,
            "collection_ledger_raw_sha256": ZERO_SHA256,
            "collection_ledger_size_bytes": 8192,
            "collection_receipt_path": CONTRACT.COLLECTION_RECEIPT_PATH,
            "collection_receipt_raw_sha256": ZERO_SHA256,
            "collection_receipt_size_bytes": 4096,
            "digest_scope": CONTRACT.TESTCASE_DIGEST_SCOPE,
            "nodeid_digest_scope": CONTRACT.NODEID_DIGEST_SCOPE,
            "nodeid_sha256": ZERO_SHA256,
            "expected_root": "testsuites",
            "expected_suite_count": 1,
            "expected_suite_name": "exp016-g1-source-v4",
            "expected_passed": 256,
            "passed_testcase_tuples_sha256": ZERO_SHA256,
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
            "runner_receipt_path_semantics": (CONTRACT.RUNNER_RECEIPT_PATH_SEMANTICS),
        },
        "authorization": dict(CONTRACT.AUTHORIZATION),
    }


def _envelope() -> dict[str, object]:
    record = _record()
    return {
        "schema": CONTRACT.SCHEMA,
        "version": CONTRACT.VERSION,
        "record": record,
        "record_sha256": _digest(record),
    }


def _rehash(envelope: dict[str, object]) -> None:
    envelope["record_sha256"] = _digest(envelope["record"])


def _write(
    tmp_path: Path,
    envelope: dict[str, object] | None = None,
    *,
    payload: bytes | None = None,
    name: str = "contract.json",
) -> Path:
    path = tmp_path / name
    if payload is None:
        payload = CONTRACT.canonical_json_bytes(
            _envelope() if envelope is None else envelope
        )
    path.write_bytes(payload)
    return path


def test_full_v2_envelope_is_canonical_ascii_self_hashed_and_loadable(tmp_path):
    envelope = _envelope()
    path = _write(tmp_path, envelope)
    payload = path.read_bytes()
    loaded = CONTRACT.load_contract(path)

    assert payload == CONTRACT.canonical_json_bytes(envelope)
    assert payload.isascii()
    assert not payload.endswith(b"\n")
    assert loaded == envelope
    assert CONTRACT.contract_record(loaded) == envelope["record"]
    assert loaded["record_sha256"] == _digest(loaded["record"])
    assert len(CONTRACT.EXPECTED_TEST_FILES) == 22


@pytest.mark.parametrize("suffix", (b"\n", b"\r\n", b" "))
def test_contract_rejects_any_trailing_bytes(tmp_path, suffix):
    payload = CONTRACT.canonical_json_bytes(_envelope()) + suffix
    with pytest.raises(CONTRACT.ContractError, match="noncanonical|trailing"):
        CONTRACT.load_contract(_write(tmp_path, payload=payload))


def test_contract_rejects_pretty_or_raw_unicode_json(tmp_path):
    envelope = _envelope()
    pretty = json.dumps(envelope, ensure_ascii=True, sort_keys=True).encode("ascii")
    with pytest.raises(CONTRACT.ContractError, match="noncanonical"):
        CONTRACT.load_contract(_write(tmp_path, payload=pretty))

    raw_unicode = json.dumps(
        envelope,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    assert raw_unicode != CONTRACT.canonical_json_bytes(envelope)
    with pytest.raises(CONTRACT.ContractError, match="noncanonical"):
        CONTRACT.load_contract(
            _write(tmp_path, payload=raw_unicode, name="unicode.json")
        )


def test_duplicate_json_fields_are_rejected_before_shape_validation(tmp_path):
    payload = b'{"schema":"first","schema":"second"}'
    with pytest.raises(CONTRACT.ContractError, match="duplicate JSON field: schema"):
        CONTRACT.load_contract(_write(tmp_path, payload=payload))


@pytest.mark.parametrize("token", (b"NaN", b"Infinity", b"-Infinity"))
def test_nonfinite_json_numbers_are_rejected(tmp_path, token):
    payload = b'{"value":' + token + b"}"
    with pytest.raises(CONTRACT.ContractError, match="non-finite"):
        CONTRACT.load_contract(_write(tmp_path, payload=payload))


def test_utf8_bom_is_rejected(tmp_path):
    payload = b"\xef\xbb\xbf" + CONTRACT.canonical_json_bytes(_envelope())
    with pytest.raises(CONTRACT.ContractError, match="BOM"):
        CONTRACT.load_contract(_write(tmp_path, payload=payload))


def test_contract_symlink_is_rejected(tmp_path):
    target = _write(tmp_path, name="target.json")
    link = tmp_path / "contract-link.json"
    try:
        link.symlink_to(target)
    except OSError as error:
        pytest.skip(f"symlink creation is unavailable: {error}")
    with pytest.raises(CONTRACT.ContractError, match="regular file"):
        CONTRACT.load_contract(link)


def test_record_mutation_without_rehash_is_rejected(tmp_path):
    envelope = _envelope()
    envelope["record"]["frozen_at_utc"] = "2026-07-29T18:00:00Z"
    with pytest.raises(CONTRACT.ContractError, match="record SHA-256 differs"):
        CONTRACT.load_contract(_write(tmp_path, envelope))


def test_owner_and_g0_parent_object_are_exact(tmp_path):
    envelope = _envelope()
    record = envelope["record"]
    assert record["owner"] == {
        "name": "Eyüp Başaran",
        "github": "eyupbasaran",
        "email": "ebasaran21@ku.edu.tr",
    }
    assert (
        record["repository"]["g0_parent"]["tag_object"]
        == "c12837f173799602ae19e7232279c9ec08cb610a"
    )

    wrong_owner = deepcopy(envelope)
    wrong_owner["record"]["owner"]["github"] = "another-owner"
    _rehash(wrong_owner)
    with pytest.raises(CONTRACT.ContractError, match="owner.github"):
        CONTRACT.load_contract(_write(tmp_path, wrong_owner, name="owner.json"))

    old_tag_oid = deepcopy(envelope)
    old_tag_oid["record"]["repository"]["g0_parent"]["tag_object"] = (
        "5f4857578671df06984a940af7d2f5be2915a83b"
    )
    _rehash(old_tag_oid)
    with pytest.raises(CONTRACT.ContractError, match="differs from G0"):
        CONTRACT.load_contract(_write(tmp_path, old_tag_oid, name="g0.json"))


def test_g1_tag_policy_is_annotated_but_intentionally_unsigned(tmp_path):
    envelope = _envelope()
    policy = envelope["record"]["repository"]["g1_tag_policy"]
    assert policy["annotated_required"] is True
    assert policy["signature_required"] is False
    assert policy["failed_v3_pretag_record_sha256_in_message_required"] is True
    assert policy["qualified_g1_predecessor_ancestry_required"] is True
    assert policy["prior_qualified_tag_object_in_message_required"] is True
    assert policy["canonical_source_gate_receipt_replica_in_message_required"] is True
    assert policy["canonical_source_gate_receipt_sha256_in_message_required"] is True
    assert (
        policy["canonical_source_gate_outer_result_sha256_in_message_required"] is True
    )

    signed = deepcopy(envelope)
    signed["record"]["repository"]["g1_tag_policy"]["signature_required"] = True
    _rehash(signed)
    with pytest.raises(CONTRACT.ContractError, match="signature_required"):
        CONTRACT.load_contract(_write(tmp_path, signed, name="signed.json"))

    lightweight = deepcopy(envelope)
    lightweight["record"]["repository"]["g1_tag_policy"]["annotated_required"] = False
    _rehash(lightweight)
    with pytest.raises(CONTRACT.ContractError, match="annotated_required"):
        CONTRACT.load_contract(_write(tmp_path, lightweight, name="lightweight.json"))

    missing_failed_pretag_binding = deepcopy(envelope)
    missing_failed_pretag_binding["record"]["repository"]["g1_tag_policy"][
        "failed_v3_pretag_record_sha256_in_message_required"
    ] = False
    _rehash(missing_failed_pretag_binding)
    with pytest.raises(CONTRACT.ContractError, match="failed_v3_pretag_record"):
        CONTRACT.load_contract(
            _write(
                tmp_path,
                missing_failed_pretag_binding,
                name="missing-failed-pretag-binding.json",
            )
        )


def test_qualified_v3_predecessor_custody_is_exact(tmp_path):
    envelope = _envelope()
    predecessor = envelope["record"]["repository"]["qualified_g1_predecessor"]
    assert predecessor["tag_object"] == ("7fa1b0842d6886ada38cbb14c09da9c647e70dff")
    assert predecessor["github_run_id"] == 30439974088
    assert predecessor["github_job_id"] == 90536676339
    assert predecessor["github_artifact_id"] == 8719024467
    assert predecessor["canonical_source_gate_receipt_replica"] == 1
    assert predecessor["canonical_source_gate_receipt_sha256"] == (
        "c1e04a0b04b8e19dae8335f49a49744b66299a8d84d9f1e48b5c98236da2e98b"
    )
    assert predecessor["source_gate_status"] == "pass"
    assert predecessor["source_gate_outcome"] == "source-gate-passed"

    tampered = deepcopy(envelope)
    tampered["record"]["repository"]["qualified_g1_predecessor"][
        "canonical_source_gate_receipt_replica"
    ] = 2
    _rehash(tampered)
    with pytest.raises(CONTRACT.ContractError, match="receipt_replica"):
        CONTRACT.load_contract(_write(tmp_path, tampered, name="predecessor.json"))


def test_source_manifest_binding_has_exact_scope_hash_and_control_exclusions(
    tmp_path,
):
    envelope = _envelope()
    manifest = envelope["record"]["source_manifest"]
    assert set(manifest) == {
        "path",
        "schema",
        "inventory_scope",
        "mode_scope",
        "hash_algorithm",
        "raw_sha256",
        "size_bytes",
        "entry_count",
        "records_digest_scope",
        "records_sha256",
        "control_paths_excluded_from_records",
    }
    assert manifest["schema"] == "waferqeq.exp016.g1-source-manifest.v2"
    assert manifest["inventory_scope"] == CONTRACT.SOURCE_INVENTORY_SCOPE
    assert manifest["mode_scope"] == CONTRACT.SOURCE_MODE_SCOPE
    assert manifest["hash_algorithm"] == "sha256"
    assert manifest["control_paths_excluded_from_records"] == [
        CONTRACT.CONTRACT_PATH,
        CONTRACT.SOURCE_MANIFEST_PATH,
    ]

    escaped = deepcopy(envelope)
    escaped["record"]["source_manifest"]["path"] = "../manifest.jsonl"
    _rehash(escaped)
    with pytest.raises(CONTRACT.ContractError, match="relative POSIX path"):
        CONTRACT.load_contract(_write(tmp_path, escaped, name="escape.json"))

    missing_scope = deepcopy(envelope)
    del missing_scope["record"]["source_manifest"]["mode_scope"]
    _rehash(missing_scope)
    with pytest.raises(CONTRACT.ContractError, match="key set differs"):
        CONTRACT.load_contract(
            _write(tmp_path, missing_scope, name="missing-mode-scope.json")
        )

    wrong_scope = deepcopy(envelope)
    wrong_scope["record"]["source_manifest"]["mode_scope"] = "ambient-full-posix-mode"
    _rehash(wrong_scope)
    with pytest.raises(CONTRACT.ContractError, match="mode_scope"):
        CONTRACT.load_contract(_write(tmp_path, wrong_scope, name="mode-scope.json"))

    extra = deepcopy(envelope)
    extra["record"]["source_manifest"]["unexpected"] = True
    _rehash(extra)
    with pytest.raises(CONTRACT.ContractError, match="key set differs"):
        CONTRACT.load_contract(_write(tmp_path, extra, name="extra.json"))


def test_all_eight_execution_control_bindings_are_exact_and_hash_bound(tmp_path):
    envelope = _envelope()
    bindings = envelope["record"]["repository"]["control_bindings"]
    assert bindings.keys() == CONTRACT.CONTROL_BINDING_PATHS.keys()
    assert len(bindings) == 9
    assert bindings["source_manifest_builder"]["path"] == (
        "tools/build_exp016_g1_source_manifest.py"
    )
    assert bindings["contract_minter"]["path"] == ("tools/mint_exp016_g1_contract.py")

    missing = deepcopy(envelope)
    del missing["record"]["repository"]["control_bindings"]["runner"]
    _rehash(missing)
    with pytest.raises(CONTRACT.ContractError, match="key set differs"):
        CONTRACT.load_contract(_write(tmp_path, missing, name="missing.json"))

    wrong_path = deepcopy(envelope)
    wrong_path["record"]["repository"]["control_bindings"]["source_manifest_builder"][
        "path"
    ] = "tools/other.py"
    _rehash(wrong_path)
    with pytest.raises(CONTRACT.ContractError, match="frozen path"):
        CONTRACT.load_contract(_write(tmp_path, wrong_path, name="wrong-path.json"))


def test_junit_ledger_has_exact_final_19_key_artifact_binding(tmp_path):
    envelope = _envelope()
    ledger = envelope["record"]["junit_ledger"]
    expected_keys = {
        "collection_mode",
        "collection_ledger_path",
        "collection_ledger_raw_sha256",
        "collection_ledger_size_bytes",
        "collection_receipt_path",
        "collection_receipt_raw_sha256",
        "collection_receipt_size_bytes",
        "digest_scope",
        "nodeid_digest_scope",
        "nodeid_sha256",
        "expected_root",
        "expected_suite_count",
        "expected_suite_name",
        "expected_passed",
        "passed_testcase_tuples_sha256",
        "expected_failures",
        "expected_errors",
        "expected_skipped",
        "expected_disabled",
    }
    assert set(ledger) == expected_keys
    assert len(ledger) == 19
    assert ledger["collection_ledger_path"] == CONTRACT.COLLECTION_LEDGER_PATH
    assert ledger["collection_receipt_path"] == CONTRACT.COLLECTION_RECEIPT_PATH

    bad_hash = deepcopy(envelope)
    bad_hash["record"]["junit_ledger"]["collection_receipt_raw_sha256"] = "A" * 64
    _rehash(bad_hash)
    with pytest.raises(CONTRACT.ContractError, match="lowercase SHA-256"):
        CONTRACT.load_contract(_write(tmp_path, bad_hash, name="hash.json"))

    boolean_size = deepcopy(envelope)
    boolean_size["record"]["junit_ledger"]["collection_ledger_size_bytes"] = True
    _rehash(boolean_size)
    with pytest.raises(CONTRACT.ContractError, match="must be an integer"):
        CONTRACT.load_contract(_write(tmp_path, boolean_size, name="boolean-size.json"))


def test_authorization_and_nested_key_sets_are_exact(tmp_path):
    envelope = _envelope()
    enabled = deepcopy(envelope)
    enabled["record"]["authorization"]["simulator_launch"] = True
    _rehash(enabled)
    with pytest.raises(CONTRACT.ContractError, match="simulator_launch"):
        CONTRACT.load_contract(_write(tmp_path, enabled, name="enabled.json"))

    integer_false = deepcopy(envelope)
    integer_false["record"]["authorization"]["wse_launch"] = 0
    _rehash(integer_false)
    with pytest.raises(CONTRACT.ContractError, match="exactly False"):
        CONTRACT.load_contract(
            _write(tmp_path, integer_false, name="integer-false.json")
        )

    missing = deepcopy(envelope)
    del missing["record"]["receipt_policy"]["retain_all_attempts"]
    _rehash(missing)
    with pytest.raises(CONTRACT.ContractError, match="key set differs"):
        CONTRACT.load_contract(_write(tmp_path, missing, name="missing-policy.json"))


def _assembly_inputs() -> dict[str, object]:
    record = _record()
    return {
        "frozen_at_utc": "2026-07-28T18:00:00Z",
        "source_manifest_binding": deepcopy(record["source_manifest"]),
        "junit_ledger_binding": deepcopy(record["junit_ledger"]),
        "control_sha256": {
            role: hashlib.sha256(f"control:{role}".encode("ascii")).hexdigest()
            for role in CONTRACT.CONTROL_BINDING_PATHS
        },
        "dependency_lock_sha256": {
            role: hashlib.sha256(f"lock:{role}".encode("ascii")).hexdigest()
            for role in MINT.DEPENDENCY_LOCK_PATHS
        },
        "trust_document_sha256": {
            role: hashlib.sha256(f"trust:{role}".encode("ascii")).hexdigest()
            for role, _path in CONTRACT.TRUST_DOCUMENT_PATHS
        },
    }


def _canonical_line(value: object) -> bytes:
    return CONTRACT.canonical_json_bytes(value) + b"\n"


def _write_workspace_file(
    workspace: Path,
    relative: str,
    payload: bytes,
) -> Path:
    path = workspace.joinpath(*Path(relative).parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return path


def _testcase_digest(records: list[dict[str, str]]) -> str:
    rows = sorted(
        _canonical_line([record["classname"], record["name"]]) for record in records
    )
    return hashlib.sha256(b"".join(rows)).hexdigest()


def _nodeid_digest(records: list[dict[str, str]]) -> str:
    rows = sorted(_canonical_line(record["nodeid"]) for record in records)
    return hashlib.sha256(b"".join(rows)).hexdigest()


def _collection_ledger_bytes() -> tuple[bytes, dict[str, object]]:
    records = [
        {
            "schema": "waferqeq.exp016.g1-testcase-ledger-entry.v1",
            "classname": "tests.test_experiment016_device_program",
            "name": "test_minted_identity",
            "nodeid": (
                "tests/test_experiment016_device_program.py::test_minted_identity"
            ),
        }
    ]
    header: dict[str, object] = {
        "schema": "waferqeq.exp016.g1-testcase-ledger-header.v1",
        "version": 1,
        "collection_mode": "pytest-collect-only-no-test-call-v1",
        "entry_count": len(records),
        "tuple_digest_scope": CONTRACT.TESTCASE_DIGEST_SCOPE,
        "tuple_sha256": _testcase_digest(records),
        "nodeid_digest_scope": CONTRACT.NODEID_DIGEST_SCOPE,
        "nodeid_sha256": _nodeid_digest(records),
        "pytest_version": "9.1.1",
        "suite_name": "exp016-g1-source-v4",
        "test_files": list(CONTRACT.EXPECTED_TEST_FILES),
        "deselected_nodes": list(CONTRACT.EXPECTED_DESELECTED_NODES),
        "marker_expression": "not artifact_required",
    }
    return _canonical_line(header) + b"".join(
        _canonical_line(record) for record in records
    ), header


def _file_evidence(path: Path | PurePosixPath, payload: bytes) -> dict[str, object]:
    return {
        "path": str(path),
        "size_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def _collection_receipt_bytes(
    workspace: Path,
    *,
    ledger_raw: bytes,
    ledger_header: dict[str, object],
    runner_raw: bytes,
    collector_raw: bytes,
    overrides: dict[str, object] | None = None,
) -> bytes:
    origin_workspace = PurePosixPath("/srv/waferqeq/mint-origin")
    evidence_root = PurePosixPath("/srv/waferqeq/mint-evidence")
    collection_root = evidence_root / "exp016-g1-collect-fixture"
    python_directory = PurePosixPath("/opt/waferqeq-g1-venv/bin")
    environment = dict(CONTRACT.FIXED_ENVIRONMENT)
    environment.update(
        {
            "HOME": str(collection_root / "home"),
            "PATH": (
                f"{python_directory}:/usr/local/sbin:/usr/local/bin:"
                "/usr/sbin:/usr/bin:/sbin:/bin"
            ),
            "PYTHONPATH": str(origin_workspace / "src"),
            "TMPDIR": str(collection_root / "tmp"),
            "XDG_CACHE_HOME": str(collection_root / "xdg-cache"),
        }
    )
    argv = [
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
        f"--basetemp={collection_root / 'pytest-basetemp'}",
        "--collect-only",
        *(f"--deselect={node}" for node in CONTRACT.EXPECTED_DESELECTED_NODES),
        *CONTRACT.EXPECTED_TEST_FILES,
    ]
    receipt: dict[str, object] = {
        "schema": "waferqeq.exp016.g1-testcase-collection-receipt.v2",
        "version": 2,
        "status": "pass",
        "collection_only": True,
        "test_call_executed": False,
        "started_at_utc": "2026-07-28T17:59:58Z",
        "finished_at_utc": "2026-07-28T17:59:59Z",
        "workspace": str(origin_workspace),
        "path_semantics": "absolute-collection-origin-provenance-with-role-relative-replay-v1",
        "selection": {
            "test_files": list(CONTRACT.EXPECTED_TEST_FILES),
            "deselected_nodes": list(CONTRACT.EXPECTED_DESELECTED_NODES),
            "marker_expression": "not artifact_required",
        },
        "authorization": dict(CONTRACT.AUTHORIZATION),
        "pytest_version": "9.1.1",
        "pytest_exit_code": 0,
        "command": {"argv": argv, "cwd": str(origin_workspace)},
        "environment": environment,
        "collected": ledger_header["entry_count"],
        "tuple_sha256": ledger_header["tuple_sha256"],
        "nodeid_sha256": ledger_header["nodeid_sha256"],
        "ledger": _file_evidence(
            evidence_root / "collection-ledger.jsonl",
            ledger_raw,
        ),
        "runner": _file_evidence(
            origin_workspace / CONTRACT.CONTROL_BINDING_PATHS["runner"],
            runner_raw,
        ),
        "collector": _file_evidence(
            origin_workspace / CONTRACT.CONTROL_BINDING_PATHS["ledger_collector"],
            collector_raw,
        ),
    }
    if overrides:
        receipt.update(overrides)
    return _canonical_line(receipt)


def _minter_workspace(
    tmp_path: Path,
    *,
    receipt_overrides: dict[str, object] | None = None,
) -> tuple[Path, dict[str, bytes]]:
    workspace = (tmp_path / "mint-workspace").resolve()
    workspace.mkdir()
    (workspace / "src").mkdir()
    payloads: dict[str, bytes] = {}

    for role, relative in CONTRACT.CONTROL_BINDING_PATHS.items():
        payload = f"# frozen control {role}\n".encode("ascii")
        _write_workspace_file(workspace, relative, payload)
        payloads[relative] = payload
    for role, relative in MINT.DEPENDENCY_LOCK_PATHS.items():
        payload = f"# frozen lock {role}\n".encode("ascii")
        _write_workspace_file(workspace, relative, payload)
        payloads[relative] = payload
    for role, relative in CONTRACT.TRUST_DOCUMENT_PATHS:
        payload = f"# frozen trust document {role}\n".encode("ascii")
        _write_workspace_file(workspace, relative, payload)
        payloads[relative] = payload

    ledger_raw, ledger_header = _collection_ledger_bytes()
    _write_workspace_file(
        workspace,
        CONTRACT.COLLECTION_LEDGER_PATH,
        ledger_raw,
    )
    payloads[CONTRACT.COLLECTION_LEDGER_PATH] = ledger_raw
    runner_raw = payloads[CONTRACT.CONTROL_BINDING_PATHS["runner"]]
    collector_raw = payloads[CONTRACT.CONTROL_BINDING_PATHS["ledger_collector"]]
    receipt_raw = _collection_receipt_bytes(
        workspace,
        ledger_raw=ledger_raw,
        ledger_header=ledger_header,
        runner_raw=runner_raw,
        collector_raw=collector_raw,
        overrides=receipt_overrides,
    )
    _write_workspace_file(
        workspace,
        CONTRACT.COLLECTION_RECEIPT_PATH,
        receipt_raw,
    )
    payloads[CONTRACT.COLLECTION_RECEIPT_PATH] = receipt_raw

    manifest_raw, _header = MINT._MANIFEST.build_manifest_bytes(
        workspace,
        contract_path=CONTRACT.CONTRACT_PATH,
        manifest_path=CONTRACT.SOURCE_MANIFEST_PATH,
    )
    _write_workspace_file(
        workspace,
        CONTRACT.SOURCE_MANIFEST_PATH,
        manifest_raw,
    )
    payloads[CONTRACT.SOURCE_MANIFEST_PATH] = manifest_raw
    return workspace, payloads


def test_minter_pure_assembly_binds_dynamic_inputs_without_mutation():
    inputs = _assembly_inputs()
    original = deepcopy(inputs)
    envelope = MINT.assemble_contract(**inputs)
    record = CONTRACT.contract_record(envelope)

    assert inputs == original
    assert record["frozen_at_utc"] == inputs["frozen_at_utc"]
    for role, binding in record["repository"]["control_bindings"].items():
        assert binding["sha256"] == inputs["control_sha256"][role]
    for role in MINT.DEPENDENCY_LOCK_PATHS:
        assert (
            record["repository"]["dependency_locks"][role]["sha256"]
            == inputs["dependency_lock_sha256"][role]
        )
    for binding in record["repository"]["trust_documents"]:
        assert binding["sha256"] == inputs["trust_document_sha256"][binding["role"]]
    assert record["repository"]["qualified_g1_predecessor"]["tag_object"] == (
        "7fa1b0842d6886ada38cbb14c09da9c647e70dff"
    )
    assert envelope["record_sha256"] == _digest(record)


@pytest.mark.parametrize(
    ("mutation", "message"),
    (
        ("missing_control", "key set differs"),
        ("bad_timestamp", "frozen_at_utc"),
    ),
)
def test_minter_pure_assembly_rejects_incomplete_or_invalid_inputs(
    mutation,
    message,
):
    inputs = _assembly_inputs()
    if mutation == "missing_control":
        inputs["control_sha256"].pop("runner")
    else:
        inputs["frozen_at_utc"] = "2026-07-28"
    with pytest.raises(MINT.MintError, match=message):
        MINT.assemble_contract(**inputs)


def test_minter_builds_dynamic_hashes_counts_and_canonical_bytes(tmp_path):
    workspace, payloads = _minter_workspace(tmp_path)
    payload, envelope = MINT.build_contract_bytes(
        workspace,
        frozen_at_utc="2026-07-28T18:00:00Z",
    )
    record = CONTRACT.contract_record(envelope)
    manifest_header, _records = MINT._MANIFEST.parse_manifest_bytes(
        payloads[CONTRACT.SOURCE_MANIFEST_PATH]
    )

    assert payload == CONTRACT.canonical_json_bytes(envelope)
    assert payload.isascii()
    assert not payload.endswith(b"\n")
    assert record["source_manifest"]["entry_count"] == manifest_header["entry_count"]
    assert (
        record["source_manifest"]["raw_sha256"]
        == hashlib.sha256(payloads[CONTRACT.SOURCE_MANIFEST_PATH]).hexdigest()
    )
    assert record["junit_ledger"]["expected_passed"] == 1
    assert record["junit_ledger"]["collection_ledger_raw_sha256"] == (
        hashlib.sha256(payloads[CONTRACT.COLLECTION_LEDGER_PATH]).hexdigest()
    )
    assert record["junit_ledger"]["collection_receipt_raw_sha256"] == (
        hashlib.sha256(payloads[CONTRACT.COLLECTION_RECEIPT_PATH]).hexdigest()
    )
    for role, relative in CONTRACT.CONTROL_BINDING_PATHS.items():
        assert (
            record["repository"]["control_bindings"][role]["sha256"]
            == hashlib.sha256(payloads[relative]).hexdigest()
        )
    for role, relative in MINT.DEPENDENCY_LOCK_PATHS.items():
        assert (
            record["repository"]["dependency_locks"][role]["sha256"]
            == hashlib.sha256(payloads[relative]).hexdigest()
        )
    trust_bindings = {
        binding["role"]: binding for binding in record["repository"]["trust_documents"]
    }
    for role, relative in CONTRACT.TRUST_DOCUMENT_PATHS:
        assert (
            trust_bindings[role]["sha256"]
            == hashlib.sha256(payloads[relative]).hexdigest()
        )


def test_minter_atomically_creates_exact_path_and_refuses_overwrite(
    tmp_path,
    monkeypatch,
):
    executing_workspace = Path(MINT.__file__).resolve().parents[1]
    MINT._require_executing_tool_residency(executing_workspace)

    workspace, _payloads = _minter_workspace(tmp_path)
    kwargs = {
        "frozen_at_utc": "2026-07-28T18:00:00Z",
    }
    expected_payload, expected_envelope = MINT.build_contract_bytes(
        workspace,
        **kwargs,
    )
    with pytest.raises(MINT.MintError, match="workspace-resident"):
        MINT.mint_contract(workspace, **kwargs)
    monkeypatch.setattr(
        MINT,
        "_require_executing_tool_residency",
        lambda _workspace: None,
    )
    result = MINT.mint_contract(workspace, **kwargs)
    output = workspace.joinpath(*Path(CONTRACT.CONTRACT_PATH).parts)

    assert output.read_bytes() == expected_payload
    assert CONTRACT.load_contract(output) == expected_envelope
    assert result["contract_path"] == CONTRACT.CONTRACT_PATH
    assert result["contract_sha256"] == hashlib.sha256(expected_payload).hexdigest()
    with pytest.raises(MINT.MintError, match="already exists"):
        MINT.mint_contract(workspace, **kwargs)


def test_minter_rejects_workspace_tamper_against_manifest(tmp_path):
    workspace, _payloads = _minter_workspace(tmp_path)
    runner = workspace.joinpath(*Path(CONTRACT.CONTROL_BINDING_PATHS["runner"]).parts)
    runner.write_bytes(runner.read_bytes() + b"# post-manifest tamper\n")
    with pytest.raises(MINT.MintError, match="source manifest rejected"):
        MINT.build_contract_bytes(
            workspace,
            frozen_at_utc="2026-07-28T18:00:00Z",
        )


def test_minter_rejects_receipt_that_claims_a_test_call(tmp_path):
    workspace, _payloads = _minter_workspace(
        tmp_path,
        receipt_overrides={"test_call_executed": True},
    )
    with pytest.raises(MINT.MintError, match="collection evidence rejected"):
        MINT.build_contract_bytes(
            workspace,
            frozen_at_utc="2026-07-28T18:00:00Z",
        )


def test_minter_refuses_contract_symlink_output(tmp_path):
    workspace, _payloads = _minter_workspace(tmp_path)
    output = workspace.joinpath(*Path(CONTRACT.CONTRACT_PATH).parts)
    target = tmp_path / "outside-contract.json"
    target.write_bytes(b"outside")
    try:
        output.symlink_to(target)
    except OSError as error:
        pytest.skip(f"symlink creation is unavailable: {error}")
    with pytest.raises(MINT.MintError, match="already exists"):
        MINT.mint_contract(
            workspace,
            frozen_at_utc="2026-07-28T18:00:00Z",
        )


def test_minter_cli_host_gate_requires_every_frozen_component():
    exact = {
        "os_name": "posix",
        "sys_platform": "linux",
        "architecture": "x86_64",
        "python_implementation": "cpython",
        "python_version": (3, 12, 3),
        "pytest_version": "9.1.1",
        "os_release": {"ID": "ubuntu", "VERSION_ID": "24.04"},
    }
    MINT._validate_cli_host(**exact)

    mutations = (
        ("os_name", "nt", "Linux/POSIX"),
        ("sys_platform", "darwin", "Linux/POSIX"),
        ("architecture", "aarch64", "x86_64"),
        ("python_implementation", "pypy", "CPython 3.12.3"),
        ("python_version", (3, 12, 4), "CPython 3.12.3"),
        ("pytest_version", "9.1.0", "pytest 9.1.1"),
        (
            "os_release",
            {"ID": "ubuntu", "VERSION_ID": "22.04"},
            "Ubuntu 24.04",
        ),
    )
    for key, value, message in mutations:
        candidate = deepcopy(exact)
        candidate[key] = value
        with pytest.raises(MINT.MintError, match=message):
            MINT._validate_cli_host(**candidate)
