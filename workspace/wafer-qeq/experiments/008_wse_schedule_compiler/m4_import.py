#!/usr/bin/env python3
"""Compatibility adapter from frozen M4 semantics to generic schedule IR."""

from __future__ import annotations

from collections import defaultdict
import hashlib

import numpy as np

from waferqeq_compiler import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    verify_schedule,
)


MASK_DTYPE = np.dtype("<u4")
LEGACY_M4_FINGERPRINT = (
    "8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3"
)


M4_ABSTRACT_PROFILE = AbstractProfile(
    profile_id='m4-compatibility-abstract-link-slot-v1',
    slots_per_epoch=2,
    max_batch_words=30,
    max_outgoing_batches_per_pe_slot=1,
    max_incoming_batches_per_pe_slot=1,
    max_resident_words_per_pe=210,
    resource_capacities=(('receiver:recv0', 1), ('sender:send0', 1)),
)


def _xy(pe: int, width: int) -> tuple[int, int]:
    y, x = divmod(pe, width)
    return x, y


def import_m4_sparse_schedule(
    legacy_schedule: object,
    *,
    legacy_fingerprint: str,
    dataset_id: str,
) -> ScheduleIR:
    """Import M4 trees and epoch semantics without treating masks as the IR."""

    observed_legacy_arrays = _legacy_arrays_from_object(legacy_schedule)
    observed_legacy_fingerprint = legacy_fingerprint_from_arrays(
        observed_legacy_arrays
    )
    if not (
        observed_legacy_fingerprint
        == legacy_fingerprint
        == LEGACY_M4_FINGERPRINT
    ):
        raise ValueError(
            'computed, supplied, and frozen legacy M4 fingerprints differ'
        )
    if legacy_fingerprint != LEGACY_M4_FINGERPRINT:
        raise ValueError("legacy M4 fingerprint differs from the frozen candidate")
    width = int(getattr(legacy_schedule, "width"))
    height = int(getattr(legacy_schedule, "height"))
    n_owners = int(getattr(legacy_schedule, "n_owners"))
    words_per_owner = int(getattr(legacy_schedule, "words_per_owner"))
    legacy_trees = tuple(getattr(legacy_schedule, "trees"))
    if (width, height, n_owners, words_per_owner) != (15, 7, 105, 2):
        raise ValueError("legacy schedule is not the frozen CHO105 M4 shape")
    if len(legacy_trees) != n_owners:
        raise ValueError("legacy schedule does not have one tree per owner")

    mesh = MeshSpec(width=width, height=height)
    demands = tuple(
        ValueDemand(
            value_id=source,
            source_pe=source,
            terminal_pes=tuple(int(pe) for pe in tree.terminals),
            payload_words=words_per_owner,
        )
        for source, tree in enumerate(legacy_trees)
    )
    workload = WorkloadIR(
        mesh=mesh,
        demands=demands,
        label="m4-cho105-fixed-union-sparse",
        provenance=tuple(
            sorted(
                (
                    ("dataset_id", dataset_id),
                    ("legacy_m4_fingerprint_sha256", legacy_fingerprint),
                    ("owner_mapping", "row-major-y-times-width-plus-x"),
                )
            )
        ),
    )
    trees = tuple(
        MulticastTree(
            value_id=source,
            root_pe=source,
            terminal_pes=demands[source].terminal_pes,
            edges=tuple(
                sorted(
                    tuple(
                        (int(sender), int(receiver))
                        for sender, receiver in (
                            *tree.horizontal_edges,
                            *tree.vertical_edges,
                        )
                    )
                )
            ),
        )
        for source, tree in enumerate(legacy_trees)
    )

    grouped: dict[tuple[int, int, int, int], list[int]] = defaultdict(list)
    for source, tree in enumerate(legacy_trees):
        source_x, source_y = _xy(source, width)
        for sender, receiver in tree.horizontal_edges:
            sender = int(sender)
            receiver = int(receiver)
            sender_x, sender_y = _xy(sender, width)
            receiver_x, receiver_y = _xy(receiver, width)
            if sender_y != source_y or receiver_y != source_y:
                raise ValueError("legacy horizontal edge leaves its source row")
            epoch = abs(sender_x - source_x)
            slot = 0 if receiver_x == sender_x + 1 else 1
            grouped[(epoch, slot, sender, receiver)].append(source)
        for sender, receiver in tree.vertical_edges:
            sender = int(sender)
            receiver = int(receiver)
            sender_x, sender_y = _xy(sender, width)
            receiver_x, receiver_y = _xy(receiver, width)
            if sender_x != receiver_x:
                raise ValueError("legacy vertical edge changes columns")
            stage = abs(sender_y - source_y)
            epoch = width - 1 + stage
            slot = 0 if receiver_y == sender_y + 1 else 1
            grouped[(epoch, slot, sender, receiver)].append(source)

    batches = tuple(
        sorted(
            (
                TransferBatch(
                    epoch=epoch,
                    slot=slot,
                    sender_pe=sender,
                    receiver_pe=receiver,
                    value_ids=tuple(sorted(value_ids)),
                )
                for (epoch, slot, sender, receiver), value_ids in grouped.items()
            ),
            key=lambda batch: batch.sort_key,
        )
    )
    result = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=batches,
        abstract_profile_sha256=abstract_profile_sha256(M4_ABSTRACT_PROFILE),
        algorithm="m4-horizontal-spine-vertical-packed-compatibility-import",
        provenance=tuple(
            sorted(
                (
                    ("legacy_m4_fingerprint_sha256", legacy_fingerprint),
                    ("packing_order", "value-id-ascending-lane-major-S-then-T"),
                    ("phase_order", "H0-H13-then-V0-V5"),
                )
            )
        ),
    )
    verify_schedule(result, profile=M4_ABSTRACT_PROFILE)
    lowered_arrays = lower_to_legacy_m4_arrays(result)
    if set(lowered_arrays) != set(observed_legacy_arrays):
        raise ValueError('generic and legacy M4 array names differ')
    for name in sorted(observed_legacy_arrays):
        observed = np.ascontiguousarray(observed_legacy_arrays[name])
        lowered = np.ascontiguousarray(lowered_arrays[name])
        if (
            observed.dtype != lowered.dtype
            or observed.shape != lowered.shape
            or not np.array_equal(observed, lowered)
        ):
            raise ValueError(
                f'generic lowering differs from supplied legacy array {name!r}'
            )
    return result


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


