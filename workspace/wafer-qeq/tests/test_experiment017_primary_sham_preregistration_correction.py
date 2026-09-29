"""Custody checks for the sealed preregistration README correction."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = (
    ROOT / "evidence" / "experiment017-primary-sham-portfolio-20260727"
)
CORRECTION = (
    ROOT
    / "post_run_corrections"
    / "experiment017_primary_sham_preregistration_readme_v1"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_correction_preserves_original_and_matches_authoritative_json() -> None:
    record = json.loads(
        (CORRECTION / "correction.json").read_text(encoding="ascii")
    )
    frozen = record["frozen_original"]
    assert _sha256(BUNDLE / "README.md") == frozen["readme_sha256"]
    assert _sha256(BUNDLE / "COMMIT.json") == frozen["commit_json_sha256"]
    assert (
        _sha256(BUNDLE / "ARTIFACTS.sha256")
        == frozen["artifacts_manifest_sha256"]
    )
    assert (
        _sha256(BUNDLE / "primary-sham-portfolio-manifest.json")
        == frozen["manifest_file_sha256"]
    )
    assert (
        _sha256(BUNDLE / "independent-verification.json")
        == frozen["independent_verification_file_sha256"]
    )
    assert (
        _sha256(CORRECTION / "README.md")
        == record["corrected_readme_sha256"]
    )
    assert set(record["impact"].values()) == {False}

    original = (BUNDLE / "README.md").read_text(encoding="utf-8")
    assert "$(@{builder_imported=False;" in original
    assert "`\text" in original

    manifest = json.loads(
        (BUNDLE / "primary-sham-portfolio-manifest.json").read_text(
            encoding="ascii"
        )
    )
    verification = json.loads(
        (BUNDLE / "independent-verification.json").read_text(
            encoding="ascii"
        )
    )
    corrected = (CORRECTION / "README.md").read_text(encoding="utf-8")
    for digest in (
        manifest["manifest_sha256"],
        verification["manifest_file_sha256"],
        verification["semantic_source_closure_sha256"],
        verification["verification_sha256"],
        verification["independent_verifier_sha256"],
    ):
        assert digest in corrected
