from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import sys
import tarfile
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO / "experiments" / "016_generic_csl_backend" / "compiler_facts_v2.py"
SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_compiler_facts_v2_tests",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
FACTS = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = FACTS
SPEC.loader.exec_module(FACTS)

ARCHIVE = (
    REPO
    / "evidence"
    / "gate-e"
    / "campaign-v4"
    / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
)
ARCHIVE_SHA256 = "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"
ARCHIVE_PREFIX = "m3-geometry-batching-campaign-v4/compiled/r6"


@dataclass(slots=True)
class _SectionSpec:
    name: str
    section_type: int
    flags: int
    address: int
    data: bytes
    size_bytes: int
    link: int = 0
    info: int = 0
    alignment: int = 1
    entry_size: int = 0
    file_offset: int = 0


@dataclass(frozen=True, slots=True)
class _BuiltElf:
    payload: bytes
    program_header_offsets: tuple[int, ...]
    section_file_offsets: dict[str, int]
    section_header_offsets: dict[str, int]
    section_name_file_offsets: dict[str, int]
    symbol_record_offsets: dict[str, int]


def _align(value: int, alignment: int = 8) -> int:
    return (value + alignment - 1) // alignment * alignment


def _string_table(names: list[str]) -> tuple[bytes, dict[str, int]]:
    payload = bytearray(b"\0")
    offsets = {"": 0}
    for name in names:
        if name in offsets:
            continue
        offsets[name] = len(payload)
        payload.extend(name.encode("ascii"))
        payload.append(0)
    return bytes(payload), offsets


def _color_info(px: int) -> list[dict[str, object]]:
    if px % 2 == 0:
        identifiers = {
            "receive_west": 1,
            "send_east": 0,
            "receive_east": 2,
            "send_west": 3,
        }
    else:
        identifiers = {
            "receive_west": 0,
            "send_east": 1,
            "receive_east": 3,
            "send_west": 2,
        }
    route_by_role = {
        "receive_west": ((["west"], ["ramp"]) if px > 0 else ([], [])),
        "send_east": ((["ramp"], ["east"]) if px < 2 else ([], [])),
        "receive_east": ((["east"], ["ramp"]) if px < 2 else ([], [])),
        "send_west": ((["ramp"], ["west"]) if px > 0 else ([], [])),
    }
    names = {
        "receive_west": ["c_receive_west"],
        "send_east": ["c_send_east"],
        "receive_east": ["c_receive_east"],
        "send_west": ["c_send_west"],
    }
    records: dict[int, dict[str, object]] = {}
    for role, color_id in identifiers.items():
        receive, transmit = route_by_role[role]
        record: dict[str, object] = {
            "id": color_id,
            "known_names": names[role],
        }
        if receive:
            record["rx"] = receive
        if transmit:
            record["tx"] = transmit
        records[color_id] = record
    records[8] = {
        "id": 8,
        "rx": ["west"],
        "tx": ["east"],
        "pos1": {"rx": "ramp"},
        "known_names": ["reduce_mod.C_ROUTE"],
    }
    records[21] = {
        "id": 21,
        "rx": ["ramp"] if px == 0 else ["west"],
        "tx": ["east"],
        "pos1": {"rx": "ramp"},
        "known_names": [
            "sys_mod.sys_mod.MEMCPYD2H_DATA",
            "sys_mod.sys_mod.memcpyd2h_mod.MEMCPYD2H_DATA",
            "sys_mod.sys_mod.sys_params.MEMCPYD2H_DATA",
        ],
    }
    memcpy_transmit = ["ramp", "east"] if px < 2 else ["ramp"]
    records[22] = {
        "id": 22,
        "rx": ["west"],
        "tx": memcpy_transmit,
        "known_names": [
            "sys_mod.sys_mod.RXCOMMAND",
            "sys_mod.sys_mod.sys_mod.RXACT_CMD",
            "sys_mod.sys_mod.sys_params.RXCOMMAND",
        ],
    }
    records[23] = {
        "id": 23,
        "rx": ["west"],
        "tx": memcpy_transmit,
        "known_names": [
            "sys_mod.sys_mod.MEMCPYH2D_DATA",
            "sys_mod.sys_mod.memcpyh2d_mod_1.MEMCPYH2D_DATA",
            "sys_mod.sys_mod.sys_params.MEMCPYH2D_DATA",
        ],
    }
    return [records[color_id] for color_id in sorted(records)]


def _helper_color_info(side: str) -> list[dict[str, object]]:
    if side == "east":
        return [
            {
                "id": 1,
                "rx": ["ramp"],
                "tx": ["south"],
                "known_names": ["MEMCPYD2H_DATA"],
            },
            {
                "id": 3,
                "rx": ["south"],
                "tx": ["ramp"],
                "known_names": ["RXACT_CONFIG"],
            },
            {
                "id": 21,
                "rx": ["west"],
                "tx": ["ramp"],
                "known_names": ["RXACT"],
            },
        ]
    return [
        {
            "id": 1,
            "rx": ["west"],
            "tx": ["ramp", "south"],
            "known_names": ["RXACT"],
        },
        {
            "id": 2,
            "rx": ["ramp"],
            "tx": ["east"],
            "known_names": ["TXACT"],
        },
    ]


def _debug_payload(role: str, px: int) -> bytes:
    if role == "program":
        value = {
            "filename": "./pe.csl",
            "color_info": _color_info(px),
        }
    else:
        leaf = "mux.csl" if role == "east" else "demux.csl"
        value = {
            "filename": ("/opt/cerebras/sdk/csl-libs/runtime/" + leaf),
            "color_info": _helper_color_info(role),
        }
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")


