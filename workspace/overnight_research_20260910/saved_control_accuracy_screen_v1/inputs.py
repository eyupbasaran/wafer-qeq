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

PARTIAL_OPERATION_SHA='5a2a53644c13a5665d00d2bd2c4b1779bceaebab492a12ab7a1fa69fe1f23055'
PARTIAL_RETRIEVAL_SHA='0bcaf885ed485f905d1cafdb7036de66cd4621c3f3def65dfb71f0267d60c7d1'
PARTIAL_AUDIT_SHA='1eb5b6697b1668e90cd4124af70f3f0385950e2cff3142961532387bf15243f2'
PARTITION_SPENT=126.38024930197571
SAVED_CASE_IDS=('jacobi','identity_r3','atom_morton_r3','strength_greedy_r3')
PARTITION_CASE_IDS=('unweighted_cut_seed0','unweighted_cut_seed1','unweighted_vol_seed0',
                    'unweighted_vol_seed1','strength_cut_seed0','strength_cut_seed1')

def partial_ledger(operation,audit):
    """Validate the observed partial ledger; produce no numerical memberships."""
    require(operation['status']=='FAIL_SOURCE_CASE' and operation['source_cases_started']==3,'Exact partial operation')
    require([x['case_id'] for x in operation['cases']]==list(PARTITION_CASE_IDS[:3]),'Exact started-case order')
    require(audit['status']=='PASS_INDEPENDENT_PARTIAL_PARTITION_OPERATION_AUDIT' and
            audit['source_partitions_pass'] is False and audit['eligible_completed_cases']==0,'Independent partial audit')
    require(audit['unrun_case_ids']==list(PARTITION_CASE_IDS[3:]),'Three unrun cases remain missing evidence')
    require(audit['cut_cardinality_histogram']=={'0':65,'3':740,'4':195} and audit['cut_label_bitwise_equal'] is True,'Observed ineligibility')
    records=[];times=[]
    for i,item in enumerate(operation['cases']):
        p=item['process'];elapsed=p['wall_seconds']
        require(isinstance(elapsed,(int,float)) and not isinstance(elapsed,bool) and math.isfinite(elapsed) and elapsed>=0,'Finite case duration')
        times.append(elapsed)
        require(p['limit_seconds']==120 and p['memory_limit'] is False and p['output_limit'] is False and
                p['monitor_error'] is None and p['termination_error'] is None and p['owned_descendants_after_exit']==[],'Clean process/resource outcome')
        if i<2:
            require(p['status']=='PASS_PROCESS' and p['returncode']==0 and p['timeout'] is False and elapsed<=120 and
                    item['status']=='CARDINALITY_INELIGIBLE','Completed CUT is ineligible')
            outcome='CARDINALITY_INELIGIBLE'
        else:
            require(p['status']=='FAIL_PROCESS' and p['returncode']==143 and p['timeout'] is True and elapsed>=120,'Observed clean VOL timeout')
            outcome='TIMEOUT_NO_RETURNED_MEMBERSHIP'
        records.append(dict(case_id=item['case_id'],outcome=outcome,eligible_for_saved_control_screen=False,
                            source_process=p,solver_status='NO_METIS_GROUP_SOLVE'))
    spent=operation['source_case_wall_seconds']
    require(isinstance(spent,(int,float)) and not isinstance(spent,bool) and math.isfinite(spent) and
            abs(spent-PARTITION_SPENT)<=1e-9 and abs(math.fsum(times)-spent)<=1e-9,'Preserved shared partition duration')
    require(operation['source_case_budget_seconds']==900 and
            abs(operation['local_solver_budget_remaining_seconds']-(900-spent))<=1e-9,'Original shared budget')
    require(abs(audit['source_case_wall_seconds']-spent)<=1e-9 and
            abs(audit['remaining_local_solver_seconds']-(900-spent))<=1e-9,'Audited shared budget')
    for name in PARTITION_CASE_IDS[3:]:
        records.append(dict(case_id=name,outcome='UNRUN_AFTER_TIMEOUT',eligible_for_saved_control_screen=False,
                            source_process=None,solver_status='NO_METIS_GROUP_SOLVE'))
    return records,float(spent)

