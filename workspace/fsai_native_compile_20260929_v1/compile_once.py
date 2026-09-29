"""Fresh ABI31 compile-only custody. One launch; preserved failures are terminal."""
import base64,hashlib,json,sys,time,types,subprocess
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
BASE=R/'continuation_research_20260926/experiment_control_v2'
OUT=H/'compile-v1';CAND=H/'candidate-v1'
END=int(datetime.fromisoformat('2026-09-29T22:57:57+00:00').timestamp())
FREEZE=int(datetime.fromisoformat('2026-09-29T21:42:57+00:00').timestamp())
PINS={
 'control.py':(BASE/'control.py','0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0'),
 'bootstrap.py':(BASE/'bootstrap.py','3f8bcc8b9627eab2575bad711a46e8b6e7c649bee59d3dfbb6bd4cfad417d246'),
 'acknowledge.py':(BASE/'acknowledge.py','2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2'),
 'remote_compile.py':(R/'continuation_research_20260928/selective_compile_selective_v1/retrieval-v1/retrieved/remote_compile.py','0b2dffd759a772635ce447b0edd921d6a2474a29afc6fdf566d94c698a6eb44f'),
 'process_support.py':(R/'continuation_research_20260928/dense_runtime_tools_v1/process_support.py','6fc94275189a1a6b2623d43df3e45a186ea3f0e7c0228bd18f4ff793f4d2b1ef'),
 'elf_gate.py':(R/'continuation_research_20260923/compensated_arithmetic_probe_v1/attempt-v1/retrieved/elf_gate.py','49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21')}
def pinned(name):
    p,d=PINS[name];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==d,name
    return raw
def replace(s,a,b):
    assert s.count(a)==1,a[:100]
    return s.replace(a,b)
def load_control():
    c=types.ModuleType('control');c.__file__=str(Path(__file__).resolve())
    source=pinned('control.py').decode().split("if __name__=='__main__':")[0]
    exec(compile(source,str(PINS['control.py'][0]),'exec'),c.__dict__)
    c.WORKSPACE=R;c.OLD=R/'continuation_research_20260923';c.DEADLINE=END
    c.COLLECTOR=c.OLD/'row_owned_1d_baseline_v1/concurrent_halo_compile_v3/collector.py'
    c.HELPERS={n:PINS[n] for n in ('process_support.py','elf_gate.py')}
    c.COLLECTOR_SHA='c9228565fd604ceb637b334d8ef03b130d944f57cafc05c941dad14775309d2a'
    original=c.collector
    def bounded_collector():
        m=original();q=m.query
        def bounded_query(*args,**kwargs):return 'import signal\nsignal.alarm(170)\n'+q(*args,**kwargs)
        m.query=bounded_query;return m
    c.collector=bounded_collector
    sys.modules['control']=c
    return c
