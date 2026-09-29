"""Frozen frame997 geometric operator fixture and LOCAL-ONLY Neumaier oracle.

No SDK import, compiler, network operation, or native execution. The runtime
input archive contains exactly two owned vectors and a run configuration.
"""
import os
for _name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_name] = '1'
import argparse
import hashlib
import io
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'continuation_research_20260923/row_owned_1d_baseline_v1'
CHECKPOINT = ROOT / 'continuation_research_20260923/parallel_checkpoint_screen_v1/numerics/fixture-v1'
N, W, H, OWNERS, CAP = 3000, 40, 25, 1000, 1327
PINS = {
    'matrix': (Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1/inputs/h32_csr.npz'), '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
    'old_permutation': (ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/permutation.npz', '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'),
    'tables': (BASE/'mapping_bitset_screen_v1/result-v1/geometric_rcb/tables.npz', 'eadc108f3b4602dcdd3481dea2a11537eab91246bd630e61acd55b0fb7530541'),
    'mapping_result': (BASE/'mapping_bitset_screen_v1/result-v1/result.json', 'a8b47831410b069fd7f40f4758c884e83fe2543e230e050791739cd8edee490d'),
    'mapping_audit': (BASE/'mapping_bitset_screen_v1/saved-audit-v1.json', '454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9'),
    'checkpoint': (CHECKPOINT/'native-inputs.npz', '96eb21d4a629737b18de104b339ade6f3b5be8739832bfbde7a7f84c4f63f5df'),
    'checkpoint_manifest': (CHECKPOINT/'native-manifest.json', '1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4'),
}

def need(ok, message):
    if not bool(ok):
        raise ValueError(message)

def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())

def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular input')
    before = path.stat()
    need(before.st_size <= 64*1024**2, 'Bounded input')
    raw = path.read_bytes()
    after = path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns), 'Stable input')
    return raw

def archive(raw):
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        return {name:z[name].copy() for name in z.files}

