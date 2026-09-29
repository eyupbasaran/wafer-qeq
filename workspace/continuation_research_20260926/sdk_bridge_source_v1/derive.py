"""Local-only wrapper derivation; native SpMV and all matrix files are copied exactly."""
from pathlib import Path
import difflib
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARENT = ROOT / "continuation_research_20260912/full3000_operator_v1/partition_candidate_v1"
PARENT_SHA = "fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d"
NATIVE_SHA = "cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b"
POLICY = "prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1"
FAULT = "Authenticated immutable matrix and transpose plan; arbitrary post-admission static-memory corruption excluded; all dynamic outputs and lifecycle require independent acceptance"
FIXTURE = HERE.parent / "sdk_bridge_fixture_v1/fixture-v1"
FIXTURE_MANIFEST_SHA = "91aebf9ea9e1af965279525bbfef04e0351d4ba6ac6ee3cb2ecca3b075b001c5"
INPUT_SHA = "b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880"
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=1380,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)

EXTRA = {
    "run_config": ("u32", 2), "input_bits": ("u32", 6),
    "output_history_bits": ("u32", 6), "row_history_bits": ("u32", 6),
    "x_history_bits": ("u32", 6), "bridge_status": ("u32", 24),
    "bridge_lifecycle": ("u32", 4), "root_time": ("u16", 6),
    "bridge_time_words": ("u16", 30), "native_status_history": ("u32", 48),
    "wrapper_status_history": ("u32", 24), "body_status_history": ("u32", 8),
    "transpose_status_history": ("u32", 24), "transpose_received_history": ("u32", 8),
    "transpose_phase_history": ("f32", 18), "transpose_init_history": ("f32", 6),
    "ready_history": ("f32", 6), "done_history": ("f32", 6),
    "time_history_words": ("u32", 12),
}

HELPERS = r'''
const BRIDGE_BOOT: u32 = 9;
const BRIDGE_SETUP: u32 = 10;
const BRIDGE_POISON: u32 = 0xdeadbeef;
var bridge_clock = @zeros([3]u16);
fn bridge_regular(bits: u32) bool {
    const magnitude: u32 = bits & 0x7fffffff;
    return (bits & 0x7f800000) != 0x7f800000 and
        (magnitude == 0 or magnitude >= 0x00800000);
}
fn bridge_stamp(index: u16) void {
    timestamp.get_timestamp(&bridge_clock);
    for (@range(u16, 3)) |j| { bridge_time_words[3 * index + j] = bridge_clock[j]; }
}
fn bridge_census_ok() bool {
    return collective[0] == @as(f32, P) and
        collective[1] == @as(f32, P * epoch_config[0]) and collective[2] == 0.0;
}
fn bridge_agreement() void {
    collective[0] = 1.0;
    collective[1] = @as(f32, epoch_config[0]);
    collective[2] = if (cumulative_errors[0] == 0) @as(f32, 0) else @as(f32, 1);
    reduce_mod.allreduce(3, &collective, reduce_mod.TYPE_BINARY_OP.ADD);
}
fn bridge_validate_static() void {
    // All live coefficients, indices, counts and immutable transpose ownership
    // require the independent all-owner initialized-ELF proof before runtime.
    if (local_nnz[0] > max_local_nnz or local_nnz_cols[0] > max_local_nnz_cols or
        local_nnz_rows[0] > max_local_nnz_rows or px >= 40 or py >= 25) {
        record_wrapper_error();
    }
    bridge_status[21] += 1;
}
fn bridge_begin_epoch() void {
    const e: u16 = @as(u16, epoch_config[0] - 1);
    bridge_stamp(3 + 3 * e);
    for (@range(u16, 12)) |j| { wrapper_status[j] = 0; }
    for (@range(u16, 6)) |j| { time_words[j] = 0; }
    for (@range(u16, 3)) |j| {
        ready_result[j] = 0.0; done_result[j] = 0.0;
        t0[j] = 0; t1[j] = 0; tq[j] = 0;
        q_ready_result[j] = 0.0; q_ready_time_words[j] = 0;
        const raw: u32 = input_bits[3 * e + j];
        row_input_bits[j] = if ((raw & 0x7fffffff) == 0) @as(u32, 0) else raw;
        row_history_bits[3 * e + j] = row_input_bits[j];
        bridge_status[20] += 1;
    }
    q_ready_clock_status[0] = 0;
    wrapper_status[1] = epoch_config[0];
    if (local_wrapper_errors() != 0) { record_wrapper_error(); }
    wrapper_phase = READY; wrapper_status[2] = wrapper_phase;
    bridge_agreement();
}
fn bridge_capture_epoch() void {
    const e: u16 = @as(u16, epoch_config[0] - 1);
    for (@range(u16, 24)) |j| { native_status_history[24 * e + j] = native_status[j]; }
    for (@range(u16, 12)) |j| {
        wrapper_status_history[12 * e + j] = wrapper_status[j];
        transpose_status_history[12 * e + j] = transpose_status[j];
    }
    for (@range(u16, 4)) |j| {
        body_status_history[4 * e + j] = body_status[j];
        transpose_received_history[4 * e + j] = transpose_received[j];
    }
    for (@range(u16, 9)) |j| { transpose_phase_history[9 * e + j] = transpose_phase_results[j]; }
    for (@range(u16, 6)) |j| { time_history_words[6 * e + j] = time_words[j]; }
    for (@range(u16, 3)) |j| {
        transpose_init_history[3 * e + j] = transpose_init_result[j];
        ready_history[3 * e + j] = ready_result[j];
        done_history[3 * e + j] = done_result[j];
    }
    bridge_status[17] += 1;
}
fn bridge_end_session() void {
    bridge_stamp(9);
    bridge_status[1] = 1; bridge_status[3] = IDLE;
    bridge_status[4] = last_completed_epoch; bridge_status[5] = total_completions;
    bridge_status[15] = epoch_config[0]; bridge_status[16] = epoch_config[1];
    bridge_lifecycle[1] = total_completions;
    bridge_lifecycle[2] = last_completed_epoch;
    wrapper_phase = IDLE; active = false;
    sys_mod.unblock_cmd_stream();
}
'''

