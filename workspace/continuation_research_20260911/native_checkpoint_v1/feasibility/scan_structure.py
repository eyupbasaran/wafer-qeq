"""One small authenticated structural scan. No Hx, reference or solver calls."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
FIXTURE=WORKSPACE/'continuation_research_20260910/native192_compensated_v1/host/evidence-v1'
MANIFEST_SHA='09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47'
ARRAYS_SHA='9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18'
MEMORY=WORKSPACE/'continuation_research_20260911/native_reduction_packing_v1/device-evidence-v1/memory.json'


def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def main(output):
    started=time.perf_counter()
    assert sha(FIXTURE/'manifest.json')==MANIFEST_SHA and sha(FIXTURE/'arrays.npz')==ARRAYS_SHA
    names=['source_rows','source_columns','source_value_bits','input_local_nnz','input_local_nnz_cols','input_local_nnz_rows',
           'input_y_rows_init_buf','input_mat_col_idx_buf','input_mat_col_loc_buf','input_mat_col_len_buf',
           'input_mat_rows_buf','input_mat_vals_buf']
    with np.load(FIXTURE/'arrays.npz',allow_pickle=False) as z:
        a={name:z[name].copy() for name in names}
    rows=a['source_rows'].astype(np.int64);cols=a['source_columns'].astype(np.int64);values=a['source_value_bits']
    assert rows.shape==cols.shape==values.shape==(7180,)
    assert np.all((rows>=0)&(rows<192)&(cols>=0)&(cols<192))
    keys=192*rows+cols;assert np.all(np.diff(keys)>0)
    length=np.zeros((192,8),dtype=np.int64)
    for row,col in zip(rows,cols):length[row,col//24]+=1
    decoded=[];maximum_column_length=0
    for y in range(8):
        for x in range(8):
            nz,nc,nr=[int(a['input_'+name][y,x,0]) for name in ('local_nnz','local_nnz_cols','local_nnz_rows')]
            rowmap=a['input_y_rows_init_buf'][y,x,:nr].astype(int)
            colmap=a['input_mat_col_idx_buf'][y,x,:nc].astype(int)
            assert np.all(np.diff(rowmap)>0) and np.all(np.diff(colmap)>0)
            end=0
            for ci,col in enumerate(colmap):
                begin=int(a['input_mat_col_loc_buf'][y,x,ci]);count=int(a['input_mat_col_len_buf'][y,x,ci])
                assert begin==end and count>0 and begin+count<=nz
                maximum_column_length=max(maximum_column_length,count)
                slots=a['input_mat_rows_buf'][y,x,begin:begin+count].astype(int)
                assert np.all(np.diff(slots)>0) and np.all((slots>=0)&(slots<nr))
                for j,slot in enumerate(slots,begin):
                    decoded.append((24*y+int(rowmap[slot]),24*x+int(col),int(a['input_mat_vals_buf'][y,x,j:j+1].view(np.uint32)[0])))
                end=begin+count
            assert end==nz
    decoded.sort();assert np.array_equal(np.asarray(decoded,dtype=np.uint32),np.column_stack((rows,cols,values)).astype(np.uint32))
    per_pe=length.reshape(8,24,8).sum(axis=1)
    owner_entries=length.sum(axis=1).reshape(8,8,3).sum(axis=2)
    owner_remote_products=np.zeros((8,8),dtype=np.int64)
    for row,col in zip(rows,cols):
        owner_remote_products[row//24,(row%24)//3]+=int(col//24!=(row%24)//3)
    histogram=lambda v:{str(int(k)):int(c) for k,c in zip(*np.unique(v,return_counts=True))}
    memory=json.loads(MEMORY.read_bytes())
    compute=[v for v in memory['images'] if v['file'].startswith('bin/')]
    result=dict(status='PASS_AUTHENTICATED_STRUCTURE_ONLY',fixture_manifest_sha256=MANIFEST_SHA,fixture_arrays_sha256=ARRAYS_SHA,
        structural_counts=dict(rows=192,columns=192,nnz=7180,zero_value_entries=int(np.count_nonzero((values&0x7fffffff)==0)),
            row_lengths=length.sum(axis=1).tolist(),row_block_lengths=length.tolist(),row_block_histogram=histogram(length),
            row_length_histogram=histogram(length.sum(axis=1)),per_PE_nnz=per_pe.tolist(),
            per_PE_active_rows=a['input_local_nnz_rows'][:,:,0].astype(int).tolist(),
            per_PE_active_columns=a['input_local_nnz_cols'][:,:,0].astype(int).tolist(),
            max_row_nnz=int(length.sum(axis=1).max()),max_row_block_nnz=int(length.max()),max_column_block_nnz=maximum_column_length,
            max_PE_nnz=int(per_pe.max()),empty_row_block_count=int(np.count_nonzero(length==0)),
            active_row_block_count=int(np.count_nonzero(length)),max_row_owner_three_rows_nnz=int(owner_entries.max()),
            row_owner_three_rows_nnz=owner_entries.tolist(),raw_product_remote_values=int(owner_remote_products.sum()),
            max_owner_remote_products=int(owner_remote_products.max())),
        buffer_floors=dict(carry_all24_rows_bytes=192,column_block_q24_bytes=96,one_product_scalar_bytes=4,
            maximum_row_block_product_buffer_bytes=4*int(length.max()),maximum_PE_allproducts_bytes=4*int(per_pe.max()),
            maximum_row_owner_allproducts_bytes=4*int(owner_entries.max()),maximum_whole_row_product_bytes=4*int(length.sum(axis=1).max()),
            replicated_q_per_PE_bytes=768,row_owned_coefficient_values_bytes=4*int(owner_entries.max()),
            row_owned_u16_columns_bytes=2*int(owner_entries.max()),row_owned_u16_rowptr_bytes=8),
        fixed_dense_state_chain=dict(inter_PE_transfers=56,float_payload_words=2688,float_payload_bytes=10752,
            tagged49word_packets_total_words=2744,link_hops_each=1,final_row_scatter_values=168),
        preceding_static_only=dict(memory_sha256=sha(MEMORY),compute_images=len(compute),
            minimum_compute_end=min(v['low_memory_end'] for v in compute),maximum_compute_end=max(v['low_memory_end'] for v in compute),
            max_all78_end=memory['max_low_memory_end'],compiled_Kahan_fit_not_established=True),
        no_new_H_products=0,solver_calls=0,reference_calls=0,SDK_calls=0,
        wall_seconds=time.perf_counter()-started,cpu_seconds=time.process_time())
    assert sha(FIXTURE/'manifest.json')==MANIFEST_SHA and sha(FIXTURE/'arrays.npz')==ARRAYS_SHA
    assert result['wall_seconds']<10
    output.mkdir(exist_ok=False)
    with (output/'result.json').open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps({k:result[k] for k in ('status','buffer_floors','fixed_dense_state_chain','preceding_static_only','wall_seconds','cpu_seconds')}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);main(p.parse_args().output)
