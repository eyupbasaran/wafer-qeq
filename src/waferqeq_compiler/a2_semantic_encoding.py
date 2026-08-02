"""Dependency-neutral exact semantic encoding for the A2 objective."""

from __future__ import annotations

from collections.abc import Iterable
import json
from typing import Any


SEMANTIC_STATE_SCHEMA = "waferqeq.a2-semantic-schedule-state"
SEMANTIC_STATE_VERSION = 1


def canonical_json_bytes(record: dict[str, Any]) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def semantic_tree_record(
    *,
    value_id: int,
    root_pe: int,
    terminal_pes: Iterable[int],
    edges: Iterable[tuple[int, int]],
) -> dict[str, object]:
    return {
        "value_id": value_id,
        "root_pe": root_pe,
        "terminal_pes": list(terminal_pes),
        "edges": [list(edge) for edge in edges],
    }


def semantic_batch_record(
    *,
    epoch: int,
    slot: int,
    sender_pe: int,
    receiver_pe: int,
    value_ids: Iterable[int],
    send_resource: str,
    receive_resource: str,
) -> dict[str, object]:
    return {
        "epoch": epoch,
        "slot": slot,
        "sender_pe": sender_pe,
        "receiver_pe": receiver_pe,
        "value_ids": list(value_ids),
        "send_resource": send_resource,
        "receive_resource": receive_resource,
    }


def semantic_state_record_from_parts(
    *,
    trees: Iterable[dict[str, object]],
    batches: Iterable[dict[str, object]],
) -> dict[str, Any]:
    return {
        "schema": SEMANTIC_STATE_SCHEMA,
        "version": SEMANTIC_STATE_VERSION,
        "trees": list(trees),
        "batches": list(batches),
    }


def encode_semantic_state_parts_bytes(
    *,
    trees: Iterable[dict[str, object]],
    batches: Iterable[dict[str, object]],
) -> bytes:
    return canonical_json_bytes(
        semantic_state_record_from_parts(
            trees=trees,
            batches=batches,
        )
    )
