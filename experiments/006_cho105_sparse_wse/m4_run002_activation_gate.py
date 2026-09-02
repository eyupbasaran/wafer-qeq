"""Fail-closed activation gate for the repaired M4 run-002 campaign.

This module snapshots and validates governance and custody bytes only. It does
not import the Cerebras SDK, compile CSL, construct a runtime, launch the
Fabric Simulator, inspect timing, or read a scientific result.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from typing import Any

SCHEMA = "waferqeq.m4-sparse-multicast-run002-activation-repair-freeze"
AMENDMENT_3_SCHEMA = "waferqeq.m4-sparse-multicast-amendment-3-freeze"
ACTIVE_STATUS = "active-owner-authorized"
INACTIVE_STATUS = "owner-review-pending-inactive"
Q7_QUALIFICATION_NAMESPACE_SERIES = "q7"
Q7_QUALIFICATION_ATTEMPT_MINIMUM = 8
Q7_QUALIFICATION_ATTEMPT_MAXIMUM = 999
QUALIFICATION_GOVERNANCE_PREFIX_LENGTH = 12

PRIOR_ACTIVATION_COMMIT = "128bb33412f4cc786632f992ce5e0edcda8d742d"
PRIOR_QUALIFICATION_COMMIT = "94c00328a26a76a4ec13343b7e7492a39ca18208"
PRIOR_GOVERNANCE_COMMIT = "9c9208687b6f377d855f7837e2ad085b07461769"
HISTORICAL_INACTIVE_AMENDMENT_3_GIT_BLOB = "53fbf5b72ed2a59c083010937c8f1f99844d4b5b"
HISTORICAL_INACTIVE_AMENDMENT_3_BYTES = 5986
HISTORICAL_INACTIVE_AMENDMENT_3_SHA256 = (
    "e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08"
)

FAILURE_CLOSURE_COMMIT = "c24ec9955f330a81c912a9005d00d938fe83898a"
SOURCE_REPAIR_COMMIT = "aac03152703fc91c3d9af7e5cb2ff291289f10a6"
RUN001_ACTIVATION_COMMIT = "478a8079a58af174afd9df70656c5badb7a4f3de"

AMENDMENT_3_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
)
AMENDMENT_2_RECEIPT_RELATIVE = (
    "provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json"
)
FAILURE_CLOSURE_RELATIVE = "provenance/m4/m4_v2_run001_failure_closure_v1.json"
ARCHIVE_MANIFEST_RELATIVE = (
    "provenance/m4/run001-evidence/m4_v2_run001_failure_archive_manifest_v1.json"
)
REPAIRED_PE_RELATIVE = "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl"
PREACTIVATION_RELATIVE = (
    "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json"
)
PRIOR_PREACTIVATION_RELATIVE = (
    "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json"
)
INACTIVE_PREACTIVATION_RELATIVE = (
    "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v1.json"
)
CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_2026-08-17.md"
)
Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE = (
    "provenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json"
)
Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE = (
    "provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
)
Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE = (
    "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"
)
Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE = (
    "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
)
Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE = (
    "provenance/m4/m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
)
Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE = (
    "tools/verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
)
Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE = (
    "provenance/m4/m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
)
Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE = (
    "tools/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"
)
Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE = (
    "provenance/m4/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
)
Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE = (
    "tools/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py"
)
Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE = (
    "provenance/m4/m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
)
Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE = (
    "tools/verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py"
)
MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_2026-08-17.md"
)
PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_2026-08-17.md"
)
HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_2026-08-17.md"
)
RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_2026-08-18.md"
)
CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_2026-08-18.md"
)
ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_2026-08-19.md"
)
Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_2026-08-19.md"
)
ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md"
)
POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_2026-09-02.md"
)
HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE = (
    "tests/fixtures/"
    "m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json"
)
GATE_RELATIVE = "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"
WRAPPER_RELATIVE = (
    "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh"
)
GATE_E_ARCHIVE_RELATIVE = (
    "evidence/gate-e/campaign-v4/"
    "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
)
FAILURE_VERIFIER_V1_RELATIVE = "tools/verify_m4_v2_run001_failure_closure.py"
FAILURE_VERIFIER_V2_RELATIVE = "tools/verify_m4_v2_run001_failure_closure_v2.py"
GOVERNANCE_TEST_RELATIVES = [
    "tests/test_experiment006_m4_preregistration_amendment_3.py",
    "tests/test_experiment006_m4_run002_activation_gate.py",
    "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
    "tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py",
    "tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py",
    "tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py",
    "tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py",
    "tests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py",
    "tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py",
    "tests/test_experiment006_m4_run002_post_activation_focused_suite.py",
    "tests/test_experiment006_m4_run002_wrapper.py",
]
RECEIPT_RELATIVE = (
    "provenance/protocol_freezes/m4_sparse_multicast_run002_activation_repair_v1.json"
)
AMENDMENT_3_RECEIPT_RELATIVE = (
    "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json"
)

AMENDMENT_3_BYTES = 8468
AMENDMENT_3_SHA256 = "29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327"
AMENDMENT_2_RECEIPT_BYTES = 3393
AMENDMENT_2_RECEIPT_SHA256 = (
    "93e579793a39d7fb49d89ade73caf9b6029db49c75c2e48273d25c0116d2be5b"
)
FAILURE_CLOSURE_BYTES = 11482
FAILURE_CLOSURE_SHA256 = (
    "881587d63b9992c04e4d7f8c51e12d78a595c1cb110cd56462556fc5eddc60c2"
)
ARCHIVE_MANIFEST_BYTES = 9179
ARCHIVE_MANIFEST_SHA256 = (
    "fc18d9ac472bd15c23d020f5780aa1e3c91e793dd912627dc93e56e511930c9f"
)
EXTERNAL_ARCHIVE_NAME = "wafer-qeq-m4-run-001-compile-failure-478a8079.tar"
EXTERNAL_ARCHIVE_BYTES = 133120
EXTERNAL_ARCHIVE_SHA256 = (
    "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3"
)
GATE_E_ARCHIVE_BYTES = 30082067
GATE_E_ARCHIVE_SHA256 = (
    "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"
)
OLD_PE_BYTES = 30728
OLD_PE_SHA256 = "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012"
REPAIRED_PE_BYTES = 30800
REPAIRED_PE_SHA256 = "c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2"
CONTAINER_BIND_REPAIR_ADDENDUM_BYTES = 9912
CONTAINER_BIND_REPAIR_ADDENDUM_SHA256 = (
    "9b4d04e98791089009b71361709f9ee55e0a463b9e885acc5f100c05e5e5eac9"
)
Q3_ATTEMPT001_FAILURE_CLOSURE_BYTES = 9609
Q3_ATTEMPT001_FAILURE_CLOSURE_SHA256 = (
    "a23a399a7a5a57428455c0ea466e6d4c0e5a023cd010d0a057c797a44837d247"
)

# These names stay separate from Q3 custody so a failed Q4 attempt cannot be
# mistaken for a reusable qualification record.
Q4_ATTEMPT002_FAILURE_CLOSURE_BYTES = 26816
Q4_ATTEMPT002_FAILURE_CLOSURE_SHA256 = (
    "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48"
)
Q4_ATTEMPT002_FAILURE_VERIFIER_V1_BYTES = 33541
Q4_ATTEMPT002_FAILURE_VERIFIER_V1_SHA256 = (
    "a17b9c28e8b7d92ab1d34994d5374b28d2d444485f219a59ef76f9a9acd55e2e"
)
Q4_ATTEMPT002_FAILURE_VERIFIER_V2_BYTES = 6400
Q4_ATTEMPT002_FAILURE_VERIFIER_V2_SHA256 = (
    "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e"
)
Q4_ATTEMPT003_FAILURE_CLOSURE_BYTES = 17802
Q4_ATTEMPT003_FAILURE_CLOSURE_SHA256 = (
    "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1"
)
Q4_ATTEMPT003_FAILURE_VERIFIER_BYTES = 16408
Q4_ATTEMPT003_FAILURE_VERIFIER_SHA256 = (
    "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0"
)
Q4_ATTEMPT004_FAILURE_CLOSURE_BYTES = 18933
Q4_ATTEMPT004_FAILURE_CLOSURE_SHA256 = (
    "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b"
)
Q4_ATTEMPT004_FAILURE_VERIFIER_BYTES = 21189
Q4_ATTEMPT004_FAILURE_VERIFIER_SHA256 = (
    "8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9"
)
Q4_ATTEMPT005_FAILURE_CLOSURE_BYTES = 29339
Q4_ATTEMPT005_FAILURE_CLOSURE_SHA256 = (
    "e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a"
)
Q4_ATTEMPT005_FAILURE_VERIFIER_BYTES = 32906
Q4_ATTEMPT005_FAILURE_VERIFIER_SHA256 = (
    "04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3"
)
Q4_ATTEMPT006_FAILURE_CLOSURE_BYTES = 14582
Q4_ATTEMPT006_FAILURE_CLOSURE_SHA256 = (
    "38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8"
)
Q4_ATTEMPT006_FAILURE_VERIFIER_BYTES = 26620
Q4_ATTEMPT006_FAILURE_VERIFIER_SHA256 = (
    "416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10"
)
MOUNT_DENIAL_SEMANTICS_ERRATUM_BYTES = 7581
MOUNT_DENIAL_SEMANTICS_ERRATUM_SHA256 = (
    "e4f5c4a33668b297fc9e6b593408b78ef159a2ce92f43380342afc148e689570"
)
PYTHON_ISOLATION_SEMANTICS_ERRATUM_BYTES = 7197
PYTHON_ISOLATION_SEMANTICS_ERRATUM_SHA256 = (
    "1ef81accbdb6dfd5d3f6fc0c41b10f8fd8064583697c34edefedf7412c977b15"
)
HOME_CONTAINMENT_SEMANTICS_ERRATUM_BYTES = 9031
HOME_CONTAINMENT_SEMANTICS_ERRATUM_SHA256 = (
    "161cc0c1d641930e05c36fb0d2f063f7d2a5a48ba6e7bfe41fe28a65ac630460"
)
RUN001_FAILURE_VERIFIER_V2_BYTES = 7505
RUN001_FAILURE_VERIFIER_V2_SHA256 = (
    "b2d675544294a602ebe46ceb8d9bdd54400b6ac7a0691945623be358da4a83e8"
)
RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_BYTES = 7471
RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_SHA256 = (
    "614d1dcc867413361fdb9141029640984ba5ce953e88b2d4c2a12721513a5da1"
)
CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_BYTES = 8042
CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_SHA256 = (
    "3f69d17845bbec040a561284f2e62c0096c613e70751a61eaf63241a4d1ec40b"
)
ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_BYTES = 4102
ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_SHA256 = (
    "2fb1f90fb6d6aa1430a6a56991933ca74ad871643a6aee5e556908a07e13328e"
)
Q7_QUALIFICATION_NAMESPACE_ERRATUM_BYTES = 3121
Q7_QUALIFICATION_NAMESPACE_ERRATUM_SHA256 = (
    "216acf3aaead3c99449568d254628d13d58ffb49ec49b7390ad914f46d6a1a37"
)
ENDPOINT_AND_Q7_WINDOW_ERRATUM_BYTES = 2256
ENDPOINT_AND_Q7_WINDOW_ERRATUM_SHA256 = (
    "4bacbb1585064d4a59d57b0d83cad26e7554ab855f0bb5a69fd633bfab1c3b33"
)
POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BYTES = 3877
POST_ACTIVATION_TEST_FIXTURE_ERRATUM_SHA256 = (
    "e2866465e926a731e2bc620fc3003053d519fe3b82e35117724e8804ea6d045d"
)
HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BYTES = 9511
HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_SHA256 = (
    "2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec"
)
HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_GIT_BLOB = (
    "a8b15ccbbdf506056cc1272c63871691b71b6053"
)
HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_SOURCE_COMMIT = (
    "63b7b66052e047fbe867e852560dc030b9d99f19"
)
INACTIVE_REPAIR_RECEIPT_BYTES = 9511
INACTIVE_REPAIR_RECEIPT_SHA256 = (
    "2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec"
)
PRIOR_ACTIVE_AMENDMENT_3_RECEIPT_BYTES = 5329
PRIOR_ACTIVE_AMENDMENT_3_RECEIPT_SHA256 = (
    "6df08c80c370e9320520ad2fa257e1c1862c4da4a068501788e12c81d60d9e2e"
)
PRIOR_PREACTIVATION_BYTES = 29374
PRIOR_PREACTIVATION_SHA256 = (
    "9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212"
)

GATE_PATH = Path(__file__).absolute()
REPOSITORY_ROOT = GATE_PATH.parents[2]
WRAPPER_PATH = GATE_PATH.with_name("commands_m4_sparse_multicast_run002.sh")
EXTERNAL_ARCHIVE_PATH = REPOSITORY_ROOT.parent / EXTERNAL_ARCHIVE_NAME
GATE_E_ARCHIVE_PATH = REPOSITORY_ROOT / GATE_E_ARCHIVE_RELATIVE
FAILURE_VERIFIER_V1_PATH = REPOSITORY_ROOT / FAILURE_VERIFIER_V1_RELATIVE
FAILURE_VERIFIER_V2_PATH = REPOSITORY_ROOT / FAILURE_VERIFIER_V2_RELATIVE
GOVERNANCE_TEST_PATHS = [
    REPOSITORY_ROOT / relative for relative in GOVERNANCE_TEST_RELATIVES
]
CONTAINER_BIND_REPAIR_ADDENDUM_PATH = (
    REPOSITORY_ROOT / CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE
)
Q3_ATTEMPT001_FAILURE_CLOSURE_PATH = (
    REPOSITORY_ROOT / Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE
)
Q4_ATTEMPT002_FAILURE_CLOSURE_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE
)
Q4_ATTEMPT002_FAILURE_VERIFIER_V1_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE
)
Q4_ATTEMPT002_FAILURE_VERIFIER_V2_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE
)
Q4_ATTEMPT003_FAILURE_CLOSURE_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE
)
Q4_ATTEMPT003_FAILURE_VERIFIER_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE
)
Q4_ATTEMPT004_FAILURE_CLOSURE_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE
)
Q4_ATTEMPT004_FAILURE_VERIFIER_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE
)
Q4_ATTEMPT005_FAILURE_CLOSURE_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE
)
Q4_ATTEMPT005_FAILURE_VERIFIER_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE
)
Q4_ATTEMPT006_FAILURE_CLOSURE_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE
)
Q4_ATTEMPT006_FAILURE_VERIFIER_PATH = (
    REPOSITORY_ROOT / Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE
)
MOUNT_DENIAL_SEMANTICS_ERRATUM_PATH = (
    REPOSITORY_ROOT / MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE
)
PYTHON_ISOLATION_SEMANTICS_ERRATUM_PATH = (
    REPOSITORY_ROOT / PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE
)
HOME_CONTAINMENT_SEMANTICS_ERRATUM_PATH = (
    REPOSITORY_ROOT / HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE
)
RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_PATH = (
    REPOSITORY_ROOT / RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE
)
CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_PATH = (
    REPOSITORY_ROOT / CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE
)
ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_PATH = (
    REPOSITORY_ROOT / ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE
)
POST_ACTIVATION_TEST_FIXTURE_ERRATUM_PATH = (
    REPOSITORY_ROOT / POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE
)
HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_PATH = (
    REPOSITORY_ROOT / HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE
)

_AUTHORITY_KEYS = (
    "owner_review_completed",
    "procedural_repair_bytes_frozen",
    "compile_authorized",
    "materialization_authorized",
    "fabric_simulator_execution_authorized",
    "retained_timing_authorized",
    "outcome_access_authorized",
    "physical_wse3_execution_authorized",
)
INACTIVE_AUTHORITY = {key: False for key in _AUTHORITY_KEYS}
ACTIVE_AUTHORITY = {
    **{key: True for key in _AUTHORITY_KEYS},
    "physical_wse3_execution_authorized": False,
}
EXPECTED_OWNER_APPROVAL = {
    "source": "explicit repository-owner instruction in the active Codex task",
    "approved_scope": (
        "one fresh V2 compile and independent audit; timer-free P,S; "
        "conditional retained P,S,S,P; no physical WSE-3"
    ),
    "automatic_retry_authorized": False,
    "scope_expansion_authorized": False,
    "physical_wse3_execution_authorized": False,
}

_RUN001_OBSERVATIONS = {
    "compiler_executed": True,
    "compiled_tree_audit_executed": False,
    "materialization_executed": False,
    "fabric_simulator_executed": False,
    "timer_free_qualification_executed": False,
    "retained_timing_executed": False,
    "chemistry_outcome_observed": False,
    "performance_outcome_observed": False,
    "physical_wse3_executed": False,
}
_RUN002_PREACTIVATION_OBSERVATIONS = {key: False for key in _RUN001_OBSERVATIONS}
EXPECTED_PRE_ACTIVATION_OBSERVATIONS = {
    "historical_run001": _RUN001_OBSERVATIONS,
    "run002_pre_activation": _RUN002_PREACTIVATION_OBSERVATIONS,
}

_HISTORICAL_AUTHORIZED_HOST = {
    "ssh_target": "ubuntu@16.171.34.189",
    "hostname": "ip-172-31-47-234",
    "machine_id_sha256": (
        "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"
    ),
}
_CURRENT_AUTHORIZED_HOST = {
    **_HISTORICAL_AUTHORIZED_HOST,
    "ssh_target": "ubuntu@13.60.31.131",
}

_BASE_EXECUTION_SCOPE = {
    "campaigns_maximum": 1,
    "campaign_id": "m4-v2-run-002",
    "machine_global_claim": "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
    "results_root": "results/m4-v2-run-002",
    "prior_campaign": {
        "campaign_id": "m4-v2-run-001",
        "machine_global_claim": "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
        "consumed": True,
        "deletion_rename_or_reuse_authorized": False,
    },
    "fresh_campaign_root_required": True,
    "machine_global_claim_required": True,
    "overwrite_allowed": False,
    "authorized_host": _HISTORICAL_AUTHORIZED_HOST,
    "compile": {
        "cslc_invocations_exactly": 1,
        "compiled_tree_audit_invocations_exactly": 1,
        "layout": (
            "experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl"
        ),
        "arch": "wse3",
        "calibration_compile_authorized": False,
        "automatic_retry_authorized": False,
    },
    "materialization": {
        "fresh_support_lifecycles_exactly": 2,
        "scientific_entrypoint_launches": 0,
        "timing_access": False,
    },
    "qualification": {
        "fresh_arm_processes_exactly": 2,
        "aggregate_processes_exactly": 1,
        "verification_processes_exactly": 1,
        "total_processes_exactly": 4,
        "arm_order": ["P", "S"],
        "timer_entrypoints_allowed": False,
        "timing_enabled": False,
        "must_pass_before_retained": True,
    },
    "retained": {
        "conditionally_authorized": False,
        "fresh_arm_processes_exactly": 4,
        "aggregate_processes_exactly": 1,
        "verification_processes_exactly": 1,
        "total_processes_exactly": 6,
        "arm_order": ["P", "S", "S", "P"],
        "timed_arm_launches_per_process": 1,
        "automatic_retry_authorized": False,
        "requires": [
            "compiled-tree-audit-passed",
            "timer-free-P-passed",
            "timer-free-S-passed",
            "qualification-aggregate-verified",
            "pre-run-manifest-frozen-and-verified",
        ],
    },
}
INACTIVE_EXECUTION_SCOPE = _BASE_EXECUTION_SCOPE
PRIOR_ACTIVE_EXECUTION_SCOPE = {
    **_BASE_EXECUTION_SCOPE,
    "retained": {
        **_BASE_EXECUTION_SCOPE["retained"],
        "conditionally_authorized": True,
    },
}
ACTIVE_EXECUTION_SCOPE = {
    **PRIOR_ACTIVE_EXECUTION_SCOPE,
    "authorized_host": _CURRENT_AUTHORIZED_HOST,
}

INACTIVE_CLAIM_BOUNDARY = (
    "Inactive planning receipt only; grants no compiler, materialization, "
    "simulator/runtime, timing, outcome-access, retry, overwrite, "
    "scope-expansion, or physical WSE-3 authority."
)
ACTIVE_CLAIM_BOUNDARY = (
    "Authorizes only the exact one-shot Fabric Simulator run-002 sequence; "
    "physical WSE-3 execution remains unauthorized."
)
INACTIVE_REPAIR_CLAIM_BOUNDARY = (
    "Inactive forward-only activation-repair receipt only; grants no "
    "compiler, materialization, simulator/runtime, timing, outcome-access, "
    "retry, overwrite, scope-expansion, or physical WSE-3 authority."
)
ACTIVE_REPAIR_CLAIM_BOUNDARY = (
    "Authorizes only the exact one-shot Fabric Simulator run-002 sequence "
    "after forward-only activation-receipt provenance repair; supersedes the "
    "Amendment 3 activation receipt as current authority; physical WSE-3 "
    "execution remains unauthorized."
)
PREACTIVATION_CLAIM_BOUNDARY = (
    "Compiler-free qualification of repaired run-002 governance only; no CSL "
    "compile, simulator/runtime execution, timing, chemistry outcome, "
    "performance result, or physical WSE-3 observation."
)
HOST_MACHINE_IDENTITY_EVIDENCE_SCHEMA = (
    "waferqeq.m4-run002-q4-host-machine-identity-evidence-v1"
)
HOST_MACHINE_IDENTITY_EVIDENCE_STATUS = "host-machine-identity-authenticated"
HOST_MACHINE_IDENTITY_EVIDENCE_CLAIM_BOUNDARY = (
    "Host-only machine-identity evidence for compiler-free Q4 qualification; "
    "the contained /etc/machine-id path is not treated as host-equivalent and "
    "no compilation, simulator/runtime, timing, claim, or physical-WSE "
    "authority is granted."
)
EXPECTED_HOST_MACHINE_IDENTITY = {
    "bytes": 33,
    "path": "/etc/machine-id",
    "regular_non_symlink": True,
    "sha256": ("b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"),
    "symlink": False,
    "container_path_equivalence_assumed": False,
}

EXPECTED_PREACTIVATION_ENVIRONMENT = {
    "host": "ubuntu@13.60.31.131",
    "hostname": "ip-172-31-47-234",
    "host_machine_identity": EXPECTED_HOST_MACHINE_IDENTITY,
    "sdk_artifact_path": (
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
        "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
    ),
    "sdk_artifact_sha256": (
        "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
    ),
    "launcher_sha256": {
        "cs_python": (
            "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
        ),
        "cslc": ("e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"),
        "sdk_debug_shell": (
            "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
        ),
    },
    "governance_python_launcher": "run_cs_python -I -B",
    "pytest_python_launcher": "run_cs_python -B",
    "host_only_python_launcher": "run_cs_python -B",
    "wrapper_outer_env_i": {
        "HOME": "/home/ubuntu",
        "USER": "ubuntu",
        "LOGNAME": "ubuntu",
        "PATH": "/usr/bin:/bin",
    },
    "cs_python_helper": {
        "working_directory": "repository-root",
        "launcher": "/usr/bin/env -i",
        "binds": [
            {"path_role": "external-run001-archive", "type": "file", "mode": "ro"},
            {"path_role": "run001-claim", "type": "directory", "mode": "ro"},
            {"path_role": "frozen-sdk-directory", "type": "directory", "mode": "ro"},
        ],
        "repository_root_access": "rw-via-frozen-launcher-pwd-bind",
        "host_home_user_bind_requested": False,
        "normal_python_controls": {
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        },
        "apptainerenv_python_controls": {
            "APPTAINERENV_PYTHONDONTWRITEBYTECODE": "1",
            "APPTAINERENV_PYTHONNOUSERSITE": "1",
            "APPTAINERENV_PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        },
    },
    "python_optimize_unset": True,
    "pytest_addopts_unset": True,
    "pytest_plugins_unset": True,
    "pytest_plugin_autoload_disabled": True,
    "compiler_invoked": False,
    "simulator_invoked": False,
    "runtime_materialized": False,
    "timing_observed": False,
    "physical_wse3_executed": False,
}
EXPECTED_DATASET_INPUTS = {
    "manifest_sha256": (
        "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"
    ),
    "arrays_sha256": (
        "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"
    ),
    "source_evidence_sha256": (
        "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"
    ),
}
EXPECTED_HOST_ORACLE = {
    "status": "oracle-ready",
    "schedule_fingerprint_sha256": (
        "8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3"
    ),
    "expected_ap_sha256": (
        "f37839228fe44dc2a8f11c92a84ee8c837b37e2f0d27c58e82d9b1a223e84b35"
    ),
    "payload_word_hops": {"P": 21840, "S": 12576},
    "physical_send_operations": {"P": 2100, "S": 2017},
}
EXPECTED_FOCUSED_MODULES = [
    "tests/test_experiment016_compiler_facts_v2.py",
    "tests/test_experiment006_m4_sparse_multicast.py",
    "tests/test_experiment006_m4_device_contract.py",
    "tests/test_experiment006_m4_csl_source.py",
    "tests/test_experiment006_m4_runner.py",
    "tests/test_experiment006_m4_wrapper.py",
    "tests/test_experiment006_m4_compile_audit.py",
    "tests/test_experiment006_m4_preregistration_amendment_1.py",
    "tests/test_experiment006_m4_preregistration_amendment_2.py",
    "tests/test_experiment006_m4_activation_gate.py",
    "tests/test_experiment006_m4_run001_failure_closure.py",
    "tests/test_experiment006_m4_preregistration_amendment_3.py",
    "tests/test_experiment006_m4_run002_activation_gate.py",
    "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
    "tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py",
    "tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py",
    "tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py",
    "tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py",
    "tests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py",
    "tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py",
    "tests/test_experiment006_m4_run002_wrapper.py",
]
EXPECTED_FOCUSED_TEST_COUNT = 583
EXPECTED_PREACTIVATION_AUTHORITY = {
    "compile_authorized": False,
    "materialization_authorized": False,
    "fabric_simulator_execution_authorized": False,
    "retained_timing_authorized": False,
    "outcome_access_authorized": False,
    "physical_wse3_execution_authorized": False,
}
EXPECTED_HISTORICAL_INACTIVE_AMENDMENT3_PROVENANCE = {
    "bytes": HISTORICAL_INACTIVE_AMENDMENT_3_BYTES,
    "git_blob_oid": HISTORICAL_INACTIVE_AMENDMENT_3_GIT_BLOB,
    "path": AMENDMENT_3_RECEIPT_RELATIVE,
    "qualification_custody_commit": PRIOR_QUALIFICATION_COMMIT,
    "sha256": HISTORICAL_INACTIVE_AMENDMENT_3_SHA256,
    "source_commit": PRIOR_GOVERNANCE_COMMIT,
}
KNOWN_GATE_E_ARCHIVE_BINDING = {
    "path": GATE_E_ARCHIVE_RELATIVE,
    "sha256": GATE_E_ARCHIVE_SHA256,
    "bytes": GATE_E_ARCHIVE_BYTES,
}
KNOWN_FAILURE_VERIFIER_V1_BINDING = {
    "path": FAILURE_VERIFIER_V1_RELATIVE,
    "sha256": "974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2",
    "bytes": 37580,
}
KNOWN_FAILURE_VERIFIER_V2_BINDING = {
    "path": FAILURE_VERIFIER_V2_RELATIVE,
    "sha256": RUN001_FAILURE_VERIFIER_V2_SHA256,
    "bytes": RUN001_FAILURE_VERIFIER_V2_BYTES,
}
EXPECTED_HOST_ONLY_SHA256 = (
    "aebba852a6abfe66feda7d845a207da0a217186cae2e7d3795481ddec3dabfce"
)
EXPECTED_FAILURE_REPLAY_STDOUT_SHA256 = (
    "60e1b613dfee17842c7de4acabd76fe36a7950de4098d5c968016c1a6bef6692"
)
EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY_STDOUT_SHA256 = (
    "567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3"
)
EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY_STDOUT_SHA256 = (
    "39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1"
)
EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY_STDOUT_BYTES = 679
EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY_STDOUT_SHA256 = (
    "5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966"
)
EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_BYTES = 600
EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_SHA256 = (
    "0959124d8afbd6adfbe7225dd853e12278ae4e20ecc6b57af3bf5c25c85d0515"
)
EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_BYTES = 726
EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_SHA256 = (
    "b5774e84e88e351371f8b59f2bf25d44e03a0e8caf3b61cd28eb4fe9553092b3"
)
EXPECTED_EMPTY_SHA256 = (
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
)
EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY = {
    "bytes": Q4_ATTEMPT002_FAILURE_CLOSURE_BYTES,
    "failure_class": "controlled-errno-contract-mismatch",
    "governance_commit": "3d3a78f4c6442e4e9c3479360d0d942b81941041",
    "mount_probe_exit_status": 1,
    "physical_wse3_executed": False,
    "run002_claim_created": False,
    "schema": ("waferqeq.m4-run002-q4-attempt002-failure-closure-verification-v1"),
    "sha256": Q4_ATTEMPT002_FAILURE_CLOSURE_SHA256,
    "simulator_or_runtime_executed": False,
    "status": "verified-consumed-terminal-compiler-free-mount-probe-failure",
    "version": 1,
}
EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY = {
    "attempt002_closure_loaded": False,
    "bytes": Q4_ATTEMPT003_FAILURE_CLOSURE_BYTES,
    "failure_class": "container-python-environment-custody-mismatch",
    "failure_stage": "q4-attempt002-failure-replay",
    "governance_commit": "98b8805bd69ecd588287b9cb98d563383a1f245a",
    "physical_wse3_executed": False,
    "run002_claim_created": False,
    "schema": ("waferqeq.m4-run002-q4-attempt003-failure-closure-verification.v1"),
    "sha256": Q4_ATTEMPT003_FAILURE_CLOSURE_SHA256,
    "simulator_or_runtime_executed": False,
    "status": (
        "verified-consumed-terminal-compiler-free-attempt002-replay-isolation-failure"
    ),
    "version": 1,
}
EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY = {
    "bytes": Q4_ATTEMPT004_FAILURE_CLOSURE_BYTES,
    "failure_class": "container-home-containment-semantics-mismatch",
    "failure_stage": "mount-probe",
    "governance_commit": "72a56bd5a3769204818ae01c756d0da516e59c04",
    "host_home_exposure_established": False,
    "mount_probe_exit_status": 1,
    "physical_wse3_executed": False,
    "run002_claim_created": False,
    "schema": (
        "waferqeq.m4-run002-q4-attempt004-contained-home-mount-"
        "failure-closure-verification.v1"
    ),
    "sha256": Q4_ATTEMPT004_FAILURE_CLOSURE_SHA256,
    "simulator_or_runtime_executed": False,
    "status": (
        "verified-consumed-terminal-compiler-free-contained-home-mount-"
        "semantics-failure"
    ),
    "unbound_control_visibility_directly_recorded": False,
    "version": 1,
}
EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY = {
    "bytes": Q4_ATTEMPT005_FAILURE_CLOSURE_BYTES,
    "failure_class": "container-python-environment-custody-mismatch",
    "failure_stage": "failure-replay",
    "governance_commit": "75a03b23d26fa5cbd401eac94be3d6c846bbe579",
    "physical_wse3_executed": False,
    "run001_closure_loaded": False,
    "run002_claim_created": False,
    "schema": (
        "waferqeq.m4-run002-q4-attempt005-run001-replay-failure-closure-verification.v1"
    ),
    "sha256": Q4_ATTEMPT005_FAILURE_CLOSURE_SHA256,
    "simulator_or_runtime_executed": False,
    "status": (
        "verified-consumed-terminal-compiler-free-run001-replay-isolation-failure"
    ),
    "tests_completed": 463,
    "version": 1,
}
EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY = {
    "bytes": Q4_ATTEMPT006_FAILURE_CLOSURE_BYTES,
    "contained_machine_id_empty_input": True,
    "failure_class": "contained-machine-id-empty-input",
    "failure_stage": "q4-builder",
    "governance_commit": "77131ff68d2aa59c7b2532a6c7e20fc645f5867e",
    "host_machine_id_sha256": EXPECTED_HOST_MACHINE_IDENTITY["sha256"],
    "physical_wse3_executed": False,
    "q4_record_created": False,
    "run002_claim_created": False,
    "schema": (
        "waferqeq.m4-run002-q4-attempt006-container-machine-id-"
        "failure-closure-verification.v1"
    ),
    "sha256": Q4_ATTEMPT006_FAILURE_CLOSURE_SHA256,
    "simulator_or_runtime_executed": False,
    "status": (
        "verified-consumed-terminal-compiler-free-q4-builder-container-"
        "machine-id-failure"
    ),
    "tests_completed": 516,
    "version": 1,
}
EXPECTED_RUN001_FAILURE_REPLAY = {
    "schema": "waferqeq.m4-v2-run001-failure-closure-verification",
    "version": 1,
    "status": "verified-consumed-terminal-compile-syntax-failure",
    "campaign_id": "m4-v2-run-001",
    "repository_head": RUN001_ACTIVATION_COMMIT,
    "controlled_campaign_cslc_invocations": 1,
    "invocation_count_scope": "retained controlled-campaign logs plus frozen wrapper",
    "os_wait_status_observed": False,
    "compiled_tree_audit_executed": False,
    "fabric_simulator_executed": False,
    "retained_timing_executed": False,
    "physical_wse3_executed": False,
    "archive_sha256": EXTERNAL_ARCHIVE_SHA256,
}
EXPECTED_RUN001_CLAIM = {
    "path": "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
    "present": True,
    "symlink": False,
    "mode": "0500",
    "members": [
        {
            "name": "activation-gate-initial.json",
            "type": "regular",
            "symlink": False,
            "mode": "0400",
            "bytes": 2653,
            "sha256": (
                "3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992"
            ),
        },
        {
            "name": "claim.txt",
            "type": "regular",
            "symlink": False,
            "mode": "0400",
            "bytes": 196,
            "sha256": (
                "6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346"
            ),
        },
    ],
}
EXPECTED_RUN002_CLAIM_ABSENCE = {
    "path": "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
    "exists": False,
    "symlink": False,
}
EXPECTED_RUN002_RESULTS_ABSENCE = {
    "path": "results/m4-v2-run-002",
    "exists": False,
    "symlink": False,
}
EXPECTED_APPTAINER_BINDPATH = (
    "/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar:"
    "/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar:ro,"
    "/home/ubuntu/.waferqeq-m4-v2-run-001.claim:"
    "/home/ubuntu/.waferqeq-m4-v2-run-001.claim:ro,"
    "/home/ubuntu/software/cerebras/sdk/cs_sdk:"
    "/home/ubuntu/software/cerebras/sdk/cs_sdk:ro"
)
EXPECTED_APPTAINER_BINDPATH_SHA256 = (
    "144fccaf3c96b9b1dede03b948bd16f4c9d45229b357b723fc9b2c2ac13e1f94"
)
EXPECTED_APPTAINER_BINDPATH_ENTRIES = [
    {
        "path_role": "external-run001-archive",
        "source": ("/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar"),
        "destination": (
            "/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar"
        ),
        "mode": "ro",
    },
    {
        "path_role": "run001-claim",
        "source": "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
        "destination": "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
        "mode": "ro",
    },
    {
        "path_role": "frozen-sdk-directory",
        "source": "/home/ubuntu/software/cerebras/sdk/cs_sdk",
        "destination": "/home/ubuntu/software/cerebras/sdk/cs_sdk",
        "mode": "ro",
    },
]
EXPECTED_CONTAINER_BIND_LEDGER_FIXED = {
    "schema": "waferqeq.m4-run002-container-bind-qualification-v3",
    "mount_evidence_schema": "waferqeq.m4-run002-q4-mount-evidence-v3",
    "helper": "run_cs_python",
    "host_working_directory": "repository-root",
    "launcher": "/usr/bin/env -i",
    "explicit_apptainer_bindpath": {
        "exact_allowlist": True,
        "host_home_root_entry_present": False,
        "value": EXPECTED_APPTAINER_BINDPATH,
        "sha256": EXPECTED_APPTAINER_BINDPATH_SHA256,
        "entries": EXPECTED_APPTAINER_BINDPATH_ENTRIES,
    },
    "external_run001_archive": {
        "path_role": "external-run001-archive",
        "type": "file",
        "mode": "ro",
        "inside_visible": True,
        "inside_bytes": EXTERNAL_ARCHIVE_BYTES,
        "inside_sha256": EXTERNAL_ARCHIVE_SHA256,
        "mountinfo_exact_target": True,
        "mountinfo_options": {"ro": True, "rw": False},
    },
    "run001_claim": {
        "path_role": "run001-claim",
        "type": "directory",
        "mode": "ro",
        "inside_visible": True,
        "inside_mode": "0500",
        "claim_txt_sha256": (
            "6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346"
        ),
        "activation_gate_sha256": (
            "3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992"
        ),
        "mountinfo_exact_target": True,
        "mountinfo_options": {"ro": True, "rw": False},
    },
    "sdk_directory": {
        "path_role": "frozen-sdk-directory",
        "type": "directory",
        "mode": "ro",
        "inside_visible": True,
        "sif_sha256": EXPECTED_PREACTIVATION_ENVIRONMENT["sdk_artifact_sha256"],
        "cs_python_sha256": EXPECTED_PREACTIVATION_ENVIRONMENT["launcher_sha256"][
            "cs_python"
        ],
        "cslc_sha256": EXPECTED_PREACTIVATION_ENVIRONMENT["launcher_sha256"]["cslc"],
        "sdk_debug_shell_sha256": EXPECTED_PREACTIVATION_ENVIRONMENT["launcher_sha256"][
            "sdk_debug_shell"
        ],
        "mountinfo_exact_target": True,
        "mountinfo_options": {"ro": True, "rw": False},
    },
    "repository_root_pwd_bind": {
        "type": "directory",
        "mode": "rw",
        "source": "frozen-launcher-pwd-bind",
        "mountinfo_exact_target": True,
        "mountinfo_options": {"ro": False, "rw": True},
    },
    "host_home_exposed": False,
    "unbound_home_control_visible": False,
}
READ_ONLY_CONTAINER_BIND_ROLES = (
    "external_run001_archive",
    "run001_claim",
    "sdk_directory",
)
ALLOWED_WRITE_OPEN_ERRNO_PAIRS = {
    ("EACCES", 13),
    ("EROFS", 30),
}
EXPECTED_PROCESS_PATTERN_CLASSES = [
    {
        "class": "run002-wrapper",
        "pattern": "commands_m4_sparse_multicast_run002.sh",
    },
    {
        "class": "legacy-m4-wrapper",
        "pattern": "commands_m4_sparse_multicast.sh",
    },
    {
        "class": "run002-activation-gate",
        "pattern": "m4_run002_activation_gate.py",
    },
    {"class": "m4-runner", "pattern": "run_m4_sparse_multicast.py"},
    {"class": "cslc", "pattern": "(^|[[:space:]/])cslc([[:space:]]|$)"},
    {"class": "cs-python", "pattern": "(^|[[:space:]/])cs_python([[:space:]]|$)"},
    {
        "class": "sdk-debug-shell",
        "pattern": "(^|[[:space:]/])sdk_debug_shell([[:space:]]|$)",
    },
    {"class": "cerebras-sdk-sif", "pattern": "sdk-cbcore-[^[:space:]]*[.]sif"},
    {
        "class": "cerebras-simulator",
        "pattern": ("(^|[[:space:]/])(cs_sim|simfab|fabric_simulator)([[:space:]]|$)"),
    },
    {
        "class": "apptainer",
        "pattern": "(^|[[:space:]/])apptainer([[:space:]]|$)",
    },
]
POINT_IN_TIME_FILESYSTEM_SCOPE = (
    "Read-only point-in-time filesystem observation on the authorized host; "
    "not a global or future-state proof."
)
POINT_IN_TIME_PROCESS_SCOPE = (
    "Read-only point-in-time process-list observation on the authorized host; "
    "not a global or future-state proof."
)

KNOWN_AMENDMENT_3_BINDING = {
    "path": AMENDMENT_3_RELATIVE,
    "sha256": AMENDMENT_3_SHA256,
    "bytes": AMENDMENT_3_BYTES,
}
KNOWN_AMENDMENT_2_RECEIPT_BINDING = {
    "path": AMENDMENT_2_RECEIPT_RELATIVE,
    "sha256": AMENDMENT_2_RECEIPT_SHA256,
    "bytes": AMENDMENT_2_RECEIPT_BYTES,
}
KNOWN_FAILURE_CLOSURE_BINDING = {
    "path": FAILURE_CLOSURE_RELATIVE,
    "sha256": FAILURE_CLOSURE_SHA256,
    "bytes": FAILURE_CLOSURE_BYTES,
}
KNOWN_ARCHIVE_MANIFEST_BINDING = {
    "path": ARCHIVE_MANIFEST_RELATIVE,
    "sha256": ARCHIVE_MANIFEST_SHA256,
    "bytes": ARCHIVE_MANIFEST_BYTES,
}
KNOWN_EXTERNAL_ARCHIVE_BINDING = {
    "sibling_filename": EXTERNAL_ARCHIVE_NAME,
    "location_policy": "sibling-of-repository-root",
    "sha256": EXTERNAL_ARCHIVE_SHA256,
    "bytes": EXTERNAL_ARCHIVE_BYTES,
}
KNOWN_REPAIRED_PE_BINDING = {
    "path": REPAIRED_PE_RELATIVE,
    "before_sha256": OLD_PE_SHA256,
    "before_bytes": OLD_PE_BYTES,
    "after_sha256": REPAIRED_PE_SHA256,
    "after_bytes": REPAIRED_PE_BYTES,
    "executable_identifier_token_replacements_exactly": 12,
    "reverse_normalization_reconstructs_before_bytes": True,
}
HISTORICAL_NULL_PREACTIVATION_BINDING = {
    "path": INACTIVE_PREACTIVATION_RELATIVE,
    "sha256": None,
    "bytes": None,
}
NULL_PREACTIVATION_BINDING = {
    "path": PREACTIVATION_RELATIVE,
    "sha256": None,
    "bytes": None,
}
KNOWN_PRIOR_ACTIVE_AMENDMENT_3_RECEIPT_BINDING = {
    "path": AMENDMENT_3_RECEIPT_RELATIVE,
    "sha256": PRIOR_ACTIVE_AMENDMENT_3_RECEIPT_SHA256,
    "bytes": PRIOR_ACTIVE_AMENDMENT_3_RECEIPT_BYTES,
}
KNOWN_PRIOR_PREACTIVATION_BINDING = {
    "path": PRIOR_PREACTIVATION_RELATIVE,
    "sha256": PRIOR_PREACTIVATION_SHA256,
    "bytes": PRIOR_PREACTIVATION_BYTES,
}
KNOWN_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_BINDING = {
    "path": ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE,
    "sha256": ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_SHA256,
    "bytes": ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_BYTES,
}
KNOWN_Q7_QUALIFICATION_NAMESPACE_ERRATUM_BINDING = {
    "path": Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE,
    "sha256": Q7_QUALIFICATION_NAMESPACE_ERRATUM_SHA256,
    "bytes": Q7_QUALIFICATION_NAMESPACE_ERRATUM_BYTES,
}
KNOWN_ENDPOINT_AND_Q7_WINDOW_ERRATUM_BINDING = {
    "path": ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,
    "sha256": ENDPOINT_AND_Q7_WINDOW_ERRATUM_SHA256,
    "bytes": ENDPOINT_AND_Q7_WINDOW_ERRATUM_BYTES,
}
KNOWN_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BINDING = {
    "path": POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE,
    "sha256": POST_ACTIVATION_TEST_FIXTURE_ERRATUM_SHA256,
    "bytes": POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BYTES,
}
KNOWN_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BINDING = {
    "path": HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE,
    "sha256": HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_SHA256,
    "bytes": HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BYTES,
}
KNOWN_INACTIVE_REPAIR_RECEIPT_BINDING = {
    "path": RECEIPT_RELATIVE,
    "sha256": INACTIVE_REPAIR_RECEIPT_SHA256,
    "bytes": INACTIVE_REPAIR_RECEIPT_BYTES,
}
REPAIRED_PE_PROOF = {
    "rename": "packed -> packed_index",
    "executable_identifier_token_replacements_exactly": 12,
    "before_bytes": OLD_PE_BYTES,
    "before_sha256": OLD_PE_SHA256,
    "after_bytes": REPAIRED_PE_BYTES,
    "after_sha256": REPAIRED_PE_SHA256,
    "reverse_normalization_verified": True,
    "scientific_logic_changed": False,
    "compiler_acceptance_observed": False,
}


class _Snapshot:
    __slots__ = ("data", "path", "sha256", "size")

    def __init__(self, *, path: Path, data: bytes, sha256: str, size: int) -> None:
        self.path = path
        self.data = data
        self.sha256 = sha256
        self.size = size


class _StrictJsonError(ValueError):
    pass


def _metadata_key(metadata: os.stat_result) -> tuple[int, int, int, int, int]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_size,
        metadata.st_mtime_ns,
    )


def _snapshot(path: Path) -> _Snapshot:
    if path.is_symlink():
        raise ValueError(f"not a regular non-symlink file: {path}")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise ValueError(f"cannot open governance file: {path}") from exc
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"not a regular non-symlink file: {path}")
        chunks: list[bytes] = []
        while True:
            block = os.read(descriptor, 1024 * 1024)
            if not block:
                break
            chunks.append(block)
        data = b"".join(chunks)
        after = os.fstat(descriptor)
        if _metadata_key(before) != _metadata_key(after) or len(data) != before.st_size:
            raise ValueError(f"governance file changed while read: {path}")
    finally:
        os.close(descriptor)
    return _Snapshot(
        path=path.absolute(),
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
    )


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _StrictJsonError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise _StrictJsonError(f"non-finite JSON constant: {value}")


def _strict_json(snapshot: _Snapshot, label: str) -> dict[str, Any]:
    try:
        text = snapshot.data.decode("utf-8", errors="strict")
        record = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, _StrictJsonError) as exc:
        raise ValueError(f"{label} is not strict UTF-8 JSON") from exc
    if type(record) is not dict:
        raise ValueError(f"{label} root must be an object")
    return record


def _typed_equal(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        actual_dict = actual
        expected_dict = expected
        return actual_dict.keys() == expected_dict.keys() and all(
            _typed_equal(actual_dict[key], expected_dict[key]) for key in expected_dict
        )
    if type(expected) is list:
        actual_list = actual
        expected_list = expected
        return len(actual_list) == len(expected_list) and all(
            _typed_equal(left, right)
            for left, right in zip(actual_list, expected_list, strict=True)
        )
    return actual == expected


def _digest(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _commit(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def _qualification_timestamp(value: object) -> bool:
    return (
        type(value) is str
        and re.fullmatch(
            r"2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):"
            r"[0-5][0-9]:[0-5][0-9]Z",
            value,
        )
        is not None
    )


def _file_binding(snapshot: _Snapshot, relative: str) -> dict[str, object]:
    return {"path": relative, "sha256": snapshot.sha256, "bytes": snapshot.size}


def _identity(snapshot: _Snapshot, expected: dict[str, object], label: str) -> None:
    actual = {
        "path": expected["path"],
        "sha256": snapshot.sha256,
        "bytes": snapshot.size,
    }
    if not _typed_equal(actual, expected):
        raise ValueError(f"{label} identity differs")


def _validate_amendment_3_receipt_shape(
    record: dict[str, Any],
) -> dict[str, Any]:
    expected_top_level = {
        "schema",
        "version",
        "status",
        "freeze_date_utc",
        "authority",
        "owner_approval",
        "execution_scope",
        "pre_activation_observations",
        "bindings",
        "claim_boundary",
    }
    if set(record) != expected_top_level:
        raise ValueError("activation receipt top-level keys differ")
    if (
        record.get("schema") != AMENDMENT_3_SCHEMA
        or type(record.get("version")) is not int
        or record["version"] != 1
    ):
        raise ValueError("Amendment 3 receipt schema/version differs")
    if record.get("status") not in {INACTIVE_STATUS, ACTIVE_STATUS}:
        raise ValueError("Amendment 3 receipt status differs")
    if not _typed_equal(
        record.get("pre_activation_observations"),
        EXPECTED_PRE_ACTIVATION_OBSERVATIONS,
    ):
        raise ValueError("pre-activation observations differ")
    bindings = record.get("bindings")
    expected_binding_keys = {
        "amendment_3",
        "amendment_2_receipt",
        "run001_failure_closure",
        "run001_archive_manifest",
        "external_run001_archive",
        "failure_closure_commit",
        "source_repair_commit",
        "run001_activation_commit",
        "repaired_pe",
        "preactivation_qualification",
        "governance_commit",
        "qualification_custody_commit",
        "activation_parent_commit",
    }
    if type(bindings) is not dict or set(bindings) != expected_binding_keys:
        raise ValueError("Amendment 3 receipt bindings differ")
    expected_stable = {
        "amendment_3": KNOWN_AMENDMENT_3_BINDING,
        "amendment_2_receipt": KNOWN_AMENDMENT_2_RECEIPT_BINDING,
        "run001_failure_closure": KNOWN_FAILURE_CLOSURE_BINDING,
        "run001_archive_manifest": KNOWN_ARCHIVE_MANIFEST_BINDING,
        "external_run001_archive": KNOWN_EXTERNAL_ARCHIVE_BINDING,
        "failure_closure_commit": FAILURE_CLOSURE_COMMIT,
        "source_repair_commit": SOURCE_REPAIR_COMMIT,
        "run001_activation_commit": RUN001_ACTIVATION_COMMIT,
        "repaired_pe": KNOWN_REPAIRED_PE_BINDING,
    }
    for key, expected in expected_stable.items():
        if not _typed_equal(bindings.get(key), expected):
            raise ValueError(f"Amendment 3 receipt binding differs: {key}")
    return bindings


def _validate_historical_inactive_amendment_3(
    record: dict[str, Any],
) -> None:
    bindings = _validate_amendment_3_receipt_shape(record)
    if record["status"] != INACTIVE_STATUS:
        raise ValueError("historical Amendment 3 receipt is not inactive")
    if record.get("freeze_date_utc") is not None:
        raise ValueError("historical inactive freeze date differs")
    if not _typed_equal(record.get("authority"), INACTIVE_AUTHORITY):
        raise ValueError("historical inactive authority differs")
    if record.get("owner_approval") is not None:
        raise ValueError("historical inactive owner approval must be null")
    if not _typed_equal(record.get("execution_scope"), INACTIVE_EXECUTION_SCOPE):
        raise ValueError("historical inactive execution scope differs")
    if record.get("claim_boundary") != INACTIVE_CLAIM_BOUNDARY:
        raise ValueError("historical inactive claim boundary differs")
    if not _typed_equal(
        bindings.get("preactivation_qualification"),
        HISTORICAL_NULL_PREACTIVATION_BINDING,
    ):
        raise ValueError("historical inactive preactivation binding differs")
    for key in (
        "governance_commit",
        "qualification_custody_commit",
        "activation_parent_commit",
    ):
        if bindings.get(key) is not None:
            raise ValueError(f"historical inactive commit binding is not null: {key}")


def _validate_prior_active_amendment_3(
    record: dict[str, Any],
) -> dict[str, Any]:
    bindings = _validate_amendment_3_receipt_shape(record)
    if record["status"] != ACTIVE_STATUS:
        raise ValueError("prior Amendment 3 receipt is not active")

    freeze_date = record.get("freeze_date_utc")
    if (
        type(freeze_date) is not str
        or re.fullmatch(r"2026-08-(?:1[7-9]|2[0-9]|3[01])", freeze_date) is None
    ):
        raise ValueError("prior Amendment 3 activation freeze date differs")
    if not _typed_equal(record.get("authority"), ACTIVE_AUTHORITY):
        raise ValueError("prior Amendment 3 authority differs")
    if not _typed_equal(record.get("owner_approval"), EXPECTED_OWNER_APPROVAL):
        raise ValueError("prior Amendment 3 owner approval differs")
    if not _typed_equal(record.get("execution_scope"), PRIOR_ACTIVE_EXECUTION_SCOPE):
        raise ValueError("prior Amendment 3 execution scope differs")
    if record.get("claim_boundary") != ACTIVE_CLAIM_BOUNDARY:
        raise ValueError("prior Amendment 3 claim boundary differs")
    preactivation = bindings.get("preactivation_qualification")
    if not _typed_equal(preactivation, KNOWN_PRIOR_PREACTIVATION_BINDING):
        raise ValueError("prior Amendment 3 preactivation binding differs")
    expected_commits = {
        "governance_commit": PRIOR_GOVERNANCE_COMMIT,
        "qualification_custody_commit": PRIOR_QUALIFICATION_COMMIT,
        "activation_parent_commit": PRIOR_QUALIFICATION_COMMIT,
    }
    for key, expected in expected_commits.items():
        if bindings.get(key) != expected:
            raise ValueError(f"prior Amendment 3 commit binding differs: {key}")
    return bindings


def _validate_receipt(record: dict[str, Any]) -> dict[str, Any]:
    if set(record) != {
        "schema",
        "version",
        "status",
        "freeze_date_utc",
        "authority",
        "owner_approval",
        "execution_scope",
        "pre_activation_observations",
        "historical_inactive_amendment3",
        "bindings",
        "claim_boundary",
    }:
        raise ValueError("activation-repair receipt top-level keys differ")
    if (
        record.get("schema") != SCHEMA
        or type(record.get("version")) is not int
        or record["version"] != 1
    ):
        raise ValueError("activation-repair receipt schema/version differs")
    if record.get("status") not in {INACTIVE_STATUS, ACTIVE_STATUS}:
        raise ValueError("activation-repair receipt status differs")
    if not _typed_equal(
        record.get("pre_activation_observations"),
        EXPECTED_PRE_ACTIVATION_OBSERVATIONS,
    ):
        raise ValueError("activation-repair pre-activation observations differ")

    historical = record.get("historical_inactive_amendment3")
    if type(historical) is not dict or set(historical) != {
        "bytes",
        "git_blob_oid",
        "path",
        "qualification_custody_commit",
        "record",
        "sha256",
        "source_commit",
    }:
        raise ValueError("historical Amendment 3 snapshot keys differ")
    expected_historical_metadata = {
        "bytes": HISTORICAL_INACTIVE_AMENDMENT_3_BYTES,
        "git_blob_oid": HISTORICAL_INACTIVE_AMENDMENT_3_GIT_BLOB,
        "path": AMENDMENT_3_RECEIPT_RELATIVE,
        "qualification_custody_commit": PRIOR_QUALIFICATION_COMMIT,
        "sha256": HISTORICAL_INACTIVE_AMENDMENT_3_SHA256,
        "source_commit": PRIOR_GOVERNANCE_COMMIT,
    }
    if not _typed_equal(
        {key: historical.get(key) for key in expected_historical_metadata},
        expected_historical_metadata,
    ):
        raise ValueError("historical Amendment 3 snapshot metadata differs")
    historical_record = historical.get("record")
    if type(historical_record) is not dict:
        raise ValueError("historical Amendment 3 semantic record differs")
    _validate_historical_inactive_amendment_3(historical_record)

    bindings = record.get("bindings")
    expected_binding_keys = {
        "activation_parent_commit",
        "activation_receipt_provenance_erratum",
        "governance_commit",
        "preactivation_qualification",
        "prior_activation_commit",
        "prior_active_amendment_3_receipt",
        "prior_governance_commit",
        "prior_preactivation_qualification",
        "prior_qualification_custody_commit",
        "qualification_custody_commit",
    }
    if type(bindings) is not dict or set(bindings) != expected_binding_keys:
        raise ValueError("activation-repair bindings differ")
    expected_stable = {
        "activation_receipt_provenance_erratum": (
            KNOWN_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_BINDING
        ),
        "prior_activation_commit": PRIOR_ACTIVATION_COMMIT,
        "prior_active_amendment_3_receipt": (
            KNOWN_PRIOR_ACTIVE_AMENDMENT_3_RECEIPT_BINDING
        ),
        "prior_governance_commit": PRIOR_GOVERNANCE_COMMIT,
        "prior_preactivation_qualification": KNOWN_PRIOR_PREACTIVATION_BINDING,
        "prior_qualification_custody_commit": PRIOR_QUALIFICATION_COMMIT,
    }
    for key, expected in expected_stable.items():
        if not _typed_equal(bindings.get(key), expected):
            raise ValueError(f"activation-repair binding differs: {key}")

    if record["status"] == INACTIVE_STATUS:
        if record.get("freeze_date_utc") is not None:
            raise ValueError("inactive activation-repair freeze date differs")
        if not _typed_equal(record.get("authority"), INACTIVE_AUTHORITY):
            raise ValueError("inactive activation-repair authority differs")
        if record.get("owner_approval") is not None:
            raise ValueError("inactive activation-repair owner approval must be null")
        if not _typed_equal(record.get("execution_scope"), INACTIVE_EXECUTION_SCOPE):
            raise ValueError("inactive activation-repair execution scope differs")
        if record.get("claim_boundary") != INACTIVE_REPAIR_CLAIM_BOUNDARY:
            raise ValueError("inactive activation-repair claim boundary differs")
        if not _typed_equal(
            bindings.get("preactivation_qualification"),
            NULL_PREACTIVATION_BINDING,
        ):
            raise ValueError("inactive activation-repair preactivation differs")
        for key in (
            "governance_commit",
            "qualification_custody_commit",
            "activation_parent_commit",
        ):
            if bindings.get(key) is not None:
                raise ValueError(
                    f"inactive activation-repair commit binding is not null: {key}"
                )
        raise ValueError("activation repair receipt is inactive")

    freeze_date = record.get("freeze_date_utc")
    if (
        type(freeze_date) is not str
        or re.fullmatch(r"2026-09-(?:0[2-4])", freeze_date) is None
    ):
        raise ValueError("activation-repair freeze date differs")
    if not _typed_equal(record.get("authority"), ACTIVE_AUTHORITY):
        raise ValueError("activation-repair authority differs")
    if not _typed_equal(record.get("owner_approval"), EXPECTED_OWNER_APPROVAL):
        raise ValueError("activation-repair owner approval differs")
    if not _typed_equal(record.get("execution_scope"), ACTIVE_EXECUTION_SCOPE):
        raise ValueError("activation-repair execution scope differs")
    if record.get("claim_boundary") != ACTIVE_REPAIR_CLAIM_BOUNDARY:
        raise ValueError("activation-repair claim boundary differs")
    preactivation = bindings.get("preactivation_qualification")
    if (
        type(preactivation) is not dict
        or set(preactivation) != {"path", "sha256", "bytes"}
        or preactivation.get("path") != PREACTIVATION_RELATIVE
        or not _digest(preactivation.get("sha256"))
        or type(preactivation.get("bytes")) is not int
        or preactivation["bytes"] <= 0
    ):
        raise ValueError("active activation-repair preactivation is invalid")
    for key in (
        "governance_commit",
        "qualification_custody_commit",
        "activation_parent_commit",
    ):
        if not _commit(bindings.get(key)):
            raise ValueError(f"active activation-repair commit is invalid: {key}")
    if bindings["qualification_custody_commit"] != bindings["activation_parent_commit"]:
        raise ValueError(
            "activation-repair activation parent must equal qualification custody"
        )
    if bindings["governance_commit"] in {
        PRIOR_GOVERNANCE_COMMIT,
        PRIOR_ACTIVATION_COMMIT,
        bindings["qualification_custody_commit"],
    }:
        raise ValueError("activation-repair qualification must be child of governance")
    return bindings


def _validate_amendment_2_receipt(record: dict[str, Any]) -> None:
    if set(record) != {
        "schema",
        "version",
        "status",
        "freeze_date_utc",
        "authority",
        "owner_approval",
        "execution_scope",
        "bindings",
        "pre_activation_observations",
        "claim_boundary",
    }:
        raise ValueError("Amendment 2 receipt top-level keys differ")
    if (
        record.get("schema") != "waferqeq.m4-sparse-multicast-amendment-2-freeze"
        or type(record.get("version")) is not int
        or record["version"] != 1
        or record.get("status") != ACTIVE_STATUS
    ):
        raise ValueError("Amendment 2 receipt contract differs")
    authority = record.get("authority")
    if (
        type(authority) is not dict
        or authority.get("physical_wse3_execution_authorized") is not False
    ):
        raise ValueError("Amendment 2 physical-WSE boundary differs")
    scope = record.get("execution_scope")
    if type(scope) is not dict or scope.get("campaign_id") != "m4-v2-run-001":
        raise ValueError("Amendment 2 campaign binding differs")


def _validate_failure_closure(record: dict[str, Any]) -> None:
    if set(record) != {
        "schema",
        "version",
        "recorded_date_utc",
        "status",
        "campaign",
        "custody",
        "claim",
        "execution_environment",
        "precompile_gates",
        "source_manifest",
        "compiler_failure",
        "downstream_absence",
        "diagnosis",
        "archive_manifest",
        "authority",
        "claim_boundary",
    }:
        raise ValueError("run-001 failure closure top-level keys differ")
    if (
        record.get("schema") != "waferqeq.m4-v2-run001-compile-failure-closure"
        or type(record.get("version")) is not int
        or record["version"] != 1
        or record.get("status") != "consumed-terminal-compile-syntax-failure"
    ):
        raise ValueError("run-001 failure closure contract differs")
    campaign = record.get("campaign")
    if (
        type(campaign) is not dict
        or campaign.get("id") != "m4-v2-run-001"
        or campaign.get("repository_head") != RUN001_ACTIVATION_COMMIT
        or campaign.get("consumed") is not True
        or campaign.get("retry_authorized") is not False
    ):
        raise ValueError("run-001 consumed campaign differs")
    compiler = record.get("compiler_failure")
    if (
        type(compiler) is not dict
        or type(compiler.get("controlled_campaign_cslc_invocations_exactly")) is not int
        or compiler["controlled_campaign_cslc_invocations_exactly"] != 1
        or compiler.get("compiler_observed") is not True
        or compiler.get("terminal_step") != "compile"
    ):
        raise ValueError("run-001 compiler failure differs")
    absence = record.get("downstream_absence")
    for key in (
        "compiled_tree_audit_executed",
        "materialization_executed",
        "fabric_simulator_executed",
        "timer_free_qualification_executed",
        "retained_timing_executed",
        "chemistry_outcome_observed",
        "performance_outcome_observed",
        "physical_wse3_executed",
    ):
        if type(absence) is not dict or absence.get(key) is not False:
            raise ValueError(f"run-001 downstream absence differs: {key}")
    authority = record.get("authority")
    if type(authority) is not dict or any(
        value is not False for value in authority.values()
    ):
        raise ValueError("run-001 closure authority differs")
    repair = record.get("diagnosis")
    candidate = repair.get("minimal_candidate_repair") if type(repair) is dict else None
    if (
        type(candidate) is not dict
        or candidate.get("code_token_occurrences") != 12
        or candidate.get("expected_repaired_pe_bytes") != REPAIRED_PE_BYTES
        or candidate.get("expected_repaired_pe_sha256") != REPAIRED_PE_SHA256
        or repair.get("repair_compiler_confirmed") is not False
    ):
        raise ValueError("run-001 repair diagnosis differs")


def _validate_archive_manifest(record: dict[str, Any]) -> None:
    if set(record) != {"schema", "version", "archive", "members"}:
        raise ValueError("run-001 archive manifest top-level keys differ")
    if (
        record.get("schema") != "waferqeq.m4-v2-run001-failure-archive-manifest"
        or type(record.get("version")) is not int
        or record["version"] != 1
    ):
        raise ValueError("run-001 archive manifest contract differs")
    archive = record.get("archive")
    if type(archive) is not dict or not _typed_equal(
        {key: archive.get(key) for key in ("name", "bytes", "sha256")},
        {
            "name": EXTERNAL_ARCHIVE_NAME,
            "bytes": EXTERNAL_ARCHIVE_BYTES,
            "sha256": EXTERNAL_ARCHIVE_SHA256,
        },
    ):
        raise ValueError("run-001 external archive binding differs")
    members = record.get("members")
    if (
        type(members) is not list
        or type(archive.get("member_count")) is not int
        or archive["member_count"] != 39
        or len(members) != 39
    ):
        raise ValueError("run-001 archive member ledger differs")


def _validate_repaired_pe(snapshot: _Snapshot) -> None:
    if snapshot.size != REPAIRED_PE_BYTES or snapshot.sha256 != REPAIRED_PE_SHA256:
        raise ValueError("repaired PE identity differs")
    try:
        text = snapshot.data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("repaired PE is not strict UTF-8") from exc
    executable = "\n".join(line.split("//", 1)[0] for line in text.splitlines())
    if len(re.findall(r"\bpacked_index\b", executable)) != 12:
        raise ValueError("repaired PE token count differs")
    if re.search(r"\bpacked\b", executable) is not None:
        raise ValueError("repaired PE retains the rejected identifier")
    normalized = re.sub(rb"\bpacked_index\b", b"packed", snapshot.data)
    if (
        len(normalized) != OLD_PE_BYTES
        or hashlib.sha256(normalized).hexdigest() != OLD_PE_SHA256
    ):
        raise ValueError("repaired PE reverse normalization differs")


def _validate_read_only_bind_role(
    value: object,
    expected: dict[str, object],
    role: str,
) -> None:
    if type(value) is not dict:
        raise ValueError(f"container-bind qualification field differs: {role}")
    record = value
    if set(record) != set(expected) | {
        "write_open_rejected",
        "write_open_errno",
    }:
        raise ValueError(f"container-bind qualification field differs: {role}")
    fixed = {key: record.get(key) for key in expected}
    if not _typed_equal(fixed, expected):
        raise ValueError(f"container-bind qualification field differs: {role}")
    if record.get("write_open_rejected") is not True:
        raise ValueError(f"container write-open denial differs: {role}")
    observed_errno = record.get("write_open_errno")
    if type(observed_errno) is not dict or set(observed_errno) != {
        "name",
        "number",
    }:
        raise ValueError(f"container write-open errno differs: {role}")
    name = observed_errno.get("name")
    number = observed_errno.get("number")
    if (
        type(name) is not str
        or type(number) is not int
        or (name, number) not in ALLOWED_WRITE_OPEN_ERRNO_PAIRS
    ):
        raise ValueError(f"container write-open errno differs: {role}")


_MOUNTINFO_ESCAPES = {
    "040": " ",
    "011": "\t",
    "012": "\n",
    "134": "\\",
}


def _decode_mountinfo_field(value: str) -> str:
    for match in re.finditer(r"\\([0-9]{3})", value):
        if match.group(1) not in _MOUNTINFO_ESCAPES:
            raise ValueError("contained-home mountinfo escape differs")
    return re.sub(
        r"\\(040|011|012|134)",
        lambda match: _MOUNTINFO_ESCAPES[match.group(1)],
        value,
    )


def _validate_mountinfo_option_list(
    value: object,
    raw: str,
    label: str,
) -> list[str]:
    expected = raw.split(",")
    if (
        type(value) is not list
        or any(type(item) is not str or not item for item in value)
        or value != expected
        or len(set(value)) != len(value)
    ):
        raise ValueError(f"contained-home mountinfo {label} differ")
    return value


def _validate_qualification_namespace(
    value: object,
    governance_commit: str,
) -> tuple[str, str, bytes]:
    if type(value) is not dict or set(value) != {"series", "attempt"}:
        raise ValueError("preactivation qualification namespace differs")
    attempt = value.get("attempt")
    if (
        value.get("series") != Q7_QUALIFICATION_NAMESPACE_SERIES
        or type(attempt) is not int
        or not Q7_QUALIFICATION_ATTEMPT_MINIMUM
        <= attempt
        <= Q7_QUALIFICATION_ATTEMPT_MAXIMUM
    ):
        raise ValueError("preactivation qualification namespace differs")
    governance_prefix = governance_commit[:QUALIFICATION_GOVERNANCE_PREFIX_LENGTH]
    if len(governance_prefix) != QUALIFICATION_GOVERNANCE_PREFIX_LENGTH:
        raise ValueError("preactivation qualification namespace differs")
    attempt_component = f"attempt-{attempt:03d}"
    evidence_relative = (
        f"results/m4-run002-q7-preactivation-{governance_prefix}-{attempt_component}"
    )
    control_path = (
        "/home/ubuntu/waferqeq-q7-unbound-control-"
        f"{governance_prefix}-{attempt_component}.txt"
    )
    control_payload = f"waferqeq-q7-unbound-control-{governance_prefix}\n".encode(
        "ascii"
    )
    if len(control_payload) != 41:
        raise ValueError("contained-home host control payload length differs")
    return evidence_relative, control_path, control_payload


def _validate_host_home_control(
    value: object,
    expected_path: str,
    expected_payload: bytes,
) -> None:
    if type(value) is not dict or set(value) != {
        "path",
        "inside_visible",
        "before",
        "after",
        "host_unchanged_after_probe",
    }:
        raise ValueError("contained-home host control differs")
    if (
        value.get("path") != expected_path
        or value.get("inside_visible") is not False
        or value.get("host_unchanged_after_probe") is not True
    ):
        raise ValueError("contained-home host control differs")
    before = value.get("before")
    after = value.get("after")
    snapshot_keys = {
        "present",
        "symlink",
        "type",
        "mode",
        "bytes",
        "sha256",
        "device_inode",
    }
    expected_sha256 = hashlib.sha256(expected_payload).hexdigest()
    for snapshot in (before, after):
        if type(snapshot) is not dict or set(snapshot) != snapshot_keys:
            raise ValueError("contained-home host control snapshot differs")
        if (
            snapshot.get("present") is not True
            or snapshot.get("symlink") is not False
            or snapshot.get("type") != "regular"
            or snapshot.get("mode") != "0400"
            or type(snapshot.get("bytes")) is not int
            or snapshot.get("bytes") != len(expected_payload)
            or snapshot.get("sha256") != expected_sha256
            or type(snapshot.get("device_inode")) is not str
            or re.fullmatch(r"[0-9]+:[0-9]+", snapshot["device_inode"]) is None
        ):
            raise ValueError("contained-home host control snapshot differs")
    if not _typed_equal(before, after):
        raise ValueError("contained-home host control changed after probe")


def _validate_contained_home_mount(
    value: object,
    expected_control_path: str,
    expected_control_payload: bytes,
) -> None:
    if type(value) is not dict or set(value) != {
        "classification",
        "path",
        "mountinfo_exact_target",
        "mountinfo",
        "host_home_control",
    }:
        raise ValueError("contained-home mount ledger differs")
    if (
        value.get("classification") != "containall-private-home"
        or value.get("path") != "/home/ubuntu"
        or value.get("mountinfo_exact_target") is not True
    ):
        raise ValueError("contained-home mount classification differs")
    mountinfo = value.get("mountinfo")
    if type(mountinfo) is not dict or set(mountinfo) != {
        "raw_line",
        "raw_line_sha256",
        "mount_id",
        "parent_id",
        "major_minor",
        "root",
        "mount_point",
        "mount_options",
        "optional_fields",
        "filesystem_type",
        "mount_source",
        "super_options",
    }:
        raise ValueError("contained-home mountinfo ledger differs")
    raw_line = mountinfo.get("raw_line")
    if (
        type(raw_line) is not str
        or not raw_line
        or "\n" in raw_line
        or "\r" in raw_line
        or "\x00" in raw_line
        or mountinfo.get("raw_line_sha256")
        != hashlib.sha256(raw_line.encode("utf-8")).hexdigest()
    ):
        raise ValueError("contained-home raw mountinfo identity differs")
    fields = raw_line.split(" ")
    if "" in fields or "-" not in fields:
        raise ValueError("contained-home raw mountinfo structure differs")
    separator = fields.index("-")
    if separator < 6 or len(fields) != separator + 4:
        raise ValueError("contained-home raw mountinfo structure differs")
    try:
        mount_id = int(fields[0])
        parent_id = int(fields[1])
    except ValueError as exc:
        raise ValueError("contained-home mountinfo identifiers differ") from exc
    if (
        mount_id <= 0
        or parent_id < 0
        or str(mount_id) != fields[0]
        or str(parent_id) != fields[1]
        or type(mountinfo.get("mount_id")) is not int
        or mountinfo.get("mount_id") != mount_id
        or type(mountinfo.get("parent_id")) is not int
        or mountinfo.get("parent_id") != parent_id
        or re.fullmatch(r"[0-9]+:[0-9]+", fields[2]) is None
        or mountinfo.get("major_minor") != fields[2]
    ):
        raise ValueError("contained-home mountinfo identifiers differ")
    root = _decode_mountinfo_field(fields[3])
    mount_point = _decode_mountinfo_field(fields[4])
    mount_source = _decode_mountinfo_field(fields[separator + 2])
    if (
        mountinfo.get("root") != root
        or mountinfo.get("mount_point") != mount_point
        or mount_point != value["path"]
        or type(mountinfo.get("filesystem_type")) is not str
        or not mountinfo["filesystem_type"]
        or mountinfo["filesystem_type"] != fields[separator + 1]
        or type(mountinfo.get("mount_source")) is not str
        or not mountinfo["mount_source"]
        or mountinfo["mount_source"] != mount_source
    ):
        raise ValueError("contained-home decoded mountinfo fields differ")
    mount_options = _validate_mountinfo_option_list(
        mountinfo.get("mount_options"), fields[5], "mount options"
    )
    _validate_mountinfo_option_list(
        mountinfo.get("super_options"),
        fields[separator + 3],
        "super options",
    )
    optional_fields = mountinfo.get("optional_fields")
    if (
        type(optional_fields) is not list
        or any(type(item) is not str or not item for item in optional_fields)
        or optional_fields != fields[6:separator]
    ):
        raise ValueError("contained-home mountinfo optional fields differ")
    if ("ro" in mount_options) == ("rw" in mount_options):
        raise ValueError("contained-home mountinfo ro/rw classification differs")
    _validate_host_home_control(
        value.get("host_home_control"),
        expected_control_path,
        expected_control_payload,
    )


def _validate_container_bind_contract(
    value: object,
    junit_sha256: object,
    expected_control_path: str,
    expected_control_payload: bytes,
) -> None:
    if type(value) is not dict:
        raise ValueError("container-bind qualification ledger differs")
    record = value
    expected_keys = set(EXPECTED_CONTAINER_BIND_LEDGER_FIXED) | {
        "contained_home_mount",
        "repository_root_persistence",
    }
    if set(record) != expected_keys:
        raise ValueError("container-bind qualification ledger differs")
    for key, expected in EXPECTED_CONTAINER_BIND_LEDGER_FIXED.items():
        if key in READ_ONLY_CONTAINER_BIND_ROLES:
            _validate_read_only_bind_role(record.get(key), expected, key)
        elif not _typed_equal(record.get(key), expected):
            raise ValueError(f"container-bind qualification field differs: {key}")
    _validate_contained_home_mount(
        record.get("contained_home_mount"),
        expected_control_path,
        expected_control_payload,
    )
    persistence = record.get("repository_root_persistence")
    if type(persistence) is not dict or set(persistence) != {
        "qualified_output",
        "focused_tests_junit",
        "both_persisted_and_host_rehashed",
    }:
        raise ValueError("repository-root persistence ledger differs")
    if persistence.get("both_persisted_and_host_rehashed") is not True:
        raise ValueError("repository-root persistence was not demonstrated")
    for name, path_role in (
        ("qualified_output", "qualified-output-probe"),
        ("focused_tests_junit", "focused-tests-junit"),
    ):
        artifact = persistence.get(name)
        if type(artifact) is not dict or set(artifact) != {
            "path_role",
            "inside_bytes",
            "inside_sha256",
            "host_bytes",
            "host_sha256",
            "persisted",
            "host_rehashed",
        }:
            raise ValueError(f"repository-root artifact ledger differs: {name}")
        inside_bytes = artifact.get("inside_bytes")
        host_bytes = artifact.get("host_bytes")
        inside_sha256 = artifact.get("inside_sha256")
        host_sha256 = artifact.get("host_sha256")
        if (
            artifact.get("path_role") != path_role
            or type(inside_bytes) is not int
            or inside_bytes <= 0
            or type(host_bytes) is not int
            or host_bytes != inside_bytes
            or not _digest(inside_sha256)
            or host_sha256 != inside_sha256
            or artifact.get("persisted") is not True
            or artifact.get("host_rehashed") is not True
        ):
            raise ValueError(f"repository-root artifact evidence differs: {name}")
    junit = persistence["focused_tests_junit"]
    if junit["host_sha256"] != junit_sha256:
        raise ValueError("persisted JUnit digest differs from test qualification")


def _validate_host_machine_identity_evidence(
    value: object,
    governance_commit: str,
    evidence_relative: str,
) -> None:
    if type(value) is not dict or set(value) != {
        "path",
        "bytes",
        "sha256",
        "host_rehashed",
        "record",
    }:
        raise ValueError("host machine-identity evidence binding differs")
    expected_path = f"{evidence_relative}/records/host-machine-identity.json"
    if value.get("path") != expected_path or value.get("host_rehashed") is not True:
        raise ValueError("host machine-identity evidence custody differs")
    record = value.get("record")
    if type(record) is not dict or set(record) != {
        "authority",
        "claim_boundary",
        "governance_commit",
        "host_machine_identity",
        "observation_scope",
        "observed_date_utc",
        "schema",
        "status",
        "version",
    }:
        raise ValueError("host machine-identity evidence record differs")
    if (
        record.get("schema") != HOST_MACHINE_IDENTITY_EVIDENCE_SCHEMA
        or type(record.get("version")) is not int
        or record["version"] != 1
        or record.get("status") != HOST_MACHINE_IDENTITY_EVIDENCE_STATUS
        or record.get("governance_commit") != governance_commit
        or record.get("observation_scope") != POINT_IN_TIME_FILESYSTEM_SCOPE
        or not _qualification_timestamp(record.get("observed_date_utc"))
        or record.get("claim_boundary") != HOST_MACHINE_IDENTITY_EVIDENCE_CLAIM_BOUNDARY
        or not _typed_equal(
            record.get("host_machine_identity"), EXPECTED_HOST_MACHINE_IDENTITY
        )
        or not _typed_equal(record.get("authority"), EXPECTED_PREACTIVATION_AUTHORITY)
    ):
        raise ValueError("host machine-identity evidence semantics differ")
    try:
        rendered = (
            json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
        ).encode("ascii")
    except (TypeError, UnicodeEncodeError) as exc:
        raise ValueError(
            "host machine-identity evidence is not canonical ASCII"
        ) from exc
    if (
        type(value.get("bytes")) is not int
        or value["bytes"] != len(rendered)
        or value.get("sha256") != hashlib.sha256(rendered).hexdigest()
    ):
        raise ValueError("host machine-identity evidence identity differs")


def _validate_preactivation(
    record: dict[str, Any],
    *,
    amendment_snapshot: _Snapshot,
    amendment_2_snapshot: _Snapshot,
    closure_snapshot: _Snapshot,
    archive_manifest_snapshot: _Snapshot,
    external_archive_snapshot: _Snapshot,
    gate_e_archive_snapshot: _Snapshot,
    failure_verifier_v1_snapshot: _Snapshot,
    failure_verifier_v2_snapshot: _Snapshot,
    governance_test_snapshots: list[_Snapshot],
    repaired_pe_snapshot: _Snapshot,
    gate_snapshot: _Snapshot,
    wrapper_snapshot: _Snapshot,
    container_bind_repair_addendum_snapshot: _Snapshot,
    q3_attempt001_failure_closure_snapshot: _Snapshot,
    q4_attempt002_failure_closure_snapshot: _Snapshot,
    q4_attempt002_failure_verifier_v1_snapshot: _Snapshot,
    q4_attempt002_failure_verifier_v2_snapshot: _Snapshot,
    q4_attempt003_failure_closure_snapshot: _Snapshot,
    q4_attempt003_failure_verifier_snapshot: _Snapshot,
    q4_attempt004_failure_closure_snapshot: _Snapshot,
    q4_attempt004_failure_verifier_snapshot: _Snapshot,
    q4_attempt005_failure_closure_snapshot: _Snapshot,
    q4_attempt005_failure_verifier_snapshot: _Snapshot,
    q4_attempt006_failure_closure_snapshot: _Snapshot,
    q4_attempt006_failure_verifier_snapshot: _Snapshot,
    mount_denial_semantics_erratum_snapshot: _Snapshot,
    python_isolation_semantics_erratum_snapshot: _Snapshot,
    home_containment_semantics_erratum_snapshot: _Snapshot,
    run001_replay_isolation_semantics_erratum_snapshot: _Snapshot,
    container_machine_id_semantics_erratum_snapshot: _Snapshot,
    prior_active_amendment_3_receipt_snapshot: _Snapshot,
    activation_receipt_provenance_erratum_snapshot: _Snapshot,
    q7_qualification_namespace_erratum_snapshot: _Snapshot,
    endpoint_and_q7_window_erratum_snapshot: _Snapshot,
    post_activation_test_fixture_erratum_snapshot: _Snapshot,
    historical_g13_inactive_repair_fixture_snapshot: _Snapshot,
) -> str:
    if set(record) != {
        "schema",
        "version",
        "recorded_date_utc",
        "status",
        "source",
        "execution_environment",
        "inputs",
        "qualification",
        "authority",
        "pre_activation_observations",
        "claim_boundary",
    }:
        raise ValueError("preactivation qualification top-level keys differ")
    if (
        record.get("schema")
        != "waferqeq.m4-sparse-multicast-run002-preactivation-qualification"
        or type(record.get("version")) is not int
        or record["version"] != 7
        or record.get("status") != "compiler-free-run002-preactivation-passed"
    ):
        raise ValueError("preactivation qualification schema/status differs")
    recorded = record.get("recorded_date_utc")
    if not _qualification_timestamp(recorded):
        raise ValueError("preactivation qualification timestamp differs")
    source = record.get("source")
    if type(source) is not dict or set(source) != {
        "branch",
        "remote",
        "private",
        "failure_closure_commit",
        "source_repair_commit",
        "governance_commit",
    }:
        raise ValueError("preactivation qualification source differs")
    if not _typed_equal(
        {key: source.get(key) for key in ("branch", "remote", "private")},
        {
            "branch": "agent/m4-sparse-multicast-v2",
            "remote": "https://github.com/eyupbasaran/wafer-qeq.git",
            "private": True,
        },
    ):
        raise ValueError("preactivation repository identity differs")
    if source.get("failure_closure_commit") != FAILURE_CLOSURE_COMMIT:
        raise ValueError("preactivation failure-closure commit differs")
    if source.get("source_repair_commit") != SOURCE_REPAIR_COMMIT:
        raise ValueError("preactivation source-repair commit differs")
    governance_commit = source.get("governance_commit")
    if not _commit(governance_commit):
        raise ValueError("preactivation governance commit is invalid")
    if not _typed_equal(
        record.get("execution_environment"), EXPECTED_PREACTIVATION_ENVIRONMENT
    ):
        raise ValueError("preactivation execution environment differs")
    if not _typed_equal(
        record.get("pre_activation_observations"),
        EXPECTED_PRE_ACTIVATION_OBSERVATIONS,
    ):
        raise ValueError("preactivation observations differ")
    if not _typed_equal(record.get("authority"), EXPECTED_PREACTIVATION_AUTHORITY):
        raise ValueError("preactivation authority differs")
    if record.get("claim_boundary") != PREACTIVATION_CLAIM_BOUNDARY:
        raise ValueError("preactivation claim boundary differs")

    inputs = record.get("inputs")
    expected_inputs = {
        "amendment_3": _file_binding(amendment_snapshot, AMENDMENT_3_RELATIVE),
        "historical_inactive_amendment3": (
            EXPECTED_HISTORICAL_INACTIVE_AMENDMENT3_PROVENANCE
        ),
        "inactive_activation_repair_receipt": (KNOWN_INACTIVE_REPAIR_RECEIPT_BINDING),
        "prior_active_amendment_3_receipt": _file_binding(
            prior_active_amendment_3_receipt_snapshot,
            AMENDMENT_3_RECEIPT_RELATIVE,
        ),
        "activation_receipt_provenance_erratum": _file_binding(
            activation_receipt_provenance_erratum_snapshot,
            ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE,
        ),
        "q7_qualification_namespace_erratum": _file_binding(
            q7_qualification_namespace_erratum_snapshot,
            Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE,
        ),
        "endpoint_and_q7_window_erratum": _file_binding(
            endpoint_and_q7_window_erratum_snapshot,
            ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,
        ),
        "post_activation_test_fixture_erratum": _file_binding(
            post_activation_test_fixture_erratum_snapshot,
            POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE,
        ),
        "historical_g13_inactive_activation_repair_fixture": _file_binding(
            historical_g13_inactive_repair_fixture_snapshot,
            HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE,
        ),
        "amendment_2_receipt": _file_binding(
            amendment_2_snapshot, AMENDMENT_2_RECEIPT_RELATIVE
        ),
        "run001_failure_closure": _file_binding(
            closure_snapshot, FAILURE_CLOSURE_RELATIVE
        ),
        "run001_archive_manifest": _file_binding(
            archive_manifest_snapshot, ARCHIVE_MANIFEST_RELATIVE
        ),
        "external_run001_archive": KNOWN_EXTERNAL_ARCHIVE_BINDING,
        "gate_e_archive": KNOWN_GATE_E_ARCHIVE_BINDING,
        "run001_failure_verifier_v1": _file_binding(
            failure_verifier_v1_snapshot, FAILURE_VERIFIER_V1_RELATIVE
        ),
        "run001_failure_verifier_v2": _file_binding(
            failure_verifier_v2_snapshot, FAILURE_VERIFIER_V2_RELATIVE
        ),
        "governance_tests": [
            _file_binding(snapshot, relative)
            for snapshot, relative in zip(
                governance_test_snapshots,
                GOVERNANCE_TEST_RELATIVES,
                strict=True,
            )
        ],
        "repaired_pe": KNOWN_REPAIRED_PE_BINDING,
        "activation_gate": _file_binding(gate_snapshot, GATE_RELATIVE),
        "wrapper": _file_binding(wrapper_snapshot, WRAPPER_RELATIVE),
        "container_bind_repair_addendum": _file_binding(
            container_bind_repair_addendum_snapshot,
            CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE,
        ),
        "q3_attempt001_failure_closure": _file_binding(
            q3_attempt001_failure_closure_snapshot,
            Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt002_failure_closure": _file_binding(
            q4_attempt002_failure_closure_snapshot,
            Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt002_failure_verifier_v1": _file_binding(
            q4_attempt002_failure_verifier_v1_snapshot,
            Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE,
        ),
        "q4_attempt002_failure_verifier_v2": _file_binding(
            q4_attempt002_failure_verifier_v2_snapshot,
            Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE,
        ),
        "q4_attempt003_failure_closure": _file_binding(
            q4_attempt003_failure_closure_snapshot,
            Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt003_failure_verifier": _file_binding(
            q4_attempt003_failure_verifier_snapshot,
            Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE,
        ),
        "q4_attempt004_failure_closure": _file_binding(
            q4_attempt004_failure_closure_snapshot,
            Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt004_failure_verifier": _file_binding(
            q4_attempt004_failure_verifier_snapshot,
            Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE,
        ),
        "q4_attempt005_failure_closure": _file_binding(
            q4_attempt005_failure_closure_snapshot,
            Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt005_failure_verifier": _file_binding(
            q4_attempt005_failure_verifier_snapshot,
            Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE,
        ),
        "q4_attempt006_failure_closure": _file_binding(
            q4_attempt006_failure_closure_snapshot,
            Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt006_failure_verifier": _file_binding(
            q4_attempt006_failure_verifier_snapshot,
            Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE,
        ),
        "mount_denial_semantics_erratum": _file_binding(
            mount_denial_semantics_erratum_snapshot,
            MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "python_isolation_semantics_erratum": _file_binding(
            python_isolation_semantics_erratum_snapshot,
            PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "home_containment_semantics_erratum": _file_binding(
            home_containment_semantics_erratum_snapshot,
            HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "run001_replay_isolation_semantics_erratum": _file_binding(
            run001_replay_isolation_semantics_erratum_snapshot,
            RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "container_machine_id_semantics_erratum": _file_binding(
            container_machine_id_semantics_erratum_snapshot,
            CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "dataset": EXPECTED_DATASET_INPUTS,
    }
    if not _typed_equal(inputs, expected_inputs):
        raise ValueError("preactivation input bindings differ")
    if (
        external_archive_snapshot.size != EXTERNAL_ARCHIVE_BYTES
        or external_archive_snapshot.sha256 != EXTERNAL_ARCHIVE_SHA256
        or gate_e_archive_snapshot.size != GATE_E_ARCHIVE_BYTES
        or gate_e_archive_snapshot.sha256 != GATE_E_ARCHIVE_SHA256
        or failure_verifier_v1_snapshot.size
        != KNOWN_FAILURE_VERIFIER_V1_BINDING["bytes"]
        or failure_verifier_v1_snapshot.sha256
        != KNOWN_FAILURE_VERIFIER_V1_BINDING["sha256"]
        or failure_verifier_v2_snapshot.size
        != KNOWN_FAILURE_VERIFIER_V2_BINDING["bytes"]
        or failure_verifier_v2_snapshot.sha256
        != KNOWN_FAILURE_VERIFIER_V2_BINDING["sha256"]
        or repaired_pe_snapshot.size != REPAIRED_PE_BYTES
        or repaired_pe_snapshot.sha256 != REPAIRED_PE_SHA256
    ):
        raise ValueError("preactivation external/source input identity differs")

    qualification = record.get("qualification")
    if type(qualification) is not dict or set(qualification) != {
        "bash_syntax_passed",
        "focused_test_modules",
        "tests",
        "junit_sha256",
        "source_bindings_verified",
        "git_custody_verified",
        "authorized_host_verified",
        "sdk_artifact_verified",
        "launcher_hashes_verified",
        "run001_failure_closure_replay",
        "q4_attempt002_failure_closure_replay",
        "q4_attempt003_failure_closure_replay",
        "q4_attempt004_failure_closure_replay",
        "q4_attempt005_failure_closure_replay",
        "q4_attempt006_failure_closure_replay",
        "external_run001_archive_verified",
        "gate_e_archive_verified",
        "repaired_pe_proof",
        "inactive_activation_gate",
        "host_oracle",
        "host_only_sha256",
        "qualification_namespace",
        "host_machine_identity_evidence",
        "one_shot_state",
        "live_process_census",
        "container_bind_contract",
    }:
        raise ValueError("preactivation qualification ledger differs")
    (
        evidence_relative,
        expected_control_path,
        expected_control_payload,
    ) = _validate_qualification_namespace(
        qualification.get("qualification_namespace"),
        governance_commit,
    )
    for flag in (
        "bash_syntax_passed",
        "source_bindings_verified",
        "git_custody_verified",
        "authorized_host_verified",
        "sdk_artifact_verified",
        "launcher_hashes_verified",
        "external_run001_archive_verified",
        "gate_e_archive_verified",
    ):
        if qualification.get(flag) is not True:
            raise ValueError(f"preactivation qualification flag differs: {flag}")
    if EXPECTED_FOCUSED_TEST_COUNT <= 0:
        raise ValueError("preactivation focused test count is not frozen")
    if not _typed_equal(
        qualification.get("focused_test_modules"), EXPECTED_FOCUSED_MODULES
    ):
        raise ValueError("preactivation focused module ledger differs")
    if not _typed_equal(
        qualification.get("tests"),
        {
            "count": EXPECTED_FOCUSED_TEST_COUNT,
            "failures": 0,
            "errors": 0,
            "skipped": 0,
        },
    ):
        raise ValueError("preactivation test gate differs")
    if not _digest(qualification.get("junit_sha256")):
        raise ValueError("preactivation JUnit digest is invalid")
    if not _typed_equal(qualification.get("repaired_pe_proof"), REPAIRED_PE_PROOF):
        raise ValueError("preactivation repaired-PE proof differs")
    inactive = qualification.get("inactive_activation_gate")
    if type(inactive) is not dict or set(inactive) != {
        "rejected",
        "exit_status",
        "error_contains",
        "stdout_sha256",
        "stderr_sha256",
        "exit_status_sha256",
    }:
        raise ValueError("inactive-gate replay ledger differs")
    if inactive.get("rejected") is not True or (
        type(inactive.get("exit_status")) is not int or inactive["exit_status"] != 1
    ):
        raise ValueError("inactive activation gate was not demonstrated")
    if (
        inactive.get("error_contains")
        != "ValueError: activation repair receipt is inactive"
    ):
        raise ValueError("inactive activation-gate reason differs")
    for key in ("stdout_sha256", "stderr_sha256", "exit_status_sha256"):
        if not _digest(inactive.get(key)):
            raise ValueError(f"inactive activation-gate digest is invalid: {key}")
    if not _typed_equal(qualification.get("host_oracle"), EXPECTED_HOST_ORACLE):
        raise ValueError("preactivation host oracle differs")
    if qualification.get("host_only_sha256") != EXPECTED_HOST_ONLY_SHA256:
        raise ValueError("preactivation host-only digest differs")
    _validate_host_machine_identity_evidence(
        qualification.get("host_machine_identity_evidence"),
        governance_commit,
        evidence_relative,
    )
    _validate_container_bind_contract(
        qualification.get("container_bind_contract"),
        qualification.get("junit_sha256"),
        expected_control_path,
        expected_control_payload,
    )
    replay = qualification.get("run001_failure_closure_replay")
    if not _typed_equal(
        replay,
        {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": 613,
            "stdout_sha256": EXPECTED_FAILURE_REPLAY_STDOUT_SHA256,
            "stderr_sha256": (
                "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
            ),
            "result": EXPECTED_RUN001_FAILURE_REPLAY,
        },
    ):
        raise ValueError("run-001 failure-closure replay differs")
    q4_attempt002_replay = qualification.get("q4_attempt002_failure_closure_replay")
    if not _typed_equal(
        q4_attempt002_replay,
        {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": 506,
            "stdout_sha256": EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY_STDOUT_SHA256,
            "stderr_sha256": EXPECTED_EMPTY_SHA256,
            "result": EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY,
        },
    ):
        raise ValueError("Q4 attempt-002 failure-closure replay differs")
    q4_attempt003_replay = qualification.get("q4_attempt003_failure_closure_replay")
    if not _typed_equal(
        q4_attempt003_replay,
        {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": 586,
            "stdout_sha256": EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY_STDOUT_SHA256,
            "stderr_sha256": EXPECTED_EMPTY_SHA256,
            "result": EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY,
        },
    ):
        raise ValueError("Q4 attempt-003 failure-closure replay differs")
    q4_attempt004_replay = qualification.get("q4_attempt004_failure_closure_replay")
    if not _typed_equal(
        q4_attempt004_replay,
        {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY_STDOUT_BYTES,
            "stdout_sha256": EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY_STDOUT_SHA256,
            "stderr_sha256": EXPECTED_EMPTY_SHA256,
            "result": EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY,
        },
    ):
        raise ValueError("Q4 attempt-004 failure-closure replay differs")
    q4_attempt005_replay = qualification.get("q4_attempt005_failure_closure_replay")
    if not _typed_equal(
        q4_attempt005_replay,
        {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_BYTES,
            "stdout_sha256": EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_SHA256,
            "stderr_sha256": EXPECTED_EMPTY_SHA256,
            "result": EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY,
        },
    ):
        raise ValueError("Q4 attempt-005 failure-closure replay differs")
    q4_attempt006_replay = qualification.get("q4_attempt006_failure_closure_replay")
    if not _typed_equal(
        q4_attempt006_replay,
        {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_BYTES,
            "stdout_sha256": EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_SHA256,
            "stderr_sha256": EXPECTED_EMPTY_SHA256,
            "result": EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY,
        },
    ):
        raise ValueError("Q4 attempt-006 failure-closure replay differs")
    one_shot = qualification.get("one_shot_state")
    if type(one_shot) is not dict or set(one_shot) != {
        "observed_date_utc",
        "observation_scope",
        "run001_claim",
        "run002_claim",
        "run002_results_root",
    }:
        raise ValueError("one-shot state observation differs")
    if not _qualification_timestamp(one_shot.get("observed_date_utc")):
        raise ValueError("one-shot state timestamp differs")
    if one_shot.get("observation_scope") != POINT_IN_TIME_FILESYSTEM_SCOPE:
        raise ValueError("one-shot state observation scope differs")
    if not _typed_equal(one_shot.get("run001_claim"), EXPECTED_RUN001_CLAIM):
        raise ValueError("run-001 machine-global claim state differs")
    if not _typed_equal(one_shot.get("run002_claim"), EXPECTED_RUN002_CLAIM_ABSENCE):
        raise ValueError("run-002 machine-global claim is not fresh")
    if not _typed_equal(
        one_shot.get("run002_results_root"), EXPECTED_RUN002_RESULTS_ABSENCE
    ):
        raise ValueError("run-002 result root is not fresh")
    census = qualification.get("live_process_census")
    if type(census) is not dict or set(census) != {
        "pattern_classes",
        "pre",
        "post",
        "both_zero_relevant_processes",
    }:
        raise ValueError("live process census differs")
    if not _typed_equal(
        census.get("pattern_classes"), EXPECTED_PROCESS_PATTERN_CLASSES
    ):
        raise ValueError("live process census pattern classes differ")
    if census.get("both_zero_relevant_processes") is not True:
        raise ValueError("live process census agreement differs")
    for phase in ("pre", "post"):
        observation = census.get(phase)
        if type(observation) is not dict or set(observation) != {
            "observed_date_utc",
            "observation_scope",
            "command",
            "relevant_process_count",
            "relevant_processes",
        }:
            raise ValueError(f"live process census {phase} record differs")
        if not _qualification_timestamp(observation.get("observed_date_utc")):
            raise ValueError(f"live process census {phase} timestamp differs")
        if observation.get("observation_scope") != POINT_IN_TIME_PROCESS_SCOPE:
            raise ValueError(f"live process census {phase} scope differs")
        if observation.get("command") != "ps -ww -eo pid=,ppid=,args=":
            raise ValueError(f"live process census {phase} command differs")
        if (
            type(observation.get("relevant_process_count")) is not int
            or observation["relevant_process_count"] != 0
            or not _typed_equal(observation.get("relevant_processes"), [])
        ):
            raise ValueError(f"relevant live process census is nonzero: {phase}")
    return governance_commit


def validate_activation(
    receipt_path: Path,
    amendment_path: Path,
    amendment_2_receipt_path: Path,
    failure_closure_path: Path,
    archive_manifest_path: Path,
    run001_failure_verifier_v2_path: Path,
    preactivation_qualification_path: Path,
    repaired_pe_path: Path,
    container_bind_repair_addendum_path: Path,
    q3_attempt001_failure_closure_path: Path,
    q4_attempt002_failure_closure_path: Path,
    q4_attempt002_failure_verifier_v1_path: Path,
    q4_attempt002_failure_verifier_v2_path: Path,
    q4_attempt003_failure_closure_path: Path,
    q4_attempt003_failure_verifier_path: Path,
    q4_attempt004_failure_closure_path: Path,
    q4_attempt004_failure_verifier_path: Path,
    q4_attempt005_failure_closure_path: Path,
    q4_attempt005_failure_verifier_path: Path,
    q4_attempt006_failure_closure_path: Path,
    q4_attempt006_failure_verifier_path: Path,
    mount_denial_semantics_erratum_path: Path,
    python_isolation_semantics_erratum_path: Path,
    home_containment_semantics_erratum_path: Path,
    run001_replay_isolation_semantics_erratum_path: Path,
    container_machine_id_semantics_erratum_path: Path,
    prior_active_amendment_3_receipt_path: Path,
    activation_receipt_provenance_erratum_path: Path,
    q7_qualification_namespace_erratum_path: Path,
    endpoint_and_q7_window_erratum_path: Path,
) -> dict[str, Any]:
    receipt_snapshot = _snapshot(receipt_path)
    receipt = _strict_json(receipt_snapshot, "activation receipt")
    bindings = _validate_receipt(receipt)

    # Every active dependency is opened and read exactly once into a stable
    # descriptor snapshot. The inactive path above intentionally reaches none
    # of these future or executable dependencies.
    prior_active_amendment_3_receipt_snapshot = _snapshot(
        prior_active_amendment_3_receipt_path
    )
    _identity(
        prior_active_amendment_3_receipt_snapshot,
        KNOWN_PRIOR_ACTIVE_AMENDMENT_3_RECEIPT_BINDING,
        "prior active Amendment 3 receipt",
    )
    _validate_prior_active_amendment_3(
        _strict_json(
            prior_active_amendment_3_receipt_snapshot,
            "prior active Amendment 3 receipt",
        )
    )
    if not _typed_equal(
        bindings["prior_active_amendment_3_receipt"],
        _file_binding(
            prior_active_amendment_3_receipt_snapshot,
            AMENDMENT_3_RECEIPT_RELATIVE,
        ),
    ):
        raise ValueError("prior active Amendment 3 receipt binding differs")
    amendment_snapshot = _snapshot(amendment_path)
    amendment_2_snapshot = _snapshot(amendment_2_receipt_path)
    closure_snapshot = _snapshot(failure_closure_path)
    archive_manifest_snapshot = _snapshot(archive_manifest_path)
    external_archive_snapshot = _snapshot(EXTERNAL_ARCHIVE_PATH)
    gate_e_archive_snapshot = _snapshot(GATE_E_ARCHIVE_PATH)
    failure_verifier_v1_snapshot = _snapshot(FAILURE_VERIFIER_V1_PATH)
    failure_verifier_v2_snapshot = _snapshot(run001_failure_verifier_v2_path)
    governance_test_snapshots = [_snapshot(path) for path in GOVERNANCE_TEST_PATHS]
    repaired_pe_snapshot = _snapshot(repaired_pe_path)
    gate_snapshot = _snapshot(GATE_PATH)
    wrapper_snapshot = _snapshot(WRAPPER_PATH)
    container_bind_repair_addendum_snapshot = _snapshot(
        container_bind_repair_addendum_path
    )
    q3_attempt001_failure_closure_snapshot = _snapshot(
        q3_attempt001_failure_closure_path
    )
    q4_attempt002_failure_closure_snapshot = _snapshot(
        q4_attempt002_failure_closure_path
    )
    q4_attempt002_failure_verifier_v1_snapshot = _snapshot(
        q4_attempt002_failure_verifier_v1_path
    )
    q4_attempt002_failure_verifier_v2_snapshot = _snapshot(
        q4_attempt002_failure_verifier_v2_path
    )
    q4_attempt003_failure_closure_snapshot = _snapshot(
        q4_attempt003_failure_closure_path
    )
    q4_attempt003_failure_verifier_snapshot = _snapshot(
        q4_attempt003_failure_verifier_path
    )
    q4_attempt004_failure_closure_snapshot = _snapshot(
        q4_attempt004_failure_closure_path
    )
    q4_attempt004_failure_verifier_snapshot = _snapshot(
        q4_attempt004_failure_verifier_path
    )
    q4_attempt005_failure_closure_snapshot = _snapshot(
        q4_attempt005_failure_closure_path
    )
    q4_attempt005_failure_verifier_snapshot = _snapshot(
        q4_attempt005_failure_verifier_path
    )
    q4_attempt006_failure_closure_snapshot = _snapshot(
        q4_attempt006_failure_closure_path
    )
    q4_attempt006_failure_verifier_snapshot = _snapshot(
        q4_attempt006_failure_verifier_path
    )
    mount_denial_semantics_erratum_snapshot = _snapshot(
        mount_denial_semantics_erratum_path
    )
    python_isolation_semantics_erratum_snapshot = _snapshot(
        python_isolation_semantics_erratum_path
    )
    home_containment_semantics_erratum_snapshot = _snapshot(
        home_containment_semantics_erratum_path
    )
    run001_replay_isolation_semantics_erratum_snapshot = _snapshot(
        run001_replay_isolation_semantics_erratum_path
    )
    container_machine_id_semantics_erratum_snapshot = _snapshot(
        container_machine_id_semantics_erratum_path
    )
    activation_receipt_provenance_erratum_snapshot = _snapshot(
        activation_receipt_provenance_erratum_path
    )
    q7_qualification_namespace_erratum_snapshot = _snapshot(
        q7_qualification_namespace_erratum_path
    )
    endpoint_and_q7_window_erratum_snapshot = _snapshot(
        endpoint_and_q7_window_erratum_path
    )
    post_activation_test_fixture_erratum_snapshot = _snapshot(
        POST_ACTIVATION_TEST_FIXTURE_ERRATUM_PATH
    )
    historical_g13_inactive_repair_fixture_snapshot = _snapshot(
        HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_PATH
    )
    preactivation_snapshot = _snapshot(preactivation_qualification_path)

    _identity(amendment_snapshot, KNOWN_AMENDMENT_3_BINDING, "Amendment 3")
    _identity(
        amendment_2_snapshot,
        KNOWN_AMENDMENT_2_RECEIPT_BINDING,
        "Amendment 2 receipt",
    )
    _identity(closure_snapshot, KNOWN_FAILURE_CLOSURE_BINDING, "run-001 closure")
    _identity(
        archive_manifest_snapshot,
        KNOWN_ARCHIVE_MANIFEST_BINDING,
        "run-001 archive manifest",
    )
    if (
        external_archive_snapshot.size != EXTERNAL_ARCHIVE_BYTES
        or external_archive_snapshot.sha256 != EXTERNAL_ARCHIVE_SHA256
    ):
        raise ValueError("external run-001 archive identity differs")
    if (
        gate_e_archive_snapshot.size != GATE_E_ARCHIVE_BYTES
        or gate_e_archive_snapshot.sha256 != GATE_E_ARCHIVE_SHA256
    ):
        raise ValueError("Gate-E archive identity differs")
    _identity(
        failure_verifier_v1_snapshot,
        KNOWN_FAILURE_VERIFIER_V1_BINDING,
        "run-001 failure verifier v1",
    )
    _identity(
        failure_verifier_v2_snapshot,
        KNOWN_FAILURE_VERIFIER_V2_BINDING,
        "run-001 failure verifier v2",
    )
    try:
        amendment_snapshot.data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("Amendment 3 is not strict UTF-8") from exc
    _validate_repaired_pe(repaired_pe_snapshot)
    _identity(
        container_bind_repair_addendum_snapshot,
        {
            "path": CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE,
            "sha256": CONTAINER_BIND_REPAIR_ADDENDUM_SHA256,
            "bytes": CONTAINER_BIND_REPAIR_ADDENDUM_BYTES,
        },
        "container-bind repair addendum",
    )
    _identity(
        q3_attempt001_failure_closure_snapshot,
        {
            "path": Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE,
            "sha256": Q3_ATTEMPT001_FAILURE_CLOSURE_SHA256,
            "bytes": Q3_ATTEMPT001_FAILURE_CLOSURE_BYTES,
        },
        "Q3 attempt-001 failure closure",
    )
    _identity(
        q4_attempt002_failure_closure_snapshot,
        {
            "path": Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE,
            "sha256": Q4_ATTEMPT002_FAILURE_CLOSURE_SHA256,
            "bytes": Q4_ATTEMPT002_FAILURE_CLOSURE_BYTES,
        },
        "Q4 attempt-002 failure closure",
    )
    _identity(
        q4_attempt002_failure_verifier_v1_snapshot,
        {
            "path": Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE,
            "sha256": Q4_ATTEMPT002_FAILURE_VERIFIER_V1_SHA256,
            "bytes": Q4_ATTEMPT002_FAILURE_VERIFIER_V1_BYTES,
        },
        "Q4 attempt-002 failure verifier v1",
    )
    _identity(
        q4_attempt002_failure_verifier_v2_snapshot,
        {
            "path": Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE,
            "sha256": Q4_ATTEMPT002_FAILURE_VERIFIER_V2_SHA256,
            "bytes": Q4_ATTEMPT002_FAILURE_VERIFIER_V2_BYTES,
        },
        "Q4 attempt-002 failure verifier v2",
    )
    _identity(
        q4_attempt003_failure_closure_snapshot,
        {
            "path": Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE,
            "sha256": Q4_ATTEMPT003_FAILURE_CLOSURE_SHA256,
            "bytes": Q4_ATTEMPT003_FAILURE_CLOSURE_BYTES,
        },
        "Q4 attempt-003 failure closure",
    )
    _identity(
        q4_attempt003_failure_verifier_snapshot,
        {
            "path": Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE,
            "sha256": Q4_ATTEMPT003_FAILURE_VERIFIER_SHA256,
            "bytes": Q4_ATTEMPT003_FAILURE_VERIFIER_BYTES,
        },
        "Q4 attempt-003 failure verifier",
    )
    _identity(
        q4_attempt004_failure_closure_snapshot,
        {
            "path": Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE,
            "sha256": Q4_ATTEMPT004_FAILURE_CLOSURE_SHA256,
            "bytes": Q4_ATTEMPT004_FAILURE_CLOSURE_BYTES,
        },
        "Q4 attempt-004 failure closure",
    )
    _identity(
        q4_attempt004_failure_verifier_snapshot,
        {
            "path": Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE,
            "sha256": Q4_ATTEMPT004_FAILURE_VERIFIER_SHA256,
            "bytes": Q4_ATTEMPT004_FAILURE_VERIFIER_BYTES,
        },
        "Q4 attempt-004 failure verifier",
    )
    _identity(
        q4_attempt005_failure_closure_snapshot,
        {
            "path": Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE,
            "sha256": Q4_ATTEMPT005_FAILURE_CLOSURE_SHA256,
            "bytes": Q4_ATTEMPT005_FAILURE_CLOSURE_BYTES,
        },
        "Q4 attempt-005 failure closure",
    )
    _identity(
        q4_attempt005_failure_verifier_snapshot,
        {
            "path": Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE,
            "sha256": Q4_ATTEMPT005_FAILURE_VERIFIER_SHA256,
            "bytes": Q4_ATTEMPT005_FAILURE_VERIFIER_BYTES,
        },
        "Q4 attempt-005 failure verifier",
    )
    _identity(
        q4_attempt006_failure_closure_snapshot,
        {
            "path": Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE,
            "sha256": Q4_ATTEMPT006_FAILURE_CLOSURE_SHA256,
            "bytes": Q4_ATTEMPT006_FAILURE_CLOSURE_BYTES,
        },
        "Q4 attempt-006 failure closure",
    )
    _identity(
        q4_attempt006_failure_verifier_snapshot,
        {
            "path": Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE,
            "sha256": Q4_ATTEMPT006_FAILURE_VERIFIER_SHA256,
            "bytes": Q4_ATTEMPT006_FAILURE_VERIFIER_BYTES,
        },
        "Q4 attempt-006 failure verifier",
    )
    _identity(
        mount_denial_semantics_erratum_snapshot,
        {
            "path": MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE,
            "sha256": MOUNT_DENIAL_SEMANTICS_ERRATUM_SHA256,
            "bytes": MOUNT_DENIAL_SEMANTICS_ERRATUM_BYTES,
        },
        "mount-denial semantics erratum",
    )
    _identity(
        python_isolation_semantics_erratum_snapshot,
        {
            "path": PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
            "sha256": PYTHON_ISOLATION_SEMANTICS_ERRATUM_SHA256,
            "bytes": PYTHON_ISOLATION_SEMANTICS_ERRATUM_BYTES,
        },
        "Python-isolation semantics erratum",
    )
    _identity(
        home_containment_semantics_erratum_snapshot,
        {
            "path": HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE,
            "sha256": HOME_CONTAINMENT_SEMANTICS_ERRATUM_SHA256,
            "bytes": HOME_CONTAINMENT_SEMANTICS_ERRATUM_BYTES,
        },
        "home-containment semantics erratum",
    )
    _identity(
        run001_replay_isolation_semantics_erratum_snapshot,
        {
            "path": RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
            "sha256": RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_SHA256,
            "bytes": RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_BYTES,
        },
        "run-001 replay isolation semantics erratum",
    )
    _identity(
        container_machine_id_semantics_erratum_snapshot,
        {
            "path": CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE,
            "sha256": CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_SHA256,
            "bytes": CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_BYTES,
        },
        "container machine-ID semantics erratum",
    )
    _identity(
        activation_receipt_provenance_erratum_snapshot,
        KNOWN_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_BINDING,
        "activation-receipt provenance erratum",
    )
    _identity(
        q7_qualification_namespace_erratum_snapshot,
        KNOWN_Q7_QUALIFICATION_NAMESPACE_ERRATUM_BINDING,
        "Q7 qualification-namespace erratum",
    )
    _identity(
        endpoint_and_q7_window_erratum_snapshot,
        KNOWN_ENDPOINT_AND_Q7_WINDOW_ERRATUM_BINDING,
        "endpoint and Q7-window erratum",
    )
    _identity(
        post_activation_test_fixture_erratum_snapshot,
        KNOWN_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BINDING,
        "post-activation test-fixture erratum",
    )
    _identity(
        historical_g13_inactive_repair_fixture_snapshot,
        KNOWN_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BINDING,
        "historical G13 inactive activation-repair fixture",
    )
    if not _typed_equal(
        bindings["activation_receipt_provenance_erratum"],
        _file_binding(
            activation_receipt_provenance_erratum_snapshot,
            ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE,
        ),
    ):
        raise ValueError("activation-receipt provenance erratum binding differs")

    if not _typed_equal(
        bindings["preactivation_qualification"],
        _file_binding(preactivation_snapshot, PREACTIVATION_RELATIVE),
    ):
        raise ValueError("preactivation qualification binding differs")
    _validate_amendment_2_receipt(
        _strict_json(amendment_2_snapshot, "Amendment 2 receipt")
    )
    _validate_failure_closure(_strict_json(closure_snapshot, "run-001 failure closure"))
    _validate_archive_manifest(
        _strict_json(archive_manifest_snapshot, "run-001 archive manifest")
    )
    governance_commit = _validate_preactivation(
        _strict_json(preactivation_snapshot, "preactivation qualification"),
        amendment_snapshot=amendment_snapshot,
        amendment_2_snapshot=amendment_2_snapshot,
        closure_snapshot=closure_snapshot,
        archive_manifest_snapshot=archive_manifest_snapshot,
        external_archive_snapshot=external_archive_snapshot,
        gate_e_archive_snapshot=gate_e_archive_snapshot,
        failure_verifier_v1_snapshot=failure_verifier_v1_snapshot,
        failure_verifier_v2_snapshot=failure_verifier_v2_snapshot,
        governance_test_snapshots=governance_test_snapshots,
        repaired_pe_snapshot=repaired_pe_snapshot,
        gate_snapshot=gate_snapshot,
        wrapper_snapshot=wrapper_snapshot,
        container_bind_repair_addendum_snapshot=(
            container_bind_repair_addendum_snapshot
        ),
        q3_attempt001_failure_closure_snapshot=(q3_attempt001_failure_closure_snapshot),
        q4_attempt002_failure_closure_snapshot=(q4_attempt002_failure_closure_snapshot),
        q4_attempt002_failure_verifier_v1_snapshot=(
            q4_attempt002_failure_verifier_v1_snapshot
        ),
        q4_attempt002_failure_verifier_v2_snapshot=(
            q4_attempt002_failure_verifier_v2_snapshot
        ),
        q4_attempt003_failure_closure_snapshot=(q4_attempt003_failure_closure_snapshot),
        q4_attempt003_failure_verifier_snapshot=(
            q4_attempt003_failure_verifier_snapshot
        ),
        q4_attempt004_failure_closure_snapshot=(q4_attempt004_failure_closure_snapshot),
        q4_attempt004_failure_verifier_snapshot=(
            q4_attempt004_failure_verifier_snapshot
        ),
        q4_attempt005_failure_closure_snapshot=(q4_attempt005_failure_closure_snapshot),
        q4_attempt005_failure_verifier_snapshot=(
            q4_attempt005_failure_verifier_snapshot
        ),
        q4_attempt006_failure_closure_snapshot=(q4_attempt006_failure_closure_snapshot),
        q4_attempt006_failure_verifier_snapshot=(
            q4_attempt006_failure_verifier_snapshot
        ),
        mount_denial_semantics_erratum_snapshot=(
            mount_denial_semantics_erratum_snapshot
        ),
        python_isolation_semantics_erratum_snapshot=(
            python_isolation_semantics_erratum_snapshot
        ),
        home_containment_semantics_erratum_snapshot=(
            home_containment_semantics_erratum_snapshot
        ),
        run001_replay_isolation_semantics_erratum_snapshot=(
            run001_replay_isolation_semantics_erratum_snapshot
        ),
        container_machine_id_semantics_erratum_snapshot=(
            container_machine_id_semantics_erratum_snapshot
        ),
        prior_active_amendment_3_receipt_snapshot=(
            prior_active_amendment_3_receipt_snapshot
        ),
        activation_receipt_provenance_erratum_snapshot=(
            activation_receipt_provenance_erratum_snapshot
        ),
        q7_qualification_namespace_erratum_snapshot=(
            q7_qualification_namespace_erratum_snapshot
        ),
        endpoint_and_q7_window_erratum_snapshot=(
            endpoint_and_q7_window_erratum_snapshot
        ),
        post_activation_test_fixture_erratum_snapshot=(
            post_activation_test_fixture_erratum_snapshot
        ),
        historical_g13_inactive_repair_fixture_snapshot=(
            historical_g13_inactive_repair_fixture_snapshot
        ),
    )
    if bindings["governance_commit"] != governance_commit:
        raise ValueError("governance commit binding differs")

    return {
        "schema": "waferqeq.m4-sparse-multicast-run002-activation-gate-result",
        "version": 1,
        "status": "activation-gate-passed",
        "campaign_id": "m4-v2-run-002",
        "receipt_sha256": receipt_snapshot.sha256,
        "current_active_activation_receipt_sha256": receipt_snapshot.sha256,
        "prior_active_amendment_3_receipt_sha256": (
            prior_active_amendment_3_receipt_snapshot.sha256
        ),
        "activation_receipt_provenance_erratum_sha256": (
            activation_receipt_provenance_erratum_snapshot.sha256
        ),
        "q7_qualification_namespace_erratum_sha256": (
            q7_qualification_namespace_erratum_snapshot.sha256
        ),
        "endpoint_and_q7_window_erratum_sha256": (
            endpoint_and_q7_window_erratum_snapshot.sha256
        ),
        "post_activation_test_fixture_erratum_sha256": (
            post_activation_test_fixture_erratum_snapshot.sha256
        ),
        "historical_g13_inactive_activation_repair_fixture_sha256": (
            historical_g13_inactive_repair_fixture_snapshot.sha256
        ),
        "preactivation_qualification_sha256": preactivation_snapshot.sha256,
        "run001_failure_closure_sha256": closure_snapshot.sha256,
        "run001_external_archive_sha256": external_archive_snapshot.sha256,
        "repaired_pe_sha256": repaired_pe_snapshot.sha256,
        "authority": receipt["authority"],
        "execution_scope": receipt["execution_scope"],
        "custody": {
            "failure_closure_commit": FAILURE_CLOSURE_COMMIT,
            "source_repair_commit": SOURCE_REPAIR_COMMIT,
            "governance_commit": governance_commit,
            "qualification_custody_commit": bindings["qualification_custody_commit"],
            "activation_parent_commit": bindings["activation_parent_commit"],
        },
        "claim_boundary": (
            "Governance activation snapshot only; no compiler, simulator, "
            "runtime, timing, chemistry, performance, or physical-WSE observation."
        ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--prior-active-amendment-3-receipt", type=Path, required=True)
    parser.add_argument("--amendment", type=Path, required=True)
    parser.add_argument("--amendment-2-receipt", type=Path, required=True)
    parser.add_argument("--failure-closure", type=Path, required=True)
    parser.add_argument("--archive-manifest", type=Path, required=True)
    parser.add_argument("--run001-failure-verifier-v2", type=Path, required=True)
    parser.add_argument("--preactivation-qualification", type=Path, required=True)
    parser.add_argument("--repaired-pe", type=Path, required=True)
    parser.add_argument("--container-bind-repair-addendum", type=Path, required=True)
    parser.add_argument("--q3-attempt001-failure-closure", type=Path, required=True)
    parser.add_argument("--q4-attempt002-failure-closure", type=Path, required=True)
    parser.add_argument("--q4-attempt002-failure-verifier-v1", type=Path, required=True)
    parser.add_argument("--q4-attempt002-failure-verifier-v2", type=Path, required=True)
    parser.add_argument("--q4-attempt003-failure-closure", type=Path, required=True)
    parser.add_argument("--q4-attempt003-failure-verifier", type=Path, required=True)
    parser.add_argument("--q4-attempt004-failure-closure", type=Path, required=True)
    parser.add_argument("--q4-attempt004-failure-verifier", type=Path, required=True)
    parser.add_argument("--q4-attempt005-failure-closure", type=Path, required=True)
    parser.add_argument("--q4-attempt005-failure-verifier", type=Path, required=True)
    parser.add_argument("--q4-attempt006-failure-closure", type=Path, required=True)
    parser.add_argument("--q4-attempt006-failure-verifier", type=Path, required=True)
    parser.add_argument("--mount-denial-semantics-erratum", type=Path, required=True)
    parser.add_argument(
        "--python-isolation-semantics-erratum", type=Path, required=True
    )
    parser.add_argument(
        "--home-containment-semantics-erratum", type=Path, required=True
    )
    parser.add_argument(
        "--run001-replay-isolation-semantics-erratum", type=Path, required=True
    )
    parser.add_argument(
        "--container-machine-id-semantics-erratum", type=Path, required=True
    )
    parser.add_argument(
        "--activation-receipt-provenance-erratum", type=Path, required=True
    )
    parser.add_argument(
        "--q7-qualification-namespace-erratum", type=Path, required=True
    )
    parser.add_argument(
        "--endpoint-and-q7-window-erratum", type=Path, required=True
    )
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def _write_new(path: Path, payload: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o600)
    try:
        written = 0
        while written < len(payload):
            count = os.write(descriptor, payload[written:])
            if count <= 0:
                raise OSError("short write")
            written += count
    finally:
        os.close(descriptor)


def main() -> None:
    args = parse_args()
    result = validate_activation(
        args.receipt,
        args.amendment,
        args.amendment_2_receipt,
        args.failure_closure,
        args.archive_manifest,
        args.run001_failure_verifier_v2,
        args.preactivation_qualification,
        args.repaired_pe,
        args.container_bind_repair_addendum,
        args.q3_attempt001_failure_closure,
        args.q4_attempt002_failure_closure,
        args.q4_attempt002_failure_verifier_v1,
        args.q4_attempt002_failure_verifier_v2,
        args.q4_attempt003_failure_closure,
        args.q4_attempt003_failure_verifier,
        args.q4_attempt004_failure_closure,
        args.q4_attempt004_failure_verifier,
        args.q4_attempt005_failure_closure,
        args.q4_attempt005_failure_verifier,
        args.q4_attempt006_failure_closure,
        args.q4_attempt006_failure_verifier,
        args.mount_denial_semantics_erratum,
        args.python_isolation_semantics_erratum,
        args.home_containment_semantics_erratum,
        args.run001_replay_isolation_semantics_erratum,
        args.container_machine_id_semantics_erratum,
        args.prior_active_amendment_3_receipt,
        args.activation_receipt_provenance_erratum,
        args.q7_qualification_namespace_erratum,
        args.endpoint_and_q7_window_erratum,
    )
    rendered = json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n"
    if args.output is not None:
        _write_new(args.output, rendered.encode("utf-8"))
    print(f"RESULT_JSON={rendered}", end="")


if __name__ == "__main__":
    main()
