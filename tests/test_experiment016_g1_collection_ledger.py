"""Source-only tests for the prospective G1 testcase-ledger collector."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import stat
from types import SimpleNamespace

import pytest


COLLECT = importlib.import_module("tools.collect_exp016_g1_testcase_ledger")
MANIFEST = importlib.import_module("tools.build_exp016_g1_source_manifest")


def _record(classname: str, name: str, nodeid: str) -> dict[str, str]:
    return {
        "schema": COLLECT.LEDGER_ENTRY_SCHEMA,
        "classname": classname,
        "name": name,
        "nodeid": nodeid,
    }


def test_identity_derivation_matches_pytest_xunit2_for_function_class_and_params():
    from _pytest.junitxml import bin_xml_escape, mangle_test_address

    assert COLLECT.MAX_TESTCASE_TEXT_CHARS == 32_768
    cases = {
        "tests/test_alpha.py::test_plain": ("tests.test_alpha", "test_plain"),
        "tests/test_alpha.py::TestGroup::test_member": (
            "tests.test_alpha.TestGroup",
            "test_member",
        ),
        "tests/test_alpha.py::test_param[a::b]": (
            "tests.test_alpha",
            "test_param[a::b]",
        ),
    }
    for nodeid, expected in cases.items():
        assert (
            COLLECT.testcase_identity(
                nodeid,
                mangle=mangle_test_address,
                escape_name=bin_xml_escape,
            )
            == expected
        )

    long_name_prefix = "test_request_utf8_depth_and_size_are_bounded["
    long_name = long_name_prefix + "x" * (16_443 - len(long_name_prefix) - 1) + "]"
    long_nodeid = "tests/test_experiment016_runtime_production.py::" + long_name
    assert len(long_name) == 16_443
    assert len(long_nodeid) == 16_491
    assert COLLECT.testcase_identity(
        long_nodeid,
        mangle=mangle_test_address,
        escape_name=bin_xml_escape,
    ) == ("tests.test_experiment016_runtime_production", long_name)

    boundary_prefix = "tests/test_alpha.py::"
    boundary_nodeid = boundary_prefix + "x" * (
        COLLECT.MAX_TESTCASE_TEXT_CHARS - len(boundary_prefix)
    )
    assert len(boundary_nodeid) == COLLECT.MAX_TESTCASE_TEXT_CHARS
    COLLECT.testcase_identity(
        boundary_nodeid,
        mangle=mangle_test_address,
        escape_name=bin_xml_escape,
    )
    unsafe_nodeids = (
        "",
        "tests/test_alpha.py::test_bad\tvalue",
        "tests/test_alpha.py::test_bad\x7fvalue",
        "tests/test_alpha.py::test_bad\ud800value",
        "x" * (COLLECT.MAX_TESTCASE_TEXT_CHARS + 1),
    )
    for nodeid in unsafe_nodeids:
        with pytest.raises(COLLECT.CollectionError, match="absent or unsafe"):
            COLLECT.testcase_identity(
                nodeid,
                mangle=mangle_test_address,
                escape_name=bin_xml_escape,
            )


def test_ledger_is_canonical_sorted_self_describing_and_digest_bound():
    records = [
        _record("tests.alpha", "test_a", "tests/alpha.py::test_a"),
        _record("tests.beta", "test_b[x]", "tests/beta.py::test_b[x]"),
    ]
    payload = COLLECT.render_ledger(
        records,
        test_files=("tests/alpha.py", "tests/beta.py"),
        deselected_nodes=("tests/alpha.py::test_no_windows",),
        suite_name="exp016-g1-source-v3",
    )
    assert payload.endswith(b"\n")
    assert b"\r" not in payload
    lines = payload.decode("ascii").splitlines()
    header = json.loads(lines[0])
    assert header == {
        "schema": COLLECT.LEDGER_HEADER_SCHEMA,
        "version": 1,
        "collection_mode": "pytest-collect-only-no-test-call-v1",
        "entry_count": 2,
        "tuple_digest_scope": COLLECT.DIGEST_SCOPE,
        "tuple_sha256": COLLECT.testcase_tuple_digest(records),
        "nodeid_digest_scope": COLLECT.NODEID_DIGEST_SCOPE,
        "nodeid_sha256": COLLECT.nodeid_digest(records),
        "pytest_version": COLLECT.EXPECTED_PYTEST,
        "suite_name": "exp016-g1-source-v3",
        "test_files": ["tests/alpha.py", "tests/beta.py"],
        "deselected_nodes": ["tests/alpha.py::test_no_windows"],
        "marker_expression": "not artifact_required",
    }
    assert [json.loads(line) for line in lines[1:]] == records
    assert (
        payload
        == b"\n".join(COLLECT._canonical_json_bytes(json.loads(line)) for line in lines)
        + b"\n"
    )

    boundary_prefix = "tests/alpha.py::"
    boundary_record = _record(
        "c" * COLLECT.MAX_TESTCASE_TEXT_CHARS,
        "n" * COLLECT.MAX_TESTCASE_TEXT_CHARS,
        boundary_prefix
        + "x" * (COLLECT.MAX_TESTCASE_TEXT_CHARS - len(boundary_prefix)),
    )
    COLLECT.render_ledger(
        [boundary_record],
        test_files=("tests/alpha.py",),
        deselected_nodes=(),
        suite_name="g1",
    )
    unsafe_values = (
        "",
        "x" * (COLLECT.MAX_TESTCASE_TEXT_CHARS + 1),
        "bad\x00value",
        "bad\x7fvalue",
        "bad\ud800value",
    )
    for field in ("classname", "name", "nodeid"):
        for value in unsafe_values:
            unsafe_record = _record(
                "tests.alpha",
                "test_a",
                "tests/alpha.py::test_a",
            )
            unsafe_record[field] = value
            with pytest.raises(
                COLLECT.CollectionError,
                match="absent or unsafe",
            ):
                COLLECT.render_ledger(
                    [unsafe_record],
                    test_files=("tests/alpha.py",),
                    deselected_nodes=(),
                    suite_name="g1",
                )


@pytest.mark.parametrize(
    "records",
    (
        [],
        [
            _record("tests.alpha", "test_a", "tests/alpha.py::test_a"),
            _record("tests.alpha", "test_a", "tests/other.py::test_a"),
        ],
        [
            _record("tests.beta", "test_b", "tests/beta.py::test_b"),
            _record("tests.alpha", "test_a", "tests/alpha.py::test_a"),
        ],
    ),
)
def test_empty_duplicate_or_unsorted_ledgers_are_rejected(records):
    with pytest.raises(COLLECT.CollectionError):
        COLLECT.render_ledger(
            records,
            test_files=("tests/alpha.py",),
            deselected_nodes=(),
            suite_name="g1",
        )


def test_collection_argv_is_outcome_free_and_uses_the_runner_selection(
    tmp_path,
    monkeypatch,
):
    from _pytest.config import PytestPluginManager

    runner = SimpleNamespace(
        TEST_FILES=("tests/a.py", "tests/b.py"),
        DESELECTED_NODES=("tests/a.py::test_windows",),
        FIXED_ENVIRONMENT={"PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"},
    )
    workspace = tmp_path / "workspace"
    with monkeypatch.context() as active:
        prefix = (tmp_path / "venv").resolve()
        base_prefix = (tmp_path / "base-python").resolve()
        executable = prefix / "bin" / "python"
        active.setattr(COLLECT.sys, "executable", str(executable))
        active.setattr(COLLECT.sys, "prefix", str(prefix))
        active.setattr(COLLECT.sys, "exec_prefix", str(prefix))
        active.setattr(COLLECT.sys, "base_prefix", str(base_prefix))
        active.setattr(COLLECT.sys, "base_exec_prefix", str(base_prefix))
        active.setattr(COLLECT.os, "environ", {})
        assert COLLECT._active_venv_python() == executable
        owned_root = tmp_path / "owned-environment"
        owned_root.mkdir()
        environment = COLLECT._owned_environment(
            runner,
            workspace,
            owned_root,
        )
        assert environment["PATH"].startswith(f"{executable.parent}:")
        active.setattr(COLLECT.sys, "base_prefix", str(prefix))
        with pytest.raises(COLLECT.CollectionError, match="active virtual environment"):
            COLLECT._active_venv_python()
        active.setattr(COLLECT.sys, "base_prefix", str(base_prefix))
        active.setattr(
            COLLECT.sys,
            "executable",
            str(base_prefix / "bin" / "python3.12"),
        )
        with pytest.raises(COLLECT.CollectionError, match="Python path differs"):
            COLLECT._active_venv_python()

    arguments = COLLECT._collection_args(runner, workspace, tmp_path / "basetemp")
    assert arguments == [
        "-c",
        "/dev/null",
        f"--rootdir={workspace}",
        f"--confcutdir={workspace}",
        "-q",
        "--noconftest",
        "--strict-config",
        "--strict-markers",
        "-p",
        "no:cacheprovider",
        "-m",
        "not artifact_required",
        "-W",
        "error",
        "--color=no",
        "-o",
        "markers=artifact_required: requires an external artifact",
        f"--basetemp={tmp_path / 'basetemp'}",
        "--collect-only",
        "--deselect=tests/a.py::test_windows",
        "tests/a.py",
        "tests/b.py",
    ]
    assert not any(argument.startswith("--junitxml=") for argument in arguments)
    assert COLLECT.RECEIPT_SCHEMA.endswith("collection-receipt.v2")
    assert COLLECT.RECEIPT_VERSION == 2
    assert COLLECT.COLLECTION_PATH_SEMANTICS == (
        "absolute-collection-origin-provenance-with-role-relative-replay-v1"
    )

    plugin = COLLECT._CollectionPlugin(
        mangle=lambda nodeid: ["tests", nodeid],
        escape_name=lambda name: name,
    )
    plugin_manager = PytestPluginManager()
    assert plugin_manager.register(plugin, name="g1-collection-smoke") == (
        "g1-collection-smoke"
    )
    assert plugin_manager.unregister(plugin) is plugin
    assert plugin.test_call_executed is False
    with pytest.raises(COLLECT.CollectionError, match="test call phase"):
        plugin.pytest_runtest_call(None)
    assert plugin.test_call_executed is True


def test_collection_outputs_must_be_external_fresh_paths(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    (workspace / "src").mkdir(parents=True)
    monkeypatch.setattr(COLLECT, "_require_host", lambda: None)
    with pytest.raises(COLLECT.CollectionError, match="outside the workspace"):
        COLLECT.collect_ledger(
            workspace=workspace,
            ledger_path=workspace / "ledger.jsonl",
            receipt_path=tmp_path / "receipt.json",
        )
    with pytest.raises(COLLECT.CollectionError, match="roles or layout"):
        COLLECT.collect_ledger(
            workspace=workspace,
            ledger_path=tmp_path / "ledger.jsonl",
            receipt_path=tmp_path / "receipt.json",
        )


def test_cli_rejection_is_bounded_and_traceback_free(tmp_path, capsys):
    status = COLLECT.main(
        [
            "--workspace",
            str(tmp_path / "absent"),
            "--ledger",
            str(tmp_path / "ledger.jsonl"),
            "--receipt",
            str(tmp_path / "receipt.json"),
        ]
    )
    captured = capsys.readouterr()
    assert status == 2
    assert captured.out == ""
    assert captured.err.startswith("G1 collection rejected: ")
    assert "Traceback" not in captured.err
    assert len(captured.err) <= 540


def test_source_manifest_exactly_rebuilds_workspace_and_excludes_control_cycle(
    tmp_path,
):
    workspace = tmp_path / "workspace"
    (workspace / "src").mkdir(parents=True)
    (workspace / "src" / "alpha.py").write_text("value = 1\n", encoding="utf-8")
    (workspace / "README.md").write_text("source\n", encoding="utf-8")
    (workspace / ".git").mkdir()
    (workspace / ".git" / "config").write_text("ignored\n", encoding="utf-8")
    contract = "provenance/g1/exp016-g1-linux-source-gate-v5.json"
    manifest = "provenance/g1/exp016-g1-source-manifest-v3.jsonl"
    (workspace / contract).parent.mkdir(parents=True)
    (workspace / contract).write_text("excluded contract\n", encoding="utf-8")
    (workspace / manifest).write_text("excluded manifest\n", encoding="utf-8")
    if os.name == "posix":
        (workspace / "README.md").chmod(0o644)
        (workspace / "src" / "alpha.py").chmod(0o644)

    payload, header = MANIFEST.build_manifest_bytes(
        workspace,
        contract_path=contract,
        manifest_path=manifest,
    )
    parsed_header, records = MANIFEST.parse_manifest_bytes(payload)
    assert parsed_header == header
    assert header["schema"] == "waferqeq.exp016.g1-source-manifest.v2"
    assert header["version"] == 2
    assert header["mode_scope"] == MANIFEST.MODE_SCOPE
    assert [record["path"] for record in records] == ["README.md", "src/alpha.py"]
    assert all(record["sha256"] == record["sha256"].lower() for record in records)
    assert {record["mode"] for record in records} == {"100644"}
    assert {
        mode: MANIFEST._git_regular_mode(stat.S_IFREG | mode)
        for mode in (0o600, 0o644, 0o664, 0o666)
    } == {
        0o600: "100644",
        0o644: "100644",
        0o664: "100644",
        0o666: "100644",
    }
    assert {
        mode: MANIFEST._git_regular_mode(stat.S_IFREG | mode)
        for mode in (0o700, 0o744, 0o755, 0o775)
    } == {
        0o700: "100755",
        0o744: "100755",
        0o755: "100755",
        0o775: "100755",
    }
    verification = MANIFEST.verify_workspace(workspace, payload)
    assert verification["entry_count"] == 2
    assert verification["records_sha256"] == header["records_sha256"]

    rows = payload.splitlines()
    original_header = json.loads(rows[0])
    original_records = [json.loads(row) for row in rows[1:]]
    for mode_scope_mutation in ("missing", "wrong"):
        mutated_header = dict(original_header)
        if mode_scope_mutation == "missing":
            del mutated_header["mode_scope"]
        else:
            mutated_header["mode_scope"] = "ambient-full-posix-mode"
        mutated_payload = (
            MANIFEST._canonical_json_bytes(mutated_header)
            + b"\n"
            + b"".join(row + b"\n" for row in rows[1:])
        )
        with pytest.raises(MANIFEST.ManifestError):
            MANIFEST.parse_manifest_bytes(mutated_payload)

    invalid_records = [dict(record) for record in original_records]
    invalid_records[0]["mode"] = "100664"
    invalid_record_rows = [
        MANIFEST._canonical_json_bytes(record) + b"\n" for record in invalid_records
    ]
    invalid_header = dict(original_header)
    invalid_header["records_sha256"] = hashlib.sha256(
        b"".join(invalid_record_rows)
    ).hexdigest()
    invalid_payload = (
        MANIFEST._canonical_json_bytes(invalid_header)
        + b"\n"
        + b"".join(invalid_record_rows)
    )
    with pytest.raises(
        MANIFEST.ManifestError,
        match="file-record value differs",
    ):
        MANIFEST.parse_manifest_bytes(invalid_payload)

    if os.name == "posix":
        (workspace / "README.md").chmod(0o664)
        (workspace / "src" / "alpha.py").chmod(0o600)
        assert MANIFEST.verify_workspace(workspace, payload) == verification
        rebuilt, rebuilt_header = MANIFEST.build_manifest_bytes(
            workspace,
            contract_path=contract,
            manifest_path=manifest,
        )
        assert rebuilt == payload
        assert rebuilt_header == header

        (workspace / "README.md").chmod(0o755)
        with pytest.raises(MANIFEST.ManifestError, match="inventory differs"):
            MANIFEST.verify_workspace(workspace, payload)


@pytest.mark.parametrize(
    "mutation",
    (
        lambda payload: payload.replace(b'"version":2', b'"version":true', 1),
        lambda payload: payload.replace(b'"size_bytes":', b'"size_bytes":-', 1),
        lambda payload: payload.replace(b'"sha256":"', b'"sha256":"A', 1),
        lambda payload: payload.replace(b"\n", b"\r\n", 1),
    ),
)
def test_source_manifest_rejects_noncanonical_or_invalid_mutations(tmp_path, mutation):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "a.txt").write_text("source\n", encoding="utf-8")
    payload, _header = MANIFEST.build_manifest_bytes(
        workspace,
        contract_path="contract.json",
        manifest_path="manifest.jsonl",
    )
    with pytest.raises(MANIFEST.ManifestError):
        MANIFEST.parse_manifest_bytes(mutation(payload))


def test_source_manifest_detects_file_mutation_and_symlink_where_supported(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    source = workspace / "a.txt"
    source.write_text("one\n", encoding="utf-8")
    payload, _header = MANIFEST.build_manifest_bytes(
        workspace,
        contract_path="contract.json",
        manifest_path="manifest.jsonl",
    )
    source.write_text("two\n", encoding="utf-8")
    with pytest.raises(MANIFEST.ManifestError, match="inventory differs"):
        MANIFEST.verify_workspace(workspace, payload)

    target = workspace / "target.txt"
    target.write_text("target\n", encoding="utf-8")
    link = workspace / "link.txt"
    try:
        link.symlink_to(target)
    except OSError as error:
        pytest.skip(f"symlink creation is unavailable: {error}")
    with pytest.raises(MANIFEST.ManifestError, match="symlinks are forbidden"):
        MANIFEST.build_manifest_bytes(
            workspace,
            contract_path="contract.json",
            manifest_path="manifest.jsonl",
        )
