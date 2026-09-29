"""Independent compile-only audit for the M4 V2 Fabric Simulator candidate.

This module authenticates compiler-produced artifacts only.  It does not
compile CSL, construct an SDK runtime, launch Fabric Simulator, or establish
physical WSE-3 behavior.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


REPO_ROOT = Path(__file__).resolve().parents[2]
ELF_PARSER_PATH = (
    REPO_ROOT / "experiments" / "016_generic_csl_backend" / "compiler_facts_v2.py"
)
_ELF_SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_m4_compiler_facts_v2",
    ELF_PARSER_PATH,
)
if _ELF_SPEC is None or _ELF_SPEC.loader is None:
    raise ImportError(f"cannot load ELF parser: {ELF_PARSER_PATH}")
ELF = importlib.util.module_from_spec(_ELF_SPEC)
sys.modules[_ELF_SPEC.name] = ELF
_ELF_SPEC.loader.exec_module(ELF)

WIDTH = 15
HEIGHT = 7
N = 105
MAX_DEGREE = 66
FABRIC_DIMENSIONS = (22, 9)
FABRIC_OFFSETS = (4, 1)
LOCAL_MEMORY_LIMIT_BYTES = 48 * 1024
MINIMUM_HEADROOM_PPM = 300_000
PROGRAM_ELF_PATTERN = re.compile(r"out_(0|[1-9][0-9]*)_0[.]elf")
SOURCE_MANIFEST_LINE_PATTERN = re.compile(
    r"(?P<sha256>[0-9a-f]{64})  (?P<path>/?[A-Za-z0-9._+-]+(?:/[A-Za-z0-9._+-]+)*)"
)
SOURCE_MANIFEST_MAX_BYTES = 4 * 1024 * 1024
EXPECTED_PARAMETERS = {
    "width": "15",
    "height": "7",
    "N": "105",
    "MAX_DEGREE": "66",
    "REDUCE_COLOR_ID": "8",
}
EXPECTED_TASKS = (
    ("trampoline.exchange_send_task", 14),
    ("trampoline.exchange_recv_task", 15),
    ("trampoline.exchange_stage_task", 16),
    ("trampoline.reduce_mod.f_send_ctrl", 17),
    ("trampoline.reduce_mod.f_send_data", 18),
    ("trampoline.reduce_mod.f_state_entry", 19),
    ("trampoline.reduce_mod.f_lock", 20),
)
EXPECTED_COLOR_IDS = frozenset(range(9)) | frozenset({21, 22, 23})

_VARIABLE_TYPES = {
    "diag": "[*]f32",
    "row_length": "[*]u32",
    "columns": "[*]u32",
    "values": "[*]f32",
    "local_pair": "[*]f32",
    "schedule_tag": "[*]u32",
    "sparse_x_min_row": "[*]u32",
    "sparse_x_max_row": "[*]u32",
    "sparse_send_south_masks": "[*]u32",
    "sparse_recv_from_north_masks": "[*]u32",
    "sparse_send_north_masks": "[*]u32",
    "sparse_recv_from_south_masks": "[*]u32",
    "exchange_vector": "[*]f32",
    "ap_local": "[*]f32",
    "precheck_status": "[*]u32",
    "status": "[*]u32",
    "path_audit": "[*]u32",
    "time_words": "[*]u16",
    "exchange_time_words": "[*]u16",
    "time_ref": "[*]u16",
}
_FUNCTIONS = (
    "reset_and_validate",
    "enable_timer",
    "sync",
    "reference_timestamps",
    "exchange_spmv_packed_exact",
    "exchange_spmv_packed_sparse",
)
EXPECTED_FUNCTION_INPUTS = {
    "reset_and_validate": (("selected_arm", "i16"),),
    "enable_timer": (),
    "sync": (),
    "reference_timestamps": (),
    "exchange_spmv_packed_exact": (),
    "exchange_spmv_packed_sparse": (),
}
EXPECTED_RPC = {
    **{
        name: (f"{name}_ptr", "Var", type_name)
        for name, type_name in _VARIABLE_TYPES.items()
    },
    **{name: (name, "Func", "void") for name in _FUNCTIONS},
}


class M4CompileAuditError(ValueError):
    """The compile-only tree contradicts the M4 candidate contract."""


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _source_manifest_facts(path: Path) -> dict[str, object]:
    if not path.is_file() or path.is_symlink():
        raise M4CompileAuditError("source manifest is not a regular non-symlink file")
    resolved = path.resolve(strict=True)
    size_before = resolved.stat().st_size
    if size_before <= 0:
        raise M4CompileAuditError("source manifest is empty")
    if size_before > SOURCE_MANIFEST_MAX_BYTES:
        raise M4CompileAuditError("source manifest exceeds the size limit")
    payload = resolved.read_bytes()
    if len(payload) != size_before or len(payload) > SOURCE_MANIFEST_MAX_BYTES:
        raise M4CompileAuditError("source manifest changed while being read")
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise M4CompileAuditError("source manifest is not strict UTF-8") from error
    if b"\r" in payload or b"\0" in payload or not payload.endswith(b"\n"):
        raise M4CompileAuditError("source manifest is not strict LF-terminated text")

    entries: list[dict[str, str]] = []
    seen_paths: set[str] = set()
    for line_number, line in enumerate(text[:-1].split("\n"), start=1):
        match = SOURCE_MANIFEST_LINE_PATTERN.fullmatch(line)
        if match is None:
            raise M4CompileAuditError(
                f"source manifest line {line_number} is malformed"
            )
        manifest_path = match.group("path")
        components = manifest_path.removeprefix("/").split("/")
        if (
            not components
            or any(component in {"", ".", ".."} for component in components)
            or any(component.startswith("-") for component in components)
        ):
            raise M4CompileAuditError(
                f"source manifest line {line_number} has an unsafe path"
            )
        if manifest_path in seen_paths:
            raise M4CompileAuditError(
                f"source manifest has a duplicate path: {manifest_path}"
            )
        seen_paths.add(manifest_path)
        entries.append(
            {
                "path": manifest_path,
                "sha256": match.group("sha256"),
            }
        )
    if not entries:
        raise M4CompileAuditError("source manifest has no entries")
    return {
        "path": str(resolved),
        "sha256": _sha256_bytes(payload),
        "size_bytes": len(payload),
        "entry_count": len(entries),
    }


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise M4CompileAuditError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise M4CompileAuditError(f"non-finite JSON constant: {value}")


def _strict_json(payload: bytes, *, context: str) -> object:
    try:
        text = payload.decode("utf-8")
        return json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise M4CompileAuditError(f"{context} is not strict UTF-8 JSON") from error


def _object(value: object, *, context: str) -> dict[str, object]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise M4CompileAuditError(f"{context} is not a JSON object")
    return value


def _array(value: object, *, context: str) -> list[object]:
    if not isinstance(value, list):
        raise M4CompileAuditError(f"{context} is not a JSON array")
    return value


def _exact_int(value: object, *, context: str) -> int:
    if type(value) is not int:
        raise M4CompileAuditError(f"{context} is not an exact integer")
    return value


def _parse_parameters(payload: bytes) -> dict[str, int]:
    root = _object(_strict_json(payload, context="out.json"), context="out.json")
    if set(root) != {"params", "colors"}:
        raise M4CompileAuditError("out.json fields differ")
    colors = _object(root["colors"], context="out.json colors")
    if colors:
        raise M4CompileAuditError("out.json colors must be exactly empty")
    params = _object(root["params"], context="out.json params")
    if params != EXPECTED_PARAMETERS or any(
        not isinstance(value, str) for value in params.values()
    ):
        raise M4CompileAuditError(
            "out.json parameters are not the exact canonical decimal strings"
        )
    return {key: int(value) for key, value in EXPECTED_PARAMETERS.items()}


def _parse_rpc(payload: bytes) -> list[dict[str, object]]:
    root = _object(
        _strict_json(payload, context="out_rpc.json"),
        context="out_rpc.json",
    )
    if set(root) != {"rpc_symbols"}:
        raise M4CompileAuditError("out_rpc.json fields differ")
    raw_symbols = _array(root["rpc_symbols"], context="out_rpc.rpc_symbols")
    if len(raw_symbols) != len(EXPECTED_RPC):
        raise M4CompileAuditError("RPC export count differs")
    records: list[dict[str, object]] = []
    seen_ids: set[int] = set()
    seen_names: set[str] = set()
    seen_symbol_names: set[str] = set()
    for index, raw in enumerate(raw_symbols):
        item = _object(raw, context=f"RPC record {index}")
        kind = item.get("kind")
        required = {"id", "kind", "name", "sym_name", "type"}
        if kind == "Var":
            required.add("immutable")
            if (
                _exact_int(
                    item.get("immutable"), context=f"RPC record {index}.immutable"
                )
                != 0
            ):
                raise M4CompileAuditError(f"RPC variable record {index} is not mutable")
        elif kind != "Func":
            raise M4CompileAuditError(f"RPC record {index} kind differs")
        if kind == "Func":
            expected_inputs = EXPECTED_FUNCTION_INPUTS.get(str(item.get("name")))
            if expected_inputs is None:
                raise M4CompileAuditError(
                    f"RPC function record {index} is not in the input ledger"
                )
            if expected_inputs:
                required.add("inputs")
        if set(item) != required:
            raise M4CompileAuditError(f"RPC record {index} fields differ")
        symbol_id = _exact_int(item["id"], context=f"RPC record {index}.id")
        name = item["name"]
        symbol_name = item["sym_name"]
        type_name = item["type"]
        if (
            symbol_id <= 0
            or symbol_id > 0x7FFFFFFF
            or not isinstance(name, str)
            or not isinstance(symbol_name, str)
            or not isinstance(type_name, str)
        ):
            raise M4CompileAuditError(f"RPC record {index} scalar differs")
        if (
            symbol_id in seen_ids
            or name in seen_names
            or symbol_name in seen_symbol_names
        ):
            raise M4CompileAuditError("RPC IDs and names must be unique")
        seen_ids.add(symbol_id)
        seen_names.add(name)
        seen_symbol_names.add(symbol_name)
        if name not in EXPECTED_RPC:
            raise M4CompileAuditError(f"unexpected RPC export: {name!r}")
        if (symbol_name, kind, type_name) != EXPECTED_RPC[name]:
            raise M4CompileAuditError(f"RPC export differs: {name!r}")
        normalized_inputs: list[dict[str, str]] = []
        if kind == "Func":
            raw_inputs = item.get("inputs", [])
            if not isinstance(raw_inputs, list):
                raise M4CompileAuditError(f"RPC function inputs differ: {name!r}")
            observed_inputs: list[tuple[str, str]] = []
            for input_index, raw_input in enumerate(raw_inputs):
                input_record = _object(
                    raw_input,
                    context=f"RPC record {index}.inputs[{input_index}]",
                )
                if set(input_record) != {"name", "type"} or not all(
                    isinstance(input_record[key], str) for key in ("name", "type")
                ):
                    raise M4CompileAuditError(
                        f"RPC function input record differs: {name!r}"
                    )
                observed_inputs.append((input_record["name"], input_record["type"]))
            if tuple(observed_inputs) != expected_inputs:
                raise M4CompileAuditError(f"RPC function inputs differ: {name!r}")
            normalized_inputs = [
                {"name": input_name, "type": input_type}
                for input_name, input_type in observed_inputs
            ]
        records.append(
            {
                "id": symbol_id,
                "kind": kind,
                "name": name,
                "symbol_name": symbol_name,
                "type": type_name,
                "inputs": normalized_inputs,
            }
        )
    if seen_names != set(EXPECTED_RPC):
        raise M4CompileAuditError("RPC export-name ledger differs")
    return sorted(records, key=lambda item: str(item["name"]))


def _read_argv(path: Path) -> list[str]:
    payload = path.read_bytes()
    if not payload or not payload.endswith(b"\0"):
        raise M4CompileAuditError("compile-command.argv0 is not NUL terminated")
    raw = payload[:-1].split(b"\0")
    if not raw or any(not item for item in raw):
        raise M4CompileAuditError("compile-command.argv0 has an empty argument")
    try:
        return [item.decode("utf-8") for item in raw]
    except UnicodeDecodeError as error:
        raise M4CompileAuditError("compile-command.argv0 is not valid UTF-8") from error


def _expected_argv(compiler: Path, compiled_tree: Path) -> list[str]:
    return [
        str(compiler),
        "./experiments/006_cho105_sparse_wse/layout_m4_sparse_multicast_v2.csl",
        "--arch=wse3",
        "--fabric-dims=22,9",
        "--fabric-offsets=4,1",
        "--params=width:15,height:7,N:105,MAX_DEGREE:66,REDUCE_COLOR_ID:8",
        "--memcpy",
        "--channels=1",
        "--width-west-buf=0",
        "--width-east-buf=0",
        "-o",
        str(compiled_tree),
        "--out-routes",
    ]


def _regular_tree_files(root: Path) -> list[Path]:
    if not root.is_dir() or root.is_symlink():
        raise M4CompileAuditError("compiled tree is not a non-symlink directory")
    files: list[Path] = []
    for current, directories, names in os.walk(root, followlinks=False):
        current_path = Path(current)
        for name in directories:
            path = current_path / name
            if path.is_symlink():
                raise M4CompileAuditError(f"compiled tree contains a symlink: {path}")
        for name in names:
            path = current_path / name
            if path.is_symlink() or not path.is_file():
                raise M4CompileAuditError(
                    f"compiled tree contains a non-regular file: {path}"
                )
            files.append(path)
    files.sort(key=lambda path: path.relative_to(root).as_posix())
    if not files:
        raise M4CompileAuditError("compiled tree is empty")
    return files


def _tree_facts(root: Path) -> tuple[list[dict[str, object]], str]:
    records: list[dict[str, object]] = []
    manifest = bytearray()
    for path in _regular_tree_files(root):
        relative = path.relative_to(root).as_posix()
        digest = _sha256_file(path)
        records.append(
            {
                "path": relative,
                "sha256": digest,
                "size_bytes": path.stat().st_size,
            }
        )
        manifest.extend(f"{digest}  ./{relative}\n".encode("utf-8"))
    return records, _sha256_bytes(bytes(manifest))


def _program_paths(root: Path) -> list[tuple[int, Path]]:
    binary_dir = root / "bin"
    if not binary_dir.is_dir() or binary_dir.is_symlink():
        raise M4CompileAuditError("compiled tree lacks a regular bin directory")
    observed: dict[int, Path] = {}
    for path in binary_dir.glob("*.elf"):
        match = PROGRAM_ELF_PATTERN.fullmatch(path.name)
        if match is None:
            raise M4CompileAuditError(f"unexpected root program ELF: {path.name}")
        rank = int(match.group(1))
        if rank in observed:
            raise M4CompileAuditError(f"duplicate PE rank: {rank}")
        observed[rank] = path
    if set(observed) != set(range(N)):
        missing = sorted(set(range(N)) - set(observed))
        extra = sorted(set(observed) - set(range(N)))
        raise M4CompileAuditError(
            f"15x7 PE ELF rank set differs; missing={missing}, extra={extra}"
        )
    return sorted(observed.items())


def _exchange_color_contract(
    px: int,
    py: int,
) -> dict[str, tuple[int, tuple[str, ...], tuple[str, ...]]]:
    horizontal_ids = (1, 0, 2, 3) if px % 2 == 0 else (0, 1, 3, 2)
    vertical_ids = (4, 5, 7, 6) if py % 2 == 0 else (5, 4, 6, 7)
    return {
        "recv_west": (
            horizontal_ids[0],
            ("west",) if px > 0 else (),
            ("ramp",) if px > 0 else (),
        ),
        "send_east": (
            horizontal_ids[1],
            ("ramp",) if px < WIDTH - 1 else (),
            ("east",) if px < WIDTH - 1 else (),
        ),
        "recv_east": (
            horizontal_ids[2],
            ("east",) if px < WIDTH - 1 else (),
            ("ramp",) if px < WIDTH - 1 else (),
        ),
        "send_west": (
            horizontal_ids[3],
            ("ramp",) if px > 0 else (),
            ("west",) if px > 0 else (),
        ),
        "recv_south": (
            vertical_ids[0],
            ("south",) if py < HEIGHT - 1 else (),
            ("ramp",) if py < HEIGHT - 1 else (),
        ),
        "send_north": (
            vertical_ids[1],
            ("ramp",) if py > 0 else (),
            ("north",) if py > 0 else (),
        ),
        "recv_north": (
            vertical_ids[2],
            ("north",) if py > 0 else (),
            ("ramp",) if py > 0 else (),
        ),
        "send_south": (
            vertical_ids[3],
            ("ramp",) if py < HEIGHT - 1 else (),
            ("south",) if py < HEIGHT - 1 else (),
        ),
    }


def _validate_tasks(
    parsed: object, symbols: tuple[object, ...]
) -> list[dict[str, int | str]]:
    task_table = parsed.sections_by_name[".task_table"]
    if (
        task_table.section_type != 1
        or task_table.flags & 0x6 != 0x6
        or task_table.size_bytes != 64 * 16
    ):
        raise M4CompileAuditError(f"{parsed.structure.label} task table differs")
    facts: list[dict[str, int | str]] = []
    for symbol_name, task_id in EXPECTED_TASKS:
        matches = [symbol for symbol in symbols if symbol.name == symbol_name]
        if len(matches) != 1:
            raise M4CompileAuditError(
                f"{parsed.structure.label} task {symbol_name!r} is not unique"
            )
        symbol = matches[0]
        address = task_table.address + task_id * 16
        if (
            symbol.binding != 0
            or symbol.symbol_type != 2
            or symbol.section_index != task_table.index
            or symbol.value != address
            or symbol.size_bytes != 16
        ):
            raise M4CompileAuditError(
                f"{parsed.structure.label} task {symbol_name!r} is not at exact slot {task_id}"
            )
        facts.append({"symbol": symbol_name, "task_id": task_id, "address": address})
    return facts


def _validate_program_elf(rank: int, path: Path) -> dict[str, object]:
    px = rank % WIDTH
    py = rank // WIDTH
    label = f"M4 PE rank {rank}"
    parsed = ELF._parse_elf(
        path.read_bytes(),
        label=label,
        expected_fabric_dimensions=FABRIC_DIMENSIONS,
    )
    expected_physical = (FABRIC_OFFSETS[0] + px, FABRIC_OFFSETS[1] + py)
    if parsed.structure.physical_coordinate != expected_physical:
        raise M4CompileAuditError(f"{label} physical placement differs")

    symbols = ELF._parse_symbols(parsed)
    tasks = _validate_tasks(parsed, symbols)
    source_filename, colors = ELF._parse_debug(parsed)
    if source_filename != "./pe_m4_sparse_multicast_v2.csl":
        raise M4CompileAuditError(f"{label} source filename differs")
    by_color = {color.color_id: color for color in colors}
    if set(by_color) != EXPECTED_COLOR_IDS:
        raise M4CompileAuditError(f"{label} color-ID set differs")
    color_contract = _exchange_color_contract(px, py)
    for role, (color_id, receive, transmit) in color_contract.items():
        color = by_color[color_id]
        if (
            color.receive != receive
            or color.transmit != transmit
            or color.position_one_receive is not None
            or f"c_{role}" not in color.known_names
        ):
            raise M4CompileAuditError(f"{label} compiler route for {role} differs")

    queues = ELF._decode_queues(parsed)
    expected_inputs = {
        2: (0x48, 0x10),
        3: (0x40 | color_contract["recv_west"][0], 0x10),
        4: (0x40 | color_contract["recv_east"][0], 0x10),
        5: (0x40 | color_contract["recv_south"][0], 0x10),
        6: (0x40 | color_contract["recv_north"][0], 0x10),
    }
    expected_outputs = {
        2: 0x80,
        3: color_contract["send_east"][0] << 4,
        4: color_contract["send_west"][0] << 4,
        5: color_contract["send_north"][0] << 4,
        6: color_contract["send_south"][0] << 4,
    }
    for queue_id, expected in expected_inputs.items():
        if queues.input_pair(queue_id) != expected:
            raise M4CompileAuditError(f"{label} input queue {queue_id} differs")
    for queue_id, expected in expected_outputs.items():
        if queues.output_word(queue_id) != expected:
            raise M4CompileAuditError(f"{label} output queue {queue_id} differs")

    blocked_payload = ELF._section_payload(parsed, ".blocked_ut_ival")
    if len(blocked_payload) != 4:
        raise M4CompileAuditError(f"{label} blocked UT mask length differs")
    blocked_ut_mask = int.from_bytes(blocked_payload, "little")
    if blocked_ut_mask & (1 << 2):
        raise M4CompileAuditError(f"{label} blocks required UT 2")

    dsr_ids = sorted(
        int(match.group(1))
        for symbol in symbols
        if (match := re.fullmatch(r"__dsr_lowmeminit__([0-9]+)", symbol.name))
    )
    if not {1, 2, 3}.issubset(dsr_ids):
        raise M4CompileAuditError(
            f"{label} lacks compiler symbols for DSR 1, DSR 2, and DSR 3"
        )

    extent = parsed.structure.local_conservative_address_space_extent_bytes
    headroom = LOCAL_MEMORY_LIMIT_BYTES - extent
    headroom_ppm = headroom * 1_000_000 // LOCAL_MEMORY_LIMIT_BYTES
    if headroom_ppm < MINIMUM_HEADROOM_PPM:
        raise M4CompileAuditError(
            f"{label} fails the 30% static address-space headroom policy"
        )
    return {
        "rank": rank,
        "logical_coordinate": [px, py],
        "physical_coordinate": list(parsed.structure.physical_coordinate),
        "sha256": parsed.structure.sha256,
        "size_bytes": parsed.structure.size_bytes,
        "machine": ELF.ELF_MACHINE_WSE3,
        "source_filename": source_filename,
        "tasks": tasks,
        "blocked_ut_mask": blocked_ut_mask,
        "required_ut_2_unblocked": True,
        "dsr_lowmeminit_symbol_ids": dsr_ids,
        "queues": {
            "input_words": list(queues.input_words),
            "output_words": list(queues.output_words),
        },
        "colors": [asdict(color) for color in colors],
        "local_memory_policy": {
            "limit_bytes": LOCAL_MEMORY_LIMIT_BYTES,
            "conservative_address_space_extent_bytes": extent,
            "headroom_bytes": headroom,
            "headroom_ppm": headroom_ppm,
            "minimum_headroom_ppm": MINIMUM_HEADROOM_PPM,
            "passes": True,
        },
    }


def audit_compile_tree(
    compiled_tree: Path,
    *,
    compiler: Path,
    sdk_artifact: Path,
    expected_sdk_sha256: str,
    compile_log: Path,
    source_manifest: Path,
) -> dict[str, object]:
    for label, path in (
        ("compiled tree", compiled_tree),
        ("compiler", compiler),
        ("SDK artifact", sdk_artifact),
        ("compile log", compile_log),
        ("source manifest", source_manifest),
    ):
        if path.is_symlink():
            raise M4CompileAuditError(f"{label} must not be a symlink")
    compiled_tree = compiled_tree.resolve(strict=True)
    compiler = compiler.resolve(strict=True)
    sdk_artifact = sdk_artifact.resolve(strict=True)
    compile_log = compile_log.resolve(strict=True)
    source_manifest_facts_before = _source_manifest_facts(source_manifest)
    for label, path in (
        ("compiler", compiler),
        ("SDK artifact", sdk_artifact),
        ("compile log", compile_log),
    ):
        if not path.is_file() or path.is_symlink():
            raise M4CompileAuditError(f"{label} is not a regular non-symlink file")
    if not re.fullmatch(r"[0-9a-f]{64}", expected_sdk_sha256):
        raise M4CompileAuditError("expected SDK SHA-256 is malformed")
    observed_sdk_sha256 = _sha256_file(sdk_artifact)
    if observed_sdk_sha256 != expected_sdk_sha256:
        raise M4CompileAuditError("SDK artifact SHA-256 differs")
    compile_log_payload = compile_log.read_bytes()
    if not compile_log_payload:
        raise M4CompileAuditError("compile log is empty")

    tree_files_before, tree_root_sha256_before = _tree_facts(compiled_tree)
    argv_path = compiled_tree / "compile-command.argv0"
    observed_argv = _read_argv(argv_path)
    expected_argv = _expected_argv(compiler, compiled_tree)
    if observed_argv != expected_argv:
        raise M4CompileAuditError("compiler argv differs")
    parameters = _parse_parameters((compiled_tree / "out.json").read_bytes())
    rpc = _parse_rpc((compiled_tree / "bin" / "out_rpc.json").read_bytes())

    generated = compiled_tree / "generated"
    if generated.exists() and any(generated.rglob("*")):
        raise M4CompileAuditError(
            "compile-only tree already contains generated support artifacts"
        )
    program_elfs = [
        _validate_program_elf(rank, path)
        for rank, path in _program_paths(compiled_tree)
    ]
    tree_files, tree_root_sha256 = _tree_facts(compiled_tree)
    if (tree_files, tree_root_sha256) != (
        tree_files_before,
        tree_root_sha256_before,
    ):
        raise M4CompileAuditError("compiled tree changed during audit")
    source_manifest_facts = _source_manifest_facts(source_manifest)
    if source_manifest_facts != source_manifest_facts_before:
        raise M4CompileAuditError("source manifest changed during audit")
    return {
        "schema": "waferqeq-m4-compiled-v2-audit-v1",
        "status": "compile-only-audit-passed",
        "execution_authorized": False,
        "production_readiness_claimed": False,
        "compiled_tree": str(compiled_tree),
        "compile_argv": observed_argv,
        "parameters": parameters,
        "rpc_exports": rpc,
        "program_dimensions": [WIDTH, HEIGHT],
        "program_elf_count": len(program_elfs),
        "program_elfs": program_elfs,
        "complete_compile_tree": {
            "file_count": len(tree_files),
            "files": tree_files,
            "manifest_sha256": tree_root_sha256,
        },
        "compiler_log": {
            "path": str(compile_log),
            "sha256": _sha256_bytes(compile_log_payload),
            "size_bytes": len(compile_log_payload),
            "route_stdout_semantics_authenticated": False,
        },
        "sdk_artifact": {
            "path": str(sdk_artifact),
            "sha256": observed_sdk_sha256,
        },
        "source_manifest": source_manifest_facts,
        "authenticated_facts": {
            "elf_machine_wse3": True,
            "fabric_dimensions_22x9": True,
            "fabric_offset_4x1": True,
            "program_elf_set_15x7": True,
            "rpc_export_ledger_exact": True,
            "task_slots_14_through_20_exact": True,
            "exchange_queue_words_exact": True,
            "exchange_neighbor_color_routes_0_through_7_exact": True,
            "ut_2_unblocked": True,
            "required_dsr_symbols_1_2_3_present": True,
            "minimum_static_address_space_headroom_30_percent": True,
            "pre_compile_source_input_manifest_bound": True,
        },
        "explicit_nonclaims": {
            "physical_wse3_execution_observed": False,
            "fabric_simulator_execution_observed": False,
            "loaded_image_task_binding_authenticated": False,
            "dsr_semantics_authenticated": False,
            "reduce_color_8_route_semantics_authenticated": False,
            "compiler_resource_report_observed": False,
            "runtime_used_local_memory_measured": False,
            "compiler_stdout_route_table_contract_calibrated": False,
            "reduce_or_memcpy_route_semantics_authenticated": False,
        },
    }


def verify_junit(path: Path) -> dict[str, int]:
    if not path.is_file() or path.is_symlink():
        raise M4CompileAuditError(
            "focused-test JUnit report is not a regular non-symlink file"
        )
    try:
        root = ET.fromstring(path.read_bytes())
    except ET.ParseError as error:
        raise M4CompileAuditError("focused-test JUnit report is invalid") from error
    testcases = list(root.iter("testcase"))
    if not testcases:
        raise M4CompileAuditError("focused-test JUnit report has no test cases")
    skipped = sum(1 for testcase in testcases if testcase.find("skipped") is not None)
    failures = sum(1 for testcase in testcases if testcase.find("failure") is not None)
    errors = sum(1 for testcase in testcases if testcase.find("error") is not None)
    if skipped or failures or errors:
        raise M4CompileAuditError(
            "focused-test JUnit report is not all-pass with zero skips"
        )
    return {
        "tests": len(testcases),
        "skipped": skipped,
        "failures": failures,
        "errors": errors,
    }


def _canonical_json_bytes(record: dict[str, object]) -> bytes:
    return (
        json.dumps(
            record,
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def _write_exclusive(path: Path, record: dict[str, object]) -> None:
    if not path.parent.is_dir() or path.parent.is_symlink():
        raise M4CompileAuditError(
            "receipt parent is not a regular non-symlink directory"
        )
    with path.open("xb") as handle:
        handle.write(_canonical_json_bytes(record))


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-junit", type=Path)
    parser.add_argument("--compiled-tree", type=Path)
    parser.add_argument("--compiler", type=Path)
    parser.add_argument("--sdk-artifact", type=Path)
    parser.add_argument("--expected-sdk-sha256")
    parser.add_argument("--compile-log", type=Path)
    parser.add_argument("--source-manifest", type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.verify_junit is not None:
        forbidden = (
            args.compiled_tree,
            args.compiler,
            args.sdk_artifact,
            args.expected_sdk_sha256,
            args.compile_log,
            args.source_manifest,
            args.output,
        )
        if any(value is not None for value in forbidden):
            raise M4CompileAuditError(
                "--verify-junit is mutually exclusive with compile audit"
            )
        result: dict[str, object] = verify_junit(args.verify_junit)
    else:
        required = {
            "compiled_tree": args.compiled_tree,
            "compiler": args.compiler,
            "sdk_artifact": args.sdk_artifact,
            "expected_sdk_sha256": args.expected_sdk_sha256,
            "compile_log": args.compile_log,
            "source_manifest": args.source_manifest,
            "output": args.output,
        }
        missing = sorted(name for name, value in required.items() if value is None)
        if missing:
            raise M4CompileAuditError(f"compile audit arguments are missing: {missing}")
        result = audit_compile_tree(
            args.compiled_tree,
            compiler=args.compiler,
            sdk_artifact=args.sdk_artifact,
            expected_sdk_sha256=args.expected_sdk_sha256,
            compile_log=args.compile_log,
            source_manifest=args.source_manifest,
        )
        _write_exclusive(args.output, result)
    print(
        "RESULT_JSON="
        + json.dumps(
            result,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
