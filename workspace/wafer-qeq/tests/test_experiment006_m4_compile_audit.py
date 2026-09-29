from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import sys

import pytest


REPO = Path(__file__).resolve().parents[1]
AUDIT_PATH = REPO / "experiments" / "006_cho105_sparse_wse" / "m4_compiled_v2_audit.py"
SPEC = importlib.util.spec_from_file_location("waferqeq_m4_audit_test", AUDIT_PATH)
assert SPEC is not None and SPEC.loader is not None
AUDIT = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = AUDIT
SPEC.loader.exec_module(AUDIT)


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True) + "\n").encode()


def _rpc_payload() -> bytes:
    records = []
    for symbol_id, (name, expected) in enumerate(
        sorted(AUDIT.EXPECTED_RPC.items()), start=1
    ):
        symbol_name, kind, type_name = expected
        record = {
            "id": symbol_id,
            "kind": kind,
            "name": name,
            "sym_name": symbol_name,
            "type": type_name,
        }
        if kind == "Var":
            record["immutable"] = 0
        elif AUDIT.EXPECTED_FUNCTION_INPUTS[name]:
            record["inputs"] = [
                {"name": input_name, "type": input_type}
                for input_name, input_type in AUDIT.EXPECTED_FUNCTION_INPUTS[name]
            ]
        records.append(record)
    return _json_bytes({"rpc_symbols": records})


def test_exact_parameters_rpc_tasks_and_argv_are_fail_closed(tmp_path: Path) -> None:
    parameters = _json_bytes({"colors": {}, "params": dict(AUDIT.EXPECTED_PARAMETERS)})
    assert AUDIT._parse_parameters(parameters) == {
        "width": 15,
        "height": 7,
        "N": 105,
        "MAX_DEGREE": 66,
        "REDUCE_COLOR_ID": 8,
    }
    assert len(AUDIT._parse_rpc(_rpc_payload())) == 26
    compiler = tmp_path / "cslc"
    compiled = tmp_path / "compiled-v2"
    expected = AUDIT._expected_argv(compiler, compiled)
    argv_file = tmp_path / "compile-command.argv0"
    argv_file.write_bytes(b"\0".join(item.encode() for item in expected) + b"\0")
    assert AUDIT._read_argv(argv_file) == expected
    assert AUDIT.EXPECTED_TASKS == (
        ("trampoline.exchange_send_task", 14),
        ("trampoline.exchange_recv_task", 15),
        ("trampoline.exchange_stage_task", 16),
        ("reduce_mod.f_send_ctrl", 17),
        ("reduce_mod.f_send_data", 18),
        ("reduce_mod.f_state_entry", 19),
        ("reduce_mod.f_lock", 20),
    )

    with pytest.raises(AUDIT.M4CompileAuditError, match="parameters"):
        AUDIT._parse_parameters(parameters.replace(b'"105"', b'"104"'))
    with pytest.raises(AUDIT.M4CompileAuditError, match="duplicate JSON key"):
        AUDIT._parse_parameters(b'{"params":{},"params":{},"colors":{}}')
    with pytest.raises(AUDIT.M4CompileAuditError, match="RPC export count"):
        root = json.loads(_rpc_payload())
        root["rpc_symbols"].pop()
        AUDIT._parse_rpc(_json_bytes(root))
    with pytest.raises(AUDIT.M4CompileAuditError, match="function inputs differ"):
        root = json.loads(_rpc_payload())
        reset = next(
            record
            for record in root["rpc_symbols"]
            if record["name"] == "reset_and_validate"
        )
        reset["inputs"][0]["type"] = "u16"
        AUDIT._parse_rpc(_json_bytes(root))
    argv_file.write_bytes(argv_file.read_bytes() + b"\0")
    with pytest.raises(AUDIT.M4CompileAuditError, match="empty argument"):
        AUDIT._read_argv(argv_file)