def approved_partial_capture(root,custody_path,custody_sha):
    """Parent seal authenticates all returned bytes plus independent partial audit.

    Root is standard_partition_screen_v2, not device-evidence-v1. Only saved
    memberships from saved_controls() can enter this screen; returned CUT labels
    are read exclusively to reproduce their ineligibility and graph objectives.
    """
    root=Path(root).resolve();require(sha(custody_path)==custody_sha,'Parent-supplied partial custody identity')
    custody=json.loads(Path(custody_path).read_bytes())
    require(custody['schema']=='saved-control-partial-partition-custody-v1' and
            custody['status']=='PASS_AUTHENTICATED_PARTIAL_RETRIEVAL','Partial custody schema/status')
    require(custody['standard_partition_comparison_complete'] is False and
            abs(custody['source_case_wall_seconds']-PARTITION_SPENT)<=1e-9 and
            abs(custody['shared_budget_remaining_seconds']-(900-PARTITION_SPENT))<=1e-9,'Partial custody scope and original budget')
    pins={Path(custody_path):custody_sha}
    for rel,spec in custody['files'].items():
        path=root/rel
        require(not path.is_symlink() and path.resolve().is_relative_to(root) and path.is_file(),'Custody path')
        require(path.stat().st_size==spec['bytes'] and sha(path)==spec['sha256'],'Custody file identity '+rel);pins[path]=spec['sha256']
    def checked(rel):
        require(rel in custody['files'],'Required partial captured file omitted '+rel)
        return root/rel
    def raw(rel):return checked('device-evidence-v1/'+rel)
    retrieval=raw('retrieval_manifest.json');operation_path=raw('operation.json')
    audit_path=checked('review/actual-partial-audit-v1/result.json')
    require(sha(retrieval)==PARTIAL_RETRIEVAL_SHA and sha(operation_path)==PARTIAL_OPERATION_SHA and
            sha(audit_path)==PARTIAL_AUDIT_SHA,'Pinned actual partial operation/retrieval/audit')
    retrieved=json.loads(retrieval.read_bytes())
    require(len(retrieved)==58,'Complete 58-file retrieved inventory')
    expected={'device-evidence-v1/'+rel for rel in retrieved}|{'device-evidence-v1/retrieval_manifest.json',
        'review/actual-partial-audit-v1/result.json','review/audit_actual_partial.py',
        'package-v1/identity.json','launch-v1/status.json','launch-v1/intent.json'}
    require(set(custody['files'])==expected,'Exact complete custody inventory')
    for rel,spec in retrieved.items():
        path=raw(rel);require(path.stat().st_size==spec['bytes'] and sha(path)==spec['sha256'],'Authenticated retrieved file '+rel)
    operation=json.loads(operation_path.read_bytes());audit=json.loads(audit_path.read_bytes())
    records,spent=partial_ledger(operation,audit)
    common=Path(__file__).resolve().parent.parent/'standard_partition_screen_v1/partition_common.py'
    require(sha(common)==COMMON_SHA,'Frozen graph/objective helper')
    spec=importlib.util.spec_from_file_location('fixed_partition_common_for_saved_controls',common)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);pins[common]=COMMON_SHA
    _,graph=module.load_graph(raw('graph-manifest.json'),raw('graph.npz'),GRAPH_MANIFEST_SHA)
    previous=None
    for i,case in enumerate(module.CASES[:2]):
        resultpath=raw(f"case-output/{case['case_id']}/result.json");result=json.loads(resultpath.read_bytes())
        require(result['status']=='CARDINALITY_INELIGIBLE' and result['objective_match'] is True and
                result['case']==case and result['source_metis_calls']==result['metis_calls']==1,'One completed ineligible CUT')
        require(result['graph_manifest_sha256']==GRAPH_MANIFEST_SHA,'Source graph binding')
        label_spec=result['original_labels'];require(label_spec['file']=='case/original_labels.npz','Original labels path')
        path=raw(f"case-output/{case['case_id']}/case/original_labels.npz")
        require(sha(path)==label_spec['sha256'] and path.stat().st_size==label_spec['bytes'],'Original label identity')
        with np.load(path,allow_pickle=False) as z:
            require(set(z.files)=={'labels'},'Original label inventory');labels=z['labels'].copy()
        metrics=module.partition_metrics(graph,labels,1000)
        require(metrics==result['metrics'] and metrics['status']=='CARDINALITY_INELIGIBLE','Recomputed ineligible metrics')
        require(module.expected_objective(metrics,case)==result['returned_objective']==result['recomputed_objective'],'Recomputed CUT objective')
        values,counts=np.unique(metrics['cardinalities'],return_counts=True)
        require(dict(zip(map(int,values),map(int,counts)))=={0:65,3:740,4:195},'Exact observed 0/3/4 cardinalities')
        if previous is not None:require(np.array_equal(labels,previous),'Observed duplicate seed outcomes')
        previous=labels
        records[i].update(metrics=metrics,result_sha256=sha(resultpath),labels_sha256=sha(path))
    for rel in ('case-output/unweighted_vol_seed0/result.json','case-output/unweighted_vol_seed0/case/result.json',
                'case-output/unweighted_vol_seed0/case/original_labels.npz'):
        require(rel not in retrieved and not (root/'device-evidence-v1'/rel).exists(),'No returned timeout result')
    intent=json.loads(raw('case-output/unweighted_vol_seed0/case/intent.json').read_bytes())
    require(intent['case']==module.CASES[2],'Timeout intent identifies the fixed third case')
    for name in PARTITION_CASE_IDS[3:]:
        prefix='case-output/'+name+'/'
        require(not any(rel.startswith(prefix) for rel in retrieved) and
                not (root/'device-evidence-v1/case-output'/name).exists(),'Unrun case must remain absent')
    require(audit['operation']==operation,'Audit retains exact partial operation')
    return records,spent,pins
