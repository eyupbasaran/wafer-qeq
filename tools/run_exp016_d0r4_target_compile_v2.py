"""One-shot, compile-only SDK 2.10/WSE-3 target compile probe.

The probe compiles only the exact repaired 3x1 WaferQEq target under
``experiments/016_generic_csl_backend/d0r4_target_v2/package``.  It never constructs
an SDK runtime and never launches Fabric Simulator or a physical WSE.

``attempt.claim`` is an irreversible O_EXCL tombstone.  Once it exists,
``run-001`` is consumed on every outcome, including interruption.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import importlib
import json
import os
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Final, Protocol

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
EXPECTED_REPOSITORY_ROOT_TEXT: Final = "/home/ubuntu/wafer-qeq-d0r4-target-source-v2"
EXPECTED_REPOSITORY_ROOT: Final = Path(EXPECTED_REPOSITORY_ROOT_TEXT)
VERSION_PROBE_EXECUTION_PATH: Final = (
    f"{EXPECTED_REPOSITORY_ROOT_TEXT}/tools/exp016_cslc_version_probe_v1"
)
PLAN_PATH: Final = (
    REPOSITORY_ROOT / "provenance/d0r4/exp016-d0r4-target-compile-plan-v2.json"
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
    "compile-request.json": {
        "sha256": "79d507027842d9da1b563fdff8a4e7538b10a4028fd15cdbb8754d6a0bfb937d",
        "size_bytes": 479,
    },
    "images/rank-0/arena-final-expected.bin": {
        "sha256": "add215ede390a1c48ecfb48cd56d4021f3b95e19c2f422600db32d9756bf57e3",
        "size_bytes": 32,
    },
    "images/rank-0/arena-initial.bin": {
        "sha256": "6bc065abf8e2471c7ed2dd8c56557898c9285f6679c38f32d8c3b58323df8709",
        "size_bytes": 32,
    },
    "images/rank-0/program.bin": {
        "sha256": "7915140f834da686e7cc34170be9e9fe2224c567f1bfdd33ade3ddeffe328a99",
        "size_bytes": 256,
    },
    "images/rank-0/status-final-expected.bin": {
        "sha256": "c497667c8220e6db5d33de6f60c0dc099a593fef63f2459bdaf6a924aa8047b4",
        "size_bytes": 64,
    },
    "images/rank-0/status-validation-expected.bin": {
        "sha256": "bc28ec9efcc27e27ad651ba140c28ba75747de369c155c010e861588a2622167",
        "size_bytes": 64,
    },
    "images/rank-0/trace-final-expected.bin": {
        "sha256": "5f8e73d84c038c849a07b19905effb5194fc4c73b86422e7158fb938dae3784b",
        "size_bytes": 512,
    },
    "images/rank-1/arena-final-expected.bin": {
        "sha256": "78b8227284e579a94514cb7fe55242a855af5faa27ab28f70429023d761e60c9",
        "size_bytes": 32,
    },
    "images/rank-1/arena-initial.bin": {
        "sha256": "90a92c6df502dccf5860be94608dbc421e0ae541fb7840a22caee92c96f26534",
        "size_bytes": 32,
    },
    "images/rank-1/program.bin": {
        "sha256": "9a821f501a92afa1bf9d1a8b14799f091c1550f04d50520a9d6c44a5f8170011",
        "size_bytes": 256,
    },
    "images/rank-1/status-final-expected.bin": {
        "sha256": "29b18220d03afcf01fd22212e4cac14b5d7193b02621672b5d325cb8a590e01b",
        "size_bytes": 64,
    },
    "images/rank-1/status-validation-expected.bin": {
        "sha256": "8a2639bfe3f784d511ce3bc15d1b3895bbc0ff667263db739c5e7ad3346410a5",
        "size_bytes": 64,
    },
    "images/rank-1/trace-final-expected.bin": {
        "sha256": "58f2bb3f32775a6aa28ec6f5040a8ee7d742a01676e36eb44ebafba7080c2ea3",
        "size_bytes": 512,
    },
    "images/rank-2/arena-final-expected.bin": {
        "sha256": "add215ede390a1c48ecfb48cd56d4021f3b95e19c2f422600db32d9756bf57e3",
        "size_bytes": 32,
    },
    "images/rank-2/arena-initial.bin": {
        "sha256": "3c58016b03eaffebcedd8fdd674a65a3b2e34d0a55f5514d15b2c1a7935c8f97",
        "size_bytes": 32,
    },
    "images/rank-2/program.bin": {
        "sha256": "becb721ec1c653554c3dc5e513bb29b9887d944d1d9ecc1f82239d8e53925c3c",
        "size_bytes": 256,
    },
    "images/rank-2/status-final-expected.bin": {
        "sha256": "3a523607a3fa2ff2bd708d47464b630b5fceac75137c83f906f72ebfc66878da",
        "size_bytes": 64,
    },
    "images/rank-2/status-validation-expected.bin": {
        "sha256": "64c36d6fc3bc36f825c73442788b4153d83420919f5744abbc43855942910e57",
        "size_bytes": 64,
    },
    "images/rank-2/trace-final-expected.bin": {
        "sha256": "887875e91472c9ff48e9fa0c5bd37dcaa3671fd88d4b21ddbba112c925798807",
        "size_bytes": 512,
    },
    "layout.csl": {
        "sha256": "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32",
        "size_bytes": 3_095,
    },
    "line-image.json": {
        "sha256": "11abcdcb66679895a77da28b1a34f43b32da7ac6b3f7888dbffbd4df45e8fbe8",
        "size_bytes": 11_329,
    },
    "manifest.json": {
        "sha256": "e7f9e9f6859d9fc6bb57793d70f8e825e7dff26b06bbddd8dd222746adea4050",
        "size_bytes": 4_097,
    },
    "pe.csl": {
        "sha256": "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662",
        "size_bytes": 30_647,
    },
    "third_party/cerebras_allreduce/layout.csl": {
        "sha256": "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3",
        "size_bytes": 2_059,
    },
    "third_party/cerebras_allreduce/LICENSE": {
        "sha256": "c95bae1d1ce0235ecccd3560b772ec1efb97f348a79f0fbe0a634f0c2ccefe2c",
        "size_bytes": 11_358,
    },
    "third_party/cerebras_allreduce/NOTICE": {
        "sha256": "4d11985db5d873fea6df34936daca4e69fa0e57bf10ab4a35e16aba91e7a4448",
        "size_bytes": 503,
    },
    "third_party/cerebras_allreduce/pe.csl": {
        "sha256": "6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb",
        "size_bytes": 39_160,
    },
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

EVIDENCE_ROOT_TEXT: Final = "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2"
EVIDENCE_ROOT: Final = Path(EVIDENCE_ROOT_TEXT)
SHARED_LOCK_PATH_TEXT: Final = "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
SHARED_LOCK_PATH: Final = Path(SHARED_LOCK_PATH_TEXT)
RUN_NAME: Final = "run-001"
CLAIM_NAME: Final = "attempt.claim"
CLAIM_BYTES: Final = b"waferqeq-exp016-d0r4-target-compile-v2-attempt run-001\n"
RECEIPT_NAME: Final = "exp016-d0r4-target-compile-receipt.json"
SIDECAR_NAME: Final = "exp016-d0r4-target-compile-receipt.sha256"
CLAIM_RECOVERY_ATTEMPTS: Final = 3
TERMINAL_PUBLICATION_ATTEMPTS: Final = 3
PLAN_SCHEMA: Final = "waferqeq.exp016.d0r4-target-compile-plan.v2"
PLAN_VERSION: Final = 2
RECEIPT_SCHEMA: Final = "waferqeq.exp016.d0r4-target-compile-receipt.v2"
RECEIPT_VERSION: Final = 2
PRECLAIM_FAILURE_SCHEMA: Final = "waferqeq.exp016.d0r4-preclaim-failure.v1"
CLOSURE_SCHEMA: Final = (
    "waferqeq.experiment016.d0r4-target-compile-closure.v2"
)
CLOSURE_VERSION: Final = 2
CLOSURE_BUILDER_RELATIVE_PATH: Final = (
    "tools/build_exp016_d0r4_target_compile_closure_record_v2.py"
)
CLOSURE_SCHEMA_RELATIVE_PATH: Final = (
    "provenance/d0r4/exp016-d0r4-target-compile-closure-schema-v2.json"
)
SEAL_MANIFEST_SCHEMA_RELATIVE_PATH: Final = (
    "provenance/d0r4/"
    "exp016-d0r4-core-evidence-seal-manifest-schema-v2.json"
)
CLOSURE_OUTPUT_RELATIVE_PATH: Final = (
    "provenance/d0r4/exp016-d0r4-target-compile-v2-run-001-record-v2.json"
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

SDK_DIRECTORY_TEXT: Final = "/home/ubuntu/software/cerebras/sdk/cs_sdk"
CSLC_PATH_TEXT: Final = f"{SDK_DIRECTORY_TEXT}/cslc"
CSLC_PATH: Final = Path(CSLC_PATH_TEXT)
VERSION_PROBE_PATH: Final = REPOSITORY_ROOT / "tools/exp016_cslc_version_probe_v1"
SIF_PATH_TEXT: Final = (
    f"{SDK_DIRECTORY_TEXT}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
SIF_PATH: Final = Path(SIF_PATH_TEXT)
APPTAINER_PATH_TEXT: Final = "/usr/bin/apptainer"
APPTAINER_PATH: Final = Path(APPTAINER_PATH_TEXT)
SDK_DIRECTORY: Final = CSLC_PATH.parent
IN_SIF_SDK_DEBUG_SHELL_PATH_TEXT: Final = "/cbcore/bin/sdk_debug_shell"
IN_SIF_PYTHON_EXECUTABLE_TEXT: Final = (
    "/cb/toolchains/buildroot/buildroot-all/main/"
    "202601080020-115-9c2a6e07/monolith/"
    "rootfs-x86_64/usr/bin/python3.11"
)
_BASE_CONTROL_SPECS: Final = (
    {
        "mode_octal": "0755",
        "path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
        "resolved_path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
        "role": "cslc",
        "sha256": ("e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"),
        "size_bytes": 413,
    },
    {
        "mode_octal": "0755",
        "path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif",
        "role": "sdk_sif",
        "resolved_path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif",
        "sha256": ("4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"),
        "size_bytes": 3_456_897_024,
    },
    {
        "mode_octal": "0755",
        "path": "/usr/bin/apptainer",
        "role": "apptainer",
        "sha256": ("7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"),
        "resolved_path": "/usr/bin/apptainer",
        "size_bytes": 47_876_784,
    },
    {
        "mode_octal": "0755",
        "path": "tools/exp016_cslc_version_probe_v1",
        "role": "version_probe",
        "sha256": ("2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"),
        "size_bytes": 456,
        "resolved_path": "/home/ubuntu/wafer-qeq-d0r4-target-source-v2/tools/exp016_cslc_version_probe_v1",
    },
)
_ADDITIONAL_CONTROL_SPECS: Final = (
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
            "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/"
            "bin/cslc-driver"
        ),
        "resolved_path": (
            "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/"
            "bin/cslc-driver"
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
        "path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk_debug_shell",
        "resolved_path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk_debug_shell",
        "role": "sdk_debug_shell",
        "sha256": "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9",
        "size_bytes": 2_054,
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
        "path": "/usr/bin/dash",
        "resolved_path": "/usr/bin/dash",
        "role": "version_probe_interpreter",
        "sha256": "86d31f6fb799e91fa21bad341484564510ca287703a16e9e46c53338776f4f42",
        "size_bytes": 129_784,
    },
)
CONTROL_SPECS: Final = tuple(
    sorted(
        (*_BASE_CONTROL_SPECS, *_ADDITIONAL_CONTROL_SPECS),
        key=lambda record: str(record["role"]),
    )
)
LINKED_CONTROL_ROLES: Final = frozenset(
    str(record["role"]) for record in CONTROL_SPECS if "link_text" in record
)
SDK_DEBUG_SHELL_PATH_TEXT: Final = f"{SDK_DIRECTORY_TEXT}/sdk_debug_shell"
SDK_DEBUG_SHELL_PATH: Final = Path(SDK_DEBUG_SHELL_PATH_TEXT)
SINGULARITY_PATH_TEXT: Final = "/usr/bin/singularity"
SINGULARITY_PATH: Final = Path(SINGULARITY_PATH_TEXT)
HOST_GIT_PATH_TEXT: Final = "/usr/bin/git"
HOST_PYTHON_PATH_TEXT: Final = "/usr/bin/python3"
HOST_PYTHON_PATH: Final = Path(HOST_PYTHON_PATH_TEXT)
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
COMPILE_ARGV: Final = (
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
)
DOCUMENTED_COMMAND: Final = " ".join(COMPILE_ARGV)
VERSION_ARGV: Final = (VERSION_PROBE_EXECUTION_PATH, "--version")
EXPECTED_VERSION_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"
TARGET_CAMPAIGN_ROOT: Final = EVIDENCE_ROOT / RUN_NAME
TARGET_CAMPAIGN_ROOT_TEXT: Final = f"{EVIDENCE_ROOT_TEXT}/{RUN_NAME}"
TARGET_ENVIRONMENT_LITERAL: Final = {
    "APPTAINER_CACHEDIR": f"{TARGET_CAMPAIGN_ROOT_TEXT}/apptainer-cache",
    "APPTAINER_TMPDIR": f"{TARGET_CAMPAIGN_ROOT_TEXT}/apptainer-tmp",
    "CEREBRAS_INSTALL_PATH": SDK_DIRECTORY_TEXT,
    "HOME": f"{TARGET_CAMPAIGN_ROOT_TEXT}/home",
    "LANG": "C",
    "LC_ALL": "C",
    "PATH": f"{SDK_DIRECTORY_TEXT}:/usr/bin:/bin",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONHASHSEED": "0",
    "PYTHONNOUSERSITE": "1",
    "TMPDIR": f"{TARGET_CAMPAIGN_ROOT_TEXT}/tmp",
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
    f"{EXPECTED_REPOSITORY_ROOT_TEXT}/tools/"
    "launch_exp016_d0r4_target_run001_v2.py"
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
    "output_path": CLOSURE_OUTPUT_RELATIVE_PATH,
    "positive_advances_to_f0": True,
    "required_verification_modes": ["offline", "same-host"],
    "schema": CLOSURE_SCHEMA,
    "schema_path": CLOSURE_SCHEMA_RELATIVE_PATH,
    "successful_receipt_required_for_positive_closure": True,
    "version": CLOSURE_VERSION,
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
TARGET_REPAIR_POLICY: Final = {
    "candidate_generator_sha256": "2fe2c862c0a364989ae4425d1897d5255a5169554c89b72d988f6e35cf886680",
    "consumed_d0_v3_failure_record_sha256": "dd681d1c396d44bce653aded5f66b572353ca41142ad658342f49afae21bbbb4",
    "identifier_repair_certificate_sha256": "78e951bbefeaa0962253e3070123d0aac49fd393d0274f63bf2c6e7c6ae60ef0",
    "semantic_or_algorithm_change_intended": False,
    "source_closure_sha256": "712d7599d9ef8ef75977399e816ce40026df2b4ff1cd2fee78c0cad11bee22c0",
}
OUTCOME_POLICY: Final = {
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
}
LAST_COMPLETED_STAGES: Final = (
    "attempt-created",
    "lock-acquired",
    "pre-census-complete",
    "environment-clean",
    "plan-loaded",
    "source-controls-captured",
    "git-custody-complete",
    "workspace-prepared",
    "monitor-started",
    "environment-prepared",
    "version-probe-complete",
    "compile-complete",
    "output-captured",
    "post-controls-captured",
    "monitor-stopped",
    "post-census-complete",
    "lock-release-complete",
)

COMPILE_TIMEOUT_SECONDS: Final = 60
VERSION_TIMEOUT_SECONDS: Final = 10
MAX_STREAM_BYTES: Final = 4 * 1024 * 1024
MAX_TREE_ENTRIES: Final = 100_000
MAX_TREE_BYTES: Final = 2 * 1024 * 1024 * 1024
MONITOR_INTERVAL_SECONDS: Final = 0.05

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
RUN_PATTERN: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
ENDPOINT_KEYS: Final = ("CMADDR", "CS_IP_ADDR")
ENDPOINT_PREFIXES: Final = ("APPTAINERENV_", "SINGULARITYENV_")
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


TARGET_SOURCE_TAG: Final = "private-d0r4-exp016-target-source-v2"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
TAGGER_IDENTITY: Final = "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>"
TAG_NARRATIVE: Final = "WaferQEq Experiment016 D0R4 target compile source v2."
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
RUNNER_PATH: Final = Path(__file__).resolve()
VERIFIER_PATH: Final = (
    REPOSITORY_ROOT / "tools/verify_exp016_d0r4_target_compile_receipt_v2.py"
)
LAUNCHER_RELATIVE_PATH: Final = "tools/launch_exp016_d0r4_target_run001_v2.py"
LAUNCHER_PATH: Final = REPOSITORY_ROOT / LAUNCHER_RELATIVE_PATH
READINESS_PATH: Final = REPOSITORY_ROOT / "tools/exp016_d0r2_sdk_readiness.py"
CLOSURE_BUILDER_PATH: Final = REPOSITORY_ROOT / CLOSURE_BUILDER_RELATIVE_PATH
CLOSURE_SCHEMA_PATH: Final = REPOSITORY_ROOT / CLOSURE_SCHEMA_RELATIVE_PATH
SEAL_MANIFEST_SCHEMA_PATH: Final = (
    REPOSITORY_ROOT / SEAL_MANIFEST_SCHEMA_RELATIVE_PATH
)
MAX_GIT_BYTES: Final = 1024 * 1024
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


def _git_bytes(*arguments: str) -> bytes:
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
        raise ProbeError(
            "git-probe-failed", "git", f"read-only Git probe failed: {arguments!r}"
        ) from error
    if (
        completed.returncode != 0
        or len(completed.stdout) > MAX_GIT_BYTES
        or len(completed.stderr) > MAX_GIT_BYTES
    ):
        raise ProbeError(
            "git-probe-failed", "git", f"read-only Git probe rejected: {arguments!r}"
        )
    return completed.stdout


def _git_text(*arguments: str) -> str:
    raw = _git_bytes(*arguments)
    if b"\r" in raw:
        raise ProbeError("git-output-cr", "git", "Git output contains CR")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ProbeError(
            "git-output-encoding", "git", "Git output is not UTF-8"
        ) from error


def _repository_controls_snapshot() -> dict[str, dict[str, object]]:
    return {
        "closure_builder": _file_identity(
            CLOSURE_BUILDER_PATH,
            expected_mode="0644",
            maximum=4 * 1024 * 1024,
        ),
        "closure_schema": _file_identity(
            CLOSURE_SCHEMA_PATH,
            expected_mode="0644",
            maximum=4 * 1024 * 1024,
        ),
        "seal_manifest_schema": _file_identity(
            SEAL_MANIFEST_SCHEMA_PATH,
            expected_mode="0644",
            maximum=4 * 1024 * 1024,
        ),
        "launcher": _file_identity(
            LAUNCHER_PATH, expected_mode="0755", maximum=4 * 1024 * 1024
        ),
        "readiness": _file_identity(
            READINESS_PATH, expected_mode="0644", maximum=4 * 1024 * 1024
        ),
        "runner": _file_identity(
            RUNNER_PATH, expected_mode="0644", maximum=4 * 1024 * 1024
        ),
        "verifier": _file_identity(
            VERIFIER_PATH, expected_mode="0644", maximum=4 * 1024 * 1024
        ),
    }


def _source_digest(records: list[dict[str, object]], relative_name: str) -> str:
    matches = [
        record
        for record in records
        if record.get("relative_path")
        == (
            "experiments/016_generic_csl_backend/d0r4_target_v2/package/"
            + relative_name
        )
    ]
    if len(matches) != 1:
        raise ProbeError(
            "source-custody-schema",
            "git",
            f"source identity missing for {relative_name}",
        )
    digest = matches[0].get("sha256")
    if not isinstance(digest, str) or HEX64.fullmatch(digest) is None:
        raise ProbeError("source-custody-schema", "git", "source digest is invalid")
    return digest


def _expected_tag_message(
    *,
    commit: str,
    tree: str,
    plan_identity: dict[str, object],
    source_records: list[dict[str, object]],
    repository_controls: dict[str, dict[str, object]],
) -> tuple[str, dict[str, str]]:
    values = {
        "target-source-commit": commit,
        "target-source-tree": tree,
        "parent-evidence-commit": D0R3_PREDECESSOR["evidence_commit"],
        "parent-evidence-tree": D0R3_PREDECESSOR["evidence_tree"],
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
        "plan-sha256": str(plan_identity["sha256"]),
        "package-freeze-sha256": str(PACKAGE_FREEZE_IDENTITY["sha256"]),
        "package-manifest-sha256": str(
            PACKAGE_IDENTITIES["manifest.json"]["sha256"]
        ),
        "package-tree-sha256": TARGET_PACKAGE_POLICY["canonical_tree_sha256"],
        "layout-sha256": _source_digest(source_records, "layout.csl"),
        "pe-sha256": _source_digest(source_records, "pe.csl"),
        "runner-sha256": str(repository_controls["runner"]["sha256"]),
        "verifier-sha256": str(repository_controls["verifier"]["sha256"]),
        "launcher-sha256": str(repository_controls["launcher"]["sha256"]),
        "readiness-sha256": str(repository_controls["readiness"]["sha256"]),
        "closure-builder-sha256": str(
            repository_controls["closure_builder"]["sha256"]
        ),
        "closure-schema-sha256": str(
            repository_controls["closure_schema"]["sha256"]
        ),
        "version-probe-sha256": str(
            next(
                record["sha256"]
                for record in CONTROL_SPECS
                if record["role"] == "version_probe"
            )
        ),
        "seal-manifest-schema-sha256": str(
            repository_controls["seal_manifest_schema"]["sha256"]
        ),
    }
    object_fields = {
        "target-source-commit",
        "target-source-tree",
        "parent-evidence-commit",
        "parent-evidence-tree",
        "d0r3-evidence-tag-object",
        "d0r4-v1-source-commit",
        "d0r4-v1-source-tree",
        "d0r4-v1-source-tag-object",
    }
    if any(
        (
            re.fullmatch(r"[0-9a-f]{40}", str(values[field])) is None
            if field in object_fields
            else HEX64.fullmatch(str(values[field])) is None
        )
        for field in TAG_FIELD_ORDER
    ):
        raise ProbeError(
            "tag-field-value", "git", "tag field value is not canonical hex"
        )
    message = (
        TAG_NARRATIVE
        + "\n\n"
        + "".join(f"{field}: {values[field]}\n" for field in TAG_FIELD_ORDER)
    )
    return message, values


def _git_custody(
    *,
    plan_identity: dict[str, object],
    source_records: list[dict[str, object]],
    repository_controls: dict[str, dict[str, object]],
) -> dict[str, object]:
    head = _git_text("rev-parse", "--verify", "HEAD").strip()
    tree = _git_text("rev-parse", "HEAD^{tree}").strip()
    if (
        re.fullmatch(r"[0-9a-f]{40}", head) is None
        or re.fullmatch(r"[0-9a-f]{40}", tree) is None
    ):
        raise ProbeError("git-object-invalid", "git", "HEAD or tree is invalid")
    if _git_text("rev-parse", "--abbrev-ref", "HEAD") != "HEAD\n":
        raise ProbeError("git-head-attached", "git", "HEAD must be detached")
    if _git_text("status", "--porcelain=v1", "--untracked-files=all") != "":
        raise ProbeError("git-worktree-dirty", "git", "worktree must be clean")
    if _git_text("remote", "get-url", "origin").strip() != EXPECTED_ORIGIN:
        raise ProbeError("git-origin-mismatch", "git", "origin differs")
    tags = _git_text("tag", "--points-at", "HEAD").splitlines()
    if tags != [TARGET_SOURCE_TAG]:
        raise ProbeError("git-tag-set-mismatch", "git", "sole HEAD tag differs")
    tag_ref = f"refs/tags/{TARGET_SOURCE_TAG}"
    if _git_text("cat-file", "-t", tag_ref) != "tag\n":
        raise ProbeError("git-tag-lightweight", "git", "compat tag is not annotated")
    tag_object = _git_text("rev-parse", tag_ref).strip()
    peeled = _git_text("rev-parse", f"{TARGET_SOURCE_TAG}^{{commit}}").strip()
    if re.fullmatch(r"[0-9a-f]{40}", tag_object) is None or peeled != head:
        raise ProbeError("git-tag-target-mismatch", "git", "compat tag target differs")
    raw_tag = _git_text("cat-file", "tag", tag_object)
    header, separator, message = raw_tag.partition("\n\n")
    header_lines = header.splitlines()
    if (
        separator != "\n\n"
        or len(header_lines) != 4
        or header_lines[0] != f"object {head}"
        or header_lines[1] != "type commit"
        or header_lines[2] != f"tag {TARGET_SOURCE_TAG}"
        or re.fullmatch(
            rf"tagger {re.escape(TAGGER_IDENTITY)} [1-9][0-9]* [+-][0-9]{{4}}",
            header_lines[3],
        )
        is None
    ):
        raise ProbeError(
            "git-tag-header-mismatch", "git", "annotated tag header differs"
        )
    expected_message, fields = _expected_tag_message(
        commit=head,
        tree=tree,
        plan_identity=plan_identity,
        source_records=source_records,
        repository_controls=repository_controls,
    )
    if message != expected_message:
        raise ProbeError(
            "git-tag-message-mismatch", "git", "annotated tag message differs"
        )
    return {
        "commit": head,
        "detached_head": True,
        "exact_head_tags": tags,
        "message_field_order": list(TAG_FIELD_ORDER),
        "message_fields": fields,
        "message_narrative": TAG_NARRATIVE,
        "origin": EXPECTED_ORIGIN,
        "read_only_git_probe_count": 10,
        "tagger_identity": TAGGER_IDENTITY,
        "tag": TARGET_SOURCE_TAG,
        "tag_object": tag_object,
        "tree": tree,
        "worktree_clean": True,
    }


class ProbeError(RuntimeError):
    """A fail-closed error with stable code and step."""

    def __init__(self, code: str, step: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.step = step
        self.message = message


class TerminalPublicationError(ProbeError):
    """The exact terminal pair could not be proved after bounded recovery."""

    def __init__(self, message: str) -> None:
        super().__init__("terminal-publication-failed", "terminal", message)


@dataclass(frozen=True, slots=True)
class ProcessResult:
    started_utc: str
    ended_utc: str
    duration_ns: int
    exit_status: int | None
    stdout: bytes
    stderr: bytes
    stdout_total_bytes: int
    stderr_total_bytes: int
    stdout_sha256: str
    stderr_sha256: str
    stdout_truncated: bool
    stderr_truncated: bool
    timed_out: bool
    output_limit_exceeded: bool
    capture_complete: bool
    group_termination_attempted: bool
    group_termination_result: str


@dataclass(frozen=True, slots=True)
class ProbeResult:
    run_root: Path
    receipt_path: Path
    receipt_sha256: str
    status: str
    exit_status: int


@dataclass(frozen=True, slots=True)
class ReadinessEvidence:
    record: dict[str, object]
    record_sha256: str


@dataclass(frozen=True, slots=True)
class ReadinessAdvisoryResult:
    record: dict[str, object]
    record_sha256: str
    status: str = "sdk-readiness-not-qualified"
    exit_status: int = 1


@dataclass(frozen=True, slots=True)
class PreclaimFailureResult:
    record: dict[str, object]
    record_sha256: str
    status: str = "sdk-readiness-record-rejected"
    exit_status: int = 1


@dataclass(slots=True)
class Attempt:
    """A claimed run directory held open for the full one-shot lifecycle."""

    run_root: Path
    protocol_root: str
    descriptor: int | None
    root_descriptor: int | None
    root_identity: tuple[int, int] | None
    run_identity: tuple[int, int] | None
    claim: dict[str, object] | None
    setup_failure: ProbeError | None = None

    def close(self) -> None:
        first_error: BaseException | None = None
        for field in ("descriptor", "root_descriptor"):
            descriptor = getattr(self, field)
            if descriptor is None:
                continue
            setattr(self, field, None)
            try:
                os.close(descriptor)
            except BaseException as error:  # noqa: BLE001
                if first_error is None:
                    first_error = error
        if first_error is not None:
            raise first_error

    def __iter__(self) -> object:
        # Preserve historical two-value unpacking for source-only helpers while
        # the runner itself retains the directory descriptor.
        yield self.run_root
        yield self.claim


class ClaimedAttemptHandoff(RuntimeError):
    """Carry a possibly committed attempt into the outer lifecycle owner."""

    def __init__(self, attempt: Attempt, cause: BaseException) -> None:
        super().__init__(
            "attempt claim state requires outer lifecycle recovery: "
            f"{type(cause).__name__}"
        )
        self.attempt = attempt
        self.cause = cause


@dataclass(slots=True)
class Workspace:
    """The descriptor-bound compiler working directory."""

    path: Path
    protocol_path: str
    descriptor: int | None
    source_records: list[dict[str, object]]
    identity: tuple[int, ...] | None

    def close(self) -> None:
        if self.descriptor is None:
            return
        descriptor = self.descriptor
        self.descriptor = None
        os.close(descriptor)


@dataclass(slots=True)
class HeldLock:
    descriptor: int
    record: dict[str, object]
    release: Callable[[], None]
    readiness_owner: object | None = None


class Monitor(Protocol):
    def start(self) -> None: ...

    def stop(self) -> dict[str, object]: ...


@dataclass(slots=True)
class Hooks:
    platform_ok: Callable[[], bool]
    create_attempt: Callable[[Path, str], Attempt]
    acquire_lock: Callable[[Path], HeldLock]
    census: Callable[[], list[dict[str, object]]]
    unexpected: Callable[[list[dict[str, object]]], list[dict[str, object]]]
    monitor_factory: Callable[[], Monitor]
    forbidden_environment: Callable[[], tuple[list[str], list[str]]]
    load_plan: Callable[[], tuple[dict[str, object], dict[str, object]]]
    source_snapshot: Callable[[], list[dict[str, object]]]
    control_snapshot: Callable[[], list[dict[str, object]]]
    launcher_snapshot: Callable[[], dict[str, object]]
    prepare_workspace: Callable[[Attempt], Workspace]
    process_runner: Callable[
        [tuple[str, ...], Path, int, int, dict[str, str]], ProcessResult
    ]
    output_inventory: Callable[[Workspace], dict[str, object]]
    host: Callable[[], dict[str, object]]
    readiness_under_lock: Callable[[HeldLock], ReadinessEvidence] | None = None


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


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


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ProbeError(
                "duplicate-json-field", "plan", f"duplicate JSON field {key!r}"
            )
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ProbeError("nonfinite-json", "plan", f"non-finite JSON value {value!r}")


def _strict_json(raw: bytes, *, context: str) -> dict[str, object]:
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise ProbeError("invalid-json", "plan", f"{context} is invalid") from error
    if not isinstance(value, dict) or _canonical(value) + b"\n" != raw:
        raise ProbeError(
            "noncanonical-json",
            "plan",
            f"{context} is not canonical ASCII JSON plus LF",
        )
    return value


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


def _structural_identity(info: os.stat_result) -> tuple[int, int]:
    return (int(info.st_dev), int(info.st_ino))


def _file_identity(
    path: Path,
    *,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
    expected_mode: str | None = None,
    maximum: int | None = None,
) -> dict[str, object]:
    try:
        before = path.lstat()
    except OSError as error:
        raise ProbeError(
            "file-unavailable", "identity", f"missing file: {path}"
        ) from error
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        raise ProbeError("file-unsafe", "identity", f"unsafe file: {path}")
    if before.st_nlink != 1:
        raise ProbeError("file-hardlinked", "identity", f"hardlinked file: {path}")
    if expected_size is not None and before.st_size != expected_size:
        raise ProbeError("file-size-mismatch", "identity", f"size differs: {path}")
    if maximum is not None and before.st_size > maximum:
        raise ProbeError("file-too-large", "identity", f"file too large: {path}")
    digest = hashlib.sha256()
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if _fingerprint(opened) != _fingerprint(before):
            raise ProbeError("file-raced", "identity", f"file raced: {path}")
        remaining = int(before.st_size)
        while remaining:
            chunk = os.read(descriptor, min(1 << 20, remaining))
            if not chunk:
                raise ProbeError("file-raced", "identity", f"short read: {path}")
            digest.update(chunk)
            remaining -= len(chunk)
        if os.read(descriptor, 1):
            raise ProbeError("file-raced", "identity", f"file grew: {path}")
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_path = path.lstat()
    if _fingerprint(after_open) != _fingerprint(before) or _fingerprint(
        after_path
    ) != _fingerprint(before):
        raise ProbeError("file-raced", "identity", f"file changed: {path}")
    observed_sha256 = digest.hexdigest()
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if expected_sha256 is not None and observed_sha256 != expected_sha256:
        raise ProbeError("file-hash-mismatch", "identity", f"hash differs: {path}")
    if os.name == "posix" and expected_mode is not None and mode != expected_mode:
        raise ProbeError("file-mode-mismatch", "identity", f"mode differs: {path}")
    if os.name == "posix" and stat.S_IMODE(before.st_mode) & 0o022:
        raise ProbeError(
            "file-writable-by-others", "identity", f"unsafe permissions: {path}"
        )
    return {
        "mode_octal": mode,
        "path": str(path),
        "resolved_path": str(path.resolve(strict=True)),
        "sha256": observed_sha256,
        "size_bytes": int(before.st_size),
    }


def _write_exclusive(path: Path, payload: bytes, *, mode: int = 0o600) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, mode)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(descriptor, mode)
        view = memoryview(payload)
        while view:
            count = os.write(descriptor, view)
            if count <= 0:
                raise OSError("short exclusive write")
            view = view[count:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _directory_flags() -> int:
    return (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )


def _open_secure_directory_chain(path: Path, *, create: bool) -> int:
    """Open an absolute directory without following a raced path component."""

    if os.name != "posix":
        raise ProbeError(
            "directory-platform",
            "attempt",
            "descriptor-relative directory custody requires POSIX",
        )
    if not path.is_absolute() or any(part in {".", ".."} for part in path.parts):
        raise ProbeError(
            "directory-path-invalid", "attempt", f"noncanonical directory: {path}"
        )
    requested = Path(os.path.abspath(path))
    descriptor: int | None = None
    try:
        descriptor = os.open(requested.anchor, _directory_flags())
        for part in requested.parts[1:]:
            child: int | None = None
            created = False
            try:
                child = os.open(part, _directory_flags(), dir_fd=descriptor)
            except FileNotFoundError:
                if not create:
                    raise ProbeError(
                        "directory-unavailable",
                        "attempt",
                        f"missing directory component: {part}",
                    ) from None
                try:
                    os.mkdir(part, mode=0o700, dir_fd=descriptor)
                except FileExistsError as error:
                    raise ProbeError(
                        "directory-create-raced",
                        "attempt",
                        f"directory creation raced: {part}",
                    ) from error
                created = True
                os.fsync(descriptor)
                child = os.open(part, _directory_flags(), dir_fd=descriptor)
            try:
                opened = os.fstat(child)
                named = os.stat(part, dir_fd=descriptor, follow_symlinks=False)
                if (
                    not stat.S_ISDIR(opened.st_mode)
                    or not stat.S_ISDIR(named.st_mode)
                    or (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino)
                ):
                    raise ProbeError(
                        "directory-chain-unsafe",
                        "attempt",
                        f"directory identity differs: {part}",
                    )
                if created:
                    os.fchmod(child, 0o700)
                    os.fsync(child)
            except BaseException:
                os.close(child)
                raise
            try:
                os.close(descriptor)
            except BaseException:
                os.close(child)
                raise
            descriptor = child
        final = os.fstat(descriptor)
        if (
            not stat.S_ISDIR(final.st_mode)
            or stat.S_IMODE(final.st_mode) != 0o700
            or (hasattr(os, "getuid") and final.st_uid != os.getuid())
        ):
            raise ProbeError(
                "directory-final-unsafe",
                "attempt",
                f"final directory custody differs: {path}",
            )
        result = descriptor
        descriptor = None
        return result
    except ProbeError:
        raise
    except OSError as error:
        raise ProbeError(
            "directory-chain-unsafe", "attempt", f"directory chain failed: {path}"
        ) from error
    finally:
        if descriptor is not None:
            os.close(descriptor)


def _file_identity_at(
    directory_descriptor: int,
    name: str,
    display_path: str,
    *,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
    expected_mode: str | None = None,
    maximum: int | None = None,
) -> dict[str, object]:
    """Hash one regular, single-link file relative to a held directory."""

    if "/" in name or "\\" in name or name in {"", ".", ".."}:
        raise ProbeError("file-name-invalid", "identity", f"unsafe file name: {name!r}")
    before = os.stat(name, dir_fd=directory_descriptor, follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ProbeError("file-unsafe", "identity", f"unsafe file: {display_path}")
    if expected_size is not None and before.st_size != expected_size:
        raise ProbeError(
            "file-size-mismatch", "identity", f"size differs: {display_path}"
        )
    if maximum is not None and before.st_size > maximum:
        raise ProbeError(
            "file-too-large", "identity", f"file too large: {display_path}"
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(name, flags, dir_fd=directory_descriptor)
    digest = hashlib.sha256()
    try:
        opened = os.fstat(descriptor)
        if _fingerprint(opened) != _fingerprint(before):
            raise ProbeError("file-raced", "identity", f"file raced: {display_path}")
        remaining = int(before.st_size)
        while remaining:
            chunk = os.read(descriptor, min(1 << 20, remaining))
            if not chunk:
                raise ProbeError(
                    "file-raced", "identity", f"short read: {display_path}"
                )
            digest.update(chunk)
            remaining -= len(chunk)
        if os.read(descriptor, 1):
            raise ProbeError("file-raced", "identity", f"file grew: {display_path}")
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_named = os.stat(name, dir_fd=directory_descriptor, follow_symlinks=False)
    if _fingerprint(after_open) != _fingerprint(before) or _fingerprint(
        after_named
    ) != _fingerprint(before):
        raise ProbeError("file-raced", "identity", f"file changed: {display_path}")
    observed_sha256 = digest.hexdigest()
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if expected_sha256 is not None and observed_sha256 != expected_sha256:
        raise ProbeError(
            "file-hash-mismatch", "identity", f"hash differs: {display_path}"
        )
    if expected_mode is not None and mode != expected_mode:
        raise ProbeError(
            "file-mode-mismatch", "identity", f"mode differs: {display_path}"
        )
    if stat.S_IMODE(before.st_mode) & 0o022:
        raise ProbeError(
            "file-writable-by-others", "identity", f"unsafe permissions: {display_path}"
        )
    return {
        "mode_octal": mode,
        "path": display_path,
        "resolved_path": display_path,
        "sha256": observed_sha256,
        "size_bytes": int(before.st_size),
    }


def _write_exclusive_at(
    directory_descriptor: int,
    name: str,
    display_path: str,
    payload: bytes,
    *,
    mode: int = 0o600,
) -> dict[str, object]:
    if "/" in name or "\\" in name or name in {"", ".", ".."}:
        raise ProbeError("file-name-invalid", "identity", f"unsafe file name: {name!r}")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(name, flags, mode, dir_fd=directory_descriptor)
    try:
        os.fchmod(descriptor, mode)
        view = memoryview(payload)
        while view:
            count = os.write(descriptor, view)
            if count <= 0:
                raise OSError("short exclusive write")
            view = view[count:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    os.fsync(directory_descriptor)
    return _file_identity_at(
        directory_descriptor,
        name,
        display_path,
        expected_sha256=_sha(payload),
        expected_size=len(payload),
        expected_mode=f"{mode:04o}",
        maximum=len(payload),
    )


def _publish_exclusive_at(
    directory_descriptor: int,
    name: str,
    display_path: str,
    payload: bytes,
) -> dict[str, object]:
    """Stage, fsync, and publish a complete file without exposing partial bytes."""

    pending = f".{name}.pending"
    try:
        _write_exclusive_at(
            directory_descriptor,
            pending,
            f"{display_path}.pending",
            payload,
        )
        os.link(
            pending,
            name,
            src_dir_fd=directory_descriptor,
            dst_dir_fd=directory_descriptor,
            follow_symlinks=False,
        )
        os.unlink(pending, dir_fd=directory_descriptor)
        os.fsync(directory_descriptor)
        return _file_identity_at(
            directory_descriptor,
            name,
            display_path,
            expected_sha256=_sha(payload),
            expected_size=len(payload),
            expected_mode="0600",
            maximum=len(payload),
        )
    except BaseException:
        try:
            os.unlink(pending, dir_fd=directory_descriptor)
            os.fsync(directory_descriptor)
        except FileNotFoundError:
            pass
        raise


def _publish_exclusive_path(path: Path, payload: bytes) -> None:
    pending = path.with_name(f".{path.name}.pending")
    try:
        _write_exclusive(pending, payload)
        os.link(pending, path, follow_symlinks=False)
        pending.unlink()
        _file_identity(
            path,
            expected_sha256=_sha(payload),
            expected_size=len(payload),
            expected_mode="0600",
            maximum=len(payload),
        )
    finally:
        try:
            pending.unlink()
        except FileNotFoundError:
            pass


def _attempt_claim_failure(error: BaseException) -> ProbeError:
    return ProbeError(
        "attempt-claim-postcommit-failed",
        "attempt",
        f"attempt claim committed but finalization failed: {type(error).__name__}",
    )


def _optional_stat_at(
    directory_descriptor: int,
    name: str,
) -> os.stat_result | None:
    try:
        return os.stat(name, dir_fd=directory_descriptor, follow_symlinks=False)
    except FileNotFoundError:
        return None


def _optional_stat_path(path: Path) -> os.stat_result | None:
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def _fsync_directory_path(path: Path) -> None:
    """Fsync a directory where the host exposes POSIX directory descriptors."""

    if os.name != "posix":
        return
    descriptor = os.open(path, _directory_flags())
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _observe_exact_payload_at(
    directory_descriptor: int,
    name: str,
    display_path: str,
    payload: bytes,
) -> tuple[dict[str, object], tuple[int, int]] | None:
    before = _optional_stat_at(directory_descriptor, name)
    if before is None:
        return None
    identity = _file_identity_at(
        directory_descriptor,
        name,
        display_path,
        expected_sha256=_sha(payload),
        expected_size=len(payload),
        expected_mode="0600",
        maximum=len(payload),
    )
    after = os.stat(name, dir_fd=directory_descriptor, follow_symlinks=False)
    if (
        _structural_identity(before) != _structural_identity(after)
        or before.st_nlink != 1
        or after.st_nlink != 1
        or stat.S_IMODE(before.st_mode) != 0o600
        or stat.S_IMODE(after.st_mode) != 0o600
    ):
        raise ProbeError(
            "file-raced",
            "identity",
            f"exact published file changed: {display_path}",
        )
    return identity, _structural_identity(after)


def _observe_exact_payload_path(
    path: Path,
    payload: bytes,
) -> tuple[dict[str, object], tuple[int, int]] | None:
    before = _optional_stat_path(path)
    if before is None:
        return None
    identity = _file_identity(
        path,
        expected_sha256=_sha(payload),
        expected_size=len(payload),
        expected_mode="0600",
        maximum=len(payload),
    )
    after = path.lstat()
    if (
        _structural_identity(before) != _structural_identity(after)
        or before.st_nlink != 1
        or after.st_nlink != 1
    ):
        raise ProbeError(
            "file-raced",
            "identity",
            f"exact published file changed: {path}",
        )
    return identity, _structural_identity(after)


def _recover_attempt_claim_at(
    attempt: Attempt,
    payload: bytes,
    *,
    link_succeeded: bool,
    cause: BaseException | None,
) -> bool:
    """Resolve a link effect and return only absent or an exact durable claim."""

    if attempt.descriptor is None:
        raise ProbeError(
            "attempt-custody-missing",
            "attempt",
            "attempt claim recovery requires a held run descriptor",
        )
    descriptor = attempt.descriptor
    pending = f".{CLAIM_NAME}.pending"
    display = f"{attempt.protocol_root}/{CLAIM_NAME}"
    first_fault = cause
    last_fault: BaseException = cause or ProbeError(
        "attempt-claim-invalid",
        "attempt",
        "attempt claim state is ambiguous",
    )
    for _ in range(CLAIM_RECOVERY_ATTEMPTS):
        try:
            final_info = _optional_stat_at(descriptor, CLAIM_NAME)
            pending_info = _optional_stat_at(descriptor, pending)
            if final_info is None:
                if link_succeeded:
                    raise ProbeError(
                        "attempt-claim-invalid",
                        "attempt",
                        "claim link reported success but final name is absent",
                    )
                if pending_info is not None:
                    os.unlink(pending, dir_fd=descriptor)
                os.fsync(descriptor)
                if (
                    _optional_stat_at(descriptor, CLAIM_NAME) is None
                    and _optional_stat_at(descriptor, pending) is None
                ):
                    attempt.claim = None
                    return False
                raise ProbeError(
                    "attempt-claim-invalid",
                    "attempt",
                    "precommit claim cleanup could not be proved",
                )
            if pending_info is not None:
                if (
                    not stat.S_ISREG(final_info.st_mode)
                    or not stat.S_ISREG(pending_info.st_mode)
                    or _structural_identity(final_info)
                    != _structural_identity(pending_info)
                ):
                    raise ProbeError(
                        "attempt-claim-invalid",
                        "attempt",
                        "claim final and pending names differ",
                    )
                os.unlink(pending, dir_fd=descriptor)
            os.fsync(descriptor)
            first = _observe_exact_payload_at(
                descriptor,
                CLAIM_NAME,
                display,
                payload,
            )
            if first is None or _optional_stat_at(descriptor, pending) is not None:
                raise ProbeError(
                    "attempt-claim-invalid",
                    "attempt",
                    "claim finalization is incomplete",
                )
            os.fsync(descriptor)
            second = _observe_exact_payload_at(
                descriptor,
                CLAIM_NAME,
                display,
                payload,
            )
            if (
                second is None
                or first[1] != second[1]
                or _optional_stat_at(descriptor, pending) is not None
            ):
                raise ProbeError(
                    "attempt-claim-invalid",
                    "attempt",
                    "claim final identity is not stable",
                )
            claim = dict(second[0])
            claim["path"] = display
            claim["resolved_path"] = display
            attempt.claim = claim
            if first_fault is not None:
                attempt.setup_failure = _attempt_claim_failure(first_fault)
            return True
        except BaseException as error:  # noqa: BLE001
            if first_fault is None:
                first_fault = error
            last_fault = error
    raise ClaimedAttemptHandoff(attempt, last_fault)


def _recover_attempt_claim_path(
    attempt: Attempt,
    payload: bytes,
    *,
    link_succeeded: bool,
    cause: BaseException | None,
) -> bool:
    """Portable source-test equivalent of exact bounded claim recovery."""

    path = attempt.run_root / CLAIM_NAME
    pending = path.with_name(f".{CLAIM_NAME}.pending")
    display = f"{attempt.protocol_root}/{CLAIM_NAME}"
    first_fault = cause
    last_fault: BaseException = cause or ProbeError(
        "attempt-claim-invalid",
        "attempt",
        "attempt claim state is ambiguous",
    )
    for _ in range(CLAIM_RECOVERY_ATTEMPTS):
        try:
            final_info = _optional_stat_path(path)
            pending_info = _optional_stat_path(pending)
            if final_info is None:
                if link_succeeded:
                    raise ProbeError(
                        "attempt-claim-invalid",
                        "attempt",
                        "claim link reported success but final name is absent",
                    )
                if pending_info is not None:
                    pending.unlink()
                _fsync_directory_path(attempt.run_root)
                if (
                    _optional_stat_path(path) is None
                    and _optional_stat_path(pending) is None
                ):
                    attempt.claim = None
                    return False
                raise ProbeError(
                    "attempt-claim-invalid",
                    "attempt",
                    "precommit claim cleanup could not be proved",
                )
            if pending_info is not None:
                if (
                    not stat.S_ISREG(final_info.st_mode)
                    or not stat.S_ISREG(pending_info.st_mode)
                    or _structural_identity(final_info)
                    != _structural_identity(pending_info)
                ):
                    raise ProbeError(
                        "attempt-claim-invalid",
                        "attempt",
                        "claim final and pending names differ",
                    )
                pending.unlink()
            _fsync_directory_path(attempt.run_root)
            first = _observe_exact_payload_path(path, payload)
            if first is None or _optional_stat_path(pending) is not None:
                raise ProbeError(
                    "attempt-claim-invalid",
                    "attempt",
                    "claim finalization is incomplete",
                )
            _fsync_directory_path(attempt.run_root)
            second = _observe_exact_payload_path(path, payload)
            if (
                second is None
                or first[1] != second[1]
                or _optional_stat_path(pending) is not None
            ):
                raise ProbeError(
                    "attempt-claim-invalid",
                    "attempt",
                    "claim final identity is not stable",
                )
            claim = dict(second[0])
            claim["mode_octal"] = "0600"
            claim["path"] = display
            claim["resolved_path"] = display
            attempt.claim = claim
            if first_fault is not None:
                attempt.setup_failure = _attempt_claim_failure(first_fault)
            return True
        except BaseException as error:  # noqa: BLE001
            if first_fault is None:
                first_fault = error
            last_fault = error
    raise ClaimedAttemptHandoff(attempt, last_fault)


def _recover_claimed_attempt(
    attempt: Attempt,
    cause: BaseException,
) -> Attempt:
    if os.name == "posix" and attempt.descriptor is not None:
        _recover_attempt_claim_at(
            attempt,
            CLAIM_BYTES,
            link_succeeded=True,
            cause=cause,
        )
    else:
        _recover_attempt_claim_path(
            attempt,
            CLAIM_BYTES,
            link_succeeded=True,
            cause=cause,
        )
    if attempt.claim is None:
        raise ClaimedAttemptHandoff(attempt, cause)
    if attempt.setup_failure is None:
        attempt.setup_failure = _attempt_claim_failure(cause)
    return attempt


def _commit_attempt_claim_at(
    attempt: Attempt,
    payload: bytes,
) -> None:
    """Commit only an exact mode-0600, single-link, durable claim."""

    if attempt.descriptor is None:
        raise ProbeError(
            "attempt-custody-missing",
            "attempt",
            "attempt claim requires a held run descriptor",
        )
    pending = f".{CLAIM_NAME}.pending"
    display = f"{attempt.protocol_root}/{CLAIM_NAME}"
    try:
        _write_exclusive_at(
            attempt.descriptor,
            pending,
            f"{display}.pending",
            payload,
        )
    except BaseException:
        try:
            os.unlink(pending, dir_fd=attempt.descriptor)
            os.fsync(attempt.descriptor)
        except FileNotFoundError:
            pass
        raise
    link_succeeded = False
    link_error: BaseException | None = None
    try:
        os.link(
            pending,
            CLAIM_NAME,
            src_dir_fd=attempt.descriptor,
            dst_dir_fd=attempt.descriptor,
            follow_symlinks=False,
        )
        link_succeeded = True
    except BaseException as error:  # noqa: BLE001
        link_error = error
    committed = _recover_attempt_claim_at(
        attempt,
        payload,
        link_succeeded=link_succeeded,
        cause=link_error,
    )
    if not committed:
        if link_error is not None:
            raise link_error
        raise ProbeError(
            "attempt-claim-invalid",
            "attempt",
            "attempt claim was not committed",
        )


def _commit_attempt_claim_path(
    attempt: Attempt,
    payload: bytes,
) -> None:
    """Portable source-test equivalent of the exact claim commit."""

    path = attempt.run_root / CLAIM_NAME
    pending = path.with_name(f".{CLAIM_NAME}.pending")
    try:
        _write_exclusive(pending, payload)
        _file_identity(
            pending,
            expected_sha256=_sha(payload),
            expected_size=len(payload),
            expected_mode="0600",
            maximum=len(payload),
        )
    except BaseException:
        try:
            pending.unlink()
        except FileNotFoundError:
            pass
        raise
    link_succeeded = False
    link_error: BaseException | None = None
    try:
        os.link(pending, path, follow_symlinks=False)
        link_succeeded = True
    except BaseException as error:  # noqa: BLE001
        link_error = error
    committed = _recover_attempt_claim_path(
        attempt,
        payload,
        link_succeeded=link_succeeded,
        cause=link_error,
    )
    if not committed:
        if link_error is not None:
            raise link_error
        raise ProbeError(
            "attempt-claim-invalid",
            "attempt",
            "attempt claim was not committed",
        )


def _validate_directory_chain_openat(path: Path) -> None:
    if os.name != "posix":
        return
    flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    chain: list[Path] = [Path(path.anchor)]
    current = chain[0]
    for part in path.parts[1:]:
        current /= part
        chain.append(current)
    descriptor: int | None = None
    observed: list[tuple[Path, tuple[int, int]]] = []
    try:
        descriptor = os.open(chain[0], flags)
        opened = os.fstat(descriptor)
        if not stat.S_ISDIR(opened.st_mode):
            raise ProbeError(
                "directory-chain-unsafe", "attempt", "directory anchor is unsafe"
            )
        observed.append((chain[0], (int(opened.st_dev), int(opened.st_ino))))
        for item in chain[1:]:
            child: int | None = None
            try:
                child = os.open(item.name, flags, dir_fd=descriptor)
                opened = os.fstat(child)
                named = os.stat(item.name, dir_fd=descriptor, follow_symlinks=False)
                if (
                    not stat.S_ISDIR(opened.st_mode)
                    or not stat.S_ISDIR(named.st_mode)
                    or (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino)
                ):
                    raise ProbeError(
                        "directory-chain-unsafe",
                        "attempt",
                        f"directory identity differs: {item}",
                    )
            except BaseException:
                if child is not None:
                    os.close(child)
                raise
            os.close(descriptor)
            descriptor = child
            observed.append((item, (int(opened.st_dev), int(opened.st_ino))))
        for item, identity in observed:
            named = item.lstat()
            if (
                stat.S_ISLNK(named.st_mode)
                or not stat.S_ISDIR(named.st_mode)
                or (named.st_dev, named.st_ino) != identity
            ):
                raise ProbeError(
                    "directory-chain-raced", "attempt", f"directory chain raced: {item}"
                )
    except ProbeError:
        raise
    except OSError as error:
        raise ProbeError(
            "directory-chain-unsafe", "attempt", f"directory chain failed: {path}"
        ) from error
    finally:
        if descriptor is not None:
            os.close(descriptor)


def _safe_directory(path: Path, *, create: bool = False) -> Path:
    if not path.is_absolute() or any(part in {".", ".."} for part in path.parts):
        raise ProbeError(
            "directory-path-invalid", "attempt", f"noncanonical directory: {path}"
        )
    requested = Path(os.path.abspath(path))
    current = Path(requested.anchor)
    for part in requested.parts[1:]:
        candidate = current / part
        created = False
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            if not create:
                raise ProbeError(
                    "directory-unavailable",
                    "attempt",
                    f"missing directory: {candidate}",
                ) from None
            try:
                candidate.mkdir(mode=0o700)
                created = True
                info = candidate.lstat()
            except OSError as error:
                raise ProbeError(
                    "directory-create-failed",
                    "attempt",
                    f"could not create directory: {candidate}",
                ) from error
        except OSError as error:
            raise ProbeError(
                "directory-unavailable",
                "attempt",
                f"could not inspect directory: {candidate}",
            ) from error
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise ProbeError(
                "directory-unsafe", "attempt", f"unsafe directory: {candidate}"
            )
        if created and os.name == "posix":
            flags = (
                os.O_RDONLY
                | getattr(os, "O_DIRECTORY", 0)
                | getattr(os, "O_CLOEXEC", 0)
                | getattr(os, "O_NOFOLLOW", 0)
            )
            descriptor: int | None = None
            try:
                descriptor = os.open(candidate, flags)
                opened = os.fstat(descriptor)
                if (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino):
                    raise ProbeError(
                        "directory-raced", "attempt", f"directory raced: {candidate}"
                    )
                os.fchmod(descriptor, 0o700)
                after_chmod = os.fstat(descriptor)
                named = candidate.lstat()
                if stat.S_ISLNK(named.st_mode) or (named.st_dev, named.st_ino) != (
                    after_chmod.st_dev,
                    after_chmod.st_ino,
                ):
                    raise ProbeError(
                        "directory-raced", "attempt", f"directory raced: {candidate}"
                    )
            finally:
                if descriptor is not None:
                    os.close(descriptor)
        current = candidate
    _validate_directory_chain_openat(requested)
    resolved = current.resolve(strict=True)
    if resolved != requested:
        raise ProbeError(
            "directory-resolution",
            "attempt",
            f"directory resolves elsewhere: {path}",
        )
    info = current.lstat()
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ProbeError("directory-unsafe", "attempt", f"unsafe directory: {path}")
    if os.name == "posix" and stat.S_IMODE(info.st_mode) != 0o700:
        raise ProbeError("directory-mode", "attempt", f"directory mode differs: {path}")
    if hasattr(os, "getuid") and info.st_uid != os.getuid():
        raise ProbeError(
            "directory-owner", "attempt", f"directory owner differs: {path}"
        )
    return resolved


def _validate_attempt_custody(attempt: Attempt) -> None:
    """Bind the held root/run descriptors to the fixed published path."""

    if os.name != "posix":
        named = attempt.run_root.lstat()
        if stat.S_ISLNK(named.st_mode) or not stat.S_ISDIR(named.st_mode):
            raise ProbeError(
                "attempt-directory-raced",
                "terminal",
                "named run directory is no longer a directory",
            )
        return
    if (
        attempt.descriptor is None
        or attempt.root_descriptor is None
        or attempt.root_identity is None
        or attempt.run_identity is None
    ):
        raise ProbeError(
            "attempt-custody-missing",
            "terminal",
            "attempt directory custody is incomplete",
        )
    try:
        opened_root = os.fstat(attempt.root_descriptor)
        named_root = attempt.run_root.parent.lstat()
        opened_run = os.fstat(attempt.descriptor)
        named_run = os.stat(
            RUN_NAME,
            dir_fd=attempt.root_descriptor,
            follow_symlinks=False,
        )
    except OSError as error:
        raise ProbeError(
            "attempt-directory-raced",
            "terminal",
            "attempt directory binding is unavailable",
        ) from error
    if (
        not stat.S_ISDIR(opened_root.st_mode)
        or not stat.S_ISDIR(named_root.st_mode)
        or not stat.S_ISDIR(opened_run.st_mode)
        or not stat.S_ISDIR(named_run.st_mode)
        or _structural_identity(opened_root) != attempt.root_identity
        or _structural_identity(named_root) != attempt.root_identity
        or _structural_identity(opened_run) != attempt.run_identity
        or _structural_identity(named_run) != attempt.run_identity
        or stat.S_IMODE(opened_root.st_mode) != 0o700
        or stat.S_IMODE(named_root.st_mode) != 0o700
        or stat.S_IMODE(opened_run.st_mode) != 0o700
        or stat.S_IMODE(named_run.st_mode) != 0o700
        or opened_root.st_uid != os.getuid()
        or named_root.st_uid != os.getuid()
        or opened_run.st_uid != os.getuid()
        or named_run.st_uid != os.getuid()
    ):
        raise ProbeError(
            "attempt-directory-raced",
            "terminal",
            "attempt directory binding changed",
        )


def _create_attempt_at_root(root: Path, run_name: str) -> Attempt:
    if (
        not root.is_absolute()
        or RUN_PATTERN.fullmatch(run_name) is None
        or run_name != RUN_NAME
    ):
        raise ProbeError(
            "attempt-arguments-invalid",
            "attempt",
            "probe requires its fixed absolute root and run-001",
        )
    run_root = root / run_name
    if os.name != "posix":
        safe_root = _safe_directory(root, create=True)
        run_root = safe_root / run_name
        try:
            run_root.mkdir(mode=0o700)
        except FileExistsError as error:
            existing = _safe_directory(run_root)
            claim_path = existing / CLAIM_NAME
            try:
                _file_identity(
                    claim_path,
                    expected_sha256=_sha(CLAIM_BYTES),
                    expected_size=len(CLAIM_BYTES),
                    expected_mode="0600",
                    maximum=4096,
                )
            except FileNotFoundError as claim_error:
                raise ProbeError(
                    "attempt-preclaim-residue",
                    "attempt",
                    "run-001 exists without the committed attempt claim",
                ) from claim_error
            except ProbeError as claim_error:
                if claim_error.code == "file-unavailable":
                    raise ProbeError(
                        "attempt-preclaim-residue",
                        "attempt",
                        "run-001 exists without the committed attempt claim",
                    ) from claim_error
                raise ProbeError(
                    "attempt-claim-invalid",
                    "attempt",
                    "run-001 contains a noncanonical attempt claim",
                ) from claim_error
            raise ProbeError(
                "attempt-already-consumed", "attempt", "run-001 already exists"
            ) from error
        run_root = _safe_directory(run_root)
        attempt = Attempt(
            run_root=run_root,
            protocol_root=run_root.as_posix(),
            descriptor=None,
            root_descriptor=None,
            root_identity=None,
            run_identity=None,
            claim=None,
        )
        _validate_attempt_custody(attempt)
        try:
            _commit_attempt_claim_path(attempt, CLAIM_BYTES)
        except BaseException as error:
            if attempt.claim is not None:
                if attempt.setup_failure is None:
                    attempt.setup_failure = _attempt_claim_failure(error)
                return attempt
            if attempt.claim is None:
                try:
                    run_root.rmdir()
                except OSError:
                    pass
            raise
        return attempt

    root_descriptor = _open_secure_directory_chain(root, create=True)
    run_descriptor: int | None = None
    attempt: Attempt | None = None
    root_identity = _structural_identity(os.fstat(root_descriptor))
    run_identity: tuple[int, int] | None = None
    run_created = False
    try:
        try:
            os.mkdir(run_name, mode=0o700, dir_fd=root_descriptor)
        except FileExistsError as error:
            existing_descriptor: int | None = None
            try:
                existing_descriptor = os.open(
                    run_name, _directory_flags(), dir_fd=root_descriptor
                )
                existing = os.fstat(existing_descriptor)
                if (
                    not stat.S_ISDIR(existing.st_mode)
                    or stat.S_IMODE(existing.st_mode) != 0o700
                    or existing.st_uid != os.getuid()
                ):
                    raise ProbeError(
                        "attempt-preclaim-residue",
                        "attempt",
                        "existing run-001 directory is not an exact claimed attempt",
                    )
                try:
                    _file_identity_at(
                        existing_descriptor,
                        CLAIM_NAME,
                        f"{run_root.as_posix()}/{CLAIM_NAME}",
                        expected_sha256=_sha(CLAIM_BYTES),
                        expected_size=len(CLAIM_BYTES),
                        expected_mode="0600",
                        maximum=4096,
                    )
                except FileNotFoundError as claim_error:
                    raise ProbeError(
                        "attempt-preclaim-residue",
                        "attempt",
                        "run-001 exists without the committed attempt claim",
                    ) from claim_error
                except ProbeError as claim_error:
                    raise ProbeError(
                        "attempt-claim-invalid",
                        "attempt",
                        "run-001 contains a noncanonical attempt claim",
                    ) from claim_error
            finally:
                if existing_descriptor is not None:
                    os.close(existing_descriptor)
            raise ProbeError(
                "attempt-already-consumed", "attempt", "run-001 already exists"
            ) from error
        run_created = True
        os.fsync(root_descriptor)
        run_descriptor = os.open(run_name, _directory_flags(), dir_fd=root_descriptor)
        run_identity = _structural_identity(os.fstat(run_descriptor))
        os.fchmod(run_descriptor, 0o700)
        os.fsync(run_descriptor)
        opened = os.fstat(run_descriptor)
        named = os.stat(run_name, dir_fd=root_descriptor, follow_symlinks=False)
        if (
            not stat.S_ISDIR(opened.st_mode)
            or not stat.S_ISDIR(named.st_mode)
            or (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino)
            or stat.S_IMODE(opened.st_mode) != 0o700
            or opened.st_uid != os.getuid()
        ):
            raise ProbeError(
                "attempt-directory-unsafe", "attempt", "run-001 directory differs"
            )
        run_identity = _structural_identity(opened)
        attempt = Attempt(
            run_root=run_root,
            protocol_root=run_root.as_posix(),
            descriptor=run_descriptor,
            root_descriptor=root_descriptor,
            root_identity=root_identity,
            run_identity=run_identity,
            claim=None,
        )
        _validate_attempt_custody(attempt)
        _commit_attempt_claim_at(attempt, CLAIM_BYTES)
        run_descriptor = None
        root_descriptor = None
        return attempt
    except BaseException as error:  # rollback pre-claim; close post-claim
        if isinstance(error, ClaimedAttemptHandoff):
            if attempt is None or error.attempt is not attempt:
                raise ProbeError(
                    "attempt-custody-missing",
                    "attempt",
                    "claimed attempt handoff lost descriptor ownership",
                ) from error
            run_descriptor = None
            root_descriptor = None
            raise
        if attempt is not None and attempt.claim is not None:
            if attempt.setup_failure is None:
                attempt.setup_failure = _attempt_claim_failure(error)
            run_descriptor = None
            root_descriptor = None
            return attempt
        if not run_created:
            raise
        if run_descriptor is None:
            try:
                run_descriptor = os.open(
                    run_name, _directory_flags(), dir_fd=root_descriptor
                )
            except OSError as open_error:
                raise ProbeError(
                    "attempt-preclaim-residue",
                    "attempt",
                    "new run directory cannot be safely reopened",
                ) from open_error
        opened = os.fstat(run_descriptor)
        current = os.stat(run_name, dir_fd=root_descriptor, follow_symlinks=False)
        if run_identity is None:
            run_identity = _structural_identity(opened)
        if (
            run_identity is None
            or _structural_identity(opened) != run_identity
            or _structural_identity(current) != run_identity
        ):
            raise ProbeError(
                "attempt-directory-raced",
                "attempt",
                "new run directory changed during setup",
            ) from error
        try:
            os.stat(CLAIM_NAME, dir_fd=run_descriptor, follow_symlinks=False)
        except FileNotFoundError:
            try:
                os.rmdir(run_name, dir_fd=root_descriptor)
                os.fsync(root_descriptor)
            except OSError as rollback_error:
                raise ProbeError(
                    "attempt-preclaim-residue",
                    "attempt",
                    "preclaim run directory could not be rolled back",
                ) from rollback_error
            raise error
        raise
    finally:
        if run_descriptor is not None:
            os.close(run_descriptor)
        if root_descriptor is not None:
            os.close(root_descriptor)


def _create_attempt(root: Path, run_name: str) -> Attempt:
    if root != EVIDENCE_ROOT:
        raise ProbeError(
            "evidence-root-mismatch",
            "attempt",
            "attempt requires the exact frozen evidence root",
        )
    attempt = _create_attempt_at_root(root, run_name)
    attempt.protocol_root = TARGET_CAMPAIGN_ROOT_TEXT
    if attempt.run_root != TARGET_CAMPAIGN_ROOT and attempt.setup_failure is None:
        attempt.setup_failure = ProbeError(
            "campaign-root-mismatch", "attempt", "campaign root differs"
        )
    return attempt


def _acquire_lock(path: Path) -> HeldLock:
    if path != SHARED_LOCK_PATH:
        raise ProbeError(
            "exclusive-lock-path", "exclusivity", "shared lock path differs"
        )
    try:
        import fcntl
    except ImportError as error:
        raise ProbeError(
            "flock-unavailable", "exclusivity", "POSIX flock unavailable"
        ) from error
    canonical_parent = _safe_directory(path.parent, create=True)
    if canonical_parent != SHARED_LOCK_PATH.parent:
        raise ProbeError(
            "exclusive-lock-parent", "exclusivity", "shared lock parent differs"
        )
    directory_flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    try:
        parent_descriptor = os.open(canonical_parent, directory_flags)
    except OSError as error:
        raise ProbeError(
            "exclusive-lock-parent-open",
            "exclusivity",
            "shared lock parent cannot be opened safely",
        ) from error
    descriptor: int | None = None
    locked = False

    def discard() -> None:
        nonlocal descriptor, locked
        if descriptor is None:
            return
        if locked:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
            except BaseException:  # noqa: BLE001, S110
                pass
            locked = False
        try:
            os.close(descriptor)
        except BaseException:  # noqa: BLE001, S110
            pass
        descriptor = None

    try:
        parent_opened = os.fstat(parent_descriptor)
        parent_named = canonical_parent.lstat()
        if (
            not stat.S_ISDIR(parent_opened.st_mode)
            or (parent_opened.st_dev, parent_opened.st_ino)
            != (parent_named.st_dev, parent_named.st_ino)
            or canonical_parent.resolve(strict=True) != canonical_parent
        ):
            raise ProbeError(
                "exclusive-lock-parent-raced",
                "exclusivity",
                "shared lock parent identity differs",
            )
        base_flags = (
            os.O_RDWR | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        )
        created = False
        before: os.stat_result | None = None
        try:
            descriptor = os.open(
                path.name,
                base_flags | os.O_CREAT | os.O_EXCL,
                0o600,
                dir_fd=parent_descriptor,
            )
            created = True
        except FileExistsError:
            before = os.stat(path.name, dir_fd=parent_descriptor, follow_symlinks=False)
            if (
                not stat.S_ISREG(before.st_mode)
                or before.st_nlink != 1
                or stat.S_IMODE(before.st_mode) != 0o600
                or not hasattr(os, "getuid")
                or before.st_uid != os.getuid()
            ):
                raise ProbeError(
                    "exclusive-lock-unsafe",
                    "exclusivity",
                    "existing shared lock is unsafe",
                )
            descriptor = os.open(path.name, base_flags, dir_fd=parent_descriptor)
        assert descriptor is not None
        opened = os.fstat(descriptor)
        if before is not None and _fingerprint(opened) != _fingerprint(before):
            raise ProbeError(
                "exclusive-lock-raced",
                "exclusivity",
                "existing shared lock changed before open",
            )
        if created:
            if (
                not stat.S_ISREG(opened.st_mode)
                or opened.st_nlink != 1
                or not hasattr(os, "getuid")
                or opened.st_uid != os.getuid()
            ):
                raise ProbeError(
                    "exclusive-lock-unsafe", "exclusivity", "new shared lock is unsafe"
                )
            os.fchmod(descriptor, 0o600)
            opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_nlink != 1
            or stat.S_IMODE(opened.st_mode) != 0o600
            or not hasattr(os, "getuid")
            or opened.st_uid != os.getuid()
        ):
            raise ProbeError(
                "exclusive-lock-unsafe", "exclusivity", "shared lock is unsafe"
            )
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        locked = True
        opened = os.fstat(descriptor)
        named = os.stat(path.name, dir_fd=parent_descriptor, follow_symlinks=False)
        lexical_named = path.lstat()
        if (
            _fingerprint(named) != _fingerprint(opened)
            or _fingerprint(lexical_named) != _fingerprint(opened)
            or path.resolve(strict=True) != path
        ):
            raise ProbeError(
                "exclusive-lock-raced",
                "exclusivity",
                "shared lock identity changed",
            )
    except BlockingIOError as error:
        discard()
        raise ProbeError(
            "exclusive-lock-busy", "exclusivity", "shared lock is held"
        ) from error
    except ProbeError:
        discard()
        raise
    except OSError as error:
        discard()
        raise ProbeError(
            "exclusive-lock-unsafe", "exclusivity", "shared lock setup failed"
        ) from error
    except BaseException:
        discard()
        raise
    finally:
        try:
            os.close(parent_descriptor)
        except BaseException as error:
            discard()
            raise ProbeError(
                "exclusive-lock-parent-close",
                "exclusivity",
                "shared lock parent descriptor could not be closed",
            ) from error

    assert descriptor is not None
    acquired_identity = _fingerprint(opened)
    record: dict[str, object] = {
        "acquired": True,
        "mode_octal": "0600",
        "observation_window": (
            "acquired-before-pre-census-released-after-post-census-"
            "and-monitor-stop-before-receipt"
        ),
        "path": SHARED_LOCK_PATH_TEXT,
        "release_attempted": False,
        "release_completed": False,
        "release_error_type": None,
        "release_result": "pending",
        "shared_across_campaigns": True,
    }
    released = False

    def release() -> None:
        nonlocal released
        if released:
            return
        released = True
        record["release_attempted"] = True
        first_error: BaseException | None = None
        try:
            current = path.lstat()
            if (
                _fingerprint(current) != acquired_identity
                or path.resolve(strict=True) != path
            ):
                first_error = OSError("lock identity changed before release")
        except BaseException as error:  # noqa: BLE001
            first_error = error
        try:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        except BaseException as error:  # noqa: BLE001
            if first_error is None:
                first_error = error
        try:
            os.close(descriptor)
        except BaseException as error:  # noqa: BLE001
            if first_error is None:
                first_error = error
        if first_error is not None:
            record["release_error_type"] = type(first_error).__name__
            record["release_result"] = "error"
            raise first_error
        record["release_completed"] = True
        record["release_result"] = "released"

    return HeldLock(descriptor, record, release)


def _require_keys(
    value: object, expected: set[str], *, context: str
) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != expected:
        raise ProbeError("plan-schema-mismatch", "plan", f"{context} keys differ")
    return value


def _validate_plan_closed(plan: dict[str, object]) -> None:
    expected_root_keys = {
        "authority",
        "campaign_root",
        "claim_policy",
        "closure_policy",
        "compile_argv",
        "compile_command",
        "compiler_invocations",
        "d0r3_predecessor",
        "d0r4_v1_predecessor",
        "environment",
        "external_controls",
        "git_custody",
        "interpretation",
        "launch_counts",
        "launcher_custody",
        "limits",
        "outcome_policy",
        "preclaim_failure_policy",
        "repository_controls",
        "run_name",
        "schema",
        "sdk_readiness",
        "shared_lock_path",
        "source_files",
        "source_materializations",
        "state",
        "target_package",
        "target_repair",
        "version",
        "version_probe",
    }
    _require_keys(plan, expected_root_keys, context="plan")
    expected_claim = {
        "attempt_claim_name": CLAIM_NAME,
        "attempt_claim_text": CLAIM_BYTES.decode("ascii"),
        "fresh_o_excl_required": True,
        "outcome_selection_permitted": False,
        "plan_load_before_claim_required": True,
        "rerun_permitted": False,
        "run_root_creation_consumes_attempt": True,
    }
    expected_git = {
        "detached_head_required": True,
        "environment": dict(GIT_ENVIRONMENT),
        "executable": HOST_GIT_PATH_TEXT,
        "expected_origin": EXPECTED_ORIGIN,
        "global_options": list(GIT_GLOBAL_OPTIONS),
        "message_field_order": list(TAG_FIELD_ORDER),
        "message_narrative": TAG_NARRATIVE,
        "sole_annotated_tag": TARGET_SOURCE_TAG,
        "tag_values_are_dynamically_reconstructed": True,
        "tagger_identity": TAGGER_IDENTITY,
        "worktree_clean_required": True,
    }
    expected_interpretation = {
        "failure": FAILURE_OUTCOME_INTERPRETATION,
        "success": (
            "Records only that the exact repaired 3x1 WaferQEq target compiled "
            "under the recorded SDK 2.10/WSE-3 toolchain and produced a "
            "nonempty stable output tree."
        ),
        "success_authorizes_f0": False,
        "success_eligible_for_f0_closure": True,
        "success_authorizes_runtime_or_execution": False,
        "success_authorizes_science_or_performance": False,
    }
    expected_repository_controls = {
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
            "path": "tools/run_exp016_d0r4_target_compile_v2.py",
        },
        "verifier": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": "tools/verify_exp016_d0r4_target_compile_receipt_v2.py",
        },
        "version_probe": {
            "path": "tools/exp016_cslc_version_probe_v1",
            "sha256": "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd",
            "size_bytes": 456,
        },
    }
    if (
        plan["authority"] != AUTHORITY
        or plan["campaign_root"] != TARGET_CAMPAIGN_ROOT_TEXT
        or plan["claim_policy"] != expected_claim
        or plan["closure_policy"] != CLOSURE_POLICY
        or plan["compile_argv"] != list(COMPILE_ARGV)
        or plan["compile_command"] != DOCUMENTED_COMMAND
        or plan["compiler_invocations"] != 1
        or plan["d0r3_predecessor"] != D0R3_PREDECESSOR
        or plan["d0r4_v1_predecessor"] != D0R4_V1_PREDECESSOR
        or plan["environment"] != ENVIRONMENT_POLICY
        or plan["external_controls"] != list(CONTROL_SPECS)
        or plan["git_custody"] != expected_git
        or plan["interpretation"] != expected_interpretation
        or plan["launch_counts"] != {"runtime": 0, "simulator": 0, "wse": 0}
        or plan["launcher_custody"] != LAUNCHER_CUSTODY_POLICY
        or plan["limits"]
        != {
            "compile_timeout_seconds": COMPILE_TIMEOUT_SECONDS,
            "max_stream_bytes_per_stream": MAX_STREAM_BYTES,
            "max_tree_bytes": MAX_TREE_BYTES,
            "max_tree_entries": MAX_TREE_ENTRIES,
            "monitor_interval_milliseconds": 50,
            "version_timeout_seconds": VERSION_TIMEOUT_SECONDS,
        }
        or plan["outcome_policy"] != OUTCOME_POLICY
        or plan["preclaim_failure_policy"] != PRECLAIM_FAILURE_POLICY
        or plan["repository_controls"] != expected_repository_controls
        or plan["run_name"] != RUN_NAME
        or plan["schema"] != PLAN_SCHEMA
        or plan["sdk_readiness"] != SDK_READINESS_POLICY
        or plan["shared_lock_path"] != SHARED_LOCK_PATH_TEXT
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
        raise ProbeError("plan-contract-mismatch", "plan", "frozen plan differs")
    return
def _read_bound_file(path: Path, *, maximum: int) -> tuple[bytes, dict[str, object]]:
    before = _file_identity(path, maximum=maximum)
    raw = path.read_bytes()
    after = _file_identity(path, maximum=maximum)
    if (
        before != after
        or len(raw) != before["size_bytes"]
        or _sha(raw) != before["sha256"]
    ):
        raise ProbeError("file-raced", "identity", f"file changed: {path}")
    return raw, before


def _load_plan() -> tuple[dict[str, object], dict[str, object]]:
    raw, identity = _read_bound_file(PLAN_PATH, maximum=1024 * 1024)
    plan = _strict_json(raw, context="target compile plan")
    _validate_plan_closed(plan)
    if (
        plan.get("schema") != PLAN_SCHEMA
        or plan.get("version") != PLAN_VERSION
        or plan.get("state") != "prospectively-frozen-before-run-001"
        or plan.get("authority") != AUTHORITY
        or plan.get("compile_command") != DOCUMENTED_COMMAND
        or plan.get("compile_argv") != list(COMPILE_ARGV)
        or plan.get("run_name") != RUN_NAME
        or plan.get("campaign_root") != TARGET_CAMPAIGN_ROOT_TEXT
        or plan.get("shared_lock_path") != SHARED_LOCK_PATH_TEXT
        or plan.get("source_files") != PLAN_SOURCE_IDENTITIES
        or plan.get("external_controls") != list(CONTROL_SPECS)
        or plan.get("environment") != ENVIRONMENT_POLICY
        or plan.get("launcher_custody") != LAUNCHER_CUSTODY_POLICY
        or plan.get("sdk_readiness") != SDK_READINESS_POLICY
        or plan.get("d0r3_predecessor") != D0R3_PREDECESSOR
        or plan.get("d0r4_v1_predecessor") != D0R4_V1_PREDECESSOR
        or plan.get("preclaim_failure_policy") != PRECLAIM_FAILURE_POLICY
        or plan.get("closure_policy") != CLOSURE_POLICY
        or plan.get("outcome_policy") != OUTCOME_POLICY
        or plan.get("target_package") != TARGET_PACKAGE_POLICY
        or plan.get("target_repair") != TARGET_REPAIR_POLICY
        or plan.get("source_materializations") != 1
    ):
        raise ProbeError("plan-contract-mismatch", "plan", "frozen plan differs")
    zero_launches = plan.get("launch_counts")
    if zero_launches != {"runtime": 0, "simulator": 0, "wse": 0}:
        raise ProbeError("plan-authority-mismatch", "plan", "launch plan differs")
    return plan, identity


def _source_snapshot() -> list[dict[str, object]]:
    records = []
    for name, expected in sorted(SOURCE_IDENTITIES.items()):
        source_path = (
            PACKAGE_FREEZE_PATH
            if name == PACKAGE_FREEZE_WORK_NAME
            else SOURCE_ROOT.joinpath(*PurePosixPath(name).parts)
        )
        repository_relative = (
            "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
            if name == PACKAGE_FREEZE_WORK_NAME
            else (
                "experiments/016_generic_csl_backend/d0r4_target_v2/package/"
                + name
            )
        )
        records.append(
            {
                **_file_identity(
                    source_path,
                    expected_sha256=str(expected["sha256"]),
                    expected_size=int(expected["size_bytes"]),
                    expected_mode="0644",
                    maximum=1024 * 1024,
                ),
                "relative_path": repository_relative,
            }
        )
    return records


def _control_snapshot() -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for expected in CONTROL_SPECS:
        role = str(expected["role"])
        if role.startswith("in_sif_"):
            result.append(dict(expected))
            continue
        if role in LINKED_CONTROL_ROLES:
            path = Path(str(expected["path"]))
            try:
                before = path.lstat()
                link_text = os.readlink(path)
            except OSError as error:
                if role == "singularity_alias":
                    raise ProbeError(
                        "singularity-alias-unavailable",
                        "controls",
                        "qualified linked control cannot be inspected: singularity_alias",
                    ) from error
                raise ProbeError(
                    "host-python-unavailable",
                    "controls",
                    "qualified linked control cannot be inspected: host_python",
                ) from error
            if (
                not stat.S_ISLNK(before.st_mode)
                or before.st_nlink != 1
                or link_text != expected["link_text"]
                or str(path.resolve(strict=True)) != expected["resolved_path"]
            ):
                if role == "singularity_alias":
                    raise ProbeError(
                        "singularity-alias-mismatch",
                        "controls",
                        "qualified linked control differs: singularity_alias",
                    )
                raise ProbeError(
                    "host-python-mismatch",
                    "controls",
                    "qualified linked control differs: host_python",
                )
            identity = _file_identity(
                path.resolve(strict=True),
                expected_sha256=str(expected["sha256"]),
                expected_size=int(expected["size_bytes"]),
                expected_mode=str(expected["mode_octal"]),
                maximum=int(expected["size_bytes"]),
            )
            after = path.lstat()
            if (
                _fingerprint(before) != _fingerprint(after)
                or os.readlink(path) != link_text
            ):
                if role == "singularity_alias":
                    raise ProbeError(
                        "singularity-alias-raced",
                        "controls",
                        "qualified linked control changed during capture: singularity_alias",
                    )
                raise ProbeError(
                    "host-python-raced",
                    "controls",
                    "qualified linked control changed during capture: host_python",
                )
            result.append(
                {
                    **identity,
                    "link_text": link_text,
                    "path": str(path),
                    "role": role,
                }
            )
            continue
        path = (
            VERSION_PROBE_PATH
            if role == "version_probe"
            else Path(str(expected["path"]))
        )
        identity = _file_identity(
            path,
            expected_sha256=str(expected["sha256"]),
            expected_size=int(expected["size_bytes"]),
            expected_mode=str(expected["mode_octal"]),
            maximum=int(expected["size_bytes"]),
        )
        if identity["resolved_path"] != expected["resolved_path"]:
            raise ProbeError(
                "control-resolution-mismatch",
                "controls",
                f"external control resolution differs: {role}",
            )
        identity["role"] = role
        result.append(identity)
    return result


def _validate_production_startup() -> None:
    if dict(os.environ) != RUNNER_STARTUP_ENVIRONMENT:
        raise ProbeError(
            "runner-startup-environment-mismatch",
            "environment",
            "production runner environment is not the exact frozen literal",
        )
    if (
        sys.executable != HOST_PYTHON_PATH_TEXT
        or sys.flags.isolated != 1
        or sys.flags.dont_write_bytecode != 1
    ):
        raise ProbeError(
            "host-python-invocation-mismatch",
            "platform",
            "production runner is not isolated under the frozen host Python",
        )
    expected = next(
        record for record in CONTROL_SPECS if record["role"] == "host_python"
    )
    path = HOST_PYTHON_PATH
    try:
        before = path.lstat()
        link_text = os.readlink(path)
        resolved = path.resolve(strict=True)
        identity = _file_identity(
            resolved,
            expected_sha256=str(expected["sha256"]),
            expected_size=int(expected["size_bytes"]),
            expected_mode=str(expected["mode_octal"]),
            maximum=int(expected["size_bytes"]),
        )
        after = path.lstat()
    except (OSError, ProbeError) as error:
        raise ProbeError(
            "host-python-control-mismatch",
            "platform",
            "frozen host Python control cannot be authenticated",
        ) from error
    if (
        not stat.S_ISLNK(before.st_mode)
        or before.st_nlink != 1
        or link_text != expected["link_text"]
        or str(resolved) != expected["resolved_path"]
        or identity["resolved_path"] != expected["resolved_path"]
        or _fingerprint(before) != _fingerprint(after)
        or os.readlink(path) != link_text
    ):
        raise ProbeError(
            "host-python-control-mismatch",
            "platform",
            "frozen host Python control differs",
        )


def _directory_root_identity(
    path: Path, *, expected_mode: str | None = None
) -> dict[str, object]:
    resolved = path.resolve(strict=True)
    info = path.lstat()
    mode = f"{stat.S_IMODE(info.st_mode):04o}"
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ProbeError(
            "custody-directory-unsafe", "custody", f"unsafe directory: {path}"
        )
    if expected_mode is not None and os.name == "posix" and mode != expected_mode:
        raise ProbeError(
            "custody-directory-mode", "custody", f"directory mode differs: {path}"
        )
    if hasattr(os, "getuid") and info.st_uid != os.getuid():
        raise ProbeError(
            "custody-directory-owner", "custody", f"directory owner differs: {path}"
        )
    return {
        "device": int(info.st_dev),
        "inode": int(info.st_ino),
        "mode_octal": mode,
        "path": str(path),
        "resolved_path": str(resolved),
        "uid": int(getattr(info, "st_uid", 0)),
    }


def _directory_entry_row(info: os.stat_result, relative: str) -> dict[str, object]:
    return {
        "ctime_ns": int(getattr(info, "st_ctime_ns", 0)),
        "device": int(info.st_dev),
        "inode": int(info.st_ino),
        "mode_octal": f"{stat.S_IMODE(info.st_mode):04o}",
        "mtime_ns": int(getattr(info, "st_mtime_ns", 0)),
        "nlink": int(info.st_nlink),
        "path": relative,
        "size_bytes": int(info.st_size),
        "uid": int(getattr(info, "st_uid", 0)),
    }


def _bounded_directory_observation(
    root: Path,
    *,
    expected_mode: str | None = None,
    maximum_entries: int = MAX_TREE_ENTRIES,
) -> dict[str, object]:
    before = _directory_root_identity(root, expected_mode=expected_mode)
    rows: list[dict[str, object]] = []
    if os.name == "posix":
        flags = (
            os.O_RDONLY
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
        root_descriptor = os.open(root, flags)
        pending: list[tuple[int, str]] = [(root_descriptor, "")]
        try:
            opened_root = os.fstat(root_descriptor)
            if (opened_root.st_dev, opened_root.st_ino) != (
                before["device"],
                before["inode"],
            ):
                raise ProbeError(
                    "directory-root-raced", "custody", f"directory raced: {root}"
                )
            while pending:
                descriptor, prefix = pending.pop()
                try:
                    directory_before = os.fstat(descriptor)
                    with os.scandir(descriptor) as iterator:
                        names = sorted(entry.name for entry in iterator)
                    for name in names:
                        relative = f"{prefix}/{name}" if prefix else name
                        _safe_relative(relative)
                        info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
                        row = _directory_entry_row(info, relative)
                        if (
                            stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)
                        ) and stat.S_IMODE(info.st_mode) & 0o022:
                            raise ProbeError(
                                "sdk-entry-writable-by-others",
                                "custody",
                                f"SDK entry is group/other writable: {relative}",
                            )
                        if stat.S_ISDIR(info.st_mode):
                            child = os.open(name, flags, dir_fd=descriptor)
                            child_info = os.fstat(child)
                            if (child_info.st_dev, child_info.st_ino) != (
                                info.st_dev,
                                info.st_ino,
                            ):
                                os.close(child)
                                raise ProbeError(
                                    "directory-inventory-raced",
                                    "custody",
                                    f"directory entry raced: {relative}",
                                )
                            row["type"] = "directory"
                            pending.append((child, relative))
                        elif stat.S_ISREG(info.st_mode):
                            row["type"] = "file"
                        elif stat.S_ISLNK(info.st_mode):
                            link_text = os.readlink(name, dir_fd=descriptor)
                            if len(link_text.encode("utf-8", errors="strict")) > 4096:
                                raise ProbeError(
                                    "directory-link-too-large",
                                    "custody",
                                    f"link too large: {relative}",
                                )
                            row["link_text"] = link_text
                            row["type"] = "symlink"
                        else:
                            raise ProbeError(
                                "directory-entry-unsafe",
                                "custody",
                                f"unsupported entry: {relative}",
                            )
                        rows.append(row)
                        if len(rows) > maximum_entries:
                            raise ProbeError(
                                "directory-inventory-bounds",
                                "custody",
                                "directory exceeds bound",
                            )
                    if _fingerprint(os.fstat(descriptor)) != _fingerprint(
                        directory_before
                    ):
                        raise ProbeError(
                            "directory-inventory-raced",
                            "custody",
                            f"directory changed while observed: {prefix}",
                        )
                finally:
                    os.close(descriptor)
        finally:
            for descriptor, _prefix in pending:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
    else:
        pending_paths: list[tuple[Path, str]] = [(root, "")]
        while pending_paths:
            directory, prefix = pending_paths.pop()
            directory_before = directory.lstat()
            entries = sorted(os.scandir(directory), key=lambda entry: entry.name)
            for entry in entries:
                relative = f"{prefix}/{entry.name}" if prefix else entry.name
                _safe_relative(relative)
                path = Path(entry.path)
                info = path.lstat()
                row = _directory_entry_row(info, relative)
                if (
                    stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)
                ) and stat.S_IMODE(info.st_mode) & 0o022:
                    raise ProbeError(
                        "sdk-entry-writable-by-others",
                        "custody",
                        f"SDK entry is group/other writable: {relative}",
                    )
                if stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode):
                    row["type"] = "directory"
                    pending_paths.append((path, relative))
                elif stat.S_ISREG(info.st_mode):
                    row["type"] = "file"
                elif stat.S_ISLNK(info.st_mode):
                    row["link_text"] = os.readlink(path)
                    row["type"] = "symlink"
                else:
                    raise ProbeError(
                        "directory-entry-unsafe", "custody", f"unsupported: {path}"
                    )
                rows.append(row)
                if len(rows) > maximum_entries:
                    raise ProbeError(
                        "directory-inventory-bounds",
                        "custody",
                        "directory exceeds bound",
                    )
            if _fingerprint(directory.lstat()) != _fingerprint(directory_before):
                raise ProbeError(
                    "directory-inventory-raced",
                    "custody",
                    f"directory raced: {directory}",
                )
    rows.sort(key=lambda row: str(row["path"]))
    after = _directory_root_identity(root, expected_mode=expected_mode)
    if before != after:
        raise ProbeError("directory-root-raced", "custody", f"directory raced: {root}")
    return {
        "entries": rows,
        "entry_count": len(rows),
        "root": before,
        "tree_sha256": _sha(_canonical(rows)),
    }


def _launcher_custody_snapshot() -> dict[str, object]:
    shadows = [f"{SDK_DIRECTORY_TEXT}/{name}" for name in SDK_SHADOW_NAMES]
    if any(os.path.lexists(path) for path in shadows):
        raise ProbeError(
            "sdk-path-shadowed", "controls", "SDK launcher path is shadowed"
        )
    sif_candidates = sorted(
        path.resolve(strict=True) for path in SDK_DIRECTORY.glob("*.sif")
    )
    if sif_candidates != [SIF_PATH]:
        raise ProbeError(
            "sdk-sif-set-mismatch", "controls", "SDK SIF candidate set differs"
        )
    singularity = shutil.which("singularity", path=TARGET_ENVIRONMENT_LITERAL["PATH"])
    if singularity != SINGULARITY_PATH_TEXT:
        raise ProbeError(
            "singularity-resolution-mismatch",
            "controls",
            "singularity PATH resolution differs",
        )
    return {
        "control_provenance": dict(CONTROL_PROVENANCE),
        "g1l_external_tcb_sha256": G1L_EXTERNAL_TCB_SHA256,
        "sdk_directory": _bounded_directory_observation(
            SDK_DIRECTORY, expected_mode="0755"
        ),
        "sdk_shadow_paths_absent": shadows,
        "singularity_path_resolution": singularity,
        "sole_sdk_sif": SIF_PATH_TEXT,
    }


def _source_input_path(name: str) -> Path:
    relative = PurePosixPath(name)
    if relative.is_absolute() or not relative.parts or any(
        part in {"", ".", ".."} for part in relative.parts
    ):
        raise ProbeError("source-path-invalid", "source", "source path is unsafe")
    if name == PACKAGE_FREEZE_WORK_NAME:
        return PACKAGE_FREEZE_PATH
    return SOURCE_ROOT.joinpath(*relative.parts)


def _open_workspace_parent_at(
    root_descriptor: int,
    name: str,
    *,
    create: bool,
) -> tuple[int, list[int], str]:
    relative = PurePosixPath(name)
    if relative.is_absolute() or not relative.parts or any(
        part in {"", ".", ".."} for part in relative.parts
    ):
        raise ProbeError("source-path-invalid", "source", "source path is unsafe")
    current = root_descriptor
    opened: list[int] = []
    try:
        for part in relative.parts[:-1]:
            if create:
                try:
                    os.mkdir(part, mode=0o700, dir_fd=current)
                    os.fsync(current)
                except FileExistsError:
                    pass
            descriptor = os.open(part, _directory_flags(), dir_fd=current)
            info = os.fstat(descriptor)
            if (
                not stat.S_ISDIR(info.st_mode)
                or stat.S_IMODE(info.st_mode) != 0o700
                or info.st_uid != os.getuid()
            ):
                os.close(descriptor)
                raise ProbeError(
                    "workspace-unsafe",
                    "source",
                    "workspace package directory custody differs",
                )
            opened.append(descriptor)
            current = descriptor
        return current, opened, relative.parts[-1]
    except BaseException:
        for descriptor in reversed(opened):
            os.close(descriptor)
        raise


def _workspace_file_identity_at(
    root_descriptor: int,
    name: str,
    display: str,
    expected: dict[str, object],
) -> dict[str, object]:
    parent, opened, basename = _open_workspace_parent_at(
        root_descriptor, name, create=False
    )
    try:
        return _file_identity_at(
            parent,
            basename,
            display,
            expected_sha256=str(expected["sha256"]),
            expected_size=int(expected["size_bytes"]),
            expected_mode="0600",
            maximum=1024 * 1024,
        )
    finally:
        for descriptor in reversed(opened):
            os.close(descriptor)


def _prepare_workspace(attempt: Attempt) -> Workspace:
    work = attempt.run_root / "source"
    protocol_work = f"{attempt.protocol_root}/source"
    if os.name != "posix" or attempt.descriptor is None:
        work.mkdir(mode=0o700)
        work = _safe_directory(work)
        for name, expected in sorted(SOURCE_IDENTITIES.items()):
            raw, _identity = _read_bound_file(
                _source_input_path(name), maximum=1024 * 1024
            )
            if len(raw) != expected["size_bytes"] or _sha(raw) != expected["sha256"]:
                raise ProbeError(
                    "source-copy-input-mismatch", "source", f"{name} differs"
                )
            destination = work.joinpath(*PurePosixPath(name).parts)
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            _write_exclusive(destination, raw)
        records = []
        for name, expected in sorted(SOURCE_IDENTITIES.items()):
            record = _file_identity(
                work.joinpath(*PurePosixPath(name).parts),
                expected_sha256=str(expected["sha256"]),
                expected_size=int(expected["size_bytes"]),
                expected_mode="0600",
                maximum=1024 * 1024,
            )
            record["mode_octal"] = "0600"
            record["path"] = f"{protocol_work}/{name}"
            record["resolved_path"] = f"{protocol_work}/{name}"
            record["relative_path"] = name
            records.append(record)
        return Workspace(work, protocol_work, None, records, None)

    os.mkdir("source", mode=0o700, dir_fd=attempt.descriptor)
    os.fsync(attempt.descriptor)
    descriptor = os.open("source", _directory_flags(), dir_fd=attempt.descriptor)
    try:
        os.fchmod(descriptor, 0o700)
        os.fsync(descriptor)
        opened = os.fstat(descriptor)
        named = os.stat("source", dir_fd=attempt.descriptor, follow_symlinks=False)
        if (
            not stat.S_ISDIR(opened.st_mode)
            or (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino)
            or stat.S_IMODE(opened.st_mode) != 0o700
            or opened.st_uid != os.getuid()
        ):
            raise ProbeError("workspace-unsafe", "source", "workspace custody differs")
        identity = _fingerprint(opened)
        records = []
        for name, expected in sorted(SOURCE_IDENTITIES.items()):
            raw, _source_identity = _read_bound_file(
                _source_input_path(name), maximum=1024 * 1024
            )
            if len(raw) != expected["size_bytes"] or _sha(raw) != expected["sha256"]:
                raise ProbeError(
                    "source-copy-input-mismatch", "source", f"{name} differs"
                )
            parent, opened, basename = _open_workspace_parent_at(
                descriptor, name, create=True
            )
            try:
                record = _write_exclusive_at(
                    parent, basename, f"{protocol_work}/{name}", raw
                )
            finally:
                for opened_descriptor in reversed(opened):
                    os.close(opened_descriptor)
            record["relative_path"] = name
            records.append(record)
        return Workspace(work, protocol_work, descriptor, records, identity)
    except BaseException:
        os.close(descriptor)
        raise


def _run_root_text(run_root: Attempt | Path) -> str:
    if isinstance(run_root, Attempt):
        return run_root.protocol_root
    if run_root == TARGET_CAMPAIGN_ROOT:
        return TARGET_CAMPAIGN_ROOT_TEXT
    return run_root.as_posix()


def _expected_compiler_environment(run_root: Attempt | Path) -> dict[str, str]:
    root_text = _run_root_text(run_root)
    return {
        "APPTAINER_CACHEDIR": f"{root_text}/apptainer-cache",
        "APPTAINER_TMPDIR": f"{root_text}/apptainer-tmp",
        "CEREBRAS_INSTALL_PATH": SDK_DIRECTORY_TEXT,
        "HOME": f"{root_text}/home",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": f"{SDK_DIRECTORY_TEXT}:/usr/bin:/bin",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
        "PYTHONNOUSERSITE": "1",
        "TMPDIR": f"{root_text}/tmp",
        "TZ": "UTC",
    }


def _validate_compiler_environment(
    environment: dict[str, str], run_root: Attempt | Path
) -> None:
    expected = _expected_compiler_environment(run_root)
    if environment != expected:
        raise ProbeError(
            "compiler-environment-mismatch",
            "environment",
            "compiler environment is not the exact frozen literal",
        )
    if any(name in environment for name in ABSENT_ENVIRONMENT_VARIABLES):
        raise ProbeError(
            "compiler-environment-import-path",
            "environment",
            "import-path variables must remain absent",
        )
    if not environment["TMPDIR"]:
        raise ProbeError(
            "compiler-environment-tmpdir",
            "environment",
            "TMPDIR must be nonempty",
        )


def _compiler_environment(attempt: Attempt) -> dict[str, str]:
    environment = _expected_compiler_environment(attempt)
    names = ("apptainer-cache", "apptainer-tmp", "home", "tmp")
    if os.name == "posix" and attempt.descriptor is not None:
        for name in names:
            os.mkdir(name, mode=0o700, dir_fd=attempt.descriptor)
            os.fsync(attempt.descriptor)
            descriptor = os.open(name, _directory_flags(), dir_fd=attempt.descriptor)
            try:
                os.fchmod(descriptor, 0o700)
                os.fsync(descriptor)
                opened = os.fstat(descriptor)
                named = os.stat(name, dir_fd=attempt.descriptor, follow_symlinks=False)
                if (
                    not stat.S_ISDIR(opened.st_mode)
                    or (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino)
                    or stat.S_IMODE(opened.st_mode) != 0o700
                    or opened.st_uid != os.getuid()
                ):
                    raise ProbeError(
                        "environment-directory-unsafe",
                        "environment",
                        f"environment directory differs: {name}",
                    )
            finally:
                os.close(descriptor)
    else:
        for name in names:
            path = attempt.run_root / name
            path.mkdir(mode=0o700)
            _safe_directory(path)
    _validate_compiler_environment(environment, attempt)
    return environment


def _tmpdir_snapshot(run_root: Attempt | Path) -> dict[str, object]:
    path = run_root.run_root if isinstance(run_root, Attempt) else run_root
    snapshot = _bounded_directory_observation(
        path / "tmp", expected_mode="0700", maximum_entries=MAX_TREE_ENTRIES
    )
    if isinstance(run_root, Attempt):
        protocol_path = f"{run_root.protocol_root}/tmp"
        snapshot["root"]["path"] = protocol_path
        snapshot["root"]["resolved_path"] = protocol_path
    return snapshot


def _forbidden_environment() -> tuple[list[str], list[str]]:
    keys = sorted(key for key in ENDPOINT_KEYS if key in os.environ)
    aliases = sorted(
        key
        for key in os.environ
        if any(key.startswith(prefix) for prefix in ENDPOINT_PREFIXES)
        and key.removeprefix(next(p for p in ENDPOINT_PREFIXES if key.startswith(p)))
        in ENDPOINT_KEYS
    )
    return keys, aliases


class _Capture:
    def __init__(self, maximum: int, overflow: threading.Event) -> None:
        self.maximum = maximum
        self.overflow = overflow
        self.prefix = bytearray()
        self.total = 0
        self.digest = hashlib.sha256()
        self.complete = False
        self.lock = threading.Lock()

    def read(self, stream: object) -> None:
        try:
            while True:
                chunk = stream.read(65536)
                if not chunk:
                    with self.lock:
                        self.complete = True
                    return
                with self.lock:
                    self.total += len(chunk)
                    self.digest.update(chunk)
                    room = self.maximum - len(self.prefix)
                    if room > 0:
                        self.prefix.extend(chunk[:room])
                    if self.total > self.maximum:
                        self.overflow.set()
        finally:
            try:
                stream.close()
            except (OSError, ValueError):
                pass

    def snapshot(self) -> tuple[bytes, int, str, bool, bool]:
        with self.lock:
            return (
                bytes(self.prefix),
                self.total,
                self.digest.copy().hexdigest(),
                self.total > self.maximum,
                self.complete,
            )


def _group_exists(group: int) -> bool:
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _terminate_group(process: subprocess.Popen[bytes]) -> str:
    if os.name != "posix":
        process.kill()
        return "leader-killed-descendants-uncontained"
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return "process-group-absent"
    deadline = time.monotonic() + 0.1
    while time.monotonic() < deadline and _group_exists(process.pid):
        time.sleep(0.01)
    if not _group_exists(process.pid):
        return "sigterm-process-group-exited"
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        return "sigterm-process-group-exited"
    deadline = time.monotonic() + 0.25
    while time.monotonic() < deadline and _group_exists(process.pid):
        time.sleep(0.01)
    return (
        "sigkill-process-group-exited"
        if not _group_exists(process.pid)
        else "sigkill-process-group-still-present"
    )


def _run_bounded_process(
    argv: tuple[str, ...],
    cwd: Path,
    timeout_seconds: int,
    max_stream_bytes: int,
    environment: dict[str, str],
) -> ProcessResult:
    started_utc = _utc_now()
    started_ns = time.monotonic_ns()
    try:
        process = subprocess.Popen(
            argv,
            cwd=cwd,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            start_new_session=(os.name == "posix"),
        )
    except OSError as error:
        diagnostic = f"{type(error).__name__}: {error}".encode(
            "utf-8", errors="backslashreplace"
        )
        return ProcessResult(
            started_utc,
            _utc_now(),
            time.monotonic_ns() - started_ns,
            None,
            b"",
            diagnostic,
            0,
            len(diagnostic),
            _sha(b""),
            _sha(diagnostic),
            False,
            False,
            False,
            False,
            True,
            False,
            "not-started",
        )
    assert process.stdout is not None and process.stderr is not None
    overflow = threading.Event()
    stdout = _Capture(max_stream_bytes, overflow)
    stderr = _Capture(max_stream_bytes, overflow)
    threads = (
        threading.Thread(target=stdout.read, args=(process.stdout,), daemon=True),
        threading.Thread(target=stderr.read, args=(process.stderr,), daemon=True),
    )
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + timeout_seconds
    timed_out = False
    complete_within_deadline = False
    while True:
        streams_complete = stdout.snapshot()[4] and stderr.snapshot()[4]
        if overflow.is_set():
            break
        if process.poll() is not None and streams_complete:
            complete_within_deadline = True
            break
        if time.monotonic() >= deadline:
            timed_out = True
            break
        time.sleep(0.01)
    termination_attempted = False
    termination_result = "not-needed"
    if timed_out or overflow.is_set() or process.poll() is None:
        termination_attempted = True
        termination_result = _terminate_group(process)
    for thread in threads:
        thread.join(timeout=0.25)
    out = stdout.snapshot()
    err = stderr.snapshot()
    return ProcessResult(
        started_utc,
        _utc_now(),
        time.monotonic_ns() - started_ns,
        process.returncode,
        out[0],
        err[0],
        out[1],
        err[1],
        out[2],
        err[2],
        out[3],
        err[3],
        timed_out,
        overflow.is_set(),
        complete_within_deadline and out[4] and err[4],
        termination_attempted,
        termination_result,
    )


def _stream_record(
    payload: bytes, total: int, digest: str, truncated: bool
) -> dict[str, object]:
    return {
        "captured_base64": base64.b64encode(payload).decode("ascii"),
        "captured_bytes": len(payload),
        "sha256": digest,
        "total_bytes": total,
        "truncated": truncated,
    }


def _process_record(
    result: ProcessResult,
    *,
    argv: tuple[str, ...],
    cwd: Path,
    protocol_cwd: str | None = None,
) -> dict[str, object]:
    return {
        "argv": list(argv),
        "capture_complete": result.capture_complete,
        "cwd": protocol_cwd if protocol_cwd is not None else cwd.as_posix(),
        "duration_ns": result.duration_ns,
        "ended_utc": result.ended_utc,
        "exit_status": result.exit_status,
        "group_termination_attempted": result.group_termination_attempted,
        "group_termination_result": result.group_termination_result,
        "output_limit_exceeded": result.output_limit_exceeded,
        "shell": False,
        "started_utc": result.started_utc,
        "stderr": _stream_record(
            result.stderr,
            result.stderr_total_bytes,
            result.stderr_sha256,
            result.stderr_truncated,
        ),
        "stdout": _stream_record(
            result.stdout,
            result.stdout_total_bytes,
            result.stdout_sha256,
            result.stdout_truncated,
        ),
        "timed_out": result.timed_out,
    }


def _process_clean(result: ProcessResult) -> bool:
    return (
        result.capture_complete
        and not result.timed_out
        and not result.output_limit_exceeded
        and not result.stdout_truncated
        and not result.stderr_truncated
        and not result.group_termination_attempted
        and result.group_termination_result == "not-needed"
        and type(result.exit_status) is int
        and result.exit_status >= 0
    )


def _safe_relative(name: str) -> PurePosixPath:
    parsed = PurePosixPath(name)
    if (
        not name
        or "\\" in name
        or parsed.is_absolute()
        or "." in parsed.parts
        or ".." in parsed.parts
        or str(parsed) != name
    ):
        raise ProbeError("output-path-unsafe", "output", f"unsafe path {name!r}")
    return parsed


def _output_inventory_path(work: Path) -> dict[str, object]:
    root = work / "out"
    if not root.exists() and not root.is_symlink():
        empty = {"directories": [], "files": []}
        return {
            **empty,
            "entry_count": 0,
            "exists": False,
            "root": None,
            "total_bytes": 0,
            "tree_sha256": _sha(_canonical(empty)),
        }
    root_info = root.lstat()
    if stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
        raise ProbeError("output-root-unsafe", "output", "out is not a directory")
    resolved = root.resolve(strict=True)
    directories: list[dict[str, object]] = []
    candidates: list[tuple[str, Path, os.stat_result]] = []
    entries = 0
    declared_bytes = 0

    def traversal_error(error: OSError) -> None:
        raise ProbeError(
            "output-traversal-failed", "output", "output traversal failed"
        ) from error

    for directory, names, files in os.walk(
        root, followlinks=False, onerror=traversal_error
    ):
        names.sort()
        files.sort()
        directory_path = Path(directory)
        for name in names:
            path = directory_path / name
            relative = path.relative_to(root).as_posix()
            _safe_relative(relative)
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise ProbeError("output-entry-unsafe", "output", f"unsafe: {path}")
            if path.resolve(strict=True).is_relative_to(resolved) is False:
                raise ProbeError("output-entry-escape", "output", f"escape: {path}")
            directories.append(
                {"mode_octal": f"{stat.S_IMODE(info.st_mode):04o}", "path": relative}
            )
        for name in files:
            path = directory_path / name
            relative = path.relative_to(root).as_posix()
            _safe_relative(relative)
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
                raise ProbeError("output-entry-unsafe", "output", f"unsafe: {path}")
            candidates.append((relative, path, info))
            declared_bytes += int(info.st_size)
        entries += len(names) + len(files)
        if entries > MAX_TREE_ENTRIES or declared_bytes > MAX_TREE_BYTES:
            raise ProbeError("output-tree-bounds", "output", "output exceeds bounds")
    records = []
    total = 0
    for relative, path, info in sorted(candidates):
        identity = _file_identity(
            path,
            expected_size=int(info.st_size),
            maximum=MAX_TREE_BYTES - total,
        )
        total += int(identity["size_bytes"])
        records.append(
            {
                "mode_octal": identity["mode_octal"],
                "path": relative,
                "sha256": identity["sha256"],
                "size_bytes": identity["size_bytes"],
            }
        )
    tree = {"directories": directories, "files": records}
    return {
        **tree,
        "entry_count": entries,
        "exists": True,
        "root": {
            "device": int(root_info.st_dev),
            "inode": int(root_info.st_ino),
            "mode_octal": f"{stat.S_IMODE(root_info.st_mode):04o}",
            "path": root.as_posix(),
            "uid": int(getattr(root_info, "st_uid", 0)),
        },
        "total_bytes": total,
        "tree_sha256": _sha(_canonical(tree)),
    }


def _output_inventory(workspace: Workspace) -> dict[str, object]:
    """Inventory ``out`` beneath a held work descriptor without path traversal."""

    if os.name != "posix" or workspace.descriptor is None:
        return _output_inventory_path(workspace.path)
    try:
        named_root = os.stat("out", dir_fd=workspace.descriptor, follow_symlinks=False)
    except FileNotFoundError:
        empty = {"directories": [], "files": []}
        return {
            **empty,
            "entry_count": 0,
            "exists": False,
            "root": None,
            "total_bytes": 0,
            "tree_sha256": _sha(_canonical(empty)),
        }
    if not stat.S_ISDIR(named_root.st_mode):
        raise ProbeError("output-root-unsafe", "output", "out is not a directory")
    root_descriptor = os.open("out", _directory_flags(), dir_fd=workspace.descriptor)
    opened_root = os.fstat(root_descriptor)
    if not stat.S_ISDIR(opened_root.st_mode) or (
        opened_root.st_dev,
        opened_root.st_ino,
    ) != (named_root.st_dev, named_root.st_ino):
        os.close(root_descriptor)
        raise ProbeError("output-root-raced", "output", "out root raced")

    root_record = {
        "device": int(opened_root.st_dev),
        "inode": int(opened_root.st_ino),
        "mode_octal": f"{stat.S_IMODE(opened_root.st_mode):04o}",
        "path": f"{workspace.protocol_path}/out",
        "uid": int(opened_root.st_uid),
    }
    directories: list[dict[str, object]] = []
    files: list[dict[str, object]] = []
    pending: list[tuple[int, str]] = [(root_descriptor, "")]
    entries = 0
    total = 0
    try:
        while pending:
            descriptor, prefix = pending.pop()
            try:
                directory_before = os.fstat(descriptor)
                with os.scandir(descriptor) as iterator:
                    names = sorted(entry.name for entry in iterator)
                for name in names:
                    relative = f"{prefix}/{name}" if prefix else name
                    _safe_relative(relative)
                    if len(relative.encode("utf-8", errors="strict")) > 4096:
                        raise ProbeError(
                            "output-path-too-large",
                            "output",
                            "output path exceeds bound",
                        )
                    entries += 1
                    if entries > MAX_TREE_ENTRIES:
                        raise ProbeError(
                            "output-tree-bounds", "output", "output exceeds bounds"
                        )
                    info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
                    if stat.S_ISDIR(info.st_mode):
                        child = os.open(name, _directory_flags(), dir_fd=descriptor)
                        try:
                            child_info = os.fstat(child)
                            if not stat.S_ISDIR(child_info.st_mode) or (
                                child_info.st_dev,
                                child_info.st_ino,
                            ) != (info.st_dev, info.st_ino):
                                raise ProbeError(
                                    "output-entry-raced",
                                    "output",
                                    f"output directory raced: {relative}",
                                )
                        except BaseException:
                            os.close(child)
                            raise
                        directories.append(
                            {
                                "mode_octal": (
                                    f"{stat.S_IMODE(child_info.st_mode):04o}"
                                ),
                                "path": relative,
                            }
                        )
                        pending.append((child, relative))
                    elif stat.S_ISREG(info.st_mode):
                        if int(info.st_size) > MAX_TREE_BYTES - total:
                            raise ProbeError(
                                "output-tree-bounds",
                                "output",
                                "output exceeds byte bound",
                            )
                        identity = _file_identity_at(
                            descriptor,
                            name,
                            f"{workspace.protocol_path}/out/{relative}",
                            expected_size=int(info.st_size),
                            maximum=MAX_TREE_BYTES - total,
                        )
                        total += int(identity["size_bytes"])
                        files.append(
                            {
                                "mode_octal": identity["mode_octal"],
                                "path": relative,
                                "sha256": identity["sha256"],
                                "size_bytes": identity["size_bytes"],
                            }
                        )
                    else:
                        raise ProbeError(
                            "output-entry-unsafe",
                            "output",
                            f"unsafe output entry: {relative}",
                        )
                if _fingerprint(os.fstat(descriptor)) != _fingerprint(directory_before):
                    raise ProbeError(
                        "output-directory-raced",
                        "output",
                        f"output directory changed: {prefix or '.'}",
                    )
            finally:
                os.close(descriptor)
    finally:
        for descriptor, _prefix in pending:
            try:
                os.close(descriptor)
            except OSError:
                pass
    named_after = os.stat("out", dir_fd=workspace.descriptor, follow_symlinks=False)
    if _fingerprint(named_after) != _fingerprint(opened_root):
        raise ProbeError("output-root-raced", "output", "out root changed")
    directories.sort(key=lambda row: str(row["path"]))
    files.sort(key=lambda row: str(row["path"]))
    tree = {"directories": directories, "files": files}
    return {
        **tree,
        "entry_count": entries,
        "exists": True,
        "root": root_record,
        "total_bytes": total,
        "tree_sha256": _sha(_canonical(tree)),
    }


def _process_census() -> list[dict[str, object]]:
    if os.name != "posix":
        raise ProbeError("census-platform", "exclusivity", "Linux /proc required")
    uid = os.getuid()
    records = []
    for entry in sorted(Path("/proc").iterdir(), key=lambda path: path.name):
        if not entry.name.isdigit():
            continue
        try:
            status_raw = (entry / "status").read_text(encoding="ascii", errors="strict")
            fields = {}
            for line in status_raw.splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    fields[key] = value.strip()
            if int(fields["Uid"].split()[0]) != uid:
                continue
            cmdline_raw = (entry / "cmdline").read_bytes()
            if len(cmdline_raw) > 65536:
                raise ProbeError(
                    "census-command-too-large",
                    "exclusivity",
                    f"oversized cmdline for pid {entry.name}",
                )
            argv = [
                part.decode("utf-8", errors="backslashreplace")
                for part in cmdline_raw.rstrip(b"\0").split(b"\0")
                if part
            ]
            try:
                executable = os.readlink(entry / "exe")
            except OSError:
                executable = None
            records.append(
                {
                    "argv": argv,
                    "executable": executable,
                    "pid": int(entry.name),
                    "ppid": int(fields["PPid"]),
                }
            )
        except FileNotFoundError:
            continue
        except (KeyError, UnicodeDecodeError, ValueError, PermissionError) as error:
            raise ProbeError(
                "census-incomplete",
                "exclusivity",
                f"could not inspect same-UID pid {entry.name}",
            ) from error
    if len(records) > 4096:
        raise ProbeError("census-bounds", "exclusivity", "too many same-UID processes")
    return sorted(records, key=lambda record: int(record["pid"]))


def _relevant_process(record: dict[str, object]) -> bool:
    text = "\0".join(
        [
            str(record.get("executable") or ""),
            *[str(value) for value in record.get("argv", [])],
        ]
    ).lower()
    return any(token.lower() in text for token in RELEVANT_PROCESS_TOKENS)


def _unexpected_processes(census: list[dict[str, object]]) -> list[dict[str, object]]:
    return [
        record
        for record in census
        if int(record["pid"]) != os.getpid() and _relevant_process(record)
    ]


def _descendants(census: list[dict[str, object]], parent: int) -> set[int]:
    children: dict[int, set[int]] = {}
    for row in census:
        children.setdefault(int(row["ppid"]), set()).add(int(row["pid"]))
    result: set[int] = set()
    pending = list(children.get(parent, set()))
    while pending:
        pid = pending.pop()
        if pid in result:
            continue
        result.add(pid)
        pending.extend(children.get(pid, set()))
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


def _monitor_row_anomalous(row: dict[str, object], descendants: set[int]) -> bool:
    text = "\0".join(
        [str(row.get("executable") or ""), *[str(item) for item in row.get("argv", [])]]
    ).lower()
    if int(row["pid"]) not in descendants:
        return True
    if (
        "sdk_debug_shell" in text
        and _sdk_debug_shell_compile_exec_state(row) is None
    ):
        return True
    return any(token in text for token in FORBIDDEN_DESCENDANT_TOKENS)


def _required_compile_descendant_observed(
    monitor_record: dict[str, object] | None,
) -> bool:
    if not isinstance(monitor_record, dict):
        return False
    rows = monitor_record.get("observed_relevant_processes")
    return (
        monitor_record.get("complete") is True
        and monitor_record.get("anomalies") == []
        and type(monitor_record.get("sample_count")) is int
        and int(monitor_record["sample_count"]) > 0
        and isinstance(rows, list)
        and any(
            isinstance(row, dict)
            and _sdk_debug_shell_compile_exec_state(row)
            == REQUIRED_SDK_DEBUG_SHELL_EXEC_STATE
            for row in rows
        )
    )


class _ProcessMonitor:
    def __init__(self) -> None:
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.samples = 0
        self.complete = False
        self.anomalies: list[dict[str, object]] = []
        self.observed: dict[str, dict[str, object]] = {}

    def start(self) -> None:
        if self.thread is not None:
            raise ProbeError("monitor-reused", "exclusivity", "monitor reused")
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self) -> None:
        try:
            while not self.stop_event.is_set():
                census = _process_census()
                descendants = _descendants(census, os.getpid())
                for row in census:
                    if not _relevant_process(row):
                        continue
                    key = _sha(_canonical(row))
                    self.observed[key] = row
                    if _monitor_row_anomalous(row, descendants):
                        self.anomalies.append(row)
                self.samples += 1
                self.stop_event.wait(MONITOR_INTERVAL_SECONDS)
            self.complete = True
        except Exception as error:  # noqa: BLE001
            self.anomalies.append(
                {"error_type": type(error).__name__, "monitor_failed": True}
            )

    def stop(self) -> dict[str, object]:
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=1)
        return {
            "anomalies": self.anomalies,
            "complete": self.complete
            and self.thread is not None
            and not self.thread.is_alive(),
            "interval_milliseconds": 50,
            "observed_relevant_processes": [
                self.observed[key] for key in sorted(self.observed)
            ],
            "sample_count": self.samples,
        }


def _host() -> dict[str, object]:
    return {
        "architecture": platform.machine(),
        "hostname": platform.node(),
        "os_name": platform.system(),
        "python": platform.python_implementation() + " " + platform.python_version(),
        "uid": os.getuid() if hasattr(os, "getuid") else None,
    }


def _readiness_module() -> object:
    root_text = str(REPOSITORY_ROOT)
    if root_text not in sys.path:
        sys.path.insert(0, root_text)
    try:
        module = importlib.import_module("tools.exp016_d0r2_sdk_readiness")
    except (ImportError, OSError) as error:
        raise ProbeError(
            "sdk-readiness-module-mismatch",
            "readiness",
            "D0R4 readiness module is unavailable",
        ) from error
    if (
        getattr(module, "SDK_ROOT", None) != SDK_DIRECTORY
        or getattr(module, "SHARED_LOCK_PATH", None) != SHARED_LOCK_PATH
        or getattr(module, "READINESS_SCHEMA", None) != READINESS_SCHEMA
        or getattr(module, "AUTHORITY", None) != READINESS_AUTHORITY
        or getattr(module, "ZERO_LAUNCH_COUNTS", None)
        != READINESS_ZERO_LAUNCH_COUNTS
    ):
        raise ProbeError(
            "sdk-readiness-module-mismatch",
            "readiness",
            "D0R4 readiness module constants differ",
        )
    return module


def _acquire_readiness_lock(path: Path) -> HeldLock:
    if path != SHARED_LOCK_PATH:
        raise ProbeError(
            "sdk-readiness-lock-path",
            "readiness",
            "readiness requires the exact shared lock path",
        )
    module = _readiness_module()
    original_owner: object | None = None
    transferred_owner: object | None = None
    try:
        original_owner = module.acquire_shared_lock()
        transferred_owner = original_owner.transfer()
        original_owner.release()
        source = transferred_owner.record
        required = {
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
            "path",
            "resolved_path",
            "shared_across_campaigns",
            "size_bytes",
            "uid",
        }
        identity_core = (
            {field: source[field] for field in LOCK_IDENTITY_FIELDS}
            if isinstance(source, dict) and required <= set(source)
            else None
        )
        if (
            not isinstance(source, dict)
            or not required <= set(source)
            or source["acquired"] is not True
            or source["descriptor"] != transferred_owner.descriptor
            or type(source["ctime_ns"]) is not int
            or source["ctime_ns"] < 0
            or type(source["device"]) is not int
            or source["device"] < 0
            or type(source["gid"]) is not int
            or source["gid"] < 0
            or type(source["inode"]) is not int
            or source["inode"] <= 0
            or source["path"] != SHARED_LOCK_PATH_TEXT
            or source["resolved_path"] != SHARED_LOCK_PATH_TEXT
            or source["mode_octal"] != "0600"
            or type(source["mtime_ns"]) is not int
            or source["mtime_ns"] < 0
            or source["nlink"] != 1
            or source["shared_across_campaigns"] is not True
            or type(source["size_bytes"]) is not int
            or source["size_bytes"] < 0
            or source["uid"] != 1000
            or not isinstance(source["identity_sha256"], str)
            or HEX64.fullmatch(source["identity_sha256"]) is None
            or source["identity_sha256"] != _sha(_canonical(identity_core))
        ):
            raise ProbeError(
                "sdk-readiness-record-invalid",
                "readiness",
                "readiness shared-lock identity is invalid",
            )
        record = {
            "acquired": True,
            "ctime_ns": int(source["ctime_ns"]),
            "descriptor": int(source["descriptor"]),
            "device": int(source["device"]),
            "gid": int(source["gid"]),
            "identity_sha256": str(source["identity_sha256"]),
            "inode": int(source["inode"]),
            "mode_octal": "0600",
            "mtime_ns": int(source["mtime_ns"]),
            "nlink": 1,
            "observation_window": (
                "acquired-before-readiness-retained-through-claim-pre-census-"
                "version-compile-post-census-and-release"
            ),
            "path": SHARED_LOCK_PATH_TEXT,
            "release_attempted": False,
            "release_completed": False,
            "release_error_type": None,
            "release_result": "pending",
            "resolved_path": SHARED_LOCK_PATH_TEXT,
            "shared_across_campaigns": True,
            "size_bytes": int(source["size_bytes"]),
            "uid": int(source["uid"]),
        }
        return HeldLock(
            transferred_owner.descriptor,
            record,
            transferred_owner.release,
            readiness_owner=transferred_owner,
        )
    except BaseException:
        if transferred_owner is not None:
            transferred_owner.release()
        elif original_owner is not None:
            original_owner.release()
        raise


def _evaluate_readiness_under_lock(lock: HeldLock) -> ReadinessEvidence:
    module = _readiness_module()
    owner = lock.readiness_owner
    try:
        if owner is None or not owner.active or owner.descriptor != lock.descriptor:
            raise ProbeError(
                "sdk-readiness-record-invalid",
                "readiness",
                "runner does not own the transferred readiness lock",
            )
        record = module.evaluate_sdk_readiness_under_lock(owner)
        raw = module.canonical_record_bytes(record)
    except ProbeError:
        raise
    except BaseException as error:
        raise ProbeError(
            "sdk-readiness-failed",
            "readiness",
            "D0R4 readiness evaluation failed",
        ) from error
    shared = record.get("shared_lock") if isinstance(record, dict) else None
    if (
        not isinstance(record, dict)
        or record.get("schema") != READINESS_SCHEMA
        or record.get("authority") != READINESS_AUTHORITY
        or record.get("launch_counts") != READINESS_ZERO_LAUNCH_COUNTS
        or type(record.get("qualified")) is not bool
        or not isinstance(shared, dict)
        or any(
            shared.get(field) != lock.record.get(field)
            for field in LOCK_BINDING_FIELDS
        )
        or shared.get("active_after_readiness") is not True
        or shared.get("continuously_held_during_scans") is not True
        or raw != _canonical(record) + b"\n"
    ):
        raise ProbeError(
            "sdk-readiness-record-invalid",
            "readiness",
            "readiness evidence does not bind the transferred lock",
        )
    return ReadinessEvidence(record=record, record_sha256=_sha(raw))


def _default_hooks() -> Hooks:
    return Hooks(
        platform_ok=lambda: os.name == "posix" and sys.platform.startswith("linux"),
        create_attempt=_create_attempt,
        acquire_lock=_acquire_readiness_lock,
        census=_process_census,
        unexpected=_unexpected_processes,
        monitor_factory=_ProcessMonitor,
        forbidden_environment=_forbidden_environment,
        load_plan=_load_plan,
        source_snapshot=_source_snapshot,
        control_snapshot=_control_snapshot,
        launcher_snapshot=_launcher_custody_snapshot,
        prepare_workspace=_prepare_workspace,
        process_runner=_run_bounded_process,
        output_inventory=_output_inventory,
        host=_host,
        readiness_under_lock=_evaluate_readiness_under_lock,
    )


def _preclaim_static_custody(
    hooks: Hooks,
    *,
    plan_identity: dict[str, object],
) -> dict[str, object]:
    try:
        source_records = hooks.source_snapshot()
        _receipt_source_rows(
            source_records,
            context="preclaim repository source",
            working=False,
        )
        control_records = hooks.control_snapshot()
        _receipt_control_rows(control_records, context="preclaim external controls")
        launcher = hooks.launcher_snapshot()
        _receipt_launcher_snapshot(launcher, context="preclaim launcher custody")
        repository_controls = _repository_controls_snapshot()
        git_custody = _git_custody(
            plan_identity=plan_identity,
            source_records=source_records,
            repository_controls=repository_controls,
        )
        census = hooks.census()
        unexpected = hooks.unexpected(census)
        if unexpected:
            raise ProbeError(
                "exclusive-process-present",
                "exclusivity",
                "compiler/simulator process present during preclaim custody",
            )
        endpoint_keys, endpoint_aliases = hooks.forbidden_environment()
        if endpoint_keys or endpoint_aliases:
            raise ProbeError(
                "endpoint-environment-present",
                "environment",
                "forbidden endpoint environment is present during preclaim custody",
            )
    except ProbeError as error:
        if error.code in {"exclusive-process-present", "endpoint-environment-present"}:
            raise
        raise ProbeError(
            "preclaim-static-custody-invalid",
            "custody",
            "preclaim source/control/launcher/Git custody was rejected",
        ) from error
    return {
        "controls": control_records,
        "git": git_custody,
        "launcher": launcher,
        "repository_controls": repository_controls,
        "source": source_records,
    }


def _receipt_reject(message: str) -> None:
    raise ProbeError("terminal-receipt-invalid", "terminal", message)


def _receipt_keys(
    value: object, expected: set[str], *, context: str
) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != expected:
        _receipt_reject(f"{context} keys differ")
    return value


def _receipt_identity(
    value: object,
    *,
    context: str,
    extra_keys: set[str] | None = None,
) -> dict[str, object]:
    keys = {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"}
    if extra_keys:
        keys |= extra_keys
    row = _receipt_keys(value, keys, context=context)
    if (
        not isinstance(row["mode_octal"], str)
        or re.fullmatch(r"[0-7]{4}", row["mode_octal"]) is None
        or not isinstance(row["path"], str)
        or not isinstance(row["resolved_path"], str)
        or not isinstance(row["sha256"], str)
        or HEX64.fullmatch(row["sha256"]) is None
        or type(row["size_bytes"]) is not int
        or row["size_bytes"] < 0
    ):
        _receipt_reject(f"{context} identity differs")
    return row


def _receipt_stream(value: object, *, context: str) -> dict[str, object]:
    stream = _receipt_keys(
        value,
        {"captured_base64", "captured_bytes", "sha256", "total_bytes", "truncated"},
        context=context,
    )
    try:
        captured = base64.b64decode(stream["captured_base64"], validate=True)
    except (TypeError, ValueError, binascii.Error):
        _receipt_reject(f"{context} base64 differs")
    if (
        type(stream["captured_bytes"]) is not int
        or stream["captured_bytes"] != len(captured)
        or stream["captured_bytes"] > MAX_STREAM_BYTES
        or type(stream["total_bytes"]) is not int
        or stream["total_bytes"] < stream["captured_bytes"]
        or not isinstance(stream["sha256"], str)
        or HEX64.fullmatch(stream["sha256"]) is None
        or type(stream["truncated"]) is not bool
        or stream["truncated"] is not (stream["total_bytes"] > MAX_STREAM_BYTES)
    ):
        _receipt_reject(f"{context} counters differ")
    if not stream["truncated"] and (
        stream["total_bytes"] != len(captured) or stream["sha256"] != _sha(captured)
    ):
        _receipt_reject(f"{context} digest differs")
    return stream


def _receipt_process(
    value: object,
    *,
    context: str,
    expected_argv: tuple[str, ...],
) -> dict[str, object]:
    process = _receipt_keys(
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
    if (
        process["argv"] != list(expected_argv)
        or not isinstance(process["cwd"], str)
        or not process["cwd"]
        or "\\" in process["cwd"]
        and process["cwd"].startswith("/")
        or type(process["duration_ns"]) is not int
        or process["duration_ns"] < 0
        or (
            process["exit_status"] is not None
            and type(process["exit_status"]) is not int
        )
        or type(process["capture_complete"]) is not bool
        or type(process["group_termination_attempted"]) is not bool
        or not isinstance(process["group_termination_result"], str)
        or type(process["output_limit_exceeded"]) is not bool
        or process["shell"] is not False
        or type(process["timed_out"]) is not bool
    ):
        _receipt_reject(f"{context} process fields differ")
    for field in ("started_utc", "ended_utc"):
        if (
            not isinstance(process[field], str)
            or re.fullmatch(r"\d{4}-\d{2}-\d{2}T[^ ]+Z", process[field]) is None
        ):
            _receipt_reject(f"{context} timestamp differs")
    _receipt_stream(process["stdout"], context=f"{context} stdout")
    _receipt_stream(process["stderr"], context=f"{context} stderr")
    return process


def _receipt_census(value: object, *, context: str) -> list[dict[str, object]] | None:
    if value is None:
        return None
    if not isinstance(value, list) or len(value) > 4096:
        _receipt_reject(f"{context} census differs")
    rows: list[dict[str, object]] = []
    for item in value:
        row = _receipt_keys(
            item, {"argv", "executable", "pid", "ppid"}, context=context
        )
        if (
            not isinstance(row["argv"], list)
            or len(row["argv"]) > 256
            or not all(isinstance(part, str) for part in row["argv"])
            or sum(len(part.encode("utf-8")) for part in row["argv"]) > 64 * 1024
            or row["executable"] is not None
            and not isinstance(row["executable"], str)
            or type(row["pid"]) is not int
            or row["pid"] <= 0
            or type(row["ppid"]) is not int
            or row["ppid"] < 0
        ):
            _receipt_reject(f"{context} census row differs")
        rows.append(row)
    return rows


def _receipt_output(value: object, *, campaign_root: str) -> dict[str, object] | None:
    if value is None:
        return None
    output = _receipt_keys(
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
        context="terminal output",
    )
    if (
        not isinstance(output["directories"], list)
        or not isinstance(output["files"], list)
        or type(output["entry_count"]) is not int
        or output["entry_count"] < 0
        or output["entry_count"] > MAX_TREE_ENTRIES
        or type(output["exists"]) is not bool
        or type(output["total_bytes"]) is not int
        or output["total_bytes"] < 0
        or output["total_bytes"] > MAX_TREE_BYTES
        or not isinstance(output["tree_sha256"], str)
        or HEX64.fullmatch(output["tree_sha256"]) is None
    ):
        _receipt_reject("terminal output counters differ")
    paths: set[str] = set()
    for directory in output["directories"]:
        row = _receipt_keys(
            directory, {"mode_octal", "path"}, context="output directory"
        )
        if (
            not isinstance(row["mode_octal"], str)
            or re.fullmatch(r"[0-7]{4}", row["mode_octal"]) is None
            or not isinstance(row["path"], str)
        ):
            _receipt_reject("output directory differs")
        try:
            _safe_relative(row["path"])
        except ProbeError:
            _receipt_reject("output directory path is unsafe")
        if row["path"] in paths:
            _receipt_reject("output path is duplicated")
        paths.add(row["path"])
    total = 0
    for file_row in output["files"]:
        row = _receipt_keys(
            file_row,
            {"mode_octal", "path", "sha256", "size_bytes"},
            context="output file",
        )
        if (
            not isinstance(row["mode_octal"], str)
            or re.fullmatch(r"[0-7]{4}", row["mode_octal"]) is None
            or not isinstance(row["path"], str)
            or not isinstance(row["sha256"], str)
            or HEX64.fullmatch(row["sha256"]) is None
            or type(row["size_bytes"]) is not int
            or row["size_bytes"] < 0
        ):
            _receipt_reject("output file differs")
        try:
            _safe_relative(row["path"])
        except ProbeError:
            _receipt_reject("output file path is unsafe")
        if row["path"] in paths:
            _receipt_reject("output path is duplicated")
        paths.add(row["path"])
        total += row["size_bytes"]
    tree = {"directories": output["directories"], "files": output["files"]}
    if (
        output["entry_count"] != len(paths)
        or output["total_bytes"] != total
        or output["tree_sha256"] != _sha(_canonical(tree))
    ):
        _receipt_reject("terminal output aggregate differs")
    if output["exists"] is False:
        if output["root"] is not None or paths or total:
            _receipt_reject("absent output contains evidence")
    else:
        root = _receipt_keys(
            output["root"],
            {"device", "inode", "mode_octal", "path", "uid"},
            context="output root",
        )
        if (
            type(root["device"]) is not int
            or type(root["inode"]) is not int
            or root["inode"] <= 0
            or not isinstance(root["mode_octal"], str)
            or re.fullmatch(r"[0-7]{4}", root["mode_octal"]) is None
            or int(root["mode_octal"], 8) & 0o022
            or root["path"] != f"{campaign_root}/source/out"
            or type(root["uid"]) is not int
        ):
            _receipt_reject("output root custody differs")
    return output


def _receipt_stream_bytes(value: object) -> bytes:
    stream = _receipt_keys(
        value,
        {"captured_base64", "captured_bytes", "sha256", "total_bytes", "truncated"},
        context="terminal stream",
    )
    try:
        return base64.b64decode(stream["captured_base64"], validate=True)
    except (TypeError, ValueError, binascii.Error):
        _receipt_reject("terminal stream base64 differs")


def _receipt_process_is_clean(process: dict[str, object]) -> bool:
    return (
        process["capture_complete"] is True
        and process["timed_out"] is False
        and process["output_limit_exceeded"] is False
        and process["stdout"]["truncated"] is False
        and process["stderr"]["truncated"] is False
        and process["group_termination_attempted"] is False
        and process["group_termination_result"] == "not-needed"
        and type(process["exit_status"]) is int
        and process["exit_status"] >= 0
    )


def _receipt_directory_snapshot(
    value: object,
    *,
    context: str,
    expected_path: str | None = None,
) -> dict[str, object]:
    snapshot = _receipt_keys(
        value,
        {"entries", "entry_count", "root", "tree_sha256"},
        context=context,
    )
    entries = snapshot["entries"]
    if (
        not isinstance(entries, list)
        or len(entries) > MAX_TREE_ENTRIES
        or snapshot["entry_count"] != len(entries)
        or not isinstance(snapshot["tree_sha256"], str)
        or snapshot["tree_sha256"] != _sha(_canonical(entries))
    ):
        _receipt_reject(f"{context} aggregate differs")
    previous = ""
    for item in entries:
        if not isinstance(item, dict):
            _receipt_reject(f"{context} entry differs")
        kind = item.get("type")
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
        row = _receipt_keys(item, keys, context=f"{context} entry")
        if (
            kind not in {"directory", "file", "symlink"}
            or not isinstance(row["path"], str)
            or row["path"] <= previous
            or len(row["path"].encode("utf-8")) > 4096
            or not isinstance(row["mode_octal"], str)
            or re.fullmatch(r"[0-7]{4}", row["mode_octal"]) is None
            or any(
                type(row[field]) is not int or row[field] < 0
                for field in (
                    "ctime_ns",
                    "device",
                    "inode",
                    "mtime_ns",
                    "nlink",
                    "size_bytes",
                    "uid",
                )
            )
            or (
                kind == "symlink"
                and (
                    not isinstance(row["link_text"], str)
                    or len(row["link_text"].encode("utf-8")) > 4096
                )
            )
        ):
            _receipt_reject(f"{context} entry fields differ")
        try:
            _safe_relative(row["path"])
        except ProbeError:
            _receipt_reject(f"{context} entry path is unsafe")
        previous = row["path"]
    root = _receipt_keys(
        snapshot["root"],
        {"device", "inode", "mode_octal", "path", "resolved_path", "uid"},
        context=f"{context} root",
    )
    if (
        type(root["device"]) is not int
        or root["device"] < 0
        or type(root["inode"]) is not int
        or root["inode"] <= 0
        or not isinstance(root["mode_octal"], str)
        or re.fullmatch(r"[0-7]{4}", root["mode_octal"]) is None
        or not isinstance(root["path"], str)
        or not isinstance(root["resolved_path"], str)
        or "\\" in root["path"]
        or "\\" in root["resolved_path"]
        or type(root["uid"]) is not int
        or (expected_path is not None and root["path"] != expected_path)
        or (expected_path is not None and root["resolved_path"] != expected_path)
    ):
        _receipt_reject(f"{context} root differs")
    return snapshot


def _receipt_control_rows(value: object, *, context: str) -> list[dict[str, object]]:
    if not isinstance(value, list) or len(value) != len(CONTROL_SPECS):
        _receipt_reject(f"{context} count differs")
    observed: dict[str, dict[str, object]] = {}
    for item in value:
        if not isinstance(item, dict) or not isinstance(item.get("role"), str):
            _receipt_reject(f"{context} row differs")
        role = item["role"]
        extra = {"role"}
        if role in LINKED_CONTROL_ROLES:
            extra.add("link_text")
        row = _receipt_identity(item, context=f"{context} {role}", extra_keys=extra)
        if role in observed:
            _receipt_reject(f"{context} role is duplicated")
        observed[role] = row
    expected_by_role = {str(record["role"]): record for record in CONTROL_SPECS}
    if set(observed) != set(expected_by_role):
        _receipt_reject(f"{context} roles differ")
    for role, expected in expected_by_role.items():
        row = observed[role]
        expected_path = (
            VERSION_PROBE_EXECUTION_PATH
            if role == "version_probe"
            else str(expected["path"])
        )
        if (
            row["mode_octal"] != expected["mode_octal"]
            or row["path"] != expected_path
            or row["resolved_path"] != expected["resolved_path"]
            or row["sha256"] != expected["sha256"]
            or row["size_bytes"] != expected["size_bytes"]
            or (
                role in LINKED_CONTROL_ROLES
                and row["link_text"] != expected["link_text"]
            )
        ):
            _receipt_reject(f"{context} {role} binding differs")
    return value


def _receipt_source_rows(
    value: object, *, context: str, working: bool
) -> list[dict[str, object]]:
    if not isinstance(value, list) or len(value) != len(SOURCE_IDENTITIES):
        _receipt_reject(f"{context} count differs")
    rows: dict[str, dict[str, object]] = {}
    for item in value:
        row = _receipt_identity(
            item,
            context=f"{context} row",
            extra_keys={"relative_path"},
        )
        relative = row["relative_path"]
        if not isinstance(relative, str) or relative in rows:
            _receipt_reject(f"{context} relative path differs")
        rows[relative] = row
    if working:
        expected_paths = dict(SOURCE_IDENTITIES)
    else:
        expected_paths = {
            (
                "experiments/016_generic_csl_backend/d0r4_target_v2/freeze.json"
                if name == PACKAGE_FREEZE_WORK_NAME
                else (
                    "experiments/016_generic_csl_backend/d0r4_target_v2/package/"
                    + name
                )
            ): record
            for name, record in SOURCE_IDENTITIES.items()
        }
    if set(rows) != set(expected_paths):
        _receipt_reject(f"{context} relative paths differ")
    for relative, expected in expected_paths.items():
        row = rows[relative]
        if (
            row["mode_octal"] != ("0600" if working else "0644")
            or row["sha256"] != expected["sha256"]
            or row["size_bytes"] != expected["size_bytes"]
        ):
            _receipt_reject(f"{context} identity differs")
    return value


def _receipt_launcher_snapshot(value: object, *, context: str) -> dict[str, object]:
    snapshot = _receipt_keys(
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
    if (
        snapshot["control_provenance"] != CONTROL_PROVENANCE
        or snapshot["g1l_external_tcb_sha256"] != G1L_EXTERNAL_TCB_SHA256
        or snapshot["sdk_shadow_paths_absent"]
        != [f"{SDK_DIRECTORY_TEXT}/{name}" for name in SDK_SHADOW_NAMES]
        or snapshot["singularity_path_resolution"] != SINGULARITY_PATH_TEXT
        or snapshot["sole_sdk_sif"] != SIF_PATH_TEXT
    ):
        _receipt_reject(f"{context} binding differs")
    directory = _receipt_directory_snapshot(
        snapshot["sdk_directory"],
        context=f"{context} SDK directory",
        expected_path=SDK_DIRECTORY_TEXT,
    )
    if directory["root"]["mode_octal"] != "0755":
        _receipt_reject(f"{context} SDK directory mode differs")
    return snapshot


def _receipt_readiness(
    value: object,
    *,
    lock_record: dict[str, object] | None,
) -> dict[str, object]:
    """Validate the frozen two-scan readiness evidence and optional lock binding."""

    wrapper = _receipt_keys(
        value,
        {"record", "record_sha256"},
        context="terminal readiness",
    )
    record = _receipt_keys(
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
        context="terminal readiness record",
    )
    sdk_root = _receipt_keys(
        record["sdk_root"],
        {"expected_mode_octal", "expected_path", "expected_uid"},
        context="terminal readiness SDK root",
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
        _receipt_reject("terminal readiness policy differs")
    digest = wrapper["record_sha256"]
    if (
        not isinstance(digest, str)
        or HEX64.fullmatch(digest) is None
        or digest != _sha(_canonical(record) + b"\n")
    ):
        _receipt_reject("terminal readiness digest differs")

    shared = _receipt_keys(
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
        context="terminal readiness shared lock",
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
        or shared["path"] != SHARED_LOCK_PATH_TEXT
        or shared["resolved_path"] != SHARED_LOCK_PATH_TEXT
        or type(shared["size_bytes"]) is not int
        or shared["size_bytes"] < 0
        or shared["uid"] != 1000
        or shared["identity_sha256"] != _sha(_canonical(identity_core))
    ):
        _receipt_reject("terminal readiness lock identity differs")

    def validate_identity_row(
        raw: object,
        *,
        context: str,
        root: bool,
    ) -> dict[str, object]:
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
        row = _receipt_keys(raw, expected, context=context)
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
                _receipt_reject(f"{context} numeric identity differs")
        if (
            not isinstance(row["mode_octal"], str)
            or re.fullmatch(r"[0-7]{4}", row["mode_octal"]) is None
            or row["type"] not in {"directory", "file", "symlink", "unsupported"}
        ):
            _receipt_reject(f"{context} type or mode differs")
        if root:
            if (
                row["path"] != SDK_DIRECTORY_TEXT
                or row["resolved_path"] != SDK_DIRECTORY_TEXT
                or row["type"] != "directory"
                or row["mode_octal"] != "0755"
                or row["uid"] != 1000
            ):
                _receipt_reject(f"{context} root binding differs")
        else:
            relative = row["path"]
            if not isinstance(relative, str):
                _receipt_reject(f"{context} relative path differs")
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
                _receipt_reject(f"{context} relative path differs")
            if row["type"] not in {"directory", "file"}:
                _receipt_reject(f"{context} qualified entry type differs")
            if (
                row["type"] in {"directory", "file"}
                and int(row["mode_octal"], 8) & 0o022
            ):
                _receipt_reject(f"{context} is writable by group or other")
            if row["type"] == "file" and row["nlink"] != 1:
                _receipt_reject(f"{context} file link count differs")
            if "link_text" in row and (
                not isinstance(row["link_text"], str)
                or len(row["link_text"].encode("utf-8")) > 4096
            ):
                _receipt_reject(f"{context} symlink text differs")
        return row

    def validate_snapshot(raw: object, *, context: str) -> dict[str, object]:
        snapshot = _receipt_keys(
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
        entries_raw = snapshot["entries"]
        if (
            not isinstance(entries_raw, list)
            or len(entries_raw) > 100_000
            or snapshot["entry_count"] != len(entries_raw)
            or snapshot["scan_complete"] is not True
            or snapshot["violations"] != []
        ):
            _receipt_reject(f"{context} completeness differs")
        root_row = validate_identity_row(
            snapshot["root"], context=f"{context} root", root=True
        )
        entries = [
            validate_identity_row(item, context=f"{context} entry", root=False)
            for item in entries_raw
        ]
        paths = [str(row["path"]) for row in entries]
        if paths != sorted(paths) or len(paths) != len(set(paths)):
            _receipt_reject(f"{context} entry ordering differs")
        aggregate = sum(
            int(row["size_bytes"]) for row in entries if row["type"] == "file"
        )
        if (
            type(snapshot["aggregate_size_bytes"]) is not int
            or snapshot["aggregate_size_bytes"] != aggregate
            or aggregate > 8 * 1024 * 1024 * 1024
            or snapshot["tree_sha256"]
            != _sha(_canonical({"entries": entries, "root": root_row}))
        ):
            _receipt_reject(f"{context} tree binding differs")
        return snapshot

    scans = _receipt_keys(
        record["scans"],
        {
            "count",
            "first",
            "first_sha256",
            "identical",
            "second",
            "second_sha256",
        },
        context="terminal readiness scans",
    )
    first = validate_snapshot(scans["first"], context="terminal readiness first scan")
    second = validate_snapshot(
        scans["second"], context="terminal readiness second scan"
    )
    if (
        scans["count"] != 2
        or scans["identical"] is not True
        or first != second
        or scans["first_sha256"] != _sha(_canonical(first))
        or scans["second_sha256"] != _sha(_canonical(second))
    ):
        _receipt_reject("terminal readiness two-scan binding differs")
    if lock_record is not None:
        for field in LOCK_BINDING_FIELDS:
            if lock_record.get(field) != shared[field]:
                _receipt_reject("terminal readiness/exclusivity lock differs")
    return record


def _validate_terminal_receipt_for_write(
    receipt: dict[str, object], *, status: str, exit_status: int
) -> None:
    """Reject any internally inconsistent evidence before publication."""

    expected_root = {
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
    }
    _receipt_keys(receipt, expected_root, context="terminal receipt")
    if (
        receipt["schema"] != RECEIPT_SCHEMA
        or receipt["version"] != RECEIPT_VERSION
        or receipt["authority"] != AUTHORITY
    ):
        _receipt_reject("terminal receipt authority or schema differs")

    campaign = _receipt_keys(
        receipt["campaign"],
        {"campaign_root", "classification", "run_name"},
        context="terminal campaign",
    )
    campaign_root = campaign["campaign_root"]
    if (
        not isinstance(campaign_root, str)
        or not campaign_root
        or "\\" in campaign_root
        or not campaign_root.endswith(f"/{RUN_NAME}")
        or campaign["classification"] != "compile-only-waferqeq-target-compile"
        or campaign["run_name"] != RUN_NAME
    ):
        _receipt_reject("terminal campaign binding differs")

    claim = _receipt_identity(receipt["claim"], context="terminal claim")
    expected_claim_path = f"{campaign_root}/{CLAIM_NAME}"
    if (
        claim["mode_octal"] != "0600"
        or claim["path"] != expected_claim_path
        or claim["resolved_path"] != expected_claim_path
        or claim["sha256"] != _sha(CLAIM_BYTES)
        or claim["size_bytes"] != len(CLAIM_BYTES)
    ):
        _receipt_reject("terminal claim binding differs")

    recorded_at = receipt["recorded_at_utc"]
    if (
        not isinstance(recorded_at, str)
        or re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z",
            recorded_at,
        )
        is None
    ):
        _receipt_reject("terminal receipt timestamp differs")

    diagnostics = _receipt_keys(
        receipt["diagnostics"],
        {"last_completed_stage", "unexpected_exception_type"},
        context="terminal diagnostics",
    )
    if diagnostics["last_completed_stage"] not in LAST_COMPLETED_STAGES:
        _receipt_reject("terminal completed stage differs")
    exception_type = diagnostics["unexpected_exception_type"]
    if exception_type is not None and (
        not isinstance(exception_type, str)
        or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", exception_type) is None
    ):
        _receipt_reject("terminal unexpected exception type differs")

    plan_record = _receipt_keys(
        receipt["plan"],
        {"identity", "schema", "state"},
        context="terminal plan",
    )
    if plan_record["identity"] is not None:
        _receipt_identity(plan_record["identity"], context="terminal plan identity")
    if plan_record["schema"] not in {
        None,
        PLAN_SCHEMA,
    } or plan_record["state"] not in {
        None,
        "prospectively-frozen-before-run-001",
    }:
        _receipt_reject("terminal plan contract differs")
    if (plan_record["identity"] is None) is not (
        plan_record["schema"] is None and plan_record["state"] is None
    ):
        _receipt_reject("terminal plan completeness differs")

    execution = _receipt_keys(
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
    for field in (
        "compiler_invocations",
        "runtime_launches",
        "simulator_launches",
        "version_probe_invocations",
        "wse_launches",
    ):
        if type(execution[field]) is not int:
            _receipt_reject("terminal execution counter differs")
    if (
        execution["runtime_launches"] != 0
        or execution["simulator_launches"] != 0
        or execution["wse_launches"] != 0
        or execution["compiler_invocations"] not in {0, 1}
        or execution["version_probe_invocations"] not in {0, 1}
        or execution["compiler_invocations"] > execution["version_probe_invocations"]
        or (execution["compile"] is not None)
        is not (execution["compiler_invocations"] == 1)
        or (execution["version_probe"] is not None)
        is not (execution["version_probe_invocations"] == 1)
    ):
        _receipt_reject("terminal execution count/object binding differs")
    expected_cwd = f"{campaign_root}/source"
    version_process = (
        _receipt_process(
            execution["version_probe"],
            context="terminal version process",
            expected_argv=VERSION_ARGV,
        )
        if execution["version_probe"] is not None
        else None
    )
    compile_process = (
        _receipt_process(
            execution["compile"],
            context="terminal compile process",
            expected_argv=COMPILE_ARGV,
        )
        if execution["compile"] is not None
        else None
    )
    for process in (version_process, compile_process):
        if process is not None and process["cwd"] != expected_cwd:
            _receipt_reject("terminal process working directory differs")

    environment = _receipt_keys(
        receipt["environment"],
        {"absent_variables", "literal", "sha256", "tmpdir"},
        context="terminal environment",
    )
    if environment["absent_variables"] != list(ABSENT_ENVIRONMENT_VARIABLES):
        _receipt_reject("terminal absent-variable policy differs")
    literal = environment["literal"]
    if literal is None:
        if environment["sha256"] is not None:
            _receipt_reject("absent terminal environment has a digest")
    else:
        if (
            literal != _expected_compiler_environment(Path(campaign_root))
            or environment["sha256"] != _sha(_canonical(literal))
            or any(
                not isinstance(value, str) or "\\" in value
                for value in literal.values()
            )
        ):
            _receipt_reject("terminal compiler environment differs")
    tmpdir = _receipt_keys(
        environment["tmpdir"],
        {"after", "before", "structural_identity_stable"},
        context="terminal TMPDIR",
    )
    for label in ("before", "after"):
        snapshot = tmpdir[label]
        if snapshot is not None:
            _receipt_directory_snapshot(
                snapshot,
                context=f"terminal TMPDIR {label}",
                expected_path=f"{campaign_root}/tmp",
            )
    tmpdir_stable = (
        isinstance(tmpdir["before"], dict)
        and isinstance(tmpdir["after"], dict)
        and tmpdir["before"].get("root") == tmpdir["after"].get("root")
    )
    if (
        type(tmpdir["structural_identity_stable"]) is not bool
        or tmpdir["structural_identity_stable"] is not tmpdir_stable
    ):
        _receipt_reject("terminal TMPDIR stability differs")
    if isinstance(tmpdir["before"], dict) and tmpdir["before"].get("entries") != []:
        _receipt_reject("terminal TMPDIR was not empty before processes")

    controls = _receipt_keys(
        receipt["controls"],
        {"after", "before", "unchanged"},
        context="terminal controls",
    )
    for label in ("before", "after"):
        if controls[label] is not None:
            _receipt_control_rows(controls[label], context=f"terminal controls {label}")
    controls_unchanged = (
        controls["before"] is not None
        and controls["after"] is not None
        and controls["before"] == controls["after"]
    )
    if (
        type(controls["unchanged"]) is not bool
        or controls["unchanged"] is not controls_unchanged
    ):
        _receipt_reject("terminal control continuity differs")

    repositories = _receipt_keys(
        receipt["repository_controls"],
        {"after", "before", "unchanged"},
        context="terminal repository controls",
    )
    for label in ("before", "after"):
        rows = repositories[label]
        if rows is not None:
            rows = _receipt_keys(
                rows,
                set(REPOSITORY_CONTROL_NAMES),
                context=f"terminal repository controls {label}",
            )
            for name in REPOSITORY_CONTROL_NAMES:
                _receipt_identity(
                    rows[name],
                    context=f"terminal {name} repository control {label}",
                )
    repositories_unchanged = (
        repositories["before"] is not None
        and repositories["after"] is not None
        and repositories["before"] == repositories["after"]
    )
    if (
        type(repositories["unchanged"]) is not bool
        or repositories["unchanged"] is not repositories_unchanged
    ):
        _receipt_reject("terminal repository-control continuity differs")

    source = _receipt_keys(
        receipt["source"],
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
    for label in ("repository_before", "repository_after"):
        if source[label] is not None:
            _receipt_source_rows(
                source[label],
                context=f"terminal source {label}",
                working=False,
            )
    for label in ("working_copy_before", "working_copy_after"):
        if source[label] is not None:
            _receipt_source_rows(
                source[label],
                context=f"terminal source {label}",
                working=True,
            )
    repository_unchanged = (
        source["repository_before"] is not None
        and source["repository_after"] is not None
        and source["repository_before"] == source["repository_after"]
    )
    working_unchanged = (
        source["working_copy_before"] is not None
        and source["working_copy_after"] is not None
        and source["working_copy_before"] == source["working_copy_after"]
    )
    if (
        type(source["repository_unchanged"]) is not bool
        or source["repository_unchanged"] is not repository_unchanged
        or type(source["working_copy_unchanged"]) is not bool
        or source["working_copy_unchanged"] is not working_unchanged
    ):
        _receipt_reject("terminal source continuity differs")

    git = receipt["git"]
    if git is not None:
        git = _receipt_keys(
            git,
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
            context="terminal git custody",
        )
        if (
            not all(
                isinstance(git[field], str)
                and re.fullmatch(r"[0-9a-f]{40}", git[field]) is not None
                for field in ("commit", "tag_object", "tree")
            )
            or git["detached_head"] is not True
            or git["exact_head_tags"] != [TARGET_SOURCE_TAG]
            or git["message_field_order"] != list(TAG_FIELD_ORDER)
            or not isinstance(git["message_fields"], dict)
            or git["message_narrative"] != TAG_NARRATIVE
            or git["origin"] != EXPECTED_ORIGIN
            or git["read_only_git_probe_count"] != 10
            or git["tag"] != TARGET_SOURCE_TAG
            or git["tagger_identity"] != TAGGER_IDENTITY
            or git["worktree_clean"] is not True
        ):
            _receipt_reject("terminal git custody differs")

    launcher = _receipt_keys(
        receipt["launcher_custody"],
        {
            "after",
            "before",
            "custody_requirements_satisfied",
            "policy",
            "unchanged",
        },
        context="terminal launcher custody",
    )
    if launcher["policy"] != LAUNCHER_CUSTODY_POLICY:
        _receipt_reject("terminal launcher policy differs")
    for label in ("before", "after"):
        if launcher[label] is not None:
            _receipt_launcher_snapshot(
                launcher[label], context=f"terminal launcher {label}"
            )
    launcher_unchanged = (
        launcher["before"] is not None
        and launcher["after"] is not None
        and launcher["before"] == launcher["after"]
    )
    if (
        type(launcher["unchanged"]) is not bool
        or launcher["unchanged"] is not launcher_unchanged
    ):
        _receipt_reject("terminal launcher continuity differs")

    exclusivity = _receipt_keys(
        receipt["exclusivity"],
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
    for label in ("census_pre", "census_post"):
        _receipt_census(exclusivity[label], context=f"terminal {label}")
    for label in ("unexpected_pre", "unexpected_post"):
        unexpected = exclusivity[label]
        if unexpected is not None and (
            not isinstance(unexpected, list)
            or len(unexpected) > MAX_TREE_ENTRIES
            or not all(isinstance(item, dict) for item in unexpected)
        ):
            _receipt_reject(f"terminal {label} differs")
    monitor = exclusivity["monitor"]
    if monitor is not None:
        monitor = _receipt_keys(
            monitor,
            {
                "anomalies",
                "complete",
                "interval_milliseconds",
                "observed_relevant_processes",
                "sample_count",
            },
            context="terminal process monitor",
        )
        if (
            not isinstance(monitor["anomalies"], list)
            or len(monitor["anomalies"]) > MAX_TREE_ENTRIES
            or not all(isinstance(item, dict) for item in monitor["anomalies"])
            or type(monitor["complete"]) is not bool
            or monitor["interval_milliseconds"] != 50
            or type(monitor["sample_count"]) is not int
            or monitor["sample_count"] < 0
        ):
            _receipt_reject("terminal process monitor differs")
        _receipt_census(
            monitor["observed_relevant_processes"],
            context="terminal monitored process",
        )

    lock = exclusivity["lock"]
    release_ok = False
    if lock is not None:
        lock = _receipt_keys(
            lock,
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
            context="terminal lock",
        )
        identity_core = {field: lock[field] for field in LOCK_IDENTITY_FIELDS}
        if (
            lock["acquired"] is not True
            or lock["mode_octal"] != "0600"
            or lock["path"] != SHARED_LOCK_PATH_TEXT
            or lock["shared_across_campaigns"] is not True
            or type(lock["ctime_ns"]) is not int
            or lock["ctime_ns"] < 0
            or type(lock["descriptor"]) is not int
            or lock["descriptor"] < 0
            or type(lock["device"]) is not int
            or lock["device"] < 0
            or type(lock["gid"]) is not int
            or lock["gid"] < 0
            or not isinstance(lock["identity_sha256"], str)
            or HEX64.fullmatch(lock["identity_sha256"]) is None
            or lock["identity_sha256"] != _sha(_canonical(identity_core))
            or type(lock["inode"]) is not int
            or lock["inode"] <= 0
            or type(lock["mtime_ns"]) is not int
            or lock["mtime_ns"] < 0
            or lock["nlink"] != 1
            or lock["resolved_path"] != SHARED_LOCK_PATH_TEXT
            or type(lock["size_bytes"]) is not int
            or lock["size_bytes"] < 0
            or lock["uid"] != 1000
            or lock["observation_window"]
            != "acquired-before-readiness-retained-through-claim-pre-census-"
            "version-compile-post-census-and-release"
            or lock["release_attempted"] is not True
            or type(lock["release_completed"]) is not bool
        ):
            _receipt_reject("terminal lock binding differs")
        release_ok = (
            lock["release_completed"] is True
            and lock["release_error_type"] is None
            and lock["release_result"] == "released"
        )
        release_error = (
            lock["release_completed"] is False
            and isinstance(lock["release_error_type"], str)
            and re.fullmatch(
                r"[A-Za-z_][A-Za-z0-9_]{0,127}",
                lock["release_error_type"],
            )
            is not None
            and lock["release_result"] == "error"
        )
        if not release_ok and not release_error:
            _receipt_reject("terminal lock release state differs")

    _receipt_readiness(receipt["readiness"], lock_record=lock)

    expected_custody = (
        launcher_unchanged
        and controls_unchanged
        and tmpdir_stable
        and _required_compile_descendant_observed(monitor)
    )
    if (
        type(launcher["custody_requirements_satisfied"]) is not bool
        or launcher["custody_requirements_satisfied"] is not expected_custody
    ):
        _receipt_reject("terminal custody aggregate differs")

    output = _receipt_output(receipt["output"], campaign_root=campaign_root)

    host = receipt["host"]
    if host is not None:
        host = _receipt_keys(
            host,
            {"architecture", "hostname", "os_name", "python", "uid"},
            context="terminal host",
        )
        if not all(
            isinstance(host[field], str) and bool(host[field])
            for field in ("architecture", "hostname", "os_name", "python")
        ) or (host["uid"] is not None and type(host["uid"]) is not int):
            _receipt_reject("terminal host observation differs")

    outcome = _receipt_keys(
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
    reason_codes = outcome["reason_codes"]
    success = status == "exact-waferqeq-target-compile-recorded"
    clean_rejection = status == "verified-retained-target-compile-failure"
    infrastructure_failure = status == "invocation-failed-retained"
    if (
        outcome["status"] != status
        or outcome["advances_to_f0"] is not False
        or outcome["compiler_observation_recorded"] is not success
        or outcome["eligible_for_f0_closure"] is not success
        or outcome["output_custody_recorded"] is not success
        or type(outcome["target_compile_established"]) is not bool
        or outcome["interpretation"]
        != (
            NORMAL_OUTCOME_INTERPRETATION
            if success
            else FAILURE_OUTCOME_INTERPRETATION
        )
        or not isinstance(reason_codes, list)
        or len(reason_codes) > 1
        or not all(
            isinstance(code, str)
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", code) is not None
            for code in reason_codes
        )
    ):
        _receipt_reject("terminal outcome binding differs")

    errors = receipt["errors"]
    if not isinstance(errors, list) or len(errors) > 1:
        _receipt_reject("terminal errors differ")
    if errors:
        error = _receipt_keys(
            errors[0],
            {"code", "message", "step"},
            context="terminal error",
        )
        if (
            reason_codes != [error["code"]]
            or not isinstance(error["code"], str)
            or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", error["code"]) is None
            or not isinstance(error["message"], str)
            or not error["message"]
            or not isinstance(error["step"], str)
            or not error["step"]
        ):
            _receipt_reject("terminal error/reason binding differs")
        matching_steps = [
            step
            for step, known_reasons in TERMINAL_REASON_GROUPS.items()
            if error["code"] in known_reasons
        ]
        if len(matching_steps) != 1 or error["step"] != matching_steps[0]:
            _receipt_reject("terminal reason/step policy differs")
        if (
            error["code"]
            in {
                "unexpected-runner-error",
                "terminal-assembly-failed",
            }
            and exception_type is None
        ):
            _receipt_reject("unexpected terminal error lacks exception type")
        if error["code"] == "lock-release-failed" and release_ok:
            _receipt_reject("lock release reason contradicts evidence")

    if clean_rejection and reason_codes != ["compiler-rejected-waferqeq-target"]:
        _receipt_reject("compiler rejection reason differs")
    complete_evidence = (
        plan_record["identity"] is not None
        and git is not None
        and repositories_unchanged
        and repository_unchanged
        and working_unchanged
        and host is not None
    )
    if success or clean_rejection:
        if (
            errors != []
            or not expected_custody
            or not release_ok
            or not complete_evidence
            or version_process is None
            or compile_process is None
            or not _receipt_process_is_clean(version_process)
            or not _receipt_process_is_clean(compile_process)
            or version_process["exit_status"] != 0
            or _receipt_stream_bytes(version_process["stdout"])
            != EXPECTED_VERSION_STDOUT
            or _receipt_stream_bytes(version_process["stderr"]) != b""
        ):
            _receipt_reject("complete terminal outcome lacks exact custody")
        if success:
            if (
                reason_codes != []
                or compile_process["exit_status"] != 0
                or output is None
                or output["exists"] is not True
                or not output["files"]
            ):
                _receipt_reject("compatible terminal evidence differs")
        elif (
            type(compile_process["exit_status"]) is not int
            or compile_process["exit_status"] <= 0
        ):
            _receipt_reject("clean compiler rejection evidence differs")
    if outcome["target_compile_established"] is not False:
        _receipt_reject("terminal target-compile flag differs")
    if not (success or clean_rejection or infrastructure_failure):
        _receipt_reject("terminal status is unknown")
    if (exit_status == 0) is not success:
        _receipt_reject("terminal exit status differs")


def _read_exact_published_at(
    directory_descriptor: int,
    name: str,
    display_path: str,
    payload: bytes,
) -> dict[str, object] | None:
    """Return a stable exact final file, repairing only its own pending link."""

    pending = f".{name}.pending"
    final_info = _optional_stat_at(directory_descriptor, name)
    if final_info is None:
        return None
    pending_info = _optional_stat_at(directory_descriptor, pending)
    if pending_info is not None:
        if (
            not stat.S_ISREG(final_info.st_mode)
            or not stat.S_ISREG(pending_info.st_mode)
            or _structural_identity(final_info)
            != _structural_identity(pending_info)
        ):
            raise TerminalPublicationError(
                f"conflicting pending publication for {name}"
            )
        os.unlink(pending, dir_fd=directory_descriptor)
    os.fsync(directory_descriptor)
    first = _observe_exact_payload_at(
        directory_descriptor,
        name,
        display_path,
        payload,
    )
    if first is None or _optional_stat_at(directory_descriptor, pending) is not None:
        raise ProbeError(
            "terminal-publication-ambiguous",
            "terminal",
            f"published file is incomplete: {name}",
        )
    os.fsync(directory_descriptor)
    second = _observe_exact_payload_at(
        directory_descriptor,
        name,
        display_path,
        payload,
    )
    if (
        second is None
        or first[1] != second[1]
        or _optional_stat_at(directory_descriptor, pending) is not None
    ):
        raise ProbeError(
            "terminal-publication-ambiguous",
            "terminal",
            f"published file is unstable: {name}",
        )
    return second[0]


def _read_exact_published_path(
    path: Path,
    payload: bytes,
) -> dict[str, object] | None:
    pending = path.with_name(f".{path.name}.pending")
    final_info = _optional_stat_path(path)
    if final_info is None:
        return None
    pending_info = _optional_stat_path(pending)
    if pending_info is not None:
        if (
            not stat.S_ISREG(final_info.st_mode)
            or not stat.S_ISREG(pending_info.st_mode)
            or _structural_identity(final_info)
            != _structural_identity(pending_info)
        ):
            raise TerminalPublicationError(
                f"conflicting pending publication for {path.name}"
            )
        pending.unlink()
    _fsync_directory_path(path.parent)
    first = _observe_exact_payload_path(path, payload)
    if first is None or _optional_stat_path(pending) is not None:
        raise ProbeError(
            "terminal-publication-ambiguous",
            "terminal",
            f"published file is incomplete: {path.name}",
        )
    _fsync_directory_path(path.parent)
    second = _observe_exact_payload_path(path, payload)
    if (
        second is None
        or first[1] != second[1]
        or _optional_stat_path(pending) is not None
    ):
        raise ProbeError(
            "terminal-publication-ambiguous",
            "terminal",
            f"published file is unstable: {path.name}",
        )
    return second[0]


def _ensure_exact_published_at(
    directory_descriptor: int,
    name: str,
    display_path: str,
    payload: bytes,
) -> dict[str, object]:
    """Idempotently publish one exact file and recover post-effect faults."""

    pending = f".{name}.pending"
    last_error: BaseException | None = None
    for _ in range(TERMINAL_PUBLICATION_ATTEMPTS):
        try:
            existing = _read_exact_published_at(
                directory_descriptor,
                name,
                display_path,
                payload,
            )
            if existing is not None:
                return existing
            if _optional_stat_at(directory_descriptor, pending) is not None:
                staged = _observe_exact_payload_at(
                    directory_descriptor,
                    pending,
                    f"{display_path}.pending",
                    payload,
                )
                if staged is None:
                    raise ProbeError(
                        "terminal-publication-ambiguous",
                        "terminal",
                        f"pending publication disappeared: {name}",
                    )
                os.unlink(pending, dir_fd=directory_descriptor)
                os.fsync(directory_descriptor)
            try:
                _publish_exclusive_at(
                    directory_descriptor,
                    name,
                    display_path,
                    payload,
                )
            except BaseException as error:  # noqa: BLE001
                last_error = error
            existing = _read_exact_published_at(
                directory_descriptor,
                name,
                display_path,
                payload,
            )
            if existing is not None:
                return existing
        except TerminalPublicationError:
            raise
        except BaseException as error:  # noqa: BLE001
            last_error = error
    raise TerminalPublicationError(
        f"exact publication could not be proved for {name}: "
        f"{type(last_error).__name__ if last_error is not None else 'unknown'}"
    ) from last_error


def _ensure_exact_published_path(path: Path, payload: bytes) -> dict[str, object]:
    pending = path.with_name(f".{path.name}.pending")
    last_error: BaseException | None = None
    for _ in range(TERMINAL_PUBLICATION_ATTEMPTS):
        try:
            existing = _read_exact_published_path(path, payload)
            if existing is not None:
                return existing
            if _optional_stat_path(pending) is not None:
                staged = _observe_exact_payload_path(pending, payload)
                if staged is None:
                    raise ProbeError(
                        "terminal-publication-ambiguous",
                        "terminal",
                        f"pending publication disappeared: {path.name}",
                    )
                pending.unlink()
                _fsync_directory_path(path.parent)
            try:
                _publish_exclusive_path(path, payload)
            except BaseException as error:  # noqa: BLE001
                last_error = error
            existing = _read_exact_published_path(path, payload)
            if existing is not None:
                return existing
        except TerminalPublicationError:
            raise
        except BaseException as error:  # noqa: BLE001
            last_error = error
    raise TerminalPublicationError(
        f"exact publication could not be proved for {path.name}: "
        f"{type(last_error).__name__ if last_error is not None else 'unknown'}"
    ) from last_error


def _terminal_pair_is_exact_at(
    attempt: Attempt,
    receipt: bytes,
    sidecar: bytes,
) -> bool:
    if attempt.descriptor is None:
        return False
    receipt_display = f"{attempt.protocol_root}/{RECEIPT_NAME}"
    sidecar_display = f"{attempt.protocol_root}/{SIDECAR_NAME}"
    first_sidecar = _read_exact_published_at(
        attempt.descriptor,
        SIDECAR_NAME,
        sidecar_display,
        sidecar,
    )
    first_receipt = _read_exact_published_at(
        attempt.descriptor,
        RECEIPT_NAME,
        receipt_display,
        receipt,
    )
    os.fsync(attempt.descriptor)
    second_sidecar = _read_exact_published_at(
        attempt.descriptor,
        SIDECAR_NAME,
        sidecar_display,
        sidecar,
    )
    second_receipt = _read_exact_published_at(
        attempt.descriptor,
        RECEIPT_NAME,
        receipt_display,
        receipt,
    )
    return (
        first_sidecar is not None
        and first_receipt is not None
        and second_sidecar is not None
        and second_receipt is not None
    )


def _terminal_pair_is_exact_path(
    attempt: Attempt,
    receipt: bytes,
    sidecar: bytes,
) -> bool:
    receipt_path = attempt.run_root / RECEIPT_NAME
    sidecar_path = attempt.run_root / SIDECAR_NAME
    first_sidecar = _read_exact_published_path(sidecar_path, sidecar)
    first_receipt = _read_exact_published_path(receipt_path, receipt)
    _fsync_directory_path(attempt.run_root)
    second_sidecar = _read_exact_published_path(sidecar_path, sidecar)
    second_receipt = _read_exact_published_path(receipt_path, receipt)
    return (
        first_sidecar is not None
        and first_receipt is not None
        and second_sidecar is not None
        and second_receipt is not None
    )


def _publish_terminal_pair(
    attempt: Attempt,
    receipt: bytes,
    sidecar: bytes,
) -> None:
    """Publish sidecar first and the receipt last as the durable commit marker."""

    last_error: BaseException | None = None
    for _ in range(TERMINAL_PUBLICATION_ATTEMPTS):
        try:
            _validate_attempt_custody(attempt)
            if os.name == "posix" and attempt.descriptor is not None:
                _ensure_exact_published_at(
                    attempt.descriptor,
                    SIDECAR_NAME,
                    f"{attempt.protocol_root}/{SIDECAR_NAME}",
                    sidecar,
                )
                os.fsync(attempt.descriptor)
                _ensure_exact_published_at(
                    attempt.descriptor,
                    RECEIPT_NAME,
                    f"{attempt.protocol_root}/{RECEIPT_NAME}",
                    receipt,
                )
                os.fsync(attempt.descriptor)
                exact = _terminal_pair_is_exact_at(attempt, receipt, sidecar)
            else:
                _ensure_exact_published_path(
                    attempt.run_root / SIDECAR_NAME,
                    sidecar,
                )
                _fsync_directory_path(attempt.run_root)
                _ensure_exact_published_path(
                    attempt.run_root / RECEIPT_NAME,
                    receipt,
                )
                _fsync_directory_path(attempt.run_root)
                exact = _terminal_pair_is_exact_path(attempt, receipt, sidecar)
            if not exact:
                raise ProbeError(
                    "terminal-publication-ambiguous",
                    "terminal",
                    "terminal pair exactness could not be established",
                )
            _validate_attempt_custody(attempt)
            if os.name == "posix" and attempt.descriptor is not None:
                exact = _terminal_pair_is_exact_at(attempt, receipt, sidecar)
            else:
                exact = _terminal_pair_is_exact_path(attempt, receipt, sidecar)
            if exact:
                return
        except BaseException as error:  # noqa: BLE001
            last_error = error
    raise TerminalPublicationError(
        "terminal pair could not be durably established after bounded recovery: "
        f"{type(last_error).__name__ if last_error is not None else 'unknown'}"
    ) from last_error


def _terminal(
    attempt: Attempt,
    receipt: dict[str, object],
    *,
    status: str,
    exit_status: int,
    emergency: bool = False,
) -> ProbeResult:
    _validate_attempt_custody(attempt)
    if emergency:
        _validate_emergency_terminal_receipt(receipt, attempt=attempt)
    else:
        _validate_terminal_receipt_for_write(
            receipt, status=status, exit_status=exit_status
        )
    raw = _canonical(receipt) + b"\n"
    digest = _sha(raw)
    receipt_path = attempt.run_root / RECEIPT_NAME
    sidecar = f"{digest}  {RECEIPT_NAME}\n".encode("ascii")
    _publish_terminal_pair(attempt, raw, sidecar)
    return ProbeResult(attempt.run_root, receipt_path, digest, status, exit_status)


def _run_claimed_target_compile(
    *,
    attempt: Attempt,
    hooks: Hooks,
    using_default_hooks: bool,
    run_name: str,
    held_lock: HeldLock,
    readiness: ReadinessEvidence,
    preloaded_plan: tuple[dict[str, object], dict[str, object]],
    preclaim_static_custody: dict[str, object],
) -> ProbeResult:
    """Run the guarded body after the irreversible exact claim exists."""

    run_root = attempt.run_root
    claim = attempt.claim
    receipt: dict[str, object] = {
        "authority": AUTHORITY,
        "campaign": {
            "campaign_root": attempt.protocol_root,
            "classification": "compile-only-waferqeq-target-compile",
            "run_name": run_name,
        },
        "claim": claim,
        "controls": None,
        "diagnostics": {
            "last_completed_stage": "attempt-created",
            "unexpected_exception_type": None,
        },
        "environment": None,
        "errors": [],
        "execution": {
            "compile": None,
            "compiler_invocations": 0,
            "runtime_launches": 0,
            "simulator_launches": 0,
            "version_probe": None,
            "version_probe_invocations": 0,
            "wse_launches": 0,
        },
        "exclusivity": None,
        "host": None,
        "launcher_custody": None,
        "outcome": None,
        "output": None,
        "plan": None,
        "readiness": {
            "record": readiness.record,
            "record_sha256": readiness.record_sha256,
        },
        "recorded_at_utc": None,
        "schema": RECEIPT_SCHEMA,
        "source": None,
        "version": RECEIPT_VERSION,
    }
    lock: HeldLock | None = held_lock
    monitor: Monitor | None = None
    monitor_record: dict[str, object] | None = None
    census_pre: list[dict[str, object]] | None = None
    census_post: list[dict[str, object]] | None = None
    unexpected_pre: list[dict[str, object]] | None = None
    unexpected_post: list[dict[str, object]] | None = None
    plan: dict[str, object] | None = None
    plan_identity: dict[str, object] | None = None
    repository_controls_pre: dict[str, dict[str, object]] | None = None
    repository_controls_post: dict[str, dict[str, object]] | None = None
    git_custody: dict[str, object] | None = None
    source_pre: list[dict[str, object]] | None = None
    source_post: list[dict[str, object]] | None = None
    work_source_pre: list[dict[str, object]] | None = None
    work_source_post: list[dict[str, object]] | None = None
    controls_pre: list[dict[str, object]] | None = None
    controls_post: list[dict[str, object]] | None = None
    launcher_pre: dict[str, object] | None = None
    launcher_post: dict[str, object] | None = None
    environment: dict[str, str] | None = None
    tmpdir_pre: dict[str, object] | None = None
    tmpdir_post: dict[str, object] | None = None
    last_completed_stage = "attempt-created"
    unexpected_exception_type: str | None = None

    workspace: Workspace | None = None
    output: dict[str, object] | None = None
    version_result: ProcessResult | None = None
    compile_result: ProcessResult | None = None
    failure: ProbeError | None = None
    try:
        if attempt.setup_failure is not None:
            raise attempt.setup_failure
        if using_default_hooks and run_root != TARGET_CAMPAIGN_ROOT:
            raise ProbeError(
                "campaign-root-mismatch",
                "attempt",
                "production attempt did not resolve to the frozen campaign root",
            )
        readiness_lock = readiness.record.get("shared_lock")
        if (
            not isinstance(readiness_lock, dict)
            or lock.descriptor != readiness_lock.get("descriptor")
            or any(
                lock.record.get(field) != readiness_lock.get(field)
                for field in LOCK_BINDING_FIELDS
            )
        ):
            raise ProbeError(
                "sdk-readiness-lock-continuity-failed",
                "readiness",
                "claimed run does not retain the readiness lock identity",
            )
        census_pre = hooks.census()
        unexpected_pre = hooks.unexpected(census_pre)
        if unexpected_pre:
            raise ProbeError(
                "exclusive-process-present",
                "exclusivity",
                "compiler/simulator process present before probe",
            )
        last_completed_stage = "pre-census-complete"
        monitor = hooks.monitor_factory()
        monitor.start()
        last_completed_stage = "monitor-started"
        endpoint_keys, endpoint_aliases = hooks.forbidden_environment()
        if endpoint_keys or endpoint_aliases:
            raise ProbeError(
                "endpoint-environment-present",
                "environment",
                "forbidden endpoint environment is present",
            )
        last_completed_stage = "environment-clean"
        plan, plan_identity = preloaded_plan
        last_completed_stage = "plan-loaded"
        source_pre = hooks.source_snapshot()
        controls_pre = hooks.control_snapshot()
        launcher_pre = hooks.launcher_snapshot()
        repository_controls_pre = _repository_controls_snapshot()
        last_completed_stage = "source-controls-captured"
        git_custody = _git_custody(
            plan_identity=plan_identity,
            source_records=source_pre,
            repository_controls=repository_controls_pre,
        )
        if preclaim_static_custody != {
            "controls": controls_pre,
            "git": git_custody,
            "launcher": launcher_pre,
            "repository_controls": repository_controls_pre,
            "source": source_pre,
        }:
            raise ProbeError(
                "preclaim-static-custody-changed",
                "custody",
                "static source/control/launcher/Git custody changed across claim",
            )
        last_completed_stage = "git-custody-complete"
        workspace = hooks.prepare_workspace(attempt)
        work_source_pre = workspace.source_records
        last_completed_stage = "workspace-prepared"
        environment = _compiler_environment(attempt)
        _validate_compiler_environment(environment, attempt)
        tmpdir_pre = _tmpdir_snapshot(attempt)
        if tmpdir_pre["entries"] != []:
            raise ProbeError(
                "tmpdir-not-empty-before-compile",
                "environment",
                "TMPDIR is not empty before version/compile processes",
            )
        last_completed_stage = "environment-prepared"
        version_result = hooks.process_runner(
            VERSION_ARGV,
            workspace.path,
            VERSION_TIMEOUT_SECONDS,
            MAX_STREAM_BYTES,
            environment,
        )
        receipt["execution"]["version_probe_invocations"] = 1  # type: ignore[index]
        receipt["execution"]["version_probe"] = _process_record(  # type: ignore[index]
            version_result,
            argv=VERSION_ARGV,
            cwd=workspace.path,
            protocol_cwd=workspace.protocol_path,
        )
        last_completed_stage = "version-probe-complete"
        if (
            not _process_clean(version_result)
            or version_result.exit_status != 0
            or version_result.stdout != EXPECTED_VERSION_STDOUT
            or version_result.stderr != b""
        ):
            raise ProbeError(
                "version-probe-failed",
                "version-probe",
                "version probe was not the exact clean SDK 2.10 observation",
            )
        compile_result = hooks.process_runner(
            COMPILE_ARGV,
            workspace.path,
            COMPILE_TIMEOUT_SECONDS,
            MAX_STREAM_BYTES,
            environment,
        )
        receipt["execution"]["compiler_invocations"] = 1  # type: ignore[index]
        receipt["execution"]["compile"] = _process_record(  # type: ignore[index]
            compile_result,
            argv=COMPILE_ARGV,
            cwd=workspace.path,
            protocol_cwd=workspace.protocol_path,
        )
        last_completed_stage = "compile-complete"
        if not _process_clean(compile_result):
            raise ProbeError(
                "compiler-process-incomplete",
                "compiler",
                "compiler process was not clean, bounded, and complete",
            )
        first_output = hooks.output_inventory(workspace)
        second_output = hooks.output_inventory(workspace)
        if first_output != second_output:
            raise ProbeError("output-tree-raced", "output", "output inventory changed")
        output = first_output
        last_completed_stage = "output-captured"
        _validate_compiler_environment(environment, attempt)
        source_post = hooks.source_snapshot()
        controls_post = hooks.control_snapshot()
        launcher_post = hooks.launcher_snapshot()
        tmpdir_post = _tmpdir_snapshot(attempt)
        last_completed_stage = "post-controls-captured"
        repository_controls_post = _repository_controls_snapshot()
        if repository_controls_post != repository_controls_pre:
            raise ProbeError(
                "repository-control-identity-changed",
                "controls",
                "a repository control changed during probe",
            )
        work_source_post = []
        for name, expected in sorted(SOURCE_IDENTITIES.items()):
            if os.name == "posix" and workspace.descriptor is not None:
                record = _workspace_file_identity_at(
                    workspace.descriptor,
                    name,
                    f"{workspace.protocol_path}/{name}",
                    expected,
                )
            else:
                record = _file_identity(
                    workspace.path.joinpath(*PurePosixPath(name).parts),
                    expected_sha256=str(expected["sha256"]),
                    expected_size=int(expected["size_bytes"]),
                    expected_mode="0600",
                    maximum=1024 * 1024,
                )
                record["mode_octal"] = "0600"
                record["path"] = f"{workspace.protocol_path}/{name}"
                record["resolved_path"] = f"{workspace.protocol_path}/{name}"
            record["relative_path"] = name
            work_source_post.append(record)
        if source_post != source_pre or work_source_post != work_source_pre:
            raise ProbeError(
                "source-identity-changed", "source", "source changed during probe"
            )
        if launcher_post != launcher_pre:
            raise ProbeError(
                "launcher-custody-changed", "controls", "launcher custody changed"
            )
        if tmpdir_pre is None or tmpdir_post["root"] != tmpdir_pre["root"]:
            raise ProbeError(
                "tmpdir-identity-changed",
                "environment",
                "TMPDIR structural identity changed",
            )
        if controls_post != controls_pre:
            raise ProbeError(
                "control-identity-changed", "controls", "toolchain changed"
            )
        last_completed_stage = "post-controls-captured"
    except ProbeError as error:
        failure = error
    except BaseException as error:  # noqa: BLE001
        unexpected_exception_type = type(error).__name__
        failure = ProbeError(
            "unexpected-runner-error",
            "runner",
            "unexpected runner exception",
        )
    finally:
        if monitor is not None:
            try:
                monitor_record = monitor.stop()
                last_completed_stage = "monitor-stopped"
            except BaseException as error:  # noqa: BLE001
                monitor_record = {
                    "anomalies": [
                        {
                            "error_type": type(error).__name__,
                            "monitor_failed": True,
                        }
                    ],
                    "complete": False,
                    "interval_milliseconds": 50,
                    "observed_relevant_processes": [],
                    "sample_count": 0,
                }
        if lock is not None:
            try:
                census_post = hooks.census()
                unexpected_post = hooks.unexpected(census_post)
                last_completed_stage = "post-census-complete"
            except BaseException:  # noqa: BLE001
                if failure is None:
                    failure = ProbeError(
                        "post-census-failed",
                        "exclusivity",
                        "post census failed",
                    )
            lock.record.setdefault(
                "observation_window",
                "acquired-before-readiness-retained-through-claim-pre-census-"
                "version-compile-post-census-and-release",
            )
            lock.record.setdefault("release_attempted", False)
            lock.record.setdefault("release_completed", False)
            lock.record.setdefault("release_error_type", None)
            lock.record.setdefault("release_result", "pending")
            lock.record["release_attempted"] = True
            try:
                lock.release()
                lock.record["release_completed"] = True
                lock.record["release_error_type"] = None
                lock.record["release_result"] = "released"
                last_completed_stage = "lock-release-complete"
            except BaseException as error:  # noqa: BLE001
                lock.record["release_completed"] = False
                lock.record["release_error_type"] = type(error).__name__
                lock.record["release_result"] = "error"
                failure = ProbeError(
                    "lock-release-failed",
                    "exclusivity",
                    "lock release failed",
                )
        if workspace is not None:
            try:
                workspace.close()
            except BaseException as error:  # noqa: BLE001
                if failure is None:
                    failure = ProbeError(
                        "workspace-close-failed",
                        "source",
                        f"workspace close failed: {type(error).__name__}",
                    )
    if (
        monitor_record is not None
        and (
            monitor_record.get("complete") is not True
            or monitor_record.get("anomalies") != []
        )
        and failure is None
    ):
        failure = ProbeError(
            "process-monitor-anomaly",
            "exclusivity",
            "continuous process monitor was incomplete or anomalous",
        )
    if unexpected_post and failure is None:
        failure = ProbeError(
            "exclusive-process-remains",
            "exclusivity",
            "compiler/simulator process remains after probe",
        )
    if (
        compile_result is not None
        and not _required_compile_descendant_observed(monitor_record)
        and failure is None
    ):
        failure = ProbeError(
            "sdk-debug-shell-descendant-not-observed",
            "exclusivity",
            "required sdk_debug_shell compile descendant was not observed",
        )

    try:
        receipt["host"] = hooks.host()
    except BaseException as error:  # noqa: BLE001
        receipt["host"] = None
        if failure is None:
            unexpected_exception_type = type(error).__name__
            failure = ProbeError(
                "host-observation-failed",
                "host",
                "host observation failed",
            )
    receipt["git"] = git_custody
    receipt["repository_controls"] = {
        "after": repository_controls_post,
        "before": repository_controls_pre,
        "unchanged": (
            repository_controls_pre is not None
            and repository_controls_post is not None
            and repository_controls_pre == repository_controls_post
        ),
    }
    receipt["plan"] = {
        "identity": plan_identity,
        "schema": plan.get("schema") if plan is not None else None,
        "state": plan.get("state") if plan is not None else None,
    }
    receipt["controls"] = {
        "after": controls_post,
        "before": controls_pre,
        "unchanged": (
            controls_pre is not None
            and controls_post is not None
            and controls_pre == controls_post
        ),
    }
    receipt["source"] = {
        "repository_after": source_post,
        "repository_before": source_pre,
        "repository_unchanged": (
            source_pre is not None
            and source_post is not None
            and source_pre == source_post
        ),
        "working_copy_after": work_source_post,
        "working_copy_before": work_source_pre,
        "working_copy_unchanged": (
            work_source_pre is not None
            and work_source_post is not None
            and work_source_pre == work_source_post
        ),
    }
    receipt["output"] = output
    receipt["exclusivity"] = {
        "census_post": census_post,
        "census_pre": census_pre,
        "lock": lock.record if lock is not None else None,
        "monitor": monitor_record,
        "unexpected_post": unexpected_post,
        "unexpected_pre": unexpected_pre,
    }
    tmpdir_structural_identity_stable = (
        tmpdir_pre is not None
        and tmpdir_post is not None
        and tmpdir_pre["root"] == tmpdir_post["root"]
    )
    receipt["diagnostics"] = {
        "last_completed_stage": last_completed_stage,
        "unexpected_exception_type": unexpected_exception_type,
    }
    receipt["environment"] = {
        "absent_variables": list(ABSENT_ENVIRONMENT_VARIABLES),
        "literal": environment,
        "sha256": _sha(_canonical(environment)) if environment is not None else None,
        "tmpdir": {
            "after": tmpdir_post,
            "before": tmpdir_pre,
            "structural_identity_stable": tmpdir_structural_identity_stable,
        },
    }
    launcher_unchanged = (
        launcher_pre is not None
        and launcher_post is not None
        and launcher_pre == launcher_post
    )
    custody_requirements_satisfied = (
        launcher_unchanged
        and controls_pre is not None
        and controls_post is not None
        and controls_pre == controls_post
        and tmpdir_structural_identity_stable
        and _required_compile_descendant_observed(monitor_record)
    )
    receipt["launcher_custody"] = {
        "after": launcher_post,
        "before": launcher_pre,
        "custody_requirements_satisfied": custody_requirements_satisfied,
        "policy": LAUNCHER_CUSTODY_POLICY,
        "unchanged": launcher_unchanged,
    }
    release_ok = lock is not None and lock.record.get("release_result") == "released"

    compatible = (
        failure is None
        and environment == _expected_compiler_environment(attempt)
        and custody_requirements_satisfied
        and release_ok
        and compile_result is not None
        and compile_result.exit_status == 0
        and output is not None
        and output.get("exists") is True
        and isinstance(output.get("files"), list)
        and len(output["files"]) > 0
    )
    clean_rejection = (
        failure is None
        and environment == _expected_compiler_environment(attempt)
        and custody_requirements_satisfied
        and release_ok
        and compile_result is not None
        and type(compile_result.exit_status) is int
        and compile_result.exit_status > 0
    )
    if compatible:
        status = "exact-waferqeq-target-compile-recorded"
        reason_codes: list[str] = []
        exit_status = 0
    elif clean_rejection:
        status = "verified-retained-target-compile-failure"
        reason_codes = ["compiler-rejected-waferqeq-target"]
        exit_status = 1
    else:
        status = "invocation-failed-retained"
        reason_codes = [
            failure.code if failure is not None else "compiled-output-invalid"
        ]
        exit_status = 1
    if failure is not None:
        receipt["errors"] = [
            {
                "code": failure.code,
                "message": failure.message,
                "step": failure.step,
            }
        ]
    receipt["outcome"] = {
        "advances_to_f0": False,
        "compiler_observation_recorded": compatible,
        "eligible_for_f0_closure": compatible,
        "output_custody_recorded": compatible,
        "target_compile_established": False,
        "interpretation": (
            NORMAL_OUTCOME_INTERPRETATION
            if compatible
            else FAILURE_OUTCOME_INTERPRETATION
        ),
        "reason_codes": reason_codes,
        "status": status,
    }
    receipt["recorded_at_utc"] = _utc_now()
    return _terminal(
        attempt,
        receipt,
        status=status,
        exit_status=exit_status,
    )


def _validate_emergency_terminal_receipt(
    receipt: dict[str, object],
    *,
    attempt: Attempt,
) -> None:
    """Independently validate the constant-only emergency receipt tier."""

    if (
        set(receipt)
        != {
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
        }
        or receipt["authority"] != AUTHORITY
        or receipt["campaign"]
        != {
            "campaign_root": attempt.protocol_root,
            "classification": "compile-only-waferqeq-target-compile",
            "run_name": RUN_NAME,
        }
        or receipt["schema"] != RECEIPT_SCHEMA
        or receipt["version"] != RECEIPT_VERSION
        or receipt["recorded_at_utc"] is not None
    ):
        raise ProbeError(
            "emergency-terminal-receipt-invalid",
            "terminal",
            "emergency receipt root differs",
        )
    claim = receipt["claim"]
    expected_claim_path = f"{attempt.protocol_root}/{CLAIM_NAME}"
    if (
        not isinstance(claim, dict)
        or set(claim) != {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"}
        or claim["mode_octal"] != "0600"
        or claim["path"] != expected_claim_path
        or claim["resolved_path"] != expected_claim_path
        or claim["sha256"] != _sha(CLAIM_BYTES)
        or claim["size_bytes"] != len(CLAIM_BYTES)
    ):
        raise ProbeError(
            "emergency-terminal-receipt-invalid",
            "terminal",
            "emergency receipt claim differs",
        )
    diagnostics = receipt["diagnostics"]
    if (
        not isinstance(diagnostics, dict)
        or diagnostics.get("last_completed_stage") != "attempt-created"
        or not isinstance(diagnostics.get("unexpected_exception_type"), str)
        or re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]{0,127}",
            diagnostics["unexpected_exception_type"],
        )
        is None
    ):
        raise ProbeError(
            "emergency-terminal-receipt-invalid",
            "terminal",
            "emergency diagnostics differ",
        )
    expected_sections = _emergency_constant_sections()
    for key, expected in expected_sections.items():
        if receipt[key] != expected:
            raise ProbeError(
                "emergency-terminal-receipt-invalid",
                "terminal",
                f"emergency receipt section differs: {key}",
            )
    _receipt_readiness(receipt["readiness"], lock_record=None)


def _emergency_constant_sections() -> dict[str, object]:
    """Return emergency sections that depend only on frozen constants."""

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


def _emergency_terminal_receipt(
    attempt: Attempt,
    *,
    exception_type: str,
    readiness: ReadinessEvidence,
) -> dict[str, object]:
    """Build the minimal verifier-recognized nonadvancing failure receipt."""

    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", exception_type) is None:
        exception_type = "BaseException"
    constant_sections = _emergency_constant_sections()
    receipt: dict[str, object] = {
        "authority": AUTHORITY,
        "campaign": {
            "campaign_root": attempt.protocol_root,
            "classification": "compile-only-waferqeq-target-compile",
            "run_name": RUN_NAME,
        },
        "claim": attempt.claim,
        "diagnostics": {
            "last_completed_stage": "attempt-created",
            "unexpected_exception_type": exception_type,
        },
        **constant_sections,
        "readiness": {
            "record": readiness.record,
            "record_sha256": readiness.record_sha256,
        },
        "recorded_at_utc": None,
        "schema": RECEIPT_SCHEMA,
        "version": RECEIPT_VERSION,
    }
    _validate_emergency_terminal_receipt(receipt, attempt=attempt)
    return receipt


def _terminalize_emergency(
    attempt: Attempt,
    *,
    exception_type: str,
    readiness: ReadinessEvidence,
) -> ProbeResult:
    """Bounded, non-recursive emergency assembly and terminal publication."""

    last_error: BaseException | None = None
    for _ in range(TERMINAL_PUBLICATION_ATTEMPTS):
        try:
            emergency = _emergency_terminal_receipt(
                attempt,
                exception_type=exception_type,
                readiness=readiness,
            )
            return _terminal(
                attempt,
                emergency,
                status="invocation-failed-retained",
                exit_status=1,
                emergency=True,
            )
        except TerminalPublicationError:
            # Publication may already have changed namespace state.  Never
            # construct or attempt a different terminal payload after this.
            raise
        except BaseException as error:  # noqa: BLE001
            last_error = error
    raise TerminalPublicationError(
        "emergency terminal assembly did not complete after bounded recovery: "
        f"{type(last_error).__name__ if last_error is not None else 'unknown'}"
    ) from last_error


def _result_pair_is_exact(result: ProbeResult) -> bool:
    """Check the immutable receipt+sidecar pair after descriptor close faults."""

    try:
        raw = result.receipt_path.read_bytes()
        if len(raw) > 16 * 1024 * 1024:
            return False
        digest = _sha(raw)
        if digest != result.receipt_sha256:
            return False
        sidecar = result.receipt_path.with_name(SIDECAR_NAME).read_bytes()
        return sidecar == f"{digest}  {RECEIPT_NAME}\n".encode("ascii")
    except (OSError, UnicodeError):
        return False


def _assert_preclaim_campaign_absent(root: Path, run_name: str) -> None:
    """Read-only proof that the fixed campaign path is absent before scans."""

    if not root.is_absolute() or run_name != RUN_NAME:
        raise ProbeError(
            "attempt-arguments-invalid",
            "attempt",
            "preclaim absence check requires the fixed absolute run",
        )
    run_root = root / run_name
    try:
        info = run_root.lstat()
    except FileNotFoundError:
        return
    except OSError as error:
        raise ProbeError(
            "attempt-preclaim-residue",
            "attempt",
            "run-001 absence cannot be established",
        ) from error
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ProbeError(
            "attempt-preclaim-residue",
            "attempt",
            "run-001 path exists in an unsafe form",
        )
    try:
        (run_root / CLAIM_NAME).lstat()
    except FileNotFoundError as error:
        raise ProbeError(
            "attempt-preclaim-residue",
            "attempt",
            "run-001 exists without the committed attempt claim",
        ) from error
    except OSError as error:
        raise ProbeError(
            "attempt-preclaim-residue",
            "attempt",
            "run-001 claim presence cannot be established",
        ) from error
    raise ProbeError(
        "attempt-already-consumed",
        "attempt",
        "run-001 already exists and contains an attempt claim",
    )


def _validate_preclaim_readiness(
    readiness: ReadinessEvidence,
    lock: HeldLock,
) -> None:
    """Authenticate qualified and advisory records before any claim mutation."""

    def reject(message: str, *, cause: BaseException | None = None) -> None:
        error = ProbeError("sdk-readiness-record-invalid", "readiness", message)
        if cause is None:
            raise error
        raise error from cause

    if not isinstance(readiness, ReadinessEvidence):
        reject("readiness hook returned an invalid result")
    record = readiness.record
    required = {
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
    }
    if (
        not isinstance(record, dict)
        or set(record) != required
        or record.get("advisory_only") is not True
        or record.get("authority") != READINESS_AUTHORITY
        or record.get("claim_consumed") is not False
        or record.get("launch_counts") != READINESS_ZERO_LAUNCH_COUNTS
        or type(record.get("qualified")) is not bool
        or record.get("schema") != READINESS_SCHEMA
        or record.get("sdk_root")
        != {
            "expected_mode_octal": "0755",
            "expected_path": SDK_DIRECTORY_TEXT,
            "expected_uid": 1000,
        }
    ):
        reject("readiness evidence policy differs")
    if readiness.record_sha256 != _sha(_canonical(record) + b"\n"):
        reject("readiness evidence digest differs")

    shared = record["shared_lock"]
    shared_keys = {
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
    }
    if not isinstance(shared, dict) or set(shared) != shared_keys:
        reject("readiness shared-lock schema differs")
    identity_core = {field: shared[field] for field in LOCK_IDENTITY_FIELDS}
    if (
        shared["acquired"] is not True
        or shared["active_after_readiness"] is not True
        or shared["continuously_held_during_scans"] is not True
        or type(shared["ctime_ns"]) is not int
        or shared["ctime_ns"] < 0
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
        or shared["path"] != SHARED_LOCK_PATH_TEXT
        or shared["resolved_path"] != SHARED_LOCK_PATH_TEXT
        or type(shared["size_bytes"]) is not int
        or shared["size_bytes"] < 0
        or shared["uid"] != 1000
        or any(
            shared[field] != lock.record.get(field)
            for field in LOCK_BINDING_FIELDS
        )
        or shared["identity_sha256"] != _sha(_canonical(identity_core))
    ):
        reject("readiness evidence does not bind the exact held lock")

    def violation_rows(value: object, *, context: str) -> list[dict[str, object]]:
        if not isinstance(value, list) or len(value) > 200_001:
            reject(f"{context} violations differ")
        rows: list[dict[str, object]] = []
        for raw in value:
            if (
                not isinstance(raw, dict)
                or not {"code", "path"} <= set(raw)
                or not set(raw) <= {"code", "mode_octal", "path", "type"}
                or not isinstance(raw["code"], str)
                or not raw["code"]
                or not isinstance(raw["path"], str)
                or not raw["path"]
                or (
                    "mode_octal" in raw
                    and (
                        not isinstance(raw["mode_octal"], str)
                        or re.fullmatch(r"[0-7]{4}", raw["mode_octal"]) is None
                    )
                )
                or (
                    "type" in raw
                    and raw["type"]
                    not in {"directory", "file", "symlink", "unsupported"}
                )
            ):
                reject(f"{context} violation row differs")
            rows.append(raw)
        canonical = [_canonical(row) for row in rows]
        if canonical != sorted(set(canonical)):
            reject(f"{context} violations are not deduplicated and ordered")
        return rows

    def identity_row(raw: object, *, root: bool, context: str) -> dict[str, object]:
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
        if not isinstance(raw, dict) or set(raw) != expected:
            reject(f"{context} identity schema differs")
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
            if type(raw[field]) is not int or raw[field] < 0:
                reject(f"{context} numeric identity differs")
        if (
            not isinstance(raw["mode_octal"], str)
            or re.fullmatch(r"[0-7]{4}", raw["mode_octal"]) is None
            or raw["type"] not in {"directory", "file", "symlink", "unsupported"}
            or not isinstance(raw["path"], str)
        ):
            reject(f"{context} identity differs")
        if root:
            if raw["path"] != SDK_DIRECTORY_TEXT or raw["resolved_path"] not in {
                None,
                SDK_DIRECTORY_TEXT,
            }:
                reject(f"{context} SDK-root path differs")
        else:
            relative = raw["path"]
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
                reject(f"{context} relative path differs")
            if "link_text" in raw and (
                not isinstance(raw["link_text"], str)
                or len(raw["link_text"].encode("utf-8")) > 4096
            ):
                reject(f"{context} link text differs")
        return raw

    def snapshot(raw: object, *, context: str) -> dict[str, object]:
        expected = {
            "aggregate_size_bytes",
            "entries",
            "entry_count",
            "root",
            "scan_complete",
            "tree_sha256",
            "violations",
        }
        if not isinstance(raw, dict) or set(raw) != expected:
            reject(f"{context} schema differs")
        entries_raw = raw["entries"]
        if (
            not isinstance(entries_raw, list)
            or len(entries_raw) > 100_000
            or raw["entry_count"] != len(entries_raw)
            or type(raw["scan_complete"]) is not bool
        ):
            reject(f"{context} bounds or count differs")
        root_row = (
            None
            if raw["root"] is None
            else identity_row(raw["root"], root=True, context=f"{context} root")
        )
        entries = [
            identity_row(item, root=False, context=f"{context} entry")
            for item in entries_raw
        ]
        paths = [str(row["path"]) for row in entries]
        aggregate = sum(
            int(row["size_bytes"]) for row in entries if row["type"] == "file"
        )
        violation_rows(raw["violations"], context=context)
        if (
            paths != sorted(paths)
            or len(paths) != len(set(paths))
            or type(raw["aggregate_size_bytes"]) is not int
            or raw["aggregate_size_bytes"] != aggregate
            or aggregate > 8 * 1024 * 1024 * 1024
            or raw["tree_sha256"]
            != _sha(_canonical({"entries": entries, "root": root_row}))
        ):
            reject(f"{context} tree digest differs")
        return raw

    scans = record["scans"]
    scan_keys = {
        "count",
        "first",
        "first_sha256",
        "identical",
        "second",
        "second_sha256",
    }
    if not isinstance(scans, dict) or set(scans) != scan_keys or scans["count"] != 2:
        reject("readiness scan schema or count differs")
    first = snapshot(scans["first"], context="first readiness scan")
    second = snapshot(scans["second"], context="second readiness scan")
    identical = first == second
    if (
        scans["first_sha256"] != _sha(_canonical(first))
        or scans["second_sha256"] != _sha(_canonical(second))
        or scans["identical"] is not identical
    ):
        reject("readiness scan digest or equality differs")
    combined = [*first["violations"], *second["violations"]]
    if not identical:
        combined.append(
            {
                "code": "sdk-snapshot-drift",
                "path": SDK_DIRECTORY_TEXT,
                "type": "directory",
            }
        )
    by_canonical = {_canonical(item): item for item in combined}
    violations = [by_canonical[key] for key in sorted(by_canonical)]
    qualified = (
        first["scan_complete"] is True
        and second["scan_complete"] is True
        and identical
        and not violations
    )
    if record["violations"] != violations or record["qualified"] is not qualified:
        reject("readiness violation union or qualification predicate differs")
    if qualified:
        try:
            _receipt_readiness(
                {"record": record, "record_sha256": readiness.record_sha256},
                lock_record=lock.record,
            )
        except ProbeError as error:
            reject("qualified readiness evidence is not exact", cause=error)


def _preclaim_failure_result(
    error: ProbeError,
    *,
    run_name: str,
) -> PreclaimFailureResult:
    """Return a bounded diagnostic for an authenticated preclaim rejection."""

    matches = [
        item
        for item in PRECLAIM_ALLOWED_FAILURES
        if item["code"] == error.code and item["step"] == error.step
    ]
    if len(matches) != 1:
        raise error
    selected = matches[0]

    record = json.loads(_canonical(PRECLAIM_FAILURE_POLICY))
    if not isinstance(record, dict):
        raise TypeError("preclaim failure policy must be an object")
    exit_status = record.pop("exit_status", None)
    record["error"] = {
        "code": selected["code"],
        "message": selected["message"],
        "step": selected["step"],
    }
    record["status"] = selected["status"]
    status = record["status"]
    if (
        not isinstance(exit_status, int)
        or isinstance(exit_status, bool)
        or not isinstance(status, str)
    ):
        raise TypeError("preclaim failure policy result fields are invalid")
    record["authority"] = dict(AUTHORITY)
    record["run_name"] = run_name
    raw = _canonical(record) + b"\n"
    return PreclaimFailureResult(
        record=record,
        record_sha256=_sha(raw),
        status=status,
        exit_status=exit_status,
    )


def run_target_compile_probe(
    *,
    run_name: str = RUN_NAME,
    _evidence_root: Path = EVIDENCE_ROOT,
    _hooks: Hooks | None = None,
) -> ProbeResult | ReadinessAdvisoryResult | PreclaimFailureResult:
    """Evaluate readiness, then consume the fixed attempt only if qualified."""

    hooks = _default_hooks() if _hooks is None else _hooks
    using_default_hooks = _hooks is None
    if using_default_hooks and _evidence_root != EVIDENCE_ROOT:
        return _preclaim_failure_result(
            ProbeError(
                "evidence-root-mismatch",
                "attempt",
                "production probe requires the exact frozen evidence root",
            ),
            run_name=run_name,
        )
    if not hooks.platform_ok():
        return _preclaim_failure_result(
            ProbeError("platform-unsupported", "platform", "probe is Linux-only"),
            run_name=run_name,
        )
    if using_default_hooks:
        try:
            _validate_production_startup()
        except ProbeError as error:
            return _preclaim_failure_result(error, run_name=run_name)

    try:
        held_lock = hooks.acquire_lock(SHARED_LOCK_PATH)
    except ProbeError as error:
        normalized = (
            error
            if error.code in {"sdk-readiness-failed", "sdk-readiness-record-invalid"}
            else ProbeError(
                "sdk-readiness-failed",
                "readiness",
                "preclaim readiness lock acquisition failed",
            )
        )
        return _preclaim_failure_result(normalized, run_name=run_name)
    except Exception:
        return _preclaim_failure_result(
            ProbeError(
                "sdk-readiness-failed",
                "readiness",
                "preclaim readiness lock acquisition failed",
            ),
            run_name=run_name,
        )

    try:
        try:
            _assert_preclaim_campaign_absent(_evidence_root, run_name)
        except ProbeError as error:
            return _preclaim_failure_result(error, run_name=run_name)
        if hooks.readiness_under_lock is None:
            return _preclaim_failure_result(
                ProbeError(
                    "sdk-readiness-failed",
                    "readiness",
                    "preclaim readiness evaluation failed",
                ),
                run_name=run_name,
            )
        try:
            readiness = hooks.readiness_under_lock(held_lock)
            _validate_preclaim_readiness(readiness, held_lock)
        except ProbeError as error:
            normalized = (
                error
                if error.code
                in {"sdk-readiness-failed", "sdk-readiness-record-invalid"}
                else ProbeError(
                    "sdk-readiness-failed",
                    "readiness",
                    "preclaim readiness evaluation failed",
                )
            )
            return _preclaim_failure_result(normalized, run_name=run_name)
        except Exception:
            return _preclaim_failure_result(
                ProbeError(
                    "sdk-readiness-failed",
                    "readiness",
                    "preclaim readiness evaluation failed",
                ),
                run_name=run_name,
            )
        if readiness.record["qualified"] is not True:
            return ReadinessAdvisoryResult(
                record=readiness.record,
                record_sha256=readiness.record_sha256,
            )
        try:
            preloaded_plan = hooks.load_plan()
            preclaim_static_custody = _preclaim_static_custody(
                hooks,
                plan_identity=preloaded_plan[1],
            )
            _assert_preclaim_campaign_absent(_evidence_root, run_name)
        except ProbeError as error:
            normalized = (
                error
                if any(
                    item["code"] == error.code and item["step"] == error.step
                    for item in PRECLAIM_ALLOWED_FAILURES
                )
                else ProbeError(
                    "preclaim-static-custody-invalid",
                    "custody",
                    "preclaim static custody was rejected",
                )
            )
            return _preclaim_failure_result(normalized, run_name=run_name)
        except Exception:
            return _preclaim_failure_result(
                ProbeError(
                    "preclaim-static-custody-invalid",
                    "custody",
                    "preclaim static custody was rejected",
                ),
                run_name=run_name,
            )

        attempt: Attempt | None = None
        result: ProbeResult | None = None
        try:
            try:
                try:
                    attempt = hooks.create_attempt(_evidence_root, run_name)
                except ClaimedAttemptHandoff as handoff:
                    attempt = handoff.attempt
                    attempt = _recover_claimed_attempt(attempt, handoff.cause)
                if attempt is None or attempt.claim is None:
                    raise ProbeError(
                        "attempt-custody-missing",
                        "attempt",
                        "attempt creation returned without an exact claim",
                    )
                result = _run_claimed_target_compile(
                    attempt=attempt,
                    hooks=hooks,
                    using_default_hooks=using_default_hooks,
                    run_name=run_name,
                    held_lock=held_lock,
                    readiness=readiness,
                    preloaded_plan=preloaded_plan,
                    preclaim_static_custody=preclaim_static_custody,
                )
            except TerminalPublicationError:
                raise
            except BaseException as error:
                if attempt is None or attempt.claim is None:
                    raise
                result = _terminalize_emergency(
                    attempt,
                    exception_type=type(error).__name__,
                    readiness=readiness,
                )
            return result
        finally:
            if attempt is not None:
                try:
                    attempt.close()
                except BaseException:
                    if result is None or not _result_pair_is_exact(result):
                        raise
                    # Publication is already immutable and authoritative.  A close
                    # fault cannot rewrite or contradict the committed evidence pair.
    finally:
        held_lock.release()


REPOSITORY_CONTROL_NAMES: Final = (
    "closure_builder",
    "closure_schema",
    "seal_manifest_schema",
    "launcher",
    "readiness",
    "runner",
    "verifier",
)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the fixed one-shot D0R4 WaferQEq target compile probe."
    )
    parser.add_argument("--run-name", default=RUN_NAME, choices=[RUN_NAME])
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments = _parse_args(argv)
    result = run_target_compile_probe(run_name=arguments.run_name)
    if isinstance(result, (ReadinessAdvisoryResult, PreclaimFailureResult)):
        sys.stdout.buffer.write(_canonical(result.record) + b"\n")
        return result.exit_status
    print(
        json.dumps(
            {
                "receipt_path": str(result.receipt_path),
                "receipt_sha256": result.receipt_sha256,
                "status": result.status,
            },
            sort_keys=True,
        )
    )
    return result.exit_status


if __name__ == "__main__":
    raise SystemExit(main())
