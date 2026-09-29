from __future__ import annotations

from pathlib import Path
import sys

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import m3_exchange_model as MODEL  # noqa: E402


def test_vendored_route_count_is_not_the_ideal_tree_bound() -> None:
    route = MODEL.vendored_allreduce_route(15, 7)
    assert route.row_reduce_links_per_lane == 735
    assert route.column_reduce_links_per_lane == 315
    assert route.broadcast_links_per_lane == 104
    assert route.total_links_per_lane == 1154
    assert MODEL.tree_reduce_broadcast_lower_bound(15, 7) == 208


def test_exact_two_word_allgather_bound() -> None:
    assert MODEL.exact_allgather_word_hops(15, 7, words_per_owner=2) == 21840
    with pytest.raises(ValueError):
        MODEL.exact_allgather_word_hops(15, 7, words_per_owner=0)


@pytest.mark.skipif(not DATASET.is_dir(), reason="local CHO105 dataset absent")
def test_fixed_union_distance_and_full_solve_model() -> None:
    record = MODEL.build_record()
    assert record["naive_sparse_xy"] == {
        "undirected_edges": 2074,
        "undirected_manhattan_distance_sum": 14037,
        "maximum_manhattan_distance": 19,
        "bidirectional_two_rhs_data_word_hops": 56148,
        "excludes_headers_control_and_completion": True,
    }
    vector = record["two_rhs_vector"]
    assert vector["current_allreduce_word_hops"] == 242340
    assert vector["exact_allgather_word_hops"] == 21840
    full = record["m1_full_solve_replay"]
    assert full["current_word_hops"] == 13343702
    assert full["allgather_word_hops"] == 1877702
