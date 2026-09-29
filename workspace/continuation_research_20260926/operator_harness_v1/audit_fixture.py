"""Independent saved-fixture audit. Never imports or executes the producer."""
import os
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[name]='1'
import argparse
import hashlib
import io
import json
from pathlib import Path
import math
import time
import numpy as np
from scipy import sparse

def need(value,message):
    if not bool(value):raise ValueError(message)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular file')
    first=path.stat();need(first.st_size<=64*1024**2,'Bounded file');raw=path.read_bytes();last=path.stat()
    need((first.st_size,first.st_mtime_ns)==(last.st_size,last.st_mtime_ns),'Stable input');return raw
def npz(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
def rounded(value):
    out=float(np.float32(value))
    need(math.isfinite(out) and (out==0 or abs(out)>=2.0**-126),'Every scalar arithmetic intermediate regular')
    return out
def scalar_row(values,columns,q):
    total=correction=0.0
    for coefficient,column in zip(values,columns):
        product=rounded(float(coefficient)*float(q[int(column)]))
        updated=rounded(total+product)
        if abs(total)>=abs(product):delta=rounded(rounded(total-updated)+product)
        else:delta=rounded(rounded(product-updated)+total)
        correction=rounded(correction+delta);total=updated
    return np.float32(rounded(total+correction))
def audit(folder,sha):
    start=time.monotonic();folder=Path(folder)
    raw=read(folder/'manifest.json');need(ident(raw)['sha256']==sha,'Explicit frozen manifest')
    m=json.loads(raw);need(m['status']=='PASS_LOCAL_FIXTURE_ONLY' and m['sequence']==['q55','q48'],'Fixed scope')
    source={}
    for key,pin in m['source_inputs'].items():
        b=read(pin['path']);need(ident(b)=={k:pin[k] for k in ('bytes','sha256')},'Source identity '+key);source[key]=b
    blobs={}
    for name,pin in m['artifacts'].items():
        b=read(folder/name);need(ident(b)==pin,'Artifact '+name);blobs[name]=b
    a=npz(blobs['initialization.npz']);inputs=npz(blobs['inputs.npz']);oracle=npz(blobs['oracle-LOCAL-ONLY.npz'])
    need(set(inputs)=={'input_bits','run_config'} and set(oracle)=={'output_bits','fp64_products'},'Separated inputs/host oracle')
    p=a['permutation_new_to_old'];inverse=a['permutation_old_to_new'];old=npz(source['old_permutation'])
    need(np.array_equal(p[inverse],np.arange(3000)) and np.array_equal(old['new_to_old'][old['old_to_new']],np.arange(3000)),'Both bijections')
    original=sparse.load_npz(io.BytesIO(source['matrix']));qold=npz(source['checkpoint'])
    input_bits=inputs['input_bits'].reshape(1000,6)
    outputs=oracle['output_bits'].reshape(1000,6)
    need(input_bits.dtype==outputs.dtype==np.dtype('<u4'),'Word ABI')
    need(inputs['run_config'].shape==(25,40,2) and np.all(inputs['run_config']==[1,0]),'Exact run configuration')
    qs=[]
    for epoch,key in enumerate(('q55','q48')):
        expected=qold[key][old['old_to_new'][p]]
        need(np.array_equal(input_bits[:,3*epoch:3*epoch+3].ravel(),expected),'All remapped input words '+key)
        expected=expected.copy();expected[(expected&0x7fffffff)==0]=0;qs.append(expected.view('<f4'))
    terms=0;groups=0;copied_entries=0;actual=np.empty((1000,6),dtype='<u4')
    for owner in range(1000):
        ptr=a['csr_rowptr'][owner];nnz=int(ptr[-1]);values=a['csr_values'][owner];cols=a['csr_columns_global'][owner];slots=a['csr_columns_compact'][owner]
        need(ptr.dtype==np.dtype('<u4') and ptr[0]==0 and np.all(ptr[1:]>=ptr[:-1]) and nnz<=1327,'CSR offsets')
        need(np.all(values[nnz:].view('u4')==0) and np.all(cols[nnz:]==0) and np.all(slots[nnz:]==0),'Inactive padding')
        compact=a['compact_global_columns'][owner];count=int(a['compact_slots'][owner])
        need(np.all(compact[count:]==65535) and np.array_equal(compact[slots[:nnz]],cols[:nnz]),'Every compact address exact')
        local=np.unpackbits(a['local_masks'][owner].view('u1'),axis=1,bitorder='little')[:,:120].astype(bool)
        far=np.unpackbits(a['farther_masks'][owner].view('u1'),axis=1,bitorder='little')[:,:120].astype(bool)
        need(np.array_equal(np.flatnonzero(local.ravel()),compact[:count]),'Compact local mask exact')
        prefix=a['local_rank_prefix'][owner].astype('i4');need(np.array_equal(prefix,np.r_[0,np.cumsum(local.sum(axis=1))]),'All rank prefixes')
        y=owner//40
        need(np.array_equal(np.delete((local|far[:25]).sum(axis=1),y),a['incoming_counts'][owner]),'All incoming counts')
        need(np.array_equal(far.sum(axis=1),a['outgoing_counts'][owner]),'All outgoing counts')
        bases=a['owner_descriptor_base'];program=a['descriptors'][int(bases[owner]):int(bases[owner+1])];offset=a['descriptor_offsets'][owner]
        need(offset.shape==(54,) and offset[0]==0 and offset[-1]==len(program) and np.all(offset[1:]>=offset[:-1]),'53 descriptor groups')
        for group in range(53):
            run=program[int(offset[group]):int(offset[group+1])]
            pairs=np.asarray([(int(s)+i,int(d)+i) for s,d,n in run for i in range(int(n))],dtype='i4').reshape(-1,2)
            if group==0:
                ids=np.flatnonzero(local[y]);expected=np.column_stack((ids,np.arange(len(ids))+prefix[y]))
            elif group in (1,2):
                ids=np.flatnonzero(far[y if group==1 else 25]);expected=np.column_stack((ids,np.arange(len(ids))))
            else:
                sy=(group-3) if group<28 else (group-28)
                ids=np.flatnonzero(local[sy]|far[sy]) if sy!=y else np.empty(0,dtype='i4')
                mask=local[sy,ids] if group<28 else far[sy,ids]
                positions=np.flatnonzero(mask);dest=np.arange(len(positions))+(prefix[sy] if group<28 else 0)
                expected=np.column_stack((positions,dest))
            need(np.array_equal(pairs,expected),'Independent descriptor expansion');groups+=1;copied_entries+=len(pairs)
        for r in range(3):
            first,last=map(int,ptr[r:r+2]);ci=cols[first:last];data=values[first:last]
            oldrow=int(p[3*owner+r]);begin,end=map(int,original.indptr[oldrow:oldrow+2])
            mapped=inverse[original.indices[begin:end]];order=np.argsort(mapped)
            need(np.array_equal(ci,mapped[order]) and np.array_equal(data.view('u4'),original.data[begin:end][order].view('u4')),'Original CSR coefficient/coordinate exact')
            need(np.all(ci[1:]>ci[:-1]),'Increasing geometric-column arithmetic order')
            for epoch in range(2):actual[owner,3*epoch+r]=scalar_row(data,ci,qs[epoch]).view('<u4')
            terms+=len(ci)
    need(terms==1259670 and groups==53000,'Closed all-owner denominators')
    need(np.array_equal(actual,outputs),'All6000 independent scalar Neumaier output words')
    for name,pin in m['artifacts'].items():need(ident(read(folder/name))==pin,'Artifacts unchanged '+name)
    need(ident(read(folder/'manifest.json'))['sha256']==sha,'Manifest unchanged')
    return dict(status='PASS_INDEPENDENT_ALL3000_FIXTURE_AUDIT',manifest_sha256=sha,
        numerical_output_words=6000,coefficient_terms_per_product=terms,descriptor_groups=groups,
        descriptor_copy_entries=copied_entries,all_scalar_intermediates_regular=True,
        native_execution=False,compiled_fit=False,elapsed_seconds=time.monotonic()-start,
        source_identity=ident(read(__file__)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--manifest-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=audit(a.fixture,a.manifest_sha256)
    with a.output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result))
