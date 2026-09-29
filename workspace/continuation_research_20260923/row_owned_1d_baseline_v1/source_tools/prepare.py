"""No-clobber complete-row CSR source generation; no compilation or execution."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sys
sys.dont_write_bytecode=True
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
H_PATH=CPU/'inputs/h32_csr.npz'
H_SHA='762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
PERM=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/permutation.npz'
PERM_SHA='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'
SDK=ROOT/'continuation_research_20260923/compensated_repeat_v1/source_tools/candidate-v1/source'
SDK_PINS={'third_party/cerebras_allreduce/pe.csl':'9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
    'third_party/cerebras_allreduce/layout.csl':'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}
N,W,H,CAP=3000,40,25,1310
ABI={'csr_values':(CAP,'f4'),'csr_columns':(CAP,'u2'),'csr_rowptr':(4,'u4'),
    'input_bits':(3,'u4'),'output_bits':(3,'u4'),'global_q':(N,'f4'),'run_config':(2,'u4'),
    'status':(16,'u4'),'time_words':(6,'u2'),'precheck_result':(3,'f4'),'ready_result':(3,'f4'),'done_result':(3,'f4')}

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular source '+str(path));return path.read_bytes()
def write(path,raw):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
def write_json(path,value):write(path,(json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
def regular(values):
    need(values.dtype==np.dtype('f4'),'Represented FP32 coefficients')
    words=values.view('u4');mag=words&np.uint32(0x7fffffff)
    need(np.all((words&np.uint32(0x7f800000))!=np.uint32(0x7f800000))
        and np.all((mag==0)|(mag>=np.uint32(0x00800000))),'Finite normal/zero coefficients')

def pack(h,cap):
    need(h.format=='csr' and h.shape[0]==h.shape[1] and h.shape[0]%3==0 and h.shape[0]<65536,'Three complete rows per owner')
    need(h.has_sorted_indices and h.has_canonical_format,'Canonical sorted CSR');regular(h.data)
    owners=h.shape[0]//3
    values=np.zeros((owners,cap),dtype='<f4');columns=np.zeros((owners,cap),dtype='<u2');rowptr=np.zeros((owners,4),dtype='<u4')
    for owner in range(owners):
        first=3*owner;begin=int(h.indptr[first]);end=int(h.indptr[first+3]);count=end-begin
        need(0<=count<=cap,'Frozen per-owner capacity')
        values[owner,:count]=h.data[begin:end];columns[owner,:count]=h.indices[begin:end]
        rowptr[owner]=h.indptr[first:first+4]-begin
    return dict(csr_values=values,csr_columns=columns,csr_rowptr=rowptr)

def decode(arrays,n):
    values,cols,ptr=(arrays[k] for k in ('csr_values','csr_columns','csr_rowptr'))
    need(values.dtype==np.dtype('<f4') and cols.dtype==np.dtype('<u2') and ptr.dtype==np.dtype('<u4'),'Exact payload dtypes')
    need(values.shape==cols.shape and ptr.shape==(n//3,4) and values.shape[0]==n//3,'Payload shapes')
    data=[];indices=[];indptr=[0];cap=values.shape[1]
    for owner in range(n//3):
        need(ptr[owner,0]==0 and np.all(ptr[owner,1:]>=ptr[owner,:-1]) and int(ptr[owner,-1])<=cap,'Valid complete-row offsets')
        end=int(ptr[owner,-1])
        need(np.all(values[owner,end:].view('u4')==0) and np.all(cols[owner,end:]==0),'Zero inactive padding')
        for row in range(3):
            a,b=map(int,ptr[owner,row:row+2]);c=cols[owner,a:b].astype('i4')
            need(np.all(c<n) and np.all(c[1:]>c[:-1]),'Complete canonical row columns')
            data.extend(values[owner,a:b].tolist());indices.extend(c.tolist());indptr.append(len(data))
    return sparse.csr_matrix((np.asarray(data,dtype='<f4'),np.asarray(indices,dtype='i4'),np.asarray(indptr,dtype='i4')),shape=(n,n))

def same_matrix(left,right):
    need(left.shape==right.shape and np.array_equal(left.indptr,right.indptr)
        and np.array_equal(left.indices,right.indices) and np.array_equal(left.data.view('u4'),right.data.view('u4')),'Every coefficient bit and coordinate roundtrip')

def render_array(name,values):
    kind={'f':'f32','u':'u'+str(values.dtype.itemsize*8)}[values.dtype.kind]
    if values.dtype.kind=='f':terms=[f'@bitcast(f32, @as(u32, 0x{int(v):08x}))' for v in values.view('u4')]
    else:terms=[str(int(v)) for v in values]
    lines=['    '+', '.join(terms[i:i+12])+',' for i in range(0,len(terms),12)]
    return f'const {name} = [{len(values)}]{kind}{{\n'+'\n'.join(lines)+'\n};\n'

def render_tile(owner,arrays):
    return ('// Exact complete CSR rows '+str(3*owner)+'..'+str(3*owner+2)+'.\n'+
        ''.join(render_array(name,values[owner]) for name,values in arrays.items())).encode()

def parse_tile(raw):
    result={}
    for name,length,kind,body in re.findall(r'const (csr_\w+) = \[(\d+)\](f32|u16|u32)\{(.*?)\};',raw.decode(),re.S):
        need(name not in result,'Unique initialized array')
        if kind=='f32':a=np.asarray([int(x,16) for x in re.findall(r'0x([0-9a-f]{8})',body)],dtype='<u4').view('<f4')
        else:a=np.asarray([int(x) for x in re.findall(r'\d+',body)],dtype='<u2' if kind=='u16' else '<u4')
        need(len(a)==int(length),'Exact initialized element count');result[name]=a
    need(set(result)=={'csr_values','csr_columns','csr_rowptr'},'All three initialized arrays')
    return result

def layout():
    header='''// Fixed40x25 complete-row baseline with unchanged SDK-derived allreduce.
param pcols: u16;
param prows: u16;
param nrows: u32;
param ncols: u32;
param max_row_group_nnz: u16;
const memcpy = @import_module("<memcpy/get_params>", .{ .width = pcols, .height = prows });
const reduce = @import_module("third_party/cerebras_allreduce/layout.csl", .{
    .colors = [1]color{@get_color(7)},
    .entrypoints = [4]local_task_id{@get_local_task_id(8), @get_local_task_id(9), @get_local_task_id(22), @get_local_task_id(23)},
    .width = @as(i16, pcols), .height = @as(i16, prows),
});
layout {
    @comptime_assert(pcols == 40 and prows == 25 and nrows == 3000 and ncols == 3000 and max_row_group_nnz == 1310);
    @set_rectangle(pcols, prows);
'''
    lines=[header]
    for owner in range(1000):
        x,y=owner%40,owner//40
        lines.append(f'    @set_tile_code({x}, {y}, "kernel.csl", .{{ .memcpyParams = memcpy.get_params({x}), .reduceParams = reduce.get_params({x}, {y}), .px = @as(u16, {x}), .py = @as(u16, {y}), .initialization_module = "matrix/pe_{owner:04d}.csl" }});\n')
    for name,(extent,kind) in ABI.items():
        csl={'f4':'f32','u2':'u16','u4':'u32'}[kind]
        lines.append(f'    @export_name("{name}", [*]{csl}, true);\n')
    lines.append('    @export_name("start", fn()void);\n}\n')
    return ''.join(lines).encode()

def frozen_inputs():
    hraw=read(H_PATH);praw=read(PERM)
    need(ident(hraw)['sha256']==H_SHA and ident(praw)['sha256']==PERM_SHA,'Exact frozen matrix and seed0 permutation')
    h=sparse.load_npz(io.BytesIO(hraw));need(h.shape==(N,N) and h.nnz==1259670,'Exact frame997 dimensions')
    with np.load(io.BytesIO(praw),allow_pickle=False) as z:
        need(set(z.files)=={'new_to_old','old_to_new'},'Closed permutation archive')
        p=z['new_to_old'].copy();inverse=z['old_to_new'].copy()
    need(p.shape==inverse.shape==(N,) and np.array_equal(np.sort(p),np.arange(N))
        and np.array_equal(inverse[p],np.arange(N)),'Bijection and exact inverse')
    permuted=h[p,:][:,p].tocsr();permuted.sort_indices()
    arrays=pack(permuted,CAP);decoded=decode(arrays,N);same_matrix(decoded,permuted)
    back=decoded[inverse,:][:,inverse].tocsr();back.sort_indices();same_matrix(back,h)
    need(int(arrays['csr_rowptr'][:,-1].max())==CAP,'Frozen maximum three-row occupancy1310')
    return h,permuted,arrays,dict(matrix=ident(hraw),permutation=ident(praw))

def generate(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Fresh direct source-only namespace')
    tests=read(HERE/'tests-v1/result.json');test=json.loads(tests)
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Tiny offline tests passed before full generation')
    h,permuted,arrays,input_ids=frozen_inputs()
    sources={'kernel.csl':read(HERE/'kernel.csl'),'layout.csl':layout()}
    for name,pin in SDK_PINS.items():
        raw=read(SDK/name);need(ident(raw)['sha256']==pin,'Unchanged collective source');sources[name]=raw
    tiles=[]
    for owner in range(1000):
        name=f'matrix/pe_{owner:04d}.csl';raw=render_tile(owner,arrays);parsed=parse_tile(raw)
        for symbol,value in parsed.items():need(value.tobytes()==arrays[symbol][owner].tobytes(),'Rendered initializer bits '+symbol)
        sources[name]=raw;meta={}
        for symbol,a in parsed.items():
            meta[symbol]=dict(extent=len(a),dtype=a.dtype.str[1:],**ident(a.tobytes()),all_zero=not bool(np.any(a.view('u1'))))
        payload=b''.join(parsed[name].tobytes() for name in arrays)
        tiles.append(dict(owner=owner,x=owner%40,y=owner//40,module=name,rows=[3*owner,3*owner+1,3*owner+2],
            nnz=int(arrays['csr_rowptr'][owner,-1]),payload_sha256=ident(payload)['sha256'],arrays=meta))
    output.mkdir(exist_ok=False)
    for name,raw in sources.items():write(output/'source'/name,raw)
    with (output/'matrix-arrays.npz').open('xb') as f:np.savez_compressed(f,**arrays)
    initializer=dict(schema='row-owned-csr-initializers-v1',status='PASS_SOURCE_INITIALIZERS_ONLY',n=N,nnz=h.nnz,
        width=W,height=H,tile_count=1000,matrix_symbol_order=list(arrays),tiles=tiles,
        logical_elements_checked=2624000,matrix_bytes_checked=7876000,
        source_matrix_sha256=H_SHA,permutation_sha256=PERM_SHA,source_inputs=input_ids,
        array_archive=ident(read(output/'matrix-arrays.npz')),all_active_bits_and_original_coordinates_exact=True,
        all_inactive_padding_bits_zero=True,ELF_initializer_verification_complete=False)
    write_json(output/'initializer-manifest.json',initializer)
    sources_manifest={name:ident(raw) for name,raw in sources.items()}
    abi={name:dict(extent=e,dtype=kind,bytes=e*np.dtype(kind).itemsize) for name,(e,kind) in ABI.items()}
    record=dict(schema='row-owned1d-replicated-vector-source-v1',status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
        geometry=dict(width=W,height=H,n=N,owners=1000,rows_per_owner=3),parameters=dict(pcols=W,prows=H,nrows=N,ncols=N,max_row_group_nnz=CAP),
        sources=sources_manifest,source_file_count=len(sources_manifest),sdk_source_pins=SDK_PINS,
        source_inputs=input_ids,source_matrix_sha256=H_SHA,permutation_sha256=PERM_SHA,
        initializer_manifest=ident(read(output/'initializer-manifest.json')),matrix_array_archive=ident(read(output/'matrix-arrays.npz')),
        generator=ident(read(Path(__file__))),kernel_template=ident(read(HERE/'kernel.csl')),
        pre_generation_tests=ident(tests),abi=abi,arithmetic='Per complete CSR row: separately rounded FP32 products and scalar Neumaier; increasing permuted column order',
        ordinary_mode=0,epoch=1,external_starts_max=1,matrix_h2d_operations=0,
        gather='In-place SDK SUM-allreduce of3000FP32 words, one unique owner per lane; signed zero canonicalized to+0',
        source_payload_floor_bytes=19876,exported_array_bytes=sum(v['bytes'] for v in abi.values()),
        footprint_exclusions=['unexported state','collective descriptors/state','memcpy/runtime','code/constants','alignment','stack/peak','1024-byte reserve'],
        fit_proven=False,native_execution=False,numerical_product_qualified=False,performance_claimed=False,novel_algorithm_claimed=False,
        timing_scope='PRECHECK excluded; clock begins before READY broadcast, includes zero-fill/gather/CSR/validation, ends before DONE broadcast; final callback excluded')
    write_json(output/'manifest.json',record)
    print(json.dumps({k:record[k] for k in ('status','source_file_count','source_payload_floor_bytes','exported_array_bytes','fit_proven')},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    generate(parser.parse_args().output)
