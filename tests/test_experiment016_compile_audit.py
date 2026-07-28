from __future__ import annotations

import base64
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import struct
import sys

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_compile_audit_tests",
    EXPERIMENT / "__init__.py",
    submodule_search_locations=[str(EXPERIMENT)],
)
assert SPEC is not None and SPEC.loader is not None
WQ = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = WQ
SPEC.loader.exec_module(WQ)
AUDIT = importlib.import_module(f"{SPEC.name}.audit_compile")
EMIT = importlib.import_module(f"{SPEC.name}.emit_line_image")


def _align(value: int, alignment: int = 8) -> int:
    return (value + alignment - 1) // alignment * alignment


def _line_colors(
    px: int,
    *,
    wrong_route: bool = False,
) -> list[dict[str, object]]:
    ids = AUDIT._expected_line_color_ids(px)
    roles = {
        "receive_west": (
            ["west"] if px > 0 else [],
            ["ramp"] if px > 0 else [],
        ),
        "send_east": (
            ["ramp"] if px < 2 else [],
            ["east"] if px < 2 else [],
        ),
        "receive_east": (
            ["east"] if px < 2 else [],
            ["ramp"] if px < 2 else [],
        ),
        "send_west": (
            ["ramp"] if px > 0 else [],
            ["west"] if px > 0 else [],
        ),
    }
    names = {
        "receive_west": "c_receive_west",
        "send_east": "c_send_east",
        "receive_east": "c_receive_east",
        "send_west": "c_send_west",
    }
    records: dict[int, dict[str, object]] = {}
    for role, color_id in ids.items():
        receive, transmit = roles[role]
        if wrong_route and px == 1 and role == "send_east":
            transmit = ["west"]
        item: dict[str, object] = {
            "id": color_id,
            "known_names": [names[role]],
        }
        if receive:
            item["rx"] = receive
        if transmit:
            item["tx"] = transmit
        records[color_id] = item
    records[8] = {
        "id": 8,
        "rx": ["west"],
        "tx": ["east"],
        "pos1": {"rx": "ramp"},
        "known_names": ["reduce_mod.C_ROUTE"],
    }
    records[21] = {
        "id": 21,
        "rx": ["ramp"],
        "tx": ["east"],
        "known_names": ["sys_mod.MEMCPYD2H_DATA"],
    }
    records[22] = {
        "id": 22,
        "rx": ["west"],
        "tx": ["ramp", "east"],
        "known_names": ["sys_mod.RXCOMMAND"],
    }
    records[23] = {
        "id": 23,
        "rx": ["west"],
        "tx": ["ramp", "east"],
        "known_names": ["sys_mod.MEMCPYH2D_DATA"],
    }
    return [records[color_id] for color_id in sorted(records)]


def _string_table(names: list[str]) -> tuple[bytes, dict[str, int]]:
    payload = bytearray(b"\0")
    offsets: dict[str, int] = {"": 0}
    for name in names:
        if name in offsets:
            continue
        offsets[name] = len(payload)
        payload.extend(name.encode("utf-8"))
        payload.append(0)
    return bytes(payload), offsets