def prepare(c):
    assert time.time()<FREEZE and time.time()+4380<END
    assert not OUT.exists()
    test=subprocess.run([sys.executable,'-B',str(H/'test_source.py')],capture_output=True,timeout=30)
    assert test.returncode==0,test.stderr.decode()
    raw=(CAND/'manifest.json').read_bytes();cm=json.loads(raw)
    assert cm['schema']=='fsai-cho-qualification-source-v1' and cm['abi']==31 and cm['policy_id']==1
    files={'candidate-manifest.json':raw}
    actual={p.relative_to(CAND/'source').as_posix() for p in (CAND/'source').rglob('*') if p.is_file()}
    assert actual==set(cm['sources']) and len(actual)==80
    for name,pin in cm['sources'].items():
        c.safe(name);data=c.regular(CAND/'source'/name);assert c.ident(data)==pin
        files['source/'+name]=data
    remote=pinned('remote_compile.py').decode()
    remote=replace(remote,"m['schema']=='cho105-policy-compile-v1'","m['schema']=='fsai-cho-qualification-compile-v1'")
    remote=replace(remote,"candidate['schema']=='cho105-sdk-resident-accumulation-policy-source-v1' and candidate['abi']==30","candidate['schema']=='fsai-cho-qualification-source-v1' and candidate['abi']==31")
    files['remote_compile.py']=remote.encode()
    for name in ('process_support.py','elf_gate.py'):files[name]=pinned(name)
    for name in ('ABI.json','FACTOR_PAYLOAD.json'):files[name]=c.regular(CAND/name)
    manifest=dict(schema='fsai-cho-qualification-compile-v1',kind='compile',arm='sdk',accumulation_policy=1,
        params=cm['compiler_params'],namespace='/home/ubuntu/qeq-fsai-cho105-abi31-20260929-compile-v1',
        job='qeq-fsai-cho105-abi31-compile-v1-20260929',instance_id='i-05427334d0e0bf830',
        boot_id=c.BOOT,deadline_epoch=END,guard_sha256=c.GUARD_SHA,compile_seconds=1200,
        automatic_retry=False,candidate_manifest_sha256=c.ident(raw)['sha256'],
        files={n:c.ident(v) for n,v in files.items()})
    files['package-manifest.json']=json.dumps(manifest,indent=2,allow_nan=False).encode()
    packed=c.package(files);assert len(packed)<2*1048576 and sum(map(len,files.values()))<4*1048576
    boot=pinned('bootstrap.py').decode()
    boot=replace(boot,"need(os.getuid()==1000,'Ordinary user')","signal.alarm(110)\nneed(os.getuid()==1000,'Ordinary user')")
    boot=replace(boot,"time.time()+1680<manifest['deadline_epoch']","time.time()+4260<manifest['deadline_epoch']")
    boot=replace(boot,'    os.setsid()','    signal.alarm(0)\n    os.setsid()')
    boot=replace(boot,"        spec=importlib.util.spec_from_file_location('owned_cleanup',root/'process_support.py')", "        need(sha(root/'process_support.py')==manifest['files']['process_support.py']['sha256'],'Pinned owned cleanup')\n        spec=importlib.util.spec_from_file_location('owned_cleanup',root/'process_support.py')")
    boot=replace(boot,'        termination=dict(supervisor=support.terminate_group(child.pid,child))',
        "        def cleanup_deadline(signum,frame):raise support.BootstrapTerminationDeadline('Shared120s cleanup cap')\n        signal.signal(signal.SIGALRM,cleanup_deadline);signal.alarm(120)\n        termination=dict(supervisor=support.terminate_group(child.pid,child))")
    boot=replace(boot,'signal.setitimer(signal.ITIMER_REAL,remaining)','signal.setitimer(signal.ITIMER_REAL,min(120,remaining))')
    code='manifest='+repr(manifest)+'\npackage_sha='+repr(c.ident(packed)['sha256'])+'\npackage64='+repr(base64.b64encode(packed).decode())+'\n'+boot
    compile(code,'ABI31-compile-bootstrap','exec');compile(remote,'ABI31-supervisor','exec')
    OUT.mkdir()
    c.save_bytes(OUT/'package.tar.gz',packed);c.save_bytes(OUT/'bootstrap.py',code.encode())
    c.save_bytes(OUT/'source-tests.stdout',test.stdout);c.save_bytes(OUT/'source-tests.stderr',test.stderr)
    c.save(OUT/'preparation.json',dict(manifest=manifest,package=c.ident(packed),bootstrap=c.ident(code.encode()),
        command=c.ssh('13.49.240.46'),controller=c.ident(Path(__file__).read_bytes()),candidate_path=str(CAND),network_connections=0))
    c.save(OUT/'admission.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),deadline_epoch=END,
        source_freeze_cutoff_epoch=FREEZE,full_remaining_reserved_seconds=4380,
        custody_bound_seconds=2400,local_all_image_audit_seconds=900,publication_seconds=480,reserve_seconds=600,
        outer_supervisor_seconds=1440,compiler_seconds=1200,shared_fallback_termination_seconds=120,
        remote_receipt_publication_seconds=120,collection_transport_seconds=180,ack_transport_seconds=120,
        simulator_authorized=False,max_compile_invocations=1,dependencies={n:dict(path=str(p),sha256=d) for n,(p,d) in PINS.items()}))
    return dict(status='PASS_LOCAL_PREPARATION_SOURCE_TESTS',namespace=manifest['namespace'],source_files=80,package_bytes=len(packed))
def ack(c,verify_only):
    a=types.ModuleType('fsai_ack');exec(compile(pinned('acknowledge.py'),str(PINS['acknowledge.py'][0]),'exec'),a.__dict__)
    p,result=a.verify(OUT)
    if verify_only:return dict(status='PASS_LOCAL_ACK_REVIEW_ONLY',receipt_sha256=result['receipt_sha256'])
    code='import signal\nsignal.alarm(110)\nmanifest='+repr(p['manifest'])+'\nreceipt_sha='+repr(result['receipt_sha256'])+'\n'+a.REMOTE
    capture,stdout=c.run_once(OUT,'acknowledgement-v1',p['command'],code,120)
    value=json.loads(stdout);assert value['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and value['receipt_sha256']==result['receipt_sha256']
    c.save(capture/'result.json',value);return value
def main():
    c=load_control();action=sys.argv[1]
    if action=='prepare':value=prepare(c)
    elif action=='launch':
        assert time.time()<FREEZE and time.time()+4380<END,'Full custody/audit/publication/reserve fit'
        assert json.loads((H/'prelaunch-v1/summary.json').read_text())['status']=='PASS_PINNED_IDLE_UNARMED_VM'
        value=c.launch(OUT)
    elif action in ('collect','progress'):value=c.collect(OUT,action=='progress')
    elif action in ('ack','verify'):value=ack(c,action=='verify')
    else:raise ValueError('Known action required')
    print(json.dumps(value,indent=2))
if __name__=='__main__':main()
