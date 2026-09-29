"""Source-only L3 resident diagnostic on the frozen compensated repeat operator."""
import argparse
import difflib
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OP=ROOT/'continuation_research_20260923/compensated_repeat_v1/source_tools/candidate-v1'
OP_SHA='8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a'
PROBE=ROOT/'continuation_research_20260922/checkpoint_probe_v1/candidate-full-v1'
PROBE_SHA='48d76d0771a58313a29192b62d8b13ae968600f0a253eca4a8062e5d1936786e'
FRAGMENT_SHA='bca49687e0e8300649d01d108accae0b3da99d95549955fee02e3154e22b62f8'
HELPER=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/build_candidate.py')
HELPER_SHA='820e31a019943b25dfeca3d23a709a2729ff67f0a12b8e051a2383a9b4623d74'
BEGIN='// RESIDENT-PCG-MATH-FRAGMENT-BEGIN\n'
END='// RESIDENT-PCG-MATH-FRAGMENT-END\n'

def need(ok,label):
    if not ok:raise ValueError(label)

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular input')
    need(path.stat().st_size<=4*1024**2,'Bounded source file');return path.read_bytes()

def text(raw):
    need(b'\r' not in raw.replace(b'\r\n',b''),'Supported newline encoding')
    return raw.decode().replace('\r\n','\n')

def replace(source,old,new,count=1):
    need(source.count(old)==count,'Exact source anchor count: '+old[:80]);return source.replace(old,new)

def function(source,name):
    match=re.search(r'(?m)^(?:noinline )?fn '+re.escape(name)+r'\(',source)
    need(match is not None,'Function exists '+name);start=match.start();brace=source.index('{',start);depth=0
    for pos in range(brace,len(source)):
        if source[pos]=='{':depth+=1
        elif source[pos]=='}':
            depth-=1
            if depth==0:return source[start:pos+1]
    raise ValueError('Complete function '+name)

def authenticated():
    manifest_raw=read(OP/'manifest.json');need(ident(manifest_raw)['sha256']==OP_SHA,'Frozen repeat operator manifest')
    manifest=json.loads(manifest_raw);actual={p.relative_to(OP/'source').as_posix() for p in (OP/'source').rglob('*') if p.is_file()}
    need(len(actual)==1009 and actual==set(manifest['sources']),'Closed repeat source tree')
    sources={n:read(OP/'source'/n) for n in sorted(actual)}
    need({n:ident(raw) for n,raw in sources.items()}==manifest['sources'],'Every repeat source byte authenticated')
    probe_raw=read(PROBE/'manifest.json');need(ident(probe_raw)['sha256']==PROBE_SHA,'Frozen P2 probe manifest')
    probe=json.loads(probe_raw);fragment=read(PROBE/'solver_math.csl');kernel=read(PROBE/'source/kernel.csl')
    need(ident(fragment)['sha256']==FRAGMENT_SHA and ident(fragment)==probe['files']['solver_math.csl']
        and ident(kernel)==probe['files']['source/kernel.csl'],'Exact P2 fragment and resident hook ancestor')
    need(fragment in kernel,'Fragment is exactly embedded in original probe kernel')
    helper=read(HELPER);need(ident(helper)['sha256']==HELPER_SHA,'Original source ABI parser')
    return manifest,sources,fragment,kernel

