from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT / "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py"
)
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_m4_q4_attempt002_failure_closure", MODULE_PATH
)
assert SPEC is not None and SPEC.loader is not None
VERIFIER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VERIFIER
SPEC.loader.exec_module(VERIFIER)

CLOSURE = ROOT / VERIFIER.CLOSURE_RELATIVE
V2_MODULE_PATH = (
    ROOT / "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
)
V2_MODULE_BYTES = 6400
V2_MODULE_SHA256 = "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e"
V2_SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_m4_q4_attempt002_failure_closure_v2", V2_MODULE_PATH
)
assert V2_SPEC is not None and V2_SPEC.loader is not None
VERIFIER_V2 = importlib.util.module_from_spec(V2_SPEC)
sys.modules[V2_SPEC.name] = VERIFIER_V2
V2_SPEC.loader.exec_module(VERIFIER_V2)


def _live() -> dict[str, object]:
    return VERIFIER.load_closure(CLOSURE)


def _mutate(
    record: dict[str, object], path: tuple[str | int, ...], replacement: object
) -> None:
    current: object = record
    for component in path[:-1]:
        current = current[component]  # type: ignore[index]
    current[path[-1]] = replacement  # type: ignore[index]


def test_closure_bytes_are_exact_canonical_and_non_authorizing() -> None:
    raw = VERIFIER._stable_read(CLOSURE)
    assert len(raw) == VERIFIER.EXPECTED_BYTES == 26816
    assert hashlib.sha256(raw).hexdigest() == VERIFIER.EXPECTED_SHA256
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n")
    assert b"\r" not in raw
    record = _live()
    assert raw == (
        json.dumps(record, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("ascii")
    assert record["status"] == ("consumed-terminal-compiler-free-mount-probe-failure")
    assert record["authority"]
    assert not any(record["authority"].values())  # type: ignore[union-attr]


def test_exact_terminal_failure_and_mountinfo_inference_are_bound() -> None:
    record = _live()
    failure = record["failure"]
    assert failure["failure_class"] == "controlled-errno-contract-mismatch"
    assert failure["stage"] == ("mount-probe-external-archive-write-open-errno-check")
    assert failure["errno_contract"] == {
        "external_archive_write_open_succeeded": False,
        "external_archive_write_performed": False,
        "frozen_expected_errno_name": "EROFS",
        "frozen_expected_errno_number": 30,
        "observed_errno_name": "EACCES",
        "observed_errno_number": 13,
        "write_rejection_observed": True,
    }
    mountinfo = failure["mountinfo_contract"]
    assert mountinfo["raw_mountinfo_record_retained"] is False
    assert mountinfo["control_flow_reached_write_open_after_mountinfo_checks"] is True
    assert {
        "external_archive": mountinfo["external_archive_mount_mode"],
        "repository_root": mountinfo["repository_root_mount_mode"],
        "run001_claim": mountinfo["run001_claim_mount_mode"],
        "sdk_directory": mountinfo["sdk_directory_mount_mode"],
    } == {
        "external_archive": "ro",
        "repository_root": "rw",
        "run001_claim": "ro",
        "sdk_directory": "ro",
    }
    assert "not a retained raw mountinfo record" in mountinfo["source"]


def test_retained_log_text_and_pre_census_identities_recompute() -> None:
    record = _live()
    terminal = record["failure"]["terminal_logs"]
    stderr = terminal["program_stderr"]
    stderr_bytes = stderr["content_utf8"].encode("utf-8")
    assert len(stderr_bytes) == stderr["bytes"] == 67
    assert hashlib.sha256(stderr_bytes).hexdigest() == stderr["sha256"]
    assert terminal["program_stdout"] == {
        "bytes": 0,
        "content_utf8": "",
        "mode": "0600",
        "path": "logs/mount-probe.stdout",
        "sha256": VERIFIER.EMPTY_SHA256,
    }
    inventory = {
        item["name"]: item for item in record["retained_state"]["evidence"]["inventory"]
    }
    pre = inventory["records/process-census-pre.json"]
    pre_bytes = pre["content_utf8"].encode("utf-8")
    assert len(pre_bytes) == pre["bytes"] == 267
    assert hashlib.sha256(pre_bytes).hexdigest() == pre["sha256"]
    assert json.loads(pre_bytes)["relevant_process_count"] == 0


def test_complete_remote_inventory_and_absence_boundary_are_exact() -> None:
    record = _live()
    retained = record["retained_state"]
    evidence = retained["evidence"]
    scratch = retained["scratch"]
    assert evidence["inventory_complete"] is True
    assert len(evidence["inventory"]) == 19
    assert scratch["inventory_complete"] is True
    assert len(scratch["inventory"]) == 7
    assert retained["root"]["git"] == {
        "head": VERIFIER.EXPECTED_GOVERNANCE_COMMIT,
        "origin": "https://github.com/eyupbasaran/wafer-qeq.git",
        "post_failure_audit_clean_porcelain_v1": True,
        "symbolic_head": "refs/heads/agent/m4-sparse-multicast-v2",
        "tree": VERIFIER.EXPECTED_SOURCE_TREE,
    }
    absence_paths = [item["path"] for item in retained["absence_observations"]]
    assert absence_paths == VERIFIER.EXPECTED_ABSENT_PATHS
    assert all(
        item == {"exists": False, "path": item["path"], "symlink": False}
        for item in retained["absence_observations"]
    )


def test_post_failure_and_prelaunch_custody_scopes_do_not_conflate() -> None:
    inputs = _live()["frozen_inputs"]
    assert inputs["package"]["inventory_complete"] is True
    assert len(inputs["post_failure_reverified"]["copied_inputs"]) == 4
    assert inputs["post_failure_reverified"]["staged_builder"]["sha256"] == (
        "c03096e53b5d5ba47fdde74793b6c98b413dff6829b3508e74c4b982f0b57665"
    )
    prelaunch = inputs["prelaunch_authenticated_not_post_failure_reverified"]
    assert set(prelaunch) == {
        "builder_source",
        "bundle",
        "external_run001_archive",
        "run001_claim",
        "sdk",
    }
    assert "not re-statted by the post-failure audit" in inputs["scope_note"]


def test_downstream_and_prohibited_execution_classes_are_false() -> None:
    record = _live()
    stages = record["stage_accounting"]
    assert stages["qualification_stages_completed"] is False
    assert stages["never_reached_callsites"] == [
        "pytest-277-focused-tests",
        "JUnit-verification",
        "run001-failure-replay",
        "host-only-oracle",
        "inactive-activation-gate-check",
        "host-parity-record",
        "post-process-census",
        "Q4-record-builder",
    ]
    execution = stages["execution_classes"]
    assert execution["cs_python_mount_probe_launcher"] is True
    assert execution["apptainer_mount_probe_container"] is True
    for name in (
        "cerebras_runtime",
        "compiler",
        "fabric_simulator",
        "focused_pytest",
        "host_only_oracle",
        "inactive_activation_gate",
        "junit_verification",
        "physical_wse3",
        "q4_record_builder",
        "retained_timing",
        "run001_failure_replay",
        "run002_claim_creation",
        "run002_wrapper",
    ):
        assert execution[name] is False


def test_offline_verification_result_is_exact() -> None:
    expected = {
        "bytes": 26816,
        "failure_class": "controlled-errno-contract-mismatch",
        "governance_commit": VERIFIER.EXPECTED_GOVERNANCE_COMMIT,
        "mount_probe_exit_status": 1,
        "physical_wse3_executed": False,
        "run002_claim_created": False,
        "schema": ("waferqeq.m4-run002-q4-attempt002-failure-closure-verification-v1"),
        "sha256": VERIFIER.EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": ("verified-consumed-terminal-compiler-free-mount-probe-failure"),
        "version": 1,
    }
    assert VERIFIER.verify(CLOSURE) == expected
    assert VERIFIER_V2.verify(CLOSURE) == expected
    rendered = (
        "RESULT_JSON="
        + json.dumps(expected, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("ascii")
    assert len(rendered) == 506
    assert hashlib.sha256(rendered).hexdigest() == (
        "567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3"
    )


def _v2_cli_environment() -> dict[str, str]:
    env = os.environ.copy()
    for name in (
        "PYTHONHOME",
        "PYTHONSTARTUP",
        "PYTHONINSPECT",
        "PYTHONUSERBASE",
    ):
        env.pop(name, None)
    return env


def _v2_cli(
    *flags: str,
    environment: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[bytes]:
    env = _v2_cli_environment() if environment is None else environment.copy()
    return subprocess.run(
        [
            sys.executable,
            *flags,
            os.fspath(V2_MODULE_PATH),
            "--closure",
            os.fspath(CLOSURE),
        ],
        check=False,
        capture_output=True,
        cwd=ROOT,
        env=env,
    )


def test_v2_cli_accepts_noninfluential_pythonpath_under_isolated_mode(
    tmp_path: Path,
) -> None:
    injection = tmp_path / "injection"
    injection.mkdir()
    sentinel = tmp_path / "sentinel"
    (injection / "json.py").write_text(
        f"from pathlib import Path\nPath({str(sentinel)!r}).write_text('imported')\n",
        encoding="utf-8",
    )
    env = _v2_cli_environment()
    env["PYTHONPATH"] = os.fspath(injection)
    result = _v2_cli("-I", "-B", environment=env)
    assert result.returncode == 0
    assert result.stderr == b""
    assert result.stdout.startswith(b"RESULT_JSON=")
    assert json.loads(result.stdout.removeprefix(b"RESULT_JSON=")) == (
        VERIFIER_V2.EXPECTED_RESULT
    )
    assert not sentinel.exists()


@pytest.mark.parametrize("flags", [("-B",), ("-I",)])
def test_v2_cli_requires_both_isolated_and_no_bytecode_flags(
    flags: tuple[str, ...],
) -> None:
    result = _v2_cli(*flags)
    assert result.returncode == 1
    assert result.stdout == b""
    assert result.stderr.startswith(
        b"VERIFICATION_ERROR: CLI requires the exact isolated no-bytecode interpreter"
    )
    assert b"Traceback" not in result.stderr


def test_v2_cli_rejects_mutable_no_bytecode_spoof_without_dash_b() -> None:
    program = (
        "import runpy,sys;"
        "sys.dont_write_bytecode=True;"
        f"sys.argv=[{os.fspath(V2_MODULE_PATH)!r},'--closure',{os.fspath(CLOSURE)!r}];"
        f"runpy.run_path({os.fspath(V2_MODULE_PATH)!r},run_name='__main__')"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", program],
        check=False,
        capture_output=True,
        cwd=ROOT,
        env=_v2_cli_environment(),
    )
    assert result.returncode == 1
    assert result.stdout == b""
    assert result.stderr.startswith(
        b"VERIFICATION_ERROR: CLI requires the exact isolated no-bytecode interpreter"
    )
    assert b"Traceback" not in result.stderr


@pytest.mark.parametrize(
    "name", ["PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONUSERBASE"]
)
def test_v2_cli_rejects_other_python_injection_variables_cleanly(name: str) -> None:
    env = _v2_cli_environment()
    env[name] = "forbidden"
    result = _v2_cli("-I", "-B", environment=env)
    assert result.returncode == 1
    assert result.stdout == b""
    assert result.stderr.splitlines() == [
        f"VERIFICATION_ERROR: Python injection environment variable is forbidden: {name}".encode()
    ]
    assert b"Traceback" not in result.stderr


@pytest.mark.parametrize(
    ("path", "replacement", "message"),
    [
        (("version",), True, "version differs"),
        (("authority", "compile_authorized"), True, "authority differs"),
        (
            ("failure", "errno_contract", "observed_errno_number"),
            30,
            "errno contract differs",
        ),
        (
            ("failure", "mountinfo_contract", "raw_mountinfo_record_retained"),
            True,
            "mountinfo contract differs",
        ),
        (
            ("failure", "terminal_logs", "program_stderr", "content_utf8"),
            "different\n",
            "terminal logs differs",
        ),
        (
            (
                "frozen_inputs",
                "package",
                "attempt002_qualifier",
                "sha256",
            ),
            "0" * 64,
            "package differs",
        ),
        (("invocation", "invocation_count"), 2, "invocation differs"),
        (
            (
                "retained_state",
                "root",
                "git",
                "post_failure_audit_clean_porcelain_v1",
            ),
            1,
            "root state differs",
        ),
        (
            (
                "retained_state",
                "absence_observations",
                0,
                "exists",
            ),
            True,
            "absences differs",
        ),
        (
            (
                "stage_accounting",
                "execution_classes",
                "compiler",
            ),
            True,
            "stage accounting differs",
        ),
        (("status",), "passed", "status differs"),
    ],
)
def test_neighboring_or_type_confused_claims_are_rejected(
    path: tuple[str | int, ...], replacement: object, message: str
) -> None:
    changed = copy.deepcopy(_live())
    _mutate(changed, path, replacement)
    with pytest.raises(VERIFIER.ClosureVerificationError, match=message):
        VERIFIER.validate_closure_record(changed)


def test_extra_or_missing_keys_are_rejected() -> None:
    extra = copy.deepcopy(_live())
    extra["unexpected"] = False
    with pytest.raises(
        VERIFIER.ClosureVerificationError, match="closure top level keys differ"
    ):
        VERIFIER.validate_closure_record(extra)
    missing = copy.deepcopy(_live())
    del missing["failure"]["errno_contract"]["observed_errno_name"]
    with pytest.raises(
        VERIFIER.ClosureVerificationError, match="errno contract differs"
    ):
        VERIFIER.validate_closure_record(missing)


@pytest.mark.parametrize(
    "payload",
    [
        b'{"x":1,"x":2}\n',
        b'{"x":NaN}\n',
        b'{"x":Infinity}\n',
        b'{"x":1.5}\n',
        b'{"x":1}\n',
    ],
)
def test_strict_json_rejects_ambiguous_or_noncanonical_bytes(
    payload: bytes,
) -> None:
    with pytest.raises(VERIFIER.ClosureVerificationError):
        VERIFIER.strict_json_bytes(payload, "mutation")


def test_verifier_has_no_subprocess_network_or_filesystem_write_capability() -> None:
    source = MODULE_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported_roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_roots.add(node.module.split(".", 1)[0])
    assert imported_roots.isdisjoint(
        {"http", "requests", "socket", "subprocess", "urllib"}
    )
    assert "os.O_RDONLY" in source
    for forbidden in (
        "os.O_APPEND",
        "os.O_CREAT",
        "os.O_TRUNC",
        "os.O_WRONLY",
        ".mkdir(",
        ".rename(",
        ".replace(",
        ".unlink(",
        ".write_bytes(",
        ".write_text(",
    ):
        assert forbidden not in source


def test_v2_verifier_preserves_exact_v1_and_has_no_external_or_write_capability() -> (
    None
):
    source = V2_MODULE_PATH.read_text(encoding="utf-8")
    assert V2_MODULE_PATH.stat().st_size == V2_MODULE_BYTES
    assert hashlib.sha256(V2_MODULE_PATH.read_bytes()).hexdigest() == V2_MODULE_SHA256
    tree = ast.parse(source)
    imported_roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_roots.add(node.module.split(".", 1)[0])
    assert imported_roots.isdisjoint(
        {"http", "requests", "socket", "subprocess", "urllib"}
    )
    assert VERIFIER_V2.EXPECTED_V1_BYTES == MODULE_PATH.stat().st_size == 33541
    assert (
        VERIFIER_V2.EXPECTED_V1_SHA256
        == hashlib.sha256(MODULE_PATH.read_bytes()).hexdigest()
    )
    assert "PYTHONPATH" in source
    assert 'os.environ.pop("PYTHONPATH"' not in source
    assert "sys.flags.ignore_environment" in source
    assert "sys.flags.no_user_site" in source
    assert "sys.flags.dont_write_bytecode" in source
    assert "os.O_RDONLY" in source
    for forbidden in (
        "os.O_APPEND",
        "os.O_CREAT",
        "os.O_TRUNC",
        "os.O_WRONLY",
        ".mkdir(",
        ".rename(",
        ".replace(",
        ".unlink(",
        ".write_bytes(",
        ".write_text(",
    ):
        assert forbidden not in source
