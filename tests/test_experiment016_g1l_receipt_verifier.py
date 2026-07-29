from __future__ import annotations

import ast
import base64
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import signal

import pytest

from tools import verify_exp016_g1l_host_qualification_receipt as verify


ROOT = "/home/ubuntu/wafer-qeq-g1l"
CAMPAIGN = "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001"
START = "2026-07-29T12:00:00.000000Z"
END = "2026-07-29T12:00:01.000000Z"
BUILDCFG = base64.b64decode(
    "UEFDS0FHRV9OQU1FPWFwcHRhaW5lcgpQQUNLQUdFX1ZFUlNJT049MS41LjEK"
    "QlVJTERESVI9L2J1aWxkL2FwcHRhaW5lci1QaG9VQTYvYXBwdGFpbmVyLTEu"
    "NS4xL2J1aWxkZGlyClBSRUZJWD0vdXNyCkVYRUNQUkVGSVg9L3VzcgpCSU5E"
    "SVI9L3Vzci9iaW4KU0JJTkRJUj0vdXNyL3NiaW4KTElCRVhFQ0RJUj0vdXNy"
    "L2xpYmV4ZWMKREFUQVJPT1RESVI9L3Vzci9zaGFyZQpEQVRBRElSPS91c3Iv"
    "c2hhcmUKU1lTQ09ORkRJUj0vZXRjClNIQVJFRFNUQVRFRElSPS91c3IvY29t"
    "CkxPQ0FMU1RBVEVESVI9L3Zhci9saWIKUlVOU1RBVEVESVI9L3Zhci9saWIv"
    "cnVuCklOQ0xVREVESVI9L3Vzci9pbmNsdWRlCkRPQ0RJUj0vdXNyL3NoYXJl"
    "L2RvYy9hcHB0YWluZXIKSU5GT0RJUj0vdXNyL3NoYXJlL2luZm8KTElCRElS"
    "PS91c3IvbGliCkxPQ0FMRURJUj0vdXNyL3NoYXJlL2xvY2FsZQpNQU5ESVI9"
    "L3Vzci9zaGFyZS9tYW4KQVBQVEFJTkVSX0NPTkZESVI9L2V0Yy9hcHB0YWlu"
    "ZXIKU0VTU0lPTkRJUj0vdmFyL2xpYi9hcHB0YWluZXIvbW50L3Nlc3Npb24K"
    "UExVR0lOX1JPT1RESVI9L3Vzci9saWJleGVjL2FwcHRhaW5lci9wbHVnaW4K"
    "QVBQVEFJTkVSX0NPTkZfRklMRT0vZXRjL2FwcHRhaW5lci9hcHB0YWluZXIu"
    "Y29uZgpBUFBUQUlORVJfU1VJRF9JTlNUQUxMPTAK"
)


def _canon(value: object) -> bytes:
    return json.dumps(
        value, allow_nan=False, ensure_ascii=True, separators=(",", ":"), sort_keys=True
    ).encode("ascii")


def _stream(payload: bytes) -> dict[str, object]:
    return {
        "captured_base64": base64.b64encode(payload).decode("ascii"),
        "captured_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "total_bytes": len(payload),
        "truncated": False,
    }


def _env_sha() -> str:
    value = {
        "APPTAINER_CACHEDIR": f"{CAMPAIGN}/apptainer-cache",
        "APPTAINER_TMPDIR": f"{CAMPAIGN}/apptainer-tmp",
        "HOME": f"{CAMPAIGN}/home",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "TZ": "UTC",
    }
    return hashlib.sha256(_canon(value)).hexdigest()


def _proc(argv: list[str], executable: str, stdout: bytes = b"") -> dict[str, object]:
    return {
        "argv": argv,
        "capture_complete": True,
        "cwd": CAMPAIGN,
        "duration_ns": 1_000_000,
        "ended_utc": END,
        "environment_sha256": _env_sha(),
        "executable": executable,
        "exit_status": 0,
        "group_termination_attempted": False,
        "group_termination_result": "not-needed",
        "interruption_signal": None,
        "output_limit_exceeded": False,
        "started_utc": START,
        "stderr": _stream(b""),
        "stdout": _stream(stdout),
        "timed_out": False,
    }


