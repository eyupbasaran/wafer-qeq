from __future__ import annotations

import ast
import copy
from dataclasses import dataclass
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
BUILDER_PATH = (
    ROOT / "tools" / "build_experiment017_primary_sham_portfolio_manifest.py"
)
VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_primary_sham_portfolio_manifest.py"
)


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


VERIFIER = _load(
    "experiment017_primary_sham_manifest_verifier_test",
    VERIFIER_PATH,
)


@dataclass(frozen=True, slots=True)
class VerifiedManifest:
    raw: bytes
    envelope: dict[str, Any]
    builder_receipt: dict[str, Any]
    verifier_receipt: dict[str, Any]


@pytest.fixture(scope="module")
def verified_manifest(
    tmp_path_factory: pytest.TempPathFactory,
) -> VerifiedManifest:
    output = tmp_path_factory.mktemp("primary-sham-verifier") / "manifest.json"
    completed = subprocess.run(
        [
            sys.executable,
            str(BUILDER_PATH),
            "--output",
            str(output),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    raw = output.read_bytes()
    envelope = json.loads(raw.decode("ascii"))
    verifier_receipt = VERIFIER.verify_manifest_bytes(raw)
    return VerifiedManifest(
        raw=raw,
        envelope=envelope,
        builder_receipt=json.loads(completed.stdout),
        verifier_receipt=verifier_receipt,
    )


def test_fresh_builder_envelope_verifies_with_deterministic_receipt(
    verified_manifest: VerifiedManifest,
) -> None:
    envelope = verified_manifest.envelope
    builder_receipt = verified_manifest.builder_receipt
    verifier_receipt = verified_manifest.verifier_receipt

    assert builder_receipt["status"] == "pass"
    assert builder_receipt["manifest_sha256"] == envelope["manifest_sha256"]
    assert builder_receipt["file_sha256"] == hashlib.sha256(
        verified_manifest.raw
    ).hexdigest()
    assert verifier_receipt["status"] == "pass"
    assert verifier_receipt["manifest_file_sha256"] == builder_receipt[
        "file_sha256"
    ]
    assert verifier_receipt["manifest_sha256"] == envelope["manifest_sha256"]

    receipt_body = dict(verifier_receipt)
    receipt_sha256 = receipt_body.pop("verification_sha256")
    assert receipt_sha256 == VERIFIER._sha256_record(receipt_body)


def test_verifier_receipt_counts_and_independence_claims(
    verified_manifest: VerifiedManifest,
) -> None:
    receipt = verified_manifest.verifier_receipt
    assert {
        "verified_registered_parent_count": 112,
        "verified_admitted_parent_count": 70,
        "verified_excluded_c1_parent_count": 42,
        "verified_payload_bound_portfolio_count": 140,
        "verified_initial_resolution_cell_count": 280,
        "verified_fixed_tree_solver_call_count": 280,
        "verified_legacy_alias_cell_count": 80,
        "verified_explicit_retained_cell_count": 200,
    }.items() <= receipt.items()
    assert {
        "builder_imported": False,
        "production_probe_imported": False,
        "geometry_search_imported": False,
        "joint_optimizer_imported": False,
        "objective_evaluator_imported": False,
        "explicit_portfolio_model_imported": False,
        "shared_fixed_tree_solver_used": True,
        "full_geometry_nuisance_ledger_recomputed": False,
        "theorem_relevant_geometry_independently_recomputed": True,
        "joint_optimizer_invoked": False,
        "optimizer_outcomes_observed": False,
        "evidence_eligible": False,
    }.items() <= receipt.items()


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        (b"{}", "exactly one canonical LF"),
        (b"{}\n\n", "exactly one canonical LF"),
        (b'{"a":1,"a":2}\n', "duplicate JSON object key"),
        (b'{"a":1.0}\n', "floating-point value is forbidden"),
    ],
)
def test_canonical_parser_rejects_noncanonical_envelopes(
    raw: bytes,
    message: str,
) -> None:
    with pytest.raises(
        VERIFIER.PrimaryShamManifestVerificationError,
        match=message,
    ):
        VERIFIER._parse_canonical_envelope(raw)


