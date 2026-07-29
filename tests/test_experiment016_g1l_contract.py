from __future__ import annotations

import ast
import base64
from copy import deepcopy
import hashlib
import importlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import threading
import types

import pytest


if os.name == "nt" and "fcntl" not in sys.modules:
    _fcntl_stub = types.ModuleType("fcntl")
    _fcntl_stub.LOCK_EX = 2
    _fcntl_stub.LOCK_NB = 4
    _fcntl_stub.LOCK_UN = 8

    def _flock_stub(_descriptor: int, _operation: int) -> None:
        return None

    _fcntl_stub.flock = _flock_stub
    sys.modules["fcntl"] = _fcntl_stub


contract = importlib.import_module("experiments.016_generic_csl_backend.g1l_contract")
runner = importlib.import_module("tools.run_exp016_g1l_host_qualification")


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
ROOT = "/home/ubuntu/wafer-qeq-g1l"
CAMPAIGN = "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001"
START = "2026-07-29T12:00:00.000000Z"
END = "2026-07-29T12:00:01.000000Z"
BUILDCFG = (
    b"PACKAGE_NAME=apptainer\n"
    b"PACKAGE_VERSION=1.5.1\n"
    b"BUILDDIR=/build/apptainer-PhoUA6/apptainer-1.5.1/builddir\n"
    b"PREFIX=/usr\n"
    b"EXECPREFIX=/usr\n"
    b"BINDIR=/usr/bin\n"
    b"SBINDIR=/usr/sbin\n"
    b"LIBEXECDIR=/usr/libexec\n"
    b"DATAROOTDIR=/usr/share\n"
    b"DATADIR=/usr/share\n"
    b"SYSCONFDIR=/etc\n"
    b"SHAREDSTATEDIR=/usr/com\n"
    b"LOCALSTATEDIR=/var/lib\n"
    b"RUNSTATEDIR=/var/lib/run\n"
    b"INCLUDEDIR=/usr/include\n"
    b"DOCDIR=/usr/share/doc/apptainer\n"
    b"INFODIR=/usr/share/info\n"
    b"LIBDIR=/usr/lib\n"
    b"LOCALEDIR=/usr/share/locale\n"
    b"MANDIR=/usr/share/man\n"
    b"APPTAINER_CONFDIR=/etc/apptainer\n"
    b"SESSIONDIR=/var/lib/apptainer/mnt/session\n"
    b"PLUGIN_ROOTDIR=/usr/libexec/apptainer/plugin\n"
    b"APPTAINER_CONF_FILE=/etc/apptainer/apptainer.conf\n"
    b"APPTAINER_SUID_INSTALL=0\n"
)


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _stream(payload: bytes) -> dict[str, object]:
    return {
        "captured_base64": base64.b64encode(payload).decode("ascii"),
        "captured_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "total_bytes": len(payload),
        "truncated": False,
    }


def _literal_environment() -> dict[str, str]:
    return {
        "APPTAINER_CACHEDIR": f"{CAMPAIGN}/apptainer-cache",
        "APPTAINER_TMPDIR": f"{CAMPAIGN}/apptainer-tmp",
        "HOME": f"{CAMPAIGN}/home",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "TZ": "UTC",
    }


def _environment_sha256() -> str:
    return hashlib.sha256(_canonical(_literal_environment())).hexdigest()


