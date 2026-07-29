from __future__ import annotations

import base64
import copy
import hashlib
import importlib
from pathlib import PurePosixPath

import pytest


contract = importlib.import_module("experiments.016_generic_csl_backend.d0_contract")

REPOSITORY_ROOT = "/home/ubuntu/wafer-qeq-d0"
START = "2026-07-29T14:00:00.000000Z"
PROBE_END = "2026-07-29T14:00:01.000000Z"
COMPILE_START = "2026-07-29T14:00:01.100000Z"
END = "2026-07-29T14:00:02.000000Z"


def _stream(payload: bytes) -> dict[str, object]:
    return {
        "captured_base64": base64.b64encode(payload).decode("ascii"),
        "captured_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "total_bytes": len(payload),
        "truncated": False,
    }


def _process(
    *,
    argv: list[str],
    executable: str,
    stdout: bytes,
    started: str,
    ended: str,
    environment_sha256: str,
) -> dict[str, object]:
    return {
        "argv": argv,
        "capture_complete": True,
        "cwd": f"{contract.CAMPAIGN_ROOT}/worker/run-001/source-package",
        "duration_ns": 1,
        "ended_utc": ended,
        "environment_sha256": environment_sha256,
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


def _json_evidence(path: str, value: dict[str, object]) -> dict[str, object]:
    payload = contract.canonical_json_bytes(value) + b"\n"
    return {
        "bytes_base64": base64.b64encode(payload).decode("ascii"),
        "path": path,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _tree_for_receipt(
    raw_payload: bytes,
) -> dict[str, object]:
    directories = [
        {"mode_octal": "0700", "path": "source-package"},
        {"mode_octal": "0700", "path": "source-package/out"},
    ]
    files = [
        {
            "mode_octal": "0600",
            "path": "development-compile-receipt.json",
            "sha256": hashlib.sha256(raw_payload).hexdigest(),
            "size_bytes": len(raw_payload),
        },
        {
            "mode_octal": "0600",
            "path": "source-package/out/bin/out_0_0.elf",
            "sha256": hashlib.sha256(b"elf").hexdigest(),
            "size_bytes": 3,
        },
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
        "complete_tree_sha256": hashlib.sha256(
            contract.canonical_json_bytes(complete)
        ).hexdigest(),
        "directories": directories,
        "entry_count": len(directories) + len(files),
        "file_tree_sha256": hashlib.sha256(
            contract.canonical_json_bytes(identity)
        ).hexdigest(),
        "files": files,
        "root_mode_octal": "0700",
        "total_bytes": len(raw_payload) + 3,
    }


def _worker_receipt(
    probe: dict[str, object],
    compile_process: dict[str, object],
) -> dict[str, object]:
    return {
        "compiled_output": {
            "exists": True,
            "files": [
                {
                    "path": "bin/out_0_0.elf",
                    "sha256": hashlib.sha256(b"elf").hexdigest(),
                    "size_bytes": 3,
                }
            ],
            "integrity_error": None,
            "relative_root": "source-package/out",
            "total_bytes": 3,
            "tree_sha256": "a" * 64,
            "valid": True,
        },
        "compiler": {
            "compile_launcher": {},
            "version_probe": {
                "host_launcher_argv": contract.VERSION_PROBE_ARGV,
                "process": _projection(probe),
                "resolved_path": (
                    f"{REPOSITORY_ROOT}/"
                    f"{contract.CONTROL_BINDINGS['version_probe']['path']}"
                ),
            },
        },
        "host": {},
        "integrity": {},
        "invocation": {
            "argv": contract.COMPILE_ARGV,
            "limits": {},
            "process": _projection(compile_process),
            "shell": False,
            "working_directory": "source-package",
        },
        "outcome": "compile-succeeded-development-only",
        "receipt_schema": contract.WORKER_RECEIPT_SCHEMA,
        "receipt_version": contract.WORKER_RECEIPT_VERSION,
        "source": {},
        "trust": contract.WORKER_TRUST,
        "wrapper": {
            "path": contract.CONTROL_BINDINGS["worker"]["path"],
            "sha256": contract.CONTROL_BINDINGS["worker"]["sha256"],
            "size_bytes": contract.CONTROL_BINDINGS["worker"]["size_bytes"],
        },
    }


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
            "sha256": hashlib.sha256(name.encode("ascii")).hexdigest(),
            "size_bytes": 1,
        }
        for name, path in paths.items()
    }


