from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/chemistry-acquisition-qualification-v1.json"
SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
EXPECTED_CANDIDATE_PROVENANCE_SHA256 = (
    "ea3aa95a9417491effbfbba2535cc5b1e505fef521277238c53ea068a4d5cf70"
)
EXPECTED_ASSET_PATHS_BY_SYSTEM = {
    "cho-hydrocarbon-oxidation": {
        "examples/reaxff/CHO/ffield.reax.cho",
        "examples/reaxff/CHO/param.qeq",
        "examples/reaxff/CHO/data.CHO",
        "examples/reaxff/CHO/in.CHO",
        "examples/reaxff/CHO/lmp_control",
    },
    "bulk-water-qeq": {
        "examples/reaxff/water/qeq_ff.water",
        "examples/reaxff/water/data.water",
        "examples/reaxff/water/in.water.qeq",
    },
    "znoh-aqueous-oxide": {
        "examples/reaxff/ZnOH2/ffield.reax.ZnOH",
        "examples/reaxff/ZnOH2/param.qeq",
        "examples/reaxff/ZnOH2/data.ZnOH2",
        "examples/reaxff/ZnOH2/in.ZnOH2",
        "examples/reaxff/ZnOH2/lmp_control",
    },
    "rdx-energetic": {
        "examples/reaxff/RDX/ffield.reax.rdx",
        "examples/reaxff/RDX/param.qeq",
        "examples/reaxff/RDX/data.RDX",
        "examples/reaxff/RDX/in.RDX",
        "examples/reaxff/RDX/lmp_control",
    },
    "feoh-aqueous-oxide-alternate": {
        "examples/reaxff/FeOH3/ffield.reax.Fe_O_C_H",
        "examples/reaxff/FeOH3/param.qeq",
        "examples/reaxff/FeOH3/data.FeOH3",
        "examples/reaxff/FeOH3/in.FeOH3",
    },
    "hns-energetic-alternate": {
        "examples/reaxff/HNS/ffield.reax.hns",
        "examples/reaxff/HNS/data.hns-equil",
        "examples/reaxff/HNS/in.reaxff.hns",
    },
}
EXPECTED_APPLICABILITY_SOURCE_PATH_BY_SYSTEM = {
    "cho-hydrocarbon-oxidation": "examples/reaxff/CHO/README",
    "bulk-water-qeq": "examples/reaxff/water/in.water.qeq",
    "znoh-aqueous-oxide": "examples/reaxff/ZnOH2/README",
    "rdx-energetic": "examples/reaxff/RDX/README",
    "feoh-aqueous-oxide-alternate": "examples/reaxff/FeOH3/README",
    "hns-energetic-alternate": "examples/reaxff/HNS/README.txt",
}


def _load() -> dict[str, object]:
    value = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return value


def test_manifest_is_plan_only_and_acquisition_fails_closed() -> None:
    manifest = _load()
    assert manifest["schema"] == "waferqeq.chemistry-acquisition-qualification"
    assert manifest["schema_version"] == 1
    assert manifest["as_of_utc"] == "2026-07-27"
    assert manifest["state"] == "plan-only-no-payload-acquisition-authorized"

    policy = manifest["policy"]
    assert isinstance(policy, dict)
    assert policy["payloads_downloaded_by_this_plan"] is False
    assert policy["payload_acquisition_enabled"] is False
    assert policy["hash_algorithm"] == "sha256"
    assert len(policy["unlock_requirements"]) >= 5

    release = manifest["frozen_upstream_release"]
    assert isinstance(release, dict)
    assert release["tag"] == "stable_22Jul2025_update4"
    assert release["commit_sha1"] == ("611ca3b7f8525ba802373b04f9e3d632d515f7e3")
    assert release["tag_signature_verified_by_github"] is True
    assert release["item_level_license_conclusion"] == "unresolved"
    assert release["annotated_tag_sha1"] == "086c08949663fa58f7caa49020aa680b52f3d1e8"

    license_record = release["repository_license"]
    assert license_record["spdx_expression"] == "GPL-2.0-only"
    assert license_record["bytes"] == 17712
    assert license_record["git_blob_sha1"] == "202b8cd796b992878c21245f7b80a51ab54b63c6"
    assert license_record["sha256"] == (
        "be38e38d9482c2beae35408e413045b4363e0e067b0d9f31549047948637a7ed"
    )


