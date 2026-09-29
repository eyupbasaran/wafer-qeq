from __future__ import annotations

import hashlib
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
WRAPPER = EXPERIMENT / "commands_m4_sparse_multicast_run002.sh"
HISTORICAL_WRAPPER = EXPERIMENT / "commands_m4_sparse_multicast.sh"
SOURCE = WRAPPER.read_text(encoding="utf-8")
GATE_SOURCE = (EXPERIMENT / "m4_run002_activation_gate.py").read_text(encoding="utf-8")


def _section(start: str, end: str) -> str:
    begin = SOURCE.index(start)
    return SOURCE[begin : SOURCE.index(end, begin)]


def test_historical_run001_wrapper_is_byte_immutable() -> None:
    assert hashlib.sha256(HISTORICAL_WRAPPER.read_bytes()).hexdigest() == (
        "cbb4ea1ff148faa4c6733253137fb3655d89db325b0ecfb8e81a8dccaa4f15e5"
    )
    assert WRAPPER != HISTORICAL_WRAPPER


def test_run002_identity_paths_and_override_boundaries_are_fixed() -> None:
    assert 'ONE_SHOT_CLAIM_PATH="/home/ubuntu/.waferqeq-m4-v2-run-002.claim"' in SOURCE
    assert 'campaign_request="results/m4-v2-run-002"' in SOURCE
    assert SOURCE.count("campaign_id=m4-v2-run-002") == 2
    assert '[[ -z "${RESULTS_DIR+x}" ]]' in SOURCE
    assert "RESULTS_DIR overrides are forbidden" in SOURCE
    assert "RESULTS_DIR=" not in SOURCE
    assert '[[ -z "${WAFERQEQ_SIMULATOR_LOCK+x}" ]]' in SOURCE
    assert "WAFERQEQ_SIMULATOR_LOCK overrides are forbidden" in SOURCE
    assert "WAFERQEQ_SIMULATOR_LOCK=" not in SOURCE
    assert 'SIMULATOR_LOCK_PATH="/tmp/waferqeq-wse3-fabric-simulator.lock"' in SOURCE
    assert 'exec 9>>"${SIMULATOR_LOCK_PATH}"' in SOURCE
    assert 'exec 9>"${SIMULATOR_LOCK_PATH}"' not in SOURCE
    for injection in (
        "APPTAINER*",
        "SINGULARITY*",
        "LD_*",
        "GIT_*",
        "PYTHON*",
        "PYTEST*",
        "BASH_ENV",
        "BASHOPTS",
        "SHELLOPTS",
    ):
        assert injection in SOURCE
    assert "export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1" in SOURCE


def test_gate_is_identical_at_initial_and_precompile_boundaries() -> None:
    gate_argv = _section(
        "activation_gate_argv=(", ")\nreadonly -a activation_gate_argv"
    )
    expected_flags = (
        "--receipt",
        "--prior-active-amendment-3-receipt",
        "--amendment",
        "--amendment-2-receipt",
        "--failure-closure",
        "--archive-manifest",
        "--run001-failure-verifier-v2",
        "--container-bind-repair-addendum",
        "--q3-attempt001-failure-closure",
        "--q4-attempt002-failure-closure",
        "--q4-attempt002-failure-verifier-v1",
        "--q4-attempt002-failure-verifier-v2",
        "--q4-attempt003-failure-closure",
        "--q4-attempt003-failure-verifier",
        "--q4-attempt004-failure-closure",
        "--q4-attempt004-failure-verifier",
        "--q4-attempt005-failure-closure",
        "--q4-attempt005-failure-verifier",
        "--q4-attempt006-failure-closure",
        "--q4-attempt006-failure-verifier",
        "--mount-denial-semantics-erratum",
        "--python-isolation-semantics-erratum",
        "--home-containment-semantics-erratum",
        "--run001-replay-isolation-semantics-erratum",
        "--container-machine-id-semantics-erratum",
        "--activation-receipt-provenance-erratum",
        "--q7-qualification-namespace-erratum",
        "--endpoint-and-q7-window-erratum",
        "--preactivation-qualification",
        "--repaired-pe",
    )
    observed_flags = tuple(
        re.findall(r"^\s+(--[a-z0-9-]+)\s", gate_argv, flags=re.MULTILINE)
    )
    assert observed_flags == expected_flags
    assert "run_cs_python -I -B" in gate_argv
    assert '"${repo_root}/${M4_RUN002_GATE_RELATIVE}"' in gate_argv
    assert SOURCE.count('"${activation_gate_argv[@]}"') == 3
    for exact in (
        (
            'M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE="provenance/m4/'
            'm4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"'
        ),
        (
            'M4_RUN002_Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE="tools/'
            'verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py"'
        ),
        (
            "M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE="
            '"experiments/006_cho105_sparse_wse/'
            'M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_2026-08-18.md"'
        ),
        (
            "M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_TEST_RELATIVE="
            '"tests/test_experiment006_m4_run002_'
            'container_machine_id_semantics_erratum.py"'
        ),
        (
            "M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE="
            '"experiments/006_cho105_sparse_wse/'
            'M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_2026-08-19.md"'
        ),
        (
            "M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE="
            '"experiments/006_cho105_sparse_wse/'
            'M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md"'
        ),
    ):
        assert exact in SOURCE
    assert "contained_machine_id" not in SOURCE

    initial_gate = SOURCE.index("INITIAL_ACTIVATION_GATE_RESULT=")
    initial_custody = SOURCE.index(
        'verify_git_custody || die "M4 Git custody chain is invalid."', initial_gate
    )
    preclaim_suite = SOURCE.index("run_preclaim_focused_suite", initial_custody)
    preclaim_recheck = SOURCE.index(
        'PRECLAIM_ACTIVATION_GATE_RESULT="$("${activation_gate_argv[@]}")"',
        preclaim_suite,
    )
    claim = SOURCE.index('mkdir -- "${ONE_SHOT_CLAIM_PATH}"', preclaim_recheck)
    second_gate = SOURCE.index('  "activation-gate-before-compile" \\', claim)
    byte_bridge = SOURCE.index(
        '|| die "Activation-gate inputs changed before compilation."', second_gate
    )
    second_custody = SOURCE.index(
        'verify_git_custody || die "M4 Git custody changed before compilation."',
        byte_bridge,
    )
    compile_step = SOURCE.index('  "compile" \\', second_custody)
    assert [
        initial_gate,
        initial_custody,
        preclaim_suite,
        preclaim_recheck,
        claim,
        second_gate,
        byte_bridge,
        second_custody,
        compile_step,
    ] == sorted(
        [
            initial_gate,
            initial_custody,
            preclaim_suite,
            preclaim_recheck,
            claim,
            second_gate,
            byte_bridge,
            second_custody,
            compile_step,
        ]
    )


