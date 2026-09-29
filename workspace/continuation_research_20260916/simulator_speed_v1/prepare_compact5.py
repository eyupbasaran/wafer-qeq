"""Prepare one reduced-readback test against the completed five-thread reference.

No remote execution. Preserve failed thread1/thread2 experiments and their
blocked compact variants. This new branch has its own full-qualified reference.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PINS={
    'compact_driver_t2.py':'6219e1373807d3a7968eeed1a841251fb98db75e1d2e07079dbedb0a8718c249',
    'runtime_t2_v1/remote_once.py':'477c0a53eec0f8c52819d01389a42beba3610d397319a22c73b5fe9794b19802',
    'runtime_t2_v1/launch_once.py':'3a3178d37324ec57de65e7d0aa8af36ee6d1420aabd0b81749740bec7d8eea13',
    'runtime_t2_v1/acknowledge_once.py':'94cccbcd30cbe189f5b6f595a3d6477d2e3524bc279d14c25334808d7986edcf',
}
BASE_RECEIPT='dbfdf5bb3b14691e77e894da1bf2e710e6820333c07065e65fc1cef63753c75a'
JOB='resident-clockfix50x30-compact5-runtime-v1-20260916'
NS='/home/ubuntu/qeq-resident-pcg-clockfix50x30-compact5-20260916-runtime-v1'

def sha(raw):return hashlib.sha256(raw).hexdigest()

def read(name):
    raw=(HERE/name).read_bytes()
    if name in PINS and sha(raw)!=PINS[name]:raise ValueError('Pinned parent '+name)
    return raw.decode()

def once(text,before,after):
    if text.count(before)!=1:raise ValueError('Nonunique anchor: '+before)
    return text.replace(before,after,1)

def load(path,name):
    s=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def derive():
    return once(read('compact_driver_t2.py'),'simfab_numthreads=2','simfab_numthreads=5').encode()

def bounds(text):
    for old,new in [('runtime_seconds=5400','runtime_seconds=3600'),
                    ('runner_seconds=5580','runner_seconds=3780'),
                    ('outer_seconds=5640','outer_seconds=3840'),
                    ('transport_seconds=5880','transport_seconds=4080')]:
        text=once(text,old,new)
    return text

def transport_sources(reference_sha,ack_sha):
    driver=derive()
    remote=read('runtime_t2_v1/remote_once.py')
    for old,new in [
        ('/home/ubuntu/qeq-resident-pcg-clockfix50x30-threads2-20260916-runtime-v1',NS),
        ('resident-clockfix50x30-threads2-runtime-v1-20260916',JOB),
        ('resident-clockfix50x30-threads2-runtime-v1','resident-clockfix50x30-compact5-runtime-v1'),
        ('a366b0216bfb2ccca52c778d4af1751d3ddad60508f1864b363a203567fae84d',sha(driver)),
        ('PASS_TERMINAL_READBACK_ONLY','PASS_COMPACT_DEVELOPMENT_READBACK_ONLY'),
        ('PASS_RUNTIME_TERMINAL_READBACK_ONLY','PASS_COMPACT_RUNTIME_READBACK_ONLY'),
        ('d2h_calls=7','d2h_calls=6'),
    ]:remote=once(remote,old,new)
    remote=bounds(remote)
    remote=once(remote,"expected=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,",
        "expected=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',capture_schema='development-compact-v1',full_capture_qualification_possible=False,runtime_sessions_requested=1,entrypoint_calls=1,")
    remote=once(remote,"result=dict(status='FAIL_PREFLIGHT',compile_invocations=0,runtime_sessions_requested=0,",
        "result=dict(status='FAIL_PREFLIGHT',capture_scope='compact-development-only',full_capture_qualification_possible=False,compile_invocations=0,runtime_sessions_requested=0,")
    launch=read('runtime_t2_v1/launch_once.py')
    for old,new in [
        ('resident-clockfix50x30-threads2-runtime-v1','resident-clockfix50x30-compact5-runtime-v1'),
        ("DRIVER_RELATIVE='simulator_speed_v1/pilot_driver_t2.py'","DRIVER_RELATIVE='simulator_speed_v1/compact_driver_t5.py'"),
        ('time.time()+5700','time.time()+3900'),
        ('child.wait(timeout=5640)','child.wait(timeout=3840)'),
        ('time.time()+6600','time.time()+4800'),
    ]:launch=once(launch,old,new)
    check="""def prior():
    reference_raw=t.regular_bytes(HERE.parent/'compact5-reference-v1/result.json')
    t.need(t.sha(reference_raw)==%r,'Exact reverified full five-thread reference')
    reference=json.loads(reference_raw)
    t.need(reference['status']=='PASS_REVERIFIED_5THREAD_FULL_REFERENCE'
           and reference['receipt_sha256']==%r,'Completed full reference, not an aborted screen')
    ack_raw=t.regular_bytes(HERE.parents[1]/'clock_fix_v1/runtime_launch_v1/acknowledgement-v1/result.json')
    t.need(t.sha(ack_raw)==%r,'Exact acknowledged full reference')
    ack=json.loads(ack_raw)
    t.need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==reference['receipt_sha256'],
           'Reference custody closed')