LOCAL_ERRORS = r'''fn local_wrapper_errors() u32 {
    var bad: u32 = 0;
    if (epoch_config[0] == 0 or epoch_config[0] > 2 or
        epoch_config[0] != last_completed_epoch + 1 or epoch_config[1] != 0) { bad += 1; }
    for (@range(u16, 3)) |j| {
        if (!bridge_regular(row_input_bits[j])) { bad += 1; }
    }
    return bad;
}'''

NATIVE_COMPLETE = r'''fn native_complete() void {
    if (!active or wrapper_phase != BODY or body_status[1] != 1 or body_status[2] != 0) {
        record_wrapper_error(); return;
    }
    body_status[2] += 1; bridge_status[9] += 1;
    const e: u16 = @as(u16, epoch_config[0] - 1);
    bridge_stamp(5 + 3 * e);
    if (native_status[18] != 1 or native_status[19] != 0 or native_status[22] != 8 or
        transpose_armed or epoch_config[1] != 0) { record_wrapper_error(); }
    for (@range(u16, 3)) |j| {
        if (!bridge_regular(output_bits[j]) or output_bits[j] != @bitcast(u32, y_local_buf[j]) or
            output_history_bits[3 * e + j] != BRIDGE_POISON) { record_wrapper_error(); }
        output_history_bits[3 * e + j] = output_bits[j];
        x_history_bits[3 * e + j] = @bitcast(u32, x_tx_buf[j]);
        bridge_status[10] += 1;
        if (q_ready_result[j] != 0.0 or q_ready_time_words[j] != 0) { record_wrapper_error(); }
    }
    if (q_ready_clock_status[0] != 0) { record_wrapper_error(); }
    for (@range(u16, 75)) |j| {
        if (q_column_bits[j] != BRIDGE_POISON) { record_wrapper_error(); }
    }
    // Copy both epochs' outputs before their DONE reduction/root end marker.
    finish_body();
}'''

NATIVE_Q_READY = r'''fn native_q_ready() void {
    // The retained native module has a Kahan callback; this bridge never requests it.
    bridge_status[19] += 1; record_wrapper_error();
    if (active and wrapper_phase == BODY) { finish_body(); }
}'''

ROOT_HOOK = r'''fn before_root_broadcast() void {
    if (!IS_ROOT or !active) { record_wrapper_error(); return; }
    if (wrapper_phase == BRIDGE_BOOT) {
        if (bridge_status[12] != 0) { record_wrapper_error(); }
        bridge_status[12] += 1;
        timestamp.get_timestamp(&bridge_clock);
        for (@range(u16, 3)) |j| { root_time[j] = bridge_clock[j]; }
        return;
    }
    if (wrapper_phase == BRIDGE_SETUP or wrapper_phase == TRANSPOSE_INIT or
        wrapper_phase == TRANSPOSE_BARRIER) { return; }
    if (wrapper_phase == READY) {
        if (wrapper_status[4] != 0) { record_wrapper_error(); }
        wrapper_status[4] += 1; timestamp.get_timestamp(&t0);
    } else if (wrapper_phase == DONE) {
        if (wrapper_status[4] != 1 or wrapper_status[5] != 0) { record_wrapper_error(); }
        wrapper_status[5] += 1; timestamp.get_timestamp(&t1);
        if (epoch_config[0] == 2) {
            if (bridge_status[13] != 0) { record_wrapper_error(); }
            bridge_status[13] += 1;
            // Same physical stamp as the final DONE root hook, before its broadcast.
            for (@range(u16, 3)) |j| { root_time[3 + j] = t1[j]; }
        }
    } else { record_wrapper_error(); }
}'''