def _legacy_arrays_from_object(legacy_schedule: object) -> dict[str, np.ndarray]:
    # Reconstruct canonical digest arrays from the supplied object itself.
    width = int(getattr(legacy_schedule, 'width'))
    height = int(getattr(legacy_schedule, 'height'))
    trees = tuple(getattr(legacy_schedule, 'trees'))
    terminal_pairs: list[tuple[int, int]] = []
    horizontal: list[tuple[int, int, int, int]] = []
    vertical: list[tuple[int, int, int, int]] = []
    for tree in trees:
        source = int(getattr(tree, 'source'))
        source_x, source_y = _xy(source, width)
        terminal_pairs.extend(
            (source, int(terminal))
            for terminal in tuple(getattr(tree, 'terminals'))
        )
        for parent, child in tuple(getattr(tree, 'horizontal_edges')):
            parent = int(parent)
            child = int(child)
            parent_x, _ = _xy(parent, width)
            horizontal.append(
                (source, parent, child, abs(parent_x - source_x))
            )
        for parent, child in tuple(getattr(tree, 'vertical_edges')):
            parent = int(parent)
            child = int(child)
            _, parent_y = _xy(parent, width)
            vertical.append(
                (source, parent, child, abs(parent_y - source_y))
            )
    membership = np.asarray(getattr(legacy_schedule, 'membership'))
    required = np.asarray(getattr(legacy_schedule, 'required'))
    return {
        'x_min': np.asarray(getattr(legacy_schedule, 'x_min'), dtype=MASK_DTYPE),
        'x_max': np.asarray(getattr(legacy_schedule, 'x_max'), dtype=MASK_DTYPE),
        'send_south_masks': np.asarray(
            getattr(legacy_schedule, 'send_south_masks'), dtype=MASK_DTYPE
        ),
        'receive_from_north_masks': np.asarray(
            getattr(legacy_schedule, 'receive_from_north_masks'), dtype=MASK_DTYPE
        ),
        'send_north_masks': np.asarray(
            getattr(legacy_schedule, 'send_north_masks'), dtype=MASK_DTYPE
        ),
        'receive_from_south_masks': np.asarray(
            getattr(legacy_schedule, 'receive_from_south_masks'), dtype=MASK_DTYPE
        ),
        'membership_owner_bitsets': _pack_owner_bitsets(
            membership, width=width, height=height
        ),
        'required_owner_bitsets': _pack_owner_bitsets(
            required, width=width, height=height
        ),
        'terminal_pairs': np.asarray(terminal_pairs, dtype=MASK_DTYPE),
        'horizontal_edge_events': np.asarray(horizontal, dtype=MASK_DTYPE),
        'vertical_owner_edge_events': np.asarray(vertical, dtype=MASK_DTYPE),
    }