def _process(
    argv: list[str],
    executable: str,
    stdout: bytes = b"",
) -> dict[str, object]:
    return {
        "argv": argv,
        "capture_complete": True,
        "cwd": CAMPAIGN,
        "duration_ns": 1_000_000,
        "ended_utc": END,
        "environment_sha256": _environment_sha256(),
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


def _container_process(
    arguments: list[str],
    stdout: bytes,
) -> dict[str, object]:
    return _process(
        [
            "apptainer",
            "exec",
            "--cleanenv",
            str(contract.SDK_SIF_PATH),
            *arguments,
        ],
        str(contract.APPTAINER_PATH),
        stdout,
    )


def _identity(
    path: str,
    size: int,
    digest: str,
    mode: str = "0755",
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


def _census_row(
    pid: int = 100,
    ppid: int = 1,
    start_ticks: int = 10,
) -> dict[str, object]:
    return {
        "cgroup": "/user.slice/user-1000.slice/user@1000.service/init.scope",
        "comm": "systemd",
        "gid": 1000,
        "pid": pid,
        "ppid": ppid,
        "start_ticks": start_ticks,
        "uid": 1000,
    }


def _network() -> dict[str, object]:
    result: dict[str, object] = {}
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


def _passing_receipt() -> dict[str, object]:
    probe_path = f"{ROOT}/{contract.VERSION_PROBE_REPOSITORY_PATH}"
    identity_program = (
        "import platform;"
        "print(platform.python_implementation(),platform.python_version())"
    )
    apptainer_version = _process(
        ["apptainer", "version"],
        str(contract.APPTAINER_PATH),
        contract.APPTAINER_VERSION_STDOUT,
    )
    apptainer_buildcfg = _process(
        ["apptainer", "buildcfg"],
        str(contract.APPTAINER_PATH),
        BUILDCFG,
    )
    driver_hash = _container_process(
        ["/usr/bin/sha256sum", str(contract.CSLC_DRIVER_INTERNAL_PATH)],
        (
            f"{contract.CSLC_DRIVER_SHA256}  {contract.CSLC_DRIVER_INTERNAL_PATH}\n"
        ).encode(),
    )
    driver_stat = _container_process(
        [
            "/usr/bin/stat",
            "-Lc",
            "%s %a",
            str(contract.CSLC_DRIVER_INTERNAL_PATH),
        ],
        (
            f"{contract.CSLC_DRIVER_SIZE_BYTES} {contract.CSLC_DRIVER_MODE_OCTAL}\n"
        ).encode(),
    )
    driver_version = _process(
        ["cslc-version-probe", "--version"],
        probe_path,
        contract.EXPECTED_CSLC_VERSION_STDOUT,
    )
    python_hash = _container_process(
        ["/usr/bin/sha256sum", str(contract.IN_SIF_PYTHON_PATH)],
        (f"{contract.IN_SIF_PYTHON_SHA256}  {contract.IN_SIF_PYTHON_PATH}\n").encode(),
    )
    python_stat = _container_process(
        [
            "/usr/bin/stat",
            "-Lc",
            "%s %a",
            str(contract.IN_SIF_PYTHON_PATH),
        ],
        (
            f"{contract.IN_SIF_PYTHON_SIZE_BYTES} {contract.IN_SIF_PYTHON_MODE_OCTAL}\n"
        ).encode(),
    )
    python_resolve = _container_process(
        ["/usr/bin/readlink", "-f", str(contract.IN_SIF_PYTHON_PATH)],
        f"{contract.IN_SIF_PYTHON_RESOLVED_PATH}\n".encode(),
    )
    python_identity = _container_process(
        [str(contract.IN_SIF_PYTHON_PATH), "-c", identity_program],
        contract.EXPECTED_IN_SIF_PYTHON.encode("ascii"),
    )
    in_sif = {
        "driver_hash_process": driver_hash,
        "driver_path": str(contract.CSLC_DRIVER_INTERNAL_PATH),
        "driver_sha256": contract.CSLC_DRIVER_SHA256,
        "driver_size_bytes": contract.CSLC_DRIVER_SIZE_BYTES,
        "driver_stat_process": driver_stat,
        "python_hash_process": python_hash,
        "python_path": str(contract.IN_SIF_PYTHON_PATH),
        "python_resolve_process": python_resolve,
        "python_resolved_path": str(contract.IN_SIF_PYTHON_RESOLVED_PATH),
        "python_sha256": contract.IN_SIF_PYTHON_SHA256,
        "python_size_bytes": contract.IN_SIF_PYTHON_SIZE_BYTES,
        "python_stat_process": python_stat,
        "python_version_process": python_identity,
    }
    apptainer = {
        "buildcfg_process": apptainer_buildcfg,
        "config_files": [
            _identity(
                "/etc/apptainer/apptainer.conf",
                1,
                "7" * 64,
                "0644",
            )
        ],
        "dynamic_libraries": [
            _identity("/lib/x86_64-linux-gnu/libc.so.6", 1, "8" * 64)
        ],
        "executable": _identity(
            str(contract.APPTAINER_PATH),
            contract.APPTAINER_SIZE_BYTES,
            contract.APPTAINER_SHA256,
        ),
        "helper_files": [_identity("/usr/libexec/apptainer/bin/starter", 1, "9" * 64)],
        "version_process": apptainer_version,
    }
    tcb = {
        "apptainer": apptainer,
        "cs_python": _identity(
            str(contract.CS_PYTHON_PATH),
            contract.CS_PYTHON_SIZE_BYTES,
            contract.CS_PYTHON_SHA256,
        ),
        "cslc": _identity(
            str(contract.CSLC_PATH),
            contract.CSLC_SIZE_BYTES,
            contract.CSLC_SHA256,
        ),
        "in_sif": in_sif,
        "sdk_debug_shell": _identity(
            str(contract.SDK_DEBUG_SHELL_PATH),
            contract.SDK_DEBUG_SHELL_SIZE_BYTES,
            contract.SDK_DEBUG_SHELL_SHA256,
        ),
        "sdk_directory": {
            "path": str(contract.SDK_DIRECTORY),
            "sif_candidates": [contract.SDK_SIF_NAME],
        },
        "sdk_sif": _identity(
            str(contract.SDK_SIF_PATH),
            contract.SDK_SIF_SIZE_BYTES,
            contract.SDK_SIF_SHA256,
        ),
        "version_probe": _identity(
            probe_path,
            contract.VERSION_PROBE_SIZE_BYTES,
            contract.VERSION_PROBE_SHA256,
        ),
        "version_probe_interpreter": _identity(
            str(contract.VERSION_PROBE_INTERPRETER_PATH),
            contract.VERSION_PROBE_INTERPRETER_SIZE_BYTES,
            contract.VERSION_PROBE_INTERPRETER_SHA256,
        ),
        "version_probe_process": driver_version,
    }
    probes = dict(
        zip(
            contract.PROBE_ORDER,
            (
                apptainer_version,
                apptainer_buildcfg,
                driver_hash,
                driver_stat,
                driver_version,
                python_hash,
                python_stat,
                python_resolve,
                python_identity,
            ),
            strict=True,
        )
    )
    contract_sha = "a" * 64
    contract_size = 18_431
    claim = b"waferqeq-exp016-g1l-attempt-v1 run-001\n"
    census = [_census_row()]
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
            "qualification_class": contract.QUALIFICATION_CLASS,
            "run_name": "run-001",
            "started_utc": START,
        },
        "authorization": dict(contract.AUTHORIZATION_FALSE),
        "contract": {
            "mode_octal": "0644",
            "path": contract.FROZEN_CONTRACT_REPOSITORY_PATH,
            "resolved_path": (f"{ROOT}/{contract.FROZEN_CONTRACT_REPOSITORY_PATH}"),
            "sha256": contract_sha,
            "size_bytes": contract_size,
        },
        "dependencies": {
            "installed_versions": dict(contract.EXPECTED_DEPENDENCIES),
            "lock_files": [
                {
                    "path": "requirements/linux-py312-dev-formal.txt",
                    "sha256": "b" * 64,
                    "size_bytes": 100,
                },
                {
                    "path": ("requirements/linux-py312-runtime-constraints.txt"),
                    "sha256": "c" * 64,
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
            "post_census": deepcopy(census),
            "pre_census": census,
            "unexpected_post": [],
            "unexpected_pre": [],
        },
        "external_tcb": tcb,
        "host": {
            "architecture": contract.EXPECTED_ARCHITECTURE,
            "hostname": "ip-172-31-47-234",
            "os_id": contract.EXPECTED_OS_ID,
            "os_release_sha256": contract.EXPECTED_OS_RELEASE_SHA256,
            "os_version_id": contract.EXPECTED_OS_VERSION_ID,
            "python": contract.EXPECTED_HOST_PYTHON,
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
            "next_gate": contract.NEXT_GATE,
            "reason_codes": [],
            "status": contract.PASS_STATUS,
        },
        "probes": probes,
        "schema": contract.RECEIPT_SCHEMA,
        "source": {
            "clean": True,
            "exact_tags": [contract.EXPECTED_SOURCE_TAG],
            "g0_is_ancestor": True,
            "g0_parent_commit": contract.G0_PARENT_COMMIT,
            "g0_parent_tag": contract.G0_PARENT_TAG,
            "g1l_contract_manifest_record": {
                "mode": "100644",
                "path": contract.FROZEN_CONTRACT_REPOSITORY_PATH,
                "sha256": contract_sha,
                "size_bytes": contract_size,
            },
            "head": "d" * 40,
            "origin": contract.EXPECTED_ORIGIN,
            "parent_g1_is_ancestor": True,
            "parent_g1_source_commit": contract.PARENT_G1_SOURCE_COMMIT,
            "parent_g1_source_tag": contract.PARENT_G1_SOURCE_TAG,
            "parent_g1_source_tag_object": (contract.PARENT_G1_SOURCE_TAG_OBJECT),
            "repository_root": ROOT,
            "requested_source_tag": contract.EXPECTED_SOURCE_TAG,
            "source_gate_contract_path": (
                contract.SOURCE_GATE_CONTRACT_REPOSITORY_PATH
            ),
            "source_gate_contract_sha256": "1" * 64,
            "source_gate_receipt_sha256": "2" * 64,
            "source_gate_status": "qualified",
            "source_manifest_entry_count": 222,
            "source_manifest_path": contract.SOURCE_MANIFEST_REPOSITORY_PATH,
            "source_manifest_records_sha256": "3" * 64,
            "source_manifest_sha256": "4" * 64,
            "source_manifest_size_bytes": 12_345,
            "source_manifest_workspace_equal": True,
            "source_tag_object": "5" * 40,
            "source_tag_points_to_head": True,
            "tree": "6" * 40,
        },
        "version": contract.RECEIPT_VERSION,
    }


def _claim() -> dict[str, object]:
    payload = b"waferqeq-exp016-g1l-attempt-v1 run-001\n"
    return {
        "mode_octal": "0600",
        "path": f"{CAMPAIGN}/attempt.claim",
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _failure_receipt(
    monkeypatch: pytest.MonkeyPatch,
    probes: dict[str, object],
) -> dict[str, object]:
    monkeypatch.setattr(runner, "_utc_now", lambda: END)
    return runner._failure_receipt(
        run_name="run-001",
        run_root=PurePosixPath(CAMPAIGN),
        started_utc=START,
        error=runner.G1LQualificationError(
            "collector-interrupted",
            "collector",
            "collector interrupted",
        ),
        facts={"attempt_claim": _claim(), "probes": probes},
    )


def test_frozen_contract_has_exact_nine_probe_plan() -> None:
    frozen = json.loads(
        (
            REPOSITORY_ROOT / "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"
        ).read_text(encoding="utf-8")
    )

    runner._validate_frozen_contract(frozen)

    plan = runner._expected_probe_plan()
    assert frozen["probe_plan"] == plan
    assert len(plan["commands"]) == 9
    assert tuple(command["id"] for command in plan["commands"]) == (
        contract.PROBE_ORDER
    )
    assert len({tuple(command["actual_argv"]) for command in plan["commands"]}) == 9


def test_complete_passing_fixture_is_canonical_and_valid() -> None:
    receipt = _passing_receipt()
    payload = contract.canonical_json_bytes(receipt) + b"\n"

    loaded = contract.load_receipt_bytes(payload)

    assert loaded["outcome"]["g1l_qualified"] is True
    assert loaded["exclusivity"]["pre_census"][0]["cgroup"].endswith("/init.scope")
    assert loaded["exclusivity"]["monitor"]["sample_count"] == 2
    assert (
        loaded["source"]["g1l_contract_manifest_record"]["sha256"]
        == loaded["contract"]["sha256"]
    )
    assert all(
        process["cwd"] == CAMPAIGN
        and process["environment_sha256"] == _environment_sha256()
        and START <= process["started_utc"] <= process["ended_utc"] <= END
        for process in loaded["probes"].values()
    )


def test_early_failure_retains_empty_probe_prefix(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    receipt = _failure_receipt(monkeypatch, {})

    loaded = contract.load_receipt_bytes(contract.canonical_json_bytes(receipt) + b"\n")

    assert loaded["probes"] == {}
    assert loaded["outcome"]["status"] == contract.FAIL_STATUS


def test_interrupted_process_is_appended_before_validation_and_retained(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    partial = b"partial output"
    result = runner.BoundedProcessResult(
        started_utc=START,
        ended_utc=END,
        duration_ns=1,
        exit_status=-15,
        stdout=partial,
        stderr=b"",
        stdout_total_bytes=len(partial),
        stderr_total_bytes=0,
        stdout_sha256=hashlib.sha256(partial).hexdigest(),
        stderr_sha256=hashlib.sha256(b"").hexdigest(),
        stdout_truncated=False,
        stderr_truncated=False,
        timed_out=False,
        output_limit_exceeded=False,
        capture_complete=False,
        group_termination_attempted=True,
        group_termination_result="sigterm-process-group-exited",
        interruption_signal=15,
    )

    def interrupted_runner(
        _argv: tuple[str, ...],
        _executable: Path,
        _cwd: Path,
        _timeout_seconds: int,
        _max_output_bytes: int,
        _environment: dict[str, str],
    ) -> runner.BoundedProcessResult:
        return result

    journal: dict[str, object] = {}
    with pytest.raises(
        runner.G1LQualificationError,
        match="signal 15",
    ):
        runner._run_checked(
            ("apptainer", "version"),
            Path(sys.executable),
            PurePosixPath(CAMPAIGN),
            _literal_environment(),
            journal=journal,
            probe_id=contract.PROBE_ORDER[0],
            runner=interrupted_runner,
        )
    journal[contract.PROBE_ORDER[0]]["executable"] = str(contract.APPTAINER_PATH)

    receipt = _failure_receipt(monkeypatch, journal)
    contract.validate_receipt(receipt)

    retained = receipt["probes"][contract.PROBE_ORDER[0]]
    assert retained["interruption_signal"] == 15
    assert retained["group_termination_attempted"] is True


@pytest.mark.parametrize(
    "mutation",
    (
        "process-cwd",
        "process-environment",
        "process-start-time",
        "process-end-time",
        "census-cgroup",
        "monitor-interval",
        "monitor-unexpected",
        "contract-manifest-chain",
        "file-ctime",
        "file-nlink",
        "file-mode",
        "probe-journal",
        "source-manifest-equality",
    ),
)
def test_passing_receipt_mutations_are_rejected(mutation: str) -> None:
    receipt = deepcopy(_passing_receipt())
    contract.validate_receipt(receipt)

    if mutation == "process-cwd":
        receipt["probes"]["apptainer-version"]["cwd"] = "/tmp"
    elif mutation == "process-environment":
        receipt["probes"]["apptainer-version"]["environment_sha256"] = "f" * 64
    elif mutation == "process-start-time":
        receipt["probes"]["apptainer-version"]["started_utc"] = (
            "2026-07-29T11:59:59.999999Z"
        )
    elif mutation == "process-end-time":
        receipt["probes"]["apptainer-version"]["ended_utc"] = (
            "2026-07-29T12:00:01.000001Z"
        )
    elif mutation == "census-cgroup":
        receipt["exclusivity"]["pre_census"][0].pop("cgroup")
    elif mutation == "monitor-interval":
        receipt["exclusivity"]["monitor"]["interval_milliseconds"] = 51
    elif mutation == "monitor-unexpected":
        receipt["exclusivity"]["monitor"]["unexpected"] = [_census_row(200)]
    elif mutation == "contract-manifest-chain":
        receipt["source"]["g1l_contract_manifest_record"]["sha256"] = "f" * 64
    elif mutation == "file-ctime":
        receipt["external_tcb"]["sdk_sif"]["ctime_ns"] = True
    elif mutation == "file-nlink":
        receipt["external_tcb"]["sdk_sif"]["nlink"] = 0
    elif mutation == "file-mode":
        receipt["external_tcb"]["sdk_sif"]["mode_octal"] = "0775"
    elif mutation == "probe-journal":
        receipt["probes"].pop(contract.PROBE_ORDER[-1])
    else:
        receipt["source"]["source_manifest_workspace_equal"] = False

    with pytest.raises(contract.G1LContractError):
        contract.validate_receipt(receipt)


class _UnlimitedStream:
    def __init__(self) -> None:
        self.calls = 0
        self.closed = False

    def read(self, size: int) -> bytes:
        self.calls += 1
        return b"x" * size

    def close(self) -> None:
        self.closed = True


def test_stream_capture_stops_promptly_at_overflow() -> None:
    overflow = threading.Event()
    stream = _UnlimitedStream()
    capture = runner._StreamCapture(
        contract.MAX_RETAINED_STREAM_CAPTURE_BYTES,
        overflow,
    )

    capture.read_from(stream)
    prefix, total, _digest, truncated, complete = capture.snapshot()

    assert stream.closed is True
    assert overflow.is_set()
    assert stream.calls == 17
    assert len(prefix) == contract.MAX_RETAINED_STREAM_CAPTURE_BYTES
    assert total == 17 * 65_536
    assert total < contract.MAX_RETAINED_STREAM_TOTAL_BYTES
    assert truncated is True
    assert complete is False


def test_postflight_unions_all_remaining_descendants(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    census = [
        _census_row(pid=100, ppid=1, start_ticks=1),
        _census_row(pid=101, ppid=100, start_ticks=2),
        _census_row(pid=102, ppid=101, start_ticks=3),
        _census_row(pid=200, ppid=1, start_ticks=4),
    ]
    captured: dict[str, object] = {}

    def fake_persist(**kwargs: object) -> object:
        captured.update(kwargs)
        return kwargs["terminal_error"]

    monkeypatch.setattr(runner.os, "getpid", lambda: 100)
    monkeypatch.setattr(runner, "_process_census", lambda: census)
    monkeypatch.setattr(runner, "_unexpected_same_uid", lambda _rows: [])
    monkeypatch.setattr(runner, "_persist_terminal_receipt", fake_persist)
    facts = {
        "exclusivity": {
            "cleanup_verified": True,
            "post_census": [],
            "unexpected_post": [],
        }
    }

    result = runner._postflight_and_persist(
        run_name="run-001",
        run_root=PurePosixPath(CAMPAIGN),
        receipt_path=PurePosixPath(f"{CAMPAIGN}/{runner.RECEIPT_NAME}"),
        digest_path=PurePosixPath(f"{CAMPAIGN}/{runner.RECEIPT_DIGEST_NAME}"),
        started_utc=START,
        facts=facts,
        lock_descriptor=123,
        process_monitor=None,
        terminal_error=None,
        deferred=runner._DeferredTerminationSignals(),
    )

    assert {row["pid"] for row in facts["exclusivity"]["unexpected_post"]} == {
        101,
        102,
    }
    assert facts["exclusivity"]["cleanup_verified"] is False
    assert result.code == "cleanup-process-residue"
    assert captured["terminal_error"] is result


def test_collector_has_no_vendor_runtime_import_or_direct_wrapper_call() -> None:
    source = Path(runner.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports: list[str] = []
    probe_ids: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.append(node.module or "")
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "_run_checked"
        ):
            for keyword in node.keywords:
                if (
                    keyword.arg == "probe_id"
                    and isinstance(keyword.value, ast.Constant)
                    and isinstance(keyword.value.value, str)
                ):
                    probe_ids.append(keyword.value.value)

    assert all(
        name != "cerebras" and not name.startswith("cerebras.") for name in imports
    )
    assert len(probe_ids) == len(contract.PROBE_ORDER)
    assert set(probe_ids) == set(contract.PROBE_ORDER)
    forbidden_executables = {
        str(contract.CSLC_PATH),
        str(contract.CS_PYTHON_PATH),
        str(contract.SDK_DEBUG_SHELL_PATH),
    }
    for command in runner._expected_probe_plan()["commands"]:
        assert command["actual_argv"][0] not in forbidden_executables
        assert command["actual_argv"][0] in {
            str(contract.APPTAINER_PATH),
            f"{{repository_root}}/{contract.VERSION_PROBE_REPOSITORY_PATH}",
        }
    assert "SdkRuntime(" not in source
    assert "FabricSimulator(" not in source