def _symbol_payload(
    *,
    role: str,
    section_indices: dict[str, int],
    task_address: int,
    bss_address: int,
    text_address: int,
) -> tuple[bytes, bytes, int, dict[str, int]]:
    if role == "program":
        symbols = [
            ("", 0x00, 0, 0, 0),
            (
                "trampoline.generic_send_task",
                0x02,
                section_indices[".task_table"],
                task_address + 14 * 16,
                16,
            ),
            (
                "trampoline.generic_receive_task",
                0x02,
                section_indices[".task_table"],
                task_address + 15 * 16,
                16,
            ),
            (
                "trampoline.generic_stage_task",
                0x02,
                section_indices[".task_table"],
                task_address + 16 * 16,
                16,
            ),
            (
                "trampoline.reduce_mod.f_send_ctrl",
                0x02,
                section_indices[".task_table"],
                task_address + 17 * 16,
                16,
            ),
            (
                "trampoline.reduce_mod.f_send_data",
                0x02,
                section_indices[".task_table"],
                task_address + 18 * 16,
                16,
            ),
            (
                "trampoline.reduce_mod.f_state_entry",
                0x02,
                section_indices[".task_table"],
                task_address + 19 * 16,
                16,
            ),
            (
                "trampoline.reduce_mod.f_lock",
                0x02,
                section_indices[".task_table"],
                task_address + 20 * 16,
                16,
            ),
            (
                "__divsf3",
                0x02,
                section_indices[".text"],
                text_address + 224,
                16,
            ),
            (
                "program",
                0x11,
                section_indices[".bss"],
                bss_address,
                256,
            ),
            (
                "arena",
                0x11,
                section_indices[".bss"],
                bss_address + 256,
                32,
            ),
            (
                "status",
                0x11,
                section_indices[".bss"],
                bss_address + 288,
                64,
            ),
            (
                "trace",
                0x11,
                section_indices[".bss"],
                bss_address + 352,
                512,
            ),
            (
                "reset_and_validate",
                0x12,
                section_indices[".text"],
                text_address + 32,
                64,
            ),
            (
                "run_program",
                0x12,
                section_indices[".text"],
                text_address + 128,
                64,
            ),
        ]
        first_global = 9
    else:
        symbols = [
            ("", 0x00, 0, 0, 0),
            (
                "trampoline.helper_task",
                0x02,
                section_indices[".task_table"],
                task_address,
                16,
            ),
        ]
        first_global = len(symbols)
    strtab, offsets = _string_table([symbol[0] for symbol in symbols if symbol[0]])
    payload = bytearray()
    record_offsets: dict[str, int] = {}
    for index, (name, info, section_index, value, size) in enumerate(symbols):
        if name:
            record_offsets[name] = index * 24
        payload.extend(
            struct.pack(
                "<IBBHQQ",
                offsets.get(name, 0),
                info,
                0,
                section_index,
                value,
                size,
            )
        )
    return bytes(payload), strtab, first_global, record_offsets