def write_json(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')

def write_npz(path, values):
    with Path(path).open('xb') as stream:
        np.savez_compressed(stream, **values)
    return identity(read(path))

def regular(words):
    words = np.asarray(words, dtype='<u4')
    mag = words & np.uint32(0x7fffffff)
    need(np.all((words & np.uint32(0x7f800000)) != np.uint32(0x7f800000)) and
         np.all((mag==0)|(mag>=np.uint32(0x00800000))), 'Finite normal or zero words')

def decoded_masks(words):
    need(words.dtype==np.dtype('<u4') and words.shape[-1]==4, 'Mask ABI')
    out=np.unpackbits(words.view('u1'), axis=-1, bitorder='little').astype(bool)
    need(not out[...,120:].any(), 'Unused mask tail')
    return out[...,:120]

def group_maps(local, far, prefix, owner):
    """Scalar membership reference independent of the prior run encoder."""
    y=owner//W
    def bit(words,sy,j): return (int(words[sy,j//32])>>(j%32))&1
    groups=[[] for _ in range(53)]
    rank=int(prefix[y])
    for j in range(120):
        if bit(local,y,j): groups[0].append((j,rank)); rank+=1
    for group,band in ((1,y),(2,25)):
        at=0
        for j in range(120):
            if bit(far,band,j): groups[group].append((j,at)); at+=1
    for sy in range(25):
        if sy==y: continue
        at=0; rank=int(prefix[sy]); forward=0
        for j in range(120):
            keep,send=bit(local,sy,j),bit(far,sy,j)
            if keep or send:
                if keep: groups[3+sy].append((at,rank))
                if send: groups[28+sy].append((at,forward)); forward+=1
                at+=1
            if keep: rank+=1
    return groups

def encode_group(pairs):
    out=[]
    for src,dst in pairs:
        if out and out[-1][0]+out[-1][2]==src and out[-1][1]+out[-1][2]==dst:
            out[-1][2]+=1
        else:
            out.append([src,dst,1])
    expanded=[(s+j,d+j) for s,d,n in out for j in range(n)]
    need(expanded==pairs, 'Exact contiguous descriptor expansion')
    return out

def neumaier(h, q_bits):
    """Vectorize over rows only; retain the exact increasing-column term order.

    Every multiplication, addition and subtraction explicitly rounds to f32.
    No BLAS, sparse dot, tree reduction, fused multiply/add, or fastmath.
    """
    q_bits=q_bits.copy()
    q_bits[(q_bits&np.uint32(0x7fffffff))==0]=0
    q=q_bits.view('<f4')
    lengths=np.diff(h.indptr)
    sums=np.zeros(N,dtype='<f4'); corrections=sums.copy()
    with np.errstate(over='raise',invalid='raise',under='ignore'):
        for term in range(int(lengths.max())):
            rows=np.flatnonzero(lengths>term)
            positions=h.indptr[rows]+term
            product=np.multiply(h.data[positions],q[h.indices[positions]],dtype=np.float32)
            prior=sums[rows]
            updated=np.add(prior,product,dtype=np.float32)
            left=np.abs(prior)>=np.abs(product)
            delta=np.empty_like(product)
            delta[left]=np.add(np.subtract(prior[left],updated[left],dtype=np.float32),product[left],dtype=np.float32)
            delta[~left]=np.add(np.subtract(product[~left],updated[~left],dtype=np.float32),prior[~left],dtype=np.float32)
            correction=np.add(corrections[rows],delta,dtype=np.float32)
            for value in (product,updated,delta,correction): regular(value.view('<u4'))
            sums[rows]=updated;corrections[rows]=correction
        output=np.add(sums,corrections,dtype=np.float32)
    regular(output.view('<u4'))
    return output.view('<u4')

def build(output):
    started=time.monotonic()
    output=Path(output).resolve()
    need(output.parent==HERE and not output.exists(), 'Fresh direct output')
    raws={name:read(path) for name,(path,_) in PINS.items()}
    for name,(_,sha) in PINS.items(): need(identity(raws[name])['sha256']==sha,'Pinned '+name)
    saved=json.loads(raws['mapping_result']); audit=json.loads(raws['mapping_audit'])
    need(saved['status']=='PASS_FIXED_MAPPING_BITSET_HOST_SCREEN_ONLY' and
         audit['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT','Prior mapping qualification')
    case=next(v for v in saved['cases'] if v['name']=='geometric_rcb')
    need(case['tables']==identity(raws['tables']) and case['CAP']==CAP,'Mapping archive/CAP join')
    tables=archive(raws['tables'])
    for name,pin in case['array_identities'].items():
        a=tables[name]
        need(str(a.dtype)==pin['dtype'] and list(a.shape)==pin['shape'] and
             identity(a.tobytes())['sha256']==pin['sha256'],'Saved array '+name)
    p=tables['permutation_new_to_old'];inv=tables['permutation_old_to_new']
    need(np.array_equal(np.sort(p),np.arange(N)) and np.array_equal(inv[p],np.arange(N)),'Geometric bijection')
    original=sparse.load_npz(io.BytesIO(raws['matrix']))
    need(original.shape==(N,N) and original.nnz==1259670 and original.dtype==np.dtype('<f4') and
         original.has_canonical_format and original.has_sorted_indices,'Frozen H32 matrix')
    h=original[p,:][:,p].tocsr();h.sort_indices()
    back=h[inv,:][:,inv].tocsr();back.sort_indices()
    for key in ('indptr','indices','data'):
        need(getattr(back,key).tobytes()==getattr(original,key).tobytes(),'All coordinate/coefficient round-trip '+key)
    local=decoded_masks(tables['local_masks']);far=decoded_masks(tables['farther_masks'])
    prefix=tables['local_rank_prefix']
    need(np.array_equal(np.diff(prefix.astype('i4'),axis=1),local.sum(axis=2)),'Compact ranks')
    values=np.zeros((OWNERS,CAP),dtype='<f4');global_cols=np.zeros((OWNERS,CAP),dtype='<u2')
    compact_cols=global_cols.copy();rowptr=np.zeros((OWNERS,4),dtype='<u4')
    compact_global=np.full((OWNERS,int(prefix[:,-1].max())),65535,dtype='<u2')
    descriptors=[];offsets=[];bases=[0]
    for owner in range(OWNERS):
        begin,end=map(int,(h.indptr[3*owner],h.indptr[3*owner+3]));nnz=end-begin
        need(nnz<=CAP,'All-owner matrix capacity')
        gids=np.flatnonzero(local[owner].reshape(-1))
        need(len(gids)==int(prefix[owner,-1]),'Compact extent')
        compact_global[owner,:len(gids)]=gids
        expected=np.unique(h.indices[begin:end])
        need(np.array_equal(gids,expected),'Exact local CSR demand, no hidden columns')
        cols=h.indices[begin:end];slots=np.searchsorted(gids,cols)
        need(np.array_equal(gids[slots],cols),'Every compact column maps to same global column')
        values[owner,:nnz]=h.data[begin:end];global_cols[owner,:nnz]=cols;compact_cols[owner,:nnz]=slots
        rowptr[owner]=h.indptr[3*owner:3*owner+4]-begin
        groups=group_maps(tables['local_masks'][owner],tables['farther_masks'][owner],prefix[owner],owner)
        runs=[encode_group(v) for v in groups];off=np.r_[0,np.cumsum([len(v) for v in runs])].astype('<u2')
        program=np.asarray([r for group in runs for r in group],dtype='<u2').reshape(-1,3)
        descriptors.append(program);offsets.append(off);bases.append(bases[-1]+len(program))
    need(int(rowptr[:,-1].sum())==h.nnz and int(rowptr[:,-1].max())==CAP,'Complete coefficient denominator')
    checkpoint=archive(raws['checkpoint']);cm=json.loads(raws['checkpoint_manifest'])
    need(set(checkpoint)=={'q48','q54','q55'} and cm['coordinate_order']=='permuted' and
         cm['numerical_outputs_in_archive'] is False,'Checkpoint scope')
    old=archive(raws['old_permutation']);oldp=old['new_to_old'];oldinv=old['old_to_new']
    need(np.array_equal(oldinv[oldp],np.arange(N)),'Original checkpoint permutation')
    vectors=[]
    for key in ('q55','q48'):
        a=checkpoint[key]
        need(a.dtype==np.dtype('<u4') and a.shape==(N,) and
             identity(a.tobytes())['sha256']==cm['vector_bits_sha256'][key],'Original checkpoint word hash')
        regular(a)
        remapped=a[oldinv[p]].copy()
        need(np.array_equal(remapped[inv][oldp],a),'Checkpoint remapping round-trip')
        vectors.append(remapped)
    q=np.stack(vectors)
    need(np.any(q[0]!=q[1]),'Two genuinely changing vectors')
    q_bits=np.stack([v.reshape(OWNERS,3) for v in q],axis=1).reshape(OWNERS,6)
    matrix=dict(csr_values=values,csr_columns_global=global_cols,csr_columns_compact=compact_cols,
        csr_rowptr=rowptr,compact_global_columns=compact_global,compact_slots=prefix[:,-1].astype('<u4'),
        descriptors=np.concatenate(descriptors),descriptor_offsets=np.stack(offsets),
        owner_descriptor_base=np.asarray(bases,dtype='<u4'),
        permutation_new_to_old=p,permutation_old_to_new=inv,
        **{key:tables[key] for key in ('local_masks','farther_masks','local_rank_prefix','incoming_counts','outgoing_counts')})
    configs=np.zeros((H,W,2),dtype='<u4');configs[:,:,0]=1
    inputs=dict(input_bits=q_bits.reshape(H,W,6),run_config=configs)
    expected=np.stack([neumaier(h,v).reshape(OWNERS,3) for v in q],axis=1).reshape(H,W,6)
    fp64=np.stack([h.astype('f8')@v.view('f4').astype('f8') for v in q])
    output.mkdir()
    artifacts={'initialization.npz':write_npz(output/'initialization.npz',matrix),
               'inputs.npz':write_npz(output/'inputs.npz',inputs),
               'oracle-LOCAL-ONLY.npz':write_npz(output/'oracle-LOCAL-ONLY.npz',dict(output_bits=expected,fp64_products=fp64))}
    manifest=dict(schema='matched-3000-two-H-geometric-fixture-v1',status='PASS_LOCAL_FIXTURE_ONLY',
        geometry=dict(n=N,width=W,height=H,owners=OWNERS,rows_per_owner=3,CAP=CAP),
        sequence=['q55','q48'],source_frame=997,mapping='frozen_geometric_rcb',
        arithmetic='Increasing remapped global-column order, separately rounded FP32 multiply/add/subtract, scalar Neumaier',
        source_inputs={name:dict(path=str(PINS[name][0]),**identity(raw)) for name,raw in raws.items()},
        generator=identity(read(__file__)),artifacts=artifacts,
        arrays={name:dict(dtype=a.dtype.str,shape=list(a.shape),**identity(a.tobytes())) for name,a in matrix.items()},
        input_arrays={name:dict(dtype=a.dtype.str,shape=list(a.shape),**identity(a.tobytes())) for name,a in inputs.items()},
        descriptor_groups=53,descriptor_offsets=54,descriptors_max=int(np.diff(bases).max()),
        descriptor_word_layout='RHS1 tight storage: own base0->0, initial0->1, scatter1->0,forward1->1; all strides1',
        output_oracle_words=6000,coefficient_terms_per_product=h.nnz,native_execution=False,
        numerical_outputs_in_runtime_inputs=False,oracle_host_only=True,compiled_fit=False,
        elapsed_seconds=time.monotonic()-started)
    for name,(path,_) in PINS.items():need(identity(read(path))==identity(raws[name]),'Inputs unchanged '+name)
    write_json(output/'manifest.json',manifest)
    print(json.dumps(dict(status=manifest['status'],manifest=identity(read(output/'manifest.json')),
        max_descriptors=manifest['descriptors_max'],max_compact_slots=int(prefix[:,-1].max()),seconds=manifest['elapsed_seconds'])))
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    build(parser.parse_args().output)
