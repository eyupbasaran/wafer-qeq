from __future__ import annotations

import ast
from collections import Counter
from dataclasses import replace
import hashlib
import importlib.util
from itertools import combinations
import json
import os
from pathlib import Path
import random
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_DIRECTORY = (
    ROOT / "experiments" / "017_a2_critical_pair_development"
)
DESIGN_PATH = EXPERIMENT_DIRECTORY / "design_v2.py"
TABLES_PATH = EXPERIMENT_DIRECTORY / "design_v2_tables.py"
V1_DESIGN_PATH = EXPERIMENT_DIRECTORY / "design.py"


def _load_module(name: str, path: Path):
    specification = importlib.util.spec_from_file_location(name, path)
    assert specification is not None
    assert specification.loader is not None
    module = importlib.util.module_from_spec(specification)
    sys.modules[specification.name] = module
    specification.loader.exec_module(module)
    return module


design = _load_module("experiment017_design_v2_redteam", DESIGN_PATH)
v1_design = _load_module("experiment017_design_v1_redteam", V1_DESIGN_PATH)


EXPECTED_LEVELS = {
    design.CALIBRATION_NAMESPACE: {
        "background_load": ("zero", "one-third", "two-thirds"),
        "incumbent_family": (
            "pruned-xy",
            "pruned-yx",
            "shortest-path-union",
            "congestion-priced-terminal-attachment",
        ),
        "mesh": ("2x3", "3x2", "3x3", "4x3"),
        "payload_words": (1, 2, 4),
        "remote_terminals_per_value": (1, 2, 3),
        "resource_pressure": ("loose", "knee", "tight"),
        "source_terminal_span": ("local", "mixed", "global"),
        "value_count": (2, 4, 8),
    },
    design.ORACLE_NAMESPACE: {
        "background_load": ("zero", "one-third", "two-thirds"),
        "incumbent_family": (
            "pruned-xy",
            "pruned-yx",
            "shortest-path-union",
            "congestion-priced-terminal-attachment",
        ),
        "mesh": ("2x3", "3x2", "3x3", "4x3"),
        "payload_words": (1, 2, 4),
        "remote_terminals_per_value": (1, 2, 3),
        "resource_pressure": ("loose", "knee", "tight"),
        "source_terminal_span": ("local", "mixed", "global"),
        "value_count": (2, 4, 8),
    },
    design.SCALE_NAMESPACE: {
        "background_load": ("zero", "one-third", "two-thirds"),
        "incumbent_family": (
            "pruned-xy",
            "pruned-yx",
            "shortest-path-union",
            "congestion-priced-terminal-attachment",
        ),
        "mesh": ("8x8", "16x8", "16x16", "32x16"),
        "payload_words": (1, 2, 4),
        "remote_terminals_per_value": (2, 4, 8),
        "resource_pressure": ("loose", "knee", "tight"),
        "source_terminal_span": ("local", "mixed", "global"),
        "value_count": (16, 32, 64, 128),
    },
}


def _canonical_sha256(record: object) -> str:
    encoded = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def _base_plans(namespace: str):
    return tuple(
        plan
        for plan in design.build_case_plans(namespace)
        if plan.variant == "base"
    )


def _plans_by_motif(namespace: str):
    retained = _base_plans(namespace)
    return {
        motif: tuple(plan for plan in retained if plan.motif == motif)
        for motif in design.MOTIFS
    }


def _legal_cells(
    namespace: str,
    first_field: str,
    second_field: str,
) -> set[tuple[object, object]]:
    levels = EXPECTED_LEVELS[namespace]
    result = {
        (first, second)
        for first in levels[first_field]
        for second in levels[second_field]
    }
    if (
        namespace
        in {design.CALIBRATION_NAMESPACE, design.ORACLE_NAMESPACE}
        and {first_field, second_field}
        == {"value_count", "background_load"}
    ):
        result = {
            pair
            for pair in result
            if not (
                (
                    pair[0]
                    if first_field == "value_count"
                    else pair[1]
                )
                == 2
                and (
                    pair[0]
                    if first_field == "background_load"
                    else pair[1]
                )
                != "zero"
            )
        }
    return result


def _projection_counts(
    plans,
    first_field: str,
    second_field: str,
) -> Counter[tuple[object, object]]:
    return Counter(
        (
            plan.axis_mapping[first_field],
            plan.axis_mapping[second_field],
        )
        for plan in plans
    )


