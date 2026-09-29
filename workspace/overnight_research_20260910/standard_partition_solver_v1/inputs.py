"""Read-only source/membership authentication for a later parent-approved screen."""
from pathlib import Path
import importlib.util,json,math
import numpy as np
from scipy import sparse
from solver_core import require,sha,canonical_groups

WORKSPACE=Path(__file__).resolve().parents[2]
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1'
MATRIX_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
VECTORS_SHA='48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49'
VALIDATION_SHA='2e893325ccb3611aa297d93c2054667b231277b707056bcd779e9a897b30da97'
REFERENCE_SHA='2752b5f70a18ee55aeed15096abf47f8050326cdc5d1a8b8e561f7207c8093ed'
REFERENCE_AUDIT_SHA='d529b231a71791dee78223f343df3242a073d13cc4edd1a386bd45dc4a345050'
CONTROL_PINS={
 'identity_r3':'45233defad7f944cb2e2fe55ed24937a7a24cb0d2468ab57402476751da802da',
 'atom_morton_r3':'026f28091f29d97c64933b5b98fbacb539f952da1135a5565a5f40a211a4273b',
 'strength_greedy_r3':'e254fafed5e2f8e1f6225f2ac1d1ccfda4d1ff48ffc2b107193fa1d9324ec86b'}
COMMON_SHA='8c958b0f5a54ed712da3893ee9a95a6f288183a3139e9403d07af5cf1ea771ea'
GRAPH_MANIFEST_SHA='0d40a809293d9a0a862dfd3bcbedaf6eed6ae76eeeb7c7090efc1bff0836e2e0'

def authenticate_source():
    pins={SOURCE/'validation-v1/source_hessian_csr.npz':MATRIX_SHA,
          SOURCE/'validation-v1/source_vectors.npz':VECTORS_SHA,
          SOURCE/'validation-v1/validation.json':VALIDATION_SHA,
          SOURCE/'reference-audit-v1/reference_vectors.npz':REFERENCE_SHA,
          SOURCE/'reference-audit-v1/reference-audit.json':REFERENCE_AUDIT_SHA}
    for path,expected in pins.items():require(sha(path)==expected,'Source input identity '+str(path))
    validation=json.loads((SOURCE/'validation-v1/validation.json').read_bytes())
    audit=json.loads((SOURCE/'reference-audit-v1/reference-audit.json').read_bytes())
    require(validation['status']=='PASS_SOURCE_FRAME' and not validation['failed_gates'] and all(validation['gates'].values()),'Source qualification gate')
    require(audit['status']=='PASS_REFERENCE_AUDIT' and all(audit['gates'].values()),'Saved reference audit gate')
    h=sparse.load_npz(SOURCE/'validation-v1/source_hessian_csr.npz')
    require(h.shape==(3000,3000) and h.dtype==np.dtype('f8') and h.nnz==1259866 and h.has_canonical_format and h.has_sorted_indices,'Exact canonical H64')
    require(np.isfinite(h.data).all() and np.all(h.data!=0) and (h!=h.T).nnz==0 and np.all(h.diagonal()>0),'Source symmetry/diagonal/finiteness')
    with np.load(SOURCE/'validation-v1/source_vectors.npz',allow_pickle=False) as z:
        v={k:z[k].copy() for k in ('atom_ids','raw_atom_values','cell','box_origin','periodic')}
    require(v['raw_atom_values'].shape==(3000,13) and np.array_equal(v['atom_ids'],np.arange(1,3001)),'Source vector/row identity')
    raw=v['raw_atom_values'];chi=raw[:,0].copy()
    require(np.array_equal(raw[:,6],-chi) and np.array_equal(raw[:,7],-np.ones(3000)) and np.all(raw[:,8:10]==0),'Source signs/starts')
    require(np.all(v['periodic']==1),'Periodic geometry')
    with np.load(SOURCE/'reference-audit-v1/reference_vectors.npz',allow_pickle=False) as z:
        qref=z['q_kkt'].copy();lam=float(z['lambda_kkt'])
    # One explicit reference-certification product, outside all solver case counts.
    gradient=h@qref+chi;residual=gradient+lam
    scale=float(abs(h).sum(axis=1).max())*float(np.max(np.abs(qref)))+float(np.max(np.abs(chi)))+abs(lam)
    stationarity=float(np.max(np.abs(residual)));backward=stationarity/scale;neutrality=abs(math.fsum(qref))
    require(backward<=1e-12 and neutrality<=1e-10,'Independent same-H64 reference recheck')
    return h,chi,qref,v,pins,dict(H_reference_preflight=1,scaled_kkt_backward_error=backward,
        stationarity_linf=stationarity,neutrality_abs=neutrality,
        additional_reference_reductions='one sparse row-abs-sum maximum, three vector maxima and one charge sum; preflight only')

