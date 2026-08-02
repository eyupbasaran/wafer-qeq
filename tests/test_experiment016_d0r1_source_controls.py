"""Prospective source-control checks for D0R1 qualification machinery."""

from __future__ import annotations

import ast
import importlib
import re
from pathlib import Path

GATE = importlib.import_module("tools.run_exp016_d0r1_source_gate")
VERIFY = importlib.import_module("tools.verify_exp016_d0r1_source_receipt")
BUILDER = importlib.import_module("tools.build_exp016_d0r1_contract")
ROOT = Path(__file__).resolve().parents[1]
PRETAG = ROOT / ".github/workflows/exp016-d0r1-source-v1-pretag.yml"
TAGGED = ROOT / ".github/workflows/exp016-d0r1-source-v1.yml"
NEW_PATHS = (
    ROOT / "tools/run_exp016_d0r1_source_gate.py",
    ROOT / "tools/verify_exp016_d0r1_source_receipt.py",
    ROOT / "tests/test_experiment016_d0r1_source_gate.py",
    ROOT / "tests/test_experiment016_d0r1_source_controls.py",
    PRETAG,
    TAGGED,
)


def _text(path: Path) -> str:
    payload = path.read_bytes()
    assert payload
    assert not payload.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in payload
    assert b"\0" not in payload
    assert payload.endswith(b"\n")
    text = payload.decode("utf-8")
    assert all(line == line.rstrip() for line in text.splitlines())
    return text


def _shell_array(workflow: str, name: str) -> tuple[str, ...]:
    marker = f"          {name}=(\n"
    start = workflow.index(marker) + len(marker)
    finish = workflow.index("          )\n", start)
    return tuple(line.strip() for line in workflow[start:finish].splitlines())


def _upload_paths(workflow: str) -> tuple[str, ...]:
    marker = "      - name: Always upload the exact eight-file source evidence set\n"
    start = workflow.index(marker)
    path_marker = "          path: |\n"
    begin = workflow.index(path_marker, start) + len(path_marker)
    end = workflow.index("          if-no-files-found: error\n", begin)
    return tuple(line.strip() for line in workflow[begin:end].splitlines())


def test_new_files_are_lf_bom_free_and_without_trailing_whitespace() -> None:
    for path in NEW_PATHS:
        _text(path)


