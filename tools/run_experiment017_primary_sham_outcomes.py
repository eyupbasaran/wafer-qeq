#!/usr/bin/env python3
"""Execute bounded shards from the sealed Experiment 017 sham plan.

This runner is a local, synthetic development harness.  It verifies the
outcome-free preregistration in a fresh isolated Python process, reconstructs
one or a small range of its exact cells, runs the bounded A1/A2 optimizer,
replays the independent development certifier, and performs synthetic-only
structural device lowering.  It does not generate or compile CSL, execute
Fabric Simulator or a runtime, establish device legality, or represent WSE-3
behavior or performance.  Every emitted shard is evidence ineligible.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from dataclasses import fields, is_dataclass
import hashlib
from importlib.metadata import version as distribution_version
import json
import os
from pathlib import Path
import platform
import stat
import subprocess
import sys
import tempfile
import time
from typing import Any, Iterator


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tools import experiment017_synthetic_device_support as synthetic_device  # noqa: E402
from tools import run_experiment017_rectilinear_production_probe as base  # noqa: E402
from waferqeq_compiler.a2_explicit_portfolio import (  # noqa: E402
    A2ExplicitCandidatePortfolio,
    A2ExplicitTreeCandidateSpec,
    A2PortfolioSourceBinding,
    explicit_candidate_portfolio_record,
    explicit_candidate_portfolio_sha256,
)
from waferqeq_compiler.a2_joint_optimizer import (  # noqa: E402
    A2ExplicitPortfolioDevelopmentOptions,
    A2JointOptimizationError,
    a2_joint_result_record,
    a2_joint_result_sha256,
    candidate_neighborhood_record,
    candidate_neighborhood_sha256,
    certify_development_joint_result,
    optimize_development_joint_tree_pack_epoch,
)
from waferqeq_compiler.device_codec import (  # noqa: E402
    device_schedule_record,
    device_schedule_sha256,
)
from waferqeq_compiler.device_ir import (  # noqa: E402
    DEVICE_NONCLAIMS,
    NamedDigest,
)
from waferqeq_compiler.device_lower import (  # noqa: E402
    DeviceLoweringError,
    lower_schedule_structure,
)
from waferqeq_compiler.device_verify import (  # noqa: E402
    DeviceScheduleViolation,
    verify_device_schedule,
)
from waferqeq_compiler.exact_fixed_tree import (  # noqa: E402
    FixedTreeMilpError,
    _solver_versions,
    fixed_tree_sha256,
)
from waferqeq_compiler.ir import (  # noqa: E402
    MulticastTree,
    abstract_profile_sha256,
    schedule_record,
    schedule_sha256,
    workload_sha256,
)
from waferqeq_compiler.lexicographic_fixed_tree import (  # noqa: E402
    FixedTreeExhaustiveOptions,
)


BUNDLE = (
    ROOT
    / "evidence"
    / "experiment017-primary-sham-portfolio-20260727"
)
MANIFEST_PATH = BUNDLE / "primary-sham-portfolio-manifest.json"
VERIFICATION_PATH = BUNDLE / "independent-verification.json"
VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_primary_sham_portfolio_manifest.py"
)
RUNNER_PATH = Path(__file__).resolve()
PROBE_PATH = (
    ROOT / "tools" / "run_experiment017_rectilinear_production_probe.py"
)
SYNTHETIC_DEVICE_PATH = (
    ROOT / "tools" / "experiment017_synthetic_device_support.py"
)
CONTRACT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "rectilinear_strict_pair_family_contract_v1.py"
)
SENTINEL_PLAN_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "primary_sham_outcome_sentinel_plan_v1.json"
)
README_CORRECTION_PATH = (
    ROOT
    / "post_run_corrections"
    / "experiment017_primary_sham_preregistration_readme_v1"
    / "correction.json"
)
CORRECTED_README_PATH = README_CORRECTION_PATH.with_name("README.md")
ANALYSIS_PLAN_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "primary_sham_outcome_analysis_v1.json"
)
ANALYSIS_CUSTODY_PATH = ANALYSIS_PLAN_PATH.with_name(
    "primary_sham_outcome_analysis_custody_v1.json"
)
EXECUTION_POLICY_PATH = ANALYSIS_PLAN_PATH.with_name(
    "primary_sham_outcome_execution_policy_v1.json"
)
MANIFEST_FILE_SHA256 = (
    "e8efd824c232265e7f8db78a16da07615e8c768dba99a2eeaf00d79d3f787d29"
)
MANIFEST_SHA256 = (
    "eab5c6a223ea0009a20137c4bbb2c88a8c129ed2d0181d84994b6cbffb460693"
)
VERIFICATION_FILE_SHA256 = (
    "4ecbe50e116a6047aa98df74b963cd02cef8e545ba53a4f0eab75abcece21fef"
)
VERIFICATION_SHA256 = (
    "eb9009dc6096b0b0108a00c7c5f2a4e752fe9772dec8421081d1de580848aba5"
)
ARTIFACTS_FILE_SHA256 = (
    "781726272b94d12b209513618b0dd61e7a5d4695a8b5dc7cb89d242599188223"
)
PRODUCER_SOURCE_CLOSURE_SHA256 = (
    "ad68925a2f0c658bfd9eb41a99f168ae02bacaf36f5401f103ab7c490e59088a"
)
README_SHA256 = (
    "3129108b25bf8d541f8a4664fe2cdd905b1d18bc0e85e18cb4a38a39904978b6"
)
SENTINEL_PLAN_FILE_SHA256 = (
    "c8aaa400322e85efa12d465ad6898c3489954b01fe011395973685f3d5389bcc"
)
CORRECTED_README_SHA256 = (
    "a77d5fb65e10dfed41d2d8615be5f11c962f9e664c235a4782322d2585cef2cc"
)
ANALYSIS_PLAN_FILE_SHA256 = (
    "2ceff15691bc87220c3ad36b27add15706f2da8db8426ec21fc1d632730ef52b"
)
ANALYSIS_CUSTODY_FILE_SHA256 = (
    "056775d176d84c6f6dc12cb12a54add1c284ac38b33eb58a63abfa63ca221fb2"
)
EXECUTION_POLICY_FILE_SHA256 = (
    "2b07a8dbb92dcb6a1ccd0e488a006dd16ac1866986bf4610daa1b4f822ddaba3"
)

PLAN_SCHEMA = "waferqeq.experiment017-primary-sham-outcome-plan"
SHARD_SCHEMA = "waferqeq.experiment017-primary-sham-outcome-shard"
VERSION = 1
PLAN_CELL_COUNT = 560
INITIAL_CONTEXT_COUNT = 280
MAX_CELLS_PER_INVOCATION = 16
MAX_JSON_BYTES = 64 * 1024 * 1024
MAX_JSON_DEPTH = 96
MAX_JSON_NODES = 2_000_000
MAX_INTEGER_DIGITS = 32
STAGE_ORDER = (
    "registered-input-reconstruction",
    "initial-fixed-tree-reconstruction",
    "joint-optimizer",
    "independent-development-certifier",
    "synthetic-structural-device-lowering",
    "synthetic-structural-device-verification",
)
STAGE_STATUS_VALUES = ("passed", "failed", "not-attempted")
DETERMINISTIC_SOLVER_OPTIONS = {
    "parallel": "off",
    "random_seed": 0,
    "threads": 1,
}
REQUIRED_PROCESS_ENVIRONMENT = {
    "BLIS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "PYTHONHASHSEED": "0",
    "VECLIB_MAXIMUM_THREADS": "1",
}
EXPECTED_HIGHS_VERSION = "1.12.0"
CAMPAIGN_FATAL_RUNTIME_EXCEPTIONS = (OSError, MemoryError, SystemError)
DETERMINISTIC_STAGE_EXCEPTIONS = (
    A2JointOptimizationError,
    DeviceLoweringError,
    DeviceScheduleViolation,
    FixedTreeMilpError,
)
CLAIM_BOUNDARY = {
    "chemistry_relevance_verified": False,
    "compiler_execution_verified": False,
    "csl_generated_or_compiled": False,
    "device_ir_lowering_is_synthetic_structural_only": True,
    "device_legality_verified": False,
    "evidence_eligible": False,
    "fabric_simulator_execution_verified": False,
    "physical_wse3_execution_verified": False,
    "runtime_execution_verified": False,
    "self_hash_establishes_cryptographic_authenticity": False,
    "wse3_behavior_or_performance_claimed": False,
}


class PrimaryShamOutcomeError(ValueError):
    """Raised when a plan input or immutable shard fails closed."""


def canonical_json_bytes(value: object) -> bytes:
    """Encode exact ASCII JSON used by plans, records, and self-digests."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise PrimaryShamOutcomeError(
            "value is not canonical ASCII JSON compatible"
        ) from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PrimaryShamOutcomeError(
                f"duplicate JSON object key: {key!r}"
            )
        result[key] = value
    return result


def _bounded_integer(token: str) -> int:
    if len(token.lstrip("-")) > MAX_INTEGER_DIGITS:
        raise PrimaryShamOutcomeError("JSON integer is too large")
    return int(token)


def _reject_float(token: str) -> None:
    raise PrimaryShamOutcomeError(
        f"JSON floating-point value is forbidden: {token}"
    )


def _reject_constant(token: str) -> None:
    raise PrimaryShamOutcomeError(
        f"non-finite JSON constant is forbidden: {token}"
    )


def _assert_json_budget(value: object) -> None:
    stack = [(value, 0)]
    visited = 0
    while stack:
        current, depth = stack.pop()
        visited += 1
        if visited > MAX_JSON_NODES:
            raise PrimaryShamOutcomeError("JSON exceeds the node budget")
        if depth > MAX_JSON_DEPTH:
            raise PrimaryShamOutcomeError("JSON exceeds the depth budget")
        if type(current) is dict:
            stack.extend((item, depth + 1) for item in current.values())
        elif type(current) is list:
            stack.extend((item, depth + 1) for item in current)