def saved_controls():
    root=WORKSPACE/'water3000_memory_feasibility_20260909/v1/counts-v1';groups={};pins={}
    for name,expected in CONTROL_PINS.items():
        path=root/(name+'.npz');require(sha(path)==expected,'Saved native-r3 membership '+name);pins[path]=expected
        with np.load(path,allow_pickle=False) as z:perm=z['permutation_original_row'].copy()
        groups[name]=canonical_groups(perm.reshape(-1,3),3000)
    return groups,pins

def approved_capture(root,custody_path,custody_sha):
    """Custody adapter is deliberately explicit and must be sealed by the parent.

    custody JSON schema: standard-partition-capture-custody-v1; files maps exact
    relative paths to {bytes,sha256}. The parent derives it from authenticated
    retrieval. This routine does not create or infer that approval.
    """
    root=Path(root).resolve();require(sha(custody_path)==custody_sha,'Parent-supplied custody identity')
    custody=json.loads(Path(custody_path).read_bytes())
    require(custody['schema']=='standard-partition-capture-custody-v1' and custody['status']=='PASS_AUTHENTICATED_RETRIEVAL','Custody schema/status')
    pins={Path(custody_path):custody_sha}
    for rel,spec in custody['files'].items():
        path=root/rel
        require(not path.is_symlink() and path.resolve().is_relative_to(root) and path.is_file(),'Custody path')
        require(path.stat().st_size==spec['bytes'] and sha(path)==spec['sha256'],'Custody file identity '+rel);pins[path]=spec['sha256']
    def checked(rel):
        require(rel in custody['files'],'Required captured file omitted from custody '+rel)
        return root/rel
    operation=json.loads(checked('operation.json').read_bytes())
    require(operation['status']=='PASS_FIXED_PARTITION_SCREEN' and operation['source_cases_started']==6,'Completed fixed partition screen')
    common=Path(__file__).resolve().parent.parent/'standard_partition_screen_v1/partition_common.py'
    require(sha(common)==COMMON_SHA,'Frozen graph/objective helper')
    spec=importlib.util.spec_from_file_location('fixed_partition_common_for_local_solver',common)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);pins[common]=COMMON_SHA
    manifest,graph=module.load_graph(checked('graph-manifest.json'),checked('graph.npz'),GRAPH_MANIFEST_SHA)
    require([c['case_id'] for c in operation['cases']]==[c['case_id'] for c in module.CASES],'Exact six result order')
    spent=float(operation['source_case_wall_seconds'])
    require(math.isfinite(spent) and 0<=spent<900,'Shared budget spent')
    require(abs(math.fsum(float(c['process']['wall_seconds']) for c in operation['cases'])-spent)<=1e-9,'Shared partition wall ledger')
    require(abs(float(operation['local_solver_budget_remaining_seconds'])-(900-spent))<=1e-9,'Remaining shared budget')
    groups={};cases=[]
    for case,record in zip(module.CASES,operation['cases']):
        process=record['process'];require(process['status']=='PASS_PROCESS' and process['returncode']==0,'Completed partition process')
        resultpath=checked(f"case-output/{case['case_id']}/result.json")
        result=json.loads(resultpath.read_bytes())
        require(result['status'] in ('PASS_PARTITION_CASE','CARDINALITY_INELIGIBLE') and result['objective_match'] is True,'Partition case gate')
        require(result['case']==case and result['source_metis_calls']==result['metis_calls']==1,'Case identity/no retry')
        require(result['graph_manifest_sha256']==GRAPH_MANIFEST_SHA,'Source graph manifest binding')
        label_spec=result['original_labels'];require(label_spec['file']=='case/original_labels.npz','Original-label path')
        path=checked(f"case-output/{case['case_id']}/case/original_labels.npz")
        require(sha(path)==label_spec['sha256'] and path.stat().st_size==label_spec['bytes'],'Original-label identity')
        with np.load(path,allow_pickle=False) as z:
            require(set(z.files)=={'labels'},'Original-label inventory');labels=z['labels'].copy()
        metrics=module.partition_metrics(graph,labels,1000)
        require(module.expected_objective(metrics,case)==result['returned_objective']==result['recomputed_objective'],'Recomputed source objective')
        require(metrics==result['metrics'],'Recomputed partition cardinality/traffic metrics')
        eligible=metrics['status']=='CARDINALITY_ELIGIBLE'
        require((result['status']=='PASS_PARTITION_CASE')==eligible,'Eligibility label')
        cases.append(dict(case_id=case['case_id'],eligible=eligible,metrics=metrics,result_sha256=sha(resultpath),labels_sha256=sha(path)))
        if eligible:groups[case['case_id']]=canonical_groups(np.stack([np.flatnonzero(labels==owner) for owner in range(1000)]),3000)
    return groups,cases,spent,pins