def _maximum_product_marginal_deviation(
    plans,
    first_field: str,
    second_field: str,
    legal_cells: set[tuple[object, object]],
) -> int:
    first_counts = Counter(
        plan.axis_mapping[first_field] for plan in plans
    )
    second_counts = Counter(
        plan.axis_mapping[second_field] for plan in plans
    )
    observed = _projection_counts(
        plans,
        first_field,
        second_field,
    )
    row_count = len(plans)
    maximum = 0
    for first, second in legal_cells:
        product = first_counts[first] * second_counts[second]
        floor = product // row_count
        ceiling = (product + row_count - 1) // row_count
        count = observed[(first, second)]
        maximum = max(
            maximum,
            floor - count if count < floor else 0,
            count - ceiling if count > ceiling else 0,
        )
    return maximum


def test_v2_plain_spec_import_and_standalone_execution_match() -> None:
    assert len(design.build_all_case_plans()) == 672

    completed = subprocess.run(
        [sys.executable, str(DESIGN_PATH)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(completed.stdout) == design.design_manifest_record()


def test_v1_hash_is_literal_rejected_history_not_a_relabel() -> None:
    defect = design.v1_defect_record()
    manifest = design.design_manifest_record()

    assert defect == {
        "v1_design_id": "A2-CP-DEV-v1",
        "v1_design_manifest_sha256": (
            "49bc16d22222b70a86b27721e0c8815a74911f7bf7e231081a67ba6b57eecc0f"
        ),
        "v1_calibration_case_set_sha256": (
            "45a2e909e8d40e9828f14a0858f1ec5a787d3dd226e88b1318102bae9e1fa2f4"
        ),
        "v1_oracle_base_case_set_sha256": (
            "9981a218bee0d054eb380d0c358f15f89858d87cd15c719c8525a6a047a88b16"
        ),
        "unrealizable_nonfocal_background_rows": {
            "dev-cal-v1": 10,
            "dev-oracle-v1-base": 48,
        },
        "pairwise_balance_gate_passed": False,
        "executed": False,
        "revision_action": (
            "new-design-and-namespace-version-no-v1-row-overwrite"
        ),
    }
    assert v1_design.design_manifest_sha256() == (
        defect["v1_design_manifest_sha256"]
    )
    assert manifest["supersedes_by_version_not_mutation"] == defect
    assert design.design_manifest_sha256() != (
        defect["v1_design_manifest_sha256"]
    )


def test_exact_case_counts_marginals_and_transform_boundary() -> None:
    all_plans = design.build_all_case_plans()
    assert Counter(plan.namespace for plan in all_plans) == {
        design.CALIBRATION_NAMESPACE: 96,
        design.ORACLE_NAMESPACE: 384,
        design.SCALE_NAMESPACE: 192,
    }
    assert Counter(plan.variant for plan in all_plans) == {
        "base": 480,
        "metamorphic": 192,
    }

    for namespace, motif_plans in (
        (namespace, _plans_by_motif(namespace))
        for namespace in design.NAMESPACES
    ):
        levels = EXPECTED_LEVELS[namespace]
        for plans in motif_plans.values():
            expected_rows = (
                12
                if namespace == design.CALIBRATION_NAMESPACE
                else 24
            )
            assert len(plans) == expected_rows
            assert len({plan.axes for plan in plans}) == expected_rows
            for field, choices in levels.items():
                observed = Counter(
                    plan.axis_mapping[field] for plan in plans
                )
                if (
                    namespace == design.CALIBRATION_NAMESPACE
                    and field == "background_load"
                ):
                    expected = Counter(
                        {"zero": 6, "one-third": 3, "two-thirds": 3}
                    )
                elif (
                    namespace == design.ORACLE_NAMESPACE
                    and field == "background_load"
                ):
                    expected = Counter(
                        {"zero": 12, "one-third": 6, "two-thirds": 6}
                    )
                else:
                    expected = Counter(
                        {
                            choice: expected_rows // len(choices)
                            for choice in choices
                        }
                    )
                assert observed == expected

    calibration = design.build_case_plans(
        design.CALIBRATION_NAMESPACE
    )
    scale = design.build_case_plans(design.SCALE_NAMESPACE)
    assert all(plan.variant == "base" for plan in (*calibration, *scale))
    oracle = design.build_case_plans(design.ORACLE_NAMESPACE)
    for motif in design.MOTIFS:
        transforms = Counter(
            plan.transform
            for plan in oracle
            if plan.motif == motif and plan.variant == "metamorphic"
        )
        assert transforms == Counter(
            {transform: 8 for transform in design.TRANSFORMS}
        )


def test_calibration_pairwise_coverage_has_strong_frozen_floors() -> None:
    levels = EXPECTED_LEVELS[design.CALIBRATION_NAMESPACE]
    for plans in _plans_by_motif(
        design.CALIBRATION_NAMESPACE
    ).values():
        for first_field, second_field in combinations(sorted(levels), 2):
            legal = _legal_cells(
                design.CALIBRATION_NAMESPACE,
                first_field,
                second_field,
            )
            observed = _projection_counts(
                plans,
                first_field,
                second_field,
            )
            support = sum(observed[cell] > 0 for cell in legal)
            cardinalities = {
                len(levels[first_field]),
                len(levels[second_field]),
            }
            if {
                first_field,
                second_field,
            } == {"value_count", "background_load"}:
                minimum = 7
            elif cardinalities == {4}:
                minimum = 10
            elif cardinalities == {3, 4}:
                minimum = 9
            else:
                minimum = 8
            assert support >= minimum
            assert support > max(cardinalities)

    audit = design.design_balance_audit_record(
        design.CALIBRATION_NAMESPACE
    )
    assert all(
        motif["pairwise"]["axis_effect_inference_allowed"] is False
        for motif in audit["motifs"]
    )


@pytest.mark.parametrize(
    "namespace",
    (design.ORACLE_NAMESPACE, design.SCALE_NAMESPACE),
)
def test_oracle_and_scale_have_full_legal_support_and_bounded_imbalance(
    namespace: str,
) -> None:
    levels = EXPECTED_LEVELS[namespace]
    for plans in _plans_by_motif(namespace).values():
        for first_field, second_field in combinations(sorted(levels), 2):
            legal = _legal_cells(
                namespace,
                first_field,
                second_field,
            )
            observed = _projection_counts(
                plans,
                first_field,
                second_field,
            )
            assert set(observed) == legal
            structural = (
                namespace == design.ORACLE_NAMESPACE
                and {first_field, second_field}
                == {"value_count", "background_load"}
            )
            if not structural:
                assert _maximum_product_marginal_deviation(
                    plans,
                    first_field,
                    second_field,
                    legal,
                ) <= 1


def test_literal_tables_and_balance_audits_are_manifest_hash_bound() -> None:
    manifest = design.design_manifest_record()
    for namespace in design.NAMESPACES:
        table = design.literal_table_record(namespace)
        table_sha256 = _canonical_sha256(table)
        assert design.literal_table_sha256(namespace) == table_sha256
        assert manifest["literal_tables"][namespace] == {
            "record": table,
            "sha256": table_sha256,
        }

        audit = design.design_balance_audit_record(namespace)
        audit_sha256 = _canonical_sha256(audit)
        assert design.design_balance_audit_sha256(namespace) == (
            audit_sha256
        )
        assert manifest["balance_audits"][namespace] == {
            "record": audit,
            "sha256": audit_sha256,
        }
        assert audit["literal_table_sha256"] == table_sha256
        assert audit["generation_gate_replayed"] is True

    assert design.design_manifest_sha256() == _canonical_sha256(manifest)
    assert manifest["claim_boundary"] == {
        "case_plans_only": True,
        "calibration_axis_effect_inference_allowed": False,
        "workloads_generated": False,
        "optimizer_executed": False,
        "oracle_labels_computed": False,
        "validation_or_held_out_opened": False,
        "simulator_or_device_used": False,
        "artifacts_written": False,
    }


def test_case_identity_axes_provenance_and_transform_substitution_fail_closed(
) -> None:
    plan = design.build_case_plans(design.CALIBRATION_NAMESPACE)[0]

    changed_axes = dict(plan.axes)
    changed_axes["payload_words"] = (
        2 if changed_axes["payload_words"] != 2 else 4
    )
    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="exact counter/table reconstruction",
    ):
        replace(plan, axes=tuple(sorted(changed_axes.items())))

    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="exact v2 reconstruction",
    ):
        replace(
            plan,
            case_id="dev-cal-v2__substituted__r00__base",
            cluster_id="dev-cal-v2__substituted__r00__base",
        )

    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="development boundary",
    ):
        replace(plan, cohort="validation")

    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="invalid parent linkage",
    ):
        replace(
            plan,
            variant="metamorphic",
            case_id=f"{plan.case_id}__meta-mirror",
            cluster_id=plan.case_id,
            parent_case_id=plan.case_id,
            transform="mirror",
        )


