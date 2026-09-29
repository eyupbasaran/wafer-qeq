from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import sys
import threading
from types import ModuleType
from typing import Any, Iterator

import pytest


ROOT = Path(__file__).resolve().parents[1]
BUILDER_PATH = (
    ROOT / "tools" / "build_experiment017_primary_sham_portfolio_manifest.py"
)


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BUILDER = _load("experiment017_primary_sham_manifest_test", BUILDER_PATH)


@pytest.fixture(scope="module")
def manifest_envelope() -> dict[str, Any]:
    return BUILDER.build_manifest()


def _walk_keys(
    value: object,
) -> Iterator[tuple[str, object]]:
    if isinstance(value, dict):
        for key, child in value.items():
            yield key, child
            yield from _walk_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_keys(child)


def test_exact_partition_and_four_stratum_resolution_sets(
    manifest_envelope: dict[str, Any],
) -> None:
    manifest = manifest_envelope["manifest"]
    members = manifest["member_records"]
    exclusions = manifest["exclusion_records"]
    geometry_outer = json.loads(
        BUILDER.GEOMETRY_RECEIPT_PATH.read_text(encoding="utf-8")
    )
    registry_records = geometry_outer["receipt"]["member_records"]
    assert [record["member_id"] for record in members] == [
        record["member_id"]
        for record in registry_records
        if record["parameters"]["c"] >= 2
    ]
    assert [record["member_id"] for record in exclusions] == [
        record["member_id"]
        for record in registry_records
        if record["parameters"]["c"] == 1
    ]

    identity_sets = manifest["resolution_identity_sets"]
    alias_ids = identity_sets["legacy_alias_member_ids"]
    explicit_ids = identity_sets["explicit_retained_member_ids"]
    assert alias_ids == [
        record["member_id"]
        for record in members
        if record["parameters"]["a"] == 2
    ]
    assert explicit_ids == [
        record["member_id"]
        for record in members
        if record["parameters"]["a"] != 2
    ]
    assert (len(alias_ids), len(explicit_ids)) == (20, 50)

    observed = {
        (payload, capacity): defaultdict(list)
        for payload in (1, 2)
        for capacity in (1, 2)
    }
    for member in members:
        expected_class = (
            "legacy-alias"
            if member["parameters"]["a"] == 2
            else "explicit-retained"
        )
        for payload_record in member["payload_records"]:
            for resolution in payload_record["initial_candidate_resolutions"]:
                assert resolution["role0_resolution_class"] == expected_class
                assert resolution["role0_resolved_tree_sha256"] == (
                    resolution["role0_requested_tree_sha256"]
                )
                assert resolution["role1_resolved_family"] == "pruned-xy"
                if expected_class == "legacy-alias":
                    assert resolution["role0_resolved_family"] == (
                        "congestion-priced-terminal-attachment"
                    )
                else:
                    assert resolution["role0_resolved_family"] == (
                        resolution["role0_requested_family"]
                    )
                key = (
                    payload_record["payload_words"],
                    resolution["capacity_factor"],
                )
                observed[key][expected_class].append(member["member_id"])

    for cells in observed.values():
        assert cells["legacy-alias"] == alias_ids
        assert cells["explicit-retained"] == explicit_ids
    assert manifest["summary"]["c1_relocation_status_counts"] == {
        "infeasible-even-with-any-same-mesh-shortest-endpoints": 1,
        "structurally-feasible-but-direction-mismatched": 41,
    }


def test_all_nested_hashes_and_source_bindings_reconcile(
    manifest_envelope: dict[str, Any],
) -> None:
    manifest = manifest_envelope["manifest"]
    closure = manifest["source_closure"]
    assert closure["file_count"] == len(closure["files"])
    assert closure["closure_sha256"] == BUILDER.sha256_record(
        closure["files"]
    )
    assert manifest["exclusion_records_sha256"] == BUILDER.sha256_record(
        manifest["exclusion_records"]
    )
    portfolio_digests = set()
    workload_digests = set()
    for member in manifest["member_records"]:
        for role in ("role0_A0", "role1_A1"):
            assert member[role]["tree_sha256"] == BUILDER.sha256_record(
                member[role]["tree"]
            )
        for payload in member["payload_records"]:
            workload_digests.add(payload["workload_sha256"])
            portfolio_digests.add(payload["portfolio_sha256"])
            assert payload["portfolio_sha256"] == BUILDER.sha256_record(
                payload["portfolio"]
            )
            bindings = payload["portfolio"]["source_bindings"]
            assert [item["name"] for item in bindings] == [
                "geometry-receipt-file",
                "geometry-receipt-inner",
                "rectilinear-registry",
                "semantic-source-closure",
            ]
            assert bindings[-1]["sha256"] == closure["closure_sha256"]
            for arm in payload["optimizer_arms"]:
                assert arm["candidate_neighborhood_sha256"] == (
                    BUILDER.sha256_record(arm["candidate_neighborhood"])
                )
            for resolution in payload["initial_candidate_resolutions"]:
                record = dict(resolution)
                digest = record.pop("resolution_sha256")
                assert digest == BUILDER.sha256_record(record)
    assert len(portfolio_digests) == len(workload_digests) == 140
    assert manifest_envelope["manifest_sha256"] == BUILDER.sha256_record(
        manifest
    )


