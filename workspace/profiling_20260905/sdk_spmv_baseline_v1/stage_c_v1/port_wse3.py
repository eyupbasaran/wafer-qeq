"""In-memory, authenticated WSE3 correctness port; never modifies preserved sources."""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

STAGE_A = Path(__file__).resolve().parent.parent
BOUNDS_GENERATOR_SHA256 = "0027968272d366d9aad38140cea178f1eacbf42d299b42f0160258917fd80e3d"
KERNEL = "benchmarks/spmv-hypersparse/src/kernel.csl"
LAYOUT = "benchmarks/spmv-hypersparse/src/layout.csl"
PE = "benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl"
INPUT_SHA256 = {
    KERNEL: "17edad4a7d58580969e3931db918e334fe60336704aa695d326667486a869503",
    LAYOUT: "6f8fcb7368fe1e512c5bdf10a226db472e49ed3009811d4b54bac79d477530c9",
    PE: "906f802694dc6e7000a2d72b83406a964401edc426da59f83a8603ad4ccdbf3a",
}

KERNEL_EDITS = (
    ("param reduceParams;\n", ""),
    ("// temporary buffer for allreduce\nvar dot = @zeros([1]f32);\n", ""),
    ("     .input_queues=[4]u16{4, 1, 6, 7},", "     .input_queues=[4]u16{4, 5, 6, 7},"),
    ("""// allreduce uses input queue/output queue 5
// dest_dsr and src0_dsr must be a valid pair, for example (7,1) is invalid
const reduce_mod = @import_module( "allreduce2R1E/pe.csl", .{
     .reduce_params = reduceParams,
     .f_callback = sys_mod.unblock_cmd_stream,
     .MAX_ZDIM = 1,
     .queues = [1]u16{5},
     .dest_dsr_ids = [1]u16{7},
     .src0_dsr_ids = [1]u16{7},
     .src1_dsr_ids = [1]u16{5}
     });
""", ""),
    ("""// reference clock inside allreduce module
var time_ref_u16 = @zeros([timestamp.tsc_size_words]u16);
var ptr_time_ref_u16: [*]u16 = &time_ref_u16;
""", ""),
    ("""fn f_sync( n: i16 ) void {
   reduce_mod.allreduce(n, &dot);
}

fn f_reference_timestamps() void {

    time_ref_u16[0] = reduce_mod.tscRefBuffer[0];
    time_ref_u16[1] = reduce_mod.tscRefBuffer[1];
    time_ref_u16[2] = reduce_mod.tscRefBuffer[2];

    // the user must unblock cmd color for every PE
    sys_mod.unblock_cmd_stream();
}
""", ""),
    ('    @export_symbol(ptr_time_ref_u16, "time_ref_u16");\n', ""),
    ("    @export_symbol(f_sync);\n", ""),
    ("    @export_symbol(f_reference_timestamps);\n", ""),
)
LAYOUT_EDITS = (
    ("""// routable colors for allreduce
param allreduce_c0 = @get_color(7);
param allreduce_c1 = @get_color(8);
// entrypoint for allreduce
param allreduce_EN1: local_task_id = @get_local_task_id(9);
""", ""),
    ("""const reduce = @import_module( "allreduce2R1E/layout.csl", .{
    .colors = [2]color{allreduce_c0, allreduce_c1},
    .entrypoints = [1]local_task_id{allreduce_EN1},
    .width = pcols,
    .height = prows
    });
""", ""),
    ("            const reduceParams = reduce.get_params(pcol_id, prow_id);\n", ""),
    ("                .reduceParams = reduceParams,\n", ""),
    ('    @export_name("time_ref_u16", [*]u16, true);\n', ""),
    ('    @export_name("f_sync", fn(i16)void);\n', ""),
    ('    @export_name("f_reference_timestamps", fn()void);\n', ""),
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def reverse_edits(candidate: bytes, ledger: list[dict]) -> bytes:
    """Reverse exact byte-offset edits, including deletions, with per-step binding."""
    data = candidate
    for edit in reversed(ledger):
        if sha(data) != edit["after_sha256"]:
            raise ValueError("Reverse candidate hash differs")
        offset = edit["offset"]
        old, new = edit["old"].encode("utf-8"), edit["new"].encode("utf-8")
        if not 0 <= offset <= len(data) or data[offset:offset + len(new)] != new:
            raise ValueError("Reverse replacement bytes differ")
        data = data[:offset] + old + data[offset + len(new):]
        if sha(data) != edit["before_sha256"]:
            raise ValueError("Reverse predecessor hash differs")
    return data


def patch_source(path: str, source: bytes) -> tuple[bytes, list[dict]]:
    if path not in (KERNEL, LAYOUT) or sha(source) != INPUT_SHA256[path]:
        raise ValueError("Stage-B source pin differs or unsupported source")
    data, ledger = source, []
    for old_text, new_text in (KERNEL_EDITS if path == KERNEL else LAYOUT_EDITS):
        old, new = old_text.encode("utf-8"), new_text.encode("utf-8")
        if data.count(old) != 1:
            raise ValueError("Exact WSE3 port replacement occurrence mismatch")
        offset = data.index(old)
        changed = data[:offset] + new + data[offset + len(old):]
        ledger.append({"offset": offset, "old": old_text, "new": new_text,
                       "before_sha256": sha(data), "after_sha256": sha(changed)})
        data = changed
    if reverse_edits(data, ledger) != source:
        raise ValueError("WSE3 port reversal differs from Stage-B source")
    return data, ledger


def generate_port(vendor_root=None):
    generator_path = STAGE_A / "stage_b_v1" / "candidate_source.py"
    generator_bytes = generator_path.read_bytes()
    if sha(generator_bytes) != BOUNDS_GENERATOR_SHA256:
        raise ValueError("Stage-B generator pin differs")
    spec = importlib.util.spec_from_file_location("_qeq_authenticated_bounds_for_wse3", generator_path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(generator_bytes, str(generator_path), "exec"), module.__dict__)
    parent = module.generate_candidate(vendor_root)
    if generator_path.read_bytes() != generator_bytes:
        raise ValueError("Stage-B generator changed during authentication")
    predecessor = parent["sources"]
    for path, expected in INPUT_SHA256.items():
        if sha(predecessor[path]) != expected:
            raise ValueError("Authenticated Stage-B source pin differs")
    sources, edits = dict(predecessor), {}
    for path in (KERNEL, LAYOUT):
        sources[path], edits[path] = patch_source(path, predecessor[path])
    changed = sorted(path for path in predecessor if sources[path] != predecessor[path])
    if changed != sorted((KERNEL, LAYOUT)) or sources[PE] != predecessor[PE]:
        raise ValueError("Unexpected WSE3 port source change")
    manifest = {
        "schema": "qeq-sdk-derived-wse3-correctness-port-v1",
        "identity": "SDK-derived WSE3 correctness-only port plus bounds fix; not unmodified official SDK",
        "target_arch": "wse3",
        "upstream_commit": parent["manifest"]["upstream_commit"],
        "upstream_manifest_sha256": parent["manifest"]["upstream_manifest_sha256"],
        "bounds_generator_sha256": BOUNDS_GENERATOR_SHA256,
        "bounds_candidate_manifest": parent["manifest"],
        "changed_from_bounds_candidate": changed,
        "replacement_count": sum(len(value) for value in edits.values()),
        "edit_ledger": edits,
        "scope": "Remove unused allreduce/reference-clock RPCs and module; move SpMV RX_SOUTH input queue 1 to freed queue 5. Preserve SpMV PE arithmetic and Stage-B bounds correction byte-for-byte.",
        "input_queues": [4, 5, 6, 7], "output_queues": [2, 3],
        "removed_exports": ["time_ref_u16", "f_sync", "f_reference_timestamps"],
        "compiler_executed": False, "device_executed": False,
        "files": {path: {"bytes": len(data), "sha256": sha(data),
                          "bounds_candidate_sha256": sha(predecessor[path]),
                          "upstream_sha256": parent["manifest"]["files"][path]["upstream_sha256"],
                          "modified_from_bounds_candidate": data != predecessor[path]}
                  for path, data in sorted(sources.items())},
    }
    return {"sources": sources, "manifest": manifest}
