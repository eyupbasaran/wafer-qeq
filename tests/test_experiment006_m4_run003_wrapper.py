from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments/006_cho105_sparse_wse"
WRAPPER = EXPERIMENT / "commands_m4_sparse_multicast_run003.sh"
RUN002_WRAPPER = EXPERIMENT / "commands_m4_sparse_multicast_run002.sh"
GATE = EXPERIMENT / "m4_run003_activation_gate.py"
AUDITOR = EXPERIMENT / "m4_compiled_v2_audit.py"
SOURCE = WRAPPER.read_text(encoding="utf-8")
RUN002_SOURCE = RUN002_WRAPPER.read_text(encoding="utf-8")


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _section(start: str, end: str, *, source: str = SOURCE) -> str:
    left = source.index(start)
    right = source.index(end, left)
    return source[left:right]


def _ordered_positions(source: str, needles: list[str]) -> list[int]:
    positions: list[int] = []
    cursor = 0
    for needle in needles:
        position = source.index(needle, cursor)
        positions.append(position)
        cursor = position + len(needle)
    return positions


def _assert_critical_identity_literals(source: str) -> None:
    assert source.count("/home/ubuntu/.waferqeq-m4-v2-run-003.claim") == 2
    assert source.count("/home/ubuntu/.waferqeq-m4-v2-run-002.claim") == 1
    assert source.count("results/m4-v2-run-003") == 2
    assert "results/m4-v2-run-002" not in source
    assert source.count("run003-activation-gate") == 2
    assert source.count("run002-activation-gate") == 2
    assert source.count("compiled_tree_audit_invocations_exactly") == 1
    assert "compiled_tree_audit_invocations_max" not in source
    assert source.count("preclaim_failure_consumes_transport_allowance") == 1
    assert "preclaim_failure_is_free" not in source


def test_historical_run002_governance_bytes_are_immutable() -> None:
    expected = {
        RUN002_WRAPPER: (
            121_648,
            "768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283",
        ),
        EXPERIMENT / "m4_run002_activation_gate.py": (
            128_557,
            "553d4df909422c6b9099f0ab3121e8e39a09ee3095a2171ac69966a900dcc3e8",
        ),
        ROOT
        / "provenance/protocol_freezes/"
        "m4_sparse_multicast_run002_activation_repair_v1.json": (
            10_035,
            "1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106",
        ),
        ROOT
        / "provenance/qualifications/"
        "m4_sparse_multicast_run002_preactivation_v7.json": (
            31_640,
            "ded182fff426f03cbd32cb2a0dffcb0b4c75c452f8955450be062e3834dd124c",
        ),
    }
    for path, (expected_bytes, expected_sha256) in expected.items():
        payload = path.read_bytes()
        assert len(payload) == expected_bytes
        assert _sha256(payload) == expected_sha256


def test_run003_identity_namespaces_and_override_boundaries_are_exact() -> None:
    assert (
        'ONE_SHOT_CLAIM_PATH="/home/ubuntu/.waferqeq-m4-v2-run-003.claim"'
        in SOURCE
    )
    assert 'RUN002_CLAIM_PATH=\'/home/ubuntu/.waferqeq-m4-v2-run-002.claim\'' in SOURCE
    assert 'campaign_request="results/m4-v2-run-003"' in SOURCE
    assert SOURCE.count('"campaign_id=m4-v2-run-003"') == 2
    assert "RUN003_REPOSITORY_HEAD=" in SOURCE
    assert "RUN003_RECEIPT_SHA256=" in SOURCE
    assert "RUN003_CLAIMED_UTC=" in SOURCE
    for stale_active_name in (
        "RUN002_REPOSITORY_HEAD=",
        "RUN002_RECEIPT_SHA256=",
        "RUN002_CLAIMED_UTC=",
        "verify_run002_claim()",
        "verify_fresh_run002_namespaces()",
    ):
        assert stale_active_name not in SOURCE
    for injected in (
        "WAFERQEQ_SIMULATOR_LOCK",
        "RESULTS_DIR",
        "DATASET_DIR",
    ):
        assert f'[[ -z "${{{injected}+x}}" ]]' in SOURCE


