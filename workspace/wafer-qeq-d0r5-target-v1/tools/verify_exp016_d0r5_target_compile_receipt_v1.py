"""Independent verifier for the D0R5 target compile receipt.

Offline verification is read-only and launches no subprocess.  Explicit
``same_host=True`` additionally rehashes installed toolchain controls, checks
the live annotated Git tag with bounded read-only Git commands, and checks the
same-UID process census.  No verification mode advances to a target compile,
F0, runtime, simulator, chemistry, performance, or WSE claim.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Final

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
VERIFIER_PATH: Final = Path(__file__).resolve()
RUNNER_PATH: Final = REPOSITORY_ROOT / "tools/run_exp016_d0r5_target_compile_v1.py"
READINESS_PATH: Final = REPOSITORY_ROOT / "tools/exp016_d0r2_sdk_readiness.py"
CLOSURE_BUILDER_RELATIVE_PATH: Final = (
    "tools/build_exp016_d0r5_target_compile_closure_record_v1.py"
)
CLOSURE_SCHEMA_RELATIVE_PATH: Final = (
    "provenance/d0r5/exp016-d0r5-target-compile-closure-schema-v1.json"
)
SEAL_MANIFEST_SCHEMA_RELATIVE_PATH: Final = (
    "provenance/d0r5/"
    "exp016-d0r5-core-evidence-seal-manifest-schema-v1.json"
)
CLOSURE_BUILDER_PATH: Final = REPOSITORY_ROOT / CLOSURE_BUILDER_RELATIVE_PATH
CLOSURE_SCHEMA_PATH: Final = REPOSITORY_ROOT / CLOSURE_SCHEMA_RELATIVE_PATH
SEAL_MANIFEST_SCHEMA_PATH: Final = (
    REPOSITORY_ROOT / SEAL_MANIFEST_SCHEMA_RELATIVE_PATH
)
LAUNCHER_RELATIVE_PATH: Final = "tools/launch_exp016_d0r5_target_run001_v1.py"
LAUNCHER_PATH: Final = REPOSITORY_ROOT / LAUNCHER_RELATIVE_PATH
PLAN_PATH: Final = (
    REPOSITORY_ROOT / "provenance/d0r5/exp016-d0r5-target-compile-plan-v1.json"
)
SOURCE_ROOT: Final = (
    REPOSITORY_ROOT / "experiments/016_generic_csl_backend/d0r4_target_v2/package"
)
PACKAGE_FREEZE_PATH: Final = (
    REPOSITORY_ROOT / "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
)
PACKAGE_FREEZE_WORK_NAME: Final = "freeze.json"
PACKAGE_FREEZE_IDENTITY: Final = {
    "sha256": "3cf940591b10c7825b6fc47e02a6554555eb4d5d2d2be23d3332ee43d4583103",
    "size_bytes": 1_760,
}
VERSION_PROBE_PATH: Final = REPOSITORY_ROOT / "tools/exp016_cslc_version_probe_v1"
CAMPAIGN_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r5-target-compile-v1/run-001"
)
CAMPAIGN_ROOT_TEXT: Final = CAMPAIGN_ROOT.as_posix()
SHARED_LOCK_PATH: Final = "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
CLAIM_NAME: Final = "attempt.claim"
CLAIM_BYTES: Final = b"waferqeq-exp016-d0r5-target-compile-v1-attempt run-001\n"
RECEIPT_NAME: Final = "exp016-d0r5-target-compile-receipt.json"
SIDECAR_NAME: Final = "exp016-d0r5-target-compile-receipt.sha256"
RECEIPT_SCHEMA: Final = "waferqeq.exp016.d0r5-target-compile-receipt.v1"
RECEIPT_VERSION: Final = 1
PLAN_SCHEMA: Final = "waferqeq.exp016.d0r5-target-compile-plan.v1"
PLAN_VERSION: Final = 1
RESULT_SCHEMA: Final = "waferqeq.exp016.d0r5-target-compile-verification.v1"
RESULT_VERSION: Final = 1
PRECLAIM_FAILURE_SCHEMA: Final = "waferqeq.exp016.d0r5-preclaim-failure.v1"
CLOSURE_SCHEMA: Final = (
    "waferqeq.experiment016.d0r5-target-compile-closure.v1"
)
CLOSURE_VERSION: Final = 1
RECORDED_VERIFICATION_STATUS: Final = (
    "verified-exact-waferqeq-target-compile-recorded"
)
LOCK_IDENTITY_FIELDS: Final = (
    "ctime_ns",
    "device",
    "gid",
    "inode",
    "mode_octal",
    "mtime_ns",
    "nlink",
    "path",
    "resolved_path",
    "size_bytes",
    "uid",
)
LOCK_BINDING_FIELDS: Final = (
    "descriptor",
    *LOCK_IDENTITY_FIELDS,
    "identity_sha256",
)
NORMAL_OUTCOME_INTERPRETATION: Final = (
    "Records only that the exact repaired 3x1 WaferQEq target compiled under "
    "the recorded SDK 2.10/WSE-3 toolchain and produced a nonempty stable "
    "output tree; it is eligible for exact independent closure but does not "
    "establish the target compile or authorize F0, runtime, execution, science, "
    "or performance."
)
FAILURE_OUTCOME_INTERPRETATION: Final = (
    "Retains this exact consumed attempt without establishing the WaferQEq "
    "target compile or authorizing F0."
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
    {"code": "runner-umask-mismatch", "message": "runner effective umask differs", "status": "preclaim-environment-rejected", "step": "environment"},
    {"code": "sdk-readiness-failed", "message": "preclaim readiness evaluation failed", "status": "sdk-readiness-record-rejected", "step": "readiness"},
    {"code": "sdk-readiness-record-invalid", "message": "preclaim readiness authentication rejected", "status": "sdk-readiness-record-rejected", "step": "readiness"},
)
PRECLAIM_FAILURE_POLICY: Final = {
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
}
CORE_SEAL_POLICY: Final = {
    "archive_format": "ustar",
    "archive_name": (
        "exp016-d0r5-target-compile-v1-run-001-core-evidence-seal-v1.tar"
    ),
    "archive_path": (
        "/home/ubuntu/wafer-qeq-evidence-archives/"
        "exp016-d0r5-target-compile-v1-run-001-core-seal-v1/"
        "exp016-d0r5-target-compile-v1-run-001-core-evidence-seal-v1.tar"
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
        "closure-inputs/exp016-d0r5-target-compile-receipt.json",
        "closure-inputs/exp016-d0r5-target-compile-receipt.sha256",
        "closure-inputs/exp016-d0r5-target-compile-verification-offline.json",
        "closure-inputs/exp016-d0r5-target-compile-verification-same-host.json",
    ],
    "complete_pre_post_inventory_required": True,
    "complete_campaign_prefix": "campaign/",
    "directory_fingerprint_continuity_required": True,
    "failed_staging_retained": True,
    "final_root_collision_fails_closed": True,
    "manifest_name": (
        "exp016-d0r5-target-compile-v1-run-001-core-evidence-seal-v1.manifest.json"
    ),
    "manifest_path": (
        "/home/ubuntu/wafer-qeq-evidence-archives/"
        "exp016-d0r5-target-compile-v1-run-001-core-seal-v1/"
        "exp016-d0r5-target-compile-v1-run-001-core-evidence-seal-v1.manifest.json"
    ),
    "manifest_schema": (
        "waferqeq.experiment016.d0r5-core-evidence-seal-manifest.v1"
    ),
    "manifest_schema_path": SEAL_MANIFEST_SCHEMA_RELATIVE_PATH,
    "manifest_version": 1,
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
        "exp016-d0r5-target-compile-v1-run-001-core-seal-v1"
    ),
    "seal_root_initially_absent": True,
    "staging_root": (
        "/home/ubuntu/wafer-qeq-evidence-archives/"
        "exp016-d0r5-target-compile-v1-run-001-core-seal-v1.staging"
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
CLOSURE_POLICY: Final = {
    "builder_path": CLOSURE_BUILDER_RELATIVE_PATH,
    "core_seal": {
        **CORE_SEAL_POLICY,
        "campaign_resident_input_roles": list(
            CORE_SEAL_POLICY["campaign_resident_input_roles"]
        ),
        "closure_input_members": list(CORE_SEAL_POLICY["closure_input_members"]),
        "tar_extensions_forbidden": list(
            CORE_SEAL_POLICY["tar_extensions_forbidden"]
        ),
        "tar_types": list(CORE_SEAL_POLICY["tar_types"]),
        "tar_types_forbidden": list(CORE_SEAL_POLICY["tar_types_forbidden"]),
    },
    "failure_nonadvancing": True,
    "output_path": (
        "provenance/d0r5/exp016-d0r5-target-compile-v1-run-001-record-v1.json"
    ),
    "positive_advances_to_f0": True,
    "required_verification_modes": ["offline", "same-host"],
    "schema": CLOSURE_SCHEMA,
    "schema_path": CLOSURE_SCHEMA_RELATIVE_PATH,
    "successful_receipt_required_for_positive_closure": True,
    "version": CLOSURE_VERSION,
}
TARGET_SOURCE_TAG: Final = "private-d0r5-exp016-target-source-v1"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
TAGGER_IDENTITY: Final = "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>"
TAG_NARRATIVE: Final = "WaferQEq Experiment016 D0R5 target compile source v1."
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
    "d0r4-v2-source-commit",
    "d0r4-v2-source-tree",
    "d0r4-v2-source-tag-object",
    "d0r4-v2-source-bundle-sha256",
    "d0r4-v2-plan-sha256",
    "d0r4-v2-receipt-sha256",
    "d0r4-v2-receipt-sidecar-sha256",
    "d0r4-v2-quarantine-tar-sha256",
    "d0r4-v2-quarantine-inventory-sha256",
    "d0r4-v2-frozen-verifier-sha256",
    "d0r4-v2-frozen-closure-builder-sha256",
    "d0r4-v2-failure-repair-source-commit",
    "d0r4-v2-failure-repair-source-tree",
    "d0r4-v2-failure-repair-source-tag-object",
    "d0r4-v2-failure-repair-offline-verification-sha256",
    "d0r4-v2-failure-repair-same-host-verification-sha256",
    "d0r4-v2-failure-recovery-seal-archive-sha256",
    "d0r4-v2-failure-recovery-seal-manifest-sha256",
    "d0r4-v2-failure-repair-closure-sha256",
    "d0r4-v2-failure-repair-closure-sidecar-sha256",
    "d0r4-v2-failure-recovery-evidence-commit",
    "d0r4-v2-failure-recovery-evidence-tree",
    "d0r4-v2-failure-recovery-evidence-tag-object",
    "d0r4-v2-failure-recovery-evidence-bundle-sha256",
    "d0r4-v2-failure-recovery-evidence-custody-sha256",
    "d0r4-v2-failure-recovery-evidence-verifier-sha256",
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
PLAN_SOURCE_IDENTITIES: Final = {
    "layout.csl": {
        "sha256": "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32",
        "size_bytes": 3_095,
    },
    "pe.csl": {
        "sha256": "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662",
        "size_bytes": 30_647,
    },
}
PACKAGE_IDENTITIES: Final = {
    "compile-request.json": {"sha256": "79d507027842d9da1b563fdff8a4e7538b10a4028fd15cdbb8754d6a0bfb937d", "size_bytes": 479},
    "images/rank-0/arena-final-expected.bin": {"sha256": "add215ede390a1c48ecfb48cd56d4021f3b95e19c2f422600db32d9756bf57e3", "size_bytes": 32},
    "images/rank-0/arena-initial.bin": {"sha256": "6bc065abf8e2471c7ed2dd8c56557898c9285f6679c38f32d8c3b58323df8709", "size_bytes": 32},
    "images/rank-0/program.bin": {"sha256": "7915140f834da686e7cc34170be9e9fe2224c567f1bfdd33ade3ddeffe328a99", "size_bytes": 256},
    "images/rank-0/status-final-expected.bin": {"sha256": "c497667c8220e6db5d33de6f60c0dc099a593fef63f2459bdaf6a924aa8047b4", "size_bytes": 64},
    "images/rank-0/status-validation-expected.bin": {"sha256": "bc28ec9efcc27e27ad651ba140c28ba75747de369c155c010e861588a2622167", "size_bytes": 64},
    "images/rank-0/trace-final-expected.bin": {"sha256": "5f8e73d84c038c849a07b19905effb5194fc4c73b86422e7158fb938dae3784b", "size_bytes": 512},
    "images/rank-1/arena-final-expected.bin": {"sha256": "78b8227284e579a94514cb7fe55242a855af5faa27ab28f70429023d761e60c9", "size_bytes": 32},
    "images/rank-1/arena-initial.bin": {"sha256": "90a92c6df502dccf5860be94608dbc421e0ae541fb7840a22caee92c96f26534", "size_bytes": 32},
    "images/rank-1/program.bin": {"sha256": "9a821f501a92afa1bf9d1a8b14799f091c1550f04d50520a9d6c44a5f8170011", "size_bytes": 256},
    "images/rank-1/status-final-expected.bin": {"sha256": "29b18220d03afcf01fd22212e4cac14b5d7193b02621672b5d325cb8a590e01b", "size_bytes": 64},
    "images/rank-1/status-validation-expected.bin": {"sha256": "8a2639bfe3f784d511ce3bc15d1b3895bbc0ff667263db739c5e7ad3346410a5", "size_bytes": 64},
    "images/rank-1/trace-final-expected.bin": {"sha256": "58f2bb3f32775a6aa28ec6f5040a8ee7d742a01676e36eb44ebafba7080c2ea3", "size_bytes": 512},
    "images/rank-2/arena-final-expected.bin": {"sha256": "add215ede390a1c48ecfb48cd56d4021f3b95e19c2f422600db32d9756bf57e3", "size_bytes": 32},
    "images/rank-2/arena-initial.bin": {"sha256": "3c58016b03eaffebcedd8fdd674a65a3b2e34d0a55f5514d15b2c1a7935c8f97", "size_bytes": 32},
    "images/rank-2/program.bin": {"sha256": "becb721ec1c653554c3dc5e513bb29b9887d944d1d9ecc1f82239d8e53925c3c", "size_bytes": 256},
    "images/rank-2/status-final-expected.bin": {"sha256": "3a523607a3fa2ff2bd708d47464b630b5fceac75137c83f906f72ebfc66878da", "size_bytes": 64},
    "images/rank-2/status-validation-expected.bin": {"sha256": "64c36d6fc3bc36f825c73442788b4153d83420919f5744abbc43855942910e57", "size_bytes": 64},
    "images/rank-2/trace-final-expected.bin": {"sha256": "887875e91472c9ff48e9fa0c5bd37dcaa3671fd88d4b21ddbba112c925798807", "size_bytes": 512},
    "layout.csl": {"sha256": "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32", "size_bytes": 3_095},
    "line-image.json": {"sha256": "11abcdcb66679895a77da28b1a34f43b32da7ac6b3f7888dbffbd4df45e8fbe8", "size_bytes": 11_329},
    "manifest.json": {"sha256": "e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050", "size_bytes": 4_097},
    "pe.csl": {"sha256": "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662", "size_bytes": 30_647},
    "third_party/cerebras_allreduce/layout.csl": {"sha256": "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3", "size_bytes": 2_059},
    "third_party/cerebras_allreduce/LICENSE": {"sha256": "c95bae1d1ce0235ecccd3560b772ec1efb97f348a79f0fbe0a634f0c2ccefe2c", "size_bytes": 11_358},
    "third_party/cerebras_allreduce/NOTICE": {"sha256": "4d11985db5d873fea6df34936daca4e69fa0e57bf10ab4a35e16aba91e7a4448", "size_bytes": 503},
    "third_party/cerebras_allreduce/pe.csl": {"sha256": "6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb", "size_bytes": 39_160},
}
SOURCE_IDENTITIES: Final = {
    PACKAGE_FREEZE_WORK_NAME: dict(PACKAGE_FREEZE_IDENTITY),
    **PACKAGE_IDENTITIES,
}
TARGET_PACKAGE_POLICY: Final = {
    "canonical_tree_sha256": "f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d",
    "compile_request_sha256": "79d507027842d9da1b563fdff8a4e7538b10a4028fd15cdbb8754d6a0bfb937d",
    "device_program_sha256": "f1a6ad00add251bba20ec4cab7a9f14feaec12d7eda97e6682e88b9d8f05df7a",
    "file_count": 27,
    "freeze_path": "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json",
    "freeze_schema": "waferqeq.experiment016.d0r4-target-package-freeze.v2",
    "freeze_sha256": PACKAGE_FREEZE_IDENTITY["sha256"],
    "freeze_size_bytes": PACKAGE_FREEZE_IDENTITY["size_bytes"],
    "image_sha256": "363652048897ee769d4e3e4b6872e4041db65a855f44d60c5430ab8a627bf41a",
    "launch_enabled": False,
    "manifest_sha256": PACKAGE_IDENTITIES["manifest.json"]["sha256"],
    "package_root": "experiments/016_generic_csl_backend/d0r4_target_v2/package",
    "readme_path": "experiments/016_generic_csl_backend/d0r4_target_v2/README.md",
    "readme_sha256": "2ef0a496d7c234b19268f9d937e046fa32e236099931262e38a5baf2495a81e8",
    "readme_size_bytes": 1_589,
    "total_bytes": 105_607,
}
TARGET_REPAIR_POLICY: Final = {
    "candidate_generator_sha256": "2fe2c862c0a364989ae4425d1897d5255a5169554c89b72d988f6e35cf886680",
    "consumed_d0_v3_failure_record_sha256": "dd681d1c396d44bce653aded5f66b572353ca41142ad658342f49afae21bbbb4",
    "identifier_repair_certificate_sha256": "78e951bbefeaa0962253e3070123d0aac49fd393d0274f63bf2c6e7c6ae60ef0",
    "semantic_or_algorithm_change_intended": False,
    "source_closure_sha256": "712d7599d9ef8ef75977399e816ce40026df2b4ff1cd2fee78c0cad11bee22c0",
}
OUTCOME_POLICY: Final = {
    "compiler_rejection": {"advances_to_f0": False, "compiler_observation_recorded": False, "compiler_exit_status": "positive-integer", "eligible_for_f0_closure": False, "nonadvancing": True, "output_custody_recorded": False, "status": "verified-retained-target-compile-failure", "target_compile_established": False},
    "infrastructure_failure": {"advances_to_f0": False, "compiler_observation_recorded": False, "eligible_for_f0_closure": False, "nonadvancing": True, "output_custody_recorded": False, "status": "invocation-failed-retained", "target_compile_established": False},
    "success": {"advances_to_f0": False, "compiler_observation_recorded": True, "compiler_exit_status": 0, "eligible_for_f0_closure": True, "nonempty_stable_output_required": True, "output_custody_recorded": True, "status": "exact-waferqeq-target-compile-recorded", "target_compile_established": False},
}
EXPECTED_REPOSITORY_ROOT_TEXT: Final = "/home/ubuntu/wafer-qeq-d0r5-target-source-v1"
EXPECTED_REPOSITORY_ROOT: Final = Path(EXPECTED_REPOSITORY_ROOT_TEXT)
VERSION_PROBE_EXECUTION_PATH: Final = (
    f"{EXPECTED_REPOSITORY_ROOT_TEXT}/tools/exp016_cslc_version_probe_v1"
)
PLAN_PROTOCOL_PATH_TEXT: Final = (
    f"{EXPECTED_REPOSITORY_ROOT_TEXT}/provenance/d0r5/"
    "exp016-d0r5-target-compile-plan-v1.json"
)
COMPILE_ARGV: Final = [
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
EXPECTED_VERSION_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"
MAX_STREAM_BYTES: Final = 4 * 1024 * 1024
MAX_TREE_BYTES: Final = 2 * 1024 * 1024 * 1024
MAX_TREE_ENTRIES: Final = 100_000
HEX40: Final = re.compile(r"[0-9a-f]{40}")
TERMINAL_REASON_GROUPS: Final = MappingProxyType(
    {
        "attempt": frozenset(
            {
                "attempt-claim-postcommit-failed",
                "campaign-root-mismatch",
                "directory-chain-raced",
                "directory-chain-unsafe",
                "directory-create-failed",
                "directory-mode",
                "directory-owner",
                "directory-path-invalid",
                "directory-raced",
                "directory-resolution",
                "directory-unavailable",
                "directory-unsafe",
            }
        ),
        "exclusivity": frozenset(
            {
                "census-bounds",
                "census-command-too-large",
                "census-incomplete",
                "census-platform",
                "exclusive-lock-busy",
                "exclusive-lock-parent",
                "exclusive-lock-parent-close",
                "exclusive-lock-parent-open",
                "exclusive-lock-parent-raced",
                "exclusive-lock-path",
                "exclusive-lock-raced",
                "exclusive-lock-unsafe",
                "exclusive-process-present",
                "exclusive-process-remains",
                "flock-unavailable",
                "lock-release-failed",
                "monitor-reused",
                "post-census-failed",
                "process-monitor-anomaly",
                "sdk-debug-shell-descendant-not-observed",
            }
        ),
        "environment": frozenset(
            {
                "compiler-environment-import-path",
                "compiler-environment-mismatch",
                "compiler-environment-tmpdir",
                "endpoint-environment-present",
                "environment-directory-unsafe",
                "tmpdir-identity-changed",
                "tmpdir-not-empty-before-compile",
            }
        ),
        "git": frozenset(
            {
                "git-head-attached",
                "git-object-invalid",
                "git-origin-mismatch",
                "git-output-cr",
                "git-output-encoding",
                "git-probe-failed",
                "git-tag-header-mismatch",
                "git-tag-lightweight",
                "git-tag-message-mismatch",
                "git-tag-set-mismatch",
                "git-tag-target-mismatch",
                "git-worktree-dirty",
                "source-custody-schema",
                "tag-field-value",
            }
        ),
        "host": frozenset({"host-observation-failed"}),
        "identity": frozenset(
            {
                "file-hardlinked",
                "file-hash-mismatch",
                "file-mode-mismatch",
                "file-name-invalid",
                "file-raced",
                "file-size-mismatch",
                "file-too-large",
                "file-unavailable",
                "file-unsafe",
                "file-writable-by-others",
            }
        ),
        "plan": frozenset(
            {
                "duplicate-json-field",
                "invalid-json",
                "noncanonical-json",
                "nonfinite-json",
                "plan-authority-mismatch",
                "plan-contract-mismatch",
                "plan-schema-mismatch",
            }
        ),
        "source": frozenset(
            {
                "source-copy-input-mismatch",
                "source-identity-changed",
                "source-path-invalid",
                "workspace-close-failed",
                "workspace-unsafe",
            }
        ),
        "version-probe": frozenset({"version-probe-failed"}),
        "compiler": frozenset({"compiler-process-incomplete"}),
        "output": frozenset(
            {
                "output-directory-raced",
                "output-entry-escape",
                "output-entry-raced",
                "output-entry-unsafe",
                "output-path-too-large",
                "output-path-unsafe",
                "output-root-raced",
                "output-root-unsafe",
                "output-traversal-failed",
                "output-tree-bounds",
                "output-tree-raced",
                "output-writable-by-others",
            }
        ),
        "controls": frozenset(
            {
                "control-identity-changed",
                "control-resolution-mismatch",
                "host-python-mismatch",
                "host-python-raced",
                "host-python-unavailable",
                "launcher-custody-changed",
                "repository-control-identity-changed",
                "sdk-path-shadowed",
                "sdk-sif-set-mismatch",
                "singularity-alias-mismatch",
                "singularity-alias-raced",
                "singularity-alias-unavailable",
                "singularity-resolution-mismatch",
            }
        ),
        "custody": frozenset(
            {
                "custody-directory-mode",
                "custody-directory-owner",
                "custody-directory-unsafe",
                "directory-entry-unsafe",
                "directory-inventory-bounds",
                "directory-inventory-raced",
                "directory-link-too-large",
                "directory-root-raced",
                "preclaim-static-custody-changed",
                "sdk-entry-writable-by-others",
            }
        ),
        "readiness": frozenset({"sdk-readiness-lock-continuity-failed"}),
        "runner": frozenset({"unexpected-runner-error"}),
    }
)
HEX64: Final = re.compile(r"[0-9a-f]{64}")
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
RELEVANT_PROCESS_TOKENS: Final = (
    "/apptainer",
    "/cslc",
    "cslc-driver",
    "cs_python",
    "fabric_simulator",
    "sdk_debug_shell",
    "simfab",
)
FORBIDDEN_DESCENDANT_TOKENS: Final = (
    "cs_python",
    "fabric_simulator",
    "simfab",
)


class VerificationError(RuntimeError):
    """The retained artifacts do not satisfy the closed verifier contract."""


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise VerificationError(f"duplicate JSON field {key!r}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise VerificationError(f"non-finite JSON value {value!r}")


def _strict_json(raw: bytes, *, context: str) -> dict[str, object]:
    try:
        parsed = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise VerificationError(f"{context} is not strict ASCII JSON") from error
    if not isinstance(parsed, dict) or raw != canonical_json_bytes(parsed) + b"\n":
        raise VerificationError(f"{context} is not canonical JSON plus LF")
    return parsed


def _keys(value: object, expected: set[str], *, context: str) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != expected:
        raise VerificationError(f"{context} keys differ")
    return value


def _control_spec(role: str) -> dict[str, object]:
    matches = [record for record in CONTROL_SPECS if record["role"] == role]
    if len(matches) != 1:
        raise VerificationError(f"independent control specification differs: {role}")
    return matches[0]


def _fingerprint(info: os.stat_result) -> tuple[int, ...]:
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_mode),
        int(info.st_nlink),
        int(info.st_size),
        int(getattr(info, "st_uid", 0)),
        int(getattr(info, "st_mtime_ns", 0)),
        int(getattr(info, "st_ctime_ns", 0)),
    )


def _read_identity(
    path: Path,
    *,
    maximum: int,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
    expected_mode: str | None = None,
) -> tuple[bytes, dict[str, object]]:
    try:
        before = path.lstat()
    except OSError as error:
        raise VerificationError(f"required file unavailable: {path}") from error
    if (
        stat.S_ISLNK(before.st_mode)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or before.st_size > maximum
    ):
        raise VerificationError(f"required file unsafe: {path}")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    payload = bytearray()
    try:
        opened = os.fstat(descriptor)
        if _fingerprint(opened) != _fingerprint(before):
            raise VerificationError(f"file raced before read: {path}")
        while len(payload) < before.st_size:
            chunk = os.read(descriptor, min(1 << 20, before.st_size - len(payload)))
            if not chunk:
                raise VerificationError(f"file ended early: {path}")
            payload.extend(chunk)
        if os.read(descriptor, 1):
            raise VerificationError(f"file grew while read: {path}")
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_path = path.lstat()
    if _fingerprint(after_open) != _fingerprint(before) or _fingerprint(
        after_path
    ) != _fingerprint(before):
        raise VerificationError(f"file changed while read: {path}")
    raw = bytes(payload)
    digest = _sha(raw)
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if expected_sha256 is not None and digest != expected_sha256:
        raise VerificationError(f"file digest differs: {path}")
    if expected_size is not None and len(raw) != expected_size:
        raise VerificationError(f"file size differs: {path}")
    if os.name == "posix" and expected_mode is not None and mode != expected_mode:
        raise VerificationError(f"file mode differs: {path}")
    return raw, {
        "mode_octal": mode,
        "path": str(path),
        "resolved_path": str(path.resolve(strict=True)),
        "sha256": digest,
        "size_bytes": len(raw),
    }


def _identity_projection(value: object, *, context: str) -> dict[str, object]:
    record = _keys(
        value,
        {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"},
        context=context,
    )
    if (
        not isinstance(record["mode_octal"], str)
        or not isinstance(record["path"], str)
        or not isinstance(record["resolved_path"], str)
        or not isinstance(record["sha256"], str)
        or HEX64.fullmatch(record["sha256"]) is None
        or type(record["size_bytes"]) is not int
        or record["size_bytes"] < 0
    ):
        raise VerificationError(f"{context} identity is invalid")
    return record


def _validate_plan(plan: dict[str, object]) -> None:
    _keys(
        plan,
        {
            "authority", "campaign_root", "claim_policy", "closure_policy",
            "compile_argv", "compile_command", "compiler_invocations",
            "d0r3_predecessor", "d0r4_v1_predecessor",
            "d0r4_v2_predecessor", "environment",
            "external_controls",
            "git_custody", "interpretation", "launch_counts",
            "launcher_custody", "limits", "outcome_policy",
            "preclaim_failure_policy", "repository_controls", "run_name",
            "schema", "sdk_readiness", "shared_lock_path",
            "source_files", "source_materializations", "state",
            "target_package", "target_repair", "version", "version_probe",
        },
        context="plan",
    )
    expected_repository = {
        "closure_builder": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": CLOSURE_BUILDER_RELATIVE_PATH,
        },
        "closure_schema": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": CLOSURE_SCHEMA_RELATIVE_PATH,
        },
        "seal_manifest_schema": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": SEAL_MANIFEST_SCHEMA_RELATIVE_PATH,
        },
        "launcher": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "mode_octal": "0755",
            "path": LAUNCHER_RELATIVE_PATH,
        },
        "readiness": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": "tools/exp016_d0r2_sdk_readiness.py",
        },
        "runner": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": "tools/run_exp016_d0r5_target_compile_v1.py",
        },
        "verifier": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": "tools/verify_exp016_d0r5_target_compile_receipt_v1.py",
        },
        "version_probe": {
            "path": "tools/exp016_cslc_version_probe_v1",
            "sha256": _control_spec("version_probe")["sha256"],
            "size_bytes": _control_spec("version_probe")["size_bytes"],
        },
    }
    expected_git = {
        "detached_head_required": True,
        "direct_parent_commit": D0R4_V2_PREDECESSOR[
            "failure_recovery_evidence_commit"
        ],
        "direct_parent_required": True,
        "environment": dict(GIT_ENVIRONMENT),
        "executable": HOST_GIT_PATH_TEXT,
        "expected_origin": EXPECTED_ORIGIN,
        "global_options": list(GIT_GLOBAL_OPTIONS),
        "message_field_order": list(TAG_FIELD_ORDER),
        "message_narrative": TAG_NARRATIVE,
        "read_only_git_probe_count": 11,
        "sole_annotated_tag": TARGET_SOURCE_TAG,
        "tag_values_are_dynamically_reconstructed": True,
        "tagger_identity": TAGGER_IDENTITY,
        "worktree_clean_required": True,
    }
    if (
        plan["authority"] != AUTHORITY
        or plan["campaign_root"] != CAMPAIGN_ROOT_TEXT
        or plan["claim_policy"]
        != {
            "attempt_claim_name": CLAIM_NAME,
            "attempt_claim_text": CLAIM_BYTES.decode("ascii"),
            "fresh_o_excl_required": True,
            "outcome_selection_permitted": False,
            "plan_load_before_claim_required": True,
            "rerun_permitted": False,
            "run_root_creation_consumes_attempt": True,
        }
        or plan["closure_policy"] != CLOSURE_POLICY
        or plan["compile_argv"] != COMPILE_ARGV
        or plan["compile_command"] != " ".join(COMPILE_ARGV)
        or plan["compiler_invocations"] != 1
        or plan["d0r3_predecessor"] != D0R3_PREDECESSOR
        or plan["d0r4_v1_predecessor"] != D0R4_V1_PREDECESSOR
        or plan["d0r4_v2_predecessor"] != D0R4_V2_PREDECESSOR
        or plan["environment"] != ENVIRONMENT_POLICY
        or plan["external_controls"] != list(CONTROL_SPECS)
        or plan["git_custody"] != expected_git
        or plan["interpretation"]
        != {
            "failure": FAILURE_OUTCOME_INTERPRETATION,
            "success": (
                "Records only that the exact repaired 3x1 WaferQEq target "
                "compiled under the recorded SDK 2.10/WSE-3 toolchain and "
                "produced a nonempty stable output tree."
            ),
            "success_authorizes_f0": False,
            "success_eligible_for_f0_closure": True,
            "success_authorizes_runtime_or_execution": False,
            "success_authorizes_science_or_performance": False,
        }
        or plan["launch_counts"] != {"runtime": 0, "simulator": 0, "wse": 0}
        or plan["launcher_custody"] != LAUNCHER_CUSTODY_POLICY
        or plan["limits"]
        != {
            "compile_timeout_seconds": 60,
            "max_stream_bytes_per_stream": MAX_STREAM_BYTES,
            "max_tree_bytes": MAX_TREE_BYTES,
            "max_tree_entries": MAX_TREE_ENTRIES,
            "monitor_interval_milliseconds": 50,
            "version_timeout_seconds": 10,
        }
        or plan["outcome_policy"] != OUTCOME_POLICY
        or plan["preclaim_failure_policy"] != PRECLAIM_FAILURE_POLICY
        or plan["repository_controls"] != expected_repository
        or plan["run_name"] != "run-001"
        or plan["schema"] != PLAN_SCHEMA
        or plan["sdk_readiness"] != SDK_READINESS_POLICY
        or plan["shared_lock_path"] != SHARED_LOCK_PATH
        or plan["source_files"] != PLAN_SOURCE_IDENTITIES
        or plan["source_materializations"] != 1
        or plan["state"] != "prospectively-frozen-before-run-001"
        or plan["target_package"] != TARGET_PACKAGE_POLICY
        or plan["target_repair"] != TARGET_REPAIR_POLICY
        or plan["version"] != PLAN_VERSION
        or plan["version_probe"]
        != {
            "argv": ["tools/exp016_cslc_version_probe_v1", "--version"],
            "expected_stderr": "",
            "expected_stdout": EXPECTED_VERSION_STDOUT.decode("ascii"),
            "invocations": 1,
            "must_complete_before_compile": True,
        }
    ):
        raise VerificationError("plan fixed values differ")


def _stream(value: object, *, context: str) -> bytes:
    record = _keys(
        value,
        {
            "captured_base64",
            "captured_bytes",
            "sha256",
            "total_bytes",
            "truncated",
        },
        context=context,
    )
    encoded = record["captured_base64"]
    if not isinstance(encoded, str) or not encoded.isascii():
        raise VerificationError(f"{context} base64 is invalid")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        raise VerificationError(f"{context} base64 is invalid") from error
    if (
        type(record["captured_bytes"]) is not int
        or type(record["total_bytes"]) is not int
        or record["captured_bytes"] != len(raw)
        or record["total_bytes"] != len(raw)
        or len(raw) > MAX_STREAM_BYTES
        or record["truncated"] is not False
        or record["sha256"] != _sha(raw)
        or base64.b64encode(raw).decode("ascii") != encoded
    ):
        raise VerificationError(f"{context} stream binding differs")
    return raw


def _stream_any(value: object, *, context: str) -> bytes:
    record = _keys(
        value,
        {
            "captured_base64",
            "captured_bytes",
            "sha256",
            "total_bytes",
            "truncated",
        },
        context=context,
    )
    encoded = record["captured_base64"]
    if not isinstance(encoded, str) or not encoded.isascii():
        raise VerificationError(f"{context} base64 is invalid")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        raise VerificationError(f"{context} base64 is invalid") from error
    truncated = record["truncated"]
    if (
        type(record["captured_bytes"]) is not int
        or record["captured_bytes"] != len(raw)
        or len(raw) > MAX_STREAM_BYTES
        or type(record["total_bytes"]) is not int
        or record["total_bytes"] < len(raw)
        or type(truncated) is not bool
        or truncated is not (record["total_bytes"] > len(raw))
        or not isinstance(record["sha256"], str)
        or HEX64.fullmatch(record["sha256"]) is None
        or (not truncated and record["sha256"] != _sha(raw))
        or base64.b64encode(raw).decode("ascii") != encoded
    ):
        raise VerificationError(f"{context} stream binding differs")
    return raw


def _process(
    value: object,
    *,
    context: str,
    expected_argv: list[str],
    expected_cwd: str,
) -> tuple[dict[str, object], bytes, bytes]:
    record = _keys(
        value,
        {
            "argv",
            "capture_complete",
            "cwd",
            "duration_ns",
            "ended_utc",
            "exit_status",
            "group_termination_attempted",
            "group_termination_result",
            "output_limit_exceeded",
            "shell",
            "started_utc",
            "stderr",
            "stdout",
            "timed_out",
        },
        context=context,
    )
    stdout = _stream(record["stdout"], context=f"{context} stdout")
    stderr = _stream(record["stderr"], context=f"{context} stderr")
    _validate_recorded_time(record["started_utc"])
    _validate_recorded_time(record["ended_utc"])
    if (
        record["argv"] != expected_argv
        or record["cwd"] != expected_cwd
        or record["capture_complete"] is not True
        or record["timed_out"] is not False
        or record["output_limit_exceeded"] is not False
        or record["group_termination_attempted"] is not False
        or record["group_termination_result"] != "not-needed"
        or record["shell"] is not False
        or type(record["duration_ns"]) is not int
        or record["duration_ns"] < 0
        or type(record["exit_status"]) is not int
        or not isinstance(record["started_utc"], str)
        or not isinstance(record["ended_utc"], str)
    ):
        raise VerificationError(f"{context} process binding differs")
    return record, stdout, stderr


def _safe_relative(value: str) -> None:
    parsed = PurePosixPath(value)
    if (
        not value
        or "\\" in value
        or parsed.is_absolute()
        or "." in parsed.parts
        or ".." in parsed.parts
        or str(parsed) != value
    ):
        raise VerificationError(f"unsafe relative path {value!r}")


def _validate_output_root(value: object, *, exists: bool) -> None:
    if not exists:
        if value is not None:
            raise VerificationError("absent output has a root identity")
        return
    root = _keys(
        value,
        {"device", "inode", "mode_octal", "path", "uid"},
        context="output root",
    )
    mode = root["mode_octal"]
    if (
        type(root["device"]) is not int
        or root["device"] < 0
        or type(root["inode"]) is not int
        or root["inode"] <= 0
        or not isinstance(mode, str)
        or re.fullmatch(r"[0-7]{4}", mode) is None
        or int(mode, 8) & 0o022
        or root["path"] != f"{CAMPAIGN_ROOT_TEXT}/source/out"
        or type(root["uid"]) is not int
        or root["uid"] < 0
    ):
        raise VerificationError("output root binding differs")


def _validate_output(value: object) -> dict[str, object]:
    output = _keys(
        value,
        {
            "directories",
            "entry_count",
            "exists",
            "files",
            "root",
            "total_bytes",
            "tree_sha256",
        },
        context="output",
    )
    directories = output["directories"]
    files = output["files"]
    if not isinstance(directories, list) or not isinstance(files, list):
        raise VerificationError("output inventories are not arrays")
    entries = len(directories) + len(files)
    if (
        type(output["entry_count"]) is not int
        or output["entry_count"] != entries
        or entries > MAX_TREE_ENTRIES
    ):
        raise VerificationError("output entry bound exceeded")
    _validate_output_root(output["root"], exists=output["exists"] is True)
    seen: set[str] = set()
    for item in directories:
        row = _keys(item, {"mode_octal", "path"}, context="output directory")
        if (
            not isinstance(row["path"], str)
            or row["path"] in seen
            or re.fullmatch(r"[0-7]{4}", str(row["mode_octal"])) is None
            or int(str(row["mode_octal"]), 8) & 0o022
        ):
            raise VerificationError("output directory path differs")
        _safe_relative(row["path"])
        seen.add(row["path"])
    total = 0
    for item in files:
        row = _keys(
            item,
            {"mode_octal", "path", "sha256", "size_bytes"},
            context="output file",
        )
        if (
            not isinstance(row["path"], str)
            or row["path"] in seen
            or re.fullmatch(r"[0-7]{4}", str(row["mode_octal"])) is None
            or int(str(row["mode_octal"]), 8) & 0o022
            or not isinstance(row["sha256"], str)
            or HEX64.fullmatch(row["sha256"]) is None
            or type(row["size_bytes"]) is not int
            or row["size_bytes"] < 0
        ):
            raise VerificationError("output file identity differs")
        _safe_relative(row["path"])
        seen.add(row["path"])
        total += row["size_bytes"]
    core = {"directories": directories, "files": files}
    if (
        output["exists"] is not True
        or type(output["total_bytes"]) is not int
        or output["total_bytes"] != total
        or total > MAX_TREE_BYTES
        or output["tree_sha256"] != _sha(canonical_json_bytes(core))
    ):
        raise VerificationError("output tree binding differs")
    return output


def _validate_recorded_time(value: object) -> None:
    if (
        not isinstance(value, str)
        or re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}Z",
            value,
        )
        is None
    ):
        raise VerificationError("recorded UTC timestamp differs")


def _validate_host(value: object) -> None:
    host = _keys(
        value,
        {"architecture", "hostname", "os_name", "python", "uid"},
        context="host",
    )
    if (
        not all(
            isinstance(host[name], str) and bool(host[name])
            for name in ("architecture", "hostname", "os_name", "python")
        )
        or type(host["uid"]) is not int
        or host["uid"] < 0
    ):
        raise VerificationError("host binding differs")


def _validate_diagnostics(value: object, *, complete: bool) -> dict[str, object]:
    record = _keys(
        value,
        {"last_completed_stage", "unexpected_exception_type"},
        context="diagnostics",
    )
    stage = record["last_completed_stage"]
    exception_type = record["unexpected_exception_type"]
    if stage not in LAST_COMPLETED_STAGES or (
        exception_type is not None
        and (
            not isinstance(exception_type, str)
            or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", exception_type) is None
        )
    ):
        raise VerificationError("diagnostics binding differs")
    if complete and (stage != "lock-release-complete" or exception_type is not None):
        raise VerificationError("complete diagnostics differ")
    return record


def _validate_directory_observation(
    value: object,
    *,
    context: str,
    expected_path: str,
    expected_mode: str,
) -> dict[str, object]:
    record = _keys(
        value,
        {"entries", "entry_count", "root", "tree_sha256"},
        context=context,
    )
    root = _keys(
        record["root"],
        {"device", "inode", "mode_octal", "path", "resolved_path", "uid"},
        context=f"{context} root",
    )
    if (
        type(root["device"]) is not int
        or root["device"] < 0
        or type(root["inode"]) is not int
        or root["inode"] <= 0
        or root["mode_octal"] != expected_mode
        or root["path"] != expected_path
        or root["resolved_path"] != expected_path
        or type(root["uid"]) is not int
        or root["uid"] < 0
        or "\\" in expected_path
        or not expected_path.startswith("/")
    ):
        raise VerificationError(f"{context} root binding differs")
    entries = record["entries"]
    if (
        not isinstance(entries, list)
        or len(entries) > MAX_TREE_ENTRIES
        or record["entry_count"] != len(entries)
    ):
        raise VerificationError(f"{context} entry bounds differ")
    seen: set[str] = set()
    ordered_paths: list[str] = []
    for index, raw in enumerate(entries):
        if not isinstance(raw, dict):
            raise VerificationError(f"{context} entry {index} differs")
        kind = raw.get("type")
        keys = {
            "ctime_ns",
            "device",
            "inode",
            "mode_octal",
            "mtime_ns",
            "nlink",
            "path",
            "size_bytes",
            "type",
            "uid",
        }
        if kind == "symlink":
            keys.add("link_text")
        row = _keys(raw, keys, context=f"{context} entry {index}")
        relative = row["path"]
        if not isinstance(relative, str) or relative in seen:
            raise VerificationError(f"{context} entry path differs")
        _safe_relative(relative)
        seen.add(relative)
        ordered_paths.append(relative)
        if (
            kind not in {"directory", "file", "symlink"}
            or type(row["ctime_ns"]) is not int
            or row["ctime_ns"] < 0
            or type(row["mtime_ns"]) is not int
            or row["mtime_ns"] < 0
            or type(row["device"]) is not int
            or row["device"] < 0
            or type(row["inode"]) is not int
            or row["inode"] <= 0
            or not isinstance(row["mode_octal"], str)
            or re.fullmatch(r"[0-7]{4}", row["mode_octal"]) is None
            or type(row["nlink"]) is not int
            or row["nlink"] <= 0
            or type(row["size_bytes"]) is not int
            or row["size_bytes"] < 0
            or type(row["uid"]) is not int
            or row["uid"] < 0
        ):
            raise VerificationError(f"{context} entry identity differs")
        if kind == "symlink" and (
            not isinstance(row["link_text"], str)
            or not row["link_text"]
            or len(row["link_text"].encode("utf-8", errors="strict")) > 4096
        ):
            raise VerificationError(f"{context} symlink differs")
    if ordered_paths != sorted(ordered_paths):
        raise VerificationError(f"{context} entries are not ordered")
    if record["tree_sha256"] != _sha(canonical_json_bytes(entries)):
        raise VerificationError(f"{context} tree digest differs")
    return record


def _validate_environment(value: object, *, complete: bool) -> bool:
    record = _keys(
        value,
        {"absent_variables", "literal", "sha256", "tmpdir"},
        context="environment",
    )
    if record["absent_variables"] != list(ABSENT_ENVIRONMENT_VARIABLES):
        raise VerificationError("absent environment variables differ")
    literal = record["literal"]
    if literal is None:
        if record["sha256"] is not None or complete:
            raise VerificationError("environment literal is absent")
    elif (
        literal != TARGET_ENVIRONMENT_LITERAL
        or any(name in literal for name in ABSENT_ENVIRONMENT_VARIABLES)
        or record["sha256"] != _sha(canonical_json_bytes(literal))
    ):
        raise VerificationError("environment literal binding differs")
    tmpdir = _keys(
        record["tmpdir"],
        {"after", "before", "structural_identity_stable"},
        context="TMPDIR custody",
    )
    expected_path = f"{CAMPAIGN_ROOT_TEXT}/tmp"
    before = (
        None
        if tmpdir["before"] is None
        else _validate_directory_observation(
            tmpdir["before"],
            context="TMPDIR before",
            expected_path=expected_path,
            expected_mode="0700",
        )
    )
    after = (
        None
        if tmpdir["after"] is None
        else _validate_directory_observation(
            tmpdir["after"],
            context="TMPDIR after",
            expected_path=expected_path,
            expected_mode="0700",
        )
    )
    if before is not None and before["entries"] != []:
        raise VerificationError("TMPDIR was not empty before process launch")
    stable = (
        before is not None and after is not None and before["root"] == after["root"]
    )
    if tmpdir["structural_identity_stable"] is not stable:
        raise VerificationError("TMPDIR structural continuity differs")
    if complete and (literal is None or not stable):
        raise VerificationError("complete environment custody differs")
    return stable


def _validate_launcher_snapshot(value: object, *, context: str) -> dict[str, object]:
    snapshot = _keys(
        value,
        {
            "control_provenance",
            "g1l_external_tcb_sha256",
            "sdk_directory",
            "sdk_shadow_paths_absent",
            "singularity_path_resolution",
            "sole_sdk_sif",
        },
        context=context,
    )
    shadows = [f"{SDK_DIRECTORY_TEXT}/{name}" for name in SDK_SHADOW_NAMES]
    if (
        snapshot["control_provenance"] != CONTROL_PROVENANCE
        or snapshot["g1l_external_tcb_sha256"] != G1L_EXTERNAL_TCB_SHA256
        or snapshot["sdk_shadow_paths_absent"] != shadows
        or snapshot["singularity_path_resolution"] != SINGULARITY_PATH_TEXT
        or snapshot["sole_sdk_sif"] != SIF_PATH_TEXT
    ):
        raise VerificationError(f"{context} fixed binding differs")
    directory = _validate_directory_observation(
        snapshot["sdk_directory"],
        context=f"{context} SDK directory",
        expected_path=SDK_DIRECTORY_TEXT,
        expected_mode="0755",
    )
    root_entries = [row for row in directory["entries"] if "/" not in str(row["path"])]
    forbidden = set(SDK_SHADOW_NAMES)
    if any(row["path"] in forbidden for row in root_entries):
        raise VerificationError(f"{context} SDK shadow path is present")
    sif_names = sorted(
        str(row["path"])
        for row in root_entries
        if PurePosixPath(str(row["path"])).suffix == ".sif"
    )
    if sif_names != [PurePosixPath(SIF_PATH_TEXT).name]:
        raise VerificationError(f"{context} SDK SIF set differs")
    return snapshot


def _validate_launcher_custody(
    value: object,
    *,
    controls: object,
    monitor: object,
    tmpdir_stable: bool,
    complete: bool,
) -> None:
    launcher = _keys(
        value,
        {"after", "before", "custody_requirements_satisfied", "policy", "unchanged"},
        context="launcher custody",
    )
    if launcher["policy"] != LAUNCHER_CUSTODY_POLICY:
        raise VerificationError("launcher custody policy differs")
    before = (
        None
        if launcher["before"] is None
        else _validate_launcher_snapshot(launcher["before"], context="launcher before")
    )
    after = (
        None
        if launcher["after"] is None
        else _validate_launcher_snapshot(launcher["after"], context="launcher after")
    )
    unchanged = before is not None and after is not None and before == after
    if launcher["unchanged"] is not unchanged:
        raise VerificationError("launcher continuity differs")
    control_record = _keys(
        controls,
        {"after", "before", "unchanged"},
        context="launcher control aggregate",
    )
    controls_stable = (
        control_record["before"] is not None
        and control_record["after"] is not None
        and control_record["before"] == control_record["after"]
        and control_record["unchanged"] is True
    )
    satisfied = (
        unchanged
        and controls_stable
        and tmpdir_stable
        and _required_compile_descendant_observed(monitor)
    )
    if launcher["custody_requirements_satisfied"] is not satisfied:
        raise VerificationError("launcher custody aggregate differs")
    if complete and not satisfied:
        raise VerificationError("complete launcher custody is not satisfied")


_LOCK_OBSERVATION_WINDOW = (
    "acquired-before-readiness-retained-through-claim-pre-census-"
    "version-compile-post-census-and-release"
)


def _validate_readiness(
    value: object,
    *,
    lock_record: dict[str, object] | None,
) -> dict[str, object]:
    """Independently authenticate the two SDK scans and shared-lock identity."""

    wrapper = _keys(value, {"record", "record_sha256"}, context="readiness")
    record = _keys(
        wrapper["record"],
        {
            "advisory_only",
            "authority",
            "claim_consumed",
            "launch_counts",
            "qualified",
            "schema",
            "sdk_root",
            "shared_lock",
            "scans",
            "violations",
        },
        context="readiness record",
    )
    sdk_root = _keys(
        record["sdk_root"],
        {"expected_mode_octal", "expected_path", "expected_uid"},
        context="readiness SDK root",
    )
    if (
        record["advisory_only"] is not True
        or record["authority"] != READINESS_AUTHORITY
        or record["claim_consumed"] is not False
        or record["launch_counts"] != READINESS_ZERO_LAUNCH_COUNTS
        or record["qualified"] is not True
        or record["schema"] != READINESS_SCHEMA
        or record["violations"] != []
        or sdk_root
        != {
            "expected_mode_octal": "0755",
            "expected_path": SDK_DIRECTORY_TEXT,
            "expected_uid": 1000,
        }
    ):
        raise VerificationError("readiness policy differs")
    record_digest = wrapper["record_sha256"]
    if (
        not isinstance(record_digest, str)
        or re.fullmatch(r"[0-9a-f]{64}", record_digest) is None
        or record_digest != _sha(canonical_json_bytes(record) + b"\n")
    ):
        raise VerificationError("readiness digest differs")

    shared = _keys(
        record["shared_lock"],
        {
            "acquired",
            "active_after_readiness",
            "continuously_held_during_scans",
            "ctime_ns",
            "descriptor",
            "device",
            "gid",
            "identity_sha256",
            "inode",
            "mode_octal",
            "mtime_ns",
            "nlink",
            "path",
            "resolved_path",
            "size_bytes",
            "uid",
        },
        context="readiness shared lock",
    )
    identity_core = {field: shared[field] for field in LOCK_IDENTITY_FIELDS}
    if (
        shared["acquired"] is not True
        or shared["active_after_readiness"] is not True
        or shared["continuously_held_during_scans"] is not True
        or type(shared["ctime_ns"]) is not int
        or shared["ctime_ns"] < 0
        or type(shared["descriptor"]) is not int
        or shared["descriptor"] < 0
        or type(shared["device"]) is not int
        or shared["device"] < 0
        or type(shared["gid"]) is not int
        or shared["gid"] < 0
        or type(shared["inode"]) is not int
        or shared["inode"] <= 0
        or shared["mode_octal"] != "0600"
        or type(shared["mtime_ns"]) is not int
        or shared["mtime_ns"] < 0
        or shared["nlink"] != 1
        or shared["path"] != SHARED_LOCK_PATH
        or shared["resolved_path"] != SHARED_LOCK_PATH
        or type(shared["size_bytes"]) is not int
        or shared["size_bytes"] < 0
        or shared["uid"] != 1000
        or shared["identity_sha256"] != _sha(canonical_json_bytes(identity_core))
    ):
        raise VerificationError("readiness shared-lock identity differs")

    def identity_row(raw: object, *, context: str, root: bool) -> dict[str, object]:
        expected = {
            "ctime_ns",
            "device",
            "gid",
            "inode",
            "mode_octal",
            "mtime_ns",
            "nlink",
            "path",
            "size_bytes",
            "type",
            "uid",
        }
        if root:
            expected.add("resolved_path")
        elif isinstance(raw, dict) and raw.get("type") == "symlink":
            expected.add("link_text")
        row = _keys(raw, expected, context=context)
        for field in (
            "ctime_ns",
            "device",
            "gid",
            "inode",
            "mtime_ns",
            "nlink",
            "size_bytes",
            "uid",
        ):
            if type(row[field]) is not int or row[field] < 0:
                raise VerificationError(f"{context} numeric identity differs")
        if (
            not isinstance(row["mode_octal"], str)
            or re.fullmatch(r"[0-7]{4}", row["mode_octal"]) is None
            or row["type"] not in {"directory", "file", "symlink", "unsupported"}
        ):
            raise VerificationError(f"{context} type or mode differs")
        if root:
            if (
                row["path"] != SDK_DIRECTORY_TEXT
                or row["resolved_path"] != SDK_DIRECTORY_TEXT
                or row["type"] != "directory"
                or row["mode_octal"] != "0755"
                or row["uid"] != 1000
            ):
                raise VerificationError(f"{context} root binding differs")
        else:
            relative = row["path"]
            if not isinstance(relative, str):
                raise VerificationError(f"{context} relative path differs")
            parsed = PurePosixPath(relative)
            if (
                not relative
                or len(relative.encode("utf-8")) > 4096
                or "\\" in relative
                or parsed.is_absolute()
                or "." in parsed.parts
                or ".." in parsed.parts
                or str(parsed) != relative
            ):
                raise VerificationError(f"{context} relative path differs")
            if row["type"] not in {"directory", "file"}:
                raise VerificationError(f"{context} qualified entry type differs")
            if (
                row["type"] in {"directory", "file"}
                and int(row["mode_octal"], 8) & 0o022
            ):
                raise VerificationError(f"{context} is writable by group or other")
            if row["type"] == "file" and row["nlink"] != 1:
                raise VerificationError(f"{context} file link count differs")
            if "link_text" in row and (
                not isinstance(row["link_text"], str)
                or len(row["link_text"].encode("utf-8")) > 4096
            ):
                raise VerificationError(f"{context} symlink text differs")
        return row

    def snapshot(raw: object, *, context: str) -> dict[str, object]:
        result = _keys(
            raw,
            {
                "aggregate_size_bytes",
                "entries",
                "entry_count",
                "root",
                "scan_complete",
                "tree_sha256",
                "violations",
            },
            context=context,
        )
        entries_raw = result["entries"]
        if (
            not isinstance(entries_raw, list)
            or len(entries_raw) > 100_000
            or result["entry_count"] != len(entries_raw)
            or result["scan_complete"] is not True
            or result["violations"] != []
        ):
            raise VerificationError(f"{context} completeness differs")
        root_row = identity_row(result["root"], context=f"{context} root", root=True)
        entries = [
            identity_row(item, context=f"{context} entry", root=False)
            for item in entries_raw
        ]
        paths = [str(row["path"]) for row in entries]
        aggregate = sum(
            int(row["size_bytes"]) for row in entries if row["type"] == "file"
        )
        if (
            paths != sorted(paths)
            or len(paths) != len(set(paths))
            or type(result["aggregate_size_bytes"]) is not int
            or result["aggregate_size_bytes"] != aggregate
            or aggregate > 8 * 1024 * 1024 * 1024
            or result["tree_sha256"]
            != _sha(canonical_json_bytes({"entries": entries, "root": root_row}))
        ):
            raise VerificationError(f"{context} tree binding differs")
        return result

    scans = _keys(
        record["scans"],
        {
            "count",
            "first",
            "first_sha256",
            "identical",
            "second",
            "second_sha256",
        },
        context="readiness scans",
    )
    first = snapshot(scans["first"], context="first readiness scan")
    second = snapshot(scans["second"], context="second readiness scan")
    if (
        scans["count"] != 2
        or scans["identical"] is not True
        or first != second
        or scans["first_sha256"] != _sha(canonical_json_bytes(first))
        or scans["second_sha256"] != _sha(canonical_json_bytes(second))
    ):
        raise VerificationError("readiness two-scan binding differs")
    if lock_record is not None:
        for field in LOCK_BINDING_FIELDS:
            if lock_record.get(field) != shared[field]:
                raise VerificationError("readiness/exclusivity lock identity differs")
    return record


def _validate_lock_record(
    value: object,
    *,
    complete: bool,
) -> dict[str, object]:
    record = _keys(
        value,
        {
            "acquired",
            "ctime_ns",
            "descriptor",
            "device",
            "gid",
            "identity_sha256",
            "inode",
            "mode_octal",
            "mtime_ns",
            "nlink",
            "observation_window",
            "path",
            "release_attempted",
            "release_completed",
            "release_error_type",
            "release_result",
            "resolved_path",
            "shared_across_campaigns",
            "size_bytes",
            "uid",
        },
        context="lock",
    )
    identity_core = {field: record[field] for field in LOCK_IDENTITY_FIELDS}
    if (
        record["acquired"] is not True
        or record["mode_octal"] != "0600"
        or type(record["ctime_ns"]) is not int
        or record["ctime_ns"] < 0
        or type(record["descriptor"]) is not int
        or record["descriptor"] < 0
        or type(record["device"]) is not int
        or record["device"] < 0
        or type(record["gid"]) is not int
        or record["gid"] < 0
        or type(record["inode"]) is not int
        or record["inode"] <= 0
        or type(record["mtime_ns"]) is not int
        or record["mtime_ns"] < 0
        or record["nlink"] != 1
        or record["observation_window"] != _LOCK_OBSERVATION_WINDOW
        or record["path"] != SHARED_LOCK_PATH
        or record["resolved_path"] != SHARED_LOCK_PATH
        or type(record["size_bytes"]) is not int
        or record["size_bytes"] < 0
        or record["uid"] != 1000
        or record["shared_across_campaigns"] is not True
        or record["identity_sha256"]
        != _sha(canonical_json_bytes(identity_core))
    ):
        raise VerificationError("lock acquisition binding differs")
    released = (
        record["release_attempted"] is True
        and record["release_completed"] is True
        and record["release_error_type"] is None
        and record["release_result"] == "released"
    )
    failed = (
        record["release_attempted"] is True
        and record["release_completed"] is False
        and isinstance(record["release_error_type"], str)
        and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", record["release_error_type"])
        is not None
        and record["release_result"] == "error"
    )
    if not released and not failed:
        raise VerificationError("lock release binding differs")
    if complete and not released:
        raise VerificationError("complete receipt lacks clean lock release")
    return record


def _process_rows(
    value: object,
    *,
    context: str,
    sorted_by_pid: bool,
    allow_monitor_error: bool = False,
    allow_repeated_pids: bool = False,
    reject_duplicate_records: bool = False,
) -> list[dict[str, object]]:
    if not isinstance(value, list) or len(value) > 4096:
        raise VerificationError(f"{context} rows differ")
    result: list[dict[str, object]] = []
    for raw in value:
        if (
            allow_monitor_error
            and isinstance(raw, dict)
            and raw.get("monitor_failed") is True
        ):
            error = _keys(raw, {"error_type", "monitor_failed"}, context=context)
            if (
                not isinstance(error["error_type"], str)
                or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", error["error_type"])
                is None
            ):
                raise VerificationError(f"{context} monitor error differs")
            result.append(error)
            continue
        row = _keys(raw, {"argv", "executable", "pid", "ppid"}, context=context)
        if (
            not isinstance(row["argv"], list)
            or not all(isinstance(item, str) for item in row["argv"])
            or (
                row["executable"] is not None and not isinstance(row["executable"], str)
            )
            or type(row["pid"]) is not int
            or row["pid"] <= 0
            or type(row["ppid"]) is not int
            or row["ppid"] < 0
        ):
            raise VerificationError(f"{context} process row differs")
        result.append(row)
    process_rows = [row for row in result if "pid" in row]
    if (
        not allow_repeated_pids
        and len({row["pid"] for row in process_rows}) != len(process_rows)
    ):
        raise VerificationError(f"{context} process IDs are duplicated")
    encoded = [canonical_json_bytes(row) for row in result]
    if reject_duplicate_records and len(set(encoded)) != len(encoded):
        raise VerificationError(f"{context} process records are duplicated")
    if sorted_by_pid and [row["pid"] for row in process_rows] != sorted(
        row["pid"] for row in process_rows
    ):
        raise VerificationError(f"{context} process rows are not ordered")
    return result


def _sdk_debug_shell_compile_exec_state(
    row: dict[str, object],
) -> str | None:
    raw_argv = row.get("argv")
    if not isinstance(raw_argv, list) or not all(
        isinstance(item, str) for item in raw_argv
    ):
        return None
    argv = tuple(raw_argv)
    executable = row.get("executable")
    for name, expected_executable, expected_argv in (
        SDK_DEBUG_SHELL_COMPILE_EXEC_STATES
    ):
        if executable == expected_executable and argv == expected_argv:
            return name
    return None


def _monitor_row_requires_anomaly(row: dict[str, object]) -> bool:
    text = "\x00".join(
        [
            str(row.get("executable") or ""),
            *[str(item) for item in row.get("argv", [])],
        ]
    ).lower()
    if (
        "sdk_debug_shell" in text
        and _sdk_debug_shell_compile_exec_state(row) is None
    ):
        return True
    return any(token in text for token in FORBIDDEN_DESCENDANT_TOKENS)


def _required_compile_descendant_observed(monitor: object) -> bool:
    if not isinstance(monitor, dict):
        return False
    rows = monitor.get("observed_relevant_processes")
    return (
        monitor.get("complete") is True
        and monitor.get("anomalies") == []
        and type(monitor.get("sample_count")) is int
        and int(monitor["sample_count"]) > 0
        and isinstance(rows, list)
        and any(
            isinstance(row, dict)
            and _sdk_debug_shell_compile_exec_state(row)
            == REQUIRED_SDK_DEBUG_SHELL_EXEC_STATE
            for row in rows
        )
    )


def _validate_monitor(value: object, *, complete: bool) -> dict[str, object]:
    monitor = _keys(
        value,
        {
            "anomalies",
            "complete",
            "interval_milliseconds",
            "observed_relevant_processes",
            "sample_count",
        },
        context="monitor",
    )
    anomalies = _process_rows(
        monitor["anomalies"],
        context="monitor anomalies",
        sorted_by_pid=False,
        allow_monitor_error=True,
        allow_repeated_pids=True,
    )
    observed = _process_rows(
        monitor["observed_relevant_processes"],
        context="monitor observed processes",
        sorted_by_pid=False,
        allow_repeated_pids=True,
        reject_duplicate_records=True,
    )
    observed_records = {canonical_json_bytes(row) for row in observed}
    anomaly_records = {
        canonical_json_bytes(row) for row in anomalies if "pid" in row
    }
    if any(
        canonical_json_bytes(row) not in observed_records
        for row in anomalies
        if "pid" in row
    ):
        raise VerificationError("monitor anomaly is outside observed states")
    if any(
        _monitor_row_requires_anomaly(row)
        and canonical_json_bytes(row) not in anomaly_records
        for row in observed
    ):
        raise VerificationError("monitor failed to classify an anomalous state")
    digests = [_sha(canonical_json_bytes(row)) for row in observed]
    if (
        type(monitor["complete"]) is not bool
        or monitor["interval_milliseconds"] != 50
        or type(monitor["sample_count"]) is not int
        or monitor["sample_count"] < 0
        or digests != sorted(digests)
    ):
        raise VerificationError("monitor binding differs")
    if complete and (
        monitor["complete"] is not True
        or monitor["anomalies"] != []
        or monitor["sample_count"] <= 0
    ):
        raise VerificationError("complete monitor evidence differs")
    return monitor


def _validate_exclusivity(value: object) -> dict[str, object]:
    record = _keys(
        value,
        {
            "census_post",
            "census_pre",
            "lock",
            "monitor",
            "unexpected_post",
            "unexpected_pre",
        },
        context="exclusivity",
    )
    lock_record = _validate_lock_record(record["lock"], complete=True)
    _validate_monitor(record["monitor"], complete=True)
    _process_rows(record["census_pre"], context="pre census", sorted_by_pid=True)
    _process_rows(record["census_post"], context="post census", sorted_by_pid=True)
    _process_rows(
        record["unexpected_pre"],
        context="unexpected pre census",
        sorted_by_pid=True,
    )
    _process_rows(
        record["unexpected_post"],
        context="unexpected post census",
        sorted_by_pid=True,
    )
    if record["unexpected_pre"] != [] or record["unexpected_post"] != []:
        raise VerificationError("complete exclusivity has unexpected processes")
    return lock_record


def _source_records(value: object, *, context: str) -> list[dict[str, object]]:
    if not isinstance(value, list) or len(value) != len(SOURCE_IDENTITIES):
        raise VerificationError(f"{context} source records differ")
    result = []
    for record in value:
        identity_value = {
            key: item for key, item in record.items() if key != "relative_path"
        }
        row = dict(_identity_projection(identity_value, context=context))
        relative = record.get("relative_path") if isinstance(record, dict) else None
        if not isinstance(relative, str):
            raise VerificationError(f"{context} relative path differs")
        row["relative_path"] = relative
        result.append(row)
    return result


def _validate_source_protocol_identity(
    row: dict[str, object],
    *,
    name: str,
    working_copy: bool,
) -> None:
    relative = name if working_copy else (
        "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
        if name == PACKAGE_FREEZE_WORK_NAME
        else f"experiments/016_generic_csl_backend/d0r4_target_v2/package/{name}"
    )
    path = (
        f"{CAMPAIGN_ROOT_TEXT}/source/{name}"
        if working_copy
        else f"{EXPECTED_REPOSITORY_ROOT_TEXT}/{relative}"
    )
    expected = SOURCE_IDENTITIES[name]
    if row != {
        "mode_octal": "0600" if working_copy else "0644",
        "path": path,
        "relative_path": relative,
        "resolved_path": path,
        "sha256": expected["sha256"],
        "size_bytes": expected["size_bytes"],
    }:
        raise VerificationError(f"source protocol identity differs: {name}")


def _validate_source(value: object, live_sources: dict[str, dict[str, object]]) -> None:
    source = _keys(
        value,
        {
            "repository_after",
            "repository_before",
            "repository_unchanged",
            "working_copy_after",
            "working_copy_before",
            "working_copy_unchanged",
        },
        context="source",
    )
    before = _source_records(source["repository_before"], context="repository source")
    after = _source_records(source["repository_after"], context="repository source")
    work_before = _source_records(
        source["working_copy_before"], context="working source"
    )
    work_after = _source_records(source["working_copy_after"], context="working source")
    if (
        before != after
        or work_before != work_after
        or source["repository_unchanged"] is not True
        or source["working_copy_unchanged"] is not True
    ):
        raise VerificationError("source continuity differs")
    for name, expected in SOURCE_IDENTITIES.items():
        repository_relative = (
            "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
            if name == PACKAGE_FREEZE_WORK_NAME
            else f"experiments/016_generic_csl_backend/d0r4_target_v2/package/{name}"
        )
        repository = [
            row for row in before if row["relative_path"] == repository_relative
        ]
        working = [row for row in work_before if row["relative_path"] == name]
        if (
            len(repository) != 1
            or len(working) != 1
            or repository[0]["sha256"] != expected["sha256"]
            or repository[0]["size_bytes"] != expected["size_bytes"]
            or working[0]["sha256"] != expected["sha256"]
            or working[0]["size_bytes"] != expected["size_bytes"]
            or live_sources[name]["sha256"] != expected["sha256"]
            or live_sources[name]["size_bytes"] != expected["size_bytes"]
        ):
            raise VerificationError(f"source binding differs for {name}")

        _validate_source_protocol_identity(repository[0], name=name, working_copy=False)
        _validate_source_protocol_identity(working[0], name=name, working_copy=True)

    package_rows = [
        {
            "path": name,
            "sha256": PACKAGE_IDENTITIES[name]["sha256"],
            "size_bytes": PACKAGE_IDENTITIES[name]["size_bytes"],
        }
        for name in sorted(PACKAGE_IDENTITIES, key=lambda item: item.encode("utf-8"))
    ]
    if (
        len(package_rows) != TARGET_PACKAGE_POLICY["file_count"]
        or sum(int(row["size_bytes"]) for row in package_rows)
        != TARGET_PACKAGE_POLICY["total_bytes"]
        or _sha(canonical_json_bytes(package_rows))
        != TARGET_PACKAGE_POLICY["canonical_tree_sha256"]
    ):
        raise VerificationError("independent package tree binding differs")


def _control_rows(value: object, *, context: str) -> list[dict[str, object]]:
    if not isinstance(value, list) or len(value) != len(CONTROL_SPECS):
        raise VerificationError(f"{context} control records differ")
    result: list[dict[str, object]] = []
    for index, (raw, expected) in enumerate(zip(value, CONTROL_SPECS, strict=True)):
        row = _keys(raw, set(expected) | {"role"}, context=f"{context} control {index}")
        role = row["role"]
        if role != expected["role"]:
            raise VerificationError(f"{context} control role order differs")
        identity = _identity_projection(
            {
                key: row[key]
                for key in (
                    "mode_octal",
                    "path",
                    "resolved_path",
                    "sha256",
                    "size_bytes",
                )
            },
            context=f"{context} control {role}",
        )
        normalized = {**identity, "role": role}
        if "link_text" in expected:
            if not isinstance(row["link_text"], str):
                raise VerificationError(f"{context} control link text differs")
            normalized["link_text"] = row["link_text"]
        receipt_expected = dict(expected)
        if role == "version_probe":
            receipt_expected["path"] = VERSION_PROBE_EXECUTION_PATH
        if normalized != receipt_expected:
            raise VerificationError(f"{context} control differs: {role}")
        result.append(normalized)
    return result


def _validate_controls(value: object) -> None:
    controls = _keys(value, {"after", "before", "unchanged"}, context="controls")
    before = _control_rows(controls["before"], context="controls")
    after = _control_rows(controls["after"], context="controls")
    if before != after or controls["unchanged"] is not True:
        raise VerificationError("external control continuity differs")
    by_role = {row["role"]: row for row in before}
    if set(by_role) != {str(spec["role"]) for spec in CONTROL_SPECS}:
        raise VerificationError("external control role set differs")
    for expected in CONTROL_SPECS:
        row = by_role[str(expected["role"])]
        if (
            row["sha256"] != expected["sha256"]
            or row["size_bytes"] != expected["size_bytes"]
            or row["mode_octal"] != expected["mode_octal"]
        ):
            raise VerificationError(f"control differs: {expected['role']}")


def _validate_repository_control_identity(
    recorded_value: object,
    *,
    name: str,
    actual: dict[str, object],
    context: str,
) -> None:
    relative = {
        "closure_builder": CLOSURE_BUILDER_RELATIVE_PATH,
        "closure_schema": CLOSURE_SCHEMA_RELATIVE_PATH,
        "seal_manifest_schema": SEAL_MANIFEST_SCHEMA_RELATIVE_PATH,
        "launcher": LAUNCHER_RELATIVE_PATH,
        "readiness": "tools/exp016_d0r2_sdk_readiness.py",
        "runner": "tools/run_exp016_d0r5_target_compile_v1.py",
        "verifier": "tools/verify_exp016_d0r5_target_compile_receipt_v1.py",
    }[name]
    path = f"{EXPECTED_REPOSITORY_ROOT_TEXT}/{relative}"
    recorded = _identity_projection(recorded_value, context=context)
    if recorded != {
        "mode_octal": "0755" if name == "launcher" else "0644",
        "path": path,
        "resolved_path": path,
        "sha256": actual["sha256"],
        "size_bytes": actual["size_bytes"],
    }:
        raise VerificationError(f"{context} binding differs")


def _validate_repository_controls(
    value: object,
    *,
    closure_builder_identity: dict[str, object],
    closure_schema_identity: dict[str, object],
    seal_manifest_schema_identity: dict[str, object],
    launcher_identity: dict[str, object],
    readiness_identity: dict[str, object],
    runner_identity: dict[str, object],
    verifier_identity: dict[str, object],
) -> None:
    controls = _keys(
        value, {"after", "before", "unchanged"}, context="repository controls"
    )
    if (
        controls["before"] != controls["after"]
        or controls["unchanged"] is not True
        or not isinstance(controls["before"], dict)
        or set(controls["before"])
        != {
            "closure_builder",
            "closure_schema",
            "seal_manifest_schema",
            "launcher",
            "readiness",
            "runner",
            "verifier",
        }
    ):
        raise VerificationError("repository control continuity differs")
    for name, actual in (
        ("closure_builder", closure_builder_identity),
        ("closure_schema", closure_schema_identity),
        ("seal_manifest_schema", seal_manifest_schema_identity),
        ("launcher", launcher_identity),
        ("readiness", readiness_identity),
        ("runner", runner_identity),
        ("verifier", verifier_identity),
    ):
        _validate_repository_control_identity(
            controls["before"][name],
            name=name,
            actual=actual,
            context=f"{name} identity",
        )


def _validate_git(
    value: object,
    *,
    closure_builder_sha256: str,
    closure_schema_sha256: str,
    seal_manifest_schema_sha256: str,
    launcher_sha256: str,
    plan_sha256: str,
    readiness_sha256: str,
    runner_sha256: str,
    verifier_sha256: str,
) -> dict[str, object]:
    git = _keys(
        value,
        {
            "commit",
            "detached_head",
            "exact_head_tags",
            "message_field_order",
            "message_fields",
            "message_narrative",
            "origin",
            "read_only_git_probe_count",
            "tag",
            "tag_object",
            "tagger_identity",
            "tree",
            "worktree_clean",
        },
        context="Git custody",
    )
    fields = _keys(git["message_fields"], set(TAG_FIELD_ORDER), context="tag fields")
    expected_fields = {
        "target-source-commit": git["commit"],
        "target-source-tree": git["tree"],
        "parent-evidence-commit": D0R4_V2_PREDECESSOR[
            "failure_recovery_evidence_commit"
        ],
        "parent-evidence-tree": D0R4_V2_PREDECESSOR[
            "failure_recovery_evidence_tree"
        ],
        "d0r3-evidence-tag-object": D0R3_PREDECESSOR["evidence_tag_object"],
        "d0r3-closure-sha256": D0R3_PREDECESSOR["closure_sha256"],
        "d0r3-sealed-archive-sha256": D0R3_PREDECESSOR["sealed_archive_sha256"],
        "d0r3-source-bundle-sha256": D0R3_PREDECESSOR["source_bundle_sha256"],
        "d0r4-v1-source-commit": D0R4_V1_PREDECESSOR["source_commit"],
        "d0r4-v1-source-tree": D0R4_V1_PREDECESSOR["source_tree"],
        "d0r4-v1-source-tag-object": D0R4_V1_PREDECESSOR[
            "source_tag_object"
        ],
        "d0r4-v1-source-bundle-sha256": D0R4_V1_PREDECESSOR[
            "source_bundle_sha256"
        ],
        "d0r4-v1-plan-sha256": D0R4_V1_PREDECESSOR["plan_sha256"],
        "d0r4-v1-preclaim-diagnostic-sha256": D0R4_V1_PREDECESSOR[
            "diagnostic_sha256"
        ],
        "d0r4-v1-reconstructed-runner-record-sha256": D0R4_V1_PREDECESSOR[
            "reconstructed_runner_record_sha256"
        ],
        "d0r4-v2-source-commit": D0R4_V2_PREDECESSOR["source_commit"],
        "d0r4-v2-source-tree": D0R4_V2_PREDECESSOR["source_tree"],
        "d0r4-v2-source-tag-object": D0R4_V2_PREDECESSOR["source_tag_object"],
        "d0r4-v2-source-bundle-sha256": D0R4_V2_PREDECESSOR[
            "source_bundle_sha256"
        ],
        "d0r4-v2-plan-sha256": D0R4_V2_PREDECESSOR["plan_sha256"],
        "d0r4-v2-receipt-sha256": D0R4_V2_PREDECESSOR["receipt_sha256"],
        "d0r4-v2-receipt-sidecar-sha256": D0R4_V2_PREDECESSOR[
            "receipt_sidecar_sha256"
        ],
        "d0r4-v2-quarantine-tar-sha256": D0R4_V2_PREDECESSOR[
            "quarantine_tar_sha256"
        ],
        "d0r4-v2-quarantine-inventory-sha256": D0R4_V2_PREDECESSOR[
            "quarantine_inventory_sha256"
        ],
        "d0r4-v2-frozen-verifier-sha256": D0R4_V2_PREDECESSOR[
            "frozen_verifier_sha256"
        ],
        "d0r4-v2-frozen-closure-builder-sha256": D0R4_V2_PREDECESSOR[
            "frozen_closure_builder_sha256"
        ],
        "d0r4-v2-failure-repair-source-commit": D0R4_V2_PREDECESSOR[
            "failure_repair_source_commit"
        ],
        "d0r4-v2-failure-repair-source-tree": D0R4_V2_PREDECESSOR[
            "failure_repair_source_tree"
        ],
        "d0r4-v2-failure-repair-source-tag-object": D0R4_V2_PREDECESSOR[
            "failure_repair_source_tag_object"
        ],
        "d0r4-v2-failure-repair-offline-verification-sha256": (
            D0R4_V2_PREDECESSOR["failure_repair_offline_verification_sha256"]
        ),
        "d0r4-v2-failure-repair-same-host-verification-sha256": (
            D0R4_V2_PREDECESSOR[
                "failure_repair_same_host_verification_sha256"
            ]
        ),
        "d0r4-v2-failure-recovery-seal-archive-sha256": D0R4_V2_PREDECESSOR[
            "failure_recovery_seal_archive_sha256"
        ],
        "d0r4-v2-failure-recovery-seal-manifest-sha256": D0R4_V2_PREDECESSOR[
            "failure_recovery_seal_manifest_sha256"
        ],
        "d0r4-v2-failure-repair-closure-sha256": D0R4_V2_PREDECESSOR[
            "failure_repair_closure_sha256"
        ],
        "d0r4-v2-failure-repair-closure-sidecar-sha256": D0R4_V2_PREDECESSOR[
            "failure_repair_closure_sidecar_sha256"
        ],
        "d0r4-v2-failure-recovery-evidence-commit": D0R4_V2_PREDECESSOR[
            "failure_recovery_evidence_commit"
        ],
        "d0r4-v2-failure-recovery-evidence-tree": D0R4_V2_PREDECESSOR[
            "failure_recovery_evidence_tree"
        ],
        "d0r4-v2-failure-recovery-evidence-tag-object": D0R4_V2_PREDECESSOR[
            "failure_recovery_evidence_tag_object"
        ],
        "d0r4-v2-failure-recovery-evidence-bundle-sha256": D0R4_V2_PREDECESSOR[
            "failure_recovery_evidence_bundle_sha256"
        ],
        "d0r4-v2-failure-recovery-evidence-custody-sha256": D0R4_V2_PREDECESSOR[
            "failure_recovery_evidence_custody_sha256"
        ],
        "d0r4-v2-failure-recovery-evidence-verifier-sha256": D0R4_V2_PREDECESSOR[
            "failure_recovery_evidence_verifier_sha256"
        ],
        "plan-sha256": plan_sha256,
        "package-freeze-sha256": PACKAGE_FREEZE_IDENTITY["sha256"],
        "package-manifest-sha256": PACKAGE_IDENTITIES["manifest.json"]["sha256"],
        "package-tree-sha256": TARGET_PACKAGE_POLICY["canonical_tree_sha256"],
        "layout-sha256": PACKAGE_IDENTITIES["layout.csl"]["sha256"],
        "pe-sha256": PACKAGE_IDENTITIES["pe.csl"]["sha256"],
        "runner-sha256": runner_sha256,
        "verifier-sha256": verifier_sha256,
        "launcher-sha256": launcher_sha256,
        "readiness-sha256": readiness_sha256,
        "closure-builder-sha256": closure_builder_sha256,
        "closure-schema-sha256": closure_schema_sha256,
        "version-probe-sha256": _control_spec("version_probe")["sha256"],
        "seal-manifest-schema-sha256": seal_manifest_schema_sha256,
    }
    if (
        not isinstance(git["commit"], str)
        or HEX40.fullmatch(git["commit"]) is None
        or not isinstance(git["tree"], str)
        or HEX40.fullmatch(git["tree"]) is None
        or not isinstance(git["tag_object"], str)
        or HEX40.fullmatch(git["tag_object"]) is None
        or git["detached_head"] is not True
        or git["worktree_clean"] is not True
        or git["exact_head_tags"] != [TARGET_SOURCE_TAG]
        or git["tag"] != TARGET_SOURCE_TAG
        or git["origin"] != EXPECTED_ORIGIN
        or git["tagger_identity"] != TAGGER_IDENTITY
        or git["message_narrative"] != TAG_NARRATIVE
        or git["message_field_order"] != list(TAG_FIELD_ORDER)
        or git["read_only_git_probe_count"] != 11
        or fields != expected_fields
    ):
        raise VerificationError("Git custody binding differs")
    return git


def _same_host_control_checks() -> None:
    if REPOSITORY_ROOT.resolve(strict=True).as_posix() != EXPECTED_REPOSITORY_ROOT_TEXT:
        raise VerificationError("same-host repository root differs")
    for expected in CONTROL_SPECS:
        role = str(expected["role"])
        provenance = CONTROL_PROVENANCE[role]
        if provenance != "live-host-file":
            continue
        if role in LINKED_CONTROL_ROLES:
            alias = Path(str(expected["path"]))
            before = alias.lstat()
            if not stat.S_ISLNK(before.st_mode):
                raise VerificationError(
                    f"same-host linked control is not a symlink: {role}"
                )
            try:
                link_text = os.readlink(alias)
                resolved = alias.resolve(strict=True)
                after = alias.lstat()
            except OSError as error:
                raise VerificationError(
                    f"same-host linked control unavailable: {role}"
                ) from error
            if (
                link_text != expected["link_text"]
                or str(resolved) != expected["resolved_path"]
                or _fingerprint(before) != _fingerprint(after)
            ):
                raise VerificationError(f"same-host linked control differs: {role}")
            path = resolved
        else:
            path = (
                VERSION_PROBE_PATH
                if role == "version_probe"
                else Path(str(expected["path"]))
            )
        _, identity = _read_identity(
            path,
            maximum=int(expected["size_bytes"]),
            expected_sha256=str(expected["sha256"]),
            expected_size=int(expected["size_bytes"]),
            expected_mode=str(expected["mode_octal"]),
        )
        if role != "version_probe" and role not in LINKED_CONTROL_ROLES and (
            identity["resolved_path"] != expected["resolved_path"]
        ):
            raise VerificationError(f"same-host control resolution differs: {role}")


def _git_text(*arguments: str) -> str:
    try:
        completed = subprocess.run(
            (HOST_GIT_PATH_TEXT, *GIT_GLOBAL_OPTIONS, *arguments),
            cwd=REPOSITORY_ROOT,
            env=dict(GIT_ENVIRONMENT),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=False,
            shell=False,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise VerificationError("same-host Git probe failed") from error
    if completed.returncode != 0 or completed.stderr or b"\r" in completed.stdout:
        raise VerificationError("same-host Git probe rejected")
    try:
        return completed.stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise VerificationError("same-host Git output is not UTF-8") from error


def _same_host_git(git: dict[str, object]) -> None:
    if (
        _git_text("rev-parse", "--verify", "HEAD").strip() != git["commit"]
        or _git_text("rev-parse", "HEAD^{tree}").strip() != git["tree"]
        or _git_text("rev-parse", "--abbrev-ref", "HEAD") != "HEAD\n"
        or _git_text("status", "--porcelain=v1", "--untracked-files=all") != ""
        or _git_text("remote", "get-url", "origin").strip() != EXPECTED_ORIGIN
        or _git_text("tag", "--points-at", "HEAD").splitlines() != [TARGET_SOURCE_TAG]
        or _git_text("cat-file", "-t", f"refs/tags/{TARGET_SOURCE_TAG}") != "tag\n"
        or _git_text("rev-parse", f"refs/tags/{TARGET_SOURCE_TAG}").strip()
        != git["tag_object"]
        or _git_text("rev-parse", f"{TARGET_SOURCE_TAG}^{{commit}}").strip()
        != git["commit"]
    ):
        raise VerificationError("same-host Git custody differs")
    raw = _git_text("cat-file", "tag", str(git["tag_object"]))
    header, separator, message = raw.partition("\n\n")
    headers = header.splitlines()
    expected_message = (
        TAG_NARRATIVE
        + "\n\n"
        + "".join(
            f"{field}: {git['message_fields'][field]}\n" for field in TAG_FIELD_ORDER
        )
    )
    if (
        separator != "\n\n"
        or len(headers) != 4
        or headers[0] != f"object {git['commit']}"
        or headers[1] != "type commit"
        or headers[2] != f"tag {TARGET_SOURCE_TAG}"
        or re.fullmatch(
            rf"tagger {re.escape(TAGGER_IDENTITY)} [1-9][0-9]* [+-][0-9]{{4}}",
            headers[3],
        )
        is None
        or message != expected_message
    ):
        raise VerificationError("same-host annotated tag differs")


def _same_uid_relevant_processes() -> list[int]:
    if os.name != "posix":
        raise VerificationError("same-host process checks require Linux")
    uid = os.getuid()
    relevant = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            status = (entry / "status").read_text(encoding="ascii")
            fields = dict(
                line.split(":", 1) for line in status.splitlines() if ":" in line
            )
            if int(fields["Uid"].split()[0]) != uid:
                continue
            command = (entry / "cmdline").read_bytes()
        except FileNotFoundError:
            continue
        if len(command) > 65536:
            raise VerificationError("same-host process command exceeds bound")
        text = command.decode("utf-8", errors="backslashreplace").lower()
        if any(token in text for token in RELEVANT_PROCESS_TOKENS):
            relevant.append(int(entry.name))
    return sorted(pid for pid in relevant if pid != os.getpid())


def _inventory_live_output(root: Path) -> dict[str, dict[str, object]]:
    if not root.is_dir() or root.is_symlink():
        raise VerificationError("same-host output directory is unavailable")
    records = {}
    total = 0
    entries = 0
    for directory, names, files in os.walk(root, followlinks=False):
        names.sort()
        files.sort()
        entries += len(names) + len(files)
        if entries > MAX_TREE_ENTRIES:
            raise VerificationError("same-host output entry bound exceeded")
        for name in names:
            path = Path(directory) / name
            if path.is_symlink() or not path.is_dir():
                raise VerificationError("same-host output directory is unsafe")
        for name in files:
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            _safe_relative(relative)
            _, identity = _read_identity(path, maximum=MAX_TREE_BYTES - total)
            total += int(identity["size_bytes"])
            records[relative] = identity
    return records


def _verify_complete_receipt(
    receipt_path: Path,
    sidecar_path: Path | None = None,
    *,
    same_host: bool = False,
) -> dict[str, object]:
    """Independently verify one retained receipt without widening authority."""

    if not isinstance(same_host, bool):
        raise TypeError("same_host must be bool")
    sidecar = (
        receipt_path.with_name(SIDECAR_NAME) if sidecar_path is None else sidecar_path
    )
    receipt_raw, receipt_identity = _read_identity(
        receipt_path, maximum=64 * 1024 * 1024, expected_mode="0600"
    )
    receipt = _strict_json(receipt_raw, context="receipt")
    sidecar_raw, sidecar_identity = _read_identity(
        sidecar, maximum=4096, expected_mode="0600"
    )
    expected_sidecar = f"{receipt_identity['sha256']}  {RECEIPT_NAME}\n".encode("ascii")
    if sidecar_raw != expected_sidecar:
        raise VerificationError("receipt sidecar differs")
    claim_raw, claim_identity = _read_identity(
        receipt_path.with_name(CLAIM_NAME),
        maximum=4096,
        expected_sha256=_sha(CLAIM_BYTES),
        expected_size=len(CLAIM_BYTES),
        expected_mode="0600",
    )
    if claim_raw != CLAIM_BYTES:
        raise VerificationError("attempt claim differs")

    plan_raw, plan_identity = _read_identity(
        PLAN_PATH, maximum=1024 * 1024, expected_mode="0644"
    )
    plan = _strict_json(plan_raw, context="plan")
    _validate_plan(plan)
    _, runner_identity = _read_identity(
        RUNNER_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, verifier_identity = _read_identity(
        VERIFIER_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, readiness_identity = _read_identity(
        READINESS_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, closure_builder_identity = _read_identity(
        CLOSURE_BUILDER_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, closure_schema_identity = _read_identity(
        CLOSURE_SCHEMA_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, seal_manifest_schema_identity = _read_identity(
        SEAL_MANIFEST_SCHEMA_PATH,
        maximum=4 * 1024 * 1024,
        expected_mode="0644",
    )
    _, launcher_identity = _read_identity(
        LAUNCHER_PATH, maximum=4 * 1024 * 1024, expected_mode="0755"
    )
    live_sources = {}
    for name, expected in SOURCE_IDENTITIES.items():
        source_path = (
            PACKAGE_FREEZE_PATH
            if name == PACKAGE_FREEZE_WORK_NAME
            else SOURCE_ROOT.joinpath(*PurePosixPath(name).parts)
        )
        _raw, identity = _read_identity(
            source_path,
            maximum=1024 * 1024,
            expected_sha256=str(expected["sha256"]),
            expected_size=int(expected["size_bytes"]),
            expected_mode="0644",
        )
        live_sources[name] = identity

    _keys(
        receipt,
        {
            "authority",
            "campaign",
            "claim",
            "controls",
            "diagnostics",
            "errors",
            "environment",
            "execution",
            "exclusivity",
            "git",
            "host",
            "launcher_custody",
            "outcome",
            "output",
            "plan",
            "readiness",
            "recorded_at_utc",
            "repository_controls",
            "schema",
            "source",
            "version",
        },
        context="receipt",
    )
    claim_record = _identity_projection(receipt["claim"], context="receipt claim")
    expected_claim = {
        "mode_octal": "0600",
        "path": f"{CAMPAIGN_ROOT_TEXT}/{CLAIM_NAME}",
        "resolved_path": f"{CAMPAIGN_ROOT_TEXT}/{CLAIM_NAME}",
        "sha256": _sha(CLAIM_BYTES),
        "size_bytes": len(CLAIM_BYTES),
    }
    if (
        receipt["schema"] != RECEIPT_SCHEMA
        or receipt["version"] != RECEIPT_VERSION
        or receipt["authority"] != AUTHORITY
        or not isinstance(receipt["recorded_at_utc"], str)
        or receipt["claim"]["sha256"] != claim_identity["sha256"]
        or receipt["claim"]["size_bytes"] != claim_identity["size_bytes"]
        or claim_record != expected_claim
    ):
        raise VerificationError("receipt root binding differs")
    campaign = _keys(
        receipt["campaign"],
        {"campaign_root", "classification", "run_name"},
        context="campaign",
    )
    run_root = receipt_path.parent
    if (
        campaign["campaign_root"] != CAMPAIGN_ROOT_TEXT
        or campaign["classification"] != "compile-only-waferqeq-target-compile"
        or campaign["run_name"] != "run-001"
    ):
        raise VerificationError("campaign binding differs")
    _validate_recorded_time(receipt["recorded_at_utc"])
    _validate_host(receipt["host"])
    _validate_diagnostics(receipt["diagnostics"], complete=True)
    tmpdir_stable = _validate_environment(receipt["environment"], complete=True)
    plan_record = _keys(
        receipt["plan"], {"identity", "schema", "state"}, context="receipt plan"
    )
    recorded_plan = _identity_projection(
        plan_record["identity"], context="receipt plan identity"
    )
    if (
        recorded_plan["sha256"] != plan_identity["sha256"]
        or recorded_plan["size_bytes"] != plan_identity["size_bytes"]
        or recorded_plan["mode_octal"] != "0644"
        or recorded_plan["path"] != PLAN_PROTOCOL_PATH_TEXT
        or recorded_plan["resolved_path"] != PLAN_PROTOCOL_PATH_TEXT
        or plan_record["schema"] != PLAN_SCHEMA
        or plan_record["state"] != "prospectively-frozen-before-run-001"
    ):
        raise VerificationError("receipt plan binding differs")
    _validate_source(receipt["source"], live_sources)
    _validate_controls(receipt["controls"])
    _validate_repository_controls(
        receipt["repository_controls"],
        closure_builder_identity=closure_builder_identity,
        closure_schema_identity=closure_schema_identity,
        seal_manifest_schema_identity=seal_manifest_schema_identity,
        launcher_identity=launcher_identity,
        readiness_identity=readiness_identity,
        runner_identity=runner_identity,
        verifier_identity=verifier_identity,
    )
    _validate_launcher_custody(
        receipt["launcher_custody"],
        controls=receipt["controls"],
        monitor=receipt["exclusivity"]["monitor"],
        tmpdir_stable=tmpdir_stable,
        complete=True,
    )
    git = _validate_git(
        receipt["git"],
        closure_builder_sha256=str(closure_builder_identity["sha256"]),
        closure_schema_sha256=str(closure_schema_identity["sha256"]),
        seal_manifest_schema_sha256=str(seal_manifest_schema_identity["sha256"]),
        launcher_sha256=str(launcher_identity["sha256"]),
        plan_sha256=str(plan_identity["sha256"]),
        readiness_sha256=str(readiness_identity["sha256"]),
        runner_sha256=str(runner_identity["sha256"]),
        verifier_sha256=str(verifier_identity["sha256"]),
    )
    lock_record = _validate_exclusivity(receipt["exclusivity"])
    _validate_readiness(receipt["readiness"], lock_record=lock_record)
    output = _validate_output_any(receipt["output"])

    execution = _keys(
        receipt["execution"],
        {
            "compile",
            "compiler_invocations",
            "runtime_launches",
            "simulator_launches",
            "version_probe",
            "version_probe_invocations",
            "wse_launches",
        },
        context="execution",
    )
    work = f"{CAMPAIGN_ROOT_TEXT}/source"
    version_argv = [VERSION_PROBE_EXECUTION_PATH, "--version"]
    version_process, version_stdout, version_stderr = _process(
        execution["version_probe"],
        context="version probe",
        expected_argv=version_argv,
        expected_cwd=work,
    )
    compile_process, _, _ = _process(
        execution["compile"],
        context="compiler",
        expected_argv=COMPILE_ARGV,
        expected_cwd=work,
    )
    if (
        execution["compiler_invocations"] != 1
        or execution["version_probe_invocations"] != 1
        or execution["runtime_launches"] != 0
        or execution["simulator_launches"] != 0
        or execution["wse_launches"] != 0
        or version_process["exit_status"] != 0
        or version_stdout != EXPECTED_VERSION_STDOUT
        or version_stderr != b""
    ):
        raise VerificationError("execution count or version binding differs")

    outcome = _keys(
        receipt["outcome"],
        {
            "advances_to_f0",
            "compiler_observation_recorded",
            "eligible_for_f0_closure",
            "output_custody_recorded",
            "target_compile_established",
            "interpretation",
            "reason_codes",
            "status",
        },
        context="outcome",
    )
    success = (
        outcome["status"] == "exact-waferqeq-target-compile-recorded"
        and outcome["target_compile_established"] is False
        and outcome["compiler_observation_recorded"] is True
        and outcome["output_custody_recorded"] is True
        and outcome["eligible_for_f0_closure"] is True
        and outcome["reason_codes"] == []
        and receipt["errors"] == []
        and compile_process["exit_status"] == 0
        and len(output["files"]) > 0
    )
    rejection = (
        outcome["status"] == "verified-retained-target-compile-failure"
        and outcome["target_compile_established"] is False
        and outcome["compiler_observation_recorded"] is False
        and outcome["output_custody_recorded"] is False
        and outcome["eligible_for_f0_closure"] is False
        and outcome["reason_codes"] == ["compiler-rejected-waferqeq-target"]
        and receipt["errors"] == []
        and compile_process["exit_status"] > 0
    )
    if (
        outcome["advances_to_f0"] is not False
        or outcome["interpretation"]
        != (
            NORMAL_OUTCOME_INTERPRETATION
            if success
            else FAILURE_OUTCOME_INTERPRETATION
        )
        or (not success and not rejection)
    ):
        raise VerificationError("terminal outcome binding differs")

    same_host_processes: list[int] | None = None
    if same_host:
        if receipt_path.resolve(strict=True) != (CAMPAIGN_ROOT / RECEIPT_NAME).resolve(
            strict=True
        ):
            raise VerificationError("same-host campaign path differs")
        _same_host_control_checks()
        _same_host_git(git)
        output_root = run_root / "source/out"
        if output["exists"]:
            live_output = _inventory_live_output(output_root)
            recorded_files = {row["path"]: row for row in output["files"]}
            if set(live_output) != set(recorded_files):
                raise VerificationError("same-host output file set differs")
            for name, identity in live_output.items():
                if (
                    identity["sha256"] != recorded_files[name]["sha256"]
                    or identity["size_bytes"] != recorded_files[name]["size_bytes"]
                ):
                    raise VerificationError("same-host output identity differs")
        else:
            try:
                output_root.lstat()
            except FileNotFoundError:
                pass
            except OSError as error:
                raise VerificationError(
                    "same-host output absence could not be checked"
                ) from error
            else:
                raise VerificationError("same-host output unexpectedly exists")
        same_host_processes = _same_uid_relevant_processes()
        if same_host_processes:
            raise VerificationError("same-host compiler/simulator process remains")

    return {
        "advances_to_f0": False,
        "authority": AUTHORITY,
        "compiler_observation_authenticated": success,
        "eligible_for_f0_closure": success,
        "offline_nonadvancing": not same_host,
        "output_custody_authenticated": success,
        "receipt_sha256": receipt_identity["sha256"],
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": same_host_processes,
        "schema": RESULT_SCHEMA,
        "sidecar_sha256": sidecar_identity["sha256"],
        "target_compile_established": False,
        "status": (
            "verified-exact-waferqeq-target-compile-recorded"
            if success
            else "verified-retained-target-compile-failure"
        ),
        "version": RESULT_VERSION,
    }


def _process_any(
    value: object,
    *,
    context: str,
    expected_argv: list[str],
    expected_cwd: str,
) -> dict[str, object]:
    record = _keys(
        value,
        {
            "argv",
            "capture_complete",
            "cwd",
            "duration_ns",
            "ended_utc",
            "exit_status",
            "group_termination_attempted",
            "group_termination_result",
            "output_limit_exceeded",
            "shell",
            "started_utc",
            "stderr",
            "stdout",
            "timed_out",
        },
        context=context,
    )
    _stream_any(record["stdout"], context=f"{context} stdout")
    _stream_any(record["stderr"], context=f"{context} stderr")
    _validate_recorded_time(record["started_utc"])
    _validate_recorded_time(record["ended_utc"])
    if (
        record["argv"] != expected_argv
        or record["cwd"] != expected_cwd
        or type(record["capture_complete"]) is not bool
        or type(record["timed_out"]) is not bool
        or type(record["output_limit_exceeded"]) is not bool
        or type(record["group_termination_attempted"]) is not bool
        or not isinstance(record["group_termination_result"], str)
        or not record["group_termination_result"]
        or record["shell"] is not False
        or type(record["duration_ns"]) is not int
        or record["duration_ns"] < 0
        or (
            record["exit_status"] is not None and type(record["exit_status"]) is not int
        )
        or not isinstance(record["started_utc"], str)
        or not isinstance(record["ended_utc"], str)
    ):
        raise VerificationError(f"{context} terminal process binding differs")
    return record


def _terminal_process_is_clean(record: dict[str, object] | None) -> bool:
    return (
        record is not None
        and record["capture_complete"] is True
        and record["timed_out"] is False
        and record["output_limit_exceeded"] is False
        and record["stdout"]["truncated"] is False
        and record["stderr"]["truncated"] is False
        and record["group_termination_attempted"] is False
        and record["group_termination_result"] == "not-needed"
        and type(record["exit_status"]) is int
        and record["exit_status"] >= 0
    )


def _terminal_version_is_exact(record: dict[str, object] | None) -> bool:
    return (
        _terminal_process_is_clean(record)
        and record["exit_status"] == 0
        and _stream(record["stdout"], context="terminal exact-version stdout")
        == EXPECTED_VERSION_STDOUT
        and _stream(record["stderr"], context="terminal exact-version stderr") == b""
    )


def _strict_output_descendant(path: object) -> bool:
    """Recognize one normalized absolute path strictly below campaign/source/out."""

    if not isinstance(path, str) or not path or "\\" in path:
        return False
    candidate = PurePosixPath(path)
    root = PurePosixPath(f"{CAMPAIGN_ROOT_TEXT}/source/out")
    if (
        not candidate.is_absolute()
        or str(candidate) != path
        or "." in candidate.parts
        or ".." in candidate.parts
        or candidate == root
    ):
        return False
    try:
        candidate.relative_to(root)
    except ValueError:
        return False
    return True


def _strict_output_relative_path(path: object) -> bool:
    """Recognize one normalized nonempty path below the output root."""

    if not isinstance(path, str) or not path or "\\" in path:
        return False
    candidate = PurePosixPath(path)
    return (
        not candidate.is_absolute()
        and str(candidate) == path
        and "." not in candidate.parts
        and ".." not in candidate.parts
    )


def _terminal_output_identity_error_is_bound(error: dict[str, object]) -> bool:
    """Bind file-identity failures to paths that output inventory can emit."""

    prefixes = {
        "file-raced": (
            "file raced: ",
            "short read: ",
            "file grew: ",
            "file changed: ",
        ),
        "file-size-mismatch": ("size differs: ",),
        "file-too-large": ("file too large: ",),
        "file-unsafe": ("unsafe file: ",),
        "file-writable-by-others": ("unsafe permissions: ",),
    }
    message = error.get("message")
    allowed = prefixes.get(str(error.get("code")))
    if not isinstance(message, str) or allowed is None:
        return False
    for prefix in allowed:
        if message.startswith(prefix):
            return _strict_output_descendant(message.removeprefix(prefix))
    return False


def _terminal_output_permission_error_is_bound(error: dict[str, object]) -> bool:
    """Bind the root/nested permission reason to exact runner messages."""

    if error.get("code") != "output-writable-by-others":
        return True
    message = error.get("message")
    if message == "output root is group/other writable":
        return True
    prefix = "output directory is group/other writable: "
    return isinstance(message, str) and message.startswith(
        prefix
    ) and _strict_output_relative_path(message.removeprefix(prefix))


def _validate_terminal_reason_stage(
    receipt: dict[str, object],
    execution: dict[str, object],
    version_process: dict[str, object] | None,
    compile_process: dict[str, object] | None,
    output: dict[str, object] | None,
    reason: str,
    error: dict[str, object] | None,
) -> None:
    """Bind a retained reason to the exact latest evidenced runner stage."""

    version_exact = _terminal_version_is_exact(version_process)
    compile_clean = _terminal_process_is_clean(compile_process)
    zero_processes = (
        execution["version_probe_invocations"] == 0
        and execution["compiler_invocations"] == 0
        and version_process is None
        and compile_process is None
    )
    version_only = (
        execution["version_probe_invocations"] == 1
        and execution["compiler_invocations"] == 0
        and version_process is not None
        and compile_process is None
    )
    compiler_recorded = (
        execution["version_probe_invocations"] == 1
        and execution["compiler_invocations"] == 1
        and version_process is not None
        and compile_process is not None
    )
    if compiler_recorded and not version_exact:
        raise VerificationError("compiler stage lacks exact clean version probe")
    if output is not None and not compiler_recorded:
        raise VerificationError("terminal output precedes compiler record")

    plan = receipt["plan"]
    source = receipt["source"]
    controls = receipt["controls"]
    repositories = receipt["repository_controls"]
    exclusivity = receipt["exclusivity"]
    environment = receipt["environment"]
    launcher = receipt["launcher_custody"]
    diagnostics = receipt["diagnostics"]
    plan_present = plan["identity"] is not None
    environment_prepared = (
        environment["literal"] == TARGET_ENVIRONMENT_LITERAL
        and environment["tmpdir"]["before"] is not None
    )
    launcher_prepared = launcher["before"] is not None
    prepared = (
        plan_present
        and receipt["git"] is not None
        and source["repository_before"] is not None
        and source["working_copy_before"] is not None
        and controls["before"] is not None
        and repositories["before"] is not None
        and environment_prepared
        and launcher_prepared
    )
    post_snapshots_complete = (
        source["repository_after"] is not None
        and source["working_copy_after"] is not None
        and controls["after"] is not None
        and repositories["after"] is not None
        and environment["tmpdir"]["after"] is not None
        and launcher["after"] is not None
    )
    base_unchanged_stage = (
        prepared
        and post_snapshots_complete
        and source["repository_unchanged"] is True
        and source["working_copy_unchanged"] is True
        and controls["unchanged"] is True
        and repositories["unchanged"] is True
        and environment["tmpdir"]["structural_identity_stable"] is True
        and launcher["unchanged"] is True
    )
    full_unchanged_stage = (
        base_unchanged_stage
        and launcher["custody_requirements_satisfied"] is True
    )
    lock = exclusivity["lock"]
    lock_released = (
        isinstance(lock, dict)
        and lock["release_completed"] is True
        and lock["release_result"] == "released"
    )
    monitor = exclusivity["monitor"]
    monitor_clean = (
        isinstance(monitor, dict)
        and monitor["complete"] is True
        and monitor["anomalies"] == []
    )
    outcome = receipt["outcome"]
    promotion_and_custody_bits_false = all(
        outcome[field] is False
        for field in (
            "advances_to_f0",
            "compiler_observation_recorded",
            "eligible_for_f0_closure",
            "output_custody_recorded",
            "target_compile_established",
        )
    )
    post_output_snapshots_absent = (
        source["repository_after"] is None
        and source["repository_unchanged"] is False
        and source["working_copy_after"] is None
        and source["working_copy_unchanged"] is False
        and controls["after"] is None
        and controls["unchanged"] is False
        and repositories["after"] is None
        and repositories["unchanged"] is False
        and environment["tmpdir"]["after"] is None
        and environment["tmpdir"]["structural_identity_stable"] is False
        and launcher["after"] is None
        and launcher["unchanged"] is False
        and launcher["custody_requirements_satisfied"] is False
    )
    exact_post_failure_cleanup = (
        diagnostics["last_completed_stage"] == "lock-release-complete"
        and diagnostics["unexpected_exception_type"] is None
        and isinstance(exclusivity["census_pre"], list)
        and exclusivity["unexpected_pre"] == []
        and isinstance(exclusivity["census_post"], list)
        and exclusivity["unexpected_post"] == []
        and monitor_clean
        and _required_compile_descendant_observed(monitor)
        and lock_released
    )

    if reason == "compiled-output-invalid":
        if (
            error is not None
            or not compiler_recorded
            or not version_exact
            or not compile_clean
            or compile_process["exit_status"] != 0
            or output is None
            or (output["exists"] is True and len(output["files"]) > 0)
            or not full_unchanged_stage
            or not monitor_clean
            or exclusivity["census_post"] is None
            or exclusivity["unexpected_post"] != []
            or not lock_released
        ):
            raise VerificationError("compiled-output-invalid stage differs")
        return

    reason_groups = TERMINAL_REASON_GROUPS
    matching_steps = [
        step for step, known_reasons in reason_groups.items() if reason in known_reasons
    ]
    if (
        error is None
        or len(matching_steps) != 1
        or error["step"] != matching_steps[0]
        or error["code"] != reason
        or not error["message"]
    ):
        raise VerificationError("terminal reason/step binding differs")

    step = matching_steps[0]
    lock_failures = {
        "exclusive-lock-busy",
        "exclusive-lock-unsafe",
        "flock-unavailable",
    }
    census_failures = {
        "census-bounds",
        "census-command-too-large",
        "census-incomplete",
        "census-platform",
    }
    plan_failures = reason_groups["plan"]
    output_failures = reason_groups["output"]

    if reason == "attempt-claim-postcommit-failed":
        stage_ok = (
            zero_processes
            and diagnostics["last_completed_stage"] == "lock-release-complete"
            and diagnostics["unexpected_exception_type"] is None
            and lock_released
            and exclusivity["census_pre"] is None
            and isinstance(exclusivity["census_post"], list)
            and exclusivity["monitor"] is None
            and exclusivity["unexpected_pre"] is None
            and exclusivity["unexpected_post"] == []
            and not plan_present
            and receipt["git"] is None
            and source["repository_before"] is None
            and source["working_copy_before"] is None
            and controls["before"] is None
            and repositories["before"] is None
            and environment["literal"] is None
            and environment["tmpdir"]["before"] is None
            and launcher["before"] is None
            and output is None
        )
    elif step == "readiness":
        stage_ok = (
            zero_processes
            and diagnostics["last_completed_stage"] == "lock-release-complete"
            and diagnostics["unexpected_exception_type"] is None
            and lock_released
            and exclusivity["census_pre"] is None
            and isinstance(exclusivity["census_post"], list)
            and exclusivity["monitor"] is None
            and exclusivity["unexpected_pre"] is None
            and exclusivity["unexpected_post"] == []
            and not plan_present
            and receipt["git"] is None
            and source["repository_before"] is None
            and source["repository_after"] is None
            and source["working_copy_before"] is None
            and source["working_copy_after"] is None
            and controls["before"] is None
            and controls["after"] is None
            and repositories["before"] is None
            and repositories["after"] is None
            and environment["literal"] is None
            and environment["tmpdir"]["before"] is None
            and environment["tmpdir"]["after"] is None
            and launcher["before"] is None
            and launcher["after"] is None
            and output is None
        )
    elif reason in lock_failures:
        stage_ok = (
            zero_processes
            and exclusivity["lock"] is None
            and exclusivity["census_pre"] is None
            and not plan_present
            and output is None
        )
    elif reason in census_failures:
        stage_ok = (
            zero_processes
            and exclusivity["lock"] is not None
            and exclusivity["census_pre"] is None
            and not plan_present
            and output is None
        )
    elif reason == "exclusive-process-present":
        stage_ok = (
            zero_processes
            and exclusivity["lock"] is not None
            and isinstance(exclusivity["census_pre"], list)
            and isinstance(exclusivity["unexpected_pre"], list)
            and len(exclusivity["unexpected_pre"]) > 0
            and not plan_present
            and output is None
        )
    elif reason == "endpoint-environment-present":
        stage_ok = (
            zero_processes
            and isinstance(exclusivity["census_pre"], list)
            and exclusivity["unexpected_pre"] == []
            and not plan_present
            and output is None
        )
    elif reason in plan_failures:
        stage_ok = (
            zero_processes
            and not plan_present
            and source["repository_before"] is None
            and controls["before"] is None
            and repositories["before"] is None
            and receipt["git"] is None
            and output is None
        )
    elif step == "git":
        stage_ok = (
            zero_processes
            and plan_present
            and source["repository_before"] is not None
            and controls["before"] is not None
            and repositories["before"] is not None
            and receipt["git"] is None
            and source["working_copy_before"] is None
            and output is None
        )
    elif reason == "source-copy-input-mismatch":
        stage_ok = (
            zero_processes
            and plan_present
            and receipt["git"] is not None
            and source["repository_before"] is not None
            and controls["before"] is not None
            and repositories["before"] is not None
            and source["working_copy_before"] is None
            and output is None
        )
    elif reason == "monitor-reused":
        stage_ok = zero_processes and prepared and output is None
    elif reason == "version-probe-failed":
        stage_ok = (
            version_only
            and not version_exact
            and prepared
            and output is None
            and source["repository_after"] is None
            and controls["after"] is None
            and repositories["after"] is None
        )
    elif reason == "compiler-process-incomplete":
        stage_ok = (
            compiler_recorded
            and version_exact
            and not compile_clean
            and prepared
            and output is None
            and source["repository_after"] is None
            and controls["after"] is None
            and repositories["after"] is None
        )
    elif step == "custody":
        cleanup_complete = (
            monitor_clean
            and isinstance(exclusivity["census_post"], list)
            and exclusivity["unexpected_post"] == []
            and lock_released
        )
        launcher_before_failure = (
            zero_processes
            and plan_present
            and receipt["git"] is None
            and source["repository_before"] is not None
            and source["working_copy_before"] is None
            and controls["before"] is not None
            and repositories["before"] is None
            and environment["literal"] is None
            and environment["tmpdir"]["before"] is None
            and launcher["before"] is None
            and output is None
        )
        tmpdir_before_failure = (
            zero_processes
            and plan_present
            and receipt["git"] is not None
            and source["repository_before"] is not None
            and source["working_copy_before"] is not None
            and controls["before"] is not None
            and repositories["before"] is not None
            and environment["literal"] == TARGET_ENVIRONMENT_LITERAL
            and environment["tmpdir"]["before"] is None
            and launcher["before"] is not None
            and output is None
        )
        launcher_after_failure = (
            compiler_recorded
            and version_exact
            and compile_clean
            and prepared
            and output is not None
            and source["repository_after"] is not None
            and source["working_copy_after"] is None
            and controls["after"] is not None
            and repositories["after"] is None
            and environment["tmpdir"]["after"] is None
            and launcher["after"] is None
        )
        tmpdir_after_failure = (
            compiler_recorded
            and version_exact
            and compile_clean
            and prepared
            and output is not None
            and source["repository_after"] is not None
            and source["working_copy_after"] is None
            and controls["after"] is not None
            and repositories["after"] is None
            and environment["tmpdir"]["after"] is None
            and launcher["after"] is not None
        )
        stage_ok = cleanup_complete and (
            launcher_before_failure
            or tmpdir_before_failure
            or launcher_after_failure
            or tmpdir_after_failure
        )
    elif reason in output_failures or (
        step == "identity"
        and error is not None
        and _terminal_output_identity_error_is_bound(error)
    ):
        stage_ok = (
            compiler_recorded
            and version_exact
            and compile_clean
            and prepared
            and output is None
            and post_output_snapshots_absent
            and exact_post_failure_cleanup
            and promotion_and_custody_bits_false
            and execution["runtime_launches"] == 0
            and execution["simulator_launches"] == 0
            and execution["wse_launches"] == 0
            and error is not None
            and _terminal_output_permission_error_is_bound(error)
        )
    elif reason == "repository-control-identity-changed":
        stage_ok = (
            compiler_recorded
            and version_exact
            and compile_clean
            and prepared
            and output is not None
            and source["repository_after"] is not None
            and controls["after"] is not None
            and repositories["after"] is not None
            and repositories["unchanged"] is False
            and source["working_copy_after"] is None
        )
    elif reason == "source-identity-changed":
        stage_ok = (
            compiler_recorded
            and version_exact
            and compile_clean
            and prepared
            and output is not None
            and post_snapshots_complete
            and repositories["unchanged"] is True
            and (
                source["repository_unchanged"] is False
                or source["working_copy_unchanged"] is False
            )
        )
    elif reason == "control-identity-changed":
        stage_ok = (
            compiler_recorded
            and version_exact
            and compile_clean
            and output is not None
            and post_snapshots_complete
            and repositories["unchanged"] is True
            and source["repository_unchanged"] is True
            and source["working_copy_unchanged"] is True
            and controls["unchanged"] is False
        )
    elif reason == "lock-release-failed":
        stage_ok = (
            isinstance(lock, dict)
            and lock["release_attempted"] is True
            and lock["release_completed"] is False
            and isinstance(lock["release_error_type"], str)
            and lock["release_result"] == "error"
            and diagnostics["last_completed_stage"] != "lock-release-complete"
        )
    elif reason == "unexpected-runner-error":
        stage_ok = (
            isinstance(diagnostics["unexpected_exception_type"], str)
            and diagnostics["unexpected_exception_type"] != "ProbeError"
        )
    elif reason == "post-census-failed":
        stage_ok = (
            compiler_recorded
            and version_exact
            and compile_clean
            and output is not None
            and full_unchanged_stage
            and exclusivity["census_post"] is None
            and exclusivity["unexpected_post"] is None
        )
    elif reason == "process-monitor-anomaly":
        stage_ok = (
            compiler_recorded
            and version_exact
            and compile_clean
            and output is not None
            and base_unchanged_stage
            and launcher["custody_requirements_satisfied"] is False
            and isinstance(monitor, dict)
            and (monitor["complete"] is not True or monitor["anomalies"] != [])
        )
    elif reason == "sdk-debug-shell-descendant-not-observed":
        stage_ok = (
            compiler_recorded
            and version_exact
            and compile_clean
            and output is not None
            and base_unchanged_stage
            and launcher["custody_requirements_satisfied"] is False
            and isinstance(monitor, dict)
            and monitor["complete"] is True
            and monitor["anomalies"] == []
            and not _required_compile_descendant_observed(monitor)
        )
    elif reason == "exclusive-process-remains":
        stage_ok = (
            compiler_recorded
            and version_exact
            and compile_clean
            and output is not None
            and full_unchanged_stage
            and monitor_clean
            and isinstance(exclusivity["unexpected_post"], list)
            and len(exclusivity["unexpected_post"]) > 0
        )
    elif step == "identity":
        stage_ok = (zero_processes and output is None) or (
            compiler_recorded
            and version_exact
            and compile_clean
            and prepared
            and output is not None
            and not full_unchanged_stage
        )
    else:
        # No retained field proves an unexpected runner or lock-release cause.
        stage_ok = False

    if not stage_ok:
        raise VerificationError("terminal reason does not match recorded stage")


def _validate_output_any(value: object) -> dict[str, object]:
    output = _keys(
        value,
        {
            "directories",
            "entry_count",
            "exists",
            "files",
            "root",
            "total_bytes",
            "tree_sha256",
        },
        context="output",
    )
    directories = output["directories"]
    files = output["files"]
    if (
        type(output["exists"]) is not bool
        or not isinstance(directories, list)
        or not isinstance(files, list)
        or type(output["entry_count"]) is not int
        or output["entry_count"] != len(directories) + len(files)
        or output["entry_count"] > MAX_TREE_ENTRIES
    ):
        raise VerificationError("terminal output schema differs")
    _validate_output_root(output["root"], exists=output["exists"])
    seen: set[str] = set()
    for item in directories:
        row = _keys(item, {"mode_octal", "path"}, context="output directory")
        if (
            not isinstance(row["path"], str)
            or row["path"] in seen
            or re.fullmatch(r"[0-7]{4}", str(row["mode_octal"])) is None
            or int(str(row["mode_octal"]), 8) & 0o022
        ):
            raise VerificationError("terminal output directory differs")
        _safe_relative(row["path"])
        seen.add(row["path"])
    total = 0
    for item in files:
        row = _keys(
            item,
            {"mode_octal", "path", "sha256", "size_bytes"},
            context="output file",
        )
        if (
            not isinstance(row["path"], str)
            or row["path"] in seen
            or not isinstance(row["sha256"], str)
            or re.fullmatch(r"[0-7]{4}", str(row["mode_octal"])) is None
            or int(str(row["mode_octal"]), 8) & 0o022
            or HEX64.fullmatch(row["sha256"]) is None
            or type(row["size_bytes"]) is not int
            or row["size_bytes"] < 0
        ):
            raise VerificationError("terminal output file differs")
        _safe_relative(row["path"])
        seen.add(row["path"])
        total += row["size_bytes"]
    core = {"directories": directories, "files": files}
    if (
        type(output["total_bytes"]) is not int
        or output["total_bytes"] != total
        or total > MAX_TREE_BYTES
        or output["tree_sha256"] != _sha(canonical_json_bytes(core))
        or (
            output["exists"] is False
            and (directories != [] or files != [] or total != 0)
        )
    ):
        raise VerificationError("terminal output tree binding differs")
    return output


def _validate_partial_exclusivity(value: object) -> dict[str, object]:
    record = _keys(
        value,
        {
            "census_post",
            "census_pre",
            "lock",
            "monitor",
            "unexpected_post",
            "unexpected_pre",
        },
        context="terminal exclusivity",
    )
    rows: dict[str, list[dict[str, object]] | None] = {}
    for name in ("census_pre", "census_post", "unexpected_pre", "unexpected_post"):
        rows[name] = (
            None
            if record[name] is None
            else _process_rows(
                record[name],
                context=f"terminal exclusivity {name}",
                sorted_by_pid=True,
            )
        )
    for census_name, unexpected_name in (
        ("census_pre", "unexpected_pre"),
        ("census_post", "unexpected_post"),
    ):
        census = rows[census_name]
        unexpected = rows[unexpected_name]
        if unexpected is not None and census is None:
            raise VerificationError("terminal unexpected processes lack census")
        if census is not None and unexpected is not None:
            census_rows = {canonical_json_bytes(row) for row in census}
            if any(canonical_json_bytes(row) not in census_rows for row in unexpected):
                raise VerificationError("terminal unexpected process is outside census")
    if record["lock"] is None:
        raise VerificationError("post-claim terminal receipt lacks shared lock")
    lock_record = _validate_lock_record(record["lock"], complete=False)
    if record["monitor"] is not None:
        _validate_monitor(record["monitor"], complete=False)
    return lock_record


def _optional_source_records(
    value: object,
    *,
    context: str,
) -> list[dict[str, object]] | None:
    return None if value is None else _source_records(value, context=context)


def _validate_terminal_sources(
    value: object,
    live_sources: dict[str, dict[str, object]],
) -> None:
    source = _keys(
        value,
        {
            "repository_after",
            "repository_before",
            "repository_unchanged",
            "working_copy_after",
            "working_copy_before",
            "working_copy_unchanged",
        },
        context="terminal source",
    )
    repository_before = _optional_source_records(
        source["repository_before"], context="terminal repository source"
    )
    repository_after = _optional_source_records(
        source["repository_after"], context="terminal repository source"
    )
    working_before = _optional_source_records(
        source["working_copy_before"], context="terminal working source"
    )
    working_after = _optional_source_records(
        source["working_copy_after"], context="terminal working source"
    )
    if source["repository_unchanged"] is not (
        repository_before is not None
        and repository_after is not None
        and repository_before == repository_after
    ):
        raise VerificationError("terminal repository source continuity differs")
    if source["working_copy_unchanged"] is not (
        working_before is not None
        and working_after is not None
        and working_before == working_after
    ):
        raise VerificationError("terminal working source continuity differs")
    if repository_before is not None:
        for name, expected in SOURCE_IDENTITIES.items():
            repository_relative = (
                "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
                if name == PACKAGE_FREEZE_WORK_NAME
                else (
                    "experiments/016_generic_csl_backend/d0r4_target_v2/"
                    f"package/{name}"
                )
            )
            rows = [
                row
                for row in repository_before
                if row["relative_path"] == repository_relative
            ]
            if (
                len(rows) != 1
                or rows[0]["sha256"] != expected["sha256"]
                or rows[0]["size_bytes"] != expected["size_bytes"]
                or live_sources[name]["sha256"] != expected["sha256"]
            ):
                raise VerificationError(f"terminal source-before differs: {name}")
            _validate_source_protocol_identity(
                rows[0],
                name=name,
                working_copy=False,
            )
    if working_before is not None:
        for name, expected in SOURCE_IDENTITIES.items():
            rows = [row for row in working_before if row["relative_path"] == name]
            if (
                len(rows) != 1
                or rows[0]["sha256"] != expected["sha256"]
                or rows[0]["size_bytes"] != expected["size_bytes"]
            ):
                raise VerificationError(
                    f"terminal working source-before differs: {name}"
                )

            _validate_source_protocol_identity(rows[0], name=name, working_copy=True)


def _validate_terminal_controls(value: object) -> None:
    controls = _keys(
        value, {"after", "before", "unchanged"}, context="terminal controls"
    )
    before = (
        None
        if controls["before"] is None
        else _control_rows(controls["before"], context="terminal controls")
    )
    after = (
        None
        if controls["after"] is None
        else _control_rows(controls["after"], context="terminal controls")
    )
    if controls["unchanged"] is not (
        before is not None and after is not None and before == after
    ):
        raise VerificationError("terminal control continuity differs")
    if before is not None:
        by_role = {row["role"]: row for row in before}
        for expected in CONTROL_SPECS:
            row = by_role.get(str(expected["role"]))
            if (
                row is None
                or row["sha256"] != expected["sha256"]
                or row["size_bytes"] != expected["size_bytes"]
                or row["mode_octal"] != expected["mode_octal"]
            ):
                raise VerificationError(
                    f"terminal control-before differs: {expected['role']}"
                )


def _validate_terminal_repository_controls(
    value: object,
    *,
    closure_builder_identity: dict[str, object],
    closure_schema_identity: dict[str, object],
    seal_manifest_schema_identity: dict[str, object],
    launcher_identity: dict[str, object],
    readiness_identity: dict[str, object],
    runner_identity: dict[str, object],
    verifier_identity: dict[str, object],
) -> None:
    controls = _keys(
        value,
        {"after", "before", "unchanged"},
        context="terminal repository controls",
    )
    before = controls["before"]
    after = controls["after"]
    for label, item in (("before", before), ("after", after)):
        if item is not None:
            if not isinstance(item, dict) or set(item) != {
                "closure_builder",
                "closure_schema",
                "seal_manifest_schema",
                "launcher",
                "readiness",
                "runner",
                "verifier",
            }:
                raise VerificationError(f"terminal repository controls {label} differ")
            for name in (
                "closure_builder",
                "closure_schema",
                "seal_manifest_schema",
                "launcher",
                "readiness",
                "runner",
                "verifier",
            ):
                _identity_projection(
                    item[name], context=f"terminal repository control {name}"
                )
    if controls["unchanged"] is not (
        before is not None and after is not None and before == after
    ):
        raise VerificationError("terminal repository control continuity differs")
    if before is not None:
        for name, actual in (
            ("closure_builder", closure_builder_identity),
            ("closure_schema", closure_schema_identity),
            ("seal_manifest_schema", seal_manifest_schema_identity),
            ("launcher", launcher_identity),
            ("readiness", readiness_identity),
            ("runner", runner_identity),
            ("verifier", verifier_identity),
        ):
            _validate_repository_control_identity(
                before[name],
                name=name,
                actual=actual,
                context=f"terminal repository control-before {name}",
            )


def _emergency_constant_sections() -> dict[str, object]:
    return {
        "controls": {"after": None, "before": None, "unchanged": False},
        "environment": {
            "absent_variables": list(ABSENT_ENVIRONMENT_VARIABLES),
            "literal": None,
            "sha256": None,
            "tmpdir": {
                "after": None,
                "before": None,
                "structural_identity_stable": False,
            },
        },
        "errors": [
            {
                "code": "terminal-assembly-failed",
                "message": "terminal receipt assembly or validation failed",
                "step": "terminal",
            }
        ],
        "execution": {
            "compile": None,
            "compiler_invocations": 0,
            "runtime_launches": 0,
            "simulator_launches": 0,
            "version_probe": None,
            "version_probe_invocations": 0,
            "wse_launches": 0,
        },
        "exclusivity": {
            "census_post": None,
            "census_pre": None,
            "lock": None,
            "monitor": None,
            "unexpected_post": None,
            "unexpected_pre": None,
        },
        "git": None,
        "host": None,
        "launcher_custody": {
            "after": None,
            "before": None,
            "custody_requirements_satisfied": False,
            "policy": LAUNCHER_CUSTODY_POLICY,
            "unchanged": False,
        },
        "outcome": {
            "advances_to_f0": False,
            "compiler_observation_recorded": False,
            "eligible_for_f0_closure": False,
            "output_custody_recorded": False,
            "target_compile_established": False,
            "interpretation": FAILURE_OUTCOME_INTERPRETATION,
            "reason_codes": ["terminal-assembly-failed"],
            "status": "invocation-failed-retained",
        },
        "output": None,
        "plan": {"identity": None, "schema": None, "state": None},
        "repository_controls": {
            "after": None,
            "before": None,
            "unchanged": False,
        },
        "source": {
            "repository_after": None,
            "repository_before": None,
            "repository_unchanged": False,
            "working_copy_after": None,
            "working_copy_before": None,
            "working_copy_unchanged": False,
        },
    }


def _verify_emergency_failure(
    receipt_path: Path,
    sidecar_path: Path | None,
    *,
    same_host: bool,
) -> dict[str, object]:
    sidecar = (
        receipt_path.with_name(SIDECAR_NAME) if sidecar_path is None else sidecar_path
    )
    receipt_raw, receipt_identity = _read_identity(
        receipt_path,
        maximum=64 * 1024 * 1024,
        expected_mode="0600",
    )
    receipt = _strict_json(receipt_raw, context="emergency receipt")
    sidecar_raw, sidecar_identity = _read_identity(
        sidecar,
        maximum=4096,
        expected_mode="0600",
    )
    if sidecar_raw != (
        f"{receipt_identity['sha256']}  {RECEIPT_NAME}\n".encode("ascii")
    ):
        raise VerificationError("emergency receipt sidecar differs")
    claim_raw, claim_identity = _read_identity(
        receipt_path.with_name(CLAIM_NAME),
        maximum=4096,
        expected_sha256=_sha(CLAIM_BYTES),
        expected_size=len(CLAIM_BYTES),
        expected_mode="0600",
    )
    if claim_raw != CLAIM_BYTES:
        raise VerificationError("emergency attempt claim differs")
    _keys(
        receipt,
        {
            "authority",
            "campaign",
            "claim",
            "controls",
            "diagnostics",
            "environment",
            "errors",
            "execution",
            "exclusivity",
            "git",
            "host",
            "launcher_custody",
            "outcome",
            "output",
            "plan",
            "readiness",
            "recorded_at_utc",
            "repository_controls",
            "schema",
            "source",
            "version",
        },
        context="emergency receipt",
    )
    campaign = _keys(
        receipt["campaign"],
        {"campaign_root", "classification", "run_name"},
        context="emergency campaign",
    )
    expected_claim_path = f"{CAMPAIGN_ROOT_TEXT}/{CLAIM_NAME}"
    expected_claim = {
        "mode_octal": "0600",
        "path": expected_claim_path,
        "resolved_path": expected_claim_path,
        "sha256": _sha(CLAIM_BYTES),
        "size_bytes": len(CLAIM_BYTES),
    }
    claim_record = _identity_projection(
        receipt["claim"],
        context="emergency receipt claim",
    )
    diagnostics = _keys(
        receipt["diagnostics"],
        {"last_completed_stage", "unexpected_exception_type"},
        context="emergency diagnostics",
    )
    exception_type = diagnostics["unexpected_exception_type"]
    if (
        receipt["authority"] != AUTHORITY
        or receipt["schema"] != RECEIPT_SCHEMA
        or receipt["version"] != RECEIPT_VERSION
        or receipt["recorded_at_utc"] is not None
        or campaign
        != {
            "campaign_root": CAMPAIGN_ROOT_TEXT,
            "classification": "compile-only-waferqeq-target-compile",
            "run_name": "run-001",
        }
        or claim_record != expected_claim
        or claim_record["sha256"] != claim_identity["sha256"]
        or claim_record["size_bytes"] != claim_identity["size_bytes"]
        or diagnostics["last_completed_stage"] != "attempt-created"
        or not isinstance(exception_type, str)
        or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", exception_type) is None
    ):
        raise VerificationError("emergency receipt root differs")
    for key, expected in _emergency_constant_sections().items():
        if receipt[key] != expected:
            raise VerificationError(f"emergency receipt section differs: {key}")
    _validate_readiness(receipt["readiness"], lock_record=None)
    if same_host:
        if receipt_path.resolve(strict=True) != (CAMPAIGN_ROOT / RECEIPT_NAME).resolve(
            strict=True
        ):
            raise VerificationError("same-host emergency campaign path differs")
        if _same_uid_relevant_processes():
            raise VerificationError(
                "same-host compiler/simulator process remains after emergency failure"
            )
    return {
        "advances_to_f0": False,
        "authority": AUTHORITY,
        "compiler_observation_authenticated": False,
        "eligible_for_f0_closure": False,
        "output_custody_authenticated": False,
        "target_compile_established": False,
        "offline_nonadvancing": not same_host,
        "receipt_sha256": receipt_identity["sha256"],
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": [] if same_host else None,
        "schema": RESULT_SCHEMA,
        "sidecar_sha256": sidecar_identity["sha256"],
        "status": "verified-invocation-failed-retained",
        "version": RESULT_VERSION,
    }


def _verify_terminal_failure(
    receipt_path: Path,
    sidecar_path: Path | None,
    *,
    same_host: bool,
) -> dict[str, object]:
    sidecar = (
        receipt_path.with_name(SIDECAR_NAME) if sidecar_path is None else sidecar_path
    )
    receipt_raw, receipt_identity = _read_identity(
        receipt_path, maximum=64 * 1024 * 1024, expected_mode="0600"
    )
    receipt = _strict_json(receipt_raw, context="terminal receipt")
    sidecar_raw, sidecar_identity = _read_identity(
        sidecar, maximum=4096, expected_mode="0600"
    )
    if sidecar_raw != (
        f"{receipt_identity['sha256']}  {RECEIPT_NAME}\n".encode("ascii")
    ):
        raise VerificationError("terminal receipt sidecar differs")
    claim_raw, claim_identity = _read_identity(
        receipt_path.with_name(CLAIM_NAME),
        maximum=4096,
        expected_sha256=_sha(CLAIM_BYTES),
        expected_size=len(CLAIM_BYTES),
        expected_mode="0600",
    )
    if claim_raw != CLAIM_BYTES:
        raise VerificationError("terminal attempt claim differs")
    plan_raw, plan_identity = _read_identity(
        PLAN_PATH, maximum=1024 * 1024, expected_mode="0644"
    )
    plan = _strict_json(plan_raw, context="plan")
    _validate_plan(plan)
    _, runner_identity = _read_identity(
        RUNNER_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, verifier_identity = _read_identity(
        VERIFIER_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, readiness_identity = _read_identity(
        READINESS_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, closure_builder_identity = _read_identity(
        CLOSURE_BUILDER_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, closure_schema_identity = _read_identity(
        CLOSURE_SCHEMA_PATH, maximum=4 * 1024 * 1024, expected_mode="0644"
    )
    _, seal_manifest_schema_identity = _read_identity(
        SEAL_MANIFEST_SCHEMA_PATH,
        maximum=4 * 1024 * 1024,
        expected_mode="0644",
    )
    _, launcher_identity = _read_identity(
        LAUNCHER_PATH, maximum=4 * 1024 * 1024, expected_mode="0755"
    )
    live_sources = {}
    for name, expected in SOURCE_IDENTITIES.items():
        source_path = (
            PACKAGE_FREEZE_PATH
            if name == PACKAGE_FREEZE_WORK_NAME
            else SOURCE_ROOT.joinpath(*PurePosixPath(name).parts)
        )
        _, identity = _read_identity(
            source_path,
            maximum=1024 * 1024,
            expected_sha256=str(expected["sha256"]),
            expected_size=int(expected["size_bytes"]),
            expected_mode="0644",
        )
        live_sources[name] = identity
    _keys(
        receipt,
        {
            "authority",
            "campaign",
            "claim",
            "controls",
            "diagnostics",
            "errors",
            "environment",
            "execution",
            "exclusivity",
            "git",
            "host",
            "launcher_custody",
            "outcome",
            "output",
            "plan",
            "readiness",
            "recorded_at_utc",
            "repository_controls",
            "schema",
            "source",
            "version",
        },
        context="terminal receipt",
    )
    claim_record = _identity_projection(receipt["claim"], context="receipt claim")
    expected_claim = {
        "mode_octal": "0600",
        "path": f"{CAMPAIGN_ROOT_TEXT}/{CLAIM_NAME}",
        "resolved_path": f"{CAMPAIGN_ROOT_TEXT}/{CLAIM_NAME}",
        "sha256": _sha(CLAIM_BYTES),
        "size_bytes": len(CLAIM_BYTES),
    }
    if (
        receipt["schema"] != RECEIPT_SCHEMA
        or receipt["version"] != RECEIPT_VERSION
        or receipt["authority"] != AUTHORITY
        or not isinstance(receipt["recorded_at_utc"], str)
        or not isinstance(receipt["host"], dict)
        or receipt["claim"]["sha256"] != claim_identity["sha256"]
        or receipt["claim"]["size_bytes"] != claim_identity["size_bytes"]
        or claim_record != expected_claim
    ):
        raise VerificationError("terminal receipt root differs")
    campaign = _keys(
        receipt["campaign"],
        {"campaign_root", "classification", "run_name"},
        context="terminal campaign",
    )
    if (
        campaign["campaign_root"] != CAMPAIGN_ROOT_TEXT
        or campaign["classification"] != "compile-only-waferqeq-target-compile"
        or campaign["run_name"] != "run-001"
    ):
        raise VerificationError("terminal campaign differs")
    _validate_recorded_time(receipt["recorded_at_utc"])
    _validate_host(receipt["host"])
    _validate_diagnostics(receipt["diagnostics"], complete=False)
    tmpdir_stable = _validate_environment(receipt["environment"], complete=False)
    plan_record = _keys(
        receipt["plan"],
        {"identity", "schema", "state"},
        context="terminal plan",
    )
    if plan_record["identity"] is None:
        if plan_record["schema"] is not None or plan_record["state"] is not None:
            raise VerificationError("terminal absent plan projection differs")
    else:
        recorded_plan = _identity_projection(
            plan_record["identity"], context="terminal plan identity"
        )
        if (
            recorded_plan["sha256"] != plan_identity["sha256"]
            or recorded_plan["size_bytes"] != plan_identity["size_bytes"]
            or recorded_plan["mode_octal"] != "0644"
            or recorded_plan["path"] != PLAN_PROTOCOL_PATH_TEXT
            or recorded_plan["resolved_path"] != PLAN_PROTOCOL_PATH_TEXT
            or plan_record["schema"] != PLAN_SCHEMA
            or plan_record["state"] != "prospectively-frozen-before-run-001"
        ):
            raise VerificationError("terminal plan projection differs")
    _validate_terminal_sources(receipt["source"], live_sources)
    _validate_terminal_controls(receipt["controls"])
    _validate_terminal_repository_controls(
        receipt["repository_controls"],
        closure_builder_identity=closure_builder_identity,
        closure_schema_identity=closure_schema_identity,
        seal_manifest_schema_identity=seal_manifest_schema_identity,
        launcher_identity=launcher_identity,
        readiness_identity=readiness_identity,
        runner_identity=runner_identity,
        verifier_identity=verifier_identity,
    )
    _validate_launcher_custody(
        receipt["launcher_custody"],
        controls=receipt["controls"],
        monitor=receipt["exclusivity"]["monitor"],
        tmpdir_stable=tmpdir_stable,
        complete=False,
    )
    if receipt["git"] is not None:
        _validate_git(
            receipt["git"],
            closure_builder_sha256=str(closure_builder_identity["sha256"]),
            closure_schema_sha256=str(closure_schema_identity["sha256"]),
            seal_manifest_schema_sha256=str(
                seal_manifest_schema_identity["sha256"]
            ),
            launcher_sha256=str(launcher_identity["sha256"]),
            plan_sha256=str(plan_identity["sha256"]),
            readiness_sha256=str(readiness_identity["sha256"]),
            runner_sha256=str(runner_identity["sha256"]),
            verifier_sha256=str(verifier_identity["sha256"]),
        )
    lock_record = _validate_partial_exclusivity(receipt["exclusivity"])
    _validate_readiness(receipt["readiness"], lock_record=lock_record)
    output = (
        None if receipt["output"] is None else _validate_output_any(receipt["output"])
    )
    execution = _keys(
        receipt["execution"],
        {
            "compile",
            "compiler_invocations",
            "runtime_launches",
            "simulator_launches",
            "version_probe",
            "version_probe_invocations",
            "wse_launches",
        },
        context="terminal execution",
    )
    if (
        execution["runtime_launches"] != 0
        or execution["simulator_launches"] != 0
        or execution["wse_launches"] != 0
        or execution["version_probe_invocations"] not in (0, 1)
        or execution["compiler_invocations"] not in (0, 1)
        or execution["compiler_invocations"] > execution["version_probe_invocations"]
        or (execution["version_probe"] is None)
        is not (execution["version_probe_invocations"] == 0)
        or (execution["compile"] is None)
        is not (execution["compiler_invocations"] == 0)
    ):
        raise VerificationError("terminal execution counts differ")
    work = f"{CAMPAIGN_ROOT_TEXT}/source"
    version_process = None
    if execution["version_probe"] is not None:
        version_process = _process_any(
            execution["version_probe"],
            context="terminal version probe",
            expected_argv=[VERSION_PROBE_EXECUTION_PATH, "--version"],
            expected_cwd=work,
        )
    compile_process = None
    if execution["compile"] is not None:
        compile_process = _process_any(
            execution["compile"],
            context="terminal compiler",
            expected_argv=COMPILE_ARGV,
            expected_cwd=work,
        )
    outcome = _keys(
        receipt["outcome"],
        {
            "advances_to_f0",
            "compiler_observation_recorded",
            "eligible_for_f0_closure",
            "output_custody_recorded",
            "target_compile_established",
            "interpretation",
            "reason_codes",
            "status",
        },
        context="terminal outcome",
    )
    reasons = outcome["reason_codes"]
    if (
        outcome["status"] != "invocation-failed-retained"
        or outcome["compiler_observation_recorded"] is not False
        or outcome["eligible_for_f0_closure"] is not False
        or outcome["output_custody_recorded"] is not False
        or outcome["target_compile_established"] is not False
        or outcome["advances_to_f0"] is not False
        or outcome["interpretation"] != FAILURE_OUTCOME_INTERPRETATION
        or not isinstance(reasons, list)
        or len(reasons) != 1
        or not isinstance(reasons[0], str)
        or re.fullmatch(r"[a-z0-9][a-z0-9-]{0,127}", reasons[0]) is None
        or reasons[0] == "compiler-rejected-waferqeq-target"
    ):
        raise VerificationError("terminal failure outcome differs")
    errors = receipt["errors"]
    if reasons[0] == "compiled-output-invalid":
        if errors != []:
            raise VerificationError("terminal output failure errors differ")
    elif (
        not isinstance(errors, list)
        or len(errors) != 1
        or not isinstance(errors[0], dict)
        or set(errors[0]) != {"code", "message", "step"}
        or errors[0]["code"] != reasons[0]
        or not isinstance(errors[0]["message"], str)
        or not isinstance(errors[0]["step"], str)
    ):
        raise VerificationError("terminal failure error binding differs")
    error_record = None if errors == [] else errors[0]
    _validate_terminal_reason_stage(
        receipt,
        execution,
        version_process,
        compile_process,
        output,
        reasons[0],
        error_record,
    )
    if same_host:
        if receipt_path.resolve(strict=True) != (CAMPAIGN_ROOT / RECEIPT_NAME).resolve(
            strict=True
        ):
            raise VerificationError("same-host terminal campaign path differs")
        if receipt["controls"]["before"] is not None:
            _same_host_control_checks()
        if receipt["git"] is not None:
            _same_host_git(receipt["git"])
        if _same_uid_relevant_processes():
            raise VerificationError(
                "same-host compiler/simulator process remains after terminal failure"
            )
    return {
        "advances_to_f0": False,
        "authority": AUTHORITY,
        "compiler_observation_authenticated": False,
        "eligible_for_f0_closure": False,
        "output_custody_authenticated": False,
        "target_compile_established": False,
        "offline_nonadvancing": not same_host,
        "receipt_sha256": receipt_identity["sha256"],
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": [] if same_host else None,
        "schema": RESULT_SCHEMA,
        "sidecar_sha256": sidecar_identity["sha256"],
        "status": "verified-invocation-failed-retained",
        "version": RESULT_VERSION,
    }


def verify_receipt_artifacts(
    receipt_path: Path,
    sidecar_path: Path | None = None,
    *,
    same_host: bool = False,
) -> dict[str, object]:
    """Verify every canonical terminal outcome without widening authority."""

    if not isinstance(same_host, bool):
        raise TypeError("same_host must be bool")
    raw, _ = _read_identity(
        receipt_path, maximum=64 * 1024 * 1024, expected_mode="0600"
    )
    receipt = _strict_json(raw, context="receipt dispatch")
    outcome = receipt.get("outcome")
    if isinstance(outcome, dict) and (
        outcome.get("status") == "invocation-failed-retained"
        and outcome.get("reason_codes") == ["terminal-assembly-failed"]
    ):
        return _verify_emergency_failure(
            receipt_path,
            sidecar_path,
            same_host=same_host,
        )
    if isinstance(outcome, dict) and (
        outcome.get("status") == "exact-waferqeq-target-compile-recorded"
        or (
            outcome.get("status") == "verified-retained-target-compile-failure"
            and outcome.get("reason_codes") == ["compiler-rejected-waferqeq-target"]
        )
    ):
        return _verify_complete_receipt(receipt_path, sidecar_path, same_host=same_host)
    return _verify_terminal_failure(receipt_path, sidecar_path, same_host=same_host)


def _is_exact_compatible_verification(
    result: object,
    *,
    same_host: bool,
) -> bool:
    """Recognize only the frozen positive verifier result envelope."""

    expected_keys = {
        "advances_to_f0",
        "authority",
        "compiler_observation_authenticated",
        "eligible_for_f0_closure",
        "output_custody_authenticated",
        "target_compile_established",
        "offline_nonadvancing",
        "receipt_sha256",
        "same_host_checks_performed",
        "same_host_relevant_processes",
        "schema",
        "sidecar_sha256",
        "status",
        "version",
    }
    return (
        isinstance(result, dict)
        and set(result) == expected_keys
        and result["advances_to_f0"] is False
        and result["authority"] == AUTHORITY
        and result["compiler_observation_authenticated"] is True
        and result["eligible_for_f0_closure"] is True
        and result["output_custody_authenticated"] is True
        and result["target_compile_established"] is False
        and result["offline_nonadvancing"] is (not same_host)
        and isinstance(result["receipt_sha256"], str)
        and re.fullmatch(r"[0-9a-f]{64}", result["receipt_sha256"]) is not None
        and result["same_host_checks_performed"] is same_host
        and result["same_host_relevant_processes"] == ([] if same_host else None)
        and result["schema"] == RESULT_SCHEMA
        and isinstance(result["sidecar_sha256"], str)
        and re.fullmatch(r"[0-9a-f]{64}", result["sidecar_sha256"]) is not None
        and result["status"] == RECORDED_VERIFICATION_STATUS
        and result["version"] == RESULT_VERSION
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Verify a retained D0R5 target compile receipt. By default, "
            "every structurally verified terminal outcome exits 0."
        )
    )
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--sidecar", type=Path)
    parser.add_argument("--same-host", action="store_true")
    parser.add_argument(
        "--require-compatible",
        action="store_true",
        help=(
            "exit 0 only for the exact verified compatible outcome; verified "
            "compiler rejection and terminal failure JSON is still printed but "
            "exits 1"
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    result = verify_receipt_artifacts(
        arguments.receipt,
        arguments.sidecar,
        same_host=arguments.same_host,
    )
    print(canonical_json_bytes(result).decode("ascii"))
    if arguments.require_compatible and not _is_exact_compatible_verification(
        result,
        same_host=arguments.same_host,
    ):
        return 1
    return 0


SDK_DIRECTORY_TEXT: Final = "/home/ubuntu/software/cerebras/sdk/cs_sdk"
SDK_DIRECTORY: Final = Path(SDK_DIRECTORY_TEXT)
CSLC_PATH: Final = SDK_DIRECTORY / "cslc"
SIF_PATH_TEXT: Final = (
    f"{SDK_DIRECTORY_TEXT}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
SIF_PATH: Final = Path(SIF_PATH_TEXT)
APPTAINER_PATH_TEXT: Final = "/usr/bin/apptainer"
APPTAINER_PATH: Final = Path(APPTAINER_PATH_TEXT)
SDK_DEBUG_SHELL_PATH_TEXT: Final = f"{SDK_DIRECTORY_TEXT}/sdk_debug_shell"
SDK_DEBUG_SHELL_PATH: Final = Path(SDK_DEBUG_SHELL_PATH_TEXT)
IN_SIF_SDK_DEBUG_SHELL_PATH_TEXT: Final = "/cbcore/bin/sdk_debug_shell"
IN_SIF_PYTHON_EXECUTABLE_TEXT: Final = (
    "/cb/toolchains/buildroot/buildroot-all/main/"
    "202601080020-115-9c2a6e07/monolith/"
    "rootfs-x86_64/usr/bin/python3.11"
)
SINGULARITY_PATH_TEXT: Final = "/usr/bin/singularity"
SINGULARITY_PATH: Final = Path(SINGULARITY_PATH_TEXT)
HOST_GIT_PATH_TEXT: Final = "/usr/bin/git"
HOST_PYTHON_PATH_TEXT: Final = "/usr/bin/python3"
HOST_PYTHON_PATH: Final = Path(HOST_PYTHON_PATH_TEXT)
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
CONTROL_SPECS: Final = tuple(
    sorted(
        (
            {
                "mode_octal": "0755",
                "path": "/usr/bin/apptainer",
                "resolved_path": "/usr/bin/apptainer",
                "role": "apptainer",
                "sha256": "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583",
                "size_bytes": 47_876_784,
            },
            {
                "mode_octal": "0755",
                "path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python",
                "resolved_path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python",
                "role": "cs_python",
                "sha256": "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6",
                "size_bytes": 881,
            },
            {
                "mode_octal": "0755",
                "path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
                "resolved_path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
                "role": "cslc",
                "sha256": "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3",
                "size_bytes": 413,
            },
            {
                "mode_octal": "0755",
                "path": "/usr/bin/bash",
                "resolved_path": "/usr/bin/bash",
                "role": "host_bash",
                "sha256": "bc5945feb8bd26203ebfafea5ce1878bb2e32cb8fb50ab7ae395cfb1e1aaaef1",
                "size_bytes": 1_446_024,
            },
            {
                "mode_octal": "0755",
                "path": "/usr/bin/dirname",
                "resolved_path": "/usr/bin/dirname",
                "role": "host_dirname",
                "sha256": "5ed2ac7b191a3457d47a1c718397b819b04754174176c7cdd3c92faadab08055",
                "size_bytes": 35_208,
            },
            {
                "mode_octal": "0755",
                "path": "/usr/bin/env",
                "resolved_path": "/usr/bin/env",
                "role": "host_env",
                "sha256": "0aefff8f912fb75716c5d4de3b6acde93edbe8fa280fc8ee895c1226d3e373ef",
                "size_bytes": 48_072,
            },
            {
                "mode_octal": "0755",
                "path": "/usr/bin/git",
                "resolved_path": "/usr/bin/git",
                "role": "host_git",
                "sha256": "2a8c18fbf43da9f692d75474c72bea9dfd796c260b0f3dfe456376abc3bbd668",
                "size_bytes": 4_066_232,
            },
            {
                "link_text": "python3.12",
                "mode_octal": "0755",
                "path": "/usr/bin/python3",
                "resolved_path": "/usr/bin/python3.12",
                "role": "host_python",
                "sha256": "1643dacd9feaedc58f3cc581e4d22577dfe25c09b10282936186ccf0f2e61118",
                "size_bytes": 8_020_928,
            },
            {
                "mode_octal": "0755",
                "path": "/usr/bin/realpath",
                "resolved_path": "/usr/bin/realpath",
                "role": "host_realpath",
                "sha256": "8f0b843ce0f8ce437dfe78672ffd064cb238551b2ebbf5b8559a7adaaf0e3ef0",
                "size_bytes": 43_432,
            },
            {
                "mode_octal": "0755",
                "path": "/usr/bin/tr",
                "resolved_path": "/usr/bin/tr",
                "role": "host_tr",
                "sha256": "ce32eb4705821ce89dbf770d1287959f58c452142350862637f09a8aed473213",
                "size_bytes": 47_624,
            },
            {
                "mode_octal": "0755",
                "path": "/usr/bin/tmux",
                "resolved_path": "/usr/bin/tmux",
                "role": "host_tmux",
                "sha256": "034b15c64035f783d43862f2775eb4828f61571ca62c8199796000b97d556ecd",
                "size_bytes": 1_102_608,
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
                "sha256": "2e9df78a57195087745d02dd4df6ca8880976fa4634ed23ad358544643312e35",
                "size_bytes": 117_616,
            },
            {
                "mode_octal": "0755",
                "path": "/python/python-x86_64/bin/python",
                "resolved_path": (
                    "/cb/toolchains/buildroot/buildroot-all/main/"
                    "202601080020-115-9c2a6e07/monolith/"
                    "rootfs-x86_64/usr/bin/python3.11"
                ),
                "role": "in_sif_python",
                "sha256": "39803b35bcbcc580b50c12f32341a4fd61f0c389fa071f00a04c53d4f68773f7",
                "size_bytes": 28_448,
            },
            {
                "mode_octal": "0755",
                "path": ("/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk_debug_shell"),
                "resolved_path": (
                    "/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk_debug_shell"
                ),
                "role": "sdk_debug_shell",
                "sha256": "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9",
                "size_bytes": 2_054,
            },
            {
                "mode_octal": "0755",
                "path": (
                    "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
                    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
                ),
                "resolved_path": (
                    "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
                    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
                ),
                "role": "sdk_sif",
                "sha256": "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a",
                "size_bytes": 3_456_897_024,
            },
            {
                "link_text": "apptainer",
                "mode_octal": "0755",
                "path": "/usr/bin/singularity",
                "resolved_path": "/usr/bin/apptainer",
                "role": "singularity_alias",
                "sha256": "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583",
                "size_bytes": 47_876_784,
            },
            {
                "mode_octal": "0755",
                "path": "tools/exp016_cslc_version_probe_v1",
                "resolved_path": (
                    "/home/ubuntu/wafer-qeq-d0r5-target-source-v1/"
                    "tools/exp016_cslc_version_probe_v1"
                ),
                "role": "version_probe",
                "sha256": "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd",
                "size_bytes": 456,
            },
            {
                "mode_octal": "0755",
                "path": "/usr/bin/dash",
                "resolved_path": "/usr/bin/dash",
                "role": "version_probe_interpreter",
                "sha256": "86d31f6fb799e91fa21bad341484564510ca287703a16e9e46c53338776f4f42",
                "size_bytes": 129_784,
            },
        ),
        key=lambda record: str(record["role"]),
    )
)
LINKED_CONTROL_ROLES: Final = frozenset(
    str(record["role"]) for record in CONTROL_SPECS if "link_text" in record
)
G1L_EXTERNAL_TCB_SHA256: Final = (
    "512fcae9e125e39713d09d633477b26a6cc539f04cdeda90c9dd1efb7bf58f2b"
)
CONTROL_PROVENANCE: Final = {
    str(record["role"]): (
        "qualified-g1l-logical"
        if str(record["role"]).startswith("in_sif_")
        else "continuity-only"
        if record["role"] == "cs_python"
        else "live-host-file"
    )
    for record in CONTROL_SPECS
}
SDK_SHADOW_NAMES: Final = ("bash", "dirname", "realpath", "singularity", "tr")
TARGET_ENVIRONMENT_LITERAL: Final = {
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
TARGET_ENVIRONMENT_SHA256: Final = hashlib.sha256(
    json.dumps(
        TARGET_ENVIRONMENT_LITERAL,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
).hexdigest()
RUNNER_STARTUP_ENVIRONMENT: Final = {
    "HOME": "/home/ubuntu",
    "LANG": "C",
    "LC_ALL": "C",
    "LOGNAME": "ubuntu",
    "PATH": "/usr/bin:/bin",
    "TZ": "UTC",
    "USER": "ubuntu",
}
RUNNER_STARTUP_ENVIRONMENT_SHA256: Final = hashlib.sha256(
    json.dumps(
        RUNNER_STARTUP_ENVIRONMENT,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
).hexdigest()
UMASK_POLICY: Final = {
    "child_process_umask_octal": "0077",
    "group_other_write_masked": True,
    "launcher_sets_before_chdir_and_execve": True,
    "post_compile_permission_normalization": False,
    "required_octal": "0077",
    "runner_validates_before_lock_readiness_and_claim": True,
    "umask_not_environment_encoded": True,
}
ABSENT_ENVIRONMENT_VARIABLES: Final = (
    "BASHOPTS",
    "BASH_ENV",
    "CSL_IMPORT_PATH",
    "ENV",
    "IMPORT_PATH",
    "SHELLOPTS",
)
ENVIRONMENT_POLICY: Final = {
    "absent_variables": list(ABSENT_ENVIRONMENT_VARIABLES),
    "empty_bind_behavior": {
        "apptainer_version": "1.5.1",
        "parser": "ParseBindPath",
        "standalone_empty_bind_is_skipped": True,
    },
    "literal": dict(TARGET_ENVIRONMENT_LITERAL),
    "runner_startup": {
        "literal": dict(RUNNER_STARTUP_ENVIRONMENT),
        "sha256": RUNNER_STARTUP_ENVIRONMENT_SHA256,
    },
    "sha256": TARGET_ENVIRONMENT_SHA256,
    "tmpdir": {
        "empty_before_compile": True,
        "post_inventory_retained": True,
        "structural_identity_stable": True,
    },
    "umask": dict(UMASK_POLICY),
}
SDK_DEBUG_SHELL_COMPILE_EXEC_STATES: Final = (
    (
        "in-sif-env",
        "/usr/bin/env",
        (
            "/usr/bin/env",
            "python",
            IN_SIF_SDK_DEBUG_SHELL_PATH_TEXT,
            "compile",
            *COMPILE_ARGV[1:],
        ),
    ),
    (
        "in-sif-python",
        IN_SIF_PYTHON_EXECUTABLE_TEXT,
        (
            "python",
            IN_SIF_SDK_DEBUG_SHELL_PATH_TEXT,
            "compile",
            *COMPILE_ARGV[1:],
        ),
    ),
)
REQUIRED_SDK_DEBUG_SHELL_EXEC_STATE: Final = "in-sif-python"
TRANSPORT_SOCKET_PATH_TEXT: Final = (
    "/home/ubuntu/wafer-qeq-evidence/d0r5-target-run001-v1.tmux.sock"
)
TRANSPORT_SESSION_NAME: Final = "waferqeq-d0r5-target-run001-v1"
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
    f"{EXPECTED_REPOSITORY_ROOT_TEXT}/{LAUNCHER_RELATIVE_PATH}"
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
LAUNCHER_CUSTODY_POLICY: Final = {
    "control_provenance": dict(CONTROL_PROVENANCE),
    "g1l_external_tcb_sha256": G1L_EXTERNAL_TCB_SHA256,
    "sdk_debug_shell_compile_exec_states": [
        {
            "argv": list(argv),
            "executable": executable,
            "name": name,
        }
        for name, executable, argv in SDK_DEBUG_SHELL_COMPILE_EXEC_STATES
    ],
    "sdk_debug_shell_compile_descendant_required": True,
    "sdk_debug_shell_required_exec_state": REQUIRED_SDK_DEBUG_SHELL_EXEC_STATE,
    "sdk_debug_shell_runtime_modes_forbidden": ["run"],
    "sdk_directory_full_fingerprint_before_after": True,
    "sdk_directory_group_other_writable_forbidden": True,
    "sdk_directory_mode_octal": "0755",
    "sdk_shadow_names_forbidden": list(SDK_SHADOW_NAMES),
    "singularity_path_resolution": SINGULARITY_PATH_TEXT,
    "sole_sdk_sif": SIF_PATH_TEXT,
    "transport": dict(TRANSPORT_POLICY),
}
READINESS_SCHEMA: Final = "waferqeq.exp016.d0r2-sdk-readiness.v1"
READINESS_AUTHORITY: Final = {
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
READINESS_ZERO_LAUNCH_COUNTS: Final = {
    "child_process": 0,
    "compiler": 0,
    "runtime": 0,
    "simulator": 0,
    "version_probe": 0,
    "wse": 0,
}
SDK_READINESS_POLICY: Final = {
    "acquire_before_claim": True,
    "module_path": "tools/exp016_d0r2_sdk_readiness.py",
    "qualified_required": True,
    "record_authority": dict(READINESS_AUTHORITY),
    "same_lock_through_postflight": True,
    "scan_count": 2,
    "schema": READINESS_SCHEMA,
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
    "launch_counts": dict(READINESS_ZERO_LAUNCH_COUNTS),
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
D0R4_V2_PREDECESSOR: Final = {
    "advances_to_f0": False,
    "attempt_consumed": True,
    "campaign_root": (
        "/home/ubuntu/wafer-qeq-evidence/"
        "exp016-d0r4-target-compile-v2/run-001"
    ),
    "claim_sha256": (
        "a7f21de0bbcb0f6f1f17f978c8aee633f1d73e643499c80f80cabc29e1495f8b"
    ),
    "compile_exit_status": 0,
    "compile_stderr_sha256": (
        "8da2568ac7a639f85cb56a1017763713ea71fcd16137f8c3a196bffde50de989"
    ),
    "compile_stdout_sha256": (
        "09ea10131370a65bfac3f57c399e17c6b8aeaee4c19fdaf2aed4434db1b6a64e"
    ),
    "compiler_invocations": 1,
    "compiler_observation_recorded": False,
    "error_code": "file-writable-by-others",
    "error_path": (
        "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/"
        "run-001/source/out/out.json"
    ),
    "error_step": "identity",
    "original_target_compile_closure_available": False,
    "failure_repair_closure_available": True,
    "failure_repair_closure_nonadvancing": True,
    "failure_repair_closure_schema": (
        "waferqeq.experiment016.d0r4-v2-failure-closure-repair.v1"
    ),
    "failure_repair_closure_status": (
        "closed-quarantined-d0r4-v2-failure-only"
    ),
    "failure_repair_source_commit": (
        "3fe3cf7385a0a6e066465144ebb939e0a34ac5a9"
    ),
    "failure_repair_source_tree": (
        "b7ed301c2d99127d7480c813cdeaf50697cd86ce"
    ),
    "failure_repair_source_tag": (
        "private-d0r4-exp016-failure-closure-repair-v1"
    ),
    "failure_repair_source_tag_object": (
        "3bd76a989b427cbab166c8e1f2ba3d714c3f5945"
    ),
    "failure_repair_offline_verification_sha256": (
        "43f803fe3d67ff4cef68be84b105ba1309335dedf8134f292592e3c8deebfcab"
    ),
    "failure_repair_offline_verification_size_bytes": 2_799,
    "failure_repair_same_host_verification_sha256": (
        "ce5a315af03f40c0f142824528e3f033ed606596051e6c51cb99d5f8bc06e983"
    ),
    "failure_repair_same_host_verification_size_bytes": 3_158,
    "failure_recovery_seal_archive_sha256": (
        "0d8f0e5ccef902dc69bd75dd4f8e89b846960169a78fef27bc71adc33fa10138"
    ),
    "failure_recovery_seal_archive_size_bytes": 1_853_440,
    "failure_recovery_seal_manifest_sha256": (
        "5dacf68a0907293c82feb495be3c77453d72352cef0f7b158616d949ba9bd99e"
    ),
    "failure_recovery_seal_manifest_size_bytes": 46_523,
    "failure_repair_closure_sha256": (
        "52921363dac44cfe23e64aed67d8307139549d8b904b904de766ce6c9bae8b9c"
    ),
    "failure_repair_closure_size_bytes": 4_689,
    "failure_repair_closure_sidecar_sha256": (
        "6578416cafe94eaebe97d49a8694027a115a5fedec3a91e4251714bdaf164e07"
    ),
    "failure_repair_closure_sidecar_size_bytes": 135,
    "failure_recovery_evidence_available": True,
    "failure_recovery_evidence_nonadvancing": True,
    "failure_recovery_evidence_status": (
        "verified-complete-d0r4-v2-failure-recovery-evidence-custody"
    ),
    "failure_recovery_evidence_commit": (
        "5225f6a0ca9e97c62104cd17799a370d97510987"
    ),
    "failure_recovery_evidence_tree": (
        "5cc17a0d313efc7ab1f2a9d85475f6a62b79b1ff"
    ),
    "failure_recovery_evidence_tag": (
        "private-d0r4-exp016-failure-recovery-evidence-v1"
    ),
    "failure_recovery_evidence_tag_object": (
        "b8fff54bf3d3eb2c294027e18cca8d48aaebb322"
    ),
    "failure_recovery_evidence_bundle_sha256": (
        "20e00e592a3cead7502aefbaea324bc9fa03ba77a13a6a33e426e5d5cef0b52f"
    ),
    "failure_recovery_evidence_bundle_size_bytes": 3_255_031,
    "failure_recovery_evidence_custody_sha256": (
        "050e9820d065b2295152c146d32fe4d7ddfa659f16f38349e1c727a38ff6dda3"
    ),
    "failure_recovery_evidence_custody_size_bytes": 5_871,
    "failure_recovery_evidence_artifact_manifest_sha256": (
        "c7f4669244d9e0c840c7aea02e3863d2ce1f41de9883c2e989756bc46b4ce4b0"
    ),
    "failure_recovery_evidence_artifact_manifest_size_bytes": 991,
    "failure_recovery_evidence_schema_sha256": (
        "4104186d37ebf8da43f8889d5224567c452a0a191bb5220f1e8610f6a0880750"
    ),
    "failure_recovery_evidence_schema_size_bytes": 6_522,
    "failure_recovery_evidence_verifier_sha256": (
        "dc0a09b081c8598044f8a1a2b57da7a32daa1aaf0191cc040952c0824283aa95"
    ),
    "failure_recovery_evidence_verifier_size_bytes": 75_210,
    "failure_recovery_evidence_test_sha256": (
        "8e8b31538bb7718b77b345bda5a9367be437da354513b33148bfbd235860e172"
    ),
    "failure_recovery_evidence_test_size_bytes": 41_463,
    "fresh_d0r5_approval_required": True,
    "frozen_closure_builder_sha256": (
        "84be027d686fae13cfcaa8ede8586c74602ef0c3d26e469f838ce27a01affcb8"
    ),
    "frozen_verifier_rejection": (
        "terminal reason does not match recorded stage"
    ),
    "frozen_verifier_sha256": (
        "34abcdb535e74f2bebafe08d164197c61f7f1aed67e8f03022f7b8c7242e6924"
    ),
    "launch_counts": {"runtime": 0, "simulator": 0, "wse": 0},
    "output_custody_recorded": False,
    "plan_sha256": (
        "a8d264bb9022c5b87e1b2bd9617bcc74262fdef9a77635d11a449a410c7d6b1d"
    ),
    "quarantine_inventory_sha256": (
        "669dc0b39484106caf3e452b7509ed1565e6453c09c12ef15c071dac08cbd4dd"
    ),
    "quarantine_tar_sha256": (
        "f8a11b521addee2fb423b15a4e98de803bf14cb4515e51c243034d4269599350"
    ),
    "receipt_sha256": (
        "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3"
    ),
    "receipt_sidecar_sha256": (
        "73a96b21f865e5e9393434743ebd17d6b77dd31b140ef1c23fa95017b0b38af3"
    ),
    "rerun_authorized": False,
    "source_bundle_sha256": (
        "44eeaae331e86d991afdfbe2cf77b8ed2e108fb167708c9c650a168b84ce4b6c"
    ),
    "source_commit": "6505b9e32a3d93d36a2d0bf220ff047d4af10a34",
    "source_tag": "private-d0r4-exp016-target-source-v2",
    "source_tag_object": "f38d09275ea9faabf38bad6df7d98d1f23a13b2c",
    "source_tree": "d5fb587196f57ddd5c1d1d6b9f9cb8b9b92f8124",
    "status": "invocation-failed-retained",
    "target_compile_established": False,
    "version_probe_invocations": 1,
}
D0R3_PREDECESSOR: Final = {
    "advances_to_target_compile": False,
    "artifact_manifest_sha256": "416ca607f1506c478d81a941645ffe887083334dbe2961a8a4b65410d6be875e",
    "closure_sha256": "c40a392de53c3abc3da343d4264914d7e52a9224fddd22f1397d1dd0bed6cd40",
    "compatibility_established": True,
    "compiler_exit_status": 0,
    "custody_sha256": "0a7c22f53da139c800611f627922b1eff5e67ccb298409760a291362022db228",
    "evidence_commit": "632cdd60a89e8d812e2339b59829ee96f0ca001e",
    "evidence_tag": "private-d0r3-exp016-compat-evidence-v1",
    "evidence_tag_object": "df6f37be99040540f4aea8df01b550399e41cd44",
    "evidence_tree": "b753b182f016718304c22ea1749752dece1b3d8e",
    "formal_status": "generic-toolchain-syntax-compatible",
    "launch_counts": {"runtime": 0, "simulator": 0, "wse": 0},
    "nonadvancing": True,
    "offline_verification_sha256": "1354dccdf9f2c3283179cdf0bb2554f40d16d179c2b5737de9ef4722b851cdd4",
    "output_tree_sha256": "c0429f6a932f426f7e7a82397c7ff2d8eaedf573b3c347c229a48db1ad013bdd",
    "qualifying": True,
    "receipt_sha256": "3ff680ff0880dc681aea642bef2f9f41050973249baf281aea6da204bede6fca",
    "receipt_sidecar_sha256": "859f05b0dacf64911b99a8a4efb3a6e9f0efcaf46520c1fba69ea1452756bbb9",
    "same_host_verification_sha256": "4029514a13615c9c0bb99af9a0ce552a23f8feab3629bdfd9ec2ac229d824651",
    "sealed_archive_sha256": "e4514c3a8866f4f61b5a5feb4a2acc3adbb644ea8cc23fbb92d5b705c5cd1fc1",
    "source_bundle_sha256": "4118772e1fb2205233d2c208db2f4c438ba0de8b533c292347aa7f00e6b474e4",
    "source_commit": "8e870e16eb46ba2b476e19769ecaebf61754baae",
    "source_tag": "private-d0r3-exp016-compat-source-v1",
    "source_tag_object": "45508a4d90eab5cc6bfd3444ba11289f82680126",
    "source_tree": "54d98f86bc632ce5077037640037be4f8fda4758",
}
LAST_COMPLETED_STAGES: Final = (
    "attempt-created",
    "lock-acquired",
    "pre-census-complete",
    "monitor-started",
    "environment-clean",
    "plan-loaded",
    "source-controls-captured",
    "git-custody-complete",
    "workspace-prepared",
    "environment-prepared",
    "version-probe-complete",
    "compile-complete",
    "output-captured",
    "post-controls-captured",
    "monitor-stopped",
    "post-census-complete",
    "lock-release-complete",
)


if __name__ == "__main__":
    raise SystemExit(main())
