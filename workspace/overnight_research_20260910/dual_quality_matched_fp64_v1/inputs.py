"""Pinned prior source/preparation/audit; no source work at import."""
from pathlib import Path
import json,math
import numpy as np
from scipy import sparse
from base_contract import require,sha,canonical_groups

HERE=Path(__file__).resolve().parent;PREVIOUS=HERE.parent/'saved_control_accuracy_screen_v1';WORKSPACE=HERE.parents[1]
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
MATRIX_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
PREPARATION_SHA='6e4e50db01c1fb771634d9059b1488b369ea2efe64a575c5b5cdc925a9a90452'
BATCH_SHA='8c72c6b9555158b17f53b1b41ba28430a53669654f9be2110c5de40f9e410344'
AUDIT_SHA='8b76b91b9e2fc141b2bbb77c8a5d0e49d04fe25bc3ca1ef4ffd210d611aba0ef'
BASE_SHA='b6b1045b814cc94ba8f29324f4dbda71074e6a2087e8c02bd836c2d0141897cf'
CASE_IDS=('jacobi','strength_greedy_r3')
PREVIOUS_CASE_IDS=('jacobi','identity_r3','atom_morton_r3','strength_greedy_r3')
PARTITION_SPENT=126.38024930197571;SAVED_SPENT=9.639868300000671
REMAINING=763.9798823980236

def validate_ledger(preparation,batch,audit):
    require(preparation['status']=='PASS_PREPARATION_NO_SOLVES' and preparation['standard_partition_comparison_complete'] is False,'Prior prepared scope')
    require(batch['status']=='COMPLETE_FOUR_SAVED_CONTROL_SCREEN' and batch['standard_partition_comparison_complete'] is False and
            batch['unrun_case_ids']==[],'Prior completed saved controls, incomplete METIS')
    require([c['case_id'] for c in batch['cases']]==list(PREVIOUS_CASE_IDS),'Prior fixed case order')
    require(all(c['status']=='PASS_TIGHT_JOINT_GATE' and c['result_accepted'] is True and c['returncode']==0 for c in batch['cases']),'Prior case success gates')
    require(audit['status']=='PASS_INDEPENDENT_FOUR_SAVED_CONTROL_AUDIT' and audit['preparation_sha256']==PREPARATION_SHA and
            audit['batch_sha256']==BATCH_SHA and audit['source_matrix_sha256']==MATRIX_SHA and audit['standard_partition_comparison_complete'] is False,'Prior independent audit')
    budget=batch['shared_budget'];times=[c['subprocess_wall_seconds'] for c in batch['cases']]
    require(all(isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v) and v>=0 for v in times),'Prior case durations')
    require(budget['shared_limit_seconds']==900 and abs(budget['partition_source_case_wall_seconds']-PARTITION_SPENT)<=1e-9 and
            abs(budget['local_solver_case_wall_seconds']-SAVED_SPENT)<=1e-9 and abs(math.fsum(times)-SAVED_SPENT)<=1e-9 and
            abs(budget['remaining_seconds']-REMAINING)<=1e-9 and abs(900-PARTITION_SPENT-SAVED_SPENT-REMAINING)<=1e-9,'Original combined 900-second budget')
    require(audit['shared_budget']==budget,'Audited budget agreement')
    require(preparation['partition_cases']==batch['partition_cases'] and len(batch['partition_cases'])==6,'Preserved six-case adverse METIS ledger')
    require([c['outcome'] for c in batch['partition_cases']]==['CARDINALITY_INELIGIBLE','CARDINALITY_INELIGIBLE',
        'TIMEOUT_NO_RETURNED_MEMBERSHIP','UNRUN_AFTER_TIMEOUT','UNRUN_AFTER_TIMEOUT','UNRUN_AFTER_TIMEOUT'],'Unchanged incomplete METIS outcomes')
    return dict(partition_seconds=PARTITION_SPENT,prior_saved_control_seconds=SAVED_SPENT,
                remaining_seconds=REMAINING,shared_limit_seconds=900)

def load_previous(load_matrix=False):
    prep=PREVIOUS/'preparation-v1';paths={prep/'preparation.json':PREPARATION_SHA,
        PREVIOUS/'batch-v1/batch.json':BATCH_SHA,PREVIOUS/'review/actual-audit-v1/result.json':AUDIT_SHA,
        HERE/'base_contract.py':BASE_SHA,SOURCE:MATRIX_SHA}
    for path,digest in paths.items():require(sha(path)==digest,'Preserved input/source identity '+str(path))
    m=json.loads((prep/'preparation.json').read_bytes());batch=json.loads((PREVIOUS/'batch-v1/batch.json').read_bytes())
    audit=json.loads((PREVIOUS/'review/actual-audit-v1/result.json').read_bytes());budget=validate_ledger(m,batch,audit)
    for path,digest in m['source_inputs'].items():paths[Path(path)]=digest
    for name,digest in m['scripts'].items():paths[PREVIOUS/name]=digest
    paths[prep/'groups.npz']=m['groups_sha256'];paths[prep/'problem.npz']=m['problem_sha256']
    for record in m['cases']:
        for field in ('ownership','traffic'):paths[prep/record[field+'_file']]=record[field+'_sha256']
    for path,digest in paths.items():require(sha(path)==digest,'Prior custody/data/code unchanged '+str(path))
    with np.load(prep/'groups.npz',allow_pickle=False) as z:
        require(tuple(z.files)==PREVIOUS_CASE_IDS,'Previous four-group inventory')
        groups={name:canonical_groups(z[name].copy(),3000) for name in CASE_IDS}
    with np.load(prep/'problem.npz',allow_pickle=False) as z:
        require(set(z.files)=={'chi','q_reference'},'Prior problem inventory');chi=z['chi'].copy();qref=z['q_reference'].copy()
    require(chi.dtype==qref.dtype==np.dtype('f8') and chi.shape==qref.shape==(3000,) and
            np.isfinite(chi).all() and np.isfinite(qref).all(),'Canonical source/reference vector schema')
    h=None
    if load_matrix:
        h=sparse.load_npz(SOURCE)
        require(h.shape==(3000,3000) and h.dtype==np.dtype('f8') and h.nnz==1259866 and h.has_canonical_format and h.has_sorted_indices,'Canonical source H64 arithmetic order')
    return h,chi,qref,groups,dict(budget=budget,partition_cases=batch['partition_cases'],
        standard_partition_comparison_complete=False,reference_preparation=m['reference_check'],
        new_reference_H_calls=0,scope='Reuses pinned independently audited same-H64 KKT reference; no new reference product'),paths
