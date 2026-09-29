from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess
import sys

import pytest

from tools import historical_source_overlay as overlay


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT
    / "provenance"
    / "historical_source_overlays"
    / "pre_e17_shared_compiler_v1"
    / "manifest.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_overlay_manifest_and_both_source_generations_are_exact() -> None:
    spec = overlay.load_and_verify(root=ROOT, manifest_path=MANIFEST)
    assert spec.overlay_id == "waferqeq-pre-e17-shared-compiler-v1"
    assert len(spec.authorities) == 5
    assert len(spec.overrides) == 2
    assert len(spec.test_files) == 6
    assert {binding.sha256 for binding in spec.overrides} == {
        "6aea6cc120137d1ef5442360501c1c4dc53850d9a2a20c5b36491b5b50e3b4b9",
        "d23a7399b5a473d7be4c86351ee11cc369664e0b3028d7241011791003a66dc0",
    }
    assert {binding.successor_sha256 for binding in spec.overrides} == {
        "238c31dad2150847cef1ed6a899a2f3930d7281cfb0be2cdfabc057ee40452dc",
        "47faf99750ee11b40f172a5774ebd256439044aa12e13816305ed8d11211ea96",
    }


def test_materialization_is_detached_and_overrides_exactly_two_files(
    tmp_path: Path,
) -> None:
    spec = overlay.load_and_verify(root=ROOT, manifest_path=MANIFEST)
    live_before = {
        binding.path: _sha256(ROOT / binding.path) for binding in spec.overrides
    }
    destination = tmp_path / "historical-repository"
    receipt = overlay.materialize(spec, destination)
    assert receipt["status"] == "materialized"
    assert receipt["override_count"] == 2
    for binding in spec.overrides:
        assert _sha256(destination / binding.path) == binding.sha256
        assert _sha256(ROOT / binding.path) == live_before[binding.path]
        assert live_before[binding.path] == binding.successor_sha256
    for binding in spec.authorities:
        assert _sha256(destination / binding.path) == binding.sha256
    with pytest.raises(overlay.HistoricalOverlayError, match="must not already exist"):
        overlay.materialize(spec, destination)


def test_overlay_refuses_in_place_or_in_tree_materialization() -> None:
    spec = overlay.load_and_verify(root=ROOT, manifest_path=MANIFEST)
    for destination in (ROOT, ROOT / "forbidden-overlay-destination"):
        with pytest.raises(
            overlay.HistoricalOverlayError,
            match="outside the live repository",
        ):
            overlay.materialize(spec, destination)


def test_one_previously_drifted_historical_node_replays_in_subprocess() -> None:
    command = [
        sys.executable,
        "-I",
        str(ROOT / "tools" / "historical_source_overlay.py"),
        "run-tests",
        "--node",
        (
            "tests/test_e1_blind_cohort_freeze.py::"
            "test_freeze_candidate_binds_protocol_and_source_closure"
        ),
        "--timeout-seconds",
        "120",
    ]
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "1 passed" in completed.stdout
