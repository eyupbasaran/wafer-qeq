"""Authenticated in-memory WSE3 fixed-output-queue derivative. No SDK or writes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
PARENT_PACKAGE = HERE.parent / "stage_c_v1" / "package-v1"
PARENT_MANIFEST_SHA256 = "bca02be2a8ddb532ba1449eafe2999160858e901b7ad46c176820bcbf5e3b66a"
PARENT_PORT_MANIFEST_SHA256 = "b59c3df085d33729dfc891b3a16fb09b1aadee7f8e1977022ceea77ad7168b0e"
KERNEL = "benchmarks/spmv-hypersparse/src/kernel.csl"
LAYOUT = "benchmarks/spmv-hypersparse/src/layout.csl"
PE = "benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl"
INPUT_SHA256 = {
    KERNEL: "2a4a8abb6b4662c02975cc728bc3fe1d8dab5a2e62e7f3b11c8910682c8ac61b",
    LAYOUT: "643635ed9466da29d8678c4c0190bd58b4a026f49feae557eb9f7f312c99ed50",
    PE: "906f802694dc6e7000a2d72b83406a964401edc426da59f83a8603ad4ccdbf3a",
}

# (old bytes as text, new bytes as text, exact expected occurrence count).
KERNEL_EDITS = (
    ("// input_queues cannot overlap with output_queues",
     "// WSE3: input/output queue namespaces may overlap; W/E sends explicitly use UT2/3.", 1),
    ("     .output_queues=[2]u16{2,3},", "     .output_queues=[4]u16{2,3,4,5},", 1),
)
OUTPUT_INIT = """    // WSE3 fixed output colors; queues are never recolored between phases or calls.
    @initialize_queue(@get_output_queue(TX_NORTH_Q), .{.color = north_train});
    @initialize_queue(@get_output_queue(TX_SOUTH_Q), .{.color = south_train});
    @initialize_queue(@get_output_queue(TX_WEST_Q), .{.color = tx_west_train});
    @initialize_queue(@get_output_queue(TX_EAST_Q), .{.color = tx_east_train});
"""
INPUT_LAST = "    @initialize_queue(@get_input_queue(RX_EAST_Q), .{.color = rx_west_train});\n"
WEST_LOAD = "@load_to_dsr(tx_west_dsr, tx_west_dsd, .{ .async = true, .activate = tx_west_task });"
EAST_LOAD = "@load_to_dsr(tx_east_dsr, tx_east_dsd, .{ .async = true, .activate = tx_east_task });"
WEST_LOAD_NEW = "@load_to_dsr(tx_west_dsr, tx_west_dsd, .{ .async = true, .activate = tx_west_task, .ut_id = @get_ut_id(2) });"
EAST_LOAD_NEW = "@load_to_dsr(tx_east_dsr, tx_east_dsd, .{ .async = true, .activate = tx_east_task, .ut_id = @get_ut_id(3) });"
GUARD_VARS = """// WSE3 phase guard: request flags above do not imply reset-send completion.
var is_tx_north_reset_complete: bool = false;
var is_tx_south_reset_complete: bool = false;
var reduction_started: bool = false;
"""
GUARD_RESET = """    is_tx_north_reset_complete = false;
    is_tx_south_reset_complete = false;
    reduction_started = false;
