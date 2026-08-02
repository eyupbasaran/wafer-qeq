from __future__ import annotations

import hashlib
import importlib
import inspect
import json
from pathlib import Path
import sys
import types

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "016_generic_csl_backend"
PACKAGE = "waferqeq_experiment016_isolation_handoff_tests"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(EXPERIMENT)]
package.__package__ = PACKAGE
sys.modules[PACKAGE] = package
HANDOFF = importlib.import_module(f"{PACKAGE}.isolation_handoff_v2")
CONTRACT = EXPERIMENT / "isolation_contract_v2.json"

NONCE = "1" * 64
REQUEST_SHA = "2" * 64
HASHES = {
    "contract": "3" * 64,
    "fd_bundle": "4" * 64,
    "kernel": "5" * 64,
    "source": "6" * 64,
    "trust": "7" * 64,
    "cleanup": "8" * 64,
    "stdout": hashlib.sha256(b"ok\n").hexdigest(),
    "stderr": hashlib.sha256(b"").hexdigest(),
}
FALSE_ELIGIBILITY = {
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "production_eligible": False,
    "simulator_launch_authorized": False,
    "timing_eligible": False,
    "wse_launch_authorized": False,
}


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _frame(
    kind: str,
    sequence: int,
    prior: str | None,
    body: dict[str, object],
) -> bytes:
    return _canonical(
        {
            "classification": HANDOFF.DEVELOPMENT_CLASSIFICATION,
            "kind": kind,
            "nonce": NONCE,
            "payload": body,
            "prior_frame_sha256": prior,
            "request_sha256": REQUEST_SHA,
            "schema": HANDOFF.CONTROL_FRAME_SCHEMA,
            "sequence": sequence,
            "version": 2,
        }
    )


def _transcript() -> tuple[bytes, bytes, bytes]:
    ready = _frame(
        "READY",
        0,
        None,
        {
            "contract_sha256": HASHES["contract"],
            "eligibility": FALSE_ELIGIBILITY,
            "fd_bundle_sha256": HASHES["fd_bundle"],
            "kernel_attestation_sha256": HASHES["kernel"],
            "operation": "inert-probe-only",
            "source_manifest_sha256": HASHES["source"],
            "trust_roots_sha256": HASHES["trust"],
        },
    )
    ready_sha = hashlib.sha256(ready).hexdigest()
    go = _frame(
        "GO",
        1,
        ready_sha,
        {
            "eligibility": FALSE_ELIGIBILITY,
            "operation": "inert-probe-only",
            "parent_validation": "accepted-for-inert-probe-only",
            "ready_frame_sha256": ready_sha,
        },
    )
    go_sha = hashlib.sha256(go).hexdigest()
    terminal = _frame(
        "TERMINAL",
        2,
        go_sha,
        {
            "cleanup_record_sha256": HASHES["cleanup"],
            "eligibility": FALSE_ELIGIBILITY,
            "go_frame_sha256": go_sha,
            "operation": "inert-probe-only",
            "outcome": "inert-probe-returned",
            "returncode": 0,
            "stderr_bytes": 0,
            "stderr_sha256": HASHES["stderr"],
            "stdout_bytes": 3,
            "stdout_sha256": HASHES["stdout"],
        },
    )
    return ready, go, terminal


def test_all_launcher_supervisor_and_production_gates_remain_false() -> None:
    for name in (
        "EXTERNAL_ISOLATION_LAUNCH_READY",
        "FD_PINNED_EXECUTION_READY",
        "PRIVILEGED_HOST_QUALIFIED",
        "INERT_PROBE_OPERATION_READY",
        "COMPILE_OPERATION_READY",
        "BOOLEAN_ASSERTIONS_ARE_RUNTIME_PROOF",
    ):
        assert getattr(HANDOFF, name) is False
    assert HANDOFF.REGISTERED_LAUNCH_PROFILE is None
    assert HANDOFF.REGISTERED_QUALIFICATION_RECEIPT is None
    supervisor = (EXPERIMENT / "observation_supervisor.py").read_text(encoding="utf-8")
    assert "OBSERVATION_INVOCATION_READY = False" in supervisor
    assert "FD_PINNED_EXECUTION_READY = False" in supervisor
    assert "REGISTERED_TRUST_ROOTS: ObservationTrustRoots | None = None" in supervisor


