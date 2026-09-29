"""Prepare one compact run only after the full thread-2 comparison passes."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
OLD_JOB='resident-clockfix50x30-threads2-runtime-v1-20260916'
NEW_JOB='resident-clockfix50x30-compact2-runtime-v1-20260916'
OLD_NS='/home/ubuntu/qeq-resident-pcg-clockfix50x30-threads2-20260916-runtime-v1'
NEW_NS='/home/ubuntu/qeq-resident-pcg-clockfix50x30-compact2-20260916-runtime-v1'
OLD_SCHEMA='resident-clockfix50x30-threads2-runtime-v1'
NEW_SCHEMA='resident-clockfix50x30-compact2-runtime-v1'
OLD_PASS='PASS_RUNTIME_TERMINAL_READBACK_ONLY'
NEW_PASS='PASS_COMPACT_RUNTIME_READBACK_ONLY'

def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(name,pin):
    raw=(HERE/name).read_bytes()
    if sha(raw)!=pin:raise ValueError('Pinned source changed: '+name)
    return raw.decode()
def once(text,before,after):
    if text.count(before)!=1:raise ValueError('Nonunique anchor: '+before)
    return text.replace(before,after,1)

def main():
    comparison_raw=(HERE/'comparison-t2-v1/result.json').read_bytes()
    comparison=json.loads(comparison_raw)
    if comparison['status']!='PASS_SINGLE_RUN_SIMULATOR_COMPARISON' or not comparison['identical_compiled_build']:
        raise ValueError('Full t2 baseline must pass first')
    ack_raw=(HERE/'runtime_t2_v1/acknowledgement-v1/result.json').read_bytes()
    ack=json.loads(ack_raw)
    if ack['status']!='PASS_EXACT_RECEIPT_ACKNOWLEDGED' or ack['receipt_sha256']!=comparison['candidate']['receipt_sha256']:
        raise ValueError('Exact t2 result custody must be closed first')
    driver=(HERE/'compact_driver_t2.py').read_bytes()
    if sha(driver)!='6219e1373807d3a7968eeed1a841251fb98db75e1d2e07079dbedb0a8718c249':
        raise ValueError('Reviewed compact driver')
    remote=read('runtime_t2_v1/remote_once.py','477c0a53eec0f8c52819d01389a42beba3610d397319a22c73b5fe9794b19802')
    remote=once(remote,OLD_NS,NEW_NS);remote=once(remote,OLD_JOB,NEW_JOB);remote=once(remote,OLD_SCHEMA,NEW_SCHEMA)
    remote=once(remote,'a366b0216bfb2ccca52c778d4af1751d3ddad60508f1864b363a203567fae84d',sha(driver))
    remote=once(remote,'PASS_TERMINAL_READBACK_ONLY','PASS_COMPACT_DEVELOPMENT_READBACK_ONLY')
    remote=once(remote,OLD_PASS,NEW_PASS)
    remote=once(remote,'d2h_calls=7','d2h_calls=6')
    remote=once(remote,"expected=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,",
        "expected=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',capture_schema='development-compact-v1',full_capture_qualification_possible=False,runtime_sessions_requested=1,entrypoint_calls=1,")
    remote=once(remote,"result=dict(status='FAIL_PREFLIGHT',compile_invocations=0,runtime_sessions_requested=0,",
        "result=dict(status='FAIL_PREFLIGHT',capture_scope='compact-development-only',full_capture_qualification_possible=False,compile_invocations=0,runtime_sessions_requested=0,")
    launch=read('runtime_t2_v1/launch_once.py','3a3178d37324ec57de65e7d0aa8af36ee6d1420aabd0b81749740bec7d8eea13')
    launch=once(launch,OLD_SCHEMA,NEW_SCHEMA)
    launch=once(launch,"DRIVER_RELATIVE='simulator_speed_v1/pilot_driver_t2.py'",
        "DRIVER_RELATIVE='simulator_speed_v1/compact_driver_t2.py'")
    check="""def prior():
    comparison_raw=t.regular_bytes(HERE.parent/'comparison-t2-v1/result.json')
    t.need(t.sha(comparison_raw)==%r,'Frozen full t2 comparison')
    baseline=json.loads(comparison_raw)
    t.need(baseline['status']=='PASS_SINGLE_RUN_SIMULATOR_COMPARISON','Fully qualified comparison')
    ack_raw=t.regular_bytes(HERE.parent/'runtime_t2_v1/acknowledgement-v1/result.json')
    t.need(t.sha(ack_raw)==%r,'Frozen t2 custody acknowledgment')
    t.need(json.loads(ack_raw)['receipt_sha256']==baseline['candidate']['receipt_sha256'],'Same t2 receipt')
"""%(sha(comparison_raw),sha(ack_raw))
    launch=once(launch,'def prior():\n',check)
    acknowledgment=read('runtime_t2_v1/acknowledge_once.py','94cccbcd30cbe189f5b6f595a3d6477d2e3524bc279d14c25334808d7986edcf')
    if acknowledgment.count(OLD_JOB)!=2 or acknowledgment.count(OLD_PASS)!=2:raise ValueError('Ack anchors')
    acknowledgment=acknowledgment.replace(OLD_JOB,NEW_JOB).replace(OLD_PASS,NEW_PASS)
    acknowledgment=once(acknowledgment,OLD_NS,NEW_NS)
    tests=(HERE/'runtime_t2_v1/test_launch_once.py').read_text()
    tests=once(tests,'PASS_TERMINAL_READBACK_ONLY','PASS_COMPACT_DEVELOPMENT_READBACK_ONLY')
    tests=once(tests,'d2h_calls=7','d2h_calls=6')
    tests=once(tests,"value=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,",
        "value=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',capture_schema='development-compact-v1',full_capture_qualification_possible=False,runtime_sessions_requested=1,entrypoint_calls=1,")
    target=HERE/'runtime_compact_t2_v1'
    if target.exists():raise ValueError('Fresh compact operation only')
    files={'remote_once.py':remote,'launch_once.py':launch,'acknowledge_once.py':acknowledgment,'test_launch_once.py':tests}
    for n,s in files.items():compile(s,n,'exec')
    target.mkdir()
    for n,s in files.items():
        with (target/n).open('x',encoding='utf8',newline='\n') as f:f.write(s)
    record=dict(status='PASS_COMPACT_TRANSPORT_PREPARED',full_t2_comparison_sha256=sha(comparison_raw),
        t2_acknowledgment_sha256=sha(ack_raw),compiler_invocations=0,network_connections=0,
        files={n:sha(s.encode()) for n,s in files.items()},compact_is_full_qualification=False)
    with (target/'derivation.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))

if __name__=='__main__':main()
