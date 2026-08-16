"""Adversarial checks for the outcome-free M4 amendment candidate."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from typing import Any

import pytest


REPO = Path(__file__).resolve().parents[1]
AMENDMENT = (
    REPO
    / "experiments"
    / "006_cho105_sparse_wse"
    / "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_1.md"
)
TEXT = AMENDMENT.read_text(encoding="utf-8")
MATCH = re.search(
    r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*\})\s*```\s*"
    r"<!-- CONTRACT:END -->",
    TEXT,
    flags=re.DOTALL,
)
assert MATCH is not None
CONTRACT: dict[str, Any] = json.loads(MATCH.group(1))

EXPECTED_SOURCE_BINDINGS = {
    "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_ABI.md": (
        "9821fdb04c29d8edd0db7c5cf2d54a41646ea0de8b43630450856ba291615b8b"
    ),
    "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast.sh": (
        "ffaf4667d0107a3653e542af7ac16ae254456b0ec86c5a9c4aa349daf9f8747d"
    ),
    "experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl": (
        "a825887cf87d51b223c9d55121822b899eeebfe4921d173c12e5e0996307e701"
    ),
    "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py": (
        "a5bc0f1c027c2bada987f1456240ce505854e8e0fe287edd43130811385f05a6"
    ),
    "experiments/006_cho105_sparse_wse/m4_device_contract.py": (
        "815f8872c1c3d26fe43e35ff665e4d861c30c8f03967e4439a87d3d5ff708d40"
    ),
    "experiments/006_cho105_sparse_wse/m4_sparse_schedule.py": (
        "7ac2b769b1ca13fe082581cf2585a7858035841071ad57bff4e9202def2c7a57"
    ),
    "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl": (
        "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012"
    ),
    "experiments/006_cho105_sparse_wse/run_m4_sparse_multicast.py": (
        "bd40980d4da2e767c9344878ef2b4b04bb96847b6325e11b389c3bd9d1b4878f"
    ),
    "experiments/016_generic_csl_backend/compiler_facts_v2.py": (
        "c8af884a1f98ea6948228a7b137f789ae8a1e14eb33e253400f9a5967c1fade0"
    ),
    "tests/test_experiment006_m4_compile_audit.py": (
        "9eedd5b536050d4f27f005f8e9095741e022b1a3916987b132ad10b4a5d986b5"
    ),
    "tests/test_experiment006_m4_csl_source.py": (
        "916c7f727562cf64e675b4c7f655b970c55213cfbf82a9050954115c884dd512"
    ),
    "tests/test_experiment006_m4_device_contract.py": (
        "a8a8526251979414238c2ae14b26b31f8ddef2f6297dd63b12622c71cb53aaca"
    ),
    "tests/test_experiment006_m4_runner.py": (
        "840ef5407595708840de69f2d28931437771d4eb90c6160c02569da1a70bc6b9"
    ),
    "tests/test_experiment006_m4_sparse_multicast.py": (
        "3ac6ab655415ecc8b4dbfd1a7cc1fa85ed544129409021817fcd54d75ac99448"
    ),
    "tests/test_experiment006_m4_wrapper.py": (
        "f237692e2e80edc9d6c6ca4640ea005e46d34383ab1c6e49e9e768f3bfcf2bb7"
    ),
    "tests/test_experiment016_compiler_facts_v2.py": (
        "bd2fa67178ad15b545e18fdab1854d72036f39149c153c4fe851ff9581aabb7c"
    ),
}
EXPECTED_FOCUSED_MODULES = [
    "tests/test_experiment016_compiler_facts_v2.py",
    "tests/test_experiment006_m4_sparse_multicast.py",
    "tests/test_experiment006_m4_device_contract.py",
    "tests/test_experiment006_m4_csl_source.py",
    "tests/test_experiment006_m4_runner.py",
    "tests/test_experiment006_m4_wrapper.py",
    "tests/test_experiment006_m4_compile_audit.py",
]
EXPECTED_DATASET_PAYLOADS = {
    "arrays.npz": "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83",
    "manifest.json": (
        "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"
    ),
    "source-evidence.npz": (
        "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"
    ),
}
EXPECTED_NONCLAIMS = {
    "compiler_resource_report_observed": False,
    "compiler_stdout_route_table_contract_calibrated": False,
    "dsr_semantics_authenticated": False,
    "fabric_simulator_execution_observed": False,
    "loaded_image_task_binding_authenticated": False,
    "physical_wse3_execution_observed": False,
    "reduce_color_8_route_semantics_authenticated": False,
    "reduce_or_memcpy_route_semantics_authenticated": False,
    "runtime_used_local_memory_measured": False,
}
EXPECTED_AUTHENTICATED_FACTS = {
    "elf_machine_wse3": True,
    "exchange_neighbor_color_routes_0_through_7_exact": True,
    "exchange_queue_words_exact": True,
    "fabric_dimensions_22x9": True,
    "fabric_offset_4x1": True,
    "minimum_static_address_space_headroom_30_percent": True,
    "pre_compile_source_input_manifest_bound": True,
    "program_elf_set_15x7": True,
    "required_dsr_symbols_1_2_3_present": True,
    "rpc_export_ledger_exact": True,
    "task_slots_14_through_20_exact": True,
    "ut_2_unblocked": True,
}
EXPECTED_FUNCTION_EXPORTS = {
    "enable_timer": {"inputs": [], "return_type": "void"},
    "exchange_spmv_packed_exact": {"inputs": [], "return_type": "void"},
    "exchange_spmv_packed_sparse": {"inputs": [], "return_type": "void"},
    "reference_timestamps": {"inputs": [], "return_type": "void"},
    "reset_and_validate": {
        "inputs": [{"name": "selected_arm", "type": "i16"}],
        "return_type": "void",
    },
    "sync": {"inputs": [], "return_type": "void"},
}
EXPECTED_VARIABLE_EXPORTS = {
    "ap_local": "[*]f32",
    "columns": "[*]u32",
    "diag": "[*]f32",
    "exchange_time_words": "[*]u16",
    "exchange_vector": "[*]f32",
    "local_pair": "[*]f32",
    "path_audit": "[*]u32",
    "precheck_status": "[*]u32",
    "row_length": "[*]u32",
    "schedule_tag": "[*]u32",
    "sparse_recv_from_north_masks": "[*]u32",
    "sparse_recv_from_south_masks": "[*]u32",
    "sparse_send_north_masks": "[*]u32",
    "sparse_send_south_masks": "[*]u32",
    "sparse_x_max_row": "[*]u32",
    "sparse_x_min_row": "[*]u32",
    "status": "[*]u32",
    "time_ref": "[*]u16",
    "time_words": "[*]u16",
    "values": "[*]f32",
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _validate_contract(contract: dict[str, Any]) -> None:
    _require(
        contract.get("schema")
        == "waferqeq-m4-preregistration-amendment-1-candidate-v1",
        "schema differs",
    )
    _require(
        contract.get("authority")
        == {
            "compile_authorized": False,
            "evidence": False,
            "execution_authorized": False,
            "frozen": False,
            "observations_recorded": False,
            "owner_review_pending": True,
            "production": False,
            "readiness_claimed": False,
        },
        "candidate authority differs",
    )
    _require(
        contract.get("base_preregistration")
        == {
            "path": (
                "experiments/006_cho105_sparse_wse/"
                "M4_SPARSE_MULTICAST_PREREGISTRATION.md"
            ),
            "sha256": (
                "13a2347c174006b331d712d7b2d32607d8fed481a2fc52d6a408af10dc795001"
            ),
        },
        "base preregistration binding differs",
    )
    _require(
        contract.get("source_byte_bindings") == EXPECTED_SOURCE_BINDINGS,
        "source-byte ledger differs",
    )

    external = contract["external_byte_bindings"]
    dataset = external["dataset"]
    _require(
        dataset
        == {
            "default_directory": "data/generated/lammps-reaxff-cho105-exact-v1",
            "directory_override_allowed": False,
            "payloads": EXPECTED_DATASET_PAYLOADS,
            "preflight_rehash_real_payloads": True,
            "public_source_policy": "excluded-from-public-source",
            "symlinks_allowed": False,
        },
        "restricted dataset contract differs",
    )
    _require(
        external["sdk_image"]
        == {
            "path": (
                "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
                "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
            ),
            "preflight_rehash_real_payload": True,
            "sha256": (
                "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
            ),
            "symlink_allowed": False,
        },
        "SDK contract differs",
    )

    gates = contract["pre_execution_gates"]
    _require(
        gates["linux_bash_syntax"]
        == {
            "argv": [
                "bash",
                "-n",
                ("experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast.sh"),
            ],
            "before_wrapper_execution": True,
            "exit_code_required": 0,
            "linux_required": True,
        },
        "Linux bash syntax gate differs",
    )
    focused = gates["focused_pytest"]
    _require(
        focused["modules_in_exact_order"] == EXPECTED_FOCUSED_MODULES,
        "focused module set/order differs",
    )
    _require(
        focused["junit_acceptance"]
        == {
            "errors": 0,
            "failures": 0,
            "nonempty_testcase_set": True,
            "skipped": 0,
        },
        "JUnit no-skip all-pass gate differs",
    )
    _require(
        focused["pytest_prefix"]
        == [
            "<bound-CS_PYTHON>",
            "-B",
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        "pytest prefix differs",
    )

    _require(
        focused["junit_path"] == "records/focused-tests.junit.xml",
        "JUnit receipt path differs",
    )
    _require(
        focused["verification_command"]
        == [
            "<bound-CS_PYTHON>",
            "-B",
            "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py",
            "--verify-junit",
            "<fresh-campaign-root>/records/focused-tests.junit.xml",
        ],
        "JUnit verification command differs",
    )

    compiler = contract["compiler_contract"]
    _require(
        compiler["authoritative_argv_template"]
        == [
            "<resolved-CSLC>",
            "./experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl",
            "--arch=wse3",
            "--fabric-dims=22,9",
            "--fabric-offsets=4,1",
            "--params=width:15,height:7,N:105,MAX_DEGREE:66,REDUCE_COLOR_ID:8",
            "--memcpy",
            "--channels=1",
            "--width-west-buf=0",
            "--width-east-buf=0",
            "-o",
            "<fresh-campaign-root>/compiled-v2",
            "--out-routes",
        ],
        "compile argv differs",
    )
    _require(
        compiler["out_json_exact"]
        == {
            "colors": {},
            "params": {
                "MAX_DEGREE": "66",
                "N": "105",
                "REDUCE_COLOR_ID": "8",
                "height": "7",
                "width": "15",
            },
        },
        "out.json contract differs",
    )
    _require(
        compiler["calibration_compile"]
        == {
            "allowed_purpose": "compiler-schema inspection only",
            "artifact_reuse_or_copy_allowed": False,
            "governed_campaign_root_allowed": False,
            "materialization_allowed": False,
            "nonpromotable": True,
            "retained_timing_allowed": False,
            "runtime_execution_allowed": False,
            "separate_fresh_root_required": True,
        },
        "calibration compile policy differs",
    )
    _require(
        compiler["source_manifest_contract"]
        == {
            "audit_receipt_fields": ["path", "sha256", "size_bytes", "entry_count"],
            "bound_in_pre_run_manifest": True,
            "contents": [
                "exact pre_run_sources array",
                "all experiments/006_cho105_sparse_wse/third_party files",
                "all src/waferqeq files",
                "all tests files",
                "dataset manifest.json, arrays.npz, and source-evidence.npz",
                "SDK image, CS_PYTHON, CSLC, and SDK_DEBUG_SHELL",
            ],
            "created_before_focused_tests_and_compile": True,
            "format": {
                "duplicate_paths_allowed": False,
                "lf_terminated_strict_utf8": True,
                "max_bytes": 4194304,
                "nonempty": True,
                "safe_paths_only": True,
                "sha256sum_lines_only": True,
                "symlink_manifest_allowed": False,
            },
            "passed_to_compile_audit": True,
            "path": "<fresh-campaign-root>/logs/PRE_COMPILE_SOURCE_INPUTS.sha256",
            "regenerated_byte_equal_at": [
                "initial",
                "before-compile",
                "after-compile-audit",
                "before-qualification",
                "after-qualification",
                "before-pre-run-freeze",
            ],
            "sha256_check_strict_at_every_gate": True,
        },
        "pre-compile source-manifest contract differs",
    )
    audit = compiler["compile_only_audit"]
    _require(audit["before_any_materialization"] is True, "audit ordering differs")
    _require(audit["execution_surface_allowed"] is False, "audit can execute")
    _require(
        audit["independent_from_wrapper_and_runner"] is True,
        "audit is not independent",
    )
    _require(
        audit["receipt_path"] == "records/m4-compiled-v2-audit.json",
        "audit receipt path differs",
    )
    _require(
        audit["authenticated_facts_required"] == EXPECTED_AUTHENTICATED_FACTS,
        "authenticated fact ledger differs",
    )
    _require(
        audit["explicit_nonclaims_required"] == EXPECTED_NONCLAIMS,
        "compiler nonclaims differ",
    )
    _require(
        audit["complete_tree"]
        == {
            "all_regular_files_hashed": True,
            "audit_must_not_change_tree": True,
            "generated_support_files_allowed_before_audit": False,
            "manifest_line_format": "<sha256>  ./<relative-posix-path>\\n",
            "manifest_sha256_required": True,
            "symlinks_allowed": False,
        },
        "compiled-tree gate differs",
    )

    elf = compiler["elf_contract"]
    for key, expected in {
        "blocked_ut_2": False,
        "expected_count": 105,
        "expected_ranks": "0..104 exactly",
        "fabric_dimensions": [22, 9],
        "fabric_offsets": [4, 1],
        "local_memory_limit_bytes": 49152,
        "machine": "WSE3",
        "minimum_headroom_ppm": 300000,
        "unexpected_root_program_elf_allowed": False,
    }.items():
        _require(elf[key] == expected, f"ELF {key} differs")
    _require(elf["dsr_lowmeminit_symbol_ids_required"] == [1, 2, 3], "DSR IDs differ")
    _require(
        elf["task_table"]["tasks"]
        == {
            "trampoline.exchange_recv_task": 15,
            "trampoline.exchange_send_task": 14,
            "reduce_mod.f_lock": 20,
            "reduce_mod.f_send_ctrl": 17,
            "reduce_mod.f_send_data": 18,
            "reduce_mod.f_state_entry": 19,
            "trampoline.exchange_stage_task": 16,
        },
        "task slots differ",
    )
    _require(
        elf["route_roles_exact"]
        == [
            "recv_west",
            "send_east",
            "recv_east",
            "send_west",
            "recv_south",
            "send_north",
            "recv_north",
            "send_south",
        ],
        "route roles differ",
    )
    rpc = compiler["rpc_contract"]
    _require(
        rpc["function_exports"] == EXPECTED_FUNCTION_EXPORTS,
        "RPC function ledger differs",
    )
    _require(
        rpc["variable_exports"] == EXPECTED_VARIABLE_EXPORTS,
        "RPC variable ledger differs",
    )
    _require(
        compiler["schema_mismatch_policy"]
        == {
            "affected_attempt_may_continue": False,
            "fresh_authoritative_compile_required_after_freeze": True,
            "new_owner_frozen_pre_outcome_amendment_required": True,
            "posthoc_validator_weakening_allowed": False,
        },
        "schema mismatch policy differs",
    )

    procedure = contract["procedural_contract"]
    campaign = procedure["campaign"]
    _require(
        campaign
        == {
            "audit_receipt_bound_in_pre_run_manifest": True,
            "audit_receipt_path": "records/m4-compiled-v2-audit.json",
            "pre_compile_source_manifest_bound_in_audit_receipt": True,
            "pre_compile_source_manifest_bound_in_pre_run_manifest": True,
            "compiled_tree_root_hash_bound_in_pre_run_manifest": True,
            "fresh_initially_empty_campaign_root": True,
            "fresh_initially_empty_retained_roots": True,
            "pre_run_manifest_frozen_after_qualification_before_retained_timing": True,
            "preregistration_and_frozen_amendment_bound_in_pre_run_manifest": True,
            "reuse_or_overwrite_allowed": False,
        },
        "campaign gate differs",
    )
    _require(
        procedure["runtime_cleanup"]
        == {
            "stop_attempted_exactly_once_if_runtime_constructed": True,
            "stop_in_finally": True,
            "stop_on_load_run_memcpy_launch_or_validation_failure": True,
            "stop_on_success": True,
        },
        "SdkRuntime cleanup differs",
    )

    scientific = contract["scientific_contract"]
    _require(scientific["fixed_process_order"] == ["P", "S", "S", "P"], "order")
    _require(
        scientific["control_denominator"]
        == {
            "historical_m3_substitution_allowed": False,
            "same_compiled_image_required": True,
            "value": "P",
        },
        "control denominator differs",
    )
    _require(
        scientific["primary"]
        == {
            "difference": "D_r = C_S,r - C_P,r",
            "directional_support": ("median_r(D_r) < 0 and every retained D_r < 0"),
            "endpoint": "corrected exchange-only cycles",
            "statistic": "median_r(D_r)",
        },
        "primary hypothesis differs",
    )
    _require(
        scientific["arms"] == {"P": "packed_exact", "S": "packed_sparse"},
        "arm definitions differ",
    )
    _require(
        scientific["progression"]
        == {
            "correctness_mandatory": True,
            "full_pcg_requires_all_exchange_differences_negative": True,
            "full_pcg_requires_median_total_s_no_greater_than_p": True,
            "strong_cho105_exchange_reduction_percent_at_least": 5.0,
        },
        "progression hypothesis differs",
    )
    _require(
        scientific["secondary"]
        == {
            "packed_dsr_operations": {
                "P": 2100,
                "S": 2017,
                "conditional_on_one_2k_move_per_nonempty_vertical_mask": True,
                "reduction_percent": 3.9524,
            },
            "payload_word_hops": {
                "P": 21840,
                "S": 12576,
                "classification": (
                    "source-derived topology fact; not a measured endpoint"
                ),
                "reduction_percent": 42.4176,
            },
            "per_stage_timestamps": "descriptive only",
            "total_exchange_plus_spmv": "same signed paired difference S minus P",
        },
        "secondary hypotheses differ",
    )


def test_candidate_status_and_outcome_free_language() -> None:
    _validate_contract(CONTRACT)
    normalized = " ".join(TEXT.split())
    assert "**Status: owner-review-pending; not frozen; not evidence**" in TEXT
    assert "shared parser test plus six M4 modules" in normalized
    for statement in (
        "records no M4 compiler observation",
        "simulator observation",
        "timing, scientific outcome",
        "authorizes no compile",
        "production-readiness finding",
        "not claims that a campaign is ready",
    ):
        assert statement in normalized
    for forbidden_claim in (
        "M4 result:",
        "M4 timing was",
        "M4 was executed",
        "production-ready",
        "ready for retained timing",
    ):
        assert forbidden_claim.lower() not in normalized.lower()


def test_historical_bindings_are_exactly_superseded_by_amendment_2() -> None:
    assert CONTRACT["source_byte_bindings"] == EXPECTED_SOURCE_BINDINGS
    amendment_2_path = (
        REPO
        / "experiments/006_cho105_sparse_wse/"
        "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md"
    )
    amendment_2_text = amendment_2_path.read_text(encoding="utf-8")
    amendment_2_match = re.search(
        r"<!-- CONTRACT:BEGIN -->\s*```json\s*(\{.*\})\s*```\s*"
        r"<!-- CONTRACT:END -->",
        amendment_2_text,
        flags=re.DOTALL,
    )
    assert amendment_2_match is not None
    amendment_2_bindings = json.loads(amendment_2_match.group(1))["source_bindings"]
    changed: set[str] = set()
    for relative, historical in EXPECTED_SOURCE_BINDINGS.items():
        path = REPO / relative
        assert path.is_file() and not path.is_symlink()
        current = _sha256(path)
        if current != historical:
            assert amendment_2_bindings[relative] == current
            changed.add(relative)
    assert changed == {
        "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_ABI.md",
        "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast.sh",
        "experiments/006_cho105_sparse_wse/m4_sparse_schedule.py",
        "tests/test_experiment006_m4_wrapper.py",
        "tests/test_experiment016_compiler_facts_v2.py",
    }
    base = CONTRACT["base_preregistration"]
    base_path = REPO / base["path"]
    assert base_path.is_file() and not base_path.is_symlink()
    assert _sha256(base_path) == base["sha256"]


def test_restricted_payload_hashes_are_exact_when_locally_present() -> None:
    external = CONTRACT["external_byte_bindings"]
    dataset = external["dataset"]
    root = REPO / dataset["default_directory"]
    if root.exists():
        assert root.is_dir() and not root.is_symlink()
        for name, expected in EXPECTED_DATASET_PAYLOADS.items():
            path = root / name
            assert path.is_file() and not path.is_symlink()
            assert _sha256(path) == expected
    else:
        assert dataset["public_source_policy"] == "excluded-from-public-source"
        assert dataset["preflight_rehash_real_payloads"] is True

    sdk = external["sdk_image"]
    sdk_path = Path(sdk["path"])
    if sdk_path.exists():
        assert sdk_path.is_file() and not sdk_path.is_symlink()
        assert _sha256(sdk_path) == sdk["sha256"]
    else:
        assert sdk["preflight_rehash_real_payload"] is True


def _replace_path(
    contract: dict[str, Any],
    path: tuple[str, ...],
    replacement: Any,
) -> None:
    cursor: dict[str, Any] = contract
    for key in path[:-1]:
        cursor = cursor[key]
    cursor[path[-1]] = replacement


@pytest.mark.parametrize(
    ("path", "replacement"),
    [
        pytest.param(("authority", "frozen"), True, id="frozen"),
        pytest.param(
            ("authority", "execution_authorized"),
            True,
            id="execution-authorized",
        ),
        pytest.param(
            (
                "source_byte_bindings",
                "experiments/006_cho105_sparse_wse/run_m4_sparse_multicast.py",
            ),
            "0" * 64,
            id="source-hash",
        ),
        pytest.param(
            (
                "external_byte_bindings",
                "dataset",
                "payloads",
                "manifest.json",
            ),
            "0" * 64,
            id="dataset-hash",
        ),
        pytest.param(
            (
                "pre_execution_gates",
                "focused_pytest",
                "modules_in_exact_order",
            ),
            EXPECTED_FOCUSED_MODULES[:-1],
            id="missing-parser-or-m4-module",
        ),
        pytest.param(
            (
                "pre_execution_gates",
                "focused_pytest",
                "junit_acceptance",
                "skipped",
            ),
            1,
            id="skip-allowed",
        ),
        pytest.param(
            ("scientific_contract", "fixed_process_order"),
            ["P", "P", "S", "S"],
            id="order",
        ),
        pytest.param(
            ("scientific_contract", "control_denominator", "value"),
            "M3",
            id="denominator",
        ),
        pytest.param(
            ("compiler_contract", "authoritative_argv_template"),
            ["<resolved-CSLC>", "--arch=wse2"],
            id="compile-argv",
        ),
        pytest.param(
            (
                "compiler_contract",
                "rpc_contract",
                "function_exports",
                "reset_and_validate",
                "inputs",
            ),
            [],
            id="rpc-input",
        ),
        pytest.param(
            (
                "compiler_contract",
                "compile_only_audit",
                "explicit_nonclaims_required",
                "fabric_simulator_execution_observed",
            ),
            True,
            id="compile-runtime-claim",
        ),
        pytest.param(
            (
                "compiler_contract",
                "source_manifest_contract",
                "sha256_check_strict_at_every_gate",
            ),
            False,
            id="source-manifest-not-strictly-checked",
        ),
        pytest.param(
            (
                "procedural_contract",
                "campaign",
                "audit_receipt_bound_in_pre_run_manifest",
            ),
            False,
            id="receipt-unbound",
        ),
        pytest.param(
            ("procedural_contract", "runtime_cleanup", "stop_in_finally"),
            False,
            id="runtime-cleanup",
        ),
        pytest.param(
            ("compiler_contract", "calibration_compile", "nonpromotable"),
            False,
            id="calibration-promoted",
        ),
        pytest.param(
            (
                "compiler_contract",
                "schema_mismatch_policy",
                "affected_attempt_may_continue",
            ),
            True,
            id="schema-mismatch-continues",
        ),
        pytest.param(
            (
                "external_byte_bindings",
                "dataset",
                "public_source_policy",
            ),
            "included",
            id="restricted-data-published",
        ),
    ],
)
def test_adversarial_contract_mutations_fail_closed(
    path: tuple[str, ...],
    replacement: Any,
) -> None:
    mutated = deepcopy(CONTRACT)
    _replace_path(mutated, path, replacement)
    with pytest.raises(ValueError):
        _validate_contract(mutated)