def test_canonical_parser_rejects_bytes_subclass() -> None:
    class BytesSubclass(bytes):
        pass

    with pytest.raises(TypeError, match="exact bytes"):
        VERIFIER._parse_canonical_envelope(BytesSubclass(b"{}\n"))


def test_outcome_denylist_normalizes_punctuation_and_case() -> None:
    manifest = {
        "nested": [
            {
                "ObJeCt---IVE___Vector": [1, 2, 3],
            }
        ]
    }
    with pytest.raises(
        VERIFIER.PrimaryShamManifestVerificationError,
        match="forbidden outcome/performance field",
    ):
        VERIFIER._assert_outcome_free_fields(manifest)


def test_rehashed_nested_manifest_mutation_fails_closed(
    verified_manifest: VerifiedManifest,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mutated = copy.deepcopy(verified_manifest.envelope)
    resolution = mutated["manifest"]["member_records"][0][
        "payload_records"
    ][0]["initial_candidate_resolutions"][0]
    resolution["role0_resolved_family"] = "mutated-family"
    resolution_body = dict(resolution)
    resolution_body.pop("resolution_sha256")
    resolution["resolution_sha256"] = VERIFIER._sha256_record(resolution_body)
    mutated["manifest_sha256"] = VERIFIER._sha256_record(
        mutated["manifest"]
    )
    raw = VERIFIER._canonical_bytes(mutated) + b"\n"

    expected_manifest = verified_manifest.envelope["manifest"]
    metrics = {
        "fixed_solver_calls": 280,
        "legacy_alias_cell_count": 80,
        "explicit_retained_cell_count": 200,
    }
    monkeypatch.setattr(VERIFIER, "_snapshot_sources", lambda: {})
    monkeypatch.setattr(
        VERIFIER,
        "_load_fixed_solver_runtime",
        lambda: object(),
    )
    monkeypatch.setattr(
        VERIFIER,
        "_expected_manifest",
        lambda _snapshot, _runtime: (expected_manifest, metrics),
    )

    with pytest.raises(
        VERIFIER.PrimaryShamManifestVerificationError,
        match="differs from independent closed reconstruction",
    ):
        VERIFIER.verify_manifest_bytes(raw)


def test_verifier_source_has_no_prohibited_import_statements() -> None:
    tree = ast.parse(VERIFIER_PATH.read_text(encoding="utf-8"))
    imported_targets: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_targets.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imported_targets.extend(
                f"{module}.{alias.name}".strip(".")
                for alias in node.names
            )

    prohibited_components = {
        "build_experiment017_primary_sham_portfolio_manifest",
        "run_experiment017_rectilinear_production_probe",
        "search_experiment017_rectilinear_sham",
        "a2_explicit_portfolio",
        "a2_joint_optimizer",
        "a2_objective",
    }
    violations = {
        target
        for target in imported_targets
        if prohibited_components.intersection(target.split("."))
    }
    assert violations == set()


def test_clean_fixed_solver_import_does_not_load_objective_module() -> None:
    tracked = (
        "waferqeq_compiler.a2_objective",
        "waferqeq_compiler.a2_joint_optimizer",
        "waferqeq_compiler.a2_explicit_portfolio",
    )
    script = "\n".join(
        (
            "import json",
            "import sys",
            f"sys.path.insert(0, {str(SRC)!r})",
            (
                "from waferqeq_compiler.lexicographic_fixed_tree "
                "import solve_fixed_tree_lexicographic_exhaustive"
            ),
            f"tracked = {tracked!r}",
            "print(json.dumps({name: name in sys.modules for name in tracked}))",
        )
    )
    completed = subprocess.run(
        [sys.executable, "-I", "-c", script],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(completed.stdout) == {
        module: False for module in tracked
    }
