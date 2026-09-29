"""Synthetic, non-executing tests for causal replay verification."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest

from tools import run_experiment017_primary_sham_causal_followups as runner
from tools import verify_experiment017_primary_sham_causal_replays as replay


def _closure(digit: str = "1") -> dict[str, Any]:
    files = [
        {
            "byte_count": 1,
            "path": "synthetic/source.py",
            "sha256": digit * 64,
        }
    ]
    environment = {"schema": "synthetic-environment", "version": 1}
    payload = {"files": files, "runtime_environment": environment}
    return {
        "closure_sha256": runner.sha256_record(payload),
        "closure_sha256_scope": "synthetic-test-v1",
        "file_count": 1,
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
            "filename": "synthetic.json",
            "ordinal": selection["ordered_ordinals"][0],
            "outcome_record_sha256": "1" * 64,
            "outcome_status": "failed",
            "record_sha256": "2" * 64,
            "shard_file_sha256": "3" * 64,
        }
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
            source_index=[],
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
