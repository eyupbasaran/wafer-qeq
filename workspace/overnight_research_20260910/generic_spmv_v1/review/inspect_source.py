"""Bounded, independent read-only source-slice inventory; no device work."""
from pathlib import Path
import hashlib
import json
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
EXPECTED='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
raw=SOURCE.read_bytes()
if hashlib.sha256(raw).hexdigest()!=EXPECTED:raise ValueError('Source identity')
full=sparse.load_npz(SOURCE)
a=full[:192,:192].tocsr()
if not a.has_canonical_format:raise ValueError('Noncanonical source slice')
halos=[];counts=[];send=[{} for _ in range(64)]
for owner in range(64):
    columns=a.indices[a.indptr[3*owner]:a.indptr[3*owner+3]]
    halo=sorted(set(map(int,columns))-set(range(3*owner,3*owner+3)))
    halos.append(halo)
    incoming={g//3 for g in halo}
    for source in incoming:
        send[source][owner]=[g%3 for g in halo if g//3==source]
    counts.append({'owner':owner,'n':len(columns),'h':len(halo),'i':len(incoming)})
phase_batches=[0]*12
length_hist={1:0,2:0,3:0}
for source,groups in enumerate(send):
    counts[source]['o']=len(groups)
    counts[source]['d']=sum(map(len,groups.values()))
    for dest,localrows in groups.items():
        if not 1<=len(localrows)<=3:raise ValueError('Peer batch extent')
        bit=next(b for b in range(6) if ((source>>b)&1)!=((dest>>b)&1))
        phase=2*bit+((source>>bit)&1)
        phase_batches[phase]+=1
        length_hist[len(localrows)]+=1
record={'status':'PASS_INDEPENDENT_SOURCE_SLICE_INVENTORY','source_sha256':EXPECTED,
        'source_shape':list(full.shape),'source_nnz':int(full.nnz),
        'selected_source_rows':list(range(192)),'slice_shape':list(a.shape),'slice_nnz':int(a.nnz),
        'diagonal_count':sum(i in a.indices[a.indptr[i]:a.indptr[i+1]] for i in range(192)),
        'stored_zero_count':int(np.count_nonzero(a.data==0)),
        'max_fp32_coefficient_rounding_error':float(np.max(np.abs(a.data.astype(np.float32).astype(np.float64)-a.data))),
        'capacities':{key:max(item[key] for item in counts) for key in ('n','h','d','o','i')},
        'totals':{key:sum(item[key] for item in counts) for key in ('n','h','d','o','i')},
        'packet_entry_count_histogram':length_hist,'phase_batches':phase_batches,'owner_counts':counts,
        'scope':'FP32 representation of exact-source induced192row SpMV diagnostic; no physical192atomQEq or SPD assertion.'}
out=HERE/'source-preview-v1';out.mkdir(exist_ok=False)
with (out/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2)
print(json.dumps({key:value for key,value in record.items() if key not in ('selected_source_rows','owner_counts')},indent=2))