def _elf64(
    px: int,
    *,
    machine: int = 248,
    high_memory: bool = False,
    wrong_queue: bool = False,
    wrong_route: bool = False,
    wrong_task: bool = False,
) -> bytes:
    debug = AUDIT._canonical_json_bytes(
        {
            "filename": "./pe.csl",
            "color_info": _line_colors(px, wrong_route=wrong_route),
        }
    )
    symbol_names = [
        "program",
        "arena",
        "status",
        "trace",
        "reset_and_validate",
        "run_program",
        "trampoline.generic_send_task",
        "trampoline.generic_receive_task",
        "trampoline.generic_stage_task",
        "__dsr_lowmeminit_0",
        "__dsr_lowmeminit_1",
        "__dsr_lowmeminit_2",
        "__dsr_lowmeminit_3",
    ]
    strtab, symbol_offsets = _string_table(symbol_names)
    section_names = [
        ".pe_debug_info",
        ".symtab",
        ".shstrtab",
        ".strtab",
        ".data.lo",
        ".text",
        ".data",
        ".bss",
        ".task_table",
        ".data.hi",
        ".active_ival",
        ".blocked_ut_ival",
        ".fabric_routes",
        ".fabric_switches",
        ".ce_in_q",
        ".ce_out_q",
        ".note",
        ".filters",
    ]
    shstrtab, section_offsets = _string_table(section_names)

    data_lo_address = 0
    text_address = 64
    text_size = 35_000 if high_memory else 1_000
    data_address = text_address + text_size
    data_size = 1_000
    bss_address = data_address + data_size
    bss_size = 2_000
    task_address = bss_address + bss_size
    task_size = 1_024
    high_watermark = task_address + task_size

    symbols: list[tuple[str, int, int, int, int]] = [
        ("", 0, 0, 0, 0),
        ("program", 0x11, 8, bss_address, 256),
        ("arena", 0x11, 8, bss_address + 256, 32),
        ("status", 0x11, 8, bss_address + 288, 64),
        ("trace", 0x11, 8, bss_address + 352, 512),
        ("reset_and_validate", 0x12, 6, text_address + 32, 64),
        ("run_program", 0x12, 6, text_address + 128, 64),
        (
            "trampoline.generic_send_task",
            0x02,
            9,
            task_address + (13 if wrong_task else 14) * 16,
            16,
        ),
        (
            "trampoline.generic_receive_task",
            0x02,
            9,
            task_address + 15 * 16,
            16,
        ),
        (
            "trampoline.generic_stage_task",
            0x02,
            9,
            task_address + 16 * 16,
            16,
        ),
        ("__dsr_lowmeminit_0", 0x01, 5, 0, 8),
        ("__dsr_lowmeminit_1", 0x01, 5, 8, 8),
        ("__dsr_lowmeminit_2", 0x01, 5, 16, 8),
        ("__dsr_lowmeminit_3", 0x01, 5, 24, 8),
    ]
    symtab = bytearray()
    for name, info, section_index, value, size in symbols:
        symtab.extend(
            struct.pack(
                "<IBBHQQ",
                symbol_offsets.get(name, 0),
                info,
                0,
                section_index,
                value,
                size,
            )
        )

    ids = AUDIT._expected_line_color_ids(px)
    input_words = [0x40, 16] * 7
    input_words[3 * 2] = 0x40 | ids["receive_west"]
    input_words[4 * 2] = 0x40 | ids["receive_east"]
    output_words = [0] * 7
    output_words[3] = ids["send_east"] << 4
    output_words[4] = ids["send_west"] << 4
    if wrong_queue and px == 1:
        input_words[3 * 2] ^= 1

    # name, type, flags, address, payload, memory size, link, entry size
    sections: list[
        tuple[str, int, int, int, bytes, int, int, int]
    ] = [
        ("", 0, 0, 0, b"", 0, 0, 0),
        (".pe_debug_info", 1, 0, 0, debug, len(debug), 0, 0),
        (".symtab", 2, 0, 0, bytes(symtab), len(symtab), 4, 24),
        (".shstrtab", 3, 0, 0, shstrtab, len(shstrtab), 0, 0),
        (".strtab", 3, 0, 0, strtab, len(strtab), 0, 0),
        (".data.lo", 1, 3, data_lo_address, b"\0" * 64, 64, 0, 0),
        (".text", 1, 6, text_address, b"\x90" * text_size, text_size, 0, 0),
        (".data", 1, 3, data_address, b"\0" * data_size, data_size, 0, 0),
        (".bss", 8, 3, bss_address, b"", bss_size, 0, 0),
        (
            ".task_table",
            1,
            6,
            task_address,
            b"\0" * task_size,
            task_size,
            0,
            0,
        ),
        (".data.hi", 1, 6, high_watermark, b"", 0, 0, 0),
        (".active_ival", 1, 6, 64_524, b"\0" * 4, 4, 0, 0),
        (".blocked_ut_ival", 1, 6, 64_516, b"\0" * 4, 4, 0, 0),
        (".fabric_routes", 1, 6, 63_488, b"\0" * 48, 48, 0, 0),
        (
            ".fabric_switches",
            1,
            6,
            63_744,
            b"\0" * 192,
            192,
            0,
            0,
        ),
        (
            ".ce_in_q",
            1,
            6,
            63_360,
            struct.pack("<14H", *input_words),
            28,
            0,
            0,
        ),
        (
            ".ce_out_q",
            1,
            6,
            63_232,
            struct.pack("<7H", *output_words),
            14,
            0,
            0,
        ),
        (
            ".note",
            7,
            0,
            0,
            struct.pack("<III", 9, 8, 1)
            + b"Cerebras\0\0\0\0"
            + struct.pack("<II", 10, 3),
            32,
            0,
            0,
        ),
        (".filters", 1, 0, 0, b"", 0, 0, 0),
    ]

    payload = bytearray(b"\0" * 64)
    offsets: list[int] = []
    for _name, section_type, _flags, _address, data, _size, _link, _entry in (
        sections
    ):
        if section_type == 8:
            offsets.append(len(payload))
            continue
        aligned = _align(len(payload))
        payload.extend(b"\0" * (aligned - len(payload)))
        offsets.append(len(payload))
        payload.extend(data)
    section_table_offset = _align(len(payload))
    payload.extend(b"\0" * (section_table_offset - len(payload)))
    for index, section in enumerate(sections):
        name, section_type, flags, address, _data, size, link, entry = section
        payload.extend(
            struct.pack(
                "<IIQQQQIIQQ",
                section_offsets.get(name, 0),
                section_type,
                flags,
                address,
                offsets[index],
                size,
                link,
                0,
                8,
                entry,
            )
        )
    ident = b"\x7fELF\x02\x01\x01" + b"\0" * 9
    header = struct.pack(
        "<HHIQQQIHHHHHH",
        2,
        machine,
        1,
        0,
        0,
        section_table_offset,
        0,
        64,
        56,
        0,
        64,
        len(sections),
        3,
    )
    payload[:64] = ident + header
    return bytes(payload)