def test_program_inventory_is_exact_15x7_and_tree_hash_is_complete(
    tmp_path: Path,
) -> None:
    root = tmp_path / "compiled-v2"
    binary = root / "bin"
    binary.mkdir(parents=True)
    for rank in range(105):
        (binary / f"out_{rank}_0.elf").write_bytes(bytes([rank]))
    (binary / "out_rpc.json").write_text("{}", encoding="utf-8")
    assert [rank for rank, _path in AUDIT._program_paths(root)] == list(range(105))
    records, digest = AUDIT._tree_facts(root)
    assert len(records) == 106
    assert len(digest) == 64
    original = digest
    (binary / "out_rpc.json").write_text('{"changed":true}', encoding="utf-8")
    assert AUDIT._tree_facts(root)[1] != original

    (binary / "out_104_0.elf").unlink()
    with pytest.raises(AUDIT.M4CompileAuditError, match="rank set differs"):
        AUDIT._program_paths(root)
    (binary / "out_104_0.elf").write_bytes(b"x")
    (binary / "unexpected.elf").write_bytes(b"x")
    with pytest.raises(AUDIT.M4CompileAuditError, match="unexpected"):
        AUDIT._program_paths(root)


def _fake_compiler_facts(
    rank: int = 0,
) -> tuple[object, tuple[object, ...], tuple[object, ...], object]:
    px = rank % AUDIT.WIDTH
    py = rank // AUDIT.WIDTH
    task_table = SimpleNamespace(
        section_type=1,
        flags=0x6,
        size_bytes=64 * 16,
        address=20_000,
        index=9,
    )
    structure = SimpleNamespace(
        label=f"M4 PE rank {rank}",
        physical_coordinate=(4 + px, 1 + py),
        sha256="a" * 64,
        size_bytes=1234,
        local_conservative_address_space_extent_bytes=20_000,
    )
    parsed = SimpleNamespace(
        structure=structure,
        sections_by_name={".task_table": task_table},
    )
    symbols = tuple(
        SimpleNamespace(
            name=name,
            binding=0,
            symbol_type=2,
            section_index=task_table.index,
            value=task_table.address + task_id * 16,
            size_bytes=16,
        )
        for name, task_id in AUDIT.EXPECTED_TASKS
    ) + tuple(
        SimpleNamespace(name=f"__dsr_lowmeminit__{dsr_id}") for dsr_id in (1, 2, 3)
    )
    contract = AUDIT._exchange_color_contract(px, py)
    colors = []
    for role, (color_id, receive, transmit) in contract.items():
        colors.append(
            AUDIT.ELF.ColorRouteFact(
                color_id=color_id,
                receive=receive,
                transmit=transmit,
                position_one_receive=None,
                known_names=(f"c_{role}",),
            )
        )
    for color_id in (8, 21, 22, 23):
        colors.append(
            AUDIT.ELF.ColorRouteFact(
                color_id=color_id,
                receive=(),
                transmit=(),
                position_one_receive=None,
                known_names=(f"compiler_color_{color_id}",),
            )
        )
    input_words = [0x40, 0x10] * 7
    output_words = [0] * 7
    input_words[4:6] = [0x48, 0x10]
    for queue_id, receive_role, send_role in (
        (3, "recv_west", "send_east"),
        (4, "recv_east", "send_west"),
        (5, "recv_south", "send_north"),
        (6, "recv_north", "send_south"),
    ):
        input_words[queue_id * 2] = 0x40 | contract[receive_role][0]
        output_words[queue_id] = contract[send_role][0] << 4
    output_words[2] = 0x80
    queues = AUDIT.ELF.CommandEngineQueueFacts(tuple(input_words), tuple(output_words))
    return (
        parsed,
        symbols,
        tuple(sorted(colors, key=lambda item: item.color_id)),
        queues,
    )


def test_program_elf_checks_compiler_facts_not_csl_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "out_0_0.elf"
    path.write_bytes(b"synthetic-parser-input")
    parsed, symbols, colors, queues = _fake_compiler_facts()
    monkeypatch.setattr(AUDIT.ELF, "_parse_elf", lambda *_args, **_kwargs: parsed)
    monkeypatch.setattr(AUDIT.ELF, "_parse_symbols", lambda _parsed: symbols)
    monkeypatch.setattr(
        AUDIT.ELF,
        "_parse_debug",
        lambda _parsed: ("./pe_m4_sparse_multicast_v2.csl", colors),
    )
    monkeypatch.setattr(AUDIT.ELF, "_decode_queues", lambda _parsed: queues)
    monkeypatch.setattr(AUDIT.ELF, "_section_payload", lambda _parsed, _name: b"\0" * 4)
    result = AUDIT._validate_program_elf(0, path)
    assert [item["task_id"] for item in result["tasks"]] == list(range(14, 21))
    assert result["required_ut_2_unblocked"] is True
    assert result["dsr_lowmeminit_symbol_ids"] == [1, 2, 3]
    assert result["local_memory_policy"]["headroom_ppm"] >= 300_000

    wrong_queues = AUDIT.ELF.CommandEngineQueueFacts(
        tuple([0] * 14), queues.output_words
    )
    monkeypatch.setattr(AUDIT.ELF, "_decode_queues", lambda _parsed: wrong_queues)
    with pytest.raises(AUDIT.M4CompileAuditError, match="input queue"):
        AUDIT._validate_program_elf(0, path)

    monkeypatch.setattr(AUDIT.ELF, "_decode_queues", lambda _parsed: queues)
    missing_dsr_1 = tuple(
        symbol for symbol in symbols if symbol.name != "__dsr_lowmeminit__1"
    )
    monkeypatch.setattr(AUDIT.ELF, "_parse_symbols", lambda _parsed: missing_dsr_1)
    with pytest.raises(AUDIT.M4CompileAuditError, match="DSR 1"):
        AUDIT._validate_program_elf(0, path)


