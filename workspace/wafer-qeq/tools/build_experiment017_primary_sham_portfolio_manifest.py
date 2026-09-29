"""Freeze outcome-free explicit portfolios for the Experiment 017 sham.

The builder reads the already frozen geometry search and registered
rectilinear family.  It reconstructs fixed-tree II schedules only to bind the
exact workload and to resolve candidate aliases.  It never runs the A1/A2
joint optimizer and records no optimizer outcome or performance measurement.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType
from typing import Any, Mapping, Sequence


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from waferqeq_compiler.a2_explicit_portfolio import (  # noqa: E402
    A2ExplicitCandidatePortfolio,
    A2ExplicitTreeCandidateSpec,
    A2PortfolioSourceBinding,
    explicit_candidate_portfolio_record,
    explicit_candidate_portfolio_sha256,
)
from waferqeq_compiler.a2_joint_optimizer import (  # noqa: E402
    A2ExplicitPortfolioDevelopmentOptions,
    TREE_CANDIDATE_FAMILIES,
    candidate_neighborhood_record,
    candidate_neighborhood_sha256,
    generate_development_tree_candidates,
)
from waferqeq_compiler.exact_fixed_tree import fixed_tree_sha256  # noqa: E402
from waferqeq_compiler.ir import (  # noqa: E402
    MulticastTree,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from waferqeq_compiler.lexicographic_fixed_tree import (  # noqa: E402
    solve_fixed_tree_lexicographic_exhaustive,
)


SCHEMA = "waferqeq.experiment017-primary-sham-portfolio-manifest"
VERSION = 1
MANIFEST_ID = "experiment017-primary-sham-portfolio-manifest-v1"
GEOMETRY_RECEIPT_PATH = (
    ROOT
    / "evidence"
    / "experiment017-rectilinear-development-20260727"
    / "rectilinear-primary-sham-geometry-search-receipt.json"
)
GEOMETRY_RECEIPT_FILE_SHA256 = (
    "13a2c1a9b53ea387f9e33d8573a92809a428405365280c909515a72dd26d84f8"
)
GEOMETRY_RECEIPT_INNER_SHA256 = (
    "4aa7159190674713a36f0ba1783a384d437d3de403e32a5fa24303ab6c587032"
)
CONTRACT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "rectilinear_strict_pair_family_contract_v1.py"
)
SEARCH_TOOL_PATH = ROOT / "tools" / "search_experiment017_rectilinear_sham.py"
BASE_PROBE_PATH = ROOT / "tools" / "run_experiment017_rectilinear_production_probe.py"
PORTFOLIO_MODEL_PATH = SRC / "waferqeq_compiler" / "a2_explicit_portfolio.py"
OPTIMIZER_PATH = SRC / "waferqeq_compiler" / "a2_joint_optimizer.py"
THEOREM_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "EXPERIMENT017_RECTILINEAR_PRIMARY_SHAM_THEOREM_V1_2026-07-27.md"
)
EXPECTED_REGISTRY_SHA256 = (
    "5744c35ffc0f34bae6a342ab94aa388cdd64f8b4405950f8db8e46acf282ec79"
)
PAYLOAD_WORDS = (1, 2)
CAPACITY_FACTORS = (1, 2)


class PrimaryShamManifestError(ValueError):
    """Raised when the frozen outcome-free manifest cannot be constructed."""


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _load_module(
    name: str,
    path: Path,
    source_bytes: bytes,
) -> ModuleType:
    spec = importlib.util.spec_from_loader(
        name,
        loader=None,
        origin=str(path),
    )
    if spec is None:
        raise PrimaryShamManifestError(f"cannot define source module: {path}")
    module = importlib.util.module_from_spec(spec)
    module.__file__ = str(path)
    sys.modules[spec.name] = module
    code = compile(source_bytes, str(path), "exec", dont_inherit=True)
    exec(code, module.__dict__)
    return module


def _semantic_source_paths() -> tuple[Path, ...]:
    package_sources = tuple(
        (SRC / "waferqeq_compiler").glob("*.py")
    )
    unresolved_paths = {
        Path(__file__).absolute(),
        BASE_PROBE_PATH.absolute(),
        CONTRACT_PATH.absolute(),
        GEOMETRY_RECEIPT_PATH.absolute(),
        SEARCH_TOOL_PATH.absolute(),
        THEOREM_PATH.absolute(),
        *(path.absolute() for path in package_sources),
    }
    if any(
        path.is_symlink() or not path.is_file()
        for path in unresolved_paths
    ):
        raise PrimaryShamManifestError(
            "semantic source closure is incomplete or contains a symlink"
        )
    paths = {path.resolve(strict=True) for path in unresolved_paths}
    return tuple(
        sorted(paths, key=lambda path: path.relative_to(ROOT).as_posix())
    )


def _snapshot_semantic_sources() -> dict[Path, bytes]:
    return {path: path.read_bytes() for path in _semantic_source_paths()}


def _snapshot_bytes(
    snapshot: Mapping[Path, bytes],
    path: Path,
) -> bytes:
    resolved = path.resolve()
    try:
        return snapshot[resolved]
    except KeyError as error:
        raise PrimaryShamManifestError(
            f"source is absent from semantic closure: {path}"
        ) from error


def _snapshot_sha256(
    snapshot: Mapping[Path, bytes],
    path: Path,
) -> str:
    return sha256_bytes(_snapshot_bytes(snapshot, path))


def _source_record(path: Path, data: bytes) -> dict[str, object]:
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "byte_count": len(data),
        "sha256": sha256_bytes(data),
    }


def _source_closure_record(
    snapshot: Mapping[Path, bytes],
) -> dict[str, object]:
    files = [
        _source_record(path, snapshot[path])
        for path in sorted(
            snapshot,
            key=lambda item: item.relative_to(ROOT).as_posix(),
        )
    ]
    return {
        "files": files,
        "file_count": len(files),
        "closure_sha256": sha256_record(files),
        "closure_sha256_scope": (
            "sha256-of-canonical-ordered-semantic-source-file-records-v1"
        ),
    }


def _assert_source_snapshot_unchanged(
    snapshot: Mapping[Path, bytes],
) -> None:
    if tuple(snapshot) != _semantic_source_paths():
        raise PrimaryShamManifestError(
            "semantic source closure membership changed during construction"
        )
    changed = [
        path.relative_to(ROOT).as_posix()
        for path, original in snapshot.items()
        if not path.is_file() or path.read_bytes() != original
    ]
    if changed:
        raise PrimaryShamManifestError(
            "semantic source changed during manifest construction: "
            + ", ".join(sorted(changed))
        )

def _load_inputs(
    source_snapshot: Mapping[Path, bytes],
) -> tuple[
    ModuleType,
    ModuleType,
    ModuleType,
    dict[str, Any],
    dict[str, Mapping[str, Any]],
]:
    if (
        _snapshot_sha256(source_snapshot, GEOMETRY_RECEIPT_PATH)
        != GEOMETRY_RECEIPT_FILE_SHA256
    ):
        raise PrimaryShamManifestError("geometry receipt file digest changed")
    outer = json.loads(
        _snapshot_bytes(source_snapshot, GEOMETRY_RECEIPT_PATH).decode("utf-8")
    )
    if set(outer) != {"receipt", "receipt_sha256", "receipt_sha256_scope"}:
        raise PrimaryShamManifestError("geometry receipt envelope changed")
    receipt = outer["receipt"]
    if (
        outer["receipt_sha256"] != GEOMETRY_RECEIPT_INNER_SHA256
        or sha256_record(receipt) != GEOMETRY_RECEIPT_INNER_SHA256
    ):
        raise PrimaryShamManifestError("geometry receipt inner digest changed")
    if receipt["registered_source"]["registry_sha256"] != (
        EXPECTED_REGISTRY_SHA256
    ):
        raise PrimaryShamManifestError("geometry receipt registry changed")
    summary = receipt["summary"]
    if (
        summary["all_112"]["parent_count"] != 112
        or summary["all_112"]["feasible_count"] != 70
        or summary["all_112"]["infeasible_count"] != 42
        or summary["core_36"]["feasible_count"] != 24
        or summary["fixed_endpoint_theorem"]
        != "target signature is feasible if and only if c>=2"
    ):
        raise PrimaryShamManifestError("geometry theorem summary changed")
    if (
        receipt["claim_boundary"]["outcome_free_geometry_selection"] is not True
        or receipt["claim_boundary"][
            "optimizer_outcomes_used_for_selection"
        ]
        is not False
    ):
        raise PrimaryShamManifestError("geometry outcome-free boundary changed")

    contract = _load_module(
        "experiment017_primary_sham_manifest_contract",
        CONTRACT_PATH,
        _snapshot_bytes(source_snapshot, CONTRACT_PATH),
    )
    base = _load_module(
        "experiment017_primary_sham_manifest_base_probe",
        BASE_PROBE_PATH,
        _snapshot_bytes(source_snapshot, BASE_PROBE_PATH),
    )
    geometry_search = _load_module(
        "experiment017_primary_sham_manifest_geometry_search",
        SEARCH_TOOL_PATH,
        _snapshot_bytes(source_snapshot, SEARCH_TOOL_PATH),
    )
    contract.verify_registry(contract.REGISTRY)
    if contract.REGISTRY_SHA256 != EXPECTED_REGISTRY_SHA256:
        raise PrimaryShamManifestError("live rectilinear registry changed")
    all_members, core_members = base._registry_members()
    if len(all_members) != 112 or len(core_members) != 36:
        raise PrimaryShamManifestError("live registry cardinality changed")
    receipt_ids = tuple(
        record["member_id"] for record in receipt["member_records"]
    )
    registry_ids = tuple(member["member_id"] for member in all_members)
    if receipt_ids != registry_ids:
        raise PrimaryShamManifestError(
            "geometry receipt is not the exact ordered registry"
        )
    geometry_by_id = {
        record["member_id"]: record for record in receipt["member_records"]
    }
    if len(geometry_by_id) != 112:
        raise PrimaryShamManifestError("geometry member identities changed")
    return contract, base, geometry_search, receipt, geometry_by_id

def _coordinate_to_pe(width: int, coordinate: Sequence[int]) -> int:
    return coordinate[1] * width + coordinate[0]


def _geometry_tree(
    member: Mapping[str, Any],
    geometry: Mapping[str, Any],
    *,
    role: int,
    path_id: str,
) -> MulticastTree:
    width = member["canonical_template_mesh"]["width"]
    source = member["terminals"][f"role{role}_source"]
    consumer = member["terminals"]["consumer"]
    root = _coordinate_to_pe(width, source)
    terminal = _coordinate_to_pe(width, consumer)
    edges = tuple(
        sorted(
            (
                _coordinate_to_pe(width, edge[0]),
                _coordinate_to_pe(width, edge[1]),
            )
            for edge in geometry["paths"][path_id]["directed_edges"]
        )
    )
    return MulticastTree(
        value_id=role,
        root_pe=root,
        terminal_pes=tuple(sorted((root, terminal))),
        edges=edges,
    )


def _tree_record(tree: MulticastTree) -> dict[str, object]:
    return {
        "value_id": tree.value_id,
        "root_pe": tree.root_pe,
        "terminal_pes": list(tree.terminal_pes),
        "edges": [list(edge) for edge in tree.edges],
    }


def _tree_sha256(tree: MulticastTree) -> str:
    return sha256_record(_tree_record(tree))


def _portfolio_source_bindings(
    *,
    registry_sha256: str,
    source_closure_sha256: str,
) -> tuple[A2PortfolioSourceBinding, ...]:
    bindings = (
        A2PortfolioSourceBinding(
            "geometry-receipt-file",
            GEOMETRY_RECEIPT_FILE_SHA256,
        ),
        A2PortfolioSourceBinding(
            "geometry-receipt-inner",
            GEOMETRY_RECEIPT_INNER_SHA256,
        ),
        A2PortfolioSourceBinding("rectilinear-registry", registry_sha256),
        A2PortfolioSourceBinding(
            "semantic-source-closure",
            source_closure_sha256,
        ),
    )
    return tuple(sorted(bindings, key=lambda item: (item.name, item.sha256)))


def _fixed_ii_context(
    base: ModuleType,
    member: Mapping[str, Any],
    *,
    payload_words: int,
    capacity_factor: int,
) -> tuple[Any, Any, tuple[MulticastTree, ...], Any, Any]:
    workload = base.build_workload(member, payload_words)
    profile = base.build_profile(member, payload_words, capacity_factor)
    trees = base.state_trees(member, "II")
    solved = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
    )
    if (
        solved.status != "optimal"
        or solved.schedule is None
        or solved.verification is None
    ):
        raise PrimaryShamManifestError(
            "registered II direct fixed-tree solve was not optimal"
        )
    if (
        solved.schedule.workload != workload
        or solved.schedule.trees != trees
        or workload_sha256(solved.schedule.workload)
        != workload_sha256(workload)
    ):
        raise PrimaryShamManifestError(
            "direct fixed-tree schedule changed its bound workload or trees"
        )
    scope = base._development_scope(solved.schedule, profile)
    return workload, profile, trees, solved.schedule, scope


def _optimizer_arm_records(
    portfolio: A2ExplicitCandidatePortfolio,
) -> list[dict[str, object]]:
    records = []
    for arm_id, max_values_per_move in (("A1", 1), ("A2", 2)):
        options = A2ExplicitPortfolioDevelopmentOptions(
            max_candidate_solves=320,
            max_values_per_move=max_values_per_move,
            explicit_candidate_portfolio=portfolio,
        )
        exhaustive = options.exhaustive_options
        neighborhood = candidate_neighborhood_record(
            max_values_per_move,
            portfolio,
        )
        record = {
            "arm_id": arm_id,
            "options": {
                "max_descent_steps": options.max_descent_steps,
                "max_candidate_solves": options.max_candidate_solves,
                "max_values_per_move": options.max_values_per_move,
                "fixed_tree_exhaustive": {
                    "max_events": exhaustive.max_events,
                    "max_layer_states": exhaustive.max_layer_states,
                    "max_epoch_action_combinations": (
                        exhaustive.max_epoch_action_combinations
                    ),
                    "max_slot_subsets_per_state": (
                        exhaustive.max_slot_subsets_per_state
                    ),
                },
            },
            "candidate_neighborhood": neighborhood,
            "candidate_neighborhood_sha256": (
                candidate_neighborhood_sha256(
                    max_values_per_move,
                    portfolio,
                )
            ),
        }
        if record["candidate_neighborhood_sha256"] != sha256_record(
            neighborhood
        ):
            raise PrimaryShamManifestError(
                "candidate-neighborhood digest implementation diverged"
            )
        records.append(record)
    return records


def _candidate_resolution(
    base: ModuleType,
    member: Mapping[str, Any],
    *,
    payload_words: int,
    capacity_factor: int,
    portfolio: A2ExplicitCandidatePortfolio,
    role1_tree: MulticastTree,
) -> dict[str, object]:
    workload, profile, fixed_trees, schedule, scope = _fixed_ii_context(
        base,
        member,
        payload_words=payload_words,
        capacity_factor=capacity_factor,
    )
    if workload_sha256(workload) != portfolio.workload_sha256:
        raise PrimaryShamManifestError("capacity changed the bound workload")
    default_by_role = tuple(
        generate_development_tree_candidates(
            schedule,
            value_id=role,
            development_scope=scope,
        )
        for role in range(2)
    )
    augmented_role0 = generate_development_tree_candidates(
        schedule,
        value_id=0,
        development_scope=scope,
        explicit_candidate_portfolio=portfolio,
    )
    requested = portfolio.entries[0]
    role0_matches = tuple(
        candidate
        for candidate in augmented_role0
        if candidate.tree == requested.tree
    )
    if len(role0_matches) != 1:
        raise PrimaryShamManifestError(
            "role0 requested sham does not resolve exactly once"
        )
    role1_matches = tuple(
        candidate
        for candidate in default_by_role[1]
        if candidate.family == "pruned-xy" and candidate.tree == role1_tree
    )
    if len(role1_matches) != 1:
        raise PrimaryShamManifestError(
            "role1 sham A1 is not the exact pruned-xy candidate"
        )
    resolved = role0_matches[0]
    expected_alias = member["parameters"]["a"] == 2
    resolution_class = (
        "legacy-alias" if resolved.family in TREE_CANDIDATE_FAMILIES
        else "explicit-retained"
    )
    expected_resolution_class = (
        "legacy-alias" if expected_alias else "explicit-retained"
    )
    expected_family = (
        "congestion-priced-terminal-attachment"
        if expected_alias
        else requested.family
    )
    requested_tree_sha256 = _tree_sha256(requested.tree)
    resolved_tree_sha256 = _tree_sha256(resolved.tree)
    if (
        resolution_class != expected_resolution_class
        or resolved.family != expected_family
        or resolved.tree != requested.tree
        or resolved_tree_sha256 != requested_tree_sha256
        or requested.tree == schedule.trees[0]
    ):
        raise PrimaryShamManifestError(
            "role0 candidate resolution class or exact tree changed"
        )
    role1_tree_sha256 = _tree_sha256(role1_tree)
    if _tree_sha256(role1_matches[0].tree) != role1_tree_sha256:
        raise PrimaryShamManifestError("role1 exact-tree resolution changed")

    resolution = {
        "payload_words": payload_words,
        "capacity_factor": capacity_factor,
        "capacity_id": "2p" if capacity_factor == 2 else "p",
        "initial_fixed_ii": {
            "workload_sha256": workload_sha256(workload),
            "abstract_profile_sha256": abstract_profile_sha256(profile),
            "fixed_tree_sha256": fixed_tree_sha256(workload, fixed_trees),
            "initial_schedule_sha256": schedule_sha256(schedule),
            "development_scope_sha256": scope.scope_sha256,
        },
        "default_families_by_role": [
            [candidate.family for candidate in candidates]
            for candidates in default_by_role
        ],
        "augmented_families_role0": [
            candidate.family for candidate in augmented_role0
        ],
        "role0_requested_candidate_id": requested.candidate_id,
        "role0_requested_family": requested.family,
        "role0_requested_tree_sha256": requested_tree_sha256,
        "role0_resolved_family": resolved.family,
        "role0_resolved_tree_sha256": resolved_tree_sha256,
        "role0_resolution_class": resolution_class,
        "role0_expected_resolution_class": expected_resolution_class,
        "role0_resolved_by_exact_tree": True,
        "role1_requested_family": "pruned-xy",
        "role1_requested_tree_sha256": role1_tree_sha256,
        "role1_resolved_family": role1_matches[0].family,
        "role1_resolved_tree_sha256": _tree_sha256(role1_matches[0].tree),
        "role1_resolved_by_exact_tree": True,
        "fixed_tree_ii_reconstruction_used": True,
        "joint_optimizer_invoked": False,
        "joint_optimizer_outcomes_observed": False,
    }
    return {
        **resolution,
        "resolution_sha256": sha256_record(resolution),
    }

def build_manifest() -> dict[str, object]:
    source_snapshot = _snapshot_semantic_sources()
    source_closure = _source_closure_record(source_snapshot)
    contract, base, geometry_search, receipt, geometry_by_id = _load_inputs(
        source_snapshot
    )
    all_members, _core_members = base._registry_members()
    core_ids = set(contract.CONFIRMATORY_CORE_IDS)
    bindings = _portfolio_source_bindings(
        registry_sha256=contract.REGISTRY_SHA256,
        source_closure_sha256=source_closure["closure_sha256"],
    )

    live_geometries = []
    for member in all_members:
        geometry = geometry_by_id[member["member_id"]]
        reconstructed = geometry_search._member_record(member)
        if reconstructed != geometry:
            raise PrimaryShamManifestError(
                "live geometry reconstruction differs from pinned receipt"
            )
        live_geometries.append(geometry)

    feasible_geometry = [
        record
        for record in live_geometries
        if record["fixed_endpoint_status"] == "feasible"
    ]
    infeasible_geometry = [
        record
        for record in live_geometries
        if record["fixed_endpoint_status"] == "infeasible"
    ]
    if (
        len(feasible_geometry) != 70
        or len(infeasible_geometry) != 42
        or any(record["parameters"]["c"] < 2 for record in feasible_geometry)
        or any(record["parameters"]["c"] != 1 for record in infeasible_geometry)
    ):
        raise PrimaryShamManifestError("c>=2/c=1 disposition changed")

    registry_ordinal = {
        member["member_id"]: index
        for index, member in enumerate(all_members, start=1)
    }
    member_by_id = {member["member_id"]: member for member in all_members}
    exclusion_records = []
    relocation_status_counts: dict[str, int] = {}
    for geometry in infeasible_geometry:
        member_id = geometry["member_id"]
        parameters = geometry["parameters"]
        a = parameters["a"]
        impossibility = geometry["impossibility"]
        sensitivity = geometry["same_mesh_relocated_endpoint_sensitivity"]
        if (
            impossibility["condition"] != "c=1"
            or impossibility["target_AA_overlap"] != a
            or impossibility["forced_AA_overlap"] != a + 1
            or sensitivity["role1_direction_counts_match_main"] is not False
            or sensitivity["selected_as_genuine_matched_sham"] is not False
        ):
            raise PrimaryShamManifestError("c=1 impossibility witness changed")
        status = sensitivity["status"]
        expected_status = (
            "infeasible-even-with-any-same-mesh-shortest-endpoints"
            if parameters == {"a": 1, "b": 1, "c": 1}
            else "structurally-feasible-but-direction-mismatched"
        )
        if status != expected_status:
            raise PrimaryShamManifestError(
                "c=1 relocation sensitivity disposition changed"
            )
        relocation_status_counts[status] = (
            relocation_status_counts.get(status, 0) + 1
        )
        exclusion_records.append(
            {
                "registry_ordinal": registry_ordinal[member_id],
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
                "impossibility_sha256": sha256_record(impossibility),
                "same_mesh_relocated_endpoint_sensitivity": sensitivity,
                "same_mesh_relocated_endpoint_sensitivity_sha256": (
                    sha256_record(sensitivity)
                ),
                "geometry_record_sha256": sha256_record(geometry),
            }
        )

    expected_excluded_ids = tuple(
        member["member_id"]
        for member in all_members
        if member["parameters"]["c"] == 1
    )
    observed_excluded_ids = tuple(
        record["member_id"] for record in exclusion_records
    )
    if (
        observed_excluded_ids != expected_excluded_ids
        or sum(
            record["confirmatory_core_member"]
            for record in exclusion_records
        )
        != 12
        or relocation_status_counts
        != {
            "infeasible-even-with-any-same-mesh-shortest-endpoints": 1,
            "structurally-feasible-but-direction-mismatched": 41,
        }
    ):
        raise PrimaryShamManifestError(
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
    for geometry in feasible_geometry:
        member_id = geometry["member_id"]
        member = member_by_id.get(member_id)
        if member is None or member["parameters"] != geometry["parameters"]:
            raise PrimaryShamManifestError(
                "geometry member differs from registered family"
            )
        parameters = geometry["parameters"]
        a = parameters["a"]
        if geometry["directed_overlap_signature"] != [a, 0, 0, a]:
            raise PrimaryShamManifestError("sham overlap signature changed")
        if member_id in core_ids:
            core_count += 1
        role0_tree = _geometry_tree(member, geometry, role=0, path_id="A0")
        role1_tree = _geometry_tree(member, geometry, role=1, path_id="A1")
        if role1_tree != base.state_trees(member, "AA")[1]:
            raise PrimaryShamManifestError(
                "role1 A1 differs from registered AA"
            )
        expected_resolution_class = (
            "legacy-alias" if a == 2 else "explicit-retained"
        )

        payload_records = []
        for payload_words in PAYLOAD_WORDS:
            workload = base.build_workload(member, payload_words)
            workload_digest = workload_sha256(workload)
            workload_digests.add(workload_digest)
            portfolio = A2ExplicitCandidatePortfolio(
                portfolio_id=(
                    f"experiment017-primary-sham-{member_id}-"
                    f"p{payload_words}"
                ),
                workload_sha256=workload_digest,
                entries=(
                    A2ExplicitTreeCandidateSpec(
                        candidate_id=(
                            "primary-sham-role0-"
                            f"a{parameters['a']:02d}-"
                            f"b{parameters['b']:02d}-"
                            f"c{parameters['c']:02d}"
                        ),
                        tree=role0_tree,
                    ),
                ),
                source_bindings=bindings,
            )
            portfolio_digest = explicit_candidate_portfolio_sha256(portfolio)
            portfolio_digests.add(portfolio_digest)
            resolutions = [
                _candidate_resolution(
                    base,
                    member,
                    payload_words=payload_words,
                    capacity_factor=capacity_factor,
                    portfolio=portfolio,
                    role1_tree=role1_tree,
                )
                for capacity_factor in CAPACITY_FACTORS
            ]
            for resolution in resolutions:
                resolution_class = resolution["role0_resolution_class"]
                if resolution_class != expected_resolution_class:
                    raise PrimaryShamManifestError(
                        "resolution class changed across fixed strata"
                    )
                key = (payload_words, resolution["capacity_factor"])
                stratum_ids[key][resolution_class].append(member_id)
            payload_records.append(
                {
                    "payload_words": payload_words,
                    "workload_sha256": workload_digest,
                    "portfolio": explicit_candidate_portfolio_record(portfolio),
                    "portfolio_sha256": portfolio_digest,
                    "optimizer_arms": _optimizer_arm_records(portfolio),
                    "initial_candidate_resolutions": resolutions,
                }
            )
        member_record = {
            "registry_ordinal": registry_ordinal[member_id],
            "member_id": member_id,
            "parameters": dict(parameters),
            "confirmatory_core_member": member_id in core_ids,
            "geometry_record_sha256": sha256_record(geometry),
            "directed_overlap_signature": list(
                geometry["directed_overlap_signature"]
            ),
            "expected_resolution_class": expected_resolution_class,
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
        member_records.append(member_record)

    expected_admitted_ids = tuple(
        member["member_id"]
        for member in all_members
        if member["parameters"]["c"] >= 2
    )
    observed_admitted_ids = tuple(
        record["member_id"] for record in member_records
    )
    expected_alias_ids = tuple(
        record["member_id"]
        for record in member_records
        if record["parameters"]["a"] == 2
    )
    expected_explicit_ids = tuple(
        record["member_id"]
        for record in member_records
        if record["parameters"]["a"] != 2
    )
    if (
        observed_admitted_ids != expected_admitted_ids
        or len(expected_alias_ids) != 20
        or len(expected_explicit_ids) != 50
        or core_count != 24
        or len(portfolio_digests) != 140
        or len(workload_digests) != 140
    ):
        raise PrimaryShamManifestError(
            "admitted identity or workload/portfolio reconciliation changed"
        )

    stratum_summary = {}
    alias_set_sha256 = sha256_record(list(expected_alias_ids))
    explicit_set_sha256 = sha256_record(list(expected_explicit_ids))
    for payload_words in PAYLOAD_WORDS:
        for capacity_factor in CAPACITY_FACTORS:
            key = (payload_words, capacity_factor)
            alias_ids = tuple(stratum_ids[key]["legacy-alias"])
            explicit_ids = tuple(stratum_ids[key]["explicit-retained"])
            if (
                alias_ids != expected_alias_ids
                or explicit_ids != expected_explicit_ids
            ):
                raise PrimaryShamManifestError(
                    "per-stratum alias identity set changed"
                )
            stratum_id = (
                f"payload-{payload_words}-capacity-"
                f"{'2p' if capacity_factor == 2 else 'p'}"
            )
            stratum_summary[stratum_id] = {
                "payload_words": payload_words,
                "capacity_factor": capacity_factor,
                "capacity_id": "2p" if capacity_factor == 2 else "p",
                "legacy_alias_count": len(alias_ids),
                "explicit_retained_count": len(explicit_ids),
                "legacy_alias_member_ids_sha256": alias_set_sha256,
                "explicit_retained_member_ids_sha256": explicit_set_sha256,
            }

    source_closure_sha256 = source_closure["closure_sha256"]
    manifest = {
        "schema": SCHEMA,
        "version": VERSION,
        "manifest_id": MANIFEST_ID,
        "status": "pre-execution-preregistration",
        "source_closure": source_closure,
        "registered_source": {
            "registry_id": contract.REGISTRY["registry_id"],
            "registry_sha256": contract.REGISTRY_SHA256,
            "geometry_receipt_file_sha256": (
                GEOMETRY_RECEIPT_FILE_SHA256
            ),
            "geometry_receipt_inner_sha256": (
                GEOMETRY_RECEIPT_INNER_SHA256
            ),
            "semantic_source_closure_sha256": source_closure_sha256,
        },
        "fixed_design": {
            "initial_fixed_tree_state": "II",
            "admitted_c_values": [2, 3, 4, 5, 6],
            "excluded_c_values": [1],
            "payload_words": list(PAYLOAD_WORDS),
            "capacity_factors": list(CAPACITY_FACTORS),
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
            "legacy_alias_member_ids": list(expected_alias_ids),
            "legacy_alias_member_ids_sha256": alias_set_sha256,
            "explicit_retained_member_ids": list(expected_explicit_ids),
            "explicit_retained_member_ids_sha256": explicit_set_sha256,
        },
        "exclusion_records": exclusion_records,
        "exclusion_records_sha256": sha256_record(exclusion_records),
        "summary": {
            "registered_parent_count": 112,
            "admitted_parent_count": len(member_records),
            "excluded_c1_parent_count": len(exclusion_records),
            "admitted_core_parent_count": core_count,
            "excluded_core_parent_count": 12,
            "payload_bound_portfolio_count": len(portfolio_digests),
            "unique_workload_count": len(workload_digests),
            "initial_resolution_cell_count": (
                len(member_records)
                * len(PAYLOAD_WORDS)
                * len(CAPACITY_FACTORS)
            ),
            "resolution_strata": stratum_summary,
            "c1_relocation_status_counts": relocation_status_counts,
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
    _assert_source_snapshot_unchanged(source_snapshot)
    return {
        "manifest": manifest,
        "manifest_sha256": sha256_record(manifest),
        "manifest_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-manifest-field-v1"
        ),
    }

def _write_no_clobber(path: Path, data: bytes) -> None:
    if not isinstance(path, Path):
        raise PrimaryShamManifestError("output must be a pathlib.Path")
    parent = path.parent.resolve(strict=True)
    target = parent / path.name
    if target.exists() or target.is_symlink():
        raise PrimaryShamManifestError("output already exists")
    stage: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=parent,
            prefix=f".{path.name}.",
            suffix=".stage",
            delete=False,
        ) as handle:
            stage = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(stage, target)
        if os.name == "posix":
            directory_fd = os.open(
                parent,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
            )
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    except Exception as error:
        raise PrimaryShamManifestError(
            f"manifest publication failed: {error}"
        ) from error
    finally:
        if stage is not None and stage.exists():
            stage.unlink()


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Build the outcome-free Experiment017 primary-sham portfolio "
            "manifest."
        )
    )
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    envelope = build_manifest()
    data = canonical_json_bytes(envelope) + b"\n"
    _write_no_clobber(arguments.output, data)
    print(
        json.dumps(
            {
                "status": "pass",
                "manifest_sha256": envelope["manifest_sha256"],
                "file_sha256": sha256_bytes(data),
                "admitted_parent_count": envelope["manifest"]["summary"][
                    "admitted_parent_count"
                ],
                "joint_optimizer_invoked": False,
                "evidence_eligible": False,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
