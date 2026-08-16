#!/usr/bin/env python3
"""Deterministic host oracle for the M4 sparse row-spine multicast.

The schedule is built from the manifest-backed fixed-union ELL dependency
graph.  For every owner, it constructs a horizontal spine in the owner's mesh
row and vertical branches only in columns containing consumers.  Every edge is
directed away from the owner, so a two-f32 owner pair can be forwarded without
arithmetic.

This module is intentionally host-only.  It proves topology, coverage,
causality, packing, and payload accounting; it does not predict simulator
cycles or claim a speedup.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import statistics
from typing import Iterable

import numpy as np

from preprocess import (
    HEIGHT,
    N_ATOMS,
    WIDTH,
    PreparedFrame,
    default_dataset_dir,
    prepare_frame,
)


WORDS_PER_OWNER = 2
MASK_DTYPE = np.dtype("<u4")


@dataclass(frozen=True, slots=True)
class SourceTree:
    """One deterministic owner-to-consumers mesh arborescence."""

    source: int
    terminals: tuple[int, ...]
    x_min: int
    x_max: int
    horizontal_edges: tuple[tuple[int, int], ...]
    vertical_edges: tuple[tuple[int, int], ...]
    nodes: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class SparseSchedule:
    """Complete host representation of an M4 schedule."""

    width: int
    height: int
    n_owners: int
    words_per_owner: int
    trees: tuple[SourceTree, ...]
    x_min: np.ndarray
    x_max: np.ndarray
    send_south_masks: np.ndarray
    receive_from_north_masks: np.ndarray
    send_north_masks: np.ndarray
    receive_from_south_masks: np.ndarray
    membership: np.ndarray
    required: np.ndarray


def _readonly(array: np.ndarray) -> np.ndarray:
    result = np.ascontiguousarray(array)
    result.flags.writeable = False
    return result


def _rank(x: int, y: int, width: int) -> int:
    return y * width + x


def _xy(rank: int, width: int) -> tuple[int, int]:
    y, x = divmod(rank, width)
    return x, y


def union_neighbors(prepared: PreparedFrame) -> tuple[tuple[int, ...], ...]:
    """Return sorted fixed-union ELL neighbors for every destination row."""

    height, width, _ = prepared.row_length.shape
    n_owners = height * width
    columns = np.asarray(prepared.columns).reshape(n_owners, -1)
    lengths = np.asarray(prepared.row_length).reshape(n_owners)
    result: list[tuple[int, ...]] = []
    for destination in range(n_owners):
        length = int(lengths[destination])
        if length < 0 or length > columns.shape[1]:
            raise ValueError(f"invalid row length for destination {destination}")
        active = tuple(int(value) for value in columns[destination, :length])
        if active != tuple(sorted(active)):
            raise ValueError(f"ELL row {destination} is not sorted")
        if len(set(active)) != len(active):
            raise ValueError(f"ELL row {destination} contains duplicate owners")
        if destination in active:
            raise ValueError(f"ELL row {destination} contains its diagonal owner")
        if any(owner < 0 or owner >= n_owners for owner in active):
            raise ValueError(f"ELL row {destination} has an out-of-range owner")
        result.append(active)

    for destination, owners in enumerate(result):
        for owner in owners:
            if destination not in result[owner]:
                raise ValueError(
                    "fixed-union dependency graph is not symmetric at "
                    f"({destination},{owner})"
                )
    return tuple(result)


def horizontal_first_tree(
    source: int,
    terminals: Iterable[int],
    width: int,
    height: int,
) -> SourceTree:
    """Construct the deterministic horizontal-spine/vertical-branch tree."""

    n_owners = width * height
    if width <= 0 or height <= 0:
        raise ValueError("mesh dimensions must be positive")
    if source < 0 or source >= n_owners:
        raise ValueError("source is outside the mesh")
    terminal_tuple = tuple(sorted(set(int(value) for value in terminals)))
    if not terminal_tuple or source not in terminal_tuple:
        raise ValueError("terminals must include the source")
    if any(value < 0 or value >= n_owners for value in terminal_tuple):
        raise ValueError("terminal is outside the mesh")

    source_x, source_y = _xy(source, width)
    terminal_x = [_xy(value, width)[0] for value in terminal_tuple]
    x_min = min(terminal_x)
    x_max = max(terminal_x)

    horizontal: list[tuple[int, int]] = []
    for x in range(source_x, x_min, -1):
        horizontal.append(
            (_rank(x, source_y, width), _rank(x - 1, source_y, width))
        )
    for x in range(source_x, x_max):
        horizontal.append(
            (_rank(x, source_y, width), _rank(x + 1, source_y, width))
        )

    by_column: dict[int, list[int]] = {}
    for terminal in terminal_tuple:
        x, y = _xy(terminal, width)
        by_column.setdefault(x, []).append(y)

    vertical: list[tuple[int, int]] = []
    for x in sorted(by_column):
        low = min(source_y, min(by_column[x]))
        high = max(source_y, max(by_column[x]))
        for y in range(source_y, low, -1):
            vertical.append((_rank(x, y, width), _rank(x, y - 1, width)))
        for y in range(source_y, high):
            vertical.append((_rank(x, y, width), _rank(x, y + 1, width)))

    nodes = {source}
    for parent, child in (*horizontal, *vertical):
        nodes.add(parent)
        nodes.add(child)
    return SourceTree(
        source=source,
        terminals=terminal_tuple,
        x_min=x_min,
        x_max=x_max,
        horizontal_edges=tuple(horizontal),
        vertical_edges=tuple(vertical),
        nodes=tuple(sorted(nodes)),
    )


def _terminals_by_source(
    neighbors: tuple[tuple[int, ...], ...],
) -> tuple[tuple[int, ...], ...]:
    n_owners = len(neighbors)
    terminals: list[list[int]] = [[source] for source in range(n_owners)]
    for destination, owners in enumerate(neighbors):
        for source in owners:
            terminals[source].append(destination)
    return tuple(tuple(sorted(set(values))) for values in terminals)


def _assemble_arrays(
    trees: tuple[SourceTree, ...],
    neighbors: tuple[tuple[int, ...], ...],
    width: int,
    height: int,
) -> tuple[np.ndarray, ...]:
    n_owners = width * height
    stages = height - 1
    x_min = np.asarray([tree.x_min for tree in trees], dtype=MASK_DTYPE)
    x_max = np.asarray([tree.x_max for tree in trees], dtype=MASK_DTYPE)
    shape = (height, width, stages)
    send_south = np.zeros(shape, dtype=MASK_DTYPE)
    receive_from_north = np.zeros(shape, dtype=MASK_DTYPE)
    send_north = np.zeros(shape, dtype=MASK_DTYPE)
    receive_from_south = np.zeros(shape, dtype=MASK_DTYPE)
    membership = np.zeros((n_owners, n_owners), dtype=np.bool_)
    required = np.zeros((n_owners, n_owners), dtype=np.bool_)

    for destination, owners in enumerate(neighbors):
        required[destination, destination] = True
        required[destination, list(owners)] = True

    for tree in trees:
        source_y, owner_column = divmod(tree.source, width)
        bit = np.uint32(1 << owner_column)
        membership[list(tree.nodes), tree.source] = True
        for parent, child in tree.vertical_edges:
            parent_x, parent_y = _xy(parent, width)
            child_x, child_y = _xy(child, width)
            if parent_x != child_x:
                raise ValueError("vertical tree edge changes columns")
            if child_y == parent_y + 1:
                stage = parent_y - source_y
                if stage < 0 or stage >= stages:
                    raise ValueError("southbound edge has an invalid stage")
                send_south[parent_y, parent_x, stage] |= bit
                receive_from_north[child_y, child_x, stage] |= bit
            elif child_y == parent_y - 1:
                stage = source_y - parent_y
                if stage < 0 or stage >= stages:
                    raise ValueError("northbound edge has an invalid stage")
                send_north[parent_y, parent_x, stage] |= bit
                receive_from_south[child_y, child_x, stage] |= bit
            else:
                raise ValueError("vertical tree edge is not mesh-adjacent")

    return (
        x_min,
        x_max,
        send_south,
        receive_from_north,
        send_north,
        receive_from_south,
        membership,
        required,
    )


def build_sparse_schedule(prepared: PreparedFrame) -> SparseSchedule:
    """Build the fixed-union sparse multicast schedule."""

    height, width, _ = prepared.row_length.shape
    n_owners = width * height
    neighbors = union_neighbors(prepared)
    terminals = _terminals_by_source(neighbors)
    trees = tuple(
        horizontal_first_tree(source, terminals[source], width, height)
        for source in range(n_owners)
    )
    arrays = _assemble_arrays(trees, neighbors, width, height)
    schedule = SparseSchedule(
        width=width,
        height=height,
        n_owners=n_owners,
        words_per_owner=WORDS_PER_OWNER,
        trees=trees,
        x_min=_readonly(arrays[0]),
        x_max=_readonly(arrays[1]),
        send_south_masks=_readonly(arrays[2]),
        receive_from_north_masks=_readonly(arrays[3]),
        send_north_masks=_readonly(arrays[4]),
        receive_from_south_masks=_readonly(arrays[5]),
        membership=_readonly(arrays[6]),
        required=_readonly(arrays[7]),
    )
    validate_sparse_schedule(schedule, prepared)
    return schedule


def _assert_array_equal(name: str, observed: np.ndarray, expected: np.ndarray) -> None:
    if observed.shape != expected.shape:
        raise ValueError(
            f"{name} shape {observed.shape} does not match {expected.shape}"
        )
    if observed.dtype != expected.dtype:
        raise ValueError(
            f"{name} dtype {observed.dtype} does not match {expected.dtype}"
        )
    mismatch = np.argwhere(observed != expected)
    if mismatch.size:
        index = tuple(int(value) for value in mismatch[0])
        raise ValueError(
            f"{name} differs at {index}: "
            f"observed={observed[index]!r}, expected={expected[index]!r}"
        )


def _validate_tree(tree: SourceTree, expected: SourceTree, width: int) -> None:
    if tree != expected:
        raise ValueError(f"source {expected.source} tree is not canonical")
    edges = (*tree.horizontal_edges, *tree.vertical_edges)
    if len(edges) != len(set(edges)):
        raise ValueError(f"source {tree.source} has duplicate directed edges")
    undirected = {tuple(sorted(edge)) for edge in edges}
    if len(undirected) != len(edges):
        raise ValueError(f"source {tree.source} reuses an undirected edge")
    for parent, child in edges:
        parent_x, parent_y = _xy(parent, width)
        child_x, child_y = _xy(child, width)
        if abs(parent_x - child_x) + abs(parent_y - child_y) != 1:
            raise ValueError(f"source {tree.source} has a non-mesh edge")

    node_set = set(tree.nodes)
    if not set(tree.terminals).issubset(node_set):
        raise ValueError(f"source {tree.source} does not cover every terminal")
    if len(edges) != len(node_set) - 1:
        raise ValueError(f"source {tree.source} is not a tree by edge count")
    children: dict[int, list[int]] = {node: [] for node in node_set}
    indegree = {node: 0 for node in node_set}
    for parent, child in edges:
        children[parent].append(child)
        indegree[child] += 1
    if indegree[tree.source] != 0:
        raise ValueError(f"source {tree.source} has a parent")
    if any(
        degree != 1
        for node, degree in indegree.items()
        if node != tree.source
    ):
        raise ValueError(f"source {tree.source} is not an arborescence")
    reached = {tree.source}
    frontier = [tree.source]
    while frontier:
        parent = frontier.pop()
        for child in children[parent]:
            if child in reached:
                raise ValueError(f"source {tree.source} has a directed cycle")
            reached.add(child)
            frontier.append(child)
    if reached != node_set:
        raise ValueError(f"source {tree.source} tree is disconnected")


def _replay_stages(schedule: SparseSchedule) -> np.ndarray:
    """Replay all 20 stages and reject send-before-receive or duplicate delivery."""

    resident = np.eye(schedule.n_owners, dtype=np.bool_)
    for stage in range(schedule.width - 1):
        additions: list[tuple[int, int]] = []
        for tree in schedule.trees:
            source_x, _ = _xy(tree.source, schedule.width)
            for parent, child in tree.horizontal_edges:
                parent_x, _ = _xy(parent, schedule.width)
                edge_stage = abs(parent_x - source_x)
                if edge_stage != stage:
                    continue
                if not resident[parent, tree.source]:
                    raise ValueError(
                        f"horizontal stage {stage} forwards owner {tree.source} "
                        "before it is resident"
                    )
                if resident[child, tree.source]:
                    raise ValueError(
                        f"horizontal stage {stage} delivers owner {tree.source} twice"
                    )
                additions.append((child, tree.source))
        for child, source in additions:
            resident[child, source] = True

    low_mask = (1 << schedule.width) - 1
    directional = (
        ("south", schedule.send_south_masks, 1),
        ("north", schedule.send_north_masks, -1),
    )
    for stage in range(schedule.height - 1):
        additions = []
        for direction, masks, delta_y in directional:
            for y in range(schedule.height):
                destination_y = y + delta_y
                if destination_y < 0 or destination_y >= schedule.height:
                    if np.any(masks[y, :, stage]):
                        raise ValueError(
                            f"{direction} stage {stage} sends outside the mesh"
                        )
                    continue
                for x in range(schedule.width):
                    mask = int(masks[y, x, stage])
                    if mask & ~low_mask:
                        raise ValueError(
                            f"{direction} stage {stage} uses a mask bit >= width"
                        )
                    source_row = y - stage if direction == "south" else y + stage
                    if source_row < 0 or source_row >= schedule.height:
                        if mask:
                            raise ValueError(
                                f"{direction} stage {stage} implies an invalid owner row"
                            )
                        continue
                    parent = _rank(x, y, schedule.width)
                    child = _rank(x, destination_y, schedule.width)
                    for owner_column in range(schedule.width):
                        if not mask & (1 << owner_column):
                            continue
                        owner = _rank(owner_column, source_row, schedule.width)
                        if not resident[parent, owner]:
                            raise ValueError(
                                f"{direction} stage {stage} forwards owner {owner} "
                                "before it is resident"
                            )
                        if resident[child, owner]:
                            raise ValueError(
                                f"{direction} stage {stage} delivers owner {owner} twice"
                            )
                        additions.append((child, owner))
        for child, owner in additions:
            resident[child, owner] = True
    return resident


def validate_sparse_schedule(
    schedule: SparseSchedule,
    prepared: PreparedFrame,
) -> None:
    """Fail closed unless topology, masks, packing, and stage replay all agree."""

    height, width, _ = prepared.row_length.shape
    n_owners = width * height
    if (
        schedule.width,
        schedule.height,
        schedule.n_owners,
        schedule.words_per_owner,
    ) != (width, height, n_owners, WORDS_PER_OWNER):
        raise ValueError("schedule dimensions or owner-pair width are invalid")
    if len(schedule.trees) != n_owners:
        raise ValueError("schedule must contain exactly one tree per owner")

    neighbors = union_neighbors(prepared)
    terminals = _terminals_by_source(neighbors)
    expected_trees = tuple(
        horizontal_first_tree(source, terminals[source], width, height)
        for source in range(n_owners)
    )
    for source, (tree, expected) in enumerate(zip(schedule.trees, expected_trees)):
        if tree.source != source:
            raise ValueError("trees are not in owner-rank order")
        _validate_tree(tree, expected, width)

    expected_arrays = _assemble_arrays(expected_trees, neighbors, width, height)
    observed_arrays = (
        schedule.x_min,
        schedule.x_max,
        schedule.send_south_masks,
        schedule.receive_from_north_masks,
        schedule.send_north_masks,
        schedule.receive_from_south_masks,
        schedule.membership,
        schedule.required,
    )
    names = (
        "x_min",
        "x_max",
        "send_south_masks",
        "receive_from_north_masks",
        "send_north_masks",
        "receive_from_south_masks",
        "membership",
        "required",
    )
    for name, observed, expected in zip(names, observed_arrays, expected_arrays):
        _assert_array_equal(name, np.asarray(observed), expected)

    for y in range(height - 1):
        _assert_array_equal(
            f"south/north receive masks at link row {y}",
            schedule.send_south_masks[y, :, :],
            schedule.receive_from_north_masks[y + 1, :, :],
        )
    for y in range(1, height):
        _assert_array_equal(
            f"north/south receive masks at link row {y}",
            schedule.send_north_masks[y, :, :],
            schedule.receive_from_south_masks[y - 1, :, :],
        )
    if np.any(schedule.required & ~schedule.membership):
        destination, owner = (
            int(value)
            for value in np.argwhere(schedule.required & ~schedule.membership)[0]
        )
        raise ValueError(
            f"required owner {owner} is absent at destination {destination}"
        )
    replayed = _replay_stages(schedule)
    _assert_array_equal("stage-replayed membership", replayed, schedule.membership)


def expected_sparse_vector(
    schedule: SparseSchedule,
    owner_pairs: np.ndarray,
) -> np.ndarray:
    """Materialize the exact sparse-storage oracle in frozen M1 vector packing."""

    pairs = np.asarray(owner_pairs, dtype=np.float32)
    if pairs.shape != (schedule.n_owners, schedule.words_per_owner):
        raise ValueError(
            "owner_pairs must have shape "
            f"({schedule.n_owners},{schedule.words_per_owner})"
        )
    if np.any(~np.isfinite(pairs)):
        raise ValueError("owner_pairs contains nonfinite values")
    packed = np.zeros(
        (
            schedule.height,
            schedule.width,
            schedule.words_per_owner * schedule.n_owners,
        ),
        dtype=np.float32,
    )
    flat = packed.reshape(schedule.n_owners, -1)
    for owner in range(schedule.n_owners):
        destinations = np.flatnonzero(schedule.membership[:, owner])
        flat[destinations, owner] = pairs[owner, 0]
        flat[destinations, schedule.n_owners + owner] = pairs[owner, 1]
    return packed


def validate_sparse_vector(
    observed: np.ndarray,
    schedule: SparseSchedule,
    owner_pairs: np.ndarray,
) -> None:
    """Require every predicted present or absent slot to match as raw f32 bits."""

    expected = expected_sparse_vector(schedule, owner_pairs)
    values = np.asarray(observed, dtype=np.float32)
    if values.shape != expected.shape:
        raise AssertionError(
            f"sparse_vector shape {values.shape} does not match {expected.shape}"
        )
    observed_bits = values.view(np.uint32)
    expected_bits = expected.view(np.uint32)
    mismatch = np.argwhere(observed_bits != expected_bits)
    if mismatch.size:
        y, x, slot = (int(value) for value in mismatch[0])
        raise AssertionError(
            "bitwise sparse-vector mismatch at "
            f"PE ({x},{y}) slot {slot}: "
            f"observed=0x{int(observed_bits[y, x, slot]):08x}, "
            f"expected=0x{int(expected_bits[y, x, slot]):08x}"
        )


def _pack_owner_bitsets(
    membership: np.ndarray,
    *,
    width: int,
    height: int,
) -> np.ndarray:
    n_owners = width * height
    words = (n_owners + 31) // 32
    result = np.zeros((height, width, words), dtype=MASK_DTYPE)
    for destination in range(n_owners):
        y, x = divmod(destination, width)
        for owner in np.flatnonzero(membership[destination]):
            owner_value = int(owner)
            result[y, x, owner_value // 32] |= np.uint32(
                1 << (owner_value % 32)
            )
    return result


def _event_arrays(schedule: SparseSchedule) -> dict[str, np.ndarray]:
    terminal_pairs: list[tuple[int, int]] = []
    horizontal: list[tuple[int, int, int, int]] = []
    vertical: list[tuple[int, int, int, int]] = []
    for tree in schedule.trees:
        source_x, _ = _xy(tree.source, schedule.width)
        terminal_pairs.extend((tree.source, terminal) for terminal in tree.terminals)
        for parent, child in tree.horizontal_edges:
            parent_x, _ = _xy(parent, schedule.width)
            horizontal.append(
                (tree.source, parent, child, abs(parent_x - source_x))
            )
        source_y = tree.source // schedule.width
        for parent, child in tree.vertical_edges:
            _, parent_y = _xy(parent, schedule.width)
            vertical.append(
                (tree.source, parent, child, abs(parent_y - source_y))
            )
    return {
        "x_min": np.asarray(schedule.x_min, dtype=MASK_DTYPE),
        "x_max": np.asarray(schedule.x_max, dtype=MASK_DTYPE),
        "send_south_masks": np.asarray(
            schedule.send_south_masks, dtype=MASK_DTYPE
        ),
        "receive_from_north_masks": np.asarray(
            schedule.receive_from_north_masks, dtype=MASK_DTYPE
        ),
        "send_north_masks": np.asarray(
            schedule.send_north_masks, dtype=MASK_DTYPE
        ),
        "receive_from_south_masks": np.asarray(
            schedule.receive_from_south_masks, dtype=MASK_DTYPE
        ),
        "membership_owner_bitsets": _pack_owner_bitsets(
            schedule.membership, width=schedule.width, height=schedule.height
        ),
        "required_owner_bitsets": _pack_owner_bitsets(
            schedule.required, width=schedule.width, height=schedule.height
        ),
        "terminal_pairs": np.asarray(terminal_pairs, dtype=MASK_DTYPE),
        "horizontal_edge_events": np.asarray(horizontal, dtype=MASK_DTYPE),
        "vertical_owner_edge_events": np.asarray(vertical, dtype=MASK_DTYPE),
    }


def _sha256_array(array: np.ndarray) -> str:
    contiguous = np.ascontiguousarray(array)
    return hashlib.sha256(contiguous.view(np.uint8)).hexdigest()


def schedule_fingerprint(schedule: SparseSchedule) -> str:
    """Hash every canonical schedule array with names, dtypes, and shapes."""

    digest = hashlib.sha256()
    for name, array in sorted(_event_arrays(schedule).items()):
        contiguous = np.ascontiguousarray(array)
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(contiguous.dtype).encode("ascii"))
        digest.update(b"\0")
        digest.update(",".join(str(value) for value in contiguous.shape).encode("ascii"))
        digest.update(b"\0")
        digest.update(contiguous.view(np.uint8))
    return digest.hexdigest()


def _popcounts(masks: np.ndarray) -> list[int]:
    return [
        int(int(value).bit_count())
        for value in np.asarray(masks).reshape(-1)
        if int(value) != 0
    ]


def schedule_metrics(schedule: SparseSchedule) -> dict[str, object]:
    horizontal_by_stage = [0] * (schedule.width - 1)
    vertical_by_stage = [0] * (schedule.height - 1)
    horizontal_events = 0
    vertical_events = 0
    for tree in schedule.trees:
        source_x, source_y = _xy(tree.source, schedule.width)
        for parent, _ in tree.horizontal_edges:
            parent_x, _ = _xy(parent, schedule.width)
            horizontal_by_stage[abs(parent_x - source_x)] += 1
            horizontal_events += 1
        for parent, _ in tree.vertical_edges:
            _, parent_y = _xy(parent, schedule.width)
            vertical_by_stage[abs(parent_y - source_y)] += 1
            vertical_events += 1

    south_counts = _popcounts(schedule.send_south_masks)
    north_counts = _popcounts(schedule.send_north_masks)
    batch_sizes = south_counts + north_counts
    batches_by_stage = [
        int(np.count_nonzero(schedule.send_south_masks[:, :, stage]))
        + int(np.count_nonzero(schedule.send_north_masks[:, :, stage]))
        for stage in range(schedule.height - 1)
    ]
    batch_distribution = {
        str(size): batch_sizes.count(size)
        for size in sorted(set(batch_sizes))
    }
    tree_events = horizontal_events + vertical_events
    full_word_hops = (
        schedule.words_per_owner
        * schedule.n_owners
        * (schedule.n_owners - 1)
    )
    sparse_word_hops = schedule.words_per_owner * tree_events
    full_logical_paired_transfers = (
        schedule.height * schedule.width * (schedule.width - 1)
        + schedule.width * schedule.height * (schedule.height - 1)
    )
    current_m3_dsr_operations = (
        schedule.height * schedule.width * (schedule.width - 1)
        + 2 * schedule.width * schedule.height * (schedule.height - 1)
    )
    return {
        "directed_ell_dependencies": int(np.count_nonzero(schedule.required))
        - schedule.n_owners,
        "terminals_including_roots": int(np.count_nonzero(schedule.required)),
        "horizontal_tree_edge_events": horizontal_events,
        "vertical_owner_edge_events": vertical_events,
        "directed_tree_edge_events": tree_events,
        "tree_memberships": int(np.count_nonzero(schedule.membership)),
        "transit_only_memberships": int(
            np.count_nonzero(schedule.membership & ~schedule.required)
        ),
        "maximum_owners_resident_on_one_pe": int(
            np.max(np.count_nonzero(schedule.membership, axis=1))
        ),
        "payload_words_per_owner": schedule.words_per_owner,
        "sparse_payload_word_hops": sparse_word_hops,
        "exact_allgather_payload_word_hops": full_word_hops,
        "payload_reduction_fraction": 1.0 - sparse_word_hops / full_word_hops,
        "horizontal_events_by_stage": horizontal_by_stage,
        "vertical_owner_events_by_stage": vertical_by_stage,
        "nonempty_vertical_batches": len(batch_sizes),
        "vertical_batches_by_stage": batches_by_stage,
        "vertical_batch_size_median": float(statistics.median(batch_sizes)),
        "vertical_batch_size_maximum": max(batch_sizes),
        "vertical_batch_size_distribution": batch_distribution,
        "proposed_packed_dsr_operations": horizontal_events + len(batch_sizes),
        "exact_allgather_logical_paired_transfers": full_logical_paired_transfers,
        "current_m3_physical_dsr_operations": current_m3_dsr_operations,
        "operation_accounting_note": (
            "The proposed M4 count assumes one contiguous 2*k-word DSR operation "
            "per vertical batch. The current M3 control sends its S and T "
            "vertical blocks in separate DSR operations; 2,100 is only its "
            "logical paired-transfer count, while 2,730 is its source-derived "
            "physical DSR-operation count."
        ),
    }


def _array_record(array: np.ndarray) -> dict[str, object]:
    contiguous = np.ascontiguousarray(array)
    return {
        "dtype": str(contiguous.dtype),
        "shape": list(contiguous.shape),
        "sha256": _sha256_array(contiguous),
    }


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def schedule_record(
    schedule: SparseSchedule,
    prepared: PreparedFrame,
) -> dict[str, object]:
    """Return a machine-readable, evidence-bound host qualification record."""

    validate_sparse_schedule(schedule, prepared)
    arrays = _event_arrays(schedule)
    return {
        "schema_version": 1,
        "experiment": "006_cho105_sparse_wse_m4_sparse_multicast_host",
        "status": "host_schedule_validated",
        "target": "host_topology_oracle_only",
        "dataset": {
            "dataset_id": prepared.trajectory.dataset_id,
            "source_timestep": prepared.source_timestep,
            "chemistry_payload_sha256": prepared.trajectory.payload_sha256,
            "source_evidence_payload_sha256": prepared.evidence.payload_sha256,
            "source_frame_sha256": list(prepared.source_frame_hashes),
            "union_edge_count": prepared.union_edge_count,
            "maximum_union_degree": prepared.max_degree,
        },
        "source": {
            "schedule_generator": str(Path(__file__).resolve()),
            "schedule_generator_sha256": _sha256_file(Path(__file__)),
            "preprocess_sha256": _sha256_file(
                Path(__file__).with_name("preprocess.py")
            ),
            "row_length_sha256": _sha256_array(prepared.row_length),
            "columns_sha256": _sha256_array(prepared.columns),
        },
        "mesh": {
            "width": schedule.width,
            "height": schedule.height,
            "owners": schedule.n_owners,
            "mapping": "row-major owner rank y*width+x",
        },
        "route": {
            "name": "deterministic_horizontal_first_row_spine_multicast",
            "horizontal_stages": schedule.width - 1,
            "vertical_stages": schedule.height - 1,
            "schedule_fingerprint_sha256": schedule_fingerprint(schedule),
        },
        "metrics": schedule_metrics(schedule),
        "schedule_arrays": {
            name: _array_record(array) for name, array in sorted(arrays.items())
        },
        "validation": {
            "canonical_tree_per_owner": True,
            "mesh_adjacent": True,
            "connected_and_acyclic": True,
            "terminal_coverage": True,
            "required_ell_coverage": True,
            "sender_receiver_masks_paired": True,
            "twenty_stage_causal_replay": True,
            "raw_bit_payload_validation": "defined_but_not_yet_run_on_device",
        },
        "claim_boundary": (
            "Topology- and dataset-derived host schedule facts only. Payload "
            "word-hops exclude headers, control wavelets, task activations, "
            "queueing, backpressure, barriers, local packing, and cycles. No "
            "simulator or hardware speedup is inferred."
        ),
        "next_gate": (
            "Compile one same-image M4 program containing the packed-exact P "
            "control and the graph-selective sparse S arm; prove raw-bit storage and "
            "ordered-f32 SpMV parity before retaining timing."
        ),
    }


def _emit(record: dict[str, object], output: Path | None) -> None:
    text = json.dumps(record, indent=2, sort_keys=True) + "\n"
    if output is None:
        print(text, end="")
        return
    resolved = output.expanduser().resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    with resolved.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", type=Path, default=default_dataset_dir())
    parser.add_argument("--timestep", type=int, default=0)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    prepared = prepare_frame(args.dataset_dir, timestep=args.timestep)
    schedule = build_sparse_schedule(prepared)
    _emit(schedule_record(schedule, prepared), args.output)


if __name__ == "__main__":
    main()
