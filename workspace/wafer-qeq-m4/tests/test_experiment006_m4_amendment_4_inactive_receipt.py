from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
LIVE_RECEIPT_PATH = (
    "provenance/protocol_freezes/"
    "m4_sparse_multicast_amendment_4_freeze_v1.json"
)
LIVE_RECEIPT = ROOT / LIVE_RECEIPT_PATH
INACTIVE_FIXTURE = (
    ROOT
    / "tests/fixtures/"
    "m4_sparse_multicast_amendment_4_freeze_inactive_v1.json"
)
INACTIVE_RECEIPT_BYTES = 7557
INACTIVE_RECEIPT_SHA256 = (
    "54b1a973e3f073ef6bec85065d37fb263362549c9a029d66d3445c9eb687ed5e"
)
INACTIVE_RECEIPT_GIT_BLOB_OID = "31ee6e7cb9861117c7461859cab0612fa08233ec"
INACTIVE_FIXTURE_PATH = (
    "tests/fixtures/m4_sparse_multicast_amendment_4_freeze_inactive_v1.json"
)
SOURCE_COMMIT = "0090e7e9ee160f5043a8736be4e5d71e0b3ed7cc"
SOURCE_TREE = "14effb7865dc80c1912ac680e54fe5f66e9c461b"


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant: {value}")


def _strict_json(payload: bytes) -> dict[str, object]:
    text = payload.decode("ascii")
    assert text.encode("ascii") == payload
    value = json.loads(
        text,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_constant,
    )
    assert isinstance(value, dict)
    assert payload == (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")
    return value


def _receipt() -> dict[str, object]:
    payload = INACTIVE_FIXTURE.read_bytes()
    assert len(payload) == INACTIVE_RECEIPT_BYTES
    assert _sha256(payload) == INACTIVE_RECEIPT_SHA256
    return _strict_json(payload)


def _assert_live_receipt_preserves_inactive_fixture() -> None:
    inactive_payload = INACTIVE_FIXTURE.read_bytes()
    live_payload = LIVE_RECEIPT.read_bytes()
    live_receipt = _strict_json(live_payload)
    status = live_receipt.get("status")

    if status == "owner-review-pending-inactive":
        assert live_payload == inactive_payload
        return

    assert status == "active-owner-authorized"
    historical = live_receipt["historical_inactive_amendment4"]
    bindings = live_receipt["bindings"]
    governance_commit = bindings["run003_governance_commit"]
    assert historical == {
        "path": INACTIVE_FIXTURE_PATH,
        "bytes": INACTIVE_RECEIPT_BYTES,
        "sha256": INACTIVE_RECEIPT_SHA256,
        "git_blob_oid": INACTIVE_RECEIPT_GIT_BLOB_OID,
        "source_commit": governance_commit,
        "record": _receipt(),
    }
    source_commit = historical["source_commit"]
    assert isinstance(source_commit, str)
    assert re.fullmatch(r"[0-9a-f]{40}", source_commit)
    assert source_commit == governance_commit
    assert _git("rev-parse", "--verify", f"{source_commit}^{{commit}}").decode().strip() == (
        source_commit
    )
    assert _git("rev-parse", f"{source_commit}^").decode().strip() == SOURCE_COMMIT
    assert _git("merge-base", "--is-ancestor", source_commit, "HEAD") == b""
    for path in (INACTIVE_FIXTURE_PATH, LIVE_RECEIPT_PATH):
        assert _git("rev-parse", f"{source_commit}:{path}").decode().strip() == (
            INACTIVE_RECEIPT_GIT_BLOB_OID
        )
        assert _git_file(source_commit, path) == inactive_payload


def _git(*arguments: str) -> bytes:
    return subprocess.check_output(
        ["git", *arguments],
        cwd=ROOT,
        stderr=subprocess.DEVNULL,
    )


def _git_file(revision: str, path: str) -> bytes:
    return _git("show", f"{revision}:{path}")


def _embedded_contract(payload: bytes) -> dict[str, object]:
    text = payload.decode("utf-8")
    match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        text,
        flags=re.DOTALL,
    )
    assert match is not None
    value = json.loads(
        match.group(1),
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_constant,
    )
    assert isinstance(value, dict)
    return value


