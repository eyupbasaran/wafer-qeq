"""Synthetic-only tests for the causal execution-package seal."""

from __future__ import annotations

import ast
from collections.abc import Callable
from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import sys

import pytest

from tools import verify_experiment017_causal_execution_package_v1 as package_module
from tools.verify_experiment017_causal_execution_package_v1 import (
    CAUSAL_SHARD_SCHEMA,
    CausalExecutionPackageError,
    DETERMINISTIC_SOLVER_OPTIONS,
    EXPECTED_DESIGNS,
    EXTERNAL_ANCHOR_TAG_PREFIX,
    EXTERNAL_ANCHOR_VERIFICATION_CHECKS,
    EXTERNAL_ANCHOR_VERIFICATION_SCHEMA,
    ExecutionPackageLayout,
    MASKED_PREFLIGHT_SCHEMA,
    PHASE3_COMPONENTS,
    PROTOCOL_RECEIPT_SCHEMA,
    PROTOCOL_SCHEMA,
    RECEIPT_SCHEMA,
    REQUIRED_PROCESS_ENVIRONMENT,
    VERIFICATION_SCHEMA,
    build_candidate_envelope,
    candidate_receipt_bytes,
    canonical_json_bytes,
    production_layout,
    sha256_bytes,
    sha256_record,
    verify_receipt,
)


@dataclass(frozen=True, slots=True)
class _SyntheticPackage:
    layout: ExecutionPackageLayout
    dry_plan: dict[str, object]
    dry_plan_bytes: bytes

    def provider(self) -> bytes:
        return self.dry_plan_bytes


def _write(root: Path, relative: str, raw: bytes) -> Path:
    path = root / Path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def _receipt_bytes(record: dict[str, object]) -> tuple[bytes, str]:
    record_sha256 = sha256_record(record)
    raw = (
        canonical_json_bytes(
            {
                "record": record,
                "record_sha256": record_sha256,
                "record_sha256_scope": (
                    "sha256-of-canonical-ascii-json-of-record-field-v1"
                ),
            }
        )
        + b"\n"
    )
    return raw, record_sha256


def _runtime_environment() -> dict[str, object]:
    body = {
        "deterministic_process_environment": dict(REQUIRED_PROCESS_ENVIRONMENT),
        "deterministic_solver_options": dict(DETERMINISTIC_SOLVER_OPTIONS),
        "highs_version": "1.12.0",
        "numpy_version": "2.synthetic",
        "platform_architecture": "64bit",
        "platform_machine": "synthetic",
        "platform_release": "synthetic",
        "platform_system": "SyntheticOS",
        "python_byteorder": "little",
        "python_cache_tag": "cpython-synthetic",
        "python_compiler": "synthetic",
        "python_implementation": "CPython",
        "python_version": "3.synthetic",
        "schema": "waferqeq.deterministic-runtime-environment",
        "scipy_solver_api": "scipy.optimize.milp",
        "scipy_version": "1.synthetic",
        "version": 2,
    }
    return {**body, "environment_sha256": sha256_record(body)}


