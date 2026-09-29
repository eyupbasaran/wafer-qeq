"""Local-only saved wire/alias/protocol replay. This module is forbidden in the device package."""
import importlib.util,io,json
from pathlib import Path
import numpy as np
import contract as c
ORACLE=Path(__file__).resolve().parent.parent/'concurrent_halo_native_v1/fixture.py'
ORACLE_SHA='14668640636a7a1765f760b2e3fa4af42e14b754c7fdb75c57762d493680c801'
def archive(path):
    with np.load(io.BytesIO(c.read(path)),allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}
def check(folder,inputs,expected_provenance):
    folder=Path(folder);doc=c.closed_json(c.read(folder/'capture.json'));result=doc['result']
    c.need(result['status']=='PASS_SMALL_HALO_THREE_CALL_READBACK_ONLY' and result['primary_error'] is None and result['stop_error'] is None
        and result['readback_complete'] is True and result['sdk_stop_returned'] is True,'Successful complete session only')
    c.need(result['provenance']==expected_provenance,'Exact externally authenticated provenance')
    c.need(result['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=6,start_launch_calls=3,d2h_calls=72,stop_calls=1),'Exact no-retry SDK call census')
    for n,v in dict(runtime_sessions_requested=1,entrypoint_calls=3,compiler_invocations=0,matrix_h2d_operations=0,expected_output_h2d_operations=0,
        automatic_retry=False,simfab_numthreads=5,native_execution_proven=False,transport_qualified=False,solver_qualified=False,performance_claimed=False).items():
        c.need(type(result.get(n)) is type(v) and result[n]==v,'Exact session scope '+n)
    c.need(doc['read_plan']==c.PLAN and result['sequence']==[dict(epoch=e,rhs=r) for e,r in c.SEQUENCE],'Closed complete fixed three-entry plan')
    ops=doc['operations'];wantops=c.operations();c.need(len(ops)==len(wantops),'Exact ordered SDK operations')
    for got,want in zip(ops,wantops):
        c.need(got['complete'] is True and 'error' not in got and {k:v for k,v in got.items() if k not in ('complete','host_wall_seconds')}==want,'Successful ordered SDK stage')
    pin=dict(result['capture']);c.need(pin.pop('path')=='capture.npz' and c.identity(c.read(folder/'capture.npz'))==pin,'Closed combined capture hash')
    arrays=archive(folder/'capture.npz');c.need(set(arrays)==set(c.SPEC),'All72 normalized snapshots')
    records=doc['records'];c.need(len(records)==72,'Complete per-read evidence')
    c.need({p.name for p in (folder/'raw').iterdir()}=={r['key']+'.npz' for r in c.PLAN},'Closed raw snapshot directory')
    for record,row in zip(records,c.PLAN):
        c.need(record['complete'] is True and {k:record[k] for k in row}==row and record['path']=='raw/'+row['key']+'.npz','Exact raw descriptor')
        raw=c.read(folder/record['path']);c.need(c.identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Raw file identity')
        z=archive(folder/record['path']);c.need(set(z)=={'wire_u32','values'},'Closed raw archive')
        decoded=c.decode(z['wire_u32'],row);c.equal(decoded,z['values'],'Wire to saved values');c.equal(decoded,arrays[row['key']],'Wire to combined alias')
    c.check_metadata(arrays,inputs,'initial_');c.check_metadata(arrays,inputs,'final_')
    raw=c.read(ORACLE);c.need(c.identity(raw)['sha256']==ORACLE_SHA,'Pinned local-only transport oracle')
    s=importlib.util.spec_from_file_location('halo_local_word_audit',ORACLE);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);built=m.build();cases=[]
    for i,(e,rhs) in enumerate(c.SEQUENCE):
        c.check_echo(arrays,inputs,i);c.check_terminal(arrays,inputs,i)
        cases.append(m.check_capture({n:arrays['e%d_%s'%(e,n)] for n in c.EXPORTS},e,rhs,built))
    return dict(status='PASS_SMALL_HALO_SAVED_WORDS_AND_SESSION_ONLY',cases=cases,entries=3,readbacks=72,
        every_demand_padding_header_state_word_checked=True,initial_final_metadata_exact=True,
        transport_word_semantics_verified=True,native_execution_proven=False,external_receipt_and_ack_required=True,
        solver_qualified=False,performance_claimed=False,source_geometry_only=[4,3,36])