def test_candidate_payloads_are_whitelisted_but_not_acquired() -> None:
    manifest = _load()
    systems = manifest["candidate_systems"]
    assert isinstance(systems, list)
    assert {system["cohort_role"] for system in systems} == {
        "primary",
        "qualification",
        "alternate",
    }
    assert {
        system["system_id"] for system in systems if system["cohort_role"] == "primary"
    } == {
        "cho-hydrocarbon-oxidation",
        "znoh-aqueous-oxide",
        "rdx-energetic",
    }

    phase = manifest["phase_state"]
    assert phase["state"] == "blocked-pre-acquisition"
    assert phase["cohort_eligible"] is False
    assert phase["eligible_candidate_system_count"] == 0
    assert {
        system_id: set(paths)
        for system_id, paths in phase["required_asset_paths_by_system"].items()
    } == EXPECTED_ASSET_PATHS_BY_SYSTEM
    seen_paths: set[str] = set()
    for system in systems:
        system_id = system["system_id"]
        assert system["status"] == "candidate-not-acquired"
        assert system["cohort_eligible"] is False
        assert system["eligibility_state"] == "blocked-unacquired-and-unreviewed"
        assert system["force_field_warning_required"] is True
        assert {asset["path"] for asset in system["assets"]} == (
            EXPECTED_ASSET_PATHS_BY_SYSTEM[system_id]
        )
        assert "source_readme_url" not in system

        receipt = system["applicability_warning_receipt"]
        assert receipt["receipt_bytes"] is None
        assert receipt["receipt_sha256"] is None
        assert receipt["scope"] is None
        assert receipt["decision"] == "unresolved"
        assert receipt["source_kind"] == (
            "simulation-input" if system_id == "bulk-water-qeq" else "upstream-readme"
        )
        assert (
            receipt["source_path"]
            == EXPECTED_APPLICABILITY_SOURCE_PATH_BY_SYSTEM[system_id]
        )
        source = urlparse(receipt["source_url"])
        assert source.scheme == "https" and source.hostname == "github.com"
        assert source.path.endswith("/" + receipt["source_path"])

        for asset in system["assets"]:
            path = asset["path"]
            pure = PurePosixPath(path)
            assert not pure.is_absolute()
            assert ".." not in pure.parts
            assert str(pure) == path
            assert path not in seen_paths
            seen_paths.add(path)

            assert asset["bytes"] > 0
            assert SHA1_RE.fullmatch(asset["git_blob_sha1"])
            assert asset["acquired_sha256"] is None
            assert asset["license_receipt"] == {
                "bytes": None,
                "sha256": None,
                "scope": None,
                "decision": "unresolved",
            }

            parsed = urlparse(asset["url"])
            assert parsed.scheme == "https"
            assert parsed.hostname == "github.com"
            assert parsed.path.startswith(
                "/lammps/lammps/blob/stable_22Jul2025_update4/"
            )
            assert parsed.path.endswith("/" + path)

    assert (
        len(seen_paths) == sum(map(len, EXPECTED_ASSET_PATHS_BY_SYSTEM.values())) == 25
    )

    candidate_provenance = [
        {
            "system_id": system["system_id"],
            "assets": [
                {
                    key: asset[key]
                    for key in (
                        "path",
                        "url",
                        "bytes",
                        "git_blob_sha1",
                        "acquired_sha256",
                    )
                }
                for asset in system["assets"]
            ],
        }
        for system in systems
    ]
    canonical = json.dumps(
        candidate_provenance, sort_keys=True, separators=(",", ":")
    ).encode()
    assert hashlib.sha256(canonical).hexdigest() == EXPECTED_CANDIDATE_PROVENANCE_SHA256


def test_openkim_is_metadata_only_until_item_license_is_resolved() -> None:
    manifest = _load()
    references = manifest["metadata_only_cross_references"]
    assert len(references) == 4
    for reference in references:
        parsed = urlparse(reference["url"])
        assert parsed.scheme == "https"
        assert parsed.hostname == "openkim.org"
        assert reference["license_file_present_in_official_file_list"] is False
        assert reference["payload_use"] == (
            "prohibited-until-item-level-license-resolved"
        )
        assert reference["doi"].startswith("10.25950/")