BOOT_BRANCH = r'''    if (wrapper_phase == BRIDGE_BOOT) {
        if (!bridge_census_ok()) { record_wrapper_error(); }
        bridge_stamp(0); bridge_validate_static(); bridge_stamp(1);
        wrapper_phase = BRIDGE_SETUP; wrapper_status[2] = wrapper_phase;
        bridge_agreement(); return;
    }
    if (wrapper_phase == BRIDGE_SETUP) {
        for (@range(u16, 3)) |j| { precheck_result[j] = collective[j]; }
        const failed: bool = !bridge_census_ok();
        if (failed) { record_wrapper_error(); }
        bridge_status[6] += 1; bridge_stamp(2);
        if (failed) { bridge_end_session(); return; }
        bridge_begin_epoch(); return;
    }
'''

DONE_BRANCH = r'''    if (wrapper_phase == DONE) {
        wrapper_status[7] += 1; bridge_status[11] += 1;
        const global_failed: bool = !bridge_census_ok();
        if (global_failed) { record_wrapper_error(); }
        for (@range(u16, 3)) |j| { done_result[j] = collective[j]; }
        if (wrapper_status[7] != 1 or wrapper_status[8] != 1 or
            body_status[0] != 1 or body_status[1] != 1 or body_status[2] != 1 or
            body_status[3] != 0 or transpose_armed) { record_wrapper_error(); }
        if (IS_ROOT) {
            if (wrapper_status[4] != 1 or wrapper_status[5] != 1 or q_ready_clock_status[0] != 0) {
                record_wrapper_error();
            }
            for (@range(u16, 3)) |j| {
                time_words[j] = @as(u32, t0[j]); time_words[j + 3] = @as(u32, t1[j]);
            }
        } else {
            if (wrapper_status[4] != 0 or wrapper_status[5] != 0 or q_ready_clock_status[0] != 0) {
                record_wrapper_error();
            }
        }
        last_completed_epoch = epoch_config[0]; total_completions += 1;
        wrapper_status[10] = last_completed_epoch; wrapper_status[11] = total_completions;
        wrapper_phase = IDLE; wrapper_status[2] = wrapper_phase; wrapper_status[0] = 1;
        bridge_capture_epoch();
        // Transition on the common receipt, not a PE-local late check. Any late
        // error propagates through the next READY agreement before native work.
        if (epoch_config[0] == 1 and !global_failed) {
            epoch_config[0] = 2; bridge_begin_epoch(); return;
        }
        bridge_end_session(); return;
    }
'''

START = r'''fn start() void {
    if (active or bridge_lifecycle[0] != 0) {
        record_wrapper_error(); sys_mod.unblock_cmd_stream(); return;
    }
    bridge_lifecycle[0] = 1; bridge_status[0] = 1;
    bridge_status[14] = 27; bridge_status[23] = 1;
    active = true; epoch_config[0] = 1; epoch_config[1] = 0;
    if (run_config[0] != 1 or run_config[1] != 0) { record_wrapper_error(); }
    for (@range(u16, 6)) |j| { output_history_bits[j] = BRIDGE_POISON; }
    timestamp.enable_tsc();
    wrapper_phase = BRIDGE_BOOT; wrapper_status[2] = wrapper_phase;
    bridge_agreement();
}'''


def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def function_span(text, name):
    found = re.search(r"\bfn " + re.escape(name) + r"\(", text)
    need(found is not None, "Function missing: " + name)
    start = found.start()
    at = text.index("{", found.end())
    depth = 1
    end = at + 1
    while depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    return start, end


