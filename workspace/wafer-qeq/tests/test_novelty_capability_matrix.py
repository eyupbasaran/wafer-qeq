from __future__ import annotations

import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "docs/paper/novelty-capability-matrix-v1.json"
DOC_PATH = ROOT / "docs/paper/NOVELTY_CAPABILITY_MATRIX_V1.md"

DIMENSIONS = (
    "source-specific-terminal-sets",
    "heterogeneous-indivisible-payloads",
    "multicast-tree-selection",
    "cross-value-copacking",
    "arrival-induced-precedence",
    "concurrent-directed-link-scheduling",
    "wse-resource-legality",
    "persistent-recurring-reuse",
    "compiler-lowering",
    "independent-certificate-verification",
    "physical-wse-execution",
)
CAPABILITY_VALUES = {"yes", "partial", "no", "unknown", "not-applicable"}
PRIOR_IDS = {
    "santos-sc2024",
    "spada-2025",
    "luczynski-2026",
    "kapre-dehon-2011",
    "haeupler-icalp2021",
    "zhuang-mlsys2023",
    "sun-mpe2026",
    "collective-synthesis-family",
}
CLAIM_IDS = {
    "N-CMPS-SEPARATION",
    "N-CMPS-COUPLING",
    "N-WSE-TRANSLATION",
    "N-PERSISTENT-VALUE",
}


def _strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _load():
    return json.loads(
        MATRIX_PATH.read_text(encoding="utf-8"), object_pairs_hook=_strict_object
    )


def test_matrix_is_strict_and_explicitly_unactivated() -> None:
    matrix = _load()
    assert tuple(matrix) == (
        "schema",
        "schema_version",
        "matrix_id",
        "document_status",
        "date_utc",
        "claim_boundary",
        "capability_dimensions",
        "systems",
        "novelty_claims",
        "activation_blockers",
    )
    assert matrix["schema"] == "waferqeq.novelty-capability-matrix"
    assert matrix["schema_version"] == 1
    assert matrix["document_status"] == "freeze-candidate-not-activated"
    assert len(matrix["activation_blockers"]) >= 5


def test_dimensions_and_system_rows_are_complete() -> None:
    matrix = _load()
    dimensions = matrix["capability_dimensions"]
    assert tuple(item["id"] for item in dimensions) == DIMENSIONS
    assert len({item["id"] for item in dimensions}) == len(dimensions)
    systems = matrix["systems"]
    ids = [item["id"] for item in systems]
    assert len(ids) == len(set(ids))
    assert set(ids) == PRIOR_IDS | {"waferqeq-current", "waferqeq-proposed"}
    for system in systems:
        assert set(system["capabilities"]) == set(DIMENSIONS)
        assert set(system["capabilities"].values()) <= CAPABILITY_VALUES
        assert system["primary_sources"]
        assert system["closest_kill_tests"]
        assert set(system["closest_kill_tests"]) <= CLAIM_IDS
        adapter = system["control_adapter"]
        assert tuple(adapter) == (
            "required",
            "status",
            "variant_ids",
            "unsupported_constraints_policy",
        )
        if system["kind"] == "prior-work":
            assert system["id"] in PRIOR_IDS
            assert system["source_review_status"] == (
                "scope-audited-requires-adapter-validation"
            )
            assert adapter["required"] is True
            assert adapter["status"] == "missing"
            assert adapter["variant_ids"]
            assert all(
                source.startswith("https://") for source in system["primary_sources"]
            )


def test_every_central_dimension_has_a_nontrivial_prior_control() -> None:
    matrix = _load()
    systems = {item["id"]: item for item in matrix["systems"]}
    central = {
        item["id"] for item in matrix["capability_dimensions"] if item["central"]
    }
    for dimension in central:
        assert any(
            systems[system_id]["capabilities"][dimension] in {"yes", "partial"}
            for system_id in PRIOR_IDS
        ), dimension


def test_claims_bind_controls_evidence_and_refutation() -> None:
    matrix = _load()
    claims = matrix["novelty_claims"]
    assert {item["id"] for item in claims} == CLAIM_IDS
    for claim in claims:
        assert claim["closest_controls"]
        assert set(claim["closest_controls"]) <= PRIOR_IDS
        assert claim["required_evidence"]
        assert claim["forbidden_broader_claims"]
        assert claim["refutation_gate"]
    status = {item["id"]: item["status"] for item in claims}
    assert status["N-CMPS-SEPARATION"] == "supported-current"
    assert all(
        status[claim_id] == "candidate-unproven"
        for claim_id in CLAIM_IDS - {"N-CMPS-SEPARATION"}
    )


def test_unknown_cells_cannot_be_promoted_by_mutation() -> None:
    matrix = _load()
    spada = next(item for item in matrix["systems"] if item["id"] == "spada-2025")
    assert spada["capabilities"]["cross-value-copacking"] == "unknown"
    mutated = dict(spada["capabilities"])
    mutated["cross-value-copacking"] = "claimed-without-review"
    assert mutated["cross-value-copacking"] not in CAPABILITY_VALUES


def test_markdown_covers_every_row_and_claim() -> None:
    matrix = _load()
    markdown = DOC_PATH.read_text(encoding="utf-8")
    assert "freeze candidate; not externally activated" in markdown
    for system in matrix["systems"]:
        assert f"`{system['id']}`" in markdown
    for claim in matrix["novelty_claims"]:
        assert f"`{claim['id']}`" in markdown


@pytest.mark.parametrize("bad_value", [None, True, 1, "yes-ish"])
def test_capability_enum_is_closed(bad_value) -> None:
    assert bad_value not in CAPABILITY_VALUES