def test_consumed_run001_claim_failure_closure_and_archive_are_read_only_gates() -> (
    None
):
    for value in (
        "c24ec9955f330a81c912a9005d00d938fe83898a",
        "aac03152703fc91c3d9af7e5cb2ff291289f10a6",
        "478a8079a58af174afd9df70656c5badb7a4f3de",
        "6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346",
        "3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992",
        "974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2",
        "b2d675544294a602ebe46ceb8d9bdd54400b6ac7a0691945623be358da4a83e8",
        "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3",
    ):
        assert value in SOURCE
    assert "RUN001_FAILURE_ARCHIVE_BYTES=133120" in SOURCE
    assert (
        'run001_archive_candidate="$(dirname -- "${repo_root}")/'
        '${RUN001_FAILURE_ARCHIVE_NAME}"'
    ) in SOURCE
    assert "regular non-symlink sibling file" in SOURCE
    assert '[[ "${mode}" == "500" ]]' in SOURCE
    assert '[[ "${mode}" == "400" ]]' in SOURCE
    verifier = _section("verify_prior_run001_failure() {", "\n}\n\nverify_sdk_identity")
    assert "run_cs_python -I -B" in verifier
    assert (
        '"${M4_RUN001_FAILURE_VERIFIER_V1_RELATIVE}:'
        '${RUN001_FAILURE_VERIFIER_V1_SHA256}"'
    ) in verifier
    assert (
        '"${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}:'
        '${RUN001_FAILURE_VERIFIER_V2_SHA256}"'
    ) in verifier
    assert '"${repo_root}/${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}"' in verifier
    assert (
        '"${repo_root}/${M4_RUN001_FAILURE_VERIFIER_V1_RELATIVE}"'
        not in verifier[verifier.index('result="$(') :]
    )
    assert '--closure "${repo_root}/${M4_RUN001_FAILURE_CLOSURE_RELATIVE}"' in verifier
    assert (
        '--manifest "${repo_root}/${M4_RUN001_ARCHIVE_MANIFEST_RELATIVE}"' in verifier
    )
    assert '--archive "${RUN001_FAILURE_ARCHIVE_PATH}"' in verifier
    assert re.findall(r"^verify_prior_run001_failure$", SOURCE, flags=re.MULTILINE) == [
        "verify_prior_run001_failure",
        "verify_prior_run001_failure",
    ]
    first_check = SOURCE.index("\nverify_prior_run001_failure\n")
    initial_gate = SOURCE.index("INITIAL_ACTIVATION_GATE_RESULT=", first_check)
    second_gate = SOURCE.index('  "activation-gate-before-compile" \\', initial_gate)
    second_check = SOURCE.index("\nverify_prior_run001_failure\n", second_gate)
    compile_step = SOURCE.index('  "compile" \\', second_check)
    assert first_check < initial_gate < second_gate < second_check < compile_step

    # Amendment 3 forbids copying the historical claim into the later campaign.
    assert 'cp -- "${RUN001_CLAIM_PATH}' not in SOURCE
    # The sealed archive is only read or copied into invocation custody.
    assert SOURCE.count('cp -- "${RUN001_FAILURE_ARCHIVE_PATH}"') == 1
    assert not re.search(r"(?:chmod|rm|mv).*RUN001_FAILURE_ARCHIVE_PATH", SOURCE)


