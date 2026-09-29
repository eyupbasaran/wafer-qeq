"""Offline saved-factor topology and capacity accounting; no solver or timing model."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
FACTOR=HERE.parent/'fsai_screen_v1/evidence-v1/factors.npz'
FACTOR_SHA='be0b1a6060a02be0d4116ddf27e786997d0ab65cbb0ffdc356c0288836afc1c0'
GEOMETRY=ROOT/'continuation_research_20260926/operator_source_v1/geometric_cold_screen_v2/plan.json'
GEOMETRY_SHA='944a3f6cb459473d1676c99eadf22b5961fb94ea6e78aa7fd9545f5bf317b8d2'

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def stats(a):return dict(total=int(np.sum(a)),median=float(np.median(a)),maximum=int(np.max(a)),minimum=int(np.min(a)))

def analyze(A):
    remote_entries=[];remote_owners=[];local_entries=[];outowners=[set() for _ in range(1000)]
    outgoing_words=np.zeros(1000,dtype=np.int64);distance=[];edges=[]
    for dest in range(1000):
        cols=set(int(j) for row in range(3*dest,3*dest+3) for j in A.indices[A.indptr[row]:A.indptr[row+1]])
        remote=sorted(j for j in cols if j//3!=dest);owners=sorted(set(j//3 for j in remote))
        remote_entries.append(len(remote));remote_owners.append(len(owners));local_entries.append(len(cols)-len(remote))
        for source in owners:outowners[source].add(dest);edges.append((source,dest))
        for j in remote:
            source=j//3;outgoing_words[source]+=1
            distance.append(abs(source%40-dest%40)+abs(source//40-dest//40))
    arrays=dict(remote_entries=np.asarray(remote_entries),remote_owners=np.asarray(remote_owners),
                outgoing_entries=outgoing_words,outgoing_owners=np.asarray([len(x) for x in outowners]),
                local_entries=np.asarray(local_entries),owner_edges=np.asarray(edges,dtype=np.int32),
                unicast_word_distances=np.asarray(distance,dtype=np.int32))
    summary={k:stats(v) for k,v in arrays.items() if k not in ('owner_edges','unicast_word_distances')}
    summary.update(nnz=int(A.nnz),stored_zero_coefficients=int(np.count_nonzero(A.data==0)),
                   required_logical_remote_payload_bytes=4*sum(remote_entries),
                   owner_pair_demands=len(edges),independent_unicast_word_hops=sum(distance),
                   max_manhattan_distance=max(distance,default=0),
                   mean_manhattan_distance=float(np.mean(distance)))
    return summary,arrays

def main():
    started=time.perf_counter()
    assert sha(FACTOR)==FACTOR_SHA and sha(GEOMETRY)==GEOMETRY_SHA
    geometry=json.loads(GEOMETRY.read_bytes())
    assert geometry['geometry']==[40,25] and geometry['rows_per_owner']==3 and geometry['n']==3000
    with np.load(FACTOR,allow_pickle=False) as f:
        G=sparse.csr_matrix((f['G32_data'],f['G_indices'],f['G_indptr']),shape=(3000,3000))
    assert G.dtype==np.float32 and G.has_canonical_format and G.has_sorted_indices
    GT=G.T.tocsr();GT.sort_indices()
    gs,ga=analyze(G);ts,ta=analyze(GT)
    assert set(map(tuple,ga['owner_edges']))==set((b,a) for a,b in ta['owner_edges'])
    pairs=(np.diff(G.indptr)+np.diff(GT.indptr)).reshape(1000,3).sum(axis=1)
    csr=6*pairs+16;cache_words=np.maximum(ga['remote_entries'],ta['remote_entries'])
    tentative=csr+4*cache_words+24;with_ids=tentative+2*cache_words
    memory=dict(combined_CSR_bytes=stats(csr),reusable_receive_cache_words=stats(cache_words),
                extra_w_and_intermediate_bytes=24,data_only_extra_bytes=stats(tentative),
                data_plus_global_ID_bytes=stats(with_ids),
                minimum_remaining_bytes_after_dense_46000_and_data_only=int(48128-46000-np.max(tentative)),
                minimum_remaining_bytes_after_dense_46000_and_data_ID=int(48128-46000-np.max(with_ids)),
                unknown='code, routes/descriptors, send staging, stack, alignment, transport state; fit unproven')
    out=HERE/'evidence-v1';out.mkdir()
    packed={f'G_{k}':v for k,v in ga.items()};packed.update({f'GT_{k}':v for k,v in ta.items()})
    packed.update(CSR_bytes=csr,cache_words=cache_words,data_extra_bytes=tentative,data_ID_extra_bytes=with_ids)
    with (out/'per-owner.npz').open('xb') as f:np.savez_compressed(f,**packed)
    result=dict(status='COMPLETE_OFFLINE_FACTOR_GRAPH_ACCOUNTING',G=gs,GT=ts,memory=memory,
        all_gather_per_product_remote_payload_words=1000*2997,
        fixed_24_products_logical_remote_payload_words=12*(gs['remote_entries']['total']+ts['remote_entries']['total']),
        conditional_24_dense_distributions_cycles=24*185476,
        measured_factor_cycles=None,native_fit=False,performance_claim=False,solver_invocations=0,
        source_sha256=sha(Path(__file__)),plan_sha256=sha(HERE/'PLAN.md'),
        factor_sha256=FACTOR_SHA,geometry_sha256=GEOMETRY_SHA,
        arrays_sha256=sha(out/'per-owner.npz'),wall_seconds=time.perf_counter()-started)
    assert sha(FACTOR)==FACTOR_SHA and sha(GEOMETRY)==GEOMETRY_SHA
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
