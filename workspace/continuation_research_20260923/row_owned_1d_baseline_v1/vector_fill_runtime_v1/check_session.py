"""Bind all 19 raw readbacks to the merged capture and exact one-call schedule."""
from pathlib import Path
import numpy as np
import contract as c

def check_session(output,expected_capture,q,prefix):
    output=Path(output);c.need(output.is_dir() and not output.is_symlink(),'Regular output directory')
    allowed={'capture.npz','capture.json','result.json'}|{'raw/'+r['key']+'.npz' for r in c.PLAN}
    found=set()
    for p in output.rglob('*'):
        c.need(not p.is_symlink(),'No output links')
        if p.is_file():found.add(p.relative_to(output).as_posix())
        else:c.need(p.is_dir() and p.relative_to(output).as_posix()=='raw','No extra output directory')
    c.need(found==allowed,'Closed driver output inventory')
    raw=c.read(output/'capture.npz',2*1024**2)
    c.need(c.identity(raw)==expected_capture,'Externally bound merged capture')
    capture=c.arrays(raw,c.SPEC,2*1024**2)
    meta=c.closed_json(c.read(output/'capture.json',500000));result=c.closed_json(c.read(output/'result.json',100000))
    c.need(meta['result']==result,'Duplicate result consistency')
    for k,want in dict(status='PASS_NAIVE_HP_PROFILE_READBACK_ONLY',sdk_stop_returned=True,readback_complete=True,
        runtime_sessions_requested=1,entrypoint_calls=1,matrix_h2d_operations=0,compiler_invocations=0,
        automatic_retry=False,checkpoint_update=55,q_input_bits_sha256=c.Q55_SHA,
        gather_replica_reads=0,omitted_optional_replica_reads=8,
            complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,
        numerical_correctness_proven=False,performance_claimed=False,full_solver_qualified=False,
        independent_protocol_and_numerical_audit_required=True,external_receipt_and_ack_required=True,
        planned_d2h_wire_bytes=640000,planned_h2d_wire_bytes=32000,simfab_numthreads=5).items():
        c.need(type(result.get(k)) is type(want) and result[k]==want,'Exact session result '+k)
    c.need(result['primary_error'] is None and result['stop_error'] is None,'No SDK/stop error')
    c.need(result['capture']==dict(path='capture.npz',**expected_capture),'Capture receipt')
    counts=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=3,start_launch_calls=1,d2h_calls=19,stop_calls=1)
    c.need(result['counters']==counts,'Exact SDK operation counts')
    expected=['constructor','load','run']+['d2h']*4+['h2d']*3+['d2h']*3+['launch']+['d2h']*12+['stop']
    ops=meta['operations'];c.need([r['operation'] for r in ops]==expected,'Exact one-start operation sequence')
    for r in ops:c.need(r['complete'] is True and 'error' not in r and np.isfinite(r['host_wall_seconds']) and r['host_wall_seconds']>=0,'Completed timed SDK call')
    writes=[r for r in ops if r['operation']=='h2d']
    for r,n in zip(writes,('input_bits','run_config','output_bits')):
        want=dict(symbol=n,extent=c.COMMON[n][0],kind='u4',x=0,y=0,width=40,height=25)
        c.need(all(r.get(k)==v for k,v in want.items()),'Only fixed input/config/poison writes')
    c.need([r for r in ops if r['operation']=='launch'][0]['symbol']=='start','Only start entrypoint')
    c.need(meta['read_plan']==c.PLAN and meta['gather_samples']==[list(v) for v in c.SAMPLES],'Frozen readback plan')
    reads=[r for r in ops if r['operation']=='d2h'];records=meta['records']
    c.need(len(records)==19,'19 raw records exactly')
    for row,op,record in zip(c.PLAN,reads,records):
        c.need(all(op.get(k)==v and record.get(k)==v for k,v in row.items()),'Exact rectangle/readback metadata')
        path='raw/'+row['key']+'.npz'
        c.need(record['complete'] is True and record['path']==path,'Complete canonical raw record')
        raw=c.read(output/path,500000);c.need(c.identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Raw file identity')
        a=c.arrays(raw,('wire_u32','values'),500000);decoded=c.decode(a['wire_u32'],row)
        for x in (a['values'],capture[row['key']]):
            c.need(x.shape==decoded.shape and x.dtype==decoded.dtype and np.array_equal(x,decoded),'Wire/value/capture exact equality')
    c.need(c.identity(q.tobytes())['sha256']==c.Q55_SHA,'Pinned immutable q55')
    proof=c.check_capture(capture,q,prefix)
    proof.update(raw_wire_records=19,session_operation_count=len(ops),capture=expected_capture,
        runtime_sessions=1,external_starts=1,native_execution_proven=False,
        scope='Raw/session/protocol only; independently authenticated runtime receipt and ACK still required')
    return proof,capture
