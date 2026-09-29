"""Strict graph and objective contracts; no partitioner import or solver."""
from pathlib import Path
import hashlib, json, math
import numpy as np

SOURCE_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
OPTIONS=dict(ncuts=1,niter=10,ufactor=1,numbering=0,contig=0,minconn=0)
CASES=tuple(dict(case_id=f'{family}_seed{seed}',family=family,seed=seed,
                 objective='VOL' if family=='unweighted_vol' else 'CUT',
                 weighted=family=='strength_cut')
            for family in ('unweighted_cut','unweighted_vol','strength_cut') for seed in (0,1))
GRAPH_KEYS={'xadj','adjncy','eweights_strength','vweights','vsize','tpwgts'}

def require(ok,message):
    if not bool(ok):raise ValueError(message)
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def array_sha(value):return hashlib.sha256(np.ascontiguousarray(value).view('u1')).hexdigest()
def write_json(path,value):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False)
def write_npz(path,**arrays):
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)
def int_scalar(value,name):
    require(isinstance(value,(int,np.integer)) and not isinstance(value,(bool,np.bool_)),name+' integer')
    return int(value)

def validate_graph(g,nparts):
    require(set(g)==GRAPH_KEYS,'Exact graph array inventory')
    nparts=int_scalar(nparts,'nparts')
    for name in GRAPH_KEYS-{'tpwgts'}:
        a=g[name];require(a.ndim==1 and a.dtype==np.dtype('<i8') and a.flags.c_contiguous,'Canonical int64 '+name)
    x=g['xadj'];adj=g['adjncy'];weight=g['eweights_strength'];n=len(x)-1
    require(n>=2 and 2<=nparts<=n and x[0]==0 and x[-1]==len(adj),'Graph dimensions/pointers')
    require(np.all(x[1:]>=x[:-1]) and np.all(x>=0),'Monotone CSR pointers')
    require(len(adj)>0 and len(weight)==len(adj),'Edge and weight dimensions')
    require(np.all((adj>=0)&(adj<n)),'Neighbor range')
    require(np.all((weight>=1)&(weight<=1024)),'Positive frozen-range weights')
    require(g['vweights'].shape==(n,) and np.all(g['vweights']==1),'Unit vertex weights')
    require(g['vsize'].shape==(n,) and np.all(g['vsize']==1),'Unit vertex sizes')
    target=g['tpwgts']
    require(target.shape==(nparts,) and target.dtype==np.dtype('<f8') and np.all(target==1.0/nparts),'Equal target fractions')
    for row in range(n):
        columns=adj[x[row]:x[row+1]]
        require(np.all(columns[1:]>columns[:-1]) and not np.any(columns==row),'Strict sorted off-diagonal rows')
    rows=np.repeat(np.arange(n,dtype=np.int64),np.diff(x))
    keys=rows*n+adj;reverse=adj*n+rows
    positions=np.searchsorted(keys,reverse)
    require(np.all(positions<len(keys)),'Missing reverse edge')
    require(np.array_equal(keys[positions],reverse),'Missing reverse edge')
    require(np.array_equal(weight[positions],weight),'Mirrored weights')
    require(int(weight.sum(dtype=np.int64))<2**31,'Directed-weight signed32 overflow guard')
    return dict(vertices=n,parts=nparts,directed_edges=len(adj),undirected_edges=len(adj)//2,
                directed_weight_sum=int(weight.sum()),weight_min=int(weight.min()),weight_max=int(weight.max()),
                minimum_degree=int(np.diff(x).min()),maximum_degree=int(np.diff(x).max()))