def _source_qualification(
    *,
    head: str,
    source_tag_object: str,
    tree: str,
) -> dict[str, object]:
    controls = {
        "contract": {
            "path": contract.FROZEN_CONTRACT_PATH,
            "sha256": "1" * 64,
            "size_bytes": 1,
        },
        "pretag_workflow": {
            "path": contract.SOURCE_QUALIFICATION_CONTROL_PATHS["pretag_workflow"],
            "sha256": "8" * 64,
            "size_bytes": 8,
        },
        "protocol": {
            "path": contract.SOURCE_QUALIFICATION_CONTROL_PATHS["protocol"],
            "sha256": "9" * 64,
            "size_bytes": 9,
        },
        "source_manifest": {
            "path": contract.SOURCE_MANIFEST_PATH,
            "sha256": "5" * 64,
            "size_bytes": 1,
        },
        "workflow": {
            "path": contract.SOURCE_QUALIFICATION_CONTROL_PATHS["workflow"],
            "sha256": "a" * 64,
            "size_bytes": 10,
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
                    "digest": "sha256:" + str(replica + 1) * 64,
                    "id": 300 + replica,
                    "name": (
                        "exp016-d0-source-v1-pretag-replica-"
                        f"{replica}-{head}-{pretag_run_id}-1"
                    ),
                    "replica": replica,
                    "size_bytes": 400 + replica,
                }
                for replica in range(1, 4)
            ],
            "designated_replica": 1,
            "job_id": 202,
            "outer_result_sha256": "d" * 64,
            "receipt_sha256": "e" * 64,
            "run_attempt": 1,
            "run_id": pretag_run_id,
            "status": "qualified",
        },
        "tagged": {
            "artifact": {
                "digest": "sha256:" + "f" * 64,
                "id": 503,
                "name": f"exp016-d0-source-v1-{head}-{tagged_run_id}-1",
                "size_bytes": 504,
            },
            "job_id": 502,
            "outer_result_sha256": "b" * 64,
            "receipt_sha256": "c" * 64,
            "run_attempt": 1,
            "run_id": tagged_run_id,
            "source_tag_commit": head,
            "source_tag_object": source_tag_object,
            "source_tag_tree": tree,
            "status": "qualified",
        },
    }