def adapt_fragment(raw):
    need(ident(raw)['sha256']==FRAGMENT_SHA,'Pinned original P2 diagnostic fragment')
    source=text(raw);edits=[]
    def edit(old,new,count=1):
        nonlocal source
        source=replace(source,old,new,count);edits.append(dict(old=old,new=new,count=count))
    edit('// Separate three-H checkpoint/restart diagnostic, ABI version 2. Not a full solve.',
         '// L3 compensated three-H checkpoint/restart diagnostic, ABI version 3. Not a full solve.')
    edit('// One external start; at most 200 updates and 401 monotonically tagged H calls.',
         '// One external start; forced checkpoint after update1; at most three mode0 H calls.')
    edit('var pilot_input_bits = @zeros([4]u32); // immutable chi[2], B[2], w=B',
         'var pilot_input_bits = @zeros([6]u32); // immutable chi[3], B[3], w=B')
    edit('var pilot_vectors = @zeros([8]u32); // checkpoint q[2], fresh r[2], restarted p[2], next Hp[2]',
         'var pilot_vectors = @zeros([12]u32); // checkpoint q[3], fresh r[3], restarted p[3], next Hp[3]')
    edit('@zeros([2]f32)','@zeros([3]f32)',5)
    edit('for (@range(u16, 2)) |j|','for (@range(u16, 3)) |j|',16)
    edit('pilot_input_bits[2 + j]','pilot_input_bits[3 + j]',4)
    edit('pilot_vectors[2 + j]','pilot_vectors[3 + j]')
    edit('pilot_vectors[4 + j]','pilot_vectors[6 + j]')
    # The preceding edit adds a second occurrence: replace the original final block by its full line.
    edit('pilot_vectors[6 + j] = @bitcast(u32, pilot_v[j]);','pilot_vectors[9 + j] = @bitcast(u32, pilot_v[j]);')
    edit('fn pilot_sum(a: [*]f32) f32 { return pilot_add(a[0], a[1]); }',
         'fn pilot_sum(a: [*]f32) f32 {\n    const first: f32 = pilot_add(a[0], a[1]);\n    return pilot_add(first, a[2]);\n}')
    edit('    const y: f32 = pilot_mul(a[1], b[1]);\n    return pilot_add(x, y);',
         '    const y: f32 = pilot_mul(a[1], b[1]);\n    const z: f32 = pilot_mul(a[2], b[2]);\n    const first: f32 = pilot_add(x, y);\n    return pilot_add(first, z);')
    edit('        pilot_reduce(26, pilot_add(pilot_abs(pilot_q[0]), pilot_abs(pilot_q[1]))); return true;',
         '        const first: f32 = pilot_add(pilot_abs(pilot_q[0]), pilot_abs(pilot_q[1]));\n'
         '        pilot_reduce(26, pilot_add(first, pilot_abs(pilot_q[2]))); return true;')
    edit('run_config[0] = pilot_status[3]; run_config[1] = mode;',
         'run_config[0] = pilot_status[3]; run_config[1] = 0; // Physical transport is compensated ordinary for both logical purposes.')
    edit('run_config[0] != epoch or run_config[1] != mode or mode > 1 or',
         'run_config[0] != epoch or run_config[1] != 0 or mode > 1 or')
    edit('    if (pilot_status[4] != epoch) { pilot_error(); }\n',
         '    if (pilot_status[4] != epoch) { pilot_error(); }\n'
         '    // Both logical Hp and Hq used the ordinary compensated transport.\n'
         '    for (@range(u16, 75)) |j| { if (q_column_bits[j] != PILOT_POISON) { pilot_error(); } }\n'
         '    for (@range(u16, 3)) |j| {\n'
         '        if (output_bits[j] != @bitcast(u32, y_local_buf[j])) { pilot_error(); }\n'
         '    }\n')
    edit('        for (@range(u16, 60)) |j| { if (q_column_bits[j] != PILOT_POISON) { pilot_error(); } }\n','')
    edit('            if (output_bits[j] != @bitcast(u32, y_local_buf[j])) { pilot_error(); }\n','')
    edit('collective[1] != 1500.0','collective[1] != 1000.0')
    edit('for (@range(u16, 8)) |j| { pilot_vectors[j] = PILOT_POISON; }',
         'for (@range(u16, 12)) |j| { pilot_vectors[j] = PILOT_POISON; }')
    edit('pilot_status[23] = 2;','pilot_status[23] = 3;')
    inverse=source
    for row in reversed(edits):
        # Empty removals are not locally invertible; the full forward regeneration is authoritative.
        if not row['new']:break
        inverse=replace(inverse,row['new'],row['old'],row['count'])
    need('PILOT_MAX_H: u32 = 3;' in source and 'if (pilot_status[5] == 1) { trigger |= 16; }' in source,'Unchanged diagnostic boundaries')
    return source.encode(),edits

def abi(fragment):
    need(ident(read(HELPER))['sha256']==HELPER_SHA,'Pinned ABI helper')
    spec=importlib.util.spec_from_file_location('resident_original_source_abi',HELPER)
    h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
    return h.source_abi(fragment)

def transform(sources,fragment_raw,hook_raw):
    fragment,edits=adapt_fragment(fragment_raw);f=text(fragment);kernel=text(sources['kernel.csl']);hook=text(hook_raw)
    hooks=[
        ('fn before_root_broadcast() void {\n',
         'fn before_root_broadcast() void {\n    // Math may run while the single-H wrapper is inactive.\n    if (pilot_before_root_broadcast()) { return; }\n'),
        ('fn barrier_done() void {\n',
         'fn barrier_done() void {\n    // Math may run while the single-H wrapper is inactive.\n    if (pilot_barrier_done()) { return; }\n'),
        ('        active = false;\n        sys_mod.unblock_cmd_stream();\n',
         '        active = false;\n        // Preserve this epoch before the next start_operator reset.\n        pilot_h_done();\n'),
        ('fn start() void {\n','fn start_operator() void {\n'),
        ('    timestamp.enable_tsc();\n','')]
    for old,new in hooks:
        if new:need(new in hook,'Hook copied from authenticated resident ancestor')
        kernel=replace(kernel,old,new)
    insertion=BEGIN+f+END+'\nfn start() void {\n    pilot_start();\n}\n'
    kernel=replace(kernel,'\ncomptime {\n    @comptime_assert(@is_arch("wse3"));',
        '\n'+insertion+'\ncomptime {\n    @comptime_assert(@is_arch("wse3"));')
    exported=abi(fragment)
    layout=text(sources['layout.csl'])
    declarations='    // L3 resident diagnostic ABI; extents are fixed in manifest.json.\n'
    for name,record in exported['exports'].items():declarations+=f'    @export_name("{name}", [*]{record["element_type"]}, true);\n'
    layout=replace(layout,'    @export_name("start", fn()void);\n','    @export_name("start", fn()void);\n'+declarations)
    output=dict(sources);output['kernel.csl']=kernel.encode();output['layout.csl']=layout.encode()
    need({n for n in output if output[n]!=sources[n]}=={'kernel.csl','layout.csl'},'Only wrapper/math and ABI declarations change')
    need(kernel.count('timestamp.enable_tsc();')==1 and kernel.count('sys_mod.unblock_cmd_stream();')==1,'One clock start and terminal command-stream release')
    return output,fragment,exported,edits,hooks

