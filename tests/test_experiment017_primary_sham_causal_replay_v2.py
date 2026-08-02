"""Synthetic, non-executing tests for privacy-safe causal replay v2."""

from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

import pytest

from tools import run_experiment017_primary_sham_causal_followups_v2 as runner
from tools import verify_experiment017_primary_sham_causal_replays_v2 as replay


def _known_private_source_paths() -> frozenset[str]:
    return frozenset(
        {
            "docs/hardware/" + "EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md",
            "docs/paper/"
            + "EXPERIMENT017_PRIMARY_SHAM_CAUSAL_FOLLOWUP_ROADMAP_V1_"
            + "2026-07-27.md",
            "experiments/009_exact_schedule_oracle/evidence/"
            + "m4-fixed-tree-19/controller.json",
            "experiments/017_a2_critical_pair_development/"
            + "hardware_contract_closure_plan_"
            + "v1.json",
            "experiments/017_a2_critical_pair_development/"
            + "primary_sham_causal_followup_protocol_"
            + "v1.json",
            "tools/build_experiment017_primary_sham_causal_followup_protocol_"
            + "v1.py",
            "tools/verify_experiment017_primary_sham_causal_followup_protocol_"
            + "v1.py",
        }
    )


def _closure(digit: str = "1") -> dict[str, Any]:
    files = [
        {
            "byte_count": 6012,
            "path": runner.DISCLOSURE_RELATIVE_PATH.as_posix(),
            "sha256": runner.DISCLOSURE_FILE_SHA256,
        },
        {
            "byte_count": 1,
            "path": "synthetic/source.py",
            "sha256": digit * 64,
        },
    ]
    environment = {"schema": "synthetic-environment", "version": 2}
    payload = {"files": files, "runtime_environment": environment}
    return {
        "closure_sha256": runner.sha256_record(payload),
        "closure_sha256_scope": (
            "sha256-of-canonical-causal-execution-source-files-and-"
            "runtime-environment-v2"
        ),
        "file_count": 2,
        "files": files,
        "runtime_environment": environment,
    }


def _digest(ordinal: int, raw_tag: str = "source") -> dict[str, Any]:
    record = {"ordinal": ordinal, "tag": raw_tag}
    return {
        "ordinal": ordinal,
        "record_sha256": runner.sha256_record(record),
        "shard_file_sha256": runner.sha256_bytes(
            runner.canonical_json_bytes(record) + b"\n"
        ),
    }


def test_selection_is_outcome_blind_deterministic_and_unit_complete() -> None:
    first = {
        design: replay._selection_record(design) for design in replay.REPLAY_DESIGNS
    }
    second = {
        design: replay._selection_record(design) for design in replay.REPLAY_DESIGNS
    }
    assert first == second
    assert first[runner.DESIGN_S]["selected_ordinal_count"] == 16
    assert first[runner.DESIGN_M]["selected_ordinal_count"] == 16
    assert (
        first[runner.DESIGN_L]["ordered_ordinals"]
        == first[runner.DESIGN_L_NEW_SHAM]["ordered_ordinals"]
    )
    for design, record in first.items():
        assert record["outcome_or_shard_input_count"] == 0
        group_size = replay.GROUP_SIZE[design]
        for group in record["execution_ranges"]:
            assert group["end_ordinal"] - group["start_ordinal"] + 1 == group_size


def test_one_campaign_is_explicitly_replay_not_tested() -> None:
    closure = _closure()
    selection = replay._selection_record(runner.DESIGN_S)
    source_index = [
        {
            "filename": (f"s-restricted-fixed-state-outcome-{ordinal:04d}.json"),
            "ordinal": ordinal,
            "outcome_record_sha256": "1" * 64,
            "outcome_status": "failed",
            "record_sha256": "2" * 64,
            "shard_file_sha256": "3" * 64,
        }
        for ordinal in selection["ordered_ordinals"]
    ]
    body = replay._verification_record_from_verified(
        runner.DESIGN_S,
        selection=selection,
        source_snapshot={
            "audit_record_sha256": "4" * 64,
            "execution_source_closure": closure,
        },
        source_index=source_index,
        replay_snapshot=None,
        comparison=None,
        all_equal=None,
        verifier_source_bytes=b"synthetic-verifier",
    )
    comparison = body["byte_comparison"]
    assert body["status"] == "replay-not-tested-selection-only"
    assert comparison["comparison_performed"] is False
    assert comparison["deterministic_replay_tested"] is False
    assert comparison["deterministic_replay_verified"] is False
    assert body["selection_alone_establishes_deterministic_replay"] is False