def _receipt() -> dict[str, object]:
    environment = contract.expected_environment(
        campaign_root=str(contract.CAMPAIGN_ROOT),
        repository_root=REPOSITORY_ROOT,
    )
    environment_sha = hashlib.sha256(
        contract.canonical_json_bytes(environment)
    ).hexdigest()
    probe = _process(
        argv=contract.VERSION_PROBE_ARGV,
        executable=(
            f"{REPOSITORY_ROOT}/{contract.CONTROL_BINDINGS['version_probe']['path']}"
        ),
        stdout=contract.EXPECTED_VERSION_STDOUT,
        started=START,
        ended=PROBE_END,
        environment_sha256=environment_sha,
    )
    compile_process = _process(
        argv=contract.COMPILE_ARGV,
        executable=str(contract.CSLC_PATH),
        stdout=b"compiler output\n",
        started=COMPILE_START,
        ended=END,
        environment_sha256=environment_sha,
    )
    raw = _worker_receipt(probe, compile_process)
    raw_payload = contract.canonical_json_bytes(raw) + b"\n"
    tree = _tree_for_receipt(raw_payload)
    importer = {
        "authority": contract.IMPORTER_AUTHORITY,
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
        "observation_schema": contract.IMPORTER_SCHEMA,
        "observation_status": "partial-development-observation",
        "observation_version": contract.IMPORTER_VERSION,
        "receipt": {
            "receipt_identity": {
                "sha256": hashlib.sha256(raw_payload).hexdigest(),
                "size_bytes": len(raw_payload),
            }
        },
        "source_package": {},
        "unknown_or_unverified": ["compiler facts remain hostile"],
    }
    controls = {}
    for role, binding in contract.CONTROL_BINDINGS.items():
        controls[role] = {
            "mode_octal": binding["mode_octal"],
            "path": binding["path"],
            "sha256": binding["sha256"]
            or hashlib.sha256(role.encode("ascii")).hexdigest(),
            "size_bytes": binding["size_bytes"] or 1,
        }
    controls["contract"] = {
        "mode_octal": "0644",
        "path": contract.FROZEN_CONTRACT_PATH,
        "sha256": "1" * 64,
        "size_bytes": 1,
    }
    tcb = contract.expected_external_tcb_records(REPOSITORY_ROOT)
    tcb_sha = hashlib.sha256(contract.canonical_json_bytes(tcb)).hexdigest()
    claim_sha = hashlib.sha256(contract.ATTEMPT_CLAIM_PAYLOAD).hexdigest()
    return {
        "attempt": {
            "campaign_root": str(contract.CAMPAIGN_ROOT),
            "campaign_root_mode_octal": "0700",
            "ended_utc": END,
            "freshly_created": True,
            "observation_class": contract.OBSERVATION_CLASS,
            "one_shot_claim": {
                "mode_octal": "0600",
                "path": str(contract.CAMPAIGN_ROOT / contract.ATTEMPT_CLAIM_NAME),
                "sha256": claim_sha,
                "size_bytes": len(contract.ATTEMPT_CLAIM_PAYLOAD),
            },
            "rerun_permitted": False,
            "run_name": contract.RUN_NAME,
            "started_utc": START,
        },
        "authority": copy.deepcopy(contract.AUTHORITY),
        "contract": {
            "mode_octal": "0644",
            "path": contract.FROZEN_CONTRACT_PATH,
            "resolved_path": (f"{REPOSITORY_ROOT}/{contract.FROZEN_CONTRACT_PATH}"),
            "sha256": "1" * 64,
            "size_bytes": 1,
        },
        "controls": controls,
        "environment": {
            "literal": environment,
            "sha256": environment_sha,
        },
        "errors": [],
        "exclusivity": {
            "cleanup_verified": True,
            "lock": {
                "acquired": True,
                "mode_octal": "0600",
                "path": str(contract.SHARED_LOCK_PATH),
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
            "g1l_external_tcb_sha256": "2" * 64,
            "post": copy.deepcopy(tcb),
            "post_sha256": tcb_sha,
            "pre": copy.deepcopy(tcb),
            "pre_sha256": tcb_sha,
            "unchanged": True,
        },
        "g1l_evidence": {
            "claim_path": str(contract.G1L_CLAIM_PATH),
            "claim_sha256": contract.G1L_CLAIM_SHA256,
            "live_verification_result": copy.deepcopy(
                contract.G1L_LIVE_VERIFICATION_RESULT
            ),
            "live_verification_sha256": (contract.G1L_LIVE_VERIFICATION_SHA256),
            "qualified": True,
            "receipt_path": str(contract.G1L_RECEIPT_PATH),
            "receipt_sha256": contract.G1L_RECEIPT_SHA256,
            "run_name": contract.RUN_NAME,
            "sidecar_path": str(contract.G1L_SIDECAR_PATH),
            "sidecar_sha256": contract.G1L_SIDECAR_SHA256,
            "status": "verified-qualified",
        },
        "g1s_evidence": {
            "final_tagged_replica": {
                "artifact_digest": contract.FINAL_G1S_ARTIFACT_DIGEST,
                "artifact_id": contract.FINAL_G1S_ARTIFACT_ID,
                "artifact_name": contract.FINAL_G1S_ARTIFACT_NAME,
                "artifact_size_bytes": contract.FINAL_G1S_ARTIFACT_SIZE_BYTES,
                "job_id": contract.FINAL_G1S_JOB_ID,
                "junit_sha256": contract.FINAL_G1S_JUNIT_SHA256,
                "outer_result_sha256": contract.FINAL_G1S_OUTER_SHA256,
                "receipt_sha256": contract.FINAL_G1S_RECEIPT_SHA256,
                "run_attempt": contract.FINAL_G1S_RUN_ATTEMPT,
                "run_id": contract.FINAL_G1S_RUN_ID,
                "status": "qualified",
                "stderr_sha256": contract.FINAL_G1S_STDERR_SHA256,
                "stdout_sha256": contract.FINAL_G1S_STDOUT_SHA256,
            },
            "parent_source_qualification": {
                "commit": contract.PARENT_G1S_COMMIT,
                "source_gate_outer_result_sha256": contract.PARENT_G1S_OUTER_SHA256,
                "source_gate_receipt_sha256": contract.PARENT_G1S_RECEIPT_SHA256,
                "source_manifest": {
                    "entry_count": 219,
                    "path": contract.PARENT_G1S_MANIFEST_PATH,
                    "records_sha256": contract.PARENT_G1S_MANIFEST_RECORDS_SHA256,
                    "sha256": contract.PARENT_G1S_MANIFEST_SHA256,
                    "size_bytes": contract.PARENT_G1S_MANIFEST_SIZE_BYTES,
                },
                "status": "qualified",
                "tag": contract.PARENT_G1S_TAG,
                "tag_object": contract.PARENT_G1S_TAG_OBJECT,
                "tree": contract.PARENT_G1S_TREE,
            },
            "qualified": True,
        },
        "host": copy.deepcopy(contract.EXPECTED_HOST),
        "network": {
            "endpoint_aliases_present": [],
            "endpoint_keys_present": [],
            "post": _network_snapshot(),
            "pre": _network_snapshot(),
        },
        "outcome": {
            "compiler_observation_recorded": True,
            "next_gate": contract.NEXT_GATE,
            "reason_codes": [],
            "status": contract.PASS_STATUS,
        },
        "processes": {
            "compile": compile_process,
            "version_probe": probe,
        },
        "schema": contract.RECEIPT_SCHEMA,
        "source": {
            "clean": True,
            "contract_diff_allowlist": sorted(
                {
                    contract.FROZEN_CONTRACT_PATH,
                    contract.CONTROL_BINDINGS["receipt_contract_module"]["path"],
                    contract.CONTROL_BINDINGS["runner"]["path"],
                    contract.CONTROL_BINDINGS["verifier"]["path"],
                }
            ),
            "contract_diff_matches": True,
            "detached_head": True,
            "exact_tags": list(contract.EXPECTED_HEAD_TAGS),
            "head": "3" * 40,
            "manifest_entry_count": 1,
            "manifest_path": contract.SOURCE_MANIFEST_PATH,
            "manifest_records_sha256": "4" * 64,
            "manifest_sha256": "5" * 64,
            "manifest_size_bytes": 1,
            "manifest_workspace_equal": True,
            "origin": contract.EXPECTED_ORIGIN,
            "parent_v4_commit": contract.PARENT_G1S_COMMIT,
            "qualification_tag_object": "8" * 40,
            "parent_v4_is_ancestor": True,
            "parent_v4_tag": contract.PARENT_G1S_TAG,
            "parent_v4_tag_object": contract.PARENT_G1S_TAG_OBJECT,
            "parent_v4_tree": contract.PARENT_G1S_TREE,
            "repository_root": REPOSITORY_ROOT,
            "requested_source_tag": contract.EXPECTED_SOURCE_TAG,
            "source_tag_object": "6" * 40,
            "source_tag_points_to_head": True,
            "source_qualification": _source_qualification(
                head="3" * 40,
                source_tag_object="6" * 40,
                tree="7" * 40,
            ),
            "tree": "7" * 40,
        },
        "verification": {
            "attempt_claim_retained": True,
            "independent_verification_performed_in_receipt": False,
            "independent_verification_required": True,
            "receipt_path": str(contract.CAMPAIGN_ROOT / contract.RECEIPT_NAME),
            "receipt_sidecar_path": str(
                contract.CAMPAIGN_ROOT / contract.RECEIPT_SIDECAR_NAME
            ),
            "rerun_forbidden": True,
            "terminal_receipt_retained": True,
        },
        "version": contract.RECEIPT_VERSION,
        "worker_evidence": {
            "importer": _json_evidence(
                f"{contract.CAMPAIGN_ROOT}/importer-observation.json",
                importer,
            ),
            "raw_receipt": _json_evidence(
                (
                    f"{contract.CAMPAIGN_ROOT}/worker/run-001/"
                    "development-compile-receipt.json"
                ),
                raw,
            ),
            "tree": tree,
        },
    }


def _payload(receipt: dict[str, object]) -> bytes:
    return contract.canonical_json_bytes(receipt) + b"\n"


def _replace_importer(
    receipt: dict[str, object],
    importer: dict[str, object],
) -> None:
    receipt["worker_evidence"]["importer"] = _json_evidence(
        f"{contract.CAMPAIGN_ROOT}/importer-observation.json",
        importer,
    )


def _importer(receipt: dict[str, object]) -> dict[str, object]:
    return contract._decode_json_evidence(
        receipt["worker_evidence"]["importer"],
        "worker_evidence.importer",
    )[2]


def test_minimal_complete_pass_is_strictly_valid() -> None:
    receipt = _receipt()
    contract.validate_receipt(receipt)
    contract.validate_pass_receipt(receipt)
    loaded = contract.load_receipt_bytes(_payload(receipt))
    assert loaded["outcome"]["status"] == contract.PASS_STATUS
    assert (
        contract.receipt_sha256(_payload(receipt))
        == hashlib.sha256(_payload(receipt)).hexdigest()
    )


def test_terminal_failure_is_nonpromotable_and_can_be_early() -> None:
    receipt = _receipt()
    for name in contract._OPTIONAL_ON_FAILURE:
        receipt[name] = None
    receipt["errors"] = [
        {"code": "preflight-failed", "message": "retained", "step": "source"}
    ]
    receipt["outcome"] = {
        "compiler_observation_recorded": False,
        "next_gate": contract.NEXT_GATE,
        "reason_codes": ["preflight-failed"],
        "status": contract.FAIL_STATUS,
    }
    contract.validate_receipt(receipt)
    assert receipt["authority"]["compile_promotion"] is False
    assert receipt["authority"]["compiler_observation"] is True
    assert receipt["verification"]["rerun_forbidden"] is True


@pytest.mark.parametrize(
    "mutator",
    [
        lambda value: value["authority"].__setitem__("chemistry_claim", True),
        lambda value: value["authority"].__setitem__("trusted_compile", True),
        lambda value: value["authority"].__setitem__("extra", False),
        lambda value: value["source"].__setitem__("parent_v4_tag_object", "f" * 40),
        lambda value: value["g1s_evidence"]["parent_source_qualification"].__setitem__(
            "source_gate_receipt_sha256", "f" * 64
        ),
        lambda value: value["g1l_evidence"].__setitem__("sidecar_sha256", "f" * 64),
        lambda value: value["external_tcb"]["post"][0].__setitem__("sha256", "f" * 64),
        lambda value: value["network"].__setitem__("endpoint_keys_present", ["CMADDR"]),
        lambda value: value["exclusivity"]["monitor"].__setitem__(
            "interval_milliseconds", 51
        ),
        lambda value: value["processes"]["compile"].__setitem__(
            "argv", ["cslc", "other.csl"]
        ),
        lambda value: value["verification"].__setitem__(
            "independent_verification_performed_in_receipt", True
        ),
        lambda value: value["outcome"].__setitem__("next_gate", "runtime"),
    ],
)
def test_advancing_and_evidence_mutations_fail_closed(mutator) -> None:
    receipt = _receipt()
    mutator(receipt)
    with pytest.raises(contract.D0ContractError):
        contract.validate_receipt(receipt)


@pytest.mark.parametrize(
    "required",
    [
        contract.FROZEN_CONTRACT_PATH,
        contract.CONTROL_BINDINGS["runner"]["path"],
        contract.CONTROL_BINDINGS["verifier"]["path"],
    ],
)
def test_source_allowlist_requires_each_d0_control(required: str) -> None:
    receipt = _receipt()
    receipt["source"]["contract_diff_allowlist"].remove(required)
    with pytest.raises(contract.D0ContractError, match="omits a D0 control"):
        contract.validate_receipt(receipt)


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("sha256", "f" * 64),
        ("size_bytes", 2),
    ],
)
def test_contract_record_must_equal_contract_control(
    field: str,
    replacement: object,
) -> None:
    receipt = _receipt()
    receipt["controls"]["contract"][field] = replacement
    with pytest.raises(
        contract.D0ContractError,
        match="contract identity differs between sections",
    ):
        contract.validate_receipt(receipt)