def test_receipt_is_canonical_strictly_inactive_and_grants_no_authority() -> None:
    receipt = _receipt()
    assert INACTIVE_FIXTURE != LIVE_RECEIPT
    _assert_live_receipt_preserves_inactive_fixture()
    with pytest.raises(ValueError, match="duplicate JSON key"):
        _strict_json(b'{"x":1,"x":2}\n')
    with pytest.raises(ValueError, match="non-finite JSON constant"):
        _strict_json(b'{"x":NaN}\n')
    assert set(receipt) == {
        "schema",
        "version",
        "status",
        "freeze_date_utc",
        "authority",
        "owner_approval",
        "claim_boundary",
        "bindings",
        "terminal_predecessor",
        "execution_scope",
        "activation_requirements",
        "nonclaims",
    }
    assert receipt["schema"] == "waferqeq.m4-sparse-multicast-amendment-4-freeze"
    assert receipt["version"] == 1
    assert receipt["status"] == "owner-review-pending-inactive"
    assert receipt["freeze_date_utc"] is None
    assert receipt["owner_approval"] is None
    authority = receipt["authority"]
    assert set(authority) == {
        "owner_review_completed",
        "procedural_repair_bytes_frozen",
        "network_authorized",
        "compile_authorized",
        "execution_authorized",
        "materialization_authorized",
        "fabric_simulator_execution_authorized",
        "retained_timing_authorized",
        "retry_authorized",
        "outcome_access_authorized",
        "cleanup_authorized",
        "overwrite_authorized",
        "scope_expansion_authorized",
        "physical_wse3_execution_authorized",
        "production_readiness_claimed",
        "scientific_evidence_claimed",
    }
    assert all(value is False for value in authority.values())
    assert receipt["claim_boundary"].startswith("Inactive planning receipt only;")