def _build_elf(
    *,
    role: str,
    px: int = 0,
    task_address: int = 1664,
) -> _BuiltElf:
    if role not in {"program", "east", "west"}:
        raise ValueError(role)
    section_names = [
        "",
        ".note",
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
        ".filters",
    ]
    indices = {name: index for index, name in enumerate(section_names)}
    text_address = 64
    bss_address = 640
    high_watermark = task_address + 1024
    symtab, strtab, first_global, symbol_relative_offsets = _symbol_payload(
        role=role,
        section_indices=indices,
        task_address=task_address,
        bss_address=bss_address,
        text_address=text_address,
    )
    shstrtab, shstr_offsets = _string_table(section_names[1:])

    input_words = [0x40, 0x10] * 7
    output_words = [0] * 7
    if role == "program":
        if px % 2 == 0:
            receive_west, send_east = 1, 0
            receive_east, send_west = 2, 3
        else:
            receive_west, send_east = 0, 1
            receive_east, send_west = 3, 2
        input_words[4:6] = [0x48, 0x10]
        input_words[6:8] = [0x40 | receive_west, 0x10]
        input_words[8:10] = [0x40 | receive_east, 0x10]
        output_words[2] = 0x80
        output_words[3] = send_east << 4
        output_words[4] = send_west << 4

    note = (
        struct.pack("<III", 9, 8, 1) + b"Cerebras\0\0\0\0" + struct.pack("<II", 10, 3)
    )
    specs = [
        _SectionSpec("", 0, 0, 0, b"", 0, alignment=0),
        _SectionSpec(".note", 7, 0, 0, note, 32),
        _SectionSpec(
            ".pe_debug_info",
            1,
            0,
            0,
            _debug_payload(role, px),
            len(_debug_payload(role, px)),
        ),
        _SectionSpec(
            ".symtab",
            2,
            0,
            0,
            symtab,
            len(symtab),
            link=indices[".strtab"],
            info=first_global,
            alignment=8,
            entry_size=24,
        ),
        _SectionSpec(
            ".shstrtab",
            3,
            0,
            0,
            shstrtab,
            len(shstrtab),
        ),
        _SectionSpec(".strtab", 3, 0, 0, strtab, len(strtab)),
        _SectionSpec(".data.lo", 1, 3, 0, b"\0" * 64, 64, alignment=4),
        _SectionSpec(
            ".text",
            1,
            6,
            text_address,
            b"\x90" * 512,
            512,
            alignment=4,
        ),
        _SectionSpec(
            ".data",
            1,
            3,
            576,
            b"\0" * 64,
            64,
            alignment=4,
        ),
        _SectionSpec(
            ".bss",
            8,
            3,
            bss_address,
            b"",
            1024,
            alignment=4,
        ),
        _SectionSpec(
            ".task_table",
            1,
            6,
            task_address,
            b"\0" * 1024,
            1024,
            alignment=4,
        ),
        _SectionSpec(".data.hi", 1, 6, high_watermark, b"", 0),
        _SectionSpec(
            ".active_ival",
            1,
            6,
            64524,
            b"\0" * 4,
            4,
        ),
        _SectionSpec(
            ".blocked_ut_ival",
            1,
            6,
            64516,
            b"\0" * 4,
            4,
        ),
        _SectionSpec(
            ".fabric_routes",
            1,
            6,
            63488,
            b"\0" * 48,
            48,
        ),
        _SectionSpec(
            ".fabric_switches",
            1,
            6,
            63744,
            b"\0" * 192,
            192,
        ),
        _SectionSpec(
            ".ce_in_q",
            1,
            6,
            63360,
            struct.pack("<14H", *input_words),
            28,
        ),
        _SectionSpec(
            ".ce_out_q",
            1,
            6,
            63232,
            struct.pack("<7H", *output_words),
            14,
        ),
        _SectionSpec(
            ".filters",
            1,
            6,
            63104,
            b"\0" * 96,
            96,
        ),
    ]
    by_name = {spec.name: spec for spec in specs}

    program_header_count = 3
    low_offset = _align(64 + program_header_count * 56, 64)
    low_size = high_watermark
    payload = bytearray(b"\0" * (low_offset + low_size))
    for spec in specs:
        in_low_load = spec.address < 49_152 or (
            spec.address == 49_152 and spec.size_bytes == 0
        )
        if spec.flags & 2 and in_low_load:
            spec.file_offset = low_offset + spec.address
            if spec.section_type != 8 and spec.data:
                start = spec.file_offset
                payload[start : start + len(spec.data)] = spec.data

    high_start = 63104
    high_end = 64528
    high_offset = _align(len(payload), 64)
    payload.extend(b"\0" * (high_offset - len(payload)))
    payload.extend(b"\0" * (high_end - high_start))
    for spec in specs:
        in_low_load = spec.address < 49_152 or (
            spec.address == 49_152 and spec.size_bytes == 0
        )
        if spec.flags & 2 and not in_low_load:
            spec.file_offset = high_offset + spec.address - high_start
            if spec.data:
                start = spec.file_offset
                payload[start : start + len(spec.data)] = spec.data

    for name in (
        ".note",
        ".pe_debug_info",
        ".symtab",
        ".shstrtab",
        ".strtab",
    ):
        spec = by_name[name]
        offset = _align(len(payload), max(spec.alignment, 1))
        payload.extend(b"\0" * (offset - len(payload)))
        spec.file_offset = offset
        payload.extend(spec.data)

    section_table_offset = _align(len(payload), 8)
    payload.extend(b"\0" * (section_table_offset - len(payload)))
    section_header_offsets: dict[str, int] = {}
    for spec in specs:
        section_header_offsets[spec.name] = len(payload)
        payload.extend(
            struct.pack(
                "<IIQQQQIIQQ",
                shstr_offsets.get(spec.name, 0),
                spec.section_type,
                spec.flags,
                spec.address,
                spec.file_offset,
                spec.size_bytes,
                spec.link,
                spec.info,
                spec.alignment,
                spec.entry_size,
            )
        )

    if role == "program":
        physical_coordinate = (4 + px, 1)
    elif role == "east":
        physical_coordinate = (7, 1)
    else:
        physical_coordinate = (2, 1)
    physical_index = physical_coordinate[1] * 10 + physical_coordinate[0]
    physical_address = (physical_index << 40) | 0x100001
    program_headers = (
        (4, 4, by_name[".note"].file_offset, 0, 0, 32, 32, 1),
        (
            1,
            7,
            low_offset,
            0,
            physical_address,
            low_size,
            low_size,
            64,
        ),
        (
            1,
            5,
            high_offset,
            high_start,
            physical_address,
            high_end - high_start,
            high_end - high_start,
            64,
        ),
    )
    program_header_offsets: list[int] = []
    for index, header in enumerate(program_headers):
        offset = 64 + index * 56
        program_header_offsets.append(offset)
        payload[offset : offset + 56] = struct.pack("<IIQQQQQQ", *header)

    ident = b"\x7fELF\x02\x01\x01" + b"\0" * 9
    header = struct.pack(
        "<HHIQQQIHHHHHH",
        2,
        248,
        1,
        0,
        64,
        section_table_offset,
        2,
        64,
        56,
        program_header_count,
        64,
        len(specs),
        indices[".shstrtab"],
    )
    payload[:64] = ident + header
    section_file_offsets = {name: spec.file_offset for name, spec in by_name.items()}
    section_name_file_offsets = {
        name: by_name[".shstrtab"].file_offset + shstr_offsets[name]
        for name in section_names[1:]
    }
    symbol_record_offsets = {
        name: by_name[".symtab"].file_offset + relative
        for name, relative in symbol_relative_offsets.items()
    }
    return _BuiltElf(
        payload=bytes(payload),
        program_header_offsets=tuple(program_header_offsets),
        section_file_offsets=section_file_offsets,
        section_header_offsets=section_header_offsets,
        section_name_file_offsets=section_name_file_offsets,
        symbol_record_offsets=symbol_record_offsets,
    )


def _replace_bytes(payload: bytes, offset: int, replacement: bytes) -> bytes:
    result = bytearray(payload)
    result[offset : offset + len(replacement)] = replacement
    return bytes(result)


def _replace_u16(payload: bytes, offset: int, value: int) -> bytes:
    return _replace_bytes(payload, offset, struct.pack("<H", value))


def _replace_u32(payload: bytes, offset: int, value: int) -> bytes:
    return _replace_bytes(payload, offset, struct.pack("<I", value))


def _replace_u64(payload: bytes, offset: int, value: int) -> bytes:
    return _replace_bytes(payload, offset, struct.pack("<Q", value))


