from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

import pytest

import tools.ci_artifact_contract as CI_CONTRACT
from tools.ci_artifact_contract import (
    CHO105_ABSENCE_REASON,
    CHO105_RELATIVE_PATH,
    CIContractError,
    GATE_E_ABSENCE_REASON,
    GATE_E_RELATIVE_PATH,
    ISOLATION_UNIT_FALSE_GATES,
    ISOLATION_UNIT_RECEIPT_SCHEMA,
    ISOLATION_UNIT_REQUIRED_PASSES,
    ISOLATION_UNIT_SOURCE_PATHS,
    _copy_source_snapshot,
    _git_source_inventory,
    _make_malformed_artifact,
    _validate_source_relative,
    assert_artifacts_absent,
    build_isolation_unit_receipt,
    check_junit_contract,
    parse_junit,
)


def _write_junit(
    path: Path,
    outcomes: list[tuple[str, str, str]],
) -> Path:
    suites = ET.Element("testsuites")
    suite = ET.SubElement(suites, "testsuite", name="ci-contract")
    for name, outcome, message in outcomes:
        case = ET.SubElement(
            suite,
            "testcase",
            classname="tests.test_ci_contract",
            name=name,
        )
        if outcome != "passed":
            ET.SubElement(case, outcome, message=message)
    ET.ElementTree(suites).write(path, encoding="utf-8", xml_declaration=True)
    return path


def _write_exact_node_junit(
    path: Path,
    nodes: tuple[str, ...],
    *,
    skipped: str | None = None,
) -> Path:
    suites = ET.Element("testsuites")
    suite = ET.SubElement(suites, "testsuite", name="isolation-unit")
    for node in nodes:
        classname, name = node.rsplit("::", 1)
        case = ET.SubElement(
            suite,
            "testcase",
            classname=classname,
            name=name,
        )
        if node == skipped:
            ET.SubElement(case, "skipped", message="silent Linux capability skip")
    ET.ElementTree(suites).write(path, encoding="utf-8", xml_declaration=True)
    return path


def test_source_artifact_slice_contract_binds_counts_and_reasons(
    tmp_path: Path,
) -> None:
    outcomes = [(f"source_pass_{index}", "passed", "") for index in range(8)]
    outcomes.extend(
        (f"cho105_skip_{index}", "skipped", CHO105_ABSENCE_REASON)
        for index in range(17)
    )
    outcomes.extend(
        (f"gate_e_skip_{index}", "skipped", GATE_E_ABSENCE_REASON) for index in range(5)
    )
    report = _write_junit(tmp_path / "source-artifacts.xml", outcomes)
    parsed = check_junit_contract(report, "source-artifact-slice")
    assert parsed.tests == 30
    assert parsed.passed == 8
    assert parsed.skipped == 22

    outcomes[-1] = ("unexpected_skip", "skipped", "unregistered reason")
    _write_junit(report, outcomes)
    with pytest.raises(CIContractError, match="unexpected.*skip reason"):
        check_junit_contract(report, "source-artifact-slice")


def test_symlink_contract_rejects_a_silent_skip(tmp_path: Path) -> None:
    outcomes = [(f"symlink_{index}", "passed", "") for index in range(4)]
    report = _write_junit(tmp_path / "symlink.xml", outcomes)
    check_junit_contract(report, "symlink")

    outcomes[-1] = ("symlink_3", "skipped", "symlinks unavailable")
    _write_junit(report, outcomes)
    with pytest.raises(CIContractError, match="passed|skipped"):
        check_junit_contract(report, "symlink")


def test_experiment016_linux_contract_rejects_a_silent_skip(
    tmp_path: Path,
) -> None:
    outcomes = [("experiment016_posix_custody", "passed", "")]
    report = _write_junit(tmp_path / "experiment016-linux.xml", outcomes)
    parsed = check_junit_contract(report, "experiment016-linux")
    assert parsed.tests == 1
    assert parsed.passed == 1

    outcomes[0] = (
        "experiment016_posix_custody",
        "skipped",
        "POSIX behavior unavailable",
    )
    _write_junit(report, outcomes)
    with pytest.raises(CIContractError, match="skipped"):
        check_junit_contract(report, "experiment016-linux")


