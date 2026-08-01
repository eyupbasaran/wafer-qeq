from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GENERATOR_PATH = ROOT / "tools/generate_exp016_d0r2_generic_compat_plan_v2.py"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r2_plan_v2_source",
    GENERATOR_PATH,
)
assert SPEC is not None and SPEC.loader is not None
PLAN_SOURCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PLAN_SOURCE)

EXPECTED_PLAN_SHA256 = (
    "709c411bad1861f41455cf047bce4f4c078a5d578d9d926e525f44db3144ba39"
)
HISTORICAL_V1_SHA256 = {
    "experiments/016_generic_csl_backend/"
    "D0R2_GENERIC_COMPATIBILITY_RECOVERY_PROTOCOL_2026-07-30.md": (
        "ba6b3f32e689d8709e85dad56c0225c2a7fa43e2a70473bc96105c45c357040f"
    ),
    "experiments/016_generic_csl_backend/d0r2_compat_v1/README.md": (
        "791ddb248a198344baf81d918730513f91c6b7a93854b6ada87063a7b4918f75"
    ),
    "provenance/d0r2/exp016-d0r2-generic-compat-probe-plan-v1.json": (
        "7d951911c29645e5feb5fdc1cced9051c8646346769e353bf1bbc778e38470c5"
    ),
    "provenance/d0r2/exp016-d0r2-v1-preclaim-failure-record-v1.json": (
        "08e07dce245cdc02f0f6c18dab11c3a7c9ca7f094b88a8a564fa2e06a1bf3309"
    ),
}


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def test_plan_v2_regenerates_twice_as_exact_canonical_ascii_lf() -> None:
    first = PLAN_SOURCE.canonical_plan_bytes()
    second = PLAN_SOURCE.canonical_plan_bytes()
    retained = PLAN_SOURCE.PLAN_PATH.read_bytes()

    assert first == second == retained
    assert sha256(first) == EXPECTED_PLAN_SHA256
    assert PLAN_SOURCE.canonical_plan_sha256() == EXPECTED_PLAN_SHA256
    assert first.endswith(b"\n")
    assert first.count(b"\n") == 1
    assert b"\r" not in first
    assert not first.startswith(b"\xef\xbb\xbf")
    first.decode("ascii")

    parsed = json.loads(first)
    assert first == PLAN_SOURCE.canonical_json_bytes(parsed) + b"\n"
    assert parsed == PLAN_SOURCE.build_plan_v2()


def test_plan_v2_namespace_schemas_and_tag_fields_are_exact() -> None:
    plan = PLAN_SOURCE.build_plan_v2()
    assert plan["schema"] == PLAN_SOURCE.PLAN_SCHEMA
    assert plan["version"] == 2
    assert plan["campaign_root"] == (
        "/home/ubuntu/wafer-qeq-evidence/exp016-d0r2-compat-v2/run-001"
    )
    assert plan["claim_policy"]["attempt_claim_text"] == (
        "waferqeq-exp016-d0r2-compat-v2-attempt run-001\n"
    )
    assert plan["git_custody"]["sole_annotated_tag"] == (
        "private-d0r2-exp016-compat-source-v2"
    )
    assert plan["git_custody"]["message_field_order"] == list(
        PLAN_SOURCE.TAG_FIELD_ORDER
    )
    assert plan["sdk_readiness"]["schema"] == (
        "waferqeq.exp016.d0r2-sdk-readiness.v1"
    )
    assert PLAN_SOURCE.RECEIPT_SCHEMA.endswith("receipt.v2")
    assert PLAN_SOURCE.RECEIPT_VERSION == 2
    assert PLAN_SOURCE.VERIFICATION_SCHEMA.endswith("verification.v2")
    assert PLAN_SOURCE.VERIFICATION_VERSION == 2

    encoded = PLAN_SOURCE.canonical_json_bytes(plan)
    for stale in (
        b"wafer-qeq-d0r2-source-v1",
        b"exp016-d0r2-compat-v1",
        b"d0r2-generic-compat-probe-plan-v1",
        b"d0r2-generic-compatibility-receipt.v1",
        b"d0r2-generic-compatibility-verification.v1",
        b"private-d0r2-exp016-compat-source-v1",
    ):
        assert stale not in encoded


