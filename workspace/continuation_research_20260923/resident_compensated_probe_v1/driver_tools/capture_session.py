"""Read-only raw-wire/session binding; external receipt and ACK remain separate."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import zipfile
import numpy as np

HERE=Path(__file__).resolve().parent

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path,limit):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular capture file')
    return path.read_bytes()
def arrays(raw,names,max_bytes=8*1024**2):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        need(len(entries)==len(names) and {v.filename for v in entries}=={n+'.npy' for n in names},'Closed bounded NPZ keys')
        need(sum(v.file_size for v in entries)<=max_bytes,'Uncompressed NPZ bound')
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {n:z[n].copy() for n in names}

def check_session(output,expected_capture):
    meta=json.loads(read(HERE/'helpers.json',65536))
    driver_path=HERE/'probe_driver.py';driver_raw=read(driver_path,65536)
    need(identity(driver_raw)==meta['files']['probe_driver.py'],'Pinned source driver ABI')
    spec=importlib.util.spec_from_file_location('resident_wire_driver',driver_path)
    d=importlib.util.module_from_spec(spec);exec(compile(driver_raw,str(driver_path),'exec'),d.__dict__)
    output=Path(output);need(output.is_dir() and not output.is_symlink(),'Regular output directory')
    raw=read(output/'capture.npz',8*1024**2);need(identity(raw)==expected_capture,'Externally bound merged capture identity')
    capture=arrays(raw,d.SPEC)
    receipt=json.loads(read(output/'capture.json',2*1024**2))
    result=json.loads(read(output/'result.json',2*1024**2))
    need(result==receipt['result'],'Driver result and capture receipt identical')
    for n,want in dict(status='PASS_TERMINAL_READBACK_ONLY',sdk_stop_returned=True,
        readback_complete=True,input_terminal_echo_exact=True,runtime_sessions_requested=1,
        entrypoint_calls=1,matrix_h2d_operations=0,compiler_invocations=0,kahan_entrypoint_calls=0,
        automatic_retry=False,host_roundtrips_between_updates=0,numerical_correctness_proven=False,
        full_solver_qualified=False,device_timing_qualified=False,external_process_custody_required=True).items():
        need(type(result.get(n)) is type(want) and result[n]==want,'Exact session result '+n)
    need(result['primary_error'] is None and result['stop_error'] is None,'No swallowed SDK errors')
    need(result['capture']==dict(path='capture.npz',owner_order='owner=40*y+x',**expected_capture),'Capture receipt identity')
    expected_counts=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,
        start_launch_calls=1,d2h_calls=len(d.SPEC),stop_calls=1)
    need(result['counters']==expected_counts,'Exact one-session calls')
    ops=receipt['operations'];expected=['constructor','load','run','h2d','launch']+['d2h']*len(d.SPEC)+['stop']
    need(len(ops)==len(expected) and [r['operation'] for r in ops]==expected,'Exact uninterrupted operation order')
    for row in ops:
        need(row['complete'] is True and 'error' not in row,'Every planned SDK operation completed')
        need(np.isfinite(row['host_wall_seconds']) and row['host_wall_seconds']>=0,'Bounded finite host duration')
    need(ops[3]['symbol']=='pilot_input_bits' and ops[3]['extent']==6 and ops[4]['symbol']=='start','Only input upload and external start')
    reads=ops[5:-1]
    need([r['symbol'] for r in reads]==list(d.SPEC),'Exact terminal read order')
    records=receipt['records'];need(len(records)==len(d.SPEC) and [r['symbol'] for r in records]==list(d.SPEC),'Every original wire record once')
    need(receipt['specification']=={n:dict(extent=e,dtype=k) for n,(e,k) in d.SPEC.items()},'Exact saved ABI')
    for record,op,(name,(extent,kind)) in zip(records,reads,d.SPEC.items()):
        need(record['complete'] is True and record['path']=='raw/'+name+'.npz','Complete canonical raw capture path')
        need(op['extent']==extent and op['device_type']==('u16' if kind=='u2' else 'u32'),'Readback transport metadata')
        raw=read(output/record['path'],2*1024**2)
        need(identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Every exact original raw file')
        data=arrays(raw,('values','wire_u32'),2*1024**2)
        wire=data['wire_u32'];decoded=d.from_wire(wire,extent,kind)
        for a in (data['values'],capture[name]):
            need(a.dtype==decoded.dtype and a.shape==decoded.shape and np.array_equal(a,decoded),'Wire/decoded/merged bit identity')
        need(record['extent']==extent and record['owner_shape']==[1000,extent] and record['dtype']==np.dtype(kind).str
            and record['widened_wire_shape']==[1000*extent],'Exact raw record ABI')
    immutable=d.load_input(HERE/'fixture-v1/native-inputs.npz').reshape(1000,6)
    need(np.array_equal(capture['pilot_input_bits'],immutable),'Independently pinned immutable input echo')
    reasons=sorted(map(int,np.unique(capture['pilot_status'][:,6])))
    need(result['terminal_reason_values']==reasons and result['distinct_terminal_reasons']==len(reasons),'Reason summary matches words')
    return dict(status='PASS_EXACT_RAW_WIRE_AND_SESSION_ONLY',capture=expected_capture,
        wire_records=len(d.SPEC),runtime_sessions=1,external_starts=1,intervening_host_transfers=0,
        terminal_reason_values=reasons,native_execution_proven=False,numerical_audit_required=True,
        external_receipt_and_ack_required=True,performance_claimed=False),capture