def test_experiment016_full_linux_contract_pins_exact_node_set_and_zero_skip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    nodes = (
        "tests.test_experiment016_alpha::test_first",
        "tests.test_experiment016_beta::test_second[param]",
        "tests.test_experiment016_gamma::test_third",
    )
    monkeypatch.setattr(
        CI_CONTRACT,
        "EXPERIMENT016_FULL_LINUX_EXPECTED_TESTS",
        len(nodes),
    )
    monkeypatch.setattr(
        CI_CONTRACT,
        "EXPERIMENT016_FULL_LINUX_PASS_NODE_IDS_SHA256",
        CI_CONTRACT._pass_node_ids_sha256(nodes),
    )
    report = _write_exact_node_junit(
        tmp_path / "experiment016-full-linux.xml",
        nodes,
    )
    parsed = check_junit_contract(report, "experiment016-full-linux")
    assert parsed.tests == len(nodes)
    assert parsed.passed_names == tuple(sorted(nodes))

    mutated = nodes[:-1] + ("tests.test_experiment016_gamma::test_changed",)
    _write_exact_node_junit(report, mutated)
    with pytest.raises(CIContractError, match="exact pass-node digest differs"):
        check_junit_contract(report, "experiment016-full-linux")

    duplicated = nodes[:-1] + (nodes[0],)
    _write_exact_node_junit(report, duplicated)
    with pytest.raises(CIContractError, match="duplicates"):
        check_junit_contract(report, "experiment016-full-linux")

    _write_exact_node_junit(report, nodes, skipped=nodes[-1])
    with pytest.raises(CIContractError, match="passed|skipped"):
        check_junit_contract(report, "experiment016-full-linux")


def test_experiment016_isolation_unit_contract_pins_real_nodes_and_zero_skip(
    tmp_path: Path,
) -> None:
    report = _write_exact_node_junit(
        tmp_path / "experiment016-isolation-unit.xml",
        ISOLATION_UNIT_REQUIRED_PASSES,
    )
    parsed = check_junit_contract(report, "experiment016-isolation-unit")
    assert parsed.tests == len(ISOLATION_UNIT_REQUIRED_PASSES)
    assert parsed.passed_names == tuple(sorted(ISOLATION_UNIT_REQUIRED_PASSES))

    _write_exact_node_junit(report, ISOLATION_UNIT_REQUIRED_PASSES[:-1])
    with pytest.raises(CIContractError, match="required pass nodes.*missing"):
        check_junit_contract(report, "experiment016-isolation-unit")

    _write_exact_node_junit(
        report,
        ISOLATION_UNIT_REQUIRED_PASSES + (ISOLATION_UNIT_REQUIRED_PASSES[0],),
    )
    with pytest.raises(CIContractError, match="duplicate pass nodes"):
        check_junit_contract(report, "experiment016-isolation-unit")

    _write_exact_node_junit(
        report,
        ISOLATION_UNIT_REQUIRED_PASSES,
        skipped=ISOLATION_UNIT_REQUIRED_PASSES[-1],
    )
    with pytest.raises(CIContractError, match="skipped"):
        check_junit_contract(report, "experiment016-isolation-unit")


