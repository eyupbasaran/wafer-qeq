from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATOR_PATH = ROOT / "tools/generate_exp016_d0r4_target_compile_plan_v1.py"
PLAN_PATH = ROOT / "provenance/d0r4/exp016-d0r4-target-compile-plan-v1.json"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r4_target_compile_plan_v1",
    GENERATOR_PATH,
)
assert SPEC is not None and SPEC.loader is not None
PLAN_SOURCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PLAN_SOURCE)

EXPECTED_PLAN_SHA256 = (
    "b1dd8e5e0164b6e4da240097227ad22e111f9a96923c795c8e419ad017eaa9ec"
)
EXPECTED_PLAN_SIZE_BYTES = 23577
EXPECTED_COMPILE_ARGV = [
    "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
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
]


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _walk_strings(value: object) -> list[str]:
    if isinstance(value, dict):
        result: list[str] = []
        for key, child in value.items():
            result.append(str(key))
            result.extend(_walk_strings(child))
        return result
    if isinstance(value, list):
        result = []
        for child in value:
            result.extend(_walk_strings(child))
        return result
    return [value] if isinstance(value, str) else []


def test_plan_regenerates_as_exact_canonical_ascii_lf() -> None:
    first = PLAN_SOURCE.canonical_plan_bytes()
    second = PLAN_SOURCE.canonical_plan_bytes()
    retained = PLAN_PATH.read_bytes()
    assert first == second == retained
    assert len(first) == EXPECTED_PLAN_SIZE_BYTES
    assert sha256(first) == EXPECTED_PLAN_SHA256
    assert PLAN_SOURCE.canonical_plan_sha256() == EXPECTED_PLAN_SHA256
    assert first.endswith(b"\n")
    assert first.count(b"\n") == 1
    assert b"\r" not in first
    assert not first.startswith(b"\xef\xbb\xbf")
    first.decode("ascii")
    parsed = json.loads(first)
    assert first == PLAN_SOURCE.canonical_json_bytes(parsed) + b"\n"
    assert parsed == PLAN_SOURCE.build_plan_v1()


def test_namespace_claim_and_paths_are_literal_posix() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    assert plan["schema"] == "waferqeq.exp016.d0r4-target-compile-plan.v1"
    assert plan["campaign_root"] == (
        "/home/ubuntu/wafer-qeq-evidence/"
        "exp016-d0r4-target-compile-v1/run-001"
    )
    assert plan["claim_policy"] == {
        "attempt_claim_name": "attempt.claim",
        "attempt_claim_text": (
            "waferqeq-exp016-d0r4-target-compile-v1-attempt run-001\n"
        ),
        "fresh_o_excl_required": True,
        "outcome_selection_permitted": False,
        "plan_load_before_claim_required": True,
        "rerun_permitted": False,
        "run_root_creation_consumes_attempt": True,
    }
    assert plan["git_custody"]["sole_annotated_tag"] == (
        "private-d0r4-exp016-target-source-v1"
    )
    for text in _walk_strings(plan):
        assert chr(92) not in text


def test_exact_repaired_target_argv_and_package_are_bound() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    assert plan["compile_argv"] == EXPECTED_COMPILE_ARGV
    assert plan["compile_command"] == " ".join(EXPECTED_COMPILE_ARGV)
    assert plan["compiler_invocations"] == 1
    assert plan["source_materializations"] == 1
    assert plan["source_files"] == {
        "layout.csl": {
            "sha256": (
                "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32"
            ),
            "size_bytes": 3095,
        },
        "pe.csl": {
            "sha256": (
                "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662"
            ),
            "size_bytes": 30647,
        },
    }
    package = plan["target_package"]
    assert package["file_count"] == 27
    assert package["total_bytes"] == 105607
    assert package["launch_enabled"] is False
    assert package["freeze_sha256"] == (
        "c28f1b6b7643cc773c9c0ce1801a558339e7a91d4706d49dcdb8d8860adfde3d"
    )
    assert package["freeze_size_bytes"] == 1441
    assert package["manifest_sha256"] == (
        "e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050"
    )
    assert package["canonical_tree_sha256"] == (
        "f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d"
    )


