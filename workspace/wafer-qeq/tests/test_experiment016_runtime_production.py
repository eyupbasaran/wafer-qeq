from __future__ import annotations

from dataclasses import fields
import importlib
import importlib.util
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_production_tests",
    EXPERIMENT / "__init__.py",
    submodule_search_locations=[str(EXPERIMENT)],
)
assert SPEC is not None and SPEC.loader is not None
WQ = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = WQ
SPEC.loader.exec_module(WQ)
PROTOCOL = importlib.import_module(
    f"{SPEC.name}.runtime_production_protocol"
)
PARENT = importlib.import_module(f"{SPEC.name}.runtime_production_parent")
CHILD = importlib.import_module(f"{SPEC.name}.runtime_production_child")


def _request(
    run_root: Path,
    campaign_root: Path,
    *,
    now: int,
) -> object:
    return PROTOCOL.ProductionRequest(
        nonce="a" * 64,
        run_root=os.path.normpath(str(run_root.resolve())),
        campaign_root=os.path.normpath(str(campaign_root.resolve())),
        issued_unix_ns=now,
        expires_unix_ns=now + 10_000_000_000,
    )


def _canonical_mapping_bytes(mapping: dict[str, object]) -> bytes:
    return PROTOCOL.canonical_json_bytes(mapping)


def _roots(tmp_path: Path) -> tuple[Path, Path]:
    run_root = tmp_path / "run"
    campaign = tmp_path / "campaign"
    run_root.mkdir()
    campaign.mkdir()
    return run_root, campaign


def _diagnostic(request: object) -> object:
    return PROTOCOL.ChildDiagnostic(
        nonce=request.nonce,
        request_sha256=PROTOCOL.request_sha256(request.to_bytes()),
        status="failed-closed",
        completed_phases=(),
        failure_class="ProductionChildDisabled",
        detail="disabled",
    )


def test_public_parent_signature_has_no_injection_surface() -> None:
    signature = inspect.signature(PARENT.run_production_runtime)
    assert tuple(signature.parameters) == (
        "run_root",
        "campaign_root",
        "timeout_seconds",
        "max_stream_bytes",
    )
    assert all(
        parameter.kind is inspect.Parameter.KEYWORD_ONLY
        for parameter in signature.parameters.values()
    )
    forbidden = {
        "enabled",
        "cmaddr",
        "compiler_facts",
        "sdk_bindings",
        "sdk_path",
        "call_gate",
        "authorization",
    }
    assert forbidden.isdisjoint(signature.parameters)