def test_gate_interface_is_minimal_fixed_and_observed_three_times() -> None:
    gate_argv = _section(
        "activation_gate_argv=(", ")\nreadonly -a activation_gate_argv"
    )
    assert gate_argv == """activation_gate_argv=(
  run_cs_python -I -B "${repo_root}/${M4_RUN003_GATE_RELATIVE}"
  --repository-root "${repo_root}"
"""
    for forbidden in (
        "--amendment",
        "--failure-closure",
        "--repaired-pe",
        "--wrapper",
        "--gate-e",
    ):
        assert forbidden not in gate_argv
    assert SOURCE.count('"${activation_gate_argv[@]}"') == 3

    positions = _ordered_positions(
        SOURCE,
        [
            "verify_preclaim_static_inputs\n",
            "verify_fresh_run003_namespaces\n",
            'INITIAL_ACTIVATION_GATE_RESULT="$("${activation_gate_argv[@]}")"',
            'verify_git_custody || die "M4 Git custody chain is invalid."',
            "run_preclaim_focused_suite\n",
            "verify_preclaim_static_inputs\n",
            'PRECLAIM_ACTIVATION_GATE_RESULT="$("${activation_gate_argv[@]}")"',
            '"${PRECLAIM_ACTIVATION_GATE_RESULT}" ==',
            "verify_git_custody \\\n",
            "verify_no_relevant_live_processes\n",
            "verify_fresh_run003_namespaces\n",
            'mkdir -- "${ONE_SHOT_CLAIM_PATH}"',
            '"activation-gate-before-compile" \\\n',
            '"${activation_gate_argv[@]}" \\\n',
            'cmp -s -- \\\n  "${campaign_root}/records/activation-gate-initial.json"',
            'verify_git_custody || die "M4 Git custody changed before compilation."',
            "verify_prior_run002_terminal\n",
            '"compile" \\\n',
        ],
    )
    assert positions == sorted(positions)


def test_final_process_census_to_claim_window_uses_shell_builtins_only() -> None:
    final_census = SOURCE.index("\nverify_no_relevant_live_processes\n")
    claim = SOURCE.index('mkdir -- "${ONE_SHOT_CLAIM_PATH}"', final_census)
    window = SOURCE[final_census:claim]
    for forbidden in ("run_cs_python", "git ", "sha256sum", "find ", "stat ", "ps "):
        assert forbidden not in window
    assert "$(" not in window
    fresh = _section(
        "verify_fresh_run003_namespaces() {",
        "\n}\n\nverify_preclaim_static_inputs",
    )
    assert fresh.count("[[") == 2
    assert not re.search(
        r"\b(?:git|sha256sum|find|stat|ps|python|mkdir|cp|mv|rm)\b", fresh
    )


def test_run003_claim_is_exactly_bound_and_write_closed() -> None:
    claim = _section("verify_run003_claim() {", "\n}\n\npre_run_sources=(")
    assert '[[ "${#members[@]}" -eq 3 ]]' in claim
    for member in (
        "activation-gate-initial.json",
        "claim.txt",
        "live-process-census.txt",
    ):
        assert member in claim
        assert f'"${{ONE_SHOT_CLAIM_PATH}}/{member}"' in SOURCE
    assert '"campaign_id=m4-v2-run-003"' in claim
    assert "RUN003_REPOSITORY_HEAD" in claim
    assert "RUN003_RECEIPT_SHA256" in claim
    assert 'chmod 0400 -- \\\n' in SOURCE
    assert 'chmod 0500 -- "${ONE_SHOT_CLAIM_PATH}"' in SOURCE
    assert SOURCE.count("verify_run003_claim\n") >= 2
    assert "point-in-time-immediately-before-atomic-run003-claim" in SOURCE
    receipt_digest = SOURCE.index(
        'sha256sum -- \\\n    "${repo_root}/${M4_AMENDMENT_4_FREEZE_RELATIVE}"'
    )
    claim_creation = SOURCE.index('mkdir -- "${ONE_SHOT_CLAIM_PATH}"')
    assert receipt_digest < claim_creation


