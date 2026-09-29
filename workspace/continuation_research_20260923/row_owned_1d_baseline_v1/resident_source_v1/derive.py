"""Source-only 1D resident ABI4 integration; no compiler, SDK or scientific execution."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OP=HERE.parent/'source_tools/candidate-v1'
OP_SHA='3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'
PILOT=HERE.parents[1]/'resident_compensated_probe_v1/source_tools/candidate-v2'
PILOT_SHA='2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0'
PILOT_KERNEL_SHA='fa4fcb9a2cce37ff43417301032ec4da326cb80ccfd63bad7d661169e325c2d4'
FRAGMENT_SHA='77d082551bc756a250ffd1973df7d8064b968da7db0663041045fee52a48f018'
TRANSPORT_FUNCTIONS={'pilot_launch_h','pilot_h_done','pilot_start'}

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=8*1024**2,'Regular bounded source')
    return path.read_bytes()

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def text(raw):return raw.decode().replace('\r\n','\n')

def replace(source,old,new,count=1):
    need(source.count(old)==count,'Exact adaptation anchor '+old[:90]);return source.replace(old,new)

def function(source,name):
    match=re.search(r'(?m)^(?:noinline )?fn '+re.escape(name)+r'\(',source)
    need(match is not None,'Existing function '+name);start=match.start();brace=source.index('{',start);depth=0
    for pos in range(brace,len(source)):
        depth+=(source[pos]=='{')-(source[pos]=='}')
        if depth==0:return source[start:pos+1]
    raise ValueError('Complete function '+name)

def authenticated():
    raw=read(OP/'manifest.json');need(ident(raw)['sha256']==OP_SHA,'Frozen standalone 1D source manifest')
    op=json.loads(raw);paths={p.relative_to(OP/'source').as_posix():p for p in (OP/'source').rglob('*') if p.is_file()}
    need(len(paths)==1004 and set(paths)==set(op['sources']),'Closed standalone source inventory')
    sources={name:read(path) for name,path in paths.items()}
    need({name:ident(raw) for name,raw in sources.items()}==op['sources'],'Every standalone source byte authenticated')
    raw=read(PILOT/'manifest.json');need(ident(raw)['sha256']==PILOT_SHA,'Frozen resident ABI4 source manifest')
    pilot=json.loads(raw);fragment=read(PILOT/'solver_math.csl');kernel=read(PILOT/'source/kernel.csl')
    need(ident(kernel)['sha256']==PILOT_KERNEL_SHA and ident(kernel)==pilot['sources']['kernel.csl'],'Pinned resident kernel')
    need(ident(fragment)['sha256']==FRAGMENT_SHA and ident(fragment)==pilot['solver_math'],'Pinned ABI4 fragment')
    need(text(fragment) in text(kernel),'Exact fragment is embedded in the authenticated resident kernel')
    for name,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive')]:
        need(ident(read(OP/name))==op[key],'Unchanged 1D initialized matrix artifact '+name)
    return op,sources,pilot,fragment

def adapt_fragment(raw):
    need(ident(raw)['sha256']==FRAGMENT_SHA,'Exact ABI4 fragment before adaptation')
    original=text(raw);fragment=original
    fragment=replace(fragment,'// L3 compensated three-H checkpoint/restart diagnostic, ABI version 4. Not a full solve.',
        '// L3 full-row 1D three-H checkpoint/restart diagnostic, ABI version 4. Not a full solve.')
    launch=function(fragment,'pilot_launch_h')
    updated=replace(launch,'row_input_bits[j] =','input_bits[j] =')
    updated=replace(updated,'Physical transport is compensated ordinary for both logical purposes.',
        'Physical transport is full-row Neumaier mode0 for both logical purposes.')
    fragment=replace(fragment,launch,updated)
    done=function(fragment,'pilot_h_done')
    boundary=done.index('    if (mode == 0) {')
    prefix='''fn pilot_h_done() void {
    const epoch: u32 = pilot_status[3];
    const mode: u32 = pilot_status[22];
    if (active or pilot_armed or epoch == 0 or epoch > PILOT_MAX_H or
        run_config[0] != epoch or run_config[1] != 0 or mode > 1 or
        operator_lifecycle[0] != epoch or operator_lifecycle[1] != epoch or
        operator_lifecycle[2] != epoch or operator_lifecycle[3] != 0 or
        status[0] != 1 or status[1] != 1 or status[2] != 0 or status[3] != IDLE or
        status[4] != epoch or status[5] != 0 or status[6] != 1 or status[7] != 1 or
        status[8] != 1 or status[9] != 3 or status[10] != csr_rowptr[3] or
        status[11] != 1 or status[14] != 3 or status[15] != 1) { pilot_error(); }
    if (IS_ROOT) {
        if (status[12] != 1 or status[13] != 1) { pilot_error(); }
    } else if (status[12] != 0 or status[13] != 0) { pilot_error(); }
    pilot_status[4] += 1;
    if (pilot_status[4] != epoch) { pilot_error(); }
    for (@range(u16, 3)) |j| {
        const expected: u32 = @bitcast(u32, if (mode == 0) pilot_p[j] else pilot_q[j]);
        if (input_bits[j] != expected) { pilot_error(); }
    }
'''
    tail=done[boundary:]
    tail=replace(tail,'@bitcast(u32, y_local_buf[j])','output_bits[j]',2)
    tail=replace(tail,'pilot_inspect(y_local_buf[j])','pilot_inspect(@bitcast(f32, output_bits[j]))',2)
    fragment=replace(fragment,done,prefix+tail)
    start=function(fragment,'pilot_start')
    updated=replace(start,'    if (last_completed_epoch != 0 or total_completions != 0 or cumulative_errors[0] != 0) { pilot_error(); }',
        '    for (@range(u16, 4)) |j| { if (operator_lifecycle[j] != 0) { pilot_error(); } }\n'
        '    for (@range(u16, 16)) |j| { if (status[j] != 0) { pilot_error(); } }')
    fragment=replace(fragment,start,updated)
    names=set(re.findall(r'(?m)^(?:noinline )?fn (pilot_\w+)\(',original))
    need(names==set(re.findall(r'(?m)^(?:noinline )?fn (pilot_\w+)\(',fragment)),'No added/deleted pilot function')
    changed={name for name in names if function(original,name)!=function(fragment,name)}
    need(changed==TRANSPORT_FUNCTIONS,'Only three pilot transport-interface functions change')
    unchanged={name:ident(function(fragment,name).encode()) for name in sorted(names-changed)}
    return fragment,unchanged

def transform(sources,fragment_raw,pilot_manifest):
    fragment,unchanged=adapt_fragment(fragment_raw);kernel=text(sources['kernel.csl']);layout=text(sources['layout.csl'])
    kernel=replace(kernel,'// Complete-row baseline: one cold mode0 product, one replicated input vector.',
        '// Resident ABI4 pilot: at most three full-row Neumaier mode0 products in one session.')
    kernel=replace(kernel,'var run_config = @zeros([2]u32); // epoch1, physicalmode0 only',
        'var run_config = @zeros([2]u32); // monotone epochs1..3, physicalmode0 only\n'
        '// Persistent per-session started,completed,last_completed_epoch,cumulative_errors.\n'
        'var operator_lifecycle = @zeros([4]u32);\n'
        'var lifecycle_ptr: [*]u32 = &operator_lifecycle;')
    kernel=replace(kernel,'fn error() void { if (status[2] < 65535) { status[2] += 1; } }',
        'fn error() void {\n'
        '    if (status[2] < 65535) { status[2] += 1; }\n'
        '    if (operator_lifecycle[3] < 65535) { operator_lifecycle[3] += 1; }\n'
        '}')
    kernel=replace(kernel,'    if (run_config[0] != 1 or run_config[1] != 0) { error(); }',
        '    if (run_config[0] == 0 or run_config[0] > 3 or run_config[1] != 0 or\n'
        '        run_config[0] != operator_lifecycle[0]) { error(); }')
    kernel=replace(kernel,'fn before_root_broadcast() void {\n',
        'fn before_root_broadcast() void {\n'
        '    if (pilot_before_root_broadcast()) { return; }\n')
    kernel=replace(kernel,'fn barrier_done() void {\n',
        'fn barrier_done() void {\n'
        '    if (pilot_barrier_done()) { return; }\n')
    kernel=replace(kernel,'if (collective[0] != 1.0 or collective[1] != 0.0 or collective[2] != 0.0)',
        'if (collective[0] != @as(f32, run_config[0]) or collective[1] != 0.0 or collective[2] != 0.0)')
    kernel=replace(kernel,'collective[1] != @as(f32, OWNERS)',
        'collective[1] != @as(f32, OWNERS * run_config[0])',2)
    kernel=replace(kernel,'        status[1] = 1; phase = IDLE; status[3] = phase; active = false;\n        sys_mod.unblock_cmd_stream();',
        '        status[1] = 1; phase = IDLE; status[3] = phase; active = false;\n'
        '        operator_lifecycle[1] += 1; operator_lifecycle[2] = run_config[0];\n'
        '        if (operator_lifecycle[0] != operator_lifecycle[1] or\n'
        '            operator_lifecycle[2] != operator_lifecycle[1]) { error(); }\n'
        '        pilot_h_done();')
    kernel=replace(kernel,'fn start() void {\n    if (active) { error(); return; }\n    const repeated: bool = status[0] != 0;',
        'fn start_operator() void {\n'
        '    if (active or pilot_armed) { error(); return; }\n'
        '    const invalid: bool = operator_lifecycle[0] >= 3 or\n'
        '        operator_lifecycle[0] != operator_lifecycle[1] or\n'
        '        operator_lifecycle[2] != operator_lifecycle[1] or\n'
        '        run_config[0] != operator_lifecycle[0] + 1 or run_config[0] > 3;\n'
        '    operator_lifecycle[0] += 1;')
    kernel=replace(kernel,'    if (repeated) { error(); }','    if (invalid) { error(); }')
    kernel=replace(kernel,'    timestamp.enable_tsc();\n','')
    kernel=replace(kernel,'var values_ptr: [*]f32 = &csr_values;',
        '// RESIDENT-PCG-MATH-FRAGMENT-BEGIN\n'+fragment+'// RESIDENT-PCG-MATH-FRAGMENT-END\n\n'
        'fn start() void { pilot_start(); }\n\nvar values_ptr: [*]f32 = &csr_values;')
    kernel=replace(kernel,'    @export_symbol(config_ptr, "run_config");',
        '    @export_symbol(config_ptr, "run_config");\n'
        '    @export_symbol(lifecycle_ptr, "operator_lifecycle");')
    declarations='    @export_name("operator_lifecycle", [*]u32, true);\n'
    for name,record in sorted(pilot_manifest['abi']['exports'].items()):
        declarations+=f'    @export_name("{name}", [*]{record["element_type"]}, true);\n'
    layout=replace(layout,'    @export_name("start", fn()void);\n',declarations+'    @export_name("start", fn()void);\n')
    output=dict(sources);output['kernel.csl']=kernel.encode();output['layout.csl']=layout.encode()
    need({name for name in output if output[name]!=sources[name]}=={'kernel.csl','layout.csl'},'Only transport hooks and exported ABI declarations change')
    need(kernel.count('timestamp.enable_tsc();')==1 and kernel.count('sys_mod.unblock_cmd_stream();')==1,'Only pilot starts time and terminal pilot callback releases host')
    for token in ('spmv_mod','q_column_bits','row_input_bits','wrapper_status','native_status','y_local_buf','last_completed_epoch !=','total_completions','cumulative_errors['):
        need(token not in kernel,'No stale 2D-specific transport symbol '+token)
    return output,fragment.encode(),unchanged

def derivation():
    op,sources,pilot,fragment=authenticated();out,fragment,unchanged=transform(sources,fragment,pilot)
    diff=''.join(''.join(difflib.unified_diff(text(sources[name]).splitlines(True),text(out[name]).splitlines(True),
        fromfile='standalone1d/source/'+name,tofile='resident1d/source/'+name)) for name in ('kernel.csl','layout.csl'))
    return op,sources,pilot,out,fragment,unchanged,diff.encode()

def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write(raw)

def preview(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Fresh direct source-review output')
    op,old,pilot,new,fragment,unchanged,diff=derivation()
    test=json.loads(read(HERE/'tests-v1/result.json'))
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Passed bounded source tests')
    output.mkdir()
    files={'kernel.csl':new['kernel.csl'],'layout.csl':new['layout.csl'],'solver_math.csl':fragment,'changes.diff':diff}
    for name,raw in files.items():write(output/name,raw)
    report=dict(status='PASS_LOCAL_RESIDENT1D_SOURCE_PREVIEW_ONLY',operator_parent_manifest_sha256=OP_SHA,
        pilot_parent_manifest_sha256=PILOT_SHA,pilot_parent_fragment_sha256=FRAGMENT_SHA,
        files={name:ident(raw) for name,raw in files.items()},unchanged_pilot_functions=unchanged,
        changed_pilot_transport_functions=sorted(TRANSPORT_FUNCTIONS),unchanged_source_files=1002,
        source_candidate_generated=False,compiler_invocations=0,runtime_sessions=0,native_execution=False,
        fit_proven=False,full_solver_qualified=False,performance_claimed=False,
        declared_new_payload_bytes_excluding_pointers_descriptors_code_alignment_stack=380,
        pilot_declared_bytes=364,operator_lifecycle_bytes=16,
        generator=ident(read(Path(__file__))),tests=ident(read(HERE/'tests-v1/result.json')),
        review_required_before_candidate_generation=True)
    write(output/'manifest.json',(json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(dict(status=report['status'],manifest=ident(read(output/'manifest.json')),actual_candidate_generated=False),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    preview(p.parse_args().output)
