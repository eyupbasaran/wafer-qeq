#!/usr/bin/env python3
"""Development probe for an overlap-broken mirrored-source sham family.

This source-only probe constructs secondary, unmatched structural
overlap-annihilation children of the registered Experiment 017 rectilinear
parents. It exercises the current production Python candidate generator and
optimizer. It does not compile CSL, run Fabric Simulator, ingest chemistry, or
establish evidence.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
import copy
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BASE_PROBE_PATH = (
    ROOT / "tools" / "run_experiment017_rectilinear_production_probe.py"
)
STATE_ORDER = ("II", "AI", "IA", "AA")
PAYLOAD_WORDS = (1, 2)
CAPACITY_FACTORS = (2, 1)

Coordinate = tuple[int, int]


def _load_base_probe() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "experiment017_rectilinear_production_probe_for_mirrored_sham_v1",
        BASE_PROBE_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load base probe from {BASE_PROBE_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = _load_base_probe()


def canonical_json_bytes(value: Any) -> bytes:
    encoded = json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
    if json.loads(encoded.decode("ascii")) != value:
        raise ValueError("canonical JSON round trip changed the value")
    return encoded


def _dimension_order_vertices(
    source: Coordinate,
    terminal: Coordinate,
    *,
    first_axis: str,
) -> list[list[int]]:
    if first_axis not in {"x", "y"}:
        raise ValueError("first_axis must be x or y")
    x, y = source
    tx, ty = terminal
    vertices = [[x, y]]

    def finish_x() -> None:
        nonlocal x
        while x != tx:
            x += 1 if tx > x else -1
            vertices.append([x, y])

    def finish_y() -> None:
        nonlocal y
        while y != ty:
            y += 1 if ty > y else -1
            vertices.append([x, y])

    if first_axis == "x":
        finish_x()
        finish_y()
    else:
        finish_y()
        finish_x()
    return vertices


def _directed_edges(
    vertices: Sequence[Sequence[int]],
) -> list[list[list[int]]]:
    return [
        [[first[0], first[1]], [second[0], second[1]]]
        for first, second in zip(vertices, vertices[1:])
    ]


def _path_record(
    family_id: str,
    vertices: list[list[int]],
) -> dict[str, Any]:
    return {
        "family_id": family_id,
        "hop_count": len(vertices) - 1,
        "vertices": vertices,
        "directed_edges": _directed_edges(vertices),
    }


def _objective(
    *,
    a: int,
    b: int,
    c: int,
    payload_words: int,
    capacity_id: str,
    state: str,
) -> list[int]:
    total_edges = 2 * a + b + 2 * c
    epochs = a + b + c
    if capacity_id == "2p":
        launched_batches = (
            a + b + 2 * c if state == "II" else total_edges
        )
        maximum_link_batches = 1
    elif capacity_id == "p":
        launched_batches = total_edges
        maximum_link_batches = 2 if state == "II" else 1
    else:
        raise ValueError(capacity_id)
    return [
        epochs,
        launched_batches,
        maximum_link_batches,
        payload_words * total_edges,
        payload_words * (total_edges - 2),
    ]


def _expected_cells(a: int, b: int, c: int) -> list[dict[str, Any]]:
    cells = []
    for payload_words in PAYLOAD_WORDS:
        for capacity_id in ("p", "2p"):
            capacity_words = (
                payload_words if capacity_id == "p" else 2 * payload_words
            )
            for state in STATE_ORDER:
                cells.append(
                    {
                        "cell_id": (
                            f"p{payload_words}-{capacity_id.lower()}-"
                            f"{state.lower()}"
                        ),
                        "payload_words": payload_words,
                        "capacity_id": capacity_id,
                        "max_batch_words": capacity_words,
                        "state": state,
                        "objective": _objective(
                            a=a,
                            b=b,
                            c=c,
                            payload_words=payload_words,
                            capacity_id=capacity_id,
                            state=state,
                        ),
                    }
                )
    return cells


def _edge_set(path: Mapping[str, Any]) -> set[tuple[Coordinate, Coordinate]]:
    return {
        (
            (edge[0][0], edge[0][1]),
            (edge[1][0], edge[1][1]),
        )
        for edge in path["directed_edges"]
    }


def build_mirrored_sham_member(
    main_member: Mapping[str, Any],
) -> dict[str, Any]:
    """Construct one outcome-free matched sham child."""

    member = copy.deepcopy(dict(main_member))
    a, b, c = BASE._member_parameters(main_member)
    terminal = (0, c)
    sources = ((a, 2 * c), (a + b, 0))

    member["member_id"] = f"{main_member['member_id']}-mirrored-sham"
    member["matched_main_member_id"] = main_member["member_id"]
    member["control_id"] = "mirrored-source-overlap-broken-sham-v1"
    member["terminals"] = {
        "consumer": [terminal[0], terminal[1]],
        "role0_source": [sources[0][0], sources[0][1]],
        "role1_source": [sources[1][0], sources[1][1]],
        "sources_are_distinct": True,
        "consumer_is_common": True,
    }
    member["paths"] = {}
    for role, source in enumerate(sources):
        incumbent = _dimension_order_vertices(
            source,
            terminal,
            first_axis="y",
        )
        alternative = _dimension_order_vertices(
            source,
            terminal,
            first_axis="x",
        )
        member["paths"][f"role{role}"] = {
            "I": _path_record("pruned-yx", incumbent),
            "A": _path_record("pruned-xy", alternative),
        }
    member["directed_cross_role_overlap"] = {
        "state_order": list(STATE_ORDER),
        "counts": [a, 0, 0, 0],
        "formula": ["a", "0", "0", "0"],
    }
    member["derived"] = {
        **member["derived"],
        "unilateral_batch_penalty_at_2p": a,
        "coordinated_batch_gain_at_2p": -a,
        "main_minus_sham_aa_overlap": a + c,
    }
    member["abstract_formula_contract"] = {
        "objective_order": list(BASE.CONTRACT.OBJECTIVE_ORDER),
        "payload_word_hops": "p*D",
        "transit_resident_words": "p*(D-2)",
        "occupied_epochs": "R",
        "capacity_p": {
            "launched_batches": {
                "II": "D",
                "AI": "D",
                "IA": "D",
                "AA": "D",
            },
            "maximum_directed_link_batches": {
                "II": 2,
                "AI": 1,
                "IA": 1,
                "AA": 1,
            },
            "restricted_endpoint_class": ["AI", "IA", "AA"],
        },
        "capacity_2p": {
            "launched_batches": {
                "II": "a+b+2*c",
                "AI": "D",
                "IA": "D",
                "AA": "D",
            },
            "maximum_directed_link_batches": {
                "II": 1,
                "AI": 1,
                "IA": 1,
                "AA": 1,
            },
            "strict_order": [["II"], ["AI", "IA", "AA"]],
        },
    }
    member["expected_abstract_cells"] = _expected_cells(a, b, c)
    member["expected_abstract_cell_count"] = len(
        member["expected_abstract_cells"]
    )
    member["square_subfamily"] = {
        "is_member": False,
        "m": None,
        "relation": "matched-control-child-not-a-main-family-parent",
    }
    member["parent_transform_policy"] = {
        **member["parent_transform_policy"],
        "matched_sham_counts_as_new_parent": False,
        "matched_sham_is_clustered_child": True,
    }
    validate_mirrored_sham_member(main_member, member)
    return member


def validate_mirrored_sham_member(
    main_member: Mapping[str, Any],
    sham_member: Mapping[str, Any],
) -> None:
    a, b, c = BASE._member_parameters(main_member)
    if BASE._member_parameters(sham_member) != (a, b, c):
        raise ValueError("sham parameters differ from main")
    if sham_member["canonical_template_mesh"] != main_member[
        "canonical_template_mesh"
    ]:
        raise ValueError("sham mesh differs from main")
    expected_hops = (a + c, a + b + c)
    for role, hop_count in enumerate(expected_hops):
        for symbol in ("I", "A"):
            path = sham_member["paths"][f"role{role}"][symbol]
            if path["hop_count"] != hop_count:
                raise ValueError("sham role hop count mismatch")
    paths = sham_member["paths"]
    overlaps = []
    for state in STATE_ORDER:
        first = _edge_set(paths["role0"][state[0]])
        second = _edge_set(paths["role1"][state[1]])
        overlaps.append(len(first & second))
    if overlaps != [a, 0, 0, 0]:
        raise ValueError(f"unexpected sham overlap: {overlaps!r}")
    if main_member["directed_cross_role_overlap"]["counts"] != [
        a,
        0,
        0,
        a + c,
    ]:
        raise ValueError("main member has unexpected overlap")
    if sham_member["expected_abstract_cells"] != _expected_cells(a, b, c):
        raise ValueError("sham abstract cells mismatch")


def _selected_main_members(
    triples: tuple[tuple[int, int, int], ...],
    *,
    core: bool,
    all_registered: bool,
) -> list[Mapping[str, Any]]:
    members, core_members = BASE._registry_members()
    if triples:
        wanted = set(triples)
        selected = [
            member
            for member in members
            if BASE._member_parameters(member) in wanted
        ]
        if len(selected) != len(wanted):
            raise ValueError("one or more triples are not registered")
        return selected
    if all_registered:
        return members
    return core_members if core else [core_members[0]]


def run_probe(
    *,
    triples: tuple[tuple[int, int, int], ...] = (),
    core: bool = False,
    all_registered: bool = False,
) -> dict[str, Any]:
    mains = _selected_main_members(
        triples,
        core=core,
        all_registered=all_registered,
    )
    shams = [build_mirrored_sham_member(main) for main in mains]
    runner = BASE.ProbeRunner(certify=False)
    candidate_records = [runner.candidate_record(sham) for sham in shams]
    optimizer_records = [
        runner.optimizer_cell(
            sham,
            payload_words=payload_words,
            capacity_factor=capacity_factor,
        )
        for sham in shams
        for payload_words in PAYLOAD_WORDS
        for capacity_factor in CAPACITY_FACTORS
    ]

    capacity_2p = [
        record
        for record in optimizer_records
        if record["capacity_id"] == "2p"
    ]
    capacity_p = [
        record
        for record in optimizer_records
        if record["capacity_id"] == "p"
    ]
    cap2_failures = [
        {
            "member_id": record["member_id"],
            "payload_words": record["payload_words"],
            "a1": record["a1"]["scientific_tuple"],
            "a2": record["a2"]["scientific_tuple"],
            "ii": record["registered_scientific_tuples"]["II"],
        }
        for record in capacity_2p
        if not (
            record["a1"]["scientific_tuple"]
            == record["registered_scientific_tuples"]["II"]
            == record["a2"]["scientific_tuple"]
        )
    ]
    capacity_p_failures = [
        {
            "member_id": record["member_id"],
            "payload_words": record["payload_words"],
            "a1": record["a1"]["scientific_tuple"],
            "a2": record["a2"]["scientific_tuple"],
        }
        for record in capacity_p
        if record["a1"]["scientific_tuple"]
        != record["a2"]["scientific_tuple"]
    ]
    return {
        "schema": "waferqeq.experiment017.mirrored-sham-development-probe",
        "schema_version": 1,
        "status": "development-only-unfrozen",
        "control_design": {
            "role": "secondary-unmatched-structural-overlap-annihilation",
            "eligible_as_primary_matched_sham": False,
            "overlap_signature": ["a", 0, 0, 0],
        },
        "parent_count": len(shams),
        "optimizer_cell_count": len(optimizer_records),
        "candidate_pruned_xy_exact_count": sum(
            all(
                record[
                    "pruned_xy_matches_registered_alternative_by_role"
                ]
            )
            for record in candidate_records
        ),
        "candidate_endpoint_family_distributions": {
            f"role{role}": [
                {
                    "families": list(families),
                    "parent_count": parent_count,
                }
                for families, parent_count in sorted(
                    Counter(
                        tuple(record["candidate_families_by_role"][role])
                        for record in candidate_records
                    ).items()
                )
            ]
            for role in range(2)
        },
        "capacity_2p_a1_a2_both_equal_registered_ii": {
            "observation_count": len(capacity_2p),
            "failures": cap2_failures,
            "passed": not cap2_failures,
        },
        "capacity_p_a1_a2_scientific_equal": {
            "observation_count": len(capacity_p),
            "failures": capacity_p_failures,
            "passed": not capacity_p_failures,
        },
        "endpoint_distributions": {
            f"p{payload_words}-{capacity_id}-{arm}": dict(
                sorted(
                    Counter(
                        record[arm]["endpoint_id"]
                        for record in optimizer_records
                        if (
                            record["payload_words"] == payload_words
                            and record["capacity_id"] == capacity_id
                        )
                    ).items()
                )
            )
            for payload_words in PAYLOAD_WORDS
            for capacity_id in ("2p", "p")
            for arm in ("a1", "a2")
        },
        "claim_boundary": {
            "matched_control_frozen": False,
            "evidence_eligible": False,
            "runtime_equivalence_verified": False,
            "device_ir_lowering_verified": False,
            "fabric_simulator_used": False,
            "chemistry_input_used": False,
            "physical_wse3_used": False,
        },
    }


def _parse_triple(value: str) -> tuple[int, int, int]:
    try:
        triple = tuple(int(field) for field in value.split(","))
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected A,B,C") from error
    if len(triple) != 3 or any(field <= 0 for field in triple):
        raise argparse.ArgumentTypeError(
            "expected three positive comma-separated integers"
        )
    return triple


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--core", action="store_true")
    selection.add_argument("--all-registered", action="store_true")
    selection.add_argument("--case", action="append", type=_parse_triple)
    parser.add_argument(
        "--output",
        type=Path,
        help="write canonical JSON plus newline to this path instead of stdout",
    )
    args = parser.parse_args(argv)
    try:
        result = run_probe(
            triples=tuple(args.case or ()),
            core=args.core,
            all_registered=args.all_registered,
        )
    except (RuntimeError, ValueError) as error:
        print(f"mirrored sham probe failed: {error}", file=sys.stderr)
        return 1
    encoded = canonical_json_bytes(result) + b"\n"
    if args.output is None:
        sys.stdout.buffer.write(encoded)
    else:
        args.output.write_bytes(encoded)
    return (
        0
        if (
            result[
                "capacity_2p_a1_a2_both_equal_registered_ii"
            ]["passed"]
            and result["capacity_p_a1_a2_scientific_equal"]["passed"]
        )
        else 2
    )


if __name__ == "__main__":
    raise SystemExit(main())