def _rpc_payload(*, missing_symbol: bool = False) -> bytes:
    records: list[dict[str, object]] = []
    for symbol_id, (name, symbol_name, kind, type_name) in enumerate(
        AUDIT.EXPECTED_RPC_SYMBOLS,
        start=1,
    ):
        if missing_symbol and name == "trace":
            continue
        item: dict[str, object] = {
            "id": symbol_id,
            "kind": kind,
            "name": name,
            "sym_name": symbol_name,
            "type": type_name,
        }
        if kind == "Var":
            item["immutable"] = 0
        records.append(item)
    return AUDIT._canonical_json_bytes({"rpc_symbols": records}) + b"\n"


def _process(stdout: bytes = b"", stderr: bytes = b"") -> dict[str, object]:
    def stream(payload: bytes) -> dict[str, object]:
        return {
            "captured_base64": base64.b64encode(payload).decode("ascii"),
            "captured_bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "total_bytes": len(payload),
            "truncated": False,
        }

    return {
        "capture_complete": True,
        "duration_ns": 1,
        "ended_utc": "2026-07-26T12:00:00.000001Z",
        "exit_status": 0,
        "group_termination_attempted": False,
        "group_termination_result": "not-needed",
        "output_limit_exceeded": False,
        "started_utc": "2026-07-26T12:00:00.000000Z",
        "stderr": stream(stderr),
        "stdout": stream(stdout),
        "timed_out": False,
    }


def _identity_record(identity: object) -> dict[str, object]:
    return {
        "available": True,
        "device": identity.device,
        "error": None,
        "inode": identity.inode,
        "mtime_ns": identity.mtime_ns,
        "sha256": identity.sha256,
        "size_bytes": identity.size_bytes,
    }


def _file_records(facts: tuple[object, ...]) -> list[dict[str, object]]:
    return [
        {
            "path": item.relative_path,
            "sha256": item.sha256,
            "size_bytes": item.size_bytes,
        }
        for item in facts
    ]