def _container(arguments: list[str], stdout: bytes) -> dict[str, object]:
    return _proc(
        ["apptainer", "exec", "--cleanenv", verify.SDK_SIF_PATH, *arguments],
        verify.APPTAINER_PATH,
        stdout,
    )


def _identity(
    path: str, size: int, digest: str, mode: str = "0755"
) -> dict[str, object]:
    return {
        "ctime_ns": 1_753_788_000_000_000_001,
        "device": 2049,
        "gid": 1000,
        "inode": int(hashlib.sha256(path.encode()).hexdigest()[:12], 16) + 1,
        "mode_octal": mode,
        "mtime_ns": 1_753_788_000_000_000_000,
        "nlink": 1,
        "path": path,
        "resolved_path": path,
        "sha256": digest,
        "size_bytes": size,
        "stable": True,
        "uid": 1000,
    }


def _closure(
    rows: tuple[tuple[str, int, str], ...], mode: str
) -> list[dict[str, object]]:
    return [_identity(path, size, digest, mode) for path, size, digest in rows]


def _network() -> dict[str, object]:
    result = {}
    for name, path in {
        "ipv4_route": "/proc/net/route",
        "ipv6_route": "/proc/net/ipv6_route",
        "net_dev": "/proc/net/dev",
        "resolv_conf": "/etc/resolv.conf",
    }.items():
        payload = b"" if name == "resolv_conf" else f"{name}\n".encode()
        result[name] = {
            "path": path,
            "resolved_path": path,
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size_bytes": len(payload),
        }
    return result


