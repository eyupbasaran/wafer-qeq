"""Prospective, machine-readable checks for the Exp016 G1 trust boundary."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/exp016-g1-source-v4.yml"
PRETAG_WORKFLOW = ROOT / ".github/workflows/exp016-g1-source-v4-pretag.yml"
V3_WORKFLOW = ROOT / ".github/workflows/exp016-g1-source-v3.yml"
V3_PRETAG_WORKFLOW = ROOT / ".github/workflows/exp016-g1-source-v3-pretag.yml"
FAILED_V1_WORKFLOW = ROOT / ".github/workflows/exp016-g1-source.yml"
DECISION = ROOT / "provenance/g1/exp016-simulator-trust-boundary-v1.json"


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def _decision(path: Path = DECISION) -> dict[str, object]:
    return json.loads(
        path.read_text(encoding="utf-8"), object_pairs_hook=_strict_object
    )


def _assert_keys(record: dict[str, object], expected: set[str]) -> None:
    assert set(record) == expected


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_g1_decision_is_bound_to_owner_private_repository_and_g0_parent():
    record = _decision()
    _assert_keys(
        record,
        {
            "amendment",
            "authenticated_external_tcb",
            "authorization",
            "decision_utc",
            "document_bindings",
            "evidence_policy",
            "gate_order",
            "host_requirements",
            "owner",
            "physical_wse3",
            "repository",
            "schema",
            "state",
            "version",
        },
    )
    assert record["schema"] == "waferqeq.exp016.simulator-trust-boundary.v1"
    assert type(record["version"]) is int and record["version"] == 1
    assert record["decision_utc"] == "2026-07-28T15:37:30Z"
    assert record["state"] == "prospective-pre-d0"
    assert record["owner"] == {
        "name": "Eyüp Başaran",
        "github": "eyupbasaran",
        "email": "ebasaran21@ku.edu.tr",
    }
    assert record["repository"] == {
        "visibility": "private",
        "g0_parent_tag": "private-g0-source-v2",
        "g0_parent_commit": "a29d94637e2e4cab3c217ad6f28db26f588dde14",
    }


def test_g1_decision_cross_binds_the_amendment_and_amended_b0_bytes():
    bindings = _decision()["document_bindings"]
    assert bindings == {
        "amendment_path": (
            "experiments/016_generic_csl_backend/"
            "G1_SIMULATOR_TRUST_BOUNDARY_AMENDMENT_2026-07-28.md"
        ),
        "amendment_sha256": (
            "396fbfe02a29c0f3e2e7d7c2267ff1511158ce0756a335ef1a26b79659bee7b1"
        ),
        "amended_b0_path": (
            "experiments/016_generic_csl_backend/"
            "B0_EXECUTABLE_READINESS_AND_RUNBOOK_2026-07-26.md"
        ),
        "amended_b0_sha256": (
            "9f8731ec660102d3a47f09f39f4c9c4b162151c612240ee9b4d3ee8921cf0a5f"
        ),
    }
    assert _sha256(ROOT / bindings["amendment_path"]) == bindings["amendment_sha256"]
    assert _sha256(ROOT / bindings["amended_b0_path"]) == bindings["amended_b0_sha256"]


def test_g1_decision_rejects_duplicate_json_fields(tmp_path):
    duplicate = tmp_path / "duplicate.json"
    duplicate.write_text(
        DECISION.read_text(encoding="utf-8").replace(
            '"schema":', '"schema":"duplicate","schema":', 1
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate JSON field: schema"):
        _decision(duplicate)


def test_g1_claim_boundary_is_dedicated_vm_not_adversarial_host_security():
    record = _decision()
    amendment = record["amendment"]
    _assert_keys(
        amendment,
        {
            "amends",
            "claim_boundary",
            "malicious_root_tamper_resistance_claimed",
            "malicious_same_uid_tamper_resistance_claimed",
            "operator_trusted",
            "reason",
            "vendor_sdk_and_container_runtime_trusted",
        },
    )
    assert amendment["amends"] == (
        "experiments/016_generic_csl_backend/"
        "B0_EXECUTABLE_READINESS_AND_RUNBOOK_2026-07-26.md"
    )
    assert amendment["claim_boundary"] == (
        "non-hostile dedicated-VM scientific reproducibility"
    )
    assert amendment["malicious_same_uid_tamper_resistance_claimed"] is False
    assert amendment["malicious_root_tamper_resistance_claimed"] is False
    assert amendment["vendor_sdk_and_container_runtime_trusted"] is True
    assert amendment["operator_trusted"] is True

    host = record["host_requirements"]
    _assert_keys(
        host,
        {
            "all_attempts_retained_in_denominator",
            "architecture",
            "bounded_process_group_cleanup_required",
            "clean_source_tag_required",
            "concurrent_experiments_allowed",
            "endpoint_environment_keys_forbidden",
            "exclusive_campaign_lock_required",
            "exclusive_vm_required",
            "fresh_campaign_roots_required",
            "host_control_python",
            "network_egress_state_must_be_recorded",
            "os",
            "pre_and_post_process_census_required",
            "sdk_internal_python",
        },
    )
    assert host["os"] == "Ubuntu 24.04 LTS"
    assert host["architecture"] == "x86_64"
    assert host["host_control_python"] == "CPython 3.12.3"
    assert host["sdk_internal_python"] == "CPython 3.11.8"
    assert host["exclusive_vm_required"] is True
    assert host["concurrent_experiments_allowed"] is False
    for field in (
        "clean_source_tag_required",
        "fresh_campaign_roots_required",
        "pre_and_post_process_census_required",
        "exclusive_campaign_lock_required",
        "network_egress_state_must_be_recorded",
        "bounded_process_group_cleanup_required",
        "all_attempts_retained_in_denominator",
    ):
        assert host[field] is True
    assert host["endpoint_environment_keys_forbidden"] == [
        "CMADDR",
        "CS_IP_ADDR",
    ]


def test_g1_sdk_candidates_are_facts_to_qualify_not_completed_claims():
    record = _decision()
    tcb = record["authenticated_external_tcb"]
    _assert_keys(tcb, {"required", "sdk_sif_candidate", "cslc_driver_candidate"})
    assert tcb["required"] == [
        "host cslc wrapper bytes and filesystem identity",
        "host version-probe launcher bytes and filesystem identity",
        "host sdk_debug_shell wrapper bytes and filesystem identity",
        "Apptainer executable, configuration, helpers, and version",
        "SDK 2.10 SIF bytes, size, and SHA-256",
        ("in-SIF cslc-driver path, version stdout, and independently observed SHA-256"),
        "in-SIF Python path and version",
        "hash-locked host-side Python compiler-audit and test dependencies",
    ]
    sif = tcb["sdk_sif_candidate"]
    _assert_keys(sif, {"path", "size_bytes", "sha256", "qualified_same_host"})
    assert sif["path"] == (
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
        "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
    )
    assert type(sif["size_bytes"]) is int
    assert sif["size_bytes"] == 3_456_897_024
    assert sif["sha256"] == (
        "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
    )
    assert sif["qualified_same_host"] is False
    driver = tcb["cslc_driver_candidate"]
    _assert_keys(driver, {"internal_path", "version_stdout", "qualified_same_host"})
    assert driver["internal_path"] == (
        "/cb/toolchains/cslang/rel-sdk-2.10.0/"
        "202604012315-1813-1394a6ea/bin/cslc-driver"
    )
    assert driver["version_stdout"] == "CSL version 2.10 (Cerebras SDK)\n"
    assert driver["qualified_same_host"] is False


def test_g1_authorizations_are_all_false_and_gate_order_is_orthogonal():
    record = _decision()
    assert record["authorization"] == {
        "compiler_observation": False,
        "compile_promotion": False,
        "simulator_launch": False,
        "timing_analysis": False,
        "wse_launch": False,
        "performance_claim": False,
    }
    assert record["gate_order"] == [
        "G1-S source and protocol freeze",
        "G1-L same-host SDK and runtime qualification",
        "D0 nonpromotable compiler observation",
        "F0 observed output-schema freeze",
        "C0 two fresh compile audits",
        "C1 independent legality and resource headroom audit",
        "U0 untimed synthetic Fabric Simulator transduction",
        "N0 timer-free chemistry numerical correctness",
        "T0 prospectively frozen simulator timing",
        "H0 physical WSE-3 untimed qualification",
        "H1 physical WSE-3 timing",
    ]
    policy = record["evidence_policy"]
    assert policy == {
        "development_compile_d0_promotable": False,
        "failed_fixtures_remain_in_denominator": True,
        "repair_requires_new_source_tag_and_campaign": True,
        "compiled_vendor_artifacts_repository_policy": (
            "external-private-evidence-only"
        ),
        "simulator_stats_before_timing_freeze": ("hash-and-quarantine-without-parsing"),
        "host_wall_time_scientifically_eligible": False,
        "device_cycles_eligible_before_t0_freeze": False,
        "result_based_reruns_allowed": False,
        "sdk_version_shopping_allowed": False,
    }


def test_g1_source_workflow_is_exact_tag_only_pinned_and_source_only():
    payload = WORKFLOW.read_bytes()
    pretag_payload = PRETAG_WORKFLOW.read_bytes()
    assert hashlib.sha256(FAILED_V1_WORKFLOW.read_bytes()).hexdigest() == (
        "44f50bdc9d0b6b77013cbb2bc7b499daab214e774249ffecc5831949db0c0da4"
    )
    assert hashlib.sha256(V3_WORKFLOW.read_bytes()).hexdigest() == (
        "f0d5749cc1b5bf1287019a55599798b1ae6abe25cb7600c37f709c32b068273f"
    )
    assert hashlib.sha256(V3_PRETAG_WORKFLOW.read_bytes()).hexdigest() == (
        "41e93f3e3eb8ad129c20d115f640c9034af1b65251d7a2d8a29d3862804a493f"
    )

    assert payload and b"\r" not in payload and payload.endswith(b"\n")
    assert (
        pretag_payload
        and b"\r" not in pretag_payload
        and pretag_payload.endswith(b"\n")
    )
    text = payload.decode("ascii")
    pretag_text = pretag_payload.decode("ascii")

    failed_v3_pretag_commit = "53e52a70b1152bc569098d3dbe88c62d0de02e22"
    failed_v3_pretag_record = (
        "provenance/g1/exp016-g1-source-v3-hosted-pretag-failure-record-v1.json"
    )
    failed_v3_pretag_record_sha256 = (
        "5ff3556cf2c8f0abac7d12f6accff644b228d0abeb501bb73e76aa3efb2bfe70"
    )
    qualified_v3_tag_object = "7fa1b0842d6886ada38cbb14c09da9c647e70dff"
    qualified_v3_commit = "75f7c64d9c6ba5893b8d6fbe887f4ebf8a49ed33"
    qualified_v3_tree = "c5956848fb52d45e2d47e3d8a086fe6c04dec8d6"
    qualified_v3_artifact_digest = (
        "sha256:1c7beb33b143b9454e9074ab64c9755b389b72540b520e0822458d1e6de32a7f"
    )
    qualified_v3_receipt_sha256 = (
        "c1e04a0b04b8e19dae8335f49a49744b66299a8d84d9f1e48b5c98236da2e98b"
    )
    qualified_v3_outer_sha256 = (
        "301b6da185e99ba990f8c3a889b8d35c32ae98fb16282547e6d1beabbdabdf9c"
    )

    for workflow_text in (text, pretag_text):
        assert '"Authorization": f"Bearer {token}",' not in workflow_text
        assert (
            workflow_text.count(
                "request.add_unredirected_header(\n"
                '                  "Authorization", f"Bearer {token}"\n'
                "              )"
            )
            == 1
        )
        assert workflow_text.count(failed_v3_pretag_commit) == 1
        assert workflow_text.count(failed_v3_pretag_record) == 1
        assert workflow_text.count(failed_v3_pretag_record_sha256) == 1
        assert workflow_text.count('failed_v3_pretag_record_sha="$(sha256sum \\') == 1
        assert (
            workflow_text.count(
                'test "${failed_v3_pretag_record_sha}" = \\\n'
                '            "${failed_v3_pretag_record_expected_sha}"'
            )
            == 1
        )
        assert qualified_v3_tag_object in workflow_text
        assert qualified_v3_commit in workflow_text
        assert qualified_v3_tree in workflow_text
        assert "qualified_v3_path_count='206'" in workflow_text
        assert 'git rev-parse "${qualified_v3_ref}^{tree}"' in workflow_text
        assert 'git ls-tree -r --name-only "${qualified_v3_commit}"' in workflow_text
        assert (
            "--contract provenance/g1/exp016-g1-linux-source-gate-v6.json"
            in workflow_text
        )
        assert "exp016-g1-linux-source-gate-v5.json" not in workflow_text
        for forbidden in (
            " cslc ",
            " cs_python ",
            " csrun ",
            " fabric_simulator ",
            " apptainer ",
        ):
            assert forbidden not in workflow_text.lower()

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

    receipt = "exp016-g1-source-v4.receipt.json"
    junit = "exp016-g1-source-v4.junit.xml"
    stdout = "exp016-g1-source-v4.stdout.txt"
    stderr = "exp016-g1-source-v4.stderr.txt"
    outer = "exp016-g1-source-v4.outer-result.json"
    external = "exp016-g1-source-v4.external.sha256"
    host = "exp016-g1-host-provenance.txt"
    packages = "exp016-g1-installed-packages.txt"
    stress = "exp016-g1-source-v4.portability-stress.txt"

    assert "\n  push:\n    tags:\n      - private-g1-exp016-source-v4\n" in text
    assert "workflow_dispatch" not in text
    assert "pull_request" not in text
    assert "branches:" not in text
    assert "permissions:\n  actions: read\n  contents: read\n" in text
    assert "cancel-in-progress: false" in text
    assert text.count("actions/checkout@11d5960a326750d5838078e36cf38b85af677262") == 1
    assert (
        text.count("actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065") == 1
    )
    assert (
        text.count("actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02")
        == 1
    )
    assert "persist-credentials: false" in text
    assert "ref: ${{ github.ref }}" in text
    assert "fetch-depth: 0" in text
    assert 'git cat-file -t "${tag_ref}"' in text
    assert 'git cat-file -t "${qualified_v3_ref}"' in text
    assert 'git rev-parse "${qualified_v3_ref}"' in text
    assert (
        'git merge-base --is-ancestor \\\n            "${qualified_v3_commit}"' in text
    )
    assert "private-g0-source-v2" in text
    assert "private-g1-exp016-source-v1" in text
    assert "0acd11cc226174738de2752c9ce06c587d04322b" in text
    assert "9957a4c1e9a92919236c1ca51772d52d4fd9a2dd" in text
    assert "private-g1-exp016-source-v2" in text
    assert "43e2235f77d9444ae9fa189e094c86808f9d9005" in text
    assert "cc2b4726846710a9127595069fd5136c88ded3e9" in text
    assert (
        "prior-failed-v2-tag-object: 43e2235f77d9444ae9fa189e094c86808f9d9005"
    ) in text
    assert "v2-failure-record-sha256: ${v2_failure_record_sha}" in text
    assert (
        text.count(
            'grep -Fxc "v3-pretag-failure-record-sha256: '
            '${failed_v3_pretag_record_sha}"'
        )
        == 1
    )
    assert "2e96ce118b4e8a1ed3303e4d78f5b5f44218df036909e72fdef1c52794954dd3" in text
    assert text.count("git merge-base --is-ancestor") == 5
    assert "a29d94637e2e4cab3c217ad6f28db26f588dde14" in text
    assert "git status --porcelain=v1 --untracked-files=all" in text
    assert "provenance/g1/exp016-g1-source-manifest-v4.jsonl" in text
    assert "provenance/g1/exp016-g1-linux-testcase-ledger-v4.jsonl" in text
    assert "provenance/g1/exp016-g1-linux-testcase-collection-receipt-v4.json" in text
    for field in (
        "contract-sha256",
        "source-manifest-sha256",
        "workflow-sha256",
        "pretag-workflow-sha256",
        "collection-ledger-sha256",
        "collection-receipt-sha256",
    ):
        assert f"{field}: ${{" in text
    assert 'tag_value("source-gate-status", r"qualified")' in text
    assert 'tag_value("source-gate-receipt-artifact-replica", r"1")' in text
    assert '"source-gate-receipt-sha256", r"[0-9a-f]{64}"' in text
    assert '"source-gate-outer-result-sha256", r"[0-9a-f]{64}"' in text
    assert "prior-qualified-v3-tag-object" in text
    assert "prior-qualified-v3-commit" in text
    assert "prior-qualified-v3-tree" in text
    assert "prior-qualified-v3-path-count" in text
    assert 'tag_value("pretag-run-id", r"[1-9][0-9]*")' in text
    assert 'tag_value("pretag-run-attempt", r"1")' in text
    assert text.count('f"pretag-artifact-replica-{replica}-id"') == 1
    assert text.count('f"pretag-artifact-replica-{replica}-digest"') == 1
    assert text.count('f"pretag-artifact-replica-{replica}-size-bytes"') == 1
    assert 'run["conclusion"] == "success"' in text
    assert 'run["head_sha"] == tagged_sha' in text
    assert 'artifact_response["total_count"] == 3' in text
    assert 'branch_ref["object"]["sha"] == tagged_sha' in text
    assert "designated_artifact = artifact" in text
    assert 'artifact["archive_download_url"] == expected_url' in text
    assert "hashlib.sha256(archive_payload).hexdigest()" in text
    assert "zipfile.ZipFile" in text
    assert "PurePosixPath" in text
    assert "pure.parts == (name,)" in text
    assert "file_type in {0, stat.S_IFREG}" in text
    assert "total_uncompressed <= 32 * 1024 * 1024" in text
    assert 'verify_external_digests(v4_members, "v4", include_stress=True)' in text
    assert (
        "hashlib.sha256(receipt_payload).hexdigest() == source_receipt_sha256" in text
    )
    assert "hashlib.sha256(outer_payload).hexdigest() == source_outer_sha256" in text
    assert 'outer["receipt_sha256"] == source_receipt_sha256' in text
    assert "30439974088" in text
    assert "90536676339" in text
    assert "8719024467" in text
    assert qualified_v3_artifact_digest in text
    assert qualified_v3_receipt_sha256 in text
    assert qualified_v3_outer_sha256 in text
    assert "99864" in text
    assert "7767" in text
    assert 'prior_artifact_response["total_count"] == 1' in text
    assert 'verify_external_digests(v3_members, "v3", include_stress=False)' in text
    assert "git verify-tag" not in text
    assert "fetch-depth: 1" not in text
    assert "submodules: false" in text
    assert "lfs: false" in text
    assert "set-safe-directory: false" in text
    assert 'python-version: "3.12.3"' in text
    assert "runs-on: ubuntu-24.04" in text
    assert "6d0f2d3600b25e7feaa2283dc2ef03cb598ce94cb88b0586da46f938602ed51b" in text
    assert "9942c5707c1486dad29df31f73910ae72c559caa2e44fc2c246d66e4202dc62e" in text
    assert "--require-hashes" in text
    assert "--only-binary=:all:" in text
    assert "--no-deps" in text
    assert "command -v git > /dev/null" in text
    assert "test -x /usr/bin/cc" in text
    assert "AMBIENT_TOOL_IDENTITIES_QUALIFYING=false" in text
    assert "-m pytest" not in text
    assert text.count("tools/run_exp016_g1_source_gate.py") == 1
    assert text.count("tools/verify_exp016_g1_source_receipt.py") == 1
    assert text.count("if: ${{ always() }}") == 2
    assert "retention-days: 90" in text
    assert "overwrite: false" in text
    assert text.count("id: close_evidence") == 1
    assert (
        text.count("if: ${{ always() && steps.close_evidence.outcome == 'success' }}")
        == 1
    )
    assert 'test "${#evidence_names[@]}" -eq 7' in text
    assert 'test "${#digest_names[@]}" -eq 5' in text
    assert 'test "$(wc -l < "${digest_path}" | tr -d \'[:space:]\')" -eq 5' in text
    assert text.count('if ! test -e "${path}" && ! test -L "${path}"; then') == 1
    assert (
        text.count("# Post-verification transport placeholder; not execution evidence.")
        == 1
    )
    assert text.count('(set -o noclobber; : > "${path}")') == 1
    assert text.count('(cd "${evidence_dir}" && sha256sum -- "${name}")') == 1
    assert 'if test -f "${path}"; then' not in text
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
    assert _upload_paths(text, "Upload exact G1-S evidence") == tuple(
        f"${{{{ runner.temp }}}}/{name}"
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

    assert (
        "\n  push:\n    branches:\n      - agent/private-g1-exp016-source-v4\n"
    ) in pretag_text
    assert "tags:" not in pretag_text
    assert "workflow_dispatch" not in pretag_text
    assert "pull_request" not in pretag_text
    assert "permissions:\n  actions: read\n  contents: read\n" in pretag_text
    assert "github.event_name == 'push'" in pretag_text
    assert "github.ref_type == 'branch'" in pretag_text
    assert "github.ref == 'refs/heads/agent/private-g1-exp016-source-v4'" in pretag_text
    assert "fail-fast: false" in pretag_text
    assert "max-parallel: 3" in pretag_text
    assert (
        "matrix:\n        replica:\n          - 1\n          - 2\n          - 3\n"
        in pretag_text
    )
    assert "continue-on-error" not in pretag_text
    assert "retry" not in pretag_text.lower()
    assert "rerun" not in pretag_text.lower()
    assert pretag_text.count("tools/run_exp016_g1_source_gate.py") == 1
    assert pretag_text.count("tools/verify_exp016_g1_source_receipt.py") == 1
    assert pretag_text.count("-B -m pytest") == 1
    assert "for iteration in $(seq 1 100)" in pretag_text
    assert "repetitions_required=100" in pretag_text
    assert "repetitions_passed=100" in pretag_text
    assert "test_descendant_holding_pipes_cannot_extend_deadline" in pretag_text
    assert "test_git_preflight_accepts_exact_seal_then_rejects_dirty_tree" in (
        pretag_text
    )
    assert "waferqeq.exp016.g1-v4-portability-stress-log.v1" in pretag_text
    assert "exp016-g1-v4-stress-replica" in pretag_text
    assert "exp016-g1-source-v4.portability-stress.txt" in pretag_text
    assert "waferqeq.exp016.g1-v3-portability-stress-log.v1" not in pretag_text
    assert "exp016-g1-v3-stress-replica" not in pretag_text
    assert "exact nine-file replica evidence set" in pretag_text
    assert pretag_text.count("git merge-base --is-ancestor") == 4
    assert "private-g0-source-v2" in pretag_text
    assert "private-g1-exp016-source-v1" in pretag_text
    assert "private-g1-exp016-source-v2" in pretag_text
    assert "private-g1-exp016-source-v3" in pretag_text
    assert "43e2235f77d9444ae9fa189e094c86808f9d9005" in pretag_text
    assert "cc2b4726846710a9127595069fd5136c88ded3e9" in pretag_text
    assert (
        "2e96ce118b4e8a1ed3303e4d78f5b5f44218df036909e72fdef1c52794954dd3"
        in pretag_text
    )
    assert "30439974088" in pretag_text
    assert "90536676339" in pretag_text
    assert "8719024467" in pretag_text
    assert qualified_v3_artifact_digest in pretag_text
    assert qualified_v3_receipt_sha256 in pretag_text
    assert qualified_v3_outer_sha256 in pretag_text
    assert "99864" in pretag_text
    assert "7767" in pretag_text
    assert 'artifact["archive_download_url"] == expected_url' in pretag_text
    assert "hashlib.sha256(archive_payload).hexdigest()" in pretag_text
    assert "zipfile.ZipFile" in pretag_text
    assert 'artifact_response["total_count"] == 1' in pretag_text
    assert pretag_text.count("id: close_evidence") == 1
    assert (
        pretag_text.count(
            "if: ${{ always() && steps.close_evidence.outcome == 'success' }}"
        )
        == 1
    )
    assert 'test "${#evidence_names[@]}" -eq 8' in pretag_text
    assert 'test "${#digest_names[@]}" -eq 6' in pretag_text
    assert (
        'test "$(wc -l < "${digest_path}" | tr -d \'[:space:]\')" -eq 6' in pretag_text
    )
    assert pretag_text.count('if ! test -e "${path}" && ! test -L "${path}"; then') == 1
    assert (
        pretag_text.count(
            "# Post-verification transport placeholder; not execution evidence."
        )
        == 1
    )
    assert pretag_text.count('(set -o noclobber; : > "${path}")') == 1
    assert pretag_text.count('(cd "${evidence_dir}" && sha256sum -- "${name}")') == 1
    assert 'if test -f "${path}"; then' not in pretag_text
    assert _shell_array(pretag_text, "evidence_names") == (
        receipt,
        junit,
        stdout,
        stderr,
        outer,
        host,
        packages,
        stress,
    )
    assert _shell_array(pretag_text, "digest_names") == (
        receipt,
        junit,
        stdout,
        stderr,
        outer,
        stress,
    )
    assert _upload_paths(
        pretag_text,
        "Always upload the exact nine-file replica evidence set",
    ) == tuple(
        f"${{{{ runner.temp }}}}/${{{{ env.EVIDENCE_STEM }}}}/{name}"
        for name in (
            receipt,
            junit,
            stdout,
            stderr,
            outer,
            external,
            host,
            packages,
            stress,
        )
    )


def test_physical_wse3_is_deferred_until_the_declared_hardware_gate():
    physical = _decision()["physical_wse3"]
    assert physical == {
        "required_now": False,
        "first_indispensable_gate": "H0 physical WSE-3 untimed qualification",
        "contact_trigger": (
            "After line, branch, and congested U0 simulator fixtures pass and "
            "the readiness packet is frozen; earlier contact is optional "
            "lead-time management."
        ),
        "professor_or_pi_required_now": False,
    }