def test_public_handoff_has_no_argv_env_path_endpoint_or_authority_input() -> None:
    forbidden = {
        "argv",
        "command",
        "env",
        "environment",
        "path",
        "endpoint",
        "authority",
    }
    for name in HANDOFF.__all__:
        value = getattr(HANDOFF, name)
        if not inspect.isfunction(value):
            continue
        assert forbidden.isdisjoint(inspect.signature(value).parameters)
    source = (EXPERIMENT / "isolation_handoff_v2.py").read_text(encoding="utf-8")
    for forbidden_source in (
        "import subprocess",
        "os.system",
        "Popen",
        "SdkRuntime",
        "FabricSimulation",
    ):
        assert forbidden_source not in source


def test_v2_contract_is_canonical_exact_and_v1_booleans_are_not_runtime_proof() -> None:
    payload = CONTRACT.read_bytes()
    assert payload == HANDOFF.development_contract_bytes()
    receipt = HANDOFF.validate_development_contract_bytes(payload)
    assert receipt.sha256 == hashlib.sha256(payload).hexdigest()
    assert receipt.runtime_proof_present is False
    assert receipt.execution_eligible is False
    legacy = _canonical(
        {
            "guarantees": {"network_egress_denied": True},
            "launcher_sha256": "a" * 64,
            "profile": "development-observation-only",
            "schema": "waferqeq.exp016.external-isolation-contract.v1",
            "version": 1,
        }
    )
    with pytest.raises(
        HANDOFF.ContractValidationError,
        match="not runtime proof",
    ):
        HANDOFF.validate_development_contract_bytes(legacy)


def test_contract_rejects_noncanonical_duplicate_unknown_missing_and_type_confusion() -> (
    None
):
    exact = json.loads(HANDOFF.development_contract_bytes())
    mutations = []
    unknown = dict(exact)
    unknown["unknown"] = False
    mutations.append(_canonical(unknown))
    missing = dict(exact)
    del missing["unresolved"]
    mutations.append(_canonical(missing))
    confused = dict(exact)
    confused["version"] = True
    mutations.append(_canonical(confused))
    weakened = json.loads(HANDOFF.development_contract_bytes())
    weakened["gates"]["compile_operation_ready"] = True
    mutations.append(_canonical(weakened))
    mutations.extend(
        [
            HANDOFF.development_contract_bytes() + b"\n",
            b"\xef\xbb\xbf" + HANDOFF.development_contract_bytes(),
            b'{"schema":"x","schema":"y"}',
            b'{"value":1.5}',
            b'{"value":9223372036854775808}',
        ]
    )
    for payload in mutations:
        with pytest.raises(HANDOFF.IsolationHandoffError):
            HANDOFF.validate_development_contract_bytes(payload)


def test_fixed_fd_roles_and_single_sock_seqpacket_bundle_are_exact() -> None:
    assert [
        (role.fd, role.role, role.kind, role.access)
        for role in HANDOFF.fixed_fd_roles()
    ] == [
        (3, "canonical_request", "regular-file", "read-only-sealed"),
        (
            4,
            "control_sock_seqpacket",
            "AF_UNIX-SOCK_SEQPACKET",
            "bidirectional",
        ),
        (5, "sealed_source_root", "O_PATH-directory", "read-only-immutable"),
        (6, "fresh_campaign_root", "O_PATH-directory", "write-confined"),
        (
            7,
            "apptainer_executable",
            "ELF-regular-file",
            "execute-held-inode",
        ),
        (8, "sdk_sif", "SIF-regular-file", "read-only-held-inode"),
        (
            9,
            "executable_closure_manifest",
            "regular-file",
            "read-only-sealed",
        ),
    ]
    assert HANDOFF.fixed_fd_roles() is HANDOFF.FIXED_FD_ROLES


