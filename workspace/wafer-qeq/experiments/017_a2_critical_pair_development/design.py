"""Prospective case-plan design for A2 critical-pair development.

This module creates metadata plans only.  It does not construct workloads,
run an optimizer, inspect a dataset, or emit validation/held-out evidence.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from typing import Iterable


DESIGN_SCHEMA = "waferqeq.a2-critical-pair-development-design"
DESIGN_VERSION = 1
CASE_SCHEMA = "waferqeq.a2-critical-pair-development-case-plan"
CASE_VERSION = 1
DESIGN_ID = "A2-CP-DEV-v1"
STATUS = "development-candidate-unactivated"
EXECUTION_STATUS = "planned-unexecuted"
COHORT = "development"

CALIBRATION_NAMESPACE = "dev-cal-v1"
ORACLE_NAMESPACE = "dev-oracle-v1"
SCALE_NAMESPACE = "dev-scale-v1"
NAMESPACES = (
    CALIBRATION_NAMESPACE,
    ORACLE_NAMESPACE,
    SCALE_NAMESPACE,
)

MOTIFS = (
    "packing-shared-detour",
    "cut-exchange",
    "causal-path-release",
    "hotspot-transfer",
    "multicast-trunk-attachment",
    "crossing-swap",
    "disjoint-additive",
    "symmetric-decoy",
)
TRANSFORMS = (
    "mirror",
    "transpose",
    "canonical-value-permutation",
)

ORACLE_MESHES = ("2x3", "3x2", "3x3", "4x3")
SCALE_MESHES = ("8x8", "16x8", "16x16", "32x16")
ORACLE_VALUE_COUNTS = (2, 4, 8)
SCALE_VALUE_COUNTS = (16, 32, 64, 128)
ORACLE_REMOTE_TERMINALS = (1, 2, 3)
SCALE_REMOTE_TERMINALS = (2, 4, 8)
PAYLOAD_WORDS = (1, 2, 4)
SOURCE_TERMINAL_SPANS = ("local", "mixed", "global")
BACKGROUND_LOADS = ("zero", "one-third", "two-thirds")
RESOURCE_PRESSURES = ("loose", "knee", "tight")
TREE_CANDIDATE_FAMILIES = (
    "pruned-xy",
    "pruned-yx",
    "shortest-path-union",
    "congestion-priced-terminal-attachment",
)
MOVE_ARITIES = (1, 2, 4, 8)
EXECUTED_MOVE_ARITIES = (1, 2)
CRITICAL_FRONTIER_WIDTHS = (1, 2, 4, 8)
OBJECTIVE_ORDER = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
    "canonical_state_bytes",
)

CALIBRATION_REPLICATES_PER_MOTIF = 6
ORACLE_BASE_REPLICATES_PER_MOTIF = 24
SCALE_REPLICATES_PER_MOTIF = 24

AxisValue = int | str
Axes = tuple[tuple[str, AxisValue], ...]


class DevelopmentDesignError(ValueError):
    """Raised when a prospective development case plan is malformed."""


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


def _require_nonnegative_integer(name: str, value: object) -> None:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < 0
    ):
        raise DevelopmentDesignError(
            f"{name} must be a nonnegative integer"
        )


def _require_identifier(name: str, value: object) -> None:
    if (
        not isinstance(value, str)
        or not value
        or not value.isascii()
        or any(character.isspace() for character in value)
    ):
        raise DevelopmentDesignError(
            f"{name} must be a nonempty whitespace-free ASCII string"
        )


def _axis_levels_for_namespace(
    namespace: str,
) -> dict[str, tuple[AxisValue, ...]]:
    if namespace in {CALIBRATION_NAMESPACE, ORACLE_NAMESPACE}:
        meshes = ORACLE_MESHES
        value_counts = ORACLE_VALUE_COUNTS
        remote_terminals = ORACLE_REMOTE_TERMINALS
    elif namespace == SCALE_NAMESPACE:
        meshes = SCALE_MESHES
        value_counts = SCALE_VALUE_COUNTS
        remote_terminals = SCALE_REMOTE_TERMINALS
    else:
        raise DevelopmentDesignError("unknown development namespace")
    return {
        "background_load": BACKGROUND_LOADS,
        "incumbent_family": TREE_CANDIDATE_FAMILIES,
        "mesh": meshes,
        "payload_words": PAYLOAD_WORDS,
        "remote_terminals_per_value": remote_terminals,
        "resource_pressure": RESOURCE_PRESSURES,
        "source_terminal_span": SOURCE_TERMINAL_SPANS,
        "value_count": value_counts,
    }


def _counter_digest(*parts: str) -> bytes:
    payload = bytearray()
    domain = DESIGN_ID.encode("ascii")
    payload.extend(len(domain).to_bytes(8, "big"))
    payload.extend(domain)
    for part in parts:
        if not isinstance(part, str) or not part.isascii():
            raise DevelopmentDesignError(
                "counter-digest fields must be ASCII strings"
            )
        encoded = part.encode("ascii")
        payload.extend(len(encoded).to_bytes(8, "big"))
        payload.extend(encoded)
    return hashlib.sha256(bytes(payload)).digest()


def _counter_choice(
    levels: tuple[AxisValue, ...],
    *,
    namespace: str,
    motif: str,
    replicate: int,
    field: str,
) -> AxisValue:
    if not levels:
        raise DevelopmentDesignError("counter choice has no levels")
    digest = _counter_digest(
        namespace,
        motif,
        str(replicate),
        field,
    )
    index = int.from_bytes(digest, "big") % len(levels)
    return levels[index]


def _axes(
    *,
    namespace: str,
    motif: str,
    replicate: int,
) -> Axes:
    levels = _axis_levels_for_namespace(namespace)
    return tuple(
        (
            field,
            _counter_choice(
                choices,
                namespace=namespace,
                motif=motif,
                replicate=replicate,
                field=field,
            ),
        )
        for field, choices in sorted(levels.items())
    )


def _transform(
    *,
    motif: str,
    replicate: int,
) -> str:
    selected = _counter_choice(
        TRANSFORMS,
        namespace=ORACLE_NAMESPACE,
        motif=motif,
        replicate=replicate,
        field="metamorphic-transform",
    )
    if not isinstance(selected, str):
        raise DevelopmentDesignError(
            "metamorphic transform selection is not a string"
        )
    return selected


@dataclass(frozen=True, slots=True)
class DevelopmentCasePlan:
    """One content-addressable case plan with no outcome fields."""

    case_id: str
    namespace: str
    cluster_id: str
    parent_case_id: str | None
    variant: str
    motif: str
    replicate: int
    transform: str | None
    axes: Axes
    cohort: str = COHORT
    status: str = STATUS
    execution_status: str = EXECUTION_STATUS
    activated: bool = False
    evidence_eligible: bool = False
    schema: str = CASE_SCHEMA
    version: int = CASE_VERSION

    def __post_init__(self) -> None:
        for name in ("case_id", "cluster_id"):
            _require_identifier(name, getattr(self, name))
        if self.namespace not in NAMESPACES:
            raise DevelopmentDesignError("case namespace is not registered")
        if self.motif not in MOTIFS:
            raise DevelopmentDesignError("case motif is not registered")
        _require_nonnegative_integer("replicate", self.replicate)
        if self.variant not in {"base", "metamorphic"}:
            raise DevelopmentDesignError("unknown case-plan variant")
        if self.variant == "base":
            if self.parent_case_id is not None or self.transform is not None:
                raise DevelopmentDesignError(
                    "base case cannot have a parent or transform"
                )
            if self.cluster_id != self.case_id:
                raise DevelopmentDesignError(
                    "base case cluster must equal its case ID"
                )
        else:
            if (
                self.namespace != ORACLE_NAMESPACE
                or self.parent_case_id is None
                or self.transform not in TRANSFORMS
                or self.cluster_id != self.parent_case_id
                or self.case_id == self.parent_case_id
            ):
                raise DevelopmentDesignError(
                    "metamorphic case has invalid parent linkage"
                )
            _require_identifier("parent_case_id", self.parent_case_id)
        if (
            self.cohort != COHORT
            or self.status != STATUS
            or self.execution_status != EXECUTION_STATUS
            or self.activated is not False
            or self.evidence_eligible is not False
        ):
            raise DevelopmentDesignError(
                "case plan escaped the unactivated development boundary"
            )
        if self.schema != CASE_SCHEMA or self.version != CASE_VERSION:
            raise DevelopmentDesignError(
                "unsupported development case-plan schema"
            )
        if (
            not isinstance(self.axes, tuple)
            or not self.axes
            or any(
                not isinstance(item, tuple) or len(item) != 2
                for item in self.axes
            )
        ):
            raise DevelopmentDesignError(
                "axes must be a nonempty tuple of key/value pairs"
            )
        keys = tuple(key for key, _value in self.axes)
        if keys != tuple(sorted(set(keys))):
            raise DevelopmentDesignError(
                "axis keys must be unique and canonically sorted"
            )
        allowed = _axis_levels_for_namespace(self.namespace)
        if keys != tuple(sorted(allowed)):
            raise DevelopmentDesignError(
                "case axes differ from the registered axis fields"
            )
        for key, value in self.axes:
            if value not in allowed[key]:
                raise DevelopmentDesignError(
                    f"axis {key} has an unregistered level"
                )

    @property
    def axis_mapping(self) -> dict[str, AxisValue]:
        return dict(self.axes)


def case_plan_record(plan: DevelopmentCasePlan) -> dict[str, object]:
    if not isinstance(plan, DevelopmentCasePlan):
        raise TypeError("plan must be a DevelopmentCasePlan")
    return {
        "schema": plan.schema,
        "version": plan.version,
        "case_id": plan.case_id,
        "namespace": plan.namespace,
        "cluster_id": plan.cluster_id,
        "parent_case_id": plan.parent_case_id,
        "variant": plan.variant,
        "motif": plan.motif,
        "replicate": plan.replicate,
        "transform": plan.transform,
        "axes": plan.axis_mapping,
        "cohort": plan.cohort,
        "status": plan.status,
        "execution_status": plan.execution_status,
        "activated": plan.activated,
        "evidence_eligible": plan.evidence_eligible,
    }


def case_plan_sha256(plan: DevelopmentCasePlan) -> str:
    return _sha256_record(case_plan_record(plan))


def _base_case(
    *,
    namespace: str,
    motif: str,
    replicate: int,
) -> DevelopmentCasePlan:
    case_id = f"{namespace}__{motif}__r{replicate:02d}__base"
    return DevelopmentCasePlan(
        case_id=case_id,
        namespace=namespace,
        cluster_id=case_id,
        parent_case_id=None,
        variant="base",
        motif=motif,
        replicate=replicate,
        transform=None,
        axes=_axes(
            namespace=namespace,
            motif=motif,
            replicate=replicate,
        ),
    )


def _metamorphic_case(
    parent: DevelopmentCasePlan,
) -> DevelopmentCasePlan:
    if parent.namespace != ORACLE_NAMESPACE or parent.variant != "base":
        raise DevelopmentDesignError(
            "only an oracle base case can receive a metamorphic child"
        )
    transform = _transform(
        motif=parent.motif,
        replicate=parent.replicate,
    )
    return DevelopmentCasePlan(
        case_id=f"{parent.case_id}__meta-{transform}",
        namespace=parent.namespace,
        cluster_id=parent.case_id,
        parent_case_id=parent.case_id,
        variant="metamorphic",
        motif=parent.motif,
        replicate=parent.replicate,
        transform=transform,
        axes=parent.axes,
    )


def build_case_plans(
    namespace: str,
) -> tuple[DevelopmentCasePlan, ...]:
    if namespace == CALIBRATION_NAMESPACE:
        replicates = CALIBRATION_REPLICATES_PER_MOTIF
        include_transforms = False
    elif namespace == ORACLE_NAMESPACE:
        replicates = ORACLE_BASE_REPLICATES_PER_MOTIF
        include_transforms = True
    elif namespace == SCALE_NAMESPACE:
        replicates = SCALE_REPLICATES_PER_MOTIF
        include_transforms = False
    else:
        raise DevelopmentDesignError("unknown development namespace")

    plans: list[DevelopmentCasePlan] = []
    for motif in MOTIFS:
        for replicate in range(replicates):
            base = _base_case(
                namespace=namespace,
                motif=motif,
                replicate=replicate,
            )
            plans.append(base)
            if include_transforms:
                plans.append(_metamorphic_case(base))
    if len({plan.case_id for plan in plans}) != len(plans):
        raise DevelopmentDesignError("case IDs are not unique")
    return tuple(plans)


def build_all_case_plans() -> tuple[DevelopmentCasePlan, ...]:
    return tuple(
        plan
        for namespace in NAMESPACES
        for plan in build_case_plans(namespace)
    )


def case_set_record(
    plans: Iterable[DevelopmentCasePlan],
) -> dict[str, object]:
    retained = tuple(plans)
    if not retained:
        raise DevelopmentDesignError("case set must be nonempty")
    if not all(isinstance(plan, DevelopmentCasePlan) for plan in retained):
        raise TypeError("case set contains a non-case-plan value")
    case_ids = tuple(plan.case_id for plan in retained)
    if len(case_ids) != len(set(case_ids)):
        raise DevelopmentDesignError("case set repeats a case ID")
    return {
        "schema": "waferqeq.a2-critical-pair-development-case-set",
        "version": 1,
        "case_count": len(retained),
        "cases": [
            {
                "case_id": plan.case_id,
                "sha256": case_plan_sha256(plan),
            }
            for plan in retained
        ],
    }


def case_set_sha256(
    plans: Iterable[DevelopmentCasePlan],
) -> str:
    return _sha256_record(case_set_record(plans))


def axis_table_record() -> dict[str, object]:
    return {
        "oracle_and_calibration": _axis_levels_for_namespace(
            ORACLE_NAMESPACE
        ),
        "scale": _axis_levels_for_namespace(SCALE_NAMESPACE),
        "motifs": list(MOTIFS),
        "metamorphic_transforms": list(TRANSFORMS),
    }


def design_manifest_record() -> dict[str, object]:
    plans = build_all_case_plans()
    namespace_counts = Counter(plan.namespace for plan in plans)
    variant_counts = Counter(plan.variant for plan in plans)
    return {
        "schema": DESIGN_SCHEMA,
        "version": DESIGN_VERSION,
        "design_id": DESIGN_ID,
        "status": STATUS,
        "execution_status": EXECUTION_STATUS,
        "cohort": COHORT,
        "activated": False,
        "evidence_eligible": False,
        "method_registry_candidate": {
            "method_id": "a2-full-tps",
            "exact_evaluator_id": "exact-cmps-evaluator",
            "candidate_families": list(TREE_CANDIDATE_FAMILIES),
            "neighborhood_sizes_move_arity": list(MOVE_ARITIES),
            "executed_move_arities": list(EXECUTED_MOVE_ARITIES),
            "critical_frontier_widths": list(
                CRITICAL_FRONTIER_WIDTHS
            ),
            "objective_order": list(OBJECTIVE_ORDER),
            "selector_id": "active-critical-first-v1",
        },
        "generator_contract": {
            "counter": "sha256-length-prefixed-ascii-v1",
            "library_rng_used": False,
            "outcome_adaptive_generation": False,
            "parent_transform_clustered": True,
        },
        "axis_table": axis_table_record(),
        "axis_table_sha256": _sha256_record(axis_table_record()),
        "case_set_sha256": case_set_sha256(plans),
        "case_count": len(plans),
        "namespace_counts": dict(sorted(namespace_counts.items())),
        "variant_counts": dict(sorted(variant_counts.items())),
        "artifact_filenames": [
            "manifest.json",
            "cases.jsonl",
            "oracle.jsonl",
            "runs.jsonl",
            "trace.jsonl",
            "registry-evidence.json",
        ],
        "claim_boundary": {
            "case_plans_only": True,
            "workloads_generated": False,
            "optimizer_executed": False,
            "oracle_labels_computed": False,
            "validation_or_held_out_opened": False,
            "simulator_or_device_used": False,
        },
    }


def design_manifest_sha256() -> str:
    return _sha256_record(design_manifest_record())


if __name__ == "__main__":
    print(_canonical_bytes(design_manifest_record()).decode("ascii"))