def test_d0r3_custody_predecessor_is_exact_and_non_authorizing() -> None:
    predecessor = PLAN_SOURCE.build_plan_v1()["d0r3_predecessor"]
    assert predecessor == PLAN_SOURCE.D0R3_PREDECESSOR
    assert predecessor["compatibility_established"] is True
    assert predecessor["advances_to_target_compile"] is False
    assert predecessor["nonadvancing"] is True
    assert predecessor["qualifying"] is True
    assert predecessor["evidence_commit"] == (
        "632cdd60a89e8d812e2339b59829ee96f0ca001e"
    )
    assert predecessor["evidence_tree"] == (
        "b753b182f016718304c22ea1749752dece1b3d8e"
    )
    assert predecessor["evidence_tag_object"] == (
        "df6f37be99040540f4aea8df01b550399e41cd44"
    )
    assert predecessor["closure_sha256"] == (
        "c40a392de53c3abc3da343d4264914d7e52a9224fddd22f1397d1dd0bed6cd40"
    )
    assert predecessor["sealed_archive_sha256"] == (
        "e4514c3a8866f4f61b5a5feb4a2acc3adbb644ea8cc23fbb92d5b705c5cd1fc1"
    )
    assert predecessor["source_bundle_sha256"] == (
        "4118772e1fb2205233d2c208db2f4c438ba0de8b533c292347aa7f00e6b474e4"
    )


def test_target_repair_lineage_is_exact() -> None:
    repair = PLAN_SOURCE.build_plan_v1()["target_repair"]
    assert repair == {
        "candidate_generator_sha256": (
            "2fe2c862c0a364989ae4425d1897d5255a5169554c89b72d988f6e35cf886680"
        ),
        "consumed_d0_v3_failure_record_sha256": (
            "dd681d1c396d44bce653aded5f66b572353ca41142ad658342f49afae21bbbb4"
        ),
        "identifier_repair_certificate_sha256": (
            "78e951bbefeaa0962253e3070123d0aac49fd393d0274f63bf2c6e7c6ae60ef0"
        ),
        "semantic_or_algorithm_change_intended": False,
        "source_closure_sha256": (
            "712d7599d9ef8ef75977399e816ce40026df2b4ff1cd2fee78c0cad11bee22c0"
        ),
    }


def test_result_union_is_closed_and_only_final_closure_advances_to_f0() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    outcomes = plan["outcome_policy"]
    assert set(outcomes) == {
        "compiler_rejection",
        "infrastructure_failure",
        "success",
    }
    assert outcomes["success"] == {
        "advances_to_f0": False,
        "compiler_observation_recorded": True,
        "compiler_exit_status": 0,
        "eligible_for_f0_closure": True,
        "nonempty_stable_output_required": True,
        "output_custody_recorded": True,
        "status": "exact-waferqeq-target-compile-recorded",
        "target_compile_established": False,
    }
    assert outcomes["compiler_rejection"] == {
        "advances_to_f0": False,
        "compiler_observation_recorded": False,
        "compiler_exit_status": "positive-integer",
        "eligible_for_f0_closure": False,
        "nonadvancing": True,
        "output_custody_recorded": False,
        "status": "verified-retained-target-compile-failure",
        "target_compile_established": False,
    }
    assert outcomes["infrastructure_failure"]["advances_to_f0"] is False
    assert outcomes["infrastructure_failure"]["target_compile_established"] is False
    assert plan["closure_policy"]["positive_advances_to_f0"] is True
    assert plan["closure_policy"]["failure_nonadvancing"] is True
    assert plan["closure_policy"][
        "successful_receipt_required_for_positive_closure"
    ] is True
    assert "successful_receipt_required" not in plan["closure_policy"]