def lower_to_legacy_m4_arrays(schedule: ScheduleIR) -> dict[str, np.ndarray]:
    """Regenerate all 11 frozen M4 arrays from generic semantic IR."""

    mesh = schedule.workload.mesh
    width = mesh.width
    height = mesh.height
    n_owners = len(schedule.workload.demands)
    if (width, height, n_owners) != (15, 7, 105):
        raise ValueError("legacy M4 lowering requires the frozen 15x7 workload")
    verify_schedule(schedule, profile=M4_ABSTRACT_PROFILE)

    x_min = np.zeros(n_owners, dtype=MASK_DTYPE)
    x_max = np.zeros(n_owners, dtype=MASK_DTYPE)
    membership = np.zeros((n_owners, n_owners), dtype=np.bool_)
    required = np.zeros((n_owners, n_owners), dtype=np.bool_)
    terminal_pairs: list[tuple[int, int]] = []
    horizontal_events: list[tuple[int, int, int, int]] = []
    vertical_events: list[tuple[int, int, int, int]] = []

    tree_edges_by_value: list[set[tuple[int, int]]] = []
    for demand, tree in zip(schedule.workload.demands, schedule.trees):
        source_x, source_y = mesh.coordinates(demand.source_pe)
        terminal_x = [mesh.coordinates(pe)[0] for pe in demand.terminal_pes]
        x_min[demand.value_id] = min(terminal_x)
        x_max[demand.value_id] = max(terminal_x)
        required[list(demand.terminal_pes), demand.value_id] = True
        terminal_pairs.extend(
            (demand.value_id, terminal) for terminal in demand.terminal_pes
        )

        edges = set(tree.edges)
        tree_edges_by_value.append(edges)
        nodes = {tree.root_pe}
        for sender, receiver in edges:
            nodes.update((sender, receiver))
        membership[list(nodes), demand.value_id] = True

        expected_horizontal: list[tuple[int, int]] = []
        for x in range(source_x, int(x_min[demand.value_id]), -1):
            expected_horizontal.append(
                (mesh.rank(x, source_y), mesh.rank(x - 1, source_y))
            )
        for x in range(source_x, int(x_max[demand.value_id])):
            expected_horizontal.append(
                (mesh.rank(x, source_y), mesh.rank(x + 1, source_y))
            )
        if not set(expected_horizontal).issubset(edges):
            raise ValueError("generic tree cannot lower to the M4 horizontal spine")
        for sender, receiver in expected_horizontal:
            sender_x, _ = mesh.coordinates(sender)
            horizontal_events.append(
                (
                    demand.value_id,
                    sender,
                    receiver,
                    abs(sender_x - source_x),
                )
            )

        vertical = [
            edge
            for edge in edges
            if mesh.coordinates(edge[0])[0] == mesh.coordinates(edge[1])[0]
            and mesh.coordinates(edge[0])[1] != mesh.coordinates(edge[1])[1]
        ]

        def vertical_key(edge: tuple[int, int]) -> tuple[int, int, int]:
            sender_x, sender_y = mesh.coordinates(edge[0])
            _, receiver_y = mesh.coordinates(edge[1])
            direction = 0 if receiver_y < sender_y else 1
            return sender_x, direction, abs(sender_y - source_y)

        for sender, receiver in sorted(vertical, key=vertical_key):
            _, sender_y = mesh.coordinates(sender)
            vertical_events.append(
                (
                    demand.value_id,
                    sender,
                    receiver,
                    abs(sender_y - source_y),
                )
            )

    stages = height - 1
    shape = (height, width, stages)
    send_south = np.zeros(shape, dtype=MASK_DTYPE)
    receive_from_north = np.zeros(shape, dtype=MASK_DTYPE)
    send_north = np.zeros(shape, dtype=MASK_DTYPE)
    receive_from_south = np.zeros(shape, dtype=MASK_DTYPE)
    for batch in schedule.batches:
        if batch.epoch < width - 1:
            continue
        stage = batch.epoch - (width - 1)
        sender_x, sender_y = mesh.coordinates(batch.sender_pe)
        receiver_x, receiver_y = mesh.coordinates(batch.receiver_pe)
        if stage >= stages or sender_x != receiver_x:
            raise ValueError("generic batch cannot lower to an M4 vertical stage")
        mask = 0
        expected_source_row = sender_y - stage if batch.slot == 0 else sender_y + stage
        for value_id in batch.value_ids:
            source_x, source_y = mesh.coordinates(
                schedule.workload.demands[value_id].source_pe
            )
            if source_y != expected_source_row:
                raise ValueError("vertical batch mixes M4 owner rows")
            mask |= 1 << source_x
        if mask >= (1 << width):
            raise ValueError("vertical batch uses an out-of-range M4 owner bit")
        if batch.slot == 0 and receiver_y == sender_y + 1:
            send_south[sender_y, sender_x, stage] = np.uint32(mask)
            receive_from_north[receiver_y, receiver_x, stage] = np.uint32(mask)
        elif batch.slot == 1 and receiver_y == sender_y - 1:
            send_north[sender_y, sender_x, stage] = np.uint32(mask)
            receive_from_south[receiver_y, receiver_x, stage] = np.uint32(mask)
        else:
            raise ValueError("vertical batch slot/direction is not M4-compatible")

    return {
        "x_min": x_min,
        "x_max": x_max,
        "send_south_masks": send_south,
        "receive_from_north_masks": receive_from_north,
        "send_north_masks": send_north,
        "receive_from_south_masks": receive_from_south,
        "membership_owner_bitsets": _pack_owner_bitsets(
            membership, width=width, height=height
        ),
        "required_owner_bitsets": _pack_owner_bitsets(
            required, width=width, height=height
        ),
        "terminal_pairs": np.asarray(terminal_pairs, dtype=MASK_DTYPE),
        "horizontal_edge_events": np.asarray(
            horizontal_events, dtype=MASK_DTYPE
        ),
        "vertical_owner_edge_events": np.asarray(
            vertical_events, dtype=MASK_DTYPE
        ),
    }


def legacy_fingerprint_from_arrays(arrays: dict[str, np.ndarray]) -> str:
    """Reproduce the frozen M4 name/dtype/shape/raw-byte digest."""

    digest = hashlib.sha256()
    for name, array in sorted(arrays.items()):
        contiguous = np.ascontiguousarray(array)
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(contiguous.dtype).encode("ascii"))
        digest.update(b"\0")
        digest.update(
            ",".join(str(value) for value in contiguous.shape).encode("ascii")
        )
        digest.update(b"\0")
        digest.update(contiguous.view(np.uint8))
    return digest.hexdigest()
