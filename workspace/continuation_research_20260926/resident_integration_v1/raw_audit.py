"""Join saved ABI27 transfer words to the endpoint audit; custody remains external."""
import importlib.util
import json
from pathlib import Path
import numpy as np
import endpoint_audit as endpoint

HERE = Path(__file__).resolve().parent


def portable_contract(folder=HERE/'portable-v1'):
    freeze=json.loads((folder/'FREEZE.json').read_bytes())
    raw=(folder/'contract.py').read_bytes()
    endpoint.need(endpoint.digest(raw)==freeze['contract.py']['sha256'] and len(raw)==freeze['contract.py']['bytes'], 'Frozen portable contract')
    spec=importlib.util.spec_from_file_location('resident_raw_contract',folder/'contract.py')
    c=importlib.util.module_from_spec(spec);exec(compile(raw,str(folder/'contract.py'),'exec'),c.__dict__)
    return c


def audit(folder,fixture,arm,problem=None):
    folder=Path(folder);c=portable_contract()
    inputs,init,_=c.load_inputs(fixture)
    result_raw=c.read(folder/'result.json');result=c.closed_json(result_raw)
    meta_raw=c.read(folder/'capture.json');meta=c.closed_json(meta_raw)
    c.need(meta['result']==result and result['arm']==arm and result['status']=='PASS_RESIDENT_READBACK_ABI27_ONLY','Clean ABI27 saved session')
    c.need(result['error'] is None and result['stop_error'] is None and result['sdk_stop_returned'] is True
        and result['readback_complete'] is True,'Clean stop and complete readback')
    rows=c.plan(arm)
    c.need(result['counters']==dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=len(rows),stops=1),'Exactly one cold entry and input upload')
    c.need(result['compiler_invocations']==result['expected_output_h2d']==result['matrix_h2d']==0 and
        result['automatic_retry'] is False and result['full_solver_qualified'] is False and result['H_applications_cap']==400,'No hidden computation or claim')
    c.need(result['readback_protocol']=='abi27_fixed_static_prefixes_full_dynamic' and
        result['full_runtime_CSR_persistence_verified'] is False and result['full_runtime_metadata_persistence_verified'] is False
        and result['unread_static_tail_bytes_observed'] is False,'Exact static-readback limits')
    raw=c.read(folder/'capture.npz');c.need(c.identity(raw)=={k:result['capture'][k] for k in ('bytes','sha256')},'Closed capture identity')
    capture=c.arrays(raw);c.check_capture(capture,inputs,init,arm)
    c.need(meta['read_plan']==rows and len(meta['records'])==len(rows),'Complete fixed read plan')
    paths={p.name for p in (folder/'raw').iterdir() if p.is_file()}
    c.need(paths=={r['key']+'.npz' for r in rows},'Closed raw inventory')
    for row,record in zip(rows,meta['records']):
        c.need(all(record[k]==v for k,v in row.items()) and record['complete'] is True,'Complete raw record grammar')
        c.need(record['path']=='raw/'+row['key']+'.npz','Exact raw path')
        raw=c.read(folder/record['path']);c.need(c.identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Raw transfer identity')
        data=c.arrays(raw);c.need(set(data)=={'wire_u32','values'},'Closed wire/value pair')
        decoded=c.decode(data['wire_u32'],row)
        c.need(np.array_equal(decoded,data['values']) and np.array_equal(decoded,capture[row['key']]),'Every raw wire word joins the endpoint')
    operations=meta['operations']
    c.need(all(v['complete'] is True for v in operations),'No incomplete SDK operation')
    expected=['constructor','load','run']+['d2h']*sum(r['key'].startswith('initial_') for r in rows)+['h2d','d2h','launch']+['d2h']*sum(r['key'].startswith('final_') for r in rows)+['stop']
    c.need([v['operation'] for v in operations]==expected,'Exact one-session operation order')
    c.need([v['symbol'] for v in operations if v['operation']=='h2d']==['pilot_input_bits'],'Only method inputs uploaded')
    c.need([v['symbol'] for v in operations if v['operation']=='launch']==['start'],'One external start')
    final={key[6:]:value for key,value in capture.items() if key.startswith('final_')}
    numerical=endpoint.audit_terminal(final,problem if problem is not None else endpoint.load_problem(),arm)
    return dict(status='PASS_LOCAL_RAW_ABI27_AUDIT_PENDING_NATIVE_CUSTODY',arm=arm,numerical=numerical,
        session_result=c.identity(result_raw),session_metadata=c.identity(meta_raw),recorded_provenance=result['provenance'],
        actual_compile_admission_verified_here=False,actual_source_ELF_binding_verified_here=False,
        external_receipt_ACK_fatal_and_process_custody_required=True,
        native_execution_proven=False,full_solver_qualified=False,publication_claim=False)