_ROUTE_ROWS = (
    ((0, 0), 0, "R", "E", ""),
    ((0, 0), 2, "E", "R", ""),
    ((0, 0), 8, "W", "E", "rx=R"),
    ((0, 0), 21, "R", "E", "rx=R"),
    ((0, 0), 22, "W", "R,E", ""),
    ((0, 0), 23, "W", "R,E", ""),
    ((1, 0), 0, "W", "R", ""),
    ((1, 0), 1, "R", "E", ""),
    ((1, 0), 2, "R", "W", ""),
    ((1, 0), 3, "E", "R", ""),
    ((1, 0), 8, "W", "E", "rx=R"),
    ((1, 0), 21, "W", "E", "rx=R"),
    ((1, 0), 22, "W", "R,E", ""),
    ((1, 0), 23, "W", "R,E", ""),
    ((2, 0), 1, "W", "R", ""),
    ((2, 0), 3, "R", "W", ""),
    ((2, 0), 8, "W", "E", "rx=R"),
    ((2, 0), 21, "W", "E", "rx=R"),
    ((2, 0), 22, "W", "R", ""),
    ((2, 0), 23, "W", "R", ""),
)
_SEPARATOR = "+----------+-------+-----------+-----------+-------+-------+-------+"
_HEADER = "|    PE    | color | rx        | tx        | sw-1  | sw-2  | sw-3  |"


def _route_stdout(
    rows: tuple[tuple[tuple[int, int], int, str, str, str], ...] = (_ROUTE_ROWS),
) -> bytes:
    blue_info = "\x1b[34m[INFO]\x1b[0m"
    lines = [
        blue_info + " === Beginning compilation ===",
        blue_info
        + " Using SIF: /home/ubuntu/software/cerebras/sdk/cs_sdk/"
        + "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif",
        blue_info + " CSL_IMPORT_PATH is not set",
        blue_info
        + " CSL_IMPORT_PATH accepts colon separated list of paths "
        + "generated by 'realpath <path>'",
        _SEPARATOR,
        _HEADER,
        _SEPARATOR,
    ]
    previous: tuple[int, int] | None = None
    for coordinate, color, receive, transmit, switch_one in rows:
        if previous is not None and coordinate != previous:
            lines.append(_SEPARATOR)
        if coordinate != previous:
            pe_cell = f"    {coordinate[0]},{coordinate[1]}   "
        else:
            pe_cell = " " * 10
        lines.append(
            "|"
            + pe_cell
            + "| "
            + f"{color:<5}"
            + " | "
            + f"{receive:<9}"
            + " | "
            + f"{transmit:<9}"
            + " | "
            + f"{switch_one:<5}"
            + " | "
            + f"{'':<5}"
            + " | "
            + f"{'':<5}"
            + " |"
        )
        previous = coordinate
    lines.extend(
        [
            _SEPARATOR,
            "Total 20 row(s).",
            "\x1b[34m[INFO]\x1b[0m Compilation successful",
        ]
    )
    return ("\n".join(lines) + "\n").encode("ascii")


def _rpc_payload() -> bytes:
    records = [
        {
            "id": 9,
            "immutable": 0,
            "kind": "Var",
            "name": "program",
            "sym_name": "program_ptr",
            "type": "[*]u32",
        },
        {
            "id": 2,
            "immutable": 0,
            "kind": "Var",
            "name": "arena",
            "sym_name": "arena_ptr",
            "type": "[*]u32",
        },
        {
            "id": 15,
            "immutable": 0,
            "kind": "Var",
            "name": "status",
            "sym_name": "status_ptr",
            "type": "[*]u32",
        },
        {
            "id": 4,
            "immutable": 0,
            "kind": "Var",
            "name": "trace",
            "sym_name": "trace_ptr",
            "type": "[*]u32",
        },
        {
            "id": 21,
            "kind": "Func",
            "name": "reset_and_validate",
            "sym_name": "reset_and_validate",
            "type": "void",
        },
        {
            "id": 30,
            "kind": "Func",
            "name": "run_program",
            "sym_name": "run_program",
            "type": "void",
        },
    ]
    return json.dumps({"rpc_symbols": records}).encode("ascii")


def test_module_is_independent_and_authority_free() -> None:
    source = MODULE_PATH.read_text(encoding="utf-8")
    assert "import compile_development" not in source
    assert "import audit_compile" not in source
    assert "Authorization" not in FACTS.__all__
    assert "subprocess" not in source
    assert "SdkRuntime" not in source


@pytest.mark.parametrize("px", [0, 1, 2])
def test_left_middle_right_program_facts_are_exact(px: int) -> None:
    built = _build_elf(role="program", px=px)
    facts = FACTS.parse_program_elf(
        built.payload,
        logical_coordinate=(px, 0),
        label=f"program-{px}",
    )
    assert facts.structure.physical_coordinate == (4 + px, 1)
    assert facts.derived_fabric_offset == (4, 1)
    assert facts.structure.note.fabric_dimensions == (10, 3)
    assert {color.color_id for color in facts.colors} == {
        0,
        1,
        2,
        3,
        8,
        21,
        22,
        23,
    }
    assert [task.task_id for task in facts.symbolic_task_slots] == list(range(14, 21))
    assert facts.symbol_bindings_are_loaded_image_proof is False
    assert facts.queues.input_pair(2) == (0x48, 0x10)
    assert facts.queues.output_word(2) == 0x80
    assert facts.structure.local_allocated_section_extent_bytes == 2_688
    assert facts.structure.local_pt_load_reservation_extent_bytes == 2_688
    assert facts.structure.local_conservative_address_space_extent_bytes == 2_688
    assert facts.memory_policy.policy_name.endswith("headroom-policy")
    assert "runtime-used-byte" in facts.memory_policy.evidence_basis
    assert facts.memory_policy.passes is True
    assert facts.memory_policy.compiler_resource_report_observed is False
    assert facts.memory_policy.production_claim_eligible is False
    assert facts.dsr_semantics_authenticated is False


