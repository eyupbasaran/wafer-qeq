"""Source-only ABI30 transport adapter. Root owns preparation and all SSH.

Both actual policy admissions must be bound before either runtime preparation.
No numerical auditor/reference is packaged; numerical acceptance is posthoc.
"""
import hashlib
import importlib.util
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
LEGACY=ROOT/'continuation_research_20260926'
PARENT=ROOT/'continuation_research_20260928/cho105_runtime_tools_v1/adapter.py'
PARENT_SHA='3da6abd3492461740fac5d8b57c26969fa3ba3cf07f01cb8baf0288aed17d82a'
COMPILE_ADAPTER_SHA='449c59bf8c95503ce4a0b825341cc37481a1a10edfac48a4d99854f3bf6619d7'

def once(source,old,new):
    if source.count(old)!=1:raise ValueError('Unique selective custody anchor '+old)
    return source.replace(old,new,1)

def authenticated_dependencies():
    for path,pin in [(PARENT,PARENT_SHA),(ROOT/'continuation_research_20260928/selective_compile_tools_v1/adapter.py',COMPILE_ADAPTER_SHA)]:
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=pin:raise ValueError('Qualified custody source changed '+str(path))

def adapted_source():
    authenticated_dependencies()
    spec=importlib.util.spec_from_file_location('cho105_qualified_runtime_parent',PARENT)
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    source=parent.adapted_source()
    edits=[
      ('whole_operation_seconds=4380','whole_operation_seconds=4800'),
      ("files['admission.json']=a_raw","files['admission.json']=a_raw;files['prelaunch-binding.json']=_BINDING_RAW"),
      ("namespace=f'/home/ubuntu/qeq-cho105resident-20260928-runtime-{version}'",
       "namespace=f'/home/ubuntu/qeq-cho105policy-{POLICY_NAMES[_EXPECTED_POLICY]}-20260928-runtime-{version}'"),
      ("job=f'qeq-cho105resident-runtime-{version}-20260928'",
       "job=f'qeq-cho105policy-{POLICY_NAMES[_EXPECTED_POLICY]}-runtime-{version}-20260928'"),
      ("schema='cho105-resident-runtime-v1',kind='runtime',arm=arm,params=dict(p.PARAMS)",
       "schema='cho105-selective-runtime-v1',kind='runtime',arm=arm,params=p.params(_EXPECTED_POLICY),accumulation_policy=_EXPECTED_POLICY,binding_sha256=_BINDING_SHA"),
      ("operation['status']=='PASS_CHO105_RESIDENT_READBACK_ONLY'","operation['status']=='PASS_CHO105_SELECTIVE_READBACK_ONLY'"),
      ("runtime.verify_session(json.loads(c.regular(target/'output/result.json')),contract_path=target/'contract.py',admission_path=target/'admission.json')",
       "runtime.verify_session(json.loads(c.regular(target/'output/result.json')),m['accumulation_policy'],contract_path=target/'contract.py',admission_path=target/'admission.json',binding_path=target/'prelaunch-binding.json',binding_sha=m['binding_sha256'])"),
    ]
    for old,new in edits:source=once(source,old,new)
    return source

exec(compile(adapted_source(),str(Path(__file__))+'::qualified-policy-custody','exec'),globals())
POLICY_NAMES={0:'allcomp',1:'selective'}

def remote_source():
    runner=load(HERE/'remote_runtime.py','selective_runner_source_only')
    wrapper=c.regular(HERE/'remote_runtime.py').decode()
    override=wrapper[wrapper.index('\ndef verify_session(')+1:].split("\nif __name__=='__main__':",1)[0]
    source=runner.adapted_source()+'\n'+override+"\nif __name__=='__main__':raise SystemExit(main())\n"
    compile(source,'self-contained-selective-runtime-supervisor','exec')
    return source.encode()

_parent_bootstrap=bootstrap_source
def bootstrap_source():
    source=_parent_bootstrap()
    source=once(source,'signal.setitimer(signal.ITIMER_REAL,remaining)',
                "signal.setitimer(signal.ITIMER_REAL,min(manifest['bounds']['publication_margin_seconds'],remaining))")
    compile(source,'bounded-selective-runtime-bootstrap','exec');return source

def compile_verifier(compile_control):
    authenticated_dependencies();path=WINDOW/'selective_compile_tools_v1/adapter.py'
    module=load(path,'selective_runtime_compile_verifier');module.configure(_EXPECTED_POLICY)
    controller,ack=module.dependencies();module.prepared(controller,Path(compile_control))
    return ack,dict(name='selective_compile_tools_v1',accumulation_policy=_EXPECTED_POLICY,**c.ident(c.regular(path)))