def _passing() -> dict[str, object]:
    probe = f"{ROOT}/{verify.VERSION_PROBE_REPOSITORY_PATH}"
    ident = (
        "import platform;"
        "print(platform.python_implementation(),platform.python_version())"
    )
    av = _proc(["apptainer", "version"], verify.APPTAINER_PATH, b"1.5.1\n")
    ab = _proc(["apptainer", "buildcfg"], verify.APPTAINER_PATH, BUILDCFG)
    dh = _container(
        ["/usr/bin/sha256sum", verify.CSLC_DRIVER_INTERNAL_PATH],
        f"{verify.CSLC_DRIVER_SHA256}  {verify.CSLC_DRIVER_INTERNAL_PATH}\n".encode(),
    )
    ds = _container(
        ["/usr/bin/stat", "-Lc", "%s %a", verify.CSLC_DRIVER_INTERNAL_PATH],
        f"{verify.CSLC_DRIVER_SIZE_BYTES} {verify.CSLC_DRIVER_MODE_OCTAL}\n".encode(),
    )
    cv = _proc(
        ["cslc-version-probe", "--version"],
        probe,
        verify.EXPECTED_CSLC_VERSION_STDOUT,
    )
    ph = _container(
        ["/usr/bin/sha256sum", verify.IN_SIF_PYTHON_PATH],
        f"{verify.IN_SIF_PYTHON_SHA256}  {verify.IN_SIF_PYTHON_PATH}\n".encode(),
    )
    ps = _container(
        ["/usr/bin/stat", "-Lc", "%s %a", verify.IN_SIF_PYTHON_PATH],
        f"{verify.IN_SIF_PYTHON_SIZE_BYTES} {verify.IN_SIF_PYTHON_MODE_OCTAL}\n".encode(),
    )
    pr = _container(
        ["/usr/bin/readlink", "-f", verify.IN_SIF_PYTHON_PATH],
        f"{verify.IN_SIF_PYTHON_RESOLVED_PATH}\n".encode(),
    )
    pi = _container(
        [verify.IN_SIF_PYTHON_PATH, "-c", ident],
        verify.EXPECTED_IN_SIF_PYTHON_STDOUT,
    )
    in_sif = {
        "driver_hash_process": dh,
        "driver_path": verify.CSLC_DRIVER_INTERNAL_PATH,
        "driver_sha256": verify.CSLC_DRIVER_SHA256,
        "driver_size_bytes": verify.CSLC_DRIVER_SIZE_BYTES,
        "driver_stat_process": ds,
        "python_hash_process": ph,
        "python_path": verify.IN_SIF_PYTHON_PATH,
        "python_resolve_process": pr,
        "python_resolved_path": verify.IN_SIF_PYTHON_RESOLVED_PATH,
        "python_sha256": verify.IN_SIF_PYTHON_SHA256,
        "python_size_bytes": verify.IN_SIF_PYTHON_SIZE_BYTES,
        "python_stat_process": ps,
        "python_version_process": pi,
    }
    apptainer = {
        "buildcfg_process": ab,
        "config_files": _closure(verify.APPTAINER_CONFIG_CLOSURE, "0644"),
        "dynamic_libraries": _closure(verify.APPTAINER_DYNAMIC_CLOSURE, "0755"),
        "executable": _identity(
            verify.APPTAINER_PATH, verify.APPTAINER_SIZE_BYTES, verify.APPTAINER_SHA256
        ),
        "helper_files": _closure(verify.APPTAINER_HELPER_CLOSURE, "0755"),
        "version_process": av,
    }
    tcb = {
        "apptainer": apptainer,
        "cs_python": _identity(
            verify.CS_PYTHON_PATH, verify.CS_PYTHON_SIZE_BYTES, verify.CS_PYTHON_SHA256
        ),
        "cslc": _identity(verify.CSLC_PATH, verify.CSLC_SIZE_BYTES, verify.CSLC_SHA256),
        "in_sif": in_sif,
        "sdk_debug_shell": _identity(
            verify.SDK_DEBUG_SHELL_PATH,
            verify.SDK_DEBUG_SHELL_SIZE_BYTES,
            verify.SDK_DEBUG_SHELL_SHA256,
        ),
        "sdk_directory": {
            "path": verify.SDK_DIRECTORY,
            "sif_candidates": [verify.SDK_SIF_NAME],
        },
        "sdk_sif": _identity(
            verify.SDK_SIF_PATH, verify.SDK_SIF_SIZE_BYTES, verify.SDK_SIF_SHA256
        ),
        "version_probe": _identity(
            probe, verify.VERSION_PROBE_SIZE_BYTES, verify.VERSION_PROBE_SHA256
        ),
        "version_probe_interpreter": _identity(
            verify.VERSION_PROBE_INTERPRETER_PATH,
            verify.VERSION_PROBE_INTERPRETER_SIZE_BYTES,
            verify.VERSION_PROBE_INTERPRETER_SHA256,
        ),
        "version_probe_process": cv,
    }
    probes = dict(
        zip(
            verify.PROBE_ORDER,
            (av, ab, dh, ds, cv, ph, ps, pr, pi),
            strict=True,
        )
    )
    contract_sha, contract_size = "9" * 64, 1234
    claim = b"waferqeq-exp016-g1l-attempt-v1 run-001\n"
    return {
        "attempt": {
            "campaign_root": CAMPAIGN,
            "campaign_root_mode_octal": "0700",
            "ended_utc": END,
            "freshly_created": True,
            "one_shot_claim": {
                "mode_octal": "0600",
                "path": f"{CAMPAIGN}/attempt.claim",
                "sha256": hashlib.sha256(claim).hexdigest(),
                "size_bytes": len(claim),
            },
            "qualification_class": verify.QUALIFICATION_CLASS,
            "run_name": "run-001",
            "started_utc": START,
        },
        "authorization": dict(verify.AUTHORIZATION_FALSE),
        "contract": {
            "mode_octal": "0644",
            "path": verify.FROZEN_CONTRACT_REPOSITORY_PATH,
            "resolved_path": f"{ROOT}/{verify.FROZEN_CONTRACT_REPOSITORY_PATH}",
            "sha256": contract_sha,
            "size_bytes": contract_size,
        },
        "dependencies": {
            "installed_versions": dict(verify.EXPECTED_DEPENDENCIES),
            "lock_files": [
                {
                    "path": "requirements/linux-py312-dev-formal.txt",
                    "sha256": "c" * 64,
                    "size_bytes": 100,
                },
                {
                    "path": "requirements/linux-py312-runtime-constraints.txt",
                    "sha256": "d" * 64,
                    "size_bytes": 100,
                },
            ],
        },
        "errors": [],
        "exclusivity": {
            "cleanup_verified": True,
            "lock_acquired": True,
            "lock_path": (
                "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/compiler-simulator.lock"
            ),
            "monitor": {
                "ended_utc": END,
                "interval_milliseconds": 50,
                "read_errors": [],
                "sample_count": 2,
                "started_utc": START,
                "thread_terminated": True,
                "unexpected": [],
                "unexpected_overflow": False,
            },
            "post_census": [],
            "pre_census": [],
            "unexpected_post": [],
            "unexpected_pre": [],
        },
        "external_tcb": tcb,
        "host": {
            "architecture": verify.EXPECTED_ARCHITECTURE,
            "hostname": "host",
            "os_id": verify.EXPECTED_OS_ID,
            "os_release_sha256": verify.EXPECTED_OS_RELEASE_SHA256,
            "os_version_id": verify.EXPECTED_OS_VERSION_ID,
            "python": verify.EXPECTED_HOST_PYTHON,
            "python_executable": "/usr/bin/python3.12",
            "uid": 1000,
        },
        "network": {
            "endpoint_aliases_present": [],
            "endpoint_keys_present": [],
            "post": _network(),
            "pre": _network(),
        },
        "outcome": {
            "g1l_qualified": True,
            "next_gate": verify.NEXT_GATE,
            "reason_codes": [],
            "status": verify.PASS_STATUS,
        },
        "probes": probes,
        "schema": verify.RECEIPT_SCHEMA,
        "source": {
            "clean": True,
            "exact_tags": [verify.EXPECTED_SOURCE_TAG],
            "g0_is_ancestor": True,
            "g0_parent_commit": verify.G0_PARENT_COMMIT,
            "g0_parent_tag": verify.G0_PARENT_TAG,
            "g1l_contract_manifest_record": {
                "mode": "100644",
                "path": verify.FROZEN_CONTRACT_REPOSITORY_PATH,
                "sha256": contract_sha,
                "size_bytes": contract_size,
            },
            "head": "e" * 40,
            "origin": verify.EXPECTED_ORIGIN,
            "parent_g1_is_ancestor": True,
            "parent_g1_source_commit": verify.PARENT_G1_SOURCE_COMMIT,
            "parent_g1_source_tag": verify.PARENT_G1_SOURCE_TAG,
            "parent_g1_source_tag_object": verify.PARENT_G1_SOURCE_TAG_OBJECT,
            "repository_root": ROOT,
            "requested_source_tag": verify.EXPECTED_SOURCE_TAG,
            "source_gate_contract_path": verify.SOURCE_GATE_CONTRACT_REPOSITORY_PATH,
            "source_gate_contract_sha256": "1" * 64,
            "source_gate_receipt_sha256": "2" * 64,
            "source_gate_status": "qualified",
            "source_manifest_entry_count": 222,
            "source_manifest_path": verify.SOURCE_MANIFEST_REPOSITORY_PATH,
            "source_manifest_records_sha256": "3" * 64,
            "source_manifest_sha256": "4" * 64,
            "source_manifest_size_bytes": 12345,
            "source_manifest_workspace_equal": True,
            "source_tag_object": "5" * 40,
            "source_tag_points_to_head": True,
            "tree": "6" * 40,
        },
        "version": 1,
    }