def test_core_seal_is_exact_noncyclic_and_required_for_every_closure() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    seal = plan["closure_policy"]["core_seal"]
    assert seal == PLAN_SOURCE.CORE_SEAL_POLICY
    assert seal["archive_format"] == "ustar"
    assert seal["authenticated_input_cross_binding_required"] is True
    assert seal["canonical_profile"] == "waferqeq.canonical-ustar.v1"
    assert seal["archive_name"].endswith(".tar")
    assert not seal["archive_name"].endswith(".tar.gz")
    assert seal["automatic_retry_permitted"] is False
    assert seal["campaign_resident_input_roles"] == [
        "attempt_claim",
        "receipt",
        "receipt_sidecar",
    ]
    assert seal["close_mutates_campaign_or_seal"] is False
    assert seal["closure_mode"] == "close"
    assert seal["closure_record_in_core_seal"] is False
    assert seal["complete_pre_post_inventory_required"] is True
    assert seal["directory_fingerprint_continuity_required"] is True
    assert seal["failed_staging_retained"] is True
    assert seal["final_root_collision_fails_closed"] is True
    assert seal["required_for_all_terminal_closures"] is True
    assert seal["required_closure_inputs_digest"] == "canonical-json-sha256"
    assert seal["verification_input_residency"] == (
        "campaign-or-external-direct-regular"
    )
    assert seal["complete_campaign_prefix"] == "campaign/"
    assert seal["closure_input_members"] == [
        "closure-inputs/attempt.claim",
        "closure-inputs/exp016-d0r4-target-compile-receipt.json",
        "closure-inputs/exp016-d0r4-target-compile-receipt.sha256",
        "closure-inputs/exp016-d0r4-target-compile-verification-offline.json",
        "closure-inputs/exp016-d0r4-target-compile-verification-same-host.json",
    ]
    assert seal["seal_root"].startswith(
        "/home/ubuntu/wafer-qeq-evidence-archives/"
    )
    assert seal["seal_root_initially_absent"] is True
    assert seal["publication_mode"] == (
        "sibling-staging-directory-atomic-rename-no-replace"
    )
    assert seal["staging_root"] == seal["seal_root"] + ".staging"
    assert seal["staging_root_initially_absent"] is True
    assert not seal["seal_root"].startswith(plan["campaign_root"] + "/")
    assert seal["manifest_schema_path"] == (
        "provenance/d0r4/"
        "exp016-d0r4-core-evidence-seal-manifest-schema-v1.json"
    )
    assert seal["tar_types"] == ["directory", "file"]
    assert seal["max_members"] == 500_000
    assert seal["max_total_regular_bytes"] == 4_433_395_712
    assert seal["max_archive_bytes"] == 4_944_896_736
    assert seal["max_manifest_bytes"] == 257_048_576
    assert seal["tar_types_forbidden"] == [
        "block-device",
        "character-device",
        "fifo",
        "hardlink",
        "sparse",
        "symlink",
    ]


def test_authority_boundary_forbids_every_scientific_or_execution_claim() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    authority = plan["authority"]
    assert authority["compiler_observation"] is True
    assert all(
        authority[name] is False
        for name in (
            "chemistry_claim",
            "compile_promotion",
            "cycle_claim",
            "execution",
            "independent_scientific_result",
            "materialization",
            "performance_claim",
            "production_claim",
            "runtime_launch",
            "simulator_launch",
            "timing_analysis",
            "trusted_compile",
            "wse_launch",
        )
    )
    assert plan["launch_counts"] == {"runtime": 0, "simulator": 0, "wse": 0}
    assert plan["interpretation"]["success_authorizes_f0"] is False
    assert plan["interpretation"]["success_eligible_for_f0_closure"] is True
    assert plan["interpretation"]["success_authorizes_runtime_or_execution"] is False
    assert plan["interpretation"]["success_authorizes_science_or_performance"] is False


def test_tag_and_repository_controls_bind_future_realized_identities() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    git = plan["git_custody"]
    assert git["detached_head_required"] is True
    assert git["worktree_clean_required"] is True
    assert git["tag_values_are_dynamically_reconstructed"] is True
    assert git["message_field_order"] == list(PLAN_SOURCE.TAG_FIELD_ORDER)
    assert git["message_narrative"] == (
        "WaferQEq Experiment016 D0R4 target compile source v1."
    )
    repository = plan["repository_controls"]
    assert repository["runner"]["path"] == "tools/run_exp016_d0r4_target_compile.py"
    assert repository["verifier"]["path"] == (
        "tools/verify_exp016_d0r4_target_compile_receipt.py"
    )
    assert repository["readiness"]["path"] == (
        "tools/exp016_d0r2_sdk_readiness.py"
    )
    assert repository["launcher"]["path"] == (
        "tools/launch_exp016_d0r4_target_run001_v1.py"
    )
    assert repository["seal_manifest_schema"]["path"] == (
        "provenance/d0r4/"
        "exp016-d0r4-core-evidence-seal-manifest-schema-v1.json"
    )
    assert git["message_field_order"][-1] == "seal-manifest-schema-sha256"
    transport = plan["launcher_custody"]["transport"]
    assert transport == PLAN_SOURCE.TRANSPORT_POLICY
    assert transport["environment_clear_required"] is True
    assert transport["dedicated_server_required"] is True
    assert transport["retry_permitted"] is False
    assert transport["configuration_path"] == "/dev/null"


def test_no_stale_d0r4_compatibility_namespace_survives_controls() -> None:
    forbidden = (
        "d0r4-compat",
        "d0r4_compat",
        "D0R4 generic",
        "advances_to_d0r4_target_compile",
        "D0R2_PREDECESSOR",
        "d0r2_predecessor",
    )
    for relative in (
        "tools/generate_exp016_d0r4_target_compile_plan_v1.py",
        "tools/run_exp016_d0r4_target_compile.py",
        "tools/verify_exp016_d0r4_target_compile_receipt.py",
    ):
        text = (ROOT / relative).read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in text, f"{relative} retains {token!r}"