@pytest.mark.parametrize(
    "mutator",
    [
        lambda value: value["source"].__setitem__(
            "exact_tags",
            [contract.EXPECTED_SOURCE_TAG],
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
            "protocol"
        ].__setitem__("path", "forged/protocol.md"),
        lambda value: value["source"]["source_qualification"]["controls"][
            "contract"
        ].__setitem__("sha256", "0" * 64),
        lambda value: value["source"]["source_qualification"]["controls"][
            "source_manifest"
        ].__setitem__("size_bytes", 2),
        lambda value: value["source"]["source_qualification"]["pretag"][
            "artifacts"
        ].reverse(),
        lambda value: value["source"]["source_qualification"]["pretag"]["artifacts"][
            1
        ].__setitem__("id", 301),
        lambda value: value["source"]["source_qualification"]["pretag"].__setitem__(
            "designated_replica",
            2,
        ),
        lambda value: value["source"]["source_qualification"]["pretag"]["artifacts"][
            0
        ].__setitem__("name", "forged"),
        lambda value: value["source"]["source_qualification"]["pretag"].__setitem__(
            "run_attempt",
            2,
        ),
        lambda value: value["source"]["source_qualification"]["tagged"].__setitem__(
            "source_tag_object",
            "0" * 40,
        ),
        lambda value: value["source"]["source_qualification"]["tagged"][
            "artifact"
        ].__setitem__("name", "forged"),
    ],
)
def test_two_tag_source_qualification_is_exact_and_cross_bound(mutator) -> None:
    receipt = _receipt()
    mutator(receipt)
    with pytest.raises(contract.D0ContractError):
        contract.validate_receipt(receipt)


