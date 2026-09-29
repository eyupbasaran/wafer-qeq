"""Native8x8 correctness fixture for the same frozen192-row diagnostic slice."""
import hashlib,importlib.util,json,time
from fractions import Fraction
from pathlib import Path
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
BASE=WORKSPACE/'overnight_research_20260910/sdk_baseline_v1'
path=BASE/'host/native_bundle.py'
spec=importlib.util.spec_from_file_location('reviewed_native_bundle',path)
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
b.DEPTH=34;b.GAMMA=Fraction(34,2**24-34)

def main():
 output=HERE/'evidence-v1';output.mkdir()
 start=time.perf_counter()
 source_path=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
 assert b.sha(source_path)==b.MATRIX_SHA
 source=sparse.load_npz(source_path)[:192,:192].tocsr()
 matrix=source.astype(np.float32);matrix.sort_indices()
 assert matrix.shape==(192,192) and matrix.nnz==7180
 old=WORKSPACE/'overnight_research_20260910/generic_spmv_v1/host/evidence-v1/fixture.json'
 assert b.sha(old)=='f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766'
 old_data=json.loads(old.read_text())
 ids=np.arange(192)
 vectors=np.column_stack((np.float32(1+ids/256),np.float32(np.where(ids%2==0,1,-1)*(2+((37*ids)%257)/128))))
 for r,label in enumerate(('s','t')):
  assert np.array_equal(vectors[:,r].copy().view(np.uint32),old_data['global_rhs_'+label+'_bits'])
 upstream,adapter=b.load_helpers()
 info,expected,decoded=b.pack_matrix(matrix,8,8,upstream,adapter)
 x,ix,iy=b.pack_vectors(vectors,8,8,upstream,adapter)
 oracle=b.numerical_oracle(matrix,vectors)
 assert b.validate_captured(oracle['reference64'].astype(np.float32),oracle)['accepted']
 host64=matrix.astype(np.float64)@vectors.astype(np.float64)
 for row in range(192):
  depth64=2*int(matrix.indptr[row+1]-matrix.indptr[row]);gamma64=Fraction(depth64,2**53-depth64)
  for rhs in range(2):
   e=int(oracle['product_grid_exponents'][row,rhs])
   exact=b.exact_value(int(oracle['exact_sum_numerators'][row,rhs]),e)
   scale=b.exact_value(int(oracle['abs_sum_numerators'][row,rhs]),e)
   assert abs(Fraction.from_float(float(host64[row,rhs]))-exact)<=gamma64*scale
 arrays={'input_'+name:info[name].copy() for name in b.MATRIX_NAMES}
 arrays.update(input_x_s=x[...,0].copy(),input_x_t=x[...,1].copy(),global_rhs_bits=vectors.copy().view(np.uint32),native_x_global_ids=ix,native_y_global_ids=iy)
 arrays.update(oracle)
 bundle=output/'arrays.npz'
 with bundle.open('xb') as f:np.savez_compressed(f,**arrays)
 meta=dict(schema='sdk-native-principal192-offline-v1',status='PASS_OFFLINE_NATIVE_INPUT_QUALIFICATION',
  geometry=dict(nrows=192,ncols=192,width=8,height=8,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=24),
  capacities={k:int(info[k]) for k in ('max_local_nnz','max_local_nnz_cols','max_local_nnz_rows')},
  source_matrix_sha256=b.MATRIX_SHA,source_nnz=7180,source_selected_rows=list(range(192)),
  shared_custom_fixture_sha256=b.sha(old),generator_sha256=b.sha(Path(__file__)),reviewed_helper_sha256=b.sha(path),
  proposed_runtime_sequence=['s','t','s','t'],
  numerical_contract=dict(depth=34,gamma_numerator=34,gamma_denominator=16777182,
   derivation='one product + at most24 local additions + one N/S merge + at most8 owner partial additions',
   authoritative_gate='Exact dyadic error <= 34/16777182 times exact absolute product sum',
   assumptions='Source consumes each coefficient once; normal FP32 RNE, common product grid excludes underflow; overflow check passed',
   minimum_product_grid_exponent=int(oracle['product_grid_exponents'].min())),
  arrays_file='arrays.npz',arrays_bytes=bundle.stat().st_size,arrays_sha256=b.sha(bundle),
  arrays={k:dict(shape=list(v.shape),dtype=v.dtype.str,raw_bytes=v.nbytes) for k,v in arrays.items()},
  decoded_matrix=decoded,independent_fp64_checks=384,host_seconds=time.perf_counter()-start,
  claims_boundary='192x192 principal matrix slice is an implementation diagnostic, not a physical192atom system or fullwater result. No timing, fullsolver or novelty claim.')
 with (output/'manifest.json').open('x') as f:json.dump(meta,f,indent=2,allow_nan=False)
 print(json.dumps({k:meta[k] for k in ['status','capacities','arrays_bytes','arrays_sha256','host_seconds']}))

if __name__=='__main__':main()
