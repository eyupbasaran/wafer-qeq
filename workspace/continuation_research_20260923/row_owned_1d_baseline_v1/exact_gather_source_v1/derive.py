"""Additive exact-copy source preview only; no candidate, compiler or runtime."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PARENT=HERE.parent/'full_source_v1/candidate-v1'
PARENT_SHA='e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca'
ANCESTOR=ROOT/'wafer-qeq/experiments/006_cho105_sparse_wse'
PINS={'pe_m3_dual_rhs_batching.csl':'9b4340bcfec1b0a8721bdc814ca5153dc9528533d914c2e54e4579eef205a8d8',
      'layout_m3_geometry_batching.csl':'fe80227221b48834de01b39826a441c0ed5c00ae506f5d03f070d006e0a8af8c'}


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<8*1024**2,'Regular bounded source')
    return path.read_bytes()


def replace(text,old,new):
    need(text.count(old)==1,'Unique source anchor '+old[:80]);return text.replace(old,new,1)


def source():
    raw=read(PARENT/'manifest.json');need(ident(raw)['sha256']==PARENT_SHA,'Exact frozen ABI5 parent')
    manifest=json.loads(raw);sources={}
    for name in ('kernel.csl','layout.csl'):
        sources[name]=read(PARENT/'source'/name)
        need(ident(sources[name])==manifest['sources'][name],'Frozen source '+name)
    ancestors={}
    for name,pin in PINS.items():
        ancestors[name]=read(ANCESTOR/name);need(ident(ancestors[name])['sha256']==pin,'Exact CHO ancestor '+name)
    return manifest,sources,ancestors


HEADER='''// EXACT-COPY-GATHER-PROTOTYPE-BEGIN
// Source-review allocation only. Current SDK reserved resources remain unqualified.
// Static parity routes preserve the CHO schedule, remapping old C7 to color8.
const c_recv_west = if (px % 2 == 0) @get_color(1) else @get_color(0);
const c_send_east = if (px % 2 == 0) @get_color(0) else @get_color(1);
const c_recv_east = if (px % 2 == 0) @get_color(2) else @get_color(3);
const c_send_west = if (px % 2 == 0) @get_color(3) else @get_color(2);
const c_recv_south = if (py % 2 == 0) @get_color(4) else @get_color(5);
const c_send_north = if (py % 2 == 0) @get_color(5) else @get_color(4);
const c_recv_north = if (py % 2 == 0) @get_color(8) else @get_color(6);
const c_send_south = if (py % 2 == 0) @get_color(6) else @get_color(8);
const SEND_TASK = @get_local_task_id(14);
const RECV_TASK = @get_local_task_id(15);
const STAGE_TASK = @get_local_task_id(16);
const iq_recv_west = @get_input_queue(2);
const iq_recv_east = @get_input_queue(4);
const iq_recv_south = @get_input_queue(5);
const iq_recv_north = @get_input_queue(6);
const oq_send_east = @get_output_queue(2);
const oq_send_west = @get_output_queue(3);
const oq_send_north = @get_output_queue(4);
const oq_send_south = @get_output_queue(5);
const exchange_out_ut = @get_ut_id(2);
const exchange_dest_dsr_send = @get_dsr(dsr_dest, 2);
const exchange_src1_dsr_send = @get_dsr(dsr_src1, 2);
const exchange_dest_dsr_recv = @get_dsr(dsr_dest, 3);
const exchange_src1_dsr_recv = @get_dsr(dsr_src1, 3);
var exchange_mem_send_owner = @get_dsd(mem1d_dsd, .{ .tensor_access = |i|{3} -> global_q[i] });
var exchange_mem_recv_owner = @get_dsd(mem1d_dsd, .{ .tensor_access = |i|{3} -> global_q[i] });
var exchange_mem_send_row = @get_dsd(mem1d_dsd, .{ .tensor_access = |i|{120} -> global_q[i] });
var exchange_mem_recv_row = @get_dsd(mem1d_dsd, .{ .tensor_access = |i|{120} -> global_q[i] });
const EXCHANGE_IDLE: u16 = 0;
const EXCHANGE_ROW: u16 = 1;
const EXCHANGE_COLUMN: u16 = 2;
var exchange_axis: u16 = EXCHANGE_IDLE;
var exchange_stage_index: u16 = 0;
var exchange_send_state: u16 = 0;
var exchange_recv_state: u16 = 0;
var exchange_send_retired: bool = false;
var exchange_recv_retired: bool = false;
var exchange_stage_pending: bool = false;
var exchange_busy: bool = false;
var exchange_row_stages: u16 = 0;
var exchange_column_stages: u16 = 0;
var exchange_completed_epochs: u32 = 0;
'''

STATE='''
fn exchange_retire(send: bool) void {
    if (!exchange_busy or exchange_stage_pending) { error(); return; }
    if (send) {
        if (exchange_send_retired or exchange_send_state != 2) { error(); return; }
        exchange_send_retired = true;
    } else {
        if (exchange_recv_retired or exchange_recv_state != 2) { error(); return; }
        exchange_recv_retired = true;
    }
    if (exchange_send_retired and exchange_recv_retired) {
        exchange_stage_pending = true;
        @activate(STAGE_TASK);
    }
}
fn start_exchange_stage() void {
    exchange_send_state = 0; exchange_recv_state = 0;
    exchange_send_retired = false; exchange_recv_retired = false;
    exchange_stage_pending = false;
    @activate(SEND_TASK); @activate(RECV_TASK);
}
task exchange_send_task() void {
    if (!exchange_busy or exchange_send_retired or exchange_stage_pending) { error(); return; }
    const k: u16 = exchange_stage_index;
    if (exchange_axis == EXCHANGE_ROW) {
        if (exchange_send_state == 0) {
            exchange_send_state = 1;
            if (px < 39 and k <= px) { exchange_send_east(3 * (40 * py + px - k)); }
            else { @activate(SEND_TASK); }
        } else if (exchange_send_state == 1) {
            exchange_send_state = 2;
            if (px > 0 and px + k < 40) { exchange_send_west(3 * (40 * py + px + k)); }
            else { @activate(SEND_TASK); }
        } else if (exchange_send_state == 2) { exchange_retire(true); }
        else { error(); }
    } else if (exchange_axis == EXCHANGE_COLUMN) {
        if (exchange_send_state == 0) {
            exchange_send_state = 1;
            if (py < 24 and k <= py) { exchange_send_south(120 * (py - k)); }
            else { @activate(SEND_TASK); }
        } else if (exchange_send_state == 1) {
            exchange_send_state = 2;
            if (py > 0 and py + k < 25) { exchange_send_north(120 * (py + k)); }
            else { @activate(SEND_TASK); }
        } else if (exchange_send_state == 2) { exchange_retire(true); }
        else { error(); }
    } else { error(); }
}
task exchange_recv_task() void {
    if (!exchange_busy or exchange_recv_retired or exchange_stage_pending) { error(); return; }
    const k: u16 = exchange_stage_index;
    if (exchange_axis == EXCHANGE_ROW) {
        if (exchange_recv_state == 0) {
            exchange_recv_state = 1;
            if (px > k) { exchange_recv_west(3 * (40 * py + px - k - 1)); }
            else { @activate(RECV_TASK); }
        } else if (exchange_recv_state == 1) {
            exchange_recv_state = 2;
            if (px + k + 1 < 40) { exchange_recv_east(3 * (40 * py + px + k + 1)); }
            else { @activate(RECV_TASK); }
        } else if (exchange_recv_state == 2) { exchange_retire(false); }
        else { error(); }
    } else if (exchange_axis == EXCHANGE_COLUMN) {
        if (exchange_recv_state == 0) {
            exchange_recv_state = 1;
            if (py > k) { exchange_recv_north(120 * (py - k - 1)); }
            else { @activate(RECV_TASK); }
        } else if (exchange_recv_state == 1) {
            exchange_recv_state = 2;
            if (py + k + 1 < 25) { exchange_recv_south(120 * (py + k + 1)); }
            else { @activate(RECV_TASK); }
        } else if (exchange_recv_state == 2) { exchange_retire(false); }
        else { error(); }
    } else { error(); }
}
task exchange_stage_task() void {
    if (!exchange_busy or !exchange_stage_pending or !exchange_send_retired or !exchange_recv_retired) { error(); return; }
    exchange_stage_index += 1;
    if (exchange_axis == EXCHANGE_ROW) {
        exchange_row_stages += 1;
        if (exchange_stage_index < 39) { start_exchange_stage(); }
        else if (exchange_stage_index == 39) {
            exchange_axis = EXCHANGE_COLUMN; exchange_stage_index = 0;
            start_exchange_stage();
        } else { error(); }
    } else if (exchange_axis == EXCHANGE_COLUMN) {
        exchange_column_stages += 1;
        if (exchange_stage_index < 24) { start_exchange_stage(); }
        else if (exchange_stage_index == 24) {
            if (!active or pilot_armed or phase != GATHER or exchange_row_stages != 39 or
                exchange_column_stages != 24 or exchange_completed_epochs + 1 != run_config[0]) { error(); return; }
            exchange_completed_epochs += 1;
            exchange_busy = false; exchange_axis = EXCHANGE_IDLE;
            // Both asynchronous streams have retired before any row/pilot DSR use.
            finish_gather();
        } else { error(); }
    } else { error(); }
}
fn begin_exact_gather() void {
    if (!active or pilot_armed or phase != GATHER or exchange_busy or exchange_axis != EXCHANGE_IDLE or
        exchange_completed_epochs != operator_lifecycle[1] or exchange_completed_epochs + 1 != run_config[0]) { error(); return; }
    exchange_busy = true; exchange_axis = EXCHANGE_ROW; exchange_stage_index = 0;
    exchange_row_stages = 0; exchange_column_stages = 0;
    start_exchange_stage();
}
comptime {
    @bind_local_task(exchange_send_task, SEND_TASK);
    @bind_local_task(exchange_recv_task, RECV_TASK);
    @bind_local_task(exchange_stage_task, STAGE_TASK);
}
'''


def exchange(ancestor):
    result=HEADER
    for direction,send,horizontal in (('east',True,True),('west',True,True),('west',False,True),('east',False,True),
                                      ('south',True,False),('north',True,False),('north',False,False),('south',False,False)):
        verb='send' if send else 'recv';length=3 if horizontal else 120;segment='owner' if horizontal else 'row'
        fab=f'exchange_fab_{verb}_{direction}';mem=f'exchange_mem_{verb}_{segment}'
        queue=('oq_send_' if send else 'iq_recv_')+direction
        result+=f'const {fab} = @get_dsd({"fabout" if send else "fabin"}_dsd, .{{ .extent = {length}, .{"output" if send else "input"}_queue = {queue} }});\n'
        result+=f'fn exchange_{verb}_{direction}(base: u16) void {{\n'
        result+=f'    {mem} = @set_dsd_base_addr({mem}, @ptrcast([*]f32, &global_q[base]));\n'
        if send:
            result+=f'    @load_to_dsr(exchange_dest_dsr_send, {fab}, .{{ .async = true, .activate = SEND_TASK, .ut_id = exchange_out_ut }});\n'
            result+=f'    @load_to_dsr(exchange_src1_dsr_send, {mem});\n'
            result+='    @mov32(exchange_dest_dsr_send, exchange_src1_dsr_send, .{ .async = true, .ut_id = exchange_out_ut });\n'
        else:
            result+=f'    @load_to_dsr(exchange_dest_dsr_recv, {mem});\n'
            result+=f'    @load_to_dsr(exchange_src1_dsr_recv, {fab}, .{{ .async = true, .activate = RECV_TASK }});\n'
            result+='    @mov32(exchange_dest_dsr_recv, exchange_src1_dsr_recv, .{ .async = true });\n'
        result+='}\n'
    text=ancestor.decode().replace('\r\n','\n')
    start=text.index('// Static alternating routes are byte-for-byte equivalent in topology')
    routes=text[start:]
    need(routes.endswith('}\n') and routes.count('@initialize_queue(')==8,'Closed ancestor static routes')
    routes=routes.replace('width - 1','39').replace('height - 1','24')
    need('width' not in routes and 'height' not in routes,'Only fixed geometry boundary substitution')
    return result+STATE+routes+'// EXACT-COPY-GATHER-PROTOTYPE-END\n'


def derive():
    manifest,sources,ancestors=source();old=sources['kernel.csl'].decode().replace('\r\n','\n')
    begin=old.index('    if (phase == GATHER) {\n',old.index('fn barrier_done()'))
    end=old.index('    if (phase == DONE) {\n',begin)
    branch=old[begin:end]
    need(branch.endswith('        return;\n    }\n'),'Original gather completion exact boundary')
    body=branch[len('    if (phase == GATHER) {\n'):-len('        return;\n    }\n')]
    completion='fn finish_gather() void {\n'+''.join(line[4:] if line.startswith('    ') else line for line in body.splitlines(True))+'}\n'
    new=replace(old,branch,'    if (phase == GATHER) { error(); return; } // No scalar callback is legal during the exact exchange.\n')
    new=replace(new,'        reduce_mod.allreduce(3000, &global_q, reduce_mod.TYPE_BINARY_OP.ADD);','        begin_exact_gather();')
    new=replace(new,'fn begin_done() void {',completion+'\n'+exchange(ancestors['pe_m3_dual_rhs_batching.csl'])+'\nfn begin_done() void {')
    new=replace(new,'// The measured READY-to-DONE interval includes zero fill, SUM gather, row dots',
        '// The measured READY-to-DONE interval includes zero fill, exact-copy gather, row dots')
    need(old.split('// RESIDENT-PCG-MATH-FRAGMENT-BEGIN',1)[1]==new.split('// RESIDENT-PCG-MATH-FRAGMENT-BEGIN',1)[1],'Full ABI5 solver math and exports byte-identical')
    need('allreduce(3000' not in new and new.count('sys_mod.unblock_cmd_stream();')==1,'Only gather transport replaced, one terminal unblock')
    output=dict(sources);output['kernel.csl']=new.encode()
    diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='frozen-ABI5/kernel.csl',tofile='exact-copy-review/kernel.csl')).encode()
    return manifest,sources,output,diff,completion


def preview(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Fresh local review preview only')
    parent,old,new,diff,completion=derive()
    tests=json.loads(read(HERE/'tests-v1/result.json'));need(tests['passed'] is True and tests['known_terminated'] is True and tests['failure'] is None,'Offline source/model tests passed')
    model=json.loads(read(HERE/'model-v1/result.json'));need(model['status']=='PASS_OFFLINE_EXCHANGE_ORDER_MODEL_ONLY','Offline all-owner model complete')
    output.mkdir()
    files={'kernel.csl':new['kernel.csl'],'layout.csl':new['layout.csl'],'changes.diff':diff}
    for name,raw in files.items():
        with (output/name).open('xb') as f:f.write(raw)
    record=dict(status='PASS_LOCAL_EXACT_GATHER_SOURCE_REVIEW_ONLY',parent_manifest_sha256=PARENT_SHA,
        files={n:ident(r) for n,r in files.items()},changed_source_files=['kernel.csl'],layout_byte_identical=True,
        unchanged_source_inventory={n:v for n,v in parent['sources'].items() if n!='kernel.csl'},ancestor_sha256=PINS,
        source_protocol='40x25;3 owner words;39 horizontal and24 vertical stages;120-word row messages',
        sdk_resource_reservations_qualified=False,complete_candidate_frozen=False,compiled_fit_proven=False,
        native_execution=False,native_accuracy_qualified=False,performance_claimed=False,
        source_tests=ident(read(HERE/'tests-v1/result.json')),offline_model=ident(read(HERE/'model-v1/result.json')))
    with (output/'manifest.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);preview(p.parse_args().output)