def test_toxic_host_environment_cannot_cross_the_handoff() -> None:
    literal = HANDOFF.literal_environment()
    assert literal == {
        "HOME": "/work/home",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "TZ": "UTC",
    }
    literal["CMADDR"] = "mutated"
    assert "CMADDR" not in HANDOFF.literal_environment()
    for key in (
        "CMADDR",
        "cs_ip_addr",
        "APPTAINERENV_CMADDR",
        "singularityenv_cs_ip_addr",
        "LD_PRELOAD",
        "PythonPath",
        "HTTPS_PROXY",
        "AWS_SECRET_ACCESS_KEY",
        "SSH_AUTH_SOCK",
    ):
        with pytest.raises(HANDOFF.ToxicEnvironmentError):
            HANDOFF._reject_toxic_host_environment({key: "toxic"})
    assert HANDOFF._reject_toxic_host_environment({"BENIGN": "ignored"}) == (
        HANDOFF.literal_environment()
    )


def test_ready_go_terminal_state_machine_accepts_one_exact_hash_chain() -> None:
    receipt = HANDOFF.validate_control_transcript(
        _transcript(),
        expected_nonce=NONCE,
        expected_request_sha256=REQUEST_SHA,
    )
    ready, go, terminal = _transcript()
    assert receipt.ready_sha256 == hashlib.sha256(ready).hexdigest()
    assert receipt.go_sha256 == hashlib.sha256(go).hexdigest()
    assert receipt.terminal_sha256 == hashlib.sha256(terminal).hexdigest()
    assert receipt.outcome == "inert-probe-returned"
    assert receipt.execution_eligible is False
    assert receipt.timing_eligible is False
    assert receipt.production_eligible is False


def test_ready_go_terminal_state_machine_fails_closed_at_every_transition() -> None:
    ready, go, terminal = _transcript()
    cases = [
        (go, ready, terminal),
        (ready, terminal, go),
        (ready, go),
        [ready, go, terminal],
        (ready + b"\n", go, terminal),
    ]
    for frames in cases:
        with pytest.raises(HANDOFF.IsolationHandoffError):
            HANDOFF.validate_control_transcript(
                frames,
                expected_nonce=NONCE,
                expected_request_sha256=REQUEST_SHA,
            )
    mutated_go = json.loads(go)
    mutated_go["prior_frame_sha256"] = "9" * 64
    mutated_go["payload"]["ready_frame_sha256"] = "9" * 64
    with pytest.raises(HANDOFF.FrameValidationError):
        HANDOFF.validate_control_transcript(
            (ready, _canonical(mutated_go), terminal),
            expected_nonce=NONCE,
            expected_request_sha256=REQUEST_SHA,
        )


def test_frames_reject_authority_eligibility_compile_and_stream_type_confusion() -> (
    None
):
    ready, go, terminal = _transcript()
    mutated_ready = json.loads(ready)
    mutated_ready["payload"]["operation"] = "compile"
    mutated_ready["payload"]["eligibility"]["execution_eligible"] = True
    mutated_terminal = json.loads(terminal)
    mutated_terminal["payload"]["stdout_bytes"] = True
    for frames in (
        (_canonical(mutated_ready), go, terminal),
        (ready, go, _canonical(mutated_terminal)),
    ):
        with pytest.raises(HANDOFF.FrameValidationError):
            HANDOFF.validate_control_transcript(
                frames,
                expected_nonce=NONCE,
                expected_request_sha256=REQUEST_SHA,
            )


def test_every_result_and_contract_remains_noneligible_and_unqualified() -> None:
    contract = json.loads(HANDOFF.development_contract_bytes())
    assert contract["runtime_proof_present"] is False
    assert contract["profile"] == "development-unqualified"
    assert contract["unresolved"]
    assert all(value is False or value is None for value in contract["gates"].values())
    source = (EXPERIMENT / "isolation_handoff_v2.py").read_text(encoding="utf-8")
    assert "runtime_proof_present: bool = field(default=False" in source
    assert "execution_eligible: bool = field(default=False" in source
