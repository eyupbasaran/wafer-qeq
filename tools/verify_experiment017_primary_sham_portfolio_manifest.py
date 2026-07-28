#!/usr/bin/env python3
"""Independently verify the Experiment 017 primary-sham manifest.

The verifier does not import the manifest builder, production probe, geometry
search, explicit-portfolio model, joint optimizer, or objective evaluator. It
reconstructs registered identities, theorem-relevant geometry, IR records,
candidate families, portfolio/neighborhood bytes, and all manifest fields.
It shares only the fixed-tree exhaustive scheduler needed to reproduce the
280 digest-only initial schedules; that scheduler has no objective-module
dependency.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import heapq
import importlib.util
from itertools import combinations
import json
import os
from pathlib import Path
import stat
import sys
from types import ModuleType
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
BUILDER_PATH = (
    ROOT / "tools" / "build_experiment017_primary_sham_portfolio_manifest.py"
)
BASE_PROBE_PATH = (
    ROOT / "tools" / "run_experiment017_rectilinear_production_probe.py"
)
CONTRACT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "rectilinear_strict_pair_family_contract_v1.py"
)
GEOMETRY_RECEIPT_PATH = (
    ROOT
    / "evidence"
    / "experiment017-rectilinear-development-20260727"
    / "rectilinear-primary-sham-geometry-search-receipt.json"
)
SEARCH_TOOL_PATH = ROOT / "tools" / "search_experiment017_rectilinear_sham.py"
THEOREM_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "EXPERIMENT017_RECTILINEAR_PRIMARY_SHAM_THEOREM_V1_2026-07-27.md"
)
VERIFIER_PATH = Path(__file__).resolve()

SCHEMA = "waferqeq.experiment017-primary-sham-portfolio-manifest"
VERSION = 1
MANIFEST_ID = "experiment017-primary-sham-portfolio-manifest-v1"
VERIFICATION_SCHEMA = (
    "waferqeq.experiment017-primary-sham-portfolio-manifest-verification"
)
VERIFIER_ID = "experiment017-primary-sham-portfolio-independent-v1"
GEOMETRY_RECEIPT_FILE_SHA256 = (
    "13a2c1a9b53ea387f9e33d8573a92809a428405365280c909515a72dd26d84f8"
)
GEOMETRY_RECEIPT_INNER_SHA256 = (
    "4aa7159190674713a36f0ba1783a384d437d3de403e32a5fa24303ab6c587032"
)
EXPECTED_REGISTRY_SHA256 = (
    "5744c35ffc0f34bae6a342ab94aa388cdd64f8b4405950f8db8e46acf282ec79"
)
PROTOCOL_SHA256 = hashlib.sha256(
    b"experiment017-rectilinear-production-source-probe-v1"
).hexdigest()
PAYLOAD_WORDS = (1, 2)
CAPACITY_FACTORS = (1, 2)
TREE_CANDIDATE_FAMILIES = (
    "pruned-xy",
    "pruned-yx",
    "shortest-path-union",
    "congestion-priced-terminal-attachment",
)
EXPLICIT_PREFIX = "explicit-preregistered::"
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_JSON_INTEGER_DIGITS = 32
MAX_JSON_DEPTH = 64
MAX_JSON_NODES = 500_000


class PrimaryShamManifestVerificationError(ValueError):
    """Raised when the manifest differs from independent reconstruction."""


def _canonical_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise PrimaryShamManifestVerificationError(
            "value is not canonical ASCII JSON compatible"
        ) from error


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_record(value: object) -> str:
    return _sha256_bytes(_canonical_bytes(value))


def _strict_object(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PrimaryShamManifestVerificationError(
                f"duplicate JSON object key: {key!r}"
            )
        result[key] = value
    return result


def _bounded_integer(token: str) -> int:
    if len(token.lstrip("-")) > MAX_JSON_INTEGER_DIGITS:
        raise PrimaryShamManifestVerificationError("JSON integer is too large")
    return int(token)


def _reject_float(token: str) -> None:
    raise PrimaryShamManifestVerificationError(
        f"JSON floating-point value is forbidden: {token}"
    )


def _reject_constant(token: str) -> None:
    raise PrimaryShamManifestVerificationError(
        f"non-finite JSON constant is forbidden: {token}"
    )


def _assert_json_budget(value: object) -> None:
    stack = [(value, 0)]
    visited = 0
    while stack:
        current, depth = stack.pop()
        visited += 1
        if visited > MAX_JSON_NODES:
            raise PrimaryShamManifestVerificationError(
                "manifest exceeds the JSON node budget"
            )
        if depth > MAX_JSON_DEPTH:
            raise PrimaryShamManifestVerificationError(
                "manifest exceeds the JSON depth budget"
            )
        if type(current) is dict:
            stack.extend((item, depth + 1) for item in current.values())
        elif type(current) is list:
            stack.extend((item, depth + 1) for item in current)


def _parse_canonical_envelope(raw: bytes) -> dict[str, Any]:
    if type(raw) is not bytes:
        raise TypeError("manifest input must be exact bytes")
    if not raw or len(raw) > MAX_MANIFEST_BYTES:
        raise PrimaryShamManifestVerificationError(
            "manifest input byte length is invalid"
        )
    if not raw.endswith(b"\n"):
        raise PrimaryShamManifestVerificationError(
            "manifest must end in exactly one canonical LF"
        )
    body = raw[:-1]
    if not body or body.endswith(b"\n"):
        raise PrimaryShamManifestVerificationError(
            "manifest must end in exactly one canonical LF"
        )
    try:
        text = body.decode("ascii")
    except UnicodeDecodeError as error:
        raise PrimaryShamManifestVerificationError(
            "manifest is not strict ASCII"
        ) from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except PrimaryShamManifestVerificationError:
        raise
    except json.JSONDecodeError as error:
        raise PrimaryShamManifestVerificationError(
            f"manifest is invalid JSON: {error}"
        ) from error
    if type(value) is not dict:
        raise PrimaryShamManifestVerificationError(
            "manifest envelope must be a JSON object"
        )
    _assert_json_budget(value)
    if _canonical_bytes(value) + b"\n" != raw:
        raise PrimaryShamManifestVerificationError(
            "manifest is not exact canonical ASCII JSON plus LF"
        )
    return value


def _read_bounded_regular(path: Path) -> bytes:
    if type(path) is not type(Path(".")):
        raise TypeError("manifest path must be exactly pathlib.Path")
    path_stat = path.lstat()
    if stat.S_ISLNK(path_stat.st_mode):
        raise PrimaryShamManifestVerificationError(
            f"refusing symlink input: {path}"
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened_stat = os.fstat(descriptor)
        if not stat.S_ISREG(opened_stat.st_mode):
            raise PrimaryShamManifestVerificationError(
                f"manifest input is not a regular file: {path}"
            )
        identity = (opened_stat.st_dev, opened_stat.st_ino)
        if (path_stat.st_dev, path_stat.st_ino) != identity:
            raise PrimaryShamManifestVerificationError(
                "manifest path changed while opening"
            )
        reopened = path.lstat()
        if (
            stat.S_ISLNK(reopened.st_mode)
            or (reopened.st_dev, reopened.st_ino) != identity
        ):
            raise PrimaryShamManifestVerificationError(
                "manifest path changed while opening"
            )
        if opened_stat.st_size > MAX_MANIFEST_BYTES:
            raise PrimaryShamManifestVerificationError(
                "manifest exceeds the byte limit before read"
            )
        with os.fdopen(descriptor, "rb", closefd=True) as stream:
            descriptor = -1
            raw = stream.read(MAX_MANIFEST_BYTES + 1)
            after = os.fstat(stream.fileno())
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    final = path.lstat()
    if (
        len(raw) > MAX_MANIFEST_BYTES
        or stat.S_ISLNK(final.st_mode)
        or (final.st_dev, final.st_ino) != identity
        or after.st_size != opened_stat.st_size
        or after.st_mtime_ns != opened_stat.st_mtime_ns
        or len(raw) != after.st_size
    ):
        raise PrimaryShamManifestVerificationError(
            "manifest changed or exceeded bounds while reading"
        )
    return raw


def _semantic_source_paths() -> tuple[Path, ...]:
    package_sources = tuple((SRC / "waferqeq_compiler").glob("*.py"))
    unresolved = {
        BUILDER_PATH.absolute(),
        BASE_PROBE_PATH.absolute(),
        CONTRACT_PATH.absolute(),
        GEOMETRY_RECEIPT_PATH.absolute(),
        SEARCH_TOOL_PATH.absolute(),
        THEOREM_PATH.absolute(),
        *(path.absolute() for path in package_sources),
    }
    if any(path.is_symlink() or not path.is_file() for path in unresolved):
        raise PrimaryShamManifestVerificationError(
            "producer semantic source closure is incomplete or has a symlink"
        )
    resolved = {path.resolve(strict=True) for path in unresolved}
    return tuple(
        sorted(resolved, key=lambda path: path.relative_to(ROOT).as_posix())
    )


def _snapshot_sources() -> dict[Path, bytes]:
    return {path: path.read_bytes() for path in _semantic_source_paths()}


def _snapshot_bytes(
    snapshot: Mapping[Path, bytes],
    path: Path,
) -> bytes:
    try:
        return snapshot[path.resolve()]
    except KeyError as error:
        raise PrimaryShamManifestVerificationError(
            f"source absent from producer closure: {path}"
        ) from error


def _source_closure_record(
    snapshot: Mapping[Path, bytes],
) -> dict[str, object]:
    files = [
        {
            "path": path.relative_to(ROOT).as_posix(),
            "byte_count": len(snapshot[path]),
            "sha256": _sha256_bytes(snapshot[path]),
        }
        for path in sorted(
            snapshot,
            key=lambda item: item.relative_to(ROOT).as_posix(),
        )
    ]
    return {
        "files": files,
        "file_count": len(files),
        "closure_sha256": _sha256_record(files),
        "closure_sha256_scope": (
            "sha256-of-canonical-ordered-semantic-source-file-records-v1"
        ),
    }


def _assert_snapshot_unchanged(
    snapshot: Mapping[Path, bytes],
    verifier_bytes: bytes,
) -> None:
    if tuple(snapshot) != _semantic_source_paths():
        raise PrimaryShamManifestVerificationError(
            "producer semantic source membership changed during verification"
        )
    changed = [
        path.relative_to(ROOT).as_posix()
        for path, original in snapshot.items()
        if not path.is_file() or path.read_bytes() != original
    ]
    if changed:
        raise PrimaryShamManifestVerificationError(
            "producer semantic source changed during verification: "
            + ", ".join(sorted(changed))
        )
    if not VERIFIER_PATH.is_file() or VERIFIER_PATH.read_bytes() != verifier_bytes:
        raise PrimaryShamManifestVerificationError(
            "verifier source changed during verification"
        )


def _load_module_from_bytes(
    name: str,
    path: Path,
    source_bytes: bytes,
) -> ModuleType:
    spec = importlib.util.spec_from_loader(name, loader=None, origin=str(path))
    if spec is None:
        raise PrimaryShamManifestVerificationError(
            f"cannot define snapshotted module: {path}"
        )
    module = importlib.util.module_from_spec(spec)
    module.__file__ = str(path)
    sys.modules[name] = module
    code = compile(source_bytes, str(path), "exec", dont_inherit=True)
    exec(code, module.__dict__)
    return module


@dataclass(frozen=True, slots=True)
class _Runtime:
    AbstractProfile: type
    MeshSpec: type
    MulticastTree: type
    ValueDemand: type
    WorkloadIR: type
    solve_fixed_tree_lexicographic_exhaustive: Any


def _load_fixed_solver_runtime() -> _Runtime:
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    tracked = {
        "waferqeq_compiler.a2_explicit_portfolio",
        "waferqeq_compiler.a2_joint_optimizer",
        "waferqeq_compiler.a2_objective",
    }
    before = set(sys.modules)
    from waferqeq_compiler.ir import (  # noqa: PLC0415
        AbstractProfile,
        MeshSpec,
        MulticastTree,
        ValueDemand,
        WorkloadIR,
    )
    from waferqeq_compiler.lexicographic_fixed_tree import (  # noqa: PLC0415
        solve_fixed_tree_lexicographic_exhaustive,
    )

    newly_loaded_forbidden = tracked & (set(sys.modules) - before)
    if newly_loaded_forbidden:
        raise PrimaryShamManifestVerificationError(
            "fixed solver loaded a prohibited verifier dependency: "
            + ", ".join(sorted(newly_loaded_forbidden))
        )
    return _Runtime(
        AbstractProfile=AbstractProfile,
        MeshSpec=MeshSpec,
        MulticastTree=MulticastTree,
        ValueDemand=ValueDemand,
        WorkloadIR=WorkloadIR,
        solve_fixed_tree_lexicographic_exhaustive=(
            solve_fixed_tree_lexicographic_exhaustive
        ),
    )


def _eligible_triples() -> tuple[tuple[int, int, int], ...]:
    triples = [
        (a, b, c)
        for a in range(1, 17)
        for c in range(1, 17)
        for b in range(1, 17)
        if 2 * a + b + 2 * c <= 16
    ]
    return tuple(
        sorted(
            triples,
            key=lambda triple: (
                triple[0] + triple[2],
                triple[0],
                triple[2],
                triple[1],
            ),
        )
    )


def _member_id(a: int, b: int, c: int) -> str:
    return f"rectilinear-sp-v1-a{a:02d}-b{b:02d}-c{c:02d}"


def _is_core(a: int, b: int, c: int) -> bool:
    scale_sum = a + c
    if scale_sum not in {2, 4, 6}:
        return False
    maximum_b = 16 - 2 * scale_sum
    return b in {
        1,
        (maximum_b + 2) // 3,
        (2 * maximum_b + 2) // 3,
        maximum_b,
    }


@dataclass(frozen=True, slots=True)
class _Authorities:
    contract: ModuleType
    registry: Mapping[str, Any]
    members: tuple[Mapping[str, Any], ...]
    core_ids: tuple[str, ...]
    geometry_receipt: Mapping[str, Any]
    geometry_by_id: Mapping[str, Mapping[str, Any]]


def _load_authorities(
    snapshot: Mapping[Path, bytes],
) -> _Authorities:
    geometry_raw = _snapshot_bytes(snapshot, GEOMETRY_RECEIPT_PATH)
    if _sha256_bytes(geometry_raw) != GEOMETRY_RECEIPT_FILE_SHA256:
        raise PrimaryShamManifestVerificationError(
            "geometry receipt file digest changed"
        )
    try:
        outer = json.loads(
            geometry_raw.decode("utf-8"),
            object_pairs_hook=_strict_object,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PrimaryShamManifestVerificationError(
            "pinned geometry receipt is invalid"
        ) from error
    if type(outer) is not dict or set(outer) != {
        "receipt",
        "receipt_sha256",
        "receipt_sha256_scope",
    }:
        raise PrimaryShamManifestVerificationError(
            "geometry receipt envelope changed"
        )
    receipt = outer["receipt"]
    if (
        type(receipt) is not dict
        or outer["receipt_sha256"] != GEOMETRY_RECEIPT_INNER_SHA256
        or _sha256_record(receipt) != GEOMETRY_RECEIPT_INNER_SHA256
    ):
        raise PrimaryShamManifestVerificationError(
            "geometry receipt inner digest changed"
        )

    contract = _load_module_from_bytes(
        "experiment017_primary_sham_independent_contract",
        CONTRACT_PATH,
        _snapshot_bytes(snapshot, CONTRACT_PATH),
    )
    registry = contract.REGISTRY
    contract.verify_registry(registry)
    if (
        contract.REGISTRY_SHA256 != EXPECTED_REGISTRY_SHA256
        or _sha256_record(registry) != EXPECTED_REGISTRY_SHA256
    ):
        raise PrimaryShamManifestVerificationError(
            "rectilinear registry digest changed"
        )
    members = tuple(registry["members"])
    triples = _eligible_triples()
    expected_ids = tuple(_member_id(*triple) for triple in triples)
    observed_ids = tuple(member["member_id"] for member in members)
    observed_triples = tuple(
        (
            member["parameters"]["a"],
            member["parameters"]["b"],
            member["parameters"]["c"],
        )
        for member in members
    )
    if (
        len(members) != 112
        or observed_ids != expected_ids
        or observed_triples != triples
    ):
        raise PrimaryShamManifestVerificationError(
            "registered family identity/order changed"
        )
    core_ids = tuple(
        member_id
        for member_id, triple in zip(expected_ids, triples, strict=True)
        if _is_core(*triple)
    )
    if (
        len(core_ids) != 36
        or tuple(registry["confirmatory_core"]["member_ids"]) != core_ids
    ):
        raise PrimaryShamManifestVerificationError(
            "confirmatory core identity/order changed"
        )
    receipt_records = receipt["member_records"]
    if (
        type(receipt_records) is not list
        or tuple(record["member_id"] for record in receipt_records)
        != expected_ids
        or receipt["registered_source"]["registry_sha256"]
        != EXPECTED_REGISTRY_SHA256
    ):
        raise PrimaryShamManifestVerificationError(
            "geometry receipt is not the exact ordered registry"
        )
    summary = receipt["summary"]
    if (
        summary["all_112"]["parent_count"] != 112
        or summary["all_112"]["feasible_count"] != 70
        or summary["all_112"]["infeasible_count"] != 42
        or summary["core_36"]["feasible_count"] != 24
        or summary["fixed_endpoint_theorem"]
        != "target signature is feasible if and only if c>=2"
        or receipt["claim_boundary"]["outcome_free_geometry_selection"]
        is not True
        or receipt["claim_boundary"][
            "optimizer_outcomes_used_for_selection"
        ]
        is not False
    ):
        raise PrimaryShamManifestVerificationError(
            "geometry theorem summary or claim boundary changed"
        )
    geometry_by_id = {
        record["member_id"]: record for record in receipt_records
    }
    if len(geometry_by_id) != 112:
        raise PrimaryShamManifestVerificationError(
            "geometry member identities are not unique"
        )
    return _Authorities(
        contract=contract,
        registry=registry,
        members=members,
        core_ids=core_ids,
        geometry_receipt=receipt,
        geometry_by_id=geometry_by_id,
    )


def _coordinate_to_pe(width: int, coordinate: Sequence[int]) -> int:
    if len(coordinate) != 2:
        raise PrimaryShamManifestVerificationError(
            "coordinate must contain exactly x and y"
        )
    return coordinate[1] * width + coordinate[0]


def _tree_record(tree: Any) -> dict[str, object]:
    return {
        "value_id": tree.value_id,
        "root_pe": tree.root_pe,
        "terminal_pes": list(tree.terminal_pes),
        "edges": [list(edge) for edge in tree.edges],
    }


def _tree_sha256(tree: Any) -> str:
    return _sha256_record(_tree_record(tree))


def _workload_record(workload: Any) -> dict[str, Any]:
    return {
        "schema": workload.schema,
        "version": workload.version,
        "kind": "workload",
        "label": workload.label,
        "mesh": {
            "width": workload.mesh.width,
            "height": workload.mesh.height,
        },
        "demands": [
            {
                "value_id": demand.value_id,
                "source_pe": demand.source_pe,
                "terminal_pes": list(demand.terminal_pes),
                "payload_words": demand.payload_words,
            }
            for demand in workload.demands
        ],
        "provenance": {
            key: value for key, value in workload.provenance
        },
    }


def _workload_sha256(workload: Any) -> str:
    return _sha256_record(_workload_record(workload))


def _profile_record(profile: Any) -> dict[str, Any]:
    return {
        "schema": profile.schema,
        "version": profile.version,
        "kind": "abstract-profile",
        "profile_id": profile.profile_id,
        "slots_per_epoch": profile.slots_per_epoch,
        "max_batch_words": profile.max_batch_words,
        "max_outgoing_batches_per_pe_slot": (
            profile.max_outgoing_batches_per_pe_slot
        ),
        "max_incoming_batches_per_pe_slot": (
            profile.max_incoming_batches_per_pe_slot
        ),
        "max_resident_words_per_pe": profile.max_resident_words_per_pe,
        "resource_capacities": {
            name: capacity for name, capacity in profile.resource_capacities
        },
    }


def _profile_sha256(profile: Any) -> str:
    return _sha256_record(_profile_record(profile))


def _schedule_record(schedule: Any) -> dict[str, Any]:
    return {
        "schema": schedule.schema,
        "version": schedule.version,
        "kind": "schedule",
        "algorithm": schedule.algorithm,
        "abstract_profile_sha256": schedule.abstract_profile_sha256,
        "workload": _workload_record(schedule.workload),
        "workload_sha256": _workload_sha256(schedule.workload),
        "trees": [_tree_record(tree) for tree in schedule.trees],
        "batches": [
            {
                "epoch": batch.epoch,
                "slot": batch.slot,
                "sender_pe": batch.sender_pe,
                "receiver_pe": batch.receiver_pe,
                "value_ids": list(batch.value_ids),
                "send_resource": batch.send_resource,
                "receive_resource": batch.receive_resource,
            }
            for batch in schedule.batches
        ],
        "provenance": {
            key: value for key, value in schedule.provenance
        },
    }


def _schedule_sha256(schedule: Any) -> str:
    return _sha256_record(_schedule_record(schedule))


def _fixed_tree_sha256(workload: Any, trees: tuple[Any, ...]) -> str:
    return _sha256_record(
        {
            "schema": "waferqeq.fixed-multicast-trees",
            "version": 1,
            "workload_sha256": _workload_sha256(workload),
            "trees": [_tree_record(tree) for tree in trees],
        }
    )


def _development_scope_sha256(workload: Any, profile: Any) -> str:
    return _sha256_record(
        {
            "schema": "waferqeq.a2-development-optimizer-scope",
            "version": 2,
            "workload_sha256": _workload_sha256(workload),
            "abstract_profile_sha256": _profile_sha256(profile),
            "protocol_sha256": PROTOCOL_SHA256,
            "cohort": "development",
            "evidence_eligible": False,
        }
    )


def _build_workload(
    runtime: _Runtime,
    member: Mapping[str, Any],
    payload_words: int,
) -> Any:
    width = member["canonical_template_mesh"]["width"]
    height = member["canonical_template_mesh"]["height"]
    terminal = _coordinate_to_pe(width, member["terminals"]["consumer"])
    demands = []
    for role in range(2):
        root = _coordinate_to_pe(
            width,
            member["terminals"][f"role{role}_source"],
        )
        demands.append(
            runtime.ValueDemand(
                value_id=role,
                source_pe=root,
                terminal_pes=tuple(sorted((root, terminal))),
                payload_words=payload_words,
            )
        )
    parameters = member["parameters"]
    return runtime.WorkloadIR(
        mesh=runtime.MeshSpec(width=width, height=height),
        demands=tuple(demands),
        label=(
            "experiment017-rectilinear-source-probe-"
            f"a{parameters['a']}-b{parameters['b']}-"
            f"c{parameters['c']}-p{payload_words}"
        ),
        provenance=(("cohort", "development"),),
    )


def _build_profile(
    runtime: _Runtime,
    member: Mapping[str, Any],
    payload_words: int,
    capacity_factor: int,
) -> Any:
    parameters = member["parameters"]
    return runtime.AbstractProfile(
        profile_id=(
            "experiment017-rectilinear-source-probe-"
            f"a{parameters['a']}-b{parameters['b']}-"
            f"c{parameters['c']}-p{payload_words}-"
            f"capacity-{capacity_factor}p"
        ),
        slots_per_epoch=1,
        max_batch_words=capacity_factor * payload_words,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=4 * payload_words,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )


def _path_tree(
    runtime: _Runtime,
    member: Mapping[str, Any],
    *,
    role: int,
    state_symbol: str,
) -> Any:
    width = member["canonical_template_mesh"]["width"]
    path = member["paths"][f"role{role}"][state_symbol]
    root = _coordinate_to_pe(
        width,
        member["terminals"][f"role{role}_source"],
    )
    terminal = _coordinate_to_pe(width, member["terminals"]["consumer"])
    edges = tuple(
        sorted(
            (
                _coordinate_to_pe(width, edge[0]),
                _coordinate_to_pe(width, edge[1]),
            )
            for edge in path["directed_edges"]
        )
    )
    return runtime.MulticastTree(
        value_id=role,
        root_pe=root,
        terminal_pes=tuple(sorted((root, terminal))),
        edges=edges,
    )


def _state_trees(
    runtime: _Runtime,
    member: Mapping[str, Any],
    state: str,
) -> tuple[Any, ...]:
    if state not in {"II", "AI", "IA", "AA"}:
        raise PrimaryShamManifestVerificationError("unknown fixed-tree state")
    return tuple(
        _path_tree(
            runtime,
            member,
            role=role,
            state_symbol=state[role],
        )
        for role in range(2)
    )


def _geometry_tree(
    runtime: _Runtime,
    member: Mapping[str, Any],
    geometry: Mapping[str, Any],
    *,
    role: int,
    path_id: str,
) -> Any:
    width = member["canonical_template_mesh"]["width"]
    root = _coordinate_to_pe(
        width,
        member["terminals"][f"role{role}_source"],
    )
    terminal = _coordinate_to_pe(width, member["terminals"]["consumer"])
    edges = tuple(
        sorted(
            (
                _coordinate_to_pe(width, edge[0]),
                _coordinate_to_pe(width, edge[1]),
            )
            for edge in geometry["paths"][path_id]["directed_edges"]
        )
    )
    return runtime.MulticastTree(
        value_id=role,
        root_pe=root,
        terminal_pes=tuple(sorted((root, terminal))),
        edges=edges,
    )


@dataclass(frozen=True, slots=True)
class _PathShape:
    word: str
    vertices: tuple[tuple[int, int], ...]
    edges: frozenset[tuple[tuple[int, int], tuple[int, int]]]
    turn_count: int


def _path_from_word(
    source: tuple[int, int],
    word: str,
) -> _PathShape:
    x, y = source
    vertices = [(x, y)]
    for symbol in word:
        if symbol == "W":
            x -= 1
        elif symbol == "N":
            y -= 1
        else:
            raise PrimaryShamManifestVerificationError(
                "independent path word contains an invalid symbol"
            )
        vertices.append((x, y))
    if vertices[-1] != (0, 0):
        raise PrimaryShamManifestVerificationError(
            "independent path does not end at the consumer"
        )
    edges = frozenset(zip(vertices[:-1], vertices[1:], strict=True))
    return _PathShape(
        word=word,
        vertices=tuple(vertices),
        edges=edges,
        turn_count=sum(
            word[index] != word[index - 1]
            for index in range(1, len(word))
        ),
    )


def _path_record(path: _PathShape) -> dict[str, object]:
    return {
        "step_word": path.word,
        "hop_count": len(path.word),
        "turn_count": path.turn_count,
        "vertices": [list(vertex) for vertex in path.vertices],
        "directed_edges": [
            [list(source), list(target)]
            for source, target in sorted(path.edges)
        ],
    }


def _monotone_paths(source: tuple[int, int]) -> tuple[_PathShape, ...]:
    x_steps, y_steps = source
    length = x_steps + y_steps
    paths = []
    for north_tuple in combinations(range(length), y_steps):
        north = set(north_tuple)
        word = "".join(
            "N" if index in north else "W"
            for index in range(length)
        )
        paths.append(_path_from_word(source, word))
    return tuple(paths)


def _overlap(first: _PathShape, second: _PathShape) -> int:
    return len(first.edges & second.edges)


def _validate_geometry_record(
    member: Mapping[str, Any],
    geometry: Mapping[str, Any],
    *,
    core_ids: set[str],
) -> None:
    parameters = member["parameters"]
    a = parameters["a"]
    b = parameters["b"]
    c = parameters["c"]
    member_id = member["member_id"]
    if (
        geometry["member_id"] != member_id
        or geometry["parameters"] != parameters
        or geometry["confirmatory_core_member"] is not (
            member_id in core_ids
        )
    ):
        raise PrimaryShamManifestVerificationError(
            "geometry identity differs from the registered member"
        )
    i0 = _path_from_word((a, c), "N" * c + "W" * a)
    i1 = _path_from_word((a + b, c), "N" * c + "W" * (a + b))
    if c == 1:
        role0_pool = tuple(
            path
            for path in _monotone_paths((a, c))
            if _overlap(path, i1) == 0
        )
        role1_pool = tuple(
            path
            for path in _monotone_paths((a + b, c))
            if _overlap(i0, path) == 0
        )
        solutions = tuple(
            (role0, role1)
            for role0 in role0_pool
            for role1 in role1_pool
            if _overlap(role0, role1) == a
        )
        expected_impossibility = {
            "condition": "c=1",
            "forced_role0_alternative_step_word": "W" * a + "N",
            "forced_role1_alternative_step_word": "W" * (a + b) + "N",
            "forced_AA_overlap": a + 1,
            "target_AA_overlap": a,
            "reason": (
                "mixed-zero forbids bottom-row west edges; with c=1 "
                "both shortest alternatives are forced to use every "
                "west edge on y=1 and the final vertical edge"
            ),
        }
        sensitivity = geometry["same_mesh_relocated_endpoint_sensitivity"]
        expected_status = (
            "infeasible-even-with-any-same-mesh-shortest-endpoints"
            if parameters == {"a": 1, "b": 1, "c": 1}
            else "structurally-feasible-but-direction-mismatched"
        )
        if (
            solutions
            or len(role0_pool) != 1
            or len(role1_pool) != 1
            or geometry["fixed_endpoint_status"] != "infeasible"
            or geometry["fixed_endpoint_solution_count"] != 0
            or geometry["mixed_zero_role0_path_count"] != 1
            or geometry["mixed_zero_role1_path_count"] != 1
            or geometry["impossibility"] != expected_impossibility
            or sensitivity["status"] != expected_status
            or sensitivity["role1_direction_counts_match_main"] is not False
            or sensitivity["selected_as_genuine_matched_sham"] is not False
        ):
            raise PrimaryShamManifestVerificationError(
                "c=1 theorem witness or disposition changed"
            )
        return

    shared_west = 0 if a == 1 else max(1, a - c + 1)
    shared_vertical = a - shared_west
    if not (
        0 <= shared_west <= a - 1
        and 1 <= shared_vertical <= c - 1
    ):
        raise PrimaryShamManifestVerificationError(
            "closed-form sham split is invalid"
        )
    a0 = _path_from_word(
        (a, c),
        "W" * shared_west
        + "N" * (c - shared_vertical)
        + "W" * shared_vertical
        + "N" * shared_vertical,
    )
    a1 = _path_from_word((a + b, c), "W" * (a + b) + "N" * c)
    signature = [
        _overlap(i0, i1),
        _overlap(a0, i1),
        _overlap(i0, a1),
        _overlap(a0, a1),
    ]
    expected_paths = {
        "I0": _path_record(i0),
        "I1": _path_record(i1),
        "A0": _path_record(a0),
        "A1": _path_record(a1),
    }
    selection = geometry["selection"]
    if (
        geometry["fixed_endpoint_status"] != "feasible"
        or geometry["fixed_endpoint_solution_count"] <= 0
        or geometry["paths"] != expected_paths
        or signature != [a, 0, 0, a]
        or geometry["directed_overlap_signature"] != signature
        or selection["selection_uses_optimizer_outcomes"] is not False
        or selection["initial_shared_west_edges"] != shared_west
        or selection["final_shared_vertical_edges"] != shared_vertical
    ):
        raise PrimaryShamManifestVerificationError(
            "c>=2 closed-form sham geometry changed"
        )


def _neighbors(mesh: Any, pe: int) -> tuple[int, ...]:
    x, y = mesh.coordinates(pe)
    result = []
    for next_x, next_y in (
        (x - 1, y),
        (x + 1, y),
        (x, y - 1),
        (x, y + 1),
    ):
        if 0 <= next_x < mesh.width and 0 <= next_y < mesh.height:
            result.append(mesh.rank(next_x, next_y))
    return tuple(sorted(result))


def _dimension_order_path(
    mesh: Any,
    source: int,
    terminal: int,
    *,
    horizontal_first: bool,
) -> tuple[int, ...]:
    x, y = mesh.coordinates(source)
    terminal_x, terminal_y = mesh.coordinates(terminal)
    path = [source]

    def move_x() -> None:
        nonlocal x
        while x != terminal_x:
            x += 1 if terminal_x > x else -1
            path.append(mesh.rank(x, y))

    def move_y() -> None:
        nonlocal y
        while y != terminal_y:
            y += 1 if terminal_y > y else -1
            path.append(mesh.rank(x, y))

    if horizontal_first:
        move_x()
        move_y()
    else:
        move_y()
        move_x()
    return tuple(path)


def _path_union_tree(
    runtime: _Runtime,
    workload: Any,
    value_id: int,
    *,
    horizontal_first: bool,
) -> Any:
    demand = workload.demands[value_id]
    edges: set[tuple[int, int]] = set()
    for terminal in sorted(demand.terminal_pes):
        path = _dimension_order_path(
            workload.mesh,
            demand.source_pe,
            terminal,
            horizontal_first=horizontal_first,
        )
        edges.update(zip(path, path[1:]))
    return runtime.MulticastTree(
        value_id=value_id,
        root_pe=demand.source_pe,
        terminal_pes=demand.terminal_pes,
        edges=tuple(sorted(edges)),
    )


def _attachment_path(
    mesh: Any,
    tree_nodes: set[int],
    terminal: int,
    *,
    edge_cost: Any,
) -> tuple[int, ...]:
    best: dict[int, tuple[int, int, tuple[int, ...]]] = {}
    frontier: list[tuple[int, int, tuple[int, ...], int]] = []
    for node in sorted(tree_nodes):
        key = (0, 0, (node,))
        best[node] = key
        heapq.heappush(frontier, (*key, node))
    while frontier:
        cost, hops, path, node = heapq.heappop(frontier)
        if best.get(node) != (cost, hops, path):
            continue
        if node == terminal:
            return path
        for neighbor in _neighbors(mesh, node):
            if neighbor in tree_nodes:
                continue
            step_cost = edge_cost(node, neighbor)
            if type(step_cost) is not int or step_cost <= 0:
                raise PrimaryShamManifestVerificationError(
                    "candidate edge cost is invalid"
                )
            candidate = (
                cost + step_cost,
                hops + 1,
                path + (neighbor,),
            )
            if neighbor not in best or candidate < best[neighbor]:
                best[neighbor] = candidate
                heapq.heappush(frontier, (*candidate, neighbor))
    raise PrimaryShamManifestVerificationError(
        "candidate attachment terminal is unreachable"
    )


def _terminal_attachment_tree(
    runtime: _Runtime,
    workload: Any,
    value_id: int,
    *,
    edge_cost: Any,
) -> Any:
    demand = workload.demands[value_id]
    tree_nodes = {demand.source_pe}
    edges: set[tuple[int, int]] = set()
    terminal_order = tuple(
        sorted(
            demand.terminal_pes,
            key=lambda pe: (
                workload.mesh.manhattan(demand.source_pe, pe),
                pe,
            ),
        )
    )
    for terminal in terminal_order:
        if terminal in tree_nodes:
            continue
        path = _attachment_path(
            workload.mesh,
            tree_nodes,
            terminal,
            edge_cost=edge_cost,
        )
        for sender, receiver in zip(path, path[1:]):
            edges.add((sender, receiver))
            tree_nodes.add(receiver)
    return runtime.MulticastTree(
        value_id=value_id,
        root_pe=demand.source_pe,
        terminal_pes=demand.terminal_pes,
        edges=tuple(sorted(edges)),
    )


def _family_tree(
    runtime: _Runtime,
    schedule: Any,
    value_id: int,
    family: str,
) -> Any:
    workload = schedule.workload
    if family == "pruned-xy":
        return _path_union_tree(
            runtime,
            workload,
            value_id,
            horizontal_first=True,
        )
    if family == "pruned-yx":
        return _path_union_tree(
            runtime,
            workload,
            value_id,
            horizontal_first=False,
        )
    if family == "shortest-path-union":
        return _terminal_attachment_tree(
            runtime,
            workload,
            value_id,
            edge_cost=lambda _sender, _receiver: 1,
        )
    if family == "congestion-priced-terminal-attachment":
        link_batches = Counter(
            (batch.sender_pe, batch.receiver_pe)
            for batch in schedule.batches
        )
        payload = workload.demands[value_id].payload_words
        return _terminal_attachment_tree(
            runtime,
            workload,
            value_id,
            edge_cost=lambda sender, receiver: (
                1 + payload * link_batches[(sender, receiver)]
            ),
        )
    raise PrimaryShamManifestVerificationError(
        "unknown legacy candidate family"
    )


@dataclass(frozen=True, slots=True)
class _Candidate:
    family: str
    tree: Any


def _legacy_candidates(
    runtime: _Runtime,
    schedule: Any,
    value_id: int,
) -> tuple[_Candidate, ...]:
    seen = {schedule.trees[value_id]}
    candidates = []
    for family in TREE_CANDIDATE_FAMILIES:
        tree = _family_tree(runtime, schedule, value_id, family)
        if tree in seen:
            continue
        seen.add(tree)
        candidates.append(_Candidate(family=family, tree=tree))
    return tuple(candidates)


def _augmented_candidates(
    runtime: _Runtime,
    schedule: Any,
    value_id: int,
    *,
    explicit_family: str,
    explicit_tree: Any,
) -> tuple[_Candidate, ...]:
    candidates = list(_legacy_candidates(runtime, schedule, value_id))
    seen = {schedule.trees[value_id], *(item.tree for item in candidates)}
    if explicit_tree.value_id == value_id and explicit_tree not in seen:
        candidates.append(
            _Candidate(family=explicit_family, tree=explicit_tree)
        )
    return tuple(candidates)


@dataclass(frozen=True, slots=True)
class _InitialContext:
    workload: Any
    profile: Any
    trees: tuple[Any, ...]
    schedule: Any
    workload_sha256: str
    profile_sha256: str
    fixed_tree_sha256: str
    schedule_sha256: str
    scope_sha256: str


def _solve_initial_context(
    runtime: _Runtime,
    member: Mapping[str, Any],
    *,
    payload_words: int,
    capacity_factor: int,
) -> _InitialContext:
    workload = _build_workload(runtime, member, payload_words)
    profile = _build_profile(
        runtime,
        member,
        payload_words,
        capacity_factor,
    )
    trees = _state_trees(runtime, member, "II")
    solved = runtime.solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
    )
    if (
        solved.status != "optimal"
        or solved.schedule is None
        or solved.verification is None
    ):
        raise PrimaryShamManifestVerificationError(
            "independent fixed-II reconstruction was not optimal"
        )
    schedule = solved.schedule
    if schedule.workload != workload or schedule.trees != trees:
        raise PrimaryShamManifestVerificationError(
            "fixed-II solver changed exact workload or trees"
        )
    workload_digest = _workload_sha256(workload)
    profile_digest = _profile_sha256(profile)
    if schedule.abstract_profile_sha256 != profile_digest:
        raise PrimaryShamManifestVerificationError(
            "fixed-II schedule profile digest changed"
        )
    return _InitialContext(
        workload=workload,
        profile=profile,
        trees=trees,
        schedule=schedule,
        workload_sha256=workload_digest,
        profile_sha256=profile_digest,
        fixed_tree_sha256=_fixed_tree_sha256(workload, trees),
        schedule_sha256=_schedule_sha256(schedule),
        scope_sha256=_development_scope_sha256(workload, profile),
    )


def _portfolio_record(
    *,
    member_id: str,
    parameters: Mapping[str, int],
    payload_words: int,
    workload_sha256: str,
    role0_tree: Any,
    source_closure_sha256: str,
) -> dict[str, object]:
    candidate_id = (
        "primary-sham-role0-"
        f"a{parameters['a']:02d}-"
        f"b{parameters['b']:02d}-"
        f"c{parameters['c']:02d}"
    )
    return {
        "entries": [
            {
                "candidate_id": candidate_id,
                "family": f"{EXPLICIT_PREFIX}{candidate_id}",
                "tree": _tree_record(role0_tree),
            }
        ],
        "portfolio_id": (
            f"experiment017-primary-sham-{member_id}-p{payload_words}"
        ),
        "schema": "waferqeq.a2-explicit-candidate-portfolio",
        "schema_version": 1,
        "source_bindings": [
            {
                "name": "geometry-receipt-file",
                "sha256": GEOMETRY_RECEIPT_FILE_SHA256,
            },
            {
                "name": "geometry-receipt-inner",
                "sha256": GEOMETRY_RECEIPT_INNER_SHA256,
            },
            {
                "name": "rectilinear-registry",
                "sha256": EXPECTED_REGISTRY_SHA256,
            },
            {
                "name": "semantic-source-closure",
                "sha256": source_closure_sha256,
            },
        ],
        "workload_sha256": workload_sha256,
    }


def _candidate_neighborhood_record(
    max_values_per_move: int,
    portfolio: Mapping[str, Any],
) -> dict[str, object]:
    phases = ["incumbent-repack", "one-value-reroute"]
    if max_values_per_move == 2:
        phases.append("two-value-reroute")
    legacy: dict[str, object] = {
        "schema": "waferqeq.a2-development-candidate-neighborhood",
        "version": 1,
        "max_values_per_move": max_values_per_move,
        "tree_candidate_family_order": list(TREE_CANDIDATE_FAMILIES),
        "phase_order": phases,
        "candidate_order": (
            "incumbent-then-one-value-by-value-family-then-two-value-by-"
            "increasing-value-pair-and-family-cartesian-product-v1"
        ),
        "selection_rule": (
            "best-strict-selection-tuple-across-complete-configured-"
            "neighborhood-v1"
        ),
    }
    explicit_families = [
        entry["family"] for entry in portfolio["entries"]
    ]
    explicit_phases = [
        "incumbent-repack",
        "legacy-one-value-reroute",
    ]
    if max_values_per_move == 2:
        explicit_phases.append("legacy-two-value-reroute")
    explicit_phases.append("explicit-one-value-reroute")
    if max_values_per_move == 2:
        explicit_phases.append("explicit-involving-two-value-reroute")
    return {
        **legacy,
        "version": 2,
        "tree_candidate_family_order": [
            *TREE_CANDIDATE_FAMILIES,
            *explicit_families,
        ],
        "phase_order": explicit_phases,
        "candidate_order": (
            "incumbent-then-complete-legacy-one-value-then-complete-"
            "legacy-two-value-if-enabled-then-explicit-one-value-then-"
            "explicit-involving-two-value-if-enabled-v2"
        ),
        "explicit_candidate_merge_order": (
            "complete-legacy-neighborhood-prefix-then-explicit-one-value-"
            "then-explicit-involving-two-value-v1"
        ),
        "explicit_candidate_alias_policy": (
            "deduplicate-by-exact-tree-and-resolve-to-incumbent-first-then-"
            "first-legacy-family-else-explicit-local-identity-v2"
        ),
        "legacy_candidate_neighborhood_sha256": _sha256_record(legacy),
        "explicit_candidate_entry_count": len(explicit_families),
        "explicit_candidate_portfolio_sha256": _sha256_record(portfolio),
    }


def _optimizer_arm_records(
    portfolio: Mapping[str, Any],
) -> list[dict[str, object]]:
    records = []
    for arm_id, max_values_per_move in (("A1", 1), ("A2", 2)):
        neighborhood = _candidate_neighborhood_record(
            max_values_per_move,
            portfolio,
        )
        records.append(
            {
                "arm_id": arm_id,
                "options": {
                    "max_descent_steps": 8,
                    "max_candidate_solves": 320,
                    "max_values_per_move": max_values_per_move,
                    "fixed_tree_exhaustive": {
                        "max_events": 16,
                        "max_layer_states": 250_000,
                        "max_epoch_action_combinations": 2_000_000,
                        "max_slot_subsets_per_state": 1_000_000,
                    },
                },
                "candidate_neighborhood": neighborhood,
                "candidate_neighborhood_sha256": _sha256_record(
                    neighborhood
                ),
            }
        )
    return records


def _candidate_resolution(
    runtime: _Runtime,
    member: Mapping[str, Any],
    *,
    payload_words: int,
    capacity_factor: int,
    portfolio: Mapping[str, Any],
    role0_tree: Any,
    role1_tree: Any,
) -> dict[str, object]:
    context = _solve_initial_context(
        runtime,
        member,
        payload_words=payload_words,
        capacity_factor=capacity_factor,
    )
    if context.workload_sha256 != portfolio["workload_sha256"]:
        raise PrimaryShamManifestVerificationError(
            "capacity changed the portfolio-bound workload"
        )
    default_by_role = tuple(
        _legacy_candidates(runtime, context.schedule, role)
        for role in range(2)
    )
    requested = portfolio["entries"][0]
    explicit_family = requested["family"]
    augmented_role0 = _augmented_candidates(
        runtime,
        context.schedule,
        0,
        explicit_family=explicit_family,
        explicit_tree=role0_tree,
    )
    role0_matches = tuple(
        candidate
        for candidate in augmented_role0
        if candidate.tree == role0_tree
    )
    role1_matches = tuple(
        candidate
        for candidate in default_by_role[1]
        if candidate.family == "pruned-xy"
        and candidate.tree == role1_tree
    )
    if len(role0_matches) != 1 or len(role1_matches) != 1:
        raise PrimaryShamManifestVerificationError(
            "independent exact-tree candidate resolution is not unique"
        )
    resolved = role0_matches[0]
    expected_alias = member["parameters"]["a"] == 2
    resolution_class = (
        "legacy-alias"
        if resolved.family in TREE_CANDIDATE_FAMILIES
        else "explicit-retained"
    )
    expected_resolution_class = (
        "legacy-alias" if expected_alias else "explicit-retained"
    )
    expected_family = (
        "congestion-priced-terminal-attachment"
        if expected_alias
        else explicit_family
    )
    role0_digest = _tree_sha256(role0_tree)
    role1_digest = _tree_sha256(role1_tree)
    if (
        resolution_class != expected_resolution_class
        or resolved.family != expected_family
        or resolved.tree != role0_tree
        or role0_tree == context.schedule.trees[0]
    ):
        raise PrimaryShamManifestVerificationError(
            "role0 alias/retention theorem changed"
        )
    resolution = {
        "payload_words": payload_words,
        "capacity_factor": capacity_factor,
        "capacity_id": "2p" if capacity_factor == 2 else "p",
        "initial_fixed_ii": {
            "workload_sha256": context.workload_sha256,
            "abstract_profile_sha256": context.profile_sha256,
            "fixed_tree_sha256": context.fixed_tree_sha256,
            "initial_schedule_sha256": context.schedule_sha256,
            "development_scope_sha256": context.scope_sha256,
        },
        "default_families_by_role": [
            [candidate.family for candidate in candidates]
            for candidates in default_by_role
        ],
        "augmented_families_role0": [
            candidate.family for candidate in augmented_role0
        ],
        "role0_requested_candidate_id": requested["candidate_id"],
        "role0_requested_family": explicit_family,
        "role0_requested_tree_sha256": role0_digest,
        "role0_resolved_family": resolved.family,
        "role0_resolved_tree_sha256": _tree_sha256(resolved.tree),
        "role0_resolution_class": resolution_class,
        "role0_expected_resolution_class": expected_resolution_class,
        "role0_resolved_by_exact_tree": True,
        "role1_requested_family": "pruned-xy",
        "role1_requested_tree_sha256": role1_digest,
        "role1_resolved_family": role1_matches[0].family,
        "role1_resolved_tree_sha256": _tree_sha256(
            role1_matches[0].tree
        ),
        "role1_resolved_by_exact_tree": True,
        "fixed_tree_ii_reconstruction_used": True,
        "joint_optimizer_invoked": False,
        "joint_optimizer_outcomes_observed": False,
    }
    return {
        **resolution,
        "resolution_sha256": _sha256_record(resolution),
    }


def _assert_outcome_free_fields(manifest: Mapping[str, Any]) -> None:
    forbidden_fragments = (
        "optimizerresult",
        "selectedcandidate",
        "acceptedcandidate",
        "candidatetrial",
        "candidatesolvecount",
        "descentstep",
        "objective",
        "outcome",
        "finalschedule",
        "cycle",
        "runtime",
        "latency",
        "throughput",
        "speedup",
        "walltime",
        "performance",
        "timing",
        "energy",
        "power",
    )
    allowed = {
        "outcome_free_geometry_selection": True,
        "fixed_tree_solver_objectives_recorded": False,
        "joint_optimizer_outcomes_observed": False,
        "joint_optimizer_invoked": False,
        "max_descent_steps": 8,
        "runtime_execution_verified": False,
    }
    stack: list[object] = [manifest]
    while stack:
        current = stack.pop()
        if type(current) is dict:
            for key, value in current.items():
                compact = "".join(
                    character.lower()
                    for character in key
                    if character.isalnum()
                )
                if any(
                    fragment in compact
                    for fragment in forbidden_fragments
                ):
                    if key not in allowed or value is not allowed[key]:
                        raise PrimaryShamManifestVerificationError(
                            f"forbidden outcome/performance field: {key}"
                        )
                stack.append(value)
        elif type(current) is list:
            stack.extend(current)


def _expected_manifest(
    snapshot: Mapping[Path, bytes],
    runtime: _Runtime,
) -> tuple[dict[str, object], dict[str, int]]:
    source_closure = _source_closure_record(snapshot)
    authorities = _load_authorities(snapshot)
    members = authorities.members
    core_ids = set(authorities.core_ids)
    member_by_id = {member["member_id"]: member for member in members}
    geometry_records = [
        authorities.geometry_by_id[member["member_id"]]
        for member in members
    ]
    for member, geometry in zip(members, geometry_records, strict=True):
        _validate_geometry_record(member, geometry, core_ids=core_ids)

    feasible = [
        geometry
        for geometry in geometry_records
        if geometry["fixed_endpoint_status"] == "feasible"
    ]
    infeasible = [
        geometry
        for geometry in geometry_records
        if geometry["fixed_endpoint_status"] == "infeasible"
    ]
    if (
        len(feasible) != 70
        or len(infeasible) != 42
        or any(item["parameters"]["c"] < 2 for item in feasible)
        or any(item["parameters"]["c"] != 1 for item in infeasible)
    ):
        raise PrimaryShamManifestVerificationError(
            "independent c>=2/c=1 partition changed"
        )

    ordinal = {
        member["member_id"]: index
        for index, member in enumerate(members, start=1)
    }
    exclusions = []
    relocation_counts: dict[str, int] = {}
    for geometry in infeasible:
        member_id = geometry["member_id"]
        parameters = geometry["parameters"]
        a = parameters["a"]
        impossibility = geometry["impossibility"]
        sensitivity = geometry["same_mesh_relocated_endpoint_sensitivity"]
        status = sensitivity["status"]
        relocation_counts[status] = relocation_counts.get(status, 0) + 1
        exclusions.append(
            {
                "registry_ordinal": ordinal[member_id],
                "member_id": member_id,
                "parameters": dict(parameters),
                "confirmatory_core_member": member_id in core_ids,
                "fixed_endpoint_status": "infeasible",
                "fixed_endpoint_solution_count": 0,
                "exclusion_code": (
                    "primary-sham-fixed-endpoint-infeasible-c1-v1"
                ),
                "condition": "c=1",
                "target_directed_overlap_signature": [a, 0, 0, a],
                "impossibility": impossibility,
                "impossibility_sha256": _sha256_record(impossibility),
                "same_mesh_relocated_endpoint_sensitivity": sensitivity,
                "same_mesh_relocated_endpoint_sensitivity_sha256": (
                    _sha256_record(sensitivity)
                ),
                "geometry_record_sha256": _sha256_record(geometry),
            }
        )
    expected_excluded_ids = tuple(
        member["member_id"]
        for member in members
        if member["parameters"]["c"] == 1
    )
    if (
        tuple(item["member_id"] for item in exclusions)
        != expected_excluded_ids
        or sum(item["confirmatory_core_member"] for item in exclusions)
        != 12
        or relocation_counts
        != {
            "infeasible-even-with-any-same-mesh-shortest-endpoints": 1,
            "structurally-feasible-but-direction-mismatched": 41,
        }
    ):
        raise PrimaryShamManifestVerificationError(
            "ordered c=1 exclusion reconciliation changed"
        )

    member_records = []
    stratum_ids = {
        (payload_words, capacity_factor): {
            "legacy-alias": [],
            "explicit-retained": [],
        }
        for payload_words in PAYLOAD_WORDS
        for capacity_factor in CAPACITY_FACTORS
    }
    portfolio_digests: set[str] = set()
    workload_digests: set[str] = set()
    core_count = 0
    fixed_solver_calls = 0
    alias_cells = 0
    explicit_cells = 0
    source_closure_digest = source_closure["closure_sha256"]
    for geometry in feasible:
        member_id = geometry["member_id"]
        member = member_by_id[member_id]
        parameters = geometry["parameters"]
        a = parameters["a"]
        if member_id in core_ids:
            core_count += 1
        role0_tree = _geometry_tree(
            runtime,
            member,
            geometry,
            role=0,
            path_id="A0",
        )
        role1_tree = _geometry_tree(
            runtime,
            member,
            geometry,
            role=1,
            path_id="A1",
        )
        if role1_tree != _state_trees(runtime, member, "AA")[1]:
            raise PrimaryShamManifestVerificationError(
                "role1 sham differs from registered pruned-xy"
            )
        expected_class = (
            "legacy-alias" if a == 2 else "explicit-retained"
        )
        payload_records = []
        for payload_words in PAYLOAD_WORDS:
            workload = _build_workload(runtime, member, payload_words)
            workload_digest = _workload_sha256(workload)
            workload_digests.add(workload_digest)
            portfolio = _portfolio_record(
                member_id=member_id,
                parameters=parameters,
                payload_words=payload_words,
                workload_sha256=workload_digest,
                role0_tree=role0_tree,
                source_closure_sha256=source_closure_digest,
            )
            portfolio_digest = _sha256_record(portfolio)
            portfolio_digests.add(portfolio_digest)
            resolutions = []
            for capacity_factor in CAPACITY_FACTORS:
                resolution = _candidate_resolution(
                    runtime,
                    member,
                    payload_words=payload_words,
                    capacity_factor=capacity_factor,
                    portfolio=portfolio,
                    role0_tree=role0_tree,
                    role1_tree=role1_tree,
                )
                fixed_solver_calls += 1
                resolution_class = resolution["role0_resolution_class"]
                if resolution_class != expected_class:
                    raise PrimaryShamManifestVerificationError(
                        "resolution class changed across fixed strata"
                    )
                stratum_ids[
                    (payload_words, capacity_factor)
                ][resolution_class].append(member_id)
                if resolution_class == "legacy-alias":
                    alias_cells += 1
                else:
                    explicit_cells += 1
                resolutions.append(resolution)
            payload_records.append(
                {
                    "payload_words": payload_words,
                    "workload_sha256": workload_digest,
                    "portfolio": portfolio,
                    "portfolio_sha256": portfolio_digest,
                    "optimizer_arms": _optimizer_arm_records(portfolio),
                    "initial_candidate_resolutions": resolutions,
                }
            )
        member_records.append(
            {
                "registry_ordinal": ordinal[member_id],
                "member_id": member_id,
                "parameters": dict(parameters),
                "confirmatory_core_member": member_id in core_ids,
                "geometry_record_sha256": _sha256_record(geometry),
                "directed_overlap_signature": list(
                    geometry["directed_overlap_signature"]
                ),
                "expected_resolution_class": expected_class,
                "role0_A0": {
                    "tree": _tree_record(role0_tree),
                    "tree_sha256": _tree_sha256(role0_tree),
                },
                "role1_A1": {
                    "tree": _tree_record(role1_tree),
                    "tree_sha256": _tree_sha256(role1_tree),
                },
                "payload_records": payload_records,
            }
        )

    expected_admitted_ids = tuple(
        member["member_id"]
        for member in members
        if member["parameters"]["c"] >= 2
    )
    alias_ids = tuple(
        item["member_id"]
        for item in member_records
        if item["parameters"]["a"] == 2
    )
    explicit_ids = tuple(
        item["member_id"]
        for item in member_records
        if item["parameters"]["a"] != 2
    )
    if (
        tuple(item["member_id"] for item in member_records)
        != expected_admitted_ids
        or len(alias_ids) != 20
        or len(explicit_ids) != 50
        or core_count != 24
        or len(portfolio_digests) != 140
        or len(workload_digests) != 140
        or fixed_solver_calls != 280
        or alias_cells != 80
        or explicit_cells != 200
    ):
        raise PrimaryShamManifestVerificationError(
            "admitted/workload/portfolio/cell reconciliation changed"
        )

    alias_set_sha256 = _sha256_record(list(alias_ids))
    explicit_set_sha256 = _sha256_record(list(explicit_ids))
    stratum_summary = {}
    for payload_words in PAYLOAD_WORDS:
        for capacity_factor in CAPACITY_FACTORS:
            key = (payload_words, capacity_factor)
            observed_alias = tuple(stratum_ids[key]["legacy-alias"])
            observed_explicit = tuple(
                stratum_ids[key]["explicit-retained"]
            )
            if observed_alias != alias_ids or observed_explicit != explicit_ids:
                raise PrimaryShamManifestVerificationError(
                    "per-stratum alias identity set changed"
                )
            stratum_id = (
                f"payload-{payload_words}-capacity-"
                f"{'2p' if capacity_factor == 2 else 'p'}"
            )
            stratum_summary[stratum_id] = {
                "payload_words": payload_words,
                "capacity_factor": capacity_factor,
                "capacity_id": (
                    "2p" if capacity_factor == 2 else "p"
                ),
                "legacy_alias_count": 20,
                "explicit_retained_count": 50,
                "legacy_alias_member_ids_sha256": alias_set_sha256,
                "explicit_retained_member_ids_sha256": (
                    explicit_set_sha256
                ),
            }

    manifest: dict[str, object] = {
        "schema": SCHEMA,
        "version": VERSION,
        "manifest_id": MANIFEST_ID,
        "status": "pre-execution-preregistration",
        "source_closure": source_closure,
        "registered_source": {
            "registry_id": authorities.registry["registry_id"],
            "registry_sha256": EXPECTED_REGISTRY_SHA256,
            "geometry_receipt_file_sha256": (
                GEOMETRY_RECEIPT_FILE_SHA256
            ),
            "geometry_receipt_inner_sha256": (
                GEOMETRY_RECEIPT_INNER_SHA256
            ),
            "semantic_source_closure_sha256": source_closure_digest,
        },
        "fixed_design": {
            "initial_fixed_tree_state": "II",
            "admitted_c_values": [2, 3, 4, 5, 6],
            "excluded_c_values": [1],
            "payload_words": [1, 2],
            "capacity_factors": [1, 2],
            "optimizer_arms": [
                {"arm_id": "A1", "max_values_per_move": 1},
                {"arm_id": "A2", "max_values_per_move": 2},
            ],
            "optimizer_candidate_solve_cap": 320,
            "complete_options_and_candidate_neighborhood_bound_per_payload": (
                True
            ),
            "candidate_resolution_rule": (
                "exact-tree-deduplication-under-canonical-neighborhood-v2"
            ),
            "expected_role0_resolution_rule": (
                "legacy-congestion-priced-alias-iff-a-equals-2-else-"
                "explicit-retained-v1"
            ),
        },
        "resolution_identity_sets": {
            "legacy_alias_member_ids": list(alias_ids),
            "legacy_alias_member_ids_sha256": alias_set_sha256,
            "explicit_retained_member_ids": list(explicit_ids),
            "explicit_retained_member_ids_sha256": explicit_set_sha256,
        },
        "exclusion_records": exclusions,
        "exclusion_records_sha256": _sha256_record(exclusions),
        "summary": {
            "registered_parent_count": 112,
            "admitted_parent_count": 70,
            "excluded_c1_parent_count": 42,
            "admitted_core_parent_count": 24,
            "excluded_core_parent_count": 12,
            "payload_bound_portfolio_count": 140,
            "unique_workload_count": 140,
            "initial_resolution_cell_count": 280,
            "resolution_strata": stratum_summary,
            "c1_relocation_status_counts": relocation_counts,
        },
        "claim_boundary": {
            "outcome_free_geometry_selection": True,
            "geometry_recomputed_from_registered_source": True,
            "fixed_tree_ii_reconstruction_used": True,
            "fixed_tree_solver_objectives_recorded": False,
            "joint_optimizer_invoked": False,
            "joint_optimizer_outcomes_observed": False,
            "candidate_alias_resolution_only": True,
            "device_ir_lowering_verified": False,
            "csl_generated_or_compiled": False,
            "compiler_execution_verified": False,
            "fabric_simulator_execution_verified": False,
            "runtime_execution_verified": False,
            "chemistry_relevance_verified": False,
            "physical_wse3_execution_verified": False,
            "evidence_eligible": False,
        },
        "member_records": member_records,
    }
    _assert_outcome_free_fields(manifest)
    metrics = {
        "fixed_solver_calls": fixed_solver_calls,
        "legacy_alias_cell_count": alias_cells,
        "explicit_retained_cell_count": explicit_cells,
    }
    return manifest, metrics


def verify_manifest_bytes(raw: bytes) -> dict[str, object]:
    """Verify exact producer bytes and return a deterministic receipt."""

    envelope = _parse_canonical_envelope(raw)
    if set(envelope) != {
        "manifest",
        "manifest_sha256",
        "manifest_sha256_scope",
    }:
        raise PrimaryShamManifestVerificationError(
            "manifest envelope fields changed"
        )
    manifest = envelope["manifest"]
    if (
        type(manifest) is not dict
        or manifest.get("schema") != SCHEMA
        or manifest.get("version") != VERSION
        or manifest.get("manifest_id") != MANIFEST_ID
        or envelope["manifest_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-manifest-field-v1"
        or envelope["manifest_sha256"] != _sha256_record(manifest)
    ):
        raise PrimaryShamManifestVerificationError(
            "manifest identity or inner digest changed"
        )
    _assert_outcome_free_fields(manifest)

    verifier_bytes = VERIFIER_PATH.read_bytes()
    source_snapshot = _snapshot_sources()
    runtime = _load_fixed_solver_runtime()
    expected_manifest, metrics = _expected_manifest(
        source_snapshot,
        runtime,
    )
    expected_envelope = {
        "manifest": expected_manifest,
        "manifest_sha256": _sha256_record(expected_manifest),
        "manifest_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-manifest-field-v1"
        ),
    }
    if envelope != expected_envelope:
        raise PrimaryShamManifestVerificationError(
            "manifest differs from independent closed reconstruction"
        )
    _assert_snapshot_unchanged(source_snapshot, verifier_bytes)

    source_closure = expected_manifest["source_closure"]
    identity_sets = expected_manifest["resolution_identity_sets"]
    verification_body = {
        "schema": VERIFICATION_SCHEMA,
        "version": 1,
        "verifier_id": VERIFIER_ID,
        "status": "pass",
        "manifest_file_sha256": _sha256_bytes(raw),
        "manifest_sha256": expected_envelope["manifest_sha256"],
        "registry_sha256": EXPECTED_REGISTRY_SHA256,
        "geometry_receipt_file_sha256": (
            GEOMETRY_RECEIPT_FILE_SHA256
        ),
        "geometry_receipt_inner_sha256": (
            GEOMETRY_RECEIPT_INNER_SHA256
        ),
        "semantic_source_closure_sha256": source_closure["closure_sha256"],
        "independent_verifier_sha256": _sha256_bytes(verifier_bytes),
        "verified_registered_parent_count": 112,
        "verified_admitted_parent_count": 70,
        "verified_excluded_c1_parent_count": 42,
        "verified_payload_bound_portfolio_count": 140,
        "verified_initial_resolution_cell_count": 280,
        "verified_fixed_tree_solver_call_count": metrics[
            "fixed_solver_calls"
        ],
        "verified_legacy_alias_cell_count": metrics[
            "legacy_alias_cell_count"
        ],
        "verified_explicit_retained_cell_count": metrics[
            "explicit_retained_cell_count"
        ],
        "legacy_alias_member_ids_sha256": identity_sets[
            "legacy_alias_member_ids_sha256"
        ],
        "explicit_retained_member_ids_sha256": identity_sets[
            "explicit_retained_member_ids_sha256"
        ],
        "builder_imported": False,
        "production_probe_imported": False,
        "geometry_search_imported": False,
        "joint_optimizer_imported": False,
        "objective_evaluator_imported": False,
        "explicit_portfolio_model_imported": False,
        "shared_fixed_tree_solver_used": True,
        "full_geometry_nuisance_ledger_recomputed": False,
        "theorem_relevant_geometry_independently_recomputed": True,
        "joint_optimizer_invoked": False,
        "optimizer_outcomes_observed": False,
        "evidence_eligible": False,
    }
    result = dict(verification_body)
    result["verification_sha256"] = _sha256_record(verification_body)
    return result


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Independently verify the Experiment017 primary-sham "
            "portfolio preregistration."
        )
    )
    parser.add_argument("--manifest", required=True, type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        raw = _read_bounded_regular(arguments.manifest)
        verification = verify_manifest_bytes(raw)
    except (OSError, PrimaryShamManifestVerificationError) as error:
        sys.stderr.write(
            f"primary-sham manifest verification failed: {error}\n"
        )
        return 1
    sys.stdout.write(_canonical_bytes(verification).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
