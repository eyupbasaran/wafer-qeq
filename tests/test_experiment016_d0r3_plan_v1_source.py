from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GENERATOR_PATH = ROOT / "tools/generate_exp016_d0r3_generic_compat_plan_v1.py"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r3_plan_v1_source",
    GENERATOR_PATH,
)
assert SPEC is not None and SPEC.loader is not None
PLAN_SOURCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PLAN_SOURCE)

EXPECTED_PLAN_SHA256 = (
    "7308d2359f4a740297b301abb4b0a06d802c0ca9a3ecfa4826407585b06dbfed"
)
HISTORICAL_D0R2_SHA256 = {
    "provenance/d0r2/exp016-d0r2-generic-compat-probe-plan-v2.json": (
        "709c411bad1861f41455cf047bce4f4c078a5d578d9d926e525f44db3144ba39"
    ),
    "tools/run_exp016_d0r2_generic_compat_probe.py": (
        "389392ad68312fe870cfb0caa2c90a7bebd391866fe472141ed5e595267c9ac5"
    ),
    "tools/verify_exp016_d0r2_generic_compat_receipt.py": (
        "eefabd745ba140a9132b09c22009ae194c0b6ffc8227eedc5aa07e166dc659f5"
    ),
}


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def diff_paths(old: object, new: object, path: tuple[str, ...] = ()) -> set[str]:
    if type(old) is not type(new):
        return {"/".join(path)}
    if isinstance(old, dict):
        changed: set[str] = set()
        for key in set(old) | set(new):
            child = (*path, key)
            if key not in old or key not in new:
                changed.add("/".join(child))
            else:
                changed |= diff_paths(old[key], new[key], child)
        return changed
    if isinstance(old, list):
        changed = set()
        if len(old) != len(new):
            changed.add("/".join((*path, "<length>")))
        for index, (old_item, new_item) in enumerate(zip(old, new, strict=False)):
            changed |= diff_paths(old_item, new_item, (*path, str(index)))
        return changed
    return set() if old == new else {"/".join(path)}


def test_plan_v1_regenerates_twice_as_exact_canonical_ascii_lf() -> None:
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
    assert parsed == PLAN_SOURCE.build_plan_v1()


def test_plan_v1_namespace_schemas_and_claim_are_exact() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    assert plan["schema"] == "waferqeq.exp016.d0r3-generic-compatibility-plan.v1"
    assert plan["version"] == 1
    assert plan["campaign_root"] == (
        "/home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001"
    )
    assert plan["claim_policy"] == {
        "attempt_claim_name": "attempt.claim",
        "attempt_claim_text": (
            "waferqeq-exp016-d0r3-compat-v1-attempt run-001\n"
        ),
        "fresh_o_excl_required": True,
        "outcome_selection_permitted": False,
        "rerun_permitted": False,
    }
    assert plan["git_custody"]["sole_annotated_tag"] == (
        "private-d0r3-exp016-compat-source-v1"
    )
    assert plan["git_custody"]["message_narrative"] == (
        "WaferQEq Experiment016 D0R3 generic compatibility source v1."
    )
    assert PLAN_SOURCE.RECEIPT_SCHEMA.endswith("receipt.v1")
    assert PLAN_SOURCE.RECEIPT_VERSION == 1
    assert PLAN_SOURCE.VERIFICATION_SCHEMA.endswith("verification.v1")
    assert PLAN_SOURCE.VERIFICATION_VERSION == 1


