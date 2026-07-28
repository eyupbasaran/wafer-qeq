#!/usr/bin/env python3
"""Seal and verify the cycle-free Experiment 017 causal package v2.

The package is emitted only after the reviewed source tree has become the
root commit C0.  Its receipt is deliberately absent from C0 and from its own
source binding.  A retained receipt is accepted only after the verifier
independently proves that HEAD is C1 = C0 plus exactly that one receipt and
then validates the separately retained v2 GitHub anchor (C2).

This module is outcome-free.  It does not import the causal runner, optimizer,
solver, protocol builder, or either earlier package implementation.  The only
child programs it can launch are the fixed runner-v2 ``plan`` command and the
fixed external-anchor-v2 verifier.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import datetime as dt
import hashlib
from importlib.metadata import PackageNotFoundError, version as distribution_version
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import subprocess
import sys
import tempfile
from typing import Any, Final
import unicodedata
from urllib.parse import urlsplit


ROOT: Final = Path(__file__).resolve().parents[1]
VERSION: Final = 2
CONTROL_VERSION: Final = 1
DISCLOSURE_VERSION: Final = 1

MAX_JSON_BYTES: Final = 64 * 1024 * 1024
MAX_SOURCE_FILE_BYTES: Final = 512 * 1024 * 1024
MAX_TOTAL_SOURCE_BYTES: Final = 2 * 1024 * 1024 * 1024
MAX_GIT_STDOUT_BYTES: Final = 512 * 1024 * 1024
MAX_GIT_STDERR_BYTES: Final = 64 * 1024
MAX_PLAN_STDERR_BYTES: Final = 64 * 1024
MAX_ANCHOR_STDOUT_BYTES: Final = 1024 * 1024
MAX_SCAN_FILES: Final = 10_000
MAX_SCAN_ENTRIES: Final = 100_000
MAX_SCAN_BYTES: Final = 512 * 1024 * 1024
MAX_PATH_BYTES: Final = 4096
MAX_JSON_DEPTH: Final = 96
MAX_JSON_NODES: Final = 4_000_000
MAX_INTEGER_DIGITS: Final = 32
GIT_TIMEOUT_SECONDS: Final = 60
PLAN_TIMEOUT_SECONDS: Final = 600
ANCHOR_TIMEOUT_SECONDS: Final = 600

RECEIPT_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-seal"
)
VERIFICATION_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-verification"
)
SOURCE_BINDING_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-source-binding"
)
MINT_CENSUS_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-mint-outcome-census"
)
PROTOCOL_SCHEMA: Final = "waferqeq.experiment017-primary-sham-causal-followup-protocol"
PROTOCOL_RECEIPT_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-followup-verification"
)
PREFLIGHT_SCHEMA: Final = (
    "waferqeq.experiment017-masked-execution-outcome-blind-preflight"
)
POLICY_SCHEMA: Final = "waferqeq.git-staging-allowlist-policy"
CLOSURE_SCHEMA: Final = "waferqeq.required-source-closures"
SOURCE_BOUNDARY_SCHEMA: Final = (
    "waferqeq.experiment017-source-release-boundary-verification"
)
SOURCE_INVENTORY_SCHEMA: Final = "waferqeq.experiment017-g0-source-inventory"
SOURCE_BOUNDARY_RELEASE_SCOPE: Final = "whole-repository-source-only"
SOURCE_INVENTORY_SHA256_SCOPE: Final = (
    "sha256-of-exact-canonical-g0-source-inventory-bytes-v1"
)
RUNNER_PLAN_SHA256_SCOPE: Final = (
    "sha256-of-exact-canonical-causal-runner-plan-bytes-v2"
)
SOURCE_BOUNDARY_CLAIM: Final = (
    "technical-source-boundary-verification-only;"
    "not-a-legal-clearance-owner-release-decision-or-scientific-result"
)
MANDATORY_PROTOCOL_BUILDER_PATH: Final = (
    "tools/build_experiment017_primary_sham_causal_followup_protocol_v2.py"
)
MANDATORY_HISTORICAL_PRESERVATION_PATHS: Final = (
    "tests/test_experiment017_causal_execution_package_v1.py",
    "tools/verify_experiment017_causal_execution_package_v1.py",
)
MANDATORY_CUSTODY_TOOL_PATHS: Final = (
    "tools/audit_git_staging_allowlist_v1.py",
    "tools/build_experiment017_g0_source_controls_v1.py",
    "tools/verify_experiment017_source_release_boundary_v1.py",
)
MANDATORY_CUSTODY_TEST_PATHS: Final = (
    "tests/test_experiment017_g0_source_controls_v1.py",
    "tests/test_experiment017_source_release_boundary_v1.py",
    "tests/test_git_staging_allowlist_v1.py",
)
MANDATORY_PACKAGE_MARKER_PATHS: Final = ("tests/__init__.py", "tools/__init__.py")
MANDATORY_RUNNER_PLAN_PATH: Final = (
    "provenance/g0/experiment017-causal-runner-plan-v2-linux.json"
)
MANDATORY_VALIDATION_LOCK_PATH: Final = "requirements/linux-py311-dev-formal.txt"
MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS: Final[Mapping[str, frozenset[str]]] = {
    ".gitattributes": frozenset({"source-custody-support"}),
    MANDATORY_PROTOCOL_BUILDER_PATH: frozenset(
        {"source-custody-support", "source-custody-tool"}
    ),
    MANDATORY_RUNNER_PLAN_PATH: frozenset({"source-custody-evidence"}),
    MANDATORY_VALIDATION_LOCK_PATH: frozenset({"build-metadata"}),
    **{
        path: frozenset({"source-custody-tool"})
        for path in (
            *MANDATORY_CUSTODY_TOOL_PATHS,
            MANDATORY_HISTORICAL_PRESERVATION_PATHS[1],
        )
    },
    **{
        path: frozenset({"source-custody-test"})
        for path in (
            *MANDATORY_CUSTODY_TEST_PATHS,
            MANDATORY_HISTORICAL_PRESERVATION_PATHS[0],
        )
    },
    **{
        path: frozenset({"source-custody-support"})
        for path in MANDATORY_PACKAGE_MARKER_PATHS
    },
}
MANDATORY_BOUNDARY_SUPPORT_PATHS: Final = tuple(
    sorted(
        MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS,
        key=lambda item: item.encode("utf-8"),
    )
)
MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT: Final = 86
MINIMUM_BOUNDARY_FILE_COUNT: Final = 85 + len(MANDATORY_BOUNDARY_SUPPORT_PATHS)
THIRD_PARTY_PATH: Final = "THIRD_PARTY.json"
SOURCE_BOUNDARY_ALLOWED_CLASSIFICATIONS: Final = frozenset(
    {
        "build-metadata",
        "documentation",
        "functional-source",
        "project-source",
        "project-test",
        "release-metadata",
        "sealed-portfolio-evidence",
        "source-custody-evidence",
        "source-custody-support",
        "source-custody-test",
        "source-custody-tool",
        "third-party-license",
        "third-party-source",
        "workflow-source",
    }
)
THIRD_PARTY_SOURCE_CLASSIFICATIONS: Final = frozenset(
    {"third-party-license", "third-party-source"}
)
PUBLIC_RELEASE_STATES: Final = frozenset(
    {
        "approved",
        "cleared",
        "cleared-for-external-distribution",
        "source-release-approved",
    }
)
PUBLIC_LICENSE_STATUSES: Final = frozenset({"approved", "cleared", "selected"})
THIRD_PARTY_KEYS: Final = frozenset(
    {
        "audit_date_utc",
        "project_license",
        "release_blockers",
        "release_state",
        "restricted_artifacts",
        "schema",
        "schema_version",
        "source_reviews",
        "third_party_components",
    }
)
PROJECT_LICENSE_KEYS: Final = frozenset(
    {"cleared_for_external_distribution", "path", "status"}
)
THIRD_PARTY_COMPONENT_KEYS: Final = frozenset(
    {
        "files",
        "id",
        "kind",
        "release_blocking",
        "repository_policy",
        "review_status",
        "upstream",
    }
)
SOURCE_REVIEW_KEYS: Final = frozenset(
    {
        "evidence",
        "id",
        "kind",
        "local_files",
        "release_blocking",
        "required_resolution",
        "review_status",
    }
)
RELEASE_BLOCKER_KEYS: Final = frozenset({"id", "status", "summary"})
RESTRICTED_ARTIFACT_KEYS: Final = frozenset(
    {
        "availability",
        "evidence",
        "files",
        "id",
        "kind",
        "release_blocking",
        "required_resolution",
        "review_status",
    }
)
THIRD_PARTY_FILE_KEYS: Final = frozenset(
    {"bytes", "path", "presence_policy", "role", "sha256"}
)
PREREGISTRATION_CORRECTION_PATHS: Final = frozenset(
    {
        (
            "post_run_corrections/"
            "experiment017_primary_sham_preregistration_readme_v1/README.md"
        ),
        (
            "post_run_corrections/"
            "experiment017_primary_sham_preregistration_readme_v1/correction.json"
        ),
    }
)
DISCLOSURE_SCHEMA: Final = (
    "waferqeq.experiment017-campaign-a-administrative-custody-disclosure"
)
EXTERNAL_ANCHOR_VERIFICATION_SCHEMA: Final = (
    "waferqeq.experiment017-causal-external-github-anchor-verification"
)
CAUSAL_SHARD_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-followup-outcome-shard"
)

PACKAGE_STATUS: Final = "outcome-free-causal-execution-package-sealed"
VERIFICATION_STATUS: Final = "verified-causal-execution-package-source-closure"
PROTOCOL_STATUS: Final = (
    "privacy-refrozen-outcome-free-three-part-followup-design-v2-"
    "with-unchanged-scientific-plans-and-sanitized-campaign-a-"
    "administrative-custody-before-any-new-followup-outcomes"
)
PROTOCOL_RECEIPT_STATUS: Final = (
    "independently-verified-privacy-refrozen-outcome-free-three-part-protocol-v2"
)
PREFLIGHT_STATUS: Final = (
    "privacy-safe-outcome-blind-masked-execution-preflight-v2-verified"
)
MASKED_READINESS_STATUS: Final = (
    "masked-execution-preflight-v2-ready-outcomes-unobserved"
)
DISCLOSURE_STATUS: Final = (
    "sanitized-derived-disclosure-of-private-pre-freeze-administrative-history"
)
EXTERNAL_ANCHOR_VERIFICATION_STATUS: Final = (
    "verified-external-github-receipt-only-causal-package-v2"
)

RECORD_SHA256_SCOPE: Final = "sha256-of-canonical-ascii-json-of-record-field-v1"
PROTOCOL_SHA256_SCOPE: Final = "sha256-of-canonical-ascii-json-of-protocol-field-v1"
SELF_HASH_SECURITY_SCOPE: Final = "integrity-not-authenticity-v1"
CLOSURE_AUTHORITY_SHA256_SCOPE: Final = (
    "sha256-of-canonical-required-source-closure-body-without-authority-sha256-v1"
)
RUNNER_CLOSURE_SHA256_SCOPE: Final = (
    "sha256-of-canonical-causal-execution-source-files-and-runtime-environment-v2"
)

PACKAGE_RECEIPT_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_v2.json"
)
EXTERNAL_ANCHOR_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_external_anchor_v2.json"
)
PROTOCOL_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_followup_protocol_v2.json"
)
PROTOCOL_RECEIPT_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_followup_protocol_verification_v2.json"
)
PREFLIGHT_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_masked_execution_preflight_v2.json"
)
DISCLOSURE_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "campaign_a_administrative_custody_disclosure_v1.json"
)
RUNNER_RELATIVE_PATH: Final = (
    "tools/run_experiment017_primary_sham_causal_followups_v2.py"
)
ALLOWLIST_RELATIVE_PATH: Final = (
    "provenance/g0/experiment017-source-staging-allowlist-v1.txt"
)
POLICY_RELATIVE_PATH: Final = (
    "provenance/g0/experiment017-source-staging-policy-v1.json"
)
CLOSURE_MANIFEST_RELATIVE_PATH: Final = (
    "provenance/g0/experiment017-required-closures-v1.json"
)

PROTOCOL_FILE_SHA256: Final = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
PROTOCOL_SHA256: Final = (
    "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
)
PROTOCOL_RECEIPT_FILE_SHA256: Final = (
    "ab95aca4cd211906a3afae074596fd69c83cb2ad15247b7a3b0a28a74d9dd656"
)
PROTOCOL_RECEIPT_RECORD_SHA256: Final = (
    "85286f1922b740c26d5584969a85fc13ead928b9ce431a3c78e54154a9a31835"
)
DISCLOSURE_FILE_SHA256: Final = (
    "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
)
DISCLOSURE_RECORD_SHA256: Final = (
    "a2ffb33cecc1bee83629c34164f3753c537bec9c78488dcfd5dd42d57e861c86"
)
MASKED_PLAN_SHA256: Final = (
    "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
)
MASKED_GATE_IDENTITY_SHA256: Final = (
    "4633429a7cc95250c46ddbd94eaa7b90895253b748027a6d152a869e5fcc8b5c"
)

EXPECTED_RUNNER_SOURCE_FILE_COUNT: Final = 66
EXPECTED_PREFLIGHT_SOURCE_FILE_COUNT: Final = 65
RUNNER_CLOSURE_ID: Final = "causal-runner-v2"
SUPPORT_CLOSURE_ID: Final = "complete-c0-nonfunctional-support-v1"
PHASE3_CLOSURE_ID: Final = "phase3-v2"
PORTFOLIO_CLOSURE_ID: Final = "sealed-portfolio-v1"

REQUIRED_PROCESS_ENVIRONMENT: Final = {
    "BLIS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "PYTHONHASHSEED": "0",
    "VECLIB_MAXIMUM_THREADS": "1",
}
DETERMINISTIC_SOLVER_OPTIONS: Final = {
    "parallel": "off",
    "random_seed": 0,
    "threads": 1,
}
EXPECTED_HIGHS_VERSION: Final = "1.12.0"
EXPECTED_SCIPY_SOLVER_API: Final = "scipy.optimize.milp"

DESIGN_S: Final = "S-restricted-fixed-state-mechanism"
DESIGN_M: Final = "M-masked-main-vs-sham-production-causality"
DESIGN_L: Final = "L-legacy-only-candidate-augmentation-control"
DESIGN_L_NEW_SHAM: Final = "L-matched-new-sham-enabled-counterpart"
EXPECTED_DESIGNS: Final = (
    {
        "cell_count": 1120,
        "design_id": DESIGN_S,
        "execution_status": "implemented",
        "plan_sha256": (
            "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"
        ),
        "protocol_design_key": "restricted_four_state_sham",
        "verified_plan_cell_count": 1120,
    },
    {
        "cell_count": 1120,
        "design_id": DESIGN_M,
        "execution_status": (
            "implemented-source-bound-outcome-blind-preflight-required"
        ),
        "plan_sha256": MASKED_PLAN_SHA256,
        "protocol_design_key": "masked_main_vs_sham_optimizer_intervention",
        "verified_plan_cell_count": 1120,
    },
    {
        "cell_count": 560,
        "design_id": DESIGN_L,
        "execution_status": "implemented",
        "plan_sha256": (
            "1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab"
        ),
        "protocol_design_key": "legacy_main_optimizer_comparator",
        "verified_plan_cell_count": 560,
    },
    {
        "cell_count": 560,
        "design_id": DESIGN_L_NEW_SHAM,
        "execution_status": "implemented-new-execution-only",
        "plan_sha256": (
            "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
        ),
        "protocol_design_key": "legacy_main_optimizer_comparator",
        "verified_plan_cell_count": 560,
    },
)
RUNNER_CLAIM_BOUNDARY: Final = {
    "chemistry_relevance_verified": False,
    "compiler_execution_verified": False,
    "csl_generated_or_compiled": False,
    "device_ir_lowering_is_synthetic_structural_only": True,
    "device_legality_verified": False,
    "evidence_eligible": False,
    "fabric_simulator_execution_verified": False,
    "local_synthetic_development_only": True,
    "physical_wse3_execution_verified": False,
    "runtime_execution_verified": False,
    "self_hash_establishes_cryptographic_authenticity": False,
    "scientific_wall_time_or_throughput_eligible": False,
    "wse3_behavior_or_performance_claimed": False,
}
RUNNER_PAIR_CUSTODY: Final = {
    "known_prior_campaign_a_sentinel_ordinals": [0, 1, 78, 79, 146, 147, 204, 205],
    "matched_counterpart_must_be_newly_executed_under_this_exact_closure": True,
    "prior_campaign_a_shards_eligible_as_future_same_source_pairs": False,
    "prior_campaign_a_shards_read_or_reused_by_this_runner": False,
    "prior_campaign_a_wall_time_eligible": False,
}

PHASE3_COMPONENTS: Final = (
    ("campaign-driver", "tools/run_experiment017_primary_sham_causal_campaign_v2.py"),
    (
        "campaign-driver-tests",
        "tests/test_experiment017_primary_sham_causal_campaign_v2.py",
    ),
    (
        "aggregate-tool",
        "tools/aggregate_experiment017_primary_sham_causal_followups_v2.py",
    ),
    (
        "aggregate-tool-tests",
        "tests/test_experiment017_primary_sham_causal_aggregate_v2.py",
    ),
    (
        "replay-verifier",
        "tools/verify_experiment017_primary_sham_causal_replays_v2.py",
    ),
    (
        "replay-verifier-tests",
        "tests/test_experiment017_primary_sham_causal_replay_v2.py",
    ),
    (
        "causal-shard-verifier",
        "tools/verify_experiment017_primary_sham_causal_shards_v2.py",
    ),
    (
        "causal-shard-verifier-tests",
        "tests/test_experiment017_primary_sham_causal_shards_v2.py",
    ),
    (
        "restricted-fixed-state-optimality-certifier",
        "tools/certify_experiment017_restricted_fixed_state_optimality_v2.py",
    ),
    (
        "restricted-fixed-state-optimality-certifier-tests",
        "tests/test_experiment017_restricted_fixed_state_optimality_v2.py",
    ),
    (
        "external-anchor-verifier",
        "tools/verify_experiment017_causal_external_anchor_v2.py",
    ),
    (
        "external-anchor-verifier-tests",
        "tests/test_experiment017_causal_external_anchor_v2.py",
    ),
    (
        "execution-package-verifier",
        "tools/verify_experiment017_causal_execution_package_v2.py",
    ),
    (
        "execution-package-verifier-tests",
        "tests/test_experiment017_causal_execution_package_v2.py",
    ),
)

PORTFOLIO_COMPONENTS: Final = (
    (
        "sealed-portfolio-checksums",
        "evidence/experiment017-primary-sham-portfolio-20260727/ARTIFACTS.sha256",
    ),
    (
        "sealed-portfolio-commit-marker",
        "evidence/experiment017-primary-sham-portfolio-20260727/COMMIT.json",
    ),
    (
        "sealed-portfolio-readme",
        "evidence/experiment017-primary-sham-portfolio-20260727/README.md",
    ),
    (
        "sealed-portfolio-independent-verification",
        "evidence/experiment017-primary-sham-portfolio-20260727/"
        "independent-verification.json",
    ),
    (
        "sealed-portfolio-manifest",
        "evidence/experiment017-primary-sham-portfolio-20260727/"
        "primary-sham-portfolio-manifest.json",
    ),
)

OUTCOME_SCAN_ROOTS: Final = (
    "experiments/017_a2_critical_pair_development",
    "evidence/experiment017-primary-sham-causal-outcomes",
)
OUTCOME_SCHEMA_SCAN_ROOTS: Final = (
    "evidence/experiment017-primary-sham-causal-outcomes",
)
CAUSAL_OUTCOME_BASENAME_PATTERN: Final = re.compile(
    r"(?:s-restricted-fixed-state|m-masked-main-vs-sham|"
    r"l-legacy-only|l-matched-new-sham)-outcome-[0-9]+\.json\Z"
)
PACKAGE_RECORD_KEYS: Final = frozenset(
    {
        "c0_source_commit",
        "campaign_a_administrative_custody_disclosure",
        "checks",
        "claim_boundary",
        "designs",
        "deterministic_runtime_environment",
        "execution_census",
        "mint_time_causal_outcome_census",
        "package_source_binding",
        "protocol",
        "protocol_m_preflight_receipt",
        "protocol_verification_receipt",
        "runner",
        "schema",
        "self_hash_security_scope",
        "source_custody",
        "status",
        "version",
    }
)
C0_BINDING_KEYS: Final = frozenset(
    {"commit_oid", "tree_oid", "git_object_format", "parent_count", "root_commit"}
)
SOURCE_CUSTODY_KEYS: Final = frozenset(
    {
        "allowlist",
        "policy",
        "required_closure_manifest",
        "closures",
        "source_tree_path_count",
        "source_release_boundary",
    }
)
SOURCE_BOUNDARY_KEYS: Final = frozenset(
    {
        "claim_boundary",
        "classification_counts",
        "file_count",
        "functional_file_count",
        "inventory_sha256",
        "inventory_sha256_scope",
        "legal_clearance_claimed",
        "mandatory_support_paths",
        "minimum_boundary_file_count",
        "minimum_scientific_dependency_file_count",
        "protocol_builder_is_nonfunctional_support",
        "public_release_policy_satisfied",
        "release_scope",
        "runner_plan_sha256",
        "runner_plan_sha256_scope",
        "schema",
        "status",
        "support_file_count",
        "version",
        "visibility",
    }
)
DISCLOSURE_BINDING_KEYS: Final = frozenset(
    {
        "path",
        "byte_count",
        "file_sha256",
        "record_sha256",
        "schema",
        "status",
        "version",
        "closure_ids",
    }
)
PREFLIGHT_PROJECTION_KEYS: Final = frozenset(
    {
        "file_byte_count",
        "file_sha256",
        "path",
        "record_sha256",
        "schema",
        "status",
        "version",
        "execution_census",
        "source_binding_file_count",
        "source_binding_sha256",
        "gate_identity_sha256",
        "validated_spec_template_count",
        "masked_plan_sha256",
    }
)

PACKAGE_CHECKS: Final = {
    "all_four_designs_bound_in_exact_order": True,
    "causal_runner_plan_replayed_twice_without_outcomes": True,
    "complete_c0_source_custody_bound": True,
    "deterministic_environment_bound": True,
    "mint_time_zero_causal_outcome_census_bound": True,
    "phase3_and_sealed_portfolio_sources_bound": True,
    "protocol_and_independent_receipts_bound": True,
    "protocol_m_preflight_receipt_bound": True,
    "public_source_release_boundary_bound": True,
    "receipt_excluded_from_its_own_source_binding": True,
    "runner_execution_source_closure_bound": True,
    "three_functional_closures_are_exact_and_disjoint": True,
}
VERIFICATION_CHECKS: Final = {
    "canonical_receipt_authenticated": True,
    "deterministic_environment_bound": True,
    "external_github_anchor_verified": True,
    "mint_time_zero_outcome_census_authenticated": True,
    "phase3_sources_match": True,
    "protocol_and_protocol_m_receipts_match": True,
    "public_source_release_boundary_reverified": True,
    "receipt_self_hash_cycle_absent": True,
    "runner_dry_plan_byte_stable": True,
    "runner_execution_source_closure_match": True,
    "complete_c0_source_custody_verified": True,
    "receipt_only_c1_transition_verified": True,
}
EXTERNAL_ANCHOR_CHECKS: Final = {
    "anchor_end_reread_match": True,
    "anchor_record_recomputed": True,
    "c0_c1_source_chain_reverified": True,
    "github_ref_resolved_twice": True,
    "package_and_source_end_rereads_match": True,
}

OBJECT_FORMAT_LENGTHS: Final = {"sha1": 40, "sha256": 64}
GIT_MODES: Final = frozenset({"100644", "100755"})
READ_ONLY_GIT_SUBCOMMANDS: Final = frozenset({"cat-file", "ls-tree", "rev-parse"})
TAG_PREFIX: Final = "refs/tags/waferqeq-experiment017-causal-package-v2-"
SHA256_PATTERN: Final = re.compile(r"[0-9a-f]{64}\Z")
OID_PATTERN: Final = re.compile(r"[0-9a-f]+\Z")
SLUG_PATTERN: Final = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
REPOSITORY_TARGET_PATTERN: Final = re.compile(
    r"(?:https://github\.com/)?"
    r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/"
    r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}(?:\.git)?\Z"
)
GITHUB_COMPONENT_PATTERN: Final = re.compile(r"[A-Za-z0-9_.-]+\Z")
CONTROL_CHARACTER_PATTERN: Final = re.compile(r"[\x00-\x1f\x7f]")
WINDOWS_FORBIDDEN_PATTERN: Final = re.compile(r'[:*?"<>|]')
WINDOWS_RESERVED: Final = frozenset(
    {
        "aux",
        "clock$",
        "con",
        "nul",
        "prn",
        *(f"com{number}" for number in range(1, 10)),
        *(f"lpt{number}" for number in range(1, 10)),
    }
)
PROHIBITION_KINDS: Final = frozenset(
    {"basename", "component", "exact", "prefix", "suffix"}
)
EXACT_REVIEW_PLACEHOLDERS: Final = frozenset(
    {
        "",
        "anonymous",
        "none",
        "null",
        "owner-review-pending",
        "pending",
        "placeholder",
        "tbd",
        "todo",
        "unknown",
        "unset",
    }
)
PRIVATE_C0_PREFIXES: Final = (
    "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/",
)
KNOWN_PRIVACY_BEARING_C0_PATHS: Final = frozenset(
    {
        "docs/hardware/EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md",
        (
            "docs/paper/"
            "EXPERIMENT017_PRIMARY_SHAM_CAUSAL_FOLLOWUP_ROADMAP_V1_2026-07-27.md"
        ),
        (
            "experiments/009_exact_schedule_oracle/evidence/"
            "m4-fixed-tree-19/controller.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "hardware_contract_closure_plan_v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_followup_protocol_v1.json"
        ),
        "tools/build_experiment017_primary_sham_causal_followup_protocol_v1.py",
        "tools/verify_experiment017_primary_sham_causal_followup_protocol_v1.py",
    }
)
BUILT_IN_PROHIBITED_BASENAMES: Final = frozenset(
    {
        ".env",
        ".netrc",
        ".npmrc",
        ".pypirc",
        "client_secret.json",
        "credentials.json",
        "id_ed25519",
        "id_rsa",
    }
)
BUILT_IN_PROHIBITED_COMPONENTS: Final = frozenset({".aws", ".ssh"})
BUILT_IN_PROHIBITED_SUFFIXES: Final = (
    ".jks",
    ".key",
    ".kdbx",
    ".p12",
    ".pem",
    ".pfx",
)


class CausalExecutionPackageV2Error(ValueError):
    """Raised when the v2 package or its custody chain fails closed."""


@dataclass(frozen=True, slots=True)
class TreeEntry:
    mode: str
    object_type: str
    oid: str


@dataclass(frozen=True, slots=True)
class GitResult:
    returncode: int
    stdout: bytes
    stderr: bytes


GitRunner = Callable[[tuple[str, ...], int, str], GitResult]
PlanProvider = Callable[[], bytes]
AnchorProvider = Callable[[], Mapping[str, Any]]


@dataclass(frozen=True, slots=True)
class ExecutionPackageLayout:
    """Explicit, injectable paths and stable authorities for one package."""

    root: Path
    receipt_relative_path: str
    external_anchor_relative_path: str
    protocol_relative_path: str
    protocol_file_sha256: str
    protocol_sha256: str
    protocol_receipt_relative_path: str
    protocol_receipt_file_sha256: str
    protocol_receipt_record_sha256: str
    preflight_relative_path: str
    disclosure_relative_path: str
    disclosure_file_sha256: str
    disclosure_record_sha256: str
    runner_relative_path: str
    allowlist_relative_path: str
    policy_relative_path: str
    closure_manifest_relative_path: str
    expected_runner_source_file_count: int
    expected_preflight_source_file_count: int
    phase3_components: tuple[tuple[str, str], ...]
    portfolio_components: tuple[tuple[str, str], ...]
    outcome_scan_roots: tuple[str, ...]
    outcome_schema_scan_roots: tuple[str, ...]

    @property
    def receipt_path(self) -> Path:
        return self.root.joinpath(
            *_canonical_relative_path(
                self.receipt_relative_path,
                context="package receipt",
            ).parts
        )

    @property
    def anchor_path(self) -> Path:
        return self.root.joinpath(
            *_canonical_relative_path(
                self.external_anchor_relative_path,
                context="external anchor",
            ).parts
        )


def production_layout() -> ExecutionPackageLayout:
    return ExecutionPackageLayout(
        root=ROOT,
        receipt_relative_path=PACKAGE_RECEIPT_RELATIVE_PATH,
        external_anchor_relative_path=EXTERNAL_ANCHOR_RELATIVE_PATH,
        protocol_relative_path=PROTOCOL_RELATIVE_PATH,
        protocol_file_sha256=PROTOCOL_FILE_SHA256,
        protocol_sha256=PROTOCOL_SHA256,
        protocol_receipt_relative_path=PROTOCOL_RECEIPT_RELATIVE_PATH,
        protocol_receipt_file_sha256=PROTOCOL_RECEIPT_FILE_SHA256,
        protocol_receipt_record_sha256=PROTOCOL_RECEIPT_RECORD_SHA256,
        preflight_relative_path=PREFLIGHT_RELATIVE_PATH,
        disclosure_relative_path=DISCLOSURE_RELATIVE_PATH,
        disclosure_file_sha256=DISCLOSURE_FILE_SHA256,
        disclosure_record_sha256=DISCLOSURE_RECORD_SHA256,
        runner_relative_path=RUNNER_RELATIVE_PATH,
        allowlist_relative_path=ALLOWLIST_RELATIVE_PATH,
        policy_relative_path=POLICY_RELATIVE_PATH,
        closure_manifest_relative_path=CLOSURE_MANIFEST_RELATIVE_PATH,
        expected_runner_source_file_count=EXPECTED_RUNNER_SOURCE_FILE_COUNT,
        expected_preflight_source_file_count=EXPECTED_PREFLIGHT_SOURCE_FILE_COUNT,
        phase3_components=PHASE3_COMPONENTS,
        portfolio_components=PORTFOLIO_COMPONENTS,
        outcome_scan_roots=OUTCOME_SCAN_ROOTS,
        outcome_schema_scan_roots=OUTCOME_SCHEMA_SCAN_ROOTS,
    )


def canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as error:
        raise CausalExecutionPackageV2Error(
            "value is not canonical ASCII JSON encodable"
        ) from error


def sha256_bytes(raw: bytes) -> str:
    if type(raw) is not bytes:
        raise TypeError("raw must be exactly bytes")
    return hashlib.sha256(raw).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def git_blob_oid(raw: bytes, object_format: str) -> str:
    if type(raw) is not bytes or object_format not in OBJECT_FORMAT_LENGTHS:
        raise TypeError("invalid Git blob identity arguments")
    payload = b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
    if object_format == "sha1":
        return hashlib.sha1(payload, usedforsecurity=False).hexdigest()
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CausalExecutionPackageV2Error(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _bounded_integer(token: str) -> int:
    digits = token.removeprefix("-")
    if not digits or len(digits) > MAX_INTEGER_DIGITS:
        raise CausalExecutionPackageV2Error("JSON integer exceeds its digit budget")
    return int(token)


def _reject_float(token: str) -> None:
    raise CausalExecutionPackageV2Error(f"JSON floating point is forbidden: {token}")


def _reject_constant(token: str) -> None:
    raise CausalExecutionPackageV2Error(f"nonfinite JSON token is forbidden: {token}")


def _assert_json_budget(value: object) -> None:
    stack: list[tuple[object, int]] = [(value, 1)]
    nodes = 0
    while stack:
        current, depth = stack.pop()
        nodes += 1
        if depth > MAX_JSON_DEPTH or nodes > MAX_JSON_NODES:
            raise CausalExecutionPackageV2Error("JSON structure exceeds its budget")
        if type(current) is dict:
            stack.extend((item, depth + 1) for item in current.values())
        elif type(current) is list:
            stack.extend((item, depth + 1) for item in current)
        elif type(current) not in {str, int, bool, type(None)}:
            raise CausalExecutionPackageV2Error("JSON contains an invalid scalar type")


def _parse_canonical_json(
    raw: bytes,
    *,
    context: str,
    trailing_lf: bool = True,
) -> dict[str, Any]:
    if type(raw) is not bytes or not raw:
        raise CausalExecutionPackageV2Error(f"{context} is empty or not bytes")
    if trailing_lf:
        if not raw.endswith(b"\n") or raw.endswith(b"\r\n") or raw.endswith(b"\n\n"):
            raise CausalExecutionPackageV2Error(f"{context} must end in exactly one LF")
        body = raw[:-1]
    else:
        if raw.endswith((b"\n", b"\r")):
            raise CausalExecutionPackageV2Error(
                f"{context} must not have a trailing newline"
            )
        body = raw
    try:
        value = json.loads(
            body.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CausalExecutionPackageV2Error(
            f"{context} is not strict ASCII JSON"
        ) from error
    if type(value) is not dict:
        raise CausalExecutionPackageV2Error(f"{context} must be a JSON object")
    _assert_json_budget(value)
    if canonical_json_bytes(value) != body:
        raise CausalExecutionPackageV2Error(
            f"{context} is not exact canonical ASCII JSON"
        )
    return value


def _require_exact_keys(
    value: object,
    expected: set[str] | frozenset[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict or set(value) != set(expected):
        raise CausalExecutionPackageV2Error(
            f"{context} does not have the exact key set"
        )
    return value


def _require_int(
    value: object,
    *,
    context: str,
    minimum: int = 0,
) -> int:
    if type(value) is not int or value < minimum:
        raise CausalExecutionPackageV2Error(
            f"{context} must be an integer >= {minimum}"
        )
    return value


def _require_string(value: object, *, context: str) -> str:
    if type(value) is not str or not value or CONTROL_CHARACTER_PATTERN.search(value):
        raise CausalExecutionPackageV2Error(
            f"{context} must be a nonempty control-free string"
        )
    return value


def _require_plain_string(
    value: object,
    *,
    context: str,
    maximum_length: int = 512,
) -> str:
    if (
        type(value) is not str
        or not value
        or len(value) > maximum_length
        or unicodedata.normalize("NFC", value) != value
        or CONTROL_CHARACTER_PATTERN.search(value) is not None
    ):
        raise CausalExecutionPackageV2Error(
            f"{context} must be a nonempty canonical plain string"
        )
    return value


def _is_review_placeholder(value: str) -> bool:
    normalized = value.strip().casefold()
    return (
        normalized in EXACT_REVIEW_PLACEHOLDERS
        or "placeholder" in normalized
        or "review-pending" in normalized
        or normalized.startswith(("replace-", "replace_", "<", "["))
        or normalized.endswith((">", "]"))
    )


def _require_approved_timestamp(value: object) -> str:
    if type(value) is not str:
        raise CausalExecutionPackageV2Error(
            "source staging review timestamp must be a UTC timestamp"
        )
    try:
        parsed = dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise CausalExecutionPackageV2Error(
            "source staging review timestamp must use YYYY-MM-DDTHH:MM:SSZ"
        ) from error
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        raise CausalExecutionPackageV2Error(
            "source staging review timestamp is not canonical"
        )
    return value


def _matches_exact_typed_value(value: object, expected: object) -> bool:
    if type(value) is not type(expected):
        return False
    if type(expected) is dict:
        return set(value) == set(expected) and all(
            _matches_exact_typed_value(value[key], expected_value)
            for key, expected_value in expected.items()
        )
    if type(expected) is list:
        return len(value) == len(expected) and all(
            _matches_exact_typed_value(observed, registered)
            for observed, registered in zip(value, expected, strict=True)
        )
    return value == expected


def _require_sha256(value: object, *, context: str) -> str:
    if type(value) is not str or SHA256_PATTERN.fullmatch(value) is None:
        raise CausalExecutionPackageV2Error(
            f"{context} must be a lowercase SHA-256 digest"
        )
    return value


def _require_oid(
    value: object,
    *,
    object_format: str,
    context: str,
) -> str:
    if (
        object_format not in OBJECT_FORMAT_LENGTHS
        or type(value) is not str
        or OID_PATTERN.fullmatch(value) is None
        or len(value) != OBJECT_FORMAT_LENGTHS[object_format]
    ):
        raise CausalExecutionPackageV2Error(
            f"{context} is not a {object_format} Git object ID"
        )
    return value


def _canonical_relative_path(value: object, *, context: str) -> PurePosixPath:
    if type(value) is not str or not value:
        raise CausalExecutionPackageV2Error(
            f"{context} must be a nonempty relative path"
        )
    if (
        len(value.encode("utf-8")) > MAX_PATH_BYTES
        or value != unicodedata.normalize("NFC", value)
        or "\\" in value
        or CONTROL_CHARACTER_PATTERN.search(value) is not None
    ):
        raise CausalExecutionPackageV2Error(
            f"{context} is not a canonical portable path"
        )
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or not path.parts
        or path.as_posix() != value
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise CausalExecutionPackageV2Error(
            f"{context} is not a canonical contained POSIX path"
        )
    for part in path.parts:
        stem = part.rstrip(" .").split(".", 1)[0].casefold()
        if (
            part.endswith((" ", "."))
            or WINDOWS_FORBIDDEN_PATTERN.search(part) is not None
            or stem in WINDOWS_RESERVED
        ):
            raise CausalExecutionPackageV2Error(
                f"{context} is not portable across supported hosts"
            )
    return path


def _contained_path(
    layout: ExecutionPackageLayout,
    relative: str,
    *,
    context: str,
    must_exist: bool = True,
) -> Path:
    parsed = _canonical_relative_path(relative, context=context)
    root = layout.root.resolve(strict=True)
    candidate = root.joinpath(*parsed.parts)
    lexical = root
    for part in parsed.parts[:-1]:
        lexical /= part
        try:
            component = os.lstat(lexical)
        except FileNotFoundError:
            if must_exist:
                raise CausalExecutionPackageV2Error(
                    f"{context} has a missing parent component"
                ) from None
            break
        if stat.S_ISLNK(component.st_mode) or (
            getattr(component, "st_file_attributes", 0) & 0x400
        ):
            raise CausalExecutionPackageV2Error(
                f"{context} traverses a symlink or reparse point"
            )
    if must_exist:
        try:
            metadata = os.lstat(candidate)
        except OSError as error:
            raise CausalExecutionPackageV2Error(f"{context} is missing") from error
        if not stat.S_ISREG(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
            raise CausalExecutionPackageV2Error(f"{context} is nonregular or a symlink")
        resolved = candidate.resolve(strict=True)
    else:
        resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise CausalExecutionPackageV2Error(
            f"{context} escapes the package root"
        ) from error
    return resolved


def _read_relative(
    layout: ExecutionPackageLayout,
    relative: str,
    *,
    context: str,
    byte_limit: int = MAX_SOURCE_FILE_BYTES,
) -> bytes:
    path = _contained_path(layout, relative, context=context)
    before = os.lstat(path)
    if before.st_size < 0 or before.st_size > byte_limit:
        raise CausalExecutionPackageV2Error(f"{context} is outside its byte budget")
    raw = path.read_bytes()
    after = os.lstat(path)
    signature_before = (
        before.st_dev,
        before.st_ino,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    )
    signature_after = (
        after.st_dev,
        after.st_ino,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    )
    if (
        not stat.S_ISREG(after.st_mode)
        or stat.S_ISLNK(after.st_mode)
        or len(raw) != before.st_size
        or signature_before != signature_after
    ):
        raise CausalExecutionPackageV2Error(f"{context} changed during read")
    return raw


def _uses_production_root(layout: ExecutionPackageLayout) -> bool:
    return layout.root.resolve(strict=True) == ROOT.resolve(strict=True)


def _validate_layout(layout: ExecutionPackageLayout) -> None:
    if type(layout) is not ExecutionPackageLayout:
        raise TypeError("layout must be exactly ExecutionPackageLayout")
    for field, value in (
        ("runner source count", layout.expected_runner_source_file_count),
        ("preflight source count", layout.expected_preflight_source_file_count),
    ):
        if type(value) is not int or value < 1:
            raise CausalExecutionPackageV2Error(f"{field} is invalid")
    if layout.expected_preflight_source_file_count + 1 != (
        layout.expected_runner_source_file_count
    ):
        raise CausalExecutionPackageV2Error(
            "runner/preflight source denominators must differ by one receipt"
        )
    if (
        type(layout.phase3_components) is not tuple
        or len(layout.phase3_components) != 14
        or len({role for role, _path in layout.phase3_components}) != 14
        or len({path for _role, path in layout.phase3_components}) != 14
    ):
        raise CausalExecutionPackageV2Error(
            "Phase-3 role/path denominator must be exactly fourteen"
        )
    if {role for role, _path in layout.phase3_components} != {
        role for role, _path in PHASE3_COMPONENTS
    }:
        raise CausalExecutionPackageV2Error(
            "Phase-3 role denominator differs from the seven registered pairs"
        )
    if (
        type(layout.portfolio_components) is not tuple
        or len(layout.portfolio_components) != 5
        or len({role for role, _path in layout.portfolio_components}) != 5
        or len({path for _role, path in layout.portfolio_components}) != 5
    ):
        raise CausalExecutionPackageV2Error(
            "sealed portfolio denominator must be exactly five"
        )
    if {role for role, _path in layout.portfolio_components} != {
        role for role, _path in PORTFOLIO_COMPONENTS
    }:
        raise CausalExecutionPackageV2Error("sealed portfolio role denominator changed")
    all_explicit = [
        path
        for components in (layout.phase3_components, layout.portfolio_components)
        for _role, path in components
    ]
    for index, path in enumerate(all_explicit):
        _canonical_relative_path(path, context=f"explicit component {index}")
    if len(all_explicit) != len(set(all_explicit)):
        raise CausalExecutionPackageV2Error(
            "Phase-3 and portfolio paths are not disjoint"
        )
    if (
        type(layout.outcome_scan_roots) is not tuple
        or not layout.outcome_scan_roots
        or len(layout.outcome_scan_roots) != len(set(layout.outcome_scan_roots))
    ):
        raise CausalExecutionPackageV2Error(
            "bounded outcome scan roots must be a nonempty unique tuple"
        )
    for index, relative in enumerate(layout.outcome_scan_roots):
        _canonical_relative_path(
            relative,
            context=f"bounded outcome scan root {index}",
        )
    if (
        type(layout.outcome_schema_scan_roots) is not tuple
        or not layout.outcome_schema_scan_roots
        or len(layout.outcome_schema_scan_roots)
        != len(set(layout.outcome_schema_scan_roots))
        or not set(layout.outcome_schema_scan_roots).issubset(layout.outcome_scan_roots)
    ):
        raise CausalExecutionPackageV2Error(
            "bounded schema-scan roots must be a nonempty unique subset"
        )
    for index, relative in enumerate(layout.outcome_schema_scan_roots):
        _canonical_relative_path(
            relative,
            context=f"bounded schema-scan root {index}",
        )
    for relative, context in (
        (layout.receipt_relative_path, "package receipt"),
        (layout.external_anchor_relative_path, "external anchor"),
        (layout.protocol_relative_path, "protocol"),
        (layout.protocol_receipt_relative_path, "protocol receipt"),
        (layout.preflight_relative_path, "preflight receipt"),
        (layout.disclosure_relative_path, "sanitized disclosure"),
        (layout.runner_relative_path, "runner"),
        (layout.allowlist_relative_path, "allowlist"),
        (layout.policy_relative_path, "policy"),
        (layout.closure_manifest_relative_path, "closure manifest"),
    ):
        _canonical_relative_path(relative, context=context)
    if _uses_production_root(layout) and layout != production_layout():
        raise CausalExecutionPackageV2Error(
            "production repository requires the exact canonical v2 layout"
        )


def _subprocess_git_runner(layout: ExecutionPackageLayout) -> GitRunner:
    root = layout.root.resolve(strict=True)

    def run(arguments: tuple[str, ...], stdout_limit: int, context: str) -> GitResult:
        if (
            type(arguments) is not tuple
            or not arguments
            or arguments[0] not in READ_ONLY_GIT_SUBCOMMANDS
            or not all(
                type(item) is str and item and "\0" not in item for item in arguments
            )
            or type(stdout_limit) is not int
            or stdout_limit < 1
        ):
            raise CausalExecutionPackageV2Error(
                f"{context} requested a forbidden Git operation"
            )
        with (
            tempfile.TemporaryDirectory(prefix="waferqeq-package-git-home-") as home,
            tempfile.TemporaryFile() as stdout_file,
            tempfile.TemporaryFile() as stderr_file,
        ):
            environment = {
                key: value
                for key, value in os.environ.items()
                if key
                not in {
                    "GIT_CONFIG",
                    "GIT_CONFIG_GLOBAL",
                    "GIT_DIR",
                    "GIT_INDEX_FILE",
                    "GIT_OBJECT_DIRECTORY",
                    "GIT_WORK_TREE",
                    "SSH_ASKPASS",
                    "GIT_ASKPASS",
                }
            }
            environment.update(
                {
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_NO_REPLACE_OBJECTS": "1",
                    "GIT_OPTIONAL_LOCKS": "0",
                    "GIT_TERMINAL_PROMPT": "0",
                    "HOME": home,
                    "USERPROFILE": home,
                    "XDG_CONFIG_HOME": home,
                }
            )
            completed = subprocess.run(
                ("git", "-C", str(root), *arguments),
                check=False,
                env=environment,
                stdin=subprocess.DEVNULL,
                stdout=stdout_file,
                stderr=stderr_file,
                timeout=GIT_TIMEOUT_SECONDS,
            )
            stdout_size = os.fstat(stdout_file.fileno()).st_size
            stderr_size = os.fstat(stderr_file.fileno()).st_size
            if stdout_size > stdout_limit or stderr_size > MAX_GIT_STDERR_BYTES:
                raise CausalExecutionPackageV2Error(
                    f"{context} exceeded its Git output budget"
                )
            stdout_file.seek(0)
            stderr_file.seek(0)
            stdout = stdout_file.read(stdout_limit + 1)
            stderr = stderr_file.read(MAX_GIT_STDERR_BYTES + 1)
        return GitResult(completed.returncode, stdout, stderr)

    return run


def _run_git(
    runner: GitRunner,
    arguments: tuple[str, ...],
    *,
    context: str,
    stdout_limit: int = MAX_GIT_STDOUT_BYTES,
) -> bytes:
    try:
        result = runner(arguments, stdout_limit, context)
    except CausalExecutionPackageV2Error:
        raise
    except Exception as error:
        raise CausalExecutionPackageV2Error(
            f"{context} Git provider failed closed"
        ) from error
    if type(result) is not GitResult:
        raise CausalExecutionPackageV2Error(
            f"{context} Git provider returned the wrong type"
        )
    if result.returncode != 0 or result.stderr:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise CausalExecutionPackageV2Error(
            f"{context} failed or wrote stderr: {detail}"
        )
    if len(result.stdout) > stdout_limit:
        raise CausalExecutionPackageV2Error(f"{context} exceeded its Git output budget")
    return result.stdout


def _single_line(raw: bytes, *, context: str) -> str:
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as error:
        raise CausalExecutionPackageV2Error(
            f"{context} returned non-ASCII output"
        ) from error
    if not text.endswith("\n") or text.count("\n") != 1 or "\r" in text:
        raise CausalExecutionPackageV2Error(
            f"{context} did not return exactly one LF-terminated line"
        )
    return text[:-1]


def _repository_identity(
    layout: ExecutionPackageLayout,
    runner: GitRunner,
) -> tuple[str, str]:
    top = _single_line(
        _run_git(
            runner,
            ("rev-parse", "--show-toplevel"),
            context="Git top-level query",
            stdout_limit=MAX_PATH_BYTES,
        ),
        context="Git top-level query",
    )
    if Path(top).resolve(strict=True) != layout.root.resolve(strict=True):
        raise CausalExecutionPackageV2Error(
            "Git top-level differs from the package repository"
        )
    object_format = _single_line(
        _run_git(
            runner,
            ("rev-parse", "--show-object-format"),
            context="Git object-format query",
            stdout_limit=128,
        ),
        context="Git object-format query",
    )
    if object_format not in OBJECT_FORMAT_LENGTHS:
        raise CausalExecutionPackageV2Error("Git object format is unsupported")
    shallow = _single_line(
        _run_git(
            runner,
            ("rev-parse", "--is-shallow-repository"),
            context="Git shallow-repository query",
            stdout_limit=16,
        ),
        context="Git shallow-repository query",
    )
    if shallow != "false":
        raise CausalExecutionPackageV2Error("shallow Git repositories are forbidden")
    head = _require_oid(
        _single_line(
            _run_git(
                runner,
                ("rev-parse", "--verify", "HEAD^{commit}"),
                context="Git HEAD query",
                stdout_limit=128,
            ),
            context="Git HEAD query",
        ),
        object_format=object_format,
        context="Git HEAD",
    )
    return object_format, head


def _commit_metadata(
    runner: GitRunner,
    oid: str,
    *,
    object_format: str,
    context: str,
) -> tuple[str, list[str]]:
    _require_oid(oid, object_format=object_format, context=f"{context} commit")
    raw = _run_git(
        runner,
        ("cat-file", "commit", oid),
        context=context,
        stdout_limit=MAX_JSON_BYTES,
    )
    if b"\0" in raw or b"\n\n" not in raw:
        raise CausalExecutionPackageV2Error(f"{context} object is malformed")
    header = raw.split(b"\n\n", 1)[0]
    lines = header.split(b"\n")
    trees = [line[5:] for line in lines if line.startswith(b"tree ")]
    parents = [line[7:] for line in lines if line.startswith(b"parent ")]
    if len(trees) != 1:
        raise CausalExecutionPackageV2Error(
            f"{context} has an invalid tree denominator"
        )
    try:
        tree_oid = trees[0].decode("ascii")
        parent_oids = [item.decode("ascii") for item in parents]
    except UnicodeDecodeError as error:
        raise CausalExecutionPackageV2Error(
            f"{context} contains non-ASCII object IDs"
        ) from error
    _require_oid(tree_oid, object_format=object_format, context=f"{context} tree")
    for parent in parent_oids:
        _require_oid(
            parent,
            object_format=object_format,
            context=f"{context} parent",
        )
    return tree_oid, parent_oids


def _tree_map(
    runner: GitRunner,
    commit_oid: str,
    *,
    object_format: str,
    context: str,
) -> dict[str, TreeEntry]:
    _require_oid(
        commit_oid,
        object_format=object_format,
        context=f"{context} commit",
    )
    raw = _run_git(
        runner,
        ("ls-tree", "-r", "-z", "--full-tree", commit_oid),
        context=context,
    )
    if not raw or not raw.endswith(b"\0"):
        raise CausalExecutionPackageV2Error(f"{context} is empty or malformed")
    result: dict[str, TreeEntry] = {}
    for index, field in enumerate(raw[:-1].split(b"\0")):
        try:
            header, path_raw = field.split(b"\t", 1)
            mode_raw, type_raw, oid_raw = header.split(b" ")
            mode = mode_raw.decode("ascii")
            object_type = type_raw.decode("ascii")
            oid = oid_raw.decode("ascii")
            path = path_raw.decode("utf-8")
        except (ValueError, UnicodeDecodeError) as error:
            raise CausalExecutionPackageV2Error(
                f"{context} entry {index} is malformed"
            ) from error
        relative = _canonical_relative_path(
            path,
            context=f"{context} entry {index}",
        ).as_posix()
        if relative in result:
            raise CausalExecutionPackageV2Error(f"{context} duplicated path {relative}")
        _require_oid(
            oid,
            object_format=object_format,
            context=f"{context} blob {relative}",
        )
        result[relative] = TreeEntry(mode, object_type, oid)
    return result


def _committed_blob(
    runner: GitRunner,
    entry: TreeEntry,
    *,
    object_format: str,
    context: str,
) -> bytes:
    if entry.object_type != "blob" or entry.mode not in GIT_MODES:
        raise CausalExecutionPackageV2Error(f"{context} is not a regular Git blob")
    raw = _run_git(
        runner,
        ("cat-file", "blob", entry.oid),
        context=context,
        stdout_limit=MAX_SOURCE_FILE_BYTES,
    )
    if git_blob_oid(raw, object_format) != entry.oid:
        raise CausalExecutionPackageV2Error(
            f"{context} bytes do not match the tree object ID"
        )
    return raw


def _parse_allowlist(
    layout: ExecutionPackageLayout,
    raw: bytes,
) -> list[str]:
    if (
        raw.startswith(b"\xef\xbb\xbf")
        or b"\r" in raw
        or not raw.endswith(b"\n")
        or raw.endswith(b"\n\n")
    ):
        raise CausalExecutionPackageV2Error(
            "source allowlist is not canonical LF-delimited UTF-8"
        )
    try:
        values = raw[:-1].decode("utf-8").split("\n")
    except UnicodeDecodeError as error:
        raise CausalExecutionPackageV2Error(
            "source allowlist is not strict UTF-8"
        ) from error
    paths = [
        _canonical_relative_path(value, context="source allowlist entry").as_posix()
        for value in values
    ]
    if (
        not paths
        or paths != sorted(paths, key=lambda item: item.encode("utf-8"))
        or len(paths) != len(set(paths))
    ):
        raise CausalExecutionPackageV2Error(
            "source allowlist must be nonempty, sorted, and unique"
        )
    required = {
        ".gitattributes",
        layout.allowlist_relative_path,
        layout.policy_relative_path,
        layout.closure_manifest_relative_path,
        layout.disclosure_relative_path,
        layout.protocol_relative_path,
        layout.protocol_receipt_relative_path,
        layout.preflight_relative_path,
        layout.runner_relative_path,
        *(path for _role, path in layout.phase3_components),
        *(path for _role, path in layout.portfolio_components),
    }
    if not required.issubset(paths):
        raise CausalExecutionPackageV2Error(
            "source allowlist omits a required package dependency"
        )
    if (
        layout.receipt_relative_path in paths
        or layout.external_anchor_relative_path in paths
    ):
        raise CausalExecutionPackageV2Error(
            "package receipt or external anchor appears in C0"
        )
    forbidden_paths = {value.casefold() for value in KNOWN_PRIVACY_BEARING_C0_PATHS}
    forbidden_prefixes = tuple(value.casefold() for value in PRIVATE_C0_PREFIXES)
    for path in paths:
        folded = path.casefold()
        if folded in forbidden_paths or folded.startswith(forbidden_prefixes):
            raise CausalExecutionPackageV2Error(
                f"privacy-bearing path is forbidden from C0: {path}"
            )
        parts = tuple(part.casefold() for part in PurePosixPath(path).parts)
        basename = parts[-1]
        if (
            basename in BUILT_IN_PROHIBITED_BASENAMES
            or any(part in BUILT_IN_PROHIBITED_COMPONENTS for part in parts)
            or any(folded.endswith(suffix) for suffix in BUILT_IN_PROHIBITED_SUFFIXES)
        ):
            raise CausalExecutionPackageV2Error(
                f"credential-bearing path is forbidden from C0: {path}"
            )
    return paths


def _disclosure_binding(
    layout: ExecutionPackageLayout,
    raw: bytes,
    *,
    closure_ids: list[str],
) -> dict[str, Any]:
    envelope = _parse_canonical_json(raw, context="sanitized Campaign-A disclosure")
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="sanitized disclosure envelope",
    )
    record = envelope["record"]
    record_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="sanitized disclosure record SHA-256",
    )
    if (
        type(record) is not dict
        or envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record_sha256 != sha256_record(record)
        or sha256_bytes(raw) != layout.disclosure_file_sha256
        or record_sha256 != layout.disclosure_record_sha256
        or record.get("schema") != DISCLOSURE_SCHEMA
        or record.get("status") != DISCLOSURE_STATUS
        or record.get("version") != DISCLOSURE_VERSION
        or not closure_ids
        or closure_ids != sorted(closure_ids)
        or len(closure_ids) != len(set(closure_ids))
    ):
        raise CausalExecutionPackageV2Error(
            "sanitized Campaign-A disclosure identity or custody changed"
        )
    return {
        "path": layout.disclosure_relative_path,
        "byte_count": len(raw),
        "file_sha256": sha256_bytes(raw),
        "record_sha256": record_sha256,
        "schema": DISCLOSURE_SCHEMA,
        "status": DISCLOSURE_STATUS,
        "version": DISCLOSURE_VERSION,
        "closure_ids": closure_ids,
    }


def _closure_records(
    layout: ExecutionPackageLayout,
    manifest_raw: bytes,
    *,
    c0_tree: Mapping[str, TreeEntry],
    committed: Mapping[str, bytes],
    allowlisted_paths: set[str],
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, set[str]]]:
    manifest = _parse_canonical_json(
        manifest_raw,
        context="required-closure manifest",
    )
    _require_exact_keys(
        manifest,
        {"closures", "schema", "version"},
        context="required-closure manifest",
    )
    if (
        manifest["schema"] != CLOSURE_SCHEMA
        or manifest["version"] != CONTROL_VERSION
        or type(manifest["closures"]) is not list
        or not manifest["closures"]
    ):
        raise CausalExecutionPackageV2Error(
            "required-closure manifest identity changed"
        )
    summaries: list[dict[str, Any]] = []
    memberships: dict[str, set[str]] = {}
    ids: list[str] = []
    for closure_index, value in enumerate(manifest["closures"]):
        closure = _require_exact_keys(
            value,
            {
                "authority_sha256",
                "authority_sha256_scope",
                "file_count",
                "id",
                "member_inventory_sha256",
                "members",
            },
            context=f"required closure {closure_index}",
        )
        identifier = closure["id"]
        if type(identifier) is not str or SLUG_PATTERN.fullmatch(identifier) is None:
            raise CausalExecutionPackageV2Error("required closure ID is not canonical")
        file_count = _require_int(
            closure["file_count"],
            context=f"closure {identifier} file count",
            minimum=1,
        )
        members = closure["members"]
        if type(members) is not list or len(members) != file_count:
            raise CausalExecutionPackageV2Error(
                f"closure {identifier} member denominator changed"
            )
        paths: list[str] = []
        for member_index, member_value in enumerate(members):
            member = _require_exact_keys(
                member_value,
                {"byte_count", "git_mode", "ordinal", "path", "role", "sha256"},
                context=f"closure {identifier} member {member_index}",
            )
            if member["ordinal"] != member_index + 1:
                raise CausalExecutionPackageV2Error(
                    f"closure {identifier} ordinals changed"
                )
            path = _canonical_relative_path(
                member["path"],
                context=f"closure {identifier} member path",
            ).as_posix()
            if path not in allowlisted_paths or path not in c0_tree:
                raise CausalExecutionPackageV2Error(
                    f"closure member is absent from C0: {path}"
                )
            if (
                member["git_mode"] not in GIT_MODES
                or member["git_mode"] != c0_tree[path].mode
                or _require_int(
                    member["byte_count"],
                    context=f"closure byte count {path}",
                )
                != len(committed[path])
                or _require_sha256(
                    member["sha256"],
                    context=f"closure SHA-256 {path}",
                )
                != sha256_bytes(committed[path])
            ):
                raise CausalExecutionPackageV2Error(
                    f"closure member bytes or mode changed: {path}"
                )
            _require_string(member["role"], context=f"closure role {path}")
            paths.append(path)
        if paths != sorted(paths, key=lambda item: item.encode("utf-8")) or len(
            paths
        ) != len(set(paths)):
            raise CausalExecutionPackageV2Error(
                f"closure {identifier} paths are not sorted and unique"
            )
        role_paths = {member["role"]: member["path"] for member in members}
        expected_role_paths: dict[str, str] | None = None
        if identifier == PHASE3_CLOSURE_ID:
            expected_role_paths = dict(layout.phase3_components)
        elif identifier == PORTFOLIO_CLOSURE_ID:
            expected_role_paths = dict(layout.portfolio_components)
        if expected_role_paths is not None and role_paths != expected_role_paths:
            raise CausalExecutionPackageV2Error(
                f"closure {identifier} reviewed role-to-path mapping changed"
            )
        inventory = _require_sha256(
            closure["member_inventory_sha256"],
            context=f"closure {identifier} member inventory",
        )
        scope = _require_string(
            closure["authority_sha256_scope"],
            context=f"closure {identifier} authority scope",
        )
        authority = _require_sha256(
            closure["authority_sha256"],
            context=f"closure {identifier} authority",
        )
        body = {
            "authority_sha256_scope": scope,
            "file_count": file_count,
            "id": identifier,
            "member_inventory_sha256": inventory,
            "members": members,
        }
        if (
            inventory != sha256_bytes(canonical_json_bytes(members))
            or scope != CLOSURE_AUTHORITY_SHA256_SCOPE
            or authority != sha256_record(body)
        ):
            raise CausalExecutionPackageV2Error(
                f"closure {identifier} authority changed"
            )
        ids.append(identifier)
        memberships[identifier] = set(paths)
        summaries.append(
            {
                "authority_sha256": authority,
                "authority_sha256_scope": scope,
                "file_count": file_count,
                "id": identifier,
                "member_inventory_sha256": inventory,
            }
        )
    if ids != sorted(ids) or len(ids) != len(set(ids)):
        raise CausalExecutionPackageV2Error(
            "required closure IDs are not sorted and unique"
        )
    return manifest, summaries, memberships


def _validate_prohibited_policy(
    value: object,
    *,
    allowlisted_paths: list[str],
) -> set[str]:
    prohibited = _require_exact_keys(
        value,
        {"category_ids", "path_rules"},
        context="policy prohibited paths",
    )
    category_values = prohibited["category_ids"]
    if type(category_values) is not list:
        raise CausalExecutionPackageV2Error("prohibited category IDs must be an array")
    categories: list[str] = []
    for index, item in enumerate(category_values):
        if type(item) is not str or SLUG_PATTERN.fullmatch(item) is None:
            raise CausalExecutionPackageV2Error(
                f"prohibited category ID {index} is not canonical"
            )
        categories.append(item)
    if categories != sorted(categories) or len(categories) != len(set(categories)):
        raise CausalExecutionPackageV2Error(
            "prohibited category IDs must be sorted and unique"
        )
    category_set = set(categories)
    rule_values = prohibited["path_rules"]
    if type(rule_values) is not list:
        raise CausalExecutionPackageV2Error("prohibited path rules must be an array")
    normalized_rules: list[tuple[str, str, str]] = []
    for index, value_item in enumerate(rule_values):
        rule = _require_exact_keys(
            value_item,
            {"id", "kind", "value"},
            context=f"prohibited path rule {index}",
        )
        identifier = rule["id"]
        if (
            type(identifier) is not str
            or SLUG_PATTERN.fullmatch(identifier) is None
            or identifier not in category_set
        ):
            raise CausalExecutionPackageV2Error(
                "prohibited path rule uses an invalid or undeclared category"
            )
        kind = rule["kind"]
        if type(kind) is not str or kind not in PROHIBITION_KINDS:
            raise CausalExecutionPackageV2Error(
                "prohibited path rule kind is unsupported"
            )
        raw_value = rule["value"]
        if kind == "exact":
            normalized = _canonical_relative_path(
                raw_value,
                context=f"prohibited path rule {index}",
            ).as_posix()
        elif kind == "prefix":
            prefix = _require_plain_string(
                raw_value,
                context=f"prohibited path rule {index}",
                maximum_length=MAX_PATH_BYTES,
            )
            if prefix.endswith("/"):
                prefix = prefix[:-1]
            normalized = _canonical_relative_path(
                prefix,
                context=f"prohibited path rule {index}",
            ).as_posix()
        else:
            normalized = _require_plain_string(
                raw_value,
                context=f"prohibited path rule {index}",
                maximum_length=MAX_PATH_BYTES,
            )
            if (
                "/" in normalized
                or "\\" in normalized
                or WINDOWS_FORBIDDEN_PATTERN.search(normalized) is not None
            ):
                raise CausalExecutionPackageV2Error(
                    f"{kind} prohibition value must be one portable component"
                )
        normalized_rules.append((identifier, kind, normalized))
    if normalized_rules != sorted(normalized_rules):
        raise CausalExecutionPackageV2Error(
            "prohibited path rules must be sorted canonically"
        )
    if len(normalized_rules) != len(set(normalized_rules)):
        raise CausalExecutionPackageV2Error("prohibited path rules must be unique")
    for path in allowlisted_paths:
        parts = PurePosixPath(path).parts
        basename = parts[-1]
        for identifier, kind, value_text in normalized_rules:
            matched = (
                (kind == "exact" and path == value_text)
                or (
                    kind == "prefix"
                    and (path == value_text or path.startswith(value_text + "/"))
                )
                or (kind == "suffix" and path.endswith(value_text))
                or (kind == "basename" and basename == value_text)
                or (kind == "component" and value_text in parts)
            )
            if matched:
                raise CausalExecutionPackageV2Error(
                    "allowlisted path violates prohibited category "
                    f"{identifier}: {path}"
                )
    return category_set


def _approved_public_boundary_target(raw: str) -> dict[str, Any]:
    try:
        target = _parse_canonical_json(
            raw.encode("ascii"),
            context="source staging boundary target",
            trailing_lf=False,
        )
    except UnicodeEncodeError as error:
        raise CausalExecutionPackageV2Error(
            "source staging boundary target is not canonical ASCII JSON"
        ) from error
    _require_exact_keys(
        target,
        {"release_scope", "repository", "visibility"},
        context="source staging boundary target",
    )
    repository = _require_plain_string(
        target["repository"],
        context="source staging boundary repository",
    )
    if (
        _is_review_placeholder(repository)
        or REPOSITORY_TARGET_PATTERN.fullmatch(repository) is None
        or "example.invalid" in repository.casefold()
        or target["release_scope"] != SOURCE_BOUNDARY_RELEASE_SCOPE
        or target["visibility"] != "public"
    ):
        raise CausalExecutionPackageV2Error(
            "C0 requires a concrete whole-repository public source approval"
        )
    return target


def _reconstruct_source_inventory_raw(
    layout: ExecutionPackageLayout,
    policy: Mapping[str, Any],
    manifest: Mapping[str, Any],
    *,
    allowlisted_paths: Sequence[str],
) -> tuple[bytes, dict[str, int], set[str], list[dict[str, Any]]]:
    control_paths = {
        layout.allowlist_relative_path,
        layout.policy_relative_path,
        layout.closure_manifest_relative_path,
    }
    source_paths = set(allowlisted_paths) - control_paths
    classifications: dict[str, str] = {}
    classification_counts: dict[str, int] = {}
    control_members: set[str] = set()
    for classification in policy["classifications"]:
        identifier = classification["id"]
        classification_counts[identifier] = len(classification["members"])
        for member in classification["members"]:
            path = member["path"]
            classifications[path] = identifier
            if identifier == "source-custody-controls":
                control_members.add(path)
    if control_members != control_paths:
        raise CausalExecutionPackageV2Error(
            "source-custody-controls is not exactly the three G0 controls"
        )
    source_classification_counts = dict(classification_counts)
    source_classification_counts.pop("source-custody-controls", None)
    if not set(source_classification_counts).issubset(
        SOURCE_BOUNDARY_ALLOWED_CLASSIFICATIONS
    ):
        raise CausalExecutionPackageV2Error(
            "source boundary uses an unsupported classification"
        )

    expected_functional_classification = {
        RUNNER_CLOSURE_ID: "functional-source",
        PHASE3_CLOSURE_ID: "functional-source",
        PORTFOLIO_CLOSURE_ID: "sealed-portfolio-evidence",
    }
    entries: list[dict[str, Any]] = []
    observed: set[str] = set()
    support_members: set[str] = set()
    closure_paths: dict[str, set[str]] = {}
    for closure in manifest["closures"]:
        identifier = closure["id"]
        functional_closure = None if identifier == SUPPORT_CLOSURE_ID else identifier
        closure_paths[identifier] = set()
        for member in closure["members"]:
            path = member["path"]
            classification = classifications.get(path)
            if (
                path in observed
                or path not in source_paths
                or classification is None
                or classification == "source-custody-controls"
                or (
                    functional_closure is not None
                    and classification
                    != expected_functional_classification.get(identifier)
                )
            ):
                raise CausalExecutionPackageV2Error(
                    f"source inventory closure/classification partition changed: {path}"
                )
            observed.add(path)
            closure_paths[identifier].add(path)
            if functional_closure is None:
                support_members.add(path)
            entries.append(
                {
                    "byte_count": member["byte_count"],
                    "classification": classification,
                    "functional_closure": functional_closure,
                    "git_mode": member["git_mode"],
                    "path": path,
                    "role": member["role"],
                    "sha256": member["sha256"],
                }
            )
    if observed != source_paths:
        raise CausalExecutionPackageV2Error(
            "source closures are not the exact non-control C0 tree partition"
        )
    if not PREREGISTRATION_CORRECTION_PATHS.issubset(
        closure_paths.get(RUNNER_CLOSURE_ID, set())
    ):
        raise CausalExecutionPackageV2Error(
            "runner closure omits reviewed preregistration correction sources"
        )
    for path, allowed in MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS.items():
        if path not in support_members or classifications.get(path) not in allowed:
            raise CausalExecutionPackageV2Error(
                f"mandatory support is absent or misclassified: {path}"
            )
    entries.sort(key=lambda item: item["path"].encode("utf-8"))
    inventory_raw = (
        canonical_json_bytes(
            {
                "entries": entries,
                "schema": SOURCE_INVENTORY_SCHEMA,
                "version": CONTROL_VERSION,
            }
        )
        + b"\n"
    )
    return (
        inventory_raw,
        source_classification_counts,
        support_members,
        entries,
    )


def _validate_public_release_metadata(
    source_inventory_entries: Sequence[Mapping[str, Any]],
    committed: Mapping[str, bytes],
) -> None:
    """Require exact public-release evidence from the immutable C0 source tree."""

    entry_by_path = {entry["path"]: entry for entry in source_inventory_entries}
    third_party_entry = entry_by_path.get(THIRD_PARTY_PATH)
    third_party_raw = committed.get(THIRD_PARTY_PATH)
    if (
        third_party_entry is None
        or third_party_raw is None
        or third_party_entry["classification"] != "release-metadata"
    ):
        raise CausalExecutionPackageV2Error(
            "public C0 requires release-metadata THIRD_PARTY.json"
        )
    record = _parse_canonical_json(
        third_party_raw,
        context=THIRD_PARTY_PATH,
    )
    _require_exact_keys(record, THIRD_PARTY_KEYS, context=THIRD_PARTY_PATH)
    if (
        record["schema"] != "waferqeq.third-party-release-inventory"
        or record["schema_version"] != 2
        or record["release_state"] not in PUBLIC_RELEASE_STATES
    ):
        raise CausalExecutionPackageV2Error(
            "THIRD_PARTY public release schema, version, or state changed"
        )

    license_record = _require_exact_keys(
        record["project_license"],
        PROJECT_LICENSE_KEYS,
        context="THIRD_PARTY project_license",
    )
    if (
        license_record["status"] not in PUBLIC_LICENSE_STATUSES
        or license_record["cleared_for_external_distribution"] is not True
    ):
        raise CausalExecutionPackageV2Error(
            "THIRD_PARTY project license is not distribution-cleared"
        )
    license_path = _canonical_relative_path(
        license_record["path"],
        context="THIRD_PARTY project license path",
    ).as_posix()
    if "/" in license_path or PurePosixPath(license_path).name.casefold() not in {
        "copying",
        "license",
        "license.md",
        "license.txt",
    }:
        raise CausalExecutionPackageV2Error(
            "THIRD_PARTY project license must bind a root license file"
        )
    license_entry = entry_by_path.get(license_path)
    license_raw = committed.get(license_path)
    if (
        license_entry is None
        or license_raw is None
        or license_entry["classification"] != "release-metadata"
        or not license_raw.strip()
    ):
        raise CausalExecutionPackageV2Error(
            "bound root project license is absent, empty, or misclassified"
        )

    blockers = record["release_blockers"]
    if type(blockers) is not list:
        raise CausalExecutionPackageV2Error(
            "THIRD_PARTY release_blockers must be an array"
        )
    open_blockers: list[object] = []
    for index, value in enumerate(blockers):
        blocker = _require_exact_keys(
            value,
            RELEASE_BLOCKER_KEYS,
            context=f"THIRD_PARTY release_blockers[{index}]",
        )
        if blocker["status"] != "closed":
            open_blockers.append(blocker["id"])
    if open_blockers:
        raise CausalExecutionPackageV2Error(
            f"THIRD_PARTY release blockers remain open: {open_blockers!r}"
        )

    restricted = record["restricted_artifacts"]
    if type(restricted) is not list:
        raise CausalExecutionPackageV2Error(
            "THIRD_PARTY restricted_artifacts must be an array"
        )
    restricted_paths: set[str] = set()
    for index, value in enumerate(restricted):
        artifact = _require_exact_keys(
            value,
            RESTRICTED_ARTIFACT_KEYS,
            context=f"THIRD_PARTY restricted_artifacts[{index}]",
        )
        if artifact["release_blocking"] is not True:
            raise CausalExecutionPackageV2Error(
                "restricted artifact release_blocking must be exactly true"
            )
        files = artifact["files"]
        if type(files) is not list or not files:
            raise CausalExecutionPackageV2Error(
                "restricted artifact files must be a nonempty array"
            )
        for file_index, file_value in enumerate(files):
            file_record = _require_exact_keys(
                file_value,
                THIRD_PARTY_FILE_KEYS,
                context=(
                    f"THIRD_PARTY restricted_artifacts[{index}].files[{file_index}]"
                ),
            )
            path = _canonical_relative_path(
                file_record["path"],
                context="THIRD_PARTY restricted artifact path",
            ).as_posix()
            if path in restricted_paths:
                raise CausalExecutionPackageV2Error(
                    f"duplicate restricted-artifact path: {path}"
                )
            restricted_paths.add(path)
            if path in entry_by_path:
                raise CausalExecutionPackageV2Error(
                    f"restricted artifact appears in public C0 inventory: {path}"
                )

    groups = (
        (
            record["third_party_components"],
            THIRD_PARTY_COMPONENT_KEYS,
            "files",
            "third_party_components",
        ),
        (
            record["source_reviews"],
            SOURCE_REVIEW_KEYS,
            "local_files",
            "source_reviews",
        ),
    )
    declared: dict[str, Mapping[str, Any]] = {}
    for group, keys, files_key, context in groups:
        if type(group) is not list:
            raise CausalExecutionPackageV2Error(
                "THIRD_PARTY reviewed source groups must be arrays"
            )
        for index, value in enumerate(group):
            source_record = _require_exact_keys(
                value,
                keys,
                context=f"THIRD_PARTY {context}[{index}]",
            )
            if source_record["release_blocking"] is not False:
                raise CausalExecutionPackageV2Error(
                    "THIRD_PARTY reviewed source release_blocking must be false"
                )
            files = source_record[files_key]
            if type(files) is not list or not files:
                raise CausalExecutionPackageV2Error(
                    f"THIRD_PARTY {context}[{index}].{files_key} must be nonempty"
                )
            for file_index, file_value in enumerate(files):
                file_record = _require_exact_keys(
                    file_value,
                    THIRD_PARTY_FILE_KEYS,
                    context=(
                        f"THIRD_PARTY {context}[{index}].{files_key}[{file_index}]"
                    ),
                )
                if file_record["presence_policy"] != "required-source":
                    continue
                path = _canonical_relative_path(
                    file_record["path"],
                    context="THIRD_PARTY required-source path",
                ).as_posix()
                if path in declared:
                    raise CausalExecutionPackageV2Error(
                        f"duplicate THIRD_PARTY required-source path: {path}"
                    )
                declared[path] = file_record
                entry = entry_by_path.get(path)
                raw = committed.get(path)
                if entry is None or raw is None:
                    raise CausalExecutionPackageV2Error(
                        f"reviewed required third-party source is absent: {path}"
                    )
                if entry["classification"] not in THIRD_PARTY_SOURCE_CLASSIFICATIONS:
                    raise CausalExecutionPackageV2Error(
                        f"third-party source classification mismatch: {path}"
                    )
                if (
                    type(file_record["bytes"]) is not int
                    or file_record["bytes"] != len(raw)
                    or _require_sha256(
                        file_record["sha256"],
                        context=f"THIRD_PARTY source SHA-256 {path}",
                    )
                    != sha256_bytes(raw)
                ):
                    raise CausalExecutionPackageV2Error(
                        f"third-party source binding differs from C0: {path}"
                    )
    classified = {
        path
        for path, entry in entry_by_path.items()
        if entry["classification"] in THIRD_PARTY_SOURCE_CLASSIFICATIONS
    }
    if classified != set(declared):
        raise CausalExecutionPackageV2Error(
            "THIRD_PARTY classified-source inverse binding failed"
        )


def _validate_public_source_release_boundary(
    value: object,
    *,
    target: Mapping[str, Any],
    source_inventory_raw: bytes,
    source_classification_counts: Mapping[str, int],
    closure_summaries: Sequence[Mapping[str, Any]],
    support_members: set[str],
) -> dict[str, Any]:
    record = _require_exact_keys(
        value,
        SOURCE_BOUNDARY_KEYS,
        context="policy source_release_boundary",
    )
    raw_counts = record["classification_counts"]
    if type(raw_counts) is not dict or not raw_counts:
        raise CausalExecutionPackageV2Error(
            "source-boundary classification counts are empty"
        )
    observed_counts: dict[str, int] = {}
    for identifier, value_count in raw_counts.items():
        if type(identifier) is not str or SLUG_PATTERN.fullmatch(identifier) is None:
            raise CausalExecutionPackageV2Error(
                "source-boundary classification ID is not canonical"
            )
        observed_counts[identifier] = _require_int(
            value_count,
            context=f"source-boundary classification count {identifier}",
            minimum=1,
        )
    closure_counts = {item["id"]: item["file_count"] for item in closure_summaries}
    expected_closure_ids = {
        RUNNER_CLOSURE_ID,
        PHASE3_CLOSURE_ID,
        PORTFOLIO_CLOSURE_ID,
        SUPPORT_CLOSURE_ID,
    }
    source_file_count = sum(source_classification_counts.values())
    support_count = source_file_count - 85
    if (
        set(closure_counts) != expected_closure_ids
        or closure_counts.get(RUNNER_CLOSURE_ID) != 66
        or closure_counts.get(PHASE3_CLOSURE_ID) != 14
        or closure_counts.get(PORTFOLIO_CLOSURE_ID) != 5
        or closure_counts.get(SUPPORT_CLOSURE_ID) != support_count
        or not set(MANDATORY_BOUNDARY_SUPPORT_PATHS).issubset(support_members)
        or len(support_members) != support_count
        or record["schema"] != SOURCE_BOUNDARY_SCHEMA
        or record["version"] != CONTROL_VERSION
        or record["release_scope"] != target["release_scope"]
        or record["visibility"] != target["visibility"]
        or record["visibility"] != "public"
        or record["status"] != "verified-public-policy-source-candidate"
        or record["public_release_policy_satisfied"] is not True
        or record["legal_clearance_claimed"] is not False
        or record["claim_boundary"] != SOURCE_BOUNDARY_CLAIM
        or record["inventory_sha256_scope"] != SOURCE_INVENTORY_SHA256_SCOPE
        or record["runner_plan_sha256_scope"] != RUNNER_PLAN_SHA256_SCOPE
        or record["mandatory_support_paths"] != list(MANDATORY_BOUNDARY_SUPPORT_PATHS)
        or record["protocol_builder_is_nonfunctional_support"] is not True
        or record["minimum_scientific_dependency_file_count"]
        != MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT
        or record["minimum_boundary_file_count"] != MINIMUM_BOUNDARY_FILE_COUNT
        or record["functional_file_count"] != 85
        or record["file_count"] != source_file_count
        or record["support_file_count"] != support_count
        or source_file_count < MINIMUM_BOUNDARY_FILE_COUNT
        or observed_counts != dict(source_classification_counts)
        or record["inventory_sha256"] != sha256_bytes(source_inventory_raw)
        or _require_sha256(
            record["runner_plan_sha256"],
            context="source-boundary runner-plan SHA-256",
        )
        != record["runner_plan_sha256"]
    ):
        raise CausalExecutionPackageV2Error(
            "public source_release_boundary does not match exact C0 evidence"
        )
    return dict(record)


def _validate_policy(
    layout: ExecutionPackageLayout,
    raw: bytes,
    *,
    allowlist_raw: bytes,
    allowlisted_paths: list[str],
    manifest_raw: bytes,
    manifest: Mapping[str, Any],
    closure_summaries: list[dict[str, Any]],
    c0_tree: Mapping[str, TreeEntry],
    committed: Mapping[str, bytes],
) -> dict[str, Any]:
    policy = _parse_canonical_json(raw, context="source staging policy")
    _require_exact_keys(
        policy,
        {
            "allowlist",
            "classifications",
            "prohibited",
            "required_closure_manifests",
            "required_closures",
            "review",
            "schema",
            "source_release_boundary",
            "status",
            "version",
        },
        context="source staging policy",
    )
    if (
        policy["schema"] != POLICY_SCHEMA
        or policy["version"] != CONTROL_VERSION
        or policy["status"] != "approved"
    ):
        raise CausalExecutionPackageV2Error(
            "source staging policy is not approved v1 authority"
        )
    allowlist = _require_exact_keys(
        policy["allowlist"],
        {"entry_count", "path", "sha256"},
        context="policy allowlist binding",
    )
    if allowlist != {
        "entry_count": len(allowlisted_paths),
        "path": layout.allowlist_relative_path,
        "sha256": sha256_bytes(allowlist_raw),
    }:
        raise CausalExecutionPackageV2Error(
            "policy allowlist binding does not match C0"
        )
    if policy["required_closure_manifests"] != [
        {
            "path": layout.closure_manifest_relative_path,
            "sha256": sha256_bytes(manifest_raw),
        }
    ]:
        raise CausalExecutionPackageV2Error(
            "policy required-closure manifest binding changed"
        )
    expected_headers = [
        {
            "authority_sha256": item["authority_sha256"],
            "file_count": item["file_count"],
            "id": item["id"],
        }
        for item in closure_summaries
    ]
    if policy["required_closures"] != expected_headers:
        raise CausalExecutionPackageV2Error("policy required-closure headers changed")
    review = _require_exact_keys(
        policy["review"],
        {"decision", "reviewed_at_utc", "reviewer_identity", "target"},
        context="source staging review",
    )
    reviewer = _require_plain_string(
        review["reviewer_identity"],
        context="source staging reviewer",
    )
    target = _require_plain_string(
        review["target"],
        context="source staging target",
    )
    reviewed_at = _require_approved_timestamp(review["reviewed_at_utc"])
    if (
        review["decision"] != "approved"
        or _is_review_placeholder(reviewer)
        or _is_review_placeholder(target)
        or reviewed_at != review["reviewed_at_utc"]
    ):
        raise CausalExecutionPackageV2Error(
            "source staging review is not a concrete approval"
        )
    boundary_target = _approved_public_boundary_target(target)
    classifications = policy["classifications"]
    if type(classifications) is not list or not classifications:
        raise CausalExecutionPackageV2Error("source classifications are empty")
    classified: dict[str, str] = {}
    class_ids: list[str] = []
    for index, value in enumerate(classifications):
        classification = _require_exact_keys(
            value,
            {"id", "members"},
            context=f"source classification {index}",
        )
        identifier = classification["id"]
        if type(identifier) is not str or SLUG_PATTERN.fullmatch(identifier) is None:
            raise CausalExecutionPackageV2Error(
                "source classification ID is not canonical"
            )
        members = classification["members"]
        if type(members) is not list or not members:
            raise CausalExecutionPackageV2Error(
                f"source classification {identifier} is empty"
            )
        paths: list[str] = []
        for member_index, member_value in enumerate(members):
            member = _require_exact_keys(
                member_value,
                {"git_mode", "path"},
                context=f"classification {identifier} member {member_index}",
            )
            path = _canonical_relative_path(
                member["path"],
                context=f"classification {identifier} member path",
            ).as_posix()
            if (
                path in classified
                or path not in c0_tree
                or member["git_mode"] != c0_tree[path].mode
                or member["git_mode"] not in GIT_MODES
            ):
                raise CausalExecutionPackageV2Error(
                    f"classification partition or mode changed: {path}"
                )
            classified[path] = member["git_mode"]
            paths.append(path)
        if paths != sorted(paths, key=lambda item: item.encode("utf-8")):
            raise CausalExecutionPackageV2Error(
                f"classification {identifier} paths are not sorted"
            )
        class_ids.append(identifier)
    if (
        class_ids != sorted(class_ids)
        or len(class_ids) != len(set(class_ids))
        or set(classified) != set(allowlisted_paths)
    ):
        raise CausalExecutionPackageV2Error(
            "source classifications are not the exact allowlist partition"
        )
    prohibited_categories = _validate_prohibited_policy(
        policy["prohibited"],
        allowlisted_paths=allowlisted_paths,
    )
    prohibited_classifications = sorted(
        set(class_ids).intersection(prohibited_categories)
    )
    if prohibited_classifications:
        raise CausalExecutionPackageV2Error(
            "source classifications use prohibited category IDs: "
            + ", ".join(prohibited_classifications)
        )
    (
        source_inventory_raw,
        source_classification_counts,
        support_members,
        source_inventory_entries,
    ) = _reconstruct_source_inventory_raw(
        layout,
        policy,
        manifest,
        allowlisted_paths=allowlisted_paths,
    )
    _validate_public_release_metadata(source_inventory_entries, committed)
    source_release_boundary = _validate_public_source_release_boundary(
        policy["source_release_boundary"],
        target=boundary_target,
        source_inventory_raw=source_inventory_raw,
        source_classification_counts=source_classification_counts,
        closure_summaries=closure_summaries,
        support_members=support_members,
    )
    retained_plan = committed.get(MANDATORY_RUNNER_PLAN_PATH)
    if (
        retained_plan is None
        or sha256_bytes(retained_plan) != source_release_boundary["runner_plan_sha256"]
    ):
        raise CausalExecutionPackageV2Error(
            "retained Linux runner plan does not match the boundary plan digest"
        )
    validated = dict(policy)
    validated["source_release_boundary"] = source_release_boundary
    return validated


def _collect_c0_custody(
    layout: ExecutionPackageLayout,
    runner: GitRunner,
    *,
    expected_c0_oid: str | None,
    require_head: bool,
) -> dict[str, Any]:
    object_format, head_oid = _repository_identity(layout, runner)
    c0_oid = (
        head_oid
        if expected_c0_oid is None
        else _require_oid(
            expected_c0_oid,
            object_format=object_format,
            context="package-bound C0",
        )
    )
    if require_head and head_oid != c0_oid:
        raise CausalExecutionPackageV2Error(
            "candidate emission requires HEAD to be exactly C0"
        )
    tree_oid, parents = _commit_metadata(
        runner,
        c0_oid,
        object_format=object_format,
        context="raw C0 commit query",
    )
    if parents:
        raise CausalExecutionPackageV2Error("C0 must be a root commit")
    c0_tree = _tree_map(
        runner,
        c0_oid,
        object_format=object_format,
        context="complete C0 source tree",
    )
    for forbidden in (
        layout.receipt_relative_path,
        layout.external_anchor_relative_path,
    ):
        if forbidden in c0_tree:
            raise CausalExecutionPackageV2Error(
                "package receipt or external anchor appears in C0"
            )
    allowlist_entry = c0_tree.get(layout.allowlist_relative_path)
    policy_entry = c0_tree.get(layout.policy_relative_path)
    manifest_entry = c0_tree.get(layout.closure_manifest_relative_path)
    disclosure_entry = c0_tree.get(layout.disclosure_relative_path)
    if any(
        value is None
        for value in (allowlist_entry, policy_entry, manifest_entry, disclosure_entry)
    ):
        raise CausalExecutionPackageV2Error("C0 omits a required custody control")
    committed: dict[str, bytes] = {}
    total_bytes = 0
    for path, entry in c0_tree.items():
        raw = _committed_blob(
            runner,
            entry,
            object_format=object_format,
            context=f"C0 blob {path}",
        )
        live = _read_relative(layout, path, context=f"live C0 source {path}")
        if live != raw:
            raise CausalExecutionPackageV2Error(f"live source differs from C0: {path}")
        total_bytes += len(raw)
        if total_bytes > MAX_TOTAL_SOURCE_BYTES:
            raise CausalExecutionPackageV2Error(
                "C0 source tree exceeds its total byte cap"
            )
        committed[path] = raw
    allowlist_raw = committed[layout.allowlist_relative_path]
    paths = _parse_allowlist(layout, allowlist_raw)
    if set(paths) != set(c0_tree) or any(
        entry.object_type != "blob" or entry.mode not in GIT_MODES
        for entry in c0_tree.values()
    ):
        raise CausalExecutionPackageV2Error(
            "C0 tree is not exactly the regular-file source allowlist"
        )
    manifest_raw = committed[layout.closure_manifest_relative_path]
    manifest, closure_summaries, memberships = _closure_records(
        layout,
        manifest_raw,
        c0_tree=c0_tree,
        committed=committed,
        allowlisted_paths=set(paths),
    )
    policy_raw = committed[layout.policy_relative_path]
    policy = _validate_policy(
        layout,
        policy_raw,
        allowlist_raw=allowlist_raw,
        allowlisted_paths=paths,
        manifest_raw=manifest_raw,
        manifest=manifest,
        closure_summaries=closure_summaries,
        c0_tree=c0_tree,
        committed=committed,
    )
    disclosure_closures = sorted(
        identifier
        for identifier, members in memberships.items()
        if layout.disclosure_relative_path in members
    )
    disclosure = _disclosure_binding(
        layout,
        committed[layout.disclosure_relative_path],
        closure_ids=disclosure_closures,
    )
    inventory = [
        {
            "byte_count": len(committed[path]),
            "git_mode": c0_tree[path].mode,
            "git_oid": c0_tree[path].oid,
            "path": path,
            "sha256": sha256_bytes(committed[path]),
        }
        for path in paths
    ]
    source_custody = {
        "allowlist": {
            "byte_count": len(allowlist_raw),
            "entry_count": len(paths),
            "inventory_sha256": sha256_bytes(canonical_json_bytes(inventory)),
            "path": layout.allowlist_relative_path,
            "sha256": sha256_bytes(allowlist_raw),
        },
        "policy": {
            "byte_count": len(policy_raw),
            "path": layout.policy_relative_path,
            "schema": POLICY_SCHEMA,
            "sha256": sha256_bytes(policy_raw),
            "status": policy["status"],
            "version": CONTROL_VERSION,
        },
        "required_closure_manifest": {
            "byte_count": len(manifest_raw),
            "closure_count": len(closure_summaries),
            "path": layout.closure_manifest_relative_path,
            "schema": manifest["schema"],
            "sha256": sha256_bytes(manifest_raw),
            "version": manifest["version"],
        },
        "closures": closure_summaries,
        "source_release_boundary": dict(policy["source_release_boundary"]),
        "source_tree_path_count": len(c0_tree),
    }
    _require_exact_keys(
        source_custody,
        SOURCE_CUSTODY_KEYS,
        context="computed source custody",
    )
    return {
        "c0": {
            "commit_oid": c0_oid,
            "tree_oid": tree_oid,
            "git_object_format": object_format,
            "parent_count": 0,
            "root_commit": True,
        },
        "committed": committed,
        "disclosure": disclosure,
        "head_oid": head_oid,
        "memberships": memberships,
        "object_format": object_format,
        "source_custody": source_custody,
        "tree": c0_tree,
    }


def _protocol_binding(layout: ExecutionPackageLayout) -> dict[str, Any]:
    raw = _read_relative(
        layout,
        layout.protocol_relative_path,
        context="causal protocol v2",
        byte_limit=MAX_JSON_BYTES,
    )
    envelope = _parse_canonical_json(raw, context="causal protocol v2")
    _require_exact_keys(
        envelope,
        {"protocol", "protocol_sha256", "protocol_sha256_scope"},
        context="causal protocol envelope",
    )
    protocol = envelope["protocol"]
    if (
        type(protocol) is not dict
        or sha256_bytes(raw) != layout.protocol_file_sha256
        or envelope["protocol_sha256"] != layout.protocol_sha256
        or envelope["protocol_sha256"] != sha256_record(protocol)
        or envelope["protocol_sha256_scope"] != PROTOCOL_SHA256_SCOPE
        or protocol.get("schema") != PROTOCOL_SCHEMA
        or protocol.get("status") != PROTOCOL_STATUS
        or protocol.get("version") != VERSION
    ):
        raise CausalExecutionPackageV2Error(
            "frozen causal protocol v2 identity changed"
        )
    return {
        "file_byte_count": len(raw),
        "file_sha256": sha256_bytes(raw),
        "path": layout.protocol_relative_path,
        "protocol_sha256": envelope["protocol_sha256"],
        "schema": protocol["schema"],
        "status": protocol["status"],
        "version": VERSION,
    }


def _protocol_receipt_binding(layout: ExecutionPackageLayout) -> dict[str, Any]:
    raw = _read_relative(
        layout,
        layout.protocol_receipt_relative_path,
        context="causal protocol v2 verification receipt",
        byte_limit=MAX_JSON_BYTES,
    )
    envelope = _parse_canonical_json(
        raw,
        context="causal protocol v2 verification receipt",
    )
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="causal protocol receipt envelope",
    )
    record = envelope["record"]
    if (
        type(record) is not dict
        or sha256_bytes(raw) != layout.protocol_receipt_file_sha256
        or envelope["record_sha256"] != layout.protocol_receipt_record_sha256
        or envelope["record_sha256"] != sha256_record(record)
        or envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record.get("schema") != PROTOCOL_RECEIPT_SCHEMA
        or record.get("status") != PROTOCOL_RECEIPT_STATUS
        or record.get("version") != VERSION
        or record.get("protocol_file_sha256") != layout.protocol_file_sha256
        or record.get("protocol_sha256") != layout.protocol_sha256
    ):
        raise CausalExecutionPackageV2Error(
            "causal protocol v2 verification receipt identity changed"
        )
    return {
        "file_byte_count": len(raw),
        "file_sha256": sha256_bytes(raw),
        "path": layout.protocol_receipt_relative_path,
        "record_sha256": envelope["record_sha256"],
        "schema": record["schema"],
        "status": record["status"],
        "version": VERSION,
    }


def _preflight_binding(
    layout: ExecutionPackageLayout,
) -> tuple[dict[str, Any], dict[str, Any]]:
    raw = _read_relative(
        layout,
        layout.preflight_relative_path,
        context="Protocol-M preflight v2 receipt",
        byte_limit=MAX_JSON_BYTES,
    )
    envelope = _parse_canonical_json(raw, context="Protocol-M preflight v2 receipt")
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="Protocol-M preflight envelope",
    )
    record = _require_exact_keys(
        envelope["record"],
        {
            "adapter",
            "campaign_a_custody",
            "checks",
            "execution_census",
            "gate_identity",
            "masked_plan_sha256",
            "nonclaims",
            "protocol",
            "schema",
            "source_binding",
            "status",
            "version",
        },
        context="Protocol-M preflight record",
    )
    record_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="Protocol-M preflight record SHA-256",
    )
    expected_census = {
        "certifier_invocation_count": 0,
        "frozen_masked_outcome_count": 0,
        "gate_evaluation_count": 0,
        "gate_instantiation_count": 0,
        "masked_producer_invocation_count": 0,
        "solver_invocation_count": 0,
    }
    source = _require_exact_keys(
        record["source_binding"],
        {
            "file_count",
            "files",
            "primary_execution_source_file_count",
            "primary_execution_source_path_set_sha256",
            "schema",
            "source_binding_sha256",
            "source_binding_sha256_scope",
            "version",
        },
        context="Protocol-M preflight source binding",
    )
    files = source["files"]
    if (
        envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record_sha256 != sha256_record(record)
        or record["schema"] != PREFLIGHT_SCHEMA
        or record["status"] != PREFLIGHT_STATUS
        or record["version"] != VERSION
        or record["execution_census"] != expected_census
        or record["masked_plan_sha256"] != MASKED_PLAN_SHA256
        or type(files) is not list
        or source["file_count"] != len(files)
        or source["file_count"] != layout.expected_preflight_source_file_count
        or source["schema"]
        != "waferqeq.experiment017-masked-execution-preflight-source-binding"
        or source["version"] != VERSION
        or source["source_binding_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-files-schema-and-version-v2"
        or source["source_binding_sha256"]
        != sha256_record(
            {
                "files": files,
                "schema": source["schema"],
                "version": source["version"],
            }
        )
    ):
        raise CausalExecutionPackageV2Error(
            "Protocol-M preflight lost its outcome-blind source binding"
        )
    paths: list[str] = []
    for index, value in enumerate(files):
        item = _require_exact_keys(
            value,
            {"byte_count", "path", "sha256"},
            context=f"Protocol-M preflight source {index}",
        )
        path = _canonical_relative_path(
            item["path"],
            context=f"Protocol-M preflight source {index}",
        ).as_posix()
        source_raw = _read_relative(
            layout,
            path,
            context=f"Protocol-M preflight source {index}",
        )
        if item["byte_count"] != len(source_raw) or item["sha256"] != sha256_bytes(
            source_raw
        ):
            raise CausalExecutionPackageV2Error(
                f"Protocol-M preflight source changed: {path}"
            )
        paths.append(path)
    if paths != sorted(paths) or len(paths) != len(set(paths)):
        raise CausalExecutionPackageV2Error(
            "Protocol-M preflight source paths are not sorted and unique"
        )
    gate = _require_exact_keys(
        record["gate_identity"],
        {"record", "sha256", "sha256_scope"},
        context="Protocol-M gate identity",
    )
    adapter = record["adapter"]
    if (
        type(adapter) is not dict
        or adapter.get("cell_count") != 1120
        or gate["sha256"] != MASKED_GATE_IDENTITY_SHA256
        or gate["sha256"] != sha256_record(gate["record"])
    ):
        raise CausalExecutionPackageV2Error(
            "Protocol-M gate or template denominator changed"
        )
    projection = {
        "file_byte_count": len(raw),
        "file_sha256": sha256_bytes(raw),
        "path": layout.preflight_relative_path,
        "record_sha256": record_sha256,
        "schema": PREFLIGHT_SCHEMA,
        "status": PREFLIGHT_STATUS,
        "version": VERSION,
        "execution_census": dict(expected_census),
        "source_binding_file_count": source["file_count"],
        "source_binding_sha256": source["source_binding_sha256"],
        "gate_identity_sha256": gate["sha256"],
        "validated_spec_template_count": adapter["cell_count"],
        "masked_plan_sha256": record["masked_plan_sha256"],
    }
    _require_exact_keys(
        projection,
        PREFLIGHT_PROJECTION_KEYS,
        context="Protocol-M package projection",
    )
    return projection, {"paths": paths, "receipt_raw": raw}


def _current_runtime_scalar_identity() -> dict[str, str]:
    try:
        numpy_version = distribution_version("numpy")
        scipy_version = distribution_version("scipy")
    except PackageNotFoundError as error:
        raise CausalExecutionPackageV2Error(
            "NumPy and SciPy distributions are required for runtime identity"
        ) from error
    cache_tag = sys.implementation.cache_tag
    if type(cache_tag) is not str or not cache_tag:
        raise CausalExecutionPackageV2Error(
            "current Python cache tag is empty or unavailable"
        )
    identity = {
        "highs_version": EXPECTED_HIGHS_VERSION,
        "numpy_version": numpy_version,
        "platform_architecture": platform.architecture()[0],
        "platform_machine": platform.machine(),
        "platform_release": platform.release(),
        "platform_system": platform.system(),
        "python_byteorder": sys.byteorder,
        "python_cache_tag": cache_tag,
        "python_compiler": platform.python_compiler(),
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "schema": "waferqeq.deterministic-runtime-environment",
        "scipy_solver_api": EXPECTED_SCIPY_SOLVER_API,
        "scipy_version": scipy_version,
    }
    if any(
        type(value_item) is not str or not value_item
        for value_item in identity.values()
    ):
        raise CausalExecutionPackageV2Error(
            "current runtime environment contains an empty identity"
        )
    return identity


def _validate_runtime_environment(value: object) -> dict[str, Any]:
    environment = _require_exact_keys(
        value,
        {
            "deterministic_process_environment",
            "deterministic_solver_options",
            "environment_sha256",
            "highs_version",
            "numpy_version",
            "platform_architecture",
            "platform_machine",
            "platform_release",
            "platform_system",
            "python_byteorder",
            "python_cache_tag",
            "python_compiler",
            "python_implementation",
            "python_version",
            "schema",
            "scipy_solver_api",
            "scipy_version",
            "version",
        },
        context="deterministic runtime environment",
    )
    body = dict(environment)
    digest = body.pop("environment_sha256")
    current_identity = _current_runtime_scalar_identity()
    scalar_keys = set(body) - {
        "deterministic_process_environment",
        "deterministic_solver_options",
        "version",
    }
    if (
        environment["schema"] != "waferqeq.deterministic-runtime-environment"
        or environment["version"] != 2
        or not _matches_exact_typed_value(
            environment["deterministic_process_environment"],
            REQUIRED_PROCESS_ENVIRONMENT,
        )
        or not _matches_exact_typed_value(
            environment["deterministic_solver_options"],
            DETERMINISTIC_SOLVER_OPTIONS,
        )
        or any(
            type(environment[key]) is not str or not environment[key]
            for key in scalar_keys
        )
        or any(
            environment[key] != expected for key, expected in current_identity.items()
        )
        or digest != sha256_record(body)
    ):
        raise CausalExecutionPackageV2Error(
            "deterministic runtime environment identity changed"
        )
    return environment


def _validate_runner_closure(
    layout: ExecutionPackageLayout,
    value: object,
) -> tuple[dict[str, Any], set[str]]:
    closure = _require_exact_keys(
        value,
        {
            "closure_sha256",
            "closure_sha256_scope",
            "file_count",
            "files",
            "runtime_environment",
        },
        context="runner execution source closure",
    )
    files = closure["files"]
    if (
        type(files) is not list
        or closure["file_count"] != len(files)
        or closure["file_count"] != layout.expected_runner_source_file_count
    ):
        raise CausalExecutionPackageV2Error(
            "runner execution source denominator changed"
        )
    paths: list[str] = []
    for index, value_item in enumerate(files):
        item = _require_exact_keys(
            value_item,
            {"byte_count", "path", "sha256"},
            context=f"runner source {index}",
        )
        path = _canonical_relative_path(
            item["path"],
            context=f"runner source {index}",
        ).as_posix()
        raw = _read_relative(layout, path, context=f"runner source {index}")
        if item["byte_count"] != len(raw) or item["sha256"] != sha256_bytes(raw):
            raise CausalExecutionPackageV2Error(f"runner source changed: {path}")
        paths.append(path)
    if paths != sorted(paths) or len(paths) != len(set(paths)):
        raise CausalExecutionPackageV2Error(
            "runner source paths are not sorted and unique"
        )
    environment = _validate_runtime_environment(closure["runtime_environment"])
    payload = {"files": files, "runtime_environment": environment}
    if closure[
        "closure_sha256_scope"
    ] != RUNNER_CLOSURE_SHA256_SCOPE or _require_sha256(
        closure["closure_sha256"],
        context="runner execution closure SHA-256",
    ) != sha256_record(payload):
        raise CausalExecutionPackageV2Error(
            "runner execution source closure digest changed"
        )
    return closure, set(paths)


def _run_bounded_subprocess(
    command: tuple[str, ...],
    *,
    cwd: Path,
    environment: Mapping[str, str],
    timeout_seconds: int,
    stdout_limit: int,
    stderr_limit: int,
    context: str,
) -> bytes:
    with (
        tempfile.TemporaryFile() as stdout_file,
        tempfile.TemporaryFile() as stderr_file,
    ):
        completed = subprocess.run(
            command,
            cwd=cwd,
            env=dict(environment),
            stdin=subprocess.DEVNULL,
            stdout=stdout_file,
            stderr=stderr_file,
            check=False,
            timeout=timeout_seconds,
        )
        stdout_size = os.fstat(stdout_file.fileno()).st_size
        stderr_size = os.fstat(stderr_file.fileno()).st_size
        if stdout_size <= 0 or stdout_size > stdout_limit or stderr_size > stderr_limit:
            raise CausalExecutionPackageV2Error(
                f"{context} output is empty or exceeds custody caps"
            )
        stdout_file.seek(0)
        stderr_file.seek(0)
        stdout = stdout_file.read(stdout_limit + 1)
        stderr = stderr_file.read(stderr_limit + 1)
    if completed.returncode != 0 or stderr:
        detail = stderr.decode("utf-8", errors="replace").strip()
        raise CausalExecutionPackageV2Error(
            f"{context} failed or wrote stderr: {detail}"
        )
    return stdout


def _run_plan_once(layout: ExecutionPackageLayout) -> bytes:
    observed = {key: os.environ.get(key) for key in REQUIRED_PROCESS_ENVIRONMENT}
    if observed != REQUIRED_PROCESS_ENVIRONMENT:
        mismatches = [
            key
            for key, expected in REQUIRED_PROCESS_ENVIRONMENT.items()
            if observed[key] != expected
        ]
        raise CausalExecutionPackageV2Error(
            "deterministic process environment is not pinned: " + ", ".join(mismatches)
        )
    runner = _contained_path(
        layout,
        layout.runner_relative_path,
        context="causal runner v2",
    )
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return _run_bounded_subprocess(
        (sys.executable, "-I", str(runner), "plan"),
        cwd=layout.root,
        environment=environment,
        timeout_seconds=PLAN_TIMEOUT_SECONDS,
        stdout_limit=MAX_JSON_BYTES,
        stderr_limit=MAX_PLAN_STDERR_BYTES,
        context="outcome-free causal runner v2 plan",
    )


def _capture_plan_before_mint(
    provider: PlanProvider,
    *,
    expected_plan_sha256: str,
) -> PlanProvider:
    expected = _require_sha256(
        expected_plan_sha256,
        context="source-boundary runner-plan SHA-256",
    )
    try:
        first = provider()
        second = provider()
    except CausalExecutionPackageV2Error:
        raise
    except Exception as error:
        raise CausalExecutionPackageV2Error(
            "causal runner plan provider failed before mint census"
        ) from error
    if type(first) is not bytes or type(second) is not bytes or first != second:
        raise CausalExecutionPackageV2Error(
            "causal runner plan is not byte-stable before mint census"
        )
    if sha256_bytes(first) != expected:
        raise CausalExecutionPackageV2Error(
            "causal runner plan digest differs from the public C0 boundary"
        )
    _parse_canonical_json(
        first,
        context="pre-mint causal runner v2 plan",
    )
    captured = iter((first, second))

    def replay() -> bytes:
        try:
            return next(captured)
        except StopIteration as error:
            raise CausalExecutionPackageV2Error(
                "captured causal runner plan was consumed unexpectedly"
            ) from error

    return replay


def _dry_plan_binding(
    layout: ExecutionPackageLayout,
    provider: PlanProvider,
    *,
    preflight: Mapping[str, Any],
    expected_plan_sha256: str,
) -> tuple[dict[str, Any], dict[str, Any], set[str]]:
    try:
        first = provider()
        second = provider()
    except CausalExecutionPackageV2Error:
        raise
    except Exception as error:
        raise CausalExecutionPackageV2Error(
            "causal runner plan provider failed closed"
        ) from error
    if type(first) is not bytes or type(second) is not bytes or first != second:
        raise CausalExecutionPackageV2Error(
            "causal runner dry-plan stdout is not byte-stable across two calls"
        )
    if sha256_bytes(first) != _require_sha256(
        expected_plan_sha256,
        context="source-boundary runner-plan SHA-256",
    ):
        raise CausalExecutionPackageV2Error(
            "causal runner plan digest differs from the public C0 boundary"
        )
    plan = _parse_canonical_json(
        first,
        context="causal runner v2 dry plan",
    )
    _require_exact_keys(
        plan,
        {
            "claim_boundary",
            "execution_modes",
            "execution_source_closure",
            "masked_execution_readiness",
            "pair_custody",
            "protocol_file_sha256",
            "protocol_sha256",
            "status",
        },
        context="causal runner v2 dry plan",
    )
    if (
        not _matches_exact_typed_value(
            plan["execution_modes"],
            list(EXPECTED_DESIGNS),
        )
        or plan["status"] != "causal-followup-dry-plan-verified"
        or plan["protocol_file_sha256"] != layout.protocol_file_sha256
        or plan["protocol_sha256"] != layout.protocol_sha256
        or not _matches_exact_typed_value(
            plan["claim_boundary"],
            RUNNER_CLAIM_BOUNDARY,
        )
        or not _matches_exact_typed_value(
            plan["pair_custody"],
            RUNNER_PAIR_CUSTODY,
        )
    ):
        raise CausalExecutionPackageV2Error(
            "causal runner designs, protocol, or claim boundary changed"
        )
    closure, paths = _validate_runner_closure(
        layout,
        plan["execution_source_closure"],
    )
    readiness = _require_exact_keys(
        plan["masked_execution_readiness"],
        {
            "execution_census",
            "gate_identity_sha256",
            "outcomes_observed",
            "receipt_file_sha256",
            "record_sha256",
            "source_binding_sha256",
            "status",
            "validated_spec_template_count",
        },
        context="runner Protocol-M readiness",
    )
    if readiness != {
        "execution_census": preflight["execution_census"],
        "gate_identity_sha256": preflight["gate_identity_sha256"],
        "outcomes_observed": False,
        "receipt_file_sha256": preflight["file_sha256"],
        "record_sha256": preflight["record_sha256"],
        "source_binding_sha256": preflight["source_binding_sha256"],
        "status": MASKED_READINESS_STATUS,
        "validated_spec_template_count": preflight["validated_spec_template_count"],
    }:
        raise CausalExecutionPackageV2Error(
            "runner Protocol-M readiness differs from the retained preflight"
        )
    return (
        {
            "byte_count": len(first),
            "byte_stable_replay_count": 2,
            "designs": list(EXPECTED_DESIGNS),
            "dry_plan_sha256": sha256_bytes(first),
            "execution_source_closure_file_count": closure["file_count"],
            "execution_source_closure_sha256": closure["closure_sha256"],
            "path": layout.runner_relative_path,
            "status": plan["status"],
        },
        plan,
        paths,
    )


def _component_records(
    layout: ExecutionPackageLayout,
    components: tuple[tuple[str, str], ...],
    *,
    context: str,
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for role, path in components:
        if type(role) is not str or not role:
            raise CausalExecutionPackageV2Error(f"{context} role is invalid")
        raw = _read_relative(layout, path, context=f"{context} {role}")
        result.append(
            {
                "byte_count": len(raw),
                "path": path,
                "role": role,
                "sha256": sha256_bytes(raw),
            }
        )
    return result


def _package_source_binding(
    layout: ExecutionPackageLayout,
    *,
    runner_closure: Mapping[str, Any],
    runner_paths: set[str],
    memberships: Mapping[str, set[str]],
    c0_paths: set[str],
) -> dict[str, Any]:
    phase3_paths = {path for _role, path in layout.phase3_components}
    portfolio_paths = {path for _role, path in layout.portfolio_components}
    if (
        runner_paths & phase3_paths
        or runner_paths & portfolio_paths
        or phase3_paths & portfolio_paths
    ):
        raise CausalExecutionPackageV2Error(
            "runner, Phase-3, and portfolio functional closures overlap"
        )
    functional_union = runner_paths | phase3_paths | portfolio_paths
    expected_count = layout.expected_runner_source_file_count + 14 + 5
    if len(functional_union) != expected_count:
        raise CausalExecutionPackageV2Error(
            "functional source union denominator changed"
        )
    control_paths = {
        layout.allowlist_relative_path,
        layout.policy_relative_path,
        layout.closure_manifest_relative_path,
    }
    explicit_inventory = c0_paths - control_paths
    support_paths = explicit_inventory - functional_union
    expected_memberships = {
        RUNNER_CLOSURE_ID: runner_paths,
        SUPPORT_CLOSURE_ID: support_paths,
        PHASE3_CLOSURE_ID: phase3_paths,
        PORTFOLIO_CLOSURE_ID: portfolio_paths,
    }
    if (
        not control_paths.issubset(c0_paths)
        or functional_union & control_paths
        or not support_paths
        or ".gitattributes" not in support_paths
        or set(memberships) != set(expected_memberships)
        or any(
            memberships[identifier] != expected
            for identifier, expected in expected_memberships.items()
        )
        or set().union(*memberships.values()) != explicit_inventory
    ):
        raise CausalExecutionPackageV2Error(
            "authoritative closure G0 four-partition changed"
        )
    closure_values = list(memberships.values())
    if any(
        closure_values[left] & closure_values[right]
        for left in range(len(closure_values))
        for right in range(left + 1, len(closure_values))
    ):
        raise CausalExecutionPackageV2Error(
            "authoritative G0 closures are not pairwise disjoint"
        )
    closure_ids = {
        "nonfunctional_support": SUPPORT_CLOSURE_ID,
        "phase3": PHASE3_CLOSURE_ID,
        "runner_execution": RUNNER_CLOSURE_ID,
        "sealed_portfolio": PORTFOLIO_CLOSURE_ID,
    }
    phase3 = _component_records(
        layout,
        layout.phase3_components,
        context="Phase-3 source",
    )
    portfolio = _component_records(
        layout,
        layout.portfolio_components,
        context="sealed portfolio file",
    )
    body = {
        "closure_ids": closure_ids,
        "functional_union_file_count": len(functional_union),
        "functional_union_path_set_sha256": sha256_record(sorted(functional_union)),
        "phase3_file_count": len(phase3),
        "phase3_files": phase3,
        "portfolio_file_count": len(portfolio),
        "portfolio_files": portfolio,
        "receipt_path_excluded": layout.receipt_relative_path,
        "runner_execution_source_closure_file_count": runner_closure["file_count"],
        "runner_execution_source_closure_sha256": runner_closure["closure_sha256"],
        "schema": SOURCE_BINDING_SCHEMA,
        "version": VERSION,
    }
    return {
        **body,
        "source_binding_sha256": sha256_record(body),
        "source_binding_sha256_scope": (
            "sha256-of-canonical-disjoint-runner-phase3-portfolio-binding-v2"
        ),
    }


def _scan_json_paths(
    layout: ExecutionPackageLayout,
) -> tuple[list[tuple[str, bool]], int]:
    root = layout.root.resolve(strict=True)
    paths: list[tuple[str, bool]] = []
    total_bytes = 0
    entries_seen = 0
    for relative_root in layout.outcome_scan_roots:
        scan_schema = relative_root in layout.outcome_schema_scan_roots
        parsed = _canonical_relative_path(
            relative_root,
            context="bounded outcome scan root",
        )
        candidate = root.joinpath(*parsed.parts)
        if not os.path.lexists(candidate):
            continue
        metadata = os.lstat(candidate)
        if (
            not stat.S_ISDIR(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or (getattr(metadata, "st_file_attributes", 0) & 0x400)
        ):
            raise CausalExecutionPackageV2Error(
                f"bounded outcome scan root is not a plain directory: {relative_root}"
            )
        stack = [candidate]
        while stack:
            directory = stack.pop()
            try:
                entries = sorted(os.scandir(directory), key=lambda item: item.name)
            except OSError as error:
                raise CausalExecutionPackageV2Error(
                    "bounded outcome scan directory could not be read"
                ) from error
            for entry in entries:
                entries_seen += 1
                if entries_seen > MAX_SCAN_ENTRIES:
                    raise CausalExecutionPackageV2Error(
                        "bounded outcome scan exceeded its directory-entry budget"
                    )
                path = Path(entry.path)
                relative = path.relative_to(root).as_posix()
                _canonical_relative_path(
                    relative,
                    context="bounded outcome scan entry",
                )
                entry_metadata = os.lstat(path)
                if stat.S_ISLNK(entry_metadata.st_mode) or (
                    getattr(entry_metadata, "st_file_attributes", 0) & 0x400
                ):
                    raise CausalExecutionPackageV2Error(
                        f"bounded outcome scan found a link or reparse point: {relative}"
                    )
                if stat.S_ISDIR(entry_metadata.st_mode):
                    stack.append(path)
                    continue
                if not stat.S_ISREG(entry_metadata.st_mode):
                    raise CausalExecutionPackageV2Error(
                        f"bounded outcome scan found a special file: {relative}"
                    )
                if path.suffix != ".json" or relative == layout.receipt_relative_path:
                    continue
                filename_match = CAUSAL_OUTCOME_BASENAME_PATTERN.fullmatch(path.name)
                if not scan_schema and filename_match is None:
                    continue
                total_bytes += entry_metadata.st_size
                paths.append((relative, scan_schema))
                if len(paths) > MAX_SCAN_FILES or total_bytes > MAX_SCAN_BYTES:
                    raise CausalExecutionPackageV2Error(
                        "bounded outcome scan exceeded its explicit JSON budget"
                    )
    paths.sort(key=lambda item: item[0])
    return paths, total_bytes


def _contains_causal_shard_schema(raw: bytes, *, context: str) -> bool:
    try:
        value = json.loads(
            raw.decode("utf-8-sig"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=lambda token: token,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CausalExecutionPackageV2Error(
            f"{context} is not bounded UTF-8 JSON"
        ) from error
    stack: list[tuple[object, int]] = [(value, 1)]
    nodes = 0
    while stack:
        current, depth = stack.pop()
        nodes += 1
        if depth > MAX_JSON_DEPTH or nodes > MAX_JSON_NODES:
            raise CausalExecutionPackageV2Error(
                f"{context} exceeds its JSON structure budget"
            )
        if type(current) is dict:
            if current.get("schema") == CAUSAL_SHARD_SCHEMA:
                return True
            stack.extend((item, depth + 1) for item in current.values())
        elif type(current) is list:
            stack.extend((item, depth + 1) for item in current)
    return False


def _mint_time_census(layout: ExecutionPackageLayout) -> dict[str, Any]:
    receipt = _contained_path(
        layout,
        layout.receipt_relative_path,
        context="package receipt",
        must_exist=False,
    )
    if receipt.exists() or receipt.is_symlink():
        raise CausalExecutionPackageV2Error(
            "candidate mint refuses an existing package receipt"
        )
    matching_filename_paths: list[str] = []
    matching_schema_paths: list[str] = []
    paths, total_bytes = _scan_json_paths(layout)
    for relative, scan_schema in paths:
        if CAUSAL_OUTCOME_BASENAME_PATTERN.fullmatch(PurePosixPath(relative).name):
            matching_filename_paths.append(relative)
        if scan_schema:
            raw = _read_relative(
                layout,
                relative,
                context=f"bounded mint census JSON {relative}",
                byte_limit=MAX_JSON_BYTES,
            )
            if _contains_causal_shard_schema(
                raw,
                context=f"bounded mint census JSON {relative}",
            ):
                matching_schema_paths.append(relative)
    if matching_filename_paths or matching_schema_paths:
        raise CausalExecutionPackageV2Error(
            "causal outcome material already exists in the bounded mint scopes"
        )
    body = {
        "causal_outcome_basename_pattern": CAUSAL_OUTCOME_BASENAME_PATTERN.pattern,
        "causal_shard_schema": CAUSAL_SHARD_SCHEMA,
        "external_receipt_hash_anchor_required_before_first_outcome": True,
        "json_file_count_scanned": len(paths),
        "json_total_bytes_scanned": total_bytes,
        "matching_filename_count": 0,
        "matching_filename_paths": [],
        "matching_schema_count": 0,
        "matching_schema_paths": [],
        "filename_scan_roots": list(layout.outcome_scan_roots),
        "outside_scan_roots_zero_outcomes_claimed": False,
        "receipt_path_excluded": layout.receipt_relative_path,
        "scan_file_limit": MAX_SCAN_FILES,
        "scan_roots": list(layout.outcome_scan_roots),
        "scan_total_byte_limit": MAX_SCAN_BYTES,
        "schema_scan_roots": list(layout.outcome_schema_scan_roots),
        "schema": MINT_CENSUS_SCHEMA,
        "status": "zero-causal-outcome-shards-in-bounded-scopes-at-mint-time",
        "version": VERSION,
    }
    return {
        **body,
        "census_sha256": sha256_record(body),
        "census_sha256_scope": (
            "sha256-of-canonical-explicit-scope-mint-census-without-digests-v2"
        ),
    }


def _validate_retained_census(
    layout: ExecutionPackageLayout,
    value: object,
) -> dict[str, Any]:
    census = _require_exact_keys(
        value,
        {
            "causal_outcome_basename_pattern",
            "causal_shard_schema",
            "census_sha256",
            "census_sha256_scope",
            "external_receipt_hash_anchor_required_before_first_outcome",
            "json_file_count_scanned",
            "json_total_bytes_scanned",
            "matching_filename_count",
            "matching_filename_paths",
            "matching_schema_count",
            "matching_schema_paths",
            "filename_scan_roots",
            "outside_scan_roots_zero_outcomes_claimed",
            "receipt_path_excluded",
            "scan_file_limit",
            "scan_roots",
            "scan_total_byte_limit",
            "schema_scan_roots",
            "schema",
            "status",
            "version",
        },
        context="retained mint-time census",
    )
    body = dict(census)
    digest = body.pop("census_sha256")
    scope = body.pop("census_sha256_scope")
    if (
        census["causal_outcome_basename_pattern"]
        != CAUSAL_OUTCOME_BASENAME_PATTERN.pattern
        or census["causal_shard_schema"] != CAUSAL_SHARD_SCHEMA
        or census["external_receipt_hash_anchor_required_before_first_outcome"]
        is not True
        or _require_int(
            census["json_file_count_scanned"],
            context="mint census JSON file count",
        )
        > MAX_SCAN_FILES
        or _require_int(
            census["json_total_bytes_scanned"],
            context="mint census JSON bytes",
        )
        > MAX_SCAN_BYTES
        or census["matching_filename_count"] != 0
        or census["matching_filename_paths"] != []
        or census["matching_schema_count"] != 0
        or census["matching_schema_paths"] != []
        or census["filename_scan_roots"] != list(layout.outcome_scan_roots)
        or census["outside_scan_roots_zero_outcomes_claimed"] is not False
        or census["receipt_path_excluded"] != layout.receipt_relative_path
        or census["scan_file_limit"] != MAX_SCAN_FILES
        or census["scan_roots"] != list(layout.outcome_scan_roots)
        or census["scan_total_byte_limit"] != MAX_SCAN_BYTES
        or census["schema_scan_roots"] != list(layout.outcome_schema_scan_roots)
        or census["schema"] != MINT_CENSUS_SCHEMA
        or census["status"]
        != "zero-causal-outcome-shards-in-bounded-scopes-at-mint-time"
        or census["version"] != VERSION
        or scope != "sha256-of-canonical-explicit-scope-mint-census-without-digests-v2"
        or digest != sha256_record(body)
    ):
        raise CausalExecutionPackageV2Error(
            "retained bounded mint-time census is inconsistent"
        )
    return census


def _build_record(
    layout: ExecutionPackageLayout,
    *,
    plan_provider: PlanProvider,
    c0: Mapping[str, Any],
    mint_census: Mapping[str, Any],
) -> dict[str, Any]:
    protocol = _protocol_binding(layout)
    protocol_receipt = _protocol_receipt_binding(layout)
    preflight, preflight_evidence = _preflight_binding(layout)
    runner, plan, runner_paths = _dry_plan_binding(
        layout,
        plan_provider,
        preflight=preflight,
        expected_plan_sha256=c0["source_custody"]["source_release_boundary"][
            "runner_plan_sha256"
        ],
    )
    preflight_paths = set(preflight_evidence["paths"])
    if (
        preflight_paths | {layout.preflight_relative_path} != runner_paths
        or layout.preflight_relative_path in preflight_paths
    ):
        raise CausalExecutionPackageV2Error(
            "runner closure is not exactly preflight sources plus its receipt"
        )
    source_binding = _package_source_binding(
        layout,
        runner_closure=plan["execution_source_closure"],
        runner_paths=runner_paths,
        memberships=c0["memberships"],
        c0_paths=set(c0["tree"]),
    )
    census = _validate_retained_census(layout, dict(mint_census))
    record = {
        "c0_source_commit": dict(c0["c0"]),
        "campaign_a_administrative_custody_disclosure": dict(c0["disclosure"]),
        "checks": dict(PACKAGE_CHECKS),
        "claim_boundary": {
            "authenticity_established_by_self_hash": False,
            "causal_outcomes_observed_by_package_verifier": False,
            "compiler_or_fabric_execution_verified": False,
            "evidence_eligible": False,
            "external_hash_anchor_required_before_first_outcome": True,
            "package_receipt_present_in_c0": False,
            "physical_wse3_execution_verified": False,
            "scientific_result_established": False,
        },
        "designs": list(EXPECTED_DESIGNS),
        "deterministic_runtime_environment": plan["execution_source_closure"][
            "runtime_environment"
        ],
        "execution_census": {
            "causal_outcome_shard_count_at_mint": 0,
            "causal_runner_plan_command_count": 2,
            "causal_runner_run_command_count": 0,
            "optimizer_invocation_count": 0,
            "solver_invocation_count": 0,
        },
        "mint_time_causal_outcome_census": census,
        "package_source_binding": source_binding,
        "protocol": protocol,
        "protocol_m_preflight_receipt": preflight,
        "protocol_verification_receipt": protocol_receipt,
        "runner": runner,
        "schema": RECEIPT_SCHEMA,
        "self_hash_security_scope": SELF_HASH_SECURITY_SCOPE,
        "source_custody": dict(c0["source_custody"]),
        "status": PACKAGE_STATUS,
        "version": VERSION,
    }
    _require_exact_keys(record, PACKAGE_RECORD_KEYS, context="package v2 record")
    _require_exact_keys(
        record["c0_source_commit"],
        C0_BINDING_KEYS,
        context="package C0 source commit",
    )
    _require_exact_keys(
        record["source_custody"],
        SOURCE_CUSTODY_KEYS,
        context="package source custody",
    )
    _require_exact_keys(
        record["campaign_a_administrative_custody_disclosure"],
        DISCLOSURE_BINDING_KEYS,
        context="package sanitized disclosure",
    )
    _require_exact_keys(
        record["protocol_m_preflight_receipt"],
        PREFLIGHT_PROJECTION_KEYS,
        context="package Protocol-M projection",
    )
    return record


def _select_candidate_runtime(
    layout: ExecutionPackageLayout | None,
    plan_provider: PlanProvider | None,
    git_runner: GitRunner | None,
) -> tuple[ExecutionPackageLayout, PlanProvider, GitRunner]:
    selected = production_layout() if layout is None else layout
    _validate_layout(selected)
    if _uses_production_root(selected) and (
        plan_provider is not None or git_runner is not None
    ):
        raise CausalExecutionPackageV2Error(
            "dependency injection is forbidden on the production root"
        )
    provider = (
        (lambda: _run_plan_once(selected)) if plan_provider is None else plan_provider
    )
    runner = _subprocess_git_runner(selected) if git_runner is None else git_runner
    return selected, provider, runner


def build_candidate_envelope(
    *,
    layout: ExecutionPackageLayout | None = None,
    plan_provider: PlanProvider | None = None,
    git_runner: GitRunner | None = None,
) -> dict[str, Any]:
    """Build but never retain the C0-bound, outcome-free package envelope."""

    selected, provider, runner = _select_candidate_runtime(
        layout,
        plan_provider,
        git_runner,
    )
    receipt = _contained_path(
        selected,
        selected.receipt_relative_path,
        context="package receipt",
        must_exist=False,
    )
    if receipt.exists() or receipt.is_symlink():
        raise CausalExecutionPackageV2Error(
            "candidate emission refuses an existing package receipt"
        )
    c0 = _collect_c0_custody(
        selected,
        runner,
        expected_c0_oid=None,
        require_head=True,
    )
    captured_provider = _capture_plan_before_mint(
        provider,
        expected_plan_sha256=c0["source_custody"]["source_release_boundary"][
            "runner_plan_sha256"
        ],
    )
    census = _mint_time_census(selected)
    record = _build_record(
        selected,
        plan_provider=captured_provider,
        c0=c0,
        mint_census=census,
    )
    if (
        _mint_time_census(selected) != census
        or _collect_c0_custody(
            selected,
            runner,
            expected_c0_oid=c0["c0"]["commit_oid"],
            require_head=True,
        )["source_custody"]
        != c0["source_custody"]
        or receipt.exists()
        or receipt.is_symlink()
    ):
        raise CausalExecutionPackageV2Error(
            "C0 custody or bounded mint census changed during candidate build"
        )
    return {
        "record": record,
        "record_sha256": sha256_record(record),
        "record_sha256_scope": RECORD_SHA256_SCOPE,
    }


def candidate_receipt_bytes(
    *,
    layout: ExecutionPackageLayout | None = None,
    plan_provider: PlanProvider | None = None,
    git_runner: GitRunner | None = None,
) -> bytes:
    return (
        canonical_json_bytes(
            build_candidate_envelope(
                layout=layout,
                plan_provider=plan_provider,
                git_runner=git_runner,
            )
        )
        + b"\n"
    )


def _phase3_path(layout: ExecutionPackageLayout, role: str) -> str:
    matches = [
        path
        for retained_role, path in layout.phase3_components
        if retained_role == role
    ]
    if len(matches) != 1:
        raise CausalExecutionPackageV2Error(
            f"Phase-3 role must occur exactly once: {role}"
        )
    return matches[0]


def _validate_c1_transition(
    layout: ExecutionPackageLayout,
    runner: GitRunner,
    *,
    c0: Mapping[str, Any],
    receipt_raw: bytes,
) -> str:
    object_format, head = _repository_identity(layout, runner)
    if object_format != c0["object_format"]:
        raise CausalExecutionPackageV2Error(
            "Git object format changed between C0 and C1"
        )
    c0_oid = c0["c0"]["commit_oid"]
    c1_tree_oid, parents = _commit_metadata(
        runner,
        head,
        object_format=object_format,
        context="raw C1 commit query",
    )
    del c1_tree_oid
    if head == c0_oid or parents != [c0_oid]:
        raise CausalExecutionPackageV2Error(
            "C1 must be a distinct single-parent child of C0"
        )
    c1_tree = _tree_map(
        runner,
        head,
        object_format=object_format,
        context="complete C1 receipt tree",
    )
    if layout.external_anchor_relative_path in c1_tree:
        raise CausalExecutionPackageV2Error(
            "external anchor must remain outside C0 and C1"
        )
    package_entry = c1_tree.get(layout.receipt_relative_path)
    expected = dict(c0["tree"])
    if package_entry is not None:
        expected[layout.receipt_relative_path] = package_entry
    if (
        package_entry is None
        or package_entry.object_type != "blob"
        or package_entry.mode != "100644"
        or c1_tree != expected
    ):
        raise CausalExecutionPackageV2Error(
            "C1 is not exactly C0 plus one regular 100644 package receipt"
        )
    committed = _committed_blob(
        runner,
        package_entry,
        object_format=object_format,
        context="C1 package receipt",
    )
    if committed != receipt_raw:
        raise CausalExecutionPackageV2Error(
            "live package receipt differs from the C1 package blob"
        )
    return head


def _run_external_anchor_once(
    layout: ExecutionPackageLayout,
) -> Mapping[str, Any]:
    verifier = _contained_path(
        layout,
        _phase3_path(layout, "external-anchor-verifier"),
        context="external anchor v2 verifier",
    )
    anchor = _contained_path(
        layout,
        layout.external_anchor_relative_path,
        context="external anchor v2 receipt",
    )
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    raw = _run_bounded_subprocess(
        (sys.executable, "-I", str(verifier), "--anchor", str(anchor)),
        cwd=layout.root,
        environment=environment,
        timeout_seconds=ANCHOR_TIMEOUT_SECONDS,
        stdout_limit=MAX_ANCHOR_STDOUT_BYTES,
        stderr_limit=MAX_PLAN_STDERR_BYTES,
        context="external anchor v2 verification",
    )
    return _parse_canonical_json(
        raw,
        context="external anchor v2 verification",
    )


def _canonical_github_repository_url(value: object) -> str:
    if type(value) is not str:
        raise CausalExecutionPackageV2Error("GitHub repository URL must be exactly str")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as error:
        raise CausalExecutionPackageV2Error(
            "GitHub repository URL is malformed"
        ) from error
    parts = parsed.path.split("/")
    if (
        parsed.scheme != "https"
        or parsed.netloc != "github.com"
        or parsed.hostname != "github.com"
        or parsed.username is not None
        or parsed.password is not None
        or port is not None
        or parsed.query
        or parsed.fragment
        or len(parts) != 3
        or parts[0] != ""
        or not parts[1]
        or not parts[2].endswith(".git")
    ):
        raise CausalExecutionPackageV2Error(
            "external anchor did not report canonical GitHub HTTPS URL"
        )
    owner = parts[1]
    repository = parts[2][:-4]
    if (
        GITHUB_COMPONENT_PATTERN.fullmatch(owner) is None
        or GITHUB_COMPONENT_PATTERN.fullmatch(repository) is None
        or owner in {".", ".."}
        or repository in {".", ".."}
        or value != f"https://github.com/{owner}/{repository}.git"
    ):
        raise CausalExecutionPackageV2Error(
            "external anchor GitHub URL is not exact canonical form"
        )
    return value


def _validate_external_anchor(
    value: object,
    *,
    layout: ExecutionPackageLayout,
    receipt_raw: bytes,
    record_sha256: str,
    c0_oid: str,
    c1_oid: str,
) -> dict[str, Any]:
    summary = _require_exact_keys(
        value,
        {
            "anchor_file_sha256",
            "anchor_record_sha256",
            "c0_commit_oid",
            "c1_commit_oid",
            "checks",
            "external_verifier_source_sha256",
            "github_repository_url",
            "github_tag_ref",
            "package_receipt_file_sha256",
            "package_receipt_record_sha256",
            "schema",
            "status",
            "version",
        },
        context="external anchor v2 verification",
    )
    checks = _require_exact_keys(
        summary["checks"],
        set(EXTERNAL_ANCHOR_CHECKS),
        context="external anchor v2 checks",
    )
    expected_file_sha256 = sha256_bytes(receipt_raw)
    verifier_path = _phase3_path(layout, "external-anchor-verifier")
    verifier_raw = _read_relative(
        layout,
        verifier_path,
        context="external anchor v2 verifier source",
    )
    if (
        checks != EXTERNAL_ANCHOR_CHECKS
        or summary["schema"] != EXTERNAL_ANCHOR_VERIFICATION_SCHEMA
        or summary["status"] != EXTERNAL_ANCHOR_VERIFICATION_STATUS
        or summary["version"] != VERSION
        or _require_sha256(
            summary["package_receipt_file_sha256"],
            context="anchored package file SHA-256",
        )
        != expected_file_sha256
        or _require_sha256(
            summary["package_receipt_record_sha256"],
            context="anchored package record SHA-256",
        )
        != record_sha256
        or summary["c0_commit_oid"] != c0_oid
        or summary["c1_commit_oid"] != c1_oid
        or _require_sha256(
            summary["external_verifier_source_sha256"],
            context="external verifier source SHA-256",
        )
        != sha256_bytes(verifier_raw)
        or summary["github_tag_ref"] != TAG_PREFIX + expected_file_sha256
    ):
        raise CausalExecutionPackageV2Error(
            "external anchor v2 is not cross-bound to C0/C1 and this package"
        )
    return {
        **summary,
        "anchor_file_sha256": _require_sha256(
            summary["anchor_file_sha256"],
            context="external anchor file SHA-256",
        ),
        "anchor_record_sha256": _require_sha256(
            summary["anchor_record_sha256"],
            context="external anchor record SHA-256",
        ),
        "github_repository_url": _canonical_github_repository_url(
            summary["github_repository_url"]
        ),
    }


def _parse_package_receipt(raw: bytes) -> tuple[dict[str, Any], str]:
    envelope = _parse_canonical_json(raw, context="causal execution package v2")
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="causal package v2 envelope",
    )
    record = _require_exact_keys(
        envelope["record"],
        PACKAGE_RECORD_KEYS,
        context="causal package v2 record",
    )
    record_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="causal package v2 record SHA-256",
    )
    if (
        envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record_sha256 != sha256_record(record)
        or record["schema"] != RECEIPT_SCHEMA
        or record["status"] != PACKAGE_STATUS
        or record["self_hash_security_scope"] != SELF_HASH_SECURITY_SCOPE
        or record["version"] != VERSION
    ):
        raise CausalExecutionPackageV2Error(
            "causal execution package v2 identity changed"
        )
    _require_exact_keys(
        record["c0_source_commit"],
        C0_BINDING_KEYS,
        context="package C0 binding",
    )
    _require_exact_keys(
        record["source_custody"],
        SOURCE_CUSTODY_KEYS,
        context="package source custody",
    )
    _require_exact_keys(
        record["campaign_a_administrative_custody_disclosure"],
        DISCLOSURE_BINDING_KEYS,
        context="package disclosure binding",
    )
    _require_exact_keys(
        record["protocol_m_preflight_receipt"],
        PREFLIGHT_PROJECTION_KEYS,
        context="package Protocol-M projection",
    )
    return record, record_sha256


def verify_receipt(
    receipt_path: Path,
    *,
    layout: ExecutionPackageLayout | None = None,
    plan_provider: PlanProvider | None = None,
    anchor_provider: AnchorProvider | None = None,
    git_runner: GitRunner | None = None,
) -> dict[str, Any]:
    """Verify the retained C1 package and its external C2 anchor read-only."""

    selected = production_layout() if layout is None else layout
    _validate_layout(selected)
    if _uses_production_root(selected) and any(
        value is not None for value in (plan_provider, anchor_provider, git_runner)
    ):
        raise CausalExecutionPackageV2Error(
            "dependency injection is forbidden on the production root"
        )
    expected_path = selected.receipt_path.resolve(strict=False)
    if receipt_path.is_symlink() or not receipt_path.is_file():
        raise CausalExecutionPackageV2Error(
            "package receipt is missing, nonregular, or a symlink"
        )
    if receipt_path.resolve(strict=True) != expected_path:
        raise CausalExecutionPackageV2Error(
            "receipt path differs from the fixed v2 layout"
        )
    raw = _read_relative(
        selected,
        selected.receipt_relative_path,
        context="retained causal package v2",
        byte_limit=MAX_JSON_BYTES,
    )
    record, record_sha256 = _parse_package_receipt(raw)
    c0_binding = record["c0_source_commit"]
    object_format = c0_binding["git_object_format"]
    if object_format not in OBJECT_FORMAT_LENGTHS:
        raise CausalExecutionPackageV2Error(
            "package C0 Git object format is unsupported"
        )
    _require_oid(
        c0_binding["commit_oid"],
        object_format=object_format,
        context="package-bound C0",
    )
    _require_oid(
        c0_binding["tree_oid"],
        object_format=object_format,
        context="package-bound C0 tree",
    )
    runner = _subprocess_git_runner(selected) if git_runner is None else git_runner
    c0 = _collect_c0_custody(
        selected,
        runner,
        expected_c0_oid=c0_binding["commit_oid"],
        require_head=False,
    )
    if (
        c0_binding != c0["c0"]
        or record["source_custody"] != c0["source_custody"]
        or record["campaign_a_administrative_custody_disclosure"] != c0["disclosure"]
    ):
        raise CausalExecutionPackageV2Error(
            "retained package C0 custody bindings differ from Git"
        )
    c1_oid = _validate_c1_transition(
        selected,
        runner,
        c0=c0,
        receipt_raw=raw,
    )
    provider = (
        (lambda: _run_plan_once(selected)) if plan_provider is None else plan_provider
    )
    census = _validate_retained_census(
        selected,
        record["mint_time_causal_outcome_census"],
    )
    expected_record = _build_record(
        selected,
        plan_provider=provider,
        c0=c0,
        mint_census=census,
    )
    if record != expected_record:
        raise CausalExecutionPackageV2Error(
            "retained package differs from the exact current C0 source closure"
        )
    external_provider = (
        (lambda: _run_external_anchor_once(selected))
        if anchor_provider is None
        else anchor_provider
    )
    try:
        external_value = external_provider()
    except CausalExecutionPackageV2Error:
        raise
    except Exception as error:
        raise CausalExecutionPackageV2Error(
            "external anchor v2 provider failed closed"
        ) from error
    external = _validate_external_anchor(
        external_value,
        layout=selected,
        receipt_raw=raw,
        record_sha256=record_sha256,
        c0_oid=c0_binding["commit_oid"],
        c1_oid=c1_oid,
    )
    final_raw = _read_relative(
        selected,
        selected.receipt_relative_path,
        context="retained causal package v2 end reread",
        byte_limit=MAX_JSON_BYTES,
    )
    final_c0 = _collect_c0_custody(
        selected,
        runner,
        expected_c0_oid=c0_binding["commit_oid"],
        require_head=False,
    )
    final_c1 = _validate_c1_transition(
        selected,
        runner,
        c0=final_c0,
        receipt_raw=final_raw,
    )
    if (
        final_raw != raw
        or final_c0["source_custody"] != c0["source_custody"]
        or final_c1 != c1_oid
    ):
        raise CausalExecutionPackageV2Error(
            "package or C0/C1 custody changed during external anchoring"
        )
    source_binding = record["package_source_binding"]
    package_verifier_raw = _read_relative(
        selected,
        _phase3_path(selected, "execution-package-verifier"),
        context="execution package v2 verifier source",
    )
    return {
        "checks": dict(VERIFICATION_CHECKS),
        "environment_sha256": record["deterministic_runtime_environment"][
            "environment_sha256"
        ],
        "external_anchor_file_sha256": external["anchor_file_sha256"],
        "external_anchor_record_sha256": external["anchor_record_sha256"],
        "external_anchor_verifier_source_sha256": external[
            "external_verifier_source_sha256"
        ],
        "external_github_repository_url": external["github_repository_url"],
        "external_github_tag_ref": external["github_tag_ref"],
        "c0_source_commit_oid": c0_binding["commit_oid"],
        "c1_receipt_commit_oid": c1_oid,
        "git_object_format": object_format,
        "mint_census_sha256": census["census_sha256"],
        "phase3_source_binding_sha256": source_binding["source_binding_sha256"],
        "receipt_file_sha256": sha256_bytes(raw),
        "record_sha256": record_sha256,
        "runner_dry_plan_sha256": record["runner"]["dry_plan_sha256"],
        "runner_execution_source_closure_file_count": record["runner"][
            "execution_source_closure_file_count"
        ],
        "runner_execution_source_closure_sha256": record["runner"][
            "execution_source_closure_sha256"
        ],
        "schema": VERIFICATION_SCHEMA,
        "status": VERIFICATION_STATUS,
        "verifier_source_sha256": sha256_bytes(package_verifier_raw),
        "version": VERSION,
    }


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Emit or verify the outcome-free Experiment 017 package v2 "
            "without launching a solver or outcome cell."
        )
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--emit-candidate",
        action="store_true",
        help="print the C0-bound candidate and retain nothing",
    )
    mode.add_argument(
        "--receipt",
        type=Path,
        help="verify the fixed retained C1 receipt and external C2 anchor",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        if arguments.emit_candidate:
            output = candidate_receipt_bytes()
        else:
            output = canonical_json_bytes(verify_receipt(arguments.receipt)) + b"\n"
        sys.stdout.buffer.write(output)
        return 0
    except (
        CausalExecutionPackageV2Error,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        sys.stderr.write(f"causal execution package v2 verification failed: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "CausalExecutionPackageV2Error",
    "ExecutionPackageLayout",
    "GitResult",
    "PHASE3_COMPONENTS",
    "PORTFOLIO_COMPONENTS",
    "PREFLIGHT_PROJECTION_KEYS",
    "VERIFICATION_CHECKS",
    "build_candidate_envelope",
    "candidate_receipt_bytes",
    "canonical_json_bytes",
    "git_blob_oid",
    "production_layout",
    "sha256_bytes",
    "sha256_record",
    "verify_receipt",
]