def _failure() -> dict[str, object]:
    receipt = _passing()
    receipt["outcome"] = {
        "g1l_qualified": False,
        "next_gate": verify.NEXT_GATE,
        "reason_codes": ["FAILED"],
        "status": verify.FAIL_STATUS,
    }
    receipt["errors"] = [{"code": "FAILED", "message": "failed", "step": "preflight"}]
    for name in (
        "contract",
        "dependencies",
        "exclusivity",
        "external_tcb",
        "host",
        "network",
        "source",
    ):
        receipt[name] = None
    receipt["probes"] = {}
    return receipt


def _bytes(receipt: dict[str, object]) -> bytes:
    return _canon(receipt) + b"\n"


def _reject(receipt: dict[str, object]) -> verify.ReceiptVerificationError:
    with pytest.raises(verify.ReceiptVerificationError) as raised:
        verify.verify_receipt_bytes(_bytes(receipt))
    return raised.value


def _artifacts(root: Path, receipt: dict[str, object]) -> tuple[Path, Path]:
    root.mkdir()
    receipt_path = root / verify.RECEIPT_NAME
    digest_path = root / verify.RECEIPT_DIGEST_NAME
    payload = _bytes(receipt)
    receipt_path.write_bytes(payload)
    digest_path.write_bytes(
        f"{hashlib.sha256(payload).hexdigest()}  {verify.RECEIPT_NAME}\n".encode()
    )
    return receipt_path, digest_path