def test_gate_and_verifier_freeze_the_same_fresh_contract_interface() -> None:
    assert GATE.RECEIPT_SCHEMA == VERIFY.RECEIPT_SCHEMA
    assert GATE.CONTRACT_SCHEMA == VERIFY.CONTRACT_SCHEMA
    assert GATE.CONTRACT_PATH == VERIFY.CONTRACT_PATH
    assert GATE.MANIFEST_PATH == VERIFY.MANIFEST_PATH
    assert GATE.PROTOCOL_PATH == VERIFY.PROTOCOL_PATH
    assert GATE.EXPECTED_BRANCH == VERIFY.EXPECTED_BRANCH
    assert GATE.EXPECTED_SOURCE_TAG == VERIFY.EXPECTED_SOURCE_TAG
    assert GATE.EXPECTED_QUALIFICATION_TAG == VERIFY.EXPECTED_QUALIFICATION_TAG
    assert GATE.EXPECTED_COMPATIBILITY_TAG == VERIFY.EXPECTED_COMPATIBILITY_TAG
    assert GATE.COMMIT_B_POLICY == VERIFY.COMMIT_B_POLICY
    assert (
        GATE.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST == VERIFY.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST
    )
    assert GATE.GENERIC_EVIDENCE_PATHS == VERIFY.GENERIC_EVIDENCE_PATHS
    assert GATE.REQUIRED_CONTROL_PATHS == VERIFY.REQUIRED_CONTROL_PATHS
    assert GATE.D0R1_SOURCE_FILES == VERIFY.D0R1_SOURCE_FILES
    assert GATE.D0R1_TEST_FILES == VERIFY.D0R1_TEST_FILES
    assert GATE.RUFF_EXTEND_PER_FILE_IGNORES == VERIFY.RUFF_EXTEND_PER_FILE_IGNORES
    assert GATE.COMMAND_NAMES == VERIFY.COMMAND_NAMES
    assert GATE.COMMAND_NAMES == (
        "ruff-check",
        "ruff-format-check",
        "pytest-collect",
        "pytest",
    )
    assert GATE.PYTEST_MARKER_REGISTRATION == VERIFY.PYTEST_MARKER_REGISTRATION
    assert GATE.PYTEST_MARK_EXPRESSION == VERIFY.PYTEST_MARK_EXPRESSION
    assert GATE.PYTEST_NODEID_SCOPE == VERIFY.PYTEST_NODEID_SCOPE
    assert GATE.EXPECTED_PYTEST_NODEID_COUNT == VERIFY.EXPECTED_PYTEST_NODEID_COUNT
    assert GATE.EXPECTED_PYTEST_NODEIDS_SHA256 == VERIFY.EXPECTED_PYTEST_NODEIDS_SHA256
    assert GATE.EXPECTED_PYTEST_NODEID_COUNT == 844
    assert GATE.EXPECTED_PYTEST_NODEIDS_SHA256 == (
        "5e8559fd28b27593050e9404e19b05d3aa09b6d6b16bf13fee0c17c5d222166a"
    )
    assert GATE.SOURCE_ONLY_AUTHORITY == VERIFY.SOURCE_ONLY_AUTHORITY
    assert set(GATE.SOURCE_ONLY_AUTHORITY.values()) == {False}


def test_ruff_per_file_ignores_are_exact_scoped_and_duplicate_free() -> None:
    expected = (
        (
            "experiments/016_generic_csl_backend/compiler_facts_v2.py",
            ("I001", "RUF007", "PIE810", "B023", "RUF022"),
        ),
        (
            "experiments/016_generic_csl_backend/descriptor_2d_v2/csl_candidate_v1/candidate.py",
            ("I001",),
        ),
        (
            "experiments/016_generic_csl_backend/g1l_contract.py",
            ("I001", "SIM102"),
        ),
        (
            "tools/build_exp016_g1_source_manifest.py",
            ("I001",),
        ),
        (
            "tools/run_exp016_g1l_host_qualification.py",
            ("I001", "UP035", "PYI034", "B009", "UP022", "BLE001"),
        ),
        (
            "tools/verify_exp016_g1l_host_qualification_receipt.py",
            ("I001", "DTZ007", "UP022", "EXE001"),
        ),
    )
    assert GATE.RUFF_EXTEND_PER_FILE_IGNORES == expected
    assert VERIFY.RUFF_EXTEND_PER_FILE_IGNORES == expected
    paths = tuple(path for path, _codes in expected)
    assert len(paths) == len(set(paths)) == 6
    assert set(paths).issubset(GATE.RUFF_FILES)
    assert set(paths).issubset(VERIFY.RUFF_FILES)
    for _path, codes in expected:
        assert codes
        assert len(codes) == len(set(codes))
        assert all(
            code and code == code.strip() and "," not in code and ":" not in code
            for code in codes
        )


def test_a_to_b_closure_is_exactly_six_add_only_paths() -> None:
    assert len(GATE.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST) == 6
    assert set(GATE.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST) == {
        GATE.CONTRACT_PATH,
        GATE.MANIFEST_PATH,
        *GATE.GENERIC_EVIDENCE_PATHS.values(),
    }
    assert GATE.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST == tuple(
        sorted(GATE.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST)
    )
    assert set(GATE.GENERIC_EVIDENCE_PATHS) == {
        "closure_record",
        "receipt",
        "receipt_sidecar",
        "same_host_verification",
    }
    assert all(
        not path.startswith("experiments/")
        and not path.startswith("src/")
        and not path.endswith(".csl")
        and not path.endswith(".py")
        for path in GATE.EXACT_A_TO_B_ADD_ONLY_ALLOWLIST
    )


