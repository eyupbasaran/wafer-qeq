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
    ROOT / "tools/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py"
)
MODULE_BYTES = 32906
MODULE_SHA256 = "04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3"
RESULT_STDOUT_BYTES = 600
RESULT_STDOUT_SHA256 = (
    "0959124d8afbd6adfbe7225dd853e12278ae4e20ecc6b57af3bf5c25c85d0515"
)

SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_m4_q4_attempt005_failure_closure", MODULE_PATH
)
assert SPEC is not None and SPEC.loader is not None
VERIFIER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VERIFIER
SPEC.loader.exec_module(VERIFIER)
CLOSURE = ROOT / VERIFIER.CLOSURE_RELATIVE


def _live() -> dict[str, object]:
    return VERIFIER.load_closure(CLOSURE)


def _mutate(
    record: dict[str, object], path: tuple[str | int, ...], replacement: object
) -> None:
    current: object = record
    for component in path[:-1]:
        current = current[component]  # type: ignore[index]
    current[path[-1]] = replacement  # type: ignore[index]


def _isolated_cli_environment() -> dict[str, str]:
    environment: dict[str, str] = {}
    for name in ("PATH", "SYSTEMROOT", "WINDIR"):
        if name in os.environ:
            environment[name] = os.environ[name]
    return environment