def test_independent_verifier_has_no_collector_or_contract_import() -> None:
    source = Path(verify.__file__).read_text(encoding="utf-8")
    imported = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module or "")
    assert all("g1l_contract" not in name for name in imported)
    assert all("run_exp016_g1l" not in name for name in imported)


def test_security_constants_are_independently_frozen() -> None:
    assert verify.VERSION_PROBE_SIZE_BYTES == 456
    assert verify.VERSION_PROBE_SHA256 == (
        "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"
    )
    assert verify.VERSION_PROBE_INTERPRETER_PATH == "/usr/bin/dash"
    assert verify.SDK_SIF_SIZE_BYTES == 3_456_897_024
    assert verify.SDK_SIF_SHA256 == (
        "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
    )
    assert hashlib.sha256(BUILDCFG).hexdigest() == (
        verify.APPTAINER_BUILDCFG_STDOUT_SHA256
    )
    assert [
        len(value)
        for value in (
            verify.APPTAINER_CONFIG_CLOSURE,
            verify.APPTAINER_HELPER_CLOSURE,
            verify.APPTAINER_DYNAMIC_CLOSURE,
        )
    ] == [15, 25, 3]


def test_complete_pass_advances() -> None:
    result = verify.verify_receipt_bytes(_bytes(_passing()))
    assert result["status"] == "verified-qualified"
    assert result["advances_to_d0"] is True
    assert result["authorization"] == verify.AUTHORIZATION_FALSE


@pytest.mark.parametrize("field", sorted(verify.AUTHORIZATION_FALSE))
def test_every_science_authorization_is_false(field: str) -> None:
    receipt = _passing()
    receipt["authorization"][field] = True
    assert _reject(receipt).code == "E303"


@pytest.mark.parametrize(
    ("role", "field", "value"),
    (
        ("sdk_sif", "sha256", "f" * 64),
        ("sdk_sif", "size_bytes", 1),
        ("cslc", "path", "/forged/cslc"),
        ("cs_python", "sha256", "f" * 64),
        ("sdk_debug_shell", "size_bytes", 1),
        ("version_probe", "sha256", "f" * 64),
        ("version_probe_interpreter", "nlink", 0),
    ),
)
def test_host_visible_tcb_identity_is_exact(
    role: str, field: str, value: object
) -> None:
    receipt = _passing()
    receipt["external_tcb"][role][field] = value
    _reject(receipt)


@pytest.mark.parametrize(
    ("closure", "mutation"),
    (
        ("config_files", "drop"),
        ("helper_files", "digest"),
        ("dynamic_libraries", "order"),
        ("config_files", "extra"),
    ),
)
def test_apptainer_closures_are_exact(closure: str, mutation: str) -> None:
    receipt = _passing()
    rows = receipt["external_tcb"]["apptainer"][closure]
    if mutation == "drop":
        rows.pop()
    elif mutation == "digest":
        rows[0]["sha256"] = "f" * 64
    elif mutation == "order":
        rows[0], rows[1] = rows[1], rows[0]
    else:
        rows.append(_identity("/extra", 1, "f" * 64))
    assert _reject(receipt).code == "E440"


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("driver_path", "/forged/driver"),
        ("driver_size_bytes", 1),
        ("driver_sha256", "f" * 64),
        ("python_path", "/forged/python"),
        ("python_resolved_path", "/forged/python3"),
        ("python_size_bytes", 1),
        ("python_sha256", "f" * 64),
    ),
)
def test_in_sif_identities_are_exact(field: str, value: object) -> None:
    receipt = _passing()
    receipt["external_tcb"]["in_sif"][field] = value
    assert _reject(receipt).code == "E450"