def test_contract_record_rejects_read_only_0444_mode() -> None:
    receipt = _receipt()
    receipt["contract"]["mode_octal"] = "0444"
    receipt["controls"]["contract"]["mode_octal"] = "0444"
    with pytest.raises(contract.D0ContractError, match="contract mode differs"):
        contract.validate_receipt(receipt)


def test_process_order_requires_probe_to_end_before_compile_starts() -> None:
    receipt = _receipt()
    receipt["processes"]["version_probe"]["ended_utc"] = END
    with pytest.raises(
        contract.D0ContractError,
        match="compiler overlaps or precedes the version probe",
    ):
        contract.validate_receipt(receipt)


def test_stream_base64_requires_canonical_pad_bits() -> None:
    payload = b"\x00"
    record = _stream(payload)
    record["captured_base64"] = "AB=="
    assert base64.b64decode("AB==", validate=True) == payload
    with pytest.raises(contract.D0ContractError, match="base64 is not canonical"):
        contract._decode_stream(
            record,
            "adversarial.stream",
            require_complete=True,
        )


def test_embedded_json_base64_requires_canonical_pad_bits() -> None:
    payload = b'{"x":0}\n'
    encoded = "eyJ4IjowfQp="
    assert base64.b64decode(encoded, validate=True) == payload
    record = {
        "bytes_base64": encoded,
        "path": f"{contract.CAMPAIGN_ROOT}/noncanonical.json",
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }
    with pytest.raises(contract.D0ContractError, match="base64 is not canonical"):
        contract._decode_json_evidence(record, "adversarial.json")