def _bindings(tmp_path: Path) -> object:
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    files = {
        "cslc": b"synthetic-cslc",
        "cslc-version-probe": b"synthetic-cslc-version-probe",
        "cs_python": b"synthetic-cs-python",
        "sdk.sif": b"synthetic-sdk",
    }
    for name, payload in files.items():
        (sdk / name).write_bytes(payload)
    cslc = AUDIT._exact_file_identity(sdk / "cslc", parent=sdk)
    version_probe = AUDIT._exact_file_identity(
        sdk / "cslc-version-probe", parent=sdk
    )
    cs_python = AUDIT._exact_file_identity(sdk / "cs_python", parent=sdk)
    sif = AUDIT._exact_file_identity(sdk / "sdk.sif", parent=sdk)
    auditor = AUDIT._exact_file_identity(
        EXPERIMENT / "audit_compile.py",
        parent=REPO,
    )
    runtime_path = EXPERIMENT / "runtime_untimed.py"
    runtime = AUDIT._exact_file_identity(
        runtime_path if runtime_path.exists() else EXPERIMENT / "run_line.py",
        parent=REPO,
    )
    return AUDIT._AuditBindings(
        git=AUDIT._GitIdentity(repository_root=REPO, head="a" * 40),
        sdk_sif=sif,
        cslc=cslc,
        version_probe=version_probe,
        version_probe_arguments=AUDIT.EXPECTED_VERSION_PROBE_ARGUMENTS,
        version_probe_internal_path=AUDIT.CSLC_DRIVER_INTERNAL_PATH,
        cs_python=cs_python,
        auditor_module=auditor,
        runtime_module=runtime,
        expected_version_stdout=AUDIT.EXPECTED_CSLC_VERSION_STDOUT,
    )


def _write_output(
    output: Path,
    *,
    machine: int = 248,
    high_memory: bool = False,
    missing_rpc: bool = False,
    wrong_queue: bool = False,
    wrong_route: bool = False,
    wrong_task: bool = False,
    wrong_params: bool = False,
) -> None:
    (output / "bin").mkdir(parents=True)
    (output / "east").mkdir()
    (output / "east/bin").mkdir()
    (output / "west").mkdir()
    (output / "west/bin").mkdir()
    params = {
        "width": "4" if wrong_params else "3",
        "height": "1",
        "REDUCE_COLOR_ID": "8",
    }
    (output / "out.json").write_bytes(
        AUDIT._canonical_json_bytes({"params": params, "colors": {}}) + b"\n"
    )
    (output / "bin/out_rpc.json").write_bytes(
        _rpc_payload(missing_symbol=missing_rpc)
    )
    for px in range(3):
        (output / f"bin/out_{px}_0.elf").write_bytes(
            _elf64(
                px,
                machine=machine,
                high_memory=high_memory,
                wrong_queue=wrong_queue,
                wrong_route=wrong_route,
                wrong_task=wrong_task,
            )
        )
    east_params = {
        "height": "1",
        "width_east_buf": "0",
        "num_mux": "1",
    }
    west_params = {
        "height": "1",
        "width_west_buf": "0",
        "num_demux": "1",
    }
    (output / "east/out.json").write_bytes(
        AUDIT._canonical_json_bytes({"params": east_params, "colors": {}})
        + b"\n"
    )
    (output / "west/out.json").write_bytes(
        AUDIT._canonical_json_bytes({"params": west_params, "colors": {}})
        + b"\n"
    )


