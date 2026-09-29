#!/usr/bin/env python3
"""Exact source/topology traffic model for the Experiment 006 exchange arms."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json

from preprocess import HEIGHT, N_ATOMS, WIDTH, prepare_frame


@dataclass(frozen=True, slots=True)
class AllreduceRoute:
    row_reduce_links_per_lane: int
    column_reduce_links_per_lane: int
    broadcast_links_per_lane: int

    @property
    def total_links_per_lane(self) -> int:
        return (
            self.row_reduce_links_per_lane
            + self.column_reduce_links_per_lane
            + self.broadcast_links_per_lane
        )


def vendored_allreduce_route(width: int, height: int) -> AllreduceRoute:
    """Count payload-link traversals in the unmodified SDK 2.10 module."""

    if width <= 0 or height <= 0:
        raise ValueError("rectangle dimensions must be positive")
    row = height * sum(range(1, width))
    column = width * sum(range(1, height))
    broadcast = (height - 1) + height * (width - 1)
    return AllreduceRoute(row, column, broadcast)


def tree_reduce_broadcast_lower_bound(width: int, height: int) -> int:
    return 2 * (width * height - 1)


def exact_allgather_word_hops(
    width: int, height: int, *, words_per_owner: int
) -> int:
    """Full replication lower bound, attained by a spanning-tree broadcast."""

    if words_per_owner <= 0:
        raise ValueError("words_per_owner must be positive")
    owners = width * height
    return words_per_owner * owners * (owners - 1)


def fixed_union_distance() -> tuple[int, int, int]:
    prepared = prepare_frame()
    columns = prepared.columns.reshape(N_ATOMS, -1)
    lengths = prepared.row_length.reshape(N_ATOMS)
    edges = {
        (min(rank, int(columns[rank, slot])), max(rank, int(columns[rank, slot])))
        for rank in range(N_ATOMS)
        for slot in range(int(lengths[rank]))
        if rank != int(columns[rank, slot])
    }
    distances = [
        abs(left // WIDTH - right // WIDTH)
        + abs(left % WIDTH - right % WIDTH)
        for left, right in edges
    ]
    return len(edges), sum(distances), max(distances)


def build_record() -> dict[str, object]:
    route = vendored_allreduce_route(WIDTH, HEIGHT)
    links = route.total_links_per_lane
    vector_lanes = 2 * N_ATOMS
    scalar_lanes_per_continuing_update = 14
    allgather = exact_allgather_word_hops(
        WIDTH, HEIGHT, words_per_owner=2
    )
    current_update = (
        vector_lanes + scalar_lanes_per_continuing_update
    ) * links
    allgather_update = (
        allgather + scalar_lanes_per_continuing_update * links
    )
    current_refresh_update = 438 * links
    allgather_refresh_update = allgather_update + allgather + 4 * links
    edge_count, distance_sum, maximum_distance = fixed_union_distance()
    full_vector_collectives = 52
    full_scalar_lanes = 643
    current_full = 11563 * links
    allgather_full = (
        full_vector_collectives * allgather + full_scalar_lanes * links
    )
    return {
        "experiment": "006_cho105_sparse_wse_m3_exchange_model",
        "rectangle": [WIDTH, HEIGHT],
        "n_atoms": N_ATOMS,
        "vendored_allreduce_route": {
            **asdict(route),
            "total_links_per_lane": links,
            "source": "unmodified SDK 2.10 allreduce row/column/broadcast routes",
        },
        "ideal_tree_reduce_broadcast_links_per_lane": (
            tree_reduce_broadcast_lower_bound(WIDTH, HEIGHT)
        ),
        "two_rhs_vector": {
            "lanes": vector_lanes,
            "current_allreduce_word_hops": vector_lanes * links,
            "exact_allgather_word_hops": allgather,
            "traffic_ratio": (vector_lanes * links) / allgather,
        },
        "continuing_ordinary_update": {
            "scalar_lanes": scalar_lanes_per_continuing_update,
            "current_word_hops": current_update,
            "allgather_word_hops": allgather_update,
            "modeled_reduction_fraction": 1.0 - allgather_update / current_update,
        },
        "continuing_refresh_update": {
            "current_word_hops": current_refresh_update,
            "allgather_word_hops": allgather_refresh_update,
            "modeled_reduction_fraction": (
                1.0 - allgather_refresh_update / current_refresh_update
            ),
        },
        "m1_full_solve_replay": {
            "vector_collectives": full_vector_collectives,
            "scalar_lanes": full_scalar_lanes,
            "current_word_hops": current_full,
            "allgather_word_hops": allgather_full,
            "modeled_reduction_fraction": 1.0 - allgather_full / current_full,
        },
        "naive_sparse_xy": {
            "undirected_edges": edge_count,
            "undirected_manhattan_distance_sum": distance_sum,
            "maximum_manhattan_distance": maximum_distance,
            "bidirectional_two_rhs_data_word_hops": 4 * distance_sum,
            "excludes_headers_control_and_completion": True,
        },
        "claim_boundary": (
            "source/topology-derived payload counts; excludes headers, control, "
            "backpressure, task overhead, and measured cycles"
        ),
    }


def main() -> None:
    print(json.dumps(build_record(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
