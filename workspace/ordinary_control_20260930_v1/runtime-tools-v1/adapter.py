"""One ABI32 ordinary cold runtime, 4800s custody plus 1800s audit/publication."""
import hashlib,importlib.util,types
from pathlib import Path
R=Path(__file__).resolve().parents[2]
PARENT=R/'continuation_research_20260928/selective_runtime_tools_v1/adapter.py'
PARENT_SHA='fd090cada38bf2e172ffbe2dbfb1b2f3b6584bef99b98ce5f874cb0867302e5a'
COMPILE_WRAPPER_SHA='43fdec3d0d09f930ac2e2bdda96084c62708ce7a1f642a2665a6e8c1bfd57b29'

def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Unique ABI32 adapter anchor '+a)
    return s.replace(a,b,1)
def adapted_source():
    assert hashlib.sha256(PARENT.read_bytes()).hexdigest()==PARENT_SHA
    spec=importlib.util.spec_from_file_location('ordinary_policy_runtime_parent',PARENT)
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    s=parent.adapted_source()
    s=once(s,'DEADLINE=1790629200','DEADLINE=1790744400')
    s=s.replace('cho105-selective-runtime-v1','cho105-ordinary-runtime-v1')
    s=s.replace('PASS_CHO105_SELECTIVE_READBACK_ONLY','PASS_CHO105_ORDINARY_READBACK_ONLY')
    s=once(s,"namespace=f'/home/ubuntu/qeq-cho105policy-{POLICY_NAMES[_EXPECTED_POLICY]}-20260928-runtime-{version}'",
        "namespace=f'/home/ubuntu/qeq-cho105-ordinary-abi32-20260930-runtime-{version}'")
    s=once(s,"job=f'qeq-cho105policy-{POLICY_NAMES[_EXPECTED_POLICY]}-runtime-{version}-20260928'",
        "job=f'qeq-cho105-ordinary-abi32-runtime-{version}-20260930'")
    return s

exec(compile(adapted_source(),str(Path(__file__))+'::ABI32-custody','exec'),globals())

def remote_source():return c.regular(HERE/'remote_runtime.py')

_base_bootstrap=bootstrap_source
def bootstrap_source():
    s=_base_bootstrap()
    s=once(s,"need(os.getuid()==1000,'Ordinary user')","signal.alarm(170)\nneed(os.getuid()==1000,'Ordinary user')")
    s=once(s,'    os.setsid()','    signal.alarm(0)\n    os.setsid()')
    s=once(s,"time.time()+manifest['bounds']['whole_operation_seconds']<manifest['deadline_epoch']",
        "time.time()+manifest['bounds']['whole_operation_seconds']+1800<manifest['deadline_epoch']")
    s=once(s,"        spec=importlib.util.spec_from_file_location('owned_cleanup',root/'process_support.py')",
        "        need(sha(root/'process_support.py')==manifest['files']['process_support.py']['sha256'],'Pinned owned cleanup')\n        spec=importlib.util.spec_from_file_location('owned_cleanup',root/'process_support.py')")
    # An outer hard alarm bounds fallback /proc walks as well as both owned groups.
    # os._exit avoids the inherited cleanup helper swallowing an exception alarm.
    s=once(s,'        termination=dict(supervisor=support.terminate_group(child.pid,child))',
        "        def cleanup_hard_deadline(signum,frame):\n            with (transport/'bootstrap-failure.json').open('x') as f:json.dump(dict(error='Owned cleanup exceeded 120 seconds; custody unresolved',automatic_retry=False),f)\n            os._exit(2)\n        signal.signal(signal.SIGALRM,cleanup_hard_deadline);signal.alarm(120)\n        termination=dict(supervisor=support.terminate_group(child.pid,child))")
    s=once(s,'signal.setitimer(signal.ITIMER_REAL,remaining)',"signal.setitimer(signal.ITIMER_REAL,min(manifest['bounds']['publication_margin_seconds'],remaining))")
    compile(s,'bounded-ABI32-runtime-bootstrap','exec');return s

