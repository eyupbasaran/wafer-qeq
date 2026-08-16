from __future__ import annotations

from pathlib import Path
import re


REPO = Path(__file__).resolve().parents[1]
WRAPPER = (
    REPO / "experiments" / "006_cho105_sparse_wse" / "commands_m4_sparse_multicast.sh"
)
SOURCE = WRAPPER.read_text(encoding="utf-8")


def test_wrapper_compiles_exactly_one_authoritative_v2_image() -> None:
    assert SOURCE.count("compile_argv=(") == 1
    assert SOURCE.count('\n  "${compile_argv[@]}"\n') == 1
    compile_sources = re.findall(
        r"^\s+\./experiments/006_cho105_sparse_wse/(layout_[^\s]+\.csl)$",
        SOURCE,
        flags=re.MULTILINE,
    )
    assert compile_sources == ["layout_m4_sparse_multicast_v2.csl"]
    assert "pe_m4_sparse_multicast_v2.csl" in SOURCE
    for forbidden_candidate in (
        "layout_m4_sparse_multicast.csl",
        "pe_m4_sparse_multicast.csl",
    ):
        assert forbidden_candidate not in SOURCE


def test_qualification_precedes_manifest_and_retained_timing() -> None:
    markers = (
        "run_qualification_arm packed_exact",
        "run_qualification_arm packed_sparse",
        '  "verify-qualification" \\\n',
        'PRE_RUN_MANIFEST_PATH="${campaign_root}/logs/PRE_RUN_ARTIFACTS.sha256"',
        "# Frozen four-process order: P, S, S, P.",
        '  "aggregate-retained" \\\n',
        '  "verify-retained" \\\n',
        "find . -type f ! -path './ARTIFACTS.sha256' -print0",
    )
    positions = [SOURCE.index(marker) for marker in markers]
    assert positions == sorted(positions)
    assert "--aggregate-qualification" in SOURCE
    assert "--verify-qualification-result" in SOURCE


def test_retained_order_and_runtime_roots_are_fresh_and_distinct() -> None:
    retained_calls = re.findall(
        r"^run_retained_arm (\S+) (\S+) ([1-4])$",
        SOURCE,
        flags=re.MULTILINE,
    )
    assert retained_calls == [
        ("pair-a-packed-exact", "packed_exact", "1"),
        ("pair-a-packed-sparse", "packed_sparse", "2"),
        ("pair-b-packed-sparse", "packed_sparse", "3"),
        ("pair-b-packed-exact", "packed_exact", "4"),
    ]
    assert "for slug in packed-exact packed-sparse; do" in SOURCE
    assert 'mkdir -- "${campaign_root}/qualification/${slug}/runtime"' in SOURCE
    assert '--runtime-dir "${arm_root}/runtime"' in SOURCE
    assert '[[ ! -e "${invocation_root}" && ! -L "${invocation_root}" ]]' in SOURCE
    assert '[[ -z "$(find "${invocation_root}" -mindepth 1 -print -quit)" ]]' in SOURCE
    assert 'mkdir -- "${invocation_root}/runtime"' in SOURCE
    assert '--runtime-dir "${invocation_root}/runtime"' in SOURCE
    assert "if any(runtime_dir.iterdir()):" in SOURCE


def test_aggregate_byte_verification_and_final_manifest_are_fail_closed() -> None:
    assert re.search(r"^\s+--aggregate \\$", SOURCE, flags=re.MULTILINE)
    assert '--verify-result "${campaign_root}/result.json"' in SOURCE
    assert '--output "${campaign_root}/verification.json"' in SOURCE
    assert "find . -type f ! -path './ARTIFACTS.sha256' -print0" in SOURCE
    assert "sha256sum --check --strict ARTIFACTS.sha256" in SOURCE
    assert 'chmod a-w -- "${campaign_root}/ARTIFACTS.sha256"' in SOURCE


def test_compile_audit_is_independent_and_precedes_materialization() -> None:
    markers = (
        "printf '%s\\0' \"${compile_argv[@]}\"",
        'emit_compiled_tree_manifest > "${before_materialization_manifest}"',
        '  "compile-audit" \\\n',
        '  "materialize-initial" \\\n',
    )
    positions = [SOURCE.index(marker) for marker in markers]
    assert positions == sorted(positions)
    assert '--compiled-tree "${out_path}"' in SOURCE
    assert '--compiler "${CSLC}"' in SOURCE
    assert '--sdk-artifact "${SDK_ARTIFACT_PATH}"' in SOURCE
    assert '--expected-sdk-sha256 "${EXPECTED_SDK_ARTIFACT_SHA256}"' in SOURCE
    assert '--source-manifest "${SOURCE_MANIFEST_PATH}"' in SOURCE
    assert '--output "${campaign_root}/records/m4-compiled-v2-audit.json"' in SOURCE
    assert "experiments/016_generic_csl_backend/compiler_facts_v2.py" in SOURCE
    assert "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py" in SOURCE