def test_historical_local_artifacts_cannot_enter_the_new_cohort() -> None:
    manifest = _load()
    inventory = manifest["current_repository_inventory"]
    assert {item["artifact_id"] for item in inventory} == {
        "local-cho17-trajectory-v1",
        "local-cho105-exact-v1",
        "local-gate-e-campaign-v4",
    }
    for item in inventory:
        assert item["new_cohort_eligibility"] == "ineligible"
        assert item["reason"]
        for record in item["paths"]:
            assert record["bytes"] >= 0
            assert SHA256_RE.fullmatch(record["sha256"])

    gate_e = next(
        item for item in inventory if item["artifact_id"] == "local-gate-e-campaign-v4"
    )
    assert gate_e["license_status"] == "restricted-sdk-eula-review-required"
    cho_items = [
        item for item in inventory if item["artifact_id"].startswith("local-cho")
    ]
    assert {item["license_status"] for item in cho_items} == {
        "local-only-pending-review"
    }


def test_cohort_split_endpoints_and_nulls_are_predeclared() -> None:
    manifest = _load()
    cohort = manifest["cohort_plan"]
    assert cohort["minimum_inferential_systems"] == [
        "cho-hydrocarbon-oxidation",
        "znoh-aqueous-oxide",
        "rdx-energetic",
    ]
    assert cohort["group_count"] == (
        len(cohort["minimum_inferential_systems"])
        * cohort["sizes_per_inferential_system"]
        * cohort["independent_seeds_per_system_size"]
    )
    assert cohort["host_frame_count"] == (
        cohort["group_count"] * cohort["host_frames_per_group"]
    )
    assert cohort["device_frame_count"] == (
        cohort["group_count"] * cohort["device_frames_per_group"]
    )

    split = manifest["selection_and_split"]
    assert split["roles_by_seed_index"] == {
        "0": "development",
        "1": "development",
        "2": "validation",
        "3": "blind",
        "4": "blind",
    }
    assert len(split["leakage_guards"]) >= 4

    endpoints = manifest["correctness_endpoints"]
    assert {endpoint["endpoint_id"] for endpoint in endpoints} >= {
        "charge-conservation",
        "dual-rhs-residuals",
        "constrained-kkt",
        "charge-difference",
        "qeq-energy",
        "force-and-engine-energy-replay",
        "trajectory-observables",
    }
    assert all(endpoint["threshold"] is None for endpoint in endpoints)
    assert all("freeze" in endpoint["threshold_state"] for endpoint in endpoints)

    nulls = manifest["matched_nulls"]
    assert {null["null_id"] for null in nulls} == {
        "same-operator-random-pe-permutation",
        "same-graph-dihedral-orientation",
        "degree-payload-hop-matched-endpoint-swap",
        "within-group-temporal-order-permutation",
    }
    assert all(
        null["preserves"] and null["changes"] and null["purpose"] for null in nulls
    )


