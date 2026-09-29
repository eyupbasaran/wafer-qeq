"""One prepared runtime; retrieve, acknowledge custody, then audit locally.

No compiler, retry, new campaign, cleanup, or VM shutdown. Failure evidence is
acknowledged independently of scientific success, keeping the VM guard disarmed.
"""
import contextlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
CONTROL=BASE/'runtime_control_v1'


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod)
    return mod


def save(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False)


def stage(name,fn):
    print(json.dumps(dict(stage=name,status='STARTING')),flush=True)
    with (CONTROL/(name+'.stdout.txt')).open('x') as out,(CONTROL/(name+'.stderr.txt')).open('x') as err:
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err): result=fn()
    print(json.dumps(dict(stage=name,status='RETURNED',returncode=result)),flush=True)
    return result


def main():
    launcher=module(CONTROL/'launch_once.py','checkpoint_pipeline_launcher')
    launcher.prior()
    save(CONTROL/'pipeline-intent.json',dict(runtime_sessions_at_most=1,H_applications_max=3,
         runtime_seconds=7200,compiler_invocations=0,automatic_retry=False,cleanup=False,shutdown=False))
    result=dict(status='FAIL_RUNTIME_PIPELINE',runtime_sessions_at_most=1,automatic_retry=False,
                full_solver_qualified=False,performance_claimed=False)
    retrieved=False
    try:
        stage('launch',launcher.launch)
        retrieval=json.loads((CONTROL/'runtime-v1/result.json').read_text())
        if retrieval['status']!='PASS_COMPLETE_RETRIEVAL':
            raise ValueError('Runtime transport incomplete; no retry or acknowledgement')
        retrieved=True
        result.update(receipt_sha256=retrieval['receipt_sha256'],operation=retrieval['operation'])
    except Exception as exc: result['error']=repr(exc)
    finally:
        if retrieved:
            try:
                ack=module(CONTROL/'acknowledge_once.py','checkpoint_pipeline_ack')
                rc=stage('acknowledge',lambda:ack.acknowledge(result['receipt_sha256']))
                result['results_acknowledged']=rc==0
                if rc: result['acknowledgement_error']='Inspect preserved acknowledgement capture; no retry'
            except Exception as exc: result['acknowledgement_error']=repr(exc)
    if retrieved and result['operation']['status']=='PASS_CHECKPOINT_PROBE_READBACK_ONLY':
        watchdog=BASE.parents[1]/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'
        args=[sys.executable,'-B',str(watchdog),'--output',str(CONTROL/'audit-command-v1'),
              '--limit','180',str(BASE/'audit_runtime.py')]
        # The local watchdog owns a CPU/wall budget and exactly one auditor child.
        try:
            rc=stage('audit',lambda:subprocess.run(args,check=False,timeout=210).returncode)
            result['audit_process_returncode']=rc
            if (CONTROL/'numerical-audit-v1/result.json').exists():
                audit=json.loads((CONTROL/'numerical-audit-v1/result.json').read_text())
                result['numerical_audit_status']=audit['status']
                result['status']=audit['status']
            else: result['status']='FAIL_LOCAL_AUDIT_INCOMPLETE'
        except Exception as exc: result['audit_error']=repr(exc)
    elif retrieved: result['status']=result['operation']['status']
    save(CONTROL/'pipeline-result.json',result)
    print(json.dumps(result,indent=2),flush=True)
    return 0 if result['status']=='PASS_RESTART_TRACE_AND_HP_ONLY' and result.get('results_acknowledged') else 2


if __name__=='__main__':raise SystemExit(main())
