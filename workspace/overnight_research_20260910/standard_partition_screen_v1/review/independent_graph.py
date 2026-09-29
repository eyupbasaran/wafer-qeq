"""Bounded independent frozen-source graph audit; no partitioner or solver."""
import hashlib,json,math
from pathlib import Path
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
SOURCE=ROOT.parents[1]/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
OUT=HERE/'graph-source-audit-v1'

def require(v,msg):
    if not v:raise ValueError(msg)

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def metrics_from_edges(edges,weights,labels,k):
    # Unordered-edge representation and explicit source,destination-owner pairs.
    cut=weighted=0;traffic=set();inbound=[set() for _ in range(k)]
    for (i,j),w in zip(edges,weights):
        a,b=int(labels[i]),int(labels[j])
        if a!=b:
            cut+=1;weighted+=int(w)
            traffic.add((i,b));traffic.add((j,a));inbound[b].add(i);inbound[a].add(j)
    require(len(traffic)==sum(map(len,inbound)),'Independent traffic pair conservation')
    return dict(unweighted_cut=cut,strength_weighted_cut=weighted,unit_volume=len(traffic),
                aggregate_unique_halo=sum(map(len,inbound)),maximum_partition_halo=max(map(len,inbound)))

def main():
    OUT.mkdir(exist_ok=False)
    report={'status':'FAIL_INDEPENDENT_GRAPH_SOURCE_AUDIT','metis_calls':0,'solver_calls':0}
    try:
        source_sha=sha(SOURCE)
        require(source_sha=='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236','Source identity')
        mp=ROOT/'host/evidence-v1/manifest.json';gp=mp.with_name('graph.npz')
        require(sha(mp)=='0d40a809293d9a0a862dfd3bcbedaf6eed6ae76eeeb7c7090efc1bff0836e2e0','Graph manifest identity')
        require(sha(gp)=='926e168e53080e1e448683dedae9365efeb239952ac65848c4b0b1cceca3fefa','Graph identity')
        m=json.loads(mp.read_text())
        with np.load(gp,allow_pickle=False) as z:g={k:z[k].copy() for k in z.files}
        h=sparse.load_npz(SOURCE)
        require(h.shape==(3000,3000) and h.nnz==1259866 and h.dtype==np.dtype('f8'),'Canonical matrix dimensions')
        diag=h.diagonal();require(np.all(diag>0) and np.isfinite(h.data).all(),'Source finite diagonal')
        expected_ptr=[0];upper_edges=[];upper_strength=[];count=0
        for i in range(3000):
            lo,hi=h.indptr[i:i+2];columns=h.indices[lo:hi];values=h.data[lo:hi]
            keep=columns!=i;cols=columns[keep]
            require(np.array_equal(g['adjncy'][count:count+len(cols)],cols),'All source off-diagonal coordinates row '+str(i))
            for j,v in zip(columns,values):
                if j>i:
                    upper_edges.append((i,int(j)))
                    upper_strength.append(abs(float(v))/math.sqrt(float(diag[i])*float(diag[j])))
            count+=len(cols);expected_ptr.append(count)
        require(np.array_equal(g['xadj'],np.array(expected_ptr,dtype='<i8')),'Every row pointer')
        require(count==1256866 and len(upper_edges)==628433,'Edge counts')
        peak=max(upper_strength);weights=[1+math.floor(1023*s/peak) for s in upper_strength]
        for (i,j),weight in zip(upper_edges,weights):
            for row,col in ((i,j),(j,i)):
                lo,hi=expected_ptr[row:row+2]
                pos=lo+int(np.searchsorted(g['adjncy'][lo:hi],col))
                require(pos<hi and g['adjncy'][pos]==col,'Symmetric source edge')
                require(g['eweights_strength'][pos]==weight,'Once-computed mirrored scalar weight')
        require(np.array_equal(g['vweights'],np.ones(3000,dtype='<i8')) and np.array_equal(g['vsize'],g['vweights']),'Unit vertex contracts')
        require(np.array_equal(g['tpwgts'],np.full(1000,1/1000,dtype='<f8')),'Equal target metadata')
        for k,a in g.items():
            s=m['arrays'][k]
            require(a.dtype.str==s['dtype'] and list(a.shape)==s['shape'] and a.nbytes==s['bytes'] and hashlib.sha256(np.ascontiguousarray(a).view('u1')).hexdigest()==s['sha256'],'Graph array schema/custody '+k)
        require(set(g)=={'xadj','adjncy','eweights_strength','vweights','vsize','tpwgts'},'No coefficient/outcome payload')
        # Objective formula check on fixed hand-authored graph only, no source labels.
        tiny_edges=[(0,1),(1,2),(0,2),(3,4),(4,5),(3,5),(0,3),(1,3)]
        tiny_weights=[7]*6+[1]*2
        a=metrics_from_edges(tiny_edges,tiny_weights,[0,0,0,1,1,1],2)
        b=metrics_from_edges(tiny_edges,tiny_weights,[0,0,0,0,1,1],2)
        require((a['unweighted_cut'],a['strength_weighted_cut'],a['unit_volume'])==(2,2,3),'Tiny objective control A')
        require((b['unweighted_cut'],b['strength_weighted_cut'],b['unit_volume'])==(2,14,3),'Tiny objective control B')
        require(sha(SOURCE)==source_sha,'Source preserved')
        report.update(status='PASS_INDEPENDENT_GRAPH_SOURCE_AUDIT',source_sha256=source_sha,manifest_sha256=sha(mp),graph_sha256=sha(gp),
                      checked_directed_coordinates=count,checked_undirected_weights=len(weights),checked_mirrored_weights=2*len(weights),
                      integer_weight_min=min(weights),integer_weight_max=max(weights),directed_weight_sum=2*sum(weights),
                      weight1_undirected_edges=weights.count(1),weight1_fraction=weights.count(1)/len(weights),
                      simple_objective_controls=[a,b],
                      limitations=['Exact integer graph fidelity, not partition quality or METIS ABI qualification.',
                                   'Integer weighted cut is a quantized objective; weak-edge bins are tied.',
                                   'Unit volume represents unique vertex copies to foreign owners on this symmetric graph, not routes/latency.'])
    except Exception as exc:report['error']=repr(exc)
    report['audit_sha256']=sha(Path(__file__))
    with (OUT/'result.json').open('x') as f:json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps(report,indent=2));return 0 if report['status'].startswith('PASS') else 2

if __name__=='__main__':raise SystemExit(main())