def _parse_canonical(raw: bytes, *, trailing_lf: bool) -> dict[str, Any]:
    if type(raw) is not bytes:
        raise TypeError("canonical input must be exact bytes")
    if not raw or len(raw) > MAX_JSON_BYTES:
        raise PrimaryShamOutcomeError("canonical input byte length is invalid")
    if trailing_lf:
        if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
            raise PrimaryShamOutcomeError(
                "canonical input must end in exactly one LF"
            )
        body = raw[:-1]
    else:
        if raw.endswith(b"\n"):
            raise PrimaryShamOutcomeError("canonical input has an extra LF")
        body = raw
    try:
        text = body.decode("ascii")
    except UnicodeDecodeError as error:
        raise PrimaryShamOutcomeError(
            "canonical input is not ASCII"
        ) from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except PrimaryShamOutcomeError:
        raise
    except json.JSONDecodeError as error:
        raise PrimaryShamOutcomeError(
            f"canonical input is invalid JSON: {error}"
        ) from error
    if type(value) is not dict:
        raise PrimaryShamOutcomeError("top-level JSON must be an object")
    _assert_json_budget(value)
    expected = canonical_json_bytes(value) + (b"\n" if trailing_lf else b"")
    if expected != raw:
        raise PrimaryShamOutcomeError("input is not exact canonical JSON")
    return value


def _read_regular(path: Path, *, byte_limit: int = MAX_JSON_BYTES) -> bytes:
    path_stat = path.lstat()
    if stat.S_ISLNK(path_stat.st_mode):
        raise PrimaryShamOutcomeError(f"refusing symlink input: {path}")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            raise PrimaryShamOutcomeError(f"input is not regular: {path}")
        identity = (opened.st_dev, opened.st_ino)
        if (path_stat.st_dev, path_stat.st_ino) != identity:
            raise PrimaryShamOutcomeError("input changed while opening")
        if opened.st_size > byte_limit:
            raise PrimaryShamOutcomeError("input exceeds byte limit")
        with os.fdopen(descriptor, "rb", closefd=True) as stream:
            descriptor = -1
            raw = stream.read(byte_limit + 1)
            after = os.fstat(stream.fileno())
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    final = path.lstat()
    if (
        len(raw) > byte_limit
        or stat.S_ISLNK(final.st_mode)
        or (final.st_dev, final.st_ino) != identity
        or after.st_size != opened.st_size
        or after.st_mtime_ns != opened.st_mtime_ns
        or len(raw) != after.st_size
    ):
        raise PrimaryShamOutcomeError("input changed while reading")
    return raw


