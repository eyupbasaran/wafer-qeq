"""Deterministic preconstruction disposition of Experiment 017 design v2.

The frozen v2 table is retained as historical design metadata.  This module
does not construct a workload or inspect an experiment outcome.  It records
why v2 cannot be used as the scientific corpus and identifies plan-local
structural defects that are already decidable from the frozen axes.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType


DISPOSITION_SCHEMA = "waferqeq.a2-critical-pair-v2-disposition"
DISPOSITION_VERSION = 1
DISPOSITION_ID = "A2-CP-DEV-v2-preconstruction-rejection-v1"
STATUS = "rejected-preconstruction"

EXPECTED_V2_MANIFEST_SHA256 = (
    "5345dc3859a8db3241beac41037604fc758f97819c260760502842b957c84f29"
)
EXPECTED_V2_CASE_SET_SHA256 = (
    "2b320d2546817b34b6b939ebccf787df3b7db4c59b675a0bce5317639e517990"
)
EXPECTED_V2_CASE_COUNT = 672

V2_SOURCE_BINDINGS = {
    "design_v2.py": (
        "f3fe04bf4548e1cccca63f6850d9a08ee7754968ecd9437ccb21a9500c05dfc6"
    ),
    "design_v2_tables.py": (
        "b4546294d5fe5307cc418ffc109d139a6dea240d0f746c7e31e46b341fa264f3"
    ),
    "V2_DESIGN_AMENDMENT.md": (
        "ada55e572a19d499f7ee8e666217a8372b8377ab0e795fa03a7efa60277ea84e"
    ),
}

GLOBAL_DEFECT_CODES = (
    "background-placement-undefined",
    "candidate-isometry-equivariance-undefined",
    "common-incumbent-recipe-undefined",
    "motif-construction-semantics-undefined",
    "pressure-profile-map-undefined",
    "source-terminal-span-predicate-undefined",
)

TRUNK_ARITY_DEFECT = "multicast-trunk-requires-two-remote-terminals"
DISJOINT_CAPACITY_DEFECT = "disjoint-regions-require-more-distinct-pes-than-mesh"
DISJOINT_SHAPE_DEFECT = "disjoint-regions-lack-two-cycle-bearing-regions"
CROSSING_DOMAIN_DEFECT = "crossing-swap-requires-three-by-three-domain"
ORACLE_EVENT_CAP_DEFECT = "oracle-minimum-event-count-exceeds-validated-cap"
PARENT_PLAN_DEFECT = "parent-has-plan-local-defect"
TRANSPOSE_MESH_DEFECT = "transpose-realized-mesh-differs-from-frozen-axes"
ORACLE_NAMESPACE = "dev-oracle-v2"
VALIDATED_ORACLE_EVENT_CAP = 16

_MODULE_NAME = "_waferqeq_experiment017_design_v2_disposition_source"


class V2DispositionError(ValueError):
    """Raised when the frozen v2 source cannot be reconstructed exactly."""


def _verify_v2_source_bindings() -> None:
    directory = Path(__file__).resolve().parent
    for name, expected in V2_SOURCE_BINDINGS.items():
        path = directory / name
        try:
            observed = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as error:
            raise V2DispositionError(f"cannot read bound v2 source: {name}") from error
        if observed != expected:
            raise V2DispositionError(f"frozen v2 source binding changed: {name}")


def _load_v2() -> ModuleType:
    existing = sys.modules.get(_MODULE_NAME)
    if existing is not None:
        return existing
    path = Path(__file__).with_name("design_v2.py")
    spec = importlib.util.spec_from_file_location(_MODULE_NAME, path)
    if spec is None or spec.loader is None:
        raise V2DispositionError("cannot load frozen v2 design")
    module = importlib.util.module_from_spec(spec)
    sys.modules[_MODULE_NAME] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(_MODULE_NAME, None)
        raise
    return module


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _sha256_record(record: object) -> str:
    return hashlib.sha256(_canonical_bytes(record)).hexdigest()


def _mesh_dimensions(label: object) -> tuple[int, int]:
    if not isinstance(label, str):
        raise V2DispositionError("v2 mesh axis is not a string")
    parts = label.split("x")
    if len(parts) != 2 or any(not part.isdigit() for part in parts):
        raise V2DispositionError("v2 mesh axis is not WIDTHxHEIGHT")
    width, height = (int(part) for part in parts)
    if width <= 0 or height <= 0:
        raise V2DispositionError("v2 mesh dimensions must be positive")
    return width, height


def _required_realized_mesh(plan: object) -> str:
    axes = plan.axis_mapping
    planned_mesh = axes["mesh"]
    width, height = _mesh_dimensions(planned_mesh)
    if plan.variant == "metamorphic" and plan.transform == "transpose":
        return f"{height}x{width}"
    return planned_mesh


def _base_specific_defects(plan: object) -> tuple[str, ...]:
    if plan.variant != "base":
        raise V2DispositionError("base defect check received a child")
    axes = plan.axis_mapping
    remote = axes["remote_terminals_per_value"]
    if not isinstance(remote, int) or isinstance(remote, bool):
        raise V2DispositionError("remote-terminal axis is not an integer")
    width, height = _mesh_dimensions(axes["mesh"])
    defects: list[str] = []
    if plan.motif == "multicast-trunk-attachment" and remote < 2:
        defects.append(TRUNK_ARITY_DEFECT)
    if plan.motif == "disjoint-additive" and 2 * (remote + 1) > width * height:
        defects.append(DISJOINT_CAPACITY_DEFECT)
    if plan.motif == "disjoint-additive" and not (
        (width >= 4 and height >= 2) or (width >= 2 and height >= 4)
    ):
        defects.append(DISJOINT_SHAPE_DEFECT)
    if plan.motif == "crossing-swap" and (width < 3 or height < 3):
        defects.append(CROSSING_DOMAIN_DEFECT)
    value_count = axes["value_count"]
    if not isinstance(value_count, int) or isinstance(value_count, bool):
        raise V2DispositionError("value-count axis is not an integer")
    if (
        plan.namespace == ORACLE_NAMESPACE
        and value_count * remote > VALIDATED_ORACLE_EVENT_CAP
    ):
        defects.append(ORACLE_EVENT_CAP_DEFECT)
    return tuple(sorted(defects))


def disposition_record() -> dict[str, object]:
    """Return the exact, outcome-free disposition ledger for all v2 plans."""

    _verify_v2_source_bindings()
    design = _load_v2()
    if design.design_manifest_sha256() != EXPECTED_V2_MANIFEST_SHA256:
        raise V2DispositionError("frozen v2 manifest binding changed")
    plans = design.build_all_case_plans()
    if (
        len(plans) != EXPECTED_V2_CASE_COUNT
        or design.case_set_sha256(plans) != EXPECTED_V2_CASE_SET_SHA256
    ):
        raise V2DispositionError("frozen v2 case-set binding changed")

    base_defects = {
        plan.case_id: _base_specific_defects(plan)
        for plan in plans
        if plan.variant == "base"
    }
    entries: list[dict[str, object]] = []
    category_counts: Counter[str] = Counter()
    case_specific_count = 0
    for plan in plans:
        defects: list[str] = []
        if plan.variant == "base":
            defects.extend(base_defects[plan.case_id])
        else:
            if plan.parent_case_id not in base_defects:
                raise V2DispositionError("metamorphic child has an unknown v2 parent")
            if base_defects[plan.parent_case_id]:
                defects.append(PARENT_PLAN_DEFECT)
            if (
                plan.transform == "transpose"
                and _required_realized_mesh(plan) != plan.axis_mapping["mesh"]
            ):
                defects.append(TRANSPOSE_MESH_DEFECT)
        defects = sorted(defects)
        category_counts.update(defects)
        if defects:
            case_specific_count += 1
        entries.append(
            {
                "case_id": plan.case_id,
                "case_plan_sha256": design.case_plan_sha256(plan),
                "namespace": plan.namespace,
                "variant": plan.variant,
                "parent_case_id": plan.parent_case_id,
                "motif": plan.motif,
                "planned_mesh": plan.axis_mapping["mesh"],
                "required_realized_mesh": _required_realized_mesh(plan),
                "specific_defect_codes": defects,
                "disposition": STATUS,
                "workload_constructed": False,
                "evidence_eligible": False,
            }
        )

    return {
        "schema": DISPOSITION_SCHEMA,
        "version": DISPOSITION_VERSION,
        "disposition_id": DISPOSITION_ID,
        "status": STATUS,
        "v2_bindings": {
            "design_id": design.DESIGN_ID,
            "manifest_sha256": EXPECTED_V2_MANIFEST_SHA256,
            "case_set_sha256": EXPECTED_V2_CASE_SET_SHA256,
            "case_count": EXPECTED_V2_CASE_COUNT,
            "source_sha256": dict(sorted(V2_SOURCE_BINDINGS.items())),
        },
        "global_defect_codes": list(GLOBAL_DEFECT_CODES),
        "case_specific_category_counts": dict(sorted(category_counts.items())),
        "case_specific_case_count": case_specific_count,
        "cases": entries,
        "revision_action": {
            "v2_rows_used_as_scientific_v3_corpus": False,
            "v2_identifiers_reused": False,
            "new_design_id_and_namespaces_required": True,
            "feasibility_must_precede_v3_table_selection": True,
            "outcome_based_replacement_or_resampling_allowed": False,
        },
        "claim_boundary": {
            "plan_metadata_only": True,
            "workloads_generated": False,
            "optimizer_executed": False,
            "oracle_labels_computed": False,
            "simulator_or_device_used": False,
            "scientific_outcomes_observed": False,
        },
    }


def disposition_sha256() -> str:
    """Return the SHA-256 of the canonical disposition record."""

    return _sha256_record(disposition_record())


if __name__ == "__main__":
    print(_canonical_bytes(disposition_record()).decode("ascii"))
