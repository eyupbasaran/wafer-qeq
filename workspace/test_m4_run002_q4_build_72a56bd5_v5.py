from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE / "wafer-qeq-m4"
BUILDER = HERE / "m4-run002-q4-build-72a56bd5-v5.py"
G6 = "72a56bd5a3769204818ae01c756d0da516e59c04"
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()
ATTEMPT002_STDOUT_SHA256 = (
    "567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3"
)
ATTEMPT003_STDOUT_SHA256 = (
    "39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1"
)


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


@pytest.fixture(scope="module")
def builder() -> ModuleType:
    return _load(BUILDER, "_q4_builder_v5_test")


def test_frozen_attempt004_constants(builder: ModuleType) -> None:
    assert builder.GOVERNANCE_COMMIT == G6
    assert builder.G5_COMMIT == "98b8805bd69ecd588287b9cb98d563383a1f245a"
    assert builder.GATE_BYTES == 74966
    assert (
        builder.GATE_SHA256
        == "b2796a1a5c5808013932b13076ddc9ebdf13ab79a1139fe37581291dd4631a6c"
    )
    assert builder.WRAPPER_BYTES == 80912
    assert (
        builder.WRAPPER_SHA256
        == "d126d606ca6cce450004de20cd9a27f0af04d1cdff9eab53c3dbfc844443fb20"
    )
    assert builder.BUILDER_NAME == BUILDER.name
    assert builder.REPOSITORY_ROOT_PATH.as_posix() == (
        "/home/ubuntu/wafer-qeq-m4-g6-72a56bd5-q4-attempt-004"
    )
    assert builder.EVIDENCE_RELATIVE.as_posix() == (
        "results/m4-run002-q4-preactivation-72a56bd5-attempt-004"
    )
    assert builder.OUTPUT_RELATIVE.as_posix() == (
        "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v3.json"
    )
    assert builder.UNBOUND_CONTROL_PATH.as_posix() == (
        "/home/ubuntu/waferqeq-q4-unbound-control-72a56bd5-attempt-004.txt"
    )


def test_exact_dual_replay_bytes_and_gate_values(builder: ModuleType) -> None:
    gate, _ = builder.load_gate(REPO)
    for expected, size, digest, gate_expected in (
        (
            builder.EXPECTED_Q4_ATTEMPT002_FAILURE_VERIFICATION,
            506,
            ATTEMPT002_STDOUT_SHA256,
            gate.EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY,
        ),
        (
            builder.EXPECTED_Q4_ATTEMPT003_FAILURE_VERIFICATION,
            586,
            ATTEMPT003_STDOUT_SHA256,
            gate.EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY,
        ),
    ):
        stdout = b"RESULT_JSON=" + builder.canonical(expected)
        assert len(stdout) == size
        assert hashlib.sha256(stdout).hexdigest() == digest
        assert gate._typed_equal(expected, gate_expected)


def test_g6_eleven_path_ledger_literal_is_exact() -> None:
    tree = ast.parse(BUILDER.read_text(encoding="utf-8"))
    function = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "validate_diff_ledgers"
    )
    assignment = next(
        node
        for node in function.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "g6_entries"
            for target in node.targets
        )
    )
    assert ast.literal_eval(assignment.value) == (
        (
            "A",
            (
                "experiments/006_cho105_sparse_wse/"
                "M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_2026-08-17.md"
            ),
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        ),
        (
            "A",
            (
                "provenance/m4/"
                "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
            ),
        ),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        (
            "A",
            "tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py",
        ),
        (
            "M",
            "tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py",
        ),
        (
            "A",
            "tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py",
        ),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
        (
            "A",
            "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
        ),
        (
            "A",
            (
                "tools/"
                "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
            ),
        ),
    )