def _synthetic_package(tmp_path: Path) -> _SyntheticPackage:
    protocol_relative = "experiment/protocol.json"
    protocol = {
        "schema": PROTOCOL_SCHEMA,
        "status": "synthetic-outcome-free-frozen",
        "version": 1,
    }
    protocol_sha256 = sha256_record(protocol)
    protocol_raw = (
        canonical_json_bytes(
            {
                "protocol": protocol,
                "protocol_sha256": protocol_sha256,
                "protocol_sha256_scope": (
                    "sha256-of-canonical-ascii-json-of-protocol-field-v1"
                ),
            }
        )
        + b"\n"
    )
    _write(tmp_path, protocol_relative, protocol_raw)

    protocol_receipt_relative = "experiment/protocol-verification.json"
    protocol_receipt_record = {
        "schema": PROTOCOL_RECEIPT_SCHEMA,
        "status": "independently-verified-outcome-free-three-part-protocol",
        "version": 1,
    }
    protocol_receipt_raw, protocol_receipt_record_sha256 = _receipt_bytes(
        protocol_receipt_record
    )
    _write(tmp_path, protocol_receipt_relative, protocol_receipt_raw)

    masked_relative = "experiment/masked-preflight.json"
    masked_source_binding_sha256 = hashlib.sha256(
        b"synthetic-masked-source-binding"
    ).hexdigest()
    masked_record = {
        "execution_census": {
            "certifier_invocation_count": 0,
            "frozen_masked_outcome_count": 0,
            "gate_evaluation_count": 0,
            "gate_instantiation_count": 0,
            "masked_producer_invocation_count": 0,
            "solver_invocation_count": 0,
        },
        "masked_plan_sha256": EXPECTED_DESIGNS[1]["plan_sha256"],
        "schema": MASKED_PREFLIGHT_SCHEMA,
        "source_binding": {
            "file_count": 64,
            "source_binding_sha256": masked_source_binding_sha256,
        },
        "status": "outcome-blind-masked-execution-preflight-verified",
        "version": 1,
    }
    masked_raw, masked_record_sha256 = _receipt_bytes(masked_record)
    _write(tmp_path, masked_relative, masked_raw)

    runner_relative = "tools/synthetic-causal-runner.py"
    _write(tmp_path, runner_relative, b"# synthetic plan-only runner\n")
    runtime_paths = [runner_relative]
    for index in range(64):
        relative = f"src/runtime-source-{index:02d}.py"
        _write(tmp_path, relative, f"# runtime {index}\n".encode("ascii"))
        runtime_paths.append(relative)

    components = tuple(
        (role, f"phase3/{index:02d}-{Path(path).name}")
        for index, (role, path) in enumerate(PHASE3_COMPONENTS)
    )
    for role, relative in components:
        _write(tmp_path, relative, f"# {role}\n".encode("ascii"))

    files = []
    for relative in sorted(runtime_paths):
        raw = (tmp_path / relative).read_bytes()
        files.append(
            {
                "byte_count": len(raw),
                "path": relative,
                "sha256": sha256_bytes(raw),
            }
        )
    environment = _runtime_environment()
    closure_payload = {
        "files": files,
        "runtime_environment": environment,
    }
    closure_sha256 = sha256_record(closure_payload)
    closure = {
        "closure_sha256": closure_sha256,
        "closure_sha256_scope": (
            "sha256-of-canonical-causal-execution-source-files-and-"
            "runtime-environment-v1"
        ),
        "file_count": 65,
        **closure_payload,
    }
    dry_plan = {
        "claim_boundary": {
            "causal_outcomes_observed": False,
            "evidence_eligible": False,
        },
        "execution_modes": list(EXPECTED_DESIGNS),
        "execution_source_closure": closure,
        "masked_execution_readiness": {
            "execution_census": dict(masked_record["execution_census"]),
            "gate_identity_sha256": hashlib.sha256(b"synthetic-gate").hexdigest(),
            "outcomes_observed": False,
            "receipt_file_sha256": sha256_bytes(masked_raw),
            "record_sha256": masked_record_sha256,
            "source_binding_sha256": masked_source_binding_sha256,
            "status": "masked-execution-preflight-ready-outcomes-unobserved",
            "validated_spec_template_count": 1120,
        },
        "pair_custody": {"synthetic": True},
        "protocol_file_sha256": sha256_bytes(protocol_raw),
        "protocol_sha256": protocol_sha256,
        "status": "causal-followup-dry-plan-verified",
    }
    dry_plan_bytes = canonical_json_bytes(dry_plan)
    layout = ExecutionPackageLayout(
        root=tmp_path,
        receipt_relative_path="experiment/execution-package.json",
        protocol_relative_path=protocol_relative,
        protocol_file_sha256=sha256_bytes(protocol_raw),
        protocol_sha256=protocol_sha256,
        protocol_receipt_relative_path=protocol_receipt_relative,
        protocol_receipt_file_sha256=sha256_bytes(protocol_receipt_raw),
        protocol_receipt_record_sha256=(protocol_receipt_record_sha256),
        masked_preflight_relative_path=masked_relative,
        masked_preflight_file_sha256=sha256_bytes(masked_raw),
        masked_preflight_record_sha256=masked_record_sha256,
        runner_relative_path=runner_relative,
        runner_dry_plan_sha256=sha256_bytes(dry_plan_bytes),
        runner_execution_source_closure_sha256=closure_sha256,
        runner_execution_source_file_count=65,
        phase3_components=components,
    )
    return _SyntheticPackage(
        layout=layout,
        dry_plan=dry_plan,
        dry_plan_bytes=dry_plan_bytes,
    )


