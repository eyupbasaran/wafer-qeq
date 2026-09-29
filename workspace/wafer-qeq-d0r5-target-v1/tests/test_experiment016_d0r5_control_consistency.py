"""Cross-control consistency checks for the prospective D0R5 lineage."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, relative: str) -> object:
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


RUNNER = _load(
    "_waferqeq_test_d0r5_consistency_runner",
    "tools/run_exp016_d0r5_target_compile_v1.py",
)
GENERATOR = _load(
    "_waferqeq_test_d0r5_consistency_generator",
    "tools/generate_exp016_d0r5_target_compile_plan_v1.py",
)
VERIFIER = _load(
    "_waferqeq_test_d0r5_consistency_verifier",
    "tools/verify_exp016_d0r5_target_compile_receipt_v1.py",
)
BUILDER = _load(
    "_waferqeq_test_d0r5_consistency_builder",
    "tools/build_exp016_d0r5_target_compile_closure_record_v1.py",
)
PLAN_PATH = ROOT / "provenance/d0r5/exp016-d0r5-target-compile-plan-v1.json"
CLOSURE_SCHEMA_PATH = (
    ROOT / "provenance/d0r5/exp016-d0r5-target-compile-closure-schema-v1.json"
)
SEAL_SCHEMA_PATH = (
    ROOT
    / "provenance/d0r5/"
    "exp016-d0r5-core-evidence-seal-manifest-schema-v1.json"
)


def test_runner_generator_and_verifier_accept_the_same_canonical_plan() -> None:
    raw = PLAN_PATH.read_bytes()
    plan = json.loads(raw)
    assert raw == GENERATOR.canonical_plan_bytes()
    RUNNER._validate_plan_closed(plan)
    VERIFIER._validate_plan(plan)
    assert RUNNER.UMASK_POLICY == GENERATOR.UMASK_POLICY == VERIFIER.UMASK_POLICY
    assert plan["environment"]["umask"] == RUNNER.UMASK_POLICY


def test_all_fresh_interfaces_are_v1_and_d0r5_namespaced() -> None:
    assert RUNNER.PLAN_VERSION == VERIFIER.PLAN_VERSION == 1
    assert RUNNER.RECEIPT_VERSION == VERIFIER.RECEIPT_VERSION == 1
    assert VERIFIER.RESULT_VERSION == 1
    assert BUILDER.VERSION == BUILDER.RECEIPT_VERSION == 1
    assert BUILDER.VERIFICATION_VERSION == 1
    assert BUILDER.CORE_SEAL_MANIFEST_VERSION == 1
    assert RUNNER.RECEIPT_NAME == VERIFIER.RECEIPT_NAME == BUILDER.RECEIPT_NAME
    assert RUNNER.RECEIPT_NAME == "exp016-d0r5-target-compile-receipt.json"
    assert RUNNER.TARGET_SOURCE_TAG == VERIFIER.TARGET_SOURCE_TAG
    assert RUNNER.TARGET_SOURCE_TAG == "private-d0r5-exp016-target-source-v1"
    assert BUILDER.TARGET_SOURCE_TAG == RUNNER.TARGET_SOURCE_TAG
    assert "exp016-d0r5-target-compile-v1" in RUNNER.TARGET_CAMPAIGN_ROOT_TEXT


def test_builder_pins_the_exact_current_d0r5_verifier() -> None:
    payload = (ROOT / BUILDER.VERIFIER_RELATIVE_PATH).read_bytes()
    assert hashlib.sha256(payload).hexdigest() == BUILDER.VERIFIER_SHA256
    assert BUILDER.VERIFIER_RELATIVE_PATH.as_posix() == (
        "tools/verify_exp016_d0r5_target_compile_receipt_v1.py"
    )


def test_closure_and_seal_policies_match_plan_and_builder() -> None:
    plan = json.loads(PLAN_PATH.read_bytes())
    closure = plan["closure_policy"]
    assert closure["schema"] == BUILDER.SCHEMA
    assert closure["version"] == BUILDER.VERSION
    assert closure["builder_path"] == BUILDER.BUILDER_RELATIVE_PATH.as_posix()
    assert closure["schema_path"] == BUILDER.SCHEMA_RELATIVE_PATH.as_posix()
    assert closure["core_seal"] == BUILDER.CORE_SEAL_POLICY
    assert closure["required_verification_modes"] == ["offline", "same-host"]
    assert closure["successful_receipt_required_for_positive_closure"] is True


@pytest.mark.parametrize("path", [CLOSURE_SCHEMA_PATH, SEAL_SCHEMA_PATH])
def test_json_schema_is_well_formed(path: Path) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(path.read_bytes())
    jsonschema.Draft202012Validator.check_schema(schema)


def test_output_permission_reason_is_closed_in_runner_and_verifier() -> None:
    assert "output-writable-by-others" in RUNNER.TERMINAL_REASON_GROUPS["output"]
    assert "output-writable-by-others" in VERIFIER.TERMINAL_REASON_GROUPS["output"]
    preclaim = RUNNER.PRECLAIM_FAILURE_POLICY["allowed_failures"]
    assert sum(row["code"] == "runner-umask-mismatch" for row in preclaim) == 1
