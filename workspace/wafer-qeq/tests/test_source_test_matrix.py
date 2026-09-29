from __future__ import annotations

from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import pytest

from tools import run_source_test_matrix as matrix


E1_HISTORICAL_SYMLINK_NODE = (
    "tests/test_e1_blind_cohort_amendment_v2.py::"
    "test_content_address_rejects_symlink_parent_escape_where_supported"
)
CURRENT_SYMLINK_NODES = (
    "tests/test_experiment006_m3_geometry_batching.py::"
    "test_compiled_tree_root_symlink_is_rejected",
    "tests/test_experiment006_m3_dual_rhs_batching.py::"
    "test_compiled_file_snapshot_rejects_symlinks",
    "tests/test_lammps_export_conversion.py::"
    "test_evidence_payload_rejects_parent_escape_and_symlink_escape",
)


def test_current_lane_uses_default_collection_and_deterministic_pytest() -> None:
    command = matrix.current_command(selection="all", junit=None)
    assert command[:3] == (sys.executable, "-m", "pytest")
    assert "-p" in command
    assert "no:cacheprovider" in command
    assert "--strict-markers" in command
    assert "-m" not in command[3:]
    assert all("--ignore" not in item for item in command)


@pytest.mark.parametrize(
    ("selection", "expression"),
    (
        ("artifact-required", "artifact_required"),
        ("non-artifact", "not artifact_required"),
    ),
)
def test_current_lane_selection_is_explicit(
    selection: str,
    expression: str,
) -> None:
    command = matrix.current_command(selection=selection, junit=None)
    marker_index = command.index("-m", 3)
    assert command[marker_index + 1] == expression


def test_historical_lane_is_isolated_and_calls_only_overlay_tool(
    tmp_path: Path,
) -> None:
    junit = tmp_path / "historical.xml"
    command = matrix.historical_command(
        selection="all",
        junit=junit,
        timeout_seconds=321,
    )
    assert command[:2] == (sys.executable, "-I")
    assert command[2] == str(matrix.OVERLAY_TOOL)
    assert command[3:5] == ("run-tests", "--selection")
    assert command[5] == "all"
    assert command[-2:] == ("--junit", str(junit))


def test_explicit_nodes_cannot_cross_source_generation_lanes() -> None:
    current = matrix.current_command(
        selection="all",
        junit=None,
        nodes=CURRENT_SYMLINK_NODES,
    )
    assert current[-3:] == CURRENT_SYMLINK_NODES
    historical = matrix.historical_command(
        selection="all",
        junit=None,
        timeout_seconds=321,
        nodes=(E1_HISTORICAL_SYMLINK_NODE,),
    )
    assert historical[-2:] == ("--node", E1_HISTORICAL_SYMLINK_NODE)

    with pytest.raises(matrix.TestMatrixError, match="historical source lane"):
        matrix.current_command(
            selection="all",
            junit=None,
            nodes=(E1_HISTORICAL_SYMLINK_NODE,),
        )
    with pytest.raises(matrix.TestMatrixError, match="current source lane"):
        matrix.historical_command(
            selection="all",
            junit=None,
            timeout_seconds=321,
            nodes=(CURRENT_SYMLINK_NODES[0],),
        )


def test_node_specific_cli_requires_both_source_lanes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    status = matrix.main(["--current-node", CURRENT_SYMLINK_NODES[0]])
    assert status == 2
    assert "require both current and historical nodes" in capsys.readouterr().err


def test_invalid_historical_assignment_fails_before_either_lane_launch(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    launched: list[tuple[str, ...]] = []

    def fake_run(command: tuple[str, ...], timeout_seconds: int) -> tuple[int, float]:
        del timeout_seconds
        launched.append(command)
        return 0, 0.0

    monkeypatch.setattr(matrix, "_run", fake_run)
    status = matrix.main(
        [
            "--current-node",
            CURRENT_SYMLINK_NODES[0],
            "--historical-node",
            CURRENT_SYMLINK_NODES[1],
        ]
    )
    assert status == 2
    assert launched == []
    assert "current source lane" in capsys.readouterr().err


def test_linux_symlink_ci_uses_generation_isolated_matrix() -> None:
    workflow = (matrix.ROOT / ".github" / "workflows" / "python.yml").read_text(
        encoding="utf-8"
    )
    symlink_job = workflow.split("\n  symlink-contract:\n", 1)[1].split(
        "\n  malformed-presence:\n", 1
    )[0]
    assert "python -I tools/run_source_test_matrix.py" in symlink_job
    assert f"--historical-node {E1_HISTORICAL_SYMLINK_NODE}" in symlink_job
    for node in CURRENT_SYMLINK_NODES:
        assert f"--current-node {node}" in symlink_job
    assert "python -m pytest" not in symlink_job
    assert '--combined-junit "${RUNNER_TEMP}/junit-symlink.xml"' in symlink_job


def test_unknown_selection_fails_before_process_launch() -> None:
    with pytest.raises(matrix.TestMatrixError, match="unsupported selection"):
        matrix.current_command(selection="unknown", junit=None)
    with pytest.raises(matrix.TestMatrixError, match="unsupported selection"):
        matrix.historical_command(
            selection="unknown",
            junit=None,
            timeout_seconds=1,
        )


def test_junit_merge_preserves_both_lane_testcases(tmp_path: Path) -> None:
    current = tmp_path / "current.xml"
    historical = tmp_path / "historical.xml"
    output = tmp_path / "combined.xml"
    current.write_text(
        '<testsuites><testsuite name="current">'
        '<testcase classname="c" name="one" />'
        "</testsuite></testsuites>",
        encoding="utf-8",
    )
    historical.write_text(
        '<testsuite name="historical">'
        '<testcase classname="h" name="two"><skipped message="capability" />'
        "</testcase></testsuite>",
        encoding="utf-8",
    )
    matrix.merge_junit(current, historical, output)
    root = ET.parse(output).getroot()
    assert root.tag == "testsuites"
    assert [case.attrib["name"] for case in root.iter("testcase")] == [
        "one",
        "two",
    ]
    assert len(list(root.iter("skipped"))) == 1
    with pytest.raises(matrix.TestMatrixError, match="must not already exist"):
        matrix.merge_junit(current, historical, output)
