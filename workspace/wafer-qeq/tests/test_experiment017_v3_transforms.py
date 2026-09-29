from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "transform_contract_v1.py"
)
SPEC = importlib.util.spec_from_file_location(
    "experiment017_transform_contract_v1",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
contract = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = contract
SPEC.loader.exec_module(contract)


def _canonical_sha256(record: object) -> str:
    payload = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")
    return hashlib.sha256(payload).hexdigest()


@pytest.mark.parametrize(
    ("width", "height"),
    ((1, 1), (2, 3), (3, 2), (3, 3), (4, 3)),
)
def test_all_actions_are_coordinate_bijections_and_adjacency_isometries(
    width: int,
    height: int,
) -> None:
    for action in contract.all_grid_actions_v1():
        realized_width, realized_height = action.realized_dimensions(
            width,
            height,
        )
        mapped = {
            action.map_coordinate(width, height, x, y)
            for y in range(height)
            for x in range(width)
        }
        assert mapped == {
            (x, y) for y in range(realized_height) for x in range(realized_width)
        }
        for y in range(height):
            for x in range(width):
                for delta_x, delta_y in ((1, 0), (0, 1)):
                    other_x = x + delta_x
                    other_y = y + delta_y
                    if other_x >= width or other_y >= height:
                        continue
                    first = action.map_coordinate(width, height, x, y)
                    second = action.map_coordinate(
                        width,
                        height,
                        other_x,
                        other_y,
                    )
                    assert abs(first[0] - second[0]) + abs(first[1] - second[1]) == 1


def test_registered_generators_have_exact_geometry_and_value_action() -> None:
    mirror = contract.GridActionV1(contract.MIRROR_X)
    assert mirror.realized_dimensions(4, 3) == (4, 3)
    assert mirror.map_coordinate(4, 3, 0, 2) == (3, 2)

    transpose = contract.GridActionV1(contract.TRANSPOSE_MAIN)
    assert transpose.realized_dimensions(4, 3) == (3, 4)
    assert transpose.map_coordinate(4, 3, 3, 2) == (2, 3)

    reversal = contract.GridActionV1(contract.IDENTITY, reverse_values=True)
    assert tuple(reversal.map_value(5, value_id) for value_id in range(5)) == (
        4,
        3,
        2,
        1,
        0,
    )


def test_d4_times_c2_composition_and_inverse_laws_are_exact() -> None:
    actions = contract.all_grid_actions_v1()
    assert len(actions) == 16
    assert len(set(actions)) == 16
    identity = contract.GridActionV1(contract.IDENTITY)
    for first in actions:
        assert first.followed_by(first.inverse()) == identity
        assert first.inverse().followed_by(first) == identity
        for second in actions:
            composed = first.followed_by(second)
            assert composed in actions
            for width, height in ((2, 3), (3, 3), (4, 3)):
                intermediate_width, intermediate_height = first.realized_dimensions(
                    width, height
                )
                final_width, final_height = second.realized_dimensions(
                    intermediate_width,
                    intermediate_height,
                )
                assert composed.realized_dimensions(width, height) == (
                    final_width,
                    final_height,
                )
                for y in range(height):
                    for x in range(width):
                        middle = first.map_coordinate(width, height, x, y)
                        observed = second.map_coordinate(
                            intermediate_width,
                            intermediate_height,
                            *middle,
                        )
                        assert composed.map_coordinate(width, height, x, y) == observed
                for value_id in range(5):
                    middle_value = first.map_value(5, value_id)
                    observed_value = second.map_value(5, middle_value)
                    assert composed.map_value(5, value_id) == observed_value


def test_parent_child_inverse_recanonicalization_is_exact() -> None:
    for action in contract.all_grid_actions_v1():
        width, height = 4, 3
        inverse = action.inverse()
        child_width, child_height = action.realized_dimensions(width, height)
        for y in range(height):
            for x in range(width):
                child = action.map_coordinate(width, height, x, y)
                assert inverse.map_coordinate(
                    child_width,
                    child_height,
                    *child,
                ) == (x, y)
        for value_id in range(8):
            child_value = action.map_value(8, value_id)
            assert inverse.map_value(8, child_value) == value_id


def test_semantic_frame_and_roles_survive_child_inverse_composition() -> None:
    action = contract.GridActionV1(
        contract.TRANSPOSE_MAIN,
        reverse_values=True,
    )
    width, height, value_count = 4, 3, 8
    base_frame = tuple((100 + x, 200 + y) for y in range(height) for x in range(width))
    base_roles = tuple(range(value_count))
    child_frame = contract.transported_semantic_frame_v1(
        action,
        width=width,
        height=height,
        semantic_frame=base_frame,
    )
    child_roles = contract.transported_semantic_roles_v1(
        action,
        value_count=value_count,
        semantic_role_ordinals=base_roles,
    )
    assert child_roles == tuple(reversed(base_roles))
    child_width, child_height = action.realized_dimensions(width, height)
    restored_frame = contract.transported_semantic_frame_v1(
        action.inverse(),
        width=child_width,
        height=child_height,
        semantic_frame=child_frame,
    )
    restored_roles = contract.transported_semantic_roles_v1(
        action.inverse(),
        value_count=value_count,
        semantic_role_ordinals=child_roles,
    )
    assert restored_frame == base_frame
    assert restored_roles == base_roles

    child_record = contract.transform_record_v1(
        action.inverse(),
        width=child_width,
        height=child_height,
        value_count=value_count,
        semantic_frame=child_frame,
        semantic_role_ordinals=child_roles,
    )
    assert child_record["source_semantic_frame"] == [
        list(label) for label in child_frame
    ]
    assert child_record["source_semantic_role_ordinals"] == list(child_roles)


def test_nonpermutation_semantic_inputs_fail_closed() -> None:
    action = contract.GridActionV1(contract.IDENTITY)
    with pytest.raises(contract.TransformContractV1Error):
        contract.transform_record_v1(
            action,
            width=2,
            height=2,
            value_count=2,
            semantic_frame=((0, 0), (0, 0), (1, 0), (1, 1)),
        )
    with pytest.raises(contract.TransformContractV1Error):
        contract.transform_record_v1(
            action,
            width=2,
            height=2,
            value_count=2,
            semantic_role_ordinals=(0, 0),
        )


def test_transported_semantic_frame_never_uses_realized_rank_as_label() -> None:
    action = contract.GridActionV1(contract.TRANSPOSE_MAIN)
    record = contract.transform_record_v1(
        action,
        width=2,
        height=3,
        value_count=4,
    )
    entries = record["coordinate_transport"]
    assert [entry["source_pe"] for entry in entries] == list(range(6))
    assert [entry["realized_pe"] for entry in entries] != list(range(6))
    assert all(
        entry["transported_semantic_label"] == entry["source_coordinate"]
        for entry in entries
    )
    assert record["row_major_rank_is_semantic_tie_key"] is False


def test_transform_records_are_canonical_and_outcome_free() -> None:
    action = contract.GridActionV1(
        contract.TRANSPOSE_ANTI,
        reverse_values=True,
    )
    first = contract.transform_record_v1(
        action,
        width=4,
        height=3,
        value_count=8,
    )
    second = contract.transform_record_v1(
        action,
        width=4,
        height=3,
        value_count=8,
    )
    assert first == second
    assert contract.transform_sha256_v1(
        action,
        width=4,
        height=3,
        value_count=8,
    ) == _canonical_sha256(first)
    encoded = json.dumps(first, sort_keys=True)
    assert not any(
        token in encoded
        for token in (
            '"cycles"',
            '"objective"',
            '"oracle_label"',
            '"schedule"',
            '"wall_time"',
        )
    )


@pytest.mark.parametrize(
    "arguments",
    (
        {"spatial_action": "unknown"},
        {"spatial_action": contract.IDENTITY, "reverse_values": 1},
        {"spatial_action": contract.IDENTITY, "version": 2},
    ),
)
def test_invalid_action_records_fail_closed(arguments: dict[str, object]) -> None:
    with pytest.raises(contract.TransformContractV1Error):
        contract.GridActionV1(**arguments)


@pytest.mark.parametrize(
    ("width", "height", "x", "y"),
    ((0, 3, 0, 0), (2, 0, 0, 0), (2, 3, -1, 0), (2, 3, 2, 0)),
)
def test_invalid_coordinate_domains_fail_closed(
    width: int,
    height: int,
    x: int,
    y: int,
) -> None:
    action = contract.GridActionV1(contract.IDENTITY)
    with pytest.raises(contract.TransformContractV1Error):
        action.map_coordinate(width, height, x, y)