@pytest.mark.parametrize(
    ("offset", "encoded", "match"),
    [
        (16, struct.pack("<H", 3), "type, machine"),
        (18, struct.pack("<H", 247), "type, machine"),
        (20, struct.pack("<I", 2), "type, machine"),
        (48, struct.pack("<I", 0), "type, machine"),
        (52, struct.pack("<H", 63), "geometry"),
        (54, struct.pack("<H", 55), "geometry"),
        (56, struct.pack("<H", 0), "counts"),
        (58, struct.pack("<H", 63), "geometry"),
        (60, struct.pack("<H", 0), "counts"),
        (62, struct.pack("<H", 0xFFFF), "counts"),
    ],
)
def test_elf_header_mutations_fail_closed(
    offset: int,
    encoded: bytes,
    match: str,
) -> None:
    built = _build_elf(role="program")
    mutated = _replace_bytes(built.payload, offset, encoded)
    with pytest.raises(FACTS.ElfFormatError, match=match):
        FACTS.parse_program_elf(mutated, logical_coordinate=(0, 0))


def test_program_header_range_and_filesz_contracts_fail_closed() -> None:
    built = _build_elf(role="program")
    low_header = built.program_header_offsets[1]
    outside = _replace_u64(
        built.payload,
        low_header + 32,
        len(built.payload) + 1,
    )
    with pytest.raises(FACTS.ElfFormatError, match="exceeds"):
        FACTS.parse_program_elf(outside, logical_coordinate=(0, 0))

    too_small = _replace_u64(built.payload, low_header + 32, 64)
    too_small = _replace_u64(too_small, low_header + 40, 64)
    with pytest.raises(FACTS.ElfFormatError, match="not covered"):
        FACTS.parse_program_elf(too_small, logical_coordinate=(0, 0))


def test_note_dimensions_padding_and_mapping_fail_closed() -> None:
    built = _build_elf(role="program")
    note = built.section_file_offsets[".note"]
    wrong_dimensions = _replace_u32(built.payload, note + 24, 11)
    with pytest.raises(FACTS.ElfFormatError, match="fabric dimensions"):
        FACTS.parse_program_elf(
            wrong_dimensions,
            logical_coordinate=(0, 0),
        )
    wrong_padding = _replace_bytes(built.payload, note + 21, b"X")
    with pytest.raises(FACTS.ElfFormatError, match="Cerebras note"):
        FACTS.parse_program_elf(wrong_padding, logical_coordinate=(0, 0))
    note_header = built.program_header_offsets[0]
    wrong_mapping = _replace_u64(
        built.payload,
        note_header + 8,
        note + 1,
    )
    with pytest.raises(FACTS.ElfFormatError, match="PT_NOTE mapping"):
        FACTS.parse_program_elf(wrong_mapping, logical_coordinate=(0, 0))


def test_physical_index_and_derived_offset_fail_closed() -> None:
    built = _build_elf(role="program")
    wrong_index = 25
    wrong_paddr = (wrong_index << 40) | 0x100001
    mutated = built.payload
    for header in built.program_header_offsets[1:]:
        mutated = _replace_u64(mutated, header + 24, wrong_paddr)
    with pytest.raises(FACTS.ProgramContractError, match="placement"):
        FACTS.parse_program_elf(mutated, logical_coordinate=(0, 0))

    wrong_marker = built.payload
    for header in built.program_header_offsets[1:]:
        original = struct.unpack_from("<Q", wrong_marker, header + 24)[0]
        wrong_marker = _replace_u64(
            wrong_marker,
            header + 24,
            original ^ 1,
        )
    with pytest.raises(FACTS.ElfFormatError, match="marker"):
        FACTS.parse_program_elf(wrong_marker, logical_coordinate=(0, 0))


def test_allocated_overlap_and_missing_section_fail_closed() -> None:
    built = _build_elf(role="program")
    data_header = built.section_header_offsets[".data"]
    overlap = _replace_u64(built.payload, data_header + 16, 100)
    with pytest.raises(FACTS.ElfFormatError, match="overlap"):
        FACTS.parse_program_elf(overlap, logical_coordinate=(0, 0))

    filters_name = built.section_name_file_offsets[".filters"]
    renamed = _replace_bytes(built.payload, filters_name, b"X")
    with pytest.raises(FACTS.ElfFormatError, match="required sections"):
        FACTS.parse_program_elf(renamed, logical_coordinate=(0, 0))


def test_symbol_capacity_function_and_task_slots_fail_closed() -> None:
    built = _build_elf(role="program")
    program_symbol = built.symbol_record_offsets["program"]
    wrong_capacity = _replace_u64(
        built.payload,
        program_symbol + 16,
        260,
    )
    with pytest.raises(
        FACTS.ProgramContractError,
        match="array symbol 'program'",
    ):
        FACTS.parse_program_elf(
            wrong_capacity,
            logical_coordinate=(0, 0),
        )

    function_symbol = built.symbol_record_offsets["run_program"]
    wrong_function_size = _replace_u64(
        built.payload,
        function_symbol + 16,
        0,
    )
    with pytest.raises(
        FACTS.ProgramContractError,
        match="function symbol 'run_program'",
    ):
        FACTS.parse_program_elf(
            wrong_function_size,
            logical_coordinate=(0, 0),
        )

    task_symbol = built.symbol_record_offsets["trampoline.reduce_mod.f_lock"]
    old_address = struct.unpack_from(
        "<Q",
        built.payload,
        task_symbol + 8,
    )[0]
    wrong_slot = _replace_u64(
        built.payload,
        task_symbol + 8,
        old_address - 16,
    )
    with pytest.raises(FACTS.ProgramContractError, match="slot 20"):
        FACTS.parse_program_elf(wrong_slot, logical_coordinate=(0, 0))