@pytest.mark.parametrize(
    "mutation",
    [
        "hostile-false",
        "unknowns-empty",
        "execution-eligible",
        "performance-eligible",
        "timing-eligible",
        "wse-launch-authorized",
    ],
)
def test_importer_hostile_boundary_never_grants_eligibility(mutation: str) -> None:
    receipt = _receipt()
    importer = _importer(receipt)
    if mutation == "hostile-false":
        importer["namespace_custody"]["content_treated_as_hostile"] = False
    elif mutation == "unknowns-empty":
        importer["unknown_or_unverified"] = []
    else:
        field = mutation.replace("-", "_")
        importer["compiler_fact_import"][field] = True
    _replace_importer(receipt, importer)
    with pytest.raises(contract.D0ContractError):
        contract.validate_receipt(receipt)


def test_control_bindings_include_receipt_contract_and_manifest_builder() -> None:
    assert contract.CONTROL_BINDINGS["receipt_contract_module"] == {
        "mode_octal": "0644",
        "path": "experiments/016_generic_csl_backend/d0_contract.py",
        "sha256": None,
        "size_bytes": None,
    }
    assert contract.CONTROL_BINDINGS["source_manifest_builder"] == {
        "mode_octal": "0644",
        "path": "tools/build_exp016_g1_source_manifest.py",
        "sha256": ("95f6351f34ee305d29d733a9dc1277d89191dd561bbf7f62ccc55acbd6a6f67c"),
        "size_bytes": 14_914,
    }