def _build_run(
    tmp_path: Path,
    **output_options: object,
) -> tuple[Path, object]:
    bindings = _bindings(tmp_path)
    run_root = tmp_path / "run"
    run_root.mkdir()
    package = run_root / "source-package"
    EMIT.emit_source_package(package)
    _write_output(package / "out", **output_options)

    source_facts = AUDIT._source_closure_facts(REPO)
    package_snapshot = AUDIT._inventory_tree(
        package,
        exclude_top_level=frozenset({"out"}),
    )
    output_snapshot = AUDIT._inventory_tree(package / "out")
    wrapper = AUDIT._exact_file_identity(
        EXPERIMENT / "compile_development.py",
        parent=REPO,
    )
    identity = _identity_record(bindings.cslc)
    assert bindings.version_probe is not None
    probe_identity = _identity_record(bindings.version_probe)
    receipt = {
        "compiler": {
            "compile_launcher": {
                "identity_after_compile": identity,
                "identity_after_probe": identity,
                "identity_before": identity,
                "requested_path": str(bindings.cslc.path),
                "resolved_path": str(bindings.cslc.path),
            },
            "version_probe": {
                "host_launcher_argv": [
                    "cslc-version-probe",
                    *bindings.version_probe_arguments,
                ],
                "identity_after_compile": probe_identity,
                "identity_after_probe": probe_identity,
                "identity_before": probe_identity,
                "internal_target_path": bindings.version_probe_internal_path,
                "process": _process(stdout=AUDIT.EXPECTED_CSLC_VERSION_STDOUT),
                "requested_path": str(bindings.version_probe.path),
                "resolved_path": str(bindings.version_probe.path),
                "target_argv": [
                    bindings.version_probe_internal_path,
                    *bindings.version_probe_arguments,
                ],
            },
        },
        "compiled_output": {
            "exists": True,
            "files": _file_records(output_snapshot.files),
            "integrity_error": None,
            "relative_root": "source-package/out",
            "total_bytes": output_snapshot.total_bytes,
            "tree_sha256": output_snapshot.file_tree_sha256,
            "valid": True,
        },
        "host": {},
        "integrity": {
            "compiler_unchanged": True,
            "compiler_version_probe_unchanged": True,
            "package_integrity_error": None,
            "package_tree_sha256_after": package_snapshot.file_tree_sha256,
            "source_closure_sha256_after": AUDIT._file_tree_digest(source_facts),
            "source_package_unchanged": True,
            "source_unchanged": True,
        },
        "invocation": {
            "argv": list(AUDIT.DOCUMENTED_ARGV),
            "limits": {
                "max_stream_bytes_per_stream": 4096,
                "max_tree_bytes": AUDIT.MAX_TREE_BYTES,
                "max_tree_entries": AUDIT.MAX_TREE_ENTRIES,
                "timeout_seconds": 60,
            },
            "process": _process(stdout=b"compile ok\n"),
            "shell": False,
            "working_directory": "source-package",
        },
        "outcome": "compile-succeeded-development-only",
        "receipt_schema": AUDIT.RECEIPT_SCHEMA,
        "receipt_version": AUDIT.RECEIPT_VERSION,
        "source": {
            "closure_sha256": AUDIT._file_tree_digest(source_facts),
            "device_program_sha256": AUDIT.FROZEN_DEVICE_PROGRAM_SHA256,
            "files": _file_records(source_facts),
            "image_sha256": AUDIT.FROZEN_IMAGE_SHA256,
            "package_bytes": package_snapshot.total_bytes,
            "package_manifest_sha256": (
                AUDIT.FROZEN_PACKAGE_MANIFEST_SHA256
            ),
            "package_tree_sha256": package_snapshot.file_tree_sha256,
        },
        "trust": dict(AUDIT._EXPECTED_TRUST_RECORD),
        "wrapper": {
            "path": (
                "experiments/016_generic_csl_backend/compile_development.py"
            ),
            "sha256": wrapper.sha256,
            "size_bytes": wrapper.size_bytes,
        },
    }
    (run_root / "development-compile-receipt.json").write_bytes(
        AUDIT._canonical_json_bytes(receipt) + b"\n"
    )
    return run_root, bindings


def _audit(run_root: Path, bindings: object) -> object:
    return AUDIT._audit_compile_tree_with_bindings(
        run_root,
        bindings=bindings,
    )