def test_required_controls_cover_prospective_builders_and_both_stacks() -> None:
    assert GATE.REQUIRED_CONTROL_PATHS == {
        "compat_closure_record_builder": (
            "tools/build_exp016_d0r1_compat_closure_record.py"
        ),
        "compiler_fact_parser": (
            "experiments/016_generic_csl_backend/compiler_facts_v2.py"
        ),
        "contract_builder": "tools/build_exp016_d0r1_contract.py",
        "g1l_collector": "tools/run_exp016_g1l_host_qualification.py",
        "g1l_contract": "experiments/016_generic_csl_backend/g1l_contract.py",
        "g1l_frozen_contract": (
            "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"
        ),
        "g1l_verifier": "tools/verify_exp016_g1l_host_qualification_receipt.py",
        "generic_compatibility_plan": (
            "provenance/d0r1/exp016-d0r1-generic-compat-probe-plan-v1.json"
        ),
        "generic_compatibility_runner": (
            "tools/run_exp016_d0r1_generic_compat_probe.py"
        ),
        "generic_compatibility_verifier": (
            "tools/verify_exp016_d0r1_generic_compat_receipt.py"
        ),
        "outcome_aware_importer": (
            "experiments/016_generic_csl_backend/observe_compile_v3.py"
        ),
        "pretag_workflow": (".github/workflows/exp016-d0r1-source-v1-pretag.yml"),
        "source_gate": "tools/run_exp016_d0r1_source_gate.py",
        "source_manifest_builder": "tools/build_exp016_g1_source_manifest.py",
        "source_receipt_verifier": ("tools/verify_exp016_d0r1_source_receipt.py"),
        "tagged_workflow": ".github/workflows/exp016-d0r1-source-v1.yml",
        "target_contract_module": (
            "experiments/016_generic_csl_backend/d0r1_contract.py"
        ),
        "target_runner": "tools/run_exp016_d0r1_compiler_observation.py",
        "target_verifier": ("tools/verify_exp016_d0r1_compiler_observation_receipt.py"),
        "version_probe": "tools/exp016_cslc_version_probe_v1",
        "worker": "experiments/016_generic_csl_backend/compile_development.py",
    }
    assert "tools/build_exp016_d0r1_contract.py" in GATE.D0R1_SOURCE_FILES
    assert "tools/build_exp016_d0r1_compat_closure_record.py" in GATE.D0R1_SOURCE_FILES
    assert "tests/test_experiment016_d0r1_contract_builder.py" in GATE.D0R1_TEST_FILES
    assert (
        "tests/test_experiment016_d0r1_compat_closure_record_builder.py"
        in GATE.D0R1_TEST_FILES
    )
    assert "tools/run_exp016_d0r1_generic_compat_probe.py" in GATE.RUFF_FILES
    assert "tools/verify_exp016_d0r1_generic_compat_receipt.py" in GATE.RUFF_FILES
    assert "tools/run_exp016_d0r1_compiler_observation.py" in GATE.RUFF_FILES
    assert "tools/verify_exp016_d0r1_compiler_observation_receipt.py" in GATE.RUFF_FILES


def test_every_bound_test_runs_and_every_python_control_is_linted() -> None:
    bound_tests = {
        path for role, path in BUILDER.CONTROL_PATHS.items() if role.endswith("_test")
    }
    selected_bound_tests = set(GATE.D0R1_TEST_FILES).intersection(
        BUILDER.CONTROL_PATHS.values()
    )
    assert selected_bound_tests == bound_tests

    python_controls = {
        path for path in BUILDER.CONTROL_PATHS.values() if path.endswith(".py")
    }
    selected_python_controls = set(GATE.RUFF_FILES).intersection(
        BUILDER.CONTROL_PATHS.values()
    )
    assert selected_python_controls == python_controls

    relevant_legacy_tests = {
        "tests/test_experiment016_compile_audit.py",
        "tests/test_experiment016_compile_development.py",
        "tests/test_experiment016_d0_contract.py",
        "tests/test_experiment016_d0_receipt_verifier.py",
        "tests/test_experiment016_d0_runner.py",
    }
    assert relevant_legacy_tests.issubset(GATE.D0R1_TEST_FILES)


