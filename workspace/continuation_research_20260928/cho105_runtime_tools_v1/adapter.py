"""Source-only CHO105 custody adapter. Root alone prepares/dispatches/collects."""
import hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
LEGACY=ROOT/'continuation_research_20260926'
DEPENDENCIES={
 'runtime_control_tools_v2/adapter.py':'8de3276a22b9ccb0e294b92c626b00e0784b4ae1fab580c25c26a35ff464fb8b',
 'experiment_control_v1/control.py':'01ef65f544101119c9c877e20f67000a0c50d8bec3768b9c92de920ba5300dfa',
 'experiment_control_v1/bootstrap.py':'2918037c9204842ce9c7b477ed5bd82117498caf3a268f0c40c75e5968264de5',
 'experiment_control_v1/acknowledge.py':'2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2'}
COMPILE_ADAPTER_SHA='d6a763c9485747396e41fd26a46b13a498a106a4374c15b5411b19b005a940f0'

def authenticated_dependencies():
    for name,pin in DEPENDENCIES.items():
        path=LEGACY/name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=pin:raise ValueError('Dependency changed '+name)
    path=ROOT/'continuation_research_20260928/cho105_compile_tools_v1/adapter.py'
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=COMPILE_ADAPTER_SHA:raise ValueError('Compile adapter changed')

def once(source,old,new):
    if source.count(old)!=1:raise ValueError('Unique custody adaptation anchor '+old)
    return source.replace(old,new,1)

def adapted_source():
    authenticated_dependencies();source=(LEGACY/'runtime_control_tools_v2/adapter.py').read_text()
    edits=[
      ("COMPILE_TOOLS=WINDOW/'experiment_control_v1'","COMPILE_TOOLS=WORKSPACE/'continuation_research_20260926/experiment_control_v1'"),
      ('DEADLINE=1790449200','DEADLINE=1790629200'),
      ('runtime_seconds != 5400','runtime_seconds != 3600'),
      ('Frozen same-arm 5400 second runtime limit required','Frozen CHO105 3600-second simulator bound required'),
      ('simlog_limit_bytes=1048576)','simlog_limit_bytes=1048576,retrieval_seconds=240,acknowledgement_seconds=120,whole_operation_seconds=4380)'),
      ("time.time()+manifest['bounds']['outer_seconds']+manifest['bounds']['publication_margin_seconds']<manifest['deadline_epoch']",
       "time.time()+manifest['bounds']['whole_operation_seconds']<manifest['deadline_epoch']"),
      ("time.time()+b['outer_seconds']+b['publication_margin_seconds']<DEADLINE","time.time()+b['whole_operation_seconds']<DEADLINE"),
      ("arm in ('dense','sparse')","arm == 'sdk'"),
      ("choices=('dense','sparse')","choices=('sdk',)"),
      ('choices=(5400,)','choices=(3600,)'),
      ("freeze=json.loads(c.regular(harness/'FREEZE.json'))",
       "freeze_raw=c.regular(harness/'FREEZE.json')\n    c.need(c.ident(freeze_raw)['sha256']==p.HARNESS_FREEZE_SHA,'Exact reviewed portable freeze')\n    freeze=json.loads(freeze_raw)['portable']"),
      ("'fixture/initialization.npz':fixture/'initialization.npz'","'fixture/matrix-arrays.npz':fixture/'matrix-arrays.npz'"),
      ("a['initializer_replay_result_sha256']","a['static_audit_sha256']"),
      ("raw=c.regular(Path(name));c.need(c.ident(raw)==pin,'Independent admission evidence '+name)",
       "p.safe(name);raw=c.regular(admission.parent/Path(name));c.need(c.ident(raw)==pin,'Independent admission evidence '+name)"),
      ("files.update({n:c.regular(path) for n,path in aliases.items()});files['admission.json']=a_raw",
       "files.update({n:(remote_source() if n=='remote_runtime.py' else c.regular(path)) for n,path in aliases.items()});files['admission.json']=a_raw"),
      ("namespace=f'/home/ubuntu/qeq-operator3000-20260926-{arm}-runtime-{version}'","namespace=f'/home/ubuntu/qeq-cho105resident-20260928-runtime-{version}'"),
      ("job=f'qeq-operator3000-{arm}-runtime-{version}-20260926'","job=f'qeq-cho105resident-runtime-{version}-20260928'"),
      ("schema='matched-operator3000-runtime-v1'","schema='cho105-resident-runtime-v1'"),
      ("params=dict(pcols=40,prows=25)","params=dict(p.PARAMS)"),
      ('H_applications_max=2,input_H2D_max=2','H_applications_max=400,input_H2D_max=1'),
      ("operation['status']=='PASS_MATCHED3000_TWO_H_READBACK_ONLY'","operation['status']=='PASS_CHO105_RESIDENT_READBACK_ONLY'"),
      ("runtime.verify_session(json.loads(c.regular(target/'output/result.json')),m['arm'])",
       "runtime.verify_session(json.loads(c.regular(target/'output/result.json')),contract_path=target/'contract.py',admission_path=target/'admission.json')"),
    ]
    for old,new in edits:source=once(source,old,new)
    return source.split("\nif __name__=='__main__':",1)[0]

exec(compile(adapted_source(),str(Path(__file__))+'::qualified-custody','exec'),globals())

def remote_source():
    runner=load(HERE/'remote_runtime.py','cho105_runner_source_only')
    wrapper=c.regular(HERE/'remote_runtime.py').decode()
    override=wrapper[wrapper.index('\ndef verify_session(')+1:].split("\nif __name__=='__main__':",1)[0]
    source=runner.adapted_source()+'\n'+override+"\nif __name__=='__main__':raise SystemExit(main())\n"
    compile(source,'self-contained-CHO105-runtime-supervisor','exec')
    return source.encode()

def compile_verifier(compile_control):
    authenticated_dependencies();path=WINDOW/'cho105_compile_tools_v1/adapter.py'
    module=load(path,'cho105_runtime_compile_verifier');controller,ack=module.dependencies()
    module.prepared(controller,Path(compile_control))
    return ack,dict(name='cho105_compile_tools_v1',**c.ident(c.regular(path)))

_inherited_prepared=prepared
def prepared(output):
    authenticated_dependencies();value=_inherited_prepared(output);m=value['manifest']
    c.need(m['schema']=='cho105-resident-runtime-v1' and m['arm']=='sdk' and m['params']==p.PARAMS,'CHO105 closed runtime scope')
    c.need(re.fullmatch('/home/ubuntu/qeq-cho105resident-20260928-runtime-v[1-9][0-9]*',m['namespace']),'Fresh CHO105 namespace')
    c.need(m['compile_invocations']==0 and m['runtime_sessions']==1 and m['start_entrypoints_max']==1 and
           m['H_applications_max']==400 and m['input_H2D_max']==1 and m['automatic_retry'] is False,'One cold bounded solver entry')
    c.need(c.ident(remote_source())==m['files']['remote_runtime.py'] and
           c.ident(c.regular(HERE/'provenance.py'))==m['files']['provenance.py'],'Exact reviewed runtime evidence gates')
    return value

if __name__=='__main__':
    try:main()
    except Exception as exc:print('FAIL_CLOSED: '+repr(exc),file=sys.stderr);sys.exit(2)
