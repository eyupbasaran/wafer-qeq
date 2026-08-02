from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[1]
RECORD = REPO / "provenance/d0/exp016-d0-v3-run-001-consumed-failure-record-v1.json"
INVENTORY = REPO / "provenance/d0/exp016-d0-v3-run-001-archive-inventory-v1.json"
DISCLOSURE = (
    REPO
    / "experiments/016_generic_csl_backend"
    / "D0_V3_RUN_001_CONSUMED_FAILURE_DISCLOSURE_2026-07-30.md"
)

AUTHORIZATION_KEYS = {
    "chemistry_claim",
    "compile_promotion",
    "compiler_observation",
    "cycle_claim",
    "execution",
    "independent_scientific_result",
    "materialization",
    "performance_claim",
    "production_claim",
    "runtime_launch",
    "simulator_launch",
    "timing_analysis",
    "trusted_compile",
    "wse_launch",
}


def _reject_duplicate_keys(
    pairs: Iterable[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load_canonical(path: Path) -> tuple[bytes, dict[str, Any]]:
    payload = path.read_bytes()
    assert payload.endswith(b"\n")
    assert b"\r" not in payload
    value = json.loads(
        payload.decode("ascii"),
        object_pairs_hook=_reject_duplicate_keys,
    )
    canonical = (
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
        + b"\n"
    )
    assert payload == canonical
    return payload, value


def _member_map(inventory: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {member["path"]: member for member in inventory["members"]}


def test_archive_inventory_is_canonical_complete_and_self_consistent() -> None:
    payload, inventory = _load_canonical(INVENTORY)
    assert len(payload) == 7850
    assert hashlib.sha256(payload).hexdigest() == (
        "eb171c653c8bf08b5548589bf67407e811bfb317dd231050bfa64cdd498989ff"
    )
    assert set(inventory) == {"archive", "audit", "members", "schema", "version"}
    assert inventory["schema"] == ("waferqeq.exp016.d0-v3-run-001-archive-inventory.v1")
    assert inventory["version"] == 1
    assert inventory["archive"] == {
        "path": "exp016-d0-run-001-failure-b9bd599f.tar",
        "sha256": ("888ce7c2d667261d12a6ee8d521c4d781ff45284baec2e72ae2270d8991a8c6e"),
        "size_bytes": 256000,
    }

    members = inventory["members"]
    paths = [member["path"] for member in members]
    files = [member for member in members if member["type"] == "file"]
    directories = [member for member in members if member["type"] == "directory"]
    assert paths == sorted(paths)
    assert len(paths) == len(set(paths)) == 47
    assert all(not path.startswith(("/", "\\")) for path in paths)
    assert all(".." not in Path(path).parts for path in paths)
    assert all(member["mode"] == "0600" for member in files)
    assert all(member["mode"] == "0700" for member in directories)
    assert all(
        set(member) == {"mode", "path", "sha256", "size_bytes", "type"}
        for member in files
    )
    assert all(set(member) == {"mode", "path", "type"} for member in directories)
    assert sum(member["size_bytes"] for member in files) == 169557
    assert inventory["audit"] == {
        "all_paths_safe": True,
        "all_paths_unique": True,
        "directory_count": 16,
        "file_count": 31,
        "link_count": 0,
        "member_count": 47,
        "other_type_count": 0,
        "total_file_size_bytes": 169557,
    }


def test_closure_record_is_canonical_closed_and_nonauthorizing() -> None:
    payload, record = _load_canonical(RECORD)
    assert len(payload) == 13526
    assert hashlib.sha256(payload).hexdigest() == (
        "dd681d1c396d44bce653aded5f66b572353ca41142ad658342f49afae21bbbb4"
    )
    assert set(record) == {
        "authorization",
        "campaign",
        "claim_boundary",
        "controls",
        "diagnosis",
        "disposition",
        "evidence",
        "execution",
        "recorded_at_utc",
        "result",
        "schema",
        "verification",
        "version",
    }
    assert record["schema"] == (
        "waferqeq.exp016.d0-v3-run-001-consumed-failure-record.v1"
    )
    assert record["version"] == 1
    assert set(record["authorization"]) == AUTHORIZATION_KEYS
    assert not any(record["authorization"].values())

    boundary = record["claim_boundary"]
    assert boundary["compiler_child_process_launched"] is True
    assert boundary["version_probe_child_process_launched"] is True
    assert boundary["compiler_diagnostic_observed"] is True
    assert boundary["compiler_observation_recorded"] is False
    assert boundary["source_qualification_completed"] is True
    false_observations = {
        key: value
        for key, value in boundary.items()
        if key
        not in {
            "compiler_child_process_launched",
            "compiler_diagnostic_observed",
            "source_qualification_completed",
            "version_probe_child_process_launched",
        }
    }
    assert not any(false_observations.values())

    result = record["result"]
    assert result["status"] == (
        "closed-consumed-d0-v3-compiler-rejection-and-collector-failure"
    )
    assert result["compiler_attempt_consumed"] is True
    assert result["compiler_invocations"] == 1
    assert result["version_probe_invocations"] == 1
    assert result["compiler_observation_recorded"] is False
    assert result["advances_to_f0"] is False
    assert result["independent_scientific_result_observed"] is False
    assert result["runtime_launches"] == 0
    assert result["simulator_launches"] == 0
    assert result["wse_launches"] == 0


def test_record_cross_binds_inventory_and_retained_archive_members() -> None:
    inventory_payload, inventory = _load_canonical(INVENTORY)
    _, record = _load_canonical(RECORD)
    control = record["controls"]["archive_inventory"]
    assert control["generated_post_hoc_from_immutable_archive"] is True
    assert control["size_bytes"] == len(inventory_payload)
    assert control["sha256"] == hashlib.sha256(inventory_payload).hexdigest()

    archive = record["evidence"]["archive"]
    assert archive["retained_outside_repository"] is True
    assert archive["inventory_member_count"] == len(inventory["members"])
    assert archive["inventory_size_bytes"] == len(inventory_payload)
    assert archive["inventory_sha256"] == hashlib.sha256(inventory_payload).hexdigest()
    assert archive["path"] == inventory["archive"]["path"]
    assert archive["size_bytes"] == inventory["archive"]["size_bytes"]
    assert archive["sha256"] == inventory["archive"]["sha256"]

    members = _member_map(inventory)
    bound_members = {
        "run-001/attempt.claim": record["evidence"]["one_shot_claim"],
        "run-001/exp016-d0-receipt.json": (record["evidence"]["terminal_receipt"]),
        "run-001/exp016-d0-receipt.sha256": (
            record["evidence"]["terminal_receipt_sidecar"]
        ),
        "run-001/worker/compile/development-compile-receipt.json": (
            record["evidence"]["raw_worker_receipt"]
        ),
        "run-001/worker/compile/source-package/manifest.json": {
            "sha256": record["evidence"]["source_package"]["manifest_sha256"],
            "size_bytes": record["evidence"]["source_package"]["manifest_size_bytes"],
        },
    }
    for path, evidence in bound_members.items():
        assert members[path]["size_bytes"] == evidence["size_bytes"]
        assert members[path]["sha256"] == evidence["sha256"]

    claim = record["evidence"]["one_shot_claim"]
    claim_bytes = claim["exact_ascii_text"].encode("ascii")
    assert len(claim_bytes) == claim["size_bytes"]
    assert hashlib.sha256(claim_bytes).hexdigest() == claim["sha256"]
    sidecar = record["evidence"]["terminal_receipt_sidecar"]
    terminal = record["evidence"]["terminal_receipt"]
    assert sidecar["bound_receipt_sha256"] == terminal["sha256"]


def test_compiler_fact_static_findings_and_collector_failure_stay_distinct() -> None:
    _, record = _load_canonical(RECORD)
    diagnosis = record["diagnosis"]
    primary = diagnosis["primary_compiler_failure"]
    assert primary == {
        "causal_for_compile_exit": True,
        "compiler_observed": True,
        "declaration_line": 456,
        "diagnostic": "declaration shadows builtin type",
        "import_site": {
            "diagnostic": "semantic error in module imported here",
            "line": 74,
            "path": "layout.csl",
        },
        "path": "pe.csl",
        "source_sha256": (
            "84f333779d364a6bfbd16066d4441a602f0d5e25932e6d9759497d7cd974d6ed"
        ),
        "use_lines": [480, 484],
    }
    assert diagnosis["static_same_class_findings"] == [
        {
            "causal_for_observed_compile_exit": False,
            "compiler_observed": False,
            "declaration_line": 640,
            "identification_method": ("post-run-static-inspection-of-archived-source"),
            "path": "pe.csl",
            "use_lines": [641],
        },
        {
            "causal_for_observed_compile_exit": False,
            "compiler_observed": False,
            "declaration_line": 659,
            "identification_method": ("post-run-static-inspection-of-archived-source"),
            "path": "pe.csl",
            "use_lines": [660],
        },
    ]
    secondary = diagnosis["secondary_outer_collector_failure"]
    assert secondary["code"] == "unexpected-collector-error"
    assert secondary["causal_for_compile_exit"] is False
    assert secondary["occurred_after_compiler_receipt_was_retained"] is True
    assert secondary["terminal_processes_field"] is None
    assert secondary["terminal_worker_evidence_field"] is None

    execution = record["execution"]
    assert execution["version_probe"]["exit_status"] == 0
    assert execution["version_probe"]["reported_version"] == (
        "CSL version 2.10 (Cerebras SDK)"
    )
    assert execution["compiler"]["exit_status"] == 1
    assert execution["compiler"]["invocation_count"] == 1
    assert execution["importer"] == {
        "failure_code": "unexpected-collector-error",
        "invocation_count": 1,
        "observation_record_written": False,
    }


def test_source_git_package_stream_and_verifier_evidence_are_bound() -> None:
    _, record = _load_canonical(RECORD)
    evidence = record["evidence"]

    git = evidence["git"]
    assert git["commit"] == "1e5e9efa97ee1c2c75ca785e7e824aff79c243a8"
    assert git["tree"] == "b0578401815bb35aeb9d409a0fd2ef33e9c5696d"
    assert git["source_tag_object"] == ("186db2994351d4e943b315e7b9209b687bfbdbe0")
    assert git["qualification_tag_object"] == (
        "f72887c5819e32d44c4b67db8417e0179b33576a"
    )
    assert git["clean"] is True
    assert git["detached_head"] is True

    source = evidence["source_qualification"]
    assert source["pretag"]["run_id"] == 30493650672
    assert source["pretag"]["job_id"] == 90717313541
    assert len(source["pretag"]["artifacts"]) == 3
    assert source["tagged"]["run_id"] == 30494658581
    assert source["tagged"]["job_id"] == 90720554791
    assert source["tagged"]["artifact"]["id"] == 8741108801
    assert source["tagged_artifact_local_zip"]["junit"] == {
        "errors": 0,
        "failures": 0,
        "sha256": ("e7aa019adc7bccb69f0613d6abc96489378ff6237c1d2ba773948897234abc00"),
        "skipped": 0,
        "tests": 198,
    }

    package = evidence["source_package"]
    assert package["manifest_listed_entry_count"] == 26
    assert package["archive_file_count_including_manifest"] == 27
    assert package["archive_total_bytes_including_manifest"] == 105558
    assert package["package_tree_sha256"] == (
        "8930110824dc9ffadd9bb54dc601f15bc3ab3f68ce3fb19657fba36a6f58b058"
    )
    assert package["launch_enabled"] is False

    compiler_streams = evidence["compiler_streams"]
    version_streams = evidence["version_probe_streams"]
    assert compiler_streams["stdout"]["size_bytes"] == 46
    assert compiler_streams["stderr"]["size_bytes"] == 494
    assert version_streams["stdout"]["size_bytes"] == 32
    assert version_streams["stderr"]["size_bytes"] == 0
    for streams in (compiler_streams, version_streams):
        assert streams["timed_out"] is False
        assert all(
            stream["capture_complete"] and not stream["truncated"]
            for stream in (streams["stdout"], streams["stderr"])
        )

    verifier = evidence["verifier"]
    raw = verifier["raw_capture"]
    projection = verifier["canonical_parsed_projection"]
    assert raw == {
        "bom": True,
        "encoding": "UTF-16LE",
        "line_ending": "CRLF",
        "path": "exp016-d0-run-001-live-verifier.json",
        "retained_outside_repository": True,
        "sha256": ("0e71d8a1fd15df961b67a3f012475b16ebc609d91c6c28aed33a7402589534c2"),
        "size_bytes": 1506,
    }
    assert projection == {
        "encoding": "ASCII",
        "line_ending": "LF",
        "sha256": ("e4dc0b79a4ebbd361fa1c17de208fec9418f77f00feb3eb13e3d48872d1a4e63"),
        "size_bytes": 751,
    }
    assert raw["sha256"] != projection["sha256"]
    assert verifier["parsed_authority"]["compiler_observation"] is True
    assert sum(verifier["parsed_authority"].values()) == 1
    assert record["authorization"]["compiler_observation"] is False
    assert verifier["parsed_advances_to_f0"] is False
    assert verifier["parsed_compiler_observation_recorded"] is False
    assert verifier["parsed_same_host_live_checks_performed"] is False
    assert verifier["status"] == "verified-retained-failure"
    assert (
        record["verification"]["live_checks_performed_by_retained_failure_verifier"]
        is False
    )


def test_disposition_and_disclosure_forbid_rerun_promotion_and_science() -> None:
    _, record = _load_canonical(RECORD)
    disposition = record["disposition"]
    assert disposition["d0_v3_run_permanently_consumed"] is True
    assert disposition["consumed_d0_v3_run_immutable"] is True
    assert disposition["rerun_d0_v3_permitted"] is False
    assert disposition["advance_to_f0"] is False
    assert disposition["qualification_eligible"] is False
    assert disposition["scientific_claim_permitted"] is False
    assert disposition["outcome_selection_permitted"] is False
    assert disposition["adaptive_repair_campaign"] == {
        "branch": "agent/private-d0r1-exp016-source-v1",
        "campaign_root": ("/home/ubuntu/wafer-qeq-evidence/exp016-d0r1/run-001"),
        "classification": "D0R1",
        "fresh_compiler_observation_required": True,
        "qualification_tag": "private-d0r1-exp016-qualified-v1",
        "source_tag": "private-d0r1-exp016-source-v1",
    }

    text = DISCLOSURE.read_text(encoding="ascii")
    for required in (
        "line 456 was compiler-observed",
        "Lines 640 and 659 were identified only by static inspection",
        "unexpected-collector-error",
        "It did not cause the compiler rejection.",
        "raw capture is 1,506-byte UTF-16LE",
        "canonical parsed projection is 751-byte ASCII JSON plus LF",
        "permanently consumed",
        "No rerun",
        "does not advance to F0",
        "compiler_observation_recorded: false",
        "historical scope is not new or continuing authorization",
        "advances_to_f0: false",
        "D0R1 adaptive repair",
    ):
        assert required in text


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("archive_member_content_rehashed", True),
        ("archive_paths_safe_and_unique", True),
        ("archive_required_for_repository_tests", False),
        ("remote_state_queried_for_this_record", False),
        ("verifier_advances_to_f0", False),
    ],
)
def test_verification_boundary_is_explicit(key: str, expected: bool) -> None:
    _, record = _load_canonical(RECORD)
    assert record["verification"][key] is expected
