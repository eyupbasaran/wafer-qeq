from __future__ import annotations

import hashlib
import json
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
DECISIONS = REPO / "provenance" / "owner_decisions_v1.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_owner_decisions_are_exact_and_fail_closed() -> None:
    record = json.loads(DECISIONS.read_text(encoding="utf-8"))

    assert record["schema"] == "waferqeq.owner-decisions"
    assert record["version"] == 1
    assert record["git_identity"] == {
        "display_name": "E. Basaran",
        "email": "ebasaran21@ku.edu.tr",
        "scope": "repository-local",
        "full_legal_name_confirmed": False,
    }
    assert record["repository_policy"] == {
        "credentials_may_enter_git": False,
        "development_visibility": "private",
        "external_remote_created": False,
        "future_public_artifact_policy": (
            "separate reviewed release after custody, third-party, data, "
            "and artifact gates pass"
        ),
    }

    license_policy = record["license_policy"]
    assert license_policy["project_owned_code_spdx"] == "Apache-2.0"
    license_path = REPO / license_policy["root_license_path"]
    assert license_path.is_file() and not license_path.is_symlink()
    assert _sha256(license_path) == license_policy["root_license_sha256"]

    protocol = record["protocol_policy"]
    assert protocol["decision"] == "approve-recommended-prospective-freeze-process"
    for binding in (
        protocol["m4_amendment_candidate"],
        protocol["experiment017_cpu_gpu_cohort_correction"],
    ):
        path = REPO / binding["path"]
        assert path.is_file() and not path.is_symlink()
        assert _sha256(path) == binding["sha256"]
    assert protocol[
        "experiment017_compiler_cohort_v2_builder_implementation_authorized"
    ]
    assert protocol["protected_execution_authorized"] is False
    assert protocol["validation_or_blind_outcome_access_authorized"] is False
    assert protocol["physical_wse3_execution_authorized"] is False
    assert protocol["activation_requires_verified_machine_readable_receipts"]

    assert record["authority"] == {
        "records_owner_choices": True,
        "g0_complete": False,
        "public_release_authorized": False,
        "compile_authorized": False,
        "experiment_execution_authorized": False,
        "scientific_evidence": False,
    }


def test_decision_record_contains_no_placeholder_authority() -> None:
    text = DECISIONS.read_text(encoding="utf-8")
    for forbidden in (
        "[FILL]",
        "owner-review-pending",
        '"g0_complete": true',
        '"public_release_authorized": true',
        '"compile_authorized": true',
        '"experiment_execution_authorized": true',
    ):
        assert forbidden not in text