def transform(kernel, layout):
    patches = []
    def change(text, old, new, label, count=1):
        need(text.count(old) == count, "Exact patch cardinality: " + label)
        patches.append({"label": label, "old": old, "new": new, "count": count})
        return text.replace(old, new)
    def fn(text, name, new):
        start, end = function_span(text, name)
        return change(text, text[start:end], new, "kernel:function:" + name)
    kernel = change(kernel, "run_config", "epoch_config", "kernel:internal-config-rename", kernel.count("run_config"))
    kernel = change(kernel, "// ORDERED-HQ: fresh fixed6-call Hq gate in the fixed 40x25 mapping.", "// SDK bridge: two ordinary H calls in one continuous 40x25 session.", "kernel:scope-comment")
    kernel = change(kernel, "// epoch1..4, fixed modes 0,1,1,0", "// internal epoch1..2, ordinary mode0 only", "kernel:epoch-comment")
    kernel = change(kernel, "// Transpose and vertical transport are preserved; new Hq is canonical-row Kahan.", "// Retained transpose/native transport. New cold two-H root_time is separate.", "kernel:arithmetic-comment")
    declarations = "\n// SDK-BRIDGE-V1: immutable inputs, two ordinary epochs, explicit history.\n"
    declarations += "\n".join(f"var {name} = @zeros([{extent}]{kind});" for name, (kind, extent) in EXTRA.items()) + "\n"
    kernel = change(kernel, "fn record_wrapper_error() void {", declarations + HELPERS + "\nfn record_wrapper_error() void {", "kernel:new-state-and-helpers")
    kernel = change(kernel, "    if (cumulative_errors[0] < 65535) { cumulative_errors[0] += 1; }", "    if (cumulative_errors[0] < 65535) { cumulative_errors[0] += 1; }\n    bridge_status[2] = cumulative_errors[0]; bridge_lifecycle[3] = cumulative_errors[0];", "kernel:error-mirror")
    kernel = fn(kernel, "local_wrapper_errors", LOCAL_ERRORS)
    kernel = fn(kernel, "native_complete", NATIVE_COMPLETE)
    kernel = fn(kernel, "native_q_ready", NATIVE_Q_READY)
    kernel = fn(kernel, "before_root_broadcast", ROOT_HOOK)
    # Preserve native preparation and all actual transpose functions.
    kernel = change(kernel, "    mp.init();", "    mp.init(); bridge_status[22] += 1;", "kernel:mp-init-counter")
    start, end = function_span(kernel, "barrier_done")
    barrier = kernel[start:end]
    a = barrier.index("    if (wrapper_phase == PRECHECK) {")
    b = barrier.index("    if (wrapper_phase == READY) {", a)
    updated = barrier[:a] + BOOT_BRANCH + barrier[b:]
    a = updated.index("    if (wrapper_phase == DONE) {")
    b = updated.index("    record_wrapper_error();\n}", a)
    updated = updated[:a] + DONE_BRANCH + updated[b:]
    updated = updated.replace("wrapper_status[6] += 1;", "wrapper_status[6] += 1; bridge_status[7] += 1;")
    old = "        spmv_mod.start_h(&x_tx_buf, &y_local_buf, epoch_config[0], epoch_config[1]);"
    need(updated.count(old) == 1, "Single native entry")
    updated = updated.replace(old, "        bridge_status[8] += 1; bridge_stamp(4 + 3 * @as(u16, epoch_config[0] - 1));\n        spmv_mod.start_h(&x_tx_buf, &y_local_buf, epoch_config[0], 0);")
    kernel = change(kernel, barrier, updated, "kernel:two-epoch-barriers")
    kernel = fn(kernel, "start", START)
    # Count every executed collective, including unchanged transpose barriers.
    call = "reduce_mod.allreduce(3, &collective, reduce_mod.TYPE_BINARY_OP.ADD);"
    kernel = change(kernel, call, "bridge_status[18] += 1; " + call, "kernel:collective-counter", kernel.count(call))
    exports = "\n// SDK-BRIDGE-EXPORTS-BEGIN\n"
    exports += "\n".join(f"var bridge_ptr_{name}: [*]{kind} = &{name};" for name, (kind, _) in EXTRA.items())
    exports += "\ncomptime {\n" + "\n".join(f'    @export_symbol(bridge_ptr_{name}, "{name}");' for name in EXTRA) + "\n}\n// SDK-BRIDGE-EXPORTS-END\n"
    kernel = change(kernel, "// TIMING-WRAPPER-END", "// TIMING-WRAPPER-END" + exports, "kernel:new-exports")
    layout = change(layout, '@export_name("run_config", [*]u32, true);', '@export_name("epoch_config", [*]u32, true);', "layout:working-config-export")
    marker = "    // ROW-TRANSPOSE-EXPORTS-END"
    export_lines = "\n" + "\n".join(f'    @export_name("{name}", [*]{kind}, true);' for name, (kind, _) in EXTRA.items())
    layout = change(layout, marker, marker + export_lines, "layout:new-readback-exports")
    return kernel, layout, patches


