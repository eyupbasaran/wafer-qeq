"""Generate fresh matched operator sources from authenticated parent transports."""
import argparse, hashlib, json, re, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1'
DENSE = BASE/'exact_gather_source_v1/review-v1/kernel.csl'
SPARSE = BASE/'concurrent_halo_native_v3/review-v1/source/kernel.csl'
COPY = BASE/'packing_tax_falsifier_v1/descriptor_dsd_preview_v1/descriptor_copy.csl'
EXPORTS = {'input_bits':('u32',6), 'run_config':('u32',2), 'output_bits':('u32',6),
 'status':('u32',40), 'lifecycle':('u32',4), 'time_words':('u16',30), 'root_time':('u16',6),
 'precheck_result':('f32',4), 'ready_result':('f32',4), 'done_result':('f32',4),
 'csr_values':('f32',1327), 'csr_columns':('u16',1327), 'csr_rowptr':('u32',4), 'owner_tag':('u32',1)}
SPARSE_EXPORTS = {'local_masks':('u32',100), 'farther_masks':('u32',104), 'rank_prefix':('u16',26),
 'incoming_counts':('u16',24), 'outgoing_counts':('u16',26),
 'descriptor_words':('u16',609), 'descriptor_offsets':('u16',54)}

def ident(raw): return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def need(v,label):
    if not v: raise ValueError(label)
def function(source,name,kind='fn'):
    start=source.index(kind+' '+name+'('); at=source.index('{',start); depth=1; end=at+1
    while depth:
        depth += (source[end]=='{')-(source[end]=='}'); end+=1
    return source[start:end]
def replace_function(source,name,replacement,kind='fn'):
    return source.replace(function(source,name,kind),replacement,1)