def test_workflows_have_exact_trigger_permission_and_action_boundaries() -> None:
    pretag = _text(PRETAG)
    tagged = _text(TAGGED)
    for workflow in (pretag, tagged):
        assert "workflow_dispatch" not in workflow
        assert "pull_request" not in workflow
        assert "schedule:" not in workflow
        assert "continue-on-error" not in workflow
        assert "cancel-in-progress: false" in workflow
        assert "permissions:\n  actions: read\n  contents: read\n" in workflow
        assert (
            workflow.count("actions/checkout@11d5960a326750d5838078e36cf38b85af677262")
            == 1
        )
        assert (
            workflow.count(
                "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065"
            )
            == 1
        )
        assert (
            workflow.count(
                "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02"
            )
            == 1
        )
        assert "persist-credentials: false" in workflow
        assert "fetch-depth: 0" in workflow
        assert "runs-on: ubuntu-24.04" in workflow
        assert 'python-version: "3.12.3"' in workflow
        assert "--require-hashes" in workflow
        assert "--only-binary=:all:" in workflow
        assert "--no-deps" in workflow
        assert workflow.count("tools/run_exp016_d0r1_source_gate.py") == 1
        assert workflow.count("tools/verify_exp016_d0r1_source_receipt.py") == 1
        assert "tools/run_exp016_d0r1_compiler_observation.py" not in workflow
        assert "tools/run_exp016_d0r1_generic_compat_probe.py" not in workflow
        assert "github.run_attempt == 1" in workflow
        assert "test \"${GITHUB_RUN_ATTEMPT}\" = '1'" in workflow
        assert "git push" not in workflow
        assert "git tag -" not in workflow
        assert "git commit" not in workflow
        assert '"rev-list", "--parents", "-n", "1", "HEAD"' in workflow
        assert '"rev-parse", "HEAD^"' not in workflow
        assert (
            re.search(
                r"(?m)^\s*(cslc|cs_python|csrun|fabric_simulator)\b",
                workflow,
            )
            is None
        )
        assert "apptainer exec" not in workflow.casefold()

    assert (
        "\n  push:\n    branches:\n      - agent/private-d0r1-exp016-source-v1\n"
    ) in pretag
    assert "\n  push:\n    tags:\n      - private-d0r1-exp016-source-v1\n" in tagged
    assert "tags:" not in pretag
    assert "branches:" not in tagged
    assert "github.ref_type == 'branch'" in pretag
    assert "github.ref_type == 'tag'" in tagged
    assert "fail-fast: false" in pretag
    assert "max-parallel: 3" in pretag
    assert (
        "matrix:\n        replica:\n          - 1\n          - 2\n          - 3\n"
        in pretag
    )


def test_workflows_close_exact_eight_file_artifacts() -> None:
    expected_names = (
        "exp016-d0r1-source-v1.receipt.json",
        "exp016-d0r1-source-v1.junit.xml",
        "exp016-d0r1-source-v1.stdout.txt",
        "exp016-d0r1-source-v1.stderr.txt",
        "exp016-d0r1-source-v1.outer-result.json",
        "exp016-d0r1-source-v1.external.sha256",
        "exp016-d0r1-source-host-provenance.txt",
        "exp016-d0r1-source-installed-packages.txt",
    )
    for workflow in (_text(PRETAG), _text(TAGGED)):
        assert 'test "${#evidence_names[@]}" -eq 7' in workflow
        assert 'test "${#digest_names[@]}" -eq 5' in workflow
        assert _shell_array(workflow, "evidence_names") == (
            *expected_names[:5],
            *expected_names[6:],
        )
        assert _shell_array(workflow, "digest_names") == expected_names[:5]
        assert _upload_paths(workflow) == tuple(
            f"${{{{ runner.temp }}}}/${{{{ env.ARTIFACT_NAME }}}}/{name}"
            for name in expected_names
        )