def test_builder_has_no_external_execution_or_destructive_api() -> None:
    tree = ast.parse(BUILDER.read_text(encoding="utf-8"))
    imported = {
        alias.name.split(".", 1)[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported |= {
        (node.module or "").split(".", 1)[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }
    assert imported.isdisjoint(
        {"subprocess", "socket", "urllib", "http", "requests", "ctypes"}
    )
    forbidden_attributes = {
        "unlink",
        "remove",
        "removedirs",
        "rmdir",
        "rmtree",
        "rename",
        "renames",
        "system",
        "popen",
        "spawn",
    }
    used = {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert used.isdisjoint(forbidden_attributes)
    write_new = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "write_new"
    )
    assert any(
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "os"
        and node.attr == "O_EXCL"
        for node in ast.walk(write_new)
    )
    assert (
        sum(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "compile"
            for node in ast.walk(tree)
        )
        == 1
    )
    assert (
        sum(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "exec"
            for node in ast.walk(tree)
        )
        == 1
    )


def _isolated_code(body: str) -> str:
    return (
        "import importlib.util,sys;"
        f"p={str(BUILDER)!r};"
        "s=importlib.util.spec_from_file_location('_isolated_builder',p);"
        "m=importlib.util.module_from_spec(s);"
        "sys.modules[s.name]=m;"
        "s.loader.exec_module(m);" + body
    )


def test_exact_isolation_accepts_ambient_pythonpath_without_scrubbing() -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(HERE / "hostile-never-import")
    code = _isolated_code(
        "import os;"
        "before=os.environ['PYTHONPATH'];"
        "m.require_isolated_python();"
        "assert os.environ['PYTHONPATH']==before;"
        "assert before not in sys.path"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("flags", [("-I",), ("-B",)])
def test_partial_isolation_is_rejected_even_if_mutable_state_is_spoofed(
    flags: tuple[str, ...],
) -> None:
    code = _isolated_code(
        "sys.dont_write_bytecode=True;"
        "caught=False;"
        "\ntry:m.require_isolated_python()"
        "\nexcept m.Q4Error:caught=True"
        "\nassert caught"
    )
    result = subprocess.run(
        [sys.executable, *flags, "-c", code],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_o_excl_collision_preserves_existing_bytes(
    builder: ModuleType, tmp_path: Path
) -> None:
    target = tmp_path / "qualification.json"
    target.write_bytes(b"preserve-me")
    before = target.read_bytes()
    with pytest.raises(FileExistsError):
        builder.write_new(target, b"replacement\n", "Q4 record")
    assert target.read_bytes() == before


def test_strict_json_and_exact_stdout_fail_closed(builder: ModuleType) -> None:
    with pytest.raises(builder.Q4Error):
        builder.strict_json_bytes(b'{"x":1,"x":2}', "duplicate")
    with pytest.raises(builder.Q4Error):
        builder.strict_json_bytes(b'{"x":NaN}', "nan")
    result = {"status": "ok"}
    snap = builder.Snapshot(
        path=Path("stdout"),
        data=b"prefix\nRESULT_JSON=" + builder.canonical(result),
        sha256="0" * 64,
        size=0,
        mode=0,
        device=0,
        inode=0,
        mtime_ns=0,
        ctime_ns=0,
    )
    with pytest.raises(builder.Q4Error):
        builder.require_exact_result_stdout(snap, result, "replay")


def test_junit_exactly_389_and_adversarial_mutations(builder: ModuleType) -> None:
    def junit(count: int, failure: bool = False) -> object:
        cases = ["<testcase/>" for _ in range(count)]
        if failure:
            cases[-1] = "<testcase><failure/></testcase>"
        data = ("<testsuite>" + "".join(cases) + "</testsuite>").encode()
        return builder.Snapshot(
            path=Path("focused-tests.junit.xml"),
            data=data,
            sha256=hashlib.sha256(data).hexdigest(),
            size=len(data),
            mode=0o600,
            device=0,
            inode=0,
            mtime_ns=0,
            ctime_ns=0,
        )

    assert builder.junit_totals(junit(389)) == {
        "count": 389,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
    }
    with pytest.raises(builder.Q4Error):
        builder.junit_totals(junit(388))
    with pytest.raises(builder.Q4Error):
        builder.junit_totals(junit(389, failure=True))


def test_dual_launcher_logs_are_each_authenticated(builder: ModuleType) -> None:
    def snap(data: bytes) -> object:
        return builder.Snapshot(
            path=Path("evidence"),
            data=data,
            sha256=hashlib.sha256(data).hexdigest(),
            size=len(data),
            mode=0o600,
            device=0,
            inode=0,
            mtime_ns=0,
            ctime_ns=0,
        )

    ev: dict[str, object] = {}
    bases = (
        "bash-syntax",
        "pytest",
        "junit-verify",
        "failure-replay",
        "q4-attempt002-failure-replay",
        "q4-attempt003-failure-replay",
        "host-only",
        "inactive-gate",
        "mount-probe",
    )
    for base in bases:
        stderr = b"inactive" if base == "inactive-gate" else b""
        ev[f"logs/{base}.stdout"] = snap(b"")
        ev[f"logs/{base}.stderr"] = snap(stderr)
        ev[f"logs/{base}.exit-status"] = snap(
            b"1\n" if base == "inactive-gate" else b"0\n"
        )
        if base != "bash-syntax":
            ev[f"logs/{base}.launcher-stderr"] = snap(builder.LAUNCHER_PREFIX + stderr)
    ev["logs/q4-builder.stdout"] = snap(b"")
    ev["logs/q4-builder.stderr"] = snap(b"")
    ev["logs/q4-builder.launcher-stderr"] = snap(builder.LAUNCHER_PREFIX)
    builder.validate_launch_logs(ev)

    bad = dict(ev)
    bad["logs/q4-attempt003-failure-replay.launcher-stderr"] = snap(b"tampered")
    with pytest.raises(builder.Q4Error):
        builder.validate_launch_logs(bad)


def test_real_g6_source_bindings_and_q4_v3_gate_round_trip(
    builder: ModuleType,
) -> None:
    gate, gate_snap = builder.load_gate(REPO)
    inputs, src = builder.source_inputs(REPO, gate, gate_snap)
    assert set(inputs) == {
        "amendment_3",
        "inactive_amendment_3_receipt",
        "amendment_2_receipt",
        "run001_failure_closure",
        "run001_archive_manifest",
        "external_run001_archive",
        "gate_e_archive",
        "run001_failure_verifier",
        "governance_tests",
        "repaired_pe",
        "activation_gate",
        "wrapper",
        "container_bind_repair_addendum",
        "q3_attempt001_failure_closure",
        "q4_attempt002_failure_closure",
        "q4_attempt002_failure_verifier_v1",
        "q4_attempt002_failure_verifier_v2",
        "q4_attempt003_failure_closure",
        "q4_attempt003_failure_verifier",
        "mount_denial_semantics_erratum",
        "python_isolation_semantics_erratum",
        "dataset",
    }
    fixture_module = _load(
        REPO / "tests/test_experiment006_m4_run002_activation_gate.py",
        "_tracked_gate_fixture_for_builder",
    )
    fixture = fixture_module._preactivation(
        REPO / gate.AMENDMENT_3_RELATIVE,
        REPO / gate.AMENDMENT_2_RECEIPT_RELATIVE,
        REPO / gate.FAILURE_CLOSURE_RELATIVE,
        REPO / gate.ARCHIVE_MANIFEST_RELATIVE,
        REPO / gate.REPAIRED_PE_RELATIVE,
        REPO / gate.CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE,
        REPO / gate.Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE,
        REPO / gate.Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE,
        REPO / gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE,
        REPO / gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE,
        REPO / gate.Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE,
        REPO / gate.Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE,
        REPO / gate.MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE,
        REPO / gate.PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
    )
    qualification = fixture["qualification"]
    ledger = {
        "tests": qualification["tests"],
        "junit_sha256": qualification["junit_sha256"],
        "failure_replay": qualification["run001_failure_closure_replay"],
        "q4_attempt002_failure_closure_replay": qualification[
            "q4_attempt002_failure_closure_replay"
        ],
        "q4_attempt003_failure_closure_replay": qualification[
            "q4_attempt003_failure_closure_replay"
        ],
        "inactive": qualification["inactive_activation_gate"],
        "host_oracle": qualification["host_oracle"],
        "host_sha256": qualification["host_only_sha256"],
        "census": {
            "pre": qualification["live_process_census"]["pre"],
            "post": qualification["live_process_census"]["post"],
        },
        "container_bind_contract": qualification["container_bind_contract"],
    }
    state = qualification["one_shot_state"]
    record = builder.record_value(
        gate,
        "2026-08-17T12:34:56Z",
        inputs,
        ledger,
        state,
    )
    rendered = builder.canonical(record)
    output = REPO / builder.OUTPUT_RELATIVE
    builder.validate_candidate(gate, record, rendered, output, src)

    tampered = copy.deepcopy(record)
    tampered["qualification"]["q4_attempt003_failure_closure_replay"][
        "stdout_bytes"
    ] = 585
    with pytest.raises(builder.Q4Error):
        builder.validate_candidate(
            gate,
            tampered,
            builder.canonical(tampered),
            output,
            src,
        )


def test_cli_surface_remains_exact_v4_compatible(builder: ModuleType) -> None:
    probe = builder.parse_args(
        [
            "probe",
            "--repo-root",
            "/root",
            "--evidence-root",
            "/evidence",
            "--external-archive",
            "/archive",
            "--run001-claim",
            "/claim",
            "--sdk-directory",
            "/sdk",
            "--unbound-control",
            "/unbound",
            "--governance-commit",
            G6,
        ]
    )
    assert set(vars(probe)) == {
        "mode",
        "repo_root",
        "evidence_root",
        "external_archive",
        "run001_claim",
        "sdk_directory",
        "unbound_control",
        "governance_commit",
    }
    build = builder.parse_args(
        [
            "build",
            "--repo-root",
            "/root",
            "--evidence-root",
            "/evidence",
            "--output",
            str(builder.OUTPUT_RELATIVE),
            "--governance-commit",
            G6,
        ]
    )
    assert set(vars(build)) == {
        "mode",
        "repo_root",
        "evidence_root",
        "output",
        "governance_commit",
    }