def test_upstream_smoke_configurations_cannot_bypass_chemistry_gates() -> None:
    manifest = _load()
    qualification = manifest["condition_qualification"]
    assert qualification["upstream_example_classification"] == (
        "smoke-configuration-only"
    )
    assert "105-atom" in qualification["upstream_smoke_examples"]
    assert "25-Angstrom" in qualification["upstream_smoke_examples"]
    assert qualification["production_condition_inheritance_allowed"] is False
    assert (
        "system x declared production size cell"
        in qualification["gate_evaluation_unit"]
    )
    assert qualification["minimum_inferential_evaluation_unit_count"] == 6
    assert "pass separately" in qualification["evaluation_rule"]
    units = qualification["minimum_inferential_evaluation_unit_ids"]
    assert units == [
        "cho-hydrocarbon-oxidation::S0",
        "cho-hydrocarbon-oxidation::S1",
        "znoh-aqueous-oxide::S0",
        "znoh-aqueous-oxide::S1",
        "rdx-energetic::S0",
        "rdx-energetic::S1",
    ]

    gates = qualification["required_gates"]
    assert {gate["gate_id"] for gate in gates} == {
        "chemistry-reviewed-densification",
        "ensemble-and-state-point",
        "stationarity",
        "density",
        "pressure",
        "species-and-bond-state",
        "correlation-time-and-frame-stride",
    }
    assert all(gate["state"] == "unresolved" for gate in gates)
    assert all(gate["acceptance_criteria"] is None for gate in gates)
    assert all(gate["review_decision"] == "unresolved" for gate in gates)
    assert all(gate["review_receipt_sha256"] is None for gate in gates)
    assert all(gate["evidence_sha256"] is None for gate in gates)

    ledger = qualification["per_gate_evidence_ledger_contract"]
    assert ledger["ledger_state"] == "unresolved-not-created"
    assert ledger["ledger_sha256"] is None
    assert ledger["required_row_count"] == len(units) * len(gates) == 42
    assert ledger["row_primary_key"] == ["evaluation_unit_id", "gate_id"]
    assert set(ledger["required_row_fields"]) == {
        "evaluation_unit_id",
        "gate_id",
        "state",
        "acceptance_criteria_sha256",
        "review_decision",
        "review_receipt_sha256",
        "evidence_sha256",
    }
    coverage = ledger["coverage_rule"].lower()
    for required in ("cartesian product", "42 unique", "missing", "duplicate", "extra"):
        assert required in coverage
    assert "sorted by evaluation_unit_id then gate_id" in ledger["seal_rule"]
    eligibility = ledger["eligibility_rule"].lower()
    assert "all 42 individual rows pass" in eligibility
    assert "single global gate decision" in eligibility
    restriction = qualification["claim_restriction"].lower()
    assert "aqueous" in restriction and "energetic" in restriction


def test_inferential_hierarchy_aggregates_within_group_first() -> None:
    manifest = _load()
    cohort = manifest["cohort_plan"]
    hierarchy = cohort["inferential_hierarchy"]

    assert hierarchy["chemistry_roots"] == cohort["minimum_inferential_systems"]
    assert hierarchy["chemistry_root_count"] == 3
    assert hierarchy["system_size_cells_per_root"] == 2
    assert hierarchy["system_size_cell_count"] == 6
    assert hierarchy["trajectory_groups_per_system_size_cell"] == 5
    assert hierarchy["trajectory_group_count"] == cohort["group_count"] == 30
    assert hierarchy["primary_conditional_unit"] == "whole trajectory group"
    assert "paired" in hierarchy["size_pairing"]
    assert "not independent chemistry roots" in hierarchy["size_pairing"]

    nesting = hierarchy["frame_nesting"]
    assert nesting["host_frames_per_group"] == cohort["host_frames_per_group"] == 64
    assert nesting["device_frames_per_group"] == cohort["device_frames_per_group"] == 16
    assert "subset" in nesting["device_frame_relation"]

    aggregation = " ".join(hierarchy["aggregation_order"]).lower()
    assert "within each trajectory group first" in aggregation
    prohibitions = " ".join(hierarchy["n_inflation_prohibitions"])
    assert "1,920" in prohibitions and "480" in prohibitions
    assert "device frames" in prohibitions and "S1" in prohibitions
    boundary = hierarchy["generalization_boundary"].lower()
    assert "finite" in boundary and "beyond these three roots" in boundary


