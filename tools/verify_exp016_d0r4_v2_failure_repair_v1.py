"""Failure-only repair verifier for the consumed D0R4 v2 attempt.

This verifier is deliberately narrower than the frozen D0R4 v2 verifier.  It
accepts exactly one byte-identical receipt whose otherwise-valid terminal
record was rejected because output inventory stopped at the first
group-writable compiler product.  It reproduces that exact frozen-verifier
rejection before applying the receipt-pinned repair predicate.

No path through this module launches cslc, a simulator, a runtime, or a WSE
workload.  Every returned authority bit is false.  The repair can only support
a quarantined, nonadvancing failure closure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Final

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
VERIFIER_PATH: Final = Path(__file__).resolve()
FROZEN_VERIFIER_RELATIVE_PATH: Final = Path(
    "tools/verify_exp016_d0r4_target_compile_receipt_v2.py"
)
SEALER_RELATIVE_PATH: Final = Path(
    "tools/seal_exp016_d0r4_v2_failure_recovery_v1.py"
)
CLOSURE_BUILDER_RELATIVE_PATH: Final = Path(
    "tools/build_exp016_d0r4_v2_failure_closure_repair_v1.py"
)
VERIFICATION_SCHEMA_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/exp016-d0r4-v2-failure-verification-repair-schema-v1.json"
)
SEAL_MANIFEST_SCHEMA_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/exp016-d0r4-v2-failure-recovery-seal-manifest-schema-v1.json"
)
CLOSURE_SCHEMA_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/exp016-d0r4-v2-failure-closure-repair-schema-v1.json"
)
CONTROL_RELATIVE_PATHS: Final = (
    FROZEN_VERIFIER_RELATIVE_PATH,
    Path("tools/verify_exp016_d0r4_v2_failure_repair_v1.py"),
    SEALER_RELATIVE_PATH,
    CLOSURE_BUILDER_RELATIVE_PATH,
    VERIFICATION_SCHEMA_RELATIVE_PATH,
    SEAL_MANIFEST_SCHEMA_RELATIVE_PATH,
    CLOSURE_SCHEMA_RELATIVE_PATH,
)
REPAIR_ADDED_PATHS: Final = (
    "docs/compiler/EXP016_D0R4_V2_FAILURE_CLOSURE_REPAIR_V1.md",
    "provenance/d0r4/exp016-d0r4-v2-failure-closure-repair-schema-v1.json",
    "provenance/d0r4/exp016-d0r4-v2-failure-recovery-seal-manifest-schema-v1.json",
    "provenance/d0r4/exp016-d0r4-v2-failure-verification-repair-schema-v1.json",
    "provenance/d0r4/failure-repair-v1/evidence-inputs/attempt.claim",
    (
        "provenance/d0r4/failure-repair-v1/evidence-inputs/"
        "campaign-raw-inventory-v1.json"
    ),
    (
        "provenance/d0r4/failure-repair-v1/evidence-inputs/"
        "exp016-d0r4-target-compile-receipt.json"
    ),
    (
        "provenance/d0r4/failure-repair-v1/evidence-inputs/"
        "exp016-d0r4-target-compile-receipt.sha256"
    ),
    (
        "provenance/d0r4/failure-repair-v1/evidence-inputs/"
        "frozen-verifier-replay.exit-status"
    ),
    (
        "provenance/d0r4/failure-repair-v1/evidence-inputs/"
        "frozen-verifier-replay.stderr"
    ),
    (
        "provenance/d0r4/failure-repair-v1/evidence-inputs/"
        "frozen-verifier-replay.stdout"
    ),
    "tests/test_experiment016_d0r4_v2_failure_closure_repair_v1.py",
    "tests/test_experiment016_d0r4_v2_failure_recovery_sealer_v1.py",
    "tests/test_experiment016_d0r4_v2_failure_repair_verifier_v1.py",
    "tools/build_exp016_d0r4_v2_failure_closure_repair_v1.py",
    "tools/seal_exp016_d0r4_v2_failure_recovery_v1.py",
    "tools/verify_exp016_d0r4_v2_failure_repair_v1.py",
)

ORIGINAL_SOURCE_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-d0r4-target-source-v2"
)
EXPECTED_REPAIR_REPOSITORY_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-d0r4-failure-closure-repair-v1"
)
CAMPAIGN_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001"
)
RECEIPT_NAME: Final = "exp016-d0r4-target-compile-receipt.json"
SIDECAR_NAME: Final = "exp016-d0r4-target-compile-receipt.sha256"
CLAIM_NAME: Final = "attempt.claim"
CLAIM_BYTES: Final = (
    b"waferqeq-exp016-d0r4-target-compile-v2-attempt run-001\n"
)

EXPECTED_RECEIPT_SHA256: Final = (
    "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3"
)
EXPECTED_RECEIPT_SIZE: Final = 533_996
EXPECTED_SIDECAR_SHA256: Final = (
    "73a96b21f865e5e9393434743ebd17d6b77dd31b140ef1c23fa95017b0b38af3"
)
EXPECTED_SIDECAR_SIZE: Final = 106
EXPECTED_CLAIM_SHA256: Final = (
    "a7f21de0bbcb0f6f1f17f978c8aee633f1d73e643499c80f80cabc29e1495f8b"
)
FROZEN_VERIFIER_SHA256: Final = (
    "34abcdb535e74f2bebafe08d164197c61f7f1aed67e8f03022f7b8c7242e6924"
)
FROZEN_BUILDER_SHA256: Final = (
    "84be027d686fae13cfcaa8ede8586c74602ef0c3d26e469f838ce27a01affcb8"
)
QUARANTINE_INVENTORY_SHA256: Final = (
    "669dc0b39484106caf3e452b7509ed1565e6453c09c12ef15c071dac08cbd4dd"
)
RAW_QUARANTINE_ARCHIVE_SHA256: Final = (
    "f8a11b521addee2fb423b15a4e98de803bf14cb4515e51c243034d4269599350"
)
RAW_QUARANTINE_ARCHIVE_SIZE: Final = 952_320
FROZEN_REPLAY_STDOUT_SHA256: Final = hashlib.sha256(b"").hexdigest()
FROZEN_REPLAY_STDOUT_SIZE: Final = 0
FROZEN_REPLAY_STDERR_SHA256: Final = (
    "a93e7bb464ea6d3e2f4704c5f103110eaff0b85ea7c11894b78c9494b89279c3"
)
FROZEN_REPLAY_STDERR_SIZE: Final = 1_230
FROZEN_REPLAY_EXIT_SHA256: Final = (
    "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b"
)
FROZEN_REPLAY_EXIT_BYTES: Final = b"1"

ORIGINAL_SOURCE_COMMIT: Final = "6505b9e32a3d93d36a2d0bf220ff047d4af10a34"
ORIGINAL_SOURCE_TREE: Final = "d5fb587196f57ddd5c1d1d6b9f9cb8b9b92f8124"
ORIGINAL_SOURCE_TAG: Final = "private-d0r4-exp016-target-source-v2"
ORIGINAL_SOURCE_TAG_OBJECT: Final = "f38d09275ea9faabf38bad6df7d98d1f23a13b2c"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
REPAIR_TAG: Final = "private-d0r4-exp016-failure-closure-repair-v1"
REPAIR_TAG_NARRATIVE: Final = (
    "WaferQEq Experiment016 D0R4 v2 failure-closure repair v1."
)
TAGGER_IDENTITY: Final = "Eyüp Başaran <ebasaran21@ku.edu.tr>"

RESULT_SCHEMA: Final = (
    "waferqeq.experiment016.d0r4-v2-failure-verification-repair.v1"
)
RESULT_VERSION: Final = 1
RESULT_STATUS: Final = "verified-d0r4-v2-output-permission-failure-only"
FROZEN_REJECTION_MESSAGE: Final = (
    "terminal reason does not match recorded stage"
)
FAILURE_CODE: Final = "file-writable-by-others"
FAILURE_STEP: Final = "identity"
FAILING_RELATIVE_PATH: Final = "source/out/out.json"
FAILING_PATH: Final = (CAMPAIGN_ROOT / FAILING_RELATIVE_PATH).as_posix()
FAILURE_MESSAGE: Final = f"unsafe permissions: {FAILING_PATH}"
EXPECTED_VERSION_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"

AUTHORITY: Final = {
    "advances_to_f0": False,
    "chemistry_claim": False,
    "compiler_observation_authenticated": False,
    "eligible_for_f0_closure": False,
    "execution": False,
    "output_custody_authenticated": False,
    "performance_claim": False,
    "runtime_launch": False,
    "simulator_launch": False,
    "target_compile_established": False,
    "trusted_compile": False,
    "wse_launch": False,
}

HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")
MAX_RECEIPT_BYTES: Final = 64 * 1024 * 1024
MAX_CONTROL_BYTES: Final = 4 * 1024 * 1024


class RepairVerificationError(RuntimeError):
    """Raised when the exact failure-only repair predicate is not satisfied."""


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=True,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_json(payload: bytes, *, context: str) -> object:
    def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in items:
            if key in result:
                raise RepairVerificationError(f"{context} has duplicate key {key!r}")
            result[key] = value
        return result

    try:
        value = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=pairs,
            parse_constant=lambda token: (_ for _ in ()).throw(
                ValueError(f"non-finite JSON token {token}")
            ),
        )
    except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
        raise RepairVerificationError(f"{context} is not strict JSON") from error
    return value


def _fingerprint(value: os.stat_result) -> tuple[int, ...]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_uid,
        value.st_gid,
        value.st_nlink,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _read_stable_file(
    path: Path,
    *,
    maximum: int,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
    expected_mode: str | None = None,
) -> tuple[bytes, dict[str, object]]:
    """Read a regular file through a stable no-follow descriptor."""

    if maximum < 0:
        raise ValueError("maximum must be nonnegative")
    try:
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode):
            raise RepairVerificationError(f"unsafe file type: {path}")
        if before.st_nlink != 1:
            raise RepairVerificationError(f"unsafe link count: {path}")
        flags = os.O_RDONLY
        flags |= getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags)
        try:
            opened = os.fstat(descriptor)
            if _fingerprint(before) != _fingerprint(opened):
                raise RepairVerificationError(f"file raced before open: {path}")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > maximum:
                    raise RepairVerificationError(f"file exceeds bound: {path}")
            opened_after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        after = path.lstat()
    except OSError as error:
        raise RepairVerificationError(f"cannot read stable file: {path}") from error
    if not (
        _fingerprint(before)
        == _fingerprint(opened)
        == _fingerprint(opened_after)
        == _fingerprint(after)
    ):
        raise RepairVerificationError(f"file changed during read: {path}")
    payload = b"".join(chunks)
    digest = _sha(payload)
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if expected_sha256 is not None and digest != expected_sha256:
        raise RepairVerificationError(f"file digest differs: {path}")
    if expected_size is not None and len(payload) != expected_size:
        raise RepairVerificationError(f"file size differs: {path}")
    if os.name == "posix" and expected_mode is not None and mode != expected_mode:
        raise RepairVerificationError(f"file mode differs: {path}")
    return payload, {
        "mode_octal": mode,
        "path": path.as_posix(),
        "resolved_path": path.resolve(strict=True).as_posix(),
        "sha256": digest,
        "size_bytes": len(payload),
    }


def _load_frozen_verifier(path: Path) -> tuple[ModuleType, dict[str, object]]:
    payload, identity = _read_stable_file(
        path,
        maximum=MAX_CONTROL_BYTES,
        expected_sha256=FROZEN_VERIFIER_SHA256,
        expected_mode="0644",
    )
    name = f"_waferqeq_d0r4_v2_frozen_verifier_{identity['sha256']}"
    module = ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(payload, str(path), "exec", dont_inherit=True)
        exec(code, module.__dict__)  # noqa: S102 - digest/mode-pinned stable-read source bytes
    except Exception as error:
        raise RepairVerificationError("frozen verifier import failed") from error
    return module, identity


def _require_keys(value: object, expected: set[str], *, context: str) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != expected:
        raise RepairVerificationError(f"{context} keys differ")
    return value


def _stream_bytes(value: object, *, context: str) -> bytes:
    record = _require_keys(
        value,
        {"captured_base64", "captured_bytes", "sha256", "total_bytes", "truncated"},
        context=context,
    )
    import base64
    import binascii

    try:
        payload = base64.b64decode(record["captured_base64"], validate=True)
    except (TypeError, ValueError, binascii.Error) as error:
        raise RepairVerificationError(f"{context} base64 differs") from error
    if (
        record["captured_bytes"] != len(payload)
        or record["total_bytes"] != len(payload)
        or record["sha256"] != _sha(payload)
        or record["truncated"] is not False
    ):
        raise RepairVerificationError(f"{context} identity differs")
    return payload


def _clean_process(
    value: object,
    *,
    expected_exit: int,
    context: str,
) -> dict[str, object]:
    record = _require_keys(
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
        record["capture_complete"] is not True
        or record["exit_status"] != expected_exit
        or type(record["duration_ns"]) is not int
        or record["duration_ns"] < 0
        or record["group_termination_attempted"] is not False
        or record["group_termination_result"] != "not-needed"
        or record["output_limit_exceeded"] is not False
        or record["shell"] is not False
        or record["timed_out"] is not False
    ):
        raise RepairVerificationError(f"{context} is not a clean process record")
    _stream_bytes(record["stdout"], context=f"{context} stdout")
    _stream_bytes(record["stderr"], context=f"{context} stderr")
    return record


def validate_exact_failure_predicate(receipt: object) -> dict[str, object]:
    """Validate the semantic predicate after the full receipt-byte pin."""

    root = _require_keys(
        receipt,
        {
            "authority",
            "campaign",
            "claim",
            "controls",
            "diagnostics",
            "environment",
            "errors",
            "exclusivity",
            "execution",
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
    if root["schema"] != "waferqeq.exp016.d0r4-target-compile-receipt.v2" or root[
        "version"
    ] != 2:
        raise RepairVerificationError("receipt schema differs")
    campaign = _require_keys(
        root["campaign"],
        {"campaign_root", "classification", "run_name"},
        context="campaign",
    )
    if campaign != {
        "campaign_root": CAMPAIGN_ROOT.as_posix(),
        "classification": "compile-only-waferqeq-target-compile",
        "run_name": "run-001",
    }:
        raise RepairVerificationError("campaign binding differs")
    claim = _require_keys(
        root["claim"],
        {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"},
        context="claim",
    )
    claim_path = (CAMPAIGN_ROOT / CLAIM_NAME).as_posix()
    if claim != {
        "mode_octal": "0600",
        "path": claim_path,
        "resolved_path": claim_path,
        "sha256": EXPECTED_CLAIM_SHA256,
        "size_bytes": len(CLAIM_BYTES),
    }:
        raise RepairVerificationError("claim binding differs")
    if root["output"] is not None:
        raise RepairVerificationError("receipt output must remain absent")

    outcome = _require_keys(
        root["outcome"],
        {
            "advances_to_f0",
            "compiler_observation_recorded",
            "eligible_for_f0_closure",
            "interpretation",
            "output_custody_recorded",
            "reason_codes",
            "status",
            "target_compile_established",
        },
        context="outcome",
    )
    if (
        outcome["status"] != "invocation-failed-retained"
        or outcome["reason_codes"] != [FAILURE_CODE]
        or outcome["compiler_observation_recorded"] is not False
        or outcome["output_custody_recorded"] is not False
        or outcome["eligible_for_f0_closure"] is not False
        or outcome["target_compile_established"] is not False
        or outcome["advances_to_f0"] is not False
    ):
        raise RepairVerificationError("failure outcome differs")
    if root["errors"] != [
        {"code": FAILURE_CODE, "message": FAILURE_MESSAGE, "step": FAILURE_STEP}
    ]:
        raise RepairVerificationError("exact failure error differs")

    execution = _require_keys(
        root["execution"],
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
    if (
        execution["version_probe_invocations"] != 1
        or execution["compiler_invocations"] != 1
        or execution["runtime_launches"] != 0
        or execution["simulator_launches"] != 0
        or execution["wse_launches"] != 0
    ):
        raise RepairVerificationError("execution counts differ")
    version = _clean_process(
        execution["version_probe"], expected_exit=0, context="version probe"
    )
    compile_record = _clean_process(
        execution["compile"], expected_exit=0, context="compiler"
    )
    if _stream_bytes(version["stdout"], context="version stdout") != EXPECTED_VERSION_STDOUT:
        raise RepairVerificationError("version stdout differs")
    if _stream_bytes(version["stderr"], context="version stderr") != b"":
        raise RepairVerificationError("version stderr differs")

    source = _require_keys(
        root["source"],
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
    controls = _require_keys(
        root["controls"], {"after", "before", "unchanged"}, context="controls"
    )
    repositories = _require_keys(
        root["repository_controls"],
        {"after", "before", "unchanged"},
        context="repository controls",
    )
    environment = _require_keys(
        root["environment"],
        {"absent_variables", "literal", "sha256", "tmpdir"},
        context="environment",
    )
    tmpdir = _require_keys(
        environment["tmpdir"],
        {"after", "before", "structural_identity_stable"},
        context="tmpdir",
    )
    launcher = _require_keys(
        root["launcher_custody"],
        {
            "after",
            "before",
            "custody_requirements_satisfied",
            "policy",
            "unchanged",
        },
        context="launcher custody",
    )
    prepared = (
        root["plan"].get("identity") is not None
        and root["git"] is not None
        and source["repository_before"] is not None
        and source["working_copy_before"] is not None
        and controls["before"] is not None
        and repositories["before"] is not None
        and environment["literal"] is not None
        and tmpdir["before"] is not None
        and launcher["before"] is not None
    )
    absent_post = (
        source["repository_after"] is None
        and source["working_copy_after"] is None
        and controls["after"] is None
        and repositories["after"] is None
        and tmpdir["after"] is None
        and launcher["after"] is None
    )
    if not prepared or not absent_post:
        raise RepairVerificationError("pre/post failure stage differs")

    diagnostics = _require_keys(
        root["diagnostics"],
        {"last_completed_stage", "unexpected_exception_type"},
        context="diagnostics",
    )
    if diagnostics != {
        "last_completed_stage": "lock-release-complete",
        "unexpected_exception_type": None,
    }:
        raise RepairVerificationError("cleanup diagnostics differ")
    exclusivity = root["exclusivity"]
    if not isinstance(exclusivity, dict):
        raise RepairVerificationError("exclusivity record differs")
    lock = exclusivity.get("lock")
    monitor = exclusivity.get("monitor")
    if (
        not isinstance(lock, dict)
        or lock.get("release_attempted") is not True
        or lock.get("release_completed") is not True
        or lock.get("release_error_type") is not None
        or lock.get("release_result") != "released"
        or not isinstance(monitor, dict)
        or monitor.get("complete") is not True
        or monitor.get("anomalies") != []
        or not isinstance(exclusivity.get("census_post"), list)
        or exclusivity.get("unexpected_post") != []
    ):
        raise RepairVerificationError("cleanup or exclusivity evidence differs")

    git = root["git"]
    if (
        not isinstance(git, dict)
        or git.get("commit") != ORIGINAL_SOURCE_COMMIT
        or git.get("tree") != ORIGINAL_SOURCE_TREE
        or git.get("tag") != ORIGINAL_SOURCE_TAG
        or git.get("tag_object") != ORIGINAL_SOURCE_TAG_OBJECT
        or git.get("origin") != EXPECTED_ORIGIN
        or git.get("detached_head") is not True
        or git.get("worktree_clean") is not True
        or git.get("exact_head_tags") != [ORIGINAL_SOURCE_TAG]
        or git.get("message_fields", {}).get("verifier-sha256")
        != FROZEN_VERIFIER_SHA256
        or git.get("message_fields", {}).get("closure-builder-sha256")
        != FROZEN_BUILDER_SHA256
    ):
        raise RepairVerificationError("original source custody differs")
    result = {
        "compile_exit_status": compile_record["exit_status"],
        "compiler_invocations": 1,
        "failing_path": FAILING_PATH,
        "reason": FAILURE_CODE,
        "step": FAILURE_STEP,
        "version_probe_invocations": 1,
    }
    return result


def _frozen_rejection(
    frozen: ModuleType,
    receipt_path: Path,
    sidecar_path: Path,
) -> dict[str, object]:
    try:
        frozen.verify_receipt_artifacts(
            receipt_path,
            sidecar_path,
            same_host=False,
        )
    except frozen.VerificationError as error:
        if type(error) is not frozen.VerificationError or str(error) != FROZEN_REJECTION_MESSAGE:
            raise RepairVerificationError("frozen verifier rejection differs") from error
        return {
            "exception_message": FROZEN_REJECTION_MESSAGE,
            "exception_type": "VerificationError",
            "frozen_verifier_sha256": FROZEN_VERIFIER_SHA256,
            "reproduced": True,
        }
    except Exception as error:
        raise RepairVerificationError("frozen verifier failed unexpectedly") from error
    raise RepairVerificationError("frozen verifier unexpectedly accepted receipt")


def _control_identities() -> list[dict[str, object]]:
    rows = []
    for relative in CONTROL_RELATIVE_PATHS:
        path = REPOSITORY_ROOT / relative
        _, identity = _read_stable_file(
            path,
            maximum=MAX_CONTROL_BYTES,
            expected_mode="0644",
        )
        rows.append(
            {
                "path": relative.as_posix(),
                "sha256": identity["sha256"],
                "size_bytes": identity["size_bytes"],
            }
        )
    return rows


def validate_verification_result(
    value: object,
    *,
    same_host: bool,
) -> dict[str, object]:
    """Validate a retained repair-verification record without live probes."""

    if not isinstance(same_host, bool):
        raise TypeError("same_host must be bool")
    record = _require_keys(
        value,
        {
            "authority",
            "claim_sha256",
            "failure_predicate",
            "frozen_verifier_rejection",
            "mode",
            "nonadvancing",
            "original_source",
            "receipt_sha256",
            "repair_tool_custody",
            "same_host_checks_performed",
            "same_host_relevant_processes",
            "schema",
            "sidecar_sha256",
            "status",
            "version",
        },
        context="repair verification",
    )
    expected_predicate = {
        "compile_exit_status": 0,
        "compiler_invocations": 1,
        "failing_path": FAILING_PATH,
        "reason": FAILURE_CODE,
        "step": FAILURE_STEP,
        "version_probe_invocations": 1,
    }
    expected_rejection = {
        "exception_message": FROZEN_REJECTION_MESSAGE,
        "exception_type": "VerificationError",
        "frozen_verifier_sha256": FROZEN_VERIFIER_SHA256,
        "reproduced": True,
    }
    expected_source = {
        "commit": ORIGINAL_SOURCE_COMMIT,
        "tag": ORIGINAL_SOURCE_TAG,
        "tag_object": ORIGINAL_SOURCE_TAG_OBJECT,
        "tree": ORIGINAL_SOURCE_TREE,
    }
    if (
        record["schema"] != RESULT_SCHEMA
        or record["version"] != RESULT_VERSION
        or record["status"] != RESULT_STATUS
        or record["authority"] != AUTHORITY
        or record["nonadvancing"] is not True
        or record["claim_sha256"] != EXPECTED_CLAIM_SHA256
        or record["receipt_sha256"] != EXPECTED_RECEIPT_SHA256
        or record["sidecar_sha256"] != EXPECTED_SIDECAR_SHA256
        or record["failure_predicate"] != expected_predicate
        or record["frozen_verifier_rejection"] != expected_rejection
        or record["original_source"] != expected_source
        or record["mode"] != ("same-host" if same_host else "offline")
        or record["same_host_checks_performed"] is not same_host
        or record["same_host_relevant_processes"] != ([] if same_host else None)
    ):
        raise RepairVerificationError("repair verification semantics differ")
    custody = _require_keys(
        record["repair_tool_custody"],
        {"controls", "repository"},
        context="repair tool custody",
    )
    controls = custody["controls"]
    if not isinstance(controls, list) or len(controls) != len(CONTROL_RELATIVE_PATHS):
        raise RepairVerificationError("repair control count differs")
    expected_paths = [path.as_posix() for path in CONTROL_RELATIVE_PATHS]
    observed_paths: list[str] = []
    for row in controls:
        identity = _require_keys(
            row,
            {"path", "sha256", "size_bytes"},
            context="repair control identity",
        )
        if (
            not isinstance(identity["path"], str)
            or not isinstance(identity["sha256"], str)
            or HEX64.fullmatch(identity["sha256"]) is None
            or type(identity["size_bytes"]) is not int
            or identity["size_bytes"] < 0
            or identity["size_bytes"] > MAX_CONTROL_BYTES
        ):
            raise RepairVerificationError("repair control identity differs")
        observed_paths.append(identity["path"])
    if observed_paths != expected_paths or len(set(observed_paths)) != len(observed_paths):
        raise RepairVerificationError("repair control paths differ")
    repository = custody["repository"]
    if not same_host:
        if repository is not None:
            raise RepairVerificationError("offline repair repository must be absent")
    else:
        repository = _require_keys(
            repository,
            {
                "commit",
                "detached_head",
                "origin",
                "parent",
                "tag",
                "tag_object",
                "tree",
                "worktree_clean",
            },
            context="repair repository custody",
        )
        if (
            not isinstance(repository["commit"], str)
            or HEX40.fullmatch(repository["commit"]) is None
            or not isinstance(repository["tree"], str)
            or HEX40.fullmatch(repository["tree"]) is None
            or not isinstance(repository["tag_object"], str)
            or HEX40.fullmatch(repository["tag_object"]) is None
            or repository["detached_head"] is not True
            or repository["worktree_clean"] is not True
            or repository["origin"] != EXPECTED_ORIGIN
            or repository["parent"] != ORIGINAL_SOURCE_COMMIT
            or repository["tag"] != REPAIR_TAG
        ):
            raise RepairVerificationError("repair repository custody differs")
    return record


def _git_text(root: Path, *arguments: str) -> str:
    environment = {
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": "/nonexistent",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "TZ": "UTC",
    }
    try:
        result = subprocess.run(
            ("/usr/bin/git", "-c", "core.hooksPath=/dev/null", *arguments),
            cwd=root,
            env=environment,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=False,
            shell=False,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RepairVerificationError("read-only repair Git probe failed") from error
    if result.returncode != 0 or result.stderr or b"\r" in result.stdout:
        raise RepairVerificationError("read-only repair Git probe rejected")
    try:
        return result.stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise RepairVerificationError("repair Git output is not UTF-8") from error


def _expected_tag_fields(controls: list[dict[str, object]]) -> dict[str, str]:
    digests = {str(row["path"]): str(row["sha256"]) for row in controls}
    result = {
        "original-source-commit": ORIGINAL_SOURCE_COMMIT,
        "original-source-tree": ORIGINAL_SOURCE_TREE,
        "original-source-tag-object": ORIGINAL_SOURCE_TAG_OBJECT,
        "original-receipt-sha256": EXPECTED_RECEIPT_SHA256,
        "original-sidecar-sha256": EXPECTED_SIDECAR_SHA256,
        "original-claim-sha256": EXPECTED_CLAIM_SHA256,
        "quarantine-inventory-sha256": QUARANTINE_INVENTORY_SHA256,
        "raw-quarantine-archive-sha256": RAW_QUARANTINE_ARCHIVE_SHA256,
        "frozen-verifier-sha256": FROZEN_VERIFIER_SHA256,
        "repair-verifier-sha256": digests[
            "tools/verify_exp016_d0r4_v2_failure_repair_v1.py"
        ],
        "recovery-sealer-sha256": digests[SEALER_RELATIVE_PATH.as_posix()],
        "failure-closure-builder-sha256": digests[
            CLOSURE_BUILDER_RELATIVE_PATH.as_posix()
        ],
        "failure-verification-schema-sha256": digests[
            VERIFICATION_SCHEMA_RELATIVE_PATH.as_posix()
        ],
        "recovery-seal-manifest-schema-sha256": digests[
            SEAL_MANIFEST_SCHEMA_RELATIVE_PATH.as_posix()
        ],
        "failure-closure-schema-sha256": digests[
            CLOSURE_SCHEMA_RELATIVE_PATH.as_posix()
        ],
    }
    return result


def _repair_repository_custody(
    controls: list[dict[str, object]],
) -> dict[str, object]:
    if os.name != "posix":
        raise RepairVerificationError("same-host repair custody requires Linux")
    if REPOSITORY_ROOT.resolve(strict=True) != EXPECTED_REPAIR_REPOSITORY_ROOT:
        raise RepairVerificationError("repair repository root differs")
    head = _git_text(REPOSITORY_ROOT, "rev-parse", "--verify", "HEAD").strip()
    tree = _git_text(REPOSITORY_ROOT, "rev-parse", "HEAD^{tree}").strip()
    parents = _git_text(REPOSITORY_ROOT, "rev-list", "--parents", "-n", "1", "HEAD").split()
    tag_object = _git_text(
        REPOSITORY_ROOT, "rev-parse", f"refs/tags/{REPAIR_TAG}"
    ).strip()
    expected_diff = "".join(f"A\t{path}\n" for path in REPAIR_ADDED_PATHS)
    observed_diff = _git_text(
        REPOSITORY_ROOT,
        "diff-tree",
        "--no-commit-id",
        "--name-status",
        "--no-renames",
        "-r",
        "HEAD^",
        "HEAD",
    )
    if (
        HEX40.fullmatch(head) is None
        or HEX40.fullmatch(tree) is None
        or HEX40.fullmatch(tag_object) is None
        or parents != [head, ORIGINAL_SOURCE_COMMIT]
        or _git_text(REPOSITORY_ROOT, "rev-parse", "--abbrev-ref", "HEAD") != "HEAD\n"
        or _git_text(REPOSITORY_ROOT, "status", "--porcelain=v1", "--untracked-files=all") != ""
        or _git_text(REPOSITORY_ROOT, "remote", "get-url", "origin").strip() != EXPECTED_ORIGIN
        or _git_text(REPOSITORY_ROOT, "tag", "--points-at", "HEAD").splitlines() != [REPAIR_TAG]
        or _git_text(REPOSITORY_ROOT, "cat-file", "-t", f"refs/tags/{REPAIR_TAG}") != "tag\n"
        or _git_text(REPOSITORY_ROOT, "rev-parse", f"{REPAIR_TAG}^{{commit}}").strip() != head
        or observed_diff != expected_diff
        or _git_text(
            REPOSITORY_ROOT,
            "diff",
            "--name-only",
            ORIGINAL_SOURCE_COMMIT,
            "HEAD",
            "--",
            "experiments/016_generic_csl_backend/d0r4_target_v2",
        )
        != ""
    ):
        raise RepairVerificationError("repair Git custody differs")
    raw = _git_text(REPOSITORY_ROOT, "cat-file", "tag", tag_object)
    header, separator, message = raw.partition("\n\n")
    headers = header.splitlines()
    expected_fields = _expected_tag_fields(controls)
    expected_message = REPAIR_TAG_NARRATIVE + "\n\n" + "".join(
        f"{key}: {expected_fields[key]}\n" for key in expected_fields
    )
    if (
        separator != "\n\n"
        or len(headers) != 4
        or headers[0] != f"object {head}"
        or headers[1] != "type commit"
        or headers[2] != f"tag {REPAIR_TAG}"
        or re.fullmatch(
            rf"tagger {re.escape(TAGGER_IDENTITY)} [1-9][0-9]* [+-][0-9]{{4}}",
            headers[3],
        )
        is None
        or message != expected_message
    ):
        raise RepairVerificationError("repair annotated tag differs")
    result = {
        "commit": head,
        "detached_head": True,
        "origin": EXPECTED_ORIGIN,
        "parent": ORIGINAL_SOURCE_COMMIT,
        "tag": REPAIR_TAG,
        "tag_object": tag_object,
        "tree": tree,
        "worktree_clean": True,
    }
    return result


def verify_failure_artifacts(
    receipt_path: Path,
    sidecar_path: Path,
    claim_path: Path,
    *,
    same_host: bool,
) -> dict[str, object]:
    """Verify the byte-pinned D0R4 v2 permission failure."""

    if not isinstance(same_host, bool):
        raise TypeError("same_host must be bool")
    receipt_raw, receipt_identity = _read_stable_file(
        receipt_path,
        maximum=MAX_RECEIPT_BYTES,
        expected_sha256=EXPECTED_RECEIPT_SHA256,
        expected_size=EXPECTED_RECEIPT_SIZE,
        expected_mode="0600",
    )
    sidecar_raw, sidecar_identity = _read_stable_file(
        sidecar_path,
        maximum=4096,
        expected_sha256=EXPECTED_SIDECAR_SHA256,
        expected_size=EXPECTED_SIDECAR_SIZE,
        expected_mode="0600",
    )
    if sidecar_raw != f"{EXPECTED_RECEIPT_SHA256}  {RECEIPT_NAME}\n".encode("ascii"):
        raise RepairVerificationError("receipt sidecar binding differs")
    claim_raw, claim_identity = _read_stable_file(
        claim_path,
        maximum=4096,
        expected_sha256=EXPECTED_CLAIM_SHA256,
        expected_size=len(CLAIM_BYTES),
        expected_mode="0600",
    )
    if claim_raw != CLAIM_BYTES:
        raise RepairVerificationError("attempt claim differs")

    frozen_path = (
        ORIGINAL_SOURCE_ROOT / FROZEN_VERIFIER_RELATIVE_PATH
        if same_host
        else REPOSITORY_ROOT / FROZEN_VERIFIER_RELATIVE_PATH
    )
    frozen, _frozen_identity = _load_frozen_verifier(frozen_path)
    rejection = _frozen_rejection(frozen, receipt_path, sidecar_path)
    receipt = _strict_json(receipt_raw, context="receipt")
    predicate = validate_exact_failure_predicate(receipt)

    controls = _control_identities()
    repair_repository = None
    relevant_processes = None
    if same_host:
        expected_receipt_path = CAMPAIGN_ROOT / RECEIPT_NAME
        expected_sidecar_path = CAMPAIGN_ROOT / SIDECAR_NAME
        expected_claim_path = CAMPAIGN_ROOT / CLAIM_NAME
        if (
            receipt_path.resolve(strict=True) != expected_receipt_path.resolve(strict=True)
            or sidecar_path.resolve(strict=True) != expected_sidecar_path.resolve(strict=True)
            or claim_path.resolve(strict=True) != expected_claim_path.resolve(strict=True)
        ):
            raise RepairVerificationError("same-host campaign paths differ")
        frozen._same_host_control_checks()
        frozen._same_host_git(receipt["git"])
        relevant_processes = frozen._same_uid_relevant_processes()
        if relevant_processes:
            raise RepairVerificationError("same-host relevant process remains")
        repair_repository = _repair_repository_custody(controls)

    result = {
        "authority": dict(AUTHORITY),
        "claim_sha256": claim_identity["sha256"],
        "failure_predicate": predicate,
        "frozen_verifier_rejection": rejection,
        "mode": "same-host" if same_host else "offline",
        "nonadvancing": True,
        "original_source": {
            "commit": ORIGINAL_SOURCE_COMMIT,
            "tag": ORIGINAL_SOURCE_TAG,
            "tag_object": ORIGINAL_SOURCE_TAG_OBJECT,
            "tree": ORIGINAL_SOURCE_TREE,
        },
        "receipt_sha256": receipt_identity["sha256"],
        "repair_tool_custody": {
            "controls": controls,
            "repository": repair_repository,
        },
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": relevant_processes,
        "schema": RESULT_SCHEMA,
        "sidecar_sha256": sidecar_identity["sha256"],
        "status": RESULT_STATUS,
        "version": RESULT_VERSION,
    }
    validate_verification_result(result, same_host=same_host)
    return result


def _write_once(path: Path, payload: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_CLOEXEC", 0)
    descriptor = os.open(path, flags, 0o600)
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                raise RepairVerificationError("verification output write failed")
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--sidecar", type=Path, required=True)
    parser.add_argument("--claim", type=Path, required=True)
    parser.add_argument("--same-host", action="store_true")
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args(argv)
    try:
        if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
            raise RepairVerificationError("canonical invocation requires python -I -B")
        result = verify_failure_artifacts(
            arguments.receipt,
            arguments.sidecar,
            arguments.claim,
            same_host=arguments.same_host,
        )
        payload = canonical_json_bytes(result) + b"\n"
        if arguments.output is None:
            sys.stdout.buffer.write(payload)
        else:
            _write_once(arguments.output, payload)
    except (OSError, RepairVerificationError) as error:
        parser.exit(1, f"failure repair verification rejected: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
