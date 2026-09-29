"""Construct the canonical prospective Experiment016 D0R3 plan-v1.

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
    "provenance/d0r3/exp016-d0r3-generic-compat-probe-plan-v1.json"
)
REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
PLAN_PATH: Final = REPOSITORY_ROOT / PLAN_RELATIVE_PATH

RUN_NAME: Final = "run-001"
SOURCE_ROOT_TEXT: Final = "/home/ubuntu/wafer-qeq-d0r3-source-v1"
CAMPAIGN_ROOT_TEXT: Final = (
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001"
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
VERSION_PROBE_SHA256: Final = (
    "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"
)

PLAN_SCHEMA: Final = "waferqeq.exp016.d0r3-generic-compatibility-plan.v1"
PLAN_VERSION: Final = 1
RECEIPT_SCHEMA: Final = (
    "waferqeq.exp016.d0r3-generic-compatibility-receipt.v1"
)
RECEIPT_VERSION: Final = 1
VERIFICATION_SCHEMA: Final = (
    "waferqeq.exp016.d0r3-generic-compatibility-verification.v1"
)
VERIFICATION_VERSION: Final = 1
READINESS_SCHEMA: Final = "waferqeq.exp016.d0r2-sdk-readiness.v1"
PRECLAIM_FAILURE_SCHEMA: Final = (
    "waferqeq.exp016.d0r3-preclaim-failure.v1"
)
CLOSURE_SCHEMA: Final = (
    "waferqeq.experiment016.d0r3-generic-compatibility-closure.v1"
)
CLOSURE_VERSION: Final = 1

COMPAT_SOURCE_TAG: Final = "private-d0r3-exp016-compat-source-v1"
TAG_NARRATIVE: Final = (
    "WaferQEq Experiment016 D0R3 generic compatibility source v1."
)
TAG_FIELD_ORDER: Final = (
    "compat-source-commit",
    "compat-source-tree",
    "plan-sha256",
    "layout-sha256",
    "pe-program-sha256",
    "runner-sha256",
    "verifier-sha256",
    "readiness-sha256",
    "closure-builder-sha256",
    "closure-schema-sha256",
    "version-probe-sha256",
)

AUTHORITY: Final = {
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

D0R2_PREDECESSOR: Final = {
    "attempt_consumed": True,
    "claim_sha256": (
        "3b69a4ffb79eb7c58e0635cafb8f79066cdd8684faf3c851d8a7793b8ceee779"
    ),
    "commit": "8dcfdf01453e2a8fdb4731ab7335c0c14da7c7df",
    "compatibility_established": False,
    "compatibility_tag": "private-d0r2-exp016-compat-source-v2",
    "compatibility_tag_object": "cbc8dd150e69332c08b47a0567dc5b2958bb1e99",
    "compiler_exit_status": 0,
    "formal_status": "generic-toolchain-syntax-not-established",
    "launch_counts": {"runtime": 0, "simulator": 0, "wse": 0},
    "nonadvancing": True,
    "qualifying": False,
    "reason_codes": ["process-monitor-anomaly"],
    "receipt_sidecar_sha256": (
        "b22a84694fd828193070fa5be3b288fe96d00b86eadc839481296de8859f7857"
    ),
    "sealed_run_archive_sha256": (
        "ab11dcb6badc89c627228005a15e47ad63b1d5050c418c17fbaa53b88d2d8658"
    ),
    "terminal_receipt_sha256": (
        "25a8b0060e98a8d9a23772b5288940496276a269f1587727a33f2b94226b4e90"
    ),
    "tree": "f6463acc3ac120a285df1cfda637a9111d6afa1f",
}

SOURCE_FILES: Final = {
    "layout.csl": {
        "sha256": (
            "ea1d2d3fb6dd82996e2ab2f48de3e48ace974bb5c602ba03ddc82b99129c74a6"
        ),
        "size_bytes": 658,
    },
    "pe_program.csl": {
        "sha256": (
            "d16caa3c859d1704cbe786d5128fb26c7d779efda811f14d8b6cf2c425feee12"
        ),
        "size_bytes": 484,
    },
}

COMPILE_ARGV: Final = (
    f"{SDK_DIRECTORY_TEXT}/cslc",
    "./layout.csl",
    "--arch=wse3",
    "--fabric-dims=8,3",
    "--fabric-offsets=4,1",
    "-o",
    "out",
    "--memcpy",
    "--channels=1",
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
        "absent_variables": ["CSL_IMPORT_PATH", "IMPORT_PATH"],
        "empty_bind_behavior": {
            "apptainer_version": "1.5.1",
            "parser": "ParseBindPath",
            "standalone_empty_bind_is_skipped": True,
        },
        "literal": literal,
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


def build_plan_v1() -> dict[str, object]:
    """Build a fresh plan-v1 object without consulting plan-v1."""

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
                "waferqeq-exp016-d0r3-compat-v1-attempt run-001\n"
            ),
            "fresh_o_excl_required": True,
            "outcome_selection_permitted": False,
            "rerun_permitted": False,
        },
        "closure_policy": {
            "advances_to_d0r3_target_compile": False,
            "builder_path": "tools/build_exp016_d0r3_compat_closure_record.py",
            "nonadvancing": True,
            "output_path": (
                "provenance/d0r3/"
                "exp016-d0r3-compat-v1-run-001-record-v1.json"
            ),
            "required_verification_modes": ["offline", "same-host"],
            "schema": CLOSURE_SCHEMA,
            "schema_path": (
                "provenance/d0r3/"
                "exp016-d0r3-generic-compat-closure-schema-v1.json"
            ),
            "successful_receipt_required": True,
            "version": CLOSURE_VERSION,
        },
        "compile_argv": list(COMPILE_ARGV),
        "compile_command": " ".join(COMPILE_ARGV),
        "compiler_invocations": 1,
        "d0r2_predecessor": dict(D0R2_PREDECESSOR),
        "environment": environment,
        "external_controls": [dict(record) for record in EXTERNAL_CONTROLS],
        "git_custody": {
            "detached_head_required": True,
            "expected_origin": "https://github.com/eyupbasaran/wafer-qeq.git",
            "message_field_order": list(TAG_FIELD_ORDER),
            "message_narrative": TAG_NARRATIVE,
            "sole_annotated_tag": COMPAT_SOURCE_TAG,
            "tag_values_are_dynamically_reconstructed": True,
            "tagger_identity": "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>",
            "worktree_clean_required": True,
        },
        "interpretation": {
            "failure": (
                "Does not establish generic syntax compatibility and "
                "authorizes no further action."
            ),
            "success": (
                "Establishes only syntax compatibility for this exact "
                "independent 1x1 program under the recorded toolchain."
            ),
            "success_authorizes_f0": False,
            "success_authorizes_science_or_performance": False,
            "success_authorizes_target_compile": False,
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
        },
        "limits": {
            "compile_timeout_seconds": 60,
            "max_stream_bytes_per_stream": 4_194_304,
            "max_tree_bytes": 2_147_483_648,
            "max_tree_entries": 100_000,
            "monitor_interval_milliseconds": 50,
            "version_timeout_seconds": 10,
        },
        "preclaim_failure_policy": {
            "advisory_only": True,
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
                "tools/build_exp016_d0r3_compat_closure_record.py"
            ),
            "closure_schema": _repository_control(
                "provenance/d0r3/"
                "exp016-d0r3-generic-compat-closure-schema-v1.json"
            ),
            "readiness": _repository_control(
                "tools/exp016_d0r2_sdk_readiness.py"
            ),
            "runner": _repository_control(
                "tools/run_exp016_d0r3_generic_compat_probe.py"
            ),
            "verifier": _repository_control(
                "tools/verify_exp016_d0r3_generic_compat_receipt.py"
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
            "same_lock_through_postflight": True,
            "scan_count": 2,
            "schema": READINESS_SCHEMA,
        },
        "shared_lock_path": SHARED_LOCK_PATH_TEXT,
        "source_files": {
            name: dict(record) for name, record in SOURCE_FILES.items()
        },
        "state": "prospectively-frozen-before-run-001",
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

    return canonical_json_bytes(build_plan_v1()) + b"\n"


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
        help="read-only check of PATH (default: the repository plan-v1)",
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
            print(f"plan-v1 check failed: {error}", file=sys.stderr)
            return 2
        if observed != expected:
            print("plan-v1 check failed: bytes differ", file=sys.stderr)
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
