"""Source-only one-PE row probe. No compiler, simulator, or scientific operator."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'cho105_full_v1/abi6_rx_ut4_source_v1/candidate-v1/source/kernel.csl'
PARENT_SHA='f763744c51c773081c3e7a76bb50762a2ae332f944a56065c4c5a3d1281bddde'
def need(v,s):
 if not bool(v):raise ValueError(s)
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def sources():
 raw=PARENT.read_bytes();need(ident(raw)['sha256']==PARENT_SHA,'Exact corrected CHO parent');text=raw.decode()
 state=text[text.index('var aa ='):text.index('fn error()')]
 helpers=text[text.index('fn error()'):text.index('fn validate_input_matrix()')]
 prefix='''// ABI1 paired row-product materialization probe; no NoC/matrix solver.
param memcpyParams;
param max_terms: u16;
param qsize: u16;
const sys_mod = @import_module("<memcpy/memcpy>", memcpyParams);
const timestamp = @import_module("<time>");
const POISON: u32 = 0xdeadbeef;
var run_config = @zeros([4]u32); // epoch,n,mode(0 naive/1 Neumaier),reserved0
var csr_values = @zeros([max_terms]f32);
var csr_columns = @zeros([max_terms]u16);
var global_q = @zeros([qsize]f32);
var scalar_products = @zeros([max_terms]u32);
var vector_products = @zeros([max_terms]u32);
var output_bits = @zeros([2]u32);
// epoch,n,total_errors,mode,call_count,scalar_terms,vector_terms,scalar_errors,vector_errors,done,ABI,reserved
var status = @zeros([12]u32);
var operator_lifecycle = @zeros([4]u32);
var time_words = @zeros([12]u16);
var time_tmp = @zeros([3]u16);
var calls: u32 = 0;
const PRODUCT_CHUNK: u16 = 64;
var chunk_products = @zeros([PRODUCT_CHUNK]f32);
var chunk_products_dsd = @get_dsd(mem1d_dsd, .{ .tensor_access = |i|{PRODUCT_CHUNK} -> chunk_products[i] });
var chunk_values_dsd = @get_dsd(mem1d_dsd, .{ .tensor_access = |i|{PRODUCT_CHUNK} -> csr_values[i] });
'''
 body='''
fn stamp(at: u16) void {
    timestamp.get_timestamp(&time_tmp);
    for (@range(u16, 3)) |j| { time_words[3 * at + j] = time_tmp[j]; }
}
fn fill_chunk(begin: u16, count: u16) void {
    var j: u16 = 0;
    while (j < count) : (j += 1) { chunk_products[j] = global_q[csr_columns[begin + j]]; }
    chunk_products_dsd = @set_dsd_length(chunk_products_dsd, count);
    chunk_values_dsd = @set_dsd_base_addr(chunk_values_dsd, @ptrcast([*]f32, &csr_values[begin]));
    chunk_values_dsd = @set_dsd_length(chunk_values_dsd, count);
    @load_to_dsr(dst, chunk_products_dsd);
    @load_to_dsr(src0, chunk_products_dsd);
    @load_to_dsr(src1, chunk_values_dsd);
    @fmuls(dst, src0, src1);
}
fn run_scalar(n: u16, mode: u32) void {
    var sum: f32 = 0.0; var correction: f32 = 0.0; var k: u16 = 0;
    while (k < n) : (k += 1) {
        const product: f32 = fp_mul(csr_values[k], global_q[csr_columns[k]]);
        scalar_products[k] = @bitcast(u32, product);
        if (mode == 0) { sum = fp_add(sum, product); }
        else {
            const updated: f32 = fp_add(sum, product);
            var delta: f32 = 0.0;
            if (abs(sum) >= abs(product)) { delta = fp_add(fp_sub(sum, updated), product); }
            else { delta = fp_add(fp_sub(product, updated), sum); }
            correction = fp_add(correction, delta); sum = updated;
        }
        status[5] += 1;
    }
    output_bits[0] = @bitcast(u32, if (mode == 0) sum else fp_add(sum, correction));
}
fn run_vector(n: u16, mode: u32) void {
    var sum: f32 = 0.0; var correction: f32 = 0.0; var k: u16 = 0;
    while (k < n) {
        var count: u16 = n - k;
        if (count > PRODUCT_CHUNK) { count = PRODUCT_CHUNK; }
        fill_chunk(k, count);
        var j: u16 = 0;
        while (j < count) : (j += 1) {
            const product: f32 = checked(chunk_products[j]);
            vector_products[k + j] = @bitcast(u32, product);
            if (mode == 0) { sum = fp_add(sum, product); }
            else {
                const updated: f32 = fp_add(sum, product);
                var delta: f32 = 0.0;
                if (abs(sum) >= abs(product)) { delta = fp_add(fp_sub(sum, updated), product); }
                else { delta = fp_add(fp_sub(product, updated), sum); }
                correction = fp_add(correction, delta); sum = updated;
            }
            status[6] += 1;
        }
        k += count;
    }
    output_bits[1] = @bitcast(u32, if (mode == 0) sum else fp_add(sum, correction));
}
fn start() void {
    timestamp.enable_tsc();
    for (@range(u16, 12)) |j| { status[j] = 0; time_words[j] = 0; }
    for (@range(u16, 4)) |j| { operator_lifecycle[j] = 0; }
    for (@range(u16, max_terms)) |j| { scalar_products[j] = POISON; vector_products[j] = POISON; }
    for (@range(u16, PRODUCT_CHUNK)) |j| { chunk_products[j] = @bitcast(f32, POISON); }
    output_bits[0] = POISON; output_bits[1] = POISON;
    status[0] = run_config[0]; status[1] = run_config[1]; status[3] = run_config[2]; status[10] = 1;
    if (run_config[0] != calls + 1 or run_config[1] == 0 or run_config[1] > @as(u32, max_terms) or run_config[2] > 1 or run_config[3] != 0) {
        error(); sys_mod.unblock_cmd_stream(); return;
    }
    calls += 1; status[4] = calls;
    const n: u16 = @as(u16, run_config[1]);
    for (@range(u16, qsize)) |j| { if (!regular(global_q[j])) { error(); } }
    for (@range(u16, max_terms)) |j| {
        if (j < n) { if (csr_columns[j] >= qsize or !regular(csr_values[j])) { error(); } }
        else { if (@bitcast(u32, csr_values[j]) != POISON or csr_columns[j] != 65535) { error(); } }
    }
    if (status[2] != 0) { sys_mod.unblock_cmd_stream(); return; }
    stamp(0); run_scalar(n, run_config[2]); stamp(1);
    status[7] = status[2];
    stamp(2); run_vector(n, run_config[2]); stamp(3);
    status[8] = status[2] - status[7]; status[9] = 1;
    sys_mod.unblock_cmd_stream();
}
'''
 exports={'run_config':('u32',4),'csr_values':('f32',448),'csr_columns':('u16',448),'global_q':('f32',257),'scalar_products':('u32',448),'vector_products':('u32',448),'output_bits':('u32',2),'status':('u32',12),'time_words':('u16',12)}
 tail=''
 for name,(typ,_) in exports.items():tail+=f'var {name}_ptr: [*]{typ} = &{name};\n'
 tail+='comptime {\n    @comptime_assert(@is_arch("wse3"));\n    @comptime_assert(max_terms == 448 and qsize == 257);\n'
 for name in exports:tail+=f'    @export_symbol({name}_ptr, "{name}");\n'
 tail+='    @export_symbol(start);\n}\n'
 layout='''param max_terms: u16;
param qsize: u16;
const memcpy = @import_module("<memcpy/get_params>", .{ .width = 1, .height = 1 });
layout {
    @comptime_assert(max_terms == 448 and qsize == 257);
    @set_rectangle(1, 1);
    @set_tile_code(0, 0, "kernel.csl", .{ .memcpyParams = memcpy.get_params(0), .max_terms = max_terms, .qsize = qsize });
'''
 for name,(typ,_) in exports.items():layout+=f'    @export_name("{name}", [*]{typ}, true);\n'
 layout+='    @export_name("start", fn()void);\n}\n'
 return dict(kernel=(prefix+state+helpers+body+tail).encode(),layout=layout.encode(),exact_helper_bytes=helpers.encode(),exact_arithmetic_state_bytes=state.encode())
def preview():
 out=HERE/'review-v1';need(not out.exists(),'Exclusive local preview');s=sources();out.mkdir();(out/'source').mkdir()
 for name in ('kernel','layout'):(out/'source'/f'{name}.csl').write_bytes(s[name])
 record=dict(schema='onePE-row-product-chunk64-preview-v1',parent_kernel_sha256=PARENT_SHA,files={n+'.csl':ident(s[n]) for n in ('kernel','layout')},exact_scalar_helpers=ident(s['exact_helper_bytes']),parameters=dict(max_terms=448,qsize=257),added_production_scratch_bytes=256,descriptors_code_alignment_unmeasured=True,native_equivalence_proven=False,compiled_fit=False,performance_claimed=False)
 (out/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
 print(json.dumps(record,indent=2))
if __name__=='__main__':preview()