def test_plan_changes_only_the_prospective_lineage_policy() -> None:
    predecessor = json.loads(
        (
            ROOT
            / "provenance/d0r2/exp016-d0r2-generic-compat-probe-plan-v2.json"
        ).read_bytes()
    )
    plan = PLAN_SOURCE.build_plan_v1()
    policy = plan["launcher_custody"]
    assert policy["sdk_debug_shell_compile_descendant_required"] is True
    assert policy["sdk_debug_shell_required_exec_state"] == "in-sif-python"
    assert policy["sdk_debug_shell_compile_exec_states"] == [
        {
            "argv": [
                "/usr/bin/env",
                "python",
                "/cbcore/bin/sdk_debug_shell",
                "compile",
                *PLAN_SOURCE.COMPILE_ARGV[1:],
            ],
            "executable": "/usr/bin/env",
            "name": "in-sif-env",
        },
        {
            "argv": [
                "python",
                "/cbcore/bin/sdk_debug_shell",
                "compile",
                *PLAN_SOURCE.COMPILE_ARGV[1:],
            ],
            "executable": PLAN_SOURCE.IN_SIF_PYTHON_EXECUTABLE_TEXT,
            "name": "in-sif-python",
        },
    ]
    assert plan["compile_argv"] == list(PLAN_SOURCE.COMPILE_ARGV)
    assert plan["compiler_invocations"] == 1
    assert plan["launch_counts"] == {"runtime": 0, "simulator": 0, "wse": 0}
    assert diff_paths(predecessor, plan) == {
        "campaign_root",
        "claim_policy/attempt_claim_text",
        "closure_policy/advances_to_d0r2_target_compile",
        "closure_policy/advances_to_d0r3_target_compile",
        "closure_policy/builder_path",
        "closure_policy/output_path",
        "closure_policy/schema",
        "closure_policy/schema_path",
        "d0r1_predecessor",
        "d0r2_predecessor",
        "environment/literal/APPTAINER_CACHEDIR",
        "environment/literal/APPTAINER_TMPDIR",
        "environment/literal/HOME",
        "environment/literal/TMPDIR",
        "environment/sha256",
        "external_controls/13/resolved_path",
        "git_custody/message_narrative",
        "git_custody/sole_annotated_tag",
        "launcher_custody/sdk_debug_shell_compile_argv",
        "launcher_custody/sdk_debug_shell_compile_exec_states",
        "launcher_custody/sdk_debug_shell_required_exec_state",
        "preclaim_failure_policy/schema",
        "repository_controls/closure_builder/path",
        "repository_controls/closure_schema/path",
        "repository_controls/runner/path",
        "repository_controls/verifier/path",
        "schema",
        "version",
    }


def test_d0r2_negative_predecessor_is_exact_and_nonadvancing() -> None:
    predecessor = PLAN_SOURCE.build_plan_v1()["d0r2_predecessor"]
    assert predecessor == PLAN_SOURCE.D0R2_PREDECESSOR
    assert predecessor["attempt_consumed"] is True
    assert predecessor["compatibility_established"] is False
    assert predecessor["qualifying"] is False
    assert predecessor["nonadvancing"] is True
    assert predecessor["compiler_exit_status"] == 0
    assert predecessor["reason_codes"] == ["process-monitor-anomaly"]
    assert predecessor["launch_counts"] == {
        "runtime": 0,
        "simulator": 0,
        "wse": 0,
    }


def test_d0r3_csl_controls_are_byte_identical_to_d0r2_v2() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    predecessor = ROOT / "experiments/016_generic_csl_backend/d0r2_compat_v2"
    prospective = ROOT / "experiments/016_generic_csl_backend/d0r3_compat_v1"
    for name, expected in sorted(plan["source_files"].items()):
        old = (predecessor / name).read_bytes()
        new = (prospective / name).read_bytes()
        assert new == old
        assert len(new) == expected["size_bytes"]
        assert sha256(new) == expected["sha256"]
        assert b"D0R1" in new
        assert b"\r" not in new
        new.decode("ascii")


def test_frozen_d0r2_inputs_remain_byte_identical() -> None:
    for relative, expected in HISTORICAL_D0R2_SHA256.items():
        assert sha256((ROOT / relative).read_bytes()) == expected


@pytest.mark.parametrize(
    ("section", "key"),
    (
        ("claim_policy", "rerun_permitted"),
        ("closure_policy", "nonadvancing"),
        ("launcher_custody", "sdk_debug_shell_required_exec_state"),
        ("preclaim_failure_policy", "attempt_consumed"),
    ),
)
def test_policy_mutations_change_canonical_plan(section: str, key: str) -> None:
    expected = PLAN_SOURCE.build_plan_v1()
    mutated = copy.deepcopy(expected)
    mutated[section][key] = "mutated"
    assert PLAN_SOURCE.canonical_json_bytes(mutated) != (
        PLAN_SOURCE.canonical_json_bytes(expected)
    )