def test_closure_bytes_are_exact_canonical_and_non_authorizing() -> None:
    raw = VERIFIER._stable_read(CLOSURE)
    assert len(raw) == VERIFIER.EXPECTED_BYTES == 29339
    assert hashlib.sha256(raw).hexdigest() == VERIFIER.EXPECTED_SHA256
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n")
    assert b"\r" not in raw
    record = _live()
    assert raw == (
        json.dumps(record, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("ascii")
    assert record["status"] == (
        "consumed-terminal-compiler-free-run001-replay-isolation-failure"
    )
    assert not any(record["authority"].values())  # type: ignore[union-attr]


def test_verifier_identity_and_canonical_result_are_frozen() -> None:
    raw = MODULE_PATH.read_bytes()
    assert len(raw) == MODULE_BYTES
    assert hashlib.sha256(raw).hexdigest() == MODULE_SHA256
    result = {
        "bytes": 29339,
        "failure_class": "container-python-environment-custody-mismatch",
        "failure_stage": "failure-replay",
        "governance_commit": VERIFIER.EXPECTED_G7,
        "physical_wse3_executed": False,
        "run001_closure_loaded": False,
        "run002_claim_created": False,
        "schema": (
            "waferqeq.m4-run002-q4-attempt005-run001-replay-"
            "failure-closure-verification.v1"
        ),
        "sha256": VERIFIER.EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": (
            "verified-consumed-terminal-compiler-free-run001-replay-isolation-failure"
        ),
        "tests_completed": 463,
        "version": 1,
    }
    assert VERIFIER.verify(CLOSURE) == result
    rendered = (
        "RESULT_JSON="
        + json.dumps(result, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("ascii")
    assert len(rendered) == RESULT_STDOUT_BYTES
    assert hashlib.sha256(rendered).hexdigest() == RESULT_STDOUT_SHA256


def test_exact_terminal_streams_recompute_the_pythonpath_failure() -> None:
    logs = _live()["failure"]["terminal_logs"]
    banner = logs["launcher_banner"]["content_utf8"].encode("utf-8")
    stderr = logs["program_stderr"]["content_utf8"].encode("utf-8")
    stdout = logs["program_stdout"]["content_utf8"].encode("utf-8")
    status = logs["status"]["content_utf8"].encode("utf-8")
    assert stderr == VERIFIER.EXPECTED_PROGRAM_STDERR.encode("utf-8")
    assert stderr.endswith(
        b"Python injection environment variable is forbidden: PYTHONPATH\n"
    )
    assert (len(stderr), hashlib.sha256(stderr).hexdigest()) == (
        647,
        "71db43f649717f9ea9d4c08e7035d67bad7fc35aa1b6e827546a0974e456ebff",
    )
    assert (len(banner + stderr), hashlib.sha256(banner + stderr).hexdigest()) == (
        822,
        "66feedeeb0c07728073fa58a646a4da1c106105c5e8e61eea42691118e608ee6",
    )
    assert stdout == b"" and hashlib.sha256(stdout).hexdigest() == VERIFIER.EMPTY_SHA256
    assert status == b"1\n"
    assert hashlib.sha256(status).hexdigest() == VERIFIER.ONE_STATUS_SHA256
    control = _live()["failure"]["control_flow"]
    assert control == {
        "archive_loaded": False,
        "argument_parser_reached": False,
        "environment_guard_reached": True,
        "manifest_loaded": False,
        "run001_closure_loaded": False,
        "verification_api_reached": False,
    }


def test_three_prior_failure_closure_replays_are_exact_successes() -> None:
    replays = _live()["replays"]
    expected = {
        "attempt002": (
            26816,
            "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
            506,
            "567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3",
        ),
        "attempt003": (
            17802,
            "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
            586,
            "39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1",
        ),
        "attempt004": (
            18933,
            "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b",
            679,
            "5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966",
        ),
    }
    for name, (
        closure_bytes,
        closure_sha,
        stdout_bytes,
        stdout_sha,
    ) in expected.items():
        replay = replays[name]
        assert (replay["closure_bytes"], replay["closure_sha256"]) == (
            closure_bytes,
            closure_sha,
        )
        assert replay["program_stdout"] == {
            "bytes": stdout_bytes,
            "sha256": stdout_sha,
        }
    assert replays["shared_success_streams"]["exit_status"] == {
        "bytes": 2,
        "content_utf8": "0\n",
        "sha256": VERIFIER.ZERO_STATUS_SHA256,
    }


def test_mount_home_and_463_test_prefix_is_exact() -> None:
    prefix = _live()["successful_prefix"]
    focused = prefix["focused_tests"]
    assert focused["tests"] == 463
    assert focused["junit_record"] == {
        "bytes": 77702,
        "sha256": "5b4e0d02b244e7614c8f765e33f9db95e840aad79dd23facee04333e8d11e53c",
    }
    assert focused["pytest_stdout"] == {
        "bytes": 746,
        "sha256": "cbdf538aa27972ef19174cbc2a9816d4c7d2104aa337dbc0569fd114adddbedf",
    }
    assert prefix["junit_verification"] == {
        "result_utf8": 'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":463}\n',
        "stdout_bytes": 62,
        "stdout_sha256": "4bf8ba5dc89d763f6e6d08a46e2de0a6109c722c1e80e3cb02a5755843638c1e",
    }
    mount = prefix["mount_and_home_containment"]
    assert mount["mount_probe_record"] == {
        "bytes": 4630,
        "schema": "waferqeq.m4-run002-q4-mount-evidence-v3",
        "sha256": "30c9d4f1fd7f2af9577f131b59c2f78dc7be2f3d1fbca241c0bfef1726f15042",
        "version": 3,
    }
    assert mount["home_containment_host_record"]["status"] == (
        "host-home-control-authenticated-after-container-probe"
    )
    assert mount["unbound_host_control_inside_visible"] is False


def test_complete_evidence_identity_inventory_is_accounted_for() -> None:
    evidence = _live()["retained_state"]["evidence"]
    identities = evidence["file_identities"]
    assert evidence["inventory_complete"] is True
    assert evidence["entry_count_including_root"] == 54
    assert len(identities) == 49
    assert sum(name.startswith("launch/") for name in identities) == 1
    assert sum(name.startswith("logs/") for name in identities) == 31
    assert sum(name.startswith("records/") for name in identities) == 5
    assert sum(name.startswith("tmp/") for name in identities) == 12
    assert (evidence["launch_member_count"], evidence["log_member_count"]) == (1, 31)
    assert (evidence["record_member_count"], evidence["temporary_member_count"]) == (
        5,
        12,
    )
    assert all(set(item) == {"bytes", "mode", "sha256"} for item in identities.values())
    assert identities["launch/m4-run002-q4-build-75a03b23-v6.py"] == {
        "bytes": 90827,
        "mode": "0400",
        "sha256": "144783fa9ce4e5a3685c47aa8f707e247879667538bdcfdccd91d25cfd5add46",
    }
    assert (
        identities["tmp/pe-before.csl"] == identities["tmp/pe-reverse-normalized.csl"]
    )
    for stem in ("g4", "g4r", "g5", "g6", "g7"):
        assert (
            identities[f"tmp/{stem}-changes.actual"]
            == identities[f"tmp/{stem}-changes.expected"]
        )


def test_absences_process_census_and_preserved_attempts_are_exact() -> None:
    record = _live()
    retained = record["retained_state"]
    absences = retained["direct_absence_observations"]
    assert len(absences["roots"]) == 6
    assert absences["q4_v2_v3_v4_absent_root_count"] == 6
    assert absences["run002_results_absent_root_count"] == 6
    assert absences["run002_claim_absent"] is True
    assert absences["run002_claim_path"] == (
        "/home/ubuntu/.waferqeq-m4-v2-run-002.claim"
    )
    assert (
        record["observation"]["post_failure_process_census"]["relevant_process_count"]
        == 0
    )
    assert record["observation"]["preserved_prior_attempts_authenticated"] == [
        "attempt-001",
        "attempt-002",
        "attempt-003",
        "attempt-004",
    ]
    assert retained["unbound_control"]["inside_visible"] is False
    assert retained["unbound_control"]["host_file_sha256"] == (
        "68694cee35defbc8dc8899e8af0128f9fb3f648cc005b23127313879fae6be06"
    )


def test_not_reached_and_prohibited_execution_classes_remain_distinct() -> None:
    stages = _live()["stage_accounting"]
    assert stages["failure_stage"] == "failure-replay"
    assert stages["qualification_stages_completed"] is False
    assert (
        stages["not_reached_compiler_free_callsites"] == VERIFIER.EXPECTED_NOT_REACHED
    )
    assert stages["prohibited_execution_classes"] == VERIFIER.EXPECTED_PROHIBITED
    execution = stages["execution_classes"]
    for name in (
        "focused_pytest",
        "home_containment_host_record",
        "junit_verification",
        "mount_probe_records_persisted",
        "run001_failure_replay_started",
        "sdk_container_hosted_python",
    ):
        assert execution[name] is True
    for name in (
        "cerebras_runtime",
        "compiler",
        "fabric_simulator",
        "host_only_oracle",
        "inactive_activation_gate",
        "physical_wse3",
        "q4_record_builder",
        "retained_timing",
        "run001_verification_api_reached",
        "run002_claim_creation",
        "run002_wrapper",
    ):
        assert execution[name] is False
    assert _live()["failure"]["control_flow"]["run001_closure_loaded"] is False


@pytest.mark.parametrize(
    ("path", "replacement", "message"),
    [
        (("version",), True, "version differs"),
        (("authority", "compile_authorized"), True, "authority differs"),
        (
            ("failure", "terminal_logs", "program_stderr", "content_utf8"),
            "different\n",
            "stderr text differs",
        ),
        (
            ("failure", "control_flow", "run001_closure_loaded"),
            True,
            "run-001 closure load differs",
        ),
        (
            ("replays", "attempt002", "program_stdout", "sha256"),
            "0" * 64,
            "attempt002 stdout differs",
        ),
        (
            (
                "retained_state",
                "evidence",
                "file_identities",
                "records/mount-probe.json",
                "sha256",
            ),
            "0" * 64,
            "record identity records/mount-probe.json differs",
        ),
        (
            ("stage_accounting", "execution_classes", "compiler"),
            True,
            "execution classes differs",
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
        VERIFIER.ClosureVerificationError, match="closure top-level keys differs"
    ):
        VERIFIER.validate_closure_record(extra)
    missing = copy.deepcopy(_live())
    del missing["failure"]["control_flow"]["archive_loaded"]
    with pytest.raises(
        VERIFIER.ClosureVerificationError, match="failure control flow differs"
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
def test_strict_json_rejects_duplicate_nonfinite_float_or_noncanonical_bytes(
    payload: bytes,
) -> None:
    with pytest.raises(VERIFIER.ClosureVerificationError):
        VERIFIER.strict_json_bytes(payload, "mutation")


def test_cli_allows_hostile_pythonpath_but_isolated_imports_ignore_it(
    tmp_path: Path,
) -> None:
    hostile = tmp_path / "hostile"
    hostile.mkdir()
    sentinel = tmp_path / "hostile-imported.txt"
    (hostile / "hashlib.py").write_text(
        "from pathlib import Path\n"
        f"Path({str(sentinel)!r}).write_text('imported', encoding='utf-8')\n"
        "raise RuntimeError('hostile hashlib imported')\n",
        encoding="utf-8",
    )
    environment = _isolated_cli_environment()
    environment["PYTHONPATH"] = str(hostile)
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(MODULE_PATH),
            "--closure",
            str(CLOSURE),
        ],
        check=False,
        capture_output=True,
        env=environment,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == ""
    result = json.loads(completed.stdout.removeprefix("RESULT_JSON="))
    assert result == VERIFIER.verify(CLOSURE)
    assert not sentinel.exists()


@pytest.mark.parametrize("flags", [[], ["-B"], ["-I"]])
def test_cli_rejects_missing_isolation_or_no_bytecode_flag(flags: list[str]) -> None:
    completed = subprocess.run(
        [sys.executable, *flags, str(MODULE_PATH), "--closure", str(CLOSURE)],
        check=False,
        capture_output=True,
        env=_isolated_cli_environment(),
        text=True,
    )
    assert completed.returncode == 1
    assert completed.stdout == ""
    assert completed.stderr.startswith("VERIFICATION_ERROR: CLI requires exact ")
    assert "Traceback" not in completed.stderr


def test_cli_rejects_mutable_no_bytecode_spoof_without_dash_b() -> None:
    program = (
        "import runpy,sys;"
        "sys.dont_write_bytecode=True;"
        f"sys.argv=[{str(MODULE_PATH)!r},'--closure',{str(CLOSURE)!r}];"
        f"runpy.run_path({str(MODULE_PATH)!r},run_name='__main__')"
    )
    completed = subprocess.run(
        [sys.executable, "-I", "-c", program],
        check=False,
        capture_output=True,
        cwd=ROOT,
        env=_isolated_cli_environment(),
        text=True,
    )
    assert completed.returncode == 1
    assert completed.stdout == ""
    assert completed.stderr.startswith("VERIFICATION_ERROR: CLI requires exact ")
    assert "Traceback" not in completed.stderr


@pytest.mark.parametrize(
    "name", ["PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONUSERBASE"]
)
def test_cli_rejects_other_python_injection_variables_cleanly(name: str) -> None:
    environment = _isolated_cli_environment()
    environment[name] = "forbidden"
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            str(MODULE_PATH),
            "--closure",
            str(CLOSURE),
        ],
        check=False,
        capture_output=True,
        cwd=ROOT,
        env=environment,
        text=True,
    )
    assert completed.returncode == 1
    assert completed.stdout == ""
    assert completed.stderr.splitlines() == [
        f"VERIFICATION_ERROR: Python injection environment variable is forbidden: {name}"
    ]
    assert "Traceback" not in completed.stderr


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
    assert "sys.flags.dont_write_bytecode" in source
    assert 'getattr(os, "O_NOFOLLOW", 0)' in source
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