def test_auditor_is_independent_and_production_api_has_no_bypass() -> None:
    source = (EXPERIMENT / "audit_compile.py").read_text(encoding="utf-8")
    assert "from .compile_development import" not in source
    assert "import compile_development" not in source
    assert tuple(
        importlib.import_module("inspect")
        .signature(AUDIT.audit_compile_tree)
        .parameters
    ) == ("run_root",)
    assert AUDIT.CompilerFacts.__dataclass_fields__["timing_eligible"]


def test_valid_tree_issues_opaque_timing_ineligible_authorization(
    tmp_path: Path,
) -> None:
    run_root, bindings = _build_run(tmp_path)
    record = _audit(run_root, bindings)
    authorization = AUDIT._issue_authorization(record)

    assert type(authorization) is AUDIT.CompileAuditAuthorization
    assert authorization.run_root == run_root.resolve()
    assert authorization.compile_root == (
        run_root / "source-package/out"
    ).resolve()
    assert authorization.compiler_output_state == "pristine"
    assert authorization.timing_eligible is False
    assert authorization.compiler_facts.architecture == "wse3"
    assert len(authorization.compiler_facts.pe_images) == 3
    assert all(
        image.local_memory_headroom_ppm >= 300_000
        for image in authorization.compiler_facts.pe_images
    )
    assert {
        payload.relative_path
        for payload in authorization.frozen_binary_payloads
    } == {
        f"images/rank-{rank}/{name}"
        for rank in range(3)
        for name in AUDIT.FROZEN_BINARY_NAMES
    }
    assert all(
        payload.path
        == authorization.source_package_root.joinpath(
            *Path(payload.relative_path).parts
        )
        for payload in authorization.frozen_binary_payloads
    )
    assert (
        AUDIT.require_compile_authorization(
            authorization,
            compile_root=authorization.compile_root,
        )
        is authorization
    )
    with pytest.raises(TypeError):
        AUDIT.CompileAuditAuthorization()


@pytest.mark.parametrize(
    ("options", "match"),
    [
        ({"machine": 247}, "machine"),
        ({"high_memory": True}, "headroom"),
        ({"missing_rpc": True}, "RPC symbol ledger"),
        ({"wrong_queue": True}, "queue/color"),
        ({"wrong_route": True}, "route"),
        ({"wrong_task": True}, "task ID"),
        ({"wrong_params": True}, "parameters differ"),
    ],
)
def test_compiler_fact_mutations_fail_closed(
    tmp_path: Path,
    options: dict[str, object],
    match: str,
) -> None:
    run_root, bindings = _build_run(tmp_path, **options)
    with pytest.raises(AUDIT.CompileAuditError, match=match):
        _audit(run_root, bindings)


@pytest.mark.parametrize(
    ("mutation", "match"),
    [
        ("host-argv", "version-probe contract differs"),
        ("internal-path", "version-probe contract differs"),
        ("stdout", "exact cslc version bytes differ"),
        ("integrity", "integrity conclusions are not clean"),
    ],
)
def test_version_probe_receipt_mutations_fail_closed(
    tmp_path: Path,
    mutation: str,
    match: str,
) -> None:
    run_root, bindings = _build_run(tmp_path)
    receipt_path = run_root / "development-compile-receipt.json"
    receipt = json.loads(receipt_path.read_bytes())
    compiler = receipt["compiler"]
    assert isinstance(compiler, dict)
    version_probe = compiler["version_probe"]
    assert isinstance(version_probe, dict)

    if mutation == "host-argv":
        version_probe["host_launcher_argv"] = ["cslc", "--version"]
    elif mutation == "internal-path":
        version_probe["internal_target_path"] = "/cb/wrong/cslc-driver"
    elif mutation == "stdout":
        version_probe["process"] = _process(stdout=b"cslc 2.10.0\n")
    else:
        assert mutation == "integrity"
        integrity = receipt["integrity"]
        assert isinstance(integrity, dict)
        integrity["compiler_version_probe_unchanged"] = False

    receipt_path.write_bytes(AUDIT._canonical_json_bytes(receipt) + b"\n")
    with pytest.raises(AUDIT.CompileAuditError, match=match):
        _audit(run_root, bindings)