def test_full_denominator_bytes_required_for_replay_verification(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    design = runner.DESIGN_S
    monkeypatch.setitem(runner.CELL_COUNTS, design, 2)
    source_digests = [_digest(0, "zero"), _digest(1, "one")]
    replay_digests = [_digest(0, "zero"), _digest(1, "one")]
    comparisons, equal = replay._comparison_records(
        source_digests,
        replay_digests,
        [True, True],
        design,
    )
    assert equal is True
    assert len(comparisons) == 2
    with pytest.raises(replay.CausalReplayVerificationError):
        replay._comparison_records(
            source_digests[:1],
            replay_digests[:1],
            [True],
            design,
        )
    replay_digests[1] = _digest(1, "different")
    comparisons, equal = replay._comparison_records(
        source_digests,
        replay_digests,
        [True, False],
        design,
    )
    assert equal is False
    assert comparisons[1]["canonical_shard_bytes_equal"] is False


def test_source_drift_fails_before_byte_comparison() -> None:
    selection = replay._selection_record(runner.DESIGN_S)
    with pytest.raises(
        replay.CausalReplayVerificationError,
        match="execution closures differ",
    ):
        replay._verification_record_from_verified(
            runner.DESIGN_S,
            selection=selection,
            source_snapshot={
                "audit_record_sha256": "1" * 64,
                "execution_source_closure": _closure("1"),
            },
            source_index=[
                {
                    "filename": (
                        f"s-restricted-fixed-state-outcome-{ordinal:04d}.json"
                    ),
                    "ordinal": ordinal,
                    "outcome_record_sha256": "3" * 64,
                    "outcome_status": "completed",
                    "record_sha256": "4" * 64,
                    "shard_file_sha256": "5" * 64,
                }
                for ordinal in selection["ordered_ordinals"]
            ],
            replay_snapshot={
                "audit_record_sha256": "2" * 64,
                "execution_source_closure": _closure("2"),
            },
            comparison=[],
            all_equal=True,
            verifier_source_bytes=b"synthetic",
        )


def test_same_campaign_path_cannot_be_called_replay(tmp_path: Path) -> None:
    campaign = tmp_path / "campaign"
    campaign.mkdir()
    with pytest.raises(
        replay.CausalReplayVerificationError,
        match="physically distinct",
    ):
        replay.publish_replay_verification(
            campaign,
            runner.DESIGN_S,
            tmp_path / "verification.json",
            replay_campaign_root=campaign,
        )


def test_replay_rejects_hardlinked_source_shard(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    design = runner.DESIGN_S
    monkeypatch.setitem(runner.CELL_COUNTS, design, 1)
    source_root = tmp_path / "source"
    replay_root = tmp_path / "replay"
    (source_root / "shards").mkdir(parents=True)
    (replay_root / "shards").mkdir(parents=True)
    filename = "s-restricted-fixed-state-outcome-0000.json"
    source_path = source_root / "shards" / filename
    replay_path = replay_root / "shards" / filename
    source_path.write_text("{}", encoding="ascii")
    try:
        os.link(source_path, replay_path)
    except OSError as error:
        pytest.skip(f"hardlinks unavailable: {error}")
    with pytest.raises(
        replay.CausalReplayVerificationError,
        match="same filesystem object",
    ):
        replay._reject_shared_shard_files(
            {"root": source_root},
            {"root": replay_root},
            design,
        )


def test_replay_inventory_enforces_campaign_entry_and_byte_budgets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "campaign"
    shards = root / "shards"
    shards.mkdir(parents=True)
    for ordinal in (0, 1):
        (shards / f"s-restricted-fixed-state-outcome-{ordinal:04d}.json").write_text(
            "{}", encoding="ascii"
        )
    monkeypatch.setattr(replay, "MAX_CAMPAIGN_SHARD_ENTRIES", 1)
    with pytest.raises(replay.CausalReplayVerificationError, match="entry budget"):
        replay._exact_paths(root, runner.DESIGN_S, [0, 1])
    monkeypatch.setattr(replay, "MAX_CAMPAIGN_SHARD_ENTRIES", 1120)
    monkeypatch.setattr(replay, "MAX_CAMPAIGN_TOTAL_SHARD_BYTES", 1)
    (shards / "s-restricted-fixed-state-outcome-0001.json").unlink()
    with pytest.raises(replay.CausalReplayVerificationError, match="byte budget"):
        replay._exact_paths(root, runner.DESIGN_S, [0])


def test_exact_replay_inventory_rejects_extra_and_symlink(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "campaign"
    shards = root / "shards"
    shards.mkdir(parents=True)
    filename = "s-restricted-fixed-state-outcome-0000.json"
    (shards / filename).write_text("{}", encoding="ascii")
    assert replay._exact_paths(root, runner.DESIGN_S, [0])
    (shards / "extra.json").write_text("{}", encoding="ascii")
    with pytest.raises(replay.CausalReplayVerificationError):
        replay._exact_paths(root, runner.DESIGN_S, [0])
    (shards / "extra.json").unlink()
    (shards / filename).unlink()
    target = shards / "target.json"
    target.write_text("{}", encoding="ascii")
    link = shards / filename
    try:
        link.symlink_to(target)
    except OSError:
        link.write_text("{}", encoding="ascii")
        original_is_symlink = Path.is_symlink
        monkeypatch.setattr(
            Path,
            "is_symlink",
            lambda self: self == link or original_is_symlink(self),
        )
    target.unlink()
    with pytest.raises(replay.CausalReplayVerificationError):
        replay._exact_paths(root, runner.DESIGN_S, [0])


def test_replay_source_has_no_runner_execution_call() -> None:
    source = replay.VERIFIER_PATH.read_text(encoding="utf-8")
    assert "runner.run_ordinals(" not in source
    assert "runner._execute_design_cell(" not in source
    assert "runner._validate_resume(" not in source
    assert "shard_validator.validate_shard_bytes(" in source
    forbidden = (
        "primary_sham_causal_followup_protocol_" + "v1.json",
        "primary_sham_causal_followup_protocol_verification_" + "v1.json",
        "experiment017-primary-sham-local-windows-campaign-a-" + "v1",
        "verify_experiment017_primary_sham_causal_replays as",
        "AppData" + "/Local/Temp",
    )
    assert all(item not in source for item in forbidden)


def test_v2_selection_protocol_plans_privacy_and_census_are_exact(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    replay._assert_privacy_v2_contract()
    expected = {
        runner.DESIGN_S: [
            204,
            205,
            206,
            207,
            724,
            725,
            726,
            727,
            1000,
            1001,
            1002,
            1003,
            1104,
            1105,
            1106,
            1107,
        ],
        runner.DESIGN_M: [
            274,
            275,
            318,
            319,
            386,
            387,
            544,
            545,
            610,
            611,
            874,
            875,
            1008,
            1009,
            1062,
            1063,
        ],
        runner.DESIGN_L: [
            19,
            50,
            75,
            101,
            148,
            186,
            188,
            206,
            249,
            305,
            321,
            384,
            411,
            444,
            515,
            520,
        ],
        runner.DESIGN_L_NEW_SHAM: [
            19,
            50,
            75,
            101,
            148,
            186,
            188,
            206,
            249,
            305,
            321,
            384,
            411,
            444,
            515,
            520,
        ],
    }
    for design, ordinals in expected.items():
        record = replay._selection_record(design)
        assert record["ordered_ordinals"] == ordinals
        assert record["version"] == 2
        assert record["protocol_version"] == 2
        assert record["shard_version"] == 2
        assert record["plan_sha256"] == replay.FROZEN_PLAN_SHA256[design]
        assert record["registered_new_execution_cell_denominator"] == 3360
        assert record["campaign_a_privacy_custody"] == (replay.PRIVACY_CUSTODY_BOUNDARY)
    monkeypatch.setattr(runner, "PROTOCOL_SHA256", "0" * 64)
    with pytest.raises(replay.CausalReplayVerificationError, match="privacy-v2"):
        replay._selection_record(runner.DESIGN_S)


def test_v2_selected_index_rejects_missing_duplicate_reorder_and_tamper() -> None:
    design = runner.DESIGN_S
    selection = replay._selection_record(design)
    index = [
        {
            "filename": f"s-restricted-fixed-state-outcome-{ordinal:04d}.json",
            "ordinal": ordinal,
            "outcome_record_sha256": "1" * 64,
            "outcome_status": "completed",
            "record_sha256": "2" * 64,
            "shard_file_sha256": "3" * 64,
        }
        for ordinal in selection["ordered_ordinals"]
    ]
    assert (
        replay._validate_selected_index(
            index,
            design_id=design,
            selection=selection,
        )
        == index
    )
    mutations = []
    mutations.append(index[:-1])
    duplicated = copy.deepcopy(index)
    duplicated[1] = copy.deepcopy(duplicated[0])
    mutations.append(duplicated)
    mutations.append(list(reversed(index)))
    tampered = copy.deepcopy(index)
    tampered[0]["record_sha256"] = "not-a-digest"
    mutations.append(tampered)
    for mutation in mutations:
        with pytest.raises(replay.CausalReplayVerificationError):
            replay._validate_selected_index(
                mutation,
                design_id=design,
                selection=selection,
            )


def test_v2_replay_plan_order_duplicate_and_hash_tampering_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    design = runner.DESIGN_M
    cells = [{"ordinal": ordinal} for ordinal in range(1120)]
    plan = {"cells": cells, "plan_sha256": replay.FROZEN_PLAN_SHA256[design]}
    monkeypatch.setattr(runner, "_mode_plan", lambda _context, _design: plan)
    assert replay._plan_for({}, design) is plan
    duplicate = copy.deepcopy(plan)
    duplicate["cells"][1]["ordinal"] = 0
    monkeypatch.setattr(runner, "_mode_plan", lambda _context, _design: duplicate)
    with pytest.raises(replay.CausalReplayVerificationError, match="identity changed"):
        replay._plan_for({}, design)
    tampered = copy.deepcopy(plan)
    tampered["plan_sha256"] = "0" * 64
    monkeypatch.setattr(runner, "_mode_plan", lambda _context, _design: tampered)
    with pytest.raises(replay.CausalReplayVerificationError, match="identity changed"):
        replay._plan_for({}, design)


def test_v2_replay_closure_rejects_private_or_tampered_sources() -> None:
    closure = _closure()
    assert replay._validate_closure(closure) == closure
    files = closure["files"]
    with pytest.raises(replay.CausalReplayVerificationError, match="unique sanitized"):
        replay._validate_privacy_safe_source_paths(files[1:])
    tampered = copy.deepcopy(files)
    tampered[0]["sha256"] = "0" * 64
    with pytest.raises(replay.CausalReplayVerificationError, match="binding changed"):
        replay._validate_privacy_safe_source_paths(tampered)
    diagnostic = copy.deepcopy(files)
    diagnostic[1]["path"] = "diagnostics/" + "private-campaign-a/raw.json"
    with pytest.raises(replay.CausalReplayVerificationError, match="private"):
        replay._validate_privacy_safe_source_paths(diagnostic)
    absolute = copy.deepcopy(files)
    absolute[1]["path"] = "C:/" + "Users/owner/private.json"
    with pytest.raises(replay.CausalReplayVerificationError, match="private"):
        replay._validate_privacy_safe_source_paths(absolute)
    private_receipt = copy.deepcopy(files)
    private_receipt[1]["path"] = (
        "experiments/017_a2_critical_pair_development/"
        "primary_sham_causal_followup_protocol_verification_" + "v1.json"
    )
    with pytest.raises(replay.CausalReplayVerificationError, match="private"):
        replay._validate_privacy_safe_source_paths(private_receipt)
    expected_private = _known_private_source_paths()
    assert replay.KNOWN_PRIVATE_SOURCE_PATHS == expected_private
    for path in sorted(expected_private):
        mutated = copy.deepcopy(files)
        mutated[1]["path"] = path
        with pytest.raises(replay.CausalReplayVerificationError, match="private"):
            replay._validate_privacy_safe_source_paths(mutated)


def test_v2_replay_shard_version_and_wall_time_fields_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = {
        "execution_plan_sha256": replay.FROZEN_PLAN_SHA256[runner.DESIGN_M],
        "outcome": {"status": "completed"},
        "protocol_file_sha256": replay.FROZEN_PROTOCOL_FILE_SHA256,
        "protocol_sha256": replay.FROZEN_PROTOCOL_SHA256,
        "schema": runner.SHARD_SCHEMA,
        "version": 1,
    }
    envelope = {"record": record}
    monkeypatch.setattr(
        replay.shard_validator,
        "validate_shard_bytes",
        lambda *_args, **_kwargs: envelope,
    )
    with pytest.raises(
        replay.CausalReplayVerificationError,
        match="privacy-v2 binding",
    ):
        replay._validate_shard_bytes(
            b"synthetic",
            design_id=runner.DESIGN_M,
            ordinal=0,
            execution_closure=_closure(),
            catalog=object(),
        )
    record["version"] = 2
    record["outcome"]["throughput_cells_per_second"] = 10.0
    with pytest.raises(replay.CausalReplayVerificationError, match="timing evidence"):
        replay._validate_shard_bytes(
            b"synthetic",
            design_id=runner.DESIGN_M,
            ordinal=0,
            execution_closure=_closure(),
            catalog=object(),
        )
    assert (
        replay.PRIVACY_CUSTODY_BOUNDARY["prior_campaign_a_wall_time_eligible"] is False
    )
    assert replay.CLAIM_BOUNDARY["scientific_wall_time_or_throughput_eligible"] is False
    with pytest.raises(replay.CausalReplayVerificationError, match="timing evidence"):
        replay._reject_outcome_timing_evidence(
            {"failure": "wall clock=1.0"},
            context="synthetic failure ledger",
        )


def test_streamed_replay_is_byte_exact_over_the_complete_synthetic_denominator(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    design = runner.DESIGN_S
    monkeypatch.setitem(runner.CELL_COUNTS, design, 2)
    source_root = tmp_path / "source"
    replay_root = tmp_path / "replay"
    (source_root / "shards").mkdir(parents=True)
    (replay_root / "shards").mkdir(parents=True)
    source_digests = []
    replay_digests = []
    for ordinal in range(2):
        filename = f"s-restricted-fixed-state-outcome-{ordinal:04d}.json"
        raw = (
            runner.canonical_json_bytes({"ordinal": ordinal, "synthetic": True}) + b"\n"
        )
        (source_root / "shards" / filename).write_bytes(raw)
        (replay_root / "shards" / filename).write_bytes(raw)
        digest = runner.sha256_bytes(raw)
        source_digests.append({"shard_file_sha256": digest})
        replay_digests.append({"shard_file_sha256": digest})
    equalities = replay._stream_canonical_byte_equalities(
        {"root": source_root},
        {"root": replay_root},
        design,
        source_digests,
        replay_digests,
    )
    assert equalities == [True, True]
    changed = (
        runner.canonical_json_bytes({"ordinal": 1, "synthetic": "changed"}) + b"\n"
    )
    changed_path = replay_root / "shards" / "s-restricted-fixed-state-outcome-0001.json"
    changed_path.write_bytes(changed)
    replay_digests[1]["shard_file_sha256"] = runner.sha256_bytes(changed)
    equalities = replay._stream_canonical_byte_equalities(
        {"root": source_root},
        {"root": replay_root},
        design,
        source_digests,
        replay_digests,
    )
    assert equalities == [True, False]