def _mint(package: _SyntheticPackage) -> bytes:
    raw = candidate_receipt_bytes(
        layout=package.layout,
        plan_provider=package.provider,
    )
    package.layout.receipt_path.write_bytes(raw)
    return raw


def _anchor_summary(package: _SyntheticPackage) -> dict[str, object]:
    raw = package.layout.receipt_path.read_bytes()
    envelope = json.loads(raw.decode("ascii"))
    verifier_relative = next(
        path
        for role, path in package.layout.phase3_components
        if role == "external-anchor-verifier"
    )
    return {
        "anchor_file_sha256": hashlib.sha256(b"synthetic anchor file").hexdigest(),
        "anchor_record_sha256": hashlib.sha256(b"synthetic anchor record").hexdigest(),
        "checks": dict(EXTERNAL_ANCHOR_VERIFICATION_CHECKS),
        "external_verifier_source_sha256": sha256_bytes(
            (package.layout.root / verifier_relative).read_bytes()
        ),
        "github_repository_url": "https://github.com/example/wafer-qeq.git",
        "github_tag_ref": EXTERNAL_ANCHOR_TAG_PREFIX + sha256_bytes(raw),
        "package_receipt_file_sha256": sha256_bytes(raw),
        "package_receipt_record_sha256": envelope["record_sha256"],
        "schema": EXTERNAL_ANCHOR_VERIFICATION_SCHEMA,
        "source_commit_sha1": "1" * 40,
        "status": "verified-external-github-package-anchor",
        "version": 1,
    }


def _anchor_provider(
    package: _SyntheticPackage,
) -> Callable[[], dict[str, object]]:
    return lambda: _anchor_summary(package)


def test_bounded_subprocess_captures_real_child_and_enforces_cap(
    tmp_path: Path,
) -> None:
    command = (
        sys.executable,
        "-c",
        "import sys;sys.stdout.write('123')",
    )
    observed = package_module._run_bounded_subprocess(
        command,
        cwd=tmp_path,
        environment=os.environ.copy(),
        timeout_seconds=10,
        stdout_limit=3,
        context="synthetic bounded child",
    )
    assert observed == b"123"

    with pytest.raises(CausalExecutionPackageError, match="custody caps"):
        package_module._run_bounded_subprocess(
            command,
            cwd=tmp_path,
            environment=os.environ.copy(),
            timeout_seconds=10,
            stdout_limit=2,
            context="synthetic bounded child",
        )


def test_production_root_rejects_provider_injection() -> None:
    layout = production_layout()

    redirected = replace(
        layout,
        receipt_relative_path="elsewhere/execution-package.json",
    )
    with pytest.raises(CausalExecutionPackageError, match="canonical package layout"):
        build_candidate_envelope(layout=redirected)
    with pytest.raises(CausalExecutionPackageError, match="injection is forbidden"):
        build_candidate_envelope(
            layout=layout,
            plan_provider=lambda: b"synthetic",
        )
    with pytest.raises(CausalExecutionPackageError, match="injection is forbidden"):
        verify_receipt(
            layout.receipt_path,
            layout=layout,
            plan_provider=lambda: b"synthetic",
            anchor_provider=lambda: {},
        )