def test_pre_compile_source_manifest_is_complete_and_checked_at_all_gates() -> None:
    manifest_function_start = SOURCE.index("emit_pre_compile_source_manifest() {")
    manifest_function_end = SOURCE.index(
        "\n}\n\nverify_pre_compile_source_manifest() {",
        manifest_function_start,
    )
    manifest_function = SOURCE[manifest_function_start:manifest_function_end]
    for required in (
        "printf '%s\\0' \"${pre_run_sources[@]}\"",
        "find experiments/006_cho105_sparse_wse/third_party -type f -print0",
        "find src/waferqeq -type f -print0",
        "find tests -type f -print0",
        '"${dataset_path}/manifest.json"',
        '"${dataset_path}/arrays.npz"',
        '"${dataset_path}/source-evidence.npz"',
        '"${SDK_ARTIFACT_PATH}"',
        '"${CS_PYTHON}"',
        '"${CSLC}"',
        '"${SDK_DEBUG_SHELL}"',
        "sort -zu | xargs -0 -r sha256sum --",
    ):
        assert required in manifest_function

    assert 'sha256sum --check --strict "${SOURCE_MANIFEST_PATH}"' in SOURCE
    assert (
        'cmp -s -- <(emit_pre_compile_source_manifest) "${SOURCE_MANIFEST_PATH}"'
        in SOURCE
    )
    initial_emit = SOURCE.index(
        'emit_pre_compile_source_manifest > "${SOURCE_MANIFEST_PATH}"'
    )
    initial_check = SOURCE.index(
        'verify_pre_compile_source_manifest "initial"', initial_emit
    )
    focused_tests = SOURCE.index('  "focused-tests" \\\n', initial_check)
    host_record = SOURCE.index('  "host-record" \\\n', focused_tests)
    before_compile = SOURCE.index(
        'verify_pre_compile_source_manifest "before-compile"', host_record
    )
    compile_step = SOURCE.index('  "compile" \\\n', before_compile)
    compile_audit = SOURCE.index('  "compile-audit" \\\n', compile_step)
    after_compile_audit = SOURCE.index(
        'verify_pre_compile_source_manifest "after-compile-audit"', compile_audit
    )
    before_qualification = SOURCE.index(
        'verify_pre_compile_source_manifest "before-qualification"',
        after_compile_audit,
    )
    qualification = SOURCE.index(
        "run_qualification_arm packed_exact", before_qualification
    )
    verify_qualification = SOURCE.index('  "verify-qualification" \\\n', qualification)
    after_qualification = SOURCE.index(
        'verify_pre_compile_source_manifest "after-qualification"',
        verify_qualification,
    )
    before_pre_run_freeze = SOURCE.index(
        'verify_pre_compile_source_manifest "before-pre-run-freeze"',
        after_qualification,
    )
    pre_run_freeze = SOURCE.index(
        'PRE_RUN_MANIFEST_PATH="${campaign_root}/logs/PRE_RUN_ARTIFACTS.sha256"',
        before_pre_run_freeze,
    )
    positions = (
        initial_emit,
        initial_check,
        focused_tests,
        host_record,
        before_compile,
        compile_step,
        compile_audit,
        after_compile_audit,
        before_qualification,
        qualification,
        verify_qualification,
        after_qualification,
        before_pre_run_freeze,
        pre_run_freeze,
    )
    assert list(positions) == sorted(positions)


def test_dataset_and_focused_tests_are_exact_and_zero_skip() -> None:
    assert '[[ -z "${DATASET_DIR+x}" ]]' in SOURCE
    assert "DATASET_DIR overrides are forbidden" in SOURCE
    assert (
        'dataset_candidate="${repo_root}/data/generated/lammps-reaxff-cho105-exact-v1"'
    ) in SOURCE
    assert (
        'DATASET_MANIFEST_SHA256="2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"'
        in SOURCE
    )
    assert (
        'DATASET_ARRAYS_SHA256="1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"'
        in SOURCE
    )
    assert (
        'DATASET_SOURCE_EVIDENCE_SHA256="9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"'
        in SOURCE
    )
    assert '--junitxml="${campaign_root}/records/focused-tests.junit.xml"' in SOURCE
    assert '--verify-junit "${campaign_root}/records/focused-tests.junit.xml"' in SOURCE
    shared_parser_test = "tests/test_experiment016_compiler_facts_v2.py"
    first_m4_test = "tests/test_experiment006_m4_sparse_multicast.py"
    assert SOURCE.count(shared_parser_test) == 2
    assert SOURCE.index(shared_parser_test) < SOURCE.index(first_m4_test)
    focused_command = SOURCE[SOURCE.index('  "focused-tests" \\\n') :]
    assert focused_command.index(shared_parser_test) < focused_command.index(
        first_m4_test
    )
    assert "tests/test_experiment006_m4_compile_audit.py" in SOURCE