@pytest.mark.parametrize(
    ("value_count", "load", "expected"),
    (
        (2, "zero", 0),
        (4, "zero", 0),
        (4, "one-third", 1),
        (4, "two-thirds", 2),
        (8, "one-third", 2),
        (8, "two-thirds", 4),
        (16, "one-third", 5),
        (16, "two-thirds", 10),
    ),
)
def test_background_count_derivation_is_exact(
    value_count: int,
    load: str,
    expected: int,
) -> None:
    assert design.derive_background_value_count(
        value_count,
        load,
    ) == expected


@pytest.mark.parametrize("value_count", (True, 0, 1))
def test_background_count_rejects_invalid_value_count(
    value_count: object,
) -> None:
    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="at least two focal values",
    ):
        design.derive_background_value_count(value_count, "zero")


@pytest.mark.parametrize("load", ("one-third", "two-thirds"))
def test_two_values_cannot_claim_nonfocal_background(load: str) -> None:
    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="no realizable nonfocal value",
    ):
        design.derive_background_value_count(2, load)


def test_pairwise_gate_rejects_a_marginal_preserving_table_mutation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = design.CALIBRATION_INDEX_ROWS
    field_count = len(design.TABLE_FIELDS)
    bad_rows = None
    for field_index in range(2, field_count):
        for first in range(len(original)):
            for second in range(first + 1, len(original)):
                if (
                    original[first][field_index]
                    == original[second][field_index]
                ):
                    continue
                candidate = [list(row) for row in original]
                candidate[first][field_index], candidate[second][
                    field_index
                ] = (
                    candidate[second][field_index],
                    candidate[first][field_index],
                )
                rows = tuple(tuple(row) for row in candidate)
                monkeypatch.setattr(
                    design,
                    "CALIBRATION_INDEX_ROWS",
                    rows,
                )
                try:
                    design.build_case_plans(
                        design.CALIBRATION_NAMESPACE
                    )
                except design.DevelopmentDesignV2Error as error:
                    if "pairwise coverage floor" in str(error):
                        bad_rows = rows
                        break
                finally:
                    monkeypatch.setattr(
                        design,
                        "CALIBRATION_INDEX_ROWS",
                        original,
                    )
            if bad_rows is not None:
                break
        if bad_rows is not None:
            break
    assert bad_rows is not None

    monkeypatch.setattr(
        design,
        "CALIBRATION_INDEX_ROWS",
        bad_rows,
    )
    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="pairwise coverage floor",
    ):
        design.build_case_plans(design.CALIBRATION_NAMESPACE)


