"""Independent verifier for the D0R3 generic compatibility receipt.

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
RUNNER_PATH: Final = REPOSITORY_ROOT / "tools/run_exp016_d0r3_generic_compat_probe.py"
READINESS_PATH: Final = REPOSITORY_ROOT / "tools/exp016_d0r2_sdk_readiness.py"
CLOSURE_BUILDER_RELATIVE_PATH: Final = (
    "tools/build_exp016_d0r3_compat_closure_record.py"
)
CLOSURE_SCHEMA_RELATIVE_PATH: Final = (
    "provenance/d0r3/exp016-d0r3-generic-compat-closure-schema-v1.json"
)
CLOSURE_BUILDER_PATH: Final = REPOSITORY_ROOT / CLOSURE_BUILDER_RELATIVE_PATH
CLOSURE_SCHEMA_PATH: Final = REPOSITORY_ROOT / CLOSURE_SCHEMA_RELATIVE_PATH
PLAN_PATH: Final = (
    REPOSITORY_ROOT / "provenance/d0r3/exp016-d0r3-generic-compat-probe-plan-v1.json"
)
SOURCE_ROOT: Final = (
    REPOSITORY_ROOT / "experiments/016_generic_csl_backend/d0r3_compat_v1"
)
VERSION_PROBE_PATH: Final = REPOSITORY_ROOT / "tools/exp016_cslc_version_probe_v1"
CAMPAIGN_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001"
)
CAMPAIGN_ROOT_TEXT: Final = CAMPAIGN_ROOT.as_posix()
SHARED_LOCK_PATH: Final = "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
CLAIM_NAME: Final = "attempt.claim"
CLAIM_BYTES: Final = b"waferqeq-exp016-d0r3-compat-v1-attempt run-001\n"
RECEIPT_NAME: Final = "exp016-d0r3-generic-compat-receipt.json"
SIDECAR_NAME: Final = "exp016-d0r3-generic-compat-receipt.sha256"
RECEIPT_SCHEMA: Final = "waferqeq.exp016.d0r3-generic-compatibility-receipt.v1"
RECEIPT_VERSION: Final = 1
PLAN_SCHEMA: Final = "waferqeq.exp016.d0r3-generic-compatibility-plan.v1"
PLAN_VERSION: Final = 1
RESULT_SCHEMA: Final = "waferqeq.exp016.d0r3-generic-compatibility-verification.v1"
RESULT_VERSION: Final = 1
PRECLAIM_FAILURE_SCHEMA: Final = "waferqeq.exp016.d0r3-preclaim-failure.v1"
CLOSURE_SCHEMA: Final = (
    "waferqeq.experiment016.d0r3-generic-compatibility-closure.v1"
)
CLOSURE_VERSION: Final = 1
COMPATIBLE_VERIFICATION_STATUS: Final = (
    "verified-generic-toolchain-syntax-compatible"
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
    "Success establishes only syntax compatibility for this exact independent "
    "1x1 program and toolchain; neither outcome authorizes a WaferQEq target "
    "compile, F0, science, performance, runtime, simulation, or WSE execution."
)
PRECLAIM_FAILURE_POLICY: Final = {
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
}
CLOSURE_POLICY: Final = {
    "advances_to_d0r3_target_compile": False,
    "builder_path": CLOSURE_BUILDER_RELATIVE_PATH,
    "nonadvancing": True,
    "output_path": (
        "provenance/d0r3/exp016-d0r3-compat-v1-run-001-record-v1.json"
    ),
    "required_verification_modes": ["offline", "same-host"],
    "schema": CLOSURE_SCHEMA,
    "schema_path": CLOSURE_SCHEMA_RELATIVE_PATH,
    "successful_receipt_required": True,
    "version": CLOSURE_VERSION,
}
COMPAT_SOURCE_TAG: Final = "private-d0r3-exp016-compat-source-v1"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
TAGGER_IDENTITY: Final = "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>"
TAG_NARRATIVE: Final = "WaferQEq Experiment016 D0R3 generic compatibility source v1."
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
SOURCE_IDENTITIES: Final = {
    "layout.csl": {
        "sha256": "ea1d2d3fb6dd82996e2ab2f48de3e48ace974bb5c602ba03ddc82b99129c74a6",
        "size_bytes": 658,
    },
    "pe_program.csl": {
        "sha256": "d16caa3c859d1704cbe786d5128fb26c7d779efda811f14d8b6cf2c425feee12",
        "size_bytes": 484,
    },
}
EXPECTED_REPOSITORY_ROOT_TEXT: Final = "/home/ubuntu/wafer-qeq-d0r3-source-v1"
EXPECTED_REPOSITORY_ROOT: Final = Path(EXPECTED_REPOSITORY_ROOT_TEXT)
VERSION_PROBE_EXECUTION_PATH: Final = (
    f"{EXPECTED_REPOSITORY_ROOT_TEXT}/tools/exp016_cslc_version_probe_v1"
)
PLAN_PROTOCOL_PATH_TEXT: Final = (
    f"{EXPECTED_REPOSITORY_ROOT_TEXT}/provenance/d0r3/"
    "exp016-d0r3-generic-compat-probe-plan-v1.json"
)
COMPILE_ARGV: Final = [
    "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
    "./layout.csl",
    "--arch=wse3",
    "--fabric-dims=8,3",
    "--fabric-offsets=4,1",
    "-o",
    "out",
    "--memcpy",
    "--channels=1",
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
                "plan-claim-mismatch",
                "plan-contract-mismatch",
                "plan-control-schema",
                "plan-git-mismatch",
                "plan-interpretation-mismatch",
                "plan-invocation-mismatch",
                "plan-launcher-custody-mismatch",
                "plan-limits-mismatch",
                "plan-repository-control-mismatch",
                "plan-schema-mismatch",
                "plan-version-mismatch",
            }
        ),
        "source": frozenset(
            {
                "source-copy-input-mismatch",
                "source-identity-changed",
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
            "authority",
            "campaign_root",
            "claim_policy",
            "closure_policy",
            "compile_argv",
            "compile_command",
            "compiler_invocations",
            "d0r2_predecessor",
            "external_controls",
            "environment",
            "git_custody",
            "interpretation",
            "launch_counts",
            "launcher_custody",
            "limits",
            "preclaim_failure_policy",
            "repository_controls",
            "run_name",
            "schema",
            "shared_lock_path",
            "sdk_readiness",
            "source_files",
            "state",
            "version",
            "version_probe",
        },
        context="plan",
    )
    if (
        plan["schema"] != PLAN_SCHEMA
        or plan["version"] != PLAN_VERSION
        or plan["state"] != "prospectively-frozen-before-run-001"
        or plan["authority"] != AUTHORITY
        or plan["campaign_root"] != CAMPAIGN_ROOT_TEXT
        or plan["run_name"] != "run-001"
        or plan["shared_lock_path"] != SHARED_LOCK_PATH
        or plan["compile_command"] != " ".join(COMPILE_ARGV)
        or plan["compile_argv"] != COMPILE_ARGV
        or plan["compiler_invocations"] != 1
        or plan["source_files"] != SOURCE_IDENTITIES
        or plan["external_controls"] != list(CONTROL_SPECS)
        or plan["environment"] != ENVIRONMENT_POLICY
        or plan["launch_counts"] != {"runtime": 0, "simulator": 0, "wse": 0}
        or plan["launcher_custody"] != LAUNCHER_CUSTODY_POLICY
        or plan["sdk_readiness"] != SDK_READINESS_POLICY
        or plan["d0r2_predecessor"] != D0R2_PREDECESSOR
    ):
        raise VerificationError("plan fixed values differ")
    git = _keys(
        plan["git_custody"],
        {
            "detached_head_required",
            "expected_origin",
            "message_field_order",
            "message_narrative",
            "sole_annotated_tag",
            "tag_values_are_dynamically_reconstructed",
            "tagger_identity",
            "worktree_clean_required",
        },
        context="plan git custody",
    )
    if (
        git["expected_origin"] != EXPECTED_ORIGIN
        or git["sole_annotated_tag"] != COMPAT_SOURCE_TAG
        or git["tagger_identity"] != TAGGER_IDENTITY
        or git["message_narrative"] != TAG_NARRATIVE
        or git["message_field_order"] != list(TAG_FIELD_ORDER)
        or git["detached_head_required"] is not True
        or git["worktree_clean_required"] is not True
        or git["tag_values_are_dynamically_reconstructed"] is not True
    ):
        raise VerificationError("plan Git custody differs")
    claim = _keys(
        plan["claim_policy"],
        {
            "attempt_claim_name",
            "attempt_claim_text",
            "fresh_o_excl_required",
            "outcome_selection_permitted",
            "rerun_permitted",
        },
        context="plan claim policy",
    )
    if claim != {
        "attempt_claim_name": CLAIM_NAME,
        "attempt_claim_text": CLAIM_BYTES.decode("ascii"),
        "fresh_o_excl_required": True,
        "outcome_selection_permitted": False,
        "rerun_permitted": False,
    }:
        raise VerificationError("plan claim policy differs")

    preclaim_failure = _keys(
        plan["preclaim_failure_policy"],
        set(PRECLAIM_FAILURE_POLICY),
        context="plan preclaim failure policy",
    )
    _keys(
        preclaim_failure["error"],
        {"code", "message", "step"},
        context="plan preclaim failure error",
    )
    _keys(
        preclaim_failure["launch_counts"],
        {
            "child_process",
            "compiler",
            "runtime",
            "simulator",
            "version_probe",
            "wse",
        },
        context="plan preclaim failure launch counts",
    )
    if preclaim_failure != PRECLAIM_FAILURE_POLICY:
        raise VerificationError("plan preclaim failure policy differs")

    closure = _keys(
        plan["closure_policy"],
        set(CLOSURE_POLICY),
        context="plan closure policy",
    )
    if closure != CLOSURE_POLICY:
        raise VerificationError("plan closure policy differs")

    interpretation = _keys(
        plan["interpretation"],
        {
            "failure",
            "success",
            "success_authorizes_f0",
            "success_authorizes_science_or_performance",
            "success_authorizes_target_compile",
        },
        context="plan interpretation",
    )
    if interpretation != {
        "failure": (
            "Does not establish generic syntax compatibility and authorizes "
            "no further action."
        ),
        "success": (
            "Establishes only syntax compatibility for this exact independent "
            "1x1 program under the recorded toolchain."
        ),
        "success_authorizes_f0": False,
        "success_authorizes_science_or_performance": False,
        "success_authorizes_target_compile": False,
    }:
        raise VerificationError("plan interpretation differs")

    limits = _keys(
        plan["limits"],
        {
            "compile_timeout_seconds",
            "max_stream_bytes_per_stream",
            "max_tree_bytes",
            "max_tree_entries",
            "monitor_interval_milliseconds",
            "version_timeout_seconds",
        },
        context="plan limits",
    )
    if limits != {
        "compile_timeout_seconds": 60,
        "max_stream_bytes_per_stream": MAX_STREAM_BYTES,
        "max_tree_bytes": MAX_TREE_BYTES,
        "max_tree_entries": MAX_TREE_ENTRIES,
        "monitor_interval_milliseconds": 50,
        "version_timeout_seconds": 10,
    }:
        raise VerificationError("plan limits differ")

    repository = _keys(
        plan["repository_controls"],
        {
            "closure_builder",
            "closure_schema",
            "readiness",
            "runner",
            "verifier",
            "version_probe",
        },
        context="plan repository controls",
    )
    _keys(
        repository["closure_builder"],
        {"identity_bound_by_annotated_tag_and_receipt", "path"},
        context="plan closure-builder control",
    )
    _keys(
        repository["closure_schema"],
        {"identity_bound_by_annotated_tag_and_receipt", "path"},
        context="plan closure-schema control",
    )
    _keys(
        repository["readiness"],
        {"identity_bound_by_annotated_tag_and_receipt", "path"},
        context="plan readiness control",
    )
    _keys(
        repository["runner"],
        {"identity_bound_by_annotated_tag_and_receipt", "path"},
        context="plan runner control",
    )
    _keys(
        repository["verifier"],
        {"identity_bound_by_annotated_tag_and_receipt", "path"},
        context="plan verifier control",
    )
    _keys(
        repository["version_probe"],
        {"path", "sha256", "size_bytes"},
        context="plan version-probe control",
    )
    if repository != {
        "closure_builder": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": CLOSURE_BUILDER_RELATIVE_PATH,
        },
        "closure_schema": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": CLOSURE_SCHEMA_RELATIVE_PATH,
        },
        "readiness": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": "tools/exp016_d0r2_sdk_readiness.py",
        },
        "runner": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": "tools/run_exp016_d0r3_generic_compat_probe.py",
        },
        "verifier": {
            "identity_bound_by_annotated_tag_and_receipt": True,
            "path": "tools/verify_exp016_d0r3_generic_compat_receipt.py",
        },
        "version_probe": {
            "path": "tools/exp016_cslc_version_probe_v1",
            "sha256": _control_spec("version_probe")["sha256"],
            "size_bytes": _control_spec("version_probe")["size_bytes"],
        },
    }:
        raise VerificationError("plan repository controls differ")

    sources = _keys(
        plan["source_files"],
        set(SOURCE_IDENTITIES),
        context="plan source files",
    )
    for name, expected in SOURCE_IDENTITIES.items():
        _keys(
            sources[name],
            set(expected),
            context=f"plan source file {name}",
        )

    controls = plan["external_controls"]
    if not isinstance(controls, list) or len(controls) != len(CONTROL_SPECS):
        raise VerificationError("plan external controls differ")
    for index, (control, expected) in enumerate(
        zip(controls, CONTROL_SPECS, strict=True)
    ):
        _keys(
            control,
            set(expected),
            context=f"plan external control {index}",
        )

    version_probe = _keys(
        plan["version_probe"],
        {
            "argv",
            "expected_stderr",
            "expected_stdout",
            "invocations",
            "must_complete_before_compile",
        },
        context="plan version probe",
    )
    if version_probe != {
        "argv": ["tools/exp016_cslc_version_probe_v1", "--version"],
        "expected_stderr": "",
        "expected_stdout": EXPECTED_VERSION_STDOUT.decode("ascii"),
        "invocations": 1,
        "must_complete_before_compile": True,
    }:
        raise VerificationError("plan version probe differs")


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
        literal != GENERIC_ENVIRONMENT_LITERAL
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
        or record["authority"] != AUTHORITY
        or record["claim_consumed"] is not False
        or record["launch_counts"]
        != {
            "child_process": 0,
            "compiler": 0,
            "runtime": 0,
            "simulator": 0,
            "version_probe": 0,
            "wse": 0,
        }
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
    if not isinstance(value, list) or len(value) != 2:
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
    relative = (
        name
        if working_copy
        else f"experiments/016_generic_csl_backend/d0r3_compat_v1/{name}"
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
        repository = [
            row for row in before if row["relative_path"].endswith("/" + name)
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
        "readiness": "tools/exp016_d0r2_sdk_readiness.py",
        "runner": "tools/run_exp016_d0r3_generic_compat_probe.py",
        "verifier": "tools/verify_exp016_d0r3_generic_compat_receipt.py",
    }[name]
    path = f"{EXPECTED_REPOSITORY_ROOT_TEXT}/{relative}"
    recorded = _identity_projection(recorded_value, context=context)
    if recorded != {
        "mode_octal": "0644",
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
            "readiness",
            "runner",
            "verifier",
        }
    ):
        raise VerificationError("repository control continuity differs")
    for name, actual in (
        ("closure_builder", closure_builder_identity),
        ("closure_schema", closure_schema_identity),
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
        "compat-source-commit": git["commit"],
        "compat-source-tree": git["tree"],
        "plan-sha256": plan_sha256,
        "layout-sha256": SOURCE_IDENTITIES["layout.csl"]["sha256"],
        "pe-program-sha256": SOURCE_IDENTITIES["pe_program.csl"]["sha256"],
        "runner-sha256": runner_sha256,
        "verifier-sha256": verifier_sha256,
        "readiness-sha256": readiness_sha256,
        "closure-builder-sha256": closure_builder_sha256,
        "closure-schema-sha256": closure_schema_sha256,
        "version-probe-sha256": _control_spec("version_probe")["sha256"],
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
        or git["exact_head_tags"] != [COMPAT_SOURCE_TAG]
        or git["tag"] != COMPAT_SOURCE_TAG
        or git["origin"] != EXPECTED_ORIGIN
        or git["tagger_identity"] != TAGGER_IDENTITY
        or git["message_narrative"] != TAG_NARRATIVE
        or git["message_field_order"] != list(TAG_FIELD_ORDER)
        or git["read_only_git_probe_count"] != 10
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
        if role == "singularity_alias":
            alias = Path(str(expected["path"]))
            before = alias.lstat()
            if not stat.S_ISLNK(before.st_mode):
                raise VerificationError("same-host singularity alias is not a symlink")
            try:
                link_text = os.readlink(alias)
                resolved = alias.resolve(strict=True)
                after = alias.lstat()
            except OSError as error:
                raise VerificationError(
                    "same-host singularity alias unavailable"
                ) from error
            if (
                link_text != expected["link_text"]
                or resolved != APPTAINER_PATH
                or _fingerprint(before) != _fingerprint(after)
            ):
                raise VerificationError("same-host singularity alias differs")
            path = APPTAINER_PATH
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
        if role not in {"version_probe", "singularity_alias"} and (
            identity["resolved_path"] != expected["resolved_path"]
        ):
            raise VerificationError(f"same-host control resolution differs: {role}")


def _git_text(*arguments: str) -> str:
    try:
        completed = subprocess.run(
            ("git", *arguments),
            cwd=REPOSITORY_ROOT,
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
        or _git_text("tag", "--points-at", "HEAD").splitlines() != [COMPAT_SOURCE_TAG]
        or _git_text("cat-file", "-t", f"refs/tags/{COMPAT_SOURCE_TAG}") != "tag\n"
        or _git_text("rev-parse", f"refs/tags/{COMPAT_SOURCE_TAG}").strip()
        != git["tag_object"]
        or _git_text("rev-parse", f"{COMPAT_SOURCE_TAG}^{{commit}}").strip()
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
        or headers[2] != f"tag {COMPAT_SOURCE_TAG}"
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
    live_sources = {}
    for name, expected in SOURCE_IDENTITIES.items():
        raw, identity = _read_identity(
            SOURCE_ROOT / name,
            maximum=1024 * 1024,
            expected_sha256=str(expected["sha256"]),
            expected_size=int(expected["size_bytes"]),
            expected_mode="0644",
        )
        if b"\r" in raw or raw.startswith(b"\xef\xbb\xbf"):
            raise VerificationError(f"{name} is not canonical LF/ASCII")
        try:
            raw.decode("ascii")
        except UnicodeDecodeError as error:
            raise VerificationError(f"{name} is not ASCII") from error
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
        or campaign["classification"] != "compile-only-generic-toolchain-syntax-probe"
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
            "advances_to_d0r3_target_compile",
            "compatibility_established",
            "interpretation",
            "reason_codes",
            "status",
        },
        context="outcome",
    )
    success = (
        outcome["status"] == "generic-toolchain-syntax-compatible"
        and outcome["compatibility_established"] is True
        and outcome["reason_codes"] == []
        and receipt["errors"] == []
        and compile_process["exit_status"] == 0
        and len(output["files"]) > 0
    )
    rejection = (
        outcome["status"] == "generic-toolchain-syntax-not-established"
        and outcome["compatibility_established"] is False
        and outcome["reason_codes"] == ["compiler-rejected-generic-probe"]
        and receipt["errors"] == []
        and compile_process["exit_status"] > 0
    )
    if (
        outcome["advances_to_d0r3_target_compile"] is not False
        or outcome["interpretation"] != NORMAL_OUTCOME_INTERPRETATION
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
        "advances_to_d0r3_target_compile": False,
        "authority": AUTHORITY,
        "compatibility_established": success,
        "offline_nonadvancing": not same_host,
        "receipt_sha256": receipt_identity["sha256"],
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": same_host_processes,
        "schema": RESULT_SCHEMA,
        "sidecar_sha256": sidecar_identity["sha256"],
        "status": (
            "verified-generic-toolchain-syntax-compatible"
            if success
            else "verified-retained-generic-compiler-rejection"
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
        environment["literal"] == GENERIC_ENVIRONMENT_LITERAL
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
            and environment["literal"] == GENERIC_ENVIRONMENT_LITERAL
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
    elif reason in output_failures:
        stage_ok = (
            compiler_recorded
            and version_exact
            and compile_clean
            and prepared
            and output is None
            and source["repository_after"] is None
            and controls["after"] is None
            and repositories["after"] is None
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
        stage_ok = (
            zero_processes
            and output is None
            or (
                compiler_recorded
                and version_exact
                and compile_clean
                and prepared
                and output is not None
                and not full_unchanged_stage
            )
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
            rows = [
                row
                for row in repository_before
                if row["relative_path"].endswith("/" + name)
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
                "readiness",
                "runner",
                "verifier",
            }:
                raise VerificationError(f"terminal repository controls {label} differ")
            for name in (
                "closure_builder",
                "closure_schema",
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
            "advances_to_d0r3_target_compile": False,
            "compatibility_established": False,
            "interpretation": (
                "The claimed attempt failed during terminal evidence assembly "
                "or self-validation and cannot establish compatibility."
            ),
            "reason_codes": ["terminal-assembly-failed"],
            "status": "generic-toolchain-syntax-not-established",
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
            "classification": "compile-only-generic-toolchain-syntax-probe",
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
        "advances_to_d0r3_target_compile": False,
        "authority": AUTHORITY,
        "compatibility_established": False,
        "offline_nonadvancing": not same_host,
        "receipt_sha256": receipt_identity["sha256"],
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": [] if same_host else None,
        "schema": RESULT_SCHEMA,
        "sidecar_sha256": sidecar_identity["sha256"],
        "status": "verified-terminal-probe-failure",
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
    live_sources = {}
    for name, expected in SOURCE_IDENTITIES.items():
        _, identity = _read_identity(
            SOURCE_ROOT / name,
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
        or campaign["classification"] != "compile-only-generic-toolchain-syntax-probe"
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
            "advances_to_d0r3_target_compile",
            "compatibility_established",
            "interpretation",
            "reason_codes",
            "status",
        },
        context="terminal outcome",
    )
    reasons = outcome["reason_codes"]
    if (
        outcome["status"] != "generic-toolchain-syntax-not-established"
        or outcome["compatibility_established"] is not False
        or outcome["advances_to_d0r3_target_compile"] is not False
        or outcome["interpretation"] != NORMAL_OUTCOME_INTERPRETATION
        or not isinstance(reasons, list)
        or len(reasons) != 1
        or not isinstance(reasons[0], str)
        or re.fullmatch(r"[a-z0-9][a-z0-9-]{0,127}", reasons[0]) is None
        or reasons[0] == "compiler-rejected-generic-probe"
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
        "advances_to_d0r3_target_compile": False,
        "authority": AUTHORITY,
        "compatibility_established": False,
        "offline_nonadvancing": not same_host,
        "receipt_sha256": receipt_identity["sha256"],
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": [] if same_host else None,
        "schema": RESULT_SCHEMA,
        "sidecar_sha256": sidecar_identity["sha256"],
        "status": "verified-terminal-probe-failure",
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
        outcome.get("status") == "generic-toolchain-syntax-not-established"
        and outcome.get("reason_codes") == ["terminal-assembly-failed"]
    ):
        return _verify_emergency_failure(
            receipt_path,
            sidecar_path,
            same_host=same_host,
        )
    if isinstance(outcome, dict) and (
        outcome.get("status") == "generic-toolchain-syntax-compatible"
        or (
            outcome.get("status") == "generic-toolchain-syntax-not-established"
            and outcome.get("reason_codes") == ["compiler-rejected-generic-probe"]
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
        "advances_to_d0r3_target_compile",
        "authority",
        "compatibility_established",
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
        and result["advances_to_d0r3_target_compile"] is False
        and result["authority"] == AUTHORITY
        and not any(AUTHORITY.values())
        and result["compatibility_established"] is True
        and result["offline_nonadvancing"] is (not same_host)
        and isinstance(result["receipt_sha256"], str)
        and re.fullmatch(r"[0-9a-f]{64}", result["receipt_sha256"]) is not None
        and result["same_host_checks_performed"] is same_host
        and result["same_host_relevant_processes"] == ([] if same_host else None)
        and result["schema"] == RESULT_SCHEMA
        and isinstance(result["sidecar_sha256"], str)
        and re.fullmatch(r"[0-9a-f]{64}", result["sidecar_sha256"]) is not None
        and result["status"] == COMPATIBLE_VERIFICATION_STATUS
        and result["version"] == RESULT_VERSION
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Verify a retained D0R3 generic compatibility receipt. By default, "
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
                    "/home/ubuntu/wafer-qeq-d0r3-source-v1/"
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
GENERIC_ENVIRONMENT_LITERAL: Final = {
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
GENERIC_ENVIRONMENT_SHA256: Final = hashlib.sha256(
    json.dumps(
        GENERIC_ENVIRONMENT_LITERAL,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
).hexdigest()
ABSENT_ENVIRONMENT_VARIABLES: Final = ("CSL_IMPORT_PATH", "IMPORT_PATH")
ENVIRONMENT_POLICY: Final = {
    "absent_variables": list(ABSENT_ENVIRONMENT_VARIABLES),
    "empty_bind_behavior": {
        "apptainer_version": "1.5.1",
        "parser": "ParseBindPath",
        "standalone_empty_bind_is_skipped": True,
    },
    "literal": dict(GENERIC_ENVIRONMENT_LITERAL),
    "sha256": GENERIC_ENVIRONMENT_SHA256,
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
}
READINESS_SCHEMA: Final = "waferqeq.exp016.d0r2-sdk-readiness.v1"
SDK_READINESS_POLICY: Final = {
    "acquire_before_claim": True,
    "module_path": "tools/exp016_d0r2_sdk_readiness.py",
    "qualified_required": True,
    "same_lock_through_postflight": True,
    "scan_count": 2,
    "schema": READINESS_SCHEMA,
}
D0R2_PREDECESSOR: Final = {
    "attempt_consumed": True,
    "claim_sha256": "3b69a4ffb79eb7c58e0635cafb8f79066cdd8684faf3c851d8a7793b8ceee779",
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
    "receipt_sidecar_sha256": "b22a84694fd828193070fa5be3b288fe96d00b86eadc839481296de8859f7857",
    "sealed_run_archive_sha256": "ab11dcb6badc89c627228005a15e47ad63b1d5050c418c17fbaa53b88d2d8658",
    "terminal_receipt_sha256": "25a8b0060e98a8d9a23772b5288940496276a269f1587727a33f2b94226b4e90",
    "tree": "f6463acc3ac120a285df1cfda637a9111d6afa1f",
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