def test_live_process_guard_is_fail_closed_and_immediately_preclaim() -> None:
    guard = _section(
        "verify_no_relevant_live_processes() {", "\n}\n\nverify_run002_claim() {"
    )
    assert "ps -ww -eo pid=,ppid=,args=" in guard
    assert '[[ "${pid}" == "$$" || "${pid}" == "${PPID}" ]]' in guard
    for process_pattern in (
        "commands_m4_sparse_multicast_run002.sh",
        "commands_m4_sparse_multicast.sh",
        "m4_run002_activation_gate.py",
        "run_m4_sparse_multicast.py",
        "cslc",
        "cs_python",
        "sdk_debug_shell",
        "sdk-cbcore-",
        "apptainer",
        "cs_sim|simfab|fabric_simulator",
    ):
        assert process_pattern in guard
    assert "matched_processes=0" in guard
    assert "future_or_global_nonexecution_claim=false" in guard
    assert (
        "rejected_process_classes=run002-wrapper;legacy-m4-wrapper;"
        "run002-activation-gate;m4-runner;cslc;cs-python;sdk-debug-shell;"
        "cerebras-sdk-sif;cerebras-simulator;apptainer"
    ) in guard
    gate_process_block = GATE_SOURCE[
        GATE_SOURCE.index("EXPECTED_PROCESS_PATTERN_CLASSES = [") : GATE_SOURCE.index(
            "POINT_IN_TIME_FILESYSTEM_SCOPE"
        )
    ]
    assert tuple(re.findall(r'"class": "([^"]+)"', gate_process_block)) == (
        "run002-wrapper",
        "legacy-m4-wrapper",
        "run002-activation-gate",
        "m4-runner",
        "cslc",
        "cs-python",
        "sdk-debug-shell",
        "cerebras-sdk-sif",
        "cerebras-simulator",
        "apptainer",
    )
    assert "${census}" not in guard[guard.index("LIVE_PROCESS_CENSUS_RECORD=") :]

    active_custody = SOURCE.index(
        'verify_git_custody || die "M4 Git custody chain is invalid."'
    )
    metadata = SOURCE.index('RUN002_REPOSITORY_HEAD="$(git -C', active_custody)
    recheck = SOURCE.index("\nverify_no_relevant_live_processes\n", metadata)
    fresh_check = SOURCE.index("\nverify_fresh_run002_namespaces\n", recheck)
    claim = SOURCE.index('mkdir -- "${ONE_SHOT_CLAIM_PATH}"', fresh_check)
    assert active_custody < metadata < recheck < fresh_check < claim
    final_tail = SOURCE[recheck:claim]
    assert "run_cs_python" not in final_tail
    assert "git " not in final_tail
    assert "sha256sum" not in final_tail
    assert "$(" not in final_tail
    fresh_guard = _section(
        "verify_fresh_run002_namespaces() {",
        "\n}\n\nverify_preclaim_static_inputs",
    )
    assert fresh_guard.count("[[") == 2
    assert not re.search(
        r"\b(?:git|sha256sum|find|stat|ps|python|mkdir|cp|mv|rm)\b",
        fresh_guard,
    )


def test_run002_claim_has_exactly_three_mode_0400_members_and_is_bound() -> None:
    claim_verifier = _section("verify_run002_claim() {", "\n}\n\npre_run_sources=(")
    assert '[[ "${#members[@]}" -eq 3 ]]' in claim_verifier
    for member in (
        "activation-gate-initial.json",
        "claim.txt",
        "live-process-census.txt",
    ):
        assert member in claim_verifier
        assert f'"${{ONE_SHOT_CLAIM_PATH}}/{member}"' in SOURCE
    assert "chmod 0400 -- \\" in SOURCE
    assert 'chmod 0500 -- "${ONE_SHOT_CLAIM_PATH}"' in SOURCE
    assert SOURCE.count("verify_run002_claim\n") >= 2
    assert '"${campaign_root}/records/live-process-census.txt"' in SOURCE
    assert "point-in-time-immediately-before-atomic-run002-claim" in SOURCE
    claim = SOURCE.index('mkdir -- "${ONE_SHOT_CLAIM_PATH}"')
    assert (
        'sha256sum -- \\\n    "${repo_root}/'
        '${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}"'
    ) in SOURCE[:claim]
    assert "GATE_RECEIPT_SHA256=" in SOURCE[:claim]


def test_source_and_pre_run_manifests_bind_all_new_custody_inputs() -> None:
    source_manifest = _section(
        "emit_pre_compile_source_manifest() {",
        "\n}\n\nverify_pre_compile_source_manifest() {",
    )
    for item in (
        '"${RUN001_CLAIM_PATH}/activation-gate-initial.json"',
        '"${RUN001_CLAIM_PATH}/claim.txt"',
        '"${RUN001_FAILURE_ARCHIVE_PATH}"',
        '"${ONE_SHOT_CLAIM_PATH}/activation-gate-initial.json"',
        '"${ONE_SHOT_CLAIM_PATH}/claim.txt"',
        '"${ONE_SHOT_CLAIM_PATH}/live-process-census.txt"',
        '"${campaign_root}/records/live-process-census.txt"',
    ):
        assert item in source_manifest
    for relative in (
        "M4_AMENDMENT_3_RELATIVE",
        "M4_AMENDMENT_3_FREEZE_RELATIVE",
        "M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE",
        "M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION_RELATIVE",
        "M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE",
        "M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE",
        "M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE",
        "M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE",
        "M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE",
        "M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE",
        "M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE",
        "M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE",
        "M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE",
        "M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE",
        "M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE",
        "M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE",
        "M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_TEST_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_TEST_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_TEST_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_TEST_RELATIVE",
        "M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_TEST_RELATIVE",
        "M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_TEST_RELATIVE",
        "M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE",
        "M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_TEST_RELATIVE",
        "M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE",
        "M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_TEST_RELATIVE",
        "M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE",
        "M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE",
        "M4_RUN001_FAILURE_CLOSURE_RELATIVE",
        "M4_RUN001_ARCHIVE_MANIFEST_RELATIVE",
        "M4_RUN001_FAILURE_VERIFIER_V1_RELATIVE",
        "M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE",
        "M4_RUN002_GATE_RELATIVE",
        "M4_RUN002_WRAPPER_RELATIVE",
    ):
        assert f'"${{{relative}}}"' in SOURCE
    frozen_inventory = _section(
        "emit_frozen_namespace_inventory() {",
        '\n}\n\nverify_pre_compile_source_manifest "before-pre-run-freeze"',
    )
    for path in (
        '"${RUN001_CLAIM_PATH}"',
        '"${RUN001_FAILURE_ARCHIVE_PATH}"',
        '"${ONE_SHOT_CLAIM_PATH}"',
    ):
        assert path in frozen_inventory
    pre_run = _section(
        'PRE_RUN_MANIFEST_PATH="${campaign_root}/logs/PRE_RUN_ARTIFACTS.sha256"',
        "\nverify_pre_run() {",
    )
    assert '"${RUN001_FAILURE_ARCHIVE_PATH}"' in pre_run
    assert '"${ONE_SHOT_CLAIM_PATH}/live-process-census.txt"' in pre_run