def test_clean_candidate_and_post_outcome_verification(tmp_path: Path) -> None:
    package = _synthetic_package(tmp_path)
    raw = _mint(package)
    envelope = json.loads(raw.decode("ascii"))

    assert canonical_json_bytes(envelope) + b"\n" == raw
    assert envelope["record"]["schema"] == RECEIPT_SCHEMA
    assert (
        envelope["record"]["self_hash_security_scope"]
        == "integrity-not-authenticity-v1"
    )
    binding = envelope["record"]["package_source_binding"]
    assert binding["file_count"] == 14
    assert [(item["role"], item["path"]) for item in binding["files"]] == list(
        package.layout.phase3_components
    )
    assert [item["role"] for item in binding["files"]][8:10] == [
        "restricted-fixed-state-optimality-certifier",
        "restricted-fixed-state-optimality-certifier-tests",
    ]
    assert package.layout.receipt_relative_path not in {
        item["path"] for item in binding["files"]
    }
    assert envelope["record"]["execution_census"] == {
        "causal_outcome_shard_count_at_mint": 0,
        "causal_runner_plan_command_count": 2,
        "causal_runner_run_command_count": 0,
        "optimizer_invocation_count": 0,
        "solver_invocation_count": 0,
    }

    first = verify_receipt(
        package.layout.receipt_path,
        layout=package.layout,
        plan_provider=package.provider,
        anchor_provider=_anchor_provider(package),
    )
    assert first["schema"] == VERIFICATION_SCHEMA
    assert first["status"] == "verified-causal-execution-package-source-closure"
    assert first["runner_execution_source_closure_file_count"] == 65
    assert first["external_github_repository_url"] == (
        "https://github.com/example/wafer-qeq.git"
    )
    assert first["external_source_commit_sha1"] == "1" * 40
    assert set(first["checks"].values()) == {True}

    shard = {
        "record": {
            "design_id": EXPECTED_DESIGNS[0]["design_id"],
            "schema": CAUSAL_SHARD_SCHEMA,
            "version": 1,
        }
    }
    _write(
        tmp_path,
        "campaign/shards/s-restricted-fixed-state-outcome-0000.json",
        canonical_json_bytes(shard) + b"\n",
    )
    second = verify_receipt(
        package.layout.receipt_path,
        layout=package.layout,
        plan_provider=package.provider,
        anchor_provider=_anchor_provider(package),
    )
    assert second == first


@pytest.mark.parametrize(
    "mutation",
    [
        "missing-key",
        "false-check",
        "package-file",
        "package-record",
        "verifier-source",
        "repository-url",
        "tag-ref",
        "source-commit",
        "schema",
        "status",
        "version-type",
    ],
)
def test_verification_rejects_external_anchor_summary_drift(
    tmp_path: Path,
    mutation: str,
) -> None:
    package = _synthetic_package(tmp_path)
    _mint(package)
    summary = _anchor_summary(package)
    if mutation == "missing-key":
        summary.pop("anchor_record_sha256")
    elif mutation == "false-check":
        summary["checks"]["github_ref_resolved_twice"] = False
    elif mutation == "package-file":
        summary["package_receipt_file_sha256"] = "2" * 64
    elif mutation == "package-record":
        summary["package_receipt_record_sha256"] = "2" * 64
    elif mutation == "verifier-source":
        summary["external_verifier_source_sha256"] = "2" * 64
    elif mutation == "repository-url":
        summary["github_repository_url"] = "file:///synthetic.git"
    elif mutation == "tag-ref":
        summary["github_tag_ref"] = "refs/tags/wrong"
    elif mutation == "source-commit":
        summary["source_commit_sha1"] = "A" * 40
    elif mutation == "schema":
        summary["schema"] = "wrong"
    elif mutation == "status":
        summary["status"] = "wrong"
    else:
        summary["version"] = True

    with pytest.raises(CausalExecutionPackageError):
        verify_receipt(
            package.layout.receipt_path,
            layout=package.layout,
            plan_provider=package.provider,
            anchor_provider=lambda: summary,
        )


def test_verification_wraps_anchor_provider_failure(tmp_path: Path) -> None:
    package = _synthetic_package(tmp_path)
    _mint(package)

    def failed_provider() -> dict[str, object]:
        raise RuntimeError("synthetic failure")

    with pytest.raises(CausalExecutionPackageError, match="provider failed closed"):
        verify_receipt(
            package.layout.receipt_path,
            layout=package.layout,
            plan_provider=package.provider,
            anchor_provider=failed_provider,
        )