def test_hidden_local_runtime_helpers_are_accepted_but_contract_symbols_fail_closed() -> (
    None
):
    built = _build_elf(role="program")
    helper_symbol = built.symbol_record_offsets["__divsf3"]
    hidden_helper = _replace_bytes(built.payload, helper_symbol + 5, b"\x02")
    FACTS.parse_program_elf(hidden_helper, logical_coordinate=(0, 0))

    task_symbol = built.symbol_record_offsets["trampoline.generic_send_task"]
    hidden_task = _replace_bytes(built.payload, task_symbol + 5, b"\x02")
    with pytest.raises(FACTS.ElfFormatError, match="contract symbol visibility"):
        FACTS.parse_program_elf(hidden_task, logical_coordinate=(0, 0))

    exported_symbol = built.symbol_record_offsets["program"]
    hidden_export = _replace_bytes(built.payload, exported_symbol + 5, b"\x02")
    with pytest.raises(FACTS.ElfFormatError, match="contract symbol visibility"):
        FACTS.parse_program_elf(hidden_export, logical_coordinate=(0, 0))

    internal_helper = _replace_bytes(built.payload, helper_symbol + 5, b"\x01")
    with pytest.raises(FACTS.ElfFormatError, match="symbol visibility"):
        FACTS.parse_program_elf(internal_helper, logical_coordinate=(0, 0))


def test_exact_program_colors_and_memcpy_routes_fail_closed() -> None:
    built = _build_elf(role="program")
    assert b'"tx":["east"]' in built.payload
    mutated = built.payload.replace(
        b'"tx":["east"]',
        b'"tx":["west"]',
        1,
    )
    with pytest.raises(
        FACTS.ProgramContractError,
        match="color set, routes, or known names",
    ):
        FACTS.parse_program_elf(mutated, logical_coordinate=(0, 0))


@pytest.mark.parametrize(
    ("section", "word_index"),
    [
        (".ce_in_q", 4),
        (".ce_in_q", 5),
        (".ce_in_q", 6),
        (".ce_in_q", 7),
        (".ce_in_q", 8),
        (".ce_in_q", 9),
        (".ce_out_q", 2),
        (".ce_out_q", 3),
        (".ce_out_q", 4),
    ],
)
def test_every_q2_q3_q4_word_is_authenticated(
    section: str,
    word_index: int,
) -> None:
    built = _build_elf(role="program", px=1)
    offset = built.section_file_offsets[section] + word_index * 2
    old_word = struct.unpack_from("<H", built.payload, offset)[0]
    mutated = _replace_u16(built.payload, offset, old_word ^ 1)
    with pytest.raises(FACTS.ProgramContractError, match="queue"):
        FACTS.parse_program_elf(mutated, logical_coordinate=(1, 0))


def test_blocked_ut_and_memory_policy_are_separate_failures() -> None:
    built = _build_elf(role="program")
    blocked_offset = built.section_file_offsets[".blocked_ut_ival"]
    blocked = _replace_u32(built.payload, blocked_offset, 1 << 2)
    with pytest.raises(FACTS.ProgramContractError, match="blocked required UT 2"):
        FACTS.parse_program_elf(blocked, logical_coordinate=(0, 0))

    high = _build_elf(
        role="program",
        task_address=35_000,
    )
    with pytest.raises(FACTS.MemoryPolicyError, match="policy"):
        FACTS.parse_program_elf(high.payload, logical_coordinate=(0, 0))


@pytest.mark.parametrize("side", ["east", "west"])
def test_helpers_are_structural_and_never_claim_dsr_semantics(
    side: str,
) -> None:
    built = _build_elf(role=side)
    facts = FACTS.parse_helper_elf(
        built.payload,
        side=side,
        expected_fabric_dimensions=(10, 3),
    )
    assert facts.side == side
    assert facts.source_filename.endswith("mux.csl" if side == "east" else "demux.csl")
    assert facts.dsr_semantics_authenticated is False
    with pytest.raises(FACTS.ProgramContractError, match="helper role"):
        FACTS.parse_helper_elf(
            built.payload,
            side="west" if side == "east" else "east",
            expected_fabric_dimensions=(10, 3),
        )


def test_helper_cannot_alias_a_program_role() -> None:
    helper = _build_elf(role="east")
    with pytest.raises(FACTS.ProgramContractError):
        FACTS.parse_program_elf(
            helper.payload,
            logical_coordinate=(0, 0),
        )


def test_exact_string_parameter_schema() -> None:
    valid = b'{"params":{"width":"3","height":"1","REDUCE_COLOR_ID":"8"},'
    valid += b'"colors":{}}'
    assert FACTS.parse_experiment016_parameters(valid) == (
        FACTS.ParameterFacts(width=3, height=1, reduce_color_id=8)
    )
    invalid = [
        b'{"params":{"width":3,"height":"1","REDUCE_COLOR_ID":"8"},"colors":{}}',
        valid + b"{}",
        (
            b'{"params":{"width":"3","height":"1","height":"1",'
            b'"REDUCE_COLOR_ID":"8"},"colors":{}}'
        ),
        (
            b'{"params":{"width":"3","height":"1","REDUCE_COLOR_ID":"8",'
            b'"extra":"0"},"colors":{}}'
        ),
        b'{"params":{"width":"3","height":"1","REDUCE_COLOR_ID":"8"},"colors":{"x":1}}',
    ]
    for payload in invalid:
        with pytest.raises(FACTS.CompilerJsonError):
            FACTS.parse_experiment016_parameters(payload)


def test_rpc_schema_uses_exact_ints_and_exact_ledger() -> None:
    facts = FACTS.parse_experiment016_rpc(_rpc_payload())
    assert {fact.name for fact in facts} == {
        "program",
        "arena",
        "status",
        "trace",
        "reset_and_validate",
        "run_program",
    }
    assert all(type(fact.symbol_id) is int for fact in facts)

    value = json.loads(_rpc_payload())
    value["rpc_symbols"][0]["id"] = True
    with pytest.raises(FACTS.CompilerJsonError, match="exact integer"):
        FACTS.parse_experiment016_rpc(json.dumps(value).encode("ascii"))

    value = json.loads(_rpc_payload())
    value["rpc_symbols"][1]["id"] = value["rpc_symbols"][0]["id"]
    with pytest.raises(FACTS.CompilerJsonError, match="unique"):
        FACTS.parse_experiment016_rpc(json.dumps(value).encode("ascii"))

    value = json.loads(_rpc_payload())
    value["rpc_symbols"][0]["extra"] = 0
    with pytest.raises(FACTS.CompilerJsonError, match="fields"):
        FACTS.parse_experiment016_rpc(json.dumps(value).encode("ascii"))