def test_pristine_authority_rejects_direct_execution_transition(
    tmp_path: Path,
) -> None:
    run_root, bindings = _build_run(tmp_path)
    authorization = AUDIT._issue_authorization(
        _audit(run_root, bindings)
    )
    with pytest.raises(
        AUDIT.AuthorizationError,
        match="only authorize initial materialization",
    ):
        AUDIT.consume_compile_authorization(
            authorization,
            compile_root=authorization.compile_root,
            purpose=AUDIT.AuthorizationPurpose.UNTIMED_EXECUTION,
        )


def test_strict_receipt_rejects_duplicate_and_trailing_json() -> None:
    with pytest.raises(AUDIT.ReceiptAuditError, match="duplicate"):
        AUDIT._strict_json(
            b'{"a":1,"a":2}\n',
            context="receipt",
            canonical_receipt=True,
        )
    with pytest.raises(AUDIT.ReceiptAuditError, match="trailing"):
        AUDIT._strict_json(
            b'{"a":1}\n{"b":2}\n',
            context="receipt",
            canonical_receipt=True,
        )


def test_symlink_in_compiled_tree_fails_closed(tmp_path: Path) -> None:
    run_root, bindings = _build_run(tmp_path)
    target = run_root / "source-package/out/east/out.json"
    outside = tmp_path / "outside.json"
    outside.write_text('{"params":{},"colors":{}}\n', encoding="utf-8")
    target.unlink()
    try:
        target.symlink_to(outside)
    except OSError:
        pytest.skip("host cannot create test symlink")
    with pytest.raises(AUDIT.AuditPathError, match="symlink|unsafe"):
        _audit(run_root, bindings)


def test_tree_mutation_between_audit_passes_fails_closed(
    tmp_path: Path,
) -> None:
    run_root, bindings = _build_run(tmp_path)

    def mutate() -> None:
        (run_root / "source-package/out/late-empty").mkdir()

    with pytest.raises(AUDIT.AuditPathError, match="mutated"):
        AUDIT._audit_compile_tree_with_bindings(
            run_root,
            bindings=bindings,
            after_first_snapshot=mutate,
        )


def test_forged_or_reused_authority_is_rejected(tmp_path: Path) -> None:
    run_root, bindings = _build_run(tmp_path)
    authorization = AUDIT._issue_authorization(_audit(run_root, bindings))
    forged = object.__new__(AUDIT.CompileAuditAuthorization)
    with pytest.raises(AUDIT.AuthorizationError, match="forged"):
        AUDIT._live_authorization(forged)

    consumed = AUDIT.consume_compile_authorization(
        authorization,
        compile_root=authorization.compile_root,
        purpose=AUDIT.AuthorizationPurpose.INITIAL_MATERIALIZATION,
    )
    assert consumed.purpose is AUDIT.AuthorizationPurpose.INITIAL_MATERIALIZATION
    with pytest.raises(AUDIT.AuthorizationError, match="consumed"):
        AUDIT.consume_compile_authorization(
            authorization,
            compile_root=consumed.compile_root,
            purpose=AUDIT.AuthorizationPurpose.INITIAL_MATERIALIZATION,
        )