def compile_verifier(compile_control):
    path=WINDOW/'compile_once.py';assert c.ident(c.regular(path))['sha256']==COMPILE_WRAPPER_SHA
    wrapper=load(path,'ordinary_runtime_compile_wrapper');adapter=wrapper.derive();controller=adapter.load_control()
    controller.prepared(Path(compile_control))
    ack=types.ModuleType('ordinary_actual_compile_verifier')
    exec(compile(adapter.pinned('acknowledge.py'),'pinned-ABI32-compile-verifier','exec'),ack.__dict__)
    return ack,dict(name='ordinary_control_20260930_v1',**c.ident(c.regular(path)))

_base_prepare=prepare
def prepare(binding,binding_sha,output):
    global _EXPECTED_POLICY,_BINDING_RAW,_BINDING_SHA
    c.need(time.time()+6600<DEADLINE,'Whole4800s custody and1800s audit/publication fit')
    _EXPECTED_POLICY=2;_BINDING_RAW=c.regular(Path(binding));_BINDING_SHA=binding_sha
    value=p.check_binding(_BINDING_RAW,binding_sha)
    admission=WINDOW/'admission-v1/admission.json';a_raw=c.regular(admission)
    c.need(c.ident(a_raw)['sha256']==value['policies']['2']['admission_sha256'],'Actual prospective ordinary admission')
    p.check_admission(p.closed_json(a_raw),2,value)
    return _base_prepare('sdk',WINDOW/'compile-v1',admission,WINDOW/'portable-v1',WINDOW/'admission-v1/fixture',output,'13.49.240.46','v1',3600)

_base_prepared=prepared
def prepared(output):
    value=_base_prepared(Path(output));m=value['manifest']
    c.need(m['schema']=='cho105-ordinary-runtime-v1' and m['arm']=='sdk' and p.policy(m['accumulation_policy'])==2 and m['params']==p.params(2),'Closed ordinary runtime scope')
    c.need(m['namespace']=='/home/ubuntu/qeq-cho105-ordinary-abi32-20260930-runtime-v1' and m['job']=='qeq-cho105-ordinary-abi32-runtime-v1-20260930','Exactly one frozen fresh namespace')
    c.need(m['compile_invocations']==0 and m['runtime_sessions']==1 and m['start_entrypoints_max']==1 and m['H_applications_max']==400 and m['input_H2D_max']==1 and m['automatic_retry'] is False,'One cold entry only')
    c.need(c.ident(remote_source())==m['files']['remote_runtime.py'] and c.ident(c.regular(HERE/'provenance.py'))==m['files']['provenance.py'],'Unchanged prepared custody tools')
    p.validate(Path(output)/'payload',m)
    return value

_base_launch=launch
def launch(output):
    c.need(time.time()+6600<DEADLINE,'Full audit/publication reserve before launch')
    state=p.closed_json(c.regular(WINDOW/'runtime-observation-v1/prelaunch-v1/summary.json'))
    c.need(state['status']=='PASS_PINNED_IDLE_UNARMED_VM' and 0<=time.time()-state['observed_epoch']<120,'Fresh pinned idle guard observation')
    return _base_launch(Path(output))

_base_collector=collector_source
def collector_source(m,progress):return 'import signal\nsignal.alarm(230)\n'+_base_collector(m,progress)
_base_ack_source=acknowledgement_source
def acknowledgement_source(m,receipt_sha):return 'import signal\nsignal.alarm(110)\n'+_base_ack_source(m,receipt_sha)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','launch','progress','collect','acknowledge','verify-ack'))
    parser.add_argument('--binding',type=Path);parser.add_argument('--binding-sha256')
    args=parser.parse_args();output=WINDOW/'runtime-v1'
    if args.action=='prepare':result=prepare(args.binding,args.binding_sha256,output)
    elif args.action=='launch':result=launch(output)
    elif args.action in ('collect','progress'):result=collect(output,args.action=='progress')
    else:result=acknowledge(output,args.action=='verify-ack')
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__':main()