def test_exact_ansi_route_stdout_has_twenty_rows_and_success() -> None:
    facts = FACTS.parse_experiment016_route_stdout(_route_stdout())
    assert len(facts.rows) == 20
    assert facts.declared_row_count == 20
    assert facts.ansi_sgr_sequence_count == 10
    assert facts.terminal_success_text_present is True
    assert facts.experiment016_contract_observed is False
    assert facts.production_contract_eligible is False
    assert "not an Experiment 016" in facts.envelope_basis
    assert FACTS.EXPERIMENT016_ROUTE_STDOUT_CONTRACT_OBSERVED is False
    assert [row.coordinate for row in facts.rows].count((0, 0)) == 6
    assert [row.coordinate for row in facts.rows].count((1, 0)) == 8
    assert [row.coordinate for row in facts.rows].count((2, 0)) == 6


@pytest.mark.parametrize(
    "mutator",
    [
        lambda value: value.replace(b"\x1b[34m", b"\x1b[2J", 1),
        lambda value: value.replace(b"\x1b[34m", b"\x1b[35m", 1),
        lambda value: value.replace(b"\x1b[34m", b"\x1b[1m\x1b[34m", 1),
        lambda value: value.replace(
            b"\x1b[34m",
            b"",
        ).replace(b"\x1b[0m", b""),
        lambda value: b"\x1b[34m[INFO]\x1b[0m arbitrary prefix\n" + value,
        lambda value: value.replace(
            b"=== Beginning compilation ===",
            b"=== Compilation failed ===",
            1,
        ),
        lambda value: value.replace(
            b"\x1b[34m[INFO]\x1b[0m === Beginning compilation ===\n",
            b"\x1b[34m[INFO]\x1b[0m === Beginning compilation ===\n"
            b"\x1b[34m[INFO]\x1b[0m [ERROR] compiler failed\n",
            1,
        ),
        lambda value: value.replace(b"| 0     |", b"|\t0     |", 1),
        lambda value: b"\xc2\xa9" + value,
        lambda value: value.replace(b"Total 20", b"Total 19"),
        lambda value: value.replace(
            b"\x1b[34m[INFO]\x1b[0m Compilation successful\n",
            b"",
        ),
        lambda value: value.replace(b"| W         |", b"| X         |", 1),
        lambda value: value.replace(
            b"|       |       |       |",
            b"|       | rx=R  |       |",
            1,
        ),
        lambda value: value[:-1],
    ],
)
def test_route_stdout_adversarial_bytes_fail_closed(mutator) -> None:
    with pytest.raises(FACTS.CompilerRouteError):
        FACTS.parse_experiment016_route_stdout(mutator(_route_stdout()))


def test_route_stdout_rejects_reordering_and_ambiguous_carry() -> None:
    reordered = list(_ROUTE_ROWS)
    reordered[0], reordered[1] = reordered[1], reordered[0]
    with pytest.raises(FACTS.CompilerRouteError, match="exact 20 rows"):
        FACTS.parse_experiment016_route_stdout(_route_stdout(tuple(reordered)))

    ambiguous = _route_stdout().replace(
        b"|          | 2     |",
        b"|    0,0   | 2     |",
        1,
    )
    with pytest.raises(FACTS.CompilerRouteError, match="carry-forward"):
        FACTS.parse_experiment016_route_stdout(ambiguous)


def test_symbol_ranges_permissions_and_symbolic_scope() -> None:
    built = _build_elf(role="program")
    program_symbol = built.symbol_record_offsets["program"]
    overflow = _replace_u64(
        built.payload,
        program_symbol + 8,
        (1 << 64) - 128,
    )
    with pytest.raises(FACTS.ElfFormatError, match="overflows"):
        FACTS.parse_program_elf(overflow, logical_coordinate=(0, 0))

    outside = _replace_u64(
        built.payload,
        program_symbol + 8,
        640 + 900,
    )
    with pytest.raises(FACTS.ElfFormatError, match="not contained"):
        FACTS.parse_program_elf(outside, logical_coordinate=(0, 0))

    text_header = built.section_header_offsets[".text"]
    non_executable = _replace_u64(built.payload, text_header + 8, 0x2)
    with pytest.raises(
        FACTS.ProgramContractError,
        match="executable .text",
    ):
        FACTS.parse_program_elf(non_executable, logical_coordinate=(0, 0))

    bss_header = built.section_header_offsets[".bss"]
    non_writable = _replace_u64(built.payload, bss_header + 8, 0x2)
    with pytest.raises(
        FACTS.ProgramContractError,
        match="allocated writable NOBITS",
    ):
        FACTS.parse_program_elf(non_writable, logical_coordinate=(0, 0))

    task_header = built.section_header_offsets[".task_table"]
    non_executable_task = _replace_u64(
        built.payload,
        task_header + 8,
        0x2,
    )
    with pytest.raises(
        FACTS.ProgramContractError,
        match="executable 64 x 16 task table",
    ):
        FACTS.parse_program_elf(
            non_executable_task,
            logical_coordinate=(0, 0),
        )