def load_graph(manifest_path,graph_path,manifest_sha=None,source=True):
    if manifest_sha is not None:require(sha(manifest_path)==manifest_sha,'Manifest identity')
    m=json.loads(Path(manifest_path).read_bytes())
    require(m['schema']=='standard-partition-graph-v1','Graph manifest schema')
    require(m['status']=='PASS_OFFLINE_GRAPH_PREPARATION','Graph preparation status')
    if source:
        require(m['source_hessian_sha256']==SOURCE_SHA,'Canonical source binding')
        require(m['vertices']==3000 and m['parts']==1000,'Frozen source geometry')
        require(m['cases']==list(CASES) and m['options']==OPTIONS,'Frozen six-case ledger/options')
    require(Path(graph_path).name==m['graph_file'] and sha(graph_path)==m['graph_sha256'],'Graph file identity')
    require(Path(graph_path).stat().st_size==m['graph_bytes'],'Graph file size')
    with np.load(graph_path,allow_pickle=False) as z:g={k:z[k].copy() for k in z.files}
    require(set(g)==set(m['arrays']),'Manifest array inventory')
    for k,a in g.items():
        s=m['arrays'][k]
        require(a.dtype.str==s['dtype'] and list(a.shape)==s['shape'] and a.nbytes==s['bytes'] and array_sha(a)==s['sha256'],'Array identity '+k)
    summary=validate_graph(g,m['parts'])
    require(summary==m['graph_summary'],'Graph summary')
    return m,g

def partition_metrics(g,labels,nparts,rows_per_part=3):
    labels=np.asarray(labels)
    n=len(g['xadj'])-1
    require(labels.ndim==1 and labels.shape==(n,) and labels.dtype.kind in 'iu','Partition integer vector')
    require(np.all((labels>=0)&(labels<nparts)),'Partition label range')
    labels=labels.astype(np.int64,copy=False)
    counts=np.bincount(labels,minlength=nparts)
    raw_cut=0;weighted_cut=0;volume=0;inbound=[set() for _ in range(nparts)]
    for row in range(n):
        lo,hi=g['xadj'][row:row+2];cols=g['adjncy'][lo:hi];foreign=labels[cols]!=labels[row]
        raw_cut+=int(np.count_nonzero(foreign))
        weighted_cut+=int(g['eweights_strength'][lo:hi][foreign].sum(dtype=np.int64))
        volume+=len(set(int(p) for p in labels[cols[foreign]]))
        inbound[int(labels[row])].update(int(col) for col in cols[foreign])
    require(raw_cut%2==0 and weighted_cut%2==0,'Symmetric cut accounting')
    inbound_total=sum(len(s) for s in inbound)
    require(inbound_total==volume,'Unit-volume / unique-halo conservation')
    eligible=bool(np.all(counts==rows_per_part))
    return dict(status='CARDINALITY_ELIGIBLE' if eligible else 'CARDINALITY_INELIGIBLE',
                cardinalities=counts.tolist(),minimum_cardinality=int(counts.min()),maximum_cardinality=int(counts.max()),
                unweighted_cut=raw_cut//2,strength_weighted_cut=weighted_cut//2,unit_volume=volume,
                aggregate_unique_halo=inbound_total,maximum_partition_halo=max(map(len,inbound)))

def expected_objective(metrics,case):
    return metrics['unit_volume'] if case['objective']=='VOL' else metrics['strength_weighted_cut' if case['weighted'] else 'unweighted_cut']

def tiny_graph():
    edges=[(0,1),(1,2),(0,2),(3,4),(4,5),(3,5),(0,3),(1,3)]
    entries=sorted((r,c,7 if r//3==c//3 else 1) for i,j in edges for r,c in ((i,j),(j,i)))
    rows=np.array([r for r,c,w in entries],dtype='<i8')
    x=np.concatenate([np.array([0],dtype='<i8'),np.cumsum(np.bincount(rows,minlength=6),dtype=np.int64)])
    return dict(xadj=x,adjncy=np.array([c for r,c,w in entries],dtype='<i8'),
                eweights_strength=np.array([w for r,c,w in entries],dtype='<i8'),
                vweights=np.ones(6,dtype='<i8'),vsize=np.ones(6,dtype='<i8'),tpwgts=np.full(2,.5,dtype='<f8'))
