"""Local all35 initialized-image audit. Never compiles, launches, or edits ELF.

Reuse the authenticated nine-object ELF byte parser with an explicit private
CHO105 matrix ABI. Do not call its legacy manifest/build/1000-owner functions.
Its old physical-coordinate inference is discarded; no placement is certified.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
INIT=ROOT/'continuation_research_20260912/full3000_operator_v1/permutation_storage_v1/elf_initializers.py'
INIT_SHA='6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4'
MEM=ROOT/'continuation_research_20260923/compensated_arithmetic_probe_v1/attempt-v1/retrieved/elf_gate.py'
MEM_SHA='49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
CANDIDATE=ROOT/'continuation_research_20260928/cho105_resident_v1/candidate-v1'
MANIFEST_SHA='d095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e'
MATRIX={'mat_vals_buf':(294,'f4'),'mat_rows_buf':(294,'u2'),
        'mat_col_idx_buf':(21,'u2'),'mat_col_loc_buf':(21,'u2'),
        'mat_col_len_buf':(21,'u2'),'y_rows_init_buf':(15,'u2'),
        'local_nnz':(1,'u2'),'local_nnz_cols':(1,'u2'),'local_nnz_rows':(1,'u2')}
PARAMS=dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,
            max_local_nnz_cols=21,max_local_nnz_rows=15,local_vec_sz=3,
            local_out_vec_sz=3,y_pad_start_row_idx=15)


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def raw(path):
    need(path.is_file() and not path.is_symlink(),'Regular file '+str(path))
    before=path.stat();data=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable read')
    return data


def inventory(folder):
    need(folder.is_dir() and not folder.is_symlink(),'Regular tree')
    result={}
    for path in folder.rglob('*'):
        need(not path.is_symlink(),'No symlink in tree')
        if path.is_file():result[path.relative_to(folder).as_posix()]=ident(raw(path))
    return result


def dependency(name,path,pin):
    data=raw(path);need(ident(data)['sha256']==pin,'Authenticated parser '+name)
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module


def parser():
    module=dependency('cho105_private_initialized_objects',INIT,INIT_SHA)
    # This is an explicit ABI parameter to the byte parser, in an isolated module.
    # No old source/manifest/geometry acceptance functions are called.
    module.MATRIX=dict(MATRIX)
    return module


def inspect_one(data,name,initializer,memory):
    parsed=initializer.initialized_objects(data)
    parsed.pop('candidate_fabric_coordinates')  # legacy %47 inference is unused
    mem=memory.inspect_elf(data,name,require_compute_text=True)
    h=struct.unpack_from('<HHIQQQIHHHHHH',data,16);ends=[]
    for i in range(h[9]):
        row=struct.unpack_from('<IIQQQQQQ',data,h[4]+h[8]*i)
        if row[0]==1 and row[3]<49152:ends.append(row[3]+row[6])
    need(ends and max(ends)<=48128 and mem['low_memory_end']<=48128,'1024-byte static reserve')
    return parsed,mem,max(ends)


def audit(build,source,output):
    began=time.perf_counter();build=build.resolve();source=source.resolve();output=output.resolve()
    need(output.parent==HERE.resolve() and not output.exists(),'Fresh direct local review output')
    mraw=raw(CANDIDATE/'manifest.json');need(ident(mraw)['sha256']==MANIFEST_SHA,'Frozen candidate')
    m=json.loads(mraw);need(m['compiler_params']==PARAMS and m['abi']==29,'Exact geometry')
    source_before=inventory(source);build_before=inventory(build)
    need(source_before==m['sources']==inventory(CANDIDATE/'source'),'Actual retrieved source equals all44 frozen sources')
    need(not any('simfab_traces' in n or n.endswith('sim.log') for n in build_before),'No simulator outputs in compile tree')
    params=json.loads(raw(build/'out.json'))['params']
    memory=dependency('cho105_private_memory',MEM,MEM_SHA);memory.check_params(params,PARAMS)
    initializer=parser()
    paths=sorted((build/'bin').glob('*.elf'))
    need(len(paths)==35 and set(p.relative_to(build).as_posix() for p in paths)==
         {n for n in build_before if n.endswith('.elf')},'Exactly35 stored compute ELFs and no extra images')
    tiles=m['tiles'];need(len(tiles)==35,'All35 expected owners')
    import numpy as np
    with np.load(CANDIDATE/'matrix-arrays.npz',allow_pickle=False) as z:
        arrays={n:z[n].copy() for n in MATRIX}
    need(ident(raw(CANDIDATE/'matrix-arrays.npz'))==m['artifacts']['matrix-arrays.npz'],'Packed matrix identity')
    expected={}
    for owner,tile in enumerate(tiles):
        need(tile['owner']==owner,'Fixed tile order');y,x=divmod(owner,5);aggregate=hashlib.sha256()
        for name,(extent,kind) in MATRIX.items():
            a=arrays[name];need(a.shape==(7,5,extent) and a.dtype==np.dtype('<'+kind),'Explicit CHO105 native ABI')
            b=a[y,x].tobytes();need(ident(b)==tile['arrays'][name],'All authored array identities')
            aggregate.update(b)
        digest=aggregate.hexdigest();need(digest not in expected,'Unique owner payload')
        expected[digest]=tile
    records=[];seen=set();total_objects=0;matrix_bytes=0
    for path in paths:
        data=raw(path);name=path.relative_to(build).as_posix()
        parsed,mem,loadend=inspect_one(data,name,initializer,memory)
        tile=expected.get(parsed['payload_sha256'])
        need(tile is not None and tile['owner'] not in seen,'One distinct expected full matrix payload per image')
        owner=tile['owner'];seen.add(owner)
        for field,item in parsed['objects'].items():
            need({k:item[k] for k in ('bytes','sha256')}==tile['arrays'][field],'All actual initialized bytes '+field)
            total_objects+=1;matrix_bytes+=item['bytes']
        records.append(dict(file=name,**ident(data),owner=owner,authored_x=owner%5,authored_y=owner//5,
                            payload_sha256=parsed['payload_sha256'],objects=parsed['objects'],
                            load_destination_tokens=parsed['load_destination_tokens'],
                            low_memory_end=mem['low_memory_end'],low_load_end=loadend))
    need(seen==set(range(35)) and total_objects==315 and matrix_bytes==35*1926,'Complete35/315/67410 coverage')
    # In-memory negative controls on one ACTUAL image. Never write modified ELF.
    first=raw(paths[0]);parsed=initializer.initialized_objects(first)
    altered=bytearray(first);at=parsed['objects']['mat_vals_buf']['file_offset'];altered[at]^=1
    need(initializer.initialized_objects(bytes(altered))['payload_sha256'] not in expected,'Changed coefficient rejected')
    wrong=parser();wrong.MATRIX['mat_vals_buf']=(295,'f4')
    try:wrong.initialized_objects(first)
    except ValueError as exc:need('object size' in str(exc),'Wrong ABI rejected at exact extent')
    else:raise ValueError('Wrong object extent accepted')
    review_path=HERE/'source-review-v1.json';review=json.loads(raw(review_path))
    need(review['status']=='PASS_INDEPENDENT_ABI29_SOURCE_COMPILE_ONLY_REVIEW' and review['candidate_manifest_sha256']==MANIFEST_SHA,'Independent source-plan join')
    need(source_before==inventory(source) and build_before==inventory(build),'Source/build unchanged across all-image audit')
    result=dict(status='PASS_LOCAL_CHO105_ALL35_INITIALIZED_ELF_STATIC_AUDIT',abi=29,
                source_manifest_sha256=MANIFEST_SHA,source_review_sha256=ident(raw(review_path))['sha256'],
                stored_compute_images=35,initialized_matrix_objects=315,matrix_bytes_checked=matrix_bytes,
                all_initializers_verified=True,all_transpose_plans_verified=True,
                transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',
                max_low_memory_end=max(r['low_memory_end'] for r in records),
                max_low_load_end=max(r['low_load_end'] for r in records),static_reserve_bytes=1024,
                source_inventory=source_before,build_inventory=build_before,images=records,
                parser_dependencies={'initialized_objects':dict(path=str(INIT),sha256=INIT_SHA),
                                     'memory':dict(path=str(MEM),sha256=MEM_SHA)},
                parser_adaptation='Private nine-object MATRIX ABI only; legacy manifest/build functions unused; old coordinate inference discarded',
                negative_controls=['actual coefficient byte flip rejected','wrong object extent rejected'],
                runtime_admitted=False,compile_receipt_ack_join_required=True,
                runtime_placement_verified=False,full_runtime_matrix_persistence_verified=False,
                dynamic_stack_safety_proven=False,compiled_scalar_arithmetic_qualified=False,
                physical_hardware_execution=False,script_sha256=ident(raw(Path(__file__)))['sha256'],
                wall_seconds=time.perf_counter()-began)
    output.mkdir()
    with (output/'result.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('images','source_inventory','build_inventory','parser_dependencies')}))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('build','source','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();audit(a.build,a.source,a.output)