def test_local_load_reservations_overflow_and_48k_policy() -> None:
    built = _build_elf(role="program")
    low_header = built.program_header_offsets[1]
    old_memory_size = struct.unpack_from("<Q", built.payload, low_header + 40)[0]
    unsectioned = _replace_u64(
        built.payload,
        low_header + 40,
        old_memory_size + 64,
    )
    with pytest.raises(FACTS.ElfFormatError, match="unsectioned tail"):
        FACTS.parse_program_elf(unsectioned, logical_coordinate=(0, 0))

    outside_local = _replace_u64(
        built.payload,
        low_header + 40,
        48 * 1024 + 1,
    )
    with pytest.raises(FACTS.ElfFormatError, match="exceeds local memory"):
        FACTS.parse_program_elf(outside_local, logical_coordinate=(0, 0))

    overflow = _replace_u64(
        built.payload,
        low_header + 16,
        (1 << 64) - 64,
    )
    overflow = _replace_u64(overflow, low_header + 40, 3_000)
    with pytest.raises(FACTS.ElfFormatError, match="address overflows"):
        FACTS.parse_program_elf(overflow, logical_coordinate=(0, 0))

    exact_48k = _build_elf(role="program", task_address=48_128)
    with pytest.raises(FACTS.MemoryPolicyError, match="30%"):
        FACTS.parse_program_elf(
            exact_48k.payload,
            logical_coordinate=(0, 0),
        )


def test_reserved_file_ranges_and_conflicting_loads_fail_closed() -> None:
    built = _build_elf(role="program")
    low_header = built.program_header_offsets[1]
    header_overlap = _replace_u64(built.payload, low_header + 8, 0)
    with pytest.raises(FACTS.ElfFormatError, match="reserved ELF header"):
        FACTS.parse_program_elf(header_overlap, logical_coordinate=(0, 0))

    note_header = built.section_header_offsets[".note"]
    section_overlap = _replace_u64(built.payload, note_header + 24, 0)
    with pytest.raises(FACTS.ElfFormatError, match="reserved ELF header"):
        FACTS.parse_program_elf(section_overlap, logical_coordinate=(0, 0))

    high_header = built.program_header_offsets[2]
    conflicting = _replace_u64(built.payload, high_header + 16, 0)
    with pytest.raises(
        FACTS.ElfFormatError,
        match="conflicting overlapping PT_LOAD",
    ):
        FACTS.parse_program_elf(conflicting, logical_coordinate=(0, 0))


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@pytest.mark.artifact_required
@pytest.mark.skipif(
    not ARCHIVE.exists(),
    reason="external content-addressed Gate-E archive is not installed",
)
def test_retained_gate_e_archive_direct_formats_hashes_and_queue_decoder() -> None:
    assert _file_sha256(ARCHIVE) == ARCHIVE_SHA256
    expected = {
        f"{ARCHIVE_PREFIX}/bin/out_0_0.elf": (
            "c541891b8a00c51844fc228aa561775a1d73f76475bc0817c497a161494be018"
        ),
        f"{ARCHIVE_PREFIX}/bin/out_1_0.elf": (
            "1b76ef5efda13a2392326faf7fa6a322f9638a3d756a2b9b8cbac74eb3ad4ab4"
        ),
        f"{ARCHIVE_PREFIX}/bin/out_104_0.elf": (
            "94de5722fbe78855545b01ad3dfca9e682f5eac74fe1eb9ef8255dc591abf2f0"
        ),
        f"{ARCHIVE_PREFIX}/east/bin/out_0_0.elf": (
            "a683fda66f8d0908965be685977017c1834b37d2d56dab5d2e02a68b3de732a6"
        ),
        f"{ARCHIVE_PREFIX}/west/bin/out_0_0.elf": (
            "e2892068fa705e22fc5574c5e1bb5f04704f301718815cb8e4df51583436ec8d"
        ),
    }
    payloads: dict[str, bytes] = {}
    with tarfile.open(ARCHIVE, mode="r:gz") as archive:
        for member_name, expected_sha in expected.items():
            member = archive.getmember(member_name)
            assert member.isfile()
            stream = archive.extractfile(member)
            assert stream is not None
            payload = stream.read()
            assert hashlib.sha256(payload).hexdigest() == expected_sha
            payloads[member_name] = payload

    program_coordinates = {
        f"{ARCHIVE_PREFIX}/bin/out_0_0.elf": (4, 1),
        f"{ARCHIVE_PREFIX}/bin/out_1_0.elf": (5, 1),
        f"{ARCHIVE_PREFIX}/bin/out_104_0.elf": (18, 7),
    }
    for member_name, physical_coordinate in program_coordinates.items():
        facts = FACTS.parse_elf_structure(
            payloads[member_name],
            label=member_name,
            expected_fabric_dimensions=(22, 9),
        )
        assert facts.physical_coordinate == physical_coordinate
        assert facts.note.name == "Cerebras"
        assert (
            facts.local_allocated_section_extent_bytes
            == facts.local_pt_load_reservation_extent_bytes
        )
        assert (
            facts.local_conservative_address_space_extent_bytes
            == facts.local_allocated_section_extent_bytes
        )

    east_name = f"{ARCHIVE_PREFIX}/east/bin/out_0_0.elf"
    west_name = f"{ARCHIVE_PREFIX}/west/bin/out_0_0.elf"
    east = FACTS.parse_helper_elf(
        payloads[east_name],
        side="east",
        expected_fabric_dimensions=(22, 9),
        label=east_name,
    )
    west = FACTS.parse_helper_elf(
        payloads[west_name],
        side="west",
        expected_fabric_dimensions=(22, 9),
        label=west_name,
    )
    assert east.structure.physical_coordinate == (19, 1)
    assert west.structure.physical_coordinate == (2, 1)

    queues = FACTS.decode_command_engine_queues(
        payloads[f"{ARCHIVE_PREFIX}/bin/out_0_0.elf"],
        expected_fabric_dimensions=(22, 9),
    )
    assert queues.input_words == (
        2135,
        16,
        86,
        16,
        72,
        16,
        65,
        16,
        66,
        16,
        68,
        16,
        71,
        16,
    )
    assert queues.output_words == (336, 0, 128, 0, 48, 80, 96)
    assert queues.input_pair(2) == (0x48, 0x10)
    assert queues.output_word(2) == 0x80