def test_parent_refuses_before_validation_filesystem_or_spawn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("hard-disabled API crossed its first boundary")

    monkeypatch.setattr(PARENT, "_require_exact_numeric_bounds", forbidden)
    monkeypatch.setattr(PARENT, "_prepare_campaign", forbidden)
    monkeypatch.setattr(PARENT, "_run_supervised", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    with pytest.raises(PARENT.ProductionRuntimeDisabled):
        PARENT.run_production_runtime(
            run_root="does-not-exist",
            campaign_root="must-not-be-created",
            timeout_seconds=float("nan"),
            max_stream_bytes=-1,
        )


@pytest.mark.parametrize(
    "name",
    (
        "CMADDR",
        "cmaddr",
        "CS_IP_ADDR",
        "cs_ip_addr",
        "APPTAINERENV_CMADDR",
        "apptainerenv_cs_ip_addr",
        "SINGULARITYENV_CMADDR",
        "singularityenv_CS_IP_ADDR",
    ),
)
def test_endpoint_environment_attacks_are_rejected(name: str) -> None:
    with pytest.raises(PARENT.UnsafeEnvironmentError):
        PARENT._build_clean_environment({name: "attacker:9000"})


def test_environment_is_literal_allowlist() -> None:
    clean = PARENT._build_clean_environment(
        {"PATH": "/attacker", "UNRELATED_SECRET": "do-not-copy"}
    )
    assert clean == PARENT._CLEAN_ENVIRONMENT
    assert clean["PATH"] == "/usr/bin:/bin"
    assert "UNRELATED_SECRET" not in clean


@pytest.mark.parametrize("value", (float("nan"), float("inf"), True))
def test_public_numeric_validator_rejects_nonfinite_and_bool(value: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        PARENT._require_exact_numeric_bounds(value, 1024)


def test_request_round_trip_is_exact_and_authority_free(
    tmp_path: Path,
) -> None:
    run_root, campaign = _roots(tmp_path)
    now = time.time_ns()
    request = _request(run_root, campaign, now=now)
    parsed = PROTOCOL.ProductionRequest.from_bytes(
        request.to_bytes(),
        now_unix_ns=now,
    )
    assert parsed == request
    members = set(json.loads(request.to_bytes()))
    assert members == {
        "campaign_root",
        "expires_unix_ns",
        "issued_unix_ns",
        "nonce",
        "phases",
        "run_root",
        "schema",
    }
    forbidden_fragments = (
        "authorization",
        "binding",
        "cmaddr",
        "compiler_fact",
        "sdk",
    )
    assert not any(
        fragment in member.lower()
        for member in members
        for fragment in forbidden_fragments
    )


def test_duplicate_json_is_rejected(tmp_path: Path) -> None:
    run_root, campaign = _roots(tmp_path)
    now = time.time_ns()
    request = _request(run_root, campaign, now=now)
    text = request.to_bytes().decode("ascii").rstrip()
    attacked = text[:-1] + ',"nonce":"' + "b" * 64 + '"}\n'
    with pytest.raises(PROTOCOL.ProtocolError, match="duplicate"):
        PROTOCOL.ProductionRequest.from_bytes(
            attacked.encode("ascii"),
            now_unix_ns=now,
        )


def test_nan_json_is_rejected() -> None:
    payload = b'{"value":NaN}\n'
    with pytest.raises(PROTOCOL.ProtocolError, match="non-finite"):
        PROTOCOL.ProductionRequest.from_bytes(
            payload,
            now_unix_ns=time.time_ns(),
        )


def test_extra_and_noncanonical_request_members_are_rejected(
    tmp_path: Path,
) -> None:
    run_root, campaign = _roots(tmp_path)
    now = time.time_ns()
    mapping = _request(run_root, campaign, now=now).to_mapping()
    mapping["authorization"] = "forged"
    with pytest.raises(PROTOCOL.ProtocolError, match="extra"):
        PROTOCOL.ProductionRequest.from_bytes(
            _canonical_mapping_bytes(mapping),
            now_unix_ns=now,
        )
    mapping.pop("authorization")
    payload = (json.dumps(mapping, indent=2) + "\n").encode("ascii")
    with pytest.raises(PROTOCOL.ProtocolError, match="canonical"):
        PROTOCOL.ProductionRequest.from_bytes(payload, now_unix_ns=now)


@pytest.mark.parametrize(
    ("payload", "match"),
    (
        (b"\xff", "UTF-8"),
        (b'{"a":{"b":{"c":{"d":{"e":1}}}}}\n', "nesting"),
        (b"x" * (16 * 1024 + 1), "byte length"),
    ),
)
def test_request_utf8_depth_and_size_are_bounded(
    payload: bytes,
    match: str,
) -> None:
    with pytest.raises(PROTOCOL.ProtocolError, match=match):
        PROTOCOL.ProductionRequest.from_bytes(
            payload,
            now_unix_ns=time.time_ns(),
        )


@pytest.mark.parametrize(
    ("field", "value", "match"),
    (
        ("issued_unix_ns", True, "integer"),
        ("expires_unix_ns", 10**100, "era"),
        ("issued_unix_ns", -10**100, "era"),
    ),
)
def test_timestamp_bool_and_giant_integer_are_rejected(
    tmp_path: Path,
    field: str,
    value: object,
    match: str,
) -> None:
    run_root, campaign = _roots(tmp_path)
    now = time.time_ns()
    mapping = _request(run_root, campaign, now=now).to_mapping()
    mapping[field] = value
    with pytest.raises(PROTOCOL.ProtocolError, match=match):
        PROTOCOL.ProductionRequest.from_bytes(
            _canonical_mapping_bytes(mapping),
            now_unix_ns=now,
        )


def test_stale_expired_and_future_requests_are_rejected(
    tmp_path: Path,
) -> None:
    run_root, campaign = _roots(tmp_path)
    now = time.time_ns()
    common = {
        "nonce": "a" * 64,
        "run_root": os.path.normpath(str(run_root.resolve())),
        "campaign_root": os.path.normpath(str(campaign.resolve())),
    }
    stale_issued = now - PROTOCOL.MAX_REQUEST_AGE_NS - 1
    stale = PROTOCOL.ProductionRequest(
        **common,
        issued_unix_ns=stale_issued,
        expires_unix_ns=now + 1,
    )
    with pytest.raises(PROTOCOL.ProtocolError, match="stale"):
        PROTOCOL.ProductionRequest.from_bytes(
            stale.to_bytes(),
            now_unix_ns=now,
        )
    expired = PROTOCOL.ProductionRequest(
        **common,
        issued_unix_ns=now - 2,
        expires_unix_ns=now - 1,
    )
    with pytest.raises(PROTOCOL.ProtocolError, match="expired"):
        PROTOCOL.ProductionRequest.from_bytes(
            expired.to_bytes(),
            now_unix_ns=now,
        )
    future = PROTOCOL.ProductionRequest(
        **common,
        issued_unix_ns=now + PROTOCOL.MAX_FUTURE_SKEW_NS + 1,
        expires_unix_ns=now + PROTOCOL.MAX_FUTURE_SKEW_NS + 2,
    )
    with pytest.raises(PROTOCOL.ProtocolError, match="future"):
        PROTOCOL.ProductionRequest.from_bytes(
            future.to_bytes(),
            now_unix_ns=now,
        )


def test_child_parser_requires_fresh_exact_campaign(tmp_path: Path) -> None:
    run_root, campaign = _roots(tmp_path)
    now = time.time_ns()
    request = _request(run_root, campaign, now=now)
    request_path = campaign / "request.json"
    request_path.write_bytes(request.to_bytes())
    assert CHILD._parse_request(request_path, now_unix_ns=now) == request
    (campaign / "stale.txt").write_text("stale", encoding="ascii")
    with pytest.raises(CHILD.UnsafeRequestPath, match="exactly"):
        CHILD._parse_request(request_path, now_unix_ns=now)


def test_local_request_claim_is_one_shot(tmp_path: Path) -> None:
    run_root, campaign = _roots(tmp_path)
    now = time.time_ns()
    request = _request(run_root, campaign, now=now)
    request_path = campaign / "request.json"
    request_path.write_bytes(request.to_bytes())
    bound = CHILD._parse_bound_request(request_path, now_unix_ns=now)
    claim = CHILD._claim_request_once(bound)
    assert claim.is_file()
    with pytest.raises(CHILD.RequestReplayError):
        CHILD._claim_request_once(bound)
    with pytest.raises(CHILD.UnsafeRequestPath, match="exactly"):
        CHILD._parse_bound_request(request_path, now_unix_ns=now)


def test_child_request_schema_cannot_deserialize_injections(
    tmp_path: Path,
) -> None:
    run_root, campaign = _roots(tmp_path)
    now = time.time_ns()
    mapping = _request(run_root, campaign, now=now).to_mapping()
    for key in ("sdk_bindings", "audit_authorization"):
        attacked = dict(mapping)
        attacked[key] = {"pickle": "forged"}
        with pytest.raises(PROTOCOL.ProtocolError, match="extra"):
            PROTOCOL.ProductionRequest.from_bytes(
                _canonical_mapping_bytes(attacked),
                now_unix_ns=now,
            )


def test_state_machine_has_no_initialization_surface_and_enforces_order() -> None:
    assert tuple(inspect.signature(PROTOCOL.ChildStateMachine).parameters) == ()
    state = PROTOCOL.ChildStateMachine()
    with pytest.raises(PROTOCOL.ProtocolError, match="expected"):
        state.advance(PROTOCOL.ChildPhase.INITIAL_MATERIALIZED)
    assert state.current is PROTOCOL.ChildPhase.REQUEST_VALIDATED
    assert state.completed == ()
    snapshot = state.completed
    for phase in PROTOCOL.PHASE_PLAN:
        state.advance(phase)
    assert snapshot == ()
    assert state.current is PROTOCOL.ChildPhase.STOPPED
    with pytest.raises(PROTOCOL.ProtocolError, match="terminal"):
        state.advance(PROTOCOL.ChildPhase.STOPPED)


def test_real_child_contract_is_hard_disabled_without_state_progress(
    tmp_path: Path,
) -> None:
    run_root, campaign = _roots(tmp_path)
    request = _request(run_root, campaign, now=time.time_ns())
    state = PROTOCOL.ChildStateMachine()
    with pytest.raises(CHILD.ProductionChildDisabled):
        CHILD._execute_same_child_contract(request, state)
    assert state.completed == ()
    assert state.current is PROTOCOL.ChildPhase.REQUEST_VALIDATED


def test_diagnostic_is_request_bound_and_never_eligible(
    tmp_path: Path,
) -> None:
    run_root, campaign = _roots(tmp_path)
    request = _request(run_root, campaign, now=time.time_ns())
    diagnostic = _diagnostic(request)
    parsed = PROTOCOL.ChildDiagnostic.from_bytes(
        diagnostic.to_bytes(),
        expected_nonce=request.nonce,
        expected_request_sha256=PROTOCOL.request_sha256(request.to_bytes()),
    )
    assert parsed == diagnostic
    payload = json.loads(diagnostic.to_bytes())
    assert payload["checkpoint_only"] is True
    assert payload["execution_evidence_eligible"] is False
    assert payload["timing_eligible"] is False
    signature = inspect.signature(PROTOCOL.ChildDiagnostic)
    assert "execution_evidence_eligible" not in signature.parameters
    assert "timing_eligible" not in signature.parameters
    assert {
        "execution_evidence_eligible",
        "timing_eligible",
    }.issubset({item.name for item in fields(PROTOCOL.ChildDiagnostic)})
    with pytest.raises(PROTOCOL.ProtocolError, match="nonce"):
        PROTOCOL.ChildDiagnostic.from_bytes(
            diagnostic.to_bytes(),
            expected_nonce="b" * 64,
            expected_request_sha256=payload["request_sha256"],
        )
    with pytest.raises(PROTOCOL.ProtocolError, match="hash"):
        PROTOCOL.ChildDiagnostic.from_bytes(
            diagnostic.to_bytes(),
            expected_nonce=request.nonce,
            expected_request_sha256="b" * 64,
        )


@pytest.mark.parametrize(
    ("field", "value", "match"),
    (
        ("execution_evidence_eligible", True, "exact false"),
        ("timing_eligible", 0, "exact false"),
        ("checkpoint_only", 1, "checkpoint-only"),
    ),
)
def test_response_eligibility_and_boolean_types_fail_closed(
    tmp_path: Path,
    field: str,
    value: object,
    match: str,
) -> None:
    run_root, campaign = _roots(tmp_path)
    request = _request(run_root, campaign, now=time.time_ns())
    diagnostic = _diagnostic(request)
    mapping = diagnostic.to_mapping()
    mapping[field] = value
    with pytest.raises(PROTOCOL.ProtocolError, match=match):
        PROTOCOL.ChildDiagnostic.from_bytes(
            _canonical_mapping_bytes(mapping),
            expected_nonce=request.nonce,
            expected_request_sha256=PROTOCOL.request_sha256(
                request.to_bytes()
            ),
        )


def test_parent_validates_exact_bound_response(tmp_path: Path) -> None:
    run_root, campaign = _roots(tmp_path)
    request = _request(run_root, campaign, now=time.time_ns())
    diagnostic = _diagnostic(request)
    result = PARENT.SupervisedProcessResult(
        returncode=70,
        stdout=diagnostic.to_bytes(),
        stderr=b"",
    )
    assert PARENT._validate_child_response(result, request) == diagnostic
    wrong = PARENT.SupervisedProcessResult(
        returncode=70,
        stdout=diagnostic.to_bytes(),
        stderr=b"unexpected",
    )
    with pytest.raises(PARENT.ChildResponseError):
        PARENT._validate_child_response(wrong, request)


@pytest.mark.parametrize(
    "path",
    (
        "/safe/with:colon",
        "/safe/with,comma",
        "/safe/with\nnewline",
        "relative/path",
        "/safe/../escape",
        r"/safe\ambiguous",
    ),
)
def test_apptainer_bind_grammar_attacks_are_rejected(path: str) -> None:
    with pytest.raises(PARENT.UnsafeBindPathError):
        PARENT._safe_bind_path(path, "attack")


def test_candidate_child_argv_is_exact_mounted_and_shell_free() -> None:
    argv = PARENT._build_child_argv(
        run_root="/safe/run",
        campaign_root="/safe/campaign",
        request_path="/safe/campaign/request.json",
        adapter_root="/safe/adapter",
    )
    assert type(argv) is tuple
    assert argv[0] == PARENT.PINNED_APPTAINER
    assert argv[-2:] == (
        "--request",
        "/safe/campaign/request.json",
    )
    assert "-c" not in argv
    assert "sh" not in argv
    assert PARENT.PINNED_SDK_SIF in argv
    assert PARENT.PINNED_CHILD_PYTHON_CANDIDATE in argv
    assert (
        "/safe/adapter:/opt/waferqeq-exp016-adapter:ro"
        in argv
    )
    assert (
        "/opt/waferqeq-exp016-adapter/runtime_production_child.py"
        in argv
    )


def test_child_script_is_locally_runnable_without_sdk(tmp_path: Path) -> None:
    run_root, campaign = _roots(tmp_path)
    now = time.time_ns()
    request = _request(run_root, campaign, now=now)
    request_path = campaign / "request.json"
    request_path.write_bytes(request.to_bytes())
    completed = subprocess.run(
        [
            sys.executable,
            str(EXPERIMENT / "runtime_production_child.py"),
            "--request",
            str(request_path),
        ],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
        timeout=10,
    )
    assert completed.returncode == 70
    assert completed.stderr == b""
    diagnostic = PROTOCOL.ChildDiagnostic.from_bytes(
        completed.stdout,
        expected_nonce=request.nonce,
        expected_request_sha256=PROTOCOL.request_sha256(request.to_bytes()),
    )
    assert diagnostic.execution_evidence_eligible is False
    assert (campaign / "request.claim").is_file()


def test_supervisor_is_explicitly_posix_only(tmp_path: Path) -> None:
    if os.name == "posix":
        pytest.skip("non-POSIX fail-closed assertion")
    with pytest.raises(PARENT.UnsupportedProductionPlatform):
        PARENT._run_supervised(
            (sys.executable, "-c", "pass"),
            cwd=tmp_path,
            environment=os.environ,
            timeout_seconds=1,
            max_stream_bytes=1024,
        )


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups required")
def test_posix_supervisor_accepts_bounded_output(tmp_path: Path) -> None:
    result = PARENT._run_supervised(
        (sys.executable, "-c", "print('ok')"),
        cwd=tmp_path,
        environment=os.environ,
        timeout_seconds=2,
        max_stream_bytes=1024,
    )
    assert result.returncode == 0
    assert result.stdout == b"ok\n"
    assert result.stderr == b""


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups required")
def test_posix_output_cap_crossing_terminates_group(tmp_path: Path) -> None:
    with pytest.raises(PARENT.ChildOutputLimitError):
        PARENT._run_supervised(
            (
                sys.executable,
                "-c",
                "import sys,time;sys.stdout.write('x'*8192);"
                "sys.stdout.flush();time.sleep(30)",
            ),
            cwd=tmp_path,
            environment=os.environ,
            timeout_seconds=2,
            max_stream_bytes=1024,
        )


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups required")
def test_posix_descendant_pipe_cannot_extend_deadline(tmp_path: Path) -> None:
    code = (
        "import subprocess,sys;"
        "subprocess.Popen([sys.executable,'-c',"
        "'import signal,time;"
        "signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(30)'])"
    )
    started = time.monotonic()
    with pytest.raises(PARENT.ChildTimeoutError):
        PARENT._run_supervised(
            (sys.executable, "-c", code),
            cwd=tmp_path,
            environment=os.environ,
            timeout_seconds=0.3,
            max_stream_bytes=1024,
        )
    assert time.monotonic() - started < 1.0


def test_source_has_no_sdk_or_audit_runtime_imports() -> None:
    child_source = (
        EXPERIMENT / "runtime_production_child.py"
    ).read_text(encoding="utf-8")
    assert "import audit_compile" not in child_source
    assert "import runtime_untimed" not in child_source
    assert "SdkRuntime" not in child_source