def _materialize(compile_root: Path) -> None:
    for relative in sorted(AUDIT.RUNTIME_GENERATED_PATHS):
        path = compile_root.joinpath(*Path(relative).parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(relative.encode("ascii"))


def test_initial_materialization_is_exact_and_requires_explicit_reaudit(
    tmp_path: Path,
) -> None:
    run_root, bindings = _build_run(tmp_path)
    authorization = AUDIT._issue_authorization(_audit(run_root, bindings))
    compile_root = authorization.compile_root
    consumed = AUDIT.consume_compile_authorization(
        authorization,
        compile_root=compile_root,
        purpose=AUDIT.AuthorizationPurpose.INITIAL_MATERIALIZATION,
    )
    _materialize(compile_root)
    evidence = AUDIT.audit_post_consumption_tree(
        consumed,
        compile_root=compile_root,
    )
    assert evidence.purpose is AUDIT.AuthorizationPurpose.INITIAL_MATERIALIZATION
    assert {item.relative_path for item in evidence.added_files} == (
        AUDIT.RUNTIME_GENERATED_PATHS
    )
    assert evidence.unchanged is False
    with pytest.raises(AUDIT.AuthorizationError, match="already post-audited"):
        AUDIT.audit_post_consumption_tree(
            consumed,
            compile_root=compile_root,
        )

    # Typed evidence is not authority.  Until the generated-ELF
    # lineage is frozen, even an exact-name set of arbitrary bytes
    # must not make the materialized tree authorization-eligible.
    with pytest.raises(
        AUDIT.CompilerFactAuditError,
        match="generated ELF lineage contract is not frozen",
    ):
        _audit(run_root, bindings)


def test_materialization_rejects_extra_file_or_empty_directory(
    tmp_path: Path,
) -> None:
    run_root, bindings = _build_run(tmp_path)
    authorization = AUDIT._issue_authorization(_audit(run_root, bindings))
    compile_root = authorization.compile_root
    consumed = AUDIT.consume_compile_authorization(
        authorization,
        compile_root=compile_root,
        purpose=AUDIT.AuthorizationPurpose.INITIAL_MATERIALIZATION,
    )
    _materialize(compile_root)
    (compile_root / "generated/extra.elf").write_bytes(b"extra")
    with pytest.raises(AUDIT.AuthorizationError, match="delta"):
        AUDIT.audit_post_consumption_tree(
            consumed,
            compile_root=compile_root,
        )


def test_materialization_rejects_extra_empty_directory(
    tmp_path: Path,
) -> None:
    run_root, bindings = _build_run(tmp_path)
    authorization = AUDIT._issue_authorization(
        _audit(run_root, bindings)
    )
    compile_root = authorization.compile_root
    consumed = AUDIT.consume_compile_authorization(
        authorization,
        compile_root=compile_root,
        purpose=AUDIT.AuthorizationPurpose.INITIAL_MATERIALIZATION,
    )
    _materialize(compile_root)
    (compile_root / "generated/unexpected-empty").mkdir()
    with pytest.raises(AUDIT.AuthorizationError, match="delta"):
        AUDIT.audit_post_consumption_tree(
            consumed,
            compile_root=compile_root,
        )


def test_tree_change_before_consume_invalidates_token(tmp_path: Path) -> None:
    run_root, bindings = _build_run(tmp_path)
    authorization = AUDIT._issue_authorization(_audit(run_root, bindings))
    (authorization.compile_root / "empty-late").mkdir()
    with pytest.raises(AUDIT.AuthorizationError, match="changed"):
        AUDIT.consume_compile_authorization(
            authorization,
            compile_root=authorization.compile_root,
            purpose=AUDIT.AuthorizationPurpose.INITIAL_MATERIALIZATION,
        )
    with pytest.raises(AUDIT.AuthorizationError, match="already consumed"):
        AUDIT.consume_compile_authorization(
            authorization,
            compile_root=authorization.compile_root,
            purpose=AUDIT.AuthorizationPurpose.INITIAL_MATERIALIZATION,
        )


def test_production_entrypoint_is_hard_gated_before_bindings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert AUDIT.PRODUCTION_AUTHORIZATION_READY is False

    def forbidden_bindings() -> object:
        raise AssertionError("production bindings were consulted")

    monkeypatch.setattr(
        AUDIT,
        "_production_bindings",
        forbidden_bindings,
    )
    with pytest.raises(
        AUDIT.IdentityAuditError,
        match="retained real Experiment 016 contract",
    ):
        AUDIT.audit_compile_tree(tmp_path)


def test_no_runtime_or_compiler_is_invoked_by_audit_module() -> None:
    source = (EXPERIMENT / "audit_compile.py").read_text(encoding="utf-8")
    assert "SdkRuntime" not in source
    assert "cslc --" not in source
    assert "subprocess.run(" in source  # bounded read-only Git identity only