def test_receipt_binds_the_exact_amendment_source_commit_without_cycles() -> None:
    bindings = _receipt()["bindings"]
    assert set(bindings) == {
        "activation_parent_commit",
        "amendment_4",
        "amendment_source_commit",
        "amendment_source_tree",
        "attempt004_curated_terminal_archive",
        "attempt004_failure_closure",
        "attempt004_failure_verifier",
        "corrected_compile_auditor",
        "gate_e_archive",
        "governance_tests",
        "literal_symbol_fixture",
        "prior_run002_activation_repair_receipt",
        "qualification_custody_commit",
        "run003_activation_gate",
        "run003_governance_commit",
        "run003_preactivation_qualification",
        "run003_wrapper",
    }
    assert bindings["amendment_source_commit"] == SOURCE_COMMIT
    assert bindings["amendment_source_tree"] == SOURCE_TREE
    assert _git("rev-parse", f"{SOURCE_COMMIT}^{{tree}}").decode().strip() == SOURCE_TREE
    assert _git("rev-parse", f"{SOURCE_COMMIT}^").decode().strip() == (
        "0cd4f62da6f207b18277af65913c65fb2d396487"
    )
    changed = _git(
        "diff-tree",
        "--no-commit-id",
        "--name-only",
        "-r",
        SOURCE_COMMIT,
    ).decode().splitlines()
    assert set(changed) == {
        "experiments/006_cho105_sparse_wse/"
        "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_4.md",
        "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py",
        "tests/fixtures/m4_compiled_task_symbols_gate_e_r2_rank0_v1.json",
        "tests/test_experiment006_m4_compile_audit.py",
        "tests/test_experiment006_m4_preregistration_amendment_4.py",
    }

    amendment_record = bindings["amendment_4"]
    assert amendment_record == {
        "path": (
            "experiments/006_cho105_sparse_wse/"
            "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_4.md"
        ),
        "bytes": 15_786,
        "sha256": (
            "7670f180c94468bfada7739f7b30b4feb0d9f4f474477d2c219f92c693065019"
        ),
        "embedded_contract_schema": (
            "waferqeq-m4-preregistration-amendment-4-document-v1"
        ),
        "embedded_contract_canonical_bytes": 8274,
        "embedded_contract_canonical_sha256": (
            "3f91735cdc8c930c7d3e799dd9d520a23625b947ce49038b9c52655d3a3dc05d"
        ),
        "embedded_contract_hash_scope": "sha256-of-sorted-compact-ascii-json",
    }
    amendment_payload = _git_file(SOURCE_COMMIT, amendment_record["path"])
    assert len(amendment_payload) == amendment_record["bytes"]
    assert _sha256(amendment_payload) == amendment_record["sha256"]
    contract = _embedded_contract(amendment_payload)
    canonical_contract = json.dumps(
        contract,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
    assert contract["schema"] == amendment_record["embedded_contract_schema"]
    assert len(canonical_contract) == amendment_record["embedded_contract_canonical_bytes"]
    assert _sha256(canonical_contract) == amendment_record[
        "embedded_contract_canonical_sha256"
    ]

    assert bindings["corrected_compile_auditor"] == {
        "path": "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py",
        "bytes": 32_333,
        "sha256": (
            "b517344e5dcaa041740e36f5b2c5306572ba1793ba4d6aca97765a2bce9d712c"
        ),
        "before_bytes": 32_289,
        "before_sha256": (
            "a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6"
        ),
        "selector_replacements_exactly": 4,
        "reverse_normalization_reconstructs_before_bytes": True,
    }
    assert bindings["literal_symbol_fixture"] == {
        "path": "tests/fixtures/m4_compiled_task_symbols_gate_e_r2_rank0_v1.json",
        "bytes": 2810,
        "sha256": (
            "c17cdf17df99beb9af7b1ed4cc0e373daf75257a5415acf2aa6d60301005ccab"
        ),
    }
    assert bindings["governance_tests"] == [
        {
            "path": "tests/test_experiment006_m4_compile_audit.py",
            "bytes": 21_003,
            "sha256": (
                "ebe5e28418e1559089720f454570f37b817496e4b9ed07c62a6f7bd3ef813a80"
            ),
        },
        {
            "path": "tests/test_experiment006_m4_preregistration_amendment_4.py",
            "bytes": 10_672,
            "sha256": (
                "e25f0093cbd7ed7224e0617684686f481627f6d5811592d2827dd23c82cded4d"
            ),
        },
    ]
    for record in (
        bindings["corrected_compile_auditor"],
        bindings["literal_symbol_fixture"],
        *bindings["governance_tests"],
    ):
        payload = _git_file(SOURCE_COMMIT, record["path"])
        assert len(payload) == record["bytes"]
        assert _sha256(payload) == record["sha256"]
        assert (ROOT / record["path"]).read_bytes() == payload

    auditor = bindings["corrected_compile_auditor"]
    selector = contract["selector_erratum"]
    assert selector["after"]["bytes"] == auditor["bytes"]
    assert selector["after"]["sha256"] == auditor["sha256"]
    assert selector["before"]["bytes"] == auditor["before_bytes"]
    assert selector["before"]["sha256"] == auditor["before_sha256"]
    assert selector["selector_replacements_exactly"] == (
        auditor["selector_replacements_exactly"]
    )
    assert selector["reverse_normalization_reconstructs_before_bytes"] is True
    assert auditor["selector_replacements_exactly"] == 4
    assert auditor["reverse_normalization_reconstructs_before_bytes"] is True
    auditor_payload = _git_file(SOURCE_COMMIT, auditor["path"])
    assert auditor_payload.count(b"trampoline.reduce_mod.") == 4
    normalized = auditor_payload.replace(b"trampoline.reduce_mod.", b"reduce_mod.")
    assert len(normalized) == auditor["before_bytes"]
    assert _sha256(normalized) == auditor["before_sha256"]


def test_receipt_binds_terminal_evidence_without_salvage_or_reactivation() -> None:
    receipt = _receipt()
    bindings = receipt["bindings"]
    expected_external = {
        "attempt004_failure_closure": {
            "location_policy": "sibling-of-repository-root",
            "sibling_filename": (
                "m4_run002_g16_science_attempt004_compiled_tree_audit_"
                "failure_closure_v1.json"
            ),
            "bytes": 8029,
            "sha256": (
                "1b3db93cce02fc167ee6346a5b14c4d3bbc483320e41971fcc3f52057dc0c281"
            ),
        },
        "attempt004_failure_verifier": {
            "location_policy": "sibling-of-repository-root",
            "sibling_filename": (
                "verify_m4_run002_g16_science_attempt004_failure_closure_v1.py"
            ),
            "bytes": 16_667,
            "sha256": (
                "8d15ea5476a1dcd1bba8fb807bbc13c30338ce4e8fd17ea8df3840bb8e7e6430"
            ),
        },
        "attempt004_curated_terminal_archive": {
            "location_policy": "sibling-of-repository-root",
            "sibling_filename": (
                "m4-run002-g16-science-attempt004-evidence-v2.tar.gz"
            ),
            "bytes": 56_867,
            "sha256": (
                "597ef73b2622f21046141893bc6205234373987ced3d8049894a06b37f9b7346"
            ),
        },
    }
    for key, expected in expected_external.items():
        record = bindings[key]
        assert record == expected
        assert record["location_policy"] == "sibling-of-repository-root"
        path = ROOT.parent / record["sibling_filename"]
        if path.is_file():
            payload = path.read_bytes()
            assert len(payload) == record["bytes"]
            assert _sha256(payload) == record["sha256"]

    gate_e = bindings["gate_e_archive"]
    assert gate_e == {
        "path": (
            "evidence/gate-e/campaign-v4/"
            "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
        ),
        "bytes": 30_082_067,
        "sha256": (
            "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"
        ),
        "sdk_sha256": (
            "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
        ),
    }
    gate_e_path = ROOT / gate_e["path"]
    if gate_e_path.is_file():
        gate_e_payload = gate_e_path.read_bytes()
        assert len(gate_e_payload) == gate_e["bytes"]
        assert _sha256(gate_e_payload) == gate_e["sha256"]

    prior = bindings["prior_run002_activation_repair_receipt"]
    assert prior == {
        "path": (
            "provenance/protocol_freezes/"
            "m4_sparse_multicast_run002_activation_repair_v1.json"
        ),
        "bytes": 10_035,
        "sha256": (
            "1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106"
        ),
        "consumed_historical_authority": True,
        "reactivation_allowed": False,
    }
    prior_payload = (ROOT / prior["path"]).read_bytes()
    assert len(prior_payload) == prior["bytes"]
    assert _sha256(prior_payload) == prior["sha256"]
    assert prior["consumed_historical_authority"] is True
    assert prior["reactivation_allowed"] is False
    prior_value = _strict_json(prior_payload)
    assert prior_value["status"] == "active-owner-authorized"

    amendment = bindings["amendment_4"]
    contract = _embedded_contract(_git_file(SOURCE_COMMIT, amendment["path"]))
    contract_evidence = contract["evidence"]
    for key, expected in expected_external.items():
        contract_key = {
            "attempt004_failure_closure": "attempt004_failure_closure",
            "attempt004_failure_verifier": "attempt004_failure_verifier",
            "attempt004_curated_terminal_archive": (
                "attempt004_curated_terminal_archive"
            ),
        }[key]
        contract_record = contract_evidence[contract_key]
        assert contract_record["location_policy"] == expected["location_policy"]
        assert contract_record["name"] == expected["sibling_filename"]
        assert contract_record["bytes"] == expected["bytes"]
        assert contract_record["sha256"] == expected["sha256"]
    assert contract_evidence["gate_e_archive"] == gate_e
    terminal = receipt["terminal_predecessor"]
    assert terminal == {
        "campaign_id": "m4-v2-run-002",
        "attempt": 4,
        "status": (
            "closed-postclaim-postcompile-compiled-tree-audit-symbol-selector-"
            "failure-no-scientific-result"
        ),
        "campaign_consumed": True,
        "machine_global_claim_consumed": True,
        "claim_or_compiled_tree_reuse_allowed": False,
    }


def test_future_artifacts_and_commits_are_deferred_while_inactive() -> None:
    bindings = _receipt()["bindings"]
    expected = {
        "run003_activation_gate": (
            "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py"
        ),
        "run003_wrapper": (
            "experiments/006_cho105_sparse_wse/"
            "commands_m4_sparse_multicast_run003.sh"
        ),
        "run003_preactivation_qualification": (
            "provenance/qualifications/"
            "m4_sparse_multicast_run003_preactivation_v1.json"
        ),
    }
    for key, path in expected.items():
        record = bindings[key]
        assert set(record) == {"path", "bytes", "sha256"}
        assert record["path"] == path
        assert record["bytes"] is None
        assert record["sha256"] is None
        probe = subprocess.run(
            ["git", "cat-file", "-e", f"{SOURCE_COMMIT}:{path}"],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        assert probe.returncode != 0
    assert bindings["run003_governance_commit"] is None
    assert bindings["qualification_custody_commit"] is None
    assert bindings["activation_parent_commit"] is None


def test_proposed_run003_scope_is_fresh_fail_closed_and_not_ready() -> None:
    receipt = _receipt()
    scope = receipt["execution_scope"]
    assert scope == {
        "status": "proposal-only-not-authority",
        "campaign_id": "m4-v2-run-003",
        "campaigns_maximum": 1,
        "machine_global_claim": "/home/ubuntu/.waferqeq-m4-v2-run-003.claim",
        "machine_global_claim_required": True,
        "results_root": "results/m4-v2-run-003",
        "authorized_host": None,
        "fresh_namespace_required": True,
        "fresh_campaign_root_required": True,
        "fresh_authoritative_compile_and_compiled_tree_required": True,
        "attempt004_claim_or_compiled_tree_salvage_allowed": False,
        "attempt004_artifacts_promotable": False,
        "overwrite_allowed": False,
        "automatic_retry_authorized": False,
        "transport": {
            "manual_connection_processes_maximum": 1,
            "wrapper_invocations_maximum": 1,
            "automatic_retry_authorized": False,
            "within_attempt_retry_authorized": False,
            "preclaim_failure_consumes_transport_allowance": True,
            "subsequent_connection_requires_new_explicit_authorization": True,
        },
        "compile": {
            "arch": "wse3",
            "layout": (
                "experiments/006_cho105_sparse_wse/"
                "layout_m4_sparse_multicast_v2.csl"
            ),
            "cslc_invocations_exactly": 1,
            "compiled_tree_audit_invocations_exactly": 1,
            "calibration_compile_authorized": False,
            "automatic_retry_authorized": False,
        },
        "materialization": {
            "fresh_support_lifecycles_exactly": 2,
            "scientific_entrypoint_launches": 0,
            "timing_access": False,
        },
        "qualification": {
            "fresh_arm_processes_exactly": 2,
            "aggregate_processes_exactly": 1,
            "verification_processes_exactly": 1,
            "total_processes_exactly": 4,
            "arm_order": ["P", "S"],
            "timing_enabled": False,
            "timer_entrypoints_allowed": False,
            "must_pass_before_retained": True,
        },
        "retained": {
            "conditionally_authorized": False,
            "fresh_arm_processes_exactly": 4,
            "aggregate_processes_exactly": 1,
            "verification_processes_exactly": 1,
            "total_processes_exactly": 6,
            "arm_order": ["P", "S", "S", "P"],
            "timed_arm_launches_per_process": 1,
            "automatic_retry_authorized": False,
            "requires": [
                "compiled-tree-audit-passed",
                "timer-free-P-passed",
                "timer-free-S-passed",
                "qualification-aggregate-verified",
                "pre-run-manifest-frozen-and-verified",
            ],
        },
        "dataset": {
            "manifest_sha256": (
                "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"
            ),
            "arrays_sha256": (
                "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"
            ),
            "source_evidence_sha256": (
                "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"
            ),
        },
        "physical_wse3_execution_authorized": False,
    }
    assert receipt["activation_requirements"] == {
        "all_bound_existing_bytes_must_rehash": True,
        "future_gate_wrapper_and_qualification_must_exist_and_be_byte_bound": True,
        "fresh_compiler_free_qualification_must_pass": True,
        "qualification_custody_commit_must_precede_activation": True,
        "separate_explicit_owner_activation_required": True,
        "inactive_receipt_identity_must_be_preserved_on_activation": True,
        "physical_wse3_must_remain_unauthorized": True,
    }
    assert receipt["nonclaims"] == {
        "attempt004_exact_elf_passes_corrected_audit": False,
        "compiler_executed_under_this_receipt": False,
        "network_authorized": False,
        "physical_wse3_executed_under_this_receipt": False,
        "run003_authorized": False,
        "run003_ready": False,
        "scientific_outcome_observed_under_this_receipt": False,
        "timing_observed_under_this_receipt": False,
    }
    assert all(value is False for value in receipt["nonclaims"].values())
