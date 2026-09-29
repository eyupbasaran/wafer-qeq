"""Constrained, balanced prospective design for A2 critical-pair development.

This v2 module is isolated from ``design.py`` because the v1 independently
sampled rows contain unrealizable nonfocal-background combinations and do not
balance the registered axes within motif.  It creates metadata plans only.  It
does not construct workloads, execute an optimizer, compute oracle labels,
open validation or held-out data, use a simulator/device, or write artifacts.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from typing import Iterable

try:
    from .design_v2_tables import (
        CALIBRATION_INDEX_ROWS,
        ORACLE_INDEX_ROWS,
        SCALE_INDEX_ROWS,
        TABLE_FIELDS,
    )
except ImportError:  # Direct/spec-file execution without a package context.
    import importlib.util
    from pathlib import Path

    _TABLE_SPEC = importlib.util.spec_from_file_location(
        "experiment017_design_v2_tables",
        Path(__file__).with_name("design_v2_tables.py"),
    )
    if _TABLE_SPEC is None or _TABLE_SPEC.loader is None:
        raise ImportError("cannot load the literal v2 table module")
    _TABLE_MODULE = importlib.util.module_from_spec(_TABLE_SPEC)
    _TABLE_SPEC.loader.exec_module(_TABLE_MODULE)
    CALIBRATION_INDEX_ROWS = _TABLE_MODULE.CALIBRATION_INDEX_ROWS
    ORACLE_INDEX_ROWS = _TABLE_MODULE.ORACLE_INDEX_ROWS
    SCALE_INDEX_ROWS = _TABLE_MODULE.SCALE_INDEX_ROWS
    TABLE_FIELDS = _TABLE_MODULE.TABLE_FIELDS

DESIGN_SCHEMA = "waferqeq.a2-critical-pair-development-design"
DESIGN_VERSION = 2
CASE_SCHEMA = "waferqeq.a2-critical-pair-development-case-plan"
CASE_VERSION = 2
DESIGN_ID = "A2-CP-DEV-v2"
STATUS = "development-candidate-unactivated"
EXECUTION_STATUS = "planned-unexecuted"
COHORT = "development"

CALIBRATION_NAMESPACE = "dev-cal-v2"
ORACLE_NAMESPACE = "dev-oracle-v2"
SCALE_NAMESPACE = "dev-scale-v2"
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
NONZERO_BACKGROUND_LOADS = ("one-third", "two-thirds")
RESOURCE_PRESSURES = ("loose", "knee", "tight")
TREE_CANDIDATE_FAMILIES = (
    "pruned-xy",
    "pruned-yx",
    "shortest-path-union",
    "congestion-priced-terminal-attachment",
)

CALIBRATION_REPLICATES_PER_MOTIF = 12
ORACLE_BASE_REPLICATES_PER_MOTIF = 24
SCALE_REPLICATES_PER_MOTIF = 24

AxisValue = int | str
Axes = tuple[tuple[str, AxisValue], ...]


class DevelopmentDesignV2Error(ValueError):
    """Raised when a constrained v2 development plan is malformed."""


def derive_background_value_count(
    value_count: int,
    background_load: str,
) -> int:
    """Derive the exact nonfocal background count behind a load tier."""

    if (
        not isinstance(value_count, int)
        or isinstance(value_count, bool)
        or value_count < 2
    ):
        raise DevelopmentDesignV2Error(
            "value_count must retain at least two focal values"
        )
    nonfocal_count = value_count - 2
    if background_load == "zero":
        return 0
    if background_load == "one-third":
        count = (nonfocal_count + 2) // 3
    elif background_load == "two-thirds":
        count = (2 * nonfocal_count + 2) // 3
    else:
        raise DevelopmentDesignV2Error(
            "background load is not registered"
        )
    if count <= 0:
        raise DevelopmentDesignV2Error(
            "nonzero background load has no realizable nonfocal value"
        )
    return count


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
        raise DevelopmentDesignV2Error(
            f"{name} must be a nonnegative integer"
        )


def _require_identifier(name: str, value: object) -> None:
    if (
        not isinstance(value, str)
        or not value
        or not value.isascii()
        or any(character.isspace() for character in value)
    ):
        raise DevelopmentDesignV2Error(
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
        raise DevelopmentDesignV2Error("unknown development namespace")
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
    for part in (DESIGN_ID, *parts):
        if not isinstance(part, str) or not part.isascii():
            raise DevelopmentDesignV2Error(
                "counter-digest fields must be ASCII strings"
            )
        encoded = part.encode("ascii")
        payload.extend(len(encoded).to_bytes(8, "big"))
        payload.extend(encoded)
    return hashlib.sha256(bytes(payload)).digest()


def _level_token(level: AxisValue) -> str:
    return _canonical_bytes(level).decode("ascii")


def _balanced_permutation(
    levels: tuple[AxisValue, ...],
    *,
    namespace: str,
    motif: str,
    field: str,
    block: int,
) -> tuple[AxisValue, ...]:
    """Return one counter-SHA-ranked permutation of all axis levels."""

    if not levels:
        raise DevelopmentDesignV2Error(
            "balanced permutation has no levels"
        )
    _require_nonnegative_integer("balance block", block)
    return tuple(
        sorted(
            levels,
            key=lambda level: (
                _counter_digest(
                    namespace,
                    motif,
                    field,
                    str(block),
                    _level_token(level),
                ),
                _level_token(level),
            ),
        )
    )


def _balanced_choice(
    levels: tuple[AxisValue, ...],
    *,
    namespace: str,
    motif: str,
    replicate: int,
    field: str,
) -> AxisValue:
    """Choose by position in a counter-SHA permutation block.

    Every complete block of ``len(levels)`` replicates contains every level
    exactly once.  No rejection, retry, or library RNG is involved.
    """

    _require_nonnegative_integer("replicate", replicate)
    block, position = divmod(replicate, len(levels))
    return _balanced_permutation(
        levels,
        namespace=namespace,
        motif=motif,
        field=field,
        block=block,
    )[position]


def _literal_index_rows(
    namespace: str,
) -> tuple[tuple[int, ...], ...]:
    if namespace == CALIBRATION_NAMESPACE:
        return CALIBRATION_INDEX_ROWS
    if namespace == ORACLE_NAMESPACE:
        return ORACLE_INDEX_ROWS
    if namespace == SCALE_NAMESPACE:
        return SCALE_INDEX_ROWS
    raise DevelopmentDesignV2Error("unknown development namespace")


def literal_table_record(namespace: str) -> dict[str, object]:
    rows = _literal_index_rows(namespace)
    return {
        "schema": "waferqeq.a2-critical-pair-literal-table",
        "version": 1,
        "design_id": DESIGN_ID,
        "namespace": namespace,
        "fields": list(TABLE_FIELDS),
        "row_count": len(rows),
        "index_rows": [list(row) for row in rows],
    }


def literal_table_sha256(namespace: str) -> str:
    return _sha256_record(literal_table_record(namespace))


def _row_order(*, namespace: str, motif: str) -> tuple[int, ...]:
    return tuple(
        sorted(
            range(len(_literal_index_rows(namespace))),
            key=lambda row_index: (
                _counter_digest(
                    namespace,
                    motif,
                    "literal-row-order",
                    str(row_index),
                ),
                row_index,
            ),
        )
    )


def _mapped_levels(
    choices: tuple[AxisValue, ...],
    *,
    namespace: str,
    motif: str,
    field: str,
) -> tuple[AxisValue, ...]:
    if namespace in {CALIBRATION_NAMESPACE, ORACLE_NAMESPACE}:
        if field == "value_count":
            return choices
        if field == "background_load":
            if namespace == ORACLE_NAMESPACE:
                return choices
            orientation = _balanced_choice(
                ("identity", "swap"),
                namespace=namespace,
                motif="all-motifs",
                replicate=MOTIFS.index(motif),
                field="calibration-background-excess-orientation",
            )
            if orientation == "identity":
                return choices
            return (choices[0], choices[2], choices[1])
    return _balanced_permutation(
        choices,
        namespace=namespace,
        motif=motif,
        field=f"literal-level-map:{field}",
        block=0,
    )


def _axes(
    *,
    namespace: str,
    motif: str,
    replicate: int,
) -> Axes:
    levels = _axis_levels_for_namespace(namespace)
    rows = _literal_index_rows(namespace)
    if not 0 <= replicate < len(rows):
        raise DevelopmentDesignV2Error(
            "replicate is outside the literal v2 table"
        )
    row = rows[_row_order(namespace=namespace, motif=motif)[replicate]]
    if len(row) != len(TABLE_FIELDS):
        raise DevelopmentDesignV2Error(
            "literal v2 row has the wrong field count"
        )
    selected: dict[str, AxisValue] = {}
    for field, level_index in zip(TABLE_FIELDS, row, strict=True):
        choices = levels[field]
        if not 0 <= level_index < len(choices):
            raise DevelopmentDesignV2Error(
                "literal v2 row contains an invalid level index"
            )
        selected[field] = _mapped_levels(
            choices,
            namespace=namespace,
            motif=motif,
            field=field,
        )[level_index]
    return tuple(sorted(selected.items()))


def _transform(*, motif: str, replicate: int) -> str:
    selected = _balanced_choice(
        TRANSFORMS,
        namespace=ORACLE_NAMESPACE,
        motif=motif,
        replicate=replicate,
        field="metamorphic-transform",
    )
    if not isinstance(selected, str):
        raise DevelopmentDesignV2Error(
            "metamorphic transform selection is not a string"
        )
    return selected


@dataclass(frozen=True, slots=True)
class DevelopmentCasePlanV2:
    """One content-addressable constrained plan with no outcome fields."""

    case_id: str
    namespace: str
    cluster_id: str
    parent_case_id: str | None
    variant: str
    motif: str
    replicate: int
    transform: str | None
    axes: Axes
    design_id: str = DESIGN_ID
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
        if self.design_id != DESIGN_ID:
            raise DevelopmentDesignV2Error("case design ID changed")
        if self.namespace not in NAMESPACES:
            raise DevelopmentDesignV2Error(
                "case namespace is not registered"
            )
        if self.motif not in MOTIFS:
            raise DevelopmentDesignV2Error("case motif is not registered")
        _require_nonnegative_integer("replicate", self.replicate)
        if self.replicate >= _replicate_count(self.namespace):
            raise DevelopmentDesignV2Error(
                "case replicate is outside its registered v2 table"
            )
        if self.variant not in {"base", "metamorphic"}:
            raise DevelopmentDesignV2Error("unknown case-plan variant")
        if self.variant == "base":
            if self.parent_case_id is not None or self.transform is not None:
                raise DevelopmentDesignV2Error(
                    "base case cannot have a parent or transform"
                )
            if self.cluster_id != self.case_id:
                raise DevelopmentDesignV2Error(
                    "base case cluster must equal its case ID"
                )
            expected_parent = None
            expected_transform = None
            expected_case_id = (
                f"{self.namespace}__{self.motif}__"
                f"r{self.replicate:02d}__base"
            )
        else:
            if (
                self.namespace != ORACLE_NAMESPACE
                or self.parent_case_id is None
                or self.transform not in TRANSFORMS
                or self.cluster_id != self.parent_case_id
                or self.case_id == self.parent_case_id
            ):
                raise DevelopmentDesignV2Error(
                    "metamorphic case has invalid parent linkage"
                )
            _require_identifier("parent_case_id", self.parent_case_id)
            expected_parent = (
                f"{self.namespace}__{self.motif}__"
                f"r{self.replicate:02d}__base"
            )
            expected_transform = _transform(
                motif=self.motif,
                replicate=self.replicate,
            )
            expected_case_id = (
                f"{expected_parent}__meta-{expected_transform}"
            )
        if (
            self.case_id != expected_case_id
            or self.parent_case_id != expected_parent
            or self.transform != expected_transform
            or self.cluster_id
            != (expected_parent or expected_case_id)
        ):
            raise DevelopmentDesignV2Error(
                "case identity differs from exact v2 reconstruction"
            )
        if (
            self.cohort != COHORT
            or self.status != STATUS
            or self.execution_status != EXECUTION_STATUS
            or self.activated is not False
            or self.evidence_eligible is not False
        ):
            raise DevelopmentDesignV2Error(
                "case escaped the unactivated development boundary"
            )
        if self.schema != CASE_SCHEMA or self.version != CASE_VERSION:
            raise DevelopmentDesignV2Error(
                "unsupported v2 case-plan schema"
            )
        if (
            not isinstance(self.axes, tuple)
            or not self.axes
            or any(
                not isinstance(item, tuple) or len(item) != 2
                for item in self.axes
            )
        ):
            raise DevelopmentDesignV2Error(
                "axes must be a nonempty tuple of key/value pairs"
            )
        keys = tuple(key for key, _value in self.axes)
        if keys != tuple(sorted(set(keys))):
            raise DevelopmentDesignV2Error(
                "axis keys must be unique and canonically sorted"
            )
        allowed = _axis_levels_for_namespace(self.namespace)
        if keys != tuple(sorted(allowed)):
            raise DevelopmentDesignV2Error(
                "case axes differ from registered v2 fields"
            )
        for key, value in self.axes:
            if value not in allowed[key]:
                raise DevelopmentDesignV2Error(
                    f"axis {key} has an unregistered level"
                )
        if self.axes != _axes(
            namespace=self.namespace,
            motif=self.motif,
            replicate=self.replicate,
        ):
            raise DevelopmentDesignV2Error(
                "case axes differ from exact counter/table reconstruction"
            )
        if self.namespace in {
            CALIBRATION_NAMESPACE,
            ORACLE_NAMESPACE,
        }:
            value_count = self.axis_mapping["value_count"]
            background = self.axis_mapping["background_load"]
            if value_count == 2 and background != "zero":
                raise DevelopmentDesignV2Error(
                    "value_count=2 cannot realize nonzero background"
                )
            derive_background_value_count(value_count, background)

    @property
    def axis_mapping(self) -> dict[str, AxisValue]:
        return dict(self.axes)

    @property
    def focal_value_count(self) -> int:
        return 2

    @property
    def nonfocal_value_count(self) -> int:
        value_count = self.axis_mapping["value_count"]
        assert isinstance(value_count, int)
        return value_count - self.focal_value_count

    @property
    def background_value_count(self) -> int:
        value_count = self.axis_mapping["value_count"]
        background = self.axis_mapping["background_load"]
        assert isinstance(value_count, int)
        assert isinstance(background, str)
        return derive_background_value_count(value_count, background)


def case_plan_record(plan: DevelopmentCasePlanV2) -> dict[str, object]:
    if not isinstance(plan, DevelopmentCasePlanV2):
        raise TypeError("plan must be a DevelopmentCasePlanV2")
    return {
        "schema": plan.schema,
        "version": plan.version,
        "design_id": plan.design_id,
        "case_id": plan.case_id,
        "namespace": plan.namespace,
        "cluster_id": plan.cluster_id,
        "parent_case_id": plan.parent_case_id,
        "variant": plan.variant,
        "motif": plan.motif,
        "replicate": plan.replicate,
        "transform": plan.transform,
        "axes": plan.axis_mapping,
        "structural_value_counts": {
            "focal": plan.focal_value_count,
            "nonfocal": plan.nonfocal_value_count,
            "background": plan.background_value_count,
        },
        "cohort": plan.cohort,
        "status": plan.status,
        "execution_status": plan.execution_status,
        "activated": plan.activated,
        "evidence_eligible": plan.evidence_eligible,
    }


def case_plan_sha256(plan: DevelopmentCasePlanV2) -> str:
    return _sha256_record(case_plan_record(plan))


def _base_case(
    *,
    namespace: str,
    motif: str,
    replicate: int,
) -> DevelopmentCasePlanV2:
    case_id = f"{namespace}__{motif}__r{replicate:02d}__base"
    return DevelopmentCasePlanV2(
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
    parent: DevelopmentCasePlanV2,
) -> DevelopmentCasePlanV2:
    if parent.namespace != ORACLE_NAMESPACE or parent.variant != "base":
        raise DevelopmentDesignV2Error(
            "only an oracle base case can receive a metamorphic child"
        )
    transform = _transform(
        motif=parent.motif,
        replicate=parent.replicate,
    )
    return DevelopmentCasePlanV2(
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


def _replicate_count(namespace: str) -> int:
    if namespace == CALIBRATION_NAMESPACE:
        return CALIBRATION_REPLICATES_PER_MOTIF
    if namespace == ORACLE_NAMESPACE:
        return ORACLE_BASE_REPLICATES_PER_MOTIF
    if namespace == SCALE_NAMESPACE:
        return SCALE_REPLICATES_PER_MOTIF
    raise DevelopmentDesignV2Error("unknown development namespace")


def _expected_level_counts(
    *,
    replicate_count: int,
    level_count: int,
) -> tuple[int, int]:
    minimum, remainder = divmod(replicate_count, level_count)
    maximum = minimum + int(remainder > 0)
    return minimum, maximum


def _pairwise_audit_record(
    plans: tuple[DevelopmentCasePlanV2, ...],
    *,
    namespace: str,
) -> dict[str, object]:
    if not plans:
        raise DevelopmentDesignV2Error(
            "pairwise audit requires at least one plan"
        )
    levels = _axis_levels_for_namespace(namespace)
    fields = tuple(sorted(levels))
    row_count = len(plans)
    projections: list[dict[str, object]] = []
    for first_index, first_field in enumerate(fields):
        for second_field in fields[first_index + 1:]:
            first_levels = levels[first_field]
            second_levels = levels[second_field]
            first_counts = Counter(
                plan.axis_mapping[first_field] for plan in plans
            )
            second_counts = Counter(
                plan.axis_mapping[second_field] for plan in plans
            )
            observed = Counter(
                (
                    plan.axis_mapping[first_field],
                    plan.axis_mapping[second_field],
                )
                for plan in plans
            )
            structural_pair = (
                namespace in {
                    CALIBRATION_NAMESPACE,
                    ORACLE_NAMESPACE,
                }
                and {first_field, second_field}
                == {"value_count", "background_load"}
            )
            cells: list[dict[str, object]] = []
            legal_cell_count = 0
            maximum_deviation = 0
            for first_level in first_levels:
                for second_level in second_levels:
                    pair = (first_level, second_level)
                    if first_field == "background_load":
                        background = first_level
                        value_count = second_level
                    elif second_field == "background_load":
                        background = second_level
                        value_count = first_level
                    else:
                        background = None
                        value_count = None
                    legal = not (
                        structural_pair
                        and value_count == 2
                        and background != "zero"
                    )
                    count = observed[pair]
                    if legal:
                        legal_cell_count += 1
                    product = (
                        first_counts[first_level]
                        * second_counts[second_level]
                    )
                    expected_floor = product // row_count
                    expected_ceiling = (
                        product + row_count - 1
                    ) // row_count
                    if structural_pair:
                        deviation = 0
                    else:
                        deviation = max(
                            expected_floor - count,
                            count - expected_ceiling,
                            0,
                        )
                    maximum_deviation = max(
                        maximum_deviation,
                        deviation,
                    )
                    cells.append({
                        "first": first_level,
                        "second": second_level,
                        "legal": legal,
                        "count": count,
                        "product_marginal_floor": expected_floor,
                        "product_marginal_ceiling": expected_ceiling,
                        "product_marginal_deviation": deviation,
                    })
            if structural_pair:
                feasible_support = legal_cell_count
            else:
                feasible_support = min(
                    len(first_levels) * len(second_levels),
                    row_count,
                    sum(
                        min(count, len(second_levels))
                        for count in first_counts.values()
                    ),
                    sum(
                        min(count, len(first_levels))
                        for count in second_counts.values()
                    ),
                )
            observed_support = sum(
                cell["legal"] and cell["count"] > 0
                for cell in cells
            )
            positive_counts = [
                cell["count"]
                for cell in cells
                if cell["legal"] and cell["count"] > 0
            ]
            projections.append({
                "first_field": first_field,
                "second_field": second_field,
                "first_level_count": len(first_levels),
                "second_level_count": len(second_levels),
                "structural_value_background_pair": structural_pair,
                "feasible_supported_cell_count": feasible_support,
                "observed_supported_cell_count": observed_support,
                "support_deficit": feasible_support - observed_support,
                "minimum_positive_cell_count": min(positive_counts),
                "maximum_positive_cell_count": max(positive_counts),
                "maximum_product_marginal_deviation": maximum_deviation,
                "cells": cells,
            })
    return {
        "row_count": row_count,
        "axis_effect_inference_allowed": (
            namespace != CALIBRATION_NAMESPACE
        ),
        "projections": projections,
    }


def _validate_projection_gate(
    projection: dict[str, object],
    *,
    namespace: str,
) -> None:
    observed = projection["observed_supported_cell_count"]
    feasible = projection["feasible_supported_cell_count"]
    assert isinstance(observed, int)
    assert isinstance(feasible, int)
    if namespace == CALIBRATION_NAMESPACE:
        if projection["structural_value_background_pair"]:
            minimum = 7
        else:
            cardinalities = {
                projection["first_level_count"],
                projection["second_level_count"],
            }
            minimum = 10 if cardinalities == {4} else (
                9 if cardinalities == {3, 4} else 8
            )
        if observed < minimum:
            raise DevelopmentDesignV2Error(
                "calibration literal table violates a pairwise coverage floor"
            )
        return
    if observed != feasible:
        raise DevelopmentDesignV2Error(
            "scientific/scale literal table lacks full pairwise support"
        )
    deviation = projection["maximum_product_marginal_deviation"]
    assert isinstance(deviation, int)
    if deviation > 1:
        raise DevelopmentDesignV2Error(
            "scientific/scale table exceeds its cell-imbalance bound"
        )


def _validate_balance(
    base_plans: tuple[DevelopmentCasePlanV2, ...],
    *,
    namespace: str,
) -> None:
    replicate_count = _replicate_count(namespace)
    by_motif: dict[str, list[DevelopmentCasePlanV2]] = defaultdict(list)
    for plan in base_plans:
        if plan.namespace != namespace or plan.variant != "base":
            raise DevelopmentDesignV2Error(
                "balance audit received a non-base or foreign plan"
            )
        by_motif[plan.motif].append(plan)
    if set(by_motif) != set(MOTIFS):
        raise DevelopmentDesignV2Error(
            "balance audit does not cover every motif"
        )

    levels = _axis_levels_for_namespace(namespace)
    for motif in MOTIFS:
        motif_plans = by_motif[motif]
        if len(motif_plans) != replicate_count:
            raise DevelopmentDesignV2Error(
                "motif has the wrong base replicate count"
            )
        if tuple(plan.replicate for plan in motif_plans) != tuple(
            range(replicate_count)
        ):
            raise DevelopmentDesignV2Error(
                "motif replicates are not canonical and contiguous"
            )
        if len({plan.axes for plan in motif_plans}) != replicate_count:
            raise DevelopmentDesignV2Error(
                "motif literal table produced duplicate axis rows"
            )
        for field, choices in levels.items():
            counts = Counter(
                plan.axis_mapping[field] for plan in motif_plans
            )
            if (
                field == "background_load"
                and namespace == CALIBRATION_NAMESPACE
            ):
                expected = {
                    "zero": 6,
                    "one-third": 3,
                    "two-thirds": 3,
                }
            elif (
                field == "background_load"
                and namespace == ORACLE_NAMESPACE
            ):
                expected = {
                    "zero": 12,
                    "one-third": 6,
                    "two-thirds": 6,
                }
            else:
                minimum, maximum = _expected_level_counts(
                    replicate_count=replicate_count,
                    level_count=len(choices),
                )
                if minimum != maximum:
                    raise DevelopmentDesignV2Error(
                        "v2 literal table has a nonintegral marginal target"
                    )
                expected = {
                    choice: minimum for choice in choices
                }
            if dict(counts) != expected:
                raise DevelopmentDesignV2Error(
                    f"axis {field} is not balanced within motif {motif}"
                )

        if namespace in {
            CALIBRATION_NAMESPACE,
            ORACLE_NAMESPACE,
        }:
            joint = Counter(
                (
                    plan.axis_mapping["value_count"],
                    plan.axis_mapping["background_load"],
                )
                for plan in motif_plans
            )
            if namespace == ORACLE_NAMESPACE:
                expected_joint = {
                    (2, "zero"): 8,
                    (4, "zero"): 2,
                    (4, "one-third"): 3,
                    (4, "two-thirds"): 3,
                    (8, "zero"): 2,
                    (8, "one-third"): 3,
                    (8, "two-thirds"): 3,
                }
                joint_valid = dict(joint) == expected_joint
            else:
                joint_valid = (
                    joint[(2, "zero")] == 4
                    and sum(
                        count
                        for (value_count, _background), count in joint.items()
                        if value_count == 2
                    ) == 4
                    and joint[(4, "zero")] == 1
                    and sorted(
                        joint[(4, background)]
                        for background in NONZERO_BACKGROUND_LOADS
                    ) == [1, 2]
                    and joint[(8, "zero")] == 1
                    and sorted(
                        joint[(8, background)]
                        for background in NONZERO_BACKGROUND_LOADS
                    ) == [1, 2]
                    and joint[(4, "one-third")]
                    + joint[(8, "one-third")] == 3
                    and joint[(4, "two-thirds")]
                    + joint[(8, "two-thirds")] == 3
                    and len(joint) == 7
                )
            if not joint_valid:
                raise DevelopmentDesignV2Error(
                    "value-count/background coupling is not exactly balanced"
                )
        for plan in motif_plans:
            nonzero_tier = (
                plan.axis_mapping["background_load"] != "zero"
            )
            if (plan.background_value_count > 0) != nonzero_tier:
                raise DevelopmentDesignV2Error(
                    "background tier and structural count disagree"
                )
        pairwise = _pairwise_audit_record(
            tuple(motif_plans),
            namespace=namespace,
        )
        for projection in pairwise["projections"]:
            assert isinstance(projection, dict)
            _validate_projection_gate(
                projection,
                namespace=namespace,
            )


def build_case_plans(
    namespace: str,
) -> tuple[DevelopmentCasePlanV2, ...]:
    replicates = _replicate_count(namespace)
    include_transforms = namespace == ORACLE_NAMESPACE
    base_plans = tuple(
        _base_case(
            namespace=namespace,
            motif=motif,
            replicate=replicate,
        )
        for motif in MOTIFS
        for replicate in range(replicates)
    )
    _validate_balance(base_plans, namespace=namespace)

    plans: list[DevelopmentCasePlanV2] = []
    for base in base_plans:
        plans.append(base)
        if include_transforms:
            plans.append(_metamorphic_case(base))
    if include_transforms:
        for motif in MOTIFS:
            transform_counts = Counter(
                plan.transform
                for plan in plans
                if plan.motif == motif
                and plan.variant == "metamorphic"
            )
            if transform_counts != Counter({
                transform: 8 for transform in TRANSFORMS
            }):
                raise DevelopmentDesignV2Error(
                    "oracle transforms are not exactly balanced by motif"
                )
    if len({plan.case_id for plan in plans}) != len(plans):
        raise DevelopmentDesignV2Error("case IDs are not unique")
    return tuple(plans)


def build_all_case_plans() -> tuple[DevelopmentCasePlanV2, ...]:
    return tuple(
        plan
        for namespace in NAMESPACES
        for plan in build_case_plans(namespace)
    )


def case_set_record(
    plans: Iterable[DevelopmentCasePlanV2],
) -> dict[str, object]:
    retained = tuple(plans)
    if not retained:
        raise DevelopmentDesignV2Error("case set must be nonempty")
    if not all(
        isinstance(plan, DevelopmentCasePlanV2) for plan in retained
    ):
        raise TypeError("case set contains a non-v2-case-plan value")
    case_ids = tuple(plan.case_id for plan in retained)
    if len(case_ids) != len(set(case_ids)):
        raise DevelopmentDesignV2Error("case set repeats a case ID")
    return {
        "schema": "waferqeq.a2-critical-pair-development-case-set",
        "version": 2,
        "design_id": DESIGN_ID,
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
    plans: Iterable[DevelopmentCasePlanV2],
) -> str:
    return _sha256_record(case_set_record(plans))


def design_balance_audit_record(namespace: str) -> dict[str, object]:
    plans = tuple(
        plan
        for plan in build_case_plans(namespace)
        if plan.variant == "base"
    )
    by_motif: dict[str, list[DevelopmentCasePlanV2]] = defaultdict(list)
    for plan in plans:
        by_motif[plan.motif].append(plan)
    levels = _axis_levels_for_namespace(namespace)
    motif_records = []
    for motif in MOTIFS:
        motif_plans = tuple(by_motif[motif])
        marginals = {
            field: [
                {
                    "level": level,
                    "count": sum(
                        plan.axis_mapping[field] == level
                        for plan in motif_plans
                    ),
                }
                for level in choices
            ]
            for field, choices in sorted(levels.items())
        }
        motif_records.append({
            "motif": motif,
            "axis_row_count": len(motif_plans),
            "unique_axis_row_count": len(
                {plan.axes for plan in motif_plans}
            ),
            "marginals": marginals,
            "pairwise": _pairwise_audit_record(
                motif_plans,
                namespace=namespace,
            ),
        })
    return {
        "schema": "waferqeq.a2-critical-pair-balance-audit",
        "version": 1,
        "design_id": DESIGN_ID,
        "namespace": namespace,
        "literal_table_sha256": literal_table_sha256(namespace),
        "generation_gate_replayed": True,
        "motifs": motif_records,
    }


def design_balance_audit_sha256(namespace: str) -> str:
    return _sha256_record(design_balance_audit_record(namespace))


def v1_defect_record() -> dict[str, object]:
    """Return literal, hash-bound reasons v1 was rejected before execution."""

    return {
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


def design_manifest_record() -> dict[str, object]:
    plans = build_all_case_plans()
    namespace_counts = Counter(plan.namespace for plan in plans)
    variant_counts = Counter(plan.variant for plan in plans)
    balance_audits = {
        namespace: design_balance_audit_record(namespace)
        for namespace in NAMESPACES
    }
    return {
        "schema": DESIGN_SCHEMA,
        "version": DESIGN_VERSION,
        "design_id": DESIGN_ID,
        "status": STATUS,
        "execution_status": EXECUTION_STATUS,
        "cohort": COHORT,
        "activated": False,
        "evidence_eligible": False,
        "supersedes_by_version_not_mutation": v1_defect_record(),
        "method_registry_candidate": {
            "method_id": "a2-full-tps",
            "exact_evaluator_id": "exact-cmps-evaluator",
            "candidate_families": list(TREE_CANDIDATE_FAMILIES),
            "neighborhood_sizes_move_arity": [1, 2, 4, 8],
            "executed_move_arities": [1, 2],
            "critical_frontier_widths": [1, 2, 4, 8],
            "objective_order": [
                "occupied_epochs",
                "launched_batches",
                "maximum_directed_link_batches",
                "payload_word_hops",
                "transit_resident_words",
                "canonical_state_bytes",
            ],
            "selector_id": "active-critical-first-v1",
        },
        "generator_contract": {
            "counter": "sha256-length-prefixed-ascii-v2",
            "balancing": (
                "literal-mixed-level-tables-with-counter-sha-row-and-"
                "level-maps-v1"
            ),
            "runtime_library_rng_used": False,
            "runtime_search_used": False,
            "literal_table_global_optimum_claimed": False,
            "outcome_adaptive_generation": False,
            "parent_transform_clustered": True,
        },
        "constraint_contract": {
            "calibration_replicates_per_motif": 12,
            "calibration_axis_effect_inference_allowed": False,
            "calibration_pairwise_minimum_support": {
                "4x4": 10,
                "4x3": 9,
                "ordinary-3x3": 8,
                "structural-value-background": 7,
            },
            "oracle_replicates_per_motif": 24,
            "oracle_four_level_axis_count_per_level": 6,
            "oracle_nonbackground_three_level_axis_count_per_level": 8,
            "oracle_background_level_counts": {
                "zero": 12,
                "one-third": 6,
                "two-thirds": 6,
            },
            "value_count_2_implies_background_zero": True,
            "background_zero_implies_value_count_2": False,
            "value_count_4_background_counts": {
                "zero": 2,
                "one-third": 3,
                "two-thirds": 3,
            },
            "value_count_8_background_counts": {
                "zero": 2,
                "one-third": 3,
                "two-thirds": 3,
            },
            "oracle_and_scale_full_pair_support_required": True,
            "oracle_and_scale_max_product_marginal_deviation": 1,
        },
        "literal_tables": {
            namespace: {
                "record": literal_table_record(namespace),
                "sha256": literal_table_sha256(namespace),
            }
            for namespace in NAMESPACES
        },
        "balance_audits": {
            namespace: {
                "record": audit,
                "sha256": _sha256_record(audit),
            }
            for namespace, audit in balance_audits.items()
        },
        "case_set_sha256": case_set_sha256(plans),
        "case_count": len(plans),
        "namespace_counts": dict(sorted(namespace_counts.items())),
        "variant_counts": dict(sorted(variant_counts.items())),
        "claim_boundary": {
            "case_plans_only": True,
            "calibration_axis_effect_inference_allowed": False,
            "workloads_generated": False,
            "optimizer_executed": False,
            "oracle_labels_computed": False,
            "validation_or_held_out_opened": False,
            "simulator_or_device_used": False,
            "artifacts_written": False,
        },
    }


def design_manifest_sha256() -> str:
    return _sha256_record(design_manifest_record())


if __name__ == "__main__":
    print(_canonical_bytes(design_manifest_record()).decode("ascii"))