def _manifest_line(path: str, digest: str = "a" * 64) -> bytes:
    return f"{digest}  {path}\n".encode()


def test_source_manifest_format_duplicate_and_path_checks(tmp_path: Path) -> None:
    manifest = tmp_path / "source-inputs.sha256"
    valid_payload = _manifest_line("src/waferqeq/core.py") + _manifest_line(
        "/home/ubuntu/sdk/cslc", "b" * 64
    )
    manifest.write_bytes(valid_payload)
    facts = AUDIT._source_manifest_facts(manifest)
    assert facts == {
        "path": str(manifest.resolve()),
        "sha256": hashlib.sha256(valid_payload).hexdigest(),
        "size_bytes": len(valid_payload),
        "entry_count": 2,
    }

    malformed_payloads = (
        _manifest_line("src/module.py", "A" * 64),
        ("a" * 64 + " src/module.py\n").encode(),
        _manifest_line("../escape.py"),
        _manifest_line("src//module.py"),
        _manifest_line("src/module.py")[:-1],
        b"\n",
        b"a" * 64 + b"  src/invalid-utf8-\xff.py\n",
    )
    for payload in malformed_payloads:
        manifest.write_bytes(payload)
        with pytest.raises(AUDIT.M4CompileAuditError, match="source manifest"):
            AUDIT._source_manifest_facts(manifest)

    manifest.write_bytes(
        _manifest_line("src/duplicate.py") + _manifest_line("src/duplicate.py")
    )
    with pytest.raises(AUDIT.M4CompileAuditError, match="duplicate path"):
        AUDIT._source_manifest_facts(manifest)


@pytest.mark.parametrize("forbidden", [b"\r", b"\0"])
def test_source_manifest_rejects_cr_and_nul(tmp_path: Path, forbidden: bytes) -> None:
    manifest = tmp_path / "source-inputs.sha256"
    manifest.write_bytes(_manifest_line("src/module.py")[:-1] + forbidden + b"\n")
    with pytest.raises(AUDIT.M4CompileAuditError, match="strict LF"):
        AUDIT._source_manifest_facts(manifest)


def test_source_manifest_rejects_oversize_and_symlink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = tmp_path / "source-inputs.sha256"
    manifest.write_bytes(_manifest_line("src/module.py"))
    maximum_bytes = AUDIT.SOURCE_MANIFEST_MAX_BYTES
    monkeypatch.setattr(AUDIT, "SOURCE_MANIFEST_MAX_BYTES", 1)
    with pytest.raises(AUDIT.M4CompileAuditError, match="size limit"):
        AUDIT._source_manifest_facts(manifest)

    monkeypatch.setattr(AUDIT, "SOURCE_MANIFEST_MAX_BYTES", maximum_bytes)
    real_is_symlink = Path.is_symlink
    monkeypatch.setattr(
        Path,
        "is_symlink",
        lambda self: self == manifest or real_is_symlink(self),
    )
    with pytest.raises(AUDIT.M4CompileAuditError, match="non-symlink"):
        AUDIT._source_manifest_facts(manifest)