def test_isolation_unit_receipt_is_canonical_source_only_and_non_authoritative(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "source"
    repository.mkdir()
    for index, relative in enumerate(ISOLATION_UNIT_SOURCE_PATHS):
        source = repository.joinpath(*relative.parts)
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(f"source member {index}\n".encode("ascii"))
    junit = _write_exact_node_junit(
        tmp_path / "experiment016-isolation-unit.xml",
        ISOLATION_UNIT_REQUIRED_PASSES,
    )
    output = tmp_path / "isolation-unit-source-only-receipt.json"
    returned = build_isolation_unit_receipt(
        repository=repository,
        junit=junit,
        output=output,
    )
    payload = output.read_bytes()
    receipt = json.loads(payload)
    assert returned == receipt
    assert payload == (
        json.dumps(
            receipt,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
        + b"\n"
    )
    assert receipt["receipt_schema"] == ISOLATION_UNIT_RECEIPT_SCHEMA
    assert receipt["classification"] == ("non-authoritative-source-only-unit-receipt")
    assert receipt["eligibility_gates"] == {
        gate: False for gate in ISOLATION_UNIT_FALSE_GATES
    }
    assert receipt["binary_payloads"] == {
        "included": False,
        "launcher_binary_identity_recorded": False,
    }
    assert receipt["external_artifacts"] == {
        "canonical_paths_absent": True,
        "payload_bytes_included": False,
    }
    assert [record["path"] for record in receipt["source_files"]] == [
        path.as_posix() for path in ISOLATION_UNIT_SOURCE_PATHS
    ]
    assert receipt["junit"]["required_pass_node_ids"] == list(
        ISOLATION_UNIT_REQUIRED_PASSES
    )
    assert receipt["junit"]["skipped"] == 0

    with pytest.raises(CIContractError, match="cannot create.*receipt"):
        build_isolation_unit_receipt(
            repository=repository,
            junit=junit,
            output=output,
        )


def test_gate_e_malformed_contract_pins_the_only_passing_test(
    tmp_path: Path,
) -> None:
    outcomes = [
        ("test_claim_matrix_binds_exact_sealed_archive", "failure", ""),
        ("test_sealed_campaign_primary_and_scope", "error", ""),
        (
            "test_every_geometry_supports_batched_vs_split_but_not_control",
            "error",
            "",
        ),
        ("test_claim_matrix_does_not_promote_planned_claims", "passed", ""),
        (
            "test_post_run_validator_correction_is_bound_and_non_scientific",
            "error",
            "",
        ),
    ]
    report = _write_junit(tmp_path / "gate-e-malformed.xml", outcomes)
    check_junit_contract(report, "malformed-gate-e")

    outcomes[3] = (
        "test_claim_matrix_does_not_promote_planned_claims",
        "failure",
        "",
    )
    outcomes[0] = ("different_test", "passed", "")
    _write_junit(report, outcomes)
    with pytest.raises(CIContractError, match="sole passing"):
        check_junit_contract(report, "malformed-gate-e")


def test_parse_junit_rejects_no_cases_and_multiple_outcomes(
    tmp_path: Path,
) -> None:
    empty = _write_junit(tmp_path / "empty.xml", [])
    with pytest.raises(CIContractError, match="no test cases"):
        parse_junit(empty)

    suites = ET.Element("testsuites")
    suite = ET.SubElement(suites, "testsuite")
    case = ET.SubElement(suite, "testcase", name="ambiguous")
    ET.SubElement(case, "failure")
    ET.SubElement(case, "error")
    ambiguous = tmp_path / "ambiguous.xml"
    ET.ElementTree(suites).write(ambiguous, encoding="utf-8")
    with pytest.raises(CIContractError, match="multiple terminal outcomes"):
        parse_junit(ambiguous)


@pytest.mark.parametrize(
    "raw",
    (
        "",
        "../outside.py",
        "./inside.py",
        "nested//inside.py",
        "nested/./inside.py",
        "/absolute.py",
        r"nested\inside.py",
    ),
)
def test_source_inventory_paths_require_canonical_posix_spelling(raw: str) -> None:
    with pytest.raises(CIContractError, match="noncanonical"):
        _validate_source_relative(raw)
    assert _validate_source_relative("nested/inside.py").as_posix() == (
        "nested/inside.py"
    )


def test_absence_and_malformed_creation_are_scoped_to_supplied_root(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "source-copy"
    repository.mkdir()
    sentinel = tmp_path / "developer-artifact"
    sentinel.write_bytes(b"must remain unchanged\n")

    assert_artifacts_absent(repository)
    _make_malformed_artifact(
        repository,
        "cho105",
        "wrong-three-file-layout",
    )
    dataset = repository.joinpath(*CHO105_RELATIVE_PATH.parts)
    assert sorted(path.name for path in dataset.iterdir()) == [
        "arrays.npz",
        "manifest.json",
        "source-evidence.npz",
    ]
    assert sentinel.read_bytes() == b"must remain unchanged\n"
    with pytest.raises(CIContractError, match="contains external artifact"):
        assert_artifacts_absent(repository)


def test_git_source_copy_excludes_ignored_artifact_and_rejects_forced_add(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    subprocess.run(
        ["git", "init", "-q"],
        cwd=repository,
        check=True,
        capture_output=True,
    )
    (repository / ".gitignore").write_text(
        "data/generated/\n",
        encoding="ascii",
        newline="\n",
    )
    (repository / "source.txt").write_bytes(b"source closure\n")
    dataset = repository.joinpath(*CHO105_RELATIVE_PATH.parts)
    dataset.mkdir(parents=True)
    payload = dataset / "arrays.npz"
    payload.write_bytes(b"ignored external payload\n")

    inventory = _git_source_inventory(repository)
    assert tuple(path.as_posix() for path in inventory) == (
        ".gitignore",
        "source.txt",
    )
    destination = tmp_path / "source-copy"
    _copy_source_snapshot(repository, destination, inventory)
    assert (destination / "source.txt").read_bytes() == b"source closure\n"
    assert not destination.joinpath(*CHO105_RELATIVE_PATH.parts).exists()

    subprocess.run(
        ["git", "add", "-f", payload.relative_to(repository).as_posix()],
        cwd=repository,
        check=True,
        capture_output=True,
    )
    with pytest.raises(CIContractError, match="external artifact.*Git inventory"):
        _git_source_inventory(repository)


def test_absence_rejects_broken_symlink_where_supported(tmp_path: Path) -> None:
    repository = tmp_path / "source-copy"
    repository.mkdir()
    archive = repository.joinpath(*GATE_E_RELATIVE_PATH.parts)
    archive.parent.mkdir(parents=True)
    missing = tmp_path / "missing-archive"
    try:
        os.symlink(missing, archive)
    except OSError as error:
        pytest.skip(f"filesystem symlink creation unavailable: {error}")
    with pytest.raises(CIContractError, match="symlink"):
        assert_artifacts_absent(repository)
