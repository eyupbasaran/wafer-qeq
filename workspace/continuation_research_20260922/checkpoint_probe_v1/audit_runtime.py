"""Bind returned simulator custody to the independent three-H numerical checker."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import zipfile
sys.dont_write_bytecode=True
import numpy as np

BASE=Path(__file__).resolve().parent
CONTROL=BASE/'runtime_control_v1'
AUDITOR_SHA='79c8605663f85d1de16ddd2c07dc57d3f8413010394c600bee4f8810fbfb33da'
SESSION_PATH=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/validate_capture.py')
SESSION_SHA='63519bfbf93387b477b9c728755a7da49f413c75225e8a2a55b7ac2f394879d8'


def need(ok,label):
    if not ok: raise ValueError(label)


def identity(raw): return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def module(path,name,pin=None):
    raw=path.read_bytes()
    if pin: need(identity(raw)['sha256']==pin,'Pinned audit source: '+name)
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod
    exec(compile(raw,str(path),'exec'),mod.__dict__)
    return mod


def check_raw(output, records, capture):
    need(len(records)==5 and {r['symbol'] for r in records}==set(capture),'Five unique symbol records')
    for record in records:
        name=record['symbol']
        need(record['complete'] is True and record['path']=='raw/'+name+'.npz','Complete exact raw path')
        raw=(output/record['path']).read_bytes()
        need(identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Raw readback identity')
        with np.load(io.BytesIO(raw),allow_pickle=False) as z:
            need(set(z.files)=={'values','wire_u32'},'Closed raw archive')
            values=z['values'].copy();wire=z['wire_u32'].copy()
        extent=6 if name=='pilot_time' else {'pilot_input_bits':4,'pilot_status':24,
                                           'pilot_vectors':8,'pilot_scalars':12}[name]
        need(wire.dtype==np.dtype('u4') and wire.shape==(1500*extent,),'Widened SDK wire ABI')
        decoded=wire.reshape((30,50,extent),order='F').copy()
        if name=='pilot_time': decoded=(decoded & np.uint32(65535)).astype('u2')
        decoded=decoded.reshape((1500,extent),order='C')
        need(values.dtype==capture[name].dtype==decoded.dtype
             and np.array_equal(values,decoded) and np.array_equal(values,capture[name]),
             'SDK wire, decoded readback and merged capture agree')


def main():
    out=CONTROL/'numerical-audit-v1'
    out.mkdir(exist_ok=False)
    result=dict(status='FAIL_CHECKPOINT_PROBE_AUDIT',native_execution_proven=False,
                hardware_execution=False,full_solver_qualified=False,performance_claimed=False)
    try:
        launcher=module(CONTROL/'launch_once.py','checkpoint_runtime_verifier')
        launcher.prior()
        attempt=CONTROL/'runtime-v1';root=attempt/'retrieved'
        retrieval=json.loads((attempt/'result.json').read_text())
        need(retrieval['status']=='PASS_COMPLETE_RETRIEVAL','Complete runtime retrieval')
        manifest=json.loads((attempt/'intent.json').read_text())['manifest']
        proof=launcher.verify_return(root,manifest,dict(job=launcher.remote.JOB,
            returncode=retrieval['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False))
        need(proof['receipt_sha256']==retrieval['receipt_sha256'] and proof['operation_returncode']==0
             and proof['operation']['status']=='PASS_CHECKPOINT_PROBE_READBACK_ONLY','Successful bounded readback')
        driver=json.loads((root/'output/result.json').read_text())
        launcher.remote.verify_driver_result(driver)
        raw=(root/'output/capture.npz').read_bytes()
        need(identity(raw)=={k:driver['capture'][k] for k in ('bytes','sha256')},'Exact driver capture binding')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            need(len(z.infolist())==5 and sum(f.file_size for f in z.infolist())<=1000000,
                 'Bounded five-array capture')
        with np.load(io.BytesIO(raw),allow_pickle=False) as z:
            capture={n:z[n].copy() for n in z.files}
        session=module(SESSION_PATH,'checkpoint_generic_session_verifier',SESSION_SHA)
        session_proof=session.check_session(root/'output/capture.json',identity(raw))
        # Rebind each original SDK wire file, decoded readback, and merged capture.
        receipt=json.loads((root/'output/capture.json').read_text())
        check_raw(root/'output',receipt['records'],capture)
        reasons=sorted(map(int,np.unique(capture['pilot_status'][:,6])))
        result.update(receipt_sha256=proof['receipt_sha256'],capture=identity(raw),
            session_proof=session_proof,terminal_reason_values=reasons,source_candidate_sha256=launcher.remote.CANDIDATE_SHA,
            execution_environment='Cerebras SDK Fabric Simulator',native_execution_proven=True,
            initial_update_independently_replayed=False,native_division_accuracy_certified=False)
        if reasons==[1]:
            result.update(status='RESTART_NOT_EXERCISED',explanation='First checkpoint accepted; restart trace was not tested.')
        else:
            checker=module(BASE/'audit.py','checkpoint_trace_numeric',AUDITOR_SHA)
            h,chi,B=checker.load_problem()
            trace=checker.audit(capture,h,chi,B,check_hp=True)
            result.update(status=trace['status'],trace=trace)
            result['trace']['native_execution_proven']=True
    except Exception as exc:
        result['error']=repr(exc)
    with (out/'result.json').open('x') as f: json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k!='trace'},indent=2))
    return 0 if result['status']=='PASS_RESTART_TRACE_AND_HP_ONLY' else 2


if __name__=='__main__':raise SystemExit(main())