@pytest.mark.parametrize(
    "path",
    (
        ("version_probe_process",),
        ("apptainer", "version_process"),
        ("in_sif", "driver_hash_process"),
        ("in_sif", "driver_stat_process"),
        ("in_sif", "python_hash_process"),
        ("in_sif", "python_stat_process"),
        ("in_sif", "python_resolve_process"),
        ("in_sif", "python_version_process"),
    ),
)
def test_probe_outputs_are_exact(path: tuple[str, ...]) -> None:
    receipt = _passing()
    process = receipt["external_tcb"]
    for name in path:
        process = process[name]
    process["stdout"] = _stream(b"forged\n")
    _reject(receipt)


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("capture_complete", False),
        ("timed_out", True),
        ("output_limit_exceeded", True),
        ("group_termination_attempted", True),
        ("exit_status", 1),
        ("interruption_signal", signal.SIGTERM),
        ("cwd", "/forged"),
        ("environment_sha256", "f" * 64),
        ("started_utc", "2026-07-29T11:59:59.000000Z"),
        ("ended_utc", "2026-07-29T12:00:02.000000Z"),
    ),
)
def test_passing_probe_controls_are_exact(field: str, value: object) -> None:
    receipt = _passing()
    process = receipt["external_tcb"]["apptainer"]["version_process"]
    process[field] = value
    receipt["probes"]["apptainer-version"] = process
    _reject(receipt)


def test_probe_journal_deep_equals_external_tcb() -> None:
    receipt = _passing()
    receipt["probes"]["apptainer-version"] = deepcopy(
        receipt["probes"]["apptainer-version"]
    )
    receipt["probes"]["apptainer-version"]["duration_ns"] += 1
    assert _reject(receipt).code == "E460"


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("sample_count", 0),
        ("read_errors", ["failed"]),
        ("thread_terminated", False),
        ("unexpected", [{"pid": 1}]),
        ("unexpected_overflow", True),
    ),
)
def test_continuous_monitor_is_required(field: str, value: object) -> None:
    receipt = _passing()
    receipt["exclusivity"]["monitor"][field] = value
    expected_code = "E202" if field == "sample_count" else "E330"
    assert _reject(receipt).code == expected_code


def test_process_census_must_be_canonically_ordered() -> None:
    receipt = _passing()
    receipt["exclusivity"]["pre_census"] = [
        {
            "cgroup": "0::/user.slice",
            "comm": "later",
            "gid": 1000,
            "pid": 2,
            "ppid": 1,
            "start_ticks": 20,
            "uid": 1000,
        },
        {
            "cgroup": "0::/user.slice",
            "comm": "earlier",
            "gid": 1000,
            "pid": 1,
            "ppid": 0,
            "start_ticks": 10,
            "uid": 1000,
        },
    ]
    assert _reject(receipt).code == "E330"


def test_endpoint_and_procfs_controls_are_required() -> None:
    receipt = _passing()
    receipt["network"]["endpoint_keys_present"] = ["CMADDR"]
    assert _reject(receipt).code == "E340"
    receipt = _passing()
    receipt["network"]["pre"]["ipv4_route"]["size_bytes"] = 0
    assert _reject(receipt).code == "E340"


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("campaign_root_mode_octal", "0755"),
        ("freshly_created", False),
        ("run_name", "../escape"),
    ),
)
def test_attempt_freshness_is_exact(field: str, value: object) -> None:
    receipt = _passing()
    receipt["attempt"][field] = value
    assert _reject(receipt).code == "E301"


def test_attempt_claim_and_contract_manifest_chain_are_exact() -> None:
    receipt = _passing()
    receipt["attempt"]["one_shot_claim"]["sha256"] = "f" * 64
    assert _reject(receipt).code == "E301"
    receipt = _passing()
    receipt["source"]["g1l_contract_manifest_record"]["sha256"] = "f" * 64
    assert _reject(receipt).code == "E310"


def test_strict_canonical_ascii_json_is_required() -> None:
    receipt = _passing()
    payload = _bytes(receipt)
    invalid = (
        payload + b"\n",
        json.dumps(receipt, indent=2).encode() + b"\n",
        b'{"schema":"a","schema":"b"}\n',
        payload[:-1],
        payload.replace(b'"run-001"', b'"\xc3\xa9"', 1),
    )
    for candidate in invalid:
        with pytest.raises(verify.ReceiptVerificationError):
            verify.verify_receipt_bytes(candidate)


def test_retained_failure_is_valid_and_nonadvancing() -> None:
    result = verify.verify_receipt_bytes(_bytes(_failure()))
    assert result["status"] == "verified-retained-failure"
    assert result["advances_to_d0"] is False