def test_each_retained_invocation_carries_new_governance_and_failure_custody() -> None:
    references = _section(
        "verify_invocation_references() {", "\n}\n\nprepare_invocation() {"
    )
    preparation = _section(
        "prepare_invocation() {", '\n}\n\nmkdir -- "${campaign_root}/retained"'
    )
    expected_copies = (
        "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md",
        "m4_sparse_multicast_amendment_3_freeze_v1.json",
        "M4_RUN002_ACTIVATION_REPAIR_RECEIPT.json",
        "M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM.md",
        "M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM.md",
        "M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM.md",
        "M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM.md",
        "M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE.json",
        "M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION.json",
        "M4_RUN002_PREACTIVATION_QUALIFICATION.json",
        "M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM.md",
        "M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE.json",
        "M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_CLOSURE.json",
        "M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_VERIFIER_V1.py",
        "M4_RUN002_Q4_ATTEMPT002_MOUNT_PROBE_FAILURE_VERIFIER_V2.py",
        "M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE.json",
        "M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_VERIFIER.py",
        "M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE.json",
        "M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_VERIFIER.py",
        "M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE.json",
        "M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_VERIFIER.py",
        "M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE.json",
        "M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_VERIFIER.py",
        "M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM.md",
        "M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM.md",
        "M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM.md",
        "M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM.md",
        "M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM.md",
        "TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE.py",
        "TEST_EXPERIMENT006_M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM.py",
        "TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE.py",
        "TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE.py",
        "TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE.py",
        "TEST_EXPERIMENT006_M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE.py",
        "TEST_EXPERIMENT006_M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM.py",
        "TEST_EXPERIMENT006_M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM.py",
        "TEST_EXPERIMENT006_M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM.py",
        "TEST_EXPERIMENT006_M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM.py",
        "TEST_EXPERIMENT006_M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM.py",
        "TEST_EXPERIMENT006_M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE.py",
        "M4_RUN001_FAILURE_CLOSURE.json",
        "M4_RUN001_FAILURE_ARCHIVE_MANIFEST.json",
        "M4_RUN001_FAILURE_VERIFIER_V1.py",
        "M4_RUN001_FAILURE_VERIFIER_V2.py",
        "RUN001_FAILURE_ARCHIVE.tar",
        "PE_M4_SPARSE_MULTICAST_V2.csl",
        "M4_RUN002_ACTIVATION_GATE.py",
        "COMMANDS_M4_SPARSE_MULTICAST_RUN002.sh",
    )
    for name in expected_copies:
        assert name in references
        assert name in preparation
    assert 'cp -- "${RUN001_CLAIM_PATH}' not in preparation
    assert 'cmp -s -- "${RUN001_CLAIM_PATH}' not in references


def test_exactly_one_compile_and_one_independent_compiled_tree_audit() -> None:
    assert SOURCE.count("compile_argv=(") == 1
    compile_sources = re.findall(
        r"^\s+\./experiments/006_cho105_sparse_wse/(layout_[^\s]+\.csl)$",
        SOURCE,
        flags=re.MULTILINE,
    )
    assert compile_sources == ["layout_m4_sparse_multicast_v2.csl"]
    assert SOURCE.count('\n  "${compile_argv[@]}"\n') == 1
    assert SOURCE.count('  "compile" \\\n') == 1
    assert SOURCE.count('  "compile-audit" \\\n') == 1
    compile_step = SOURCE.index('  "compile" \\')
    audit = SOURCE.index('  "compile-audit" \\', compile_step)
    materialize = SOURCE.index('  "materialize-initial" \\', audit)
    assert compile_step < audit < materialize
    assert '--compiled-tree "${out_path}"' in SOURCE
    assert '--compiler "${CSLC}"' in SOURCE
    assert '--source-manifest "${SOURCE_MANIFEST_PATH}"' in SOURCE


def test_timer_free_qualification_precedes_conditional_pssp_retained_sequence() -> None:
    qualification_function = _section(
        "run_qualification_arm() {",
        '\n}\n\nverify_pre_compile_source_manifest "before-qualification"',
    )
    assert "--qualification-arm" in qualification_function
    for forbidden in ("--arm ", "--collect-timing", "--timer"):
        assert forbidden not in qualification_function
    assert re.findall(r"^run_qualification_arm (\S+)$", SOURCE, flags=re.MULTILINE) == [
        "packed_exact",
        "packed_sparse",
    ]
    retained = re.findall(
        r"^run_retained_arm (\S+) (\S+) ([1-4])$",
        SOURCE,
        flags=re.MULTILINE,
    )
    assert retained == [
        ("pair-a-packed-exact", "packed_exact", "1"),
        ("pair-a-packed-sparse", "packed_sparse", "2"),
        ("pair-b-packed-sparse", "packed_sparse", "3"),
        ("pair-b-packed-exact", "packed_exact", "4"),
    ]
    verify_qualification = SOURCE.index('  "verify-qualification" \\')
    retained_start = SOURCE.index("# Frozen four-process order: P, S, S, P.")
    aggregate = SOURCE.index('  "aggregate-retained" \\', retained_start)
    verification = SOURCE.index('  "verify-retained" \\', aggregate)
    assert verify_qualification < retained_start < aggregate < verification


