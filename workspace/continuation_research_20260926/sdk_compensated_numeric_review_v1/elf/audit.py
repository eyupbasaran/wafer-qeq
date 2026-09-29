"""Local SDK bridge compiled-matrix audit; no runtime, SDK, SSH or execution.

Nine-array ELF payloads attribute logical owners. The transpose plan is proved
from authenticated source only; physical-address decoding is descriptive.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WINDOW = HERE.parents[1]
OLD = ROOT/'continuation_research_20260912/full3000_operator_v1'
PARENT = OLD/'partition_candidate_v1'
CANDIDATE = WINDOW/'sdk_compensated_bridge_v1/candidate-v1'
CANDIDATE_SHA = 'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86'
PARENT_SHA = 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
ADAPTER = WINDOW/'sdk_compensated_transport_v1/compile_adapter.py'
ADAPTER_SHA = '7061dc08ccdbf0f5ff9344bb06b34e31431cd7b1991b05f285b203b7feb83486'
INIT = OLD/'permutation_storage_v1/elf_initializers.py'
INIT_SHA = '6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4'
MEM = ROOT/'continuation_research_20260923/compensated_arithmetic_probe_v1/attempt-v1/retrieved/elf_gate.py'
MEM_SHA = '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
MATRIX = PARENT/'input-v1/arrays.npz'
MATRIX_SHA = '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'
OLD_RECEIPT_SHA = 'f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72'
PARAMS = dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,
              max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,
              local_out_vec_sz=3,y_pad_start_row_idx=120)


def need(ok, message):
    if not bool(ok): raise ValueError(message)


def raw(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular file '+str(path))
    return path.read_bytes()


def ident(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def read(path): return json.loads(raw(path))


def pinned(path, expected):
    data = raw(path)
    need(ident(data)['sha256'] == expected, 'Pinned identity '+str(path))
    return data


def module(name, path, sha):
    pinned(path, sha)
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def inventory(directory):
    result = {}
    for path in Path(directory).rglob('*'):
        need(not path.is_symlink(), 'No tree symlinks')
        if path.is_file(): result[path.relative_to(directory).as_posix()] = ident(raw(path))
    return result


def write(path, value):
    with Path(path).open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def parent_and_matrix(init):
    parent = json.loads(pinned(PARENT/'initializer-manifest.json', PARENT_SHA))
    init.verify_manifest(parent)
    need(inventory(PARENT/'source') == parent['sources'], 'Exact preserved parent source tree')
    pinned(MATRIX, MATRIX_SHA)
    with np.load(MATRIX, allow_pickle=False) as z:
        need(set(z.files) == {'input_'+n for n in init.MATRIX} | {'global_rhs_bits'}, 'Frozen array inventory')
        arrays = {name:z['input_'+name].copy() for name in init.MATRIX}
        checked = 0
        for tile in parent['tiles']:
            owner, y, x = tile['owner'], tile['y'], tile['x']
            need(owner == 40*y+x, 'Parent logical owner')
            aggregate = hashlib.sha256()
            for name, (extent, kind) in init.MATRIX.items():
                a = arrays[name]
                need(a.shape == (25,40,extent) and a.dtype == np.dtype(kind), 'Frozen matrix ABI '+name)
                value = a[y,x].tobytes()
                spec = tile['arrays'][name]
                need(ident(value) == {k:spec[k] for k in ('bytes','sha256')}, 'Direct frozen matrix array '+name)
                aggregate.update(value)
                checked += 1
            need(aggregate.hexdigest() == tile['payload_sha256'], 'Frozen complete owner payload')
    return parent, dict(array_payloads_checked=checked, input_archive=ident(raw(MATRIX)))


def phase_tree(text):
    """Parse the fixed source grammar, without eval or a CSL interpreter."""
    body = text.split('fn outgoing_phase(owner: u16) u16 {',1)[1].split('fn get_params(',1)[0]
    body = body.replace('@comptime_assert(owner < 1000);','')
    tokens = re.findall(r'\d+|[A-Za-z_]+|[^\s]', body)
    pos = 0
    def take(expected=None):
        nonlocal pos
        need(pos < len(tokens), 'Complete phase tree')
        value=tokens[pos];pos+=1
        need(expected is None or value==expected, 'Exact phase grammar '+str(expected))
        return value
    def node():
        kind=take()
        if kind=='return':
            value=int(take());take(';');need(0<=value<=3,'Phase value');return ('return',value)
        need(kind=='if','Fixed phase branch')
        take('(');take('owner');take('<');limit=int(take());take(')');take('{')
        left=node();take('}');take('else');take('{');right=node();take('}')
        return ('branch',limit,left,right)
    tree=node();take('}');need(pos==len(tokens),'No unparsed phase source')
    def evaluate(owner):
        current=tree
        while current[0]=='branch': current=current[2] if owner<current[1] else current[3]
        return current[1]
    return [evaluate(owner) for owner in range(1000)]


GET_PARAMS = '''fn get_params(px: u16, py: u16) Params {
    @comptime_assert(px < WIDTH and py < HEIGHT);
    const owner: u16 = WIDTH * py + px;
    const source: u16 = HEIGHT * px + py;
    const target: u16 = WIDTH * (owner % HEIGHT) + owner / HEIGHT;
    return .{
        .owner = owner, .source_owner = source, .destination_owner = target,
        .source_x = source % WIDTH, .source_y = source / WIDTH,
        .destination_x = target % WIDTH, .destination_y = target / WIDTH,
        .send_phase = outgoing_phase(owner), .receive_phase = outgoing_phase(source),
        .local_copy = source == owner,
    };
}'''


def source_plan(source, parent):
    text = raw(source/'ownership_layout.csl').decode()
    need(ident(text.encode()) == parent['sources']['ownership_layout.csl'], 'Exact inherited ownership source')
    need(ident(raw(source/'protocol.csl')) == parent['sources']['protocol.csl'], 'Exact inherited protocol source')
    compact=lambda v:re.sub(r'\s+', '', v)
    actual='fn get_params('+text.split('fn get_params(',1)[1]
    need(compact(actual)==compact(GET_PARAMS), 'Exact source/destination ownership formula')
    for item in ('const WIDTH: u16 = 40;', 'const HEIGHT: u16 = 25;', 'const PHASES: u16 = 3;', 'const NO_PHASE: u16 = 3;'):
        need(item in text,'Fixed plan constants')
    phases=phase_tree(text)
    rows=[]
    for owner in range(1000):
        y,x=divmod(owner,40);source_owner=25*x+y;target=40*(owner%25)+owner//25
        local=source_owner==owner
        send,receive=phases[owner],phases[source_owner]
        need((send==receive==3) if local else (0<=send<3 and 0<=receive<3 and send!=receive),'Safe per-owner phase roles')
        need(25*(target%40)+target//40==owner,'Transpose destination/source inverse')
        need(all(3*source_owner+l == 75*x+3*y+l for l in range(3)), 'Native column-word ownership')
        rows.append(dict(owner=owner,x=x,y=y,source_owner=source_owner,destination_owner=target,
                         send_phase=send,receive_phase=receive,local_copy=local))
    need(sorted(r['source_owner'] for r in rows)==list(range(1000)), 'Source owner permutation')
    need(sorted(r['destination_owner'] for r in rows)==list(range(1000)), 'Destination owner permutation')
    for row in rows:
        peer=rows[row['destination_owner']]
        need(peer['source_owner']==row['owner'] and peer['receive_phase']==row['send_phase'],'Phase edge agreement')
    layout=raw(source/'layout.csl').decode()
    blocks=re.findall(r'\{\s*const pcol_id: u16 = (\d+);\s*const prow_id: u16 = (\d+);(.*?)@set_tile_code\(pcol_id, prow_id, "kernel.csl", params\);\s*\}',layout,re.S)
    need(len(blocks)==1000,'All source tile bindings')
    seen=set()
    for sx,sy,body in blocks:
        x,y=int(sx),int(sy);owner=40*y+x
        need(0<=x<40 and 0<=y<25 and owner not in seen,'Unique source tile binding')
        need(body.count('.initialization_module = "matrix/pe_%04d.csl"'%owner)==1,'Same-owner matrix source binding')
        need(body.count('.ownership = owners.get_params(pcol_id, prow_id)')==1,'Same-owner transpose source binding')
        need(body.count('.px = pcol_id')==body.count('.py = prow_id')==1,'Same-owner kernel coordinate parameters')
        seen.add(owner)
    return dict(status='PASS_AUTHENTICATED_ALL_OWNER_TRANSPOSE_SOURCE_PLAN_ONLY',owners=1000,
                local_copies=sum(r['local_copy'] for r in rows),plan=rows,
                ownership_source=ident(raw(source/'ownership_layout.csl')),
                protocol_source=ident(raw(source/'protocol.csl')),
                direct_compiled_transpose_initializer_proof=False,
                explanation='Plan is compile-time Params/constants, not a nine-array ELF initializer. Runtime histories must validate loaded behavior.')


def inspect(build, source, parent, init, memory):
    need(not any('simfab_traces' in p.parts for p in build.rglob('*')), 'No runtime traces in compiled tree')
    storage=init.inspect_build(build,parent)
    mem=memory.inspect_build(build,PARAMS,fabric_width=47,offset_x=4,offset_y=1)
    need(mem['stored_compute_images']==1000 and mem['max_low_memory_end']<=48128,'Every stored compute image and static reserve')
    by_file={r['file']:r for r in mem['images']}
    for image in storage['images']:
        need({k:image[k] for k in ('file','bytes','sha256')} ==
             {k:by_file[image['file']][k] for k in ('file','bytes','sha256')}, 'Memory and initializer same-image join')
    headroom=[]
    for path in sorted(build.rglob('*.elf')):
        data=raw(path);h=struct.unpack_from('<HHIQQQIHHHHHH',data,16);ends=[]
        for i in range(h[9]):
            p=struct.unpack_from('<IIQQQQQQ',data,h[4]+h[8]*i)
            if p[0]==1 and p[3]<49152:ends.append(p[3]+p[6])
        need(ends and max(ends)<=48128,'All ELF PT_LOAD extents preserve reserve')
        headroom.append(dict(file=path.relative_to(build).as_posix(),max_low_load_end=max(ends)))
    return storage,mem,source_plan(source,parent),dict(images=headroom,max_low_load_end=max(v['max_low_load_end'] for v in headroom),reserve_bytes=1024)


def candidate_join(source,parent):
    cm=json.loads(pinned(CANDIDATE/'manifest.json',CANDIDATE_SHA))
    need(cm['parent_initializer_manifest']==ident(raw(PARENT/'initializer-manifest.json')),'Exact parent initializer manifest')
    need(cm['initializers']==parent['tiles'],'All candidate initializers unchanged')
    need(cm['compiler_params']==PARAMS and cm['arm']=='sdk','Exact candidate parameters')
    need(inventory(CANDIDATE/'source')==cm['sources']==inventory(source),'Exact current and retrieved candidate sources')
    need(set(cm['sources'])==set(parent['sources']),'Inherited complete source-name set')
    need(cm['source_changes']==['kernel.csl','layout.csl','hypersparse_spmv/pe.csl'],'Declared source scope')
    for name,pin in parent['sources'].items():
        if name not in cm['source_changes']:need(cm['sources'][name]==pin,'Unchanged inherited source '+name)
    return cm


def run(output, compile_root=None, receipt_sha=None, historical=False):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Fresh direct output directory')
    output.mkdir();start=time.monotonic()
    result=dict(status='FAIL_LOCAL_SDK_BRIDGE_ELF_AUDIT',native_execution=False,numerical_operator_qualified=False,
                runtime_admitted=False,runtime_placement_verified=False,authoritative_paddr_coordinate_encoding_verified=False)
    try:
        init=module('bridge_pinned_initializer_inspector',INIT,INIT_SHA)
        memory=module('bridge_pinned_memory_inspector',MEM,MEM_SHA)
        parent,matrix_check=parent_and_matrix(init)
        if historical:
            need(compile_root is None and receipt_sha is None,'Historical fixed scope')
            root=OLD/'permutation-compile-v1/retrieved'
            receipt=json.loads(pinned(root/'retrieval-manifest.json',OLD_RECEIPT_SHA))
            for name,pin in receipt['files'].items():
                p=PurePosixPath(name)
                need(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name,'Historical safe path')
                need(ident(raw(root/name))==pin,'Historical receipt exact file')
            need(ident(raw(root/'initializer-manifest.json'))['sha256']==PARENT_SHA,'Historical manifest, never bridge manifest')
            need(inventory(root/'source')==parent['sources'],'Exact historical source tree')
            bound_manifest=ident(raw(root/'initializer-manifest.json'));bound_receipt=OLD_RECEIPT_SHA
        else:
            need(re.fullmatch('[0-9a-f]{64}',receipt_sha or ''),'Explicit compile receipt identity')
            adapter=module('bridge_pinned_compile_adapter',ADAPTER,ADAPTER_SHA)
            c,ack=adapter.dependencies();prepared=adapter.prepared(c,Path(compile_root));_,retrieved=ack.verify(Path(compile_root))
            need(retrieved['receipt_sha256']==receipt_sha,'Exact requested compile receipt')
            root=Path(compile_root)/'retrieval-v1/retrieved';cm=candidate_join(root/'source',parent)
            need(raw(root/'candidate-manifest.json')==raw(CANDIDATE/'manifest.json'),'Exact retrieved candidate manifest')
            package=read(root/'package-manifest.json');op=read(root/'operation.json');process=read(root/'logs/compile.status.json')
            need(package==prepared['manifest'] and package['candidate_manifest_sha256']==CANDIDATE_SHA,'Prepared package candidate join')
            need(retrieved['operation_returncode']==0 and op['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY' and
                 op['compile_invocations']==1 and op['runtime_sessions_requested']==0,'One successful compile, no runtime')
            need(process['status']=='PASS_COMMAND' and process['returncode']==0 and process['known_terminated'] is True,
                 'Successful known-terminated compiler')
            for flag in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded'):
                need(process[flag] is False,'No compiler failure flag '+flag)
            for flag in ('monitor_error','termination','spawn_error'):
                need(process[flag] is None,'No compiler failure '+flag)
            need(process['descendants_after_leader_exit']==[],'No residual compiler descendants')
            need(not (root/'logs/runtime.status.json').exists(),'No runtime status')
            need(read(root/'compiled-inventory.json')=={'build/'+n:v for n,v in inventory(root/'build').items()},'Exact entire compiled inventory')
            bound_manifest=ident(raw(root/'candidate-manifest.json'));bound_receipt=receipt_sha
        storage,mem,plan,headroom=inspect(root/'build',root/'source',parent,init,memory)
        need(mem==read(root/'memory.json'),'Exact remote memory replay')
        if historical:
            need(storage==read(root/'initialized-memory.json'),'Exact historical matrix replay')
        else:
            need(headroom==read(root/'load-headroom.json'),'Exact all-image load-headroom replay')
            need(op['static_memory_end']==mem['max_low_memory_end'] and op['max_low_load_end']==headroom['max_low_load_end'],'Compile outcome memory join')
        for name,value in [('matrix-replay.json',storage),('memory-replay.json',mem),('source-plan-replay.json',plan),('load-headroom-replay.json',headroom)]:
            write(output/name,value)
        result.update(status='PASS_HISTORICAL_SDK_BUILD_STRUCTURAL_REGRESSION_ONLY' if historical else 'PASS_SDK_BRIDGE_COMPILED_MATRIX_AND_SOURCE_PLAN_ONLY',
            historical_regression=historical,new_bridge_build_qualified=not historical,
            candidate_manifest=bound_manifest,compile_receipt_sha256=bound_receipt,
            producer=ident(raw(Path(__file__))),initializer_inspector=ident(raw(INIT)),memory_inspector=ident(raw(MEM)),
            matrix_input_check=matrix_check,compute_images=1000,matrix_objects=9000,
            matrix_bytes_checked=storage['matrix_bytes_checked'],logical_elements_checked=storage['logical_elements_checked'],
            static_memory_end=mem['max_low_memory_end'],max_low_load_end=headroom['max_low_load_end'],
            source_plan_owners=1000,direct_compiled_transpose_initializer_proof=False,
            local_evidence={p.name:ident(raw(p)) for p in output.iterdir() if p.is_file()},
            actual_ack_required_separately=True,
            limitations=['Nine-array payloads prove logical-owner attribution, not actual loaded PE placement.',
                'Transpose Params/constants are authenticated and replayed at source level; direct compiled-constant proof is absent.',
                'Actual all-owner runtime inputs, transpose histories, lifecycle and numerical outputs remain mandatory.',
                'Static extent and PT_LOAD reserve do not establish dynamic stack, routing, liveness or full-solver fit.',
                'Historical regression never qualifies the new bridge build.'])
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-start
    write(output/'result.json',result)
    print(json.dumps({k:result.get(k) for k in ('status','error','compute_images','matrix_objects','static_memory_end','wall_seconds')},indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--compile-root',type=Path);p.add_argument('--receipt-sha256')
    p.add_argument('--historical-regression',action='store_true')
    a=p.parse_args();raise SystemExit(run(a.output,a.compile_root,a.receipt_sha256,a.historical_regression))