def test_compile_receipt_binds_source_manifest_and_calibrated_resources(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    compiled = tmp_path / "compiled-v2"
    compiled.mkdir()
    compiler = tmp_path / "cslc"
    compiler.write_bytes(b"compiler")
    sdk_artifact = tmp_path / "sdk.sif"
    sdk_artifact.write_bytes(b"sdk")
    compile_log = tmp_path / "compile.log"
    compile_log.write_bytes(b"compile completed\n")
    source_manifest = tmp_path / "source-inputs.sha256"
    source_payload = _manifest_line("src/waferqeq/core.py") + _manifest_line(
        "/home/ubuntu/sdk/sdk.sif", "b" * 64
    )
    source_manifest.write_bytes(source_payload)

    expected_tree_facts = ([{"path": "out.json"}], "c" * 64)
    monkeypatch.setattr(AUDIT, "_tree_facts", lambda _root: expected_tree_facts)
    monkeypatch.setattr(
        AUDIT,
        "_read_argv",
        lambda _path: AUDIT._expected_argv(compiler.resolve(), compiled.resolve()),
    )
    monkeypatch.setattr(
        AUDIT,
        "_parse_parameters",
        lambda _payload: {
            key: int(value) for key, value in AUDIT.EXPECTED_PARAMETERS.items()
        },
    )
    monkeypatch.setattr(AUDIT, "_parse_rpc", lambda _payload: [])
    monkeypatch.setattr(
        AUDIT,
        "_program_paths",
        lambda _root: [
            (rank, compiled / "bin" / f"out_{rank}_0.elf") for rank in range(AUDIT.N)
        ],
    )
    monkeypatch.setattr(
        AUDIT,
        "_validate_program_elf",
        lambda rank, _path: {"rank": rank},
    )
    (compiled / "out.json").write_bytes(b"{}")
    binary = compiled / "bin"
    binary.mkdir()
    (binary / "out_rpc.json").write_bytes(b"{}")

    receipt = AUDIT.audit_compile_tree(
        compiled,
        compiler=compiler,
        sdk_artifact=sdk_artifact,
        expected_sdk_sha256=hashlib.sha256(b"sdk").hexdigest(),
        compile_log=compile_log,
        source_manifest=source_manifest,
    )
    assert receipt["source_manifest"] == {
        "path": str(source_manifest.resolve()),
        "sha256": hashlib.sha256(source_payload).hexdigest(),
        "size_bytes": len(source_payload),
        "entry_count": 2,
    }
    assert (
        receipt["authenticated_facts"]["pre_compile_source_input_manifest_bound"]
        is True
    )
    assert receipt["authenticated_facts"]["task_slots_14_through_20_exact"] is True
    assert receipt["authenticated_facts"]["required_dsr_symbols_1_2_3_present"] is True
    assert receipt["explicit_nonclaims"]["dsr_semantics_authenticated"] is False
    assert (
        receipt["explicit_nonclaims"]["reduce_color_8_route_semantics_authenticated"]
        is False
    )


def test_junit_zero_skip_gate_and_exclusive_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    passing = tmp_path / "passing.xml"
    passing.write_text(
        '<testsuites><testsuite><testcase name="a"/></testsuite></testsuites>',
        encoding="utf-8",
    )
    assert AUDIT.verify_junit(passing) == {
        "tests": 1,
        "skipped": 0,
        "failures": 0,
        "errors": 0,
    }
    skipped = tmp_path / "skipped.xml"
    skipped.write_text(
        '<testsuite><testcase name="a"><skipped/></testcase></testsuite>',
        encoding="utf-8",
    )
    with pytest.raises(AUDIT.M4CompileAuditError, match="zero skips"):
        AUDIT.verify_junit(skipped)

    receipt = tmp_path / "receipt.json"
    AUDIT._write_exclusive(receipt, {"status": "test"})
    with pytest.raises(FileExistsError):
        AUDIT._write_exclusive(receipt, {"status": "overwrite"})

    source_manifest = tmp_path / "source-inputs.sha256"
    source_manifest.write_bytes(_manifest_line("src/module.py"))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(AUDIT_PATH),
            "--verify-junit",
            str(passing),
            "--source-manifest",
            str(source_manifest),
        ],
    )
    with pytest.raises(AUDIT.M4CompileAuditError, match="mutually exclusive"):
        AUDIT.main()


def test_auditor_has_no_runtime_or_compile_execution_surface() -> None:
    source = AUDIT_PATH.read_text(encoding="utf-8")
    assert "SdkRuntime" not in source
    assert "subprocess" not in source
    assert "os.system" not in source
    assert "compiler_facts_v2.py" in source
    assert "ELF._parse_elf" in source
    assert 'execution_authorized": False' in source