def test_focused_suite_is_the_exact_twenty_six_module_preclaim_contract() -> None:
    focused = _section("focused_test_paths=(", ")\nreadonly -a focused_test_paths")
    modules = re.findall(r'"\$\{repo_root\}/(tests/[^"]+\.py)"', focused)
    assert (
        '"${repo_root}/'
        '${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}"'
    ) in focused
    modules.insert(
        -1,
        "tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py",
    )
    assert modules == [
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
    gate_focused = GATE_SOURCE[
        GATE_SOURCE.index("EXPECTED_FOCUSED_MODULES = [") : GATE_SOURCE.index(
            "EXPECTED_FOCUSED_TEST_COUNT = "
        )
    ]
    assert re.findall(r'"(tests/[^"]+\.py)"', gate_focused) == modules
    assert 'readonly EXPECTED_FOCUSED_TEST_COUNT="583"' in SOURCE
    assert '[[ "${#focused_test_paths[@]}" -eq 26 ]]' in SOURCE
    assert "-q -p no:cacheprovider" in SOURCE
    assert "Preclaim focused suite did not report the exact all-pass count." in SOURCE
    claim = SOURCE.index('mkdir -- "${ONE_SHOT_CLAIM_PATH}"')
    assert SOURCE.index("run_preclaim_focused_suite") < claim
    assert "pytest" not in SOURCE[claim:]
    assert "--junitxml" not in SOURCE
    assert (
        'M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE="provenance/'
        'qualifications/m4_sparse_multicast_run002_preactivation_v7.json"'
    ) in SOURCE
    assert 'or record["version"] != 7' in GATE_SOURCE
    assert 'Q7_QUALIFICATION_NAMESPACE_SERIES = "q7"' in GATE_SOURCE
    assert "Q7_QUALIFICATION_ATTEMPT_MINIMUM = 8" in GATE_SOURCE
    assert "Q7_QUALIFICATION_ATTEMPT_MAXIMUM = 999" in GATE_SOURCE
    assert "QUALIFICATION_GOVERNANCE_PREFIX_LENGTH = 12" in GATE_SOURCE
    assert 'set(value) != {"series", "attempt"}' in GATE_SOURCE
    assert "type(attempt) is not int" in GATE_SOURCE
    assert '"qualification_namespace",' in GATE_SOURCE
    assert 'qualification.get("qualification_namespace")' in GATE_SOURCE
    assert "results/m4-run002-q7-preactivation-" in GATE_SOURCE
    assert "/home/ubuntu/waferqeq-q7-unbound-control-" in GATE_SOURCE
    assert "waferqeq-q7-unbound-control-" in GATE_SOURCE
    assert "attempt-007" not in GATE_SOURCE
    assert "Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE" in GATE_SOURCE
    assert "KNOWN_Q7_QUALIFICATION_NAMESPACE_ERRATUM_BINDING" in GATE_SOURCE
    assert "ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE" in GATE_SOURCE
    assert "KNOWN_ENDPOINT_AND_Q7_WINDOW_ERRATUM_BINDING" in GATE_SOURCE
    assert "POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE" in GATE_SOURCE
    assert "KNOWN_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BINDING" in GATE_SOURCE
    assert "HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE" in GATE_SOURCE
    assert "KNOWN_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BINDING" in GATE_SOURCE
    assert '"current_active_activation_receipt_sha256"' in GATE_SOURCE
    assert (
        '"historical_g13_inactive_activation_repair_fixture_sha256"'
        in GATE_SOURCE
    )
    assert '"host": "ubuntu@13.60.31.131"' in GATE_SOURCE
    assert '"ssh_target": "ubuntu@16.171.34.189"' in GATE_SOURCE
    assert '"ssh_target": "ubuntu@13.60.31.131"' in GATE_SOURCE


def test_git_custody_separates_inactive_qualification_from_active_receipt() -> None:
    receipt_parser = _section(
        "readonly ACTIVE_RECEIPT_CUSTODY_CODE='",
        "'\n\nverify_git_custody() {",
    )
    custody = _section(
        "verify_git_custody() {", "\n}\n\nverify_no_relevant_live_processes() {"
    )
    for control in (
        "object_pairs_hook=reject_duplicates",
        'if hasattr(os, "O_NOFOLLOW"):',
        "flags |= os.O_NOFOLLOW",
        '"prior_governance_commit": sys.argv[3]',
        '"prior_qualification_custody_commit": sys.argv[4]',
        '"prior_activation_commit": sys.argv[5]',
        '"governance_commit": sys.argv[6]',
        '"qualification_custody_commit": sys.argv[7]',
        '"activation_parent_commit": sys.argv[7]',
        "historical_record = strict_json(historical_raw)",
        'typed_equal(historical.get("record"), historical_record)',
        'print("status=active-repair-receipt-custody-verified")',
    ):
        assert control in receipt_parser
    assert 'run_cs_python -I -B -c "${ACTIVE_RECEIPT_CUSTODY_CODE}"' in custody
    for revision, binding in (
        ("HEAD^^^^^^^^^^^^^^^^^", "REPAIRED_SCIENTIFIC_SOURCE_COMMIT"),
        ("HEAD^^^^^^^^^^^^^^^^", "RUN002_G3_COMMIT"),
        ("HEAD^^^^^^^^^^^^^^^", "RUN002_G4_COMMIT"),
        ("HEAD^^^^^^^^^^^^^^", "RUN002_G4R_COMMIT"),
        ("HEAD^^^^^^^^^^^^^", "RUN002_G5_COMMIT"),
        ("HEAD^^^^^^^^^^^^", "RUN002_G6_COMMIT"),
        ("HEAD^^^^^^^^^^^", "RUN002_G7_COMMIT"),
        ("HEAD^^^^^^^^^^", "RUN002_G8_COMMIT"),
        ("HEAD^^^^^^^^^", "RUN002_G9_COMMIT"),
        ("HEAD^^^^^^^^", "RUN002_G10_COMMIT"),
        ("HEAD^^^^^^^", "PRIOR_RUN002_QUALIFICATION_COMMIT"),
        ("HEAD^^^^^^", "PRIOR_RUN002_ACTIVATION_COMMIT"),
        ("HEAD^^^^^", "RUN002_G11_COMMIT"),
        ("HEAD^^^^", "RUN002_G12_COMMIT"),
        ("HEAD^^^", "RUN002_G13_COMMIT"),
    ):
        assert f"rev-parse '{revision}'" in custody
        assert f'"${{{binding}}}"' in custody
    assert 'governance_commit="$(git -C' in custody
    assert "rev-parse 'HEAD^^'" in custody
    assert 'qualification_commit="$(git -C' in custody
    assert "rev-parse 'HEAD^'" in custody
    assert (
        '"${RUN002_G10_COMMIT}" "${PRIOR_RUN002_QUALIFICATION_COMMIT}"; do'
    ) in custody
    assert 'cat-file -s "${blob}"' in custody
    assert 'cat-file blob "${blob}" | sha256sum' in custody
    assert "INACTIVE_AMENDMENT_3_RECEIPT_GIT_BLOB" in custody
    assert "INACTIVE_AMENDMENT_3_RECEIPT_BYTES" in custody
    assert ('"${PRIOR_RUN002_ACTIVATION_COMMIT}" "${RUN002_G11_COMMIT}"') in custody
    assert '"${RUN002_G12_COMMIT}" "${RUN002_G13_COMMIT}" \\' in custody
    assert (
        '"${RUN002_G11_COMMIT}" "${RUN002_G12_COMMIT}" '
        '"${RUN002_G13_COMMIT}" \\'
    ) in custody
    assert '"${qualification_commit}" HEAD; do' in custody
    assert '"${governance_commit}" "${qualification_commit}"; do' in custody
    assert '"${qualification_commit}"; do' in custody
    assert "ACTIVE_AMENDMENT_3_RECEIPT_BYTES" in custody
    assert "ACTIVE_AMENDMENT_3_RECEIPT_SHA256" in custody
    assert "HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_GIT_BLOB" in custody
    assert "HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BYTES" in custody
    assert "HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_SHA256" in custody
    assert "POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BYTES" in custody
    assert "POST_ACTIVATION_TEST_FIXTURE_ERRATUM_SHA256" in custody
    assert "e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08" in SOURCE
    assert "${revision}:${M4_AMENDMENT_3_FREEZE_RELATIVE}" in custody
    assert '"${active_receipt_digest%% *}" ==' in custody
    assert (
        'activation_changes[0]}" == \\\n'
        '      "${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}"'
    ) in custody
    assert "M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE" in custody
    assert 'git -C "${repo_root}" diff --quiet --' in custody
    assert 'git -C "${repo_root}" diff --cached --quiet --' in custody
    assert "--untracked-files=all" in custody

    g4r = custody[
        custody.index("mapfile -t g4r_changes") : custody.index("mapfile -t g5_changes")
    ]
    assert '[[ "${#g4r_changes[@]}" -eq 4 ]]' in g4r
    expected_g4r_checks = (
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    for index, check in enumerate(expected_g4r_checks):
        assert f'g4r_changes[{index}]}}" == ' in g4r
        assert check in g4r
    assert g4r.count("g4r_changes[") == 5

    g5 = custody[
        custody.index("mapfile -t g5_changes") : custody.index("mapfile -t g6_changes")
    ]
    assert '[[ "${#g5_changes[@]}" -eq 9 ]]' in g5
    expected_g5_checks = (
        "${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "${M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_TEST_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_TEST_RELATIVE}",
        "tests/test_experiment006_m4_run002_wrapper.py",
        "${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE}",
    )
    for index, check in enumerate(expected_g5_checks):
        assert f'g5_changes[{index}]}}" == ' in g5
        assert check in g5
    assert g5.count("g5_changes[") == 10

    g6 = custody[
        custody.index("mapfile -t g6_changes") : custody.index("mapfile -t g7_changes")
    ]
    assert '[[ "${#g6_changes[@]}" -eq 11 ]]' in g6
    expected_g6_checks = (
        "${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "${M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT002_FAILURE_CLOSURE_TEST_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT003_FAILURE_CLOSURE_TEST_RELATIVE}",
        "tests/test_experiment006_m4_run002_wrapper.py",
        "${M4_RUN002_Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE}",
    )
    for index, check in enumerate(expected_g6_checks):
        assert f'g6_changes[{index}]}}" == ' in g6
        assert check in g6
    assert g6.count("g6_changes[") == 12

    g7 = custody[
        custody.index("mapfile -t g7_changes") : custody.index("mapfile -t g8_changes")
    ]
    assert '[[ "${#g7_changes[@]}" -eq 9 ]]' in g7
    expected_g7_checks = (
        "${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "${M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_TEST_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT004_FAILURE_CLOSURE_TEST_RELATIVE}",
        "tests/test_experiment006_m4_run002_wrapper.py",
        "${M4_RUN002_Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE}",
    )
    for index, check in enumerate(expected_g7_checks):
        assert f'g7_changes[{index}]}}" == ' in g7
        assert check in g7
    assert g7.count("g7_changes[") == 10

    g8 = custody[
        custody.index("mapfile -t g8_changes") : custody.index("mapfile -t g9_changes")
    ]
    assert '[[ "${#g8_changes[@]}" -eq 10 ]]' in g8
    expected_g8_checks = (
        "${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "${M4_RUN002_Q4_ATTEMPT005_FAILURE_CLOSURE_TEST_RELATIVE}",
        "${M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_TEST_RELATIVE}",
        "tests/test_experiment006_m4_run002_wrapper.py",
        "${M4_RUN002_Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE}",
        "${M4_RUN001_FAILURE_VERIFIER_V2_RELATIVE}",
    )
    for index, check in enumerate(expected_g8_checks):
        assert f'g8_changes[{index}]}}" == ' in g8
        assert check in g8
    assert g8.count("g8_changes[") == 11

    g9 = custody[
        custody.index("mapfile -t g9_changes") : custody.index("mapfile -t g10_changes")
    ]
    assert '[[ "${#g9_changes[@]}" -eq 9 ]]' in g9
    assert "-r 'HEAD^^^^^^^^^'" in g9
    expected_g9_checks = (
        "${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "${M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_TEST_RELATIVE}",
        "${M4_RUN002_Q4_ATTEMPT006_FAILURE_CLOSURE_TEST_RELATIVE}",
        "tests/test_experiment006_m4_run002_wrapper.py",
        "${M4_RUN002_Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE}",
    )
    for index, check in enumerate(expected_g9_checks):
        assert f'g9_changes[{index}]}}" == ' in g9
        assert check in g9
    assert g9.count("g9_changes[") == 10

    g10 = custody[
        custody.index("mapfile -t g10_changes") : custody.index(
            "mapfile -t prior_qualification_changes"
        )
    ]
    assert '[[ "${#g10_changes[@]}" -eq 4 ]]' in g10
    assert "-r 'HEAD^^^^^^^^'" in g10
    expected_g10_checks = (
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    for index, check in enumerate(expected_g10_checks):
        assert f'g10_changes[{index}]}}" == ' in g10
        assert check in g10
    assert g10.count("g10_changes[") == 5

    prior_q = custody[
        custody.index("mapfile -t prior_qualification_changes") : custody.index(
            "mapfile -t prior_activation_changes"
        )
    ]
    assert "-r 'HEAD^^^^^^^'" in prior_q
    assert "M4_RUN002_PRIOR_PREACTIVATION_QUALIFICATION_RELATIVE" in prior_q
    prior_a = custody[
        custody.index("mapfile -t prior_activation_changes") : custody.index(
            "mapfile -t g11_changes"
        )
    ]
    assert "-r 'HEAD^^^^^^'" in prior_a
    assert "M4_AMENDMENT_3_FREEZE_RELATIVE" in prior_a
    g11 = custody[
        custody.index("mapfile -t g11_changes") : custody.index(
            "mapfile -t g12_changes"
        )
    ]
    assert "-r 'HEAD^^^^^'" in g11
    assert '[[ "${#g11_changes[@]}" -eq 9 ]]' in g11
    expected_g11_checks = (
        "${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "${M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE}",
        "tests/test_experiment006_m4_preregistration_amendment_3.py",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}",
        "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    for index, check in enumerate(expected_g11_checks):
        assert f'g11_changes[{index}]}}" == ' in g11
        assert check in g11
    assert g11.count("g11_changes[") == 10
    g12 = custody[
        custody.index("mapfile -t g12_changes") : custody.index(
            "mapfile -t g13_changes"
        )
    ]
    assert "-r 'HEAD^^^^'" in g12
    assert '[[ "${#g12_changes[@]}" -eq 5 ]]' in g12
    expected_g12_checks = (
        "${M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    for index, check in enumerate(expected_g12_checks):
        assert f'g12_changes[{index}]}}" == ' in g12
        assert check in g12
    assert g12.count("g12_changes[") == 6
    g13 = custody[
        custody.index("mapfile -t g13_changes") : custody.index(
            "mapfile -t g14_changes"
        )
    ]
    assert "-r 'HEAD^^^'" in g13
    assert '[[ "${#g13_changes[@]}" -eq 5 ]]' in g13
    expected_g13_checks = (
        "${M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    for index, check in enumerate(expected_g13_checks):
        assert f'g13_changes[{index}]}}" == ' in g13
        assert check in g13
    assert g13.count("g13_changes[") == 6
    g14 = custody[
        custody.index("mapfile -t g14_changes") : custody.index(
            "mapfile -t qualification_changes"
        )
    ]
    assert "-r 'HEAD^^'" in g14
    assert '[[ "${#g14_changes[@]}" -eq 8 ]]' in g14
    expected_g14_checks = (
        "${M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "${M4_RUN002_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}",
        "${M4_RUN002_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    for index, check in enumerate(expected_g14_checks):
        assert f'g14_changes[{index}]}}" == ' in g14
        assert check in g14
    assert g14.count("g14_changes[") == 9
    q7 = custody[
        custody.index("mapfile -t qualification_changes") : custody.index(
            "mapfile -t activation_changes"
        )
    ]
    assert "-r 'HEAD^'" in q7
    assert "M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE" in q7
    a2 = custody[custody.index("mapfile -t activation_changes") :]
    assert "-r HEAD" in a2
    assert "M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE" in a2

    g4 = custody[
        custody.index("mapfile -t g4_changes") : custody.index("mapfile -t g4r_changes")
    ]
    assert '[[ "${#g4_changes[@]}" -eq 7 ]]' in g4
    expected_g4_checks = (
        "${M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE}",
        "${M4_RUN002_WRAPPER_RELATIVE}",
        "${M4_RUN002_GATE_RELATIVE}",
        "${M4_RUN002_Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE}",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    for index, check in enumerate(expected_g4_checks):
        assert f'g4_changes[{index}]}}" == ' in g4
        assert check in g4
    assert g4.count("g4_changes[") == 8
    assert "33deff448d313e99e7e443aa8ea8cdb60d823c2a" in SOURCE
    assert "508d5e5b5cc7264e90717f93d4123779162a56e9" in SOURCE
    assert "3d3a78f4c6442e4e9c3479360d0d942b81941041" in SOURCE
    assert "98b8805bd69ecd588287b9cb98d563383a1f245a" in SOURCE
    assert "72a56bd5a3769204818ae01c756d0da516e59c04" in SOURCE
    assert "75a03b23d26fa5cbd401eac94be3d6c846bbe579" in SOURCE
    assert "77131ff68d2aa59c7b2532a6c7e20fc645f5867e" in SOURCE
    assert "dc5edbaebec3151d7119dafee37e8c8fcf335d0f" in SOURCE
    assert "46a24df40d176eef849b004d0426399073ddb784" in SOURCE
    assert "4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e" in SOURCE
    assert "63b7b66052e047fbe867e852560dc030b9d99f19" in SOURCE
    for path in (
        (
            "experiments/006_cho105_sparse_wse/"
            "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
        ),
        "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json",
    ):
        assert path in SOURCE


def test_no_retry_overwrite_calibration_or_physical_wse_path_exists() -> None:
    lowered = SOURCE.lower()
    assert "retry" not in lowered
    assert "calibrat" not in lowered
    assert "--cmaddr" not in SOURCE
    assert "cmaddr=None" in SOURCE
    assert "--arch=wse3" in SOURCE
    assert not re.search(r"^\s*(?:rm|mv)\s", SOURCE, flags=re.MULTILINE)
    assert '[[ ! -e "${out_path}" && ! -L "${out_path}" ]]' in SOURCE
    assert '[[ ! -e "${invocation_root}" && ! -L "${invocation_root}" ]]' in SOURCE
    assert "physical WSE-3" not in SOURCE


def test_every_cs_python_execution_uses_one_fail_closed_container_helper() -> None:
    helper = _section("run_cs_python() {", "\n}\n\nverify_prior_run001_failure() {")
    assert (
        len(re.findall(r"^\s*run_cs_python (?:-I|-B)", SOURCE, flags=re.MULTILINE))
        == 14
    )
    assert not re.search(
        r'^\s*"\$\{CS_PYTHON\}"\s+(?:-I|-B)', SOURCE, flags=re.MULTILINE
    )
    assert helper.count('"${CS_PYTHON}" "$@"') == 1
    assert helper.count("/usr/bin/env -i") == 1
    assert 'cd -- "${repo_root}"' in helper


def test_cs_python_helper_has_only_the_probe_qualified_exact_binds() -> None:
    expected = (
        'readonly CS_PYTHON_BINDPATH="${RUN001_FAILURE_ARCHIVE_PATH}:'
        "${RUN001_FAILURE_ARCHIVE_PATH}:ro,${RUN001_CLAIM_PATH}:"
        '${RUN001_CLAIM_PATH}:ro,${SDK_DIRECTORY}:${SDK_DIRECTORY}:ro"'
    )
    assert expected in SOURCE
    assert "${repo_root}:${repo_root}" not in SOURCE
    assert "/home/ubuntu:/home/ubuntu" not in SOURCE
    helper = _section("run_cs_python() {", "\n}\n\nverify_prior_run001_failure() {")
    assert 'APPTAINER_BINDPATH="${CS_PYTHON_BINDPATH}"' in helper
    assert helper.count("APPTAINER_BINDPATH=") == 1
    assert "/etc/machine-id" not in helper
    assert (
        'EXPECTED_MACHINE_ID_SHA256="'
        'b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"'
    ) in SOURCE
    host_machine_rehash = SOURCE.index(
        'machine_id_digest="$(sha256sum -- /etc/machine-id)"'
    )
    host_machine_verdict = SOURCE.index(
        '|| die "Authorized VM machine identity differs."', host_machine_rehash
    )
    gate_argv = SOURCE.index("activation_gate_argv=(", host_machine_verdict)
    assert host_machine_rehash < host_machine_verdict < gate_argv


def test_cs_python_helper_uses_a_fixed_minimal_environment() -> None:
    helper = _section("run_cs_python() {", "\n}\n\nverify_prior_run001_failure() {")
    for assignment in (
        "HOME=/home/ubuntu",
        "USER=ubuntu",
        "LOGNAME=ubuntu",
        'PATH="${TRUSTED_HOST_PATH}"',
        "LC_ALL=C",
        "LANG=C",
        "TMPDIR=/tmp",
        "PYTHONDONTWRITEBYTECODE=1",
        "PYTHONNOUSERSITE=1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1",
        "APPTAINERENV_PYTHONDONTWRITEBYTECODE=1",
        "APPTAINERENV_PYTHONNOUSERSITE=1",
        "APPTAINERENV_PYTEST_DISABLE_PLUGIN_AUTOLOAD=1",
    ):
        assert assignment in helper
    assert 'TRUSTED_HOST_PATH="/usr/bin:/bin"' in SOURCE
    assert 'export PATH="${TRUSTED_HOST_PATH}"' in SOURCE


def test_outer_env_i_and_imported_function_contract_is_fail_closed() -> None:
    guard = SOURCE[: SOURCE.index("die() {")]
    assert 'if [[ -n "$(declare -F)" ]]; then' in guard
    assert "builtin printf" in guard
    assert "exit 2" in guard
    for exact in (
        '[[ "${HOME-}" == "/home/ubuntu" ]]',
        '[[ "${USER-}" == "ubuntu" ]]',
        '[[ "${LOGNAME-}" == "ubuntu" ]]',
        '[[ "${PATH-}" == "${TRUSTED_HOST_PATH}" ]]',
        "[[ \"${IFS}\" == $' \\t\\n' ]]",
    ):
        assert exact in SOURCE
    for injection in (
        "BASH_FUNC_*",
        "BASH_XTRACEFD",
        "PROMPT_COMMAND",
        "PS4",
        "IFS",
    ):
        assert injection in SOURCE