def test_joint_optimizer_and_fixed_tree_objectives_are_never_observed(
    manifest_envelope: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import waferqeq_compiler.a2_joint_optimizer as optimizer

    def bomb(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("joint optimizer outcome API was called")

    for name in (
        "optimize_development_joint_tree_pack_epoch",
        "certify_development_joint_result",
        "a2_joint_result_record",
        "a2_joint_result_sha256",
    ):
        monkeypatch.setattr(optimizer, name, bomb)

    real_solve = BUILDER.solve_fixed_tree_lexicographic_exhaustive
    solve_count = 0

    class InitialScheduleOnly:
        def __init__(self, result: object) -> None:
            self._result = result

        def __getattr__(self, name: str) -> object:
            if name in {"status", "schedule", "verification"}:
                return getattr(self._result, name)
            raise AssertionError(f"fixed-tree outcome field was read: {name}")

    def guarded_solve(*args: object, **kwargs: object) -> object:
        nonlocal solve_count
        solve_count += 1
        return InitialScheduleOnly(real_solve(*args, **kwargs))

    monkeypatch.setattr(
        BUILDER,
        "solve_fixed_tree_lexicographic_exhaustive",
        guarded_solve,
    )
    rebuilt = BUILDER.build_manifest()
    assert solve_count == 280
    assert BUILDER.canonical_json_bytes(rebuilt) == (
        BUILDER.canonical_json_bytes(manifest_envelope)
    )


def test_manifest_has_no_optimizer_or_performance_outcomes(
    manifest_envelope: dict[str, Any],
) -> None:
    forbidden = {
        "optimizer_result",
        "optimizer_outcome",
        "selected_candidate",
        "accepted_candidate",
        "candidate_trials",
        "candidate_solve_count",
        "descent_steps",
        "objective_vector",
        "final_schedule",
        "cycles",
        "runtime",
        "latency",
        "throughput",
        "speedup",
        "performance",
    }
    assert not {
        key for key, _value in _walk_keys(manifest_envelope) if key in forbidden
    }
    boundary = manifest_envelope["manifest"]["claim_boundary"]
    assert boundary["joint_optimizer_invoked"] is False
    assert boundary["joint_optimizer_outcomes_observed"] is False
    assert boundary["fixed_tree_solver_objectives_recorded"] is False
    assert boundary["evidence_eligible"] is False


def test_source_snapshot_membership_and_publication_race_fail_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot = BUILDER._snapshot_semantic_sources()
    original_paths = BUILDER._semantic_source_paths()
    monkeypatch.setattr(
        BUILDER,
        "_semantic_source_paths",
        lambda: original_paths[:-1],
    )
    with pytest.raises(
        BUILDER.PrimaryShamManifestError,
        match="closure membership",
    ):
        BUILDER._assert_source_snapshot_unchanged(snapshot)
    monkeypatch.undo()

    target = tmp_path / "manifest.json"
    barrier = threading.Barrier(2)
    real_link = BUILDER.os.link

    def synchronized_link(source: Path, destination: Path) -> None:
        barrier.wait(timeout=10)
        real_link(source, destination)

    monkeypatch.setattr(BUILDER.os, "link", synchronized_link)

    def publish(payload: bytes) -> tuple[str, bytes]:
        try:
            BUILDER._write_no_clobber(target, payload)
        except BUILDER.PrimaryShamManifestError:
            return "lost", payload
        return "won", payload

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(publish, (b"a", b"b")))
    winners = [payload for status, payload in outcomes if status == "won"]
    assert len(winners) == 1
    assert target.read_bytes() == winners[0]
