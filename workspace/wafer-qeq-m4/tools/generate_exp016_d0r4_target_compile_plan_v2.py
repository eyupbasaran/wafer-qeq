"""Construct the canonical prospective Experiment016 D0R4 plan-v2.

Importing this module has no filesystem, process, or network side effects.
The command-line interface either emits the expected bytes or checks an
existing file; it never writes a plan, creates a campaign, or launches a
toolchain process.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Final

PLAN_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/exp016-d0r4-target-compile-plan-v2.json"
)
REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
PLAN_PATH: Final = REPOSITORY_ROOT / PLAN_RELATIVE_PATH

RUN_NAME: Final = "run-001"
SOURCE_ROOT_TEXT: Final = "/home/ubuntu/wafer-qeq-d0r4-target-source-v2"
CAMPAIGN_ROOT_TEXT: Final = (
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001"
)
SHARED_LOCK_PATH_TEXT: Final = (
    "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
)
SDK_DIRECTORY_TEXT: Final = "/home/ubuntu/software/cerebras/sdk/cs_sdk"
IN_SIF_SDK_DEBUG_SHELL_PATH_TEXT: Final = "/cbcore/bin/sdk_debug_shell"
IN_SIF_PYTHON_EXECUTABLE_TEXT: Final = (
    "/cb/toolchains/buildroot/buildroot-all/main/"
    "202601080020-115-9c2a6e07/monolith/"
    "rootfs-x86_64/usr/bin/python3.11"
)
VERSION_PROBE_RELATIVE_PATH: Final = "tools/exp016_cslc_version_probe_v1"
LAUNCHER_RELATIVE_PATH: Final = "tools/launch_exp016_d0r4_target_run001_v2.py"
VERSION_PROBE_SHA256: Final = (
    "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"
)
HOST_GIT_PATH_TEXT: Final = "/usr/bin/git"
HOST_PYTHON_PATH_TEXT: Final = "/usr/bin/python3"
RUNNER_STARTUP_ENVIRONMENT: Final = {
    "HOME": "/home/ubuntu",
    "LANG": "C",
    "LC_ALL": "C",
    "LOGNAME": "ubuntu",
    "PATH": "/usr/bin:/bin",
    "TZ": "UTC",
    "USER": "ubuntu",
}
GIT_GLOBAL_OPTIONS: Final = (
    "-c",
    "core.fsmonitor=false",
    "-c",
    "core.preloadIndex=false",
    "-c",
    "core.untrackedCache=false",
    "-c",
    "core.hooksPath=/dev/null",
)
GIT_ENVIRONMENT: Final = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_NO_REPLACE_OBJECTS": "1",
    "GIT_OPTIONAL_LOCKS": "0",
    "GIT_PAGER": "cat",
    "GIT_TERMINAL_PROMPT": "0",
    "HOME": "/nonexistent",
    "LANG": "C",
    "LC_ALL": "C",
    "PAGER": "cat",
    "PATH": "/usr/bin:/bin",
    "TZ": "UTC",
}
TRANSPORT_SOCKET_PATH_TEXT: Final = (
    "/home/ubuntu/wafer-qeq-evidence/d0r4-target-run001-v2.tmux.sock"
)
TRANSPORT_SESSION_NAME: Final = "waferqeq-d0r4-target-run001-v2"
TRANSPORT_ENVIRONMENT: Final = {
    "HOME": "/home/ubuntu",
    "LANG": "C",
    "LC_ALL": "C",
    "LOGNAME": "ubuntu",
    "PATH": "/usr/bin:/bin",
    "SHELL": "/usr/bin/bash",
    "TZ": "UTC",
    "USER": "ubuntu",
}
TRANSPORT_SHELL_COMMAND: Final = (
    "exec /usr/bin/python3 -I -B "
    f"{SOURCE_ROOT_TEXT}/{LAUNCHER_RELATIVE_PATH}"
)
TRANSPORT_ARGV: Final = (
    "/usr/bin/env",
    "-i",
    *(f"{name}={TRANSPORT_ENVIRONMENT[name]}" for name in sorted(TRANSPORT_ENVIRONMENT)),
    "/usr/bin/tmux",
    "-S",
    TRANSPORT_SOCKET_PATH_TEXT,
    "-f",
    "/dev/null",
    "new-session",
    "-d",
    "-s",
    TRANSPORT_SESSION_NAME,
    TRANSPORT_SHELL_COMMAND,
)
TRANSPORT_POLICY: Final = {
    "argv": list(TRANSPORT_ARGV),
    "campaign_absent_before_launch": True,
    "completion_observed_before_verification": True,
    "configuration_path": "/dev/null",
    "dedicated_server_required": True,
    "environment": dict(TRANSPORT_ENVIRONMENT),
    "environment_clear_required": True,
    "retry_permitted": False,
    "server_socket_path": TRANSPORT_SOCKET_PATH_TEXT,
    "session_absent_before_launch": True,
    "session_name": TRANSPORT_SESSION_NAME,
    "socket_absent_before_launch": True,
}

PLAN_SCHEMA: Final = "waferqeq.exp016.d0r4-target-compile-plan.v2"
PLAN_VERSION: Final = 2
RECEIPT_SCHEMA: Final = (
    "waferqeq.exp016.d0r4-target-compile-receipt.v2"
)
RECEIPT_VERSION: Final = 2
VERIFICATION_SCHEMA: Final = (
    "waferqeq.exp016.d0r4-target-compile-verification.v2"
)
VERIFICATION_VERSION: Final = 2
READINESS_SCHEMA: Final = "waferqeq.exp016.d0r2-sdk-readiness.v1"
PRECLAIM_FAILURE_SCHEMA: Final = (
    "waferqeq.exp016.d0r4-preclaim-failure.v1"
)
PRECLAIM_ALLOWED_FAILURES: Final = (
    {"code": "attempt-already-consumed", "message": "campaign already contains an attempt claim", "status": "preclaim-attempt-rejected", "step": "attempt"},
    {"code": "attempt-arguments-invalid", "message": "preclaim arguments were rejected", "status": "preclaim-attempt-rejected", "step": "attempt"},
    {"code": "attempt-preclaim-residue", "message": "campaign absence could not be established", "status": "preclaim-attempt-rejected", "step": "attempt"},
    {"code": "endpoint-environment-present", "message": "forbidden endpoint environment is present", "status": "preclaim-environment-rejected", "step": "environment"},
    {"code": "evidence-root-mismatch", "message": "production evidence root differs", "status": "preclaim-attempt-rejected", "step": "attempt"},
    {"code": "exclusive-process-present", "message": "relevant process is present during preclaim custody", "status": "preclaim-exclusivity-rejected", "step": "exclusivity"},
    {"code": "host-python-control-mismatch", "message": "frozen host Python control differs", "status": "preclaim-platform-rejected", "step": "platform"},
    {"code": "host-python-invocation-mismatch", "message": "runner is not isolated under frozen host Python", "status": "preclaim-platform-rejected", "step": "platform"},
    {"code": "platform-unsupported", "message": "production platform is unsupported", "status": "preclaim-platform-rejected", "step": "platform"},
    {"code": "preclaim-static-custody-invalid", "message": "preclaim static custody was rejected", "status": "preclaim-static-custody-rejected", "step": "custody"},
    {"code": "runner-startup-environment-mismatch", "message": "runner startup environment differs", "status": "preclaim-environment-rejected", "step": "environment"},
    {"code": "sdk-readiness-failed", "message": "preclaim readiness evaluation failed", "status": "sdk-readiness-record-rejected", "step": "readiness"},
    {"code": "sdk-readiness-record-invalid", "message": "preclaim readiness authentication rejected", "status": "sdk-readiness-record-rejected", "step": "readiness"},
)
CLOSURE_SCHEMA: Final = (
    "waferqeq.experiment016.d0r4-target-compile-closure.v2"
)
CLOSURE_VERSION: Final = 2
SEAL_MANIFEST_SCHEMA_RELATIVE_PATH: Final = (
    "provenance/d0r4/"
    "exp016-d0r4-core-evidence-seal-manifest-schema-v2.json"
)
CORE_SEAL_POLICY: Final = {
    "archive_format": "ustar",
    "archive_name": (
        "exp016-d0r4-target-compile-v2-run-001-core-evidence-seal-v1.tar"
    ),
    "archive_path": (
        "/home/ubuntu/wafer-qeq-evidence-archives/"
        "exp016-d0r4-target-compile-v2-run-001-core-seal-v1/"
        "exp016-d0r4-target-compile-v2-run-001-core-evidence-seal-v1.tar"
    ),
    "authenticated_input_cross_binding_required": True,
    "automatic_retry_permitted": False,
    "campaign_resident_input_roles": [
        "attempt_claim",
        "receipt",
        "receipt_sidecar",
    ],
    "canonical_profile": "waferqeq.canonical-ustar.v1",
    "close_mutates_campaign_or_seal": False,
    "closure_mode": "close",
    "closure_record_in_core_seal": False,
    "closure_input_members": [
        "closure-inputs/attempt.claim",
        "closure-inputs/exp016-d0r4-target-compile-receipt.json",
        "closure-inputs/exp016-d0r4-target-compile-receipt.sha256",
        "closure-inputs/exp016-d0r4-target-compile-verification-offline.json",
        "closure-inputs/exp016-d0r4-target-compile-verification-same-host.json",
    ],
    "complete_pre_post_inventory_required": True,
    "complete_campaign_prefix": "campaign/",
    "directory_fingerprint_continuity_required": True,
    "failed_staging_retained": True,
    "final_root_collision_fails_closed": True,
    "manifest_name": (
        "exp016-d0r4-target-compile-v2-run-001-core-evidence-seal-v1.manifest.json"
    ),
    "manifest_path": (
        "/home/ubuntu/wafer-qeq-evidence-archives/"
        "exp016-d0r4-target-compile-v2-run-001-core-seal-v1/"
        "exp016-d0r4-target-compile-v2-run-001-core-evidence-seal-v1.manifest.json"
    ),
    "manifest_schema": (
        "waferqeq.experiment016.d0r4-core-evidence-seal-manifest.v2"
    ),
    "manifest_schema_path": SEAL_MANIFEST_SCHEMA_RELATIVE_PATH,
    "manifest_version": 2,
    "max_archive_bytes": 4_944_896_736,
    "max_manifest_bytes": 257_048_576,
    "max_members": 500_000,
    "max_total_regular_bytes": 4_433_395_712,
    "member_order": "ascii-bytewise-posix-path",
    "publication_mode": "sibling-staging-directory-atomic-rename-no-replace",
    "required_closure_inputs_digest": "canonical-json-sha256",
    "required_for_all_terminal_closures": True,
    "seal_mode": "seal-core",
    "seal_root": (
        "/home/ubuntu/wafer-qeq-evidence-archives/"
        "exp016-d0r4-target-compile-v2-run-001-core-seal-v1"
    ),
    "seal_root_initially_absent": True,
    "staging_root": (
        "/home/ubuntu/wafer-qeq-evidence-archives/"
        "exp016-d0r4-target-compile-v2-run-001-core-seal-v1.staging"
    ),
    "staging_root_initially_absent": True,
    "tar_directory_suffix_required": True,
    "tar_end_zero_blocks": 2,
    "tar_extensions_forbidden": ["gnu", "pax"],
    "tar_gid": 0,
    "tar_gname": "",
    "tar_mode_policy": "live-permission-bits",
    "tar_mtime": 0,
    "tar_record_padding_bytes": 0,
    "tar_types": ["directory", "file"],
    "tar_types_forbidden": [
        "block-device",
        "character-device",
        "fifo",
        "hardlink",
        "sparse",
        "symlink",
    ],
    "tar_uid": 0,
    "tar_uname": "",
    "verification_input_residency": "campaign-or-external-direct-regular",
}

TARGET_SOURCE_TAG: Final = "private-d0r4-exp016-target-source-v2"
TAG_NARRATIVE: Final = (
    "WaferQEq Experiment016 D0R4 target compile source v2."
)
TAG_FIELD_ORDER: Final = (
    "target-source-commit",
    "target-source-tree",
    "parent-evidence-commit",
    "parent-evidence-tree",
    "d0r3-evidence-tag-object",
    "d0r3-closure-sha256",
    "d0r3-sealed-archive-sha256",
    "d0r3-source-bundle-sha256",
    "d0r4-v1-source-commit",
    "d0r4-v1-source-tree",
    "d0r4-v1-source-tag-object",
    "d0r4-v1-source-bundle-sha256",
    "d0r4-v1-plan-sha256",
    "d0r4-v1-preclaim-diagnostic-sha256",
    "d0r4-v1-reconstructed-runner-record-sha256",
    "plan-sha256",
    "package-freeze-sha256",
    "package-manifest-sha256",
    "package-tree-sha256",
    "layout-sha256",
    "pe-sha256",
    "runner-sha256",
    "verifier-sha256",
    "launcher-sha256",
    "readiness-sha256",
    "closure-builder-sha256",
    "closure-schema-sha256",
    "version-probe-sha256",
    "seal-manifest-schema-sha256",
)

AUTHORITY: Final = {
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

READINESS_RECORD_AUTHORITY: Final = {
    "chemistry_claim": False,
    "compile_promotion": False,
    "compiler_observation": False,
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

D0R4_V1_PREDECESSOR: Final = {
    "attempt_consumed": False,
    "campaign_parent_present_postflight": False,
    "campaign_present_postflight": False,
    "claim_present_postflight": False,
    "diagnostic_path": (
        "provenance/d0r4/exp016-d0r4-v1-preclaim-diagnostic-v1.json"
    ),
    "diagnostic_sha256": (
        "2e3ce40882058273732240977d84b93f34ff7cf7c4c3e10b14ec0bb97341f479"
    ),
    "diagnostic_size_bytes": 5_230,
    "failure_class": (
        "non-consuming-preclaim-readiness-authority-contract-rejection"
    ),
    "fresh_v2_approval_required": True,
    "launch_accepted_at_utc": "2026-08-02T11:29:17.229424622Z",
    "launch_counts": {
        "child_process": 0,
        "compiler": 0,
        "runtime": 0,
        "simulator": 0,
        "version_probe": 0,
        "wse": 0,
    },
    "launch_counts_evidence_class": (
        "inferred-from-frozen-pre-create_attempt-control-flow"
    ),
    "original_tmux_pane_stderr_retained": False,
    "original_tmux_pane_stdout_retained": False,
    "plan_sha256": (
        "b1dd8e5e0164b6e4da240097227ad22e111f9a96923c795c8e419ad017eaa9ec"
    ),
    "producer_consumer_mismatch": {
        "consumer_expected": True,
        "field": "compiler_observation",
        "producer_emitted": False,
    },
    "qualified_readiness_record_sha256": (
        "a9f15c7c25ad72e285946d09e8b1c54796ebd73c923b4d519c1a89ce3e15a6b5"
    ),
    "reconstructed_runner_record_path": (
        "provenance/d0r4/"
        "exp016-d0r4-v1-preclaim-runner-record-reconstructed-v1.json"
    ),
    "reconstructed_runner_record_sha256": (
        "21bf118dc2ab6be414eef178764515eb5854a25c0309bcfe79de2744f94c804e"
    ),
    "reconstructed_runner_record_size_bytes": 2_726,
    "rerun_authorized": False,
    "source_bundle_sha256": (
        "d4525a4dbd3c9961236d884ef014cfb4f430b3308136e862ae51f31912b8dfe3"
    ),
    "source_bundle_size_bytes": 2_948_429,
    "source_commit": "97c23abc41634bedcbcaea1c17d8842ea04a4200",
    "source_tag": "private-d0r4-exp016-target-source-v1",
    "source_tag_object": "9e074d378144848719869cbbb82e72cf2662c52e",
    "source_tree": "00332b8312a7b14c11a0a2ebb30932a9c4585340",
    "target_compile_established": False,
    "v1_tag_must_not_move": True,
}

D0R3_PREDECESSOR: Final = {
    "advances_to_target_compile": False,
    "artifact_manifest_sha256": (
        "416ca607f1506c478d81a941645ffe887083334dbe2961a8a4b65410d6be875e"
    ),
    "closure_sha256": (
        "c40a392de53c3abc3da343d4264914d7e52a9224fddd22f1397d1dd0bed6cd40"
    ),
    "compatibility_established": True,
    "compiler_exit_status": 0,
    "custody_sha256": (
        "0a7c22f53da139c800611f627922b1eff5e67ccb298409760a291362022db228"
    ),
    "evidence_commit": "632cdd60a89e8d812e2339b59829ee96f0ca001e",
    "evidence_tag": "private-d0r3-exp016-compat-evidence-v1",
    "evidence_tag_object": "df6f37be99040540f4aea8df01b550399e41cd44",
    "evidence_tree": "b753b182f016718304c22ea1749752dece1b3d8e",
    "formal_status": "generic-toolchain-syntax-compatible",
    "launch_counts": {"runtime": 0, "simulator": 0, "wse": 0},
    "nonadvancing": True,
    "offline_verification_sha256": (
        "1354dccdf9f2c3283179cdf0bb2554f40d16d179c2b5737de9ef4722b851cdd4"
    ),
    "output_tree_sha256": (
        "c0429f6a932f426f7e7a82397c7ff2d8eaedf573b3c347c229a48db1ad013bdd"
    ),
    "qualifying": True,
    "receipt_sha256": (
        "3ff680ff0880dc681aea642bef2f9f41050973249baf281aea6da204bede6fca"
    ),
    "receipt_sidecar_sha256": (
        "859f05b0dacf64911b99a8a4efb3a6e9f0efcaf46520c1fba69ea1452756bbb9"
    ),
    "same_host_verification_sha256": (
        "4029514a13615c9c0bb99af9a0ce552a23f8feab3629bdfd9ec2ac229d824651"
    ),
    "sealed_archive_sha256": (
        "e4514c3a8866f4f61b5a5feb4a2acc3adbb644ea8cc23fbb92d5b705c5cd1fc1"
    ),
    "source_bundle_sha256": (
        "4118772e1fb2205233d2c208db2f4c438ba0de8b533c292347aa7f00e6b474e4"
    ),
    "source_commit": "8e870e16eb46ba2b476e19769ecaebf61754baae",
    "source_tag": "private-d0r3-exp016-compat-source-v1",
    "source_tag_object": "45508a4d90eab5cc6bfd3444ba11289f82680126",
    "source_tree": "54d98f86bc632ce5077037640037be4f8fda4758",
}

SOURCE_FILES: Final = {
    "layout.csl": {
        "sha256": "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32",
        "size_bytes": 3_095,
    },
    "pe.csl": {
        "sha256": "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662",
        "size_bytes": 30_647,
    },
}

TARGET_PACKAGE: Final = {
    "canonical_tree_sha256": (
        "f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d"
    ),
    "compile_request_sha256": (
        "79d507027842d9da1b563fdff8a4e7538b10a4028fd15cdbb8754d6a0bfb937d"
    ),
    "device_program_sha256": (
        "f1a6ad00add251bba20ec4cab7a9f14feaec12d7eda97e6682e88b9d8f05df7a"
    ),
    "file_count": 27,
    "freeze_path": (
        "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
    ),
    "freeze_schema": "waferqeq.experiment016.d0r4-target-package-freeze.v2",
    "freeze_sha256": (
        "3cf940591b10c7825b6fc47e02a6554555eb4d5d2d2be23d3332ee43d4583103"
    ),
    "freeze_size_bytes": 1_760,
    "image_sha256": (
        "363652048897ee769d4e3e4b6872e4041db65a855f44d60c5430ab8a627bf41a"
    ),
    "launch_enabled": False,
    "manifest_sha256": (
        "e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050"
    ),
    "package_root": (
        "experiments/016_generic_csl_backend/d0r4_target_v2/package"
    ),
    "readme_path": (
        "experiments/016_generic_csl_backend/d0r4_target_v2/README.md"
    ),
    "readme_sha256": (
        "2ef0a496d7c234b19268f9d937e046fa32e236099931262e38a5baf2495a81e8"
    ),
    "readme_size_bytes": 1_589,
    "total_bytes": 105_607,
}

TARGET_REPAIR: Final = {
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

COMPILE_ARGV: Final = (
    f"{SDK_DIRECTORY_TEXT}/cslc",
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
)

EXTERNAL_CONTROLS: Final = (
    {
        "mode_octal": "0755",
        "path": "/usr/bin/apptainer",
        "resolved_path": "/usr/bin/apptainer",
        "role": "apptainer",
        "sha256": (
            "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"
        ),
        "size_bytes": 47_876_784,
    },
    {
        "mode_octal": "0755",
        "path": f"{SDK_DIRECTORY_TEXT}/cs_python",
        "resolved_path": f"{SDK_DIRECTORY_TEXT}/cs_python",
        "role": "cs_python",
        "sha256": (
            "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
        ),
        "size_bytes": 881,
    },
    {
        "mode_octal": "0755",
        "path": f"{SDK_DIRECTORY_TEXT}/cslc",
        "resolved_path": f"{SDK_DIRECTORY_TEXT}/cslc",
        "role": "cslc",
        "sha256": (
            "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
        ),
        "size_bytes": 413,
    },
    {
        "mode_octal": "0755",
        "path": "/usr/bin/bash",
        "resolved_path": "/usr/bin/bash",
        "role": "host_bash",
        "sha256": (
            "bc5945feb8bd26203ebfafea5ce1878bb2e32cb8fb50ab7ae395cfb1e1aaaef1"
        ),
        "size_bytes": 1_446_024,
    },
    {
        "mode_octal": "0755",
        "path": "/usr/bin/dirname",
        "resolved_path": "/usr/bin/dirname",
        "role": "host_dirname",
        "sha256": (
            "5ed2ac7b191a3457d47a1c718397b819b04754174176c7cdd3c92faadab08055"
        ),
        "size_bytes": 35_208,
    },
    {
        "mode_octal": "0755",
        "path": "/usr/bin/env",
        "resolved_path": "/usr/bin/env",
        "role": "host_env",
        "sha256": (
            "0aefff8f912fb75716c5d4de3b6acde93edbe8fa280fc8ee895c1226d3e373ef"
        ),
        "size_bytes": 48_072,
    },
    {
        "mode_octal": "0755",
        "path": HOST_GIT_PATH_TEXT,
        "resolved_path": HOST_GIT_PATH_TEXT,
        "role": "host_git",
        "sha256": (
            "2a8c18fbf43da9f692d75474c72bea9dfd796c260b0f3dfe456376abc3bbd668"
        ),
        "size_bytes": 4_066_232,
    },
    {
        "link_text": "python3.12",
        "mode_octal": "0755",
        "path": HOST_PYTHON_PATH_TEXT,
        "resolved_path": "/usr/bin/python3.12",
        "role": "host_python",
        "sha256": (
            "1643dacd9feaedc58f3cc581e4d22577dfe25c09b10282936186ccf0f2e61118"
        ),
        "size_bytes": 8_020_928,
    },
    {
        "mode_octal": "0755",
        "path": "/usr/bin/realpath",
        "resolved_path": "/usr/bin/realpath",
        "role": "host_realpath",
        "sha256": (
            "8f0b843ce0f8ce437dfe78672ffd064cb238551b2ebbf5b8559a7adaaf0e3ef0"
        ),
        "size_bytes": 43_432,
    },
    {
        "mode_octal": "0755",
        "path": "/usr/bin/tmux",
        "resolved_path": "/usr/bin/tmux",
        "role": "host_tmux",
        "sha256": (
            "034b15c64035f783d43862f2775eb4828f61571ca62c8199796000b97d556ecd"
        ),
        "size_bytes": 1_102_608,
    },
    {
        "mode_octal": "0755",
        "path": "/usr/bin/tr",
        "resolved_path": "/usr/bin/tr",
        "role": "host_tr",
        "sha256": (
            "ce32eb4705821ce89dbf770d1287959f58c452142350862637f09a8aed473213"
        ),
        "size_bytes": 47_624,
    },
    {
        "mode_octal": "0755",
        "path": (
            "/cb/toolchains/cslang/rel-sdk-2.10.0/"
            "202604012315-1813-1394a6ea/bin/cslc-driver"
        ),
        "resolved_path": (
            "/cb/toolchains/cslang/rel-sdk-2.10.0/"
            "202604012315-1813-1394a6ea/bin/cslc-driver"
        ),
        "role": "in_sif_cslc_driver",
        "sha256": (
            "2e9df78a57195087745d02dd4df6ca8880976fa4634ed23ad358544643312e35"
        ),
        "size_bytes": 117_616,
    },
    {
        "mode_octal": "0755",
        "path": "/python/python-x86_64/bin/python",
        "resolved_path": (
            "/cb/toolchains/buildroot/buildroot-all/main/202601080020-115-"
            "9c2a6e07/monolith/rootfs-x86_64/usr/bin/python3.11"
        ),
        "role": "in_sif_python",
        "sha256": (
            "39803b35bcbcc580b50c12f32341a4fd61f0c389fa071f00a04c53d4f68773f7"
        ),
        "size_bytes": 28_448,
    },
    {
        "mode_octal": "0755",
        "path": f"{SDK_DIRECTORY_TEXT}/sdk_debug_shell",
        "resolved_path": f"{SDK_DIRECTORY_TEXT}/sdk_debug_shell",
        "role": "sdk_debug_shell",
        "sha256": (
            "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
        ),
        "size_bytes": 2_054,
    },
    {
        "mode_octal": "0755",
        "path": (
            f"{SDK_DIRECTORY_TEXT}/"
            "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
        ),
        "resolved_path": (
            f"{SDK_DIRECTORY_TEXT}/"
            "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
        ),
        "role": "sdk_sif",
        "sha256": (
            "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
        ),
        "size_bytes": 3_456_897_024,
    },
    {
        "link_text": "apptainer",
        "mode_octal": "0755",
        "path": "/usr/bin/singularity",
        "resolved_path": "/usr/bin/apptainer",
        "role": "singularity_alias",
        "sha256": (
            "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"
        ),
        "size_bytes": 47_876_784,
    },
    {
        "mode_octal": "0755",
        "path": VERSION_PROBE_RELATIVE_PATH,
        "resolved_path": f"{SOURCE_ROOT_TEXT}/{VERSION_PROBE_RELATIVE_PATH}",
        "role": "version_probe",
        "sha256": VERSION_PROBE_SHA256,
        "size_bytes": 456,
    },
    {
        "mode_octal": "0755",
        "path": "/usr/bin/dash",
        "resolved_path": "/usr/bin/dash",
        "role": "version_probe_interpreter",
        "sha256": (
            "86d31f6fb799e91fa21bad341484564510ca287703a16e9e46c53338776f4f42"
        ),
        "size_bytes": 129_784,
    },
)


def canonical_json_bytes(value: object) -> bytes:
    """Return strict deterministic ASCII JSON without a trailing LF."""

    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _environment_policy() -> dict[str, object]:
    literal = {
        "APPTAINER_CACHEDIR": f"{CAMPAIGN_ROOT_TEXT}/apptainer-cache",
        "APPTAINER_TMPDIR": f"{CAMPAIGN_ROOT_TEXT}/apptainer-tmp",
        "CEREBRAS_INSTALL_PATH": SDK_DIRECTORY_TEXT,
        "HOME": f"{CAMPAIGN_ROOT_TEXT}/home",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": f"{SDK_DIRECTORY_TEXT}:/usr/bin:/bin",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
        "PYTHONNOUSERSITE": "1",
        "TMPDIR": f"{CAMPAIGN_ROOT_TEXT}/tmp",
        "TZ": "UTC",
    }
    return {
        "absent_variables": [
            "BASHOPTS",
            "BASH_ENV",
            "CSL_IMPORT_PATH",
            "ENV",
            "IMPORT_PATH",
            "SHELLOPTS",
        ],
        "empty_bind_behavior": {
            "apptainer_version": "1.5.1",
            "parser": "ParseBindPath",
            "standalone_empty_bind_is_skipped": True,
        },
        "literal": literal,
        "runner_startup": {
            "literal": dict(RUNNER_STARTUP_ENVIRONMENT),
            "sha256": hashlib.sha256(
                canonical_json_bytes(RUNNER_STARTUP_ENVIRONMENT)
            ).hexdigest(),
        },
        "sha256": hashlib.sha256(canonical_json_bytes(literal)).hexdigest(),
        "tmpdir": {
            "empty_before_compile": True,
            "post_inventory_retained": True,
            "structural_identity_stable": True,
        },
    }


def _repository_control(path: str) -> dict[str, object]:
    return {
        "identity_bound_by_annotated_tag_and_receipt": True,
        "path": path,
    }


def build_plan_v2() -> dict[str, object]:
    """Build a fresh plan-v2 object without consulting plan-v1."""

    environment = _environment_policy()
    control_provenance = {
        str(record["role"]): (
            "qualified-g1l-logical"
            if str(record["role"]).startswith("in_sif_")
            else "continuity-only"
            if record["role"] == "cs_python"
            else "live-host-file"
        )
        for record in EXTERNAL_CONTROLS
    }
    return {
        "authority": dict(AUTHORITY),
        "campaign_root": CAMPAIGN_ROOT_TEXT,
        "claim_policy": {
            "attempt_claim_name": "attempt.claim",
            "attempt_claim_text": (
                "waferqeq-exp016-d0r4-target-compile-v2-attempt run-001\n"
            ),
            "fresh_o_excl_required": True,
            "outcome_selection_permitted": False,
            "plan_load_before_claim_required": True,
            "rerun_permitted": False,
            "run_root_creation_consumes_attempt": True,
        },
        "closure_policy": {
            "builder_path": (
                "tools/build_exp016_d0r4_target_compile_closure_record_v2.py"
            ),
            "core_seal": {
                **CORE_SEAL_POLICY,
                "closure_input_members": list(
                    CORE_SEAL_POLICY["closure_input_members"]
                ),
                "campaign_resident_input_roles": list(
                    CORE_SEAL_POLICY["campaign_resident_input_roles"]
                ),
                "tar_extensions_forbidden": list(
                    CORE_SEAL_POLICY["tar_extensions_forbidden"]
                ),
                "tar_types": list(CORE_SEAL_POLICY["tar_types"]),
                "tar_types_forbidden": list(
                    CORE_SEAL_POLICY["tar_types_forbidden"]
                ),
            },
            "failure_nonadvancing": True,
            "output_path": (
                "provenance/d0r4/"
                "exp016-d0r4-target-compile-v2-run-001-record-v2.json"
            ),
            "positive_advances_to_f0": True,
            "required_verification_modes": ["offline", "same-host"],
            "schema": CLOSURE_SCHEMA,
            "schema_path": (
                "provenance/d0r4/"
                "exp016-d0r4-target-compile-closure-schema-v2.json"
            ),
            "successful_receipt_required_for_positive_closure": True,
            "version": CLOSURE_VERSION,
        },
        "compile_argv": list(COMPILE_ARGV),
        "compile_command": " ".join(COMPILE_ARGV),
        "compiler_invocations": 1,
        "d0r3_predecessor": dict(D0R3_PREDECESSOR),
        "d0r4_v1_predecessor": {
            **D0R4_V1_PREDECESSOR,
            "launch_counts": dict(D0R4_V1_PREDECESSOR["launch_counts"]),
            "producer_consumer_mismatch": dict(
                D0R4_V1_PREDECESSOR["producer_consumer_mismatch"]
            ),
        },
        "environment": environment,
        "external_controls": [dict(record) for record in EXTERNAL_CONTROLS],
        "git_custody": {
            "detached_head_required": True,
            "environment": dict(GIT_ENVIRONMENT),
            "executable": HOST_GIT_PATH_TEXT,
            "expected_origin": "https://github.com/eyupbasaran/wafer-qeq.git",
            "global_options": list(GIT_GLOBAL_OPTIONS),
            "message_field_order": list(TAG_FIELD_ORDER),
            "message_narrative": TAG_NARRATIVE,
            "sole_annotated_tag": TARGET_SOURCE_TAG,
            "tag_values_are_dynamically_reconstructed": True,
            "tagger_identity": "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>",
            "worktree_clean_required": True,
        },
        "interpretation": {
            "failure": (
                "Retains this exact consumed attempt without establishing "
                "the WaferQEq target compile or authorizing F0."
            ),
            "success": (
                "Records only that the exact repaired 3x1 WaferQEq target "
                "compiled under the recorded SDK 2.10/WSE-3 toolchain and "
                "produced a nonempty stable output tree."
            ),
            "success_authorizes_f0": False,
            "success_eligible_for_f0_closure": True,
            "success_authorizes_runtime_or_execution": False,
            "success_authorizes_science_or_performance": False,
        },
        "launch_counts": {"runtime": 0, "simulator": 0, "wse": 0},
        "launcher_custody": {
            "control_provenance": control_provenance,
            "g1l_external_tcb_sha256": (
                "512fcae9e125e39713d09d633477b26a6cc539f04cdeda90c9dd1efb7bf58f2b"
            ),
            "sdk_debug_shell_compile_exec_states": [
                {
                    "argv": [
                        "/usr/bin/env",
                        "python",
                        IN_SIF_SDK_DEBUG_SHELL_PATH_TEXT,
                        "compile",
                        *COMPILE_ARGV[1:],
                    ],
                    "executable": "/usr/bin/env",
                    "name": "in-sif-env",
                },
                {
                    "argv": [
                        "python",
                        IN_SIF_SDK_DEBUG_SHELL_PATH_TEXT,
                        "compile",
                        *COMPILE_ARGV[1:],
                    ],
                    "executable": IN_SIF_PYTHON_EXECUTABLE_TEXT,
                    "name": "in-sif-python",
                },
            ],
            "sdk_debug_shell_compile_descendant_required": True,
            "sdk_debug_shell_required_exec_state": "in-sif-python",
            "sdk_debug_shell_runtime_modes_forbidden": ["run"],
            "sdk_directory_full_fingerprint_before_after": True,
            "sdk_directory_group_other_writable_forbidden": True,
            "sdk_directory_mode_octal": "0755",
            "sdk_shadow_names_forbidden": [
                "bash",
                "dirname",
                "realpath",
                "singularity",
                "tr",
            ],
            "singularity_path_resolution": "/usr/bin/singularity",
            "sole_sdk_sif": (
                f"{SDK_DIRECTORY_TEXT}/"
                "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
            ),
            "transport": dict(TRANSPORT_POLICY),
        },
        "limits": {
            "compile_timeout_seconds": 60,
            "max_stream_bytes_per_stream": 4_194_304,
            "max_tree_bytes": 2_147_483_648,
            "max_tree_entries": 100_000,
            "monitor_interval_milliseconds": 50,
            "version_timeout_seconds": 10,
        },
        "outcome_policy": {
            "compiler_rejection": {
                "advances_to_f0": False,
                "compiler_observation_recorded": False,
                "compiler_exit_status": "positive-integer",
                "eligible_for_f0_closure": False,
                "nonadvancing": True,
                "output_custody_recorded": False,
                "status": "verified-retained-target-compile-failure",
                "target_compile_established": False,
            },
            "infrastructure_failure": {
                "advances_to_f0": False,
                "compiler_observation_recorded": False,
                "eligible_for_f0_closure": False,
                "nonadvancing": True,
                "output_custody_recorded": False,
                "status": "invocation-failed-retained",
                "target_compile_established": False,
            },
            "success": {
                "advances_to_f0": False,
                "compiler_observation_recorded": True,
                "compiler_exit_status": 0,
                "eligible_for_f0_closure": True,
                "nonempty_stable_output_required": True,
                "output_custody_recorded": True,
                "status": "exact-waferqeq-target-compile-recorded",
                "target_compile_established": False,
            },
        },
        "preclaim_failure_policy": {
            "advisory_only": True,
            "allowed_failures": [dict(item) for item in PRECLAIM_ALLOWED_FAILURES],
            "attempt_consumed": False,
            "campaign_created": False,
            "error": {
                "code": "sdk-readiness-record-invalid",
                "message": "preclaim readiness authentication rejected",
                "step": "readiness",
            },
            "exit_status": 1,
            "launch_counts": {
                "child_process": 0,
                "compiler": 0,
                "runtime": 0,
                "simulator": 0,
                "version_probe": 0,
                "wse": 0,
            },
            "qualified": False,
            "schema": PRECLAIM_FAILURE_SCHEMA,
            "status": "sdk-readiness-record-rejected",
        },
        "repository_controls": {
            "closure_builder": _repository_control(
                "tools/build_exp016_d0r4_target_compile_closure_record_v2.py"
            ),
            "closure_schema": _repository_control(
                "provenance/d0r4/"
                "exp016-d0r4-target-compile-closure-schema-v2.json"
            ),
            "seal_manifest_schema": _repository_control(
                SEAL_MANIFEST_SCHEMA_RELATIVE_PATH
            ),
            "launcher": {
                "identity_bound_by_annotated_tag_and_receipt": True,
                "mode_octal": "0755",
                "path": LAUNCHER_RELATIVE_PATH,
            },
            "readiness": _repository_control(
                "tools/exp016_d0r2_sdk_readiness.py"
            ),
            "runner": _repository_control(
                "tools/run_exp016_d0r4_target_compile_v2.py"
            ),
            "verifier": _repository_control(
                "tools/verify_exp016_d0r4_target_compile_receipt_v2.py"
            ),
            "version_probe": {
                "path": VERSION_PROBE_RELATIVE_PATH,
                "sha256": VERSION_PROBE_SHA256,
                "size_bytes": 456,
            },
        },
        "run_name": RUN_NAME,
        "schema": PLAN_SCHEMA,
        "sdk_readiness": {
            "acquire_before_claim": True,
            "module_path": "tools/exp016_d0r2_sdk_readiness.py",
            "qualified_required": True,
            "record_authority": dict(READINESS_RECORD_AUTHORITY),
            "same_lock_through_postflight": True,
            "scan_count": 2,
            "schema": READINESS_SCHEMA,
        },
        "shared_lock_path": SHARED_LOCK_PATH_TEXT,
        "source_materializations": 1,
        "source_files": {
            name: dict(record) for name, record in SOURCE_FILES.items()
        },
        "state": "prospectively-frozen-before-run-001",
        "target_package": dict(TARGET_PACKAGE),
        "target_repair": dict(TARGET_REPAIR),
        "version": PLAN_VERSION,
        "version_probe": {
            "argv": [VERSION_PROBE_RELATIVE_PATH, "--version"],
            "expected_stderr": "",
            "expected_stdout": "CSL version 2.10 (Cerebras SDK)\n",
            "invocations": 1,
            "must_complete_before_compile": True,
        },
    }


def canonical_plan_bytes() -> bytes:
    """Return the complete canonical plan, including exactly one LF."""

    return canonical_json_bytes(build_plan_v2()) + b"\n"


def canonical_plan_sha256() -> str:
    """Return the SHA-256 of the complete canonical plan bytes."""

    return hashlib.sha256(canonical_plan_bytes()).hexdigest()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        nargs="?",
        const=PLAN_PATH,
        type=Path,
        help="read-only check of PATH (default: the repository plan-v2)",
    )
    parser.add_argument(
        "--sha256",
        action="store_true",
        help="print only the expected plan SHA-256",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    expected = canonical_plan_bytes()
    if arguments.check is not None:
        try:
            observed = arguments.check.read_bytes()
        except OSError as error:
            print(f"plan-v2 check failed: {error}", file=sys.stderr)
            return 2
        if observed != expected:
            print("plan-v2 check failed: bytes differ", file=sys.stderr)
            return 1
        print(canonical_plan_sha256())
        return 0
    if arguments.sha256:
        print(canonical_plan_sha256())
        return 0
    sys.stdout.buffer.write(expected)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
