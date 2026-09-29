"""Local raw/numerical/admission/clock joins. Outer runtime custody stays external."""
import argparse
import json
from pathlib import Path
import types
import numpy as np
import contract as c
import audit_saved

HERE=Path(__file__).resolve().parent
COST=HERE.parents[1]/'independent_review_v1/cost_summary.py'
COST_SHA='0dd6a44b71847399918825c7533ca05be32788e49744151e258e51c620fc735b'

def cost_helper():
    raw=c.read(COST);c.need(c.identity(raw)['sha256']==COST_SHA,'Pinned independent clock helper')
    module=types.ModuleType('independent_matched_clock_summary');module.__file__=str(COST)
    exec(compile(raw,str(COST),'exec'),module.__dict__)
    return module

def candidate_from_admission(admission):
    wanted=admission['source_manifest_sha256'];matches=[]
    for name,pin in admission['evidence_files'].items():
        if pin['sha256']==wanted:
            raw=c.read(name);c.need(c.identity(raw)==pin,'Exact actual candidate evidence bytes');matches.append((name,c.closed_json(raw)))
    c.need(len(matches)==1,'One authenticated candidate manifest in compile evidence')
    path,m=matches[0]
    c.need(m['schema']=='matched-full3000-operator-source-v1' and m['arm']==admission['arm'] and
        m['params']==dict(pcols=40,prows=25) and m['RHS']==1 and m['operator_entries']==2,'Same source experiment scope')
    c.need(m['sources']==admission['source_inventory'] and m['fixture']['sha256']==c.INITIALIZER_SHA,'Exact source/fixture join')
    for name,(extent,kind) in c.COMMON.items():
        dtype='u16' if kind=='u2' else 'f32' if name in ('precheck_result','ready_result','done_result') else 'u32'
        c.need(m['exports'][name]==[dtype,extent],'Unchanged complete dynamic source ABI '+name)
    return m,path

def joined_audit(capture,fixture,arm,admission_path,admission_sha):
    capture=Path(capture);raw=c.read(admission_path)
    c.need(c.identity(raw)['sha256']==admission_sha,'Explicit actual compile admission SHA')
    admission=c.closed_json(raw)
    c.need(admission['status']=='PASS_ACTUAL_COMPILE_ADMISSION' and admission['schema']=='matched-geometric-two-H-compile-admission-v1' and
        admission['arm']==arm and admission['fixture_manifest_sha256']==c.FIXTURE_SHA and admission['initializer_archive_sha256']==c.INITIALIZER_SHA,'Actual matched compile admission')
    c.need(admission['all_initializers_verified'] is True and admission['stored_compute_images']==1000 and
        admission['compile_ack_verified'] is True and admission['max_low_memory_end']<=48128 and admission['max_low_load_end']<=48128,'All-byte compiled gate retained')
    candidate,path=candidate_from_admission(admission)
    session=c.closed_json(c.read(capture/'result.json'))
    c.need(session['provenance']==admission,'Runtime recorded exactly this actual compile admission')
    result=audit_saved.audit(capture,fixture,arm,c.FIXTURE_SHA)
    saved_raw=c.read(capture/'capture.npz')
    c.need(c.identity(saved_raw)=={k:session['capture'][k] for k in ('bytes','sha256')},'Re-read exact audited capture')
    values=c.arrays(saved_raw);helper=cost_helper()
    clock=helper.summarize(values['final_time_words']);root=helper.common_root_span(values['final_root_time'])
    c.need(root['cycles']==result['root_common_bracket_cycles'],'Independent root arithmetic equals raw numerical/protocol audit')
    c.need(c.identity(c.read(admission_path))['sha256']==admission_sha,'Admission unchanged throughout local audit')
    result.update(status='PASS_LOCAL_TWO_H_V2_PIPELINE_PENDING_OUTER_CUSTODY',compile_admission_sha256=admission_sha,
        source_manifest_sha256=admission['source_manifest_sha256'],candidate_manifest_path=path,
        arithmetic_variant=candidate.get('arithmetic_variant','explicit-dsr-checked-v1'),
        independent_clock_helper_sha256=COST_SHA,local_clock_summary=clock,root_common_clock_summary=root,
        local_pipeline_source=c.identity(c.read(__file__)))
    return result,values

def pair(dense, sparse, dense_values, sparse_values):
    c.need(dense['arm']=='dense' and sparse['arm']=='sparse','Fixed paired arms')
    c.need(dense['arithmetic_variant']==sparse['arithmetic_variant'],'No mixed-arithmetic dense/sparse comparison')
    for result in (dense,sparse):
        c.need(result['status']=='PASS_LOCAL_TWO_H_V2_PIPELINE_PENDING_OUTER_CUSTODY' and
            result['all6000_output_words_exact'] is True and result['all40000_terminal_status_words_exact'] is True and
            result['full_runtime_CSR_persistence_verified'] is False and result['full_runtime_metadata_persistence_verified'] is False,'Full dynamic qualification and explicit prefix limits')
    clocks=cost_helper().compare(dense_values['final_time_words'],sparse_values['final_time_words'],
        dense_values['final_root_time'],sparse_values['final_root_time'])
    return dict(status='PASS_LOCAL_MATCHED_TWO_H_V2_PAIR_PENDING_OUTER_CUSTODY',arithmetic_variant=dense['arithmetic_variant'],
        dense=dense,sparse=sparse,clock_comparison=clocks,publication_claim=False,native_execution_proven=False,
        performance_claim_admitted=False,external_runtime_receipt_ACK_fatal_scan_and_source_binding_required=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    for arm in ('dense','sparse'):
        p.add_argument('--'+arm+'-capture',type=Path,required=True);p.add_argument('--'+arm+'-admission',type=Path,required=True)
        p.add_argument('--'+arm+'-admission-sha256',required=True)
    a=p.parse_args()
    d,dv=joined_audit(a.dense_capture,a.fixture,'dense',a.dense_admission,a.dense_admission_sha256)
    s,sv=joined_audit(a.sparse_capture,a.fixture,'sparse',a.sparse_admission,a.sparse_admission_sha256)
    result=pair(d,s,dv,sv)
    with a.output.open('x',encoding='utf8') as out:json.dump(result,out,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],root_comparison=result['clock_comparison']['root_common_paid_bracket']['comparison'],native_execution_proven=False)))
