"""Prospective checks for the Experiment016 D0 source-only qualification."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "provenance/d0/exp016-d0-compiler-observation-contract-v3.json"
MANIFEST = ROOT / "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
V1_CONTRACT = ROOT / "provenance/d0/exp016-d0-compiler-observation-contract-v1.json"
V1_MANIFEST = ROOT / "provenance/d0/exp016-d0-source-manifest-v1.jsonl"
V2_CONTRACT = ROOT / "provenance/d0/exp016-d0-compiler-observation-contract-v2.json"
V2_MANIFEST = ROOT / "provenance/d0/exp016-d0-source-manifest-v2.jsonl"
FAILURE_RECORD_PATH = (
    "provenance/d0/exp016-d0-source-v1-hosted-pretag-failure-record-v1.json"
)
FAILURE_RECORD = ROOT / FAILURE_RECORD_PATH
V2_FAILURE_RECORD_PATH = (
    "provenance/d0/exp016-d0-source-v2-hosted-pretag-failure-record-v1.json"
)
V2_FAILURE_RECORD = ROOT / V2_FAILURE_RECORD_PATH
MANIFEST_TOOL = ROOT / "tools/build_exp016_g1_source_manifest.py"
PROTOCOL = (
    ROOT / "experiments/016_generic_csl_backend/"
    "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
)
WORKFLOW = ROOT / ".github/workflows/exp016-d0-source-v3.yml"
PRETAG_WORKFLOW = ROOT / ".github/workflows/exp016-d0-source-v3-pretag.yml"
V1_WORKFLOW = ROOT / ".github/workflows/exp016-d0-source-v1.yml"
V1_PRETAG_WORKFLOW = ROOT / ".github/workflows/exp016-d0-source-v1-pretag.yml"
V2_WORKFLOW = ROOT / ".github/workflows/exp016-d0-source-v2.yml"
V2_PRETAG_WORKFLOW = ROOT / ".github/workflows/exp016-d0-source-v2-pretag.yml"

CONTRACT_PATH = "provenance/d0/exp016-d0-compiler-observation-contract-v3.json"
MANIFEST_PATH = "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
PARENT_TAG = "private-g1-exp016-source-v4"
PARENT_TAG_OBJECT = "1954d4da2979b12153c5404548ad7753a5a7e402"
PARENT_COMMIT = "6690c1571445c067ae705d8c18ea8cb67495e21b"
PARENT_TREE = "3fabe660644a0c54d6e4ff2752fbf107105d2e6d"
V1_COMMIT = "7d7831baf7cad0be2377d6157a00ef066d0bbcc2"
V1_TREE = "5ec8192c8db90f2613a5a9d851697e4e8b53e08c"
V2_COMMIT = "21509899c06e5c7de04e7535b368f2ba3db80915"
V2_TREE = "a3315c8e968577f5d90b85390b857e97cca77e0b"
FAILURE_RECORD_SHA256 = (
    "7228aeff32fd55e04952333ff283abc5f65e01eb9c80c8c5f2fdd28ee7b7052d"
)
FAILURE_RECORD_SIZE_BYTES = 6_786
V2_FAILURE_RECORD_SHA256 = (
    "7edc0efdd2b20015bf0de81f1c6ab87e4be43ecad29a4c30ee981befd991e83f"
)
V2_FAILURE_RECORD_SIZE_BYTES = 15_637

AUTHORITY = {
    "chemistry_claim": False,
    "compile_promotion": False,
    "compiler_observation": True,
    "cycle_claim": False,
    "execution": False,
    "independent_scientific_result": False,
    "materialization": False,
    "performance_claim": False,
    "production_claim": False,
    "runtime_launch": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "trusted_compile": False,
    "wse_launch": False,
}
ALLOWLIST = [
    ".github/workflows/exp016-d0-source-v1-pretag.yml",
    ".github/workflows/exp016-d0-source-v1.yml",
    ".github/workflows/exp016-d0-source-v2-pretag.yml",
    ".github/workflows/exp016-d0-source-v2.yml",
    ".github/workflows/exp016-d0-source-v3-pretag.yml",
    ".github/workflows/exp016-d0-source-v3.yml",
    (
        "experiments/016_generic_csl_backend/"
        "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
    ),
    "experiments/016_generic_csl_backend/d0_contract.py",
    "provenance/d0/exp016-d0-compiler-observation-contract-v1.json",
    "provenance/d0/exp016-d0-compiler-observation-contract-v2.json",
    CONTRACT_PATH,
    "provenance/d0/exp016-d0-source-manifest-v1.jsonl",
    "provenance/d0/exp016-d0-source-manifest-v2.jsonl",
    MANIFEST_PATH,
    FAILURE_RECORD_PATH,
    V2_FAILURE_RECORD_PATH,
    "tests/test_experiment016_d0_contract.py",
    "tests/test_experiment016_d0_receipt_verifier.py",
    "tests/test_experiment016_d0_runner.py",
    "tests/test_experiment016_d0_source_controls.py",
    "tests/test_experiment016_d0_source_gate.py",
    "tests/test_experiment016_d0_source_receipt_verifier.py",
    "tools/run_exp016_d0_compiler_observation.py",
    "tools/run_exp016_d0_source_gate.py",
    "tools/verify_exp016_d0_compiler_observation_receipt.py",
    "tools/verify_exp016_d0_source_receipt.py",
]
CONTROL_PATHS = {
    "g1l_collector": "tools/run_exp016_g1l_host_qualification.py",
    "g1l_contract": "experiments/016_generic_csl_backend/g1l_contract.py",
    "g1l_frozen_contract": ("provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"),
    "g1l_verifier": ("tools/verify_exp016_g1l_host_qualification_receipt.py"),
    "importer": "experiments/016_generic_csl_backend/observe_compile_v2.py",
    "parser": "experiments/016_generic_csl_backend/compiler_facts_v2.py",
    "receipt_contract_module": ("experiments/016_generic_csl_backend/d0_contract.py"),
    "runner": "tools/run_exp016_d0_compiler_observation.py",
    "source_manifest_builder": "tools/build_exp016_g1_source_manifest.py",
    "verifier": "tools/verify_exp016_d0_compiler_observation_receipt.py",
    "version_probe": "tools/exp016_cslc_version_probe_v1",
    "worker": "experiments/016_generic_csl_backend/compile_development.py",
}
EXECUTABLE_CONTROLS = {"version_probe"}


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON field: {key}")
        value[key] = item
    return value


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _contract() -> tuple[dict[str, object], bytes]:
    payload = CONTRACT.read_bytes()
    assert payload and b"\r" not in payload and payload.endswith(b"\n")
    value = json.loads(
        payload.decode("ascii"),
        object_pairs_hook=_strict_object,
        parse_constant=lambda item: (_ for _ in ()).throw(ValueError(item)),
    )
    assert isinstance(value, dict)
    assert payload == _canonical(value) + b"\n"
    return value, payload


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _manifest_module():
    spec = importlib.util.spec_from_file_location(
        "waferqeq_exp016_d0_source_controls_manifest",
        MANIFEST_TOOL,
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _shell_array(workflow_text: str, name: str) -> tuple[str, ...]:
    marker = f"          {name}=(\n"
    start = workflow_text.index(marker) + len(marker)
    finish = workflow_text.index("          )\n", start)
    return tuple(line.strip() for line in workflow_text[start:finish].splitlines())


def _upload_paths(workflow_text: str, step_name: str) -> tuple[str, ...]:
    step_marker = f"      - name: {step_name}\n"
    step_start = workflow_text.index(step_marker)
    path_marker = "          path: |\n"
    start = workflow_text.index(path_marker, step_start) + len(path_marker)
    finish = workflow_text.index("          if-no-files-found: error\n", start)
    return tuple(line.strip() for line in workflow_text[start:finish].splitlines())


def test_d0_v1_hosted_pretag_failure_record_is_canonical_closed_and_bound():
    payload = FAILURE_RECORD.read_bytes()
    assert payload and b"\r" not in payload and payload.endswith(b"\n")
    assert len(payload) == FAILURE_RECORD_SIZE_BYTES
    assert hashlib.sha256(payload).hexdigest() == FAILURE_RECORD_SHA256
    record = json.loads(
        payload.decode("ascii"),
        object_pairs_hook=_strict_object,
        parse_constant=lambda item: (_ for _ in ()).throw(ValueError(item)),
    )
    assert payload == _canonical(record) + b"\n"
    assert set(record) == {
        "authorization",
        "campaign",
        "claim_boundary",
        "controls",
        "diagnosis",
        "disposition",
        "github_actions",
        "result",
        "schema",
        "version",
    }
    assert record["schema"] == (
        "waferqeq.exp016.d0-source-v1-hosted-pretag-failure-record.v1"
    )
    assert record["version"] == 1
    assert record["authorization"] == {name: False for name in AUTHORITY}
    assert all(value is False for value in record["claim_boundary"].values())

    campaign = record["campaign"]
    assert campaign == {
        "branch": "agent/private-d0-exp016-source-v1",
        "branch_ref_pushed": True,
        "commit": V1_COMMIT,
        "commit_parent": PARENT_COMMIT,
        "intended_qualification_tag": "private-d0-exp016-qualified-v1",
        "intended_source_tag": "private-d0-exp016-source-v1",
        "qualification_tag_ref_pushed": False,
        "source_tag_ref_pushed": False,
        "tree": V1_TREE,
    }

    controls = record["controls"]
    for role, path in (
        ("contract", V1_CONTRACT),
        ("source_manifest", V1_MANIFEST),
    ):
        binding = controls[role]
        assert binding["path"] == path.relative_to(ROOT).as_posix()
        assert binding["sha256"] == _sha256(path)
        assert binding["size_bytes"] == path.stat().st_size
    for role, path in (
        ("pretag", V1_PRETAG_WORKFLOW),
        ("tagged", V1_WORKFLOW),
    ):
        binding = controls["workflows"][role]
        assert binding["path"] == path.relative_to(ROOT).as_posix()
        assert binding["sha256"] == _sha256(path)
        assert binding["size_bytes"] == path.stat().st_size
    assert controls["protocol"] == {
        "path": (
            "experiments/016_generic_csl_backend/"
            "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
        ),
        "sha256": "e7f2885007d6cbeb9016425466e97a45423fe4bb9f2c43204dc1d5bf8528ba88",
        "size_bytes": 10_858,
    }

    actions = record["github_actions"]
    run = actions["run"]
    assert actions["sole_campaign_run_count"] == 1
    assert actions["total_job_count"] == 3
    assert actions["artifacts"] == {"items": [], "total_count": 0}
    assert run["id"] == 30_471_279_437
    assert run["workflow_id"] == 323_115_319
    assert run["check_suite_id"] == 82_603_440_425
    assert run["run_attempt"] == 1
    assert run["previous_attempt_url"] is None
    assert run["status"] == "completed" and run["conclusion"] == "failure"
    assert run["head_branch"] == "agent/private-d0-exp016-source-v1"
    assert run["head_sha"] == V1_COMMIT

    annotation_message = (
        "The job was not started because recent account payments have failed "
        "or your spending limit needs to be increased. Please check the "
        "'Billing & plans' section in your settings"
    )
    expected_jobs = {
        1: (90_641_855_876, "2026-07-29T16:33:33Z"),
        2: (90_641_855_981, "2026-07-29T16:33:33Z"),
        3: (90_641_855_959, "2026-07-29T16:33:40Z"),
    }
    assert [job["replica"] for job in actions["jobs"]] == [1, 2, 3]
    for job in actions["jobs"]:
        replica = job["replica"]
        job_id, completed_at = expected_jobs[replica]
        assert job["id"] == job_id
        assert job["completed_at_utc"] == completed_at
        assert job["name"] == f"Exact D0 source v1 pretag replica {replica}"
        assert job["head_sha"] == V1_COMMIT
        assert job["run_attempt"] == 1
        assert job["status"] == "completed" and job["conclusion"] == "failure"
        assert job["runner_id"] == 0 and job["runner_name"] == ""
        assert job["runner_group_id"] == 0 and job["runner_group_name"] == ""
        assert job["labels"] == ["ubuntu-24.04"]
        assert job["steps"] == []
        annotation = job["annotation"]
        assert annotation["annotation_level"] == "failure"
        assert annotation["message"] == annotation_message
        assert annotation["path"] == ".github"
        assert annotation["start_line"] == annotation["end_line"] == 1
        assert annotation["start_column"] is annotation["end_column"] is None
        assert annotation["title"] == annotation["raw_details"] == ""

    diagnosis = record["diagnosis"]
    assert diagnosis["annotation_message"] == annotation_message
    assert diagnosis["defect_class"] == (
        "github-hosted-runner-account-payment-or-budget-admission"
    )
    assert diagnosis["scientific_system_implicated"] is False
    assert diagnosis["source_or_workflow_execution_implicated"] is False
    disposition = record["disposition"]
    assert disposition["failed_run_immutable"] is True
    assert disposition["rerun_for_qualification_forbidden"] is True
    assert disposition["compiler_observation_remains_unconsumed"] is True
    assert disposition["fresh_branch"] == "agent/private-d0-exp016-source-v2"
    assert disposition["fresh_source_tag"] == "private-d0-exp016-source-v2"
    assert disposition["fresh_qualification_tag"] == ("private-d0-exp016-qualified-v2")
    assert record["result"] == {
        "artifacts_created": 0,
        "compiler_attempt_consumed": False,
        "github_hosted_runner_allocations": 0,
        "qualifying_source_gate_runs": 0,
        "scientific_result_observed": False,
        "status": "closed-failed-hosted-pretag-platform-admission",
        "workflow_steps_executed": 0,
    }

    _header, records = _manifest_module().parse_manifest_bytes(MANIFEST.read_bytes())
    records_by_path = {row["path"]: row for row in records}
    for path in (
        FAILURE_RECORD,
        V1_CONTRACT,
        V1_MANIFEST,
        V1_PRETAG_WORKFLOW,
        V1_WORKFLOW,
    ):
        relative = path.relative_to(ROOT).as_posix()
        row = records_by_path[relative]
        assert row["sha256"] == _sha256(path)
        assert row["size_bytes"] == path.stat().st_size


def test_d0_v2_hosted_pretag_failure_record_is_canonical_closed_and_bound():
    payload = V2_FAILURE_RECORD.read_bytes()
    assert payload and b"\r" not in payload and payload.endswith(b"\n")
    assert len(payload) == V2_FAILURE_RECORD_SIZE_BYTES
    assert hashlib.sha256(payload).hexdigest() == V2_FAILURE_RECORD_SHA256
    record = json.loads(
        payload.decode("ascii"),
        object_pairs_hook=_strict_object,
        parse_constant=lambda item: (_ for _ in ()).throw(ValueError(item)),
    )
    assert payload == _canonical(record) + b"\n"
    assert set(record) == {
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
    assert record["schema"] == (
        "waferqeq.exp016.d0-source-v2-hosted-pretag-failure-record.v1"
    )
    assert record["version"] == 1
    assert record["authorization"] == {name: False for name in AUTHORITY}
    assert record["campaign"] == {
        "branch": "agent/private-d0-exp016-source-v2",
        "branch_ref_pushed": True,
        "commit": V2_COMMIT,
        "commit_parent": V1_COMMIT,
        "commit_parent_tree": V1_TREE,
        "intended_qualification_tag": "private-d0-exp016-qualified-v2",
        "intended_source_tag": "private-d0-exp016-source-v2",
        "qualification_tag_ref_pushed": False,
        "source_tag_ref_pushed": False,
        "tree": V2_TREE,
    }

    controls = record["controls"]
    for role, path in (
        ("contract", V2_CONTRACT),
        ("source_manifest", V2_MANIFEST),
    ):
        binding = controls[role]
        assert binding["path"] == path.relative_to(ROOT).as_posix()
        assert binding["sha256"] == _sha256(path)
        assert binding["size_bytes"] == path.stat().st_size
    for role, path in (
        ("pretag", V2_PRETAG_WORKFLOW),
        ("tagged", V2_WORKFLOW),
    ):
        binding = controls["workflows"][role]
        assert binding["path"] == path.relative_to(ROOT).as_posix()
        assert binding["sha256"] == _sha256(path)
        assert binding["size_bytes"] == path.stat().st_size
    assert controls["protocol"] == {
        "path": (
            "experiments/016_generic_csl_backend/"
            "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
        ),
        "sha256": "a366f07584b3a67bada472212a07fb894024648f963af918e2be1c81a80caebf",
        "size_bytes": 12_249,
    }

    actions = record["github_actions"]
    run = actions["run"]
    assert actions["sole_campaign_run_count"] == 1
    assert actions["total_job_count"] == 3
    assert actions["total_artifact_count"] == 3
    assert run["id"] == 30_485_832_444
    assert run["workflow_id"] == 323_236_909
    assert run["check_suite_id"] == 82_647_237_874
    assert run["run_attempt"] == 1
    assert run["previous_attempt_url"] is None
    assert run["status"] == "completed" and run["conclusion"] == "failure"
    assert run["head_branch"] == "agent/private-d0-exp016-source-v2"
    assert run["head_sha"] == V2_COMMIT

    expected_jobs = {
        1: (90_691_122_630, 1_000_000_264),
        2: (90_691_122_660, 1_000_000_263),
        3: (90_691_122_511, 1_000_000_262),
    }
    assert [job["replica"] for job in actions["jobs"]] == [1, 2, 3]
    for job in actions["jobs"]:
        replica = job["replica"]
        job_id, runner_id = expected_jobs[replica]
        assert job["id"] == job_id
        assert job["runner_id"] == runner_id
        assert job["runner_name"] == f"GitHub Actions {runner_id}"
        assert job["name"] == f"Exact D0 source v2 pretag replica {replica}"
        assert job["head_sha"] == V2_COMMIT
        assert job["run_attempt"] == 1
        assert job["status"] == "completed" and job["conclusion"] == "failure"

    expected_artifacts = {
        1: (
            8_737_577_498,
            "sha256:471e605c17ddf21f540304d1339c4375491a1aac2481caaf9284b039ee242997",
            "21ada108d9eeaf0f750e97ab3643fcb1a96b2f4476b7be2d954594e88159bfb1",
            "4df121b6cb9d369cdb22c175be31e9faff5d0b864f0113870c2f62c20e73013c",
            "77c7f0143534829dd764cbe9185ef6e53b484407010302d767cfbe858d29285a",
        ),
        2: (
            8_737_573_441,
            "sha256:3bff125ba9b41342331ba7af48dc6022c740d46820b2c2b2a4f422a35255a324",
            "79460fa08d4f0461438133dd698fdbaef5e67702c6ebba4b8b54817942183aa2",
            "20373a92d2589500ede0ab88d3eda779d27c3c8a06110d193e38a8c5f7d3cf22",
            "49cce162d39fde196d27ae7bcd3dbbf2db46f0f8ea60fe16eaa91135b861f1cb",
        ),
        3: (
            8_737_576_101,
            "sha256:51957286bec6c2ef1adb40c689140a587ae5b5239a6b49710959cafa1df0a123",
            "e316b62cce467384a3be7115f024c9aec6cdceb54f753d2c16b1c4436997d188",
            "f30a004baaf06715122b4030469ee7f62320ca0dae41c359021cc74d33826f53",
            "7edb110637875dde8cc28a0d6285e967e98778d3f0b7cf7ca3c8cc212ba38b3a",
        ),
    }
    empty_sha = hashlib.sha256(b"").hexdigest()
    assert [item["replica"] for item in actions["artifacts"]] == [1, 2, 3]
    for artifact in actions["artifacts"]:
        replica = artifact["replica"]
        artifact_id, digest, host_sha, ledger_sha, receipt_sha = expected_artifacts[
            replica
        ]
        assert artifact["id"] == artifact_id
        assert artifact["api_digest"] == digest
        assert artifact["size_bytes"] == 5_218
        assert artifact["expired"] is False
        assert artifact["name"] == (
            f"exp016-d0-source-v2-pretag-replica-{replica}-{V2_COMMIT}-30485832444-1"
        )
        extracted = {item["role"]: item for item in artifact["extracted_files"]}
        assert len(extracted) == 8
        assert extracted["host_provenance"]["sha256"] == host_sha
        assert extracted["external_digest_list"]["sha256"] == ledger_sha
        assert extracted["source_gate_receipt"]["sha256"] == receipt_sha
        assert extracted["source_gate_receipt"]["size_bytes"] == 1_998
        assert extracted["installed_packages"]["sha256"] == (
            "6c35549064880b1e05dbc29835fb00940dd9844ac939ffffe2f90c6ca505b583"
        )
        for role in (
            "junit",
            "outer_result",
            "source_gate_stderr",
            "source_gate_stdout",
        ):
            assert extracted[role]["sha256"] == empty_sha
            assert extracted[role]["size_bytes"] == 0

    expected_receipts = {
        replica: values[-1] for replica, values in expected_artifacts.items()
    }
    for receipt in actions["receipts"]:
        assert receipt["sha256"] == expected_receipts[receipt["replica"]]
        assert receipt["size_bytes"] == 1_998
        assert receipt["commands"] == []
        assert receipt["outcome"] == "source-gate-preflight-failed"
        assert receipt["error"] == {
            "message": "D0 source manifest does not byte-equal the workspace inventory",
            "stage": "manifest",
            "type": "SourceGateError",
        }

    diagnosis = record["diagnosis"]
    causal = diagnosis["observed_causal_failure"]
    reconstruction = causal["independent_git_tree_reconstruction"]
    assert reconstruction == {
        "content_sha256_differences": 0,
        "extra_manifest_paths": 0,
        "git_record_count": 240,
        "manifest_record_count": 240,
        "missing_manifest_paths": 0,
        "mode_differences": [
            {
                "git_mode": "100755",
                "manifest_mode": "100644",
                "path": "tools/exp016_cslc_version_probe_v1",
            }
        ],
        "size_differences": 0,
    }
    masked = diagnosis["masked_static_and_robustness_findings"]
    assert {item["finding_id"] for item in masked} == {
        "origin-url-spelling-mismatch",
        "restrictive-umask-fixture-mode-mismatch",
        "stream-and-archive-total-bound-mismatch",
        "symlinked-venv-path-reconstruction-mismatch",
    }
    assert all(item["causal_for_v2_run"] is False for item in masked)
    assert all(item["observed_in_v2_run"] is False for item in masked)
    assert diagnosis["scientific_system_implicated"] is False
    assert diagnosis["secondary_outer_verifier_failure"]["error_code"] == "E110"

    disposition = record["disposition"]
    assert disposition["failed_run_immutable"] is True
    assert disposition["rerun_for_qualification_forbidden"] is True
    assert disposition["compiler_observation_attempt_remains_unconsumed"] is True
    assert disposition["fresh_branch"] == "agent/private-d0-exp016-source-v3"
    assert disposition["fresh_source_tag"] == "private-d0-exp016-source-v3"
    assert disposition["fresh_qualification_tag"] == "private-d0-exp016-qualified-v3"
    assert record["result"] == {
        "artifacts_created": 3,
        "child_commands_launched": 0,
        "compiler_attempt_consumed": False,
        "compiler_observations": 0,
        "qualifying_source_gate_runs": 0,
        "scientific_result_observed": False,
        "source_gate_preflight_failures": 3,
        "source_tests_executed": 0,
        "status": "closed-failed-hosted-pretag-source-manifest-mode",
    }

    _header, records = _manifest_module().parse_manifest_bytes(MANIFEST.read_bytes())
    records_by_path = {row["path"]: row for row in records}
    for path in (
        V2_CONTRACT,
        V2_FAILURE_RECORD,
        V2_MANIFEST,
        V2_PRETAG_WORKFLOW,
        V2_WORKFLOW,
    ):
        relative = path.relative_to(ROOT).as_posix()
        row = records_by_path[relative]
        assert row["sha256"] == _sha256(path)
        assert row["size_bytes"] == path.stat().st_size


def test_d0_contract_is_canonical_owner_bound_and_exactly_nonpromotable():
    value, _payload = _contract()
    assert set(value) == {
        "authority",
        "compiler_observation_plan",
        "environment_policy",
        "external_tcb",
        "host_controls",
        "owner",
        "platform",
        "predecessor_evidence",
        "receipt_policy",
        "repository",
        "schema",
        "state",
        "version",
    }
    assert value["schema"] == ("waferqeq.exp016.d0-compiler-observation-contract.v1")
    assert type(value["version"]) is int and value["version"] == 1
    assert value["state"] == (
        "prospectively-frozen-before-first-d0-compiler-observation"
    )
    assert value["owner"] == {
        "email": "ebasaran21@ku.edu.tr",
        "github": "eyupbasaran",
        "name": "Eyüp Başaran",
    }
    assert value["authority"] == AUTHORITY
    assert sum(value["authority"].values()) == 1


def test_d0_contract_repository_and_manifest_form_an_acyclic_exact_closure():
    value, _payload = _contract()
    repository = value["repository"]
    assert isinstance(repository, dict)
    assert set(repository) == {
        "control_bindings",
        "origin",
        "parent_g1s_commit",
        "parent_g1s_tag",
        "parent_g1s_tag_object",
        "parent_g1s_tree",
        "parent_v4_diff_allowlist",
        "qualification_tag",
        "source_manifest_entry_count",
        "source_manifest_path",
        "source_manifest_records_sha256",
        "source_manifest_sha256",
        "source_manifest_size_bytes",
        "source_tag",
        "visibility",
    }
    assert repository["visibility"] == "private"
    assert repository["origin"] == ("https://github.com/eyupbasaran/wafer-qeq.git")
    assert repository["source_tag"] == "private-d0-exp016-source-v3"
    assert repository["qualification_tag"] == ("private-d0-exp016-qualified-v3")
    assert repository["parent_g1s_tag"] == PARENT_TAG
    assert repository["parent_g1s_tag_object"] == PARENT_TAG_OBJECT
    assert repository["parent_g1s_commit"] == PARENT_COMMIT
    assert repository["parent_g1s_tree"] == PARENT_TREE
    assert repository["parent_v4_diff_allowlist"] == ALLOWLIST
    assert ALLOWLIST == sorted(set(ALLOWLIST))
    assert len(ALLOWLIST) == 26

    payload = MANIFEST.read_bytes()
    module = _manifest_module()
    header, records = module.parse_manifest_bytes(payload)
    assert header["control_paths_excluded_from_records"] == [
        CONTRACT_PATH,
        MANIFEST_PATH,
    ]
    assert repository["source_manifest_path"] == MANIFEST_PATH
    assert repository["source_manifest_sha256"] == hashlib.sha256(payload).hexdigest()
    assert repository["source_manifest_records_sha256"] == (header["records_sha256"])
    assert repository["source_manifest_size_bytes"] == len(payload)
    assert repository["source_manifest_entry_count"] == len(records)
    assert len(records) == 245
    expected_summary = {
        "entry_count": len(records),
        "raw_sha256": hashlib.sha256(payload).hexdigest(),
        "records_sha256": header["records_sha256"],
        "size_bytes": len(payload),
    }
    if os.name == "posix":
        assert module.verify_workspace(ROOT, payload) == expected_summary
    else:
        rebuilt, _rebuilt_header = module.build_manifest_bytes(
            ROOT,
            contract_path=CONTRACT_PATH,
            manifest_path=MANIFEST_PATH,
        )
        _live_header, live_records = module.parse_manifest_bytes(rebuilt)
        frozen_by_path = {record["path"]: record for record in records}
        live_by_path = {record["path"]: record for record in live_records}
        assert set(frozen_by_path) == set(live_by_path)
        mode_differences = []
        for path in sorted(frozen_by_path):
            frozen = frozen_by_path[path]
            live = live_by_path[path]
            assert frozen["sha256"] == live["sha256"]
            assert frozen["size_bytes"] == live["size_bytes"]
            if frozen["mode"] != live["mode"]:
                mode_differences.append((path, frozen["mode"], live["mode"]))
        assert mode_differences == [
            ("tools/exp016_cslc_version_probe_v1", "100755", "100644")
        ]


def test_d0_contract_binds_every_runtime_control_without_a_self_hash_cycle():
    value, _payload = _contract()
    repository = value["repository"]
    assert isinstance(repository, dict)
    controls = repository["control_bindings"]
    assert isinstance(controls, dict)
    assert set(controls) == set(CONTROL_PATHS)
    assert "contract" not in controls
    for role, relative in sorted(CONTROL_PATHS.items()):
        record = controls[role]
        assert isinstance(record, dict)
        assert set(record) == {"mode_octal", "path", "sha256", "size_bytes"}
        path = ROOT / relative
        expected_mode = "0755" if role in EXECUTABLE_CONTROLS else "0644"
        assert record == {
            "mode_octal": expected_mode,
            "path": relative,
            "sha256": _sha256(path),
            "size_bytes": len(path.read_bytes()),
        }


def test_d0_contract_freezes_predecessors_host_and_exclusivity():
    value, _payload = _contract()
    assert value["predecessor_evidence"] == {
        "g1_live": {
            "attempt_claim_path": (
                "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001/attempt.claim"
            ),
            "attempt_claim_sha256": (
                "3758259dfe2c8204d151ba2bb69b594131e753266c6f79a5caca3e0e31a22da6"
            ),
            "live_verification_sha256": (
                "e54f632b5573a64247c8fdba9bb691ba7f6a1d902142a1eddd10ff39b2cd09ae"
            ),
            "receipt_path": (
                "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/"
                "run-001/exp016-g1l-receipt.json"
            ),
            "receipt_sha256": (
                "1afd36e4d288c6c00aaf655ee317ba7961f31cedd4418544f899e273855dfdc9"
            ),
            "sidecar_path": (
                "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/"
                "run-001/exp016-g1l-receipt.sha256"
            ),
            "sidecar_sha256": (
                "1da73635d8f10e07abcca6725f5d7f755c2a01cb29a09033ada68db8b207aba8"
            ),
            "status": "verified-qualified",
        },
        "g1_source": {
            "artifact_digest": (
                "sha256:"
                "75b8ac663c29c796586cd22a2c22114f1dd2686163faf8a6089ff1bfe37a63e7"
            ),
            "artifact_id": 8_725_953_882,
            "artifact_name": (
                "exp016-g1-source-v4-"
                "6690c1571445c067ae705d8c18ea8cb67495e21b-30456969885-1"
            ),
            "artifact_size_bytes": 113_666,
            "commit": PARENT_COMMIT,
            "final_job_id": 90_592_929_906,
            "final_outer_result_sha256": (
                "55f1eccf92ae2c557153ba2dfef250813804afa242c716bfb19d99e43361e54b"
            ),
            "final_receipt_sha256": (
                "af2263b963cca20e61b94a1ce9abbc5254c40fd9aaf18476c9e379797b0de60f"
            ),
            "final_run_attempt": 1,
            "final_run_id": 30_456_969_885,
            "pretag_outer_result_sha256": (
                "6bcaeb1a8038b2a095bfdfc6e22f16cbb581de4762033be9af7bc71757e01cd3"
            ),
            "pretag_receipt_sha256": (
                "61fdb817e14f67db893fd770fed746d5b4acfad599efebc8fac2e132bc34ca95"
            ),
            "tag": PARENT_TAG,
            "tag_object": PARENT_TAG_OBJECT,
            "tree": PARENT_TREE,
        },
    }
    assert value["platform"] == {
        "architecture": "x86_64",
        "hostname": "ip-172-31-47-234",
        "os_id": "ubuntu",
        "os_release_sha256": (
            "01af466feb100306498c86aa6bad1815e33036019aa34d4362c20f374ea5c829"
        ),
        "os_version_id": "24.04",
        "python": "CPython 3.12.3",
        "python_executable": "/usr/bin/python3.12",
        "uid": 1000,
    }
    assert value["host_controls"] == {
        "attempt_claim_name": "attempt.claim",
        "campaign_root": ("/home/ubuntu/wafer-qeq-evidence/exp016-d0/run-001"),
        "concurrent_experiments_allowed": False,
        "continuous_same_uid_monitor_interval_ms": 50,
        "exclusive_vm_required": True,
        "fresh_attempt_required": True,
        "network_state_pre_post_required": True,
        "post_attempt_cleanup_required": True,
        "pre_and_post_same_uid_census_required": True,
        "receipt_name": "exp016-d0-receipt.json",
        "receipt_sidecar_name": "exp016-d0-receipt.sha256",
        "rerun_permitted": False,
        "shared_lock_path": ("/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"),
    }


def test_d0_contract_freezes_literal_environment_and_external_tcb():
    value, _payload = _contract()
    repository_root = "/home/ubuntu/wafer-qeq"
    campaign_root = "/home/ubuntu/wafer-qeq-evidence/exp016-d0/run-001"
    sdk_root = "/home/ubuntu/software/cerebras/sdk/cs_sdk"
    assert value["environment_policy"] == {
        "endpoint_alias_prefixes": ["APPTAINERENV_", "SINGULARITYENV_"],
        "forbidden_endpoint_keys": ["CMADDR", "CS_IP_ADDR"],
        "literal_environment": {
            "APPTAINER_CACHEDIR": f"{campaign_root}/apptainer-cache",
            "APPTAINER_TMPDIR": f"{campaign_root}/apptainer-tmp",
            "CEREBRAS_INSTALL_PATH": sdk_root,
            "HOME": f"{campaign_root}/home",
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": f"{sdk_root}:/usr/bin:/bin",
            "PYTHONHASHSEED": "0",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
            "PYTHONPATH": repository_root,
            "TZ": "UTC",
        },
        "repository_root": repository_root,
    }
    records = value["external_tcb"]["records"]
    assert isinstance(records, list)
    assert value["external_tcb"]["continuity_required"] is True
    assert value["external_tcb"]["record_count"] == 9
    assert value["external_tcb"]["same_before_after_required"] is True
    assert [item["role"] for item in records] == [
        "apptainer",
        "cs_python",
        "cslc",
        "in_sif_cslc_driver",
        "in_sif_python",
        "sdk_debug_shell",
        "sdk_sif",
        "version_probe",
        "version_probe_interpreter",
    ]
    expected = {
        "apptainer": (
            "/usr/bin/apptainer",
            "/usr/bin/apptainer",
            "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583",
            47_876_784,
        ),
        "cs_python": (
            f"{sdk_root}/cs_python",
            f"{sdk_root}/cs_python",
            "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6",
            881,
        ),
        "cslc": (
            f"{sdk_root}/cslc",
            f"{sdk_root}/cslc",
            "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3",
            413,
        ),
        "in_sif_cslc_driver": (
            (
                "/cb/toolchains/cslang/rel-sdk-2.10.0/"
                "202604012315-1813-1394a6ea/bin/cslc-driver"
            ),
            (
                "/cb/toolchains/cslang/rel-sdk-2.10.0/"
                "202604012315-1813-1394a6ea/bin/cslc-driver"
            ),
            "2e9df78a57195087745d02dd4df6ca8880976fa4634ed23ad358544643312e35",
            117_616,
        ),
        "in_sif_python": (
            "/python/python-x86_64/bin/python",
            (
                "/cb/toolchains/buildroot/buildroot-all/main/"
                "202601080020-115-9c2a6e07/monolith/"
                "rootfs-x86_64/usr/bin/python3.11"
            ),
            "39803b35bcbcc580b50c12f32341a4fd61f0c389fa071f00a04c53d4f68773f7",
            28_448,
        ),
        "sdk_debug_shell": (
            f"{sdk_root}/sdk_debug_shell",
            f"{sdk_root}/sdk_debug_shell",
            "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9",
            2_054,
        ),
        "sdk_sif": (
            (f"{sdk_root}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"),
            (f"{sdk_root}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"),
            "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a",
            3_456_897_024,
        ),
        "version_probe": (
            f"{repository_root}/tools/exp016_cslc_version_probe_v1",
            f"{repository_root}/tools/exp016_cslc_version_probe_v1",
            "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd",
            456,
        ),
        "version_probe_interpreter": (
            "/usr/bin/dash",
            "/usr/bin/dash",
            "86d31f6fb799e91fa21bad341484564510ca287703a16e9e46c53338776f4f42",
            129_784,
        ),
    }
    for record in records:
        role = record["role"]
        path, resolved, digest, size = expected[role]
        assert record == {
            "mode_octal": "0755",
            "path": path,
            "resolved_path": resolved,
            "role": role,
            "sha256": digest,
            "size_bytes": size,
        }


def test_d0_contract_freezes_one_compiler_observation_and_receipt_semantics():
    value, _payload = _contract()
    assert value["compiler_observation_plan"] == {
        "compile_argv": [
            "cslc",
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
        ],
        "compiler_invocations": 1,
        "compiler_launcher": ("/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc"),
        "importer_invocations": 1,
        "materialization_allowed": False,
        "max_observer_fact_file_bytes": 134_217_728,
        "max_stream_bytes": 4_194_304,
        "max_tree_bytes": 2_147_483_648,
        "max_tree_entries": 100_000,
        "observation_class": "nonpromotable-compiler-observation",
        "observation_name": "exp016-d0-compiler-observation.json",
        "raw_worker_receipt_name": "development-compile-receipt.json",
        "run_name": "run-001",
        "runtime_launch_allowed": False,
        "simulator_launch_allowed": False,
        "version_probe_arguments": ["--version"],
        "version_probe_expected_stdout": ("CSL version 2.10 (Cerebras SDK)\n"),
        "version_probe_invocations": 1,
        "version_probe_must_finish_before_compile": True,
        "version_probe_path": (
            "/home/ubuntu/wafer-qeq/tools/exp016_cslc_version_probe_v1"
        ),
        "worker_run_name": "compile",
        "worker_timeout_seconds": 60,
        "worker_workspace_name": "worker",
    }
    assert value["receipt_policy"] == {
        "attempt_claim_consumes_run_on_any_outcome": True,
        "canonical_ascii_json_plus_lf": True,
        "exclusive_receipt_create": True,
        "failure_status": "compiler-observation-failed",
        "failed_attempt_retained": True,
        "next_gate": "F0 compiler-fact/output-schema freeze",
        "offline_verification_advances_to_f0": False,
        "outcome_selection_allowed": False,
        "pass_status": "compiler-observation-recorded",
        "rerun_permitted": False,
        "same_host_live_verification_required": True,
        "sha256_sidecar_required": True,
    }


def test_d0_source_workflows_are_pinned_exactly_triggered_and_source_only():
    text = WORKFLOW.read_text(encoding="ascii")
    pretag_text = PRETAG_WORKFLOW.read_text(encoding="ascii")
    for path, workflow_text in (
        (WORKFLOW, text),
        (PRETAG_WORKFLOW, pretag_text),
    ):
        payload = path.read_bytes()
        assert payload and b"\r" not in payload and payload.endswith(b"\n")
        assert "workflow_dispatch" not in workflow_text
        assert "pull_request" not in workflow_text
        assert "schedule:" not in workflow_text
        assert "continue-on-error" not in workflow_text
        assert "cancel-in-progress: false" in workflow_text
        assert "permissions:\n  actions: read\n  contents: read\n" in workflow_text
        assert (
            workflow_text.count(
                "actions/checkout@11d5960a326750d5838078e36cf38b85af677262"
            )
            == 1
        )
        assert (
            workflow_text.count(
                "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065"
            )
            == 1
        )
        assert (
            workflow_text.count(
                "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02"
            )
            == 1
        )
        assert "persist-credentials: false" in workflow_text
        assert "fetch-depth: 0" in workflow_text
        assert "runs-on: ubuntu-24.04" in workflow_text
        assert "timeout-minutes: 45" in workflow_text
        assert 'python-version: "3.12.3"' in workflow_text
        assert "--require-hashes" in workflow_text
        assert "--only-binary=:all:" in workflow_text
        assert "--no-deps" in workflow_text
        assert workflow_text.count("tools/run_exp016_d0_source_gate.py") == 1
        assert workflow_text.count("tools/verify_exp016_d0_source_receipt.py") == 1
        assert "tools/run_exp016_d0_compiler_observation.py" not in workflow_text
        assert (
            re.search(r"(?m)^\s*(cslc|cs_python|csrun|fabric_sim)\b", workflow_text)
            is None
        )
        assert "SdkRuntime(" not in workflow_text
        assert "apptainer exec" not in workflow_text.lower()
        assert (
            workflow_text.count(
                "Normalize the exact credential-free origin representation"
            )
            == 1
        )
        assert workflow_text.count("git remote set-url origin") == 1
    assert 'headers = header.split(b"\\n")' in text
    assert 'headers[3].decode("utf-8", errors="strict")' in text
    assert 'header.decode("ascii")' not in text

    assert (
        "\n  push:\n    branches:\n      - agent/private-d0-exp016-source-v3\n"
    ) in pretag_text
    assert "tags:" not in pretag_text
    assert "github.ref_type == 'branch'" in pretag_text
    assert "github.ref == 'refs/heads/agent/private-d0-exp016-source-v3'" in pretag_text
    assert "fail-fast: false" in pretag_text
    assert "max-parallel: 3" in pretag_text
    assert (
        "matrix:\n        replica:\n          - 1\n          - 2\n          - 3\n"
        in pretag_text
    )

    assert "\n  push:\n    tags:\n      - private-d0-exp016-source-v3\n" in text
    assert "branches:" not in text
    assert "github.ref_type == 'tag'" in text
    assert "github.ref == 'refs/tags/private-d0-exp016-source-v3'" in text
    assert "private-d0-exp016-qualified-v3" not in text
    assert text.startswith("name: Experiment016 D0 source qualification v3\n")
    assert pretag_text.startswith(
        "name: Experiment016 D0 source qualification v3 pretag\n"
    )
    assert pretag_text.count(V2_COMMIT) == 1
    assert pretag_text.count(V2_TREE) == 1
    assert text.count(V2_COMMIT) == 2
    assert text.count(V2_TREE) == 1
    assert text.count(V1_COMMIT) == 1
    assert 'git rev-parse "${GITHUB_SHA}^"' in pretag_text
    assert 'git rev-parse "${tagged_commit}^"' in text
    assert 'git rev-parse "${repair_parent_commit}^{tree}"' in pretag_text
    assert 'git rev-parse "${repair_parent_commit}^{tree}"' in text
    assert '"agent/private-d0-exp016-source-v1": (' in text
    assert '"agent/private-d0-exp016-source-v2": (' in text
    assert 'failed_ref = api(f"/git/ref/heads/{branch}")' in text
    assert 'failed_ref["ref"] == f"refs/heads/{branch}"' in text
    assert 'assert_missing_ref(f"tags/{historical_tag}")' in text
    assert "private-d0-exp016-qualified-v2" in text
    assert "refs/tags/private-d0-exp016-source-v2" in pretag_text
    assert "refs/tags/private-d0-exp016-qualified-v2" in pretag_text


def test_d0_pretag_workflow_closes_three_exact_eight_file_artifacts():
    text = PRETAG_WORKFLOW.read_text(encoding="ascii")
    receipt = "exp016-d0-source-v3.receipt.json"
    junit = "exp016-d0-source-v3.junit.xml"
    stdout = "exp016-d0-source-v3.stdout.txt"
    stderr = "exp016-d0-source-v3.stderr.txt"
    outer = "exp016-d0-source-v3.outer-result.json"
    external = "exp016-d0-source-v3.external.sha256"
    host = "exp016-d0-source-host-provenance.txt"
    packages = "exp016-d0-source-installed-packages.txt"
    assert "exp016-d0-source-v3-pretag-replica-${{ matrix.replica }}-${{" in text
    assert "REPLICA_ID: ${{ matrix.replica }}" in text
    assert text.count("id: close_evidence") == 1
    assert (
        text.count("if: ${{ always() && steps.close_evidence.outcome == 'success' }}")
        == 1
    )
    assert 'test "${#evidence_names[@]}" -eq 7' in text
    assert 'test "${#digest_names[@]}" -eq 5' in text
    assert 'test "$(wc -l < "${digest_path}" | tr -d \'[:space:]\')" -eq 5' in text
    assert _shell_array(text, "evidence_names") == (
        receipt,
        junit,
        stdout,
        stderr,
        outer,
        host,
        packages,
    )
    assert _shell_array(text, "digest_names") == (
        receipt,
        junit,
        stdout,
        stderr,
        outer,
    )
    assert _upload_paths(
        text,
        "Always upload the exact eight-file source evidence set",
    ) == tuple(
        f"${{{{ runner.temp }}}}/${{{{ env.ARTIFACT_NAME }}}}/{name}"
        for name in (
            receipt,
            junit,
            stdout,
            stderr,
            outer,
            external,
            host,
            packages,
        )
    )


def test_d0_tagged_workflow_binds_three_replicas_and_safe_designated_bytes():
    text = WORKFLOW.read_text(encoding="ascii")
    assert 'required = [\n              "d0-source-pretag-status",' in text
    assert "for replica in (1, 2, 3):" in text
    assert 'for field in ("id", "name", "digest", "size-bytes"):' in text
    assert "assert order == required" in text
    assert 'assert run["run_attempt"] == 1' in text
    assert 'assert run["previous_attempt_url"] is None' in text
    assert "campaign_query = urllib.parse.urlencode(" in text
    assert 'campaign_response["total_count"] == 1' in text
    assert "assert len(campaign_runs) == 1" in text
    assert 'assert sole_run["id"] == run_id' in text
    assert 'assert sole_run["head_sha"] == head' in text
    assert 'jobs_response["total_count"] == 3' in text
    assert 'artifact_response["total_count"] == 3' in text
    assert "if replica == 1:" in text
    assert "designated = artifact" in text
    assert "request.add_unredirected_header(" in text
    assert '"Authorization", f"Bearer {token}"' in text
    assert "zipfile.ZipFile" in text
    assert "PurePosixPath" in text
    assert "pure.parts == (name,)" in text
    assert "file_type in {0, stat.S_IFREG}" in text
    assert "total_uncompressed <= 64 * 1024 * 1024" in text
    assert "archive_payload = get_bytes(archive_url, 64 * 1024 * 1024)" in text
    assert "info.file_size <= 16 * 1024 * 1024" in text
    runner_text = (ROOT / "tools/run_exp016_d0_source_gate.py").read_text(
        encoding="ascii"
    )
    assert "MAX_COMMAND_STREAM_BYTES: Final = 16 * 1024 * 1024" in runner_text
    assert "MAX_COMBINED_STREAM_BYTES: Final = 16 * 1024 * 1024" in runner_text
    assert "len(infos) == len(expected_names)" in text
    assert "len(lines) == len(digest_names)" in text
    assert 'receipt["outcome"] == "source-qualified"' in text
    assert 'outer["source_qualified"] is True' in text
    assert 'outer["live_workspace_verified"] is True' in text


def test_d0_protocol_matches_the_two_tag_three_replica_one_shot_boundary():
    payload = PROTOCOL.read_bytes()
    assert payload and b"\r" not in payload and payload.endswith(b"\n")
    text = " ".join(payload.decode("ascii").split())
    assert "No D0 compiler attempt has occurred under this protocol." in text
    assert "Retained nonqualifying v1 source campaign" in text
    assert "`30471279437` are retained" in text
    assert "runner ID zero, an empty step list" in text
    assert "payment-or-budget admission was blocked" in text
    assert f"`{FAILURE_RECORD_PATH}`" in text
    assert FAILURE_RECORD_SHA256 in text
    assert "contract and receipt schemas remain version 1" in text
    assert "Retained nonqualifying v2 source campaign" in text
    assert "`30485832444`, attempt 1, are retained" in text
    assert (
        "Every source-gate receipt then failed at the same manifest preflight" in text
    )
    assert "`commands: []`" in text
    assert "the immutable Git tree and Linux checkout record mode `100755`" in text
    assert "outer-verifier `E110` for missing retained JUnit is a secondary" in text
    assert f"`{V2_FAILURE_RECORD_PATH}`" in text
    assert V2_FAILURE_RECORD_SHA256 in text
    assert "three additional deterministic defects masked" in text
    assert "one conditional robustness mismatch" in text
    assert "remains unconsumed" in text
    assert "The active D0 v3 source namespace is" in text
    assert "sole v3 pretag workflow run" in text
    assert "closes v3 as nonqualifying" in text
    assert "three-replica matrix" in text
    assert "exactly one eight-file artifact per replica" in text
    assert "Replica 1 is the prospectively" in text
    assert "`private-d0-exp016-source-v3`" in text
    assert "`private-d0-exp016-qualified-v3`" in text
    assert "`/home/ubuntu/wafer-qeq-evidence/exp016-d0/run-001`" in text
    assert "Its existence permanently consumes" in text
    assert "offline artifact validation" in text
    assert "Only the independent verifier's successful same-host mode" in text
    assert "Fabric Simulator access is not used in D0." in text
    assert "Physical WSE-3 access is not required until H0" in text
    assert "No D0 observation should be described as chemistry" in text