"""
COMPUTE_DONE_OLD = """fn compute_done() void {
    if (!is_north_train_running and !is_south_train_running and is_local_compute_done) {
        start_reduce();
    }
}"""
COMPUTE_DONE_NEW = """fn compute_done() void {
    if (!reduction_started and is_tx_north_reset_complete and is_tx_south_reset_complete and
        !is_north_train_running and !is_south_train_running and is_local_compute_done) {
        reduction_started = true;
        start_reduce();
    }
}"""
GUARD_EDITS = (
    ("var is_tx_south_done: bool = false;\n", "var is_tx_south_done: bool = false;\n" + GUARD_VARS, 1),
    ("""    } else {
        // tx is started only after rx is done
        if (is_compute_north_done) {""", """    } else {
        is_tx_north_reset_complete = true;
        // tx is started only after rx is done
        if (is_compute_north_done) {""", 1),
    ("""    } else {
        // tx is started only after rx is done
        if (is_compute_south_done) {""", """    } else {
        is_tx_south_reset_complete = true;
        // tx is started only after rx is done
        if (is_compute_south_done) {""", 1),
    (COMPUTE_DONE_OLD, COMPUTE_DONE_NEW, 1),
    ("    is_tx_south_done = false;\n", "    is_tx_south_done = false;\n" + GUARD_RESET, 1),
)
PE_EDITS = (
    ("param output_queues:[2]u16;", "param output_queues:[4]u16;", 1),
    ("const TX_WEST_Q: u16 = output_queues[0];", "const TX_WEST_Q: u16 = output_queues[2];", 1),
    ("const TX_EAST_Q: u16 = output_queues[1];", "const TX_EAST_Q: u16 = output_queues[3];", 1),
    ("    .fabric_color = north_train,\n", "", 3),
    ("    .fabric_color = south_train,\n", "", 3),
    ("    .fabric_color = tx_west_train,\n", "", 1),
    ("    .fabric_color = tx_east_train,\n", "", 1),
    (WEST_LOAD, WEST_LOAD_NEW, 9),
    (EAST_LOAD, EAST_LOAD_NEW, 9),
    (INPUT_LAST, INPUT_LAST + OUTPUT_INIT, 1),
) + GUARD_EDITS


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _relative(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if not path.parts or path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name or path.as_posix() != name:
        raise ValueError("Unsafe frozen package path")
    return path


def authenticate_parent(parent_package=None):
    """Read and bind the complete 74-file preserved package; execute none of it."""
    root = Path(parent_package) if parent_package is not None else PARENT_PACKAGE
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Invalid parent package root")
    manifest_path = root / "package_manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    if sha(manifest_bytes) != PARENT_MANIFEST_SHA256:
        raise ValueError("Parent package manifest pin differs")
    manifest = json.loads(manifest_bytes)
    if manifest["schema"] != "qeq-sdk-native-stage-c-package-v1" or len(manifest["files"]) != 73:
        raise ValueError("Parent package schema or inventory differs")
    actual = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Symlink in parent package")
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
    if actual != set(manifest["files"]) | {"package_manifest.json"}:
        raise ValueError("Parent complete file inventory differs")
    verified = {}
    for name, record in manifest["files"].items():
        path = root.joinpath(*_relative(name).parts)
        data = path.read_bytes()
        if len(data) != record["bytes"] or sha(data) != record["sha256"]:
            raise ValueError("Parent file pin differs: " + name)
        verified[name] = data
    if sha(verified["port-manifest.json"]) != PARENT_PORT_MANIFEST_SHA256:
        raise ValueError("Parent port manifest pin differs")
    port_manifest = json.loads(verified["port-manifest.json"])
    source = {name.removeprefix("source/"): data for name, data in verified.items() if name.startswith("source/")}
    if len(source) != 11 or set(source) != set(port_manifest["files"]):
        raise ValueError("Parent source inventory differs")
    for name, data in source.items():
        record = port_manifest["files"][name]
        if len(data) != record["bytes"] or sha(data) != record["sha256"]:
            raise ValueError("Parent source and port manifest disagree")
    # Bind the same bytes used above and reject a concurrent local source change.
    if manifest_path.read_bytes() != manifest_bytes:
        raise ValueError("Parent manifest changed during authentication")
    for name, data in verified.items():
        if root.joinpath(*_relative(name).parts).read_bytes() != data:
            raise ValueError("Parent changed during authentication: " + name)
    return source, port_manifest


def reverse_edits(candidate: bytes, ledger: list[dict]) -> bytes:
    data = candidate
    for edit in reversed(ledger):
        if sha(data) != edit["after_sha256"]:
            raise ValueError("Reverse candidate pin differs")
        offset = edit["offset"]
        old, new = edit["old"].encode(), edit["new"].encode()
        if not 0 <= offset <= len(data) or data[offset:offset + len(new)] != new:
            raise ValueError("Reverse edit position differs")
        data = data[:offset] + old + data[offset + len(new):]
        if sha(data) != edit["before_sha256"]:
            raise ValueError("Reverse predecessor pin differs")
    return data


def patch_source(path: str, original: bytes):
    if path not in (KERNEL, PE) or sha(original) != INPUT_SHA256[path]:
        raise ValueError("Source pin differs or unsupported source")
    data, ledger = original, []
    for old_text, new_text, count in (KERNEL_EDITS if path == KERNEL else PE_EDITS):
        old, new = old_text.encode(), new_text.encode()
        if data.count(old) != count:
            raise ValueError("Exact replacement census differs")
        # Search from the end so each prescribed old occurrence is replaced once,
        # even when an insertion contains the complete old prefix.
        positions, start = [], 0
        for _ in range(count):
            offset = data.index(old, start)
            positions.append(offset)
            start = offset + len(old)
        for offset in reversed(positions):
            changed = data[:offset] + new + data[offset + len(old):]
            ledger.append({"offset": offset, "old": old_text, "new": new_text,
                           "before_sha256": sha(data), "after_sha256": sha(changed)})
            data = changed
    if reverse_edits(data, ledger) != original:
        raise ValueError("Reversal failed to reproduce exact v1 source")
    return data, ledger


def generate_port(parent_package=None):
    original, parent_manifest = authenticate_parent(parent_package)
    for name, expected in INPUT_SHA256.items():
        if sha(original[name]) != expected:
            raise ValueError("Pinned v1 source differs")
    source, edits = dict(original), {}
    for name in (KERNEL, PE):
        source[name], edits[name] = patch_source(name, original[name])
    changed = sorted(name for name in source if source[name] != original[name])
    if changed != sorted((KERNEL, PE)):
        raise ValueError("Unexpected changed source inventory")
    manifest = {
        "schema": "qeq-sdk-derived-wse3-fixed-output-queues-v2",
        "identity": "SDK-derived bounds-corrected WSE3 fixed-output-queue and reset-completion-guard port; not unmodified official SDK",
        "target_arch": "wse3",
        "parent_package_manifest_sha256": PARENT_MANIFEST_SHA256,
        "parent_port_manifest_sha256": PARENT_PORT_MANIFEST_SHA256,
        "upstream_commit": parent_manifest["upstream_commit"],
        "upstream_manifest_sha256": parent_manifest["upstream_manifest_sha256"],
        "changed_from_v1": changed,
        "replacement_count": sum(len(items) for items in edits.values()),
        "edit_ledger": edits,
        "input_queues": [4, 5, 6, 7],
        "output_queues_north_south_west_east": [2, 3, 4, 5],
        "output_microthreads_north_south_west_east": [2, 3, 2, 3],
        "explicit_west_east_load_counts": [9, 9],
        "phase_contract": "Retain original north/west and south/east send DSR reuse. New reset-completed flags distinguish second tx_done callbacks from reset requests; compute_done requires both flags and a one-shot reduction_started latch. All three flags reset per call. Fixed output colors require no recolor/flush protocol.",
        "phase_guard_added_bool_count": 3,
        "scope": "Expand output queue parameter, bind four fixed directional colors, remove eight DSD fabric_color fields, and explicitly bind all eighteen west/east fabric DSR loads to original send UT2/3. Add two reset-completed flags and a one-shot reduction latch to constrain vertical-to-horizontal phase transition. Explanatory comments updated. No FP32 arithmetic, routing, data-buffer, export, fixture or numerical-policy changes; three boolean state variables and completion gating are added.",
        "syntax_sources": [
            "https://sdk.cerebras.ai/csl/language/microthreads_wse3",
            "https://sdk.cerebras.ai/csl/language/builtins#initialize-queue",
            "https://github.com/Cerebras/sdk-examples/blob/4866cf330333446cb5e529e10f36be4600d1df29/tutorials/topic-15-wse3-microthreads/left_pe.csl",
        ],
        "compiler_executed": False, "device_executed": False,
        "files": {name: {"bytes": len(data), "sha256": sha(data),
                          "v1_sha256": sha(original[name]),
                          "upstream_sha256": parent_manifest["files"][name]["upstream_sha256"],
                          "modified_from_v1": data != original[name]}
                  for name, data in sorted(source.items())},
    }
    return {"sources": source, "manifest": manifest}