def test_plan_v2_preclaim_and_closure_policies_are_closed() -> None:
    plan = PLAN_SOURCE.build_plan_v2()
    assert plan["preclaim_failure_policy"] == {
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
        "schema": "waferqeq.exp016.d0r2-preclaim-failure.v1",
        "status": "sdk-readiness-record-rejected",
    }
    assert plan["closure_policy"] == {
        "advances_to_d0r2_target_compile": False,
        "builder_path": "tools/build_exp016_d0r2_compat_closure_record.py",
        "nonadvancing": True,
        "output_path": (
            "provenance/d0r2/exp016-d0r2-compat-v2-run-001-record-v1.json"
        ),
        "required_verification_modes": ["offline", "same-host"],
        "schema": (
            "waferqeq.experiment016.d0r2-generic-compatibility-closure.v1"
        ),
        "schema_path": (
            "provenance/d0r2/"
            "exp016-d0r2-generic-compat-closure-schema-v1.json"
        ),
        "successful_receipt_required": True,
        "version": 1,
    }
    assert set(plan["repository_controls"]) == {
        "closure_builder",
        "closure_schema",
        "readiness",
        "runner",
        "verifier",
        "version_probe",
    }
    for name in (
        "closure_builder",
        "closure_schema",
        "readiness",
        "runner",
        "verifier",
    ):
        assert plan["repository_controls"][name][
            "identity_bound_by_annotated_tag_and_receipt"
        ] is True

    assert not any(
        key in plan["git_custody"] for key in ("commit", "tree", "tag_object")
    )
    assert not any(
        key.endswith("sha256")
        for key in plan["repository_controls"]["closure_builder"]
    )
    assert not any(
        key.endswith("sha256")
        for key in plan["repository_controls"]["closure_schema"]
    )


@pytest.mark.parametrize(
    ("section", "key"),
    [
        ("preclaim_failure_policy", "attempt_consumed"),
        ("preclaim_failure_policy", "schema"),
        ("closure_policy", "nonadvancing"),
        ("closure_policy", "schema_path"),
    ],
)
def test_policy_mutations_change_canonical_plan(
    section: str,
    key: str,
) -> None:
    expected = PLAN_SOURCE.build_plan_v2()
    mutated = copy.deepcopy(expected)
    mutated[section][key] = "mutated"
    assert PLAN_SOURCE.canonical_json_bytes(mutated) != (
        PLAN_SOURCE.canonical_json_bytes(expected)
    )


def test_v2_csl_controls_are_byte_identical_to_v1() -> None:
    plan = PLAN_SOURCE.build_plan_v2()
    v1 = ROOT / "experiments/016_generic_csl_backend/d0r2_compat_v1"
    v2 = ROOT / "experiments/016_generic_csl_backend/d0r2_compat_v2"
    for name, expected in sorted(plan["source_files"].items()):
        historical = (v1 / name).read_bytes()
        prospective = (v2 / name).read_bytes()
        assert prospective == historical
        assert len(prospective) == expected["size_bytes"]
        assert sha256(prospective) == expected["sha256"]
        assert b"D0R1" in prospective
        assert b"\r" not in prospective
        prospective.decode("ascii")


def test_historical_v1_provenance_bytes_are_immutable() -> None:
    for relative, expected in HISTORICAL_V1_SHA256.items():
        payload = (ROOT / relative).read_bytes()
        assert sha256(payload) == expected

    plan_v1 = json.loads(
        (
            ROOT
            / "provenance/d0r2/exp016-d0r2-generic-compat-probe-plan-v1.json"
        ).read_bytes()
    )
    assert plan_v1["schema"].endswith("plan.v1")
    assert plan_v1["git_custody"]["sole_annotated_tag"] == (
        "private-d0r2-exp016-compat-source-v1"
    )
    assert plan_v1["d0r1_predecessor"] == PLAN_SOURCE.D0R1_PREDECESSOR