def _require_keys(
    value: object,
    expected: set[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict:
        raise PrimaryShamOutcomeError(f"{context} must be an exact object")
    observed = set(value)
    if observed != expected:
        raise PrimaryShamOutcomeError(
            f"{context} fields differ: "
            f"missing={sorted(expected - observed)}, "
            f"unknown={sorted(observed - expected)}"
        )
    return value


def _validate_bundle_files() -> tuple[bytes, bytes]:
    expected_names = {
        "ARTIFACTS.sha256",
        "COMMIT.json",
        "README.md",
        "independent-verification.json",
        "primary-sham-portfolio-manifest.json",
    }
    observed_names = {item.name for item in BUNDLE.iterdir()}
    if observed_names != expected_names:
        raise PrimaryShamOutcomeError("sealed bundle file set changed")
    if any(item.is_symlink() or not item.is_file() for item in BUNDLE.iterdir()):
        raise PrimaryShamOutcomeError(
            "sealed bundle contains a symlink or non-file"
        )

    artifacts_raw = _read_regular(
        BUNDLE / "ARTIFACTS.sha256",
        byte_limit=4096,
    )
    if sha256_bytes(artifacts_raw) != ARTIFACTS_FILE_SHA256:
        raise PrimaryShamOutcomeError("ARTIFACTS.sha256 digest changed")
    expected_artifacts = {
        "independent-verification.json": VERIFICATION_FILE_SHA256,
        "primary-sham-portfolio-manifest.json": MANIFEST_FILE_SHA256,
        "README.md": README_SHA256,
    }
    observed_artifacts: dict[str, str] = {}
    for line in artifacts_raw.decode("ascii").splitlines():
        digest, separator, name = line.partition("  ")
        if separator != "  " or name in observed_artifacts:
            raise PrimaryShamOutcomeError("artifact checksum syntax changed")
        observed_artifacts[name] = digest
    if observed_artifacts != expected_artifacts:
        raise PrimaryShamOutcomeError("artifact checksum entries changed")
    for name, digest in expected_artifacts.items():
        if sha256_bytes(_read_regular(BUNDLE / name)) != digest:
            raise PrimaryShamOutcomeError(f"sealed artifact changed: {name}")

    commit_raw = _read_regular(BUNDLE / "COMMIT.json", byte_limit=4096)
    commit = _parse_canonical(commit_raw, trailing_lf=False)
    expected_commit = {
        "artifact_count": 3,
        "artifacts_manifest": "ARTIFACTS.sha256",
        "artifacts_manifest_sha256": ARTIFACTS_FILE_SHA256,
        "bundle_id": "experiment017-primary-sham-portfolio-20260727",
        "claim_scope": (
            "outcome-free-synthetic-development-preregistration-only"
        ),
        "evidence_eligible": False,
        "publication_protocol": (
            "same-volume-directory-rename-after-marker-v1"
        ),
        "schema": "waferqeq.evidence-bundle-commit",
        "status": "committed",
        "version": 1,
    }
    if commit != expected_commit:
        raise PrimaryShamOutcomeError("sealed commit marker changed")
    return (
        _read_regular(MANIFEST_PATH),
        _read_regular(VERIFICATION_PATH),
    )


def load_sealed_manifest() -> dict[str, Any]:
    """Verify the exact bundle and return its independently replayed manifest."""

    manifest_raw, verification_raw = _validate_bundle_files()
    if sha256_bytes(manifest_raw) != MANIFEST_FILE_SHA256:
        raise PrimaryShamOutcomeError("pinned manifest file digest changed")
    command = (
        sys.executable,
        "-I",
        str(VERIFIER_PATH),
        "--manifest",
        str(MANIFEST_PATH),
    )
    completed = subprocess.run(
        command,
        check=False,
        capture_output=True,
        timeout=600,
    )
    manifest_after = _read_regular(MANIFEST_PATH)
    if manifest_after != manifest_raw:
        raise PrimaryShamOutcomeError(
            "manifest bytes changed across independent verification"
        )
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        raise PrimaryShamOutcomeError(
            f"independent manifest verifier failed: {detail}"
        )
    if completed.stdout != verification_raw:
        raise PrimaryShamOutcomeError(
            "fresh verifier receipt differs from sealed receipt bytes"
        )
    verification = _parse_canonical(
        verification_raw,
        trailing_lf=False,
    )
    if (
        verification.get("verification_sha256") != VERIFICATION_SHA256
        or verification.get("manifest_file_sha256")
        != MANIFEST_FILE_SHA256
        or verification.get("manifest_sha256") != MANIFEST_SHA256
        or verification.get("semantic_source_closure_sha256")
        != PRODUCER_SOURCE_CLOSURE_SHA256
        or verification.get("status") != "pass"
        or verification.get("evidence_eligible") is not False
    ):
        raise PrimaryShamOutcomeError(
            "sealed independent verification binding changed"
        )
    envelope = _parse_canonical(manifest_raw, trailing_lf=True)
    if (
        set(envelope)
        != {"manifest", "manifest_sha256", "manifest_sha256_scope"}
        or envelope["manifest_sha256"] != MANIFEST_SHA256
        or sha256_record(envelope["manifest"]) != MANIFEST_SHA256
    ):
        raise PrimaryShamOutcomeError("manifest envelope binding changed")
    manifest = envelope["manifest"]
    if (
        type(manifest) is not dict
        or manifest.get("manifest_id")
        != "experiment017-primary-sham-portfolio-manifest-v1"
        or manifest.get("status") != "pre-execution-preregistration"
        or manifest.get("claim_boundary", {}).get("evidence_eligible")
        is not False
    ):
        raise PrimaryShamOutcomeError("manifest identity changed")
    return envelope


def _validate_documentation_correction() -> None:
    corrected_readme = _read_regular(CORRECTED_README_PATH)
    if sha256_bytes(corrected_readme) != CORRECTED_README_SHA256:
        raise PrimaryShamOutcomeError("corrected README digest changed")
    raw = _read_regular(README_CORRECTION_PATH, byte_limit=64 * 1024)
    try:
        correction = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PrimaryShamOutcomeError(
            "README correction record is invalid JSON"
        ) from error
    if (
        type(correction) is not dict
        or correction.get("status") != "documentation-only-correction"
        or correction.get("corrected_readme_sha256")
        != CORRECTED_README_SHA256
        or correction.get("frozen_original", {}).get("manifest_file_sha256")
        != MANIFEST_FILE_SHA256
        or correction.get("frozen_original", {}).get(
            "independent_verification_file_sha256"
        )
        != VERIFICATION_FILE_SHA256
        or correction.get("impact", {}).get("manifest_bytes_changed")
        is not False
        or correction.get("impact", {}).get("scientific_claim_changed")
        is not False
    ):
        raise PrimaryShamOutcomeError(
            "README correction binding or impact statement changed"
        )


def _load_sentinel_plan() -> dict[str, Any]:
    raw = _read_regular(SENTINEL_PLAN_PATH, byte_limit=64 * 1024)
    if sha256_bytes(raw) != SENTINEL_PLAN_FILE_SHA256:
        raise PrimaryShamOutcomeError("frozen sentinel plan digest changed")
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PrimaryShamOutcomeError(
            "frozen sentinel plan is invalid JSON"
        ) from error
    if type(value) is not dict:
        raise PrimaryShamOutcomeError(
            "frozen sentinel plan must be an object"
        )
    bindings = value.get("manifest_bindings")
    boundary = value.get("claim_boundary")
    if (
        value.get("schema")
        != "waferqeq.experiment017-primary-sham-outcome-sentinel-plan"
        or value.get("version") != 1
        or type(bindings) is not dict
        or bindings.get("manifest_file_sha256") != MANIFEST_FILE_SHA256
        or bindings.get("manifest_sha256") != MANIFEST_SHA256
        or bindings.get("semantic_source_closure_sha256")
        != PRODUCER_SOURCE_CLOSURE_SHA256
        or type(boundary) is not dict
        or boundary.get("sentinel_run_count") != 8
        or boundary.get("evidence_eligible") is not False
        or boundary.get(
            "may_filter_full_matrix_by_sentinel_success_or_outcome"
        )
        is not False
    ):
        raise PrimaryShamOutcomeError(
            "frozen sentinel plan binding or claim boundary changed"
        )
    return value


def _resolve_sentinel_ordinals(
    cells: Sequence[Mapping[str, Any]],
) -> tuple[int, ...]:
    sentinel = _load_sentinel_plan()
    selected = sentinel.get("selected_cells")
    if type(selected) is not list or len(selected) != 4:
        raise PrimaryShamOutcomeError(
            "frozen sentinel member-factor selection changed"
        )
    ordinals: list[int] = []
    for selected_cell in selected:
        if type(selected_cell) is not dict:
            raise PrimaryShamOutcomeError("sentinel cell must be an object")
        arms = selected_cell.get("arms")
        if arms != ["A1", "A2"]:
            raise PrimaryShamOutcomeError("sentinel arm order changed")
        for arm_id in arms:
            matches = [
                cell
                for cell in cells
                if (
                    cell["member_id"] == selected_cell.get("member_id")
                    and cell["parameters"] == selected_cell.get("parameters")
                    and cell["registry_ordinal"]
                    == selected_cell.get("registry_ordinal")
                    and cell["payload_words"]
                    == selected_cell.get("payload_words")
                    and cell["capacity_factor"]
                    == selected_cell.get("capacity_factor")
                    and cell["capacity_id"]
                    == selected_cell.get("capacity_id")
                    and cell["arm_id"] == arm_id
                )
            ]
            if len(matches) != 1:
                raise PrimaryShamOutcomeError(
                    "sentinel does not resolve to one exact manifest cell"
                )
            ordinals.append(matches[0]["ordinal"])
    if len(ordinals) != 8 or len(set(ordinals)) != 8:
        raise PrimaryShamOutcomeError(
            "frozen sentinel plan does not resolve to eight cells"
        )
    return tuple(ordinals)

def _validate_analysis_plan() -> dict[str, Any]:
    raw = _read_regular(ANALYSIS_PLAN_PATH, byte_limit=128 * 1024)
    if sha256_bytes(raw) != ANALYSIS_PLAN_FILE_SHA256:
        raise PrimaryShamOutcomeError(
            "frozen outcome analysis plan digest changed"
        )
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PrimaryShamOutcomeError(
            "frozen outcome analysis plan is invalid JSON"
        ) from error
    if type(value) is not dict:
        raise PrimaryShamOutcomeError(
            "frozen outcome analysis plan must be an object"
        )
    bindings = value.get("bindings")
    matrix = value.get("matrix")
    purpose = value.get("purpose")
    policy = value.get("failure_and_cap_policy")
    custody = value.get("stage_custody")
    claim_boundary = value.get("claim_boundary")
    diagnostic = value.get("post_freeze_diagnostic_exposure")
    expected_stages = [
        "registered-input-reconstruction",
        "initial-fixed-tree-reconstruction",
        "joint-optimizer",
        "independent-development-certifier",
        "synthetic-structural-device-lowering",
        "synthetic-structural-device-verification",
    ]
    if (
        value.get("schema")
        != "waferqeq.experiment017-primary-sham-outcome-analysis-addendum"
        or value.get("version") != 1
        or value.get("status")
        != (
            "locally-frozen-before-all-known-optimizer-executions-with-one-"
            "post-freeze-unretained-diagnostic-before-sentinel-and-matrix-"
            "execution"
        )
        or type(bindings) is not dict
        or bindings.get("manifest_file_sha256") != MANIFEST_FILE_SHA256
        or bindings.get("manifest_sha256") != MANIFEST_SHA256
        or bindings.get("independent_verification_file_sha256")
        != VERIFICATION_FILE_SHA256
        or bindings.get("independent_verification_sha256")
        != VERIFICATION_SHA256
        or bindings.get("producer_semantic_source_closure_sha256")
        != PRODUCER_SOURCE_CLOSURE_SHA256
        or bindings.get("sentinel_plan_file_sha256")
        != SENTINEL_PLAN_FILE_SHA256
        or type(matrix) is not dict
        or matrix.get("planned_cell_count") != PLAN_CELL_COUNT
        or matrix.get("candidate_solve_cap_per_cell") != 320
        or matrix.get("post_outcome_cell_replacement_allowed") is not False
        or type(purpose) is not dict
        or purpose.get("optimizer_outcomes_observed_when_frozen") is not False
        or type(policy) is not dict
        or policy.get("one_terminal_shard_required_per_planned_cell")
        is not True
        or policy.get("candidate_solve_cap_counts_as_local_optimum")
        is not False
        or policy.get("candidate_solve_cap_exclusion_allowed") is not False
        or policy.get("success_filtering_allowed") is not False
        or type(custody) is not dict
        or custody.get("ordered_stages") != expected_stages
        or custody.get("stage_status_values")
        != ["passed", "failed", "not-attempted"]
        or custody.get("integrity_source_or_manifest_mismatch_is_campaign_fatal")
        is not True
        or custody.get("integrity_failure_is_scientific_cell_outcome")
        is not False
        or custody.get("committed_shard_may_be_replaced") is not False
        or type(claim_boundary) is not dict
        or claim_boundary.get("outcome_analysis_preregistered") is not False
        or claim_boundary.get("strict_preregistered_outcome_claim_allowed")
        is not False
        or claim_boundary.get(
            "analysis_policy_locally_frozen_before_all_560_planned_cell_executions"
        )
        is not True
        or type(diagnostic) is not dict
        or diagnostic.get("pre_diagnostic_analysis_sha256")
        != "0194c2c113137ebc14a5d898784eb0e45fa2484621c64379dc287ae9ebc0d630"
        or diagnostic.get("known_executed_cell_count_after_policy_freeze") != 1
        or diagnostic.get("known_executed_cell", {}).get("zero_based_ordinal")
        != 0
        or diagnostic.get("optimizer_stop_reason_exposed") is not False
        or diagnostic.get("outcome_shard_written") is not False
        or diagnostic.get("cell_excluded_or_replaced") is not False
        or diagnostic.get(
            "future_confirmatory_claim_requires_new_held_out_or_externally_sealed_execution"
        )
        is not True
    ):
        raise PrimaryShamOutcomeError(
            "frozen outcome analysis policy or binding changed"
        )
    return value

def _validate_analysis_custody() -> dict[str, Any]:
    raw = _read_regular(ANALYSIS_CUSTODY_PATH, byte_limit=128 * 1024)
    if sha256_bytes(raw) != ANALYSIS_CUSTODY_FILE_SHA256:
        raise PrimaryShamOutcomeError(
            "analysis custody ledger digest changed"
        )
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PrimaryShamOutcomeError(
            "analysis custody ledger is invalid JSON"
        ) from error
    current = value.get("analysis_artifacts", {}).get(
        "current_corrected_addendum",
        {},
    ) if type(value) is dict else {}
    diagnostic = value.get("diagnostic_execution", {}) if type(value) is dict else {}
    ordering = value.get("ordering_conclusion", {}) if type(value) is dict else {}
    if (
        type(value) is not dict
        or value.get("schema")
        != "waferqeq.experiment017-primary-sham-outcome-analysis-custody"
        or value.get("version") != 1
        or value.get("status")
        != "frozen-before-any-further-optimizer-execution"
        or current.get("sha256") != ANALYSIS_PLAN_FILE_SHA256
        or current.get("exact_bytes_retained") is not True
        or current.get("amended_after_diagnostic_execution") is not True
        or diagnostic.get("known_execution_count") != 1
        or diagnostic.get("cell", {}).get("zero_based_ordinal") != 0
        or diagnostic.get("diagnostic_test_source_exact_bytes_retained")
        is not False
        or diagnostic.get("diagnostic_runner_source_exact_bytes_retained")
        is not False
        or diagnostic.get("cell_excluded_replaced_or_relabelled") is not False
        or ordering.get("formal_external_preregistration_claim_allowed")
        is not False
        or ordering.get("pre_diagnostic_digest_reproducible_from_retained_bytes")
        is not False
        or value.get("claim_boundary", {}).get("evidence_eligible")
        is not False
        or value.get("claim_boundary", {}).get(
            "strict_preregistered_outcome_claim_allowed"
        )
        is not False
    ):
        raise PrimaryShamOutcomeError(
            "analysis custody disclosure or binding changed"
        )
    return value

def _validate_execution_policy() -> dict[str, Any]:
    raw = _read_regular(EXECUTION_POLICY_PATH, byte_limit=128 * 1024)
    if sha256_bytes(raw) != EXECUTION_POLICY_FILE_SHA256:
        raise PrimaryShamOutcomeError(
            "frozen execution policy digest changed"
        )
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PrimaryShamOutcomeError(
            "frozen execution policy is invalid JSON"
        ) from error
    bindings = value.get("bindings", {}) if type(value) is dict else {}
    supersession = (
        value.get("supersession", {}) if type(value) is dict else {}
    )
    resume = value.get("resume_policy", {}) if type(value) is dict else {}
    failure = (
        value.get("failure_classification", {})
        if type(value) is dict
        else {}
    )
    campaign = (
        value.get("new_campaign_policy", {})
        if type(value) is dict
        else {}
    )
    unchanged = (
        value.get("scientific_policy_unchanged", {})
        if type(value) is dict
        else {}
    )
    boundary = (
        value.get("claim_boundary", {}) if type(value) is dict else {}
    )
    if (
        type(value) is not dict
        or value.get("schema")
        != "waferqeq.experiment017-primary-sham-outcome-execution-policy"
        or value.get("version") != 1
        or bindings.get("manifest_sha256") != MANIFEST_SHA256
        or bindings.get("analysis_addendum_sha256")
        != ANALYSIS_PLAN_FILE_SHA256
        or bindings.get("analysis_custody_sha256")
        != ANALYSIS_CUSTODY_FILE_SHA256
        or bindings.get("sentinel_plan_sha256")
        != SENTINEL_PLAN_FILE_SHA256
        or supersession.get("analysis_field")
        != "failure_and_cap_policy.retry_policy"
        or resume.get("preexisting_shard_skips_execution") is not False
        or resume.get("exact_cell_is_always_reexecuted") is not True
        or resume.get("preexisting_shard_must_validate_before_comparison")
        is not True
        or resume.get("fresh_and_preexisting_canonical_bytes_must_match")
        is not True
        or resume.get("byte_mismatch_is_campaign_fatal") is not True
        or resume.get("committed_shard_may_be_replaced") is not False
        or failure.get("classification_is_a_complete_infrastructure_oracle")
        is not False
        or failure.get("ambiguous_failure_action")
        != "abort the campaign and investigate before assigning a scientific cell status"
        or failure.get("candidate_solve_cap_is_exception") is not False
        or failure.get("candidate_solve_cap_remains_equal_budget_censoring")
        is not True
        or campaign.get("required_after_infrastructure_failure") is not True
        or campaign.get("required_after_source_or_environment_change")
        is not True
        or campaign.get("requires_new_output_directory") is not True
        or campaign.get("requires_new_execution_source_and_environment_closure")
        is not True
        or campaign.get("may_replace_or_delete_prior_campaign_shards")
        is not False
        or unchanged.get("planned_cell_count") != PLAN_CELL_COUNT
        or unchanged.get("matrix_members_payloads_capacities_or_arms_changed")
        is not False
        or unchanged.get("objective_contract_changed") is not False
        or unchanged.get("candidate_solve_cap_changed") is not False
        or unchanged.get("success_filtering_allowed") is not False
        or unchanged.get("failed_or_capped_cell_exclusion_allowed")
        is not False
        or boundary.get("evidence_eligible") is not False
        or boundary.get("formal_external_preregistration_claim_allowed")
        is not False
        or boundary.get("fabric_simulator_execution_verified") is not False
        or boundary.get("physical_wse3_execution_verified") is not False
    ):
        raise PrimaryShamOutcomeError(
            "frozen execution policy or binding changed"
        )
    return value

def _execution_source_paths() -> tuple[Path, ...]:
    unresolved = {
        RUNNER_PATH.absolute(),
        VERIFIER_PATH.absolute(),
        PROBE_PATH.absolute(),
        SYNTHETIC_DEVICE_PATH.absolute(),
        CONTRACT_PATH.absolute(),
        SENTINEL_PLAN_PATH.absolute(),
        README_CORRECTION_PATH.absolute(),
        CORRECTED_README_PATH.absolute(),
        ANALYSIS_PLAN_PATH.absolute(),
        ANALYSIS_CUSTODY_PATH.absolute(),
        EXECUTION_POLICY_PATH.absolute(),
        *((SRC / "waferqeq_compiler").glob("*.py")),
    }
    if any(path.is_symlink() or not path.is_file() for path in unresolved):
        raise PrimaryShamOutcomeError(
            "execution source closure is incomplete or contains a symlink"
        )
    resolved = {path.resolve(strict=True) for path in unresolved}
    return tuple(
        sorted(resolved, key=lambda item: item.relative_to(ROOT).as_posix())
    )


def runtime_environment_record() -> dict[str, Any]:
    """Return the exact fail-closed solver/runtime campaign identity."""

    import numpy
    import scipy

    scipy_version, highs_version = _solver_versions()
    process_environment = {
        name: os.environ.get(name)
        for name in REQUIRED_PROCESS_ENVIRONMENT
    }
    if process_environment != REQUIRED_PROCESS_ENVIRONMENT:
        mismatches = [
            name
            for name, expected in REQUIRED_PROCESS_ENVIRONMENT.items()
            if process_environment[name] != expected
        ]
        raise PrimaryShamOutcomeError(
            "deterministic process environment is not pinned: "
            + ", ".join(mismatches)
        )
    if (
        scipy_version != scipy.__version__
        or distribution_version("scipy") != scipy.__version__
        or distribution_version("numpy") != numpy.__version__
    ):
        raise PrimaryShamOutcomeError(
            "NumPy or SciPy version resolvers disagree"
        )
    if highs_version != EXPECTED_HIGHS_VERSION:
        raise PrimaryShamOutcomeError(
            "HiGHS version must resolve exactly to "
            f"{EXPECTED_HIGHS_VERSION}, observed {highs_version!r}"
        )
    body = {
        "deterministic_process_environment": process_environment,
        "deterministic_solver_options": dict(DETERMINISTIC_SOLVER_OPTIONS),
        "highs_version": highs_version,
        "numpy_version": numpy.__version__,
        "platform_architecture": platform.architecture()[0],
        "platform_machine": platform.machine(),
        "platform_release": platform.release(),
        "platform_system": platform.system(),
        "python_byteorder": sys.byteorder,
        "python_cache_tag": sys.implementation.cache_tag,
        "python_compiler": platform.python_compiler(),
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "schema": "waferqeq.deterministic-runtime-environment",
        "scipy_solver_api": "scipy.optimize.milp",
        "scipy_version": scipy_version,
        "version": 2,
    }
    scalar_values = [
        value
        for key, value in body.items()
        if key not in {
            "deterministic_process_environment",
            "deterministic_solver_options",
            "version",
        }
    ]
    if any(type(value) is not str or not value for value in scalar_values):
        raise PrimaryShamOutcomeError(
            "runtime environment contains an empty or non-string identity"
        )
    result = dict(body)
    result["environment_sha256"] = sha256_record(body)
    return result

def snapshot_execution_sources() -> tuple[dict[str, Any], dict[Path, bytes]]:
    """Snapshot a source closure separate from the sealed producer closure."""

    _validate_documentation_correction()
    _validate_analysis_plan()
    _validate_analysis_custody()
    _validate_execution_policy()
    snapshot = {path: path.read_bytes() for path in _execution_source_paths()}
    pinned_snapshot_digests = {
        ANALYSIS_PLAN_PATH.resolve(): ANALYSIS_PLAN_FILE_SHA256,
        ANALYSIS_CUSTODY_PATH.resolve(): ANALYSIS_CUSTODY_FILE_SHA256,
        EXECUTION_POLICY_PATH.resolve(): EXECUTION_POLICY_FILE_SHA256,
        CORRECTED_README_PATH.resolve(): CORRECTED_README_SHA256,
        SENTINEL_PLAN_PATH.resolve(): SENTINEL_PLAN_FILE_SHA256,
    }
    if any(
        sha256_bytes(snapshot[path]) != expected
        for path, expected in pinned_snapshot_digests.items()
    ):
        raise PrimaryShamOutcomeError(
            "a pinned execution input changed between validation and snapshot"
        )
    file_records = [
        {
            "byte_count": len(snapshot[path]),
            "path": path.relative_to(ROOT).as_posix(),
            "sha256": sha256_bytes(snapshot[path]),
        }
        for path in snapshot
    ]
    runtime_environment = runtime_environment_record()
    closure_payload = {
        "files": file_records,
        "runtime_environment": runtime_environment,
    }
    record = {
        "closure_sha256": sha256_record(closure_payload),
        "closure_sha256_scope": (
            "sha256-of-canonical-execution-source-files-and-runtime-"
            "environment-v2"
        ),
        "file_count": len(file_records),
        "files": file_records,
        "producer_source_closure_preserved_separately": True,
        "runtime_environment": runtime_environment,
    }
    return record, snapshot


def _assert_source_snapshot_unchanged(
    snapshot: Mapping[Path, bytes],
) -> None:
    if tuple(snapshot) != _execution_source_paths():
        raise PrimaryShamOutcomeError(
            "execution source closure membership changed during execution"
        )
    changed = [
        path.relative_to(ROOT).as_posix()
        for path, original in snapshot.items()
        if not path.is_file() or path.read_bytes() != original
    ]
    if changed:
        raise PrimaryShamOutcomeError(
            "execution source changed during execution: "
            + ", ".join(sorted(changed))
        )


def _assert_execution_context_unchanged(
    snapshot: Mapping[Path, bytes],
    expected_runtime_environment: Mapping[str, Any],
) -> None:
    _assert_source_snapshot_unchanged(snapshot)
    observed = runtime_environment_record()
    if observed != expected_runtime_environment:
        raise PrimaryShamOutcomeError(
            "runtime environment changed during execution"
        )

def build_execution_plan(envelope: Mapping[str, Any]) -> dict[str, Any]:
    """Build the exact 560-cell order fixed by the sealed nested arrays."""

    if type(envelope) is not dict:
        raise TypeError("manifest envelope must be an exact dict")
    if envelope.get("manifest_sha256") != MANIFEST_SHA256:
        raise PrimaryShamOutcomeError("plan manifest digest changed")
    _validate_analysis_plan()
    _validate_analysis_custody()
    _validate_execution_policy()
    manifest = envelope["manifest"]
    cells: list[dict[str, Any]] = []
    ordinal = 0
    for member_index, member in enumerate(manifest["member_records"]):
        for payload_index, payload in enumerate(member["payload_records"]):
            for capacity_index, resolution in enumerate(
                payload["initial_candidate_resolutions"]
            ):
                for arm_index, arm in enumerate(payload["optimizer_arms"]):
                    cell = {
                        "arm_id": arm["arm_id"],
                        "arm_index": arm_index,
                        "candidate_neighborhood_sha256": arm[
                            "candidate_neighborhood_sha256"
                        ],
                        "capacity_factor": resolution["capacity_factor"],
                        "capacity_id": resolution["capacity_id"],
                        "capacity_index": capacity_index,
                        "confirmatory_core_member": member[
                            "confirmatory_core_member"
                        ],
                        "development_scope_sha256": resolution[
                            "initial_fixed_ii"
                        ]["development_scope_sha256"],
                        "initial_abstract_profile_sha256": resolution[
                            "initial_fixed_ii"
                        ]["abstract_profile_sha256"],
                        "initial_fixed_tree_sha256": resolution[
                            "initial_fixed_ii"
                        ]["fixed_tree_sha256"],
                        "initial_schedule_sha256": resolution[
                            "initial_fixed_ii"
                        ]["initial_schedule_sha256"],
                        "max_candidate_solves": arm["options"][
                            "max_candidate_solves"
                        ],
                        "max_values_per_move": arm["options"][
                            "max_values_per_move"
                        ],
                        "member_id": member["member_id"],
                        "member_index": member_index,
                        "ordinal": ordinal,
                        "parameters": dict(member["parameters"]),
                        "payload_index": payload_index,
                        "payload_words": payload["payload_words"],
                        "portfolio_sha256": payload["portfolio_sha256"],
                        "registry_ordinal": member["registry_ordinal"],
                        "resolution_sha256": resolution[
                            "resolution_sha256"
                        ],
                        "workload_sha256": payload["workload_sha256"],
                    }
                    cell["selected_context_sha256"] = sha256_record(
                        {
                            "arm": arm,
                            "member": member,
                            "payload": payload,
                            "resolution": resolution,
                        }
                    )
                    cell["plan_cell_sha256"] = sha256_record(cell)
                    cells.append(cell)
                    ordinal += 1
    if (
        len(cells) != PLAN_CELL_COUNT
        or tuple(item["ordinal"] for item in cells)
        != tuple(range(PLAN_CELL_COUNT))
        or len(
            {
                (
                    item["member_id"],
                    item["payload_words"],
                    item["capacity_factor"],
                )
                for item in cells
            }
        )
        != INITIAL_CONTEXT_COUNT
        or Counter(item["arm_id"] for item in cells)
        != {"A1": 280, "A2": 280}
    ):
        raise PrimaryShamOutcomeError("exact 560-cell plan order changed")
    sentinel_ordinals = _resolve_sentinel_ordinals(cells)
    optimizer_ceiling = sum(item["max_candidate_solves"] for item in cells)
    if optimizer_ceiling != 179_200:
        raise PrimaryShamOutcomeError("registered optimizer ceiling changed")
    body = {
        "analysis_custody_file_sha256": ANALYSIS_CUSTODY_FILE_SHA256,
        "analysis_plan_file_sha256": ANALYSIS_PLAN_FILE_SHA256,
        "execution_policy_file_sha256": EXECUTION_POLICY_FILE_SHA256,
        "cell_count": PLAN_CELL_COUNT,
        "cells": cells,
        "formal_cost_ceiling": {
            "certifier_fixed_tree_replay_ceiling": optimizer_ceiling,
            "combined_optimizer_and_certifier_ceiling": 2
            * optimizer_ceiling,
            "initial_fixed_tree_reconstruction_unique_context_count": (
                INITIAL_CONTEXT_COUNT
            ),
            "per_shard_initial_fixed_tree_reconstruction_ceiling": (
                PLAN_CELL_COUNT
            ),
            "optimizer_fixed_tree_solve_ceiling": optimizer_ceiling,
            "total_per_shard_execution_ceiling": (
                2 * optimizer_ceiling + PLAN_CELL_COUNT
            ),
        },
        "manifest_file_sha256": MANIFEST_FILE_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "ordering": (
            "member_records-then-payload_records-then-"
            "initial_candidate_resolutions-then-optimizer_arms-v1"
        ),
        "schema": PLAN_SCHEMA,
        "sentinel_ordinals": list(sentinel_ordinals),
        "sentinel_plan_file_sha256": SENTINEL_PLAN_FILE_SHA256,
        "version": VERSION,
    }
    result = dict(body)
    result["plan_sha256"] = sha256_record(body)
    return result


def _tree_from_record(record: object) -> MulticastTree:
    tree = _require_keys(
        record,
        {"edges", "root_pe", "terminal_pes", "value_id"},
        context="portfolio tree",
    )
    edges = tree["edges"]
    terminals = tree["terminal_pes"]
    if type(edges) is not list or type(terminals) is not list:
        raise PrimaryShamOutcomeError("portfolio tree arrays changed")
    return MulticastTree(
        value_id=tree["value_id"],
        root_pe=tree["root_pe"],
        terminal_pes=tuple(terminals),
        edges=tuple(tuple(edge) for edge in edges),
    )


def _portfolio_from_record(
    record: object,
    expected_sha256: str,
) -> A2ExplicitCandidatePortfolio:
    portfolio_record = _require_keys(
        record,
        {
            "entries",
            "portfolio_id",
            "schema",
            "schema_version",
            "source_bindings",
            "workload_sha256",
        },
        context="portfolio",
    )
    entries = portfolio_record["entries"]
    bindings = portfolio_record["source_bindings"]
    if type(entries) is not list or type(bindings) is not list:
        raise PrimaryShamOutcomeError("portfolio arrays changed")
    decoded_entries = []
    for item in entries:
        entry = _require_keys(
            item,
            {"candidate_id", "family", "tree"},
            context="portfolio entry",
        )
        spec = A2ExplicitTreeCandidateSpec(
            candidate_id=entry["candidate_id"],
            tree=_tree_from_record(entry["tree"]),
        )
        if entry["family"] != spec.family:
            raise PrimaryShamOutcomeError("portfolio family changed")
        decoded_entries.append(spec)
    decoded_bindings = []
    for item in bindings:
        binding = _require_keys(
            item,
            {"name", "sha256"},
            context="portfolio source binding",
        )
        decoded_bindings.append(
            A2PortfolioSourceBinding(
                name=binding["name"],
                sha256=binding["sha256"],
            )
        )
    portfolio = A2ExplicitCandidatePortfolio(
        portfolio_id=portfolio_record["portfolio_id"],
        workload_sha256=portfolio_record["workload_sha256"],
        entries=tuple(decoded_entries),
        source_bindings=tuple(decoded_bindings),
    )
    if (
        explicit_candidate_portfolio_record(portfolio) != portfolio_record
        or explicit_candidate_portfolio_sha256(portfolio) != expected_sha256
        or sha256_record(portfolio_record) != expected_sha256
    ):
        raise PrimaryShamOutcomeError(
            "decoded explicit portfolio differs from sealed bytes"
        )
    return portfolio


def _options_from_record(
    arm: Mapping[str, Any],
    portfolio: A2ExplicitCandidatePortfolio,
) -> A2ExplicitPortfolioDevelopmentOptions:
    options_record = _require_keys(
        arm["options"],
        {
            "fixed_tree_exhaustive",
            "max_candidate_solves",
            "max_descent_steps",
            "max_values_per_move",
        },
        context="optimizer options",
    )
    exhaustive_record = _require_keys(
        options_record["fixed_tree_exhaustive"],
        {
            "max_epoch_action_combinations",
            "max_events",
            "max_layer_states",
            "max_slot_subsets_per_state",
        },
        context="fixed-tree exhaustive options",
    )
    exhaustive = FixedTreeExhaustiveOptions(**exhaustive_record)
    options = A2ExplicitPortfolioDevelopmentOptions(
        max_candidate_solves=options_record["max_candidate_solves"],
        max_descent_steps=options_record["max_descent_steps"],
        max_values_per_move=options_record["max_values_per_move"],
        exhaustive_options=exhaustive,
        explicit_candidate_portfolio=portfolio,
    )
    if (
        candidate_neighborhood_record(
            options.max_values_per_move,
            portfolio,
        )
        != arm["candidate_neighborhood"]
        or candidate_neighborhood_sha256(
            options.max_values_per_move,
            portfolio,
        )
        != arm["candidate_neighborhood_sha256"]
    ):
        raise PrimaryShamOutcomeError(
            "decoded optimizer neighborhood differs from sealed bytes"
        )
    return options


def _plain(value: object) -> object:
    if is_dataclass(value):
        return {
            field.name: _plain(getattr(value, field.name))
            for field in fields(value)
        }
    if type(value) is tuple:
        return [_plain(item) for item in value]
    if type(value) is list:
        return [_plain(item) for item in value]
    if type(value) is dict:
        return {key: _plain(item) for key, item in value.items()}
    if value is None or type(value) in {bool, int, str}:
        return value
    raise TypeError(f"cannot encode {type(value).__name__} as plain JSON")


def _certificate_record(certificate: object) -> dict[str, Any]:
    record = _plain(certificate)
    assert type(record) is dict
    record.pop("explicit_candidate_portfolio")
    return record


def _failure_record(error: Exception, phase: str) -> dict[str, str]:
    message = str(error)
    for prefix, replacement in (
        (str(ROOT), "<repo>"),
        (str(Path.home()), "<home>"),
        (tempfile.gettempdir(), "<temp>"),
    ):
        message = message.replace(prefix, replacement)
    return {
        "exception_message": message[:4096],
        "exception_type": (
            f"{type(error).__module__}.{type(error).__qualname__}"
        ),
        "phase": phase,
    }

def _retained_stage_failure(
    error: Exception,
    phase: str,
) -> dict[str, str]:
    if not isinstance(error, DETERMINISTIC_STAGE_EXCEPTIONS):
        detail = _failure_record(error, phase)
        classification = (
            "infrastructure"
            if isinstance(error, CAMPAIGN_FATAL_RUNTIME_EXCEPTIONS)
            else "ambiguous"
        )
        raise PrimaryShamOutcomeError(
            f"campaign-fatal {classification} failure at {phase}: "
            f"{detail['exception_type']}: {detail['exception_message']}"
        ) from error
    return _failure_record(error, phase)

def _selected_context(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
) -> tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]:
    member = manifest["member_records"][cell["member_index"]]
    payload = member["payload_records"][cell["payload_index"]]
    resolution = payload["initial_candidate_resolutions"][
        cell["capacity_index"]
    ]
    arm = payload["optimizer_arms"][cell["arm_index"]]
    return member, payload, resolution, arm


@contextmanager
def _deterministic_scipy_milp() -> Iterator[None]:
    """Temporarily force every SciPy/HiGHS solve onto frozen controls."""

    import scipy.optimize as scipy_optimize

    original_milp = scipy_optimize.milp

    def controlled_milp(*args: object, **kwargs: object) -> object:
        supplied = kwargs.get("options")
        if supplied is None:
            options: dict[str, object] = {}
        elif type(supplied) is dict:
            options = dict(supplied)
        else:
            raise PrimaryShamOutcomeError(
                "scipy.optimize.milp options must be an exact dict"
            )
        conflicts = [
            name
            for name, expected in DETERMINISTIC_SOLVER_OPTIONS.items()
            if name in options and options[name] != expected
        ]
        if conflicts:
            raise PrimaryShamOutcomeError(
                "conflicting deterministic HiGHS controls: "
                + ", ".join(conflicts)
            )
        options.update(DETERMINISTIC_SOLVER_OPTIONS)
        kwargs["options"] = options
        return original_milp(*args, **kwargs)

    scipy_optimize.milp = controlled_milp
    try:
        yield
    finally:
        changed = scipy_optimize.milp is not controlled_milp
        scipy_optimize.milp = original_milp
        if changed:
            raise PrimaryShamOutcomeError(
                "scipy.optimize.milp changed during controlled execution"
            )


def _execute_cell(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    with _deterministic_scipy_milp():
        return _execute_cell_body(manifest, cell, execution_closure)


def _execute_cell_body(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    member_record, payload, resolution, arm = _selected_context(
        manifest,
        cell,
    )
    stages = {stage: "not-attempted" for stage in STAGE_ORDER}
    failures: list[dict[str, str]] = []
    optimizer_record: dict[str, Any] | None = None
    certificate_record: dict[str, Any] | None = None
    device_record: dict[str, Any] | None = None
    final_schedule_record: dict[str, Any] | None = None
    final_schedule_digest: str | None = None

    phase = STAGE_ORDER[0]
    try:
        registered_member = {
            item["member_id"]: item
            for item in base.CONTRACT.REGISTRY["members"]
        }[cell["member_id"]]
        if (
            registered_member["parameters"] != cell["parameters"]
            or member_record["member_id"] != cell["member_id"]
        ):
            raise PrimaryShamOutcomeError(
                "selected member differs from registered source"
            )
        portfolio = _portfolio_from_record(
            payload["portfolio"],
            cell["portfolio_sha256"],
        )
        options = _options_from_record(arm, portfolio)
        stages[phase] = "passed"

        phase = STAGE_ORDER[1]
        profile, solved, _objective = base._solve_initial(
            registered_member,
            payload_words=cell["payload_words"],
            capacity_factor=cell["capacity_factor"],
        )
        if solved.schedule is None or solved.status != "optimal":
            raise PrimaryShamOutcomeError(
                f"initial fixed-tree status is {solved.status!r}"
            )
        initial_schedule = solved.schedule
        scope = base._development_scope(initial_schedule, profile)
        expected_initial = resolution["initial_fixed_ii"]
        observed_initial = {
            "abstract_profile_sha256": abstract_profile_sha256(profile),
            "development_scope_sha256": scope.scope_sha256,
            "fixed_tree_sha256": fixed_tree_sha256(
                initial_schedule.workload,
                initial_schedule.trees,
            ),
            "initial_schedule_sha256": schedule_sha256(initial_schedule),
            "workload_sha256": workload_sha256(initial_schedule.workload),
        }
        if (
            observed_initial != expected_initial
            or observed_initial["workload_sha256"] != cell["workload_sha256"]
            or portfolio.workload_sha256 != cell["workload_sha256"]
        ):
            raise PrimaryShamOutcomeError(
                "reconstructed initial context differs from sealed cell"
            )
        stages[phase] = "passed"

        phase = STAGE_ORDER[2]
        result = optimize_development_joint_tree_pack_epoch(
            initial_schedule,
            profile=profile,
            development_scope=scope,
            options=options,
        )
        optimizer_record = {
            "budget_censored": (
                result.stop_reason == "candidate-solve-cap"
            ),
            "candidate_attempt_count": len(result.trials),
            "candidate_solve_count": result.candidate_solve_count,
            "result": a2_joint_result_record(result),
            "result_sha256": a2_joint_result_sha256(result),
            "stop_reason": result.stop_reason,
            "trial_disposition_counts": dict(
                sorted(
                    Counter(
                        item.disposition for item in result.trials
                    ).items()
                )
            ),
            "trial_solver_status_counts": dict(
                sorted(
                    Counter(
                        item.solver_result.status for item in result.trials
                    ).items()
                )
            ),
        }
        final_schedule_record = schedule_record(result.final_schedule)
        final_schedule_digest = schedule_sha256(result.final_schedule)
        stages[phase] = "passed"
    except Exception as error:
        if phase in STAGE_ORDER[:2]:
            detail = _failure_record(error, phase)
            raise PrimaryShamOutcomeError(
                "campaign-fatal integrity/reconstruction failure at "
                f"{phase}: {detail['exception_type']}: "
                f"{detail['exception_message']}"
            ) from error
        stages[phase] = "failed"
        failures.append(_retained_stage_failure(error, phase))
        return {
            "all_stages_passed": False,
            "certificate": None,
            "certificate_record_sha256": None,
            "device_structural_lowering": None,
            "failures": failures,
            "final_schedule": None,
            "final_schedule_sha256": None,
            "optimizer": None,
            "stage_statuses": stages,
            "status": "failed",
        }

    phase = STAGE_ORDER[3]
    try:
        certificate = certify_development_joint_result(
            result,
            profile=profile,
            development_scope=scope,
            expected_explicit_candidate_portfolio_sha256=(
                cell["portfolio_sha256"]
            ),
        )
        certificate_record = _certificate_record(certificate)
        stages[phase] = "passed"
    except Exception as error:
        stages[phase] = "failed"
        failures.append(_retained_stage_failure(error, phase))

    phase = STAGE_ORDER[4]
    support = None
    device = None
    try:
        support = synthetic_device.build_development_synthetic_device_support(
            result.final_schedule.workload.mesh
        )
        provenance = tuple(
            sorted(
                (
                    NamedDigest(
                        "execution-source-closure",
                        execution_closure["closure_sha256"],
                    ),
                    NamedDigest(
                        "optimizer-result",
                        optimizer_record["result_sha256"],
                    ),
                    NamedDigest(
                        "primary-sham-plan-cell",
                        cell["plan_cell_sha256"],
                    ),
                ),
                key=lambda item: item.name,
            )
        )
        device = lower_schedule_structure(
            result.final_schedule,
            abstract_profile=profile,
            device_profile=support.device_profile,
            image_contract=support.image_contract,
            plan=support.lowering_plan,
            provenance_digests=provenance,
        )
        device_record = {
            "device_schedule": device_schedule_record(device),
            "device_schedule_sha256": device_schedule_sha256(device),
            "support_nonclaims": list(support.nonclaims),
            "support_scope": support.scope,
            "verification_report": None,
        }
        stages[phase] = "passed"
    except Exception as error:
        stages[phase] = "failed"
        failures.append(_retained_stage_failure(error, phase))

    if stages[STAGE_ORDER[4]] == "passed":
        assert support is not None
        assert device is not None
        phase = STAGE_ORDER[5]
        try:
            report = verify_device_schedule(
                device,
                logical_schedule=result.final_schedule,
                abstract_profile=profile,
                device_profile=support.device_profile,
                image_contract=support.image_contract,
                allow_synthetic_test_fixture=True,
            )
            if (
                report.scope != support.scope
                or report.scope
                != synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
                or report.nonclaims != DEVICE_NONCLAIMS
                or support.nonclaims
                != synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS
                or report.compiler_receipt_verified is not False
                or report.image_binding_verified is not False
                or report.simulator_launch_eligible is not False
                or support.evidence_eligible is not False
            ):
                raise PrimaryShamOutcomeError(
                    "synthetic verification crossed its claim boundary"
                )
            assert device_record is not None
            device_record["verification_report"] = _plain(report)
            stages[phase] = "passed"
        except Exception as error:
            stages[phase] = "failed"
            failures.append(_retained_stage_failure(error, phase))

    all_passed = not failures and set(stages.values()) == {"passed"}
    return {
        "all_stages_passed": all_passed,
        "certificate": certificate_record,
        "certificate_record_sha256": (
            sha256_record(certificate_record)
            if certificate_record is not None
            else None
        ),
        "device_structural_lowering": device_record,
        "failures": failures,
        "final_schedule": final_schedule_record,
        "final_schedule_sha256": final_schedule_digest,
        "optimizer": optimizer_record,
        "stage_statuses": stages,
        "status": "completed" if all_passed else "failed",
    }

def _shard_envelope(
    *,
    manifest: Mapping[str, Any],
    plan_sha256: str,
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
    outcome: Mapping[str, Any],
) -> dict[str, Any]:
    body = {
        "analysis_custody_file_sha256": ANALYSIS_CUSTODY_FILE_SHA256,
        "analysis_plan_file_sha256": ANALYSIS_PLAN_FILE_SHA256,
        "execution_policy_file_sha256": EXECUTION_POLICY_FILE_SHA256,
        "claim_boundary": CLAIM_BOUNDARY,
        "execution_source_closure": execution_closure,
        "execution_plan_sha256": plan_sha256,
        "independent_manifest_verification_file_sha256": (
            VERIFICATION_FILE_SHA256
        ),
        "independent_manifest_verification_sha256": VERIFICATION_SHA256,
        "manifest_file_sha256": MANIFEST_FILE_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "matrix_complete": False,
        "outcome": outcome,
        "plan_cell": cell,
        "selected_context_sha256": cell["selected_context_sha256"],
        "producer_source_closure_sha256": manifest["registered_source"][
            "semantic_source_closure_sha256"
        ],
        "schema": SHARD_SCHEMA,
        "self_hash_security_scope": "integrity-not-authenticity-v1",
        "version": VERSION,
    }
    return {
        "record": body,
        "record_sha256": sha256_record(body),
        "record_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-record-field-v1"
        ),
    }


def _validate_resume(
    raw: bytes,
    *,
    cell: Mapping[str, Any],
    plan_sha256: str,
    execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    envelope = _parse_canonical(raw, trailing_lf=True)
    if set(envelope) != {
        "record",
        "record_sha256",
        "record_sha256_scope",
    }:
        raise PrimaryShamOutcomeError("resume shard envelope changed")
    record = envelope["record"]
    expected_record_keys = {
        "analysis_custody_file_sha256",
        "analysis_plan_file_sha256",
        "execution_policy_file_sha256",
        "claim_boundary",
        "execution_plan_sha256",
        "execution_source_closure",
        "independent_manifest_verification_file_sha256",
        "independent_manifest_verification_sha256",
        "manifest_file_sha256",
        "manifest_sha256",
        "matrix_complete",
        "outcome",
        "plan_cell",
        "producer_source_closure_sha256",
        "schema",
        "selected_context_sha256",
        "self_hash_security_scope",
        "version",
    }
    if (
        type(record) is not dict
        or set(record) != expected_record_keys
        or envelope["record_sha256"] != sha256_record(record)
        or envelope["record_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-record-field-v1"
        or record["schema"] != SHARD_SCHEMA
        or record["self_hash_security_scope"] != "integrity-not-authenticity-v1"
        or record["version"] != VERSION
        or record["analysis_plan_file_sha256"]
        != ANALYSIS_PLAN_FILE_SHA256
        or record["analysis_custody_file_sha256"]
        != ANALYSIS_CUSTODY_FILE_SHA256
        or record["execution_policy_file_sha256"]
        != EXECUTION_POLICY_FILE_SHA256
        or record["manifest_file_sha256"] != MANIFEST_FILE_SHA256
        or record["manifest_sha256"] != MANIFEST_SHA256
        or record["independent_manifest_verification_file_sha256"]
        != VERIFICATION_FILE_SHA256
        or record["independent_manifest_verification_sha256"]
        != VERIFICATION_SHA256
        or record["producer_source_closure_sha256"]
        != PRODUCER_SOURCE_CLOSURE_SHA256
        or record["execution_plan_sha256"] != plan_sha256
        or record["plan_cell"] != cell
        or record["selected_context_sha256"]
        != cell["selected_context_sha256"]
        or record["execution_source_closure"] != execution_closure
        or record["claim_boundary"] != CLAIM_BOUNDARY
        or record["matrix_complete"] is not False
    ):
        raise PrimaryShamOutcomeError(
            "existing shard differs from expected resume binding"
        )

    outcome = record["outcome"]
    expected_outcome_keys = {
        "all_stages_passed",
        "certificate",
        "certificate_record_sha256",
        "device_structural_lowering",
        "failures",
        "final_schedule",
        "final_schedule_sha256",
        "optimizer",
        "stage_statuses",
        "status",
    }
    expected_stage_keys = set(STAGE_ORDER)

    if (
        type(outcome) is not dict
        or set(outcome) != expected_outcome_keys
        or outcome["status"] not in {"completed", "failed"}
        or type(outcome["all_stages_passed"]) is not bool
        or type(outcome["failures"]) is not list
        or type(outcome["stage_statuses"]) is not dict
        or set(outcome["stage_statuses"]) != expected_stage_keys
        or any(
            status not in set(STAGE_STATUS_VALUES)
            for status in outcome["stage_statuses"].values()
        )
    ):
        raise PrimaryShamOutcomeError("resume outcome shape changed")
    stages = outcome["stage_statuses"]
    if outcome["status"] == "completed":
        if (
            outcome["all_stages_passed"] is not True
            or outcome["failures"] != []
            or set(outcome["stage_statuses"].values()) != {"passed"}
        ):
            raise PrimaryShamOutcomeError(
                "completed resume shard has incomplete stages"
            )
    elif (
        outcome["all_stages_passed"] is not False
        or not outcome["failures"]
        or "failed" not in outcome["stage_statuses"].values()
    ):
        raise PrimaryShamOutcomeError(
            "failed resume shard lacks retained failure state"
        )
    for failure in outcome["failures"]:
        if (
            type(failure) is not dict
            or set(failure)
            != {"exception_message", "exception_type", "phase"}
            or failure["phase"] not in expected_stage_keys
            or type(failure["exception_type"]) is not str
            or not failure["exception_type"]
            or type(failure["exception_message"]) is not str
            or len(failure["exception_message"]) > 4096
        ):
            raise PrimaryShamOutcomeError(
                "resume failure record shape changed"
            )

    failed_stage_counts = Counter(
        failure["phase"] for failure in outcome["failures"]
    )
    expected_failed_stage_counts = Counter(
        stage
        for stage, status in outcome["stage_statuses"].items()
        if status == "failed"
    )
    if failed_stage_counts != expected_failed_stage_counts:
        raise PrimaryShamOutcomeError(
            "resume failures do not match failed stage statuses"
        )
    if (
        stages[STAGE_ORDER[0]] != "passed"
        or stages[STAGE_ORDER[1]] != "passed"
    ):
        raise PrimaryShamOutcomeError(
            "integrity/reconstruction failures cannot be resume shards"
        )
    if stages[STAGE_ORDER[2]] == "failed":
        if any(
            stages[stage] != "not-attempted"
            for stage in STAGE_ORDER[3:]
        ):
            raise PrimaryShamOutcomeError(
                "post-optimizer stages ran after optimizer failure"
            )
    elif stages[STAGE_ORDER[2]] != "passed":
        raise PrimaryShamOutcomeError(
            "optimizer stage must be passed or failed"
        )
    else:
        if stages[STAGE_ORDER[3]] not in {"passed", "failed"}:
            raise PrimaryShamOutcomeError(
                "certifier was not attempted after optimizer success"
            )
        if stages[STAGE_ORDER[4]] not in {"passed", "failed"}:
            raise PrimaryShamOutcomeError(
                "lowering was not attempted after optimizer success"
            )
        if (
            stages[STAGE_ORDER[4]] == "failed"
            and stages[STAGE_ORDER[5]] != "not-attempted"
        ):
            raise PrimaryShamOutcomeError(
                "verification ran after structural lowering failure"
            )
        if (
            stages[STAGE_ORDER[4]] == "passed"
            and stages[STAGE_ORDER[5]] not in {"passed", "failed"}
        ):
            raise PrimaryShamOutcomeError(
                "verification was not attempted after lowering success"
            )
    final_schedule = outcome["final_schedule"]
    if (final_schedule is None) != (
        outcome["final_schedule_sha256"] is None
    ):
        raise PrimaryShamOutcomeError(
            "resume final schedule presence is inconsistent"
        )
    if (
        final_schedule is not None
        and sha256_record(final_schedule)
        != outcome["final_schedule_sha256"]
    ):
        raise PrimaryShamOutcomeError(
            "resume final schedule digest is inconsistent"
        )
    optimizer = outcome["optimizer"]
    certificate = outcome["certificate"]
    device = outcome["device_structural_lowering"]
    stages = outcome["stage_statuses"]
    if optimizer is None:
        if (
            final_schedule is not None
            or certificate is not None
            or device is not None
            or stages[STAGE_ORDER[2]] == "passed"
        ):
            raise PrimaryShamOutcomeError(
                "resume records exist without a completed optimizer"
            )
    else:
        if type(optimizer) is not dict:
            raise PrimaryShamOutcomeError(
                "resume optimizer record must be an object"
            )
        result_record = optimizer.get("result")
        if (
            type(result_record) is not dict
            or optimizer.get("result_sha256")
            != sha256_record(result_record)
            or optimizer.get("budget_censored")
            is not (optimizer.get("stop_reason") == "candidate-solve-cap")
            or optimizer.get("stop_reason") != result_record.get("stop_reason")
            or optimizer.get("candidate_solve_count")
            != result_record.get("candidate_solve_count")
            or result_record.get("initial_schedule_sha256")
            != cell["initial_schedule_sha256"]
            or result_record.get("final_schedule_sha256")
            != outcome["final_schedule_sha256"]
            or result_record.get("development_scope_sha256")
            != cell["development_scope_sha256"]
            or result_record.get("candidate_neighborhood_sha256")
            != cell["candidate_neighborhood_sha256"]
            or result_record.get("explicit_candidate_portfolio_sha256")
            != cell["portfolio_sha256"]
            or result_record.get("hard_caps", {}).get("max_values_per_move")
            != cell["max_values_per_move"]
            or result_record.get("hard_caps", {}).get("candidate_solve_cap")
            != cell["max_candidate_solves"]
            or stages[STAGE_ORDER[2]] != "passed"
        ):
            raise PrimaryShamOutcomeError(
                "resume optimizer/upstream binding is inconsistent"
            )

    if (certificate is None) != (
        outcome["certificate_record_sha256"] is None
    ):
        raise PrimaryShamOutcomeError(
            "resume certificate presence is inconsistent"
        )
    if certificate is not None:
        if (
            type(certificate) is not dict
            or sha256_record(certificate)
            != outcome["certificate_record_sha256"]
            or optimizer is None
            or certificate.get("result_sha256")
            != optimizer.get("result_sha256")
            or certificate.get("initial_schedule_sha256")
            != cell["initial_schedule_sha256"]
            or certificate.get("final_schedule_sha256")
            != outcome["final_schedule_sha256"]
            or certificate.get("development_scope_sha256")
            != cell["development_scope_sha256"]
            or certificate.get("candidate_neighborhood_sha256")
            != cell["candidate_neighborhood_sha256"]
            or certificate.get("explicit_candidate_portfolio_sha256")
            != cell["portfolio_sha256"]
            or certificate.get("max_values_per_move")
            != cell["max_values_per_move"]
            or certificate.get("candidate_solve_cap")
            != cell["max_candidate_solves"]
            or certificate.get("evidence_eligible") is not False
            or certificate.get("all_tree_local_optimality_claimed")
            is not False
            or certificate.get("all_pair_local_optimality_claimed")
            is not False
            or certificate.get("global_joint_optimality_claimed")
            is not False
            or stages[STAGE_ORDER[3]] != "passed"
        ):
            raise PrimaryShamOutcomeError(
                "resume certificate/optimizer binding is inconsistent"
            )
    elif stages[STAGE_ORDER[3]] == "passed":
        raise PrimaryShamOutcomeError(
            "resume certifier passed without a certificate"
        )

    if device is None:
        if stages[STAGE_ORDER[4]] == "passed":
            raise PrimaryShamOutcomeError(
                "resume lowering passed without a device schedule"
            )
    else:
        if type(device) is not dict:
            raise PrimaryShamOutcomeError(
                "resume device record must be an object"
            )
        device_schedule = device.get("device_schedule")
        provenance = {
            item.get("name"): item.get("sha256")
            for item in device_schedule.get("provenance_digests", [])
            if type(item) is dict
        } if type(device_schedule) is dict else {}
        expected_provenance = {
            "execution-source-closure": execution_closure["closure_sha256"],
            "optimizer-result": optimizer.get("result_sha256")
            if optimizer is not None
            else None,
            "primary-sham-plan-cell": cell["plan_cell_sha256"],
        }
        if (
            type(device_schedule) is not dict

            or device.get("device_schedule_sha256")
            != sha256_record(device_schedule)
            or device_schedule.get("logical_schedule_sha256")
            != outcome["final_schedule_sha256"]
            or device_schedule.get("workload_sha256")
            != cell["workload_sha256"]
            or provenance != expected_provenance
            or device.get("support_scope")
            != synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
            or device.get("support_nonclaims")
            != list(
                synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS
            )
            or stages[STAGE_ORDER[4]] != "passed"
        ):
            raise PrimaryShamOutcomeError(
                "resume device/upstream binding is inconsistent"
            )
        report = device.get("verification_report")
        if report is None:
            if stages[STAGE_ORDER[5]] == "passed":
                raise PrimaryShamOutcomeError(
                    "resume device verification passed without a report"
                )
        elif (
            type(report) is not dict
            or report.get("scope")
            != synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
            or report.get("device_schedule_sha256")
            != device.get("device_schedule_sha256")
            or report.get("logical_schedule_sha256")
            != outcome["final_schedule_sha256"]
            or report.get("compiler_receipt_verified") is not False
            or report.get("image_binding_verified") is not False
            or report.get("simulator_launch_eligible") is not False
            or report.get("nonclaims") != list(DEVICE_NONCLAIMS)
            or stages[STAGE_ORDER[5]] != "passed"
        ):
            raise PrimaryShamOutcomeError(
                "resume synthetic verification binding is inconsistent"
            )
    return envelope
def _publish_or_resume(
    path: Path,
    data: bytes,
    *,
    cell: Mapping[str, Any],
    plan_sha256: str,
    execution_closure: Mapping[str, Any],
) -> str:
    if path.exists() or path.is_symlink():
        if path.is_symlink() or not path.is_file():
            raise PrimaryShamOutcomeError("resume target is not a regular file")
        existing = _read_regular(path)
        _validate_resume(
            existing,
            cell=cell,
            plan_sha256=plan_sha256,
            execution_closure=execution_closure,
        )
        if existing != data:
            raise PrimaryShamOutcomeError(
                "existing valid self-hashed shard differs byte-for-byte "
                "from the freshly replayed outcome"
            )
        return "resumed"
    parent = path.parent.resolve(strict=True)
    target = parent / path.name
    stage: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=parent,
            prefix=f".{path.name}.",
            suffix=".stage",
            delete=False,
        ) as handle:
            stage = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(stage, target)
        if os.name == "posix":
            directory_fd = os.open(
                parent,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
            )
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    except Exception as error:
        raise PrimaryShamOutcomeError(
            f"no-clobber shard publication failed: {error}"
        ) from error
    finally:
        if stage is not None and stage.exists():
            stage.unlink()
    return "written"


def run_ordinals(
    envelope: Mapping[str, Any],
    plan: Mapping[str, Any],
    ordinals: Sequence[int],
    *,
    output_dir: Path,
) -> list[dict[str, Any]]:
    """Run at most 16 exact cells and atomically publish immutable shards."""

    if (
        type(ordinals) not in {tuple, list}
        or not ordinals
        or len(ordinals) > MAX_CELLS_PER_INVOCATION
        or any(type(item) is not int for item in ordinals)
        or tuple(ordinals) != tuple(sorted(set(ordinals)))
        or min(ordinals) < 0
        or max(ordinals) >= PLAN_CELL_COUNT
    ):
        raise PrimaryShamOutcomeError(
            "ordinals must be 1-16 unique increasing values within 0..559"
        )
    output_dir.mkdir(parents=True, exist_ok=True)
    if output_dir.is_symlink() or not output_dir.is_dir():
        raise PrimaryShamOutcomeError(
            "output directory is not a regular directory"
        )
    execution_closure, source_snapshot = snapshot_execution_sources()
    manifest = envelope["manifest"]
    cells = plan["cells"]
    summaries = []
    for ordinal in ordinals:
        cell = cells[ordinal]
        path = output_dir / f"outcome-{ordinal:04d}.json"
        _assert_execution_context_unchanged(
            source_snapshot,
            execution_closure["runtime_environment"],
        )
        outcome = _execute_cell(
            manifest,
            cell,
            execution_closure,
        )
        _assert_execution_context_unchanged(
            source_snapshot,
            execution_closure["runtime_environment"],
        )
        shard = _shard_envelope(
            manifest=manifest,
            plan_sha256=plan["plan_sha256"],
            cell=cell,
            execution_closure=execution_closure,
            outcome=outcome,
        )
        data = canonical_json_bytes(shard) + b"\n"
        if len(data) > MAX_JSON_BYTES:
            raise PrimaryShamOutcomeError(
                "outcome shard exceeds the publication byte limit"
            )
        publication = _publish_or_resume(
            path,
            data,
            cell=cell,
            plan_sha256=plan["plan_sha256"],
            execution_closure=execution_closure,
        )
        summaries.append(
            {
                "ordinal": ordinal,
                "outcome_status": outcome["status"],
                "path": str(path),
                "publication": publication,
                "record_sha256": shard["record_sha256"],
            }
        )
    return summaries


def _select_ordinals(
    arguments: argparse.Namespace,
    plan: Mapping[str, Any],
) -> tuple[int, ...]:
    if arguments.benchmark:
        if (
            arguments.ordinal is not None
            or arguments.start_ordinal is not None
            or arguments.end_ordinal is not None
        ):
            raise PrimaryShamOutcomeError(
                "--benchmark cannot be combined with ordinal selectors"
            )
        return tuple(plan["sentinel_ordinals"])
    if arguments.ordinal is not None:
        if (
            arguments.start_ordinal is not None
            or arguments.end_ordinal is not None
        ):
            raise PrimaryShamOutcomeError(
                "--ordinal cannot be combined with a range"
            )
        return (arguments.ordinal,)
    if (
        arguments.start_ordinal is None
        or arguments.end_ordinal is None
    ):
        raise PrimaryShamOutcomeError(
            "run requires --ordinal, a complete bounded range, or --benchmark"
        )
    if arguments.end_ordinal < arguments.start_ordinal:
        raise PrimaryShamOutcomeError("ordinal range is reversed")
    return tuple(
        range(arguments.start_ordinal, arguments.end_ordinal + 1)
    )


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Plan or execute bounded local synthetic Experiment017 "
            "primary-sham outcome shards."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "plan",
        help="verify the bundle and print the dry 560-cell plan summary",
    )
    run = subparsers.add_parser(
        "run",
        help="execute one cell or a bounded range (never the full plan)",
    )
    run.add_argument("--output-dir", required=True, type=Path)
    run.add_argument("--ordinal", type=int)
    run.add_argument("--start-ordinal", type=int)
    run.add_argument("--end-ordinal", type=int)
    run.add_argument(
        "--benchmark",
        action="store_true",
        help=(
            "run only the eight frozen preregistered sentinels and print "
            "administrative host elapsed time"
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        envelope = load_sealed_manifest()
        plan = build_execution_plan(envelope)
        if arguments.command == "plan":
            summary = {
                "analysis_custody_file_sha256": ANALYSIS_CUSTODY_FILE_SHA256,
                "analysis_plan_file_sha256": ANALYSIS_PLAN_FILE_SHA256,
                "execution_policy_file_sha256": (
                    EXECUTION_POLICY_FILE_SHA256
                ),
                "cell_count": plan["cell_count"],
                "claim_boundary": CLAIM_BOUNDARY,
                "formal_cost_ceiling": plan["formal_cost_ceiling"],
                "manifest_sha256": MANIFEST_SHA256,
                "ordering": plan["ordering"],
                "plan_sha256": plan["plan_sha256"],
                "sentinel_ordinals": plan["sentinel_ordinals"],
                "sentinel_plan_file_sha256": SENTINEL_PLAN_FILE_SHA256,
                "status": "dry-plan-verified",
            }
            sys.stdout.write(canonical_json_bytes(summary).decode("ascii"))
            return 0
        ordinals = _select_ordinals(arguments, plan)
        started = time.monotonic()
        summaries = run_ordinals(
            envelope,
            plan,
            ordinals,
            output_dir=arguments.output_dir,
        )
        response = {
            "administrative_host_elapsed_seconds": (
                format(time.monotonic() - started, ".6f")
            ),
            "administrative_timing_is_not_scientific_performance": True,
            "claim_boundary": CLAIM_BOUNDARY,
            "shards": summaries,
            "status": "completed-bounded-run",
        }
        sys.stdout.write(canonical_json_bytes(response).decode("ascii"))
        return 0
    except (
        OSError,
        PrimaryShamOutcomeError,
        subprocess.SubprocessError,
    ) as error:
        sys.stderr.write(f"primary-sham outcome runner failed: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