def test_embedded_worker_and_importer_bytes_are_complete_and_cross_bound() -> None:
    receipt = _receipt()
    evidence = receipt["worker_evidence"]["raw_receipt"]
    evidence["sha256"] = "f" * 64
    with pytest.raises(contract.D0ContractError, match="byte identity"):
        contract.validate_receipt(receipt)

    receipt = _receipt()
    receipt["worker_evidence"]["tree"]["files"][0]["mode_octal"] = "0666"
    with pytest.raises(contract.D0ContractError):
        contract.validate_receipt(receipt)


def test_failure_evidence_must_be_an_acquisition_prefix() -> None:
    receipt = _receipt()
    receipt["errors"] = [{"code": "failed", "message": "retained", "step": "process"}]
    receipt["outcome"] = {
        "compiler_observation_recorded": False,
        "next_gate": contract.NEXT_GATE,
        "reason_codes": ["failed"],
        "status": contract.FAIL_STATUS,
    }
    receipt["contract"] = None
    with pytest.raises(contract.D0ContractError, match="acquisition prefix"):
        contract.validate_receipt(receipt)


@pytest.mark.parametrize(
    "payload",
    [
        b'{"schema":"x","schema":"y"}\n',
        b'{"value":NaN}\n',
        b"{}\r\n",
        b"{ }\n",
        b'{"value":"\xff"}\n',
        b"[]\n",
    ],
)
def test_loader_rejects_duplicate_nonfinite_noncanonical_and_nonobject(
    payload: bytes,
) -> None:
    with pytest.raises(contract.D0ContractError):
        contract.load_receipt_bytes(payload)


def test_authority_is_exact_fourteen_key_single_capability_closure() -> None:
    assert len(contract.AUTHORITY) == 14
    assert [name for name, granted in contract.AUTHORITY.items() if granted] == [
        "compiler_observation"
    ]
    forbidden = set(contract.AUTHORITY) - {"compiler_observation"}
    assert all(contract.AUTHORITY[name] is False for name in forbidden)


def test_tcb_projection_explains_in_sif_logical_rows() -> None:
    records = contract.expected_external_tcb_records(REPOSITORY_ROOT)
    assert len(records) == 9
    roles = [str(record["role"]) for record in records]
    assert roles == sorted(roles)
    in_sif = {
        record["role"]: record
        for record in records
        if str(record["role"]).startswith("in_sif_")
    }
    assert in_sif["in_sif_python"]["path"] != in_sif["in_sif_python"]["resolved_path"]
    assert PurePosixPath(in_sif["in_sif_cslc_driver"]["path"]).is_absolute()
