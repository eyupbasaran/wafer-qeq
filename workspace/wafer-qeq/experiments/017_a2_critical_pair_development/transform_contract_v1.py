"""Outcome-free geometric and value-transform contract for Experiment 017 v3.

Coordinates, not row-major PE ranks, define the action.  A transformed child
retains the inverse-mapped parent coordinate as its semantic frame label.
This module constructs no workload, tree, schedule, optimizer result, or
experiment outcome.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json


TRANSFORM_SCHEMA = "waferqeq.a2-critical-pair-grid-action"
TRANSFORM_VERSION = 1

IDENTITY = "identity"
ROTATE_90 = "rotate-90"
ROTATE_180 = "rotate-180"
ROTATE_270 = "rotate-270"
MIRROR_X = "mirror-x"
MIRROR_Y = "mirror-y"
TRANSPOSE_MAIN = "transpose-main"
TRANSPOSE_ANTI = "transpose-anti"

SPATIAL_ACTIONS = (
    IDENTITY,
    ROTATE_90,
    ROTATE_180,
    ROTATE_270,
    MIRROR_X,
    MIRROR_Y,
    TRANSPOSE_MAIN,
    TRANSPOSE_ANTI,
)

Matrix = tuple[tuple[int, int], tuple[int, int]]
Coordinate = tuple[int, int]

_MATRICES: dict[str, Matrix] = {
    IDENTITY: ((1, 0), (0, 1)),
    ROTATE_90: ((0, -1), (1, 0)),
    ROTATE_180: ((-1, 0), (0, -1)),
    ROTATE_270: ((0, 1), (-1, 0)),
    MIRROR_X: ((-1, 0), (0, 1)),
    MIRROR_Y: ((1, 0), (0, -1)),
    TRANSPOSE_MAIN: ((0, 1), (1, 0)),
    TRANSPOSE_ANTI: ((0, -1), (-1, 0)),
}
_ACTION_BY_MATRIX = {matrix: action for action, matrix in _MATRICES.items()}


class TransformContractV1Error(ValueError):
    """Raised when a transform record violates the v1 contract."""


def _positive_integer(name: str, value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise TransformContractV1Error(f"{name} must be a positive integer")
    return value


def _index(name: str, value: object, upper_bound: int) -> int:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 0 <= value < upper_bound
    ):
        raise TransformContractV1Error(f"{name} is outside its domain")
    return value


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _multiply(left: Matrix, right: Matrix) -> Matrix:
    return (
        (
            left[0][0] * right[0][0] + left[0][1] * right[1][0],
            left[0][0] * right[0][1] + left[0][1] * right[1][1],
        ),
        (
            left[1][0] * right[0][0] + left[1][1] * right[1][0],
            left[1][0] * right[0][1] + left[1][1] * right[1][1],
        ),
    )


def _transpose(matrix: Matrix) -> Matrix:
    return (
        (matrix[0][0], matrix[1][0]),
        (matrix[0][1], matrix[1][1]),
    )


@dataclass(frozen=True, slots=True)
class GridActionV1:
    """One D4 spatial action, optionally composed with value reversal."""

    spatial_action: str
    reverse_values: bool = False
    schema: str = TRANSFORM_SCHEMA
    version: int = TRANSFORM_VERSION

    def __post_init__(self) -> None:
        if self.schema != TRANSFORM_SCHEMA or self.version != TRANSFORM_VERSION:
            raise TransformContractV1Error("unsupported transform schema or version")
        if self.spatial_action not in SPATIAL_ACTIONS:
            raise TransformContractV1Error("unknown spatial action")
        if not isinstance(self.reverse_values, bool):
            raise TransformContractV1Error("reverse_values must be a Boolean")

    @property
    def matrix(self) -> Matrix:
        return _MATRICES[self.spatial_action]

    def realized_dimensions(self, width: int, height: int) -> tuple[int, int]:
        width = _positive_integer("width", width)
        height = _positive_integer("height", height)
        if self.matrix[0][0] == 0:
            return height, width
        return width, height

    def map_coordinate(
        self,
        width: int,
        height: int,
        x: int,
        y: int,
    ) -> Coordinate:
        width = _positive_integer("width", width)
        height = _positive_integer("height", height)
        x = _index("x", x, width)
        y = _index("y", y, height)
        if self.spatial_action == IDENTITY:
            return x, y
        if self.spatial_action == ROTATE_90:
            return height - 1 - y, x
        if self.spatial_action == ROTATE_180:
            return width - 1 - x, height - 1 - y
        if self.spatial_action == ROTATE_270:
            return y, width - 1 - x
        if self.spatial_action == MIRROR_X:
            return width - 1 - x, y
        if self.spatial_action == MIRROR_Y:
            return x, height - 1 - y
        if self.spatial_action == TRANSPOSE_MAIN:
            return y, x
        if self.spatial_action == TRANSPOSE_ANTI:
            return height - 1 - y, width - 1 - x
        raise AssertionError("registered action is not implemented")

    def map_pe(
        self,
        width: int,
        height: int,
        pe: int,
    ) -> int:
        width = _positive_integer("width", width)
        height = _positive_integer("height", height)
        pe = _index("PE", pe, width * height)
        y, x = divmod(pe, width)
        mapped_x, mapped_y = self.map_coordinate(width, height, x, y)
        realized_width, _realized_height = self.realized_dimensions(
            width,
            height,
        )
        return mapped_y * realized_width + mapped_x

    def map_value(self, value_count: int, value_id: int) -> int:
        value_count = _positive_integer("value_count", value_count)
        value_id = _index("value_id", value_id, value_count)
        if self.reverse_values:
            return value_count - 1 - value_id
        return value_id

    def inverse(self) -> GridActionV1:
        inverse_matrix = _transpose(self.matrix)
        return GridActionV1(
            spatial_action=_ACTION_BY_MATRIX[inverse_matrix],
            reverse_values=self.reverse_values,
        )

    def followed_by(self, after: GridActionV1) -> GridActionV1:
        """Return the action obtained by applying self and then ``after``."""

        if not isinstance(after, GridActionV1):
            raise TypeError("after must be a GridActionV1")
        product = _multiply(after.matrix, self.matrix)
        try:
            spatial_action = _ACTION_BY_MATRIX[product]
        except KeyError as error:
            raise AssertionError("D4 action matrices are not closed") from error
        return GridActionV1(
            spatial_action=spatial_action,
            reverse_values=self.reverse_values ^ after.reverse_values,
        )


def all_grid_actions_v1() -> tuple[GridActionV1, ...]:
    """Return the canonical D4 x C2 action order."""

    return tuple(
        GridActionV1(action, reverse)
        for reverse in (False, True)
        for action in SPATIAL_ACTIONS
    )


def _semantic_frame_v1(
    *,
    width: int,
    height: int,
    semantic_frame: tuple[Coordinate, ...] | None,
) -> tuple[Coordinate, ...]:
    if semantic_frame is None:
        return tuple((x, y) for y in range(height) for x in range(width))
    if (
        not isinstance(semantic_frame, tuple)
        or len(semantic_frame) != width * height
        or any(
            not isinstance(label, tuple)
            or len(label) != 2
            or any(
                not isinstance(component, int)
                or isinstance(component, bool)
                or component < 0
                for component in label
            )
            for label in semantic_frame
        )
        or len(set(semantic_frame)) != len(semantic_frame)
    ):
        raise TransformContractV1Error(
            "semantic frame is not a unique coordinate tuple"
        )
    return semantic_frame


def _semantic_roles_v1(
    *,
    value_count: int,
    semantic_role_ordinals: tuple[int, ...] | None,
) -> tuple[int, ...]:
    if semantic_role_ordinals is None:
        return tuple(range(value_count))
    if (
        not isinstance(semantic_role_ordinals, tuple)
        or len(semantic_role_ordinals) != value_count
        or tuple(sorted(semantic_role_ordinals)) != tuple(range(value_count))
    ):
        raise TransformContractV1Error(
            "semantic role ordinals must be a complete permutation"
        )
    return semantic_role_ordinals


def transported_semantic_frame_v1(
    action: GridActionV1,
    *,
    width: int,
    height: int,
    semantic_frame: tuple[Coordinate, ...] | None = None,
) -> tuple[Coordinate, ...]:
    """Return semantic labels indexed by realized row-major PE rank."""

    if not isinstance(action, GridActionV1):
        raise TypeError("action must be a GridActionV1")
    width = _positive_integer("width", width)
    height = _positive_integer("height", height)
    source_frame = _semantic_frame_v1(
        width=width,
        height=height,
        semantic_frame=semantic_frame,
    )
    realized: list[Coordinate | None] = [None] * (width * height)
    for source_pe, label in enumerate(source_frame):
        realized[action.map_pe(width, height, source_pe)] = label
    if any(label is None for label in realized):
        raise AssertionError("spatial action did not transport a complete frame")
    return tuple(label for label in realized if label is not None)


def transported_semantic_roles_v1(
    action: GridActionV1,
    *,
    value_count: int,
    semantic_role_ordinals: tuple[int, ...] | None = None,
) -> tuple[int, ...]:
    """Return semantic roles indexed by realized numeric value ID."""

    if not isinstance(action, GridActionV1):
        raise TypeError("action must be a GridActionV1")
    value_count = _positive_integer("value_count", value_count)
    source_roles = _semantic_roles_v1(
        value_count=value_count,
        semantic_role_ordinals=semantic_role_ordinals,
    )
    realized = [-1] * value_count
    for source_value_id, role_ordinal in enumerate(source_roles):
        realized[action.map_value(value_count, source_value_id)] = role_ordinal
    if tuple(sorted(realized)) != tuple(range(value_count)):
        raise AssertionError("value action did not transport a complete role domain")
    return tuple(realized)


def transform_record_v1(
    action: GridActionV1,
    *,
    width: int,
    height: int,
    value_count: int,
    semantic_frame: tuple[Coordinate, ...] | None = None,
    semantic_role_ordinals: tuple[int, ...] | None = None,
) -> dict[str, object]:
    """Return a canonical, exhaustive coordinate/value transport record."""

    if not isinstance(action, GridActionV1):
        raise TypeError("action must be a GridActionV1")
    width = _positive_integer("width", width)
    height = _positive_integer("height", height)
    value_count = _positive_integer("value_count", value_count)
    source_frame = _semantic_frame_v1(
        width=width,
        height=height,
        semantic_frame=semantic_frame,
    )
    source_roles = _semantic_roles_v1(
        value_count=value_count,
        semantic_role_ordinals=semantic_role_ordinals,
    )
    realized_width, realized_height = action.realized_dimensions(
        width,
        height,
    )
    coordinates = []
    for y in range(height):
        for x in range(width):
            source_pe = y * width + x
            mapped_x, mapped_y = action.map_coordinate(
                width,
                height,
                x,
                y,
            )
            coordinates.append(
                {
                    "source_coordinate": [x, y],
                    "source_pe": source_pe,
                    "realized_coordinate": [mapped_x, mapped_y],
                    "realized_pe": mapped_y * realized_width + mapped_x,
                    "transported_semantic_label": list(source_frame[source_pe]),
                }
            )
    return {
        "schema": action.schema,
        "version": action.version,
        "spatial_action": action.spatial_action,
        "reverse_values": action.reverse_values,
        "source_dimensions": {"width": width, "height": height},
        "realized_dimensions": {
            "width": realized_width,
            "height": realized_height,
        },
        "source_semantic_frame": [list(label) for label in source_frame],
        "coordinate_transport": coordinates,
        "source_semantic_role_ordinals": list(source_roles),
        "value_transport": [
            {
                "source_value_id": value_id,
                "realized_value_id": action.map_value(value_count, value_id),
                "transported_semantic_role_ordinal": source_roles[value_id],
            }
            for value_id in range(value_count)
        ],
        "inverse": {
            "spatial_action": action.inverse().spatial_action,
            "reverse_values": action.inverse().reverse_values,
        },
        "row_major_rank_is_semantic_tie_key": False,
        "workload_constructed": False,
        "schedule_constructed": False,
        "optimizer_executed": False,
        "simulator_or_device_used": False,
        "evidence_eligible": False,
    }


def transform_sha256_v1(
    action: GridActionV1,
    *,
    width: int,
    height: int,
    value_count: int,
    semantic_frame: tuple[Coordinate, ...] | None = None,
    semantic_role_ordinals: tuple[int, ...] | None = None,
) -> str:
    """Hash the canonical transform record."""

    record = transform_record_v1(
        action,
        width=width,
        height=height,
        value_count=value_count,
        semantic_frame=semantic_frame,
        semantic_role_ordinals=semantic_role_ordinals,
    )
    return hashlib.sha256(_canonical_bytes(record)).hexdigest()