"""%(reference_sha,BASE_RECEIPT,ack_sha)
    launch=once(launch,'def prior():\n',check)
    ack=read('runtime_t2_v1/acknowledge_once.py')
    oldjob='resident-clockfix50x30-threads2-runtime-v1-20260916'
    oldpass='PASS_RUNTIME_TERMINAL_READBACK_ONLY'
    if ack.count(oldjob)!=2 or ack.count(oldpass)!=2:raise ValueError('Ack anchors')
    ack=ack.replace(oldjob,JOB).replace(oldpass,'PASS_COMPACT_RUNTIME_READBACK_ONLY')
    ack=once(ack,'/home/ubuntu/qeq-resident-pcg-clockfix50x30-threads2-20260916-runtime-v1',NS)
    tests=read('runtime_t2_v1/test_launch_once.py')
    tests=once(tests,'PASS_TERMINAL_READBACK_ONLY','PASS_COMPACT_DEVELOPMENT_READBACK_ONLY')
    tests=once(tests,'d2h_calls=7','d2h_calls=6')
    tests=once(tests,"value=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,",
        "value=dict(status='PASS_COMPACT_DEVELOPMENT_READBACK_ONLY',capture_schema='development-compact-v1',full_capture_qualification_possible=False,runtime_sessions_requested=1,entrypoint_calls=1,")
    tests=bounds(tests)
    tests=once(tests,'time.time()+6600','time.time()+4800')
    tests=once(tests,'child.wait(timeout=5640)','child.wait(timeout=3840)')
    return {'remote_once.py':remote.encode(),'launch_once.py':launch.encode(),
            'acknowledge_once.py':ack.encode(),'test_launch_once.py':tests.encode()}

def local_sources():
    tests=read('test_compact.py')
    if tests.count('compact_driver_t2.py')!=2:raise ValueError('Compact test anchors')
    tests=tests.replace('compact_driver_t2.py','compact_driver_t5.py')
    tests=once(tests,'prepare_compact.py','prepare_compact5.py')
    tests=once(tests,'class Fake(old.Fake):\n',"""class Fake(old.Fake):
    def constructor(self,build,**kwargs):
        self.hit('constructor')
        assert kwargs=={'suppress_simfab_trace':True,'simfab_numthreads':5}
        return self
""")
    comparison=read('compare_compact.py')
    for old,new in [
        ('comparison-compact-v1','comparison-compact5-v1'),
        ("full.verify(HERE/'runtime_t2_v1/runtime-v1',2)",'full.verify(full.BASE,5)'),
        ('runtime_compact_t2_v1','runtime_compact_t5_v1'),
        ("stats['threads']==2","stats['threads']==5"),
        ("cfg['threading']['numThreads']==2","cfg['threading']['numThreads']==5"),
        ('Same 2-thread','Same 5-thread'),
        ("original=json.loads((HERE/'comparison-t2-v1/result.json').read_text())['baseline']",'original=reference'),
        ('threads=2','threads=5'),
        ('threads2_full_runtime_seconds','threads5_full_runtime_seconds'),
        ('threads2_compact_runtime_seconds','threads5_compact_runtime_seconds'),
    ]:comparison=once(comparison,old,new)
    return {'compact_driver_t5.py':derive(),'test_compact_t5.py':tests.encode(),
            'compare_compact_t5.py':comparison.encode()}

def main():
    target=HERE/'runtime_compact_t5_v1';refdir=HERE/'compact5-reference-v1'
    local=local_sources()
    if target.exists() or refdir.exists() or any((HERE/n).exists() for n in local):
        raise ValueError('Fresh compact5 preparation only')
    full=load(HERE/'compare_full.py','compact5_full_reference')
    reference,_,_,_=full.verify(full.BASE,5)
    if reference['receipt_sha256']!=BASE_RECEIPT:raise ValueError('Exact reference receipt')
    audit=reference.pop('audit')
    reference['status']='PASS_REVERIFIED_5THREAD_FULL_REFERENCE'
    reference_raw=json.dumps(reference,indent=2,allow_nan=False).encode()
    ack_raw=(HERE.parent/'clock_fix_v1/runtime_launch_v1/acknowledgement-v1/result.json').read_bytes()
    ack=json.loads(ack_raw)
    if ack['status']!='PASS_EXACT_RECEIPT_ACKNOWLEDGED' or ack['receipt_sha256']!=BASE_RECEIPT:
        raise ValueError('Exact completed reference acknowledgement')
    files=transport_sources(sha(reference_raw),sha(ack_raw))
    for name,raw in dict(local,**files).items():compile(raw,name,'exec')
    refdir.mkdir();target.mkdir()
    with (refdir/'result.json').open('xb') as f:f.write(reference_raw)
    with (refdir/'full-audit.json').open('x') as f:json.dump(audit,f,indent=2,allow_nan=False)
    for dest,mapping in [(HERE,local),(target,files)]:
        for name,raw in mapping.items():
            with (dest/name).open('xb') as f:f.write(raw)
    record=dict(status='PASS_COMPACT5_PREPARED_NOT_EXECUTED',baseline_receipt=BASE_RECEIPT,
        baseline_runtime_seconds=reference['runtime_command_wall_seconds'],reference_sha256=sha(reference_raw),
        network_connections=0,compiler_invocations=0,runtime_sessions=0,runtime_cap_seconds=3600,
        compiled_code_changed=False,compact_is_full_qualification=False,
        full_wire_words=703500,compact_wire_words=78217,
        files={n:dict(bytes=len(raw),sha256=sha(raw)) for n,raw in local.items()},
        transport_files={n:dict(bytes=len(raw),sha256=sha(raw)) for n,raw in files.items()})
    with (target/'derivation.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))

if __name__=='__main__':main()