def test_consumed_run002_claim_and_attempt004_terminal_evidence_fail_closed() -> None:
    function = _section(
        "verify_prior_run002_terminal() {", "\n}\n\nverify_sdk_identity"
    )
    for value in (
        "69d97cd5de3413432e342f2fc5ad1843666c27b13ba416de24ba256849d1842f",
        "c4bdc697d0ea6c1e08e310eb0958690e5c2c3eb025ce34968eacd1ce560394db",
        "66381a2902fcbf8ae7d77386f22b0d43eee48fb1dc39acaf53abf2f23cfe3ec4",
        "1b3db93cce02fc167ee6346a5b14c4d3bbc483320e41971fcc3f52057dc0c281",
        "8d15ea5476a1dcd1bba8fb807bbc13c30338ce4e8fd17ea8df3840bb8e7e6430",
        "597ef73b2622f21046141893bc6205234373987ced3d8049894a06b37f9b7346",
        "claimed_utc=2026-09-03T11:05:21Z",
        "repository_head=0cd4f62da6f207b18277af65913c65fb2d396487",
        "receipt_sha256=1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106",
    ):
        assert value in SOURCE
    assert '[[ "${#members[@]}" -eq 3 ]]' in function
    assert '== "500"' in function
    assert '== "400"' in function
    assert "stat -c '%h'" in function
    assert "RUN002_TERMINAL_VERIFY_CODE" in function
    assert "RUN002_TERMINAL_EVIDENCE_VERIFY_PASS" in function

    verifier = _section(
        "readonly RUN002_TERMINAL_VERIFY_CODE='",
        "\n'\n\nverify_prior_run002_terminal() {",
    )
    for predicate in (
        'if len(members) != 42:',
        'if len(records) != 41:',
        'if len(inventory_lines) != 160:',
        'attempt["connection_processes_started"] != 1',
        'attempt["wrapper_invocations"] != 1',
        'boundary != {',
        '"compiled_tree_audit_passed": False',
        '"materialization_executed": False',
        '"scientific_result_exists": False',
        '(claim_path / name).read_bytes() != member_bytes["claim/" + name]',
    ):
        assert predicate in verifier
    assert re.findall(
        r"^verify_prior_run002_terminal$", SOURCE, flags=re.MULTILINE
    )
    initial_gate = SOURCE.index("INITIAL_ACTIVATION_GATE_RESULT=")
    first_terminal = SOURCE.index("\nverify_prior_run002_terminal\n")
    compile_step = SOURCE.index('  "compile" \\\n')
    final_terminal = SOURCE.rindex("\nverify_prior_run002_terminal\n")
    assert first_terminal < initial_gate < final_terminal < compile_step