def test_tagged_workflow_closes_three_replicas_and_tag_custody() -> None:
    text = _text(TAGGED)
    assert r"tagger Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr> " in text
    assert 'assert body.endswith(b"\\n")' in text
    assert 'assert body_rows[0] == "WaferQEq Experiment016 D0R1 source v1."' in text
    assert "assert match is not None" in text
    assert "tagger.startswith" not in text
    assert "narrative_rows" not in text
    assert "assert order == required" in text
    assert 'assert fields["designated-replica"] == "1"' in text
    assert "for replica in (1, 2, 3):" in text
    assert 'for field in ("id", "name", "digest", "size-bytes"):' in text
    assert 'assert campaign["total_count"] == 1' in text
    assert 'assert run["run_attempt"] == 1' in text
    assert 'assert run["previous_attempt_url"] is None' in text
    assert 'assert jobs_response["total_count"] == 3' in text
    assert 'assert artifact_response["total_count"] == 3' in text
    assert "assert len(set(ordered_job_ids)) == 3" in text
    assert "if replica == 1:" in text
    assert "designated = artifact" in text
    assert "request.add_unredirected_header(" in text
    assert "zipfile.ZipFile" in text
    assert "pure.parts == (name,)" in text
    assert "file_type in {0, stat.S_IFREG}" in text
    assert "total_uncompressed <= 64 * 1024 * 1024" in text
    assert "assert_missing_ref(" in text
    assert 'repository["qualification_tag"]' in text
    assert 'repository["compatibility_tag"]' in text
    assert '*repository["historical_tags"]' in text
    assert 'assert branch_ref["object"]["sha"] == commit_b' in text
    assert 'assert source_ref["object"]["sha"] == tag_object' in text
    assert 'receipt["repository"]["git_pre"]["commit_b"] == commit_b' in text
    assert 'receipt["repository"]["git_pre"]["tree_b"] == tree_b' in text


def test_gate_and_verifier_independently_require_exactly_one_parent() -> None:
    gate = _text(ROOT / "tools/run_exp016_d0r1_source_gate.py")
    verifier = _text(ROOT / "tools/verify_exp016_d0r1_source_receipt.py")
    for source in (gate, verifier):
        assert '"rev-list",' in source
        assert '"--parents",' in source
        assert '"-n",' in source
        assert '"1",' in source
        assert '"HEAD",' in source
        assert '"rev-parse", "HEAD^"' not in source


def test_verifier_has_no_producer_import_or_forbidden_process_api() -> None:
    tree = ast.parse(
        (ROOT / "tools/verify_exp016_d0r1_source_receipt.py").read_text(
            encoding="utf-8"
        )
    )
    imported: set[str] = set()
    calls: list[ast.Call] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
        elif isinstance(node, ast.Call):
            calls.append(node)
    assert "tools.run_exp016_d0r1_source_gate" not in imported
    assert "tools.run_exp016_d0r1_compiler_observation" not in imported
    assert "tools.run_exp016_d0r1_generic_compat_probe" not in imported
    assert imported.isdisjoint({"requests", "socket", "urllib"})
    subprocess_calls = [
        node
        for node in calls
        if isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "subprocess"
    ]
    assert len(subprocess_calls) == 1
    assert subprocess_calls[0].func.attr == "run"
    assert not any(
        isinstance(node.func, ast.Attribute)
        and node.func.attr in {"Popen", "call", "check_call", "check_output"}
        for node in calls
    )
