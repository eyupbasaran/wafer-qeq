"""Local closed driver/raw-wire audit; no SDK invocation."""
from pathlib import Path
import numpy as np
import contract as c

EXPECTED_COUNTS=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=24,
    start_launch_calls=8,sum_launch_calls=8,d2h_calls=113,stop_calls=1)
def expected_operations():
    out=[('constructor',None,None),('load',None,None),('run',None,None)]
    def reads(rows):out.extend(('d2h',r['key'],r['symbol']) for r in rows)
    reads(c.INITIAL)
    for i in range(8):
        out.extend([('h2d',None,'input_bits'),('h2d',None,'run_config'),('launch',None,'start')]);reads(c.H_PLAN[i])
        out.extend([('h2d',None,'sum_input_bits'),('launch',None,'start_sum')]);reads(c.S_PLAN[i])
    reads(c.FINAL);out.append(('stop',None,None));return out
def check(output,fixture):
    p=Path(output);result=c.closed_json(c.read(p/'result.json',100000));session=c.closed_json(c.read(p/'capture.json',2*1024**2))
    c.need(result==session['result'] and result['status']=='PASS_ABI7_COMPONENT_READBACK_ONLY','Successful joined driver result')
    c.need(result['counters']==EXPECTED_COUNTS and result['runtime_sessions_requested']==1 and result['entrypoint_calls']==16
        and result['H_calls']==result['SUM_calls']==8 and result['sdk_stop_returned'] is True and result['readback_complete'] is True
        and result['primary_error'] is None and result['stop_error'] is None,'Exact completed session counters and no errors')
    for key in ('automatic_retry','matrix_h2d_operations','compiler_invocations','native_execution_proven','numerical_correctness_proven','performance_claimed','full_solver_qualified'):
        c.need(result[key] is False if key not in ('matrix_h2d_operations','compiler_invocations') else result[key]==0,'No unearned driver claim '+key)
    c.need(result['planned_d2h_wire_bytes']==c.D2H_WIRE_BYTES and result['planned_h2d_wire_bytes']==c.H2D_WIRE_BYTES,'Fixed wire volume')
    c.need(session['read_plan']==c.PLAN and len(session['records'])==len(c.PLAN),'Exact read plan')
    ops=session['operations'];c.need([(r['operation'],r.get('key'),r.get('symbol')) for r in ops]==expected_operations()
        and all(r['complete'] for r in ops),'Closed completed operation sequence')
    events=session['host_events'];c.need(len(events)==2*len(ops),'Begin/end event pair for every attempted call')
    for i,op in enumerate(ops):
        for j,stage in enumerate(('begin','end')):
            event=events[2*i+j];c.need(event['stage']==stage and event['operation']==op['operation'] and event.get('key')==op.get('key')
                and event.get('symbol')==op.get('symbol'),'Event operation join')
    raw=c.read(p/'capture.npz',2*1024**2);c.need(c.identity(raw)=={k:result['capture'][k] for k in ('bytes','sha256')},'Aggregate capture identity')
    cap=c.arrays(raw,c.SPEC,2*1024**2);paths=set()
    for expected,record in zip(c.PLAN,session['records']):
        c.need({k:record[k] for k in expected}==expected and record['complete'] is True,'Raw read record')
        name='raw/'+expected['key']+'.npz';c.need(record['path']==name and name not in paths,'Canonical unique raw path');paths.add(name)
        raw=c.read(p/name,100000);c.need(c.identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Raw file identity')
        a=c.arrays(raw,('wire_u32','values'),100000);decoded=c.decode(a['wire_u32'],expected)
        c.need(np.array_equal(decoded,a['values']) and np.array_equal(decoded,cap[expected['key']]),'Raw wire/decoded/aggregate equality')
    actual={v.relative_to(p/'raw').as_posix() for v in (p/'raw').rglob('*') if v.is_file()}
    c.need(actual=={x[4:] for x in paths} and all(not v.is_symlink() for v in (p/'raw').rglob('*')),'Closed raw inventory')
    c.check_capture(cap,fixture)
    return cap,dict(status='PASS_ABI7_CLOSED_DRIVER_RAW_CAPTURE',raw_wire_records=len(c.PLAN),
        H_calls=8,SUM_calls=8,sdk_sessions=1,native_execution_proven=False,external_receipt_and_ACK_required=True)
