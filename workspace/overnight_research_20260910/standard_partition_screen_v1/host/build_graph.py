"""Prepare only a fixed integer graph from authenticated H64. No METIS/solve."""
from pathlib import Path
import argparse,math,sys,time
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from partition_common import SOURCE_SHA,OPTIONS,CASES,sha,array_sha,require,write_json,write_npz,validate_graph

def from_matrix(h,nparts):
    require(sparse.isspmatrix_csr(h),'CSR source')
    require(h.dtype==np.dtype('f8') and h.shape[0]==h.shape[1],'Square FP64 matrix')
    require(h.has_canonical_format and h.has_sorted_indices,'Canonical sorted matrix')
    require(np.isfinite(h.data).all() and np.all(h.data!=0),'Finite nonzero stored values')
    require((h!=h.T).nnz==0,'Exact source symmetry')
    diagonal=h.diagonal();require(np.all(diagonal>0),'Positive source diagonal')
    n=h.shape[0];allrows=np.repeat(np.arange(n,dtype=np.int64),np.diff(h.indptr))
    mask=allrows!=h.indices;rows=allrows[mask];cols=h.indices[mask].astype(np.int64)
    values=h.data[mask];upper=rows<cols
    strengths=np.abs(values[upper])/np.sqrt(diagonal[rows[upper]]*diagonal[cols[upper]])
    require(len(strengths)>0 and np.isfinite(strengths).all() and np.all(strengths>0),'Normalized strengths')
    maximum=float(strengths.max())
    weights=1+np.floor(1023*strengths/maximum).astype(np.int64)
    keys=rows*n+cols;upperkeys=keys[upper]
    fullweights=np.empty(len(keys),dtype='<i8');fullweights[upper]=weights
    reversekeys=cols[upper]*n+rows[upper]
    locations=np.searchsorted(keys,reversekeys)
    require(np.array_equal(keys[locations],reversekeys),'Reverse coordinates')
    fullweights[locations]=weights
    x=np.concatenate([np.array([0],dtype='<i8'),np.cumsum(np.bincount(rows,minlength=n),dtype=np.int64)])
    g=dict(xadj=x,adjncy=cols,eweights_strength=fullweights,vweights=np.ones(n,dtype='<i8'),
           vsize=np.ones(n,dtype='<i8'),tpwgts=np.full(nparts,1.0/nparts,dtype='<f8'))
    summary=validate_graph(g,nparts)
    unique,counts=np.unique(weights,return_counts=True)
    quant=dict(formula='1+floor(1023*s/s_max), s=abs(Hij)/sqrt(Hii*Hjj); compute undirected once and mirror',
               normalized_strength_min=float(strengths.min()),normalized_strength_max=maximum,
               distinct_fp64_strengths=int(len(np.unique(strengths))),distinct_integer_weights=int(len(unique)),
               undirected_weight_histogram={str(int(k)):int(v) for k,v in zip(unique,counts)},
               repeated_integer_bins=int(np.count_nonzero(counts>1)),
               colliding_edges_beyond_first_per_integer_bin=int(np.sum(counts-1)),
               max_integer_bin_count=int(counts.max()),
               continuous_weight_total_undirected=math.fsum(float(v) for v in strengths),
               matrix_nnz=int(h.nnz),diagonal_entries=n)
    return g,summary,quant

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir();start=time.perf_counter()
    write_json(args.output/'intent.json',dict(source_sha256=SOURCE_SHA,script_sha256=sha(__file__),
                common_sha256=sha(HERE.parent/'partition_common.py'),operation='Offline integer graph preparation only'))
    require(sha(args.source)==SOURCE_SHA,'Authenticated canonical source file')
    h=sparse.load_npz(args.source)
    require(h.shape==(3000,3000),'Canonical full-source dimensions')
    g,summary,quant=from_matrix(h,1000)
    write_npz(args.output/'graph.npz',**g)
    require(sha(args.source)==SOURCE_SHA,'Source unchanged after preparation')
    manifest=dict(schema='standard-partition-graph-v1',status='PASS_OFFLINE_GRAPH_PREPARATION',
       source_hessian_sha256=SOURCE_SHA,vertices=3000,parts=1000,rows_per_part=3,
       graph_file='graph.npz',graph_sha256=sha(args.output/'graph.npz'),graph_bytes=(args.output/'graph.npz').stat().st_size,
       arrays={k:dict(shape=list(a.shape),dtype=a.dtype.str,bytes=a.nbytes,sha256=array_sha(a)) for k,a in g.items()},
       graph_summary=summary,quantization=quant,cases=list(CASES),options=OPTIONS,
       tpwgts_policy='Equal target fractions; pass None to pinned METIS for equal FP32 defaults, no Python normalization',
       vsize_policy='Unit sizes; PyMETIS v2025.2.2 has no vsize argument and bundled METIS defaults null to ones',
       budgets=dict(per_source_case_seconds=120,combined_partition_and_solver_seconds=900,
                    sampled_process_bytes=2*1024**3,fresh_output_bytes=2*1024**3),
       preparation_seconds=time.perf_counter()-start,
       no_remote_payloads=['H numeric coefficients','chi','QEq RHS','reference charge','solver outcomes'],
       script_sha256=sha(__file__),common_sha256=sha(HERE.parent/'partition_common.py'))
    write_json(args.output/'manifest.json',manifest)
    print(__import__('json').dumps(dict(status=manifest['status'],graph_summary=summary,graph_sha256=manifest['graph_sha256'],
        graph_bytes=manifest['graph_bytes'],manifest_sha256=sha(args.output/'manifest.json'),preparation_seconds=manifest['preparation_seconds']),indent=2))
if __name__=='__main__':main()
