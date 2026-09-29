"""Build the prospective Experiment016 D0R1 compiler-observation contract.

The contract freezes literal commit A and its annotated compatibility tag.
It defines commit B structurally to avoid a self-hash cycle: B is a clean
direct child of A whose A..B diff adds exactly the contract, manifest, and
four successful generic-compatibility evidence files.

This builder performs only bounded file reads and a closed set of read-only
Git queries.  It has no compiler, SDK runtime, simulator, WSE, network, or Git
mutation path.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Final

SCHEMA: Final = "waferqeq.exp016.d0r1-compiler-observation-contract.v1"
VERSION: Final = 1
STATE: Final = "prospectively-frozen-after-generic-compatibility-run-001"

REMOTE_REPOSITORY_ROOT: Final = "/home/ubuntu/wafer-qeq-d0r1-source-v1"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
EXPECTED_BRANCH: Final = "agent/private-d0r1-exp016-source-v1"
EXPECTED_SOURCE_TAG: Final = "private-d0r1-exp016-source-v1"
EXPECTED_QUALIFICATION_TAG: Final = "private-d0r1-exp016-qualified-v1"
EXPECTED_COMPATIBILITY_TAG: Final = "private-d0r1-exp016-compat-source-v1"
HISTORICAL_TAGS: Final = (
    "private-d0-exp016-qualified-v3",
    "private-d0-exp016-source-v3",
)
TAGGER_IDENTITY: Final = "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>"
SOURCE_TAG_NARRATIVE: Final = "WaferQEq Experiment016 D0R1 source v1."
SOURCE_TAG_FIELD_ORDER: Final = (
    "d0r1-source-pretag-status",
    "source-tag-commit",
    "source-tag-tree",
    "compatibility-tag-object",
    "compatibility-tag-commit",
    "compatibility-tag-tree",
    "contract-sha256",
    "source-manifest-sha256",
    "protocol-sha256",
    "generic-compat-receipt-sha256",
    "generic-compat-sidecar-sha256",
    "generic-compat-live-verification-sha256",
    "generic-compat-closure-record-sha256",
    "pretag-run-id",
    "pretag-run-attempt",
    "designated-replica",
    "pretag-designated-receipt-sha256",
    "pretag-designated-outer-result-sha256",
    *(
        f"pretag-artifact-replica-{replica}-{field}"
        for replica in (1, 2, 3)
        for field in ("id", "name", "digest", "size-bytes")
    ),
)
SOURCE_ARTIFACT_NAME_TEMPLATE: Final = (
    "exp016-d0r1-source-v1-pretag-replica-<replica>-<commit-b>-<pretag-run-id>-1"
)
QUALIFICATION_TAG_NARRATIVE: Final = (
    "WaferQEq Experiment016 D0R1 source v1 tagged qualification."
)
QUALIFICATION_TAG_FIELD_ORDER: Final = (
    "d0r1-source-tagged-status",
    "source-tag-object",
    "source-tag-commit",
    "source-tag-tree",
    "tagged-source-receipt-sha256",
    "tagged-source-outer-result-sha256",
    "tagged-run-id",
    "tagged-run-attempt",
    "tagged-job-id",
    "tagged-artifact-id",
    "tagged-artifact-name",
    "tagged-artifact-digest",
    "tagged-artifact-size-bytes",
)
QUALIFICATION_ARTIFACT_NAME_TEMPLATE: Final = (
    "exp016-d0r1-source-v1-<commit-b>-<tagged-run-id>-1"
)

OWNER: Final = {
    "email": "ebasaran21@ku.edu.tr",
    "github": "eyupbasaran",
    "name": "Ey\u00fcp Ba\u015faran",
}
LICENSE_PATH: Final = "LICENSE"
LICENSE_IDENTIFIER: Final = "Apache-2.0"
LICENSE_SHA256: Final = (
    "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
)

CONTRACT_PATH: Final = (
    "provenance/d0r1/exp016-d0r1-compiler-observation-contract-v1.json"
)
MANIFEST_PATH: Final = "provenance/d0r1/exp016-d0r1-source-manifest-v1.jsonl"
MANIFEST_TOOL_PATH: Final = "tools/build_exp016_g1_source_manifest.py"
PROTOCOL_PATH: Final = (
    "experiments/016_generic_csl_backend/"
    "D0R1_COMPILER_OBSERVATION_PROTOCOL_2026-07-30.md"
)
GENERIC_EVIDENCE_PATHS: Final = {
    "closure_record": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-record-v1.json"),
    "receipt": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.json"),
    "receipt_sidecar": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.sha256"),
    "same_host_verification": (
        "provenance/d0r1/exp016-d0r1-compat-v1-run-001-live-verification.json"
    ),
}
EXACT_A_TO_B_ADD_ONLY_ALLOWLIST: Final = tuple(
    sorted({CONTRACT_PATH, MANIFEST_PATH, *GENERIC_EVIDENCE_PATHS.values()})
)
COMMIT_B_POLICY: Final = {
    "clean_head": True,
    "direct_child_of_commit_a": True,
    "identity_source": "realized-by-pretag-receipts-and-annotated-source-tag",
    "literal_self_reference_forbidden": True,
}

CONTROL_PATHS: Final = {
    "compat_closure_record_builder": (
        "tools/build_exp016_d0r1_compat_closure_record.py"
    ),
    "compat_closure_record_builder_test": (
        "tests/test_experiment016_d0r1_compat_closure_record_builder.py"
    ),
    "compiler_fact_parser": (
        "experiments/016_generic_csl_backend/compiler_facts_v2.py"
    ),
    "compiler_fact_parser_test": ("tests/test_experiment016_compiler_facts_v2.py"),
    "contract_builder": "tools/build_exp016_d0r1_contract.py",
    "contract_builder_test": "tests/test_experiment016_d0r1_contract_builder.py",
    "g1l_collector": "tools/run_exp016_g1l_host_qualification.py",
    "g1l_contract": "experiments/016_generic_csl_backend/g1l_contract.py",
    "g1l_contract_test": "tests/test_experiment016_g1l_contract.py",
    "g1l_frozen_contract": ("provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"),
    "g1l_receipt_verifier_test": ("tests/test_experiment016_g1l_receipt_verifier.py"),
    "g1l_verifier": "tools/verify_exp016_g1l_host_qualification_receipt.py",
    "g1l_version_probe_test": "tests/test_experiment016_g1l_version_probe.py",
    "generic_compatibility_layout": (
        "experiments/016_generic_csl_backend/d0r1_compat_v1/layout.csl"
    ),
    "generic_compatibility_pe_program": (
        "experiments/016_generic_csl_backend/d0r1_compat_v1/pe_program.csl"
    ),
    "generic_compatibility_plan": (
        "provenance/d0r1/exp016-d0r1-generic-compat-probe-plan-v1.json"
    ),
    "generic_compatibility_readme": (
        "experiments/016_generic_csl_backend/d0r1_compat_v1/README.md"
    ),
    "generic_compatibility_runner": ("tools/run_exp016_d0r1_generic_compat_probe.py"),
    "generic_compatibility_runner_test": (
        "tests/test_experiment016_d0r1_generic_compat_probe.py"
    ),
    "generic_compatibility_verifier": (
        "tools/verify_exp016_d0r1_generic_compat_receipt.py"
    ),
    "generic_compatibility_verifier_test": (
        "tests/test_experiment016_d0r1_generic_compat_verifier.py"
    ),
    "outcome_aware_importer": (
        "experiments/016_generic_csl_backend/observe_compile_v3.py"
    ),
    "outcome_aware_importer_test": ("tests/test_experiment016_observe_compile_v3.py"),
    "pretag_workflow": ".github/workflows/exp016-d0r1-source-v1-pretag.yml",
    "source_controls_test": "tests/test_experiment016_d0r1_source_controls.py",
    "source_gate": "tools/run_exp016_d0r1_source_gate.py",
    "source_gate_test": "tests/test_experiment016_d0r1_source_gate.py",
    "source_manifest_builder": MANIFEST_TOOL_PATH,
    "source_receipt_verifier": "tools/verify_exp016_d0r1_source_receipt.py",
    "tagged_workflow": ".github/workflows/exp016-d0r1-source-v1.yml",
    "target_contract_module": ("experiments/016_generic_csl_backend/d0r1_contract.py"),
    "target_contract_test": "tests/test_experiment016_d0r1_contract.py",
    "target_runner": "tools/run_exp016_d0r1_compiler_observation.py",
    "target_runner_test": "tests/test_experiment016_d0r1_runner.py",
    "target_verifier": ("tools/verify_exp016_d0r1_compiler_observation_receipt.py"),
    "target_verifier_test": ("tests/test_experiment016_d0r1_receipt_verifier.py"),
    "version_probe": "tools/exp016_cslc_version_probe_v1",
    "worker": "experiments/016_generic_csl_backend/compile_development.py",
    "worker_test": "tests/test_experiment016_compile_development.py",
}
QUALIFIED_G1L_CONTROL_IDENTITIES: Final = {
    "g1l_collector": {
        "mode_octal": "0644",
        "path": CONTROL_PATHS["g1l_collector"],
        "sha256": ("b60974a28e00df84b4a9a8089067a26055e7f04010ee6a71aba861fc7a531d22"),
        "size_bytes": 102_635,
    },
    "g1l_contract": {
        "mode_octal": "0644",
        "path": CONTROL_PATHS["g1l_contract"],
        "sha256": ("77d83ad74778b3628c103fe8f2a370ff28033cc53950ee209cc1bb5d26bcb9b8"),
        "size_bytes": 54_647,
    },
    "g1l_frozen_contract": {
        "mode_octal": "0644",
        "path": CONTROL_PATHS["g1l_frozen_contract"],
        "sha256": ("ec8d56f9ac989e5267ce7a3032edd127b4276517f367a36bd4ccfbac476ca5ea"),
        "size_bytes": 19_185,
    },
    "g1l_verifier": {
        "mode_octal": "0644",
        "path": CONTROL_PATHS["g1l_verifier"],
        "sha256": ("83c277dd628a3547b0eb0e2bafd833fece9b9f043f4a30af77725966807b9121"),
        "size_bytes": 93_813,
    },
}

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
NONAUTHORITY: Final = {name: False for name in AUTHORITY}

GENERIC_RECEIPT_SCHEMA: Final = "waferqeq.exp016.d0r1-generic-compatibility-receipt.v1"
GENERIC_VERIFICATION_SCHEMA: Final = (
    "waferqeq.exp016.d0r1-generic-compatibility-verification.v1"
)
GENERIC_CLOSURE_SCHEMA: Final = (
    "waferqeq.experiment016.d0r1-generic-compatibility-closure.v1"
)

EVIDENCE_ROOT: Final = "/home/ubuntu/wafer-qeq-evidence/exp016-d0r1"
RUN_NAME: Final = "run-001"
CAMPAIGN_ROOT: Final = f"{EVIDENCE_ROOT}/{RUN_NAME}"
ENVIRONMENT_LITERAL: Final = {
    "APPTAINER_CACHEDIR": f"{CAMPAIGN_ROOT}/apptainer-cache",
    "APPTAINER_TMPDIR": f"{CAMPAIGN_ROOT}/apptainer-tmp",
    "CEREBRAS_INSTALL_PATH": "/home/ubuntu/software/cerebras/sdk/cs_sdk",
    "HOME": f"{CAMPAIGN_ROOT}/home",
    "LANG": "C",
    "LC_ALL": "C",
    "PATH": "/home/ubuntu/software/cerebras/sdk/cs_sdk:/usr/bin:/bin",
    "PYTHONHASHSEED": "0",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONIOENCODING": "utf-8",
    "PYTHONNOUSERSITE": "1",
    "PYTHONPATH": REMOTE_REPOSITORY_ROOT,
    "PYTHONUTF8": "1",
    "TMPDIR": f"{CAMPAIGN_ROOT}/tmp",
    "TZ": "UTC",
}
SHARED_LOCK_PATH: Final = "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
ATTEMPT_CLAIM_NAME: Final = "attempt.claim"
ATTEMPT_CLAIM_BYTES: Final = b"waferqeq-exp016-d0r1-attempt-v1 run-001\n"

SDK_ROOT: Final = "/home/ubuntu/software/cerebras/sdk/cs_sdk"
CSLC_PATH: Final = f"{SDK_ROOT}/cslc"
SDK_SIF_PATH: Final = f"{SDK_ROOT}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
APPTAINER_PATH: Final = "/usr/bin/apptainer"
CSLC_SHA256: Final = "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
SDK_SIF_SHA256: Final = (
    "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
)
APPTAINER_SHA256: Final = (
    "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"
)
VERSION_PROBE_SHA256: Final = (
    "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"
)
EXPECTED_VERSION_STDOUT: Final = "CSL version 2.10 (Cerebras SDK)\n"
COMPILE_ARGV: Final = [
    "cslc",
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

EXPECTED_HOST: Final = {
    "architecture": "x86_64",
    "hostname": "ip-172-31-47-234",
    "os_id": "ubuntu",
    "os_release_sha256": (
        "01af466feb100306498c86aa6bad1815e33036019aa34d4362c20f374ea5c829"
    ),
    "os_version_id": "24.04",
    "python": "CPython 3.12.3",
    "python_executable": "/usr/bin/python3.12",
    "uid": 1000,
}

G1L_RECEIPT_PATH: Final = (
    "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001/exp016-g1l-receipt.json"
)
G1L_SIDECAR_PATH: Final = (
    "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001/exp016-g1l-receipt.sha256"
)
G1L_CLAIM_PATH: Final = (
    "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001/attempt.claim"
)
G1L_RECEIPT_SHA256: Final = (
    "1afd36e4d288c6c00aaf655ee317ba7961f31cedd4418544f899e273855dfdc9"
)
G1L_SIDECAR_SHA256: Final = (
    "1da73635d8f10e07abcca6725f5d7f755c2a01cb29a09033ada68db8b207aba8"
)
G1L_CLAIM_SHA256: Final = (
    "3758259dfe2c8204d151ba2bb69b594131e753266c6f79a5caca3e0e31a22da6"
)
G1L_LIVE_VERIFICATION_SHA256: Final = (
    "e54f632b5573a64247c8fdba9bb691ba7f6a1d902142a1eddd10ff39b2cd09ae"
)

MAX_CONTRACT_BYTES: Final = 4 * 1024 * 1024
MAX_MANIFEST_BYTES: Final = 4 * 1024 * 1024
MAX_BOUND_FILE_BYTES: Final = 128 * 1024 * 1024
MAX_GENERIC_RECEIPT_BYTES: Final = 64 * 1024 * 1024
MAX_GIT_OUTPUT_BYTES: Final = 4 * 1024 * 1024
HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")
CONTROL_ROLE: Final = re.compile(r"[a-z][a-z0-9_]*")


class ContractBuildError(ValueError):
    """The exact D0R1 contract cannot be built from the supplied closure."""


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ContractBuildError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_constant(_value: str) -> None:
    raise ContractBuildError("non-finite JSON number")


def _reject_float(_value: str) -> None:
    raise ContractBuildError("floating-point JSON is forbidden")


def parse_canonical_json(payload: bytes, *, context: str) -> dict[str, object]:
    if not payload:
        raise ContractBuildError(f"{context} is empty")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise ContractBuildError(f"{context} is not ASCII") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except (json.JSONDecodeError, RecursionError) as error:
        raise ContractBuildError(f"{context} is not strict JSON") from error
    if type(value) is not dict:
        raise ContractBuildError(f"{context} root is not an object")
    if payload != canonical_json_bytes(value) + b"\n":
        raise ContractBuildError(f"{context} is not canonical ASCII JSON plus one LF")
    return value


def _snapshot(info: os.stat_result) -> tuple[int, int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        stat.S_IFMT(info.st_mode),
        stat.S_IMODE(info.st_mode),
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _read_stable_regular(
    path: Path,
    *,
    maximum: int,
    context: str,
) -> tuple[bytes, dict[str, object], tuple[int, int, int, int, int, int, int]]:
    try:
        before = path.lstat()
    except OSError as error:
        raise ContractBuildError(f"{context} is unavailable") from error
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        raise ContractBuildError(f"{context} is not a direct regular file")
    if before.st_nlink != 1:
        raise ContractBuildError(f"{context} is hard-linked")
    if before.st_size < 0 or before.st_size > maximum:
        raise ContractBuildError(f"{context} exceeds its byte bound")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptor: int | None = None
    try:
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        if (
            _snapshot(opened) != _snapshot(before)
            or not stat.S_ISREG(opened.st_mode)
            or opened.st_nlink != 1
        ):
            raise ContractBuildError(f"{context} identity changed before open")
        chunks: list[bytes] = []
        remaining = before.st_size
        while remaining:
            chunk = os.read(descriptor, min(1024 * 1024, remaining))
            if not chunk:
                raise ContractBuildError(f"{context} was truncated while read")
            chunks.append(chunk)
            remaining -= len(chunk)
        if os.read(descriptor, 1):
            raise ContractBuildError(f"{context} grew while read")
        after_open = os.fstat(descriptor)
    except ContractBuildError:
        raise
    except OSError as error:
        raise ContractBuildError(f"{context} cannot be read") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
    try:
        after_path = path.lstat()
    except OSError as error:
        raise ContractBuildError(f"{context} disappeared") from error
    fingerprint = _snapshot(before)
    if _snapshot(after_open) != fingerprint or _snapshot(after_path) != fingerprint:
        raise ContractBuildError(f"{context} changed while read")
    payload = b"".join(chunks)
    if len(payload) != before.st_size:
        raise ContractBuildError(f"{context} size changed while read")
    identity = {
        "mode_octal": f"{stat.S_IMODE(before.st_mode):04o}",
        "path": str(path),
        "resolved_path": str(path.resolve(strict=True)),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }
    return payload, identity, fingerprint


def _safe_relative(value: str) -> str:
    if not value or "\\" in value or "\x00" in value:
        raise ContractBuildError("relative path is unsafe")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or path.as_posix() != value
        or value in {".", ".."}
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise ContractBuildError("relative path is unsafe")
    return value


def _workspace_path(workspace: Path, relative: str) -> Path:
    relative = _safe_relative(relative)
    path = workspace / Path(*PurePosixPath(relative).parts)
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError) as error:
        raise ContractBuildError(
            f"workspace file is unavailable: {relative}"
        ) from error
    if resolved != path:
        raise ContractBuildError(f"workspace file traverses a link: {relative}")
    return path


GitText = Callable[..., str]
RefExists = Callable[[str], bool]


def _run_git(workspace: Path, *arguments: str) -> subprocess.CompletedProcess[bytes]:
    try:
        completed = subprocess.run(
            ("git", *arguments),
            cwd=workspace,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=False,
            shell=False,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ContractBuildError("read-only Git query failed") from error
    if len(completed.stdout) > MAX_GIT_OUTPUT_BYTES or len(completed.stderr) > 4096:
        raise ContractBuildError("read-only Git output exceeds its bound")
    return completed


def _git_text(workspace: Path, *arguments: str) -> str:
    completed = _run_git(workspace, *arguments)
    if completed.returncode != 0 or completed.stderr or b"\r" in completed.stdout:
        raise ContractBuildError("read-only Git query was rejected")
    try:
        return completed.stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ContractBuildError("read-only Git output is not UTF-8") from error


def _git_ref_exists(workspace: Path, ref: str) -> bool:
    completed = _run_git(workspace, "show-ref", "--verify", "--quiet", ref)
    if completed.stderr or completed.stdout or completed.returncode not in {0, 1}:
        raise ContractBuildError("read-only Git ref query was rejected")
    return completed.returncode == 0


def _git_id(value: str, *, context: str) -> str:
    if HEX40.fullmatch(value) is None:
        raise ContractBuildError(f"{context} is not a Git object ID")
    return value


def _tag_identity(
    tag: str,
    *,
    git_text: GitText,
) -> dict[str, str]:
    ref = f"refs/tags/{tag}"
    if git_text("cat-file", "-t", ref) != "tag\n":
        raise ContractBuildError(f"tag is not annotated: {tag}")
    return {
        "commit": _git_id(
            git_text("rev-parse", f"{tag}^{{commit}}").strip(),
            context=f"{tag} commit",
        ),
        "tag": tag,
        "tag_object": _git_id(
            git_text("rev-parse", ref).strip(),
            context=f"{tag} object",
        ),
        "tree": _git_id(
            git_text("rev-parse", f"{tag}^{{tree}}").strip(),
            context=f"{tag} tree",
        ),
    }


def collect_git_custody(
    workspace: Path,
    *,
    _git_text_override: GitText | None = None,
    _ref_exists_override: RefExists | None = None,
) -> dict[str, object]:
    """Collect the closed, read-only commit-A/tag state."""

    if _git_text_override is None:

        def git_text(*arguments: str) -> str:
            return _git_text(workspace, *arguments)

    else:
        git_text = _git_text_override
    if _ref_exists_override is None:

        def ref_exists(ref: str) -> bool:
            return _git_ref_exists(workspace, ref)

    else:
        ref_exists = _ref_exists_override

    commit_a = _git_id(
        git_text("rev-parse", "--verify", "HEAD").strip(),
        context="commit A",
    )
    tree_a = _git_id(
        git_text("rev-parse", "HEAD^{tree}").strip(),
        context="tree A",
    )
    if git_text("rev-parse", "--abbrev-ref", "HEAD") != "HEAD\n":
        raise ContractBuildError("contract builder requires detached commit A")
    if git_text("remote", "get-url", "origin").strip() != EXPECTED_ORIGIN:
        raise ContractBuildError("Git origin differs")
    if git_text("tag", "--points-at", "HEAD").splitlines() != [
        EXPECTED_COMPATIBILITY_TAG
    ]:
        raise ContractBuildError("commit A exact tag set differs")

    _require_untracked_paths(
        git_text=git_text,
        paths=set(GENERIC_EVIDENCE_PATHS.values()),
        context="commit A exact four-file generic closure",
    )
    for ref in (
        f"refs/tags/{EXPECTED_SOURCE_TAG}",
        f"refs/tags/{EXPECTED_QUALIFICATION_TAG}",
    ):
        if ref_exists(ref):
            raise ContractBuildError("future D0R1 tag already exists")

    compatibility = _tag_identity(
        EXPECTED_COMPATIBILITY_TAG,
        git_text=git_text,
    )
    if compatibility["commit"] != commit_a or compatibility["tree"] != tree_a:
        raise ContractBuildError("compatibility tag is not pinned to commit A")
    historical = [_tag_identity(tag, git_text=git_text) for tag in HISTORICAL_TAGS]
    return {
        "commit_a": commit_a,
        "compatibility_tag_object": compatibility["tag_object"],
        "historical_tags": historical,
        "tree_a": tree_a,
    }


def _git_mode(
    relative: str,
    *,
    git_text: GitText,
) -> str:
    raw = git_text("ls-tree", "HEAD", "--", relative)
    if not raw.endswith(f"\t{relative}\n"):
        raise ContractBuildError(f"Git tree does not bind control: {relative}")
    prefix, _tab, recorded_path = raw.rstrip("\n").partition("\t")
    parts = prefix.split()
    if (
        recorded_path != relative
        or len(parts) != 3
        or parts[1] != "blob"
        or parts[0] not in {"100644", "100755"}
        or HEX40.fullmatch(parts[2]) is None
    ):
        raise ContractBuildError(f"Git tree control entry differs: {relative}")
    return parts[0]


def require_filesystem_git_mode(
    *,
    relative: str,
    observed_mode: str,
    git_mode: str,
    platform_name: str = os.name,
) -> str:
    """Cross-check checkout permissions; never normalize an unsafe mismatch."""

    expected = {"100644": "0644", "100755": "0755"}.get(git_mode)
    if expected is None:
        raise ContractBuildError(f"unsupported Git mode for {relative}")
    if platform_name != "posix":
        if git_mode == "100755":
            raise ContractBuildError(
                "non-POSIX checkout cannot authenticate executable Git mode "
                f"for {relative}; build on the frozen Linux checkout"
            )
        return expected
    if observed_mode != expected:
        raise ContractBuildError(
            f"filesystem/Git mode mismatch for {relative}: "
            f"{observed_mode} != {expected}"
        )
    return expected


def _file_binding(
    workspace: Path,
    relative: str,
    *,
    git_text: GitText,
    maximum: int = MAX_BOUND_FILE_BYTES,
) -> dict[str, object]:
    path = _workspace_path(workspace, relative)
    payload, identity, _fingerprint = _read_stable_regular(
        path,
        maximum=maximum,
        context=f"bound file {relative}",
    )
    expected_mode = require_filesystem_git_mode(
        relative=relative,
        observed_mode=str(identity["mode_octal"]),
        git_mode=_git_mode(relative, git_text=git_text),
    )
    return {
        "mode_octal": expected_mode,
        "path": relative,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _evidence_binding(
    workspace: Path,
    relative: str,
    *,
    maximum: int,
) -> tuple[bytes, dict[str, object]]:
    path = _workspace_path(workspace, relative)
    payload, identity, _fingerprint = _read_stable_regular(
        path,
        maximum=maximum,
        context=f"generic evidence {relative}",
    )
    mode = str(identity["mode_octal"])
    if os.name == "posix" and mode != "0644":
        raise ContractBuildError(f"generic evidence mode differs: {relative}")
    return payload, {
        "mode_octal": "0644",
        "path": relative,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _require_keys(
    value: object,
    expected: set[str],
    *,
    context: str,
) -> dict[str, object]:
    if type(value) is not dict or set(value) != expected:
        raise ContractBuildError(f"{context} fields differ")
    return value


def _validate_generic_evidence(
    workspace: Path,
    *,
    commit_a: str,
    tree_a: str,
    compatibility_tag_object: str,
) -> dict[str, dict[str, object]]:
    receipt_raw, receipt_binding = _evidence_binding(
        workspace,
        GENERIC_EVIDENCE_PATHS["receipt"],
        maximum=MAX_GENERIC_RECEIPT_BYTES,
    )
    sidecar_raw, sidecar_binding = _evidence_binding(
        workspace,
        GENERIC_EVIDENCE_PATHS["receipt_sidecar"],
        maximum=4096,
    )
    verification_raw, verification_binding = _evidence_binding(
        workspace,
        GENERIC_EVIDENCE_PATHS["same_host_verification"],
        maximum=1024 * 1024,
    )
    closure_raw, closure_binding = _evidence_binding(
        workspace,
        GENERIC_EVIDENCE_PATHS["closure_record"],
        maximum=1024 * 1024,
    )
    receipt = parse_canonical_json(receipt_raw, context="generic receipt")
    verification = parse_canonical_json(
        verification_raw,
        context="generic same-host verification",
    )
    closure = parse_canonical_json(closure_raw, context="generic closure")
    expected_sidecar = (
        f"{receipt_binding['sha256']}  exp016-d0r1-generic-compat-receipt.json\n"
    ).encode("ascii")
    if sidecar_raw != expected_sidecar:
        raise ContractBuildError("generic receipt sidecar differs")
    if (
        receipt.get("schema") != GENERIC_RECEIPT_SCHEMA
        or receipt.get("version") != 1
        or receipt.get("authority") != NONAUTHORITY
        or receipt.get("errors") != []
    ):
        raise ContractBuildError("generic receipt root differs")
    outcome = _require_keys(
        receipt.get("outcome"),
        {
            "advances_to_d0r1_target_compile",
            "compatibility_established",
            "interpretation",
            "reason_codes",
            "status",
        },
        context="generic outcome",
    )
    if (
        outcome["status"] != "generic-toolchain-syntax-compatible"
        or outcome["compatibility_established"] is not True
        or outcome["advances_to_d0r1_target_compile"] is not False
        or outcome["reason_codes"] != []
    ):
        raise ContractBuildError("generic compatibility was not established")
    generic_git = receipt.get("git")
    if (
        type(generic_git) is not dict
        or generic_git.get("commit") != commit_a
        or generic_git.get("tree") != tree_a
        or generic_git.get("tag") != EXPECTED_COMPATIBILITY_TAG
        or generic_git.get("tag_object") != compatibility_tag_object
        or generic_git.get("origin") != EXPECTED_ORIGIN
        or generic_git.get("detached_head") is not True
        or generic_git.get("worktree_clean") is not True
        or generic_git.get("exact_head_tags") != [EXPECTED_COMPATIBILITY_TAG]
    ):
        raise ContractBuildError("generic receipt Git custody differs")

    expected_verification = {
        "advances_to_d0r1_target_compile": False,
        "authority": NONAUTHORITY,
        "compatibility_established": True,
        "offline_nonadvancing": False,
        "receipt_sha256": receipt_binding["sha256"],
        "same_host_checks_performed": True,
        "same_host_relevant_processes": [],
        "schema": GENERIC_VERIFICATION_SCHEMA,
        "sidecar_sha256": sidecar_binding["sha256"],
        "status": "verified-generic-toolchain-syntax-compatible",
        "version": 1,
    }
    if verification != expected_verification:
        raise ContractBuildError("generic same-host verification differs")
    expected_closure = {
        "authority": NONAUTHORITY,
        "commit_a": commit_a,
        "compatibility_established": True,
        "compatibility_tag": EXPECTED_COMPATIBILITY_TAG,
        "compatibility_tag_object": compatibility_tag_object,
        "receipt_sha256": receipt_binding["sha256"],
        "receipt_sidecar_sha256": sidecar_binding["sha256"],
        "same_host_checks_performed": True,
        "same_host_verification_sha256": verification_binding["sha256"],
        "schema": GENERIC_CLOSURE_SCHEMA,
        "tree_a": tree_a,
        "version": 1,
    }
    if closure != expected_closure:
        raise ContractBuildError("generic closure cross-binding differs")
    return {
        "closure_record": closure_binding,
        "receipt": receipt_binding,
        "receipt_sidecar": sidecar_binding,
        "same_host_verification": verification_binding,
    }


def _load_manifest_module(workspace: Path) -> ModuleType:
    path = _workspace_path(workspace, MANIFEST_TOOL_PATH)
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_d0r1_manifest_for_contract_builder",
        path,
    )
    if spec is None or spec.loader is None:
        raise ContractBuildError("source-manifest module cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise ContractBuildError("source-manifest module import failed") from error
    finally:
        sys.dont_write_bytecode = previous
    if any(
        not callable(getattr(module, name, None))
        for name in (
            "build_manifest_bytes",
            "parse_manifest_bytes",
            "verify_workspace",
        )
    ):
        raise ContractBuildError("source-manifest module interface differs")
    return module


def _build_manifest(
    workspace: Path,
    *,
    required_bindings: list[dict[str, object]],
) -> tuple[bytes, dict[str, object]]:
    manifest_path = workspace / Path(MANIFEST_PATH)
    contract_path = workspace / Path(CONTRACT_PATH)
    if (
        manifest_path.exists()
        or manifest_path.is_symlink()
        or contract_path.exists()
        or contract_path.is_symlink()
    ):
        raise ContractBuildError("contract or source manifest already exists")
    module = _load_manifest_module(workspace)
    try:
        payload, built_header = module.build_manifest_bytes(
            workspace,
            contract_path=CONTRACT_PATH,
            manifest_path=MANIFEST_PATH,
        )
        header, records = module.parse_manifest_bytes(payload)
        verification = module.verify_workspace(workspace, payload)
    except Exception as error:
        raise ContractBuildError(
            "source manifest does not exactly bind the workspace"
        ) from error
    if header != built_header or len(payload) > MAX_MANIFEST_BYTES:
        raise ContractBuildError("source manifest build projection differs")
    if header.get("control_paths_excluded_from_records") != [
        CONTRACT_PATH,
        MANIFEST_PATH,
    ]:
        raise ContractBuildError("source manifest exclusions differ")
    if type(records) is not list or any(type(item) is not dict for item in records):
        raise ContractBuildError("source manifest records differ")
    by_path = {item.get("path"): item for item in records}
    if len(by_path) != len(records):
        raise ContractBuildError("source manifest paths are not unique")
    for binding in required_bindings:
        path = str(binding["path"])
        record = by_path.get(path)
        expected_mode = "100755" if binding["mode_octal"] == "0755" else "100644"
        if record != {
            "mode": expected_mode,
            "path": path,
            "sha256": binding["sha256"],
            "size_bytes": binding["size_bytes"],
        }:
            raise ContractBuildError(f"manifest binding differs: {path}")
    version_probe = by_path.get(CONTROL_PATHS["version_probe"])
    if (
        type(version_probe) is not dict
        or version_probe.get("mode") != "100755"
        or version_probe.get("sha256") != VERSION_PROBE_SHA256
    ):
        raise ContractBuildError(
            "source manifest does not preserve executable version-probe mode"
        )
    expected_verification = {
        "entry_count": header["entry_count"],
        "raw_sha256": hashlib.sha256(payload).hexdigest(),
        "records_sha256": header["records_sha256"],
        "size_bytes": len(payload),
    }
    if dict(verification) != expected_verification:
        raise ContractBuildError("source manifest verification projection differs")
    return payload, {
        "entry_count": header["entry_count"],
        "path": MANIFEST_PATH,
        "records_sha256": header["records_sha256"],
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _observation_policy(
    *,
    generic_bindings: dict[str, dict[str, object]],
) -> dict[str, object]:
    return {
        "attempt": {
            "claim_name": ATTEMPT_CLAIM_NAME,
            "claim_payload_ascii": ATTEMPT_CLAIM_BYTES.decode("ascii"),
            "claim_sha256": hashlib.sha256(ATTEMPT_CLAIM_BYTES).hexdigest(),
            "claim_size_bytes": len(ATTEMPT_CLAIM_BYTES),
            "fresh_o_excl_required": True,
            "outcome_selection_permitted": False,
            "rerun_permitted": False,
        },
        "campaign_root": CAMPAIGN_ROOT,
        "compile_argv": list(COMPILE_ARGV),
        "environment": {
            "endpoint_alias_prefixes_forbidden": [
                "APPTAINERENV_",
                "SINGULARITYENV_",
            ],
            "endpoint_variables_forbidden": ["CMADDR", "CS_IP_ADDR"],
            "literal": dict(ENVIRONMENT_LITERAL),
            "sha256": hashlib.sha256(
                canonical_json_bytes(ENVIRONMENT_LITERAL)
            ).hexdigest(),
        },
        "evidence_root": EVIDENCE_ROOT,
        "external_tcb": {
            "g1l_receipt_binding_required": True,
            "source": "qualified-g1l-receipt.external_tcb",
            "stable_before_after_required": True,
        },
        "g1l": {
            "claim_path": G1L_CLAIM_PATH,
            "claim_sha256": G1L_CLAIM_SHA256,
            "live_same_host_verification_required": True,
            "live_verification_sha256": G1L_LIVE_VERIFICATION_SHA256,
            "receipt_path": G1L_RECEIPT_PATH,
            "receipt_sha256": G1L_RECEIPT_SHA256,
            "required_status": "verified-qualified",
            "sidecar_path": G1L_SIDECAR_PATH,
            "sidecar_sha256": G1L_SIDECAR_SHA256,
        },
        "generic_gate": {
            "authority": dict(NONAUTHORITY),
            "authorizes_target_compile": False,
            "compatibility_established": True,
            "evidence": generic_bindings,
            "required": True,
            "same_host_checks_required": True,
        },
        "host": dict(EXPECTED_HOST),
        "importer_invocations_by_terminal_stage": {
            "complete-compiler-failure": 1,
            "complete-success": 1,
            "importer-failed": 1,
            "importer-record-write-failed": 1,
            "not-started": 0,
            "post-import-tree-observation-failed": 1,
            "post-import-tree-race": 1,
            "pre-import-tree-observation-failed": 0,
            "pre-import-tree-race": 0,
            "worker-exception": 0,
            "worker-receipt-invalid": 0,
        },
        "invocation_limits": {
            "compiler_invocations_maximum": 1,
            "importer_invocations_maximum": 1,
            "runtime_launches": 0,
            "simulator_launches": 0,
            "version_probe_invocations_maximum": 1,
            "wse_launches": 0,
        },
        "network": {
            "activity_attribution_established": False,
            "endpoint_alias_prefixes_forbidden": [
                "APPTAINERENV_",
                "SINGULARITYENV_",
            ],
            "endpoint_variables_forbidden": ["CMADDR", "CS_IP_ADDR"],
            "network_isolation_enforced": False,
            "network_nonuse_claimed": False,
            "pre_post_snapshots_retained": True,
        },
        "nonclaims": {
            "chemistry": True,
            "materialization": True,
            "performance": True,
            "production": True,
            "science": True,
            "trusted_compile": True,
        },
        "observation_authorization_count": 1,
        "protocol_path": PROTOCOL_PATH,
        "run_name": RUN_NAME,
        "shared_lock_path": SHARED_LOCK_PATH,
        "source_gate": {
            "live_tagged_b_required": True,
            "required": True,
            "source_qualified_required": True,
        },
        "state": STATE,
        "target_controls": {
            "importer": CONTROL_PATHS["outcome_aware_importer"],
            "version_probe": CONTROL_PATHS["version_probe"],
            "worker": CONTROL_PATHS["worker"],
        },
        "toolchain": {
            "apptainer": {
                "mode_octal": "0755",
                "path": APPTAINER_PATH,
                "sha256": APPTAINER_SHA256,
                "size_bytes": 47_876_784,
            },
            "cslc": {
                "mode_octal": "0755",
                "path": CSLC_PATH,
                "sha256": CSLC_SHA256,
                "size_bytes": 413,
            },
            "expected_version_stdout": EXPECTED_VERSION_STDOUT,
            "sdk_release": "2.10",
            "sdk_sif": {
                "mode_octal": "0755",
                "path": SDK_SIF_PATH,
                "sha256": SDK_SIF_SHA256,
                "size_bytes": 3_456_897_024,
            },
            "version_probe_sha256": VERSION_PROBE_SHA256,
        },
    }


def assemble_contract_bytes(
    *,
    git_custody: dict[str, object],
    manifest_binding: dict[str, object],
    protocol_binding: dict[str, object],
    generic_bindings: dict[str, dict[str, object]],
    control_bindings: dict[str, dict[str, object]],
    license_binding: dict[str, object],
) -> tuple[bytes, dict[str, object]]:
    """Purely assemble and strict-load the deterministic six-key contract."""

    commit_a = str(git_custody["commit_a"])
    tree_a = str(git_custody["tree_a"])
    compatibility_tag_object = str(git_custody["compatibility_tag_object"])
    historical_tags = git_custody["historical_tags"]
    contract: dict[str, object] = {
        "authority": dict(AUTHORITY),
        "custody": {
            "a_to_b_add_only_allowlist": list(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST),
            "branch": EXPECTED_BRANCH,
            "commit_a": commit_a,
            "commit_b_policy": dict(COMMIT_B_POLICY),
            "compatibility_tag": EXPECTED_COMPATIBILITY_TAG,
            "compatibility_tag_object": compatibility_tag_object,
            "historical_tags": historical_tags,
            "license": {
                "binding": license_binding,
                "identifier": LICENSE_IDENTIFIER,
            },
            "origin": EXPECTED_ORIGIN,
            "owner": dict(OWNER),
            "tagger_identity": TAGGER_IDENTITY,
            "qualification_tag": EXPECTED_QUALIFICATION_TAG,
            "qualification_tag_policy": {
                "annotated": True,
                "artifact_name_template": QUALIFICATION_ARTIFACT_NAME_TEMPLATE,
                "binds_realized_b": True,
                "field_order": list(QUALIFICATION_TAG_FIELD_ORDER),
                "narrative": QUALIFICATION_TAG_NARRATIVE,
                "tagger_identity": TAGGER_IDENTITY,
            },
            "repository_root": REMOTE_REPOSITORY_ROOT,
            "source_tag": EXPECTED_SOURCE_TAG,
            "source_tag_policy": {
                "annotated": True,
                "artifact_name_template": SOURCE_ARTIFACT_NAME_TEMPLATE,
                "binds_realized_b": True,
                "designated_replica": 1,
                "field_order": list(SOURCE_TAG_FIELD_ORDER),
                "narrative": SOURCE_TAG_NARRATIVE,
                "replicas": 3,
                "tagger_identity": TAGGER_IDENTITY,
            },
            "state": STATE,
            "tree_a": tree_a,
            "visibility": "private",
        },
        "observation_policy": _observation_policy(generic_bindings=generic_bindings),
        "schema": SCHEMA,
        "source_qualification": {
            "control_bindings": control_bindings,
            "generic_compatibility_evidence": generic_bindings,
            "protocol": protocol_binding,
            "repository": {
                "a_to_b_add_only_allowlist": list(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST),
                "branch": EXPECTED_BRANCH,
                "commit_a": commit_a,
                "commit_b_policy": dict(COMMIT_B_POLICY),
                "compatibility_tag": EXPECTED_COMPATIBILITY_TAG,
                "compatibility_tag_object": compatibility_tag_object,
                "historical_tags": historical_tags,
                "origin": EXPECTED_ORIGIN,
                "qualification_tag": EXPECTED_QUALIFICATION_TAG,
                "source_tag": EXPECTED_SOURCE_TAG,
                "tree_a": tree_a,
                "visibility": "private",
            },
            "source_manifest": manifest_binding,
            "state": STATE,
        },
        "version": VERSION,
    }
    payload = canonical_json_bytes(contract) + b"\n"
    if len(payload) > MAX_CONTRACT_BYTES:
        raise ContractBuildError("assembled contract exceeds its byte bound")
    loaded = parse_contract_bytes(payload)
    if loaded != contract:
        raise ContractBuildError("assembled contract strict-load differs")
    return payload, contract


def _validate_file_binding(
    value: object,
    *,
    expected_path: str | None,
    context: str,
) -> dict[str, object]:
    binding = _require_keys(
        value,
        {"mode_octal", "path", "sha256", "size_bytes"},
        context=context,
    )
    if (
        type(binding["path"]) is not str
        or (expected_path is not None and binding["path"] != expected_path)
        or binding["mode_octal"] not in {"0644", "0755"}
        or type(binding["sha256"]) is not str
        or HEX64.fullmatch(binding["sha256"]) is None
        or type(binding["size_bytes"]) is not int
        or binding["size_bytes"] < 0
    ):
        raise ContractBuildError(f"{context} identity differs")
    _safe_relative(str(binding["path"]))
    return binding


def parse_contract_bytes(payload: bytes) -> dict[str, object]:
    """Strictly load and cross-bind one deterministic D0R1 contract."""

    if len(payload) > MAX_CONTRACT_BYTES:
        raise ContractBuildError("contract exceeds its byte bound")
    contract = parse_canonical_json(payload, context="D0R1 contract")
    _require_keys(
        contract,
        {
            "authority",
            "custody",
            "observation_policy",
            "schema",
            "source_qualification",
            "version",
        },
        context="D0R1 contract",
    )
    if (
        contract["schema"] != SCHEMA
        or contract["version"] != VERSION
        or contract["authority"] != AUTHORITY
    ):
        raise ContractBuildError("contract identity or authority differs")
    custody = _require_keys(
        contract["custody"],
        {
            "a_to_b_add_only_allowlist",
            "branch",
            "commit_a",
            "commit_b_policy",
            "compatibility_tag",
            "compatibility_tag_object",
            "historical_tags",
            "license",
            "origin",
            "owner",
            "qualification_tag",
            "qualification_tag_policy",
            "repository_root",
            "source_tag",
            "source_tag_policy",
            "state",
            "tagger_identity",
            "tree_a",
            "visibility",
        },
        context="custody",
    )
    fixed_custody = {
        "a_to_b_add_only_allowlist": list(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST),
        "branch": EXPECTED_BRANCH,
        "commit_b_policy": COMMIT_B_POLICY,
        "compatibility_tag": EXPECTED_COMPATIBILITY_TAG,
        "origin": EXPECTED_ORIGIN,
        "owner": OWNER,
        "qualification_tag": EXPECTED_QUALIFICATION_TAG,
        "qualification_tag_policy": {
            "annotated": True,
            "artifact_name_template": QUALIFICATION_ARTIFACT_NAME_TEMPLATE,
            "binds_realized_b": True,
            "field_order": list(QUALIFICATION_TAG_FIELD_ORDER),
            "narrative": QUALIFICATION_TAG_NARRATIVE,
            "tagger_identity": TAGGER_IDENTITY,
        },
        "repository_root": REMOTE_REPOSITORY_ROOT,
        "source_tag": EXPECTED_SOURCE_TAG,
        "source_tag_policy": {
            "annotated": True,
            "artifact_name_template": SOURCE_ARTIFACT_NAME_TEMPLATE,
            "binds_realized_b": True,
            "designated_replica": 1,
            "field_order": list(SOURCE_TAG_FIELD_ORDER),
            "narrative": SOURCE_TAG_NARRATIVE,
            "replicas": 3,
            "tagger_identity": TAGGER_IDENTITY,
        },
        "state": STATE,
        "tagger_identity": TAGGER_IDENTITY,
        "visibility": "private",
    }
    if any(custody[key] != value for key, value in fixed_custody.items()):
        raise ContractBuildError("custody policy differs")
    for key in ("commit_a", "compatibility_tag_object", "tree_a"):
        if type(custody[key]) is not str or HEX40.fullmatch(custody[key]) is None:
            raise ContractBuildError(f"custody {key} differs")
    historical = custody["historical_tags"]
    if type(historical) is not list or len(historical) != 2:
        raise ContractBuildError("historical tag closure differs")
    names: list[str] = []
    for item in historical:
        row = _require_keys(
            item,
            {"commit", "tag", "tag_object", "tree"},
            context="historical tag",
        )
        if type(row["tag"]) is not str:
            raise ContractBuildError("historical tag name differs")
        names.append(row["tag"])
        for key in ("commit", "tag_object", "tree"):
            if type(row[key]) is not str or HEX40.fullmatch(row[key]) is None:
                raise ContractBuildError("historical tag identity differs")
    if tuple(names) != HISTORICAL_TAGS:
        raise ContractBuildError("historical D0-v3 tags differ")
    license_record = _require_keys(
        custody["license"],
        {"binding", "identifier"},
        context="license",
    )
    license_binding = _validate_file_binding(
        license_record["binding"],
        expected_path=LICENSE_PATH,
        context="license binding",
    )
    if (
        license_record["identifier"] != LICENSE_IDENTIFIER
        or license_binding["sha256"] != LICENSE_SHA256
        or license_binding["mode_octal"] != "0644"
    ):
        raise ContractBuildError("Apache-2.0 license binding differs")

    qualification = _require_keys(
        contract["source_qualification"],
        {
            "control_bindings",
            "generic_compatibility_evidence",
            "protocol",
            "repository",
            "source_manifest",
            "state",
        },
        context="source qualification",
    )
    if qualification["state"] != STATE:
        raise ContractBuildError("source qualification state differs")
    repository = _require_keys(
        qualification["repository"],
        {
            "a_to_b_add_only_allowlist",
            "branch",
            "commit_a",
            "commit_b_policy",
            "compatibility_tag",
            "compatibility_tag_object",
            "historical_tags",
            "origin",
            "qualification_tag",
            "source_tag",
            "tree_a",
            "visibility",
        },
        context="source repository",
    )
    expected_repository = {
        "a_to_b_add_only_allowlist": custody["a_to_b_add_only_allowlist"],
        "branch": custody["branch"],
        "commit_a": custody["commit_a"],
        "commit_b_policy": custody["commit_b_policy"],
        "compatibility_tag": custody["compatibility_tag"],
        "compatibility_tag_object": custody["compatibility_tag_object"],
        "historical_tags": custody["historical_tags"],
        "origin": custody["origin"],
        "qualification_tag": custody["qualification_tag"],
        "source_tag": custody["source_tag"],
        "tree_a": custody["tree_a"],
        "visibility": custody["visibility"],
    }
    if repository != expected_repository:
        raise ContractBuildError("custody/source repository cross-binding differs")
    manifest = _require_keys(
        qualification["source_manifest"],
        {"entry_count", "path", "records_sha256", "sha256", "size_bytes"},
        context="source manifest",
    )
    if (
        manifest["path"] != MANIFEST_PATH
        or type(manifest["entry_count"]) is not int
        or manifest["entry_count"] <= 0
        or type(manifest["size_bytes"]) is not int
        or manifest["size_bytes"] <= 0
    ):
        raise ContractBuildError("source manifest binding differs")
    for key in ("records_sha256", "sha256"):
        if type(manifest[key]) is not str or HEX64.fullmatch(manifest[key]) is None:
            raise ContractBuildError("source manifest digest differs")
    _validate_file_binding(
        qualification["protocol"],
        expected_path=PROTOCOL_PATH,
        context="protocol",
    )
    generic = _require_keys(
        qualification["generic_compatibility_evidence"],
        set(GENERIC_EVIDENCE_PATHS),
        context="generic compatibility evidence",
    )
    for role, path in GENERIC_EVIDENCE_PATHS.items():
        _validate_file_binding(
            generic[role],
            expected_path=path,
            context=f"generic evidence {role}",
        )
    controls = qualification["control_bindings"]
    if type(controls) is not dict or set(controls) != set(CONTROL_PATHS):
        raise ContractBuildError("contract control role closure differs")
    for role, path in CONTROL_PATHS.items():
        if CONTROL_ROLE.fullmatch(role) is None:
            raise ContractBuildError("contract control role is invalid")
        binding = _validate_file_binding(
            controls[role],
            expected_path=path,
            context=f"control {role}",
        )
        if role == "version_probe" and (
            binding["mode_octal"] != "0755" or binding["sha256"] != VERSION_PROBE_SHA256
        ):
            raise ContractBuildError("version probe executable binding differs")
        qualified_g1l_identity = QUALIFIED_G1L_CONTROL_IDENTITIES.get(role)
        if qualified_g1l_identity is not None and binding != qualified_g1l_identity:
            raise ContractBuildError(
                f"qualified D0-v3 G1-L control continuity differs: {role}"
            )
    paths = [
        qualification["protocol"]["path"],
        *(item["path"] for item in generic.values()),
        *(item["path"] for item in controls.values()),
    ]
    if len(paths) != len(set(paths)) or {CONTRACT_PATH, MANIFEST_PATH}.intersection(
        paths
    ):
        raise ContractBuildError("contract bound-file closure is cyclic")

    policy = _require_keys(
        contract["observation_policy"],
        {
            "attempt",
            "campaign_root",
            "compile_argv",
            "environment",
            "evidence_root",
            "external_tcb",
            "g1l",
            "generic_gate",
            "host",
            "importer_invocations_by_terminal_stage",
            "invocation_limits",
            "network",
            "nonclaims",
            "observation_authorization_count",
            "protocol_path",
            "run_name",
            "shared_lock_path",
            "source_gate",
            "state",
            "target_controls",
            "toolchain",
        },
        context="observation policy",
    )
    if policy != _observation_policy(generic_bindings=generic):
        raise ContractBuildError("observation policy differs")

    def contains_literal_b(value: object) -> bool:
        if type(value) is dict:
            return any(
                key in {"commit_b", "tree_b"} or contains_literal_b(item)
                for key, item in value.items()
            )
        if type(value) is list:
            return any(contains_literal_b(item) for item in value)
        return False

    if contains_literal_b(contract):
        raise ContractBuildError("literal B self-reference is forbidden")
    return contract


def _atomic_publish_no_replace(
    output: Path,
    payload: bytes,
    *,
    mode: int = 0o644,
) -> None:
    try:
        parent_info = output.parent.lstat()
    except OSError as error:
        raise ContractBuildError("output parent is unavailable") from error
    if stat.S_ISLNK(parent_info.st_mode) or not stat.S_ISDIR(parent_info.st_mode):
        raise ContractBuildError("output parent is not a direct directory")
    if output.exists() or output.is_symlink():
        raise ContractBuildError("output already exists")
    descriptor, name = tempfile.mkstemp(
        dir=output.parent,
        prefix=f".{output.name}.",
    )
    temporary = Path(name)
    try:
        if os.name == "posix":
            os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, output, follow_symlinks=False)
        except (FileExistsError, OSError) as error:
            if output.exists() or output.is_symlink():
                raise ContractBuildError("output already exists") from error
            raise ContractBuildError(
                "output cannot be atomically published without replacement"
            ) from error
        temporary.unlink()
        published, _identity, _fingerprint = _read_stable_regular(
            output,
            maximum=len(payload),
            context="published D0R1 contract",
        )
        if published != payload:
            raise ContractBuildError("published contract bytes differ")
        if os.name == "posix":
            directory = os.open(output.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


def _require_untracked_paths(
    *,
    git_text: GitText,
    paths: set[str],
    context: str,
) -> None:
    status = {
        line
        for line in git_text(
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
        ).splitlines()
        if line
    }
    expected = {f"?? {path}" for path in paths}
    if status != expected:
        raise ContractBuildError(f"{context} Git status differs")


def _require_static_a(
    *,
    git_text: GitText,
    commit_a: str,
    tree_a: str,
) -> None:
    if (
        git_text("rev-parse", "--verify", "HEAD").strip() != commit_a
        or git_text("rev-parse", "HEAD^{tree}").strip() != tree_a
        or git_text("rev-parse", "--abbrev-ref", "HEAD") != "HEAD\n"
        or git_text("remote", "get-url", "origin").strip() != EXPECTED_ORIGIN
        or git_text("tag", "--points-at", "HEAD").splitlines()
        != [EXPECTED_COMPATIBILITY_TAG]
    ):
        raise ContractBuildError("literal commit A custody changed during build")


def _verify_published_closure(
    *,
    workspace: Path,
    git_text: GitText,
    git_custody: dict[str, object],
    generic_bindings: dict[str, dict[str, object]],
    protocol_binding: dict[str, object],
    control_bindings: dict[str, dict[str, object]],
    license_binding: dict[str, object],
    manifest_payload: bytes,
    manifest_binding: dict[str, object],
    contract_payload: bytes,
    contract: dict[str, object],
) -> None:
    """Reconstruct the complete published closure immediately before success."""

    commit_a = str(git_custody["commit_a"])
    tree_a = str(git_custody["tree_a"])
    replayed_generic = _validate_generic_evidence(
        workspace,
        commit_a=commit_a,
        tree_a=tree_a,
        compatibility_tag_object=str(git_custody["compatibility_tag_object"]),
    )
    if replayed_generic != generic_bindings:
        raise ContractBuildError("published generic evidence changed")
    replayed_protocol = _file_binding(
        workspace,
        PROTOCOL_PATH,
        git_text=git_text,
    )
    if replayed_protocol != protocol_binding:
        raise ContractBuildError("published protocol changed")
    replayed_controls = {
        role: _file_binding(workspace, path, git_text=git_text)
        for role, path in sorted(CONTROL_PATHS.items())
    }
    if replayed_controls != control_bindings:
        raise ContractBuildError("published control closure changed")
    replayed_license = _file_binding(
        workspace,
        LICENSE_PATH,
        git_text=git_text,
    )
    if replayed_license != license_binding:
        raise ContractBuildError("published license changed")

    manifest_path = workspace / Path(MANIFEST_PATH)
    replayed_manifest, manifest_identity, _manifest_fingerprint = _read_stable_regular(
        manifest_path,
        maximum=MAX_MANIFEST_BYTES,
        context="published D0R1 source manifest",
    )
    if (
        replayed_manifest != manifest_payload
        or manifest_identity["sha256"] != manifest_binding["sha256"]
        or manifest_identity["size_bytes"] != manifest_binding["size_bytes"]
        or (os.name == "posix" and manifest_identity["mode_octal"] != "0644")
    ):
        raise ContractBuildError("published source manifest changed")
    module = _load_manifest_module(workspace)
    try:
        header, records = module.parse_manifest_bytes(replayed_manifest)
        verification = dict(module.verify_workspace(workspace, replayed_manifest))
    except Exception as error:
        raise ContractBuildError(
            "published source manifest no longer binds the workspace"
        ) from error
    if (
        type(records) is not list
        or header.get("entry_count") != manifest_binding["entry_count"]
        or header.get("records_sha256") != manifest_binding["records_sha256"]
        or verification
        != {
            "entry_count": manifest_binding["entry_count"],
            "raw_sha256": manifest_binding["sha256"],
            "records_sha256": manifest_binding["records_sha256"],
            "size_bytes": manifest_binding["size_bytes"],
        }
    ):
        raise ContractBuildError("published source manifest verification differs")

    contract_path = workspace / Path(CONTRACT_PATH)
    replayed_contract, contract_identity, _contract_fingerprint = _read_stable_regular(
        contract_path,
        maximum=MAX_CONTRACT_BYTES,
        context="published D0R1 contract",
    )
    if (
        replayed_contract != contract_payload
        or contract_identity["sha256"] != hashlib.sha256(contract_payload).hexdigest()
        or contract_identity["size_bytes"] != len(contract_payload)
        or (os.name == "posix" and contract_identity["mode_octal"] != "0644")
    ):
        raise ContractBuildError("published D0R1 contract changed")
    if parse_contract_bytes(replayed_contract) != contract:
        raise ContractBuildError("published D0R1 contract parse differs")

    _require_static_a(git_text=git_text, commit_a=commit_a, tree_a=tree_a)
    _require_untracked_paths(
        git_text=git_text,
        paths=set(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST),
        context="final post-publication six-file closure",
    )


PostPublishHook = Callable[[Path], None]


def build_contract(
    *,
    workspace: Path,
    _post_publish_hook: PostPublishHook | None = None,
) -> dict[str, object]:
    """Directly and exclusively build the exact in-repository B closure."""

    try:
        root = workspace.resolve(strict=True)
    except OSError as error:
        raise ContractBuildError("workspace is unavailable") from error
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ContractBuildError("workspace is not a directory")
    if os.name == "posix" and root.as_posix() != REMOTE_REPOSITORY_ROOT:
        raise ContractBuildError("workspace is not the frozen remote checkout path")
    manifest_output = root / Path(MANIFEST_PATH)
    contract_output = root / Path(CONTRACT_PATH)
    git_custody = collect_git_custody(root)

    def git_text(*arguments: str) -> str:
        return _git_text(root, *arguments)

    generic_bindings = _validate_generic_evidence(
        root,
        commit_a=str(git_custody["commit_a"]),
        tree_a=str(git_custody["tree_a"]),
        compatibility_tag_object=str(git_custody["compatibility_tag_object"]),
    )
    protocol_binding = _file_binding(
        root,
        PROTOCOL_PATH,
        git_text=git_text,
    )
    control_bindings = {
        role: _file_binding(root, path, git_text=git_text)
        for role, path in sorted(CONTROL_PATHS.items())
    }
    license_binding = _file_binding(
        root,
        LICENSE_PATH,
        git_text=git_text,
    )
    if (
        license_binding["sha256"] != LICENSE_SHA256
        or license_binding["mode_octal"] != "0644"
    ):
        raise ContractBuildError("Apache-2.0 license bytes or mode differ")
    required = [
        protocol_binding,
        *generic_bindings.values(),
        *control_bindings.values(),
        license_binding,
    ]
    manifest_payload, manifest_binding = _build_manifest(
        root,
        required_bindings=required,
    )
    contract_payload, contract = assemble_contract_bytes(
        git_custody=git_custody,
        manifest_binding=manifest_binding,
        protocol_binding=protocol_binding,
        generic_bindings=generic_bindings,
        control_bindings=control_bindings,
        license_binding=license_binding,
    )
    commit_a = str(git_custody["commit_a"])
    tree_a = str(git_custody["tree_a"])
    four_paths = set(GENERIC_EVIDENCE_PATHS.values())
    _require_static_a(git_text=git_text, commit_a=commit_a, tree_a=tree_a)
    _require_untracked_paths(
        git_text=git_text,
        paths=four_paths,
        context="pre-manifest four-file closure",
    )
    _atomic_publish_no_replace(manifest_output, manifest_payload)
    five_paths = four_paths | {MANIFEST_PATH}
    _require_static_a(git_text=git_text, commit_a=commit_a, tree_a=tree_a)
    _require_untracked_paths(
        git_text=git_text,
        paths=five_paths,
        context="pre-contract five-file closure",
    )
    _atomic_publish_no_replace(contract_output, contract_payload)
    if _post_publish_hook is not None:
        _post_publish_hook(root)
    _verify_published_closure(
        workspace=root,
        git_text=git_text,
        git_custody=git_custody,
        generic_bindings=generic_bindings,
        protocol_binding=protocol_binding,
        control_bindings=control_bindings,
        license_binding=license_binding,
        manifest_payload=manifest_payload,
        manifest_binding=manifest_binding,
        contract_payload=contract_payload,
        contract=contract,
    )
    return {
        "commit_a": commit_a,
        "contract_path": CONTRACT_PATH,
        "contract_sha256": hashlib.sha256(contract_payload).hexdigest(),
        "contract_size_bytes": len(contract_payload),
        "manifest_path": MANIFEST_PATH,
        "manifest_sha256": manifest_binding["sha256"],
        "manifest_size_bytes": len(manifest_payload),
        "state": contract["source_qualification"]["state"],
        "status": "built-exact-six-file-b-closure",
        "tree_a": tree_a,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Build the frozen D0R1 contract from literal commit A and the "
            "successful four-file generic compatibility closure."
        )
    )
    parser.add_argument("--workspace", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        result = build_contract(workspace=arguments.workspace)
    except (ContractBuildError, OSError, ValueError) as error:
        message = " ".join(str(error).split())[:512]
        print(f"D0R1 contract build rejected: {message}", file=sys.stderr)
        return 2
    print(canonical_json_bytes(result).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
