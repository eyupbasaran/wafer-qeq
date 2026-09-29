"""Static block-storage counts only; no SpMV, solver, compiler or network."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OLD=ROOT/'continuation_research_20260912/full3000_operator_v1'
PINS={
 'matrix':(ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only/h32_csr.npz','762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
 'geometric':(HERE.parent/'operator_harness_v1/fixture-v1/initialization.npz','a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'),
 'seed':(OLD/'partition_candidate_v1/permutation.npz','0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'),
 'coordinate_oracle':(HERE.parent/'sdk_bridge_fixture_v1/fixture-v1/oracle-LOCAL-ONLY.npz','54dcdd815ffb7537ba2c7fbfdc67a2c143f3928c27c4921534787e95f71cc61e'),
 'seed_packed':(OLD/'partition_candidate_v1/input-v1/arrays.npz','9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'),
 'seed_compile_receipt':(OLD/'permutation-compile-v1/retrieved/retrieval-manifest.json','f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72')}

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def checked(path,sha):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular frozen file')
    data=path.read_bytes();need(identity(data)['sha256']==sha,'Pinned file '+str(path));return data

def permutation(p,inverse,n):
    for a in (p,inverse):
        need(a.dtype==np.dtype('<i8') and a.shape==(n,) and np.array_equal(np.sort(a),np.arange(n)),'Exact permutation ABI/bijection')
    need(np.array_equal(inverse[p],np.arange(n)),'Correct inverse')

def count_blocks(rows,cols,shape,block_rows,block_cols):
    nr,nc=shape
    need(nr%block_rows==0 and nc%block_cols==0,'Exact rectangular block partition')
    need(rows.ndim==cols.ndim==1 and len(rows)==len(cols) and rows.dtype.kind in 'iu' and cols.dtype.kind in 'iu','Coordinate ABI')
    need(np.all((rows>=0)&(rows<nr)) and np.all((cols>=0)&(cols<nc)),'Coordinate bounds')
    need(len(np.unique(rows.astype('i8')*nc+cols))==len(rows),'Unique sparse coordinates')
    height,width=nr//block_rows,nc//block_cols;nblocks=height*width
    owner=(rows//block_rows)*width+cols//block_cols
    z=np.bincount(owner,minlength=nblocks)
    row_keys=np.unique(owner*block_rows+rows%block_rows)
    col_keys=np.unique(owner*block_cols+cols%block_cols)
    r=np.bincount(row_keys//block_rows,minlength=nblocks)
    c=np.bincount(col_keys//block_cols,minlength=nblocks)
    need(int(z.sum())==len(rows),'Complete coefficient-count denominator')
    need(np.all(r<=block_rows) and np.all(c<=block_cols) and np.all(z<=r*c),'Valid occupied dimensions')
    need(np.array_equal(z==0,r==0) and np.array_equal(z==0,c==0),'Empty block agreement')
    return z.astype('<i8'),c.astype('<i8'),r.astype('<i8')

def matrix_bytes(z,c,r):
    need(all(type(v) is int and v>=0 for v in (z,c,r)),'Nonnegative integer capacities')
    return 6*z+6*c+2*r+6

def relabel(h,p,inverse):
    permutation(p,inverse,h.shape[0])
    oldrows=np.repeat(np.arange(h.shape[0],dtype='<i8'),np.diff(h.indptr))
    oldcols=h.indices.astype('<i8')
    newrows=inverse[oldrows];newcols=inverse[oldcols]
    # Reorder the actual coefficients, then recover the original coordinate and
    # bit sequence. No floating-point arithmetic or matrix-vector product.
    order=np.lexsort((newcols,newrows))
    recovered_rows=p[newrows[order]];recovered_cols=p[newcols[order]]
    back=np.lexsort((recovered_cols,recovered_rows))
    need(np.array_equal(recovered_rows[back],oldrows) and np.array_equal(recovered_cols[back],oldcols),'Every original coordinate recovered')
    need(np.array_equal(h.data.view('<u4')[order][back],h.data.view('<u4')),'Every coefficient bit recovered')
    z,c,r=count_blocks(newrows,newcols,h.shape,120,75)
    return z,c,r,dict(coefficients=h.nnz,coordinate_roundtrip_exact=True,coefficient_bits_exact=True,
        original_coefficient_sequence=identity(h.data.view('<u4').tobytes()))

def run(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Fresh local result directory')
    start=time.monotonic();raw={name:checked(*item) for name,item in PINS.items()}
    import io
    h=sparse.load_npz(io.BytesIO(raw['matrix']))
    need(h.format=='csr' and h.shape==(3000,3000) and h.dtype==np.dtype('<f4') and h.nnz==1259670 and
         h.has_sorted_indices and h.has_canonical_format,'Exact canonical H32')
    need(np.isfinite(h.data).all() and np.all(h.data!=0),'Finite explicitly nonzero coefficients')
    def selected(name,keys):
        with np.load(io.BytesIO(raw[name]),allow_pickle=False) as z:return {k:z[k].copy() for k in keys}
    geo=selected('geometric',('permutation_new_to_old','permutation_old_to_new'))
    seed=selected('seed',('new_to_old','old_to_new'))
    oracle=selected('coordinate_oracle',('geometric_new_to_old','geometric_old_to_new','seed_new_to_old','seed_old_to_new'))
    permutations={'geometric':(geo['permutation_new_to_old'],geo['permutation_old_to_new']),
                  'seed0':(seed['new_to_old'],seed['old_to_new'])}
    for name,(p,inverse) in permutations.items():
        prefix='seed' if name=='seed0' else name
        need(np.array_equal(p,oracle[prefix+'_new_to_old']) and np.array_equal(inverse,oracle[prefix+'_old_to_new']),'Independent coordinate identity '+name)
    packed=selected('seed_packed',('input_local_nnz','input_local_nnz_cols','input_local_nnz_rows'))
    report={};block_arrays={}
    for name,(p,inverse) in permutations.items():
        z,c,r,exact=relabel(h,p,inverse)
        for key,value in [('nnz',z),('occupied_columns',c),('occupied_rows',r)]:block_arrays[name+'_'+key]=value.reshape(25,40)
        if name=='seed0':
            for value,key in [(z,'input_local_nnz'),(c,'input_local_nnz_cols'),(r,'input_local_nnz_rows')]:
                need(np.array_equal(value,packed[key].reshape(1000)),'All1000 independent retained packed counts '+key)
        mz,mc,mr=map(int,(z.max(),c.max(),r.max()));b=matrix_bytes(mz,mc,mr)
        report[name]=dict(nonzeros=int(z.sum()),nonempty_blocks=int(np.count_nonzero(z)),
            maximum_nonzeros=mz,maximum_occupied_columns=mc,maximum_occupied_rows=mr,
            minimum_nonzeros=int(z.min()),uniform_nine_array_bytes=b,
            matrix_arrays_alone_exceed_48KiB=b>49152,matrix_arrays_alone_exceed_48128B_reserved_budget=b>48128,
            maximum_nnz_owners=np.flatnonzero(z==mz).tolist(),exact_coefficient_check=exact)
    receipt=json.loads(raw['seed_compile_receipt']);memory_path=OLD/'permutation-compile-v1/retrieved/memory.json'
    memory_raw=memory_path.read_bytes();need(identity(memory_raw)==receipt['files']['memory.json'],'Measured seed memory bound to compile receipt')
    memory=json.loads(memory_raw)
    need(memory['stored_compute_images']==1000 and memory['max_low_memory_end']==43616,'Retained measured all-image memory reference')
    output.mkdir()
    with (output/'block-counts.npz').open('xb') as f:np.savez_compressed(f,**block_arrays)
    result=dict(status='PASS_LOCAL_STATIC_SDK_PARTITION_CAPACITY_ONLY',secondary_analysis=True,
        matrix_shape=[3000,3000],grid=[40,25],matrix_rows_per_block=120,matrix_columns_per_block=75,
        uniform_matrix_array_formula='6*max_nnz + 6*max_occupied_columns + 2*max_occupied_rows + 6',
        orderings=report,seed_retained_declared_capacities=dict(nnz=1380,columns=75,rows=120,nine_array_bytes=matrix_bytes(1380,75,120)),
        seed0_measured_memory_reference=dict(maximum_static_end_bytes=43616,static_sram_limit_bytes=49152,
            source='Historical single-operator compiled tree; context only, not a prediction for a new wrapper or ordering',
            memory_file=identity(memory_raw),compile_receipt=identity(raw['seed_compile_receipt'])),
        source_identities={name:identity(value) for name,value in raw.items()},producer=identity(Path(__file__).read_bytes()),
        block_counts=identity((output/'block-counts.npz').read_bytes()),coefficient_arithmetic_performed=False,
        spmv_executed=False,solver_executed=False,compiler_executed=False,native_execution=False,
        compiled_fit_projected=False,performance_claimed=False,novelty_claimed=False,
        caveat='One matrix, two fixed permutations, uniform nine-array lower bounds only. Code, scratch, alignment, stack and schedule are not modelled.',
        wall_seconds=time.monotonic()-start)
    for name,(path,digest) in PINS.items():need(identity(path.read_bytes())==identity(raw[name]),'Input remained exact '+name)
    with (output/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],orderings={k:{q:v[q] for q in ('maximum_nonzeros','maximum_occupied_columns','maximum_occupied_rows','uniform_nine_array_bytes')} for k,v in report.items()},wall_seconds=result['wall_seconds']),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