def test_start_controls_are_frozen_counted_and_boundary_reset() -> None:
    manifest = _load()
    controls = manifest["selection_and_split"]["start_controls"]
    modes = {mode["start_id"]: mode for mode in controls["candidate_modes"]}
    assert set(modes) == {
        "cold-neutral",
        "previous-candidate-frame",
        "projected-extrapolated-candidate",
    }
    assert modes["cold-neutral"]["candidate_history_frames_required"] == 0
    assert "all-zero" in modes["cold-neutral"]["definition"]
    assert modes["previous-candidate-frame"]["candidate_history_frames_required"] == 1
    assert "candidate result" in modes["previous-candidate-frame"]["definition"]
    previous_definition = modes["previous-candidate-frame"]["definition"]
    assert "immediately preceding frame only" in previous_definition
    assert (
        "cold-neutral fallback" in previous_definition
        and "never scan backward" in previous_definition
    )
    assert (
        modes["projected-extrapolated-candidate"]["candidate_history_frames_required"]
        == 2
    )
    assert "sum(q)=Q" in modes["projected-extrapolated-candidate"]["definition"]
    projected_definition = modes["projected-extrapolated-candidate"]["definition"]
    assert (
        "cold-neutral fallback" in projected_definition
        and "never skip frames" in projected_definition
    )

    diagnostic = controls["diagnostic_only_mode"]
    assert diagnostic["start_id"] == "source-lammps-start"
    assert diagnostic["eligible_for_primary_correctness_or_performance"] is False
    assert diagnostic["may_feed_candidate_history"] is False
    assert "complete-state adapter" in diagnostic["definition"]

    boundary = controls["history_boundary_rule"].lower()
    assert "trajectory-group boundary" in boundary
    assert "role boundary" in boundary
    assert "s and t" in boundary
    assert controls["boundary_and_missing_history_fallback"] == "cold-neutral"

    accounting = controls["predictor_accounting"]
    assert len(accounting["required_counts"]) >= 4
    assert len(accounting["required_timing_views"]) == 2
    assert "must be counted" in accounting["performance_rule"]

    temporal = next(
        null
        for null in manifest["matched_nulls"]
        if null["null_id"] == "within-group-temporal-order-permutation"
    )
    assert temporal["per_frame_numerical_endpoints_preserved"] is False
    assert not any("numerical endpoints" in item for item in temporal["preserves"])
    assert "recompute candidate history" in temporal["history_rule"]
    assert "cannot claim per-frame endpoint preservation" in temporal["forbidden_claim"]


def test_pe_permutation_reports_floating_point_divergence() -> None:
    manifest = _load()
    pe_null = next(
        null
        for null in manifest["matched_nulls"]
        if null["null_id"] == "same-operator-random-pe-permutation"
    )
    preserves = " ".join(pe_null["preserves"]).lower()
    assert "qeq operator" in preserves
    assert "solver algorithm" in preserves
    assert "numeric precision" in preserves
    assert "solver arithmetic" not in preserves
    assert "floating-point arithmetic" not in preserves
    assert pe_null["floating_point_arithmetic_preserved"] is False

    comparison = pe_null["comparison_protocol"]
    assert {mode["mode_id"] for mode in comparison["allowed_comparison_modes"]} == {
        "canonical-reproducible-reductions",
        "identical-fixed-iteration-count",
    }
    assert "rounding" in comparison["forbidden_claim"]
    reports = " ".join(comparison["required_numerical_divergence_reports"]).lower()
    for required in ("charge", "residual", "kkt", "energy", "iteration", "stopping"):
        assert required in reports


def test_endpoint_swap_is_simple_bounded_and_multi_chain() -> None:
    manifest = _load()
    swap = next(
        null
        for null in manifest["matched_nulls"]
        if null["null_id"] == "degree-payload-hop-matched-endpoint-swap"
    )
    assert swap["chemistry_claims_allowed"] is False
    protocol = swap["construction_protocol"]
    assert "simple directed graph" in protocol["graph_invariant"]
    rejected = " ".join(protocol["rejection_conditions"]).lower()
    for required in (
        "self-loop",
        "duplicate",
        "unchanged",
        "degenerate",
        "already exists",
    ):
        assert required in rejected
    assert protocol["absolute_max_proposal_attempts_per_chain"] > 0
    assert "min(" in protocol["proposal_attempt_budget"]
    assert "fail the chain closed" in protocol["on_attempt_budget_exhaustion"]
    assert protocol["sealed_chain_count"] >= 2
    assert "sha-256" in protocol["chain_seed_derivation"].lower()
    assert "hash" in protocol["seal_rule"].lower()
    reports = " ".join(protocol["required_reports_per_chain"]).lower()
    for required in (
        "accepted-swap",
        "overlap",
        "jaccard",
        "reachable",
        "weakly",
        "strongly",
    ):
        assert required in reports


def test_schedule_controls_make_no_chemistry_claims() -> None:
    controls = _load()["schedule_controls"]
    assert {control["control_id"] for control in controls} == {
        "local-only-no-communication",
        "communication-only",
    }
    for control in controls:
        assert control["control_class"] == "schedule-attribution-only"
        assert control["chemistry_claims_allowed"] is False
        assert control["numerical_correctness_claims_allowed"] is False
        assert control["required_reports"]