def load_parent():
    raw = (PARENT / "initializer-manifest.json").read_bytes()
    need(identity(raw)["sha256"] == PARENT_SHA, "Pinned parent initializer manifest")
    manifest = json.loads(raw)
    files = {}
    for name, pin in manifest["sources"].items():
        value = (PARENT / "source" / name).read_bytes()
        need(identity(value) == pin, "Pinned parent source " + name)
        files[name] = value
    actual = {p.relative_to(PARENT / "source").as_posix() for p in (PARENT / "source").rglob("*") if p.is_file()}
    need(actual == set(files), "Closed parent source inventory")
    need(identity(files["hypersparse_spmv/pe.csl"])["sha256"] == NATIVE_SHA, "Exact retained native module")
    return manifest, files


def main():
    parent, files = load_parent()
    fixture_manifest = (FIXTURE / "manifest.json").read_bytes()
    need(identity(fixture_manifest)["sha256"] == FIXTURE_MANIFEST_SHA, "Pinned fresh fixture manifest")
    fixture = json.loads(fixture_manifest)
    input_identity = identity((FIXTURE / "inputs.npz").read_bytes())
    need(fixture["status"] == "PASS_LOCAL_SDK_BRIDGE_FIXTURE_ONLY" and
         input_identity == fixture["input_archive"] and input_identity == {"bytes": 15917, "sha256": INPUT_SHA}, "Exact fresh input fixture")
    # Keep original byte streams for every unchanged source.
    kernel, layout, patches = transform(files["kernel.csl"].decode(), files["layout.csl"].decode())
    derived = dict(files)
    derived["kernel.csl"] = kernel.encode()
    derived["layout.csl"] = layout.encode()
    out = HERE / "candidate-v2"
    out.mkdir(exist_ok=False)
    for name, raw in derived.items():
        path = out / "source" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
    manifest = {
        "schema": "sdk-ordinary-continuous-two-h-source-v1",
        "status": "LOCAL_SOURCE_ONLY_UNCOMPILED",
        "arm": "sdk", "params": {"pcols": 40, "prows": 25}, "compiler_params": PARAMS,
        "execution_policy": POLICY, "fault_model": FAULT,
        "geometry": [40, 25], "rows": 3000, "nnz": 1259670,
        "sequence": [{"epoch": 1, "mode": 0, "input": "q55"}, {"epoch": 2, "mode": 0, "input": "q48"}],
        "runtime_launches": 1, "native_h_calls": 2,
        "fixture": input_identity, "fixture_manifest": identity(fixture_manifest),
        "input_fixture_binding": "sdk_bridge_fixture_v1/fixture-v1/inputs.npz; oracle remains LOCAL-ONLY",
        "parent_initializer_manifest": identity((PARENT / "initializer-manifest.json").read_bytes()),
        "native_module": identity(derived["hypersparse_spmv/pe.csl"]),
        "source_changes": ["kernel.csl", "layout.csl"],
        "sources": {name: identity(raw) for name, raw in derived.items()},
        "initializers": parent["tiles"],
        "extra_exports": {name: {"dtype": kind, "extent": extent} for name, (kind, extent) in EXTRA.items()},
        "generator": identity(Path(__file__).read_bytes()),
        "compiled_fit": False, "native_qualified": False, "full_solver": False,
        "publication_claim": False,
    }
    with (out / "manifest.json").open("x", encoding="utf8") as stream:
        json.dump(manifest, stream, indent=2, sort_keys=True)
    with (out / "patch-log.json").open("x", encoding="utf8") as stream:
        json.dump(patches, stream, indent=2)
    for name in ("kernel.csl", "layout.csl"):
        diff = "".join(difflib.unified_diff(files[name].decode().splitlines(True), derived[name].decode().splitlines(True), fromfile="retained/" + name, tofile="bridge/" + name))
        with (out / (name + ".diff")).open("x", encoding="utf8", newline="") as stream:
            stream.write(diff)
    # Re-read parent after generation; preserve a partial candidate on any failure.
    final_parent, final_files = load_parent()
    need(final_parent == parent and final_files == files, "Parent changed during derivation")
    print(json.dumps({"status": "LOCAL_SOURCE_ONLY_UNCOMPILED", "manifest": identity((out / "manifest.json").read_bytes()), "kernel": identity(derived["kernel.csl"]), "source_files": len(derived)}, indent=2))


if __name__ == "__main__":
    main()
