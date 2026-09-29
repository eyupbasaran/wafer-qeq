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
    ROOT
    / "tools/verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"
)
MODULE_BYTES = 21189
MODULE_SHA256 = "8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9"
RESULT_STDOUT_BYTES = 679
RESULT_STDOUT_SHA256 = (
    "5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966"
)
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_m4_q4_attempt004_failure_closure", MODULE_PATH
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


def test_closure_bytes_are_exact_canonical_and_non_authorizing() -> None:
    raw = VERIFIER._stable_read(CLOSURE)
    assert len(raw) == VERIFIER.EXPECTED_BYTES == 18933
    assert hashlib.sha256(raw).hexdigest() == VERIFIER.EXPECTED_SHA256
    assert raw.endswith(b"\n") and not raw.endswith(b"\n\n")
    assert b"\r" not in raw
    record = _live()
    assert raw == (
        json.dumps(record, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("ascii")
    assert record["status"] == (
        "consumed-terminal-compiler-free-contained-home-mount-semantics-failure"
    )
    assert not any(record["authority"].values())  # type: ignore[union-attr]


def test_verifier_identity_and_read_only_result_are_frozen() -> None:
    raw = MODULE_PATH.read_bytes()
    assert len(raw) == MODULE_BYTES
    assert hashlib.sha256(raw).hexdigest() == MODULE_SHA256
    result = {
        "bytes": 18933,
        "failure_class": "container-home-containment-semantics-mismatch",
        "failure_stage": "mount-probe",
        "governance_commit": VERIFIER.EXPECTED_G6,
        "host_home_exposure_established": False,
        "mount_probe_exit_status": 1,
        "physical_wse3_executed": False,
        "run002_claim_created": False,
        "schema": (
            "waferqeq.m4-run002-q4-attempt004-contained-home-mount-"
            "failure-closure-verification.v1"
        ),
        "sha256": VERIFIER.EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": (
            "verified-consumed-terminal-compiler-free-contained-home-"
            "mount-semantics-failure"
        ),
        "unbound_control_visibility_directly_recorded": False,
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


def test_exact_terminal_streams_recompute_and_bind_the_mount_diagnostic() -> None:
    logs = _live()["failure"]["terminal_logs"]
    banner = logs["launcher_banner"]["content_utf8"].encode("utf-8")
    program = logs["program_stderr"]["content_utf8"].encode("utf-8")
    stdout = logs["program_stdout"]["content_utf8"].encode("utf-8")
    status = logs["status"]["content_utf8"].encode("utf-8")
    assert program == b"ERROR: broad /home/ubuntu mount is present\n"
    assert (len(program), hashlib.sha256(program).hexdigest()) == (
        43,
        "9f839209ccfdd47cb52e94240e897dc0b65d84a52750b1292199dcbe34716ffe",
    )
    assert (len(banner + program), hashlib.sha256(banner + program).hexdigest()) == (
        218,
        "c4fa033737a8ba29be21d118c1a7ca019e7cae5db0484dfdf07f4d5af7be47cf",
    )
    assert stdout == b""
    assert hashlib.sha256(stdout).hexdigest() == VERIFIER.EMPTY_SHA256
    assert status == b"1\n"
    assert hashlib.sha256(status).hexdigest() == VERIFIER.ONE_STATUS_SHA256


def test_both_prior_failure_closure_replays_are_exact_successes() -> None:
    replays = _live()["replays"]
    assert replays["launcher_banner_shared"] is True
    expected = {
        "attempt002": (
            506,
            "567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3",
            "verified-consumed-terminal-compiler-free-mount-probe-failure",
        ),
        "attempt003": (
            586,
            "39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1",
            (
                "verified-consumed-terminal-compiler-free-"
                "attempt002-replay-isolation-failure"
            ),
        ),
    }
    for name, (stdout_bytes, stdout_sha256, status) in expected.items():
        replay = replays[name]
        assert replay["program_stdout"] == {
            "bytes": stdout_bytes,
            "sha256": stdout_sha256,
        }
        assert replay["program_stderr"] == {
            "bytes": 0,
            "sha256": VERIFIER.EMPTY_SHA256,
        }
        assert replay["launcher_stderr"] == {
            "bytes": 175,
            "sha256": (
                "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e"
            ),
        }
        assert replay["exit_status"] == {
            "bytes": 2,
            "content_utf8": "0\n",
            "sha256": VERIFIER.ZERO_STATUS_SHA256,
            "value": 0,
        }
        assert replay["verification_status"] == status


def test_observed_mount_failure_is_separate_from_containment_interpretation() -> None:
    record = _live()
    failure = record["failure"]
    inference = failure["control_flow_inference"]
    interpretation = failure["interpretation_boundary"]
    assert failure["failure_class"] == "container-home-containment-semantics-mismatch"
    assert inference["exact_home_target_mount_present"] is True
    assert inference["probe_records_written"] is False
    assert inference["unbound_control_visible_inside_container"] is False
    assert all(
        inference[name] is False
        for name in (
            "mount_filesystem_observed",
            "mount_options_observed",
            "mount_raw_line_observed",
            "mount_source_observed",
        )
    )
    assert interpretation["host_home_exposure_established"] is False
    assert (
        "does not prove its source or contents"
        in interpretation["contained_home_hypothesis"]
    )
    assert (
        "does not establish that host home content was exposed"
        in record["claim_boundary"]
    )
    assert "does not prove the contained-home hypothesis" in record["claim_boundary"]


def test_package_bundle_and_clean_g6_custody_are_exact() -> None:
    inputs = _live()["frozen_inputs"]
    package = inputs["package"]
    assert package["member_count"] == 6
    assert package["inventory_complete"] is True
    assert [
        (item["name"], item["bytes"], item["sha256"]) for item in package["inventory"]
    ] == VERIFIER.EXPECTED_PACKAGE_IDENTITIES
    assert all(
        item["mode"] == "0400"
        and item["type"] == "regular"
        and item["symlink"] is False
        for item in package["inventory"]
    )
    bundle = inputs["bundle"]
    assert (bundle["bytes"], bundle["sha256"]) == (
        3561224,
        "601bd36371510355920214681945cc3816bcf4743a91ba1219d3773469212cac",
    )
    assert bundle["sole_ref_commit"] == VERIFIER.EXPECTED_G6
    repository = inputs["repository"]
    assert repository["head"] == VERIFIER.EXPECTED_G6
    assert repository["tree"] == VERIFIER.EXPECTED_TREE
    assert repository["post_failure_audit_clean_porcelain_v1"] is True
    assert repository["staged_builder_equal_to_package_copy"] is True


def test_complete_evidence_inventory_binds_no_probe_or_downstream_records() -> None:
    retained = _live()["retained_state"]
    evidence = retained["evidence"]
    assert evidence["inventory_complete"] is True
    assert evidence["entry_count_including_root"] == 32
    assert evidence["record_members"] == ["process-census-pre.json"]
    assert retained["probe_record_absences"] == [
        "records/mount-probe.json",
        "records/qualified-output-probe.json",
    ]
    assert len(evidence["log_members"]) == 15
    assert len(evidence["temporary_members"]) == 10
    assert evidence["launch_members"] == ["m4-run002-q4-build-72a56bd5-v5.py"]
    assert not any(
        name.startswith(
            (
                "pytest.",
                "junit-verify.",
                "failure-replay.",
                "host-only.",
                "inactive-gate.",
                "q4-builder.",
            )
        )
        for name in evidence["log_members"]
    )


def test_q4_run002_absences_process_census_and_unbound_boundary_are_exact() -> None:
    record = _live()
    retained = record["retained_state"]
    absences = retained["direct_absence_observations"]
    assert len(absences) == len(set(absences)) == 16
    assert "/home/ubuntu/.waferqeq-m4-v2-run-002.claim" in absences
    assert (
        sum(
            path.endswith("m4_sparse_multicast_run002_preactivation_v2.json")
            for path in absences
        )
        == 5
    )
    assert (
        sum(
            path.endswith("m4_sparse_multicast_run002_preactivation_v3.json")
            for path in absences
        )
        == 5
    )
    assert sum(path.endswith("results/m4-v2-run-002") for path in absences) == 5
    assert (
        record["observation"]["post_failure_process_census"]["relevant_process_count"]
        == 0
    )
    unbound = retained["unbound_control"]
    assert unbound["bytes"] == 37
    assert unbound["host_file_sha256"] == (
        "c42773c34277209279f94264d7517e9f3ba1dec815732e8f32faacbcef6cb112"
    )
    assert unbound["control_flow_inference_visible_inside_container"] is False
    assert unbound["direct_visibility_record_persisted"] is False


def test_downstream_and_prohibited_execution_classes_are_false() -> None:
    stages = _live()["stage_accounting"]
    assert stages["failure_stage"] == "mount-probe"
    assert stages["qualification_stages_completed"] is False
    assert stages["never_reached_callsites"] == VERIFIER.EXPECTED_DOWNSTREAM_CALLSITES
    execution = stages["execution_classes"]
    for name in (
        "attempt002_failure_closure_replay",
        "attempt003_failure_closure_replay",
        "bash_syntax_check",
        "mount_probe_started",
        "sdk_container_hosted_python",
    ):
        assert execution[name] is True
    for name in (
        "cerebras_runtime",
        "compiler",
        "fabric_simulator",
        "focused_pytest",
        "host_only_oracle",
        "inactive_activation_gate",
        "junit_verification",
        "mount_probe_records_persisted",
        "physical_wse3",
        "q4_record_builder",
        "retained_timing",
        "run001_failure_replay",
        "run002_claim_creation",
        "run002_wrapper",
    ):
        assert execution[name] is False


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
            ("failure", "control_flow_inference", "exact_home_target_mount_present"),
            False,
            "home target mount differs",
        ),
        (
            ("failure", "control_flow_inference", "mount_source_observed"),
            True,
            "mount_source_observed differs",
        ),
        (
            ("failure", "interpretation_boundary", "host_home_exposure_established"),
            True,
            "host-home exposure boundary differs",
        ),
        (
            ("replays", "attempt002", "program_stdout", "sha256"),
            "0" * 64,
            "attempt002 stdout SHA-256 differs",
        ),
        (
            ("frozen_inputs", "bundle", "sha256"),
            "0" * 64,
            "bundle SHA-256 differs",
        ),
        (
            ("retained_state", "evidence", "record_members"),
            ["mount-probe.json", "process-census-pre.json"],
            "record members differs",
        ),
        (
            ("retained_state", "root", "git_clean"),
            False,
            "retained ROOT cleanliness differs",
        ),
        (("invocation", "invocation_count"), 2, "invocation count differs"),
        (
            ("stage_accounting", "execution_classes", "compiler"),
            True,
            "execution class compiler differs",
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
        VERIFIER.ClosureVerificationError, match="closure top-level keys differ"
    ):
        VERIFIER.validate_closure_record(extra)
    missing = copy.deepcopy(_live())
    del missing["failure"]["control_flow_inference"]["mount_source_observed"]
    with pytest.raises(
        VERIFIER.ClosureVerificationError, match="closure structure differs"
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


def _isolated_cli_environment() -> dict[str, str]:
    environment: dict[str, str] = {}
    for name in ("PATH", "SYSTEMROOT", "WINDIR"):
        if name in os.environ:
            environment[name] = os.environ[name]
    return environment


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
    assert completed.stdout.startswith("RESULT_JSON=")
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
