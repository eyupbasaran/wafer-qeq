"""One bounded trace runtime, closed retrieval/acknowledgement, local log parsing."""
import contextlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
BASE=Path(__file__).resolve().parent
CONTROL=BASE/'runtime_control_v1'


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    spec.loader.exec_module(mod)
    return mod


def save(path,value):
    with path.open('x') as f:
        json.dump(value,f,indent=2,allow_nan=False)


def stage(name,fn):
    print(json.dumps(dict(stage=name,status='STARTING')),flush=True)
    with (CONTROL/(name+'.stdout.txt')).open('x') as out,(CONTROL/(name+'.stderr.txt')).open('x') as err:
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            result=fn()
    print(json.dumps(dict(stage=name,status='RETURNED',returncode=result)),flush=True)
    return result


def parse_retained():
    import hashlib
    prep=json.loads((CONTROL/'preparation.json').read_text())
    path=BASE/'trace_evidence.py'
    raw=path.read_bytes()
    pin=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    if pin!=prep['provenance']['trace_parser']:
        raise ValueError('Retained trace parser identity changed')
    parser=module(path,'retained_checkpoint_trace_parser')
    log=CONTROL/'runtime-v1/retrieved/sim.log'
    with log.open('rb') as stream:
        result=parser.parse_stream(stream)
    save(CONTROL/'trace-evidence.json',result)
    return result


def main():
    launcher=module(CONTROL/'launch_once.py','trace_pipeline_launcher')
    launcher.prior()
    save(CONTROL/'pipeline-intent.json',dict(runtime_sessions_at_most=1,H_applications_max=3,
         runtime_seconds=3600,compiler_invocations=0,automatic_retry=False,cleanup=False,shutdown=False))
    result=dict(status='FAIL_TRACE_DIAGNOSTIC_PIPELINE',runtime_sessions_at_most=1,
                automatic_retry=False,full_solver_qualified=False,numerical_correctness_proven=False,
                performance_claimed=False,deadlock_proven=False)
    retrieved=False
    try:
        stage('launch',launcher.launch)
        retrieval=json.loads((CONTROL/'runtime-v1/result.json').read_text())
        if retrieval['status']!='PASS_COMPLETE_RETRIEVAL':
            raise ValueError('Incomplete retrieval: no retry or acknowledgement')
        retrieved=True
        result.update(receipt_sha256=retrieval['receipt_sha256'],operation=retrieval['operation'])
    except Exception as exc:
        result['error']=repr(exc)
    finally:
        if retrieved:
            try:
                ack=module(CONTROL/'acknowledge_once.py','trace_pipeline_ack')
                rc=stage('acknowledge',lambda:ack.acknowledge(result['receipt_sha256']))
                result['results_acknowledged']=rc==0
                if rc:
                    result['acknowledgement_error']='Inspect preserved acknowledgement; no retry'
            except Exception as exc:
                result['acknowledgement_error']=repr(exc)
    # Timeout or incomplete D2H does not suppress retained progress evidence.
    if retrieved:
        try:
            evidence=parse_retained()
            result['trace_evidence_status']=evidence['status']
            result['trace_classification']=evidence.get('classification')
            result['trace_marker_count']=evidence.get('marker_count',0)
            result['status']=('PASS_TRACE_DIAGNOSTIC_EVIDENCE_ONLY'
                if evidence['status']=='PASS_LOG_EVIDENCE_ONLY' and evidence.get('marker_count',0)>0
                else 'FAIL_TRACE_DIAGNOSTIC_NO_VALID_MARKERS')
        except Exception as exc:
            result['trace_error']=repr(exc)
    save(CONTROL/'pipeline-result.json',result)
    print(json.dumps(result,indent=2),flush=True)
    return 0 if result['status']=='PASS_TRACE_DIAGNOSTIC_EVIDENCE_ONLY' and result.get('results_acknowledged') else 2


if __name__=='__main__': raise SystemExit(main())