def test_retained_failure_accepts_only_exact_probe_prefix() -> None:
    receipt = _failure()
    process = _passing()["probes"]["apptainer-version"]
    process["exit_status"] = 1
    process["interruption_signal"] = signal.SIGTERM
    receipt["probes"] = {"apptainer-version": process}
    assert verify.verify_receipt_bytes(_bytes(receipt))["advances_to_d0"] is False
    receipt = _failure()
    receipt["probes"] = {"cslc-driver-hash": _passing()["probes"]["cslc-driver-hash"]}
    assert _reject(receipt).code == "E306"


def test_failure_cannot_grant_authorization() -> None:
    receipt = _failure()
    receipt["authorization"]["simulator_launch"] = True
    assert _reject(receipt).code == "E303"


def test_offline_api_never_executes_a_process(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        verify.subprocess,
        "run",
        lambda *_args, **_kwargs: pytest.fail("offline API ran a process"),
    )
    assert verify.verify_receipt_bytes(_bytes(_passing()))["advances_to_d0"] is True


def test_receipt_path_is_regular_and_nonsymlink(tmp_path: Path) -> None:
    path = tmp_path / "receipt.json"
    path.write_bytes(_bytes(_passing()))
    assert verify.verify_receipt_path(path)["advances_to_d0"] is True
    link = tmp_path / "link.json"
    try:
        link.symlink_to(path)
    except OSError:
        pytest.skip("symlink unavailable")
    with pytest.raises(verify.ReceiptVerificationError) as raised:
        verify.verify_receipt_path(link)
    assert raised.value.code == "E110"


def test_exact_digest_sidecar_is_required(tmp_path: Path) -> None:
    receipt_path, digest_path = _artifacts(tmp_path / "attempt", _passing())
    assert (
        verify.verify_receipt_artifacts(receipt_path, digest_path, same_host=False)[
            "advances_to_d0"
        ]
        is True
    )
    digest_path.write_text(f"{'f' * 64}  {verify.RECEIPT_NAME}\n", encoding="ascii")
    with pytest.raises(verify.ReceiptVerificationError) as raised:
        verify.verify_receipt_artifacts(receipt_path, digest_path, same_host=False)
    assert raised.value.code == "E111"


def test_digest_sidecar_name_is_exact(tmp_path: Path) -> None:
    receipt_path, digest_path = _artifacts(tmp_path / "attempt", _passing())
    renamed = digest_path.with_name("renamed.sha256")
    digest_path.rename(renamed)
    with pytest.raises(verify.ReceiptVerificationError) as raised:
        verify.verify_receipt_artifacts(receipt_path, renamed, same_host=False)
    assert raised.value.code == "E111"


def test_cli_pass_failure_and_required_digest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    observed = []
    monkeypatch.setattr(
        verify,
        "_verify_same_host_pass",
        lambda _receipt, path: observed.append(path),
    )
    path, digest = _artifacts(tmp_path / "pass", _passing())
    args = ["--receipt", str(path), "--receipt-sha256", str(digest)]
    assert verify.main(args) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "verified-qualified"
    assert observed == [path]
    path, digest = _artifacts(tmp_path / "fail", _failure())
    args = ["--receipt", str(path), "--receipt-sha256", str(digest)]
    assert verify.main(args) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "verified-retained-failure"
    assert observed != [path]
    assert verify.main(["--receipt", "missing"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Traceback" not in captured.err


def test_live_manifest_parser_fails_closed() -> None:
    for payload in (
        b'{"schema":"a","schema":"b"}\n{"mode":"100644"}\n',
        b'{ "schema":"a"}\n{"mode":"100644"}\n',
    ):
        with pytest.raises(verify.ReceiptVerificationError):
            verify._parse_live_source_manifest(payload)


def test_fixture_instances_are_independent() -> None:
    first, second = _passing(), _passing()
    first["authorization"]["timing_analysis"] = True
    assert second["authorization"]["timing_analysis"] is False


def test_sidecar_is_exact_ascii_lf(tmp_path: Path) -> None:
    receipt, digest = _artifacts(tmp_path / "attempt", _passing())
    assert os.linesep in {"\n", "\r\n"}
    assert digest.read_bytes().endswith(b"\n")
    assert b"\r" not in digest.read_bytes()
    assert receipt.read_bytes().endswith(b"\n")
