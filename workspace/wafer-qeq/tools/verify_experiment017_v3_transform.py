"""Independent verifier for Experiment017 v3 transform records.

This verifier intentionally does not import the producer transform contract.
It reconstructs the complete record from primitive dimensions and action
identifiers, then requires exact record equality.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


RECORD_SCHEMA = "waferqeq.a2-critical-pair-grid-action"
RECORD_VERSION = 1
RECEIPT_SCHEMA = "waferqeq.a2-critical-pair-grid-action-verification"
RECEIPT_VERSION = 1
VERIFIER_ID = "experiment017-transform-independent-v1"
MAX_INPUT_BYTES = 32 * 1024 * 1024
MAX_GRID_PES = 1_000_000
MAX_VALUES = 1_000_000

ACTIONS = (
    "identity",
    "rotate-90",
    "rotate-180",
    "rotate-270",
    "mirror-x",
    "mirror-y",
    "transpose-main",
    "transpose-anti",
)
INVERSES = {
    "identity": "identity",
    "rotate-90": "rotate-270",
    "rotate-180": "rotate-180",
    "rotate-270": "rotate-90",
    "mirror-x": "mirror-x",
    "mirror-y": "mirror-y",
    "transpose-main": "transpose-main",
    "transpose-anti": "transpose-anti",
}


class TransformVerificationError(ValueError):
    """Raised when a candidate transform record is not exact."""


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _pairs_without_duplicates(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise TransformVerificationError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _positive_integer(name: str, value: object, maximum: int) -> int:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 1 <= value <= maximum
    ):
        raise TransformVerificationError(f"{name} must be an in-range positive integer")
    return value


def _dimensions(
    record: object,
    *,
    name: str,
) -> tuple[int, int]:
    if not isinstance(record, dict) or set(record) != {"width", "height"}:
        raise TransformVerificationError(f"{name} is not an exact dimension")
    width = _positive_integer(f"{name}.width", record["width"], MAX_GRID_PES)
    height = _positive_integer(
        f"{name}.height",
        record["height"],
        MAX_GRID_PES,
    )
    if width * height > MAX_GRID_PES:
        raise TransformVerificationError(f"{name} exceeds the PE bound")
    return width, height


def _mapped_dimensions(
    action: str,
    width: int,
    height: int,
) -> tuple[int, int]:
    if action in {
        "rotate-90",
        "rotate-270",
        "transpose-main",
        "transpose-anti",
    }:
        return height, width
    return width, height


def _mapped_coordinate(
    action: str,
    width: int,
    height: int,
    x: int,
    y: int,
) -> tuple[int, int]:
    if action == "identity":
        return x, y
    if action == "rotate-90":
        return height - 1 - y, x
    if action == "rotate-180":
        return width - 1 - x, height - 1 - y
    if action == "rotate-270":
        return y, width - 1 - x
    if action == "mirror-x":
        return width - 1 - x, y
    if action == "mirror-y":
        return x, height - 1 - y
    if action == "transpose-main":
        return y, x
    if action == "transpose-anti":
        return height - 1 - y, width - 1 - x
    raise TransformVerificationError("unknown spatial action")


def _semantic_frame(
    record: object,
    *,
    width: int,
    height: int,
) -> tuple[tuple[int, int], ...]:
    if not isinstance(record, list) or len(record) != width * height:
        raise TransformVerificationError("source semantic frame has wrong length")
    labels: list[tuple[int, int]] = []
    for item in record:
        if (
            not isinstance(item, list)
            or len(item) != 2
            or any(
                not isinstance(component, int)
                or isinstance(component, bool)
                or component < 0
                for component in item
            )
        ):
            raise TransformVerificationError("source semantic label is invalid")
        labels.append((item[0], item[1]))
    if len(set(labels)) != len(labels):
        raise TransformVerificationError("source semantic labels are not unique")
    return tuple(labels)


def _semantic_roles(
    record: object,
    *,
    value_count: int,
) -> tuple[int, ...]:
    if (
        not isinstance(record, list)
        or len(record) != value_count
        or any(not isinstance(role, int) or isinstance(role, bool) for role in record)
        or tuple(sorted(record)) != tuple(range(value_count))
    ):
        raise TransformVerificationError(
            "source semantic roles are not a complete permutation"
        )
    return tuple(record)


def _expected_record(
    *,
    action: str,
    reverse_values: bool,
    width: int,
    height: int,
    value_count: int,
    semantic_frame: tuple[tuple[int, int], ...],
    semantic_role_ordinals: tuple[int, ...],
) -> dict[str, object]:
    if action not in ACTIONS:
        raise TransformVerificationError("unknown spatial action")
    if not isinstance(reverse_values, bool):
        raise TransformVerificationError("reverse_values is not Boolean")
    realized_width, realized_height = _mapped_dimensions(
        action,
        width,
        height,
    )
    coordinate_transport = []
    for y in range(height):
        for x in range(width):
            source_pe = y * width + x
            mapped_x, mapped_y = _mapped_coordinate(
                action,
                width,
                height,
                x,
                y,
            )
            coordinate_transport.append(
                {
                    "source_coordinate": [x, y],
                    "source_pe": source_pe,
                    "realized_coordinate": [mapped_x, mapped_y],
                    "realized_pe": mapped_y * realized_width + mapped_x,
                    "transported_semantic_label": list(semantic_frame[source_pe]),
                }
            )
    return {
        "schema": RECORD_SCHEMA,
        "version": RECORD_VERSION,
        "spatial_action": action,
        "reverse_values": reverse_values,
        "source_dimensions": {"width": width, "height": height},
        "realized_dimensions": {
            "width": realized_width,
            "height": realized_height,
        },
        "source_semantic_frame": [list(label) for label in semantic_frame],
        "coordinate_transport": coordinate_transport,
        "source_semantic_role_ordinals": list(semantic_role_ordinals),
        "value_transport": [
            {
                "source_value_id": value_id,
                "realized_value_id": (
                    value_count - 1 - value_id if reverse_values else value_id
                ),
                "transported_semantic_role_ordinal": (semantic_role_ordinals[value_id]),
            }
            for value_id in range(value_count)
        ],
        "inverse": {
            "spatial_action": INVERSES[action],
            "reverse_values": reverse_values,
        },
        "row_major_rank_is_semantic_tie_key": False,
        "workload_constructed": False,
        "schedule_constructed": False,
        "optimizer_executed": False,
        "simulator_or_device_used": False,
        "evidence_eligible": False,
    }


def verify_transform_record(record: object) -> dict[str, object]:
    """Independently reconstruct and verify one parsed transform record."""

    if not isinstance(record, dict):
        raise TransformVerificationError("transform record is not an object")
    required = {
        "schema",
        "version",
        "spatial_action",
        "reverse_values",
        "source_dimensions",
        "realized_dimensions",
        "source_semantic_frame",
        "coordinate_transport",
        "source_semantic_role_ordinals",
        "value_transport",
        "inverse",
        "row_major_rank_is_semantic_tie_key",
        "workload_constructed",
        "schedule_constructed",
        "optimizer_executed",
        "simulator_or_device_used",
        "evidence_eligible",
    }
    if set(record) != required:
        raise TransformVerificationError("transform record fields are not exact")
    width, height = _dimensions(
        record["source_dimensions"],
        name="source_dimensions",
    )
    value_transport = record["value_transport"]
    if not isinstance(value_transport, list):
        raise TransformVerificationError("value_transport is not an array")
    value_count = _positive_integer(
        "value_count",
        len(value_transport),
        MAX_VALUES,
    )
    action = record["spatial_action"]
    reverse_values = record["reverse_values"]
    if not isinstance(action, str):
        raise TransformVerificationError("spatial_action is not a string")
    semantic_frame = _semantic_frame(
        record["source_semantic_frame"],
        width=width,
        height=height,
    )
    semantic_role_ordinals = _semantic_roles(
        record["source_semantic_role_ordinals"],
        value_count=value_count,
    )
    expected = _expected_record(
        action=action,
        reverse_values=reverse_values,
        width=width,
        height=height,
        value_count=value_count,
        semantic_frame=semantic_frame,
        semantic_role_ordinals=semantic_role_ordinals,
    )
    if record != expected:
        raise TransformVerificationError(
            "record differs from independent exact reconstruction"
        )
    record_sha256 = hashlib.sha256(_canonical_bytes(record)).hexdigest()
    return {
        "schema": RECEIPT_SCHEMA,
        "version": RECEIPT_VERSION,
        "verifier_id": VERIFIER_ID,
        "record_sha256": record_sha256,
        "verified": True,
        "producer_transform_helper_imported": False,
        "workload_constructed": False,
        "schedule_constructed": False,
        "optimizer_executed": False,
        "simulator_or_device_used": False,
        "evidence_eligible": False,
    }


def parse_and_verify_transform_bytes(payload: bytes) -> dict[str, object]:
    """Parse strict ASCII JSON with duplicate rejection, then verify it."""

    if not isinstance(payload, bytes):
        raise TypeError("payload must be bytes")
    if not payload or len(payload) > MAX_INPUT_BYTES:
        raise TransformVerificationError("input size is outside the bound")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise TransformVerificationError("input is not ASCII JSON") from error
    try:
        record = json.loads(
            text,
            object_pairs_hook=_pairs_without_duplicates,
            parse_constant=lambda token: (_ for _ in ()).throw(
                TransformVerificationError(f"nonfinite JSON constant: {token}")
            ),
        )
    except TransformVerificationError:
        raise
    except (json.JSONDecodeError, RecursionError, ValueError) as error:
        raise TransformVerificationError("input is not bounded valid JSON") from error
    return verify_transform_record(record)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify one Experiment017 v3 transform record",
    )
    parser.add_argument("--input", required=True, type=Path)
    return parser


def main() -> int:
    args = _parser().parse_args()
    try:
        payload = args.input.read_bytes()
        receipt = parse_and_verify_transform_bytes(payload)
    except (OSError, TransformVerificationError) as error:
        raise SystemExit(f"verification failed: {error}") from error
    print(_canonical_bytes(receipt).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