def test_post_anchor_end_reread_rejects_phase3_race(tmp_path: Path) -> None:
    package = _synthetic_package(tmp_path)
    _mint(package)
    summary = _anchor_summary(package)
    source_path = package.layout.root / package.layout.phase3_components[0][1]

    def racing_provider() -> dict[str, object]:
        source_path.write_bytes(source_path.read_bytes() + b"# race\n")
        return summary

    with pytest.raises(CausalExecutionPackageError, match="changed during"):
        verify_receipt(
            package.layout.receipt_path,
            layout=package.layout,
            plan_provider=package.provider,
            anchor_provider=racing_provider,
        )


@pytest.mark.parametrize("detection", ["filename", "schema"])
def test_candidate_mint_rejects_preexisting_causal_material(
    tmp_path: Path,
    detection: str,
) -> None:
    package = _synthetic_package(tmp_path)
    if detection == "filename":
        relative = "elsewhere/m-masked-main-vs-sham-outcome-0001.json"
        payload = {"schema": "unrelated"}
    else:
        relative = "elsewhere/renamed.json"
        payload = {"record": {"schema": CAUSAL_SHARD_SCHEMA}}
    _write(tmp_path, relative, canonical_json_bytes(payload) + b"\n")

    with pytest.raises(
        CausalExecutionPackageError,
        match="already exists",
    ):
        build_candidate_envelope(
            layout=package.layout,
            plan_provider=package.provider,
        )


def test_candidate_requires_two_byte_identical_dry_plans(
    tmp_path: Path,
) -> None:
    package = _synthetic_package(tmp_path)
    calls = 0

    def unstable() -> bytes:
        nonlocal calls
        calls += 1
        return package.dry_plan_bytes + (b" " if calls == 2 else b"")

    with pytest.raises(
        CausalExecutionPackageError,
        match="not byte-stable",
    ):
        build_candidate_envelope(
            layout=package.layout,
            plan_provider=unstable,
        )


@pytest.mark.parametrize(
    "mutation",
    ["source", "optimality-source", "runtime-source", "protocol"],
)
def test_verification_rejects_source_drift(
    tmp_path: Path,
    mutation: str,
) -> None:
    package = _synthetic_package(tmp_path)
    _mint(package)
    if mutation == "source":
        relative = package.layout.phase3_components[0][1]
    elif mutation == "optimality-source":
        relative = next(
            path
            for role, path in package.layout.phase3_components
            if role == "restricted-fixed-state-optimality-certifier"
        )
    elif mutation == "runtime-source":
        relative = "src/runtime-source-00.py"
    else:
        relative = package.layout.protocol_relative_path
    path = tmp_path / relative
    path.write_bytes(path.read_bytes() + b"# drift\n")

    with pytest.raises(CausalExecutionPackageError):
        verify_receipt(
            package.layout.receipt_path,
            layout=package.layout,
            plan_provider=package.provider,
            anchor_provider=_anchor_provider(package),
        )


@pytest.mark.parametrize("mutation", ["design-order", "environment"])
def test_verification_rejects_dry_plan_semantic_drift(
    tmp_path: Path,
    mutation: str,
) -> None:
    package = _synthetic_package(tmp_path)
    _mint(package)
    changed = json.loads(package.dry_plan_bytes.decode("ascii"))
    if mutation == "design-order":
        changed["execution_modes"][0], changed["execution_modes"][1] = (
            changed["execution_modes"][1],
            changed["execution_modes"][0],
        )
    else:
        changed["execution_source_closure"]["runtime_environment"][
            "deterministic_process_environment"
        ]["OMP_NUM_THREADS"] = "2"
    changed_bytes = canonical_json_bytes(changed)

    with pytest.raises(CausalExecutionPackageError):
        verify_receipt(
            package.layout.receipt_path,
            layout=package.layout,
            plan_provider=lambda: changed_bytes,
            anchor_provider=_anchor_provider(package),
        )