def test_hashes_are_pythonhashseed_and_call_order_independent() -> None:
    script = """
import importlib
design = importlib.import_module(
    "experiments.017_a2_critical_pair_development.design_v2"
)
namespaces = tuple(reversed(design.NAMESPACES))
for namespace in namespaces:
    design.build_case_plans(namespace)
print(design.design_manifest_sha256())
print(*(design.literal_table_sha256(item) for item in design.NAMESPACES))
print(*(design.design_balance_audit_sha256(item) for item in design.NAMESPACES))
"""
    observed = []
    for seed in ("0", "982451653"):
        environment = os.environ.copy()
        environment["PYTHONHASHSEED"] = seed
        existing = environment.get("PYTHONPATH")
        environment["PYTHONPATH"] = (
            str(ROOT)
            if not existing
            else str(ROOT) + os.pathsep + existing
        )
        observed.append(
            subprocess.check_output(
                [sys.executable, "-c", script],
                cwd=ROOT,
                env=environment,
                text=True,
            )
        )
    assert observed[0] == observed[1]


def test_design_runtime_has_no_external_io_rng_or_outcome_dependency(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    allowed_import_roots = {
        "__future__",
        "collections",
        "dataclasses",
        "hashlib",
        "importlib",
        "json",
        "pathlib",
        "typing",
        "design_v2_tables",
    }
    for path in (DESIGN_PATH, TABLES_PATH):
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        import_roots = {
            alias.name.split(".", 1)[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        import_roots.update(
            (node.module or "").split(".", 1)[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
        )
        assert import_roots <= allowed_import_roots | {""}
        for forbidden in (
            "import random",
            "from random",
            "numpy",
            "torch",
            "requests",
            "urllib",
            "socket",
            "subprocess",
            "open(",
            "read_text(",
            "read_bytes(",
            "write_text(",
            "write_bytes(",
            "a2_joint_optimizer",
            "oracle.",
        ):
            assert forbidden not in source

    def forbidden_call(*_args, **_kwargs):
        raise AssertionError("metadata design attempted external IO or RNG")

    monkeypatch.setattr("builtins.open", forbidden_call)
    monkeypatch.setattr(os, "open", forbidden_call)
    monkeypatch.setattr(Path, "open", forbidden_call)
    monkeypatch.setattr(Path, "read_text", forbidden_call)
    monkeypatch.setattr(Path, "read_bytes", forbidden_call)
    monkeypatch.setattr(Path, "write_text", forbidden_call)
    monkeypatch.setattr(Path, "write_bytes", forbidden_call)
    monkeypatch.setattr(random, "random", forbidden_call)
    monkeypatch.setattr(random, "randrange", forbidden_call)
    monkeypatch.setattr(random, "shuffle", forbidden_call)

    first = design.design_manifest_sha256()
    design.build_all_case_plans()
    assert design.design_manifest_sha256() == first