def test_embedded_terminal_verifier_accepts_exact_archive_and_rejects_claim_mutation(
    tmp_path: Path,
) -> None:
    match = re.search(
        r"readonly RUN002_TERMINAL_VERIFY_CODE='\n(.*?)\n'\n\n"
        r"verify_prior_run002_terminal\(\) \{",
        SOURCE,
        flags=re.DOTALL,
    )
    assert match is not None
    code = match.group(1)
    claim = tmp_path / "claim"
    claim.mkdir()
    claim_payloads = {
        "activation-gate-initial.json": b'{"synthetic":true}\n',
        "claim.txt": b"campaign_id=m4-v2-run-002\n",
        "live-process-census.txt": b"matched_processes=0\n",
    }
    for name, payload in claim_payloads.items():
        (claim / name).write_bytes(payload)

    closure_record = {
        "status": (
            "closed-postclaim-postcompile-compiled-tree-audit-symbol-selector-"
            "failure-no-scientific-result"
        ),
        "attempt": {
            "series": "activated-run002-science-transport",
            "number": 4,
            "endpoint": "synthetic",
            "remote_namespace_tag": "synthetic",
            "connection_processes_started": 1,
            "manual_retry_performed": True,
            "automatic_retry_performed": False,
            "retry_performed_within_attempt": False,
            "driver_submitted_via_communicate": True,
            "remote_full_consumption_proven": True,
            "ssh_exit_code": 2,
            "wrapper_invocations": 1,
            "wrapper_exit_code": 2,
            "transport_postvalidation_status": 0,
            "started_utc": "2026-09-03T11:04:41Z",
            "ended_utc": "2026-09-03T11:06:36Z",
            "elapsed_seconds": 114.5,
        },
        "authority": {
            "attempt004_transport_authority_consumed": True,
            "one_shot_science_campaign_consumed": True,
            "machine_global_run002_claim_consumed": True,
            "connection_allowance_consumed": "1/1",
            "wrapper_allowance_consumed": "1/1",
            "automatic_retry_authorized": False,
            "retry_within_attempt_authorized": False,
            "subsequent_manual_retry_authorized": False,
            "cleanup_authorized": False,
        },
        "execution_boundary": {
            "compiler_executed": True,
            "compiled_tree_audit_passed": False,
            "materialization_executed": False,
            "fabric_simulator_executed": False,
            "qualification_executed": False,
            "retained_timing_executed": False,
            "scientific_entrypoints_executed": False,
            "performance_outcome_observed": False,
            "chemistry_outcome_observed": False,
            "physical_wse3_executed": False,
            "scientific_result_exists": False,
        },
        "passed_boundaries": {"cslc_invocations": 1},
        "failure": {
            "stage": "postclaim-postcompile-before-materialization",
            "not_a_chemistry_failure": True,
        },
    }
    closure = tmp_path / "closure.json"
    closure.write_text(
        json.dumps(closure_record, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="ascii",
    )
    verifier = tmp_path / "verifier.py"
    verifier.write_bytes(b"# authenticated as bytes only\n")

    inventory = b"".join(
        (
            json.dumps(
                {"path": f"safe/member-{index}", "type": "file"},
                sort_keys=True,
                separators=(",", ":"),
            )
            + "\n"
        ).encode("ascii")
        for index in range(160)
    )
    members = {
        "transport/campaign-inventory.jsonl": inventory,
        **{f"claim/{name}": payload for name, payload in claim_payloads.items()},
        **{f"synthetic/filler-{index:02d}.bin": b"" for index in range(37)},
    }
    manifest = {
        "members": [
            {"path": name, "bytes": len(payload), "sha256": _sha256(payload)}
            for name, payload in sorted(members.items())
        ]
    }
    members["transport/evidence-members.json"] = (
        json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("ascii")
    assert len(members) == 42
    archive_path = tmp_path / "evidence.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        for name, payload in sorted(members.items()):
            member = tarfile.TarInfo(name)
            member.size = len(payload)
            member.mode = 0o400
            archive.addfile(member, io.BytesIO(payload))

    expected = {
        closure: _sha256(closure.read_bytes()),
        archive_path: _sha256(archive_path.read_bytes()),
        verifier: _sha256(verifier.read_bytes()),
    }

    command = [
        sys.executable,
        "-c",
        code,
        str(closure),
        str(archive_path),
        str(verifier),
        str(claim),
        expected[closure],
        expected[archive_path],
        expected[verifier],
    ]
    exact = subprocess.run(command, capture_output=True, text=True, check=False)
    assert exact.returncode == 0, exact.stderr
    assert exact.stdout == "RUN002_TERMINAL_EVIDENCE_VERIFY_PASS\n"

    census = claim / "live-process-census.txt"
    census.write_bytes(census.read_bytes() + b"mutation")
    mutated = subprocess.run(command, capture_output=True, text=True, check=False)
    assert mutated.returncode != 0
    assert "consumed run002 claim differs from terminal archive" in mutated.stderr


def test_terminal_run002_evidence_is_bound_but_never_promoted() -> None:
    for name in (
        "RUN002_TERMINAL_CLOSURE_PATH",
        "RUN002_TERMINAL_VERIFIER_PATH",
        "RUN002_TERMINAL_ARCHIVE_PATH",
    ):
        assert name in SOURCE
        assert not re.search(rf"^\s*(?:cp|mv|rm).*\b{name}\b", SOURCE, re.MULTILINE)
    assert not re.search(
        r'^\s*(?:cp|mv|rm).*"\$\{RUN002_CLAIM_PATH\}', SOURCE, re.MULTILINE
    )
    assert "RUN002_ATTEMPT004_TERMINAL_EVIDENCE.sha256" in SOURCE
    assert "compiled-v2/bin/out_0_0.elf" not in SOURCE
    assert "29f0dc1ebbe85e5578ead629e0cf76948b27f2322b58290c05b5b4272548c722" not in SOURCE


def test_s_to_g_to_q_to_a_custody_is_exact_and_non_circular() -> None:
    custody = _section(
        "verify_git_custody() {", "\n}\n\nverify_no_relevant_live_processes() {"
    )
    expected_g = [
        "${M4_AMENDMENT_4_FREEZE_RELATIVE}",
        "${M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE}",
        "${M4_AMENDMENT_4_INACTIVE_RECEIPT_TEST_RELATIVE}",
        "${M4_RUN003_GATE_RELATIVE}",
        "${M4_RUN003_GATE_TEST_RELATIVE}",
        "${M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE}",
        "${M4_RUN003_WRAPPER_RELATIVE}",
        "${M4_RUN003_WRAPPER_TEST_RELATIVE}",
    ]
    g_array = _section(
        "  local expected_g_changes=(", "\n  )\n\n  mapfile -t receipt_commits", source=custody
    )
    assert re.findall(r'"([^\"]+)"', g_array) == expected_g
    assert (
        'AMENDMENT_4_SOURCE_COMMIT="0090e7e9ee160f5043a8736be4e5d71e0b3ed7cc"'
        in SOURCE
    )
    assert (
        'AMENDMENT_4_SOURCE_TREE="14effb7865dc80c1912ac680e54fe5f66e9c461b"'
        in SOURCE
    )
    for required in (
        'rev-parse "${governance_commit}^"',
        'rev-parse "${qualification_commit}^"',
        'rev-parse "${activation_commit}^"',
        "rev-list --parents -n 1",
        "merge-base --is-ancestor",
        '"${M4_RUN003_PREACTIVATION_QUALIFICATION_RELATIVE}"',
        '"${M4_AMENDMENT_4_FREEZE_RELATIVE}"',
        "INACTIVE_AMENDMENT_4_RECEIPT_GIT_BLOB",
        "cat-file -s",
        "cat-file blob",
        "diff --cached --quiet",
        "--untracked-files=all",
    ):
        assert required in custody
    assert "HISTORICAL_RUN002_RECEIPT_CUSTODY_CODE" not in SOURCE
    assert "verify_historical_run002_git_custody_reference" not in SOURCE
    assert SOURCE.count("verify_git_custody ||") == 2
    assert "RUN003_GATE_SHA256" not in SOURCE
    assert "RUN003_WRAPPER_SHA256" not in SOURCE


def test_active_receipt_checker_is_strict_and_binds_live_bytes() -> None:
    checker = _section(
        "readonly RUN003_ACTIVE_RECEIPT_CUSTODY_CODE='",
        "\n'\n\nverify_git_custody() {",
    )
    for requirement in (
        "duplicate JSON key",
        "non-finite JSON constant",
        "canonical != payload",
        "active receipt top-level keyset differs",
        "active receipt binding keyset differs",
        "historical_inactive_amendment4",
        "run003_governance_commit",
        "qualification_custody_commit",
        "activation_parent_commit",
        "exact_binding(\n    bindings[\"run003_activation_gate\"]",
        "exact_binding(\n    bindings[\"run003_wrapper\"]",
        "exact_binding(\n    bindings[\"run003_preactivation_qualification\"]",
        "attempt004_claim_or_compiled_tree_salvage_allowed",
        "preclaim_failure_consumes_transport_allowance",
        "physical_wse3_execution_authorized",
        "RUN003_ACTIVE_RECEIPT_CUSTODY_VERIFY_PASS",
    ):
        assert requirement in checker
    assert (
        "54b1a973e3f073ef6bec85065d37fb263362549c9a029d66d3445c9eb687ed5e"
        in checker
    )
    assert "31ee6e7cb9861117c7461859cab0612fa08233ec" in checker


def test_live_process_guard_rejects_active_and_historical_campaigns() -> None:
    guard = _section(
        "verify_no_relevant_live_processes() {", "\n}\n\nverify_run003_claim() {"
    )
    patterns = (
        "commands_m4_sparse_multicast_run003.sh",
        "commands_m4_sparse_multicast_run002.sh",
        "commands_m4_sparse_multicast.sh",
        "m4_run003_activation_gate.py",
        "m4_run002_activation_gate.py",
        "run_m4_sparse_multicast.py",
        "cslc",
        "cs_python",
        "sdk_debug_shell",
        "sdk-cbcore-",
        "cs_sim|simfab|fabric_simulator",
        "apptainer",
    )
    for pattern in patterns:
        assert pattern in guard
    expected_classes = (
        "run003-wrapper;run002-wrapper;legacy-m4-wrapper;"
        "run003-activation-gate;run002-activation-gate;m4-runner;cslc;"
        "cs-python;sdk-debug-shell;cerebras-sdk-sif;cerebras-simulator;apptainer"
    )
    assert f"rejected_process_classes={expected_classes}" in guard
    assert "matched_processes=0" in guard
    assert "future_or_global_nonexecution_claim=false" in guard
    assert '${census}' not in guard[guard.index("LIVE_PROCESS_CENSUS_RECORD=") :]


def test_focused_suite_is_exactly_thirty_modules_and_matches_gate() -> None:
    expected_modules = [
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
        "tests/test_experiment006_m4_preregistration_amendment_4.py",
        "tests/test_experiment006_m4_amendment_4_inactive_receipt.py",
        "tests/test_experiment006_m4_run003_activation_gate.py",
        "tests/test_experiment006_m4_run003_wrapper.py",
    ]
    focused = _section("focused_test_paths=(", ")\nreadonly -a focused_test_paths")
    direct = re.findall(r'"\$\{repo_root\}/(tests/[^\"]+[.]py)"', focused)
    substitutions = {
        "${M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_TEST_RELATIVE}": (
            "tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py"
        ),
        "${M4_AMENDMENT_4_INACTIVE_RECEIPT_TEST_RELATIVE}": (
            "tests/test_experiment006_m4_amendment_4_inactive_receipt.py"
        ),
        "${M4_RUN003_GATE_TEST_RELATIVE}": (
            "tests/test_experiment006_m4_run003_activation_gate.py"
        ),
        "${M4_RUN003_WRAPPER_TEST_RELATIVE}": (
            "tests/test_experiment006_m4_run003_wrapper.py"
        ),
    }
    actual: list[str] = []
    for line in focused.splitlines()[1:]:
        match = re.search(r'"\$\{repo_root\}/([^\"]+)"', line)
        if match is None:
            continue
        token = match.group(1)
        actual.append(substitutions.get(token, token))
    assert actual == expected_modules
    assert direct
    assert '[[ "${#focused_test_paths[@]}" -eq 30 ]]' in SOURCE
    assert "M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE" not in focused
    assert "-q -p no:cacheprovider" in SOURCE
    assert "--junitxml" not in SOURCE
    claim = SOURCE.index('mkdir -- "${ONE_SHOT_CLAIM_PATH}"')
    assert SOURCE.index("run_preclaim_focused_suite") < claim
    assert "pytest" not in SOURCE[claim:]

    gate_source = GATE.read_text(encoding="utf-8")
    gate_modules = gate_source[
        gate_source.index("EXPECTED_FOCUSED_MODULES") : gate_source.index(
            "EXPECTED_FOCUSED_TEST_COUNT"
        )
    ]
    assert re.findall(r'"(tests/[^\"]+[.]py)"', gate_modules) == expected_modules
    wrapper_count = re.search(
        r'EXPECTED_FOCUSED_TEST_COUNT="([0-9]+)"', SOURCE
    )
    gate_count = re.search(r"EXPECTED_FOCUSED_TEST_COUNT\s*=\s*([0-9]+)", gate_source)
    assert wrapper_count is not None and gate_count is not None
    assert int(wrapper_count.group(1)) > 0
    assert wrapper_count.group(1) == gate_count.group(1)


def test_all_current_and_historical_inputs_are_in_both_freezes() -> None:
    pre_run_sources = _section("pre_run_sources=(", ")\nreadonly -a pre_run_sources")
    for token in (
        "M4_AMENDMENT_4_RELATIVE",
        "M4_AMENDMENT_4_FREEZE_RELATIVE",
        "M4_AMENDMENT_4_INACTIVE_FIXTURE_RELATIVE",
        "M4_RUN003_GATE_RELATIVE",
        "M4_RUN003_WRAPPER_RELATIVE",
        "M4_RUN003_PREACTIVATION_QUALIFICATION_RELATIVE",
        "M4_AMENDMENT_4_INACTIVE_RECEIPT_TEST_RELATIVE",
        "M4_RUN003_GATE_TEST_RELATIVE",
        "M4_RUN003_WRAPPER_TEST_RELATIVE",
        "M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE_TEST_RELATIVE",
        "M4_RUN002_ACTIVATION_REPAIR_RECEIPT_RELATIVE",
        "M4_RUN002_PREACTIVATION_QUALIFICATION_RELATIVE",
        "M4_RUN002_GATE_RELATIVE",
        "M4_RUN002_WRAPPER_RELATIVE",
    ):
        assert token in pre_run_sources
    source_manifest = _section(
        "emit_pre_compile_source_manifest() {", "\n}\n\nverify_pre_compile_source_manifest() {"
    )
    pre_run_manifest = SOURCE[
        SOURCE.index("PRE_RUN_MANIFEST_PATH=") : SOURCE.index("verify_pre_run() {")
    ]
    frozen_inventory = _section(
        "emit_frozen_namespace_inventory() {",
        '\n}\n\nverify_pre_compile_source_manifest "before-pre-run-freeze"',
    )
    for token in (
        "RUN002_CLAIM_PATH",
        "RUN002_TERMINAL_CLOSURE_PATH",
        "RUN002_TERMINAL_VERIFIER_PATH",
        "RUN002_TERMINAL_ARCHIVE_PATH",
        "ONE_SHOT_CLAIM_PATH",
    ):
        assert token in source_manifest
        assert token in pre_run_manifest
        assert token in frozen_inventory


def test_each_retained_invocation_carries_current_governance_and_terminal_digest() -> None:
    verifier = _section(
        "verify_invocation_references() {", "\n}\n\nprepare_invocation() {"
    )
    preparer = _section("prepare_invocation() {", "\n}\n\nmkdir -- \"${campaign_root}/retained\"")
    names = (
        "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_4.md",
        "M4_AMENDMENT_4_ACTIVE_RECEIPT.json",
        "M4_AMENDMENT_4_INACTIVE_FIXTURE.json",
        "M4_RUN003_PREACTIVATION_QUALIFICATION.json",
        "M4_RUN003_ACTIVATION_GATE.py",
        "COMMANDS_M4_SPARSE_MULTICAST_RUN003.sh",
        "TEST_EXPERIMENT006_M4_AMENDMENT_4_INACTIVE_RECEIPT.py",
        "TEST_EXPERIMENT006_M4_RUN003_ACTIVATION_GATE.py",
        "TEST_EXPERIMENT006_M4_RUN003_WRAPPER.py",
        "TEST_EXPERIMENT006_M4_RUN003_POST_ACTIVATION_FOCUSED_SUITE.py",
        "RUN002_ATTEMPT004_TERMINAL_EVIDENCE.sha256",
    )
    for name in names:
        assert name in verifier
        assert name in preparer
        assert name in SOURCE[SOURCE.index("chmod a-w --", SOURCE.index("prepare_invocation")) :]


def test_compile_is_fresh_exactly_once_and_audited_before_materialization() -> None:
    assert SOURCE.count("compile_argv=(") == 1
    assert SOURCE.count('\n  "${compile_argv[@]}"\n') == 1
    assert SOURCE.count('  "compile" \\\n') == 1
    assert SOURCE.count('  "compile-audit" \\\n') == 1
    compile_step = SOURCE.index('  "compile" \\\n')
    audit_step = SOURCE.index('  "compile-audit" \\\n', compile_step)
    materialize = SOURCE.index('  "materialize-initial" \\\n', audit_step)
    assert compile_step < audit_step < materialize
    assert 'out_path="${campaign_root}/compiled-v2"' in SOURCE
    assert '[[ ! -e "${out_path}" && ! -L "${out_path}" ]]' in SOURCE
    assert '--compiled-tree "${out_path}"' in SOURCE
    assert '--compiler "${CSLC}"' in SOURCE
    auditor_payload = AUDITOR.read_bytes()
    assert len(auditor_payload) == 32_333
    assert _sha256(auditor_payload) == (
        "b517344e5dcaa041740e36f5b2c5306572ba1793ba4d6aca97765a2bce9d712c"
    )
    assert auditor_payload.count(b"trampoline.reduce_mod.") == 4


@pytest.mark.parametrize(
    ("start", "end"),
    [
        ("compile_argv=(", ")\nrun_step \\\n  \"compile\""),
        ("verify_runtime_artifacts() {", 'verify_pre_compile_source_manifest "before-qualification"'),
        ("run_qualification_arm() {", 'verify_pre_compile_source_manifest "after-qualification"'),
        ("run_retained_arm() {", ""),
    ],
)
def test_frozen_compile_and_science_blocks_match_run002(
    start: str, end: str
) -> None:
    if end:
        run003 = _section(start, end)
        run002 = _section(start, end, source=RUN002_SOURCE)
    else:
        run003 = SOURCE[SOURCE.index(start) :]
        run002 = RUN002_SOURCE[RUN002_SOURCE.index(start) :]
    assert run003 == run002


def test_timer_free_qualification_and_retained_pssp_order_are_exact() -> None:
    qualification = _section(
        "run_qualification_arm() {",
        'verify_pre_compile_source_manifest "before-qualification"',
    )
    assert "--qualification-arm" in qualification
    for forbidden in ("--arm ", "--collect-timing", "--timer"):
        assert forbidden not in qualification
    assert re.findall(r"^run_qualification_arm (\S+)$", SOURCE, re.MULTILINE) == [
        "packed_exact",
        "packed_sparse",
    ]
    assert re.findall(
        r"^run_retained_arm (\S+) (\S+) ([1-4])$", SOURCE, re.MULTILINE
    ) == [
        ("pair-a-packed-exact", "packed_exact", "1"),
        ("pair-a-packed-sparse", "packed_sparse", "2"),
        ("pair-b-packed-sparse", "packed_sparse", "3"),
        ("pair-b-packed-exact", "packed_exact", "4"),
    ]
    assert SOURCE.count('  "materialize-initial" \\\n') == 1
    assert SOURCE.count('  "materialize-verify" \\\n') == 1


def test_no_retry_overwrite_calibration_or_physical_path_is_introduced() -> None:
    assert "--calibrat" not in SOURCE.lower()
    assert "--cmaddr" not in SOURCE
    assert "cmaddr=None" in SOURCE
    assert "--arch=wse3" in SOURCE
    assert not re.search(r"^\s*(?:rm|mv)\s", SOURCE, re.MULTILINE)
    assert "attempt004_claim_or_compiled_tree_salvage_allowed" in SOURCE
    assert 'scope.get(key) is not False' in SOURCE


def test_cs_python_helper_has_only_exact_read_only_binds() -> None:
    expected = (
        'readonly CS_PYTHON_BINDPATH="${RUN001_FAILURE_ARCHIVE_PATH}:'
        "${RUN001_FAILURE_ARCHIVE_PATH}:ro,${RUN001_CLAIM_PATH}:"
        "${RUN001_CLAIM_PATH}:ro,${RUN002_CLAIM_PATH}:"
        "${RUN002_CLAIM_PATH}:ro,${RUN002_TERMINAL_CLOSURE_PATH}:"
        "${RUN002_TERMINAL_CLOSURE_PATH}:ro,${RUN002_TERMINAL_VERIFIER_PATH}:"
        "${RUN002_TERMINAL_VERIFIER_PATH}:ro,${RUN002_TERMINAL_ARCHIVE_PATH}:"
        "${RUN002_TERMINAL_ARCHIVE_PATH}:ro,${SDK_DIRECTORY}:${SDK_DIRECTORY}:ro\""
    )
    assert expected in SOURCE
    assert "${repo_root}:${repo_root}" not in SOURCE
    assert "/home/ubuntu:/home/ubuntu" not in SOURCE
    helper = _section("run_cs_python() {", "\n}\n\nverify_prior_run001_failure() {")
    assert helper.count('APPTAINER_BINDPATH="${CS_PYTHON_BINDPATH}"') == 1
    assert helper.count('"${CS_PYTHON}" "$@"') == 1
    assert helper.count("/usr/bin/env -i") == 1
    assert not re.search(
        r'^\s*"\$\{CS_PYTHON\}"\s+(?:-I|-B)', SOURCE, re.MULTILINE
    )


def test_outer_and_container_python_environments_are_fail_closed() -> None:
    outer = SOURCE[: SOURCE.index("die() {")]
    assert 'if [[ -n "$(declare -F)" ]]; then' in outer
    for exact in (
        '[[ "${HOME-}" == "/home/ubuntu" ]]',
        '[[ "${USER-}" == "ubuntu" ]]',
        '[[ "${LOGNAME-}" == "ubuntu" ]]',
        '[[ "${PATH-}" == "${TRUSTED_HOST_PATH}" ]]',
        '[[ "${IFS}" == $\' \\t\\n\' ]]',
    ):
        assert exact in SOURCE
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


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (
            "/home/ubuntu/.waferqeq-m4-v2-run-003.claim",
            "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
        ),
        ("results/m4-v2-run-003", "results/m4-v2-run-002"),
        ("run003-activation-gate", "run002-activation-gate"),
        ("compiled_tree_audit_invocations_exactly", "compiled_tree_audit_invocations_max"),
        ("preclaim_failure_consumes_transport_allowance", "preclaim_failure_is_free"),
    ],
)
def test_critical_identity_mutations_are_detectable(old: str, new: str) -> None:
    _assert_critical_identity_literals(SOURCE)
    mutated = SOURCE.replace(old, new, 1)
    assert mutated != SOURCE
    with pytest.raises(AssertionError):
        _assert_critical_identity_literals(mutated)