def generate(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Fresh direct local output only')
    parent,sources,old_fragment,hook=authenticated();candidate,fragment,layout_abi,edits,hooks=transform(sources,old_fragment,hook)
    arrays_bytes=sum(x['bytes'] for x in layout_abi['arrays'].values())
    scalar_bytes=sum(x['bytes'] for x in layout_abi['scalar_state'].values())
    diffs=''.join(''.join(difflib.unified_diff(text(sources[n]).splitlines(True),text(candidate[n]).splitlines(True),
        fromfile='repeat/source/'+n,tofile='resident/source/'+n)) for n in ('kernel.csl','layout.csl'))
    fdiff=''.join(difflib.unified_diff(text(old_fragment).splitlines(True),text(fragment).splitlines(True),
        fromfile='original-P2-probe/solver_math.csl',tofile='resident-L3/solver_math.csl'))
    output.mkdir()
    for name,raw in candidate.items():
        path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    for name,raw in {'solver_math.csl':fragment,'changes.diff':diffs.encode(),'fragment.diff':fdiff.encode()}.items():
        with (output/name).open('xb') as f:f.write(raw)
    record=dict(schema='resident-compensated-L3-three-H-source-v1',status='PASS_LOCAL_SOURCE_DERIVATION_ONLY',
        parent_manifest_sha256=OP_SHA,parent_sources=parent['sources'],
        original_manifest_sha256=parent['original_manifest_sha256'],original_sources=parent['original_sources'],
        original_probe_manifest_sha256=PROBE_SHA,original_fragment_sha256=FRAGMENT_SHA,abi_parser_sha256=HELPER_SHA,
        sources={n:ident(raw) for n,raw in candidate.items()},solver_math=ident(fragment),
        diff=ident(diffs.encode()),fragment_diff=ident(fdiff.encode()),generator=ident(read(Path(__file__))),
        fragment_edits=edits,wrapper_hooks=[dict(old=a,new=b) for a,b in hooks],
        modified_files=['kernel.csl','layout.csl'],unchanged_file_count=1007,
        all1000_matrix_initializers_byte_identical=True,native_compensated_operator_byte_identical=True,
        routes_ownership_and_allreduce_byte_identical=True,tile_mapping_unchanged=True,
        geometry=dict(pcols=40,prows=25,participants=1000,n=3000,lanes_per_owner=3),
        source_matrix_sha256='762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421',
        permutation_sha256='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182',
        abi=layout_abi,abi_version=3,logical_H_sequence=[0,1,0],physical_H_sequence=[0,0,0],
        max_h_epochs=3,external_starts_max=1,forced_checkpoint_update=1,complete_reason=5,not_exercised_reason=1,
        projections='Original P2 initialization/search/residual/charge/gradient; original P1 operator projection',
        checkpoint_h='Parallel compensated ordinary operator; original serial Kahan path unreachable',
        sum_dot_l1='Three-lane explicitly separately rounded left fold before the unchanged SDK collective',
        declared_pilot_array_bytes=arrays_bytes,declared_pilot_scalar_bytes=scalar_bytes,
        declared_pilot_total_excluding_pointers_DSD_code_alignment_stack=arrays_bytes+scalar_bytes,
        linked_footprint_unknown=True,static_limit_bytes=48128,reserve_bytes=1024,
        compiler_invoked=False,native_execution=False,full_solver_qualified=False,numerical_accuracy_proven=False,
        performance_claimed=False,original_sources_preserved=True,newline_normalization_in_changed_files='LF')
    with (output/'manifest.json').open('x',encoding='utf8',newline='\n') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
    _,after,_,_=authenticated();need(after==sources,'All parent sources remain exact')
    print(json.dumps(dict(status=record['status'],manifest=ident(read(output/'manifest.json')),
        declared_pilot_bytes=arrays_bytes+scalar_bytes,linked_footprint_unknown=True,source_cases_run=0),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();generate(a.output)