def save(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
def textsave(path,value): save(path,value.encode())

def dense_transport():
    raw=DENSE.read_bytes();need(ident(raw)['sha256']=='def6240b6af4d9f2a4515593c443ecf0810096a74401f4d4d2ef0702cbf794cc','Pinned dense parent')
    source=raw.decode(); a=source.index('const c_recv_west'); b=source.index('// EXACT-COPY-GATHER-PROTOTYPE-END')
    code=source[a:b]
    code=code.replace('const exchange_out_ut = @get_ut_id(2);', 'const exchange_out_ut = @get_ut_id(2);\nconst exchange_in_ut = @get_ut_id(4);')
    for name in ('exchange_recv_west','exchange_recv_east','exchange_recv_north','exchange_recv_south'):
        old=function(code,name); new=old.replace('.activate = RECV_TASK }','.activate = RECV_TASK, .ut_id = exchange_in_ut }').replace('.{ .async = true });','.{ .async = true, .ut_id = exchange_in_ut });')
        code=code.replace(old,new)
    code=code.replace('pilot_armed or ', '').replace('exchange_completed_epochs + 1 != run_config[0]', 'exchange_completed_epochs != @as(u32, epoch)')
    code=code.replace('exchange_completed_epochs != operator_lifecycle[1] or ', 'exchange_completed_epochs != lifecycle[1] or ')
    state='''const VECTOR_SIZE: u16 = 3000;
var global_q = @zeros([3000]f32);
fn vector_value(index: u16) f32 { return global_q[index]; }
fn transport_setup() void {}
fn transport_idle() bool { return !exchange_busy and exchange_axis == EXCHANGE_IDLE; }
fn transport_reset() void {
    if (!transport_idle()) { error(); return; }
    for (@range(u16, N)) |j| { global_q[j] = @bitcast(f32, POISON); }
}
fn transport_begin() void {
    for (@range(u16, 3)) |j| { global_q[3 * OWNER + j] = @bitcast(f32, canonical(input_bits[3 * epoch + j])); }
    begin_exact_gather();
}
fn transport_finish() void {
    if (!transport_idle() or exchange_row_stages != 39 or exchange_column_stages != 24 or exchange_completed_epochs != @as(u32, epoch + 1)) { error(); }
    for (@range(u16, N)) |j| { if (!regular(global_q[j])) { error(); } }
    for (@range(u16, 3)) |j| {
        if (@bitcast(u32, global_q[3 * OWNER + j]) != canonical(input_bits[3 * epoch + j])) { error(); }
        status[14] += 1;
    }
    status[16] = @as(u32, exchange_row_stages); status[17] = @as(u32, exchange_column_stages);
}
'''
    need('pilot_' not in code and 'operator_lifecycle' not in code,'Dense extracted fragment detached from solver')
    return state,code

def sparse_transport():
    original=SPARSE.read_bytes(); need(ident(original)['sha256']=='b74c1111a9b97a068ffb7cca872882eb0c2c65a07dbbb2c9918fa4334dfaaf67','Corrected sparse RXUT4 source')
    old=original.decode(); a=old.index('const c_recv_west'); b=old.index('fn begin_done()')
    code=old[a:b]
    code=replace_function(code,'begin_halo','')
    # Transport-only networking has exactly four send and four receive buffers.
    code=code.replace('.extent = 25','.extent = 121').replace('|i|{25}', '|i|{121}').replace('length > 25','length > 121')
    replacements={'px < 3':'px < 39','px == 3':'px == 39','px + stage < 4':'px + stage < 40',
      'px + stage + 1 < 4':'px + stage + 1 < 40','py < 2':'py < 24','py == 2':'py == 24',
      'py + stage < 3':'py + stage < 25','py + stage + 1 < 3':'py + stage + 1 < 25',
      '@as(u16, 3) else sy':'@as(u16, 25) else sy','pack_initial(&tx1, 3)':'pack_initial(&tx1, 25)',
      '3 * rhs':'3','count * rhs':'count','tx_len[d] > 25 or rx_len[d] > 25':'tx_len[d] > 121 or rx_len[d] > 121',
      'if (stage == 3)':'if (stage == 39)','if (stage == 2)':'if (stage == 24)'}
    for a,b in replacements.items():code=code.replace(a,b)
    counter={9:16,10:17,11:18,12:19,13:20,14:21,15:22,16:23,17:24,18:25,19:26,20:27,21:28}
    code=re.sub(r'status\[(\d+)\]',lambda m:f'status[{counter.get(int(m[1]),int(m[1]))}]',code)
    headerlog='''if (axis == 2) {
            if (status[26] >= 4) { error(); return; }
            tx_headers[@as(u16, status[26])] = if (d == 0) tx0[0] else tx1[0]; status[26] += 1;
        }'''
    need(headerlog in code,'Exact former header logging block');code=code.replace(headerlog,'if (axis == 2) { status[26] += 1; }')
    start=code.index('            if (status[16] != 3 or status[17] != 2')
    end=code.index('            busy = false;',start)
    code=code[:start]+code[end:]
    code=code.replace('            begin_done();','            finish_gather();')
    state=(HERE/'sparse.csl').read_text()
    descraw=COPY.read_bytes();need(ident(descraw)['sha256']=='33e6705903294005fee45daf31ef378c8f2a70fc750fbf06d4bff3f5fd56b90a','Pinned descriptor validator')
    desc=descraw.decode(); validator=function(desc,'expect_pair')+'\n'+function(desc,'validate_descriptors')
    state=state.replace('__DESCRIPTOR_VALIDATOR__',validator)
    state=state.replace('const descriptor_capacity: u16 = frozen.DESCRIPTORS;', 'const descriptor_capacity: u16 = 203;')
    need('rhs' not in code and 'tx_headers' not in code,'OneRHS sparse network specialization')
    return state,code

def native_array(name,array,typ):
    a=np.ascontiguousarray(array).reshape(-1)
    if typ=='f32':
        values=','.join('@bitcast(f32, @as(u32, 0x%08x))'%int(v) for v in a.view('<u4'))
    else: values=','.join(str(int(v)) for v in a)
    return f'const {name} = [{len(a)}]{typ}{{{values}}};\n'

def generate(fixture,output):
    fixture=Path(fixture);output=Path(output)
    need(not output.exists(),'Fresh source namespace'); output.mkdir(parents=True)
    manifest=json.loads((fixture/'manifest.json').read_text())
    raw=(fixture/'initialization.npz').read_bytes(); need(ident(raw)['sha256']=='a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b','Frozen geometry initialization')
    import io
    with np.load(io.BytesIO(raw),allow_pickle=False) as loaded:z={key:loaded[key].copy() for key in loaded.files}
    common=(HERE/'common.csl').read_text()
    common=common.replace('var csr_rowptr: [4]u32 = frozen.csr_rowptr;', 'var csr_rowptr: [4]u32 = frozen.csr_rowptr;\nvar owner_tag: [1]u32 = frozen.owner_tag;')
    common=common.replace('if (csr_rowptr[0] != 0', 'if (owner_tag[0] != @as(u32, OWNER)) { error(); }\n    if (csr_rowptr[0] != 0')
    results=[]
    for arm,build in (('dense',dense_transport),('sparse',sparse_transport)):
        target=output/arm; source=target/'source'; source.mkdir(parents=True)
        state,code=build(); kernel=common.replace('__TRANSPORT_STATE__',state).replace('__TRANSPORT_CODE__',code)
        exports=dict(EXPORTS);exports.update(SPARSE_EXPORTS if arm=='sparse' else {})
        retained=set(EXPORTS)-{'input_bits','run_config','output_bits','status','lifecycle','time_words','root_time','precheck_result','ready_result','done_result'}
        if arm=='sparse':retained.update(SPARSE_EXPORTS)
        kernel+='\n'+''.join(f'var retained_{n}_ptr: [*]{exports[n][0]} = &{n};\n' for n in sorted(retained))
        kernel+='comptime {\n'+''.join(f'    @export_symbol(retained_{n}_ptr, "{n}");\n' for n in sorted(retained))+'}\n'
        need('__' not in kernel,'All source placeholders resolved');textsave(source/'kernel.csl',kernel)
        initializers=[]; tiles=[]
        for owner in range(1000):
            y,x=divmod(owner,40);cols='csr_columns_global' if arm=='dense' else 'csr_columns_compact'
            arrays={'csr_values':z['csr_values'][owner], 'csr_columns':z[cols][owner], 'csr_rowptr':z['csr_rowptr'][owner], 'owner_tag':np.asarray([owner],dtype='<u4')}
            prefix=''
            if arm=='sparse':
                n=int(z['compact_slots'][owner]);prefix=f'const COMPACT: u16 = {n};\n'
                a,b=map(int,z['owner_descriptor_base'][owner:owner+2]); descriptors=np.zeros((203,3),dtype='<u2');descriptors[:b-a]=z['descriptors'][a:b]
                arrays.update(local_masks=z['local_masks'][owner],farther_masks=z['farther_masks'][owner],rank_prefix=z['local_rank_prefix'][owner],incoming_counts=z['incoming_counts'][owner],outgoing_counts=z['outgoing_counts'][owner],descriptor_words=descriptors,descriptor_offsets=z['descriptor_offsets'][owner])
            initializer=''
            for name,array in arrays.items():
                typ=exports[name][0];dtype={'u16':'<u2','u32':'<u4','f32':'<f4'}[typ]; array=np.asarray(array,dtype=dtype).reshape(-1)
                need(len(array)==exports[name][1],'Initializer exact extent '+name)
                initializer_name='local_rank_prefix' if name=='rank_prefix' else name
                initializer+=native_array(initializer_name,array,typ)
                initializers.append({'owner':owner,'x':x,'y':y,'symbol':name,'initializer_name':initializer_name,'shape':list(array.shape),'dtype':str(array.dtype),**ident(array.tobytes())})
            module=f'matrix/pe_{owner:04d}.csl';textsave(source/module,prefix+initializer)
            tiles.append(f'    @set_tile_code({x}, {y}, "kernel.csl", .{{ .memcpyParams = memcpy.get_params({x}), .reduceParams = reduce.get_params({x}, {y}), .px = @as(u16, {x}), .py = @as(u16, {y}), .initialization_module = "{module}" }});')
        layout='''param pcols: u16;
param prows: u16;
const memcpy = @import_module("<memcpy/get_params>", .{ .width = pcols, .height = prows });
const reduce = @import_module("third_party/cerebras_allreduce/layout.csl", .{
 .colors = [1]color{@get_color(7)},
 .entrypoints = [4]local_task_id{@get_local_task_id(8), @get_local_task_id(9), @get_local_task_id(22), @get_local_task_id(23)},
 .width = @as(i16, pcols), .height = @as(i16, prows),
});
layout {
 @comptime_assert(pcols == 40 and prows == 25); @set_rectangle(pcols, prows);
'''+ '\n'.join(tiles)+'\n'+''.join(f' @export_name("{n}", [*]{typ}, true);\n' for n,(typ,_) in exports.items())+' @export_name("start", fn()void);\n}\n'
        textsave(source/'layout.csl',layout)
        for name in ('layout.csl','pe.csl'):
            save(source/'third_party/cerebras_allreduce'/name,(SPARSE.parent/'third_party/cerebras_allreduce'/name).read_bytes())
        files={p.relative_to(source).as_posix():ident(p.read_bytes()) for p in sorted(source.rglob('*')) if p.is_file()}
        m={'schema':'matched-full3000-operator-source-v1','arm':arm,'params':{'pcols':40,'prows':25},'sources':files,'fixture':ident(raw),'initializers':initializers,'exports':exports,'arithmetic':'separately-rounded fp32 Neumaier, increasing permuted matrix columns','RHS':1,'operator_entries':2,'native_qualified':False}
        textsave(target/'manifest.json',json.dumps(m,indent=2,sort_keys=True)+'\n');results.append({'arm':arm,'manifest':ident((target/'manifest.json').read_bytes()),'kernel':ident((source/'kernel.csl').read_bytes())})
    textsave(output/'result.json',json.dumps({'status':'SOURCE_GENERATED_NOT_COMPILED','arms':results},indent=2)+'\n')
    print(json.dumps(results))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();generate(a.fixture,a.output)
