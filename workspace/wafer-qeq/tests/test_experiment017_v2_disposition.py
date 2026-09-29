from __future__ import annotations

from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_DIR = ROOT / "experiments" / "017_a2_critical_pair_development"
MODULE_PATH = EXPERIMENT_DIR / "v2_disposition.py"
SPEC = importlib.util.spec_from_file_location(
    "experiment017_v2_disposition",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
disposition = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = disposition
SPEC.loader.exec_module(disposition)


def _canonical_sha256(record: object) -> str:
    payload = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


def test_v2_source_bindings_and_complete_rejection_are_exact() -> None:
    record = disposition.disposition_record()
    assert len(record["cases"]) == 672
    assert record["v2_bindings"]["case_set_sha256"] == (
        "2b320d2546817b34b6b939ebccf787df3b7db4c59b675a0bce5317639e517990"
    )
    for name, expected in disposition.V2_SOURCE_BINDINGS.items():
        assert (
            hashlib.sha256((EXPERIMENT_DIR / name).read_bytes()).hexdigest() == expected
        )
    assert {entry["disposition"] for entry in record["cases"]} == {
        "rejected-preconstruction"
    }
    assert not any(entry["workload_constructed"] for entry in record["cases"])
    assert not any(entry["evidence_eligible"] for entry in record["cases"])


def test_runtime_source_binding_is_checked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        disposition.V2_SOURCE_BINDINGS,
        "design_v2.py",
        "0" * 64,
    )
    with pytest.raises(
        disposition.V2DispositionError,
        match="source binding changed",
    ):
        disposition.disposition_record()


def test_plan_local_defect_counts_and_overlap_are_exact() -> None:
    record = disposition.disposition_record()
    counts = Counter(
        code for entry in record["cases"] for code in entry["specific_defect_codes"]
    )
    assert counts == {
        disposition.TRUNK_ARITY_DEFECT: 12,
        disposition.DISJOINT_CAPACITY_DEFECT: 6,
        disposition.DISJOINT_SHAPE_DEFECT: 27,
        disposition.CROSSING_DOMAIN_DEFECT: 18,
        disposition.ORACLE_EVENT_CAP_DEFECT: 19,
        disposition.PARENT_PLAN_DEFECT: 54,
        disposition.TRANSPOSE_MESH_DEFECT: 50,
    }
    assert record["case_specific_category_counts"] == dict(sorted(counts.items()))
    assert record["case_specific_case_count"] == 163


def test_every_transpose_child_records_the_swapped_realized_mesh() -> None:
    record = disposition.disposition_record()
    transpose_entries = [
        entry
        for entry in record["cases"]
        if entry["variant"] == "metamorphic" and "__meta-transpose" in entry["case_id"]
    ]
    assert len(transpose_entries) == 64
    for entry in transpose_entries:
        width, height = map(int, entry["planned_mesh"].split("x"))
        assert entry["required_realized_mesh"] == f"{height}x{width}"
    assert (
        sum(
            entry["planned_mesh"] != entry["required_realized_mesh"]
            for entry in transpose_entries
        )
        == 50
    )


def test_disposition_is_canonical_and_outcome_free() -> None:
    first = disposition.disposition_record()
    second = disposition.disposition_record()
    assert first == second
    assert disposition.disposition_sha256() == _canonical_sha256(first)
    encoded = json.dumps(first, sort_keys=True)
    forbidden = (
        '"cycles"',
        '"objective"',
        '"oracle_label"',
        '"schedule"',
        '"wall_time"',
    )
    assert not any(token in encoded for token in forbidden)
    assert first["revision_action"] == {
        "v2_rows_used_as_scientific_v3_corpus": False,
        "v2_identifiers_reused": False,
        "new_design_id_and_namespaces_required": True,
        "feasibility_must_precede_v3_table_selection": True,
        "outcome_based_replacement_or_resampling_allowed": False,
    }