def check_pair(binding_path,binding_sha,admission_0,admission_1):
    """Read-only precondition: both actual admissions exist before preparation."""
    raw=c.regular(Path(binding_path));binding=p.check_binding(raw,binding_sha)
    selected={}
    for expected_policy,path in enumerate((Path(admission_0),Path(admission_1))):
        admission_raw=c.regular(path);arm=binding['policies'][str(expected_policy)]
        c.need(c.ident(admission_raw)['sha256']==arm['admission_sha256'],'Both actual admissions prospectively bound')
        value=p.check_admission(p.closed_json(admission_raw),expected_policy,binding)
        evidence={}
        for name,pin in value['evidence_files'].items():
            p.safe(name);lower=name.lower()
            c.need(not any(x in lower for x in ('reference','oracle','host-matrix')) and not lower.endswith('.npz'),'Only nonnumeric custody evidence')
            blob=c.regular(path.parent/Path(name));c.need(c.ident(blob)==pin,'Both exact actual evidence trees')
            evidence[name]=blob
        def proof(digest):
            matches=[b for b in evidence.values() if c.ident(b)['sha256']==digest]
            c.need(len(matches)==1,'One exact actual proof per digest');return p.closed_json(matches[0])
        static=proof(value['static_audit_sha256']);source=proof(value['source_review_sha256'])
        p.check_independent_proofs(value,static,source,expected_policy)
        receipt=proof(value['compile_receipt_sha256']);ack=proof(value['compile_ack_sha256'])
        c.need(receipt['returncode']==0 and receipt['job']==value['compile_job'] and
               ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==value['compile_receipt_sha256'] and
               ack['job']==receipt['job'] and ack['all_jobs_received'] is True and ack['shutdown_requested'] is False and
               ack['deadline_uptime'] is None,'Both successful received compile jobs; guard unarmed')
        c.need({n[6:]:pin for n,pin in receipt['files'].items() if n.startswith('build/')}==value['build_inventory'] and
               {n[7:]:pin for n,pin in receipt['files'].items() if n.startswith('source/')}==value['source_inventory'],'Both complete compile inventory joins')
        selected[expected_policy]=(path,admission_raw)
    c.need(c.regular(Path(binding_path))==raw,'Stable prelaunch binding')
    return raw,binding,selected

_parent_prepare=prepare
def prepare(expected_policy,binding,binding_sha,admission_0,admission_1,compile_control,harness,fixture,output,ip,version,runtime_seconds):
    global _EXPECTED_POLICY,_BINDING_RAW,_BINDING_SHA
    expected_policy=p.policy(expected_policy)
    c.need(time.time()+bounds(runtime_seconds)['whole_operation_seconds']<DEADLINE,'Whole operation fits before any preparation writes')
    raw,_,admissions=check_pair(binding,binding_sha,admission_0,admission_1)
    _EXPECTED_POLICY=expected_policy;_BINDING_RAW=raw;_BINDING_SHA=binding_sha
    selected,selected_raw=admissions[expected_policy]
    c.need(c.regular(selected)==selected_raw,'Stable selected admission')
    return _parent_prepare('sdk',compile_control,selected,harness,fixture,output,ip,version,runtime_seconds)

_parent_prepared=prepared
def prepared(output):
    authenticated_dependencies();value=_parent_prepared(Path(output));m=value['manifest'];pol=p.policy(m['accumulation_policy'])
    c.need(m['schema']=='cho105-selective-runtime-v1' and m['arm']=='sdk' and m['params']==p.params(pol),'Closed expected-policy runtime scope')
    c.need(re.fullmatch('/home/ubuntu/qeq-cho105policy-'+POLICY_NAMES[pol]+'-20260928-runtime-v[1-9][0-9]*',m['namespace']),'Fresh distinct policy namespace')
    c.need(m['compile_invocations']==0 and m['runtime_sessions']==1 and m['start_entrypoints_max']==1 and
           m['H_applications_max']==400 and m['input_H2D_max']==1 and m['automatic_retry'] is False,'One cold bounded solver entry')
    c.need(c.ident(remote_source())==m['files']['remote_runtime.py'] and c.ident(c.regular(HERE/'provenance.py'))==m['files']['provenance.py'],'Exact reviewed runtime evidence gates')
    binding=p.check_binding(c.regular(Path(output)/'payload/prelaunch-binding.json'),m['binding_sha256'])
    c.need(binding['policies'][str(pol)]['admission_sha256']==m['files']['admission.json']['sha256'],'Prepared package joins selected prospective admission')
    return value

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','launch','progress','collect','acknowledge','verify-ack'))
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--accumulation-policy',type=int,choices=(0,1))
    for name in ('binding','admission-0','admission-1','compile-control','harness','fixture'):parser.add_argument('--'+name,type=Path)
    parser.add_argument('--binding-sha256');parser.add_argument('--runtime-seconds',type=int,choices=(3600,))
    parser.add_argument('--ip',default='13.49.240.46');parser.add_argument('--version',default='v1')
    args=parser.parse_args()
    if args.action=='prepare':
        c.need(all(getattr(args,name) is not None for name in ('accumulation_policy','binding','binding_sha256','admission_0','admission_1','compile_control','harness','fixture','runtime_seconds')),'All explicit prospective prepare inputs required')
        result=prepare(args.accumulation_policy,args.binding,args.binding_sha256,args.admission_0,args.admission_1,args.compile_control,args.harness,args.fixture,args.output,args.ip,args.version,args.runtime_seconds)
    elif args.action=='launch':result=launch(args.output)
    elif args.action in ('collect','progress'):result=collect(args.output,args.action=='progress')
    else:result=acknowledge(args.output,args.action=='verify-ack')
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':
    try:main()
    except Exception as exc:print('FAIL_CLOSED: '+repr(exc),file=sys.stderr);sys.exit(2)