@pytest.mark.parametrize("mutation", ["noncanonical", "semantic", "duplicate"])
def test_verification_rejects_receipt_mutation(
    tmp_path: Path,
    mutation: str,
) -> None:
    package = _synthetic_package(tmp_path)
    raw = _mint(package)
    if mutation == "noncanonical":
        changed = raw[:-1] + b" \n"
    elif mutation == "duplicate":
        changed = b'{"record":{},"record":{}}\n'
    else:
        envelope = json.loads(raw.decode("ascii"))
        envelope["record"]["status"] = "tampered"
        envelope["record_sha256"] = sha256_record(envelope["record"])
        changed = canonical_json_bytes(envelope) + b"\n"
    package.layout.receipt_path.write_bytes(changed)

    with pytest.raises(CausalExecutionPackageError):
        verify_receipt(
            package.layout.receipt_path,
            layout=package.layout,
            plan_provider=package.provider,
            anchor_provider=_anchor_provider(package),
        )


@pytest.mark.parametrize(
    "role",
    [
        "restricted-fixed-state-optimality-certifier",
        "restricted-fixed-state-optimality-certifier-tests",
    ],
)
def test_candidate_rejects_missing_optimality_certifier_component(
    tmp_path: Path,
    role: str,
) -> None:
    package = _synthetic_package(tmp_path)
    relative = next(
        path
        for retained_role, path in package.layout.phase3_components
        if retained_role == role
    )
    (tmp_path / relative).unlink()

    with pytest.raises(CausalExecutionPackageError, match="missing"):
        build_candidate_envelope(
            layout=package.layout,
            plan_provider=package.provider,
        )


@pytest.mark.parametrize(
    "mutation",
    ["missing-role", "duplicate-role", "duplicate-path"],
)
def test_candidate_rejects_phase3_role_path_denominator_mutation(
    tmp_path: Path,
    mutation: str,
) -> None:
    package = _synthetic_package(tmp_path)
    components = list(package.layout.phase3_components)
    if mutation == "missing-role":
        components.pop(8)
    elif mutation == "duplicate-role":
        components[-1] = (components[8][0], components[-1][1])
    else:
        components[-1] = (components[-1][0], components[8][1])
    wrong = replace(package.layout, phase3_components=tuple(components))

    with pytest.raises(CausalExecutionPackageError, match="exactly fourteen"):
        build_candidate_envelope(
            layout=wrong,
            plan_provider=package.provider,
        )


def test_candidate_refuses_existing_receipt_and_missing_component(
    tmp_path: Path,
) -> None:
    package = _synthetic_package(tmp_path)
    _mint(package)
    with pytest.raises(CausalExecutionPackageError, match="existing"):
        build_candidate_envelope(
            layout=package.layout,
            plan_provider=package.provider,
        )

    package.layout.receipt_path.unlink()
    missing = tmp_path / package.layout.phase3_components[-1][1]
    missing.unlink()
    with pytest.raises(CausalExecutionPackageError, match="missing"):
        build_candidate_envelope(
            layout=package.layout,
            plan_provider=package.provider,
        )


def test_verifier_has_no_solver_outcome_or_runner_import() -> None:
    repository = Path(__file__).resolve().parents[1]
    path = repository / "tools" / "verify_experiment017_causal_execution_package_v1.py"
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.add(node.module)
    assert not any(
        forbidden in module
        for module in imports
        for forbidden in (
            "run_experiment017_primary_sham_causal_followups",
            "waferqeq_compiler",
            "optimizer",
            "solver",
        )
    )
    subprocess_calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "run"
    ]
    assert len(subprocess_calls) == 1
    assert '"plan"' in source
    assert '"run"' not in source


def test_layout_mutation_is_not_silently_accepted(tmp_path: Path) -> None:
    package = _synthetic_package(tmp_path)
    _mint(package)
    wrong = replace(
        package.layout,
        runner_execution_source_file_count=64,
    )
    with pytest.raises(
        CausalExecutionPackageError,
        match="denominator",
    ):
        verify_receipt(
            wrong.receipt_path,
            layout=wrong,
            plan_provider=package.provider,
            anchor_provider=_anchor_provider(package),
        )
